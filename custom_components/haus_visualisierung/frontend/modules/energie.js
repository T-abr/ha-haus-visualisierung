/* Haus Visualisierung – Energie-Seite: Fluss, Kennzahlen, Bilanz heute, Verlauf 24 h. */

import { batteryIcon, dc, esc, icon, isOn, NF0, NF1, num, powerW, setHidden, setHtml, setIcon, setText, setWidth, UPD } from "./grundlagen.js";
import { axisCut, axisKey, DAY_MS, dayHours, finite, longEnsure, longSeries, rangeChips, rangeGet, RANGES, TREND_BUCKET, TREND_GAP, TREND_MS, trendAt, trendPath } from "./verlauf.js";
import { trendEnsure, trendSeries } from "./klima.js";
import { costToday, enPriceHTML, priceInfo, unitFactor, updateEnPrice } from "./strompreis.js";
import { calcOwn, energyPvW, energySoc, headerOf } from "./solar.js";
import { energieAuto } from "./erkennung.js";
import { defCss, useCss } from "./stile.js";

/* Stile dieses Moduls (kommen erst in die Seite, wenn es etwas anzeigt) */
const STIL = defCss("energie", `
/* Energie */
.eflow,.enside{padding:12px 16px 14px;min-width:0}
.dense .eflow,.dense .enside{padding:9px 12px 12px;border-radius:16px}
.efwrap{position:relative;height:350px;max-width:560px;margin:0 auto}
.dense .efwrap{height:330px}
.efwrap svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.eft{stroke:var(--hv-line);stroke-width:3;vector-effect:non-scaling-stroke;stroke-linecap:round}
.efd{stroke-width:6;vector-effect:non-scaling-stroke;stroke-linecap:round;stroke-dasharray:0 16;animation:hvflow 1.2s linear infinite}
.efd.pv{stroke:#ffc457}
.efd.grid{stroke:#b39cff}
.efd.bat{stroke:var(--hv-ok)}
.efd.wb{stroke:var(--hv-cool)}
.efd.rev{animation-direction:reverse}
.efd.off{display:none}
@media (prefers-reduced-motion:reduce){.efd{animation:none;stroke-dasharray:none;stroke-width:3;opacity:.8}}
.enode{position:absolute;transform:translate(-50%,-50%);width:112px;display:flex;flex-direction:column;align-items:center;gap:2px;padding:8px 6px;border-radius:16px;background:rgba(16,22,34,.88);border:1px solid var(--hv-line);text-align:center}
.enode:hover{border-color:rgba(255,255,255,.22)}
.enic{width:40px;height:40px;border-radius:50%;display:grid;place-items:center;background:var(--hv-surface-2);color:var(--hv-dim)}
.enic ha-icon{--mdc-icon-size:22px}
.enode b{font-size:17px;font-weight:400;font-variant-numeric:tabular-nums;white-space:nowrap}
.enode small{font-size:12px;color:var(--hv-dim);white-space:nowrap;max-width:100%;overflow:hidden;text-overflow:ellipsis}
.enode.pv .enic{color:#ffc457;background:rgba(255,196,87,.14)}
.eflow.producing .enode.pv .enic{box-shadow:0 0 16px rgba(255,196,87,.35)}
.enode.grid .enic{color:#b39cff;background:rgba(179,156,255,.14)}
.enode.bat .enic{color:var(--hv-ok);background:rgba(79,209,139,.14)}
.enode.wb .enic{color:var(--hv-cool);background:rgba(99,199,255,.14)}
.enode.hub{width:128px;padding:10px 6px}
/* Mehrere PV-Anlagen bzw. Akkus: kleinere Knoten, Leistung in einer Zeile darunter */
.efwrap.tall{height:430px}
.enode.sm{width:100px;padding:6px 5px;gap:1px}
.enode.sm .enic{width:30px;height:30px}
.enode.sm .enic ha-icon{--mdc-icon-size:18px}
.enode.sm b{font-size:15px}
.enode em{font-style:normal;font-size:11px;color:var(--hv-dim);white-space:nowrap;min-height:13px}
.enode.hub .enic{width:48px;height:48px;color:var(--hv-text);background:rgba(255,255,255,.12)}
.enode.hub b{font-size:20px}
.enside .trh+.ctstats{margin-bottom:14px}
.enside .cts b{font-size:20px}
.ensplit{display:flex;height:10px;border-radius:5px;overflow:hidden;background:var(--hv-surface-2);margin:2px 0 6px}
.ensplit i{display:block;height:100%}
.ensplit .own{background:var(--hv-ok)}
.ensplit .imp{background:#b39cff}
.ensplitl{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:12px;color:var(--hv-dim)}
.ensplitl span{display:inline-flex;align-items:center;gap:6px}
.ensplitl i{width:9px;height:9px;border-radius:50%}
.ensplitl .own i{background:var(--hv-ok)}
.ensplitl .imp i{background:#b39cff}
.enp{fill:none;stroke-width:2;vector-effect:non-scaling-stroke;stroke-linejoin:round;stroke-linecap:round}
.enp.pv{stroke:#ffc457}
.enp.use{stroke:#63c7ff}
.enp.grid{stroke:#b39cff;stroke-width:1.6;opacity:.9}
.ena.pv{fill:rgba(255,196,87,.14);stroke:none}
.enzero{stroke:rgba(255,255,255,.3);stroke-width:1;vector-effect:non-scaling-stroke}
/* Zeitraum der Verläufe: 24 h, Woche, Monat, Jahr */
.enbars rect.pv{fill:#ffc457;opacity:.9}
.enbars rect.use{fill:#63c7ff;opacity:.85}
.enper{margin-bottom:12px}
/* Rückblick: Monat gegen Vormonat und Vorjahr, Rekorde */
.narrow .efwrap{height:310px}
.narrow .enode{width:92px;padding:6px 4px}
.narrow .enode.hub{width:104px}
.narrow .enic{width:34px;height:34px}
.narrow .enode b{font-size:15px}
.narrow .efwrap.tall{height:400px}
.narrow .enode.sm{width:88px}
`);

/* ---------- Energie-Seite: Fluss, Kennzahlen, Bilanz heute, Verlauf 24 h bzw. Energie je Tag/Monat ---------- */
/* Quellen: „Energie auf dem Dach“ (PV, Akku-Ladestand, Hausverbrauch, Netz), Speicher-Leistung und Wallbox.
   Vorzeichen: Netz positiv = Bezug, Speicher positiv = Laden (beides umkehrbar). Eine Recorder-Abfrage für alle Leistungen.
   Farben (dunkle Fläche): PV #ffc457, Verbrauch #63c7ff, Netz #b39cff. */
