### Performance
- Gemessen mit `tests/perf/measure.py` gegen 6.1.0 (großes Haus, Design „Dunkel“): Alle Seiten bauen im Rahmen der Messschwankung so
  schnell auf wie bisher, z. B. Übersicht 16–18 ms, Licht 27 ms, Klima 27 ms, Energie 16 ms. Weiterhin keine Neuaufbauten im Betrieb.
- 3D-Haus: Bei leuchtender Weihnachtsbeleuchtung bauten Beschattung und Sicherheit 3 bis 7 ms langsamer auf, weil das Licht auf den
  Rollos jedes Mal neu gemalt wurde. Es wird jetzt weiterverwendet, beide Seiten sind wieder so schnell wie in 6.1.0.
