/* Haus Visualisierung – Erklärtexte der Einstellungen für die ⓘ-Hinweise (Maus darüber, am Handy antippen).
 * Ergänzt die kurze Unterzeile einer Zeile: was die Einstellung bewirkt, wo man es sieht, worauf man achten sollte.
 * Schlüssel: Pfad aus data-set (Personen als „persons.*“, PV-Strings als „pv_strings.*“), für Zeilen ohne Pfad
 * „@<Name der Zeile>“. INTRO ergänzt Abschnitte ohne eigenen Einführungstext (Schlüssel wie data-sk). */

const HILFE = {
  /* Haus */
  hide_labels: "Praktisch für Technik, die in Home Assistant bleiben soll, aber nicht in die Visualisierung gehört (z. B. Steckdosen von Servern). Label in Home Assistant unter Einstellungen → Bereiche, Labels & Zonen anlegen und hier die ID eintragen.",
  "links.*.path": "Seite aus der Liste wählen (alle Seiten der HA-Seitenleiste: Dashboards, eigene Panels, Karte, Energie …) oder einen Pfad von Hand eintragen, z. B. eine einzelne Ansicht wie /dashboard-kameras/garten.",
  "grundriss.dach_form": "Form des skizzierten Dachs in der 3D-Ansicht. Sie bestimmt auch, auf welchen Dachflächen die PV-Module liegen können.",
  "grundriss.dach_stil": "Glasdach zeigt die Räume darunter durchscheinend, Bauplan zeichnet nur die Kanten. Rein optisch, ohne Einfluss auf die Werte.",
  "grundriss.dach_dreh": "Nur nötig, wenn der First in der 3D-Ansicht quer zur echten Richtung liegt.",
  "grundriss.nord": "Richtung Norden auf dem gezeichneten Plan. Danach richten sich die Dachflächen (Süd, Ost, West) für die PV-Module.",
  "grundriss.pv_strings.*.e": "Je String eine Dachfläche: Module leuchten nach der aktuellen Leistung dieses Strings. Die Strings übernimmt der Plan automatisch aus der Solar-Visualisierung, wenn sie installiert ist.",

  /* Sicherheit: Hausmodus */
  "house_mode.enabled": "Der Hausmodus (Zuhause, Nacht, Abwesend, Urlaub) steuert, welche Warnregeln gelten, ob die Alarmanlage scharf ist und ob z. B. die Anwesenheits-Simulation läuft. Umschalten über die Kopfzeile, „Gute Nacht“ oder automatisch.",
  "house_mode.auto_away": "Nutzt die Personen-Entitäten von Home Assistant (Companion-App oder Router). Nur so zuverlässig wie deren Ortung.",
  "house_mode.away_delay": "Erst wenn alle so lange weg sind, wechselt der Modus auf „Abwesend“. 5–15 Minuten verhindern Umschalten beim Gang zum Briefkasten.",
  "house_mode.night_start": "Schaltet abends automatisch auf „Nacht“ und morgens zurück. Wer lieber selbst „Gute Nacht“ tippt, lässt das aus.",
  "house_mode.alarmo": "Alarmanlage, die der Hausmodus scharf- und unscharfschaltet, meist Alarmo. Ohne Alarmanlage leer lassen.",
  "house_mode.alarmo_sync": "Hält Hausmodus und Alarmanlage gleich. Aus = die Alarmanlage wird nur angezeigt, nicht geschaltet.",
  "house_mode.arm.zuhause": "Was die Alarmanlage tut, wenn der Hausmodus auf „Zuhause“ wechselt; üblich: unscharf.",
  "house_mode.arm.nacht": "Was die Alarmanlage tut, wenn der Hausmodus auf „Nacht“ wechselt; üblich: scharf (Nacht/zu Hause), Bewegung innen bleibt erlaubt.",
  "house_mode.arm.abwesend": "Was die Alarmanlage tut, wenn der Hausmodus auf „Abwesend“ wechselt; üblich: scharf (abwesend).",
  "house_mode.arm.urlaub": "Was die Alarmanlage tut, wenn der Hausmodus auf „Urlaub“ wechselt; üblich: scharf (abwesend oder Urlaub).",
  "house_mode.check": "Vor „Nacht“ oder „Abwesend“ listet ein Fenster, was noch offen oder an ist (Fenster, Türen, Schlösser, Licht, gewählte Geräte). Von dort lässt sich alles mit einem Tipp schließen oder ausschalten.",
  "@Weitere Geräte prüfen": "Zusätzliche Geräte für den Check, die nicht automatisch erkannt werden. Erscheinen nur, wenn sie gerade an sind.",

  /* Standorte der Personen */
  "standort.enabled": "Merkt sich, wann sich das Handy jeder Person zuletzt gemeldet hat, und fragt nach, wenn es zu lange her ist. Aus = Hausmodus wie bisher ohne Prüfung.",
  "standort.ask_min": "So lange darf ein Handy schweigen, bevor die Visu still einen neuen Standort anfordert. Kürzer ist aktueller, kostet aber Akku.",
  "standort.stale_h": "Ab dann gilt der Standort als veraltet: „?“ am Personenbild, Rückfrage und Hinweis. iPhones melden sich zuhause von selbst oft stundenlang nicht.",
  "standort.check_away": "Verhindert, dass die Alarmanlage wegen eines alten Standorts scharf wird. Umgekehrt wird auch nachgefragt, wenn nur noch ein veraltetes „zuhause“ das Umschalten auf „Abwesend“ verhindert.",
  "standort.ask_push": "Kommt einmal, bis sich das Handy wieder meldet. Nachts und in der Ruhezeit nur, wenn „Abwesend“ gerade davon abhängt.",
  "alerts.builtin.standort": "Hinweis im Alarmmanager, wenn ein Standort trotz Abfrage veraltet oder unbekannt bleibt, z. B. weil der App die Standortfreigabe fehlt.",

  /* Gewohnheiten */
  "gewohnheiten.enabled": "Als Gewohnheit gilt, was an 8 von 10 passenden Tagen innerhalb von 20 Minuten von Hand geschaltet wird; Werktage und Wochenende zählen getrennt, Tage ohne jemanden zu Hause gar nicht. Schlösser, Garagentor und Alarmanlage werden nie vorgeschlagen. Zeitpläne in der App eines Herstellers sehen wie ein Wandschalter aus und können fälschlich auftauchen. Aus = es werden keine Schaltzeiten mehr gespeichert.",

  /* Sanft aufwachen */
  "wecken.rooms.*.holiday": "Feiertage kommen vom Arbeitstag-Sensor (Integration „Arbeitstag“/Workday). Er zählt nur an Wochentagen, die dort als Arbeitstag eingestellt sind.",
  "wecken.rooms.*.cal": "Liegt der erste Termin des Tages früh, wird entsprechend früher geweckt (nie vor 4 Uhr). Ganztägige Termine und Tage ohne Weckzeit zählen nicht.",
  "wecken.rooms.*.lead": "So viele Minuten vor dem ersten Termin wird geweckt, wenn das früher ist als die Weckzeit des Wochenplans.",
  "wecken.rooms.*.light": "Dimmbare Lampen werden von 1 % an warm heller, andere gehen erst zur Weckzeit an. Wer das Licht von Hand ausschaltet, beendet das Wecken.",
  "wecken.rooms.*.light_min": "So viele Minuten vor der Weckzeit beginnt das Licht.",
  "wecken.rooms.*.light_to": "Helligkeit, die zur Weckzeit erreicht ist. Lampen, die schon heller sind, bleiben so.",
  "wecken.rooms.*.cover": "In vier Schritten bis zur Weckzeit. Rollos ohne Position öffnen erst zur Weckzeit; Garagentore, Türen und Markisen machen nie mit.",
  "wecken.rooms.*.cover_min": "So lange dauert das Öffnen vom ersten bis zum letzten Schritt.",
  "wecken.rooms.*.cover_to": "100 % = ganz offen.",
  "wecken.rooms.*.sun": "Ist es zur Weckzeit noch dunkel, öffnen die Rollos erst ab Sonnenaufgang, damit niemand ins beleuchtete Zimmer sieht.",
  "wecken.rooms.*.music": "Startet leise zur Weckzeit und wird langsam lauter. Läuft im Raum schon etwas, bleibt es unverändert.",
  "wecken.rooms.*.player": "Leer = der erste Musik-Lautsprecher, der dem Raum zugeordnet ist.",
  "wecken.rooms.*.vol_from": "Mit dieser Lautstärke beginnt die Musik.",
  "wecken.rooms.*.vol_to": "So laut wird die Musik höchstens. Wer die Lautstärke selbst ändert, behält seine.",
  "wecken.rooms.*.vol_min": "So lange dauert es von der ersten bis zur letzten Lautstärke.",

  /* Heimkommen */
  "heim.enabled": "Erkennt aus GPS-Annäherung oder Fahrzeit, wann jemand heimkommt, zeigt in der Karte „Unterwegs“ (Design „3D-Haus“) alle Abwesenden mit der Fahrzeit nach Hause, meldet Heimfahrten den Anwesenden und schaltet gewählte Szenen oder Geräte vorab ein (z. B. Licht im Flur).",
  "heim.minutes": "So viele Minuten vor der geschätzten Ankunft wird gemeldet und geschaltet. Kleine Werte sind genauer, große geben dem Haus Zeit (z. B. zum Heizen).",
  "heim.notify": "Alle, die laut Personen-Entität zuhause sind, bekommen die Meldung; die ankommende Person selbst nicht.",
  "heim.only_empty": "An = die Aktionen laufen nur, wenn das Haus leer ist (sonst ist ja schon jemand da, der Licht macht). Die Meldung kommt trotzdem.",
  "heim.waze": "Die Visu fragt bei Waze die Fahrzeit vom Handy-Standort nach Hause ab, mit Staus und Umwegen: unterwegs höchstens alle drei Minuten, am selben Ort alle 15 Minuten. Dafür die Integration „Waze Travel Time“ in Home Assistant einmal einrichten (Region, Fahrzeug und Mautstraßen kommen von dort). Aus oder ohne Waze: Schätzung aus Luftlinie und Annäherungstempo.",
  "heim.persons.*.travel": "Nur nötig, wenn du einen eigenen Fahrzeit-Sensor nutzen willst (z. B. Google Travel Time); er hat Vorrang vor Waze.",
  "@Einschalten": "Was beim Heimkommen dieser Person eingeschaltet wird, z. B. Flurlicht, eine Szene oder ein Skript für die Heizung.",

  /* Saugroboter */
  "sauger.enabled": "Bindet jeden Saugroboter (vacuum.*) ein, z. B. Roborock: Karte auf der Übersicht, Meldungen, Verbrauchsteile in der Pflege und die Bewegungsmelder beim Saugen.",
  "sauger.card": "Karte „Saugroboter“ auf der Übersicht: Zustand, Raum, Akku, Knöpfe Start, Pause, Station und „Räume“ für einzelne Räume.",
  "sauger.saver": "Solange er unterwegs ist, zeigt der Bildschirmschoner am Wandpanel z. B. „Robbi saugt · Küche“.",
  "sauger.fertig": "Nach jeder Fahrt ein Hinweis „Saugen fertig“ mit Räumen und Dauer (auch als Push, wenn Hinweise gepusht werden). Die Fahrt steht außerdem in der Zeitleiste.",
  "sauger.still": "Bei Abwesenheit sieht jeder Bewegungsmelder den Sauger. Diese Meldungen kommen nur still ins Alarmbuch (ohne Push und Eskalation), aber nur aus den Räumen, die er gerade reinigt; Bewegung anderswo meldet wie immer. Welche Räume: der aktuelle Raum, wenn der Sauger ihn meldet; sonst die Räume des Auftrags (Räume saugen) bzw. alle Räume seiner Karte, dazu der Raum der Station und die Räume auf dem Weg dorthin (durch die Türen im Grundriss).",
  "sauger.tueren": "Melder in Nachbarräumen sehen den Sauger durch die offene Tür. An = Räume, die über eine Tür im Grundriss direkt angrenzen, sind ebenfalls still. Treppen zählen nicht.",
  "@Immer still beim Saugen": "Bewegung in diesen Räumen kommt während jeder Fahrt und im Nachlauf nur still ins Alarmbuch, auch wenn der Sauger gerade woanders ist. Sinnvoll für Räume, durch die er oft fährt, z. B. Treppenhaus oder Flur. Gilt nur, wenn „Melder still, wo er saugt“ an ist.",
  "sauger.nachlauf": "Nach dem Andocken bleiben die Räume noch so lange still (der Melder hält „Bewegung“ oft noch eine Weile). Erst danach schaltet auch die Alarmanlage zurück.",
  "sauger.alarmo": "Alarmo würde beim Saugen selbst auslösen; das kann die Visu nicht unterdrücken. Deshalb schaltet sie aus „Abwesend“ bzw. „Urlaub“ in den Alarmo-Modus „Benutzerdefiniert“ (ohne Ausgangsverzögerung), in dem nur Türen und Fenster scharf sind, und nach der Fahrt zurück. Startet die Visu den Sauger, schaltet sie vorher um; startet er per App oder Zeitplan, sofort beim Losfahren. Hat jemand zwischendurch selbst umgeschaltet, bleibt es dabei.",
  "sauger.auto": "Startet den Sauger einmal je Abwesenheit, wenn er in der Station steht. Mit „Beim Saugen nur Türen und Fenster scharf“ schaltet die Visu die Anlage vorher um.",
  "sauger.auto_warten": "So lange nach Beginn der Abwesenheit warten (falls jemand nur kurz weg ist).",
  "sauger.auto_von": "Nur in diesem Zeitfenster starten, z. B. nicht spät abends. Beide leer = jederzeit.",
  "sauger.auto_tage": "Frühestens so viele Tage nach dem letzten Saugen wieder automatisch starten; 0 = bei jeder Abwesenheit.",
  "@Nur diese Räume": "Nur diese Räume automatisch saugen (über die Zuordnung der Saugerkarte zu den Bereichen); nichts gewählt = alles.",

  /* Verkehr */
  "verkehr.enabled": "Fragt Waze nach der Fahrzeit von zuhause zu deinen Zielen, mit Live-Verkehr und im Vergleich zur üblichen Fahrzeit zu dieser Uhrzeit. Kostenlos und ohne API-Schlüssel, aber die Integration „Waze Travel Time“ muss in Home Assistant einmal eingerichtet sein (Region, Fahrzeug und Mautstraßen kommen von dort).",
  "@Ziele": "Am besten Zonen (z. B. zone.arbeit), alternativ eine Adresse wie „Hauptstraße 1, Musterstadt“. Der Name ist frei wählbar; leer = Name der Zone. Höchstens vier Ziele.",
  "verkehr.von": "Nur in diesem Zeitfenster fragt die Visu regelmäßig bei Waze nach (z. B. vor der Fahrt zur Arbeit). Über Mitternacht geht auch (22:00–02:00). Beide Felder leer = rund um die Uhr. Außerhalb bleibt der letzte Stand stehen; der Knopf ⟳ an der Karte fragt sofort.",
  "verkehr.tage": "Montag bis Freitag passt für den Weg zur Arbeit; Feiertage werden nicht erkannt.",
  "verkehr.every": "Abstand zwischen zwei Abfragen im Zeitfenster. Je Ziel sind es zwei Anfragen (jetzt und üblich), die übliche Zeit aber höchstens stündlich.",
  "verkehr.card": "Karte „Verkehr“ auf der Übersicht: je Ziel Fahrzeit, Strecke und wie viel länger als üblich (grün frei, gelb zäh, rot Stau). Ein Tipp öffnet die Waze-Live-Karte.",
  "verkehr.saver": "Im Zeitfenster zeigt der Bildschirmschoner am Wandpanel die Fahrzeiten, z. B. „Arbeit 25 min (+8 min)“.",
  "verkehr.gkey": "Kostenloser Schlüssel für die „Maps Embed API“ von Google (unbegrenzt, ohne Kosten). Anlegen: console.cloud.google.com → Projekt anlegen → APIs & Dienste → „Maps Embed API“ aktivieren → Anmeldedaten → API-Schlüssel erstellen. Den Schlüssel unbedingt einschränken: Anwendung „Websites“ mit der Adresse deines Home Assistant und API nur „Maps Embed API“. Er steht im Browser sichtbar in der Karte, die Einschränkung verhindert Missbrauch. Für die Route einer Person nach Hause geht beim Antippen ihr Handy-Standort an Google.",
  "verkehr.zoom": "Ausschnitt der Waze-Live-Karte rund um dein Zuhause beim Öffnen; 12 zeigt etwa die Stadt, 10 die Region. In der Karte lässt sich weiter zoomen und verschieben.",

  /* PIN */
  "pin.door": "Fragt vor „Tür öffnen“ im Klingelfenster und vor dem Entriegeln von Schlössern nach der PIN.",
  "pin.disarm": "Schützt das Unscharfschalten: Wer den Hausmodus aus Nacht, Abwesend oder Urlaub zurücksetzt, braucht die PIN.",
  "pin.arm": "Verhindert versehentliches Scharfschalten, z. B. durch Kinder am Wandpanel.",
  "pin.scope": "Auf welchen Geräten nach der PIN gefragt wird. Am eigenen Handy kann man sie sich oft sparen, am Wandpanel im Flur ist sie sinnvoll.",

  /* Anwesenheits-Simulation */
  "presence_sim.enabled": "Spielt im gewählten Hausmodus das echte Schaltmuster der gewählten Lichter und Rollos aus den letzten Wochen nach, damit das Haus bewohnt wirkt.",
  "@In diesen Hausmodi": "Die Simulation läuft nur, solange einer dieser Hausmodi aktiv ist; meist nur „Urlaub“, bei „Abwesend“ startet sie erst nach einer Wartezeit am Abend.",
  "presence_sim.switch": "Nützlich für eine eigene Automation oder einen Knopf auf dem Handy-Dashboard.",
  "presence_sim.weeks": "Aus diesen Wochen wird je Wochentag ein Tag als Vorlage gewählt. Mehr Wochen = mehr Abwechslung, braucht aber so viele Tage, an denen jemand zu Hause war. Gute Tage speichert die Visualisierung selbst, auch wenn der Recorder sie schon gelöscht hat.",
  "presence_sim.jitter": "Jede Schaltung wird zufällig um bis zu so viele Minuten verschoben. 10–20 Minuten wirken natürlich. Licht und Rollo eines Raums verschieben sich gemeinsam.",
  "presence_sim.away_h": "Verhindert, dass die Simulation bei jedem Einkauf anläuft. Ist sie einmal gestartet, läuft sie bis jemand heimkommt.",
  "presence_sim.only_dark": "War ein Licht am Vorlagetag schon nachmittags an, geht es erst an, wenn die Sonne fast untergegangen ist, und am Morgen bei Helligkeit wieder aus.",
  "presence_sim.behind_covers": "Von außen sieht man das Licht dann ohnehin nicht. Brennt es schon, geht es ein paar Minuten nach dem Schließen aus. Räume ohne Rollos laufen normal weiter.",
  "@Licht trotzdem schalten in": "Sonst wäre das Haus im Winter ganz dunkel, sobald alle Rollos unten sind. Ein bis zwei Räume reichen, z. B. dort, wo Licht durch die Ritzen fällt.",
  "presence_sim.safe": "Sturm kommt aus den Wetterwarnungen (gleiche Grenze wie dort). Ein ausgelassenes Rollo fährt nach, sobald das Fenster zu oder der Sturm vorbei ist.",
  "presence_sim.cleanup": "Von Hand eingeschaltete Lichter bleiben an, Rollos bleiben, wie sie sind.",
  "presence_sim.tv_light": "Am besten eine dimmbare Lampe in einem Raum, den man von außen sieht. Sind dort alle Rollos unten, bleibt sie aus, außer der Raum steht oben bei den Ausnahmen.",

  /* Kameras */
  "kameras.enabled": "Zeigt auf der Seite „Sicherheit“ eine Karte mit allen Kameras, Erkennungen und Sprüngen in die Protect Visualisierung (wenn installiert).",

  /* Warnungen (feste Regeln) */
  "alerts.builtin.contacts": "Meldet Fenster und Türen (Kontakte), die länger offen sind als unten eingestellt. Garagentore haben eine eigene Regel.",
  "alerts.builtin.window_heating": "Meldet ein offenes Fenster in einem Raum, dessen Thermostat gerade heizt. Spart Heizenergie.",
  "alerts.builtin.safety": "Rauch-, Wasser-, Gas- und CO-Melder sowie Sabotagekontakte. Löst immer als Alarm aus, auch nachts und bei Abwesenheit.",
  "alerts.builtin.locks": "Meldet Schlösser, die entriegelt sind, z. B. die Haustür im Hausmodus „Nacht“.",
  "alerts.builtin.garage": "Garagen- und Hoftore (Rollladen-Entitäten mit Geräteklasse garage oder gate), die offen stehen.",
  "alerts.builtin.battery": "Meldet Geräte, deren Batterie unter „kritisch“ fällt. Die Batterieliste auf der Seite „Pflege“ zeigt zusätzlich alle unter „schwach“.",
  battery_critical: "Typisch: kritisch 15 %, schwach 35 %. Manche Geräte melden nur „niedrig“ (an/aus); die gelten als kritisch.",
  "alerts.builtin.offline": "Zählt Geräte, die „nicht verfügbar“ sind, und meldet ihre Zahl als Hinweis. Standardmäßig aus, weil manche Geräte (z. B. abgeschaltete Steckdosen) regelmäßig verschwinden.",
  "alerts.builtin.presence_away": "Bewegungs- und Anwesenheitsmelder, die auslösen, während niemand zuhause ist. Haustiere können Fehlalarme auslösen.",
  "alerts.builtin.alarm_panel": "Übernimmt das Auslösen der Alarmanlage (z. B. Alarmo) als Alarm in die Visualisierung, inklusive Push und Eskalation.",
  "alerts.builtin.mold": "Meldet Räume, in denen die Luftfeuchte länger über der Grenze unten liegt. Ein Taupunkt-Hinweis zeigt, ob Lüften gerade hilft.",
  "alerts.builtin.kameras": "Meldet Kameras, die nicht erreichbar sind; fallen alle aus, steckt meist der Rekorder oder das Netz dahinter.",
  "alerts.builtin.fridge": "Temperaturfühler in Kühlschrank oder Gefriergerät (erkannt am Namen oder per Label). Grenzen unten.",
  "alerts.builtin.frost": "Temperaturfühler in unbeheizten Räumen wie Garage, Keller oder Gartenhaus; warnt vor Frost an Wasserleitungen.",
  "alerts.builtin.heat": "Meldet Innenräume über der Grenze unten, z. B. Dachgeschoss im Sommer; ein Anlass zum Beschatten.",
  "alerts.builtin.post": "Briefkastensensor (Klappe oder Bewegung) meldet neue Post. Der Hinweis verschwindet, wenn jemand ihn in der Kopfzeile wegtippt, die Entnahmeklappe geöffnet wird oder der Tag vorbei ist.",
  "alerts.contacts_min": "Verhindert Meldungen beim kurzen Lüften oder Durchgehen. 0 = sofort melden.",
  "alerts.mold_hum": "Ab etwa 65 % relativer Feuchte über längere Zeit steigt das Schimmelrisiko; in Bädern ist mehr normal.",
  "alerts.fridge_max": "Kühlschrank meist 7–8 °C, Gefriergerät −15 °C. Bei kurzem Öffnen steigt die Temperatur am Fühler kurz an, deshalb die Wartezeit darunter.",
  "alerts.frost_min": "Richtwert: 3 °C, damit noch Zeit zum Heizen bleibt, bevor Leitungen einfrieren.",
  "alerts.heat_max": "Richtwert: 28 °C; ab da wird es zum Schlafen und Arbeiten unangenehm.",

  /* Push */
  "push.enabled": "Hauptschalter für Push-Meldungen an Handys mit der Companion-App. Aus = Meldungen erscheinen nur in der Visualisierung.",
  "@Stufen": "Welche Stufen diese Person bekommt: Alarm (z. B. Rauchmelder), Warnung (z. B. Fenster offen), Hinweis (z. B. Waschmaschine fertig).",
  "push.persons.*.where": "Ort laut Personen-Entität. „Nur wenn zuhause“ passt z. B. für Hinweise wie „Waschmaschine fertig“, „nur wenn unterwegs“ für „Fenster offen“.",
  "push.persons.*.quiet_from": "In dieser Zeit kommen Warnungen und Hinweise ohne Ton. Alarme bleiben laut.",
  "push.persons.*.quiet_night": "Ruhezeit folgt dem Hausmodus statt der Uhrzeit, praktisch bei wechselnden Schlafenszeiten.",
  "@Themen": "Themen wie Haushaltsgeräte, Wetter, Energie oder Wartung lassen sich je Person abwählen.",
  "@Handys": "Mehrere Handys oder Tablets je Person möglich. Die Dienste heißen notify.mobile_app_<Gerät>.",
  "push.levels.alarm": "Alarme gehen an alle Personen mit Push, auch während der Ruhezeit.",
  "push.critical": "Kritische Meldungen durchbrechen „Nicht stören“ und Lautlos. Nur für echte Notfälle wie Rauch oder Wasser.",
  "push.levels.warn": "Warnungen wie offene Fenster, entriegelte Schlösser oder Frost.",
  "push.levels.info": "Hinweise wie fertige Haushaltsgeräte, fällige Wartung oder „Post ist da“. Kommen ohne Ton.",
  "push.resolved": "Verschwindet eine gemeldete Warnung von selbst (z. B. Fenster wieder zu), kann die Meldung vom Handy verschwinden oder eine kurze Entwarnung „Erledigt: …“ kommen.",
  "push.cooldown": "Verhindert, dass ein flatternder Sensor das Handy ständig klingeln lässt.",
  "push.persistent": "Praktisch, wenn jemand ohne Companion-App am Computer arbeitet.",

  /* Eskalation */
  "escalation.enabled": "Wird eine Meldung nicht quittiert, wird sie nach der eingestellten Zeit erneut und dringlicher gemeldet; außerdem laufen Aktionen mit „bei Eskalation“.",
  "escalation.minutes": "Wartezeit bis zur Eskalation; für Alarme eher kurz (5 Minuten).",
  "@Für Stufen": "Nur Meldungen dieser Stufen eskalieren; meist nur Alarme.",
  "escalation.push_critical": "Die erneute Meldung kommt als kritische Push und ist damit auch bei „Nicht stören“ laut.",

  /* Klingel */
  "doorbell.enabled": "Beim Klingeln öffnet sich auf allen Geräten mit offener Visualisierung ein Fenster mit dem Kamerabild, „Live“ und „Tür öffnen“. Wandpanels wachen dafür auf.",
  "doorbell.entity": "Ereignis- oder Binärsensor, der beim Klingeln auslöst, z. B. event.…_doorbell von UniFi Protect.",
  "doorbell.camera": "Kamera, deren Bild im Klingelfenster erscheint.",
  "doorbell.snapshots": "Jedes Klingeln speichert ein Standbild, damit man später sieht, wer da war.",
  "doorbell.lock": "Wird „Tür öffnen“ getippt, schaltet dieses Gerät. Leer = kein Knopf „Tür öffnen“. Mit PIN schützbar (PIN für heikle Aktionen).",
  "doorbell.timeout": "Ohne Bedienung schließt sich das Klingelfenster nach dieser Zeit.",

  /* Energie */
  "header.pv": "Aktuelle Leistung der PV-Anlage in W oder kW. Grundlage für Kopfzeile, Energiefluss und Energie-Seite.",
  "header.battery": "Ladestand des Hausspeichers in %. Leer, wenn kein Speicher vorhanden ist.",
  "header.power": "Aktueller Hausverbrauch in W oder kW.",
  "header.grid": "Netzleistung in W oder kW mit Vorzeichen. Ohne einen solchen Sensor die getrennten Sensoren für Bezug und Einspeisung unten nutzen.",
  "energy.battery_power": "Lade- bzw. Entladeleistung des Hausspeichers mit Vorzeichen.",
  "energy.grid_invert": "Prüfen: Bei Sonne und wenig Verbrauch muss der Energiefluss Einspeisung (zum Netz) zeigen.",
  "energy.battery_invert": "Prüfen: Lädt der Speicher bei Sonne, muss der Pfeil zum Speicher zeigen.",
  "energy.grid_import": "Nur nötig, wenn Bezug und Einspeisung als zwei getrennte Sensoren ohne Vorzeichen kommen. Daraus entsteht ein Rechen-Sensor mit Vorzeichen.",
  "energy.grid_export": "Gegenstück zu „Netz: Bezug“: Leistung, die ins Netz geht, ohne Vorzeichen.",
  "energy.battery_charge": "Nur nötig, wenn Laden und Entladen als zwei getrennte Sensoren ohne Vorzeichen kommen.",
  "energy.battery_discharge": "Gegenstück zu „Speicher: Laden“: Leistung aus dem Speicher ins Haus, ohne Vorzeichen.",
  "energy.pvs.*.name": "Name im Energiefluss, z. B. „Dach Süd“ oder „Carport“. Leer = „PV 1“, „PV 2“ …",
  "energy.pvs.*.e": "Leistung dieser Anlage. Leer = automatisch: weitere Anlagen aus dem Energie-Dashboard oder mit Label haus_pv, wenn Anlage 1 von dort kommt.",
  "energy.bats.*.name": "Name im Energiefluss, z. B. „Keller“ oder „Garage“. Leer = „Akku 1“, „Akku 2“ …",
  "energy.bats.*.kwh": "Nutzbare Kapazität. Haben alle Akkus eine, ist der Gesamt-Ladestand danach gewichtet, sonst der Mittelwert.",
  "energy.bats.*.power": "Lade- bzw. Entladeleistung dieses Akkus mit Vorzeichen (Laden positiv). Leer = automatisch wie bei den PV-Anlagen.",
  "energy.bats.*.soc": "Ladestand dieses Akkus in %.",
  "energy.bats.*.invert": "Prüfen: Lädt der Akku bei Sonne, muss der Pfeil zu ihm zeigen.",
  "energy.house_calc": "Legt einen Rechen-Sensor an, der auch in Automationen und im Energie-Dashboard nutzbar ist.",
  "energy.enabled": "Aus = keine Seite „Energie“, die Kopfzeile zeigt weiter PV und Verbrauch.",
  "forecast.enabled": "Karte auf der Übersicht mit Wetter der nächsten Stunden und Tage und, wenn vorhanden, der Solarprognose.",
  "forecast.solar": "Zeigt in der Vorhersage-Karte den erwarteten PV-Ertrag heute und morgen. Braucht eine Prognose-Integration wie Forecast.Solar oder Solcast.",
  "forecast.solar_today": "Gesamter erwarteter Tagesertrag in kWh, z. B. sensor.energy_production_today.",
  "forecast.solar_tomorrow": "Erwarteter Ertrag für morgen in kWh, z. B. sensor.energy_production_tomorrow.",
  "alerts.builtin.grundlast": "Vergleicht den Nachtverbrauch (Grundlast) mit den Wochen davor. Steigt er, läuft vermutlich ein neues Gerät dauerhaft (z. B. defekte Pumpe, vergessene Heizung).",
  "alerts.builtin.pv_ertrag": "Vergleicht den PV-Ertrag mit der Stundenprognose. Liefert die Anlage deutlich weniger oder gar nichts, steckt oft ein Wechselrichter-Fehler oder Schnee dahinter.",
  "alerts.base_pct": "Prozentualer Anstieg, ab dem gemeldet wird; 20–30 % sind ein guter Start.",
  "alerts.base_w": "Mindestanstieg in Watt, damit kleine Schwankungen bei niedriger Grundlast nicht melden.",
  "alerts.pv_pct": "Liefert die Anlage weniger als diesen Anteil der Prognose, wird gemeldet. Prognosen sind ungenau; 50 % vermeidet Fehlmeldungen.",
  "alerts.pv_kwh": "Verhindert Meldungen am Morgen und an trüben Tagen, an denen ohnehin wenig erwartet wird.",
  "price.use_sensor": "Mit dynamischem Tarif (Tibber, Nordpool, aWATTar) an; dann rechnen Kosten und günstige Zeitfenster mit dem Stundenpreis.",
  "price.sensor": "Sensor mit dem aktuellen Strompreis in €/kWh oder ct/kWh.",
  "price.surcharge_ct": "Wird auf jeden Sensorpreis aufgeschlagen, in ct/kWh brutto.",
  "price.fixed_ct": "Arbeitspreis laut Stromrechnung in ct/kWh brutto, ohne Grundgebühr.",
  "price.feed_in_ct": "Vergütung je eingespeister kWh; damit zeigt die Energie-Seite die Bilanz aus Kosten und Erlös.",
  "price.window_h": "Die Energie-Seite sucht in den kommenden Preisen das günstigste zusammenhängende Fenster dieser Länge, z. B. für Wallbox, Spülmaschine oder Waschmaschine.",

  /* Wallbox */
  "wallbox.enabled": "Karte mit Ladeleistung, Lademodus, Ladestand und Reichweite des Autos. Passt gut zu EVCC.",
  "wallbox.area": "Raum, auf dessen Raumseite die Karte steht (z. B. Garage oder Einfahrt).",
  "wallbox.power": "Aktuelle Ladeleistung; erscheint auch im Energiefluss.",
  "wallbox.mode": "Auswahl-Entität mit den Lademodi; die Karte zeigt dafür Knöpfe (Namen darunter einstellbar).",
  "wallbox.soc": "Ladestand des Autos in %, z. B. aus der Fahrzeug-Integration oder EVCC.",
  "wallbox.limit": "Bis zu diesem Ladestand wird geladen.",
  "wallbox.energy": "In der aktuellen Ladesitzung geladene Energie.",
  "wallbox.range": "Reichweite laut Auto.",
  "wallbox.plan.week_on": "Trägt immer die nächste Abfahrt in evcc ein und ersetzt dort den ersten Plan des Autos. Aus = nur einzelne Fahrten aus der Wallbox-Karte.",
  "wallbox.plan.cal.on": "Plant Abfahrten für Termine mit Uhrzeit und Ort: Beginn minus Fahrzeit ab zuhause (Waze) minus Puffer. Der Ort des Termins geht dafür an Waze. Es gilt immer die früheste Abfahrt aus Wochenplan und Kalender.",
  "wallbox.plan.cal.buffer": "So viele Minuten vor dem Termin willst du ankommen.",
  "wallbox.plan.cal.min_km": "Termine in der Nähe, zu denen du nicht mit dem Auto fährst, lösen keine Abfahrt aus.",
  "wallbox.plan.cal.soc": "Ladestand bei der Abfahrt für Fahrten aus dem Kalender.",
  "wallbox.plan.cal.kwh": "Lademenge für Fahrten aus dem Kalender, wenn evcc Auto und Ladestand nicht kennt.",
  "wallbox.plan.pause": "Im Hausmodus „Urlaub“ gelten Wochenplan und Kalender nicht; einzeln geplante Fahrten bleiben.",
  "alerts.builtin.wallbox": "Warnt, wenn das Auto vor einer geplanten Abfahrt nicht angesteckt ist oder das Ziel bis dahin nicht mehr zu schaffen ist, und meldet, wenn das Laden fertig ist.",
  "wallbox.plan.remind_at": "Ab dieser Uhrzeit am Abend vor der Abfahrt kommt die Erinnerung, aber nur, wenn jemand zuhause ist (Hausmodus „Zuhause“ oder „Nacht“).",
  "wallbox.plan.done": "Hinweis, sobald das Ziel erreicht ist und das Laden steht, einmal je Anstecken. Pausen wegen Wolken oder teurer Stunden zählen nicht.",
  "wallbox.connected": "Zeigt in der Karte, ob ein Auto angesteckt ist.",
  "wallbox.charging": "Zeigt in der Karte, ob gerade geladen wird.",

  /* Heizung */
  "heating.enabled": "Karte mit Pufferspeicher, Kamin, Solarthermie und Heizkreis; steht auf der Raumseite und rechts im Cockpit der Übersicht.",
  "heating.parts.tank": "Abgewählte Bausteine verschwinden aus der Karte, ihre Sensoren werden nicht abgefragt.",
  "heating.tank_min": "Speicherladung in %: bei „kalt“ 0 %, bei „heiß“ 100 %. Typisch 30 / 70 °C.",
  "heating.stove": "Temperatur am Kamin bzw. Kaminofen mit Wassertasche.",
  "heating.stove_pump": "Ladepumpe des Kamins; die Karte zeigt sie animiert, solange sie läuft.",
  "heating.stove_hot": "Ab dieser Temperatur gilt der Kamin als „heizt“ und erscheint in der Karte hervorgehoben.",
  "heating.solar_status": "Zeigt, ob die Solarthermie gerade Wärme liefert.",
  "heating.solar_power": "Leistung der Solarthermie, wenn die Steuerung sie liefert.",
  "heating.solar_fault": "Störung der Solarsteuerung; wird in der Karte rot angezeigt.",
  "heating.flow": "Ist-Temperatur im Vorlauf des Heizkreises; wichtig für die Heizungs-Analyse.",
  "heating.ret": "Rücklauftemperatur; die Spreizung zum Vorlauf zeigt, wie viel Wärme abgegeben wird.",
  "heating.pump": "Heizkreispumpe; läuft sie, zeigt die Karte den Heizkreis als aktiv.",
  "heating.curve": "Soll-Vorlauf aus der Heizkurve; die Karte vergleicht ihn mit dem Ist-Vorlauf.",
  "heating.outdoor": "Außentemperatur, nach der die Heizkurve rechnet; am besten derselbe Fühler wie in der Heizungssteuerung.",
  "heating.mixer": "Stellung des Mischers in %; zeigt, ob der Mischer am Anschlag steht.",
  "heating.manual_curve": "Nur nötig ohne Heizkurven-Sensor: Neigung und Niveau aus der Heizungssteuerung abschreiben.",
  "heating.system": "Fußbodenheizung ist träge: die Analyse wartet nach der Pause 4 Stunden und erwartet das Aufheizen in 3 Stunden, der Abgleich läuft über den Heizkreisverteiler. Heizkörper reagieren schneller (2 bzw. 1 Stunde), der Abgleich läuft über Thermostatventile und deren Voreinstellung.",
  "heating.pause_from": "Zeitraum, in dem die Heizung nachts pausiert oder absenkt. Die Heizungs-Analyse wertet damit Auskühlen und Aufheizen aus.",
  "alerts.builtin.heizanalyse": "Meldet einmal, wenn die Heizungs-Analyse eine Empfehlung hat (z. B. Heizkurve flacher, Pause kürzer, Räume abgleichen). Details auf der Seite „Klima“ unten.",

  /* Wasser und Gas */
  "water.enabled": "Zeigt Verbrauch und Kosten für Wasser und Gas je Tag, Monat und Jahr.",
  "water.meter": "Zählerstand, der nur steigt; daraus werden Verbrauch und der Dauerfluss nachts errechnet.",
  "water.price_m3": "Preis je m³ inklusive Abwasser in €; für die Kosten in der Karte.",
  "water.gas": "Zählerstand des Gaszählers; aus m³ wird mit dem Brennwert unten kWh.",
  "water.gas_ct": "Arbeitspreis in ct/kWh laut Gasrechnung, ohne Grundgebühr.",
  "water.valve": "Absperrventil der Hauptleitung (Schalter oder Ventil-Entität).",
  "water.gas_kwh_m3": "Steht auf der Gasrechnung, meist um 10 kWh/m³.",
  "alerts.builtin.water_flow": "Meldet, wenn nachts ohne Pause Wasser fließt; Hinweis auf einen tropfenden Hahn, eine laufende Toilettenspülung oder ein Leck.",
  "alerts.flow_from": "Zeit, in der normalerweise niemand Wasser braucht.",
  "alerts.flow_min": "So lange muss am Stück Wasser fließen, bevor gemeldet wird. 30–60 Minuten sind ein guter Start.",

  /* Lüftung */
  "lueftung.enabled": "Karte mit Modus, Stellwert, Temperaturen und Filterzustand der Lüftungsanlage. Mit der CW300-Integration wird alles automatisch erkannt.",
  "lueftung.ents.modus": "Damit schaltet die Karte die Lüftungsstufen; auch Grundlage für die Kopplung an den Hausmodus und die Luftqualität.",
  "lueftung.ents.stellwert": "Aktuelle Lüfterleistung; die Karte zeigt sie als Balken.",
  "lueftung.ents.temperatur_aussenluft": "Temperatur der angesaugten Außenluft.",
  "lueftung.ents.temperatur_abluft": "Temperatur der abgesaugten Raumluft; mit der Außenluft ergibt sich der Wärmerückgewinn.",
  "lueftung.ents.storung_abluftlufter": "Störung der Lüftung; wird als Alarm gemeldet.",
  "lueftung.ents.filter_wechseln": "Meldet, dass der Filter fällig ist; erscheint als Hinweis und in der Wartung.",
  "lueftung.ents.filter_laufzeit": "Stunden seit dem letzten Filterwechsel; für den Fortschrittsbalken in der Karte.",
  "lueftung.ents.filter_wechselintervall": "Nach so vielen Stunden ist der Filter fällig.",
  "lueftung.ents.filter_zurucksetzen": "Wird nach dem Filterwechsel aus der Karte gedrückt und setzt die Filterlaufzeit zurück.",
  "lueftung.ents.stossluften": "Startet Stoßlüften (z. B. 30 Minuten volle Stufe); die Karte zeigt dafür einen Knopf.",
  "lueftung.ents.stossluften_ende": "Zeigt in der Karte, bis wann das Stoßlüften läuft.",
  "lueftung.ents.bypass_offnen": "Sommer-Bypass: frische Luft ohne Wärmerückgewinnung; die Karte zeigt ein Symbol.",

  /* Luftqualität */
  "luft.enabled": "Wertet CO₂- und VOC-Sensoren je Raum aus; ohne solche Sensoren bleibt die Ampel aus.",
  "luft.co2_gelb": "Ab hier gilt die Luft als mäßig (gelb). Richtwert: 1000 ppm.",
  "luft.co2_rot": "Ab hier gilt die Luft als schlecht (rot). Richtwert: 1400 ppm.",
  "luft.hinweis": "Ein kleines Schild in der Raumkachel; verschwindet von selbst, wenn die Luft wieder gut ist.",
  "alerts.builtin.luft": "Meldet, wenn CO₂ in einem Raum lange rot ist. Mit Lüftungsanlage kann sie dann automatisch auf Intensiv schalten.",
  "luft.alarm_min": "Wartezeit, damit kurze Spitzen (z. B. viele Gäste) nicht sofort melden.",

  /* Haushaltsgeräte */
  "appliances.enabled": "Erkennt an der Leistung, wann Waschmaschine, Trockner oder Spülmaschine laufen und fertig sind. Status erscheint in der Kopfzeile, im Bildschirmschoner und als eigener Sensor.",
  "alerts.builtin.appliances": "Meldet „Waschmaschine fertig“ usw. als Hinweis, bis jemand ihn quittiert oder (mit Türkontakt) die Gerätetür öffnet.",
  "appliances.auto": "Aus = nur die unten eingetragenen Geräte werden ausgewertet.",

  /* Beschattung */
  "shading.enabled": "An heißen, sonnigen Tagen schlägt die Visualisierung vor, welche Rollos zu welcher Zeit geschlossen werden sollten. Dafür braucht jedes Rollo eine Himmelsrichtung.",
  "shading.hot": "Erst ab dieser Höchsttemperatur laut Vorhersage gibt es Beschattungshinweise.",

  /* Wetterwarnungen */
  "weather_alerts.enabled": "Amtliche Warnungen (DWD), Regen bei offenem Fenster und Sturm bei ausgefahrener Markise. Meldungen erscheinen in der Kopfzeile und je nach Einstellung als Push.",
  "@Gilt in diesen Hausmodi": "Wetterwarnungen werden nur in diesen Hausmodi gemeldet; die Anzeige auf der Wetterkarte bleibt immer.",
  "weather_alerts.dwd": "Sensoren der Integration „DWD Weather Warnings“ (aktuelle und bevorstehende Warnungen).",
  "weather_alerts.dwd_min": "DWD-Stufen: 1 Wetterwarnung, 2 markantes Wetter, 3 Unwetter, 4 extremes Unwetter.",
  "weather_alerts.rain": "Meldet rechtzeitig, wenn Regen kommt und noch ein Fenster offen ist.",
  "weather_alerts.rain_min": "So weit voraus wird die Vorhersage nach Regen durchsucht.",
  "weather_alerts.rain_mm": "Leichter Niesel darunter löst keine Meldung aus.",
  "weather_alerts.rain_sensor": "Ein eigener Regensensor (z. B. an der Wetterstation) meldet zuverlässiger als die Vorhersage.",
  "weather_alerts.wind": "Schützt Markisen: Meldung, solange eine Markise ausgefahren ist und Sturm droht.",
  "weather_alerts.wind_kmh": "Böengeschwindigkeit, ab der gemeldet wird; viele Markisen vertragen bis etwa 40 km/h.",
  "weather_alerts.awnings": "Rollladen-Entitäten der Markisen; erkannt am Namen (Markise) oder per Label.",

  /* Wartung */
  "maintenance.enabled": "Plant wiederkehrende Aufgaben nach Zeit oder Betriebsstunden (z. B. Filter, Rauchmelder testen, Heizungswartung) und zeigt sie auf der Seite „Pflege“.",
  "alerts.builtin.maintenance": "Fällige Aufgaben erscheinen als Hinweis, bis sie als erledigt markiert sind.",
  "maintenance.lead_days": "Damit Ersatzteile rechtzeitig bestellt werden können.",

  /* Wandpanel */
  "wallpanel.saver_min": "Zeigt Uhr, Wetter, Termine und Fotos. Ein Tipp beendet ihn.",
  "wallpanel.wake_alarm": "Ein neuer Alarm beendet den Bildschirmschoner und zeigt die Meldung; aus = nur Klingeln weckt.",
  "wallpanel.alarm_plan": "So sieht man am Wandpanel sofort, wo etwas passiert ist.",
  "wallpanel.night_from": "In dieser Zeit wird das Panel gedimmt (mit „Nachts dunkler“).",
  "wallpanel.clock_size": "Größe der Uhr im Bildschirmschoner. Groß ist aus der Ferne lesbar, Klein lässt mehr Platz für Fotos und Infos.",
  "wallpanel.sv_date": "Wochentag und Datum unter der Uhr.",
  "wallpanel.sv_weather": "Aktuelles Wetter mit Symbol und Außentemperatur.",
  "wallpanel.sv_indoor": "Innentemperatur eines gewählten Fühlers oder der Mittelwert aller Räume.",
  "wallpanel.sv_forecast": "Höchst- und Tiefstwert für morgen.",
  "wallpanel.sv_pv": "Aktuelle PV-Leistung, sobald die Anlage mehr als 50 W liefert.",
  "wallpanel.sv_mode": "Aktueller Hausmodus, z. B. „Nacht“.",
  "wallpanel.sv_appl": "Fertige Haushaltsgeräte, z. B. „Waschmaschine fertig“.",
  "wallpanel.sv_shade": "Beschattungsempfehlung an heißen Tagen.",
  "wallpanel.sv_status": "Die wichtigste offene Warnung, sonst „Alles in Ordnung“.",
  "wallpanel.photos": "Fotos aus dem geteilten Album erscheinen im Bildschirmschoner; sie werden einmal je Nacht (3 Uhr) geholt und bleiben in Home Assistant.",
  "wallpanel.weather": "Wetter-Entität für Bildschirmschoner und Vorhersage.",
  "wallpanel.photo_sec": "So lange bleibt ein Foto stehen, bevor das nächste kommt.",
  "wallpanel.photo_caption": "Blendet unten Titel, Ort und Datum ein, wenn das Album sie mitliefert.",
  "wallpanel.wake_entity": "Bewegungsmelder in der Nähe weckt das Panel, bevor man davorsteht.",

  /* Darstellung */
  header_style: "Kompakt zeigt Symbole mit Zahl, Chips zusätzlich kurzen Text, Satz eine Zeile wie „Alles zu, 22,5 °C“.",
  start_view: "Seite, die beim Öffnen der Visualisierung erscheint; gilt für alle Geräte ohne eigene Vorgabe (Geräte & Displays → Verbundene Geräte).",
  density: "Kompakt passt für Computer und Handy, Komfort für Tablets an der Wand, die man aus etwas Abstand bedient. Einzelne Geräte können unter Verbundene Geräte abweichen.",
  show_trends: "Kleine Verlaufskurven in Raumkacheln und auf der Klimaseite. Aus spart Abfragen an den Recorder auf schwachen Tablets.",
  show_energy_sensors: "Aus = Leistungs- und Energiesensoren erscheinen nur auf der Seite „Energie“, nicht auf den Raumseiten.",
  show_other: "Entitäten, die keiner Rolle zugeordnet sind (z. B. Auswahlen, Zahlen, Tasten), unter „Weitere“ auf der Raumseite. Aus = nur Angeheftetes.",
  camera_interval: "Kleinere Werte zeigen flüssigere Bilder, belasten aber Netz und Kameras.",
  "termine.enabled": "Abfuhrtermine (z. B. Waste Collection Schedule) und Kalender-Einträge in Kopfzeile, Bildschirmschoner und auf der Seite „Kalender“.",
  "listen.enabled": "Einkaufsliste, Pinnwand und To-do-Listen aus Home Assistant (Integration „Einkaufsliste“ oder „Lokale To-do-Liste“).",
  "listen.saver": "Die ersten offenen Einkäufe als Zeile im Bildschirmschoner.",
  "musik.enabled": "Mediaplayer (Sonos, Music Assistant, Fernseher …) mit Seite „Musik“, Mini-Player und Steuerung in den Räumen.",
  "musik.ma_user": "Benutzername in Music Assistant, dessen Favoriten (♥) die Visualisierung zeigt. Seit Music Assistant 2.7 hat jeder Benutzer eine eigene Bibliothek; Home Assistant ist dort als eigener Benutzer angemeldet und sieht deine Favoriten sonst nicht.",
  "musik.bell": "Was laufende Musik beim Klingeln tut: weiterspielen, leiser stellen oder pausieren.",
  "musik.bell_vol": "Lautstärke in %, auf die beim Klingeln gesenkt wird.",
  "@Alles pausieren bei": "Hausmodi, bei denen alle Player pausieren, z. B. „Abwesend“ und „Nacht“.",
};

