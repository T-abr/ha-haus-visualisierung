### Verbessert
- Heimkommen rechnet die Ankunft jetzt mit der Fahrzeit über die Straße inklusive Verkehr von Waze statt mit der
  Luftlinie. Dafür reicht die HA-Integration „Waze Travel Time“ (kostenlos, ohne API-Schlüssel); abgefragt wird nur
  während einer Heimfahrt, höchstens alle drei Minuten. Schalter „Fahrzeit über Waze“ im Abschnitt Heimkommen;
  ohne Waze bleibt die Schätzung aus der Luftlinie, ein eigener Fahrzeit-Sensor hat weiter Vorrang.
- Entität `sensor.haus_heimkommen_<person>` mit Attribut `quelle` (waze, sensor oder gps).

### Tests
- Backend: Waze-Abfrage, Drosselung auf drei Minuten, kein vorschnelles Melden nach Luftlinie, Rückfall ohne Waze.
