/* Haus Visualisierung – Kameras: Anbindung an UniFi Protect und die Integration „Protect Visualisierung“ (eigenes Repository, falls installiert).
 * Karte „Kameras“ auf der Seite Sicherheit: die Kamera-Kacheln wie bisher, dazu Status (wie viele Kameras erreichbar)
 * und – mit der Protect Visualisierung – die letzten Erkennungen sowie Sprünge auf deren Seiten
 * (/protect/live, /protect/ereignisse, je Kamera /protect/live/<Kamera> bzw. /protect/ereignisse/<Kamera>).
 * Erkennung der Kameras über die Plattform `unifiprotect` wie kameras.py im Backend. Ohne Protect zählen die Kamera-Kacheln
 * der Seite, der Privatsphäre-Schalter ist frei wählbar (`kameras.switches`, sonst automatisch über `autoSwitch`).
 * Warnungen (Kamera offline, alle nicht erreichbar, Festplatte) und die Kopplung des Privatsphäre-Modus an den Hausmodus
 * macht nur das Backend. */

import { DEFAULT_LAYOUT, esc, icon, setHtml, setText } from "./grundlagen.js";
import { tileHTML } from "./bausteine.js";
import { defCss, useCss } from "./stile.js";

/* Stile dieses Moduls (kommen erst in die Seite, wenn es etwas anzeigt) */
const STIL = defCss("kameras", `
/* Kameras (Karte auf der Seite Sicherheit, kameras.js) */
.kam.off .kams{color:var(--hv-warm);font-weight:600}
.kamjump{display:flex;flex-wrap:wrap;gap:6px}
.kamev{padding:0 16px 14px}
.dense .kamev{padding:0 12px 12px}
.kamevh{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:6px;font-size:12px;color:var(--hv-dim);padding:4px 2px;border-bottom:1px solid var(--hv-line);margin-bottom:4px}
.kamevl{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:6px}
.kamr{display:flex;align-items:center;gap:10px;min-width:0;background:var(--hv-surface-2);border:0;border-radius:12px;padding:6px;color:inherit;font:inherit;text-align:left;cursor:pointer}
.kamth{width:64px;height:40px;flex:none;object-fit:cover;border-radius:8px;display:grid;place-items:center;background:var(--hv-surface-2);color:var(--hv-dim)}
.kamx{min-width:0}
.kamx b{display:flex;align-items:center;gap:4px;font-size:13px;font-weight:500}
.kamx b ha-icon{--mdc-icon-size:15px;color:var(--hv-dim)}
.kamx small{display:block;color:var(--hv-dim);font-size:11.5px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.kammsg{display:flex;align-items:center;gap:8px;color:var(--hv-dim);font-size:13px;padding:6px 2px;grid-column:1/-1}
`);

const PV_PANEL = "protect";
const PV_PLATFORM = "unifiprotect";
const TTL = 60 * 1000;           // Erkennungen höchstens jede Minute neu abfragen
const EV_MAX = 6;
/* Arten der Protect-Ereignisse → Text und Symbol */
const KIND = {
  person: ["Person", "mdi:walk"], vehicle: ["Fahrzeug", "mdi:car"], animal: ["Tier", "mdi:paw"], package: ["Paket", "mdi:package-variant-closed"],
  ring: ["Klingel", "mdi:doorbell-video"], licensePlate: ["Kennzeichen", "mdi:card-text-outline"], face: ["Gesicht", "mdi:face-recognition"],
  audio: ["Geräusch", "mdi:waveform"], motion: ["Bewegung", "mdi:motion-sensor"],
};

const pvPanel = (h) => !!(h && h.panels && h.panels[PV_PANEL]);
/** Adresse einer Seite der Protect Visualisierung, optional für eine Kamera (Protect-ID, Entität oder Name). */
const pvPath = (view, cam) => `/${PV_PANEL}/${view}${cam ? `/${encodeURIComponent(cam)}` : ""}`;

/* Kamera-Entitäten von Protect, eine je Kamera (hohe vor mittlerer vor niedriger Auflösung, ohne Paketkamera/insecure);
   nur neu gesucht, wenn sich die Registrierung ändert */
