/* Haus Visualisierung – Musik und Medien: alle Player aus Home Assistant, Music Assistant zuerst (Backend musik.py).
 * Seite „Musik“ (Player je Raum mit Cover, Fortschritt, Lautstärke, Quelle und Gruppen; Favoriten oben, Fernseher
 * darunter), Mini-Player in der Kopfzeile, Karte „Musik“ auf der Übersicht, Zeile im Bildschirmschoner.
 * Erkennung wie players() in musik.py: Art je Player aus den Einstellungen (`musik.players`: musik, tv, -), sonst Label
 * `haus_musik`, sonst Fernseher an Geräteklasse bzw. Integration, sonst Musik. Spiegelt Music Assistant einen Player
 * (gleicher Name), zählt nur der von Music Assistant. Die Liste kommt vom Backend (Befehl `musik`, erkennt Zwillinge
 * auch an der unique_id, dazu die Favoriten); bis sie da ist bzw. in den Dashboard-Karten gilt die eigene Erkennung. */

import { entName, esc, icon, setHidden, setHtml, setText } from "./grundlagen.js";
import { defCss, useCss } from "./stile.js";

const DOMAIN = "haus_visualisierung";
const MA = "music_assistant";
const LABEL = "haus_musik";
const TV_PLATFORMS = new Set(["webostv", "samsungtv", "androidtv", "androidtv_remote", "bravia", "braviatv", "philips_js", "vizio",
  "panasonic_viera", "roku", "apple_tv", "kodi", "plex", "jellyfin", "emby", "firetv", "lg_netcast", "hisense_aehdtv"]);
/* media_player.supported_features */
const F = { PAUSE: 1, SEEK: 2, VOL: 4, MUTE: 8, PREV: 16, NEXT: 32, ON: 128, OFF: 256, PLAY_MEDIA: 512, SOURCE: 2048, PLAY: 16384, GROUP: 524288 };
const PLAYING = new Set(["playing", "buffering"]);
const UNAV = new Set(["unavailable", "unknown"]);
const STATE_TXT = { playing: "spielt", buffering: "lädt …", paused: "Pause", idle: "bereit", on: "an", off: "aus", standby: "Standby", unavailable: "nicht erreichbar", unknown: "unbekannt" };
const RELOAD_MS = 5 * 60 * 1000;
const FAV_TYPE_ICON = { radio: "mdi:radio", playlist: "mdi:playlist-music", album: "mdi:album", artist: "mdi:account-music", track: "mdi:music-note", channel: "mdi:television-classic", url: "mdi:web" };

