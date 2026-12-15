### Behoben
- Ladekreis nach einem Neustart von Home Assistant (Safari, offene Seite): Der Wächter prüft jetzt, ob die
  Visualisierung wirklich zu sehen ist, wartet bei Tabs im Hintergrund, bis sie wieder sichtbar sind, und gibt erst nach
  10 Minuten sichtbarer Wartezeit auf. Meldungen in der Browser-Konsole zeigen, was er tut.

### Tests
- Bedienprüfung „karten“: Panel hängt im Dokument, ist aber nicht zu sehen → Seite wird neu geladen.
