/* Haus Visualisierung – Verbundene Geräte (Backend: clients.py).
 * Jeder Browser mit dem Panel erzeugt einmal eine Geräte-ID (localStorage „hv-client-id“) und meldet sich damit an.
 * Das Abo liefert die Vorgaben des Admins: Rolle (normal / Wandpanel / Echo Show), Startseite, Design (design.js), Standard-Dashboard und
 * Abweichungen vom Wandpanel, außerdem das Akku-Schonladen (Backend: akku.py). Vorgaben gewinnen; ohne Vorgabe (Rolle null) gilt weiter, was der Browser selbst gewählt hat.
 * In den Einstellungen (nur Admins) listet der Abschnitt „Verbundene Geräte“ alle Geräte samt Wanddisplays.
 * Echo Show: beim Bearbeiten zeigt das Diagnose-Protokoll Starts, Neuladen, Trennen und verdeckte Zeiten (aus echo.js);
 * „Silk-Wächter“ (cfg.silk_player): Home Assistant schickt über den Alexa Media Player „öffne Silk“, wenn das Gerät 3 min getrennt ist (clients.py). */

import { DOMAIN } from "./version.js";
import { esc, icon, instant, NAV, relTime } from "./grundlagen.js";
import { DESIGN_TXT, DESIGNS } from "./design.js";
import { deviceDefault, deviceDefaultIsMe } from "./standard.js";

const ID_KEY = "hv-client-id";
const ROLE_TXT = { normal: "Normal", wall: "Wandpanel", echo: "Echo Show" };
const ROLE_ICON = { normal: "mdi:monitor-cellphone", wall: "mdi:tablet-dashboard", echo: "mdi:amazon-alexa" };
const VIEWS = [["overview", "Übersicht"], ...NAV.slice(1).filter(([k]) => k !== "automationen")];
/** Frühere Startseiten, die jetzt „Pflege“ sind (wie OLD_VIEWS in navigation.js) */
const OLD_START = { batterien: "pflege", wartung: "pflege" };

/** Geräte-ID dieses Browsers (einmal erzeugt, danach gemerkt). Ohne Speicher (privater Modus): je Sitzung neu. */
function clientId() {
  try {
    let id = localStorage.getItem(ID_KEY);
    if (!id || !/^[A-Za-z0-9_-]{8,64}$/.test(id)) {
      id = (crypto.randomUUID ? crypto.randomUUID() : `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`).replace(/[^A-Za-z0-9_-]/g, "");
      localStorage.setItem(ID_KEY, id);
    }
    return id;
  } catch (err) {
    window.__hvClientId = window.__hvClientId || `s${Date.now().toString(36)}${Math.random().toString(36).slice(2, 10)}`;
    return window.__hvClientId;
  }
}

/** Kennung für den Namensvorschlag; iPadOS meldet sich als Mac, mit Touch ist es ein iPad. */
const clientUA = () => {
  const ua = navigator.userAgent || "";
  return /Macintosh/.test(ua) && navigator.maxTouchPoints > 1 ? `${ua} iPad` : ua;
};

/** Gerät anmelden (aus panel._subscribe). Liefert das Abo-Versprechen wie subscribeMessage. */
function clientSubscribe(p) {
  const h = p._hass;
  if (!h || !h.connection) return null;
  const local = { wall: p._wallIsOn(), echo: p._echoIsOn(), std: deviceDefaultIsMe(p) };
  return h.connection.subscribeMessage((msg) => {
    if (msg.reload) { location.reload(); return; }
    if (msg.config) { applyClient(p, msg.config); p._startDa("geraet"); }
  }, { type: `${DOMAIN}/client_subscribe`, client: clientId(), ua: clientUA().slice(0, 500), local })
    .catch((err) => { console.warn("Haus Visualisierung: Anmeldung des Geräts fehlgeschlagen", err); p._startDa("geraet"); });
}

/** Vorgaben übernehmen: Rolle schaltet Wandpanel/Echo, std das Standard-Dashboard dieses Browsers. */
function applyClient(p, conf) {
  const prev = JSON.stringify(p._client || null);
  p._client = conf || null;
  const role = conf && conf.role, cfg = (conf && conf.cfg) || {};
  if (role) {
    const wall = role !== "normal", echo = role === "echo";
    if (wall !== p._wallIsOn()) p._wallSet(wall);
    p._echoIsOn();
    if (echo !== !!p._echoFlag) p._echoSet(echo);
  }
  if (typeof cfg.std === "boolean" && cfg.std !== deviceDefaultIsMe(p)) deviceDefault(p, cfg.std);
  if (prev !== JSON.stringify(p._client)) {
    if (p._wallIsOn() && p._wallT) { p._wallStop(); p._wallStart(); } // geänderte Zeiten sofort
    p._dirty = true; p._schedule();
  }
}

