/* Haus Visualisierung – Luftqualität je Raum: CO₂-/VOC-Ampel in Raumkacheln (Klimaseite) und auf der Raumseite, Kopfkarte
 * „Luftqualität“ auf der Klimaseite und der Hinweis „Jetzt lüften, ca. 10 min“ bzw. „Fenster schließen“. Grenzen wie
 * luft.py im Backend (Layout `luft`): CO₂ grün unter co2_gelb, gelb bis co2_rot, rot darüber; VOC nur bei Einheit ppb
 * (300/1.000) oder µg/m³ (1.000/3.000). Die Warnregel „Luftqualität“ und die Kopplung an die Lüftung CW300 rechnet nur
 * das Backend; hier gibt es nur den Knopf „Stoßlüften“, wenn die Anlage einen hat. */

import { DEFAULT_LAYOUT, esc, icon, isOn, NF0, NF1, num, setText } from "./grundlagen.js";
import { isIndoor, outdoorClim, ventAdvice } from "./klima.js";
import { ventEntities } from "./lueftung.js";
import { TREND, trendAt } from "./verlauf.js";
import { defCss, useCss } from "./stile.js";

/* Stile dieses Moduls (kommen erst in die Seite, wenn es etwas anzeigt) */
const STIL = defCss("luft", `
.raq,.haq{display:inline-flex;align-items:center;gap:5px;font-variant-numeric:tabular-nums;white-space:nowrap}
.raq{font-size:12px;color:var(--hv-dim)}
.raq i,.haq i,.aqdot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--aq,transparent);flex:none}
.raq[hidden],.haq[hidden],.rhint[hidden]{display:none}
.rhint{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;margin-top:6px;font-size:12.5px;color:var(--hv-cool)}
.rhint ha-icon{--mdc-icon-size:16px}
.rhint em{font-style:normal;color:var(--hv-dim)}
.rhint.k-schliessen{color:var(--hv-warm)}
.rhint .pbtn{padding:3px 10px;font-size:12px}
.badge.aq{background:rgba(90,160,255,.18)}.badge.aq.k-schliessen{background:rgba(255,138,61,.2);color:#ffc29a}
.tile.sensor[data-aq] .tic ha-icon{color:var(--aq)}
.aqrooms{display:flex;flex-wrap:wrap;gap:6px}
.aqroom{display:inline-flex;align-items:center;gap:6px;padding:5px 11px;border-radius:999px;border:0;background:var(--hv-surface-2);color:inherit;font:inherit;font-size:12.5px;cursor:pointer;font-variant-numeric:tabular-nums}
.aqroom b{font-weight:600}
.aq .aqact{display:flex;justify-content:flex-end;margin-top:12px}
.cts.aq1 b{color:#f2c94c}.cts.aq2 b{color:#ff6b5b}.cts.aq0 b{color:var(--hv-ok)}
`);

/* Ampelfarben (dunkle Fläche): grün, gelb, rot – wie die Stufen der Raumtemperatur */
const AQ_COL = ["#4fd18b", "#f2c94c", "#ff6b5b"];
const AQ_NAME = ["gut", "mäßig", "schlecht"];
const VOC_LIMITS = { ppb: [300, 1000], "µg/m³": [1000, 3000], "μg/m³": [1000, 3000], "ug/m3": [1000, 3000] };
const VENT_MIN = 10;            // „Jetzt lüften, ca. 10 min“
const HUM_HINT = 60;            // Feuchte-Hinweis ab … % (und draußen spürbar trockener)
const CLOSE_MIN = 15, CLOSE_DROP = 2; // „Fenster schließen“: länger als 15 min offen und 2° kälter

const airCfg = (L) => ({ ...DEFAULT_LAYOUT.luft, ...((L && L.luft) || {}) });

/** 0 grün, 1 gelb, 2 rot; null ohne Wert (wie co2_level in luft.py) */
function co2Level(v, C) {
  if (v === null || v === undefined) return null;
  return v > C.co2_rot ? 2 : v >= C.co2_gelb ? 1 : 0;
}
/** VOC-Ampel nur bei bekannter Einheit; sonst null (nur der Wert) */
function vocLevel(v, unit) {
  const lim = VOC_LIMITS[unit || ""];
  if (v === null || v === undefined || !lim) return null;
  return v >= lim[1] ? 2 : v > lim[0] ? 1 : 0;
}

