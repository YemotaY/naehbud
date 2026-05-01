"""Rock - A-Linien-Schnitt mit konfigurierbarer Länge."""
from __future__ import annotations

from typing import Any
import math

from .base import Pattern, Piece, Grainline, Notch, FoldLine, TextLabel, Dart


def skirt_pieces(p: dict[str, float], **opts: Any) -> list[Piece]:
    label = opts.get("garment_label", "ROCK")
    length_cm = p["Länge"] * 10
    waist = p["Taillenumfang"] * 10
    hip = p["Hüftumfang"] * 10
    hem_extra_cm = p.get("Saumweite_extra", 20) * 10  # Mehrweite am Saum
    waistband_cm = opts.get("waistband_cm", 4)

    waist_q = waist / 4 + 5
    hip_q = hip / 4 + 5
    hip_y = 200  # 20cm unter Taille
    hem_q = hip_q + hem_extra_cm / 4
    pieces = []

    # Vorder- und Hinterteil identisch (Vorder im Bruch, Hinter mit Naht)
    def panel(name, dart=False):
        outline = [(0, 0), (waist_q, 0),
                   (hip_q, hip_y), (hem_q, length_cm),
                   (0, length_cm)]
        darts = []
        if dart:
            darts = [Dart(apex=(waist_q * 0.55, 90),
                          leg_a=(waist_q * 0.55 - 10, 0),
                          leg_b=(waist_q * 0.55 + 10, 0), label="Abnäher")]
        return Piece(
            name=name, outline=outline, quantity=1, on_fold=True,
            seam_allowance_mm=12,
            grainline=Grainline((30, 30), (30, length_cm - 30)),
            fold_lines=[FoldLine((0, 0), (0, length_cm))],
            notches=[Notch((hip_q, hip_y), "Hüfte")],
            darts=darts,
            labels=[TextLabel((waist_q / 2, 60),
                              f"{label.upper()} {name.upper()}", 7),
                    TextLabel((waist_q / 2, 80), "1x im Stoffbruch", 5)],
            internal_lines=[[(0, hip_y), (hip_q, hip_y)]])

    pieces.append(panel("Vorderteil", dart=True))
    pieces.append(panel("Rückenteil", dart=True))

    # Bund
    if waistband_cm > 0:
        bh = waistband_cm * 10
        pieces.append(Piece(
            name="Bund", outline=[(0, 0), (waist + 10, 0),
                                  (waist + 10, bh), (0, bh)],
            quantity=1, on_fold=True, seam_allowance_mm=10,
            grainline=Grainline((20, 5), (20, bh - 5)),
            fold_lines=[FoldLine((0, bh / 2), (waist + 10, bh / 2))],
            labels=[TextLabel(((waist + 10) / 2, bh / 2),
                              "BUND - im Stoffbruch", 6)]))
    return pieces
