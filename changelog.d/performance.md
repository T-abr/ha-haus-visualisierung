### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 12–14 ms, Raumseite 11 ms, Licht 19 ms, Klima 21 ms, Energie 12 ms, Alarme 6 ms; hass-Setter Übersicht 22–24 µs, Unterseiten 0,3–18 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten. Gegenüber 2.10 im Rahmen der Messschwankung gleich oder schneller; die Modul-Stile werden erst mit ihrer Seite geladen.
