/* Haus Visualisierung – Einkaufsliste und Pinnwand aus den To-do-Listen von Home Assistant (todo.*), z. B. der
 * Einkaufsliste von Home Assistant, „Lokale To-do-Liste“, Bring!, Todoist oder Google Tasks.
 * Je Liste eine Art (Einstellungen `listen.lists`): „shop“ Einkauf (abhaken, „Zuletzt gekauft“ als Vorschläge),
 * „board“ Pinnwand (Einträge als Zettel, × entfernt), „list“ Liste zum Abhaken, „-“ nicht zeigen. Ohne Einstellung
 * zählen Listen mit „Einkauf“/„Shopping“ im Namen als Einkauf, „Pinnwand“/„Notizen“ als Pinnwand, alle übrigen als Liste.
 * Zu sehen auf der Seite „Listen“, in der Karte „Einkauf“ auf der Übersicht, als „Einkauf 3“ in der Kopfzeile und im
 * Bildschirmschoner. Die Einträge kommen per Abo (todo/item/subscribe) live aus Home Assistant; geändert wird über die
 * Dienste todo.add_item, todo.update_item, todo.remove_item und todo.remove_completed_items. */

import { entName, esc, icon, setHidden, setHtml, setText } from "./grundlagen.js";
import { defCss, useCss } from "./stile.js";

const SHOP_RE = /einkauf|shopping|grocer|besorg|supermarkt|bring/i;
const BOARD_RE = /pinnwand|notiz|notes|board|zettel|merkzettel/i;
/* Fähigkeiten einer To-do-Liste (supported_features) */
const F_CREATE = 1, F_DELETE = 2, F_UPDATE = 4;
const KINDS = [["shop", "Einkauf", "mdi:cart-outline"], ["board", "Pinnwand", "mdi:pin-outline"], ["list", "Liste", "mdi:format-list-checks"]];
const KIND_ICON = Object.fromEntries(KINDS.map(([k, , i]) => [k, i]));
/* Farben der Zettel (hell, dunkle Schrift) */
const NOTE = ["#ffe58a", "#ffc2d1", "#b5dcff", "#c3efb8", "#ffd6a8", "#dccbff"];
const SUG_MAX = 14;   // Vorschläge „Zuletzt gekauft“
const CARD_MAX = 6;   // Einträge in der Karte auf der Übersicht

