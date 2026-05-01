"""Universelle Bottom-Engine - Hose, Leggings, Shorts, Jogger, Jeans, Chino.

Optionen:
  length_factor      : 1.0 lang, 0.5 short, 0.7 capri
  hem_factor         : 1.0 normal, 0.55 leggings/skinny, 1.3 wide
  cuff_rib_cm        : Bündchen am Beinende (Jogger)
  waistband_cm       : Höhe Bund (Default 4)
  fly                : True = Reißverschluss-Markierung
  back_pocket        : True = Gesäßtasche
  side_pocket        : True = seitliche Tasche
  bib                : True = Latz oben (Latzhose)
  garment_label      : Beschriftung
"""
from __future__ import annotations

from typing import Any

from .base import Piece, Grainline, Notch, FoldLine, Dart, TextLabel


def bottom_pieces(p: dict[str, float], **opts: Any) -> list[Piece]:
    label = opts.get("garment_label", "HOSE")
    length_factor = opts.get("length_factor", 1.0)
    hem_factor = opts.get("hem_factor", 1.0)
    cuff_rib = opts.get("cuff_rib_cm", 0) * 10
    waistband_cm = opts.get("waistband_cm", 4)
    fly = opts.get("fly", False)
    back_pocket = opts.get("back_pocket", False)
    side_pocket = opts.get("side_pocket", False)
    bib = opts.get("bib", False)

    waist = p["Taillenumfang"] * 10
    hip = p["Hüftumfang"] * 10
    inseam = p["Schrittlänge"] * 10 * length_factor
    outseam = p["Außennaht"] * 10 * length_factor
    leg_bottom = p["Beinweite_unten"] * 10 * hem_factor
    ease = p.get("Lockerheit", 4) * 10

    rise = outseam - inseam
    hip_q = (hip + ease) / 4
    waist_q = (waist + ease) / 4
    crotch_extension_front = hip / 20
    crotch_extension_back = hip / 10
    leg_half = leg_bottom / 2
    knee_y = rise + (inseam * 0.5)
    leg_bottom_y = rise + inseam
    hip_y = rise * 0.45

    # Vorderhose
    waist_left = (0.0, 0.0)
    waist_right = (waist_q, 0.0)
    hip_left = (-(hip_q - waist_q) * 0.3, hip_y)
    hip_right = (hip_q - (hip_q - waist_q) * 0.3, hip_y)
    crotch_left = (hip_left[0], rise)
    crotch_inner = (hip_q + crotch_extension_front, rise)
    knee_outer = (hip_left[0] + (leg_half * 1.1 - hip_left[0]) * 0.4, knee_y)
    knee_inner = (crotch_inner[0]
                  - (crotch_inner[0] - leg_half * 1.1) * 0.6, knee_y)
    bottom_outer = (waist_q / 2 - leg_half / 2, leg_bottom_y)
    bottom_inner = (waist_q / 2 + leg_half / 2, leg_bottom_y)
    front_outline = [waist_left, hip_left, crotch_left, knee_outer,
                     bottom_outer, bottom_inner, knee_inner, crotch_inner,
                     waist_right]

    front_labels = [TextLabel((waist_q / 2, 20),
                              f"{label.upper()} VORDER", 8),
                    TextLabel((waist_q / 2, 40), "2x gegengleich", 5)]
    front_internal = [[hip_left, hip_right], [knee_outer, knee_inner]]
    if fly:
        front_internal.append([(waist_right[0] - 30, 5),
                               (waist_right[0] - 30, rise * 0.7)])
        front_labels.append(TextLabel((waist_right[0] - 28, rise * 0.4),
                                      "Reißverschluss", 4))
    if side_pocket:
        front_internal.append([(hip_left[0] + 10, 30),
                               (knee_outer[0] - 20, hip_y + 30)])
        front_labels.append(TextLabel((hip_left[0] + 10, hip_y + 35),
                                      "Seitentasche", 4))

    front = Piece(
        name=f"{label} Vorderhose", outline=front_outline,
        quantity=2, mirror=True, seam_allowance_mm=12,
        grainline=Grainline(((waist_left[0] + waist_right[0]) / 2, 30),
                            ((bottom_outer[0] + bottom_inner[0]) / 2,
                             leg_bottom_y - 30)),
        notches=[Notch(hip_left, "Hüfte"), Notch(hip_right, "Hüfte"),
                 Notch(knee_outer, "Knie"), Notch(knee_inner, "Knie")],
        labels=front_labels, internal_lines=front_internal,
    )

    # Hinterhose
    back_waist_left = (0.0, 0.0)
    back_waist_right = (waist_q + 20, -10)
    back_hip_left = (-(hip_q - waist_q) * 0.4, hip_y)
    back_hip_right = (hip_q + 10, hip_y)
    back_crotch_left = (back_hip_left[0] - 5, rise)
    back_crotch_inner = (hip_q + crotch_extension_back, rise + 5)
    back_knee_outer = (back_hip_left[0]
                       + (leg_half * 1.2 - back_hip_left[0]) * 0.4, knee_y)
    back_knee_inner = (back_crotch_inner[0]
                       - (back_crotch_inner[0] - leg_half * 1.2) * 0.6,
                       knee_y)
    back_bottom_outer = (waist_q / 2 - leg_half * 1.1 / 2, leg_bottom_y)
    back_bottom_inner = (waist_q / 2 + leg_half * 1.1 / 2, leg_bottom_y)
    back_outline = [back_waist_left, back_hip_left, back_crotch_left,
                    back_knee_outer, back_bottom_outer, back_bottom_inner,
                    back_knee_inner, back_crotch_inner, back_waist_right]

    dart_x = (back_waist_left[0] + back_waist_right[0]) / 2
    back_labels = [TextLabel((dart_x, 70), f"{label.upper()} HINTER", 8),
                   TextLabel((dart_x, 90), "2x gegengleich", 5)]
    back_internal = [[back_hip_left, back_hip_right],
                     [back_knee_outer, back_knee_inner]]
    if back_pocket:
        bp_x = dart_x + 10
        back_internal.append([(bp_x - 60, 100), (bp_x + 60, 100),
                              (bp_x + 60, 170), (bp_x - 60, 170),
                              (bp_x - 60, 100)])
        back_labels.append(TextLabel((bp_x - 50, 135), "Gesäßtasche", 4))

    back = Piece(
        name=f"{label} Hinterhose", outline=back_outline,
        quantity=2, mirror=True, seam_allowance_mm=12,
        grainline=Grainline((dart_x, 40),
                            ((back_bottom_outer[0] + back_bottom_inner[0]) / 2,
                             leg_bottom_y - 30)),
        notches=[Notch(back_hip_left, "Hüfte"),
                 Notch(back_hip_right, "Hüfte"),
                 Notch(back_knee_outer, "Knie"),
                 Notch(back_knee_inner, "Knie"),
                 Notch(back_crotch_inner, "Schritt")],
        darts=[Dart(apex=(dart_x, 110),
                    leg_a=(dart_x - 12, -3), leg_b=(dart_x + 12, -3),
                    label="Gesäßabnäher")],
        labels=back_labels, internal_lines=back_internal,
    )

    pieces = [front, back]

    # Bund
    if waistband_cm > 0:
        bh = waistband_cm * 10
        pieces.append(Piece(
            name="Bund", outline=[(0, 0), (waist + ease, 0),
                                  (waist + ease, bh), (0, bh)],
            quantity=1, on_fold=True, seam_allowance_mm=10,
            grainline=Grainline((20, 5), (20, bh - 5)),
            fold_lines=[FoldLine((0, bh / 2), (waist + ease, bh / 2))],
            labels=[TextLabel(((waist + ease) / 2, bh / 2),
                              "BUND - im Stoffbruch", 6)]))

    # Beinbündchen (Jogger)
    if cuff_rib > 0:
        cw = leg_bottom * 0.9
        pieces.append(Piece(
            name="Beinbündchen",
            outline=[(0, 0), (cw, 0), (cw, cuff_rib * 2),
                     (0, cuff_rib * 2)],
            quantity=2, on_fold=True, seam_allowance_mm=8,
            grainline=Grainline((cw / 2, 8), (cw / 2, cuff_rib * 2 - 8)),
            fold_lines=[FoldLine((0, cuff_rib), (cw, cuff_rib))],
            labels=[TextLabel((cw / 2, cuff_rib),
                              "BEINBÜNDCHEN - 2x im Bruch", 5)]))

    # Latz (Latzhose)
    if bib:
        bw = waist_q * 1.2
        bh = 280
        pieces.append(Piece(
            name="Latz", outline=[(0, 0), (bw, 0), (bw, bh),
                                  (bw * 0.7, bh + 30),
                                  (bw * 0.3, bh + 30), (0, bh)],
            quantity=1, on_fold=True, seam_allowance_mm=10,
            grainline=Grainline((20, 20), (20, bh - 20)),
            fold_lines=[FoldLine((0, 0), (0, bh + 30))],
            labels=[TextLabel((bw / 2, bh / 2), "LATZ - im Stoffbruch", 6)]))
        # Träger
        pieces.append(Piece(
            name="Träger", outline=[(0, 0), (40, 0), (40, 600), (0, 600)],
            quantity=2, seam_allowance_mm=8,
            grainline=Grainline((20, 20), (20, 580)),
            labels=[TextLabel((20, 300), "TRÄGER 2x", 5)]))

    return pieces
