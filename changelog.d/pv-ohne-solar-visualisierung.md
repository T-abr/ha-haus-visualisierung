### Neu
- Energie ohne Solar-Visualisierung: Netz und Speicher aus zwei getrennten Sensoren (Bezug/Einspeisung, Laden/Entladen) werden zu `sensor.haus_netzleistung` bzw. `sensor.haus_speicherleistung` mit Vorzeichen zusammengerechnet; ohne Verbrauchssensor rechnet die Integration den Hausverbrauch als `sensor.haus_hausverbrauch` (PV + Netz − Speicher). Einstellungen → Energie → Erweitert; Kopfzeile, Energie-Seite, Wanddisplays und Energiewacht nehmen die Sensoren automatisch, wenn nichts anderes eingestellt ist.
- Grundriss-Dach ohne Solar-Visualisierung: bis zu vier eigene PV-Strings mit Leistungssensor, kWp und Dachfläche (Einstellungen → Haus → Grundriss).

### Geändert
- „Speicher umkehren“ steht automatisch an, wenn die Speicher-Leistung aus dem Energie-Dashboard kommt (dort ist Entladen positiv); selbst gesetzt gilt weiter die eigene Wahl. Bestehende Einstellungen bleiben, wie sie sind.
- Mit der Solar-Visualisierung und mit Sensoren mit Vorzeichen bleibt alles wie bisher; die neuen Sensoren gibt es nur, wenn sie eingestellt sind.

### Tests
- Backend: Rechen-Sensoren (Umrechnung kW, Vorzeichen, nicht verfügbar, Abwählen, Label und Energie-Dashboard als Quelle), eigene PV-Strings im Grundriss.
- Backend: `test_post_ist_da` öffnet den Websocket-Client erst nach der Einrichtung (Token aus der eingefrorenen Zeit) (schlug in der CI je nach Reihenfolge mit „frozen router“ fehl, auch auf main).
- Bedienprüfungen: Speicher aus dem Energie-Dashboard automatisch umgekehrt und vom Nutzer änderbar; Rechen-Sensoren auf der Energie-Seite und in den Einstellungen, eigene PV-Strings auf dem Dach.
