"""Sockenschnitt - bleibt eigenständig (nicht aus _bottom)."""
from __future__ import annotations

from .base import (Pattern, Piece, Grainline, Notch, FoldLine, TextLabel,
                   smooth_curve)


def draft(p: dict[str, float]) -> Pattern:
    foot_len = p["Fußlänge"] * 10
    foot_circ = p["Fußumfang"] * 10
    calf = p["Wadenumfang"] * 10
    shaft = p["Schafthöhe"] * 10
    stretch = p["Stretch"] / 100.0

    factor = 1 / (1 + stretch * 0.6)
    sole_w = max(35, (foot_circ * factor) / 4)
    upper_w_top = (calf * factor) / 2
    upper_w_foot = (foot_circ * factor) / 2

    sole_outline = []
    sole_outline += smooth_curve((0, 0), (sole_w * 2, 0),
                                 ctrl=(sole_w, -sole_w * 0.6), steps=20)
    sole_outline += smooth_curve((sole_w * 2, 0), (sole_w * 2, foot_len),
                                 ctrl=(sole_w * 2.1, foot_len * 0.5), steps=4)
    sole_outline += smooth_curve((sole_w * 2, foot_len), (0, foot_len),
                                 ctrl=(sole_w, foot_len + sole_w * 0.7),
                                 steps=20)
    sole_outline += smooth_curve((0, foot_len), (0, 0),
                                 ctrl=(-sole_w * 0.1, foot_len * 0.5), steps=4)

    sole = Piece(
        name="Sohle", outline=sole_outline, quantity=2, mirror=True,
        seam_allowance_mm=6,
        grainline=Grainline((sole_w, 30), (sole_w, foot_len - 30)),
        notches=[Notch((sole_w, 0), "Zehe"),
                 Notch((sole_w, foot_len), "Ferse"),
                 Notch((0, foot_len * 0.55), "Knöchel"),
                 Notch((sole_w * 2, foot_len * 0.55), "Knöchel")],
        labels=[TextLabel((sole_w, foot_len * 0.5), "SOHLE", 8),
                TextLabel((sole_w, foot_len * 0.5 + 16),
                          "2x gegengleich", 5)])

    upper_outline = [(0, 0), (upper_w_top, 0),
                     (upper_w_foot, shaft),
                     (upper_w_foot * 0.95, shaft + foot_len * 0.55),
                     (sole_w * 1.1, shaft + foot_len * 0.95),
                     (sole_w, shaft + foot_len),
                     (0, shaft + foot_len)]
    upper = Piece(
        name="Schaft/Spann", outline=upper_outline, quantity=1, on_fold=True,
        seam_allowance_mm=6,
        grainline=Grainline((upper_w_top * 0.5, 20),
                            (sole_w * 0.5, shaft + foot_len - 20)),
        fold_lines=[FoldLine((0, 0), (0, shaft + foot_len))],
        notches=[Notch((upper_w_foot, shaft), "Knöchel"),
                 Notch((sole_w, shaft + foot_len), "Zehe")],
        labels=[TextLabel((upper_w_top * 0.5, shaft * 0.5), "SCHAFT", 7),
                TextLabel((upper_w_top * 0.5, shaft * 0.5 + 14),
                          "1x im Bruch", 5),
                TextLabel((upper_w_top * 0.5, shaft * 0.5 + 28),
                          f"Stretch {int(stretch*100)}%", 5)],
        internal_lines=[[(0, shaft), (upper_w_foot, shaft)]])

    return Pattern(
        name=f"Socken Gr.{int(foot_len/10)}",
        pieces=[sole, upper], measurements=p,
        description="Stretch-Socken: Sohle + Schaft im Stoffbruch.")