/** Startseite: Vorgabe für dieses Gerät, sonst die für alle. */
const startView = (p) => (p._client && p._client.cfg && p._client.cfg.start) || (p._layout && p._layout.start_view) || "overview";
/** Abweichungen vom Wandpanel für dieses Gerät. */
const clientWall = (p) => (p._client && p._client.cfg && p._client.cfg.wallpanel) || {};

/* ---------- Einstellungen: Abschnitt „Verbundene Geräte“ ---------- */
const CL = { items: null, at: 0, loading: false, open: null, sure: null };

function clientsLoad(p, force) {
  const h = p._hass;
  if (!h || !h.user || !h.user.is_admin || CL.loading || (!force && CL.items && Date.now() - CL.at < 20000)) return;
  CL.loading = true;
  h.callWS({ type: `${DOMAIN}/clients` })
    .then((r) => { CL.items = r.clients || []; })
    .catch(() => { CL.items = CL.items || []; })
    .finally(() => { CL.loading = false; CL.at = Date.now(); if (p._view === "einstellungen") { p._dirty = true; p._flush(); } });
}

const roleOf = (c) => c.role || (c.local && c.local.echo ? "echo" : c.local && c.local.wall ? "wall" : "normal");
/* ---------- Akku-Schonladen: Vorschlag des Akku-Sensors aus dem Gerätenamen ---------- */
const AKKU_ON = 20, AKKU_OFF = 80;
const GENERIC = new Set(["safari", "chrome", "firefox", "edge", "silk", "fully", "kiosk", "companion", "app", "browser", "pc", "mac", "gerät", "geraet"]);
const norm = (t) => String(t || "").toLowerCase().replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss");
/** Akku-Sensoren (Companion App: sensor.<gerät>_battery_level, sonst Klasse battery in %). */
const akkuSensors = (h) => Object.keys((h && h.states) || {}).filter((e) => e.startsWith("sensor.") && (e.endsWith("_battery_level")
  || ((h.states[e].attributes || {}).device_class === "battery" && (h.states[e].attributes || {}).unit_of_measurement === "%")));
/** Bester Akku-Sensor zum Gerätenamen (Wörter im Namen gegen Entität und Anzeigenamen), sonst "". */
function akkuSuggest(h, name) {
  const words = norm(name).split(/[^a-z0-9]+/).filter((w) => w.length >= 3 && !GENERIC.has(w));
  if (!words.length) return "";
  let best = "", score = 0;
  for (const e of akkuSensors(h)) {
    const hay = `${norm(e)} ${norm((h.states[e].attributes || {}).friendly_name)}`;
    const s = words.filter((w) => hay.includes(w)).length * 2 + (e.endsWith("_battery_level") ? 1 : 0);
    if (words.some((w) => hay.includes(w)) && s > score) { best = e; score = s; }
  }
  return best;
}
const akkuLevel = (h, c) => {
  const a = c.cfg && c.cfg.akku, st = a && h && h.states && h.states[a.sensor];
  const v = st ? parseFloat(st.state) : NaN;
  return Number.isFinite(v) ? `Akku ${Math.round(v)} %` : "";
};

const seen = (c) => (c.online ? "verbunden" : c.last ? `zuletzt ${relTime(new Date(c.last * 1000).toISOString())}` : "");

function clientRow(h, c, me) {
  const r = roleOf(c), on = CL.open === c.id;
  const sub = [seen(c), c.user, `${ROLE_TXT[r]}${c.role ? "" : " (am Gerät gewählt)"}`, (c.cfg || {}).design && (c.cfg.design === "bisher" ? DESIGN_TXT.bisher : `Design ${DESIGN_TXT[c.cfg.design]}`), akkuLevel(h, c)].filter(Boolean).map(esc).join(" · ");
  return `<div class="srow walldev cl${c.online ? " on" : ""}" data-cl-row="${esc(c.id)}"><span class="lbl">${icon(ROLE_ICON[r])} ${esc(c.name || "Gerät")}${c.id === me ? " <b>· dieses Gerät</b>" : ""}<small class="st">${sub}</small></span>
    <button class="pbtn${on ? " primary" : ""}" data-act="s-cl-edit" data-cl="${esc(c.id)}">${icon(on ? "mdi:chevron-up" : "mdi:pencil")}${on ? "Schließen" : "Bearbeiten"}</button></div>${on ? clientEditor(h, c) : ""}`;
}

