/* Haus Visualisierung – Klimaseite: Temperaturen und Feuchte 24 h, Taupunkt, absolute Feuchte, Lüftungshinweis. */

import { esc, icon, NF0, NF1, num, OUTDOOR_RE, outdoorSensor, setHidden, setHtml, setText, UPD } from "./grundlagen.js";
import { DAY_MS, finite, longEnsure, longSeries, rangeAxis, rangeChips, rangeClock, rangeGap, rangeGet, RANGES, TREND, TREND_BUCKET, TREND_GAP, TREND_MS, TREND_TTL, trendAt, trendFetch, trendPath, trendPush, trendScale } from "./verlauf.js";
import { defCss, useCss } from "./stile.js";

/* Stile dieses Moduls (kommen erst in die Seite, wenn es etwas anzeigt) */
const STIL = defCss("klima", `
/* Breite Monitore: Räume im Raster statt Mehrspaltensatz (der stapelte wenige Räume in 2 Spalten), große Räume doppelt breit */
.kspark .spnight rect{fill:rgba(140,160,230,.07)}
.kspark .sptick line{stroke:rgba(255,255,255,.07);stroke-width:1;vector-effect:non-scaling-stroke}
.kspark .spband{fill:rgba(79,209,139,.09)}
.kspark .spov{fill:none;stroke:#ff6b5b;stroke-width:2.2;vector-effect:non-scaling-stroke;stroke-linejoin:round}
.kspark .spdot{position:absolute;width:7px;height:7px;margin:-3.5px 0 0 -3.5px;border-radius:50%;background:#e26a1c;box-shadow:0 0 0 2px rgba(10,14,23,.85);pointer-events:none}
.kspark.k-h .spdot{background:#2a9ad8}
.kspark.k-h.over .spdot{background:#ff6b5b}
.kspark .spl{fill:none;stroke:#e26a1c;stroke-width:1.8;vector-effect:non-scaling-stroke;stroke-linejoin:round}
.kspark .spset{fill:none;stroke:var(--hv-faint);stroke-width:1;stroke-dasharray:3 3;vector-effect:non-scaling-stroke}
.kspark .sprg{flex:none;display:flex;flex-direction:column;line-height:1.25;font-size:12px;color:var(--hv-dim);font-variant-numeric:tabular-nums;min-width:62px}
.kspark .spv{font-size:12.5px;font-weight:600;color:var(--hv-text)}
.kspark.k-h.over .spv{color:#ff8a7d}
.kspark.empty .sprg::after{content:"–"}
.sptip{position:absolute;bottom:calc(100% + 2px);transform:translateX(-50%);display:none;padding:3px 8px;border-radius:8px;background:rgba(10,14,23,.94);border:1px solid var(--hv-line);font-size:12px;white-space:nowrap;pointer-events:none;z-index:3;font-variant-numeric:tabular-nums}
.sptip.on{display:block}
.room .kspark .spv{display:none}
.ctband{fill:rgba(79,209,139,.08)}
.ctlim{fill:none;stroke:var(--hv-warm);stroke-width:1;stroke-dasharray:5 4;vector-effect:non-scaling-stroke;opacity:.8}
.ctlimt{position:absolute;right:4px;transform:translateY(-120%);font-size:12px;color:var(--hv-warm);opacity:.9;pointer-events:none}
.kspark.k-h .spl{stroke:#2a9ad8}
.kspark.k-h .spset{stroke:var(--hv-warm);opacity:.7}
/* Thermostat in der Raumkachel (Klimaseite) statt eigener Thermostat-Blöcke */
.rcls{position:relative;z-index:1;display:flex;flex-direction:column;gap:4px;margin-top:8px}
.room .tile.row.rcl{min-height:0;gap:6px;padding:3px 3px 3px 10px;border-radius:11px;background:rgba(0,0,0,.2);border:1px solid transparent}
.room .tile.row.rcl.heating{border-color:rgba(255,138,61,.35)}.room .rcl.heating .tstate{color:var(--hv-heat)}
.rcl .rcn{flex:1;min-width:0;display:flex;flex-direction:column;line-height:1.2}
.rcl .rcn b{font-size:11.5px;font-weight:500;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.room .rcl .tstate{flex:none;font-size:11.5px;color:var(--hv-dim);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:100%}
.room .rcl .rbtns .btn{width:28px;height:28px}
.room .rcl .rbtns .ttarget{min-width:40px;font-size:13.5px}
.ctp{fill:none;stroke-width:2;vector-effect:non-scaling-stroke;stroke-linejoin:round;stroke-linecap:round}
.ctp.in{stroke:#e26a1c}
.ctp.out{stroke:#2a9ad8}
.ctend{position:absolute;left:calc(100% + 6px);transform:translateY(-50%);font-size:12px;color:var(--hv-text);font-variant-numeric:tabular-nums;white-space:nowrap}
.trcur i.cin{background:#e26a1c}
.trcur i.cout{background:#2a9ad8}
/* Zeitraum der Verläufe: 24 h, Woche, Monat, Jahr */
.trbr{flex-basis:100%;height:0}
.narrow .trbr{display:none}
`);

