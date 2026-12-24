/* Haus Visualisierung – Lüftung: Integration „Lüftung CW300“ (eigenes Repository) oder jede andere Lüftung über frei
 * zugeordnete Entitäten, wie lueftung.py im Backend. Je Schlüssel (translation_key der CW300): eingestellt
 * (lueftung.ents) → CW300 (bei echter Anlage und Simulation die echte) → Label „Haus Lüftung“ (Domäne, Geräteklasse,
 * Name). Modus als select/input_select oder fan (Voreinstellungen); welche Option Aus/Abwesend/Normal/Intensiv/Stoßlüften
 * ist, steht in lueftung.modes, sonst geschätzt (MODE_GUESS). Kleine Karte auf der Klima-Seite (Stellwert, Modus,
 * Temperaturen, Bypass, Filter) mit Sprüngen auf die Ansichten der Lüftungsseite (nur mit CW300-Panel). Störung und
 * Filterwechsel meldet nur das Backend (Warnregel „Lüftung“; den Filter standardmäßig als Wartungsaufgabe, wartung.js),
 * ebenso die Kopplung an den Hausmodus. Dazu eine kurze Karte rechts in der Übersicht (Modus, Stellwert, Außenluft,
 * Filter, Störung), Klick auf die Lüftungsseite bzw. die Klima-Seite. */

