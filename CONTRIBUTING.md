# Contributing zu naehbud

Danke für dein Interesse! naehbud ist Open Source unter der MIT-Lizenz.
Schnittmuster, die User über die Galerie/Community-Tab teilen, stehen
standardmäßig unter **CC-BY-4.0** (Autor*in muss genannt werden).

## Code beitragen

1. Fork + Branch (`feat/<beschreibung>`)
2. `pip install -r requirements.txt`
3. Änderungen + ggf. Tests
4. Pull Request gegen `main`

Bitte halte die Module klein und in sich konsistent:
- `patterns/` – nur reine Geometrie, keine GUI/IO
- `render.py` – Backend-unabhängige Zeichenbefehle
- `export_pdf.py` – nur PDF-Export
- `app.py` – nur GUI

## Schnittmuster teilen

1. Im Designer-Tab Schnittmuster gestalten.
2. **„In Galerie speichern"** → Autor, Lizenz, Tags, Beschreibung angeben.
3. **„Als JSON exportieren"** → die JSON-Datei als Pull-Request gegen das
   `community-patterns/`-Verzeichnis im Repo einreichen
   (oder über GitHub Discussions).

### JSON-Format

Versioniertes, gut lesbares Format. Schema siehe [serialize.py](serialize.py).
Beispiel:

```json
{
  "format": "naehbud-pattern",
  "version": 1,
  "name": "Hose Gr. 80",
  "garment": "Hose",
  "params": { "Taillenumfang": 80, ... },
  "author": "alice",
  "license": "CC-BY-4.0",
  "tags": ["unisex", "casual"],
  "description": "...",
  "pieces": [ ... ]
}
```

## Code of Conduct

Wir folgen dem [Contributor Covenant v2.1](https://www.contributor-covenant.org/version/2/1/code_of_conduct/).
Kurz: respektvoll, inklusiv, konstruktiv. Belästigung wird nicht toleriert.
Meldungen an die Maintainer per Issue oder privat.

## Sicherheit

Bitte melde Security-Probleme privat (per E-Mail an die Maintainer), nicht
über öffentliche Issues.
