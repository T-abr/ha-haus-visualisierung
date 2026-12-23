# Backlog

Ideen für spätere Versionen, sortiert nach Priorität und dann Aufwand. Nichts davon ist umgesetzt.
Aufwand grob: **S** bis ein Abend, **M** ein bis zwei Abende, **L** mehr.

Wenn ein Punkt umgesetzt wird: hier streichen und in `changelog.d/` beschreiben (wird beim Release ins `CHANGELOG.md` übernommen).

## Übersicht

| # | Idee | Priorität | Aufwand | Status |
|---|------|-----------|---------|--------|
| 1 | ~~Gute-Nacht- und Verlassen-Check~~ | hoch | S | umgesetzt |
| 2 | ~~Müll und Termine im Kopf und im Schoner~~ | hoch | S | umgesetzt |
| 3 | ~~„Fertig“-Meldungen für Haushaltsgeräte~~ | hoch | M | umgesetzt |
| 4 | ~~Wasser und Gas mit Leck-Erkennung~~ | hoch | M | umgesetzt |
| 5 | Heizung je Raum: Sollwert und Wochenplan | niedrig | M–L | vorgemerkt |
| 6 | Garten und Bewässerung mit Regenvorhersage | mittel | M | neu |
| 7 | ~~Wartungsplaner fürs Haus~~ | mittel | M | umgesetzt |
| 8 | ~~Rückblick und Vorjahresvergleich~~ | mittel | M | umgesetzt |
| 9 | ~~Grundriss-Ansicht je Etage~~ | niedrig | L | umgesetzt |
| 10 | ~~Anwesenheits-Simulation im Urlaub~~ | niedrig | M | umgesetzt |
| 11 | Nachtmodus fürs Wandpanel | später | S | vorgemerkt |
| 12 | Geräte-Warnungen (offline, Updates) | später | S | vorgemerkt |
| 13 | Kamera-Raster auf Sicherheit | später | M | vorgemerkt |
| 14 | Täglicher bzw. wöchentlicher Push-Bericht | später | M | vorgemerkt |
| 15 | Intelligentes Laden der Wallbox: Ladeplan, Wochenplan, Meldungen umgesetzt (evcc); offen: Abfahrt aus dem Kalender, Hausakku schonen, Kosten je Monat, 4"-Display | später | L | teilweise umgesetzt |
| 16 | ~~Musik- und Medienseite~~ | später | L | umgesetzt |
| 17 | ~~Display-Firmware aus GitHub-Releases statt mitgeliefert~~ | mittel | M | umgesetzt |
| 18 | ~~Unwetter und „Regen kommt, Fenster offen“~~ | hoch | M | umgesetzt |
| 19 | ~~Einstellungen sichern und wiederherstellen~~ | hoch | S | umgesetzt |
| 20 | ~~Einrichtungs-Check~~ | hoch | S–M | umgesetzt |
| 21 | ~~PIN für heikle Aktionen (Wandpanel, Display)~~ | hoch | M | umgesetzt |
| 22 | ~~Zeitleiste „Was war los?“~~ | mittel | M | umgesetzt |
| 23 | ~~Szenen je Raum (auch als Display-Kachel)~~ | mittel | M | umgesetzt |
| 24 | ~~Display: Alarm-Vollbild mit Quittieren~~ | mittel | M | umgesetzt |
| 25 | Display: Relais als Lichtschalter | niedrig | M | neu |
| 26 | ~~Display: Wecken über Bewegungsmelder im Raum~~ | mittel | S | umgesetzt |
| 27 | ~~Display: kurze Meldungen als Popup~~ | mittel | S–M | umgesetzt |
| 28 | ~~Display: Raumbezug je Display~~ | mittel | M | umgesetzt |
| 29 | ~~Display: Wetter-/PV-Seite mit Stundenverlauf~~ | niedrig | M | umgesetzt |
| 30 | ~~Display-Speicher: Schriften, gemeinsame Stile~~, interner Puffer | später | M–L | teilweise umgesetzt |
| 31 | ~~Display-Firmware in kleinere Dateien aufteilen~~ | mittel | M | umgesetzt |
| 32 | ~~„Jetzt lüften“-Hinweis aus innen/außen Feuchte~~ | mittel | S–M | umgesetzt |
| 33 | ~~Display: „Was war los?“ kurz auf der Seite Haus~~ | mittel | S–M | umgesetzt |
| 34 | Aufräumen für 3.0.0 (Mindestversion HA, Altlasten, große Dateien) | hoch | M | für 3.0.0 |
| 35 | Gastmodus mit eingeschränkter Ansicht und WLAN-QR-Code | mittel | M | neu |
| 36 | ~~Display: Luftqualität je Raum~~ | niedrig | S–M | umgesetzt (CO₂-Ampel auf der Raumseite) |
| 37 | Saugroboter: Live-Position im Grundriss | niedrig | L | neu |