/* ---------- Klimaseite: Temperaturen 24 h (Haus Ø und Außen) und Verlauf je Raum ---------- */
/* Eine Recorder-Abfrage für alle Räume und die Außentemperatur (über die Kopfkarte), danach fortgeschrieben.
   Farben (dunkle Fläche, geprüft): innen #e26a1c, außen #2a9ad8. Eine gemeinsame Achse in °C. */
const CL_IN = "#e26a1c", CL_OUT = "#2a9ad8";

/* ---------- Temperatur: Farbe nach Abweichung vom Soll ---------- */
/* Raumfarbe nach Abweichung (Tobias 07.12.: fünf Stufen; Grundriss und Punkte der Raumzeilen). Bezug ist das Soll des Thermostats im Raum, ohne Thermostat
 * der Wohlfühlbereich 20–23 °C (Abweichung zur nächsten Grenze). ±0,5° gilt als im Ziel. */
const COMFORT = [20, 23];
const STUFEN = [[-1.5, "#63c7ff", 3], [-0.5, "#5ad1c8", 2], [0.5, "#4fd18b", 1], [1.5, "#f2c94c", 2], [Infinity, "#ff8a3d", 3]];
/** Soll des Raums (erstes Thermostat mit Zieltemperatur) oder null */
function roomTarget(h, a) {
  for (const c of a.climates || []) {
    const st = h.states[c], v = st && (st.attributes.temperature ?? st.attributes.target_temp_low);
    if (st && st.state !== "off" && Number.isFinite(v)) return v;
  }
  return null;
}
/** Abweichung, Stufenfarbe und Stärke (1–3) zur Temperatur t; soll = null → Wohlfühlbereich */
function tempDev(t, soll) {
  if (t === null) return null;
  const d = soll !== null ? t - soll : t < COMFORT[0] ? t - COMFORT[0] : t > COMFORT[1] ? t - COMFORT[1] : 0;
  const [, col, lvl] = STUFEN.find(([lim]) => d < lim || (lim === 0.5 && d <= 0.5));
  return { d: Math.round(d * 10) / 10, col, lvl };
}

/* ---------- Feuchte: Taupunkt, absolute Feuchte, Lüftungshinweis, Schimmelrisiko ---------- */
/* Magnus-Formel über Wasser (Sonntag 1990). Dieselben Formeln und Grenzen stehen im Backend (alerts.py). */
const MAG_A = 17.62, MAG_B = 243.12, MOLD_HYST = 3;
function dewPoint(t, rh) {
  if (!finite(t) || !finite(rh) || rh <= 0) return null;
  const g = Math.log(Math.min(rh, 100) / 100) + (MAG_A * t) / (MAG_B + t);
  return (MAG_B * g) / (MAG_A - g);
}
/** Absolute Feuchte in g/m³. */
function absHum(t, rh) {
  if (!finite(t) || !finite(rh) || rh < 0) return null;
  return (216.7 * (Math.min(rh, 100) / 100) * 6.112 * Math.exp((MAG_A * t) / (MAG_B + t))) / (273.15 + t);
}
/** Lüften lohnt sich, wenn draußen deutlich weniger Wasser in der Luft ist (absolute Feuchte, g/m³). */
function ventAdvice(tIn, rhIn, tOut, rhOut) {
  const a = absHum(tIn, rhIn), b = absHum(tOut, rhOut);
  if (a === null || b === null) return null;
  const d = a - b;
  return d >= 2 ? { k: "gut", t: "Lüften lohnt sich", d } : d >= 0.5 ? { k: "wenig", t: "Lüften bringt wenig", d } : { k: "nicht", t: "Draußen feuchter", d };
}
const outdoorHumId = (h) => outdoorSensor(h, "humidity");
const weatherId = (h, L) => { const w = L.wallpanel && L.wallpanel.weather; return w && h.states[w] ? w : Object.keys(h.states).find((e) => e.startsWith("weather.")) || ""; };
/** Außen jetzt: Temperatur und Feuchte aus den Fühlern, sonst aus der Wetter-Entität. Die IDs merkt sich das Modell. */
function outdoorClim(h, m) {
  const o = m._oc || {}, w = h.states[o.wId];
  let t = num(h.states[o.tId]), rh = num(h.states[o.hId]);
  if (w && t === null && finite(w.attributes.temperature)) t = w.attributes.temperature;
  if (w && rh === null && finite(w.attributes.humidity)) rh = w.attributes.humidity;
  return { ...o, t, rh };
}
const isIndoor = (m, a) => !a.outdoor && !OUTDOOR_RE.test(a.name) && !m.outdoor.some((f) => f.areas.includes(a));
const humRooms = (m) => m.visibleAreas.filter((a) => a.humId && isIndoor(m, a));

