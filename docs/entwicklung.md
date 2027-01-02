# Entwicklung

[← zurück zur Übersicht](../README.md)

Für alle, die an der Integration mitarbeiten: Tests, CHANGELOG, Version und Release.

- Handbuch: [Handbuch Haus Visualisierung](https://claude.ai/artifact/Y8YKJpYyLXGMfZcZ6wB1Wo) (Claude-Dokument); Änderungen: `CHANGELOG.md`;
  Performance: `PERFORMANCE.md`.
- Welche Datei was macht: [Aufbau](aufbau.md).
- CHANGELOG: Jeder Pull Request legt seinen Eintrag als Datei in `changelog.d/` ab (Aufbau: `changelog.d/README.md`),
  so gibt es beim Mergen keine Konflikte. Vorschau des nächsten Versionsabschnitts: `python3 scripts/changelog.py`.
- Tests: `pytest` (Backend in echter HA-Instanz), `python3 tests/interact.py` (Bedienung im Browser),
  `python3 tests/perf/measure.py` (Performance). Abhängigkeiten: `pip install -r tests/requirements.txt`.
  Die Browser-Prüfungen laden direkt `custom_components/haus_visualisierung/frontend/haus-visualisierung.js`
  und die Module daneben (über `tests/harness_server.py`), eine Kopie im Harness gibt es nicht.
- Nur geänderte Teile prüfen (während der Entwicklung): `python3 tests/changed.py` vergleicht mit `main`
  (inkl. nicht committeter und neuer Dateien) und führt nur die passenden Gruppen der Bedienprüfungen aus,
  dazu `pytest`, wenn Python-Code oder Frontend betroffen ist. `--zeigen` zeigt nur die Auswahl.
  Gruppen gezielt: `python3 tests/interact.py klima energie`, Übersicht: `python3 tests/interact.py --liste`.
  Welche Datei welche Gruppen auslöst, steht in `GRUPPEN_FUER` in `tests/changed.py`; gemeinsam genutzte Module,
  das Harness und neue, dort nicht eingetragene Frontend-Dateien lösen alle Gruppen aus. Die CI prüft immer alles.
- Frontend: `frontend/haus-visualisierung.js` ist nur der Einstiegspunkt; der Code steckt in ES-Modulen unter
  `frontend/modules/` (läuft direkt aus dem Repo, ohne Build-Schritt). Das Panel setzt sich aus `panel.js` und den Teilen `panel-*.js` zusammen;
  Einstellungen und Einrichtungsassistent lädt es erst beim Öffnen (`nachladen.js`).
  Die Versionsnummer des Frontends steht in `frontend/modules/version.js`.
- CI: GitHub Actions (`.github/workflows/tests.yml`) prüft bei jedem Pull Request und Push auf `main`
  die Versionen, die Backend-Tests und die Bedienprüfungen. Sechs Läufe arbeiten zugleich: Backend, vier etwa gleich lange
  Teile der Bedienprüfungen (`interact.py --teil 2/4`) und das zusammengefasste Frontend. Auf `main` entfallen die Tests, wenn genau dieser Code
  schon am Pull Request grün war (`.github/lauf_noetig.sh`; läuft der noch, wird auf ihn gewartet).
- Zusammengefasstes Frontend: Im Installations-ZIP stecken statt der einzelnen Module wenige, verkleinerte Dateien
  (`scripts/buendeln.py` mit esbuild, braucht Node.js; `build_zip.py` ruft es auf). Panel und nachgeladene Teile behalten
  ihre Adressen, Gemeinsames liegt in `modules/teil-….js`. Eigene Dateien im Code immer über `FRONTEND` aus
  `modules/version.js` ansprechen. Prüfen: `python3 scripts/buendeln.py`, dann
  `HV_FRONTEND=dist/frontend python3 tests/interact.py basis karten grundriss` (die CI macht das für einige Gruppen;
  Abschnitte, die Module direkt importieren und deren Zustand ändern, gehen nur mit den einzelnen Modulen).
- Performance: `python3 tests/perf/measure.py` misst den Aufbau der Seiten abwechselnd mit dem letzten Versions-Tag
  (`--gegen REF`, `--ohne-vergleich`; vorher `git fetch --tags`) und nennt Seiten, die langsamer geworden sind.
- Version setzen: `python3 scripts/bump_version.py patch|minor|major`, ZIP bauen: `python3 scripts/build_zip.py`.
- Release: Nach dem Merge auf GitHub → Actions → „Release“ → „Run workflow“, Eingabe `sprung` (patch/minor/major).
  Der Workflow setzt die neue Version mit `bump_version.py --immer` (Einträge aus `changelog.d/` → neuer
  CHANGELOG-Abschnitt, die Dateien werden gelöscht), bringt sie über einen eigenen, sofort gemergten Pull Request auf `main` (das Ruleset nimmt nur Pull
  Requests an), legt den Tag `v<Version>` an, baut das ZIP und veröffentlicht das Release mit dem CHANGELOG-Abschnitt.
  Einmalig nötig: Settings → Actions → General → Workflow permissions → „Allow GitHub Actions to create and approve
  pull requests“. `sprung: keiner` übernimmt die Version aus `manifest.json`; ein von Hand gepushter Tag `vX.Y.Z`
  (muss zur Version passen) startet ihn ebenfalls.
- Beta: derselbe Knopf mit Haken `beta`. `sprung` nennt die Zielversion: `minor` bei 5.5.0 ergibt 5.6.0-beta.1, beim
  nächsten Mal 5.6.0-beta.2. Gebaut wird der Stand von `main`, `main` selbst bleibt unverändert: Version und
  CHANGELOG-Abschnitt stehen nur im Commit am Tag, die Einträge in `changelog.d/` bleiben für das richtige Release liegen.
  Auf GitHub ist es eine Vorabversion („Pre-release“). Das Release danach läuft wie gewohnt ohne Haken.
