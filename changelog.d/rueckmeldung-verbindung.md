### Neu
- Rückmeldung beim Schalten: Eine angetippte Kachel (auch Raum-, Listen- und Grundriss-Knöpfe) zeigt sofort
  „schaltet …“, bis sich der Zustand ändert. Reagiert das Gerät nach 5 Sekunden nicht oder meldet der Dienst einen
  Fehler, erscheint ein roter Hinweis mit dem Gerätenamen.
- Verbindungsabbruch: Ist die Verbindung zu Home Assistant getrennt, zeigen Panel und Dashboard-Karten das Banner
  „Verbindung getrennt, Stand hh:mm“, alle Werte sind abgegraut und Tippen schickt keine Befehle (sie würden sonst nach
  der Wiederverbindung nachgeholt). Gedacht vor allem fürs Wandpanel.

### Tests
- Bedienprüfung „rueckmeldung_und_verbindung“: „schaltet …“, Hinweis nach 5 s und bei Fehler, Banner, abgegraute
  Werte, kein Schalten ohne Verbindung; Mock-Backend mit `svcMode` und `setConnected`.
