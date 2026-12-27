/* Haus Visualisierung – Navigation: Einträge der Leiste (Seiten, Verknüpfungen, Einstellungen). Am Computer stehen sie
 * links, sortiert und ohne Ausgeblendete (Layout `nav_desktop`); auf dem Handy stehen 4 bis 8 feste Seiten unten
 * (Layout `nav_mobile`), alle übrigen im Blatt „Mehr“. Am Wandpanel ebenso, aber mit eigener Auswahl (Layout `nav_wall`)
 * und, solange es breit genug ist, als Leiste links (Klasse `wnav`). Alles steckt im selben HTML: Welche Einträge
 * sichtbar sind, regelt das CSS über die Klassen `narrow` und `wnav`. Die Alarme stehen zusätzlich als Glocke oben rechts. */

import { esc, icon, NAV } from "./grundlagen.js";
import { activeLinks, linkSeg } from "./erkennung.js";
import { kalOn } from "./kalender.js";
import { lsOn } from "./listen.js";
import { msOn } from "./musik.js";
import { maintVisible } from "./wartung.js";
import { planOn } from "./grundriss.js";

const N_MIN = 4, N_MAX = 8;
/** Frühere Seiten, die in „Pflege“ aufgegangen sind (Adressen, Startseite, gespeicherte Leisten) */
const OLD_VIEWS = { batterien: "pflege", wartung: "pflege" };
const oldKey = (k) => OLD_VIEWS[k] || k;
/** Layout-Schlüssel der festen Seiten: Handy oder Wandpanel */
const fixKey = (wall) => (wall ? "nav_wall" : "nav_mobile");
const navCount = (L, key = "nav_mobile") => Math.max(N_MIN, Math.min(N_MAX, Math.round(Number(((L && L[key]) || {}).count)) || N_MIN));

/** Seite „Pflege“: Wartungsaufgaben, quittierte Batteriewechsel oder Batterie-Sensoren vorhanden */
const careOn = (h, L, model) => maintVisible(L, h) || !!(model && model.batteries && model.batteries.length);

/** Alle Einträge, die gerade verfügbar sind: { key, title, icon, act, to | path }. Verknüpfungen heißen `link:<Pfad>`.
 *  Alarme stehen zusätzlich als Glocke oben rechts. Reihenfolge wie vorgegeben; sortiert wird nur für die Leiste am Computer. */
function navEntries(h, L, model, isAdmin) {
  const hasEnergy = !!(model && (model.energy || (model.water && (model.water.water || model.water.gas))));
  const pages = NAV.filter(([k]) => (k !== "energie" || hasEnergy) && (k !== "pflege" || careOn(h, L, model)) && (k !== "kalender" || kalOn(h, L)) && (k !== "listen" || lsOn(h, L)) && (k !== "musik" || msOn(h, L)) && (k !== "grundriss" || planOn(L)) && (k !== "automationen" || isAdmin))
    .map(([k, t, i]) => ({ key: k, title: t, icon: i, act: "go", to: k === "overview" ? "" : k }));
  const links = activeLinks(h, L).map((l) => ({ key: `link:${l.path}`, title: l.title, icon: l.icon || "mdi:link", act: "link", path: l.path, link: true }));
  const set = isAdmin ? [{ key: "einstellungen", title: "Einstellungen", icon: "mdi:cog", act: "go", to: "einstellungen", end: true }] : [];
  return [...pages, ...links, ...set];
}

/* ---------- Leiste am Computer: Reihenfolge und Ausblenden (Layout nav_desktop {order, hidden}) ---------- */
const navD = (L) => (L && L.nav_desktop) || {};
/** Einträge einer Gruppe in der gewählten Reihenfolge; nicht Genannte (z. B. neu dazugekommen) bleiben hinter ihrem
 *  Vorgänger aus der Standard-Reihenfolge. */