function clientEditor(h, c) {
  const C = c.cfg || {}, W = C.wallpanel || {}, A = C.akku || {}, sug = A.sensor ? "" : akkuSuggest(h, c.name), local = ROLE_TXT[roleOf({ local: c.local })];
  const opt = (v, t, cur) => `<option value="${esc(v)}" ${cur === v ? "selected" : ""}>${esc(t)}</option>`;
  const num = (k, label, hint) => `<div class="srow"><span class="lbl">${label}<small>${hint}</small></span><input class="inp s" type="number" min="0" data-clf="w.${k}" value="${W[k] ?? ""}" placeholder="wie alle"></div>`;
  const std = C.std === true ? "1" : C.std === false ? "0" : "";
  const nd = W.night_dim === true ? "1" : W.night_dim === false ? "0" : "";
  const bf = W.big_font === true ? "1" : W.big_font === false ? "0" : "";
  return `<div class="cledit" data-cl-edit="${esc(c.id)}">
    <div class="srow"><span class="lbl">Name</span><input class="inp w" data-clf="name" maxlength="60" value="${esc(c.name || "")}"></div>
    <div class="srow"><span class="lbl">Rolle<small>Vorgabe gewinnt gegen die Wahl am Gerät und <code>?wandpanel=</code> / <code>?echo=</code></small></span><select class="inp" data-clf="role">
      ${opt("", `Am Gerät gewählt (${local})`, c.role || "")}${Object.entries(ROLE_TXT).map(([k, t]) => opt(k, t, c.role || "")).join("")}</select></div>
    <div class="srow"><span class="lbl">Startseite</span><select class="inp" data-clf="start">${opt("", "Wie für alle", C.start || "")}${VIEWS.map(([k, t]) => opt(k, t, OLD_START[C.start] || C.start || "")).join("")}</select></div>
    <div class="srow"><span class="lbl">Design<small>„3D-Haus“ braucht ein Hauspaket (Haus → Hauspaket), ohne gilt „Dunkel“</small></span><select class="inp" data-clf="design">${opt("", "Standard (3D-Haus, Echo Show: Dunkel)", C.design || "")}${DESIGNS.map(([k, t]) => opt(k, t, C.design || "")).join("")}</select></div>
    <div class="srow"><span class="lbl">Beim Öffnen von Home Assistant<small>Standard-Dashboard dieses Browsers; Profil und Vorgabe für alle gehen vor</small></span><select class="inp" data-clf="std">
      ${opt("", "Nicht festlegen", std)}${opt("1", "Haus Visualisierung", std)}${opt("0", "Übersicht", std)}</select></div>
    <div class="fl-title">Als Wandpanel (leer = wie für alle Wandpanels)</div>
    ${num("saver_min", "Bildschirmschoner nach", "Minuten; 0 = nie")}
    ${num("black_min", "Danach schwarz nach", "Minuten; 0 = nie")}
    ${num("return_min", "Zurück zur Startseite nach", "Minuten; 0 = nie")}
    <div class="srow"><span class="lbl">Nachts dunkler</span><select class="inp" data-clf="w.night_dim">${opt("", "Wie für alle", nd)}${opt("1", "An", nd)}${opt("0", "Aus", nd)}</select></div>
    <div class="srow"><span class="lbl">Große Schrift</span><select class="inp" data-clf="w.big_font">${opt("", "Wie für alle", bf)}${opt("1", "An", bf)}${opt("0", "Aus", bf)}</select></div>
    <div class="srow"><span class="lbl">Bewegungsmelder am Gerät<small>leer = wie für alle</small></span><input class="inp w" list="dl-motion" data-clf="w.wake_entity" value="${esc(W.wake_entity || "")}" placeholder="binary_sensor.…"></div>
    <div class="fl-title">Akku-Schonladen (Gerät mit Akku, z. B. iPad)</div>
    <p class="hint">Lädt nur zwischen den Schwellen statt dauernd: unter „Laden ab“ schaltet die Steckdose ein, ab „Laden bis“ aus. Ist der Akku-Sensor nicht erreichbar oder der Akku unter 10 %, wird immer geladen. Den Akkustand liefert die Home-Assistant-App auf dem Gerät (Safari kennt ihn nicht). Leer = aus.</p>
    <div class="srow"><span class="lbl">Akku-Sensor<small>${sug ? "Vorschlag aus dem Gerätenamen" : "z. B. sensor.ipad_battery_level"}</small></span><input class="inp w" list="dl-akku-sensor" data-clf="a.sensor" value="${esc(A.sensor || sug)}" placeholder="sensor.…_battery_level"></div>
    <div class="srow"><span class="lbl">Ladesteckdose<small>schaltbare Steckdose am Netzteil</small></span><input class="inp w" list="dl-akku-switch" data-clf="a.switch" value="${esc(A.switch || "")}" placeholder="switch.…"></div>
    <div class="srow"><span class="lbl">Laden ab<small>Prozent; einschalten darunter</small></span><input class="inp s" type="number" min="10" max="90" data-clf="a.on" value="${A.on ?? AKKU_ON}"></div>
    <div class="srow"><span class="lbl">Laden bis<small>Prozent; ausschalten ab hier</small></span><input class="inp s" type="number" min="15" max="100" data-clf="a.off" value="${A.off ?? AKKU_OFF}"></div>
    ${roleOf(c) === "echo" ? `<div class="fl-title">Silk-Wächter (Notlösung)</div>
    <p class="hint">Ist der Echo 3 Minuten nicht verbunden (Silk eingefroren, beendet oder von Alexa verdeckt), schickt Home Assistant über den Alexa Media Player „öffne Silk“, danach höchstens alle 15 Minuten, bis er sich wieder meldet. Leer = aus.</p>
    <div class="srow"><span class="lbl">Alexa-Gerät<small>media_player des Echo (Alexa Media Player)</small></span><input class="inp w" list="dl-echo-player" data-clf="silk_player" value="${esc(C.silk_player || "")}" placeholder="media_player.…"></div>` : ""}
    ${logHTML(c)}
    <div class="srow clbtns"><button class="pbtn primary" data-act="s-cl-save" data-cl="${esc(c.id)}">${icon("mdi:check")}Übernehmen</button>
      <button class="pbtn" data-act="s-cl-reload" data-cl="${esc(c.id)}"${c.online ? "" : " disabled"}>${icon("mdi:refresh")}Neu laden</button>
      <button class="pbtn${CL.sure === c.id ? " danger" : ""}" data-act="s-cl-delete" data-cl="${esc(c.id)}">${icon("mdi:delete-outline")}${CL.sure === c.id ? "Wirklich entfernen?" : "Entfernen"}</button></div>
  </div>`;
}