/** Luft im Raum: CO₂, VOC, schlechteste Stufe und kurzer Text („850 ppm“). */
function roomAir(h, a, C) {
  const co2 = a.co2Id ? num(h.states[a.co2Id]) : null;
  const vs = a.vocId ? h.states[a.vocId] : null, voc = num(vs);
  const unit = vs ? vs.attributes.unit_of_measurement || "" : "";
  const lc = co2Level(co2, C), lv = vocLevel(voc, unit);
  const lvls = [lc, lv].filter((x) => x !== null);
  const lvl = lvls.length ? Math.max(...lvls) : null;
  const txt = co2 !== null ? `${NF0.format(co2)} ppm` : voc !== null ? `VOC ${NF0.format(voc)}${unit ? ` ${unit}` : ""}` : "";
  return { co2, voc, unit, lc, lv, lvl, txt };
}

/** Fensteröffnung je Raum: seit wann offen und die Temperatur beim Öffnen (aus dem Verlauf, sonst die erste gesehene). */
const OPEN = new Map();
function openSince(h, a, open) {
  if (!open.length) { OPEN.delete(a.id); return null; }
  const since = Math.min(...open.map((e) => Date.parse(h.states[e].last_changed) || Date.now()));
  let rec = OPEN.get(a.id);
  if (!rec || rec.since !== since) {
    const tr = a.tempId && TREND.get(a.tempId), p = tr && !tr.loading ? trendAt(tr.pts, since) : null;
    rec = { since, t0: p ? p[1] : num(h.states[a.tempId]) };
    OPEN.set(a.id, rec);
  } else if (rec.t0 === null) rec.t0 = num(h.states[a.tempId]);
  return rec;
}

/** Hinweis für den Raum: { k: "lueften" | "schliessen", t, sub } oder null. */
function airHint(h, m, a, C) {
  if (!C.hinweis || !isIndoor(m, a)) return null;
  const open = a.contacts.filter((e) => isOn(h.states[e]));
  const t = num(h.states[a.tempId]), rec = openSince(h, a, open);
  if (rec) {
    const mins = (Date.now() - rec.since) / 60000;
    if (mins >= CLOSE_MIN && rec.t0 !== null && t !== null && rec.t0 - t >= CLOSE_DROP) {
      return { k: "schliessen", t: "Fenster schließen", sub: `${NF1.format(rec.t0 - t)}° kälter seit dem Öffnen` };
    }
    return null; // es wird schon gelüftet
  }
  const air = roomAir(h, a, C);
  if (air.lvl !== null && air.lvl >= 1) return { k: "lueften", t: "Jetzt lüften", sub: `ca. ${VENT_MIN} min · ${air.lc !== null && air.lc >= 1 ? "CO₂" : "VOC"} ${AQ_NAME[air.lvl]}` };
  const hu = num(h.states[a.humId]);
  if (hu !== null && t !== null && hu > HUM_HINT) {
    const o = outdoorClim(h, m), adv = ventAdvice(t, hu, o.t, o.rh);
    if (adv && adv.k === "gut") return { k: "lueften", t: "Jetzt lüften", sub: `ca. ${VENT_MIN} min · draußen trockener` };
  }
  return null;
}

/** Knopf „Stoßlüften“ der Lüftung CW300, wenn sie einen hat und nicht schon stoßlüftet. */
function boostBtn(h) {
  const E = ventEntities(h), b = E.stossluften, ms = E.modus && h.states[E.modus];
  if (!b || !h.states[b] || (ms && ms.state === "stosslueften")) return "";
  return `<button class="pbtn" data-act="run" data-eid="${esc(b)}" title="Lüftung: Stoßlüften">${icon("mdi:fan-plus")}<span>Stoßlüften</span></button>`;
}
const boostWatch = (h) => { const E = ventEntities(h); return [E.modus, E.stossluften].filter(Boolean); };

/* ---------- Raumkachel (Klimaseite) und Raumseite ---------- */
const airSlotHTML = (a) => (a.co2Id || a.vocId ? '<span class="raq" hidden><i></i><span></span></span>' : "");
const hintSlotHTML = () => '<div class="rhint" hidden></div>';

function setDot(span, air) {
  if (!span) return;
  span.hidden = !air.txt;
  const c = air.lvl === null ? "transparent" : AQ_COL[air.lvl];
  if (span._c !== c) { span._c = c; span.style.setProperty("--aq", c); }
  setText(span, "span", air.txt);
  span.title = air.lvl === null ? "Luftqualität" : `Luftqualität ${AQ_NAME[air.lvl]}`;
}

