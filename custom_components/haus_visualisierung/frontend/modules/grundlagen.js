/* Haus Visualisierung – Standardwerte, Hausmodi, Navigation, Designvariablen und allgemeine Hilfsfunktionen (Formatieren, Symbole, DOM). */

/* ------------------------------------------------------------------------ */
/*  Standardwerte (Spiegel von const.py DEFAULT_LAYOUT)                      */
/* ------------------------------------------------------------------------ */
const DEFAULT_LAYOUT = {
  area_order: [], hidden_areas: [], floor_order: [], outdoor_floors: [],
  pins: {}, favorites: [], hidden_entities: [], hide_labels: ["no_dboard", "no-dboard"],
  header: { power: "", pv: "", battery: "", grid: "" },
  energy: { enabled: true, battery_power: "", grid_invert: false, battery_invert: null,
    grid_import: "", grid_export: "", battery_charge: "", battery_discharge: "", house_calc: false,
    pvs: [0, 1, 2].map(() => ({ name: "", e: "" })), bats: [0, 1, 2].map(() => ({ name: "", power: "", soc: "", kwh: 0, invert: null })) },
  price: { sensor: "", use_sensor: true, fixed_ct: 30, feed_in_ct: 8, surcharge_ct: 0, window_h: 3 },
  water: { enabled: true, meter: "", gas: "", price_m3: 4.5, gas_ct: 11, gas_kwh_m3: 10.3, valve: "" },
  lueftung: { enabled: true, house_mode: false, ents: {}, modes: {} },
  kameras: { enabled: true, house_mode: false, privacy: [] },
  luft: { enabled: true, co2_gelb: 1000, co2_rot: 1400, hinweis: true, alarm_min: 15, cw300: false },
  links: [
    { title: "Solar", icon: "mdi:solar-power-variant", path: "/solar-visualisierung", embed: true, mode: "theme" },
    { title: "Kameras", icon: "mdi:cctv", path: "/protect", embed: true, mode: "theme" },
  ],
  show_energy_sensors: false, show_other: true, camera_interval: 10, glass: true,
  start_view: "overview", battery_critical: 15, battery_low: 35, density: "kompakt",
  nav_mobile: { count: 4, pages: ["overview", "licht", "klima", "sicherheit"] }, nav_wall: { count: 6, pages: ["overview", "licht", "klima", "sicherheit", "energie", "musik"] }, nav_desktop: { order: [], hidden: [] }, header_style: "kompakt", overview_style: "auto",
  confirm_quick: true, show_trends: true, scenes: {}, hauspaket: { id: "", raeume: {}, autos: {}, rollos: {} },
  hausbau: { neigung: 0, pult_um: false, traufe: 0, ueberstand: 0.5, sockel: 0.3, wand: 0.36, rechteck: false, farben: { fassade: "#e9e4d8", dach: "#8c3f2c", rahmen: "#f2f2ef", tuer: "#6b4a32", tor: "#d9dadb", sockel: "#a9a8a3" },
    fassade: "putz", eindeckung: "ziegel", teile: [], pv: [], anbauten: [], autos: [], umgebung: { strasse: "u", weg: true, baeume: true, hecke: true, nachbarn: true }, blick: {}, fotos: [], innen: { blick: {}, etagen: {} }, paket: { id: "", stand: "" } },
  grundriss: { temp_color: true, aussen: true, verbrauch: true, fluss: true, spanne: true, langtipp: true, alles_aus: true, spur: true, drei_d: true, dach: true, pv_dach: true, dach_form: "sattel", dach_stil: "glas", dach_dreh: false, dachboden: "", nord: 0, pv_seite: ["auto", "auto", "auto", "auto"], pv_kwp: 0, pv_strings: [{ e: "", kwp: 0 }, { e: "", kwp: 0 }, { e: "", kwp: 0 }, { e: "", kwp: 0 }], floors: {} },
  heating: { enabled: true, area: "", tank: [], tank_min: 30, tank_max: 65, stove: "", stove_pump: "", stove_hot: 50, curve: "", mixer: "", flow: "", outdoor: "", ret: "", pump: "", solar_status: "", solar_power: "", solar_fault: "", pause_from: 22, pause_to: 5,
    manual_curve: false, manual: { slope: 0.3, level: 0, room: 20, min: 22, max: 40, limit: 16 }, parts: { tank: true, stove: true, curve: true, circuit: true, ww: true }, extra: [],
    ww: { liter: 800, dusche: 50, min: 45, gas: 50, bedarf: 4 } },
  wallpanel: { saver_min: 5, black_min: 0, return_min: 2, fullscreen: true, hide_sidebar: true, wake_alarm: true, alarm_plan: true, night_dim: true, big_font: false, wander: false, weather: "", wake_entity: "",
    night_from: "23:00", night_to: "06:00", clock_size: "l", sv_indoor: "",
    sv_date: true, sv_weather: true, sv_forecast: true, sv_pv: true, sv_mode: true, sv_appl: true, sv_shade: true, sv_status: true,
    photos: "", photo_sec: 30, photo_caption: true },
  shading: { enabled: true, hot: 26, facing: {} },
  forecast: { enabled: true, solar: true, solar_today: "", solar_tomorrow: "" },
  weather_alerts: { enabled: true, dwd: [], dwd_min: 2, rain: true, rain_min: 60, rain_mm: 0.3, rain_sensor: "", wind: true, wind_kmh: 50, awnings: [] },
  termine: { enabled: true, header: true, saver: true, page: true, days: 7, evening: 17, cals: {}, colors: {}, names: {} },
  listen: { enabled: true, page: true, card: true, header: true, saver: true, lists: {} },
  essen: { enabled: true, card: true, saver: true, slots: ["abend"], persons: 4 },
  musik: { enabled: true, page: true, mini: true, room: true, saver: true, players: {}, favs: [], ma_favs: true, bell: "leiser", bell_vol: 10, bell_s: 60, pause_modes: [] },
  durchsage: { enabled: true, tts: "", vol: 40, gong: true, nacht: true, texte: ["Essen ist fertig", "Wir müssen los", "Kommt bitte mal runter"] },
  appliances: { enabled: true, auto: true, items: [] },
  maintenance: { enabled: true, lead_days: 14, cw300: true, tasks: [] },
  displays: [],
  wecken: { rooms: {} },
  gewohnheiten: { enabled: true },
  wallbox: { enabled: true, area: "", power: "", mode: "", soc: "", limit: "", energy: "", connected: "", charging: "", range: "", mode_names: {},
    plan: { week_on: false, pause: true, remind: true, remind_at: "20:00", done: true, week: Array.from({ length: 7 }, (_, d) => ({ on: d < 5, time: "07:00", soc: 80, kwh: 20 })),
      cal: { on: false, cals: [], buffer: 10, min_km: 5, soc: 80, kwh: 20 },
      heat: { on: true, temp: 3, lead: 20, cars: [{ name: "", entity: "" }, { name: "", entity: "" }] } } },
  /* Einrichtungsassistent: ohne Angabe vom Server gilt er als erledigt (kein Assistent, bevor das Layout geladen ist) */
  setup: { done: true },
  doorbell: { enabled: true, entity: "", camera: "", lock: "", timeout: 60, pulse: 2 },
  push: { enabled: true, targets: [], persons: {}, extra: [], levels: { alarm: true, warn: true, info: true }, resolved: "clear", cooldown: 10, critical: true, persistent: false },
  alerts: {
    builtin: { contacts: true, window_heating: true, safety: true, locks: true, garage: true, battery: false, offline: false, presence_away: true, alarm_panel: true, mold: true, appliances: true, maintenance: true, weather: true, water_flow: true, lueftung: true, luft: true, kameras: true, fridge: true, frost: true, heat: true, post: true, grundlast: true, pv_ertrag: true, heizanalyse: true, kamin: false, standort: true, wallbox: true },
    modes: {}, contacts_min: 0, mold_hum: 65, mold_min: 30, flow_from: "00:00", flow_to: "05:00", flow_min: 30,
    fridge_max: 8, freezer_max: -12, frost_min: 3, heat_max: 28, temp_min: 30, base_pct: 20, base_w: 40, pv_pct: 60, pv_kwh: 2, rules: [],
  },
  escalation: { enabled: true, minutes: 5, levels: ["alarm"], push_critical: true },
  alarm_actions: [],
  house_mode: { enabled: true, auto_away: true, away_delay: 10, auto_night: false, night_start: "23:00", night_end: "06:30", alarmo: "", alarmo_sync: false, check: true, check_devices: [],
    arm: { zuhause: "disarm", nacht: "arm_night", abwesend: "arm_away", urlaub: "arm_vacation" } },
  standort: { enabled: true, stale_h: 3, ask_min: 60, check_away: true, ask_push: true, off: [] },
  heim: { enabled: false, minutes: 10, notify: true, only_empty: true, waze: true, persons: {} },
  verkehr: { enabled: false, ziele: [], von: "06:00", bis: "09:00", tage: "werktags", every: 10, card: true, saver: true, zoom: 12, gkey: "" },
  sauger: { enabled: true, off: [], card: true, saver: true, fertig: true, still: true, tueren: true, nachbarn: {}, immer: [], nachlauf: 3, alarmo: false,
    auto: false, auto_modes: ["abwesend"], auto_warten: 15, auto_von: "09:00", auto_bis: "18:00", auto_tage: 1, auto_raeume: [] },
  presence_sim: { enabled: false, modes: ["urlaub"], switch: "", entities: [], weeks: 2, jitter: 15,
    only_dark: true, behind_covers: true, visible: [], safe: true, away_h: 2, cleanup: true, tv_light: "", tv_from: "20:00", tv_to: "22:30" },
  pin: { door: true, disarm: true, arm: false, scope: "wall" },
};
/* Hausmodus */
const HOUSE_MODES = [["zuhause", "Zuhause", "mdi:home-account"], ["nacht", "Nacht", "mdi:weather-night"], ["abwesend", "Abwesend", "mdi:home-export-outline"], ["urlaub", "Urlaub", "mdi:airplane"]];
const MODE_NAME = Object.fromEntries(HOUSE_MODES.map(([k, t]) => [k, t]));
const MODE_ICON = Object.fromEntries(HOUSE_MODES.map(([k, , i]) => [k, i]));
const BUILTIN_MODES = { presence_away: ["abwesend", "urlaub"], mold: ["zuhause"], heat: ["zuhause"], luft: ["zuhause"], standort: ["zuhause", "abwesend", "urlaub"] };
const withDefaults = (l) => {
  const a = (l && l.alerts) || {};
  return {
    ...structuredClone(DEFAULT_LAYOUT), ...(l || {}),
    header: { ...DEFAULT_LAYOUT.header, ...((l && l.header) || {}) },
    alerts: { ...structuredClone(DEFAULT_LAYOUT.alerts), ...a, builtin: { ...DEFAULT_LAYOUT.alerts.builtin, ...(a.builtin || {}) }, modes: { ...(a.modes || {}) }, rules: Array.isArray(a.rules) ? a.rules : [] },
    escalation: { ...structuredClone(DEFAULT_LAYOUT.escalation), ...((l && l.escalation) || {}) },
    alarm_actions: Array.isArray(l && l.alarm_actions) ? l.alarm_actions : [],
    house_mode: { ...structuredClone(DEFAULT_LAYOUT.house_mode), ...((l && l.house_mode) || {}), arm: { ...DEFAULT_LAYOUT.house_mode.arm, ...((l && l.house_mode && l.house_mode.arm) || {}) } },
    presence_sim: { ...structuredClone(DEFAULT_LAYOUT.presence_sim), ...((l && l.presence_sim) || {}) },
    standort: { ...structuredClone(DEFAULT_LAYOUT.standort), ...((l && l.standort) || {}) },
    heim: { ...structuredClone(DEFAULT_LAYOUT.heim), ...((l && l.heim) || {}) },
    verkehr: { ...structuredClone(DEFAULT_LAYOUT.verkehr), ...((l && l.verkehr) || {}) },
    sauger: { ...structuredClone(DEFAULT_LAYOUT.sauger), ...((l && l.sauger) || {}) },
    doorbell: { ...DEFAULT_LAYOUT.doorbell, ...((l && l.doorbell) || {}) },
    nav_mobile: { ...structuredClone(DEFAULT_LAYOUT.nav_mobile), ...((l && l.nav_mobile) || {}) },
    nav_wall: { ...structuredClone(DEFAULT_LAYOUT.nav_wall), ...((l && l.nav_wall) || {}) },
    nav_desktop: { ...structuredClone(DEFAULT_LAYOUT.nav_desktop), ...((l && l.nav_desktop) || {}) },
    heating: { ...structuredClone(DEFAULT_LAYOUT.heating), ...((l && l.heating) || {}), manual: { ...DEFAULT_LAYOUT.heating.manual, ...((l && l.heating && l.heating.manual) || {}) },
      parts: { ...DEFAULT_LAYOUT.heating.parts, ...((l && l.heating && l.heating.parts) || {}) },
      ww: { ...DEFAULT_LAYOUT.heating.ww, ...((l && l.heating && l.heating.ww) || {}) } },
    hauspaket: { ...DEFAULT_LAYOUT.hauspaket, ...((l && l.hauspaket) || {}), raeume: { ...((l && l.hauspaket && l.hauspaket.raeume) || {}) }, autos: { ...((l && l.hauspaket && l.hauspaket.autos) || {}) }, rollos: { ...((l && l.hauspaket && l.hauspaket.rollos) || {}) } },
    setup: { ...DEFAULT_LAYOUT.setup, ...((l && l.setup) || {}) },
    gewohnheiten: { ...DEFAULT_LAYOUT.gewohnheiten, ...((l && l.gewohnheiten) || {}) },
    wecken: { rooms: { ...((l && l.wecken && l.wecken.rooms) || {}) } },
    wallbox: { ...DEFAULT_LAYOUT.wallbox, ...((l && l.wallbox) || {}), mode_names: { ...((l && l.wallbox && l.wallbox.mode_names) || {}) },
      plan: { ...structuredClone(DEFAULT_LAYOUT.wallbox.plan), ...((l && l.wallbox && l.wallbox.plan) || {}) } },
    energy: { ...DEFAULT_LAYOUT.energy, ...((l && l.energy) || {}) },
    price: { ...DEFAULT_LAYOUT.price, ...((l && l.price) || {}) },
    water: { ...DEFAULT_LAYOUT.water, ...((l && l.water) || {}) },
    lueftung: { ...DEFAULT_LAYOUT.lueftung, ...((l && l.lueftung) || {}), ents: { ...((l && l.lueftung && l.lueftung.ents) || {}) }, modes: { ...((l && l.lueftung && l.lueftung.modes) || {}) } },
    kameras: { ...DEFAULT_LAYOUT.kameras, ...((l && l.kameras) || {}) },
    luft: { ...DEFAULT_LAYOUT.luft, ...((l && l.luft) || {}) },
    wallpanel: { ...DEFAULT_LAYOUT.wallpanel, ...((l && l.wallpanel) || {}) },
    forecast: { ...DEFAULT_LAYOUT.forecast, ...((l && l.forecast) || {}) },
    weather_alerts: { ...structuredClone(DEFAULT_LAYOUT.weather_alerts), ...((l && l.weather_alerts) || {}) },
    pin: { ...DEFAULT_LAYOUT.pin, ...((l && l.pin) || {}) },
    termine: { ...DEFAULT_LAYOUT.termine, ...((l && l.termine) || {}), cals: { ...((l && l.termine && l.termine.cals) || {}) },
      colors: { ...((l && l.termine && l.termine.colors) || {}) }, names: { ...((l && l.termine && l.termine.names) || {}) } },
    essen: { ...DEFAULT_LAYOUT.essen, ...((l && l.essen) || {}) },
    listen: { ...DEFAULT_LAYOUT.listen, ...((l && l.listen) || {}), lists: { ...((l && l.listen && l.listen.lists) || {}) } },
    durchsage: { ...DEFAULT_LAYOUT.durchsage, ...((l && l.durchsage) || {}) },
    musik: { ...DEFAULT_LAYOUT.musik, ...((l && l.musik) || {}), players: { ...((l && l.musik && l.musik.players) || {}) },
      favs: Array.isArray(l && l.musik && l.musik.favs) ? l.musik.favs : [], pause_modes: Array.isArray(l && l.musik && l.musik.pause_modes) ? l.musik.pause_modes : [] },
    appliances: { ...DEFAULT_LAYOUT.appliances, ...((l && l.appliances) || {}), items: Array.isArray(l && l.appliances && l.appliances.items) ? l.appliances.items : [] },
    displays: Array.isArray(l && l.displays) ? l.displays : [],
    maintenance: { ...DEFAULT_LAYOUT.maintenance, ...((l && l.maintenance) || {}), tasks: Array.isArray(l && l.maintenance && l.maintenance.tasks) ? l.maintenance.tasks : [] },
    shading: { ...DEFAULT_LAYOUT.shading, ...((l && l.shading) || {}), facing: { ...((l && l.shading && l.shading.facing) || {}) } },
    push: { ...structuredClone(DEFAULT_LAYOUT.push), ...((l && l.push) || {}), levels: { ...DEFAULT_LAYOUT.push.levels, ...((l && l.push && l.push.levels) || {}) } },
  };
};