/* Einführung für Abschnitte ohne eigenen Hinweistext */
const INTRO = {
  design: "Farben, Schrift, Karten und Navigation auf diesem Gerät: 3D-Haus, Dunkel oder das bisherige Design.",
  aussehen: "Wie die Visualisierung aussieht: Kachelgröße, Kopfzeile, Übersicht und Glas-Effekt. Gilt für alle Geräte; einzelne Geräte können unter Geräte → Verbundene Geräte eigene Vorgaben bekommen.",
  "navigation-am-computer": "Reihenfolge und Sichtbarkeit der Seiten in der Leiste links auf breiten Bildschirmen. Ausgeblendete Seiten bleiben über ihre Adresse und den Schnellzugriff erreichbar.",
  "navigation-auf-dem-handy": "Welche Seiten unten in der Leiste am Handy fest stehen; alle anderen öffnet „Mehr“.",
  "navigation-am-wandpanel": "Welche Seiten am Wandpanel fest in der Leiste stehen; alle anderen öffnet „Mehr“.",
  inhalte: "Was Raumseiten und Klimaseite zusätzlich zeigen und ob der Schnellzugriff nachfragt.",
};

/** Erklärtext zu einer Zeile: zuerst über die Pfade der Eingaben, sonst über den Namen der Zeile. */
function hilfe(keys, label) {
  for (const k of keys) {
    const n = k.replace(/\.persons\.[^.]+\./, ".persons.*.").replace(/\.pv_strings\.\d+\./, ".pv_strings.*.").replace(/^wecken\.rooms\.[^.]+\./, "wecken.rooms.*.").replace(/^links\.\d+\./, "links.*.").replace(/^energy\.(pvs|bats)\.\d+\./, "energy.$1.*.");
    if (HILFE[n]) return HILFE[n];
  }
  return HILFE[`@${label}`] || "";
}

export { hilfe, INTRO };
