/* Haus Visualisierung – Anwesenheits-Simulation: Einstellungen, Status und Protokoll (Reiter „Sicherheit“).
 * Geplant und geschaltet wird im Backend (presence.py); hier nur Auswahl der Geräte und Anzeige. */

import { DOMAIN } from "./version.js";
import { entName, esc, HOUSE_MODES, icon, setHidden } from "./grundlagen.js";
import { ALARMS } from "./warnungen.js";

const SIM_RE = /^(light|cover|switch|input_boolean)\./;
const clock = (ts) => new Date(ts * 1000).toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
const dayTxt = (iso) => { const [y, m, d] = iso.split("-").map(Number); return new Date(y, m - 1, d).toLocaleDateString("de-DE", { weekday: "short", day: "2-digit", month: "2-digit" }); };

/** Status vom Backend holen (einmal je Aufruf der Einstellungen bzw. per „Aktualisieren“). */
function loadSim(p, preview = false) {
  if (p._simInfo || p._simLoading || !p._hass.callWS) return;
  p._simLoading = true;
  p._hass.callWS({ type: `${DOMAIN}/presence_sim`, ...(preview ? { preview: true } : {}) }).then((r) => { p._simInfo = r; })
    .catch(() => { p._simInfo = { active: false, next: [], log: [], planned: 0, note: "" }; })
    .finally(() => { p._simLoading = false; if (p._view === "einstellungen") { p._dirty = true; p._flush(); } });
}

function statusHTML(info) {
  if (!info) return '<div class="srow"><span class="lbl"><small>Lade …</small></span></div>';
  const head = info.active
    ? `Läuft${info.source ? ` – Vorlage ${esc(dayTxt(info.source))}` : ""}, noch ${info.planned} Schaltvorgänge heute`
    : info.preview && info.source ? `Vorschau: So liefe es heute nach dem Muster von ${esc(dayTxt(info.source))}` : "Läuft gerade nicht.";
  const row = (n) => `<li class="${n.skip ? "skip" : ""}"><b>${clock(n.ts)}</b> ${esc(n.name)} ${esc(n.action)}${n.skip ? ` – wartet, ${esc(n.skip)}` : ""}</li>`;
  const all = info.next || [], next = all.slice(0, 8).map(row).join(""), rest = all.slice(8).map(row).join("");
  const wait = (info.waiting || []).map((w) => `<li>${esc(w.name)} ${esc(w.action)} – ${esc(w.why)}</li>`).join("");
  const log = (info.log || []).slice(-8).reverse().map((e) => `<li class="${e.type === "fehler" ? "err" : ""}"><b>${clock(e.ts)}</b> ${esc(e.text)}</li>`).join("");
  return `<div class="srow simst"><span class="lbl">${icon(info.active ? "mdi:play-circle-outline" : "mdi:pause-circle-outline")} ${head}${info.note ? `<small class="st">${esc(info.note)}</small>` : ""}</span>
      ${info.active ? "" : `<button class="pbtn sm" data-act="s-sim-preview">${icon("mdi:eye-outline")}Vorschau für heute</button>`}
      <button class="pbtn sm" data-act="s-sim-refresh">${icon("mdi:refresh")}Aktualisieren</button></div>
    ${wait ? `<div class="srow sub"><span class="lbl"><small>Wartet</small><ul class="simlist">${wait}</ul></span></div>` : ""}
    ${next ? `<div class="srow sub"><span class="lbl"><small>${info.preview ? "Geplant" : "Als Nächstes"}</small><ul class="simlist">${next}</ul>${rest ? `<details class="simmore"><summary>${all.length - 8} weitere</summary><ul class="simlist">${rest}</ul></details>` : ""}</span></div>` : ""}
    ${log ? `<div class="srow sub"><span class="lbl"><small>Protokoll</small><ul class="simlist">${log}</ul></span></div>` : ""}`;
}

