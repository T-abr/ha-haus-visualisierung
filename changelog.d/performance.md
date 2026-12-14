### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 28–33 ms, Raumseite 21 ms, Licht 57 ms, Klima 31 ms,
  Energie 38 ms, Alarme 15 ms; hass-Setter Übersicht 26–47 µs, Unterseiten 0,4–22 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Die neue Kopfzeile am Handy ändert die Messwerte nicht; die Unterschiede zu 4.3.0
  liegen im Rahmen der Messschwankung des Containers, die Klimaseite ist wieder schneller.
