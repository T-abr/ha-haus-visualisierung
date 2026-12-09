/* Haus Visualisierung – Navigation: Einträge der Leiste (Seiten, Verknüpfungen, Einstellungen). Am Computer stehen alle
 * links; auf dem Handy stehen 4 bis 8 feste Seiten unten (Layout `nav_mobile`), alle übrigen im Blatt „Mehr“.
 * Beides steckt im selben HTML: Welche Einträge sichtbar sind, regelt das CSS über die Klasse `narrow`. */

import { esc, icon, NAV } from "./grundlagen.js";
import { activeLinks } from "./erkennung.js";
import { kalOn } from "./kalender.js";
import { lsOn } from "./listen.js";
import { maintVisible } from "./wartung.js";
import { planOn } from "./grundriss.js";

const N_MIN = 4, N_MAX = 8;
const navCount = (L) => Math.max(N_MIN, Math.min(N_MAX, Math.round(Number(((L && L.nav_mobile) || {}).count)) || N_MIN));

/** Alle Einträge, die gerade sichtbar sind: { key, title, icon, act, to | path }. Verknüpfungen heißen `link:<Pfad>`. */
function navEntries(h, L, model, isAdmin) {
  const hasEnergy = !!(model && (model.energy || (model.water && (model.water.water || model.water.gas))));
  const pages = NAV.filter(([k]) => (k !== "energie" || hasEnergy) && (k !== "wartung" || maintVisible(L, h)) && (k !== "kalender" || kalOn(h, L)) && (k !== "listen" || lsOn(h, L)) && (k !== "grundriss" || planOn(L)) && (k !== "automationen" || isAdmin))
    .map(([k, t, i]) => ({ key: k, title: t, icon: i, act: "go", to: k === "overview" ? "" : k }));
  const links = activeLinks(h, L).map((l) => ({ key: `link:${l.path}`, title: l.title, icon: l.icon || "mdi:link", act: "link", path: l.path, link: true }));
  const set = isAdmin ? [{ key: "einstellungen", title: "Einstellungen", icon: "mdi:cog", act: "go", to: "einstellungen", end: true }] : [];
  return [...pages, ...links, ...set];
}

/** Schlüssel der festen Seiten unten auf dem Handy: gewählte Reihenfolge; was hier nicht verfügbar ist (z. B. Energie ohne
 *  Daten), wird in Leisten-Reihenfolge aufgefüllt. Passen alle Einträge (höchstens einer mehr als feste Plätze), gibt es kein „Mehr“. */
function mobileFixed(entries, L) {
  const n = navCount(L), keys = entries.map((e) => e.key);
  if (keys.length <= n + 1) return keys;
  const out = [];
  for (const k of ((L && L.nav_mobile) || {}).pages || []) if (keys.includes(k) && !out.includes(k) && out.length < n) out.push(k);
  for (const k of keys) if (out.length < n && !out.includes(k)) out.push(k);
  return out;
}

const attrs = (e) => (e.act === "link" ? `data-act="link" data-path="${esc(e.path)}"` : `data-act="go" data-to="${e.to}"`);