/** Abschnitt „Anwesenheits-Simulation“ in den Einstellungen. */
function simSettingsHTML(p, D) {
  loadSim(p);
  const S = D.presence_sim, h = p._hass, ids = Object.keys(h.states);
  const opt = (e) => `<option value="${esc(e)}">${esc(entName(h, e))}</option>`;
  const tg = (path, on) => `<label class="tgl"><input type="checkbox" data-set="${path}" data-bool="1" ${on ? "checked" : ""}><span></span></label>`;
  const chips = S.entities.map((e) => `<span class="pin">${esc(h.states[e] ? entName(h, e) : e)}<button data-act="s-sim-del" data-eid="${esc(e)}" aria-label="Entfernen" title="Entfernen">${icon("mdi:close")}</button></span>`).join("");
  const mchips = `<span class="mchips wrap">${HOUSE_MODES.map(([k, t, i]) => `<button class="mchip lbl${S.modes.includes(k) ? " on" : ""}" data-act="s-mode-chip" data-path="presence_sim.modes" data-m="${k}" aria-pressed="${S.modes.includes(k)}">${icon(i)}${t}</button>`).join("")}</span>`;
  // Ausnahmen: Räume der gewählten Lichter (und schon gewählte Räume)
  const areaOf = (e) => { const r = (h.entities || {})[e] || {}; return r.area_id || ((h.devices || {})[r.device_id] || {}).area_id || ""; };
  const vis = S.visible || [];
  const areas = [...new Set([...[...S.entities.filter((e) => !e.startsWith("cover.")), S.tv_light].filter(Boolean).map(areaOf), ...vis])].filter(Boolean);
  const aname = (a) => ((h.areas || {})[a] || {}).name || a;
  const vchips = areas.sort((a, b) => aname(a).localeCompare(aname(b), "de")).map((a) => `<button class="mchip lbl${vis.includes(a) ? " on" : ""}" data-act="s-sim-room" data-area="${esc(a)}" aria-pressed="${vis.includes(a)}">${esc(aname(a))}</button>`).join("");
  const time = (k, l) => `<input class="inp s" type="time" data-set="presence_sim.${k}" value="${esc(S[k])}" aria-label="${l}">`;
  return `<div class="set glass" data-sec="presence_sim"><h2>${icon("mdi:home-lightbulb-outline")}Anwesenheits-Simulation</h2>
    <p class="hint">Im Urlaub schaltet Home Assistant die ausgewählten Lichter und Rollos wie an einem echten Tag der letzten Wochen (aus dem Verlauf, bevorzugt derselbe Wochentag), leicht zufällig verschoben. Als Vorlage zählen nur Tage, an denen jemand zu Hause war. Läuft im Hintergrund, auch ohne offenes Panel, und endet sofort, wenn der Hausmodus wechselt – z. B. bei der Rückkehr. Benötigt den Recorder (Verlauf).</p>
    <div class="srow"><span class="lbl">Anwesenheit simulieren</span>${tg("presence_sim.enabled", S.enabled)}</div>
    <div class="srow"><span class="lbl">In diesen Hausmodi<small>Standard: Urlaub</small></span>${mchips}</div>
    ${S.modes.includes("abwesend") ? `<div class="srow sub"><span class="lbl">Bei „Abwesend“ erst nach<small>Stunden und nur, wenn es dunkel ist; 0 = sofort, auch tagsüber</small></span><input class="inp s" type="number" min="0" max="48" data-set="presence_sim.away_h" data-num="1" value="${S.away_h}"><span class="rl">h</span></div>` : ""}
    <div class="srow"><span class="lbl">Zusätzlich per Schalter<small>optional; solange er an ist, läuft die Simulation unabhängig vom Hausmodus (input_boolean oder switch)</small></span>
      <input class="inp w" list="dl-sim-sw" data-set="presence_sim.switch" value="${esc(S.switch)}" placeholder="input_boolean.…"><datalist id="dl-sim-sw">${ids.filter((e) => /^(input_boolean|switch)\./.test(e)).map(opt).join("")}</datalist></div>
    <div class="srow"><span class="lbl">Vorlage aus den letzten Wochen<small>Anzahl Wochen im Verlauf (1–4)</small></span><input class="inp s" type="number" min="1" max="4" data-set="presence_sim.weeks" data-num="1" value="${S.weeks}"></div>
    <div class="srow"><span class="lbl">Zufällig verschieben um bis zu<small>Minuten früher oder später, damit es nicht jede Woche gleich aussieht</small></span><input class="inp s" type="number" min="0" max="60" data-set="presence_sim.jitter" data-num="1" value="${S.jitter}"><span class="rl">min</span></div>
    <div class="fl-title">Geräte</div>
    <div class="srow">${chips ? `<div class="pins" style="padding-left:0">${chips}</div>` : '<span class="lbl"><small>Noch keine Geräte – Lichter und Rollos hinzufügen.</small></span>'}</div>
    <div class="srow"><input class="inp w" list="dl-sim" placeholder="Licht oder Rollo hinzufügen, z. B. light.wohnzimmer_decke" data-sim-input="1"><datalist id="dl-sim">${ids.filter((e) => SIM_RE.test(e) && !S.entities.includes(e)).map(opt).join("")}</datalist>
      <button class="pbtn" data-act="s-sim-add">${icon("mdi:plus")}Hinzufügen</button></div>
    <div class="fl-title">Regeln</div>
    <div class="srow"><span class="lbl">Licht nur bei Dunkelheit</span>${tg("presence_sim.only_dark", S.only_dark)}</div>
    <div class="srow"><span class="lbl">Kein Licht hinter geschlossenen Rollos<small>wenn alle Rollos des Raums unten sind</small></span>${tg("presence_sim.behind_covers", S.behind_covers)}</div>
    ${S.behind_covers ? `<div class="srow sub"><span class="lbl">Licht trotzdem schalten in<small>Räume, deren Licht man von außen sieht</small></span>${vchips ? `<span class="mchips wrap">${vchips}</span>` : '<span class="lbl"><small>Erst Lichter hinzufügen, die einem Bereich zugeordnet sind.</small></span>'}</div>` : ""}
    <div class="srow"><span class="lbl">Rollos sicher fahren<small>nicht bei Sturm, nicht nach unten bei offenem Fenster</small></span>${tg("presence_sim.safe", S.safe)}</div>
    <div class="srow"><span class="lbl">Am Ende aufräumen<small>Lichter aus, die die Simulation eingeschaltet hat</small></span>${tg("presence_sim.cleanup", S.cleanup)}</div>
    <div class="srow"><span class="lbl">Fernseher nachahmen<small>optional; diese Lampe wechselt abends unregelmäßig die Helligkeit</small></span>
      <input class="inp w" list="dl-sim-tv" data-set="presence_sim.tv_light" value="${esc(S.tv_light)}" placeholder="light.…"><datalist id="dl-sim-tv">${ids.filter((e) => e.startsWith("light.")).map(opt).join("")}</datalist></div>
    ${S.tv_light ? `<div class="srow sub"><span class="lbl">Fernsehzeit</span>${time("tv_from", "Fernsehzeit von")}<span class="rl">bis</span>${time("tv_to", "Fernsehzeit bis")}</div>` : ""}
    <div class="fl-title">Status</div>
    ${statusHTML(p._simInfo)}
  </div>`;
}

