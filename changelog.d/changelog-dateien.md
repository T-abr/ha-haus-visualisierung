### Geändert
- **CHANGELOG-Einträge als eigene Dateien:** Jeder Pull Request legt seinen Eintrag als Datei in `changelog.d/` ab statt im `CHANGELOG.md`. Der Release-Workflow (`scripts/bump_version.py`) fasst die Dateien nach Überschrift zusammen, schreibt sie unter der neuen Version ins `CHANGELOG.md` und löscht sie. Ein noch vorhandener Abschnitt „Unveröffentlicht“ wird mit übernommen. Damit entfallen die Konflikte im CHANGELOG beim Mergen mehrerer PRs. Vorschau: `python3 scripts/changelog.py`.

### Tests
- `scripts/check_version.py` (CI und `tests/changed.py`) prüft die Dateien in `changelog.d/` auf erlaubte Überschriften und Aufbau. Backend: Zusammenfassen, Einfügen unter der neuen Version, Löschen der Dateien und Fehlerfälle von `bump_version.py`.
