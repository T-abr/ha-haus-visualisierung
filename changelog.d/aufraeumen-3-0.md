### Geändert
- **Home Assistant ab 2026.12.0** (`hacs.json`, README). Ältere Versionen bekommen das Update in HACS nicht mehr angeboten.
- **Altlasten aus der 1.x-Zeit entfernt** (nicht abwärtskompatibel):
  - Link-Modus „haus“ aus 0.10.0 und der alte Schalter `embed: false` werden nicht mehr umgerechnet; Links ohne gültigen Modus gelten als „Original mit Haus-Farben“.
  - Die frühere feste Regel „Wetter“ unter Warnungen wird nicht mehr auf den Schalter der Wetterwarnungen umgestellt.
  - `haus_visualisierung/save` nimmt nur noch `changes` (geänderte Einstellungen), nicht mehr den ganzen Stand als `layout`.
  - Kein Hinweis mehr auf Firmware vor 0.3.0 (Update nur per USB) im Update-Eintrag der Wanddisplays.
  - Wettervorhersage nur noch über das Abo `weather/subscribe_forecast`, nicht mehr aus dem Attribut `forecast`.
- `display.py` nach Themen geteilt: Schnittstelle und Hilfen bleiben in `display.py`, `DisplayHub` steht in `display_hub.py` mit den Teilen `display_daten.py`, `display_inhalte.py`, `display_meldungen.py` und `display_tippen.py`.

### Verbessert
- **Stile je Modul nachgeladen:** `stile.js` enthält nur noch die gemeinsamen Stile (≈ 74 statt ≈ 117 kB). Die Stile einzelner Seiten und Karten (Alarmmanager, Haustechnik, Energie, Klima, Einstellungen, Bildschirmschoner, Klingel, Wartung, Automationen u. a.) stehen im jeweiligen Modul und kommen erst in die Seite, wenn das Modul etwas anzeigt. Der erste Aufbau des Panels muss damit deutlich weniger CSS verarbeiten.

### Behoben
- **Einstellungen:** Eingeklappte Bereiche der Seitenleiste zeigen wieder die Warnzeichen des Einrichtungs-Checks ihrer Abschnitte (fehlten seit 2.10.0).

### Tests
- Bedienprüfung „Warnzeichen am eingeklappten Bereich“; Backend-Tests speichern über `changes` (Hilfe `aenderungen` in `tests/backend/hilfen.py`), Prüfungen der entfernten Umrechnungen angepasst.
