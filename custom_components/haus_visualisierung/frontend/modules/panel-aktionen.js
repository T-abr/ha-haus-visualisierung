/* Haus Visualisierung – Aktionen des Panels (Klicks auf data-act), vor allem in den Einstellungen, und Navigation.
 * Wird in panel.js mit den anderen Teilen zur Klasse des Panels zusammengesetzt. */

import { dnAction } from "./design-haus.js";
import { DOMAIN } from "./version.js";
import { MODE_NAME, UPD } from "./grundlagen.js";
import { rangeSet } from "./verlauf.js";
import { jahrOeffnen, rbShift } from "./rueckblick.js";
import { ewDay } from "./grundlast.js";
import { haReload } from "./heizanalyse.js";
import { SOLL_KEY } from "./design-seiten.js";
import { zlAction } from "./zeitleiste.js";
import { ALARMS, curMode } from "./warnungen.js";
import { weckAction } from "./aufwachen.js";
import { vkAction } from "./verkehr.js";
import { lpAction } from "./ladeplan.js";
import { sgAction } from "./saugroboter.js";
import { navSheet } from "./navigation.js";
import { modeKind, pinOk } from "./pin.js";
import { battCall, maintCall } from "./wartung.js";
import { autoCreate, autoForm, autoSet, autoVorschlag } from "./automationen.js";
import { gwAction } from "./gewohnheiten.js";
import { kalAction } from "./kalender.js";
import { esAction } from "./essen.js";
import { ideenAction } from "./rezeptideen.js";
import { lsAction, lsClear } from "./listen.js";
import { msAction } from "./musik.js";
import { gpAction } from "./grundriss.js";
import { valveService } from "./wasser.js";
import { postClear } from "./briefkasten.js";
import { anAction } from "./alarmanlage.js";
import { dpAction } from "./design-personen.js";
import { dsAction } from "./durchsage.js";
import { nfAction } from "./design-notfall.js";
import { dtAction } from "./design-tag.js";

