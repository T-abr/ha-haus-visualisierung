/* Nachgebaute Warnregeln des Backends (alerts.py) für die Testumgebung.
   Das Panel rechnet keine Warnungen mehr selbst; das Mock-Backend wertet nach jeder Zustandsänderung aus
   und legt die aktiven Meldungen wie AlarmBook.sync (alarms.py) in den Alarm-Schnappschuss. */

import { BUILTIN_MODES, DEFAULT_LAYOUT, dom, entName, HOUSE_MODES, isOn, isUnav, MODE_NAME, NF0, NF1, num, UNAV } from "./modules/grundlagen.js";
import { dewPoint, humRooms, MOLD_HYST, outdoorClim, ventAdvice } from "./modules/klima.js";
import { applList } from "./modules/geraete.js";
import { allTasks, taskInfo } from "./modules/wartung.js";
import { chosenSensors, detectedSensors } from "./modules/alarmsensoren.js";
import { ventEntities } from "./modules/lueftung.js";
import { postSensors } from "./modules/briefkasten.js";

const LEVELS = { alarm: 3, warn: 2, info: 1 };
const WETTER = "sensor.haus_wetter";
const sinceMin = (st) => (st && st.last_changed ? (Date.now() - Date.parse(st.last_changed)) / 60000 : 0);
const fmt = (st) => {
  const v = num(st), u = st.attributes.unit_of_measurement;
  if (v !== null) { const t = String(Math.round(v * 10) / 10).replace(".", ","); return u ? `${t} ${u}` : t; }
  return { on: "an", off: "aus", unavailable: "nicht erreichbar", unknown: "unbekannt" }[st.state] || st.state;
};
function ruleMatch(st, r) {
  const v = num(st), w = parseFloat(String(r.value ?? "").replace(",", "."));
  switch (r.op) {
    case "gt": return v !== null && Number.isFinite(w) && v > w;
    case "lt": return v !== null && Number.isFinite(w) && v < w;
    case "eq": return st.state === String(r.value ?? "");
    case "ne": return st.state !== String(r.value ?? "") && !UNAV.has(st.state);
    case "off": return !isOn(st) && !UNAV.has(st.state);
    case "unavailable": return UNAV.has(st.state);
    default: return isOn(st);
  }
}

/* Schimmelrisiko wie _mold_alerts: Zeitpunkt über der Grenze je Raum (Tests schieben ihn zurück) */
/** Text der Wartungsmeldung wie task_due in maintenance.py bzw. _maint_alerts in alerts.py */
function maintDetail(i) {
  if (i.t.cw) return i.hrs && i.hrs.used !== undefined ? `${Math.round(i.hrs.used)} h Laufzeit` : "Wechselintervall erreicht";
  const out = [];
  if (i.tStatus === "due" && i.days !== undefined) out.push(i.days === null ? "noch nie erledigt" : i.days === 0 ? "heute fällig" : `seit ${-i.days} ${i.days === -1 ? "Tag" : "Tagen"} fällig`);
  if (i.hStatus === "due" && i.hrs) out.push(i.hrs.never ? "noch nie erledigt" : `${Math.round(i.hrs.used)} h gelaufen (alle ${Math.round(i.hrs.limit)} h)`);
  return [...new Set(out)].join(" · ");
}

