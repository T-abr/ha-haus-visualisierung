/* Haus Visualisierung – Musik und Medien: alle Player aus Home Assistant, Music Assistant zuerst (Backend musik.py).
 * Seite „Musik“ (Bühne „Läuft gerade“ mit Cover, Fortschritt, Lautstärke, Quelle und Gruppen; Player je Etage als Kacheln,
 * Gruppen als ein Block; Favoriten mit Reitern und Raum-Chips; Fernseher eingeklappt), Mini-Player in der Kopfzeile, Karte „Musik“ auf der Übersicht, Zeile im Bildschirmschoner.
 * Erkennung wie players() in musik.py: Art je Player aus den Einstellungen (`musik.players`: musik, tv, -), sonst Label
 * `haus_musik`, sonst Fernseher an Geräteklasse bzw. Integration, sonst Musik. Spiegelt Music Assistant einen Player
 * (gleicher Name), zählt nur der von Music Assistant. Die Liste kommt vom Backend (Befehl `musik`, erkennt Zwillinge
 * auch an der unique_id, dazu die Favoriten); bis sie da ist bzw. in den Dashboard-Karten gilt die eigene Erkennung. */

import { entName, esc, icon, setHidden, setHtml, setText, UPD } from "./grundlagen.js";
import { defCss, useCss } from "./stile.js";

const DOMAIN = "haus_visualisierung";
const MA = "music_assistant";
const LABEL = "haus_musik";
const TV_PLATFORMS = new Set(["webostv", "samsungtv", "androidtv", "androidtv_remote", "bravia", "braviatv", "philips_js", "vizio",
  "panasonic_viera", "roku", "apple_tv", "kodi", "plex", "jellyfin", "emby", "firetv", "lg_netcast", "hisense_aehdtv"]);
/* media_player.supported_features */
const F = { PAUSE: 1, SEEK: 2, VOL: 4, MUTE: 8, PREV: 16, NEXT: 32, ON: 128, OFF: 256, PLAY_MEDIA: 512, SOURCE: 2048, PLAY: 16384, SHUFFLE: 32768, REPEAT: 262144, GROUP: 524288 };
const PLAYING = new Set(["playing", "buffering"]);
const UNAV = new Set(["unavailable", "unknown"]);
const STATE_TXT = { playing: "spielt", buffering: "lädt …", paused: "Pause", idle: "bereit", on: "an", off: "aus", standby: "Standby", unavailable: "nicht erreichbar", unknown: "unbekannt" };
const RELOAD_MS = 5 * 60 * 1000;
const FAV_TYPE_ICON = { radio: "mdi:radio", playlist: "mdi:playlist-music", album: "mdi:album", artist: "mdi:account-music", track: "mdi:music-note", channel: "mdi:television-classic", url: "mdi:web" };

