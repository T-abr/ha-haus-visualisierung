"""Konstanten der Haus Visualisierung."""

from __future__ import annotations

DOMAIN = "haus_visualisierung"
VERSION = "6.3.0-beta.3"

PANEL_URL_PATH = "haus-visualisierung"
PANEL_COMPONENT = "haus-visualisierung-panel"
STATIC_URL = "/haus_visualisierung_static"
# Die Version steckt im Pfad, damit auch die nachgeladenen Module (frontend/modules/) nach einem
# Update neu geladen werden: relative Importe übernehmen den Pfad, aber keine ?v=-Angabe.
FRONTEND_URL = f"{STATIC_URL}/{VERSION}"
MODULE_URL = f"{FRONTEND_URL}/haus-visualisierung.js"
# Kleiner Lader für die Dashboard-Karten: läuft auf jeder Seite, der Rest kommt erst bei Bedarf
CARDS_URL = f"{FRONTEND_URL}/karten-loader.js"

STORAGE_KEY = DOMAIN
STORAGE_VERSION = 1

CONF_NAME = "name"
CONF_ICON = "icon"
CONF_THEME = "theme"
CONF_REQUIRE_ADMIN = "require_admin"

DEFAULT_NAME = "Haus"
DEFAULT_ICON = "mdi:home-variant"
DEFAULT_THEME = ""
DEFAULT_REQUIRE_ADMIN = False

