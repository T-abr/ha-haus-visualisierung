/* Haus Visualisierung – Wasser & Gas: Karte auf der Energie-Seite (Verbrauch heute, je Woche, Monat, Jahr, Kosten
   zu festen Preisen, Vergleich zum Schnitt der letzten 4 Wochen), Erkennung der Zähler und das Hauptventil an
   Leck-Meldungen. Der Verbrauch kommt aus der Langzeitstatistik der Zählerstände (Typ „change“); die Warnregel
   „Dauerfluss nachts“ rechnet nur das Backend (wasser.py). */

import { dc, DEFAULT_LAYOUT, dom, esc, icon, NF0, NF1, setHtml } from "./grundlagen.js";
import { energyPrefs, labelled, prefsSources } from "./erkennung.js";
import { rangeGet } from "./verlauf.js";
import { defCss, useCss } from "./stile.js";

/* Stile dieses Moduls (kommen erst in die Seite, wenn es etwas anzeigt) */
const STIL = defCss("wasser", `
/* Zeitraum der Verläufe: 24 h, Woche, Monat, Jahr */
.wcard{padding:12px 16px 14px;margin-bottom:16px;min-width:0}
.dense .wcard{padding:9px 12px 12px;margin-bottom:12px;border-radius:16px}
.wmeter+.wmeter{margin-top:14px}
.wmeter .cts b{font-size:20px}
.wmeter .cts.more b{color:var(--hv-heat)}
.wmeter .cts.less b{color:var(--hv-ok)}
.wmsg{display:flex;align-items:center;gap:8px;font-size:13px;color:var(--hv-dim);padding:6px 0}
.wch{position:relative;margin-top:8px;padding-bottom:16px}
.wch svg{display:block;width:100%;height:64px;overflow:visible}
.wch rect{opacity:.8}
.wch rect.water{fill:#63c7ff}
.wch rect.gas{fill:#ff9f5a}
.wch rect.cur{opacity:1}
/* Kameras (Karte auf der Seite Sicherheit, kameras.js) */
.wref{stroke:var(--hv-dim);stroke-width:1;stroke-dasharray:4 4;vector-effect:non-scaling-stroke}
.wax{position:absolute;left:0;right:0;bottom:0;height:14px;font-size:12px;color:var(--hv-dim)}
.wax span{position:absolute;transform:translateX(-50%);white-space:nowrap}
`);

