# Funktionen im Einzelnen

[← zurück zur Übersicht](../README.md)

Alles, was die Haus Visualisierung kann, nach Themen. Die Kurzfassung steht im [README](../README.md#auf-einen-blick).

## Übersicht und Bedienung

- **Übersicht** in fünf Varianten: Hausschnitt, Cockpit, Etagen-Spalten, Aktiv-Fokus und Grundriss. Ohne Wahl erscheint am
  Desktop das Cockpit, am Handy der Aktiv-Fokus. Darstellung Kompakt oder Komfort, vier Kopfzeilen zur Auswahl. Am Handy ist die Kopfzeile „Kompakt“ zweizeilig: Glocke, Hausmodus und Wetter neben der Uhr,
  darunter die Badges in einem Raster mit vier Feldern (Warnungen vorne, Personen am Ende; „Fenster zu“ und „nicht erreichbar“
  ausgeblendet). Ohne Meldung wird die Glocke zum grünen Schild statt der Karte „Alles in Ordnung“.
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
  Die Seite „Alarme“ steht in der Leiste (am Handy unter „Mehr“) und auf allen Geräten zusätzlich als **Glocke** mit Zähler oben rechts (Kopfzeile der Übersicht, Raumkopf, sonst
  über dem Seitentitel). Auf dem Handy stehen unten 4 bis 8 feste Seiten mit großen, beschrifteten Knöpfen (Standard:
  Übersicht, Licht, Klima, Sicherheit), alle übrigen Seiten, Verknüpfungen und die Einstellungen öffnet „Mehr“ als
  Kacheln. Anzahl und Seiten je Platz: Einstellungen → Darstellung → „Navigation auf dem Handy“.
  Am **Wandpanel** bleibt die Leiste links, zeigt aber nur 4 bis 8 eigene feste Seiten (Standard: Übersicht, Licht,
  Klima, Sicherheit, Energie, Musik), darunter „Mehr“ (übrige Seiten, Schnellzugriff und Einstellungen als Kacheln rechts
  neben der Leiste) und unten „Ruhe“; im Hochformat steht dieselbe Auswahl unten wie am Handy. Einstellen:
  Einstellungen → Darstellung → „Navigation am Wandpanel“ (gilt für alle Geräte im Wandpanel-Modus).
- **Sprünge in den Fachseiten:** Energie hat Knöpfe zu Solar, Klima zu Heizung und Lüftung, Sicherheit zu Kameras
  (jeweils nur, wenn das Panel installiert ist).
- **Lesbar und barrierearm:** Schrift mindestens 12 px, kräftigerer Kontrast für Nebentexte, sichtbarer Fokusrahmen
  bei Tastaturbedienung (Raumkacheln und Kacheln per Tab erreichbar, Enter/Leertaste schaltet), Beschriftungen für
  Screenreader an allen Symbolknöpfen; mit „Bewegung reduzieren“ im System laufen keine Animationen.
- **Eingebettete Panels** (z. B. Solar, Protect, eigene Dashboards) mit fester Navigation und Haus-Farben.
  Verknüpfungen auf Panels, die nicht installiert sind, blendet das Menü aus. Solar, Solarthermie (Eintrag „Heizung“), Kameras (Protect
  Visualisierung) und Lüftung (CW300) stehen fest im Menü, sobald ihr Panel installiert ist; ein eigener Link aufs selbe Panel ersetzt den Eintrag.
  Beim Anlegen einer Verknüpfung (Einstellungen → Haus → Verknüpfungen) bietet das Pfad-Feld alle Seiten der
  Home-Assistant-Seitenleiste zur Auswahl an; eine gewählte Seite füllt leeren Titel und Symbol.

## Räume und Sammelseiten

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
  **Maße des Hauses:** Werkzeug „Maße“: eine Wand antippen oder eine Linie ziehen und ihre Länge eintragen, dazu die Raumhöhe je
  Etage (sonst 2,50 m). Andere Etagen übernehmen den Maßstab über die Außenmauern; zur Kontrolle stehen die Maße jeder Etage
  darunter. Werkzeug „Fenster“: Fenster, Terrassentüren, Haustür und Garagentor mit Breite, Höhe und Brüstung auf die
  Außenwände setzen, Vorschläge kommen aus den platzierten Fensterkontakten. Die Angaben sind die Grundlage für den
  Hausbaukasten (eigenes 3D-Haus).
  Editor: Einstellungen → Haus → Grundriss; die Bilder liegen unter `/config/haus_visualisierung/grundriss/`.
  Erweiterungen, jede dort einzeln abschaltbar: Außenbereiche (Bereiche der Außen-Etage schraffiert auf dem Plan, PV,
  Speicher und Wallbox als Symbole mit Leistung), Verbrauch je Raum und Energiefluss von PV/Speicher zu Räumen über 100 W,
  Tagesspanne der letzten 24 h statt der Abweichung (Knopf „Spanne“), langer Tipp auf einen Raum mit seinen Szenen und
  „Licht aus“, Knopf „Alles aus“ je Etage, Bewegungsspur der letzten 15 Minuten (von Melder zu Melder durch die
  Türen, beim Etagenwechsel über die Treppe mit „↑ OG“/„von EG“; Werkzeug „Türen“ im Editor, bei SVG-Plänen erkannt
  und vorgeschlagen) und eine gestapelte 3D-Ansicht aller
  Etagen am breiten Monitor (dort Standard), auf Wunsch mit Dach (Sattel-, Walm-, Pult- oder Flachdach, Stil Glasdach oder Bauplan, Knopf „Dach“) und der PV-Anlage darauf
  (Module je String der Solar-Visualisierung auf der passenden Dachfläche, leuchten nach aktueller Leistung; ohne sie
  bis zu vier eigene Strings mit Sensor, kWp und Dachfläche). Ein in den Einstellungen gewählter Raum liegt als
  Dachboden im Dach (Fläche = Grundfläche des Dachs, mit Temperatur, Licht, Fenstern und Warnungen; Tipp öffnet den Raum);
  eine Etage, auf der nur er gezeichnet ist, erscheint dann nicht mehr gesondert.
  **Saugroboter im Grundriss:** Der Sauger lässt sich wie PV, Speicher und Wallbox frei platzieren (Editor-Werkzeug
  „Geräte“, Gruppe „Ohne Raum“), z. B. an der Station. Das Symbol leuchtet, solange er fährt (mit Akkustand), wird bei
  einer Störung rot und öffnet beim Tippen „Räume saugen“. Dazu kommt die Karte des Saugers (Bild-Entität, z. B. von
  Roborock, mit Wänden, gefahrenem Weg und Roboter, live von der Integration gezeichnet) als Ebene über einer Etage: im
  Editor-Werkzeug „Saugerkarte“ Karte wählen, durch Ziehen verschieben, Größe, Drehung und Deckkraft per Regler, bis
  Wände und Räume übereinander liegen (Schalter „Karte des Saugroboters“). Was die Karte zeigt (Weg, Roboter, Räume,
  Hintergrund), stellt man in den Optionen der Saugroboter-Integration ein. In der Zeitreise ist sie ausgeblendet.

- **Raumseiten** mit Szenen, Werten (Sensoren, Kontakte, Melder) und allen Geräten des Raums, dazu Temperatur- und
  Feuchteverlauf der letzten 24 Stunden.
- **Sammelseiten** Licht, Beschattung, Klima und Sicherheit, nach Etagen und Räumen gruppiert, mit
  „Alle aus“, „Etage aus“ und „Auf/Zu“.
- **Szenen je Raum:** Stimmungen wie Kino oder Essen im Panel anlegen (Lichter mit Helligkeit und Farbe, Rollos mit
  Position, Schalter; Vorlage aus dem aktuellen Zustand) und auf der Raumseite oder im Schnellzugriff mit einem Tipp
  schalten. Jede Szene ist eine Entität `scene.haus_…` im Raum, also auch als Kachel am Wanddisplay und in
  Automationen nutzbar.

## Klima und Raumluft

- **Klimaseite** mit Haus-Durchschnitt und Außentemperatur über 24 Stunden, eine Woche, einen Monat oder ein Jahr
  sowie einem Verlauf je Raum, umschaltbar zwischen Temperatur und Feuchte.
  Am Handy ist die Seite in Reiter geteilt: Räume, Verlauf, Luft & Heizung.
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

## Energie, Strompreis und Prognose

- **Energie-Seite:** Energiefluss mit PV, Netz, Speicher, Wallbox und Haus, Autarkie und Eigenverbrauch jetzt und
  heute, Leistung der letzten 24 Stunden, Energie je Tag für Woche und Monat bzw. je Monat fürs Jahr. Ein Tipp aufs
  Dach der Übersicht öffnet die Seite.
  Am Handy gibt es die Reiter Jetzt, Kosten und Rückblick.
- **Mehrere PV-Anlagen und Akkus:** bis zu 3 PV-Anlagen (oben in einer Reihe) und 3 Akkus (rechts untereinander), je mit
  eigenem Knoten, Namen und eigener Linie zum Haus. Kopfzeile, Bilanz, Verlauf, berechneter Hausverbrauch, Wanddisplay
  und Energiewacht rechnen mit der Summe; der Gesamt-Ladestand ist nach Kapazität gewichtet (sonst Mittelwert).
  Einstellungen → Energie → „PV-Anlagen und Akkus“; ohne Eintrag kommen weitere Anlagen automatisch aus derselben
  Quelle wie die erste (mehrere Labels `haus_pv`/`haus_akku_leistung` oder mehrere Quellen im Energie-Dashboard).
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
- **Heizungs-Analyse:** Karte unten auf der Klimaseite für Fußbodenheizung (Vorgabe) oder Heizkörper. Aus den
  Stundenwerten der letzten 30 Tage (Langzeitstatistik der Raumtemperaturen und des Außenfühlers, nur Tage mit Außen
  im Mittel unter 15 °C) je Raum: Abweichung vom Soll tagsüber, Auskühlung in der Heizpause (Einstellungen →
  Haustechnik → Heizung, Standard 22–5 Uhr) und wann der Raum morgens wieder im Ziel ist, dazu die Abweichung des
  Hauses je Außenklasse (unter 0, 0–5, 5–10, über 10 °C). Daraus Empfehlungen: Heizkurve steiler/flacher (mit
  Steilheit der Heizkurve, falls bekannt), Niveau anheben/absenken, Heizpause früher beenden (ggf. nur bei Frost)
  oder früher beginnen und Heizkreise am Verteiler abgleichen. Jede Empfehlung kommt auch als Hinweis; ist er quittiert
  oder „Bis behoben“ stumm, bleibt das gemerkt, auch wenn die Regel zwischendurch wegen des Hausmodus ruht. Die Heizungsart
  (Einstellungen → Haustechnik → Heizung) passt die Trägheit an: Fußbodenheizung zählt den Tag ab 4 Stunden nach der
  Pause und erwartet das Aufheizen in 3 Stunden, Heizkörper ab 2 Stunden und in 1 Stunde. Bei Heizkörpern rechnet das
  Niveau mit 3 statt 2 K Vorlauf je K Raum, Kurven-Tipps erinnern an weit offene Thermostatventile, und der Abgleich
  empfiehlt Thermostatventil bzw. Voreinstellung höher/niedriger statt Durchfluss am Heizkreisverteiler.
- **PV-Ertrag gegen Prognose:** der Ertrag seit Mitternacht neben der Stundenprognose bis jetzt („heute bisher 3,1
  von 8,4 kWh laut Prognose“) in der Vorhersage-Karte. Liegt er deutlich darunter (Standard: unter 60 %, sobald 2 kWh
  erwartet waren) oder liefert die Anlage 30 Minuten lang nichts, obwohl über 500 W erwartet sind, gibt es eine Warnung.
- **Solarprognose mit Erfahrung:** Die Integration merkt sich je Tag Prognose, vorhergesagtes Wetter und echten PV-Ertrag und lernt
  daraus, wie viel der Prognose je nach Wetterlage und Jahreszeit wirklich kommt (ab 5 Tagen; für den Rest des heutigen Tages
  zählt auch der Ertrag bis jetzt). Damit rechnen der Kamin-Hinweis und die Start-Tipps der Haushaltsgeräte; die Vorhersage-Karte
  zeigt den Wert bei mindestens 10 % Abweichung neben der Prognose („morgen 20,0 kWh (eher 12,0)“), im 3D-Haus
  unter „Heute“ als kleine Gegenüberstellung „Prognose / erwartet“ für heute und morgen.
- **Rückblick:** dieser Monat gegen Vormonat und Vorjahresmonat für PV, Verbrauch, Netzbezug, Einspeisung,
  Autarkie, Stromkosten und Bilanz, Wasser und Gas mit Kosten, Gas je Heizgradtag (Heizverbrauch bereinigt nach
  Kälte) sowie Außen- und Innentemperatur und Heizgradtage; Rekorde des Jahres.
- **Jahresrückblick:** das letzte abgeschlossene Jahr bildschirmfüllend in bis zu fünf Kapiteln, im 3D-Haus vor dem eigenen Haus in der
  passenden Jahreszeit. *Das Jahr* (kälteste Nacht, bester Sonnentag, erster Frost, höchster Verbrauch im Advent), *Sonne* (Ertrag, jeder Tag als
  Feld, bester Tag und Monat, Solarwärme), *Strom* (Ersparnis durch die Solaranlage, Tage mit weniger als 0,5 kWh Netzbezug, Selbstversorgung),
  *Wärme* (Tiefst- und Höchstwert je Tag, Frost- und Sommertage, wärmster und kühlster Raum, Heiztage) und *Laden* (Energie, Sonnenanteil und
  Kosten aus evcc, je Auto). Öffnen über den Knopf in der Karte „Rückblick“, im Januar auch über „Hinweise“ auf der Übersicht im 3D-Haus; weiter per
  Tippen, Wischen oder Pfeiltasten. Die Ersparnis vergleicht den Verbrauch zum Strompreis der jeweiligen Stunde mit Netzbezug minus Vergütung;
  Anschaffung und Grundpreis bleiben außen vor. Die Werte kommen aus der Langzeitstatistik. Ist ein Sensor jünger als das Jahr, wird der
  Hausverbrauch davor aus PV, Netz und Akku gerechnet, oder es gelten die Zähler des Energie-Dashboards (Strom und PV). Fehlen trotzdem Tage,
  steht es dabei, und der Vergleich mit dem Vorjahr erscheint nur, wenn beide Jahre fast vollständig sind.
- **Vorhersage-Karte** auf der Startseite: Wetter für fünf Tage und Solarprognose aus Forecast.Solar oder Solcast
  („PV heute 18,5 kWh · noch 4,3 · morgen 24,5 kWh“).
- **Mit der Solar-Visualisierung verzahnt** (falls installiert): leere Energiefelder füllt sie automatisch, und die
  Energie-Seite springt direkt in ihre Ansichten.
- **Ohne Solar-Visualisierung** genügen passende Entitäten: Meldet die Anlage Netz bzw. Speicher in zwei getrennten
  Sensoren (Bezug/Einspeisung, Laden/Entladen), rechnet die Integration sie zu einem Sensor mit Vorzeichen zusammen;
  ohne Verbrauchssensor rechnet sie den Hausverbrauch aus PV, Netz und Speicher (Einstellungen → Energie).

## Heizung, Wallbox und Haushaltsgeräte

- **Heizungskarte** im Heizungsraum, aus Bausteinen: Speicher mit Schichtung und Ladung, Kamin mit Pumpe, Heizkurve
  mit Betriebspunkt und Mischer (passt zur Integration „Heizkurve Fußbodenheizung“, rechnet sonst selbst), Heizkreis
  (Vorlauf, Rücklauf, Spreizung, Heizungspumpe; ohne Heizkurve als eigener Baustein) und „Werte“
  für beliebige Entitäten, z. B. einer Wärmepumpe oder Gastherme. Jeder Baustein lässt sich abschalten.
- **Warmwasser-Reichweite und Kamin-Hinweis** in der Heizungskarte (Übersicht und Heizungsraum): Aus den Speicherfühlern
  wird „etwa 3 Duschen“ (ohne Nachheizen gerechnet, für Rohrschlange oder Frischwasserstation im Speicher).
  Fehlt ein Fühler oben, wird dort mindestens die Temperatur der Nachheizung angenommen und das angezeigt. Mit Kamin steht darunter
  „Vorrat reicht bis morgen Abend“, „Morgen reicht die Sonne“ oder „Kamin lohnt sich heute“. Den Verbrauch samt Heizung
  schätzt die Integration aus der Abkühlung des Speichers der letzten 10 Tage, die Solarwärme aus der an den echten Ertrag angepassten
  Solarstrom-Prognose und dem Verhältnis von Solarwärme zu Solarstrom an ähnlich sonnigen Tagen der letzten 21 Tage (braucht Langzeitstatistik von Speicherfühlern, Solarleistung und
  Solarstrom). Als Vorrat zählt nur Wärme über der Temperatur, ab der die Therme nachheizt. Speichergröße, Liter je Dusche,
  Mindesttemperatur, Nachheizung und Bedarf stehen unter Einstellungen → Haustechnik → Heizung, dort lässt sich auch eine
  Meldung am Nachmittag einschalten (Vorgabe aus).
- **Wallbox** in der Einfahrt: Ladeleistung, Ladestand, Reichweite, Lademodus und Ziel (EVCC, go-e, Easee, KEBA,
  openWB, OCPP und andere, erkannt über die Integration), dazu „Günstig laden“ und was das Laden gerade kostet.
- **Ladeplan der Wallbox** (mit der Integration „evcc☀🚘“): In der Karte Abfahrt und Ziel wählen; evcc regelt das Laden
  weiterhin selbst (Überschuss, günstigste Stunden bis zur Abfahrt), die Visu trägt nur den Plan ein und zeigt die
  voraussichtliche Ladezeit, auch im Verlauf des Strompreises. Kennt evcc das Auto und seinen Ladestand, gilt das Ziel in %,
  sonst in kWh; einen kWh-Plan trägt die Visu erst nach dem Anstecken ein, weil evcc ihn beim Abstecken vergisst. Pläne wirken nur in den Modi
  „Smart“ bzw. „PV“. Der **Wochenplan** (Einstellungen → Energie → Wallbox) trägt immer die nächste Abfahrt ein und ersetzt dabei
  den ersten Plan des Autos in evcc; einzelne Fahrten gehen vor, im Hausmodus „Urlaub“ ruht er. **Meldungen:** Auto ab 20 Uhr vor der Abfahrt nicht angesteckt
  (nur wenn jemand zuhause ist), Ladeziel nicht zu schaffen oder Lademodus „Aus“, Laden fertig.
- **Abfahrten aus dem Kalender** (Einstellungen → Energie → Wallbox): Termine mit Uhrzeit und Ort aus den gewählten Kalendern
  werden zu Abfahrten, Beginn minus Fahrzeit ab zuhause (Integration „Waze Travel Time“; der Ort geht dafür an Waze) minus Puffer.
  Termine in der Nähe, ganztägige und Online-Termine zählen nicht. Wochenplan und Kalender gelten nebeneinander, eingetragen wird die früheste Abfahrt.
- **Auto startklar bei Frost** (Einstellungen → Energie → Wallbox): Ist es 20 Minuten vor einer Abfahrt des Ladeplans draußen kälter
  als 3 °C (beides einstellbar), heizt das Auto am Kabel von selbst vor; sonst kommt eine Meldung mit dem Knopf „Jetzt vorheizen“,
  auch in der Wallbox-Karte. Dafür je Auto (bis zu zwei) die Entität hinterlegen, die das Vorheizen startet (Klima, Schalter, Taste, Skript oder
  Szene), und bei zwei Autos den Namen wie in evcc. Ohne Entität kommt nur der Hinweis. Gilt einmal je Abfahrt und nur, wenn jemand zuhause ist.
- **Hausakku schonen:** Schalter in der Wallbox-Karte für die Entladesperre von evcc: Beim schnellen und geplanten Laden
  kommt kein Strom aus dem Hausakku. Voraussetzung ist, dass evcc den Speicher steuern kann; sonst fehlt der Schalter.
- **Kosten und Sonnenanteil je Monat** in der Wallbox-Karte, für die letzten zwölf Monate, aus den Ladevorgängen von evcc
  (eigener Strom zählt dort mit der entgangenen Einspeisevergütung; eine laufende Ladung kommt nach ihrem Ende dazu).
- **„Fertig“-Meldungen für Haushaltsgeräte:** Waschmaschine, Trockner und Spülmaschine werden über die Leistung oder
  einen Programmstatus erkannt. Die Karte „Geräte“ zeigt Laufzeit, Restzeit, Energie und Kosten je Durchgang (mit
  Anteil eigenem Strom), „Waschmaschine fertig“ kommt auch per Push, und ein Tipp nennt die beste Startzeit nach
  PV-Überschuss, Tarif oder Solarprognose. Sensor `sensor.haus_geraete` für eigene Automationen.
- **Saugroboter** (z. B. Roborock mit Station, jede `vacuum.*`): Karte „Saugroboter“ mit Akku, Station, letzter Reinigung
  und Knöpfen Start/Pause/Station; „Räume saugen“ wählt Räume über `vacuum.clean_area` (Zuordnung Karte ↔ Bereiche im
  HA-Dialog des Saugers). Solange er fährt, melden die **Bewegungsmelder** der gerade gereinigten Räume nur still ins
  Alarmbuch (kein Push, keine Eskalation), dazu die Räume, die über eine Tür im Grundriss direkt angrenzen, der Raum
  der Station mit dem Weg dorthin durch die Türen und eine Nachlaufzeit nach dem Andocken; weitere Nachbarn lassen sich von Hand ergänzen, und unter
  „Immer still beim Saugen“ gewählte Räume (z. B. Treppenhaus) sind während jeder Fahrt still. Meldet der Sauger keinen aktuellen
  Raum (Roborock), gelten alle Räume des Auftrags bzw. der Karte. **Alarmanlage:** Wahlweise schaltet die Visu Alarmo
  beim Saugen von „Abwesend“/„Urlaub“ auf „Benutzerdefiniert“ (dort nur Türen und Fenster) und danach zurück.
  Außerdem: Warnungen bei Störung, Problem der Station und „steht herum“, „Saugen fertig“, Verbrauchsteile in der
  Wartung (mit Zurücksetzen), Saugen bei Abwesenheit im Zeitfenster, Zeichen im Grundriss (Raum, der gereinigt wird,
  platzierbares Symbol und Saugerkarte als Ebene, siehe Grundriss) und an der Raumseite,
  Zeile im Bildschirmschoner, Hinweis am 4"-Display (Tippen = zur Station) und Einträge in der Zeitleiste.

## Wetter und Beschattung

- **Vorhersage** für fünf Tage auf der Seite Beschattung, „morgen“ in der Kopfzeile und im Bildschirmschoner. Regen steht je Tag in einer eigenen Zeile.
- **Beschattungshinweise** wie „Morgen 30 °C: Südrollos bis 10:30 schließen“ aus Vorhersage, Sonnenstand am
  Standort und Ausrichtung der Fenster. Geschaltet wird nur auf Tippen, mit Rückfrage.
- **Wetterwarnungen:** Unwetter vom Deutschen Wetterdienst (Integration „DWD Weather Warnings“), „Regen kommt“ bei
  offenen Fenstern und Türen und „Sturm“ bei ausgefahrener Markise, im Alarmmanager, in Kopfzeile, Schoner, am
  Wanddisplay und per Push; Sensor `sensor.haus_wetter`.

## Sicherheit und Alarme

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
- **Standorte der Personen:** Hausmodus und Alarmanlage hängen an den Personen; die Visu merkt sich darum, wann sich jedes
  Handy zuletzt gemeldet hat. Nach einer Stunde ohne Meldung fordert sie still einen neuen Standort an (Companion-App,
  höchstens stündlich, auf dem iPhone nicht garantiert). Nach 3 Stunden gilt der Standort als veraltet: „?“ am Personenbild,
  einmal die Rückfrage „Bist du zuhause?“ mit zwei Knöpfen (nachts und in der Ruhezeit nur, wenn „Abwesend“ davon abhängt)
  und ein Hinweis im Alarmmanager. Die Antwort gilt, bis sich das Handy wieder meldet, höchstens 12 Stunden, und schaltet die
  Alarmanlage nie unscharf. Vor „Abwesend“ werden veraltete Handys abgefragt, der Hausmodus wartet darauf höchstens
  5 Minuten; ein unbekannter Ort zählt nicht als weg. Sieht ein Router-Tracker die Person zuhause, gilt das als sicher. Grenzen,
  ausgenommene Personen und „Jetzt abfragen“ in den Einstellungen unter Sicherheit.
- **Sanft aufwachen:** Licht, Rollos und Musik gehen je Schlafzimmer langsam an. Wochenplan je Raum, dazu auf Wunsch ein Kalender:
  Liegt der erste Termin früh, wird entsprechend früher geweckt, nie später (nicht vor 4 Uhr; Tage ohne Weckzeit und ganztägige
  Termine zählen nicht). Das Licht wird vor der Weckzeit warm heller, die Rollos öffnen in vier Schritten, frühestens ab
  Sonnenaufgang, die Musik startet leise zur Weckzeit. Die nächste Weckzeit steht auf der Raumseite und ab 14 Stunden vorher auf der
  Übersicht, dort lässt sie sich einmalig ändern oder auslassen. Beim Wecken erscheinen „Bin wach“ (Musik aus, Licht bleibt an) und
  „Noch 10 Minuten“; wer das Licht von Hand ausschaltet, beendet das Wecken. Bei „Abwesend“ und „Urlaub“ wird nicht geweckt, an
  Feiertagen nicht mit der Integration „Arbeitstag“ (Workday). Der Hausmodus bleibt unverändert. Einstellungen → Alltag → Sanft aufwachen.
- **Heimkommen:** erkennt aus dem GPS-Standort, wer nach Hause kommt, und holt die Fahrzeit über die Straße mit
  Live-Verkehr von Waze (Integration „Waze Travel Time“ einmal einrichten; kostenlos, ohne API-Schlüssel; abgefragt
  je Person, die nicht zuhause ist: in Bewegung höchstens alle drei Minuten, am selben Ort alle 15 Minuten). Ohne Waze Schätzung aus Luftlinie und Annäherungstempo,
  ein eigener Fahrzeit-Sensor je Person hat Vorrang. Zeigt „10′“ am Personenbild, im Schoner und als Popup am Wanddisplay. Vor der Ankunft auf Wunsch eine leise
  Meldung an alle, die zuhause sind, und je Person Szenen, Licht oder Lüftung, standardmäßig nur bei leerem Haus.
  Alarmanlage und Schloss werden nie automatisch geschaltet.
- **Eskalation und Aktionen:** KNX-Telegramm, Schalter, Sirene, Durchsage (Sonos) oder Skript, jeweils mit
  Zurücksetzen.
- **Hausmodus** Zuhause, Nacht, Abwesend, Urlaub: Automatik nach Personen und Uhrzeit, Kopplung mit Alarmo, Regeln je
  Modus; Entität `select.hausmodus`.
- **Alarmanlage (Alarmo oder jedes `alarm_control_panel`):** Schild in der Kopfzeile (grün scharf mit Modus, orange
  mit Sekunden beim Countdown, rot bei Alarm; auf den übrigen Seiten neben der Glocke, solange nicht unscharf). Ein
  Tippen öffnet die Bedienung mit den Modi, die die Anlage kann, und „Unscharf“. Vor dem Scharfschalten fragt die Visu
  ihre PIN (Schutz „Alarm aus“ bzw. „Abwesend/Urlaub“), geschaltet wird mit dem hinterlegten Code der Anlage
  (Einstellungen → Alarme). Meldet Alarmo offene Fenster, stehen sie mit Raum im Blatt, dazu „Trotzdem scharf
  (überbrücken)“; dieselbe Meldung kommt als Warnung mit Push. Beim Scharfwerden ein Banner mit Restzeit, „Sofort“
  und „Abbrechen“, in der Eingangsverzögerung ein rotes Banner mit „Unscharf“, am Wandpanel als Vollbild, das den
  Schoner weckt. Karte „Alarmanlage“ auf der Seite Sicherheit (Zustand, seit wann, von wem, offene und überbrückte
  Sensoren, je Alarmo-Bereich), offene Fenster und Türen werden in Räumen und im Grundriss markiert, solange die
  Anlage scharf ist, und der Schoner zeigt „Scharf · Nacht“. Scharf und unscharf stehen mit Person in der Zeitleiste.
  Solange die Anlage zuständig ist (wird scharf, Eingangsverzögerung, ausgelöst), kommen offene Fenster/Türen und
  „Bewegung erkannt“ nur still ins Alarmbuch (kein Push, keine Aktion, keine Eskalation, auch nicht nach dem
  Unscharfschalten); bei einer Auslösung gibt es genau eine Meldung „… ausgelöst“ mit den Sensoren im Text
  („Ausgelöst von Flur · Haustür, Flur · Bewegung“) und nur sie eskaliert.
  Wanddisplay (ohne neue Firmware): Hinweiszeile der Startseite mit Countdown bzw. „Scharf“ und Knopf „Unscharf“ (vor
  Meldungen, Gute Nacht und Geräten, nur ein Alarm geht vor), Eingangsverzögerung
  weckt das Display und öffnet eine Karte mit „Unscharf“, Kachel einer Alarmanlage schaltet unscharf bzw. scharf
  (Abwesend), jeweils mit PIN-Tastenfeld.
- **Gute-Nacht- und Verlassen-Check:** „Gute Nacht“ und „Ich gehe“ zeigen, was noch offen ist (Garage und Tore,
  Fenster und Türen, Schlösser, Geräte wie Herd oder Bügeleisen, Licht, beim Gehen auch laufende Medien). Jede Zeile
  hat ihren Knopf, „Alles schließen“ erledigt alles auf einmal; umgeschaltet wird erst nach Bestätigung.
- **Anwesenheits-Simulation** im Urlaub: Lichter und Rollos schalten nach dem Muster eines echten Tages der letzten
  Wochen, leicht zufällig verschoben (Licht und Rollo eines Raums gemeinsam), und hören bei der Rückkehr sofort auf.
  Vorlage sind nur Tage, an denen jemand zu Hause war; gute Tage speichert die Integration selbst, damit auch ein langer
  Urlaub nicht die eigene Simulation nachspielt. Regeln (einzeln abschaltbar): Licht nur bei Dunkelheit; kein Licht in
  Räumen, deren Rollos alle unten sind (Ausnahme je Raum, damit von außen etwas zu sehen bleibt); Rollos bleiben bei Sturm
  stehen und schließen nicht bei offenem Fenster; am Ende gehen die selbst eingeschalteten Lichter aus. Im Modus „Abwesend“
  (wenn gewählt) startet sie erst nach einer Wartezeit und bei Dunkelheit. Auf Wunsch ahmt eine Lampe abends einen Fernseher
  nach. Die Einstellungen zeigen den Plan für heute samt Grund, wenn ein Licht wartet, und eine Vorschau, bevor es losgeht;
  in der Kopfzeile steht „Simulation“, solange sie läuft.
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

## Alltag: Termine, Kalender, Wartung, Automationen

- **Verkehr:** Fahrzeit von zuhause zu bis zu vier Zielen (Zonen wie „Arbeit“ oder Adressen) mit Live-Verkehr von
  Waze, verglichen mit der üblichen Fahrzeit zu dieser Uhrzeit (grün frei, gelb zäh, rot Stau, „+8 min“). Karte
  „Verkehr“ auf der Übersicht, im Zeitfenster auch im Bildschirmschoner; der Kartenknopf öffnet die Waze-Live-Karte
  rund um das Zuhause (offizielles Einbetten von Waze, hell, Staus und Meldungen live). Mit eigenem, kostenlosem
  Google-Schlüssel („Maps Embed API“, auf die Adresse von Home Assistant eingeschränkt) zeigt ein Tipp auf ein Ziel die
  Route auf einer eingebetteten Google-Karte, sonst ebenfalls die Waze-Live-Karte. Die volle Waze-Live-Map mit Route
  lässt sich nicht einbetten (Waze verbietet es). Abgefragt nur im Zeitfenster
  (Standard Mo–Fr 6–9 Uhr, alle 10 min, die übliche Zeit höchstens stündlich), sonst auf Knopfdruck. Braucht wie
  Heimkommen die Integration „Waze Travel Time“. Einstellungen → Alltag → Verkehr.
- **Müllabfuhr und Termine:** „Morgen: Gelbe Tonne“ in der Kopfzeile und im Bildschirmschoner, am Vorabend
  hervorgehoben, dazu Termine von heute und morgen; aus Kalendern in Home Assistant (z. B. Waste Collection Schedule).
- **Familienkalender:** Seite „Kalender“ als Monatsraster mit mehrtägigen Terminen als Balken und allen Terminen des
  gewählten Tages daneben, Farbe und Name je Kalender (z. B. ein iCloud-Kalender je Familienmitglied), Müllabfuhr mit
  Tonnenfarbe. Apple-Kalender einbinden: siehe [Kalender](kalender.md).
- **Einkaufsliste und Pinnwand:** Seite „Listen“ aus den To-do-Listen von Home Assistant (z. B. Integration
  „Einkaufsliste“ oder „Lokale To-do-Liste“, auch Bring!, Todoist, Google Tasks). Je Liste wählbar: Einkauf zum Abhaken
  (Abgehaktes bleibt durchgestrichen unter „Im Korb“ stehen, bis der Korb geleert wird; Antippen holt es zurück), Pinnwand als Zettel oder Liste zum Abhaken; ohne Einstellung nach dem Namen.
  Dazu die Karte „Einkauf“ auf der Übersicht, „Einkauf 3“ in der Kopfzeile und die offenen Einkäufe im Bildschirmschoner.
- **Essensplan:** auf der Seite „Listen“ über den Umschalter „Listen | Essensplan“ (braucht mindestens eine To-do-Liste). Eigene
  Sammlung von Gerichten mit Zutaten (eine je Zeile, z. B. „250 g Nudeln“), Portionen und auf Wunsch einem Rezept-Link; je Tag ein
  Gericht oder ein freier Text wie „Reste“. Geplant wird das Abendessen, Frühstück und Mittagessen sind zuschaltbar. „Vorschlag“ nimmt ein
  Gericht, das es länger nicht gab. „Zutaten einkaufen“ zählt die Zutaten der Woche ab heute oder eines Gerichts zusammen, umgerechnet auf
  die Personenzahl; was schon da ist, tippt man an, der Rest kommt auf die erste Einkaufsliste („Nudeln (500 g)“, vorhandene Einträge werden
  erhöht). Eingekaufte Mahlzeiten sind markiert und kommen nicht noch einmal dazu. Das heutige Gericht steht auf der Übersicht und im
  Bildschirmschoner. Ändern darf jeder angemeldete Benutzer. Gerichte und Plan liegen in `.storage/haus_visualisierung.essen`, also in der Sicherung
  von Home Assistant, nicht in den Sicherungen der Einstellungen. Einstellungen → Alltag → Essensplan.
  Die Karte „Neue Ideen“ (rechts neben dem Wochenplan, am Handy darunter) schlägt vier Hauptgerichte aus dem freien
  [Koch-Wiki](https://www.kochwiki.org) vor, wahlweise nur schnelle (bis 30 Minuten), vegetarische oder für Kinder; „Andere zeigen“ blättert
  weiter. Ein Tipp öffnet Zutaten für die eingestellte Personenzahl: „Für Freitag einplanen“ setzt das Gericht auf einen freien Tag der nächsten
  sieben, „Nur merken“ legt es in die Sammlung, die Zubereitung steht auf der verlinkten Seite. Home Assistant fragt kochwiki.org nur ab, wenn jemand
  den Essensplan öffnet, die Fotos lädt der Browser von dort; die Karte lässt sich in den Einstellungen ausschalten. Die Texte stehen unter CC BY-SA 3.0.
  Darüber stehen die „Rezepte des Tages“ von Chefkoch aus dessen RSS-Feed (meist drei je Tag, mit Foto und Kurztext; höchstens alle sechs Stunden
  abgefragt, ohne Feed fehlen sie). Der Feed enthält keine Zutaten: erst beim Antippen holt Home Assistant sie von der Seite dieses einen Rezepts.
  Weitere Vorschläge von Chefkoch gibt es nicht, weil dessen AGB das automatische Auslesen untersagen.
  **Rezept per Link:** Beim Anlegen eines Gerichts einen Link einfügen und „Übernehmen“ tippen: Name, Personenzahl und Zutaten kommen aus der
  maschinenlesbaren Rezeptangabe der Seite (schema.org) zum Prüfen ins Formular; Zubereitung und Fotos bleiben dort. Je Tipp genau ein Abruf, nur ins
  Internet, nie ins Heimnetz. Sperrt eine Seite den Abruf, trägt man die Zutaten von Hand ein. Ob eine Seite das Übernehmen erlaubt, steht in deren
  Nutzungsbedingungen.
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
- **Automationen aus Gewohnheiten** (nur für Administratoren): Wer Licht, Rollos oder Steckdosen fast täglich zur gleichen
  Zeit von Hand schaltet, bekommt oben auf der Seite „Automationen“ und unter „Heute“ (Design „3D-Haus“) einen Vorschlag.
  „Anlegen“ erstellt die Automation sofort (sie läuft nur, wenn jemand zu Hause ist), „Anpassen“ öffnet vorher das
  Kurzformular, „Nicht mehr vorschlagen“ blendet sie aus.
  - Gewohnheit: an 8 von 10 passenden Tagen innerhalb von 20 Minuten, Werktage und Wochenende getrennt; Zeiten, zu denen
    niemand zu Hause war, zählen nicht. Passt der Abstand zu Sonnenauf- oder -untergang besser als die Uhrzeit, wird er
    vorgeschlagen. Mehrere Geräte mit derselben Gewohnheit werden ein Vorschlag.
  - Von Hand heißt: Visualisierung, App, Wanddisplay und Wandschalter. Was Automationen, Skripte, Szenen oder die
    Visualisierung selbst schalten, zählt nicht. Zeitpläne in der App eines Herstellers sind von einem Wandschalter nicht
    zu unterscheiden. Schlösser, Tore, Alarmanlage und Kameraschalter bleiben außen vor.
  - Gelernt wird ab dem Update: erste Vorschläge nach etwa zwei Wochen, fürs Wochenende nach etwa fünf. Die Schaltzeiten
    liegen nur in Home Assistant und werden nach fünf Wochen gelöscht. Abschaltbar unter Einstellungen → Alltag → Gewohnheiten.

## Musik und Medien

- **Alle Mediaplayer von Home Assistant**, vorrangig [Music Assistant](https://music-assistant.io): Lautsprecher (Sonos,
  Cast, AirPlay, Echo …) und Fernseher werden getrennt erkannt (Gerätetyp TV bzw. Fernseh-Integrationen, Label
  `haus_musik` für Lautsprecher). Spiegelt Music Assistant einen Player einer anderen Integration, erscheint nur der von
  Music Assistant (mit dem Raum des Originals). Einstellungen → Alltag → Musik und Medien: je Player Musik,
  Fernseher oder ausblenden.
- **Seite „Musik“:** oben der Zähler („2 spielen“) mit „Alle pausieren“ und „Überall abspielen“. Darunter die Bühne
  „Läuft gerade“ wie der Kopf der Raumseite (Cover groß und unscharf im Hintergrund, Titel, Fortschritt, Zufall/Wiederholen,
  Zurück/Play/Weiter, Lautstärke, Quelle, Ein/Aus, Gruppen per Tipp auf die anderen Räume). Die Player stehen je Etage als
  Kacheln (Cover, Titel, Play/Pause, Lautstärke, „Etage pausieren“); ein Tipp auf eine Kachel holt den Player auf die Bühne.
  Zusammengeschaltete Player (Music Assistant, Sonos u. a.) erscheinen als ein Block mit gemeinsamer Lautstärke und „Trennen“.
  Gruppen-Player von Music Assistant (in Music Assistant angelegte Gruppe aus mehreren Lautsprechern) erscheinen eingeschaltet
  als ein Block mit dem Namen der Gruppe, ihren Lautsprechern, der Lautstärke der Gruppe und „Ausschalten“; ausgeschaltet als
  eigene Kachel. Spielen mehrere Player von Music Assistant dieselbe Warteschlange, gelten sie ebenfalls als Gruppe.
  Favoriten spielen immer auf der ganzen Gruppe.
  Favoriten mit Reitern nach Art (Sender, Playlists, Alben, Künstler, Titel, Podcasts, Eigene) und „Abspielen in“ als Raum-Chips (Gruppen als ein Chip,
  „Überall“ schaltet vorher alle Player zusammen): aus Music Assistant (als Favorit markiert) oder eigene (Name + Adresse
  bzw. Medien-ID) aus den Einstellungen. Ab Music Assistant 2.7 hat jeder Benutzer eigene Favoriten; unter „Benutzer in
  Music Assistant“ den eigenen Benutzernamen eintragen, sonst gelten die des Benutzers, mit dem Home Assistant angemeldet ist. Fernseher stehen eingeklappt darunter. Große Monitore zweispaltig (links Bühne und
  Etagen, rechts Favoriten und Fernseher), am Handy untereinander mit wischbaren Favoriten, am Wandpanel größere Knöpfe.
- **Mini-Player** in der Kopfzeile und Karte „Musik“ auf der Übersicht: was gerade läuft, mit Play/Pause und Weiter,
  ein Tipp öffnet die Seite „Musik“. Gewählt wird der Player, der spielt (im Raum zuerst), sonst ein pausierter.
- **Räume:** Kachel und Zeile eines Mediaplayers mit Cover, Titel, Zurück/Play/Weiter und Lautstärkeregler.
- **Lautstärke mit − / Wert / +** (überall: Bühne, Kacheln, Gruppen, Raumkacheln) statt Regler: Anzeige des aktuellen Werts,
  jeder Druck eine Stufe (2 %) leiser oder lauter; schnell hintereinander zählt jeder Druck, Gruppen gemeinsam vom Mittelwert.
- **Kopplung:** Beim Klingeln wird Musik leiser (einstellbar, z. B. auf 10 % für 60 s, danach wie vorher) oder pausiert;
  in gewählten Hausmodi (z. B. Abwesend, Urlaub) pausieren alle Player. Gute Nacht und Abwesend schalten wie bisher.
- **Bildschirmschoner** des Wandpanels zeigt Titel und Cover der laufenden Musik (abschaltbar).
- **Durchsage:** Das Megafon auf der Übersicht und der Seite „Musik“ öffnet ein Blatt: Räume antippen oder „Alle“ (die Auswahl
  merkt sich das Gerät), Text tippen oder einen Schnelltext wählen und senden. Vorgelesen wird mit der Sprachausgabe (TTS) von Home
  Assistant. „Stimme aufnehmen“ schickt stattdessen die eigene Stimme (bis 60 s, vorher anhören); das Mikrofon geben Browser und App
  nur über https frei. Davor kommt ein Gong. Music Assistant und Sonos spielen die Durchsage mit eigener Lautstärke und setzen
  laufende Musik danach fort, bei anderen Lautsprechern stellt die Visualisierung nur die Lautstärke zurück. Im Hausmodus „Nacht“ fragt
  sie vor dem Senden nach. Fernseher und Echo-Geräte sind nicht dabei. Aufnahmen werden nach 10 Minuten gelöscht. Senden darf jeder, der
  die Visualisierung öffnen kann. Einstellungen → Alltag → Durchsage: Stimme, Lautstärke (40 %), Gong, Rückfrage und Schnelltexte.

## Wandpanels und Displays

- **Wandpanel-Modus** je Gerät (auch per `?wandpanel=1`): Vollbild ohne Seitenleiste, automatische Rückkehr zur
  Startseite; Klingel, Alarme und Bewegung wecken auf. Bei einem neuen Alarm springt das Wandpanel auf den Grundriss und
  hebt den Raum hervor, bis jemand quittiert (abschaltbar: „Bei Alarm Grundriss zeigen“). Nach einem Neustart oder Update von Home Assistant verbindet
  sich das Wandpanel von selbst wieder: Es fragt mit wachsendem Abstand (5 s bis 60 s) nach, ob Home Assistant wieder
  antwortet, und lädt erst dann neu, wenn es sich nicht binnen 30 s von selbst verbunden hat (so landet der Browser
  nicht auf seiner Fehlerseite). Eine neue Version der Integration lädt es ebenfalls von selbst.
- **Nach einem Neustart von Home Assistant** (jeder Browser): War die Visualisierung offen und bleibt Home Assistant
  nach dem Wiederverbinden im Ladekreis hängen, lädt die Seite einmal von selbst neu, sobald die Integration wieder läuft
  (Panel angemeldet, Home Assistant gestartet) und das Panel nicht binnen weniger Sekunden zu sehen ist; ein Tab im
  Hintergrund wird geprüft, sobald er wieder sichtbar ist. Höchstens einmal
  pro Minute, damit keine Schleife entsteht.
- **Zurück aus dem Hintergrund** (jeder Browser): Home Assistant trennt eine Seite im Hintergrund nach einigen Minuten. Bleibt
  die Verbindung nach der Rückkehr weg, stößt die Visualisierung das Neuverbinden binnen etwa 2 s an. Hängt es weiter, obwohl
  Home Assistant antwortet, lädt sie die Seite nach etwa 20 s neu, höchstens einmal pro Minute und nicht bei
  ungespeicherten Einstellungen oder während es klingelt.
- **Große Schrift** fürs Wandpanel (Einstellungen → Wandpanel, auch je Gerät): Seiten etwa 15 % größer zum Ablesen aus
  der Entfernung.
- **Bildschirmschoner** mit Uhr, Wetter, Hausmodus, Meldungen, Müllabfuhr und Haushaltsgeräten (Elemente,
  Innentemperatur, Uhrgröße und Nachtzeit einstellbar, gilt auch für die Wanddisplays).
- **Fotos im Bildschirmschoner** aus Apple Fotos: geteiltes iCloud-Album mit „Öffentliche Website“, Link unter
  Einstellungen → Geräte → Wandpanel (oder im Assistenten). Die Integration holt die Bilder einmal je Nacht (3 Uhr) und
  speichert sie unter `/config/haus_visualisierung/fotos`, höchstens 1920 px an der langen Kante (größere werden
  verkleinert); Querformat läuft als Vollbild mit langsamem Zoom, Hochformat im Rahmen vor weichgezeichnetem
  Hintergrund. Nachts keine Fotos. Die Beschriftung zeigt Titel, Aufnahmeort und Datum: Den Ortsnamen zu den
  GPS-Daten des Fotos holt die Integration einmal je Ort bei OpenStreetMap (Nominatim); nur wenn das Foto einen Ort
  enthält (beim Teilen „Ort einschließen“).
- **Echo-Modus** für einen Amazon Echo Show im Browser Silk (dort von selbst an, sonst Schalter in den Einstellungen
  oder `?echo=1`): hält das Panel offen und lädt bei Hängern neu, siehe
  [Echo Show als Wandpanel](echo-show.md).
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
  und Kacheln stehen in Einstellungen → Geräte → Wanddisplays. Das Dock unten hat wie am Handy 3–5 feste Plätze (Seite je
  Platz wählbar), alle übrigen Seiten öffnet „Mehr“; Wischen blättert weiter durch alle Seiten. Einrichten ohne Handarbeit: Firmware aus dem Browser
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
  offenen Einträge der Einkaufsliste zum Abhaken, eine Seite „Musik“ den Player mit großem Cover, Titel, Fortschritt,
  Zurück/Play/Weiter und Lautstärke − / +, Knöpfe und Balken in der Farbe des Covers; „Player“ öffnet ein Blatt mit allen
  Playern samt Music-Assistant-Gruppen, ★ eines mit bis zu acht Favoriten; die Kachel „Musik“ (auch Mediaplayer als Kachel) schaltet Play/Pause,
  langer Tipp stellt die Lautstärke. Fast alles am Display ist antippbar und öffnet eine Detailansicht mit
  Statistik: Verlauf der letzten 24 Stunden von PV, Netz, Akku, Haus, Raumtemperatur, Speicher, Wasser und
  Sensor-Kacheln, Strompreis der nächsten 24 Stunden, Rückblick der letzten 14 Tage mit Monat gegen Vormonat, Wetter
  der nächsten Tage und PV-Prognose für morgen, dazu Meldungen mit „Quittieren“, Termine mit Ort und Notiz. Die Werte
  holt die Integration erst beim Antippen aus der Langzeitstatistik. Mit Firmware 0.16.0 sieht das Display aus wie das Design
  „Dunkel“ der Visualisierung (deckende Karten, Schrift Geist, Leiste unten nur mit Symbolen) und bekommt neue Seiten: Die
  Startseite ist je Display wählbar, „Kacheln“ oder „Regler des Raums“ mit Säulen für Licht und Rollos, Solar und Raumklima.
  Die Raumseite zeigt bis zu vier Säulen (ziehen stellt, tippen schaltet), Klima und zwei Szenen bzw. „Alles aus“. Die Seite „Klima“
  zeichnet je Raum einen Balken von 16 bis 24 Grad mit Strich für die Solltemperatur; ein Tipp auf einen Raum mit
  Thermostat öffnet einen Drehregler dafür (dazu Feuchte, CO₂, Vorlauf und Lüftung). Die Seite „Laden“ zeigt Ladestand,
  Leistung, Abfahrt aus dem Ladeplan, den Strompreis der nächsten Stunden mit der geplanten bzw. günstigsten Ladezeit und
  stellt den Lademodus der Wallbox um. Im Energiefluss steht das Auto als fünfter Knoten. Firmware: [ha-haus-display](https://github.com/T-abr/ha-haus-display), Schnittstelle:
  [DISPLAY_PROTOKOLL.md](../DISPLAY_PROTOKOLL.md) (Protokoll 1; Push und Einrichten ab 1.13.0 mit Firmware 0.2.0, PIN-Tastenfeld
  ab Firmware 0.7.0, Alarm-Vollbild ab 0.8.0, Wecken bei Bewegung und Popups ab 0.9.0, Seite „Termine“ ab 0.10.0, Seite „Wetter“ und „Was war los?“ ab 0.11.0, „Heute“ mit Wetterzeile, CO₂-Ampel auf der Raumseite und Klima-Seite, Detailansicht und Seite „Einkauf“ ab 0.12.0, Seite „Musik“ ab 0.13.0, Dock mit festen Plätzen und „Mehr“ ab 0.14.0, Musik mit großem Cover, Fortschritt und Player-Blatt ab 0.15.1, neues Design mit Startseite „Regler“, Solltemperatur und Seite „Laden“ ab 0.16.0).
- **NSPanel als Alarm-Panel** (Sonoff NSPanel EU, z. B. in der Garage): eigene Firmware `haus-nspanel` aus
  ha-haus-display mit fertiger Nextion-Oberfläche (sechs Seiten: Unscharf, Scharf, offene Sensoren, Ausgangs-Countdown,
  PIN, Alarm). Die Seite folgt der Alarmanlage (Alarmo); „Abwesend“/„Nacht“ schalten scharf, offene Sensoren erscheinen
  als Liste mit „Tor zu“ und „Trotzdem“, „Unscharf“ fragt die PIN der Visu (mit Sperre nach Fehlversuchen). Der Summer
  piept im Countdown (die letzten 10 s schneller), in der Eingangsverzögerung und beim Alarm, dazu Klick, OK- und
  Fehlerton; Lautstärke (Firmware nach 0.2.3) und Helligkeit (Tag, Nacht, nach Ruhezeit) sind einstellbar. Garagentor (Abdeckung oder Taster/Schalter, wahlweise mit Torkontakt) auf/zu am Panel, auch
  wenn scharf (das Panel hängt in der Garage); „Sirene aus“ im Alarm. Die beiden Tasten schalten je eine wählbare Entität (z. B. die eigenen Relais „Relais 1/2“
  oder das Tor), die Temperatur des Panels steht auf der Startseite und ist ein eigener Sensor. Zuordnen und
  Einstellungen wie bei den Wanddisplays (Typ „NSPanel“), die Nextion-Datei lädt der Knopf „Anzeige laden“. Die Firmware
  hat eigene GitHub-Releases (`nspanel-vX.Y.Z`, getrennt von denen des 4"-Displays), die Home Assistant wie beim
  4"-Display selbst lädt und prüft (erst sobald es ein NSPanel gibt): das erste Flashen geht aus dem Panel (Einstellungen
  → Displays, ESP Web Tools) über einen USB-Seriell-Adapter an den Programmier-Pins, Updates danach über das Netz
  (Update-Entität „Firmware Haus NSPanel“ bzw. Knopf im Reiter). Die Firmware des 4"-Displays geht nie an ein NSPanel.

## Einstellungen und Pflege

- **Einrichtungsassistent** beim ersten Öffnen und jederzeit über Einstellungen → Assistent (siehe
  [Erste Einrichtung](../README.md#erste-einrichtung)).
- **Einstellungen im Panel** mit Seitenleiste: neun Bereiche (Haus, Sicherheit, Benachrichtigen, Energie, Haustechnik,
  Alltag, Geräte & Displays, Darstellung, System); nur der aktuelle Bereich ist mit seinen Abschnitten ausgeklappt. Rechts steht
  immer nur der gewählte Abschnitt, am Handy erst die Liste, dann der Abschnitt. Sortieren per Ziehen. Jede
  Einstellung gibt es nur an einer Stelle, in jedem Abschnitt in derselben Reihenfolge (Hauptschalter, Quellen, Grenzwerte,
  Melderegel; Grenzwerte einer Warnregel direkt darunter); jede Zeile hat hinter dem Symbol ⓘ eine Erklärung (was sie bewirkt, wo man
  es sieht, Richtwerte), die beim Darüberfahren mit der Maus erscheint, am Handy beim Antippen. Was nur ein Gerät betrifft (Rolle, Startseite, Beim Öffnen, Schoner-Zeiten), steht beim Gerät.
- **Design je Gerät** (Einstellungen → Darstellung → Design): „3D-Haus“, „Dunkel“ oder das bisherige Design. Ohne eigene
  Wahl gilt „3D-Haus“, auf dem Echo Show „Dunkel“. Die Wahl gilt sofort und nur für dieses Gerät, der Admin stellt andere Geräte unter „Verbundene Geräte“ um. Beide neuen
  Designs bringen Farben, Schrift, Karten, Regler und Navigation mit. „3D-Haus“ braucht ein Hauspaket, ohne Paket erscheint „Dunkel“.
  Die Seiten sind neu aufgebaut: oben eine bildschirmfüllende Seite, darunter beim Scrollen die bisherige Seite mit allen Karten. In „Dunkel“
  gilt das für Übersicht, Licht, Klima, Energie, Sicherheit und Beschattung; dort behalten die übrigen Seiten (Raum, Musik, Kalender, Listen,
  Pflege, Alarme, Automationen, Einstellungen), wie überall Bildschirmschoner und Klingel, ihren Aufbau und bekommen das neue Aussehen.
  - *Übersicht, 3D-Haus*: Außenansicht passend zu Tag, Morgen, Abend oder Nacht (Sonnenstand) und zum Wetter (siehe unten), beleuchtete Fenster je Raum so hell wie die
    Lampen, Autos nur, wenn sie da sind. Raumschild antippen schaltet das Licht, lange tippen öffnet den Raum; ein Punkt zeigt ein
    offenes Fenster. Dazu Akku und Verbrauch, PV, Warnung, Wetter, „Alles aus“, „Rollos runter“ und „Gute Nacht“.
  - *Tagesrückblick*, 3D-Haus: „Rückblick“ neben „Gute Nacht“ blendet auf der Übersicht eine Leiste am Haus ein.
    Mit dem Regler (5-Minuten-Schritte) oder per Abspielen (ein Tag in knapp 30 Sekunden) zeigt das Haus den Tag von 0 bis 24 Uhr: Sonnenstand
    und Wetter, Licht je Raum, Rollos, Autos, Temperaturen, PV, Akku und Verbrauch von damals. Unter der Stromkurve stehen Spuren für Licht,
    Rollos und Autos; zwei Tasten springen zur vorigen und nächsten Änderung, daneben steht, was sich geändert hat. Die Pfeile am Tag blättern
    bis zu 7 Tage zurück, soweit Home Assistant den Verlauf aufhebt (normal 10 Tage). Ein Auto fährt nur weg, wenn ihm im Hauspaket ein
    Gerät für die Anwesenheit zugeordnet ist. Schalten ist im Rückblick gesperrt; Schließen, eine andere Seite oder 5 Minuten ohne Bedienung
    führen zurück zu jetzt. Warnungen, Personen, Hausmodus und alles unter dem Haus gelten weiter für jetzt.
  - *Räume unter dem 3D-Haus*: beim Scrollen folgen die Etagen des Hauspakets nebeneinander, je Etage das 3D-Bild (beleuchtete Räume leuchten)
    und die Liste ihrer Räume mit Temperatur und Zeichen für offene Fenster, Türen und Tore. Symbol antippen schaltet das Licht, die Zeile öffnet
    den Raum, die Lampe oben rechts schaltet die Etage aus. Was das Paket nicht zeigt (z. B. Außen), steht darunter als Schilder. Am Handy ist
    eine Etage zu sehen, die anderen wählt man oben. Der Hintergrund folgt den Farben des Hauses am Tag, am Abend und in der Nacht. Das ersetzt
    dort Hausschnitt und Raumkacheln; ist der Grundriss als Übersicht gewählt oder noch kein Raum zugeordnet, bleibt der bisherige Aufbau.
  - *„Heute“ unter den Räumen*: Überschrift mit nächstem Termin und Regen, darunter Karten im selben Aussehen: Wetter (fünf Tage mit Spanne
    der Temperatur, Solarprognose), Unterwegs (Fahrzeiten je Ziel, Verzögerung; mit Heimkommen auch alle, die nicht zuhause sind,
    mit Fahrzeit nach Hause und bei einer Heimfahrt mit Ankunftszeit; ein Tipp auf die Person zeigt mit Google-Schlüssel aus „Verkehr“ die
    Route von ihrem Handy-Standort nach Hause, der dabei an Google geht, sonst das Fenster der Person) und Saugroboter (Etage des Hauspakets, gesaugte Räume grün, der
    aktuelle blau, wenn der Sauger seinen Raum meldet). Musik, Haushaltsgeräte und Einkaufsliste erscheinen nur, wenn etwas läuft, fertig oder offen
    ist; Heizung, Lüftung und Favoriten, wenn sie eingerichtet sind. Die Zeile „Hinweise“ nennt schwache Batterien, Geräte offline (antippen zeigt
    sie), Beschattung und Hinweise des Alarmmanagers und entfällt, wenn nichts ansteht. Schnellzugriff, Badges und Glocke gibt es dort nicht mehr.
  - *Übersicht, Personen und Hausmodus* (beide Designs): oben rechts die Bilder der Personen (grüner Ring = zuhause, sonst grau; dazu Minuten
    bis zur Ankunft oder „?“ bei veraltetem Standort) und der Hausmodus, am Handy als zwei Felder. Antippen öffnet „Wer ist da?“
    mit dem Stand je Person und den vier Modi zum Umschalten. Die Alarmanlage steht daneben als Symbol.
  - *Übersicht, Dunkel*: Energie heute mit Verlauf, Lichtsäulen je Raum (ziehen dimmt, tippen schaltet), Drehregler für die
    Solltemperatur eines wählbaren Raums, Alarmanlage, Auto, Gute Nacht und Musik.
  - *Wetter am Haus*, 3D-Haus: Übersicht, Energie, Sicherheit und Beschattung folgen der Wetter-Entität, wenn das Hauspaket Bilder dafür hat: trüber
    Himmel, nasser Boden bei Regen, Schnee, solange es schneit. Darüber fallen Regen und Flocken, dazu Nebelschwaden und Blitze bei Gewitter. Geladen wird
    nur das gerade gezeigte Bild. Ist im Gerät „Bewegung reduzieren“ eingestellt, bewegt sich nichts.
  - *Jahreszeiten am Haus*, 3D-Haus, wenn das Hauspaket Bilder dafür hat: Herbstlaub vom 1. Oktober bis 20. November, kahle Bäume bis 20. März,
    sonst grün, jeweils mit Tageszeit und Wetter. Die Weihnachtsbeleuchtung leuchtet vom 1. Advent bis 6. Januar, sobald es dämmert; ist ein Schalter
    gewählt (z. B. die Steckdose der echten Lichterkette), zeigt das Bild stattdessen, ob er an ist. Tage und Schalter unter Einstellungen → Haus → Hauspaket.
  - *Licht*: 3D-Haus zeigt die gewählte Etage mit dem Licht der Räume, daneben Lichtsäulen und Szenen; Dunkel alle Räume als Lichtsäulen.
  - *Klima*: 3D-Haus färbt die Räume der gewählten Etage nach der Abweichung vom Soll (Farben wie im Grundriss), mit Temperatur und
    Abweichung am Raum. Antippen stellt den Drehregler auf diesen Raum (ohne Thermostat öffnet sich der Raum), lange tippen öffnet den
    Raum. Daneben Feuchte, Lüftung, Vorlauf, CO₂ und der Verlauf der letzten 24 Stunden mit der Außentemperatur. Dunkel: Balken je Raum
    mit einem Strich für die Solltemperatur und der Warmwasserspeicher.
  - *Energie*: 3D-Haus zeigt PV, Akku, Haus, Wallbox und Speicher an ihrer Stelle am Haus, laufende Punkte zeigen, wohin der Strom fließt.
    Daneben Heute (erzeugt, verbraucht, Kosten, Kurve) und der Strompreis mit dem günstigsten Zeitfenster. Dunkel: Energiefluss,
    Heute je PV-Anlage mit Kosten, Ersparnis und Grundlast.
  - *Sicherheit*: 3D-Haus markiert Fenster, Türen und Garagentor am Haus (grün zu, orange offen) und die Kameras mit ihrem Blickfeld;
    daneben Alarmanlage zum Umschalten (ohne Alarmanlage der Hausmodus), die letzten Ereignisse und zwei Kamerabilder. Dunkel: Fenster und
    Türen als Kacheln, offene zuerst, und bis zu drei Kameras.
  - *Grundriss*: 3D-Haus zeigt die Etagen aus dem Hauspaket statt des gezeichneten Plans, bildschirmfüllend mit Tag, Abend oder Nacht und
    dem Licht der Räume. Temperaturfarbe, Symbole, Verbrauch, Bewegungsspur, Energiefluss, Tagesspanne, langer Tipp und Zeitreise (mit Licht
    und Tageszeit von damals) gelten auch dort. Geräte, Türen, Treppen und die Saugerkarte aus dem Editor kommen an dieselbe Stelle im Bild; dafür müssen auf der
    Etage mindestens drei gezeichnete Räume denselben Bereichen zugeordnet sein wie im Paket, sonst stehen die Geräte als Symbole am Raumnamen.
    „Alle“ zeigt am breiten Bildschirm alle Etagen nebeneinander, „Plan“ den gezeichneten Plan. Enthält das Paket den sichtbaren Boden
    (`boden`), verdecken Wände und Möbel Farbe, Bewegungsspur und Energiefluss, auch auf der Klimaseite. Die gestapelte Ansicht mit Dach gibt es nur in den anderen Designs.
  - *Beschattung*: 3D-Haus zeigt die Rollos am Haus in ihrer Stellung, mit Hoch und Runter je Raum (beim Fahren Stopp); Rollosäulen für alle
    Räume fahren durch Ziehen auf jede Stellung, Tippen öffnet oder schließt ganz bzw. hält an. Dunkel zeigt die Säulen ohne Bild. Darunter
    „Alle hoch“, „Stopp“, „Alle runter“. Die Rollos stehen auch auf Übersicht, Energie und Sicherheit richtig; ein geschlossenes Rollo verdeckt
    das Licht des Raums, Tippen auf ein Fenster der Übersicht öffnet die Beschattung.
  - *Raum*, 3D-Haus: der Raum aus der Nähe (ohne Nahansicht im Paket der Ausschnitt der Etage), sein Licht wird im Bild mit den Lampen heller und
    dunkler. Schilder an Fenstern, Türen, Rauchmelder und Lautsprecher, daneben Heizung, Säulen für Lampen und Rollos und der Verlauf.
  - *Musik*, 3D-Haus: der Raum, in dem es spielt, mit Schallringen am Lautsprecher; daneben Player, Mitspieler und Favoriten.
  - *Kalender*, 3D-Haus: Monat, Woche oder Liste neben dem Haus. Vor der Abfuhr stehen die passenden Mülltonnen an der Straße,
    mit passendem Hauspaket auch auf der Übersicht. Termine lassen sich
    direkt eintragen, wenn der Kalender das erlaubt.
  - *Listen*, 3D-Haus: Einkaufsliste und To-do-Listen in der Küche, Notizen der Pinnwand als Zettel.
  - *Pflege*, 3D-Haus: Technikraum mit Schildern an Heizung, Speicher, Lüftung und Hausakku, auf den anderen Etagen die Räume mit schwachen
    Batterien. Daneben die nächsten Aufgaben zum Abhaken und die Batterien; ein Knopf setzt die schwachen auf die Einkaufsliste.
  - *Alarme*, 3D-Haus: das Haus nach Tageszeit und Wetter, das betroffene Fenster leuchtet. Daneben Quittieren, 1 Stunde stumm, Hausmodus und die letzten Ereignisse.
  - *Notfall-Ansicht*, 3D-Haus und Dunkel mit Hauspaket: Löst ein Melder für Rauch, Hitze, Kohlenmonoxid, Gas oder Wasser aus, legt sie sich sofort über
    jede Seite. Die Etage zeigt den betroffenen Raum rot, daneben stehen „Alle Lichter an“ und bei Rauch „Rollos hoch“ (schalten ohne Rückfrage), bei
    Wasser „Hauptventil zu“ (mit Rückfrage). Bei Gas gibt es statt der Schalter einen Hinweis, weil Schalter Funken schlagen können. „Schließen“ gilt
    nur für das Gerät, „Quittieren“ schließt sie überall; ein Tipp auf die Warnung in der Kopfzeile der Übersicht oder „Notfall-Ansicht“ auf der Seite Alarme öffnet sie wieder.
    Fehlt der Raum im Hauspaket, erscheint das Haus von außen. Am Wandpanel hält sie den Bildschirmschoner auf und weckt es, wenn „Bei neuem Alarm aufwecken“ an ist.
  - *Automationen*, 3D-Haus: das Haus nach Tageszeit und Wetter mit einer Zeitleiste der Automationen, die zu einer Uhrzeit oder zum Sonnenauf- und
    -untergang laufen; daneben alle zum Ein- und Ausschalten. Dafür liest die Integration die Auslöser der Automationen.
  - *Einstellungen*, 3D-Haus: oben eine Suche über alle Abschnitte, bei „Etagen & Bereiche“ die Etagen gestapelt mit den Räumen der gewählten.
  - *Große Monitore* (Inhalt ab etwa 1500 px breit): 3D-Haus zeigt rechts zwei Spalten: bei Licht zusätzlich die Räume der anderen
    Etagen, bei Klima Balken für alle Räume und den Warmwasserspeicher, bei Energie Kosten, Ersparnis und Grundlast. Auf der Übersicht
    kommen Drehregler, Alarmanlage, Auto und Musik neben das Haus, wenn dort Platz ist (Vollbild ab etwa 1900 px), bei Sicherheit bis zu vier Kameras. Dunkel zeigt auf der Übersicht
    rechts zwei Spalten mit Szenen und auf den übrigen Seiten breitere Karten.
- **Hausbaukasten** (Einstellungen → Haus → Hausbaukasten): baut das eigene Haus als drehbares 3D-Modell und daraus das eigene
  Hauspaket, in neun Schritten mit Haken, „Weiter“ und „Zurück“; jeder Schritt lässt sich auch direkt öffnen. Umriss, Etagen,
  Fenster und Türen kommen aus dem Grundriss (Werkzeuge „Maße“ und „Fenster“), dazu Dachform, Neigung, Traufe, Überstand, Fassade
  (Putz, Klinker, Holz), Eindeckung und Farben, Dachfenster, Gauben, Kamin, PV-Felder, Garage, Carport, Anbau, Terrassendach, Garten,
  Straße und Autos. Teile antippen und ziehen, Fenster verschieben sich dabei auch im Grundriss. Kelleretagen bleiben von außen weg. Braucht WebGL 2.
  - *Grundriss*: zeigt je Etage, was fürs Modell noch fehlt (Räume, Maßstab, Fenster, Innentüren).
  - *Etagen*: jede Etage von innen, auch der Keller, auf 1,25 m Höhe aufgeschnitten. Innenwände entstehen zwischen den gezeichneten Räumen,
    Türen und Treppen kommen aus dem Grundriss (Werkzeug „Türen“) oder über „Tür setzen“. Die Raumart liest der Baukasten aus dem Namen des
    Bereichs; danach wählt er Boden (Eiche, Nussbaum, Fliesen, Stein, Teppich, Beton) und Möbel. Raum antippen: Raumart, Boden, Möbel dazustellen.
    Möbel ziehen (rasten an der Wand ein), drehen, in der Größe ändern oder entfernen; „Automatisch einrichten“ stellt den
    Vorschlag wieder her. Tür antippen: Breite (üblich 0,90 m), offener Durchgang, Anschlag. Treppe antippen: gerade, zweiläufig oder
    Wendeltreppe, Maße und Drehung; auf der Etage darüber erscheint sie von selbst, und ein dort nicht gezeichnetes Treppenhaus gehört
    zum selben Bereich. „Abend“ zeigt das Licht je Raum, einzeln schaltbar. Das ist nur die Vorschau und schaltet keine Lampen.
  - *Foto als Vorlage*: bis zu vier Fotos liegen unter dem Modell. Nach mindestens vier gesetzten Punkten (Hausecken, Traufe,
    First) passt sich der Blickwinkel an, ab fünf Punkten lassen sich Traufe und Neigung aus dem Foto bestimmen. Danach Fenster, Dachfenster,
    Module und Anbauten im Foto an ihren Platz ziehen und Farben mit der Pipette übernehmen. Der Browser verkleinert die Fotos vor dem
    Hochladen und entfernt den Aufnahmeort; sie liegen unter `/config/haus_visualisierung/hausfotos/`, abrufbar nur für Administratoren.
  - *Auswertung durch eine KI (freiwillig)*: Ist in Home Assistant ein Dienst mit „AI Task“ eingerichtet, der Bilder versteht, liest er
    auf Knopfdruck Dachform, Neigung, Farben, Garage, PV und Fenster aus den Fotos. Das Ergebnis ist ein Vorschlag, übernommen wird nur
    das Ausgewählte. Bei Cloud-Anbietern verlassen die Fotos dabei das Haus. Fenster lassen sich nur übernehmen, wenn im Foto die Punkte gesetzt sind.
  - *Bilder*: rechnet im Browser alle Bilder fürs Design „3D-Haus“: außen für große Bildschirme und fürs Handy, jede Etage, auf Wunsch jeder
    Raum aus der Nähe, jeweils Tag, Abend und Nacht, dazu das Licht jedes Raums und jedes Auto als eigene Ebene. Außen kommen
    „Morgen und Wetter“ dazu (Morgensonne, bedeckt, Regen mit nassem Boden, Schnee) und „Mülltonnen“, die vor der Abfuhr dastehen. Beides ist
    von Anfang an eingeschaltet und lässt sich abschalten; ohne Wetter dauern die Außenbilder nur etwa ein Viertel. Den Platz der Tonnen
    sucht der Baukasten selbst: möglichst an der Straße neben Haustür oder Einfahrt, frei von Autos und im Bild gut zu sehen. Qualität „Schnell“ zum
    Ausprobieren, „Normal“ und „Fein“ mit geschätzter Dauer; sie gilt für einen Rechner mit guter Grafikkarte, sonst dauert es deutlich
    länger. Die Seite muss dabei geöffnet bleiben. Nach dem Anhalten oder einem Fehler geht es bei den fertigen Bildern weiter, solange die
    Visualisierung nicht neu geladen wird. Danach das Ergebnis ansehen und „Als Hauspaket übernehmen“, dann speichern; die Räume
    sind schon ihren Bereichen zugeordnet. Rollos und Autos (Ladestand, zuhause) ordnet man im Abschnitt „Hauspaket“ zu. „ZIP speichern“ legt
    dasselbe Paket als Datei ab. Ändert sich das Haus später, meldet der Schritt, dass die Bilder nicht mehr passen. Ein hochgeladenes
    Hauspaket wird erst mit dem Übernehmen ersetzt. Kameras aus dem Grundriss bekommen ihren Punkt im Bild von selbst.
- **Hauspaket** (Einstellungen → Haus → Hauspaket): gerenderte Bilder des eigenen Hauses mit Positionen, aus dem Hausbaukasten übernommen
  oder als ZIP hochgeladen; Räume den Bereichen und Autos ihren Entitäten (Ladestand, zuhause) zuordnen, je Etage ansehen. Liegt nur in Home Assistant
  (`/config/haus_visualisierung/hauspaket/`), abrufbar nur für angemeldete Benutzer. Aufbau: [Hauspaket](hauspaket.md).
- **Einrichtungs-Check und Sicherungen** (Bereich „System“): Einrichtungs-Check (gelöschte Entitäten, Räume ohne Fühler, Rollos ohne Ausrichtung …) und
  Sicherungen der Einstellungen, automatisch vor Updates und täglich vor dem Speichern; wiederherstellen, als Datei
  herunterladen und einspielen.
- **Als Standard-Dashboard** (Einstellungen → Darstellung → „Startseite“): Home Assistant
  öffnet statt der Übersicht die Visualisierung, für den eigenen Benutzer oder für alle; nur für ein Gerät unter
  Einstellungen → Geräte → Verbundene Geräte → Bearbeiten.

## Für Automationen und eigene Dashboards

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
| Entität | `sensor.haus_heimkommen_<person>` | Nur mit Heimkommen: Minuten bis zur Ankunft, sonst unbekannt (Ankunft, Entfernung, Quelle waze/sensor/gps als Attribute) |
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
