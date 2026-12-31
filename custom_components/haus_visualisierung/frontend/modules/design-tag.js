/* Haus Visualisierung – Tagesrückblick am 3D-Haus (Übersicht): Der Knopf „Rückblick“ blendet unten am Haus eine Leiste ein.
 * Mit dem Regler oder per Abspielen läuft der Tag ab: Licht, Rollos, Autos, Wetter, Sonnenstand und Strom stehen am Haus so,
 * wie sie damals waren. Tageweise bis TAGE Tage zurück, Daten aus dem Recorder von Home Assistant.
 * Die Aktualisierer der Bühne merken davon nichts: Sie bekommen statt des Panels eine Sicht darauf mit den Zuständen von
 * damals (blick; dort steht unter _damals der Zeitpunkt). Eingehängt ist das in bindungen.js (AM_HAUS).
 * Zustand am Panel: p._tag = { tag (Mitternacht), i (Schritt), live, daten, spuren, ereignisse, fehler, timer, nr }. */

import { ansicht, autoWatch, autoWeg } from "./buehne.js";
import { areaPath, energyIds, energyNow, energyWatch } from "./energie.js";
import { esc, icon, isOn, setHtml, setIcon, setText, UPD } from "./grundlagen.js";
import { weihnachtWatch } from "./jahreszeit.js";
import { position, rolloRaeume, rolloStand, rolloWatch, standText } from "./rollos.js";
import { energySoc } from "./solar.js";
import { defCss, useCss } from "./stile.js";
import { trendPath, tsMs } from "./verlauf.js";
import { weatherIdOf } from "./wetter.js";

const TAGE = 7, SCHRITT = 5 * 60000, TAKT = 100;   // Abspielen: ein Tag in knapp 30 s
const LUECKE = 15 * 60000;                          // so lange gilt ein Mittelwert ohne neueren weiter
const RUHE = 5 * 60000;                             // ohne Bedienung zurück zu „jetzt“ (Wandpanel)
const FAHRT = 3 * 60000;                            // Meldungen eines Rollos in diesem Abstand sind eine Fahrt
/** Bindungen der Übersicht, die am Haus den Stand von damals zeigen */
const AM_HAUS = ["dzst", "dzraum", "dzpv", "dzen", "dzsum"];

