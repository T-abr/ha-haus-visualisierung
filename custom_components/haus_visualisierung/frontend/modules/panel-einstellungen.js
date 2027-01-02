/* Haus Visualisierung – Einstellungen: Reiter, Formulare, Sortieren, Eingaben übernehmen.
 * Wird in panel.js mit den anderen Teilen zur Klasse des Panels zusammengesetzt. */

import { DOMAIN, VERSION } from "./version.js";
import { BUILTIN_MODES, dc, entName, esc, HOUSE_MODES, icon, instant, NAV } from "./grundlagen.js";
import { buildModel, linkMode, PRESENCE_DC } from "./modell.js";
import { ALARMS } from "./warnungen.js";
import { techCfg, WB_MODES } from "./technik.js";
import { FACES, guessFace, homeLoc, weatherIdOf } from "./wetter.js";
import { solarCfg } from "./prognose.js";
import { simSettingsHTML } from "./anwesenheit.js";
import { weckInput, weckSettingsHTML } from "./aufwachen.js";
import { heimSettingsHTML } from "./heimkommen.js";
import { gwSettingsHTML } from "./gewohnheiten.js";
import { lpSettingsHTML } from "./ladeplan.js";
import { ortSettingsHTML } from "./standorte.js";
import { vkSettingsHTML } from "./verkehr.js";
import { sgSettingsHTML } from "./saugroboter.js";
import { pushInput, pushPersonsHTML } from "./personen.js";
import { calKind } from "./termine.js";
import { esSettingsHTML } from "./essen.js";
import { KINDS as LS_KINDS, listKind } from "./listen.js";
import { dsSettingsHTML } from "./durchsage.js";
import { localPlayers } from "./musik.js";
import { kalCals } from "./kalender.js";
import { applList } from "./geraete.js";
import { maintSettingsHTML } from "./wartung.js";
import { assignDevice, displayInput, displaySettingsHTML } from "./wanddisplay.js";
import { defaultSettingsHTML } from "./standard.js";
import { clientsHTML } from "./verbunden.js";
import { pinSettingsHTML } from "./pin.js";
import { wxSettingsHTML } from "./wetterwarnung.js";
import { problems, systemFile, systemSettingsHTML } from "./system.js";
import { markDirty, placeTip, secIndex, sectionize, sideHTML, tabOfSec } from "./einstellungen.js";
import { CALC_IDS, calcOwn, headerOf } from "./solar.js";
import { waterCfg } from "./wasser.js";
import { navDesktopHTML, navSet, navSettingsHTML, OLD_VIEWS } from "./navigation.js";
import { haPages } from "./erkennung.js";
import { isCw300, LV_FIELDS, LV_MODES, lvPanel, MODES as LV_MODE_KEYS, modeOptions, ventEntities, ventMode } from "./lueftung.js";
import { stEntities } from "./heizung.js";
import { airSettingsHTML } from "./luft.js";
import { autoSwitch, oneCamPerDevice, protectCams, pvPanel } from "./kameras.js";
import { planSettingsHTML } from "./grundriss.js";
import { hausbauHTML } from "./hausbau.js";
import { hauspaketHTML } from "./hauspaket.js";
import { designHTML } from "./design.js";
import { detectedSensors, SENS_RULES, sensorBtnHTML, sensorListHTML, setSensor } from "./alarmsensoren.js";
import { stapelHTML, sucheHTML } from "./design-haus.js";
import { defCss, useCss } from "./stile.js";

/* Stile dieses Moduls (kommen erst in die Seite, wenn es etwas anzeigt) */
const STIL = defCss("panel-einstellungen", `
/* Einstellungen */
.srow.hiddenarea .lbl{opacity:.45;text-decoration:line-through}
/* Einstellungen: Seitenleiste mit Bereichen und Abschnitten, rechts ein Abschnitt; am Handy Liste → Abschnitt */
.sside{position:sticky;top:8px;max-height:calc(100vh - var(--hv-top,0px) - 110px);overflow-y:auto;scrollbar-width:thin;display:grid;gap:10px;padding-right:2px}
.smain{min-width:0}
.smain>.set{margin-top:0}
.sback{display:none;margin-bottom:12px}
.narrow .sside{position:static;max-height:none;overflow:visible}
.narrow .slist .smain,.narrow .sdetail .sside{display:none}
/* Platz unter der Liste: sonst läge die Speichern-Leiste über den letzten Bereichen */
.narrow .sgrid.slist,.narrow .sgrid.sdetail{padding-bottom:84px}
.narrow .sdetail .sback{display:inline-flex}
.drag{flex:none;display:inline-flex;align-items:center;justify-content:center;width:28px;height:32px;margin:0 -2px 0 -6px;border-radius:8px;color:var(--hv-faint);cursor:grab;touch-action:none}
.drag:hover,.drag:focus-visible{color:var(--hv-text);background:var(--hv-surface)}
.drag ha-icon{--mdc-icon-size:20px}
.fl-title .drag{width:24px;height:24px;margin:0 -4px 0 -4px}
.fl-title .drag ha-icon{--mdc-icon-size:18px}
.sortl{position:relative}
.sortl>.sitem+.sitem>.srow:first-child,.sortl>.srow.sitem+.srow.sitem{border-top:1px solid var(--hv-line)}
.sitem.dragging{position:relative;z-index:5;cursor:grabbing;border-radius:12px;background:rgba(30,40,60,.92);box-shadow:0 10px 30px rgba(0,0,0,.45);transition:none}
.sitem.dragging>.srow{border-top-color:transparent!important}
.pin.sitem{cursor:grab;touch-action:pan-y;user-select:none}
.pin.sitem.dragging{background:rgba(124,196,255,.3)}
.actcard.dragging{background:rgba(30,40,60,.95)}
.sorting .sitem:not(.dragging){transition:transform .12s}
.flb+.flb{margin-top:4px}
.techfound{color:var(--hv-text)!important;background:var(--hv-surface);border-radius:10px;padding:7px 10px}
.techman{gap:10px}
.tml{display:flex;flex-direction:column;gap:3px}
.tml small{font-size:12px;color:var(--hv-dim)}
.savebar{position:sticky;bottom:12px;display:flex;gap:10px;align-items:center;justify-content:flex-end;padding:12px 16px;margin-top:8px;z-index:3}
/* Nur bei offenen Änderungen sichtbar (Klasse dirty, siehe markDirty) */
.savebar:not(.dirty){display:none}
.savebar .msg{flex:1;color:var(--hv-dim);font-size:13px}
.savebar .where{flex:1;min-width:0;color:var(--hv-dim);font-size:12px}
.savebar.dirty .msg{flex:0 1 auto;color:var(--hv-text);font-weight:600}
/* ====== Eingebettete Panels ====== */
.lmode{width:auto;min-width:150px}
/* Schmal (Handy, kleines Tablet) */
/* Handy: fest über der Navigationsleiste (sticky hing wegen des Innenabstands von .main mitten im Bild) */
.narrow .savebar{position:fixed;left:calc(var(--hv-rail-left,0px) + 8px);width:calc(var(--hv-rail-width,100%) - 16px);box-sizing:border-box;bottom:calc(74px + env(safe-area-inset-bottom));margin:0}
.narrow .sgrid{padding-bottom:76px}
.narrow .savebar .where{display:none}
.narrow .savebar .msg{min-width:0;font-size:12px}
.narrow .savebar.dirty .msg{flex:1}
/* ---------- Hausmodus ---------- */
.mlegend{display:flex;flex-wrap:wrap;align-items:center;gap:4px 12px;margin:2px 0 6px;color:var(--hv-dim)}
.mlegend small{color:var(--hv-dim)}
.mlist{display:inline-flex;flex-wrap:wrap;gap:4px 12px}
.mleg{display:inline-flex;align-items:center;gap:4px;font-size:12px;color:var(--hv-text)}
.mleg ha-icon{--mdc-icon-size:15px;color:var(--hv-dim)}
/* ---------- Aktionen ---------- */
.actcard{border:1px solid var(--hv-line);border-radius:14px;padding:8px 10px;margin:8px 0;background:var(--hv-surface)}
.actcard.off{opacity:.55}
.actrow{display:flex;flex-wrap:wrap;align-items:center;gap:6px}
.actrow.sub{margin-top:6px;padding-top:6px;border-top:1px dashed var(--hv-line)}
.actrow .inp.xs{width:64px}
.actrow select.wide{max-width:230px}
.actg{display:inline-flex;align-items:center;gap:6px}
.actg small{color:var(--hv-dim);font-size:12px}
.lvchips{display:inline-flex;gap:6px;flex-wrap:wrap}
`);

/* ---------- Einstellungen: Bereiche (Seitenleiste) und Sortieren ---------- */
const SET_TABS = [["raeume", "Haus", "mdi:floor-plan"], ["alarme", "Sicherheit", "mdi:shield-home-outline"], ["meldungen", "Benachrichtigen", "mdi:cellphone-message"],
  ["energie", "Energie", "mdi:solar-power-variant"], ["technik", "Haustechnik", "mdi:home-thermometer-outline"], ["alltag", "Alltag", "mdi:calendar-check-outline"],
  ["displays", "Geräte & Displays", "mdi:tablet-dashboard"],
  ["darstellung", "Darstellung", "mdi:palette-outline"], ["system", "System", "mdi:cog-outline"]];
const tabOf = (t) => (SET_TABS.some(([k]) => k === t) ? t : null);
/* Feste Warnregeln. Die mit eigener Funktion stehen dort (Haushaltsgeräte, Wartung, Wetter, Wasser), nicht unter „Warnungen“. */
const BUILTIN_RULES = [["contacts", "Fenster oder Tür offen", "Warnung"], ["window_heating", "Fenster offen, während der Raum heizt", "Warnung"], ["safety", "Melder ausgelöst (Rauch, Wasser, Gas …)", "Alarm"],
  ["locks", "Schloss entriegelt", "Warnung"], ["garage", "Garagentor oder Tor offen", "Warnung"], ["battery", "Batterien kritisch", "Warnung"], ["offline", "Geräte nicht erreichbar", "Hinweis"],
  ["presence_away", "Bewegung erkannt, während niemand zu Hause ist", "Alarm"], ["alarm_panel", "Alarmanlage ausgelöst (z. B. Alarmo)", "Alarm"],
  ["mold", "Schimmelrisiko – jetzt lüften (Raumfeuchte zu hoch)", "Warnung"], ["appliances", "Fertig melden", "Hinweis"], ["maintenance", "Fällige Wartung melden", "Hinweis"],
  ["weather", "Gilt in diesen Hausmodi", "Warnung"], ["water_flow", "Dauerfluss nachts melden", "Warnung"], ["lueftung", "Störung und Filterwechsel melden", "Alarm · Hinweis"],
  ["luft", "CO₂ lange schlecht melden", "Hinweis"],
  ["kameras", "Kamera offline, alle Kameras nicht erreichbar, Festplatte (nur UniFi Protect)", "Warnung"],
  ["fridge", "Kühlschrank oder Gefriergerät zu warm", "Warnung"], ["frost", "Frostgefahr (Garage, Keller …)", "Warnung"],
  ["heat", "Hitze im Raum", "Hinweis"], ["post", "Briefkasten: Post ist da", "Hinweis"],
  ["grundlast", "Grundlast gestiegen melden", "Hinweis"], ["pv_ertrag", "PV-Ertrag zu niedrig, PV liefert nichts", "Warnung"],
  ["heizanalyse", "Heizungs-Empfehlungen melden", "Hinweis"], ["kamin", "Kamin lohnt sich heute", "Hinweis"], ["sauger", "Saugroboter: Störung, Station, steht herum, fertig", "Warnung · Hinweis"],
  ["standort", "Veraltete Standorte melden", "Hinweis"], ["wallbox", "Auto nicht angesteckt, Ladeziel nicht zu schaffen, fertig", "Warnung · Hinweis"]];
/* Regeln mit eigener Funktion: Haustechnik (Geräte, Wartung, Wetter, Wasser, Lüftung) bzw. Energie (Grundlast, PV-Ertrag) */
const RULE_ELSEWHERE = ["appliances", "maintenance", "weather", "water_flow", "lueftung", "luft", "heizanalyse", "kamin", "sauger"];
const RULE_ENERGY = ["grundlast", "pv_ertrag", "wallbox"];
const RULE_ORT = ["standort"];  // steht bei „Standorte der Personen“, ebenfalls im Bereich Sicherheit
/* Welche Daten zu welchem Reiter gehören (für den Punkt „ungespeichert“). Ein Eintrag ist ein Schlüssel, ein Pfad
   („alerts.builtin.appliances“) oder { k, ohne } = Schlüssel ohne die Pfade, die in einem anderen Reiter stehen. */
const RULE_PATHS = (k) => [`builtin.${k}`, `modes.${k}`];
const FLOW_PATHS = ["flow_from", "flow_to", "flow_min"];
const WACHT_PATHS = ["base_pct", "base_w", "pv_pct", "pv_kwh"];
const SET_TAB_KEYS = {
  raeume: ["area_order", "hidden_areas", "floor_order", "outdoor_floors", "pins", "favorites", "links", "hide_labels", "grundriss", "hausbau", "hauspaket"],
  alarme: ["house_mode", "standort", "pin", "presence_sim", "kameras", "camera_interval", "doorbell", { k: "alerts", ohne: [...RULE_ELSEWHERE.flatMap(RULE_PATHS), ...RULE_ENERGY.flatMap(RULE_PATHS), ...FLOW_PATHS, ...WACHT_PATHS] }, "battery_critical", "battery_low"],
  meldungen: ["push", "escalation", "alarm_actions"],
  energie: ["header", "energy", "forecast", "price", "wallbox",
    ...RULE_ENERGY.flatMap(RULE_PATHS).map((p) => `alerts.${p}`), ...WACHT_PATHS.map((p) => `alerts.${p}`)],
  technik: ["water", "lueftung", "luft", "heating", "shading", "weather_alerts", "appliances", "sauger", "maintenance",
    ...RULE_ELSEWHERE.flatMap(RULE_PATHS).map((p) => `alerts.${p}`), ...FLOW_PATHS.map((p) => `alerts.${p}`)],
  alltag: ["termine", "listen", "essen", "musik", "durchsage", "wecken", "heim", "verkehr", "gewohnheiten"],
  displays: ["displays", "wallpanel"],
  system: [],
};
const getPath = (o, path) => path.split(".").reduce((x, k) => (x == null ? undefined : x[k]), o);
/** Wert eines Eintrags aus SET_TAB_KEYS (zum Vergleichen) */
function tabPart(D, e) {
  if (typeof e === "string") return e.includes(".") ? getPath(D, e) : D[e];
  const v = structuredClone(D[e.k] ?? null);
  if (v) e.ohne.forEach((p) => { const ks = p.split("."), last = ks.pop(), o = getPath(v, ks.join(".")); if (ks.length ? o : v) delete (ks.length ? o : v)[last]; });
  return v;
}
const topKey = (e) => (typeof e === "string" ? e.split(".")[0] : e.k);
const dragHandle = (label) => `<button class="drag" data-drag aria-label="${esc(label)}" title="Ziehen zum Sortieren (oder Pfeiltasten)">${icon("mdi:drag")}</button>`;
/* Hausmodus-Symbole: am Handy gibt es keine Tooltips, deshalb steht über jeder Liste eine Legende mit Namen
   und jede Schaltfläche trägt ihren Namen als aria-label. */
const modeChips = (path, cur, title) => `<span class="mchips" title="${title}">${HOUSE_MODES.map(([k, t, i]) => `<button class="mchip${cur.includes(k) ? " on" : ""}" data-act="s-mode-chip" data-path="${path}" data-m="${k}" title="${t}" aria-label="${t}" aria-pressed="${cur.includes(k)}">${icon(i)}</button>`).join("")}</span>`;
const modeLegend = (text) => `<div class="mlegend"><small>${text}:</small><span class="mlist">${HOUSE_MODES.map(([, t, i]) => `<span class="mleg">${icon(i)}${t}</span>`).join("")}</span></div>`;
/** Zeilen für getrennte Sensoren und berechneten Hausverbrauch (Rechen-Sensoren des Backends, energierechner.py). */
function calcSettingsHTML(h, D) {
  const E = D.energy || {};
  const inp = (key, label, hint) => `<div class="srow"><span class="lbl">${label}<small>${hint}</small></span>
    <input class="inp w" list="dl-sensor" data-set="energy.${key}" value="${esc(E[key] || "")}" placeholder="sensor.…"></div>`;
  const st = h && h.states && h.states[CALC_IDS.house], q = (st && st.attributes.quellen) || {};
  const used = st ? [q.pv && `PV ${q.pv}`, q.netz && `Netz ${q.netz}`, q.speicher && `Speicher ${q.speicher}`].filter(Boolean).join(", ") : "";
  return `<p class="hint">Getrennte Sensoren (beide Richtungen je ≥ 0, wie viele Wechselrichter und Zähler sie melden) rechnet die Integration zu einem Sensor mit Vorzeichen zusammen. Er wird genommen, solange das Feld darüber leer ist.</p>
    ${inp("grid_import", "Netz: Bezug", `zusammen mit Einspeisung → ${CALC_IDS.grid}`)}
    ${inp("grid_export", "Netz: Einspeisung", "Leistung ins Netz")}
    ${inp("battery_charge", "Speicher: Laden", `zusammen mit Entladen → ${CALC_IDS.bat}`)}
    ${inp("battery_discharge", "Speicher: Entladen", "Leistung aus dem Speicher")}
    <div class="srow"><span class="lbl">Hausverbrauch berechnen<small>ohne eigenen Verbrauchssensor: PV + Netz − Speicher → ${CALC_IDS.house}${used ? `; genutzt: ${esc(used)}` : ""}</small></span><label class="tgl"><input type="checkbox" data-set="energy.house_calc" data-bool="1" ${E.house_calc ? "checked" : ""}><span></span></label></div>`;
}
/** Abschnitt „PV-Anlagen und Akkus“: bis zu 3 je Art, jede als eigener Knoten im Energiefluss. Anlage 1 und Akku 1 sind die
 *  Sensoren aus „Energie“ (hier nur Name und Kapazität); 2 und 3 leer = automatisch aus derselben Quelle wie die erste. */
