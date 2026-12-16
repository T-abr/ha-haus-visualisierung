### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 22–27 ms, Raumseite 14 ms, Licht 36 ms, Klima 28 ms,
  Energie 47 ms, Alarme 13 ms; hass-Setter Übersicht 18–38 µs, Unterseiten 0,5–17 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Die Erklärtexte und neu sortierten Einstellungen ändern die Seiten nicht messbar
  (Übersicht, Licht und Klima schneller als bei 4.4.5, Energie langsamer; Einzelmessung, Container schwankt stark).
