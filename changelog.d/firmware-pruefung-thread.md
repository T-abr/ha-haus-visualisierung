### Behoben
- Die automatische Suche nach neuer Display-Firmware (90 Sekunden nach dem Start, danach alle 6 Stunden) startete in einem
  Nebenthread statt in der Ereignisschleife von Home Assistant. Dadurch konnte in seltenen Fällen eine gerade laufende
  Aufgabe für immer hängen bleiben.

### Tests
- Die Backend-Tests bleiben nicht mehr gelegentlich bis zum Abbruch nach 20 Minuten hängen (gleiche Ursache). Neue Prüfung,
  dass die automatische Firmware-Suche in der Ereignisschleife startet.