const EN_PV = "#ffc457", EN_USE = "#63c7ff", EN_GRID = "#b39cff";
const BAT_RE = /(akku|batter|battery|hausspeicher|stromspeicher)/i;
/* Nicht die Speicher-Leistung: andere Größen und reine Lade- bzw. Entladesensoren (immer ≥ 0, z. B. Growatt
   „Battery Charge/Discharge Power“). Würde einer davon gewählt, fehlte die Gegenrichtung im Fluss. */
const BAT_NOT = /(pv|solar|grid|netz|soc|wallbox|evcc|lade|charg)/i;
const EN_POS = { pv: [50, 14], grid: [12, 50], bat: [88, 50], wb: [50, 86] };

/** Speicher umkehren? Eingestellt (true/false) gilt; sonst (null = automatisch) an, wenn der Speicher die Leistung aus dem
 *  Energie-Dashboard ist, denn dort gilt positiv = Entladen. */
const batInvOf = (E, A, bat) => (typeof E.battery_invert === "boolean" ? E.battery_invert : !!(bat && A && A.batRate && bat === A.battery_power));

/** Welche Sensoren die Energie-Seite nutzt; null = keine Energiedaten. */
function energyCfg(h, L, tech, price) {
  const E = L.energy || {};
  if (E.enabled === false) return null;
  const H = headerOf(h, L);
  const S = (e) => (e && h.states[e] ? e : "");
  const pv = S(H.pv), grid = S(H.grid), house = S(H.power), soc = S(H.battery);
  const wb = (tech && tech.wb && tech.wb.power) || "";
  const lbl = (e) => `${e} ${h.states[e].attributes.friendly_name || ""}`;
  const A = energieAuto(h), autoBat = A.battery_power && ![pv, grid, house, wb].includes(A.battery_power) ? A.battery_power : "";
  // Speicher aus getrennten Sensoren (Rechen-Sensor) vor der Erkennung; er hat schon das richtige Vorzeichen, ebenso das berechnete Netz
  const calcBat = calcOwn(h, L, "bat"), calcGrid = calcOwn(h, L, "grid");
  const bat = S(E.battery_power) || calcBat || autoBat || Object.keys(h.states).find((e) => e.startsWith("sensor.") && dc(h.states[e]) === "power" && ![pv, grid, house, wb].includes(e)
    && BAT_RE.test(lbl(e)) && !BAT_NOT.test(lbl(e))) || "";
  if (!pv && !grid && !house && !bat) return null;
  const batInv = batInvOf(E, A, bat) && !(bat && bat === calcBat);
  return { pv, grid, house, soc, bat, wb, wbOn: (tech && tech.wb && tech.wb.charging) || "", gridInv: !!E.grid_invert && !(grid && grid === calcGrid), batInv, price: (price && price.sensor) || "",
    ...plantsOf(h, E, A, pv, bat, soc, batInv) };
}

/** Bis zu 3 PV-Anlagen und 3 Akkus, je ein Knoten im Fluss. Die erste ist die Anlage von oben (pv bzw. bat/soc); weitere
 *  eingestellt (`energy.pvs`/`energy.bats` ab Eintrag 2), sonst automatisch aus derselben Quelle wie die erste
 *  (alle mit Label bzw. alle im Energie-Dashboard). Aus einer anderen Quelle nie, sonst zählte eine Anlage doppelt.
 *  pvs: [{e, name}], bats: [{e, soc, inv, kwh, name}] */
function plantsOf(h, E, A, pv, bat, soc, batInv) {
  const S = (e) => (e && h.states[e] ? e : "");
  const P = Array.isArray(E.pvs) ? E.pvs : [], B = Array.isArray(E.bats) ? E.bats : [];
  const nm = (L, i) => ((L[i] && L[i].name) || "").trim();
  let pvs = pv ? [{ e: pv, name: nm(P, 0) }] : [];
  const pvSet = [1, 2].map((i) => ({ e: S(P[i] && P[i].e), name: nm(P, i) })).filter((x) => x.e && x.e !== pv);
  if (pvSet.length) pvs = [...pvs, ...pvSet];
  else if (pv) { const src = (A.pvAll || []).find((l) => l.includes(pv)); if (src) pvs = [...pvs, ...src.filter((e) => e !== pv).map((e) => ({ e, name: "" }))]; }
  const kwh = (i) => Math.max(0, Number(B[i] && B[i].kwh) || 0);
  let bats = bat || soc ? [{ e: bat, soc, inv: batInv, kwh: kwh(0), name: nm(B, 0) }] : [];
  const batSet = [1, 2].map((i) => ({ e: S(B[i] && B[i].power), soc: S(B[i] && B[i].soc), inv: !!(B[i] && B[i].invert), kwh: kwh(i), name: nm(B, i) }))
    .filter((x) => (x.e || x.soc) && x.e !== bat);
  if (batSet.length) bats = [...bats, ...batSet];
  else if (bat) {
    const src = (A.batAll || []).find((l) => l.some((x) => x.e === bat));
    // Umkehren wie bei der ersten Anlage: eingestellt gilt, sonst je Quelle (Energie-Dashboard: Entladen positiv)
    if (src) bats = [...bats, ...src.filter((x) => x.e !== bat).map((x, i) => ({ e: x.e, soc: x.soc, inv: typeof E.battery_invert === "boolean" ? E.battery_invert : x.inv, kwh: kwh(i + 1), name: "" }))];
    if (src && !soc) { const first = src.find((x) => x.e === bat); if (first && first.soc) bats[0].soc = first.soc; }
  }
  return { pvs: pvs.slice(0, 3), bats: bats.slice(0, 3) };
}
const energyWatch = (c) => (c ? [c.pv, c.grid, c.house, c.soc, c.bat, c.wb, c.wbOn, ...c.pvs.map((x) => x.e), ...c.bats.flatMap((x) => [x.e, x.soc])].filter(Boolean) : []);
const energyIds = (c) => (c ? [...new Set([c.pv, c.grid, c.house, c.bat, c.price, ...c.pvs.map((x) => x.e), ...c.bats.map((x) => x.e)].filter(Boolean))] : []);
const kwTxt = (w) => (w === null ? "–" : Math.abs(w) >= 1000 ? `${NF1.format(w / 1000)} kW` : `${NF0.format(w)} W`);
const kwhTxt = (wh) => (wh === null ? "–" : `${NF1.format(wh / 1000)} kWh`);
const pctTxt = (v) => (v === null ? "–" : `${NF0.format(Math.round(v * 100))} %`);
const clamp01 = (v) => Math.max(0, Math.min(1, v));

/** Leistungen jetzt in W, mit Vorzeichen wie oben. Gesamtverbrauch aus der Bilanz (PV + Netz − Speicher). */
function energyFlows(pv, grid, bat, house, wb) {
  const p = pv === null ? null : Math.max(0, pv);
  const total = grid !== null ? Math.max(0, (p || 0) + grid - (bat || 0)) : house !== null ? house + (wb || 0) : null;
  const home = house !== null ? Math.max(0, house) : total !== null ? Math.max(0, total - (wb || 0)) : null;
  const imp = grid === null ? null : Math.max(0, grid), exp = grid === null ? null : Math.max(0, -grid);
  return {
    pv: p, grid, bat, wb, home, total, imp, exp,
    autark: total && imp !== null ? clamp01(1 - imp / total) : total === 0 && imp !== null ? 1 : null,
    own: p !== null && p > 50 && exp !== null ? clamp01(1 - exp / p) : null,
  };
}

