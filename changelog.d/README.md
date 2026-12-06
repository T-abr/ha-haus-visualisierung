# Einträge für das CHANGELOG

Jeder Pull Request schreibt seinen CHANGELOG-Eintrag in eine eigene Datei hier, nicht in `CHANGELOG.md`.
So gibt es beim Mergen mehrerer PRs keine Konflikte im CHANGELOG.

- Dateiname: kurzes Thema, z. B. `handy-navigation.md` (eindeutig, damit sich PRs nicht in die Quere kommen).
- Inhalt: Überschriften `### Neu`, `### Behoben`, `### Geändert`, `### Verbessert`, `### Performance`, `### Tests`
  mit Aufzählungspunkten darunter, sonst nichts (keine `#`/`##`-Überschriften).
- Vor einem Release: Ergebnis von `python3 tests/perf/measure.py` als `performance.md` mit `### Performance`.

Beim Release fügt `scripts/bump_version.py` alle Dateien nach Überschrift zusammengefasst als neuen
Versionsabschnitt ins `CHANGELOG.md` ein und löscht sie. Vorschau: `python3 scripts/changelog.py`,
Prüfung (läuft auch in `scripts/check_version.py` und damit in der CI): `python3 scripts/changelog.py --pruefen`.