„Umgesetzt“: seit Version 1.11.0 (1–10) bzw. 1.17.0 (18–21) enthalten. „Neu“: im Backlog, noch nicht
ausgewählt. „Vorgemerkt“: gute Idee, aber im Moment nicht spannend (Tobias, 2026-11-23). „Zurückgestellt“: erst
angehen, wenn die genannte Bedingung eintritt. „Für 3.0.0“: von Tobias am 2026-12-07 für Version 3.0.0 ausgewählt.

## Version 3.0.0

Ausgewählt von Tobias (2026-12-07), je Punkt ein eigener Thread:
- **A Grundriss** (Idee 9): neue Variante der Übersicht, auch fürs Wandpanel.
- **B Aufräumen** (Idee 34): bricht bewusst Altes, rechtfertigt den Hauptversionssprung.
- **C Displays entkoppeln** (Idee 17) plus ein gesammelter Firmware-Stand mit den Ideen 29 und 33.
Danach als 3.x: „Jetzt lüften“ mit CW300-Kopplung (32) sowie Garten und Bewässerung (6).

## Neue Ideen

### 1. ~~Gute-Nacht- und Verlassen-Check~~ (umgesetzt, siehe CHANGELOG)
Ein Knopf „Gute Nacht“ bzw. „Ich gehe“ (Übersicht, Wandpanel, Handy) zeigt vor dem Moduswechsel, was noch offen
ist: Fenster und Türen offen, Licht an, Tür nicht verriegelt, Garage offen, Herd/Bügeleisen an. Jede Zeile mit
„Schließen/Ausschalten“, unten „Trotzdem Nacht/Abwesend“. Baut auf Hausmodus, Fenster- und Lichtgruppen auf, die
es schon gibt; geschaltet wird nur auf Tippen.

### 2. ~~Müll und Termine im Kopf und im Schoner~~ (umgesetzt, siehe CHANGELOG)
Abfuhrtermine aus `calendar.*` oder Abfall-Integrationen (z. B. Waste Collection Schedule) und die nächsten
Familientermine: „Morgen: Gelbe Tonne“ in der Kopfzeile und im Bildschirmschoner, am Vorabend hervorgehoben,
optional Erinnerung über die vorhandenen Meldungen. Einstellbar, welche Kalender zählen.

### 3. ~~„Fertig“-Meldungen für Haushaltsgeräte~~ (umgesetzt, siehe CHANGELOG)
Waschmaschine, Trockner, Spülmaschine über ihre Leistung (Steckdose mit Messung) oder ihren Programmstatus:
läuft seit, Restzeit, „fertig seit 12 min“, Energie und Kosten je Durchgang (mit dem vorhandenen Strompreis).
Kleine Karte auf der Übersicht, Hinweis im Schoner, Meldung bei „fertig“, Quittieren durch Tippen oder Tür auf.
Dazu Tipp „jetzt starten, PV-Überschuss“ bzw. günstiges Zeitfenster.

### 4. ~~Wasser und Gas mit Leck-Erkennung~~ (umgesetzt, siehe CHANGELOG)
Verbrauch je Tag/Woche/Monat für Wasser und Gas (gleiche Zeitraum-Umschalter wie Energie), Kosten, Vergleich zum
Schnitt. Warnregel „Dauerfluss“: läuft nachts über längere Zeit Wasser, gibt es eine Warnung im Alarmmanager,
optional mit Hauptventil schließen (nur mit Rückfrage). Wassermelder fließen mit ein.