function energyNow(h, c) {
  const W = (e) => (e ? powerW(h.states[e]) : null);
  const g = W(c.grid);
  // je Anlage (PV ≥ 0, Speicher mit Vorzeichen: Laden positiv) und Summen
  const pvs = c.pvs.map((x) => { const w = W(x.e); return w === null ? null : Math.max(0, w); });
  const bats = c.bats.map((x) => { const w = W(x.e); return w === null ? null : x.inv ? -w : w; });
  const sum = (l) => (l.some((w) => w !== null) ? l.reduce((a, w) => a + (w || 0), 0) : null);
  return { ...energyFlows(sum(pvs), g === null ? null : c.gridInv ? -g : g, sum(bats), W(c.house), W(c.wb)), pvs, bats };
}

/* Lage der Knoten in % (x, y): PV oben in einer Reihe, Akkus rechts untereinander; mit 2–3 Akkus wird der Fluss höher */
const PV_X = [[50], [30, 70], [18, 50, 82]];
const BAT_Y = [[50], [40, 66], [36, 60, 84]];
/** Knoten des Flusses: [{k, cls, x, y, ic, lbl, eid}]; k = Schlüssel (pv0…pv2, grid, bat0…bat2, wb). */
function flowNodes(c) {
  const out = [], np = c.pvs.length, nb = c.bats.length, tall = nb > 1;
  c.pvs.forEach((p, i) => out.push({ k: `pv${i}`, cls: "pv", x: PV_X[np - 1][i], y: tall ? 12 : 14, ic: "mdi:solar-power-variant", lbl: np > 1 ? p.name || `PV ${i + 1}` : p.name || "Erzeugung", eid: p.e }));
  if (c.grid) out.push({ k: "grid", cls: "grid", x: 12, y: 50, ic: "mdi:transmission-tower", lbl: "Netz", eid: c.grid });
  c.bats.forEach((b, i) => out.push({ k: `bat${i}`, cls: "bat", x: 88, y: BAT_Y[nb - 1][i], ic: "mdi:battery", lbl: nb > 1 ? b.name || `Akku ${i + 1}` : b.name || "Speicher", eid: b.soc || b.e }));
  if (c.wb) out.push({ k: "wb", cls: "wb", x: 50, y: tall ? 88 : 86, ic: "mdi:ev-station", lbl: "Wallbox", eid: c.wb });
  return out;
}

function energyFlowHTML(c) {
  useCss(STIL);
  const N = flowNodes(c), many = c.pvs.length > 1 || c.bats.length > 1;
  const sm = (n) => ((n.cls === "pv" && c.pvs.length > 1) || (n.cls === "bat" && c.bats.length > 1) ? " sm" : "");
  const node = (n) => `<button class="enode ${n.cls}${sm(n)}" data-k="${n.k}" style="left:${n.x}%;top:${n.y}%" data-act="more" data-eid="${esc(n.eid)}" title="${esc(n.lbl)}"><span class="enic">${icon(n.ic)}</span><b></b><small>${esc(n.lbl)}</small>${many && (n.cls === "pv" || n.cls === "bat") ? "<em></em>" : ""}</button>`;
  const line = (n) => `<line class="eft ${n.cls}" x1="${n.x}" y1="${n.y}" x2="50" y2="50"/><line class="efd ${n.cls} off" data-k="${n.k}" x1="${n.x}" y1="${n.y}" x2="50" y2="50"/>`;
  return `<div class="glass eflow" data-u="energy">
    <div class="trh"><span class="trt">${icon("mdi:transit-connection-variant")}Energiefluss</span></div>
    <div class="efwrap${c.bats.length > 1 ? " tall" : ""}"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">${N.map(line).join("")}</svg>
      ${N.map(node).join("")}
      <button class="enode hub" style="left:50%;top:50%" data-act="more" data-eid="${esc(c.house || c.grid || c.pv)}"><span class="enic">${icon("mdi:home-lightning-bolt-outline")}</span><b></b><small>Haus</small></button>
    </div></div>`;
}

