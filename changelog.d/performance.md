### Performance
- Gemessen mit `tests/perf/measure.py` (zwei Läufe, 4.1.1 im selben Container zum Vergleich): Aufbau Übersicht 26–36 ms
  (4.1.1: 23–31), Raumseite 13–24 ms (20), Licht 47–58 ms (56), Klima 42–46 ms (28), Energie 28–32 ms (64), Alarme 11 ms (11);
  hass-Setter Übersicht 24–35 µs, Unterseiten 0,3–22 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten.
  Der Container war diesmal insgesamt langsamer als bei 4.1.0. Übersicht, Licht, Energie und Alarme liegen im Rahmen der
  Messschwankung; die Klimaseite baute in beiden Läufen länger auf als 4.1.1 (Ursache nicht untersucht, Kandidat: Heizungskarte ohne Solarthermie).
