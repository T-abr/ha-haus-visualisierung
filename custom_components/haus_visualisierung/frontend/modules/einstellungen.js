/* Haus Visualisierung – Aufbereitung der Einstellungen: Seitenleiste mit Bereichen und Abschnitten, Kurzinfo und
 * Markierungen (ungespeichert, Einrichtungs-Check), Hinweise als ⓘ statt Fließtext und „Erweitert“. Arbeitet auf dem fertigen
 * HTML der Bereiche: Ein Abschnitt ist jedes `<div class="set glass…"><h2>`; angezeigt wird immer nur einer. */

import { waterCfg } from "./wasser.js";
import { esc, icon, NAV } from "./grundlagen.js";
import { clientsSummary } from "./verbunden.js";
import { ALARMS } from "./warnungen.js";
import { termCals } from "./termine.js";
import { applList } from "./geraete.js";
import { setupChecks } from "./system.js";
import { navSummary } from "./navigation.js";

const UML = { ä: "ae", ö: "oe", ü: "ue", ß: "ss" };
const norm = (s) => String(s).toLowerCase().replace(/[äöüß]/g, (c) => UML[c]);
const plain = (html) => String(html).replace(/<[^>]+>/g, "").replace(/&amp;/g, "&").replace(/\s+/g, " ").trim();
const noInstant = (h2) => String(h2).replace(/<span class="instant"[\s\S]*?<\/span>/g, "");
/** Schlüssel eines Abschnitts aus seiner Überschrift, z. B. „Etagen & Bereiche“ → etagen-bereiche */
const secKey = (h2) => norm(plain(noInstant(h2))).replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
const SEC_RE = /^<div class="set glass([^"]*)"([^>]*)><h2>([\s\S]*?)<\/h2>/;
const splitSecs = (html) => html.split(/(?=<div class="set glass)/);

/** Zeilen, die selten gebraucht werden, eingeklappt unter „Erweitert“ (offen bleibt, was man geöffnet hat). */
const advanced = (rows) => (rows.trim() ? `<details class="sadv"><summary data-act="s-adv">${icon("mdi:tune-variant")}Erweitert${icon("mdi:chevron-down", "chev")}</summary>${rows}</details>` : "");

/* ---------- Was je Abschnitt gespeichert wird (für den Punkt „ungespeichert“) ---------- */
const omit = (o, ks) => { const r = { ...(o || {}) }; ks.forEach((k) => delete r[k]); return r; };
/* Feste Warnregeln, die bei ihrer Funktion stehen: Schalter und Hausmodi dort, nicht unter „Warnungen“ */
const ruleOf = (D, k) => [((D.alerts || {}).builtin || {})[k], ((D.alerts || {}).modes || {})[k]];
const MOVED = ["appliances", "maintenance", "weather", "water_flow", "lueftung"];
const FLOW = ["flow_from", "flow_to", "flow_min"];
const alertsHere = (D) => {
  const A = omit(D.alerts, FLOW);
  return { ...A, builtin: omit(A.builtin, MOVED), modes: omit(A.modes, MOVED) };
};
const SEC_DATA = {
  "etagen-bereiche": (D) => [D.area_order, D.hidden_areas, D.floor_order, D.outdoor_floors, D.pins, D.hide_labels],
  favoriten: (D) => D.favorites,
  energie: (D) => [D.header, D.energy],
  "vorhersage-und-pv-prognose": (D) => D.forecast,
  strompreis: (D) => D.price,
  "wasser-und-gas": (D) => [D.water, ruleOf(D, "water_flow"), FLOW.map((k) => (D.alerts || {})[k])],
  lueftung: (D) => [D.lueftung, ruleOf(D, "lueftung")],
  kameras: (D) => D.kameras,
  wallbox: (D) => D.wallbox,
  heizung: (D) => D.heating,
  haushaltsgeraete: (D) => [D.appliances, ruleOf(D, "appliances")],
  beschattung: (D) => D.shading,
  wetterwarnungen: (D) => [D.weather_alerts, ruleOf(D, "weather")],
  wartungsplaner: (D) => [D.maintenance, ruleOf(D, "maintenance")],
  hausmodus: (D) => omit(D.house_mode, ["check", "check_devices"]),
  "gute-nacht-und-verlassen-check": (D) => [(D.house_mode || {}).check, (D.house_mode || {}).check_devices],
  "pin-fuer-heikle-aktionen": (D) => D.pin,
  "anwesenheits-simulation": (D) => D.presence_sim,
  warnungen: (D) => [alertsHere(D), D.battery_critical, D.battery_low],
  "eskalation-und-aktionen": (D) => [D.escalation, D.alarm_actions],
  "push-benachrichtigungen": (D) => D.push,
  klingel: (D) => D.doorbell,
  wandpanel: (D) => D.wallpanel,
  wanddisplays: (D) => D.displays,
  aussehen: (D) => [D.density, D.header_style, D.overview_style, D.glass],
  "navigation-auf-dem-handy": (D) => D.nav_mobile,
  "startseite-und-inhalte": (D) => [D.start_view, D.show_trends, D.show_energy_sensors, D.show_other, D.confirm_quick, D.camera_interval],
  "muellabfuhr-und-termine": (D) => D.termine,
  verknuepfungen: (D) => D.links,
};
function secDirty(p, k) {
  const f = SEC_DATA[k], D = p._draft, B = p._draftBase || p._layout;
  return !!(f && D && B && p._dirtySettings && JSON.stringify(f(D) ?? null) !== JSON.stringify(f(B) ?? null));
}

/* ---------- Kurzinfo in der Überschrift ---------- */
const OVERVIEW = { auto: "automatisch", haus: "Hausschnitt", cockpit: "Cockpit", spalten: "Etagen-Spalten", fokus: "Aktiv-Fokus" };
function secSummary(k, p, D, checks) {
  const h = p._hass, off = (o) => !!o && o.enabled === false;
  const n = (x, one, many) => (x ? `${x} ${x === 1 ? one : many}` : `keine ${many}`);
  switch (k) {
    case "etagen-bereiche": {
      const hid = (D.hidden_areas || []).length, pins = Object.values(D.pins || {}).reduce((s, l) => s + (l || []).length, 0);
      return [hid ? `${hid} ausgeblendet` : "alle sichtbar", pins && n(pins, "Pin", "Pins")].filter(Boolean).join(" · ");
    }
    case "favoriten": return (D.favorites || []).length ? n(D.favorites.length, "Favorit", "Favoriten") : "keine";
    case "energie": {
      const c = ["pv", "battery", "power", "grid"].filter((x) => (D.header || {})[x]).length;
      return c ? `${c} von 4 Sensoren${off(D.energy) ? " · Seite aus" : ""}` : "nicht eingerichtet";
    }
    case "vorhersage-und-pv-prognose": return off(D.forecast) ? "aus" : (D.forecast || {}).solar === false ? "an, ohne Solarprognose" : "an";
    case "strompreis": {
      const P = D.price || {}, pc = p._model && p._model.price;
      if (P.use_sensor !== false && P.sensor) return "eigener Preissensor";
      if (P.use_sensor !== false && pc && pc.sensor) return "Preissensor automatisch";
      return `fester Preis ${String(P.fixed_ct ?? "").replace(".", ",")} ct/kWh`;
    }
    case "wasser-und-gas": {
      const W = D.water || {}, c = waterCfg(h, { ...D, water: { ...W, enabled: true } });
      if (W.enabled === false) return "aus";
      return c && (c.water || c.gas) ? [c.water && "Wasser", c.gas && "Gas", c.valve && "Hauptventil"].filter(Boolean).join(" · ") : "kein Zähler gefunden";
    }
    case "kameras": {
      const K = D.kameras || {};
      return K.enabled === false ? "einfache Kacheln" : K.house_mode && (K.privacy || []).length ? `Karte · ${n(K.privacy.length, "Kamera", "Kameras")} mit Hausmodus` : "Karte";
    }
    case "lueftung": {
      const V = D.lueftung || {};
      return V.enabled === false ? "aus" : V.house_mode ? "mit Hausmodus" : "eingerichtet";
    }
    case "wallbox": case "heizung": {
      const T = p._model && p._model.tech;
      if (off(k === "wallbox" ? D.wallbox : D.heating)) return "aus";
      return T && T[k === "wallbox" ? "wb" : "heat"] ? "eingerichtet" : "nicht gefunden";
    }
    case "haushaltsgeraete": return off(D.appliances) ? "aus" : n(applList(h, D).length, "Gerät", "Geräte");
    case "beschattung": return off(D.shading) ? "aus" : "an";
    case "wetterwarnungen": return off(D.weather_alerts) ? "aus" : "an";
    case "wartungsplaner": {
      const M = D.maintenance || {};
      return off(M) ? "aus" : (M.tasks || []).length ? n(M.tasks.length, "Aufgabe", "Aufgaben") : "keine Aufgaben";
    }
    case "hausmodus": {
      const H = D.house_mode || {};
      if (off(H)) return "aus";
      return [H.auto_away && "Abwesend automatisch", H.auto_night && `Nacht ab ${H.night_start}`, H.alarmo_sync && "mit Alarmanlage"].filter(Boolean).join(" · ") || "nur von Hand";
    }
    case "gute-nacht-und-verlassen-check": {
      const H = D.house_mode || {}, l = H.check_devices || [];
      return H.check === false ? "aus" : `an${l.length ? ` · ${n(l.length, "weiteres Gerät", "weitere Geräte")}` : ""}`;
    }
    case "pin-fuer-heikle-aktionen": return ALARMS && ALARMS.mode && ALARMS.mode.pin ? "PIN gesetzt" : "keine PIN";
    case "anwesenheits-simulation": { const S = D.presence_sim || {}; return S.enabled ? `an · ${n((S.entities || []).length, "Gerät", "Geräte")}` : "aus"; }
    case "warnungen": {
      const A = D.alerts || {}, B = omit(A.builtin, MOVED), r = (A.rules || []).length;
      return `${Object.values(B).filter(Boolean).length} von ${Object.keys(B).length} festen Regeln${r ? ` · ${r} eigene` : ""}`;
    }
    case "eskalation-und-aktionen": {
      const E = D.escalation || {}, a = (D.alarm_actions || []).length;
      return [E.enabled ? `Eskalation nach ${E.minutes} min` : "keine Eskalation", a && n(a, "Aktion", "Aktionen")].filter(Boolean).join(" · ");
    }
    case "push-benachrichtigungen": { const P = D.push || {}; return off(P) ? "aus" : (P.targets || []).length ? n(P.targets.length, "Empfänger", "Empfänger") : "alle Handys"; }
    case "klingel": return (D.doorbell || {}).enabled ? "an" : "aus";
    case "wandpanel": {
      const W = D.wallpanel || {};
      if (p._wallIsOn && p._wallIsOn()) return "dieses Gerät ist ein Wandpanel";
      return W.saver_min ? `Bildschirmschoner nach ${W.saver_min} min${W.photos ? " mit Fotos" : ""}` : "ohne Bildschirmschoner";
    }
    case "verbundene-geraete": return clientsSummary();
    case "wanddisplays": return (D.displays || []).length ? n(D.displays.length, "Display", "Displays") : "keins eingerichtet";
    case "aussehen": return D.density === "komfort" ? "Komfort" : `Kompakt · Übersicht ${OVERVIEW[D.overview_style || "auto"] || ""}`;
    case "navigation-auf-dem-handy": return navSummary(D);
    case "startseite-und-inhalte": {
      const v = [["overview", "Übersicht"], ...NAV.slice(1)].find(([x]) => x === D.start_view);
      return `Start: ${v ? v[1] : "Übersicht"}`;
    }
    case "muellabfuhr-und-termine": return off(D.termine) ? "aus" : n(termCals(h, D).length, "Kalender", "Kalender");
    case "verknuepfungen": return (D.links || []).length ? n(D.links.length, "Verknüpfung", "Verknüpfungen") : "keine";
    case "einrichtungs-check": return checks.length ? `${n(checks.length, "Punkt", "Punkte")} zum Prüfen` : "alles eingerichtet";
    case "sicherungen": return p._bk && p._bk.items ? n(p._bk.items.length, "Sicherung", "Sicherungen") : "";
    default: return "";
  }
}

/* ---------- Hinweise als ⓘ: Erklärungen erscheinen erst beim Tippen (am Computer auch als Tooltip) ---------- */
const TIP_MIN = 30;  // kürzere Unterzeilen (Einheiten wie „in %“, „Minuten; 0 = nie“) bleiben sichtbar
const attr = (t) => esc(t.length > 600 ? `${t.slice(0, 597)}…` : t);
const infoBtn = (txt, cls = "ibtn") => `<button class="${cls}" data-act="s-info" aria-expanded="false" aria-label="Hinweis anzeigen" title="${attr(plain(txt))}">${icon("mdi:information-outline")}</button>`;
/** Unterzeile einer Zeile → ⓘ hinter dem Namen. Status vor „✓ – “ bleibt sichtbar; <small class="…"> (Status) bleibt unverändert. */
const tipRows = (html) => html.replace(/(<span class="lbl">)((?:(?!<small|<span class="lbl"|<\/div>)[\s\S])*?)<small>([\s\S]*?)<\/small>/g, (a, open, label, txt) => {
  const ok = txt.indexOf("✓ – "), keep = ok >= 0 ? txt.slice(0, ok + 1) : "", tip = ok >= 0 ? txt.slice(ok + 4) : txt;
  if (plain(tip).length < TIP_MIN) return a;
  return `${open}${label}${infoBtn(tip)}${keep ? `<small>${keep}</small>` : ""}<small class="itip">${tip}</small>`;
});
/** Hinweis-Absätze: der erste direkt unter der Überschrift wandert als ⓘ in die Überschrift, lange weitere werden zu „ⓘ Hinweis“. */
function tipHints(rest) {
  let intro = "";
  const m = rest.match(/^\s*<p class="hint"([^>]*)>([\s\S]*?)<\/p>/);
  if (m) { intro = m[2]; rest = rest.slice(m[0].length); }
  rest = rest.replace(/<p class="hint"([^>]*)>([\s\S]*?)<\/p>/g, (a, at, txt) => (plain(txt).length < 120 ? a
    : `<p class="hint hinfo"${at}><button class="hbtn" data-act="s-info" aria-expanded="false" title="${attr(plain(txt))}">${icon("mdi:information-outline")}Hinweis</button> <span class="htxt">${txt}</span></p>`));
  return { intro, rest: intro ? `<p class="hint hinfo intro">${intro}</p>${rest}` : rest };
}

/* ---------- Abschnitte eines Bereichs ---------- */
/** Bereichs-HTML aufbereiten: Kurzinfo, Markierungen, Hinweise als ⓘ. Liefert die Abschnitte einzeln
 *  ({ k, h2, sum, mark, html }) und alles außerhalb der Abschnitte (z. B. Auswahllisten) als pre. */
function sectionize(p, body, D) {
  const checks = setupChecks(p._hass, p._layout || D), marks = checkMarks(checks);
  const adv = p._advOpen || (p._advOpen = new Set());
  // Stile und Auswahllisten gelten für alle Abschnitte; sie stehen oft vor dem nächsten Abschnitt und landeten sonst im vorigen
  let pre = "";
  body = body.replace(/<style>[\s\S]*?<\/style>|<datalist\b[\s\S]*?<\/datalist>/g, (m) => { pre += m; return ""; });
  const secs = [];
  for (const chunk of splitSecs(body)) {
    const m = chunk.match(SEC_RE);
    if (!m) { pre += chunk; continue; }
    const [all, cls, attrs, h2] = m, k = secKey(h2), w = marks.get(k);
    const { intro, rest: body2 } = tipHints(tipRows(chunk.slice(all.length)));
    const ib = intro ? infoBtn(intro, "ibtn ihead") : "";
    const rest = body2.replace(/<details class="sadv">/g, `<details class="sadv"${adv.has(k) ? " open" : ""}>`);
    secs.push({ k, h2, sum: secSummary(k, p, D, checks), mark: w,
      html: `<div class="set glass${cls}${secDirty(p, k) ? " dirty" : ""}"${attrs} data-sk="${k}"><h2>${h2}${markHTML(w)}${ib}</h2>${rest}` });
  }
  return { pre, secs };
}
/** Warnzeichen aus dem Einrichtungs-Check je Abschnitt */
function checkMarks(checks) {
  const marks = new Map();
  for (const c of checks) for (const k of [].concat(c.sec || [])) {
    const w = marks.get(k) || { lvl: "info", t: [] };
    if (c.lvl === "warn") w.lvl = "warn";
    w.t.push(c.title);
    marks.set(k, w);
  }
  return marks;
}
const markHTML = (w) => (w ? `<span class="smark ${w.lvl}" title="Einrichtungs-Check: ${esc(w.t.join(" · "))}">${icon(w.lvl === "warn" ? "mdi:alert-outline" : "mdi:information-outline")}</span>` : "");

/** Überschriften aller Bereiche (für die Seitenleiste); einmal je Besuch der Einstellungen erstellt. */
function secIndex(p, tabs) {
  if (p._secIdx) return p._secIdx;
  // Beim Erstellen nichts nachladen (Push-Dienste, Sicherungen): das würde die Seite sofort neu aufbauen
  const pl = p._pushLoading, bk = p._bk;
  p._pushLoading = true;
  if (bk === undefined) p._bk = null;
  const idx = {};
  try {
    for (const [tab] of tabs) {
      idx[tab] = splitSecs(p._setBody(tab)).map((c) => c.match(SEC_RE)).filter(Boolean).map((m) => ({ k: secKey(m[3]), h2: m[3] }));
    }
  } finally {
    p._pushLoading = pl;
    if (bk === undefined) p._bk = undefined;
  }
  p._secIdx = idx;
  return idx;
}
/** Bereich, in dem ein Abschnitt steht (für Adressen wie „einstellungen/wallbox“) */
const tabOfSec = (p, tabs, k) => (Object.entries(secIndex(p, tabs)).find(([, l]) => l.some((s) => s.k === k)) || [])[0] || null;

/** Seitenleiste: je Bereich eine Überschrift (wählt den Bereich) und darunter seine Abschnitte mit Kurzinfo. */
function sideHTML(p, tabs, cur, curSecs, sel, D, tabDirty, badge) {
  const idx = secIndex(p, tabs), checks = setupChecks(p._hass, p._layout || D), marks = checkMarks(checks);
  return tabs.map(([tab, title, ic]) => {
    const list = tab === cur ? curSecs : (idx[tab] || []).map((s) => ({ ...s, sum: secSummary(s.k, p, D, checks), mark: marks.get(s.k) }));
    const items = list.map((s) => `<button class="snav${tab === cur && s.k === sel ? " on" : ""}${secDirty(p, s.k) ? " dirty" : ""}" data-act="s-go" data-tab="${tab}" data-sk="${s.k}"${tab === cur && s.k === sel ? ' aria-current="page"' : ""}>
        <span class="sn">${noInstant(s.h2)}</span>${s.sum ? `<small class="ssum">${esc(s.sum)}</small>` : ""}<i class="sdot" title="Ungespeicherte Änderungen"></i>${markHTML(s.mark)}</button>`).join("");
    return `<div class="sgrp"><button class="stab${tab === cur ? " on" : ""}${tabDirty(tab) ? " dirty" : ""}" data-act="s-tab" data-tab="${tab}">${icon(ic)}<span>${esc(title)}</span>${badge(tab)}<i></i></button>${items}</div>`;
  }).join("");
}

/** Punkte „ungespeichert“ an Abschnitten, Einträgen der Seitenleiste und Bereichen nachziehen, ohne die Seite neu aufzubauen. */
function markDirty(p, tabDirty) {
  const root = p.shadowRoot;
  root.querySelectorAll(".set[data-sk], .snav[data-sk]").forEach((s) => s.classList.toggle("dirty", secDirty(p, s.dataset.sk)));
  if (tabDirty) root.querySelectorAll(".stab[data-tab]").forEach((b) => b.classList.toggle("dirty", tabDirty(b.dataset.tab)));
}

/** Tipps auf „Erweitert“ und ⓘ-Hinweise. true = erledigt. */
function settingsNavAction(p, act, t) {
  switch (act) {
    case "s-adv": {
      // der Browser klappt <details> erst nach dem Klick um
      const d = t.closest("details"), sec = t.closest(".set[data-sk]"), s = p._advOpen || (p._advOpen = new Set());
      if (d && sec) { if (d.open) s.delete(sec.dataset.sk); else s.add(sec.dataset.sk); }
      return true;
    }
    case "s-info": {
      // ⓘ in der Überschrift: Einführung des Abschnitts; in einer Zeile: ihre Erklärung; „ⓘ Hinweis“: der Absatz
      const sec = t.closest(".set"), box = t.classList.contains("ihead") ? sec : t.closest(".lbl, .hint");
      const on = box.classList.toggle(t.classList.contains("ihead") ? "hopen" : "iopen");
      t.setAttribute("aria-expanded", String(on));
      return true;
    }
    default: return false;
  }
}

export { advanced, markDirty, secIndex, secKey, sectionize, settingsNavAction, sideHTML, tabOfSec };
