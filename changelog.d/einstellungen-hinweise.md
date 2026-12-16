### Verbessert
- Einstellungen: Jede Zeile mit einer Einstellung hat jetzt ein ⓘ mit einer aussagekräftigen Erklärung (was sie bewirkt,
  wo man es sieht, Richtwerte); auch die Abschnitte „Aussehen“, „Navigation …“ und „Startseite und Inhalte“ haben eine
  Einführung. Die Texte stehen gesammelt in `modules/einstellungen-hilfe.js`.

### Geändert
- Einstellungen neu sortiert: neuer Bereich „Alltag“ (Müllabfuhr und Termine, Einkauf und Pinnwand, Musik und Medien,
  Heimkommen); Klingel steht unter „Sicherheit“ bei den Kameras, „Kamera-Standbilder“ im Abschnitt „Kameras“.
- Geräte & Displays: „Wandpanel“ und „Bildschirmschoner“ sind getrennte Abschnitte, „Navigation am Wandpanel“ steht dort.
- Darstellung: „Startseite“ fasst die erste Seite der Visualisierung und „Beim Öffnen von Home Assistant“ zusammen,
  der Rest heißt „Inhalte“; die Zeile „Darstellung“ unter „Aussehen“ heißt jetzt „Kachelgröße“.
- Haus: „Dach und 3D-Ansicht“ ist ein eigener Abschnitt neben „Grundriss“.
- Einheitliche Reihenfolge in den Abschnitten: Hauptschalter zuerst (z. B. „Seite Energie zeigen“), Melderegel zuletzt,
  Grenzwerte direkt unter ihrer Regel (Warnungen, Grundlast und PV-Ertrag, Dauerfluss); bei Push stehen die Stufen für
  alle vor den Personen.
- Einstellungen: Das ⓘ ist nicht mehr klickbar. Die Erklärung erscheint als Sprechblase, solange die Maus darüber
  steht (am Handy beim Antippen, per Tastatur beim Fokus), und liegt immer ganz im Bild.

### Behoben
- Einstellungen am Handy: Die Speichern-Leiste konnte die letzten Bereiche der Liste verdecken.

### Tests
- Bedienprüfung „Einstellungen“: ⓘ per Maus, Text aus Unterzeile und Erklärtext, Sprechblase im Bild, ⓘ an Zeilen ohne
  Unterzeile und Einführung für „Aussehen“; Prüfungen auf die neue Sortierung umgestellt (Bereiche und Abschnitte).