### 5. Heizung je Raum: Sollwert und Wochenplan
Auf Raum- und Klimaseite die Solltemperatur der Thermostate (`climate.*`) direkt ändern, Abweichung Ist/Soll
anzeigen und einen einfachen Wochenplan je Raum (Komfort/Absenkung nach Uhrzeit) pflegen. Kopplung an den
Hausmodus: Abwesend/Urlaub senkt ab, Fenster offen pausiert. Der Plan läuft im Backend, nicht im Browser.

**Vorgemerkt (Tobias, 2026-11-30):** Bei Fußbodenheizung bringt eine Steuerung je Raum wenig (träge, kaum
Absenkung möglich). Erst angehen, wenn sich das ändert, oder nur als Anzeige Ist/Soll.

### 6. Garten und Bewässerung mit Regenvorhersage
Bodenfeuchte, Ventile und Regen der letzten Tage auf einer Karte (Raum „Garten“), dazu ein Hinweis aus der
vorhandenen Vorhersage: „Heute nicht gießen, morgen 8 mm Regen“ bzw. „3 Tage trocken über 28 °C: abends gießen“.
Ventil mit Laufzeit starten, nur auf Tippen. Gleiche Logik wie die Beschattungshinweise.

### 7. ~~Wartungsplaner fürs Haus~~ (umgesetzt, siehe CHANGELOG)
~~Aufgaben nach Betriebsstunden~~ (umgesetzt: Zeit/Stunden/beides, Lüftungsfilter der CW300 als feste Aufgabe). ~~Batteriewechsel direkt aus der Batterieseite übernehmen~~ (umgesetzt: Knopf „Gewechselt“, Abschnitt „Batteriewechsel“).

Liste wiederkehrender Aufgaben mit Fälligkeit: Lüftungsfilter, Heizungswartung, Rauchmelder testen, Kaminkehrer,
Batteriewechsel (aus der Batterieseite übernommen), Wasserfilter, Auto/Wallbox. Fällige Punkte in den Meldungen,
„Erledigt“ setzt das nächste Datum. Optional nach Betriebsstunden (z. B. Pumpe, Filter nach Laufzeit).

### 8. ~~Rückblick und Vorjahresvergleich~~
Umgesetzt als Karte „Rückblick“ auf der Energie-Seite (siehe `CHANGELOG.md`): Monat gegen Vormonat und Vorjahresmonat
für PV, Verbrauch, Bezug, Einspeisung, Autarkie, Kosten, Temperaturen und Heizgradtage, dazu Rekorde des Jahres.
Dazu Wasser und Gas (Zähler der Karte „Wasser & Gas“, feste Preise) und Gas je Heizgradtag als nach Kälte bereinigter Heizverbrauch.

### 9. ~~Grundriss-Ansicht je Etage~~ (umgesetzt, siehe CHANGELOG)
Eigenes Bild oder SVG des Grundrisses je Etage hochladen, Räume als Flächen markieren. Darauf Temperatur als
Farbe, offene Fenster, Licht an, Bewegung; Tipp auf einen Raum öffnet die Raumseite. Als fünfte Variante der
Übersicht oder eigene Seite. Größter Aufwand ist der Editor zum Markieren der Räume.

### 10. ~~Anwesenheits-Simulation im Urlaub~~ (umgesetzt, siehe CHANGELOG)
Im Hausmodus „Urlaub“ schalten ausgewählte Lichter und Rollos nach dem Muster der letzten Wochen aus dem Verlauf,
leicht zufällig verschoben. Läuft im Backend, Protokoll im Panel, endet automatisch bei Rückkehr.

### 17. ~~Display-Firmware aus GitHub-Releases statt mitgeliefert~~ (umgesetzt, 3.0.0)
Bisher liegt die Firmware der Wanddisplays der Integration bei (`firmware/`), jede neue Firmware braucht also
ein neues Release der Visualisierung. Stattdessen schaut die Visualisierung selbst in den Releases von
[ha-haus-display](https://github.com/T-abr/ha-haus-display) nach einer neuen Version: regelmäßig (z. B. alle
6–12 Stunden) und per Knopf „Nach Firmware suchen“ in Einstellungen → Displays. Eine neue Firmware wird
heruntergeladen, zwischengespeichert und über die vorhandene Update-Entität je Display per OTA aufgespielt
(Aufspielen weiter nur auf Tippen bzw. über die Update-Entität). Auch das Flashen im Browser nutzt dann die
heruntergeladene Datei. Prüfen: Version und Protokoll passen zusammen, Prüfsumme, Fallback auf die zuletzt
geladene Firmware ohne Internet.

