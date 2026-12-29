/* Haus Visualisierung – Heimkommen: „Tobias ist in etwa 10 min zuhause“.
 * Erkannt, gemeldet und geschaltet wird im Backend (heimkommen.py); hier nur Anzeige (Schild am Personenbild,
 * Hinweis im Schoner) aus dem Schnappschuss des Alarmmanagers und der Abschnitt in den Einstellungen. */

import { entName, esc, icon } from "./grundlagen.js";
import { modeOptions, optName, ventEntities, ventMode } from "./lueftung.js";
import { ALARMS } from "./warnungen.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("heimkommen", `
.hmpers{border:1px solid rgba(255,255,255,.08);border-radius:12px;padding:6px 10px;margin:6px 0}
.hmpers.off{opacity:.55}
.hmpers .hmhead{display:flex;align-items:center;gap:10px;font-weight:600;padding:4px 0}
.hmpers .hmhead .sp{flex:1}
`);

const ACT_RE = /^(scene|script|light|switch|input_boolean|fan)\./;
const pid = (eid) => eid.replace(/^person\./, "");

/** Laufende Heimfahrten: [{ eid, name, min, soon, dist }] (nur mit Heimkommen an). */
function heimTrips(now = Date.now()) {
  const H = (ALARMS && ALARMS.heim) || {};
  return Object.entries(H).map(([eid, t]) => ({ eid, name: t.name, soon: !!t.soon, dist: t.dist, min: Math.max(1, Math.round((t.arrive * 1000 - now) / 60000)) }))
    .sort((a, b) => a.min - b.min);
}

/** Alle, die nicht zuhause sind, mit Fahrzeit nach Hause: [{ eid, name, min, km, route, luft, at, arrive }]; `arrive` nur bei einer Heimfahrt. */
const heimWege = (now = Date.now()) => ((ALARMS && ALARMS.wege) || []).map((w) => (w.arrive ? { ...w, min: Math.max(1, Math.round((w.arrive * 1000 - now) / 60000)) } : w));

/** Schild „10′“ am Personenbild (Kopfzeile); ohne Heimfahrt entfernt. */
function heimBadge(el) {
  const t = heimTrips().find((x) => x.eid === el.dataset.eid);
  let b = el.querySelector(".eta");
  if (!t) { if (b) b.remove(); return ""; }
  if (!b) { b = document.createElement("span"); b.className = "eta"; el.appendChild(b); }
  b.textContent = `${t.min}′`;
  b.classList.toggle("soon", t.soon);
  return ` · in etwa ${t.min} min zuhause`;
}

/** Hinweis im Bildschirmschoner: „Tobias in etwa 10 min zuhause“ (leer ohne Heimfahrt). */
function heimSaverHTML() {
  return heimTrips().map((t) => `<span class="svheim">${icon("mdi:home-import-outline")}${esc(t.name)} in etwa ${t.min} min zuhause</span>`).join("<br>");
}

/** Abschnitt „Heimkommen“ in den Einstellungen (Bereich Sicherheit). */
function heimSettingsHTML(p, D) {
  useCss(STIL);
  const H = D.heim, h = p._hass, ids = Object.keys(h.states);
  const persons = ids.filter((e) => e.startsWith("person."));
  const opt = (e) => `<option value="${esc(e)}">${esc(entName(h, e))}</option>`;
  const tg = (path, on) => `<label class="tgl"><input type="checkbox" data-set="${path}" data-bool="1" ${on ? "checked" : ""}><span></span></label>`;
  const VM = ventMode(h, ventEntities(h, D), D), vopts = modeOptions(VM.st);
  const wazeOk = !!(h.services && h.services.waze_travel_time && h.services.waze_travel_time.get_travel_times);
  const card = (eid) => {
    const id = pid(eid), P = (H.persons && H.persons[id]) || {}, on = P.enabled !== false, base = `heim.persons.${id}`;
    const st = h.states[eid], gps = st && st.attributes.latitude !== undefined;
    const chips = (P.ents || []).map((e) => `<span class="pin">${esc(h.states[e] ? entName(h, e) : e)}<button data-act="s-heim-del" data-p="${esc(id)}" data-eid="${esc(e)}" aria-label="Entfernen" title="Entfernen">${icon("mdi:close")}</button></span>`).join("");
    return `<div class="hmpers${on ? "" : " off"}">
      <div class="hmhead">${icon("mdi:account")}<span>${esc(entName(h, eid))}</span><span class="sp"></span>${gps ? "" : '<small class="st">kein GPS-Standort</small>'}${tg(`${base}.enabled`, on)}</div>
      <div class="srow"><span class="lbl">Fahrzeit-Sensor<small>optional; hat Vorrang vor Waze und der Schätzung aus dem GPS</small></span>
        <input class="inp w" list="dl-heim-sensor" data-set="${base}.travel" value="${esc(P.travel || "")}" placeholder="sensor.…"></div>
      <div class="srow"><span class="lbl">Einschalten<small>Szenen, Lichter, Schalter oder Skripte</small></span>${chips ? `<div class="pins" style="padding-left:0">${chips}</div>` : ""}</div>
      <div class="srow"><input class="inp w" list="dl-heim-act" placeholder="z. B. scene.ankommen oder light.flur" data-heim-input="${esc(id)}">
        <button class="pbtn sm" data-act="s-heim-add" data-p="${esc(id)}">${icon("mdi:plus")}Hinzufügen</button></div>
      ${vopts.length ? `<div class="srow"><span class="lbl">Lüftung</span><select class="inp" data-set="${base}.vent"><option value="">nicht ändern</option>${vopts.map((o) => `<option value="${esc(o)}" ${P.vent === o ? "selected" : ""}>${esc(optName(VM, o))}</option>`).join("")}</select></div>` : ""}
    </div>`;
  };
  return `<div class="set glass" data-sec="heim"><h2>${icon("mdi:home-import-outline")}Heimkommen</h2>
    <p class="hint">Erkennt aus dem GPS-Standort der Companion-App, wer gerade nach Hause kommt, und schätzt die Ankunft (über Waze mit Verkehr, sonst aus der Luftlinie). Die Personen in der Kopfzeile bekommen ein Schild mit den Minuten, der Bildschirmschoner und die Wanddisplays zeigen „kommt heim“. Rechtzeitig vor der Ankunft gibt es auf Wunsch eine leise Meldung an alle, die schon zuhause sind, und Licht oder Lüftung gehen an. Alarmanlage und Türschloss werden nie automatisch geschaltet.</p>
    <div class="srow"><span class="lbl">Heimkommen erkennen</span>${tg("heim.enabled", H.enabled)}</div>
    <div class="srow"><span class="lbl">Fahrzeit über Waze<small>mit Live-Verkehr, kostenlos, ohne API-Schlüssel</small>${wazeOk ? "" : '<small class="st">Waze-Integration nicht eingerichtet: Schätzung aus der Luftlinie</small>'}</span>${tg("heim.waze", H.waze !== false)}</div>
    <div class="srow"><span class="lbl">Melden und schalten ab<small>Minuten vor der geschätzten Ankunft</small></span><input class="inp s" type="number" min="1" max="60" data-set="heim.minutes" data-num="1" value="${H.minutes}"><span class="rl">min</span></div>
    <div class="srow"><span class="lbl">Meldung an alle, die zuhause sind<small>leise Push-Meldung „… kommt heim“, verschwindet bei der Ankunft</small></span>${tg("heim.notify", H.notify !== false)}</div>
    <div class="srow"><span class="lbl">Aktionen nur, wenn niemand zuhause ist</span>${tg("heim.only_empty", H.only_empty !== false)}</div>
    <div class="fl-title">Personen</div>
    ${persons.length ? persons.map(card).join("") : '<p class="hint">Keine Personen gefunden. Personen legst du in Home Assistant unter Einstellungen → Personen an.</p>'}
    <datalist id="dl-heim-sensor">${ids.filter((e) => e.startsWith("sensor.")).map(opt).join("")}</datalist>
    <datalist id="dl-heim-act">${ids.filter((e) => ACT_RE.test(e)).map(opt).join("")}</datalist>
  </div>`;
}

/** Klicks im Abschnitt; true = erledigt. */
function heimAction(p, act, t) {
  const D = p._draft;
  if (!D) return false;
  const id = t.dataset.p;
  const P = (D.heim.persons[id] = { enabled: true, travel: "", ents: [], vent: "", ...(D.heim.persons[id] || {}) });
  if (act === "s-heim-add") {
    const inp = [...p.shadowRoot.querySelectorAll("[data-heim-input]")].find((x) => x.dataset.heimInput === id);
    const v = inp && inp.value.trim();
    if (!v) return true;
    if (!ACT_RE.test(v)) { p._toast("Nur Szenen, Skripte, Lichter und Schalter"); return true; }
    if (!p._hass.states[v]) { p._toast(`Entität ${v} nicht gefunden`); return true; }
    if (!P.ents.includes(v)) P.ents = [...P.ents, v];
  } else if (act === "s-heim-del") {
    P.ents = P.ents.filter((e) => e !== t.dataset.eid);
  } else return false;
  p._rerenderSettings();
  return true;
}

export { heimAction, heimBadge, heimSaverHTML, heimSettingsHTML, heimTrips, heimWege };