/** Lädt fehlende Verläufe gesammelt; cb läuft nach dem Laden. Ergebnis: true, solange noch geladen wird. */
function trendEnsure(h, ids, cb) {
  const now = Date.now();
  const missing = ids.filter((e) => { const r = TREND.get(e); return !r || (!r.loading && now - r.at > TREND_TTL && !r.live); });
  if (missing.length && h.callWS) {
    for (const e of missing) TREND.set(e, { at: now, pts: [], loading: true, seen: null });
    trendFetch(h, missing).then((res) => { for (const e of missing) TREND.set(e, { at: Date.now(), pts: res[e] || [], loading: false, seen: null }); })
      .catch(() => { for (const e of missing) TREND.set(e, { at: Date.now(), pts: [], loading: false, seen: null }); })
      .finally(cb);
  }
  return ids.some((e) => TREND.get(e) && TREND.get(e).loading);
}

/** Reihe eines Sensors für die Anzeige: gespeicherte Werte + aktueller Wert bis „jetzt“. */
function trendSeries(h, eid) {
  const rec = eid && TREND.get(eid);
  if (!rec || rec.loading) return null;
  const fromRecorder = rec.pts.some((p) => !p.live);
  rec.live = true; rec.at = Date.now();
  trendPush(rec, h.states[eid]);
  if (!fromRecorder && rec.pts.length < 2) return [];
  const pts = rec.pts.slice(), cur = num(h.states[eid]);
  if (cur !== null && pts.length && pts[pts.length - 1][0] < Date.now()) pts.push([Date.now(), cur]);
  return pts;
}

/** Außenfühler für alle Stellen (Kopfzeile, Schoner, Klima, Rückblick, Technik; Backend: alerts.py _find_outdoor):
 *  Einstellung Heizung → Außentemperatur, sonst der erste Fühler mit „außen/Garten …“ im Namen. */
function outdoorTempId(h, m, L) {
  const pick = L && L.heating && L.heating.outdoor;
  if (pick && h.states[pick]) return pick;
  return outdoorSensor(h, "temperature");
}

/** Außentemperatur jetzt: Fühler, sonst Wetter-Entität (wId); null, wenn beides fehlt. */
function outdoorTemp(h, m, L, wId) {
  const t = num(h.states[(m && m._oc && m._oc.tId) || outdoorTempId(h, m, L)]);
  if (t !== null) return t;
  const w = h.states[wId || (m && m._oc && m._oc.wId) || weatherId(h, L || {})];
  return w && finite(w.attributes.temperature) ? w.attributes.temperature : null;
}

const climRooms = (m) => m.visibleAreas.filter((a) => a.tempId && isIndoor(m, a));

/* Zwei Kopfkarten mit derselben Mechanik: Temperaturen (°C) und Luftfeuchte (%). Innen immer orange, außen immer blau. */
const CLIM_KIND = {
  t: { title: "Temperaturen", ic: "mdi:chart-line", id: (a) => a.tempId, rooms: climRooms, out: (h, m, L) => outdoorTempId(h, m, L),
    fmt: (v) => `${NF1.format(v)}°`, ax: (v) => `${v}°`, pad: 0.5, steps: [1, 2, 5, 10, 20] },
  h: { title: "Luftfeuchte", ic: "mdi:water-percent", id: (a) => a.humId, rooms: humRooms, out: (h, m) => (m._oc && m._oc.hId) || "",
    fmt: (v) => `${NF0.format(v)} %`, ax: (v) => `${v} %`, pad: 2, steps: [5, 10, 20, 25, 50] },
};
/** Alle Verlaufs-Fühler der Klimaseite – beide Karten und alle Raum-Verläufe in einer Abfrage. */
function climPageIds(h, m, L) {
  return [...new Set([...m.visibleAreas.flatMap((a) => [a.tempId, a.humId]), outdoorTempId(h, m, L), m._oc && m._oc.hId].filter(Boolean))];
}
const moldLimit = (L) => (L.alerts && L.alerts.mold_hum) || 65;

function climTrendHTML(k = "t") {
  useCss(STIL);
  const K = CLIM_KIND[k];
  return `<div class="glass ctrend k-${k}" data-u="climtrend" data-kind="${k}">
    <div class="trh"><span class="trt">${icon(K.ic)}${K.title} <span class="trr">${RANGES[rangeGet(`klima-${k}`)].label}</span></span>${rangeChips(`klima-${k}`)}<i class="trbr"></i>
      <span class="ctl in"><i></i>Haus Ø<b></b></span><span class="ctl out"><i></i>Außen<b></b></span></div>
    <div class="ctstats"></div>
    <div class="trc ctc"><svg viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true"><g class="trgrid"></g><g class="ctgrid"></g>${k === "h" ? '<rect class="ctband" x="0" width="1000"/><path class="ctlim"/>' : ""}<path class="ctp out"/><path class="ctp in"/></svg>
      <div class="cty"></div><span class="ctend in"></span><span class="ctend out"></span>${k === "h" ? '<span class="ctlimt"></span>' : ""}
      <div class="trx"></div><div class="trcur"><i class="cin"></i><i class="cout"></i></div><div class="trtip"></div>
      <div class="trmsg">${icon("mdi:loading", "spin")}Lade Verlauf …</div></div></div>`;
}