/** Leiste (links bzw. unten) und Blatt „Mehr“. o: { active, isLink(path), badge(key), wall } */
function navHTML(h, L, model, isAdmin, o) {
  const entries = navEntries(h, L, model, isAdmin);
  const fixed = mobileFixed(entries, L), more = entries.filter((e) => !fixed.includes(e.key));
  const on = (e) => (e.act === "link" ? o.isLink(e.path) : o.active === e.key);
  const btn = (e) => {
    const i = fixed.indexOf(e.key);
    return `<button class="nav${on(e) ? " active" : ""}${i < 0 ? " nmore" : ""}" ${i >= 0 ? `style="--o:${i}" ` : ""}${attrs(e)} title="${esc(e.title)}">${icon(e.icon)}${o.badge(e.key)}<span>${esc(e.title)}</span></button>`;
  };
  const main = entries.filter((e) => !e.link && !e.end).map(btn).join("");
  const links = entries.filter((e) => e.link).map(btn).join("");
  const end = entries.filter((e) => e.end).map(btn).join("");
  const wall = o.wall ? `<button class="nav wallbtn${more.length ? " nmore" : ""}" data-act="saver" title="Bildschirmschoner">${icon("mdi:power-sleep")}<span>Ruhe</span></button>` : "";
  const moreOn = more.some(on);
  const moreBadge = more.some((e) => e.key === "alarme") ? o.badge("alarme") : more.map((e) => o.badge(e.key)).find(Boolean) || "";
  const moreBtn = more.length ? `<button class="nav nmehr${moreOn ? " active" : ""}" data-act="nav-mehr" title="Weitere Seiten" aria-haspopup="true" aria-expanded="false">${icon("mdi:dots-horizontal-circle-outline")}${moreBadge}<span>Mehr</span></button>` : "";
  const tile = (e) => `<button class="mtile${on(e) ? " active" : ""}" ${attrs(e)}>${icon(e.icon)}${o.badge(e.key)}<span>${esc(e.title)}</span></button>`;
  const sheet = more.length ? `<div class="msheet" data-act="nav-mehr-zu"><div class="mpanel" data-act="noop" role="dialog" aria-label="Weitere Seiten">
      <div class="mgrid">${more.map(tile).join("")}${o.wall ? `<button class="mtile" data-act="saver">${icon("mdi:power-sleep")}<span>Ruhe</span></button>` : ""}</div></div></div>` : "";
  return { rail: `<nav class="rail${fixed.length + (more.length ? 1 : 0) > 6 ? " many" : ""}">
          <div class="logo">${o.logo}</div>
          ${main}
          ${links ? `<hr>${links}` : ""}
          <div class="grow"></div>
          ${wall}${end}${moreBtn}
        </nav>`, sheet };
}

/** Blatt „Mehr“ öffnen/schließen (ohne Neuaufbau). */
function navSheet(root, open) {
  const s = root.querySelector(".msheet"), b = root.querySelector(".nmehr");
  if (!s) return;
  const o = open === undefined ? !s.classList.contains("open") : open;
  s.classList.toggle("open", o);
  if (b) b.setAttribute("aria-expanded", String(o));
}

/* ---------- Einstellungen: Abschnitt „Navigation auf dem Handy“ ---------- */
function navSettingsHTML(p, D) {
  const entries = navEntries(p._hass, D, p._model, true), n = navCount(D);
  const fixed = mobileFixed(entries, { ...D, nav_mobile: { ...(D.nav_mobile || {}), count: n } });
  const slots = Array.from({ length: Math.min(n, entries.length) }, (_, i) => {
    const cur = fixed[i] || "";
    return `<div class="srow"><span class="lbl">Platz ${i + 1}</span><select class="inp" data-navm="${i}">${entries.map((e) => `<option value="${esc(e.key)}" ${cur === e.key ? "selected" : ""}>${esc(e.title)}</option>`).join("")}</select></div>`;
  }).join("");
  return `<div class="set glass"><h2>${icon("mdi:cellphone")}Navigation auf dem Handy</h2>
    <div class="srow"><span class="lbl">Feste Seiten unten<small>alle übrigen Seiten öffnet „Mehr“; am Computer steht links immer alles</small></span><select class="inp s" data-navm="count">${Array.from({ length: N_MAX - N_MIN + 1 }, (_, i) => N_MIN + i).map((k) => `<option value="${k}" ${k === n ? "selected" : ""}>${k}</option>`).join("")}</select></div>
    ${slots}</div>`;
}

/** Auswahl im Abschnitt übernehmen: Anzahl ändern oder Platz belegen (schon belegte Seite tauscht den Platz). */
function navSet(p, D, slot, value) {
  const entries = navEntries(p._hass, D, p._model, true);
  const N = D.nav_mobile = { ...(D.nav_mobile || {}) };
  if (slot === "count") N.count = Math.max(N_MIN, Math.min(N_MAX, Number(value) || N_MIN));
  N.count = navCount(D);
  const cur = mobileFixed(entries, D).slice(0, N.count);
  if (slot !== "count") {
    const i = Number(slot), j = cur.indexOf(value);
    if (j >= 0) cur[j] = cur[i];
    cur[i] = value;
  }
  N.pages = cur.filter(Boolean);
}

const navSummary = (D) => `${navCount(D)} feste Seiten`;

export { mobileFixed, navCount, navEntries, navHTML, navSet, navSettingsHTML, navSheet, navSummary };