function sortGroup(list, order) {
  const keys = list.map((e) => e.key), out = (order || []).map(oldKey).filter((k, i, a) => keys.includes(k) && a.indexOf(k) === i);
  keys.forEach((k, i) => {
    if (out.includes(k)) return;
    const prev = keys.slice(0, i).reverse().find((p) => out.includes(p));
    out.splice(prev ? out.indexOf(prev) + 1 : 0, 0, k);
  });
  return out.map((k) => list.find((e) => e.key === k));
}
/** Sortierbare Gruppen der Leiste: Seiten (ohne Übersicht, die immer oben steht) und Schnellzugriff (Verknüpfungen) */
function desktopGroups(entries, L) {
  const order = navD(L).order;
  return {
    pages: sortGroup(entries.filter((e) => !e.link && !e.end && e.key !== "overview"), order),
    links: sortGroup(entries.filter((e) => e.link), order),
  };
}
const navHidden = (L, key) => key !== "overview" && key !== "einstellungen" && (navD(L).hidden || []).map(oldKey).includes(key);

/** Schlüssel der festen Seiten (Handy unten bzw. Wandpanel, key = nav_mobile | nav_wall): gewählte Reihenfolge; was hier nicht verfügbar ist (z. B. Energie ohne
 *  Daten), wird in Leisten-Reihenfolge aufgefüllt. Passen alle Einträge (höchstens einer mehr als feste Plätze), gibt es kein „Mehr“. */
function mobileFixed(entries, L, key = "nav_mobile") {
  const n = navCount(L, key), keys = entries.map((e) => e.key);
  if (keys.length <= n + 1) return keys;
  const out = [];
  for (const k of (((L && L[key]) || {}).pages || []).map(oldKey)) if (keys.includes(k) && !out.includes(k) && out.length < n) out.push(k);
  for (const k of keys) if (out.length < n && !out.includes(k)) out.push(k);
  return out;
}

const attrs = (e) => (e.act === "link" ? `data-act="link" data-path="${esc(e.path)}"` : `data-act="go" data-to="${e.to}"`);

/** Leiste (links bzw. unten) und Blatt „Mehr“. o: { active, isLink(path), badge(key), wall } */
function navHTML(h, L, model, isAdmin, o) {
  const entries = navEntries(h, L, model, isAdmin);
  const fixed = mobileFixed(entries, L, fixKey(o.wall)), more = entries.filter((e) => !fixed.includes(e.key));
  const on = (e) => (e.act === "link" ? o.isLink(e.path) : o.active === e.key);
  const btn = (e) => {
    const i = fixed.indexOf(e.key);
    return `<button class="nav${on(e) ? " active" : ""}${i < 0 ? " nmore" : ""}${navHidden(L, e.key) ? " nhide" : ""}${e.end ? " nend" : ""}" ${i >= 0 ? `style="--o:${i}" ` : ""}${attrs(e)} title="${esc(e.title)}">${icon(e.icon)}${o.badge(e.key)}<span>${esc(e.title)}</span></button>`;
  };
  const G = desktopGroups(entries, L);
  const main = [...entries.filter((e) => e.key === "overview"), ...G.pages].map(btn).join("");
  const links = G.links.map(btn).join("");
  const end = entries.filter((e) => e.end).map(btn).join("");
  const wall = o.wall ? `<button class="nav wallbtn${more.length ? " nmore" : ""}" data-act="saver" title="Bildschirmschoner">${icon("mdi:power-sleep")}<span>Ruhe</span></button>` : "";
  const moreOn = more.some(on);
  const moreBadge = more.filter((e) => e.key !== "alarme").map((e) => o.badge(e.key)).find(Boolean) || "";
  const moreBtn = more.length ? `<button class="nav nmehr${moreOn ? " active" : ""}" data-act="nav-mehr" title="Weitere Seiten" aria-haspopup="true" aria-expanded="false">${icon("mdi:dots-horizontal-circle-outline")}${moreBadge}<span>Mehr</span></button>` : "";
  const tile = (e) => `<button class="mtile${on(e) ? " active" : ""}" ${attrs(e)}>${icon(e.icon)}${o.badge(e.key)}<span>${esc(e.title)}</span></button>`;
  const sheet = more.length ? `<div class="msheet${o.wall ? " wnav" : ""}" data-act="nav-mehr-zu"><div class="mpanel" data-act="noop" role="dialog" aria-label="Weitere Seiten">
      <div class="mgrid">${more.map(tile).join("")}${o.wall ? `<button class="mtile mruhe" data-act="saver">${icon("mdi:power-sleep")}<span>Ruhe</span></button>` : ""}</div></div></div>` : "";
  const linksShown = G.links.some((e) => !navHidden(L, e.key));
  return { rail: `<nav class="rail${fixed.length + (more.length ? 1 : 0) > 6 ? " many" : ""}${o.wall ? " wnav" : ""}">
          <div class="logo">${o.logo}</div>
          ${main}
          ${links ? `<hr${linksShown ? "" : ' class="nhide"'}>${links}` : ""}
          <div class="grow"></div>
          ${wall}${end}${moreBtn}
        </nav>`, sheet };
}