/** Fluss und Kennzahlen „jetzt“ – sofort bei jedem neuen Wert. */
function updateEnergy(el, ctx) {
  useCss(STIL);
  const c = ctx._model.energy;
  if (!c) return;
  const h = ctx._hass, F = energyNow(h, c), soc = energySoc(h, c);
  const sig = energyWatch(c).map((e) => { const s = h.states[e]; return s ? s.state : ""; }).join(";");
  if (el._sig === sig) return;
  el._sig = sig;
  const wbOn = c.wbOn ? isOn(h.states[c.wbOn]) : F.wb !== null && F.wb > 50;
  const many = c.pvs.length > 1 || c.bats.length > 1;
  const set = (k, val, sub, em) => { const n = el.querySelector(`.enode[data-k="${k}"]`) || el.querySelector(`.enode.${k}`); if (!n) return; setText(n, "b", val); setText(n, "small", sub); if (em !== undefined) setText(n, "em", em); };
  const batTxt = (w) => (w === null || Math.abs(w) <= 20 ? "" : `${w > 0 ? "lädt" : "entlädt"} ${kwTxt(Math.abs(w))}`);
  if (many) {
    // je Anlage: Name bleibt stehen, Leistung bzw. Laden/Entladen in der Zeile darunter
    const nodes = flowNodes(c);
    c.pvs.forEach((p, i) => set(`pv${i}`, kwTxt(F.pvs[i]), nodes.find((n) => n.k === `pv${i}`).lbl, ""));
    c.bats.forEach((b, i) => {
      const s = b.soc ? num(h.states[b.soc]) : null;
      set(`bat${i}`, s !== null ? `${NF0.format(s)} %` : kwTxt(F.bats[i] === null ? null : Math.abs(F.bats[i])), nodes.find((n) => n.k === `bat${i}`).lbl, s !== null ? batTxt(F.bats[i]) || "Ruhe" : batTxt(F.bats[i]));
      if (s !== null) setIcon(el.querySelector(`.enode[data-k="bat${i}"]`) || el, ".enic ha-icon", batteryIcon(s));
    });
  } else {
    set("pv0", kwTxt(F.pv), c.pvs[0] && c.pvs[0].name ? c.pvs[0].name : "Erzeugung");
    const bs = c.bats[0] && c.bats[0].soc ? num(h.states[c.bats[0].soc]) : null;
    set("bat0", bs !== null ? `${NF0.format(bs)} %` : kwTxt(F.bat === null ? null : Math.abs(F.bat)),
      batTxt(F.bat) || (c.bats[0] && c.bats[0].name) || "Speicher");
    if (bs !== null) setIcon(el.querySelector(".enode.bat") || el, ".enic ha-icon", batteryIcon(bs));
  }
  set("grid", kwTxt(F.grid === null ? null : Math.abs(F.grid)), F.grid === null ? "Netz" : F.grid < -20 ? "Einspeisung" : F.grid > 20 ? "Bezug" : "Netz");
  set("wb", kwTxt(F.wb), wbOn ? "lädt" : "Wallbox");
  set("hub", kwTxt(F.home), "Haus");
  // Punkte laufen in Flussrichtung; Richtung ist Knoten → Haus, rev = Haus → Knoten
  const flow = { grid: F.grid, wb: F.wb === null ? null : wbOn || F.wb > 50 ? -F.wb : 0 };
  F.pvs.forEach((w, i) => { flow[`pv${i}`] = w; });
  F.bats.forEach((w, i) => { flow[`bat${i}`] = w === null ? null : -w; });
  for (const [k, w] of Object.entries(flow)) {
    const d = el.querySelector(`.efd[data-k="${k}"]`);
    if (!d) continue;
    const on = w !== null && Math.abs(w) > 20;
    d.classList.toggle("off", !on);
    d.classList.toggle("rev", on && w < 0);
    if (on) d.style.animationDuration = Math.abs(w) >= 3000 ? "0.7s" : Math.abs(w) >= 1000 ? "1.1s" : "1.7s";
  }
  el.classList.toggle("producing", F.pv !== null && F.pv > 20);
  // Seitenkopf und Kennzahlen „jetzt“
  const page = el.getRootNode();
  const st = page.querySelector && page.querySelector(".ensub");
  if (st) setText(st, ".ct", F.exp !== null && F.exp > 50 ? `Speist ${kwTxt(F.exp)} ein` : F.imp !== null && F.imp > 50 ? `Bezieht ${kwTxt(F.imp)} aus dem Netz` : F.grid !== null ? "Netz ausgeglichen" : "");
  const now = page.querySelector && page.querySelector(".ennow");
  if (now) {
    const stat = (lbl, val, sub = "") => `<span class="cts"><small>${lbl}</small><b>${val}</b>${sub ? `<em>${sub}</em>` : ""}</span>`;
    setHtml(now, [
      F.autark !== null ? stat("Autarkie", pctTxt(F.autark), "Verbrauch aus eigener Energie") : "",
      F.own !== null ? stat("Eigenverbrauch", pctTxt(F.own), "der PV-Leistung im Haus") : "",
      F.total !== null && c.grid ? stat("Verbrauch gesamt", kwTxt(F.total), c.wb && F.wb ? `davon Wallbox ${kwTxt(F.wb)}` : "") : "",
      soc !== null ? stat(c.bats.length > 1 ? "Akkus gesamt" : "Speicher", `${NF0.format(soc)} %`, F.bat !== null && Math.abs(F.bat) > 20 ? batTxt(F.bat) : "Ruhe") : "",
    ].join("") || `<span class="cts"><small>Jetzt</small><b>–</b></span>`);
  }
}

/** Werte je 5 Minuten auf gemeinsamem Raster (NaN = keine Daten). */
function rasterSeries(pts, start, now, f = 1) {
  const n = Math.ceil((now - start) / TREND_BUCKET) + 1, out = new Float64Array(n).fill(NaN);
  if (!pts) return out;
  let i = 0;
  for (let k = 0; k < n; k++) {
    const t = Math.min(now, start + k * TREND_BUCKET);
    while (i < pts.length - 1 && pts[i + 1][0] <= t) i++;
    const p = pts[i];
    if (p && p[0] <= t + TREND_BUCKET && t - p[0] <= TREND_GAP && finite(p[1])) out[k] = p[1] * f;
  }
  return out;
}

/** Reihen der letzten 24 h (W) und Bilanz seit Mitternacht (Wh). Höchstens alle 15 s neu gerechnet. */
function energySeries(ctx, force) {
  const c = ctx._model.energy, h = ctx._hass, now = Date.now();
  if (ctx._enS && ctx._enS.c === c && now - ctx._enS.at < 15000 && !force) return ctx._enS;
  const start = now - TREND_MS;
  const unit = (e) => (e && h.states[e] && h.states[e].attributes.unit_of_measurement === "kW" ? 1000 : 1);
  const get = (e, inv) => (e ? rasterSeries(trendSeries(h, e), start, now, unit(e) * (inv ? -1 : 1)) : null);
  const n = Math.ceil((now - start) / TREND_BUCKET) + 1;
  // mehrere PV-Anlagen bzw. Akkus: Summe je 5 Minuten (NaN nur, wenn keine Anlage einen Wert hat)
  const sumOf = (list) => {
    const rows = list.filter(Boolean);
    if (rows.length < 2) return rows[0] || null;
    const out = new Float64Array(n).fill(NaN);
    for (let k = 0; k < n; k++) for (const r of rows) if (finite(r[k])) out[k] = (finite(out[k]) ? out[k] : 0) + r[k];
    return out;
  };
  const pvs = c.pvs.length > 1 ? c.pvs.map((x) => get(x.e)).map((r) => r && r.map((v) => (finite(v) ? Math.max(0, v) : v))) : [get(c.pv)];
  const pv = sumOf(pvs);
  const bat = c.bats.length > 1 ? sumOf(c.bats.map((x) => get(x.e, x.inv))) : get(c.bat, c.batInv);
  const grid = get(c.grid, c.gridInv), house = get(c.house);
  const use = new Float64Array(n).fill(NaN);
  for (let k = 0; k < n; k++) {
    const F = energyFlows(pv ? (finite(pv[k]) ? pv[k] : null) : null, grid && finite(grid[k]) ? grid[k] : null, bat && finite(bat[k]) ? bat[k] : null, house && finite(house[k]) ? house[k] : null, null);
    if (house && finite(house[k])) use[k] = house[k];
    else if (!house && F.total !== null && (!c.pv || (pv && finite(pv[k])))) use[k] = F.total;
  }
  // Bilanz seit Mitternacht: 5-Minuten-Mittelwerte × 5 Minuten
  const mid = new Date(now); mid.setHours(0, 0, 0, 0);
  const k0 = Math.max(0, Math.ceil((mid.getTime() - start) / TREND_BUCKET));
  const dt = TREND_BUCKET / 3600000;
  const sum = (arr, fn) => { if (!arr) return null; let s = 0, any = false; for (let k = k0; k < n; k++) if (finite(arr[k])) { s += fn(arr[k]) * dt; any = true; } return any ? s : null; };
  const day = { pv: sum(pv, (v) => Math.max(0, v)), imp: sum(grid, (v) => Math.max(0, v)), exp: sum(grid, (v) => Math.max(0, -v)) };
  day.pvs = pvs.map((r) => sum(r, (v) => Math.max(0, v)));
  let tot = 0, anyT = false;
  if (grid) for (let k = k0; k < n; k++) if (finite(grid[k])) { tot += Math.max(0, (pv && finite(pv[k]) ? Math.max(0, pv[k]) : 0) + grid[k] - (bat && finite(bat[k]) ? bat[k] : 0)) * dt; anyT = true; }
  day.use = anyT ? tot : sum(house, (v) => Math.max(0, v));
  day.autark = day.use && day.imp !== null ? clamp01(1 - day.imp / day.use) : null;
  day.own = day.pv && day.pv > 50 && day.exp !== null ? clamp01(1 - day.exp / day.pv) : null;
  ctx._enS = { c, at: now, start, now, S: { pv, use, grid, bat }, day };
  return ctx._enS;
}