const STIL = defCss("listen", `
.lsgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px;align-items:start}
.lscard{padding:12px 14px 14px;display:flex;flex-direction:column;gap:10px;min-width:0}
.lscard.board{grid-column:1/-1}
.lshd{display:flex;align-items:center;gap:8px;min-height:26px}
.lshd>ha-icon{--mdc-icon-size:20px;color:var(--hv-dim)}
.lshd b{font-size:15px;font-weight:600}
.lshd small{font-size:12.5px;color:var(--hv-dim)}
.lshd .sp{flex:1}
.lsadd{display:flex;gap:8px}
.lsadd .inp{flex:1;font-size:15px;padding:11px 12px}
.lsadd .pbtn{padding:9px 13px}
.lsitems{display:flex;flex-direction:column;gap:4px}
.lsit{display:flex;align-items:center;gap:10px;width:100%;padding:9px 10px;border:0;border-radius:12px;background:var(--hv-surface-2);color:var(--hv-text);font:inherit;font-size:15px;text-align:left;cursor:pointer;min-height:44px}
.lsit ha-icon{--mdc-icon-size:22px;color:var(--hv-dim);flex:none}
.lsit .lstx{flex:1;min-width:0;overflow-wrap:anywhere}
.lsit small{display:block;font-size:12px;color:var(--hv-dim)}
.lsit.done .lstx{text-decoration:line-through;color:var(--hv-dim)}
.lsit.done ha-icon{color:var(--hv-ok)}
.lsit.due small{color:var(--hv-warm)}
.lsit[disabled]{cursor:default}
.lssub{font-size:12px;color:var(--hv-dim);margin:4px 2px 0}
.lssugs{display:flex;flex-wrap:wrap;gap:6px}
.lssug{display:inline-flex;align-items:center;gap:4px;padding:6px 11px 6px 8px;border-radius:999px;border:1px solid var(--hv-line);background:none;color:var(--hv-text);font:inherit;font-size:13px;cursor:pointer}
.lssug ha-icon{--mdc-icon-size:16px;color:var(--hv-dim)}
.lsnone{color:var(--hv-faint);font-size:13px;padding:4px 2px}
.lsfoot{display:flex;justify-content:flex-end}
.lsnotes{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:12px}
.lsnote{position:relative;padding:14px 34px 16px 14px;border-radius:4px 4px 14px 4px;background:var(--nc);color:#2b2b2b;font-size:15px;line-height:1.35;min-height:84px;box-shadow:0 6px 16px rgba(0,0,0,.35);overflow-wrap:anywhere;transform:rotate(var(--nr))}
.lsnote b{display:block;font-weight:600}
.lsnote p{margin:6px 0 0;font-size:13.5px;white-space:pre-line}
.lsnote small{display:block;margin-top:8px;font-size:12px;color:rgba(0,0,0,.55)}
.lsnote .lsx{position:absolute;top:4px;right:4px;width:30px;height:30px;display:flex;align-items:center;justify-content:center;border:0;border-radius:50%;background:none;color:rgba(0,0,0,.5);cursor:pointer}
.lsnote .lsx ha-icon{--mdc-icon-size:18px}
.lsov[hidden],.lshead[hidden]{display:none}
.lsov{padding:10px 12px 12px;margin-bottom:12px;display:flex;flex-direction:column;gap:6px}
.lsov.side{margin-bottom:0;border-radius:16px}
.lsov .lshd{cursor:pointer}
.lsov .lsit{padding:6px 8px;min-height:36px;font-size:14px}
.lsov .lsit ha-icon{--mdc-icon-size:20px}
.lsmore{font-size:12.5px;color:var(--hv-dim);padding:0 4px}
.lshead{display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:999px;border:0;color:var(--hv-text);font:inherit;font-size:13px;cursor:pointer}
.lshead ha-icon{--mdc-icon-size:18px;color:var(--hv-accent)}
.narrow .lshead .lshl{display:none}
.narrow .lsgrid{grid-template-columns:minmax(0,1fr)}
.narrow .lsnotes{grid-template-columns:repeat(auto-fill,minmax(140px,1fr))}
`);

/* ---------- Listen und ihre Art ---------- */
function listKind(h, L, eid) {
  const set = (((L && L.listen) || {}).lists || {})[eid];
  if (set === "shop" || set === "board" || set === "list" || set === "-") return set;
  const name = `${entName(h, eid)} ${eid}`;
  return SHOP_RE.test(name) ? "shop" : BOARD_RE.test(name) ? "board" : "list";
}
const lsEnabled = (L) => ((L && L.listen) || {}).enabled !== false;
/** Gezeigte Listen in fester Reihenfolge (Einkauf, Listen, Pinnwand; je nach Name): [{ eid, kind, name }] */
function lsLists(h, L) {
  if (!lsEnabled(L)) return [];
  const order = { shop: 0, list: 1, board: 2 };
  return Object.keys(h.states).filter((e) => e.startsWith("todo.") && h.states[e].state !== "unavailable")
    .map((eid) => ({ eid, kind: listKind(h, L, eid), name: entName(h, eid) }))
    .filter((l) => l.kind !== "-")
    .sort((a, b) => order[a.kind] - order[b.kind] || a.name.localeCompare(b.name, "de"));
}
const shopList = (h, L) => lsLists(h, L).find((l) => l.kind === "shop") || null;
/** Seite im Menü: eingeschaltet und mindestens eine Liste */
const lsOn = (h, L) => ((L && L.listen) || {}).page !== false && lsLists(h, L).length > 0;
const feat = (h, eid, f) => !!(Number(((h.states[eid] || {}).attributes || {}).supported_features) & f);
/** offene Einträge laut Zustand der Entität (Home Assistant zählt sie) */
const openCount = (h, eid) => { const n = Number((h.states[eid] || {}).state); return Number.isFinite(n) ? n : 0; };

