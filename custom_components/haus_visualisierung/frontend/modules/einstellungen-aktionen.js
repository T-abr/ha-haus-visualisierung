/* Haus Visualisierung – Aktionen der Einstellungsseite (data-act="s-…"): Listen und Auswahlen im Entwurf ändern, Tests, Speichern.
 * Gehört zu den Teilen, die das Panel erst beim Öffnen der Einstellungen lädt (nachladen.js). */

import { DOMAIN } from "./version.js";
import { BUILTIN_MODES, HOUSE_MODES, withDefaults } from "./grundlagen.js";
import { buildModel } from "./modell.js";
import { simAction } from "./anwesenheit.js";
import { weckSetAction } from "./aufwachen.js";
import { heimAction } from "./heimkommen.js";
import { ortAction } from "./standorte.js";
import { vkAction } from "./verkehr.js";
import { lpSetAction } from "./ladeplan.js";
import { sgAction } from "./saugroboter.js";
import { pushAction } from "./personen.js";
import { defaultAction } from "./standard.js";
import { clientAction } from "./verbunden.js";
import { navDesktopAction } from "./navigation.js";
import { pinSave } from "./pin.js";
import { systemAction } from "./system.js";
import { applList } from "./geraete.js";
import { newTask } from "./wartung.js";
import { esSetAction } from "./essen.js";
import { msLoad } from "./musik.js";
import { detectedSensors, setSensor } from "./alarmsensoren.js";
import { adoptDevice, customAction, displaysForSave, newDisplay, togglePage, testBell, updateDevice, checkFirmware } from "./wanddisplay.js";

const isObj = (v) => v !== null && typeof v === "object" && !Array.isArray(v);
/** Unterschiede Entwurf ↔ Ausgangsstand als Liste von Pfaden; Objekte werden durchlaufen, Listen als Ganzes ersetzt. */
function layoutChanges(base, next, path = [], out = []) {
  for (const k of new Set([...Object.keys(base || {}), ...Object.keys(next || {})])) {
    const a = base ? base[k] : undefined, b = next[k], p = [...path, k];
    if (b === undefined) { if (a !== undefined) out.push({ path: p, delete: true }); continue; }
    if (isObj(a) && isObj(b)) layoutChanges(a, b, p, out);
    else if (JSON.stringify(a) !== JSON.stringify(b)) out.push({ path: p, value: b });
  }
  return out;
}

