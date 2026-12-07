### Neu
- Display-Firmware aus GitHub: Home Assistant lädt die Firmware der Wanddisplays selbst aus den Releases von
  ha-haus-display, kurz nach dem Start und dann alle 6 Stunden (nur mit Display) sowie per Knopf „Nach Firmware
  suchen“ in Einstellungen → Displays. Geprüft werden Version, Protokoll und Prüfsummen; ohne Internet bleibt die
  zuletzt geladene Firmware. Flashen im Browser und Update-Entität nutzen die geladene Datei.
- Wanddisplay, Seite „Wetter“ (Firmware ab 0.11.0): Temperatur, Regen und PV-Prognose der nächsten 12 Stunden als
  kleine Kurven; Tipp aufs Wetter der Startseite öffnet sie. Einschalten unter Einstellungen → Displays → Seiten.
- Wanddisplay, Seite „Haus“ (Firmware ab 0.11.0): „Was war los?“ mit den letzten Ereignissen (Klingel, Türen und
  Schlösser, Kamera-Erkennungen, Alarme) unter den Meldungen.

### Geändert
- Die Integration liefert keine Display-Firmware mehr mit (Ordner `firmware/` entfällt, das ZIP wird kleiner). Die erste
  Einrichtung eines Displays braucht einmal Internet. Firmware-Adresse jetzt `/haus_visualisierung_firmware/<version>/`.

### Tests
- Firmware aus GitHub (neueste passende Version, anderes Protokoll, falsche Prüfsumme, ohne Internet, Zwischenspeicher),
  Seite „Wetter“ und „Was war los?“ im Backend; Zeile „Firmware“ mit „Nach Firmware suchen“ in den Bedienprüfungen.
