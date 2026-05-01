"""PDF-Export: Schnittmuster maßstabsgetreu auf A4/A3 kacheln.

- 1:1 Druck (1 mm im Modell == 1 mm auf Papier)
- Überlappung zum Zusammenkleben
- Seiten werden mit Spaltenbuchstaben + Zeilennummer beschriftet (A1, B1, A2 ...)
- Schnittmarken an den Ecken
"""
from __future__ import annotations

from typing import Iterable

from reportlab.lib.pagesizes import A4, A3
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas as pdfcanvas

from .render import DrawCmd, render_pattern
from .patterns.base import Pattern


PAGE_SIZES = {"A4": A4, "A3": A3}


def _set_dash(c: pdfcanvas.Canvas, pattern: list[float] | None):
    if pattern:
        c.setDash(pattern, 0)
    else:
        c.setDash()


_NAMED = {
    "black": "#000000", "white": "#ffffff", "red": "#cc0000",
    "green": "#008000", "blue": "#0000cc", "gray": "#888888",
}


def _hex_to_rgb(h: str) -> tuple[float, float, float]:
    h = _NAMED.get(h, h)
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    return (int(h[0:2], 16) / 255.0,
            int(h[2:4], 16) / 255.0,
            int(h[4:6], 16) / 255.0)


