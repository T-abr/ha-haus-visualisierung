### Behoben
- Musik: Favoriten aus Music Assistant fehlten, wenn Music Assistant beim Start noch nicht geladen war (die leere Liste
  blieb 10 Minuten im Zwischenspeicher) oder wenn nur Künstler, Titel oder Podcasts als Favorit markiert waren. Jetzt
  werden auch diese Arten übernommen, und ein fehlgeschlagener Abruf wird nach kurzer Zeit wiederholt.

### Tests
- Backend: Favoriten aller Arten und erneuter Abruf, sobald Music Assistant geladen ist.
