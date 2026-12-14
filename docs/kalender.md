# Kalender einbinden

[← zurück zur Übersicht](../README.md)

Für die Seite „Kalender“, die Termine in der Kopfzeile und im Bildschirmschoner.

## Apple-Kalender (iCloud) einbinden

Die Visualisierung liest Kalender-Entitäten (`calendar.*`). Für den Apple-Kalender:

1. Auf [appleid.apple.com](https://appleid.apple.com) → Anmelden und Sicherheit → App-spezifische Passwörter ein
   Passwort erzeugen (z. B. „Home Assistant“).
2. In Home Assistant: Einstellungen → Geräte & Dienste → Integration hinzufügen → „CalDAV“. URL
   `https://caldav.icloud.com`, Benutzername = Apple-ID (E-Mail), Passwort = das app-spezifische Passwort,
   SSL prüfen an. Jeder iCloud-Kalender (auch geteilte Familienkalender) wird eine eigene Entität.
3. In der Visualisierung: Einstellungen → Darstellung & System → Müllabfuhr und Termine, die Kalender auf „Termine“ stellen
   und je Kalender Farbe und Namen wählen. Danach erscheint im Menü die Seite „Kalender“.

Die CalDAV-Integration fragt iCloud etwa alle 15 Minuten ab; neue Termine erscheinen also mit etwas Verzögerung.
