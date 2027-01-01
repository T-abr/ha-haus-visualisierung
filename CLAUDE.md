# Hinweise für Claude-Sitzungen

Home-Assistant-Integration „Haus Visualisierung“: Backend (Python) plus eigenes Panel (ES-Module ohne Build-Schritt).
Antworten auf Deutsch, auch Kommentare, Commit-Texte und CHANGELOG. `README.md` ist die kurze Infoseite (auch in HACS),
Einzelheiten in `docs/`: Funktionsumfang `docs/funktionen.md` (dort auch die Firmware-Kompatibilität), Labels
`docs/erkennung.md`, Befehle für Tests, Version und ZIP `docs/entwicklung.md`. Hier steht nur, was dort fehlt.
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
Backend, je Datei ein Thema (der Docstring am Dateianfang erklärt es):
- `__init__.py` Einrichtung, Panel/Lader registrieren, Dienste; `const.py`; `config_flow.py`
- `oberflaeche.py` Frontend-Updates ohne Neustart (Version in manifest.json beobachten, Fingerabdruck des Backends
  vergleichen, Panel/Karten-Lader auf neuen Pfad umstellen, sonst Reparaturhinweis); Frontend-Adressen nur über
  `frontend_url()`/`module_url()`/`cards_url()` mit `hass.data[DOMAIN]["tausch"].version`, nicht `VERSION`
- `store.py` Layout-Einstellungen (`.storage/haus_visualisierung`); `websocket.py` alle Befehle `haus_visualisierung/*`
  (`save` nimmt `changes` = Liste geänderter Pfade, gespeichert per `store.async_patch`)
- `alerts.py` alle Warnregeln (nur hier, das Frontend zeigt nur an), `alarms.py` Zustand/Protokoll, `actions.py` Eskalation
- `personen.py` Push-Empfänger je Person (Handy über Companion-App, Stufen, Ort, Themen, Ruhezeit; `alerts.py` fragt
  `Empfaenger`); Frontend `modules/personen.js` (Abschnitt in „Push-Benachrichtigungen“)
- `standort.py` Standorte der Personen (Alter je GPS-Tracker, stille Abfrage, Rückfrage „Bist du zuhause?“, Regel „standort“, Befehl
  `standort`; `place()` liefert dem Hausmodus den Ort, `before_away()` die Wartezeit vor „Abwesend“); Frontend `modules/standorte.js`
- `wallbox.py` Ladeplan der Wallbox über evcc (`evcc_intg`; evcc regelt selbst, hier nur Plan eintragen: % per `set_vehicle_plan`, sonst kWh
  per `set_loadpoint_plan`; Wochenplan `wallbox.plan`, Regel „wallbox“, Befehl `wallbox`; `fahrten.py` Abfahrten aus dem Kalender mit Waze, `startklar.py` bei Frost vor der Abfahrt vorheizen/erinnern (`wallbox.plan.heat`), `ladebilanz.py` Kosten/Sonnenanteil je Monat,
  Befehl `wallbox_monate`); Frontend `modules/ladeplan.js`, Erkennung `evccParts`
- `aufwachen.py` Sanft aufwachen je Schlafzimmer (Layout `wecken.rooms`, Felder in `ROOM`; Weckzeit aus Wochenplan, Kalender, Workday; Ablauf
  Licht/Rollos/Musik, Stand übersteht Neustarts, Befehl `wecken`); Frontend `modules/aufwachen.js` (Karte Raumseite/Übersicht, Leiste beim Wecken, Einstellungen)
- `heimkommen.py` Heimkommen (GPS-Annäherung/Fahrzeit-Sensor, Meldung an Anwesende, Aktionen; Schnappschuss `heim` im
  Alarmbuch, Popup am Wanddisplay); Frontend `modules/heimkommen.js` (Schild am Personenbild, Schoner, Einstellungen)