/** Raumkachel: Ampel und Hinweis nachziehen (von updateRoom). */
function updateRoomAir(el, ctx, a) {
  const raq = el.querySelector(".raq"), rh = el.querySelector(".rhint");
  if (!raq && !rh) return;
  useCss(STIL);
  const h = ctx._hass, C = airCfg(ctx._layout);
  if (C.enabled === false) { if (raq) raq.hidden = true; if (rh) rh.hidden = true; return; }
  if (raq) setDot(raq, roomAir(h, a, C));
  if (rh) {
    const hint = airHint(h, ctx._model, a, C);
    const html = hint ? `${icon(hint.k === "schliessen" ? "mdi:window-closed-variant" : "mdi:window-open-variant")}<span>${esc(hint.t)}</span><em>${esc(hint.sub)}</em>${hint.k === "lueften" ? boostBtn(h) : ""}` : "";
    rh.hidden = !hint;
    rh.className = `rhint${hint ? ` k-${hint.k}` : ""}`;
    if (rh._h !== html) { rh._h = html; rh.innerHTML = html; }
  }
}

/** Raumseite: Ampel neben Temperatur/Feuchte und Hinweis als Abzeichen (von updateHero). */
function heroAir(ctx, a, slim) {
  const h = ctx._hass, C = airCfg(ctx._layout);
  if (C.enabled === false) return { dot: null, badge: "" };
  useCss(STIL);
  const air = roomAir(h, a, C), hint = airHint(h, ctx._model, a, C);
  const label = air.co2 !== null ? `${air.txt}${slim ? "" : " CO₂"}` : air.txt;
  return {
    dot: { ...air, txt: label },
    badge: hint ? `<span class="badge aq k-${hint.k}">${icon(hint.k === "schliessen" ? "mdi:window-closed-variant" : "mdi:window-open-variant")}${esc(hint.t)} · ${esc(hint.sub)}</span>` : "",
  };
}

/** Sensor-Kachel auf der Raumseite: Symbol in Ampelfarbe für CO₂ und VOC. */
function tileAir(el, st, L) {
  const d = st && st.attributes.device_class;
  if (d !== "carbon_dioxide" && d !== "volatile_organic_compounds" && d !== "volatile_organic_compounds_parts") return;
  const C = airCfg(L), v = num(st);
  if (C.enabled === false) { delete el.dataset.aq; return; }
  useCss(STIL);
  const lvl = d === "carbon_dioxide" ? co2Level(v, C) : vocLevel(v, st.attributes.unit_of_measurement);
  if (lvl === null) { delete el.dataset.aq; el.style.removeProperty("--aq"); return; }
  el.dataset.aq = String(lvl);
  el.style.setProperty("--aq", AQ_COL[lvl]);
}

/* ---------- Kopfkarte „Luftqualität“ (Klimaseite) ---------- */
const airRooms = (m) => m.visibleAreas.filter((a) => (a.co2Id || a.vocId) && isIndoor(m, a));
const airWatch = (h, m) => [...airRooms(m).flatMap((a) => [a.co2Id, a.vocId]), ...boostWatch(h)].filter(Boolean);

function airCardHTML(m, L) {
  if (airCfg(L).enabled === false || !airRooms(m).length) return "";
  useCss(STIL);
  return `<div class="glass tech aq" data-u="luft"><div class="techh">${icon("mdi:molecule-co2")}<span>Luftqualität</span><span class="techs"></span></div><div class="ctstats"></div><div class="aqrooms"></div><div class="aqact"></div></div>`;
}

