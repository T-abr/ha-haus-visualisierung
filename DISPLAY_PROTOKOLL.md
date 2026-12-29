# Wanddisplay-Protokoll (Version 1)

Schnittstelle zwischen der Integration **Haus Visualisierung** (dieses Repository) und kleinen Wanddisplays, z. B.
einem 4-Zoll-ESP32-S3 mit ESPHome. Die Firmware dafür liegt im Repository
[ha-haus-display](https://github.com/T-abr/ha-haus-display).

Grundidee: Das Display ist ein **Client**. Alles Rechnen (Gute-Nacht-Check, Müll, Energie, Raumklima, Meldungen) und
alle Einstellungen bleiben in der Integration. Das Display zeigt nur fertig formatierte Texte, Farben und Icons an und
meldet Tipps zurück.

## Einrichten

Alles im Panel unter Einstellungen → **Displays** → „Neues Gerät einrichten“ (ab 1.13.0):

1. Firmware aus dem Browser flashen (ESP Web Tools). Die Firmware lädt die Integration (ab 3.0.0) aus den
   GitHub-Releases von ha-haus-display, siehe „Firmware aus GitHub“, und liefert sie ohne Anmeldung unter
   `/haus_visualisierung_firmware/<version>/<datei>` aus. Braucht Chrome oder Edge am Computer und HTTPS; sonst
   Firmware herunterladen und z. B. mit ESPHome Web flashen. Bis 2.10 lag sie der Integration unter `firmware/` bei.
2. WLAN per Improv im Flash-Dialog (oder über den Hotspot des Geräts).
3. „Übernehmen“: bestätigt die ESPHome-Erkennung (bzw. fügt per IP hinzu) und setzt beim ESPHome-Eintrag die Option
   „Darf Home-Assistant-Aktionen ausführen“ (`allow_service_calls`).
4. Gerät einem Display zuordnen (Feld `device` im Layout) – die Integration schickt sofort alle Inhalte.

Firmware 0.1.x (Kennung fest eingebaut, `display_id`) läuft weiter: Sie abonniert `sensor.haus_display_<kennung>`.

## Firmware aus GitHub

Der Workflow „Firmware bauen“ im Repository ha-haus-display veröffentlicht beim Start per Knopf ein Release `vX.Y.Z`
mit `haus-display.factory.bin`, `haus-display.ota.bin`, `manifest.json` (ESP Web Tools), `version.txt` und
`firmware.json`:

```json
{"version": "0.11.0", "protokoll": 1, "commit": "abc1234",
 "dateien": {"manifest.json": {"groesse": 365, "sha256": "…"},
             "haus-display.factory.bin": {"groesse": 2345678, "sha256": "…"},
             "haus-display.ota.bin": {"groesse": 1234567, "sha256": "…", "md5": "…"}}}
```

Die Integration fragt die Releases kurz nach dem Start, dann alle 6 Stunden (nur mit Display oder Haus-Display-Gerät)
und per Knopf „Nach Firmware suchen“ (Websocket `haus_visualisierung/display_firmware_check`) ab, ohne Token. Sie nimmt
das neueste Release (keine Entwürfe und Vorabversionen), dessen `protokoll` zu `PROTOCOL` passt, lädt es nur, wenn es
neuer ist als die zwischengespeicherte Firmware, und prüft Version (Tag, `firmware.json`, `manifest.json`), Größe und
SHA-256 jeder Datei (dazu den Digest, den GitHub je Datei angibt). Erst dann ersetzt sie den Zwischenspeicher
`<config>/haus_visualisierung/firmware/`. Ohne Internet oder bei einem Fehler bleibt die zuletzt geladene Firmware.
Eine neuere Firmware mit höherem Protokoll meldet sie nur als Hinweis („braucht eine neuere Haus Visualisierung“).

## Übertragung

- **Firmware ab 0.2.0 (Push)**: Die Firmware stellt die ESPHome-API-Aktion `haus_daten(bereich: string, daten: string)`
  bereit, in Home Assistant `esphome.<gerätename mit _>_haus_daten`. Die Integration ruft sie je Bereich auf
  (`bereich` = Name eines Attributs unten, `daten` = derselbe JSON-Text; `protokoll` als Zahl im Text). Nur geänderte
  Bereiche werden geschickt; alles neu nach `hallo` (siehe Dienst) und wenn ESPHome den Dienst neu anmeldet.
  Verliert ein Gerät seine Zuordnung, bekommt es `protokoll` = `""` und zeigt „Noch nicht zugeordnet“.
- **Update (Firmware ab 0.3.0)**: API-Aktion `haus_update(adresse: string, pruefsumme: string)`, in Home Assistant
  `esphome.<gerät>_haus_update`. `adresse` = interne URL von Home Assistant + `/haus_visualisierung_firmware/<version>/haus-display.ota.bin`
  (bis 2.10: `/haus_visualisierung_static/firmware/<version>/…`),
  `pruefsumme` = MD5 der Datei. Das Gerät lädt, prüft, schreibt und startet neu. Auslöser: Update-Entität je Gerät
  oder Websocket `haus_visualisierung/display_update`.
- **Firmware 0.1.x (Abo)**: Attribute der Entität unten über `homeassistant`-Textsensoren.

## Entität `sensor.haus_display_<kennung>`

- **Zustand**: Protokollversion (`1`). Die Firmware vergleicht sie mit ihrer eigenen und zeigt bei Abweichung einen
  Hinweis („Firmware aktualisieren“ bzw. „Integration aktualisieren“).
- **Nicht verfügbar**, solange das Display in den Einstellungen fehlt.
- **Attribute**: `protokoll` (Zahl) und je Bereich ein **JSON-Text** (UTF-8, kompakt). Die Attribute stehen nicht im
  Recorder.

Felder, die leer sind, kommen als `""`, fehlende Zahlen als `-1`. Icons sind Namen der Material Design Icons **ohne**
`mdi:` (z. B. `weather-night`); unbekannte Namen zeigt die Firmware als Ersatzsymbol. Farben sind `#rrggbb` aus der
Palette der Visualisierung.

### `einstellungen`

```json
{"name": "Flur", "seiten": ["start", "energie", "klima", "haus"], "dock_n": 4, "dock": ["start", "klima"], "hinweis": true,
 "hell_tag": 80, "hell_nacht": 10, "wecken": true, "nacht": false, "schoner": 5, "schoner_hell": 20, "start": "kacheln"}
```

`start` (ab Firmware 0.16.0): Aufbau der Startseite, `kacheln` (vier Kacheln) oder `regler` (Säulen aus dem Bereich `raum`; ohne Raum bleiben
die Kacheln).

`schoner`: Minuten ohne Berührung bis zum Bildschirmschoner (0 = aus), `schoner_hell`: Helligkeit dabei in %
(gilt die geringere aus Schoner und Tag/Nacht). Ab Firmware 0.4.0.

`seiten`: Reihenfolge im Dock, `start` immer zuerst; `termine` (Seite „Termine“ ab Firmware 0.10.0, ab 0.12.0 „Heute“), `wetter` (Seite „Wetter“) ab 0.11.0, `einkauf` (Seite „Einkauf“) ab 0.12.0, `musik` (Seite „Musik“) ab 0.13.0, `laden` (Seite „Laden“) ab 0.16.0, ältere ignorieren sie.
`dock_n` (3–5, Standard 4) feste Plätze im Dock, `dock` Seite je Platz (Schlüssel aus `seiten` oder `eigen:0`–`eigen:2`, die
Raumseite ist `eigen:0`); fehlende Plätze füllt die Firmware in Seitenreihenfolge auf, alle übrigen eingeschalteten Seiten stehen
im Blatt „Mehr“. Passen alle (höchstens eine mehr als `dock_n`), gibt es kein „Mehr“. Ab Firmware 0.14.0, ältere zeigen alle
Seiten im Dock. `hell_*` in %, `hell_nacht` gilt, solange `nacht` (Hausmodus
„Nacht“) wahr ist; 0 = dunkel bis zur Berührung. `wecken`: bei neuer Alarm-Meldung hell schalten.

### `kopf`

```json
{"wetter": {"i": "weather-partly-cloudy", "t": "7°", "txt": "Teils bewölkt", "morgen": "morgen 15°"},
 "modus": {"k": "zuhause", "n": "Zuhause", "i": "home-account", "f": "#4fd18b"}}
```

`wetter` fehlt ohne Wetter-Entität; `t` ist die Außentemperatur vom Außenfühler (Einstellungen → Heizung → Außentemperatur, sonst nach Namen), ohne Fühler die der Wetter-Entität. Die Uhrzeit nimmt die Firmware von Home Assistant (Zeitquelle).

### `schoner`

Inhalt des Bildschirmschoners (nur wenn eingeschaltet, sonst `null`), wie am Wandpanel:

```json
{"zeile": [{"i": "weather-partly-cloudy", "t": "7°"}, {"i": "solar-power-variant", "t": "3,2 kW"},
           {"i": "calendar", "t": "Morgen 15°"}, {"i": "home-account", "t": "Zuhause"}],
 "termine": [{"i": "recycle", "f": "#f2c230", "t": "Morgen: Gelbe Tonne", "hot": true}],
 "hinweis": {"i": "check-circle-outline", "t": "Waschmaschine fertig"},
 "status": {"i": "shield-check", "f": "#4fd18b", "t": "Alles in Ordnung"}}
```

Welche Elemente kommen, stellt man unter Einstellungen → Wandpanel → Bildschirmschoner ein (gilt für Panel und
Displays): abgeschaltete Teile fehlen in `zeile`, `hinweis` bzw. `status` ist dann `null`. Optional steht in `zeile`
die Innentemperatur (`home-thermometer`). Ist die Alarmanlage scharf (bzw. wird scharf), steht in `zeile` vorneweg `{"i": "shield-lock", "t": "Scharf · Nacht"}` (mit „Hausmodus“ im Schoner). In `termine` steht vorneweg „Post ist da · 10:42“ (Symbol `bell`, `hot` = `true`), solange
der Briefkasten Post meldet. Die Temperatur bei `weather-*` ist die des Außenfühlers, sonst der
Wetter-Entität (wie `kopf.wetter.t`).

### `klingel`

Klingel-Overlay wie im Panel (Einstellungen → Klingel; je Display unter Displays → „Klingel“ abschaltbar). `null`,
solange es nicht klingelt; die Integration schickt `null` nach der Zeit aus „Automatisch schließen nach“ bzw. 15 s nach
„Tür öffnen“.

```json
{"n": 3, "t": "Es klingelt", "s": "Haustür · 14:32", "tuer": true, "offen": false, "bis": 1795449180,
 "bild": "http://192.168.1.2:8123/api/camera_proxy/camera.g4_hoch?token=…&width=432&height=243"}
```

`n` zählt jedes Klingeln: Ein neues `n` zeigt das Overlay (auch wenn es vorher am Display geschlossen wurde) und weckt
das Display. `t` ist „Es klingelt“, „Es klingelt erneut“ oder „Test: Es klingelt“. `bild` ist ein von Home Assistant
verkleinertes JPEG-Standbild der Kamera (leer ohne Kamera oder ohne interne Adresse); die Firmware lädt es, solange das
Overlay offen ist, alle paar Sekunden neu. `tuer`: Türöffner eingerichtet, Knopf „Tür öffnen“ zeigen (muss zweimal
getippt werden, dann Ziel `klingel:tuer`); `offen`: Türöffner wurde ausgelöst. `bis`: Unix-Zeit, zu der das Overlay
schließt (für die Anzeige „schließt in … s“ und als Sicherung ohne Verbindung).

### `alarm`

Alarm-Vollbild (Firmware ab 0.8.0; je Display unter Displays → „Alarm-Vollbild“ abschaltbar). `null`, solange kein
Alarm offen ist. Gezeigt wird die jüngste Meldung der Stufe „Alarm“, die weder quittiert noch stumm ist:

```json
{"k": "smoke:binary_sensor.wohnzimmer_rauch", "t": "Rauch im Wohnzimmer", "s": "Wohnzimmer Rauchmelder · seit 14:32",
 "i": "fire", "mehr": 1}
```

`k` ist der Schlüssel der Meldung: Ein neues `k` zeigt das Vollbild und weckt das Display (hell, auch nachts, auch aus
dem Bildschirmschoner). `t` Titel, `s` Details und Uhrzeit, `i` Symbol (nur Namen aus der Icon-Liste der Firmware,
sonst `alarm-light`), `mehr` = weitere offene Alarme. Knöpfe „Quittieren“ (Ziel `alarm:ok:<k>`) und „1 h stumm“
(`alarm:stumm:<k>`); danach schickt die Integration den nächsten Alarm oder `null`. Am Display lässt sich das
Vollbild nicht anders schließen. Es liegt über Seiten und Schoner, aber unter Klingel und PIN-Tastenfeld.

### `wecken`

Wecken über einen Bewegungsmelder im Raum (Firmware ab 0.9.0; je Display unter Displays → „Wecken bei Bewegung“).
`null`, solange der Melder nichts meldet (oder keiner gewählt ist), sonst:

```json
{"n": 12, "h": 80, "s": 60}
```

Ein neues `n` weckt das Display: Bildschirmschoner aus, Helligkeit `h` in % (tagsüber „Helligkeit Tag“, im Hausmodus
„Nacht“ die Nacht-Helligkeit, mindestens 10 %), nach `s` Sekunden zurück zur eingestellten Helligkeit. Das Wecken
zählt wie eine Berührung (der Schoner beginnt danach neu zu zählen). Solange der Melder an bleibt, schickt die
Integration alle 30 s ein neues `n`, damit das Display hell bleibt.

### `popup`

Kurze Meldung als kleines Fenster mit „OK“ (Firmware ab 0.9.0; je Display unter Displays → „Kurze Meldungen als
Popup“). `null`, solange nichts wartet:

```json
{"n": 4, "i": "washing-machine", "f": "#4fd18b", "t": "Waschmaschine fertig", "s": "14:32", "mehr": 0, "wecken": true}
```

Popups gibt es für neue Meldungen (Warnung, Info; Alarme nur, wenn das Alarm-Vollbild aus ist), fertige
Haushaltsgeräte und (ab 2.9.0) Erkennungen „Person“ und „Paket“ der Klingelkamera von UniFi Protect („Person an der
Tür“, Symbol `doorbell-video`, `s` = Kamera und Uhrzeit; „OK“ schließt nur das Popup) sowie Heimkommen („Tobias kommt
heim“, Symbol `home-account`, `s` = „in etwa 10 min“ und Uhrzeit; verschwindet bei der Ankunft, Protokoll unverändert); was beim Start der Integration schon offen ist, kommt nicht als Popup. `n` zählt jedes Popup: Ein
neues `n` zeigt das Fenster (über Seiten und Schoner, unter Alarm, Klingel und PIN), bei `wecken` = `true` (nicht im
Hausmodus „Nacht“) auch hell. `s` Details und Uhrzeit, `mehr` = weitere wartende Popups. „OK“ schließt es am Gerät
sofort und schickt `popup:ok:<n>`; die Integration schickt dann das nächste oder `null`. Ein Popup verschwindet auch
von selbst, wenn die Meldung erledigt bzw. das Gerät quittiert ist, spätestens nach 5 Minuten. Höchstens 5 warten.

### `pin`

PIN-Tastenfeld (Firmware ab 0.7.0), `null`, solange nichts abgefragt wird. Tippt man am Display eine Aktion, die laut
Einstellungen → PIN geschützt ist (Tür öffnen, Alarm aus, Abwesend/Urlaub), führt die Integration sie nicht aus,
sondern schickt:

```json
{"n": 7, "t": "Tür öffnen", "k": "38201957", "f": ""}
```

`n` zählt jede Abfrage: Ein neues `n` öffnet das Tastenfeld als Overlay (über allem, auch über der Klingel) und weckt
das Display. `t` ist die geschützte Aktion, `f` ein Fehlertext („Falsche PIN“, „Zu viele Versuche – noch 45 s gesperrt“),
sonst leer. `k` ist ein Einmalschlüssel aus 8 Ziffern: Die Firmware schickt die Eingabe nicht im Klartext, sondern je
Stelle `(PIN-Ziffer + k[Stelle]) mod 10` als Ziel `pin:<ziffern>` (4–8 Stellen); leeres `pin:` = abgebrochen. So steht
die PIN nicht lesbar in der Datenbank von Home Assistant (Dienstaufrufe werden aufgezeichnet). Nach jedem Versuch kommt
ein neues `k` (gleiches `n`): Die Firmware leert dann die Eingabe und zeigt `f`. Bei richtiger PIN führt die Integration
die gemerkte Aktion aus, schickt `null` und lässt das Display 30 s entsperrt. Nach 5 Fehlversuchen ist es 60 s
gesperrt; nach 60 s ohne Eingabe schließt die Integration die Abfrage. Ältere Firmware ignoriert den Bereich und zeigt
den Hinweis „mit PIN geschützt“ (`hinweis`).

### `eigene`

Bis zu drei eigene Seiten (Einstellungen → Displays → „Eigene Seiten“), je bis zu sechs Entitäten. Die Firmware zeigt
jede Seite im Dock nach den festen Seiten; `[]` blendet alle aus.

```json
[{"n": "Wohnzimmer", "i": "sofa",
  "k": [{"i": "lightbulb-on", "f": "#ffc457", "n": "Decke", "v": "an", "vf": "", "s": "Wohnzimmer"}]}]
```

Kacheln eigener Seiten haben auch `a`, `w` und `wa` wie bei `kacheln`.

Hat das Display einen **Raum** (Displays → „Raum“, ab 2.4.0), ist die erste Seite die Raumseite: Name und Symbol des
Bereichs, Raumklima (Temperatur, darunter die Feuchte), der Hausmodus (Tipp wechselt Zuhause ↔ Nacht, aus Abwesend
oder Urlaub zurück nach Zuhause; PIN wie bei `modus:`), bis zu zwei eigene Szenen des Raums (`scene.haus_*`) und
dahinter Lichter und Rollos (zusammen höchstens sechs, Rollos höchstens die Hälfte der freien Plätze). Hausmodus und
Szenen ab 2.9.0, ohne Hausmodus (ausgeschaltet) fehlt die Kachel. Die eigenen Seiten folgen, zusammen bleiben es höchstens drei. Die Ziele `eigen:<seite>:…`
und `wert:eigen:…` zählen die Raumseite als Seite 0 mit. Keine neue Firmware nötig.
Hat der Raum einen CO₂-Fühler (erster nach Namen, wie bei der Luftqualität), trägt die Raumseite zusätzlich `l`:
`{"i": "molecule-co2", "f": "#ff6b6b", "v": "1.520 ppm"}`. Die Farbe folgt der Ampel der Luftqualität (grün unter
`luft.co2_gelb`, gelb bis `luft.co2_rot`, rot darüber; Einstellungen → Haustechnik → Luftqualität); ohne Fühler oder
Wert fehlt `l`. Firmware ab 0.12.0 zeigt Symbol und Wert in dieser Farbe oben rechts im Kopf der Raumseite, ältere
ignorieren das Feld (ab 4.2.0).
`i` ist immer ein Symbol, das die Firmware kennt (`tools/icons.txt` im Firmware-Repository, `DISPLAY_ICONS` in
`display.py`); sonst nimmt die Integration eines passend zur Domäne. Felder der Kacheln wie bei `kacheln`.

### `raum`

Säulen der Raumseite und der Startseite „Regler“ (ab Firmware 0.16.0), `null` ohne Raum oder ohne Licht und Rollo. Die Raumseite bleibt zusätzlich
als erste Seite in `eigene` (für ältere Firmware); ist `raum` da, zeigt die Firmware dort stattdessen die Säulen.

```json
{"n": "Wohnzimmer",
 "s": [{"i": "ceiling-light", "n": "Decke", "v": "70 %", "w": 70, "wa": "hell", "an": true, "ziel": "raum:light.decke"},
       {"i": "window-shutter", "n": "Rollo", "v": "offen", "w": 100, "wa": "pos", "an": true, "ziel": "raum:cover.rollo"}],
 "klima": {"t": "21,4°", "s": "Soll 21,5°", "ziel": "thermo:wohnzimmer"},
 "k": [{"i": "star", "n": "Fernsehen", "s": "Szene", "ziel": "raum:scene.haus_1"}, {"i": "power", "n": "Alles aus", "s": "Licht im Raum", "ziel": "raum:aus"}]}
```

`s`: bis zu vier Säulen (Startseite: die ersten drei). `w` 0–100, `-1` = nicht stellbar (ein Tipp schaltet trotzdem); Ziehen
schickt `wert:<ziel>:<0–100>`. `klima` fehlt ohne Fühler und Thermostat. `k`: bis zu zwei Knöpfe.

### `kacheln`

Liste mit 1–4 Kacheln für die Startseite, in der eingestellten Reihenfolge:

```json
[{"k": "pv_jetzt", "i": "solar-power-variant", "f": "#ffc457", "n": "PV jetzt", "v": "3,2 kW", "vf": "#ffc457",
  "s": "Haus 612 W · Netz −2,4 kW", "b": 78, "bf": "#4fd18b", "u": "Akku 78 %", "hot": false}]
```

| Feld | Bedeutung |
|---|---|
| `k` | Kachelart (siehe unten) |
| `i`, `f` | Icon und Icon-Farbe |
| `n` | Überschrift (klein) |
| `v`, `vf` | Hauptwert und seine Farbe (`""` = Textfarbe) |
| `s` | Zeile darunter |
| `vr`, `sr` | wie `v`/`s`, aber mit farbigen Abschnitten im LVGL-Recolor-Format `#rrggbb Text#` (z. B. „Haus #63c7ff 612 W#“); Firmware ab 0.4.0 nimmt diese, ältere `v`/`s` |
| `b`, `bf` | Balken 0–100 und Farbe; `-1` = kein Balken |
| `u` | unterste Zeile (klein) |
| `hot` | hervorheben (gelber Rahmen, z. B. Mülltonne am Vorabend) |
| `a` | `true`: ein Tipp schaltet bzw. löst aus (`entity:`-Kacheln); die Firmware zeigt sofort „…“, bis der neue Zustand kommt (höchstens 4 s) |
| `an` | `true`: eingeschaltetes Licht, Firmware ab 0.16.0 färbt die Kachel warm |
| `w`, `wa` | per langem Tippen stellbar: aktueller Wert 0–100 und Art (`hell` = Helligkeit eines dimmbaren Lichts, `pos` = Position eines Rollos, `vol` = Lautstärke eines Mediaplayers, Firmware ab 0.13.0 zeigt „%“ bzw. „stumm“); fehlt `w`, ist die Kachel nicht stellbar. Der Regler schickt beim Loslassen `wert:<ziel>:<0–100>` |

Kachelarten: `pv_jetzt`, `energie_heute`, `klima_mittel`, `morgen` (Müll und Termine), `wetter`, `meldungen`,
`geraete`, `strompreis`, `musik` (ab 4.4.0: gewählter Player mit Titel und Lautstärke, Tipp = Play/Pause, langer Tipp =
Lautstärke; Firmware ab 0.13.0 öffnet mit dem Tipp die Seite „Musik“, wenn sie im Dock steht), `entity:<entity_id>`
(Zustand einer Entität; Tippen schaltet Licht, Schalter, Rollo, Schloss; Mediaplayer: Titel, Play/Pause, Lautstärke).
Ab 2.9.0 (jede Firmware ab 0.4.0):

| Kachel | `v` | `s` | `u` | `hot` |
|---|---|---|---|---|
| `heizung` | Speicher oben / unten | Solar mit Leistung und Status der Solarthermie | Vorlauf mit Soll | Störung |
| `lueftung` | Modus mit Stellwert (Tipp: Normal ↔ Intensiv, `a`) | Außenluft | Filter: verbleibende Stunden bzw. „wechseln“ | Störung Abluftlüfter |
| `wasser` | Verbrauch seit Mitternacht (Langzeitstatistik des Zählers) | Hauptventil offen/zu bzw. „Dauerfluss“ | Zählerstand | Dauerfluss |
| `kameras` | „Alle online“ bzw. „n offline“ | letzte Erkennung (Art · Kamera Uhrzeit) | Privatsphäre-Modus an | Kamera offline |

Quellen wie die Karten der Übersicht im Panel: Integration „Solarthermie“ (sonst Speicher, Heizkurve und Vorlauf aus
Einstellungen → Heizung), „Lüftung CW300“, Wasserzähler und Hauptventil aus Einstellungen → Wasser & Gas, UniFi Protect.
Ab Firmware 0.10.0 öffnet ein Tipp auf `morgen` die Seite „Termine“ (ab 0.12.0 „Heute“), wenn sie im Dock steht.

### `hinweis`

Eine Zeile unter den Kacheln oder `null` (Hinweiszeile in den Einstellungen aus):

```json
{"i": "weather-night", "f": "#ffc457", "n": "Gute Nacht", "s": "3 Punkte offen", "knopf": "Prüfen", "ziel": "seite:gute_nacht"}
```

Vorrang: Alarm, Alarmanlage beim Scharfwerden bzw. in der Eingangsverzögerung (Restzeit in `s`, Knopf „Abbrechen“
bzw. „Unscharf“ mit Ziel `anlage:aus`) oder scharf („Scharf · …“ mit Knopf „Unscharf“, vor allen übrigen
Hinweisen), abends (ab 20 Uhr bis zum Nachtende) Gute-Nacht-Check mit offenen Punkten, sonst die wichtigste
Meldung, sonst ein fertiges Haushaltsgerät, sonst „Alles in Ordnung“ (ab 1.13.1). `ziel` beginnt mit `seite:` → Seite auf dem Display öffnen, sonst an den
Dienst schicken (siehe unten); leer = kein Knopf.

### `energie`

```json
{"pv": "3,2 kW", "haus": "612 W", "netz": "2,4 kW", "netz_n": "Einspeisung", "akku": "78 %", "akku_n": "lädt 200 W",
 "fluss": {"pv": 1, "netz": -1, "akku": 1, "haus": 1},
 "kpi": [["Autarkie heute", "72 %"], ["Eigenverbrauch", "41 %"], ["Preis jetzt", "28,4 ct"]]}
```

`fluss`: Richtung der Linien zur Mitte (1 = zur Mitte, −1 = von der Mitte weg, 0 = ruht). `{}` ohne Energiedaten.

Ab Firmware 0.16.0 zusätzlich: `jetzt` („91 % autark“, `""` = unbekannt), `tag` (drei Kennzahlen `[Name, Wert]`: erzeugt, verbraucht,
Preis; Reihenfolge passend zu `detail:kpi:<i>`) und `auto` `{"v": "7,4 kW", "n": "Auto 64 %", "an": 1}` für den fünften Knoten
(`an` = lädt; fehlt ohne Wallbox).

### `laden`

Seite „Laden“ (ab Firmware 0.16.0), `null` ohne die Seite, `{"leer": "Keine Wallbox gefunden"}` ohne Wallbox.

```json
{"st": "lädt", "f": "#4fd18b", "auto": "Ioniq", "soc": 64, "ziel": "Ziel 80 %", "p": "7,4 kW",
 "ab": "Mi 7:00", "ab_s": "fertig gegen 5:40", "ab_f": "#4fd18b",
 "pr": [80, 75, 40], "pr_an": [1, 2], "pr_t": "Lädt 1:00 bis 3:00", "pr_v": "24,1 ct",
 "modi": [["pv", "PV"], ["now", "Sofort"]], "modus": "pv", "g": "Geladen 8,2 kWh", "g_s": "71 % Sonne"}
```

| Feld | Bedeutung |
|---|---|
| `st`, `f` | Zustand und Farbe |
| `soc`, `ziel` | Ladestand in % (`-1` = unbekannt) und Ziel als Text |
| `p` | Ladeleistung, `""` = lädt nicht |
| `ab`, `ab_s`, `ab_f` | Abfahrt aus dem Ladeplan, Zeile darunter mit Farbe; `ab` `""` = keine geplant |
| `pr`, `pr_an` | Strompreis je Stunde ab jetzt (höchstens 16, 0–100, −1 = fehlt), hervorgehoben von/bis (Index, `-1` = nichts) |
| `pr_t`, `pr_v` | Überschrift dazu (geplante Ladezeit, sonst die günstigsten vier Stunden) und Preis jetzt |
| `modi`, `modus` | bis zu fünf Lademodi `[Option, Name]`, gewählte Option |
| `g`, `g_s` | geladene Energie und Sonnenanteil dieses Ladevorgangs |

### `termine`

Seite „Heute“ (bis Firmware 0.11.0 „Termine“, ab 0.10.0), `null`, solange `termine` nicht in `seiten` steht. Bis zu 8
Zeilen für heute und morgen; die Termine von heute stehen ohne Überschrift oben (die Seite heißt so), vor denen von
morgen steht die Überschrift „Morgen“:

```json
[{"z": "ganztags", "t": "Geburtstag Oma", "s": "Familie", "f": "#5aa0ff"},
 {"z": "10:00", "t": "Zahnarzt", "s": "Tobias", "f": "#4cbf6b"},
 {"k": 1, "t": "Morgen"}, {"z": "Abfuhr", "t": "Gelbe Tonne", "s": "Müllabfuhr", "f": "#f2c230"}]
```

`z` Uhrzeit bzw. „ganztags“/„Abfuhr“, `t` Titel, `s` Kalender (Name aus Einstellungen → Termine), `f` Farbe des
Kalenders wie auf der Seite „Kalender“ (Abfuhren: Farbe der Tonne). Termine wie in Kopfzeile und Schoner: laufende
mehrtägige zählen zu heute, begonnene bleiben bis zu ihrem Ende, derselbe Termin aus zwei Kalendern nur einmal. `[]`
zeigt „Heute und morgen nichts geplant“.

### `heute`

Wetterzeile oben rechts auf der Seite „Heute“ (Firmware ab 0.12.0), `null`, solange `termine` nicht in `seiten` steht
oder keine Wetter-Entität gefunden ist:

```json
{"i": "weather-rainy", "t": "6°", "s": "2° bis 9° · Regen ab 15 Uhr"}
```

`i` Symbol und `t` Temperatur jetzt wie in der Kopfzeile, `s` Tief und Hoch des Tages (Tagesvorhersage, sonst die
restlichen Stunden) und Regen bis Mitternacht aus der stündlichen Vorhersage („trocken“, „Regen jetzt“,
„Regen ab 15 Uhr“); ohne Vorhersage der Wetterzustand („Regen“).

### `wetter`

Seite „Wetter“ (Firmware ab 0.11.0), `null`, solange `wetter` nicht in `seiten` steht. Die nächsten 12 Stunden aus der
stündlichen Vorhersage der Wetter-Entität und der Solarprognose des Energie-Dashboards (Forecast.Solar, Solcast …):

```json
{"i": "weather-rainy", "jetzt": "6° · Regen", "h": ["10", "11", "12", …],
 "t": [0, 9, 18, …], "t_v": "4° bis 15°",
 "r": [0, 0, 40, 40, 0, …], "r_v": "0,8 mm · ab 12 Uhr",
 "p": [50, 100, 0, -1, …], "p_v": "3,6 kWh · bis 2,4 kW"}
```

`h` Stunden (die Firmware schreibt jede zweite unter die Kurven), `t`/`r`/`p` Temperatur, Regen und PV schon auf
0–100 skaliert (−1 = fehlt): Temperatur zwischen Minimum und Maximum (mindestens 4 °C Spanne), Regen bis zum
Höchstwert (mindestens 1 mm), PV bis zum Höchstwert (mindestens 500 W). Leere Listen ohne Vorhersage bzw. Prognose,
dann `r_v` „keine Angabe“ bzw. `p_v` „keine Prognose“; `h` leer zeigt „Keine stündliche Vorhersage“.

### `klima`

Bis zu 8 Räume: `[{"n": "Bad", "t": "21,3°", "h": "62 %", "w": true, "c": "#ffc457"}]` (`w` = Schimmelrisiko, lüften;
`c` = Farbe der CO₂-Ampel des Raums, fehlt ohne Fühler; Firmware ab 0.12.0 zeigt sie als Punkt neben der Feuchte).
Ein Tipp auf einen Raum schickt `detail:raum:<i>` (Index in dieser Liste).

Räume mit Thermostat haben zusätzlich (Firmware ab 0.16.0) `i` und `s` (Ist und Soll in Zehntelgrad, für den Balken) und `z`
(Ziel beim Antippen, `thermo:<bereich>`); ohne `z` öffnet ein Tipp wie bisher `detail:raum:<i>`. Im Bereich `kopf` steht dafür
`lueftung` `{"f": "#4fd18b", "t": "Lüftung 45 %"}`.

### `thermostat`

Drehregler für die Solltemperatur (ab Firmware 0.16.0), `null` = keiner offen. Kommt nach einem Tipp mit `thermo:<bereich>`.

```json
{"n": 3, "r": "wohnzimmer", "t": "Wohnzimmer", "ist": "ist 21,4°", "soll": 215, "min": 50, "max": 300, "step": 5, "heizt": true,
 "w": [["water-percent", "#63c7ff", "48 %", "Feuchte"], ["fan", "#4fd18b", "Normal", "Lüftung"]], "verlauf": "detail:raum:2"}
```

`n` zählt jedes Öffnen (wie bei `detail`), `r` ist der Bereich fürs Ziel `soll:<r>:<zehntel>`, `soll`/`min`/`max`/`step` in Zehntelgrad, `w` bis zu
vier Werte `[Symbol, Farbe, Wert, Name]`, `verlauf` das Ziel für den Verlauf (`""` = keiner).

### `detail`

Detailansicht (Firmware ab 0.12.0), `null`, solange keine offen ist. Kommt nur nach einem Tipp mit Ziel
`detail:<schlüssel>` (siehe unten); erst dann holt die Integration die Werte (Langzeitstatistik je Stunde bzw. Tag,
Vorhersagen). Nach 180 s ohne neuen Tipp, mit `detail:zu` oder nach einem `hallo` ist sie wieder `null`.
Ausnahme: Beginnt die Eingangsverzögerung der Alarmanlage, schickt die Integration von sich aus eine Karte
„Alarmanlage ist scharf“ mit Knopf „Unscharf“ (`anlage:aus`) und weckt das Display über `wecken` (60 s); sie
verschwindet, sobald die Anlage nicht mehr in der Eingangsverzögerung ist.

```json
{"n": 4, "i": "thermometer", "f": "#ff8a3d", "t": "Schlafzimmer", "v": "19,0°", "s": "Temperatur je Stunde, letzte 24 h",
 "b": [12, 15, 20, …], "bf": "#ff8a3d", "bn": "#4fd18b", "bx": ["11", "17", "23", "05"], "be": 6,
 "k": [["Feuchte", "50 %"], ["CO₂", "820 ppm"], ["24 h", "18,2 bis 20,1°"]], "z": [],
 "knopf": [["Lüftung intensiv", "lueftung"]]}
```

| Feld | Bedeutung |
|---|---|
| `n` | zählt jede neue Karte; die Firmware öffnet sie nur bei neuem `n` (eine geschlossene kommt nicht von selbst wieder) |
| `i`, `f`, `t`, `s`, `v` | Symbol, Farbe, Titel, Zeile darunter, großer Wert |
| `b` | bis zu 24 Säulen, 0–100 (−1 = fehlt); mit negativen Werten (bis −100, −1000 = fehlt) zeichnet die Firmware eine Mittellinie, positive darüber in `bf`, negative darunter in `bn` (z. B. Netz: Bezug/Einspeisung) |
| `bx`, `be` | Achse: Beschriftung je `be`-ter Säule, beginnend bei der ersten (höchstens 7) |
| `k` | bis zu 3 Kennzahlen `[Name, Wert]` |
| `z` | bis zu 4 Textzeilen, nur ohne Säulen (Meldung, Termin, Geräte) |
| `knopf` | bis zu 2 Knöpfe `[Text, Ziel]`; ein Tipp schließt die Karte und schickt das Ziel an `display_tap` |

### `einkauf`

Seite „Einkauf“ (Firmware ab 0.12.0), `null`, solange `einkauf` nicht in `seiten` steht: offene Einträge der
Einkaufsliste (To-do-Liste, die die Visualisierung als Einkaufsliste nimmt: Einstellungen → Einkauf und Pinnwand bzw.
nach Namen), höchstens 8, `mehr` = weitere:

```json
{"n": "Einkaufsliste", "p": [{"t": "Milch", "s": "2 Liter", "ziel": "einkauf:4f1c…"}], "mehr": 0, "leer": "Alles eingekauft"}
```

Ein Tipp schickt `ziel`; die Firmware zeigt den Eintrag sofort abgehakt, die Integration hakt ihn in der Liste ab.

### `musik`

Seite „Musik“ (ab 4.4.0, Firmware ab 0.13.0), `null`, solange `musik` nicht in `seiten` steht. Ein Player: der zuletzt
mit `musik:wechseln` gewählte, sonst der, der im Raum des Displays spielt, dann irgendeiner, der spielt, einer im Raum,
ein pausierter; Music-Assistant-Player vor den übrigen, Fernseher nicht:

```json
{"n": "Küche", "r": "Erdgeschoss", "t": "Song", "s": "Künstler · Album", "z": "Spielt", "play": true, "vol": 35,
 "bild": "/api/haus_visualisierung/cover/media_player.kueche?token=…", "mehr": 2, "knoepfe": 7,
 "f": [["Radio Bob", "musik:fav:0"], ["Lieblingssongs", "musik:fav:1"]], "pos": 83, "dur": 225, "farbe": "#e0a040",
 "pl": [["Küche", "musik:wahl:media_player.kueche", "Erdgeschoss · Song", 5], ["Überall", "musik:wahl:media_player.alle", "Gruppe · 3 Lautsprecher", 2]],
 "leer": ""}
```

| Feld | Bedeutung |
|---|---|
| `n`, `r` | Player und Raum (leer, wenn gleich) |
| `t`, `s`, `z` | Titel, Künstler · Album, Zustand („Spielt“, „Pausiert“, „Aus“ …) |
| `play` | spielt gerade (Knopf zeigt Pause) |
| `vol` | Lautstärke 0–100, `-1` = nicht stellbar (Regler aus) |
| `bild` | Adresse des Covers (ab 5.2.0 220 × 220 JPEG, vorher 120 × 120; ohne Anmeldung über den Zugriffsschlüssel der Entität), `""` = keins |
| `mehr` | Zahl weiterer Player (Knopf „Wechseln“ bzw. ab Firmware 0.15.1 „Player“) |
| `knoepfe` | Bits: 1 Zurück, 2 Play/Pause, 4 Weiter |
| `f` | Favoriten `[Name, Ziel]` (Music Assistant: Sender, Playlists, Alben; sonst eigene aus den Einstellungen); bis 5.1 höchstens 4, ab 5.2.0 bis zu 8 (Firmware bis 0.15.0 zeigt die ersten 4) |
| `pos`, `dur` | ab 5.2.0: Position und Länge des Titels in Sekunden beim Senden, `-1` = unbekannt (Radio); die Firmware zählt `pos` beim Abspielen selbst weiter |
| `farbe` | ab 5.2.0: Akzentfarbe aus dem Cover (`#rrggbb`), `""` = Standard-Blau; kommt nach, sobald die Integration das Cover gelesen hat |
| `pl` | ab 5.2.0: bis zu 8 Player fürs Blatt `[Name, Ziel, Zeile darunter, Bits]`, Bits: 1 spielt, 2 Gruppe, 4 gewählt; `[]` bei nur einem Player |
| `leer` | Text ohne Player |

### `gute_nacht`

```json
{"n": 3, "txt": "3 Punkte sind noch offen.", "mehr": 0,
 "p": [{"g": "Garage & Tore", "i": "garage-open-variant", "n": "Garagentor", "s": "Einfahrt · offen",
        "knopf": "Schließen", "ziel": "gn:cover.garagentor"}]}
```

Höchstens 8 Punkte in `p`, `mehr` = weitere. Gruppen und Reihenfolge wie im Panel. `knopf` leer = nur Anzeige
(z. B. Fenstersensor).

### `haus`

```json
{"modus": "zuhause", "modi": [["zuhause", "Zuhause", "home-account"], ["nacht", "Nacht", "weather-night"], …],
 "meldungen": [{"l": "warn", "t": "Schlafzimmer · Fenster offen"}], "geraete": ["Waschmaschine fertig"],
 "los": [{"z": "10:19", "i": "alert", "f": "#ff6b5b", "t": "Wasser im Keller"},
         {"z": "gestern 18:02", "i": "doorbell-video", "f": "#5aa0ff", "t": "Es hat geklingelt"}]}
```

`los` (Firmware ab 0.11.0): „Was war los?“, die letzten bis zu vier Ereignisse von heute und gestern aus der Zeitleiste
(Klingel, Türen und Schlösser, Kamera-Erkennungen, Alarme; keine Bewegung), neueste zuerst: `z` Uhrzeit, `i` Symbol,
`f` Farbe, `t` Text. Die Firmware zeigt so viele, wie unter Meldungen und Geräten noch Platz ist. Neu abgefragt nach
15 s bei Tür, Klingel, Erkennung oder Alarm, sonst alle 5 Minuten.

## NSPanel als Alarm-Panel (Firmware `haus-nspanel`)

Das Sonoff NSPanel EU (3,5", Nextion 480×320) läuft mit der Firmware `haus-nspanel.yaml` aus ha-haus-display. Die
Oberfläche ist die fertige Nextion-Datei `nspanel/alarm.tft` (sechs Seiten); Gerätenamen beginnen mit `haus-nspanel`.
Das Display ist in den Einstellungen als „NSPanel“ zugeordnet (`typ: "nspanel"`) und bekommt nur zwei Bereiche über
dieselbe Aktion `haus_daten`: `protokoll` (wie oben) und `panel`. Alle anderen Bereiche und Firmware-Updates des
4"-Displays gehen nie an ein NSPanel. Firmware-Updates kommen wie beim 4"-Display über `haus_update` (Adresse, MD5), aber
aus den eigenen Releases `nspanel-vX.Y.Z` (Dateien `haus-nspanel.factory.bin`/`.ota.bin`, `manifest.json`, `firmware.json`
mit `protokoll` = `np::PROTOKOLL` aus `nspanel/nspanel.h`), ausgeliefert unter `/haus_visualisierung_firmware_nspanel/<version>/`.

```json
{"seite": "countdown", "t": {"t_count": "27", "t_art": "Abwesend", "t_tor": "Tor geschlossen"}, "j": {"j_count": 90, "j_tor": 0},
 "zahl": 27, "ges": 30, "piep": "ausgang", "ton": [4, "ok"], "hell": 80, "ruhe": 20, "ruhe_s": 300, "toene": true, "klick": true, "laut": 100}
```

| Feld | Bedeutung |
|---|---|
| `seite` | `unscharf`, `scharf`, `offen`, `countdown`, `pin`, `alarm` (Seite 0–5 der Nextion-Datei) |
| `t` | Texte je Komponente (`t_…`, Name wie in der Nextion-Datei), UTF-8; die Firmware wandelt nach ISO-8859-1, `\n` = Zeilenumbruch |
| `j` | Balken je Komponente (`j_…`), 0–100 |
| `zahl`, `ges` | Countdown in Sekunden und Gesamtdauer; die Firmware zählt selbst jede Sekunde weiter (`t_count`, `j_count`; auf `pin` als m:ss) |
| `piep` | Ton im Sekundentakt: `ausgang` (Ausgangsverzögerung, die letzten 10 s schneller), `eingang` (Eingangsverzögerung), `alarm` (alle 2 s), `""` = still |
| `ton` | `[n, art]` einmaliger Ton, wenn sich `n` ändert: `ok`, `fehler` |
| `hell`, `ruhe`, `ruhe_s` | Helligkeit in %, nach `ruhe_s` Sekunden ohne Berührung `ruhe`; bei Countdown, PIN, Alarm und offenen Sensoren immer `hell` |
| `toene`, `klick` | Summer an/aus; kurzer Klick bei Berührung und Tasten |
| `laut` | Lautstärke des Summers in % (10–100, fehlt = 100), für alle Töne; Firmware nach 0.2.3, ältere ignorieren es |

Tipps kommen über `display_tap` mit `np:<seite>:<komponente>` (Seite 0–5, Komponente = Nummer in der Nextion-Datei,
also Anlegereihenfolge) und `np:taste:l` bzw. `np:taste:r` für die beiden Tasten unter der Anzeige. Die Relais der
Tasten sind eigene Schalter-Entitäten („Relais 1/2“, 230 V); welche Entität eine Taste schaltet, steht in den
Einstellungen (z. B. ein Relais oder das Garagentor). Die Temperatur des Panels ist ein eigener Sensor („Temperatur“,
mit Korrektur-Zahl) und steht auf den Seiten unscharf/scharf.

## Dienst `haus_visualisierung.display_tap`

```yaml
action: haus_visualisierung.display_tap
data: {display: haus-display-a1b2c3, ziel: "gn:light.kueche"}
```

`display` ist der Gerätename (Firmware ab 0.2.0) oder die Kennung (0.1.x).

| `ziel` | Wirkung |
|---|---|
| `gn:<entity_id>` | diesen Gute-Nacht-Punkt schließen bzw. ausschalten (nur wenn er gerade offen ist) |
| `gn_alle` | alle offenen Punkte mit Aktion schließen |
| `modus:<zuhause\|nacht\|abwesend\|urlaub>` | Hausmodus setzen (die Firmware zeigt vorher den Gute-Nacht-Check, wenn `gute_nacht.n > 0`) |
| `kachel:<0–3>` | Kachel angetippt: `entity:`-Kacheln schalten (Licht, Schalter, Lüfter, Abdeckung, Schloss, Helfer umschalten; Szene, Skript, Taster auslösen), `lueftung` wechselt Normal ↔ Intensiv. Ab Firmware 0.4.0 öffnen Energie-, Klima-, Meldungs- und Geräte-Kacheln stattdessen ihre Seite, wenn sie eingeschaltet ist, und melden nichts. Alle anderen (Sensoren, Heizung, Wasser, Kameras …) öffnen die Detailansicht (ab 4.2.0, Firmware ab 0.12.0). |
| `eigen:<seite>:<kachel>` | Kachel einer eigenen Seite angetippt (Seite 0–2, Kachel 0–5): schaltet wie eine `entity:`-Kachel; Hausmodus der Raumseite: Zuhause ↔ Nacht; Sensoren öffnen die Detailansicht (Firmware ab 0.12.0) |
| `wert:<kachel:N\|eigen:p:k>:<0–100>` | Regler nach langem Druck auf eine stellbare Kachel: Licht auf diese Helligkeit (0 = aus), Rollo auf diese Position |
| `klingel:tuer` | „Tür öffnen“ im Klingel-Overlay (nur während es klingelt): Türöffner aus Einstellungen → Klingel auslösen wie im Panel (Schloss öffnen, Schalter mit Impuls, Taste, Skript) |
| `alarm:ok:<k>`, `alarm:stumm:<k>` | Alarm-Vollbild: Meldung `k` quittieren bzw. 1 h stummschalten wie im Panel (Benutzer im Protokoll: „Display <Name>“); ist `k` nicht mehr aktiv, passiert nichts |
| `pin:<ziffern>` | Eingabe im PIN-Tastenfeld, verschleiert mit `k` aus dem Bereich `pin`; `pin:` = abgebrochen |
| `popup:ok:<n>` | Popup `n` mit „OK“ geschlossen: nächstes Popup schicken; bei „… fertig“ das Gerät quittieren |
| `geraet_ok` | fertige Haushaltsgeräte quittieren |
| `sauger:<entity_id>` | Hinweis „… saugt“ angetippt: Saugroboter zurück zur Station (keine neue Firmware nötig) |
| `detail:<schlüssel>` | Detailansicht öffnen (Firmware ab 0.12.0): `pv`, `netz`, `akku`, `haus` (Kreise der Seite Energie), `kpi:<0–2>` (Kennzahlen: Preis → Strompreis, sonst Rückblick), `raum:<i>` (Seite Klima), `wetter`, `prognose` (Seite Wetter), `meldung:<i>`, `geraete`, `los:<i>` (Seite Haus), `termin:<i>` (Seite Heute, Index wie in `termine`); `zu` schließt |
| `raum:<entity_id>`, `raum:aus` | Säule bzw. Szene des Raums schalten, alle Lichter des Raums aus (Firmware ab 0.16.0); nur Entitäten aus dem Bereich `raum`. `wert:raum:<entity_id>:<0–100>` stellt eine Säule |
| `thermo:<bereich>`, `thermo:zu` | Drehregler für die Solltemperatur öffnen bzw. schließen |
| `soll:<bereich>:<zehntel>` | Solltemperatur setzen (z. B. `215` = 21,5 °C), in den Grenzen des Thermostats |
| `laden:modus:<option>` | Lademodus der Wallbox wählen (Option aus `laden.modi`) |
| `einkauf:<uid>` | Eintrag der Einkaufsliste abhaken (Seite „Einkauf“) |
| `anlage:aus`, `anlage:an` | Alarmanlage unscharf bzw. scharf (Abwesend) schalten, mit dem hinterlegten Code; geschützt wie „Alarm aus“ bzw. „Abwesend/Urlaub“ (PIN-Tastenfeld). Kachel einer Alarmanlage (`entity:alarm_control_panel.*`) schaltet genauso |
| `musik:play`, `musik:weiter`, `musik:zurueck` | Seite „Musik“: Play/Pause, nächster bzw. vorheriger Titel des gewählten Players |
| `musik:wechseln` | nächsten Player wählen (je Display gemerkt) |
| `musik:wahl:<entity_id>` | Player aus `musik.pl` wählen (ab 5.2.0, je Display gemerkt) |
| `musik:vol:<0–100>` | Lautstärke des gewählten Players |
| `musik:leiser`, `musik:lauter` | Lautstärke um 2 % (ab 5.2.0, Knöpfe − / + ab Firmware 0.15.1) |
| `musik:fav:<i>` | Favorit `i` aus `musik.f` auf dem gewählten Player abspielen |
| `lueftung` | Lüftung Normal ↔ Intensiv (Knopf in der Detailansicht eines Raums) |
| `np:<seite>:<komponente>`, `np:taste:l\|r` | nur NSPanel: Knopf der Nextion-Seite bzw. Taste unter der Anzeige (Abschnitt „NSPanel als Alarm-Panel“) |
| `hallo` | Gerät ist (neu) verbunden: alle Bereiche neu schicken; nicht zugeordnetes Gerät bekommt `protokoll` = `""` |

Unbekannte Ziele und Displays werden ignoriert (Warnung im Log).

## Versionen und Kompatibilität

- Neue Felder, Kachelarten oder Ziele kommen **ohne** neue Protokollversion; die Firmware ignoriert Unbekanntes.
- Umbenennen, Entfernen oder geänderte Bedeutung erhöht die Version. Die Integration liefert dann nur noch die neue.

| Protokoll | Haus Visualisierung | ha-haus-display |
|---|---|---|
| 1 (Design „Dunkel“: Startseite „Regler“, Raumseite mit Säulen, Solltemperatur, Seite „Laden“, Auto im Energiefluss; Bereiche `raum`, `thermostat`, `laden`) | ab der nächsten Version | ab 0.16.0 |
| 1 (NSPanel EU als Alarm-Panel: Bereich `panel`, Ziele `np:*`) | ab der nächsten Version | haus-nspanel ab 0.1.0 |
| 1 (Musik: großes Cover mit Akzentfarbe, Fortschritt, Lautstärke − / +, Blatt mit Favoriten und Playern samt Gruppen; `pos`/`dur`/`farbe`/`pl`, Ziele `musik:wahl`/`leiser`/`lauter`) | ab 5.2.0 | ab 0.15.1 |
| 1 (Dock wie am Handy: feste Plätze und „Mehr“, `dock_n`/`dock` in `einstellungen`) | ab 4.5.0 | ab 0.14.0 |
| 1 (Seite „Musik“, Kachel `musik`, Lautstärke `wa: "vol"`, Ziele `musik:*`) | ab 4.4.0 | ab 0.13.0 |
| 1 (CO₂-Ampel im Kopf der Raumseite, Feld `l` in `eigene`) | ab 4.2.0 | ab 0.12.0 |
| 1 (Seite „Termine“ wird „Heute“ mit Wetterzeile, Bereich `heute`) | ab 3.6.0 | ab 0.12.0 |
| 1 (Seite „Wetter“, „Was war los?“ auf der Seite Haus, Tipp aufs Wetter öffnet die Seite Wetter; Firmware aus GitHub-Releases) | ab 3.0.0 | ab 0.11.0 |
| 1 (Seite „Termine“, Tipp auf Termine öffnet sie; Kacheln Heizung/Lüftung/Wasser/Kameras, Raumseite mit Hausmodus und Szenen, Kamera-Popups: jede ab 0.4.0 bzw. 0.9.0) | ab 2.9.0 | ab 0.10.0 |
| 1 (Wecken über Bewegungsmelder, Popups, Raumseite) | ab 2.4.0 | ab 0.9.0 (Raumseite: jede ab 0.4.0) |
| 1 (Alarm-Vollbild) | ab 1.22.0 | ab 0.8.0 |
| 1 (PIN-Tastenfeld) | ab 1.20.0 | ab 0.7.0 |
| 1 (Stellen per langem Tippen, Rückmeldung beim Tippen, Wischen, Verbindungsanzeige) | ab 1.18.0 | ab 0.6.0 |
| 1 (Klingel-Overlay) | ab 1.16.0 | ab 0.5.0 |
| 1 (eigene Seiten, Bildschirmschoner, farbige Werte, Kacheln antippbar) | ab 1.15.0 | ab 0.4.0 |
| 1 (Push, Update über das Netz, API-Schlüssel je Gerät) | ab 1.14.0 | ab 0.3.0 |
| 1 (Push, Einrichten im Panel) | ab 1.13.0 | ab 0.2.0 |
| 1 (Abo der Entität) | ab 1.12.0 | 0.1.x |
