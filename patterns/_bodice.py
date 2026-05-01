"""Universelle Top-Engine - erzeugt Schnittteile für jedes Oberteil.

Optionen (alle keyword-only):
  sleeve_length_cm      : Override Ärmellänge in cm (sonst Param 'Armlänge')
  sleeve_length_factor  : zusätzlicher Faktor (Default 1.0)
  body_length_factor    : 1.0 = Hüfte, 1.2 = Tunika, 1.4 = Kleid, 0.7 = Crop
  fit_ease_extra_cm     : zusätzliche Lockerheit in cm
  neckline              : 'round'|'v'|'turtle'|'collar'|'polo'|'hood'|'scoop'
  front_open            : True = Vorderteil 2x (nicht im Bruch) + Knopfleiste
  sleeveless            : True = kein Ärmel
  waist_rib             : Saumbündchen (cm; 0 = aus)
  cuff_rib              : Ärmelbündchen (cm; 0 = aus)
  pocket                : 'kangaroo'|'patch'|None
  collar_height_cm      : Höhe Kragen / Rollkragen
  garment_label         : interner Beschriftungs-Text
"""
from __future__ import annotations

from typing import Any

from .base import (Pattern, Piece, Grainline, Notch, FoldLine, Dart, TextLabel,
                   smooth_curve)


