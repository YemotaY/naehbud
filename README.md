# naehbud

Open-Source-Programm (MIT) für **Stoffverwaltung** und **parametrische
Schnittmuster-Generierung** mit Realtime-Vorschau, PDF-Kacheldruck (A4/A3),
Community-Galerie und automatischem Backup.

## Features

- **Stoffvorrat (SQLite)**: Material, Farbe, Breite, Länge, g/m², Dehnung;
  Verbrauch wird protokolliert.
- **Schnittmuster-Designer**: Hose, Hemd, Pullover, T-Shirt, Socken; Maße
  per Slider/Eingabe → Realtime-Vorschau, immer **maximal 100% des Canvas
  gefüllt** bei korrektem Seitenverhältnis. Maßstabsbalken zeigt echte mm.
- **Vollständige Markierungen**: Schnittkante, Nahtzugabe (gestrichelt),
  Fadenlauf, Bruchkante, Knipse, Abnäher, Stückzahl-Info pro Teil,
  Brust-/Taillen-/Hüftlinien.
- **PDF-Export 1:1**: Kacheln auf A4 oder A3 mit Überlappung,
  Schnittmarken und Seitenkennung (A1, B1, A2, …).
- **Community-Tab**: lokale Galerie, JSON-Import/-Export, Sharing-Link zu
  GitHub. Schnittmuster sind als versioniertes JSON portabel.
- **Backup**: tägliches Auto-Snapshot beim Start (SQLite-Backup-API,
  Rotation 14), Vollsicherung als ZIP (DB + Galerie),
  Wiederherstellung mit Pre-Restore-Snapshot.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Tkinter ist Teil der Python-Standardbibliothek (auf Linux ggf. `python-tk`
bzw. `tk` Paket installieren).

## Start

Aus dem **übergeordneten** Ordner (`Python/`):

```bash
python -m naehbud
```

## Aufbau

| Datei | Zweck |
|---|---|
| [db.py](db.py) | SQLite-Schema und Zugriff |
| [patterns/base.py](patterns/base.py) | Datenmodelle + Geometriehelfer |
| [patterns/](patterns) | Generatoren (Hose, Hemd, Pulli, T-Shirt, Socken) |
| [render.py](render.py) | Backend-unabhängige Zeichenbefehle |
| [export_pdf.py](export_pdf.py) | A4/A3-Tiler |
| [serialize.py](serialize.py) | Pattern-JSON-Format (Sharing) |
| [community.py](community.py) | Lokale Galerie |
| [backup.py](backup.py) | Snapshot + ZIP-Vollsicherung |
| [app.py](app.py) | Tkinter-GUI |

## Datenpfade

| Inhalt | Pfad |
|---|---|
| App-DB | `naehbud/naehbud.sqlite3` |
| DB-Snapshots (täglich, rotierend) | `~/.naehbud/backups/db/` |
| Community-Galerie | `~/.naehbud/community/` |

## Backup-Strategie

| Ebene | Wann | Was |
|---|---|---|
| Auto-Snapshot | beim Start, max. 1×/Tag | DB konsistent über SQLite-Backup-API; Rotation auf 14 |
| Manueller Snapshot | Backup-Tab → „Snapshot jetzt" | wie oben, ohne Limit |
| Vollsicherung (ZIP) | Backup-Tab → „Vollsicherung" | DB + alle Community-Patterns; Pfad frei wählbar (USB, Cloud-Sync-Ordner) |
| Restore | aus Snapshot oder ZIP | erstellt vorher Pre-Restore-Snapshot |

**Empfehlung**: ZIP-Vollsicherungen regelmäßig (z.B. wöchentlich) in einen
Cloud-/USB-Ordner exportieren. Snapshots sind reines SQLite und auch ohne
naehbud lesbar (`sqlite3 backup.sqlite3`).

## Community

Der Community-Tab speichert Schnittmuster lokal als JSON, importiert/exportiert
sie und verlinkt zur GitHub-Repo zum Teilen. Geteilte Patterns nutzen
standardmäßig **CC-BY-4.0** (Autor*innen müssen genannt werden). Wählbar:
CC-BY-SA-4.0, CC0-1.0, MIT.

Schnittmuster z.B. als Pull Request einreichen oder über GitHub
Discussions/Issues teilen — siehe [CONTRIBUTING.md](CONTRIBUTING.md).

## Lizenz

- **Code**: MIT — siehe [LICENSE](LICENSE).
- **Community-Beiträge**: pro Datei in der `license`-Eigenschaft des JSON
  deklariert (Default CC-BY-4.0).

## Hinweis

Die Schnittmuster sind parametrische Grundschnitte. Vor dem Zuschneiden
eines wertvollen Stoffes empfiehlt sich ein Probemodell (Nessel/Toile).
