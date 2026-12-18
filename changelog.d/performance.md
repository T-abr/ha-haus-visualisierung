### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 18–19 ms, Raumseite 12 ms, Licht 31 ms, Klima 22 ms,
  Energie 42 ms, Alarme 7 ms; hass-Setter Übersicht 21–26 µs, Unterseiten 0,3–16 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Übersicht, Licht und Klima schneller als bei 5.1.1, Energie etwas langsamer
  (Einzelmessung, der Container schwankt stark).