/* ---------- Einträge per Abo ---------- */
const SUBS = new Map();     // eid → { items: [] | null, unsub, poll, key }
const LISTENERS = new Set();
const notify = () => LISTENERS.forEach((fn) => { try { fn(); } catch (err) { console.warn(err); } });
const lsListen = (fn) => LISTENERS.add(fn);
const lsUnlisten = (fn) => LISTENERS.delete(fn);

function fetchList(h, eid, s) {
  if (typeof h.callWS !== "function") return;
  Promise.resolve().then(() => h.callWS({ type: "todo/item/list", entity_id: eid }))
    .then((r) => { s.items = (r && r.items) || []; }).catch(() => { s.items = s.items || []; }).finally(notify);
}

/** Einträge einer Liste (null, solange sie laden). Startet beim ersten Aufruf das Abo; ohne Abo wird bei jeder
 *  Änderung der Entität neu gelesen. */
function lsItems(h, eid) {
  let s = SUBS.get(eid);
  if (!s) {
    s = { items: null, unsub: null, poll: false, key: "" };
    SUBS.set(eid, s);
    const conn = h.connection;
    if (conn && typeof conn.subscribeMessage === "function") {
      Promise.resolve().then(() => conn.subscribeMessage((msg) => { s.items = (msg && msg.items) || []; notify(); }, { type: "todo/item/subscribe", entity_id: eid }))
        .then((u) => { s.unsub = u; }).catch(() => { s.poll = true; fetchList(h, eid, s); });
    } else { s.poll = true; }
  }
  if (s.poll) {
    const st = h.states[eid], key = st ? `${st.state}|${st.last_updated || st.last_changed || ""}` : "";
    if (key !== s.key) { s.key = key; fetchList(h, eid, s); }
  }
  return s.items;
}
/** Abos beenden (Panel geschlossen) */
function lsStop() {
  for (const s of SUBS.values()) if (typeof s.unsub === "function") { try { s.unsub(); } catch (err) { /* egal */ } }
  SUBS.clear();
}
/** Nach eigener Änderung ohne Abo sofort neu lesen */
function lsRefresh(h, eid) { const s = SUBS.get(eid); if (s && s.poll) fetchList(h, eid, s); }

const openOf = (items) => (items || []).filter((i) => i.status !== "completed");
const doneOf = (items) => (items || []).filter((i) => i.status === "completed");

/* ---------- Darstellung ---------- */
function dueText(due) {
  if (!due) return { t: "", late: false };
  const d = new Date(String(due).length <= 10 ? `${due}T23:59:59` : due);
  if (Number.isNaN(d.getTime())) return { t: "", late: false };
  const day = new Date(d); day.setHours(0, 0, 0, 0);
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const diff = Math.round((day - today) / 86400000);
  const time = String(due).length > 10 ? ` ${d.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" })}` : "";
  const word = diff === 0 ? "heute" : diff === 1 ? "morgen" : diff === -1 ? "gestern" : d.toLocaleDateString("de-DE", { day: "numeric", month: "numeric" });
  return { t: `fällig ${word}${time}`, late: d.getTime() < Date.now() };
}

function itemHTML(h, eid, it, small = false) {
  const done = it.status === "completed", can = feat(h, eid, F_UPDATE), due = dueText(it.due);
  const sub = [!small && it.description ? it.description : "", due.t].filter(Boolean).map(esc).join(" · ");
  const label = `${done ? "Wieder öffnen" : "Abhaken"}: ${it.summary}`;
  return `<button class="lsit${done ? " done" : ""}${due.late && !done ? " due" : ""}" data-act="${done ? "ls-undo" : "ls-done"}" data-eid="${esc(eid)}" data-uid="${esc(it.uid)}" aria-label="${esc(label)}"${can ? "" : " disabled"}>
    ${icon(done ? "mdi:check-circle" : "mdi:checkbox-blank-circle-outline")}<span class="lstx">${esc(it.summary)}${sub ? `<small>${sub}</small>` : ""}</span></button>`;
}

