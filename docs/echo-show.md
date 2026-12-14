# Echo Show als Wandpanel

[← zurück zur Übersicht](../README.md)

Beschrieben ist der Weg für den **Echo Show 15 (1. Generation, 2021)**. Eigene Apps lassen sich dort nicht installieren,
die Visualisierung läuft daher im eingebauten Browser **Silk**. Ohne Hilfe kehrt der Echo nach einer Weile zur
Alexa-Startseite zurück; der Echo-Modus hält Silk offen:

- **Wachhalten:** eine stumme Audio-Schleife läuft im Hintergrund, solange Silk „Musik spielt“, bleibt die Seite vorn.
  Browser erlauben Ton erst nach einer Berührung: nach jedem Laden startet der erste Tipp die Schleife (ohne Hinweis).
- **Neuladen:** wenn die Seite hing (eingefroren oder im Hintergrund) und einmal nachts zwischen 3:30 und 3:40 Uhr,
  höchstens alle 5 Minuten. Nach einem Neustart oder Update von Home Assistant verbindet sich der Echo wie jedes
  Wandpanel von selbst wieder (siehe Wandpanel-Modus).
- **Einbrennen:** dafür sorgt der Bildschirmschoner, am besten mit Fotos (siehe oben).
- **Diagnose-Protokoll:** Beendet sich Silk ab und zu, zeigt Einstellungen → Geräte → „Verbundene
  Geräte“ → Echo → Bearbeiten, was passiert ist: jeder Start („Silk neu geöffnet“ = der Browser war zu, oder „Neu
  geladen“ samt Grund) mit dem letzten Zustand davor (Ansicht bzw. Bildschirmschoner, Audio-Schleife, Speicher,
  Laufzeit, gezeigte Fotos), verdeckte Zeiten (z. B. durch eine Alexa-Meldung), Zeiten, in denen Silk die Seite
  eingefroren hatte oder das Netz weg war, Takt-Lücken ab 15 s, angehaltene Audio-Schleife sowie Verbinden und Trennen.
- **Silk-Wächter (Notlösung):** Mit dem Alexa Media Player (HACS) beim Echo unter „Verbundene Geräte“ → Bearbeiten das
  Alexa-Gerät (`media_player.…`) eintragen. Ist der Echo 3 Minuten nicht verbunden, schickt Home Assistant „öffne
  Silk“, danach höchstens alle 15 Minuten, bis er sich wieder meldet; jeder Versuch steht im Diagnose-Protokoll.

Einrichten:

1. In Home Assistant einen eigenen Benutzer für den Echo anlegen (kein Administrator), damit die Anmeldung im Echo
   nicht an deinem Konto hängt.
2. Am Echo „Alexa, öffne Silk“ sagen und die Adresse öffnen, z. B. `http://homeassistant.local:8123/haus-visualisierung?echo=1`
   (bzw. die eigene Adresse von außen). Anmelden mit „Angemeldet bleiben“. Im Browser Silk sind Wandpanel- und
   Echo-Modus von selbst an; ändern lässt sich das vom Admin-Gerät aus unter Einstellungen → Geräte →
   „Verbundene Geräte“ (Rolle „Echo Show“ bzw. „Normal“), `?echo=1` bzw. `?echo=0` geht auch.
3. Die Seite in Silk als Lesezeichen speichern und einmal auf den Bildschirm tippen.

Silk wieder öffnen, wenn der Echo neu gestartet hat oder Alexa die Startseite zeigt (Silk öffnet die zuletzt offene Seite):

- **Alexa-Routine** (Alexa-App → Mehr → Routinen → +): Auslöser z. B. Zeitplan täglich 6:00 Uhr oder ein Sprachbefehl
  wie „Wandpanel“, Aktion „Benutzerdefiniert“ mit dem Text `öffne Silk`, Gerät: der Echo Show.
- **Alexa Media Player** (HACS-Integration): Home Assistant kann denselben Befehl schicken, von selbst über den
  Silk-Wächter (siehe oben) oder in einer eigenen Automation, z. B. beim Start von Home Assistant oder morgens:

  ```yaml
  action: media_player.play_media
  target:
    entity_id: media_player.echo_show_15
  data:
    media_content_type: custom
    media_content_id: "öffne Silk"
  ```

Nach Updates von Amazon kann sich das Verhalten von Silk ändern; dann zuerst prüfen, ob die Seite nach dem Tipp
weiterhin offen bleibt.
