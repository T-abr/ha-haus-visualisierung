### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 41–45 ms, Raumseite 22 ms, Licht 76 ms, Klima 36 ms,
  Energie 31 ms, Alarme 8 ms; hass-Setter Übersicht 25–35 µs, Unterseiten 0,4–25 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Klima schneller als bei 5.0.0, Übersicht etwas langsamer (Einzelmessung, der
  Container schwankt stark).