const LOG_ICON = { start: "mdi:restart", verbunden: "mdi:lan-connect", getrennt: "mdi:lan-disconnect", verdeckt: "mdi:eye-off-outline", audio: "mdi:music-note", info: "mdi:information-outline",
  eingefroren: "mdi:snowflake", netz: "mdi:wifi-off", waechter: "mdi:shield-refresh-outline", panel: "mdi:loading" };
const logTime = (ts) => new Date(ts * 1000).toLocaleString("de-DE", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });

const LOG_TXT = { verbunden: "Verbunden", getrennt: "Verbindung getrennt" };
const fullTime = (ts) => new Date(ts * 1000).toLocaleString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", second: "2-digit" });

/** Ganzes Diagnose-Protokoll eines Geräts als Textdatei (älteste zuerst, mit Sekunden und Art), zum Weitergeben. */
function logText(c) {
  const head = [`Diagnose-Protokoll ${c.name || c.id}`, `Geräte-ID: ${c.id}`, `Browser: ${c.ua || "?"}`, `Exportiert: ${fullTime(Date.now() / 1000)}`, ""];
  const rows = (c.log || []).map((e) => `${fullTime(e.ts)}  ${e.kind.padEnd(11)}  ${e.kind in LOG_TXT ? e.text || LOG_TXT[e.kind] : e.text}`);
  return head.concat(rows).join("\n") + "\n";
}

function logDownload(c) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([logText(c)], { type: "text/plain;charset=utf-8" }));
  const d = new Date(), z = (n) => String(n).padStart(2, "0");
  a.download = `protokoll-${String(c.name || c.id).replace(/[^\wäöüÄÖÜß-]+/g, "-")}-${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}-${z(d.getHours())}${z(d.getMinutes())}.txt`;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