/* ------------------------------------------------------------------------ */
/*  Hilfsfunktionen                                                          */
/* ------------------------------------------------------------------------ */
/* Farben der Haus Visualisierung als Home-Assistant-Designvariablen.
   Verknüpfte Seiten behalten Layout und Inhalt, übernehmen aber Hintergrund, Karten, Text- und Akzentfarben. */
const HV_BG = "radial-gradient(1100px 650px at 12% -8%,#2a3e66 0%,transparent 62%),radial-gradient(900px 600px at 108% 6%,#3a2a58 0%,transparent 55%),radial-gradient(800px 500px at 60% 120%,#123a3a 0%,transparent 60%),linear-gradient(160deg,#0c111d,#111a2c 50%,#0a0e17)";
const HV_BLUR = "blur(18px) saturate(140%)";
const HV_HA_VARS = {
  "primary-background-color": "transparent", "lovelace-background": "transparent", "view-background": "transparent",
  "secondary-background-color": "rgba(22,30,46,.92)", "clear-background-color": "rgba(16,22,34,.9)",
  "card-background-color": "rgba(16,22,34,.58)", "ha-card-background": "rgba(16,22,34,.58)",
  "ha-card-border-radius": "20px", "ha-card-border-width": "1px", "ha-card-border-color": "rgba(255,255,255,.09)", "ha-card-box-shadow": "none",
  "primary-text-color": "#eef2f8", "secondary-text-color": "rgba(238,242,248,.64)", "disabled-text-color": "rgba(238,242,248,.38)", "text-primary-color": "#fff",
  "divider-color": "rgba(255,255,255,.09)", "outline-color": "rgba(255,255,255,.12)",
  "app-header-background-color": "transparent", "app-header-text-color": "#eef2f8", "app-header-border-bottom": "1px solid rgba(255,255,255,.09)",
  "sidebar-background-color": "rgba(8,12,20,.55)", "sidebar-text-color": "rgba(238,242,248,.64)",
  "state-icon-color": "rgba(238,242,248,.72)", "paper-item-icon-color": "rgba(238,242,248,.72)",
  "mdc-theme-surface": "#172033", "mdc-theme-on-surface": "#eef2f8", "mdc-theme-text-primary-on-background": "#eef2f8",
  "input-fill-color": "rgba(255,255,255,.055)", "input-ink-color": "#eef2f8", "input-label-ink-color": "rgba(238,242,248,.64)",
  "input-idle-line-color": "rgba(255,255,255,.18)", "input-hover-line-color": "rgba(255,255,255,.3)",
  "table-row-background-color": "transparent", "table-row-alternative-background-color": "rgba(255,255,255,.03)",
  "data-table-background-color": "transparent", "markdown-code-background-color": "rgba(255,255,255,.06)",
  "success-color": "#4fd18b", "warning-color": "#ff8a3d", "error-color": "#ff6b5b", "info-color": "#63c7ff",
  "state-light-on-color": "#ffc457", "energy-solar-color": "#ffc457", "energy-battery-in-color": "#4fd18b", "energy-battery-out-color": "#4fd18b",
  "energy-grid-consumption-color": "#63c7ff", "energy-grid-return-color": "#9a86ff",
};
/** CSS-Deklarationen (optional mit !important) für die Designvariablen; glass = Weichzeichner hinter Karten */
function hvThemeCss(glass, imp = false) {
  const i = imp ? "!important" : "";
  const vars = { ...HV_HA_VARS, "ha-card-backdrop-filter": glass ? HV_BLUR : "none" };
  return Object.entries(vars).map(([k, v]) => `--${k}:${v}${i}`).join(";") + `;color-scheme:dark${i}`;
}