export const MOLD = new Map();
function moldAlerts(h, m, c, book, ids) {
  const now = Date.now(), limit = c.mold_hum || 65, wait = (c.mold_min ?? 30) * 60000, out = [];
  const o = outdoorClim(h, m), seen = new Set(), rooms = new Map(humRooms(m).map((a) => [a.humId, a]));
  for (const hum of ids) {
    // erkannter Feuchtefühler: Raum wie bisher; ergänzter: Raum der Entität, falls vorhanden
    const room = rooms.get(hum) || m.eidArea.get(hum), id = rooms.has(hum) ? room.id : hum;
    const a = { id, humId: hum, tempId: room && room.tempId, name: room ? room.name : entName(h, hum), contacts: room ? room.contacts : [] };
    const key = `mold:${a.id}`, rh = num(h.states[a.humId]), t = num(h.states[a.tempId]);
    const prev = MOLD.get(a.id), active = (prev && prev.on) || !!book[key];
    if (rh === null || !(rh >= limit || (active && rh > limit - MOLD_HYST))) continue;
    const since = prev ? prev.since : now, on = active || now - since >= wait;
    MOLD.set(a.id, { since, on }); seen.add(a.id);
    if (!on || a.contacts.some((e) => isOn(h.states[e]))) continue;
    const dp = dewPoint(t, rh), adv = t !== null ? ventAdvice(t, rh, o.t, o.rh) : null;
    out.push({ key, level: "warn", icon: "mdi:water-alert", title: `Schimmelrisiko · ${a.name}`,
      detail: `${NF0.format(rh)} %${t !== null ? ` bei ${NF1.format(t)}°` : ""}${dp !== null ? ` · Taupunkt ${NF1.format(dp)}°` : ""} – ${adv && adv.k === "nicht" ? "draußen feuchter, besser heizen oder entfeuchten" : "jetzt lüften"}`,
      eid: a.humId, to: room ? `raum/${room.id}` : "" });
  }
  for (const id of [...MOLD.keys()]) if (!seen.has(id)) MOLD.delete(id);
  return out;
}

/* Dauerfluss nachts wie FlowWatch (wasser.py): Lauf je Zähler {since, last, val, hit}; Tests schieben since zurück */
export const FLOW = new Map();
const FLOW_GAP = 5 * 60000;
const hm = (s, d) => { const [a, b] = String(s || d).split(":").map(Number); return [a || 0, b || 0]; };
function windowStart(now, from, to) {
  const [sh, sm] = hm(from, "00:00"), [eh, em] = hm(to, "05:00");
  const s = new Date(now); s.setHours(sh, sm, 0, 0);
  const e = new Date(now); e.setHours(eh, em, 0, 0);
  if (+s === +e) return null;
  if (s < e) return now >= s && now < e ? +s : null;
  if (now >= s) return +s;
  return now < e ? +s - 86400000 : null;
}
function flowAlerts(h, c, ids, nm) {
  const now = Date.now(), out = [], ws = windowStart(new Date(now), c.flow_from, c.flow_to), min = Math.max(1, c.flow_min || 30);
  for (const e of ids) {
    const st = h.states[e], v = num(st);
    if (!st || v === null) { FLOW.delete(e); continue; }
    let r = FLOW.get(e);
    const flowRate = st.attributes.device_class === "volume_flow_rate" || /\/\s*(s|min|h)$/i.test(st.attributes.unit_of_measurement || "");
    if (flowRate) {
      if (v <= 0) { FLOW.delete(e); continue; }
      if (!r || r.since === null) FLOW.set(e, (r = { since: now, last: now, val: v }));
      r.last = now;
    } else {
      const t = Date.parse(st.last_changed);
      if (!r) { FLOW.set(e, { since: null, last: null, val: v }); continue; }
      if (v > r.val) { if (r.last === null || t - r.last > FLOW_GAP) { r.since = t; r.hit = false; } r.last = t; r.val = v; }
      else if (v < r.val) r.val = v;
      if (r.last === null || now - r.last > FLOW_GAP) { r.since = null; r.last = null; r.hit = false; continue; }
    }
    if (!r.hit && ws !== null && now - Math.max(r.since, ws) >= min * 60000) r.hit = true;
    if (r.hit) out.push({ key: `water_flow:${e}`, level: "warn", icon: "mdi:pipe-leak", title: `Dauerfluss · ${nm(e)}`,
      detail: "Wasser läuft nachts ohne Pause – Leck oder offener Hahn?", eid: e, to: "energie", fmt: "since", ts: r.since / 1000 });
  }
  for (const e of [...FLOW.keys()]) if (!ids.includes(e)) FLOW.delete(e);
  return out;
}