const STIL = defCss("musik", `
.mscard [hidden],.msov [hidden],.mshead [hidden],.msfav [hidden]{display:none!important}
.msgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:12px;align-items:start}
.mssub{display:flex;align-items:center;gap:8px;font-size:15px;font-weight:600;color:var(--hv-dim);margin:18px 2px 10px}
.mssub ha-icon{--mdc-icon-size:20px}
.mscard{padding:14px;display:flex;flex-direction:column;gap:10px;min-width:0}
.mscard.on{box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--hv-accent) 45%,transparent)}
.mstop{display:flex;gap:12px;align-items:flex-start;min-width:0}
.mscov{position:relative;flex:none;width:88px;height:88px;border-radius:14px;background:var(--hv-surface-2);display:flex;align-items:center;justify-content:center;overflow:hidden}
.mscov ha-icon{--mdc-icon-size:36px;color:var(--hv-faint)}
.mscov img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.mscov img[hidden]{display:none}
.msinfo{flex:1;min-width:0;display:flex;flex-direction:column;gap:3px}
.msname{display:flex;align-items:baseline;gap:6px;min-width:0}
.msname b{font-size:15px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.msname small,.msstate{font-size:12.5px;color:var(--hv-dim);white-space:nowrap}
.mstitle{font-size:16px;font-weight:600;line-height:1.25;overflow-wrap:anywhere;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.msartist{font-size:13.5px;color:var(--hv-dim);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.msma{display:inline-flex;align-items:center;padding:1px 6px;border-radius:6px;background:var(--hv-surface-2);font-size:10.5px;color:var(--hv-dim)}
.msprog{height:4px;border-radius:2px;background:var(--hv-surface-2);overflow:hidden}
.msprog i{display:block;height:100%;width:var(--p0,0%);background:var(--hv-accent);border-radius:2px}
.msprog.run i{animation:msprog var(--rest,0s) linear forwards}
@keyframes msprog{from{width:var(--p0,0%)}to{width:100%}}
.mstime{display:flex;justify-content:space-between;font-size:11.5px;color:var(--hv-faint);margin-top:-6px;font-variant-numeric:tabular-nums}
.msctl{display:flex;align-items:center;justify-content:center;gap:14px}
.msctl .btn{width:44px;height:44px}
.msctl .btn.big{width:56px;height:56px;border-radius:50%;background:var(--hv-accent);color:#0d1117}
.msctl .btn.big ha-icon{--mdc-icon-size:30px}
.msctl .btn[hidden],.msvol[hidden],.msx[hidden],.msgrp[hidden]{display:none}
.msvol{display:flex;align-items:center;gap:8px}
.msvol input{flex:1;accent-color:var(--hv-accent)}
.msvol .msvv{width:40px;text-align:right;font-size:12.5px;color:var(--hv-dim);font-variant-numeric:tabular-nums}
.msx{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.msx select{flex:1;min-width:140px}
.msgrp{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.msgrp small{font-size:12px;color:var(--hv-dim);margin-right:2px}
.mschip{display:inline-flex;align-items:center;gap:4px;padding:6px 11px 6px 8px;border-radius:999px;border:1px solid var(--hv-line);background:none;color:var(--hv-text);font:inherit;font-size:13px;cursor:pointer}
.mschip ha-icon{--mdc-icon-size:16px;color:var(--hv-dim)}
.mschip.on{background:color-mix(in srgb,var(--hv-accent) 22%,transparent);border-color:color-mix(in srgb,var(--hv-accent) 55%,transparent)}
.mschip.on ha-icon{color:var(--hv-accent)}
.msfav{padding:12px 14px;margin-bottom:12px;display:flex;flex-direction:column;gap:10px}
.msfhd{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.msfhd>ha-icon{--mdc-icon-size:20px;color:var(--hv-dim)}
.msfhd b{font-size:15px;font-weight:600}
.msfhd .sp{flex:1}
.msfhd select{max-width:220px}
.msfavs{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}
.msfb{display:flex;align-items:center;gap:8px;padding:6px;border:0;border-radius:12px;background:var(--hv-surface-2);color:var(--hv-text);font:inherit;font-size:13.5px;text-align:left;cursor:pointer;min-height:48px;min-width:0}
.msfb .fi{flex:none;width:36px;height:36px;border-radius:8px;background:var(--hv-surface);display:flex;align-items:center;justify-content:center;overflow:hidden}
.msfb .fi img{width:100%;height:100%;object-fit:cover}
.msfb .fi ha-icon{--mdc-icon-size:20px;color:var(--hv-dim)}
.msfb span{overflow:hidden;text-overflow:ellipsis;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.msnone{color:var(--hv-faint);font-size:13px}
.mshead[hidden],.msov[hidden]{display:none}
.mshead{display:inline-flex;align-items:center;gap:7px;max-width:260px;padding:4px 6px 4px 4px;border-radius:999px;color:var(--hv-text);font-size:13px;cursor:pointer;min-width:0}
.mshead img,.mshead .mshi{flex:none;width:28px;height:28px;border-radius:50%;object-fit:cover;background:var(--hv-surface-2);display:flex;align-items:center;justify-content:center}
.mshead .mshi ha-icon{--mdc-icon-size:16px;color:var(--hv-accent)}
.mshead img[hidden],.mshead .mshi[hidden]{display:none}
.mshead .msht{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0}
.mshead .btn{width:30px;height:30px;flex:none}
.mshead .btn ha-icon{--mdc-icon-size:18px}
.narrow .mshead .msht,.narrow .mshead .btn{display:none}
.narrow .mshead{padding:3px}
.msov{padding:10px 12px 12px;margin-bottom:12px;display:flex;flex-direction:column;gap:8px}
.msov.side{margin-bottom:0;border-radius:16px}
.msov .mshd{display:flex;align-items:center;gap:8px;cursor:pointer}
.msov .mshd>ha-icon{--mdc-icon-size:20px;color:var(--hv-dim)}
.msov .mshd b{font-size:15px;font-weight:600}
.msov .mshd .sp{flex:1}
.msov .mshd small{font-size:12.5px;color:var(--hv-dim)}
.msov .mstop{align-items:center}
.msov .mscov{width:56px;height:56px;border-radius:10px}
.msov .mscov ha-icon{--mdc-icon-size:26px}
.msov .msctl{gap:8px;justify-content:flex-start}
.msov .msctl .btn{width:38px;height:38px}
.msov .msctl .btn.big{width:44px;height:44px}
.msov .msctl .btn.big ha-icon{--mdc-icon-size:24px}
.msov .msvol{flex:1;min-width:120px}
.msov .msrow{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
/* Schoner: eine Zeile wie Termine, Cover nur so groß wie die Symbole, Titel gekürzt; mit Fotos dunkler Glas-Chip */
.saver .svmusik{max-width:min(36em,100%);min-width:0}
.saver .svmusik img{width:1.2em;height:1.2em;flex:none;border-radius:4px;object-fit:cover}
.saver .svmusik .svmt{display:block;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.saver.ph .svcal .svmusik{padding:4px 14px 4px 8px;border-radius:999px;background:rgba(0,0,0,.35);backdrop-filter:blur(8px)}
.narrow .msgrid{grid-template-columns:minmax(0,1fr)}
.narrow .msfavs{grid-template-columns:repeat(auto-fill,minmax(130px,1fr))}
`);