/** Vorschläge „Zuletzt gekauft“: erledigte Einträge, je Name einmal */
function suggestions(items) {
  const seen = new Set(), out = [];
  for (const it of doneOf(items).reverse()) {
    const k = String(it.summary || "").trim().toLowerCase();
    if (!k || seen.has(k)) continue;
    seen.add(k); out.push(it);
    if (out.length >= SUG_MAX) break;
  }
  return out;
}

function bodyHTML(h, l, items) {
  if (items === null) return `<span class="lsnone">${icon("mdi:loading", "spin")} Lade …</span>`;
  const open = openOf(items), done = doneOf(items), del = feat(h, l.eid, F_DELETE);
  const clear = done.length && del ? `<div class="lsfoot"><button class="pbtn sm" data-act="ls-clear" data-eid="${esc(l.eid)}">${icon("mdi:broom")}Erledigte entfernen</button></div>` : "";
  if (l.kind === "board") {
    if (!open.length) return '<span class="lsnone">Keine Zettel. Oben etwas anpinnen.</span>';
    return `<div class="lsnotes">${open.map((it, i) => {
      const due = dueText(it.due);
      const x = del ? `<button class="lsx" data-act="ls-del" data-confirm="always" data-eid="${esc(l.eid)}" data-uid="${esc(it.uid)}" data-text="${esc(it.summary)}" aria-label="Zettel entfernen: ${esc(it.summary)}">${icon("mdi:close")}</button>` : "";
      return `<div class="lsnote" style="--nc:${NOTE[i % NOTE.length]};--nr:${[-1.2, .8, -.4, 1.1, -.9, .5][i % 6]}deg"><b>${esc(it.summary)}</b>${it.description ? `<p>${esc(it.description)}</p>` : ""}${due.t ? `<small>${esc(due.t)}</small>` : ""}${x}</div>`;
    }).join("")}</div>${clear}`;
  }
  const list = open.length ? `<div class="lsitems">${open.map((it) => itemHTML(h, l.eid, it)).join("")}</div>`
    : `<span class="lsnone">${l.kind === "shop" ? "Nichts zu kaufen." : "Alles erledigt."}</span>`;
  if (l.kind === "shop") {
    const sug = feat(h, l.eid, F_UPDATE) ? suggestions(items) : [];
    const sugHTML = sug.length ? `<div class="lssub">Zuletzt gekauft – antippen, um es wieder auf die Liste zu setzen</div>
      <div class="lssugs">${sug.map((it) => `<button class="lssug" data-act="ls-undo" data-eid="${esc(l.eid)}" data-uid="${esc(it.uid)}">${icon("mdi:plus")}${esc(it.summary)}</button>`).join("")}</div>` : "";
    return `${list}${sugHTML}${clear}`;
  }
  const doneHTML = done.length ? `<div class="lssub">Erledigt</div><div class="lsitems">${done.slice(-8).reverse().map((it) => itemHTML(h, l.eid, it)).join("")}</div>` : "";
  return `${list}${doneHTML}${clear}`;
}

function countText(l, items) {
  if (items === null) return "";
  const n = openOf(items).length;
  if (l.kind === "board") return n ? `${n} ${n === 1 ? "Zettel" : "Zettel"}` : "";
  return n ? `${n} offen` : "";
}

function addHTML(h, l) {
  if (!feat(h, l.eid, F_CREATE)) return "";
  const ph = l.kind === "shop" ? "Was fehlt? z. B. Milch" : l.kind === "board" ? "Neuer Zettel, z. B. Paket bei Nachbarn" : "Neue Aufgabe";
  return `<div class="lsadd"><input class="inp" type="text" maxlength="255" enterkeyhint="done" autocomplete="off" data-ls-in="${esc(l.eid)}" placeholder="${esc(ph)}" aria-label="${esc(`Zu ${l.name} hinzufügen`)}">
    <button class="pbtn" data-act="ls-add" data-eid="${esc(l.eid)}" aria-label="Hinzufügen">${icon(l.kind === "board" ? "mdi:pin" : "mdi:plus")}</button></div>`;
}