const AktionenMixin = (Base) => class extends Base {
  async _actionExtra(act, t) {
    if (act.startsWith("an-") && await anAction(this, act, t)) return;
    if (act.startsWith("ds-")) { dsAction(this, act, t); return; }
    if (act.startsWith("dt-")) { dtAction(this, act, t); return; }
    if (act.startsWith("dn-")) { dnAction(this, act, t); return; }
    switch (act) {
      case "go": navSheet(this.shadowRoot, false); this._go(t.dataset.to); return;
      case "range": {
        // Zeitraum einer Verlaufs-Karte: nur diese Karte neu zeichnen, kein Neuaufbau der Seite
        const card = t.closest("[data-u]"), d = rangeSet(t.dataset.rk, Number(t.dataset.r));
        if (!card) return;
        card.querySelectorAll('[data-act="range"]').forEach((b) => { const on = Number(b.dataset.r) === d; b.classList.toggle("on", on); b.setAttribute("aria-pressed", String(on)); });
        card._hour = null; card._drawn = 0; card._barsAt = 0;
        if (card._hover !== undefined) card._hover = undefined;
        card.querySelectorAll(".trcur,.trtip").forEach((n) => n.classList.remove("on"));
        card._force = true; UPD[card.dataset.u].run(card, this); card._force = false;
        return;
      }
      case "zl-days": case "zl-kind": case "zl-reload": case "zl-img": case "zl-close": zlAction(act, t, this); return;
      case "ha-reload": { const card = t.closest('[data-u="heizanalyse"]'); if (card) haReload(card, this); return; }
      case "ew-day": { const card = t.closest('[data-u="grundlast"]'); if (card) ewDay(card, this, t.dataset.d); return; }
      case "jahr-auf": jahrOeffnen(this); return;
      case "rb-month": { const card = t.closest('[data-u="rback"]'); if (card) rbShift(card, this, Number(t.dataset.d) || 0); return; }
      case "clim-kind": this._ck = t.dataset.k === "h" ? "h" : "t"; try { localStorage.setItem("hv-clim-kind", this._ck); } catch (err) { /* egal */ } this._render(); return;
      case "ptab": {
        // Reiter einer langen Seite am Handy (Energie, Klima)
        this._ptab = { ...(this._ptab || {}), [t.dataset.view]: t.dataset.k };
        this._render();
        this.shadowRoot.querySelector(".main").scrollTop = 0;
        return;
      }
      case "nav": this._go(t.dataset.to); return;
      case "link": navSheet(this.shadowRoot, false); this._openLink(t.dataset.path); return;
      case "nav-raw": this._navigate(t.dataset.path); return;
      case "neu-laden": location.reload(); return;
      case "roof": { if (this._model && this._model.energy) { this._go("energie"); return; } const l = (this._layout.links || [])[0]; if (l && l.path) this._openLink(l.path); return; }
      case "dz-etage": this._dzEtage = t.dataset.v; this._dirty = true; this._schedule(); return;
      case "dz-soll": try { localStorage.setItem(SOLL_KEY, t.dataset.v); } catch (err) { /* privater Modus */ } this._dirty = true; this._schedule(); return;
      case "dp-open": case "dp-close": dpAction(this, act); return;
      case "dh-offline": this._dhOffline = !this._dhOffline; this.shadowRoot.querySelectorAll("[data-u=dhhinweise]").forEach((el) => UPD.dhhinweise.run(el, this)); return;
      case "dz-runter": { const r = this.shadowRoot.querySelector(".dzrest"); if (r) r.scrollIntoView({ behavior: "smooth", block: "start" }); return; }
      case "menu": this.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true })); return;
      case "nf-auf": case "nf-zu": case "nf-etage": case "nf-raum": case "nf-quittieren": case "nf-licht": case "nf-rollos": nfAction(this, act, t); return;
      case "bell-close": case "bell-live": case "bell-protect": case "bell-unlock": this._bellAction(act, t); return;
      case "saver": navSheet(this.shadowRoot, false); this._saverShow(); return;
      case "nav-mehr": navSheet(this.shadowRoot); return;
      case "post-clear": postClear(this, t); return;
      case "vk-map": case "vk-route": case "vk-heim": case "vk-close": case "vk-refresh": vkAction(this, act, t); return;
      case "sg-start": case "sg-pause": case "sg-home": case "sg-raeume": case "sg-close": case "sg-raum": case "sg-pick": case "sg-go": sgAction(this, act, t); return;
      case "wk-auf": case "wk-zu": case "wk-save": case "wk-skip": case "wk-reset": case "wk-wach": case "wk-snooze": weckAction(this, act, t); return;
      case "lp-auf": case "lp-zu": case "lp-save": case "lp-weg": case "lp-akku": case "lp-heiz": lpAction(this, act, t); return;
      case "nav-mehr-zu": navSheet(this.shadowRoot, false); return;
      case "ftab": this._floorTab = t.dataset.floor; this._dirty = true; this._flush(); return;
      case "al-open-page": if (t.dataset.key) this._alSel = t.dataset.key; this._alTab = "leitstelle"; if (this._view === "alarme") this._alRefresh(); else this._go("alarme"); return;
      case "al-sel": this._alSel = t.dataset.key || null; this._alRefresh(); if (this._isNarrow && this._alSel) { const d = this.shadowRoot.querySelector(".aldetail"); if (d && d.scrollIntoView) d.scrollIntoView({ behavior: "smooth", block: "nearest" }); } return;
      case "al-tab": this._alTab = t.dataset.tab; this.shadowRoot.querySelectorAll(".ptitle .altab").forEach((b) => b.classList.toggle("on", b.dataset.tab === this._alTab)); this._alRefresh(); return;
      case "al-lvl": this._alLvl = t.dataset.lvl; this._alRefresh(); return;
      case "al-days": this._alDays = Number(t.dataset.days); this._alRefresh(); return;
      case "al-ack": this._alCall({ key: t.dataset.key, action: "ack" }, "Quittiert"); return;
      case "al-ackall": this._alCall({ key: "", action: "ack_all" }, "Alle Meldungen quittiert"); return;
      case "al-unmute": this._alCall({ key: t.dataset.key, action: "unmute" }, "Stummschaltung aufgehoben"); return;
      case "al-mute": this._alCall(t.dataset.until ? { key: t.dataset.key, action: "mute", until: t.dataset.until } : { key: t.dataset.key, action: "mute", minutes: Number(t.dataset.min) || 60 },
        t.dataset.until === "resolved" ? "Stumm bis behoben" : t.dataset.until === "morning" ? "Stumm bis morgen 7 Uhr" : "1 Stunde stumm"); return;
      case "appl-ack": {
        try { await this._hass.callWS({ type: `${DOMAIN}/appliance_ack`, appliance: t.dataset.id }); this._toast("Quittiert"); } catch (err) { this._toast(`Quittieren fehlgeschlagen: ${err && err.message ? err.message : err}`); }
        return;
      }
      case "kal-shift": case "kal-today": case "kal-day": kalAction(this, act, t); return;
      case "ls-add": case "ls-done": case "ls-undo": case "ls-del": lsAction(this, act, t); return;
      case "es-zu": case "es-woche": case "es-tag": case "es-anders": case "es-weg": case "es-pers": case "es-nimm": case "es-text": case "es-vorschlag":
      case "es-neu": case "es-gericht": case "es-holen": case "es-speichern": case "es-loeschen": case "es-kaufen": case "es-hab": case "es-liste": esAction(this, act, t); return;
      case "es-ri-filter": case "es-ri-andere": case "es-ri-auf": case "es-ri-tagesrezept": case "es-ri-pers": case "es-ri-slot": case "es-ri-tag": case "es-ri-plan": case "es-ri-merken": ideenAction(this, act, t); return;
      case "ls-clear": lsClear(this, t); return;
      case "ms-fav": case "ms-mute": case "ms-power": case "ms-join": case "ms-reload": case "ms-stage": case "ms-target": case "ms-tab":
      case "ms-pause-all": case "ms-all": case "ms-unjoin": case "ms-shuffle": case "ms-repeat": msAction(this, act, t); return;
      case "gp-floor": case "gp-light": case "gp-dev": case "gp-time": case "gp-play": case "gp-span": case "gp-3d": case "gp-alle": case "gp-roof": case "gp-front": case "gp-menu": case "gp-zoom":
        gpAction(this, act, t, this._pressAt); return;
      case "auto-set": autoSet(this, t); return;
      case "auto-form": autoForm(this, t.dataset.open === "1"); return;
      case "auto-create": autoCreate(this); return;
      case "gw-add": case "gw-edit": autoVorschlag(this, act, t); return;
      case "gw-no": case "gw-reset": gwAction(this, act, t); return;
      case "wt-done": case "wt-undo": maintCall(this, t.dataset.task, act === "wt-undo"); return;
      case "batt-done": case "batt-undo": battCall(this, t.dataset.eid, act === "batt-undo"); return;
      case "al-lock": this._call("lock", "lock", { entity_id: t.dataset.eid }); this._toast("Wird verriegelt"); return;
      case "valve-close": { const [d, s] = valveService(t.dataset.eid); this._call(d, s, { entity_id: t.dataset.eid }); this._toast("Hauptventil wird geschlossen"); return; }
      case "hm-set": {
        const md = t.dataset.mode;
        if (!(await pinOk(this, modeKind(curMode(), md), `Hausmodus „${MODE_NAME[md]}“`))) return;
        try {
          const st = await this._hass.callWS({ type: `${DOMAIN}/set_mode`, mode: md });
          if (ALARMS && st) this._onAlarms({ ...ALARMS, mode: st });
          this._toast(`Hausmodus: ${MODE_NAME[md]}`);
        } catch (err) { this._toast(`Umschalten fehlgeschlagen: ${err && err.message ? err.message : err}`); }
        return;
      }
      case "only-on": {
        this._onlyOn = !this._onlyOn;
        t.classList.toggle("on", this._onlyOn);
        const w = this.shadowRoot.querySelector(".lwrap");
        if (w) w.classList.toggle("only-on", this._onlyOn);
        return;
      }
    }
  }
};

export { AktionenMixin };