/* ---------- Erkennung ---------- */
const mc = (L) => (L && L.musik) || {};
const norm = (s) => String(s || "").toLowerCase().replace(/[^a-z0-9]+/g, "");
const feat = (st, f) => !!(st && Number(st.attributes.supported_features) & f);
const isPlaying = (st) => !!(st && PLAYING.has(st.state));
const isUnav = (st) => !st || UNAV.has(st.state);

/** Eigene Erkennung (wie musik.py, Zwillinge nur am Namen): [{ eid, name, kind, ma, area }] */
function localPlayers(h, L) {
  const C = mc(L), sets = C.players || {}, rows = [];
  for (const eid of Object.keys(h.states)) {
    if (!eid.startsWith("media_player.")) continue;
    const st = h.states[eid], reg = (h.entities || {})[eid], dev = reg && reg.device_id ? (h.devices || {})[reg.device_id] : null;
    if (reg && reg.hidden) continue;
    const platform = (reg && reg.platform) || "";
    let kind = sets[eid];
    if (!["musik", "tv", "-"].includes(kind)) {
      const labels = [...((reg && reg.labels) || []), ...((dev && dev.labels) || [])];
      kind = labels.includes(LABEL) ? "musik" : (st.attributes.device_class === "tv" || TV_PLATFORMS.has(platform)) ? "tv" : "musik";
    }
    rows.push({ eid, name: entName(h, eid), kind, ma: platform === MA, area: (reg && reg.area_id) || (dev && dev.area_id) || "", set: eid in sets });
  }
  const names = new Map(rows.filter((r) => r.ma).map((r) => [norm(r.name), r]));
  const out = rows.filter((r) => {
    const twin = r.ma ? null : names.get(norm(r.name));
    if (twin && !r.set) { if (!twin.area) twin.area = r.area; return false; }
    return r.kind !== "-";
  });
  return out.map(({ set, ...r }) => r).sort((a, b) => (a.kind !== "musik") - (b.kind !== "musik") || a.name.localeCompare(b.name, "de"));
}

/* ---------- Daten vom Backend (Player, Favoriten) ---------- */
let DATA = null;          // { players: [] | null, favs: [], at }
let LOADING = false;
let TARGET = "";          // gewählter Player für Favoriten
const LISTENERS = new Set();
const notify = () => LISTENERS.forEach((fn) => { try { fn(); } catch (err) { console.warn(err); } });
const msListen = (fn) => LISTENERS.add(fn);
const msUnlisten = (fn) => LISTENERS.delete(fn);

function msLoad(h, neu = false) {
  if (LOADING || !h || typeof h.callWS !== "function") return;
  if (!neu && DATA && Date.now() - DATA.at < RELOAD_MS) return;
  LOADING = true;
  Promise.resolve().then(() => h.callWS({ type: `${DOMAIN}/musik`, neu }))
    .then((r) => { DATA = { players: Array.isArray(r && r.players) ? r.players : null, favs: Array.isArray(r && r.favs) ? r.favs : [], at: Date.now() }; })
    .catch(() => { DATA = { players: null, favs: [], at: Date.now() }; })
    .finally(() => { LOADING = false; notify(); });
}