**Entscheidung (Tobias, 2026-12-07):** ha-haus-display wird öffentlich, Download ohne Token; die Integration liefert
keine Firmware mehr mit.

### 18.–21. ~~Wetterwarnungen, Sicherungen, Einrichtungs-Check, PIN~~ (umgesetzt, siehe CHANGELOG 1.17.0)
~~Offen bei 21: Tastenfeld für die PIN am Wanddisplay~~ (umgesetzt, Firmware ab 0.7.0; ältere Firmware sperrt
geschützte Aktionen weiter mit Hinweis).

### 22. ~~Zeitleiste „Was war los?“~~ (umgesetzt, Standbilder 7 Tage)
Tür, Klingel mit Standbild, Bewegung, Moduswechsel und Alarme als Verlauf auf der Seite Sicherheit, nach Tag
gruppiert und filterbar. Praktisch nach dem Urlaub oder wenn man unterwegs war. Quelle: Recorder bzw. Logbuch und
das Protokoll des Alarmmanagers; Standbilder der Klingel bei jedem Klingeln merken.

### 23. ~~Szenen je Raum~~ (umgesetzt)
Stimmungen wie Kino, Essen oder Putzen im Panel anlegen (Lichter mit Helligkeit/Farbe, Rollos mit Position) und mit
einem Tipp schalten: auf der Raumseite, im Schnellzugriff und als Kachel am Wanddisplay. Vorhandene `scene.*`
weiter nutzbar.

### 24. ~~Display: Alarm-Vollbild mit Quittieren~~ (umgesetzt, Bereich `alarm`, Firmware ab 0.8.0)

### 25. Display: Relais als Lichtschalter
Die Guition-Variante mit Relais macht das Display zum echten Wandschalter: Relais je Kanal einer Kachel zuordnen,
schaltet auch ohne WLAN bzw. ohne Home Assistant. Braucht neue Firmware und die Relais-Hardware.

### 26. ~~Display: Wecken über Bewegungsmelder im Raum~~ (umgesetzt, siehe CHANGELOG)
Je Display einen Bewegungsmelder wählen: erkennt er Bewegung, wird das Display hell bzw. verlässt den
Bildschirmschoner, wie das Wandpanel. Läuft fast ganz über die Integration (Wecken wie bei neuem Alarm).

### 27. ~~Display: kurze Meldungen als Popup~~ (umgesetzt, siehe CHANGELOG)
Ereignisse wie „Waschmaschine fertig“ oder „Fenster Bad offen, es regnet“ erscheinen als kleines Popup mit „OK“
statt nur in der Hinweiszeile. Braucht neue Firmware.

### 28. ~~Display: Raumbezug je Display~~ (umgesetzt, siehe CHANGELOG)
Ein Display bekommt einen Bereich (Raum): eine Seite zeigt Temperatur, Feuchte, Licht und Rollos dieses Raums
automatisch, ohne Kacheln von Hand einzurichten. Firmware nur, wenn die Seite eigene Darstellung braucht.

### 29. ~~Display: Wetter-/PV-Seite mit Stundenverlauf~~ (umgesetzt, 3.0.0)
Temperatur, Regen und erwartete PV-Leistung der nächsten Stunden als kleine Kurven. Braucht neue Firmware.
Wieder vorgeschlagen beim Angleichen des Displays an die Visualisierung (Tobias, 2026-12-05: vorerst Backlog).

