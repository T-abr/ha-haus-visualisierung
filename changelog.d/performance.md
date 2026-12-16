### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 28–37 ms, Raumseite 17 ms, Licht 71 ms, Klima 47 ms,
  Energie 25 ms, Alarme 9 ms; hass-Setter Übersicht 21–41 µs, Unterseiten 0,4–20 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Energie trotz bis zu 3 PV-Anlagen und Akkus schneller als bei 4.5.0, Übersicht,
  Licht und Klima langsamer (Einzelmessung, der Container schwankt stark).