- `alarmanlage.py` Alarmanlage/Alarmo (Schalten mit hinterlegtem Code über Befehl `anlage`, Fehler `alarmo_failed_to_arm` → Warnung
  `alarmfail:*`, Protokoll `anlage` für die Zeitleiste); Frontend `modules/alarmanlage.js` (Schild, Banner, Blatt, Karte Sicherheit,
  alles über die Bindung `anlage` am Element `.anhost` jeder Seite), Wanddisplay `display_anlage.py`
- `saugroboter.py` Saugroboter (`vacuum.*` mit Gerätesensoren, Räume per `vacuum.clean_area`, Bewegungsmelder der gereinigten
  Räume + Türnachbarn aus dem Grundriss still über `stumm(area)` in alerts.py, Alarmo auf `arm_custom_bypass` und zurück,
  Warnungen/Wartung `sauger:*`, Befehl `sauger`, Protokoll `sauger`); Frontend `modules/saugroboter.js` (Karte, Raumblatt,
  Einstellungen, Raum-Chip, Schoner, Wartung)
- `mode.py` + `select.py` Hausmodus; `presence.py` Anwesenheits-Simulation (Vorlagetage im eigenen Speicher, Gründe zum Auslassen in `_sperre`, Nachholen im Takt); `appliances.py` + `sensor.py` Haushaltsgeräte
- `clients.py` Verbundene Geräte (Geräte-ID je Browser, Vorgaben vom Admin per Abo, `.storage/haus_visualisierung.geraete`);
  Frontend `modules/verbunden.js` (Anmelden, Vorgaben übernehmen, Abschnitt im Reiter „Geräte“);
  `akku.py` Akku-Schonladen je Gerät (`cfg.akku`: Sensor, Steckdose, Schwellen; Warnung „lädt nicht“ über alerts.py)
- `automations.py` Seite „Automationen“ (Liste, an/aus; nur Admins); anlegen per HA-Konfigurations-API im Frontend
- `gewohnheiten.py` Automationen aus Gewohnheiten vorschlagen (Layout `gewohnheiten`, eigener Speicher, 35 Tage; „von Hand“ am Kontext erkannt:
  Dienstaufrufe ohne Benutzer zählen nicht, Tippen am Wanddisplay über `HAND`; Auswertung nachts, Befehl `gewohnheiten`); Frontend `modules/gewohnheiten.js`
  (Karte auf „Automationen“, Hinweis unter „Heute“, Einstellungen; Anlegen/Anpassen in `automationen.js`)
- `scenes.py` Szenen je Raum (Bereinigen, Schalten) + `scene.py` Entitäten `scene.haus_<id>`
- `lueftung.py` Lüftung: CW300 (Plattform + translation_key) oder frei zugeordnet (`lueftung.ents`, Label `haus_lueftung`),
  Modi über `vent_mode`/`set_mode` (select oder fan, Zuordnung `lueftung.modes`), Regel „Lüftung“, Hausmodus-Kopplung;
  Frontend `modules/lueftung.js` (gleiche Erkennung, Karte auf der Klimaseite, Sprünge `/lueftung-cw300/<ansicht>`)
- `kameras.py` Anbindung von UniFi Protect und „Protect Visualisierung“ (Panel `/protect`, Erkennung über Plattform +
  unique_id/translation_key, Regel „Kameras“, Privatsphäre-Modus am Hausmodus, Erkennungen für die Zeitleiste); ohne Protect
  jede `camera.*` im Raum (`cam_entities`, Schalter `kameras.switches`, Bewegungsmelder am Gerät); Frontend
  `modules/kameras.js` (Karte auf Sicherheit, Sprünge `/protect/<live|ereignisse>/<Kamera>`)
- `energierechner.py` Rechen-Sensoren für Anlagen ohne Solar-Visualisierung (Netz/Speicher aus getrennten Sensoren,
  Hausverbrauch = PV + Netz − Speicher; Entitäten in `sensor.py`, nur wenn eingestellt); `resolve()` liefert die
  Energie-Sensoren fürs Backend (Displays, Energiewacht), im Panel `calcOwn` in `modules/solar.js`; weitere PV-Anlagen/Akkus
  (`energy.pvs`/`bats`, bis zu 3) über `more()`, im Panel `plantsOf` in `modules/energie.js` (Summen `energyPvW`/`energySoc` in `solar.js`)
