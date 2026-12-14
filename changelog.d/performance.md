### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 28–41 ms, Raumseite 19 ms, Licht 51 ms, Klima 53 ms,
  Energie 46 ms, Alarme 11 ms; hass-Setter Übersicht 25–33 µs, Unterseiten 1,4–29 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Die neuen Entitäten betreffen nur das Backend; die Unterschiede zu 4.2.0 liegen im
  Rahmen der Messschwankung des Containers, die Klimaseite bleibt langsamer als bei 4.1.1 (Ursache weiter offen).
