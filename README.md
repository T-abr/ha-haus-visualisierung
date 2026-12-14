# Haus Visualisierung 4.2.0

Ein eigenes Panel für Home Assistant, das das ganze Haus auf einen Blick zeigt: Räume, Licht, Rollos, Klima,
Energie, Sicherheit und Alarme – mit eigenem Design, Alarmmanager und Hausmodus. Es baut sich wie eine
Dashboard-Strategy selbst aus Etagen, Bereichen und Geräten auf. Ein **Einrichtungsassistent** zeigt beim ersten
Öffnen, was erkannt wurde, und fragt nur dort nach, wo etwas fehlt. Läuft auf einem Raspberry Pi ohne Last: das
Panel nutzt nur die Zustände, die Home Assistant ohnehin an den Browser schickt.

[![HACS](https://img.shields.io/badge/HACS-Benutzerdefiniert-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories/)
![Home Assistant](https://img.shields.io/badge/Home%20Assistant-ab%202026.12-18BCF2.svg)
![Sprache](https://img.shields.io/badge/Oberfl%C3%A4che-Deutsch-lightgrey.svg)

| Übersicht | Heizung | Einrichtungsassistent |
| --- | --- | --- |
| [![Übersicht mit Hausschnitt, Räumen und Meldungen](docs/bilder/uebersicht.png)](docs/bilder/uebersicht.png) | [![Heizungskarte mit Speicher, Kamin und Heizkurve](docs/bilder/heizung.png)](docs/bilder/heizung.png) | [![Assistent: erkannte Energiesensoren mit Herkunft](docs/bilder/assistent.png)](docs/bilder/assistent.png) |

*Bilder aus der Testumgebung mit Beispieldaten.*

## Zusammenfassung

Die Haus Visualisierung ist eine Integration mit eigenem Panel, die Home Assistant um eine fertige Hausansicht
ergänzt. Sie liest Etagen, Bereiche und Geräte aus Home Assistant, ordnet sie nach Art zu und baut daraus Übersicht,
Raumseiten und Themenseiten. Was sie nicht selbst erkennt, ergänzt ein Assistent oder ein Label.

| Bereich | Was die Visualisierung kann |
| --- | --- |
| **Haus und Räume** | Übersicht in fünf Varianten (auch als Grundriss je Etage), Raumseiten, Sammelseiten für Licht, Beschattung, Klima und Sicherheit, Seite „Pflege“ (Wartung und Batterien), Szenen je Raum |
| **Klima** | Temperatur und Luftfeuchte je Raum und im Haus-Durchschnitt, Taupunkt, Verläufe von 24 Stunden bis zu einem Jahr, Warnung bei Schimmelrisiko, Luftqualität (CO₂/VOC) als Ampel mit „Jetzt lüften“, Heizungs-Analyse mit Empfehlungen für Heizkurve, Nachtpause und Abgleich |
| **Energie** | Energiefluss mit PV, Netz, Speicher, Wallbox und Haus, Autarkie, Verlauf, Strompreis mit günstigem Zeitfenster, Solarprognose, Rückblick mit Vormonat und Vorjahr, Wasser und Gas mit Kosten, Grundlast und Stromfresser, PV-Ertrag gegen Prognose |
| **Technik** | Heizungskarte aus Bausteinen (Speicher, Kamin, Heizkurve, Heizkreis, Werte), Wallbox mit Lademodus, „Fertig“-Meldungen für Waschmaschine, Trockner und Spülmaschine |
| **Wetter** | Fünf-Tage-Vorhersage, Beschattungshinweise nach Sonnenstand, Unwetter-, Regen- und Sturmwarnungen |
| **Sicherheit** | Alarmmanager mit festen und eigenen Regeln, Leck-Warnung „Dauerfluss nachts“ mit Hauptventil, Push je Person mit Ruhezeiten, Aktionsknöpfen und Eskalation, Heimkommen, Hausmodus, Gute-Nacht-Check, Anwesenheits-Simulation, PIN, Klingel mit Kamera, Zeitleiste „Was war los?“ |
| **Alltag** | Müllabfuhr und Termine, Familienkalender, Einkaufsliste und Pinnwand, Wartungsplaner, Automationen anlegen und schalten |
| **An der Wand** | Wandpanel-Modus mit Bildschirmschoner und Fotos aus iCloud, Echo-Modus für den Echo Show, eigene ESP32-Wanddisplays, Verbundene Geräte zentral verwalten, Akku-Schonladen fürs iPad |
| **Einrichtung und Pflege** | Einrichtungsassistent, Erkennung über Labels und das Energie-Dashboard, Einstellungen im Panel, Einrichtungs-Check, Sicherungen, Standard-Dashboard |

Die Oberfläche ist auf Deutsch. Die Visualisierung läuft auf einem Raspberry Pi ohne spürbare Last, denn das Panel
nutzt nur die Zustände, die Home Assistant ohnehin an den Browser schickt. Regeln, Simulation und Steuerungen laufen
im Backend weiter, auch wenn gerade kein Panel offen ist.

**Inhalt:** [Installation](#installation) · [Erste Einrichtung](#erste-einrichtung) ·
[Funktionen im Einzelnen](#funktionen-im-einzelnen) · [Kalender](#kalender) ·
[Echo Show als Wandpanel](#echo-show-als-wandpanel) · [Verwandte Projekte](#verwandte-projekte) ·
[Entwicklung](#entwicklung)

## Installation

### Über HACS

1. HACS → ⋮ (oben rechts) → **Benutzerdefinierte Repositories** → `https://github.com/T-abr/ha-haus-visualisierung.git`,
   Typ **Integration** → Hinzufügen.
2. „Haus Visualisierung“ suchen, **Herunterladen**, Home Assistant neu starten.
3. Einstellungen → Geräte & Dienste → Integration hinzufügen → „Haus Visualisierung“.

Updates kommen danach über HACS. Ändert ein Update nur die Oberfläche (kein Python-Code, keine Übersetzungen), ist
kein Neustart nötig: Die Integration merkt das Update binnen etwa einer Minute, stellt auf die neuen Dateien um, und
Wandpanels laden von selbst neu (andere Browser zeigen einen Hinweis mit Knopf „Neu laden“). Den Hinweis
„Neustart erforderlich“ von HACS kann man dann ignorieren. Ändert das Update auch das Backend, erscheint unter
Einstellungen → Reparaturen „Haus Visualisierung: Neustart nötig“; bis dahin läuft die alte Version unverändert weiter.

### Von Hand

1. ZIP `haus_visualisierung_vX.Y.Z.zip` aus den [Releases](https://github.com/T-abr/ha-haus-visualisierung/releases)
   laden und entpacken.
2. `custom_components/haus_visualisierung` nach `/config/custom_components/` kopieren.
3. Home Assistant neu starten und die Integration hinzufügen (wie oben, Schritt 3).

Voraussetzung: Home Assistant ab 2026.12, Bereiche (und am besten Etagen) angelegt und Geräte zugeordnet.

## Erste Einrichtung

Beim ersten Öffnen des Panels startet der **Einrichtungsassistent** (nur für Administratoren). Er geht die Themen
nacheinander durch – **Räume, Energie, Wetter, Sicherheit, Heizung & Wallbox, Kalender, Push** – und zeigt bei jedem,
was automatisch erkannt wurde und woher (Label, Energie-Dashboard, Integration, Name). Zur Auswahl stehen nur
passende Entitäten (z. B. bei „PV-Leistung“ nur Sensoren in W oder kW). „Automatisch“ lässt die Erkennung
entscheiden. Gespeichert wird bei jedem Schrittwechsel; „Später“ schließt den Assistenten.

Den Assistenten startest du jederzeit erneut über **Einstellungen → Assistent**, um etwas zu ergänzen – etwa nach
einer neuen Wallbox oder einem neuen Kalender. Alles Weitere (Warnregeln, Hausmodus, Wanddisplays, Darstellung)
steht in den Einstellungen; der Einrichtungs-Check (Bereich „System“) meldet, was noch fehlt.

### Erkennung und Labels

Die Visualisierung sucht in dieser Reihenfolge: **Einstellungen → Label → Energie-Dashboard, Integration, Gerät,
Geräteklasse → Name**. Wo die Erkennung nicht trifft, genügt ein Label in Home Assistant (Einstellungen → Bereiche,
Labels & Zonen → Labels) an der Entität, am Gerät oder – bei Räumen – am Bereich. Home Assistant bildet die ID aus dem
Namen: aus „Haus PV“ wird `haus_pv`.

| Label | ID | Bedeutung |
| --- | --- | --- |
| Haus PV | `haus_pv` | PV-Leistung |
| Haus Netz | `haus_netz` | Netz-Leistung (Bezug positiv) |
| Haus Verbrauch | `haus_verbrauch` | Hausverbrauch |
| Haus Akku | `haus_akku` | Akku-Ladestand |
| Haus Akku Leistung | `haus_akku_leistung` | Speicher-Leistung (Laden positiv) |
| Haus Strompreis | `haus_strompreis` | Strompreis-Sensor |
| Haus Wallbox | `haus_wallbox` | Wallbox (am Gerät: alle seine Entitäten) |
| Haus Heizung | `haus_heizung` | am Bereich: Heizungsraum; an Entitäten: Baustein „Werte“ der Heizungskarte |
| Haus Speicher | `haus_speicher` | Speicherfühler (oben/mitte/unten nach Namen) |
| Haus Kamin | `haus_kamin` | Kamin-Temperatur |
| Haus Kamin Pumpe | `haus_kamin_pumpe` | Kamin-Pumpe |
| Haus Vorlauf | `haus_vorlauf` | Vorlauf-Temperatur |
| Haus Rücklauf | `haus_ruecklauf` | Rücklauf-Temperatur |
| Haus Heizungspumpe | `haus_heizungspumpe` | Heizungspumpe (Drehzahl oder Schalter) |
| Haus Außen | `haus_aussen` | am Bereich: Außenbereich; an Sensoren: Außenfühler |
| Haus Regensensor | `haus_regensensor` | Regensensor |
| Haus Markise | `haus_markise` | Markise (Sturmwarnung) |
| Haus Klingel | `haus_klingel` | Klingel-Auslöser |
| Haus Müll | `haus_muell` | Kalender der Müllabfuhr |
| Haus Wasser | `haus_wasser` | Wasserzähler (Zählerstand) |
| Haus Gas | `haus_gas` | Gaszähler (Zählerstand) |
| Haus Hauptventil | `haus_hauptventil` | Hauptventil Wasser (`valve`, Schalter) |
| Haus Kühlgerät | `haus_kuehlgeraet` | Temperatur von Kühlschrank oder Gefriergerät (Warnung „zu warm“) |
| Haus Frost | `haus_frost` | am Bereich: frostgefährdeter Raum; an Sensoren: Fühler für „Frostgefahr“ |
| Haus Briefkasten | `haus_briefkasten` | Kontakt am Briefkasten („Post ist da“; Name mit Entnahme/Tür = Entnahmeklappe) |
| Haus Lüftung | `haus_lueftung` | Lüftungsanlage ohne Integration „Lüftung CW300“ (Gerät oder Entitäten; Zuordnung nach Art und Name) |

Entitäten mit dem Label `no_dboard` blendet die Visualisierung aus.

## Funktionen im Einzelnen

### Übersicht und Bedienung

- **Übersicht** in fünf Varianten: Hausschnitt, Cockpit, Etagen-Spalten, Aktiv-Fokus und Grundriss. Ohne Wahl erscheint am
  Desktop das Cockpit, am Handy der Aktiv-Fokus. Darstellung Kompakt oder Komfort, vier Kopfzeilen zur Auswahl.
  Im Cockpit stehen rechts unter „Energie“ kurze Karten für **Heizung** (Speicher oben/unten, Solar mit Leistung,
  Vorlauf Ist/Soll, Rücklauf mit Spreizung, Heizungspumpe, Kamin, Störung; aus der Integration Solarthermie oder der
  Heizungskarte, ohne Integration alle Werte frei zuordenbar) und **Lüftung** (Modus,
  Stellwert, Außenluft, Filter-Rest, Störung; Lüftung CW300), jeweils nur, wenn erkannt. Ein Klick öffnet deren Seite.
- **Kopfzeile** mit Status als Symbol und Zahl (Licht an, offene Fenster, heizende Räume, schwache Batterien,
  nicht erreichbare Geräte …), Wetter, Müllabfuhr und Terminen; ein Tipp öffnet die passende Seite.
- **Schnellzugriff** mit Szenen, „Gute Nacht“ und „Ich gehe“.
- **Bedienung:** Lichter per Wischen dimmen, langes Drücken öffnet die Details. Auf großen Monitoren ist alles
  aufgeklappt und lange Listen laufen mehrspaltig. Ab etwa 1500 px Inhaltsbreite stehen die Seiten zweispaltig
  (Klima: Räume links, Luftqualität/Lüftung/Heizungs-Analyse rechts; Sicherheit: Kameras und Zeitleiste rechts; Energie-Karten
  paarweise; Raumseite: Verlauf rechts; Etagen nebeneinander), am Handy bleibt alles in einer Spalte.
- **Rückmeldung:** Eine angetippte Kachel zeigt sofort „schaltet …“, bis das Gerät reagiert. Kommt nach 5 Sekunden
  nichts oder meldet Home Assistant einen Fehler, erscheint ein Hinweis. Reißt die Verbindung zu Home Assistant ab
  (z. B. am Wandpanel), steht oben „Verbindung getrennt, Stand hh:mm“, die Werte sind abgegraut und Tippen schaltet nichts.
- **Navigation:** Am Computer stehen die Seiten links, darunter als Schnellzugriff die Sprünge (Solar, Heizung, Kameras,
  Lüftung) und eigene Verknüpfungen; Reihenfolge und Ausblenden: Einstellungen → Darstellung → „Navigation am Computer“.
  Die Alarme stehen auf allen Geräten als **Glocke** mit Zähler oben rechts (Kopfzeile der Übersicht, Raumkopf, sonst
  über dem Seitentitel). Auf dem Handy stehen unten 4 bis 8 feste Seiten mit großen, beschrifteten Knöpfen (Standard:
  Übersicht, Licht, Klima, Sicherheit), alle übrigen Seiten, Verknüpfungen und die Einstellungen öffnet „Mehr“ als
  Kacheln. Anzahl und Seiten je Platz: Einstellungen → Darstellung → „Navigation auf dem Handy“.
- **Sprünge in den Fachseiten:** Energie hat Knöpfe zu Solar, Klima zu Heizung und Lüftung, Sicherheit zu Kameras
  (jeweils nur, wenn das Panel installiert ist).
- **Lesbar und barrierearm:** Schrift mindestens 12 px, kräftigerer Kontrast für Nebentexte, sichtbarer Fokusrahmen
  bei Tastaturbedienung (Raumkacheln und Kacheln per Tab erreichbar, Enter/Leertaste schaltet), Beschriftungen für
  Screenreader an allen Symbolknöpfen; mit „Bewegung reduzieren“ im System laufen keine Animationen.
- **Eingebettete Panels** (z. B. Solar, Protect, eigene Dashboards) mit fester Navigation und Haus-Farben.
  Verknüpfungen auf Panels, die nicht installiert sind, blendet das Menü aus. Solar, Solarthermie (Eintrag „Heizung“), Kameras (Protect
  Visualisierung) und Lüftung (CW300) stehen fest im Menü, sobald ihr Panel installiert ist; ein eigener Link aufs selbe Panel ersetzt den Eintrag.

### Räume und Sammelseiten

- **Grundriss je Etage:** eigenes Bild (PNG, JPG, WebP oder SVG) hochladen oder ohne Bild auf einem Raster zeichnen
  und die Räume als Flächen markieren (Rechteck aufziehen, Vieleck Ecke für Ecke, bei SVG eine Fläche per Klick
  übernehmen; Ecken rasten an Raster und Nachbarräumen ein). Das Bild erscheint gedimmt, original, invertiert
  oder als „Nur Mauern“ (weiße Flächen durchsichtig, Mauern in der Textfarbe). Auf dem Plan: Temperatur als Flächenfarbe nach Abweichung
  vom Soll des Thermostats im Raum (ohne Thermostat vom Bereich 20–23 °C): grün im Ziel (±0,5°), türkis/blau zu kühl,
  gelb/orange zu warm, Abweichung als Zahl unter dem Wert, Flamme beim Heizen (abschaltbar). Dazu offene Fenster, Licht,
  Bewegung und Kameras, als Symbolreihe unter dem Raumnamen oder frei an ihrer echten Stelle (Editor-Werkzeug „Geräte“:
  Gerät wählen, Stelle antippen, Symbol ziehen; rastet an Wänden ein). Live-Zustände: ein offenes platziertes Fenster
  leuchtet als rotes Stück der nächsten Wand, Licht als warmer Schein um die Leuchte (bzw. über den Raum, Stärke nach
  Helligkeit), Bewegung lässt die Fläche einmal pulsieren. Ebenfalls platzierbar: Rollläden mit Stellung, Rauch- und
  Wassermelder (bei Alarm rot blinkend, ohne Platz nur dann in der Symbolreihe), Steckdosen (Tipp schaltet, Leistung
  daneben) und Heizkreise. Räume mit Warnung färben sich orange, mit Alarm pulsieren sie rot; ein Banner zeigt den offenen
  Alarm mit „Quittieren“. „Zeitreise“ spielt die letzten 24 Stunden im Plan ab (Schieberegler in 5-Minuten-Schritten,
  Warnungen als Marken). Ein Tipp auf den Raum öffnet die Raumseite, aufs
  Licht schaltet das Raumlicht bzw. die platzierte Lampe, auf die Kamera öffnet das Livebild. Eigene Seite „Grundriss“ mit Etagen-Reitern (am Handy wischen; am
  breiten Monitor startet sie in 3D, ein Tipp auf eine Etage zeigt nur diese; ohne 3D zwei Etagen nebeneinander). In der
  Etage zoomen per Mausrad, zwei Fingern, Doppeltipp oder Knöpfen +/−, gezoomt verschiebt Ziehen den Ausschnitt. Wählbar als Übersicht und als Startseite je Gerät (z. B. Wandpanel).
  Alle Etagen werden an den Außenmauern ausgerichtet: gleicher Maßstab, gleiche Lage, auch nebeneinander und in 3D, egal
  wie groß das Bild ist oder wie viel Rand es hat (Rahmen automatisch aus den Innenräumen, Werkzeug „Außenmauern“ im Editor).
  Editor: Einstellungen → Haus → Grundriss; die Bilder liegen unter `/config/haus_visualisierung/grundriss/`.
  Erweiterungen, jede dort einzeln abschaltbar: Außenbereiche (Bereiche der Außen-Etage schraffiert auf dem Plan, PV,
  Speicher und Wallbox als Symbole mit Leistung), Verbrauch je Raum und Energiefluss von PV/Speicher zu Räumen über 100 W,
  Tagesspanne der letzten 24 h statt der Abweichung (Knopf „Spanne“), langer Tipp auf einen Raum mit seinen Szenen und
  „Licht aus“, Knopf „Alles aus“ je Etage, Bewegungsspur der letzten 15 Minuten (von Melder zu Melder durch die
  Türen, beim Etagenwechsel über die Treppe mit „↑ OG“/„von EG“; Werkzeug „Türen“ im Editor, bei SVG-Plänen erkannt
  und vorgeschlagen) und eine gestapelte 3D-Ansicht aller
  Etagen am breiten Monitor (dort Standard), auf Wunsch mit Dach (Sattel-, Walm-, Pult- oder Flachdach, Stil Glasdach oder Bauplan, Knopf „Dach“) und der PV-Anlage darauf
  (Module je String der Solar-Visualisierung auf der passenden Dachfläche, leuchten nach aktueller Leistung; ohne sie
  bis zu vier eigene Strings mit Sensor, kWp und Dachfläche).

- **Raumseiten** mit Szenen, Werten (Sensoren, Kontakte, Melder) und allen Geräten des Raums, dazu Temperatur- und
  Feuchteverlauf der letzten 24 Stunden.
- **Sammelseiten** Licht, Beschattung, Klima und Sicherheit, nach Etagen und Räumen gruppiert, mit
  „Alle aus“, „Etage aus“ und „Auf/Zu“.
- **Szenen je Raum:** Stimmungen wie Kino oder Essen im Panel anlegen (Lichter mit Helligkeit und Farbe, Rollos mit
  Position, Schalter; Vorlage aus dem aktuellen Zustand) und auf der Raumseite oder im Schnellzugriff mit einem Tipp
  schalten. Jede Szene ist eine Entität `scene.haus_…` im Raum, also auch als Kachel am Wanddisplay und in
  Automationen nutzbar.

### Klima und Raumluft

- **Klimaseite** mit Haus-Durchschnitt und Außentemperatur über 24 Stunden, eine Woche, einen Monat oder ein Jahr
  sowie einem Verlauf je Raum, umschaltbar zwischen Temperatur und Feuchte.
- **Luftfeuchte und Taupunkt:** Wohlfühlbereich 40–60 %, feuchtester und trockenster Raum, Taupunkt innen, außen und
  je Raum.
- **Warnung „Schimmelrisiko – jetzt lüften“** ab 65 % Raumfeuchte für mindestens 30 Minuten; kurzes Duschen oder
  Kochen meldet nicht.
- Die Außentemperatur kommt überall aus derselben Quelle: eingestellter Fühler, sonst ein Außenfühler, sonst die
  Wetter-Entität.
- **Lüftung:** Ist die Integration [Lüftung CW300](https://github.com/T-abr/ha_CW300_L-ftung) installiert, zeigt die
  Klimaseite eine Karte mit Stellwert, Modus (umschaltbar), Außen- und Ablufttemperatur, Bypass und Filterlaufzeit,
  dazu Sprünge auf Übersicht und Einstellungen der Lüftungsseite. Die Anlage wird ohne Einstellungen erkannt.
  Jede andere Lüftung lässt sich unter Einstellungen → Haustechnik → Lüftung zuordnen (Modus als Auswahl oder Lüfter
  mit Voreinstellungen, Stellwert, Temperaturen, Störung, Filter, optional Stoßlüften und Bypass) oder über das Label
  „Haus Lüftung“ am Gerät; dort steht auch, welche Option „Abwesend“, „Normal“ und „Intensiv“ ist (sonst nach dem Namen
  geschätzt, z. B. Away/Auto/Boost). Hausmodus, Luftqualität, Warnungen, Wartung und Wanddisplay laufen dann genauso.
  Warnregel „Lüftung“: Störung des Abluftlüfters als Alarm (nach einer Minute), fälliger Filterwechsel als Hinweis;
  dann in der Lüftungs-Integration die eigenen Meldungen ausschalten. Auf Wunsch zieht die Lüftung mit dem Hausmodus
  mit: Abwesend und Urlaub stellen sie auf „Abwesend“, zurück zu Hause wieder auf „Normal“.
- **Luftqualität je Raum:** CO₂- und VOC-Fühler der Räume als Ampel (CO₂ grün unter 1.000 ppm, gelb bis 1.400, rot
  darüber, einstellbar; VOC nur bei Einheit ppb oder µg/m³) in den Raumkacheln der Klimaseite, auf der Raumseite und in
  der Karte „Luftqualität“ mit dem schlechtesten Raum. Die Raumkachel zeigt „Jetzt lüften, ca. 10 min“ bei schlechter
  Luft oder bei über 60 % Feuchte, wenn die Außenluft spürbar trockener ist, und „Fenster schließen“, wenn ein Fenster
  länger als 15 Minuten offen ist und der Raum 2° kälter wurde; mit einer Lüftung, die eine Stoßlüften-Taste hat, dazu den Knopf „Stoßlüften“.
  Warnregel „Luftqualität“: CO₂ 15 Minuten rot als Hinweis (nur Zuhause, nicht bei offenem Fenster). Auf Wunsch
  schaltet die Lüftung von „Normal“ auf „Intensiv“, solange ein Raum rot ist, und danach zurück. Am Wanddisplay steht die CO₂-Ampel
  oben rechts auf der Raumseite (Firmware ab 0.12.0).

### Energie, Strompreis und Prognose

- **Energie-Seite:** Energiefluss mit PV, Netz, Speicher, Wallbox und Haus, Autarkie und Eigenverbrauch jetzt und
  heute, Leistung der letzten 24 Stunden, Energie je Tag für Woche und Monat bzw. je Monat fürs Jahr. Ein Tipp aufs
  Dach der Übersicht öffnet die Seite.
- **Strompreis:** Preis jetzt mit Einordnung (günstig, mittel, teuer), Durchschnitt heute und das günstigste
  Zeitfenster der nächsten Stunden; bei dynamischen Tarifen Stundenpreise bis morgen als Balken. Ohne Preissensor
  rechnet die Visualisierung mit einem festen Preis, dazu Einspeisevergütung und Aufschlag für Börsenpreise.
- **Wasser und Gas:** Karte auf der Energie-Seite mit dem Verbrauch heute (je Stunde), je Tag für Woche und Monat
  bzw. je Monat fürs Jahr, Kosten zu festen Preisen (Wasser in €/m³ mit Abwasser, Gas in ct/kWh mit Umrechnung
  m³ → kWh) und dem Vergleich zum Schnitt der letzten 4 Wochen. Die Zähler kommen aus dem Energie-Dashboard, über
  die Labels oder die Geräteklasse (Wasser, Gas mit Zählerstand); die Werte aus der Langzeitstatistik.
- **Grundlast und Stromfresser:** Karte auf der Energie-Seite mit der Grundlast jeder Nacht (ruhigste Stunde
  zwischen 0 und 5 Uhr, Stundenmittel des Hausverbrauchs wie im Energie-Dashboard, sonst aus dem Hausverbrauch-Sensor
  bzw. PV + Netz − Speicher), Verlauf der letzten 30 Nächte, Schnitt der letzten 3 Nächte gegen die 4 Wochen davor und
  den 5 größten Verbrauchern heute bzw. gestern mit Kosten (Geräte aus „Einzelne Geräte“ im Energie-Dashboard, sonst
  alle Energiezähler mit Gerät). Steigt die Grundlast deutlich (Standard: 20 % und 40 W), kommt ein Hinweis.
- **Heizungs-Analyse:** Karte unten auf der Klimaseite für träge Heizungen wie die Fußbodenheizung. Aus den
  Stundenwerten der letzten 30 Tage (Langzeitstatistik der Raumtemperaturen und des Außenfühlers, nur Tage mit Außen
  im Mittel unter 15 °C) je Raum: Abweichung vom Soll tagsüber, Auskühlung in der Heizpause (Einstellungen →
  Haustechnik → Heizung, Standard 22–5 Uhr) und wann der Raum morgens wieder im Ziel ist, dazu die Abweichung des
  Hauses je Außenklasse (unter 0, 0–5, 5–10, über 10 °C). Daraus Empfehlungen: Heizkurve steiler/flacher (mit
  Steilheit der Heizkurve, falls bekannt), Niveau anheben/absenken, Heizpause früher beenden (ggf. nur bei Frost)
  oder früher beginnen und Heizkreise am Verteiler abgleichen. Jede Empfehlung kommt auch als Hinweis.
- **PV-Ertrag gegen Prognose:** der Ertrag seit Mitternacht neben der Stundenprognose bis jetzt („heute bisher 3,1
  von 8,4 kWh erwartet“) in der Vorhersage-Karte. Liegt er deutlich darunter (Standard: unter 60 %, sobald 2 kWh
  erwartet waren) oder liefert die Anlage 30 Minuten lang nichts, obwohl über 500 W erwartet sind, gibt es eine Warnung.
- **Rückblick:** dieser Monat gegen Vormonat und Vorjahresmonat für PV, Verbrauch, Netzbezug, Einspeisung,
  Autarkie, Stromkosten und Bilanz, Wasser und Gas mit Kosten, Gas je Heizgradtag (Heizverbrauch bereinigt nach
  Kälte) sowie Außen- und Innentemperatur und Heizgradtage; Rekorde des Jahres.
- **Vorhersage-Karte** auf der Startseite: Wetter für fünf Tage und Solarprognose aus Forecast.Solar oder Solcast
  („PV heute 18,5 kWh · noch 4,3 · morgen 24,5 kWh“).
- **Mit der Solar-Visualisierung verzahnt** (falls installiert): leere Energiefelder füllt sie automatisch, und die
  Energie-Seite springt direkt in ihre Ansichten.
- **Ohne Solar-Visualisierung** genügen passende Entitäten: Meldet die Anlage Netz bzw. Speicher in zwei getrennten
  Sensoren (Bezug/Einspeisung, Laden/Entladen), rechnet die Integration sie zu einem Sensor mit Vorzeichen zusammen;
  ohne Verbrauchssensor rechnet sie den Hausverbrauch aus PV, Netz und Speicher (Einstellungen → Energie).

### Heizung, Wallbox und Haushaltsgeräte

- **Heizungskarte** im Heizungsraum, aus Bausteinen: Speicher mit Schichtung und Ladung, Kamin mit Pumpe, Heizkurve
  mit Betriebspunkt und Mischer (passt zur Integration „Heizkurve Fußbodenheizung“, rechnet sonst selbst), Heizkreis
  (Vorlauf, Rücklauf, Spreizung, Heizungspumpe; ohne Heizkurve als eigener Baustein) und „Werte“
  für beliebige Entitäten, z. B. einer Wärmepumpe oder Gastherme. Jeder Baustein lässt sich abschalten.
- **Wallbox** in der Einfahrt: Ladeleistung, Ladestand, Reichweite, Lademodus und Ziel (EVCC, go-e, Easee, KEBA,
  openWB, OCPP und andere, erkannt über die Integration), dazu „Günstig laden“ und was das Laden gerade kostet.
- **„Fertig“-Meldungen für Haushaltsgeräte:** Waschmaschine, Trockner und Spülmaschine werden über die Leistung oder
  einen Programmstatus erkannt. Die Karte „Geräte“ zeigt Laufzeit, Restzeit, Energie und Kosten je Durchgang (mit
  Anteil eigenem Strom), „Waschmaschine fertig“ kommt auch per Push, und ein Tipp nennt die beste Startzeit nach
  PV-Überschuss, Tarif oder Solarprognose. Sensor `sensor.haus_geraete` für eigene Automationen.

### Wetter und Beschattung

- **Vorhersage** für fünf Tage auf der Seite Beschattung, „morgen“ in der Kopfzeile und im Bildschirmschoner.
- **Beschattungshinweise** wie „Morgen 30 °C: Südrollos bis 10:30 schließen“ aus Vorhersage, Sonnenstand am
  Standort und Ausrichtung der Fenster. Geschaltet wird nur auf Tippen, mit Rückfrage.
- **Wetterwarnungen:** Unwetter vom Deutschen Wetterdienst (Integration „DWD Weather Warnings“), „Regen kommt“ bei
  offenen Fenstern und Türen und „Sturm“ bei ausgefahrener Markise, im Alarmmanager, in Kopfzeile, Schoner, am
  Wanddisplay und per Push; Sensor `sensor.haus_wetter`.

### Sicherheit und Alarme

- **Alarmmanager:** feste Warnregeln (Fenster und Türen, Fenster offen beim Heizen, Melder, Schlösser, Garagentor,
  Batterien, nicht erreichbare Geräte, Bewegung bei Abwesenheit, Alarmanlage, Schimmelrisiko, Luftqualität, Kühlgerät zu warm,
  Frostgefahr, Hitze im Raum, Briefkasten, Wetter, Haushaltsgeräte, Dauerfluss nachts, Grundlast, PV-Ertrag) und eigene Regeln. Die Sensoren der festen Regeln lassen sich abwählen und ergänzen. Dazu Leitstelle, Quittieren,
  Stummschalten, Protokoll, Fehlalarm-Auswertung und Push-Meldungen mit Aktionsknöpfen über die Companion-App.
- **Leck-Warnung „Dauerfluss nachts“:** läuft im Nachtfenster (Standard 0–5 Uhr) mindestens 30 Minuten am Stück
  Wasser (Zählerstand steigt mindestens alle 5 Minuten bzw. Durchfluss über 0), gibt es eine Warnung. Mit
  eingestelltem Hauptventil bieten Dauerfluss und ausgelöste Wassermelder im Alarmmanager „Hauptventil schließen“
  an, immer mit Rückfrage und nie automatisch.
- **Temperatur-Warnungen:** Kühlschrank über 8 °C bzw. Gefriergerät über −12 °C (Fühler nach Namen oder Label „Haus
  Kühlgerät“), Frostgefahr unter 3 °C in Garage, Keller, Gartenhaus und Ähnlichem (oder Label „Haus Frost“) und Hitze
  über 28 °C in Innenräumen (Hinweis, nur Zuhause), jeweils erst nach 30 Minuten; Grenzen in den Einstellungen unter „Warnungen“.
- **Briefkasten „Post ist da“:** Öffnet der Kontakt am Briefkasten (Name oder Label „Haus Briefkasten“), zeigen
  Kopfzeile und Bildschirmschoner „Post ist da · 10:42“, dazu ein Hinweis (Push, Popup am Display). Weg ist er nach
  Tippen auf den Knopf in der Kopfzeile, beim Öffnen einer Entnahmeklappe (Name mit Entnahme oder Tür) oder am
  nächsten Tag.
- **Push-Meldungen je Person:** Handys werden über die Companion-App den Personen zugeordnet (änderbar). Je Person
  einstellbar: Stufen, „nur wenn zuhause“ bzw. „nur wenn unterwegs“, Themen und eine Ruhezeit (Uhrzeit oder solange
  der Hausmodus „Nacht“ ist), in der Warnungen und Hinweise lautlos ankommen. Alarme kommen immer laut, Eskalation
  an alle. Dienste ohne Person (z. B. Telegram) als weitere Empfänger.
- **Heimkommen:** erkennt aus dem GPS-Standort, wer nach Hause kommt (optional mit Fahrzeit-Sensor, z. B. Waze),
  zeigt „10′“ am Personenbild, im Schoner und als Popup am Wanddisplay. Vor der Ankunft auf Wunsch eine leise
  Meldung an alle, die zuhause sind, und je Person Szenen, Licht oder Lüftung, standardmäßig nur bei leerem Haus.
  Alarmanlage und Schloss werden nie automatisch geschaltet.
- **Eskalation und Aktionen:** KNX-Telegramm, Schalter, Sirene, Durchsage (Sonos) oder Skript, jeweils mit
  Zurücksetzen.
- **Hausmodus** Zuhause, Nacht, Abwesend, Urlaub: Automatik nach Personen und Uhrzeit, Kopplung mit Alarmo, Regeln je
  Modus; Entität `select.hausmodus`.
- **Gute-Nacht- und Verlassen-Check:** „Gute Nacht“ und „Ich gehe“ zeigen, was noch offen ist (Garage und Tore,
  Fenster und Türen, Schlösser, Geräte wie Herd oder Bügeleisen, Licht, beim Gehen auch laufende Medien). Jede Zeile
  hat ihren Knopf, „Alles schließen“ erledigt alles auf einmal; umgeschaltet wird erst nach Bestätigung.
- **Anwesenheits-Simulation** im Urlaub: Lichter und Rollos schalten nach dem Muster eines echten Tages der letzten
  Wochen, leicht zufällig verschoben, und hören bei der Rückkehr sofort auf.
- **PIN für heikle Aktionen:** Tür öffnen, Alarm aus, Abwesend und Urlaub nur mit PIN, an Wandpanels und
  Wanddisplays oder überall. Die PIN bleibt in Home Assistant.
- **Klingel-Overlay** mit Kamera, Live-Bild und Türöffner (Schalter, Taste oder Schloss).
- **Kameras (UniFi Protect oder beliebige):** Karte „Kameras“ auf der Seite Sicherheit mit den Kamera-Kacheln und wie viele
  Kameras erreichbar sind. Ist die Integration [Protect Visualisierung](https://github.com/T-abr/ha-kamera-protect)
  installiert, zeigt die Karte die letzten Erkennungen (Person, Fahrzeug, Tier, Paket) und springt auf deren Seiten
  Live und Ereignisse, je Kamera direkt; ebenso das Klingel-Fenster (auf die Klingelkamera) und die Zeitleiste. Die
  Navigation hat den Eintrag „Kameras“ wie „Solar“, die Seite Sicherheit einen Knopf „Kameras“ im Kopf. Warnregel „Kameras“: Kamera länger als 5 Minuten offline, alle
  Kameras weg (eine Meldung „Protect nicht erreichbar“), Festplatte der Konsole meldet einen Fehler. Auf Wunsch
  schalten Abwesend und Urlaub den Privatsphäre-Modus gewählter Kameras aus und zurück zu Hause wieder ein.
  **Ohne Protect** nutzt die Visualisierung jede Kamera (`camera.*`) in einem Raum: Status und Warnregel (offline =
  „nicht verfügbar“, alle weg = „Kameras nicht erreichbar“), Hausmodus-Kopplung mit einem Privatsphäre-Schalter je
  Kamera (am Gerät erkannt oder in den Einstellungen gewählt, an = Privatsphäre) und Bewegungsmelder am Gerät der Kamera
  als Erkennungen in Zeitleiste und Wanddisplay. Festplatte, Person/Tier/Paket und Sprünge gibt es nur mit Protect.
- **Zeitleiste „Was war los?“** auf der Seite Sicherheit: Türen und Schlösser, Klingeln mit Standbild, Bewegung,
  Erkennungen der Kameras, Hausmodus und Alarme der letzten 1–14 Tage, nach Tag gruppiert und filterbar. Klingel-Standbilder bleiben 7 Tage
  (`/config/haus_visualisierung/klingel`, abschaltbar unter Einstellungen → Klingel).

### Alltag: Termine, Kalender, Wartung, Automationen

- **Müllabfuhr und Termine:** „Morgen: Gelbe Tonne“ in der Kopfzeile und im Bildschirmschoner, am Vorabend
  hervorgehoben, dazu Termine von heute und morgen; aus Kalendern in Home Assistant (z. B. Waste Collection Schedule).
- **Familienkalender:** Seite „Kalender“ als Monatsraster mit mehrtägigen Terminen als Balken und allen Terminen des
  gewählten Tages daneben, Farbe und Name je Kalender (z. B. ein iCloud-Kalender je Familienmitglied), Müllabfuhr mit
  Tonnenfarbe. Apple-Kalender einbinden: siehe [Kalender](#kalender).
- **Einkaufsliste und Pinnwand:** Seite „Listen“ aus den To-do-Listen von Home Assistant (z. B. Integration
  „Einkaufsliste“ oder „Lokale To-do-Liste“, auch Bring!, Todoist, Google Tasks). Je Liste wählbar: Einkauf zum Abhaken
  mit „Zuletzt gekauft“ als Vorschlägen, Pinnwand als Zettel oder Liste zum Abhaken; ohne Einstellung nach dem Namen.
  Dazu die Karte „Einkauf“ auf der Übersicht, „Einkauf 3“ in der Kopfzeile und die offenen Einkäufe im Bildschirmschoner.
- **Wartungsplaner:** wiederkehrende Aufgaben (Filter, Rauchmelder, Kaminkehrer, Heizungswartung …) mit Intervall
  und Fälligkeit auf der Seite „Pflege“ (oben Wartung, darunter alle Batterien nach Ladestand; die Zahl an der
  Navigation zählt fällige Aufgaben und kritische Batterien; alte Adressen `/wartung` und `/batterien` führen dorthin),
  „Erledigt“ für alle Benutzer, fällige Aufgaben als Hinweis in den Meldungen.
  Fällig nach Zeit, nach Betriebsstunden (Stundenzähler) oder nach dem, was zuerst eintritt; der Filter der
  Lüftung CW300 erscheint automatisch als Aufgabe, „Erledigt“ setzt seine Laufzeit an der Lüftung zurück.
  Batteriewechsel quittiert man bei den Batterien („Gewechselt“), die Wartung listet sie je Gerät mit Laufzeit.
- **Automationen** (nur für Administratoren): alle Automationen von Home Assistant mit Bereich, Beschreibung und
  „zuletzt ausgelöst“, Suche und Schalter zum Aktivieren. Einfache Automationen (ein Auslöser: Uhrzeit, Sonne oder
  Zustand; eine Aktion: schalten, Szene, Benachrichtigung) direkt anlegen, alles andere im Editor von Home Assistant.

### Wandpanels und Displays

- **Wandpanel-Modus** je Gerät (auch per `?wandpanel=1`): Vollbild ohne Seitenleiste, automatische Rückkehr zur
  Startseite; Klingel, Alarme und Bewegung wecken auf. Bei einem neuen Alarm springt das Wandpanel auf den Grundriss und
  hebt den Raum hervor, bis jemand quittiert (abschaltbar: „Bei Alarm Grundriss zeigen“). Nach einem Neustart oder Update von Home Assistant verbindet
  sich das Wandpanel von selbst wieder: Es fragt mit wachsendem Abstand (5 s bis 60 s) nach, ob Home Assistant wieder
  antwortet, und lädt erst dann neu, wenn es sich nicht binnen 30 s von selbst verbunden hat (so landet der Browser
  nicht auf seiner Fehlerseite). Eine neue Version der Integration lädt es ebenfalls von selbst.
- **Große Schrift** fürs Wandpanel (Einstellungen → Wandpanel, auch je Gerät): Seiten etwa 15 % größer zum Ablesen aus
  der Entfernung.
- **Bildschirmschoner** mit Uhr, Wetter, Hausmodus, Meldungen, Müllabfuhr und Haushaltsgeräten (Elemente,
  Innentemperatur, Uhrgröße und Nachtzeit einstellbar, gilt auch für die Wanddisplays).
- **Fotos im Bildschirmschoner** aus Apple Fotos: geteiltes iCloud-Album mit „Öffentliche Website“, Link unter
  Einstellungen → Geräte → Wandpanel (oder im Assistenten). Die Integration holt die Bilder alle 6 Stunden und
  speichert sie unter `/config/haus_visualisierung/fotos`, höchstens 1920 px an der langen Kante (größere werden
  verkleinert); Querformat läuft als Vollbild mit langsamem Zoom, Hochformat im Rahmen vor weichgezeichnetem
  Hintergrund. Nachts keine Fotos. Die Beschriftung zeigt Titel, Aufnahmeort und Datum: Den Ortsnamen zu den
  GPS-Daten des Fotos holt die Integration einmal je Ort bei OpenStreetMap (Nominatim); nur wenn das Foto einen Ort
  enthält (beim Teilen „Ort einschließen“).
- **Echo-Modus** für einen Amazon Echo Show im Browser Silk (dort von selbst an, sonst Schalter in den Einstellungen
  oder `?echo=1`): hält das Panel offen und lädt bei Hängern neu, siehe
  [Echo Show als Wandpanel](#echo-show-als-wandpanel).
- **Verbundene Geräte** (Einstellungen → Geräte): alle Browser, die die Visualisierung geöffnet haben
  (iPad, Wandpanel, Echo Show, Handy), und die Wanddisplays mit „verbunden“ bzw. „zuletzt gesehen“. Der Admin legt je
  Gerät Name, Rolle (normal, Wandpanel, Echo Show), Startseite, Standard-Dashboard und abweichende Wandpanel-Zeiten
  fest, lädt es neu oder entfernt es. Das Gerät übernimmt das sofort, auch ohne eigenen Admin-Zugang; die Vorgabe
  gewinnt gegen die Wahl am Gerät und `?wandpanel=` / `?echo=`. Die Geräte-ID merkt sich der Browser: Löscht er seine
  Daten, erscheint er neu (Safari und Companion-App auf demselben iPad sind zwei Geräte). Neue Geräte erscheinen von
  selbst, entfernt werden sie nur von Hand.
- **Akku-Schonladen** für Wandpanels mit Akku, z. B. ein iPad (je Gerät unter „Verbundene Geräte“ → Bearbeiten):
  unter „Laden ab“ (Vorgabe 20 %) schaltet die Integration die Steckdose am Netzteil ein, ab „Laden bis“ (Vorgabe
  80 %) aus. Den Akkustand liefert die Home-Assistant-App auf dem Gerät (`sensor.<gerät>_battery_level`, Safari meldet
  keinen). Ohne Sensor oder unter 10 % wird immer geladen; lädt das Gerät trotz eingeschalteter Steckdose 30 Minuten
  nicht, erscheint eine Warnung. Die Steuerung läuft in Home Assistant, auch wenn am Panel nichts geöffnet ist.
- **Eigene Wanddisplays** (z. B. 4-Zoll-ESP32-S3 mit ESPHome): Das Display ist ein Client der Visualisierung, Seiten
  und Kacheln stehen in Einstellungen → Geräte → Wanddisplays. Einrichten ohne Handarbeit: Firmware aus dem Browser
  flashen (Chrome/Edge über HTTPS), WLAN per Improv, Gerät übernehmen und zuordnen, Firmware-Updates über das Netz
  (Update-Entität je Display). Die Firmware lädt Home Assistant selbst aus den GitHub-Releases von ha-haus-display (alle
  6 Stunden und per Knopf „Nach Firmware suchen“), prüft Version, Protokoll und Prüfsummen und hält die zuletzt
  geladene für den Fall ohne Internet bereit. Die Inhalte kommen fertig gerechnet per Push
  ans Gerät; neue Alarme füllen den Bildschirm rot, mit „Quittieren“ und „1 h stumm“ am Gerät, die PIN fragt ein
  Tastenfeld ab. Je Display lassen sich ein Raum (eigene Seite mit Klima, CO₂-Ampel, Hausmodus, Szenen, Licht und Rollos des Bereichs), ein
  Bewegungsmelder zum Aufwecken und Popups für kurze Meldungen („Waschmaschine fertig“, „Person an der Tür“) einstellen.
  Kacheln der Startseite auch für Heizung, Lüftung, Wasser und Kameras; eine Seite „Heute“ zeigt Wetter, Müll und Termine von heute und morgen in
  den Farben der Kalender, eine Seite „Wetter“ Temperatur, Regen und PV-Prognose der nächsten 12 Stunden, die Seite
  „Haus“ unter den Meldungen „Was war los?“ (Klingel, Türen, Kamera-Erkennungen, Alarme), eine Seite „Einkauf“ die
  offenen Einträge der Einkaufsliste zum Abhaken. Fast alles am Display ist antippbar und öffnet eine Detailansicht mit
  Statistik: Verlauf der letzten 24 Stunden von PV, Netz, Akku, Haus, Raumtemperatur, Speicher, Wasser und
  Sensor-Kacheln, Strompreis der nächsten 24 Stunden, Rückblick der letzten 14 Tage mit Monat gegen Vormonat, Wetter
  der nächsten Tage und PV-Prognose für morgen, dazu Meldungen mit „Quittieren“, Termine mit Ort und Notiz. Die Werte
  holt die Integration erst beim Antippen aus der Langzeitstatistik. Firmware: [ha-haus-display](https://github.com/T-abr/ha-haus-display), Schnittstelle:
  [DISPLAY_PROTOKOLL.md](DISPLAY_PROTOKOLL.md) (Protokoll 1; Push und Einrichten ab 1.13.0 mit Firmware 0.2.0, PIN-Tastenfeld
  ab Firmware 0.7.0, Alarm-Vollbild ab 0.8.0, Wecken bei Bewegung und Popups ab 0.9.0, Seite „Termine“ ab 0.10.0, Seite „Wetter“ und „Was war los?“ ab 0.11.0, „Heute“ mit Wetterzeile, CO₂-Ampel auf der Raumseite und Klima-Seite, Detailansicht und Seite „Einkauf“ ab 0.12.0).

### Einstellungen und Pflege

- **Einrichtungsassistent** beim ersten Öffnen und jederzeit über Einstellungen → Assistent (siehe
  [Erste Einrichtung](#erste-einrichtung)).
- **Einstellungen im Panel** mit Seitenleiste: acht Bereiche (Haus, Sicherheit, Benachrichtigen, Energie, Haustechnik,
  Geräte & Displays, Darstellung, System); nur der aktuelle Bereich ist mit seinen Abschnitten ausgeklappt. Rechts steht
  immer nur der gewählte Abschnitt, am Handy erst die Liste, dann der Abschnitt. Sortieren per Ziehen. Jede
  Einstellung gibt es nur an einer Stelle; Erklärungen stehen hinter dem Symbol ⓘ (Tippen zeigt sie, am Computer
  auch als Tooltip). Was nur ein Gerät betrifft (Rolle, Startseite, Beim Öffnen, Schoner-Zeiten), steht beim Gerät.
- **Einrichtungs-Check und Sicherungen** (Bereich „System“): Einrichtungs-Check (gelöschte Entitäten, Räume ohne Fühler, Rollos ohne Ausrichtung …) und
  Sicherungen der Einstellungen, automatisch vor Updates und täglich vor dem Speichern; wiederherstellen, als Datei
  herunterladen und einspielen.
- **Als Standard-Dashboard** (Einstellungen → Darstellung & System → „Beim Öffnen von Home Assistant“): Home Assistant
  öffnet statt der Übersicht die Visualisierung, für den eigenen Benutzer oder für alle; nur für ein Gerät unter
  Einstellungen → Geräte → Verbundene Geräte → Bearbeiten.

### Für Automationen und eigene Dashboards

Die Entitäten (außer Szenen und Firmware-Updates) gehören zum Gerät „Haus Visualisierung“.

| Art | Name | Inhalt |
| --- | --- | --- |
| Entität | `select.hausmodus` | Hausmodus lesen und setzen |
| Entität | `sensor.haus_alarme_aktiv` | Zahl der aktiven Alarme |
| Entität | `sensor.haus_wetter` | Wetterwarnungen (Anzahl, Regen, Wind als Attribute) |
| Entität | `sensor.haus_geraete` | Fertige Haushaltsgeräte, Einzelheiten im Attribut `geraete` |
| Entität | `sensor.haus_netzleistung`, `sensor.haus_speicherleistung`, `sensor.haus_hausverbrauch` | Nur wenn eingestellt: Netz und Speicher aus getrennten Sensoren, berechneter Hausverbrauch (W) |
| Entität | `binary_sensor.haus_post` | Post ist da (seit, Melder als Attribute) |
| Entität | `binary_sensor.haus_anwesenheitssimulation` | Anwesenheits-Simulation läuft |
| Entität | `binary_sensor.haus_wartung_faellig` | Wartungsaufgabe fällig (Aufgaben als Attribut) |
| Entität | `binary_sensor.haus_pv_stoerung` | PV liefert nichts oder Ertrag zu niedrig (nur mit Regel „PV-Ertrag“) |
| Entität | `sensor.haus_heimkommen_<person>` | Nur mit Heimkommen: Minuten bis zur Ankunft, sonst unbekannt (Ankunft, Entfernung als Attribute) |
| Entität | `sensor.haus_luft_<bereich>` | Luftqualität je Raum mit CO₂-Fühler: `gut`, `mittel`, `schlecht` (CO₂ als Attribut) |
| Entität | `sensor.haus_grundlast` | Grundlast der letzten Nacht (W) |
| Entität | `sensor.haus_pv_ertrag` | PV-Ertrag heute in % der Prognose bis jetzt |
| Entität | `button.haus_post_geleert`, `button.haus_alarme_quittieren` | „Post ist da“ zurücksetzen bzw. alle Meldungen quittieren |
| Entität | `scene.haus_…` | Szenen je Raum |
| Entität | `sensor.haus_display_<kennung>`, Update-Entität | Inhalte und Firmware je Wanddisplay (Sensor unter „Diagnose“) |
| Dienst | `haus_visualisierung.display_tap` | Tipps vom Wanddisplay (Check, Hausmodus, Kacheln, Geräte quittieren) |
| Ereignis | `haus_visualisierung_alarm` | Änderung eines Alarms (Art, Titel, Stufe, Status) |
| Ereignis | `haus_visualisierung_modus` | Wechsel des Hausmodus |
| Karte | `custom:haus-raum-card`, `custom:haus-hausschnitt-card` | Raum bzw. Hausschnitt in eigenen Dashboards |

## Kalender

### Apple-Kalender (iCloud) einbinden

Die Visualisierung liest Kalender-Entitäten (`calendar.*`). Für den Apple-Kalender:

1. Auf [appleid.apple.com](https://appleid.apple.com) → Anmelden und Sicherheit → App-spezifische Passwörter ein
   Passwort erzeugen (z. B. „Home Assistant“).
2. In Home Assistant: Einstellungen → Geräte & Dienste → Integration hinzufügen → „CalDAV“. URL
   `https://caldav.icloud.com`, Benutzername = Apple-ID (E-Mail), Passwort = das app-spezifische Passwort,
   SSL prüfen an. Jeder iCloud-Kalender (auch geteilte Familienkalender) wird eine eigene Entität.
3. In der Visualisierung: Einstellungen → Darstellung & System → Müllabfuhr und Termine, die Kalender auf „Termine“ stellen
   und je Kalender Farbe und Namen wählen. Danach erscheint im Menü die Seite „Kalender“.

Die CalDAV-Integration fragt iCloud etwa alle 15 Minuten ab; neue Termine erscheinen also mit etwas Verzögerung.

## Echo Show als Wandpanel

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

## Fehler melden

Fehler bitte als [Issue](https://github.com/T-abr/ha-haus-visualisierung/issues) melden und die Diagnose anhängen:
Einstellungen → Geräte & Dienste → Haus Visualisierung → ⋮ → „Diagnose herunterladen“. Sie enthält die Versionen von
Backend und Frontend, die Einstellungen, die Wanddisplays samt Firmware, die verbundenen Geräte und den Stand der
Meldungen. PIN, Code der Alarmanlage, Link des iCloud-Albums und Benutzernamen sind darin geschwärzt, Entitäten-IDs
bleiben (vor dem Hochladen kurz durchsehen).

## Verwandte Projekte

- [ha-haus-display](https://github.com/T-abr/ha-haus-display): Firmware (ESPHome) für die Wanddisplays.
- [ha-solar-visualisierung](https://github.com/T-abr/ha-solar-visualisierung): eigene Visualisierung der
  PV-Anlage; ist sie installiert, übernimmt die Haus Visualisierung ihre Sensoren und bettet ihre Ansichten ein.
- [ha_CW300_L-ftung](https://github.com/T-abr/ha_CW300_L-ftung): Integration für die Lüftungsanlage CW300 über KNX;
  ist sie installiert, zeigt die Klimaseite eine Lüftungskarte, und der Alarmmanager meldet Störung und Filterwechsel.
- [ha-kamera-protect](https://github.com/T-abr/ha-kamera-protect): Protect Visualisierung (Panel `/protect` für
  UniFi-Protect-Kameras); ist sie installiert, springen Karte „Kameras“, Klingel und Zeitleiste direkt auf ihre Seiten.

## Entwicklung

- Handbuch: [Handbuch Haus Visualisierung](https://claude.ai/artifact/Y8YKJpYyLXGMfZcZ6wB1Wo) (Claude-Dokument); Änderungen: `CHANGELOG.md`;
  Performance: `PERFORMANCE.md`.
- CHANGELOG: Jeder Pull Request legt seinen Eintrag als Datei in `changelog.d/` ab (Aufbau: `changelog.d/README.md`),
  so gibt es beim Mergen keine Konflikte. Vorschau des nächsten Versionsabschnitts: `python3 scripts/changelog.py`.
- Tests: `pytest` (Backend in echter HA-Instanz), `python3 tests/interact.py` (Bedienung im Browser),
  `python3 tests/perf/measure.py` (Performance). Abhängigkeiten: `pip install -r tests/requirements.txt`.
  Die Browser-Prüfungen laden direkt `custom_components/haus_visualisierung/frontend/haus-visualisierung.js`
  und die Module daneben (über `tests/harness_server.py`), eine Kopie im Harness gibt es nicht.
- Nur geänderte Teile prüfen (während der Entwicklung): `python3 tests/changed.py` vergleicht mit `main`
  (inkl. nicht committeter und neuer Dateien) und führt nur die passenden Gruppen der Bedienprüfungen aus,
  dazu `pytest`, wenn Python-Code oder Frontend betroffen ist. `--zeigen` zeigt nur die Auswahl.
  Gruppen gezielt: `python3 tests/interact.py klima energie`, Übersicht: `python3 tests/interact.py --liste`.
  Welche Datei welche Gruppen auslöst, steht in `GRUPPEN_FUER` in `tests/changed.py`; gemeinsam genutzte Module,
  das Harness und neue, dort nicht eingetragene Frontend-Dateien lösen alle Gruppen aus. Die CI prüft immer alles.
- Frontend: `frontend/haus-visualisierung.js` ist nur der Einstiegspunkt; der Code steckt in ES-Modulen unter
  `frontend/modules/` (ohne Build-Schritt). Das Panel setzt sich aus `panel.js` und den Teilen `panel-*.js` zusammen.
  Die Versionsnummer des Frontends steht in `frontend/modules/version.js`.
- CI: GitHub Actions (`.github/workflows/tests.yml`) prüft bei jedem Pull Request und Push auf `main`
  die Versionen, die Backend-Tests und die Bedienprüfungen.
- Version setzen: `python3 scripts/bump_version.py patch|minor|major`, ZIP bauen: `python3 scripts/build_zip.py`.
- Release: Nach dem Merge auf GitHub → Actions → „Release“ → „Run workflow“, Eingabe `sprung` (patch/minor/major).
  Der Workflow setzt die neue Version mit `bump_version.py --immer` (Einträge aus `changelog.d/` → neuer
  CHANGELOG-Abschnitt, die Dateien werden gelöscht), bringt sie über einen eigenen, sofort gemergten Pull Request auf `main` (das Ruleset nimmt nur Pull
  Requests an), legt den Tag `v<Version>` an, baut das ZIP und veröffentlicht das Release mit dem CHANGELOG-Abschnitt.
  Einmalig nötig: Settings → Actions → General → Workflow permissions → „Allow GitHub Actions to create and approve
  pull requests“. `sprung: keiner` übernimmt die Version aus `manifest.json`; ein von Hand gepushter Tag `vX.Y.Z`
  (muss zur Version passen) startet ihn ebenfalls.
