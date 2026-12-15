### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 34–41 ms, Raumseite 20 ms, Licht 49 ms, Klima 36 ms,
  Energie 27 ms, Alarme 12 ms; hass-Setter Übersicht 21–32 µs, Unterseiten 0,4–20 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Die − / + Knöpfe der Lautstärke ändern die Messwerte nicht messbar (Übersicht
  etwas langsamer als bei 4.4.4, Energie schneller; Einzelmessung, Container schwankt stark).