### 30. Display-Speicher: Schriften, gemeinsame Stile, interner Puffer (teilweise umgesetzt)
Restpunkte 6–8 der Display-Optimierung, zurückgestellt nach den Messwerten von Firmware 0.6.1 (Tobias, 2026-11-24):
intern 75,9 KB frei, größter Block 64 KB, PSRAM 5,8 MB frei, Loop-Zeit max. 66 ms je Minute (Neuzeichnen des
ganzen Bildschirms, im Alltag nicht spürbar).
- ~~**Schriften reduzieren**~~ umgesetzt (Tobias, 2026-11-26): Roboto 12 → 13, 14 → 15, 17 → 16, acht statt elf Größen.
- ~~**Gemeinsame LVGL-Stile statt Einzelfarben**~~ umgesetzt (2026-11-26): Labels holen Schrift und Grau aus
  Schriftstilen (`oberflaeche/stile.yaml` im Display-Repo).
- **Zeichenpuffer intern statt PSRAM** (offen, bewusst ausgelassen): der 25-%-Puffer (115 KB) passt nicht in den freien internen Speicher; ein
  kleinerer nähme WLAN und API den Platz.

**Wieder aufgreifen,** wenn der Diagnose-Sensor „Speicher frei“ unter etwa 40 KB oder „Größter freier Block“ unter
etwa 20 KB fällt oder das Display spürbar träge wird. Die Ursache langer Loops zeigt das USB-Log als Warnung
„took a long time“ mit dem Namen des Bausteins (auch bei Stufe INFO).

### 31. ~~Display-Firmware in kleinere Dateien aufteilen~~ (umgesetzt, Display-PR #10)
`haus-display/basis.yaml` im Repo ha-haus-display hat über 4.400 Zeilen in einer Datei. Aufgeteilt nach Themen
(z. B. Seiten, Kacheln, Kopfzeile, Schoner, Einrichtung, Sensoren) per ESPHome-`packages`/`!include` müssen Threads
nur den passenden Teil lesen; das spart Verlauf und Nutzung. Verhalten und Firmware bleiben gleich; Aufbau-Abschnitt
im README des Display-Repos nachziehen.

### 32. ~~„Jetzt lüften“-Hinweis aus innen/außen Feuchte~~ (umgesetzt mit der Luftqualität je Raum)
Aus Temperatur und Feuchte innen und außen die absolute Feuchte berechnen (baut auf Taupunkt und Schimmelrisiko
der Klimaseite auf): lohnt Lüften gerade, weil die Außenluft trockener ist, zeigt der Raum „Jetzt lüften, ca.
10 min“; ist das Fenster lange offen und der Raum kühlt aus, „Fenster schließen“. Hinweis auf Raum- und Klimaseite,
optional in den Meldungen. Regel im Backend (`alerts.py`), passt auch ohne Heizungssteuerung je Raum (siehe 5).

### 33. ~~Display: „Was war los?“ kurz auf der Seite Haus~~ (umgesetzt, 3.0.0)
Die letzten drei bis vier Ereignisse der Zeitleiste (Klingeln, Tür, Alarm, Kamera-Erkennung) als Zeilen auf der
Seite „Haus“, Quelle wie die Zeitleiste (zeitleiste.py). Braucht neue Firmware. Vorgeschlagen beim Angleichen des
Displays (Tobias, 2026-12-05: vorerst Backlog).