/** Diagnose-Protokoll (nur Echo Show), neueste zuerst. */
function logHTML(c) {
  const log = c.log || [];
  if (!log.length && roleOf(c) !== "echo") return "";
  const rows = log.slice().reverse().map((e) => `<li class="cllog-${esc(e.kind)}">${icon(LOG_ICON[e.kind] || LOG_ICON.info)}<b>${esc(logTime(e.ts))}</b> ${esc(e.kind in LOG_TXT ? e.text || LOG_TXT[e.kind] : e.text)}</li>`).join("");
  return `<div class="fl-title">Diagnose-Protokoll (Echo Show)</div>
    <p class="hint">Hilft, wenn sich Silk beendet: „Silk neu geöffnet“ heißt, der Browser war zu; dahinter steht, was die Seite zuletzt davor tat.</p>
    ${rows ? `<ul class="cllog">${rows}</ul>` : `<p class="hint">Noch keine Einträge.</p>`}
    ${rows ? `<div class="srow"><button class="pbtn" data-act="s-cl-logexport" data-cl="${esc(c.id)}">${icon("mdi:download")}Protokoll exportieren</button>
      <button class="pbtn" data-act="s-cl-logclear" data-cl="${esc(c.id)}">${icon("mdi:broom")}Protokoll leeren</button></div>` : ""}`;
}

/** Abschnitt im Reiter „Geräte“. */
function clientsHTML(p, D) {
  clientsLoad(p);
  const me = clientId(), items = CL.items, h = p._hass;
  const opts = (list) => list.map((e) => `<option value="${esc(e)}">`).join("");
  const dl = CL.open ? `<datalist id="dl-akku-sensor">${opts(akkuSensors(h))}</datalist><datalist id="dl-akku-switch">${opts(Object.keys((h && h.states) || {}).filter((e) => e.startsWith("switch.")))}</datalist><datalist id="dl-echo-player">${opts(Object.keys((h && h.states) || {}).filter((e) => e.startsWith("media_player.")))}</datalist>` : "";
  const disp = (D.displays || []).map((d) => `<div class="srow walldev cl"><span class="lbl">${icon("mdi:tablet")} ${esc(d.name || d.id)}<small>ESP32-Wanddisplay · einstellen unter „Wanddisplays“</small></span></div>`).join("");
  const list = items === null ? `<p class="hint">Lädt …</p>`
    : items.length ? items.map((c) => clientRow(h, c, me)).join("") : `<p class="hint">Noch kein Gerät angemeldet.</p>`;
  return `<div class="set glass" data-sec="clients"><h2>${icon("mdi:devices")}Verbundene Geräte ${instant("sofort, ohne Speichern")}</h2>
    <p class="hint">Alle Browser, die die Visualisierung geöffnet haben (iPad, Wandpanel, Echo Show, Handy), auch ohne Administrator-Zugang. Hier legst du fest, was ein Gerät ist und wie es sich verhält; das Gerät übernimmt es sofort. Neue Geräte erscheinen von selbst, alte bleiben, bis du sie entfernst. Löscht ein Browser seine Daten, erscheint er als neues Gerät.</p>
    <style>.cledit{margin:0 0 12px 14px;padding-left:12px;border-left:2px solid rgba(127,127,127,.35)}.clbtns{flex-wrap:wrap;gap:8px}.cllog{list-style:none;margin:4px 0 8px;padding:0;max-height:320px;overflow:auto;font-size:13px}.cllog li{display:flex;gap:6px;align-items:flex-start;padding:3px 0;border-bottom:1px solid rgba(127,127,127,.15)}.cllog ha-icon{--mdc-icon-size:16px;flex:none;opacity:.7}.cllog b{flex:none;font-weight:600}.cllog-start{color:var(--hv-accent,#8fd0ff)}</style>
    <div class="cllist">${list}${disp}</div>${dl}
    <div class="srow"><button class="pbtn" data-act="s-cl-refresh">${icon("mdi:refresh")}Liste aktualisieren</button></div></div>`;
}

/** Kurzinfo in der Überschrift. */
function clientsSummary() {
  if (!CL.items) return "";
  const on = CL.items.filter((c) => c.online).length;
  return `${CL.items.length} ${CL.items.length === 1 ? "Gerät" : "Geräte"}${on ? ` · ${on} verbunden` : ""}`;
}