- `energiewacht.py` Grundlast je Nacht, Stromfresser, PV-Ertrag gegen Stundenprognose (Recorder-Statistik, Energie-Dashboard;
  Regeln „Grundlast“ und „PV-Ertrag“, Befehl `energie_wacht`, `async_pv_forecast` auch für die Displays); Frontend
  `modules/grundlast.js` (Karte auf der Energie-Seite, Zeile in der Vorhersage-Karte)
- `solarertrag.py` Verhältnis echter PV-Ertrag ÷ Prognose je Wetterlage/Jahreszeit (eigener Speicher, `faktor(tag)`); genutzt vom Kamin-Hinweis
  (`warmwasser.py`) und im Panel über `pvEcht` in `modules/grundlast.js` (Geräte-Tipps, Vorhersage, „Heute“); neue Solar-Empfehlungen hierüber rechnen
- `heizanalyse.py` Heizungs-Analyse (Raumabweichung je Außenklasse, Auskühlung/Aufheizen in der Heizpause `heating.pause_*`,
  Kennwerte je Heizungsart `heating.system` in `ART`: Fußbodenheizung/Heizkörper,
  Empfehlungen Heizkurve/Pause/Abgleich, Regel „heizanalyse“, Befehl `heiz_analyse`); Frontend `modules/heizanalyse.js`
  (Karte unten auf der Klimaseite)
- `warmwasser.py` Warmwasser-Reichweite in Duschen und Kamin-Hinweis (Layout `heating.ww`, Regel „kamin“ Vorgabe aus, Befehl `warmwasser`; nutzt
  Statistik-Hilfen aus `energiewacht.py`); Frontend `modules/warmwasser.js` (Zeilen in `heizung.js` und `technik.js`)
- `luft.py` Luftqualität je Raum (CO₂-/VOC-Ampel, Regel „Luftqualität“, Lüftung CW300 auf Intensiv; Layout `luft`); Frontend
  `modules/luft.js` (Ampel in Raumkacheln/Raumseite, Karte „Luftqualität“ auf Klima, Hinweis „Jetzt lüften“/„Fenster schließen“)
- `wasser.py` Regel „Dauerfluss nachts“ und Wasserzähler (Layout `water`); Frontend `modules/wasser.js` (Karte Wasser & Gas, Hauptventil)
- `temperaturen.py` Regeln „Kühlgerät zu warm“, „Frostgefahr“, „Hitze im Raum“ (Erkennung wie `tempDetect` in
  `modules/alarmsensoren.js`); `briefkasten.py` „Post ist da“ (Regel `post`, Befehl `post_clear`); Frontend
  `modules/briefkasten.js` (Knopf in der Kopfzeile, Zeile im Schoner)
- `essen.py` Essensplan: Gerichte und Wochenplan in eigenem Speicher (Abo `essen_subscribe`, Befehl `essen`, jeder Benutzer; Layout `essen` nur
  Einstellungen); Frontend `modules/essen.js` (Adresse `listen/essen`, Mengen lesen/umrechnen, Einkaufsliste über `todo.*`, Karte „Heute gibt es“, Schoner)
- `rezeptideen.py` „Neue Ideen“ im Essensplan: Rezepte aus dem Koch-Wiki (MediaWiki-Schnittstelle, CC BY-SA 3.0, Befehl `rezeptideen`, nichts gespeichert, Layout
  `essen.ideas`; Chefkoch nur als Link, dessen AGB untersagen das Auslesen); Frontend `modules/rezeptideen.js` (Karte, Rezeptblatt, Aktionen `es-ri-*`)
- `rezeptlink.py` Rezept aus einem eingefügten Link übernehmen (schema.org/Recipe, Befehl `rezept_link`; Abruf nur ins Internet über `NurInternet`, für frei
  eingegebene Adressen immer `laden()` nehmen) und „Rezepte des Tages“ aus dem RSS-Feed von Chefkoch (Befehl `tagesrezepte`); Frontend `essen.js`, `rezeptideen.js`
