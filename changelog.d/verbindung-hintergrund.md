### Behoben
- Nach längerer Zeit im Hintergrund (iPad, Handy, Tab) blieb der rote Balken „Verbindung getrennt“ manchmal stehen, bis
  man die Seite von Hand neu lud. Jetzt stößt die Visualisierung das Neuverbinden selbst an. Hängt es trotzdem, obwohl Home
  Assistant antwortet, lädt sie die Seite einmal neu (nicht bei ungespeicherten Einstellungen oder während es klingelt).
- Wandpanels ohne Verbindung lösten in Home Assistant die Meldung „Anmeldung fehlgeschlagen“ aus, weil sie eine
  Adresse mit Anmeldung abfragten.

### Tests
- Bedienprüfungen für getrennte Verbindung nach dem Hintergrund (Gruppe `karten`).
