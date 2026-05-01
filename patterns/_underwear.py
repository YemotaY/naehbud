"""Unterwäsche: Slip, Boxershorts. Vereinfachter Schritt-genähter Schnitt."""
from __future__ import annotations

from typing import Any

from .base import (Pattern, Piece, Grainline, Notch, FoldLine, TextLabel,
                   smooth_curve)


def briefs_pieces(p: dict[str, float], **opts: Any) -> list[Piece]:
    label = opts.get("garment_label", "SLIP")
    boxer = opts.get("boxer", False)

    waist = p["Taillenumfang"] * 10
    hip = p["Hüftumfang"] * 10
    rise = p.get("Schrittlänge_kurz", 22) * 10
    leg = p.get("Beinlänge", 8) * 10 if boxer else 0
    stretch = p.get("Stretch", 30) / 100.0
    factor = 1 / (1 + stretch * 0.5)

    waist_half = (waist * factor) / 2
    hip_half = (hip * factor) / 2
    crotch_w = hip_half * 0.35

    # Vorderteil (im Stoffbruch links)
    front = [(0, 0), (waist_half, 0)]
    front += smooth_curve((waist_half, 0), (hip_half, rise * 0.5),
                          ctrl=(waist_half + 20, rise * 0.2), steps=10)
    if boxer:
        front.append((hip_half * 0.9, rise + leg))
        front.append((crotch_w, rise + leg))
    else:
        front += smooth_curve((hip_half, rise * 0.5), (crotch_w, rise),
                              ctrl=(hip_half * 0.6, rise * 0.95), steps=12)
    front.append((0, rise + (leg if boxer else 0)))

    front_p = Piece(
        name=f"{label} Vorderteil", outline=front, quantity=1, on_fold=True,
        seam_allowance_mm=8,
        grainline=Grainline((20, 20), (20, rise + leg - 20)),
        fold_lines=[FoldLine((0, 0), (0, rise + leg))],
        notches=[Notch((crotch_w, rise + leg), "Schritt")],
        labels=[TextLabel((waist_half / 2, rise / 2),
                          f"{label.upper()} VORDER 1x im Bruch", 5)])

    # Hinterteil (höher und breiter)
    back_rise = rise * 1.15
    back = [(0, 0), (waist_half + 5, 0)]
    back += smooth_curve((waist_half + 5, 0),
                         (hip_half + 8, rise * 0.6),
                         ctrl=(waist_half + 30, rise * 0.2), steps=10)
    if boxer:
        back.append((hip_half * 0.95, back_rise + leg))
        back.append((crotch_w * 1.1, back_rise + leg))
    else:
        back += smooth_curve((hip_half + 8, rise * 0.6),
                             (crotch_w * 1.1, back_rise),
                             ctrl=(hip_half * 0.6, back_rise * 0.95),
                             steps=12)
    back.append((0, back_rise + (leg if boxer else 0)))

    back_p = Piece(
        name=f"{label} Hinterteil", outline=back, quantity=1, on_fold=True,
        seam_allowance_mm=8,
        grainline=Grainline((20, 30), (20, back_rise + leg - 20)),
        fold_lines=[FoldLine((0, 0), (0, back_rise + leg))],
        notches=[Notch((crotch_w * 1.1, back_rise + leg), "Schritt")],
        labels=[TextLabel((waist_half / 2, rise / 2),
                          f"{label.upper()} HINTER 1x im Bruch", 5)])

    # Schrittfutter
    crotch = Piece(
        name="Zwickel/Schritt",
        outline=[(0, 0), (crotch_w * 2, 0),
                 (crotch_w * 2, 90), (0, 90)],
        quantity=1, seam_allowance_mm=8,
        grainline=Grainline((crotch_w, 8), (crotch_w, 82)),
        labels=[TextLabel((crotch_w, 45), "ZWICKEL 1x (innen Baumwolle)", 4)])

    return [front_p, back_p, crotch]