- `weather.py` Wetterwarnungen; `maintenance.py` Wartung (nach Zeit/Betriebsstunden, feste Aufgabe `cw300` = Filter der Lüftung); `pin.py` PIN; `backup.py` Sicherungen
- `diagnostics.py` „Diagnose herunterladen“ für Fehlerberichte (Geheimes über `TO_REDACT` schwärzen)
- `entitaeten.py` Gerät „Haus Visualisierung“ (`geraet`) und berechnete Entitäten für Automationen (`HausWert`: nach jeder
  Auswertung, Alarmbuch, Takt neu lesen; je Person/Raum über `async_je`); Plattformen `binary_sensor.py`, `button.py`, `sensor.py`
- `erkennung.py` Rollen-Labels (wie `modules/erkennung.js`)
- `musik.py` Mediaplayer (Erkennung Musik/TV, Zwillinge von Music Assistant, Favoriten über `music_assistant.get_library`,
  Klingel leiser/Pause, Hausmodus, Cover 120 px für die Displays `CoverView`, Befehl `musik`); Frontend `modules/musik.js`
  (Seite „Musik“, Mini-Player Kopfzeile, Karte Übersicht, Schoner; Einstellungen `_setMusik` in `panel-einstellungen.js`)
- `durchsage.py` Durchsage auf Lautsprechern (Text per TTS oder Aufnahme als WAV, Gong, Lautstärke nur dafür; Datei kurz im temporären Ordner,
  Auslieferung über `media_source.py`; Befehle `durchsage_ziele`, `durchsage`); Frontend `modules/durchsage.js` (Megafon, Blatt `p._ds`, Einstellungen)
- `klingel.py` Klingel/Kamera finden, Standbilder (7 Tage); `zeitleiste.py` Zeitleiste „Was war los?“ (Recorder + Protokoll)
- `grundriss.py` Grundriss je Etage (Bilder hochladen/ausliefern per HTTP, Layout `grundriss` prüfen, Schalter der
  Erweiterungen `FEATURES`); Frontend `modules/grundriss.js` (Seite `grundriss`, Übersicht-Variante; bei Bedarf per `import()` nachgeladen:
  `grundriss-3d.js` 3D-Ansicht mit Dach/PV über `load3d`, `grundriss-editor.js` Editor in
  Einstellungen → Haus, dazu `grundriss-masse.js` Maßstab/Raumhöhe/Fenster in Metern als Grundlage für den Hausbaukasten; Design „3D-Haus“: `grundriss-haus.js` baut aus den Etagen des Hauspakets Pläne in Bildkoordinaten, die `planHTML`/`updatePlan`
  wie gezeichnete behandeln, Pläne immer über `plaene(p)` holen; Erweiterungen in `FEATS`, langer Tipp über `data-long="gp"` → `basis.js` `_longPress`)
- `hauspaket.py` Hausbilder fürs Design „3D-Haus“ (ZIP hochladen, prüfen, nur angemeldet ausliefern; Aufbau `docs/hauspaket.md`; Layout
  `hauspaket`); Frontend `modules/hauspaket.js` (Laden, Raum → Bereich, Einstellungen). Das Repo ist öffentlich: echte Hausbilder,
  Grundrisse und Kamerastandorte nie einchecken, Tests nutzen das erfundene `tests/harness/beispielhaus.js`