/** Durchschnitt mehrerer Reihen je 5 Minuten (bzw. je step bei längeren Zeiträumen). */
function avgSeries(list, start, now, step = TREND_BUCKET, gap = TREND_GAP) {
  const n = Math.ceil((now - start) / step) + 1, sum = new Float64Array(n), cnt = new Uint16Array(n);
  for (const pts of list) {
    let i = 0;
    for (let k = 0; k < n; k++) {
      const t = Math.min(now, start + k * step);
      while (i < pts.length - 1 && pts[i + 1][0] <= t) i++;
      const p = pts[i];
      if (p && p[0] <= t + step && t - p[0] <= gap && finite(p[1])) { sum[k] += p[1]; cnt[k]++; }
    }
  }
  const out = [];
  for (let k = 0; k < n; k++) if (cnt[k]) out.push([Math.min(now, start + k * step), sum[k] / cnt[k]]);
  return out;
}

const climStat = (lbl, val, sub = "", cls = "") => `<span class="cts${cls ? ` ${cls}` : ""}"><small>${lbl}</small><b>${val}</b>${sub ? `<em>${sub}</em>` : ""}</span>`;
const avg = (vals) => (vals.length ? vals.reduce((s, v) => s + v, 0) / vals.length : null);

/** Kennzahlen der Temperatur-Karte; liefert [HTML, Haus Ø jetzt, außen jetzt]. */
function climStatsT(h, m, rooms, out, outS, start, lbl = "24 h") {
  const curs = rooms.map((a) => [a, num(h.states[a.tempId])]).filter(([, v]) => v !== null).sort((x, y) => x[1] - y[1]);
  const avgNow = avg(curs.map(([, v]) => v)), outNow = num(h.states[out]);
  const outDay = trendScale(outS.filter(([t]) => t >= start).map((p) => p[1]), 0);
  const heating = m.visibleAreas.filter((a) => a.climates.some((c) => h.states[c] && h.states[c].attributes.hvac_action === "heating")).length;
  return [[
    avgNow !== null ? climStat("Innen Ø", `${NF1.format(avgNow)}°`) : "",
    curs.length > 1 ? climStat("Kühlster Raum", `${NF1.format(curs[0][1])}°`, esc(curs[0][0].name)) : "",
    curs.length > 1 ? climStat("Wärmster Raum", `${NF1.format(curs[curs.length - 1][1])}°`, esc(curs[curs.length - 1][0].name)) : "",
    outNow !== null ? climStat("Außen", `${NF1.format(outNow)}°`, outDay ? `${lbl}: ${NF1.format(outDay.min)}° bis ${NF1.format(outDay.max)}°` : "") : "",
    m.agg.climates.length ? climStat("Heizt", `${heating} ${heating === 1 ? "Raum" : "Räume"}`) : "",
  ].join(""), avgNow, outNow];
}

/** Kennzahlen der Feuchte-Karte: Ø, feuchtester und trockenster Raum, Taupunkt, außen und Lüftungshinweis. */
function climStatsH(h, m, rooms, L) {
  const curs = rooms.map((a) => [a, num(h.states[a.humId]), num(h.states[a.tempId])]).filter(([, v]) => v !== null).sort((x, y) => x[1] - y[1]);
  const avgNow = avg(curs.map(([, v]) => v));
  const withT = curs.filter(([, , t]) => t !== null);
  const dpAvg = avg(withT.map(([, rh, t]) => dewPoint(t, rh)).filter(finite));
  const o = outdoorClim(h, m), oDp = dewPoint(o.t, o.rh);
  // Lüftungshinweis aus dem Haus-Durchschnitt (Temperatur und Feuchte derselben Räume)
  const adv = withT.length ? ventAdvice(avg(withT.map(([, , t]) => t)), avg(withT.map(([, rh]) => rh)), o.t, o.rh) : null;
  const aIn = withT.length ? absHum(avg(withT.map(([, , t]) => t)), avg(withT.map(([, rh]) => rh))) : null, aOut = absHum(o.t, o.rh);
  const hi = curs[curs.length - 1], lo = curs[0];
  return [[
    avgNow !== null ? climStat("Innen Ø", `${NF0.format(avgNow)} %`) : "",
    curs.length > 1 ? climStat("Feuchtester Raum", `${NF0.format(hi[1])} %`, esc(hi[0].name), hi[1] >= moldLimit(L) ? "hot" : "") : "",
    curs.length > 1 ? climStat("Trockenster Raum", `${NF0.format(lo[1])} %`, esc(lo[0].name)) : "",
    dpAvg !== null ? climStat("Taupunkt innen", `${NF1.format(dpAvg)}°`, "Ø der Räume") : "",
    o.rh !== null ? climStat("Außen", `${NF0.format(o.rh)} %`, oDp !== null ? `Taupunkt ${NF1.format(oDp)}°` : "") : "",
    adv ? climStat("Lüften", adv.t, `innen ${NF1.format(aIn)} · außen ${NF1.format(aOut)} g/m³`, `vent ${adv.k}`) : "",
  ].join(""), avgNow, o.hId ? num(h.states[o.hId]) : null];
}

