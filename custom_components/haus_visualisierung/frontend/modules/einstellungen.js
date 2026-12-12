/* Haus Visualisierung – Aufbereitung der Einstellungen: Seitenleiste mit Bereichen (nur der aktuelle ausgeklappt) und
 * Abschnitten, Markierungen (ungespeichert, Einrichtungs-Check), Hinweise als ⓘ statt Fließtext und „Erweitert“. Arbeitet auf dem fertigen
 * HTML der Bereiche: Ein Abschnitt ist jedes `<div class="set glass…"><h2>`; angezeigt wird immer nur einer. */

import { esc, icon } from "./grundlagen.js";
import { setupChecks } from "./system.js";
import { defCss, useCss } from "./stile.js";

/* Stile dieses Moduls (kommen erst in die Seite, wenn es etwas anzeigt) */
const STIL = defCss("einstellungen", `
/* Einstellungen: Seitenleiste mit Bereichen und Abschnitten, rechts ein Abschnitt; am Handy Liste → Abschnitt */
.sgrp{display:grid;gap:1px}
.stab{all:unset;box-sizing:border-box;display:flex;align-items:center;gap:8px;padding:6px 10px;border-radius:8px;cursor:pointer;font-size:11.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--hv-dim)}
.stab ha-icon{--mdc-icon-size:16px}
.stab:hover,.stab.on{color:var(--hv-text)}
.stab:focus-visible,.snav:focus-visible{outline:2px solid var(--hv-accent)}
.stab i,.snav .sdot{display:none;flex:none;width:7px;height:7px;border-radius:50%;background:var(--hv-warm)}
.stab.dirty i,.snav.dirty .sdot{display:inline-block}
.snav{all:unset;box-sizing:border-box;display:flex;align-items:center;flex-wrap:wrap;gap:2px 8px;padding:7px 10px;border-radius:10px;cursor:pointer;font-size:13.5px;color:var(--hv-text)}
.snav:hover{background:var(--hv-surface)}
.snav.on{background:var(--hv-surface-2)}
.snav .sn{display:contents}
.snav .sn ha-icon{--mdc-icon-size:18px;color:var(--hv-dim)}
.snav.on .sn ha-icon{color:var(--hv-accent)}
.stab .chev{margin-left:auto;--mdc-icon-size:16px;transition:transform .2s}
.sgrp.auf .stab .chev{transform:rotate(180deg)}
.snav .smark,.stab .smark{display:inline-flex}
.snav .smark ha-icon,.stab .smark ha-icon,.set h2 .smark ha-icon{--mdc-icon-size:16px}
.smark.warn ha-icon{color:var(--hv-warm)}
.smark.info ha-icon{color:var(--hv-dim)}
.set h2 .smark{display:inline-flex}
.narrow .snav{padding:11px 12px;background:var(--hv-surface)}
.narrow .snav.on{background:var(--hv-surface)}
.ibtn,.hbtn{all:unset;box-sizing:border-box;display:inline-flex;align-items:center;gap:4px;cursor:pointer;color:var(--hv-faint);border-radius:50%;vertical-align:middle}
.ibtn{margin-left:4px;padding:2px}
.ibtn ha-icon,.hbtn ha-icon{--mdc-icon-size:16px}
.set h2 .ibtn ha-icon{--mdc-icon-size:18px;color:inherit}
.ibtn:hover,.hbtn:hover,.ibtn[aria-expanded=true],.hbtn[aria-expanded=true]{color:var(--hv-accent)}
.ibtn:focus-visible,.hbtn:focus-visible{outline:2px solid var(--hv-accent)}
.hbtn{border-radius:6px;font-size:12.5px}
.srow .lbl small.itip{display:none}
.srow .lbl.iopen small.itip{display:block}
.srow.navd{padding:4px 0}.srow.navd .lbl{display:flex;align-items:center;gap:8px}.srow.navd .lbl small{margin:0 0 0 4px}.srow.navd.off .lbl{color:var(--hv-faint)}
.srow.navd .pbtn[disabled]{opacity:.35;pointer-events:none}
.hint.hinfo .htxt{display:none}
.hint.hinfo.iopen .htxt{display:inline}
.set>.hint.hinfo.intro{display:none}
.set.hopen>.hint.hinfo.intro{display:block}
`);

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
const MOVED = ["appliances", "maintenance", "weather", "water_flow", "lueftung", "luft", "grundlast", "pv_ertrag", "heizanalyse"];
const FLOW = ["flow_from", "flow_to", "flow_min"];
const WACHT = ["base_pct", "base_w", "pv_pct", "pv_kwh"];
const alertsHere = (D) => {
  const A = omit(D.alerts, [...FLOW, ...WACHT]);
  return { ...A, builtin: omit(A.builtin, MOVED), modes: omit(A.modes, MOVED) };
};
const SEC_DATA = {
  "etagen-bereiche": (D) => [D.area_order, D.hidden_areas, D.floor_order, D.outdoor_floors, D.pins, D.hide_labels],
  favoriten: (D) => D.favorites,
  grundriss: (D) => D.grundriss,
  energie: (D) => [D.header, D.energy],
  "vorhersage-und-pv-prognose": (D) => D.forecast,
  "grundlast-und-pv-ertrag": (D) => [ruleOf(D, "grundlast"), ruleOf(D, "pv_ertrag"), WACHT.map((k) => (D.alerts || {})[k])],
  strompreis: (D) => D.price,
  "wasser-und-gas": (D) => [D.water, ruleOf(D, "water_flow"), FLOW.map((k) => (D.alerts || {})[k])],
  lueftung: (D) => [D.lueftung, ruleOf(D, "lueftung")],
  luftqualitaet: (D) => [D.luft, ruleOf(D, "luft")],
  kameras: (D) => D.kameras,
  wallbox: (D) => D.wallbox,
  heizung: (D) => [D.heating, ruleOf(D, "heizanalyse")],
  haushaltsgeraete: (D) => [D.appliances, ruleOf(D, "appliances")],
  beschattung: (D) => D.shading,
  wetterwarnungen: (D) => [D.weather_alerts, ruleOf(D, "weather")],
  wartungsplaner: (D) => [D.maintenance, ruleOf(D, "maintenance")],
  hausmodus: (D) => omit(D.house_mode, ["check", "check_devices"]),
  "gute-nacht-und-verlassen-check": (D) => [(D.house_mode || {}).check, (D.house_mode || {}).check_devices],
  heimkommen: (D) => D.heim,
  "pin-fuer-heikle-aktionen": (D) => D.pin,
  "anwesenheits-simulation": (D) => D.presence_sim,
  warnungen: (D) => [alertsHere(D), D.battery_critical, D.battery_low],
  "eskalation-und-aktionen": (D) => [D.escalation, D.alarm_actions],
  "push-benachrichtigungen": (D) => D.push,
  klingel: (D) => D.doorbell,
  wandpanel: (D) => D.wallpanel,
  wanddisplays: (D) => D.displays,
  aussehen: (D) => [D.density, D.header_style, D.overview_style, D.glass],
  "navigation-am-computer": (D) => D.nav_desktop,
  "navigation-auf-dem-handy": (D) => D.nav_mobile,
  "startseite-und-inhalte": (D) => [D.start_view, D.show_trends, D.show_energy_sensors, D.show_other, D.confirm_quick, D.camera_interval],
  "muellabfuhr-und-termine": (D) => D.termine,
  "einkauf-und-pinnwand": (D) => D.listen,
  verknuepfungen: (D) => D.links,
};
function secDirty(p, k) {
  const f = SEC_DATA[k], D = p._draft, B = p._draftBase || p._layout;
  return !!(f && D && B && p._dirtySettings && JSON.stringify(f(D) ?? null) !== JSON.stringify(f(B) ?? null));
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
  useCss(STIL);
  let intro = "";
  const m = rest.match(/^\s*<p class="hint"([^>]*)>([\s\S]*?)<\/p>/);
  if (m) { intro = m[2]; rest = rest.slice(m[0].length); }
  rest = rest.replace(/<p class="hint"([^>]*)>([\s\S]*?)<\/p>/g, (a, at, txt) => (plain(txt).length < 120 ? a
    : `<p class="hint hinfo"${at}><button class="hbtn" data-act="s-info" aria-expanded="false" title="${attr(plain(txt))}">${icon("mdi:information-outline")}Hinweis</button> <span class="htxt">${txt}</span></p>`));
  return { intro, rest: intro ? `<p class="hint hinfo intro">${intro}</p>${rest}` : rest };
}

