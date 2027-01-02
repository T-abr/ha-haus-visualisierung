### Behoben
- Fenster über der Seite (Rückfrage, PIN, Alarmanlage, Saugroboter, Personen, Szenen, „Gute Nacht“, Verkehrskarte, Klingel) bleiben offen, wenn sich
  die Seite im Hintergrund neu aufbaut. Bisher verschwanden sie, eine Rückfrage ließ sich unsichtbar noch mit der Eingabetaste auslösen
- Escape schließt jetzt auch Alarmanlage und Saugroboter, bei mehreren Fenstern immer nur das oberste; beim Wechsel der Seite schließen sie

### Performance
- Einstellungen und Einrichtungsassistent werden erst beim Öffnen geladen, das Panel startet mit 18 % weniger Code
- Essensplan: Zutaten kommen gleichzeitig statt nacheinander auf die Einkaufsliste

### Tests
- Bedienprüfungen laufen in der CI in vier parallelen Teilen (`interact.py --teil n/4`), daneben Backend und zusammengefasstes Frontend
- Neue Prüfungen für Fenster (`fenster`) und das Nachladen der Einstellungen