const STIL = defCss("design-tag", `
/* Eine Zeile unten am Haus: Abspielen, Uhrzeit mit letzter Änderung, Spuren des Tages, Tag; hochkant und am Handy zwei Zeilen */
.dzq{display:grid;grid-template-columns:auto auto minmax(0,1fr) auto;grid-template-areas:"steuer text spuren tag";align-items:center;gap:0 16px;padding:10px 14px;border-radius:26px;background:rgba(20,21,38,.72);box-shadow:inset 0 0 0 1px rgba(255,255,255,.13),0 18px 50px rgba(5,6,18,.35);min-width:0}
.app.blur .dzq{-webkit-backdrop-filter:blur(28px) saturate(1.5);backdrop-filter:blur(28px) saturate(1.5)}
.dzq button{flex:none;display:grid;place-items:center;width:44px;height:44px;border-radius:50%}.dzq button:hover{background:var(--hv-surface-2)}.dzq button[disabled]{opacity:.3;pointer-events:none}.dzq ha-icon{--mdc-icon-size:24px}
.dzq .dzqp{background:#fff;color:#1A1B2E}.dzq .dzqp:hover{background:#fff}
.dzqo,.dzqt{display:flex;align-items:center;gap:2px}.dzqo{grid-area:steuer}.dzqt{grid-area:tag}
.dzqx{grid-area:text;width:216px;min-width:0}.dzqz{display:block;font-size:26px;font-weight:500;letter-spacing:-1px;line-height:1.1;font-variant-numeric:tabular-nums}
.dzqe{display:flex;align-items:center;gap:6px;font-size:14px;line-height:1.3;color:var(--hv-dim)}.dzqe span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.dzqe ha-icon{--mdc-icon-size:17px;flex:none;color:var(--f)}
.dzqd{min-width:82px;text-align:center;font-size:16px;font-weight:600;white-space:nowrap}
/* Spuren des Tages: Strom als Kurve, darunter Licht, Rollos und Autos; der unsichtbare Regler liegt darüber */
.dzqv{grid-area:spuren;min-width:0}
.dzqs{position:relative;height:52px;border-radius:6px}.dzqs:has(:focus-visible){outline:2px solid #fff;outline-offset:4px}
.dzqs svg{position:absolute;left:0;top:0;width:100%;height:30px;display:block}
.dzqs path{fill:none;stroke-width:2;vector-effect:non-scaling-stroke;stroke-linejoin:round}.dzqs .pv{stroke:var(--hv-warm)}.dzqs .use{stroke:#7DB7FF}.dzqs .fl{stroke:none;fill:var(--hv-warm);opacity:.28}
.dzqs i{position:absolute;height:5px;border-radius:3px;background:var(--f)}
.dzqs i.li{top:33px;--f:#C98F2E}.dzqs i.ro{top:40px;width:5px;margin-left:-2.5px;--f:#B9A4FF}.dzqs i.au{top:47px;--f:var(--hv-ok)}
.dzqs .dzqj{top:-3px;bottom:-3px;height:auto;width:2px;margin-left:-1px;background:#fff;box-shadow:0 0 0 1px rgba(0,0,0,.35)}
.dzqs input{position:absolute;inset:-6px -8px;width:calc(100% + 16px);height:calc(100% + 12px);margin:0;opacity:0;cursor:pointer}
.dzqa{display:flex;justify-content:space-between;margin-top:3px;font-size:12px;line-height:1.1;color:var(--hv-dim);font-variant-numeric:tabular-nums}
.dzql{display:none;flex-wrap:wrap;gap:2px 14px;margin-top:6px;font-size:13px;color:var(--hv-dim)}.dzql span::before{content:"";display:inline-block;width:8px;height:8px;margin-right:6px;border-radius:50%;background:var(--f)}
/* Über der Navigation: sie schwebt unten links, auch am Wandpanel */
.app:not(.narrow):not(.f-hoch) .dzh.d3>.dzq{position:absolute;z-index:3;left:36px;right:36px;bottom:96px}
/* Das Haus rückt etwas nach oben, damit die Autos vor der Leiste stehen; die Energie-Karte ebenso */
.app:not(.narrow):not(.f-hoch) main .dzh.d3.ueber:has(>.dzq)>.dzbild{-webkit-mask-image:linear-gradient(#000 calc(100% - 180px),transparent calc(100% - 24px));mask-image:linear-gradient(#000 calc(100% - 180px),transparent calc(100% - 24px))}
.app:not(.narrow):not(.f-hoch) .dzh.d3:has(>.dzq)>.dzbild .dzst{transform:translateY(-20px)}
.app:not(.narrow):not(.f-hoch) .dzh.d3:has(>.dzq)>.dzen{bottom:196px}
/* Solange die Leiste offen ist, weichen Knöpfe und Karten, die nur jetzt gelten */
.app .dzh.d3:has(>.dzq)>:is(.dzschnell,.dzgr,.dzmehr){display:none}
.dzh.damals .tonne{opacity:0}
.dzh.damals .dzkopf :is(.clock,.date,.dzpille),.dzh.damals .dzwarn{opacity:.4}
/* Handy: vier Knöpfe nebeneinander, Symbol über dem Text */
.narrow:not(.f-breit) .dzschnell:has(.dzqk) button{flex-direction:column;gap:3px;height:56px;padding:0 2px;font-size:13px}
/* Hochkant und Handy: direkt unter dem Bild, Spuren über die ganze Breite */
:is(.narrow,.f-hoch) .dzq{grid-template-columns:auto minmax(0,1fr) auto;grid-template-areas:"steuer text tag" "spuren spuren spuren";gap:12px 14px;padding:14px 16px;z-index:2}:is(.narrow,.f-hoch) .dzqx{width:auto}:is(.narrow,.f-hoch) .dzql{display:flex}
.app.narrow:not(.f-breit) .dzq{grid-template-columns:auto minmax(0,1fr) auto;grid-template-areas:"zeit tag tag" "steuer text text" "spuren spuren spuren";gap:8px 10px}.narrow:not(.f-breit) .dzqx{display:contents}.narrow:not(.f-breit) .dzqz{grid-area:zeit}.narrow:not(.f-breit) .dzqe{grid-area:text;font-size:15px}.narrow:not(.f-breit) .dzqt{justify-content:flex-end}.narrow:not(.f-breit) .dzqd{min-width:70px;font-size:15px}.narrow:not(.f-breit) .dzqt button{width:40px}
`);
/* ---------- Zeit ---------- */
const mitternacht = (t = Date.now(), plus = 0) => { const d = new Date(t); d.setHours(0, 0, 0, 0); d.setDate(d.getDate() + plus); return d.getTime(); };
const istHeute = (T) => T.tag === mitternacht();
/** Schritte des Tages (Zeitumstellung: 23 oder 25 Stunden) und der letzte schon vergangene */
const schritte = (T) => Math.round((mitternacht(T.tag, 1) - T.tag) / SCHRITT);
const letzter = (T) => (istHeute(T) ? Math.min(schritte(T), Math.floor((Date.now() - T.tag) / SCHRITT)) : schritte(T));
const zeitVon = (T) => (T.live ? Date.now() : T.tag + T.i * SCHRITT);
const HHMM = new Intl.DateTimeFormat("de-DE", { hour: "2-digit", minute: "2-digit" });
const TAG = new Intl.DateTimeFormat("de-DE", { weekday: "short", day: "numeric", month: "numeric" });
const uhr = (T) => (!T.live && T.i >= schritte(T) ? "24:00" : HHMM.format(zeitVon(T)));
const tagName = (T) => (istHeute(T) ? "Heute" : T.tag === mitternacht(Date.now(), -1) ? "Gestern" : TAG.format(T.tag));