function plantsSettingsHTML(h, D, c) {
  const E = D.energy || {}, P = E.pvs || [], B = E.bats || [];
  const auto = (list, i, k) => { const x = c && list === "pv" ? c.pvs[i] : c && c.bats[i]; return x && x[k] ? `leer = ${x[k]}` : "sensor.…"; };
  const setPv = [1, 2].some((i) => P[i] && P[i].e), setBat = [1, 2].some((i) => B[i] && (B[i].power || B[i].soc));
  const name = (path, val, ph) => `<input class="inp" style="width:130px" data-set="${path}" value="${esc(val || "")}" placeholder="${ph}" maxlength="24" aria-label="Name">`;
  const sens = (path, val, ph, lbl) => `<input class="inp w" list="dl-sensor" data-set="${path}" value="${esc(val || "")}" placeholder="${esc(ph)}" aria-label="${lbl}">`;
  const kwh = (i) => `<input class="inp s" type="number" min="0" max="1000" step="0.1" data-set="energy.bats.${i}.kwh" data-num="1" value="${B[i] && B[i].kwh > 0 ? B[i].kwh : ""}" placeholder="kWh" aria-label="Kapazität Akku ${i + 1}"><span class="rl">kWh</span>`;
  const pvRow = (i) => `<div class="srow"><span class="lbl">PV-Anlage ${i + 1}<small>${i ? "Leistung in W oder kW" : `Leistung aus „Energie“: ${esc((c && c.pv) || "keine erkannt")}`}</small></span>
    ${name(`energy.pvs.${i}.name`, P[i] && P[i].name, i ? `PV ${i + 1}` : "Erzeugung")}${i ? sens(`energy.pvs.${i}.e`, P[i] && P[i].e, setPv ? "sensor.…" : auto("pv", i, "e"), `Leistung PV-Anlage ${i + 1}`) : ""}</div>`;
  const batRow = (i) => `<div class="srow"><span class="lbl">Akku ${i + 1}<small>${i ? "Leistung (Laden positiv) und Ladestand in %" : `Sensoren aus „Energie“: ${esc([(c && c.bat) || "", (c && c.soc) || ""].filter(Boolean).join(", ") || "keine erkannt")}`}</small></span>
    ${name(`energy.bats.${i}.name`, B[i] && B[i].name, i ? `Akku ${i + 1}` : "Speicher")}${kwh(i)}</div>
    ${i ? `<div class="srow sub"><span class="lbl">Akku ${i + 1}: Sensoren<small>Leistung, Ladestand</small></span>${sens(`energy.bats.${i}.power`, B[i] && B[i].power, setBat ? "sensor.…" : auto("bat", i, "e"), `Leistung Akku ${i + 1}`)}${sens(`energy.bats.${i}.soc`, B[i] && B[i].soc, setBat ? "sensor.…" : auto("bat", i, "soc"), `Ladestand Akku ${i + 1}`)}</div>
    <div class="srow sub"><span class="lbl">Akku ${i + 1}: Vorzeichen umkehren<small>wenn er Entladen positiv meldet</small></span><label class="tgl"><input type="checkbox" data-set="energy.bats.${i}.invert" data-bool="1" ${B[i] && B[i].invert ? "checked" : ""}><span></span></label></div>` : ""}`;
  return `<div class="set glass"><h2>${icon("mdi:solar-panel-large")}PV-Anlagen und Akkus</h2>
    <p class="hint">Bis zu 3 PV-Anlagen und 3 Akkus erscheinen je als eigener Knoten im Energiefluss; Kopfzeile, Bilanz, Verlauf und der berechnete Hausverbrauch rechnen mit der Summe. Anlage 1 und Akku 1 sind die Sensoren aus „Energie“. Leere Felder füllt die Erkennung, wenn die erste Anlage aus dem Energie-Dashboard oder einem Label kommt und es dort weitere gibt. Trag keinen Sensor ein, der schon die Summe ist.</p>
    ${[0, 1, 2].map(pvRow).join("")}
    ${[0, 1, 2].map(batRow).join("")}
    <p class="hint">Mit Kapazität je Akku ist der Gesamt-Ladestand nach Kapazität gewichtet, sonst der Mittelwert.</p></div>`;
}
const floorGroup = (f) => (f.outdoor ? "outdoor" : f.level !== null && f.level < 0 ? "lower" : "upper");
const sortIds = (list) => [...list.children].filter((c) => c.classList.contains("sitem")).map((c) => c.dataset.sortId);


