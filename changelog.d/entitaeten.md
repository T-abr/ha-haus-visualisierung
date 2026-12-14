### Neu
- Entitäten für Automationen: `binary_sensor.haus_post` (Post ist da), `binary_sensor.haus_anwesenheitssimulation`,
  `binary_sensor.haus_wartung_faellig`, `binary_sensor.haus_pv_stoerung`, `sensor.haus_heimkommen_<person>` (Minuten bis
  zur Ankunft), `sensor.haus_luft_<raum>` (gut/mittel/schlecht), `sensor.haus_grundlast` (W, letzte Nacht),
  `sensor.haus_pv_ertrag` (% der Prognose) sowie die Knöpfe `button.haus_post_geleert` und `button.haus_alarme_quittieren`.

### Geändert
- Alle Entitäten der Integration (außer Szenen und Firmware-Updates) hängen am Gerät „Haus Visualisierung“; die Sensoren der
  Wanddisplays stehen dort unter „Diagnose“. Entitäts-IDs bleiben gleich.
- Grundlast und PV-Ertrag werden auch geladen, wenn die Regeln „Grundlast“ bzw. „PV-Ertrag“ aus sind (für die Sensoren).

### Tests
- `tests/backend/test_entitaeten.py`: Gerät, Post ist da und Knöpfe, Luftqualität, Grundlast, PV-Ertrag, Heimkommen.