/* ---------- Verlauf laden ---------- */
/** Was am Haus zu sehen ist: mit = Verlauf samt Attributen (Helligkeit, Stellung), ohne = nur der Zustand, zahlen = 5-Minuten-Mittel */
function entitaeten(p) {
  const h = p._hass, m = p._model, da = (l) => [...new Set(l)].filter((e) => e && h.states[e]);
  const buehnen = [...p.shadowRoot.querySelectorAll(".dzh .dzst")].map((el) => ansicht(p._layout, el.dataset.ansicht)).filter(Boolean);
  const mit = da([...m.agg.lights, ...rolloRaeume(p).flatMap((x) => x.eids), ...buehnen.flatMap((a) => rolloWatch(p, a))]);
  const rest = da([...m.visibleAreas.flatMap((a) => [a.tempId, ...a.contacts]), ...autoWatch(p), ...(buehnen.some((a) => a.weihnacht) ? weihnachtWatch(p._layout) : []), ...energyWatch(m.energy), weatherIdOf(h, p._layout)]).filter((e) => !mit.includes(e));
  const zahl = (e) => !!h.states[e].attributes.state_class;
  return { mit, ohne: rest.filter((e) => !zahl(e)), zahlen: rest.filter(zahl) };
}
/** Attribute, die am Haus zählen; alles andere (Name, Einheit) bleibt wie jetzt */
const knapp = (a) => { const o = {}; for (const k of ["brightness", "current_position"]) if (a && a[k] !== undefined && a[k] !== null) o[k] = a[k]; return o; };