const EinstellungenMixin = (Base) => class extends Base {
  /* ---------- Einstellungen ---------- */
  _vSettings() {
    useCss(STIL);
    // Ausgangsstand merken: Beim Speichern gehen nur die Unterschiede dazu an den Server
    // Neuer Entwurf (Besuch, Verwerfen): Seitenleiste neu erfassen
    if (!this._draft) { this._draft = structuredClone(this._layout); this._draftBase = structuredClone(this._layout); this._secIdx = null; }
    const D = this._draft, tab = this._settingsTab();
    const nProb = problems(this._hass, this._layout);
    // Rechts steht immer nur ein Abschnitt: der gewählte, sonst der erste des Bereichs
    const { pre, secs } = sectionize(this, this._setBody(tab), D);
    // ⓘ-Hinweise: Sprechblase beim Darüberfahren bzw. Fokus (Tippen am Handy) passend legen
    if (!this._tipOn) {
      this._tipOn = true;
      const f = (e) => { const t = e.target.closest && e.target.closest(".itip"); if (t) placeTip(t); };
      this.shadowRoot.addEventListener("pointerover", f);
      this.shadowRoot.addEventListener("focusin", f);
    }
    const cur = secs.find((s) => s.k === this._setSecSel) || secs[0];
    const badge = (k) => (k === "system" && nProb ? `<b class="tprob" title="${nProb} wichtige Punkte im Einrichtungs-Check">${nProb}</b>` : "");
    const side = sideHTML(SET_TABS, tab, secs, cur && cur.k, (k) => this._tabDirty(k), badge, this);
    // Am Handy: erst die Liste, ein Tipp öffnet den Abschnitt, „Zurück“ führt zur Liste
    const list = this._setList !== false;
    return `<div class="ptitle"><h1>Einstellungen</h1><span class="psub">Version ${VERSION} · gilt für alle Geräte</span><span class="sp"></span>${sucheHTML(this)}
        <button class="pbtn" data-act="go" data-to="einrichtung" title="Einrichtungsassistent: Erkanntes prüfen und Lücken ergänzen">${icon("mdi:auto-fix")}Assistent</button></div>
      <div class="sgrid${list ? " slist" : " sdetail"}">
        ${list && this._isNarrow ? stapelHTML(this) : ""}<nav class="sside" aria-label="Einstellungen">${side}</nav>
        <div class="smain">
          <button class="pbtn sm sback" data-act="s-back">${icon("mdi:chevron-left")}Alle Einstellungen</button>
          ${cur && cur.k === "etagen-bereiche" ? stapelHTML(this) : ""}${pre}${cur ? cur.html : ""}
        </div>
      </div>
      <div class="savebar glass${this._dirtySettings ? " dirty" : ""}"><span class="msg">Ungespeicherte Änderungen</span>${this._dirtySettings ? this._dirtyWhere() : ""}
        <button class="pbtn" data-act="s-reset">${icon("mdi:undo")}Verwerfen</button>
        <button class="pbtn primary" data-act="s-save">${icon("mdi:content-save")}Speichern</button></div>`;
  }

  /** Alle Abschnitte je Bereich (Suche in design-haus.js) */
  _secIndex() { return secIndex(this, SET_TABS); }

  /** Inhalt eines Bereichs (auch für die Seitenleiste, die alle Bereiche erfasst). */
  _setBody(tab) {
    useCss(STIL);
    const h = this._hass, D = this._draft;
    const m = buildModel(h, { ...D, hidden_areas: [] });
    const allIds = Object.keys(h.states).sort();
    const opt = (e) => `<option value="${esc(e)}">${esc(h.states[e].attributes.friendly_name || "")}</option>`;
    const dlAll = ["raeume", "alarme", "energie", "technik", "alltag"].includes(tab) ? `<datalist id="dl-all">${allIds.map(opt).join("")}</datalist>` : "";
    const dlSensor = tab === "energie" || tab === "technik" ? `<datalist id="dl-sensor">${allIds.filter((e) => e.startsWith("sensor.")).map(opt).join("")}</datalist>` : "";
    const chip = (e, del) => `<span class="pin sitem" data-sort-id="${esc(e)}" data-drag title="Ziehen zum Sortieren">${esc(h.states[e] ? entName(h, e) : e)}<button ${del} data-eid="${esc(e)}" aria-label="Entfernen" title="Entfernen">${icon("mdi:close")}</button></span>`;
    const pinChips = (list, area) => list.map((e) => chip(e, `data-act="s-pin-del" data-area="${esc(area)}"`)).join("");

    const floorBlock = (f) => {
      const many = f.areas.length > 1;
      const rows = f.areas.map((a) => {
        const hidden = D.hidden_areas.includes(a.id);
        const pins = D.pins[a.id] || [];
        const open = this._openArea === a.id;
        return `<div class="sitem" data-sort-id="${esc(a.id)}"><div class="srow${hidden ? " hiddenarea" : ""}">
            ${many ? dragHandle(`${a.name} verschieben`) : ""}${icon(a.icon)}<span class="lbl">${esc(a.name)}<small class="st">${[[a.lights.length, "Licht", "Lichter"], [a.covers.length, "Rollo", "Rollos"], [pins.length, "Pin", "Pins"]].filter(([n]) => n).map(([n, e, v]) => `${n} ${n === 1 ? e : v}`).join(" · ")}</small></span>
            <button class="sbtn${open ? " on" : ""}" data-act="s-area-open" data-area="${esc(a.id)}" aria-label="Raum-Pins" title="Raum-Pins">${icon("mdi:pin")}</button>
            <button class="sbtn" data-act="s-area-hide" data-area="${esc(a.id)}" aria-label="${hidden ? "Einblenden" : "Ausblenden"}" title="${hidden ? "Einblenden" : "Ausblenden"}">${icon(hidden ? "mdi:eye-off" : "mdi:eye")}</button>
          </div>
          ${open ? `<div class="srow sub">${pins.length ? `<div class="pins sortl" data-sort="pins" data-area="${esc(a.id)}" data-axis="x">${pinChips(pins, a.id)}</div>` : '<span class="lbl"><small>Noch keine Pins.</small></span>'}</div>
            <div class="srow sub"><input class="inp w" list="dl-all" placeholder="Entität anheften, z. B. sensor.kamin_temperatur" data-pin-input="${esc(a.id)}">
            <button class="pbtn" data-act="s-pin-add" data-area="${esc(a.id)}">${icon("mdi:plus")}Anheften</button></div>` : ""}</div>`;
      }).join("");
      const real = !f.virtual, groupCount = m.floors.filter((x) => !x.virtual && floorGroup(x) === floorGroup(f)).length;
      return `<div class="sitem flb" data-sort-id="${esc(f.id)}"><div class="fl-title">${real && groupCount > 1 ? dragHandle(`Etage ${f.name} verschieben`) : ""}${esc(f.name)}
          ${real ? `<button class="sbtn${f.outdoor ? " on" : ""}" data-act="s-floor-outdoor" data-floor="${esc(f.id)}" aria-label="Als Außenbereich darstellen" title="Als Außenbereich darstellen">${icon("mdi:pine-tree")}</button>` : ""}
        </div><div class="sortl" data-sort="areas" data-floor="${esc(f.id)}">${rows}</div></div>`;
    };
    // Der Hausschnitt hält Geschosse, Keller und Außen getrennt – gezogen wird innerhalb dieser Gruppen
    const floorsHTML = tab !== "raeume" ? "" : ["upper", "lower", "outdoor"].map((g) => {
      const fl = m.floors.filter((f) => !f.virtual && floorGroup(f) === g);
      return fl.length ? `<div class="sortl" data-sort="floors" data-group="${g}">${fl.map(floorBlock).join("")}</div>` : "";
    }).join("") + m.floors.filter((f) => f.virtual).map(floorBlock).join("");

    const favs = D.favorites || [];
    const links = (D.links || []).map((l, i) => `<div class="srow sitem" data-sort-id="${i}">${D.links.length > 1 ? dragHandle("Verknüpfung verschieben") : ""}
        <input class="inp" style="width:130px" data-set="links.${i}.title" value="${esc(l.title)}" placeholder="Titel">
        <input class="inp" style="width:190px" data-set="links.${i}.icon" value="${esc(l.icon)}" placeholder="mdi:solar-power-variant">
        <input class="inp w" list="dl-pages" data-set="links.${i}.path" value="${esc(l.path)}" placeholder="Seite wählen oder Pfad eingeben">
        <select class="inp lmode" data-set="links.${i}.mode" title="Darstellung der verknüpften Seite">${[["theme", "Haus-Farben"], ["embed", "Original-Farben"], ["open", "Eigene Seite"]].map(([k, t]) => `<option value="${k}" ${linkMode(l) === k ? "selected" : ""}>${t}</option>`).join("")}</select>
        <button class="sbtn danger" data-act="s-link-del" data-i="${i}" aria-label="Entfernen" title="Entfernen">${icon("mdi:delete-outline")}</button></div>`).join("");
    const sw = (key, label, hint) => `<div class="srow"><span class="lbl">${label}${hint ? `<small>${hint}</small>` : ""}</span>
      <label class="tgl"><input type="checkbox" data-set="${key}" data-bool="1" ${D[key] ? "checked" : ""}><span></span></label></div>`;
    // Leere Felder füllt die Solar-Visualisierung (falls installiert): Vorschlag als Platzhalter zeigen
    const autoH = headerOf(this._hass, { header: {} });
    // Speicher umkehren: eingestellt gilt, sonst automatisch wie auf der Energie-Seite (Energie-Dashboard → an)
    const batAuto = typeof D.energy.battery_invert !== "boolean" && !!(this._model && this._model.energy && this._model.energy.batInv);
    const batInv = typeof D.energy.battery_invert === "boolean" ? D.energy.battery_invert : batAuto;
    const ent = (key, label, hint) => `<div class="srow"><span class="lbl">${label}${hint ? `<small>${hint}</small>` : ""}</span>
      <input class="inp w" list="dl-sensor" data-set="header.${key}" value="${esc(D.header[key] || "")}" placeholder="${autoH[key] ? `leer = automatisch: ${esc(autoH[key])}` : "sensor.…"}"></div>`;
    const views = [["overview", "Übersicht"], ...NAV.slice(1).filter(([k]) => k !== "automationen").map(([k, t]) => [k, t])]; // Automationen: nur Admins, keine Startseite für alle

    let body = "";
    if (tab === "raeume") body = `${dlAll}
      <div class="set glass"><h2>${icon("mdi:floor-plan")}Etagen & Bereiche</h2>
        <p class="hint">Die Struktur kommt aus Home Assistant (Einstellungen → Bereiche, Etagen & Labels). Hier legst du nur Reihenfolge (am Griff ziehen), Sichtbarkeit und Raum-Pins fest. Keller und Außenbereiche bleiben im Hausschnitt unten. Entitäten mit dem Label <b>no-dboard</b> werden ausgeblendet.</p>
        ${floorsHTML || '<p class="hint">Keine Bereiche vorhanden.</p>'}
        <div class="srow"><span class="lbl">Ausblende-Labels<small>Label-IDs, durch Komma getrennt; Entitäten mit diesen Labels erscheinen nicht</small></span><input class="inp w" data-set="hide_labels" data-csv="1" value="${esc((D.hide_labels || []).join(", "))}"></div></div>
      <div class="set glass"><h2>${icon("mdi:star")}Favoriten</h2>
        <p class="hint">Erscheinen auf der Übersicht unter dem Hausschnitt.</p>
        <div class="srow">${favs.length ? `<div class="pins sortl" style="padding-left:0" data-sort="favorites" data-axis="x">${favs.map((e) => chip(e, 'data-act="s-fav-del"')).join("")}</div>` : '<span class="lbl"><small>Noch keine Favoriten.</small></span>'}</div>
        <div class="srow"><input class="inp w" list="dl-all" placeholder="Entität hinzufügen" data-fav-input="1"><button class="pbtn" data-act="s-fav-add">${icon("mdi:plus")}Hinzufügen</button></div></div>
      <div class="set glass"><h2>${icon("mdi:link-variant")}Verknüpfungen</h2>
        <p class="hint">Erscheinen in der Navigation, z. B. Solar Visualisierung, Protect Visualisierung oder Solarthermie. Die Seiten öffnen sich innerhalb der Haus Visualisierung, die Navigation links bleibt. Layout und Inhalt bleiben wie im Original. „Haus-Farben“ übernimmt Hintergrund, Karten- und Textfarben der Haus Visualisierung, „Original-Farben“ lässt das Design der Seite unverändert, „Eigene Seite“ öffnet sie außerhalb. Funktioniert für eigene Panels (z. B. Solar, Protect, Solarthermie) und für Dashboards (z. B. <code>/dashboard-kameras</code>). Im Feld für den Pfad stehen alle Seiten dieser Home-Assistant-Installation zur Auswahl; eine gewählte Seite füllt leeren Titel und Symbol.</p>
        <datalist id="dl-pages">${haPages(this._hass, this._panel && this._panel.url_path).map((pg) => `<option value="${esc(pg.path)}">${esc(pg.title)}</option>`).join("")}</datalist>
        <div class="sortl" data-sort="links">${links}</div><div class="srow"><button class="pbtn" data-act="s-link-add">${icon("mdi:plus")}Verknüpfung hinzufügen</button></div></div>
      ${planSettingsHTML(this, D)}
      ${hausbauHTML()}
      ${hauspaketHTML(this, D)}`;
    else if (tab === "alarme") body = `${dlAll}
      ${this._setMode(D)}
      ${ortSettingsHTML(this, D, this._ruleRow(D, "standort", "Veraltete Standorte melden", "Hinweis"))}
      ${pinSettingsHTML(D, this._alarmCodeRow())}
      ${this._setCheck ? this._setCheck(D) : ""}
      ${simSettingsHTML(this, D)}
      ${this._setKam(D)}
      ${this._setBell(D)}
      ${this._setAlerts(D)}`;
    else if (tab === "energie") body = `${dlAll}${dlSensor}
      <div class="set glass"><h2>${icon("mdi:solar-power-variant")}Energie</h2>
        <p class="hint">Diese Werte stehen im Dach des Hausschnitts und auf der Seite „Energie“ (Energiefluss, Bilanz heute, Verlauf 24 h; die Wallbox steht weiter unten). Ein Tipp aufs Dach öffnet die Seite „Energie“; ohne Energiedaten die erste Verknüpfung.${autoH.pv || autoH.battery || autoH.power ? " Leere Felder füllt die Solar-Visualisierung automatisch (PV, Akku, AC-Hausverbrauch); der Netz-Sensor bleibt von Hand." : ""}</p>
        <div class="srow"><span class="lbl">Seite „Energie“ zeigen<small>in der Navigation, sobald Energiedaten da sind</small></span><label class="tgl"><input type="checkbox" data-set="energy.enabled" data-bool="1" ${D.energy.enabled !== false ? "checked" : ""}><span></span></label></div>
        ${ent("pv", "PV-Leistung", "z. B. sensor.growatt_modbus_…_pv_power")}
        ${ent("battery", "Akku-Ladestand", "in %")}
        ${ent("power", "Hausverbrauch", "z. B. dein AC-seitig berechneter Verbrauch; ohne Sensor weiter unten berechnen lassen")}
        ${ent("grid", "Netz", "positiv = Bezug, negativ = Einspeisung; getrennte Sensoren weiter unten")}
        <div class="srow"><span class="lbl">Speicher-Leistung<small>positiv = Laden, negativ = Entladen; leer = automatisch</small></span>
          <input class="inp w" list="dl-sensor" data-set="energy.battery_power" value="${esc(D.energy.battery_power || "")}" placeholder="${calcOwn(this._hass, D, "bat") ? `leer = ${CALC_IDS.bat}` : "sensor.…"}"></div>
        <div class="srow"><span class="lbl">Netz: Vorzeichen umkehren<small>wenn dein Zähler Einspeisung positiv meldet</small></span><label class="tgl"><input type="checkbox" data-set="energy.grid_invert" data-bool="1" ${D.energy.grid_invert ? "checked" : ""}><span></span></label></div>
        <div class="srow"><span class="lbl">Speicher: Vorzeichen umkehren<small>wenn dein Wechselrichter Entladen positiv meldet${batAuto ? "; automatisch an, weil die Speicher-Leistung aus dem Energie-Dashboard kommt (dort ist Entladen positiv)" : ""}</small></span><label class="tgl"><input type="checkbox" data-set="energy.battery_invert" data-bool="1" ${batInv ? "checked" : ""}><span></span></label></div>
        ${calcSettingsHTML(this._hass, D)}
</div>
      ${plantsSettingsHTML(this._hass, D, this._model && this._model.energy)}
      ${this._setForecast(D)}
      ${this._setWacht(D)}
      ${this._setPrice(D)}
      ${this._setTech(D, "wb")}`;
    else if (tab === "technik") body = `${dlAll}${dlSensor}
      ${this._setTech(D, "heat")}
      ${this._setWater(D)}
      ${this._setVent(D)}
      ${airSettingsHTML(h, D, this._ruleRow(D, "luft", "CO₂ lange schlecht melden", "Hinweis"))}
      ${this._setAppl(D)}
      ${sgSettingsHTML(this, D, this._ruleRow(D, "sauger", "Störung, Station, steht herum melden", "Warnung"))}
      ${this._setShade(D)}
      ${wxSettingsHTML(h, D, this._ruleRow(D, "weather", "Gilt in diesen Hausmodi", "Warnung", true))}
      ${maintSettingsHTML(D, this._ruleRow(D, "maintenance", "Fällige Wartung melden", "Hinweis"), h)}`;
    else if (tab === "displays") body = `${clientsHTML(this, D)}
      ${this._setWall(D)}
      ${displaySettingsHTML(this, D)}`;
    else if (tab === "meldungen") body = `
      ${this._setPush(D)}
      ${this._setActions(D)}`;
    else if (tab === "alltag") body = `${dlAll}
      ${this._setTermine(D)}
      ${this._setListen(D)}
      ${esSettingsHTML(D)}
      ${this._setMusik(D)}
      ${dsSettingsHTML(this, D)}
      ${weckSettingsHTML(this, D)}
      ${heimSettingsHTML(this, D)}
      ${vkSettingsHTML(this, D)}
      ${gwSettingsHTML(this, D)}`;
    else if (tab === "darstellung") body = `
      ${designHTML(this)}
      ${defaultSettingsHTML(this, `<div class="srow"><span class="lbl">Startseite der Visualisierung</span><select class="inp" data-set="start_view">${views.map(([k, t]) => `<option value="${k}" ${(OLD_VIEWS[D.start_view] || D.start_view) === k ? "selected" : ""}>${t}</option>`).join("")}</select></div>`)}
      <div class="set glass"><h2>${icon("mdi:palette-outline")}Aussehen</h2>
        <div class="srow"><span class="lbl">Kachelgröße<small>Kompakt: mehr auf einen Blick · Komfort: große Kacheln fürs Wandpanel</small></span><select class="inp" data-set="density"><option value="kompakt" ${D.density !== "komfort" ? "selected" : ""}>Kompakt</option><option value="komfort" ${D.density === "komfort" ? "selected" : ""}>Komfort</option></select></div>
        <div class="srow"><span class="lbl">Kopfzeile<small>nur in „Kompakt“</small></span><select class="inp" data-set="header_style">${[["kompakt", "Kompakt (Symbol + Zahl)"], ["chips", "Chips mit Text"], ["satz", "Satz + Hinweise"], ["leiste", "Kennzahlen-Leiste"]].map(([k, t]) => `<option value="${k}" ${(D.header_style || "kompakt") === k ? "selected" : ""}>${t}</option>`).join("")}</select></div>
        <div class="srow"><span class="lbl">Übersicht<small>nur in „Kompakt“ (Grundriss immer) · Automatisch: Cockpit ab 760 px Breite, darunter Aktiv-Fokus · Grundriss: sobald unter Haus → Grundriss Räume markiert sind</small></span><select class="inp" data-set="overview_style">${[["auto", "Automatisch (Cockpit / Aktiv-Fokus)"], ["haus", "Hausschnitt"], ["cockpit", "Cockpit"], ["spalten", "Etagen-Spalten"], ["fokus", "Aktiv-Fokus"], ["grundriss", "Grundriss"]].map(([k, t]) => `<option value="${k}" ${(D.overview_style || "auto") === k ? "selected" : ""}>${t}</option>`).join("")}</select></div>
        ${sw("glass", "Glas-Effekt", "Weichzeichner hinter Karten; auf schwachen Tablets ausschalten")}</div>
      ${navDesktopHTML(this, D)}
      ${navSettingsHTML(this, D)}
      ${navSettingsHTML(this, D, true)}
      <div class="set glass"><h2>${icon("mdi:view-dashboard-outline")}Inhalte</h2>
        ${sw("show_trends", "Verläufe (Raumseiten und Klima)", "Temperatur und Luftfeuchte der letzten 24 Stunden aus dem Recorder")}
        ${sw("show_energy_sensors", "Energie-Sensoren in Räumen", "Leistung, Energie, Strom, Spannung")}
        ${sw("show_other", "Bereich „Weitere“", "Auswahlen, Zahlen und Tasten")}
        ${sw("confirm_quick", "Schnellzugriff bestätigen", "Abfrage vor „Alle Lichter aus“, „Rollos auf/zu“ und Szenen im Schnellzugriff")}</div>`;
    else if (tab === "system") body = systemSettingsHTML(this, D);

    return body;
  }

  /** Strompreis: Preissensor (automatisch erkannt oder gewählt) und feste Preise in ct/kWh. */
  /* Karte „Vorhersage“ auf der Übersicht: Wetter und Solarprognose */
  _setForecast(D) {
    const h = this._hass, F = D.forecast || {}, wid = weatherIdOf(h, D);
    const auto = solarCfg(h, { forecast: { solar: true } });
    const found = auto ? `${auto.src}: ${[...auto.today, ...auto.tomorrow].join(", ")}` : "keine Forecast.Solar- oder Solcast-Sensoren gefunden";
    const inp = (key, label, hint) => `<div class="srow"><span class="lbl">${label}<small>${hint}</small></span>
      <input class="inp w" list="dl-sensor" data-set="forecast.${key}" value="${esc(F[key] || "")}" placeholder="automatisch"></div>`;
    return `<div class="set glass"><h2>${icon("mdi:weather-partly-cloudy")}Vorhersage und PV-Prognose</h2>
      <p class="hint">Karte „Vorhersage“ auf der Übersicht: kompakt mit dem Wetter der nächsten Tage${wid ? ` (${esc(wid)}, wie im Wandpanel eingestellt)` : ""}, dem erwarteten PV-Ertrag und dem wichtigsten Beschattungshinweis. Die Solarprognose kommt automatisch aus Forecast.Solar oder Solcast (${esc(found)}); eigene Sensoren in kWh oder Wh hier eintragen.</p>
      <div class="srow"><span class="lbl">Karte „Vorhersage“ zeigen</span><label class="tgl"><input type="checkbox" data-set="forecast.enabled" data-bool="1" ${F.enabled !== false ? "checked" : ""}><span></span></label></div>
      <div class="srow"><span class="lbl">Solarprognose zeigen</span><label class="tgl"><input type="checkbox" data-set="forecast.solar" data-bool="1" ${F.solar !== false ? "checked" : ""}><span></span></label></div>
      ${inp("solar_today", "PV-Prognose heute", "Energie in kWh; leer = automatisch")}
      ${inp("solar_tomorrow", "PV-Prognose morgen", "Energie in kWh; leer = automatisch")}
    </div>`;
  }

  /** Grundlast und PV-Ertrag: Warnregeln (gerechnet in energiewacht.py) mit ihren Schwellen. */
  _setWacht(D) {
    const A = D.alerts || {};
    const nm = (key, label, hint, unit, min, max) => `<div class="srow"><span class="lbl">${label}<small>${hint}</small></span><input class="inp s" type="number" min="${min}" max="${max}" step="1" data-set="alerts.${key}" data-num="1" value="${esc(String(A[key] ?? ""))}"><span class="rl">${unit}</span></div>`;
    return `<div class="set glass" data-sec="wacht"><h2>${icon("mdi:home-lightning-bolt-outline")}Grundlast und PV-Ertrag</h2>
      <p class="hint">Karte „Grundlast &amp; Stromfresser“ auf der Seite „Energie“: je Nacht die ruhigste Stunde zwischen 0 und 5 Uhr (Hausverbrauch aus der Langzeitstatistik, wie im Energie-Dashboard), Verlauf der letzten 30 Nächte und die größten Verbraucher aus „Einzelne Geräte“ im Energie-Dashboard (sonst alle Energiezähler mit Gerät). Der PV-Ertrag bisher steht neben der Stundenprognose (Forecast.Solar, Solcast …) in der Karte „Vorhersage“.</p>
      ${this._ruleRow(D, "grundlast", "Grundlast gestiegen melden", "Hinweis")}
      ${nm("base_pct", "Grundlast: Anstieg ab", "Schnitt der letzten 3 Nächte gegen die 4 Wochen davor", "%", 5, 200)}
      ${nm("base_w", "Grundlast: mindestens", "so viel mehr, damit kleine Schwankungen nicht melden", "W", 5, 2000)}
      ${this._ruleRow(D, "pv_ertrag", "PV-Ertrag zu niedrig, PV liefert nichts", "Warnung")}
      ${nm("pv_pct", "PV-Ertrag: melden unter", "Anteil der Prognose bis jetzt; Entwarnung 10 Punkte darüber", "%", 10, 95)}
      ${nm("pv_kwh", "PV-Ertrag: erst ab", "so viel muss bis jetzt erwartet sein (nicht am frühen Morgen oder an trüben Tagen)", "kWh", 1, 50)}
    </div>`;
  }

  /* Müllabfuhr und Termine: welche Kalender zählen, Kopfzeile, Bildschirmschoner */
  _setTermine(D) {
    const h = this._hass, T = D.termine || {}, C = T.cals || {};
    const cals = Object.keys(h.states).filter((e) => e.startsWith("calendar.")).sort((a, b) => entName(h, a).localeCompare(entName(h, b), "de"));
    const KIND = { waste: "Müllabfuhr", event: "Termine", "": "Nicht anzeigen" };
    const tg = (key, label, hint) => `<div class="srow"><span class="lbl">${label}${hint ? `<small>${hint}</small>` : ""}</span><label class="tgl"><input type="checkbox" data-set="termine.${key}" data-bool="1" ${T[key] !== false ? "checked" : ""}><span></span></label></div>`;
    // Termin-Kalender bekommen Farbe und Anzeigenamen für die Seite „Kalender“
    const shown = new Map(kalCals(h, { ...D, termine: { ...T, enabled: true } }).map((c) => [c.eid, c]));
    const row = (e) => {
      const cur = C[e] || "", auto = calKind(h, { cals: {} }, e), k = shown.get(e);
      const look = k && k.kind === "event" ? `<div class="srow ksub" style="padding-left:22px"><span class="lbl">Auf der Seite Kalender<small>Farbe und Name, z. B. „Anna“</small></span>
        <input class="inp" type="text" maxlength="40" placeholder="${esc(entName(h, e))}" value="${esc((T.names || {})[e] || "")}" data-term-name="${esc(e)}" aria-label="Name für ${esc(entName(h, e))}">
        <input class="inp kcol" style="width:48px;min-width:48px;padding:3px" type="color" value="${esc(k.color)}" data-term-color="${esc(e)}" aria-label="Farbe für ${esc(entName(h, e))}"></div>` : "";
      return `<div class="srow"><span class="lbl">${esc(entName(h, e))}<small class="st">${esc(e)}</small></span>
        <select class="inp" data-term-cal="${esc(e)}"><option value="">Automatisch (${KIND[auto]})</option>
        ${[["waste", "Müllabfuhr"], ["event", "Termine"], ["-", "Nicht anzeigen"]].map(([k, t]) => `<option value="${k}" ${cur === k ? "selected" : ""}>${t}</option>`).join("")}</select></div>${look}`;
    };
    return `<div class="set glass" data-sec="termine"><h2>${icon("mdi:trash-can-outline")}Müllabfuhr und Termine</h2>
      <p class="hint">„Morgen: Gelbe Tonne“ oder „Heute 15:30 Zahnarzt“ in der Kopfzeile und im Bildschirmschoner; am Vorabend der Abfuhr hervorgehoben. Quelle sind Kalender aus Home Assistant, z. B. von Waste Collection Schedule, einer Abfall-Integration, einem ICS-Kalender oder Google/CalDAV. Kalender mit „Abfall“, „Müll“ oder „Tonne“ im Namen zählen automatisch als Müllabfuhr; Familienkalender hier auf „Termine“ stellen. Apple-Kalender (iCloud): Integration „CalDAV“ mit https://caldav.icloud.com, Apple-ID und app-spezifischem Passwort einrichten.</p>
      ${tg("enabled", "Müllabfuhr und Termine zeigen")}
      ${tg("header", "In der Kopfzeile", "der wichtigste nächste Eintrag; am Handy nur die Abfuhr am Vorabend")}
      ${tg("saver", "Im Bildschirmschoner", "Abfuhr und bis zu drei Termine von heute und morgen")}
      ${tg("page", "Seite „Kalender“", "Familienkalender als Monat im Menü")}
      
      <div class="srow"><span class="lbl">Abfuhr hervorheben ab<small>Uhr am Vorabend; am Morgen der Abfuhr bis 10 Uhr</small></span><input class="inp s" type="number" min="12" max="23" data-set="termine.evening" data-num="1" value="${esc(String(T.evening ?? 17))}"><span class="rl">Uhr</span></div>
      <div class="srow"><span class="lbl">Vorausschau<small>Tage, für den Tooltip in der Kopfzeile</small></span><input class="inp s" type="number" min="1" max="14" data-set="termine.days" data-num="1" value="${esc(String(T.days ?? 7))}"><span class="rl">Tage</span></div>
      <div class="fl-title">Kalender</div>
      ${cals.length ? cals.map(row).join("") : '<p class="hint">Keine Kalender gefunden. Waste Collection Schedule oder eine andere Kalender-Integration in Home Assistant einrichten.</p>'}
    </div>`;
  }

  /* Musik und Medien: Seite, Mini-Player, Raumkacheln, Schoner, Art je Player, eigene Favoriten, Klingel und Hausmodus */
  _setMusik(D) {
    const h = this._hass, S = D.musik || {}, P = S.players || {};
    const tg = (key, label, hint) => `<div class="srow"><span class="lbl">${label}${hint ? `<small>${hint}</small>` : ""}</span><label class="tgl"><input type="checkbox" data-set="musik.${key}" data-bool="1" ${S[key] !== false ? "checked" : ""}><span></span></label></div>`;
    // automatische Art ohne Einstellung (Zwillinge von Music Assistant fehlen dort, daher alle Player einzeln)
    const auto = Object.fromEntries(localPlayers(h, { musik: { players: {} } }).map((r) => [r.eid, r.kind]));
    const all = Object.keys(h.states).filter((e) => e.startsWith("media_player.")).sort((a, b) => entName(h, a).localeCompare(entName(h, b), "de"));
    const KIND = { musik: "Musik", tv: "Fernseher", "-": "Nicht anzeigen" };
    const row = (e) => {
      const plat = ((h.entities || {})[e] || {}).platform || "", a = auto[e] ? KIND[auto[e]] : "Zwilling, ausgeblendet";
      return `<div class="srow"><span class="lbl">${esc(entName(h, e))}<small class="st">${esc(e)}${plat === "music_assistant" ? " · Music Assistant" : plat ? ` · ${esc(plat)}` : ""}</small></span>
        <select class="inp" data-ms-kind="${esc(e)}"><option value="">Automatisch (${a})</option>
        ${Object.entries(KIND).map(([k, t]) => `<option value="${k}" ${P[e] === k ? "selected" : ""}>${t}</option>`).join("")}</select></div>`;
    };
    const favs = S.favs || [];
    const TYPES = [["music", "Musik/Stream"], ["playlist", "Playlist"], ["radio", "Radio"], ["album", "Album"], ["url", "Adresse"], ["channel", "Sender (TV)"]];
    const favRow = (f, i) => `<div class="srow"><input class="inp" data-set="musik.favs.${i}.n" value="${esc(f.n || "")}" placeholder="Name, z. B. Radio Bob" aria-label="Name">
      <input class="inp w" data-set="musik.favs.${i}.id" value="${esc(f.id || "")}" placeholder="Adresse oder ID, z. B. https://…/stream.mp3" aria-label="Adresse">
      <select class="inp" data-set="musik.favs.${i}.t" aria-label="Art">${TYPES.map(([k, t]) => `<option value="${k}" ${(f.t || "music") === k ? "selected" : ""}>${t}</option>`).join("")}</select>
      <button class="btn sm" data-act="s-ms-fav-del" data-i="${i}" aria-label="Entfernen" title="Entfernen">${icon("mdi:close")}</button></div>`;
    const pm = S.pause_modes || [];
    const modes = `<span class="mchips">${HOUSE_MODES.map(([k, t, i]) => `<button class="mchip${pm.includes(k) ? " on" : ""}" data-act="s-ms-mode" data-m="${k}" title="${t}" aria-label="${t}" aria-pressed="${pm.includes(k)}">${icon(i)}</button>`).join("")}</span>`;
    return `<div class="set glass" data-sec="musik"><h2>${icon("mdi:music")}Musik und Medien</h2>
      <p class="hint">Alle Media-Player aus Home Assistant, Music Assistant zuerst: Steuert Music Assistant einen Player, den es auch direkt gibt (z. B. Sonos), erscheint er nur einmal. Fernseher erkennt die Visualisierung an der Geräteklasse bzw. Integration, das Label „Haus Musik“ macht einen Player zum Musik-Player.</p>
      ${tg("enabled", "Musik zeigen")}
      ${tg("page", "Seite „Musik“", "im Menü, sobald es einen Player gibt: Player je Raum mit Cover, Lautstärke, Quelle, Gruppen und Favoriten")}
      ${tg("mini", "Mini-Player", "in der Kopfzeile und als Karte auf der Übersicht, solange etwas läuft")}
      ${tg("room", "Raumkacheln", "Cover, Zurück und Lautstärke an Playern in Räumen")}
      ${tg("saver", "Im Bildschirmschoner", "Titel und Cover, solange Musik läuft")}
      <div class="fl-title">Beim Klingeln</div>
      <div class="srow"><span class="lbl">Laufende Musik<small>danach wieder wie vorher</small></span><select class="inp" data-set="musik.bell">${[["leiser", "leiser stellen"], ["pause", "pausieren"], ["aus", "nichts tun"]].map(([k, t]) => `<option value="${k}" ${(S.bell || "leiser") === k ? "selected" : ""}>${t}</option>`).join("")}</select></div>
      <div class="srow"><span class="lbl">Lautstärke beim Klingeln<small>nur „leiser stellen“</small></span><input class="inp s" type="number" min="0" max="50" data-set="musik.bell_vol" data-num="1" value="${esc(String(S.bell_vol ?? 10))}"><span class="rl">%</span></div>
      <div class="srow"><span class="lbl">Wieder wie vorher nach<small>Sekunden; erneutes Klingeln verlängert</small></span><input class="inp s" type="number" min="10" max="600" data-set="musik.bell_s" data-num="1" value="${esc(String(S.bell_s ?? 60))}"><span class="rl">s</span></div>
      <div class="fl-title">Hausmodus</div>
      <div class="srow"><span class="lbl">Alles pausieren bei<small>Musik und Fernseher; keiner gewählt = nie</small></span>${modes}</div>
      <div class="fl-title">Favoriten</div>
      ${tg("ma_favs", "Favoriten aus Music Assistant", "Sender, Playlists, Alben, Künstler, Titel und Podcasts, die in Music Assistant mit ♥ markiert sind; spielen auf Playern von Music Assistant")}
      <div class="srow"><span class="lbl">Benutzer in Music Assistant<small>ab Music Assistant 2.7 hat jeder Benutzer eigene Favoriten; leer = der Benutzer, mit dem Home Assistant angemeldet ist</small></span><input class="inp" type="text" maxlength="60" data-set="musik.ma_user" value="${esc(S.ma_user || "")}" placeholder="Benutzername" autocomplete="off"></div>
      <p class="hint">Eigene Favoriten spielen auf jedem Player über „Medien abspielen“ (media_player.play_media), z. B. die Adresse eines Radio-Streams.</p>
      ${favs.map(favRow).join("")}
      <div class="srow"><button class="pbtn sm" data-act="s-ms-fav-add">${icon("mdi:plus")}Favorit hinzufügen</button></div>
      <div class="fl-title">Player</div>
      ${all.length ? all.map(row).join("") : '<p class="hint">Kein Media-Player gefunden.</p>'}
    </div>`;
  }

  /* Einkauf und Pinnwand: Art je To-do-Liste, Seite, Karte, Kopfzeile, Bildschirmschoner */
  _setListen(D) {
    const h = this._hass, S = D.listen || {}, M = S.lists || {};
    const lists = Object.keys(h.states).filter((e) => e.startsWith("todo.")).sort((a, b) => entName(h, a).localeCompare(entName(h, b), "de"));
    const NAME = Object.fromEntries([...LS_KINDS.map(([k, t]) => [k, t]), ["-", "Nicht anzeigen"]]);
    const tg = (key, label, hint) => `<div class="srow"><span class="lbl">${label}${hint ? `<small>${hint}</small>` : ""}</span><label class="tgl"><input type="checkbox" data-set="listen.${key}" data-bool="1" ${S[key] !== false ? "checked" : ""}><span></span></label></div>`;
    const row = (e) => {
      const cur = M[e] || "", auto = listKind(h, { listen: { lists: {} } }, e);
      return `<div class="srow"><span class="lbl">${esc(entName(h, e))}<small class="st">${esc(e)}</small></span>
        <select class="inp" data-ls-kind="${esc(e)}"><option value="">Automatisch (${NAME[auto]})</option>
        ${[...LS_KINDS.map(([k, t]) => [k, t]), ["-", "Nicht anzeigen"]].map(([k, t]) => `<option value="${k}" ${cur === k ? "selected" : ""}>${t}</option>`).join("")}</select></div>`;
    };
    return `<div class="set glass" data-sec="listen"><h2>${icon("mdi:cart-outline")}Einkauf und Pinnwand</h2>
      <p class="hint">Die To-do-Listen von Home Assistant auf der Seite „Listen“: Einkauf zum Abhaken (Abgehaktes bleibt stehen, bis der Korb geleert wird), Pinnwand als Zettel, weitere Listen zum Abhaken. Listen mit „Einkauf“ im Namen zählen automatisch als Einkauf, mit „Pinnwand“ oder „Notizen“ als Pinnwand. Quelle ist z. B. die Integration „Einkaufsliste“ oder „Lokale To-do-Liste“ (Einstellungen → Geräte &amp; Dienste); Bring!, Todoist und Google Tasks gehen genauso.</p>
      ${tg("enabled", "Listen zeigen")}
      ${tg("page", "Seite „Listen“", "im Menü, sobald es eine Liste gibt")}
      ${tg("card", "Karte „Einkauf“ auf der Übersicht", "die offenen Einkäufe zum Abhaken; leer ausgeblendet")}
      ${tg("header", "In der Kopfzeile", "„Einkauf 3“, solange etwas offen ist")}
      ${tg("saver", "Im Bildschirmschoner", "„Einkauf: Milch, Brot +2“")}
      <div class="fl-title">To-do-Listen</div>
      ${lists.length ? lists.map(row).join("") : '<p class="hint">Keine To-do-Liste gefunden. In Home Assistant die Integration „Einkaufsliste“ oder „Lokale To-do-Liste“ hinzufügen.</p>'}
    </div>`;
  }

  _setPrice(D) {
    const P = D.price || {}, pc = this._model && this._model.price;
    const auto = pc && pc.auto && pc.sensor ? `erkannt: ${esc(pc.sensor)}` : "keiner erkannt";
    const ct = (key, label, hint, min, max) => `<div class="srow"><span class="lbl">${label}<small>${hint}</small></span><input class="inp s" type="number" min="${min}" max="${max}" step="0.1" data-set="price.${key}" data-num="1" value="${P[key]}"><span class="rl">ct/kWh</span></div>`;
    return `<div class="set glass" data-sec="price"><h2>${icon("mdi:currency-eur")}Strompreis</h2>
        <p class="hint">Für die Kosten auf der Seite „Energie“ und den Hinweis an der Wallbox. Ein dynamischer Tarif (z. B. Tibber, Nordpool, EPEX Spot, evcc) wird an der Einheit „…/kWh“ erkannt; liefert der Sensor Preise für später, zeigt die Seite das günstigste Zeitfenster.</p>
        <div class="srow"><span class="lbl">Preissensor nutzen<small>aus = immer fester Preis</small></span><label class="tgl"><input type="checkbox" data-set="price.use_sensor" data-bool="1" ${P.use_sensor !== false ? "checked" : ""}><span></span></label></div>
        <div class="srow"><span class="lbl">Preissensor<small>leer = automatisch (${auto})</small></span>
          <input class="inp w" list="dl-sensor" data-set="price.sensor" value="${esc(P.sensor || "")}" placeholder="sensor.…"></div>
        ${ct("surcharge_ct", "Aufschlag auf den Sensorpreis", "wenn der Sensor nur den Börsenpreis liefert: Netzentgelt, Steuern, Umlagen", -50, 100)}
        ${ct("fixed_ct", "Fester Preis", "ohne Preissensor", 0, 200)}
        
        ${ct("feed_in_ct", "Einspeisevergütung", "für die Bilanz heute", 0, 100)}
        <div class="srow"><span class="lbl">Günstiges Zeitfenster<small>Länge in Stunden, z. B. für eine Ladung des Autos</small></span><input class="inp s" type="number" min="1" max="12" data-set="price.window_h" data-num="1" value="${P.window_h}"><span class="rl">h</span></div></div>`;
  }

  _setWater(D) {
    const W = D.water || {}, A = D.alerts || {}, h = this._hass, c = waterCfg(h, { ...D, water: { ...W, enabled: true, meter: "", gas: "", valve: "" } }) || {};
    const ent = (key, label, hint, auto, list = "dl-sensor") => `<div class="srow"><span class="lbl">${label}<small>${hint}</small></span>
      <input class="inp w" list="${list}" data-set="water.${key}" value="${esc(W[key] || "")}" placeholder="${auto ? `leer = automatisch: ${esc(auto)}` : "leer = automatisch (keiner erkannt)"}"></div>`;
    const nm = (key, label, hint, unit, min, max, step) => `<div class="srow"><span class="lbl">${label}<small>${hint}</small></span><input class="inp s" type="number" min="${min}" max="${max}" step="${step}" data-set="water.${key}" data-num="1" value="${esc(String(W[key] ?? ""))}"><span class="rl">${unit}</span></div>`;
    return `<div class="set glass" data-sec="water"><h2>${icon("mdi:water-pump")}Wasser und Gas</h2>
        <p class="hint">Karte „Wasser &amp; Gas“ auf der Seite „Energie“: Verbrauch heute, je Woche, Monat und Jahr mit Kosten und dem Vergleich zum Schnitt der letzten 4 Wochen. Zähler werden über das Energie-Dashboard, die Labels „Haus Wasser“ bzw. „Haus Gas“ oder die Geräteklasse (Wasser, Gas mit Zählerstand) erkannt..</p>
        <div class="srow"><span class="lbl">Wasser und Gas zeigen<small>Karte auf der Seite „Energie“ und Hauptventil an Leck-Meldungen</small></span><label class="tgl"><input type="checkbox" data-set="water.enabled" data-bool="1" ${W.enabled !== false ? "checked" : ""}><span></span></label></div>
        ${ent("meter", "Wasserzähler", "Zählerstand in m³ oder l (state_class total_increasing)", c.water)}
        ${nm("price_m3", "Wasserpreis", "Frisch- und Abwasser zusammen", "€/m³", 0, 50, 0.01)}
        ${ent("gas", "Gaszähler", "Zählerstand in m³ oder kWh", c.gas)}
        ${nm("gas_ct", "Gaspreis", "Arbeitspreis", "ct/kWh", 0, 100, 0.1)}
        ${nm("gas_kwh_m3", "Gas: kWh je m³", "Brennwert × Zustandszahl von der Gasrechnung; nur bei Zählern in m³", "kWh/m³", 1, 20, 0.01)}
        ${ent("valve", "Hauptventil", "an Meldungen „Dauerfluss“ und ausgelösten Wassermeldern: „Hauptventil schließen“, immer mit Rückfrage", c.valve, "dl-all")}
        ${this._ruleRow(D, "water_flow", "Dauerfluss nachts melden", "Warnung")}
        <div class="srow"><span class="lbl">Dauerfluss: Nachtfenster<small>von – bis, auch über Mitternacht; nur in dieser Zeit wird gezählt</small></span><input class="inp s" type="time" data-set="alerts.flow_from" value="${esc(A.flow_from || "00:00")}"><input class="inp s" type="time" data-set="alerts.flow_to" value="${esc(A.flow_to || "05:00")}"></div>
        <div class="srow"><span class="lbl">Dauerfluss melden ab<small>Minuten Wasserfluss am Stück; Zählerstand muss mindestens alle 5 Minuten steigen</small></span><input class="inp s" type="number" min="5" max="300" data-set="alerts.flow_min" data-num="1" value="${A.flow_min ?? 30}"></div></div>`;
  }

  /** Lüftung: Integration „Lüftung CW300“ automatisch, sonst Entitäten und Modi frei zuordnen (Label „Haus Lüftung“). */
  _setVent(D) {
    const h = this._hass, V = D.lueftung || {}, E = ventEntities(h, D);
    const auto = ventEntities(h, { lueftung: { ...V, ents: {} } }), cw = isCw300(h, E.modus);
    const tgl = (key, label, hint, on) => `<div class="srow"><span class="lbl">${label}<small>${hint}</small></span><label class="tgl"><input type="checkbox" data-set="lueftung.${key}" data-bool="1" ${on ? "checked" : ""}><span></span></label></div>`;
    const fld = ([k, label, hint]) => `<div class="srow"><span class="lbl">${label}<small>${hint}</small></span>
      <input class="inp w" list="dl-all" data-set="lueftung.ents.${k}" value="${esc((V.ents || {})[k] || "")}" placeholder="${auto[k] ? `automatisch: ${esc(auto[k])}` : "nicht gefunden – Entität eintragen"}"></div>`;
    const M = ventMode(h, E, D), opts = modeOptions(M.st), names = V.modes || {};
    const auto2 = ventMode(h, E, { lueftung: { ...V, modes: {} } }).map;
    const modeRow = (m) => `<div class="srow"><span class="lbl">${LV_MODES[m]}<small>${{ abwesend: "Hausmodus Abwesend/Urlaub", normal: "zurück zu Hause, nach schlechter Luft", intensiv: "bei schlechter Luft, Tipp am Wanddisplay", aus: "bleibt beim Hausmodus aus", stosslueften: "optional" }[m]}</small></span>
      <select class="inp" data-set="lueftung.modes.${m}"><option value="">${auto2[m] ? `Automatisch (${esc(auto2[m])})` : "Automatisch (keine passende Option)"}</option>${opts.map((o) => `<option value="${esc(o)}" ${names[m] === o ? "selected" : ""}>${esc(o)}</option>`).join("")}</select></div>`;
    const found = E.modus ? `Erkannt: ${cw ? "Lüftung CW300" : "Modus " + entName(h, E.modus)}${E.stellwert ? " · Stellwert" : ""}${E.storung_abluftlufter ? " · Störung" : ""}${E.filter_laufzeit || E.filter_wechseln ? " · Filter" : ""}` : "Keine Lüftung erkannt. Modus-Entität eintragen oder der Anlage das Label „Haus Lüftung“ geben.";
    return `<div class="set glass" data-sec="lueftung"><h2>${icon("mdi:hvac")}Lüftung</h2>
        <p class="hint">Karte „Lüftung“ auf der Seite „Klima“: Stellwert, Modus, Temperaturen, Bypass und Filter${lvPanel(h) ? ", dazu Sprünge auf die Lüftungsseite" : ""}. Die Integration „Lüftung CW300“ wird automatisch erkannt; jede andere Lüftung über die Felder unten oder das Label „Haus Lüftung“ an Gerät oder Entitäten. Leere Felder = automatisch.${cw ? " Meldet die Haus Visualisierung Störung und Filterwechsel, in der Lüftungs-Integration unter „Konfigurieren“ die eigenen Meldungen ausschalten, sonst kommen sie doppelt." : ""}</p>
        <p class="hint techfound">${esc(found)}</p>
        ${tgl("enabled", "Lüftung zeigen", "Karte auf der Seite „Klima“", V.enabled !== false)}
        ${E.modus ? `${this._ruleRow(D, "lueftung", "Störung und Filterwechsel melden", D.maintenance && D.maintenance.cw300 === false ? "Störung als Alarm (nach einer Minute), Filter als Hinweis" : "Störung als Alarm (nach einer Minute); den Filter meldet die Wartung (Aufgabe „Lüftungsfilter“)")}
        ${tgl("house_mode", "Mit dem Hausmodus koppeln", "Abwesend und Urlaub stellen die Lüftung auf „Abwesend“, zurück zu Hause wieder auf „Normal“ (nur wenn sie noch auf „Abwesend“ steht; eine ausgeschaltete Lüftung bleibt aus)", !!V.house_mode)}` : ""}
        <div class="fl-title">Entitäten</div>${LV_FIELDS.map(fld).join("")}
        ${opts.length ? `<div class="fl-title">Modi</div><p class="hint">Welche Option von ${esc(E.modus)} welcher Modus ist; Hausmodus, Luftqualität und Wanddisplay schalten darüber.</p>${LV_MODE_KEYS.map(modeRow).join("")}` : ""}</div>`;
  }

  /** Kameras: mit UniFi Protect alles automatisch (Kameras, Privatsphäre-Modus), sonst die Kameras der Seite Sicherheit
   *  (je Gerät eine) mit frei wählbarem Privatsphäre-Schalter (`kameras.switches`, leer = automatisch am Gerät). */
  _setKam(D) {
    const h = this._hass, pcams = protectCams(h), K = D.kameras || {}, sel = new Set(K.privacy || []);
    const cams = pcams.length ? pcams : oneCamPerDevice(h, buildModel(h, D).visibleAreas.flatMap((a) => a.groups.camera || []));
    if (!cams.length) return "";
    const tgl = (key, label, hint, on) => `<div class="srow"><span class="lbl">${label}<small>${hint}</small></span><label class="tgl"><input type="checkbox" data-set="kameras.${key}" data-bool="1" ${on ? "checked" : ""}><span></span></label></div>`;
    let withPriv, hint, rows = "";
    if (pcams.length) {
      const priv = new Set(Object.values(h.entities || {}).filter((e) => e.platform === "unifiprotect" && e.translation_key === "privacy_mode").map((e) => e.device_id));
      withPriv = cams.filter((c) => priv.has((h.entities[c] || {}).device_id));
      hint = `Karte „Kameras“ auf der Seite „Sicherheit“ mit den Kameras aus UniFi Protect und wie viele erreichbar sind${pvPanel(h) ? ", dazu die letzten Erkennungen und Sprünge in die Protect Visualisierung (Live, Ereignisse, je Kamera; auch aus Klingel und Zeitleiste)" : ""}. Warnungen (Kamera offline, Protect nicht erreichbar, Festplatte) stehen unter „Warnungen“.`;
    } else {
      const sw = K.switches || {};
      withPriv = cams.filter((c) => sw[c] || autoSwitch(h, c));
      hint = "Karte „Kameras“ auf der Seite „Sicherheit“ mit den Kameras der Räume und wie viele erreichbar sind. Als Erkennungen (Zeitleiste, Wanddisplay) zählen Bewegungsmelder am Gerät der Kamera. Festplatten-Warnung, Person/Tier/Paket und Sprünge in die Ereignisse gibt es nur mit UniFi Protect. Warnungen (Kamera offline, alle nicht erreichbar) stehen unter „Warnungen“.";
      rows = `<div class="fl-title">Privatsphäre-Schalter je Kamera</div>
        ${cams.map((c) => { const a = autoSwitch(h, c); return `<div class="srow"><span class="lbl">${esc(entName(h, c))}<small>Schalter an = Privatsphäre (keine Aufnahme)</small></span><input class="inp w" list="dl-all" data-kamsw="${esc(c)}" value="${esc(sw[c] || "")}" placeholder="${a ? `leer = automatisch: ${esc(a)}` : "switch.… (keiner erkannt)"}"></div>`; }).join("")}`;
    }
    return `<div class="set glass" data-sec="kameras"><h2>${icon("mdi:cctv")}Kameras</h2>
        <p class="hint">${hint}</p>
        ${tgl("enabled", "Karte „Kameras“ zeigen", "aus = einfache Kamera-Kacheln wie früher", K.enabled !== false)}
        <div class="srow"><span class="lbl">Kamera-Standbilder<small>Sekunden zwischen zwei Bildern, nur sichtbare Kameras</small></span><input class="inp s" type="number" min="3" max="120" data-set="camera_interval" data-num="1" value="${D.camera_interval}"></div>
        ${rows}
        ${withPriv.length ? `${tgl("house_mode", "Privatsphäre-Modus mit dem Hausmodus koppeln", "Abwesend und Urlaub schalten den Privatsphäre-Modus der gewählten Kameras aus (sie zeichnen auf), zurück zu Hause wieder ein", !!K.house_mode)}
        <div class="fl-title">Kameras mit Privatsphäre-Modus (meist die Innenkameras)</div>
        <div class="srow"><div class="tchips">${withPriv.map((c) => `<label class="tchip${sel.has(c) ? " on" : ""}"><input type="checkbox" data-kampriv="${esc(c)}" ${sel.has(c) ? "checked" : ""}>${icon("mdi:cctv")}${esc(entName(h, c))}</label>`).join("")}</div></div>` : ""}</div>`;
  }

  _setWall(D) {
    const W = D.wallpanel, h = this._hass;
    const ids = Object.keys(h.states);
    const tg = (key, label, hint) => `<div class="srow"><span class="lbl">${label}${hint ? `<small>${hint}</small>` : ""}</span><label class="tgl"><input type="checkbox" data-set="wallpanel.${key}" data-bool="1" ${W[key] ? "checked" : ""}><span></span></label></div>`;
    const nm = (key, label, hint, max) => `<div class="srow"><span class="lbl">${label}${hint ? `<small>${hint}</small>` : ""}</span><input class="inp s" type="number" min="0" max="${max}" data-set="wallpanel.${key}" data-num="1" value="${W[key]}"></div>`;
    const autoW = ids.find((e) => e.startsWith("weather."));
    return `<div class="set glass"><h2>${icon("mdi:tablet-dashboard")}Wandpanel</h2>
      <p class="hint">Für ein Tablet an der Wand: Vollbild ohne Seitenleiste, Bildschirmschoner mit Uhr, Wetter, Hausmodus und Meldungen, und nach einer Weile ohne Berührung zurück zur Startseite. Klingel, neue Alarme und ein Bewegungsmelder wecken das Panel.</p>
      <div class="fl-title">Zeiten</div>
      ${nm("saver_min", "Bildschirmschoner nach", "Minuten ohne Berührung; 0 = nie", 240)}
      ${nm("black_min", "Danach schwarz nach", "weitere Minuten; 0 = nie (schont OLED-Bildschirme)", 600)}
      ${nm("return_min", "Zurück zur Startseite nach", "Minuten ohne Berührung; 0 = nie. Nicht bei ungespeicherten Einstellungen", 240)}
      <div class="fl-title">Verhalten</div>
      ${tg("fullscreen", "Vollbild", "beim ersten Tippen; Kiosk-Browser wie Fully Kiosk erledigen das selbst")}
      ${tg("hide_sidebar", "Seitenleiste von Home Assistant ausblenden", "nur auf Wandpanels; wird beim Ausschalten zurückgesetzt")}
      ${tg("wake_alarm", "Bei neuem Alarm aufwecken", "Klingel weckt immer")}
      ${tg("alarm_plan", "Bei Alarm Grundriss zeigen", "springt bei einem neuen Alarm auf den Grundriss und hebt den Raum hervor; nur mit Grundriss")}
      ${tg("night_dim", "Nachts dunkler", "im Hausmodus Nacht und in der Nachtzeit")}
      ${tg("big_font", "Große Schrift", "Seiten etwa 15 % größer, für das Ablesen aus der Entfernung; Leiste und Bildschirmschoner bleiben")}
      <div class="srow"><span class="lbl">Nachtzeit<small>von – bis, auch über Mitternacht</small></span><input class="inp s" type="time" data-set="wallpanel.night_from" value="${esc(W.night_from || "23:00")}"><input class="inp s" type="time" data-set="wallpanel.night_to" value="${esc(W.night_to || "06:00")}"></div>
      <div class="srow"><span class="lbl">Bewegungsmelder am Panel<small>weckt wie eine Berührung, z. B. binary_sensor.flur_bewegung</small></span><input class="inp w" list="dl-motion" data-set="wallpanel.wake_entity" value="${esc(W.wake_entity || "")}" placeholder="binary_sensor.…"></div>
    </div>
    <div class="set glass"><h2>${icon("mdi:power-sleep")}Bildschirmschoner</h2>
      <p class="hint">Was der Schoner am Wandpanel zeigt (wann er startet, steht unter „Wandpanel“). Gilt auch für die Wanddisplays (dort ohne Datum und Uhrgröße).</p>
      <div class="fl-title">Inhalte</div>
      <div class="srow"><span class="lbl">Uhrgröße</span><select class="inp" data-set="wallpanel.clock_size">${[["l", "Groß"], ["m", "Mittel"], ["s", "Klein"]].map(([k, t]) => `<option value="${k}" ${(W.clock_size || "l") === k ? "selected" : ""}>${t}</option>`).join("")}</select></div>
      ${tg("sv_date", "Datum")}
      ${tg("sv_weather", "Wetter und Außentemperatur", "Außenfühler, sonst Wetter-Entität")}
      <div class="srow"><span class="lbl">Innentemperatur</span><select class="inp" data-set="wallpanel.sv_indoor"><option value="" ${!W.sv_indoor ? "selected" : ""}>Aus</option><option value="avg" ${W.sv_indoor === "avg" ? "selected" : ""}>Haus Ø</option>${((this._model && this._model.visibleAreas) || []).filter((a) => a.tempId).map((a) => `<option value="${esc(a.id)}" ${W.sv_indoor === a.id ? "selected" : ""}>${esc(a.name)}</option>`).join("")}</select></div>
      ${tg("sv_forecast", "Vorhersage morgen")}
      ${tg("sv_pv", "PV-Leistung", "ab 50 W")}
      ${tg("sv_mode", "Hausmodus")}
      ${tg("sv_appl", "Fertige Geräte")}
      ${tg("sv_shade", "Beschattungshinweis")}
      ${tg("sv_status", "Meldungen", "wichtigste Meldung oder „Alles in Ordnung“")}
      ${tg("wander", "Wandern lassen", "aus = Uhr und Infos bleiben mittig; an = jede Minute ein Stück versetzt gegen Einbrennen (bei OLED sinnvoll, LCDs wie im iPad brennen kaum ein)")}
      <div class="srow"><span class="lbl">Wetter<small>leer = automatisch${autoW ? ` (${esc(autoW)})` : ""}</small></span><input class="inp w" list="dl-weather" data-set="wallpanel.weather" value="${esc(W.weather || "")}" placeholder="weather.…"></div>
      <div class="fl-title">Fotos</div>
      <p class="hint">Fotos aus Apple Fotos: in der Fotos-App ein geteiltes Album anlegen, unter „Personen“ → „Öffentliche Website“ einschalten und den Link hier eintragen. Die Integration holt die Bilder alle 6 Stunden und speichert sie in Home Assistant. Querformat füllt den Bildschirm und zoomt langsam, Hochformat steht im Rahmen vor einem weichgezeichneten Hintergrund. Nachts und im Schwarz-Modus bleiben die Fotos aus.</p>
      <div class="srow"><span class="lbl">Link zum geteilten iCloud-Album<small>https://photos.icloud.com/shared/album/… (ältere Alben: https://www.icloud.com/sharedalbum/#…); leer = ohne Fotos</small></span><input class="inp w" type="url" data-set="wallpanel.photos" value="${esc(W.photos || "")}" placeholder="https://photos.icloud.com/shared/album/…"></div>
      ${W.photos ? `<div class="srow"><span class="lbl">Bild wechseln alle</span><input class="inp s" type="number" min="5" max="3600" data-set="wallpanel.photo_sec" data-num="1" value="${W.photo_sec}"><span class="rl">s</span></div>
      ${tg("photo_caption", "Beschriftung", "Titel, Aufnahmeort und Datum des Fotos, falls vorhanden")}
      <div class="srow"><span class="lbl">Stand<small data-foto-status="1">${this._fotoStatusText()}</small></span><button class="pbtn" data-act="s-fotos-refresh">${icon("mdi:refresh")}Jetzt laden</button></div>` : ""}
      <div class="srow"><button class="pbtn" data-act="s-saver-test">${icon("mdi:power-sleep")}Bildschirmschoner zeigen</button><span class="lbl"><small>Tippen beendet ihn wieder.</small></span></div>
      <datalist id="dl-weather">${ids.filter((e) => e.startsWith("weather.")).map((e) => `<option value="${esc(e)}">`).join("")}</datalist>
      <datalist id="dl-motion">${ids.filter((e) => e.startsWith("binary_sensor.") && PRESENCE_DC.has(dc(h.states[e]))).map((e) => `<option value="${esc(e)}">`).join("")}</datalist>
    </div>`;
  }

  /** Heizung (part "heat", Reiter Technik) oder Wallbox (part "wb", Reiter Energie). */
  _setTech(D, part) {
    useCss(STIL);
    const h = this._hass, m = buildModel(h, { ...D, hidden_areas: [] }), T = m.tech;
    // automatisch erkannte Zuordnung (ohne eigene Einträge) für die Platzhalter
    const blankH = Object.fromEntries(Object.entries(D.heating).map(([k, v]) => [k, typeof v === "string" ? "" : k === "tank" ? [] : v]));
    const blankW = Object.fromEntries(Object.entries(D.wallbox).map(([k, v]) => [k, typeof v === "string" ? "" : v]));
    const auto = techCfg(h, { ...D, heating: { ...blankH, enabled: true }, wallbox: { ...blankW, enabled: true } }, m.areas);
    const AH = auto.heat || {}, AW = auto.wb || {}, AS = stEntities(h);
    const areaName = (id) => (id && m.areas.get(id) ? m.areas.get(id).name : "–");
    const areaSel = (path, cur, autoId) => `<select class="inp" data-set="${path}"><option value="">Automatisch (${esc(areaName(autoId))})</option>${[...m.areas.values()].sort((a, b) => a.name.localeCompare(b.name, "de")).map((a) => `<option value="${esc(a.id)}" ${cur === a.id ? "selected" : ""}>${esc(a.name)}</option>`).join("")}</select>`;
    const fld = (sec, key, label, hint, autoV) => `<div class="srow"><span class="lbl">${label}${hint ? `<small>${hint}</small>` : ""}</span>
      <input class="inp w" list="dl-all" data-set="${sec}.${key}" value="${esc(D[sec][key] || "")}" placeholder="${autoV ? `automatisch: ${esc(autoV)}` : "nicht gefunden – Entität eintragen"}"></div>`;
    const tg = (path, on, label, hint) => `<div class="srow"><span class="lbl">${label}${hint ? `<small>${hint}</small>` : ""}</span><label class="tgl"><input type="checkbox" data-set="${path}" data-bool="1" ${on ? "checked" : ""}><span></span></label></div>`;
    const numf = (path, v, label, hint, min, max, step = 1) => `<div class="srow"><span class="lbl">${label}${hint ? `<small>${hint}</small>` : ""}</span><input class="inp s" type="number" min="${min}" max="${max}" step="${step}" data-set="${path}" data-num="1" value="${v}"></div>`;
    const H = D.heating, W = D.wallbox, eh = T.heat, ew = T.wb;
    const tank = eh ? eh.tank : [];
    const found = (c, parts) => (c ? `Erkannt: ${parts.filter(Boolean).join(" · ")}` : "Nichts erkannt.");
    const M = H.manual || {};
    if (part === "wb") return `<div class="set glass"><h2>${icon("mdi:ev-station")}Wallbox</h2>
      <p class="hint">Die Karte „Wallbox“ erscheint auf der Raumseite der Einfahrt: Ladeleistung, Ladestand und Reichweite des Autos, geladene Energie, Lademodus (z. B. Aus, Sofort, Smart, PV) und Ziel-Ladestand. Passt zu EVCC und anderen Wallboxen. Leere Felder = automatisch.</p>
      <p class="hint techfound">${esc(found(ew, [ew && `Raum ${areaName(ew.area)}`, ew && ew.power && "Ladeleistung", ew && ew.mode && "Lademodus", ew && ew.soc && "Ladestand", ew && ew.limit && "Ziel"]))}</p>
      ${tg("wallbox.enabled", W.enabled !== false, "Wallbox-Karte anzeigen")}
      <div class="srow"><span class="lbl">Raum</span>${areaSel("wallbox.area", W.area, AW.area)}</div>
      
      ${fld("wallbox", "power", "Ladeleistung", "W oder kW", AW.power)}
      ${fld("wallbox", "mode", "Lademodus", "Auswahl (select)", AW.mode)}
      ${fld("wallbox", "soc", "Ladestand Auto", "%", AW.soc)}
      ${fld("wallbox", "limit", "Ziel-Ladestand", "number – in der Karte mit − / + änderbar", AW.limit)}
      ${fld("wallbox", "energy", "Geladen (Sitzung)", "kWh", AW.energy)}
      ${fld("wallbox", "range", "Reichweite", "km", AW.range)}
      ${fld("wallbox", "connected", "Fahrzeug angesteckt", "binary_sensor", AW.connected)}
      ${fld("wallbox", "charging", "Lädt", "binary_sensor", AW.charging)}
      ${lpSettingsHTML(this, D, this._ruleRow(D, "wallbox", "Meldungen der Wallbox", "Warnung · Hinweis"))}
      ${this._setWbModes(D, ew)}
    </div>`;
    return `<div class="set glass"><h2>${icon("mdi:heating-coil")}Heizung</h2>
      <p class="hint">Die Karte „Heizung“ erscheint auf der Raumseite des Heizungsraums: Speicher mit Schichtung und Ladung, Kamin mit Pumpe, die Heizkurve mit Betriebspunkt, der Heizkreis (Vorlauf, Rücklauf, Pumpe) und weitere Werte (z. B. einer Wärmepumpe) – jeder Baustein lässt sich abschalten. Die Heizkurve kommt aus der Integration „Heizkurve Fußbodenheizung“ (Sensor mit Kurvenpunkten), sonst aus den Werten unten. Leere Felder = automatisch.</p>
      <p class="hint techfound">${esc(found(eh, [eh && `Raum ${areaName(eh.area)}`, tank.length && `${tank.length} Speicherfühler`, eh && eh.stove && "Kamin", eh && eh.curve && `Heizkurve ${eh.curve}`, eh && eh.mixer && "Mischer", eh && eh.ret && "Rücklauf", eh && eh.hpump && "Heizungspumpe"]))}</p>
      ${tg("heating.enabled", H.enabled !== false, "Heizungs-Karte anzeigen")}
      <div class="srow"><span class="lbl">Raum<small>auf dessen Raumseite die Karte steht</small></span>${areaSel("heating.area", H.area, AH.area)}</div>
      <div class="srow"><span class="lbl">Bausteine<small>was die Karte zeigt – z. B. ohne Kamin oder ohne Schichtspeicher</small></span><div class="tchips">${[["tank", "Speicher", "mdi:storage-tank-outline"], ["stove", "Kamin", "mdi:fireplace"], ["curve", "Heizkurve", "mdi:chart-bell-curve-cumulative"], ["circuit", "Heizkreis", "mdi:pipe"], ["ww", "Warmwasser", "mdi:shower-head"]]
        .map(([k, t, i]) => `<label class="tchip${(H.parts || {})[k] !== false ? " on" : ""}"><input type="checkbox" data-set="heating.parts.${k}" data-bool="1" ${(H.parts || {})[k] !== false ? "checked" : ""}>${icon(i)}${t}</label>`).join("")}</div></div>
      <div class="srow"><span class="lbl">Weitere Werte<small>Baustein „Werte“ für Wärmepumpe, Gastherme, Leistung …; leer = Entitäten mit dem Label „Haus Heizung“${eh && eh.extra && eh.extra.length && !(H.extra || []).length ? ` (${eh.extra.length} erkannt)` : ""}</small></span>
        <input class="inp w" list="dl-all" data-set="heating.extra" data-csv="1" value="${esc((H.extra || []).join(", "))}" placeholder="sensor.waermepumpe_leistung, sensor.gastherme_status"></div>
      <div class="fl-title">Speicher</div>
      <div class="srow">${tank.length ? `<div class="pins sortl" style="padding-left:0" data-sort="tank" data-axis="x">${tank.map((e) => `<span class="pin sitem" data-sort-id="${esc(e)}" data-drag title="Ziehen: von oben nach unten sortieren">${esc(entName(h, e))}<button data-act="s-tank-del" data-eid="${esc(e)}" aria-label="Entfernen" title="Entfernen">${icon("mdi:close")}</button></span>`).join("")}</div>` : '<span class="lbl"><small>Keine Speicherfühler gefunden.</small></span>'}</div>
      <div class="srow"><input class="inp w" list="dl-all" placeholder="Fühler hinzufügen, z. B. sensor.speicher_oben" data-tank-input="1"><button class="pbtn" data-act="s-tank-add">${icon("mdi:plus")}Hinzufügen</button>
        ${H.tank && H.tank.length ? `<button class="pbtn" data-act="s-tank-auto">${icon("mdi:auto-fix")}Automatisch</button>` : ""}</div>
      <p class="hint">Reihenfolge von oben nach unten – am Chip ziehen. ${H.tank && H.tank.length ? "Eigene Auswahl." : "Automatisch: Fühler mit dem Label „Haus Speicher“, sonst Temperaturfühler mit „Speicher“ oder „Puffer“ im Namen."}</p>
      <div class="srow"><span class="lbl">Speicher kalt / heiß<small>°C für Farbe und Ladung: kalt = 0 %, heiß = 100 %</small></span>
        <input class="inp s" type="number" min="0" max="90" data-set="heating.tank_min" data-num="1" value="${H.tank_min}"><span class="rl">bis</span>
        <input class="inp s" type="number" min="10" max="99" data-set="heating.tank_max" data-num="1" value="${H.tank_max}"></div>
      <div class="fl-title">Warmwasser und Kamin-Hinweis</div>
      <p class="hint">Die Karte „Heizung“ zeigt, für wie viele Duschen der Speicher noch reicht, und mit Kamin, ob er sich heute lohnt oder Vorrat und Sonne bis morgen Abend genügen. Verbrauch und Solarertrag lernt die Visualisierung aus der Langzeitstatistik.</p>
      ${[["liter", "Speichergröße", "Liter", 50, 5000], ["dusche", "Eine Dusche", "Liter mit 40 °C", 10, 200], ["min", "Mindesttemperatur oben", "°C; darunter reicht es nicht mehr zum Duschen", 41, 65],
        ["gas", "Nachheizung ab", "°C, z. B. Gastherme; 0 = keine", 0, 80], ["bedarf", "Bedarf am Tag", "Duschen", 0, 20]]
        .map(([k, t, u, mn, mx]) => numf(`heating.ww.${k}`, (H.ww || {})[k], t, u, mn, mx)).join("")}
      ${this._ruleRow(D, "kamin", "Nachmittags melden, wenn sich der Kamin lohnt", "Hinweis")}
      <div class="fl-title">Kamin</div>
      ${fld("heating", "stove", "Kamin-Temperatur", "", AH.stove)}
      ${fld("heating", "stove_pump", "Kamin-Pumpe", "Drehzahl in % oder Schalter", AH.pump)}
      ${numf("heating.stove_hot", H.stove_hot, "Kamin heizt ab", "°C", 20, 120)}
      <div class="fl-title">Solarthermie</div>
      <p class="hint">Zeilen „Solar“ und „Störung“ der Karte „Heizung“ in der Übersicht. Leer = Entitäten der Integration „Solarthermie“, ohne sie hier eigene eintragen. Eigene Speicherfühler und Vorlauf gehen auch dort der Integration vor.</p>
      ${fld("heating", "solar_status", "Status", "Text-Sensor oder Schalter/Binärsensor, z. B. Solarpumpe läuft", AS.status)}
      ${fld("heating", "solar_power", "Solarleistung", "W oder kW", AS.solar_power)}
      ${fld("heating", "solar_fault", "Störung", "binary_sensor – an = Störung", AS.problem)}
      <div class="fl-title">Heizkreis</div>
      <p class="hint">Vorlauf, Rücklauf und Heizungspumpe für die Karte „Heizung“ in der Übersicht und auf der Raumseite – ohne Heizkurve als Baustein „Heizkreis“. Leer = Label („Haus Vorlauf“, „Haus Rücklauf“, „Haus Heizungspumpe“), sonst nach Namen.</p>
      ${fld("heating", "flow", "Vorlauf Ist", "", AH.flow)}
      ${fld("heating", "ret", "Rücklauf", "", AH.ret)}
      ${fld("heating", "pump", "Heizungspumpe", "Drehzahl in % oder Schalter", AH.hpump)}
      <div class="fl-title">Heizkurve</div>
      ${fld("heating", "curve", "Heizkurve (Soll-Vorlauf)", "Sensor der Integration mit Attributen slope, level, curve …", AH.curve)}

      ${fld("heating", "outdoor", "Außentemperatur", "für die Heizungs-Analyse und die Heizkurve ohne Sensor", AH.outdoor)}
      ${fld("heating", "mixer", "Mischer-Stellgröße", "Sensor der Mischerregelung", AH.mixer)}
      ${tg("heating.manual_curve", H.manual_curve, "Heizkurve selbst berechnen", "ohne Integration: Werte unten, Formel wie in der Integration")}
      ${H.manual_curve || !(eh && eh.curve) ? `<div class="srow sub techman">
        ${[["slope", "Steilheit", 0.1, 3, 0.05], ["level", "Niveau K", -15, 15, 0.5], ["room", "Raum °C", 15, 28, 0.5], ["min", "Min °C", 15, 45, 1], ["max", "Max °C", 25, 70, 1], ["limit", "Heizgrenze °C", 5, 25, 1]]
          .map(([k, t, mn, mx, st]) => `<label class="tml"><small>${t}</small><input class="inp xs" type="number" min="${mn}" max="${mx}" step="${st}" data-set="heating.manual.${k}" data-num="1" value="${M[k]}"></label>`).join("")}</div>` : ""}
      <div class="fl-title">Heizungs-Analyse</div>
      <p class="hint">Karte auf der Klimaseite: wertet die letzten 30 Tage aus (Raumtemperaturen gegen Soll und Außentemperatur, Auskühlung in der Heizpause) und empfiehlt Heizkurve, Pause und Abgleich der Heizkreise bzw. Heizkörper.</p>
      <div class="srow"><span class="lbl">Heizungsart<small>bestimmt Trägheit und Empfehlungen</small></span><select class="inp" data-set="heating.system">${[["fbh", "Fußbodenheizung"], ["hk", "Heizkörper"]].map(([k, t]) => `<option value="${k}" ${(H.system || "fbh") === k ? "selected" : ""}>${t}</option>`).join("")}</select></div>
      <div class="srow"><span class="lbl">Heizpause nachts<small>Uhrzeit aus bis an; gleiche Zeit = keine Pause</small></span>
        <input class="inp s" type="number" min="0" max="23" data-set="heating.pause_from" data-num="1" value="${H.pause_from ?? 22}"><span class="rl">bis</span>
        <input class="inp s" type="number" min="0" max="23" data-set="heating.pause_to" data-num="1" value="${H.pause_to ?? 5}"><span class="rl">Uhr</span></div>
      ${this._ruleRow(D, "heizanalyse", "Heizungs-Empfehlungen melden", "Hinweis")}
    </div>`;
  }

  /** Wallbox: Namen der Lademodi frei zuordnen (Optionen der Auswahl-Entität). */
  _setWbModes(D, ew) {
    const ms = ew && ew.mode && this._hass.states[ew.mode];
    const opts = ms ? (ms.attributes.options || []) : [];
    if (!opts.length) return "";
    const names = (D.wallbox && D.wallbox.mode_names) || {};
    return `<div class="fl-title">Lademodi</div>
      <p class="hint">Knöpfe der Karte aus den Optionen von ${esc(ew.mode)}. Eigener Name je Modus, „-“ blendet ihn aus; leer = ${opts.some((o) => WB_MODES[String(o).toLowerCase()]) ? "Name wie bei EVCC" : "Name der Option"}.</p>
      ${opts.map((o) => `<div class="srow"><span class="lbl">${esc(o)}</span><input class="inp" data-wb-mode="${esc(o)}" value="${esc(names[o] || "")}" placeholder="${esc(WB_MODES[String(o).toLowerCase()] || o)}" maxlength="30"></div>`).join("")}`;
  }

  /* Beschattung: Hinweise nach Wettervorhersage, Sonnenstand und Ausrichtung der Rollos */
  /* Haushaltsgeräte: Erkennung über Leistung oder Status, Tür zum Quittieren, Restzeit */
  _setAppl(D) {
    useCss(STIL);
    const A = D.appliances || { enabled: true, auto: true, items: [] }, h = this._hass;
    const found = applList(h, { appliances: { enabled: true } });
    const auto = found.filter((a) => a.auto);
    const kinds = [["", "Automatisch (Name)"], ["wash", "Waschmaschine"], ["dry", "Trockner"], ["dish", "Spülmaschine"], ["other", "Anderes Gerät"]];
    const ent = (i, key, ph, title) => `<input class="inp" style="flex:1 1 200px" list="dl-all" data-set="appliances.items.${i}.${key}" value="${esc(A.items[i][key] || "")}" placeholder="${ph}" title="${title}">`;
    const nm = (i, key, unit, min, max, title) => `<input class="inp xs" type="number" min="${min}" max="${max}" step="1" data-set="appliances.items.${i}.${key}" data-num="1" value="${esc(String(A.items[i][key] ?? ""))}" title="${title}"><span class="rl">${unit}</span>`;
    const rows = A.items.map((it, i) => `<div class="actcard">
      <div class="actrow"><input class="inp" style="flex:1 1 160px" data-set="appliances.items.${i}.name" value="${esc(it.name || "")}" placeholder="Name, z. B. Waschmaschine">
        <select class="inp" data-set="appliances.items.${i}.kind">${kinds.map(([k, t]) => `<option value="${k}" ${(it.kind || "") === k ? "selected" : ""}>${t}</option>`).join("")}</select>
        <button class="sbtn danger" data-act="s-appl-del" data-i="${i}" aria-label="Entfernen" title="Entfernen">${icon("mdi:delete-outline")}</button></div>
      <div class="actrow sub">${ent(i, "power", "Leistung: sensor.…_power", "Leistung in W (Steckdose mit Messung)")}${ent(i, "status", "Programmstatus (optional)", "z. B. Home Connect, Miele: läuft/fertig")}</div>
      <div class="actrow sub">${ent(i, "energy", "Energiezähler in kWh (optional)", "genauer als die aufsummierte Leistung")}${ent(i, "door", "Tür (optional): binary_sensor.…", "Tür auf quittiert „fertig“")}${ent(i, "remaining", "Restzeit (optional)", "Zeitpunkt oder Minuten")}</div>
      <div class="actrow sub"><span class="rl">läuft ab</span>${nm(i, "start_w", "W", 1, 2000, "Startgrenze: so viel Leistung mindestens 1 Minute lang")}<span class="rl">fertig unter</span>${nm(i, "stop_w", "W", 1, 2000, "Stoppgrenze")}<span class="rl">für</span>${nm(i, "stop_min", "min", 1, 60, "so lange unter der Stoppgrenze (Spülmaschine trocknet oft lange ohne Strom: eher 10–20 min)")}</div></div>`).join("");
    return `<div class="set glass" data-sec="appliances"><h2>${icon("mdi:washing-machine")}Haushaltsgeräte</h2>
      <p class="hint">Karte „Geräte“ auf der Übersicht: läuft seit, Restzeit, „fertig seit …“, Energie und Kosten je Durchgang (Strompreis aus Energie → Strompreis; eigener PV-Strom zählt nicht). Bei „fertig“ kommt eine Meldung (Hinweis, auch als Push), bis jemand quittiert, die Tür öffnet oder das Gerät neu startet. Dazu ein Tipp, wann sich das Starten lohnt (PV-Überschuss, günstiges Zeitfenster, Solarprognose).</p>
      <div class="srow"><span class="lbl">Haushaltsgeräte auswerten</span><label class="tgl"><input type="checkbox" data-set="appliances.enabled" data-bool="1" ${A.enabled !== false ? "checked" : ""}><span></span></label></div>
      <div class="srow"><span class="lbl">Automatisch erkennen<small>ohne eigene Einträge: Leistungssensoren mit Waschmaschine, Trockner oder Spülmaschine im Namen${auto.length ? ` – erkannt: ${esc(auto.map((a) => `${a.name} (${a.power})`).join(", "))}` : " – zurzeit keine erkannt"}</small></span><label class="tgl"><input type="checkbox" data-set="appliances.auto" data-bool="1" ${A.auto !== false ? "checked" : ""}><span></span></label></div>
      ${this._ruleRow(D, "appliances", "Fertig melden", "Hinweis")}
      ${rows ? `<div class="appllist">${rows}</div>` : ""}
      <div class="srow"><button class="pbtn" data-act="s-appl-add">${icon("mdi:plus")}Gerät hinzufügen</button>${auto.length && !A.items.length ? `<button class="pbtn" data-act="s-appl-add" data-auto="1">${icon("mdi:auto-fix")}Erkannte übernehmen und anpassen</button>` : ""}</div>
    </div>`;
  }

  _setShade(D) {
    const h = this._hass, m = buildModel(h, { ...D, hidden_areas: [] }), S = D.shading || {};
    const F = S.facing || {}, loc = homeLoc(h), wid = weatherIdOf(h, D);
    const covers = [...(m.agg.covers || [])].sort((a, b) => {
      const ra = (m.eidArea.get(a) || {}).name || "", rb = (m.eidArea.get(b) || {}).name || "";
      return ra.localeCompare(rb, "de") || entName(h, a).localeCompare(entName(h, b), "de");
    });
    const name = (k) => (FACES.find((f) => f[0] === k) || [, , "–"])[2];
    const row = (e) => {
      const g = guessFace(h, e), cur = F[e] || "";
      return `<div class="srow"><span class="lbl">${esc(entName(h, e))}<small class="st">${esc((m.eidArea.get(e) || {}).name || "")}</small></span>
        <select class="inp" data-shade-face="${esc(e)}"><option value="">${g ? `Automatisch (${esc(name(g))})` : "Automatisch (unbekannt)"}</option>
        ${FACES.map(([k, , n]) => `<option value="${k}" ${cur === k ? "selected" : ""}>${n}</option>`).join("")}
        <option value="-" ${cur === "-" ? "selected" : ""}>Nicht beschatten</option></select></div>`;
    };
    return `<div class="set glass"><h2>${icon("mdi:sun-angle-outline")}Beschattung</h2>
      <p class="hint">Auf der Seite Beschattung, im Kopf und im Bildschirmschoner erscheinen Hinweise wie „Morgen 30 °C, Südrollos rechtzeitig schließen“. Grundlage sind die Wettervorhersage${wid ? ` (${esc(wid)})` : ""}, der Sonnenstand am Standort aus Home Assistant und die Ausrichtung der Fenster. Geschaltet wird nur auf Tippen, mit Rückfrage.</p>
      ${loc ? "" : '<p class="hint warn">Kein Standort in Home Assistant hinterlegt (Einstellungen → System → Allgemein). Ohne ihn gibt es nur allgemeine Hinweise.</p>'}
      <div class="srow"><span class="lbl">Hinweise zur Beschattung</span><label class="tgl"><input type="checkbox" data-set="shading.enabled" data-bool="1" ${S.enabled !== false ? "checked" : ""}><span></span></label></div>
      <div class="srow"><span class="lbl">Heißer Tag ab<small>°C laut Vorhersage, bei Sonne oder leichter Bewölkung</small></span><input class="inp s" type="number" min="18" max="40" data-set="shading.hot" data-num="1" value="${esc(String(S.hot ?? 26))}"></div>
      <div class="fl-title">Ausrichtung der Fenster</div>
      <p class="hint">In welche Himmelsrichtung schaut das Fenster? „Automatisch“ liest die Richtung aus dem Namen (z. B. „Rollo Süd“).</p>
      ${covers.length ? covers.map(row).join("") : '<p class="hint">Keine Rollos gefunden.</p>'}
    </div>`;
  }

  _setBell(D) {
    const h = this._hass, B = D.doorbell;
    const ids = Object.keys(h.states).sort();
    const opt = (e) => `<option value="${esc(e)}">${esc(h.states[e].attributes.friendly_name || "")}</option>`;
    const saved = this._layout;
    this._layout = { ...this._layout, doorbell: { ...B, entity: "", camera: "" } };
    const autoBell = this._bellEntity(), autoCam = this._bellCamera();
    this._layout = saved; this._bellAuto = undefined;
    return `<datalist id="dl-bell">${ids.filter((e) => e.startsWith("event.") || e.startsWith("binary_sensor.")).map(opt).join("")}</datalist>
      <datalist id="dl-cam">${ids.filter((e) => e.startsWith("camera.")).map(opt).join("")}</datalist>
      <datalist id="dl-lock">${ids.filter((e) => /^(lock|switch|button|input_button|script|input_boolean)\./.test(e)).map(opt).join("")}</datalist>
      <div class="set glass"><h2>${icon("mdi:doorbell-video")}Klingel</h2>
      <p class="hint">Klingelt es, legt sich das Kamerabild über die gerade offene Seite der Haus Visualisierung – auf jedem Gerät, auf dem das Panel offen ist (z. B. Wandtablet). Mit „Live“, „Kameras öffnen“, optional „Tür öffnen“ und automatischem Schließen.</p>
      <div class="srow"><span class="lbl">Bei Klingeln Kamera einblenden</span><label class="tgl"><input type="checkbox" data-set="doorbell.enabled" data-bool="1" ${B.enabled ? "checked" : ""}><span></span></label></div>
      <div class="srow"><span class="lbl">Klingel<small>Ereignis- oder Binär-Entität; leer = automatisch${autoBell ? `: ${esc(autoBell)}` : " (nichts gefunden)"}</small></span><input class="inp w" list="dl-bell" data-set="doorbell.entity" value="${esc(B.entity)}" placeholder="${esc(autoBell || "event.…_doorbell")}"></div>
      <div class="srow"><span class="lbl">Kamera<small>leer = Kamera am selben Gerät${autoCam ? `: ${esc(autoCam)}` : ""}</small></span><input class="inp w" list="dl-cam" data-set="doorbell.camera" value="${esc(B.camera)}" placeholder="${esc(autoCam || "camera.…")}"></div>
      <div class="srow"><span class="lbl">Standbild bei jedem Klingeln merken<small>für die Zeitleiste „Was war los?“ auf der Seite Sicherheit; Bilder bleiben 7 Tage</small></span><label class="tgl"><input type="checkbox" data-set="doorbell.snapshots" data-bool="1" ${B.snapshots !== false ? "checked" : ""}><span></span></label></div>
      <div class="srow"><span class="lbl">Türöffner für „Tür öffnen“<small>optional; Schloss, Schalter (z. B. KNX-Türöffner), Taste oder Skript; muss zweimal getippt werden</small></span><input class="inp w" list="dl-lock" data-set="doorbell.lock" value="${esc(B.lock)}" placeholder="kein Türöffner"></div>
      
      ${B.lock && /^(switch|input_boolean)\./.test(B.lock) ? `<div class="srow"><span class="lbl">Impuls<small>Sekunden, nach denen der Schalter wieder ausgeschaltet wird; 0 = nur einschalten (z. B. bei Treppenhausfunktion)</small></span><input class="inp s" type="number" min="0" max="30" data-set="doorbell.pulse" data-num="1" value="${B.pulse ?? 2}"></div>` : ""}
      <div class="srow"><span class="lbl">Automatisch schließen nach<small>Sekunden; nach „Live“ oder „Tür öffnen“ bleibt es offen</small></span><input class="inp s" type="number" min="10" max="600" data-set="doorbell.timeout" data-num="1" value="${B.timeout}"></div>
      <div class="srow"><button class="pbtn" data-act="s-bell-test">${icon("mdi:bell-ring-outline")}Overlay testen</button><span class="lbl"><small>nutzt auch noch nicht gespeicherte Angaben; „Tür öffnen“ löst im Test wirklich aus</small></span></div>
    </div>`;
  }

  /** Stand des Foto-Albums für die Einstellungen (einmal je Öffnen geholt, „Jetzt laden“ aktualisiert). */
  _fotoStatusText() {
    const st = this._fotoStatus;
    if (!st && !this._fotoLoading && this._hass.callWS) {
      this._fotoLoading = true;
      this._hass.callWS({ type: `${DOMAIN}/fotos` }).then((r) => { this._fotoStatus = r; }).catch(() => { this._fotoStatus = { count: 0, updated: 0, error: "Stand nicht abrufbar" }; })
        .finally(() => { this._fotoLoading = false; if (this._view === "einstellungen") { this._dirty = true; this._flush(); } });
    }
    if (!st) return "Lade …";
    if (st.busy) return "Wird gerade geladen …";
    if (st.error) return esc(st.error);
    if (!st.updated) return "Noch nicht geladen – erst speichern, dann „Jetzt laden“";
    const when = new Date(st.updated * 1000).toLocaleString("de-DE", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
    return `${st.count} ${st.count === 1 ? "Foto" : "Fotos"} · zuletzt geladen ${when}`;
  }

  _setPush(D) {
    const P = D.push, info = this._pushInfo;
    if (!info && !this._pushLoading && this._hass.callWS) {
      this._pushLoading = true;
      this._hass.callWS({ type: `${DOMAIN}/push_info` }).then((r) => { this._pushInfo = r; }).catch(() => { this._pushInfo = { services: [], targets: [], active: [], persons: [], extra: [] }; })
        .finally(() => { this._pushLoading = false; if (this._view === "einstellungen") { this._dirty = true; this._flush(); } });
    }
    const tg = (key, label, hint) => `<div class="srow"><span class="lbl">${label}${hint ? `<small>${hint}</small>` : ""}</span><label class="tgl"><input type="checkbox" data-set="${key}" data-bool="1" ${key.split(".").reduce((o, k) => o && o[k], D) ? "checked" : ""}><span></span></label></div>`;
    const services = info ? info.services.filter((x) => !["send_message", "persistent_notification"].includes(x)) : [];
    return `<div class="set glass"><h2>${icon("mdi:cellphone-message")}Push-Benachrichtigungen</h2>
      <p class="hint">Home Assistant prüft die Warnungen im Hintergrund – auch wenn kein Panel offen ist – und schickt neue Warnungen, Alarme und Hinweise über die Companion-App aufs Handy. Ein Tipp auf die Meldung öffnet die passende Seite. Wer welche Meldungen bekommt, stellst du je Person ein; in ihrer Ruhezeit kommen Warnungen und Hinweise lautlos, Alarme immer laut. Nicht quittierte Alarme eskalieren an alle. Nach einem Neustart von Home Assistant werden bereits bestehende Warnungen still übernommen; Alarme kommen trotzdem.</p>
      ${tg("push.enabled", "Push-Benachrichtigungen senden")}
      <div class="fl-title">Stufen für alle</div>
      ${tg("push.levels.alarm", "Alarme", "z. B. Rauch- oder Wassermelder")}
      ${tg("push.critical", "Alarme als kritische Meldung", "laut, auch bei „Nicht stören“ (iOS: kritische Hinweise erlauben; Android: Kanal „alarm_stream“)")}
      ${tg("push.levels.warn", "Warnungen", "z. B. Fenster offen, Schloss entriegelt")}
      ${tg("push.levels.info", "Hinweise", "leise Meldung ohne Ton")}
      <div class="fl-title">Verhalten</div>
      <div class="srow"><span class="lbl">Wenn eine Warnung behoben ist<small>gilt für Warnungen, die gemeldet wurden</small></span>
        <select class="inp" data-set="push.resolved">${[["clear", "Meldung vom Handy entfernen"], ["notify", "Entwarnung senden"], ["none", "nichts tun"]].map(([k, t]) => `<option value="${k}" ${P.resolved === k ? "selected" : ""}>${t}</option>`).join("")}</select></div>
      
      <div class="srow"><span class="lbl">Sperrzeit<small>Minuten, bevor dieselbe Warnung erneut gemeldet wird (Alarme immer)</small></span><input class="inp s" type="number" min="0" max="1440" data-set="push.cooldown" data-num="1" value="${P.cooldown}"></div>
      ${tg("push.persistent", "Zusätzlich als Benachrichtigung in Home Assistant", "erscheint unter der Glocke in der Seitenleiste und verschwindet, wenn behoben")}
      <div class="fl-title">Personen</div>
      ${info && !services.length ? '<p class="hint">Keine notify-Dienste gefunden – ist die Companion-App eingerichtet?</p>' : ""}
      ${pushPersonsHTML(this, D, info, services)}
      <div class="srow"><button class="pbtn" data-act="s-push-test">${icon("mdi:send")}Testmeldung senden</button>
        <span class="lbl"><small>${info ? (info.active.length ? `Im Hintergrund aktiv: ${info.active.map((a) => esc(a.title)).join(", ")}` : "Im Hintergrund ist gerade keine Warnung aktiv.") : ""} Einstellungen erst speichern, dann testen.</small></span></div>
    </div>`;
  }

  _setMode(D) {
    const H = D.house_mode, h = this._hass;
    const panels = Object.keys(h.states).filter((e) => e.startsWith("alarm_control_panel."));
    const M = (ALARMS && ALARMS.mode) || {};
    const acts = [["none", "nicht ändern"], ["disarm", "unscharf"], ["arm_home", "scharf · zuhause"], ["arm_night", "scharf · Nacht"], ["arm_away", "scharf · abwesend"], ["arm_vacation", "scharf · Urlaub"]];
    const tg = (path, on) => `<label class="tgl"><input type="checkbox" data-set="${path}" data-bool="1" ${on ? "checked" : ""}><span></span></label>`;
    return `<div class="set glass"><h2>${icon("mdi:home-switch-outline")}Hausmodus</h2>
      <p class="hint">Zuhause, Nacht, Abwesend oder Urlaub. Umschalten im Alarmmanager, über <code>select.hausmodus</code> oder automatisch. Warnregeln lassen sich auf einzelne Modi beschränken.</p>
      <div class="srow"><span class="lbl">Hausmodus verwenden<small>aus = immer „Zuhause“, alle Regeln gelten</small></span>${tg("house_mode.enabled", H.enabled !== false)}</div>
      <div class="fl-title">Automatik</div>
      <div class="srow"><span class="lbl">Abwesend, wenn alle Personen weg sind<small>Zurück auf „Zuhause“, sobald jemand heimkommt (Personen-Entitäten)</small></span>${tg("house_mode.auto_away", H.auto_away)}</div>
      <div class="srow"><span class="lbl">Verzögerung bis Abwesend<small>Minuten – verhindert Umschalten bei kurzen Wegen</small></span><input class="inp s" type="number" min="0" max="240" data-set="house_mode.away_delay" data-num="1" value="${H.away_delay}"></div>
      <div class="srow"><span class="lbl">Nacht nach Uhrzeit<small>nur aus „Zuhause“; morgens zurück auf „Zuhause“</small></span>
        <input class="inp s" type="time" data-set="house_mode.night_start" value="${esc(H.night_start)}"><span class="rl">bis</span><input class="inp s" type="time" data-set="house_mode.night_end" value="${esc(H.night_end)}">${tg("house_mode.auto_night", H.auto_night)}</div>
      <div class="fl-title">Alarmanlage</div>
      <div class="srow"><span class="lbl">Alarmanlage<small>leer = automatisch (Alarmo)${M.panel ? ` – erkannt: ${esc(M.panel)}` : panels.length ? "" : " – keine gefunden"}</small></span>
        <input class="inp" list="dl-panels" data-set="house_mode.alarmo" value="${esc(H.alarmo)}" placeholder="alarm_control_panel.alarmo"><datalist id="dl-panels">${panels.map((e) => `<option value="${esc(e)}">`).join("")}</datalist></div>
      <div class="srow"><span class="lbl">Hausmodus und Alarmanlage koppeln<small>beide Richtungen: Modus schaltet die Anlage, Schalten an der Anlage ändert den Modus</small></span>${tg("house_mode.alarmo_sync", H.alarmo_sync)}</div>
      ${HOUSE_MODES.map(([k, t, i]) => `<div class="srow"><span class="lbl">${icon(i)} ${t}</span><select class="inp" data-set="house_mode.arm.${k}">${acts.map(([a, at]) => `<option value="${a}" ${H.arm[k] === a ? "selected" : ""}>${at}</option>`).join("")}</select></div>`).join("")}
    </div>`;
  }

  _setActions(D) {
    useCss(STIL);
    const E = D.escalation, h = this._hass, ids = Object.keys(h.states);
    const opt = (e) => `<option value="${esc(e)}">${esc(entName(h, e))}</option>`;
    const dl = (id, re) => `<datalist id="${id}">${ids.filter((e) => re.test(e)).map(opt).join("")}</datalist>`;
    const types = [["knx", "KNX-Telegramm"], ["switch", "Schalter / Licht"], ["siren", "Sirene"], ["tts", "Durchsage (z. B. Sonos)"], ["script", "Skript"]];
    const whens = [["neu", "sofort bei neuer Meldung"], ["eskalation", "bei Eskalation"]];
    const bi = [["contacts", "Fenster oder Tür offen"], ["window_heating", "Fenster beim Heizen"], ["safety", "Melder ausgelöst"], ["alarm_panel", "Alarmanlage ausgelöst"],
      ["presence_away", "Bewegung bei Abwesenheit"], ["locks", "Schloss entriegelt"], ["garage", "Garagentor offen"], ["battery", "Batterien kritisch"], ["offline", "Geräte nicht erreichbar"], ["mold", "Schimmelrisiko"], ["appliances", "Haushaltsgerät fertig"], ["weather", "Wetterwarnung"], ["water_flow", "Dauerfluss nachts"], ["lueftung", "Lüftung: Störung, Filter"], ["luft", "Luftqualität"], ["kameras", "Kameras: offline, Festplatte"],
      ["fridge", "Kühlgerät zu warm"], ["frost", "Frostgefahr"], ["heat", "Hitze im Raum"], ["post", "Post ist da"], ["grundlast", "Grundlast gestiegen"], ["pv_ertrag", "PV-Ertrag zu niedrig"], ["heizanalyse", "Heizungs-Empfehlung"], ["kamin", "Kamin lohnt sich"], ["sauger", "Saugroboter"], ["standort", "Standort veraltet"], ["wallbox", "Wallbox: Ladeplan, fertig"]];
    const scopes = [["alarm", "alle Alarme"], ["warn", "Alarme und Warnungen"], ["all", "alle Meldungen"], ...bi.map(([k, t]) => [`b:${k}`, `Regel: ${t}`]),
      ...D.alerts.rules.map((r, i) => [`r:${i}`, `Eigene Regel: ${r.title || r.entity || i + 1}`])];
    const sel = (path, opts, cur, cls = "") => `<select class="inp ${cls}" data-set="${path}">${opts.map(([k, t]) => `<option value="${esc(k)}" ${cur === k ? "selected" : ""}>${esc(t)}</option>`).join("")}</select>`;
    const allM = HOUSE_MODES.map((x) => x[0]);
    const mchips = (path, cur) => modeChips(path, cur, "nur in diesen Hausmodi");
    const tg = (path, on, label) => `<label class="actg"><span class="tgl"><input type="checkbox" data-set="${path}" data-bool="1" ${on ? "checked" : ""}><span></span></span><small>${label}</small></label>`;
    const fields = (a, i) => {
      const p = `alarm_actions.${i}`;
      switch (a.type) {
        case "knx": return `<input class="inp s" data-set="${p}.address" value="${esc(a.address || "")}" placeholder="1/7/0" title="Gruppenadresse">
          <span class="rl">Wert</span><input class="inp xs" type="number" min="0" max="255" data-set="${p}.payload" data-num="1" value="${a.payload ?? 1}">
          <span class="rl">zurück</span><input class="inp xs" type="number" min="0" max="255" data-set="${p}.reset_payload" data-num="1" value="${a.reset_payload ?? 0}">
          ${tg(`${p}.reset`, a.reset !== false, "beim Quittieren zurücksetzen")}`;
        case "switch": return `<input class="inp" style="flex:1 1 220px" list="dl-act-sw" data-set="${p}.entity" value="${esc(a.entity || "")}" placeholder="switch.blitzleuchte">${tg(`${p}.reset`, a.reset !== false, "beim Quittieren aus")}`;
        case "siren": return `<input class="inp" style="flex:1 1 220px" list="dl-act-siren" data-set="${p}.entity" value="${esc(a.entity || "")}" placeholder="siren.aussen">${tg(`${p}.reset`, a.reset !== false, "beim Quittieren aus")}`;
        case "tts": return `<input class="inp" style="flex:1 1 180px" list="dl-act-mp" data-set="${p}.entity" value="${esc(a.entity || "")}" placeholder="media_player.kueche" title="Lautsprecher">
          <input class="inp" style="flex:1 1 180px" list="dl-act-tts" data-set="${p}.tts" value="${esc(a.tts || "")}" placeholder="tts.google_translate_de_de" title="Sprachausgabe">
          <input class="inp" style="flex:2 1 240px" data-set="${p}.message" value="${esc(a.message || "{titel}")}" placeholder="Achtung: {titel}" title="Text – Platzhalter {titel}, {stufe}, {detail}, {modus}">
          <span class="rl">Lautstärke</span><input class="inp xs" type="number" min="0" max="100" data-set="${p}.volume" data-num="1" value="${a.volume ?? 40}"><span class="rl">%</span>`;
        case "script": return `<input class="inp" style="flex:1 1 220px" list="dl-act-script" data-set="${p}.entity" value="${esc(a.entity || "")}" placeholder="script.alarm"><span class="rl">bekommt titel, stufe, detail, key, modus</span>`;
        default: return "";
      }
    };
    const acts = D.alarm_actions.map((a, i) => `<div class="actcard sitem${a.enabled === false ? " off" : ""}" data-sort-id="${i}">
      <div class="actrow">${D.alarm_actions.length > 1 ? dragHandle("Aktion verschieben") : ""}<label class="tgl" title="aktiv"><input type="checkbox" data-set="alarm_actions.${i}.enabled" data-bool="1" ${a.enabled !== false ? "checked" : ""}><span></span></label>
        <input class="inp" style="flex:1 1 160px" data-set="alarm_actions.${i}.name" value="${esc(a.name || "")}" placeholder="Name, z. B. KNX Sammelalarm">
        ${sel(`alarm_actions.${i}.type`, types, a.type)}${sel(`alarm_actions.${i}.when`, whens, a.when || "neu")}${sel(`alarm_actions.${i}.scope`, scopes, a.scope || "alarm", "wide")}
        ${mchips(`alarm_actions.${i}.modes`, a.modes && a.modes.length ? a.modes : allM)}
        <button class="pbtn sm" data-act="s-act-test" data-i="${i}" title="Probehalber ausführen">${icon("mdi:play-outline")}Test</button>
        <button class="sbtn danger" data-act="s-act-del" data-i="${i}" aria-label="Löschen" title="Löschen">${icon("mdi:delete-outline")}</button></div>
      <div class="actrow sub">${fields(a, i)}</div></div>`).join("");
    const tpl = [["knx", "KNX-Sammelalarm"], ["siren", "Sirene bei Eskalation"], ["tts", "Sonos-Durchsage"], ["flash", "Blitzleuchte bei Abwesenheit"], ["script", "Skript"]];
    return `<div class="set glass"><h2>${icon("mdi:bullhorn-outline")}Eskalation und Aktionen</h2>
      <p class="hint">Aktionen laufen, wenn eine passende Meldung auftritt oder eskaliert – z. B. ein KNX-Telegramm auf eine Sammelalarm-Adresse, eine Sirene oder eine Durchsage über Sonos. Schaltende Aktionen werden zurückgesetzt, sobald alle auslösenden Meldungen quittiert, stumm oder behoben sind.</p>
      <div class="fl-title">Eskalation</div>
      <div class="srow"><span class="lbl">Eskalieren, wenn nicht quittiert<small>Meldung ist nach der Zeit noch „neu“ (nicht quittiert, nicht stumm)</small></span><label class="tgl"><input type="checkbox" data-set="escalation.enabled" data-bool="1" ${E.enabled !== false ? "checked" : ""}><span></span></label></div>
      <div class="srow"><span class="lbl">Nach<small>Minuten</small></span><input class="inp s" type="number" min="1" max="240" data-set="escalation.minutes" data-num="1" value="${E.minutes}"></div>
      <div class="srow"><span class="lbl">Für Stufen</span><span class="lvchips">${[["alarm", "Alarm"], ["warn", "Warnung"], ["info", "Hinweis"]].map(([k, t]) => `<button class="altab sm${(E.levels || []).includes(k) ? " on" : ""}" data-act="s-esc-level" data-lvl="${k}"><span>${t}</span></button>`).join("")}</span></div>
      <div class="srow"><span class="lbl">Erneut als kritische Push-Meldung<small>„Nicht quittiert: …“ an alle Empfänger, laut auch bei „Nicht stören“</small></span><label class="tgl"><input type="checkbox" data-set="escalation.push_critical" data-bool="1" ${E.push_critical !== false ? "checked" : ""}><span></span></label></div>
      <div class="fl-title">Aktionen</div>
      ${acts ? modeLegend("Aktion läuft nur in den markierten Hausmodi") : ""}
      ${acts ? `<div class="sortl" data-sort="actions">${acts}</div>` : '<p class="hint">Noch keine Aktionen. Vorlagen unten – danach Gruppenadresse bzw. Entität eintragen und mit „Test“ prüfen.</p>'}
      <div class="srow"><button class="pbtn" data-act="s-act-add">${icon("mdi:plus")}Aktion hinzufügen</button>
        <span class="lbl" style="flex:0 0 auto;min-width:0"><small>Vorlagen:</small></span>
        ${tpl.map(([k, t]) => `<button class="pbtn sm" data-act="s-act-tpl" data-tpl="${k}">${t}</button>`).join("")}</div>
      <p class="hint" style="margin-top:8px">„Test“ führt die Aktion sofort aus – auch ungespeichert – und setzt schaltende Aktionen nach 3 Sekunden zurück. KNX-Telegramme brauchen die KNX-Integration (Dienst <code>knx.send</code>).</p>
      ${dl("dl-act-sw", /^(switch|light|input_boolean|fan)\./)}${dl("dl-act-siren", /^(siren|switch)\./)}${dl("dl-act-mp", /^media_player\./)}${dl("dl-act-tts", /^tts\./)}${dl("dl-act-script", /^script\./)}
    </div>`;
  }

  /** Zeile einer festen Warnregel: Hausmodi, erkannte Sensoren, an/aus (ohne Schalter, wenn die Funktion selbst ihn hat). */
  _ruleRow(D, k, label, level, noToggle) {
    const A = D.alerts, B = A.builtin || {}, h = this._hass, m = this._model, allM = HOUSE_MODES.map((x) => x[0]);
    const det = m && k in SENS_RULES ? detectedSensors(h, m, D) : {}, open = (this._sensOpen || new Set()).has(k);
    const cur = A.modes && A.modes[k] && A.modes[k].length ? A.modes[k] : BUILTIN_MODES[k] || allM;
    return `<div class="srow"><span class="lbl">${label}<small>${level}</small></span>${modeChips(`alerts.modes.${k}`, cur, "gilt in diesen Hausmodi")}${m ? sensorBtnHTML(h, det, D, k, open) : ""}${noToggle ? "" : `<label class="tgl"><input type="checkbox" data-set="alerts.builtin.${k}" data-bool="1" ${B[k] ? "checked" : ""}><span></span></label>`}</div>${m && open && k in SENS_RULES ? sensorListHTML(h, m, det, D, k) : ""}`;
  }

  /** Code der Alarmanlage (eigener Knopf) – steht bei der PIN. */
  _alarmCodeRow() {
    const M = (ALARMS && ALARMS.mode) || {};
    return `<div class="srow"><span class="lbl">Code der Alarmanlage ${instant("eigener Knopf")}<small>${M.code ? "gespeichert ✓ – " : ""}„Code setzen“ speichert sofort, nicht über die Leiste unten; nur nötig, wenn Alarmo zum Scharf-/Unscharfschalten einen Code verlangt; bleibt in Home Assistant und wird nicht an Browser geschickt</small></span>
        <input class="inp s" type="password" autocomplete="off" id="hv-code" placeholder="${M.code ? "••••" : "Code"}"><button class="pbtn sm" data-act="s-code-save">${icon("mdi:lock-check-outline")}Code setzen</button></div>`;
  }

  _setAlerts(D) {
    const A = D.alerts;
    const B = A.builtin;
    const h = this._hass, m = this._model, det = m ? detectedSensors(h, m, D) : {}, sOpen = this._sensOpen || new Set();
    // Wetter, Haushaltsgeräte, Wartung und Dauerfluss stehen bei ihrer Funktion (Haustechnik)
    const bi = BUILTIN_RULES.filter(([k]) => !RULE_ELSEWHERE.includes(k) && !RULE_ENERGY.includes(k) && !RULE_ORT.includes(k));
    const allM = HOUSE_MODES.map((x) => x[0]);
    const mchips = (path, cur) => modeChips(path, cur, "gilt in diesen Hausmodi");
    const ops = [["on", "ist an / offen"], ["off", "ist aus / zu"], ["gt", "größer als"], ["lt", "kleiner als"], ["eq", "ist gleich"], ["ne", "ist nicht"], ["unavailable", "nicht erreichbar"]];
    const lv = [["info", "Hinweis"], ["warn", "Warnung"], ["alarm", "Alarm"]];
    const sel = (path, opts, cur) => `<select class="inp" data-set="${path}">${opts.map(([k, t]) => `<option value="${k}" ${cur === k ? "selected" : ""}>${t}</option>`).join("")}</select>`;
    const rules = A.rules.map((r, i) => `<div class="rule">
        <label class="tgl" title="aktiv"><input type="checkbox" data-set="alerts.rules.${i}.enabled" data-bool="1" ${r.enabled !== false ? "checked" : ""}><span></span></label>
        <input class="inp" style="flex:1 1 180px" data-set="alerts.rules.${i}.title" value="${esc(r.title)}" placeholder="Titel, z. B. Kamin sehr heiß">
        <input class="inp" style="flex:1 1 220px" list="dl-all" data-set="alerts.rules.${i}.entity" value="${esc(r.entity)}" placeholder="Entität">
        ${sel(`alerts.rules.${i}.op`, ops, r.op || "on")}
        ${["gt", "lt", "eq", "ne"].includes(r.op) ? `<input class="inp s" data-set="alerts.rules.${i}.value" value="${esc(r.value)}" placeholder="Wert">` : ""}
        <span class="rl">ab</span><input class="inp s" type="number" min="0" max="1440" data-set="alerts.rules.${i}.minutes" data-num="1" value="${r.minutes || 0}"><span class="rl">min</span>
        ${sel(`alerts.rules.${i}.level`, lv, r.level || "warn")}
        ${mchips(`alerts.rules.${i}.modes`, r.modes && r.modes.length ? r.modes : allM)}
        <button class="sbtn danger" data-act="s-rule-del" data-i="${i}" aria-label="Löschen" title="Löschen">${icon("mdi:delete-outline")}</button></div>`).join("");
    // Grenzwerte stehen direkt unter ihrer Regel
    const nr = (path, min, max, val) => `<input class="inp s" type="number" min="${min}" max="${max}" data-set="${path}" data-num="1" value="${val}">`;
    const row = (label, hint, inputs) => `<div class="srow"><span class="lbl">${label}<small>${hint}</small></span>${inputs}</div>`;
    const after = {
      contacts: row("Fenster und Türen erst melden nach", "Minuten offen; 0 = sofort", nr("alerts.contacts_min", 0, 240, A.contacts_min || 0)),
      battery: row("Batterie kritisch / schwach", "in %; „kritisch“ meldet, „schwach“ zeigt die Batterieliste", nr("battery_critical", 1, 99, D.battery_critical) + nr("battery_low", 1, 99, D.battery_low)),
      mold: row("Schimmelrisiko ab", "% relative Raumfeuchte; Entwarnung 3 Prozentpunkte darunter", nr("alerts.mold_hum", 50, 90, A.mold_hum || 65))
        + row("Schimmelrisiko erst melden nach", "Minuten über der Grenze, damit kurzes Duschen oder Kochen nicht meldet; nicht bei offenem Fenster im Raum", nr("alerts.mold_min", 0, 240, A.mold_min ?? 30)),
      fridge: row("Kühlschrank / Gefriergerät zu warm über", "°C; Gefriergeräte erkennt der Name (Gefrier, Tiefkühl, Truhe)", nr("alerts.fridge_max", 0, 20, A.fridge_max ?? 8) + nr("alerts.freezer_max", -30, 0, A.freezer_max ?? -12)),
      frost: row("Frostgefahr unter", "°C", nr("alerts.frost_min", -10, 10, A.frost_min ?? 3)),
      heat: row("Hitze im Raum über", "°C", nr("alerts.heat_max", 20, 45, A.heat_max ?? 28))
        + row("Temperaturen erst melden nach", "Minuten jenseits der Grenze (Kühlgerät, Frost, Hitze), damit eine kurz offene Kühlschranktür nicht meldet; Entwarnung 1 °C zurück", nr("alerts.temp_min", 0, 240, A.temp_min ?? 30)),
    };
    const tpl = [["akku", "Akku fast leer"], ["speicher", "Speicher kalt"], ["kamin", "Kamin sehr heiß"], ["netz", "Hoher Netzbezug"], ["geraet", "Gerät läuft lange"], ["offline", "Gerät offline"]];
    return `<div class="set glass"><h2>${icon("mdi:bell-cog-outline")}Warnungen</h2>
      <p class="hint">Aktive Warnungen erscheinen in der Karte „Alles in Ordnung“ (Cockpit, Sicherheit), als Glocke in der Kopfzeile und oberhalb der anderen Übersichten. Stufen: <b>Alarm</b> (rot) vor <b>Warnung</b> (orange) vor <b>Hinweis</b> (blau, nicht in der Kopfzeile).</p>
      <div class="fl-title">Feste Regeln</div>
      <p class="hint">Die Symbole je Regel legen fest, in welchen Hausmodi sie gilt. Beispiel: Bewegung ist nur bei Abwesend und Urlaub ein Alarm. Der Knopf mit der Zahl zeigt, wie viele Sensoren die Regel prüft; dort lassen sich erkannte abwählen und weitere ergänzen.</p>
      ${modeLegend("Regel gilt in den markierten Hausmodi")}
      ${bi.map(([k, t, l]) => this._ruleRow(D, k, t, l) + (after[k] || "")).join("")}
      <div class="fl-title">Eigene Regeln</div>
      ${rules ? modeLegend("Regel gilt in den markierten Hausmodi") : ""}
      ${rules || '<p class="hint">Noch keine eigenen Regeln. Beispiele: Speicher oben unter 45 °C, Kamin über 85 °C, Akku unter 15 %, Waschmaschine seit 3 Stunden an.</p>'}
      <div class="srow"><button class="pbtn" data-act="s-rule-add">${icon("mdi:plus")}Regel hinzufügen</button>
        <span class="lbl" style="flex:0 0 auto;min-width:0"><small>Vorlagen:</small></span>
        ${tpl.map(([k, t]) => `<button class="pbtn sm" data-act="s-rule-tpl" data-tpl="${k}">${t}</button>`).join("")}</div>
      <p class="hint" style="margin-top:8px">„ab … min“ zählt ab der letzten Zustandsänderung – ideal für An/Aus und Offen/Zu (z. B. „Gerät seit 120 min an“). Bei Messwerten startet die Zeit mit jedem neuen Wert neu.</p>
    </div>`;
  }

  _settingsTab() {
    // Adresse „einstellungen/<bereich>“ oder „einstellungen/<abschnitt>“ (z. B. „wallbox“) wählt aus, etwa aus einem Lesezeichen
    if (this._view === "einstellungen" && this._arg && this._arg !== this._setTabArg) {
      this._setTabArg = this._arg;
      const t = tabOf(this._arg) || tabOfSec(this, SET_TABS, this._arg);
      if (t) {
        this._setTabSel = t; this._setSecSel = tabOf(this._arg) ? null : this._arg; this._setList = false;
        try { localStorage.setItem("hv-settings-tab", this._setSecSel ? `${t}/${this._setSecSel}` : t); } catch (err) { /* egal */ }
      }
    }
    if (!this._setTabSel) {
      let t = null;
      try { t = (localStorage.getItem("hv-settings-tab") || "").split("/"); } catch (err) { /* egal */ }
      this._setTabSel = tabOf(t && t[0]) || "raeume";
      if (t && t[1] && this._setTabSel === t[0]) this._setSecSel = t[1];
    }
    return this._setTabSel;
  }

  /** Bereiche der Einstellungen für die Suche (design-haus.js) */
  _setTabs() { return SET_TABS; }

  /** Bereich und Abschnitt wählen (Seitenleiste, Einrichtungs-Check); ohne Abschnitt der erste des Bereichs, ausgeklappt ist nur dieser Bereich. */
  _setGo(tab, sk) {
    this._setTabSel = tabOf(tab) || this._setTabSel;
    this._setSecSel = sk || null;
    if (sk) this._setList = false;  // am Handy klappt ein Tipp auf den Bereich nur auf; der Abschnitt öffnet sich erst beim Tipp darauf
    try { localStorage.setItem("hv-settings-tab", sk ? `${this._setTabSel}/${sk}` : this._setTabSel); } catch (err) { /* egal */ }
    this._dirty = true; this._flush();
    const mn = this.shadowRoot.querySelector(".main");
    if (mn) mn.scrollTop = 0;
  }

  /** Speichern-Leiste: in welchen Bereichen Änderungen offen sind. */
  _dirtyWhere() {
    const tabs = SET_TABS.filter(([k]) => this._tabDirty(k)).map(([, t]) => t);
    return tabs.length ? `<small class="where">in ${tabs.map(esc).join(", ")}</small>` : "";
  }

  /** Hat der Bereich ungespeicherte Änderungen? */
  _tabDirty(tab) {
    const D = this._draft, L = this._draftBase || this._layout;
    if (!D || !this._dirtySettings) return false;
    const own = SET_TAB_KEYS[tab] || Object.keys(D).filter((k) => !Object.values(SET_TAB_KEYS).flat().map(topKey).includes(k));
    return own.some((e) => JSON.stringify(tabPart(D, e) ?? null) !== JSON.stringify(tabPart(L, e) ?? null));
  }

  /* Ziehen: das Element wandert live an die neue Stelle und folgt dem Zeiger; beim Loslassen wird die Reihenfolge übernommen. */
  _sortStart(e) {
    useCss(STIL);
    const hd = e.target.closest && e.target.closest("[data-drag]");
    if (!hd || this._view !== "einstellungen" || e.button > 0) return;
    if (e.target.closest("button:not([data-drag]), input, select")) return;
    const item = hd.closest(".sitem"), list = item && item.parentElement;
    if (!list || !list.dataset.sort || sortIds(list).length < 2) return;
    e.preventDefault();
    const S = { item, list, hd, axis: list.dataset.axis || "y", x0: e.clientX, y0: e.clientY, dx: 0, dy: 0, moved: false, before: sortIds(list).join("\n") };
    this._sort = S;
    // Am Fenster lauschen: Beim Umsetzen im DOM geht ein Pointer-Capture verloren
    const pid = e.pointerId;
    const main = this.shadowRoot.querySelector(".main");
    const move = (ev) => {
      if (ev.pointerId !== pid) return;
      if (!S.moved) {
        if (Math.hypot(ev.clientX - S.x0, ev.clientY - S.y0) < 5) return;
        S.moved = true;
        item.classList.add("dragging"); list.classList.add("sorting");
      }
      S.px = ev.clientX; S.py = ev.clientY;
      this._sortPlace(S);
      if (main) {
        const r = main.getBoundingClientRect();
        S.scroll = ev.clientY < r.top + 56 ? -1 : ev.clientY > r.bottom - 56 ? 1 : 0;
        if (S.scroll && !S.scrollT) S.scrollT = setInterval(() => { if (!S.scroll) return; main.scrollTop += S.scroll * 10; this._sortPlace(S); }, 16);
      }
    };
    const up = (ev) => {
      if (ev.pointerId !== pid) return;
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
      window.removeEventListener("pointercancel", up);
      clearInterval(S.scrollT);
      this._sort = null;
      item.classList.remove("dragging"); list.classList.remove("sorting");
      item.style.transform = "";
      const ids = sortIds(list);
      if (S.moved && ids.join("\n") !== S.before) this._applySort(list, ids);
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    window.addEventListener("pointercancel", up);
  }

  _sortPlace(S) {
    useCss(STIL);
    const { item, list, axis } = S;
    if (S.px === undefined) return;
    const sibs = [...list.children].filter((c) => c !== item && c.classList.contains("sitem"));
    let ref = null;
    for (const c of sibs) {
      const r = c.getBoundingClientRect();
      if (axis === "x") {
        // Zeilenweise: erst die Zeile, dann die Position darin
        if (S.py < r.top) { ref = c; break; }
        if (S.py <= r.bottom && S.px < r.left + r.width / 2) { ref = c; break; }
      } else if (S.py < r.top + r.height / 2) { ref = c; break; }
    }
    if (ref !== item.nextElementSibling || (!ref && list.lastElementChild !== item)) {
      if (ref) list.insertBefore(item, ref); else list.appendChild(item);
    }
    // Element folgt dem Zeiger: Abstand zur natürlichen Lage (ohne Verschiebung)
    item.style.transform = "";
    const r = item.getBoundingClientRect();
    if (!S.grab) S.grab = [S.x0 - r.left, S.y0 - r.top];
    const tx = axis === "x" ? S.px - S.grab[0] - r.left : 0, ty = S.py - S.grab[1] - r.top;
    item.style.transform = `translate(${tx}px,${ty}px)`;
  }

  /** Tastatur: Pfeiltasten auf dem Griff verschieben um eine Stelle. */
  _sortKey(e) {
    useCss(STIL);
    const hd = e.target.closest && e.target.closest("[data-drag]");
    if (!hd || !["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(e.key)) return;
    const item = hd.closest(".sitem"), list = item && item.parentElement;
    if (!list || !list.dataset.sort) return;
    e.preventDefault();
    const ids = sortIds(list), i = ids.indexOf(item.dataset.sortId), j = i + (e.key === "ArrowUp" || e.key === "ArrowLeft" ? -1 : 1);
    if (j < 0 || j >= ids.length) return;
    [ids[i], ids[j]] = [ids[j], ids[i]];
    const focus = { sort: list.dataset.sort, key: list.dataset.floor || list.dataset.area || "", pos: j };
    this._applySort(list, ids);
    const nl = [...this.shadowRoot.querySelectorAll(`[data-sort="${focus.sort}"]`)].find((l) => (l.dataset.floor || l.dataset.area || "") === focus.key);
    const it = nl && nl.querySelectorAll(":scope > .sitem")[focus.pos];
    const h2 = it && (it.matches("[data-drag]") ? it : it.querySelector("[data-drag]"));
    if (h2) h2.focus();
  }

  _applySort(list, ids) {
    const D = this._draft;
    if (!D) return;
    switch (list.dataset.sort) {
      case "floors": D.floor_order = [...this.shadowRoot.querySelectorAll('[data-sort="floors"]')].flatMap((l) => sortIds(l)); break;
      case "areas": {
        // Nur die Räume dieser Etage tauschen ihre Plätze in der Gesamtreihenfolge
        const m = buildModel(this._hass, { ...D, hidden_areas: [] });
        const order = m.floors.flatMap((f) => f.areas.map((a) => a.id));
        const mine = new Set(ids);
        let k = 0;
        D.area_order = order.map((id) => (mine.has(id) ? ids[k++] : id));
        break;
      }
      case "pins": D.pins[list.dataset.area] = ids; break;
      case "favorites": D.favorites = ids; break;
      case "tank": D.heating.tank = ids; break;
      case "links": D.links = ids.map((i) => D.links[Number(i)]); break;
      case "actions": D.alarm_actions = ids.map((i) => D.alarm_actions[Number(i)]); break;
      default: return;
    }
    this._rerenderSettings();
  }

  _rerenderSettings() {
    this._dirtySettings = true;
    this._dirty = true;
    this._flush();
  }

  _onChange(e) {
    super._onChange(e);
    const t = e.target;
    if (t.dataset && t.dataset.bkFile && e.type === "change") { systemFile(this, t); return; }
    if (t.dataset && t.dataset.auto) return;  // schon in nachladen.js erledigt
    if (t.dataset && (t.dataset.pushExtra || t.dataset.pushPtarget) && e.type === "change" && pushInput(this, t)) return;
    if (t.dataset && t.dataset.sensTgl && e.type === "change" && this._draft) {
      setSensor(this._draft, t.dataset.sensTgl, t.dataset.eid, t.checked, !!t.dataset.det);
      this._dirtySettings = true;
      this._rerenderSettings();
      return;
    }
    if (t.dataset && t.dataset.msKind && e.type === "change" && this._draft) {
      const S = this._draft.musik = { ...(this._draft.musik || {}) }, P = S.players = { ...(S.players || {}) };
      if (t.value) P[t.dataset.msKind] = t.value; else delete P[t.dataset.msKind];
      this._dirtySettings = true;
      this._rerenderSettings();
      return;
    }
    if (t.dataset && t.dataset.wkFav && e.type === "change" && weckInput(this, t)) {
      this._dirtySettings = true;
      markDirty(this, (k) => this._tabDirty(k));
      return;
    }
    if (t.dataset && t.dataset.lsKind && e.type === "change" && this._draft) {
      const S = this._draft.listen = { ...(this._draft.listen || {}) }, M = S.lists = { ...(S.lists || {}) };
      if (t.value) M[t.dataset.lsKind] = t.value; else delete M[t.dataset.lsKind];
      this._dirtySettings = true;
      this._rerenderSettings();
      return;
    }
    if (t.dataset && t.dataset.termCal && e.type === "change" && this._draft) {
      const T = this._draft.termine = { ...(this._draft.termine || {}) }, C = T.cals = { ...(T.cals || {}) };
      if (t.value) C[t.dataset.termCal] = t.value; else delete C[t.dataset.termCal];
      this._dirtySettings = true;
      // Farbe und Name gibt es nur bei Termin-Kalendern: Zeile neu aufbauen
      this._rerenderSettings();
      return;
    }
    if (t.dataset && (t.dataset.termColor || t.dataset.termName) && (e.type === "change" || e.type === "input") && this._draft) {
      const color = !!t.dataset.termColor, eid = color ? t.dataset.termColor : t.dataset.termName, key = color ? "colors" : "names";
      const T = this._draft.termine = { ...(this._draft.termine || {}) }, M = T[key] = { ...(T[key] || {}) };
      const v = String(t.value || "").trim();
      if (v) M[eid] = color ? v.toLowerCase() : v.slice(0, 40); else delete M[eid];
      this._dirtySettings = true;
      markDirty(this, (k) => this._tabDirty(k));
      return;
    }
    if (t.dataset && (t.dataset.dispTile || t.dataset.dispEnt || t.dataset.dispDock) && e.type === "change" && this._draft) {
      const redraw = displayInput(this._draft, t, this._layout.displays);
      this._dirtySettings = true;
      if (redraw) { this._rerenderSettings(); return; }
      markDirty(this, (k) => this._tabDirty(k));
      return;
    }
    if (t.dataset && t.dataset.dispName && e.type === "change" && this._draft) displayInput(this._draft, t, this._layout.displays);
    if (t.dataset && t.dataset.dispAssign && e.type === "change" && this._draft) {
      // Zuordnen wirkt sofort: Entwurf (mit allen offenen Änderungen) speichern, dann bekommt das Gerät seine Inhalte
      if (assignDevice(this._draft, t.dataset.dispAssign, t.value)) this._actionExtra("s-save", t);
      return;
    }
    if (t.dataset && t.dataset.wbMode !== undefined && (e.type === "change" || e.type === "input") && this._draft) {
      const W = this._draft.wallbox = { ...(this._draft.wallbox || {}) }, N = W.mode_names = { ...(W.mode_names || {}) };
      const v = String(t.value || "").trim().slice(0, 30);
      if (v) N[t.dataset.wbMode] = v; else delete N[t.dataset.wbMode];
      this._dirtySettings = true;
      markDirty(this, (k) => this._tabDirty(k));
      return;
    }
    if (t.dataset && t.dataset.navm !== undefined && e.type === "change" && this._draft) {
      navSet(this, this._draft, t.dataset.navm, t.value, !!t.dataset.wall);
      this._dirtySettings = true;
      this._rerenderSettings();
      return;
    }
    if (t.dataset && t.dataset.kamsw && e.type === "change" && this._draft) {
      const K = this._draft.kameras = { ...(this._draft.kameras || {}) }, S = K.switches = { ...(K.switches || {}) }, v = t.value.trim();
      if (v) S[t.dataset.kamsw] = v; else delete S[t.dataset.kamsw];
      this._dirtySettings = true;
      this._rerenderSettings();
      return;
    }
    if (t.dataset && t.dataset.kampriv && e.type === "change" && this._draft) {
      const K = this._draft.kameras = { ...(this._draft.kameras || {}) }, l = new Set(K.privacy || []);
      if (t.checked) l.add(t.dataset.kampriv); else l.delete(t.dataset.kampriv);
      K.privacy = [...l];
      this._dirtySettings = true;
      this._rerenderSettings();
      return;
    }
    if (t.dataset && t.dataset.shadeFace && e.type === "change" && this._draft) {
      const S = this._draft.shading = { ...(this._draft.shading || {}) }, F = S.facing = { ...(S.facing || {}) };
      if (t.value) F[t.dataset.shadeFace] = t.value; else delete F[t.dataset.shadeFace];
      this._dirtySettings = true;
      markDirty(this, (k) => this._tabDirty(k));
      return;
    }
    if (!t.dataset || !t.dataset.set || !this._draft) return;
    if (e.type === "input" && (t.dataset.bool || t.tagName === "SELECT")) return;
    let v = t.dataset.bool ? t.checked : t.value;
    if (t.dataset.num) v = t.dataset.num === "null" && v === "" ? null : Number(v);
    if (t.dataset.csv) v = String(v).split(",").map((s) => s.trim()).filter(Boolean);
    const path = t.dataset.set.split(".");
    let o = this._draft;
    for (let i = 0; i < path.length - 1; i++) o = o[path[i]] = o[path[i]] ?? {};
    o[path[path.length - 1]] = v;
    this._dirtySettings = true;
    // Wartung nach Betriebsstunden: neuer Stundenzähler ohne Startstand → aktuellen Zählerstand übernehmen
    if (/^maintenance\.tasks\.\d+\.sensor$/.test(t.dataset.set) && e.type === "change" && o.since_hours == null) {
      const n = parseFloat(this._hass.states[v] ? this._hass.states[v].state : "");
      if (Number.isFinite(n)) o.since_hours = Math.round(n * 100) / 100;
    }
    // Verknüpfung: gewählte HA-Seite füllt leeren Titel und Standard-Symbol
    if (/^links\.\d+\.path$/.test(t.dataset.set) && e.type === "change") {
      const pg = haPages(this._hass).find((x) => x.path === String(v).replace(/\/+$/, ""));
      if (pg) {
        if (!o.title) o.title = pg.title;
        if (pg.icon && (!o.icon || o.icon === "mdi:link")) o.icon = pg.icon;
        this._rerenderSettings(); return;
      }
    }
    if (/^wecken\.rooms\.[^.]+\.(on|light|cover|music|cal|player)$/.test(t.dataset.set) && e.type === "change") { this._rerenderSettings(); return; }
    if ((/^(heating|wallbox)\./.test(t.dataset.set) && e.type === "change" && !/\.manual\./.test(t.dataset.set)) || (/^displays\.\d+\.(saver|start|area)$/.test(t.dataset.set) && e.type === "change") || (/^displays\.\d+\.custom\.\d+\.(icon|tiles\.\d+\.(icon|entity))$/.test(t.dataset.set) && e.type === "change") || /^alerts\.rules\.\d+\.op$/.test(t.dataset.set) || /^alarm_actions\.\d+\.type$/.test(t.dataset.set) || (/^presence_sim\.(tv_light|behind_covers)$/.test(t.dataset.set) && e.type === "change") || (t.dataset.set === "doorbell.lock" && e.type === "change") || (/^maintenance\.tasks\.\d+\.(mode|sensor)$/.test(t.dataset.set) && e.type === "change")) { this._rerenderSettings(); return; }
    markDirty(this, (k) => this._tabDirty(k));
  }
};

export { EinstellungenMixin };
