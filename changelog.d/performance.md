### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 23–39 ms, Raumseite 14 ms, Licht 46 ms, Klima 71 ms,
  Energie 25 ms, Alarme 18 ms; hass-Setter Übersicht 22–37 µs, Unterseiten 0,7–32 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Der Musik-Eintrag im Schoner ändert die Messwerte nicht; Licht und Energie sind
  schneller als bei 4.3.1, die Klimaseite langsamer (Einzelmessung, Container schwankt stark).
