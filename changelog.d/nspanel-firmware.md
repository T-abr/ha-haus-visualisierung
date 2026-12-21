### Neu
- NSPanel-Firmware aus GitHub: eigene Releases `nspanel-vX.Y.Z` von ha-haus-display, getrennt von der Firmware des
  4"-Displays. Home Assistant lädt und prüft sie wie beim 4"-Display (sobald es ein NSPanel gibt, und per „Nach Firmware
  suchen“). Erstes Flashen aus dem Panel (Einstellungen → Displays, USB-Seriell-Adapter), danach Updates über das Netz:
  Update-Entität „Firmware Haus NSPanel“ und Knopf „Update auf …“ im Reiter.

### Tests
- `test_firmware.py`: NSPanel- und Display-Releases im selben Repository getrennt; `test_nspanel.py`: Update des NSPanels
  nur mit seiner eigenen Firmware; Bedienprüfung „displays“: Flashen und Update des NSPanels.