- `hausbau.py` Hausbaukasten: Beschreibung des Hauses (Layout `hausbau`, Etagen unter `innen`; Maße, Fenster, Türen und Dachform bleiben in `grundriss`), Fotos als
  Vorlage, KI-Auswertung über „AI Task“ (Befehl `hausbau_ki`, Anhänge über `media_source.py`); Frontend `modules/hausbau.js` (Abschnitt), bei Bedarf
  `hausbau-editor.js` (Bedienung), `hausbau-form.js` (reine Rechnung: Umriss, Dach, Fenster, Kamera aus Fotopunkten), Etagen von innen `hausbau-innen.js` (reine Rechnung: Wände, Türen,
  Treppen, Einrichten; Listen `ARTEN`/`BOEDEN`/`MOEBEL` wie in `hausbau.py`), `hausbau-etage.js` (3D-Etage, Licht je Raum), `hausbau-moebel.js`, gemeinsam `hausbau-netz.js`; `hausbau-3d.js` (Ansicht, three.js aus
  `vendor/three`); Schritte und Schritt „Bilder“ `hausbau-ablauf.js`, Bilder und haus.json fürs Hauspaket `hausbau-bilder.js` (`STUFEN`, Fingerabdruck `abdruck` in `hausbau.paket`), Morgen, Regen, Schnee und Mülltonnen `hausbau-wetter.js` (`LAGEN`),
  Lichtberechnung `hausbau-rechner.js` mit `vendor/pathtracer` (letzte WebGL-2-Fassung, braucht genau three 0.180: beide nicht einzeln anheben; Bau in `VERSION.txt`)
- `takt.py` gemeinsamer 30-s-Takt (`takt(hass).anmelden(fn, alle=n)`); für Regelmäßiges keinen eigenen
  `async_track_time_interval` anlegen
- `fotos.py` Fotos fürs Wandpanel aus geteiltem iCloud-Album (Abruf nachts um 3 Uhr, Ablage, signierte Auslieferung)
- Wanddisplay: `display.py` Schnittstelle (`PROTOCOL`, `DISPLAY_ICONS`), Konstanten, Hilfen, Bereinigen; `display_hub.py`
  (`DisplayHub`: Auslöser, Push) mit Mixins `display_daten.py` (Daten sammeln), `display_inhalte.py` (Seiten, Kacheln),
  `display_meldungen.py` (Wecken, Popups, Klingel), `display_musik.py` (Seite und Kachel Musik), `display_tippen.py` (Tippen, PIN), `display_regler.py` (Raumregler, Solltemperatur, Seite „Laden“), `display_nspanel.py` (NSPanel als Alarm-Panel: nur Bereich `panel`,
  Ziele `np:*`, typ `nspanel`, eigene Firmware-Releases `nspanel-v*`); `display_setup.py` Einrichten/Flashen,
  `update.py` Firmware-Update je Display,
  `firmware.py` Firmware aus GitHub-Releases (prüfen, laden, zwischenspeichern, ausliefern; je `Art`: Haus Display `v*`, NSPanel `nspanel-v*`)

Frontend (`frontend/`):
- `modules/waechter.js` Wächter über die Verbindung (jeder Browser, mit dem Panel geladen): weckt Home Assistant nach dem Hintergrund,
  lädt bei Hängern neu; am Wandpanel zusätzlich `_reconnectTick` in `echo.js`. Erreichbarkeit nie über `/api/` prüfen (gilt als Fehlanmeldung).
- `karten-loader.js` läuft auf jeder HA-Seite (klein halten!), meldet `haus-raum-card`/`haus-hausschnitt-card` an
  und lädt `modules/karten.js` erst bei Bedarf. Neue Dashboard-Karten dort anmelden, nicht im Panel.
- Einstellungsseite: `panel-einstellungen.js` (Bereiche `SET_TABS`, Formulare je Bereich in `_setBody`) plus `einstellungen.js`
  (Seitenleiste `sideHTML`: Bereiche, nur der aktuelle mit seinen Abschnitten ausgeklappt, Schlüssel aus der Überschrift; rechts nur
  ein Abschnitt; Punkte ungespeichert, Warnzeichen aus `sec` des Einrichtungs-Checks, alle Zeilen direkt sichtbar (kein „Erweitert“), Hinweise als ⓘ
  (`tipRows`/`tipHints`, Sprechblase per Maus/Fokus, nicht klickbar; `<small class="st">` = Status, bleibt sichtbar)).
  Erklärtexte je Zeile (Schlüssel = `data-set`-Pfad) und Einführungen in `einstellungen-hilfe.js`: neue Einstellung → dort Text ergänzen. Adresse `einstellungen/<bereich|abschnitt>`. Neue
  Abschnitte: Daten in `SEC_DATA` und Bereichs-Daten in `SET_TAB_KEYS` eintragen.
  Bedienprüfungen: `stab(pg, bereich, abschnitt)` bzw. `sek(pg, abschnitt)` wählen aus und klappen Eingeklapptes (`details.sadv`) auf.