function enLoad(el, ctx) {
  const c = ctx._model.energy;
  const rerun = () => ctx.shadowRoot.querySelectorAll('[data-u="enday"],[data-u="entrend"],[data-u="enprice"],[data-u="dzen"],[data-u="dztag"],[data-u="dzheute"]').forEach((x) => { if (x.isConnected) { x._force = true; UPD[x.dataset.u].run(x, ctx); x._force = false; } });
  return trendEnsure(ctx._hass, energyIds(c), rerun);
}

/** Seiten im neuen Design: Bilanz und Kurven seit Mitternacht; null, solange der Verlauf lädt. */
function energyToday(el, ctx) {
  if (enLoad(el, ctx)) return null;
  const E = energySeries(ctx, el._force), mid = new Date(E.now); mid.setHours(0, 0, 0, 0);
  const pts = (arr) => (arr ? Array.from(arr, (v, k) => [Math.min(E.now, E.start + k * TREND_BUCKET), v]).filter((p) => p[0] >= mid.getTime()) : []);
  return { day: E.day, pv: pts(E.S.pv), use: pts(E.S.use), mid: mid.getTime(), now: E.now };
}

/** Preis-Verlauf des Sensors, wenn er selbst keine Preisliste liefert */
function priceHist(ctx, E) {
  const c = ctx._model.energy, h = ctx._hass, st = c.price && h.states[c.price], f = st ? unitFactor(st.attributes.unit_of_measurement) : null;
  return st && f !== null && !priceInfo(h, ctx._model.price).slots.length ? rasterSeries(trendSeries(h, c.price), E.start, E.now, f) : null;
}
/** Kosten seit Mitternacht (erst nach energyToday, dann ist der Verlauf geladen); null ohne Netz oder Preis. */
function energyCost(ctx) {
  const c = ctx._model.energy, p = ctx._model.price;
  if (!c || !c.grid || !p) return null;
  const E = energySeries(ctx);
  return costToday(E, priceInfo(ctx._hass, p), p, priceHist(ctx, E));
}

function enDayHTML(withDay = true) {
  useCss(STIL);
  return `<div class="glass enside" data-u="enday"${withDay ? "" : ` data-noday="1"`}>
    <div class="trh"><span class="trt">${icon("mdi:gauge")}Jetzt</span></div><div class="ctstats ennow"></div>
    ${withDay ? `<div class="trh"><span class="trt">${icon("mdi:calendar-today")}Heute</span><span class="enhint">seit Mitternacht, aus dem Verlauf berechnet</span></div>
    <div class="ctstats enday"><span class="cts"><small>Heute</small><b>–</b><em>Lade Verlauf …</em></span></div>
    <div class="ensplit" hidden><i class="own"></i><i class="imp"></i></div><div class="ensplitl" hidden></div>` : ""}</div>`;
}

function updateEnDay(el, ctx) {
  useCss(STIL);
  const c = ctx._model.energy;
  if (!c || el.dataset.noday) return;
  if (enLoad(el, ctx)) return;
  const now = Date.now();
  if (el._drawn && now - el._drawn < 15000 && !el._force) {
    if (!el._tq) el._tq = setTimeout(() => { el._tq = 0; if (el.isConnected) { el._force = true; updateEnDay(el, ctx); el._force = false; } }, 15000 - (now - el._drawn));
    return;
  }
  el._drawn = now;
  const { day: D } = energySeries(ctx, el._force);
  const stat = (lbl, val, sub = "") => `<span class="cts"><small>${lbl}</small><b>${val}</b>${sub ? `<em>${sub}</em>` : ""}</span>`;
  const any = [D.pv, D.use, D.imp, D.exp].some((v) => v !== null);
  setHtml(el.querySelector(".enday"), any ? [
    D.pv !== null ? stat("Erzeugt", kwhTxt(D.pv)) : "",
    D.use !== null ? stat("Verbraucht", kwhTxt(D.use)) : "",
    D.imp !== null ? stat("Bezogen", kwhTxt(D.imp)) : "",
    D.exp !== null ? stat("Eingespeist", kwhTxt(D.exp)) : "",
    D.autark !== null ? stat("Autarkie", pctTxt(D.autark)) : "",
    D.own !== null ? stat("Eigenverbrauch", pctTxt(D.own)) : "",
  ].join("") : stat("Heute", "–", "Noch kein Verlauf aufgezeichnet (Recorder)."));
  const bar = el.querySelector(".ensplit"), lab = el.querySelector(".ensplitl");
  const show = D.autark !== null && D.use > 0;
  setHidden(bar, !show); setHidden(lab, !show);
  if (show) {
    setWidth(bar.querySelector(".own"), D.autark * 100); setWidth(bar.querySelector(".imp"), (1 - D.autark) * 100);
    setHtml(lab, `<span class="own"><i></i>eigene Energie ${kwhTxt(D.use - D.imp)}</span><span class="imp"><i></i>aus dem Netz ${kwhTxt(D.imp)}</span>`);
  }
}

function enTrendHTML(c) {
  useCss(STIL);
  return `<div class="glass ctrend entrend" data-u="entrend">
    <div class="trh"><span class="trt">${icon("mdi:chart-areaspline")}<span class="trn">${rangeGet("energie") > 1 ? "Energie" : "Leistung"}</span> <span class="trr">${RANGES[rangeGet("energie")].label}</span></span>${rangeChips("energie")}
      ${c.pv ? `<span class="ctl pv"><i></i>PV<b></b></span>` : ""}<span class="ctl use"><i></i>Verbrauch<b></b></span>${c.grid ? `<span class="ctl grid" title="unter null = Einspeisung"><i></i>Netz<b></b></span>` : ""}</div>
    <div class="ctstats enper" hidden></div>
    <div class="trc enc"><svg viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true"><g class="trgrid"></g><g class="ctgrid"></g><g class="enbars"></g><line class="enzero" x1="0" x2="1000"/>
      <path class="ena pv"/><path class="enp grid"/><path class="enp use"/><path class="enp pv"/></svg>
      <div class="cty"></div><div class="trx"></div><div class="trcur"><i class="pv"></i><i class="use"></i><i class="grid"></i></div><div class="trtip"></div>
      <div class="trmsg">${icon("mdi:loading", "spin")}Lade Verlauf …</div></div></div>`;
}

