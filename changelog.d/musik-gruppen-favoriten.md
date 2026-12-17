### Neu
- Musik: Gruppen-Player von Music Assistant erscheinen als ein Block mit dem Namen der Gruppe, ihren Lautsprechern,
  der Lautstärke der Gruppe und „Ausschalten“; Favoriten spielen auf der ganzen Gruppe.
- Musik: Einstellung „Benutzer in Music Assistant“ – ab Music Assistant 2.7 hat jeder Benutzer eigene Favoriten.

### Behoben
- Musik: Lautsprecher einer Gruppe aus Music Assistant wurden nur einzeln angezeigt (gleiche Warteschlange gilt jetzt als Gruppe);
  ein ausgeschalteter Gruppen-Player fasste seine Lautsprecher fälschlich zu einem Block zusammen.
- Musik: Favoriten aus Music Assistant fehlten, weil Home Assistant dort als eigener Benutzer ohne Favoriten angemeldet ist;
  ohne Favoriten erklärt die Seite jetzt, wo der Benutzer einzutragen ist.

### Tests
- Bedienprüfungen für Gruppen-Player, gemeinsame Warteschlange und den Hinweis bei leeren Favoriten; Backend-Test für
  `username` und Gruppen-Player.
