### Verbessert
- Energie und Klima am Handy: Reiter statt einer langen Seite. Energie: Jetzt (Energiefluss, Leistung, Wallbox), Kosten
  (Strompreis, Grundlast, Wasser & Gas), Rückblick. Klima: Räume, Verlauf, Luft & Heizung. Der gewählte Reiter bleibt gemerkt,
  bis die Seite neu geladen wird; am Computer und Tablet bleibt alles auf einer Seite.
- Einstellungen: Die Speichern-Leiste erscheint erst, wenn es etwas zu speichern gibt, und nennt den Bereich sofort.
- Leiste am Computer: bei niedrigem Fenster enger, „Einstellungen“ bleibt unten immer erreichbar.
- Übersicht am Handy, Darstellung „Komfort“: Warnungen stehen oben, die übrigen Status-Chips in einer Zeile zum Wischen.

### Behoben
- Darstellung „Komfort“: Die Chips für Rollos und Innentemperatur waren größer als die übrigen.

### Performance
- Seitenaufbau: Das Layout wurde seit 4.1.0 bei jedem Aufbau zweimal berechnet. Gegen 5.4.3 im selben Lauf gemessen
  (`tests/perf/measure.py`): Licht 17 statt 28 ms, Übersicht 12–14 statt 16–17 ms, die übrigen Seiten gleich oder etwas schneller.
- Das Installations-ZIP enthält das Frontend zusammengefasst und verkleinert (11 statt über 70 Dateien). Laden auf einem simulierten
  langsamen Tablet: nach einem Update etwa 270 statt 710 ms, sonst 100 statt 170 ms.

### Tests
- `tests/perf/measure.py` vergleicht mit der letzten Version und nennt Seiten, die langsamer geworden sind.
- Bedienprüfungen „handy_reiter“ und „leiste_niedriges_fenster“; die CI prüft einige Gruppen zusätzlich mit dem zusammengefassten Frontend.
