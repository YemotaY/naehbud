"""Pattern-(De)Serialisierung als JSON.

Das JSON-Format ist eine offene, gut lesbare Beschreibung eines Schnittmusters
und ist als Austauschformat für die Community gedacht.

Schema (Version 1):
{
  "format": "naehbud-pattern",
  "version": 1,
  "name": "...",
  "garment": "Hose|Hemd|...",          # Generator (optional)
  "params": {...},                      # Parameter, die zum Generieren genutzt wurden
  "description": "...",
  "author": "...",
  "license": "CC-BY-4.0",
  "pieces": [ {...Piece...}, ... ]      # vollständige Geometrie als Fallback
}
"""
from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any

from .patterns.base import (Pattern, Piece, Grainline, FoldLine, Notch, Dart,
                            TextLabel)

FORMAT = "naehbud-pattern"
VERSION = 1


def _piece_to_dict(p: Piece) -> dict[str, Any]:
    d: dict[str, Any] = {
        "name": p.name,
        "outline": [list(pt) for pt in p.outline],
        "quantity": p.quantity,
        "on_fold": p.on_fold,
        "mirror": p.mirror,
        "seam_allowance_mm": p.seam_allowance_mm,
    }
    if p.grainline:
        d["grainline"] = {"start": list(p.grainline.start),
                          "end": list(p.grainline.end)}
    if p.fold_lines:
        d["fold_lines"] = [{"start": list(f.start), "end": list(f.end)}
                           for f in p.fold_lines]
    if p.notches:
        d["notches"] = [{"pos": list(n.pos), "label": n.label}
                        for n in p.notches]
    if p.darts:
        d["darts"] = [{"apex": list(x.apex), "leg_a": list(x.leg_a),
                       "leg_b": list(x.leg_b), "label": x.label}
                      for x in p.darts]
    if p.labels:
        d["labels"] = [{"pos": list(l.pos), "text": l.text,
                        "size_mm": l.size_mm} for l in p.labels]
    if p.internal_lines:
        d["internal_lines"] = [[list(pt) for pt in line]
                               for line in p.internal_lines]
    return d


def _piece_from_dict(d: dict[str, Any]) -> Piece:
    return Piece(
        name=d["name"],
        outline=[tuple(pt) for pt in d["outline"]],
        quantity=d.get("quantity", 1),
        on_fold=d.get("on_fold", False),
        mirror=d.get("mirror", False),
        seam_allowance_mm=d.get("seam_allowance_mm", 10.0),
        grainline=(Grainline(tuple(d["grainline"]["start"]),
                             tuple(d["grainline"]["end"]))
                   if d.get("grainline") else None),
        fold_lines=[FoldLine(tuple(f["start"]), tuple(f["end"]))
                    for f in d.get("fold_lines", [])],
        notches=[Notch(tuple(n["pos"]), n.get("label", ""))
                 for n in d.get("notches", [])],
        darts=[Dart(tuple(x["apex"]), tuple(x["leg_a"]),
                    tuple(x["leg_b"]), x.get("label", "Abnäher"))
               for x in d.get("darts", [])],
        labels=[TextLabel(tuple(l["pos"]), l["text"], l.get("size_mm", 6))
                for l in d.get("labels", [])],
        internal_lines=[[tuple(pt) for pt in line]
                        for line in d.get("internal_lines", [])],
    )


def to_dict(pattern: Pattern, *, garment: str = "", author: str = "",
            license_: str = "CC-BY-4.0") -> dict[str, Any]:
    return {
        "format": FORMAT,
        "version": VERSION,
        "name": pattern.name,
        "garment": garment,
        "params": pattern.measurements,
        "description": pattern.description,
        "author": author,
        "license": license_,
        "pieces": [_piece_to_dict(p) for p in pattern.pieces],
    }


def from_dict(d: dict[str, Any]) -> Pattern:
    if d.get("format") != FORMAT:
        raise ValueError("Kein naehbud-pattern Format")
    if int(d.get("version", 0)) > VERSION:
        raise ValueError(f"Unbekannte Version {d.get('version')}")
    return Pattern(
        name=d.get("name", "Unbenannt"),
        pieces=[_piece_from_dict(p) for p in d.get("pieces", [])],
        measurements=d.get("params", {}),
        description=d.get("description", ""),
    )


def save(pattern: Pattern, path: str, **meta) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(to_dict(pattern, **meta), f, ensure_ascii=False, indent=2)


def load(path: str) -> tuple[Pattern, dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        d = json.load(f)
    return from_dict(d), d