/** Alle Fühler der Seite in einer Abfrage laden (auch Außenbereiche und die andere Karte); true, solange geladen wird. */
function climLoad(ctx) {
  const rerun = () => ctx.shadowRoot.querySelectorAll('[data-u="climtrend"],[data-u="spark"],[data-u="dzklv"]').forEach((x) => x.isConnected && UPD[x.dataset.u].run(x, ctx));
  return trendEnsure(ctx._hass, climPageIds(ctx._hass, ctx._model, ctx._layout), rerun);
}

function updateClimTrend(el, ctx) {
  useCss(STIL);
  const h = ctx._hass, m = ctx._model, L = ctx._layout, now = Date.now();
  const k = el.dataset.kind || "t", K = CLIM_KIND[k];
  const days = rangeGet(`klima-${k}`), span = days * DAY_MS, start = now - span, R = RANGES[days], gap = rangeGap(days);
  const rooms = K.rooms(m), out = K.out(h, m, L);
  const msg = el.querySelector(".trmsg");
  el.classList.toggle("long", days > 1);
  setText(el, ".trr", R.label);
  let outS;
  if (days === 1) {
    if (climLoad(ctx)) { setHidden(msg, false); msg.innerHTML = `${icon("mdi:loading", "spin")}Lade Verlauf …`; return; }
    outS = (out && trendSeries(h, out)) || [];
  } else {
    // Langzeitstatistik nur für die Fühler dieser Karte
    const ids = [...rooms.map((a) => K.id(a)), out].filter(Boolean);
    const again = () => { if (el.isConnected) { el._force = true; updateClimTrend(el, ctx); el._force = false; } };
    if (longEnsure(h, ids, days, R.period, start, again)) { setHidden(msg, false); msg.innerHTML = `${icon("mdi:loading", "spin")}Lade ${R.label} …`; el.classList.remove("nodata"); return; }
    outS = (out && longSeries(h, out, days, R.period)) || [];
  }
  const ser = (eid) => (days === 1 ? trendSeries(h, eid) : longSeries(h, eid, days, R.period));
  const [stats, avgNow, outNow] = k === "h" ? climStatsH(h, m, rooms, L) : climStatsT(h, m, rooms, out, outS, start, R.label);
  setHtml(el.querySelector(".ctstats"), stats);
  setText(el, ".ctl.in b", avgNow !== null ? K.fmt(avgNow) : "–");
  setText(el, ".ctl.out b", outNow !== null ? K.fmt(outNow) : "–");
  setHidden(el.querySelector(".ctl.out"), !out);
  // Kurve höchstens alle 15 s neu rechnen (5-Minuten-Werte), Kennzahlen oben sofort
  if (el._drawn && now - el._drawn < 15000 && !el._force) {
    if (!el._tq) el._tq = setTimeout(() => { el._tq = 0; if (el.isConnected) { el._force = true; updateClimTrend(el, ctx); el._force = false; } }, 15000 - (now - el._drawn));
    return;
  }
  const inner = rooms.map((a) => ser(K.id(a))).filter((p) => p && p.length > 1);
  const S = { in: inner.length ? (days === 1 ? avgSeries(inner, start, now) : avgSeries(inner, start, now, R.step, gap)) : [], out: outS };
  if (S.in.length < 2 && S.out.length < 2) {
    setHidden(msg, false);
    msg.innerHTML = days === 1 ? `${icon("mdi:chart-line-variant")}Noch kein Verlauf aufgezeichnet (Recorder).`
      : `${icon("mdi:chart-line-variant")}Keine Langzeitstatistik für ${R.label} (Sensoren brauchen state_class).`;
    // alte Kurven nicht unter dem Hinweis stehen lassen
    el.querySelectorAll(".ctp,.ctlim").forEach((p) => p.setAttribute("d", ""));
    for (const g of [".ctgrid", ".trgrid"]) el.querySelector(g).innerHTML = "";
    const band = el.querySelector(".ctband"); if (band) band.setAttribute("height", "0");
    setHidden(el.querySelector(".ctlimt"), true);
    el._ct = null; el._hour = null; el._drawn = 0;
    el.classList.add("nodata"); return;
  }
  setHidden(msg, true); el.classList.remove("nodata");
  el._drawn = now;
  // eine Achse für beide Reihen, höchstens vier Abschnitte, runde Teilstriche
  const all = [...S.in, ...S.out].filter(([t]) => t >= start).map((p) => p[1]).filter(finite);
  let lo0 = Math.min(...all) - K.pad, hi0 = Math.max(...all) + K.pad;
  if (k === "h") { lo0 = Math.max(0, lo0); hi0 = Math.min(100, hi0); }
  const big = K.steps[K.steps.length - 1];
  let step = big, lo = Math.floor(lo0 / big) * big, hi = Math.ceil(hi0 / big) * big;
  for (const s of K.steps) {
    const l = Math.floor(lo0 / s) * s, u = Math.ceil(hi0 / s) * s;
    if ((u - l) / s <= 4) { step = s; lo = l; hi = u; break; }
  }
  const H = 100, pad = 4, x = (t) => ((t - start) / span) * 1000, y = (v) => H - pad - ((v - lo) / (hi - lo)) * (H - 2 * pad);
  el.querySelector(".ctp.in").setAttribute("d", trendPath(S.in, x, y, gap));
  el.querySelector(".ctp.out").setAttribute("d", trendPath(S.out, x, y, gap));
  const ticks = []; for (let v = lo; v <= hi; v += step) ticks.push(v);
  el.querySelector(".ctgrid").innerHTML = ticks.map((v) => `<line x1="0" x2="1000" y1="${y(v).toFixed(1)}" y2="${y(v).toFixed(1)}"/>`).join("");
  setHtml(el.querySelector(".cty"), ticks.map((v) => `<span style="top:${y(v)}%">${K.ax(v)}</span>`).join(""));
  if (k === "h") {
    // Wohlfühlbereich 40–60 % als Band, Grenze für Schimmelrisiko gestrichelt
    const b0 = Math.max(lo, 40), b1 = Math.min(hi, 60), band = el.querySelector(".ctband");
    band.setAttribute("y", b1 > b0 ? y(b1).toFixed(1) : "0"); band.setAttribute("height", b1 > b0 ? (y(b0) - y(b1)).toFixed(1) : "0");
    const lim = moldLimit(L), on = lim > lo && lim < hi && L.alerts && L.alerts.builtin && L.alerts.builtin.mold !== false;
    el.querySelector(".ctlim").setAttribute("d", on ? `M0 ${y(lim).toFixed(1)}H1000` : "");
    const lt = el.querySelector(".ctlimt");
    setHidden(lt, !on);
    if (on) { lt.style.top = `${y(lim)}%`; lt.textContent = `Schimmel ab ${NF0.format(lim)} %`; }
  }
  // Werte am Linienende (direkte Beschriftung)
  for (const s of ["in", "out"]) {
    const last = S[s][S[s].length - 1], lab = el.querySelector(`.ctend.${s}`);
    setHidden(lab, !last);
    if (last) { lab.style.top = `${y(last[1])}%`; lab.textContent = K.fmt(last[1]); }
  }
  const li = el.querySelector(".ctend.in"), lo2 = el.querySelector(".ctend.out");
  if (!li.hidden && !lo2.hidden && Math.abs(parseFloat(li.style.top) - parseFloat(lo2.style.top)) < 12) {
    const up = parseFloat(li.style.top) < parseFloat(lo2.style.top) ? li : lo2, dn = up === li ? lo2 : li;
    up.style.top = `${parseFloat(up.style.top) - 6}%`; dn.style.top = `${parseFloat(dn.style.top) + 6}%`;
  }
  rangeAxis(el, start, now, days, x, H);
  el._ct = { S, start, span, days, gap, y, fmt: K.fmt };
  if (el._hover !== undefined) climHover(el, el._hover);
}

