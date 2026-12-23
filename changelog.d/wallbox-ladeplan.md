### Neu
- **Ladeplan in der Wallbox-Karte (evcc):** Abfahrt und Ziel wählen, evcc lädt bis dahin selbst mit Überschuss und in den günstigsten Stunden. Die Karte zeigt die voraussichtliche Ladezeit, auch im Verlauf des Strompreises. Kennt evcc das Auto und seinen Ladestand, gilt das Ziel in %, sonst in kWh. Voraussetzung ist die Integration „evcc☀🚘“.
- **Wochenplan für die Wallbox:** Abfahrt und Ziel je Wochentag unter Einstellungen → Energie → Wallbox. Einzelne Fahrten gehen vor, die nächste lässt sich auslassen, im Hausmodus „Urlaub“ ruht der Plan.
- **Meldungen der Wallbox:** Auto abends trotz geplanter Abfahrt nicht angesteckt, Ladeziel nicht mehr zu schaffen, Laden fertig.
- **Neue Lademodi von evcc:** „Smart“ und „Immer laden“ (Aus, An, Einmalig) in der Wallbox-Karte.

### Behoben
- Die Wallbox-Karte erkennt die Integration „evcc☀🚘“ jetzt sicher am Ladepunkt statt nur am Namen der Entitäten.

### Tests
- `tests/backend/test_wallbox.py` und Bedienprüfung `ladeplan`.
