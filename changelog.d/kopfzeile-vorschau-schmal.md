### Behoben
- Übersicht am Computer: Wetter und Personen bleiben oben rechts, auch wenn die Chips mit Text in der Kopfzeile
  mehrzeilig umbrechen (seit der Alarm-Glocke rutschten sie bei breiteren Schriften in die Mitte).
- Handy (320 px): Die zweite Zeile der Wettervorschau („4° · 2 mm“) bricht bei Platzmangel um, statt sich mit dem
  Nachbartag zu überlappen.

### Tests
- „K-Kopf: Chips mit Text“ und „FH-320: keine überlappenden Symbole“ sind in der CI wieder grün (dort fehlt Roboto,
  der Browser nimmt die breitere DejaVu Sans).
