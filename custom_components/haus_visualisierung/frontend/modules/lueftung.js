/* Haus Visualisierung – Lüftung: Anbindung an die Integration „Lüftung CW300“ (eigenes Repository, falls installiert).
 * Erkennung über die Plattform und die festen Schlüssel (translation_key) der Entitäten, wie lueftung.py im Backend;
 * bei echter Anlage und Simulation gilt die echte. Kleine Karte auf der Klima-Seite (Stellwert, Modus, Temperaturen,
 * Bypass, Filter) mit Sprüngen auf die Ansichten der Lüftungsseite. Störung und Filterwechsel meldet nur das Backend
 * (Warnregel „Lüftung“; den Filter standardmäßig als Wartungsaufgabe, wartung.js), ebenso die Kopplung an den Hausmodus. Dazu eine kurze Karte rechts in der Übersicht (Modus,
 * Stellwert, Außenluft, Filter, Störung), Klick auf die Lüftungsseite bzw. die Klima-Seite. */

import { DEFAULT_LAYOUT, esc, icon, isOn, NF0, NF1, num, setText } from "./grundlagen.js";
import { sideCardHTML, sideRow } from "./heizung.js";
import { defCss, useCss } from "./stile.js";

/* Stile dieses Moduls (kommen erst in die Seite, wenn es etwas anzeigt) */
const STIL = defCss("lueftung", `
/* ====== Übersicht-Varianten ====== */
.erow.lv-mode ha-icon,.erow.lv-out ha-icon{color:var(--hv-cool)}
/* Lüftung (Karte auf der Klima-Seite, lueftung.js) */
.lv .lvst{background:none;border:0;padding:0;color:inherit;font:inherit;text-align:left;cursor:pointer}
.lv .lvst.on b{color:var(--hv-cool)}
.lvfil{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;margin-top:12px}
.lvfil .socbar{flex:1 1 120px}
.lvfl{display:flex;align-items:center;gap:6px;background:none;border:0;padding:0;color:var(--hv-dim);font:inherit;font-size:13px;cursor:pointer}
.lvfil.due .lvfl{color:var(--hv-warm)}
.lvfil.due .socbar em{background:var(--hv-warm)}
.lvjump{display:flex;flex-wrap:wrap;gap:6px;justify-content:flex-end;margin-top:12px}
`);

const LV_PANEL = "lueftung-cw300";
const LV_PLATFORM = "lueftung_cw300";
/* Ansichten der Lüftungsseite (Adresse /lueftung-cw300/<ansicht>) */
const LV_VIEWS = [["uebersicht", "Übersicht", "mdi:view-dashboard-outline"], ["einstellungen", "Einstellungen", "mdi:tune-variant"]];
const LV_MODES = { aus: "Aus", abwesend: "Abwesend", normal: "Normal", intensiv: "Intensiv", stosslueften: "Stoßlüften", manuell: "Manuell" };
/* Was die Karte zeigt (Schlüssel der Entitäten in der Lüftungs-Integration) */
const LV_KEYS = ["modus", "stellwert", "temperatur_aussenluft", "temperatur_abluft", "abluftlufter_lauft", "storung_abluftlufter",
  "filter_wechseln", "filter_laufzeit", "filter_wechselintervall", "bypass_offnen", "bypass_automatik", "filter_zurucksetzen", "stossluften_ende"];

/* Entitäten je Schlüssel; nur neu gesucht, wenn sich die Registrierung ändert */
let _ents = null, _devs = null, _vent = {};
function ventEntities(h) {
  if (!h || !h.entities) return {};
  if (h.entities === _ents && h.devices === _devs) return _vent;
  _ents = h.entities; _devs = h.devices;
  const by = new Map();
  for (const e of Object.values(h.entities)) {
    if (e.platform !== LV_PLATFORM || !e.translation_key) continue;
    const k = e.device_id || "";
    if (!by.has(k)) by.set(k, {});
    by.get(k)[e.translation_key] = e.entity_id;
  }
  const sim = (d) => { const x = h.devices && h.devices[d]; return x && x.model && /Simulation/.test(x.model) ? 1 : 0; };
  const first = [...by.keys()].sort((a, b) => sim(a) - sim(b) || a.localeCompare(b))[0];
  _vent = first === undefined ? {} : by.get(first);
  return _vent;
}

