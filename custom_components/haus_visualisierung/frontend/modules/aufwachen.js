/* Haus Visualisierung – Sanft aufwachen: nächste Weckzeit auf der Raumseite und (ab 14 Stunden vorher) auf der Übersicht,
 * „Bin wach“ und „Noch 10 Minuten“ während des Weckens, Abschnitt in den Einstellungen. Geplant und geschaltet wird im
 * Backend (aufwachen.py); hier nur Anzeige aus dem Schnappschuss des Alarmmanagers (`wecken`) und der Befehl `wecken`. */

import { entName, esc, icon, setHidden, setHtml } from "./grundlagen.js";
import { DOMAIN } from "./version.js";
import { ALARMS } from "./warnungen.js";
import { msFavs, msMusic } from "./musik.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("aufwachen", `
.wkk{padding:10px 14px;margin-bottom:12px;display:grid;gap:10px}
.cside .wkk,.dzhe .wkk{margin-bottom:0}
.app .wkk[hidden],.dnraum~.dzrest .wkk{display:none}
.wkr{display:flex;align-items:center;gap:8px 12px;flex-wrap:wrap}
.wkt{flex:1 1 200px;min-width:0;display:flex;align-items:center;gap:12px}
.wkt>ha-icon{--mdc-icon-size:24px;color:var(--hv-warm);flex:none}
.wkt b{font-weight:600}.wkt small{display:block;font-size:13px;color:var(--hv-dim)}
.wkb{display:flex;gap:8px;flex-wrap:wrap}
.wkf{display:flex;align-items:flex-end;gap:8px 10px;flex-wrap:wrap}
.wkf label{display:grid;gap:4px;font-size:12px;color:var(--hv-dim)}.wkf .inp{margin:0}
/* Während des Weckens steht die Karte der Übersicht immer im Blick */
.app .wkk.lauf:not([data-area]){position:fixed;left:50%;bottom:28px;transform:translateX(-50%);z-index:19;width:min(560px,calc(100vw - 24px));margin:0;background:rgba(20,24,34,.97)!important;border-radius:22px;box-shadow:0 10px 30px rgba(0,0,0,.45)}
.app.narrow .wkk.lauf:not([data-area]){bottom:calc(98px + env(safe-area-inset-bottom))}
.wkk.lauf .wkb .pbtn{min-height:48px;padding:0 18px;font-size:15px}
.wkraum{border:1px solid var(--hv-line);border-radius:12px;padding:6px 12px;margin:8px 0}
.wkkopf{display:flex;align-items:center;gap:10px;font-weight:600;padding:4px 0}.wkkopf .sp{flex:1}
.wkwoche{display:flex;flex-wrap:wrap;gap:8px;margin:6px 0}
.wktag{display:flex;align-items:center;gap:6px}.wktag .altab{min-width:46px;justify-content:center}.wktag.aus .inp{opacity:.45}
.wkents{display:flex;flex-wrap:wrap;gap:6px}
`);

const DAYS = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"];
const VORHER_MS = 14 * 3600000;
const MODUS = { abwesend: "Abwesend", urlaub: "Urlaub" };
/** Vorgaben je Raum, wie ROOM in aufwachen.py */
const RAUM = { on: true, week: DAYS.map((_, d) => ({ on: d < 5, time: "06:30" })), holiday: true, cal: "", lead: 60,
  light: true, light_min: 30, light_to: 60, cover: true, cover_min: 15, cover_to: 100, sun: true,
  music: true, player: "", fav: {}, vol_from: 5, vol_to: 20, vol_min: 5, off: [] };

const snap = () => (ALARMS && ALARMS.wecken) || {};
const pad = (n) => String(n).padStart(2, "0");
const uhr = (ts) => { const d = new Date(ts * 1000); return `${pad(d.getHours())}:${pad(d.getMinutes())}`; };
const isoTag = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
function tag(d) {
  const a = new Date(d), n = new Date(); a.setHours(0, 0, 0, 0); n.setHours(0, 0, 0, 0);
  const k = Math.round((a - n) / 86400000);
  return k === 0 ? "heute" : k === 1 ? "morgen" : DAYS[(a.getDay() + 6) % 7];
}
const raumName = (p, id) => { const a = p._model.areas.get(id); return a ? a.name : id; };

/* ---------- Karte ---------- */
/** Karte einer Raumseite (area) oder der Übersicht (ohne area: alle Räume); leer, solange nichts eingerichtet ist */
function weckCardHTML(p, area = "") {
  const rooms = ((p._layout.wecken || {}).rooms) || {};
  if (area ? !(rooms[area] && rooms[area].on) : !Object.values(rooms).some((r) => r.on)) return "";
  useCss(STIL);
  return `<section class="glass wkk" data-u="weck" data-neu="alarme takt"${area ? ` data-area="${esc(area)}"` : ""} aria-label="Aufwachen" hidden></section>`;
}
const knopf = (act, id, ic, t, cls = "sm") => `<button class="pbtn ${cls}" data-act="${act}" data-id="${esc(id)}">${icon(ic)}${t}</button>`;
function laufHTML(p, id, R) {
  const wach = Date.now() >= R.at * 1000 - 15000;
  return `<div class="wkr"><span class="wkt">${icon("mdi:weather-sunset-up")}<span><b>${wach ? "Guten Morgen" : "Es wird langsam hell"}</b><small>${esc(raumName(p, id))} · ${R.snooze ? `noch mal um ${uhr(R.at)}` : wach ? `geweckt um ${uhr(R.at)}` : `Wecken um ${uhr(R.at)}`} Uhr</small></span></span>
    <span class="wkb">${knopf("wk-snooze", id, "mdi:alarm-snooze", "Noch 10 Minuten", "")}${knopf("wk-wach", id, "mdi:check", "Bin wach", "primary")}</span></div>`;
}
function planHTML(p, id, S, raum) {
  const N = S.next, sub = raum ? [] : [raumName(p, id)];
  if (N && N.src === "kalender") sub.push(`vor „${N.title}“`);
  if (N && N.src === "einmal") sub.push("einmalig geändert");
  if ((S.skip || []).length) sub.push(`${S.skip.map((d) => tag(`${d}T00:00:00`)).join(", ")} ausgelassen`);
  if (S.away) sub.push(`pausiert bei „${MODUS[S.away]}“`);
  return `<div class="wkr"><span class="wkt">${icon("mdi:alarm")}<span><b>${N ? `Wecken ${tag(N.at * 1000)} um ${uhr(N.at)} Uhr` : "Keine Weckzeit geplant"}</b>${sub.length ? `<small>${esc(sub.join(" · "))}</small>` : ""}</span></span>
    <span class="wkb">${knopf("wk-auf", id, "mdi:pencil-outline", N ? "Ändern" : "Stellen")}${N ? knopf("wk-skip", id, "mdi:alarm-off", "Auslassen") : ""}${S.once || (S.skip || []).length ? knopf("wk-reset", id, "mdi:undo", "Zurücknehmen") : ""}</span></div>`;
}
function formHTML(id, S) {
  const at = S.next ? new Date(S.next.at * 1000) : null, now = new Date(), days = [];
  for (let i = 0; i < 7; i++) { const d = new Date(now); d.setDate(now.getDate() + i); days.push([isoTag(d), i === 0 ? "Heute" : i === 1 ? "Morgen" : DAYS[(d.getDay() + 6) % 7]]); }
  const cur = at ? isoTag(at) : days[1][0];
  return `<div class="wkf"><label>Tag<select class="inp" data-wk="tag">${days.map(([v, t]) => `<option value="${v}" ${v === cur ? "selected" : ""}>${t}</option>`).join("")}</select></label>
    <label>Uhrzeit<input class="inp" type="time" data-wk="zeit" value="${at ? uhr(S.next.at) : "06:30"}"></label>${knopf("wk-save", id, "mdi:check", "Einmalig stellen", "")}${knopf("wk-zu", id, "mdi:close", "Abbrechen", "")}</div>`;
}

function updateWeck(el, p) {
  useCss(STIL);
  const A = snap(), nur = el.dataset.area, ids = nur ? (A[nur] ? [nur] : []) : Object.keys(A);
  const lauf = ids.filter((id) => A[id].run), bald = (id) => { const N = A[id].next; return N && !A[id].away && N.at * 1000 - Date.now() < VORHER_MS; };
  if (lauf.length) el._offen = "";
  else if (el._offen && A[el._offen]) return; // Eingaben nicht überschreiben
  el.classList.toggle("lauf", lauf.length > 0);
  const html = lauf.length ? lauf.map((id) => laufHTML(p, id, A[id].run)).join("") : ids.filter((id) => nur || bald(id)).map((id) => planHTML(p, id, A[id], !!nur)).join("");
  setHtml(el, html);
  setHidden(el, !html);
}

const TEXT = { skip: "Weckzeit ausgelassen", reset: "Wochenplan gilt wieder", awake: "Guten Morgen!", snooze: "Noch 10 Minuten", set: "Weckzeit gestellt" };
async function send(p, area, action, at) {
  try {
    const r = await p._hass.callWS({ type: `${DOMAIN}/wecken`, area, action, ...(at ? { at } : {}) });
    p._toast(r.ok ? TEXT[action] : r.text);
    return r.ok;
  } catch (err) { p._toast(`Fehlgeschlagen: ${err && err.message ? err.message : err}`); return false; }
}
/** Klicks in der Karte */
async function weckAction(p, act, t) {
  const el = t.closest(".wkk"), id = t.dataset.id;
  if (!el) return;
  if (act === "wk-auf") { el._offen = id; setHtml(el, formHTML(id, snap()[id] || {})); return; }
  if (act === "wk-save") {
    const v = (k) => el.querySelector(`[data-wk="${k}"]`).value;
    if (!v("zeit")) { p._toast("Uhrzeit fehlt"); return; }
    if (!(await send(p, id, "set", `${v("tag")}T${v("zeit")}:00`))) return;
  } else if (act !== "wk-zu") await send(p, id, { "wk-snooze": "snooze", "wk-wach": "awake", "wk-skip": "skip", "wk-reset": "reset" }[act]);
  el._offen = "";
  updateWeck(el, p);
}

/* ---------- Einstellungen → Alltag → Sanft aufwachen ---------- */
const ROLLO = [undefined, null, "blind", "shutter", "shade", "curtain"];
function weckSettingsHTML(p, D) {
  useCss(STIL);
  const h = p._hass, m = p._model, W = (D.wecken || {}).rooms || {}, areas = m.visibleAreas || [];
  const cals = Object.keys(h.states).filter((e) => e.startsWith("calendar.")).sort((a, b) => entName(h, a).localeCompare(entName(h, b), "de"));
  const player = msMusic(h, D);
  const raum = (id, R) => {
    const a = m.areas.get(id), b = `wecken.rooms.${id}`;
    const tg = (k, t, small = "") => `<div class="srow"><span class="lbl">${t}${small ? `<small>${small}</small>` : ""}</span><label class="tgl"><input type="checkbox" data-set="${b}.${k}" data-bool="1" ${R[k] ? "checked" : ""}><span></span></label></div>`;
    const num = (k, t, unit, lo, hi) => `<div class="srow"><span class="lbl">${t}</span><input class="inp s" type="number" min="${lo}" max="${hi}" data-set="${b}.${k}" data-num="1" value="${R[k]}" aria-label="${t}"><span class="rl">${unit}</span></div>`;
    const sel = (k, t, leer, l) => `<div class="srow"><span class="lbl">${t}</span><select class="inp" data-set="${b}.${k}" aria-label="${t}"><option value="">${leer}</option>${l.map(([v, n]) => `<option value="${esc(v)}" ${R[k] === v ? "selected" : ""}>${esc(n)}</option>`).join("")}${R[k] && !l.some(([v]) => v === R[k]) ? `<option value="${esc(R[k])}" selected>${esc(R[k])}</option>` : ""}</select></div>`;
    const ents = (l) => (l.length > 1 ? `<div class="srow"><span class="lbl">Mitmachen</span><span class="wkents">${l.map((e) => { const an = !R.off.includes(e); return `<button class="altab sm${an ? " on" : ""}" data-act="s-wk-ent" data-id="${esc(id)}" data-eid="${esc(e)}" aria-pressed="${an}"><span>${esc(entName(h, e, a))}</span></button>`; }).join("")}</span></div>` : "");
    const lichter = a ? a.lights : [], rollos = a ? a.covers.filter((e) => ROLLO.includes(((h.states[e] || {}).attributes || {}).device_class)) : [];
    return `<div class="wkraum"><div class="wkkopf">${icon((a && a.icon) || "mdi:bed-outline")}<span>${esc(a ? a.name : id)}</span><span class="sp"></span>
        <label class="tgl"><input type="checkbox" data-set="${b}.on" data-bool="1" ${R.on ? "checked" : ""} aria-label="Wecken in ${esc(a ? a.name : id)}"><span></span></label>
        <button class="btn sm" data-act="s-wk-del" data-id="${esc(id)}" aria-label="Raum entfernen" title="Raum entfernen">${icon("mdi:close")}</button></div>
      <div class="wkwoche">${R.week.map((d, i) => `<span class="wktag${d.on ? "" : " aus"}"><button class="altab sm${d.on ? " on" : ""}" data-act="s-wk-tag" data-id="${esc(id)}" data-i="${i}" aria-pressed="${!!d.on}" aria-label="${DAYS[i]}"><span>${DAYS[i].slice(0, 2)}</span></button>
        <input class="inp" type="time" data-set="${b}.week.${i}.time" value="${esc(d.time)}" aria-label="${DAYS[i]}: Weckzeit"></span>`).join("")}</div>
      ${tg("holiday", "An Feiertagen nicht wecken", Object.values(h.entities || {}).some((e) => e.platform === "workday") ? "" : "braucht die Integration „Arbeitstag“ (Workday) in Home Assistant")}
      ${sel("cal", "Kalender", "keiner", cals.map((e) => [e, entName(h, e)]))}
      ${R.cal ? num("lead", "Vor dem ersten Termin wecken", "min", 0, 240) : ""}
      <div class="fl-title">Licht</div>${tg("light", "Licht wird langsam heller", lichter.length ? "" : "keine Lampen in diesem Raum")}
      ${R.light ? num("light_min", "Beginn vor der Weckzeit", "min", 5, 90) + num("light_to", "Helligkeit zur Weckzeit", "%", 5, 100) + ents(lichter) : ""}
      <div class="fl-title">Rollos</div>${tg("cover", "Rollos öffnen schrittweise", rollos.length ? "" : "keine Rollos in diesem Raum")}
      ${R.cover ? num("cover_min", "Dauer des Öffnens", "min", 1, 60) + num("cover_to", "Öffnen bis", "%", 10, 100) + tg("sun", "Erst ab Sonnenaufgang öffnen") + ents(rollos) : ""}
      <div class="fl-title">Musik</div>${tg("music", "Musik ab der Weckzeit", player.length ? "" : "kein Lautsprecher gefunden")}
      ${R.music ? `${sel("player", "Lautsprecher", "der im Raum", player.map((r) => [r.eid, r.name]))}
        <div class="srow"><span class="lbl">Favorit<small>leer = weiter, wo der Lautsprecher aufgehört hat</small></span><select class="inp" data-u="wkfav" data-neu="musik" data-wk-fav="${esc(id)}" aria-label="Favorit"></select></div>
        ${num("vol_from", "Lautstärke am Anfang", "%", 1, 100)}${num("vol_to", "Lautstärke am Ende", "%", 1, 100)}${num("vol_min", "Lauter werden in", "min", 1, 60)}` : ""}</div>`;
  };
  const frei = areas.filter((a) => !W[a.id]).sort((x, y) => /schlaf|kinder|bed|gast|gäste/i.test(y.name) - /schlaf|kinder|bed|gast|gäste/i.test(x.name));
  return `<div class="set glass" data-sec="wecken"><h2>${icon("mdi:weather-sunset-up")}Sanft aufwachen</h2>
    <p class="hint">Licht, Rollos und Musik gehen morgens je Schlafzimmer langsam an. Der Kalender weckt nur früher als der Wochenplan, nie später. Bei „Abwesend“ und „Urlaub“ wird nicht geweckt; der Hausmodus und damit die Alarmanlage bleiben unverändert. Einmalig ändern oder auslassen kannst du die nächste Weckzeit auf der Raumseite.</p>
    ${Object.entries(W).map(([id, R]) => raum(id, R)).join("")}
    ${frei.length ? `<div class="srow"><select class="inp" data-wk-neu aria-label="Raum">${frei.map((a) => `<option value="${esc(a.id)}">${esc(a.name)}</option>`).join("")}</select><button class="pbtn sm" data-act="s-wk-add">${icon("mdi:plus")}Raum hinzufügen</button></div>` : ""}</div>`;
}

const raumVon = (p, id) => (((p._draft || {}).wecken || {}).rooms || {})[id];
/** Auswahl der Favoriten: kommt vom Backend nach, passend zum Lautsprecher (Music Assistant nur auf dessen Playern) */
function updateWeckFav(el, p) {
  const R = raumVon(p, el.dataset.wkFav);
  if (!R) return;
  const l = msMusic(p._hass, p._draft), P = R.player ? l.find((r) => r.eid === R.player) : l.find((r) => r.area === el.dataset.wkFav);
  const favs = msFavs().filter((f) => f.q !== "ma" || (P && P.ma)), F = R.fav || {};
  if (F.id && !favs.some((f) => f.id === F.id)) favs.unshift(F);
  el._favs = favs;
  setHtml(el, `<option value="">keiner</option>${favs.map((f, i) => `<option value="${i}" ${f.id === F.id ? "selected" : ""}>${esc(f.n || f.id)}</option>`).join("")}`);
}
/** Änderungen, die nicht über data-set laufen; true = erledigt */
function weckInput(p, t) {
  const R = t.dataset.wkFav && raumVon(p, t.dataset.wkFav);
  if (!R) return false;
  const f = t.value === "" ? null : t._favs[Number(t.value)];
  R.fav = f ? { id: f.id, n: f.n || "", t: f.t || "music", q: f.q === "ma" ? "ma" : "ha" } : {};
  return true;
}
function weckSetAction(p, act, t) {
  const D = p._draft, R = raumVon(p, t.dataset.id);
  if (!D) return false;
  if (act === "s-wk-add") {
    const s = p.shadowRoot.querySelector("[data-wk-neu]");
    if (!s || !s.value) return true;
    D.wecken = { rooms: { ...((D.wecken || {}).rooms || {}), [s.value]: structuredClone(RAUM) } };
  } else if (!R) return false;
  else if (act === "s-wk-del") delete D.wecken.rooms[t.dataset.id];
  else if (act === "s-wk-tag") { const d = R.week[Number(t.dataset.i)]; d.on = !d.on; }
  else if (act === "s-wk-ent") { const e = t.dataset.eid; R.off = R.off.includes(e) ? R.off.filter((x) => x !== e) : [...R.off, e]; }
  else return false;
  p._dirtySettings = true;
  p._rerenderSettings();
  return true;
}

export { updateWeck, updateWeckFav, weckAction, weckCardHTML, weckInput, weckSetAction, weckSettingsHTML };
