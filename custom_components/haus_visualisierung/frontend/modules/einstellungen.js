/* Haus Visualisierung – Aufbereitung der Einstellungen: Seitenleiste mit Bereichen (nur der aktuelle ausgeklappt) und
 * Abschnitten, Markierungen (ungespeichert, Einrichtungs-Check), Hinweise als ⓘ statt Fließtext. Arbeitet auf dem fertigen
 * HTML der Bereiche: Ein Abschnitt ist jedes `<div class="set glass…"><h2>`; angezeigt wird immer nur einer. */

import { esc, icon } from "./grundlagen.js";
import { hilfe, INTRO } from "./einstellungen-hilfe.js";
import { setupChecks } from "./system.js";
import { defCss, useCss } from "./stile.js";

/* Stile dieses Moduls (kommen erst in die Seite, wenn es etwas anzeigt) */
const STIL = defCss("einstellungen", `
/* Einstellungen: Seitenleiste mit Bereichen und Abschnitten, rechts ein Abschnitt; am Handy Liste → Abschnitt */
.sgrp{display:grid;gap:1px}
.stab{all:unset;box-sizing:border-box;display:flex;align-items:center;gap:8px;padding:6px 10px;border-radius:8px;cursor:pointer;font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--hv-dim)}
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
.itip{position:relative;display:inline-flex;align-items:center;gap:4px;margin-left:4px;padding:2px;border-radius:50%;color:var(--hv-faint);vertical-align:middle;cursor:help;outline:0}
.itip ha-icon{--mdc-icon-size:16px}
.set h2 .itip ha-icon{--mdc-icon-size:18px}
.itip:hover,.itip:focus{color:var(--hv-accent)}
.itip:focus-visible{outline:2px solid var(--hv-accent)}
.itip.hbtn{margin-left:0;border-radius:6px;font-size:12.5px}
.ipop{position:absolute;left:0;top:calc(100% + 6px);z-index:30;display:none;width:max-content;max-width:min(360px,calc(100vw - 32px));padding:9px 12px;border-radius:10px;background:rgba(18,24,38,.97);border:1px solid var(--hv-line);box-shadow:0 8px 24px rgba(0,0,0,.35);color:var(--hv-text);font-size:12.5px;font-weight:400;line-height:1.45;letter-spacing:0;text-transform:none;white-space:normal;text-align:left;pointer-events:none}
.itip:hover>.ipop,.itip:focus>.ipop{display:block}
.srow.navd{padding:4px 0}.srow.navd .lbl{display:flex;align-items:center;gap:8px}.srow.navd .lbl small{margin:0 0 0 4px}.srow.navd.off .lbl{color:var(--hv-faint)}
.srow.navd .pbtn[disabled]{opacity:.35;pointer-events:none}
`);