/** Klicks im Abschnitt; true = erledigt. */
function simAction(p, act, t) {
  const D = p._draft;
  if (act === "s-sim-refresh") { p._simInfo = null; loadSim(p); p._dirty = true; p._flush(); return true; }
  if (act === "s-sim-preview") {
    if (p._draft && JSON.stringify(p._draft.presence_sim) !== JSON.stringify(p._layout.presence_sim)) { p._toast("Erst speichern, dann zeigt die Vorschau den neuen Stand"); return true; }
    p._simInfo = null; loadSim(p, true); p._dirty = true; p._flush(); return true;
  }
  if (!D) return false;
  const S = D.presence_sim;
  if (act === "s-sim-add") {
    const inp = p.shadowRoot.querySelector("[data-sim-input]");
    const v = inp && inp.value.trim();
    if (!v) return true;
    if (!SIM_RE.test(v)) { p._toast("Nur Lichter, Rollos und Schalter"); return true; }
    if (!p._hass.states[v]) { p._toast(`Entität ${v} nicht gefunden`); return true; }
    if (!S.entities.includes(v)) S.entities = [...S.entities, v];
  } else if (act === "s-sim-del") {
    S.entities = S.entities.filter((e) => e !== t.dataset.eid);
  } else if (act === "s-sim-room") {
    const a = t.dataset.area, cur = S.visible || [];
    S.visible = cur.includes(a) ? cur.filter((x) => x !== a) : [...cur, a];
  } else return false;
  p._rerenderSettings();
  return true;
}

/* ---------- Kopfzeile: Schild, solange die Simulation läuft ---------- */
const simBtnHTML = (L) => L.presence_sim && L.presence_sim.enabled
  ? `<button class="hmode simb" data-u="sim" data-act="go" data-to="einstellungen/anwesenheits-simulation" title="Anwesenheits-Simulation läuft" aria-label="Anwesenheits-Simulation läuft" hidden>${icon("mdi:home-lightbulb-outline")}<span class="hml">Simulation</span></button>` : "";
const updateSim = (el) => setHidden(el, !(ALARMS && ALARMS.mode && ALARMS.mode.sim));

export { simAction, simBtnHTML, simSettingsHTML, updateSim };
