/* Haus Visualisierung – Heizung in der Übersicht: kleine Karte rechts neben Energie (Speicher, Solar, Vorlauf, Kamin,
 * Störung). Quelle ist die Integration „Solarthermie“ (eigenes Repository, Panel /solarthermie, Menüpunkt „Heizung“),
 * erkannt über die Plattform und die festen Schlüssel (translation_key) ihrer Entitäten; die Quell-Entitäten der Anlage
 * (Speicher, Heizungsvorlauf) stehen im Attribut `anlage_entities` des Statussensors. Ohne die Integration zeigt die
 * Karte, was die Heizungskarte erkennt (Speicher, Heizkurve, Vorlauf, Rücklauf, Heizungspumpe, Kamin). Status,
 * Solarleistung und Störung (heating.solar_*), Speicher und Vorlauf lassen sich in den Einstellungen frei zuordnen;
 * eigene Einträge gehen vor, leere Felder nehmen die Entitäten der Integration. Ein Klick öffnet die Heizungsseite bzw. den Heizungsraum. */

import { esc, fmtPower, fmtState, icon, isOn, NF1, num, setText } from "./grundlagen.js";
import { wwData, wwRows, wwSig } from "./warmwasser.js";

const ST_PANEL = "solarthermie";
const ST_PLATFORM = "solarthermie";
/* Zustände des Statussensors (wie translations/de.json der Solarthermie) */
const ST_STATUS = { no_data: "Keine Daten", overtemperature: "Übertemperatur", charging: "Lädt", tank_full: "Speicher voll",
  pump_starting: "Pumpe startet", pump_stalled: "Pumpe steht", heating_up: "Heizt auf", idle: "Ruhe" };

/* Eigene Entitäten der Solarthermie je Schlüssel (erste Anlage bzw. die des Panels); nur neu gesucht, wenn sich die Registrierung ändert */
let _ents = null, _pan = null, _st = {};
function stEntities(h) {
  if (!h || !h.entities) return {};
  const pan = h.panels && h.panels[ST_PANEL];
  if (h.entities === _ents && pan === _pan) return _st;
  _ents = h.entities; _pan = pan;
  const by = new Map();
  for (const e of Object.values(h.entities)) {
    if (e.platform !== ST_PLATFORM || !e.translation_key) continue;
    const k = e.device_id || e.config_entry_id || "";
    if (!by.has(k)) by.set(k, {});
    by.get(k)[e.translation_key] = e.entity_id;
  }
  const want = pan && pan.config && pan.config.anlage;
  const keys = [...by.keys()].sort();
  const first = keys.find((k) => want && by.get(k).status === want) ?? keys[0];
  _st = first === undefined ? {} : by.get(first);
  return _st;
}
const stPanel = (h) => !!(h && h.panels && h.panels[ST_PANEL]);

/** Inhalt der Heizungskarte in der Übersicht; null, wenn ausgeschaltet oder nichts erkannt ist. */
function heatSideCfg(h, L, tech) {
  const H = (L && L.heating) || {};
  if (H.enabled === false || !h || !h.states) return null;
  const ok = (e) => (e && h.states[e] ? e : "");
  const st = stEntities(h), hc = (tech && tech.heat) || null;
  // Quell-Entitäten nur aus dem Statussensor der Integration; Status, Leistung, Störung: eigene Zuordnung vor Integration
  const src = (ok(st.status) && h.states[st.status].attributes.anlage_entities) || {};
  const status = ok(H.solar_status) || ok(st.status);
  // Speicher und Vorlauf: eigene Auswahl in den Einstellungen vor der Integration, dann automatisch erkannt
  const own = (H.tank || []).filter(ok);
  let tank = own.length ? own : [src.tank_top, src.tank_middle, src.tank_bottom].filter(ok);
  if (!tank.length && hc) tank = hc.tank.filter(ok);
  // oben und unten genügen für die Übersicht
  if (tank.length > 2) tank = [tank[0], tank[tank.length - 1]];
  const c = {
    tank, status, power: ok(H.solar_power) || ok(st.solar_power), fault: ok(H.solar_fault) || ok(st.problem),
    fire: ok(st.fireplace), stove: ok(!st.fireplace && hc && hc.stove),
    soll: ok(st.flow_target) || ok(hc && hc.curve), ist: ok(H.flow) || ok(src.heating_flow_temp) || ok(hc && hc.flow),
    ret: ok(hc && hc.ret), pump: ok(hc && hc.hpump),
    area: (hc && hc.area) || null, panel: stPanel(h),
  };
  if (!c.tank.length && !c.status && !c.power && !c.soll && !c.ist && !c.ret && !c.pump) return null;
  return c;
}
const heatSideWatch = (c) => (c ? [...c.tank, c.status, c.power, c.fault, c.fire, c.stove, c.soll, c.ist, c.ret, c.pump].filter(Boolean) : []);

