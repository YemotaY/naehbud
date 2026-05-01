"""Backup-Strategie für naehbud.

Mehrstufig:

1. **Auto-Snapshot** beim Start (oder per Knopfdruck): SQLite-Backup-API
   schreibt die DB konsistent (auch während eines anderen Prozesses) in eine
   timestamp-versionierte Datei in `~/.naehbud/backups/db/`.
   Rotation: behalte die letzten N (Default 14) Snapshots.
2. **Vollsicherung (ZIP)**: DB + Community-Galerie + Konfiguration in eine
   ZIP-Datei wahlweise an beliebigen Pfad (z.B. externer USB-Stick,
   Cloud-Sync-Ordner).
3. **Restore**: aus Snapshot oder ZIP wiederherstellen, immer mit vorherigem
   "Pre-Restore"-Snapshot der aktuellen DB als Sicherheitsnetz.

Die Backups sind reines SQLite/JSON und damit auch ohne naehbud lesbar.
"""
from __future__ import annotations

import datetime as dt
import os
import shutil
import sqlite3
import zipfile
from dataclasses import dataclass

from . import db
from . import community

BACKUP_ROOT = os.path.join(os.path.expanduser("~"), ".naehbud", "backups")
DB_BACKUP_DIR = os.path.join(BACKUP_ROOT, "db")
DEFAULT_KEEP = 14


def ensure_dirs() -> None:
    os.makedirs(DB_BACKUP_DIR, exist_ok=True)


def _timestamp() -> str:
    return dt.datetime.now().strftime("%Y%m%d_%H%M%S")


@dataclass
class BackupInfo:
    path: str
    created: str
    size: int


def list_db_backups() -> list[BackupInfo]:
    ensure_dirs()
    out = []
    for fn in sorted(os.listdir(DB_BACKUP_DIR)):
        if not fn.endswith(".sqlite3"):
            continue
        p = os.path.join(DB_BACKUP_DIR, fn)
        st = os.stat(p)
        out.append(BackupInfo(
            path=p,
            created=dt.datetime.fromtimestamp(st.st_mtime).strftime(
                "%Y-%m-%d %H:%M"),
            size=st.st_size,
        ))
    return sorted(out, key=lambda x: x.path)


def snapshot_db(*, keep: int = DEFAULT_KEEP) -> str:
    """SQLite-Backup-API: konsistente Sicherung ohne Sperre."""
    ensure_dirs()
    if not os.path.exists(db.DB_PATH):
        db.init_db()
    target = os.path.join(DB_BACKUP_DIR, f"naehbud_{_timestamp()}.sqlite3")
    src = sqlite3.connect(db.DB_PATH)
    dst = sqlite3.connect(target)
    try:
        with dst:
            src.backup(dst)
    finally:
        src.close()
        dst.close()
    _rotate(keep)
    return target


def _rotate(keep: int) -> None:
    backups = list_db_backups()
    extra = max(0, len(backups) - keep)
    for b in backups[:extra]:
        try:
            os.remove(b.path)
        except OSError:
            pass


def restore_db(backup_path: str) -> str:
    """Stellt eine DB-Sicherung wieder her. Erstellt vorher Pre-Restore-Snapshot."""
    if not os.path.isfile(backup_path):
        raise FileNotFoundError(backup_path)
    pre = snapshot_db()  # Sicherheitsnetz
    # Validität prüfen
    test = sqlite3.connect(backup_path)
    try:
        test.execute("SELECT count(*) FROM fabrics")
    finally:
        test.close()
    shutil.copy2(backup_path, db.DB_PATH)
    return pre


def export_full_backup(zip_path: str) -> str:
    """Vollsicherung: DB + Community-Galerie als ZIP."""
    snap = snapshot_db()  # konsistenter DB-Stand
    community.ensure_dir()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(snap, arcname=f"db/{os.path.basename(snap)}")
        z.writestr("manifest.txt",
                   f"naehbud full backup\n"
                   f"created: {_timestamp()}\n"
                   f"db: {os.path.basename(snap)}\n")
        # Community-Patterns
        for fn in os.listdir(community.GALLERY_DIR):
            if fn.endswith(".json"):
                z.write(os.path.join(community.GALLERY_DIR, fn),
                        arcname=f"community/{fn}")
    return zip_path


def import_full_backup(zip_path: str) -> str:
    """Stellt eine Vollsicherung wieder her. Pre-Restore-Snapshot wird erzeugt."""
    pre = snapshot_db()
    with zipfile.ZipFile(zip_path, "r") as z:
        # DB
        db_members = [m for m in z.namelist() if m.startswith("db/")
                      and m.endswith(".sqlite3")]
        if not db_members:
            raise ValueError("Keine DB im Backup gefunden")
        # neueste DB
        db_members.sort()
        chosen = db_members[-1]
        target_tmp = db.DB_PATH + ".restore_tmp"
        with z.open(chosen) as src, open(target_tmp, "wb") as dst:
            shutil.copyfileobj(src, dst)
        # validieren
        test = sqlite3.connect(target_tmp)
        try:
            test.execute("SELECT count(*) FROM fabrics")
        finally:
            test.close()
        shutil.move(target_tmp, db.DB_PATH)

        # Community
        community.ensure_dir()
        for m in z.namelist():
            if m.startswith("community/") and m.endswith(".json"):
                target = os.path.join(community.GALLERY_DIR,
                                      os.path.basename(m))
                with z.open(m) as src, open(target, "wb") as dst:
                    shutil.copyfileobj(src, dst)
    return pre


def auto_startup_backup() -> str | None:
    """Wird beim Start aufgerufen. Macht max. 1 Snapshot pro Tag."""
    ensure_dirs()
    today = dt.date.today().strftime("%Y%m%d")
    for b in list_db_backups():
        if today in os.path.basename(b.path):
            return None  # heute schon gesichert
    try:
        return snapshot_db()
    except (sqlite3.Error, OSError):
        return None