const EinstAktionenMixin = (Base) => class extends Base {
  async _actionExtra(act, t) {
    if (!act.startsWith("s-")) return super._actionExtra(act, t);
    const D = this._draft;
    switch (act) {
      case "s-bell-test": this._closeBell(); this._showBell(true, this._draft ? this._draft.doorbell : null); return;
      case "s-fotos-refresh": {
        if (this._draft && (this._draft.wallpanel || {}).photos !== (this._layout.wallpanel || {}).photos) { this._toast("Bitte erst speichern"); return; }
        this._fotoStatus = { ...(this._fotoStatus || {}), busy: true, error: "" }; this._rerenderSettings();
        this._hass.callWS({ type: `${DOMAIN}/fotos_refresh` })
          .then(() => this._hass.callWS({ type: `${DOMAIN}/fotos` }))
          .then((r) => { this._fotoStatus = r; this._fotos = null; this._toast(r.error ? "Album nicht lesbar" : `${r.count} Fotos geladen`); })
          .catch((err) => { this._fotoStatus = { count: 0, updated: 0, error: (err && err.message) || "Fehler" }; })
          .finally(() => { if (this._view === "einstellungen") this._rerenderSettings(); });
        return;
      }
      case "s-saver-test": { const prev = this._layout; this._layout = { ...prev, wallpanel: { ...this._wallCfg(), ...((this._draft && this._draft.wallpanel) || {}) }, ...(this._draft && this._draft.termine ? { termine: this._draft.termine } : {}) }; this._saverShow(); this._layout = prev; this._wallActive = Date.now(); return; }
    }
    if (act === "s-pin-save") { await pinSave(this); return; }
    if (act.startsWith("s-bk-") && await systemAction(this, act, t)) return;
    if (act === "s-code-save") {
      const inp = this.shadowRoot.getElementById("hv-code");
      try { await this._hass.callWS({ type: `${DOMAIN}/alarm_code`, code: inp ? inp.value : "" }); this._toast(inp && inp.value ? "Code gespeichert" : "Code gelöscht"); if (inp) inp.value = ""; }
      catch (err) { this._toast(`Speichern fehlgeschlagen: ${err && err.message ? err.message : err}`); }
      return;
    }
    if (act.startsWith("s-sim-") && simAction(this, act, t)) return;
    if (act.startsWith("s-heim-") && heimAction(this, act, t)) return;
    if (act.startsWith("s-ort-") && ortAction(this, act, t)) return;
    if (act.startsWith("s-wk-") && weckSetAction(this, act, t)) return;
    if (act.startsWith("s-es-") && esSetAction(this, act, t)) return;
    if (act.startsWith("s-lp-") && lpSetAction(this, act, t)) return;
    if (act.startsWith("s-vk-") && vkAction(this, act, t)) return;
    if (act.startsWith("s-sg-") && sgAction(this, act, t)) return;
    if ((act === "s-push-plevel" || act === "s-push-topic") && pushAction(this, act, t)) return;
    if (act.startsWith("s-std-") && await defaultAction(this, act)) return;
    if (act.startsWith("s-cl-") && await clientAction(this, act, t)) return;
    if (!D) return super._actionExtra(act, t);
    if (act.startsWith("s-navd-") && navDesktopAction(this, D, act, t.dataset.k)) { this._dirtySettings = true; this._rerenderSettings(); return; }
    const h = this._hass;
    switch (act) {
      case "s-mode-chip": {
        const path = t.dataset.path.split("."), m = t.dataset.m, allM = HOUSE_MODES.map((x) => x[0]);
        let o = D;
        for (let i = 0; i < path.length - 1; i++) o = o[path[i]] = o[path[i]] ?? {};
        const key = path[path.length - 1];
        const cur = o[key] && o[key].length ? o[key] : path[1] === "modes" ? BUILTIN_MODES[key] || allM : allM;
        let next = cur.includes(m) ? cur.filter((x) => x !== m) : [...cur, m];
        if (!next.length) { this._toast("Mindestens ein Hausmodus"); return; }
        next = allM.filter((x) => next.includes(x));
        o[key] = next.length === allM.length && path[1] !== "modes" ? [] : next;
        break;
      }
      case "s-floor-outdoor": {
        const id = t.dataset.floor;
        D.outdoor_floors = D.outdoor_floors.includes(id) ? D.outdoor_floors.filter((x) => x !== id) : [...D.outdoor_floors, id];
        break;
      }
      case "s-area-hide": {
        const id = t.dataset.area;
        D.hidden_areas = D.hidden_areas.includes(id) ? D.hidden_areas.filter((x) => x !== id) : [...D.hidden_areas, id];
        break;
      }
      case "s-area-open": this._openArea = this._openArea === t.dataset.area ? null : t.dataset.area; this._dirty = true; this._flush(); return;
      case "s-pin-add": {
        const inp = this.shadowRoot.querySelector(`[data-pin-input="${CSS.escape(t.dataset.area)}"]`);
        const v = inp && inp.value.trim();
        if (!v) return;
        if (!h.states[v]) { this._toast(`Entität ${v} nicht gefunden`); return; }
        const list = D.pins[t.dataset.area] || [];
        if (!list.includes(v)) D.pins[t.dataset.area] = [...list, v];
        break;
      }
      case "s-pin-del": D.pins[t.dataset.area] = (D.pins[t.dataset.area] || []).filter((e) => e !== t.dataset.eid); break;
      case "s-fav-add": {
        const inp = this.shadowRoot.querySelector("[data-fav-input]");
        const v = inp && inp.value.trim();
        if (!v) return;
        if (!h.states[v]) { this._toast(`Entität ${v} nicht gefunden`); return; }
        if (!D.favorites.includes(v)) D.favorites = [...D.favorites, v];
        break;
      }
      case "s-sens-open": {
        const o = this._sensOpen = new Set(this._sensOpen || []), k = t.dataset.k;
        if (o.has(k)) o.delete(k); else o.add(k);
        this._dirty = true; this._flush();
        return;
      }
      case "s-sens-add": {
        const inp = this.shadowRoot.querySelector(`[data-sens-input="${CSS.escape(t.dataset.k)}"]`);
        const v = inp && inp.value.trim();
        if (!v) return;
        if (!h.states[v]) { this._toast(`Entität ${v} nicht gefunden`); return; }
        // Ein erkannter (vielleicht abgewählter) Sensor wird wieder angewählt statt doppelt ergänzt
        const auto = !!this._model && (detectedSensors(h, this._model, this._draft || this._layout)[t.dataset.k] || []).includes(v);
        setSensor(D, t.dataset.k, v, true, auto);
        break;
      }
      case "s-fav-del": D.favorites = D.favorites.filter((e) => e !== t.dataset.eid); break;
      case "s-tank-del": {
        const cur = (buildModel(h, { ...D, hidden_areas: [] }).tech.heat || { tank: [] }).tank;
        D.heating.tank = cur.filter((e) => e !== t.dataset.eid);
        if (!D.heating.tank.length) { this._toast("Mindestens ein Fühler – sonst automatisch"); D.heating.tank = []; }
        break;
      }
      case "s-tank-add": {
        const inp = this.shadowRoot.querySelector("[data-tank-input]");
        const v = inp && inp.value.trim();
        if (!v) return;
        if (!h.states[v]) { this._toast(`Entität ${v} nicht gefunden`); return; }
        const cur = (buildModel(h, { ...D, hidden_areas: [] }).tech.heat || { tank: [] }).tank;
        if (!cur.includes(v)) D.heating.tank = [...cur, v];
        break;
      }
      case "s-tank-auto": D.heating.tank = []; break;
      case "s-push-test": {
        try {
          const r = await h.callWS({ type: `${DOMAIN}/push_test` });
          this._toast(r.targets.length ? `Testmeldung gesendet an ${r.targets.join(", ")}` : "Kein Empfänger gefunden – Companion-App eingerichtet?");
        } catch (err) { this._toast(`Test fehlgeschlagen: ${err && err.message ? err.message : err}`); }
        return;
      }
      case "s-act-add": D.alarm_actions = [...D.alarm_actions, { id: `a${Date.now().toString(36)}`, name: "", type: "knx", enabled: true, when: "neu", scope: "alarm", modes: [], address: "", payload: 1, reset_payload: 0, reset: true }]; break;
      case "s-act-del": D.alarm_actions = D.alarm_actions.filter((_, i) => i !== Number(t.dataset.i)); break;
      case "s-act-tpl": {
        const id = `a${Date.now().toString(36)}`;
        const T = {
          knx: { name: "KNX Sammelalarm", type: "knx", when: "neu", scope: "alarm", address: "", payload: 1, reset_payload: 0, reset: true },
          siren: { name: "Sirene", type: "siren", when: "eskalation", scope: "alarm", entity: "", reset: true },
          tts: { name: "Durchsage", type: "tts", when: "neu", scope: "alarm", entity: "", tts: Object.keys(h.states).find((e) => e.startsWith("tts.")) || "", message: "Achtung: {titel}", volume: 50 },
          flash: { name: "Blitzleuchte", type: "switch", when: "neu", scope: "alarm", entity: "", reset: true, modes: ["abwesend", "urlaub"] },
          script: { name: "Skript", type: "script", when: "neu", scope: "alarm", entity: "" },
        }[t.dataset.tpl];
        D.alarm_actions = [...D.alarm_actions, { id, enabled: true, modes: [], ...T }];
        break;
      }
      case "s-esc-level": {
        const l = t.dataset.lvl, cur = D.escalation.levels || [];
        D.escalation.levels = ["alarm", "warn", "info"].filter((x) => (x === l ? !cur.includes(x) : cur.includes(x)));
        break;
      }
      case "s-act-test": {
        const a = D.alarm_actions[Number(t.dataset.i)];
        try {
          const r = await this._hass.callWS({ type: `${DOMAIN}/action_test`, action: a });
          this._toast(`Test ausgeführt: ${(r.calls || []).map((c) => `${c.domain}.${c.service}`).join(", ")}`);
        } catch (err) { this._toast(`Test nicht möglich: ${err && err.message ? err.message : err}`); }
        return;
      }
      case "s-rule-add": D.alerts.rules = [...D.alerts.rules, { title: "", entity: "", op: "on", value: "", minutes: 0, level: "warn", enabled: true }]; break;
      case "s-rule-del": D.alerts.rules = D.alerts.rules.filter((_, i) => i !== Number(t.dataset.i)); break;
      case "s-rule-tpl": {
        const H = D.header || {};
        const T = {
          akku: { title: "Akku fast leer", entity: H.battery || "", op: "lt", value: "15", minutes: 0, level: "warn" },
          speicher: { title: "Warmwasser-Speicher kalt", entity: "", op: "lt", value: "45", minutes: 0, level: "info" },
          kamin: { title: "Kamin sehr heiß", entity: "", op: "gt", value: "85", minutes: 0, level: "alarm" },
          netz: { title: "Hoher Netzbezug", entity: H.grid || "", op: "gt", value: "3000", minutes: 0, level: "info" },
          geraet: { title: "Gerät läuft lange", entity: "", op: "on", value: "", minutes: 120, level: "info" },
          offline: { title: "Gerät nicht erreichbar", entity: "", op: "unavailable", value: "", minutes: 10, level: "warn" },
        }[t.dataset.tpl];
        if (T) D.alerts.rules = [...D.alerts.rules, { ...T, enabled: true }];
        break;
      }
      case "s-appl-add": {
        // Vorschlag aus den automatisch erkannten Geräten übernehmen, sonst leere Zeile
        const auto = applList(this._hass, { appliances: { enabled: true } }).filter((a) => a.auto && !D.appliances.items.some((x) => x.power === a.power));
        const a = t.dataset.auto === "1" && auto.length ? auto : [null];
        D.appliances.items = [...D.appliances.items, ...a.map((x) => ({ name: x ? x.name : "", kind: x ? x.kind : "", power: x ? x.power : "", energy: "", status: "", door: "", remaining: "", start_w: 10, stop_w: 5, stop_min: 5 }))];
        break;
      }
      case "s-appl-del": D.appliances.items = D.appliances.items.filter((_, i) => i !== Number(t.dataset.i)); break;
      case "s-wt-add": case "s-wt-tpl": D.maintenance.tasks = [...(D.maintenance.tasks || []), newTask(t.dataset.tpl)]; break;
      case "s-wt-del": D.maintenance.tasks = D.maintenance.tasks.filter((_, i) => i !== Number(t.dataset.i)); break;
      case "s-disp-wiz": { const d = t.closest("details"); if (this._dw && d) this._dw.open = !d.open; return; }
      case "s-disp-add": D.displays = [...(D.displays || []), newDisplay(D.displays)]; break;
      case "s-disp-del": D.displays = D.displays.filter((_, i) => i !== Number(t.dataset.i)); break;
      case "s-disp-cust": customAction(D, t); break;
      case "s-disp-page": { const d = D.displays[Number(t.dataset.i)]; if (d) d.pages = togglePage(d, t.dataset.page); break; }
      case "s-disp-adopt": case "s-disp-ip": adoptDevice(this, t); return;
      case "s-disp-update": updateDevice(this, t); return;
      case "s-disp-fwcheck": checkFirmware(this); return;
      case "s-disp-bell": testBell(this); return;
      case "s-ms-fav-add": D.musik = { ...D.musik, favs: [...((D.musik && D.musik.favs) || []), { n: "", id: "", t: "music" }] }; break;
      case "s-ms-fav-del": D.musik = { ...D.musik, favs: ((D.musik && D.musik.favs) || []).filter((_, i) => i !== Number(t.dataset.i)) }; break;
      case "s-ms-mode": {
        const cur = (D.musik && D.musik.pause_modes) || [], m = t.dataset.m;
        const next = cur.includes(m) ? cur.filter((x) => x !== m) : [...cur, m];
        D.musik = { ...D.musik, pause_modes: HOUSE_MODES.map((x) => x[0]).filter((x) => next.includes(x)) };
        break;
      }
      case "s-link-add": D.links = [...(D.links || []), { title: "", icon: "mdi:link", path: "", embed: true, mode: "theme" }]; break;
      case "s-link-del": D.links = D.links.filter((_, i) => i !== Number(t.dataset.i)); break;
      case "s-tab": this._setGo(t.dataset.tab, t.dataset.sk); return;
      case "s-go": this._setGo(t.dataset.tab, t.dataset.sk); return;
      case "s-back": this._setList = true; this._dirty = true; this._flush(); return;
      case "s-reset": this._draft = null; this._dirtySettings = false; this._dirty = true; this._flush(); return;
      case "s-save": {
        try {
          // Nur Geändertes schicken: Was ein anderes Gerät inzwischen gespeichert hat, bleibt erhalten.
          const changes = layoutChanges(this._draftBase || this._layout, { ...D, displays: displaysForSave(D.displays) });
          const res = changes.length ? await h.callWS({ type: `${DOMAIN}/save`, changes }) : { layout: this._layout };
          this._layout = withDefaults(res.layout);
          this._draft = structuredClone(this._layout);
          this._draftBase = structuredClone(this._layout);
          this._dirtySettings = false;
          this._startCams();
          // Musik: Player-Arten und eigene Favoriten vom Backend neu holen
          if (changes.some((c) => c && Array.isArray(c.path) && c.path[0] === "musik")) msLoad(h, true);
          this._dirty = true;
          this._flush();
          this._toast("Gespeichert");
        } catch (err) {
          this._toast(`Speichern fehlgeschlagen: ${err && err.message ? err.message : err}`);
        }
        return;
      }
      default: return super._actionExtra(act, t);
    }
    this._rerenderSettings();
  }
};

export { EinstAktionenMixin, layoutChanges };