let _ents = null, _cams = [];
function protectCams(h) {
  if (!h || !h.entities) return [];
  if (h.entities === _ents) return _cams;
  _ents = h.entities;
  const rank = (id) => (/insecure|package|paket/i.test(id) ? 9 : /high|hoch/i.test(id) ? 0 : /medium|mittel/i.test(id) ? 1 : /low|niedrig/i.test(id) ? 2 : 3);
  const best = new Map();
  for (const e of Object.values(h.entities)) {
    if (e.platform !== PV_PLATFORM || !e.entity_id.startsWith("camera.") || e.hidden || rank(e.entity_id) === 9) continue;
    const k = e.device_id || e.entity_id, cur = best.get(k);
    if (!cur || rank(e.entity_id) < rank(cur)) best.set(k, e.entity_id);
  }
  _cams = [...best.values()].sort();
  return _cams;
}

/* Ohne Protect: Schalter am Gerät der Kamera mit „privacy“/„privat“ in Entität oder Schlüssel (wie generic_entities) */
const PRIV_RE = /privac|privat/i;
function autoSwitch(h, cam) {
  const ents = (h && h.entities) || {}, dev = (ents[cam] || {}).device_id;
  if (!dev) return "";
  return Object.values(ents).filter((e) => e.device_id === dev && e.entity_id.startsWith("switch.") && (PRIV_RE.test(e.entity_id) || PRIV_RE.test(e.translation_key || "")))
    .map((e) => e.entity_id).sort()[0] || "";
}

/** Ohne Protect: je Gerät eine Kamera (die kürzeste Entität, wie generic_entities), sortiert. */
function oneCamPerDevice(h, list) {
  const best = new Map();
  for (const c of list) {
    const k = ((h.entities || {})[c] || {}).device_id || c, cur = best.get(k);
    if (!cur || c.length < cur.length || (c.length === cur.length && c < cur)) best.set(k, c);
  }
  return [...best.values()].sort();
}

/** Einstellungen der Karte; null = ausgeschaltet (dann die einfachen Kacheln wie früher). */
function camCfg(L) {
  const K = { ...DEFAULT_LAYOUT.kameras, ...((L && L.kameras) || {}) };
  return K.enabled === false ? null : K;
}

/** Karte „Kameras“ mit den Kacheln `pairs` ([Bereich, Entität]); leer ohne Kameras. Nur bei eingeschalteter Karte (camCfg). */
function camCardHTML(h, pairs, dense) {
  useCss(STIL);
  if (!pairs.length) return "";
  const tiles = pairs.map(([a, e]) => tileHTML(h, e, a, dense ? {} : { sub: a.name })).join("");
  const pv = pvPanel(h);
  const jumps = pv ? `<span class="kamjump">${[["live", "Live", "mdi:cctv"], ["ereignisse", "Ereignisse", "mdi:timeline-clock-outline"]]
    .map(([v, t, ic]) => `<button class="pbtn sm" data-act="link" data-path="${pvPath(v)}" title="Protect: ${t}">${icon(ic)}<span>${t}</span></button>`).join("")}</span>` : "";
  const ev = (j) => (pv ? `<div class="kamev"><div class="kamevh"><span>Letzte Erkennungen</span>${j}</div><div class="kamevl"><div class="kammsg">${icon("mdi:loading", "spin")}Lade …</div></div></div>` : "");
  // Kompakt wie die bisherigen Kacheln: Überschrift über der Karte, Sprünge bei den Erkennungen; Komfort: Abschnitt mit Kopf
  if (dense) return `<div class="kam" data-u="kameras"><div class="secttitle">${icon("mdi:cctv")}Kameras<span class="gc kams"></span></div>
    <div class="glass"><div class="tiles">${tiles}</div>${ev(jumps)}</div></div>`;
  return `<div class="section glass kam" data-u="kameras"><div class="shead">${icon("mdi:cctv")}<span class="st">Kameras</span><span class="gc kams"></span><span class="sp"></span>${jumps}</div>
    <div class="tiles">${tiles}</div>${ev("")}</div>`;
}

