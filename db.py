"""SQLite-basierte Stoffverwaltung."""
from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator, Optional

DB_PATH = os.path.join(os.path.dirname(__file__), "naehbud.sqlite3")


SCHEMA = """
CREATE TABLE IF NOT EXISTS fabrics (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT    NOT NULL,
    material     TEXT    NOT NULL DEFAULT '',
    color        TEXT    NOT NULL DEFAULT '',
    width_cm     REAL    NOT NULL,    -- Stoffbreite
    length_cm    REAL    NOT NULL,    -- vorhandene Länge
    weight_gsm   REAL    NOT NULL DEFAULT 0,
    stretch_pct  REAL    NOT NULL DEFAULT 0,
    notes        TEXT    NOT NULL DEFAULT '',
    created_at   TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS usage_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    fabric_id  INTEGER NOT NULL REFERENCES fabrics(id) ON DELETE CASCADE,
    used_cm    REAL    NOT NULL,
    project    TEXT    NOT NULL DEFAULT '',
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);
"""


@dataclass
class Fabric:
    id: Optional[int]
    name: str
    material: str
    color: str
    width_cm: float
    length_cm: float
    weight_gsm: float = 0.0
    stretch_pct: float = 0.0
    notes: str = ""

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Fabric":
        return cls(
            id=row["id"],
            name=row["name"],
            material=row["material"],
            color=row["color"],
            width_cm=row["width_cm"],
            length_cm=row["length_cm"],
            weight_gsm=row["weight_gsm"],
            stretch_pct=row["stretch_pct"],
            notes=row["notes"],
        )


@contextmanager
def connect(db_path: str = DB_PATH) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(db_path: str = DB_PATH) -> None:
    with connect(db_path) as c:
        c.executescript(SCHEMA)


def list_fabrics() -> list[Fabric]:
    with connect() as c:
        rows = c.execute("SELECT * FROM fabrics ORDER BY name").fetchall()
        return [Fabric.from_row(r) for r in rows]


def get_fabric(fid: int) -> Optional[Fabric]:
    with connect() as c:
        row = c.execute("SELECT * FROM fabrics WHERE id=?", (fid,)).fetchone()
        return Fabric.from_row(row) if row else None


def upsert_fabric(f: Fabric) -> int:
    with connect() as c:
        if f.id is None:
            cur = c.execute(
                """INSERT INTO fabrics(name,material,color,width_cm,length_cm,
                   weight_gsm,stretch_pct,notes)
                   VALUES(?,?,?,?,?,?,?,?)""",
                (f.name, f.material, f.color, f.width_cm, f.length_cm,
                 f.weight_gsm, f.stretch_pct, f.notes),
            )
            return int(cur.lastrowid)
        c.execute(
            """UPDATE fabrics SET name=?,material=?,color=?,width_cm=?,length_cm=?,
               weight_gsm=?,stretch_pct=?,notes=? WHERE id=?""",
            (f.name, f.material, f.color, f.width_cm, f.length_cm,
             f.weight_gsm, f.stretch_pct, f.notes, f.id),
        )
        return f.id


def delete_fabric(fid: int) -> None:
    with connect() as c:
        c.execute("DELETE FROM fabrics WHERE id=?", (fid,))


def consume(fid: int, used_cm: float, project: str = "") -> None:
    with connect() as c:
        c.execute("UPDATE fabrics SET length_cm = MAX(0, length_cm-?) WHERE id=?",
                  (used_cm, fid))
        c.execute("INSERT INTO usage_log(fabric_id,used_cm,project) VALUES(?,?,?)",
                  (fid, used_cm, project))


def find_suitable(min_width_cm: float, min_length_cm: float) -> list[Fabric]:
    with connect() as c:
        rows = c.execute(
            "SELECT * FROM fabrics WHERE width_cm>=? AND length_cm>=? ORDER BY length_cm",
            (min_width_cm, min_length_cm),
        ).fetchall()
        return [Fabric.from_row(r) for r in rows]
