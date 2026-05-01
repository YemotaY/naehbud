"""Pattern-Engine: Datenmodelle für Schnittteile.

Alle Koordinaten in Millimeter. Ursprung links-oben (y nach unten).
Eine Pattern besteht aus mehreren Pieces. Jedes Piece hat:
  - Outline (Polygon, geschlossen)
  - Optional Nahtzugabe (seam allowance) -> wird zusätzlich gerendert
  - Markierungen: Fadenlauf, Bruchkante, Knipse, Abnäher, Beschriftung
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Sequence

Point = tuple[float, float]


@dataclass
class Notch:
    """Knips / Passzeichen."""
    pos: Point
    label: str = ""


@dataclass
class Dart:
    """Abnäher als Dreieck (3 Punkte: Spitze, Schenkel A, Schenkel B)."""
    apex: Point
    leg_a: Point
    leg_b: Point
    label: str = "Abnäher"


@dataclass
class Grainline:
    """Fadenlauf als gerichtete Strecke."""
    start: Point
    end: Point


@dataclass
class FoldLine:
    """Bruchkante (Stoffbruch) als gerichtete Strecke."""
    start: Point
    end: Point


@dataclass
class TextLabel:
    pos: Point
    text: str
    size_mm: float = 6.0


@dataclass
class Piece:
    name: str
    outline: list[Point]                     # geschlossenes Polygon (CCW empfohlen)
    quantity: int = 1                         # wie oft zuschneiden
    on_fold: bool = False                     # im Stoffbruch
    mirror: bool = False                      # gegengleich
    seam_allowance_mm: float = 10.0
    grainline: Grainline | None = None
    fold_lines: list[FoldLine] = field(default_factory=list)
    notches: list[Notch] = field(default_factory=list)
    darts: list[Dart] = field(default_factory=list)
    labels: list[TextLabel] = field(default_factory=list)
    internal_lines: list[list[Point]] = field(default_factory=list)  # z.B. Taillenlinie

    def bbox(self, include_seam: bool = True) -> tuple[float, float, float, float]:
        sa = self.seam_allowance_mm if include_seam else 0
        xs = [p[0] for p in self.outline]
        ys = [p[1] for p in self.outline]
        return min(xs) - sa, min(ys) - sa, max(xs) + sa, max(ys) + sa

    def size_mm(self, include_seam: bool = True) -> tuple[float, float]:
        x0, y0, x1, y1 = self.bbox(include_seam)
        return x1 - x0, y1 - y0


@dataclass
class Pattern:
    name: str
    pieces: list[Piece]
    measurements: dict[str, float] = field(default_factory=dict)
    description: str = ""

    def total_bbox_size(self) -> tuple[float, float]:
        if not self.pieces:
            return 0.0, 0.0
        # Layout side-by-side für Stoffbedarfs-Schätzung
        widths = []
        heights = []
        for p in self.pieces:
            w, h = p.size_mm(True)
            n = p.quantity if not p.on_fold else 1
            widths.append(w * (1 if p.on_fold else 1))
            heights.append(h * n)
        return max(widths), sum(heights)


# -------------------- Hilfsfunktionen für Schnittkonstruktion --------------------

def _on_segment(pt: Point, a: Point, b: Point, tol: float = 0.5) -> bool:
    """Liegt pt auf der Strecke a-b (mit Toleranz in mm)?"""
    ax, ay = a; bx, by = b; px, py = pt
    dx, dy = bx - ax, by - ay
    seg_len2 = dx * dx + dy * dy
    if seg_len2 < 1e-9:
        return (px - ax) ** 2 + (py - ay) ** 2 <= tol * tol
    t = ((px - ax) * dx + (py - ay) * dy) / seg_len2
    if t < -0.01 or t > 1.01:
        return False
    cx, cy = ax + t * dx, ay + t * dy
    return (px - cx) ** 2 + (py - cy) ** 2 <= tol * tol


def _project_on_line(pt: Point, a: Point, b: Point) -> Point:
    """Projektion von pt auf die Gerade durch a-b."""
    ax, ay = a; bx, by = b; px, py = pt
    dx, dy = bx - ax, by - ay
    seg_len2 = dx * dx + dy * dy or 1.0
    t = ((px - ax) * dx + (py - ay) * dy) / seg_len2
    return (ax + t * dx, ay + t * dy)


def offset_polygon_outward(points: Sequence[Point], dist: float,
                           fold_lines: Sequence[tuple[Point, Point]] | None = None
                           ) -> list[Point]:
    """Sehr einfache Nahtzugabe via Vertex-Normalen-Mittel.
    Funktioniert robust für konvexe und schwach konkave Polygone wie sie
    in einfachen Schnittmustern vorkommen.

    Wenn fold_lines übergeben werden, werden Vertices die auf einer
    Bruchkante liegen entlang dieser Kante geclamped (keine NZ am Bruch).
    """
    n = len(points)
    if n < 3 or dist == 0:
        return list(points)
    # Polygon-Orientierung bestimmen
    area2 = 0.0
    for i in range(n):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % n]
        area2 += x1 * y2 - x2 * y1
    ccw = area2 > 0  # in Bildkoordinaten (y nach unten) heißt > 0 -> CW; egal, wir normalisieren

    out: list[Point] = []
    for i in range(n):
        prev = points[(i - 1) % n]
        cur = points[i]
        nxt = points[(i + 1) % n]

        # Kantenrichtungen
        e1 = (cur[0] - prev[0], cur[1] - prev[1])
        e2 = (nxt[0] - cur[0], nxt[1] - cur[1])

        def normal(e):
            ex, ey = e
            length = (ex * ex + ey * ey) ** 0.5 or 1.0
            # nach außen: Normale je nach Orientierung
            nx, ny = (ey / length, -ex / length)
            if ccw:
                nx, ny = -nx, -ny
            return nx, ny

        n1 = normal(e1)
        n2 = normal(e2)
        bx = (n1[0] + n2[0])
        by = (n1[1] + n2[1])
        bl = (bx * bx + by * by) ** 0.5 or 1.0
        bx /= bl
        by /= bl
        # Vermeide extreme Spitzen
        cosang = max(0.2, n1[0] * n2[0] + n1[1] * n2[1])
        scale = dist / ((1 + cosang) / 2) ** 0.5
        ox = cur[0] + bx * scale
        oy = cur[1] + by * scale
        # Wenn Vertex auf einer Bruchkante liegt -> auf die Bruchachse zurück
        if fold_lines:
            for fa, fb in fold_lines:
                if _on_segment(cur, fa, fb, tol=0.8):
                    ox, oy = _project_on_line((ox, oy), fa, fb)
                    break
        out.append((ox, oy))
    return out


def mirror_x(points: Iterable[Point], axis: float = 0.0) -> list[Point]:
    return [(2 * axis - x, y) for x, y in points]


def translate(points: Iterable[Point], dx: float, dy: float) -> list[Point]:
    return [(x + dx, y + dy) for x, y in points]


def smooth_curve(p0: Point, p1: Point, ctrl: Point, steps: int = 16) -> list[Point]:
    """Quadratische Bezierkurve abtasten - für weiche Linien (Hals, Armloch)."""
    pts = []
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * ctrl[0] + t ** 2 * p1[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * ctrl[1] + t ** 2 * p1[1]
        pts.append((x, y))
    return pts