/** Verlauf eines Tages: Map Entität → { stat, pts: [[Zeit, Zustand, Attribute], …] }, nach Zeit geordnet */
async function hole(p, tag) {
  const h = p._hass, { mit, ohne, zahlen } = entitaeten(p), start = new Date(tag).toISOString();
  const end = new Date(Math.min(Date.now(), mitternacht(tag, 1))).toISOString(), daten = new Map();
  const verlauf = async (ids, attribute) => {
    if (!ids.length) return;
    const r = (await h.callWS({ type: "history/history_during_period", start_time: start, end_time: end, entity_ids: ids, minimal_response: !attribute, no_attributes: !attribute, significant_changes_only: false })) || {};
    for (const e of ids) {
      const pts = (r[e] || []).map((x) => [tsMs(x.lu ?? x.last_updated ?? x.lc ?? x.last_changed), String(x.s ?? x.state), attribute ? knapp(x.a || x.attributes) : null]).filter(([t]) => Number.isFinite(t));
      daten.set(e, { pts: pts.sort((a, b) => a[0] - b[0]) });
    }
  };
  const mittel = async () => {
    let r = {};
    if (zahlen.length) try { r = (await h.callWS({ type: "recorder/statistics_during_period", start_time: start, end_time: end, statistic_ids: zahlen, period: "5minute", types: ["mean"] })) || {}; } catch (err) { r = {}; }
    const fehlt = [];
    for (const e of zahlen) {
      const pts = (r[e] || []).map((x) => [tsMs(x.start), x.mean]).filter(([t, v]) => Number.isFinite(t) && Number.isFinite(v));
      if (pts.length) daten.set(e, { stat: true, pts }); else fehlt.push(e);
    }
    await verlauf(fehlt, false);
  };
  await Promise.all([verlauf(mit, true), verlauf(ohne, false), mittel()]);
  return daten;
}

/** Zustand einer Entität zum Zeitpunkt t */
function zustand(h, daten, e, t) {
  const cur = h.states[e], { pts, stat } = daten.get(e);
  let lo = 0, hi = pts.length - 1, k = -1;
  while (lo <= hi) { const m = (lo + hi) >> 1; if (pts[m][0] <= t) { k = m; lo = m + 1; } else hi = m - 1; }
  // Kein Eintrag bis dahin: seit der ersten Aufzeichnung unverändert, wenn der jetzige Zustand schon so alt ist, sonst unbekannt
  if (k < 0) return Date.parse(cur.last_changed) <= t ? cur : { ...cur, state: "unavailable" };
  const [t0, s, a] = pts[k];
  if (stat && t - t0 > LUECKE) return { ...cur, state: "unavailable" };
  if (!a) return { ...cur, state: String(s) };
  const { brightness, current_position, ...attributes } = cur.attributes;
  return { ...cur, state: s, attributes: { ...attributes, ...a } };
}

/* ---------- Spuren und Ereignisse ---------- */
const ohneAusfall = (l) => l.filter((x) => !["unavailable", "unknown"].includes(x[1]));
/** Verläufe mehrerer Entitäten in einer Reihe: [[Zeit, Entität, Zustand, Attribute], …]; kurze Ausfälle zählen nicht */
const gemischt = (T, eids) => eids.filter((e) => T.daten.has(e)).flatMap((e) => ohneAusfall(T.daten.get(e).pts).map(([t, s, a]) => [t, e, s, a])).sort((a, b) => a[0] - b[0]);

/** Wechsel eines Ja/Nein-Werts über mehrere Entitäten (eine reicht): [[Zeit, an], …] ab Mitternacht */
function wechsel(T, eids, an) {
  const st = new Map(), out = [];
  for (const [t, e, s] of gemischt(T, eids)) {
    st.set(e, an(e, s));
    const v = [...st.values()].some(Boolean);
    if (!out.length || out[out.length - 1][1] !== v) out.push([t, v]);
  }
  return out;
}
/** Ausgangslage um Mitternacht ist kein Ereignis */
const spaeter = (T, l) => l.slice(1).filter(([t]) => t > T.tag + 1000);