/** Player der Visualisierung (ohne „nicht zeigen“ und Zwillinge); Einstellungen gelten sofort, auch vor dem Neuladen. */
function msPlayers(h, L, load = true) {
  if (mc(L).enabled === false) return [];
  if (load) msLoad(h);
  const sets = mc(L).players || {};
  if (DATA && DATA.players) {
    return DATA.players.filter((r) => h.states[r.eid]).map((r) => ({ ...r, kind: sets[r.eid] || r.kind })).filter((r) => r.kind !== "-");
  }
  return localPlayers(h, L);
}
const msMusic = (h, L, load = true) => msPlayers(h, L, load).filter((r) => r.kind === "musik");
const msOn = (h, L) => mc(L).enabled !== false && mc(L).page !== false && msPlayers(h, L).length > 0;

/** Player für Mini-Player und Karte: läuft im Raum > läuft > im Raum > Pause > an > erster */
function msPick(h, rows, area = "") {
  const st = (r) => h.states[r.eid];
  const tests = [(r) => isPlaying(st(r)) && area && r.area === area, (r) => isPlaying(st(r)), (r) => area && r.area === area,
    (r) => (st(r) || {}).state === "paused", (r) => !isUnav(st(r))];
  for (const t of tests) { const hit = rows.find(t); if (hit) return hit; }
  return rows[0] || null;
}
/** Läuft etwas (bzw. steht auf Pause mit Titel)? Der Player dafür, sonst null. */
function activePlayer(h, L) {
  const rows = msMusic(h, L);
  const hit = rows.find((r) => isPlaying(h.states[r.eid])) || rows.find((r) => { const s = h.states[r.eid]; return s && s.state === "paused" && s.attributes.media_title; });
  return hit || null;
}

/* ---------- Darstellung ---------- */
const areaName = (h, id) => (id && h.areas && h.areas[id] && h.areas[id].name) || "";
const coverOf = (st) => (st && !isUnav(st) && st.state !== "off" && st.attributes.entity_picture) || "";
const fmtT = (s) => {
  if (!Number.isFinite(s) || s < 0) return "";
  s = Math.round(s);
  const hh = Math.floor(s / 3600), mm = Math.floor((s % 3600) / 60), ss = String(s % 60).padStart(2, "0");
  return hh ? `${hh}:${String(mm).padStart(2, "0")}:${ss}` : `${mm}:${ss}`;
};
function metaOf(st) {
  const a = (st && st.attributes) || {};
  const title = a.media_title || (a.media_channel ? String(a.media_channel) : "") || (a.source ? String(a.source) : "") || (a.app_name ? String(a.app_name) : "");
  const artist = [a.media_artist || a.media_album_artist || a.media_series_title, a.media_album_name].filter(Boolean).join(" · ");
  return { title, artist };
}
/** Fortschritt: Prozent jetzt, Rest in Sekunden (0 = steht) */
function progressOf(st) {
  const a = (st && st.attributes) || {}, dur = Number(a.media_duration);
  if (!(dur > 0) || a.media_position == null) return null;
  let pos = Number(a.media_position);
  if (isPlaying(st) && a.media_position_updated_at) pos += Math.max(0, (Date.now() - new Date(a.media_position_updated_at).getTime()) / 1000);
  pos = Math.min(dur, Math.max(0, pos));
  return { pct: pos / dur * 100, rest: isPlaying(st) ? dur - pos : 0, pos, dur };
}
function setProgress(el, st) {
  const bar = el.querySelector(".msprog"), tm = el.querySelector(".mstime");
  const p = progressOf(st);
  setHidden(bar, !p); setHidden(tm, !p);
  if (!p || !bar) return;
  const key = `${Math.round(p.pct * 10)}|${Math.round(p.rest)}|${isPlaying(st)}|${(st.attributes || {}).media_position_updated_at}`;
  if (bar._k === key) return;
  bar._k = key;
  bar.classList.remove("run");
  bar.style.setProperty("--p0", `${p.pct.toFixed(1)}%`);
  bar.style.setProperty("--rest", `${p.rest.toFixed(1)}s`);
  if (p.rest > 0) { void bar.offsetWidth; bar.classList.add("run"); }
  setText(tm, ".t0", fmtT(p.pos));
  setText(tm, ".t1", fmtT(p.dur));
}
function setCover(el, st, sel = ".mscov img") {
  const img = el.querySelector(sel), url = coverOf(st);
  if (!img) return;
  if (url && img.getAttribute("src") !== url) { img.onerror = () => { img.hidden = true; }; img.setAttribute("src", url); }
  setHidden(img, !url);
}
const playIcon = (st) => (isPlaying(st) ? "mdi:pause" : "mdi:play");