function climHover(el, frac) {
  useCss(STIL);
  const T = el._ct, tip = el.querySelector(".trtip"), cur = el.querySelector(".trcur");
  if (!T || frac === null) { el._hover = undefined; cur.classList.remove("on"); tip.classList.remove("on"); return; }
  el._hover = frac;
  const t = T.start + frac * T.span, parts = [];
  for (const [k, cls, lbl] of [["in", "cin", "Haus Ø"], ["out", "cout", "Außen"]]) {
    const p = trendAt(T.S[k], t, T.gap), dot = cur.querySelector(`i.${cls}`);
    if (!p) { dot.style.display = "none"; continue; }
    dot.style.display = ""; dot.style.top = `${T.y(p[1])}%`;
    parts.push(`<span class="tk ${k}"><i></i>${lbl} <b>${T.fmt(p[1])}</b></span>`);
  }
  tip.innerHTML = `<span>${rangeClock(t, T.days)}</span>${parts.join("")}`;
  cur.style.left = `${frac * 100}%`; tip.style.left = `${Math.min(Math.max(frac * 100, 15), 85)}%`;
  cur.classList.add("on"); tip.classList.add("on");
}

/* Verlauf je Raum: eine Reihe der gewählten Größe, dazu der aktuelle Wert und die Spanne der letzten 24 h.
   Lesbarkeit: alle Räume mit derselben Skalenhöhe (Temperatur 6°, Feuchte fest 30–80 %), damit gleiche
   Schwankungen gleich groß aussehen; Nacht 22–6 Uhr schattiert, feine Striche alle 6 Stunden, Punkt bei „jetzt“.
   Temperatur mit Soll als gestrichelter Linie; Feuchte mit Wohlfühlband 40–60 % und Abschnitten über der
   Grenze für Schimmelrisiko in Rot. */