/* Temperaturregeln wie TempWatch (temperaturen.py): Lauf je "regel:eid" {since, on}; Tests schieben since zurück */
export const TEMP = new Map();
const FREEZER_RE = /(gefrier|tiefk(ü|ue)hl|truhe|freezer)/i;
const de1 = (v) => NF1.format(Math.round(v * 10) / 10).replace(/,0$/, "");
function tempAlerts(h, m, c, rule, ids, nm) {
  const now = Date.now(), wait = (c.temp_min ?? 30) * 60000, out = [], seen = new Set();
  const lim = (k, d) => (Number.isFinite(c[k]) ? c[k] : d);
  for (const e of ids) {
    const st = h.states[e], v = num(st), key = `${rule}:${e}`, a = m.eidArea.get(e);
    seen.add(key);
    const freezer = rule === "fridge" && FREEZER_RE.test(`${e} ${(st && st.attributes.friendly_name) || ""}`);
    const limit = rule === "fridge" ? (freezer ? lim("freezer_max", -12) : lim("fridge_max", 8)) : rule === "frost" ? lim("frost_min", 3) : lim("heat_max", 28);
    const above = rule !== "frost", prev = TEMP.get(key), active = !!(prev && prev.on);
    if (v === null) { TEMP.delete(key); continue; }
    const beyond = above ? v > limit : v < limit, holding = active && (above ? v > limit - 1 : v < limit + 1);
    if (!beyond && !holding) { TEMP.delete(key); continue; }
    const since = prev ? prev.since : now, on = active || now - since >= wait;
    TEMP.set(key, { since, on });
    if (!on) continue;
    const to = a ? `raum/${a.id}` : "", room = a && a.tempId === e ? a.name : nm(e);
    if (rule === "fridge") out.push({ key: `fridge:${e}`, level: "warn", icon: "mdi:fridge-alert-outline", title: `${freezer ? "Gefriergerät" : "Kühlschrank"} zu warm · ${nm(e)}`, detail: `${de1(v)} °C, Grenze ${de1(limit)} °C`, eid: e, to });
    else if (rule === "frost") out.push({ key: `frost:${e}`, level: "warn", icon: "mdi:snowflake-alert", title: `Frostgefahr · ${room}`, detail: `${de1(v)} °C, unter ${de1(limit)} °C`, eid: e, to });
    else out.push({ key: `hot:${e}`, level: "info", icon: "mdi:thermometer-high", title: `Hitze · ${room}`, detail: `${de1(v)} °C, über ${de1(limit)} °C`, eid: e, to });
  }
  for (const k of [...TEMP.keys()]) if (k.startsWith(`${rule}:`) && !seen.has(k)) TEMP.delete(k);
  return out;
}

/* Briefkasten wie Mailbox (briefkasten.py): Einwurf aus → an = Post ist da, Entnahme aus → an = geleert */
export const POST = { since: 0, by: "", last: {} };
function postTrack(h, inserts, clears) {
  for (const e of [...inserts, ...clears]) {
    const now = h.states[e] && h.states[e].state, was = POST.last[e];
    POST.last[e] = now;
    if (now !== "on" || was === undefined || was === "on" || UNAV.has(was)) continue;
    if (clears.includes(e)) { POST.since = 0; POST.by = ""; } else { POST.since = Date.now() / 1000; POST.by = e; }
  }
  if (POST.since && new Date(POST.since * 1000).toDateString() !== new Date().toDateString()) { POST.since = 0; POST.by = ""; }
}