/** Entitäten, deren Änderung den Status der Karte neu zeichnet (Erreichbarkeit). */
const camWatch = (el, h) => { const p = protectCams(h); return p.length ? p : [...el.querySelectorAll(".tiles > [data-u=\"tile\"]")].map((t) => t.dataset.eid); };

/* Erkennungen von heute und gestern über die Protect Visualisierung (ohne reine Bewegung) */
const EV = { at: 0, data: null, err: "", loading: false, names: null };
function evLoad(h, cb) {
  if (EV.loading || (EV.data && Date.now() - EV.at < TTL)) return;
  EV.loading = true;
  const end = new Date(), start = new Date(end); start.setDate(start.getDate() - 1); start.setHours(0, 0, 0, 0);
  const info = EV.names ? Promise.resolve(null) : h.callWS({ type: "protect_visualisierung/info" }).catch(() => null);
  Promise.all([info, h.callWS({ type: "protect_visualisierung/events", start: start.toISOString(), end: end.toISOString(), include_motion: false, limit: EV_MAX, thumb_width: 160 })])
    .then(([i, r]) => {
      if (i) EV.names = Object.fromEntries((i.cameras || []).map((c) => [c.id, { name: c.name, entity: c.entity }]));
      EV.data = (r && r.events) || []; EV.err = "";
    })
    .catch((err) => { EV.err = (err && err.message) || "nicht erreichbar"; EV.data = EV.data || null; })
    .finally(() => { EV.at = Date.now(); EV.loading = false; cb(); });
}

const hhmm = (ms) => new Date(ms).toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });

function evRowsHTML(h, list) {
  useCss(STIL);
  if (!list.length) return `<div class="kammsg">${icon("mdi:sleep")}Heute und gestern nichts erkannt.</div>`;
  const today = new Date().toDateString();
  return list.map((e) => {
    const k = (e.kinds || []).find((x) => KIND[x]) || e.type;
    const [txt, ic] = KIND[k] || [k || "Ereignis", "mdi:cctv"];
    const cam = (EV.names && EV.names[e.camera_id]) || {}, st = cam.entity && h.states[cam.entity];
    const name = cam.name || (st && st.attributes.friendly_name) || "Kamera";
    const when = `${new Date(e.start).toDateString() === today ? "" : "gestern "}${hhmm(e.start)}`;
    return `<button class="kamr" data-act="link" data-path="${esc(pvPath("ereignisse", e.camera_id))}" title="In Protect ansehen">
      ${e.thumb ? `<img class="kamth" loading="lazy" alt="" src="${esc(e.thumb)}">` : `<span class="kamth">${icon(ic)}</span>`}
      <span class="kamx"><b>${icon(ic)}${esc(txt)}</b><small>${esc(name)} · ${when}</small></span></button>`;
  }).join("");
}

function updateKam(el, ctx) {
  useCss(STIL);
  const h = ctx._hass;
  const cams = [...el.querySelectorAll(".tiles > [data-u=\"tile\"]")].map((t) => t.dataset.eid);
  const list = protectCams(h).length ? protectCams(h) : cams;
  const on = list.filter((e) => h.states[e] && h.states[e].state !== "unavailable").length;
  setText(el, ".kams", list.length ? (on === list.length ? `${on} online` : `${on} von ${list.length} online`) : "");
  el.classList.toggle("off", on < list.length);
  const box = el.querySelector(".kamevl");
  if (!box) return;
  evLoad(h, () => { if (el.isConnected) updateKam(el, ctx); });
  if (!EV.data) {
    if (EV.err) setHtml(box, `<div class="kammsg">${icon("mdi:cctv-off")}Erkennungen nicht abrufbar (${esc(EV.err)}).</div>`);
    return;
  }
  if (el._ev !== EV.at) { el._ev = EV.at; setHtml(box, evRowsHTML(h, EV.data)); }
}

export { autoSwitch, oneCamPerDevice, camCardHTML, camCfg, camWatch, protectCams, pvPanel, pvPath, updateKam };
