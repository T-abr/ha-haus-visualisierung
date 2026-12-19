### Neu
- Saugroboter (z. B. Roborock S7 mit Station): Karte mit Akku, Station, letzter Reinigung und Start/Pause/Station,
  „Räume saugen“ über `vacuum.clean_area`, Einstellungen in Technik → Saugroboter.
- Bewegungsmelder still beim Saugen: Melder der gereinigten Räume und der über eine Tür im Grundriss angrenzenden Räume
  melden bei Abwesenheit nur ins Alarmbuch (mit Nachlaufzeit, Nachbarn von Hand ergänzbar).
- Alarmanlage beim Saugen: Alarmo wahlweise von „Abwesend“/„Urlaub“ auf „Benutzerdefiniert“ (nur Türen/Fenster) und danach zurück.
- Warnungen bei Störung, Problem der Station und „steht herum“, Meldung „Saugen fertig“, Verbrauchsteile in der Wartung
  (Zurücksetzen über die Tasten der Integration), Saugen bei Abwesenheit im Zeitfenster.
- Saugroboter im Grundriss, an der Raumseite, im Bildschirmschoner, in der Zeitleiste und als Hinweis am 4"-Display
  (Tippen = zur Station, keine neue Firmware nötig).

### Tests
- Backend `test_saugroboter.py` (Nachbarn über Türen, Melder still, Alarmo, Meldungen, Wartung, Saugen bei Abwesenheit),
  Bedienprüfung `saugroboter`.