const STIL = defCss("musik", `
.mscard [hidden],.msov [hidden],.mshead [hidden],.msfav [hidden],.msstage [hidden],.mstile [hidden],.msgrpb [hidden]{display:none!important}
.msfl[hidden],.msstage[hidden]{display:none}
.mscnt{display:inline-flex;align-items:center;gap:6px}
.mscnt .msdot{width:8px;height:8px;border-radius:50%;background:var(--hv-ok)}
.narrow .msptitle .pbtn span{display:none}
.narrow .msptitle [data-act=ms-all],.narrow .msptitle [data-to^=einstellungen]{display:none}
/* Aufbau: untereinander Bühne, Favoriten, Etagen, Fernseher; große Monitore zweispaltig (links Bühne und Etagen, rechts Favoriten und Fernseher) */
.mspage{display:flex;flex-direction:column;gap:16px}
.mspage>.msl,.mspage>.msr{display:contents}
.mspage .msstage{order:1}.mspage .msfav{order:2}.mspage .msfloors{order:3}.mspage .mstv{order:4}
.w2 .mspage{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);align-items:start}
.w2 .mspage>.msl,.w2 .mspage>.msr{display:flex;flex-direction:column;gap:16px;min-width:0}
.msgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:12px;align-items:start}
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
.msctl .btn{width:44px;height:44px;flex:none}
.msctl .btn.big{width:56px;height:56px;border-radius:50%;background:var(--hv-accent);color:#0d1117}
.msctl .btn.big ha-icon{--mdc-icon-size:30px}
.msctl .btn.on{color:var(--hv-accent)}
.msctl .btn[hidden],.msvol[hidden],.msx[hidden],.msgrp[hidden]{display:none}
.msvol{display:flex;align-items:center;gap:8px}
.msvol .msvv{min-width:44px;text-align:center;font-size:13px;font-variant-numeric:tabular-nums}
.msx{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.msx select{flex:1;min-width:140px}
.msgrp{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.msgrp small{font-size:12px;color:var(--hv-dim);margin-right:2px}
.mschip{display:inline-flex;align-items:center;gap:4px;padding:6px 11px 6px 8px;border-radius:999px;border:1px solid var(--hv-line);background:none;color:var(--hv-text);font:inherit;font-size:13px;cursor:pointer;white-space:nowrap}
.mschip ha-icon{--mdc-icon-size:16px;color:var(--hv-dim)}
.mschip.on{background:color-mix(in srgb,var(--hv-accent) 22%,transparent);border-color:color-mix(in srgb,var(--hv-accent) 55%,transparent)}
.mschip.on ha-icon{color:var(--hv-accent)}
/* Bühne „Läuft gerade“ (wie der Kopf der Raumseite: Cover unscharf im Hintergrund) */
.msstage{position:relative;overflow:hidden;isolation:isolate;padding:20px 22px 18px;display:grid;grid-template-columns:auto minmax(0,1fr);grid-template-rows:auto 1fr;column-gap:22px;min-height:240px}
.msbg{position:absolute;inset:-40px;z-index:-2;background-image:linear-gradient(135deg,color-mix(in srgb,var(--hv-accent) 55%,transparent),transparent 75%);background-size:cover;background-position:center;filter:blur(36px) saturate(1.3);opacity:.6}
.msstage::after{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(90deg,rgba(8,12,20,.85),rgba(8,12,20,.45) 60%,rgba(8,12,20,.7))}
.msstage>.mscov{grid-row:1/span 2;width:200px;height:200px;border-radius:18px;box-shadow:0 18px 40px rgba(0,0,0,.45)}
.msstage>.mscov ha-icon{--mdc-icon-size:64px}
.msstage>.msinfo{grid-column:2}
.mscrumb{display:flex;align-items:center;gap:8px;font-size:12.5px;color:var(--hv-dim);letter-spacing:.1em;text-transform:uppercase;min-width:0}
.mscrumb .msct{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.mscrumb .msma{letter-spacing:0}.mscrumb .sp{flex:1}
.mscrumb .btn{flex:none;width:32px;height:32px}
.msstage .mstitle{font-size:30px;font-weight:400;margin:10px 0 2px;line-height:1.15}
.msstage .msartist{font-size:16px;white-space:normal}
.msfoot{grid-column:2;align-self:end;display:flex;flex-direction:column;gap:10px;margin-top:16px;min-width:0}
.msstage .msrow{display:flex;align-items:center;gap:18px;flex-wrap:wrap}
.msstage .msctl{justify-content:flex-start;gap:10px}
.msstage .msvol{flex:none}
.narrow .msstage{grid-template-columns:96px minmax(0,1fr);column-gap:14px;padding:16px;min-height:0}
.narrow .msstage>.mscov{grid-row:1;width:96px;height:96px;border-radius:14px}
.narrow .msstage>.mscov ha-icon{--mdc-icon-size:40px}
.narrow .msstage .mstitle{font-size:21px;margin:6px 0 2px}
.narrow .msstage .msartist{font-size:14px}
.narrow .msfoot{grid-column:1/-1}
.narrow .msstage .msctl{justify-content:center;width:100%}
.narrow .msstage .msvol{justify-content:center;width:100%}
.dense .msstage .msctl .btn{width:52px;height:52px}
.dense .msstage .msctl .btn.big{width:68px;height:68px}
.dense .msstage .msctl .btn.big ha-icon{--mdc-icon-size:36px}
/* Player je Etage als Kacheln, Gruppen als ein Block */
.msfloors>.msfl>.fhead{margin-top:10px}
.msfloors>.msfl:first-child>.fhead{margin-top:0}
.mspgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px;align-items:start}
.mstile{display:flex;flex-direction:column;gap:8px;padding:11px 12px;border-radius:16px;background:var(--hv-surface);border:1px solid transparent;cursor:pointer;min-width:0}
.mstile.on{background:color-mix(in srgb,var(--hv-accent) 12%,transparent);border-color:color-mix(in srgb,var(--hv-accent) 35%,transparent)}
.mstile.sel{box-shadow:inset 0 0 0 2px var(--hv-accent)}
.mstile .mstop{align-items:center;gap:10px}
.mstile .mscov{width:46px;height:46px;border-radius:10px}
.mstile .mscov ha-icon{--mdc-icon-size:22px}
.mstile .msname b{font-size:14px}
.msline{font-size:12.5px;color:var(--hv-dim);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mstile .mspb{width:38px;height:38px;border-radius:50%;flex:none}
.mstile.on .mspb{background:var(--hv-accent);color:#0d1117}
.mstile .msvol .btn{width:28px;height:28px;flex:none}
.mstile .msvv{min-width:36px;font-size:12.5px}
.msgrpb{grid-column:1/-1;display:flex;flex-direction:column;gap:10px;padding:12px 14px;border-radius:16px;background:color-mix(in srgb,var(--hv-accent) 8%,transparent);border:1px dashed color-mix(in srgb,var(--hv-accent) 40%,transparent)}
.msgh{display:flex;align-items:center;gap:8px;flex-wrap:wrap;min-width:0}
.msgh>ha-icon{--mdc-icon-size:18px;color:var(--hv-accent)}
.msgh b{font-size:14px;font-weight:600}.msgh small{font-size:12px;color:var(--hv-dim)}.msgh .sp{flex:1}
.msgrpb .mspgrid{grid-template-columns:repeat(auto-fill,minmax(210px,1fr))}
.msgv small{font-size:12px;color:var(--hv-dim)}.msgv>ha-icon{--mdc-icon-size:18px;color:var(--hv-dim)}
/* Favoriten: Reiter nach Art, Ziel als Raum-Chips, Cover-Kacheln */
.msfav{padding:14px 16px 16px;display:flex;flex-direction:column;gap:12px}
.msfhd{display:flex;align-items:center;gap:8px}
.msfhd>ha-icon{--mdc-icon-size:20px;color:var(--hv-dim)}
.msfhd b{font-size:15px;font-weight:600}
.msfhd .sp{flex:1}
.mstabs,.mstgt{display:flex;gap:6px;flex-wrap:wrap;align-items:center}
.mstgt small{font-size:12px;color:var(--hv-dim);margin-right:2px}
.msfavs{display:grid;grid-template-columns:repeat(auto-fill,minmax(112px,1fr));gap:12px}
.msfb{display:flex;flex-direction:column;gap:4px;padding:0;border:0;background:none;color:var(--hv-text);font:inherit;font-size:13px;text-align:left;cursor:pointer;min-width:0}
.msfb .fc{position:relative;aspect-ratio:1;border-radius:14px;overflow:hidden;display:grid;place-items:center;color:rgba(255,255,255,.85);background:linear-gradient(135deg,hsl(var(--h,210) 62% 52%),hsl(calc(var(--h,210) + 60) 50% 30%))}
.msfb .fc img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.msfb .fc>ha-icon{--mdc-icon-size:34px}
.msfb .pl{position:absolute;right:7px;bottom:7px;width:30px;height:30px;border-radius:50%;background:rgba(0,0,0,.5);display:grid;place-items:center;color:#fff}
.msfb .pl ha-icon{--mdc-icon-size:18px}
.msfb .fn{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.msfb small{font-size:11.5px;color:var(--hv-dim);margin-top:-2px}
.msnone{grid-column:1/-1;color:var(--hv-faint);font-size:13px}
.narrow .msfavs{display:flex;overflow-x:auto;scrollbar-width:none;padding-bottom:2px}
.narrow .msfb{flex:none;width:104px}
.narrow .mstabs,.narrow .mstgt{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none}
.narrow .mstabs>*,.narrow .mstgt>*{flex:none}
/* Fernseher eingeklappt */
.mstv>summary{display:flex;align-items:center;gap:10px;padding:13px 16px;cursor:pointer;list-style:none}
.mstv>summary::-webkit-details-marker{display:none}
.mstv>summary>ha-icon{--mdc-icon-size:20px;color:var(--hv-dim)}
.mstv>summary b{font-size:15px;font-weight:600}.mstv .gc{font-size:12px;color:var(--hv-dim)}.mstv .sp{flex:1}
.mstv[open]>summary>ha-icon:last-child{transform:rotate(180deg)}
.mstv .msgrid{padding:0 12px 12px;grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}
.mstv .mscard{background:var(--hv-surface);border-color:transparent}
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
.msov .msvol{flex:none}
.msov .msrow{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
/* Schoner: eine Zeile wie Termine, Cover nur so groß wie die Symbole, Titel gekürzt; mit Fotos dunkler Glas-Chip */
.saver .svmusik{max-width:min(36em,100%);min-width:0}
.saver .svmusik img{width:1.2em;height:1.2em;flex:none;border-radius:4px;object-fit:cover}
.saver .svmusik .svmt{display:block;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.saver.ph .svcal .svmusik{padding:4px 14px 4px 8px;border-radius:999px;background:rgba(0,0,0,.35);backdrop-filter:blur(8px)}
.narrow .msgrid,.narrow .mstv .msgrid,.narrow .mspgrid{grid-template-columns:minmax(0,1fr)}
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
    .then((r) => { DATA = { players: Array.isArray(r && r.players) ? r.players : null, favs: Array.isArray(r && r.favs) ? r.favs : [], info: (r && r.fav_info) || {}, at: Date.now() }; })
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
/** Favoriten vom Backend (leer, bis sie geladen sind) */
const msFavs = () => [...((DATA && DATA.favs) || [])];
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

function ctlHTML(eid, big = true, extra = false) {
  const e = esc(eid);
  const x = (k, ic, t) => (extra ? `<button class="btn" data-act="ms-${k}" data-eid="${e}" data-ms="${k}" title="${t}" aria-label="${t}" aria-pressed="false" hidden>${icon(ic)}</button>` : "");
  return `<div class="msctl">${x("shuffle", "mdi:shuffle-variant", "Zufällige Reihenfolge")}
    <button class="btn" data-act="media" data-svc="media_previous_track" data-eid="${e}" data-ms="prev" title="Zurück" aria-label="Zurück">${icon("mdi:skip-previous")}</button>
    <button class="btn${big ? " big" : ""}" data-act="media" data-svc="media_play_pause" data-eid="${e}" data-ms="play" title="Wiedergabe oder Pause" aria-label="Wiedergabe oder Pause">${icon("mdi:play")}</button>
    <button class="btn" data-act="media" data-svc="media_next_track" data-eid="${e}" data-ms="next" title="Weiter" aria-label="Weiter">${icon("mdi:skip-next")}</button>${x("repeat", "mdi:repeat", "Wiederholen")}</div>`;
}
function volHTML(eid) {
  const e = esc(eid);
  return `<div class="msvol"><button class="btn sm" data-act="ms-mute" data-eid="${e}" title="Stumm" aria-label="Stumm">${icon("mdi:volume-high")}</button>
    <button class="btn sm" data-act="vol" data-d="-1" data-vol="${e}" title="Leiser" aria-label="Lautstärke leiser">${icon("mdi:minus")}</button><span class="msvv"></span><button class="btn sm" data-act="vol" data-d="1" data-vol="${e}" title="Lauter" aria-label="Lautstärke lauter">${icon("mdi:plus")}</button></div>`;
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
    } else if (k === "shuffle" || k === "repeat") {
      const can = !off && feat(st, k === "shuffle" ? F.SHUFFLE : F.REPEAT);
      setHidden(b, !can);
      if (!can) return;
      const a = st.attributes, on = k === "shuffle" ? !!a.shuffle : !!a.repeat && a.repeat !== "off";
      b.classList.toggle("on", on); b.setAttribute("aria-pressed", String(on));
      const want = k === "shuffle" ? (on ? "mdi:shuffle-variant" : "mdi:shuffle-disabled") : a.repeat === "one" ? "mdi:repeat-once" : on ? "mdi:repeat" : "mdi:repeat-off";
      const ic = b.querySelector("ha-icon");
      if (ic && ic.getAttribute("icon") !== want) ic.setAttribute("icon", want);
    }
  });
  const vol = el.querySelector(".msvol");
  if (!vol) return;
  const a = (st && st.attributes) || {}, canVol = !off && feat(st, F.VOL) && a.volume_level != null;
  setHidden(vol, !canVol);
  if (!canVol) return;
  const v = Math.round(Number(a.volume_level) * 100);
  if (!(vol._pend > Date.now() - 2500)) setText(vol, ".msvv", a.is_volume_muted ? "stumm" : `${v} %`);
  const mb = vol.querySelector('[data-act="ms-mute"]');
  setHidden(mb, !feat(st, F.MUTE));
  const mi = mb && mb.querySelector("ha-icon"), want = a.is_volume_muted ? "mdi:volume-off" : v < 35 ? "mdi:volume-low" : "mdi:volume-high";
  if (mi && mi.getAttribute("icon") !== want) mi.setAttribute("icon", want);
}

/* ---------- Seite „Musik“ ---------- */
/* Kopfzeile wie Licht (Zähler, Alle pausieren), Bühne „Läuft gerade“ wie der Kopf der Raumseite, Player je Etage als
 * Kacheln (Gruppen als ein Block), Favoriten mit Reitern und Raum-Chips, Fernseher eingeklappt. Große Monitore zweispaltig. */
let STAGE = "";           // Player auf der Bühne (per Tipp auf eine Kachel), sonst der laufende
let TAB = "";             // Reiter der Favoriten ("" = alle)
const cap = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : "");
const stateTxt = (st) => STATE_TXT[st ? st.state : "unavailable"] || (st ? st.state : "");
const platOf = (h, x) => ((h.entities || {})[x.eid] || {}).platform || (x.ma ? MA : "");

/** Gruppen der Musik-Player: Map Leiter → [Leiter, Mitglieder …], nur Player der Visualisierung, ab zwei. Erkannt werden
 * 1. eingeschaltete Gruppen-Player von Music Assistant (mass_player_type „group“, Leiter = der Gruppen-Player selbst),
 * 2. Player von Music Assistant, die dieselbe Warteschlange spielen (active_queue, Leiter = Player mit dieser ID),
 * 3. gekoppelte Player (group_members, Leiter = erster Eintrag). */
function groupsOf(h, rows) {
  const ids = new Set(rows.map((r) => r.eid)), seen = new Set(), out = new Map();
  const attr = (e) => ((h.states[e] || {}).attributes || {});
  const add = (list) => {
    list = [...new Set(list)].filter((e) => ids.has(e) && !seen.has(e));
    if (list.length < 2) return;
    list.forEach((e) => seen.add(e));
    out.set(list[0], list);
  };
  for (const r of rows) {
    if (isGrp(h, r) && !isUnav(h.states[r.eid]) && h.states[r.eid].state !== "off") add([r.eid, ...(attr(r.eid).group_members || [])]);
  }
  const queues = new Map();
  for (const r of rows) {
    const st = h.states[r.eid], q = r.ma && attr(r.eid).active_queue;
    if (!q || seen.has(r.eid) || isUnav(st) || ["off", "idle"].includes(st.state)) continue;
    if (!queues.has(q)) queues.set(q, []);
    queues.get(q).push(r);
  }
  for (const [q, list] of queues) {
    if (list.length < 2) continue;
    const lead = list.find((r) => r.mid === q) || list.find((r) => (attr(r.eid).group_members || []).length > 1) || list[0];
    add([lead.eid, ...list.map((r) => r.eid)]);
  }
  for (const r of rows) if (!seen.has(r.eid) && !isGrp(h, r)) add(attr(r.eid).group_members || []);  // ausgeschalteter Gruppen-Player: keine Gruppe
  return out;
}
/** Gruppen-Player von Music Assistant (eigene Entität für mehrere Lautsprecher) */
const isGrp = (h, r) => !!(r && (r.grp || (r.ma && ((h.states[r.eid] || {}).attributes || {}).mass_player_type === "group")));
/** Name einer Gruppe: Name des Gruppen-Players, sonst die Namen der Mitglieder */
const groupName = (h, rows, list) => {
  const lead = rows.find((x) => x.eid === list[0]);
  return isGrp(h, lead) ? lead.name : namesOf(rows, list).join(" + ");
};
function leaderOf(groups, eid) {
  for (const [l, list] of groups) if (list.includes(eid)) return l;
  return eid;
}
const namesOf = (rows, list) => list.map((e) => (rows.find((x) => x.eid === e) || { name: e }).name);
/** Player, die sich zu r dazuschalten lassen (gleiche Integration, können Gruppen) */
function partnersOf(h, rows, r) {
  if (!r || isGrp(h, r) || !feat(h.states[r.eid], F.GROUP)) return [];  // Gruppen-Player: Mitglieder legt Music Assistant fest
  const mine = platOf(h, r);
  return rows.filter((x) => x.eid !== r.eid && !isGrp(h, x) && platOf(h, x) === mine && feat(h.states[x.eid], F.GROUP) && !isUnav(h.states[x.eid])).map((x) => x.eid);
}
/** Player auf der Bühne: gewählter, sonst laufender, sonst wie Mini-Player */
function stageOf(h, L) {
  const rows = msMusic(h, L, false);
  return rows.find((r) => r.eid === STAGE) || activePlayer(h, L) || msPick(h, rows) || null;
}
/** Player je Etage (Reihenfolge wie die Etagen der Visualisierung); ohne Raum unter „Weitere Player“ */
function floorsOf(ctx, rows) {
  const fl = (ctx._model && ctx._model.floors) || [], at = new Map();
  fl.forEach((f) => f.areas.forEach((a) => at.set(a.id, f.id)));
  const out = fl.map((f) => ({ id: f.id, name: f.name, rows: rows.filter((r) => at.get(r.area) === f.id) }));
  const rest = rows.filter((r) => !at.has(r.area));
  if (rest.length) out.push({ id: "_ms", name: out.some((f) => f.rows.length) ? "Weitere Player" : "Player", rows: rest });
  return out.filter((f) => f.rows.length);
}

/** Karte je Fernseher (Quelle, Ein/Aus) */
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
/** Bühne: Player wechselt per Tipp auf eine Kachel, die Knöpfe bekommen dann dessen Entität */
function stageHTML() {
  return `<section class="glass msstage" data-u="msstage" data-eid="">
    <div class="msbg"></div><div class="mscov"><img alt="" hidden>${icon("mdi:speaker")}</div>
    <div class="msinfo"><div class="mscrumb"><span class="msct"></span><span class="msma" title="Music Assistant" hidden>MA</span><span class="sp"></span>
        <button class="btn sm" data-act="ms-power" data-eid="" title="Ein/Aus" aria-label="Ein oder aus" hidden>${icon("mdi:power")}</button></div>
      <div class="mstitle"></div><div class="msartist"></div></div>
    <div class="msfoot"><div class="msprog" hidden><i></i></div><div class="mstime" hidden><span class="t0"></span><span class="t1"></span></div>
      <div class="msrow">${ctlHTML("", true, true)}${volHTML("")}</div>
      <div class="msx" hidden></div><div class="msgrp" hidden></div></div></section>`;
}
function tileHTML(r) {
  const e = esc(r.eid);
  return `<div class="mstile" data-eid="${e}" data-act="ms-stage" role="button" tabindex="0" title="${esc(r.name)} groß anzeigen">
    <div class="mstop"><div class="mscov"><img alt="" hidden>${icon("mdi:speaker")}</div>
      <div class="msinfo"><div class="msname"><b>${esc(r.name)}</b></div><div class="msline"></div></div>
      <button class="btn mspb" data-act="media" data-svc="media_play_pause" data-eid="${e}" data-ms="play" title="Wiedergabe oder Pause" aria-label="Wiedergabe oder Pause">${icon("mdi:play")}</button></div>
    ${volHTML(r.eid)}</div>`;
}
/** Gruppe als ein Block. Gruppen-Player von Music Assistant: Name und Lautstärke der Gruppe, Kacheln nur der Mitglieder,
 * „Ausschalten“ statt „Trennen“ (der Gruppen-Player bleibt in Music Assistant bestehen). */
function grpHTML(h, rows, list) {
  const by = new Map(rows.map((r) => [r.eid, r])), grp = isGrp(h, by.get(list[0]));
  const tiles = grp ? list.slice(1) : list, vol = grp ? [list[0]] : list;
  const name = grp ? `<b>${esc(by.get(list[0]).name)}</b><small>${esc(namesOf(rows, tiles).join(" + "))}</small>` : `<b>${esc(namesOf(rows, list).join(" + "))}</b><small>Gruppe</small>`;
  const off = grp
    ? `<button class="mschip" data-act="ms-power" data-eid="${esc(list[0])}" title="Gruppe ausschalten">${icon("mdi:power")}Ausschalten</button>`
    : `<button class="mschip" data-act="ms-unjoin" data-eids="${esc(list.slice(1).join(","))}" title="Gruppe auflösen">${icon("mdi:link-variant-off")}Trennen</button>`;
  return `<div class="msgrpb" data-g="${esc(list[0])}"><div class="msgh"${grp ? ` data-act="ms-stage" data-eid="${esc(list[0])}" role="button" tabindex="0" title="Gruppe groß anzeigen"` : ""}>${icon(grp ? "mdi:speaker-multiple" : "mdi:link-variant")}${name}<span class="sp"></span>
      ${off}</div>
    <div class="mspgrid">${tiles.map((e) => (by.has(e) ? tileHTML(by.get(e)) : "")).join("")}</div>
    <div class="msvol msgv"><small>Gemeinsam</small>${icon("mdi:volume-high")}<button class="btn sm" data-act="vol" data-d="-1" data-vol="${esc(vol.join(","))}" title="Leiser" aria-label="Gruppe leiser">${icon("mdi:minus")}</button><span class="msvv"></span><button class="btn sm" data-act="vol" data-d="1" data-vol="${esc(vol.join(","))}" title="Lauter" aria-label="Gruppe lauter">${icon("mdi:plus")}</button></div></div>`;
}

/** extra: weitere Knöpfe im Titel (Durchsage) */
function msPageHTML(p, extra = "") {
  useCss(STIL);
  const h = p._hass, L = p._layout, isAdmin = !!(h.user && h.user.is_admin);
  const edit = isAdmin ? `<button class="pbtn" data-act="go" data-to="einstellungen/musik-und-medien" title="Einstellungen Musik">${icon("mdi:pencil")}<span>Einstellen</span></button>` : "";
  const rows = msPlayers(h, L), music = rows.filter((r) => r.kind === "musik"), tv = rows.filter((r) => r.kind === "tv");
  if (!rows.length) return `<div class="ptitle"><h1>Musik</h1><span class="sp"></span>${edit}</div>
    <div class="glass empty">${icon("mdi:speaker-off")}Kein Player gefunden.<br><small>Music Assistant (Einstellungen → Geräte &amp; Dienste) oder eine andere Integration mit Media-Playern einrichten, z. B. Sonos, Google Cast oder AirPlay.</small></div>`;
  const tvHTML = tv.length ? `<details class="glass mstv"${music.length ? "" : " open"}><summary>${icon("mdi:television")}<b>Fernseher</b><span class="gc" data-u="mscount" data-k="tv"></span><span class="sp"></span>${icon("mdi:chevron-down")}</summary>
      <div class="msgrid">${tv.map((r) => cardHTML(h, r)).join("")}</div></details>` : "";
  const canAll = music.some((r) => partnersOf(h, music, r).length);
  const title = `<div class="ptitle msptitle"><h1>Musik</h1>${music.length ? '<span class="psub mscnt" data-u="mscount"><span class="msdot" hidden></span><span class="ct"></span></span>' : ""}<span class="sp"></span>
    ${music.length ? `<button class="pbtn" data-act="ms-pause-all" title="Alle pausieren">${icon("mdi:pause")}<span>Alle pausieren</span></button>` : ""}
    ${extra}${canAll ? `<button class="pbtn" data-act="ms-all" title="Überall abspielen, was auf der Bühne läuft">${icon("mdi:speaker-multiple")}<span>Überall abspielen</span></button>` : ""}${edit}</div>`;
  if (!music.length) return `${title}${tvHTML}`;
  const floors = floorsOf(p, music), multi = floors.length > 1;
  const fl = floors.map((f) => `<div class="msfl" data-u="msfloor" data-floor="${esc(f.id)}"><div class="fhead">${esc(f.name)}<span class="sp"></span>
      ${multi ? `<button class="pbtn" data-act="ms-pause-all" data-eids="${esc(f.rows.map((r) => r.eid).join(","))}">${icon("mdi:pause")}Etage pausieren</button>` : ""}</div><div class="mspgrid"></div></div>`).join("");
  const favs = `<section class="glass msfav" data-u="msfavs"><div class="msfhd">${icon("mdi:star")}<b>Favoriten</b><span class="sp"></span>
      <button class="btn sm" data-act="ms-reload" title="Favoriten neu laden" aria-label="Favoriten neu laden">${icon("mdi:refresh")}</button></div>
    <div class="mstabs" role="group" aria-label="Art" hidden></div><div class="mstgt" role="group" aria-label="Abspielen in"></div><div class="msfavs"></div></section>`;
  return `${title}<div class="mspage"><div class="msl">${stageHTML()}<div class="msfloors">${fl}</div></div><div class="msr">${favs}${tvHTML}</div></div>`;
}

/** Gruppen: andere Player derselben Integration, die Gruppen können (Music Assistant mit Music Assistant, Sonos mit Sonos …) */
function groupHTML(h, L, r, st) {
  if (!feat(st, F.GROUP) || isUnav(st)) return "";
  const members = (st.attributes.group_members || []).filter((e) => e !== r.eid);
  const rows = msMusic(h, L, false), others = partnersOf(h, rows, r).map((e) => rows.find((x) => x.eid === e));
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
  setText(el, ".msstate", stateTxt(st));
  setCover(el, st, ":scope>.mstop .mscov img, :scope>.mscov img");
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

function updateStage(el, ctx) {
  const h = ctx._hass, L = ctx._layout, r = stageOf(h, L);
  setHidden(el, !r);
  if (!r) return;
  if (el.dataset.eid !== r.eid) {
    el.dataset.eid = r.eid;
    el.querySelectorAll(".msfoot [data-eid], .mscrumb [data-eid]").forEach((b) => { b.dataset.eid = r.eid; });
    el.querySelectorAll(".msrow [data-vol]").forEach((b) => { b.dataset.vol = r.eid; });
  }
  updatePlayer(el, ctx);
  const st = h.states[r.eid], rows = msMusic(h, L, false), groups = groupsOf(h, rows);
  const list = groups.get(leaderOf(groups, r.eid)) || [r.eid], off = isUnav(st) || st.state === "off";
  setText(el, ".msct", `${isPlaying(st) ? "Läuft gerade" : cap(stateTxt(st))} · ${groupName(h, rows, list)}`);
  setHidden(el.querySelector(".mscrumb .msma"), !r.ma);
  if (!el.querySelector(".mstitle").textContent) setText(el, ".mstitle", off ? r.name : "Gerade keine Musik");
  const url = coverOf(st), bg = el.querySelector(".msbg"), want = url ? `url("${url.replace(/["\\]/g, "\\$&")}")` : "";
  if (bg && bg._u !== want) { bg._u = want; bg.style.backgroundImage = want; }
}

