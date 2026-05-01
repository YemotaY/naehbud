"""Lokale Community-Galerie und Sharing-Helfer.

- Patterns werden als JSON in `~/.naehbud/community/` abgelegt.
- Jedes Pattern hat eine zugehörige .meta.json mit Autor, Tags, Beschreibung
  (wird auch im Pattern-JSON gespeichert).
- Sharing: User exportiert -> teilt manuell (z.B. PR auf
  github.com/<repo>/community-patterns oder Discussions).
- Optional kann eine "Featured Index"-URL geladen werden, die JSON-URLs zu
  weiteren Patterns enthält. Default: leer (read-only safe).

Diese Datei macht KEINE Netzwerk-Calls ohne explizite User-Aktion.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Any

from . import serialize
from .patterns.base import Pattern

GALLERY_DIR = os.path.join(os.path.expanduser("~"), ".naehbud", "community")
INDEX_FILE = os.path.join(GALLERY_DIR, "index.json")


def ensure_dir() -> None:
    os.makedirs(GALLERY_DIR, exist_ok=True)


def _slugify(s: str) -> str:
    s = re.sub(r"[^\w\-]+", "_", s.strip(), flags=re.UNICODE)
    return s[:60] or "pattern"


@dataclass
class GalleryItem:
    file: str
    name: str
    garment: str
    author: str
    license: str
    description: str
    tags: list[str]


def list_items() -> list[GalleryItem]:
    ensure_dir()
    items: list[GalleryItem] = []
    for fn in sorted(os.listdir(GALLERY_DIR)):
        if not fn.endswith(".json") or fn == "index.json":
            continue
        path = os.path.join(GALLERY_DIR, fn)
        try:
            with open(path, "r", encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, json.JSONDecodeError):
            continue
        items.append(GalleryItem(
            file=path,
            name=d.get("name", fn),
            garment=d.get("garment", ""),
            author=d.get("author", ""),
            license=d.get("license", ""),
            description=d.get("description", ""),
            tags=d.get("tags", []) if isinstance(d.get("tags"), list) else [],
        ))
    return items


def save_pattern(pattern: Pattern, *, garment: str, author: str,
                 license_: str = "CC-BY-4.0", tags: list[str] | None = None,
                 description: str = "") -> str:
    ensure_dir()
    base = _slugify(f"{garment}_{pattern.name}_{author or 'anon'}")
    path = os.path.join(GALLERY_DIR, f"{base}.json")
    i = 1
    while os.path.exists(path):
        path = os.path.join(GALLERY_DIR, f"{base}_{i}.json")
        i += 1
    d = serialize.to_dict(pattern, garment=garment, author=author,
                          license_=license_)
    if description:
        d["description"] = description
    if tags:
        d["tags"] = list(tags)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return path


def load_pattern(path: str) -> tuple[Pattern, dict[str, Any]]:
    return serialize.load(path)


def delete_item(path: str) -> None:
    if os.path.commonpath([os.path.abspath(path), GALLERY_DIR]) == GALLERY_DIR:
        os.remove(path)