### 34. Aufräumen für 3.0.0
Bewusst nicht abwärtskompatibel, deshalb in der Hauptversion: Mindestversion von Home Assistant anheben (bisher
2025.1.0 in `hacs.json`), Übergangslösungen und Migrationen aus der 1.x-Zeit entfernen (erst prüfen und Tobias die
Liste vorlegen), große Dateien nach Themen teilen (`display.py` 1.785 Zeilen, `frontend/modules/stile.js` 1.248
Zeilen; Stile je Modul nachladen, damit das Panel schneller startet). Dazu: Warnzeichen eingeklappter Bereiche in
der Seitenleiste der Einstellungen wieder sichtbar machen (fehlen seit PR #134).

### 35. Gastmodus mit eingeschränkter Ansicht und WLAN-QR-Code
Vorschlag vom 2026-12-09, von Tobias am selben Tag ins Backlog gestellt (vorerst nicht bauen). Gäste sehen eine
reduzierte Oberfläche und können sich per QR-Code ins Gäste-WLAN einbuchen. Offene Fragen an Tobias, jeweils mit
Empfehlung (fett):
1. Einschalten: **eigener Schalter `switch.haus_gastmodus`, unabhängig vom Hausmodus** oder fünfter Hausmodus „Gäste“.
2. Geltungsbereich: **als Gastgerät markierte Geräte (Verbundene Geräte) plus ein wählbarer Gast-Benutzer** oder alle
   Geräte ohne Admin-Benutzer.
3. Inhalt: **Übersicht, Licht, Beschattung, Klima, Kalender (anpassbar); Sicherheit, Alarme, Kameras, Energie,
   Wartung, Automationen, Einstellungen ausgeblendet** oder nur eine eigene Gästeseite.
4. QR-Code: **Karte auf der Übersicht (groß per Tipp) und im Bildschirmschoner, solange der Gastmodus an ist**;
   4"-Display erst mit neuer Firmware. Alternative: nur ein Knopf in der Kopfzeile.
5. Ende: **von Hand, optional mit Enddatum** oder nur von Hand.
6. Gastansicht verlassen: **nur mit der vorhandenen PIN** oder ohne PIN.

Hinweis: Die Einschränkung betrifft nur die Oberfläche, nicht die Rechte in Home Assistant. WLAN-Zugangsdaten im
Layout speichern, ändern nur Admins (QR-Format `WIFI:T:WPA;S:<SSID>;P:<Passwort>;;`).

### 36. ~~Display: Luftqualität je Raum~~ (umgesetzt als CO₂-Ampel auf der Raumseite, siehe CHANGELOG)
CO₂-Ampel des Raums (Raumbezug je Display) auf der Seite Klima des Wanddisplays und der Hinweis „Jetzt lüften“ als
kurze Zeile, Werte und Stufe rechnet die Integration (`luft.py`). Braucht neue Firmware. Vorgeschlagen mit der
Luftqualität je Raum (Tobias, 2026-12-09: vorerst Backlog).

### 37. Saugroboter: Live-Position im Grundriss
Idee vom 2026-12-19 (Tobias: „als Idee mit ins Backlog“), Variante 3 der Vorschläge zum Sauger im Grundriss (1 und 2,
platzierbares Symbol und Roborock-Karte als Ebene, sind umgesetzt). Während des Saugens die Position per
`roborock.get_vacuum_current_position` abfragen (liefert X/Y in Kartenkoordinaten), über zwei Bezugspunkte (z. B.
Station und ein zweiter Punkt im Editor) auf den Plan umrechnen und ein eigenes Sauger-Symbol im Visu-Stil wandern
lassen, optional mit eigener Spur. Zugabe: Die Visu wüsste den Raum, in dem der Sauger wirklich ist, und könnte nur dort
die Bewegungsmelder stummschalten (`saugroboter.py`, heute alle Räume des Auftrags). Haken: Die Aktion läuft über die
Roborock-Cloud, laut HA-Doku nur für die Diagnose gedacht; häufige Abfragen können gedrosselt werden (Abstand ≥ 30 s,
nur während `cleaning`).

## Vorgemerkt (früher vorgeschlagen)

- **Nachtmodus fürs Wandpanel:** nachts gedimmter, roter bzw. sehr dunkler Schoner, Helligkeit des Tablets nach
  Uhrzeit oder Hausmodus „Nacht“.
- **Geräte-Warnungen:** Geräte offline/unavailable, verfügbare Updates, leere Batterien gesammelt als Meldung.
- **Kamera-Raster:** alle Kameras als Kacheln auf der Seite Sicherheit, Tipp für Vollbild und Live.
- **Push-Bericht:** täglich oder wöchentlich eine Zusammenfassung (Energie, Kosten, Alarme, Klima) aufs Handy.
- **Intelligentes Wallbox-Laden:** Laden nach PV-Überschuss, günstigstem Strompreis und Abfahrtszeit planen.
- ~~**Musik und Medien:**~~ umgesetzt (Tobias, 2026-12-15): Seite „Musik“ mit Music Assistant und allen Mediaplayern, Gruppen, Lautstärke, Favoriten, Mini-Player, Klingel/Hausmodus, Schoner, Display-Seite.