import { DEFAULT_LAYOUT, esc, icon, isOn, NF0, NF1, num, setText } from "./grundlagen.js";
import { labelled } from "./erkennung.js";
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
.lvfil.due .socbar em,.lvfil.bald .socbar em{background:var(--hv-warm)}
.lvjump{display:flex;flex-wrap:wrap;gap:6px;justify-content:flex-end;margin-top:12px}
`);

const FILTER_BALD = 0.1;  // Balken gelb in den letzten 10 % des Intervalls (wie „Demnächst“ auf der Seite Pflege)
const LV_PANEL = "lueftung-cw300";
const LV_PLATFORM = "lueftung_cw300";
const LV_LABEL = "haus_lueftung";
/* Ansichten der Lüftungsseite (Adresse /lueftung-cw300/<ansicht>) */
const LV_VIEWS = [["uebersicht", "Übersicht", "mdi:view-dashboard-outline"], ["einstellungen", "Einstellungen", "mdi:tune-variant"]];
const LV_MODES = { aus: "Aus", abwesend: "Abwesend", normal: "Normal", intensiv: "Intensiv", stosslueften: "Stoßlüften", manuell: "Manuell" };
/* Feste Modi (wie MODES in lueftung.py) und Schätzung der Option nach dem Namen (klein geschrieben, genau so) */
const MODES = ["aus", "abwesend", "normal", "intensiv", "stosslueften"];
const MODE_GUESS = {
  aus: ["aus", "off", "stop", "standby", "stufe 0", "level 0", "0"],
  abwesend: ["abwesend", "away", "urlaub", "holiday", "vacation", "absent", "low", "niedrig", "eco", "stufe 1", "level 1", "1"],
  normal: ["normal", "auto", "automatik", "home", "zuhause", "medium", "mittel", "stufe 2", "level 2", "2"],
  intensiv: ["intensiv", "boost", "high", "hoch", "max", "party", "stufe 3", "level 3", "3"],
  stosslueften: ["stosslueften", "stoßlüften", "stosslüften", "stoßlueften"],
};
/* Frei zuordenbare Entitäten (wie KEYS in lueftung.py): Schlüssel, Name, Hinweis */
const LV_FIELDS = [
  ["modus", "Modus", "Auswahl (select/input_select) oder Lüfter (fan) mit Voreinstellungen"],
  ["stellwert", "Stellwert", "% (Sensor oder number); bei einem Lüfter sonst dessen Prozentwert"],
  ["temperatur_aussenluft", "Außenluft", "Temperatur"],
  ["temperatur_abluft", "Abluft", "Temperatur"],
  ["storung_abluftlufter", "Störung", "binary_sensor; Alarm nach einer Minute"],
  ["filter_wechseln", "Filter wechseln", "binary_sensor"],
  ["filter_laufzeit", "Filterlaufzeit", "Sensor in h"],
  ["filter_wechselintervall", "Filter-Wechselintervall", "h (Sensor oder number)"],
  ["filter_zurucksetzen", "Filter zurücksetzen", "Taste (button/input_button)"],
  ["stossluften", "Stoßlüften starten", "Taste oder Skript, optional"],
  ["stossluften_ende", "Stoßlüften bis", "Zeitpunkt (Sensor), optional"],
  ["bypass_offnen", "Bypass offen", "binary_sensor, optional"],
];
/* Was die Karte zeigt (Schlüssel der Entitäten in der Lüftungs-Integration) */
const LV_KEYS = ["modus", "stellwert", "temperatur_aussenluft", "temperatur_abluft", "abluftlufter_lauft", "storung_abluftlufter",
  "filter_wechseln", "filter_laufzeit", "filter_wechselintervall", "bypass_offnen", "bypass_automatik", "filter_zurucksetzen", "stossluften_ende"];

const RE = { modus: /mod|stufe|level|betrieb|preset/i, pctNot: /feucht|humid|filter|bypass|batt/i, aussen: /au(ß|ss)en|outdoor|outside|frischluft|fresh|ansaug|intake/i,
  abluft: /abluft|extract|return/i, fault: /st(ö|oe)r|fehler|fault|error|alarm/i, filter: /filter/i, interval: /intervall|interval/i,
  remain: /rest|remain|verbleib|intervall|interval/i, boost: /sto(ß|ss)|boost/i, end: /ende|end|bis|until/i, bypass: /bypass/i };

/** Entitäten mit dem Label „Haus Lüftung“ den Schlüsseln zuordnen (wie guess_labelled in lueftung.py). */
function guessLabelled(h, ids) {
  const out = {}, used = new Set();
  const cands = ids.map((e) => { const a = (h.states[e] && h.states[e].attributes) || {}; return [e, `${e} ${a.friendly_name || ""}`, a]; });
  const take = (key, ok) => { if (out[key]) return; const c = cands.find(([e, n, a]) => !used.has(e) && ok(e, n, a)); if (c) { out[key] = c[0]; used.add(c[0]); } };
  const d = (e) => e.split(".")[0];
  const temp = (a) => a.device_class === "temperature" || a.unit_of_measurement === "°C" || a.unit_of_measurement === "°F";
  take("modus", (e, n) => ["select", "input_select"].includes(d(e)) && RE.modus.test(n));
  take("modus", (e) => ["select", "input_select"].includes(d(e)));
  take("modus", (e) => d(e) === "fan");
  take("storung_abluftlufter", (e, n, a) => d(e) === "binary_sensor" && !RE.filter.test(n) && (a.device_class === "problem" || RE.fault.test(n)));
  take("filter_wechseln", (e, n) => d(e) === "binary_sensor" && RE.filter.test(n));
  take("filter_wechselintervall", (e, n) => ["sensor", "number", "input_number"].includes(d(e)) && RE.filter.test(n) && RE.interval.test(n));
  take("filter_laufzeit", (e, n, a) => d(e) === "sensor" && RE.filter.test(n) && a.unit_of_measurement === "h" && !RE.remain.test(n));
  take("filter_zurucksetzen", (e, n) => ["button", "input_button"].includes(d(e)) && RE.filter.test(n));
  take("stossluften", (e, n) => ["button", "input_button", "script"].includes(d(e)) && RE.boost.test(n));
  take("stossluften_ende", (e, n, a) => d(e) === "sensor" && a.device_class === "timestamp" && (RE.boost.test(n) || RE.end.test(n)));
  take("bypass_offnen", (e, n) => d(e) === "binary_sensor" && RE.bypass.test(n));
  take("temperatur_aussenluft", (e, n, a) => d(e) === "sensor" && temp(a) && RE.aussen.test(n));
  take("temperatur_abluft", (e, n, a) => d(e) === "sensor" && temp(a) && RE.abluft.test(n));
  take("stellwert", (e, n, a) => ["sensor", "number", "input_number"].includes(d(e)) && a.unit_of_measurement === "%" && !["humidity", "battery"].includes(a.device_class) && !RE.pctNot.test(n));
  return out;
}

/* Einstellungen der Lüftung: zuletzt gesehenes Layout, für Aufrufer ohne Layout (ventCfg kommt mit jedem Modell) */
let _V = null;
const vCfg = (L) => (L ? L.lueftung || {} : _V || {});

/* CW300-Entitäten je Schlüssel; nur neu gesucht, wenn sich die Registrierung ändert */
let _ents = null, _devs = null, _cw = {};
function cw300(h) {
  if (h.entities === _ents && h.devices === _devs) return _cw;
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
  _cw = first === undefined ? {} : by.get(first);
  return _cw;
}

/** Entitäten der Lüftung je Schlüssel: eingestellt → CW300 → Label „Haus Lüftung“. L optional (sonst das zuletzt gesehene). */
function ventEntities(h, L) {
  if (!h || !h.entities) return {};
  const V = vCfg(L), cfg = V.ents || {}, lab = labelled(h, LV_LABEL);
  const out = { ...cw300(h) };
  if (lab.length) for (const [k, e] of Object.entries(guessLabelled(h, lab))) if (!out[k]) out[k] = e;
  for (const [k] of LV_FIELDS) if (cfg[k] && h.states[cfg[k]]) out[k] = cfg[k];
  return out;
}
/** CW300-Entität? (Texte wie „Störung Abluftlüfter“ und das Panel nur dann) */
const isCw300 = (h, e) => !!(e && h && h.entities && h.entities[e] && h.entities[e].platform === LV_PLATFORM);

/* ---------- Modus ---------- */
const isFan = (st) => !!st && st.entity_id.startsWith("fan.");
/** Wählbare Optionen (bei fan: „aus“ plus Voreinstellungen) */
const modeOptions = (st) => (!st ? [] : isFan(st) ? ["aus", ...(st.attributes.preset_modes || []).map(String)] : (st.attributes.options || []).map(String));
const curOption = (st) => (!st ? null : isFan(st) ? (st.state === "off" ? "aus" : st.attributes.preset_mode || st.state) : st.state);
/** Fester Modus → Option der Anlage (eingestellt, sonst geschätzt; wie mode_map in lueftung.py) */
function modeMap(st, names = {}) {
  const opts = modeOptions(st), out = {};
  for (const m of MODES) if (typeof names[m] === "string" && opts.includes(names[m])) out[m] = names[m];
  for (const m of MODES) {
    if (out[m]) continue;
    if (isFan(st) && m === "aus") { out[m] = "aus"; continue; }
    const taken = new Set(Object.values(out)), low = new Map(opts.filter((o) => !taken.has(o)).map((o) => [o.toLowerCase(), o]));
    const g = MODE_GUESS[m].find((x) => low.has(x));
    if (g !== undefined) out[m] = low.get(g);
  }
  return out;
}
/** { st, cur (fester Modus oder die Option), map (Modus → Option), back (Option → Modus) } */
function ventMode(h, E, L) {
  const st = E && E.modus ? h.states[E.modus] : null, map = modeMap(st, vCfg(L).modes || {});
  const back = Object.fromEntries(Object.entries(map).map(([k, v]) => [v, k])), o = curOption(st);
  return { st, cur: o === null ? null : back[o] || o, map, back };
}
/** Anzeigename einer Option: fester Modus auf Deutsch, sonst die Option selbst */
const optName = (M, o) => LV_MODES[M.back[o]] || LV_MODES[o] || o;
/** data-Attribute eines Knopfs, der die Option setzt (select-opt in basis.js kann select, input_select und fan) */
const optAttrs = (eid, o) => `data-act="select-opt" data-eid="${esc(eid)}" data-opt="${esc(o)}"`;

/** Karte der Lüftung: Entitäten je Schlüssel; null, wenn ausgeschaltet oder keine Anlage da ist. */
function ventCfg(h, L) {
  const V = { ...DEFAULT_LAYOUT.lueftung, ...((L && L.lueftung) || {}) };
  if (L) _V = L.lueftung || {};
  if (V.enabled === false || !h || !h.states) return null;
  const E = ventEntities(h, L);
  if (!E.modus || !h.states[E.modus]) return null;
  const c = {};
  for (const k of LV_KEYS) if (E[k] && h.states[E[k]]) c[k] = E[k];
  return c;
}
const ventWatch = (c) => (c ? Object.values(c) : []);
/* Signatur zum Neuzeichnen; bei einem Lüfter zählen Voreinstellung und Prozentwert mit */
const ventSig = (h, c) => ventWatch(c).map((e) => { const s = h.states[e]; return !s ? "" : isFan(s) ? `${s.state}|${s.attributes.preset_mode}|${s.attributes.percentage}` : s.state; }).join(";");
const lvPanel = (h) => !!(h && h.panels && h.panels[LV_PANEL]);

function ventCardHTML(c, h) {
  useCss(STIL);
  if (!c) return "";
  const jumps = lvPanel(h) ? `<span class="lvjump">${LV_VIEWS.map(([id, t, ic]) => `<button class="pbtn" data-act="link" data-path="/${LV_PANEL}/${id}" title="Lüftung: ${esc(t)}">${icon(ic)}${esc(t)}</button>`).join("")}</span>` : "";
  return `<div class="glass tech lv" data-u="lueftung"><div class="techh">${icon("mdi:hvac")}<span>Lüftung</span><span class="techs"></span></div><div class="lvbody"></div>${jumps}</div>`;
}

/** Stellwert in %: eigene Entität, sonst bei einem Lüfter (fan) dessen Prozentwert */
const ventPct = (h, c) => {
  if (c.stellwert) return num(h.states[c.stellwert]);
  const st = h.states[c.modus];
  return isFan(st) && st.state === "on" && Number.isFinite(st.attributes.percentage) ? st.attributes.percentage : null;
};
const deg = (v) => (v === null ? "–" : `${NF1.format(v)}°`);
const hhmm = (iso) => { const d = new Date(iso); return Number.isNaN(d.getTime()) ? "" : d.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" }); };

function updateVent(el, ctx) {
  useCss(STIL);
  const c = ctx._model.lueftung, h = ctx._hass;
  if (!c) return;
  const S = (k) => (c[k] ? h.states[c[k]] : null);
  const sig = ventSig(h, c);
  if (el._sig === sig) return;
  el._sig = sig;
  const M = ventMode(h, c), ms = M.st, mode = M.cur || "";
  const pct = ventPct(h, c), out = num(S("temperatur_aussenluft")), exh = num(S("temperatur_abluft"));
  const fault = isOn(S("storung_abluftlufter")), running = c.abluftlufter_lauft ? isOn(S("abluftlufter_lauft")) : null;
  const bypass = isOn(S("bypass_offnen")), auto = isOn(S("bypass_automatik"));
  const fh = num(S("filter_laufzeit")), fmax = num(S("filter_wechselintervall")), due = isOn(S("filter_wechseln"));
  const boost = mode === "stosslueften" && S("stossluften_ende") ? hhmm(S("stossluften_ende").state) : "";
  const modeTxt = (LV_MODES[mode] || mode) + (boost ? ` bis ${boost}` : "");
  const stat = (lbl, val, sub = "", cls = "", eid = "") => `<button class="cts lvst${cls ? ` ${cls}` : ""}" data-act="more" data-eid="${esc(eid)}"><small>${lbl}</small><b>${val}</b>${sub ? `<em>${sub}</em>` : ""}</button>`;
  const cur = curOption(ms), opts = modeOptions(ms).filter((o) => o !== "manuell" || o === cur);
  const fp = fh !== null && fmax ? Math.max(0, Math.min(100, (fh / fmax) * 100)) : null;
  el.classList.toggle("fault", fault);
  el.querySelector(".lvbody").innerHTML = `
    <div class="ctstats">
      ${stat("Stellwert", pct === null ? "–" : `${NF0.format(pct)} %`, esc(modeTxt), "", c.stellwert || c.modus)}
      ${c.temperatur_aussenluft ? stat("Außenluft", deg(out), "", "", c.temperatur_aussenluft) : ""}
      ${c.temperatur_abluft ? stat("Abluft", deg(exh), "", "", c.temperatur_abluft) : ""}
      ${c.bypass_offnen ? stat("Bypass", bypass ? "offen" : "zu", auto ? "Automatik" : "von Hand", bypass ? "on" : "", c.bypass_offnen) : ""}
    </div>
    ${opts.length ? `<div class="wbmodes" role="group" aria-label="Lüftungsmodus">${opts.map((o) => `<button class="altab sm${cur === o ? " on" : ""}" ${optAttrs(c.modus, o)} aria-pressed="${cur === o}"><span>${esc(optName(M, o))}</span></button>`).join("")}</div>` : ""}
    ${fp !== null ? `<div class="lvfil${due ? " due" : fmax - fh <= fmax * FILTER_BALD ? " bald" : ""}"><button class="lvfl" data-act="more" data-eid="${esc(c.filter_laufzeit)}">${icon("mdi:air-filter")}<span>Filter ${NF0.format(fh)} von ${NF0.format(fmax)} h${due ? " · wechseln" : ""}</span></button>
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
  const sig = ventSig(h, c);
  if (el._sig === sig) return;
  el._sig = sig;
  const M = ventMode(h, c), mode = M.cur || "";
  const pct = ventPct(h, c), out = num(S("temperatur_aussenluft"));
  const fault = isOn(S("storung_abluftlufter")), running = c.abluftlufter_lauft ? isOn(S("abluftlufter_lauft")) : null;
  const fh = num(S("filter_laufzeit")), fmax = num(S("filter_wechselintervall")), due = isOn(S("filter_wechseln"));
  const boost = mode === "stosslueften" && S("stossluften_ende") ? hhmm(S("stossluften_ende").state) : "";
  const rows = [];
  if (fault) rows.push(sideRow("warn", "mdi:alert-circle-outline", "Störung", isCw300(h, c.storung_abluftlufter) ? "Abluftlüfter" : ""));
  rows.push(sideRow("lv-mode", "mdi:fan", esc(LV_MODES[mode] || mode || "Lüftung"), pct === null ? "–" : `${NF0.format(pct)} %`, boost ? `bis ${boost}` : running === false ? "Lüfter aus" : ""));
  if (c.temperatur_aussenluft) rows.push(sideRow("lv-out", "mdi:thermometer", "Außenluft", deg(out)));
  if (due) rows.push(sideRow("lv-filter warn", "mdi:air-filter", "Filter", "wechseln"));
  else if (fh !== null && fmax) rows.push(sideRow("lv-filter", "mdi:air-filter", "Filter", `${NF0.format(Math.max(0, fmax - fh))} h`, "noch"));
  el.classList.toggle("fault", fault);
  el.querySelector(".srows").innerHTML = rows.join("");
  setText(el, ".sides", fault ? "Störung" : "");
}

export { curOption, FILTER_BALD, isCw300, LV_FIELDS, lvPanel, LV_MODES, MODES, modeMap, modeOptions, optAttrs, optName, updateVent, updateVentSide, ventCardHTML, ventCfg, ventEntities, ventMode, ventPct, ventSideHTML, ventWatch };