/** Werte des Editors lesen. */
function readEditor(root, id) {
  const box = root.querySelector(`[data-cl-edit="${CSS.escape(id)}"]`);
  if (!box) return null;
  const val = (k) => { const el = box.querySelector(`[data-clf="${k}"]`); return el ? String(el.value).trim() : ""; };
  const wall = {};
  for (const k of ["saver_min", "black_min", "return_min"]) { const v = val(`w.${k}`); if (v !== "" && Number.isFinite(Number(v))) wall[k] = Math.max(0, Math.round(Number(v))); }
  if (val("w.night_dim")) wall.night_dim = val("w.night_dim") === "1";
  if (val("w.big_font")) wall.big_font = val("w.big_font") === "1";
  if (val("w.wake_entity")) wall.wake_entity = val("w.wake_entity");
  const akku = {};
  if (val("a.sensor") && val("a.switch")) {
    akku.sensor = val("a.sensor"); akku.switch = val("a.switch");
    for (const k of ["on", "off"]) { const v = val(`a.${k}`); if (v !== "" && Number.isFinite(Number(v))) akku[k] = Math.round(Number(v)); }
  }
  const cfg = { ...(val("start") ? { start: val("start") } : {}), ...(val("design") ? { design: val("design") } : {}), ...(val("std") ? { std: val("std") === "1" } : {}), ...(Object.keys(wall).length ? { wallpanel: wall } : {}), ...(akku.sensor ? { akku } : {}), ...(val("silk_player") ? { silk_player: val("silk_player") } : {}) };
  return { name: val("name"), role: val("role") || null, cfg };
}

/** Klicks im Abschnitt (data-act „s-cl-…“); true = erledigt. */
async function clientAction(p, act, t) {
  const h = p._hass, id = t.dataset.cl;
  const redraw = () => { p._dirty = true; p._flush(); };
  try {
    if (act === "s-cl-refresh") { clientsLoad(p, true); return true; }
    if (act === "s-cl-edit") { CL.open = CL.open === id ? null : id; CL.sure = null; redraw(); return true; }
    if (act === "s-cl-save") {
      const v = readEditor(p.shadowRoot, id);
      if (!v) return true;
      const r = await h.callWS({ type: `${DOMAIN}/client_set`, client: id, name: v.name, role: v.role, cfg: v.cfg });
      CL.items = r.clients; CL.at = Date.now(); CL.open = null;
      p._toast("Übernommen"); redraw(); return true;
    }
    if (act === "s-cl-design") {
      // Darstellung → Design: nur dieses Gerät, übrige Vorgaben bleiben
      if (!p._client) { p._toast("Gerät ist noch nicht angemeldet, bitte gleich noch einmal"); return true; }
      const cfg = { ...(p._client.cfg || {}) };
      if (t.dataset.v) cfg.design = t.dataset.v; else delete cfg.design;
      const r = await h.callWS({ type: `${DOMAIN}/client_set`, client: clientId(), cfg });
      CL.items = r.clients; CL.at = Date.now();
      return true;
    }
    if (act === "s-cl-logexport") {
      // frisch holen, damit auch Einträge seit dem Öffnen dabei sind
      const r = await h.callWS({ type: `${DOMAIN}/clients` });
      CL.items = r.clients || []; CL.at = Date.now();
      const c = CL.items.find((x) => x.id === id);
      if (c) logDownload(c);
      return true;
    }
    if (act === "s-cl-logclear") {
      const r = await h.callWS({ type: `${DOMAIN}/client_log_clear`, client: id });
      CL.items = r.clients; CL.at = Date.now(); redraw(); return true;
    }
    if (act === "s-cl-reload") {
      const r = await h.callWS({ type: `${DOMAIN}/client_reload`, client: id });
      p._toast(r.online ? "Gerät lädt neu" : "Gerät ist gerade nicht verbunden"); return true;
    }
    if (act === "s-cl-delete") {
      if (CL.sure !== id) { CL.sure = id; redraw(); return true; }
      const r = await h.callWS({ type: `${DOMAIN}/client_delete`, client: id });
      CL.items = r.clients; CL.at = Date.now(); CL.open = null; CL.sure = null;
      p._toast("Gerät entfernt"); redraw(); return true;
    }
  } catch (err) {
    p._toast(`Ändern fehlgeschlagen: ${err && err.message ? err.message : err}`);
    return true;
  }
  return false;
}

export { applyClient, clientAction, clientId, clientsHTML, clientsSummary, clientSubscribe, clientWall, startView };