function updateEnTrend(el, ctx) {
  useCss(STIL);
  const c = ctx._model.energy;
  if (!c) return;
  const h = ctx._hass, msg = el.querySelector(".trmsg");
  const F = energyNow(h, c);
  setText(el, ".ctl.pv b", kwTxt(F.pv)); setText(el, ".ctl.use b", kwTxt(c.house ? F.home : F.total)); setText(el, ".ctl.grid b", kwTxt(F.grid));
  const days = rangeGet("energie");
  el.classList.toggle("long", days > 1);
  setText(el, ".trn", days > 1 ? "Energie" : "Leistung"); setText(el, ".trr", RANGES[days].label);
  setHidden(el.querySelector(".enper"), days === 1);
  if (days > 1) { enBars(el, ctx, days); return; }
  el.querySelector(".enbars").innerHTML = "";
  if (enLoad(el, ctx)) { setHidden(msg, false); msg.innerHTML = `${icon("mdi:loading", "spin")}Lade Verlauf …`; return; }
  const now = Date.now();
  if (el._drawn && now - el._drawn < 15000 && !el._force) {
    if (!el._tq) el._tq = setTimeout(() => { el._tq = 0; if (el.isConnected) { el._force = true; updateEnTrend(el, ctx); el._force = false; } }, 15000 - (now - el._drawn));
    return;
  }
  const E = energySeries(ctx, el._force), { start } = E;
  const toPts = (arr) => (arr ? Array.from(arr, (v, k) => [Math.min(E.now, start + k * TREND_BUCKET), v]) : []);
  const S = { pv: toPts(E.S.pv), use: toPts(E.S.use), grid: toPts(E.S.grid) };
  const vals = [...S.pv, ...S.use, ...S.grid].map((p) => p[1]).filter(finite);
  if (vals.length < 3) {
    setHidden(msg, false);
    msg.innerHTML = `${icon("mdi:chart-line-variant")}Noch kein Verlauf aufgezeichnet (Recorder).`;
    el.classList.add("nodata"); return;
  }
  setHidden(msg, true); el.classList.remove("nodata");
  el._drawn = now;
  const lo0 = Math.min(0, ...vals) / 1000, hi0 = Math.max(500, ...vals) / 1000;
  let step = 50, lo = 0, hi = 50;
  for (const s of [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50]) {
    const l = Math.floor(lo0 / s) * s, u = Math.ceil(hi0 / s) * s;
    if ((u - l) / s <= 4) { step = s; lo = l; hi = u; break; }
  }
  const H = 100, pad = 4, x = (t) => ((t - start) / TREND_MS) * 1000, y = (w) => H - pad - ((w / 1000 - lo) / (hi - lo)) * (H - 2 * pad);
  for (const k of ["pv", "use", "grid"]) el.querySelector(`.enp.${k}`).setAttribute("d", trendPath(S[k], x, y));
  // PV als Fläche bis null
  el.querySelector(".ena.pv").setAttribute("d", areaPath(S.pv, x, y, y(0)));
  const z = el.querySelector(".enzero"); z.setAttribute("y1", y(0).toFixed(1)); z.setAttribute("y2", y(0).toFixed(1));
  const ticks = []; for (let v = lo; v <= hi + 1e-9; v += step) ticks.push(Math.round(v * 10) / 10);
  el.querySelector(".ctgrid").innerHTML = ticks.map((v) => `<line x1="0" x2="1000" y1="${y(v * 1000).toFixed(1)}" y2="${y(v * 1000).toFixed(1)}"/>`).join("");
  setHtml(el.querySelector(".cty"), ticks.map((v) => `<span style="top:${y(v * 1000)}%">${NF1.format(v).replace(",0", "")}${v === ticks[ticks.length - 1] ? " kW" : ""}</span>`).join(""));
  const hour = Math.floor(now / 3600000);
  const trx = el.querySelector(".trx"), axk = axisKey(trx, hour);
  if (el._hour !== axk) {
    el._hour = axk;
    const tk = []; const d0 = new Date(start); d0.setMinutes(0, 0, 0);
    for (let t = d0.getTime() + 3600000; t < now; t += 3600000) if (new Date(t).getHours() % 6 === 0) tk.push(t);
    el.querySelector(".trgrid").innerHTML = tk.map((t) => `<line x1="${x(t).toFixed(1)}" x2="${x(t).toFixed(1)}" y1="0" y2="${H}"/>`).join("");
    el.querySelector(".trx").innerHTML = tk.filter((t) => x(t) < axisCut(trx)).map((t) => `<span style="left:${(x(t) / 10).toFixed(2)}%">${new Date(t).getHours()} Uhr</span>`).join("") + `<span class="now">jetzt</span>`;
  }
  el._en = { S, start, y };
  if (el._hover !== undefined) enHover(el, el._hover);
}

/* Woche, Monat, Jahr: Energie je Tag (7 bzw. 30 Balken) oder je Monat (12 Balken) aus der Langzeitstatistik.
   Stundenmittel der Leistung in W ergeben direkt Wh; beim Jahr kommen PV, Haus und Speicher als Tagesmittel
   (× Stunden des Tages, heute nur die bisher vollen), das Netz bleibt beim Stundenmittel, damit Bezug und Einspeisung nicht gegeneinander aufgehen.
   Verbrauch = Hausverbrauch, sonst PV + Netz − Speicher. */
function enBuckets(days, now) {
  const out = [], d = new Date(now);
  d.setHours(0, 0, 0, 0);
  if (days === 365) {
    d.setDate(1);
    for (let i = 0; i < 12; i++) { const a = new Date(d); a.setMonth(d.getMonth() - 11 + i); const b = new Date(a); b.setMonth(a.getMonth() + 1); out.push([a.getTime(), b.getTime()]); }
  } else {
    for (let i = days - 1; i >= 0; i--) { const a = new Date(d); a.setDate(d.getDate() - i); const b = new Date(a); b.setDate(a.getDate() + 1); out.push([a.getTime(), b.getTime()]); }
  }
  return out;
}

