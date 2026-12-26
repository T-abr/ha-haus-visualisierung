# Haus Visualisierung 6.0.0-beta.10

**Das ganze Haus auf einen Blick – als eigenes Panel für Home Assistant.**
Räume, Licht, Rollos, Klima, Energie, Sicherheit und Alarme in einem eigenen Design, mit Alarmmanager, Hausmodus und
Wandpanel-Modus. Die Visualisierung baut sich selbst aus Etagen, Bereichen und Geräten auf; ein Assistent fragt nur
dort nach, wo die Erkennung nicht reicht.

[![HACS](https://img.shields.io/badge/HACS-Benutzerdefiniert-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories/)
![Home Assistant](https://img.shields.io/badge/Home%20Assistant-ab%202026.12-18BCF2.svg)
![Sprache](https://img.shields.io/badge/Oberfl%C3%A4che-Deutsch-lightgrey.svg)
[![Release](https://img.shields.io/github/v/release/T-abr/ha-haus-visualisierung?label=Version)](https://github.com/T-abr/ha-haus-visualisierung/releases)

| Übersicht | Heizung | Einrichtungsassistent |
| --- | --- | --- |
| [![Übersicht mit Hausschnitt, Räumen und Meldungen](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/uebersicht.png)](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/uebersicht.png) | [![Heizungskarte mit Speicher, Kamin und Heizkurve](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/heizung.png)](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/heizung.png) | [![Assistent: erkannte Energiesensoren mit Herkunft](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/assistent.png)](https://raw.githubusercontent.com/T-abr/ha-haus-visualisierung/main/docs/bilder/assistent.png) |

*Bilder aus der Testumgebung mit Beispieldaten.*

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
| **Haus und Räume** | Übersicht in fünf Varianten (auch als Grundriss je Etage), Raumseiten, Sammelseiten für Licht, Beschattung, Klima und Sicherheit, Seite „Pflege“ (Wartung und Batterien), Szenen je Raum |
| **Klima** | Temperatur und Luftfeuchte je Raum und im Haus-Durchschnitt, Taupunkt, Verläufe von 24 Stunden bis zu einem Jahr, Warnung bei Schimmelrisiko, Luftqualität (CO₂/VOC) als Ampel mit „Jetzt lüften“, Heizungs-Analyse mit Empfehlungen für Heizkurve, Nachtpause und Abgleich |
| **Energie** | Energiefluss mit bis zu 3 PV-Anlagen und 3 Akkus, Netz, Wallbox und Haus, Autarkie, Verlauf, Strompreis mit günstigem Zeitfenster, Solarprognose, Rückblick mit Vormonat und Vorjahr, Wasser und Gas mit Kosten, Grundlast und Stromfresser, PV-Ertrag gegen Prognose |
| **Technik** | Heizungskarte aus Bausteinen (Speicher, Kamin, Heizkurve, Heizkreis, Werte), Wallbox mit Lademodus, „Fertig“-Meldungen für Waschmaschine, Trockner und Spülmaschine, Saugroboter (Räume saugen, Bewegungsmelder still beim Saugen, Alarmanlage) |
| **Wetter** | Fünf-Tage-Vorhersage, Beschattungshinweise nach Sonnenstand, Unwetter-, Regen- und Sturmwarnungen |
| **Sicherheit** | Alarmmanager mit festen und eigenen Regeln, Leck-Warnung „Dauerfluss nachts“ mit Hauptventil, Push je Person mit Ruhezeiten, Aktionsknöpfen und Eskalation, Heimkommen, Hausmodus, Alarmanlage (Alarmo) mit Countdown und Bedienung, Gute-Nacht-Check, Anwesenheits-Simulation, PIN, Klingel mit Kamera, Zeitleiste „Was war los?“ |
| **Alltag** | Müllabfuhr und Termine, Familienkalender, Einkaufsliste und Pinnwand, Verkehr mit Fahrzeit zur Arbeit und Waze-Live-Karte, Wartungsplaner, Automationen anlegen und schalten |
| **Musik** | Alle Mediaplayer, vorrangig Music Assistant: Seite „Musik“ mit Cover, Lautstärke, Gruppen und Favoriten, Mini-Player in der Kopfzeile, leiser beim Klingeln, Pause je Hausmodus |
| **An der Wand** | Wandpanel-Modus mit Bildschirmschoner und Fotos aus iCloud, Echo-Modus für den Echo Show, eigene ESP32-Wanddisplays, NSPanel als Alarm-Panel, Verbundene Geräte zentral verwalten, Akku-Schonladen fürs iPad |
| **Einrichtung und Pflege** | Design je Gerät (3D-Haus mit eigenen Hausbildern, Dunkel, bisheriges Design), Hausbaukasten (eigenes Haus als 3D-Modell, Bilder fürs 3D-Haus im Browser gerechnet), Einrichtungsassistent, Erkennung über Labels und das Energie-Dashboard, Einstellungen im Panel, Einrichtungs-Check, Sicherungen, Standard-Dashboard |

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

Neue Funktionen gibt es manchmal vorab als Beta (z. B. `5.6.0-beta.1`). HACS bietet sie nur an, wenn man es einschaltet:
Einstellungen → Geräte & Dienste → HACS → Haus Visualisierung → Schalter für Vorabversionen (Pre-release) aktivieren
(Entität ist anfangs deaktiviert) und einschalten. Zurück zur letzten festen Version: Schalter aus, dann in HACS bei
„Haus Visualisierung“ ⋮ → **Erneut herunterladen**, dort die Version wählen und Home Assistant neu starten.

### Von Hand

1. ZIP `haus_visualisierung_vX.Y.Z.zip` aus den [Releases](https://github.com/T-abr/ha-haus-visualisierung/releases)
   laden und entpacken.
2. `custom_components/haus_visualisierung` nach `/config/custom_components/` kopieren.
3. Home Assistant neu starten und die Integration hinzufügen (wie oben, Schritt 3).

## Erste Einrichtung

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
