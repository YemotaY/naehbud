"""Accessoires: Mütze, Hut, Schal, Handschuhe, Gürtel."""
from __future__ import annotations

import math

from .base import (Pattern, Piece, Grainline, Notch, FoldLine, TextLabel,
                   smooth_curve)


def beanie(p: dict[str, float]) -> list[Piece]:
    head = p["Kopfumfang"] * 10
    height = p["Höhe"] * 10
    stretch = p.get("Stretch", 30) / 100.0
    factor = 1 / (1 + stretch * 0.5)
    w = head * factor / 2
    return [Piece(
        name="Mütze (Beanie)",
        outline=[(0, 0), (w, 0),
                 (w * 0.95, height), (w * 0.5, height + 30),
                 (0, height + 30)],
        quantity=1, on_fold=True, seam_allowance_mm=8,
        grainline=Grainline((20, 20), (20, height - 10)),
        fold_lines=[FoldLine((0, 0), (0, height + 30))],
        notches=[Notch((w, 0), "Stirn"), Notch((0, height + 30), "Spitze")],
        labels=[TextLabel((w / 2, height / 2),
                          "BEANIE - 1x im Stoffbruch", 6),
                TextLabel((w / 2, height / 2 + 14),
                          "(2 Lagen Jersey)", 4)])]


def hat(p: dict[str, float]) -> list[Piece]:
    """Klassischer Hut: Krone (Zylinder) + Kopf-Deckel + Krempe."""
    head = p["Kopfumfang"] * 10
    crown = p["Kronenhöhe"] * 10
    brim = p["Krempenbreite"] * 10
    r_inner = head / (2 * math.pi)
    r_outer = r_inner + brim

    # Krempe als Kreisring (vereinfacht, in 2D als Donut-Ausschnitt)
    pts_outer, pts_inner = [], []
    steps = 32
    for i in range(steps + 1):
        a = 2 * math.pi * i / steps
        pts_outer.append((r_outer + math.cos(a) * r_outer,
                          r_outer + math.sin(a) * r_outer))
    for i in range(steps, -1, -1):
        a = 2 * math.pi * i / steps
        pts_inner.append((r_outer + math.cos(a) * r_inner,
                          r_outer + math.sin(a) * r_inner))
    brim_outline = pts_outer + pts_inner

    brim_p = Piece(
        name="Krempe", outline=brim_outline, quantity=1,
        seam_allowance_mm=10,
        grainline=Grainline((r_outer, 10), (r_outer, r_outer * 2 - 10)),
        labels=[TextLabel((r_outer, r_outer), "KREMPE 1x", 6)])

    # Krone als Rechteck (gerollt)
    crown_p = Piece(
        name="Krone", outline=[(0, 0), (head, 0), (head, crown), (0, crown)],
        quantity=1, seam_allowance_mm=8,
        grainline=Grainline((20, 8), (20, crown - 8)),
        labels=[TextLabel((head / 2, crown / 2), "KRONE 1x", 6)])

    # Deckel
    pts = []
    for i in range(steps + 1):
        a = 2 * math.pi * i / steps
        pts.append((r_inner + math.cos(a) * r_inner,
                    r_inner + math.sin(a) * r_inner))
    top_p = Piece(
        name="Deckel", outline=pts, quantity=1, seam_allowance_mm=8,
        grainline=Grainline((r_inner, 10), (r_inner, r_inner * 2 - 10)),
        labels=[TextLabel((r_inner, r_inner), "DECKEL 1x", 5)])

    return [brim_p, crown_p, top_p]


def scarf(p: dict[str, float]) -> list[Piece]:
    length = p["Länge"] * 10
    width = p["Breite"] * 10
    return [Piece(
        name="Schal", outline=[(0, 0), (length, 0), (length, width),
                                (0, width)],
        quantity=1, on_fold=True, seam_allowance_mm=10,
        grainline=Grainline((20, width / 2),
                            (length - 20, width / 2)),
        fold_lines=[FoldLine((0, width / 2), (length, width / 2))],
        labels=[TextLabel((length / 2, width / 2),
                          "SCHAL - im Stoffbruch lange Seite", 7),
                TextLabel((length / 2, width / 2 + 14),
                          "Saum 10 mm", 4)])]


def gloves(p: dict[str, float]) -> list[Piece]:
    """Vereinfachter Fäustling-/Handschuh-Schnitt."""
    hand_circ = p["Handumfang"] * 10
    hand_len = p["Handlänge"] * 10
    cuff = p.get("Bündchen", 5) * 10
    half = hand_circ / 2
    out = [(0, 0), (half * 0.4, -10), (half, 20)]
    out += smooth_curve((half, 20), (half, hand_len),
                        ctrl=(half * 1.15, hand_len * 0.6), steps=12)
    out += smooth_curve((half, hand_len), (0, hand_len),
                        ctrl=(half * 0.5, hand_len * 1.15), steps=12)
    out.append((0, cuff))
    glove = Piece(
        name="Handschuh", outline=out, quantity=4, mirror=True,
        seam_allowance_mm=6,
        grainline=Grainline((half / 2, 30), (half / 2, hand_len - 30)),
        notches=[Notch((half * 0.4, -10), "Daumenansatz"),
                 Notch((half, 20), "Daumenspitze")],
        labels=[TextLabel((half / 2, hand_len / 2),
                          "HANDSCHUH 2x je Seite", 6),
                TextLabel((half / 2, hand_len / 2 + 14),
                          "(also 4x gegengl.)", 4)])
    # Daumen
    thumb_l = hand_len * 0.4
    thumb_w = half * 0.45
    thumb = Piece(
        name="Daumen",
        outline=[(0, 0), (thumb_w, 0), (thumb_w * 0.9, thumb_l),
                 (0, thumb_l)],
        quantity=4, mirror=True, seam_allowance_mm=6,
        grainline=Grainline((thumb_w / 2, 8), (thumb_w / 2, thumb_l - 8)),
        labels=[TextLabel((thumb_w / 2, thumb_l / 2),
                          "DAUMEN 4x gegengl.", 5)])
    return [glove, thumb]


def belt(p: dict[str, float]) -> list[Piece]:
    waist = p["Taillenumfang"] * 10
    width = p["Breite"] * 10
    length = waist + 250  # Überschuss für Schließe
    holes = []
    # 5 Lochmarkierungen
    for i in range(5):
        x = waist - 50 + i * 25
        holes.append([(x - 3, width / 2 - 3), (x + 3, width / 2 - 3),
                      (x + 3, width / 2 + 3), (x - 3, width / 2 + 3),
                      (x - 3, width / 2 - 3)])
    return [Piece(
        name="Gürtel",
        outline=[(0, 0), (length, 0), (length + 20, width / 2),
                 (length, width), (0, width)],
        quantity=1, seam_allowance_mm=6,
        grainline=Grainline((20, width / 2), (length - 20, width / 2)),
        labels=[TextLabel((length / 2, width / 2),
                          "GÜRTEL 1x (2 Lagen + Einlage)", 6)],
        internal_lines=holes)]