/* Im Rahmen geladenes Home Assistant: Farben der Haus Visualisierung erzwingen.
   !important schlägt die Inline-Variablen, die Home Assistant für sein Design am <html> setzt. */
function themeFrame(fr, glass) {
  try {
    const doc = fr.contentDocument;
    if (!doc || !doc.documentElement) return false;
    let st = doc.getElementById("hv-theme");
    if (!st) { st = doc.createElement("style"); st.id = "hv-theme"; (doc.head || doc.documentElement).appendChild(st); }
    st.textContent = `html{${hvThemeCss(glass, true)};background:${HV_BG}!important;background-attachment:fixed!important}body{background:transparent!important}`;
    return true;
  } catch (e) { return false; } // fremder Ursprung: unverändert lassen
}

/* Im Rahmen (iframe) geladenes Home Assistant: Seitenleiste ausblenden, damit nur die Seite bleibt */
function hideHaChrome(fr) {
  let tries = 0;
  const tick = () => {
    let done = false;
    try {
      const doc = fr.contentDocument;
      const ha = doc && doc.querySelector("home-assistant");
      const main = ha && ha.shadowRoot && ha.shadowRoot.querySelector("home-assistant-main");
      const root = main && main.shadowRoot;
      if (root) {
        if (!root.getElementById("hv-hide")) {
          const st = doc.createElement("style");
          st.id = "hv-hide";
          st.textContent = "ha-sidebar{display:none!important} ha-drawer{--mdc-drawer-width:0px!important}";
          root.appendChild(st);
        }
        const drawer = root.querySelector("ha-drawer");
        const dr = drawer && drawer.shadowRoot;
        if (dr) {
          if (!dr.getElementById("hv-hide")) {
            const st = doc.createElement("style");
            st.id = "hv-hide";
            st.textContent = ".mdc-drawer{display:none!important} .mdc-drawer-app-content{margin-left:0!important;margin-right:0!important;padding-left:0!important}";
            dr.appendChild(st);
          }
          done = true;
        }
      }
    } catch (e) { return; } // fremder Ursprung: unverändert lassen
    if (!done && ++tries < 60) setTimeout(tick, 250);
  };
  tick();
}