const SPARK_W = 200, SPARK_H = 40, SPARK_T_SPAN = 6, SPARK_H_LO = 30, SPARK_H_HI = 80, NIGHT_FROM = 22, NIGHT_TO = 6;
let sparkSeq = 0;
function sparkHTML(a, k = "t") {
  useCss(STIL);
  const id = k === "h" ? a.humId : a.tempId;
  if (!id) return `<span class="kspark none"></span>`;
  const cid = `spc${++sparkSeq}`;
  return `<span class="kspark k-${k}" data-u="spark" data-kind="${k}" data-area="${esc(a.id)}"><span class="spw"><svg viewBox="0 0 ${SPARK_W} ${SPARK_H}" preserveAspectRatio="none" aria-hidden="true">`
    + `<defs><clipPath id="${cid}"><rect class="spclip" x="0" y="0" width="${SPARK_W}" height="0"/></clipPath></defs>`
    + `<g class="spnight"></g><g class="sptick"></g>${k === "h" ? '<rect class="spband" x="0" width="' + SPARK_W + '" y="0" height="0"/>' : ""}`
    + `<path class="spset"/><path class="spl"/>${k === "h" ? `<path class="spov" clip-path="url(#${cid})"/>` : ""}</svg><i class="spdot" hidden></i><span class="sptip"></span></span>`
    + `<small class="sprg"><b class="spv"></b><span class="spr"></span></small></span>`;
}

/** Skala einer Raumkurve: Temperatur immer gleich hoch (mind. 6°) um den eigenen Verlauf, Feuchte fest 30–80 %. */
function sparkScale(vals, k) {
  const day = trendScale(vals, 0);
  if (!day) return null;
  if (k === "h") {
    const lo = Math.max(0, Math.min(SPARK_H_LO, Math.floor((day.min - 2) / 10) * 10));
    const hi = Math.min(100, Math.max(SPARK_H_HI, Math.ceil((day.max + 2) / 10) * 10));
    return { lo, hi, min: day.min, max: day.max };
  }
  return trendScale(vals, SPARK_T_SPAN / 1.15);
}

/** Nachtabschnitte (22–6 Uhr) und volle 6-Stunden-Zeitpunkte im Fenster, in Ortszeit. */
function sparkTimes(start, now) {
  const nights = [], ticks = [], d = new Date(start);
  d.setHours(0, 0, 0, 0);
  for (let day = d.getTime() - 86400000; day <= now; day += 86400000) {
    const n0 = new Date(day); n0.setHours(NIGHT_FROM - 24, 0, 0, 0);
    const n1 = new Date(day); n1.setHours(NIGHT_TO, 0, 0, 0);
    const a = Math.max(start, n0.getTime()), b = Math.min(now, n1.getTime());
    if (b > a) nights.push([a, b]);
    for (const hr of [0, 6, 12, 18]) { const t = new Date(day); t.setHours(hr, 0, 0, 0); if (t > start && t < now) ticks.push(t.getTime()); }
  }
  return { nights, ticks };
}

