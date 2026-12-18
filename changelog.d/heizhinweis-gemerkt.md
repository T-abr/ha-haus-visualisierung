### Behoben
- Heizungs-Analyse: Hinweise, die quittiert oder „Bis behoben“ stumm geschaltet sind, kommen nach einem Wechsel des
  Hausmodus (z. B. zurück auf „Zuhause“) nicht mehr als neue Push-Meldung. Ruht die Regel nur wegen des Hausmodus,
  merkt sich der Alarmmanager den Zustand (auch über Neustarts) und vergisst ihn erst, wenn die Empfehlung wirklich
  wegfällt. Kein „behoben“ im Protokoll und keine Entwarnung mehr beim Wechsel.

### Tests
- Backend: „Bis behoben“ an einem Heizungs-Hinweis übersteht Abwesend → Zuhause ohne neuen Push.