function auswerten(p, T) {
  const h = p._hass, m = p._model, bis = Math.min(Date.now(), mitternacht(T.tag, 1)), ev = [], auto = [], licht = [];
  const neu = (t, ic, text, art) => ev.push({ t, ic, text, art });
  const strecken = (l) => l.map(([t, v], i) => (v ? [Math.max(T.tag, t), i + 1 < l.length ? l[i + 1][0] : bis] : null)).filter(Boolean);
  for (const a of m.visibleAreas.filter((x) => x.lights.length)) {
    const l = wechsel(T, a.lights, (e, s) => isOn({ entity_id: e, state: s, attributes: {} }));
    licht.push(...strecken(l));
    spaeter(T, l).forEach(([t, v]) => neu(t, v ? "mdi:lightbulb-on" : "mdi:lightbulb-outline", `Licht ${a.name} ${v ? "an" : "aus"}`, "licht"));
  }
  for (const { a, eids } of rolloRaeume(p)) {
    // Eine Fahrt meldet viele Stellungen: ein Ereignis zu Beginn mit dem Ziel
    const st = {}, wert = () => rolloStand({ states: st }, eids).v;
    let zuletzt = null, fahrt = null;
    const ende = () => { if (fahrt && Math.abs(fahrt.v - fahrt.von) >= 3) neu(fahrt.t, "mdi:window-shutter", `Rollos ${a.name} ${standText({ v: fahrt.v, faehrt: "" })}`, "rollo"); fahrt = null; };
    for (const [t, e, s, at] of gemischt(T, eids)) {
      st[e] = { state: s, attributes: at || {} };
      if (position(st[e]) === null) continue;
      const v = wert();
      if (fahrt && t - fahrt.bis > FAHRT) ende();
      if (t > T.tag + 1000 && zuletzt !== null && v !== zuletzt) { fahrt = fahrt || { t, von: zuletzt }; fahrt.v = v; fahrt.bis = t; }
      zuletzt = v;
    }
    ende();
  }
  const Z = (p._layout.hauspaket || {}).autos || {}, namen = new Map();
  p.shadowRoot.querySelectorAll(".dzh .dzst").forEach((el) => ((ansicht(p._layout, el.dataset.ansicht) || {}).autos || []).forEach((x) => namen.set(x.id, x.name)));
  for (const [id, name] of namen) {
    const eid = (Z[id] || {}).da, l = eid && T.daten.has(eid) ? wechsel(T, [eid], (e, s) => !autoWeg(e, s)) : [];
    auto.push(...strecken(l));
    spaeter(T, l).forEach(([t, v]) => neu(t, v ? "mdi:car" : "mdi:car-arrow-right", `${name} ${v ? "ist da" : "fährt weg"}`, "auto"));
  }
  const wb = (m.tech || {}).wb, c = m.energy;
  if (wb && wb.charging && T.daten.has(wb.charging)) spaeter(T, wechsel(T, [wb.charging], (e, s) => isOn({ entity_id: e, state: s, attributes: {} }))).forEach(([t, v]) => neu(t, "mdi:ev-station", v ? "Wallbox lädt" : "Wallbox fertig", "strom"));
  // Strom je 5 Minuten; dafür genügen die Energie-Sensoren
  const ids = c ? [...new Set([...energyIds(c), ...energyWatch(c)])].filter((e) => T.daten.has(e)) : [], pv = [], use = [], wh = [0];
  let voll = null;
  for (let k = 0; c && T.tag + k * SCHRITT < bis; k++) {
    const t = T.tag + k * SCHRITT, s = { ...h, states: Object.fromEntries(ids.map((e) => [e, zustand(h, T.daten, e, t)])) }, F = energyNow(s, c), soc = energySoc(s, c);
    pv.push([t, F.pv === null ? NaN : F.pv]); use.push([t, F.home === null ? NaN : F.home]);
    wh.push(wh[k] + (F.pv || 0) * (SCHRITT / 3600000));
    if (soc !== null) { if (voll === false && soc >= 99) neu(t, "mdi:battery", "Akku voll", "strom"); if (soc >= 99) voll = true; else if (soc < 95 || voll === null) voll = false; }
  }
  T.ereignisse = ev.sort((a, b) => a.t - b.t);
  T.spuren = { licht, auto, pv, use, wh };
}

