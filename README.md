# Haus Visualisierung 6.3.0-beta.5

**Dein Haus als eigenes Panel für Home Assistant: von außen, von innen und in Echtzeit.**
Räume, Licht, Rollos, Klima, Energie, Sicherheit und Alarme in einem eigenen Design, am Computer, am Handy und an der
Wand. Die Visualisierung baut sich selbst aus Etagen, Bereichen und Geräten auf; ein Assistent fragt nur dort nach, wo
die Erkennung nicht reicht.

[![HACS](https://img.shields.io/badge/HACS-Benutzerdefiniert-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories/)
![Home Assistant](https://img.shields.io/badge/Home%20Assistant-ab%202026.12-18BCF2.svg)
![Sprache](https://img.shields.io/badge/Oberfl%C3%A4che-Deutsch-lightgrey.svg)
[![Release](https://img.shields.io/github/v/release/T-abr/ha-haus-visualisierung?label=Version)](https://github.com/T-abr/ha-haus-visualisierung/releases)

[![Übersicht im Design 3D-Haus am Abend: beleuchtete Fenster, Raumschilder, Energie und Hausmodus](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/uebersicht.png)](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/uebersicht.png)

*Übersicht am Abend: Die Fenster leuchten in den Räumen, in denen Licht brennt. Alle Bilder zeigen ein erfundenes Haus mit
Beispieldaten; das 3D-Haus darin hat der eingebaute Hausbaukasten gerechnet.*

| Licht | Klima |
| --- | --- |
| [![Seite Licht: Erdgeschoss von innen mit dem Licht je Raum und Lichtsäulen](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/licht.jpg)](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/licht.jpg) | [![Seite Klima: Räume nach Abweichung vom Soll gefärbt, Drehregler und Verlauf](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/klima.jpg)](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/klima.jpg) |
| **Energie** | **Sicherheit** |
| [![Seite Energie: Stromfluss am Haus, Tageswerte und Strompreis](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/energie.jpg)](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/energie.jpg) | [![Seite Sicherheit: offene Fenster und Türen am Haus, Hausmodus und Kameras](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/sicherheit.jpg)](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/sicherheit.jpg) |
| **Raum** | **Heizung** |
| [![Raumseite Wohnzimmer: Raum im 3D-Haus, Heizung, Lampen und Rollos](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/raum.jpg)](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/raum.jpg) | [![Heizungsraum im Design Dunkel: Speicher, Kamin und Heizkurve](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/heizung.png)](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/heizung.png) |

## Neu in Version 6

- **3D-Haus:** Dein eigenes Haus ist die Oberfläche. Es folgt der Tageszeit, zeigt Licht, Rollos und Autos, mit
  passenden Bildern im Hauspaket auch Regen und Schnee. Ein Tipp aufs Raumschild schaltet das Licht, ein langer öffnet den Raum.
- **Hausbaukasten:** baut dein Haus aus dem Grundriss als 3D-Modell und rechnet daraus alle Bilder, direkt im Browser.
- **Dunkel:** das neue Design ohne Hausbilder, mit Lichtsäulen, Drehregler und Energiekurve. Es gilt, solange kein
  Hauspaket da ist.
- **Je Gerät wählbar:** „3D-Haus“, „Dunkel“ oder das bisherige Design, einzeln für Wandpanel, Handy und Computer.

Beim Update von Version 5 muss Home Assistant einmal neu starten. Das bisherige Design bleibt unter Einstellungen → Darstellung →
Design wählbar. Alle Neuerungen stehen in den [Änderungen](https://github.com/T-abr/ha-haus-visualisierung/blob/main/CHANGELOG.md).

## So kommt dein Haus hinein

[![Hausbaukasten: 3D-Modell des Hauses mit Dach, PV-Modulen, Garage und Auto](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/hausbaukasten.jpg)](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/hausbaukasten.jpg)

1. **Grundriss** je Etage hochladen, Räume einzeichnen, Maßstab, Fenster und Türen setzen (Einstellungen → Haus → Grundriss).
2. Im **Hausbaukasten** Dach, Farben, PV, Garage, Garten und Autos ergänzen, auf Wunsch mit einem Foto als Vorlage. Die Etagen richtet er
   passend zur Raumart ein.
3. Im Schritt **Bilder** die Qualität wählen, rechnen lassen und übernehmen. Das dauert je nach Qualität und Grafikkarte
   von einigen Minuten bis zu mehreren Stunden.

Die Bilder bleiben in deinem Home Assistant und sind nur für angemeldete Benutzer abrufbar. Wer lieber selbst rendert, lädt ein eigenes
[Hauspaket](https://github.com/T-abr/ha-haus-visualisierung/blob/main/docs/hauspaket.md) hoch. Ohne Hausbilder läuft die Visualisierung im Design „Dunkel“.

## Am Handy und ohne Hausbilder

| Handy: Übersicht | Handy: Klima | Design „Dunkel“ |
| --- | --- | --- |
| [![Übersicht am Handy mit Haus, Personen, Hausmodus und Räumen](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/handy-uebersicht.jpg)](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/handy-uebersicht.jpg) | [![Klima am Handy mit Etage und Drehregler](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/handy-klima.jpg)](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/handy-klima.jpg) | [![Übersicht im Design Dunkel mit Energiekurve, Lichtsäulen und Drehregler](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/dunkel.jpg)](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/dunkel.jpg) |

## Darum

- **Sofort nutzbar:** kein YAML, kein Dashboard-Bau. Etagen, Bereiche und Geräte aus Home Assistant genügen.
- **Ein Ort für alles:** Übersicht, Raumseiten, Klima, Energie, Sicherheit und Alltag in einem Panel, am Computer,
  am Handy und an der Wand.
- **Passt auf:** Warnregeln, Push je Person und Hausmodus laufen im Backend, auch wenn kein Panel offen ist.
- **Sparsam:** läuft auf einem Raspberry Pi ohne spürbare Last; das Panel nutzt nur die Zustände, die Home Assistant
  ohnehin an den Browser schickt.

## Auf einen Blick

| Bereich | Was die Visualisierung kann |
| --- | --- |
| **Haus und Räume** | Übersicht mit dem eigenen Haus in 3D oder als Karten, Grundriss je Etage, Raumseiten, Sammelseiten für Licht, Beschattung, Klima und Sicherheit, Seite „Pflege“ (Wartung und Batterien), Szenen je Raum |
| **Klima** | Temperatur und Luftfeuchte je Raum und im Haus-Durchschnitt, Taupunkt, Verläufe von 24 Stunden bis zu einem Jahr, Warnung bei Schimmelrisiko, Luftqualität (CO₂/VOC) als Ampel mit „Jetzt lüften“, Heizungs-Analyse mit Empfehlungen für Heizkurve, Nachtpause und Abgleich |
| **Energie** | Energiefluss mit bis zu 3 PV-Anlagen und 3 Akkus, Netz, Wallbox und Haus, Autarkie, Verlauf, Strompreis mit günstigem Zeitfenster, Solarprognose, Rückblick mit Vormonat und Vorjahr, Wasser und Gas mit Kosten, Grundlast und Stromfresser, PV-Ertrag gegen Prognose |
| **Technik** | Heizungskarte aus Bausteinen (Speicher, Kamin, Heizkurve, Heizkreis, Werte), Wallbox mit Lademodus, „Fertig“-Meldungen für Waschmaschine, Trockner und Spülmaschine, Saugroboter (Räume saugen, Bewegungsmelder still beim Saugen, Alarmanlage) |
| **Wetter** | Fünf-Tage-Vorhersage, Beschattungshinweise nach Sonnenstand, Unwetter-, Regen- und Sturmwarnungen |
| **Sicherheit** | Alarmmanager mit festen und eigenen Regeln, Leck-Warnung „Dauerfluss nachts“ mit Hauptventil, Push je Person mit Ruhezeiten, Aktionsknöpfen und Eskalation, Heimkommen, Hausmodus, Alarmanlage (Alarmo) mit Countdown und Bedienung, Gute-Nacht-Check, Anwesenheits-Simulation, PIN, Klingel mit Kamera, Zeitleiste „Was war los?“ |
| **Alltag** | Sanft aufwachen je Schlafzimmer, Müllabfuhr und Termine, Familienkalender, Einkaufsliste und Pinnwand, Essensplan mit neuen Ideen aus dem Koch-Wiki, Rezepten per Link und Zutaten für die Einkaufsliste, Verkehr mit Fahrzeit zur Arbeit und Waze-Live-Karte, Wartungsplaner, Automationen anlegen und schalten, Vorschläge aus Gewohnheiten |
| **Musik** | Alle Mediaplayer, vorrangig Music Assistant: Seite „Musik“ mit Cover, Lautstärke, Gruppen und Favoriten, Mini-Player in der Kopfzeile, leiser beim Klingeln, Pause je Hausmodus, Durchsagen in gewählte Räume (Text oder eigene Stimme) |
| **An der Wand** | Wandpanel-Modus mit Bildschirmschoner und Fotos aus iCloud, Echo-Modus für den Echo Show, eigene ESP32-Wanddisplays, NSPanel als Alarm-Panel, Verbundene Geräte zentral verwalten, Akku-Schonladen fürs iPad |
| **Design** | 3D-Haus mit eigenen Hausbildern (Tageszeit, Licht, Rollos, Autos, Wetter mit passenden Bildern), Dunkel oder bisheriges Design, je Gerät wählbar; Hausbaukasten für das eigene Haus als 3D-Modell |
| **Einrichtung und Pflege** | Einrichtungsassistent, Erkennung über Labels und das Energie-Dashboard, Einstellungen im Panel, Einrichtungs-Check, Sicherungen, Standard-Dashboard |

Alle Einzelheiten: **[Funktionen im Einzelnen](https://github.com/T-abr/ha-haus-visualisierung/blob/main/docs/funktionen.md)**.

## Installation

Voraussetzung: Home Assistant ab 2026.12, Bereiche (und am besten Etagen) angelegt und Geräte zugeordnet.

### Über HACS

1. HACS → ⋮ (oben rechts) → **Benutzerdefinierte Repositories** → `https://github.com/T-abr/ha-haus-visualisierung.git`,
   Typ **Integration** → Hinzufügen.
2. „Haus Visualisierung“ suchen, **Herunterladen**, Home Assistant neu starten.
3. Einstellungen → Geräte & Dienste → Integration hinzufügen → „Haus Visualisierung“.

Updates kommen danach über HACS. Betrifft ein Update nur die Oberfläche, ist **kein Neustart** nötig: Die
Integration stellt binnen etwa einer Minute auf die neuen Dateien um, Wandpanels laden von selbst neu. Den Hinweis
„Neustart erforderlich“ von HACS kann man dann ignorieren; braucht es doch einen, meldet ihn Home Assistant unter
Einstellungen → Reparaturen.

### Beta-Versionen

Neue Funktionen gibt es manchmal vorab als Beta (z. B. `6.1.0-beta.1`). HACS bietet sie nur an, wenn man es einschaltet:
Einstellungen → Geräte & Dienste → HACS → Haus Visualisierung → Schalter für Vorabversionen (Pre-release) aktivieren
(Entität ist anfangs deaktiviert) und einschalten. Zurück zur letzten festen Version: Schalter aus, dann in HACS bei
„Haus Visualisierung“ ⋮ → **Erneut herunterladen**, dort die Version wählen und Home Assistant neu starten.

### Von Hand

1. ZIP `haus_visualisierung_vX.Y.Z.zip` aus den [Releases](https://github.com/T-abr/ha-haus-visualisierung/releases)
   laden und entpacken.
2. `custom_components/haus_visualisierung` nach `/config/custom_components/` kopieren.
3. Home Assistant neu starten und die Integration hinzufügen (wie oben, Schritt 3).

## Erste Einrichtung

[![Einrichtungsassistent, Schritt Energie: erkannte Sensoren mit Herkunft](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/assistent.png)](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/assistent.png)

Beim ersten Öffnen des Panels startet der **Einrichtungsassistent** (nur für Administratoren). Er geht die Themen
nacheinander durch – **Räume, Energie, Wetter, Sicherheit, Heizung & Wallbox, Kalender, Push** – und zeigt bei jedem,
was erkannt wurde und woher. „Automatisch“ lässt die Erkennung entscheiden, „Später“ schließt den Assistenten.
Erneut starten: **Einstellungen → Assistent**. Der Einrichtungs-Check (Einstellungen → System) meldet, was noch fehlt.

Trifft die Erkennung etwas nicht, hilft ein Label in Home Assistant, z. B. „Haus PV“ an der PV-Leistung:
[Erkennung und Labels](https://github.com/T-abr/ha-haus-visualisierung/blob/main/docs/erkennung.md).

## Mehr lesen

| Seite | Inhalt |
| --- | --- |
| [Funktionen im Einzelnen](https://github.com/T-abr/ha-haus-visualisierung/blob/main/docs/funktionen.md) | Alle Seiten, Karten, Warnregeln, Wandpanel und Wanddisplays, Entitäten und Ereignisse für Automationen |
| [Erkennung und Labels](https://github.com/T-abr/ha-haus-visualisierung/blob/main/docs/erkennung.md) | Reihenfolge der Erkennung und alle Rollen-Labels `haus_*` |
| [Hauspaket](https://github.com/T-abr/ha-haus-visualisierung/blob/main/docs/hauspaket.md) | Eigene Hausbilder fürs Design „3D-Haus“: Aufbau der ZIP |
| [Kalender einbinden](https://github.com/T-abr/ha-haus-visualisierung/blob/main/docs/kalender.md) | Apple-Kalender (iCloud) per CalDAV |
| [Echo Show als Wandpanel](https://github.com/T-abr/ha-haus-visualisierung/blob/main/docs/echo-show.md) | Echo-Modus im Browser Silk, Einrichten, Silk wieder öffnen |
| [Handbuch](https://claude.ai/artifact/Y8YKJpYyLXGMfZcZ6wB1Wo) | Ausführliche Anleitung für alle Seiten und Einstellungen |
| [Änderungen](https://github.com/T-abr/ha-haus-visualisierung/blob/main/CHANGELOG.md) | Was sich in jeder Version geändert hat |

## Passt gut dazu

- [ha-haus-display](https://github.com/T-abr/ha-haus-display): Firmware (ESPHome) für eigene 4-Zoll-Wanddisplays.
- [ha-solar-visualisierung](https://github.com/T-abr/ha-solar-visualisierung): Visualisierung der PV-Anlage; die Haus
  Visualisierung übernimmt ihre Sensoren und bettet ihre Ansichten ein.
- [ha_CW300_L-ftung](https://github.com/T-abr/ha_CW300_L-ftung): Lüftungsanlage CW300 über KNX; Lüftungskarte,
  Störung und Filterwechsel in der Visualisierung.
- [ha-kamera-protect](https://github.com/T-abr/ha-kamera-protect): Protect Visualisierung für UniFi-Protect-Kameras;
  Kamera-Karte, Klingel und Zeitleiste springen direkt auf ihre Seiten.

Alle sind freiwillig: Ohne sie nutzt die Visualisierung, was Home Assistant mitbringt.

## Fehler melden

Fehler bitte als [Issue](https://github.com/T-abr/ha-haus-visualisierung/issues) melden und die Diagnose anhängen:
Einstellungen → Geräte & Dienste → Haus Visualisierung → ⋮ → „Diagnose herunterladen“. Sie enthält die Versionen von
Backend und Frontend, die Einstellungen, die Wanddisplays samt Firmware, die verbundenen Geräte und den Stand der
Meldungen. PIN, Code der Alarmanlage, Link des iCloud-Albums und Benutzernamen sind darin geschwärzt, Entitäten-IDs
bleiben (vor dem Hochladen kurz durchsehen).

## Mitentwickeln

Tests, CHANGELOG, Version und Release: [Entwicklung](https://github.com/T-abr/ha-haus-visualisierung/blob/main/docs/entwicklung.md).