/* Springt ein eingebettetes Panel auf seine eigene Adresse (z. B. /protect/live),
   wird die Adresse auf die eingebettete umgeschrieben – die Haus-Navigation bleibt. */
function installNavGuard() {
  if (window.__hvNavGuard) return;
  window.__hvNavGuard = true;
  for (const fn of ["pushState", "replaceState"]) {
    const orig = history[fn].bind(history);
    history[fn] = function (state, title, url) {
      const g = window.__hvEmbed;
      if (g && url != null && g.active()) {
        try {
          const u = new URL(String(url), location.href);
          const own = `/${g.up}`;
          if (u.origin === location.origin && (u.pathname === own || u.pathname.startsWith(`${own}/`))) {
            url = `${g.base}/extern/${g.up}${u.pathname.slice(own.length)}${u.search}${u.hash}`;
          }
        } catch (e) { /* Adresse unverändert lassen */ }
      }
      return orig(state, title, url);
    };
  }
}
const panelPathOf = (path) => String(path || "").replace(/^\/+/, "").split(/[/?#]/)[0];
const isDense = (L) => !L || L.density !== "komfort";
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const dom = (eid) => eid.slice(0, eid.indexOf("."));
const NF1 = new Intl.NumberFormat("de-DE", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const NF0 = new Intl.NumberFormat("de-DE", { maximumFractionDigits: 0 });
const num = (st) => {
  if (!st) return null;
  const v = parseFloat(st.state);
  return Number.isFinite(v) ? v : null;
};
const UNAV = new Set(["unavailable", "unknown"]);
const STATELESS = new Set(["scene", "button", "input_button", "event"]);
const isUnav = (st) => !st || st.state === "unavailable" || (st.state === "unknown" && !STATELESS.has(dom(st.entity_id)));
const dc = (st) => (st && st.attributes.device_class) || "";

function isOn(st) {
  if (!st) return false;
  const d = dom(st.entity_id);
  switch (d) {
    case "cover": return st.state !== "closed" && !UNAV.has(st.state);
    case "media_player": return st.state === "playing";
    case "lock": return st.state === "unlocked" || st.state === "open";
    case "climate": return st.state !== "off" && !UNAV.has(st.state);
    case "water_heater": return st.state !== "off" && !UNAV.has(st.state);
    case "alarm_control_panel": return st.state === "triggered";
    case "vacuum": case "lawn_mower": return ["cleaning", "mowing", "returning"].includes(st.state);
    case "valve": return st.state === "open";
    default: return st.state === "on";
  }
}

function relTime(iso) {
  const s = (Date.now() - new Date(iso).getTime()) / 1000;
  if (!Number.isFinite(s)) return "";
  if (s < 60) return "gerade eben";
  if (s < 3600) return `vor ${Math.round(s / 60)} Min.`;
  if (s < 86400) return `vor ${Math.round(s / 3600)} Std.`;
  return `vor ${Math.round(s / 86400)} Tg.`;
}

function fmtState(h, st) {
  if (!st) return "Nicht vorhanden";
  try { if (h.formatEntityState) return h.formatEntityState(st); } catch (e) { /* älteres HA */ }
  const u = st.attributes.unit_of_measurement;
  const v = num(st);
  if (v !== null && u) return `${NF1.format(v)} ${u}`;
  return st.state;
}

function fmtPower(st) {
  const v = num(st);
  if (v === null) return "–";
  const u = st.attributes.unit_of_measurement || "W";
  if (u === "W" && Math.abs(v) >= 1000) return `${NF1.format(v / 1000)} kW`;
  if (u === "W") return `${NF0.format(v)} W`;
  return `${NF1.format(v)} ${u}`;
}
const powerW = (st) => {
  const v = num(st);
  if (v === null) return null;
  return (st.attributes.unit_of_measurement || "W") === "kW" ? v * 1000 : v;
};

function entName(h, eid, area) {
  const st = h.states[eid];
  const reg = h.entities && h.entities[eid];
  let n = (st && st.attributes.friendly_name) || (reg && reg.name) || eid;
  if (area && area.name) {
    const an = area.name.toLowerCase();
    if (n.toLowerCase().startsWith(an + " ") && n.length > an.length + 1) n = n.slice(an.length + 1);
  }
  return n.charAt(0).toUpperCase() + n.slice(1);
}

/* ---------- Symbole ---------- */
const BIN_ICONS = {
  door: ["mdi:door-open", "mdi:door-closed"], window: ["mdi:window-open-variant", "mdi:window-closed-variant"],
  garage_door: ["mdi:garage-open", "mdi:garage"], opening: ["mdi:square-outline", "mdi:square"],
  motion: ["mdi:motion-sensor", "mdi:motion-sensor-off"], occupancy: ["mdi:home-account", "mdi:home-outline"],
  presence: ["mdi:home-account", "mdi:home-outline"], smoke: ["mdi:smoke-detector-variant-alert", "mdi:smoke-detector-variant"],
  moisture: ["mdi:water-alert", "mdi:water-off"], gas: ["mdi:gas-cylinder", "mdi:gas-cylinder"],
  carbon_monoxide: ["mdi:molecule-co", "mdi:molecule-co"], safety: ["mdi:alert-circle", "mdi:check-circle"],
  problem: ["mdi:alert-circle", "mdi:check-circle"], tamper: ["mdi:shield-alert", "mdi:shield-check"],
  heat: ["mdi:thermometer-alert", "mdi:thermometer"], battery: ["mdi:battery-alert", "mdi:battery"],
};
const SENSOR_ICONS = {
  temperature: "mdi:thermometer", humidity: "mdi:water-percent", illuminance: "mdi:brightness-5",
  carbon_dioxide: "mdi:molecule-co2", pm25: "mdi:blur", pm10: "mdi:blur", pressure: "mdi:gauge",
  atmospheric_pressure: "mdi:gauge", power: "mdi:flash", energy: "mdi:lightning-bolt", current: "mdi:current-ac",
  voltage: "mdi:sine-wave", volatile_organic_compounds: "mdi:air-filter",
  volatile_organic_compounds_parts: "mdi:air-filter", moisture: "mdi:water-percent", gas: "mdi:meter-gas",
  water: "mdi:water",
};
function batteryIcon(v) {
  if (v === null) return "mdi:battery-unknown";
  const r = Math.max(0, Math.min(100, Math.round(v / 10) * 10));
  if (r >= 100) return "mdi:battery";
  if (r <= 0) return "mdi:battery-outline";
  return `mdi:battery-${r}`;
}

function entIcon(h, st) {
  if (!st) return "mdi:help-circle-outline";
  const reg = h.entities && h.entities[st.entity_id];
  if (reg && reg.icon) return reg.icon;
  if (st.attributes.icon) return st.attributes.icon;
  const d = dom(st.entity_id), c = dc(st), on = isOn(st);
  switch (d) {
    case "light": return on ? "mdi:lightbulb" : "mdi:lightbulb-outline";
    case "switch": return c === "outlet" ? (on ? "mdi:power-socket-de" : "mdi:power-socket-de") : (on ? "mdi:toggle-switch-variant" : "mdi:toggle-switch-variant-off");
    case "input_boolean": return on ? "mdi:toggle-switch-variant" : "mdi:toggle-switch-variant-off";
    case "fan": return on ? "mdi:fan" : "mdi:fan-off";
    case "cover":
      if (c === "garage" || c === "gate") return on ? "mdi:garage-open" : "mdi:garage";
      if (c === "curtain") return on ? "mdi:curtains" : "mdi:curtains-closed";
      if (c === "awning") return "mdi:awning-outline";
      if (c === "window") return on ? "mdi:window-open" : "mdi:window-closed";
      if (c === "door") return on ? "mdi:door-open" : "mdi:door-closed";
      return on ? "mdi:window-shutter-open" : "mdi:window-shutter";
    case "climate": return st.attributes.hvac_action === "heating" ? "mdi:fire" : "mdi:thermostat";
    case "water_heater": return "mdi:water-boiler";
    case "humidifier": return "mdi:air-humidifier";
    case "media_player": return c === "tv" ? "mdi:television" : c === "receiver" ? "mdi:audio-video" : "mdi:speaker";
    case "lock": return on ? "mdi:lock-open-variant" : "mdi:lock";
    case "camera": return "mdi:cctv";
    case "scene": return "mdi:palette";
    case "script": return "mdi:script-text-play";
    case "button": case "input_button": return "mdi:gesture-tap-button";
    case "select": case "input_select": return "mdi:format-list-bulleted";
    case "number": case "input_number": return "mdi:ray-vertex";
    case "vacuum": return "mdi:robot-vacuum";
    case "lawn_mower": return "mdi:robot-mower";
    case "valve": return "mdi:valve";
    case "alarm_control_panel": return "mdi:shield-home";
    case "siren": return "mdi:bullhorn";
    case "binary_sensor": { const p = BIN_ICONS[c]; return p ? p[on ? 0 : 1] : on ? "mdi:checkbox-marked-circle" : "mdi:radiobox-blank"; }
    case "sensor": if (c === "battery") return batteryIcon(num(st)); return SENSOR_ICONS[c] || "mdi:eye";
    default: return "mdi:circle-medium";
  }
}

const AREA_ICON_RULES = [
  [/wohn/i, "mdi:sofa"], [/k(ü|ue|u)che/i, "mdi:stove"], [/ess/i, "mdi:silverware-fork-knife"],
  [/schlaf/i, "mdi:bed"], [/kind/i, "mdi:teddy-bear"], [/bad/i, "mdi:shower"], [/(wc|toilette)/i, "mdi:toilet"],
  [/(b(ü|ue)ro|arbeit|office)/i, "mdi:desk"], [/(flur|diele|eingang|treppe)/i, "mdi:door"],
  [/(heiz|technik)/i, "mdi:water-boiler"], [/(garage|carport|einfahrt)/i, "mdi:garage"],
  [/garten/i, "mdi:flower"], [/(terrasse|balkon)/i, "mdi:grill"], [/(hauswirt|wasch)/i, "mdi:washing-machine"],
  [/gast/i, "mdi:bed-outline"], [/keller/i, "mdi:stairs-down"], [/(dach|spitzboden)/i, "mdi:home-roof"],
  [/ankleide/i, "mdi:hanger"],
];
const areaIcon = (a) => a.icon || (AREA_ICON_RULES.find(([re]) => re.test(a.name)) || [0, "mdi:floor-plan"])[1];


// Technische Temperaturen taugen nicht als Raumtemperatur
/* Technische Fühler zählen nicht als Raumtemperatur, auch nicht Kühl- und Gefriergeräte (wie TECH_RE in alerts.py) */
const TECH_RE = /(vorlauf|r(ü|ue)cklauf|speicher|puffer|kessel|kamin|solar|kollektor|boiler|warmwasser|abgas|cpu|k(ü|ue)hlschrank|k(ü|ue)hltruhe|gefrier|tiefk(ü|ue)hl|fridge|freezer)/i;
const OUTDOOR_RE = /(au(ß|ss)en|garten|drau(ß|ss)en|outdoor|grundst(ü|ue)ck)/i;
// Fühler im Wintergarten oder Gartenhaus messen nicht die Außentemperatur
const NOT_OUTDOOR_SENSOR_RE = /(winter ?garten|garten ?haus|gartenh(ü|ue)tte)/i;
/** Hat die Entität (oder ihr Gerät) dieses Label? */
const hasLabel = (h, e, id) => {
  const r = (h.entities || {})[e];
  if (!r) return false;
  if ((r.labels || []).includes(id)) return true;
  const d = r.device_id && h.devices && h.devices[r.device_id];
  return !!(d && (d.labels || []).includes(id));
};
/** Erster Außenfühler einer Geräteklasse: Label „Haus Außen“, sonst nach Namen (Entitäts-ID + Anzeigename), wie im Backend (alerts.py). */
const outdoorSensor = (h, cls) => Object.keys(h.states).find((e) => e.startsWith("sensor.") && dc(h.states[e]) === cls && hasLabel(h, e, "haus_aussen")) || Object.keys(h.states).find((e) => {
  if (!e.startsWith("sensor.") || dc(h.states[e]) !== cls) return false;
  const l = `${e} ${h.states[e].attributes.friendly_name || ""}`;
  return OUTDOOR_RE.test(l) && !NOT_OUTDOOR_SENSOR_RE.test(l);
}) || "";

/* ---------- DOM-Helfer ---------- */
const icon = (i, cls = "") => `<ha-icon icon="${esc(i)}"${cls ? ` class="${cls}"` : ""}></ha-icon>`;
/** Einstellungen: Kennzeichen für alles, was ohne die Speichern-Leiste sofort wirkt. */
const instant = (text = "wirkt sofort") => `<span class="instant" title="ohne die Speichern-Leiste">${icon("mdi:flash")}${text}</span>`;
function setText(el, sel, txt) {
  const n = sel ? el.querySelector(sel) : el;
  if (n && n.textContent !== txt) n.textContent = txt;
}
function setHidden(n, v) {
  if (n && n.hidden !== v) n.hidden = v;
}
function setWidth(n, pct) {
  if (n && n._w !== pct) { n._w = pct; n.style.width = `${pct}%`; }
}
function setIcon(el, sel, ic) {
  const n = el.querySelector(sel);
  if (n && n.getAttribute("icon") !== ic) n.setAttribute("icon", ic);
}
const setHtml = (n, html) => { if (n && n._h !== html) { n.innerHTML = html; n._h = html; } };

/* ---------- Navigation des Panels ---------- */
const NAV = [
  ["overview", "Übersicht", "mdi:home-variant"],
  ["grundriss", "Grundriss", "mdi:floor-plan"], // nur mit markierten Räumen (grundriss.js)
  ["licht", "Licht", "mdi:lightbulb-group"],
  ["beschattung", "Beschattung", "mdi:window-shutter"],
  ["klima", "Klima", "mdi:thermometer"],
  ["energie", "Energie", "mdi:lightning-bolt-circle"],
  ["sicherheit", "Sicherheit", "mdi:shield-home"],
  ["alarme", "Alarme", "mdi:bell-ring-outline"], // zusätzlich Glocke oben rechts (navigation.js)
  ["pflege", "Pflege", "mdi:toolbox-outline"], // Wartung + Batterien, nur mit Aufgaben oder Batterien
  ["kalender", "Kalender", "mdi:calendar-month"], // nur mit Kalendern (kalender.js)
  ["listen", "Listen", "mdi:format-list-checks"], // nur mit To-do-Listen (listen.js)
  ["musik", "Musik", "mdi:music"], // nur mit Media-Playern (musik.js)
  ["automationen", "Automationen", "mdi:robot"], // nur Administratoren
];

/** Aktualisierer je data-u: { watch, run }. Gefüllt in bindungen.js, damit Klima- und Energie-Seite
 *  ohne Ringabhängigkeit nachladen können. */
const UPD = {};


/** Großer Monitor (wie die Raster ab 1200 px in stile.js): klappbare Bereiche sind dort immer offen, ohne Aufklapp-Knopf. */
const WEIT_MQ = "(min-width:1200px)";
const weit = () => typeof matchMedia === "function" && matchMedia(WEIT_MQ).matches;

export { areaIcon, batteryIcon, BUILTIN_MODES, dc, DEFAULT_LAYOUT, dom, entIcon, entName, esc, fmtPower, fmtState, hasLabel, hideHaChrome, HOUSE_MODES, HV_BLUR, HV_HA_VARS, hvThemeCss, icon, installNavGuard, instant, isDense, isOn, isUnav, MODE_ICON, MODE_NAME, NAV, NF0, NF1, num, OUTDOOR_RE, outdoorSensor, panelPathOf, powerW, relTime, setHidden, setHtml, setIcon, setText, setWidth, TECH_RE, themeFrame, UNAV, UPD, weit, WEIT_MQ, withDefaults };