/* Zeile wie in der Energie-Karte; gemeinsam mit der Lüftungskarte */
const sideRow = (cls, ic, label, val, sub = "") => `<div class="erow ${cls}">${icon(ic)}<span class="el">${label}${sub ? ` <small>${sub}</small>` : ""}</span><b>${val}</b></div>`;
/** Hülle einer Karte rechts in der Übersicht: Klick auf die Integrationsseite, sonst auf eine eigene Seite. */
function sideCardHTML(u, ic, title, path, to) {
  const act = path ? ` data-act="link" data-path="${esc(path)}"` : to ? ` data-act="go" data-to="${esc(to)}"` : "";
  return `<div class="glass sidec" data-u="${u}"${act}><div class="qhead">${icon(ic)}${esc(title)}<span class="sp"></span><span class="sides"></span>${act ? icon("mdi:chevron-right") : ""}</div><div class="srows"></div></div>`;
}

function heatSideHTML(c) {
  if (!c) return "";
  return sideCardHTML("heizside", "mdi:heating-coil", "Heizung", c.panel ? `/${ST_PANEL}` : "", c.area ? `raum/${c.area}` : "");
}

const deg = (v) => (v === null ? "–" : `${NF1.format(v)}°`);

function updateHeatSide(el, ctx) {
  const c = ctx._model.heizung, h = ctx._hass;
  if (!c) return;
  const S = (e) => (e ? h.states[e] : null);
  const ww = c.tank.length ? wwData(ctx, el, () => updateHeatSide(el, ctx)) : null;
  const sig = heatSideWatch(c).map((e) => { const s = h.states[e]; return s ? s.state : ""; }).join(";") + wwSig(ww);
  if (el._sig === sig) return;
  el._sig = sig;
  const rows = [];
  // Status als Schalter/Binärsensor (z. B. Solarpumpe läuft) zeigt „Lädt“/„Ruhe“, sonst Zustandstext
  const ss = S(c.status), bin = !!ss && /^(binary_sensor|switch|input_boolean)\./.test(ss.entity_id);
  const stTxt = !ss || bin ? "" : ST_STATUS[ss.state] || fmtState(h, ss);
  const fault = isOn(S(c.fault));
  if (fault) rows.push(sideRow("warn", "mdi:alert-circle-outline", "Störung", esc(stTxt || "an")));
  if (c.tank.length) {
    const v = c.tank.map((e) => num(S(e)));
    rows.push(c.tank.length > 1 ? sideRow("hs-tank", "mdi:storage-tank-outline", "Speicher", `${deg(v[0])} <small>/ ${deg(v[1])}</small>`, "oben/unten")
      : sideRow("hs-tank", "mdi:storage-tank-outline", "Speicher", deg(v[0])));
    rows.push(wwRows(ww));
  }
  const ps = S(c.power);
  if (ss || ps) {
    // „lädt“: Status der Integration, ein eingeschalteter Status (z. B. Solarpumpe) oder Leistung über 0
    const p = num(ps), on = (ss && (ss.state === "charging" || (bin && isOn(ss)))) || (p !== null && p > 0);
    const txt = stTxt || (on ? "Lädt" : "Ruhe");
    rows.push(sideRow(`hs-solar${on ? " on" : ""}`, "mdi:solar-panel", "Solar", on && p !== null ? esc(fmtPower(ps)) : esc(txt), on && p !== null ? esc(txt) : ""));
  }
  if (c.soll || c.ist) {
    const soll = num(S(c.soll)), ist = num(S(c.ist));
    rows.push(sideRow("hs-flow", "mdi:thermometer-water", "Vorlauf", deg(ist !== null ? ist : soll), ist !== null && soll !== null ? `Soll ${deg(soll)}` : soll !== null && !c.ist ? "Soll" : ""));
  }
  if (c.ret) {
    const rl = num(S(c.ret)), vl = num(S(c.ist));
    rows.push(sideRow("hs-ret", "mdi:thermometer-water", "Rücklauf", deg(rl), rl !== null && vl !== null ? `Spreizung ${NF1.format(vl - rl)} K` : ""));
  }
  if (c.pump) {
    const ps = S(c.pump), bin = !!ps && ["on", "off"].includes(ps.state), p = bin ? null : num(ps), on = bin ? isOn(ps) : p !== null && p > 0;
    rows.push(sideRow(`hs-pump${on ? " on" : ""}`, "mdi:pump", "Pumpe", !ps ? "–" : bin ? (on ? "an" : "aus") : p === null ? "–" : `${Math.round(p)} %`));
  }
  const H = ctx._layout.heating || {};
  const st = num(S(c.stove));
  if (isOn(S(c.fire)) || (st !== null && st >= (H.stove_hot ?? 50))) rows.push(sideRow("hs-fire on", "mdi:fireplace", "Kamin", st !== null ? deg(st) : "heizt", st !== null ? "heizt" : ""));
  el.classList.toggle("fault", fault);
  el.querySelector(".srows").innerHTML = rows.join("");
  setText(el, ".sides", fault ? "Störung" : "");
}

export { heatSideCfg, heatSideHTML, heatSideWatch, sideCardHTML, sideRow, stEntities, updateHeatSide };