- Erkennung: `erkennung.js` (Labels `haus_*`, Plattform, Gerät, Energie-Dashboard, Standard-Links nur mit Panel); Reihenfolge
  Einstellungen → Label → Energie-Dashboard/Integration/Gerät → Name. Neue Rolle: `ROLLEN` dort, Tabelle in `docs/erkennung.md`.
  Einrichtungsassistent: `assistent.js` (Seite `einrichtung`, `setup.done`; bestehende Installationen gelten als eingerichtet).
- Navigation: `modules/navigation.js` (Einträge der Leiste; Computer: Reihenfolge/Ausblenden aus `nav_desktop`, Abschnitt
  „Navigation am Computer“; Handy: feste Seiten aus `nav_mobile` + Blatt „Mehr“, nur per CSS über `.narrow` umgeschaltet;
  Alarme als Eintrag und zusätzlich als Glocke `bellHTML`; Seite „Pflege“ = Wartung + Batterien, alte Seiten in `OLD_VIEWS`; Sprung-Knöpfe der
  Fachseiten `jumpBtnsHTML`).
- `haus-visualisierung.js` Einstieg des Panels (nur beim Öffnen geladen). Panel = `modules/panel.js` plus Mixins
  `panel-*.js` (Ansichten, Einstellungen, Alarmseite, Wandpanel, Klingel, Aktionen, Kompakt).
- Fachmodule je Thema: `energie`, `klima`, `verlauf`, `rueckblick`, `strompreis`, `prognose`, `wetter`,
  `wetterwarnung`, `zeitleiste`, `termine`, `heizung` (Karten Heizung/Lüftung rechts im Cockpit, Erkennung Solarthermie), `kalender` (Seite Familienkalender), `listen` (Seite „Listen“: Einkauf, Pinnwand, To-do-Listen per Abo `todo/item/subscribe`; Karte, Kopfzeile, Schoner), `automationen`, `wartung`, `geraete`, `gutenacht`, `anwesenheit`, `pin`, `system`, `standard`,
  `technik`, `wanddisplay`, `warnungen`, `szenen` (Mixin: Raumkopf-Knöpfe und Editor). Gemeinsam genutzt: `basis`, `grundlagen`, `bausteine`, `modell`,
  `bindungen`, `aktualisierer`, `stile` (Änderungen daran lösen alle Bedienprüfungen aus).
- Stile: `stile.js` nur Gemeinsames (Rahmen, Navigation, Kacheln, Räume, Übersicht, Warnungen, Handy). CSS einer Seite oder
  Karte steht im Modul selbst (`const STIL = defCss("<modul>", …)`) und kommt erst per `useCss(STIL)` in Funktionen, die
  HTML bauen, in die Seite (bleibt danach drin). Neue Klassen, die nur ein Modul nutzt, dorthin, nicht in `stile.js`.