const UML = { ä: "ae", ö: "oe", ü: "ue", ß: "ss" };
const norm = (s) => String(s).toLowerCase().replace(/[äöüß]/g, (c) => UML[c]);
const plain = (html) => String(html).replace(/<[^>]+>/g, "").replace(/&amp;/g, "&").replace(/\s+/g, " ").trim();
const noInstant = (h2) => String(h2).replace(/<span class="instant"[\s\S]*?<\/span>/g, "");
/** Schlüssel eines Abschnitts aus seiner Überschrift, z. B. „Etagen & Bereiche“ → etagen-bereiche */
const secKey = (h2) => norm(plain(noInstant(h2))).replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
const SEC_RE = /^<div class="set glass([^"]*)"([^>]*)><h2>([\s\S]*?)<\/h2>/;
const splitSecs = (html) => html.split(/(?=<div class="set glass)/);


/* ---------- Was je Abschnitt gespeichert wird (für den Punkt „ungespeichert“) ---------- */
const omit = (o, ks) => { const r = { ...(o || {}) }; ks.forEach((k) => delete r[k]); return r; };
const pick = (o, ks) => Object.fromEntries(ks.map((k) => [k, (o || {})[k]]));
/* Felder, die in einem eigenen Abschnitt stehen: Dach und 3D-Ansicht (Grundriss), Bildschirmschoner (Wandpanel) */
const G3D = ["drei_d", "dach", "pv_dach", "dach_form", "dach_stil", "dach_dreh", "nord", "pv_strings", "pv_kwp", "pv_seite"];
const SAVER = ["clock_size", "sv_date", "sv_weather", "sv_indoor", "sv_forecast", "sv_pv", "sv_mode", "sv_appl", "sv_shade", "sv_status", "wander", "weather", "photos", "photo_sec", "photo_caption"];
/* Feste Warnregeln, die bei ihrer Funktion stehen: Schalter und Hausmodi dort, nicht unter „Warnungen“ */
const ruleOf = (D, k) => [((D.alerts || {}).builtin || {})[k], ((D.alerts || {}).modes || {})[k]];
const MOVED = ["appliances", "maintenance", "weather", "water_flow", "lueftung", "luft", "grundlast", "pv_ertrag", "heizanalyse", "kamin", "standort", "wallbox"];
const FLOW = ["flow_from", "flow_to", "flow_min"];
const WACHT = ["base_pct", "base_w", "pv_pct", "pv_kwh"];
const alertsHere = (D) => {
  const A = omit(D.alerts, [...FLOW, ...WACHT]);
  return { ...A, builtin: omit(A.builtin, MOVED), modes: omit(A.modes, MOVED) };
};
const SEC_DATA = {
  "etagen-bereiche": (D) => [D.area_order, D.hidden_areas, D.floor_order, D.outdoor_floors, D.pins, D.hide_labels],
  favoriten: (D) => D.favorites,
  grundriss: (D) => omit(D.grundriss, G3D),
  "dach-und-3d-ansicht": (D) => pick(D.grundriss, G3D),
  hausbaukasten: (D) => D.hausbau,
  hauspaket: (D) => D.hauspaket,
  energie: (D) => [D.header, omit(D.energy, ["pvs", "bats"])],
  "pv-anlagen-und-akkus": (D) => [(D.energy || {}).pvs, (D.energy || {}).bats],
  "vorhersage-und-pv-prognose": (D) => D.forecast,
  "grundlast-und-pv-ertrag": (D) => [ruleOf(D, "grundlast"), ruleOf(D, "pv_ertrag"), WACHT.map((k) => (D.alerts || {})[k])],
  strompreis: (D) => D.price,
  "wasser-und-gas": (D) => [D.water, ruleOf(D, "water_flow"), FLOW.map((k) => (D.alerts || {})[k])],
  lueftung: (D) => [D.lueftung, ruleOf(D, "lueftung")],
  luftqualitaet: (D) => [D.luft, ruleOf(D, "luft")],
  kameras: (D) => [D.kameras, D.camera_interval],
  wallbox: (D) => [D.wallbox, ruleOf(D, "wallbox")],
  heizung: (D) => [D.heating, ruleOf(D, "heizanalyse"), ruleOf(D, "kamin")],
  haushaltsgeraete: (D) => [D.appliances, ruleOf(D, "appliances")],
  beschattung: (D) => D.shading,
  wetterwarnungen: (D) => [D.weather_alerts, ruleOf(D, "weather")],
  wartungsplaner: (D) => [D.maintenance, ruleOf(D, "maintenance")],
  hausmodus: (D) => omit(D.house_mode, ["check", "check_devices"]),
  "gute-nacht-und-verlassen-check": (D) => [(D.house_mode || {}).check, (D.house_mode || {}).check_devices],
  "standorte-der-personen": (D) => [D.standort, ruleOf(D, "standort")],
  "sanft-aufwachen": (D) => D.wecken,
  heimkommen: (D) => D.heim,
  verkehr: (D) => D.verkehr,
  gewohnheiten: (D) => D.gewohnheiten,
  saugroboter: (D) => D.sauger,
  "pin-fuer-heikle-aktionen": (D) => D.pin,
  "anwesenheits-simulation": (D) => D.presence_sim,
  warnungen: (D) => [alertsHere(D), D.battery_critical, D.battery_low],
  "eskalation-und-aktionen": (D) => [D.escalation, D.alarm_actions],
  "push-benachrichtigungen": (D) => D.push,
  klingel: (D) => D.doorbell,
  wandpanel: (D) => omit(D.wallpanel, SAVER),
  bildschirmschoner: (D) => pick(D.wallpanel, SAVER),
  wanddisplays: (D) => D.displays,
  aussehen: (D) => [D.density, D.header_style, D.overview_style, D.glass],
  "navigation-am-computer": (D) => D.nav_desktop,
  "navigation-auf-dem-handy": (D) => D.nav_mobile,
  "navigation-am-wandpanel": (D) => D.nav_wall,
  startseite: (D) => D.start_view,
  inhalte: (D) => [D.show_trends, D.show_energy_sensors, D.show_other, D.confirm_quick],
  "muellabfuhr-und-termine": (D) => D.termine,
  "einkauf-und-pinnwand": (D) => D.listen,
  essensplan: (D) => D.essen,
  "musik-und-medien": (D) => D.musik,
  durchsage: (D) => D.durchsage,
  verknuepfungen: (D) => D.links,
};
function secDirty(p, k) {
  const f = SEC_DATA[k], D = p._draft, B = p._draftBase || p._layout;
  return !!(f && D && B && p._dirtySettings && JSON.stringify(f(D) ?? null) !== JSON.stringify(f(B) ?? null));
}

/* ---------- Hinweise als ⓘ: Erklärungen erscheinen beim Darüberfahren mit der Maus (am Handy beim Antippen) ---------- */
const TIP_MIN = 30;  // kürzere Unterzeilen (Einheiten wie „in %“, „Minuten; 0 = nie“) bleiben sichtbar
/** ⓘ mit Sprechblase; nicht klickbar, nur fokussierbar (Tastatur, Tippen am Handy). Platz der Blase: placeTip. */
const infoTip = (txt, cls = "") => `<span class="itip${cls ? ` ${cls}` : ""}" tabindex="0" aria-label="Hinweis: ${esc(plain(txt.replace(/<br\s*\/?>/g, " ")))}">${icon("mdi:information-outline")}${cls.includes("hbtn") ? "Hinweis" : ""}<span class="ipop" role="tooltip">${txt}</span></span>`;
const joinTip = (a, b) => (a && b ? `${a}<br><br>${b}` : a || b);
/** Texte mit Links oder Knöpfen bleiben sichtbar: in der Sprechblase wären sie nicht erreichbar */
const active = (html) => /<(a|button|input|select)\b/.test(html);
/** Ende des Elements, das bei i öffnet (verschachtelte <span> mitgezählt) */
function spanEnd(html, i) {
  const re = /<span\b|<\/span>/g;
  re.lastIndex = i;
  let depth = 0, m;
  while ((m = re.exec(html))) {
    depth += m[0] === "</span>" ? -1 : 1;
    if (!depth) return m.index;
  }
  return -1;
}
/** Zeilen: Unterzeile und Erklärtext (einstellungen-hilfe.js) → ⓘ hinter dem Namen. Status vor „✓ – “ und
 *  kurze Unterzeilen bleiben sichtbar; <small class="…"> (Status) bleibt unverändert. */
function tipRows(html) {
  const OPEN = '<span class="lbl">';
  let out = "", pos = 0, i;
  while ((i = html.indexOf(OPEN, pos)) >= 0) {
    const a = i + OPEN.length, e = spanEnd(html, i);
    if (e < 0) break;
    const inner = html.slice(a, e);
    // Eingaben der Zeile: bis zur nächsten Zeile
    const nx = html.indexOf(OPEN, e), seg = html.slice(e, nx < 0 ? undefined : nx);
    const keys = [...seg.matchAll(/data-set="([^"]+)"/g)].map((m) => m[1]);
    const sm = inner.indexOf("<small>"), label = sm >= 0 ? inner.slice(0, sm) : inner.replace(/<small\b[\s\S]*$/, "");
    let rest = inner.slice(label.length), hint = "", show = "";
    if (sm >= 0) {
      const se = inner.indexOf("</small>", sm);
      const txt = inner.slice(sm + 7, se), ok = txt.indexOf("✓ – ");
      const keep = ok >= 0 ? txt.slice(0, ok + 1) : "", tip = ok >= 0 ? txt.slice(ok + 4) : txt;
      rest = inner.slice(se + 8);
      if (plain(tip).length < TIP_MIN || active(tip)) show = txt; else { hint = tip; show = keep; }
    }
    // Zeilen ohne Namen (Status, Hinweis „noch keine …“) behalten ihren Text sichtbar
    const name = plain(noInstant(label)), full = name ? joinTip(hint, hilfe(keys, name)) : "";
    out += html.slice(pos, a) + (full ? `${label}${infoTip(full)}${show ? `<small>${show}</small>` : ""}${rest}` : inner);
    pos = e;
  }
  return out + html.slice(pos);
}
/** Hinweis-Absätze: der erste direkt unter der Überschrift wandert als ⓘ in die Überschrift, lange weitere werden zu „ⓘ Hinweis“. */
function tipHints(rest) {
  useCss(STIL);
  let intro = "";
  const m = rest.match(/^\s*<p class="hint"([^>]*)>([\s\S]*?)<\/p>/);
  if (m && !active(m[2])) { intro = m[2]; rest = rest.slice(m[0].length); }
  rest = rest.replace(/<p class="hint"([^>]*)>([\s\S]*?)<\/p>/g, (a, at, txt) => (plain(txt).length < 120 || active(txt) ? a
    : `<p class="hint hinfo"${at}>${infoTip(txt, "hbtn")}</p>`));
  return { intro, rest };
}
/** Sprechblase so legen, dass sie ganz sichtbar ist: unter dem ⓘ, unten zu wenig Platz → darüber. */
function placeTip(t) {
  const pop = t && t.querySelector(":scope > .ipop");
  if (!pop) return;
  const main = t.closest(".main"), box = main ? main.getBoundingClientRect() : { left: 0, top: 0, right: innerWidth, bottom: innerHeight };
  pop.style.left = "0px"; pop.style.top = "0px";
  const r = t.getBoundingClientRect(), w = pop.offsetWidth, hgt = pop.offsetHeight;
  const x = Math.max(box.left + 8, Math.min(r.left - 10, box.right - w - 8));
  // Unten begrenzen Bildschirm, Bereich und die Speichern-Leiste (am Handy über der Leiste unten)
  const bar = t.getRootNode().querySelector(".savebar.dirty"), bot = Math.min(box.bottom, innerHeight, bar ? bar.getBoundingClientRect().top : innerHeight);
  const below = r.bottom + 6 + hgt <= bot - 8 || r.top - 6 - hgt < Math.max(box.top, 0);
  pop.style.left = `${Math.round(x - r.left)}px`;
  pop.style.top = `${Math.round(below ? r.height + 6 : -hgt - 6)}px`;
}

/* ---------- Abschnitte eines Bereichs ---------- */
/** Bereichs-HTML aufbereiten: Markierungen, Hinweise als ⓘ. Liefert die Abschnitte einzeln
 *  ({ k, h2, mark, html }) und alles außerhalb der Abschnitte (z. B. Auswahllisten) als pre. */
function sectionize(p, body, D) {
  useCss(STIL);
  const checks = setupChecks(p._hass, p._layout || D), marks = checkMarks(checks);
  // Stile und Auswahllisten gelten für alle Abschnitte; sie stehen oft vor dem nächsten Abschnitt und landeten sonst im vorigen
  let pre = "";
  body = body.replace(/<style>[\s\S]*?<\/style>|<datalist\b[\s\S]*?<\/datalist>/g, (m) => { pre += m; return ""; });
  const secs = [];
  for (const chunk of splitSecs(body)) {
    const m = chunk.match(SEC_RE);
    if (!m) { pre += chunk; continue; }
    const [all, cls, attrs, h2] = m, k = secKey(h2), w = marks.get(k);
    const { intro, rest: body2 } = tipHints(tipRows(chunk.slice(all.length)));
    const it = intro || INTRO[k], ib = it ? infoTip(it, "ihead") : "";
    secs.push({ k, h2, mark: w,
      html: `<div class="set glass${cls}${secDirty(p, k) ? " dirty" : ""}"${attrs} data-sk="${k}"><h2>${h2}${markHTML(w)}${ib}</h2>${body2}` });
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
  // Speichern-Leiste erscheint mit der ersten Änderung und nennt die Bereiche
  const bar = root.querySelector(".savebar");
  if (bar) {
    bar.classList.toggle("dirty", !!p._dirtySettings);
    const alt = bar.querySelector(".where"), neu = p._dirtySettings ? p._dirtyWhere() : "";
    if (alt) alt.remove();
    if (neu) bar.querySelector(".msg").insertAdjacentHTML("afterend", neu);
  }
  if (tabDirty) root.querySelectorAll(".stab[data-tab]").forEach((b) => b.classList.toggle("dirty", tabDirty(b.dataset.tab)));
}

export { markDirty, placeTip, secIndex, secKey, sectionize, sideHTML, tabOfSec };
