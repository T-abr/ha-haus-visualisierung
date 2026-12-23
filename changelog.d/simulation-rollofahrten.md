### Behoben
- **Anwesenheits-Simulation:** Rollos, die ihre Position schon während der Fahrt melden, standen mit jedem Zwischenwert
  im Plan und wären in Etappen gefahren. Jetzt zählt je Fahrt nur die Endposition; schon gespeicherte Vorlagetage werden
  bereinigt. Lichter, die beim Einschalten hochdimmen, stehen ebenfalls nur noch einmal im Plan.

### Tests
- Backend: Fahrten mit Zwischenpositionen, hochdimmendes Licht, Bereinigung gespeicherter Vorlagetage.