function enLongData(ctx, days) {
  const c = ctx._model.energy, h = ctx._hass, now = Date.now();
  const B = enBuckets(days, now), start = B[0][0];
  const slow = days === 365 ? "day" : "hour";
  const ids = [c.pv, c.house, c.bat].filter(Boolean);
  const again = () => { const el = ctx.shadowRoot.querySelector('[data-u="entrend"]'); if (el && el.isConnected) { el._force = true; updateEnTrend(el, ctx); el._force = false; } };
  // eine Abfrage je Auflösung: Woche/Monat alles stündlich, Jahr PV/Haus/Speicher täglich und Netz stündlich
  const l1 = longEnsure(h, slow === "hour" ? [...ids, c.grid].filter(Boolean) : ids, days, slow, start, again);
  const l2 = slow === "day" && c.grid ? longEnsure(h, [c.grid], days, "hour", start, again) : false;
  if (l1 || l2) return null;
  const n = B.length, z = () => new Float64Array(n).fill(NaN);
  const acc = { pv: z(), house: z(), bat: z(), imp: z(), exp: z(), net: z() };
  const add = (arr, k, v) => { arr[k] = (finite(arr[k]) ? arr[k] : 0) + v; };
  const fill = (eid, period, fn) => {
    const pts = eid ? longSeries(h, eid, days, period, false) : null;
    if (!pts) return;
    let k = 0;
    for (const [t, v] of pts) {
      while (k < n && t >= B[k][1]) k++;
      if (k >= n) break;
      if (t >= B[k][0]) fn(k, period === "day" ? v * dayHours(eid, days, t) : v);
    }
  };
  fill(c.pv, slow, (k, wh) => add(acc.pv, k, Math.max(0, wh)));
  fill(c.house, slow, (k, wh) => add(acc.house, k, Math.max(0, wh)));
  fill(c.bat, slow, (k, wh) => add(acc.bat, k, c.batInv ? -wh : wh));
  fill(c.grid, "hour", (k, wh) => { const g = c.gridInv ? -wh : wh; add(acc.imp, k, Math.max(0, g)); add(acc.exp, k, Math.max(0, -g)); add(acc.net, k, g); });
  const use = z();
  for (let k = 0; k < n; k++) {
    if (c.house) use[k] = acc.house[k];
    else if (finite(acc.net[k])) use[k] = Math.max(0, (finite(acc.pv[k]) ? acc.pv[k] : 0) + acc.net[k] - (finite(acc.bat[k]) ? acc.bat[k] : 0));
  }
  const tot = (arr) => { let s = 0, any = false; for (const v of arr) if (finite(v)) { s += v; any = true; } return any ? s : null; };
  const T = { pv: tot(acc.pv), use: tot(use), imp: tot(acc.imp), exp: tot(acc.exp) };
  T.autark = T.use && T.imp !== null ? clamp01(1 - T.imp / T.use) : null;
  T.own = T.pv && T.pv > 50 && T.exp !== null ? clamp01(1 - T.exp / T.pv) : null;
  return { B, start, end: B[n - 1][1], now, pv: acc.pv, use, imp: acc.imp, exp: acc.exp, T };
}

const bucketName = (a, days, long = false) => {
  const d = new Date(a);
  if (days === 365) return long ? d.toLocaleDateString("de-DE", { month: "long", year: "numeric" }) : ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"][d.getMonth()];
  const wd = ["So", "Mo", "Di", "Mi", "Do", "Fr", "Sa"][d.getDay()];
  return days === 7 && !long ? wd : `${wd} ${d.getDate()}.${d.getMonth() + 1}.`;
};

function enBars(el, ctx, days) {
  useCss(STIL);
  const msg = el.querySelector(".trmsg"), R = RANGES[days], now = Date.now();
  // Tageswerte ändern sich langsam: höchstens jede Minute neu zeichnen (außer nach dem Laden oder Umschalten)
  if (el._barsAt && el._barsDays === days && now - el._barsAt < 60000 && !el._force) return;
  for (const k of ["pv", "use", "grid"]) el.querySelector(`.enp.${k}`).setAttribute("d", "");
  el.querySelector(".ena.pv").setAttribute("d", "");
  const D = enLongData(ctx, days);
  if (!D) { setHidden(msg, false); msg.innerHTML = `${icon("mdi:loading", "spin")}Lade ${R.label} …`; el.classList.remove("nodata"); return; }
  const n = D.B.length, vals = [...D.pv, ...D.use].filter(finite);
  const stat = (lbl, val, sub = "") => `<span class="cts"><small>${lbl}</small><b>${val}</b>${sub ? `<em>${sub}</em>` : ""}</span>`;
  if (!vals.length) {
    el._en = null; el._hour = null;
    el.querySelector(".enbars").innerHTML = ""; setHtml(el.querySelector(".enper"), "");
    setHidden(msg, false);
    msg.innerHTML = `${icon("mdi:chart-line-variant")}Keine Langzeitstatistik für ${R.label} (Sensoren brauchen state_class).`;
    el.classList.add("nodata"); return;
  }
  setHidden(msg, true); el.classList.remove("nodata");
  el._barsAt = now; el._barsDays = days;
  let best = -1;
  for (let k = 0; k < n; k++) if (finite(D.pv[k]) && (best < 0 || D.pv[k] > D.pv[best])) best = k;
  const T = D.T;
  setHtml(el.querySelector(".enper"), [
    T.pv !== null ? stat("Erzeugt", kwhTxt(T.pv), best >= 0 && D.pv[best] > 0 ? `${days === 365 ? "bester Monat" : "bester Tag"} ${bucketName(D.B[best][0], days, true)}: ${kwhTxt(D.pv[best])}` : "") : "",
    T.use !== null ? stat("Verbraucht", kwhTxt(T.use), `Ø ${kwhTxt(T.use / ((Math.min(D.now, D.end) - D.start) / DAY_MS))} am Tag`) : "",
    T.imp !== null ? stat("Bezogen", kwhTxt(T.imp)) : "",
    T.exp !== null ? stat("Eingespeist", kwhTxt(T.exp)) : "",
    T.autark !== null ? stat("Autarkie", pctTxt(T.autark)) : "",
    T.own !== null ? stat("Eigenverbrauch", pctTxt(T.own)) : "",
  ].join(""));
  // Achse in kWh, runde Teilstriche
  const hi0 = Math.max(...vals) / 1000 || 1;
  let step = 1000, hi = 1000;
  for (const s of [0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000]) { const u = Math.ceil(hi0 / s) * s; if (u / s <= 4) { step = s; hi = u; break; } }
  const H = 100, pad = 4, y = (wh) => H - pad - (wh / 1000 / hi) * (H - pad);
  const bw = 1000 / n, has = { pv: !!ctx._model.energy.pv };
  const w = has.pv ? bw * 0.36 : bw * 0.6, gapIn = bw * 0.04;
  el.querySelector(".enbars").innerHTML = D.B.map((_, k) => {
    const x0 = k * bw + (bw - (has.pv ? 2 * w + gapIn : w)) / 2;
    const bar = (cls, v, x) => (finite(v) && v > 0 ? `<rect class="${cls}" x="${x.toFixed(1)}" y="${y(v).toFixed(1)}" width="${w.toFixed(1)}" height="${(y(0) - y(v)).toFixed(1)}"/>` : "");
    return (has.pv ? bar("pv", D.pv[k], x0) : "") + bar("use", D.use[k], has.pv ? x0 + w + gapIn : x0);
  }).join("");
  const z = el.querySelector(".enzero"); z.setAttribute("y1", y(0).toFixed(1)); z.setAttribute("y2", y(0).toFixed(1));
  const ticks = []; for (let v = 0; v <= hi + 1e-9; v += step) ticks.push(Math.round(v * 10) / 10);
  el.querySelector(".ctgrid").innerHTML = ticks.map((v) => `<line x1="0" x2="1000" y1="${y(v * 1000).toFixed(1)}" y2="${y(v * 1000).toFixed(1)}"/>`).join("");
  // ab 1000 kWh in MWh, damit die Beschriftung links nicht übersteht
  const mwh = hi >= 1000, tx = (v) => NF1.format(mwh ? v / 1000 : v).replace(",0", "");
  setHtml(el.querySelector(".cty"), ticks.map((v) => `<span style="top:${y(v * 1000)}%">${tx(v)}${v === ticks[ticks.length - 1] ? (mwh ? " MWh" : " kWh") : ""}</span>`).join(""));
  // Beschriftung unter den Balken; bei wenig Platz nur jede zweite, dritte … (Monat: Montage)
  const trx = el.querySelector(".trx"), key = `${days}|${D.B[0][0]}|${Math.round((trx.clientWidth || 0) / 40)}`;
  if (el._hour !== key) {
    el._hour = key;
    el.querySelector(".trgrid").innerHTML = "";
    const px = (trx.clientWidth || 600) / n, every = days === 30 ? 0 : Math.max(1, Math.ceil(34 / px));
    trx.innerHTML = D.B.map(([a], k) => {
      const show = days === 30 ? new Date(a).getDay() === 1 : (n - 1 - k) % every === 0;
      return show ? `<span style="left:${(((k + 0.5) * bw) / 10).toFixed(2)}%">${days === 30 ? `${new Date(a).getDate()}.${new Date(a).getMonth() + 1}.` : bucketName(a, days)}</span>` : "";
    }).join("");
  }
  el._en = { bars: true, D, days, y };
  if (el._hover !== undefined) enHover(el, el._hover);
}

