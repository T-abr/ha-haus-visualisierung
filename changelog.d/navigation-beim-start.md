### Behoben
- Navigation beim Start: In den ersten Sekunden nach dem Öffnen (vor allem am iPad) gingen Tipps auf die Navigation verloren, weil
  sich die Seite gerade neu aufbaute. Ein Neuaufbau wartet jetzt, solange der Finger aufliegt, und das gilt für alle Knöpfe und auch später.
- Das Blatt „Mehr“ schließt sich nicht mehr von selbst, wenn die Seite währenddessen neu aufgebaut wird.

### Performance
- Start: Einstellungen, Gerätevorgaben, Energie-Dashboard und Hauspaket lösen zusammen nur noch einen Neuaufbau aus statt je einen.

### Tests
- Bedienprüfung „navigation_beim_start“: Tipp während eines Neuaufbaus, Zahl der Aufbauten beim Start.
