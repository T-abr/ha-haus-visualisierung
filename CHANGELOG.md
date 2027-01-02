# Changelog – Haus Visualisierung

Versionen nach Semantic Versioning. Einzige Quelle der Versionsnummer ist `manifest.json`.

## 6.3.0-beta.6 – 2027-01-02

### Neu
- **Auto startklar bei Frost:** Ist es 20 Minuten vor einer Abfahrt des Ladeplans draußen kälter als 3 °C, heizt das Auto am
  Kabel von selbst vor; sonst kommt eine Meldung mit dem Knopf „Jetzt vorheizen“. Die Entität zum Vorheizen wird je Auto unter
  Einstellungen → Energie → Wallbox hinterlegt, ohne sie bleibt es beim Hinweis.
- **Durchsage auf die Lautsprecher:** Das Megafon auf der Übersicht und der Seite „Musik“ schickt getippten Text, einen Schnelltext
  („Essen ist fertig“) oder die eigene Stimme in gewählte Räume oder ins ganze Haus, mit Gong und eigener Lautstärke. Im Hausmodus
  „Nacht“ fragt die Visualisierung vorher nach. Einstellungen → Alltag → Durchsage. Die Aufnahme braucht eine https-Adresse.
- **Essensplan** auf der Seite „Listen“ (Umschalter „Listen | Essensplan“): eigene Gerichte mit Zutaten, Portionen und Rezept-Link, je Tag ein
  Gericht oder freier Text, Knopf „Vorschlag“ für ein Gericht, das es länger nicht gab. „Zutaten einkaufen“ setzt die Zutaten der Woche oder eines
  Gerichts auf die Einkaufsliste, zusammengezählt und auf die Personenzahl umgerechnet; was schon da ist, lässt sich vorher abwählen.
- Das heutige Gericht steht auf der Übersicht (im 3D-Haus im Abschnitt „Heute“) und im Bildschirmschoner. Mahlzeiten, Personenzahl und Anzeige unter
  Einstellungen → Alltag → Essensplan.
- **Automationen aus Gewohnheiten:** Was fast täglich zur gleichen Zeit von Hand geschaltet wird (Licht, Rollos, Steckdosen), schlägt die
  Visualisierung als Automation vor: oben auf der Seite „Automationen“ und unter „Heute“ auf der Übersicht, nur für Administratoren.
  Anlegen mit einem Tipp, vorher anpassen oder nicht mehr vorschlagen. Gelernt wird ab dem Update, erste Vorschläge kommen nach etwa
  zwei Wochen, fürs Wochenende nach etwa fünf. Abschaltbar unter Einstellungen → Alltag → Gewohnheiten.
- **Jahresrückblick:** Das letzte Jahr bildschirmfüllend in fünf Kapiteln: Das Jahr, Sonne, Strom, Wärme und Laden. Im 3D-Haus steht dahinter das
  eigene Haus in der passenden Jahreszeit. Zu öffnen über den Knopf in der Karte „Rückblick“ auf der Energie-Seite, im Januar auch über
  „Hinweise“ auf der Übersicht. Fehlen Aufzeichnungen, steht es dabei.
- **Rezept per Link (Essensplan):** Beim Anlegen eines Gerichts den Link eines Rezepts einfügen, zum Beispiel von Chefkoch, und „Übernehmen“ tippen:
  Name, Personenzahl und Zutaten stehen dann zum Prüfen im Formular. Zubereitung und Fotos bleiben auf der verlinkten Seite. Erlaubt eine Seite den
  Abruf nicht, lassen sich die Zutaten wie bisher von Hand einfügen. Der Abruf erreicht nur Seiten im Internet, nie Geräte im Heimnetz.
- **Rezepte des Tages von Chefkoch:** stehen in der Karte „Neue Ideen“ oben, mit Foto und Kurztext aus dem RSS-Feed von Chefkoch. Antippen zeigt die
  Zutaten für eure Personenzahl, danach einplanen oder merken wie bei den übrigen Ideen.
- **Neue Ideen** im Essensplan: rechts neben dem Wochenplan (am Handy darunter) vier Gerichte aus dem freien Koch-Wiki, auf Wunsch nur schnelle,
  vegetarische oder für Kinder. Ein Tipp zeigt die Zutaten für eure Personenzahl und plant das Gericht für einen freien Tag ein oder merkt es nur;
  die Zutaten lassen sich danach wie gewohnt einkaufen. Dazu ein Link zu Chefkoch. Abschaltbar unter Einstellungen → Alltag → Essensplan.
- Empfehlungen rechnen mit dem Solarertrag, der erfahrungsgemäß wirklich kommt: Die Integration lernt je Tag das Verhältnis von Ertrag zu
  Prognose nach Wetterlage und Jahreszeit, heute zählt zusätzlich der Ertrag bis jetzt. Das gilt für die Start-Tipps der Haushaltsgeräte
  und den Kamin-Hinweis. Gelernt wird ab dem Update, angepasst ab 5 Tagen.
- Vorhersage-Karte zeigt den erwarteten Ertrag neben der Prognose („morgen 20,0 kWh (eher 12,0)“), wenn er mindestens 10 % abweicht;
  im 3D-Haus stehen beide Werte für heute und morgen nebeneinander.
- Heizungskarte (Übersicht und Heizungsraum) zeigt, für wie viele Duschen das Warmwasser im Speicher noch reicht.
  Ohne Fühler oben gilt dort mindestens die Temperatur der Nachheizung (wird angezeigt).
- Mit Kamin dazu der Hinweis „Kamin lohnt sich heute“, „Morgen reicht die Sonne“ oder „Vorrat reicht bis morgen Abend“, berechnet aus
  Speicherwärme, gelerntem Verbrauch und Solarprognose. Auf Wunsch als Meldung am Nachmittag (Vorgabe aus).
- Einstellungen → Haustechnik → Heizung: Speichergröße, Liter je Dusche, Mindesttemperatur, Nachheizung und Bedarf.

### Behoben
- Energie, Ansicht „Jahr“: Der laufende Tag zählte bei Erzeugung, Verbrauch und Speicher so, als wäre er schon vorbei
  (bisheriges Mittel × 24 Stunden). Erzeugt und Verbraucht waren dadurch tagsüber zu hoch, am deutlichsten am Monatsersten
  und im Januar-Balken am 1. Januar. Jetzt zählen nur die bisher vollen Stunden; Tage mit Zeitumstellung haben 23 oder 25.
- Fenster über der Seite (Rückfrage, PIN, Alarmanlage, Saugroboter, Personen, Szenen, „Gute Nacht“, Verkehrskarte, Klingel) bleiben offen, wenn sich
  die Seite im Hintergrund neu aufbaut. Bisher verschwanden sie, eine Rückfrage ließ sich unsichtbar noch mit der Eingabetaste auslösen
- Escape schließt jetzt auch Alarmanlage und Saugroboter, bei mehreren Fenstern immer nur das oberste; beim Wechsel der Seite schließen sie
- 3D-Haus: Wurde ein Hauspaket vor dem Update der Integration hochgeladen, fehlten Bilder, die erst die neue Version kennt; statt eines Rollos
  stand dann eine dunkle, glatte Fläche im Fenster. Fehlende Bilder ersetzt jetzt das ähnlichste vorhandene, und Einstellungen → Haus → Hauspaket
  weist darauf hin, das Paket erneut hochzuladen.
- Navigation beim Start: In den ersten Sekunden nach dem Öffnen (vor allem am iPad) gingen Tipps auf die Navigation verloren, weil
  sich die Seite gerade neu aufbaute. Ein Neuaufbau wartet jetzt, solange der Finger aufliegt, und das gilt für alle Knöpfe und auch später.
- Das Blatt „Mehr“ schließt sich nicht mehr von selbst, wenn die Seite währenddessen neu aufgebaut wird.

### Geändert
- Einkaufsliste: Abgehakte Einkäufe bleiben alle durchgestrichen unter „Im Korb“ stehen, bis der Korb geleert wird; Antippen setzt sie
  zurück auf die Liste. Das ersetzt die Vorschläge „Zuletzt gekauft“. Im 3D-Haus waren bisher nur die letzten sechs zu sehen.

### Verbessert
- Kamin-Hinweis: Solarwärme aus Tagen mit ähnlichem Solarertrag statt aus dem Durchschnitt, weil die Solarthermie an trüben Tagen
  überproportional weniger liefert.

### Performance
- Einstellungen und Einrichtungsassistent werden erst beim Öffnen geladen, das Panel startet mit 18 % weniger Code
- Essensplan: Zutaten kommen gleichzeitig statt nacheinander auf die Einkaufsliste
- Start: Einstellungen, Gerätevorgaben, Energie-Dashboard und Hauspaket lösen zusammen nur noch einen Neuaufbau aus statt je einen.

### Tests
- Backend- und Bedienprüfungen für die Durchsage (Gruppe `durchsage`), Chromium liefert dafür ein Testsignal als Mikrofon.
- Bedienprüfungen „listen“ und die Seite „Listen“ im 3D-Haus: viele abgehakte Einträge, Korb leeren.
- Tagesmittel im Testaufbau wie in Home Assistant: Tage in Ortszeit, der laufende Tag ist schon dabei. Deshalb fehlte am
  Monatsersten der Balken des neuen Monats, und zwei Prüfungen schlugen fehl. Dazu Prüfungen mit gestelltem Datum
  (1. Januar kurz nach Mitternacht und morgens, 15. Januar).
- Rückblick: Prüfungen laufen mit gestelltem Datum; am 1. Januar schlugen sie fehl, weil es noch keine Rekorde des neuen
  Jahres gibt. Die Anzeige war dort richtig, der 1. Januar wird jetzt eigens geprüft.
- Backend `test_essen.py`, Bedienprüfung „EP“ (Gruppe `listen`).
- Bedienprüfungen laufen in der CI in vier parallelen Teilen (`interact.py --teil n/4`), daneben Backend und zusammengefasstes Frontend
- Neue Prüfungen für Fenster (`fenster`) und das Nachladen der Einstellungen
- Erkennung, Herkunft der Schaltvorgänge und Vorschläge (`test_gewohnheiten.py`), Bedienprüfung „gewohnheiten“.
- Jahresrückblick: Werte aus einer bekannten Statistik, Lücken, Fehler, Bedienung und Handy; Ladebilanz je Kalenderjahr.
- Bedienprüfung „navigation_beim_start“: Tipp während eines Neuaufbaus, Zahl der Aufbauten beim Start.
- Bedienprüfung „Energie: Woche, Monat, Jahr“ läuft mit gestelltem Datum, sie war am Monatsersten je nach Uhrzeit rot.
- Hausbaukasten: Die Prüfung der fertigen Bilder wartet, bis die Ansicht gezeichnet ist, statt fest 300 ms (auf langsamen Rechnern der CI sonst rot).
- Backend `test_rezeptideen.py`, Bedienprüfung „EP“ (Gruppe `listen`).

## 6.2.0 – 2026-12-31

### Neu
- Hausbaukasten: Der Schritt „Bilder“ rechnet das eigene Haus jetzt auch am Morgen, bei bedecktem Himmel, im Regen (nasser Boden
  mit Pfützen) und im Schnee, dazu die vier Mülltonnen vor der Abfuhr. Beides ist eingeschaltet und lässt sich abschalten; die Außenbilder dauern
  mit Wetter etwa viermal so lange. Für ein vorhandenes Paket aus dem Baukasten die Bilder einmal neu rechnen und übernehmen.
- Hausbaukasten: Das Ergebnis lässt sich vor dem Übernehmen je Tageszeit und Wetter und mit Mülltonnen ansehen.
- 3D-Haus: Jahreszeiten am Haus, wenn das Hauspaket Bilder dafür hat: Herbstlaub vom 1. Oktober bis 20. November, kahle Bäume bis
  20. März, dazu Weihnachtsbeleuchtung vom 1. Advent bis 6. Januar bei Dunkelheit. Die Tage sind einstellbar; mit gewähltem Schalter
  zeigt das Bild, ob die echte Beleuchtung an ist (Einstellungen → Haus → Hauspaket).
- Notfall-Ansicht: Bei Rauch, Hitze, Kohlenmonoxid, Gas oder Wasser erscheint auf jeder Seite sofort die Etage mit dem
  betroffenen Raum in Rot, daneben die passenden Knöpfe: „Alle Lichter an“, „Rollos hoch“ oder „Hauptventil zu“. In den
  Designs „3D-Haus“ und „Dunkel“, wenn ein Hauspaket da ist; ein neues Hauspaket ist nicht nötig.
- Unterwegs (Design „3D-Haus“): Ein Tipp auf eine Person zeigt die Route von ihrem Handy-Standort nach Hause auf einer
  Google-Karte. Braucht den Google-Schlüssel aus Einstellungen → Alltag → Verkehr; ohne Schlüssel oder Standort öffnet
  sich wie bisher das Fenster der Person.
- Sanft aufwachen je Schlafzimmer: Das Licht wird vor der Weckzeit langsam heller, die Rollos öffnen schrittweise (frühestens
  ab Sonnenaufgang), zur Weckzeit startet leise Musik. Wochenplan je Raum, auf Wunsch früher passend zum ersten Termin im
  Kalender, Feiertage über die Integration „Arbeitstag“ (Workday). Die nächste Weckzeit lässt sich einmalig ändern oder
  auslassen, beim Wecken gibt es „Bin wach“ und „Noch 10 Minuten“. Einstellungen → Alltag → Sanft aufwachen.
- Saugroboter: „Immer still beim Saugen“ (Einstellungen → Saugroboter). Gewählte Räume, z. B. das Treppenhaus, melden Bewegung
  während jeder Fahrt und im Nachlauf nur still ins Alarmbuch, egal in welchem Raum der Sauger gerade ist.
- 3D-Haus: Tagesrückblick auf der Übersicht. „Rückblick“ blendet am Haus eine Leiste ein; mit dem Regler oder per Abspielen
  zeigt das Haus Licht, Rollos, Autos, Wetter, Sonnenstand und Strom zu jeder Uhrzeit, tageweise bis zu 7 Tage zurück. Tasten
  springen zur vorigen und nächsten Änderung. Die Daten kommen aus dem Verlauf von Home Assistant, ein neues Hauspaket ist nicht nötig.
- Ladeplan der Wallbox: Abfahrten aus dem Kalender. Termine mit Uhrzeit und Ort aus den gewählten Kalendern werden zu
  Abfahrten (Beginn minus Fahrzeit über Waze minus Puffer), kurz vorher mit Live-Verkehr. Es gilt die früheste Abfahrt aus
  Wochenplan und Kalender; einzelne Termine lassen sich in der Karte auslassen (Einstellungen → Energie → Wallbox, Vorgabe aus).
- Wallbox: „Hausakku schonen“ schaltet die Entladesperre von evcc direkt in der Karte und zeigt, wann sie gerade wirkt.
- Wallbox: geladene Energie, Sonnenanteil und Kosten des laufenden Monats; ein Tipp zeigt die letzten zwölf Monate.

### Behoben
- 3D-Haus: Autos und Mülltonnen wirkten bei eingeschalteter Weihnachtsbeleuchtung durchsichtig, weil das Licht auf dem Pflaster
  über ihnen lag. Sie stehen jetzt vor dem Licht der Lichterketten und Räume.
- Hausbaukasten: Stehen zwei Autos nah beieinander, übermalt das eine nicht mehr den Schatten des anderen. Das hintere Auto liegt jetzt
  immer hinter dem vorderen.
- Sanft aufwachen: Waren zwei gewählte Kalender (oder ein Kalender und der Arbeitstag-Sensor) nicht erreichbar, z. B. weil sie gelöscht
  wurden, fragte Home Assistant sie pausenlos ab und schrieb das Protokoll voll. Jetzt wird einmal je Minute neu versucht und nur
  einmal gewarnt.
- Tagesrückblick: Hängt die Weihnachtsbeleuchtung an einem Schalter, zeigt das Haus sie so, wie sie damals war. Bisher galt auch
  im Rückblick der Schalter von jetzt.
- 3D-Haus: Bei eingeschalteter Weihnachtsbeleuchtung sahen geschlossene Rollos wie offene Fenster aus, weil das Licht über ihnen
  lag. Die Rollos sind jetzt wieder in ihrer Stellung zu sehen und werden von den Lichterketten angeleuchtet.
- **Tagesrückblick am Wandpanel (z. B. iPad quer):** Die Leiste mit dem Zeitregler lag im 3D-Haus hinter der Navigation. Sie steht jetzt immer darüber, die Energie-Karte rückt mit nach oben.
- Saugroboter: Meldet der Sauger seinen aktuellen Raum, blieben nur dieser Raum und seine direkten Nachbarn still. Bewegung
  im Raum der Station oder auf dem Weg dorthin (z. B. Treppenhaus) löste dann trotzdem einen Alarm aus. Beides ist jetzt
  bis zum Ende der Fahrt und im Nachlauf still.
- Nach längerer Zeit im Hintergrund (iPad, Handy, Tab) blieb der rote Balken „Verbindung getrennt“ manchmal stehen, bis
  man die Seite von Hand neu lud. Jetzt stößt die Visualisierung das Neuverbinden selbst an. Hängt es trotzdem, obwohl Home
  Assistant antwortet, lädt sie die Seite einmal neu (nicht bei ungespeicherten Einstellungen oder während es klingelt).
- Wandpanels ohne Verbindung lösten in Home Assistant die Meldung „Anmeldung fehlgeschlagen“ aus, weil sie eine
  Adresse mit Anmeldung abfragten.

### Verbessert
- 3D-Haus: Rollos am Hausbild können im Hauspaket eigene Bilder für Herbst und Winter haben. Steht ein Strauch vor dem Fenster,
  passt er damit auch bei geschlossenem Rollo zur Jahreszeit (gebraucht für die Rollos hinter dem Kalender).

### Performance
- Gemessen mit `tests/perf/measure.py` gegen 6.1.0 (großes Haus, Design „Dunkel“): Alle Seiten bauen im Rahmen der Messschwankung so
  schnell auf wie bisher, z. B. Übersicht 16–18 ms, Licht 27 ms, Klima 27 ms, Energie 16 ms. Weiterhin keine Neuaufbauten im Betrieb.
- 3D-Haus: Bei leuchtender Weihnachtsbeleuchtung bauten Beschattung und Sicherheit 3 bis 7 ms langsamer auf, weil das Licht auf den
  Rollos jedes Mal neu gemalt wurde. Es wird jetzt weiterverwendet, beide Seiten sind wieder so schnell wie in 6.1.0.

### Tests
- Bedienprüfung „hausbau“: Wetterbilder, Mülltonnen, Schalter und Schatten übereinanderliegender Ebenen.
- Hauspaket: Bilder für Herbst, Winter und Weihnachtsbeleuchtung, feste Tage, 1. Advent und Schalter.
- Nicht erreichbare Kalender beim Wecken, Schalter der Weihnachtsbeleuchtung im Tagesrückblick, Licht auf den Rollos beim Neuaufbau.
- Hauspaket: Jahreszeitenbilder der Rollos werden geprüft, ausgepackt und angezeigt.
- Tipp auf eine Person unter „Unterwegs“ mit und ohne Google-Schlüssel und ohne Standort.
- Rückblick: Die Prüfung „zurückblättern“ schlug an Tagen fehl, die der Vormonat nicht hat (z. B. am 31. Dezember).
  Der volle Vormonat ist dann schon geladen und wird zu Recht nicht noch einmal abgefragt. Die Anzeige war immer richtig;
  Monatsmitte und Monatsende werden jetzt mit gestelltem Datum geprüft.
- Bedienprüfung: Leiste des Tagesrückblicks überdeckt an Tablet-Größen weder Navigation noch Energie-Karte, mit und ohne Wandpanel.
- Neue Backend-Tests `test_aufwachen.py` und Bedienprüfung „aufwachen“.
- Fest stille Räume: Speichern, Wirkung nur während der Fahrt, Auswahl in den Einstellungen.
- Weg zur Station über mehrere Räume bei gemeldetem Raum.
- Bedienprüfungen für getrennte Verbindung nach dem Hintergrund (Gruppe `karten`).
- Fahrten aus dem Kalender (Ort, Entfernung, Ausfall, Stau, Auslassen), Entladesperre, Monatssummen aus den Ladevorgängen.

## 6.1.0 – 2026-12-30

### Neu
- **4"-Display im Design „Dunkel“** (braucht Firmware ab 0.16.0): Farben, Schrift und Karten wie in der Visualisierung.
  Die Startseite ist je Display wählbar (Einstellungen → Wanddisplays → „Aufbau der Startseite“): vier Kacheln wie bisher oder
  Regler für Licht und Rollos des Raums.
- Raumseite des Displays mit bis zu vier Säulen für Licht und Rollos (ziehen stellt, tippen schaltet), Klima und Szenen.
- Solltemperatur am Display: Die Seite „Klima“ zeigt Ist und Soll je Raum, ein Tipp öffnet einen Drehregler.
- Seite „Laden“ für das Display: Ladestand, Abfahrt, günstige Stunden und Lademodus der Wallbox; das Auto steht auch im
  Energiefluss.
- Übersicht im Design „3D-Haus“: Unter den Räumen steht der Abschnitt „Heute“ im selben Aussehen, mit Termin und Regen in der Überschrift und
  den Karten Wetter, Unterwegs und Saugroboter. Der Saugroboter fährt auf dem Bild der Etage, gesaugte Räume sind grün.
- Musik, Haushaltsgeräte und Einkaufsliste erscheinen dort nur, wenn etwas läuft, fertig oder offen ist.
- Zeile „Hinweise“ für schwache Batterien, Geräte offline, Beschattung und Hinweise des Alarmmanagers; ohne Hinweis entfällt sie.
- Übersicht im Design „3D-Haus“: Unter dem Haus stehen die Räume je Etage nebeneinander, mit 3D-Bild der Etage, Licht, Temperatur und offenen
  Fenstern, Türen und Toren. Symbol antippen schaltet das Licht, die Zeile öffnet den Raum. Am Handy eine Etage mit Auswahl.
- 3D-Haus: Vor der Abfuhr stehen die passenden Mülltonnen auch auf der Übersicht vor dem Haus, am Computer, Tablet und Handy.
  Es gelten dieselben Zeiten wie im Kalender (Vorabend ab der eingestellten Stunde, am Abfuhrtag bis 10 Uhr). Dafür braucht
  das Hauspaket `tonnen` in den Ansichten `wand` und `handy`.
- Karte „Unterwegs“ im Design „3D-Haus“ zeigt zusätzlich alle Personen, die nicht zuhause sind, mit der Fahrzeit von ihrem Standort nach
  Hause (Waze). Wer schon heimfährt, ist hervorgehoben und hat eine Ankunftszeit. Voraussetzung: Heimkommen ist eingeschaltet.

### Behoben
- **Beschattung im 3D-Haus:** Die Rollosäulen liefen aus der Karte heraus, sobald vorher die Übersicht offen war (zwei
  Module nutzten denselben Klassennamen). Am iPad quer stehen mehr als fünf Räume jetzt in zwei Reihen, damit die
  Raumnamen lesbar bleiben.
- **Einstellungen → Darstellung → Design:** Die drei Kacheln „3D-Haus“, „Dunkel“ und „Bisheriges Design“ lagen
  bildschirmhoch über der Seite und ließen sich nicht antippen, sobald vorher ein Hausbild zu sehen war (zwei Module
  nutzten denselben Klassennamen). Sie stehen wieder in der Karte über den Reglern.
- 3D-Haus: Das Haus hinter „Alarme“ war immer bei Nacht zu sehen. Es folgt jetzt wie die Übersicht der Tageszeit und dem Wetter.
- 3D-Haus: Auch das Haus hinter „Kalender“ zeigt Morgen, Wolken, Regen und Schnee, sobald das Hauspaket solche Bilder für die
  Ansicht `kalender` enthält; die Mülltonnen vor der Abfuhr wechseln mit.
- 3D-Haus: Hoch sitzende Fenster (Brüstung ab 1,15 m) aus dem Hausbaukasten standen auf „Sicherheit“ als offen da, sobald irgendein
  Fenster offen war. Punkte ohne Raum und Namen bleiben jetzt unsichtbar.
- Hausbaukasten: Hoch sitzende Fenster gehören jetzt zu ihrem Raum, mit Kontakt, Rollo und Licht am Abend. Bei Hauspaketen aus 6.0.0
  mit solchen Fenstern dafür die Bilder einmal neu rechnen und übernehmen.

### Geändert
- Schnellzugriff, Badges und Glocke entfallen im Design „3D-Haus“ unter den Räumen.
- 3D-Haus: Das Haus hinter „Automationen“ folgt jetzt wie die Übersicht der Tageszeit und dem Wetter, mit Licht, Rollos und Autos.
  Bisher zeigte es immer Tag, Abend und Nacht nebeneinander.
- README für Version 6 überarbeitet: neue Bilder mit einem erfundenen Musterhaus, Neuerungen und der Weg zum eigenen 3D-Haus.
- Hausschnitt und Raumkacheln entfallen dort. Der Hintergrund der Übersicht passt sich am
  Tag, am Abend und in der Nacht dem Hausbild an.
- Heimkommen fragt Waze nicht mehr nur während einer Heimfahrt, sondern für alle Abwesenden: in Bewegung höchstens alle drei Minuten, am
  selben Ort alle 15 Minuten.

### Tests
- Bedienprüfung: neun Rollosäulen bleiben am iPad quer in der Karte, auch nach dem Wechsel von der Übersicht.
- Bedienprüfung: Die Design-Auswahl steht auch nach dem Wechsel von der Übersicht in ihrer Karte und lässt sich antippen.
- Backend: Raumregler, Solltemperatur, Seite „Laden“ und Auto im Energiefluss; Bedienprüfung für den Aufbau der Startseite.
- Bedienprüfungen für „Heute“ (Tablet und Handy), Backend-Prüfung für die gesaugten Räume.
- Bedienprüfungen für ein hoch sitzendes Fenster im Hausbaukasten und einen Punkt ohne Raum und Namen auf „Sicherheit“.
- Bedienprüfungen für die Räume unter dem 3D-Haus (Wandpanel und Handy).
- Backend- und Bedienprüfungen für die Personen in der Karte „Unterwegs“.

## 6.0.0 – 2026-12-29

### Neu
- **Beta-Versionen:** Neue Funktionen lassen sich vorab als `X.Y.Z-beta.N` veröffentlichen. HACS zeigt sie nur, wenn
  dort Vorabversionen eingeschaltet sind (Anleitung im README).
- Hausbaukasten (Einstellungen → Haus): baut das eigene Haus von außen als drehbares 3D-Modell aus dem Grundriss, mit Dach, Farben,
  Dachfenstern, Gauben, PV, Garage, Carport, Anbau, Terrassendach, Garten und Autos. Teile lassen sich antippen und ziehen.
- Hausbaukasten: Fotos als Vorlage unter dem Modell, Blickwinkel aus gesetzten Punkten, Traufe und Neigung aus dem Foto, Farben per Pipette.
  Die Fotos bleiben in Home Assistant.
- Hausbaukasten: freiwillige Auswertung der Fotos durch eine KI über „AI Task“ von Home Assistant; übernommen wird nur das Ausgewählte.
- Hausbaukasten: führt in neun Schritten vom Grundriss bis zu den fertigen Bildern, mit Haken, Hinweisen auf Offenes und „Weiter“/„Zurück“.
- Hausbaukasten: Schritt „Bilder“ rechnet aus dem 3D-Modell im Browser alle Bilder fürs Design „3D-Haus“ (außen, Handy, jede Etage, auf
  Wunsch jeder Raum aus der Nähe; Tag, Abend, Nacht, Licht je Raum, Autos). Drei Qualitäten mit geschätzter Dauer, anhalten und
  weiterrechnen, Ergebnis ansehen, mit einem Tipp als Hauspaket übernehmen oder als ZIP speichern. Die Räume sind dabei schon zugeordnet.
- Hausbaukasten: zeigt, ob das eingestellte Hauspaket noch zum Haus passt oder sich seitdem etwas geändert hat.
- Hausbaukasten: Schritt „Etagen“ zeigt jede Etage von innen als drehbares 3D-Modell, auch den Keller: Innenwände, Fenster, Türen und
  Treppen aus dem Grundriss, Boden und Möbel nach Raumart, Licht je Raum für den Abend.
- Hausbaukasten: Möbel ziehen, drehen, in der Größe ändern, dazustellen oder entfernen; Raumart und Boden je Raum wählbar.
- Hausbaukasten: Türen setzen, Breite der Innentüren, offene Durchgänge und Anschlag; Treppen gerade, zweiläufig oder als Wendeltreppe.
- Grundriss-Editor: Werkzeug „Maße“ legt den Maßstab über eine bekannte Länge und die Raumhöhe je Etage fest; andere Etagen
  übernehmen den Maßstab über die Außenmauern.
- Grundriss-Editor: Werkzeug „Fenster“ setzt Fenster, Terrassentüren, Haustür und Garagentor mit Breite, Höhe und Brüstung auf die
  Außenwände, mit Vorschlägen aus den platzierten Fensterkontakten. Beides ist die Grundlage für den geplanten Hausbaukasten.
- 3D-Haus: Die Außenansicht folgt dem Wetter aus Home Assistant (bedeckt, Regen mit nassem Boden, Schnee) und zeigt morgens die tief stehende
  Sonne. Regen, Schneeflocken, Nebel und Blitze bewegen sich als leichte Ebenen über dem Bild. Dafür braucht das Hauspaket die neuen Bilder
  (`morgen`, `tag_regen` …, siehe `docs/hauspaket.md`); Pakete ohne sie sehen aus wie bisher.
- Neues Design: Raum, Musik, Kalender, Listen, Pflege, Alarme, Automationen und Einstellungen haben im „3D-Haus“ eine eigene Ansicht mit einem
  Bild aus dem Hauspaket. Das Licht im Raum schaltet im Bild mit, vor der Abfuhr stehen die Mülltonnen vor dem Haus, bei einem Alarm leuchtet das
  betroffene Fenster, Automationen stehen auf einer Zeitleiste. Die bisherige Seite steht jeweils darunter.
- Einstellungen: Suche über alle Abschnitte und gestapelte Etagen bei „Etagen & Bereiche“ (3D-Haus).
- Pflege: Knopf, der alle schwachen Batterien auf die Einkaufsliste setzt (3D-Haus).
- Hauspaket: neue freiwillige Angaben `nah` (Räume aus der Nähe), `kalender` mit `tonnen`, `musik` mit `effekt`, `listen` und `pflege`. Ohne sie nutzen die
  Seiten die vorhandenen Bilder. Ein Paket mit diesen Angaben erst nach dem Update und einem Neustart von Home Assistant hochladen.
- **Design je Gerät** (Einstellungen → Darstellung → Design, für andere Geräte unter „Verbundene Geräte“ → Bearbeiten):
  „3D-Haus“ und „Dunkel“ mit eigener Schrift, neuen Farben, Karten und einer schwebenden Navigation, dazu Drehregler und
  Lichtsäulen (Vorschau in den Einstellungen). Standard bleibt das bisherige Design. Die Seiten behalten vorerst ihren Aufbau.
- **Hauspaket** (Einstellungen → Haus → Hauspaket): eigene Hausbilder mit Positionen als ZIP hochladen, Räume den
  Bereichen zuordnen (Vorschlag nach Namen), Vorschau je Etage mit Licht. Das Paket bleibt in Home Assistant und ist nur für
  angemeldete Benutzer abrufbar; ohne Paket zeigt „3D-Haus“ das Design „Dunkel“. Aufbau der ZIP: `docs/hauspaket.md`.
- Neues Design: Die Seite Grundriss zeigt in „3D-Haus“ die Etagen aus dem Hauspaket, mit Tageszeit, Licht je Raum, Temperaturfarbe,
  Symbolen, Bewegungsspur, Energiefluss, Tagesspanne und Zeitreise. Im Editor platzierte Geräte und Türen erscheinen an derselben Stelle
  im Bild. „Alle“ zeigt am breiten Bildschirm alle Etagen nebeneinander, „Plan“ den gezeichneten Plan. Ein neues Hauspaket ist nicht nötig.
- Neues Design: Seite „Klima“. „3D-Haus“ färbt die Räume der Etage nach der Abweichung vom Soll, ein Tipp auf den Raum stellt den
  Drehregler um. „Dunkel“ zeigt Balken je Raum mit Solltemperatur und den Warmwasserspeicher.
- Neues Design: Seite „Energie“. „3D-Haus“ zeigt PV, Akku, Haus und Wallbox an ihrer Stelle am Haus mit laufenden Linien, dazu Heute und
  Strompreis. „Dunkel“ zeigt den Energiefluss und Heute je PV-Anlage mit Kosten und Grundlast.
- Neues Design: Seite „Sicherheit“. „3D-Haus“ markiert offene Fenster und Türen direkt am Haus und zeigt das Blickfeld der Kameras; dazu
  Alarmanlage zum Umschalten, letzte Ereignisse und Kamerabilder. „Dunkel“ zeigt Fenster und Türen als Kacheln.
- Auf allen drei Seiten folgt darunter die bisherige Seite mit allen Karten.
- Hauspaket: Kameras können ihr Blickfeld (`blick`) angeben.
- Neues Design: Das 3D-Haus zeigt die Rollos am Fenster in ihrer Stellung, auf Übersicht, Beschattung, Energie und Sicherheit. Geschlossene
  Rollos verdecken das Licht des Raums. Dafür braucht es ein Hauspaket mit Rollos (`docs/hauspaket.md`).
- Neues Design: Die Seite Beschattung beginnt mit dem Haus, Hoch und Runter je Raum und Rollosäulen zum Ziehen; „Dunkel“ zeigt die Säulen
  ohne Bild. Darunter stehen wie bisher alle Rollos.
- Hauspaket: Bei Räumen mit mehreren Rollos lässt sich je Fenster das passende wählen.
- Neues Design: Die Übersicht ist in „3D-Haus“ und „Dunkel“ neu aufgebaut. „3D-Haus“ zeigt das eigene Haus passend zu Tag, Abend und Nacht,
  mit beleuchteten Fenstern je Raum, Autos und Raumschildern (tippen schaltet das Licht, lange tippen öffnet den Raum). „Dunkel“ zeigt
  Energie heute, Lichtsäulen, Drehregler, Alarmanlage, Auto und Musik. Alle bisherigen Karten folgen beim Scrollen darunter.
- Neues Design: Seite „Licht“ mit der Etage im 3D-Haus bzw. Lichtsäulen für alle Räume; darunter wie bisher jede einzelne Lampe.
- Hauspaket: Autos aus dem Paket bekommen Ladestand und „zuhause“; sie sind dann nur zu sehen, wenn sie da sind.
- Neues Design: Raumseite, Beschattung, Musik, Kalender, Listen, Pflege, Alarme, Automationen und Einstellungen haben in „3D-Haus“ und
  „Dunkel“ das neue Aussehen, der Aufbau bleibt. Ebenso Bildschirmschoner, Klingel und der Alarm am Grundriss.
- Neues Design: Große Monitore nutzen den Platz. „3D-Haus“ zeigt bei Licht, Klima und Energie rechts zwei Spalten mit Karten, auf der
  Übersicht Drehregler, Alarmanlage, Auto und Musik neben dem Haus und bei Sicherheit bis zu vier Kameras. „Dunkel“ zeigt auf der
  Übersicht rechts zwei Spalten.
- Neues Design: Die Übersicht zeigt Personen und Hausmodus in der Kopfzeile, am Handy als zwei Felder unter dem Haus. Antippen öffnet
  „Wer ist da?“ mit dem Stand je Person und den vier Modi zum Umschalten.

### Behoben
- Handy: Der Countdown der Alarmanlage („Wird scharf“, „Eingangsverzögerung“) steht jetzt unter der Statusleiste statt dahinter
  am oberen Rand. Das gilt auch für den Hinweis „keine Verbindung“, und das Bedienblatt der Anlage hält denselben Abstand.
- Handy: Das Banner der Alarmanlage nutzt die ganze Breite.
- Die Seite „Alarme“ steht wieder in der Navigation, mit Zähler: in der Leiste von iPad und Computer, am Handy und am Wandpanel unter „Mehr“ oder als feste Seite
  wählbar. Im neuen Design fehlte auf der Übersicht oben auch die Glocke, die Seite war dort nur nach langem Scrollen zu erreichen.
- iPad hochkant und neben der Seitenleiste von Home Assistant: Die Knöpfe der Navigation rücken zusammen, alle Einträge samt Einstellungen sind ohne Wischen zu sehen.
- Neues Design auf dem iPad: Der Aufbau richtet sich jetzt nach dem Platz, den die Visualisierung wirklich hat, nicht nach dem Bildschirm.
  Mit offener Seitenleiste von Home Assistant steht das Hausbild oben und die Karten darunter, statt dass Schilder und Haus rechts abgeschnitten sind.
- iPad quer: Karten rechts auf Licht, Klima und Energie enden über der Navigation statt dahinter.
- iPad hochkant und Handy quer: Das Hausbild füllt nicht mehr den ganzen Bildschirm, die Karten sind gleich zu sehen. Kameras stehen am iPad nebeneinander.
- Schmale Fenster: Etagen-Reiter und Kopfzeile werden nicht mehr zusammengedrückt, die Warnung steht unter dem Bild, der Zettel auf „Listen“ verdeckt
  keine Karte mehr, der Player auf „Musik“ bleibt kompakt.
- Wandpanel: Die Zeitleiste der Automationen liegt nicht mehr hinter der Navigation; im Design „Dunkel“ sind die Lautstärke-Knöpfe der Übersicht ganz zu sehen.
- Klima: Die Raumtabelle ragt auf dem iPad hochkant nicht mehr aus dem Bild.
- 3D-Haus: Das Hintergrundbild blendet nicht mehr neu ein, wenn Daten nachgeladen werden, z. B. die Termine auf der Kalenderseite.
  Gilt für alle Seiten mit Bild aus dem Hauspaket, auch für Licht, Rollos, Autos und die Bodenfarben.
- Neues Design: Die Balken der Karte „Räume“ auf der Klimaseite liefen ineinander, sobald in derselben Sitzung die Einstellungen offen
  waren (3D-Haus und Dunkel). Zu lange Raumnamen enden jetzt mit „…“ statt hart abgeschnitten, und die Namensspalte ist breiter.
- Grundriss: Hochgeladene Bilder ab etwa 128 KB konnten abgeschnitten gespeichert werden, jetzt wird immer der ganze Inhalt gelesen.
- Neues Design „Dunkel“: „Einstellungen“ bleibt bei niedrigem Fenster unten in der Leiste erreichbar.
- Neues Design, Energie: Die Ladezeit der Wallbox im Strompreis erscheint und verschwindet sofort mit dem Ladeplan.
- Neues Design am Wandpanel mit großer Schrift: Die Hauptseiten passen wieder genau auf den Bildschirm.
- Handy und iPad: Lichtsäulen, Rollosäulen und Drehregler springen beim Ziehen nicht mehr auf den alten Wert zurück. Der Browser
  deutete das Ziehen als Scrollen und brach es ab.
- Handy und iPad: Die waagerechten Schieber (Lichtkachel, Szenen, Zeitreise im Grundriss) folgen dem Finger auf dem ganzen Balken.
- Grundriss im 3D-Haus: Ein Bereich auf mehreren Etagen nimmt keiner anderen Etage mehr ihre Zuordnung zu Home Assistant weg.
- Neues Design: Mit Alarmanlage fehlte der Hausmodus auf der Übersicht.
- Blatt „Wer ist da?“: Namen von Zonen mit Sonderzeichen wie „&“ werden richtig angezeigt.

### Geändert
- Hauspaket: bis zu 1000 statt 400 Bilder.
- **Das neue Design ist Standard.** Jedes Gerät ohne eigene Wahl zeigt „3D-Haus“, wenn ein Hauspaket hochgeladen ist, sonst „Dunkel“;
  der Echo Show startet immer mit „Dunkel“. Das bisherige Design bleibt je Gerät wählbar (Einstellungen → Darstellung → Design oder
  „Verbundene Geräte“ → Bearbeiten). Dafür muss Home Assistant nach dem Update einmal neu gestartet werden.

### Verbessert
- 3D-Haus: Was oben schon vollständig steht, erscheint darunter nicht noch einmal: Energie, „Alle Lichter aus“, „Rollos zu“ und „Gute Nacht“ (Übersicht), Favoriten (Musik),
  die gewählte Liste und die Pinnwand (Listen, solange oben alle Zettel Platz haben), Hausmodus und Reiter (Alarme), „Neue Automation“, Licht, Klima und Szenen im Raumkopf.
  Zusatzangaben sind mit nach oben gezogen: aktuelle Solarleistung, seit wann der Hausmodus gilt, „Abspielen in“ und Neuladen der Favoriten.
- Neues Design: Im 3D-Haus liegen Raumfarben, Bewegungsspur und Energiefluss auf den Seiten Grundriss und Klima nur noch auf dem
  sichtbaren Boden; stehende Wände und Möbel bleiben frei. Dafür braucht das Hauspaket je Etage das Bild `boden` (Neustart von
  Home Assistant nach dem Update, danach das neue Paket hochladen). Ohne dieses Bild bleibt die Farbe wie bisher.
- Neues Design: Ein Bereich lässt sich im Hauspaket mehreren Räumen zuordnen, z. B. das Treppenhaus auf jeder Etage. Sein Licht
  geht dann auf allen Etagen gemeinsam an und aus. Gleichnamige Räume bekommen beim Hochladen automatisch denselben Bereich, und
  eine doppelte Zuordnung bleibt beim Hochladen eines neuen Pakets erhalten.

### Performance
- Gemessen mit `tests/perf/measure.py` gegen 5.5.0 (großes Haus, neues Design „Dunkel“): Übersicht 18–19 statt 14 ms, Licht 27 statt
  22 ms, Klima 29 statt 24 ms, Energie 17 statt 13 ms; Raumseite und Alarme gleich. Die 3–5 ms sind der neue Seitenkopf, der auf den
  Hauptseiten über die bisherigen Karten hinzukommt.
- Im bisherigen Design ist der Aufbau im Rahmen der Messschwankung so schnell wie in 5.5.0. Weiterhin keine Neuaufbauten im Betrieb.
- Animationen laufen nur noch, solange man sie sieht. In den neuen Designs zeichneten Energiefluss, Bewegungspunkte und Flammen der
  bisherigen Seite unterhalb des Bildschirms ununterbrochen weiter, ebenso die ganze Seite hinter dem Bildschirmschoner. Das
  entlastet vor allem Wandpanel, Handy und Echo Show, auch beim Akku.

### Tests
- Bedienprüfung für die Lage des Banners am Handy (Gruppe „alarmanlage“).
- Bedienprüfung `design_geraetegroessen` (Gruppe „designseiten“) für Handy, iPad hoch und quer, mit Seitenleiste, Bildschirmtastatur und Dopplungen.
- Zählung der Beta-Versionen nach den vorhandenen Tags.
- Bedienprüfung: Neuaufbau einer Seite behält die Bilder aus dem Hauspaket (Gruppe „designseiten“).
- Bedienprüfung „hausbau“, Prüfungen für Beschreibung, Fotos und KI-Auswertung im Backend (mit dem echten „AI Task“).
- Bedienprüfungen für die Schritte und die Bilder (Gruppe „hausbau“), Backend-Test für den Fingerabdruck des Pakets.
- Bedienprüfungen für die Etagen im Hausbaukasten, Backend-Tests für Räume, Möbel, Türen und Treppen.
- Bedienprüfung für Maßstab und Fenster im Editor (Gruppe „grundriss“), Prüfung der Maße im Backend.
- Prüfungen für Bildwahl nach Wetter und Morgen sowie für die neuen Schlüssel im Hauspaket.
- Bedienprüfung für Balkenhöhe und Raumnamen nach einem Besuch der Einstellungen (Gruppe „designseiten“).
- Bedienprüfungen für alle acht Seiten (Gruppe „designseiten“), Backend-Tests für das Hauspaket und die Zeiten der Automationen.
- Hauspaket (Prüfung der Beschreibung, Upload, Auslieferung, Aufräumen), Design je Gerät und Regler, großer Grundriss-Upload;
  im Testaufbau mit einem erfundenen Beispielhaus.
- Bedienprüfungen für den Grundriss aus dem Hauspaket (Gruppe „grundriss“).
- Bedienprüfungen für Klima, Energie und Sicherheit im neuen Design (Gruppe „designseiten“), Blickfeld im Hauspaket.
- Bedienprüfungen für Rollos am Haus und die Seite Beschattung im neuen Design (Gruppe „designseiten“), Hauspaket mit Rollos im Backend.
- Bedienprüfungen und Backend-Test für das Bodenbild im Hauspaket.
- Standard-Design je Gerät (mit und ohne Hauspaket, Echo Show, zurück zum bisherigen Design).
- Bedienprüfungen für Übersicht und Licht im neuen Design (Gruppe „designseiten“).
- Bedienprüfungen für die übrigen Seiten und große Monitore im neuen Design (Gruppe „designseiten“).
- Bedienprüfungen für die Regler mit dem Finger (Gruppe „designseiten“).
- Bedienprüfungen für einen Bereich auf zwei Etagen (Licht, Grundriss, Zuordnung).
- Bedienprüfungen für Personen, Hausmodus und das Blatt (Gruppe „designseiten“).
- Bedienprüfung für ruhende Animationen (Gruppe „designseiten“).

## 5.5.0 – 2026-12-24

### Behoben
- Wetterkarte der Übersicht: Tiefstwert und Regen ragten aus den Tageskacheln. Der Regen steht jetzt in einer eigenen
  Zeile (auch auf der Seite Beschattung).
- Darstellung „Komfort“: Die Chips für Rollos und Innentemperatur waren größer als die übrigen.
- Release-Workflow: Lehnt GitHub den Merge des Versions-PRs direkt nach dem Anlegen kurz ab („Base branch was
  modified“), wartet der Workflow und versucht es erneut, statt abzubrechen.

### Geändert
- Wetterkarte: Der PV-Ertrag für heute und morgen steht nur noch in der Zeile oben, nicht zusätzlich je Tag.
- Übersicht (Cockpit): rechte Spalte an großen Monitoren breiter, Raumkacheln füllen die Zeile, Namen sind ganz zu lesen.
- Licht und Beschattung: Räume rücken unter kürzere Räume auf; bei Rollos steht der Zustand unter dem Namen.
- Klima: Luftqualität und Lüftung nebeneinander, Tabellenkopf nur einmal, keine Striche bei Räumen ohne Thermostat;
  Filterbalken der Lüftung gelb in den letzten 10 % des Intervalls (wie auf der Seite Pflege).
- Energie: Wallbox unter „Wasser & Gas“ und vor dem Rückblick; an großen Monitoren füllt sie die Lücke daneben.
- Sicherheit: „Fenster & Türen“ zuerst, Offenes oben; in „Was war los?“ sind Filter ohne Einträge blass.
- Kartentitel auf allen Seiten einheitlich fett, Großbuchstaben nur noch für Etagen.
- Pflege: Wartung so breit wie die Batterien. Einstellungen → Etagen & Bereiche: nur vorhandene Geräte, richtige Einzahl.
- Raumseite am Handy: Messwerte zu zweit nebeneinander. Musik: Hinweis ohne Favoriten über die ganze Breite.

### Verbessert
- Energie und Klima am Handy: Reiter statt einer langen Seite. Energie: Jetzt (Energiefluss, Leistung, Wallbox), Kosten
  (Strompreis, Grundlast, Wasser & Gas), Rückblick. Klima: Räume, Verlauf, Luft & Heizung. Der gewählte Reiter bleibt gemerkt,
  bis die Seite neu geladen wird; am Computer und Tablet bleibt alles auf einer Seite.
- Einstellungen: Die Speichern-Leiste erscheint erst, wenn es etwas zu speichern gibt, und nennt den Bereich sofort.
- Leiste am Computer: bei niedrigem Fenster enger, „Einstellungen“ bleibt unten immer erreichbar.
- Übersicht am Handy, Darstellung „Komfort“: Warnungen stehen oben, die übrigen Status-Chips in einer Zeile zum Wischen.

### Performance
- Seitenaufbau: Das Layout wurde seit 4.1.0 bei jedem Aufbau zweimal berechnet. Gegen 5.4.3 im selben Lauf gemessen
  (`tests/perf/measure.py`): Licht 17 statt 28 ms, Übersicht 12–14 statt 16–17 ms, die übrigen Seiten gleich oder etwas schneller.
- Das Installations-ZIP enthält das Frontend zusammengefasst und verkleinert (11 statt über 70 Dateien). Laden auf einem simulierten
  langsamen Tablet: nach einem Update etwa 270 statt 710 ms, sonst 100 statt 170 ms.

### Tests
- Bedienprüfungen für Wetterkacheln, Raumkacheln, Reihenfolgen und einheitliche Titel.
- `tests/perf/measure.py` vergleicht mit der letzten Version und nennt Seiten, die langsamer geworden sind.
- Bedienprüfungen „handy_reiter“ und „leiste_niedriges_fenster“; die CI prüft einige Gruppen zusätzlich mit dem zusammengefassten Frontend.

## 5.4.3 – 2026-12-23

### Neu
- **Ladeplan in der Wallbox-Karte (evcc):** Abfahrt und Ziel wählen, evcc lädt bis dahin selbst mit Überschuss und in den günstigsten Stunden. Die Karte zeigt die voraussichtliche Ladezeit, auch im Verlauf des Strompreises. Kennt evcc das Auto und seinen Ladestand, gilt das Ziel in %, sonst in kWh. Voraussetzung ist die Integration „evcc☀🚘“.
- **Wochenplan für die Wallbox:** Abfahrt und Ziel je Wochentag unter Einstellungen → Energie → Wallbox. Einzelne Fahrten gehen vor, die nächste lässt sich auslassen, im Hausmodus „Urlaub“ ruht der Plan.
- **Meldungen der Wallbox:** Auto abends trotz geplanter Abfahrt nicht angesteckt, Ladeziel nicht mehr zu schaffen, Laden fertig.
- **Neue Lademodi von evcc:** „Smart“ und „Immer laden“ (Aus, An, Einmalig) in der Wallbox-Karte.

### Behoben
- Die automatische Suche nach neuer Display-Firmware (90 Sekunden nach dem Start, danach alle 6 Stunden) startete in einem
  Nebenthread statt in der Ereignisschleife von Home Assistant. Dadurch konnte in seltenen Fällen eine gerade laufende
  Aufgabe für immer hängen bleiben.
- Die Wallbox-Karte erkennt die Integration „evcc☀🚘“ jetzt sicher am Ladepunkt statt nur am Namen der Entitäten.

### Tests
- GitHub: Nach dem Merge laufen die Tests auf `main` nur noch, wenn genau dieser Code nicht schon am Pull Request grün
  war. Läuft der Test am Pull Request noch, wird auf sein Ergebnis gewartet.
- Die Backend-Tests bleiben nicht mehr gelegentlich bis zum Abbruch nach 20 Minuten hängen (gleiche Ursache). Neue Prüfung,
  dass die automatische Firmware-Suche in der Ereignisschleife startet.
- `tests/backend/test_wallbox.py` und Bedienprüfung `ladeplan`.

## 5.4.2 – 2026-12-23

### Neu
- **Standorte der Personen überwachen:** Schweigt ein Handy, fordert die Visu über die Companion-App still einen neuen Standort an. Bleibt es dabei, kommt die Rückfrage „Bist du zuhause?“ mit den Knöpfen „Zuhause“ und „Unterwegs“ und ein Hinweis im Alarmmanager. Am Personenbild steht „?“, solange der Standort veraltet ist. Einstellungen → Sicherheit → „Standorte der Personen“, dort auch „Jetzt abfragen“.
- **Hausmodus prüft veraltete Standorte:** Vor „Abwesend“ werden veraltete Handys abgefragt (höchstens 5 Minuten Wartezeit), ebenso, wenn nur noch ein veraltetes „zuhause“ das Umschalten verhindert.

### Behoben
- Der Hausmodus wertete einen unbekannten Ort („unbekannt“, „nicht verfügbar“) als weg und konnte so auf „Abwesend“ schalten, wenn die Ortung ausfiel.

### Tests
- `tests/backend/test_standort.py` und Bedienprüfung `standorte`.

## 5.4.1 – 2026-12-23

### Behoben
- **Anwesenheits-Simulation:** Rollos, die ihre Position schon während der Fahrt melden, standen mit jedem Zwischenwert
  im Plan und wären in Etappen gefahren. Jetzt zählt je Fahrt nur die Endposition; schon gespeicherte Vorlagetage werden
  bereinigt. Lichter, die beim Einschalten hochdimmen, stehen ebenfalls nur noch einmal im Plan.

### Tests
- Backend: Fahrten mit Zwischenpositionen, hochdimmendes Licht, Bereinigung gespeicherter Vorlagetage.

## 5.4.0 – 2026-12-23

### Neu
- **Anwesenheits-Simulation:** Kein Licht mehr in Räumen, deren Rollos alle unten sind; Licht, das schon brennt, geht kurz
  nach dem Schließen aus. Räume, deren Licht man von außen sieht, lassen sich ausnehmen.
- Licht schaltet nur noch bei Dunkelheit und geht sonst an, sobald es dunkel wird.
- Rollos bleiben bei Sturm stehen und schließen nicht, solange im Raum ein Fenster oder eine Tür offen ist. Sie holen die
  Fahrt nach, sobald der Grund wegfällt.
- „Abwesend“: Start erst nach einer einstellbaren Wartezeit (Standard 2 Stunden) und bei Dunkelheit.
- Eine Lampe kann abends einen Fernseher nachahmen (Zeitfenster einstellbar).
- Vorschau für heute und Grund bei wartenden Lichtern in den Einstellungen, Schild „Simulation“ in der Kopfzeile.

### Verbessert
- Vorlage der Simulation sind nur noch Tage, an denen jemand zu Hause war und die Simulation nicht lief. Gute Tage werden
  dauerhaft gespeichert, unabhängig davon, wie lange der Recorder den Verlauf behält.
- Licht und Rollo eines Raums werden gemeinsam verschoben und bleiben in der echten Reihenfolge.
- Am Ende gehen die Lichter aus, die die Simulation eingeschaltet hat (abschaltbar).
- Nach einem Neustart von Home Assistant bleibt die Simulation bei der Vorlage des Tages.

### Tests
- Backend: Dunkelheit, Rollos, Fenster und Sturm, Vorlagetage, Abwesend, Aufräumen, Fernseher, Vorschau; Bedienprüfungen
  für die neuen Einstellungen, die Vorschau und das Schild.

## 5.3.4 – 2026-12-22

### Neu
- NSPanel: Lautstärke des Summers einstellbar (10–100 %, Einstellungen → Wanddisplays, Zeile „Lautstärke“ unter
  „Tastenklick“). Sie gilt für alle Töne, auch den Alarm, und braucht eine NSPanel-Firmware nach 0.2.3.

### Tests
- `test_nspanel.py` und Bedienprüfung „displays“: Lautstärke mit Grenzen und Vorgabe, gespeichert und ans Panel geschickt.

## 5.3.3 – 2026-12-22

### Behoben
- NSPanel: „Unscharf“ auf der Seite „Scharf“ öffnet jetzt die PIN-Eingabe. Bisher löste der Knopf das Garagentor aus,
  und der Tor-Knopf dieser Seite tat nichts, weil die Nummern der Knöpfe nicht zur Anzeige-Datei passten.

### Verbessert
- „Neues Display einrichten“ erklärt beim NSPanel, dass nach dem Flashen die Brücke GPIO0–GND weg und das Panel einmal
  stromlos muss, bevor Hotspot und WLAN-Abfrage erscheinen, und woran man erkennt, dass die Firmware läuft.

### Tests
- Knopfnummern aller NSPanel-Seiten fest gegen die Anzeige-Datei geprüft.

## 5.3.2 – 2026-12-21

### Neu
- NSPanel-Firmware aus GitHub: eigene Releases `nspanel-vX.Y.Z` von ha-haus-display, getrennt von der Firmware des
  4"-Displays. Home Assistant lädt und prüft sie wie beim 4"-Display (sobald es ein NSPanel gibt, und per „Nach Firmware
  suchen“). Erstes Flashen aus dem Panel (Einstellungen → Displays, USB-Seriell-Adapter), danach Updates über das Netz:
  Update-Entität „Firmware Haus NSPanel“ und Knopf „Update auf …“ im Reiter.
- NSPanel EU als Alarm-Panel (Firmware `haus-nspanel` aus ha-haus-display): Seiten Unscharf, Scharf, offene Sensoren,
  Ausgangs-Countdown, PIN und Alarm folgen der Alarmanlage; Summer piept im Countdown, in der Eingangsverzögerung und
  beim Alarm; Garagentor auf/zu (auch scharf), „Sirene aus“, Tasten schalten wählbare Entitäten (z. B. die
  Relais), Temperatur des Panels auf der Startseite. Einstellungen je Display (Typ „NSPanel“: Tor, Torkontakt, Sirene,
  Tasten, Töne).

### Tests
- `test_firmware.py`: NSPanel- und Display-Releases im selben Repository getrennt; `test_nspanel.py`: Update des NSPanels
  nur mit seiner eigenen Firmware; Bedienprüfung „displays“: Flashen und Update des NSPanels.
- `test_nspanel.py`: Einstellungen, Seitenwechsel nach Anlagenzustand, Tor/Tasten/Relais, offene Sensoren, PIN, Töne,
  kein Firmware-Update fürs NSPanel.

## 5.3.1 – 2026-12-19

### Neu
- Grundriss: Saugroboter frei platzierbar (Editor-Werkzeug „Geräte“, Gruppe „Ohne Raum“), z. B. an der Station; das Symbol leuchtet beim Fahren mit Akkustand, wird bei einer Störung rot und öffnet beim Tippen „Räume saugen“.
- Grundriss: Karte des Saugroboters (Bild-Entität, z. B. Roborock mit Wänden, Weg und Roboter) als Ebene über einer Etage; Editor-Werkzeug „Saugerkarte“ zum Wählen, Verschieben, Skalieren, Drehen und für die Deckkraft, Schalter „Karte des Saugroboters“.

### Geändert
- Grundriss-Editor: Gruppe „Energie (nur Geräte)“ heißt jetzt „Ohne Raum (nur Geräte)“ und enthält auch die Saugroboter.
- Backlog: Live-Position des Saugroboters im Grundriss als Idee (Punkt 37).

### Tests
- Bedienprüfung „grundriss_sauger“ (Symbol, Karte als Ebene, Editor-Werkzeug), Backend-Prüfung der Saugerkarte im Layout.

## 5.3.0 – 2026-12-19

### Neu
- Saugroboter (z. B. Roborock S7 mit Station): Karte mit Akku, Station, letzter Reinigung und Start/Pause/Station,
  „Räume saugen“ über `vacuum.clean_area`, Einstellungen in Technik → Saugroboter.
- Bewegungsmelder still beim Saugen: Melder der gereinigten Räume und der über eine Tür im Grundriss angrenzenden Räume
  melden bei Abwesenheit nur ins Alarmbuch (mit Nachlaufzeit, Nachbarn von Hand ergänzbar).
- Alarmanlage beim Saugen: Alarmo wahlweise von „Abwesend“/„Urlaub“ auf „Benutzerdefiniert“ (nur Türen/Fenster) und danach zurück.
- Warnungen bei Störung, Problem der Station und „steht herum“, Meldung „Saugen fertig“, Verbrauchsteile in der Wartung
  (Zurücksetzen über die Tasten der Integration), Saugen bei Abwesenheit im Zeitfenster.
- Saugroboter im Grundriss, an der Raumseite, im Bildschirmschoner, in der Zeitleiste und als Hinweis am 4"-Display
  (Tippen = zur Station, keine neue Firmware nötig).

### Tests
- Backend `test_saugroboter.py` (Nachbarn über Türen, Melder still, Alarmo, Meldungen, Wartung, Saugen bei Abwesenheit),
  Bedienprüfung `saugroboter`.

## 5.2.1 – 2026-12-18

### Behoben
- 4"-Display, Seite „Musik“: Das Cover erscheint jetzt. Die Integration suchte den Zugangsschlüssel des Players als
  Attribut `access_token`, das haben aber nur Kameras; bei Mediaplayern steht er nur an der Entität. Die Cover-Adresse
  blieb deshalb immer leer.

### Tests
- Backend: Cover-Adresse mit dem Schlüssel der Entität, Abruf liefert JPEG 220 × 220, falscher Schlüssel 401.

## 5.2.0 – 2026-12-18

### Behoben
- Alarmanlage: Das schwebende Schild neben der Glocke überdeckt auf den Unterseiten keine Knöpfe im Seitentitel mehr
  (z. B. „Alle aus“, „Kameras“, „Steuerung“). Der Titel hält jetzt so viel Abstand, wie das Schild gerade breit ist.
- 4"-Display, Seite „Musik“: Favoriten aus Music Assistant starten jetzt. Das Display ruft ohne HA-Benutzer auf, Music
  Assistant (ab 2.7 eine Bibliothek je Benutzer) fand den Favoriten dann nicht. Die Integration gibt jetzt den
  Benutzer aus „Benutzer in Music Assistant“ mit (`username` bei `music_assistant.play_media`), ebenso die Seite „Musik“.
- Cover am 4"-Display: Ursache lag in der Firmware (Cover wurde beim Öffnen der Seite nie geladen), behoben ab Firmware 0.15.2.
- Heizungs-Analyse: Hinweise, die quittiert oder „Bis behoben“ stumm geschaltet sind, kommen nach einem Wechsel des
  Hausmodus (z. B. zurück auf „Zuhause“) nicht mehr als neue Push-Meldung. Ruht die Regel nur wegen des Hausmodus,
  merkt sich der Alarmmanager den Zustand (auch über Neustarts) und vergisst ihn erst, wenn die Empfehlung wirklich
  wegfällt. Kein „behoben“ im Protokoll und keine Entwarnung mehr beim Wechsel.

### Verbessert
- Weniger Benachrichtigungen bei verknüpfter Alarmanlage: Solange sie scharf wird, in der Eingangsverzögerung ist oder
  ausgelöst hat, landen offene Fenster/Türen und „Bewegung erkannt“ nur still im Alarmbuch (kein Push, keine Aktion,
  keine Eskalation). Bei einer Auslösung kommt eine einzige Meldung „… ausgelöst“, die die auslösenden Sensoren nennt,
  und nur sie eskaliert. Damit entfallen auch die Fehlalarme „Bewegung erkannt“ beim Heimkommen vor dem Unscharfschalten.
- 4"-Display: Ist die Alarmanlage scharf, steht „Scharf“ mit Knopf „Unscharf“ immer in der Hinweiszeile der Startseite,
  auch wenn Meldungen, der Gute-Nacht-Check oder fertige Geräte anstehen (nur ein Alarm geht vor). Keine neue Firmware nötig.

### Tests
- Backend: Bündeln der Meldungen bei zuständiger Alarmanlage (still in der Verzögerung, ein Push mit Sensoren, eine Eskalation).
- Bedienprüfung „alarmanlage“: Schild überdeckt auf Sicherheit, Licht und Energie nichts im Seitentitel.
- Backend: Favorit aus Music Assistant am Display mit und ohne Benutzer.
- Hinweiszeile: offene Warnung verdrängt „Unscharf“ nicht, ein Alarm schon.
- Backend: „Bis behoben“ an einem Heizungs-Hinweis übersteht Abwesend → Zuhause ohne neuen Push.

## 5.1.3 – 2026-12-18

### Neu
- Alarmanlage (Alarmo): Schild in der Kopfzeile, Bedienblatt mit allen Modi und „Unscharf“ (PIN der Visu, geschaltet mit dem hinterlegten Code), offene Fenster beim Scharfschalten mit „Trotzdem scharf (überbrücken)“.
- Countdown-Banner beim Scharfwerden („Sofort“, „Abbrechen“) und in der Eingangsverzögerung; am Wandpanel als Vollbild, das den Bildschirmschoner weckt.
- Karte „Alarmanlage“ auf der Seite Sicherheit mit Zustand, seit wann, von wem, offenen und überbrückten Sensoren.
- Offene Fenster und Türen werden in Räumen und im Grundriss markiert, solange die Anlage scharf ist; Schoner zeigt „Scharf · Nacht“.
- Warnung mit Push, wenn das Scharfschalten fehlschlägt (offene Sensoren, falscher Code).
- Zeitleiste „Was war los?“: scharf und unscharf mit Person als eigene Art „Alarmanlage“.
- Wanddisplay ohne neue Firmware: Hinweiszeile mit Countdown bzw. „Scharf“ und Knopf „Unscharf“, Eingangsverzögerung weckt das Display und öffnet eine Karte mit „Unscharf“, Kachel einer Alarmanlage schaltet (mit PIN).
- 4"-Display, Seite „Musik“ (Firmware ab 0.15.1): großes Cover (220 px) in der Mitte, Fortschritt des Titels, Knöpfe
  und Balken in der Farbe des Covers, Lautstärke mit − / + statt Regler. „Player“ öffnet ein Blatt mit allen Playern samt
  Music-Assistant-Gruppen, ★ ein Blatt mit bis zu acht Favoriten.
- Protokoll: Felder `pos`, `dur`, `farbe`, `pl` im Bereich `musik`, Ziele `musik:wahl:<entity_id>`, `musik:leiser`,
  `musik:lauter`; Cover jetzt 220 × 220 (ältere Firmware verkleinert selbst).

### Geändert
- **Fotos im Bildschirmschoner werden einmal je Nacht (3 Uhr) aus dem iCloud-Album geholt** statt alle 6 Stunden.
  Nach einem Neustart lädt die Integration nur nach, wenn der letzte Abruf älter als 24 Stunden ist; „Jetzt laden“
  und ein geänderter Link holen die Fotos wie bisher sofort.

### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 18–19 ms, Raumseite 12 ms, Licht 31 ms, Klima 22 ms,
  Energie 42 ms, Alarme 7 ms; hass-Setter Übersicht 21–26 µs, Unterseiten 0,3–16 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Übersicht, Licht und Klima schneller als bei 5.1.1, Energie etwas langsamer
  (Einzelmessung, der Container schwankt stark).

### Tests
- Backend: Schalten über Alarmo und andere Anlagen, Fehler und Warnung, Protokoll, Zeitleiste, Display.
- Bedienprüfung „alarmanlage“: Schild, Blatt, Überbrücken, Karte, Countdown, Vollbild mit PIN, Schoner.
- Musik am Display: Player-Blatt, Wahl, Lautstärke − / +, Akzentfarbe, Fortschritt.

## 5.1.2 – 2026-12-17

### Neu
- Musik: Gruppen-Player von Music Assistant erscheinen als ein Block mit dem Namen der Gruppe, ihren Lautsprechern,
  der Lautstärke der Gruppe und „Ausschalten“; Favoriten spielen auf der ganzen Gruppe.
- Musik: Einstellung „Benutzer in Music Assistant“ – ab Music Assistant 2.7 hat jeder Benutzer eigene Favoriten.

### Behoben
- Musik: Lautsprecher einer Gruppe aus Music Assistant wurden nur einzeln angezeigt (gleiche Warteschlange gilt jetzt als Gruppe);
  ein ausgeschalteter Gruppen-Player fasste seine Lautsprecher fälschlich zu einem Block zusammen.
- Musik: Favoriten aus Music Assistant fehlten, weil Home Assistant dort als eigener Benutzer ohne Favoriten angemeldet ist;
  ohne Favoriten erklärt die Seite jetzt, wo der Benutzer einzutragen ist.

### Tests
- Bedienprüfungen für Gruppen-Player, gemeinsame Warteschlange und den Hinweis bei leeren Favoriten; Backend-Test für
  `username` und Gruppen-Player.

## 5.1.1 – 2026-12-17

### Neu
- Heizungs-Analyse: Auswahl „Heizungsart“ (Fußbodenheizung oder Heizkörper) unter Einstellungen → Haustechnik → Heizung.
  Bei Heizkörpern zählt der Tag schon 2 Stunden nach der Pause, Aufheizen über 1 Stunde gilt als zu lang, das Niveau
  rechnet mit 3 K Vorlauf je K Raum, Kurven-Tipps erinnern an weit offene Thermostatventile und der Abgleich empfiehlt
  Thermostatventil bzw. Voreinstellung statt Durchfluss am Heizkreisverteiler. Vorgabe bleibt Fußbodenheizung.
- Verkehr: Mit eigenem Google-Schlüssel (Maps Embed API, kostenlos) zeigt ein Tipp auf ein Ziel der Karte „Verkehr“
  die Route von zuhause dorthin auf einer eingebetteten Google-Karte; „Verkehr live“ wechselt zur Waze-Karte. Ohne
  Schlüssel wie bisher die Waze-Live-Karte. Einstellungen → Alltag → Verkehr.

### Behoben
- Einstellungen am Handy: Die Leiste mit „Verwerfen“ und „Speichern“ hing mitten im Bild (rund 90 px über der Navigation). Sie sitzt jetzt fest direkt über der Navigationsleiste, das Ende eines Abschnitts lässt sich weiterhin ganz hochscrollen.

### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 41–45 ms, Raumseite 22 ms, Licht 76 ms, Klima 36 ms,
  Energie 31 ms, Alarme 8 ms; hass-Setter Übersicht 25–35 µs, Unterseiten 0,4–25 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Klima schneller als bei 5.0.0, Übersicht etwas langsamer (Einzelmessung, der
  Container schwankt stark).

### Tests
- Backend: Empfehlungen und Einschwingzeit für Heizkörper, Heizungsart in den Einstellungen; Bedienprüfung `heizanalyse`:
  Auswahl Heizungsart speichern.
- Bedienprüfung „Einstellungen speichern“: am Handy liegt die Leiste direkt über der Navigation und verdeckt das Ende des Abschnitts nicht.
- Bedienprüfung „verkehr“: Google-Route zu Zone und Adresse, Wechsel zur Waze-Karte; Schlüssel im Speichern geprüft.

## 5.1.0 – 2026-12-17

### Neu
- Verkehr: Karte „Verkehr“ auf der Übersicht mit der Fahrzeit von zuhause zu bis zu vier Zielen (Zonen oder Adressen)
  über Waze, mit Live-Verkehr und verglichen mit der üblichen Fahrzeit (frei, zäh, Stau). Ein Tipp öffnet die
  Waze-Live-Karte rund um das Zuhause; im Zeitfenster zeigt auch der Bildschirmschoner die Fahrzeiten.
  Einstellungen → Alltag → Verkehr (Ziele, Zeitfenster, Abstand der Abfragen, Zoom der Live-Karte).

### Tests
- Backend: Zeitfenster, Stufen, Abfragen im Abstand, Knopf „Aktualisieren“, Speichern der Einstellungen.
- Bedienprüfung „verkehr“: Einstellungen, Karte, Live-Karte, Schoner.

## 5.0.0 – 2026-12-16

### Neu
- Energie: bis zu 3 PV-Anlagen und 3 Akkus, je als eigener Knoten mit Namen und eigener Linie im Energiefluss (PV oben
  in einer Reihe, Akkus rechts untereinander). Einstellungen → Energie → „PV-Anlagen und Akkus“ (Name, Leistung,
  Ladestand, Kapazität, Vorzeichen); ohne Eintrag automatisch aus mehreren Labels bzw. Quellen im Energie-Dashboard,
  wenn die erste Anlage von dort kommt.
- Kopfzeile, Kennzahlen, Bilanz, Verlauf 24 h, berechneter Hausverbrauch, Wanddisplays und Energiewacht rechnen mit der
  Summe aller Anlagen; Gesamt-Ladestand nach Kapazität gewichtet (ohne Kapazität Mittelwert).
- Verknüpfungen: Das Pfad-Feld bietet alle Seiten der Home-Assistant-Seitenleiste zur Auswahl an (Dashboards, eigene Panels, Karte, Energie …); eine gewählte Seite füllt leeren Titel und Symbol. Eigene Pfade lassen sich weiter eintippen.

### Geändert
- Einstellungen: „Navigation am Wandpanel“ steht jetzt unter „Darstellung“ bei den anderen Navigationen (vorher unter „Geräte & Displays“).

### Verbessert
- Heimkommen rechnet die Ankunft jetzt mit der Fahrzeit über die Straße inklusive Verkehr von Waze statt mit der
  Luftlinie. Dafür reicht die HA-Integration „Waze Travel Time“ (kostenlos, ohne API-Schlüssel); abgefragt wird nur
  während einer Heimfahrt, höchstens alle drei Minuten. Schalter „Fahrzeit über Waze“ im Abschnitt Heimkommen;
  ohne Waze bleibt die Schätzung aus der Luftlinie, ein eigener Fahrzeit-Sensor hat weiter Vorrang.
- Entität `sensor.haus_heimkommen_<person>` mit Attribut `quelle` (waze, sensor oder gps).

### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 28–37 ms, Raumseite 17 ms, Licht 71 ms, Klima 47 ms,
  Energie 25 ms, Alarme 9 ms; hass-Setter Übersicht 21–41 µs, Unterseiten 0,4–20 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Energie trotz bis zu 3 PV-Anlagen und Akkus schneller als bei 4.5.0, Übersicht,
  Licht und Klima langsamer (Einzelmessung, der Container schwankt stark).

### Tests
- Backend: Waze-Abfrage, Drosselung auf drei Minuten, kein vorschnelles Melden nach Luftlinie, Rückfall ohne Waze.
- Bedienprüfungen „EM“ (Fluss mit mehreren Anlagen, Summen, Einstellungen, Handy ohne Überlappung) und „ED“ (zweiter Akku
  aus dem Energie-Dashboard); Backend-Tests für Bereinigen, Summen und automatische Erkennung.
- Bedienprüfung: Seitenauswahl im Pfad-Feld und Übernahme von Titel und Symbol.

## 4.5.0 – 2026-12-16

### Neu
- Grundriss in 3D: Dachboden als Raum im Dach. In Einstellungen → Haus → Grundriss lässt sich wählen, welcher Raum als
  Dachboden gilt; er liegt auf der Grundfläche des Dachs mit Temperaturfarbe, Licht, Fenstern und Warnungen wie die
  Räume der Etagen, Tipp öffnet den Raum. Eine Etage, auf der nur der Dachboden gezeichnet ist, erscheint nicht mehr
  gesondert; mit ausgeblendetem Dach („Dach“) ist alles wie bisher.

### Behoben
- Einstellungen am Handy: Die Speichern-Leiste konnte die letzten Bereiche der Liste verdecken.

### Geändert
- Einstellungen neu sortiert: neuer Bereich „Alltag“ (Müllabfuhr und Termine, Einkauf und Pinnwand, Musik und Medien,
  Heimkommen); Klingel steht unter „Sicherheit“ bei den Kameras, „Kamera-Standbilder“ im Abschnitt „Kameras“.
- Geräte & Displays: „Wandpanel“ und „Bildschirmschoner“ sind getrennte Abschnitte, „Navigation am Wandpanel“ steht dort.
- Darstellung: „Startseite“ fasst die erste Seite der Visualisierung und „Beim Öffnen von Home Assistant“ zusammen,
  der Rest heißt „Inhalte“; die Zeile „Darstellung“ unter „Aussehen“ heißt jetzt „Kachelgröße“.
- Haus: „Dach und 3D-Ansicht“ ist ein eigener Abschnitt neben „Grundriss“.
- Einheitliche Reihenfolge in den Abschnitten: Hauptschalter zuerst (z. B. „Seite Energie zeigen“), Melderegel zuletzt,
  Grenzwerte direkt unter ihrer Regel (Warnungen, Grundlast und PV-Ertrag, Dauerfluss); bei Push stehen die Stufen für
  alle vor den Personen.
- Einstellungen: Das ⓘ ist nicht mehr klickbar. Die Erklärung erscheint als Sprechblase, solange die Maus darüber
  steht (am Handy beim Antippen, per Tastatur beim Fokus), und liegt immer ganz im Bild.

### Verbessert
- Einstellungen: Jede Zeile mit einer Einstellung hat jetzt ein ⓘ mit einer aussagekräftigen Erklärung (was sie bewirkt,
  wo man es sieht, Richtwerte); auch die Abschnitte „Aussehen“, „Navigation …“ und „Startseite und Inhalte“ haben eine
  Einführung. Die Texte stehen gesammelt in `modules/einstellungen-hilfe.js`.

### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 22–27 ms, Raumseite 14 ms, Licht 36 ms, Klima 28 ms,
  Energie 47 ms, Alarme 13 ms; hass-Setter Übersicht 18–38 µs, Unterseiten 0,5–17 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Die Erklärtexte und neu sortierten Einstellungen ändern die Seiten nicht messbar
  (Übersicht, Licht und Klima schneller als bei 4.4.5, Energie langsamer; Einzelmessung, Container schwankt stark).

### Tests
- Grundriss: Dachboden im Dach, Etage nur mit Dachboden entfällt, Knopf „Dach“, Auswahl in den Einstellungen;
  Backend prüft `grundriss.dachboden`.
- Bedienprüfung „Einstellungen“: ⓘ per Maus, Text aus Unterzeile und Erklärtext, Sprechblase im Bild, ⓘ an Zeilen ohne
  Unterzeile und Einführung für „Aussehen“; Prüfungen auf die neue Sortierung umgestellt (Bereiche und Abschnitte).

## 4.4.5 – 2026-12-15

### Geändert
- Lautstärke ohne Regler: Statt des Schiebereglers gibt es − und + mit der aktuellen Lautstärke dazwischen; jeder Druck
  ändert um eine Stufe (2 %), auch schnell hintereinander (Seite „Musik“: Bühne, Kacheln, Gruppen; Raumkacheln).

### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 34–41 ms, Raumseite 20 ms, Licht 49 ms, Klima 36 ms,
  Energie 27 ms, Alarme 12 ms; hass-Setter Übersicht 21–32 µs, Unterseiten 0,4–20 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Die − / + Knöpfe der Lautstärke ändern die Messwerte nicht messbar (Übersicht
  etwas langsamer als bei 4.4.4, Energie schneller; Einzelmessung, Container schwankt stark).

### Tests
- Bedienprüfung „musik“: + und − auf der Bühne (auch mehrmals schnell), gemeinsame Lautstärke der Gruppe.

## 4.4.4 – 2026-12-15

### Geändert
- Lautstärkeregler wie in der Sonos-App: Ein Tipp links neben den Knopf macht eine Stufe (2 %) leiser, rechts eine Stufe
  lauter, statt an die getippte Stelle zu springen. Den Knopf ziehen regelt wie bisher (Seite „Musik“, Raumkacheln, Gruppen).

### Tests
- Bedienprüfung „musik“: Tipp rechts/links neben den Regler und Ziehen am Knopf.

## 4.4.3 – 2026-12-15

### Neu
- 4"-Wanddisplay: Dock wie am Handy mit 3–5 festen Plätzen (Seite je Platz wählbar, Einstellungen → Geräte → Wanddisplays),
  alle übrigen Seiten unter „Mehr“ (Firmware ab 0.14.0).
- Navigation am Wandpanel wie am Handy: links nur 4 bis 8 feste Seiten (eigene Auswahl, Standard Übersicht, Licht,
  Klima, Sicherheit, Energie, Musik), darunter „Mehr“ mit allen übrigen Seiten, Verknüpfungen und Einstellungen als
  Kacheln und unten „Ruhe“. Einstellungen → Darstellung → „Navigation am Wandpanel“.

### Behoben
- Ladekreis nach einem Neustart von Home Assistant (Safari, offene Seite): Der Wächter prüft jetzt, ob die
  Visualisierung wirklich zu sehen ist, wartet bei Tabs im Hintergrund, bis sie wieder sichtbar sind, und gibt erst nach
  10 Minuten sichtbarer Wartezeit auf. Meldungen in der Browser-Konsole zeigen, was er tut.

### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 23–30 ms, Raumseite 18 ms, Licht 48 ms, Klima 36 ms,
  Energie 77 ms, Alarme 11 ms; hass-Setter Übersicht 20–32 µs, Unterseiten 0,4–21 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Navigation, Display-Dock und Neustart-Wächter ändern die Messwerte nicht; Klima
  ist schneller als bei 4.4.1, Energie langsamer (Einzelmessung, Container schwankt stark).

### Tests
- Bedienprüfung „displays“: feste Plätze, „Mehr“-Grenze, Plätze tauschen, Speichern; Backend: Prüfen von `dock_n`/`dock`.
- Bedienprüfung „karten“: Panel hängt im Dokument, ist aber nicht zu sehen → Seite wird neu geladen.
- Bedienprüfung „Navigation am Wandpanel“ (Standard, Blatt „Mehr“, Einstellung, Hochformat) und Backend-Prüfung für `nav_wall`.

## 4.4.2 – 2026-12-15

### Behoben
- Musik: Favoriten aus Music Assistant fehlten, wenn Music Assistant beim Start noch nicht geladen war (die leere Liste
  blieb 10 Minuten im Zwischenspeicher) oder wenn nur Künstler, Titel oder Podcasts als Favorit markiert waren. Jetzt
  werden auch diese Arten übernommen, und ein fehlgeschlagener Abruf wird nach kurzer Zeit wiederholt.

### Tests
- Backend: Favoriten aller Arten und erneuter Abruf, sobald Music Assistant geladen ist.

## 4.4.1 – 2026-12-15

### Behoben
- Bildschirmschoner: Das Cover der laufenden Musik erschien in voller Größe und verdeckte das Foto. Die Musik steht jetzt
  wie Termine und Einkauf als eine Zeile mit Cover in Symbolgröße, lange Titel werden gekürzt; mit Fotos als dunkler Glas-Chip.

### Verbessert
- Seite „Musik“ neu gestaltet wie Licht und Raumseite: Zähler mit „Alle pausieren“ und „Überall abspielen“, Bühne
  „Läuft gerade“ mit großem Cover (unscharf im Hintergrund), Zufall und Wiederholen, Player je Etage als Kacheln
  (Tipp holt sie auf die Bühne), Gruppen als ein Block mit gemeinsamer Lautstärke und „Trennen“, Favoriten mit Reitern
  und Raum-Chips „Abspielen in“, Fernseher eingeklappt; große Monitore zweispaltig, am Handy wischbare Favoriten.

### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 23–39 ms, Raumseite 14 ms, Licht 46 ms, Klima 71 ms,
  Energie 25 ms, Alarme 18 ms; hass-Setter Übersicht 22–37 µs, Unterseiten 0,7–32 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Der Musik-Eintrag im Schoner ändert die Messwerte nicht; Licht und Energie sind
  schneller als bei 4.3.1, die Klimaseite langsamer (Einzelmessung, Container schwankt stark).

### Tests
- Bedienprüfung „musik“: Cover im Schoner höchstens Symbolgröße, langer Titel bleibt einzeilig.
- Bedienprüfung „musik“ an die neue Seite angepasst (Bühne, Kacheln, Gruppe, gemeinsame Lautstärke, Reiter, „Überall“).

## 4.4.0 – 2026-12-15

### Neu
- Musik und Medien (Backlog 16): alle Mediaplayer von Home Assistant, vorrangig Music Assistant. Lautsprecher und
  Fernseher werden getrennt erkannt (Gerätetyp/Integration, Label `haus_musik`, je Player einstellbar), von Music
  Assistant gespiegelte Player erscheinen nur einmal.
- Seite „Musik“: Player mit Cover, Titel, Fortschritt, Zurück/Play/Weiter, Lautstärke, Stumm, Quelle und Ein/Aus,
  Gruppen bilden und lösen, Favoriten aus Music Assistant (Sender, Playlists, Alben) oder eigene, Fernseher getrennt.
- Mini-Player in der Kopfzeile und Karte „Musik“ auf der Übersicht; Raumkachel und -zeile eines Mediaplayers mit Cover,
  Zurück/Weiter und Lautstärkeregler; Titel und Cover im Bildschirmschoner des Wandpanels.
- Beim Klingeln wird Musik leiser (Lautstärke und Dauer einstellbar) oder pausiert; in gewählten Hausmodi pausieren
  alle Player. Einstellungen → Darstellung → Musik und Medien.
- Wanddisplay (Firmware ab 0.13.0): Seite „Musik“ mit Cover, Steuerung, Lautstärke, Player wechseln und vier
  Favoriten, Kachel „Musik“; Mediaplayer als Kachel zeigen Titel, Tipp = Play/Pause, langer Tipp = Lautstärke.
  Neuer Bereich `musik`, Ziele `musik:*`, Cover über `/api/haus_visualisierung/cover/<entity_id>`.

### Behoben
- Nach einem Neustart von Home Assistant blieb die offene Visualisierung im Ladekreis hängen. Jetzt lädt die Seite
  einmal von selbst neu, sobald die Integration wieder läuft und das Panel nicht erscheint (höchstens einmal pro Minute).

### Tests
- `tests/backend/test_musik.py` (Prüfung der Einstellungen, Erkennung mit Zwillingen, Klingel/Hausmodus, Befehl mit
  Favoriten aus Music Assistant, Display-Bereich und Ziele), Bedienprüfung „musik“ in `tests/interact.py`.
- Bedienprüfung „karten“: Wächter nach dem Neustart (Panel steht, Start läuft noch, Neuladen, keine Schleife).

## 4.3.1 – 2026-12-14

### Verbessert
- Handy, Kopfzeile „Kompakt“: Glocke, Hausmodus und Wetter stehen einheitlich groß neben der Uhr (kurzes Datum), die Badges
  in einem ruhigen Raster mit vier gleich breiten Feldern, Personen als letztes Feld. Warnungen (Alarme, offene Fenster,
  Batterien) stehen vorne, „Fenster & Türen zu“ und „nicht erreichbar“ sind am Handy ausgeblendet.
- Handy, Übersicht: Die Karte „Alles in Ordnung“ erscheint nur noch bei Meldungen; sonst zeigt die Glocke ein grünes Schild.

### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 28–33 ms, Raumseite 21 ms, Licht 57 ms, Klima 31 ms,
  Energie 38 ms, Alarme 15 ms; hass-Setter Übersicht 26–47 µs, Unterseiten 0,4–22 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Die neue Kopfzeile am Handy ändert die Messwerte nicht; die Unterschiede zu 4.3.0
  liegen im Rahmen der Messschwankung des Containers, die Klimaseite ist wieder schneller.

### Tests
- Neue Bedienprüfungen „K-Handy“ (Aufbau der Kopfzeile am Handy), „F-W“ angepasst (grünes Schild statt Karte).
- Bedienprüfung „Wasser & Gas“ wieder grün: Sie zählte die Abfragen des Rückblicks (seit „Rückblick: Wasser, Gas“ auf derselben Seite) mit; jetzt nur die der Karte. Die Prüfung des Rückblicks übersieht am Monatsersten nicht mehr die Abfrage der Karte.
- PIN-Test schlug zufällig fehl (etwa 1 von 800 Läufen), wenn Salt oder Hash die Ziffernfolge „2468“ enthielten; geprüft wird der Klartext jetzt ohne Salt und Hash.

## 4.3.0 – 2026-12-14

### Neu
- Entitäten für Automationen: `binary_sensor.haus_post` (Post ist da), `binary_sensor.haus_anwesenheitssimulation`,
  `binary_sensor.haus_wartung_faellig`, `binary_sensor.haus_pv_stoerung`, `sensor.haus_heimkommen_<person>` (Minuten bis
  zur Ankunft), `sensor.haus_luft_<raum>` (gut/mittel/schlecht), `sensor.haus_grundlast` (W, letzte Nacht),
  `sensor.haus_pv_ertrag` (% der Prognose) sowie die Knöpfe `button.haus_post_geleert` und `button.haus_alarme_quittieren`.

### Geändert
- Alle Entitäten der Integration (außer Szenen und Firmware-Updates) hängen am Gerät „Haus Visualisierung“; die Sensoren der
  Wanddisplays stehen dort unter „Diagnose“. Entitäts-IDs bleiben gleich.
- Grundlast und PV-Ertrag werden auch geladen, wenn die Regeln „Grundlast“ bzw. „PV-Ertrag“ aus sind (für die Sensoren).
- README als kurze, übersichtliche Infoseite für GitHub und HACS: Bilder, „Darum“, Funktionen auf einen Blick,
  Installation, erste Einrichtung und Verweise. Die Einzelheiten stehen jetzt auf eigenen Seiten unter `docs/`
  (Funktionen, Erkennung und Labels, Kalender, Echo Show, Entwicklung). Links und Bilder im README sind absolut,
  damit sie auch in HACS funktionieren.

### Performance
- Gemessen mit `tests/perf/measure.py` (ein Lauf): Aufbau Übersicht 28–41 ms, Raumseite 19 ms, Licht 51 ms, Klima 53 ms,
  Energie 46 ms, Alarme 11 ms; hass-Setter Übersicht 25–33 µs, Unterseiten 1,4–29 µs; Aktualisierer auf der Übersicht
  480 pro Minute, keine Neuaufbauten. Die neuen Entitäten betreffen nur das Backend; die Unterschiede zu 4.2.0 liegen im
  Rahmen der Messschwankung des Containers, die Klimaseite bleibt langsamer als bei 4.1.1 (Ursache weiter offen).

### Tests
- `tests/backend/test_entitaeten.py`: Gerät, Post ist da und Knöpfe, Luftqualität, Grundlast, PV-Ertrag, Heimkommen.

## 4.2.0 – 2026-12-14

### Neu
- „Diagnose herunterladen“ für Fehlerberichte (Einstellungen → Geräte & Dienste → Haus Visualisierung → ⋮): Version von
  Backend und Frontend, Einstellungen und Layout, Wanddisplays mit Firmware, verbundene Geräte und Stand der Meldungen.
  PIN, Code der Alarmanlage, Link des iCloud-Albums und Benutzernamen werden geschwärzt.
- Wanddisplay: Fast alles lässt sich antippen und öffnet eine Detailansicht mit Statistik. PV, Netz, Akku und Haus
  zeigen den Verlauf der letzten 24 Stunden mit Tageswerten, Prognose und Grundlast, die Kennzahlen der Energie-Seite
  den Rückblick der letzten 14 Tage (Monat gegen Vormonat, Autarkie) bzw. den Strompreis der nächsten 24 Stunden mit
  der günstigsten Stunde. Ein Raum zeigt Temperatur, Feuchte und CO₂ mit Knopf „Lüftung intensiv“, die Seite Wetter die
  nächsten Tage und die PV-Prognose für morgen. Meldungen bekommen „Quittieren“ und „1 h stumm“, Termine Uhrzeit, Ort
  und Notiz. Kacheln mit Sensoren (auch auf eigenen Seiten), Heizung, Wasser und Kameras öffnen ihren Verlauf statt
  nichts zu tun. Die Werte holt die Integration erst beim Antippen aus der Langzeitstatistik.
- Wanddisplay: neue Seite „Einkauf“ mit den offenen Einträgen der Einkaufsliste; ein Tipp hakt den Eintrag ab.
- Wanddisplay: Die Seite Klima zeigt je Raum einen Punkt in der Farbe der CO₂-Ampel.
- Wanddisplay: Uhr und Datum öffnen „Heute“, das Wetter auf „Heute“ die Seite Wetter, die Hinweiszeile ist als Ganzes
  antippbar; nach 2 Minuten ohne Berührung geht das Display zurück zur Startseite.
  Alles braucht Firmware 0.12.0, ältere zeigen es nicht.
- Heizungskarte ohne Solarthermie: Rücklauf und Heizungspumpe frei zuordenbar (Einstellungen → Heizung → Heizkreis,
  Labels „Haus Rücklauf“ und „Haus Heizungspumpe“, sonst nach Namen). Die Karte in der Übersicht zeigt Rücklauf mit
  Spreizung und die Pumpe; die Raumkarte zeigt sie bei der Heizkurve bzw. ohne Heizkurve als neuen Baustein „Heizkreis“.
- Wanddisplay: Die Raumseite zeigt oben rechts die CO₂-Ampel des Raums (Symbol und Wert in Grün, Gelb oder Rot nach
  den Schwellen der Luftqualität), wenn der Raum einen CO₂-Fühler hat. Braucht Firmware 0.12.0, ältere zeigen sie nicht.
- Rückblick auf der Energie-Seite: Abschnitt „Wasser & Gas“ mit Wasser (m³), Gas (kWh), Kosten zu den festen Preisen der
  Karte „Wasser & Gas“ und Gas je Heizgradtag. Diese Zeile bereinigt den Heizverbrauch nach Kälte, sodass kalte und
  milde Monate vergleichbar werden (erst ab 5 Heizgradtagen; Warmwasser ist mit drin).

### Behoben
- Übersicht am Computer: Wetter und Personen bleiben oben rechts, auch wenn die Chips mit Text in der Kopfzeile
  mehrzeilig umbrechen (seit der Alarm-Glocke rutschten sie bei breiteren Schriften in die Mitte).
- Handy (320 px): Die zweite Zeile der Wettervorschau („4° · 2 mm“) bricht bei Platzmangel um, statt sich mit dem
  Nachbartag zu überlappen.

### Geändert
- README: Repository-Adresse für HACS endet jetzt auf `.git`, damit sie direkt kopiert werden kann.
- Übersichtskarte „Heizung“: eigene Speicherfühler und eigener Vorlauf aus den Einstellungen gehen den Werten der
  Integration Solarthermie vor (leere Felder wie bisher automatisch).

### Verbessert
- Backend: ein gemeinsamer 30-Sekunden-Takt (`takt.py`) statt sechs eigener Zeitgeber (Alarmmanager, Wanddisplays,
  Heimkommen, Akku-Schonladen, Firmware-Entitäten, Frontend-Tausch). Weniger Weckvorgänge in Home Assistant; ein
  Fehler in einem Teil hält die anderen nicht mehr auf.

### Performance
- Grundriss: Editor und 3D-Ansicht stehen in eigenen Modulen (`grundriss-editor.js`, `grundriss-3d.js`) und werden erst geladen,
  wenn der Abschnitt „Grundriss“ in den Einstellungen bzw. die 3D-Ansicht geöffnet wird. Beim Start des Panels lädt
  `grundriss.js` damit 94 statt 154 KB (−39 %).
- Gemessen mit `tests/perf/measure.py` (zwei Läufe, 4.1.1 im selben Container zum Vergleich): Aufbau Übersicht 26–36 ms
  (4.1.1: 23–31), Raumseite 13–24 ms (20), Licht 47–58 ms (56), Klima 42–46 ms (28), Energie 28–32 ms (64), Alarme 11 ms (11);
  hass-Setter Übersicht 24–35 µs, Unterseiten 0,3–22 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten.
  Der Container war diesmal insgesamt langsamer als bei 4.1.0. Übersicht, Licht, Energie und Alarme liegen im Rahmen der
  Messschwankung; die Klimaseite baute in beiden Läufen länger auf als 4.1.1 (Ursache nicht untersucht, Kandidat: Heizungskarte ohne Solarthermie).

### Tests
- Backend-Test für den Inhalt der Diagnose und die geschwärzten Geheimnisse.
- Detailansicht: Raum, PV, Netz, Sensor-Kachel, eigene Seite, Termin, Schließen und Ablauf; Säulen skalieren,
  Strompreis-Vorschau aus den Attributen.
- Seite „Einkauf“ (Einträge, Abhaken, andere Liste) und CO₂-Punkt auf der Klima-Seite.
- `test_takt.py`: jeder n-te Schlag, Coroutinen, Abmelden, Fehler isoliert.
- `tests/changed.py`: die neuen Module wählen die Gruppe „grundriss“.
- Bedienprüfung `uebersicht_technik`: Heizungskarte nur mit Vorlauf, Rücklauf und Pumpe.
- „K-Kopf: Chips mit Text“ und „FH-320: keine überlappenden Symbole“ sind in der CI wieder grün (dort fehlt Roboto,
  der Browser nimmt die breitere DejaVu Sans).
- Raumseite mit CO₂-Ampel: Farben nach Schwelle, kein Feld ohne Fühler oder Wert.
- Bedienprüfung „Rückblick“: Abfragen der Zähler, Umrechnung m³ → kWh, Kosten, Gas je Heizgradtag, ausgeschaltete Zähler.

## 4.1.1 – 2026-12-12

### Behoben
- Energie-Seite, Jahresansicht: Die Achsenbeschriftung „1,5 MWh“ ragte seit der Mindestschrift 12 px links über die Karte hinaus; der Rand für die Beschriftung ist jetzt breiter.

### Geändert
- Einstellungen: Den eingeklappten Teil „Erweitert“ gibt es nicht mehr, jeder Abschnitt zeigt alle Zeilen direkt an.

### Verbessert
- Grundriss, 3D-Ansicht: Das Dach ist keine gestrichelte Skizze mehr. Neuer Dachstil wählbar (Einstellungen → Haus → Grundriss):
  „Glasdach“ (Standard, bläulich durchsichtig mit leuchtenden Kanten, Sparren und First; das oberste Geschoss bleibt sichtbar)
  oder „Bauplan“ (durchgezogene Linien mit Sparren und betontem First). Gilt für alle Dachformen.

### Tests
- Bedienprüfung „grundriss“: Dachstil Glas/Bauplan, Sparren, First, Auswahl in den Einstellungen; Backend-Test für `dach_stil`.
- Bedienprüfung „Einstellungen“: alle Zeilen ohne Aufklappen sichtbar.

## 4.1.0 – 2026-12-12

### Neu
- Wandpanel: Option „Große Schrift“ (Einstellungen → Wandpanel, je Gerät auch unter „Verbundene Geräte“). Die Seiten
  werden etwa 15 % größer; Leiste und Bildschirmschoner bleiben, wie sie sind.
- Tastaturbedienung: Raumkacheln, Gerätekacheln, Energiekarten und Grundriss-Räume sind per Tab erreichbar und schalten
  mit Enter oder Leertaste; ein Fokusrahmen zeigt, wo man gerade ist.
- Seite „Pflege“ fasst Wartung und Batterien zusammen: oben die Wartungsaufgaben, darunter alle Batterien nach Ladestand.
  Die Zahl an der Navigation zählt fällige Aufgaben und kritische Batterien. Alte Adressen `/wartung` und `/batterien`
  sowie gespeicherte Startseiten führen auf die neue Seite.
- Alarme als Glocke mit Zähler oben rechts auf allen Geräten (Kopfzeile der Übersicht, Raumkopf, sonst über dem
  Seitentitel); der Eintrag „Alarme“ fällt aus der Leiste und aus dem Blatt „Mehr“.
- Einstellungen → Darstellung → „Navigation am Computer“: Seiten und Schnellzugriff der Leiste sortieren und
  ausblenden, „Standard“ stellt alles zurück. Gilt für alle Geräte, das Handy behält seine eigene Einstellung.
- Knöpfe zu Heizung und Lüftung im Kopf der Klima-Seite; der Knopf „Kameras“ steht jetzt immer im Kopf der
  Sicherheit-Seite. Die Sprünge bleiben zusätzlich als Schnellzugriff in der Leiste.
- Rückmeldung beim Schalten: Eine angetippte Kachel (auch Raum-, Listen- und Grundriss-Knöpfe) zeigt sofort
  „schaltet …“, bis sich der Zustand ändert. Reagiert das Gerät nach 5 Sekunden nicht oder meldet der Dienst einen
  Fehler, erscheint ein roter Hinweis mit dem Gerätenamen.
- Verbindungsabbruch: Ist die Verbindung zu Home Assistant getrennt, zeigen Panel und Dashboard-Karten das Banner
  „Verbindung getrennt, Stand hh:mm“, alle Werte sind abgegraut und Tippen schickt keine Befehle (sie würden sonst nach
  der Wiederverbindung nachgeholt). Gedacht vor allem fürs Wandpanel.
- Große Monitore (ab etwa 1500 px Inhaltsbreite): Seiten zweispaltig. Klima mit Räumen links und Luftqualität, Lüftung und
  Heizungs-Analyse rechts; Sicherheit mit Meldern und Fenstern links, Kameras und „Was war los?“ rechts; Raumseite mit Verlauf
  und Technik-Karten rechts neben den Gerätegruppen. Gilt auch in der Kompakt-Darstellung; darunter bleibt alles wie bisher.
- Energie: Karten paarweise (Strompreis neben Grundlast, Wasser & Gas neben Rückblick), Verlauf und Wallbox über die ganze Breite.
- Licht, Beschattung und Fenster & Türen: Etagen an großen Monitoren nebeneinander, ab etwa 2200 px drei Etagen.

### Behoben
- Raster auf Sicherheit, Licht, Batterien und Klima nutzten seit dem neuen Einstellungs-Layout dessen feste 260-px-Seitenspalte.

### Geändert
- Klima: Thermostate stehen mit Zustand und Soll − / + direkt in der Raumkachel; die eigenen Thermostat-Blöcke darunter entfallen.
- Wartung und Automationen an großen Monitoren ohne Höchstbreite von 980 px: Aufgaben links, Batteriewechsel rechts;
  kurze Automationen-Listen zweispaltig.

### Verbessert
- Lesbarkeit: keine Schrift mehr unter 12 px, Nebentexte (`--hv-faint`) deutlich kontrastreicher; in Dashboard-Karten
  folgen sie der sekundären Textfarbe des Themes statt der Farbe für deaktivierten Text.
- Screenreader: alle Knöpfe, die nur ein Symbol zeigen, haben eine Beschriftung (`aria-label`).
- „Bewegung reduzieren“ des Systems schaltet jetzt alle Animationen und Übergänge ab, nicht nur einzelne.

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 17–20 ms, Raumseite 12–15 ms, Licht 33–36 ms, Klima 22–25 ms, Energie 29–41 ms, Alarme 7 ms; hass-Setter Übersicht 23–34 µs, Unterseiten 0,3–30 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten. Gegenüber 4.0.0 (im selben Container gemessen: Übersicht 13–14 ms, Licht 24 ms) bauen Übersicht und Licht etwas länger auf (zusätzliche Attribute für Tastatur und Screenreader, Glocke, Rückmeldung beim Schalten); die übrigen Seiten liegen im Rahmen der Messschwankung.

### Tests
- Bedienprüfung „barrierearm“: Mindestschrift, Beschriftung der Symbolknöpfe, Fokusrahmen, Enter auf der Raumkachel,
  Bewegung reduzieren, Große Schrift nur am Wandpanel ohne Querscrollen.
- Bedienprüfung „Navigation am Computer“ (Reihenfolge, Ausblenden, Glocke, Sprünge in den Fachseiten); Wartung,
  Alarmmanager, Handy-Navigation und Kameras an Pflege und Glocke angepasst; Backend-Test für `nav_desktop`.
- Bedienprüfung „rueckmeldung_und_verbindung“: „schaltet …“, Hinweis nach 5 s und bei Fehler, Banner, abgegraute
  Werte, kein Schalten ohne Verbindung; Mock-Backend mit `svcMode` und `setConnected`.
- Bedienprüfung „aufteilung“: zweispaltige Seiten bei 1920 px, Thermostat in der Raumkachel, Reihenfolge unter der Schwelle,
  Umschalten beim Vergrößern des Fensters, Handy ohne seitliches Scrollen.

## 4.0.0 – 2026-12-10

### Neu
- Heizungskarte in der Übersicht auch ohne die Integration „Solarthermie“: Status, Solarleistung und Störung lassen sich
  in Einstellungen → Haustechnik → Heizung (Abschnitt „Solarthermie“) frei zuordnen. Der Status darf ein Text-Sensor oder
  ein Schalter/Binärsensor (z. B. Solarpumpe läuft) sein, die Leistung in W oder kW. Leere Felder nehmen wie bisher
  automatisch die Entitäten der Integration; eigene Einträge gehen vor.
- Kameras ohne UniFi Protect: Karte „Kameras“, Warnregel „Kameras“ (Kamera länger als 5 Minuten offline, alle Kameras
  nicht erreichbar), Hausmodus-Kopplung, Zeitleiste und Wanddisplay-Kachel funktionieren jetzt mit jeder Kamera
  (`camera.*`) in einem Raum. Den Privatsphäre-Schalter je Kamera findet die Visualisierung am Gerät der Kamera
  („privacy“/„privat“ im Namen) oder er wird in Einstellungen → Sicherheit → Kameras gewählt (an = Privatsphäre).
  Als Erkennungen zählen Bewegungsmelder am Gerät der Kamera. Festplatten-Warnung, Person/Tier/Paket und Sprünge in
  die Protect Visualisierung gibt es weiter nur mit UniFi Protect; mit Protect bleibt alles wie bisher.
- Lüftung auch ohne die Integration „Lüftung CW300“: unter Einstellungen → Haustechnik → Lüftung Modus (Auswahl oder
  Lüfter mit Voreinstellungen), Stellwert, Temperaturen, Störung, Filter, Stoßlüften und Bypass zuordnen oder das Label
  „Haus Lüftung“ vergeben. Welche Option „Aus“, „Abwesend“, „Normal“, „Intensiv“ und „Stoßlüften“ ist, lässt sich
  einstellen (sonst nach dem Namen geschätzt). Karte, Hausmodus-Kopplung, Luftqualität, Warnregel, Wartung, Heimkommen
  und Wanddisplay-Kachel nutzen die zugeordnete Anlage; mit CW300 bleibt alles wie bisher.
- Energie ohne Solar-Visualisierung: Netz und Speicher aus zwei getrennten Sensoren (Bezug/Einspeisung, Laden/Entladen) werden zu `sensor.haus_netzleistung` bzw. `sensor.haus_speicherleistung` mit Vorzeichen zusammengerechnet; ohne Verbrauchssensor rechnet die Integration den Hausverbrauch als `sensor.haus_hausverbrauch` (PV + Netz − Speicher). Einstellungen → Energie → Erweitert; Kopfzeile, Energie-Seite, Wanddisplays und Energiewacht nehmen die Sensoren automatisch, wenn nichts anderes eingestellt ist.
- Grundriss-Dach ohne Solar-Visualisierung: bis zu vier eigene PV-Strings mit Leistungssensor, kWp und Dachfläche (Einstellungen → Haus → Grundriss).

### Geändert
- „Speicher umkehren“ steht automatisch an, wenn die Speicher-Leistung aus dem Energie-Dashboard kommt (dort ist Entladen positiv); selbst gesetzt gilt weiter die eigene Wahl. Bestehende Einstellungen bleiben, wie sie sind.
- Mit der Solar-Visualisierung und mit Sensoren mit Vorzeichen bleibt alles wie bisher; die neuen Sensoren gibt es nur, wenn sie eingestellt sind.

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 13–21 ms, Raumseite 13 ms, Licht 31 ms, Klima 22 ms, Energie 25 ms, Alarme 9 ms; hass-Setter Übersicht 23–26 µs, Unterseiten 0,3–17 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten. Gegenüber 3.6.0 im Rahmen der Messschwankung gleich; die Energie-Seite baut wegen der frei zuordenbaren PV-Strings und des berechneten Hausverbrauchs etwas länger auf.

### Tests
- `test_post_ist_da` scheiterte in der CI: Der WebSocket-Client wurde vor dem Einrichten der Integration geöffnet, danach
  ließen sich `frontend`/`panel_custom` nicht mehr am HTTP-Router anmelden. Der Client öffnet jetzt erst nach dem Einrichten
  und meldet sich mit einem Token aus der gestellten Uhrzeit an (das Token des Fixtures gilt vor der echten Uhrzeit nicht).
- Bedienprüfung „uebersicht_technik“: eigene Felder ohne Integration (Lädt/Ruhe, Leistung in W, Störung) und Platzhalter
  mit den Entitäten der Integration.
- Backend: Kameras ohne Protect (Erkennung, Schalter automatisch und gewählt, Warnregel, Hausmodus, Zeitleiste).
- Bedienprüfung: Einstellungen und Karte ohne Protect.
- Backend: Label-Zuordnung, eingestellte Entitäten, Modus-Schätzung, Hausmodus mit Auswahl und Lüfter (fan), CW300 hat Vorrang.
- Bedienprüfung `lueftung_frei`: Karte und Modusknöpfe mit fremder Auswahl bzw. Lüfter, eigene Modus-Zuordnung, Abschnitt ohne Anlage.
- Backend: Rechen-Sensoren (Umrechnung kW, Vorzeichen, nicht verfügbar, Abwählen, Label und Energie-Dashboard als Quelle), eigene PV-Strings im Grundriss.
- Backend: `test_post_ist_da` öffnet den Websocket-Client erst nach der Einrichtung (Token aus der eingefrorenen Zeit) (schlug in der CI je nach Reihenfolge mit „frozen router“ fehl, auch auf main).
- Bedienprüfungen: Speicher aus dem Energie-Dashboard automatisch umgekehrt und vom Nutzer änderbar; Rechen-Sensoren auf der Energie-Seite und in den Einstellungen, eigene PV-Strings auf dem Dach.

## 3.6.1 – 2026-12-09

### Neu
- Heizungs-Analyse auf der Klimaseite: wertet die letzten 30 Heiztage aus (Raumabweichung vom Soll je Außenklasse,
  Auskühlung in der Heizpause, Zeit bis der Raum wieder im Ziel ist) und empfiehlt Heizkurve steiler/flacher oder
  Niveau anheben/absenken, Heizpause früher beenden oder früher beginnen und den Abgleich einzelner Heizkreise.
  Jede Empfehlung kommt zusätzlich als Hinweis (Regel „Heizungs-Empfehlungen“).
- Einstellungen → Haustechnik → Heizung: Heizpause nachts (Standard 22–5 Uhr, gleiche Zeit = keine Pause).

### Tests
- Backend: Kennzahlen je Tag, Empfehlungen, Einstellungen und Auswertung mit echtem Recorder samt Hinweis.
- Bedienprüfung `heizanalyse`: Karte, Tabelle, „Neu“, zu wenig Daten, Heizpause und Regel in den Einstellungen.

## 3.6.0 – 2026-12-09

### Neu
- Wanddisplay: Die Seite „Termine“ heißt jetzt „Heute“ und zeigt oben rechts das Wetter des Tages (Symbol, Temperatur
  jetzt, Tief und Hoch, Regen bis Mitternacht), darunter Müll und Termine von heute und morgen (neuer Bereich `heute`,
  braucht Firmware 0.12.0; ältere Firmware zeigt die Liste weiter ohne Wetterzeile).
- Einkaufsliste und Pinnwand: neue Seite „Listen“ aus den To-do-Listen von Home Assistant. Einkauf zum Abhaken mit
  Eingabefeld und „Zuletzt gekauft“ als Vorschlägen (schon Gekauftes wird wieder geöffnet statt doppelt angelegt),
  Pinnwand als bunte Zettel (× entfernt nach Rückfrage), weitere Listen zum Abhaken mit „Erledigte entfernen“.
  Die Art je Liste steht unter Einstellungen → Darstellung → Einkauf und Pinnwand; ohne Einstellung nach dem Namen.
- Karte „Einkauf“ auf der Übersicht (offene Einkäufe zum Abhaken, leer ausgeblendet), „Einkauf 3“ in der Kopfzeile
  und „Einkaufsliste: Milch, Brot +2“ im Bildschirmschoner; alles einzeln abschaltbar.
- Karte „Grundlast & Stromfresser“ auf der Energie-Seite: Grundlast jeder Nacht (ruhigste Stunde zwischen 0 und 5 Uhr,
  aus der Langzeitstatistik wie im Energie-Dashboard), Verlauf der letzten 30 Nächte mit Schnitt, Vergleich der letzten
  3 Nächte mit den 4 Wochen davor und die 5 größten Verbraucher heute bzw. gestern mit Kosten.
- Warnregel „Grundlast“ (Hinweis): meldet, wenn die Grundlast der letzten 3 Nächte deutlich über den 4 Wochen davor liegt.
- PV-Ertrag gegen Prognose: Zeile „heute bisher … von … kWh erwartet“ in der Vorhersage-Karte, farbig bei Abweichung.
- Warnregel „PV-Ertrag“ (Warnung): Ertrag deutlich unter der Stundenprognose bis jetzt, oder die Anlage liefert
  30 Minuten lang nichts, obwohl Leistung erwartet ist.
- Einstellungen → Energie → „Grundlast und PV-Ertrag“: beide Regeln mit Hausmodi und Schwellen unter „Erweitert“.
- Push-Meldungen je Person: Handys werden automatisch über die Companion-App den Personen zugeordnet (von Hand
  änderbar). Je Person einstellbar sind Stufen, „nur wenn zuhause“ bzw. „nur wenn unterwegs“, Themen (unter
  „Erweitert“) und eine Ruhezeit nach Uhrzeit oder solange der Hausmodus „Nacht“ ist. In der Ruhezeit kommen
  Warnungen und Hinweise lautlos an, Alarme immer laut; nicht quittierte Alarme eskalieren weiter an alle.
  Dienste ohne Person (z. B. Telegram) stehen als „Weitere Empfänger“ zur Wahl.
- Heimkommen (Einstellungen → Sicherheit → Heimkommen): erkennt aus dem GPS-Standort, wer gerade nach Hause kommt,
  und schätzt die Ankunft (ein Fahrzeit-Sensor wie Waze hat Vorrang). Schild „10′“ am Personenbild in der Kopfzeile,
  Hinweis im Bildschirmschoner und Popup „… kommt heim“ an den Wanddisplays (ohne neue Firmware). Ab der
  eingestellten Minutenzahl gibt es auf Wunsch eine leise Push-Meldung an alle, die zuhause sind, und je Person
  werden Szenen, Lichter, Schalter oder Skripte eingeschaltet und die Lüftung auf einen Modus gestellt,
  standardmäßig nur, wenn niemand zuhause ist. Alarmanlage und Türschloss werden nie automatisch geschaltet.
- Luftqualität je Raum: CO₂- und VOC-Fühler als Ampel (grün unter 1.000 ppm, gelb bis 1.400, rot darüber; VOC nur bei ppb oder µg/m³) in den Raumkacheln der Seite „Klima“, auf der Raumseite und in der neuen Karte „Luftqualität“ mit dem schlechtesten Raum. Grenzen unter Einstellungen → Haustechnik → Luftqualität.
- Hinweis „Jetzt lüften, ca. 10 min“ in der Raumkachel bei CO₂ gelb oder rot oder bei über 60 % Feuchte, wenn die Außenluft spürbar trockener ist; „Fenster schließen“, wenn ein Fenster länger als 15 Minuten offen ist und der Raum 2° kälter wurde (Backlog 32). Mit Lüftung CW300 gibt es dort den Knopf „Stoßlüften“.
- Warnregel „Luftqualität“: CO₂ 15 Minuten rot meldet einen Hinweis (nur im Hausmodus Zuhause, nicht bei offenem Fenster).
- Lüftung CW300 bei schlechter Luft hochschalten (Schalter, Standard aus): von „Normal“ auf „Intensiv“, solange ein Raum rot ist, danach zurück auf „Normal“.
- Warnregel „Kühlgerät zu warm“: Kühlschrank über 8 °C, Gefriergerät über −12 °C (Fühler nach Namen oder Label
  „Haus Kühlgerät“), erst nach 30 Minuten über der Grenze.
- Warnregel „Frostgefahr“: unter 3 °C in Garage, Keller, Gartenhaus, Werkstatt und Ähnlichem bzw. Bereichen und
  Fühlern mit Label „Haus Frost“.
- Warnregel „Hitze im Raum“ (Hinweis, Hausmodus Zuhause): Innenräume über 28 °C. Alle Grenzen und die Wartezeit unter
  Einstellungen → Warnungen → Erweitert, Sensoren wählbar wie bei den anderen festen Regeln.
- Briefkasten „Post ist da“: Öffnet der Kontakt am Briefkasten (Name oder Label „Haus Briefkasten“), zeigen Kopfzeile
  und Bildschirmschoner „Post ist da · Uhrzeit“, dazu ein Hinweis mit Push und Popup am Display; am Display auch im
  Schoner (Glocke, ohne neue Firmware). Weg nach Tippen auf den Knopf („geleert“), beim Öffnen der Entnahmeklappe
  (Name mit Entnahme oder Tür) oder am nächsten Tag.
- Wartung nach Betriebsstunden: Eine Aufgabe wird nach Zeit, nach Betriebsstunden oder nach dem fällig, was zuerst
  eintritt. Die Stunden liefert ein Stundenzähler (Sensor in h, z. B. über den HA-Helfer „Verlaufsstatistik“);
  „Erledigt“ merkt sich den Zählerstand. Beim Wählen des Zählers wird der aktuelle Stand als Startstand übernommen.
- Lüftungsfilter der CW300 als feste Aufgabe auf der Seite „Wartung“ (abschaltbar in Einstellungen → Haustechnik →
  Wartungsplaner): Laufzeit und Wechselintervall kommen von der Lüftung, „Erledigt“ setzt nach einer Rückfrage die
  Filterlaufzeit an der Lüftung zurück, „Rückgängig“ stellt sie wieder her.

### Geändert
- Seite „Heute“ am Wanddisplay: Die Termine von heute stehen ohne eigene Überschrift oben, nur „Morgen“ bekommt eine.
- Die Wanddisplays holen die Stunden-Solarprognose über dieselbe Funktion wie die neue Regel (`energiewacht.py`).
- Die bisherige Empfängerliste der Push-Meldungen wird beim ersten Öffnen der Einstellungen auf Personen und
  weitere Empfänger umgestellt; bis dahin gilt sie unverändert weiter.
- Entwarnen und Entfernen einer Push-Meldung geht nur an die Handys, die sie bekommen haben.
- Fühler von Kühl- und Gefriergeräten zählen nicht mehr als Raumtemperatur.
- Die Meldung „Filter wechseln“ der Lüftung kommt jetzt aus der Wartung („Wartung fällig · Lüftungsfilter (CW300)“);
  die Regel „Lüftung“ meldet nur noch Störungen, solange die feste Aufgabe eingeschaltet ist.

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 12–14 ms, Raumseite 11 ms, Licht 23–31 ms, Klima 20–23 ms, Energie 19–22 ms, Alarme 6 ms; hass-Setter Übersicht 22–26 µs, Unterseiten 0,5–21 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten. Gegenüber 3.0.0 im Rahmen der Messschwankung gleich; die Energie-Seite baut wegen der neuen Karte „Grundlast & Stromfresser“ etwas länger auf.

### Tests
- Wetterzeile der Seite „Heute“ (Tagesvorhersage bzw. restliche Stunden, Regenbeginn) und Termine ohne Überschrift „Heute“.
- Bedienprüfungen „listen“ (Seite, Karte, Kopfzeile, Schoner, Einstellungen, Handy) mit To-do-Listen im Test-Backend;
  Backend-Test für die geprüften Einstellungen.
- Backend: Grundlast je Nacht, Anstiegsregel, PV-Prognose bis jetzt, Quellen aus dem Energie-Dashboard, Regeln mit
  Entwarnung und „PV liefert nichts“, dazu Grundlast und Stromfresser aus dem echten Recorder.
- Bedienprüfungen: Gruppe „grundlast“ (Karte, Umschalter Heute/Gestern, Vorhersage-Zeile, Einstellungen).
- Backend: Empfänger je Person, Ruhezeit, Themen, Ort, alte Empfängerliste, Heimkommen mit GPS und Fahrzeit-Sensor.
- Bedienprüfungen: Push je Person, Schild am Personenbild, Abschnitt „Heimkommen“.
- Backend: Ampel, Warnregel mit Verzögerung und Entwarnung, Kopplung an die Lüftung; Bedienprüfungen der Gruppe „luft“.
- Backend: Temperaturregeln (Grenzen, Wartezeit, Entwarnung), Briefkasten (Einwurf, Entnahme, Befehl, Tageswechsel).
- Bedienprüfungen „warnregeln“: Knopf in der Kopfzeile, Schoner, Meldungen, Einstellungen.
- Backend: Betriebsstunden (Zählerstand, Zurücksetzen des Zählers, „beides“), Erledigt mit Zählerstand, CW300-Filter
  zurücksetzen und wiederherstellen, keine doppelte Filtermeldung. Bedienprüfungen: Abschnitt „Wartung nach Betriebsstunden“.

## 3.5.3 – 2026-12-09

### Behoben
- Grundriss-Editor: In den Einstellungen ausgeblendete Bereiche fehlten in der Raumliste (und Etagen, deren Bereiche alle ausgeblendet sind, in der Etagenauswahl). Der Editor zeigt jetzt wie „Etagen & Bereiche“ alle Bereiche aus Home Assistant.

### Tests
- Bedienprüfung `grundriss_ausgeblendet`: ausgeblendeter Bereich erscheint im Editor.

## 3.5.2 – 2026-12-08

### Behoben
- Grundriss: Die Bewegungsspur läuft durch die gesetzten Türen und nicht mehr durch Wände. Die Mitte einer gemeinsamen Wand
  dient nur noch als Ersatz für Räume ganz ohne gesetzte Tür (vorher z. B. Flur → Abstellraum → durch die Wand ins Gäste-WC).

### Tests
- Bedienprüfung: Spur nimmt die Tür des Zielraums, nicht die Wand des Nachbarraums.

## 3.5.1 – 2026-12-08

### Behoben
- Grundriss, 3D-Ansicht: Der Stapel aus Etagen und Dach passt jetzt vollständig in seinen Rahmen. Der Rahmen reicht bis
  zum unteren Seitenrand, und der Stapel wird bei Bedarf verkleinert und mittig ausgerichtet (auch mit Zeitreise-Leiste
  und bei geänderter Fenstergröße).

### Tests
- Bedienprüfung: 3D-Stapel mit Dach liegt ganz im Rahmen.

## 3.5.0 – 2026-12-08

### Neu
- Grundriss: In der Etage zoomen per Mausrad, zwei Fingern, Doppeltipp oder Knöpfen +/−; gezoomt verschiebt Ziehen den
  Ausschnitt, „Ganze Etage“ setzt zurück. Beschriftungen und Symbole behalten dabei ihre Größe.
- Grundriss 3D: PV-Anlage auf dem skizzierten Dach. Die Strings der Solar-Visualisierung (kWp, Ausrichtung) liegen als Modulraster auf der passenden Dachfläche (Anzahl der Module nach kWp), ohne Solar-Visualisierung ein Feld mit der erkannten PV-Leistung. Die Module leuchten je String gelb nach Leistung im Verhältnis zu den kWp, darüber steht die Leistung; ohne Ertrag bleiben sie dunkelblau. Läuft in der Zeitreise mit, Tipp öffnet die Solar-Visualisierung (sonst die Detailansicht des PV-Sensors).
- Einstellungen → Haus → Grundriss: Schalter „PV-Anlage auf dem Dach“ (Standard an), „Norden im Plan“, Dachfläche je String (automatisch oder Himmelsrichtung) und ohne Solar-Visualisierung die Anlagenleistung in kWp.

### Geändert
- Grundriss: Am breiten Monitor öffnet die Seite in der 3D-Ansicht. Ein Tipp auf eine Etage (oder ihr Reiter) zeigt nur
  diese Etage; Knopf „3D“ führt zurück. Handy und Wandpanel bleiben bei einer Etage.

### Tests
- Bedienprüfungen für 3D als Standard, Etage allein nach Tipp/Reiter und Zoom (Knöpfe, Rad, Verschieben ohne Raumwechsel).
- Bedienprüfungen für die PV auf dem Dach (Feld ohne Strings, Strings je Ausrichtung, Leistung live, Norden, Fläche von Hand, Walmdach, Schalter) und Backend-Prüfung der neuen Layout-Werte.

## 3.4.1 – 2026-12-08

### Neu
- Grundriss: Alle Etagen werden an den Außenmauern ausgerichtet und erscheinen gleich groß und deckungsgleich (beim
  Wechseln, nebeneinander, in der 3D-Ansicht und mit Dach), unabhängig von Format, Größe und Rand der Bilder.
  Der Rahmen der Außenmauern kommt automatisch aus den Innenräumen; im Editor lässt er sich mit dem neuen Werkzeug
  „Außenmauern“ je Etage aufziehen („Automatisch“ setzt ihn zurück). Der Plan zeigt nur noch den gezeichneten Bereich plus Rand.

### Tests
- Bedienprüfung „GR-Mauern“: gleiche Größe und Lage bei unterschiedlichen Bildern, gesetzter Rahmen, 3D, Editor-Werkzeug.
- Backend: Feld `walls` im Layout wird geprüft und begrenzt.

## 3.4.0 – 2026-12-08

### Neu
- Grundriss: Neues Editor-Werkzeug „Türen“. Ein Tipp auf die Wand zwischen zwei Räumen setzt eine Tür, ein Tipp auf die Tür entfernt sie. Bei einem SVG-Plan werden Türen (Türbögen und Elemente mit „Tür“/„door“ im Namen) erkannt und zum Übernehmen vorgeschlagen. Mit „Treppe“ lässt sich je Etage die Treppe markieren.
- Grundriss: Die Bewegungsspur erkennt Etagenwechsel. Sie läuft zur Treppe und zeigt dort „↑ OG 12:03“, auf der anderen Etage beginnt sie mit „von EG“ an der Treppe; ohne gesetzte Treppe steht die Markierung am Melder. In der 3D-Ansicht verbindet eine senkrechte Linie die Etagen.
- Grundriss: Die 3D-Ansicht zeigt über der obersten Etage ein skizziertes Dach (halbtransparente Flächen mit gestrichelten Kanten) über dem Rechteck, das die Räume umschließt. Der Knopf „Dach“ blendet es ein und aus und merkt sich die Wahl je Browser. In Einstellungen → Haus → Grundriss lassen sich das Dach abschalten, die Dachform wählen (Satteldach, Walmdach, Pultdach, Flachdach) und der First drehen.
- Grundriss: neue Bilddarstellung „Nur Mauern“ (Editor je Etage). Weiße und fast weiße Flächen des Bildes werden
  durchsichtig, die Mauern erscheinen in der Textfarbe des Themas; auch im Editor.

### Behoben
- Grundriss: Die Zeitreise ruckelt in der 3D-Ansicht nicht mehr. Das Grundrissbild liegt jetzt als eigene Ebene unter dem Plan und wird nicht mehr bei jedem Schritt neu gezeichnet (im Test mit einem detailreichen SVG-Plan sank die Zeichenarbeit beim Abspielen von rund 9 s auf 0,07 s je 5 s).
- Grundriss: Beim Ein- und Ausschalten von Zeitreise oder 3D und beim Etagenwechsel blitzt das Bild nicht mehr kurz leer auf, ein bereits geladenes Bild steht sofort im Plan.
- Grundriss: Das Pulsieren bei Bewegung und die Verbindungslinien der 3D-Ansicht erzwingen keine zusätzliche Neuberechnung des Layouts mehr.

### Verbessert
- Grundriss: Die Bewegungsspur führt von Melder zu Melder (platzierter Bewegungsmelder, sonst Raummitte) und über den kürzesten Weg durch die Türen statt quer durch die Wände. Ohne gesetzte Tür nimmt sie die Mitte der gemeinsamen Wand, ganz ohne Verbindung eine gestrichelte Linie. Bewegungen auf anderen Etagen unterbrechen die Linie, statt Räume fälschlich direkt zu verbinden.

### Tests
- Bewegungsspur durch gesetzte Türen, Ersatz an der gemeinsamen Wand, gestrichelt ohne Weg, Etagenwechsel mit Treppe, Markierung und 3D-Linie; Editor: Türen setzen, entfernen, aus dem SVG erkennen und übernehmen, Treppe setzen und entfernen; Backend prüft `doors`.
- Dach in der 3D-Ansicht: Lage über den Räumen, alle Dachformen, „First drehen“, Knopf „Dach“, Schalter; Backend prüft `dach_form` und `dach_dreh`.
- Bedienprüfung „grundriss“: Darstellung „Nur Mauern“ speichern und als Filter am Plan anzeigen.
- Grundriss: Bild nach Neuaufbau sofort gesetzt und als eigene Ebene unter dem Plan.

## 3.3.0 – 2026-12-08

### Neu
- Grundriss: Außenbereiche. Bereiche der Außen-Etage (Garten, Carport …) lassen sich auf jedem Etagenplan markieren, sie erscheinen schraffiert und ohne Temperaturfarbe. PV, Speicher und Wallbox lassen sich als Symbole frei auf den Plan setzen (Editor: „PV, Speicher, Wallbox“), mit Leistung bzw. Ladestand daneben.
- Grundriss: Verbrauch je Raum (Summe der Leistungssensoren, ab 5 W) unter der Temperatur und Energiefluss als Linien von PV bzw. entladendem Speicher zu jedem Raum über 100 W, die Dicke richtet sich nach der Leistung. Am Wandpanel sind die Linien unbewegt.
- Grundriss: Knopf „Abweichung/Spanne“ auf der Seite Grundriss zeigt die Tagesspanne je Raum (Max − Min der letzten 24 h, 4 Farbstufen, mit Tiefstwert). Der Verlauf wird alle 15 Minuten erneuert.
- Grundriss: Ein langer Tipp (am Monitor Rechtsklick) auf einen Raum öffnet ein Menü mit seinen Szenen, „Licht aus“ und „Raum öffnen“. Dazu kommt ein Knopf „Alles aus“ je Etage, der alle Lichter der Etage ausschaltet (Rückfrage wie im Schnellzugriff).
- Grundriss: Die Bewegungsspur zeigt die letzten Bewegungen (15 Minuten, höchstens 8 Schritte) als verblassende Linie von Raum zu Raum.
- Grundriss: 3D-Ansicht auf breiten Bildschirmen (nicht am Wandpanel). Alle Etagen liegen schräg übereinander und zeigen ihren Live-Zustand, ein Tipp holt eine Etage nach vorn.
- Jede dieser Erweiterungen lässt sich in Einstellungen → Haus → Grundriss einzeln abschalten (Standard: an).

### Tests
- Bedienprüfungen „grundriss_erweiterungen“ (alle sechs Erweiterungen samt Schalter), Backend-Test der Schalter im Layout.

## 3.2.0 – 2026-12-08

### Neu
- Grundriss mit Live-Zuständen: ein offenes, frei platziertes Fenster bzw. eine Tür leuchtet als rotes Stück der nächsten Wand, Licht erscheint als warmer Schein um die platzierte Leuchte (sonst über den ganzen Raum, Stärke nach Helligkeit), Bewegung lässt die Raumfläche einmal pulsieren.
- Grundriss: weitere Gerätearten frei platzierbar: Rollläden mit Stellung (Tipp öffnet den Schieberegler), Rauch- und Wassermelder (bei Alarm rot blinkend, der Raum pulsiert rot; ohne Platz nur bei Alarm in der Symbolreihe), Steckdosen (Tipp schaltet, Leistung daneben) und Heizkreise (orange, wenn sie heizen).
- Grundriss: Räume mit Warnung färben sich orange, mit Alarm pulsieren sie rot; über dem Plan steht der offene Alarm mit „Quittieren“.
- Zeitreise auf der Seite „Grundriss“: die letzten 24 Stunden mit Schieberegler (5-Minuten-Schritte) oder per Abspielen im Plan ansehen, Warnungen als Marken auf der Leiste.
- Wandpanel: bei einem neuen Alarm springt es auf den Grundriss mit der Etage des betroffenen Raums und bleibt dort ohne Bildschirmschoner, bis jemand quittiert (Einstellungen → Geräte → Wandpanel: „Bei Alarm Grundriss zeigen“, Standard an).
- Updates ohne Neustart: Ändert ein Update (HACS) nur die Oberfläche, übernimmt die Integration die neuen Dateien
  selbst, ohne Home Assistant neu zu starten. Wandpanels laden von selbst neu, andere Browser zeigen einen Hinweis mit
  Knopf „Neu laden“. Ändert es auch das Backend, erscheint unter Reparaturen „Neustart nötig“.

### Geändert
- Übersicht „Spalten“: Die Temperatur-Punkte vor den Räumen nutzen dieselbe Farbskala wie die Raumflächen im
  Grundriss (Abweichung vom Soll des Thermostats in fünf Stufen, ohne Thermostat Wohlfühlbereich 20–23 °C).

### Tests
- Bedienprüfungen „GR-Live“, „GR-Geräte“, „GR-Zeit“ und „GR-Alarm“ (Gruppe grundriss).
- Bedienprüfung: Farbe der Temperatur-Punkte in der Spalten-Ansicht.
- Backend: Fingerabdruck ohne Versionsnummer, Umstellen auf die neue Adresse samt Panel, Karten-Lader und Abo,
  Reparaturhinweis bei geändertem Backend.

## 3.1.0 – 2026-12-07

### Neu
- Grundriss: Lampen, Fenster und Türen, Bewegungsmelder und Kameras lassen sich im Editor (Werkzeug „Geräte“) frei an ihre echte Stelle im Plan setzen und verschieben; sie rasten an Wänden ein. Platzierte Geräte zeigen ihren Zustand am eigenen Symbol (Licht gelb, offen rot, Bewegung pulsierend), ein Tipp auf eine Lampe schaltet nur diese. Nicht platzierte bleiben in der Symbolreihe unter dem Raumnamen.

### Geändert
- Grundriss: Raumfarbe nach Abweichung vom Soll des Thermostats im Raum in fünf Stufen (grün im Ziel ±0,5°, türkis/blau zu kühl, gelb/orange zu warm, je weiter weg desto kräftiger); ohne Thermostat gilt der Bereich 20–23 °C. Die Abweichung steht als Zahl unter der Temperatur, ein heizender Raum zeigt eine Flamme.

### Tests
- Bedienprüfungen „grundriss“: Farbe nach Soll-Abweichung, platzierte Geräte (Zustand, Symbolreihe, Licht einzeln), Editor (setzen, ziehen, vom Plan nehmen); Backend: Prüfung der `items`.

## 3.0.1 – 2026-12-07

### Behoben
- Display-Firmware aus GitHub: Große Dateien (`haus-display.factory.bin`) wurden nur bis zum ersten Block gelesen und
  deshalb mit „Prüfsumme falsch“ verworfen; jetzt wird die ganze Datei geladen.

### Tests
- Firmware-Download mit in Blöcken gelieferter Antwort.

## 3.0.0 – 2026-12-07

### Neu
- Display-Firmware aus GitHub: Home Assistant lädt die Firmware der Wanddisplays selbst aus den Releases von
  ha-haus-display, kurz nach dem Start und dann alle 6 Stunden (nur mit Display) sowie per Knopf „Nach Firmware
  suchen“ in Einstellungen → Displays. Geprüft werden Version, Protokoll und Prüfsummen; ohne Internet bleibt die
  zuletzt geladene Firmware. Flashen im Browser und Update-Entität nutzen die geladene Datei.
- Wanddisplay, Seite „Wetter“ (Firmware ab 0.11.0): Temperatur, Regen und PV-Prognose der nächsten 12 Stunden als
  kleine Kurven; Tipp aufs Wetter der Startseite öffnet sie. Einschalten unter Einstellungen → Displays → Seiten.
- Wanddisplay, Seite „Haus“ (Firmware ab 0.11.0): „Was war los?“ mit den letzten Ereignissen (Klingel, Türen und
  Schlösser, Kamera-Erkennungen, Alarme) unter den Meldungen.
- Grundriss je Etage: Bild des Grundrisses hochladen (PNG, JPG, WebP, SVG) oder ohne Bild auf einem Raster zeichnen
  und die Räume als Flächen markieren (Einstellungen → Haus → Grundriss). Rechteck aufziehen, Vieleck Ecke für Ecke
  oder bei SVG eine Fläche per Klick übernehmen; Ecken rasten an Raster und Nachbarräumen ein und lassen sich
  verschieben. Darstellung des Bildes je Etage: gedimmt, Original oder invertiert.
- Seite „Grundriss“ mit Etagen-Reitern (am Handy wischen, am breiten Monitor zwei Etagen nebeneinander): Temperatur
  als Flächenfarbe (abschaltbar), offene Fenster, Licht, Bewegung, Kameras. Tipp auf den Raum öffnet die Raumseite,
  aufs Licht schaltet das Raumlicht, auf die Kamera öffnet das Livebild (Protect Visualisierung bzw. Details).
- Grundriss als fünfte Variante der Übersicht (in Kompakt und Komfort) und als Startseite je Gerät, etwa fürs Wandpanel.

### Behoben
- **Einstellungen:** Eingeklappte Bereiche der Seitenleiste zeigen wieder die Warnzeichen des Einrichtungs-Checks ihrer Abschnitte (fehlten seit 2.10.0).

### Geändert
- **Home Assistant ab 2026.12.0** (`hacs.json`, README). Ältere Versionen bekommen das Update in HACS nicht mehr angeboten.
- **Altlasten aus der 1.x-Zeit entfernt** (nicht abwärtskompatibel):
  - Link-Modus „haus“ aus 0.10.0 und der alte Schalter `embed: false` werden nicht mehr umgerechnet; Links ohne gültigen Modus gelten als „Original mit Haus-Farben“.
  - Die frühere feste Regel „Wetter“ unter Warnungen wird nicht mehr auf den Schalter der Wetterwarnungen umgestellt.
  - `haus_visualisierung/save` nimmt nur noch `changes` (geänderte Einstellungen), nicht mehr den ganzen Stand als `layout`.
  - Kein Hinweis mehr auf Firmware vor 0.3.0 (Update nur per USB) im Update-Eintrag der Wanddisplays.
  - Wettervorhersage nur noch über das Abo `weather/subscribe_forecast`, nicht mehr aus dem Attribut `forecast`.
- `display.py` nach Themen geteilt: Schnittstelle und Hilfen bleiben in `display.py`, `DisplayHub` steht in `display_hub.py` mit den Teilen `display_daten.py`, `display_inhalte.py`, `display_meldungen.py` und `display_tippen.py`.
- Die Integration liefert keine Display-Firmware mehr mit (Ordner `firmware/` entfällt, das ZIP wird kleiner). Die erste
  Einrichtung eines Displays braucht einmal Internet. Firmware-Adresse jetzt `/haus_visualisierung_firmware/<version>/`.

### Verbessert
- **Stile je Modul nachgeladen:** `stile.js` enthält nur noch die gemeinsamen Stile (≈ 74 statt ≈ 117 kB). Die Stile einzelner Seiten und Karten (Alarmmanager, Haustechnik, Energie, Klima, Einstellungen, Bildschirmschoner, Klingel, Wartung, Automationen u. a.) stehen im jeweiligen Modul und kommen erst in die Seite, wenn das Modul etwas anzeigt. Der erste Aufbau des Panels muss damit deutlich weniger CSS verarbeiten.

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 12–14 ms, Raumseite 11 ms, Licht 19 ms, Klima 21 ms, Energie 12 ms, Alarme 6 ms; hass-Setter Übersicht 22–24 µs, Unterseiten 0,3–18 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten. Gegenüber 2.10 im Rahmen der Messschwankung gleich oder schneller; die Modul-Stile werden erst mit ihrer Seite geladen.

### Tests
- Bedienprüfung „Warnzeichen am eingeklappten Bereich“; Backend-Tests speichern über `changes` (Hilfe `aenderungen` in `tests/backend/hilfen.py`), Prüfungen der entfernten Umrechnungen angepasst.
- Firmware aus GitHub (neueste passende Version, anderes Protokoll, falsche Prüfsumme, ohne Internet, Zwischenspeicher),
  Seite „Wetter“ und „Was war los?“ im Backend; Zeile „Firmware“ mit „Nach Firmware suchen“ in den Bedienprüfungen.
- Bedienprüfungen „grundriss“ (Seite, Farben, Licht, Kamera, Reiter, Wischen, Übersicht, Editor mit Rechteck, Vieleck,
  Einrasten, Ecke ziehen, SVG-Upload und „Aus SVG“) und Backend-Tests für Prüfung, Hochladen, Ausliefern und Aufräumen.

## 2.10.1 – 2026-12-06

### Geändert
- **CHANGELOG-Einträge als eigene Dateien:** Jeder Pull Request legt seinen Eintrag als Datei in `changelog.d/` ab statt im `CHANGELOG.md`. Der Release-Workflow (`scripts/bump_version.py`) fasst die Dateien nach Überschrift zusammen, schreibt sie unter der neuen Version ins `CHANGELOG.md` und löscht sie. Ein noch vorhandener Abschnitt „Unveröffentlicht“ wird mit übernommen. Damit entfallen die Konflikte im CHANGELOG beim Mergen mehrerer PRs. Vorschau: `python3 scripts/changelog.py`.
- **Seitenleiste der Einstellungen schlanker:** Sichtbar sind nur noch die Bereiche (Haus, Sicherheit, …); ausgeklappt ist allein der Bereich, in dem man gerade ist. Die Kurzinfo unter den Abschnitten (z. B. „3 ausgeblendet“, „keine“) entfällt. Am Handy klappt ein Tipp auf einen Bereich ihn in der Liste auf, der Abschnitt öffnet sich mit dem Tipp darauf.

### Tests
- `scripts/check_version.py` (CI und `tests/changed.py`) prüft die Dateien in `changelog.d/` auf erlaubte Überschriften und Aufbau. Backend: Zusammenfassen, Einfügen unter der neuen Version, Löschen der Dateien und Fehlerfälle von `bump_version.py`.
- Bedienprüfungen: nur der aktuelle Bereich ausgeklappt, Wechsel klappt den alten ein, keine Kurzinfo; Handy: Bereich aufklappen, dann Abschnitt öffnen.

## 2.10.0 – 2026-12-06

### Neu
- **Übersichtlichere Navigation auf dem Handy:** Unten stehen nur noch feste Seiten mit großen, beschrifteten Knöpfen und ein Knopf „Mehr“. „Mehr“ öffnet ein Blatt mit allen übrigen Seiten, Verknüpfungen (Solar, Kameras …) und den Einstellungen als Kacheln, mit den Zählern für Alarme und Wartung; liegt „Alarme“ dort, trägt „Mehr“ den Zähler. Ist eine Seite aus dem Blatt offen, ist „Mehr“ markiert. Am Computer bleibt die Leiste links unverändert.
- **Einstellungen → Darstellung → „Navigation auf dem Handy“:** 4 bis 8 feste Seiten (Standard 4: Übersicht, Licht, Klima, Sicherheit), die Seite je Platz frei wählbar; wer eine schon belegte Seite wählt, tauscht die Plätze. Ist eine gewählte Seite nicht verfügbar (z. B. Energie ohne Daten), rückt die nächste nach. Ab 6 festen Seiten zeigt die Leiste nur Symbole, beschriftet ist die aktive Seite.
- **HA-Seitenleiste auch am großen Bildschirm einklappbar:** Ist im HA-Profil „Seitenleiste immer ausblenden“ eingeschaltet, zeigt die Übersicht oben links den Menüknopf (drei Striche) wie am Handy; das Layout für große Bildschirme bleibt erhalten. Bisher fehlte der Knopf dort, und ältere HA-Versionen schalteten auf das Handy-Layout um.

### Geändert
- **Einstellungen mit Seitenleiste:** Links stehen acht Bereiche (Haus, Sicherheit, Benachrichtigen, Energie, Haustechnik, Geräte & Displays, Darstellung, System) mit ihren Abschnitten, jeweils mit Kurzinfo, Punkt für ungespeicherte Änderungen und Warnzeichen aus dem Einrichtungs-Check. Rechts steht immer nur der gewählte Abschnitt. Am Handy erscheint erst die Liste, ein Tipp öffnet den Abschnitt, „Alle Einstellungen“ führt zurück.
- „Energie & Technik“ ist geteilt in **Energie** (Energie, Vorhersage, Strompreis, Wallbox) und **Haustechnik** (Heizung, Lüftung, Wasser und Gas, Haushaltsgeräte, Beschattung, Wetterwarnungen, Wartung); Einrichtungs-Check und Sicherungen stehen im eigenen Bereich **System**.
- Der Kopf der Einstellungen entfällt: Hinweissatz zum Speichern, Suche, „Alle aufklappen“ und Sprungleiste.
- Adressen wie `einstellungen/wallbox` öffnen direkt einen Abschnitt; „Aufgaben bearbeiten“ (Wartung), „Kalender wählen“ und die Knöpfe im Einrichtungs-Check führen zum passenden Abschnitt.

### Tests
- Bedienprüfung „navigation“ (Handy 390 px): Standardbelegung, Knopfbreite, Blatt „Mehr“ öffnen/schließen, Kachel öffnet Seite, Zähler an „Mehr“, Einstellung mit 6 Plätzen und Tausch, Computer ohne „Mehr“. Backend: `nav_mobile` wird geprüft gespeichert.
- Bedienprüfung „Seitenleiste ausgeblendet“ (Menüknopf, Layout, wieder angedockt).
- Bedienprüfungen auf die Seitenleiste umgestellt (Bereich und Abschnitt wählen, Handy: Liste und Zurück); Prüfungen für Suche, Sprungleiste und Aufklappen entfallen.

## 2.9.0 – 2026-12-05

### Neu
- **Wanddisplay an die Visualisierung angeglichen** (Firmware 0.10.0 für die Seite „Termine“, alles andere geht mit jeder Firmware):
  - Neue Kacheln für die Startseite: **Heizung** (Speicher oben/unten, Solar, Vorlauf mit Soll, Störung), **Lüftung** (Modus mit Stellwert, Außenluft, Filter; Tipp wechselt Normal ↔ Intensiv), **Wasser heute** (Verbrauch seit Mitternacht, Hauptventil, Dauerfluss) und **Kameras** (online/offline, letzte Erkennung, Privatsphäre). Quellen wie die Karten der Übersicht.
  - **Raumseite** mit Hausmodus (Tipp: Zuhause ↔ Nacht, PIN wie gewohnt) und bis zu zwei eigenen Szenen des Raums; Temperatur und Feuchte teilen sich jetzt eine Kachel.
  - **Klingel über UniFi Protect:** Das Standbild kommt vom Hauptkanal der Klingelkamera; erkennt sie eine Person oder ein Paket, erscheint ein Popup „Person an der Tür“.
  - **Seite „Termine“** (Einstellungen → Displays → Seiten): heute und morgen als Liste mit Uhrzeit, Kalender und dessen Farbe wie auf der Kalenderseite, Abfuhren mit der Farbe der Tonne. Ein Tipp auf die Kachel „Müll und Termine“ öffnet sie.
- **Firmware 0.10.0 liegt bei** (Seite „Termine“, Termin-Kachel ohne Überlagerung): Flashen aus dem Browser und Update über das Netz bieten sie an.

### Behoben
- **Wanddisplay, Kachel „Nächster Termin“:** Termine zählen jetzt wie in Kopfzeile und Bildschirmschoner des Panels. Mehrtägige Ganztags-Termine, die schon begonnen haben (z. B. Urlaub), erscheinen heute; ein begonnener Termin verschwindet erst mit seinem Ende; derselbe Termin aus zwei Kalendern steht nur einmal da. Dass ein langer Termin über die zweite Zeile der Kachel lief, behebt Firmware 0.10.0.

### Tests
- Backend: Ganztags- und Uhrzeittermine für das Wanddisplay (laufend, vorbei, doppelt); neue Kacheln, Raumseite mit Hausmodus und Szenen, Kamera-Popups, Seite „Termine“.

## 2.8.0 – 2026-12-04

### Neu
- **Karten „Heizung“ und „Lüftung“ rechts in der Übersicht (Cockpit)**, direkt unter „Energie“ und nur, wenn die Anlage erkannt wird:
  - Heizung: Speicher oben/unten, Solar mit Leistung und Status, Vorlauf Ist mit Soll, Kamin (nur wenn er heizt), Störung rot. Quelle ist die Integration Solarthermie (erkannt über Plattform und feste Schlüssel, Speicher und Vorlauf aus deren Zuordnung); ohne sie die Werte der Heizungskarte. Klick öffnet die Seite „Heizung“, sonst den Heizungsraum.
  - Lüftung (CW300): Modus mit Stellwert, Außenluft, verbleibende Filterstunden bzw. „wechseln“, Störung rot. Klick öffnet die Lüftungsseite, sonst die Klima-Seite.
  - Ausblenden wie bisher über die Schalter „Heizung“ bzw. „Lüftung“ in den Einstellungen.

### Tests
- Bedienprüfung `uebersicht_technik` (Karten mit und ohne Solarthermie/Lüftung, Kamin, Störung, Filterwechsel, Klickziele, ausgeschaltet); Mock mit Solarthermie-Anlage.

## 2.7.2 – 2026-12-04

### Neu
- **Fester Menüeintrag „Heizung“ für die Solarthermie:** Sobald die Integration Solarthermie installiert ist, steht ihre Seite wie Solar, Kameras und Lüftung direkt in der Navigation (hinter Solar).

## 2.7.1 – 2026-12-04

### Neu
- **Feste Menüeinträge für Solar, Kameras und Lüftung:** Sobald die Solar-Visualisierung, die Protect Visualisierung oder die Lüftung CW300 installiert ist, steht ihre Seite direkt in der Navigation, auch wenn die eigene Linkliste sie nicht (mehr) enthält. Ein eigener Link auf dasselbe Panel ersetzt den festen Eintrag (Titel, Symbol, Darstellung), doppelt erscheint nichts.

## 2.7.0 – 2026-12-04

### Neu
- **Karte „Kameras“ auf der Seite Sicherheit** (UniFi Protect): die Kamera-Kacheln wie bisher, dazu wie viele Kameras erreichbar sind. Mit der Integration „Protect Visualisierung“ zusätzlich die letzten Erkennungen von heute und gestern (Person, Fahrzeug, Tier, Paket mit Vorschaubild) und Sprünge auf deren Seiten Live und Ereignisse; ein Tipp auf eine Erkennung öffnet die Ereignisse dieser Kamera. Erkannt wird ohne Einstellungen über die Plattform und die festen Schlüssel der Entitäten, eine Kamera-Entität je Kamera (ohne Paketkamera).
- **Warnregel „Kameras“:** Kamera länger als 5 Minuten offline (Warnung), sind alle Kameras weg, eine einzige Meldung „Protect nicht erreichbar“; Festplatte der Konsole meldet einen Fehler. Mit Sprung zur Seite Sicherheit, Push, Eskalation und Hausmodus-Auswahl; die Festplatte erscheint nicht zusätzlich als „Melder ausgelöst“. Die Protect Visualisierung meldet selbst nichts, doppelte Meldungen gibt es nicht.
- **Privatsphäre-Modus mit dem Hausmodus koppeln** (Schalter, Standard aus): Abwesend und Urlaub schalten den Privatsphäre-Modus der gewählten Kameras aus (sie zeichnen auf), zurück zu Hause wieder ein.
- **Klingel:** Der Knopf im Klingel-Fenster öffnet die Protect Visualisierung direkt auf der Klingelkamera.
- **Zeitleiste „Was war los?“:** Erkennungen der Kameras als eigene Art „Kameras“ (wie Bewegung zu Abschnitten zusammengefasst); Erkennungen und Klingeln springen auf die Ereignisse der Kamera in der Protect Visualisierung.
- Einstellungen → Sicherheit → **Kameras** (nur mit Protect-Kameras): Karte zeigen, Hausmodus-Kopplung, Kameras mit Privatsphäre-Modus; die Regel steht unter „Warnungen“.

### Behoben
- Der Standard-Link „Kameras“ zeigte auf `/protect-visualisierung`, die Protect Visualisierung liegt aber unter `/protect`; deshalb fehlte der Eintrag in der Navigation. Gespeicherte Links werden beim Laden umgestellt.

### Tests
- Backend: Erkennung (Kanal hoch statt mittel, ohne Paketkamera und insecure), Kamera offline erst nach 5 Minuten, eine Meldung bei allen Kameras weg, Festplatte ohne doppelte Melder-Meldung, Regel aus, Privatsphäre-Modus hin und zurück nur für gewählte Kameras, Zeitleiste mit Erkennungen, Bereinigen der Einstellungen und alter Link.
- Bedienprüfungen (Gruppe `kameras`): Karte in Kompakt und Komfort, Status, Sprünge und Einbetten, Erkennungen, Klingel auf die Klingelkamera, Zeitleiste mit Filter und Sprüngen, ohne Protect Visualisierung, Einstellungen, Karte aus, Handy 390 px. Harness: Protect-Panel unter `/protect`, Protect-Kameras mit Plattform `unifiprotect`; die Überlappungsprüfung übergeht den Inhalt zugeklappter Abschnitte (unsichtbar, hat aber Maße).

## 2.6.0 – 2026-12-04

### Neu
- **Lüftung auf der Klimaseite:** Ist die Integration „Lüftung CW300“ installiert, erscheint eine Karte „Lüftung“ mit Stellwert, Modus zum Umschalten (Aus, Abwesend, Normal, Intensiv, Stoßlüften), Außen- und Ablufttemperatur, Bypass (offen/zu, Automatik) und Filterlaufzeit als Balken; ist der Filter fällig, mit Knopf „Filter zurücksetzen“ (mit Rückfrage). Dazu Sprünge auf Übersicht und Einstellungen der Lüftungsseite. Erkannt wird die Anlage ohne Einstellungen über die Integration und die festen Schlüssel ihrer Entitäten, auch nach dem Umbenennen; bei echter Anlage und Simulation gilt die echte.
- **Warnregel „Lüftung“:** Störung des Abluftlüfters als Alarm, sobald sie eine Minute ansteht, fälliger Filterwechsel als Hinweis (mit Laufzeit), beide mit Sprung zur Klimaseite, Push, Eskalation und Hausmodus-Auswahl. Die beiden Sensoren erscheinen nicht zusätzlich als „Melder ausgelöst“.
- **Lüftung mit dem Hausmodus koppeln** (Schalter, Standard aus): Abwesend und Urlaub stellen die Lüftung auf „Abwesend“, zurück zu Hause wieder auf „Normal“, aber nur, wenn sie noch auf „Abwesend“ steht; eine ausgeschaltete Lüftung bleibt aus.
- Einstellungen → Energie & Technik → **Lüftung** (nur mit erkannter Anlage): Karte zeigen, Regel, Hausmodus-Kopplung.

### Tests
- Backend: Erkennung (echte Anlage vor Simulation), Störung erst nach einer Minute, Filter, keine doppelte Melder-Meldung, Regel aus, Hausmodus hin und zurück, Bereinigen der Einstellungen.
- Bedienprüfungen (Gruppe `lueftung`): Karte in Kompakt und Komfort, Modus umschalten, Sprünge und Einbetten, Meldungen, Filter zurücksetzen mit Rückfrage, Einstellungen, Handy 390 px.

## 2.5.3 – 2026-12-03

### Verbessert
- **Diagnose-Protokoll am Echo, Verbindungsabbrüche:** Hängt Home Assistant das Panel aus (Ladekreis in der Mitte), steht das jetzt im Protokoll („Panel ausgehängt“ mit Seite sichtbar/verdeckt und Verbindung da/weg, „wieder eingehängt“ samt Dauer) und beim nächsten Start („ab … von Home Assistant ausgehängt“). Anlass: Am 03.12. drehte sich in Silk ab 08:10 nur ein Ladekreis, bis zum Neuladen von Hand; währenddessen laufen Takt und Neuverbinden des Panels nicht.
- Einträge, die ohne Verbindung entstehen, liegen im Browser und überstehen ein Neuladen (vorher gingen sie verloren).
- Verdeckt, eingefroren und ohne Netz stehen auch nach einem Neuladen von Hand beim Start, wenn es mehr als 10 s davor begann.
- Trennen und erneutes Verbinden binnen 30 s sind ein Eintrag „Kurz getrennt (… s), wieder verbunden“ statt zweier.

### Neu
- **Protokoll exportieren:** Knopf beim Gerät unter „Verbundene Geräte“ lädt das ganze Diagnose-Protokoll als Textdatei (älteste zuerst, mit Sekunden, Art und Browser-Kennung).

### Tests
- Backend: kurz getrennt als ein Eintrag, länger getrennt als zwei.
- Bedienprüfungen: Panel aus- und wieder eingehängt, Einträge ohne Verbindung über ein Neuladen, „ausgehängt“ im Start-Eintrag, Protokoll exportieren.

## 2.5.2 – 2026-12-02

### Neu
- **Silk-Wächter für den Echo Show (Notlösung):** Ist beim Echo unter „Verbundene Geräte“ das Alexa-Gerät des Alexa Media Player eingetragen, schickt Home Assistant nach 3 Minuten ohne Verbindung „öffne Silk“ und wiederholt das höchstens alle 15 Minuten, bis sich der Echo wieder meldet. Holt Silk zurück, wenn es eingefroren, beendet oder von Alexa verdeckt ist; jeder Versuch steht im Diagnose-Protokoll.
- **Aufnahmeort im Bildschirmschoner:** Die Beschriftung der Fotos zeigt neben Titel und Datum den Ort (z. B. „München“, im Ausland mit Land), sofern das Foto GPS-Daten enthält. Den Ortsnamen liefert OpenStreetMap (Nominatim), einmal je Ort, zwischengespeichert.

### Geändert
- **Fotos höchstens 1920 px:** Die Integration lädt die kleinste Variante ab Full HD und verkleinert sie auf 1920 px an der langen Kante (vorher bis 2600 px). Das spart Speicher im Browser, wichtig für den Echo Show mit 2 GB. Vorhandene Fotos werden beim nächsten Abruf einmal neu geladen. Unschärfe-Hintergrund und Ken-Burns bleiben wie bisher.

### Verbessert
- **Erweitertes Diagnose-Protokoll am Echo:** meldet, wenn Silk die Seite einfriert und wieder auftaut (samt Dauer), ob Silk die Seite verworfen hatte, wie lange die Seite vor einem Ausfall lief und wie viele Fotos sie bis dahin zeigte, Takt-Lücken ab 15 s, Netz weg/da, Fehler der Audio-Schleife und das Speicherlimit der Seite. Anlass: Silk fiel am 01.12. zweimal mitten im Bildschirmschoner für Stunden aus, ohne vorher verdeckt zu sein.

### Tests
- Backend: Verkleinern samt EXIF-Drehung und GPS, Ort aus CloudKit (`locationEnc`), Ortsname, Abruf mit Ortssuche je Ort nur einmal, Silk-Wächter (Wartezeit, Wiederholen, Alexa-Gerät nicht erreichbar, Ende beim Verbinden).
- Bedienprüfungen: Einfrieren, Takt-Lücke und Netz im Diagnose-Protokoll, Feld Alexa-Gerät beim Echo, Aufnahmeort in der Beschriftung.

## 2.5.1 – 2026-12-01

### Behoben
- **Echo Show und Wandpanels verbinden sich nach einem Neustart oder Update von Home Assistant wieder von selbst.** Bisher lud der Echo nach 2 Minuten ohne Verbindung neu; lief Home Assistant da noch nicht (Updates dauern oft länger), blieb Silk auf seiner Fehlerseite „Webseite nicht verfügbar“ stehen, wo nichts mehr einen neuen Versuch macht. Jetzt fragt das Wandpanel ohne Verbindung mit wachsendem Abstand (5 s, 10 s, … höchstens 60 s) bei Home Assistant nach und lädt erst neu, wenn es wieder antwortet und sich die Seite nicht binnen 30 s von selbst verbunden hat. Gilt für alle Geräte im Wandpanel-Modus, nicht nur den Echo.
- **Neue Version nach einem Update:** Wandpanels laden eine neue Version der Integration von selbst (einmal je Version, nicht während Klingel oder ungespeicherter Einstellungen) statt nur den Hinweis „bitte neu laden“ zu zeigen.

### Tests
- Bedienprüfungen Neuverbinden (Nachfrage mit wachsendem Abstand, Neuladen erst bei erreichbarem Home Assistant, neue Version einmal laden, auch ohne Echo-Modus).

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 15–23 ms, Raumseite 11 ms, Licht 23 ms, Klima 34 ms, Energie 17 ms, Alarme 7 ms; hass-Setter Übersicht 22–29 µs, Unterseiten 0,5–26 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten. Gegenüber 2.5.0 im Rahmen der Messschwankung gleich; das Neuverbinden prüft nur im Wandpanel-Takt und ohne Verbindung.

## 2.5.0 – 2026-12-01

### Geändert
- **Einstellungen übersichtlicher:** sechs statt acht Reiter, nach Aufgaben geordnet: *Haus* (Etagen & Bereiche, Favoriten, Verknüpfungen), *Sicherheit* (Hausmodus, PIN, Gute-Nacht-Check, Anwesenheits-Simulation, Warnungen), *Benachrichtigen* (Push, Eskalation und Aktionen, Klingel), *Energie & Technik* (Energie, Vorhersage, Strompreis, Wallbox, Heizung, Wasser und Gas, Haushaltsgeräte, Beschattung, Wetterwarnungen, Wartung), *Geräte* (Verbundene Geräte, Wandpanel, Wanddisplays) und *Darstellung & System* (Beim Öffnen, Aussehen, Startseite, Müll und Termine, Einrichtungs-Check, Sicherungen). Alte Adressen wie `einstellungen/technik` oder `einstellungen/system` führen zum neuen Reiter.
- **Hinweise als ⓘ statt Fließtext:** Erklärungen unter den Einstellungen und Einführungen der Abschnitte stehen hinter einem ⓘ-Symbol (Tippen zeigt sie, am Computer auch als Tooltip); kurze Angaben wie Einheiten und Statuszeilen bleiben sichtbar. Sichtbarer Hinweistext sinkt von rund 20.000 auf rund 1.500 Zeichen.
- **Keine Doppelungen mehr:**
  - Wetterwarnungen haben nur noch einen Schalter (im Abschnitt Wetterwarnungen, dort auch die Hausmodi); war die feste Regel „Wetter“ aus, sind die Wetterwarnungen nach dem Update aus.
  - „Fertig melden“ (Haushaltsgeräte), „Fällige Wartung melden“ (Wartungsplaner) und „Dauerfluss nachts melden“ samt Nachtfenster und Dauer (Wasser und Gas) stehen bei ihrer Funktion statt unter Warnungen.
  - Die Batterie-Schwellen stehen bei der Regel „Batterien kritisch“, das Kamera-Intervall unter „Startseite und Inhalte“, die Ausblende-Labels unter „Etagen & Bereiche“; der Abschnitt „Kameras und Batterien“ entfällt.
  - Was nur ein Gerät betrifft, steht nur noch beim Gerät unter „Verbundene Geräte“: die Schalter „Dieses Gerät ist ein Wandpanel/Echo Show“ und „Beim Öffnen … nur dieses Gerät“ entfallen.
  - „Müll und Termine im Bildschirmschoner“ nur noch unter Müllabfuhr und Termine; der Code der Alarmanlage steht bei der PIN; „Neues Display einrichten“ ist Teil des Abschnitts Wanddisplays.

### Tests
- Bedienprüfungen an die neuen Reiter und ⓘ-Hinweise angepasst; Backend: Übernahme des früheren Schalters der Regel „Wetter“.

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 18–29 ms, Raumseite 18 ms, Licht 25 ms, Klima 41 ms, Energie 26 ms, Alarme 9 ms; hass-Setter Übersicht 20–31 µs, Unterseiten 0,7–22 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten. Gegenüber 2.4.1 im Rahmen der Messschwankung im Container gleich; der Umbau betrifft nur die Einstellungsseite.

## 2.4.1 – 2026-11-30

### Neu
- **Diagnose-Protokoll für den Echo Show** (Einstellungen → Wandpanel & Displays → Verbundene Geräte → Echo → Bearbeiten), um herauszufinden, warum sich Silk ab und zu beendet: Der Echo meldet jeden Start, ob Silk neu geöffnet wurde (der Browser war zu) oder neu geladen hat (mit Grund: Seite hing, keine Verbindung, nachts, von Hand), und was die Seite zuletzt davor tat (Ansicht bzw. Bildschirmschoner mit Fotos, ob die Audio-Schleife lief, Speicher, ggf. seit wann verdeckt). Dazu verdeckte Zeiten (z. B. durch eine Alexa-Meldung), angehaltene bzw. wieder laufende Audio-Schleife und, vom Backend, Verbinden und Trennen. Die letzten 80 Einträge bleiben gespeichert, „Protokoll leeren“ setzt zurück. Nur für Geräte mit Echo-Modus.

### Tests
- Backend: Diagnose-Protokoll (nur Echo-Geräte, Kürzen, Leeren nur für Admins). Bedienprüfungen: Start mit Grund und letztem Zustand, verdeckte Zeit, Anzeige und Leeren beim Gerät.

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 16–19 ms, Raumseite 15 ms, Licht 25 ms, Klima 29 ms, Energie 59 ms, Alarme 6 ms; hass-Setter Übersicht 25–29 µs, Unterseiten 0,4–19 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten. Gegenüber 2.4.0 gleich; Energie schwankt im Container (±50 %), das Diagnose-Protokoll betrifft die Seite nicht.

## 2.4.0 – 2026-11-30

### Neu
- **Batteriewechsel von der Batterieseite in die Wartung:** Schwache und kritische Batterien haben auf der Seite „Batterien“ einen Knopf „Gewechselt“. Der Wechsel wird je Gerät mit Datum und Person festgehalten (darf jeder Benutzer, am selben Tag rückgängig zu machen), die Kachel zeigt „gewechselt am …“. Die Seite „Wartung“ hat dafür den Abschnitt „Batteriewechsel“ mit Gerät, Raum, Laufzeit seit dem Wechsel und wie lange die vorige Batterie hielt; sie erscheint auch ohne Wartungsaufgaben, sobald ein Wechsel quittiert ist. Die Daten liegen beim Wartungsstand und kommen mit in die Sicherungen.
- **Wanddisplay: Wecken über Bewegungsmelder** (Backlog 26, braucht Firmware 0.9.0): Je Display unter Displays → „Wecken bei Bewegung“ einen Bewegungsmelder wählen (Liste mit Bewegungs-, Belegungs- und Anwesenheitsmeldern). Meldet er Bewegung, wird das Display hell und verlässt den Bildschirmschoner; solange der Melder an bleibt, bleibt es hell, danach nach 60 s wieder wie eingestellt. Im Hausmodus „Nacht“ mit der Nacht-Helligkeit (mindestens 10 %). Neuer Bereich `wecken` im Display-Protokoll.
- **Wanddisplay: kurze Meldungen als Popup** (Backlog 27, braucht Firmware 0.9.0): Neue Warnungen und Infos (z. B. „Fenster Bad offen, es regnet“) und fertige Haushaltsgeräte erscheinen als kleines Fenster mit „OK“ statt nur in der Hinweiszeile; „OK“ bei „Waschmaschine fertig“ quittiert das Gerät. Mehrere warten hintereinander (höchstens 5), erledigte verschwinden von selbst, spätestens nach 5 Minuten. Nachts erscheint das Popup, ohne das Display hell zu schalten. Je Display abschaltbar („Kurze Meldungen als Popup“, Standard an). Neuer Bereich `popup` und Ziel `popup:ok:<n>`.
- **Wanddisplay: Raumbezug** (Backlog 28): Je Display einen Raum wählen; die erste eigene Seite zeigt dann Temperatur, Feuchte, Lichter und Rollos dieses Bereichs automatisch (höchstens sechs Kacheln, Antippen schaltet, langes Tippen stellt Helligkeit bzw. Position). Funktioniert mit der vorhandenen Firmware (ab 0.4.0); daneben bleiben zwei eigene Seiten.
- **Wasser und Gas** (Karte „Wasser & Gas“ auf der Seite „Energie“, Einstellungen → Energie → Wasser und Gas): Verbrauch heute je Stunde, für Woche und Monat je Tag und fürs Jahr je Monat aus der Langzeitstatistik der Zählerstände, Kosten zu festen Preisen (Wasser 4,50 €/m³ mit Abwasser, Gas 11 ct/kWh mit 10,3 kWh/m³, alles einstellbar) und Vergleich zum Schnitt der letzten 4 Wochen (gestrichelte Linie, „Ø am Tag … % zu den letzten 4 Wochen“). Die Zähler werden aus dem Energie-Dashboard, über die neuen Labels „Haus Wasser“ / „Haus Gas“ oder die Geräteklasse erkannt oder lassen sich wählen. Mit Zählern, aber ohne Energiedaten erscheint die Seite „Energie“ nur mit dieser Karte.
- **Warnregel „Dauerfluss nachts“** (Einstellungen → Alarme → Warnungen): Läuft im Nachtfenster (Vorgabe 0–5 Uhr) mindestens 30 Minuten am Stück Wasser, meldet der Alarmmanager eine Warnung, bis das Wasser wieder steht. Ein Zählerstand gilt als „läuft“, solange er mindestens alle 5 Minuten steigt; Durchflusssensoren (l/min) lassen sich über die Sensorwahl ergänzen. Fenster und Dauer sind unter „Erweitert“ einstellbar, Aktionen können sich auf die Regel beziehen. Ausgewertet im Backend (`wasser.py`).
- **Hauptventil** (Einstellungen → Energie → Wasser und Gas, oder Label „Haus Hauptventil“): Bei „Dauerfluss“ und ausgelösten Wassermeldern zeigt der Alarmmanager „Hauptventil schließen“ – immer mit Rückfrage, auch wenn die Abfrage beim Schnellzugriff aus ist, und nie automatisch. Ventile (`valve.close_valve`) und Schalter (ausschalten).

### Tests
- Backend: `test_batteriewechsel` (Quittieren, unbekanntes Gerät, bleibt beim Speichern der Aufgaben erhalten, Sicherung, Rückgängig). Bedienprüfung `wartung` um den Ablauf Batterieseite → Wartung erweitert.
- Neue Backend-Tests `test_wasser.py` (Nachtfenster auch über Mitternacht, Dauerfluss mit Zähler und Durchflusssensor, tagsüber und mit Pausen keine Meldung, Bereinigen der Einstellungen).
- Neue Bedienprüfung `wasser_gas` (Gruppe `wasser`): Karte mit Zeiträumen und Abfragen, Einstellungen, Regel und Sensorwahl, Meldung „Dauerfluss“, Hauptventil mit Rückfrage, Handy. Die Testumgebung liefert mit `?wasser` Zähler, Hauptventil, Wassermelder und Zählerstatistik (Typ „change“).

### Geändert
- **Firmware 0.9.0 liegt bei** (Wecken bei Bewegung, Popups für kurze Meldungen): Flashen aus dem Browser und Update über das Netz bieten sie an.
- **README neu gegliedert:** Zusammenfassung aller Funktionen als Tabelle am Anfang mit Inhaltsverzeichnis, danach die Funktionen im Einzelnen nach Bereichen (Übersicht, Räume, Klima, Energie, Technik, Wetter, Sicherheit, Alltag, Wandpanels und Displays, Einstellungen) sowie eine Tabelle der Entitäten, Dienste, Ereignisse und Karten für eigene Automationen. Neu beschrieben sind Gute-Nacht-Check, Strompreis, Rückblick, Vorhersage-Karte, Haushaltsgeräte und Luftfeuchte/Taupunkt; dazu der Abschnitt „Verwandte Projekte“.
### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 16–17 ms, Raumseite 13 ms, Licht 35 ms, Klima 30 ms, Energie 26 ms, Alarme 7 ms; hass-Setter Übersicht 20–31 µs, Unterseiten 0,4–17 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten. Gegenüber 2.3.0 (Übersicht 19–24 ms, Setter 37–50 µs) im Rahmen der Messschwankung gleich. Neu im Frontend sind die Karte „Wasser & Gas“ (nur auf der Seite Energie) und der Abschnitt Batteriewechsel auf der Wartungsseite.

## 2.3.0 – 2026-11-30

### Neu
- **Verbundene Geräte** (Einstellungen → Wandpanel & Displays): Jeder Browser mit der Visualisierung (iPad, Wandpanel, Echo Show, Handy) meldet sich mit einer eigenen Geräte-ID an und erscheint in der Liste, die Wanddisplays stehen mit drin. Der Admin legt je Gerät Name, Rolle (normal, Wandpanel, Echo Show), Startseite, Standard-Dashboard und abweichende Wandpanel-Zeiten (Schoner, Schwarz, Rückkehr, Nachts dunkler, Bewegungsmelder) fest, lädt es neu oder entfernt es. Das Gerät übernimmt das sofort, auch ohne eigenen Admin-Zugang. Die Vorgabe gewinnt gegen die Wahl am Gerät und `?wandpanel=` / `?echo=`; ohne Vorgabe bleibt alles wie bisher. Neue Geräte erscheinen von selbst, entfernt werden sie nur von Hand. Gespeichert in `.storage/haus_visualisierung.geraete` (nicht in den Sicherungen, die Geräte-IDs gehören zu den Browsern).
- **Akku-Schonladen für Wandpanels mit Akku** (z. B. iPad; je Gerät unter „Verbundene Geräte“ → Bearbeiten): Akku-Sensor der Home-Assistant-App und schaltbare Steckdose am Netzteil wählen, dann lädt das Gerät nur zwischen „Laden ab“ (Vorgabe 20 %) und „Laden bis“ (Vorgabe 80 %). Der Akku-Sensor wird aus dem Gerätenamen vorgeschlagen. Ist der Sensor nicht erreichbar oder der Akku unter 10 %, wird immer geladen. Warnung „… lädt nicht“, wenn das Gerät trotz eingeschalteter Steckdose 30 Minuten nicht lädt (Ladezustand der App, ohne ihn: Akkustand steigt nicht). Die Steuerung läuft im Backend (`akku.py`), die Liste zeigt den Akkustand.
- **Sensoren der festen Warnregeln wählbar** (Einstellungen → Alarme → Warnungen): Jede feste Regel mit Sensoren (Fenster/Türen, Fenster offen beim Heizen, Melder, Schlösser, Garagentor, Batterien, nicht erreichbar, Bewegung bei Abwesenheit, Alarmanlage, Schimmelrisiko) hat einen Knopf mit der Zahl der geprüften Sensoren. Aufgeklappt stehen dort die automatisch erkannten Sensoren mit Häkchen zum Abwählen; weitere Entitäten lassen sich ergänzen. Neu erkannte Sensoren sind automatisch dabei, ohne Auswahl bleibt alles wie bisher. Gespeichert unter `alerts.sensors` (je Regel `off` und `add`).

### Geändert
- Die Schalter „Dieses Gerät ist ein Wandpanel“ / „… ein Echo Show“ setzen am Admin-Gerät zugleich die Vorgabe in der Geräteliste.
- Die PIN-Pflicht „nur Wandpanels“ richtet sich nach der Vorgabe: Ein als Wandpanel festgelegtes Gerät kann sie nicht mehr per `?wandpanel=0` umgehen.

### Tests
- Neue Backend-Tests `test_clients.py` (Anmelden ohne Admin, Vorgaben, Neuladen, Trennen, Entfernen, Laden nach Neustart, Schutz).
- Neue Backend-Tests `test_akku.py` (Schwellen, Sicherheit bei fehlendem Sensor, Warnung „lädt nicht“ mit und ohne Ladezustand).
- Neue Bedienprüfung `akku_schonladen` (Gruppe `verbunden`): Vorschlag des Akku-Sensors, Auswahllisten, Übernahme der Schwellen.
- Neue Bedienprüfung `verbundene_geraete` (Gruppe `verbunden`): Liste, Editor, Übernahme am Gerät, Vorgaben über das Abo, lokaler Schalter, Neuladen, Entfernen.
- Backend: `test_sensorauswahl` (abwählen, ergänzen, Fenster beim Heizen, Prüfung beim Speichern).
- Neue Bedienprüfung `alarm_sensoren` (Knopf je Regel, Abwählen, Ergänzen, Auswirkung auf die Meldungen).

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 19–24 ms, Raumseite 15 ms, Licht 31 ms, Klima 34 ms, Energie 22 ms, Alarme 13 ms; hass-Setter Übersicht 37–50 µs, Unterseiten 0,8–22 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten. Vergleichsmessung von 2.2.0 im selben Container: Übersicht 24–29 ms, Klima 45 ms, hass-Setter Übersicht 28–50 µs, also im Rahmen der Messschwankung gleich. Neu im Frontend sind die Geräteanmeldung (einmal beim Laden) sowie Geräteliste und Sensorwahl in den Einstellungen.

## 2.2.0 – 2026-11-28

### Neu
- **Echo-Modus für Amazon Echo Show** (Einstellungen → Wandpanel & Displays → „Dieses Gerät ist ein Echo Show“ oder Adresse mit `?echo=1`, schaltet den Wandpanel-Modus mit ein; im Browser Silk von selbst an, solange am Gerät nichts anderes gewählt ist): hält die Visualisierung im Browser Silk offen. Eine stumme Audio-Schleife startet mit dem ersten Tipp nach dem Laden; neu geladen wird, wenn die Verbindung zu Home Assistant über 2 Minuten fehlt, wenn die Seite hing und einmal nachts (3:30–3:40 Uhr), höchstens alle 5 Minuten. Anleitung mit Alexa-Routine und Alexa Media Player im README unter „Echo Show als Wandpanel“.

### Behoben
- **Bildschirmschoner: Infos klebten an breiten Hochformat-Fotos.** Im Rahmen durfte ein Hochformat-Foto bis 51 % der Bildschirmbreite reichen, genau dort beginnen Uhr und Infos. Das Foto ist jetzt höchstens 44 % breit (bisher 46 %) und die Infos beginnen erst bei 53 %, so bleiben immer mindestens 4 % Abstand.
- **Bildschirmschoner mit Fotos:** Beim Wechsel von einem Hochformat- zu einem Querformat-Foto glitt die Uhr-Box zwei Sekunden lang in ihre neue Lage, und die Beschriftung stand so lange mitten im Bild statt oben rechts. Das Wandern (Übergang) gilt jetzt nur noch ohne Fotos. Dadurch schlug auch die Bedienprüfung „Vollbild wie Entwurf“ zufällig fehl.
- **Bildschirmschoner mit Fotos: verspätet geladenes Foto überschrieb das aktuelle.** Lud ein älteres Foto erst nach dem nächsten fertig, wurde es trotzdem noch eingeblendet und stellte Lage und Beschriftung zurück. Jetzt zählt nur das zuletzt angeforderte Foto.

### Tests
- Neue Bedienprüfung `wandpanel_echo` (Einschalten je Gerät, Audio-Schleife, Neuladen bei Hänger, Verbindungsverlust und nachts, Schalter in den Einstellungen, Erkennung über Silk).
- Bedienprüfung `wandpanel_fotos`: Im Rahmen muss zwischen größtmöglichem Foto und Infos ein Mindestabstand bleiben.
- Bedienprüfung `wandpanel_fotos` wartet nach jedem Fotowechsel, bis das Foto angezeigt wird, statt fest 400 ms.
- Bedienprüfung „Vollbild wie Entwurf“ scheiterte seit 2.1.0 in der CI: Sie verlangte, dass der Status mehr als 900 px vom linken Rand beginnt. Mit der Schrift der CI (ohne Inter) ist der Status-Text breiter und begann bei 896 px. Die Prüfung misst die Lage jetzt relativ (rechte Hälfte, bündig am rechten Rand, rechts neben der Uhr).

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 14–18 ms, Raumseite 10 ms, Licht 19 ms, Klima 29 ms, Energie 16 ms, Alarme 6 ms; hass-Setter Übersicht 23–26 µs, Unterseiten 0,3–16 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten. Im Rahmen der Messschwankung wie 2.1.1; im Frontend kamen der Echo-Modus (nur aktiv auf Echo-Geräten) und ein geänderter Fotorahmen im Schoner hinzu.

## 2.1.1 – 2026-11-28

### Behoben
- **Bildschirmschoner: Querformat-Fotos blieben schwarz.** Das Vollbild-Foto trug die Klasse `fill`, die schon der Dimmbalken der Lichtkacheln belegt (`.fill{width:0}`). Dadurch war die Fläche des Fotos null Pixel breit, zu sehen waren nur Uhr und Infos auf Schwarz. Die Fotos tragen jetzt eigene Klassen (`svfill`, `svframe`).

### Tests
- Bedienprüfung `wandpanel_fotos`: Das Vollbild-Foto muss den ganzen Bildschirm füllen (vorher prüfte der Test nur, ob es da ist).

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 13–15 ms, Raumseite 15 ms, Licht 25 ms, Klima 26 ms, Energie 32 ms, Alarme 9 ms; hass-Setter Übersicht 22–25 µs, Unterseiten 0,3–20 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten. Abweichungen zu 2.1.0 liegen in der Messschwankung im Container; geändert haben sich nur zwei Klassennamen im Wandpanel-Schoner.

## 2.1.0 – 2026-11-28

### Geändert
- **Bildschirmschoner mit Fotos: Anordnung wie in den Entwürfen.** Querformat (Vollbild): Uhr, Datum und Werte links unten, Müll-/Termin-Hinweis und Status rechts unten untereinander, Beschriftung oben rechts. Hochformat-Foto im Rahmen: rechts neben dem Foto Uhr und Datum, darunter Außen-, Innentemperatur und Vorhersage untereinander, dann Müll und Status nebeneinander, die Beschriftung des Fotos zuletzt. Ohne Fotos bleibt der Schoner unverändert.

### Behoben
- **Bildschirmschoner: Querformat-Fotos fehlten, Hochformat ohne weichgezeichneten Hintergrund.** Das Wandpanel schrieb das Foto als `background-image:url("…")` in ein `style`-Attribut, das selbst in doppelten Anführungszeichen stand. Das erste Anführungszeichen von `url("` beendete das Attribut, der Hintergrund blieb leer. Querformat-Fotos bestehen nur aus diesem Hintergrund (Vollbild mit Zoom) und blieben deshalb unsichtbar; bei Hochformat erschien nur das Bild im Rahmen. Hintergrund, Zoom-Richtung und Dauer werden jetzt direkt am Element gesetzt.

### Tests
- Bedienprüfung `wandpanel_fotos`: prüft die Anordnung von Uhr, Werten, Status und Beschriftung in Vollbild und Rahmen.
- Bedienprüfung `wandpanel_fotos`: Vollbild und weichgezeichneter Hintergrund zeigen tatsächlich das Foto (vorher prüfte der Test nur, ob die Elemente da sind).
### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 12–14 ms, Raumseite 10 ms, Licht 20 ms, Klima 22 ms, Energie 42 ms, Alarme 6 ms; hass-Setter Übersicht 22–28 µs, Unterseiten 0,3–23 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten. Energie höher als bei 2.0.3 (20 ms), die übrigen Seiten gleich oder schneller – Messschwankung im Container; im Frontend änderten sich nur Wandpanel-Schoner und dessen Stile.

## 2.0.3 – 2026-11-27

### Behoben
- **Fotos erschienen nicht im Bildschirmschoner.** Die Integration speicherte größere Bilder abgeschnitten: Beim Download las sie nur den ersten Block der Antwort statt der ganzen Datei. Jetzt wird jedes Bild vollständig gelesen; schon gespeicherte Fotos werden beim nächsten Abruf einmal neu geladen. Außerdem fragt ein Wandpanel, das die Fotoliste vor dem ersten Abruf leer bekommen hat, alle 2 Minuten neu statt erst nach einer Stunde.

### Tests
- Backend `test_fotos.py`: großes Bild wird vollständig gespeichert, Fotos älterer Versionen werden einmal neu geladen.

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 17–24 ms, Raumseite 14 ms, Licht 29 ms, Klima 27 ms, Energie 20 ms, Alarme 10 ms; hass-Setter Übersicht 20–35 µs, Unterseiten 0,3–24 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten. Im Rahmen der Messschwankung wie 2.0.2; im Frontend änderte sich nur das Nachfragen der Fotoliste im Bildschirmschoner.

## 2.0.2 – 2026-11-27

### Behoben
- **Zeitleiste: eben erst erfasstes Klingeln fehlte manchmal.** Klingel und Protokoll speichern die Zeit auf 0,1 s gerundet; ein Eintrag aus den letzten 50 ms lag dadurch scheinbar in der Zukunft und wurde ausgefiltert (zeigte sich als sporadischer Fehler in `test_zeitleiste.py`).
- **Fotos aus iCloud-Alben mit neuem Link-Format.** Apple vergibt für geteilte Alben inzwischen Links der Form `https://photos.icloud.com/shared/album/…` (geteilte Sammlungen). Die Integration erkannte nur das alte Format `https://www.icloud.com/sharedalbum/#…`, fragte deshalb gar nicht bei Apple an, und „Jetzt laden“ blieb bei „Noch nicht geladen“. Neue Links liest `fotos.py` jetzt über dieselbe Schnittstelle wie die Album-Webseite (CloudKit: `records/resolve` liefert Zone, Partition und anonymen Zugang, `records/query` die Fotos seitenweise samt Download-Adressen). Bearbeitete Fotos kommen in der bearbeiteten Fassung, HEIC-Originale werden durch die JPEG-Variante ersetzt, Videos übersprungen. Alte Links funktionieren weiter. Ein nicht erkannter Link meldet jetzt „Link nicht erkannt“ statt still nichts zu tun.

### Tests
- Backend `test_fotos.py`: neues Link-Format, Auswertung der CloudKit-Datensätze (Aufbau wie die echte Antwort, Bearbeitung am Asset, kein HEIC, keine Videos, Beschriftung), Abruf mit Partition und Token, Fehlermeldungen bei fehlender Freigabe und unbekanntem Link.

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 18–21 ms, Raumseite 10 ms, Licht 23 ms, Klima 32 ms, Energie 20 ms, Alarme 6 ms; hass-Setter Übersicht 18–31 µs, Unterseiten 0,3–18 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten. Klima höher als bei 2.0.1 (23 ms), Energie niedriger (39 ms) – Messschwankung im Container; im Frontend änderten sich nur Hinweistexte in Einstellungen und Assistent.

## 2.0.1 – 2026-11-27

### Neu
- **Fotos im Bildschirmschoner aus einem geteilten iCloud-Album.** In Apple Fotos ein geteiltes Album mit „Öffentliche Website“ anlegen und den Link unter Einstellungen → Wandpanel & Displays → Bildschirmschoner → „Fotos“ eintragen (auch im Assistenten, Schritt Kalender). Die Integration (`fotos.py`) liest das Album alle 6 Stunden und nach jeder Änderung des Links, lädt neue Bilder (höchstens 300, bis 2600 px Kantenlänge, ohne Videos) nach `/config/haus_visualisierung/fotos` und gibt sie per signierter Adresse ans Panel. Darstellung automatisch: Querformat als Vollbild mit langsamem Zoom (Ken-Burns) und Verlauf für Uhr und Infos unten links, Hochformat im Rahmen vor demselben Bild weichgezeichnet, Infos daneben. Bildwechsel mit Überblendung in zufälliger Reihenfolge, Dauer einstellbar (Standard 30 s), Beschriftung (Titel · Monat Jahr) abschaltbar, Stand und „Jetzt laden“ in den Einstellungen. Nachts und im Schwarz-Modus zeigt der Schoner wie bisher nur Uhr und Infos.

### Tests
- Backend `test_fotos.py`: Link und Server aus dem Token, Auswahl der Bildvariante, Videos übersprungen, Umleitung auf die richtige Partition, Ablage und signierte Auslieferung, kein erneuter Download, Aufräumen beim Leeren des Links, Fehler bei Album ohne öffentliche Website.
- Bedienprüfungen `wandpanel_fotos`: Vollbild/Rahmen je Ausrichtung, Ken-Burns, Überblendung, Schwarz-Modus ohne Fotos, leeres Album, Einstellungen mit Stand und „Jetzt laden“.

### Geändert
- **Release-Workflow committet nicht mehr auf `main`.** `main` ist jetzt per Ruleset geschützt und nimmt nur Pull Requests an; der direkte Push „Version X.Y.Z“ aus dem Workflow würde abgewiesen. Die Version setzt daher der Sammel-PR mit `scripts/bump_version.py`, „Release“ → „Run workflow“ taggt nur noch die Version aus `manifest.json` und veröffentlicht. Die Eingabe „Versionssprung“ entfällt.

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 13–20 ms, Raumseite 9 ms, Licht 20 ms, Klima 23 ms, Energie 39 ms, Alarme 9 ms; hass-Setter Übersicht 23–26 µs, Unterseiten 0,2–18 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten. Energie höher als bei 1.23.0 (23 ms), obwohl die Seite nicht geändert wurde (Messschwankung, wie bei 1.21.0); die Änderungen betreffen nur den Bildschirmschoner, sonst wie bisher.

## 2.0.0 – 2026-11-27

### Neu
- **Einrichtungsassistent im Panel.** Startet beim ersten Öffnen (nur Administratoren) und geht Räume, Energie, Wetter, Sicherheit, Heizung & Wallbox, Kalender und Push durch. Jeder Schritt zeigt, was erkannt wurde und woher (Label, Energie-Dashboard, Integration, Name); zur Auswahl stehen nur passende Entitäten nach Art bzw. Einheit (z. B. Leistung in W/kW, Preis je kWh, Temperatur). Gespeichert wird beim Schrittwechsel, nur die Änderungen. Erneut starten zum Ergänzen: Einstellungen → „Assistent“. Bestehende Installationen sehen ihn nicht ungefragt.
- **Erkennung ohne Namen.** Energiesensoren aus dem Energie-Dashboard von Home Assistant (Leistungssensor am Gerät des Zählers bzw. `stat_rate`), Wallboxen über ihre Integration (EVCC, go-e, Easee, Wallbox, KEBA, openWB, OCPP, Zaptec …) samt aller Entitäten des Geräts, Müllkalender über die Integration (z. B. Waste Collection Schedule), Klingeln über die Geräteklasse jeder Integration. Netz-Leistung wird jetzt ebenfalls automatisch gefunden; nach Namen nur noch als letzte Stufe.
- **Labels von Home Assistant als Zuordnung:** „Haus PV“, „Haus Netz“, „Haus Verbrauch“, „Haus Akku“, „Haus Akku Leistung“, „Haus Strompreis“, „Haus Wallbox“, „Haus Heizung“, „Haus Speicher“, „Haus Kamin“, „Haus Kamin Pumpe“, „Haus Vorlauf“, „Haus Außen“, „Haus Regensensor“, „Haus Markise“, „Haus Klingel“, „Haus Müll“ – an Entität, Gerät oder (Räume) Bereich; Liste im README und im Assistenten.
- **Heizungskarte aus Bausteinen:** Speicher, Kamin und Heizkurve einzeln abschaltbar, neuer Baustein „Werte“ für beliebige Entitäten (Wärmepumpe, Gastherme, Rücklauf …; leer = Label „Haus Heizung“).
- **Lademodi der Wallbox frei benennen** (Einstellungen → Energie → Wallbox, auch im Assistenten); „-“ blendet einen Modus aus. Ohne Eintrag wie bisher die EVCC-Namen.
- **HACS:** zusätzliches Release-ZIP `haus_visualisierung.zip` für HACS (`zip_release`, mit vorgepackten `.js.gz`), README als Infoseite mit Bildern, Installation über HACS.

### Geändert
- Standard-Verknüpfungen „Solar“ und „Kameras“ (und jede andere auf ein Panel) erscheinen nur, wenn das Panel installiert ist.

### Tests
- Neue Gruppe `assistent`: erster Start, Erkanntes aus dem Energie-Dashboard, Auswahl nach Art, Speichern je Schritt, Fertig, erneut starten; Label „Haus Heizung“ → Baustein „Werte“, Kamin abschaltbar, Lademodi benennen/ausblenden, Standard-Link ohne Panel ausgeblendet.
- Backend `test_einrichtung.py`: Status des Assistenten (neu/bestehend), Bausteine und Lademodi geprüft, Rollen-Labels an Entität und Gerät.

## 1.23.1 – 2026-11-27

### Geändert
- **Seite „Kalender“ ist jetzt eine Monatsansicht.** Wochenansicht, Handy-Liste und Umschalter Woche/Monat entfallen. Das Raster zeigt nur die Wochen des Monats (4–6 statt immer 6) und füllt die Bildschirmhöhe. Mehrtägige Termine laufen als durchgehender Balken über ihre Tage (bis zu drei Zeilen je Woche), dazu je Tag bis zu drei weitere Termine mit Uhrzeit, sonst „+2 weitere“. Ein Tag antippen (Start: heute) zeigt alle seine Termine mit Uhrzeit, Kalender und Ort in einer Liste neben dem Raster, auf schmalen Bildschirmen darunter; am Handy bleibt das Raster mit farbigen Punkten. ‹ › blättern monatsweise, „Heute“ springt zurück, ein Tag aus dem Vor- oder Folgemonat wechselt den Monat.

### Tests
- Abschnitt `kalender` auf die Monatsansicht umgestellt: Wochenzahl je Monat, Balken für mehrtägige Termine, „+1 weitere“, Tagesliste (neben dem Raster, am Handy darunter), Tag wählen, Monatswechsel, Handy ohne Überstand.

## 1.23.0 – 2026-11-27

### Neu
- **Seite „Kalender“ (Familienkalender):** Termine aller als „Termine“ gewählten Kalender als Woche (sieben Spalten, am Handy als Liste der Tage mit Terminen) oder als Monat (sechs Wochen, bis zu drei Termine je Tag, sonst „+2 weitere“; am Handy farbige Punkte). Blättern mit ‹ ›, „Heute“; ein Tag im Monat öffnet seine Woche, die gewählte Ansicht bleibt je Gerät gemerkt. Mehrtägige Termine stehen an jedem Tag, ganztägige farbig hinterlegt, Ort und Kalender im Tooltip; Müllabfuhr mit Tonnenfarbe und -symbol. Je Kalender lassen sich in den Einstellungen (Darstellung → Müllabfuhr und Termine) Farbe und Anzeigename wählen, etwa ein iCloud-Kalender je Familienmitglied; die Seite ist dort abschaltbar. Sie erscheint im Menü, sobald ein Kalender gezeigt wird, und frischt sich alle 5 Minuten auf (z. B. am Wandpanel). Neue Layout-Schlüssel `termine.page`, `termine.colors`, `termine.names`.
- **Apple-Kalender:** Anleitung in der README (CalDAV-Integration von Home Assistant mit `https://caldav.icloud.com` und app-spezifischem Passwort), Kurzhinweis in den Einstellungen.

### Behoben
- **Kopfzeile „Kompakt“: Symbol in Badges ohne Zahl mittig.** Stand keine Zahl daneben (z. B. alle Fenster zu), saß das Symbol 3 px zu weit links, weil das leere Zahlenfeld trotzdem Abstand bekam. Das leere Feld wird jetzt ausgeblendet.

### Verbessert
- **Lange Listen nutzen auf breiten Monitoren die Breite.** Ab 1200 px Fensterbreite läuft eine Liste mit 8 oder mehr Einträgen über die ganze Seitenbreite und verteilt sich je nach Platz auf 2 oder 3 Spalten (3 ab etwa 1200 px Listenbreite): Batterien („In Ordnung“ usw., Kompakt- und Normalansicht), Automationen, Sicherheit („Fenster & Türen“, Melder, Bewegung) und Wartung. Kurze Abschnitte bleiben nebeneinander wie bisher, Handy und Tablet unverändert.

### Tests
- Neuer Abschnitt `kalender` (Gruppe kalender): Menüpunkt, Woche mit Uhrzeit, Ort, mehrtägigen Terminen, Farben und Legende, Blättern, Monat mit „+1 weitere“, Tag öffnet Woche, Handy-Liste, nicht lesbarer Kalender, Einstellungen (Name, Farbe, Seite aus).
- Backend `test_termine.py`: Farben und Namen je Kalender werden geprüft.
- Kopfzeile: Prüfung, dass das Symbol in einem Badge ohne Zahl waagrecht und senkrecht mittig sitzt.
- Neuer Abschnitt `lange_listen_mehrspaltig` (Gruppe basis): 2 Spalten bei 1280 px, 3 bei 1440 px, einspaltig unter 1200 px, Handy ohne Überstand, Batterie-Liste über die ganze Breite.

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 15–20 ms, Raumseite 13 ms, Licht 30 ms, Klima 35 ms, Energie 23 ms, Alarme 6 ms; hass-Setter Übersicht 27–38 µs, Unterseiten 0,4–20 µs; Aktualisierer auf der Übersicht 480 pro Minute, keine Neuaufbauten. Im Rahmen der Messschwankung wie 1.22.0.

## 1.22.0 – 2026-11-26

### Neu
- **Seite „Automationen“ (nur Administratoren):** listet alle Automationen von Home Assistant mit Bereich, Beschreibung und „zuletzt ausgelöst“, mit Suche und Schalter zum Aktivieren/Deaktivieren (live, auch bei Änderungen in Home Assistant). „Neue Automation“ öffnet ein Kurzformular für einfache Fälle: Name, ein Auslöser (Uhrzeit, Sonnenauf-/-untergang mit Versatz, Gerät ändert Zustand) und eine Aktion (ein-/aus-/umschalten, Szene, Benachrichtigung); gespeichert wird über die Konfigurations-API von Home Assistant, wie im Editor. „Im HA-Editor“ und „Bearbeiten“ springen in den Automationseditor von Home Assistant. Nicht-Administratoren sehen die Seite nicht, die neuen Websocket-Befehle `automations` und `automation_set` lehnen sie ab.
- **Alarm-Vollbild am Wanddisplay** (Backlog 24, braucht Firmware 0.8.0): Ein neuer Alarm (Stufe „Alarm“, weder quittiert noch stumm) füllt den Bildschirm rot mit Meldung, Raum bzw. Details und Uhrzeit („seit 14:32“), bei mehreren Alarmen „+ 2 weitere Alarme“. Am Gerät „Quittieren“ und „1 h stumm“ wie im Panel; im Protokoll steht „Display Flur“ als Benutzer. Das Display wird hell, auch nachts und aus dem Bildschirmschoner. Je Display unter Displays → „Alarm-Vollbild“ abschaltbar. Neuer Bereich `alarm` und Ziele `alarm:ok:<schlüssel>`/`alarm:stumm:<schlüssel>` im Display-Protokoll (Version bleibt 1, ältere Firmware ignoriert sie).
- **Szenen je Raum:** Auf der Raumseite stehen die Szenen des Raums als Knöpfe im Kopf, ein Tipp schaltet (ohne Rückfrage). Admins legen dort über „Szene anlegen“ bzw. „Szenen“ eigene Stimmungen wie Kino, Essen oder Putzen an: Lichter an/aus mit Helligkeit und Farbe oder Weißton, Rollos mit Position, Schalter an/aus. Der Editor übernimmt den aktuellen Zustand des Raums als Vorlage („Aktuellen Zustand übernehmen“), einzelne Geräte lassen sich abwählen, „Ausprobieren“ schaltet ohne zu speichern, ein Schalter legt die Szene in den Schnellzugriff (Favorit). Die Integration stellt jede Szene als `scene.haus_<raum>_<name>` bereit, im Bereich des Raums, mit gewähltem Symbol – damit auch als Kachel am Wanddisplay (ohne neue Firmware) und in Automationen. Vorhandene `scene.*` erscheinen wie bisher, jetzt ebenfalls als Knöpfe im Raumkopf und im Schnellzugriff mit ihrem eigenen Symbol.
- **Zeitleiste „Was war los?“ auf der Seite Sicherheit** (Backlog 22): Türen (geöffnet, mit Dauer) und Schlösser, Klingeln mit Standbild, Bewegung, Hausmodus-Wechsel und Alarme (neu, quittiert, eskaliert) als Verlauf, nach Tag gruppiert. Zeitraum Heute, 3, 7 oder 14 Tage, Filter je Art mit Anzahl; Standbilder per Tipp groß. Bewegung desselben Melders wird zu Abschnitten zusammengefasst („3× bis 15:10“), ausgeblendete Bereiche und Entitäten fehlen. Praktisch nach dem Urlaub. Türen und Bewegung kommen aus dem Recorder, Modus und Alarme aus dem Protokoll des Alarmmanagers; abgefragt wird nur beim Öffnen der Seite (neuer Befehl `haus_visualisierung/zeitleiste`).
- **Klingel-Standbilder:** Bei jedem Klingeln legt die Integration ein Bild der Klingelkamera unter `/config/haus_visualisierung/klingel` ab (mehrfaches Drücken innerhalb von 15 s = ein Bild). Bilder bleiben 7 Tage, höchstens 300; abrufbar nur angemeldet bzw. über eine signierte Adresse. Abschaltbar unter Einstellungen → Klingel → „Standbild bei jedem Klingeln merken“.

### Geändert
- **Firmware 0.8.0 liegt bei** (Alarm-Vollbild, gemeinsame Schriftstile): Flashen aus dem Browser und Update über das Netz bieten sie an.
- Erkennung von Klingel und Klingelkamera liegt jetzt in `klingel.py` und wird von Wanddisplay und Zeitleiste gemeinsam genutzt (Verhalten unverändert).

### Verbessert
- **Auf großen Monitoren nichts mehr aufklappen.** Ab 1200 px Fensterbreite (wie das Raster auf Licht und Beschattung) sind die klappbaren Bereiche immer offen und ohne Pfeil: „Weitere“ und „Batterien“ auf den Raumseiten, „Fenster & Türen“ auf der Sicherheitsseite, „In Ordnung“ auf der Batterieseite (alle im Kompakt-Modus) sowie Text und Empfehlung der Wetterwarnungen. Beim Ändern der Fenstergröße über die Schwelle baut sich die Seite passend neu auf. Handy und Tablet bleiben wie bisher; die Einstellungen bleiben auch am großen Monitor klappbar.
- **Wanddisplay schlanker** (Display-Firmware, kommt mit der nächsten Firmware-Version): Labels holen Schrift und Grau aus gemeinsamen Stilen statt je Widget, und drei Roboto-Größen entfallen (12 → 13, 14 → 15, 17 → 16 px). Texte wirken fast unverändert, die Firmware wird kleiner und das Update übers Netz schneller (Backlog 30; der Zeichenpuffer bleibt bewusst im PSRAM).

### Tests
- Neuer Abschnitt `automationen` (Gruppe automationen): Liste, Schalten, Live-Zustand, Suche, Kurzformular mit Prüfungen, HA-Editor, Nicht-Admin.
- Backend: `test_automations.py` (Liste mit Bereich und Beschreibung, Schalten, nur Automationen, nur Administratoren).
- Neuer Abschnitt `grosse_monitore_ausgeklappt` (Gruppe basis): Batterie- und Sicherheitsseite ab 1200 px ohne Aufklappen, darunter klappbar, Wechsel beim Verkleinern/Vergrößern; Wetterwarnungen ab 1200 px offen, darunter zugeklappt.
- `test_display_alarm_vollbild`: Bereich `alarm` nur für Alarme (nicht Warnungen), nur für eingeschaltete Displays, Quittieren und 1 h stumm am Display, falsche Schlüssel ändern nichts.
- Neuer Abschnitt `szenen_je_raum` (Gruppe szenen): Knöpfe im Raumkopf (Kompakt und Komfort), Editor mit Ist-Zustand, Ausprobieren, Speichern mit Favorit, Bearbeiten, Löschen, ohne Admin nur schalten.
- Backend `test_scenes.py`: Bereinigen der Szenen, Entität mit Bereich und Symbol, Dienstaufrufe je Gerät (Farbe, Weißton, Rollo mit und ohne Positionsfunktion), Umbenennen, Ausprobieren, Löschen.
- `test_display.py` lädt die Kern-Integration „homeassistant“ vor dem Ersetzen von `homeassistant.turn_off` (die neue Szenen-Plattform lädt sie sonst nach und überschreibt den Ersatz).
- Neu `tests/backend/test_zeitleiste.py`: Ereignisse aus Verlauf, Klingeln und Protokoll (Türdauer, Bewegung zusammengefasst, nur passende Protokolleinträge), Standbild ablegen, wiederverwenden, nach 7 Tagen löschen, abschaltbar, Websocket mit echtem Recorder und signierter Bildadresse.
- Neuer Abschnitt `zeitleiste` (Gruppe zeitleiste): Gruppierung nach Tag, Filter mit Anzahl, Standbild groß, Zeitraum, kein Neuaufbau bei Messwerten, ohne Recorder, Fehler, Komfort-Ansicht, Handy, Einstellung.

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 18–21 ms, Raumseite 15 ms, Licht 41 ms, Klima 27 ms, Energie 22 ms (1.21.0: 37–49 ms), Alarme 11 ms; hass-Setter Übersicht 35–49 µs, Unterseiten 0,3–28 µs; Aktualisierer auf der Übersicht 480 pro Minute. Sonst im Rahmen der Messschwankung wie 1.21.0.

## 1.21.0 – 2026-11-25

### Neu
- **Mit der Solar-Visualisierung verzahnt** (falls installiert): Leere Energie-Felder (PV-Leistung, Akku-Ladestand, Hausverbrauch) füllt sie automatisch, der Hausverbrauch kommt dann aus ihrem AC-seitig berechneten Sensor (über die Entitäts-Registry, auch nach Umbenennen). Eingetragene Sensoren gehen weiter vor; der Netz-Sensor bleibt von Hand (Growatt meldet Bezug und Einspeisung getrennt). Gilt für Dach, Energie-Seite, Rückblick, Cockpit und Bildschirmschoner; die Einstellungen zeigen den automatischen Sensor als Platzhalter.
- **Energie-Seite springt direkt in die Solar-Visualisierung:** statt eines Knopfs „Solar“ gibt es Knöpfe für Übersicht, Technik, Auswertung und Steuerung, die die Ansicht eingebettet öffnen (braucht Solar Visualisierung mit Ansicht-Adressen, PR im Solar-Repo; ältere Versionen öffnen den zuletzt gewählten Reiter). Verknüpfungen mit Unterseite (z. B. `/solar-visualisierung/technik`) reichen diese generell ans eingebettete Panel weiter.

### Verbessert
- **Gewerke-Seiten nutzen breite Monitore aus.** Auf Licht und Beschattung standen die Räume einer Etage im Kompakt-Modus nur in zwei Spalten übereinander, rechts blieb Platz frei. Ab 1200 px Fensterbreite stehen die Räume jetzt im Raster nebeneinander, so viele wie passen. Räume mit mehr als vier Geräten werden zwei Spalten breit und zeigen ihre Leuchten bzw. Rollläden zweispaltig (im Komfort-Modus ebenso doppelt breit). Handy und Tablet bleiben unverändert.

### Tests
- Neuer Abschnitt `solar_verzahnt` (Gruppe energie): automatische Sensoren, Live-Wert, Sprung auf „Technik“; Energie- und Einbettungsprüfungen auf die neuen Sprungknöpfe angepasst.
- Neuer Abschnitt `breite_monitore` (Räume nebeneinander, großer Raum doppelt breit in Kompakt und Komfort, unter 1200 px unverändert).

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 17–19 ms, Klima 27–29 ms, Licht 37–50 ms, Energie 37–49 ms (main zum Vergleich 27 ms, die neuen Solar-Sprungknöpfe kosten etwas), übrige 10–18 ms; hass-Setter Übersicht 21–36 µs, Unterseiten 0,5–32 µs; Aktualisierer auf der Übersicht 480 pro Minute. Sonst im Rahmen der Messschwankung wie 1.20.0.

## 1.20.1 – 2026-11-25

### Neu
- **Release-Workflow erzeugt die Versionsnummer selbst.** Beim Start über „Run workflow“ wählt man patch, minor oder major; der Workflow erhöht die Version (manifest.json, const.py, Frontend, README, CHANGELOG), committet sie auf `main`, taggt und veröffentlicht. Der Workflow läuft immer durch: Fehlt „### Performance“ oder „## Unveröffentlicht“ im CHANGELOG, gibt es nur eine Warnung. „keiner“ übernimmt wie bisher die Version aus manifest.json. Der Firmware-Build im Display-Repo zählt seine Version ebenso selbst hoch.
- **Einstellungen übersichtlicher: Abschnitte zum Auf- und Zuklappen.** Jeder Abschnitt (z. B. Strompreis, Hausmodus, Klingel) klappt mit einem Tipp auf die Überschrift auf und zu; beim ersten Öffnen sind alle zu. Welche offen sind, merkt sich jedes Gerät. Daneben „Alle aufklappen“/„Alle zuklappen“, die Sprungleiste klappt ihr Ziel automatisch auf.
- **Kurzinfo in jeder Überschrift**, damit man ohne Aufklappen sieht, was eingerichtet ist, z. B. „Preissensor automatisch“, „4 von 4 Sensoren“, „Eskalation nach 5 min · 3 Aktionen“, „aus“.
- **Markierungen am Abschnitt:** ein Punkt bei ungespeicherten Änderungen (genau am geänderten Abschnitt, auch die Reiter-Punkte folgen jetzt sofort) und ein Warnzeichen, wenn der Einrichtungs-Check dort etwas meldet (z. B. eine gelöschte Entität), mit dem Grund als Tooltip.
- **Suche über alle Einstellungen** oben auf der Seite: findet Einstellungen nach Name, Überschrift oder Erklärung (z. B. „Batterie“, „Sperrzeit“), wechselt in den richtigen Reiter, klappt den Abschnitt (und ggf. „Erweitert“) auf und hebt die Zeile hervor.

### Geändert
- **Lange Erklärtexte gekürzt:** sichtbar bleibt der erste Satz, der Rest steht hinter „Mehr …“.
- **„Darstellung“ aufgeteilt** in „Aussehen“, „Startseite und Inhalte“ sowie „Kameras und Batterien“.
- **„Erweitert“ je Abschnitt:** selten gebrauchte Zeilen sind eingeklappt, z. B. Vorzeichen umkehren und Speicher-Leistung (Energie), eigene PV-Prognose-Sensoren, Einspeisevergütung und Zeitfenster (Strompreis), Wallbox-Entitäten (nur wenn eine Wallbox erkannt wurde), Heizkurve selbst berechnen (nur mit Heizkurven-Sensor), Wetter-Entität des Wandpanels, Impuls und Schließzeit der Klingel, Sperrzeit von Push, Verzögerung bis Abwesend, Schwellen der Warnungen, Termine-Vorausschau und Ausblende-Labels.

### Tests
- Neuer Abschnitt `einstellungen_uebersicht` (Zuklappen und Merken, Alle auf/zu, Sprungleiste, Erweitert, Punkte, Warnzeichen, gekürzte Hinweise, Aufteilung, Suche). Die übrigen Prüfungen klappen in den Einstellungen vorher alles auf (`auf(pg)`, steckt auch in `stab()`).

## 1.20.0 – 2026-11-25

Mitgelieferte Firmware **0.7.0** (PIN-Tastenfeld; Update über Einstellungen → Displays bzw. die Update-Entität je Display).

### Neu
- **Bildschirmschoner einstellbar** (Einstellungen → Wandpanel & Displays → Wandpanel → „Bildschirmschoner“): Datum, Wetter mit Außentemperatur, Vorhersage morgen, PV-Leistung, Hausmodus, Müll und Termine, fertige Geräte, Beschattungshinweis und Meldungen einzeln ein- und ausschaltbar; neu wählbar ist die Innentemperatur (Haus Ø oder ein Raum). Uhrgröße groß/mittel/klein. Die Auswahl gilt auch für die Wanddisplays (dort ohne Datum und Uhrgröße, keine neue Firmware nötig).
- **Nachtzeit für „Nachts dunkler“** einstellbar (bisher fest 23–6 Uhr), auch über Mitternacht.
- **PIN am Wanddisplay eingeben.** Geschützte Aktionen (Tür öffnen im Klingel-Overlay, verriegeltes Schloss, Zuhause aus Nacht/Abwesend/Urlaub, Abwesend/Urlaub einschalten) öffnen am 4"-Display ein Tastenfeld wie im Panel, statt nur gesperrt zu sein. Bei richtiger PIN läuft die Aktion und das Display bleibt 30 s entsperrt; nach 5 Fehlversuchen ist es eine Minute gesperrt. Die Eingabe geht mit einem Einmalschlüssel verschleiert an Home Assistant, damit die PIN nicht lesbar in der Datenbank landet. Braucht Firmware 0.7.0; ältere Firmware zeigt weiter den Hinweis „mit PIN geschützt“. Neuer Bereich `pin` und Ziel `pin:<code>` im Display-Protokoll (Version bleibt 1).

### Behoben
- **Alarmmanager nach einem Neustart komplett stumm.** Nach jedem Neustart von Home Assistant reagierte der Alarmmanager auf keine Regel mehr: keine Meldung im Panel, kein Push, auch nicht bei eigenen Regeln. Der Abgleich beim Start lief in einem Hintergrund-Thread und brach dort ab (Wetter-Sensor durfte von dort nicht schreiben), danach wurde nichts mehr ausgewertet. Nur direkt nach dem Einrichten der Integration funktionierte alles, deshalb fiel es in den Tests nicht auf. Der Abgleich läuft jetzt in der Event-Loop von Home Assistant. Geprüft mit einem echten Home Assistant (Neustart, eigene Regel „Licht an“, Bewegung bei Abwesend und Urlaub).
- **Außentemperatur überall aus derselben Quelle.** Kopfzeile, Vorhersage-Karte und Wanddisplay zeigten immer den Wert der Wetter-Entität (Wetterdienst), der Bildschirmschoner den Außenfühler nur, wenn die Heizungskarte erkannt war. Jetzt gilt überall wie auf Klimaseite, im Rückblick und bei den Warnungen: Einstellung Heizung → Außentemperatur, sonst der erste Fühler mit „außen/Garten …“ im Namen, erst ohne Fühler die Wetter-Entität. Fühler im Wintergarten, Gartenhaus oder in der Gartenhütte zählen bei der automatischen Suche nicht mehr als Außenfühler.
- Wanddisplay: Der Schalter „Müll und Termine im Bildschirmschoner“ galt bisher nur am Wandpanel.

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 17–23 ms, Klima 41 ms, Licht 39 ms, übrige 6–19 ms; hass-Setter Übersicht 20–37 µs, Unterseiten 0,3–22 µs; Aktualisierer auf der Übersicht 480 pro Minute. Im Rahmen der Messschwankung wie 1.19.1.
- Alarmmanager (Backend-Test): Auswertung 0,09 ms, Neuaufbau des Modells 0,96 ms bei 312 beobachteten Entitäten.

### Tests
- Bildschirmschoner: Elemente abschaltbar, Innentemperatur, Uhrgröße, Nachtzeit (auch über Mitternacht), Speichern der Auswahl; Außentemperatur vom Außenfühler statt Wetter-Entität (Panel und Wanddisplay), Wintergarten-Fühler wird übergangen.
- Integration lädt vor dem Ende des Starts (wie bei einem echten Neustart): Start-Abgleich läuft, eine eigene Regel löst danach Alarm und Push aus.
- Tastenfeld am Display: Öffnen, Abbrechen, falsche PIN mit neuem Schlüssel, Klartext wird abgelehnt, richtige PIN führt die Aktion aus und entsperrt, Sperre nach 5 Fehlversuchen.

## 1.19.1 – 2026-11-24

Mitgelieferte Firmware unverändert **0.6.1**.

### Behoben
- **Bewegungsalarm (und andere Warnungen) blieben nach einem Neustart stumm.** Der Alarmmanager baut beim Start auf, welche Melder er beobachtet. Entitäten, deren Zustand erst danach kam (z. B. Geräte über MQTT/Zigbee2MQTT, die sich nach dem Hochfahren melden) oder die anfangs keine Geräteklasse hatten, fehlten in dieser Liste, bis zufällig etwas in den Einstellungen oder im Entitäten-Register gespeichert wurde. Das Panel zeigte sie trotzdem an. Taucht eine Entität neu auf oder ändert sich ihre Geräteklasse, baut der Alarmmanager die Liste jetzt neu auf.
- **Kein Bewegungsalarm in Abwesend/Urlaub.** Wurde Abwesend oder Urlaub von Hand gesetzt, während eine Person noch als „zu Hause“ galt, setzte die Automatik den Hausmodus beim nächsten Standort-Update der Companion-App (gleicher Zustand, neue Koordinaten) sofort zurück auf Zuhause. Danach meldete der Alarmmanager Bewegung nicht mehr. Die Automatik reagiert jetzt nur noch auf echte Zustandswechsel der Personen: Zurück auf Zuhause geht es erst, wenn jemand ankommt; „alle weg → Abwesend“ bleibt wie bisher.
- **Energiefluss: „Speicher entlädt“ fehlte.** Die automatische Erkennung der Speicher-Leistung konnte einen reinen Lade- oder Entladesensor erwischen (z. B. Growatt „Battery Charge Power“, immer ≥ 0) statt des vorzeichenbehafteten Sensors. Dann zeigte der Fluss nur eine Richtung, und Gesamtverbrauch, Autarkie und Bilanz rechneten falsch. Solche Sensoren (Namen mit „charge“/„discharge“, „Laden“/„Entladen“) werden jetzt übersprungen, im Panel wie fürs Wanddisplay. Eine fest eingestellte Speicher-Leistung (Einstellungen → Energie) hat weiterhin Vorrang.

### Performance
- Gemessen mit `tests/perf/measure.py`: Aufbau Übersicht 15–18 ms, Klima 36 ms, übrige 7–29 ms; hass-Setter Übersicht rund 25 µs, Unterseiten 0,3–18 µs; Aktualisierer auf der Übersicht 480 pro Minute. Im Rahmen der Messschwankung wie 1.19.0.
- Alarmmanager (Backend-Test): Auswertung 0,09 ms, Neuaufbau des Modells 1,2 ms bei 312 beobachteten Entitäten. Der zusätzliche Neuaufbau beim Auftauchen neuer Entitäten läuft gesammelt mit der nächsten Auswertung.

### Tests
- Bewegungsmelder, die erst nach dem Start (ohne Zustand oder „nicht verfügbar“ ohne Geräteklasse) auftauchen, lösen bei Abwesend Alarm und Push aus.
- Neue Gesamtprüfung aller Warnregeln (`test_regeln.py`): Fenster/Tür (auch mit Verzögerung), Fenster offen beim Heizen, Wasser/Rauch/Sirene, Alarmanlage, Schloss, Garagentor, Batterien, nicht erreichbare Geräte, Abschalten und Hausmodus-Einschränkung sowie eigene Regeln mit allen Vergleichen, Dauer, Modus und „aus“. Jeweils Meldung, Push und Aufräumen beim Beheben.
- Hausmodus: Abwesend und Urlaub von Hand bleiben bei Standort-Updates bestehen, Bewegung löst Alarm und kritische Push-Meldung aus, eine Ankunft schaltet zurück auf Zuhause.
- Energie: Lade- und Entladesensoren vor dem eigentlichen Speicher-Sensor, Entladen muss als Fluss zum Haus erscheinen.

## 1.19.0 – 2026-11-24

Mitgelieferte Firmware unverändert **0.6.1**.

### Verbessert – Home Assistant lädt schneller
- **Panel-Code nur noch bei Bedarf**: Bisher lud jeder Browser auf jeder Seite von Home Assistant das ganze Panel (rund 680 KB in 38 Dateien), nur damit die Dashboard-Karten bekannt sind. Jetzt läuft dort nur ein kleiner Lader (`karten-loader.js`, knapp 3 KB mit Versionsdatei). Das Panel lädt Home Assistant erst beim Öffnen, den Code der Karten (`haus-raum-card`, `haus-hausschnitt-card`) erst, wenn eine davon auf einem Dashboard steht. Für bestehende Dashboards ändert sich nichts.
- **Vorgepackte Dateien im Release-ZIP**: Neben jeder JavaScript-Datei liegt eine `.js.gz`, die Home Assistant an Browser ausliefert, die gzip annehmen (rund 215 KB statt 680 KB für das Panel). Ist eine `.js` neuer als ihre `.gz` (z. B. Dateien von Hand kopiert), räumt die Integration die alte `.gz` beim Start weg.

### Verbessert – Speichern, Beschriftung, Caching
- **Nur Geändertes speichern:** Das Panel schickt beim Speichern nur noch die geänderten Einstellungen (`changes`), nicht mehr den ganzen Stand. Ein zweites Gerät mit älterem Stand überschreibt damit nichts mehr, was es selbst nicht angefasst hat. `layout` (ganzer Stand) geht weiterhin, z. B. für Import und ältere Panels.
- **Speichern klar gekennzeichnet:** Hinweis unter den Reitern; alles, was ohne die Speichern-Leiste wirkt, trägt ein gelbes Kennzeichen „wirkt sofort“ (Wandpanel-Gerät, Standard-Dashboard, Display zuordnen) bzw. „eigener Knopf“ (Code der Alarmanlage, PIN, Knöpfe heißen jetzt „Code setzen“ und „PIN setzen“). Die Leiste nennt die Reiter mit offenen Änderungen, „Verwerfen“ ist ohne Änderungen gesperrt.
- **Hausmodus-Symbole beschriftet:** Über festen Regeln, eigenen Regeln und Aktionen steht eine Legende mit den Namen der Hausmodi (am Handy gibt es keine Tooltips); die Schaltflächen tragen ihren Namen auch für Screenreader. In der Anwesenheits-Simulation stehen die Namen direkt in den Schaltflächen.
- **Frontend-Dateien werden zwischengespeichert:** Die Adresse enthält die Version, deshalb darf der Browser die Dateien jetzt lange behalten; nach einem Update lädt er automatisch die neuen.
- **Karten:** Beim Ansichtswechsel im Dashboard kamen Zeiger- und Kontextmenü-Handler bei jedem erneuten Einhängen doppelt dazu; jetzt bleibt es bei einem.

### Verbessert – Einstellungen übersichtlicher
- **Neuer Reiter „Energie“**: Energie-Sensoren, Vorhersage und PV-Prognose, Strompreis und Wallbox (bisher verteilt auf Darstellung und Technik).
- **Reiter „Wandpanel & Displays“**: Wandpanel (Tablet) und Wanddisplays stehen zusammen; „Darstellung“ enthält nur noch Aussehen, Standard-Dashboard, Müll und Termine sowie Verknüpfungen.
- **Sprungleiste** oben in jedem Reiter mit mindestens drei Abschnitten; am Handy als Auswahl „Zum Abschnitt springen …“.
- Adressen wie `einstellungen/technik` wählen den Reiter auch dann, wenn dieselbe Adresse vorher schon offen war (z. B. „Aufgaben bearbeiten“ auf der Seite Wartung).
- Einrichtungs-Check führt zu den neuen Reitern.

### Intern – Warnregeln nur noch im Backend
- Jede Warnregel stand bisher doppelt: in `alerts.py` (Push) und in `warnungen.js` (Panel). Jetzt wertet nur noch das Backend aus; Panel, Wandpanel, Kopfzeile, Aktiv-Fokus und Alarmmanager zeigen die Meldungen aus dem Alarmmanager-Abo an. Neue oder geänderte Regeln wirken damit überall gleich, und das Panel rechnet bei Zustandsänderungen weniger.
- Der Schnappschuss des Alarmmanagers bringt dafür je Meldung Symbol, Entität, Ziel im Panel und die Art des Untertitels mit (Zustand bzw. „seit …“ bildet das Panel weiterhin live) sowie die Reihenfolge der Auswertung (`active`). Ändert sich nur der Text einer Meldung, bekommen die Panels den neuen Stand, ohne dass gespeichert oder protokolliert wird.
- Kleine Unterschiede zur alten Panel-Auswertung: Meldungen erscheinen nach rund 1 s (Sammelzeit des Backends) statt sofort; fertige Geräte zeigen „seit … · Dauer · kWh · €“ wie in der Push-Nachricht.

### Performance
- Gemessen mit `tests/perf/measure.py` gegen 1.18.1 im selben Container: Weil das Panel die Warnregeln nicht mehr selbst auswertet, beobachten Unterseiten nur noch ihre eigenen Entitäten (Raum 14 statt 339, Licht 144, Alarme/Energie 0–5). Der hass-Setter dort sinkt von rund 60–90 µs auf 0,5–22 µs; Übersicht 59–62 µs (vorher 62–82 µs), Aktualisierer auf der Übersicht 480 statt 840 pro Minute.
- Aufbauzeiten unverändert im Rahmen der Messschwankung (Übersicht 23–31 ms, Klima 56–91 ms, übrige 9–66 ms; 1.18.1 im selben Lauf 10–65 ms).
- Auf jeder HA-Seite: 2 statt 38 Frontend-Dateien, rund 3 KB statt 680 KB. Panel und Karten unverändert schnell, sobald geladen.
- Bündeln und Verkleinern im Release geprüft und bewusst weggelassen: Mit gzip bleibt fast derselbe Gewinn ohne Build-Schritt, und die Module bleiben im Browser lesbar.

### Tests
- Bedienprüfung `karten`: ohne Karte lädt nur der Lader, mit Karte kommt `karten.js`, aber nicht das Panel; Karten zeigen Raum bzw. Hausschnitt und bekommen Zustandsänderungen.
- `test_frontend.py`: Lader statt Panel als zusätzliches Modul auf jeder Seite, Lader bleibt klein, veraltete `.gz` werden entfernt.

## 1.18.1 – 2026-11-24

Mitgelieferte Firmware **0.6.1** – Update im Reiter Displays über „Update auf 0.6.1“.

### Verbessert – Firmware 0.6.1
- **Diagnose-Sensoren** je Display in Home Assistant (Kategorie Diagnose, jede Minute): Speicher frei, größter freier Block, PSRAM frei, Loop-Zeit. Grundlage, um weitere Optimierungen (Schriften, Puffer) nach echten Messwerten zu entscheiden.
- Log auf INFO statt DEBUG, Touch-Rohwerte nicht mehr im normalen Build (rund 5 KB kleiner, weniger Arbeit pro Touch).
- Farben, Rahmen und Ein-/Ausblenden werden nur noch gesetzt, wenn sie sich ändern; bisher zeichnete das Display bei jedem Push alle Kacheln neu.

### Verbessert – Wanddisplay entlasten
- **Messwerte gebündelt**: Ändert sich ein Sensor (Leistung, Temperatur, Feuchte …), schickt die Integration die neuen Werte frühestens nach 10 s ans Display statt nach 1 s. Schaltzustände (Licht, Rollo, Fenster …) gehen weiterhin nach 1 s raus und nehmen dabei alle inzwischen geänderten Messwerte mit. Bei schwankenden PV- und Hausleistungen sinkt die Zahl der Pushes damit deutlich, das Display muss seltener neu zeichnen.
- Die Liste der beobachteten Entitäten wird nur noch bei jedem Neuaufbau berechnet statt bei jeder Zustandsänderung im Haus.

### Performance
- Panel unverändert (kein Frontend-Code geändert). Im Backend entfällt pro Zustandsänderung das Zusammenstellen der beobachteten Entitäten (vorher Menge aus allen Kacheln, Energie-Sensoren und Monitor-Entitäten, jetzt ein Nachschlagen); bis zu 10-mal weniger Pushes je Display bei sich ständig ändernden Messwerten.

### Tests
- `test_display.py`: Messwert wartet bis 10 s, Schaltzustand zieht den Push vor und nimmt den Messwert mit, kein doppelter Push danach.

## 1.18.0 – 2026-11-23

Mitgelieferte Firmware **0.6.0** – Update im Reiter Displays über „Update auf 0.6.0“.

### Neu – Wanddisplay: Bedienung
- **Dimmen und Rollo-Position per langem Tippen**: Ein langer Druck auf eine Kachel mit dimmbarem Licht oder einem Rollo mit Position öffnet einen Regler; beim Loslassen stellt die Integration Helligkeit (0 = aus) bzw. Position. Gilt für die Kacheln auf Start und auf eigenen Seiten.
- **Sofortige Rückmeldung**: Nach einem Tipp auf eine schaltbare Kachel zeigt sie gleich „…“, bis der neue Zustand da ist (höchstens 4 s).
- **Wischen** nach links bzw. rechts wechselt zur nächsten bzw. vorigen Seite im Dock; ausgeblendete Seiten werden übersprungen.
- **Verbindungsanzeige**: Ist Home Assistant nicht erreichbar, steht oben „Offline“, statt still veraltete Werte zu zeigen.
- Backlog: Wecken über Bewegungsmelder, Popups, Raumbezug und Wetter-/PV-Seite fürs Display (Nr. 26–29).

### Performance
- Panel unverändert gegenüber 1.17.0 (kein Frontend-Code geändert). Im Backend bekommen Entitäts-Kacheln drei kleine Felder; gerechnet wird nur, wenn sich Kacheln ohnehin ändern. Auf dem Display schickt der Regler nur beim Loslassen, nicht bei jedem Zwischenwert.

### Tests
- `test_display.py`: Felder `a`/`w`/`wa` (dimmbares Licht, Licht nur an/aus, Rollo mit Position, Sensor, eigene Seite), `wert:`-Tipps (Helligkeit, aus, Position begrenzt auf 100, ungültige Ziele).

## 1.17.0 – 2026-11-23

### Neu – Wetterwarnungen
- **Unwetter vom Deutschen Wetterdienst**: Warnungen der Integration „DWD Weather Warnings“ (automatisch erkannt) als Meldung im Alarmmanager, in der Kopfzeile, im Bildschirmschoner, am Wanddisplay und per Push – ab einstellbarer Warnstufe (Standard: markant), Vorabinformationen und spätere Warnungen als Hinweis. Auf der Seite Beschattung stehen sie über der Vorhersage, aufklappbar mit Text und Empfehlung des DWD.
- **„Regen kommt“ bzw. „Es regnet“ bei offenen Fenstern und Türen** (Innenräume, ohne Garagentore): aus Regensensor, Wetterlage, DWD-Gewitter/Starkregen oder der stündlichen Vorhersage (Niederschlag, Regenwahrscheinlichkeit) der nächsten Stunde.
- **„Sturm · Markise ausgefahren“**: bei DWD-Warnung vor Wind oder Gewitter bzw. Böen über der Grenze (Standard 50 km/h), jetzt oder laut Vorhersage. Markisen automatisch (device_class `awning` oder Name).
- Neue feste Regel „Wetter“ (Hausmodi wählbar), Einstellungen unter Technik → Wetterwarnungen, neuer Sensor `sensor.haus_wetter` (Anzahl, Warnungen, Regen, Wind als Attribute). Geschaltet wird nichts.

### Neu – Einstellungen sichern und wiederherstellen
- Neuer Reiter **„Prüfen & Sichern“** in den Einstellungen. Sicherungen entstehen **automatisch beim ersten Start einer neuen Version**, vor dem ersten Speichern eines Tages und vor jedem Wiederherstellen, dazu „Jetzt sichern“; behalten werden die letzten 12.
- Jede Sicherung lässt sich wiederherstellen (mit Rückfrage; der jetzige Stand wird vorher gesichert) und als JSON-Datei herunterladen; „Datei einspielen …“ übernimmt eine Sicherung, z. B. von einer anderen Installation. Enthalten: alle Einstellungen und der Stand des Wartungsplaners, nicht der Code der Alarmanlage, nicht die PIN, keine Protokolle.

### Neu – Einrichtungs-Check
- Im selben Reiter: was fehlt oder nicht mehr passt, mit Knopf zum passenden Reiter – gelöschte oder nicht erreichbare Entitäten in den Einstellungen (mit Fundstelle), Räume ohne Temperaturfühler, Bereiche ohne Etage, Rollos ohne Ausrichtung, fehlender Standort, keine Wetter-Entität bzw. keine stündliche Vorhersage, keine DWD-Warnungen, kein Kalender gewählt, kein Handy für Push oder verschwundene Empfänger, Kopplung ohne Alarmanlage, Abwesend-Automatik ohne Personen, Displays ohne Gerät, keine PIN trotz Wanddisplays. Wichtige Punkte zählt eine Zahl am Reiter.

### Neu – PIN für heikle Aktionen
- Unter Alarme → „PIN für heikle Aktionen“: 4–8 Ziffern, gespeichert nur als Prüfsumme in Home Assistant. Abfragen lassen sich für **Tür öffnen** (Klingelfenster, Schlösser entriegeln), **Alarm aus** (aus Nacht/Abwesend/Urlaub zurück auf Zuhause) und **Abwesend/Urlaub einschalten** wählen; Nacht fragt nie nach.
- Gilt für Wandpanels und Wanddisplays oder für alle Geräte. Am Wandpanel erscheint ein Tastenfeld (auch per Tastatur), danach bleibt es 30 s entsperrt; nach fünf Fehlversuchen ist die Eingabe eine Minute gesperrt. **Wanddisplays** haben kein Tastenfeld: geschützte Aktionen sind dort gesperrt, das Display zeigt kurz „mit PIN geschützt“ (keine neue Firmware nötig).

### Performance
- Großes Testhaus (`tests/perf/measure.py`): Aufbau 6–21,7 ms je Seite (Übersicht 12,4–14 ms), 0 Neuaufbauten, hass-Setter Ø 23–29 µs – im Rahmen von 1.16.0. Die Wettermeldungen liest das Panel fertig aus `sensor.haus_wetter`; der Einrichtungs-Check läuft nur in den Einstellungen. Im Backend holt die Wetterauswertung die stündliche Vorhersage höchstens alle 15 Minuten.

### Backlog
- Neue Ideen 22–25: Zeitleiste „Was war los?“, Szenen je Raum, Alarm-Vollbild am Display, Relais als Lichtschalter.

### Tests
- Neu: `test_backup.py`, `test_pin.py`, `test_weather.py` (DWD, Regen, Sturm, Regensensor, Vorabinformation).
- Neue Bedienprüfungen „system“ (Check, Sicherungen, Export/Import), „pin“ (Tastenfeld, Abbrechen, Türöffner) und „wetterwarnung“ (Wetterkarte, Meldungen, Einstellungen).

## 1.16.1 – 2026-11-23

### Behoben – Wanddisplay: Klingel
- Das Wanddisplay reagierte nicht auf echtes Klingeln, nur auf „Klingel testen“: Nach einem Neustart von Home Assistant steht die Klingel-Entität (z. B. UniFi Protect) auf „unbekannt“, bis zum ersten Klingeln, und dieser Wechsel wurde verworfen. Jetzt zählt jedes frische Klingel-Ereignis (höchstens 60 s alt); eine Entität, die nach einem Verbindungsabbruch mit altem Zeitstempel zurückkommt, löst weiterhin nichts aus.

### Performance
- Unverändert gegenüber 1.16.0: nur die Prüfung im Backend bei Zustandsänderungen der Klingel-Entität, das Panel ist nicht betroffen.

### Tests
- `test_display.py`: erstes Klingeln nach dem Neustart (unbekannt → Ereignis), Entität nach Verbindungsabbruch wieder da (kein Klingeln).

## 1.16.0 – 2026-11-23

Mitgelieferte Firmware **0.5.0** – Update im Reiter Displays über „Update auf 0.5.0“.

### Neu – Wanddisplay: Klingel
- Klingelt es, zeigt das Wanddisplay das **Klingel-Overlay wie das Wandpanel**: Kamerabild (Standbild, alle paar Sekunden neu), Kamera und Uhrzeit, „Es klingelt erneut“, optional **„Tür öffnen“** (zweimal tippen; Türöffner aus Einstellungen → Klingel, Schalter mit Impuls) und automatisches Schließen. Das Display wacht dabei auf, auch aus dem Bildschirmschoner.
- Je Display unter Einstellungen → Displays → „Klingel“ abschaltbar; Knopf **„Klingel testen“** schickt das Overlay an die Displays.
- Braucht Firmware 0.5.0 (Bereich `klingel`, Ziel `klingel:tuer`, kein neues Protokoll); ältere Firmware ignoriert es.

### Performance
- Großes Testhaus (`tests/perf/measure.py`): Aufbau 8,5–41,6 ms je Seite (Übersicht 15,5–23 ms), 0 Neuaufbauten, hass-Setter Ø 18–40 µs – Panel-Code bis auf den Reiter „Displays“ unverändert, Schwankung im Container. Im Backend wird die Klingel-Entität einmal je Aktualisierung gesucht, nicht bei jeder Zustandsänderung; das Kamerabild verkleinert Home Assistant, das Display lädt es nur, solange das Overlay offen ist.

### Tests
- `test_display.py`: Klingel (Erkennung, Kamera am selben Gerät, Overlay, „erneut“, Tür öffnen mit Impuls, Schließen, Test).
- Bedienprüfung „displays“: Klingel je Display abschaltbar, „Klingel testen“.
- Testdaten: Bad-Feuchte mit festem Duschpeak im Verlauf, damit „Rot über der Grenze“ nicht von der Tageszeit abhängt (scheiterte nachmittags auch auf main).

## 1.15.0 – 2026-11-23

Mitgelieferte Firmware **0.4.0** – Update im Reiter Displays über „Update auf 0.4.0“ (ab 0.3.0 über das Netz).
Enthält auch alle Änderungen aus 1.14.0 (Standard-Dashboard, Firmware-Updates über das Netz), die nicht einzeln veröffentlicht wurden.

### Neu – Wanddisplay: Bildschirmschoner und farbige Werte
- **Bildschirmschoner** wie am Wandpanel, je Display unter Einstellungen → Displays einschaltbar (Wartezeit, Helligkeit): große Uhr, Datum, Wetter, PV, morgen, Hausmodus, Müll und Termine, fertige Geräte, Meldungen. Tippen weckt, ein Alarm auch; das Display springt dabei auf Start.
- **Farbige Werte** in den Kacheln wie im Panel: „Haus **612 W** · Netz **−2,4 kW**“ (blau/violett), Autarkie hervorgehoben, Luftfeuchte gedimmt, „lüften“ blau.

### Neu – Wanddisplay: eigene Seiten
- **Einstellungen → Displays → „Eigene Seiten“**: je Display bis zu drei Seiten mit Name und Symbol, auf jeder bis zu sechs Entitäten (Licht, Schalter, Szenen, Skripte, Sensoren …) mit eigenem Namen, Symbol und Reihenfolge. Die Seiten erscheinen im Dock nach den festen Seiten; ein Tipp auf eine Kachel schaltet bzw. löst aus, Sensoren zeigen ihren Wert. Wirkt nach dem Speichern sofort.
- Symbole nur aus dem Vorrat der Firmware (jetzt 120, u. a. Lampen, Rollos, Steckdosen, Klima, Medien); Entitäts-Symbole, die das Display nicht kennt, ersetzt die Integration durch eines passend zur Domäne statt „?“.
- Braucht Firmware 0.4.0 (Bereich `eigene`, Ziel `eigen:<seite>:<kachel>`, kein neues Protokoll); ältere Firmware ignoriert die Seiten.

### Behoben – Wanddisplay
- Wetter zeigt bei leichtem Frost „0°“ statt „-0°“.
- Hintergrund mit dem Verlauf der Visualisierung (vorher einfarbig), auf 16 Bit gerastert gegen Streifen.
- Hintergrundlicht dimmt mit 25 kHz statt 150 Hz: kein Surren oder Fiepen mehr.
- **Kacheln lassen sich bedienen**: Ein Tipp auf eine Entitäts-Kachel schaltet jetzt (Licht, Schalter, Lüfter, Abdeckung, Schloss, Klima, Mediaplayer umschalten; Szene, Skript, Taster auslösen). Die Firmware meldete den Tipp bisher nicht. Energie-, Klima-, Meldungs- und Geräte-Kacheln öffnen dann ihre Seite.

### Performance
- Großes Testhaus (`tests/perf/measure.py`): Aufbau 6,6–26,3 ms je Seite (Übersicht 16,6–21,4 ms), 0 Neuaufbauten, hass-Setter Ø 22–33 µs – unverändert; eigene Seiten und Schoner werden nur im Reiter „Displays“ gebaut. Im Backend gehen an die Geräte weiter nur geänderte Bereiche; der Schoner-Inhalt wird nur gerechnet, wenn er eingeschaltet ist. Auf dem Display liegt der Hintergrund als fertiges Bild im Flash (≈ 460 kB), LVGL zeichnet nur geänderte Flächen neu.

### Tests
- `test_display.py`: Tipp auf Kacheln (`kachel:N`), `tap_service`, eigene Seiten (Prüfen, Push, Tipp).
- Bedienprüfung „displays“: eigene Seite anlegen, Entitäten, Symbol, Reihenfolge, Bildschirmschoner, Speichern.
- `test_display.py`: Bildschirmschoner (Einstellungen, Inhalt), farbige Werte (`sr`/`vr`).
- Testumgebung: Preis-Statistik im Harness folgt dem festen Stundengang (nie negativ); die Prüfung „Kosten mit dem Stundenpreis“ im Rückblick hing sonst von der Uhrzeit des Testlaufs ab (PR #37).

## 1.14.0 – 2026-11-23

### Neu – Als Standard-Dashboard von Home Assistant
- **Einstellungen → Darstellung → „Beim Öffnen von Home Assistant“**: Home Assistant öffnet statt der Übersicht die Haus Visualisierung (Browser, Companion-App, Wandpanel). Wahlweise **für mich** (am Server je Benutzer, wie Profil → Dashboard), **für alle Benutzer** (nur Administratoren, wie Einstellungen → Dashboards → „Als Standard“) oder **nur dieses Gerät** (Browser-Speicher). Wirkt sofort, ohne Speichern; derselbe Knopf nimmt es zurück, eine andere Wahl wird dabei nicht überschrieben, sondern genannt. Der Abschnitt zeigt, was dieses Gerät gerade öffnet.
- Nötig, weil Profil und Dashboard-Liste von Home Assistant nur Lovelace-Dashboards und eingebaute Seiten anbieten, keine eigenen Panels. Gesetzt wird `default_panel` unter dem Schlüssel `core` (`frontend/set_user_data` bzw. `frontend/set_system_data`).
- **Grenzen**: Reihenfolge in Home Assistant ist Benutzer → alle → Gerät; „Nur dieses Gerät“ greift also nur, wenn darüber nichts festgelegt ist (für ein Wandpanel mit eigenem Benutzer besser „Für mich“ unter diesem Benutzer). Ältere Home-Assistant-Versionen ohne Speicherung am Server kennen nur „Nur dieses Gerät“. Ist die Visualisierung auf Administratoren beschränkt, sehen andere Benutzer weiter die Übersicht.

### Neu – Wanddisplays: Updates über das Netz
- Mitgelieferte Firmware **0.3.0**. Je Display gibt es eine **Update-Entität** („Firmware Haus Display“, am ESPHome-Gerät) und im Reiter Displays den Knopf **„Update auf …“**: Die Integration schickt dem Gerät Adresse und MD5 der mitgelieferten Firmware (`/haus_visualisierung_static/firmware/…`, interne Adresse von Home Assistant), das Gerät lädt sie selbst, zeigt den Fortschritt und startet neu (API-Aktion `haus_update`, Websocket `haus_visualisierung/display_update`).
- Von 0.2.x auf 0.3.0 einmalig per USB (Assistent „Firmware installieren“); die Entität und der Reiter sagen das.
- **Absicherung**: Firmware 0.3.0 verschlüsselt die API ohne eingebauten Schlüssel – Home Assistant erzeugt beim Übernehmen einen eigenen Schlüssel je Gerät. Danach kann nur Home Assistant das Display steuern und Updates anstoßen; das ESPHome-OTA ohne Passwort entfällt.

### Behoben – Wanddisplay am echten Gerät
- **Touch**: feste Kalibrierung 480 × 480 statt der Grenzen, die der GT911 meldet (manche Geräte melden z. B. 224 × 383, dann war nur ein Teil des Bildschirms bedienbar), und Spiegelung passend zum 180° gedrehten Bild. Rohwerte der Berührungen stehen im ESPHome-Log.
- Keine Scrollbalken mehr in Kacheln und Seiten, Kachelinhalt passt in die Kachel, Wetter- und Modus-Chip wie im Entwurf, einfarbiger Hintergrund ohne Streifen, aktive Seite im Dock hervorgehoben. Update: im Assistenten erneut „Firmware installieren“ oder über ESPHome.
- Hinweiszeile: ohne Meldungen und offene Punkte steht „Alles in Ordnung“ statt einer leeren Fläche unter den Kacheln.

### Performance
- Wanddisplay: unverändert gegenüber 1.13.0 (nur Backend-Text und Firmware-Dateien); das Panel baut nichts zusätzlich.

### Tests
- Wanddisplay: Hinweiszeile „Alles in Ordnung“ und Update-Entität/`display_update` in `test_display.py`; Bedienprüfung „displays_einrichten“ mit Update-Knopf und USB-Hinweis.
- Bedienprüfung „standard“ (Für mich, Für alle mit fremder Benutzerwahl, Nur dieses Gerät, alte HA-Version).

## 1.13.0 – 2026-11-23

### Neu – Wanddisplays einrichten ohne Handarbeit
- **Einstellungen → Displays → „Neues Gerät einrichten“**: Assistent in drei Schritten. **Firmware aus dem Browser flashen** (ESP Web Tools 10.4.0, mitgeliefert unter `frontend/vendor/`), **WLAN per Improv** direkt im Flash-Dialog, dann **„Übernehmen“** und **einem Display zuordnen** (oder daraus ein neues anlegen) – Zuordnen speichert sofort, die Inhalte erscheinen gleich auf dem Gerät. Nichts mehr in YAML, `secrets.yaml` oder den ESPHome-Optionen.
- Die fertige Firmware 0.2.0 (Guition ESP32-S3-4848S040) liegt der Integration bei (`firmware/`, ausgeliefert unter `/haus_visualisierung_static/firmware/<version>/`), damit das private Firmware-Repository nicht erreichbar sein muss. Sie ist für alle Displays gleich (Name mit MAC-Endung).
- **Grenzen**: Flashen aus dem Browser geht nur in **Chrome oder Edge am Computer** und nur, wenn Home Assistant über **HTTPS** geöffnet ist (Web Serial). Sonst zeigt der Assistent den Grund und bietet die Firmware zum Herunterladen an (flashen z. B. mit ESPHome Web). Steht das Gerät in einem anderen Netz (mDNS kommt nicht an), lässt es sich **per IP** hinzufügen.
- „Übernehmen“ bestätigt die ESPHome-Erkennung und setzt beim Gerät „Darf Home-Assistant-Aktionen ausführen“ (Websocket `haus_visualisierung/display_adopt`); gefundene und übernommene Geräte mit Status und Firmware-Version liefert `haus_visualisierung/display_devices`.
- **Push statt Abo**: Ein Display hat jetzt ein Gerät (`device`); die Integration schickt geänderte Bereiche über die ESPHome-Aktion `esphome.<gerät>_haus_daten` und nach `hallo` vom Gerät alles. `display_tap` nimmt auch den Gerätenamen. Firmware 0.1.x (feste Kennung) läuft unverändert weiter; Protokoll bleibt 1.

### Performance
- Großes Testhaus (`tests/perf/measure.py`): Aufbau 5,5–34,1 ms je Seite (Übersicht 13,9–19,4 ms), 0 Neuaufbauten, hass-Setter Ø 22–28 µs – unverändert, der Assistent wird nur im Reiter „Displays“ gebaut. Er fragt die Geräte nur alle 5 s ab, solange der Reiter offen ist, und ersetzt dann nur seine Geräteliste (kein Neuaufbau). ESP Web Tools (536 KB) lädt erst, wenn der Browser flashen kann. Im Backend gehen an die Geräte nur geänderte Bereiche.

### Tests
- `test_display.py`: Feld `device`, Firmware-Auslieferung (Manifest und Abbild), Geräte finden und übernehmen (Erkennung und vorhandener Eintrag), Push nur bei Änderungen, `hallo`, Tipp mit Gerätenamen, Zuordnung aufheben. Bedienprüfung „displays_einrichten“ (Assistent, ESP Web Tools geladen, Übernehmen, Zuordnen mit neuem Display, Fehler per IP, Handy).

## 1.12.0 – 2026-11-23

### Neu – Wanddisplays (ESP32-S3 mit ESPHome)
- **Einstellungen → Displays** (neuer Reiter, `displays`): bis zu sechs Wanddisplays mit Name, Seiten (Start, Energie, Klima, Haus), bis zu vier **Kacheln** auf der Startseite (PV jetzt, Energie heute, Raumklima Ø, Müll und Termine, Wetter, Meldungen, Haushaltsgeräte, Strompreis oder eine Entität), Hinweiszeile, Helligkeit Tag/Nacht und Aufwecken bei Alarm. Änderungen wirken nach dem Speichern sofort, ohne neu zu flashen.
- Je Display die Entität **`sensor.haus_display_<kennung>`**: Zustand = Protokollversion, Attribute mit fertig formatierten Inhalten (Kopf mit Wetter und Hausmodus, Kacheln, Hinweis, Energiefluss, Räume, **Gute-Nacht-Check**, Hausmodus und Meldungen). Gute-Nacht-Check, Müll/Termine (Kalender-API), Wetter (Vorhersage) und Energie heute (selbst aufsummiert, übersteht Neustarts) rechnet dafür jetzt auch das Backend.
- Dienst **`haus_visualisierung.display_tap`**: Gute-Nacht-Punkt oder alle schließen, Hausmodus setzen, Entitäts-Kachel schalten, fertige Geräte quittieren.
- Schnittstelle versioniert in `DISPLAY_PROTOKOLL.md` (Protokoll 1); Firmware im Repository **ha-haus-display**.

### Performance
- Großes Testhaus (`tests/perf/measure.py`): Aufbau 6,4–37 ms je Seite (Übersicht 16–21,7 ms), 0 Neuaufbauten, hass-Setter Ø 18–42 µs. Der Reiter „Displays“ wird nur in den Einstellungen gebaut. Im Backend rechnet der Display-Hub nur, wenn ein Display eingerichtet ist (gebündelt, höchstens einmal je Sekunde bzw. alle 30 s); Kalender alle 15 min, Wetter alle 30 min.

### Tests
- `tests/backend/test_display.py` (Einstellungen, Inhalte, Tippen, Energie heute, Entfernen) und Bedienprüfung „displays“.

## 1.11.0 – 2026-11-23

### Neu – Gute-Nacht- und Verlassen-Check
- Neue Knöpfe **„Gute Nacht“** und **„Ich gehe“** im Schnellzugriff der Übersicht (Cockpit-Spalte, Energieleiste in Aktiv-Fokus und Etagen-Spalten, damit auch auf Handy und Wandpanel). Sie öffnen ein Fenster mit allem, was vor „Nacht“ bzw. „Abwesend“ noch offen ist: **Garage und Tore**, **Fenster und Türen**, **nicht verriegelte Schlösser**, **Geräte** wie Herd, Bügeleisen oder Kaffeemaschine (Schalter mit passendem Namen) und **Licht**; beim Gehen zusätzlich **laufende Medien**.
- Jede Zeile hat ihren Knopf (Schließen, Verriegeln, Ausschalten, Aus, Pause), **„Alles schließen“** erledigt alle auf einmal; Sensoren (Fenster) öffnen per Tippen die Details. Die Liste aktualisiert sich live.
- Umgeschaltet wird **erst nach Bestätigung**: „Nacht einschalten“ bzw. „Trotzdem Nacht/abwesend“, solange noch etwas offen ist. Wird die Alarmanlage dabei scharf geschaltet, steht das im Fenster.
- Auf der **Hausmodus-Karte** im Alarmmanager erscheint der Check ebenfalls, wenn vor Nacht/Abwesend noch etwas offen ist; ist alles zu, schaltet die Karte wie bisher.
- **Einstellungen → Alarme → Gute-Nacht- und Verlassen-Check:** an/aus (`house_mode.check`, Standard an) und **weitere Geräte** (`house_mode.check_devices`, z. B. die Steckdose des Bügeleisens).

### Neu – Anwesenheits-Simulation im Urlaub
- **Einstellungen → Alarme → Anwesenheits-Simulation** (`presence_sim`, Standard aus): ausgewählte Lichter und Rollos (auch Schalter) schalten im Hausmodus **Urlaub** (wählbar, z. B. auch Abwesend) oder solange ein eigener Schalter (`input_boolean`/`switch`) an ist.
- Vorlage ist ein echter Tag aus dem **Verlauf der letzten 1–4 Wochen** (Recorder), bevorzugt derselbe Wochentag; jede Schaltzeit wird zufällig um bis zu ± 15 Minuten (einstellbar) verschoben. Helligkeit und Rollo-Position werden übernommen; beim Start wird der Zustand wie zur selben Uhrzeit am Vorlagetag hergestellt. Um Mitternacht wird der nächste Tag geplant.
- Läuft im Backend, auch ohne offenes Panel, und **endet sofort**, wenn der Modus wechselt (z. B. Rückkehr → Zuhause). Status, nächste Schaltvorgänge und Protokoll in den Einstellungen (Websocket `haus_visualisierung/presence_sim`).

### Neu – Müllabfuhr und Termine
- **„Morgen: Gelbe Tonne, Papier“** in der Kopfzeile (alle Varianten) und im **Bildschirmschoner**, am Vorabend der Abfuhr (Standard ab 17 Uhr) und am Morgen bis 10 Uhr farbig hervorgehoben, mit Farbe und Symbol der Tonne (gelb, Papier, Bio, Grünschnitt, Glas, Rest, Sperrmüll, Schadstoffe). Dazu Termine von heute und morgen („Heute 20:00 Elternabend“); der Tooltip zeigt die nächsten Tage, ein Tipp öffnet den Kalender. Am Handy erscheint nur die hervorgehobene Abfuhr als Symbol.
- Quelle sind **Kalender aus Home Assistant** (Waste Collection Schedule, Abfall-Integrationen, ICS, Google/CalDAV …) über die Kalender-API; ohne sie der nächste Termin aus der Entität. Kalender mit „Abfall“, „Müll“, „Tonne“ … im Namen zählen automatisch als Müllabfuhr.
- **Einstellungen → Darstellung → Müllabfuhr und Termine:** an/aus, Kopfzeile, Bildschirmschoner, Hervorheben ab (Uhr), Vorausschau (Tage) und je Kalender „Müllabfuhr“, „Termine“ oder „Nicht anzeigen“ (`termine`).

### Neu – Rückblick mit Vormonat und Vorjahr
- **Karte „Rückblick“** auf der Energie-Seite (unter dem Verlauf): dieser Monat gegen Vormonat und Vorjahresmonat für **PV erzeugt, Verbrauch, Netzbezug, Einspeisung, Autarkie, Stromkosten und Bilanz** sowie **Ø Außen- und Innentemperatur und Heizgradtage** (20/15). Unter den Vergleichswerten steht die Veränderung (Prozent, Prozentpunkte, € bzw. K), grün wenn besser, orange wenn schlechter.
- Im laufenden Monat werden **gleich lange Abschnitte** verglichen (1. bis heute, letzte volle Stunde); mit den Pfeilen lassen sich frühere Monate ganz vergleichen (bis drei Jahre zurück).
- **Kosten** je Stunde: Netzbezug × Stundenmittel des Preissensors (mit Aufschlag), ohne Preissensor mit dem festen Preis; Bilanz = Kosten minus Einspeisevergütung.
- **Rekorde des Jahres:** bester PV-Tag und -Monat, höchster Tagesverbrauch, wärmster und kältester Tag.
- Daten aus der Langzeitstatistik des Recorders (drei Abfragen der Stundenmittel, eine der Tagesmittel), nur beim Öffnen und Blättern; Zeiträume mit Lücken werden grau markiert.

### Neu – „Fertig“-Meldungen für Haushaltsgeräte
- **Karte „Geräte“** auf der Übersicht (Cockpit rechte Spalte, Aktiv-Fokus, Etagen-Spalten, Hausschnitt): je Gerät „läuft seit 42 min · noch ca. 58 min · 1,9 kW“, „fertig seit 12 min · Dauer 2:28 h · 1,05 kWh · 0,21 € (35 % eigener Strom)“ bzw. der letzte Durchgang mit Schnitt. „Erledigt“ quittiert.
- **Erkennung im Backend** (`appliances.py`), auch ohne offenes Panel: über die Leistung (Steckdose mit Messung; läuft ab 10 W für 1 min, fertig unter 5 W für 5 min, je Gerät einstellbar) oder einen Programmstatus (z. B. Home Connect, Miele). Durchgänge unter 5 min zählen nicht. Restzeit aus einer Entität oder geschätzt aus den letzten zehn Durchgängen.
- **Energie und Kosten je Durchgang:** Energiezähler oder aufsummierte Leistung, Preis aus den Strompreis-Einstellungen (Preissensor bzw. fester Preis); was gerade aus eigenem PV-Strom kommt, kostet nichts (Netz-Sensor der Kopfzeile).
- **Meldung „Waschmaschine fertig“** als Hinweis im Alarmmanager und per Push (mit „Quittieren“). Sie verschwindet beim Quittieren, wenn die Tür aufgeht (optional) oder das Gerät neu startet, spätestens nach 12 Stunden. Feste Regel „Haushaltsgerät fertig“ unter Alarme abschaltbar.
- **Tipp zum Starten:** „Jetzt starten: 2,9 kW PV-Überschuss“, sonst das günstige Zeitfenster eines dynamischen Tarifs oder die Solarprognose („Heute kommen noch 6,2 kWh PV: bis Mittag starten“).
- **Bildschirmschoner:** „Trockner fertig seit 10 min“ bzw. „Spülmaschine noch ca. 20 min“.
- **Einstellungen → Technik → Haushaltsgeräte:** ohne Einträge automatisch erkannt (Leistungssensoren mit Waschmaschine, Trockner, Spülmaschine im Namen); eigene Geräte mit Leistung, Status, Energiezähler, Tür, Restzeit und Grenzen.
- Neuer Sensor **`sensor.haus_geraete`** (Anzahl fertiger Geräte, Einzelheiten im Attribut `geraete`, nicht im Recorder) für eigene Automationen; Websocket-Befehl `haus_visualisierung/appliance_ack`.

### Neu – Wartungsplaner fürs Haus
- **Seite „Wartung“** (Navigation, sobald es Aufgaben gibt; Zahl = fällige): wiederkehrende Aufgaben wie Lüftungsfilter, Rauchmelder testen, Kaminkehrer, Heizungswartung, sortiert nach **Fällig**, **Demnächst** und **Später**, mit Intervall, Fälligkeit („seit 6 Tagen fällig“, „fällig in 8 Tagen · 01.12.2026“), zuletzt erledigt (mit Namen), Notiz und Fortschrittsbalken.
- **„Erledigt“** setzt das nächste Datum und darf jeder Benutzer drücken (nicht nur Administratoren); am selben Tag lässt es sich **rückgängig** machen. Der Stand liegt getrennt vom Layout in `.storage/haus_visualisierung.wartung` und geht live an alle offenen Panels; ein offener Einstellungs-Entwurf überschreibt ihn nicht.
- **Einstellungen → Technik → Wartungsplaner:** Aufgaben frei anlegen (Titel, alle n Tage/Wochen/Monate/Jahre, zuletzt erledigt, Symbol, Notiz), Vorlagen für Filter, Rauchmelder, Kaminkehrer, Heizung, Wasserfilter, Batterien und Auto/Wallbox, Vorlauf für „Demnächst“ (Standard 14 Tage). Monate und Jahre bleiben am selben Tag (31. → Monatsende).
- **Meldungen:** neue feste Regel „Wartung fällig“ (Hinweis, Standard an): fällige Aufgaben erscheinen in der Warnkarte und im Alarmmanager und kommen – wie andere Hinweise – per Push, auch ohne offenes Panel. Neuer Websocket-Befehl `haus_visualisierung/maintenance_done`.

### Geändert – Bildschirmschoner bleibt mittig
- Uhr und Infos im Bildschirmschoner stehen jetzt **standardmäßig fest in der Mitte** statt jede Minute zu wandern.
- Neue Einstellung **Einstellungen → Wandpanel → „Bildschirmschoner wandern lassen“** (`wallpanel.wander`, Standard aus) für alle, die den Einbrenn-Schutz wollen (z. B. OLED). LCDs wie im iPad brennen praktisch nicht ein.

### Tests
- Neue Gruppe `geraete` (Bedienprüfungen): Karte, Texte, PV-Tipp, Meldung, Quittieren, Handybreite, Einstellungen, Schoner. Backend `test_appliances.py`: Erkennung über Leistung mit Pausen und Netzanteil, Status und Tür, Quittieren über Alarmmanager und Websocket, Einstellungen.
- Neue Gruppe `wartung` (23 Prüfungen): Intervalle, Anlegen per Vorlage und eigener Aufgabe, Seite mit Fällig/Demnächst/Später, Zahl an der Navigation, Hinweis in den Meldungen, Erledigt und Rückgängig, Handybreite, Regel aus, Löschen. Backend `test_maintenance.py`: Intervalle, Prüfung der Einstellungen, Erledigt/Rückgängig/Datum, Meldung und Push, Stand gespeichert und bei gelöschten Aufgaben verworfen, Erledigt ohne Administratorrechte.
- Neue Gruppe `gutenacht` (Bedienprüfungen): Knöpfe, offene Punkte je Modus, einzeln und alles schließen, Bestätigen/Abbrechen/Esc, Hausmodus-Karte mit und ohne offene Punkte, eigene Geräte, Abschalten, Handybreite. Die Prüfung „Hausmodus“ geht jetzt durch den Check. Backend: `check` und `check_devices` werden geprüft.
- Anwesenheits-Simulation: Backend (Verlauf auswerten, Plan mit Versatz, Start/Ende nach Modus und Schalter, Rollo-Position, echter Recorder) und neue Gruppe `anwesenheit` der Bedienprüfungen.
- Neue Gruppe `termine` (18 Prüfungen, feste Uhrzeit): automatische Erkennung, Vorabend, Vorrang Termin/Abfuhr, Tooltip, Schoner mit Tonnenfarbe, Rückfall auf Attribute, Handy, Einstellungen speichern. Backend: Einstellungen `termine` werden geprüft.
- Neue Gruppe `rueckblick` (19 Prüfungen): Abfragen, Spalten und Zeilen, Vergleich und Farbe, Kosten mit Stundenpreis bzw. festem Preis, Rekorde, Blättern mit Speicher, keine Abfrage bei neuen Messwerten, ohne Recorder, Handybreite.
- Bedienprüfungen: Schoner standardmäßig mittig, Wandern ein-/ausschaltbar, Schalter in den Einstellungen. Die Prüfung „Schoner passt in die Breite“ hing bisher von der Minute ab (Versatz bis 6 vw) und ist jetzt stabil. Backend: `wander` wird geprüft.

### Performance
- Großes Testhaus (`tests/perf/measure.py`, alle sechs Neuerungen zusammen): Aufbau 8,2–38 ms je Seite (Übersicht 15,2–20,8 ms, Energie 23 ms), 0 Neuaufbauten, hass-Setter Ø 24–34 µs.
- Rückblick: Kennzahlen und Rekorde werden je geladenem Zeitraum gemerkt. Vorher rechnete jeder Neuaufbau der Energie-Seite die Stundenwerte von drei Monaten neu durch (Aufbau rund 90 ms statt 23 ms).

## 1.10.0 – 2026-11-23

### Neu – Vorhersage auf der Übersicht
- **Karte „Vorhersage“** auf der Startseite (Cockpit rechte Spalte, Aktiv-Fokus und Etagen-Spalten unter der Energieleiste, Hausschnitt): jetzt (Temperatur, Lage; Tipp öffnet das Wetter), fünf Tage mit Höchst-/Tiefstwert und Regen, dazu die **Solarprognose** („PV heute 18,5 kWh · noch 4,3 · morgen 24,5 kWh“) und der erwartete Ertrag je Tag, der ertragreichste Tag hervorgehoben. Liegt ein Beschattungshinweis vor, steht er unten in der Karte; ein Tipp öffnet die Seite Beschattung. Gleiches Vorhersage-Abo wie Kopfzeile und Beschattung.
- Solarprognose automatisch aus **Forecast.Solar** (mehrere Dachflächen werden addiert) oder **Solcast** (bis Tag 7); Wh/kWh/MWh werden umgerechnet.
- **Einstellungen → Darstellung → Vorhersage auf der Übersicht:** Karte an/aus, Solarprognose an/aus, eigene Sensoren für „PV-Prognose heute/morgen“.

### Tests
- Neue Gruppe `prognose` (20 Prüfungen): Karte in allen Übersichten, Forecast.Solar mit zwei Dachflächen und Wh, eingestellter Sensor, Hinweis → Beschattung, Handybreite, Abschalten. Backend: Einstellungen `forecast` werden geprüft.

### Performance
- Großes Testhaus (`tests/perf/measure.py`): Aufbau 6,2–36 ms je Seite (Übersicht 15,7–17,9 ms), 0 Neuaufbauten, hass-Setter Ø 22–34 µs. Die Karte „Vorhersage“ nutzt das vorhandene Vorhersage-Abo; die Suche nach Solarsensoren läuft nur, wenn sich die Zustände ändern, und wird gemerkt.

## 1.9.0 – 2026-11-22

### Neu – Wettervorhersage und Beschattung nach Sonne
- **Karte „Sonne & Wetter“** oben auf der Seite Beschattung: Vorhersage für fünf Tage (Lage, Höchst- und Tiefstwert, Regen), heiße Tage hervorgehoben, dazu der aktuelle Sonnenstand. Die Vorhersage kommt über das Abo `weather/subscribe_forecast` von Home Assistant (täglich, sonst stündlich zusammengefasst; ältere Wetter-Integrationen über das Attribut `forecast`).
- **Beschattungshinweise** aus Vorhersage, Sonnenstand am Standort von Home Assistant und Ausrichtung der Fenster:
  - heute, solange die Sonne auf einer Seite steht: „Sonne auf der Südseite bis 15:00 · 2 von 2 Rollos offen“, mit Knopf „Schließen“ für genau die offenen Rollos dieser Seite;
  - heute vor der Sonne: „Westrollos bis 13:00 schließen“ (eine halbe Stunde vorher);
  - für morgen: „Morgen 31 °C: Südrollos bis 08:45 schließen“ mit den Sonnenzeiten je Seite.
  Ein heißer Tag beginnt bei 26 °C (einstellbar) und gilt nur bei Sonne oder leichter Bewölkung. Ohne Ausrichtung gibt es einen allgemeinen Hinweis. Geschaltet wird nie automatisch: „Schließen“ fragt vorher nach.
- **Kopfzeile:** Das Wetter zeigt zusätzlich „morgen 31°“; liegt ein Hinweis vor, ist es dezent umrandet, und der Tooltip nennt die Vorhersage für drei Tage und die Kurzform, z. B. „Morgen 31 °C, Südrollos und Westrollos rechtzeitig schließen“. Die Kopfzeile nutzt jetzt dieselbe Wetter-Entität wie das Wandpanel.
- **Bildschirmschoner:** zusätzlich „Morgen 31° / 17°“ und die Kurzform des Hinweises.
- **Einstellungen → Technik → Beschattung:** Hinweise an/aus, Grenze für heiße Tage und die Himmelsrichtung je Rollo (acht Richtungen oder „Nicht beschatten“). „Automatisch“ liest die Richtung aus dem Namen, z. B. „Rollo Südwest“. Garagentore bleiben außen vor.

### Tests
- Neue Gruppe `wetter` der Bedienprüfungen (23 Prüfungen): Abo der Vorhersage, Karte mit fünf Tagen, Aktualisierung bei neuer Vorhersage, allgemeiner Hinweis ohne Ausrichtung, Hinweise je Seite und Reihenfolge, Kopfzeile, Hinweise zu festen Uhrzeiten (vor der Sonne, mittags, abends), „Schließen“ nur mit Rückfrage und nur für die offenen Rollos der Seite (eigene Seite mit fester Uhrzeit), Bildschirmschoner, Ausrichtung aus dem Namen und Speichern.
- Backend: `tests/backend/test_shading.py` prüft die Einstellungen (Grenze 18–40 °C, nur `cover.*` mit gültiger Richtung).
- Das Harness liefert Standort und eine Tagesvorhersage (`__api.fcSet(...)`).

### Performance
- Großes Testhaus (`tests/perf/measure.py`, alle drei Neuerungen zusammen): Aufbau 7,6–25,4 ms je Seite, 0 Neuaufbauten, hass-Setter Ø 20–39 µs. Die Vorhersage kommt per Abo (eins je Wetter-Entität, nur solange ein Panel offen ist); die Sonnenzeiten werden je Tag und Seite einmal berechnet (144 Schritte) und gemerkt, die Karte „Sonne & Wetter“ frischt sich bei Rollo-Änderungen, neuer Vorhersage und alle 30 s auf.

### Neu – Woche, Monat und Jahr in den Verläufen
- **Zeitraum umschalten:** Die Kopfkarten der Klimaseite (Temperaturen, Luftfeuchte) und der Verlauf auf der Energie-Seite haben einen Umschalter „24 h · Woche · Monat · Jahr“. Die Wahl gilt je Karte und wird im Browser gemerkt; beim Umschalten wird nur die Karte neu gezeichnet.
- **Langzeitstatistik des Recorders:** Woche und Monat kommen als Stundenmittel, das Jahr als Tagesmittel. Diese Statistik bleibt in Home Assistant dauerhaft erhalten, auch wenn der Verlauf nach 10 Tagen gelöscht wird. Sensoren ohne `state_class` haben keine Langzeitstatistik; die Karte sagt das dann.
- **Klima:** Haus Ø und Außen über 7 bzw. 30 Tage oder 12 Monate; Achse mit Wochentagen, Datum der Montage bzw. Monaten; der Zeiger zeigt Tag und Stunde bzw. das Datum; die Spanne außen gilt für den gewählten Zeitraum.
- **Energie:** Statt der Leistungskurve Balken mit Erzeugung und Verbrauch in kWh je Tag (Woche, Monat) bzw. je Monat (Jahr), darüber die Summen (erzeugt, verbraucht, bezogen, eingespeist, Autarkie, Eigenverbrauch), der beste Tag bzw. Monat der PV und der Verbrauch im Schnitt pro Tag. Der Zeiger zeigt je Balken Erzeugung, Verbrauch, Bezug und Einspeisung. Beim Jahr bleibt das Netz bei Stundenmitteln, damit Bezug und Einspeisung eines Tages nicht gegeneinander aufgehen.

### Performance
- 24 h unverändert. Woche, Monat und Jahr laden je eine Abfrage pro Karte (Energie-Jahr zwei), danach 30 Minuten aus dem Speicher; die Balken werden höchstens jede Minute neu gezeichnet.

### Neu – Strompreis und Stromkosten
- **Karte „Strompreis“ auf der Seite „Energie“:** Preis jetzt mit Einordnung (günstig, mittel, teuer), Ø heute und das günstigste Zeitfenster der nächsten Stunden (Länge einstellbar, Standard 3 h). Liefert der Preissensor Preise für später, zeigen Balken die Stundenpreise bis morgen; die laufende Stunde und das günstigste Fenster sind hervorgehoben.
- **Kosten heute:** Netzbezug in € (je 5 Minuten mit dem Preis dieser Zeit), Einspeisevergütung, was eigener Strom (PV und Speicher) gespart hat, und die Bilanz – aus demselben Verlauf wie „Heute“, ohne zusätzliche Abfrage.
- **Wallbox:** Preis jetzt, „Günstig laden“ mit dem besten Zeitfenster und was das Laden gerade kostet (nur der Anteil aus dem Netz, z. B. „75 % aus dem Netz“; bei Überschuss „Lädt gerade mit eigenem Strom“). Gilt auf der Energie-Seite und im Raum der Wallbox.
- **Preissensor automatisch erkannt:** Sensor mit Einheit „…/kWh“ oder „…/MWh“ (z. B. Tibber, Nordpool, EPEX Spot, Energi Data Service, evcc); Preise für später aus den üblichen Attributen (`raw_today`/`raw_tomorrow`, `today`/`tomorrow`, `data`, `prices`). Werte in ct oder € werden am Zustand des Sensors abgeglichen.
- **Einstellungen → Darstellung → Strompreis:** Preissensor wählen oder abschalten, Aufschlag auf den Sensorpreis (für reine Börsenpreise), fester Preis ohne Sensor (Standard 30 ct/kWh), Einspeisevergütung (Standard 8 ct/kWh) und Länge des Zeitfensters.

### Tests
- Neuer Abschnitt `strompreis` (Gruppe `energie`): erkannter Sensor, Preis und Einordnung, Balken, Kosten, Wallbox-Hinweis, Aufschlag, fester Preis, ohne Recorder, Einstellungen und Handy. Das Harness hat dafür einen Nordpool-ähnlichen Preissensor. Backend: Speichern der Einstellungen `price`.

## 1.8.1 – 2026-11-22

### Behoben
- **Zeitachse der Verläufe auf dem Handy:** Je nach Uhrzeit lag die letzte Stundenbeschriftung (z. B. „18 Uhr“) über „jetzt“. Der Platz für „jetzt“ richtet sich jetzt nach der Breite des Verlaufs in Pixeln statt nach festen 10 %; betrifft die Kopfkarten der Klimaseite, den Verlauf 24 h auf Raumseiten und die Energie-Seite. Bei geänderter Breite wird die Achse neu beschriftet.

### Tests
- Die vier Prüfungen „lange Namen – nichts überlappt“ (Klima- und Raumseite, kompakt und Komfort) schlugen nur zu bestimmten Uhrzeiten fehl (jeweils etwa 25 Minuten ab 2:25, 8:25, 14:25 und 20:25 Uhr); jetzt grün.

### Performance
- Unverändert gegenüber 1.8.0: eine zusätzliche Breitenabfrage je Verlauf und Aktualisierung (höchstens alle 15 s).

### Tests
- Bedienprüfungen in 14 Gruppen mit 30 Abschnitten aufgeteilt, die jeweils auch einzeln laufen: `python3 tests/interact.py klima energie` (Übersicht mit `--liste`). Ohne Angabe läuft wie bisher alles, so auch in der CI.
- Neu `tests/changed.py`: wählt anhand der Änderungen gegenüber `main` (auch nicht committete und neue Dateien) die passenden Gruppen aus, z. B. bei einer Änderung an `klima.js` nur Klima, Energie, Warnungen und die Handy-Prüfungen (≈ 1 min statt ≈ 3 min). Gemeinsam genutzte Module und das Harness lösen weiterhin alle Prüfungen aus.

## 1.8.0 – 2026-11-22

### Verbessert – Raum-Verläufe auf der Klimaseite besser lesbar
- **Gleiche Skalenhöhe für alle Räume:** Jede Temperaturkurve zeigt jetzt mindestens 6 °C um den eigenen Verlauf statt einer eigenen, eng gezogenen Achse. Gleiche Schwankungen sehen in jedem Raum gleich groß aus; ein Raum, der nur um 0,5° schwankt, wirkt nicht mehr wie einer mit 3°. Die Feuchte hat eine feste Skala von 30–80 % (bei Werten außerhalb erweitert).
- **Größer:** Die Kurven in der Tabelle nutzen den freien Platz (bis ca. 440 statt 190 px breit, 38 statt 28 px hoch).
- **Zeitbezug:** Die Nacht (22–6 Uhr) ist dezent schattiert, feine Striche markieren 0, 6, 12 und 18 Uhr. Ein Punkt am Linienende zeigt „jetzt“, daneben der aktuelle Wert fett und darunter die Spanne der letzten 24 h.
- **Feuchte:** Wohlfühlband 40–60 % wie in der Kopfkarte; Abschnitte über der Grenze für Schimmelrisiko werden rot gezeichnet, Punkt und Wert ebenfalls, solange der Raum darüber liegt.
- Der Zeiger beim Überfahren rechnet jetzt nur über die Kurve (vorher zählte die Beschriftung daneben mit).

### Tests
- Bedienung: 414 Prüfungen grün (3 neu): gleiche Skalenhöhe aller Raum-Verläufe (mind. 6°), Nacht, 6-Stunden-Striche, Punkt und Wert bei „jetzt“ und Breite der Kurve; bei der Feuchte feste Skala 30–80 %, Wohlfühlband und roter Abschnitt nur im Raum über der Grenze.

### Performance
- Großes Testhaus: Klimaseite Aufbau 19–35 ms (Vergleich auf demselben Rechner mit 1.7.1: 22–27 ms, Messrauschen), 0 Neuaufbauten, hass-Setter Ø 24–26 µs, Aktualisierer und DOM-Änderungen je Minute unverändert. Nacht und Zeitstriche werden höchstens alle 5 Minuten neu gezeichnet.

## 1.7.1 – 2026-11-22

### Umbau – Frontend in Module aufgeteilt
- Die bisher über 6.000 Zeilen lange `frontend/haus-visualisierung.js` ist jetzt ein kleiner Einstiegspunkt, der 23 ES-Module aus `frontend/modules/` lädt: Grundlagen, Hausmodell, HTML-Bausteine, Aktualisierer, Warnungen, Verlauf, Technik, Klima, Energie, Stile, Basisklasse, Karten und das Panel. Das Panel ist in Teile gegliedert (Klingel, Wandpanel, Alarmseite, Ansichten, Kompakt-Seiten, Einstellungen, Aktionen), die zu einer Klasse zusammengesetzt werden.
- Reiner Umbau ohne neue Funktion und ohne Build-Schritt: Home Assistant lädt die Module direkt. Der Code ist unverändert verschoben; angepasst sind nur die Zusammensetzung des Panels aus seinen Teilen, die Tabelle der Aktualisierer (wird in `bindungen.js` gefüllt, damit die Module nicht im Kreis voneinander abhängen) und relative `module_url` eingebetteter Panels, die wie bisher gegen den Einstiegspunkt aufgelöst werden.
- **Pfad mit Version:** Das Frontend liegt jetzt unter `/haus_visualisierung_static/<Version>/`. So lädt der Browser nach einem Update auch alle Module neu und mischt keine alten mit neuen Dateien.
- Die Versionsnummer des Frontends steht in `frontend/modules/version.js`; `scripts/bump_version.py` und `scripts/check_version.py` sind angepasst. Das Installations-ZIP und das Release enthalten die Module automatisch.

### Tests
- Bedienung: alle 411 Prüfungen unverändert grün. Der Test-Server liefert Einstiegspunkt und Module direkt aus der Integration.
- Backend: neu `test_frontend.py` (21 Backend-Tests): jeder Import zeigt auf eine vorhandene Datei, kein Modul ist verwaist, und Home Assistant liefert Einstiegspunkt und Module unter dem Pfad mit Version aus.

### Performance
- Großes Testhaus wie bei 1.7.0: 0 Neuaufbauten, hass-Setter Ø 23–41 µs, Aufbau der Seiten 6–25 ms (vorher 9–33 ms, Messrauschen). Aktualisierer und DOM-Änderungen je Minute gleich.
- Erstes Laden im Test ohne Browser-Cache: Panel nach ≈ 180 ms statt ≈ 140 ms sichtbar, weil 24 statt einer Datei geladen werden. Danach kein Unterschied.

## 1.7.0 – 2026-11-22

### Neu – Energie-Seite
- **Neue Seite „Energie“** in der Navigation (nach Klima), sobald PV, Netz, Hausverbrauch oder ein Speicher bekannt sind. Kompakt, Komfort und Handy.
- **Energiefluss:** PV oben, Netz links, Speicher rechts, Wallbox unten, das Haus in der Mitte. Punkte laufen in Flussrichtung, schneller bei mehr Leistung. Netz zeigt „Bezug“ oder „Einspeisung“, der Speicher Ladestand und „lädt“ oder „entlädt“. Ein Tipp öffnet die Details der Entität. Bei „Bewegung reduzieren“ ohne Animation.
- **Jetzt:** Autarkie, Eigenverbrauch, Gesamtverbrauch (mit Anteil der Wallbox), Speicher. Im Seitenkopf „Speist … ein“ bzw. „Bezieht … aus dem Netz“.
- **Heute** (seit Mitternacht, aus dem Verlauf berechnet): erzeugt, verbraucht, bezogen, eingespeist, Autarkie, Eigenverbrauch und ein Balken „eigene Energie / aus dem Netz“. Keine zusätzlichen Zähler nötig.
- **Leistung 24 h:** PV als Fläche, Verbrauch und Netz (unter null = Einspeisung) mit einer kW-Achse; Zeiger zeigt Uhrzeit und alle Werte.
- Die **Wallbox-Karte** mit Lademodus und Ziel steht auch auf der Energie-Seite, ein Knopf führt zur Solar-Verknüpfung.
- **Ein Tipp auf die Energie-Karte bzw. das Dach** öffnet jetzt die Energie-Seite (ohne Energiedaten wie bisher die erste Verknüpfung).
- **Einstellungen → Darstellung → Energie:** neu „Speicher-Leistung“ (leer = automatisch erkannt), „Vorzeichen umkehren“ für Netz und Speicher, Seite abschaltbar. Neue Einstellung `energy`.

### Tests
- Bedienung: 23 neue Prüfungen (411 Prüfungen): Navigation, Tipp auf die Energie-Karte, eine gesammelte Abfrage, Fluss mit allen Knoten und Flussrichtungen, Kennzahlen jetzt und heute, Verlauf mit Zeiger, Wallbox, Live-Werte ohne Neuaufbau und ohne Abfrage, Vorzeichen umkehren, Details per Tipp, abschaltbar, ohne Recorder, Komfort, Einstellungen, Handy 390 px ohne Überlappung. Die Prüfung „Energie-Karte öffnet Solar“ geht jetzt über die Energie-Seite.
- Backend: Einstellung `energy` wird geprüft (18 Backend-Tests).
- Testhaus: Speicher-Leistung ergänzt, Netz passend zur Bilanz (5,5 kW Bezug), Energie-Sensoren mit Statistik und Tagesgang.

### Performance
- Genau eine Recorder-Abfrage für alle Leistungen der Seite (5-Minuten-Statistik), danach fortgeschrieben; beim Blättern innerhalb von 10 Minuten keine weitere Abfrage.
- Großes Testhaus: Energie-Seite 10 ms Aufbau, 0 Neuaufbauten, hass-Setter Ø 17 µs. Ein neuer Leistungswert kostet ≈ 0,12 ms (Fluss und Kennzahlen sofort). Verlauf und Tagesbilanz werden höchstens alle 15 s neu gerechnet (≈ 0,9 ms). Fremde Sensoren lösen nichts aus.
- Übrige Seiten unverändert: 0 Neuaufbauten, hass-Setter Ø 17–32 µs.

## 1.6.0 – 2026-11-22

### Neu – Luftfeuchte und Taupunkt auf der Klimaseite
- **Kopfkarte „Luftfeuchte 24 h“** neben „Temperaturen 24 h“ (Kompakt und Komfort; am Handy untereinander): Haus-Durchschnitt der relativen Feuchte und Außenfeuchte in einem Diagramm mit %-Achse, Wohlfühlbereich 40–60 % als Band und die Grenze für Schimmelrisiko als gestrichelte Linie. Innen orange, außen blau wie bei den Temperaturen. Werte am Linienende, Zeiger mit Uhrzeit und beiden Werten.
- **Kennzahlen:** Innen Ø, feuchtester Raum (gelb ab der Schimmel-Grenze) und trockenster Raum mit Namen, Taupunkt innen (Ø der Räume), außen mit Taupunkt.
- **Lüftungshinweis** nach absoluter Feuchte (g/m³) innen und außen: „Lüften lohnt sich“ (draußen mindestens 2 g/m³ trockener), „Lüften bringt wenig“ oder „Draußen feuchter“. Außenwerte vom Außenfühler (am Namen erkannt: Außen, Garten …), sonst von der Wetter-Entität.
- **Taupunkt je Raum** in der Kompakt-Tabelle unter der Feuchte und in den Komfort-Raumkacheln.
- **Verlauf je Raum umschaltbar** zwischen Temperatur und Feuchte („Verlauf je Raum“ oben rechts, je Gerät gemerkt). Der Feuchte-Verlauf zeigt die Grenze für Schimmelrisiko statt der Soll-Temperatur.

### Neu – Warnregel „Schimmelrisiko – jetzt lüften“
- Feste Regel im Alarmmanager (Panel und Backend, also auch als Push): Raumfeuchte ab **65 %** für mindestens **30 Minuten** meldet „Schimmelrisiko · Raum“ mit Feuchte, Temperatur und Taupunkt. Kurzes Duschen oder Kochen meldet nicht.
- Entwarnung erst 3 Prozentpunkte unter der Grenze, damit die Meldung nicht flattert. Steht im Raum ein Fenster offen, wird schon gelüftet: keine Meldung.
- Ist es draußen feuchter als drinnen (Sommer, Gewitter), steht statt „jetzt lüften“ der Hinweis „draußen feuchter, besser heizen oder entfeuchten“.
- Gilt standardmäßig nur im Hausmodus Zuhause. Grenze (50–90 %) und Wartezeit (0–240 min) unter Einstellungen → Alarme; die Regel ist für Aktionen wählbar.
- Taupunkt und absolute Feuchte nach der Magnus-Formel, in Panel und Backend gleich gerechnet. Außenbereiche zählen nicht.

### Neu – Installation über HACS
- Das Repository lässt sich in HACS als benutzerdefiniertes Repository (Typ Integration) hinzufügen; Updates kommen danach per Klick.
- Workflow „Release“: Ein Tag `vX.Y.Z` baut das ZIP mit `scripts/build_zip.py` und veröffentlicht ein GitHub-Release mit dem CHANGELOG-Abschnitt. Passt der Tag nicht zu `manifest.json`, bricht er ab.
- Workflow „HACS-Prüfung“ (HACS-Action und hassfest) bei jedem PR.
- `manifest.json`: Dokumentation, Fehlermeldungen (Issues) und Codeowner zeigen auf dieses Repository.

### Tests
- Tests laufen automatisch bei jedem Pull Request und Push auf `main` (GitHub Actions): Versionsprüfung, Backend-Tests und Bedienprüfungen im Browser.
- Die Browser-Prüfungen laden die echte Frontend-Datei statt einer Kopie im Harness; `tests/harness/panel.js` ist entfernt. `tests/interact.py` meldet Fehler jetzt auch über den Rückgabewert.
- Bedienung: 31 neue Prüfungen (389 Prüfungen): Feuchte-Karte (Kurven, Kennzahlen, Taupunkt, Lüftungshinweis in beide Richtungen, Band, Grenze, Achse, Zeiger), weiterhin eine Statistik- und eine Verlaufsabfrage für die ganze Seite, Taupunkt je Raum, Umschalter Temperatur/Feuchte in Kompakt und Komfort und je Gerät gemerkt, Live-Werte ohne Neuaufbau und ohne Abfrage, Schimmelrisiko (Wartezeit, offenes Fenster, Rückfall, draußen feuchter, Übernahme vom Backend nach Neuladen), Einstellungen, Handy 390 px. Die Klimaseite steht jetzt auch in `tests/perf/measure.py`.
- Backend: 3 neue Tests (18 Backend-Tests): Formeln gegen Tabellenwerte, Wartezeit und Rückfall mit vorgerückter Uhr, offenes Fenster, draußen feuchter, Hausmodus, Grenzen der Einstellungen.
- Test-Harness: Außenfeuchte im Garten und Feuchte an der Wetter-Entität.

### Performance
- Weiterhin eine Statistik-Abfrage für die ganze Klimaseite. Feuchtefühler ohne `state_class` kommen in einer gesammelten Verlaufsabfrage dazu (vorher wurden sie dort nicht geladen). Beide Karten und alle Raum-Verläufe teilen sich die Daten, auch beim Umschalten keine weitere Abfrage.
- Großes Testhaus (24 Räume): Klimaseite 27 ms Aufbau (Kompakt, vorher 16,7 ms), 42 ms (Komfort, vorher 25 ms) durch die zweite Karte und die Taupunkte. Eine geänderte Raumfeuchte kostet ≈ 0,38 ms (Kennzahlen, Taupunkt, Warnregel), vorher ≈ 0,09 ms. Die Feuchte-Kurve wird wie die Temperatur höchstens alle 15 s neu gerechnet.
- Warnregeln im Panel: 0,09 ms je Auswertung statt 0,06 ms. Der Alarmmanager beobachtet nur die Raumfeuchte, nicht Temperatur und Außenfühler: auf der Seite Alarme 0 DOM-Änderungen bei Temperaturänderungen.
- Übrige Seiten unverändert: 0 Neuaufbauten, hass-Setter Ø 24–31 µs (1.4.0 am selben Rechner: 24–35 µs). Backend: Auswertung weiter 0,04 ms je Durchlauf.

## 1.4.0 – 2026-11-22

### Neu – Temperaturverläufe auf der Klimaseite
- **Kopfkarte „Temperaturen 24 h“** (Kompakt und Komfort): Haus-Durchschnitt aller Innenräume und Außentemperatur der letzten 24 Stunden in einem Diagramm mit einer gemeinsamen °C-Achse. Werte direkt am Linienende, Legende mit aktuellen Werten. Maus oder Finger zeigen Uhrzeit und beide Werte.
- **Kennzahlen:** Innen Ø, kühlster und wärmster Raum (mit Namen), Außen mit der Spanne der letzten 24 Stunden, Anzahl heizender Räume.
- **Verlauf je Raum:** in der Kompakt-Tabelle als neue Spalte „24 h“, in Komfort in der Raumkachel. Darin die Temperaturkurve, die Soll-Temperatur des Thermostats als gestrichelte Linie und die Tagesspanne (min–max); Zeiger zeigt den Wert zu jeder Uhrzeit.
- Farben für innen und außen auf der dunklen Fläche geprüft: Helligkeit, Kontrast und Unterscheidbarkeit bei Farbsehschwäche.
- Die Einstellung heißt jetzt „Verläufe (Raumseiten und Klima)“ und schaltet beides ab.

### Tests
- Bedienung: 14 neue Prüfungen (358 Prüfungen): eine gesammelte Abfrage, Kurven, Kennzahlen, Achse, Beschriftung am Linienende, Zeiger, Raum-Verlauf mit Soll-Linie und Spanne, Live-Werte ohne Neuaufbau und ohne Abfrage, Komfort-Kacheln, ohne Recorder, abschaltbar.
- Backend unverändert (15 Backend-Tests).

### Performance
- Genau eine Recorder-Abfrage für alle Fühler der Seite, auch Außenbereiche (5-Minuten-Statistik). Vorher wäre jeder Außenbereich einzeln geladen worden; beim Messen gefunden und behoben. Beim Blättern innerhalb von 10 Minuten keine weitere Abfrage.
- Großes Testhaus (24 Räume): Klimaseite 19,5 ms Aufbau (Kompakt), 27,4 ms (Komfort). Eine geänderte Raumtemperatur kostet ≈ 0,35 ms. Der Haus-Durchschnitt wird höchstens alle 15 s neu berechnet, die Kennzahlen sofort. Fremde Sensoren lösen nichts aus.
- Übrige Seiten unverändert: 0 Neuaufbauten, hass-Setter Ø 18–33 µs.

## 1.3.1 – 2026-11-20

### Behoben
- **„Fenster und Türen erst melden nach … Minuten“ wurde in heizenden Räumen nicht beachtet.** Heizt ein Raum gerade (z. B. Fußbodenheizung mit `hvac_action: heating`), ersetzt „Fenster offen beim Heizen“ die normale Fenstermeldung. Diese Meldung kam sofort, ohne Verzögerung, als Push und im Panel. Jetzt gilt die eingestellte Zeit für beide Meldungen. Kurzes Lüften unter der eingestellten Zeit löst keine Meldung mehr aus.

### Tests
- Backend: neuer Test „Verzögerung auch beim Heizen“ mit vorgerückter Uhr: keine Meldung nach 9 Minuten, beide Meldungen nach 11 Minuten, keine Meldung bei 5 Minuten Lüften. Er schlägt mit dem alten Code fehl (15 Backend-Tests).
- Bedienung: 2 neue Prüfungen für die Anzeige im Panel (344 Prüfungen).

### Performance
- Unverändert: Auswertung der Warnregeln 0,04 ms je Durchlauf (Backend); im Panel eine Prüfung mehr je offenem Kontakt. Verzögerte Meldungen erscheinen über den vorhandenen 30-Sekunden-Takt, ohne neuen Timer.

## 1.3.0 – 2026-11-20

### Neu – Wandpanel-Modus
- **Je Gerät einschaltbar:** Einstellungen → Darstellung → Wandpanel → „Als Wandpanel nutzen“ oder die Adresse mit `?wandpanel=1` öffnen (z. B. im Kiosk-Browser; `?wandpanel=0` schaltet aus). Gilt nur für diesen Browser und sofort, ohne Speichern. Andere Geräte bleiben normal.
- **Vollbild:** Die Seitenleiste von Home Assistant wird auf dem Wandpanel ausgeblendet und beim Ausschalten auf die vorherige Einstellung zurückgesetzt. Beim ersten Tippen geht der Browser in den Vollbildmodus. Beides ist abschaltbar.
- **Bildschirmschoner** nach 5 Minuten ohne Berührung (einstellbar, 0 = nie): große Uhr, Datum, Wetter mit Außentemperatur, PV-Leistung, Hausmodus und der Zustand der Meldungen („Alles in Ordnung“ oder die wichtigste Meldung, Alarme pulsierend).
  - Der Inhalt rückt jede Minute ein Stück weiter, damit nichts einbrennt.
  - Nachts (Hausmodus Nacht oder 23–6 Uhr) ist er dunkler. Optional wird er nach weiteren Minuten ganz schwarz (für OLED-Bildschirme).
- **Aufwecken:** Ein Tipp beendet den Schoner und löst nichts darunter aus. Die Klingel weckt immer und zeigt das Klingel-Overlay, ein neuer Alarm weckt (abschaltbar). Optional weckt ein Bewegungsmelder am Panel wie eine Berührung.
- **Rückkehr zur Startseite** nach 2 Minuten ohne Berührung (einstellbar, 0 = nie). Nicht bei ungespeicherten Einstellungen und nicht während die Klingel offen ist.
- Knopf **„Ruhe“** in der Navigation (nur auf Wandpanels) startet den Schoner sofort; „Bildschirmschoner zeigen“ in den Einstellungen zum Ausprobieren.
- Neue Einstellung `wallpanel` (Zeiten, Schalter, Wetter-Entität, Bewegungsmelder).

### Tests
- Bedienung: 26 neue Prüfungen (342 Prüfungen). Einschalten per Adresse und je Gerät gemerkt, Seitenleiste, Rückkehr nach 2 Minuten, Schoner nach 5 Minuten mit allen Inhalten, Tipp weckt ohne Auslösen und der nächste Tipp wirkt wieder, schwarz, Nacht, Wecken durch Alarm, Klingel und Bewegungsmelder, keine Rückkehr bei ungespeicherten Einstellungen, Zeiten speichern, Ruhe-Knopf, Ausschalten, Handy 390 px.
- Backend: Einstellung `wallpanel` wird geprüft (14 Backend-Tests).

### Performance
- Ohne Wandpanel kein zusätzlicher Takt und keine Listener.
- Auf dem Wandpanel ein Takt alle 5 s, nur bei sichtbarem Tab: 0,8 µs wach, 3 µs mit Schoner. Der Inhalt des Schoners wird nur einmal je Minute bzw. bei neuen Meldungen neu gefüllt (≈ 0,4 ms).
- Panel: Übersicht 13–21 ms Aufbau, 0 Neuaufbauten, hass-Setter Ø 23–33 µs. 1.2.0 direkt davor auf demselben Rechner: 26–34 µs.

## 1.2.0 – 2026-11-20

### Neu – Heizung im Heizungsraum
- **Karte „Heizung“** auf der Raumseite des Heizungsraums (Kompakt und Komfort) mit drei Feldern:
  - **Speicher:** Schichtung als Farbverlauf von oben nach unten mit den Temperaturen der Fühler, dazu Ladung in % und Durchschnitt. Die Grenzen „kalt“ und „heiß“ sind einstellbar (Standard 30 und 65 °C).
  - **Kamin:** Temperatur mit Zustand (heizt, kühlt ab, aus; ab 50 °C einstellbar), Pumpe mit Drehzahl oder an/aus und dem Hinweis „lädt den Speicher“, solange die Pumpe läuft.
  - **Heizkurve:** Kurve über −20 bis +20 °C mit Minimum, Maximum, Heizgrenze und Betriebspunkt. Dazu Außentemperatur, Soll-Vorlauf, Ist-Vorlauf als Ring und Abweichung in Farbe (grün bis 1 K, gelb unter 3 K, rot darüber), Status „Heizbetrieb“ oder „über Heizgrenze“, Kurvenparameter und Mischer mit Stellgröße und Reglerstatus. Mit Maus oder Finger liest man den Vorlauf für jede Außentemperatur ab.
- Passt zur Integration **„Heizkurve Fußbodenheizung“**: Sollwert, Kurvenpunkte (Attribut `curve`), Parameter und Mischer-Stellgröße werden automatisch erkannt. Ohne Integration rechnet das Panel die Kurve selbst, mit derselben Formel und eigenen Werten für Steilheit, Niveau, Raum, Minimum, Maximum und Heizgrenze.
- Kopfzeile der Karte: Speicherladung, Kamin (wenn er heizt) und Soll-Vorlauf. Werte und Fühler öffnen die Details.

### Neu – Wallbox in der Einfahrt
- **Karte „Wallbox“** auf der Raumseite der Einfahrt mit Ladeleistung und Zustand (lädt, angesteckt, kein Fahrzeug), Ladestand des Autos mit Ziel-Markierung und Reichweite sowie der in der Sitzung geladenen Energie.
- **Lademodus** per Knopf: Aus, Sofort, Min + PV, PV, bzw. die Optionen der Auswahl-Entität. **Ziel-Ladestand** mit − / +.
- Erkennt die Entitäten von **EVCC** und vielen Wallboxen (go-e, easee, Wattpilot, openWB, KEBA …) am Namen.

### Neu – Einstellungen → Technik
- Neuer Reiter **Technik** mit den Abschnitten Heizung und Wallbox. Er zeigt, was erkannt wurde (z. B. „Raum Heizungsraum · 3 Speicherfühler · Kamin · Heizkurve …“); jedes leere Feld nennt die automatische Zuordnung. Jede Zuordnung lässt sich von Hand setzen, auch der Raum, in dem die Karte erscheint.
- Speicherfühler per Ziehen von oben nach unten sortieren, hinzufügen, entfernen oder auf „Automatisch“ zurücksetzen. Beide Karten sind einzeln abschaltbar.

### Geändert
- Entitäten, die die Heizungs- oder Wallbox-Karte zeigt, stehen nicht noch einmal in den Blöcken bzw. Pins des Raums. Ist die Karte aus, erscheinen sie wie bisher.

### Tests
- Bedienung: 35 neue Prüfungen (316 Prüfungen). Speicher (Reihenfolge, Ladung), Kamin live ohne Neuaufbau, Heizkurve (Werte, Abweichung, Mischer, Zeiger), Formel gegen die Beispielwerte der Integration (−10 → 29,3 · 0 → 26,7 · 10 → 23,7 °C), Kurve ohne Kurvenpunkte, über Heizgrenze. Wallbox (Werte, Lademodus, Ziel +, angesteckt, kein Fahrzeug, keine Doppelung). Technik-Reiter (Erkanntes, Platzhalter, Ziehen der Fühler, Raum wählen, eigene Kurve, Automatisch, abschalten). Handy 390 px ohne Überbreite und Überlappung.
- Backend: Einstellungen `heating` und `wallbox` werden geprüft (Entitäts-IDs, Grenzen, Minimum/Maximum, unbekannte Schlüssel) (14 Backend-Tests).
- Test-Harness: Integration „Heizkurve Fußbodenheizung“ (Sollwert mit Kurvenpunkten, Mischer) und EVCC-Ladepunkt nachgebaut.

### Performance
- Panel: Übersicht 14–22 ms Aufbau, 0 Neuaufbauten; hass-Setter Ø 26–32 µs. Zum Vergleich 1.1.0 am selben Tag und Rechner: 22–32 µs. Der Unterschied zu den Zahlen von 1.1.0 liegt am Messrechner, der Setter ist unverändert.
- Heizungsraum: Aufbau 9,6 ms, Wertänderung ≈ 0,5 ms; Einfahrt: 6,6 ms, ≈ 0,26 ms (inklusive Test-Harness). Beide Karten schreiben nur neu, wenn sich einer ihrer Werte ändert. Fremde Sensoren lösen nichts aus.
- Erkennung von Heizung und Wallbox: 0,22 ms je Neuaufbau des Modells (großes Testhaus, ≈ 700 Entitäten; Modell 0,68 statt 0,56 ms). Sie läuft nur bei Änderungen an Bereichen, Geräten oder Entitäten, nicht bei Zustandsänderungen.

## 1.1.0 – 2026-11-19

### Neu – Verlauf auf Raumseiten
- **Temperatur und Luftfeuchte der letzten 24 Stunden** als Verlaufskarte auf jeder Raumseite (Kompakt und Komfort), direkt unter dem Raumkopf. Beide Linien in einer Fläche, eigene Skalen links (°C) und rechts (%), Zeitachse mit 0, 6, 12 und 18 Uhr bis „jetzt“.
- Legende mit aktuellem Wert und Tages-Spanne (min – max); Tipp auf die Legende öffnet die Details des Sensors.
- Maus über dem Verlauf bzw. Antippen am Handy zeigt Uhrzeit, Temperatur und Feuchte an dieser Stelle (am Handy verschwindet die Anzeige nach 2,5 s).
- Ausfälle (Sensor nicht erreichbar, Lücken über 1 Stunde) erscheinen als Lücke statt als gerade Linie. Ohne Recorder-Daten steht ein Hinweis statt einer leeren Fläche.
- Daten aus dem Recorder: zuerst die 5-Minuten-Statistik (Sensoren mit `state_class`), sonst der Verlauf, auf 5 Minuten verdichtet. Neue Werte schreibt die Seite selbst fort.
- Abschaltbar: Einstellungen → Darstellung → „Verlauf auf Raumseiten“ (neue Option `show_trends`, Standard an).

### Neu – Einstellungen mit Reitern und Sortieren per Ziehen
- **Reiter** Räume (Etagen & Bereiche, Favoriten) · Alarme (Hausmodus, Warnungen, Eskalation und Aktionen) · Meldungen (Push, Klingel) · Darstellung (Darstellung, Energie auf dem Dach, Verknüpfungen). Der zuletzt gewählte Reiter bleibt je Gerät; die Adresse `…/einstellungen/alarme` öffnet einen Reiter direkt.
- Ein Punkt am Reiter zeigt ungespeicherte Änderungen. Der Entwurf gilt über alle Reiter, gespeichert wird weiter gemeinsam.
- **Sortieren per Ziehen** am Griff: Etagen, Räume innerhalb ihrer Etage, Raum-Pins, Favoriten, Verknüpfungen (Reihenfolge in der Navigation) und Aktionen. Funktioniert mit Maus und Finger, die Seite scrollt am Rand mit. Pins und Favoriten zieht man am Chip selbst.
- Etagen lassen sich innerhalb ihrer Gruppe ziehen: Geschosse, Keller, Außen. Der Hausschnitt zeigt Keller und Außen immer unten. Vorher sprang ein Keller, den man über das Erdgeschoss schob, beim Neuaufbau zurück.
- Tastatur: Griff fokussieren, Pfeiltasten verschieben um eine Stelle.

### Geändert
- Die Pfeil-Knöpfe zum Verschieben von Etagen und Räumen entfallen (ersetzt durch Ziehen und Pfeiltasten).
- Auswahllisten für Entitäten werden nur im Reiter gebaut, der sie braucht (weniger DOM auf der Einstellungsseite).

### Tests
- Bedienung: 41 neue Prüfungen (281 Prüfungen). Verlauf: Statistik vs. Verlauf, Fortschreiben ohne Abfrage und ohne Neuaufbau, Speicher beim Zurückblättern, Lücke bei „nicht erreichbar“, ohne Recorder, Zeiger mit Maus und Finger, abschaltbar. Einstellungen: Reiter per Adresse und gemerkt, Ziehen von Etagen, Pins, Favoriten, Verknüpfungen und Aktionen, Pfeiltasten mit Fokus, Räume nur innerhalb ihrer Etage, Entwurf über Reiter hinweg, Markierung ungespeicherter Reiter, alle Reiter bei 390 px ohne Überbreite.
- Backend: Option `show_trends` wird geprüft und gespeichert (14 Backend-Tests).
- Test-Harness: nachgebauter Recorder (`recorder/statistics_during_period`, `history/history_during_period`).

### Performance
- Panel unverändert: Übersicht 13–14 ms Aufbau, 0 Neuaufbauten, hass-Setter Ø 18–21 µs; Raumseite mit Verlauf 7,9 ms Aufbau, Ø 22 µs; Licht 34,5 ms, Ø 33 µs; Alarme 4,6 ms (großes Testhaus).
- Verlauf: genau eine Recorder-Abfrage beim Öffnen einer Raumseite, ≈ 290 Punkte je Linie aus der 5-Minuten-Statistik. Danach keine Abfragen, auch nicht beim Blättern zwischen Räumen (Speicher 10 Min.). Eine Wertänderung samt Neuzeichnen kostet ≈ 0,5 ms (gemessen inklusive Test-Harness); fremde Sensoren lösen nichts aus.
- Einstellungen: Aufbau 7–16 ms je Reiter statt 29,5 ms für die ganze Seite; 270–1290 statt 2550 Elemente (großes Testhaus).

## 1.0.0 – 2026-11-19

**Erste stabile Version.** Keine Änderungen an Einstellungen oder Karten nötig – ein Update von 0.13.0 übernimmt alles.

### Umfang von 1.0
- Panel mit automatischem Aufbau aus Etagen, Bereichen und Geräten; Übersicht Hausschnitt, Cockpit, Etagen-Spalten, Aktiv-Fokus (automatisch nach Bildschirmgröße); Kompakt und Komfort; vier Kopfzeilen; Raum- und Sammelseiten; Einstellungen im Panel.
- Eingebettete Panels und Dashboards mit fester Navigation und Haus-Farben.
- Klingel-Overlay mit Kamera, Live-Bild und Türöffner.
- Alarmmanager mit festen und eigenen Regeln, Leitstelle, Quittieren, Stummschalten, Protokoll, Fehlalarm-Auswertung, Push-Meldungen mit Aktionsknöpfen.
- Hausmodus mit Automatik und Alarmo-Kopplung, Regeln je Modus.
- Eskalation und Aktionen (KNX, Schalter, Sirene, Durchsage, Skript).
- Entitäten `select.hausmodus`, `sensor.haus_alarme_aktiv`; Ereignisse für Automationen; Dashboard-Karten.

### Abschlussprüfung
- Rundgang über 138 Seitenaufrufe (alle Seiten in Kompakt und Komfort, alle Übersicht-Varianten mit allen Kopfzeilen, großes Testhaus) bei 1440, 1000 und 390 px: keine JavaScript-Fehler; am Handy keine Überlappungen und nichts breiter als der Bildschirm.
- Code-Prüfung des Backends (ruff: Fehler, Bugbear, Vereinfachungen, Async) ohne Befund; kleine Aufräumarbeiten (contextlib.suppress, ungenutzte Variablen und Importe, Import-Reihenfolge).
- 14 Backend-Tests, 240 Bedienprüfungen.

### Geändert
- Kennzahlen-Leiste in der Kopfzeile: am Handy läuft der rechte Rand weich aus, damit sichtbar ist, dass man wischen kann.
- README mit Funktionsübersicht.

### Performance
- Übersicht 15–21 ms Aufbau, Raumseite 10 ms, Licht 26 ms, Alarme 7 ms; 0 Neuaufbauten bei Zustandsänderungen; hass-Setter Ø 20–31 µs (großes Testhaus: 24 Räume, ≈ 700 Entitäten, alle 250 ms eine Änderung).
- Backend: Auswertung der Warnregeln 0,04 ms je Durchlauf, Neuaufbau des Modells 0,35 ms (Entwicklungsrechner; auf dem Pi etwa das 10- bis 20-Fache, also unter 10 ms).

## 0.13.0 – 2026-11-19

### Neu – Eskalation und Aktionen
- **Eskalation:** Eine Meldung der gewählten Stufen (Standard: nur Alarme) ist nach X Minuten (Standard 5) noch nicht quittiert und nicht stumm → erneute **kritische Push-Meldung** „Nicht quittiert: …“ an alle Empfänger (auch bei „Nicht stören“) und Aktionen mit Auslöser „Eskalation“. Je Meldung einmal; im Alarmmanager als „eskaliert“ gekennzeichnet, im Protokoll mit Uhrzeit; Ereignis `haus_visualisierung_alarm` mit `type: eskaliert`.
- **Aktionen** (Einstellungen → Eskalation und Aktionen), je Aktion: Auslöser „sofort bei neuer Meldung“ oder „bei Eskalation“, gilt für alle Alarme / Alarme und Warnungen / alle Meldungen / eine bestimmte feste oder eigene Regel, optional nur in bestimmten Hausmodi:
  - **KNX-Telegramm** auf eine Gruppenadresse (Dienst `knx.send`, Wert und Rücksetzwert wählbar) – z. B. Sammelalarm an die KNX-Visualisierung oder einen Binäreingang.
  - **Schalter / Licht** (z. B. KNX-Schaltaktor, Blitzleuchte, Außenbeleuchtung).
  - **Sirene**.
  - **Durchsage** über einen Lautsprecher (z. B. Sonos) mit Sprachausgabe, Lautstärke und Text mit Platzhaltern `{titel}`, `{stufe}`, `{detail}`, `{modus}` (als Ansage über laufende Musik, `announce`).
  - **Skript** mit den Variablen titel, stufe, detail, key, modus – für alles Weitere.
- **Zurücksetzen:** KNX, Schalter und Sirene werden zurückgesetzt (Rücksetzwert bzw. aus), sobald alle auslösenden Meldungen quittiert, stumm oder behoben sind (abschaltbar je Aktion).
- **Test-Knopf** je Aktion: führt sie sofort aus – auch ungespeichert – und setzt schaltende Aktionen nach 3 s zurück.
- Vorlagen: KNX-Sammelalarm, Sirene bei Eskalation, Sonos-Durchsage, Blitzleuchte bei Abwesenheit, Skript.
- Ausgeführte und fehlgeschlagene Aktionen stehen im Protokoll und im Verlauf der Meldung.

### Neu – Fehlalarm-Auswertung
- „Häufigste Meldungen“ im Protokoll zeigt je Meldung durchschnittliche Dauer, wie oft sie nach weniger als 1 Minute wieder weg war und wie oft sie quittiert wurde. „prüfen“ (möglicher Fehlalarm) bei: häufig (ab 5×), mehrfach kurz (ab 3× unter 1 Min.) oder nie quittiert (ab 4×). Verdächtige Meldungen stehen oben.

### Behoben
- (während der Entwicklung) Test-Rücksetzen lief außerhalb der Ereignisschleife – vor der Auslieferung durch die Backend-Tests gefunden.

### Tests
- Backend: KNX 1/0, Durchsage mit Lautstärke und Text, Skript mit Variablen, Bereich je Regel, Aktion nur in Hausmodus, Eskalation einmalig mit kritischer Meldung und Sirene, Zurücksetzen bei Quittieren und Stumm, Fehlalarm-Statistik, Test über Websocket mit Rücksetzen nach 3 s, ungültige Gruppenadressen (14 Backend-Tests).
- Bedienung: 12 neue Prüfungen (240 Prüfungen).

### Performance
- Panel unverändert: Übersicht 15–20 ms Aufbau, 0 Neuaufbauten, hass-Setter typisch 20–33 µs; Alarme-Seite 5,1 ms.
- Backend: Aktionen laufen nur bei neuen/beendeten Meldungen; Eskalation wird im vorhandenen 30-s-Takt über die aktiven Meldungen geprüft (wenige Einträge). Dienstaufrufe laufen als eigene Aufgaben und blockieren die Auswertung nicht.

## 0.12.0 – 2026-11-19

### Neu – Hausmodus
- **Hausmodus Zuhause, Nacht, Abwesend, Urlaub.** Umschalten im Alarmmanager (Karte „Hausmodus“ oben rechts), über die neue Entität `select.hausmodus` (Automationen, KNX-Logik, Sprachassistent) oder automatisch. Anzeige in der Kopfzeile (Tipp öffnet den Alarmmanager); am Handy nur als Symbol.
- **Automatik:** Abwesend, wenn alle Personen weg sind (mit Verzögerung, Standard 10 Min., damit kurze Wege nicht umschalten); zurück auf Zuhause, sobald jemand heimkommt (auch aus Urlaub). Optional Nacht nach Uhrzeit (Standard 23:00–06:30, nur aus Zuhause).
- **Kopplung mit der Alarmanlage (Alarmo)** in beide Richtungen, abschaltbar: je Modus wählbar, was die Anlage tut (unscharf, scharf zuhause/Nacht/abwesend/Urlaub, nicht ändern). Wird die Anlage direkt geschaltet (Alarmo-Panel, Keypad), folgt der Hausmodus. Optionaler Code wird nur im Backend gespeichert und nie an Browser geschickt. Schlägt das Schalten fehl, steht ein Hinweis im Protokoll. Umschalten auf einen Modus, der die Anlage scharf schaltet, fragt vorher nach.
- **Regeln je Modus:** jede feste und eigene Regel lässt sich auf Modi beschränken (Symbole in Einstellungen → Warnungen).
- **Neue feste Regeln:** „Bewegung erkannt, während niemand zu Hause ist“ (Alarm, Standard nur Abwesend und Urlaub) und „Alarmanlage ausgelöst“ (Alarm, z. B. Alarmo im Zustand „triggered“).
- **Neue Entität `sensor.haus_alarme_aktiv`:** Anzahl aktiver (nicht stummer) Meldungen, Attribute alarme, warnungen, hinweise, neu, stumm, meldungen – z. B. für eine KNX-Statusanzeige.
- Moduswechsel stehen im Protokoll (vorher/nachher, wer bzw. „Automatik“/„Alarmanlage“); Ereignis `haus_visualisierung_modus` (mode, previous, by, source).
- Einstellungen → neuer Abschnitt „Hausmodus“.

### Tests
- Backend: Entitäten, Websocket, Bewegung nur bei Abwesend, eigene Regel nur Nacht, feste Regel eingeschränkt, Code nur im Backend; Automatik mit Verzögerung und „kurz weg“, Alarmo scharf/unscharf, Alarmo extern → Modus folgt ohne Rückkopplung, Nacht nach Uhrzeit, Urlaub bleibt, Hausmodus aus; Alarmanlage ausgelöst (12 Backend-Tests).
- Bedienung: 18 neue Prüfungen (228 Prüfungen).

### Performance
- Hausmodus und Regeln je Modus kosten im Panel nichts Messbares: Übersicht 14–17 ms Aufbau, 0 Neuaufbauten; hass-Setter typisch 21–24 µs (einzelne Messläufe bis ~50 µs durch Schwankungen des Messrechners, je Seite unterschiedlich). Alarme-Seite 5,6 ms Aufbau.
- Backend: Personen und Alarmanlage werden über den ohnehin vorhandenen Zustands-Listener beobachtet; Nacht-Zeiten nur mit zwei Zeit-Triggern, wenn eingeschaltet.

## 0.11.0 – 2026-11-19

### Neu – Alarmmanager
- **Neue Seite „Alarme“** (Navigation, Glocke in der Kopfzeile, Kopf der Warnkarte). Layout „Leitstelle“: links die aktiven Meldungen (Alarme zuerst), in der Mitte die gewählte Meldung mit allen Aktionen, rechts „Heute“ (Zähler je Stufe), der Zustand der Alarmanlage (z. B. Alarmo) und der Verlauf des Tages. Tablet zweispaltig, Handy untereinander.
- **Ablauf je Meldung: neu → quittiert → behoben.** Quittieren heißt „gesehen“: Die Meldung bleibt sichtbar, pulsiert nicht mehr, zählt nicht mehr im Navigationszähler und wird von allen Handys entfernt.
- **Stummschalten:** 1 h, bis morgen 7 Uhr oder bis behoben. Stumme Meldungen verschwinden aus Warnkarte, Kopfzeile und Aktiv-Fokus und stehen im Alarmmanager unter „Stumm“; die Warnkarte zeigt „N stumm geschaltet“. Läuft die Zeit ab und besteht die Meldung noch, ist sie wieder offen und wird erneut gemeldet.
- **Alle quittieren** mit einem Knopf.
- **Handy:** nach rechts wischen = quittieren, nach links = 1 h stumm; Antippen öffnet die Details.
- **Protokoll** (Reiter): alle Ereignisse der letzten 1, 7 oder 30 Tage nach Tagen gruppiert (aufgetreten, quittiert von …, stumm bis …, behoben nach …), Filter nach Stufe, dazu „Häufigste Meldungen“ mit Hinweis „prüfen“ ab 5 Meldungen (möglicher Fehlalarm).
- **Push-Meldungen mit Aktionsknöpfen:** „Quittieren“ und „1 h stumm“, bei Schlössern zusätzlich „Verriegeln“. Wer quittiert, steht im Protokoll.
- Zustände und Protokoll werden gespeichert (`.storage/haus_visualisierung_alarme`, 30 Tage) und überstehen einen Neustart.
- Für Automationen: Ereignis `haus_visualisierung_alarm` bei jeder Änderung (`type`: neu, quittiert, stumm, stumm_aus, stumm_ende, behoben; dazu `key`, `level`, `title`, `status`, `user`).
- Websocket: `haus_visualisierung/alarms_subscribe`, `/alarm_action` (ack, ack_all, mute, unmute), `/alarm_log`.

### Geändert
- Kopf der Warnkarte und Einträge darin öffnen den Alarmmanager (mit der Meldung ausgewählt) statt direkt den Raum; „Raum öffnen“ bzw. „Details“ gibt es dort.
- Kopfzeilen-Glocke führt zu „Alarme“ statt „Sicherheit“.

### Tests
- Backend: Quittieren mit Benutzer, Entfernen vom Handy, Stummschaltung mit Ablauf und erneuter Meldung, stumm bis behoben, Aufheben, alle quittieren, Protokoll und Statistik, Push-Knöpfe Quittieren/Stumm/Verriegeln, Speichern, nächster Morgen (9 Backend-Tests).
- Bedienung: 28 neue Prüfungen inkl. Wischen am Handy (210 Prüfungen).

### Performance
- Seite „Alarme“: Aufbau 7,3 ms, 0 Neuaufbauten, 57 DOM-Änderungen/min (nur Zeilen, deren Inhalt sich ändert; Seite wird über eine Signatur nur bei echten Änderungen neu geschrieben), hass-Setter Ø 41 µs.
- Der Zähler an „Alarme“ beobachtet auf jeder Seite die Warnquellen (wie die Kopfzeilen-Glocke): Raumseite jetzt 336 statt 14 beobachtete Entitäten, hass-Setter Ø 21 µs (vorher 1 µs), Licht Ø 34 µs – unter der Grenze von 50 µs. Übersicht unverändert 20–21 µs, 0 Neuaufbauten.
- Backend: Zustände nur bei Änderungen gespeichert (verzögert, 2 s), Protokoll auf 1000 Einträge / 30 Tage begrenzt; Live-Abo schickt nur die letzten 60 Einträge.

## 0.10.3 – 2026-11-19

### Behoben
- **Sicherheit (und alle Kompakt-Seiten) auf dem Handy:** Bei langen Namen, z. B. von UniFi Protect, wurden die Felder breiter als der Bildschirm. Zustand und Knöpfe („Entriegelt“, „Verriegeln“, „Keine Bewegung“) waren rechts abgeschnitten. Ursache: Die Rasterspalte richtete sich nach dem längsten ungekürzten Namen. Jetzt passt jede Karte in die Breite, und Namen werden gekürzt.
- Lange Zustände („Keine Bewegung · vor 7 Min.“) stehen auf dem Handy zweizeilig und nehmen höchstens knapp die Hälfte der Zeile ein.
- Schlösser zeigen auf dem Handy den Zustand nicht doppelt: Symbol und Knopf zeigen ihn bereits, der Name hat mehr Platz.
- Erdlinie im Hausschnitt ragt auf dem Handy nicht mehr über den Rand.

### Tests
- Neue Prüfungen bei 390 px mit langen Namen für Sicherheit, Licht, Beschattung, Klima, Batterien und Raumseiten (Kompakt und Komfort): nichts breiter als der Bildschirm, nichts überlappt; Schloss-Zeile und lange Zustände (182 Prüfungen).

### Performance
- Nur CSS; Übersicht 20–33 µs hass-Setter, Raumseite 1 µs, Licht 13 µs, 0 Neuaufbauten – unverändert.

## 0.10.2 – 2026-11-19

### Behoben
- **Aktiv-Fokus auf dem Handy (iPhone):** Symbole lagen teilweise übereinander oder waren verschoben.
  - Energieleiste: Ein dehnbarer Abstandshalter schob beim Umbrechen Szenen und Schnellzugriff nach rechts. Auf dem Handy jetzt ein festes Raster mit zwei Spalten: Energiewerte 2 × 2, darunter Szenen und Schnellzugriff gleich breit; zu lange Namen werden gekürzt.
  - Untere Navigation passt immer in die Breite: Bei mehr als sechs Einträgen nur Symbole, der aktive Eintrag mit Beschriftung. Vorher liefen Einträge rechts aus dem Bild („Batt…“).
  - Personen stehen auf dem Handy nebeneinander statt überlappend.
  - Symbole haben eine feste Größe und schrumpfen nicht mehr; Raumnamen werden gekürzt, statt Hinweis-Symbole wegzuschieben; Safari vergrößert die Schrift nicht mehr automatisch.

### Tests
- Neue Handy-Prüfungen für den Aktiv-Fokus bei 390, 375 und 320 px (normales und großes Testhaus): keine überlappenden Symbole und Texte, Navigation vollständig sichtbar, Energieleiste ohne Verschiebung, Personen ohne Überlappung (166 Prüfungen).

### Performance
- Nur CSS; Aktiv-Fokus Aufbau 36,9 ms (großes Testhaus), hass-Setter Ø 26,9 µs, 0 Neuaufbauten – unverändert.

## 0.10.1 – 2026-11-18

### Geändert
- **Verknüpfte Seiten in den Farben der Haus Visualisierung statt nachgebaut.** Die Nachbildung von Dashboards aus 0.10.0 entfällt. Verknüpfte Seiten bleiben in Layout und Inhalt wie im Original und übernehmen nur das Design der Haus Visualisierung:
  - Hintergrund (Farbverlauf der Haus Visualisierung), Karten im Glas-Look (dunkles, halbdurchsichtiges Glas, 20 px Rundung, feine Linie, Weichzeichner je nach Einstellung „Glas-Effekt“), Text-, Linien-, Status- und Energiefarben, durchsichtige Kopfzeile.
  - Umgesetzt über die Designvariablen von Home Assistant (`--ha-card-background`, `--primary-text-color` …). Wirkt bei direkt eingebetteten Dashboards, bei Dashboards im Rahmen (dort mit Vorrang vor dem eigenen Design von Home Assistant) und bei eigenen Panels, soweit sie diese Variablen nutzen; der Hintergrund eigener Panels wird durchsichtig.
- Einstellungen → Verknüpfungen → Darstellung: **Haus-Farben** (Standard), **Original-Farben**, **Eigene Seite**. Werte aus 0.10.0 werden übernommen („Haus-Design“ → Haus-Farben, „Original eingebettet“ → Original-Farben).

### Performance
- Die Farben sind reine CSS-Variablen; kein zusätzlicher Abruf, kein Neuaufbau. Der Websocket-Abruf der Dashboard-Konfiguration aus 0.10.0 entfällt.
- Messung unverändert: Übersicht 26–32 µs hass-Setter, Raumseite 1 µs, Licht 7 µs, 0 Neuaufbauten.

## 0.10.0 – 2026-11-18

### Neu
- **Verknüpfte Dashboards im Haus-Design.** Verknüpfungen auf Lovelace-Dashboards (z. B. „Kamera“ → `/dashboard-import`) werden nicht mehr im Original-Look gezeigt, sondern aus der Dashboard-Konfiguration mit den Bausteinen der Haus Visualisierung neu aufgebaut:
  - Ansichten des Dashboards → Reiter (Adresse `/haus-visualisierung/dash/<dashboard>/<ansicht>`).
  - Karten mit Titel, Überschriften (Abschnitts-Ansichten), Stapel mit Titel und Abschnitte der Entitäten-Karte → eigene Gruppen; Karten ohne Titel werden zusammengefasst.
  - Geräte → Zeilen (Kompakt) bzw. Kacheln (Komfort), bedienbar wie überall; eigene Namen aus dem Dashboard bleiben.
  - Kameras (Picture-Glance, Picture-Entity, Advanced Camera Card u. ä.) → Kamerabild; Bereichskarten → Raumkachel; Badges → Wertechips; Markdown → Text (Vorlagen mit `{{ }}` werden ausgelassen).
  - Custom-Karten werden übernommen, wenn sie `entity`, `entities` oder Kameras angeben (z. B. Mushroom).
  - Was sich nicht nachbauen lässt (Karte, Verlauf, Bild, Energie …), nennt ein Hinweis unten; Knopf „Original“ zeigt das Dashboard eingebettet im Original.
  - Automatisch erzeugte Dashboards (Strategie, Standard-Übersicht ohne eigene Konfiguration) → Hinweis mit Knopf „Im Original anzeigen“.
- Einstellungen → Verknüpfungen: Statt „einbetten“ gibt es die Auswahl **Darstellung**: Haus-Design (Standard), Original eingebettet, Eigene Seite. Bisherige Einstellungen werden übernommen („einbetten“ aus → Eigene Seite). Eigene Panels wie Solar und Protect bleiben bei „Haus-Design“ eingebettet, sie haben ihr Design bereits.

### Performance
- Dashboard-Seite (Testdashboard, 10 Entitäten): Aufbau 4,3–4,8 ms, 0 Neuaufbauten bei Zustandsänderungen, hass-Setter Ø 5 µs; nur angezeigte Entitäten werden beobachtet.
- Die Dashboard-Konfiguration wird beim Öffnen einmal per Websocket geholt und zwischengespeichert; beim erneuten Öffnen wird sie im Hintergrund geprüft und nur bei Änderungen neu aufgebaut.
- Übrige Seiten unverändert (Übersicht 27–28 µs Setter, 0 Neuaufbauten).

## 0.9.1 – 2026-11-18

### Behoben
- **Navigation fehlte bei Verknüpfungen auf Dashboards** (z. B. „Kamera“ → `/dashboard-import`). Bisher ließen sich nur eigene Panels einbetten; Dashboards öffneten sich als eigene Seite. Jetzt werden auch Dashboards und andere Seiten von Home Assistant eingebettet:
  - Hat Home Assistant das Dashboard-Element schon geladen, wird es direkt eingebettet (wie ein eigenes Panel).
  - Sonst wird die Seite in einem Rahmen geladen und die Seitenleiste von Home Assistant darin ausgeblendet; die Haus-Navigation bleibt.
- **„Tür öffnen“ im Klingel-Overlay** funktionierte nur mit Schlössern (`lock.unlock`). Jetzt:
  - Schloss mit Öffnen-Funktion → `lock.open` (Falle ziehen), sonst `lock.unlock`.
  - Schalter, z. B. KNX-Türöffner → einschalten und nach einem einstellbaren Impuls (Standard 2 s, 0 = nur einschalten) wieder aus.
  - Taste → drücken; Skript/Szene → ausführen.
  - Rückmeldung „Türöffner ausgelöst“ bzw. Fehlermeldung.
- „Overlay testen“ nutzt jetzt auch noch nicht gespeicherte Angaben der Klingel-Einstellungen.
- Einstellungen → Verknüpfungen: Der Text „einbetten“ lag unter dem Löschen-Knopf.

### Performance
- Unverändert gegenüber 0.9.0 (0 Neuaufbauten, hass-Setter 24–34 µs). Ein im Rahmen eingebettetes Dashboard lädt Home Assistant ein zweites Mal im Browser (eigene Verbindung zum Pi), solange es offen ist; beim Verlassen wird der Rahmen entfernt. Direkt eingebettete Dashboards teilen sich die Verbindung.

## 0.9.0 – 2026-11-18

### Neu
- **Warnungen im Aktiv-Fokus:**
  - Die Warnkarte steht ganz oben (vor der Energieleiste) und bleibt auch mit „Alles in Ordnung“ sichtbar (dann einzeilig).
  - Räume mit einer Warnung oder einem Alarm gelten als aktiv und erscheinen unter „Jetzt aktiv“ – z. B. der Eingang bei entriegelter Haustür. Die Warnung steht im Klartext in der Aktivitätszeile; die Kachel ist orange (Warnung) bzw. rot (Alarm) umrandet.
  - Reihenfolge unter „Jetzt aktiv“: Alarm, dann Warnung, dann die übrigen aktiven Räume.
- Warnkarte zählt Stufen getrennt, z. B. „1 Alarm · 2 Warnungen“.

### Performance
Messaufbau wie 0.1.0, Kompakt-Modus (`tests/perf/measure.py`).

| Seite | Aufbau | beobachtete Entitäten | Aktualisierer/min | DOM-Änderungen/min | Neuaufbauten/min | hass-Setter Ø |
| --- | --- | --- | --- | --- | --- | --- |
| Übersicht Hausschnitt | 17,4 ms | 340 | 720 | 600 | 0 | 33,2 µs |
| Übersicht Cockpit | 13,7 ms | 336 | 720 | 603 | 0 | 26,7 µs |
| Übersicht Aktiv-Fokus | 14,2 ms | 340 | 720 | 600 | 0 | 26,5 µs |
| Raumseite | 11,3 ms | 14 | 0 | 0 | 0 | 1,0 µs |
| Licht | 23,1 ms | 144 | 360 | 840 | 0 | 11,3 µs |

- Warnkarte, Glocke und Fokus-Kacheln teilen sich eine Auswertung je Zustandsänderung (Zwischenspeicher), statt sie mehrfach zu rechnen.

## 0.8.0 – 2026-11-18

### Neu
- **Klingel-Overlay:** Klingelt es, legt sich das Kamerabild über die gerade offene Seite der Haus Visualisierung – auch über eingebettete Panels wie Solar.
  - Klingel automatisch erkannt (Ereignis-Entität mit Klasse „doorbell“, z. B. `event.g6_entry_doorbell` von UniFi Protect); Binär-Sensoren gehen ebenfalls.
  - Kamera automatisch vom selben Gerät, die Paketkamera wird übergangen.
  - Standbild jede Sekunde; „Live“ zeigt den Stream von Home Assistant im Overlay (sonst Detaildialog).
  - „Kameras öffnen“ öffnet die Protect Visualisierung eingebettet; optional „Tür öffnen“ mit zweitem Tipp zur Bestätigung.
  - Schließt nach einstellbarer Zeit (Standard 60 s); nach „Live“ oder „Tür öffnen“ bleibt es offen. Erneutes Klingeln setzt die Zeit zurück. Esc oder ein Tipp daneben schließt.
  - Einstellungen → Klingel: an/aus, Klingel, Kamera, Schloss, Zeit, „Overlay testen“.

### Performance
Messaufbau wie 0.1.0, Kompakt-Modus (`tests/perf/measure.py`).

| Seite | Aufbau | beobachtete Entitäten | Aktualisierer/min | DOM-Änderungen/min | Neuaufbauten/min | hass-Setter Ø |
| --- | --- | --- | --- | --- | --- | --- |
| Übersicht Hausschnitt | 13,2 ms | 340 | 720 | 600 | 0 | 29,6 µs |
| Übersicht Cockpit | 26,1 ms | 336 | 720 | 600 | 0 | 32,4 µs |
| Übersicht Aktiv-Fokus | 13,0 ms | 340 | 720 | 600 | 0 | 37,0 µs |
| Raumseite | 6,9 ms | 14 | 0 | 0 | 0 | 1,1 µs |
| Licht | 40,9 ms | 144 | 360 | 840 | 0 | 7,7 µs |

- Die Klingel-Erkennung kostet je Zustandsänderung einen Vergleich; die Klingel-Entität wird nur bei Registeränderungen neu gesucht.
- Standbilder und Live-Stream laufen nur, solange das Overlay offen ist (Standbild pausiert bei verstecktem Tab). Die Aufbauzeiten schwanken zwischen Messläufen (Cockpit 13–26 ms, Licht 23–41 ms); 0 Neuaufbauten und alle Setter-Werte unter 50 µs.

## 0.7.0 – 2026-11-18

### Neu
- **Push-Benachrichtigungen für Warnungen, Alarme und Hinweise.** Home Assistant wertet die Warnregeln jetzt auch im Hintergrund aus (`alerts.py`, gleiche Regeln wie im Panel) und schickt neue Meldungen über die Companion-App – auch wenn kein Panel offen ist.
  - Empfänger: alle Handys mit der Companion-App (`notify.mobile_app_*`) oder eine Auswahl.
  - Stufen einzeln an/aus; Alarme als kritische Meldung (iOS `interruption-level: critical` mit Ton, Android Kanal `alarm_stream`), Warnungen „time-sensitive“, Hinweise leise.
  - Behobene Warnungen: Meldung vom Handy entfernen (Standard), Entwarnung senden oder nichts tun.
  - Sperrzeit gegen Dauermeldungen (Standard 10 min, Alarme immer), Meldungen werden 1 s gesammelt.
  - Nach einem Neustart werden bestehende Warnungen still übernommen; Alarme kommen trotzdem.
  - Tipp auf die Meldung öffnet die passende Seite der Haus Visualisierung.
  - Optional zusätzlich als Benachrichtigung in Home Assistant (Glocke in der Seitenleiste).
  - Testmeldung aus den Einstellungen; Anzeige der im Hintergrund aktiven Warnungen.
- **Abfrage im Schnellzugriff:** „Alle Lichter aus“, „Rollos auf/zu“ und Szenen im Schnellzugriff (Cockpit, Energieleiste) fragen vorher nach („Alle Lichter ausschalten? 6 Lichter sind gerade an.“). Esc bricht ab, Enter bestätigt. Sind alle Lichter schon aus, kommt nur ein Hinweis. Abschaltbar unter Einstellungen → Darstellung → „Schnellzugriff bestätigen“.

### Performance
Messaufbau wie 0.1.0, Kompakt-Modus (`tests/perf/measure.py`, `tests/backend/test_push_perf.py`).

| Seite | Aufbau | beobachtete Entitäten | Aktualisierer/min | DOM-Änderungen/min | Neuaufbauten/min | hass-Setter Ø |
| --- | --- | --- | --- | --- | --- | --- |
| Übersicht Hausschnitt | 12,7 ms | 340 | 720 | 600 | 0 | 27,2 µs |
| Übersicht Cockpit | 13,1 ms | 336 | 720 | 603 | 0 | 30,9 µs |
| Übersicht Aktiv-Fokus | 13,3 ms | 340 | 720 | 600 | 0 | 27,4 µs |
| Raumseite | 7,5 ms | 14 | 0 | 0 | 0 | 1,0 µs |
| Licht | 22,9 ms | 144 | 360 | 840 | 0 | 7,0 µs |

**Hintergrund-Auswertung auf dem Pi (Python):** eine Auswertung aller Regeln 0,05 ms, Neuaufbau des Modells 0,31 ms (auf dem Entwicklungsrechner; auf dem Raspberry Pi etwa das 5–10-Fache, also deutlich unter 5 ms).
- Zustandsänderungen werden nur für die 312 beteiligten Entitäten beachtet (Mengen-Abfrage), alle anderen kosten nichts.
- Mehrere Änderungen innerhalb einer Sekunde lösen eine einzige Auswertung aus; zusätzlich alle 30 s für Regeln mit Mindestdauer.
- Das Modell wird nur bei Änderungen an Bereichen, Geräten, Entitäten oder den Einstellungen neu aufgebaut.

## 0.6.0 – 2026-11-18

### Neu
- **Warnungen individuell konfigurierbar** (Einstellungen → Warnungen):
  - **Feste Regeln** einzeln an/aus: Fenster/Tür offen, Fenster offen beim Heizen, Melder ausgelöst (Alarm), Schloss entriegelt, Garagentor/Tor offen, Batterien kritisch, Geräte nicht erreichbar (Hinweis). Fenster und Türen optional erst nach einer Mindestdauer.
  - **Eigene Regeln** für beliebige Entitäten: Bedingung (an/offen, aus/zu, größer als, kleiner als, ist gleich, ist nicht, nicht erreichbar), Wert, „ab … Minuten“, Stufe (Hinweis, Warnung, Alarm), einzeln abschaltbar.
  - **Vorlagen:** Akku fast leer (mit dem Akku-Sensor vom Dach), Speicher kalt, Kamin sehr heiß, Hoher Netzbezug (mit dem Netz-Sensor), Gerät läuft lange, Gerät offline.
- **Warnkarte** statt „Alles zu“: zeigt „Alles in Ordnung“ oder die aktiven Warnungen, sortiert nach Stufe (Alarm rot und pulsierend, Warnung orange, Hinweis blau); Tipp öffnet den Raum, die Batterieseite oder den Detaildialog. Im Cockpit, auf der Seite Sicherheit und – nur wenn etwas aktiv ist – über den anderen Übersichten.
- **Glocke in der Kopfzeile** mit der Anzahl aktiver Warnungen und Alarme (ersetzt den bisherigen Melder-Chip).
- „Fenster offen beim Heizen“ fasst Fenster und Heizung eines Raums zusammen; das Fenster erscheint dann nicht zusätzlich einzeln.

### Performance
Messaufbau wie 0.1.0, Kompakt-Modus (`tests/perf/measure.py`).

| Seite | Aufbau | beobachtete Entitäten | Aktualisierer/min | DOM-Änderungen/min | Neuaufbauten/min | hass-Setter Ø |
| --- | --- | --- | --- | --- | --- | --- |
| Übersicht Hausschnitt | 17,5 ms | 340 | 720 | 600 | 0 | 27,5 µs |
| Übersicht Cockpit | 12,6 ms | 336 | 720 | 603 | 0 | 28,0 µs |
| Übersicht Aktiv-Fokus | 20,4 ms | 340 | 720 | 600 | 0 | 26,3 µs |
| Raumseite | 6,9 ms | 14 | 0 | 0 | 0 | 1,4 µs |
| Licht | 24,8 ms | 144 | 360 | 840 | 0 | 8,3 µs |

- Warnkarte und Glocke werten die Regeln nur aus, wenn sich eine beteiligte Entität ändert, plus alle 30 s für Regeln mit Mindestdauer (nur bei sichtbarem Tab). Mehr Aktualisierer (+240/min), weiterhin 0 Neuaufbauten und unter 50 µs pro Zustandsänderung.
- Die Liste der Warnkarte wird nur neu geschrieben, wenn sich ihr Inhalt ändert.

## 0.5.0 – 2026-11-18

### Neu
- **Neue Kopfzeile „Kompakt“ (Standard):** Status als Symbol + Zahl (z. B. Licht 6, Heizen 1, Batterien 2), voller Text als Tooltip, Tipp öffnet die passende Seite; Warnungen rot hinterlegt. Am Desktop immer eine Zeile (46 px), auf dem Handy zwei kurze Zeilen.
- **Kopfzeile wählbar** (Einstellungen → Darstellung → Kopfzeile, nur Kompakt-Modus): Kompakt, Chips mit Text (bisher), Satz + Hinweise (Zustand als Satz, nur Warnungen als Chips), Kennzahlen-Leiste (Glasleiste mit Wert und Beschriftung je Kennzahl).

### Behoben
- Kopfzeile: Wetter und Personen bleiben am Desktop immer in der ersten Zeile rechts; die Chips brechen nur noch innerhalb ihres Bereichs um. Personen-Bilder überlappen platzsparend.
- Batterien von Geräten wurden nicht gezählt, wenn Home Assistant sie als Diagnose-Entität führt (der Normalfall). Chip „Batterien schwach“ und die Batterieseite zeigen jetzt alle Batterien.

### Performance
Messaufbau wie 0.1.0, Kompakt-Modus, Kopfzeile Kompakt (`tests/perf/measure.py`).

| Seite | Aufbau | beobachtete Entitäten | Aktualisierer/min | DOM-Änderungen/min | Neuaufbauten/min | hass-Setter Ø |
| --- | --- | --- | --- | --- | --- | --- |
| Übersicht Hausschnitt | 14,9 ms | 340 | 480 | 480 | 0 | 26,9 µs |
| Übersicht Cockpit | 14,7 ms | 336 | 480 | 480 | 0 | 29,9 µs |
| Übersicht Aktiv-Fokus | 14,9 ms | 340 | 480 | 480 | 0 | 38,5 µs |
| Raumseite | 8,3 ms | 14 | 0 | 0 | 0 | 1,0 µs |
| Licht | 34,3 ms | 144 | 360 | 840 | 0 | 10,9 µs |

- Mehr beobachtete Entitäten (+24), weil jetzt auch Diagnose-Batterien zählen; der hass-Setter bleibt unter der Grenze von 50 µs, weiterhin 0 Neuaufbauten.
- Die Kompakt-Kopfzeile ändert Klasse und Tooltip nur, wenn sich der Wert wirklich ändert.

## 0.4.1 – 2026-11-18

### Behoben
- **Navigation fehlte in der eingebetteten Protect-Ansicht.** Zwei Ursachen werden jetzt abgefangen, für alle eingebetteten Panels:
  - Springt ein eingebettetes Panel auf seine eigene Adresse (z. B. `/protect-visualisierung/live` beim Start oder beim Umschalten zwischen Live/Ereignisse/Einstellungen), wird die Adresse auf die eingebettete umgeschrieben (`/haus-visualisierung/extern/protect-visualisierung/live`). Home Assistant bleibt in der Haus Visualisierung, die Unterseite kommt im Panel an.
  - Feste Vollbild-Ebenen eines eingebetteten Panels (`position: fixed`) werden auf den Inhaltsbereich begrenzt und können die Navigation nicht mehr überdecken.

### Performance
- Unverändert gegenüber 0.4.0. Die Adress-Prüfung läuft nur bei einem Seitenwechsel und nur, solange ein Panel eingebettet ist.

## 0.4.0 – 2026-11-18

### Neu
- **Panels einbetten:** Verknüpfungen zu eigenen Panels (z. B. Solar Visualisierung, Protect Visualisierung, Solarthermie) öffnen sich innerhalb der Haus Visualisierung, die Navigation links bzw. unten bleibt. Das Panel wird so geladen, wie Home Assistant es selbst tut (gleiches Element, `hass`, `narrow`, `route`, `panel`), also ohne iFrame und ohne zweite HA-Seitenleiste.
  - Öffnen über die Navigation, die Energie-Karte bzw. Energieleiste (erste Verknüpfung) und den Kamera-Knopf auf der Sicherheitsseite.
  - Adresse z. B. `/haus-visualisierung/extern/solar-visualisierung`; Unterseiten werden über `route` weitergereicht.
  - Beim Verlassen wird das eingebettete Panel getrennt (es pausiert, z. B. stoppt Protect den Live-Stream) und beim Zurückkehren dieselbe Instanz wieder eingesetzt – ohne neues Laden.
  - Je Verknüpfung abschaltbar („einbetten“ in den Einstellungen). Dashboards und Panels, die sich nicht einbetten lassen, öffnen sich wie bisher; bei direktem Aufruf erscheint ein Hinweis mit Knopf.

### Performance
Messaufbau wie 0.1.0, Kompakt-Modus (`tests/perf/measure.py`).

| Seite | Aufbau | beobachtete Entitäten | Aktualisierer/min | DOM-Änderungen/min | Neuaufbauten/min | hass-Setter Ø |
| --- | --- | --- | --- | --- | --- | --- |
| Übersicht Hausschnitt | 17,5 ms | 316 | 480 | 360 | 0 | 19,8 µs |
| Übersicht Cockpit | 12,0 ms | 312 | 480 | 363 | 0 | 17,6 µs |
| Übersicht Aktiv-Fokus | 11,5 ms | 316 | 480 | 360 | 0 | 28,1 µs |
| Raumseite | 8,0 ms | 13 | 0 | 0 | 0 | 0,8 µs |
| Licht | 24,8 ms | 144 | 360 | 840 | 0 | 8,1 µs |

- Eingebettete Panels werden erst beim ersten Öffnen geladen und danach im Speicher gehalten; im Hintergrund sind sie getrennt und arbeiten nicht.
- Die Haus Visualisierung gibt `hass` nur an das gerade sichtbare eingebettete Panel weiter.

## 0.3.2 – 2026-11-18

### Geändert
- **Seitenfüllend:** Das Panel füllt immer den ganzen sichtbaren Bereich – in der Höhe auch bei wenig Inhalt und in der Breite ohne Begrenzung (bisher max. 1440 px). Auf breiten Bildschirmen verteilen sich Raumseiten, Licht und Beschattung auf entsprechend mehr Spalten.
- **Navigation links fest:** Gescrollt wird nur noch der Inhalt; die Navigationsleiste links bleibt stehen. Das gilt auch, wenn Home Assistant dem Panel keine feste Höhe gibt.

### Performance
- Unverändert gegenüber 0.3.1 (0 Neuaufbauten bei Zustandsänderungen). Oberkante und Höhe werden nur bei Größenänderungen des Fensters neu gesetzt.

## 0.3.1 – 2026-11-18

### Behoben
- Schmale Ansicht (Handy): Die Navigationsleiste bleibt beim Scrollen dauerhaft unten sichtbar, auch wenn Home Assistant die ganze Seite statt des Panels scrollt. Sie richtet sich nach Lage und Breite des Panels und hat einen leicht durchscheinenden Hintergrund. Inhalte, Speicherleiste und Meldungen rücken so weit nach oben, dass die Leiste nichts verdeckt.

### Performance
- Unverändert gegenüber 0.3.0 (Messung `tests/perf/measure.py`: 0 Neuaufbauten, hass-Setter Übersicht ≈ 20 µs). Lage und Breite der Leiste werden nur bei Größenänderungen neu gesetzt, nicht beim Scrollen.

## 0.3.0 – 2026-11-18

### Neu
- **Automatische Übersicht** (neuer Standard): Cockpit auf Desktop und Tablet, Aktiv-Fokus auf dem Handy (Grenze 760 px Breite). Wechselt beim Drehen oder Verkleinern des Fensters sofort.
- **Übersicht in vier Varianten** zum festen Einstellen (Einstellungen → Darstellung → Übersicht, nur im Kompakt-Modus):
  - **Hausschnitt** (bisher): Dach, Etagen, Erdlinie, Außenband.
  - **Cockpit**: Etagen als Karten links, rechts eine Seitenleiste mit Sicherheitsstatus, Energie, Schnellzugriff (Alle Lichter aus, Rollos auf/zu, Szenen) und Favoriten.
  - **Etagen-Spalten**: jede Etage eine Spalte mit Raum-Zeilen (Temperaturpunkt farbig, Hinweise, Licht-Knopf); Energieleiste mit Szenen und Schnellzugriff darüber.
  - **Aktiv-Fokus**: oben nur Räume, in denen gerade etwas los ist (Licht, offenes Fenster, Heizen, Bewegung, Musik) mit Klartext, z. B. „Decke, Stehlampe an · ♪ Nachtflug“; alle übrigen Räume als Chips nach Etagen.

### Performance
Messaufbau wie 0.1.0, Kompakt-Modus (`tests/perf/measure.py`).

| Seite | Aufbau | beobachtete Entitäten | Aktualisierer/min | DOM-Änderungen/min | Neuaufbauten/min | hass-Setter Ø |
| --- | --- | --- | --- | --- | --- | --- |
| Übersicht Hausschnitt | 12,1 ms | 316 | 480 | 360 | 0 | 21,2 µs |
| Übersicht Cockpit | 11,8 ms | 312 | 480 | 363 | 0 | 21,1 µs |
| Übersicht Aktiv-Fokus | 13,3 ms | 316 | 480 | 360 | 0 | 19,2 µs |
| Raumseite | 5,6 ms | 13 | 0 | 0 | 0 | 0,8 µs |
| Licht | 30,5 ms | 144 | 360 | 840 | 0 | 6,1 µs |

- Aktiv-Fokus baut die Seite nur dann neu auf, wenn ein Raum von „ruhig“ zu „aktiv“ wechselt oder umgekehrt (ein Neuaufbau ≈ 13 ms); alle anderen Änderungen aktualisieren nur die betroffenen Kacheln. Im Messaufbau sind alle Räume dauerhaft aktiv, daher 0.
- Der automatische Wechsel Cockpit ↔ Aktiv-Fokus löst nur beim Überschreiten der 760-px-Grenze einen Neuaufbau aus.

## 0.2.0 – 2026-11-18

### Neu
- **Kompakt-Modus** (Standard, umschaltbar unter Einstellungen → Darstellung; „Komfort“ entspricht 0.1.0):
  - Übersicht: einzeilige Kopfzeile mit Chips, flache Energieleiste statt hohem Dach, kleine Raum-Chips für Räume ohne Klimawerte, Außenbereiche als Chip-Leiste, schmale Etagenspalte, nur Abweichungen werden angezeigt.
  - Handy: Etagen als Reiter.
  - Raumseite: einzeiliger Kopf mit Szenen als Chips, Werte-Leiste für Sensoren, Kontakte und Melder, Geräte als Zeilen; Lichter per Wischen dimmen; „Weitere“ und Batterien eingeklappt.
  - Licht und Beschattung als Listen pro Etage in Spalten, Filter „Nur eingeschaltete“.
  - Klima als Tabelle (Raum · Ist · Feuchte · Thermostat).
  - Sicherheit mit Zusammenfassung oben, Fenster & Türen eingeklappt; Batterien als Liste, „In Ordnung“ eingeklappt.
  - Navigation am Desktop nur mit Symbolen.

### Performance
Messaufbau wie 0.1.0, gemessen im Kompakt-Modus (`tests/perf/measure.py`).

| Seite | Aufbau | beobachtete Entitäten | Aktualisierer/min | DOM-Änderungen/min | Neuaufbauten/min | hass-Setter Ø |
| --- | --- | --- | --- | --- | --- | --- |
| Übersicht | 11,5 ms | 316 | 480 | 363 | 0 | 23,3 µs |
| Raumseite | 5,1 ms | 13 | 0 | 0 | 0 | 1,3 µs |
| Licht | 26,1 ms | 144 | 360 | 840 | 0 | 6,8 µs |

- Zeilen nutzen dieselben Bindungen wie Kacheln; kein zusätzlicher Aufwand pro Zustandsänderung.
- Wischen zum Dimmen schickt erst beim Loslassen einen Befehl (kein Dienstaufruf pro Bewegung).
- Filter „Nur eingeschaltete“ und eingeklappte Bereiche arbeiten rein per CSS, ohne Neuaufbau.
- Auf dem Handy wird nur die gewählte Etage aufgebaut.

## 0.1.0 – 2026-11-18

Erste Version.

### Neu
- Eigenes Panel „Haus“ in der Seitenleiste, das sich wie eine Dashboard-Strategy selbst aus **Etagen → Bereichen → Geräten** aufbaut. Neue Geräte erscheinen ohne Bearbeitung.
- **Übersicht als Hausschnitt**: Dach mit PV-Feld und Energiewerten (PV, Akku, Haus, Netz), Etagen von oben nach unten, Erdlinie, Keller darunter, Außenbereiche als grünes Band.
- **Raumkacheln** mit Temperatur, Luftfeuchte, warmem Leuchten bei eingeschaltetem Licht, Hinweisen für offene Fenster, Heizen und Präsenz, Licht-Knopf und Rollo-Status.
- **Status-Chips**: Lichter an, offene Fenster und Türen, offene Rollos, Ø Innentemperatur, heizende Räume, Melder, schwache Batterien, nicht erreichbare Geräte.
- **Raumseiten** mit automatisch gebildeten Blöcken (Licht, Beschattung, Klima, Medien, Schalter, Schlösser, Kameras, Fenster & Türen, Präsenz, Sicherheit, Sensoren, Szenen, Weitere), Raum-Pins, Blättern zum nächsten Raum.
- **Sammelseiten** Licht, Beschattung, Klima, Sicherheit, Batterien – nach Etagen und Räumen gruppiert, mit „Alle aus“, „Etage aus“, „Auf/Zu“.
- **Kacheln**: Tippen schaltet, langes Drücken (oder Rechtsklick) öffnet den Detaildialog. Helligkeits-Schieber, Rollo-Tasten, Soll-Temperatur ±, Medien, Schloss mit Bestätigung.
- **Einstellungen im Panel** (nur Administratoren): Reihenfolge von Etagen und Bereichen, Bereiche ausblenden, Etage als Außenbereich, Raum-Pins, Favoriten, Energie-Entitäten fürs Dach, Verknüpfungen zu anderen Panels, Glas-Effekt, Startseite, Kamera-Intervall, Batterie-Schwellen, Ausblende-Labels. Gespeichert in `.storage/haus_visualisierung`, ohne Neustart, auf allen Geräten.
- Filter wie bei der Simon42-Strategy: Label `no-dboard`, versteckte Entitäten und Konfigurations-/Diagnose-Entitäten werden ausgeblendet.
- **Karten** `custom:haus-raum-card` und `custom:haus-hausschnitt-card` für eigene Dashboards (passen sich dem Design an).
- Design aus den Panel-Optionen (z. B. „Frosted Glass Dark Lite“ samt Hintergrundbild), Versionsanzeige und Hinweis bei veraltetem Browser-Cache, Logo unter `brand/`.

### Performance
Messaufbau: 24 Räume auf 4 Etagen mit ≈ 400 Entitäten plus 300 fremde Sensoren, alle 250 ms eine Zustandsänderung (abwechselnd fremd / aus den Räumen), hochgerechnet auf eine Minute (`tests/perf/measure.py`).

| Seite | Aufbau | beobachtete Entitäten | Aktualisierer/min | DOM-Änderungen/min | Neuaufbauten/min | hass-Setter Ø |
| --- | --- | --- | --- | --- | --- | --- |
| Übersicht | 12,8 ms | 316 | 480 | 360 | 0 | 18,8 µs |
| Raumseite | 6,6 ms | 13 | 0 | 0 | 0 | 0,8 µs |
| Licht | 23,3 ms | 144 | 360 | 960 | 0 | 5,8 µs |

- Das Panel wird nur einmal aufgebaut; danach werden ausschließlich die Kacheln aktualisiert, deren Entität sich geändert hat (Bindungen pro Entität, gesammelt in einem Animationsframe).
- Fremde Zustandsänderungen kosten nur einen Vergleich je beobachteter Entität, keine DOM-Arbeit.
- Kein Polling auf dem Pi: Das Panel nutzt die Zustände, die Home Assistant ohnehin schickt. Kamera-Standbilder nur für sichtbare Kameras, nur bei sichtbarem Tab, im eingestellten Intervall.
- Bei verstecktem Tab pausieren Uhr, Kameras und Aktualisierungen.
