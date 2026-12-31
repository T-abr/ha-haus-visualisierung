### Behoben
- Sanft aufwachen: Waren zwei gewählte Kalender (oder ein Kalender und der Arbeitstag-Sensor) nicht erreichbar, z. B. weil sie gelöscht
  wurden, fragte Home Assistant sie pausenlos ab und schrieb das Protokoll voll. Jetzt wird einmal je Minute neu versucht und nur
  einmal gewarnt.
- Tagesrückblick: Hängt die Weihnachtsbeleuchtung an einem Schalter, zeigt das Haus sie so, wie sie damals war. Bisher galt auch
  im Rückblick der Schalter von jetzt.

### Tests
- Nicht erreichbare Kalender beim Wecken, Schalter der Weihnachtsbeleuchtung im Tagesrückblick, Licht auf den Rollos beim Neuaufbau.