def export_pdf(pattern: Pattern, path: str, *,
               page: str = "A4",
               margin_mm: float = 8.0,
               overlap_mm: float = 10.0,
               with_seam: bool = True,
               with_measurements: bool = True,
               max_width_mm: float | None = None) -> tuple[int, int]:
    """Schnittmuster nach `path` als gekacheltes PDF exportieren.

    Returns (cols, rows) - Anzahl Seiten in X/Y.
    """
    if page not in PAGE_SIZES:
        raise ValueError(f"Unbekanntes Format: {page}")
    pw_pt, ph_pt = PAGE_SIZES[page]
    page_w_mm = pw_pt / mm
    page_h_mm = ph_pt / mm

    cmds, (total_w_mm, total_h_mm) = render_pattern(
        pattern, with_seam=with_seam,
        with_measurements=with_measurements,
        max_width_mm=max_width_mm)
    # Pad
    total_w_mm = max(total_w_mm, page_w_mm - 2 * margin_mm)
    total_h_mm = max(total_h_mm, page_h_mm - 2 * margin_mm)

    usable_w = page_w_mm - 2 * margin_mm
    usable_h = page_h_mm - 2 * margin_mm
    step_w = usable_w - overlap_mm
    step_h = usable_h - overlap_mm

    cols = max(1, int(-(-total_w_mm // step_w)))   # ceil
    rows = max(1, int(-(-total_h_mm // step_h)))

    c = pdfcanvas.Canvas(path, pagesize=PAGE_SIZES[page])
    c.setTitle(f"Schnittmuster {pattern.name}")

    for row in range(rows):
        for col in range(cols):
            page_id = f"{chr(ord('A') + col)}{row + 1}"
            offset_x_mm = col * step_w
            offset_y_mm = row * step_h

            # ---- Rahmen / Crop-Marken / Pageinfo ----
            c.setStrokeColorRGB(0.6, 0.6, 0.6)
            c.setLineWidth(0.3)
            # Innenrahmen (Druckbereich)
            c.rect(margin_mm * mm, margin_mm * mm,
                   usable_w * mm, usable_h * mm, stroke=1, fill=0)
            # Überlappungs-Markierung (gestrichelt) am rechten/oberen Rand
            _set_dash(c, [2, 2])
            if col < cols - 1:
                x = (margin_mm + usable_w - overlap_mm) * mm
                c.line(x, margin_mm * mm, x, (margin_mm + usable_w) * mm)
            if row < rows - 1:
                y = (margin_mm + overlap_mm) * mm
                c.line(margin_mm * mm, y,
                       (margin_mm + usable_w) * mm, y)
            _set_dash(c, None)

            # Schnittmarken an Ecken
            cm_len = 5 * mm
            for cx, cy in [(margin_mm, margin_mm),
                           (margin_mm + usable_w, margin_mm),
                           (margin_mm, margin_mm + usable_h),
                           (margin_mm + usable_w, margin_mm + usable_h)]:
                c.line(cx * mm - cm_len, cy * mm, cx * mm + cm_len, cy * mm)
                c.line(cx * mm, cy * mm - cm_len, cx * mm, cy * mm + cm_len)

            # Seiten-Label
            c.setFont("Helvetica-Bold", 10)
            c.setFillColorRGB(0.2, 0.2, 0.2)
            c.drawString(margin_mm * mm + 2,
                         (page_h_mm - margin_mm - 4) * mm,
                         f"{pattern.name}  -  Seite {page_id}  "
                         f"({col + 1}/{cols} x {row + 1}/{rows})  "
                         f"{page} 1:1")
            c.drawRightString((page_w_mm - margin_mm) * mm - 2,
                              margin_mm * mm + 2,
                              "Überlappung gestrichelt - hier kleben")

            # ---- Pattern-Geometrie clippen & zeichnen ----
            c.saveState()
            # Clipping auf Druckbereich
            p = c.beginPath()
            p.rect(margin_mm * mm, margin_mm * mm,
                   usable_w * mm, usable_h * mm)
            c.clipPath(p, stroke=0, fill=0)

            # Transformation: Modell-mm -> PDF-Punkte, mit Page-Offset
            # Modellpunkt (mx, my) erscheint auf Seite bei
            #   page_x = margin + (mx - offset_x_mm)
            #   page_y_top_down = margin + (my - offset_y_mm)
            # ReportLab y nach oben -> page_y = page_h - page_y_top_down
            def to_pt(pt):
                mx, my = pt
                px_mm = margin_mm + (mx - offset_x_mm)
                py_mm = page_h_mm - margin_mm - (my - offset_y_mm)
                return px_mm * mm, py_mm * mm

            for cmd in cmds:
                r, g, b = _hex_to_rgb(cmd.color)
                c.setStrokeColorRGB(r, g, b)
                c.setFillColorRGB(r, g, b)
                c.setLineWidth(cmd.width * mm * 0.5)

                if cmd.kind in ("poly", "line"):
                    _set_dash(c, None)
                    pts = cmd.points
                    if len(pts) < 2:
                        continue
                    p = c.beginPath()
                    x0, y0 = to_pt(pts[0])
                    p.moveTo(x0, y0)
                    for pt in pts[1:]:
                        x, y = to_pt(pt)
                        p.lineTo(x, y)
                    c.drawPath(p, stroke=1, fill=0)
                elif cmd.kind == "dashed":
                    _set_dash(c, [3, 2])
                    pts = cmd.points
                    if len(pts) < 2:
                        continue
                    p = c.beginPath()
                    x0, y0 = to_pt(pts[0])
                    p.moveTo(x0, y0)
                    for pt in pts[1:]:
                        x, y = to_pt(pt)
                        p.lineTo(x, y)
                    c.drawPath(p, stroke=1, fill=0)
                    _set_dash(c, None)
                elif cmd.kind == "arrow":
                    _set_dash(c, None)
                    s, e = cmd.points[0], cmd.points[-1]
                    sx, sy = to_pt(s)
                    ex, ey = to_pt(e)
                    c.line(sx, sy, ex, ey)
                    # einfache Pfeilspitzen an beiden Enden
                    import math
                    ang = math.atan2(ey - sy, ex - sx)
                    head = 3 * mm
                    for tipx, tipy, sign in [(ex, ey, -1), (sx, sy, 1)]:
                        a1 = ang + sign * (math.pi - 0.4)
                        a2 = ang + sign * (math.pi + 0.4)
                        c.line(tipx, tipy,
                               tipx + math.cos(a1) * head,
                               tipy + math.sin(a1) * head)
                        c.line(tipx, tipy,
                               tipx + math.cos(a2) * head,
                               tipy + math.sin(a2) * head)
                elif cmd.kind == "dot":
                    x, y = to_pt(cmd.points[0])
                    r = (cmd.size or 1.5) * mm * 0.4
                    c.circle(x, y, r, stroke=1, fill=1)
                elif cmd.kind == "text":
                    x, y = to_pt(cmd.points[0])
                    c.setFont("Helvetica", max(5, cmd.size) * mm * 0.6 / mm * 2)
                    # einfacher: Punktegröße = size_mm * 2.83
                    c.setFont("Helvetica", cmd.size * 2.83)
                    c.drawString(x, y, cmd.text)

            c.restoreState()
            c.showPage()

    c.save()
    return cols, rows
