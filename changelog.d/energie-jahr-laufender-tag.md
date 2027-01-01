### Behoben

- Energie, Ansicht „Jahr“: Der laufende Tag zählte bei Erzeugung, Verbrauch und Speicher so, als wäre er schon vorbei
  (bisheriges Mittel × 24 Stunden). Erzeugt und Verbraucht waren dadurch tagsüber zu hoch, am deutlichsten am Monatsersten
  und im Januar-Balken am 1. Januar. Jetzt zählen nur die bisher vollen Stunden; Tage mit Zeitumstellung haben 23 oder 25.

### Tests

- Tagesmittel im Testaufbau wie in Home Assistant: Tage in Ortszeit, der laufende Tag ist schon dabei. Deshalb fehlte am
  Monatsersten der Balken des neuen Monats, und zwei Prüfungen schlugen fehl. Dazu Prüfungen mit gestelltem Datum
  (1. Januar kurz nach Mitternacht und morgens, 15. Januar).
- Rückblick: Prüfungen laufen mit gestelltem Datum; am 1. Januar schlugen sie fehl, weil es noch keine Rekorde des neuen
  Jahres gibt. Die Anzeige war dort richtig, der 1. Januar wird jetzt eigens geprüft.