function updateAirCard(el, ctx) {
  useCss(STIL);
  const h = ctx._hass, m = ctx._model, C = airCfg(ctx._layout);
  const list = airRooms(m).map((a) => [a, roomAir(h, a, C)]).filter(([, x]) => x.txt);
  const sig = list.map(([a, x]) => `${a.id}:${x.txt}:${x.lvl}`).join(";") + boostWatch(h).map((e) => h.states[e] && h.states[e].state).join();
  if (el._sig === sig) return;
  el._sig = sig;
  // schlechtester Raum zuerst: Stufe, dann CO₂
  list.sort(([, x], [, y]) => (y.lvl ?? -1) - (x.lvl ?? -1) || (y.co2 ?? 0) - (x.co2 ?? 0));
  const co2s = list.map(([, x]) => x.co2).filter((v) => v !== null);
  const cnt = [0, 1, 2].map((l) => list.filter(([, x]) => x.lvl === l).length);
  const worst = list[0];
  const stat = (lbl, val, sub = "", cls = "") => `<span class="cts${cls ? ` ${cls}` : ""}"><small>${lbl}</small><b>${val}</b>${sub ? `<em>${sub}</em>` : ""}</span>`;
  el.querySelector(".ctstats").innerHTML = [
    worst ? stat(list.length > 1 ? "Schlechteste Luft" : "Luft", esc(worst[1].txt), esc(worst[0].name), worst[1].lvl !== null ? `aq${worst[1].lvl}` : "") : "",
    co2s.length > 1 ? stat("CO₂ Ø", `${NF0.format(co2s.reduce((s, v) => s + v, 0) / co2s.length)} ppm`) : "",
    list.length > 1 ? stat("Räume", `${cnt[0]} gut`, [cnt[1] ? `${cnt[1]} mäßig` : "", cnt[2] ? `${cnt[2]} schlecht` : ""].filter(Boolean).join(" · ")) : "",
  ].join("");
  el.querySelector(".aqrooms").innerHTML = list.length > 1 ? list.map(([a, x]) => `<button class="aqroom" data-act="go" data-to="raum/${esc(a.id)}" title="${esc(a.name)}: ${x.lvl === null ? "" : AQ_NAME[x.lvl]}"><i class="aqdot" style="--aq:${x.lvl === null ? "transparent" : AQ_COL[x.lvl]}"></i>${esc(a.name)}<b>${esc(x.txt)}</b></button>`).join("") : "";
  const bad = worst && worst[1].lvl !== null && worst[1].lvl >= 1;
  el.querySelector(".aqact").innerHTML = bad ? boostBtn(h) : "";
  setText(el, ".techs", worst && worst[1].lvl !== null ? AQ_NAME[worst[1].lvl] : "");
}

/* ---------- Einstellungen → Haustechnik → Luftqualität ---------- */
function airSettingsHTML(h, D, ruleRow) {
  const C = airCfg(D), vent = !!ventEntities(h).modus;
  const tgl = (key, label, hint, on) => `<div class="srow"><span class="lbl">${label}<small>${hint}</small></span><label class="tgl"><input type="checkbox" data-set="luft.${key}" data-bool="1" ${on ? "checked" : ""}><span></span></label></div>`;
  const nm = (key, label, hint, min, max, unit) => `<div class="srow"><span class="lbl">${label}<small>${hint}</small></span><input class="inp s" type="number" min="${min}" max="${max}" step="50" data-set="luft.${key}" data-num="1" value="${esc(String(C[key]))}"><span class="rl">${unit}</span></div>`;
  return `<div class="set glass" data-sec="luftqualitaet"><h2>${icon("mdi:molecule-co2")}Luftqualität</h2>
      <p class="hint">CO₂- und VOC-Fühler der Räume als Ampel: in den Raumkacheln der Seite „Klima“, auf der Raumseite und in der Karte „Luftqualität“. VOC bekommt nur bei Fühlern mit Einheit ppb oder µg/m³ eine Farbe, sonst steht dort nur der Wert.</p>
      ${tgl("enabled", "Luftqualität zeigen", "Ampel und Karte „Luftqualität“ auf der Seite „Klima“", C.enabled !== false)}
      ${nm("co2_gelb", "CO₂ mäßig ab", "gelb; darunter grün", 400, 5000, "ppm")}
      ${nm("co2_rot", "CO₂ schlecht über", "rot", 450, 5000, "ppm")}
      ${tgl("hinweis", "Hinweis „Jetzt lüften“", `in der Raumkachel bei CO₂ gelb oder rot oder bei über ${HUM_HINT} % Feuchte, wenn die Außenluft spürbar trockener ist; „Fenster schließen“, wenn ein Fenster länger als ${CLOSE_MIN} Minuten offen ist und der Raum ${CLOSE_DROP}° kälter wurde`, C.hinweis !== false)}
      ${ruleRow}
      <div class="srow"><span class="lbl">Erst melden nach<small>Minuten, die CO₂ im Raum rot ist; nicht bei offenem Fenster im Raum</small></span><input class="inp s" type="number" min="0" max="240" data-set="luft.alarm_min" data-num="1" value="${esc(String(C.alarm_min))}"><span class="rl">min</span></div>
      ${vent ? tgl("cw300", "Lüftung bei schlechter Luft hochschalten", "Lüftung CW300 von „Normal“ auf „Intensiv“, solange ein Raum so lange rot ist (nur Zuhause und Nacht); danach zurück auf „Normal“, wenn sie noch auf „Intensiv“ steht", !!C.cw300) : ""}</div>`;
}

export { airCardHTML, airCfg, airHint, airRooms, airSettingsHTML, airSlotHTML, airWatch, AQ_COL, co2Level, heroAir, hintSlotHTML, roomAir, setDot, tileAir, updateAirCard, updateRoomAir, vocLevel };