function updateSpark(el, ctx) {
  useCss(STIL);
  const a = ctx._model.areas.get(el.dataset.area), k = el.dataset.kind || "t";
  const eid = a && (k === "h" ? a.humId : a.tempId);
  if (!eid) return;
  const h = ctx._hass, L = ctx._layout, now = Date.now(), start = now - TREND_MS;
  if (trendEnsure(h, [eid], () => el.isConnected && updateSpark(el, ctx))) return;
  const pts = trendSeries(h, eid) || [];
  let ref = null;
  if (k === "h") ref = L.alerts && L.alerts.builtin && L.alerts.builtin.mold !== false ? moldLimit(L) : null;
  else { const cl = a.climates.map((c) => h.states[c]).find((s) => s && finite(s.attributes.temperature)); ref = cl ? cl.attributes.temperature : null; }
  const vals = pts.filter(([t]) => t >= start).map((p) => p[1]).filter(finite);
  // Soll in die Skala nehmen, wenn es nahe am Verlauf liegt (sonst bliebe die Linie unsichtbar)
  const day = trendScale(vals, 0);
  const near = k === "t" && ref !== null && day && ref >= day.min - 2 && ref <= day.max + 2;
  const sc = sparkScale(near ? [...vals, ref] : vals, k);
  const dot = el.querySelector(".spdot"), fmt = k === "h" ? (v) => `${NF0.format(v)} %` : (v) => `${NF1.format(v)}°`;
  if (!sc || pts.length < 2) {
    el.classList.add("empty"); el.querySelector(".spl").setAttribute("d", ""); setText(el, ".spv", ""); setText(el, ".spr", ""); setHidden(dot, true);
    return;
  }
  el.classList.remove("empty");
  const W = SPARK_W, H = SPARK_H, x = (t) => ((t - start) / TREND_MS) * W, y = (v) => H - 2 - ((v - sc.lo) / (sc.hi - sc.lo)) * (H - 4);
  const line = trendPath(pts, x, y);
  el.querySelector(".spl").setAttribute("d", line);
  // Zeitbezug: Nacht schattiert, Striche alle 6 Stunden – alle 5 Minuten neu (das Fenster wandert mit)
  const slot = Math.floor(now / 300000);
  if (el._slot !== slot) {
    el._slot = slot;
    const T = sparkTimes(start, now);
    el.querySelector(".spnight").innerHTML = T.nights.map(([a0, b0]) => `<rect x="${x(a0).toFixed(1)}" y="0" width="${(x(b0) - x(a0)).toFixed(1)}" height="${H}"/>`).join("");
    el.querySelector(".sptick").innerHTML = T.ticks.map((t) => `<line x1="${x(t).toFixed(1)}" x2="${x(t).toFixed(1)}" y1="0" y2="${H}"/>`).join("");
  }
  const refOn = ref !== null && ref > sc.lo && ref < sc.hi;
  el.querySelector(".spset").setAttribute("d", refOn ? `M0 ${y(ref).toFixed(1)}L${W} ${y(ref).toFixed(1)}` : "");
  if (k === "h") {
    const b0 = Math.max(sc.lo, 40), b1 = Math.min(sc.hi, 60), band = el.querySelector(".spband");
    band.setAttribute("y", b1 > b0 ? y(b1).toFixed(1) : "0"); band.setAttribute("height", b1 > b0 ? (y(b0) - y(b1)).toFixed(1) : "0");
    // über der Grenze: dieselbe Linie rot, auf den Bereich oberhalb der Grenze beschnitten
    el.querySelector(".spclip").setAttribute("height", refOn ? y(ref).toFixed(1) : "0");
    el.querySelector(".spov").setAttribute("d", refOn && day.max > ref ? line : "");
    el.classList.toggle("over", ref !== null && (num(h.states[eid]) ?? pts[pts.length - 1][1]) >= ref);
  }
  // Punkt am Linienende (jetzt) und aktueller Wert
  const last = pts[pts.length - 1];
  setHidden(dot, !last);
  if (last) { dot.style.left = `${(x(last[0]) / W) * 100}%`; dot.style.top = `${(y(last[1]) / H) * 100}%`; }
  const cur = num(h.states[eid]);
  setText(el, ".spv", cur !== null ? fmt(cur) : last ? fmt(last[1]) : "");
  if (k === "h") {
    setText(el, ".spr", day ? `${NF0.format(day.min)}–${NF0.format(day.max)} %` : "");
    el.title = `${a.name}: Luftfeuchte 24 h ${day ? `${NF0.format(day.min)} bis ${NF0.format(day.max)} %` : ""}${ref !== null ? ` · Schimmelrisiko ab ${NF0.format(ref)} %` : ""}`;
  } else {
    setText(el, ".spr", day ? `${NF1.format(day.min)}–${NF1.format(day.max)}°` : "");
    el.title = `${a.name}: 24 h ${day ? `${NF1.format(day.min)} bis ${NF1.format(day.max)} °C` : ""}${ref !== null ? ` · Soll ${NF1.format(ref)} °C` : ""}`;
  }
  el._sp = { pts, start, fmt, lo: sc.lo, hi: sc.hi };
}

function sparkHover(el, frac) {
  useCss(STIL);
  const T = el._sp, tip = el.querySelector(".sptip");
  if (!T || frac === null) { tip.classList.remove("on"); return; }
  const t = T.start + frac * TREND_MS, p = trendAt(T.pts, t);
  if (!p) { tip.classList.remove("on"); return; }
  tip.textContent = `${new Date(t).toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" })} · ${T.fmt(p[1])}`;
  tip.style.left = `${Math.min(Math.max(frac * 100, 20), 80)}%`;
  tip.classList.add("on");
}

/** Thermostate eines Raums als Zeilen in seiner Kachel: Zustand, Soll mit − / +; Tipp öffnet die Details.
 *  Mehrere Thermostate im Raum tragen ihren Namen. */
function climRowsHTML(a, h) {
  if (!a.climates.length) return "";
  useCss(STIL);
  const many = a.climates.length > 1;
  return `<div class="rcls">${a.climates.map((e) => {
    const st = h && h.states[e], nm = many ? esc((st && st.attributes.friendly_name) || e) : "";
    return `<div class="tile row climate rcl" data-u="tile" data-eid="${esc(e)}" data-act="more" data-long="1">
      <span class="rcn">${nm ? `<b>${nm}</b>` : ""}<span class="tstate"></span></span>
      <span class="rbtns"><button class="btn" data-act="clim" data-step="-1" data-eid="${esc(e)}" title="Kälter">${icon("mdi:minus")}</button><span class="ttarget"></span><button class="btn" data-act="clim" data-step="1" data-eid="${esc(e)}" title="Wärmer">${icon("mdi:plus")}</button></span></div>`;
  }).join("")}</div>`;
}

export { absHum, climLoad, climRowsHTML, climHover, isIndoor, climRooms, climTrendHTML, COMFORT, dewPoint, humRooms, MOLD_HYST, outdoorClim, outdoorHumId, outdoorTemp, outdoorTempId, roomTarget, sparkHover, sparkHTML, trendEnsure, tempDev, trendSeries, updateClimTrend, updateSpark, ventAdvice, weatherId };
