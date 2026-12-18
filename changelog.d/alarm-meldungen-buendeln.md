### Verbessert
- Weniger Benachrichtigungen bei verknüpfter Alarmanlage: Solange sie scharf wird, in der Eingangsverzögerung ist oder
  ausgelöst hat, landen offene Fenster/Türen und „Bewegung erkannt“ nur still im Alarmbuch (kein Push, keine Aktion,
  keine Eskalation). Bei einer Auslösung kommt eine einzige Meldung „… ausgelöst“, die die auslösenden Sensoren nennt,
  und nur sie eskaliert. Damit entfallen auch die Fehlalarme „Bewegung erkannt“ beim Heimkommen vor dem Unscharfschalten.

### Tests
- Backend: Bündeln der Meldungen bei zuständiger Alarmanlage (still in der Verzögerung, ein Push mit Sensoren, eine Eskalation).