- Design je Gerät: `design.js` (`cfg.design` in `clients.py`: fehlt = Standard: `haus3d` mit Hauspaket, sonst `dunkel`, Echo Show immer `dunkel`;
  wählbar `haus3d`, `dunkel`, `bisher`; Attribut `data-design` am Panel, CSS nur dann
  geladen, Variablen `--hv-*` überschrieben; `haus3d` ohne Paket → `dunkel`), `regler.js` (Drehregler, Lichtsäule, Ring), Schrift Geist in
  `frontend/schrift/`. Neues Aussehen dorthin, das bisherige Design bleibt unverändert.
  Seiten im neuen Aufbau: `design-seiten.js` (Übersicht, Licht: bildschirmfüllend, darunter die bisherige Seite; eigene Bindungen `DZ_UPD`), `design-raeume.js` (Räume je Etage unter dem 3D-Haus der Übersicht, Hintergrund je Tageszeit; Bindungen `DE_UPD`), `design-tag.js` (Tagesrückblick am Haus der Übersicht: Leiste, Verlauf je Tag; Aktualisierer in `AM_HAUS` bekommen über `blick()` das Panel mit den Zuständen von damals, `p._damals`), `design-heute.js` (Abschnitt „Heute“ darunter: Wetter, Unterwegs, Saugroboter, Laufendes, Hinweise statt der bisherigen Karten und Badges; Bindungen `DH_UPD`) und
  `design-fachseiten.js` (Klima, Energie, Sicherheit; Punkte des Hauspakets → Entitäten; Bindungen `DF_UPD`), `design-personen.js` (Personen und Hausmodus der Übersicht, Blatt „Wer ist da?“, Aktionen `dp-*`), `design-notfall.js` (Notfall-Ansicht bei Rauch, Gas, Wasser über jeder Seite, Zustand `p._nf`, gerufen aus `_onAlarms` und `_render`; Bindungen `NF_UPD`, Aktionen `nf-*`), `design-rollos.js` (Beschattung: Haus mit Rollos, Rollosäulen; Bindungen `DR_UPD`); große Monitore: `gross(p)`/`spalten()` in
  `design-seiten.js`. Tablet und schmale Fenster nie per `@media` (kennt die HA-Seitenleiste nicht), sondern über die am Panel gemessenen Klassen aus `formKlassen` in `design.js`:
  `f-hoch` (Bild oben, Karten darunter), `f-mittel` (eng), `f-breit` (Handy-Aufbau auf breiter Fläche). Was oben vollständig steht, per CSS in `.dzrest` ausblenden. Alltagsseiten nur im 3D-Haus: `design-rahmen.js` (Bühne `rahmenHTML`, Schilder `schildHTML`, `buehnenSeite` = Bühne + bisherige Seite),
  `design-raum.js` (Raum, Nahansicht `nah:<raum>`), `design-alltag.js` (Musik, Kalender, Listen), `design-haus.js` (Pflege, Alarme, Automationen, Stapel und Suche der
  Einstellungen); Bindungen `DN_*_UPD`, Aktionen `dn-*` über `dnAction`. Aussehen aller übrigen Seiten, Schoner und Klingel: `design-weitere.js` (nur CSS). Bild mit
  Ebenen `buehne.js` (Tageszeit nach Sonnenstand, Herbst/Winter/Weihnachtsbeleuchtung `jahreszeit.js`, Licht je Raum, Autos aus `hauspaket.autos`, Raumschilder; Rollos am Fenster `rollos.js`, 100 = offen, eigene Wahl `hauspaket.rollos`).
- Frontend-Version: `modules/version.js` (setzt `bump_version.py` mit). Das Release-ZIP enthält das Frontend
  zusammengefasst (`scripts/buendeln.py`) mit `.js.gz` daneben; eigene Dateien über `FRONTEND` aus `version.js` ansprechen, nicht relativ zu `import.meta.url`.
- Lange Seiten am Handy: Reiter über `ptabsHTML` (`bausteine.js`; Energie, Klima), gebaut wird nur der gewählte. Speichern-Leiste
  der Einstellungen nur bei Änderungen: nach jeder Änderung ohne Neuaufbau `markDirty` aufrufen.

Tests: `tests/backend/` (pytest mit echter HA-Instanz), `tests/interact.py` (Playwright gegen `tests/harness/`
mit `mock-hass.js`/`mock-alerts.js`; Testaufbau zeigt das bisherige Design, `?neu` den echten Standard), `tests/perf/`. CI: `.github/workflows/tests.yml` prüft immer alles,
auf `main` nur, wenn derselbe Code nicht schon am Pull Request grün war (`.github/lauf_noetig.sh`).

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