/* ---------- Abschnitte eines Bereichs ---------- */
/** Bereichs-HTML aufbereiten: Markierungen, Hinweise als ⓘ. Liefert die Abschnitte einzeln
 *  ({ k, h2, mark, html }) und alles außerhalb der Abschnitte (z. B. Auswahllisten) als pre. */
function sectionize(p, body, D) {
  useCss(STIL);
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
    secs.push({ k, h2, mark: w,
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

/** Abschnitte aller Bereiche (für Adressen wie „einstellungen/wallbox“); einmal je Besuch der Einstellungen erstellt. */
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

/** Seitenleiste: je Bereich eine Überschrift (wählt den Bereich), unter dem aktuellen Bereich seine Abschnitte;
 *  eingeklappte Bereiche zeigen die Warnzeichen ihrer Abschnitte an der Überschrift. */
function sideHTML(tabs, cur, curSecs, sel, tabDirty, badge, p) {
  useCss(STIL);
  // Eingeklappte Bereiche tragen die Warnzeichen ihrer Abschnitte zusammengefasst an der Überschrift
  const idx = secIndex(p, tabs), marks = checkMarks(setupChecks(p._hass, p._layout || {}));
  const tabMark = (tab) => {
    const ws = (idx[tab] || []).map((s) => marks.get(s.k)).filter(Boolean);
    return ws.length ? { lvl: ws.some((w) => w.lvl === "warn") ? "warn" : "info", t: ws.flatMap((w) => w.t) } : null;
  };
  return tabs.map(([tab, title, ic]) => {
    // Ausgeklappt ist nur der aktuelle Bereich; die anderen stehen nur mit ihrer Überschrift da
    const items = tab !== cur ? "" : curSecs.map((s) => `<button class="snav${s.k === sel ? " on" : ""}${secDirty(p, s.k) ? " dirty" : ""}" data-act="s-go" data-tab="${tab}" data-sk="${s.k}"${s.k === sel ? ' aria-current="page"' : ""}>
        <span class="sn">${noInstant(s.h2)}</span><i class="sdot" title="Ungespeicherte Änderungen"></i>${markHTML(s.mark)}</button>`).join("");
    return `<div class="sgrp${tab === cur ? " auf" : ""}"><button class="stab${tab === cur ? " on" : ""}${tabDirty(tab) ? " dirty" : ""}" data-act="s-tab" data-tab="${tab}" aria-expanded="${tab === cur}">${icon(ic)}<span>${esc(title)}</span>${badge(tab) || (tab !== cur ? markHTML(tabMark(tab)) : "")}<i></i>${icon("mdi:chevron-down", "chev")}</button>${items}</div>`;
  }).join("");
}

/** Punkte „ungespeichert“ an Abschnitten, Einträgen der Seitenleiste und Bereichen nachziehen, ohne die Seite neu aufzubauen. */
function markDirty(p, tabDirty) {
  useCss(STIL);
  const root = p.shadowRoot;
  root.querySelectorAll(".set[data-sk], .snav[data-sk]").forEach((s) => s.classList.toggle("dirty", secDirty(p, s.dataset.sk)));
  if (tabDirty) root.querySelectorAll(".stab[data-tab]").forEach((b) => b.classList.toggle("dirty", tabDirty(b.dataset.tab)));
}

/** Tipps auf „Erweitert“ und ⓘ-Hinweise. true = erledigt. */
function settingsNavAction(p, act, t) {
  useCss(STIL);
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
