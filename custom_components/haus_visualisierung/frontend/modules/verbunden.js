/* Haus Visualisierung – Verbundene Geräte (Backend: clients.py).
 * Jeder Browser mit dem Panel erzeugt einmal eine Geräte-ID (localStorage „hv-client-id“) und meldet sich damit an.
 * Das Abo liefert die Vorgaben des Admins: Rolle (normal / Wandpanel / Echo Show), Startseite, Standard-Dashboard und
 * Abweichungen vom Wandpanel. Vorgaben gewinnen; ohne Vorgabe (Rolle null) gilt weiter, was der Browser selbst gewählt hat.
 * In den Einstellungen (nur Admins) listet der Abschnitt „Verbundene Geräte“ alle Geräte samt Wanddisplays. */

import { DOMAIN } from "./version.js";
import { esc, icon, instant, NAV, relTime } from "./grundlagen.js";
import { deviceDefault, deviceDefaultIsMe } from "./standard.js";

const ID_KEY = "hv-client-id";
const ROLE_TXT = { normal: "Normal", wall: "Wandpanel", echo: "Echo Show" };
const ROLE_ICON = { normal: "mdi:monitor-cellphone", wall: "mdi:tablet-dashboard", echo: "mdi:amazon-alexa" };
const VIEWS = [["overview", "Übersicht"], ...NAV.slice(1).filter(([k]) => k !== "automationen")];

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
    if (msg.config) applyClient(p, msg.config);
  }, { type: `${DOMAIN}/client_subscribe`, client: clientId(), ua: clientUA().slice(0, 500), local })
    .catch((err) => console.warn("Haus Visualisierung: Anmeldung des Geräts fehlgeschlagen", err));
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

/** Lokaler Schalter am Admin-Gerät: als Vorgabe übernehmen, damit Liste und Gerät übereinstimmen. */
function clientRoleFromLocal(p) {
  const h = p._hass;
  if (!h || !h.user || !h.user.is_admin) return;
  const role = p._echoIsOn() ? "echo" : p._wallIsOn() ? "wall" : "normal";
  h.callWS({ type: `${DOMAIN}/client_set`, client: clientId(), role })
    .then((r) => { CL.items = r.clients; CL.at = Date.now(); })
    .catch(() => { /* noch nicht angemeldet: zählt die lokale Wahl */ });
}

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
const seen = (c) => (c.online ? "verbunden" : c.last ? `zuletzt ${relTime(new Date(c.last * 1000).toISOString())}` : "");

function clientRow(c, me) {
  const r = roleOf(c), on = CL.open === c.id;
  const sub = [seen(c), c.user, `${ROLE_TXT[r]}${c.role ? "" : " (am Gerät gewählt)"}`].filter(Boolean).map(esc).join(" · ");
  return `<div class="srow walldev cl${c.online ? " on" : ""}" data-cl-row="${esc(c.id)}"><span class="lbl">${icon(ROLE_ICON[r])} ${esc(c.name || "Gerät")}${c.id === me ? " <b>· dieses Gerät</b>" : ""}<small>${sub}</small></span>
    <button class="pbtn${on ? " primary" : ""}" data-act="s-cl-edit" data-cl="${esc(c.id)}">${icon(on ? "mdi:chevron-up" : "mdi:pencil")}${on ? "Schließen" : "Bearbeiten"}</button></div>${on ? clientEditor(c) : ""}`;
}