/** Tag laden; ein inzwischen gewählter anderer Tag gewinnt. Frühere Tage ändern sich nicht mehr und bleiben, bis die Leiste zugeht. */
async function lade(p) {
  const T = p._tag, nr = ++T.nr, gemerkt = T.fertig.get(T.tag);
  T.fehler = ""; T.hass = null; T.stand = Date.now();
  if (gemerkt || T.von !== T.tag) Object.assign(T, gemerkt || { daten: null, spuren: null, ereignisse: [] });
  T.von = T.tag;
  if (gemerkt) { zeige(p); return; }
  zeige(p);
  try {
    const daten = await hole(p, T.tag);
    if (p._tag !== T || T.nr !== nr) return;
    if (![...daten.values()].some((x) => x.pts.length)) T.fehler = "Kein Verlauf für diesen Tag";
    else { T.daten = daten; T.hass = null; auswerten(p, T); if (!istHeute(T)) T.fertig.set(T.tag, { daten: T.daten, spuren: T.spuren, ereignisse: T.ereignisse }); }
  } catch (err) {
    if (p._tag !== T || T.nr !== nr) return;
    console.warn("Haus Visualisierung:", err);
    T.daten = null; T.fehler = "Verlauf nicht geladen";
  }
  zeige(p);
}

/* ---------- Sicht auf das Panel zum gewählten Zeitpunkt ---------- */
function damals(p) {
  const T = p._tag;
  if (!T || T.live || !T.daten) return null;
  if (!T.hass || T.hass.i !== T.i || T.hass.von !== p._hass.states) {
    const h = p._hass, t = zeitVon(T), states = { ...h.states };
    for (const e of T.daten.keys()) if (h.states[e]) states[e] = zustand(h, T.daten, e, t);
    const wh = T.spuren.wh;
    T.hass = { i: T.i, von: h.states, h: { ...h, states }, _damals: { wann: new Date(t), pv: T.spuren.pv.some(([, v]) => Number.isFinite(v)) ? wh[Math.min(T.i, wh.length - 1)] : null } };
  }
  return T.hass;
}
/** Panel für einen Aktualisierer: am Haus mit offener Leiste die Sicht von damals, sonst das Panel selbst */
function blick(p, el) {
  const D = p._tag && el.closest(".dzh:has(>.dzq)") ? damals(p) : null;
  if (!D) return p;
  return new Proxy(p, { get: (o, k) => { if (k === "_hass") return D.h; if (k === "_damals") return D._damals; const v = o[k]; return typeof v === "function" ? v.bind(o) : v; } });
}

/** Haus und Leiste auf den gewählten Zeitpunkt bringen */
function zeige(p) {
  const leiste = p.shadowRoot && p.shadowRoot.querySelector(".dzq");
  if (!leiste) return;
  leiste.parentNode.querySelectorAll(AM_HAUS.map((u) => `[data-u=${u}]`).join(",")).forEach((el) => UPD[el.dataset.u].run(el, p));
  updateLeiste(leiste, p);
}

/* ---------- Bedienung ---------- */
function halt(p) { const T = p._tag; if (T && T.timer) { clearInterval(T.timer); T.timer = 0; } }
function setze(p, i) {
  const T = p._tag, max = letzter(T);
  T.i = Math.max(0, Math.min(max, i));
  T.live = istHeute(T) && T.i >= max;
}
function schliesse(p) {
  halt(p); clearTimeout(p._tag && p._tag.ruhe); p._tag = null;
  p._dirty = true; p._schedule();
}
/** Nach RUHE ohne Bedienung schließen, damit am Wandpanel nicht ein alter Stand stehen bleibt */
function bedient(p) { const T = p._tag; clearTimeout(T.ruhe); T.ruhe = setTimeout(() => { if (p._tag === T) schliesse(p); }, RUHE); }

function spiele(p) {
  const T = p._tag;
  if (T.timer) { halt(p); zeige(p); return; }
  if (!T.daten) return;
  if (T.live || T.i >= letzter(T)) setze(p, 0);
  T.timer = setInterval(() => {
    if (!p.shadowRoot || !p.shadowRoot.querySelector(".dzq")) { halt(p); return; }  // Seite verlassen
    if (!T.daten) return;
    setze(p, T.i + 1);
    if (T.i >= letzter(T)) halt(p);
    zeige(p);
  }, TAKT);
  zeige(p);
}
/** Schritt, in dem ein Ereignis schon zu sehen ist */
const schrittVon = (T, e) => Math.ceil((e.t - T.tag) / SCHRITT);
const jetztI = (T) => (T.live ? letzter(T) : T.i);
const naechstes = (T, r) => { const i = jetztI(T), l = T.ereignisse.map((e) => schrittVon(T, e)); return r > 0 ? l.find((k) => k > i && k <= letzter(T)) : l.filter((k) => k < i).pop(); };

