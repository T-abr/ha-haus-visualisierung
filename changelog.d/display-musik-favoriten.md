### Behoben
- 4"-Display, Seite „Musik“: Favoriten aus Music Assistant starten jetzt. Das Display ruft ohne HA-Benutzer auf, Music
  Assistant (ab 2.7 eine Bibliothek je Benutzer) fand den Favoriten dann nicht. Die Integration gibt jetzt den
  Benutzer aus „Benutzer in Music Assistant“ mit (`username` bei `music_assistant.play_media`), ebenso die Seite „Musik“.
- Cover am 4"-Display: Ursache lag in der Firmware (Cover wurde beim Öffnen der Seite nie geladen), behoben ab Firmware 0.15.2.

### Tests
- Backend: Favorit aus Music Assistant am Display mit und ohne Benutzer.