function clientEditor(c) {
  const C = c.cfg || {}, W = C.wallpanel || {}, local = ROLE_TXT[roleOf({ local: c.local })];
  const opt = (v, t, cur) => `<option value="${esc(v)}" ${cur === v ? "selected" : ""}>${esc(t)}</option>`;
  const num = (k, label, hint) => `<div class="srow"><span class="lbl">${label}<small>${hint}</small></span><input class="inp s" type="number" min="0" data-clf="w.${k}" value="${W[k] ?? ""}" placeholder="wie alle"></div>`;
  const std = C.std === true ? "1" : C.std === false ? "0" : "";
  const nd = W.night_dim === true ? "1" : W.night_dim === false ? "0" : "";
  return `<div class="cledit" data-cl-edit="${esc(c.id)}">
    <div class="srow"><span class="lbl">Name</span><input class="inp w" data-clf="name" maxlength="60" value="${esc(c.name || "")}"></div>
    <div class="srow"><span class="lbl">Rolle<small>Vorgabe gewinnt gegen die Wahl am Gerät und <code>?wandpanel=</code> / <code>?echo=</code></small></span><select class="inp" data-clf="role">
      ${opt("", `Am Gerät gewählt (${local})`, c.role || "")}${Object.entries(ROLE_TXT).map(([k, t]) => opt(k, t, c.role || "")).join("")}</select></div>
    <div class="srow"><span class="lbl">Startseite</span><select class="inp" data-clf="start">${opt("", "Wie für alle", C.start || "")}${VIEWS.map(([k, t]) => opt(k, t, C.start || "")).join("")}</select></div>
    <div class="srow"><span class="lbl">Beim Öffnen von Home Assistant<small>Standard-Dashboard dieses Browsers; Profil und Vorgabe für alle gehen vor</small></span><select class="inp" data-clf="std">
      ${opt("", "Nicht festlegen", std)}${opt("1", "Haus Visualisierung", std)}${opt("0", "Übersicht", std)}</select></div>
    <div class="fl-title">Als Wandpanel (leer = wie für alle Wandpanels)</div>
    ${num("saver_min", "Bildschirmschoner nach", "Minuten; 0 = nie")}
    ${num("black_min", "Danach schwarz nach", "Minuten; 0 = nie")}
    ${num("return_min", "Zurück zur Startseite nach", "Minuten; 0 = nie")}
    <div class="srow"><span class="lbl">Nachts dunkler</span><select class="inp" data-clf="w.night_dim">${opt("", "Wie für alle", nd)}${opt("1", "An", nd)}${opt("0", "Aus", nd)}</select></div>
    <div class="srow"><span class="lbl">Bewegungsmelder am Gerät<small>leer = wie für alle</small></span><input class="inp w" list="dl-motion" data-clf="w.wake_entity" value="${esc(W.wake_entity || "")}" placeholder="binary_sensor.…"></div>
    <div class="srow clbtns"><button class="pbtn primary" data-act="s-cl-save" data-cl="${esc(c.id)}">${icon("mdi:check")}Übernehmen</button>
      <button class="pbtn" data-act="s-cl-reload" data-cl="${esc(c.id)}"${c.online ? "" : " disabled"}>${icon("mdi:refresh")}Neu laden</button>
      <button class="pbtn${CL.sure === c.id ? " danger" : ""}" data-act="s-cl-delete" data-cl="${esc(c.id)}">${icon("mdi:delete-outline")}${CL.sure === c.id ? "Wirklich entfernen?" : "Entfernen"}</button></div>
  </div>`;
}

/** Abschnitt im Reiter „Wandpanel & Displays“. */
function clientsHTML(p, D) {
  clientsLoad(p);
  const me = clientId(), items = CL.items;
  const disp = (D.displays || []).map((d) => `<div class="srow walldev cl"><span class="lbl">${icon("mdi:tablet")} ${esc(d.name || d.id)}<small>ESP32-Wanddisplay · einstellen unter „Wanddisplays“</small></span></div>`).join("");
  const list = items === null ? `<p class="hint">Lädt …</p>`
    : items.length ? items.map((c) => clientRow(c, me)).join("") : `<p class="hint">Noch kein Gerät angemeldet.</p>`;
  return `<div class="set glass" data-sec="clients"><h2>${icon("mdi:devices")}Verbundene Geräte ${instant("sofort, ohne Speichern")}</h2>
    <p class="hint">Alle Browser, die die Visualisierung geöffnet haben (iPad, Wandpanel, Echo Show, Handy), auch ohne Administrator-Zugang. Hier legst du fest, was ein Gerät ist und wie es sich verhält; das Gerät übernimmt es sofort. Neue Geräte erscheinen von selbst, alte bleiben, bis du sie entfernst. Löscht ein Browser seine Daten, erscheint er als neues Gerät.</p>
    <style>.cledit{margin:0 0 12px 14px;padding-left:12px;border-left:2px solid rgba(127,127,127,.35)}.clbtns{flex-wrap:wrap;gap:8px}</style>
    <div class="cllist">${list}${disp}</div>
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
  if (val("w.wake_entity")) wall.wake_entity = val("w.wake_entity");
  const cfg = { ...(val("start") ? { start: val("start") } : {}), ...(val("std") ? { std: val("std") === "1" } : {}), ...(Object.keys(wall).length ? { wallpanel: wall } : {}) };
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

export { applyClient, clientAction, clientId, clientRoleFromLocal, clientsHTML, clientsSummary, clientSubscribe, clientWall, startView };
