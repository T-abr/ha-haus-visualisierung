### Neu
- Musik und Medien (Backlog 16): alle Mediaplayer von Home Assistant, vorrangig Music Assistant. Lautsprecher und
  Fernseher werden getrennt erkannt (Gerätetyp/Integration, Label `haus_musik`, je Player einstellbar), von Music
  Assistant gespiegelte Player erscheinen nur einmal.
- Seite „Musik“: Player mit Cover, Titel, Fortschritt, Zurück/Play/Weiter, Lautstärke, Stumm, Quelle und Ein/Aus,
  Gruppen bilden und lösen, Favoriten aus Music Assistant (Sender, Playlists, Alben) oder eigene, Fernseher getrennt.
- Mini-Player in der Kopfzeile und Karte „Musik“ auf der Übersicht; Raumkachel und -zeile eines Mediaplayers mit Cover,
  Zurück/Weiter und Lautstärkeregler; Titel und Cover im Bildschirmschoner des Wandpanels.
- Beim Klingeln wird Musik leiser (Lautstärke und Dauer einstellbar) oder pausiert; in gewählten Hausmodi pausieren
  alle Player. Einstellungen → Darstellung → Musik und Medien.
- Wanddisplay (Firmware ab 0.13.0): Seite „Musik“ mit Cover, Steuerung, Lautstärke, Player wechseln und vier
  Favoriten, Kachel „Musik“; Mediaplayer als Kachel zeigen Titel, Tipp = Play/Pause, langer Tipp = Lautstärke.
  Neuer Bereich `musik`, Ziele `musik:*`, Cover über `/api/haus_visualisierung/cover/<entity_id>`.

### Tests
- `tests/backend/test_musik.py` (Prüfung der Einstellungen, Erkennung mit Zwillingen, Klingel/Hausmodus, Befehl mit
  Favoriten aus Music Assistant, Display-Bereich und Ziele), Bedienprüfung „musik“ in `tests/interact.py`.