function ctlHTML(eid, big = true) {
  const e = esc(eid);
  return `<div class="msctl">
    <button class="btn" data-act="media" data-svc="media_previous_track" data-eid="${e}" data-ms="prev" title="Zurück" aria-label="Zurück">${icon("mdi:skip-previous")}</button>
    <button class="btn${big ? " big" : ""}" data-act="media" data-svc="media_play_pause" data-eid="${e}" data-ms="play" title="Wiedergabe oder Pause" aria-label="Wiedergabe oder Pause">${icon("mdi:play")}</button>
    <button class="btn" data-act="media" data-svc="media_next_track" data-eid="${e}" data-ms="next" title="Weiter" aria-label="Weiter">${icon("mdi:skip-next")}</button></div>`;
}
function volHTML(eid) {
  const e = esc(eid);
  return `<div class="msvol"><button class="btn sm" data-act="ms-mute" data-eid="${e}" title="Stumm" aria-label="Stumm">${icon("mdi:volume-high")}</button>
    <input type="range" min="0" max="100" step="1" data-act="noop" data-vol="${e}" aria-label="Lautstärke"><span class="msvv"></span></div>`;
}
/** Knöpfe, Lautstärke und Stumm nach Fähigkeiten und Zustand */
function updateCtl(el, st) {
  const off = isUnav(st) || st.state === "off";
  el.querySelectorAll("[data-ms]").forEach((b) => {
    const k = b.dataset.ms;
    if (k === "prev") setHidden(b, off || !feat(st, F.PREV));
    else if (k === "next") setHidden(b, off || !feat(st, F.NEXT));
    else if (k === "play") {
      setHidden(b, off || !(feat(st, F.PAUSE) || feat(st, F.PLAY)));
      const ic = b.querySelector("ha-icon");
      if (ic && ic.getAttribute("icon") !== playIcon(st)) ic.setAttribute("icon", playIcon(st));
    }
  });
  const vol = el.querySelector(".msvol");
  if (!vol) return;
  const a = (st && st.attributes) || {}, canVol = !off && feat(st, F.VOL) && a.volume_level != null;
  setHidden(vol, !canVol);
  if (!canVol) return;
  const v = Math.round(Number(a.volume_level) * 100), inp = vol.querySelector("input");
  if (inp && document.activeElement !== inp && !inp.matches(":active") && Number(inp.value) !== v) inp.value = String(v);
  setText(vol, ".msvv", a.is_volume_muted ? "stumm" : `${v} %`);
  const mb = vol.querySelector('[data-act="ms-mute"]');
  setHidden(mb, !feat(st, F.MUTE));
  const mi = mb && mb.querySelector("ha-icon"), want = a.is_volume_muted ? "mdi:volume-off" : v < 35 ? "mdi:volume-low" : "mdi:volume-high";
  if (mi && mi.getAttribute("icon") !== want) mi.setAttribute("icon", want);
}

/* ---------- Seite „Musik“ ---------- */
function cardHTML(h, r) {
  const e = esc(r.eid), room = areaName(h, r.area);
  return `<section class="glass mscard" data-u="msplayer" data-eid="${e}">
    <div class="mstop"><div class="mscov"><img alt="" hidden>${icon(r.kind === "tv" ? "mdi:television" : "mdi:speaker")}</div>
      <div class="msinfo"><div class="msname"><b>${esc(r.name)}</b>${room && room !== r.name ? `<small>${esc(room)}</small>` : ""}${r.ma ? '<span class="msma" title="Music Assistant">MA</span>' : ""}</div>
        <div class="mstitle"></div><div class="msartist"></div><div class="msstate"></div></div>
      <button class="btn sm" data-act="ms-power" data-eid="${e}" title="Ein/Aus" aria-label="Ein oder aus" hidden>${icon("mdi:power")}</button></div>
    <div class="msprog" hidden><i></i></div><div class="mstime" hidden><span class="t0"></span><span class="t1"></span></div>
    ${ctlHTML(r.eid)}${volHTML(r.eid)}
    <div class="msx" hidden></div><div class="msgrp" hidden></div></section>`;
}