const NF2 = new Intl.NumberFormat("de-DE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const DAY_MS = 24 * 3600 * 1000;
const METER_SC = new Set(["total", "total_increasing"]);
const ENERGY_RE = /^(Wh|kWh|MWh)$/;
const isMeter = (st, cls) => !!st && dc(st) === cls && METER_SC.has(st.attributes.state_class);
const finite = (v) => typeof v === "number" && Number.isFinite(v);
const tsMs = (v) => (typeof v === "number" ? (v < 1e11 ? v * 1000 : v) : Date.parse(v));

/** Wasserzähler, die die Regel „Dauerfluss“ prüft (wie water_meters in wasser.py): eingestellter Zähler oder alle mit Summe. */
function waterMeters(h, L) {
  const m = ((L && L.water) || {}).meter;
  if (m) return h.states[m] ? [m] : [];
  return Object.keys(h.states).filter((e) => e.startsWith("sensor.") && isMeter(h.states[e], "water")).sort();
}

/** Zähler für die Karte: Einstellungen → Label → Energie-Dashboard → Geräteklasse (kürzeste ID zuerst). */
function pickMeter(h, set, label, prefs, cls) {
  if (set) return h.states[set] ? set : "";
  const ok = (e) => !!(e && h.states[e]);
  return labelled(h, label).find(ok) || (prefs || []).find(ok)
    || Object.keys(h.states).filter((e) => e.startsWith("sensor.") && isMeter(h.states[e], cls)).sort((a, b) => a.length - b.length || a.localeCompare(b))[0] || "";
}

/** Einstellungen und Zähler für Karte und Hauptventil; null, wenn ausgeschaltet oder kein Zähler da ist. */
function waterCfg(h, L) {
  const W = { ...DEFAULT_LAYOUT.water, ...((L && L.water) || {}) };
  if (W.enabled === false || !h || !h.states) return null;
  const P = prefsSources(energyPrefs(h));
  const water = pickMeter(h, W.meter, "haus_wasser", P.water, "water");
  const gas = pickMeter(h, W.gas, "haus_gas", P.gas, "gas");
  const valve = (W.valve && h.states[W.valve] ? W.valve : "") || labelled(h, "haus_hauptventil").find((e) => /^(valve|switch|input_boolean)\./.test(e)) || "";
  if (!water && !gas) return valve ? { water: "", gas: "", valve, W } : null;
  const gu = gas ? String(h.states[gas].attributes.unit_of_measurement || "") : "";
  return { water, gas, gasKwh: ENERGY_RE.test(gu), valve, W };
}
const waterWatch = (c) => (c ? [c.water, c.gas].filter(Boolean) : []);

/* ---------- Hauptventil an Leck-Meldungen ---------- */
const VALVE_SHUT = new Set(["closed", "closing", "off"]);
/** Hauptventil für diese Meldung (Dauerfluss oder ausgelöster Wassermelder), solange es noch offen ist. */
function valveFor(h, c, a) {
  const v = c && c.valve, st = v && h.states[v];
  if (!st || VALVE_SHUT.has(st.state) || !a) return "";
  const leak = a.key.startsWith("water_flow:") || (a.key.startsWith("safety:") && a.eid && dc(h.states[a.eid]) === "moisture");
  return leak ? v : "";
}
/** Dienst zum Schließen: Ventil-Entität, sonst ausschalten (Schalter, Helfer). */
const valveService = (eid) => (dom(eid) === "valve" ? ["valve", "close_valve"] : ["homeassistant", "turn_off"]);

/* ---------- Langzeitstatistik der Zählerstände ---------- */
const PERIOD = { 1: "hour", 7: "day", 30: "day", 365: "month" };
const LABEL = { 1: "Heute", 7: "Woche", 30: "Monat", 365: "Jahr" };
const CACHE = new Map(); // Schlüssel → { at, data, loading }
const TTL = 10 * 60 * 1000;

function wBuckets(days, now) {
  const out = [], d = new Date(now);
  d.setHours(0, 0, 0, 0);
  const push = (a, b) => out.push([a.getTime(), b.getTime()]);
  if (days === 1) {
    for (let i = 0; i < 24; i++) { const a = new Date(d); a.setHours(i); const b = new Date(d); b.setHours(i + 1); push(a, b); }
  } else if (days === 365) {
    d.setDate(1);
    for (let i = 0; i < 12; i++) { const a = new Date(d); a.setMonth(d.getMonth() - 11 + i); const b = new Date(a); b.setMonth(a.getMonth() + 1); push(a, b); }
  } else {
    for (let i = days - 1; i >= 0; i--) { const a = new Date(d); a.setDate(d.getDate() - i); const b = new Date(a); b.setDate(a.getDate() + 1); push(a, b); }
  }
  return out;
}

/** Eine gesammelte Abfrage je Zeitraum; cb nach dem Laden. Ergebnis: Eintrag (loading solange unterwegs). */
function wFetch(h, ids, period, start, end, cb) {
  const key = `${period}|${start}|${end}|${ids.join(",")}`, now = Date.now();
  let rec = CACHE.get(key);
  if (rec && (rec.loading || now - rec.at < TTL)) return rec;
  rec = { at: now, data: rec ? rec.data : null, loading: true };
  CACHE.set(key, rec);
  Promise.resolve(h.callWS ? h.callWS({ type: "recorder/statistics_during_period", start_time: new Date(start).toISOString(), end_time: new Date(end).toISOString(),
    statistic_ids: ids, period, types: ["change"], units: { volume: "m³", energy: "kWh" } }) : {})
    .then((r) => { rec.data = r || {}; }).catch(() => { rec.data = rec.data || {}; })
    .finally(() => { rec.loading = false; rec.at = Date.now(); cb(); });
  return rec;
}

/** Verbrauch je Abschnitt für einen Zähler (NaN = keine Statistik). */
function sumInto(rows, B) {
  const v = new Float64Array(B.length).fill(NaN);
  let k = 0;
  for (const r of rows || []) {
    const t = tsMs(r.start);
    if (!finite(t) || !finite(r.change)) continue;
    while (k < B.length && t >= B[k][1]) k++;
    if (k >= B.length) break;
    if (t >= B[k][0]) v[k] = (finite(v[k]) ? v[k] : 0) + Math.max(0, r.change);
  }
  return v;
}
const total = (arr) => { let s = 0, any = false; for (const x of arr) if (finite(x)) { s += x; any = true; } return any ? s : null; };

/* ---------- Anzeige ---------- */
const volTxt = (m3) => (m3 === null ? "–" : m3 < 1 ? `${NF0.format(m3 * 1000)} l` : `${(m3 < 10 ? NF2 : NF1).format(m3)} m³`);
const eurTxt = (v) => `${NF2.format(v)} €`;
const KIND = {
  water: { name: "Wasser", icon: "mdi:water" },
  gas: { name: "Gas", icon: "mdi:fire" },
};

function waterCardHTML(c) {
  useCss(STIL);
  if (!c || (!c.water && !c.gas)) return "";
  const cur = rangeGet("wasser");
  const chips = Object.entries(LABEL).map(([d, t]) => `<button class="altab sm${Number(d) === cur ? " on" : ""}" data-act="range" data-rk="wasser" data-r="${d}" aria-pressed="${Number(d) === cur}"><span>${t}</span></button>`).join("");
  return `<div class="glass wcard" data-u="water">
    <div class="trh"><span class="trt">${icon("mdi:water-pump")}${c.water && c.gas ? "Wasser &amp; Gas" : c.water ? "Wasser" : "Gas"}</span><span class="rng" role="group" aria-label="Zeitraum">${chips}</span></div>
    <div class="wbody"><div class="wmsg">${icon("mdi:loading", "spin")}Lade Verbrauch …</div></div></div>`;
}

function axisLabels(B, days) {
  const n = B.length, MON = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"], WD = ["So", "Mo", "Di", "Mi", "Do", "Fr", "Sa"];
  return B.map(([a], k) => {
    const d = new Date(a);
    const t = days === 1 ? (d.getHours() % 6 === 0 ? `${d.getHours()} Uhr` : "") : days === 7 ? WD[d.getDay()] : days === 30 ? (d.getDay() === 1 ? `${d.getDate()}.${d.getMonth() + 1}.` : "") : MON[d.getMonth()];
    return t ? `<span style="left:${(((k + 0.5) / n) * 100).toFixed(2)}%">${t}</span>` : "";
  }).join("");
}

const bucketTip = (a, days) => {
  const d = new Date(a);
  if (days === 1) return `${d.getHours()}–${d.getHours() + 1} Uhr`;
  if (days === 365) return d.toLocaleDateString("de-DE", { month: "long", year: "numeric" });
  return d.toLocaleDateString("de-DE", { weekday: "short", day: "numeric", month: "numeric" });
};

function meterHTML(kind, c, vals, B, days, refDay, now, has) {
  useCss(STIL);
  const W = c.W, K = KIND[kind], n = B.length;
  // Statistik vorhanden, aber im Zeitraum noch nichts (z. B. kurz nach Mitternacht): 0 statt Hinweis
  const sum = total(vals) ?? (has ? 0 : null);
  if (sum === null) return `<div class="wmeter ${kind}"><div class="wmsg">${icon(K.icon)}${K.name}: keine Langzeitstatistik (der Zähler braucht state_class „total_increasing“).</div></div>`;
  const kwh = kind === "gas" ? (c.gasKwh ? (v) => v : (v) => v * (Number(W.gas_kwh_m3) || 10.3)) : null;
  const amount = (v) => (kind === "water" ? volTxt(v) : c.gasKwh ? `${NF0.format(v)} kWh` : `${NF1.format(v)} m³`);
  const cost = (v) => (kind === "water" ? v * (Number(W.price_m3) || 0) : (kwh(v) * (Number(W.gas_ct) || 0)) / 100);
  const stat = (lbl, val, sub = "", cls = "") => `<span class="cts${cls ? ` ${cls}` : ""}"><small>${lbl}</small><b>${val}</b>${sub ? `<em>${sub}</em>` : ""}</span>`;
  const elapsed = Math.max(1 / 24, (Math.min(now, B[n - 1][1]) - B[0][0]) / DAY_MS);
  const stats = [stat(`${K.name} ${days === 1 ? "heute" : `· ${LABEL[days]}`}`, amount(sum), `${kind === "gas" && !c.gasKwh ? `≈ ${NF0.format(kwh(sum))} kWh · ` : ""}${eurTxt(cost(sum))}`)];
  if (days === 1) {
    if (refDay !== null) stats.push(stat("Ø 4 Wochen", amount(refDay), `am Tag · ${eurTxt(cost(refDay))}`));
  } else {
    const avg = sum / elapsed, pct = refDay ? Math.round((avg / refDay - 1) * 100) : null;
    stats.push(stat("Ø am Tag", amount(avg), pct === null ? "" : pct === 0 ? "wie in den letzten 4 Wochen" : `${pct > 0 ? "+" : "−"}${Math.abs(pct)} % zu den letzten 4 Wochen`, pct === null ? "" : pct > 10 ? "more" : pct < -10 ? "less" : ""));
  }
  // Balken je Abschnitt, gestrichelt der Schnitt der letzten 4 Wochen umgerechnet auf die Länge eines Abschnitts
  const per = (k) => (B[k][1] - B[k][0]) / DAY_MS;
  const refAt = refDay !== null ? refDay * per(n - 1 > 0 ? n - 2 : 0) : null;
  const hi = Math.max(...Array.from(vals).filter(finite), refAt || 0) * 1.12 || 1;
  const H = 100, y = (v) => H - (v / hi) * H, bw = 1000 / n, w = bw * 0.62;
  const bars = B.map(([a, b], k) => {
    const v = vals[k];
    if (!finite(v) || v <= 0) return "";
    const cur = now >= a && now < b ? " cur" : "";
    return `<rect class="${kind}${cur}" x="${(k * bw + (bw - w) / 2).toFixed(1)}" y="${y(v).toFixed(1)}" width="${w.toFixed(1)}" height="${(H - y(v)).toFixed(1)}"><title>${esc(bucketTip(a, days))}: ${esc(amount(v))}</title></rect>`;
  }).join("");
  const ref = refAt ? `<line class="wref" x1="0" x2="1000" y1="${y(refAt).toFixed(1)}" y2="${y(refAt).toFixed(1)}"/>` : "";
  return `<div class="wmeter ${kind}"><div class="ctstats">${stats.join("")}</div>
    <div class="wch"><svg viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true">${bars}${ref}</svg><div class="wax">${axisLabels(B, days)}</div></div></div>`;
}

function updateWater(el, ctx) {
  useCss(STIL);
  const c = ctx._model.water, h = ctx._hass;
  if (!c) return;
  const days = rangeGet("wasser"), now = Date.now();
  // Verbrauch ändert sich langsam: höchstens jede Minute neu zeichnen (außer nach dem Laden oder Umschalten)
  if (el._at && el._days === days && now - el._at < 60000 && !el._force) return;
  const ids = [c.water, c.gas].filter(Boolean), B = wBuckets(days, now);
  const again = () => { if (el.isConnected) { el._force = true; updateWater(el, ctx); el._force = false; } };
  const d0 = new Date(now); d0.setHours(0, 0, 0, 0);
  const cur = wFetch(h, ids, PERIOD[days], B[0][0], B[B.length - 1][1], again);
  const ref = wFetch(h, ids, "day", d0.getTime() - 28 * DAY_MS, d0.getTime(), again);
  const body = el.querySelector(".wbody");
  if ((cur.loading && !cur.data) || (ref.loading && !ref.data)) { setHtml(body, `<div class="wmsg">${icon("mdi:loading", "spin")}Lade Verbrauch …</div>`); return; }
  el._at = now; el._days = days;
  setHtml(body, [["water", c.water], ["gas", c.gas]].filter(([, e]) => e).map(([k, e]) => {
    const rr = (ref.data && ref.data[e]) || [], r28 = rr.filter((r) => finite(r.change));
    const refDay = r28.length ? r28.reduce((s, r) => s + Math.max(0, r.change), 0) / r28.length : null;
    const rows = (cur.data || {})[e];
    return meterHTML(k, c, sumInto(rows, B), B, days, refDay, now, !!((rows && rows.length) || rr.length));
  }).join(""));
}

export { VALVE_SHUT, valveFor, valveService, waterCardHTML, waterCfg, waterMeters, waterWatch, updateWater };