/** Karte der Lüftung: Entitäten je Schlüssel; null, wenn ausgeschaltet oder keine Anlage da ist. */
function ventCfg(h, L) {
  const V = { ...DEFAULT_LAYOUT.lueftung, ...((L && L.lueftung) || {}) };
  if (V.enabled === false || !h || !h.states) return null;
  const E = ventEntities(h);
  if (!E.modus || !h.states[E.modus]) return null;
  const c = {};
  for (const k of LV_KEYS) if (E[k] && h.states[E[k]]) c[k] = E[k];
  return c;
}
const ventWatch = (c) => (c ? Object.values(c) : []);
const lvPanel = (h) => !!(h && h.panels && h.panels[LV_PANEL]);

function ventCardHTML(c, h) {
  useCss(STIL);
  if (!c) return "";
  const jumps = lvPanel(h) ? `<span class="lvjump">${LV_VIEWS.map(([id, t, ic]) => `<button class="pbtn" data-act="link" data-path="/${LV_PANEL}/${id}" title="Lüftung: ${esc(t)}">${icon(ic)}${esc(t)}</button>`).join("")}</span>` : "";
  return `<div class="glass tech lv" data-u="lueftung"><div class="techh">${icon("mdi:hvac")}<span>Lüftung</span><span class="techs"></span></div><div class="lvbody"></div>${jumps}</div>`;
}

