### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 23–30 ms, Raumseite 18 ms, Licht 48 ms, Klima 36 ms,
  Energie 77 ms, Alarme 11 ms; hass-Setter Übersicht 20–32 µs, Unterseiten 0,4–21 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Navigation, Display-Dock und Neustart-Wächter ändern die Messwerte nicht; Klima
  ist schneller als bei 4.4.1, Energie langsamer (Einzelmessung, Container schwankt stark).