function msPageHTML(p) {
  useCss(STIL);
  const h = p._hass, L = p._layout, isAdmin = !!(h.user && h.user.is_admin);
  const edit = isAdmin ? `<button class="pbtn" data-act="go" data-to="einstellungen/musik-und-medien" title="Einstellungen Musik">${icon("mdi:pencil")}Einstellen</button>` : "";
  const rows = msPlayers(h, L), music = rows.filter((r) => r.kind === "musik"), tv = rows.filter((r) => r.kind === "tv");
  if (!rows.length) return `<div class="ptitle"><h1>Musik</h1><span class="sp"></span>${edit}</div>
    <div class="glass empty">${icon("mdi:speaker-off")}Kein Player gefunden.<br><small>Music Assistant (Einstellungen → Geräte &amp; Dienste) oder eine andere Integration mit Media-Playern einrichten, z. B. Sonos, Google Cast oder AirPlay.</small></div>`;
  const favs = music.length ? `<section class="glass msfav" data-u="msfavs"><div class="msfhd">${icon("mdi:star")}<b>Favoriten</b><span class="sp"></span>
      <label class="msnone" for="ms-target">Abspielen in</label><select class="inp" id="ms-target" data-ms-target="1" aria-label="Abspielen in"></select>
      <button class="btn sm" data-act="ms-reload" title="Favoriten neu laden" aria-label="Favoriten neu laden">${icon("mdi:refresh")}</button></div>
      <div class="msfavs"></div></section>` : "";
  return `<div class="ptitle"><h1>Musik</h1><span class="sp"></span>${edit}</div>${favs}
    ${music.length ? `<div class="msgrid">${music.map((r) => cardHTML(h, r)).join("")}</div>` : ""}
    ${tv.length ? `<div class="mssub">${icon("mdi:television")}Fernseher</div><div class="msgrid">${tv.map((r) => cardHTML(h, r)).join("")}</div>` : ""}`;
}

/** Gruppen: andere Player derselben Integration, die Gruppen können (Music Assistant mit Music Assistant, Sonos mit Sonos …) */
function groupHTML(h, L, r, st) {
  if (!feat(st, F.GROUP) || isUnav(st)) return "";
  const plat = (x) => (((h.entities || {})[x.eid] || {}).platform || (x.ma ? MA : ""));
  const mine = plat(r), members = (st.attributes.group_members || []).filter((e) => e !== r.eid);
  const others = msMusic(h, L, false).filter((x) => x.eid !== r.eid && plat(x) === mine && feat(h.states[x.eid], F.GROUP));
  if (!others.length) return "";
  return `<small>Zusammen mit</small>${others.map((x) => {
    const on = members.includes(x.eid);
    return `<button class="mschip${on ? " on" : ""}" data-act="ms-join" data-eid="${esc(r.eid)}" data-m="${esc(x.eid)}" aria-pressed="${on}">${icon(on ? "mdi:link-variant" : "mdi:plus")}${esc(x.name)}</button>`;
  }).join("")}`;
}
function sourceHTML(st) {
  const list = (st && st.attributes.source_list) || [];
  if (!feat(st, F.SOURCE) || !list.length || isUnav(st) || st.state === "off") return "";
  const cur = st.attributes.source || "";
  return `<select class="inp" data-ms-src="${esc(st.entity_id)}" aria-label="Quelle">${cur && !list.includes(cur) ? `<option selected>${esc(cur)}</option>` : ""}
    ${list.slice(0, 80).map((s) => `<option value="${esc(s)}" ${s === cur ? "selected" : ""}>${esc(s)}</option>`).join("")}</select>`;
}

function updatePlayer(el, ctx) {
  useCss(STIL);
  const h = ctx._hass, eid = el.dataset.eid, st = h.states[eid];
  const r = msPlayers(h, ctx._layout, false).find((x) => x.eid === eid) || { eid, kind: "musik", ma: false };
  const { title, artist } = metaOf(st), off = isUnav(st) || st.state === "off";
  el.classList.toggle("on", isPlaying(st));
  setText(el, ".mstitle", off ? "" : title);
  setText(el, ".msartist", off ? "" : artist);
  setText(el, ".msstate", STATE_TXT[st ? st.state : "unavailable"] || (st ? st.state : ""));
  setCover(el, st);
  setProgress(el, st);
  updateCtl(el, st);
  const pw = el.querySelector('[data-act="ms-power"]');
  setHidden(pw, isUnav(st) || !(feat(st, F.ON) || feat(st, F.OFF)));
  if (pw) pw.title = st && st.state === "off" ? "Einschalten" : "Ausschalten";
  const x = el.querySelector(".msx"), sx = sourceHTML(st);
  setHidden(x, !sx); setHtml(x, sx);
  const g = el.querySelector(".msgrp"), gx = r.kind === "musik" ? groupHTML(h, ctx._layout, r, st) : "";
  setHidden(g, !gx); setHtml(g, gx);
}