const deg = (v) => (v === null ? "–" : `${NF1.format(v)}°`);
const hhmm = (iso) => { const d = new Date(iso); return Number.isNaN(d.getTime()) ? "" : d.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" }); };

function updateVent(el, ctx) {
  useCss(STIL);
  const c = ctx._model.lueftung, h = ctx._hass;
  if (!c) return;
  const S = (k) => (c[k] ? h.states[c[k]] : null);
  const sig = ventWatch(c).map((e) => { const s = h.states[e]; return s ? s.state : ""; }).join(";");
  if (el._sig === sig) return;
  el._sig = sig;
  const ms = S("modus"), mode = ms ? ms.state : "";
  const pct = num(S("stellwert")), out = num(S("temperatur_aussenluft")), exh = num(S("temperatur_abluft"));
  const fault = isOn(S("storung_abluftlufter")), running = c.abluftlufter_lauft ? isOn(S("abluftlufter_lauft")) : null;
  const bypass = isOn(S("bypass_offnen")), auto = isOn(S("bypass_automatik"));
  const fh = num(S("filter_laufzeit")), fmax = num(S("filter_wechselintervall")), due = isOn(S("filter_wechseln"));
  const boost = mode === "stosslueften" && S("stossluften_ende") ? hhmm(S("stossluften_ende").state) : "";
  const modeTxt = (LV_MODES[mode] || mode) + (boost ? ` bis ${boost}` : "");
  const stat = (lbl, val, sub = "", cls = "", eid = "") => `<button class="cts lvst${cls ? ` ${cls}` : ""}" data-act="more" data-eid="${esc(eid)}"><small>${lbl}</small><b>${val}</b>${sub ? `<em>${sub}</em>` : ""}</button>`;
  const opts = ms ? (ms.attributes.options || []).filter((o) => o !== "manuell" || o === mode) : [];
  const fp = fh !== null && fmax ? Math.max(0, Math.min(100, (fh / fmax) * 100)) : null;
  el.classList.toggle("fault", fault);
  el.querySelector(".lvbody").innerHTML = `
    <div class="ctstats">
      ${stat("Stellwert", pct === null ? "–" : `${NF0.format(pct)} %`, esc(modeTxt), "", c.stellwert || c.modus)}
      ${c.temperatur_aussenluft ? stat("Außenluft", deg(out), "", "", c.temperatur_aussenluft) : ""}
      ${c.temperatur_abluft ? stat("Abluft", deg(exh), "", "", c.temperatur_abluft) : ""}
      ${c.bypass_offnen ? stat("Bypass", bypass ? "offen" : "zu", auto ? "Automatik" : "von Hand", bypass ? "on" : "", c.bypass_offnen) : ""}
    </div>
    ${opts.length ? `<div class="wbmodes" role="group" aria-label="Lüftungsmodus">${opts.map((o) => `<button class="altab sm${mode === o ? " on" : ""}" data-act="select-opt" data-eid="${esc(c.modus)}" data-opt="${esc(o)}" aria-pressed="${mode === o}"><span>${esc(LV_MODES[o] || o)}</span></button>`).join("")}</div>` : ""}
    ${fp !== null ? `<div class="lvfil${due ? " due" : ""}"><button class="lvfl" data-act="more" data-eid="${esc(c.filter_laufzeit)}">${icon("mdi:air-filter")}<span>Filter ${NF0.format(fh)} von ${NF0.format(fmax)} h${due ? " · wechseln" : ""}</span></button>
      <i class="socbar"><em style="width:${fp.toFixed(1)}%"></em></i>
      ${due && c.filter_zurucksetzen ? `<button class="pbtn" data-act="run" data-eid="${esc(c.filter_zurucksetzen)}" data-confirm="always">${icon("mdi:restore")}<span>Filter zurücksetzen</span></button>` : ""}</div>` : ""}`;
  setText(el, ".techs", fault ? "Störung" : running === false ? "Lüfter aus" : modeTxt);
}

/* ---------- Karte rechts in der Übersicht ---------- */
const ventSideHTML = (c, h) => (c ? sideCardHTML("lueftside", "mdi:hvac", "Lüftung", lvPanel(h) ? `/${LV_PANEL}` : "", "klima") : "");

function updateVentSide(el, ctx) {
  useCss(STIL);
  const c = ctx._model.lueftung, h = ctx._hass;
  if (!c) return;
  const S = (k) => (c[k] ? h.states[c[k]] : null);
  const sig = ventWatch(c).map((e) => { const s = h.states[e]; return s ? s.state : ""; }).join(";");
  if (el._sig === sig) return;
  el._sig = sig;
  const ms = S("modus"), mode = ms ? ms.state : "";
  const pct = num(S("stellwert")), out = num(S("temperatur_aussenluft"));
  const fault = isOn(S("storung_abluftlufter")), running = c.abluftlufter_lauft ? isOn(S("abluftlufter_lauft")) : null;
  const fh = num(S("filter_laufzeit")), fmax = num(S("filter_wechselintervall")), due = isOn(S("filter_wechseln"));
  const boost = mode === "stosslueften" && S("stossluften_ende") ? hhmm(S("stossluften_ende").state) : "";
  const rows = [];
  if (fault) rows.push(sideRow("warn", "mdi:alert-circle-outline", "Störung", "Abluftlüfter"));
  rows.push(sideRow("lv-mode", "mdi:fan", esc(LV_MODES[mode] || mode || "Lüftung"), pct === null ? "–" : `${NF0.format(pct)} %`, boost ? `bis ${boost}` : running === false ? "Lüfter aus" : ""));
  if (c.temperatur_aussenluft) rows.push(sideRow("lv-out", "mdi:thermometer", "Außenluft", deg(out)));
  if (due) rows.push(sideRow("lv-filter warn", "mdi:air-filter", "Filter", "wechseln"));
  else if (fh !== null && fmax) rows.push(sideRow("lv-filter", "mdi:air-filter", "Filter", `${NF0.format(Math.max(0, fmax - fh))} h`, "noch"));
  el.classList.toggle("fault", fault);
  el.querySelector(".srows").innerHTML = rows.join("");
  setText(el, ".sides", fault ? "Störung" : "");
}

export { lvPanel, LV_MODES, updateVent, updateVentSide, ventCardHTML, ventCfg, ventEntities, ventSideHTML, ventWatch };
