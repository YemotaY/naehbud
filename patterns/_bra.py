"""BH/Bustier - stark vereinfacht: 2 Cups, Mittelteil, Rückenband."""
from __future__ import annotations

from typing import Any
import math

from .base import Pattern, Piece, Grainline, Notch, FoldLine, TextLabel


def bra_pieces(p: dict[str, float], **opts: Any) -> list[Piece]:
    label = opts.get("garment_label", "BH")
    bustier = opts.get("bustier", False)

    underbust = p["Unterbrustumfang"] * 10
    bust = p["Brustumfang"] * 10
    cup_radius = max(80, (bust - underbust) * 0.6)
    band_h = (p.get("Bandhöhe", 4) * 10
              if not bustier else p.get("Länge", 25) * 10)

    # Cup als Halbkreis-Sektor (ein Stück, oben Rand gerade)
    cup_pts = []
    steps = 24
    for i in range(steps + 1):
        a = math.pi * i / steps
        cup_pts.append((cup_radius + math.cos(a) * cup_radius,
                        cup_radius - math.sin(a) * cup_radius * 0.85))
    cup = Piece(
        name="Cup", outline=cup_pts, quantity=2, mirror=True,
        seam_allowance_mm=8,
        grainline=Grainline((cup_radius, 10), (cup_radius, cup_radius - 5)),
        notches=[Notch((cup_radius, cup_radius), "Brustpunkt"),
                 Notch((0, cup_radius), "Innen"),
                 Notch((cup_radius * 2, cup_radius), "Außen")],
        labels=[TextLabel((cup_radius, cup_radius * 0.5),
                          f"{label.upper()} CUP", 7),
                TextLabel((cup_radius, cup_radius * 0.5 + 14),
                          "2x gegengleich", 5)])

    # Mittelsteg
    center = Piece(
        name="Mittelsteg",
        outline=[(0, 0), (40, 0), (50, band_h), (-10, band_h)],
        quantity=1, on_fold=False, seam_allowance_mm=8,
        grainline=Grainline((20, 8), (20, band_h - 8)),
        labels=[TextLabel((20, band_h / 2), "MITTELSTEG 1x", 5)])

    # Rückenband
    back_w = (underbust * 0.45)
    back = Piece(
        name="Rückenband",
        outline=[(0, 0), (back_w, 0), (back_w, band_h), (0, band_h)],
        quantity=2, mirror=True, seam_allowance_mm=8,
        grainline=Grainline((20, 8), (20, band_h - 8)),
        labels=[TextLabel((back_w / 2, band_h / 2),
                          "RÜCKENBAND 2x gegengl.", 5)])

    pieces = [cup, center, back]

    # Träger
    strap = Piece(
        name="Träger",
        outline=[(0, 0), (25, 0), (25, 350), (0, 350)],
        quantity=2, seam_allowance_mm=6,
        grainline=Grainline((12, 10), (12, 340)),
        labels=[TextLabel((12, 175), "TRÄGER 2x", 5)])
    pieces.append(strap)

    return pieces
