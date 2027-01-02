import { evaluate as evalAlertRules, FLOW, MOLD, POST, TEMP } from "./mock-alerts.js";

// Nachgebautes hass-Objekt mit Registern, Zuständen und Diensten.
import { beispielbild, beispielhaus } from "./beispielhaus.js";
import { withDefaults } from "./modules/grundlagen.js";
export function makeHass({ big = false, komfort = false, ov = "haus", hs = "kompakt", einrichtung = false, wasser = false, lueftung = false, warnregeln = false, neu = false } = {}) {
  // Start wie auf einem Gerät mit dem bisherigen Design (siehe client_subscribe); ?neu beginnt ohne Merker
  if (!neu && !localStorage.getItem("hv-design")) localStorage.setItem("hv-design", "bisher");
  const states = {}, entities = {}, devices = {}, areas = {}, floors = {};
  let hass_panels_lueftung = false;
  const now = new Date().toISOString();
  const floor = (id, name, level) => (floors[id] = { floor_id: id, name, level, icon: null, aliases: [] });
  const area = (id, name, floor_id, extra = {}) => (areas[id] = { area_id: id, name, floor_id, icon: null, picture: null, labels: [], aliases: [], temperature_entity_id: null, humidity_entity_id: null, ...extra });
  const ent = (eid, state, attrs = {}, area_id = null, reg = {}) => {
    states[eid] = { entity_id: eid, state: String(state), attributes: { friendly_name: eid, ...attrs }, last_changed: now, last_updated: now, context: { id: "x" } };
    entities[eid] = { entity_id: eid, area_id, device_id: null, labels: [], hidden: false, entity_category: null, platform: "demo", ...reg };
  };
  const light = (eid, name, area, on, bri, extra = {}) => ent(eid, on ? "on" : "off", { friendly_name: name, supported_color_modes: bri === null ? ["onoff"] : ["brightness"], brightness: on && bri !== null ? Math.round(bri * 2.55) : null, ...extra }, area);
  const temp = (eid, name, area, v) => ent(eid, v, { friendly_name: name, device_class: "temperature", unit_of_measurement: "°C", state_class: "measurement" }, area);
  const hum = (eid, name, area, v) => ent(eid, v, { friendly_name: name, device_class: "humidity", unit_of_measurement: "%" }, area);
  const win = (eid, name, area, open, dc = "window") => ent(eid, open ? "on" : "off", { friendly_name: name, device_class: dc }, area);
  const cover = (eid, name, area, pos) => ent(eid, pos > 0 ? "open" : "closed", { friendly_name: name, device_class: "shutter", current_position: pos }, area);
  const motion = (eid, name, area, on) => ent(eid, on ? "on" : "off", { friendly_name: name, device_class: "motion" }, area);
  const batt = (eid, name, area, v) => ent(eid, v, { friendly_name: name, device_class: "battery", unit_of_measurement: "%" }, area, { entity_category: "diagnostic" });
  const clim = (eid, name, area, cur, tgt, action) => ent(eid, "heat", { friendly_name: name, current_temperature: cur, temperature: tgt, hvac_action: action, min_temp: 5, max_temp: 30, target_temp_step: 0.5, hvac_modes: ["heat", "off"] }, area);

  if (!big) {
    floor("og", "Obergeschoss", 1); floor("eg", "Erdgeschoss", 0); floor("kg", "Keller", -1); floor("aussen", "Außen", 0);
    area("schlafzimmer", "Schlafzimmer", "og"); area("bad", "Bad", "og"); area("buro", "Büro", "og"); area("gastezimmer", "Gästezimmer", "og");
    area("wohnzimmer", "Wohnzimmer", "eg"); area("kuche", "Küche", "eg"); area("esszimmer", "Esszimmer", "eg"); area("flur", "Flur", "eg"); area("gaste_wc", "Gäste-WC", "eg");
    area("heizungsraum", "Heizungsraum", "kg"); area("hauswirtschaftsraum", "Hauswirtschaftsraum", "kg");
    area("eingang", "Eingang", "aussen"); area("einfahrt", "Einfahrt", "aussen"); area("garten", "Garten", "aussen"); area("terrasse", "Terrasse", "aussen");

    light("light.schlafzimmer_decke", "Schlafzimmer Decke", "schlafzimmer", false, 60);
    light("light.schlafzimmer_nachttisch", "Schlafzimmer Nachttisch", "schlafzimmer", true, 25);
    temp("sensor.schlafzimmer_temperatur", "Schlafzimmer Temperatur", "schlafzimmer", 18.6); hum("sensor.schlafzimmer_feuchte", "Schlafzimmer Luftfeuchte", "schlafzimmer", 52);
    cover("cover.schlafzimmer_rollo", "Schlafzimmer Rollo", "schlafzimmer", 0); win("binary_sensor.schlafzimmer_fenster", "Schlafzimmer Fenster", "schlafzimmer", true);
    batt("sensor.schlafzimmer_fenster_batterie", "Schlafzimmer Fenster Batterie", "schlafzimmer", 12);
    light("light.bad_spiegel", "Bad Spiegel", "bad", false, null); light("light.bad_decke", "Bad Decke", "bad", false, 80);
    temp("sensor.bad_temperatur", "Bad Temperatur", "bad", 22.1); hum("sensor.bad_feuchte", "Bad Luftfeuchte", "bad", 64);
    clim("climate.bad", "Bad Heizkörper", "bad", 22.1, 22.5, "heating");
    ent("fan.bad_lufter", "off", { friendly_name: "Bad Lüfter" }, "bad");
    light("light.buro_schreibtisch", "Büro Schreibtisch", "buro", true, 90); light("light.buro_decke", "Büro Decke", "buro", true, 70);
    temp("sensor.buro_temperatur", "Büro Temperatur", "buro", 21.4); hum("sensor.buro_feuchte", "Büro Luftfeuchte", "buro", 45);
    ent("sensor.buro_co2", 812, { friendly_name: "Büro CO₂", device_class: "carbon_dioxide", unit_of_measurement: "ppm" }, "buro");
    ent("switch.buro_drucker", "off", { friendly_name: "Büro Drucker", device_class: "outlet" }, "buro");
    cover("cover.buro_rollo", "Büro Rollo", "buro", 100); motion("binary_sensor.buro_bewegung", "Büro Bewegung", "buro", true);
    light("light.gastezimmer_decke", "Gästezimmer Decke", "gastezimmer", false, 50); temp("sensor.gastezimmer_temperatur", "Gästezimmer Temperatur", "gastezimmer", 17.2);

    light("light.wohnzimmer_decke", "Wohnzimmer Decke", "wohnzimmer", true, 70);
    light("light.wohnzimmer_stehlampe", "Wohnzimmer Stehlampe", "wohnzimmer", true, 40, { rgb_color: [255, 170, 90] });
    light("light.wohnzimmer_led_streifen", "Wohnzimmer LED-Streifen", "wohnzimmer", false, 30);
    temp("sensor.wohnzimmer_temperatur", "Wohnzimmer Temperatur", "wohnzimmer", 22.4); hum("sensor.wohnzimmer_feuchte", "Wohnzimmer Luftfeuchte", "wohnzimmer", 47);
    clim("climate.wohnzimmer_fbh", "Wohnzimmer Fußbodenheizung", "wohnzimmer", 22.4, 21.5, "idle");
    cover("cover.wohnzimmer_terrassentur", "Wohnzimmer Rollo Terrassentür", "wohnzimmer", 100); cover("cover.wohnzimmer_fenster", "Wohnzimmer Rollo Fenster", "wohnzimmer", 60);
    ent("media_player.wohnzimmer_sonos", "playing", { friendly_name: "Wohnzimmer Sonos", media_title: "Nachtflug", media_artist: "Hörspiel" }, "wohnzimmer");
    ent("media_player.wohnzimmer_tv", "off", { friendly_name: "Wohnzimmer Fernseher", device_class: "tv" }, "wohnzimmer");
    ent("sensor.kamin_temperatur", 68.5, { friendly_name: "Kamin Temperatur", device_class: "temperature", unit_of_measurement: "°C" }, null);
    ent("sensor.kamin_pumpe_drehzahl", 64, { friendly_name: "Kamin Pumpe", unit_of_measurement: "%", icon: "mdi:pump" }, null);
    ent("scene.wohnzimmer_kino", "unknown", { friendly_name: "Wohnzimmer Kino" }, "wohnzimmer");
    ent("scene.wohnzimmer_gemutlich", "unknown", { friendly_name: "Wohnzimmer Gemütlich" }, "wohnzimmer");
    win("binary_sensor.wohnzimmer_terrassentur", "Wohnzimmer Terrassentür", "wohnzimmer", false, "door");
    ent("binary_sensor.wohnzimmer_rauchmelder", "off", { friendly_name: "Wohnzimmer Rauchmelder", device_class: "smoke" }, "wohnzimmer");
    batt("sensor.wohnzimmer_rauchmelder_batterie", "Wohnzimmer Rauchmelder Batterie", "wohnzimmer", 88);
    light("light.kuche_decke", "Küche Decke", "kuche", false, 100); light("light.kuche_arbeitsplatte", "Küche Arbeitsplatte", "kuche", true, null);
    temp("sensor.kuche_temperatur", "Küche Temperatur", "kuche", 21.8); clim("climate.kuche_fbh", "Küche Fußbodenheizung", "kuche", 21.8, 21.0, "idle");
    win("binary_sensor.kuche_fenster", "Küche Fenster", "kuche", false); ent("switch.kuche_kaffeemaschine", "on", { friendly_name: "Küche Kaffeemaschine", device_class: "outlet" }, "kuche");
    batt("sensor.kuche_fenster_batterie", "Küche Fenster Batterie", "kuche", 31);
    light("light.esszimmer_pendel", "Esszimmer Pendelleuchte", "esszimmer", false, 80); temp("sensor.esszimmer_temperatur", "Esszimmer Temperatur", "esszimmer", 21.2);
    cover("cover.esszimmer_rollo", "Esszimmer Rollo", "esszimmer", 100);
    light("light.flur_decke", "Flur Decke", "flur", false, null); motion("binary_sensor.flur_bewegung", "Flur Bewegung", "flur", false);
    states["binary_sensor.flur_bewegung"].last_changed = new Date(Date.now() - 7 * 60000).toISOString();
    light("light.gaste_wc", "Gäste-WC Licht", "gaste_wc", false, null);

    temp("sensor.speicher_oben", "Speicher oben", "heizungsraum", 61.3); temp("sensor.speicher_mitte", "Speicher mitte", "heizungsraum", 48.9);
    temp("sensor.speicher_unten", "Speicher unten", "heizungsraum", 34.2); temp("sensor.fbh_vorlauf", "FBH Vorlauf", "heizungsraum", 31.5);
    ent("sensor.fbh_vorlauf_soll", 32.0, { friendly_name: "FBH Vorlauf Soll", device_class: "temperature", unit_of_measurement: "°C" }, "heizungsraum");
    // Integration „Heizkurve Fußbodenheizung“: Sollwert mit Kurvenpunkten, Mischer-Stellgröße
    ent("sensor.heizkurve_soll_vorlauftemperatur", 27.6, { friendly_name: "Heizkurve Soll-Vorlauftemperatur", device_class: "temperature", unit_of_measurement: "°C",
      outdoor_temperature: 6.8, heating_active: true, slope: 0.3, level: 0, room_temperature: 20, min_flow: 22, max_flow: 40, heating_limit: 16,
      curve: Array.from({ length: 41 }, (_, i) => { const t = i - 20, d = t - 20; return { outdoor: t, flow: Math.round(Math.min(40, Math.max(22, 20 - 0.3 * d * (1.4347 + 0.021 * d + 247.9e-6 * d * d))) * 10) / 10 }; }) }, "heizungsraum");
    ent("sensor.heizkurve_stellgrosse_mischer", 42, { friendly_name: "Heizkurve Stellgröße Mischer", unit_of_measurement: "%", status: "Regelt", feedforward: 30, enabled: true }, "heizungsraum");
    ent("binary_sensor.heizungsraum_wasser", "off", { friendly_name: "Heizungsraum Wassermelder", device_class: "moisture" }, "heizungsraum");
    light("light.heizungsraum", "Heizungsraum Licht", "heizungsraum", false, null);
    ent("switch.waschmaschine", "on", { friendly_name: "Waschmaschine", device_class: "outlet" }, "hauswirtschaftsraum");
    ent("switch.trockner", "off", { friendly_name: "Trockner", device_class: "outlet" }, "hauswirtschaftsraum");
    light("light.hauswirtschaftsraum", "Hauswirtschaftsraum Licht", "hauswirtschaftsraum", false, null);
    temp("sensor.hauswirtschaftsraum_temperatur", "Hauswirtschaftsraum Temperatur", "hauswirtschaftsraum", 16.4);

    ent("camera.g6_entry_package", "idle", { friendly_name: "G6 Entry Paketkamera", access_token: "t" }, "eingang", { device_id: "dev_entry", platform: "unifiprotect" });
    ent("camera.g6_entry", "idle", { friendly_name: "G6 Entry", access_token: "t" }, "eingang", { device_id: "dev_entry", platform: "unifiprotect" });
    ent("event.g6_entry_doorbell", "2026-11-18T08:00:00.000+00:00", { friendly_name: "G6 Entry Klingel", device_class: "doorbell", event_type: "ring", event_types: ["ring"] }, "eingang", { device_id: "dev_entry" });
    ent("lock.haustur", "locked", { friendly_name: "Haustür", supported_features: 1 }, "eingang");
    ent("switch.tueroeffner", "off", { friendly_name: "Türöffner" }, null);
    ent("button.tuer_summer", "unknown", { friendly_name: "Türsummer" }, null);
    light("light.eingang", "Eingang Licht", "eingang", false, null); motion("binary_sensor.eingang_person", "Eingang Person", "eingang", false);
    ent("camera.g6_einfahrt", "idle", { friendly_name: "G6 Einfahrt", access_token: "t" }, "einfahrt", { device_id: "dev_einfahrt", platform: "unifiprotect" });
    cover("cover.garagentor", "Garagentor", "einfahrt", 0); states["cover.garagentor"].attributes.device_class = "garage";
    ent("sensor.evcc_ladeleistung", 7360, { friendly_name: "Wallbox Ladeleistung", device_class: "power", unit_of_measurement: "W" }, "einfahrt");
    // EVCC (Ladepunkt 1) – Entitäten wie bei der EVCC-Integration
    ent("select.evcc_lp1_mode", "pv", { friendly_name: "Wallbox Lademodus", options: ["off", "now", "minpv", "pv"] }, "einfahrt");
    ent("sensor.evcc_lp1_vehicle_soc", 64, { friendly_name: "Auto Ladestand", device_class: "battery", unit_of_measurement: "%" }, "einfahrt");
    ent("number.evcc_lp1_limit_soc", 80, { friendly_name: "Wallbox Ziel-Ladestand", min: 20, max: 100, step: 5, unit_of_measurement: "%" }, "einfahrt");
    ent("sensor.evcc_lp1_session_energy", 12.34, { friendly_name: "Wallbox geladen (Sitzung)", device_class: "energy", unit_of_measurement: "kWh" }, "einfahrt");
    ent("binary_sensor.evcc_lp1_connected", "on", { friendly_name: "Wallbox Fahrzeug angesteckt", device_class: "plug" }, "einfahrt");
    ent("binary_sensor.evcc_lp1_charging", "on", { friendly_name: "Wallbox lädt", device_class: "battery_charging" }, "einfahrt");
    ent("sensor.evcc_lp1_vehicle_range", 312, { friendly_name: "Auto Reichweite", device_class: "distance", unit_of_measurement: "km" }, "einfahrt");
    light("light.garten_wege", "Garten Wegebeleuchtung", "garten", false, null); temp("sensor.aussen_temperatur", "Außentemperatur", "garten", 6.8); hum("sensor.aussen_feuchte", "Außen Luftfeuchte", "garten", 86);
    ent("lawn_mower.luba", "docked", { friendly_name: "Mähroboter" }, "garten");
    light("light.terrasse", "Terrasse Licht", "terrasse", false, 50);

    ent("weather.forecast_home", "partlycloudy", { friendly_name: "Zuhause", temperature: 7, temperature_unit: "°C", humidity: 88, supported_features: 3 });
    ent("person.tobias", "home", { friendly_name: "Tobias" });
    ent("person.zweite_person", "home", { friendly_name: "Zweite Person" });
    ent("sensor.growatt_modbus_pv_power", 3240, { friendly_name: "PV-Leistung", device_class: "power", unit_of_measurement: "W", state_class: "measurement" });
    ent("sensor.growatt_modbus_battery_soc", 78, { friendly_name: "Akku", device_class: "battery", unit_of_measurement: "%" });
    ent("sensor.hausverbrauch_ac", 612, { friendly_name: "Hausverbrauch", device_class: "power", unit_of_measurement: "W", state_class: "measurement" });
    // Bilanz: 3240 PV + 5532 Netz = 612 Haus + 7360 Wallbox + 800 Speicher (lädt)
    ent("sensor.netz_leistung", 5532, { friendly_name: "Netz", device_class: "power", unit_of_measurement: "W", state_class: "measurement" }, null, { device_id: "zaehler" });
    // Stromzähler im Energie-Dashboard (energy/get_prefs): Zähler und Leistung am selben Gerät
    ent("sensor.netz_bezug_gesamt", 12345, { friendly_name: "Netz Bezug", device_class: "energy", unit_of_measurement: "kWh", state_class: "total_increasing" }, null, { device_id: "zaehler" });
    // Wasser- und Gaszähler nur mit ?wasser (Karte „Wasser & Gas“, Regel „Dauerfluss“), Hauptventil dazu
    if (wasser) {
      ent("sensor.wasserzaehler", 812.345, { friendly_name: "Wasserzähler", device_class: "water", unit_of_measurement: "m³", state_class: "total_increasing" });
      ent("sensor.gaszaehler", 4321.5, { friendly_name: "Gaszähler", device_class: "gas", unit_of_measurement: "m³", state_class: "total_increasing" });
      ent("valve.hauptventil", "open", { friendly_name: "Hauptventil", device_class: "water" });
      ent("binary_sensor.wassermelder_keller", "off", { friendly_name: "Wassermelder Keller", device_class: "moisture" }, "flur");
    }
    // Kühlschrank, Fühler mit Label „Haus Frost“ und Briefkasten nur mit ?warnregeln (Regeln Kühlgerät, Frost, Post)
    if (warnregeln) {
      temp("sensor.kuehlschrank_temperatur", "Kühlschrank Temperatur", "kuche", 5);
      ent("sensor.gartenhaus_temperatur", 6, { friendly_name: "Gartenhaus Temperatur", device_class: "temperature", unit_of_measurement: "°C" }, null, { labels: ["haus_frost"] });
      ent("binary_sensor.briefkasten_klappe", "off", { friendly_name: "Briefkasten Klappe", device_class: "opening" }, "eingang");
      ent("binary_sensor.briefkasten_entnahme", "off", { friendly_name: "Briefkasten Entnahme", device_class: "door" }, "eingang");
    }
    // Lüftungsanlage der Integration „Lüftung CW300“ nur mit ?lueftung: zwei Geräte (echte Anlage und Simulation),
    // Erkennung über Plattform und translation_key; die Entitäts-IDs sind absichtlich umbenannt
    if (lueftung) {
      const MODES = ["aus", "abwesend", "normal", "intensiv", "stosslueften", "manuell"];
      devices.cw300 = { id: "cw300", name: "Lüftung", model: "CW300 (baugleich CWL-300 B)", labels: [] };
      devices.cw300sim = { id: "cw300sim", name: "Lüftung Simu", model: "CW300 (baugleich CWL-300 B) – Simulation", labels: [] };
      for (const [dev, p] of [["cw300sim", "simu"], ["cw300", "kwl"]]) {
        const lv = (domain, key, state, attrs = {}) => ent(`${domain}.${p}_${key}`, state, { friendly_name: `Lüftung ${key}`, ...attrs }, null, { device_id: dev, platform: "lueftung_cw300", translation_key: key });
        lv("select", "modus", "normal", { options: MODES });
        lv("sensor", "stellwert", 30, { unit_of_measurement: "%" });
        lv("sensor", "temperatur_aussenluft", 4.5, { device_class: "temperature", unit_of_measurement: "°C" });
        lv("sensor", "temperatur_abluft", 21.8, { device_class: "temperature", unit_of_measurement: "°C" });
        lv("sensor", "filter_laufzeit", 1840.4, { unit_of_measurement: "h" });
        lv("number", "filter_wechselintervall", 2000, { unit_of_measurement: "h", min: 500, max: 10000, step: 100 });
        lv("binary_sensor", "abluftlufter_lauft", "on", { device_class: "running" });
        lv("binary_sensor", "storung_abluftlufter", "off", { device_class: "problem" });
        lv("binary_sensor", "filter_wechseln", "off", { device_class: "problem" });
        lv("switch", "bypass_offnen", "off");
        lv("switch", "bypass_automatik", "on");
        lv("button", "filter_zurucksetzen", "unknown");
        lv("button", "stossluften", "unknown");
        lv("sensor", "stossluften_ende", "unknown", { device_class: "timestamp" });
      }
      hass_panels_lueftung = true;
      // Integration „Solarthermie“ (Menüpunkt „Heizung“): Statussensor mit den Quell-Entitäten der Anlage; eigene Entitäten
      // über Plattform und translation_key erkannt, Speicher und Vorlauf sind die Sensoren des Heizungsraums
      devices.solarthermie = { id: "solarthermie", name: "Solarthermie", model: "Resol", labels: [] };
      const stE = (eid, state, attrs, key) => ent(eid, state, attrs, null, { device_id: "solarthermie", platform: "solarthermie", translation_key: key });
      stE("sensor.solarthermie_status", "charging", { friendly_name: "Solarthermie Status", options: ["idle", "charging"],
        anlage_entities: { collector: "sensor.kollektor", tank_top: "sensor.speicher_oben", tank_middle: "sensor.speicher_mitte", tank_bottom: "sensor.speicher_unten", heating_flow_temp: "sensor.fbh_vorlauf" } }, "status");
      stE("sensor.solarthermie_solarleistung", 2.4, { friendly_name: "Solarthermie Solarleistung", device_class: "power", unit_of_measurement: "kW" }, "solar_power");
      stE("binary_sensor.solarthermie_storung", "off", { friendly_name: "Solarthermie Störung", device_class: "problem" }, "problem");
      stE("binary_sensor.solarthermie_kamin", "off", { friendly_name: "Solarthermie Kamin", device_class: "running" }, "fireplace");
      stE("sensor.solarthermie_soll_vorlauftemperatur", 32.4, { friendly_name: "Solarthermie Soll-Vorlauftemperatur", device_class: "temperature", unit_of_measurement: "°C" }, "flow_target");
    }
    ent("sensor.growatt_modbus_battery_power", 800, { friendly_name: "Akku Leistung", device_class: "power", unit_of_measurement: "W", state_class: "measurement" });
    // Dynamischer Strompreis wie Nordpool: Stundenpreise heute und morgen (günstig nachts und mittags 12–15 Uhr)
    {
      const P = [27, 25, 22, 21, 21, 23, 29, 34, 33, 30, 26, 22, 18, 16, 17, 21, 27, 35, 38, 36, 32, 30, 29, 28].map((c) => c / 100);
      const d0 = new Date(); d0.setHours(0, 0, 0, 0);
      const raw = (day, add) => P.map((v, i) => { const s = new Date(d0); s.setDate(s.getDate() + day); s.setHours(i); const e = new Date(s); e.setHours(i + 1); return { start: s.toISOString(), end: e.toISOString(), value: Math.round((v + add) * 1000) / 1000 }; });
      ent("sensor.nordpool_kwh_de_eur", P[new Date().getHours()], { friendly_name: "Strompreis", unit_of_measurement: "EUR/kWh", state_class: "measurement",
        today: P, tomorrow: P.map((v) => Math.round((v + 0.01) * 1000) / 1000), raw_today: raw(0, 0), raw_tomorrow: raw(1, 0.01), tomorrow_valid: true });
    }
    ent("light.keller_flur", "unavailable", { friendly_name: "Keller Flur Licht" }, "hauswirtschaftsraum");
    ent("switch.gartenpumpe", "unavailable", { friendly_name: "Gartenpumpe" }, "garten");
    ent("sensor.debug_noise", 1, { friendly_name: "Rauschen" }, "wohnzimmer", { labels: ["no_dboard"] });
  } else {
    // Messaufbau: 4 Etagen × 6 Räume, je Raum 6 Lichter, 2 Rollos, Klima, Kontakte, Sensoren ≈ 450 Entitäten + 300 fremde
    for (let f = 0; f < 4; f++) floor(`f${f}`, ["Obergeschoss", "Erdgeschoss", "Keller", "Außen"][f], [1, 0, -1, 0][f]);
    for (let f = 0; f < 4; f++) for (let r = 0; r < 6; r++) {
      const a = `a${f}_${r}`; area(a, `Raum ${f}-${r}`, `f${f}`);
      for (let i = 0; i < 6; i++) light(`light.${a}_${i}`, `L ${i}`, a, i % 3 === 0, 50);
      for (let i = 0; i < 2; i++) cover(`cover.${a}_${i}`, `R ${i}`, a, 50);
      clim(`climate.${a}`, `K`, a, 21, 21.5, "idle"); temp(`sensor.${a}_t`, "T", a, 21); hum(`sensor.${a}_h`, "H", a, 50);
      win(`binary_sensor.${a}_w`, "F", a, false); motion(`binary_sensor.${a}_m`, "B", a, false); batt(`sensor.${a}_b`, "Bat", a, 80);
    }
    // Energie wie im kleinen Haus (für die Messung der Energie-Seite)
    for (const [e, v] of [["sensor.growatt_modbus_pv_power", 3240], ["sensor.hausverbrauch_ac", 612], ["sensor.netz_leistung", -1828], ["sensor.growatt_modbus_battery_power", 800]])
      ent(e, v, { friendly_name: e, device_class: "power", unit_of_measurement: "W", state_class: "measurement" });
    ent("sensor.growatt_modbus_battery_soc", 78, { friendly_name: "Akku", device_class: "battery", unit_of_measurement: "%" });
    for (let i = 0; i < 300; i++) ent(`sensor.fremd_${i}`, i, { friendly_name: `Fremd ${i}`, unit_of_measurement: "W", device_class: "power" });
  }

  let layout = {
    density: komfort ? "komfort" : "kompakt",
    overview_style: ov,
    header_style: hs,
    pins: { wohnzimmer: ["sensor.kamin_temperatur", "sensor.kamin_pumpe_drehzahl"], heizungsraum: ["sensor.fbh_vorlauf_soll"], einfahrt: ["sensor.evcc_ladeleistung"] },
    favorites: ["scene.wohnzimmer_gemutlich", "sensor.kamin_temperatur", "lock.haustur", "switch.waschmaschine"],
    header: { pv: "sensor.growatt_modbus_pv_power", battery: "sensor.growatt_modbus_battery_soc", power: "sensor.hausverbrauch_ac", grid: "sensor.netz_leistung" },
  };
  // ?einrichtung: frische Installation – Assistent startet, Energie-Felder leer (automatisch erkannt)
  if (einrichtung) { layout.setup = { done: false }; layout.header = { pv: "", battery: "", power: "", grid: "" }; }
  const listeners = [];
  const DE = { on: "An", off: "Aus", home: "Zuhause", not_home: "Unterwegs", unavailable: "Nicht verfügbar", unknown: "Unbekannt", locked: "Verriegelt", unlocked: "Entriegelt", docked: "Angedockt", idle: "Bereit" };
  const fmt = (st) => {
    const c = st.attributes.device_class, s = st.state;
    if (st.entity_id.startsWith("binary_sensor.")) {
      if (["door", "window", "opening", "garage_door"].includes(c)) return s === "on" ? "Offen" : "Geschlossen";
      if (c === "motion") return s === "on" ? "Bewegung" : "Keine Bewegung";
      if (["smoke", "moisture", "gas"].includes(c)) return s === "on" ? "Erkannt" : "Normal";
    }
    const v = parseFloat(s), u = st.attributes.unit_of_measurement;
    if (Number.isFinite(v) && u) return `${new Intl.NumberFormat("de-DE", { maximumFractionDigits: 1 }).format(v)} ${u}`;
    return DE[s] || s;
  };
  const hass = {
    states, entities, devices, areas, floors,
    panels: {
      "solar-visualisierung": { component_name: "custom", url_path: "solar-visualisierung", title: "Solar", icon: "mdi:solar-power-variant",
        config: { theme: "", _panel_custom: { name: "solar-test-panel", module_url: "./test-panels.js", embed_iframe: false } } },
      "protect": { component_name: "custom", url_path: "protect", title: "Kameras", icon: "mdi:cctv",
        config: { _panel_custom: { name: "protect-test-panel", module_url: "./test-panels.js", embed_iframe: false } } },
      "lovelace": { component_name: "lovelace", url_path: "lovelace", title: "Übersicht", config: { mode: "storage" } },
      "dashboard-import": { component_name: "lovelace", url_path: "dashboard-import", title: "Kamera", config: { mode: "storage" } },
      "hausframe": { component_name: "iframe", url_path: "hausframe", title: "Rahmen", config: { url: "/fake-ha.html" } },
      "map": { component_name: "map", url_path: "map", title: "Karte", config: null },
      // Solarthermie (nur Menüeintrag geprüft) zusammen mit der Lüftung
      ...(hass_panels_lueftung ? { "solarthermie": { component_name: "custom", url_path: "solarthermie", title: "Heizung", icon: "mdi:heating-coil",
        config: { _panel_custom: { name: "solar-test-panel", module_url: "./test-panels.js", embed_iframe: false } } } } : {}),
      ...(hass_panels_lueftung ? { "lueftung-cw300": { component_name: "custom", url_path: "lueftung-cw300", title: "Lüftung", icon: "mdi:hvac",
        config: { _panel_custom: { name: "lueftung-test-panel", module_url: "./test-panels.js", embed_iframe: false } } } } : {}),
    },
    config: { latitude: 50.1, longitude: 8.7, time_zone: "Europe/Berlin", unit_system: { temperature: "°C" } },
    user: { is_admin: true, name: "Tobias" }, userData: {}, systemData: {}, language: "de", themes: { darkMode: true, themes: {} },
    formatEntityState: fmt,
    // svcMode (Tests): "fail" = Dienst meldet Fehler, "ignore" = Gerät reagiert nicht (Zustand bleibt)
    callService: async (d, svc, data) => {
      api.log.push([d, svc, data]);
      if (api.svcMode === "fail") throw new Error("Gerät nicht erreichbar");
      if (api.svcMode !== "ignore") api.applyService(d, svc, data);
    },
    connected: true,
    // Grundriss (wie grundriss.py): Hochladen gibt Namen und Größe zurück, Abruf liefert das Bild
    fetchWithAuth: async (url, opts = {}) => {
      const method = opts.method || "GET";
      api.log.push(["fetch", method, url]);
      api.gpFiles = api.gpFiles || {};
      if (method === "POST" && String(url).endsWith("/durchsage")) { api.dsWav = new Uint8Array(await opts.body.arrayBuffer()); return new Response(JSON.stringify({ clip: "aufnahme.wav" }), { status: 200 }); }
      const up = String(url).match(/\/grundriss_upload\/([^/?]+)$/);
      if (method === "POST" && up) {
        const body = opts.body, txt = await body.text();
        const svg = txt.includes("<svg"), vb = txt.match(/viewBox="[-\d.]+ [-\d.]+ ([\d.]+) ([\d.]+)"/);
        const n = Object.keys(api.gpFiles).length;
        const name = `${decodeURIComponent(up[1])}-${String(n).padStart(12, "0")}.${svg ? "svg" : "png"}`;
        api.gpFiles[name] = new Blob([txt], { type: svg ? "image/svg+xml" : "image/png" });
        const w = vb ? Math.round(Number(vb[1])) : 1200, hh = vb ? Math.round(Number(vb[2])) : 800;
        return new Response(JSON.stringify({ name, w, h: hh }), { status: 200, headers: { "Content-Type": "application/json" } });
      }
      // Hauspaket (wie hauspaket.py) mit einem erfundenen Beispielhaus; ein Upload mit dem Inhalt „kaputt“ wird abgelehnt
      if (method === "POST" && String(url).endsWith("/hauspaket_upload")) {
        const kaputt = (await opts.body.text()) === "kaputt";
        if (!kaputt) api.hpId = "0123456789ab";
        return new Response(JSON.stringify(kaputt ? { message: "In der ZIP fehlt haus.json" } : { id: api.hpId, haus: beispielhaus }), { status: kaputt ? 400 : 200 });
      }
      const hp = String(url).match(/\/hauspaket\/([0-9a-f]{12})(?:\/([^/?]+))?$/);
      if (hp && hp[1] === api.hpId) return hp[2] ? new Response(new Blob([beispielbild(hp[2])], { type: "image/svg+xml" })) : new Response(JSON.stringify(beispielhaus));
      // Hausfotos (wie hausbau.py)
      if (method === "POST" && String(url).endsWith("/hausfoto_upload")) {
        const b = await createImageBitmap(opts.body), name = `foto-${String(Object.keys(api.gpFiles).length).padStart(12, "0")}.jpg`;
        api.gpFiles[name] = opts.body;
        return new Response(JSON.stringify({ name, w: b.width, h: b.height }), { status: 200 });
      }
      const get = String(url).match(/\/(?:grundriss|hausfoto)\/([^/?]+)$/);
      if (get && api.gpFiles[decodeURIComponent(get[1])]) return new Response(api.gpFiles[decodeURIComponent(get[1])], { status: 200 });
      return new Response("", { status: 404 });
    },
    // Kalender-API: GET calendars/<entity>?start=…&end=… → Termine aus api.calEvents (Tests setzen sie)
    callApi: async (method, path, data) => {
      api.log.push(["api", method, path]);
      const m = String(path).match(/^calendars\/([^?]+)\?/);
      if (method === "GET" && m) {
        if (api.calFail) throw new Error("Kalender nicht erreichbar");
        return api.calEvents[decodeURIComponent(m[1])] || [];
      }
      // Automation anlegen (Konfigurations-API von Home Assistant): Zustand erscheint wie nach dem Neuladen
      const ac = String(path).match(/^config\/automation\/config\/(.+)$/);
      if (method === "POST" && ac) {
        if (!hass.user.is_admin) throw new Error("Unauthorized");
        api.autoCreated = [...(api.autoCreated || []), data];
        const slug = String(data.alias).toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "") || "neu";
        api.set(`automation.${slug}`, "on", { friendly_name: data.alias, id: ac[1], last_triggered: null, mode: data.mode });
        return { result: "ok" };
      }
      throw new Error(`unbekannt: ${method} ${path}`);
    },
    callWS: async (msg) => {
      // Hausbaukasten: Auswertung der Fotos, Antwort setzen die Tests in api.hausKi
      if (msg.type === "haus_visualisierung/hausbau_ki") {
        api.log.push(["ws", "hausbau_ki", msg]);
        if (!api.hausKi) throw new Error("Dienst nicht erreichbar");
        return structuredClone(api.hausKi);
      }
      // Protect Visualisierung: Kameras und Erkennungen (nur mit installiertem Panel)
      if (msg.type === "protect_visualisierung/info") {
        api.log.push(["ws", "protect_info"]);
        return { version: "0.7.0", cameras: [{ id: "c_entry", name: "G6 Entry", entity: "camera.g6_entry" }, { id: "c_einfahrt", name: "G6 Einfahrt", entity: "camera.g6_einfahrt" }] };
      }
      if (msg.type === "protect_visualisierung/events") {
        api.log.push(["ws", "protect_events", msg]);
        const t = Date.now();
        return { events: [{ id: "e1", kinds: ["person"], camera_id: "c_entry", start: t - 600000, thumb: "" }, { id: "e2", kinds: ["vehicle"], camera_id: "c_einfahrt", start: t - 3600000, thumb: "" }], truncated: false, errors: [] };
      }
      // Energie-Überwachung (energiewacht.py): Grundlast der letzten 30 Nächte, Stromfresser, PV-Ertrag gegen Prognose
      if (msg.type.endsWith("/energie_wacht")) {
        api.log.push(["ws", "energie_wacht"]);
        if (/[?&]ewleer\b/.test(location.search)) return { base: { nights: [] }, top: { src: "" }, pv: { actual: null } };
        const d0 = new Date(); d0.setHours(12, 0, 0, 0);
        const nights = Array.from({ length: 30 }, (_, i) => ({ d: new Date(d0.getTime() - (29 - i) * 86400000).toLocaleDateString("sv-SE"), w: i >= 27 ? 310 : 200 + (i % 4) * 5 }));
        return {
          base: { nights, src: "Energie-Dashboard", from: 0, to: 5, recent: 310, ref: 207.5 },
          top: { src: "Energie-Dashboard", today: [{ eid: "sensor.waschmaschine_energie", name: "Waschmaschine", kwh: 1.42 }, { eid: "sensor.trockner_energie", name: "Trockner", kwh: 0.9 }],
            yesterday: [{ eid: "sensor.geschirrspueler_energie", name: "Geschirrspüler", kwh: 1.1 }], sum_today: 2.32, sum_yesterday: 1.1 },
          pv: { actual: 3.1, expected: 8.4, day: 11.2, src: "Energie-Dashboard", low: true },
          ertrag: api.ertrag || { today: null, tomorrow: null },
        };
      }
      // Warmwasser-Reichweite und Kamin-Hinweis (warmwasser.py)
      if (msg.type.endsWith("/warmwasser")) {
        api.log.push(["ws", "warmwasser"]);
        return api.warmwasser || { showers: 3, more: false, gas: 50, top: null, hint: { state: "kamin", title: "Kamin lohnt sich heute", text: "Bis morgen Abend fehlen etwa 25 kWh, sonst wird nachgeheizt." } };
      }
      // Heizungs-Analyse (heizanalyse.py): Kennzahlen je Raum und Empfehlungen
      if (msg.type.endsWith("/heiz_analyse")) {
        api.log.push(["ws", "heiz_analyse", msg]);
        if (/[?&]haleer\b/.test(location.search)) return { rooms: [], recs: [], outdoor: "sensor.aussen", days: 2, pause: [22, 5], min_days: 5, heat_limit: 15, house: { buckets: {}, labels: [] } };
        const S = (n, dev, cool, rec, b) => ({ n, dev, cool, rec, reached: rec === null ? 0.2 : 1, buckets: b, rec_buckets: {} });
        return {
          outdoor: "sensor.aussentemperatur", days: 21, pause: [22, 5], min_days: 5, heat_limit: 15, settle: 4, curve: { slope: 0.6, level: 0 },
          house: { buckets: { 0: -0.9, 1: -0.4, 2: 0.1 }, labels: ["unter 0 °C", "0 bis 5 °C", "5 bis 10 °C", "über 10 °C"] },
          rooms: [{ area: "wohnzimmer", name: "Wohnzimmer", eid: "sensor.wohnzimmer_temperatur", soll: 21.5, s: S(21, -0.2, 1.1, 2, { 0: -0.6, 2: 0.2 }) },
            { area: "kinderzimmer", name: "Kinderzimmer", eid: "sensor.kinderzimmer_temperatur", soll: null, s: S(21, -1.4, 1.6, null, { 0: -2.1, 2: -0.5 }) }],
          recs: [{ key: "kurve", icon: "mdi:chart-bell-curve-cumulative", title: "Heizkurve steiler stellen", text: "Bei unter 0 °C im Schnitt −0,9 K, bei 5 bis 10 °C +0,1 K: Steilheit von 0,6 auf 0,7, dann einige Tage beobachten." },
            { key: "abgleich", icon: "mdi:valve", title: "Heizkreise abgleichen", text: "Am Heizkreisverteiler mehr Durchfluss: Kinderzimmer (−0,9 K) gegenüber dem Hausmittel." }],
        };
      }
      if (msg.type === "energy/get_prefs") { api.log.push(["ws", "energy_prefs"]); return api.prefs || { energy_sources: [{ type: "grid", flow_from: [{ stat_energy_from: "sensor.netz_bezug_gesamt" }], flow_to: [] }], device_consumption: [] }; }
      // Standard-Dashboard: Home Assistant speichert es je Benutzer bzw. für alle (Schlüssel „core“)
      if (msg.type === "frontend/set_user_data" || msg.type === "frontend/set_system_data") {
        api.log.push(["ws", msg.type, msg]);
        if (msg.type.endsWith("system_data") && !hass.user.is_admin) { const e = new Error("Unauthorized"); e.code = "unauthorized"; throw e; }
        return null;
      }
      if (msg.type.endsWith("/alarm_action")) { api.log.push(["ws", "alarm_action", msg]); return api.alarmAction(msg); }
      if (msg.type.endsWith("/set_mode")) {
        api.log.push(["ws", "set_mode", msg]);
        const prev = (api.alarmSnap.mode || {}).mode || "zuhause";
        api.alarmSnap.mode = { ...(api.alarmSnap.mode || {}), mode: msg.mode, since: Date.now() / 1000, by: "Tobias" };
        api.alarmSnap.log = [...api.alarmSnap.log, { ts: Date.now() / 1000, type: "modus", key: "modus", title: `Hausmodus: ${msg.mode[0].toUpperCase()}${msg.mode.slice(1)}`, level: "info", user: "Tobias", mode: msg.mode, previous: prev }];
        api.alarmPush();
        return api.alarmSnap.mode;
      }
      if (msg.type.endsWith("/anlage")) {
        // wie alarmanlage.py: Fehler bei offenen Sensoren (api.anlageOpen), sonst Zustand der Anlage umstellen
        api.log.push(["ws", "anlage", msg]);
        const eid = msg.entity_id || Object.keys(hass.states).find((e) => e.startsWith("alarm_control_panel."));
        const open = api.anlageOpen || [];
        if (msg.action.startsWith("arm_") && open.length && !msg.force) {
          const names = open.map((e) => (hass.states[e] && hass.states[e].attributes.friendly_name) || e);
          return { ok: false, reason: "open_sensors", sensors: open, names, text: `${names.join(", ")} offen` };
        }
        if (msg.action === "disarm") api.set(eid, "disarmed", { changed_by: "Tobias" });
        else if (msg.action === "sofort") api.set(eid, `armed_${(hass.states[eid].attributes.arm_mode || "armed_away").replace("armed_", "")}`, { delay: 0 });
        else if (api.anlageDelay) api.set(eid, "arming", { arm_mode: msg.action.replace("arm_", "armed_"), next_state: msg.action.replace("arm_", "armed_"), delay: api.anlageDelay, bypassed_sensors: msg.force ? open : null });
        else api.set(eid, msg.action.replace("arm_", "armed_"), { arm_mode: msg.action.replace("arm_", "armed_"), changed_by: "Tobias", bypassed_sensors: msg.force ? open : null });
        return { ok: true };
      }
      if (msg.type.endsWith("/action_test")) {
        api.log.push(["ws", "action_test", msg]);
        const A = msg.action || {};
        if (A.type === "knx" && !A.address) { const e = new Error("Aktion unvollständig (Entität, Gruppenadresse oder TTS-Dienst fehlt)"); e.code = "invalid"; throw e; }
        return { calls: A.type === "knx" ? [{ domain: "knx", service: "send", data: { address: A.address, payload: A.payload } }] : [{ domain: "script", service: "turn_on", data: {} }] };
      }
      if (msg.type.endsWith("/post_clear")) {
        // wie das Backend: „Post ist da“ zurücksetzen
        api.log.push(["ws", "post_clear", msg]);
        const ok = !!POST.since;
        POST.since = 0; POST.by = "";
        api.alarmSync();
        return { ok };
      }
      if (msg.type.endsWith("/appliance_ack")) {
        // wie das Backend: Gerät „fertig“ → „aus“
        api.log.push(["ws", "appliance_ack", msg]);
        const st = hass.states["sensor.haus_geraete"], l = (st && st.attributes.geraete) || [];
        if (!l.some((a) => a.id === msg.appliance && a.state === "fertig")) { const e = new Error("Gerät ist nicht fertig"); e.code = "not_found"; throw e; }
        const geraete = l.map((a) => (a.id === msg.appliance ? { ...a, state: "aus", since: Date.now() / 1000 } : a));
        api.set("sensor.haus_geraete", String(geraete.filter((a) => a.state === "fertig").length), { geraete });
        return { ok: true };
      }
      if (msg.type.endsWith("/alarm_code")) { api.log.push(["ws", "alarm_code", msg]); api.alarmSnap.mode = { ...(api.alarmSnap.mode || {}), code: !!msg.code }; api.alarmPush(); return { code: !!msg.code }; }
      if (msg.type.endsWith("/alarm_log")) { api.log.push(["ws", "alarm_log", msg]); return { log: api.alarmSnap.log.filter((e) => e.ts >= Date.now() / 1000 - msg.days * 86400), stats: api.alarmStats || [] }; }
      if (msg.type.endsWith("/presence_sim")) { api.log.push(["ws", "presence_sim", {}]); return api.simInfo || { active: true, source: "2026-11-16", note: "", planned: 2, next: [{ ts: Date.now() / 1000 + 3600, entity: "light.flur_decke", name: "Flur Decke", action: "an" }, { ts: Date.now() / 1000 + 7200, entity: "cover.buro_rollo", name: "Büro Rollo", action: "zu" }], log: [{ ts: Date.now() / 1000 - 600, type: "start", text: "Simulation gestartet (Hausmodus Urlaub)" }, { ts: Date.now() / 1000 - 300, type: "schalten", text: "Wohnzimmer Decke an", entity: "light.wohnzimmer_decke" }] }; }
      // Fotos (wie fotos.py): Liste aus dem geteilten iCloud-Album, hier SVG-Platzhalter quer und hoch
      if (msg.type.endsWith("/fotos_refresh")) { api.log.push(["ws", "fotos_refresh", {}]); return { count: 2, updated: Date.now() / 1000, error: "", busy: false }; }
      if (msg.type.endsWith("/fotos")) {
        const svg = (w, h, c) => `data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><rect width="100%" height="100%" fill="${c}"/></svg>`)}`;
        const photos = api.fotos !== undefined ? api.fotos : [
          { url: svg(1600, 1000, "#c86"), w: 1600, h: 1000, caption: "Urlaub", place: "Toskana, Italien", date: "2026-10-12T10:00:00Z" },
          { url: svg(1000, 1500, "#68c"), w: 1000, h: 1500, caption: "", date: "2026-09-01T10:00:00Z" }];
        return { count: photos.length, updated: photos.length ? Date.now() / 1000 - 600 : 0, error: "", busy: false, photos };
      }
      if (msg.type.endsWith("/push_info")) return { services: ["mobile_app_iphone_tobias", "mobile_app_pixel", "persistent_notification"], targets: ["mobile_app_iphone_tobias"], active: [],
        persons: [{ id: "tobias", entity_id: "person.tobias", name: "Tobias", auto: ["mobile_app_iphone_tobias"], phones: ["mobile_app_iphone_tobias"], enabled: true, quiet: false, home: true },
          { id: "zweite_person", entity_id: "person.zweite_person", name: "Zweite Person", auto: [], phones: [], enabled: true, quiet: true, home: true }],
        extra: (layout.push && layout.push.targets || []).filter((t) => t !== "mobile_app_iphone_tobias") };
      if (msg.type.endsWith("/push_test")) { api.log.push(["ws", "push_test", {}]); return { targets: ["mobile_app_iphone_tobias", ...((layout.push && layout.push.extra) || [])] }; }
      // PIN (wie websocket.py): gespeichert wird im Backend; hier im Klartext im Testzustand
      if (msg.type.endsWith("/pin_set")) {
        api.log.push(["ws", "pin_set", msg]);
        if (msg.pin && !/^\d{4,8}$/.test(msg.pin)) { const e = new Error("Die PIN braucht 4 bis 8 Ziffern"); e.code = "invalid"; throw e; }
        api.pin = msg.pin; api.alarmSnap.mode = { ...(api.alarmSnap.mode || {}), pin: !!msg.pin }; api.alarmPush();
        return { pin: !!msg.pin };
      }
      if (msg.type.endsWith("/pin_check")) {
        api.log.push(["ws", "pin_check", msg]);
        if (!api.pin) return { ok: true, pin: false };
        if (msg.pin === api.pin) { api.pinFails = 0; return { ok: true }; }
        api.pinFails = (api.pinFails || 0) + 1;
        return { ok: false, wait: api.pinFails >= 5 ? 60 : 0 };
      }
      // Sicherungen (wie backup.py, vereinfacht)
      if (msg.type.endsWith("/backup_list")) { api.log.push(["ws", "backup_list", {}]); return { items: api.bkList() }; }
      if (msg.type.endsWith("/backup_create")) { api.log.push(["ws", "backup_create", {}]); const it = api.bkAdd("manuell"); return { id: it.id, items: api.bkList() }; }
      if (msg.type.endsWith("/backup_delete")) { api.log.push(["ws", "backup_delete", msg]); api.backups = api.backups.filter((b) => b.id !== msg.backup); return { items: api.bkList() }; }
      if (msg.type.endsWith("/backup_get") || msg.type.endsWith("/export")) {
        api.log.push(["ws", msg.type.split("/")[1], msg]);
        const b = msg.backup ? api.backups.find((x) => x.id === msg.backup) : { ts: Date.now() / 1000, layout };
        if (!b) { const e = new Error("Sicherung nicht gefunden"); e.code = "not_found"; throw e; }
        return { format: "haus_visualisierung", schema: 1, version: "test", created: new Date(b.ts * 1000).toISOString(), layout: b.layout, maintenance: api.maint };
      }
      if (msg.type.endsWith("/backup_restore")) {
        api.log.push(["ws", "backup_restore", msg]);
        const src = msg.backup ? api.backups.find((x) => x.id === msg.backup) : msg.data && msg.data.format === "haus_visualisierung" ? msg.data : null;
        if (!src) { const e = new Error("Keine Sicherung der Haus Visualisierung"); e.code = "invalid"; throw e; }
        api.bkAdd(msg.backup ? "wiederherstellen" : "import");
        layout = structuredClone(src.layout);
        if (api.layoutCb) setTimeout(() => api.layoutCb({ layout }), 0);
        return { layout, items: api.bkList() };
      }
      if (msg.type.endsWith("/standort")) { api.log.push(["ws", "standort", msg]); return { asked: ["Tobias"], skipped: [] }; }
      // Neue Ideen (rezeptideen.py): zwölf erfundene Rezepte je Auswahl, „neu“ liefert andere; api.ideenFehler simuliert einen Ausfall
      if (msg.type.endsWith("/rezeptideen")) {
        api.log.push(["ws", "rezeptideen", msg]);
        if (api.ideenFehler) throw { code: "unavailable", message: "Koch-Wiki nicht erreichbar" };
        api.ideenRunde = (api.ideenRunde || 0) + (msg.neu ? 1 : 0);
        return { items: Array.from({ length: 12 }, (_, i) => { const n = api.ideenRunde * 12 + i + 1, veg = msg.filter === "vegetarisch" || i % 3 === 1; return { name: `${veg ? "Gemüsepfanne" : "Nudelauflauf mit Hähnchen und Lauch"} ${n}`, url: `https://www.kochwiki.org/wiki/Gericht_${n}`, bild: "", portions: 2, min: 20 + i * 15, level: "leicht", veg, kids: false,
          ings: ["250 g Nudeln", "1 Zwiebel", "2–3 EL Öl", "Salz <b>"] }; }) };
      }
      if (msg.type.endsWith("/tagesrezepte")) { api.log.push(["ws", "tagesrezepte", msg]); return { items: api.tagesrezepte || [] }; }
      // Rezept per Link (rezeptlink.py); api.linkFehler simuliert eine Seite, die den Abruf nicht erlaubt
      if (msg.type.endsWith("/rezept_link")) {
        api.log.push(["ws", "rezept_link", msg]);
        if (api.linkFehler) throw { code: "unavailable", message: "Die Seite erlaubt den Abruf nicht (403). Zutaten bitte dort kopieren und hier einfügen." };
        return { name: "Linsensuppe <b>", portions: 3, ings: ["300 g Linsen", "2 Zwiebeln", "Salz"] };
      }
      // Essensplan (essen.py): Gerichte und Plan, jede Änderung geht ans Abo
      if (msg.type.endsWith("/essen")) {
        api.log.push(["ws", "essen", msg]);
        const E = api.essen, alt = ((E.plan[msg.day] || {})[msg.slot]) || {};
        const ohne = ({ done, ...x }) => JSON.stringify(x);
        let did = msg.dish_id;
        if (msg.action === "set") {
          E.plan[msg.day] = { ...(E.plan[msg.day] || {}) };
          if (msg.entry) E.plan[msg.day][msg.slot] = { ...msg.entry, ...(alt.done && ohne(alt) === ohne(msg.entry) ? { done: true } : {}) }; else delete E.plan[msg.day][msg.slot];
        } else if (msg.action === "done") msg.items.forEach(([d, s]) => { E.plan[d][s].done = true; });
        else if (msg.action === "dish_save") { did = did || (0x10000000 + Object.keys(E.dishes).length).toString(16); E.dishes[did] = msg.dish; }
        else { Object.values(E.plan).forEach((t) => Object.values(t).forEach((e) => { if (e.dish === did) { delete e.dish; e.text = E.dishes[did].name; } })); delete E.dishes[did]; }
        api.essenCbs.forEach((cb) => cb(structuredClone(E)));
        return { ok: true, ...(msg.action === "dish_save" ? { dish_id: did } : {}) };
      }
      if (msg.type.endsWith("/wecken")) { api.log.push(["ws", "wecken", msg]); return { ok: true }; }
      if (msg.type.endsWith("/wallbox_monate")) return msg.jahr ? { jahr: api.ladeJahr || null, cur: "€" } : { monate: api.ladeMonate || [], cur: "€" };
      if (msg.type.endsWith("/wallbox")) { api.log.push(["ws", "wallbox", msg]); return { ok: true }; }
      if (msg.type.endsWith("/sauger")) { api.log.push(["ws", "sauger", msg]); return { ok: true }; }
      if (msg.type.endsWith("/verkehr_refresh")) { api.log.push(["ws", "verkehr_refresh", msg]); return { ok: true }; }
      if (msg.type.endsWith("/scene_test")) { api.log.push(["ws", "scene_test", msg]); return { calls: Object.keys(msg.ents || {}).length }; }
      if (msg.type.endsWith("/save")) {
        if (msg.changes) {
          // wie store.async_patch: Pfade über Objekt-Schlüssel, Listen als Ganzes
          layout = withDefaults(structuredClone(layout || {})); // Server ergänzt Standardwerte (sanitize)
          for (const c of msg.changes) {
            let o = layout;
            for (const k of c.path.slice(0, -1)) o = (o[k] !== null && typeof o[k] === "object" && !Array.isArray(o[k])) ? o[k] : (o[k] = {});
            if (c.delete) delete o[c.path[c.path.length - 1]]; else o[c.path[c.path.length - 1]] = structuredClone(c.value);
          }
        } else layout = msg.layout;
        api.syncScenes(layout);
        return { layout };
      }
      if (msg.type.endsWith("/display_devices")) {
        const own = Object.fromEntries(((layout.displays) || []).filter((d) => d.device).map((d) => [d.device, d.id]));
        return { devices: api.dispDevices.map((x) => ({ ...x, display: own[x.name] || null })), firmware: api.dispFirmware, firmware_nspanel: api.dispFirmwareNs, service: "haus_daten" };
      }
      // Musik (musik.py): Player (null = Erkennung im Panel) und Favoriten, gesetzt von den Tests
      // Durchsage (durchsage.py): Räume mit Lautsprechern, Senden; api.dsAntwort überschreibt das Ergebnis
      if (msg.type.endsWith("/durchsage_ziele")) return { ziele: api.dsZiele || [], tts: api.dsTts !== false };
      if (msg.type.endsWith("/durchsage")) { api.log.push(["ws", "durchsage", msg]); return api.dsAntwort || { ok: msg.eids.length, fehler: [] }; }
      if (msg.type.endsWith("/musik")) { api.log.push(["ws", "musik", msg]); return { players: api.musikPlayers || null, favs: api.musikFavs || [], fav_info: api.musikInfo || {} }; }
      if (msg.type.endsWith("/display_bell_test")) { api.log.push(["ws", "display_bell_test", msg]); return { ok: true }; }
      if (msg.type.endsWith("/display_firmware_check")) {
        api.log.push(["ws", "display_firmware_check", msg]);
        api.dispFirmware = { ...api.dispFirmware, ...(api.dispFirmwareNext || {}), checked: Math.round(Date.now() / 1000) };
        return { ...api.dispFirmware, nspanel: api.dispFirmwareNs };
      }
      if (msg.type.endsWith("/display_update")) { api.log.push(["ws", "display_update", msg]); return { ok: true, version: api.dispFirmware.version }; }
      if (msg.type.endsWith("/display_adopt")) {
        api.log.push(["ws", "display_adopt", msg]);
        if (msg.host) return { ok: false, error: "Gerät nicht erreichbar (cannot_connect)" };
        const d = api.dispDevices.find((x) => (msg.flow_id && x.flow_id === msg.flow_id) || (msg.entry_id && x.entry_id === msg.entry_id));
        if (!d) return { ok: false, error: "Gerät nicht gefunden" };
        Object.assign(d, { flow_id: null, entry_id: d.entry_id || `e-${d.name}`, allowed: true, ready: true, version: "0.2.0", host: "192.168.1.50" });
        return { ok: true, entry_id: d.entry_id, name: d.name };
      }
      // Verbundene Geräte (wie clients.py): Liste, Vorgaben setzen (gehen an das Abo des Geräts), Neuladen, Entfernen
      if (/\/client(s|_set|_reload|_delete|_log|_log_clear)$/.test(msg.type)) {
        api.log.push(["ws", msg.type.split("/")[1], msg]);
        if (!hass.user.is_admin && !msg.type.endsWith("/client_log")) { const e = new Error("Unauthorized"); e.code = "unauthorized"; throw e; }
        const c = api.clients.find((x) => x.id === msg.client);
        if (!msg.type.endsWith("/clients") && !c) { const e = new Error("Gerät nicht gefunden"); e.code = "not_found"; throw e; }
        if (msg.type.endsWith("/client_reload")) return { online: !!c.online };
        if (msg.type.endsWith("/client_log")) { c.log = (c.log || []).concat(msg.events).slice(-80); return null; }
        if (msg.type.endsWith("/client_log_clear")) c.log = [];
        if (msg.type.endsWith("/client_delete")) api.clients = api.clients.filter((x) => x !== c);
        if (msg.type.endsWith("/client_set")) {
          if (msg.name) c.name = msg.name;
          if ("role" in msg) c.role = msg.role;
          if (msg.cfg) c.cfg = msg.cfg;
          if (api.clientCb && api.clientId === c.id) api.clientCb({ config: { id: c.id, name: c.name, role: c.role, cfg: c.cfg } });
        }
        return { clients: structuredClone(api.clients) };
      }
      // Vorschläge aus Gewohnheiten (gewohnheiten.py): api.gewohnheiten setzen die Tests
      if (msg.type.endsWith("/gewohnheiten")) {
        api.log.push(["ws", "gewohnheiten", msg]);
        if (!hass.user.is_admin) { const e = new Error("Unauthorized"); e.code = "unauthorized"; throw e; }
        const G = api.gewohnheiten || (api.gewohnheiten = { enabled: true, items: [], tage: 3, weg: 0 });
        if (msg.erledigt) { G.items = G.items.filter((v) => v.key !== msg.erledigt); G.weg += 1; }
        if (msg.zuruecksetzen) G.weg = 0;
        return structuredClone(G);
      }
      // Automationen (wie automations.py): Liste aus den Zuständen, Schalten nur als Administrator
      if (msg.type.endsWith("/automations") || msg.type.endsWith("/automation_set")) {
        api.log.push(["ws", msg.type.split("/")[1], msg]);
        if (!hass.user.is_admin) { const e = new Error("Unauthorized"); e.code = "unauthorized"; throw e; }
        if (msg.type.endsWith("/automation_set")) {
          if (!hass.states[msg.entity_id]) { const e = new Error("Automation nicht gefunden"); e.code = "not_found"; throw e; }
          api.set(msg.entity_id, msg.enabled ? "on" : "off");
          return { entity_id: msg.entity_id, state: hass.states[msg.entity_id].state };
        }
        return { automations: Object.values(hass.states).filter((st) => st.entity_id.startsWith("automation."))
          .map((st) => ({ entity_id: st.entity_id, name: st.attributes.friendly_name || st.entity_id, state: st.state, id: st.attributes.id ?? null,
            last_triggered: st.attributes.last_triggered || null, mode: st.attributes.mode || "single", area: "", area_id: "", description: "", times: [], ...api.autoMeta[st.entity_id] }))
          .sort((a, b) => a.name.localeCompare(b.name, "de")) };
      }
      if (msg.type.endsWith("/maintenance_done")) {
        // Wartungsplaner: wie websocket.py – heute erledigt bzw. letztes Erledigt zurücknehmen, Stand an das Abo
        api.log.push(["ws", "maintenance_done", msg]);
        const tasks = ((layout.maintenance || {}).tasks || []).map((t) => t.id);
        const batt = msg.task.startsWith("batt:") && !!hass.states[msg.task.slice(5)];  // Batteriewechsel je Gerät
        const cw = msg.task === "cw300" && !!hass.states["sensor.kwl_filter_laufzeit"];  // Filter der Lüftung CW300
        if (!tasks.includes(msg.task) && !batt && !cw) { const e = new Error("Aufgabe nicht gefunden"); e.code = "not_found"; throw e; }
        const M = api.maint, d = new Date(), day = msg.date || `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
        const e = M[msg.task] = M[msg.task] || { history: [] };
        // Betriebsstunden: Zählerstand merken (CW300: Laufzeit davor, Rückgängig stellt sie wieder her)
        const t = ((layout.maintenance || {}).tasks || []).find((x) => x.id === msg.task);
        const cnt = cw ? "sensor.kwl_filter_laufzeit" : t && t.mode && t.mode !== "zeit" ? t.sensor : "";
        const hv = cnt && hass.states[cnt] ? parseFloat(hass.states[cnt].state) : NaN;
        if (msg.undo) {
          const prev = e.history[e.history.length - 1];
          e.history = e.history.slice(0, -1);
          if (cw && prev && typeof prev.hours === "number") { api.log.push(["lueftung_cw300", "set_filter_runtime", { hours: prev.hours }]); api.set("sensor.kwl_filter_laufzeit", prev.hours); }
        } else {
          e.history = [...e.history, { date: day, by: "Tobias", ...(Number.isFinite(hv) ? { hours: hv } : {}) }];
          if (cw) { api.log.push(["button", "press", { entity_id: "button.kwl_filter_zurucksetzen" }]); api.applyService("button", "press", { entity_id: "button.kwl_filter_zurucksetzen" });
            api.set("sensor.kwl_filter_laufzeit", 0); api.set("binary_sensor.kwl_filter_wechseln", "off"); }
        }
        if (e.history.length) { const l = e.history[e.history.length - 1]; e.last = l.date; e.by = "Tobias"; if ("hours" in l) e.hours = l.hours; else delete e.hours; } else delete M[msg.task];
        api.maint = { ...M };
        if (api.layoutCb) setTimeout(() => api.layoutCb({ maintenance: api.maint }), 0);
        return { maintenance: api.maint };
      }
      // Recorder: 5-Minuten-Statistik nur für Sensoren mit state_class, sonst Verlauf (wie Home Assistant)
      if (msg.type === "recorder/statistics_during_period") {
        api.log.push(["ws", "statistics", { ids: msg.statistic_ids, period: msg.period, start: msg.start_time, end: msg.end_time, units: msg.units }]);
        if (api.noRecorder) return {};
        const t0 = Date.parse(msg.start_time), out = {};
        // 5 Minuten (24 h) wie bisher; Langzeitstatistik stündlich bzw. täglich: Mittel aus mehreren Stützstellen,
        // dazu ein Jahresgang (PV im Sommer mehr), damit Wochen- und Jahresansicht nicht nur Kopien eines Tages zeigen
        // Zählerstände (Typ „change“): Verbrauch je Stunde, Tag bzw. Monat – Wasser 0,25 m³/Tag, Gas 3 m³/Tag
        if ((msg.types || []).includes("change")) {
          const t1 = msg.end_time ? Date.parse(msg.end_time) : Date.now();
          for (const e of msg.statistic_ids) {
            const st = hass.states[e];
            if (!st || !st.attributes.state_class) continue;
            const perDay = /gas/.test(e) ? 3 : 0.25;
            out[e] = [];
            let t = new Date(t0);
            while (t.getTime() < t1) {
              const n = new Date(t);
              if (msg.period === "month") n.setMonth(n.getMonth() + 1); else if (msg.period === "day") n.setDate(n.getDate() + 1); else n.setHours(n.getHours() + 1);
              const end = Math.min(n.getTime(), t1), days = (end - t.getTime()) / 86400000;
              if (n.getTime() > Date.now() + 1000 && msg.period === "hour") break; // laufende Stunde fehlt wie in HA
              const wave = msg.period === "hour" ? (t.getHours() >= 6 && t.getHours() <= 22 ? 1.4 : 0.2) : 1 + 0.1 * Math.sin(t.getDate());
              out[e].push({ start: t.getTime(), end, change: Math.round(perDay * days * wave * 1000) / 1000 });
              t = n;
            }
          }
          return out;
        }
        const step = { hour: 3600000 }[msg.period] || 300000;
        const season = (e, t) => (msg.period !== "5minute" && /pv_power/.test(e) ? 0.55 + 0.45 * Math.cos((new Date(t).getMonth() - 5.5) / 12 * 2 * Math.PI) : 1);
        for (const e of msg.statistic_ids) {
          const st = hass.states[e];
          if (!st || !st.attributes.state_class) continue;
          const base = parseFloat(st.state);
          out[e] = [];
          if (msg.period === "day") {
            // Tagesmittel wie in Home Assistant: Tage in Ortszeit, der laufende Tag als Mittel seiner bisher vollen Stunden
            const t1 = Math.min(Date.now(), msg.end_time ? Date.parse(msg.end_time) : Infinity);
            for (let d = new Date(t0); d.getTime() < t1;) {
              const n = new Date(d); n.setHours(0, 0, 0, 0); n.setDate(n.getDate() + 1);
              const a = d.getTime(), hrs = Math.floor((Math.min(n.getTime(), t1) - a) / 3600000);
              let sum = 0; for (let i = 0; i < hrs; i++) sum += api.curve(e, base, a + (i + 0.5) * 3600000);
              if (hrs) out[e].push({ start: a, end: n.getTime(), mean: (sum / hrs) * season(e, a) });
              d = n;
            }
            continue;
          }
          const nS = step === 3600000 ? 4 : 1;
          for (let t = Math.ceil(t0 / step) * step; t < Date.now() - step; t += step) {
            let sum = 0; for (let i = 0; i < nS; i++) sum += api.curve(e, base, t + (i + 0.5) * step / nS);
            out[e].push({ start: t, end: t + step, mean: (sum / nS) * season(e, t) });
          }
        }
        return out;
      }
      if (msg.type === "history/history_during_period") {
        api.log.push(["ws", "history", { ids: msg.entity_ids }]);
        if (api.noRecorder) return {};
        const t0 = Date.parse(msg.start_time), out = {};
        for (const e of msg.entity_ids) {
          const st = hass.states[e];
          if (!st) continue;
          // Fester Verlauf aus dem Test (z. B. Zeitreise im Grundriss): [[vor Minuten, Zustand], …]
          if (api.hist && api.hist[e]) { out[e] = api.hist[e].map(([min, s]) => ({ s, lu: (Date.now() - min * 60000) / 1000 })); continue; }
          const base = parseFloat(st.state);
          out[e] = [];
          for (let t = t0; t < Date.now(); t += 180000) {
            // Bad-Feuchte: zwei Stunden nicht erreichbar (Lücke im Verlauf)
            const gap = e === "sensor.bad_feuchte" && t > Date.now() - 10 * 3600000 && t < Date.now() - 8 * 3600000;
            // Bad-Feuchte: vor drei bis vier Stunden geduscht (über der Schimmelgrenze, unabhängig von der Tageszeit)
            const shower = e === "sensor.bad_feuchte" && t > Date.now() - 4 * 3600000 && t < Date.now() - 3 * 3600000;
            out[e].push({ s: gap ? "unavailable" : shower ? "78.0" : api.curve(e, base, t).toFixed(1), lu: t / 1000 });
          }
        }
        return out;
      }
      if (msg.type === "lovelace/config") {
        api.log.push(["ws", "lovelace/config", { url_path: msg.url_path }]);
        if (msg.url_path === null) { const e = new Error("No config found."); e.code = "config_not_found"; throw e; }
        if (msg.url_path === "dashboard-import") return window.__LV_CFG__ || {
          title: "Kamera",
          views: [
            { title: "Eingang", path: "eingang", icon: "mdi:door", badges: ["sensor.aussen_temperatur", { entity: "person.tobias" }, "sensor.gibts_nicht"],
              cards: [
                { type: "picture-glance", title: "Einfahrt", camera_image: "camera.g6_einfahrt", entities: ["light.eingang"] },
                { type: "entities", title: "Tür", entities: ["lock.haustur", { entity: "switch.tueroeffner", name: "Summer" }, { type: "divider" }, "button.tuer_summer", "sensor.weg_ist_weg"] },
                { type: "vertical-stack", cards: [{ type: "tile", entity: "light.terrasse", name: "Terrassenlicht" }, { type: "custom:mushroom-light-card", entity: "light.garten_wege" }] },
                { type: "markdown", title: "Hinweis", content: "## Paketbox\nBitte **links** ablegen." },
                { type: "markdown", content: "Hallo {{ states('sensor.x') }}" },
                { type: "map", entities: ["person.tobias"] },
                { type: "custom:advanced-camera-card", cameras: [{ camera_entity: "camera.g6_entry" }] },
              ] },
            { title: "Haus", path: "haus", type: "sections", sections: [
                { type: "grid", cards: [{ type: "heading", heading: "Wohnen", icon: "mdi:sofa" }, { type: "tile", entity: "light.wohnzimmer_decke" }, { type: "area", area: "kuche" }] },
                { type: "grid", cards: [{ type: "heading", heading: "Klima" }, { type: "thermostat", entity: "sensor.aussen_temperatur" }] },
              ] },
          ],
        };
        throw Object.assign(new Error("No config found."), { code: "config_not_found" });
      }
      return { version: window.__HAUS_VIS__.VERSION, options: {}, layout, maintenance: api.maint };
    },
    connection: { subscribeMessage: async (cb, msg) => {
      // To-do-Listen (wie todo/item/subscribe): sofort alle Einträge, danach bei jeder Änderung
      if (msg && msg.type === "todo/item/subscribe") {
        api.log.push(["ws", "todo_subscribe", { entity_id: msg.entity_id }]);
        const l = (api.todoCbs[msg.entity_id] = api.todoCbs[msg.entity_id] || []);
        l.push(cb); setTimeout(() => cb({ items: structuredClone(api.todo[msg.entity_id] || []) }), 0);
        return () => { api.todoCbs[msg.entity_id] = (api.todoCbs[msg.entity_id] || []).filter((c) => c !== cb); };
      }
      if (msg && msg.type && msg.type.endsWith("/essen_subscribe")) {
        api.essenCbs.push(cb); setTimeout(() => cb(structuredClone(api.essen)), 0);
        return () => { api.essenCbs = api.essenCbs.filter((c) => c !== cb); };
      }
      if (msg && msg.type === "weather/subscribe_forecast") {
        api.log.push(["ws", "subscribe_forecast", { entity_id: msg.entity_id, forecast_type: msg.forecast_type }]);
        api.fcCbs.push(cb); setTimeout(() => cb({ type: msg.forecast_type, forecast: api.forecast }), 0);
        return () => { api.fcCbs = api.fcCbs.filter((c) => c !== cb); };
      }
      if (msg && msg.type && msg.type.endsWith("/client_subscribe")) {
        api.log.push(["ws", "client_subscribe", msg]);
        // Die meisten Bedienprüfungen gelten dem bisherigen Design; mit ?neu gilt der echte Standard (design.js)
        const roh = cb;
        cb = (m) => roh(api.neu || !m.config || (m.config.cfg || {}).design ? m : { ...m, config: { ...m.config, cfg: { ...m.config.cfg, design: "bisher" } } });
        api.clientCb = cb; api.clientId = msg.client;
        let c = api.clients.find((x) => x.id === msg.client);
        if (!c) { c = { id: msg.client, name: "Mac (Chrome)", ua: msg.ua, user: hass.user.name || "", first: Date.now() / 1000, last: Date.now() / 1000, local: msg.local, role: null, cfg: {} }; api.clients.unshift(c); }
        c.online = true; c.local = msg.local;
        setTimeout(() => cb({ config: { id: c.id, name: c.name, role: c.role, cfg: c.cfg } }), 0);
        return () => { api.clientCb = null; c.online = false; };
      }
      if (msg && msg.type && msg.type.endsWith("/alarms_subscribe")) { api.alarmCb = cb; setTimeout(() => cb(api.alarmSnap), 0); return () => { api.alarmCb = null; }; }
      api.layoutCb = cb; setTimeout(() => cb({ version: window.__HAUS_VIS__.VERSION, options: {}, layout, maintenance: api.maint }), 0); return () => {}; } },
  };
  const api = {
    hass, neu, log: [], maint: {}, layoutCb: null, clients: [], clientCb: null, clientId: null, pin: "", pinFails: 0, backups: [],
    bkAdd: (reason) => { const it = { id: `s${Date.now().toString(16)}${api.backups.length}`, ts: Date.now() / 1000, reason, note: "", version: "test", layout: structuredClone(layout) }; api.backups.push(it); return it; },
    bkList: () => api.backups.slice().reverse().map((b) => ({ id: b.id, ts: b.ts, reason: b.reason, note: b.note, version: b.version, summary: { raeume: (b.layout.area_order || []).length, regeln: ((b.layout.alerts || {}).rules || []).length } })),
    // Vorhersage (täglich): heute, morgen … – mild; Tests setzen mit fcSet([[hoch, tief, Lage], …]) andere Werte
    forecast: [], fcCbs: [],
    calEvents: {}, calFail: false,
    // To-do-Listen: Einträge je Entität; todoSet legt Liste samt Entität an (Zustand = offene Einträge)
    todo: {}, todoCbs: {}, todoUid: 0,
    essen: { dishes: {}, plan: {} }, essenCbs: [],
    todoSet(eid, name, items, features = 71) {
      api.todo[eid] = items.map((it) => ({ uid: `u${++api.todoUid}`, status: "needs_action", ...(typeof it === "string" ? { summary: it } : it) }));
      api.set(eid, String(api.todo[eid].filter((i) => i.status !== "completed").length), { friendly_name: name, supported_features: features });
      (api.todoCbs[eid] || []).forEach((cb) => cb({ items: structuredClone(api.todo[eid]) }));
    },
    todoService(svc, data) {
      const eid = [].concat(data.entity_id || [])[0], l = api.todo[eid];
      if (!l) throw new Error(`unbekannte Liste ${eid}`);
      const find = (k) => l.find((i) => i.uid === k || i.summary === k);
      if (svc === "add_item") l.push({ uid: `u${++api.todoUid}`, summary: data.item, status: "needs_action", ...(data.description ? { description: data.description } : {}) });
      else if (svc === "update_item") { const it = find(data.item); if (it && data.status) it.status = data.status; if (it && data.rename) it.summary = data.rename; }
      else if (svc === "remove_item") { const it = find(data.item); if (it) l.splice(l.indexOf(it), 1); }
      else if (svc === "remove_completed_items") api.todo[eid] = l.filter((i) => i.status !== "completed");
      const now = api.todo[eid];
      api.set(eid, String(now.filter((i) => i.status !== "completed").length));
      (api.todoCbs[eid] || []).forEach((cb) => cb({ items: structuredClone(now) }));
    },
    autoMeta: {}, // Automationen: Bereich, Beschreibung und feste Zeiten je Entität (Tests setzen sie)
    fcSet(rows) {
      const d0 = new Date(); d0.setHours(12, 0, 0, 0);
      api.forecast = rows.map(([hi, lo, cond, rain], i) => ({ datetime: new Date(d0.getTime() + i * 86400000).toISOString(), temperature: hi, templow: lo, condition: cond, precipitation: rain || 0 }));
      api.fcCbs.forEach((cb) => cb({ type: "daily", forecast: api.forecast }));
    },
    // wie scene.py: je Szene aus dem Layout eine Entität scene.haus_<id> im Raum der Szene
    syncScenes(L) {
      const sc = (L && L.scenes) || {}, st = { ...hass.states }, en = { ...hass.entities };
      for (const e of Object.keys(st)) if (st[e].attributes.haus_szene && !sc[st[e].attributes.haus_szene]) { delete st[e]; delete en[e]; }
      for (const [id, s] of Object.entries(sc)) {
        const e = `scene.haus_${id}`;
        st[e] = { entity_id: e, state: (hass.states[e] || {}).state || "unknown", attributes: { friendly_name: s.name, icon: s.icon, haus_szene: id, entity_id: Object.keys(s.ents) }, last_changed: new Date().toISOString() };
        en[e] = { entity_id: e, area_id: s.area || null, device_id: null, labels: [], hidden: false, entity_category: null, platform: "haus_visualisierung" };
      }
      hass.states = st; hass.entities = en;
      api.hass = hass; setTimeout(() => listeners.forEach((l) => l({ ...hass })), 0);
    },
    set(eid, state, attrs) {
      const old = hass.states[eid];
      const st = { entity_id: eid, ...old, state: String(state), attributes: { ...((old && old.attributes) || {}), ...(attrs || {}) }, last_changed: new Date().toISOString() };
      hass.states = { ...hass.states, [eid]: st };
      api.hass = hass; listeners.forEach((l) => l({ ...hass }));
      api.alarmSync();
    },
    /** Entität neu anlegen (Zustand und Registereintrag, z. B. Player von Music Assistant) */
    add(eid, state, attrs, area_id = null, reg = {}) {
      hass.entities = { ...hass.entities, [eid]: { entity_id: eid, area_id, device_id: null, labels: [], hidden: false, entity_category: null, platform: "demo", ...reg } };
      api.set(eid, state, attrs);
    },
    /** Websocket getrennt bzw. wieder da: HA reicht ein neues hass-Objekt mit connected weiter. */
    setConnected(v) { hass.connected = !!v; api.hass = hass; listeners.forEach((l) => l({ ...hass })); },
    onChange(l) { listeners.push(l); },
    /** Tagesverlauf für Testdaten: endet beim aktuellen Wert. */
    curve(eid, base, t) {
      if (/nordpool/.test(eid)) {
        // Strompreis: fester Stundengang wie die Attribute (nie negativ, unabhängig von der Uhrzeit des Testlaufs)
        return [27, 25, 22, 21, 21, 23, 29, 34, 33, 30, 26, 22, 18, 16, 17, 21, 27, 35, 38, 36, 32, 30, 29, 28][new Date(t).getHours()] / 100;
      }
      if (/(_power|_leistung|verbrauch)/.test(eid)) {
        // Leistung: Tagesgang mit großer Amplitude, PV nie negativ
        const ph = (s) => Math.sin(((new Date(s).getHours() + new Date(s).getMinutes() / 60) - 7) / 24 * 2 * Math.PI);
        if (/pv_power/.test(eid)) {
          // PV: Sonnenbogen 7–19 Uhr, endet beim aktuellen Wert, wenn gerade Tag ist
          const sun = (s) => { const hh = new Date(s).getHours() + new Date(s).getMinutes() / 60; return Math.max(0, Math.sin((hh - 7) / 12 * Math.PI)); };
          return sun(t) * (sun(Date.now()) > 0.1 ? base / sun(Date.now()) : 6000);
        }
        return base + (Math.abs(base) * 0.5 + 300) * (ph(t) - ph(Date.now()));
      }
      const hum = /feuchte|humid/.test(eid), amp = hum ? 6 : 1.4;
      const ph = (s) => Math.sin(((new Date(s).getHours() + new Date(s).getMinutes() / 60) - 9) / 24 * 2 * Math.PI);
      return base + amp * (ph(t) - ph(Date.now())) + (hum ? 1.5 : 0.15) * Math.sin(t / 2.7e6);
    },
    /* nachgebautes Alarm-Backend (alarms.py) */
    // Wanddisplays: gefundene Geräte und mitgelieferte Firmware (wie display_setup.py)
    dispDevices: [{ name: "haus-display-a1b2c3", title: "Haus Display a1b2c3", flow_id: "f1", entry_id: null, host: "", online: true, allowed: false, ready: false, version: "", display: null, hello: false, disabled: false, update: false, ota: false }],
    // Stand der Firmware aus GitHub (firmware.py status()); dispFirmwareNext = Ergebnis von „Nach Firmware suchen“
    dispFirmware: { version: "0.2.0", loaded: Math.round(Date.now() / 1000) - 7200, checked: Math.round(Date.now() / 1000) - 600, error: null, note: null, busy: false,
      release: "https://github.com/T-abr/ha-haus-display/releases/tag/v0.2.0",
      manifest: "/haus_visualisierung_firmware/0.2.0/manifest.json", bin: "/haus_visualisierung_firmware/0.2.0/haus-display.factory.bin" },
    dispFirmwareNext: null,
    // NSPanel-Firmware (eigene Releases nspanel-v…), null = noch keine geladen
    dispFirmwareNs: null,
    alarmSnap: (() => { try { const s = JSON.parse(sessionStorage.getItem("hv-alarms")); if (s) return s; } catch (e) { /* neu */ } return { rev: 0, alarms: {}, log: [], today: { alarm: 0, warn: 0, info: 0 }, mode: { mode: "zuhause", since: 0, by: "Automatik", panel: null, sync: false, code: false } }; })(),
    mold: MOLD,
    flow: FLOW,
    temp: TEMP,
    post: POST,
    /* wie AlertMonitor._process + AlarmBook.sync: Warnregeln (mock-alerts.js) auswerten, aktive Meldungen in den Schnappschuss */
    alarmSync() {
      const P = document.querySelector("haus-visualisierung-panel");
      if (!P || !P._model || !P._hass || !P._layout) return;
      const snap = api.alarmSnap, now = Date.now() / 1000, old = snap.alarms || {};
      const cur = evalAlertRules({ ...P._hass, states: api.hass.states }, P._model, P._layout, (snap.mode && snap.mode.mode) || "zuhause", old);
      const A = {};
      for (const al of cur) {
        const a = { ...(old[al.key] || { key: al.key, status: "neu", since: now }), level: al.level, title: al.title, detail: al.detail || "" };
        for (const f of ["icon", "eid", "to", "fmt", "ts"]) { if (al[f]) a[f] = al[f]; else delete a[f]; }
        A[al.key] = a;
      }
      const active = cur.map((a) => a.key);
      if (JSON.stringify([A, active]) === JSON.stringify([old, snap.active || []])) return;
      api.alarmSnap = { ...snap, alarms: A, active };
      api.alarmPush();
    },
    alarmPush() { api.alarmSnap = { ...api.alarmSnap, rev: api.alarmSnap.rev + 1 }; try { sessionStorage.setItem("hv-alarms", JSON.stringify(api.alarmSnap)); } catch (e) { /* egal */ } if (api.alarmCb) api.alarmCb(api.alarmSnap); },
    alarmAdd(key, level, title, extra = {}) {
      const now = Date.now() / 1000;
      api.alarmSnap.alarms = { ...api.alarmSnap.alarms, [key]: { key, level, title, status: "neu", since: now - 300, ...extra } };
      api.alarmSnap.log = [...api.alarmSnap.log, { ts: now - 300, type: "neu", key, title, level }];
      api.alarmSnap.today = { ...api.alarmSnap.today, [level]: (api.alarmSnap.today[level] || 0) + 1 };
      api.alarmPush();
    },
    alarmAction(msg) {
      const now = Date.now() / 1000, A = { ...api.alarmSnap.alarms };
      const one = (key, action) => {
        const a = A[key] ? { ...A[key] } : { key, status: "neu", since: now, level: "warn", title: key };
        if (action === "ack") Object.assign(a, { status: "quittiert", ack_by: "Tobias", ack_at: now });
        if (action === "mute") Object.assign(a, { status: "stumm", mute_until: msg.until === "resolved" ? 0 : msg.until === "morning" ? now + 36000 : now + (msg.minutes || 60) * 60 });
        if (action === "unmute") { a.status = a.ack_at ? "quittiert" : "neu"; delete a.mute_until; }
        A[key] = a;
        api.alarmSnap.log = [...api.alarmSnap.log, { ts: now, type: { ack: "quittiert", mute: "stumm", unmute: "stumm_aus" }[action], key, title: a.title, level: a.level, user: "Tobias", until: a.mute_until }];
        return a;
      };
      let res;
      if (msg.action === "ack_all") {
        for (const k of Object.keys(A)) if (A[k].status === "neu") res = one(k, "ack");
        res = res || {};
      }
      else res = one(msg.key, msg.action);
      api.alarmSnap.alarms = A;
      api.alarmPush();
      return { alarm: res };
    },
    applyService(d, svc, data) {
      if (d === "todo") { api.todoService(svc, data); return; }
      const ids = [].concat(data.entity_id || []);
      for (const e of ids) {
        const st = hass.states[e]; if (!st) continue;
        if (svc === "toggle") api.set(e, st.state === "on" ? "off" : "on", e.startsWith("light.") && st.state !== "on" ? { brightness: 180 } : {});
        else if (svc === "turn_on") api.set(e, "on", data.brightness_pct ? { brightness: Math.round(data.brightness_pct * 2.55) } : {});
        else if (svc === "turn_off") api.set(e, "off");
        else if (svc === "open_cover") api.set(e, "open", { current_position: 100 });
        else if (svc === "close_cover") api.set(e, "closed", { current_position: 0 });
        else if (svc === "set_temperature") api.set(e, st.state, { temperature: data.temperature });
        else if (svc === "unlock") api.set(e, "unlocked");
        else if (svc === "lock") api.set(e, "locked");
        else if (svc === "close_valve") api.set(e, "closed");
        else if (svc === "select_option") api.set(e, data.option);
        else if (svc === "press") api.set(e, new Date().toISOString());
        // Media-Player (Seite „Musik“, Raumkacheln)
        else if (svc === "media_play_pause") api.set(e, st.state === "playing" ? "paused" : "playing");
        else if (svc === "volume_set") api.set(e, st.state, { volume_level: data.volume_level });
        else if (svc === "volume_mute") api.set(e, st.state, { is_volume_muted: data.is_volume_muted });
        else if (svc === "select_source") api.set(e, st.state, { source: data.source });
        else if (svc === "media_pause") api.set(e, st.state === "playing" ? "paused" : st.state);
        else if (svc === "shuffle_set") api.set(e, st.state, { shuffle: data.shuffle });
        else if (svc === "repeat_set") api.set(e, st.state, { repeat: data.repeat });
        else if (svc === "join") {
          // wie in HA: der Leiter zuerst, alle Mitglieder sehen dieselbe Liste
          const list = [...new Set([e, ...(st.attributes.group_members || []), ...data.group_members])];
          for (const m of list) if (hass.states[m]) api.set(m, hass.states[m].state, { group_members: list });
        } else if (svc === "unjoin") {
          for (const [k, s] of Object.entries(hass.states)) { if (k !== e && (s.attributes.group_members || []).includes(e)) api.set(k, s.state, { group_members: s.attributes.group_members.filter((x) => x !== e) }); }
          api.set(e, hass.states[e].state, { group_members: [e] });
        }
      }
    },
  };
  // Das Backend wertet auch ohne Zustandsänderung aus (Layout gespeichert, Hausmodus, Zeit): hier alle 150 ms
  setInterval(() => api.alarmSync(), 150);
  api.fcSet([[8, 3, "partlycloudy"], [9, 4, "cloudy", 2], [7, 2, "rainy", 6], [6, 1, "cloudy"], [8, 2, "sunny"]]);
  return api;
}
