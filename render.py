"""Abstrakter Renderer für Schnittteile.

Liefert eine Folge geometrischer Befehle (line/poly/text/dashed/...) die
sowohl von Tkinter-Canvas (preview) als auch von ReportLab (PDF) konsumiert
werden können.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

from .patterns.base import Piece, Pattern, offset_polygon_outward


@dataclass
class DrawCmd:
    kind: str           # 'poly', 'line', 'dashed', 'text', 'dot', 'arrow'
    points: list[tuple[float, float]]
    text: str = ""
    size: float = 0.0
    color: str = "black"
    width: float = 0.4   # Linienstärke in mm


# -----------------------------------------------------------------
#  Bemaßung: echte Ecken finden, Segmentlängen + Winkel berechnen
# -----------------------------------------------------------------

def _interior_angle_deg(prev, cur, nxt) -> float:
    """Innenwinkel an cur (in Grad, 0-180)."""
    ax, ay = prev[0] - cur[0], prev[1] - cur[1]
    bx, by = nxt[0] - cur[0], nxt[1] - cur[1]
    la = math.hypot(ax, ay) or 1.0
    lb = math.hypot(bx, by) or 1.0
    cos = max(-1.0, min(1.0, (ax * bx + ay * by) / (la * lb)))
    return math.degrees(math.acos(cos))


def _find_corners(outline: list[tuple[float, float]],
                  angle_threshold_deg: float = 28.0,
                  min_seg_len_mm: float = 8.0) -> list[int]:
    """Finde echte Ecken (Index in outline). Glatte Kurvenpunkte werden
    übersprungen — Kurven aus smooth_curve haben pro Punkt nur kleine
    Richtungsänderungen, eine Ecke aber eine große.
    """
    n = len(outline)
    if n < 3:
        return list(range(n))
    corners: list[int] = []
    for i in range(n):
        prev = outline[(i - 1) % n]
        cur = outline[i]
        nxt = outline[(i + 1) % n]
        ang = _interior_angle_deg(prev, cur, nxt)
        # Abweichung von gerade (180°)
        if abs(180.0 - ang) >= angle_threshold_deg:
            corners.append(i)
    # Nicht zu nah beieinanderliegende Ecken zusammenfassen
    cleaned: list[int] = []
    for idx in corners:
        if cleaned:
            prev_idx = cleaned[-1]
            d = math.hypot(outline[idx][0] - outline[prev_idx][0],
                           outline[idx][1] - outline[prev_idx][1])
            if d < min_seg_len_mm:
                continue
        cleaned.append(idx)
    if len(cleaned) < 2:
        # Fallback: alle Punkte als Eckpunkte verwenden
        return list(range(n))
    return cleaned


def _path_length(outline, i_start, i_end) -> float:
    """Pfadlänge entlang der Outline von Index i_start nach i_end (zyklisch)."""
    n = len(outline)
    total = 0.0
    i = i_start
    while i != i_end:
        j = (i + 1) % n
        total += math.hypot(outline[j][0] - outline[i][0],
                            outline[j][1] - outline[i][1])
        i = j
    return total


def _midpoint_along(outline, i_start, i_end) -> tuple[tuple[float, float],
                                                       tuple[float, float]]:
    """Punkt auf halbem Pfadweg + lokale Tangente (normiert)."""
    n = len(outline)
    total = _path_length(outline, i_start, i_end)
    target = total / 2
    acc = 0.0
    i = i_start
    while i != i_end:
        j = (i + 1) % n
        seg = math.hypot(outline[j][0] - outline[i][0],
                         outline[j][1] - outline[i][1])
        if acc + seg >= target:
            t = (target - acc) / (seg or 1.0)
            mx = outline[i][0] + t * (outline[j][0] - outline[i][0])
            my = outline[i][1] + t * (outline[j][1] - outline[i][1])
            tx = (outline[j][0] - outline[i][0]) / (seg or 1.0)
            ty = (outline[j][1] - outline[i][1]) / (seg or 1.0)
            return (mx, my), (tx, ty)
        acc += seg
        i = j
    return outline[i_end], (1.0, 0.0)


def _polygon_centroid(outline) -> tuple[float, float]:
    n = len(outline)
    sx = sum(p[0] for p in outline) / n
    sy = sum(p[1] for p in outline) / n
    return sx, sy


def _measurement_cmds(piece: Piece, shift, color="#048") -> list[DrawCmd]:
    """Erzeuge Bemaßungs-Beschriftungen (Längen + Winkel) für ein Piece."""
    cmds: list[DrawCmd] = []
    outline = list(piece.outline)
    if len(outline) < 3:
        return cmds
    corners = _find_corners(outline)
    cx, cy = _polygon_centroid(outline)

    # Längen pro Segment (zwischen aufeinanderfolgenden Ecken,
    # entlang der Outline -> Kurvenlänge wird korrekt gemessen)
    for k in range(len(corners)):
        a = corners[k]
        b = corners[(k + 1) % len(corners)]
        length = _path_length(outline, a, b)
        if length < 5:
            continue
        (mx, my), (tx, ty) = _midpoint_along(outline, a, b)
        # Normale nach außen (weg vom Centroid)
        nx, ny = -ty, tx
        if (mx - cx) * nx + (my - cy) * ny < 0:
            nx, ny = -nx, -ny
        offset = 4.0
        tx_pos = mx + nx * offset
        ty_pos = my + ny * offset
        cmds.append(DrawCmd("text", shift([(tx_pos, ty_pos)]),
                            text=f"{length:.0f} mm", size=3.2,
                            color=color))

    # Winkel an Ecken
    n = len(outline)
    for idx in corners:
        prev = outline[(idx - 1) % n]
        cur = outline[idx]
        nxt = outline[(idx + 1) % n]
        ang = _interior_angle_deg(prev, cur, nxt)
        # Versatz nach innen (Richtung Centroid)
        dx, dy = cx - cur[0], cy - cur[1]
        d = math.hypot(dx, dy) or 1.0
        ix = cur[0] + (dx / d) * 7
        iy = cur[1] + (dy / d) * 7
        cmds.append(DrawCmd("text", shift([(ix, iy)]),
                            text=f"{ang:.0f}°", size=2.8,
                            color="#a60"))
    return cmds


def render_piece(piece: Piece, *, with_seam: bool = True,
                 with_measurements: bool = True,
                 origin: tuple[float, float] = (0.0, 0.0)) -> list[DrawCmd]:
    ox, oy = origin
    cmds: list[DrawCmd] = []

    def shift(pts):
        return [(p[0] + ox, p[1] + oy) for p in pts]

    # Nahtzugabe (gestrichelt)
    if with_seam and piece.seam_allowance_mm > 0:
        fold_segs = [(fl.start, fl.end) for fl in piece.fold_lines]
        sa = offset_polygon_outward(piece.outline, piece.seam_allowance_mm,
                                    fold_lines=fold_segs)
        cmds.append(DrawCmd("dashed", shift(sa) + [shift(sa)[0]],
                            color="#888", width=0.3))

    # Schnittkante (durchgezogen)
    closed = list(piece.outline) + [piece.outline[0]]
    cmds.append(DrawCmd("poly", shift(closed), width=0.7))

    # Bruchkanten
    for fl in piece.fold_lines:
        cmds.append(DrawCmd("dashed", shift([fl.start, fl.end]),
                            color="#0a6", width=0.5))

    # Innere Hilfslinien
    for il in piece.internal_lines:
        cmds.append(DrawCmd("dashed", shift(il), color="#aaa", width=0.25))

    # Fadenlauf (Pfeil)
    if piece.grainline:
        g = piece.grainline
        cmds.append(DrawCmd("arrow", shift([g.start, g.end]),
                            color="#06c", width=0.5))
        # Beschriftung
        mid = ((g.start[0] + g.end[0]) / 2 + 8,
               (g.start[1] + g.end[1]) / 2)
        cmds.append(DrawCmd("text", shift([mid]),
                            text="Fadenlauf", size=4.5, color="#06c"))

    # Knipse
    for n in piece.notches:
        cx, cy = n.pos
        # kleines Dreieck nach innen, nähern wir mit Punkt + Strich
        cmds.append(DrawCmd("dot", shift([(cx, cy)]),
                            size=2.2, color="#c00", width=0.6))
        if n.label:
            cmds.append(DrawCmd("text", shift([(cx + 3, cy - 3)]),
                                text=n.label, size=3.5, color="#c00"))

    # Abnäher
    for d in piece.darts:
        cmds.append(DrawCmd("poly",
                            shift([d.leg_a, d.apex, d.leg_b]),
                            color="#a050a0", width=0.5))
        cmds.append(DrawCmd("text",
                            shift([(d.apex[0] + 3, d.apex[1])]),
                            text=d.label, size=4, color="#a050a0"))

    # Beschriftungen
    for lbl in piece.labels:
        cmds.append(DrawCmd("text", shift([lbl.pos]),
                            text=lbl.text, size=lbl.size_mm))

    # Bemaßung (Segmentlängen + Innenwinkel)
    if with_measurements:
        cmds.extend(_measurement_cmds(piece, shift))

    # Stückzahl-/Bruch-Info am Rand
    info = []
    info.append(f"{piece.name}")
    info.append(f"x{piece.quantity}" + (" gegengl." if piece.mirror else ""))
    if piece.on_fold:
        info.append("im Stoffbruch")
    info.append(f"NZ {piece.seam_allowance_mm:.0f} mm")
    bx0, by0, _, _ = piece.bbox(False)
    cmds.append(DrawCmd("text", shift([(bx0, by0 - 6)]),
                        text="  |  ".join(info), size=4, color="#444"))
    return cmds


def render_pattern(pattern: Pattern, *, with_seam: bool = True,
                   with_measurements: bool = True,
                   layout_gap_mm: float = 30.0,
                   max_width_mm: float | None = None
                   ) -> tuple[list[DrawCmd], tuple[float, float]]:
    """Layoutet alle Pieces nebeneinander/zeilenweise und rendert sie.

    Gibt (cmds, gesamtgröße_mm) zurück. Zusätzlich ein Rahmen.
    """
    cmds: list[DrawCmd] = []
    cur_x = 0.0
    cur_y = 0.0
    row_h = 0.0
    total_w = 0.0
    total_h = 0.0
    max_w = max_width_mm or 1e9

    for piece in pattern.pieces:
        x0, y0, x1, y1 = piece.bbox(with_seam)
        w, h = x1 - x0, y1 - y0
        if cur_x + w > max_w and cur_x > 0:
            cur_x = 0
            cur_y += row_h + layout_gap_mm
            row_h = 0
        # Origin so verschieben dass Piece bei (cur_x, cur_y) startet
        ox = cur_x - x0
        oy = cur_y - y0
        cmds.extend(render_piece(piece, with_seam=with_seam,
                                 with_measurements=with_measurements,
                                 origin=(ox, oy)))
        cur_x += w + layout_gap_mm
        row_h = max(row_h, h)
        total_w = max(total_w, cur_x)
        total_h = max(total_h, cur_y + row_h)

    return cmds, (total_w, total_h)