/** Fläche unter einer Reihe bis zur Nulllinie, mit Lücken wie trendPath. */
function areaPath(pts, x, y, y0) {
  let d = "", run = [], lastT = 0;
  const flush = () => { if (run.length > 1) d += `M${run[0][0]} ${y0.toFixed(1)}${run.map(([a, b]) => `L${a} ${b}`).join("")}L${run[run.length - 1][0]} ${y0.toFixed(1)}Z`; run = []; };
  for (const [t, v] of pts) {
    if (!finite(v) || (run.length && t - lastT > TREND_GAP)) { flush(); if (!finite(v)) continue; }
    run.push([x(t).toFixed(1), y(v).toFixed(1)]); lastT = t;
  }
  flush();
  return d;
}

function enHover(el, frac) {
  const T = el._en, tip = el.querySelector(".trtip"), cur = el.querySelector(".trcur");
  if (!T || frac === null) { el._hover = undefined; cur.classList.remove("on"); tip.classList.remove("on"); return; }
  el._hover = frac;
  if (T.bars) {
    // Balken: Tag bzw. Monat unter dem Zeiger mit Erzeugung, Verbrauch, Bezug und Einspeisung
    const D = T.D, k = Math.min(D.B.length - 1, Math.floor(frac * D.B.length));
    cur.querySelectorAll("i").forEach((d) => { d.style.display = "none"; });
    const row = [["pv", "Erzeugt", D.pv[k]], ["use", "Verbraucht", D.use[k]], ["grid", "Bezug", D.imp[k]], ["grid", "Einspeisung", D.exp[k]]]
      .filter(([, , v]) => finite(v)).map(([c, lbl, v]) => `<span class="tk ${c}"><i></i>${lbl} <b>${kwhTxt(v)}</b></span>`);
    tip.innerHTML = `<span>${bucketName(D.B[k][0], T.days, true)}</span>${row.join("")}`;
    const f = (k + 0.5) / D.B.length;
    cur.style.left = `${f * 100}%`; tip.style.left = `${Math.min(Math.max(f * 100, 26), 74)}%`;
    cur.classList.add("on"); tip.classList.add("on");
    return;
  }
  const t = T.start + frac * TREND_MS, parts = [];
  for (const [k, lbl] of [["pv", "PV"], ["use", "Verbrauch"], ["grid", "Netz"]]) {
    const p = trendAt(T.S[k], t), dot = cur.querySelector(`i.${k}`);
    if (!p || !finite(p[1])) { dot.style.display = "none"; continue; }
    dot.style.display = ""; dot.style.top = `${T.y(p[1])}%`;
    parts.push(`<span class="tk ${k}"><i></i>${k === "grid" ? (p[1] < -20 ? "Einspeisung" : "Bezug") : lbl} <b>${kwTxt(k === "grid" ? Math.abs(p[1]) : p[1])}</b></span>`);
  }
  tip.innerHTML = `<span>${new Date(t).toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" })}</span>${parts.join("")}`;
  cur.style.left = `${frac * 100}%`; tip.style.left = `${Math.min(Math.max(frac * 100, 20), 80)}%`;
  cur.classList.add("on"); tip.classList.add("on");
}

/* ---------- Strompreis und Kosten (Anzeige in strompreis.js) ---------- */
/** Karte nur, wenn es etwas zu zeigen gibt: Preissensor oder Netz (Kosten zum festen Preis). */
const enPriceCard = (c, p) => (p && (p.sensor || (c && c.grid)) ? enPriceHTML() : "");

function updateEnPriceCard(el, ctx) {
  const c = ctx._model.energy, p = ctx._model.price;
  if (!p) return;
  const cost = !!(c && c.grid);
  setHidden(el.querySelector(".enpch"), !cost); setHidden(el.querySelector(".enpcost"), !cost);
  if (!cost || enLoad(el, ctx)) { updateEnPrice(el, ctx, null); return; }
  // Preis „jetzt“ sofort, Kosten höchstens alle 15 s
  const now = Date.now();
  if (el._drawn && now - el._drawn < 15000 && !el._force) {
    updateEnPrice(el, ctx, null);
    if (!el._tq) el._tq = setTimeout(() => { el._tq = 0; if (el.isConnected) { el._force = true; updateEnPriceCard(el, ctx); el._force = false; } }, 15000 - (now - el._drawn));
    return;
  }
  el._drawn = now;
  const E = energySeries(ctx, el._force);
  updateEnPrice(el, ctx, E, priceHist(ctx, E));
}

export { areaPath, energyCost, energyNow, energyToday, kwhTxt, kwTxt, enDayHTML, enPriceCard, updateEnPriceCard, energyCfg, energyFlowHTML, energyIds, energyWatch, enHover, enTrendHTML, updateEnDay, updateEnergy, updateEnTrend };
