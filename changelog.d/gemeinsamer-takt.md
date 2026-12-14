### Verbessert
- Backend: ein gemeinsamer 30-Sekunden-Takt (`takt.py`) statt sechs eigener Zeitgeber (Alarmmanager, Wanddisplays,
  Heimkommen, Akku-Schonladen, Firmware-Entitäten, Frontend-Tausch). Weniger Weckvorgänge in Home Assistant; ein
  Fehler in einem Teil hält die anderen nicht mehr auf.

### Tests
- `test_takt.py`: jeder n-te Schlag, Coroutinen, Abmelden, Fehler isoliert.
