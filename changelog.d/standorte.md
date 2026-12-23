### Neu
- **Standorte der Personen überwachen:** Schweigt ein Handy, fordert die Visu über die Companion-App still einen neuen Standort an. Bleibt es dabei, kommt die Rückfrage „Bist du zuhause?“ mit den Knöpfen „Zuhause“ und „Unterwegs“ und ein Hinweis im Alarmmanager. Am Personenbild steht „?“, solange der Standort veraltet ist. Einstellungen → Sicherheit → „Standorte der Personen“, dort auch „Jetzt abfragen“.
- **Hausmodus prüft veraltete Standorte:** Vor „Abwesend“ werden veraltete Handys abgefragt (höchstens 5 Minuten Wartezeit), ebenso, wenn nur noch ein veraltetes „zuhause“ das Umschalten verhindert.

### Behoben
- Der Hausmodus wertete einen unbekannten Ort („unbekannt“, „nicht verfügbar“) als weg und konnte so auf „Abwesend“ schalten, wenn die Ortung ausfiel.

### Tests
- `tests/backend/test_standort.py` und Bedienprüfung `standorte`.