function updateTileMs(t, h, sel) {
  const st = h.states[t.dataset.eid], off = isUnav(st) || st.state === "off", { title, artist } = metaOf(st);
  t.classList.toggle("on", isPlaying(st));
  t.classList.toggle("sel", t.dataset.eid === sel);
  const line = off || !title ? cap(stateTxt(st)) : [st.state === "paused" ? "Pause" : "", title, artist].filter(Boolean).join(" · ");
  setText(t, ".msline", line);
  setCover(t, st);
  updateCtl(t, st);
}
/** Etage: Kacheln neu bauen, wenn sich Player oder Gruppen geändert haben, sonst nur auffrischen */
function updateFloorMs(el, ctx) {
  useCss(STIL);
  const h = ctx._hass, L = ctx._layout, rows = msMusic(h, L, false), groups = groupsOf(h, rows);
  const all = floorsOf(ctx, rows), f = all.find((x) => x.id === el.dataset.floor), items = [];
  // Gruppe in der Etage ihres ersten Mitglieds mit Raum (Gruppen-Player haben meist keinen Raum)
  const placed = new Map(all.filter((x) => x.id !== "_ms").flatMap((x) => x.rows.map((r) => [r.eid, x.id])));
  const home = (list) => list.find((e) => placed.has(e)) || list[0];
  for (const r of f ? f.rows : []) {
    const l = leaderOf(groups, r.eid);
    if (!groups.has(l)) items.push([r.eid]);
    else if (home(groups.get(l)) === r.eid) items.push(groups.get(l));
  }
  setHidden(el, !items.length);
  const grid = el.querySelector(":scope>.mspgrid"), key = items.map((i) => i.join("+")).join("|");
  if (grid && grid._k !== key) {
    grid._k = key;
    const by = new Map(rows.map((r) => [r.eid, r]));
    grid.innerHTML = items.map((i) => (i.length > 1 ? grpHTML(h, rows, i) : tileHTML(by.get(i[0])))).join("");
  }
  const sel = (stageOf(h, L) || {}).eid;
  el.querySelectorAll(".mstile").forEach((t) => updateTileMs(t, h, sel));
  el.querySelectorAll(".msgv").forEach((g) => {
    const b = g.querySelector("[data-vol]"), v = b.dataset.vol.split(",").map((e) => Number(((h.states[e] || {}).attributes || {}).volume_level)).filter((x) => Number.isFinite(x));
    setHidden(g, !v.length);
    if (!v.length) return;
    const avg = Math.round(v.reduce((a, b) => a + b, 0) / v.length * 100);
    if (!(g._pend > Date.now() - 2500)) setText(g, ".msvv", `${avg} %`);
  });
}
/** Zähler in der Kopfzeile („2 spielen“) bzw. bei den Fernsehern („2 · aus“) */
function updateCount(el, ctx) {
  const h = ctx._hass, L = ctx._layout;
  if (el.dataset.k === "tv") {
    const tv = msPlayers(h, L, false).filter((r) => r.kind === "tv");
    const on = tv.filter((r) => { const s = h.states[r.eid]; return s && !isUnav(s) && !["off", "standby"].includes(s.state); }).length;
    setText(el, null, `${tv.length} · ${on ? `${on} an` : "aus"}`);
    return;
  }
  const n = msMusic(h, L, false).filter((r) => isPlaying(h.states[r.eid])).length;
  setText(el, ".ct", n ? `${n} ${n === 1 ? "spielt" : "spielen"}` : "nichts läuft");
  setHidden(el.querySelector(".msdot"), !n);
}