/** Favoriten passend zum gewählten Player: Music Assistant nur für Player von Music Assistant */
function favsFor(r) {
  return ((DATA && DATA.favs) || []).map((f, i) => ({ ...f, i })).filter((f) => f.q !== "ma" || (r && r.ma));
}
function targetOf(h, L) {
  const rows = msMusic(h, L, false);
  return rows.find((r) => r.eid === TARGET) || msPick(h, rows) || null;
}
function updateFavs(el, ctx) {
  useCss(STIL);
  const h = ctx._hass, L = ctx._layout, rows = msMusic(h, L, false), tgt = targetOf(h, L);
  const sel = el.querySelector("[data-ms-target]");
  if (sel && document.activeElement !== sel) {
    setHtml(sel, rows.map((r) => `<option value="${esc(r.eid)}" ${tgt && r.eid === tgt.eid ? "selected" : ""}>${esc(r.name)}${isPlaying(h.states[r.eid]) ? " ♪" : ""}</option>`).join(""));
  }
  const list = favsFor(tgt), box = el.querySelector(".msfavs");
  if (!DATA) { setHtml(box, `<span class="msnone">${icon("mdi:loading", "spin")} Lade …</span>`); return; }
  if (!list.length) {
    const any = (DATA.favs || []).length;
    setHtml(box, `<span class="msnone">${any ? "Die Favoriten von Music Assistant spielen nur auf Playern von Music Assistant." : "Noch keine Favoriten. In Music Assistant Sender, Playlists oder Alben mit ♥ markieren oder unter Einstellungen → Musik und Medien eigene eintragen."}</span>`);
    return;
  }
  setHtml(box, list.map((f) => `<button class="msfb" data-act="ms-fav" data-i="${f.i}" title="${esc(f.n)}"><span class="fi">${f.bild ? `<img src="${esc(f.bild)}" alt="" loading="lazy">` : icon(FAV_TYPE_ICON[f.t] || "mdi:music")}</span><span>${esc(f.n)}</span></button>`).join(""));
}

/* ---------- Mini-Player in der Kopfzeile und Karte auf der Übersicht ---------- */
function msHeadHTML(h, L) {
  if (mc(L).enabled === false || mc(L).mini === false || !msMusic(h, L).length) return "";
  useCss(STIL);
  return `<div class="mshead glass" data-u="mshead" data-act="go" data-to="musik" role="link" tabindex="0" hidden><img alt="" hidden><span class="mshi">${icon("mdi:music")}</span><span class="msht"></span>
    <button class="btn" data-act="media" data-svc="media_play_pause" data-eid="" data-ms="play" title="Wiedergabe oder Pause" aria-label="Wiedergabe oder Pause">${icon("mdi:pause")}</button></div>`;
}
function updateHead(el, ctx) {
  const h = ctx._hass, r = activePlayer(h, ctx._layout), st = r ? h.states[r.eid] : null;
  setHidden(el, !r);
  if (!r) return;
  const { title, artist } = metaOf(st);
  const txt = [title, artist].filter(Boolean).join(" – ") || r.name;
  setText(el, ".msht", txt);
  const t = `${r.name}: ${txt}`;
  if (el.title !== t) el.title = t;
  const url = coverOf(st), img = el.querySelector("img");
  if (img && url && img.getAttribute("src") !== url) { img.onerror = () => { img.hidden = true; }; img.setAttribute("src", url); }
  setHidden(img, !url);
  setHidden(el.querySelector(".mshi"), !!url);
  const b = el.querySelector("[data-ms]");
  if (b) { b.dataset.eid = r.eid; const ic = b.querySelector("ha-icon"); if (ic && ic.getAttribute("icon") !== playIcon(st)) ic.setAttribute("icon", playIcon(st)); }
}