/* ---------- Seite „Listen“ ---------- */
/** oben = { liste, brett }: Liste und Pinnwand, die im 3D-Haus schon über der Seite stehen (design-alltag.js);
 *  sonst { tabs }: Umschalter zum Essensplan (essen.js) */
function lsPageHTML(p, oben = {}) {
  useCss(STIL);
  const h = p._hass, L = p._layout, isAdmin = !!(h.user && h.user.is_admin);
  const edit = isAdmin ? `<button class="pbtn" data-act="go" data-to="einstellungen/einkauf-und-pinnwand" title="Listen wählen">${icon("mdi:pencil")}Listen wählen</button>` : "";
  const lists = lsLists(h, L);
  if (!lists.length) return `<div class="ptitle"><h1>Listen</h1><span class="sp"></span>${edit}</div>
    <div class="glass empty">${icon("mdi:format-list-checks")}Keine To-do-Liste gefunden.<br><small>In Home Assistant unter Einstellungen → Geräte &amp; Dienste z. B. die Integration „Einkaufsliste“ oder „Lokale To-do-Liste“ (für die Pinnwand) hinzufügen.</small></div>`;
  const cards = lists.filter((l) => l.eid !== oben.liste).map((l) => `<section class="glass lscard ${l.kind}"${l.eid === oben.brett ? " data-oben" : ""} data-u="lslist" data-eid="${esc(l.eid)}" data-kind="${l.kind}">
      <div class="lshd">${icon(KIND_ICON[l.kind])}<b>${esc(l.name)}</b><small class="lsn"></small></div>
      ${addHTML(h, l)}<div class="lsbody"></div></section>`).join("");
  return `<div class="ptitle"><h1>Listen</h1><span class="sp"></span>${oben.tabs || ""}${edit}</div><div class="lsgrid">${cards}</div>`;
}

function updateList(el, ctx) {
  useCss(STIL);
  const h = ctx._hass, l = lsLists(h, ctx._layout).find((x) => x.eid === el.dataset.eid);
  if (!l) return;
  const items = lsItems(h, l.eid);
  setText(el, ".lsn", countText(l, items));
  setHtml(el.querySelector(".lsbody"), bodyHTML(h, l, items));
}

/* ---------- Karte „Einkauf“ auf der Übersicht ---------- */
function lsCardHTML(h, L, variant = "") {
  if (((L && L.listen) || {}).card === false) return "";
  const l = shopList(h, L);
  if (!l) return "";
  useCss(STIL);
  return `<div class="glass lsov${variant ? ` ${variant}` : ""}" data-u="lscard" data-eid="${esc(l.eid)}" hidden>
    <div class="lshd" data-act="go" data-to="listen" role="link" tabindex="0" title="Zur Seite Listen">${icon("mdi:cart-outline")}<b>${esc(l.name)}</b><span class="sp"></span><small class="lsn"></small>${icon("mdi:chevron-right")}</div>
    <div class="lsbody"></div></div>`;
}
function updateCard(el, ctx) {
  const h = ctx._hass, eid = el.dataset.eid, items = lsItems(h, eid), open = openOf(items);
  // leer: Karte ausblenden, damit die Übersicht schlank bleibt
  setHidden(el, !open.length);
  if (!open.length) return;
  setText(el, ".lsn", `${open.length} offen`);
  const more = open.length - CARD_MAX;
  setHtml(el.querySelector(".lsbody"), `<div class="lsitems">${open.slice(0, CARD_MAX).map((it) => itemHTML(h, eid, it, true)).join("")}</div>${more > 0 ? `<span class="lsmore">+${more} weitere</span>` : ""}`);
}

/* ---------- Kopfzeile ---------- */
function lsHeadHTML(h, L) {
  if (((L && L.listen) || {}).header === false) return "";
  const l = shopList(h, L);
  if (!l) return "";
  useCss(STIL);
  return `<button class="lshead glass" data-u="lshead" data-eid="${esc(l.eid)}" data-act="go" data-to="listen" hidden>${icon("mdi:cart-outline")}<span class="lshl">Einkauf</span><b class="lshn"></b></button>`;
}
function updateHead(el, ctx) {
  const n = openCount(ctx._hass, el.dataset.eid);
  setHidden(el, !n);
  setText(el, ".lshn", String(n));
  const t = `Einkaufsliste: ${n} offen`;
  if (el.title !== t) el.title = t;
}