/* Favoriten: Art (Reiter), Beschriftung, Symbol */
const FAV_KIND = { radio: ["Sender", "Sender", "mdi:radio"], playlist: ["Playlists", "Playlist", "mdi:playlist-music"], album: ["Alben", "Album", "mdi:album"],
  artist: ["Künstler", "Künstler", "mdi:account-music"], track: ["Titel", "Titel", "mdi:music-note"], podcast: ["Podcasts", "Podcast", "mdi:podcast"],
  eigen: ["Eigene", "Eigener Favorit", "mdi:star-outline"] };
const favKind = (f) => (f.q !== "ha" && FAV_KIND[f.t] ? f.t : "eigen");
const hueOf = (s) => [...String(s)].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 360, 7);
/** Favoriten passend zum gewählten Player: Music Assistant nur für Player von Music Assistant */
function favsFor(r) {
  return ((DATA && DATA.favs) || []).map((f, i) => ({ ...f, i })).filter((f) => f.q !== "ma" || (r && r.ma));
}
/** Ziel der Favoriten: gewählter Player („*“ = überall, mit dem Player der Bühne), sonst der der Bühne */
function targetOf(h, L) {
  const rows = msMusic(h, L, false), r = (TARGET !== "*" && rows.find((x) => x.eid === TARGET)) || stageOf(h, L) || null;
  // gehört der Player zu einer Gruppe, spielt der Favorit auf der ganzen Gruppe
  const l = r && leaderOf(groupsOf(h, rows), r.eid);
  return (l && rows.find((x) => x.eid === l)) || r;
}
/** Raum-Chips „Abspielen in“: Gruppen als ein Chip, dazu „Überall“ */
function targetsOf(h, L) {
  const rows = msMusic(h, L, false), groups = groupsOf(h, rows), out = [];
  for (const r of rows) {
    if (leaderOf(groups, r.eid) !== r.eid) continue;
    out.push({ eid: r.eid, name: groupName(h, rows, groups.get(r.eid) || [r.eid]) });
  }
  if (partnersOf(h, rows, targetOf(h, L)).length) out.push({ eid: "*", name: "Überall", all: true });
  return out;
}
function updateFavs(el, ctx) {
  useCss(STIL);
  const h = ctx._hass, L = ctx._layout, rows = msMusic(h, L, false), tgt = targetOf(h, L);
  const cur = TARGET === "*" ? "*" : tgt ? leaderOf(groupsOf(h, rows), tgt.eid) : "";
  setHtml(el.querySelector(".mstgt"), `<small>Abspielen in</small>${targetsOf(h, L).map((t) => {
    const on = t.eid === cur, ic = on ? "mdi:check" : t.all ? "mdi:speaker-multiple" : "";
    return `<button class="mschip${on ? " on" : ""}" data-act="ms-target" data-eid="${esc(t.eid)}" aria-pressed="${on}">${ic ? icon(ic) : ""}${esc(t.name)}</button>`;
  }).join("")}`);
  const all = favsFor(tgt), box = el.querySelector(".msfavs"), tabs = el.querySelector(".mstabs");
  const kinds = Object.keys(FAV_KIND).filter((k) => all.some((f) => favKind(f) === k));
  if (!kinds.includes(TAB)) TAB = "";
  setHidden(tabs, kinds.length < 2);
  setHtml(tabs, kinds.length < 2 ? "" : [["", "Alle", ""], ...kinds.map((k) => [k, FAV_KIND[k][0], FAV_KIND[k][2]])].map(([k, n, ic]) =>
    `<button class="altab sm${TAB === k ? " on" : ""}" data-act="ms-tab" data-k="${k}" aria-pressed="${TAB === k}">${ic ? icon(ic) : ""}${esc(n)}</button>`).join(""));
  if (!DATA) { setHtml(box, `<span class="msnone">${icon("mdi:loading", "spin")} Lade …</span>`); return; }
  const list = all.filter((f) => !TAB || favKind(f) === TAB);
  if (!list.length) {
    const any = (DATA.favs || []).length;
    const info = DATA.info || {}, user = info.user ? `Music Assistant meldet für den Benutzer „${info.user}“ keine Favoriten. Stimmt der Name unter Einstellungen → Musik und Medien?`
      : "Music Assistant meldet keine Favoriten. Seit Version 2.7 hat dort jeder Benutzer eigene Favoriten: unter Einstellungen → Musik und Medien deinen Benutzer von Music Assistant eintragen.";
    setHtml(box, `<span class="msnone">${esc(any ? "Die Favoriten von Music Assistant spielen nur auf Playern von Music Assistant." : info.ma ? user : "Noch keine Favoriten. In Music Assistant Sender, Playlists, Alben, Künstler oder Titel mit ♥ markieren oder unter Einstellungen → Musik und Medien eigene eintragen.")}</span>`);
    return;
  }
  setHtml(box, list.map((f) => {
    const k = FAV_KIND[favKind(f)];
    return `<button class="msfb" data-act="ms-fav" data-i="${f.i}" title="${esc(f.n)}"><span class="fc" style="--h:${hueOf(f.n)}">${f.bild ? `<img src="${esc(f.bild)}" alt="" loading="lazy">` : icon(FAV_TYPE_ICON[f.t] || k[2])}<span class="pl">${icon("mdi:play")}</span></span><span class="fn">${esc(f.n)}</span><small>${esc(k[1])}</small></button>`;
  }).join(""));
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
  el.querySelectorAll("[data-vol]").forEach((b) => { if (b.dataset.vol !== r.eid) b.dataset.vol = r.eid; });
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
/** Teile der Seite neu zeichnen (Bühne, Etagen, Favoriten) */
const rerun = (p, ...us) => p.shadowRoot.querySelectorAll(us.map((u) => `[data-u="${u}"]`).join(",")).forEach((el) => UPD[el.dataset.u].run(el, p));
async function msAction(p, act, t) {
  const h = p._hass, L = p._layout, rows = msMusic(h, L, false);
  if (act === "ms-reload") { msLoad(h, true); p._toast("Favoriten werden neu geladen"); return; }
  if (act === "ms-stage") {
    STAGE = t.dataset.eid;
    rerun(p, "msstage", "msfloor", "msfavs");
    const st = p.shadowRoot.querySelector('[data-u="msstage"]');
    if (st && st.getBoundingClientRect().top < 0) st.scrollIntoView({ block: "start", behavior: "smooth" });
    return;
  }
  if (act === "ms-target") { TARGET = t.dataset.eid; rerun(p, "msfavs"); return; }
  if (act === "ms-tab") { TAB = t.dataset.k || ""; rerun(p, "msfavs"); return; }
  if (act === "ms-pause-all") {
    const ids = t.dataset.eids ? t.dataset.eids.split(",") : rows.map((r) => r.eid), on = ids.filter((e) => isPlaying(h.states[e]));
    if (!on.length) { p._toast("Gerade läuft nichts"); return; }
    p._call("media_player", "media_pause", { entity_id: on });
    return;
  }
  if (act === "ms-all") {
    const r = stageOf(h, L), m = partnersOf(h, rows, r);
    if (!m.length) { p._toast("Keine weiteren Player zum Dazuschalten"); return; }
    if (await p._call("media_player", "join", { entity_id: r.eid, group_members: m })) p._toast(`Alle Player spielen mit ${r.name}`);
    return;
  }
  if (act === "ms-unjoin") { p._call("media_player", "unjoin", { entity_id: (t.dataset.eids || "").split(",").filter(Boolean) }); return; }
  if (act === "ms-fav") {
    const f = ((DATA && DATA.favs) || [])[Number(t.dataset.i)], r = targetOf(h, L);
    if (!f || !r) return;
    if (TARGET === "*") {
      const m = partnersOf(h, rows, r);
      if (m.length && !(await p._call("media_player", "join", { entity_id: r.eid, group_members: m }))) return;
    }
    const ok = f.q === "ma"
      // Bibliothek je Benutzer (Music Assistant ab 2.7): Favorit für den Benutzer spielen, aus dessen Bibliothek er stammt
      ? await p._call(MA, "play_media", { entity_id: r.eid, media_id: f.id, ...(f.t ? { media_type: f.t } : {}),
        ...(DATA.info && DATA.info.user ? { username: DATA.info.user } : {}) })
      : await p._call("media_player", "play_media", { entity_id: r.eid, media_content_id: f.id, media_content_type: f.t || "music" });
    if (ok) p._toast(`${f.n} ${TARGET === "*" ? "überall" : `in ${r.name}`}`);
    return;
  }
  const eid = t.dataset.eid, st = eid && h.states[eid];
  if (!st) return;
  if (act === "ms-mute") { p._call("media_player", "volume_mute", { entity_id: eid, is_volume_muted: !st.attributes.is_volume_muted }); return; }
  if (act === "ms-power") { p._call("media_player", st.state === "off" ? "turn_on" : "turn_off", { entity_id: eid }); return; }
  if (act === "ms-shuffle") { p._call("media_player", "shuffle_set", { entity_id: eid, shuffle: !st.attributes.shuffle }); return; }
  if (act === "ms-repeat") { p._call("media_player", "repeat_set", { entity_id: eid, repeat: { off: "all", all: "one", one: "off" }[st.attributes.repeat || "off"] || "off" }); return; }
  if (act === "ms-join") {
    const m = t.dataset.m, inGroup = (st.attributes.group_members || []).includes(m);
    if (inGroup) p._call("media_player", "unjoin", { entity_id: m });
    else p._call("media_player", "join", { entity_id: eid, group_members: [m] });
  }
}
/** Entitäten, auf die Seite, Kopfzeile und Karte hören */
const msWatch = (el, c) => msMusic(c._hass, c._layout, false).map((r) => r.eid);
const msAllWatch = (el, c) => msPlayers(c._hass, c._layout, false).map((r) => r.eid);
const playerWatch = (el) => [el.dataset.eid];

export { activePlayer, F as MS_F, localPlayers, msAction, msAllWatch, msCardHTML, msFavs, msHeadHTML, msListen, msLoad, msMusic, msOn, msPageHTML, msPick, msPlayers, msUnlisten, msWatch, partnersOf, playerWatch, saverMusikHTML, stageHTML, stageOf, updateCard, updateCount, updateFavs, updateFloorMs, updateHead, updatePlayer, updateStage };