/** Glocke für die Alarme oben rechts (Kopfzeile der Übersicht, sonst schwebend über dem Seitentitel); die Zahl füllt
 *  die Bindung „navbadge“ (neue Warnungen und Alarme, rot bei Alarm). */
const bellHTML = (active, cls = "") => `<button class="hvbell${cls ? ` ${cls}` : ""}${active ? " active" : ""}" data-act="go" data-to="alarme" title="Alarme" aria-label="Alarme">${icon("mdi:bell-outline")}<i class="nbadge" data-u="navbadge"></i></button>`;

/** Sprünge im Kopf der Klima-Seite: Heizung (Solarthermie) und Lüftung (CW300) */
const CLIM_JUMPS = ["solarthermie", "lueftung-cw300"];
/** Knöpfe im Kopf einer Fachseite zu den festen Sprüngen (Solar, Heizung, Kameras, Lüftung), wenn deren Panel da ist;
 *  segs = Panel-Pfade, z. B. ["solarthermie", "lueftung-cw300"]. In der Leiste stehen sie zusätzlich als Schnellzugriff. */
function jumpBtnsHTML(h, L, segs) {
  return activeLinks(h, L).filter((l) => segs.includes(linkSeg(l.path)))
    .map((l) => `<button class="pbtn" data-act="link" data-path="${esc(l.path)}">${icon(l.icon || "mdi:link")}${esc(l.title)}</button>`).join("");
}

/** Blatt „Mehr“ öffnen/schließen (ohne Neuaufbau). */
function navSheet(root, open) {
  const s = root.querySelector(".msheet"), b = root.querySelector(".nmehr");
  if (!s) return;
  const o = open === undefined ? !s.classList.contains("open") : open;
  s.classList.toggle("open", o);
  if (b) b.setAttribute("aria-expanded", String(o));
}

/* ---------- Einstellungen: Abschnitte „Navigation auf dem Handy“ und „Navigation am Wandpanel“ ---------- */
function navSettingsHTML(p, D, wall = false) {
  const key = fixKey(wall), entries = navEntries(p._hass, D, p._model, true), n = navCount(D, key);
  const fixed = mobileFixed(entries, { ...D, [key]: { ...(D[key] || {}), count: n } }, key);
  const slots = Array.from({ length: Math.min(n, entries.length) }, (_, i) => {
    const cur = fixed[i] || "";
    return `<div class="srow"><span class="lbl">Platz ${i + 1}</span><select class="inp" data-navm="${i}"${wall ? ' data-wall="1"' : ""}>${entries.map((e) => `<option value="${esc(e.key)}" ${cur === e.key ? "selected" : ""}>${esc(e.title)}</option>`).join("")}</select></div>`;
  }).join("");
  const head = wall
    ? `${icon("mdi:tablet")}Navigation am Wandpanel</h2>
    <div class="srow"><span class="lbl">Feste Seiten<small>gilt für alle Geräte im Wandpanel-Modus · links, im Hochformat unten · alle übrigen Seiten öffnet „Mehr“, „Ruhe“ bleibt immer sichtbar</small></span>`
    : `${icon("mdi:cellphone")}Navigation auf dem Handy</h2>
    <div class="srow"><span class="lbl">Feste Seiten unten<small>alle übrigen Seiten öffnet „Mehr“; die Leiste am Computer stellt „Navigation am Computer“ ein, Wandpanels „Navigation am Wandpanel“</small></span>`;
  return `<div class="set glass"><h2>${head}<select class="inp s" data-navm="count"${wall ? ' data-wall="1"' : ""}>${Array.from({ length: N_MAX - N_MIN + 1 }, (_, i) => N_MIN + i).map((k) => `<option value="${k}" ${k === n ? "selected" : ""}>${k}</option>`).join("")}</select></div>
    ${slots}</div>`;
}

