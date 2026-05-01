"""Strumpfhose - Hose-Form aus Stretchstoff, sehr eng."""
from __future__ import annotations

from .base import Pattern, Piece, Grainline, Notch, FoldLine, TextLabel
from . import _bottom


def tights_pieces(p, **opts):
    sheer = opts.get("sheer", False)
    p2 = dict(p)
    # Hohe Negativ-Ease via Lockerheit -2
    p2.setdefault("Lockerheit", -4)
    pieces = _bottom.bottom_pieces(
        p2,
        garment_label=opts.get("garment_label", "STRUMPFHOSE"),
        length_factor=1.0, hem_factor=0.45,
        cuff_rib_cm=0, waistband_cm=3,
    )
    # Beschriftung anpassen
    for piece in pieces:
        for lbl in piece.labels:
            if "STRUMPFHOSE" in lbl.text or "Tights" in lbl.text:
                pass
    if sheer:
        pieces[0].labels.append(
            TextLabel((30, 100),
                      "Achtung: dehnbarer feiner Stoff (Microfaser)",
                      4))
    return pieces


def knee_socks_pieces(p, **opts):
    """Kniestrumpf - längere Variante des Sock-Patterns."""
    from .socks import draft as sock_draft
    p2 = dict(p)
    p2["Schafthöhe"] = max(p2.get("Schafthöhe", 18), 35)
    return sock_draft(p2).pieces
