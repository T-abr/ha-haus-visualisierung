# Hinweise für Claude-Sitzungen

Home-Assistant-Integration „Haus Visualisierung“: Backend (Python) plus eigenes Panel (ES-Module ohne Build-Schritt).
Antworten auf Deutsch, auch Kommentare, Commit-Texte und CHANGELOG. `README.md` ist die kurze Infoseite (auch in HACS),
Einzelheiten in `docs/`: Funktionsumfang `docs/funktionen.md` (dort auch die Firmware-Kompatibilität), Labels
`docs/erkennung.md`, Befehle für Tests, Version und ZIP `docs/entwicklung.md`, Dateien `docs/aufbau.md`. Hier steht nur, was dort fehlt.
Neue Funktionen in `docs/funktionen.md` beschreiben, im README nur die Tabelle „Auf einen Blick“ ergänzen; Links und
Bilder im README absolut (HACS löst relative Pfade nicht auf). Bilder dort nur mit dem erfundenen Musterhaus.

## Arbeitsweise
- Entscheidungen (auch kleine) bei Tobias erfragen, nicht selbst treffen. Firmware nie ungefragt bauen.
- Keine Screenshots oder Mockups, außer sie sind ausdrücklich gewünscht.
- Kein Release aus einem Thread: keine Tags pushen, Versionsnummer nicht ändern. Release macht Tobias nach dem Merge
  über Actions → „Release“ → „Run workflow“ mit Eingabe `sprung` (patch/minor/major): Der Workflow setzt die Version
  mit `scripts/bump_version.py --immer` in einem eigenen PR, merged ihn selbst (Ruleset: nur PRs, 0 Freigaben) und taggt.
  Mit Haken `beta` entsteht eine Vorabversion `X.Y.Z-beta.N` nur am Tag; `main` und `changelog.d/` bleiben unverändert.
- CHANGELOG-Eintrag nicht in `CHANGELOG.md`, sondern als eigene Datei `changelog.d/<thema>.md` (vermeidet Konflikte
  beim Mergen), gegliedert mit `### Neu`, `### Behoben`, `### Geändert`/`### Verbessert`, `### Tests`; Aufbau in
  `changelog.d/README.md`, geprüft von `scripts/check_version.py`. Der Release-Workflow fasst die Dateien unter der
  neuen Version zusammen und löscht sie. Vor einem Release gehört `changelog.d/performance.md` mit `### Performance`
  dazu (Ergebnis von `python3 tests/perf/measure.py`, siehe `PERFORMANCE.md`); fehlt er, warnt der Workflow nur.
- Sparsam arbeiten: ein Thread pro Anforderung, danach schließen. Nach dem Öffnen eines PRs nicht auf die CI warten
  und nicht selbst mergen; gemergt wird gesammelt im Release-Thread. Keine Zwischenstände melden, nur Ergebnis oder
  Frage (Fortschritt nur in der Checkliste). Große Dateien nicht komplett lesen, sondern gezielt suchen (`grep`, Ausschnitte).
- Handbuch: Claude-Dokument „Handbuch Haus Visualisierung“ (Link im README, Abschnitt „Mehr lesen“) plus gestaltetes PDF
  in den Projektdateien (`handbuch/`). Bei jedem Major-Release (`sprung: major`) beides an den neuen Stand anpassen.
- Ideen und Prioritäten: `BACKLOG.md` (umgesetzte Punkte dort streichen).
- Wanddisplay-Firmware liegt im Repo `T-abr/ha-haus-display`. Schnittstelle: `DISPLAY_PROTOKOLL.md`; wer das
  Protokoll ändert, passt beide Repos an (`PROTOCOL` in `display.py`, `hd::PROTOKOLL` in der Firmware).
  Die Firmware liegt nicht mehr in der Integration: `firmware.py` lädt sie aus den GitHub-Releases des Display-Repos
  (Workflow „Firmware bauen“ per Knopf) in `<config>/haus_visualisierung/firmware/`.

## Aufbau (`custom_components/haus_visualisierung/`)
Je Datei ein Thema, der Kommentar am Dateianfang erklärt es. Was wo liegt samt Eigenheiten steht in `docs/aufbau.md`: nicht ganz lesen, sondern
`grep -n "<Datei oder Thema>" docs/aufbau.md`; neue Dateien dort eintragen. Ein Thema hat meist eine Python-Datei und ein Modul
`frontend/modules/<thema>.js` mit ähnlichem Namen. Was überall gilt:
- Warnregeln nur in `alerts.py`, das Frontend zeigt nur an. Befehle `haus_visualisierung/*` in `websocket.py`, Layout in `store.py`.
- Regelmäßiges über `takt.py`, kein eigenes `async_track_time_interval`. Abruf frei eingegebener Adressen nur über `laden()` in `rezeptlink.py`.
- Frontend-Adressen im Backend nur über `frontend_url()`/`module_url()`/`cards_url()` (`oberflaeche.py`), im Frontend über `FRONTEND` aus `version.js`.
- `karten-loader.js` läuft auf jeder HA-Seite: klein halten. Einstellungen und Assistent lädt `nachladen.js` erst beim Öffnen: nicht fest importieren.
- Fenster über der Seite immer über `blatt.js`.
- CSS einer Seite oder Karte im Modul (`defCss`/`useCss`), nicht in `stile.js`; neue Klassennamen auf Kollisionen prüfen. Neues Aussehen nur in
  `design*.js`, das bisherige Design bleibt unverändert. Breiten über die Klassen `f-hoch`/`f-mittel`/`f-breit` und `narrow`, nie per `@media`.
- Neue Einstellung: Erklärtext in `einstellungen-hilfe.js`, neuer Abschnitt in `SEC_DATA` und `SET_TAB_KEYS`, nach Änderungen ohne Neuaufbau `markDirty`.
- Neue Rolle in der Erkennung: `ROLLEN` in `erkennung.js` und Tabelle in `docs/erkennung.md`.
- Das Repo ist öffentlich: echte Hausbilder, Grundrisse und Kamerastandorte nie einchecken, Tests nutzen `tests/harness/beispielhaus.js`.

## Tests
- Während der Entwicklung nur die betroffenen Prüfungen: `python3 tests/changed.py` (Auswahl per `git diff`
  gegen `main`; `--zeigen` zeigt nur die Auswahl). Die komplette Suite (`pytest` und `python3 tests/interact.py`)
  lokal nur bei einem Versionssprung; am Pull Request läuft sie ohnehin in der CI.
- Im Cloud-Container: System-pip scheitert, daher venv:
  `python3 -m venv /tmp/venv && /tmp/venv/bin/pip install -r tests/requirements.txt`, dann
  `PATH=/tmp/venv/bin:$PATH PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers python3 tests/changed.py`.
  Vorher `git fetch origin main && git branch -f main origin/main`, sonst wählt `changed.py` alle Gruppen.
  `BrokenPipeError` im Log ist Rauschen des Testservers.
- Neue Bedienprüfungen gehören in einen Abschnitt in `tests/interact.py` (Funktion mit `@gruppe("…")`,
  beginnt mit `pg.goto(…)`, darf sich nicht auf Variablen anderer Abschnitte verlassen). Neue Gruppe oder neues
  Frontend-Modul mit eigener Gruppe: in `GRUPPEN_FUER` in `tests/changed.py` eintragen.