/** Auswahl im Abschnitt übernehmen: Anzahl ändern oder Platz belegen (schon belegte Seite tauscht den Platz). */
function navSet(p, D, slot, value, wall = false) {
  const key = fixKey(wall), entries = navEntries(p._hass, D, p._model, true);
  const N = D[key] = { ...(D[key] || {}) };
  if (slot === "count") N.count = Math.max(N_MIN, Math.min(N_MAX, Number(value) || N_MIN));
  N.count = navCount(D, key);
  const cur = mobileFixed(entries, D, key).slice(0, N.count);
  if (slot !== "count") {
    const i = Number(slot), j = cur.indexOf(value);
    if (j >= 0) cur[j] = cur[i];
    cur[i] = value;
  }
  N.pages = cur.filter(Boolean);
}

const navSummary = (D) => `${navCount(D)} feste Seiten`;

/* ---------- Einstellungen: Abschnitt „Navigation am Computer“ ---------- */
function navDesktopHTML(p, D) {
  const G = desktopGroups(navEntries(p._hass, D, p._model, true), D);
  const rows = (list) => list.map((e, i) => {
    const off = navHidden(D, e.key);
    return `<div class="srow navd${off ? " off" : ""}"><span class="lbl">${icon(e.icon)}${esc(e.title)}${off ? "<small>ausgeblendet</small>" : ""}</span>
      <button class="pbtn sm" data-act="s-navd-move-up" data-k="${esc(e.key)}" title="Nach oben" ${i ? "" : "disabled"}>${icon("mdi:arrow-up")}</button>
      <button class="pbtn sm" data-act="s-navd-move-down" data-k="${esc(e.key)}" title="Nach unten" ${i < list.length - 1 ? "" : "disabled"}>${icon("mdi:arrow-down")}</button>
      <button class="pbtn sm" data-act="s-navd-hide" data-k="${esc(e.key)}" title="${off ? "Einblenden" : "Ausblenden"}" aria-pressed="${!off}">${icon(off ? "mdi:eye-off-outline" : "mdi:eye-outline")}</button></div>`;
  }).join("");
  return `<div class="set glass"><h2>${icon("mdi:monitor")}Navigation am Computer</h2>
    <div class="srow"><span class="lbl">Leiste links<small>Reihenfolge mit den Pfeilen, Auge blendet aus · Übersicht steht immer oben, Einstellungen unten · auf dem Handy gilt „Navigation auf dem Handy“</small></span>
      <button class="pbtn sm" data-act="s-navd-reset" ${(D.nav_desktop.order || []).length || (D.nav_desktop.hidden || []).length ? "" : "disabled"}>${icon("mdi:restore")}Standard</button></div>
    ${rows(G.pages)}
    ${G.links.length ? `<div class="srow"><span class="lbl"><b>Schnellzugriff</b><small>Sprünge zu Solar, Heizung, Kameras, Lüftung und eigene Verknüpfungen</small></span></div>${rows(G.links)}` : ""}</div>`;
}

/** Knöpfe im Abschnitt: verschieben (innerhalb der Gruppe), aus-/einblenden, Standard. Gibt true zurück, wenn behandelt. */
function navDesktopAction(p, D, act, k) {
  const N = D.nav_desktop = { order: [], hidden: [], ...(D.nav_desktop || {}) };
  if (act === "s-navd-reset") { N.order = []; N.hidden = []; return true; }
  if (act === "s-navd-hide") {
    const h = (N.hidden || []).map(oldKey);
    N.hidden = h.includes(k) ? h.filter((x) => x !== k) : [...h, k];
    return true;
  }
  if (act.startsWith("s-navd-move")) {
    const G = desktopGroups(navEntries(p._hass, D, p._model, true), D);
    const grp = G.pages.some((e) => e.key === k) ? G.pages : G.links, keys = grp.map((e) => e.key);
    const i = keys.indexOf(k), j = i + (act === "s-navd-move-up" ? -1 : 1);
    if (i < 0 || j < 0 || j >= keys.length) return true;
    [keys[i], keys[j]] = [keys[j], keys[i]];
    const other = (grp === G.pages ? G.links : G.pages).map((e) => e.key);
    N.order = grp === G.pages ? [...keys, ...other] : [...other, ...keys];
    return true;
  }
  return false;
}

export { bellHTML, CLIM_JUMPS, desktopGroups, jumpBtnsHTML, mobileFixed, navDesktopAction, navDesktopHTML, navCount, navEntries, navHTML, navSet, navSettingsHTML, navSheet, navSummary, OLD_VIEWS };