/* ---------- Bildschirmschoner ---------- */
/** „Einkauf: Milch, Brot +3“ (ohne geladene Einträge nur die Anzahl) */
function saverListHTML(h, L) {
  if (((L && L.listen) || {}).saver === false) return "";
  const l = shopList(h, L);
  if (!l) return "";
  const items = lsItems(h, l.eid), open = openOf(items), n = items ? open.length : openCount(h, l.eid);
  if (!n) return "";
  const names = open.slice(0, 3).map((i) => i.summary), more = n - names.length;
  const txt = names.length ? `${names.join(", ")}${more > 0 ? ` +${more}` : ""}` : `${n} offen`;
  return `<span>${icon("mdi:cart-outline")}${esc(`${l.name}: ${txt}`)}</span>`;
}

/* ---------- Aktionen ---------- */
const findItem = (h, eid, uid) => (lsItems(h, eid) || []).find((i) => i.uid === uid);

async function lsAction(p, act, t) {
  const h = p._hass, eid = t.dataset.eid;
  if (!eid || !h.states[eid]) return;
  const call = async (svc, data, ok) => {
    try { await h.callService("todo", svc, { entity_id: eid, ...data }); if (ok) p._toast(ok); } catch (err) { p._toast(`Nicht gespeichert: ${err && err.message ? err.message : err}`); }
    lsRefresh(h, eid);
  };
  if (act === "ls-add") {
    const inp = (t.closest(".lsadd") || p.shadowRoot).querySelector(`[data-ls-in="${CSS.escape(eid)}"]`);
    const text = String((inp && inp.value) || "").trim().slice(0, 255);
    if (!text) { if (inp) inp.focus(); return; }
    const items = lsItems(h, eid) || [], k = text.toLowerCase();
    if (listKind(h, p._layout, eid) !== "board") {
      if (openOf(items).some((i) => String(i.summary).trim().toLowerCase() === k)) { p._toast("Steht schon auf der Liste"); if (inp) inp.value = ""; return; }
      // schon einmal gekauft: denselben Eintrag wieder öffnen statt doppelt anzulegen
      const old = doneOf(items).find((i) => String(i.summary).trim().toLowerCase() === k);
      if (old && feat(h, eid, F_UPDATE)) { if (inp) inp.value = ""; await call("update_item", { item: old.uid, status: "needs_action" }); return; }
    }
    if (inp) inp.value = "";
    await call("add_item", { item: text });
    if (inp && inp.isConnected) inp.focus();
    return;
  }
  const uid = t.dataset.uid;
  if (!uid) return;
  if (act === "ls-done" || act === "ls-undo") {
    // sofort sichtbar abhaken, das Abo bestätigt
    const it = findItem(h, eid, uid);
    if (it) { it.status = act === "ls-done" ? "completed" : "needs_action"; notify(); }
    await call("update_item", { item: uid, status: act === "ls-done" ? "completed" : "needs_action" });
  } else if (act === "ls-del") await call("remove_item", { item: uid }, "Zettel entfernt");
}
async function lsClear(p, t) {
  const h = p._hass, eid = t.dataset.eid;
  if (!eid) return;
  try { await h.callService("todo", "remove_completed_items", { entity_id: eid }); p._toast("Erledigte entfernt"); } catch (err) { p._toast(`Nicht entfernt: ${err && err.message ? err.message : err}`); }
  lsRefresh(h, eid);
}

const lsWatch = (el) => [el.dataset.eid];

export { addHTML, doneOf, dueText, KINDS, listKind, lsAction, lsCardHTML, lsClear, lsHeadHTML, lsItems, lsListen, lsLists, lsOn, lsPageHTML, lsStop, lsUnlisten, lsWatch, NOTE, openOf, saverListHTML, shopList, updateCard, updateHead, updateList };