/** Aktive Meldungen im Format von AlarmBook (alarms.py): key, level, title, detail, icon, eid, to, fmt, ts */
export function evaluate(h, m, L, mode, book) {
  const c = L.alerts || DEFAULT_LAYOUT.alerts, out = [];
  const modeOk = (k) => ((c.modes && c.modes[k] && c.modes[k].length ? c.modes[k] : BUILTIN_MODES[k]) || HOUSE_MODES.map((x) => x[0])).includes(mode);
  const B = Object.fromEntries(Object.entries(c.builtin || {}).map(([k, v]) => [k, v && modeOk(k)]));
  const nm = (e) => { const a = m.eidArea.get(e); return `${a ? `${a.name} · ` : ""}${entName(h, e, a)}`; };
  const heatingArea = (a) => a && a.climates.some((x) => h.states[x] && h.states[x].attributes.hvac_action === "heating");
  const openLong = (e) => isOn(h.states[e]) && sinceMin(h.states[e]) >= (c.contacts_min || 0);
  const det = detectedSensors(h, m, L), S = (k) => chosenSensors(det, L, k);
  const heatSet = new Set(S("window_heating"));
  if (B.contacts) for (const e of S("contacts")) {
    if (B.window_heating && heatSet.has(e) && heatingArea(m.eidArea.get(e))) continue;
    if (openLong(e)) out.push({ key: `contact:${e}`, level: "warn", title: `${nm(e)} offen`, eid: e, fmt: "since" });
  }
  if (B.window_heating) for (const a of m.visibleAreas) {
    const opened = [...heatSet].filter((e) => m.eidArea.get(e) === a && openLong(e));
    if (opened.length && heatingArea(a))
      out.push({ key: `heat:${a.id}`, level: "warn", icon: "mdi:radiator-disabled", title: `Fenster offen beim Heizen · ${a.name}`, detail: `${opened.map((e) => entName(h, e, a)).join(", ")} offen – Heizung läuft dagegen`, to: `raum/${a.id}` });
  }
  if (B.safety) for (const e of S("safety")) {
    if (dom(e) === "alarm_control_panel") continue;
    if (isOn(h.states[e])) out.push({ key: `safety:${e}`, level: "alarm", title: nm(e), detail: "ausgelöst", eid: e, fmt: "state" });
  }
  if (B.alarm_panel) for (const e of S("alarm_panel")) {
    const st = h.states[e];
    if (st && st.state === "triggered") out.push({ key: `alarmpanel:${e}`, level: "alarm", icon: "mdi:alarm-light", title: `${st.attributes.friendly_name || e} ausgelöst`, detail: "Alarmanlage", eid: e });
  }
  if (B.presence_away) for (const e of S("presence_away")) {
    const a = m.eidArea.get(e);
    if (isOn(h.states[e])) out.push({ key: `presence:${e}`, level: "alarm", icon: "mdi:motion-sensor", title: `${a && /beweg|präsenz|praesenz|motion|presence|anwesen/i.test(entName(h, e, a)) ? a.name : nm(e)}: Bewegung erkannt`, detail: `während Hausmodus ${MODE_NAME[mode]}`, eid: e, to: a ? `raum/${a.id}` : "" });
  }
  if (B.locks) for (const e of S("locks")) {
    if (isOn(h.states[e])) out.push({ key: `lock:${e}`, level: "warn", icon: "mdi:lock-open-variant", title: `${nm(e)} entriegelt`, eid: e, fmt: "ago" });
  }
  if (B.garage) for (const e of S("garage")) {
    if (isOn(h.states[e])) out.push({ key: `garage:${e}`, level: "warn", title: `${nm(e)} offen`, eid: e, fmt: "ago" });
  }
  if (B.battery) {
    const crit = S("battery").filter((e) => { const st = h.states[e]; if (dom(e) === "binary_sensor") return isOn(st); const v = num(st); return v !== null && v < L.battery_critical; });
    const base = { key: "battery", level: "warn", icon: "mdi:battery-alert-variant-outline", to: "batterien" };
    if (crit.length === 1) out.push({ ...base, title: `${nm(crit[0])} fast leer`, detail: fmt(h.states[crit[0]]) });
    else if (crit.length) out.push({ ...base, title: `${crit.length} Batterien fast leer`, detail: `unter ${L.battery_critical} %` });
  }
  if (B.offline) {
    const n = S("offline").filter((e) => isUnav(h.states[e])).length;
    if (n) out.push({ key: "offline", level: "info", icon: "mdi:lan-disconnect", title: `${n} ${n === 1 ? "Gerät" : "Geräte"} nicht erreichbar` });
  }
  if (B.mold) out.push(...moldAlerts(h, m, c, book, S("mold")));
  else MOLD.clear();
  for (const r of ["fridge", "frost", "heat"]) {
    if (B[r]) out.push(...tempAlerts(h, m, c, r, S(r), nm));
    else for (const k of [...TEMP.keys()]) if (k.startsWith(`${r}:`)) TEMP.delete(k);
  }
  postTrack(h, S("post"), postSensors(h).clear);
  if (B.post && POST.since) out.push({ key: "post", level: "info", icon: "mdi:mailbox-up-outline", title: "Post ist da",
    detail: `eingeworfen um ${new Date(POST.since * 1000).toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" })}`, eid: POST.by, ts: POST.since });
  if (B.water_flow) out.push(...flowAlerts(h, c, S("water_flow"), nm));
  else FLOW.clear();
  if (B.lueftung) {
    const V = ventEntities(h), f = V.storung_abluftlufter, w = V.filter_wechseln, run = num(h.states[V.filter_laufzeit]);
    if (f && isOn(h.states[f]) && sinceMin(h.states[f]) >= 1)
      out.push({ key: `lueftung:${f}`, level: "alarm", icon: "mdi:fan-alert", title: "Lüftung · Störung Abluftlüfter", detail: "Fehlercode an der Bedientafel ablesen", eid: f, to: "klima", fmt: "since" });
    // Filter als feste Wartungsaufgabe (maintenance.cw300): dann meldet ihn die Wartung, wie alerts.py
    if (w && isOn(h.states[w]) && !allTasks(L, h).some((t) => t.cw))
      out.push({ key: `lueftung:${w}`, level: "info", icon: "mdi:air-filter", title: "Lüftung · Filter wechseln", detail: run !== null ? `${Math.round(run)} h Laufzeit` : "Wechselintervall erreicht", eid: w, to: "klima" });
  }
  if (B.appliances) for (const a of applList(h, L).filter((x) => x.state === "fertig"))
    out.push({ key: `appliance:${a.id}`, level: "info", icon: a.icon || "mdi:check-circle-outline", title: `${a.name} fertig`, eid: a.power || "", fmt: "since", ts: a.end || a.since || 0 });
  if (B.maintenance) for (const i of allTasks(L, h).map((t) => taskInfo(t, L, h)).filter((x) => x.status === "due"))
    out.push({ key: `maint:${i.t.id}`, level: "info", icon: i.t.icon || "mdi:wrench-clock", title: `Wartung fällig · ${i.t.title || "Aufgabe"}`,
      detail: maintDetail(i), to: "wartung" });
  if (B.weather) {
    const st = h.states[WETTER], l = st && st.attributes.meldungen;
    if (Array.isArray(l)) for (const a of l) out.push({ key: a.key, level: a.level, icon: a.icon || "mdi:weather-lightning", title: a.title, detail: a.detail || "", to: a.path || "" });
  }
  (c.rules || []).forEach((r, i) => {
    if (r.enabled === false || !r.entity) return;
    if (r.modes && r.modes.length && !r.modes.includes(mode)) return;
    const st = h.states[r.entity];
    if (!st || !ruleMatch(st, r) || (r.minutes && sinceMin(st) < r.minutes)) return;
    out.push({ key: `rule:${i}:${r.entity}`, level: r.level || "warn", title: r.title || nm(r.entity), detail: fmt(st), eid: r.entity, fmt: "state" });
  });
  // wie _anlage_buendeln: zuständige Anlage → Tür/Bewegung gebündelt in „… ausgelöst“ (Push gibt es im Mock nicht)
  const panels = B.alarm_panel ? S("alarm_panel").filter((e) => ["arming", "pending", "triggered"].includes(h.states[e]?.state)) : [];
  if (panels.length) {
    const names = out.filter((a) => /^(contact|presence):/.test(a.key)).map((a) => (a.eid ? nm(a.eid) : a.title));
    for (const e of panels) {
      const st = h.states[e], a = out.find((x) => x.key === `alarmpanel:${e}`);
      const open = st.state === "triggered" && st.attributes.open_sensors && typeof st.attributes.open_sensors === "object" ? Object.keys(st.attributes.open_sensors).map(nm) : [];
      const who = [...new Set([...open, ...names])];
      if (a && who.length) a.detail = `Ausgelöst von ${who.join(", ")}`;
    }
  }
  return out.sort((x, y) => LEVELS[y.level] - LEVELS[x.level]);
}