function msCardHTML(h, L, variant = "") {
  if (mc(L).enabled === false || mc(L).mini === false || !msMusic(h, L).length) return "";
  useCss(STIL);
  return `<div class="glass msov${variant ? ` ${variant}` : ""}" data-u="mscard" hidden>
    <div class="mshd" data-act="go" data-to="musik" role="link" tabindex="0" title="Zur Seite Musik">${icon("mdi:music")}<b>Musik</b><span class="sp"></span><small class="msn"></small>${icon("mdi:chevron-right")}</div>
    <div class="mstop"><div class="mscov"><img alt="" hidden>${icon("mdi:speaker")}</div><div class="msinfo"><div class="mstitle"></div><div class="msartist"></div></div></div>
    <div class="msrow">${ctlHTML("", true)}${volHTML("")}</div></div>`;
}
function updateCard(el, ctx) {
  const h = ctx._hass, r = activePlayer(h, ctx._layout), st = r ? h.states[r.eid] : null;
  setHidden(el, !r);
  if (!r) return;
  const { title, artist } = metaOf(st), room = areaName(h, r.area);
  setText(el, ".msn", room && room !== r.name ? `${r.name} · ${room}` : r.name);
  setText(el, ".mstitle", title || r.name);
  setText(el, ".msartist", artist);
  setCover(el, st);
  el.querySelectorAll("[data-eid]").forEach((b) => { if (b.dataset.eid !== r.eid) b.dataset.eid = r.eid; });
  const inp = el.querySelector("[data-vol]");
  if (inp && inp.dataset.vol !== r.eid) inp.dataset.vol = r.eid;
  updateCtl(el, st);
}

/* ---------- Bildschirmschoner ---------- */
/** „♪ Titel – Interpret · Wohnzimmer“ mit kleinem Cover (Symbolgröße, eine Zeile), solange etwas läuft */
function saverMusikHTML(h, L) {
  if (mc(L).enabled === false || mc(L).saver === false) return "";
  const r = activePlayer(h, L), st = r ? h.states[r.eid] : null;
  if (!r || !isPlaying(st)) return "";
  useCss(STIL);
  const { title, artist } = metaOf(st), url = coverOf(st);
  const txt = [title, artist].filter(Boolean).join(" – ") || "spielt";
  return `<span class="svmusik">${url ? `<img src="${esc(url)}" alt="">` : icon("mdi:music")}<span class="svmt">${esc(`${txt} · ${r.name}`)}</span></span>`;
}

/* ---------- Aktionen ---------- */
async function msAction(p, act, t) {
  const h = p._hass, L = p._layout;
  if (act === "ms-reload") { msLoad(h, true); p._toast("Favoriten werden neu geladen"); return; }
  if (act === "ms-fav") {
    const f = ((DATA && DATA.favs) || [])[Number(t.dataset.i)], r = targetOf(h, L);
    if (!f || !r) return;
    const ok = f.q === "ma"
      ? await p._call(MA, "play_media", { entity_id: r.eid, media_id: f.id, ...(f.t ? { media_type: f.t } : {}) })
      : await p._call("media_player", "play_media", { entity_id: r.eid, media_content_id: f.id, media_content_type: f.t || "music" });
    if (ok) p._toast(`${f.n} in ${r.name}`);
    return;
  }
  const eid = t.dataset.eid, st = eid && h.states[eid];
  if (!st) return;
  if (act === "ms-mute") { p._call("media_player", "volume_mute", { entity_id: eid, is_volume_muted: !st.attributes.is_volume_muted }); return; }
  if (act === "ms-power") { p._call("media_player", st.state === "off" ? "turn_on" : "turn_off", { entity_id: eid }); return; }
  if (act === "ms-join") {
    const m = t.dataset.m, inGroup = (st.attributes.group_members || []).includes(m);
    if (inGroup) p._call("media_player", "unjoin", { entity_id: m });
    else p._call("media_player", "join", { entity_id: eid, group_members: [m] });
  }
}
/** Ziel der Favoriten gewählt (Quelle und Lautstärke schaltet basis.js); true = erledigt */
function msChange(p, t) {
  if (t.dataset.msTarget) { TARGET = t.value; const el = p.shadowRoot.querySelector('[data-u="msfavs"]'); if (el) updateFavs(el, p); return true; }
  return false;
}

/** Entitäten, auf die Seite, Kopfzeile und Karte hören */
const msWatch = (el, c) => msMusic(c._hass, c._layout, false).map((r) => r.eid);
const playerWatch = (el) => [el.dataset.eid];

export { activePlayer, F as MS_F, localPlayers, msAction, msCardHTML, msChange, msHeadHTML, msListen, msLoad, msMusic, msOn, msPageHTML, msPick, msPlayers, msUnlisten, msWatch, playerWatch, saverMusikHTML, updateCard, updateFavs, updateHead, updatePlayer };