function dtAction(p, act, t) {
  if (act === "dt-auf") {
    p._tag = { tag: mitternacht(), i: 0, live: true, nr: 0, timer: 0, daten: null, spuren: null, ereignisse: [], fertig: new Map(), fehler: "" };
    bedient(p);
    p._dirty = true; p._flush();
    lade(p);
    return;
  }
  const T = p._tag;
  if (!T) return;
  if (act === "dt-zu") { schliesse(p); return; }
  bedient(p);
  if (act !== "dt-tag" && istHeute(T) && T.daten && Date.now() - T.stand > SCHRITT) lade(p);  // der heutige Tag wächst
  if (act === "dt-play") { spiele(p); return; }
  halt(p);
  if (act === "dt-tag") {
    const i = jetztI(T), tag = mitternacht(T.tag, +t.dataset.v);
    if (tag > mitternacht() || tag < mitternacht(Date.now(), -TAGE)) return;
    T.tag = tag; setze(p, i);
    lade(p);
  } else if (act === "dt-sprung") {
    const k = naechstes(T, +t.dataset.v);
    if (k !== undefined) { setze(p, k); zeige(p); }
  }
}

/* ---------- Leiste ---------- */
const tagAn = (p) => !!p._tag;
const tagKnopf = () => { useCss(STIL); return `<button class="dzqk" data-act="dt-auf" title="Tagesrückblick" aria-label="Tagesrückblick">${icon("mdi:history")}<span>Rückblick</span></button>`; };
function tagLeiste(p) {
  if (!tagAn(p)) return "";
  useCss(STIL);
  const k = (act, ic, name, v = "", cls = "") => `<button class="${cls}" data-act="${act}"${v ? ` data-v="${v}"` : ""} title="${name}" aria-label="${name}">${icon(ic)}</button>`;
  return `<section class="dzq" data-u="dzq" aria-label="Tagesrückblick"><div class="dzqo">${k("dt-play", "mdi:play", "Abspielen", "", "dzqp")}${k("dt-sprung", "mdi:skip-previous", "Vorige Änderung", "-1")}${k("dt-sprung", "mdi:skip-next", "Nächste Änderung", "1")}</div>
    <div class="dzqx"><b class="dzqz"></b><small class="dzqe"></small></div>
    <div class="dzqv"><div class="dzqs"><div class="dzqb"></div><i class="dzqj"></i><input type="range" min="0" max="${schritte(p._tag)}" step="1" aria-label="Uhrzeit"></div>
      <div class="dzqa"><span>0</span><span>6</span><span>12</span><span>18</span><span>24</span></div><div class="dzql"></div></div>
    <div class="dzqt">${k("dt-tag", "mdi:chevron-left", "Tag davor", "-1")}<b class="dzqd"></b>${k("dt-tag", "mdi:chevron-right", "Tag danach", "1")}${k("dt-zu", "mdi:close", "Rückblick schließen")}</div></section>`;
}
/** Kurve und Spuren des Tages */
function spurenHTML(T) {
  const S = T.spuren, ende = mitternacht(T.tag, 1), pz = (t) => ((t - T.tag) / (ende - T.tag)) * 100;
  if (!S) return "";
  const max = Math.max(500, ...S.pv.concat(S.use).map((x) => x[1]).filter(Number.isFinite)), x = (t) => pz(t) * 10, y = (v) => 98 - (Math.max(0, v) / max) * 96;
  const balken = (cls, l) => l.map(([a, b]) => `<i class="${cls}" style="left:${pz(a).toFixed(2)}%;width:${Math.max(0.3, pz(b) - pz(a)).toFixed(2)}%"></i>`).join("");
  return `<svg viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true"><path class="fl" d="${areaPath(S.pv, x, y, 98)}"/><path class="pv" d="${trendPath(S.pv, x, y)}"/><path class="use" d="${trendPath(S.use, x, y)}"/></svg>
    ${balken("li", S.licht)}${balken("au", S.auto)}${T.ereignisse.filter((e) => e.art === "rollo").map((e) => `<i class="ro" style="left:${pz(e.t).toFixed(2)}%"></i>`).join("")}`;
}
const FARBE = { licht: "#C98F2E", rollo: "#B9A4FF", auto: "var(--hv-ok)", strom: "#7DB7FF" };
/** Farben der Kurven und Spuren, nur was es an diesem Tag gibt */
function legendeHTML(T) {
  const S = T.spuren;
  if (!S) return "";
  const kurve = (l) => l.some(([, v]) => Number.isFinite(v));
  return [[kurve(S.pv), "var(--hv-warm)", "Solar"], [kurve(S.use), "#7DB7FF", "Verbrauch"], [S.licht.length, FARBE.licht, "Licht"], [T.ereignisse.some((e) => e.art === "rollo"), FARBE.rollo, "Rollos"], [S.auto.length, FARBE.auto, "Auto da"]]
    .filter((x) => x[0]).map(([, f, t]) => `<span style="--f:${f}">${t}</span>`).join("");
}
/** Letzte Änderung bis zum gewählten Zeitpunkt; mehrere im selben Schritt gemeinsam */
function ereignisHTML(T) {
  const text = (t) => `<span>${esc(t)}</span>`;
  if (T.fehler) return text(T.fehler);
  if (!T.daten) return text("Verlauf wird geladen …");
  const l = T.ereignisse.filter((e) => schrittVon(T, e) <= jetztI(T)), e = l[l.length - 1];
  if (!e) return text(T.ereignisse.length ? "" : "Keine Änderungen");
  const n = l.filter((x) => schrittVon(T, x) === schrittVon(T, e)).length;
  const t = `${HHMM.format(e.t)} ${e.text}${n > 1 ? ` (+${n - 1})` : ""}`;
  return `${icon(e.ic).replace("<ha-icon", `<ha-icon style="--f:${FARBE[e.art]}"`)}<span title="${esc(t)}">${esc(t)}</span>`;
}
function updateLeiste(el, p) {
  const T = p._tag;
  if (!T) return;
  const r = el.querySelector("input"), n = schritte(T), i = jetztI(T);
  if (!el._verdrahtet) {
    el._verdrahtet = true;
    r.addEventListener("input", () => { if (!p._tag) return; halt(p); bedient(p); setze(p, +r.value); zeige(p); });
  }
  if (+r.max !== n) r.max = String(n);
  if (+r.value !== i) r.value = String(i);
  r.setAttribute("aria-valuetext", `${tagName(T)} ${uhr(T)}`);
  el.parentNode.classList.toggle("damals", !!damals(p));
  setText(el, ".dzqz", uhr(T));
  setText(el, ".dzqd", tagName(T));
  setHtml(el.querySelector(".dzqe"), ereignisHTML(T));
  const play = el.querySelector(".dzqp");
  setIcon(play, "ha-icon", T.timer ? "mdi:pause" : "mdi:play");
  play.disabled = !T.daten;
  play.setAttribute("aria-label", T.timer ? "Anhalten" : "Abspielen");
  el.querySelectorAll("[data-act=dt-sprung]").forEach((b) => { b.disabled = naechstes(T, +b.dataset.v) === undefined; });
  el.querySelectorAll("[data-act=dt-tag]").forEach((b) => { const t = mitternacht(T.tag, +b.dataset.v); b.disabled = t > mitternacht() || t < mitternacht(Date.now(), -TAGE); });
  el.querySelector(".dzqj").style.left = `${((i / n) * 100).toFixed(2)}%`;
  const b = el.querySelector(".dzqb");
  if (b._S !== T.spuren) { b._S = T.spuren; b.innerHTML = spurenHTML(T); el.querySelector(".dzql").innerHTML = legendeHTML(T); }
}

const DT_UPD = { dzq: { watch: () => [], run: updateLeiste } };

export { AM_HAUS, blick, DT_UPD, dtAction, schliesse, tagAn, tagKnopf, tagLeiste };
