### Neu
- NSPanel EU als Alarm-Panel (Firmware `haus-nspanel` aus ha-haus-display): Seiten Unscharf, Scharf, offene Sensoren,
  Ausgangs-Countdown, PIN und Alarm folgen der Alarmanlage; Summer piept im Countdown, in der Eingangsverzögerung und
  beim Alarm; Garagentor auf/zu (gesperrt solange scharf), „Sirene aus“, Tasten schalten wählbare Entitäten (z. B. die
  Relais), Temperatur des Panels auf der Startseite. Einstellungen je Display (Typ „NSPanel“: Tor, Torkontakt, Sirene,
  Tasten, Töne).

### Tests
- `test_nspanel.py`: Einstellungen, Seitenwechsel nach Anlagenzustand, Tor/Tasten/Relais, offene Sensoren, PIN, Töne,
  kein Firmware-Update fürs NSPanel.