# Layout-Einstellungen, die im Panel unter „Einstellungen“ gepflegt werden.
DEFAULT_LAYOUT: dict = {
    "area_order": [],          # Bereichs-IDs in Wunschreihenfolge (innerhalb der Etage)
    "hidden_areas": [],        # ausgeblendete Bereiche
    "floor_order": [],         # Etagen-IDs von oben nach unten (leer = nach Ebene)
    "outdoor_floors": [],      # Etagen, die als „Außen“ dargestellt werden (leer = nach Namen)
    "pins": {},                # {area_id: [entity_id, ...]} – Raum-Pins
    "favorites": [],           # Favoriten auf der Übersicht
    "hidden_entities": [],     # einzeln ausgeblendete Entitäten
    "hide_labels": ["no_dboard", "no-dboard"],
    "header": {                # Kopfzeile: Energie
        "power": "",
        "pv": "",
        "battery": "",
        "grid": "",
    },
    "energy": {                # Seite „Energie“: Speicher-Leistung und Vorzeichen
        "enabled": True,
        "battery_power": "",           # positiv = Laden; leer = automatisch
        "grid_invert": False,          # Netz meldet Einspeisung positiv
        # Speicher meldet Entladen positiv; None = automatisch (an, wenn der Speicher aus dem Energie-Dashboard kommt,
        # dort gilt positiv = Entladen), sonst wie vom Nutzer gesetzt
        "battery_invert": None,
        # Getrennte Sensoren (je ≥ 0) → eigene Sensoren mit Vorzeichen (energierechner.py); leer = keiner
        "grid_import": "", "grid_export": "",          # Netz: Bezug, Einspeisung → sensor.haus_netzleistung
        "battery_charge": "", "battery_discharge": "",  # Speicher: Laden, Entladen → sensor.haus_speicherleistung
        "house_calc": False,           # Hausverbrauch = PV + Netz − Speicher → sensor.haus_hausverbrauch
        # Bis zu 3 PV-Anlagen und 3 Akkus, je ein Knoten im Energiefluss. Eintrag 0 = die Felder oben (header.pv bzw.
        # battery_power, header.battery, battery_invert), hier nur Name und Kapazität; 1 und 2 mit eigenen Sensoren
        # (leer = automatisch: weitere Quellen aus Label oder Energie-Dashboard). invert: None = automatisch
        "pvs": [{"name": "", "e": ""} for _ in range(3)],
        "bats": [{"name": "", "power": "", "soc": "", "kwh": 0, "invert": None} for _ in range(3)],
    },
    "price": {                 # Strompreis: Sensor (dynamisch) oder fester Preis, alles in ct/kWh
        "sensor": "",                  # leer = automatisch erkennen (Einheit …/kWh)
        "use_sensor": True,            # False = immer fester Preis
        "fixed_ct": 30,                # Arbeitspreis ohne Preissensor
        "feed_in_ct": 8,               # Einspeisevergütung
        "surcharge_ct": 0,             # Aufschlag auf den Sensorpreis (z. B. Netzentgelt, Steuern zum Börsenpreis)
        "window_h": 3,                 # Länge des günstigsten Zeitfensters in Stunden
    },
    "water": {                 # Wasser & Gas (Karte auf der Energie-Seite, Dauerfluss in wasser.py)
        "enabled": True,
        "meter": "",                   # Wasserzähler (m³/L, Summe); leer = automatisch
        "gas": "",                     # Gaszähler (m³ oder kWh, Summe); leer = automatisch
        "price_m3": 4.5,               # Wasser €/m³ (Frisch- und Abwasser zusammen)
        "gas_ct": 11,                  # Gas ct/kWh
        "gas_kwh_m3": 10.3,            # Gas kWh je m³ (Brennwert × Zustandszahl)
        "valve": "",                   # Hauptventil (valve/switch); schließen nur auf Tippen mit Rückfrage
    },
    "lueftung": {              # Lüftung (Integration „Lüftung CW300“ oder frei zugeordnet, lueftung.py; Karte auf der Klima-Seite)
        "enabled": True,               # Karte zeigen
        "house_mode": False,           # Hausmodus koppeln: Abwesend/Urlaub → Lüftung „Abwesend“, zurück → „Normal“
        "ents": {},                    # {Schlüssel (lueftung.KEYS): Entität}; fehlt = CW300 bzw. Label „Haus Lüftung“
        "modes": {},                   # {fester Modus (aus, abwesend, normal, intensiv, stosslueften): Option}; fehlt = geschätzt
    },
    "luft": {                  # Luftqualität je Raum (luft.py, Panel modules/luft.js; Ampel auf Klima- und Raumseite)
        "enabled": True,               # Ampel in Raumkacheln und Raumseite, Kopfkarte „Luftqualität“
        "co2_gelb": 1000,              # CO₂ gelb ab … ppm
        "co2_rot": 1400,               # CO₂ rot über … ppm
        "hinweis": True,               # „Jetzt lüften“ / „Fenster schließen“ in den Raumkacheln
        "alarm_min": 15,               # Warnregel „Luftqualität“: Hinweis nach … Minuten rot
        "cw300": False,                # Lüftung CW300 auf „Intensiv“, solange ein Raum rot ist
    },
    "kameras": {               # Kameras (UniFi Protect + Protect Visualisierung oder jede camera.*, kameras.py; Karte auf der Seite Sicherheit)
        "enabled": True,               # Karte „Kameras“ statt der einfachen Kamera-Kacheln
        "house_mode": False,           # Hausmodus koppeln: Abwesend/Urlaub → Privatsphäre-Modus aus, zurück → an
        "privacy": [],                 # Kameras (camera.*), deren Privatsphäre-Modus mitzieht (meist die Innenkameras)
        "switches": {},                # ohne Protect: Privatsphäre-Schalter je Kamera {camera.*: switch.*}; fehlt = automatisch am Gerät
    },
    "links": [                 # Verknüpfungen zu anderen Panels
        {"title": "Solar", "icon": "mdi:solar-power-variant", "path": "/solar-visualisierung", "embed": True, "mode": "theme"},
        {"title": "Kameras", "icon": "mdi:cctv", "path": "/protect", "embed": True, "mode": "theme"},
    ],
    "show_energy_sensors": False,  # Leistungs-/Energiesensoren in Räumen
    "show_other": True,            # Bereich „Weitere“ (select, number, button …)
    "show_trends": True,           # Raumseiten: Verlauf 24 h (Temperatur, Luftfeuchte)
    "camera_interval": 10,         # Sekunden zwischen Standbildern
    "glass": True,                 # Glas-Effekt (backdrop-filter)
    "start_view": "overview",
    "battery_critical": 15,        # Batterie kritisch unter … %
    "battery_low": 35,             # Batterie schwach unter … %
    "density": "kompakt",          # kompakt | komfort
    "nav_mobile": {            # Leiste unten auf dem Handy: feste Seiten, der Rest hinter „Mehr“
        "count": 4,                    # 4 bis 8 feste Seiten
        "pages": ["overview", "licht", "klima", "sicherheit"],  # Seiten-Schlüssel, Einstellungen oder link:<Pfad>
    },
    "nav_wall": {              # Leiste am Wandpanel (links, im Hochformat unten): feste Seiten, der Rest hinter „Mehr“
        "count": 6,
        "pages": ["overview", "licht", "klima", "sicherheit", "energie", "musik"],
    },
    "nav_desktop": {           # Leiste am Computer: Reihenfolge und ausgeblendete Einträge
        "order": [],                   # Seiten-Schlüssel und link:<Pfad>; nicht Genannte stehen hinter ihrem Vorgänger
        "hidden": [],
    },
    "alerts": {                    # Warnungen (Karte, Kopfzeile)
        "builtin": {
            "contacts": True,          # Fenster/Türen offen
            "window_heating": True,    # Fenster offen, während der Raum heizt
            "safety": True,            # Rauch, Wasser, Gas … ausgelöst
            "locks": True,             # Schloss entriegelt
            "garage": True,            # Garagentor/Tor offen
            "battery": False,          # Batterien kritisch
            "offline": False,          # Geräte nicht erreichbar
            "presence_away": True,     # Bewegung/Präsenz, während niemand zu Hause ist
            "alarm_panel": True,       # Alarmanlage (z. B. Alarmo) ausgelöst
            "mold": True,              # Schimmelrisiko: Raumfeuchte zu hoch – jetzt lüften
            "appliances": True,        # Haushaltsgerät fertig (Waschmaschine, Trockner, Spülmaschine)
            "maintenance": True,       # Wartungsplaner: Aufgabe fällig
            "weather": True,           # Unwetter (DWD), Regen bei offenem Fenster, Sturm bei ausgefahrener Markise
            "water_flow": True,        # Dauerfluss nachts: Wasser läuft lange am Stück (wasser.py)
            "lueftung": True,          # Lüftung: Störung, Filter wechseln (lueftung.py)
            "luft": True,              # Luftqualität: CO₂ lange rot (luft.py)
            "kameras": True,           # Kamera offline, alle nicht erreichbar, Festplatte (nur Protect) (kameras.py)
            "fridge": True,            # Kühlschrank/Gefriergerät zu warm (temperaturen.py)
            "frost": True,             # Frostgefahr in Garage, Keller … (temperaturen.py)
            "heat": True,              # Hitze im Raum (temperaturen.py, Hinweis)
            "post": True,              # Briefkasten: Post ist da (briefkasten.py, Hinweis)
            "grundlast": True,         # Grundlast nachts gestiegen (energiewacht.py)
            "pv_ertrag": True,         # PV-Ertrag deutlich unter der Prognose, PV liefert nichts (energiewacht.py)
            "heizanalyse": True,       # Heizungs-Empfehlungen: Heizkurve, Pause, Abgleich (heizanalyse.py, Hinweis)
            "kamin": False,            # Kamin lohnt sich heute, nachmittags (warmwasser.py, Hinweis)
            "wallbox": True,           # Auto nicht angesteckt, Ladeziel nicht zu schaffen, fertig (wallbox.py)
            "standort": True,          # Standort einer Person trotz Abfrage veraltet (standort.py, Hinweis)
            "sauger": True,            # Saugroboter: Störung, Station, steht herum, fertig (saugroboter.py)
        },
        "modes": {},                   # {feste Regel: [Hausmodi]} – fehlt = Standard (BUILTIN_MODES)
        "contacts_min": 0,             # Fenster erst nach … Minuten melden
        "mold_hum": 65,                # Schimmelrisiko ab … % relativer Feuchte (Entwarnung 3 Punkte darunter)
        "mold_min": 30,                # … erst nach … Minuten über der Grenze melden
        "flow_from": "00:00",          # Dauerfluss: Nachtfenster von …
        "flow_to": "05:00",            # … bis (auch über Mitternacht)
        "flow_min": 30,                # … und ab … Minuten Wasserfluss am Stück
        "fridge_max": 8,               # Kühlschrank zu warm über … °C
        "freezer_max": -12,            # Gefriergerät zu warm über … °C
        "frost_min": 3,                # Frostgefahr unter … °C
        "heat_max": 28,                # Hitze im Raum über … °C
        "temp_min": 30,                # Temperaturregeln erst nach … Minuten jenseits der Grenze melden
        "base_pct": 20,                # Grundlast: letzte 3 Nächte mindestens … % über den 4 Wochen davor
        "base_w": 40,                  # … und mindestens … W
        "pv_pct": 60,                  # PV-Ertrag: melden unter … % der Prognose bis jetzt
        "pv_kwh": 2,                   # … sobald bis jetzt mindestens … kWh erwartet waren
        "rules": [],                   # eigene Regeln
        "sensors": {},                 # feste Regeln: {Regel: {"off": [abgewählte erkannte], "add": [ergänzte]}}
    },
    "push": {                      # Push-Benachrichtigungen über die Companion-App
        "enabled": True,
        "targets": [],                 # früher gewählte Empfänger (gilt, bis Personen eingestellt sind) – siehe personen.py
        "persons": {},                 # je Person (ohne „person.“): {enabled, targets, levels, where, quiet …} – personen.py
        "extra": [],                   # weitere Empfänger ohne Person (notify-Dienste ohne „notify.“)
        "levels": {"alarm": True, "warn": True, "info": True},
        "resolved": "clear",           # clear = Meldung entfernen | notify = Entwarnung | none
        "cooldown": 10,                # Minuten, bevor dieselbe Warnung erneut gemeldet wird
        "critical": True,              # Alarme als kritische Meldung (laut, auch bei „Nicht stören“)
        "persistent": False,           # zusätzlich als Benachrichtigung in Home Assistant
    },
    "displays": [],                # Wanddisplays (display.py): [{id, name, pages, tiles, hint, bright_day, bright_night, wake}]
    "house_mode": {                # Hausmodus (Zuhause, Nacht, Abwesend, Urlaub)
        "enabled": True,
        "auto_away": True,             # alle Personen weg → Abwesend, jemand kommt → Zuhause
        "away_delay": 10,              # Minuten, bevor auf Abwesend geschaltet wird
        "auto_night": False,           # Nacht nach Uhrzeit
        "night_start": "23:00",
        "night_end": "06:30",
        "alarmo": "",                  # alarm_control_panel; leer = automatisch (Alarmo)
        "alarmo_sync": False,          # Hausmodus und Alarmanlage koppeln
        "check": True,                 # Gute-Nacht-/Verlassen-Check vor Nacht und Abwesend
        "check_devices": [],           # weitere Geräte, die der Check prüft (z. B. Bügeleisen-Steckdose)
        "arm": {"zuhause": "disarm", "nacht": "arm_night", "abwesend": "arm_away", "urlaub": "arm_vacation"},
    },
    "standort": {                  # Standorte der Personen (standort.py): Alter überwachen, veraltete abfragen
        "enabled": True,
        "stale_h": 3,                  # veraltet nach … Stunden ohne Meldung des Handys
        "ask_min": 60,                 # stille Abfrage nach … Minuten ohne Meldung (höchstens einmal pro Stunde)
        "check_away": True,            # veraltete Handys vor „Abwesend“ abfragen (wartet höchstens 5 Minuten)
        "ask_push": True,              # Rückfrage „Bist du zuhause?“, wenn das Handy still bleibt
        "off": [],                     # ausgenommene Personen (ohne „person.“)
    },
    "pin": {                       # PIN für heikle Aktionen (pin.py); die PIN selbst liegt nur im Backend
        "door": True,                  # Tür öffnen (Klingel-Türöffner, Schloss entriegeln)
        "disarm": True,                # Alarm aus: aus Nacht/Abwesend/Urlaub zurück auf Zuhause
        "arm": False,                  # Abwesend bzw. Urlaub einschalten
        "scope": "wall",               # wall = nur Wandpanels und Wanddisplays | all = alle Geräte
    },
    "heim": {                      # Heimkommen (heimkommen.py): „ist in 10 min zuhause“
        "enabled": False,
        "minutes": 10,                 # ab … Minuten vor der Ankunft melden und schalten
        "notify": True,                # leise Push-Meldung an alle, die schon zuhause sind
        "only_empty": True,            # Aktionen nur, wenn gerade niemand zuhause ist
        "waze": True,                  # Fahrzeit über Waze (waze_travel_time.get_travel_times), sonst Luftlinie
        "persons": {},                 # je Person (ohne „person.“): {enabled, travel, ents, vent}
    },
    "verkehr": {                   # Verkehr (verkehr.py): Fahrzeit zu Zielen über Waze, Karte mit Live-Karte
        "enabled": False,
        "ziele": [],                   # bis zu 4: {ziel: zone.* oder Adresse, name}
        "von": "06:00",                # Zeitfenster der Abfragen (leer = immer), über Mitternacht möglich
        "bis": "09:00",
        "tage": "werktags",            # werktags (Mo–Fr) | alle
        "every": 10,                   # Minuten zwischen zwei Abfragen im Zeitfenster
        "card": True,                  # Karte auf der Übersicht
        "saver": True,                 # Zeile im Bildschirmschoner (nur im Zeitfenster)
        "zoom": 12,                    # Zoom der Waze-Live-Karte (3–17)
        "gkey": "",                    # Google-Schlüssel (Maps Embed API): Tipp auf ein Ziel zeigt die Route
    },
    "sauger": {                    # Saugroboter (saugroboter.py; Karte auf der Übersicht, Räume saugen, Melder still)
        "enabled": True,
        "off": [],                     # ausgenommene vacuum.*
        "card": True,                  # Karte auf der Übersicht
        "saver": True,                 # Zeile im Bildschirmschoner, solange er saugt
        "fertig": True,                # Meldung „Saugen fertig“ (Regel „sauger“)
        "still": True,                 # Bewegung bei Abwesenheit in den Räumen, in denen er fährt, nur still ins Alarmbuch
        "tueren": True,                # … auch in den Nachbarräumen mit Tür (Türen im Grundriss)
        "nachbarn": {},                # von Hand: {Bereich: [Bereiche mit Tür dazwischen]}
        "immer": [],                   # Bereiche, die während jeder Fahrt still sind, egal wo er ist (z. B. Treppenhaus)
        "nachlauf": 3,                 # Minuten nach dem Andocken weiter still
        "alarmo": False,               # Alarmanlage beim Saugen auf Alarmo „Benutzerdefiniert“ (nur Türen/Fenster) und zurück
        "auto": False,                 # Saugen bei Abwesenheit
        "auto_modes": ["abwesend"],    # … in diesen Hausmodi
        "auto_warten": 15,             # … frühestens … Minuten nach Beginn
        "auto_von": "09:00",           # … im Zeitfenster
        "auto_bis": "18:00",
        "auto_tage": 1,                # … frühestens … Tage nach dem letzten Saugen (0 = jede Abwesenheit)
        "auto_raeume": [],             # … nur diese Bereiche (leer = alles)
    },
    "presence_sim": {              # Anwesenheits-Simulation (presence.py)
        "enabled": False,
        "modes": ["urlaub"],           # läuft in diesen Hausmodi …
        "switch": "",                  # … oder solange dieser Schalter an ist (input_boolean/switch)
        "entities": [],                # Lichter und Rollos
        "weeks": 2,                    # Vorlage aus den letzten … Wochen (Verlauf)
        "jitter": 15,                  # Schaltzeiten je Raum zufällig um bis zu ± … Minuten verschieben
        "only_dark": True,             # Licht nur bei Dunkelheit
        "behind_covers": True,         # kein Licht in Räumen, deren Rollos alle unten sind …
        "visible": [],                 # … außer in diesen Bereichen
        "safe": True,                  # Rollos nicht bei Sturm, nicht nach unten bei offenem Fenster
        "away_h": 2,                   # „Abwesend“: erst nach … Stunden und bei Dunkelheit (0 = sofort)
        "cleanup": True,               # am Ende selbst eingeschaltete Lichter ausschalten
        "tv_light": "",                # Lampe, die abends einen Fernseher nachahmt
        "tv_from": "20:00",
        "tv_to": "22:30",
    },
    "escalation": {                # Eskalation: Meldung nach … Minuten nicht quittiert
        "enabled": True,
        "minutes": 5,
        "levels": ["alarm"],
        "push_critical": True,         # erneut als kritische Push-Meldung an alle Empfänger
    },
    "alarm_actions": [],           # Aktionen (KNX, Schalter, Sirene, Durchsage, Skript) – siehe actions.py
    "confirm_quick": True,         # Schnellzugriff vor dem Ausführen bestätigen
    # Grundriss je Etage: Bild + Raumflächen, Schalter der Erweiterungen (wie grundriss.FEATURES) – siehe grundriss.py
    "grundriss": {"temp_color": True, "aussen": True, "verbrauch": True, "fluss": True, "spanne": True, "langtipp": True,
                  "alles_aus": True, "spur": True, "drei_d": True, "dach": True, "pv_dach": True, "sauger_karte": True,
                  "dach_form": "sattel", "dach_stil": "glas", "dach_dreh": False, "dachboden": "", "nord": 0, "pv_seite": ["auto"] * 4, "pv_kwp": 0,
                  "pv_strings": [{"e": "", "kwp": 0} for _ in range(4)],
                  "floors": {}},
    # Hauspaket fürs Design „3D-Haus“: Kennung des hochgeladenen Pakets, Raum im Paket → Bereich,
    # Auto im Paket → {"soc": Ladestand, "da": zuhause?} – siehe hauspaket.py
    # Rollo im Paket → cover-Entität (ohne Angabe die Rollos des Raums)
    "hauspaket": {"id": "", "raeume": {}, "autos": {}, "rollos": {}},
    # Hausbaukasten: Dach, Farben, Anbauten, Umgebung, Autos und Fotos des 3D-Modells – siehe hausbau.py
    "hausbau": {"neigung": 0, "pult_um": False, "traufe": 0, "ueberstand": 0.5, "sockel": 0.3, "wand": 0.36, "rechteck": False,
                "farben": {"fassade": "#e9e4d8", "dach": "#8c3f2c", "rahmen": "#f2f2ef", "tuer": "#6b4a32", "tor": "#d9dadb", "sockel": "#a9a8a3"},
                "fassade": "putz", "eindeckung": "ziegel", "teile": [], "pv": [], "anbauten": [], "autos": [],
                "umgebung": {"strasse": "u", "weg": True, "baeume": True, "hecke": True, "nachbarn": True}, "blick": {}, "fotos": [],
                "innen": {"blick": {}, "etagen": {}}, "paket": {"id": "", "stand": ""}},
    "scenes": {},                  # Szenen je Raum: {id: {name, icon, area, ents: {entity_id: {...}}}} – siehe scenes.py
    "heating": {                   # Technik: Karte „Heizung“ (leere Felder = automatisch erkannt)
        "enabled": True, "area": "", "tank": [], "tank_min": 30, "tank_max": 65,
        "stove": "", "stove_pump": "", "stove_hot": 50, "curve": "", "mixer": "", "flow": "", "outdoor": "",
        "ret": "", "pump": "",       # Heizkreis: Rücklauf, Heizungspumpe (Drehzahl % oder Schalter)
        "solar_status": "", "solar_power": "", "solar_fault": "",  # Übersichtskarte; leer = Integration „Solarthermie“
        "manual_curve": False,
        "manual": {"slope": 0.3, "level": 0, "room": 20, "min": 22, "max": 40, "limit": 16},
        "parts": {"tank": True, "stove": True, "curve": True, "circuit": True, "ww": True},  # Bausteine der Karte
        "extra": [],                   # Baustein „Werte“: weitere Entitäten (Wärmepumpe, Rücklauf …); leer = Label „Haus Heizung“
        # Warmwasser-Reichweite (warmwasser.py): Speicher l, Liter je Dusche, mindestens °C, Nachheizung ab °C (0 = keine), Duschen/Tag
        "ww": {"liter": 800, "dusche": 50, "min": 45, "gas": 50, "bedarf": 4},
        "pause_from": 22, "pause_to": 5,  # Heizungs-Analyse: Heizpause nachts (Uhr; gleich = keine Pause), heizanalyse.py
        "system": "fbh",               # Heizungsart für die Heizungs-Analyse: "fbh" Fußbodenheizung | "hk" Heizkörper
    },
    "wallpanel": {                 # Wandpanel (welches Gerät eins ist, merkt sich der Browser)
        "saver_min": 5, "black_min": 0, "return_min": 2, "fullscreen": True, "hide_sidebar": True,
        "wake_alarm": True, "alarm_plan": True, "night_dim": True, "big_font": False, "wander": False, "weather": "", "wake_entity": "",
        "night_from": "23:00", "night_to": "06:00",  # „Nachts dunkler“
        "clock_size": "l",                           # Bildschirmschoner: Uhr l/m/s
        "sv_indoor": "",                             # Innentemperatur im Schoner: "" | "avg" | Bereichs-ID
        # Elemente des Bildschirmschoners (Wandpanel und Wanddisplays)
        "sv_date": True, "sv_weather": True, "sv_forecast": True, "sv_pv": True, "sv_mode": True,
        "sv_appl": True, "sv_shade": True, "sv_status": True,
        # Fotos aus einem geteilten iCloud-Album (fotos.py): Link, Wechsel in Sekunden, Beschriftung zeigen
        "photos": "", "photo_sec": 30, "photo_caption": True,
    },
    "shading": {                   # Beschattung: Hinweise nach Vorhersage, Sonnenstand und Ausrichtung
        "enabled": True, "hot": 26,    # heißer Tag ab °C (Vorhersage)
        "facing": {},                  # {cover_id: "N"|"NO"|"O"|"SO"|"S"|"SW"|"W"|"NW"|"-"}, fehlt = aus dem Namen
    },
    "weather_alerts": {            # Wetterwarnungen (weather.py): DWD, Regen + offene Fenster, Sturm + Markise
        "enabled": True,
        "dwd": [],                     # DWD-Warnsensoren; leer = automatisch
        "dwd_min": 2,                  # ab Warnstufe (1 Wetterwarnung, 2 markant, 3 Unwetter, 4 extrem)
        "rain": True,                  # Regen kommt bzw. regnet und Fenster/Türen sind offen
        "rain_min": 60,                # so weit vorausschauen (Minuten)
        "rain_mm": 0.3,                # ab … mm Niederschlag je Stunde
        "rain_sensor": "",             # Regensensor (binary_sensor); leer = automatisch nach Namen
        "wind": True,                  # Sturm und Markise ausgefahren
        "wind_kmh": 50,                # ab … km/h (Böen)
        "awnings": [],                 # Markisen; leer = automatisch (device_class awning oder Name)
    },
    "forecast": {                  # Karte „Vorhersage“ auf der Übersicht: Wetter und Solarprognose
        "enabled": True, "solar": True,
        "solar_today": "", "solar_tomorrow": "",   # leer = automatisch (Forecast.Solar, Solcast)
    },
    "termine": {                   # Müllabfuhr und Termine in Kopfzeile und Bildschirmschoner (Kalender-Entitäten)
        "enabled": True, "header": True, "saver": True,
        "page": True,                  # Seite „Kalender“ (Monat) im Menü
        "days": 7,                     # so viele Tage im Voraus lesen
        "evening": 17,                 # Abfuhr morgen ab dieser Stunde hervorheben
        "cals": {},                    # {calendar_id: "waste"|"event"|"-"}, fehlt = Müllabfuhr, wenn der Name passt
        "colors": {},                  # {calendar_id: "#rrggbb"} Farbe auf der Seite Kalender, fehlt = feste Reihe
        "names": {},                   # {calendar_id: "Anna"} Anzeigename, fehlt = Name der Entität
    },
    "listen": {                    # Einkaufsliste und Pinnwand aus den To-do-Listen (todo.*), Seite „Listen“
        "enabled": True, "page": True,
        "card": True,                  # Karte „Einkauf“ auf der Übersicht
        "header": True, "saver": True, # „Einkauf 3“ in der Kopfzeile, „Einkauf: Milch, Brot“ im Bildschirmschoner
        "lists": {},                   # {todo_id: "shop"|"board"|"list"|"-"}, fehlt = nach Namen (Einkauf, Pinnwand, sonst Liste)
    },
    "essen": {                     # Essensplan (essen.py, modules/essen.js) auf der Seite „Listen“
        "enabled": True,
        "card": True, "saver": True,   # heutiges Gericht auf der Übersicht und im Bildschirmschoner
        "slots": ["abend"],            # geplante Mahlzeiten: frueh, mittag, abend
        "ideas": True,                 # Karte „Neue Ideen“ mit Rezepten aus dem Koch-Wiki (rezeptideen.py)
        "persons": 4,                  # Personen, für die gekocht wird (je Mahlzeit änderbar)
    },
    "musik": {                     # Musik und Medien (musik.py, modules/musik.js): Seite „Musik“, Mini-Player, Kopplungen
        "enabled": True, "page": True,
        "mini": True,                  # Mini-Player in Kopfzeile und Cockpit der Übersicht, solange etwas läuft
        "room": True,                  # Raumkachel/Raumseite: Cover, Zurück und Lautstärke
        "saver": True,                 # Titel und Cover im Bildschirmschoner des Wandpanels
        "players": {},                 # {media_player_id: "musik"|"tv"|"-"}, fehlt = automatisch (Fernseher an der Geräteklasse)
        "favs": [],                    # eigene Favoriten [{n, id, t}] für media_player.play_media (Radio-URL, Playlist …)
        "ma_favs": True,               # Favoriten aus Music Assistant (Sender, Playlists, Alben, Künstler, Titel, Podcasts)
        "ma_user": "",                 # Benutzer in Music Assistant (ab 2.7), dessen Favoriten gelten; leer = der von Home Assistant
        "bell": "leiser",              # beim Klingeln: "leiser" | "pause" | "aus"
        "bell_vol": 10,                # Lautstärke in % beim Klingeln („leiser“)
        "bell_s": 60,                  # so lange (s) bleibt es leiser bzw. pausiert, dann wie vorher
        "pause_modes": [],             # Hausmodi, in denen alle laufenden Player pausieren (z. B. ["abwesend", "urlaub"])
    },
    "durchsage": {                 # Durchsage auf Lautsprechern (durchsage.py, modules/durchsage.js)
        "enabled": True,
        "tts": "",                     # Sprachausgabe (tts.*) für getippten Text; leer = Standard von Home Assistant
        "vol": 40,                     # Lautstärke in %, nur für die Durchsage
        "gong": True,                  # Zweiklang vor jeder Durchsage
        "nacht": True,                 # im Hausmodus „Nacht“ vor dem Senden nachfragen
        "texte": ["Essen ist fertig", "Wir müssen los", "Kommt bitte mal runter"],  # Schnelltexte
    },
    "appliances": {                # Haushaltsgeräte: „läuft“/„fertig“, Energie und Kosten je Durchgang (appliances.py)
        "enabled": True,
        "auto": True,                  # ohne Einträge: Leistungssensoren nach Namen (Waschmaschine, Trockner, Spülmaschine)
        "items": [],                   # [{id, name, kind, power, energy, status, door, remaining, start_w, stop_w, stop_min}]
    },
    "maintenance": {               # Wartungsplaner: wiederkehrende Aufgaben (erledigt-Daten: maintenance.py)
        "enabled": True,
        "lead_days": 14,               # „demnächst“ ab … Tagen vor der Fälligkeit
        "cw300": True,                 # Filter der Lüftung CW300 als feste Aufgabe (wenn erkannt)
        # [{id, title, icon, interval, unit (tage|wochen|monate|jahre), since, note,
        #   mode (zeit|stunden|beides), sensor (Stundenzähler), hours (Intervall in h), since_hours (Zählerstand)}]
        "tasks": [],
    },
    "gewohnheiten": {"enabled": True},  # Automationen aus Gewohnheiten vorschlagen (gewohnheiten.py)
    "wecken": {"rooms": {}},       # Sanft aufwachen je Schlafzimmer (Felder je Raum: ROOM in aufwachen.py)
    "wallbox": {                   # Technik: Karte „Wallbox“ (EVCC u. a.)
        "enabled": True, "area": "", "power": "", "mode": "", "soc": "", "limit": "",
        "energy": "", "connected": "", "charging": "", "range": "",
        "plan": {                      # Ladeplan über evcc (wallbox.py)
            "week_on": False,              # Wochenplan: nächste Abfahrt automatisch in evcc eintragen
            "pause": True,                 # Wochenplan im Hausmodus „Urlaub“ aussetzen
            "remind": True,                # melden, wenn das Auto vor einer geplanten Abfahrt nicht angesteckt ist …
            "remind_at": "20:00",          # … ab dieser Uhrzeit
            "done": True,                  # melden, wenn das Laden fertig ist
            # je Wochentag (Montag zuerst): Abfahrt, Ziel in % (Auto erkannt) bzw. kWh (sonst)
            "week": [{"on": d < 5, "time": "07:00", "soc": 80, "kwh": 20} for d in range(7)],
            # Abfahrten aus dem Kalender (fahrten.py): Termine mit Ort, Beginn − Fahrzeit (Waze) − Puffer
            "cal": {"on": False, "cals": [], "buffer": 10, "min_km": 5, "soc": 80, "kwh": 20},
            # Auto startklar (startklar.py): unter temp °C lead Minuten vor der Abfahrt vorheizen (cars: Name wie in evcc, Entität) oder erinnern
            "heat": {"on": True, "temp": 3, "lead": 20, "cars": [{"name": "", "entity": ""} for _ in range(2)]},
        },
        "mode_names": {},              # {Option des Lademodus: Anzeigename | "-" (ausblenden)}; fehlt = EVCC-Namen bzw. Option
    },
    "doorbell": {                  # Klingel-Overlay im Panel
        "enabled": True,
        "entity": "",                  # leer = automatisch (Ereignis „Klingel“ von UniFi Protect)
        "camera": "",                  # leer = Kamera am selben Gerät
        "lock": "",                    # optional: Türöffner (Schloss, Schalter, Taste, Skript)
        "timeout": 60,                 # Sekunden bis zum automatischen Schließen
        "pulse": 2,                    # Schalter nach … s wieder aus (0 = nur ein)
        "snapshots": True,             # Standbild bei jedem Klingeln für die Zeitleiste merken (7 Tage)
    },
    "setup": {                     # Einrichtungsassistent im Panel
        "done": False,                 # False = Assistent beim ersten Öffnen zeigen (bestehende Installationen: True, siehe store.py)
    },
    "header_style": "kompakt",     # kompakt | chips | satz | leiste
    "overview_style": "auto",      # auto | haus | cockpit | spalten | fokus (nur Kompakt) | grundriss (immer)
}


HOUSE_MODES = ["zuhause", "nacht", "abwesend", "urlaub"]
HOUSE_MODE_NAMES = {"zuhause": "Zuhause", "nacht": "Nacht", "abwesend": "Abwesend", "urlaub": "Urlaub"}
ARM_ACTIONS = ["none", "disarm", "arm_home", "arm_night", "arm_away", "arm_vacation"]
# In welchen Hausmodi die festen Regeln gelten, wenn nichts eingestellt ist
# Feste Warnregeln, deren Sensoren in den Einstellungen wählbar sind (alerts.sensors)
SENSOR_RULES = ("contacts", "window_heating", "safety", "locks", "garage", "battery", "offline", "presence_away",
                "alarm_panel", "mold", "water_flow", "fridge", "frost", "heat", "post")
BUILTIN_MODES: dict[str, list[str]] = {"presence_away": ["abwesend", "urlaub"], "mold": ["zuhause"], "heat": ["zuhause"], "luft": ["zuhause"],
                                      "standort": ["zuhause", "abwesend", "urlaub"]}
ACTION_TYPES = ["knx", "switch", "siren", "tts", "script"]
ACTION_WHEN = ["neu", "eskalation"]