def top_pieces(p: dict[str, float], **opts: Any) -> list[Piece]:
    label = opts.get("garment_label", "TOP")
    body_factor = opts.get("body_length_factor", 1.0)
    sleeve_factor = opts.get("sleeve_length_factor", 1.0)
    fit_extra = opts.get("fit_ease_extra_cm", 0) * 10
    neckline = opts.get("neckline", "round")
    front_open = opts.get("front_open", False)
    sleeveless = opts.get("sleeveless", False)
    waist_rib = opts.get("waist_rib", 0) * 10
    cuff_rib = opts.get("cuff_rib", 0) * 10
    pocket = opts.get("pocket")
    collar_h = opts.get("collar_height_cm", 6) * 10

    chest = p["Brustumfang"] * 10
    hip = p.get("Hüftumfang", p["Brustumfang"] + 4) * 10
    back_len = p["Rückenlänge"] * 10 * body_factor
    shoulder = p["Schulterbreite"] * 10
    sleeve_cm = opts.get("sleeve_length_cm", p.get("Armlänge", 0))
    sleeve = sleeve_cm * 10 * sleeve_factor
    neck = p["Halsumfang"] * 10
    ease = (p.get("Lockerheit", 8) * 10) + fit_extra
    waist = p.get("Taillenumfang", chest / 10 - 8) * 10

    chest_half = (chest + ease) / 4
    waist_half = (waist + ease) / 4
    hip_half = (hip + ease) / 4
    shoulder_half = shoulder / 2
    neck_w = neck / 6

    if neckline == "v":
        neck_d_back, neck_d_front = 25, neck / 4 + 30
    elif neckline == "scoop":
        neck_d_back, neck_d_front = 30, neck / 8 + 50
        neck_w *= 1.2
    elif neckline == "turtle":
        neck_d_back, neck_d_front = 18, 22
        neck_w *= 0.95
    elif neckline in ("collar", "polo", "hood"):
        neck_d_back, neck_d_front = 25, neck / 12 + 30
        if neckline == "hood":
            neck_w *= 1.05
    else:
        neck_d_back, neck_d_front = 25, neck / 12 + 30

    armhole_depth = back_len * 0.27
    waist_y = back_len * 0.55
    hem_y = back_len

    # Rückenteil
    back_outline = [(0.0, 0.0)]
    back_outline += smooth_curve((0.0, neck_d_back), (neck_w, 0.0),
                                 ctrl=(neck_w * 0.4, neck_d_back * 0.2),
                                 steps=10)
    back_outline.append((shoulder_half, 15))
    back_outline += smooth_curve((shoulder_half, 15),
                                 (chest_half, armhole_depth),
                                 ctrl=(chest_half - 30, armhole_depth - 60),
                                 steps=12)
    back_outline.append((chest_half, armhole_depth))
    back_outline.append((waist_half, waist_y))
    back_outline.append((hip_half, hem_y - waist_rib))
    back_outline.append((hip_half, hem_y))
    back_outline.append((0.0, hem_y))

    back = Piece(
        name=f"{label} Rückenteil",
        outline=back_outline, quantity=1, on_fold=True,
        seam_allowance_mm=10,
        grainline=Grainline((30, 40), (30, hem_y - 40)),
        fold_lines=[FoldLine((0, 0), (0, hem_y))],
        notches=[Notch((chest_half, armhole_depth), "Brust"),
                 Notch((waist_half, waist_y), "Taille"),
                 Notch((hip_half, hem_y - waist_rib), "Hüfte")],
        labels=[TextLabel((chest_half / 2, 60), f"{label.upper()} RÜCKEN", 8),
                TextLabel((chest_half / 2, 80), "1x im Stoffbruch", 5)],
        internal_lines=[[(0, armhole_depth), (chest_half, armhole_depth)],
                        [(0, waist_y), (waist_half, waist_y)]],
    )

    # Vorderteil
    front_outline = [(0.0, 0.0)]
    if neckline == "v":
        front_outline.append((0.0, neck_d_front))
        front_outline.append((neck_w, 0.0))
    else:
        front_outline += smooth_curve((0.0, neck_d_front), (neck_w, 0.0),
                                      ctrl=(neck_w * 0.5, neck_d_front * 0.4),
                                      steps=12)
    front_outline.append((shoulder_half, 15))
    front_outline += smooth_curve((shoulder_half, 15),
                                  (chest_half, armhole_depth),
                                  ctrl=(chest_half - 30, armhole_depth - 50),
                                  steps=12)
    front_outline.append((chest_half, armhole_depth))
    front_outline.append((waist_half, waist_y))
    front_outline.append((hip_half, hem_y - waist_rib))
    front_outline.append((hip_half, hem_y))
    front_outline.append((0.0, hem_y))

    pieces: list[Piece] = [back]

    if front_open:
        placket = 30
        open_outline = []
        for x, y in front_outline:
            open_outline.append((-placket if x == 0 else x, y))
        open_outline[0] = (-placket, 0)
        open_outline[-1] = (-placket, hem_y)
        pieces.append(Piece(
            name=f"{label} Vorderteil",
            outline=open_outline, quantity=2, mirror=True,
            seam_allowance_mm=10,
            grainline=Grainline((30, 40), (30, hem_y - 40)),
            notches=[Notch((chest_half, armhole_depth), "Brust"),
                     Notch((waist_half, waist_y), "Taille")],
            labels=[TextLabel((chest_half / 2, 60),
                              f"{label.upper()} VORDER (offen)", 7),
                    TextLabel((chest_half / 2, 80),
                              f"2x gegengl. - Beleg {placket}mm", 5)],
            internal_lines=[[(0, 0), (0, hem_y)],
                            [(0, armhole_depth), (chest_half, armhole_depth)],
                            [(0, waist_y), (waist_half, waist_y)]],
        ))
    else:
        pieces.append(Piece(
            name=f"{label} Vorderteil",
            outline=front_outline, quantity=1, on_fold=True,
            seam_allowance_mm=10,
            grainline=Grainline((30, 40), (30, hem_y - 40)),
            fold_lines=[FoldLine((0, 0), (0, hem_y))],
            notches=[Notch((chest_half, armhole_depth), "Brust"),
                     Notch((waist_half, waist_y), "Taille"),
                     Notch((hip_half, hem_y - waist_rib), "Hüfte")],
            labels=[TextLabel((chest_half / 2, 60),
                              f"{label.upper()} VORDER", 8),
                    TextLabel((chest_half / 2, 80), "1x im Stoffbruch", 5)],
            internal_lines=[[(0, armhole_depth), (chest_half, armhole_depth)],
                            [(0, waist_y), (waist_half, waist_y)]],
        ))

    # Ärmel
    if not sleeveless and sleeve > 30:
        sleeve_cap = armhole_depth * 0.85
        sleeve_top_w = (chest + ease) / 6
        cuff_w = sleeve_top_w * (0.7 if sleeve > 350 else 0.95)
        cx = sleeve_top_w
        sleeve_outline = []
        sleeve_outline += smooth_curve((0.0, sleeve_cap), (cx, 0.0),
                                       ctrl=(cx * 0.5, sleeve_cap * 0.3),
                                       steps=14)
        sleeve_outline += smooth_curve((cx, 0.0), (cx * 2, sleeve_cap),
                                       ctrl=(cx * 1.5, sleeve_cap * 0.3),
                                       steps=14)
        sleeve_outline.append((cx + cuff_w, sleeve_cap + sleeve))
        sleeve_outline.append((cx - cuff_w, sleeve_cap + sleeve))
        sleeve_outline.append((0.0, sleeve_cap))
        pieces.append(Piece(
            name=f"{label} Ärmel",
            outline=sleeve_outline, quantity=2, mirror=True,
            seam_allowance_mm=10,
            grainline=Grainline((cx, 30), (cx, sleeve_cap + sleeve - 30)),
            notches=[Notch((cx, 0), "Schulter"),
                     Notch((cx * 0.5, sleeve_cap * 0.5), "vorne (1)"),
                     Notch((cx * 1.5, sleeve_cap * 0.5), "hinten (2)")],
            labels=[TextLabel((cx, sleeve_cap * 0.6),
                              f"{label.upper()} ÄRMEL", 7),
                    TextLabel((cx, sleeve_cap * 0.6 + 18),
                              "2x gegengleich", 5)],
            internal_lines=[[(0, sleeve_cap), (cx * 2, sleeve_cap)]],
        ))

    # Halsabschluss
    if neckline == "collar":
        cw = neck + 20
        pieces.append(Piece(
            name="Kragen",
            outline=[(0, 0), (cw, 0), (cw - 15, collar_h * 1.2),
                     (15, collar_h * 1.2)],
            quantity=1, on_fold=True, seam_allowance_mm=8,
            grainline=Grainline((cw / 2, 10), (cw / 2, collar_h * 1.2 - 10)),
            fold_lines=[FoldLine((0, collar_h * 0.6), (cw, collar_h * 0.6))],
            labels=[TextLabel((cw / 2, collar_h * 0.6),
                              "KRAGEN - im Stoffbruch", 6)]))
    elif neckline == "polo":
        cw = neck * 0.6
        pieces.append(Piece(
            name="Polo-Kragen",
            outline=[(0, 0), (cw, 0), (cw - 10, collar_h),
                     (10, collar_h)],
            quantity=1, on_fold=True, seam_allowance_mm=8,
            grainline=Grainline((cw / 2, 8), (cw / 2, collar_h - 8)),
            labels=[TextLabel((cw / 2, collar_h / 2),
                              "POLO-KRAGEN + Knopfleiste", 5)]))
    elif neckline == "turtle":
        rw = neck * 0.85
        rh = max(collar_h * 2, 120)
        pieces.append(Piece(
            name="Rollkragen",
            outline=[(0, 0), (rw, 0), (rw, rh), (0, rh)],
            quantity=1, on_fold=True, seam_allowance_mm=8,
            grainline=Grainline((rw / 2, 8), (rw / 2, rh - 8)),
            fold_lines=[FoldLine((0, rh / 2), (rw, rh / 2))],
            labels=[TextLabel((rw / 2, rh / 2), "ROLLKRAGEN", 6)]))
    elif neckline == "hood":
        hw = neck * 0.8
        hh = neck * 1.1
        hood_out = [(0, 0), (hw * 0.6, 0)]
        hood_out += smooth_curve((hw * 0.6, 0), (hw, hh * 0.5),
                                 ctrl=(hw * 1.1, hh * 0.1), steps=14)
        hood_out += smooth_curve((hw, hh * 0.5), (hw * 0.5, hh),
                                 ctrl=(hw * 1.1, hh * 0.95), steps=14)
        hood_out.append((0, hh))
        pieces.append(Piece(
            name="Kapuze", outline=hood_out, quantity=2, mirror=True,
            seam_allowance_mm=10,
            grainline=Grainline((20, 40), (20, hh - 40)),
            notches=[Notch((hw * 0.5, hh), "Halsanschluss")],
            labels=[TextLabel((hw / 2, hh / 2), "KAPUZE", 7),
                    TextLabel((hw / 2, hh / 2 + 14), "2x gegengl.", 5)]))
    elif not front_open:
        rib_w = neck * 0.85
        rib_h = 60
        pieces.append(Piece(
            name="Halsbündchen",
            outline=[(0, 0), (rib_w, 0), (rib_w, rib_h), (0, rib_h)],
            quantity=1, on_fold=True, seam_allowance_mm=8,
            grainline=Grainline((rib_w / 2, 8), (rib_w / 2, rib_h - 8)),
            fold_lines=[FoldLine((0, rib_h / 2), (rib_w, rib_h / 2))],
            labels=[TextLabel((rib_w / 2, rib_h / 2),
                              "HALSBÜNDCHEN - dehnen", 5)]))

    # Saum-/Ärmelbündchen
    if waist_rib > 0:
        rb_w = hip * 0.9
        pieces.append(Piece(
            name="Saumbündchen",
            outline=[(0, 0), (rb_w, 0), (rb_w, waist_rib * 2),
                     (0, waist_rib * 2)],
            quantity=1, on_fold=True, seam_allowance_mm=8,
            grainline=Grainline((rb_w / 2, 8),
                                (rb_w / 2, waist_rib * 2 - 8)),
            fold_lines=[FoldLine((0, waist_rib), (rb_w, waist_rib))],
            labels=[TextLabel((rb_w / 2, waist_rib),
                              "SAUMBÜNDCHEN - im Bruch", 5)]))
    if cuff_rib > 0 and not sleeveless and sleeve > 30:
        ab_w = (chest + ease) / 6 * 1.3
        pieces.append(Piece(
            name="Ärmelbündchen",
            outline=[(0, 0), (ab_w, 0), (ab_w, cuff_rib * 2),
                     (0, cuff_rib * 2)],
            quantity=2, on_fold=True, seam_allowance_mm=8,
            grainline=Grainline((ab_w / 2, 8),
                                (ab_w / 2, cuff_rib * 2 - 8)),
            fold_lines=[FoldLine((0, cuff_rib), (ab_w, cuff_rib))],
            labels=[TextLabel((ab_w / 2, cuff_rib),
                              "ÄRMELBÜNDCHEN - 2x", 5)]))

    # Tasche
    if pocket == "kangaroo":
        pw = chest_half * 1.3
        ph = back_len * 0.25
        pieces.append(Piece(
            name="Kängurutasche",
            outline=[(0, 0), (pw, 0), (pw - 30, ph), (30, ph)],
            quantity=1, seam_allowance_mm=10,
            grainline=Grainline((pw / 2, 10), (pw / 2, ph - 10)),
            labels=[TextLabel((pw / 2, ph / 2), "KÄNGURUTASCHE 1x", 6)]))
    elif pocket == "patch":
        pw = chest_half * 0.4
        ph = pw * 1.2
        pieces.append(Piece(
            name="Aufgesetzte Tasche",
            outline=[(0, 0), (pw, 0), (pw, ph), (0, ph)],
            quantity=2, seam_allowance_mm=10,
            grainline=Grainline((pw / 2, 8), (pw / 2, ph - 8)),
            labels=[TextLabel((pw / 2, ph / 2), "TASCHE 2x", 5)]))

    return pieces


# Backward-Compat
def bodice_pieces(p, *, sleeve_long, with_collar, garment_label,
                  ribbing_h: float = 0.0):
    return top_pieces(
        p, garment_label=garment_label,
        sleeve_length_factor=1.0 if sleeve_long else 0.4,
        neckline="collar" if with_collar else "round",
        waist_rib=ribbing_h / 10, cuff_rib=ribbing_h / 10,
    )
