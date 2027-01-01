/* Haus Visualisierung – Kopfzeile und Seiten (Übersicht, Räume, Licht, Beschattung, Klima, Energie, Sicherheit, Batterien).
 * Wird in panel.js mit den anderen Teilen zur Klasse des Panels zusammengesetzt. */

import { dom, entName, esc, icon, isDense, isOn, num } from "./grundlagen.js";
import { GROUPS } from "./modell.js";
import { etagenHTML, isBigRoom, langCls, p2HTML, ptabsHTML, roomChipHTML, roomRowHTML, roomTileHTML, rowHTML, tileHTML, wrapIf } from "./bausteine.js";
import { focusRooms } from "./aktualisierer.js";
import { alertsCardHTML } from "./warnungen.js";
import { trendCardHTML } from "./verlauf.js";
import { heatCardHTML, wbCardHTML } from "./technik.js";
import { climRooms, climTrendHTML, humRooms } from "./klima.js";
import { ventCardHTML, ventSideHTML } from "./lueftung.js";
import { airCardHTML } from "./luft.js";
import { heatSideHTML } from "./heizung.js";
import { camCardHTML, camCfg } from "./kameras.js";
import { shadeCardHTML, weatherIdOf } from "./wetter.js";
import { fcastCardHTML } from "./prognose.js";
import { terminBtnHTML } from "./termine.js";
import { weckCardHTML } from "./aufwachen.js";
import { postBtnHTML } from "./briefkasten.js";
import { simBtnHTML } from "./anwesenheit.js";
import { anBtnHTML, anCardHTML } from "./alarmanlage.js";
import { applCardHTML } from "./geraete.js";
import { sgCardHTML } from "./saugroboter.js";
import { esCardHTML } from "./essen.js";
import { lsCardHTML, lsHeadHTML } from "./listen.js";
import { dsBtnHTML } from "./durchsage.js";
import { msCardHTML, msHeadHTML } from "./musik.js";
import { vkCardHTML } from "./verkehr.js";
import { enDayHTML, energyFlowHTML, enPriceCard, enTrendHTML } from "./energie.js";
import { waterCardHTML } from "./wasser.js";
import { ewCardHTML } from "./grundlast.js";
import { haCardHTML } from "./heizanalyse.js";
import { rbCard } from "./rueckblick.js";
import { zlCard } from "./zeitleiste.js";
import { headerOf, svJumpsHTML } from "./solar.js";
import { battOpts, maintPartHTML } from "./wartung.js";
import { energyPills, houseHTML, pageEmpty, sectionHTML } from "./hausschnitt.js";
import { activeLinks, findLink } from "./erkennung.js";
import { bellHTML, CLIM_JUMPS, jumpBtnsHTML } from "./navigation.js";
import { planOn, planPageHTML } from "./grundriss.js";

const AnsichtenMixin = (Base) => class extends Base {
  _topbar() {
    const h = this._hass;
    const weather = weatherIdOf(h, this._layout);
    const persons = Object.keys(h.states).filter((e) => e.startsWith("person.")).slice(0, 6);
    const pers = persons.map((e) => {
      const st = h.states[e];
      const pic = st.attributes.entity_picture;
      const initials = (st.attributes.friendly_name || e.slice(7)).split(/\s+/).map((w) => w[0]).join("").slice(0, 2).toUpperCase();
      return `<button class="person" data-u="person" data-eid="${esc(e)}" data-act="more">${pic ? `<img src="${esc(pic)}" alt="">` : esc(initials)}</button>`;
    }).join("");
    return `<div class="top">
      <button class="menu" data-act="menu" title="Menü" aria-label="Menü">${icon("mdi:menu")}</button>
      <div><div class="greet"></div><div class="clock"></div><div class="date"></div></div>
      <span class="sp"></span>
      ${bellHTML(false)}${anBtnHTML(h)}${simBtnHTML(this._layout)}${postBtnHTML(h, this._layout)}${terminBtnHTML(h, this._layout)}${lsHeadHTML(h, this._layout)}${msHeadHTML(h, this._layout)}${dsBtnHTML(h, this._layout)}
      ${weather ? `<button class="weather glass" data-u="weather" data-eid="${esc(weather)}" data-act="more">${icon("mdi:weather-partly-cloudy")}<div><div class="wt"></div><div class="wc"></div></div></button>` : ""}
      ${pers ? `<div class="persons">${pers}</div>` : ""}
    </div>`;
  }

  _topbarDense() {
    const h = this._hass;
    const weather = weatherIdOf(h, this._layout);
    const persons = Object.keys(h.states).filter((e) => e.startsWith("person.")).slice(0, 6);
    const pers = persons.map((e) => {
      const st = h.states[e];
      const pic = st.attributes.entity_picture;
      const initials = (st.attributes.friendly_name || e.slice(7)).split(/\s+/).map((w) => w[0]).join("").slice(0, 2).toUpperCase();
      return `<button class="person" data-u="person" data-eid="${esc(e)}" data-act="more">${pic ? `<img src="${esc(pic)}" alt="">` : esc(initials)}</button>`;
    }).join("");
    const hm = this._layout.house_mode && this._layout.house_mode.enabled !== false
      ? `<button class="hmode" data-u="hmode" data-act="go" data-to="alarme" title="Hausmodus">${icon("mdi:home-account")}<span class="hml"></span></button>` : "";
    const style = this._layout.header_style || "kompakt";
    // Handy, Kopfzeile „Kompakt“: Personen als letztes Feld im Raster der Badges, oben bleiben Glocke, Hausmodus und Wetter
    const persIn = !!this._isNarrow && style === "kompakt";
    const persHTML = pers ? `<div class="persons stack${persons.length > 2 ? " many" : ""}">${pers}</div>` : "";
    const right = `<div class="hright">${bellHTML(false)}${anBtnHTML(h)}${hm}${simBtnHTML(this._layout)}${postBtnHTML(h, this._layout)}${terminBtnHTML(h, this._layout)}${lsHeadHTML(h, this._layout)}${msHeadHTML(h, this._layout)}${this._isNarrow ? "" : dsBtnHTML(h, this._layout)}
      ${weather ? `<button class="weather glass" data-u="weather" data-eid="${esc(weather)}" data-act="more">${icon("mdi:weather-partly-cloudy")}<span class="wt"></span><span class="wf"></span></button>` : ""}
      ${persIn ? "" : persHTML}</div>`;
    const menu = `<button class="menu" data-act="menu" title="Menü" aria-label="Menü">${icon("mdi:menu")}</button>`;
    const clock = `<div class="clockbox"><div class="clock"></div><div class="date"></div></div>`;
    const spec = [["alerts", "alarme"], ["lights", "licht"], ["contacts", "sicherheit"], ["covers", "beschattung"], ["temp", "klima"], ["heat", "klima"], ["batt", "batterien"], ["unav", ""]];
    switch (style) {
      case "kompakt":
        return `<div class="dtop hk">${menu}${clock}<div class="kchips">${spec.map(([k, to]) => `<button class="kchip" data-u="kchip" data-k="${k}" data-act="go" data-to="${to}">${icon("mdi:circle")}<span class="ct"></span></button>`).join("")}${persIn ? persHTML : ""}</div>${right}</div>`;
      case "satz":
        return `<div class="dtop hs">${menu}${clock}<div class="hsatz" data-u="hsatz"><div class="greet"></div><div class="htext"></div></div>
          <div class="chips alerts">${[["alerts", "alarme"], ["batt", "batterien"], ["unav", ""]].map(([k, to]) => `<button class="chip" data-u="chip" data-k="${k}" data-act="go" data-to="${to}"><span class="ic">${icon("mdi:circle")}</span><span class="ct"></span></button>`).join("")}</div>${right}</div>`;
      case "leiste":
        return `<div class="hbar glass">${menu}${clock}<div class="kpis">${spec.map(([k, to]) => `<button class="kpi" data-u="kpi" data-k="${k}" data-act="go" data-to="${to}"><span class="kic">${icon("mdi:circle")}</span><span class="kv"></span><span class="kl"></span></button>`).join("")}</div>${right}</div>`;
      default:
        return `<div class="dtop">${menu}${clock}${this._chips()}${right}</div>`;
    }
  }

  /** Status-Chips. Handy, Darstellung „Komfort“: Auffälliges immer sichtbar, der Rest in einer Zeile zum Wischen */
  _chips() {
    const spec = [["alerts", "alarme"], ["lights", "licht"], ["contacts", "sicherheit"], ["covers", "beschattung"], ["temp", "klima"], ["heat", "klima"], ["batt", "batterien"], ["unav", ""]];
    const chip = ([k, to]) => `<button class="chip" data-u="chip" data-k="${k}" data-act="go" data-to="${to}"><span class="ic">${icon("mdi:circle")}</span><span class="ct"></span></button>`;
    if (this._isNarrow && !isDense(this._layout)) {
      const oben = ["alerts", "contacts", "batt"], teil = (f) => spec.filter(([k]) => oben.includes(k) === f).map(chip).join("");
      return `<div class="chips auf">${teil(true)}</div><div class="chips wisch">${teil(false)}</div>`;
    }
    return `<div class="chips">${spec.map(chip).join("")}</div>`;
  }

  /* ---------- Übersicht: Hausschnitt ---------- */
  /** Gewählter Aufbau der Übersicht; automatisch: Cockpit auf großen Bildschirmen, Aktiv-Fokus auf dem Handy */
  _ovStil() { const o = this._layout.overview_style; return !o || o === "auto" ? (this._isNarrow ? "fokus" : "cockpit") : o; }
  /** Grundriss als Übersicht (beide Darstellungen); ohne markierte Räume die übliche Übersicht */
  _ovPlan() { return this._ovStil() === "grundriss" && planOn(this._layout); }
  _vOverview() {
    const m = this._model, L = this._layout, h = this._hass;
    if (!m.visibleAreas.length) {
      return `${this._topbar()}<div class="glass empty" style="margin-top:20px">${icon("mdi:floor-plan")}
        Noch keine Bereiche gefunden.<br>Lege unter Einstellungen → Bereiche, Etagen & Labels deine Räume an und ordne die Geräte zu – die Haus Visualisierung baut sich dann von selbst auf.</div>`;
    }
    const fav = (L.favorites || []).filter((e) => h.states[e]);
    const ov = this._ovStil();
    if (this._ovPlan()) return `${isDense(L) ? this._topbarDense() : this._topbar()}${alertsCardHTML("slim")}${planPageHTML(this, true)}`;
    if (isDense(L) && ov === "cockpit") return this._ovCockpit(fav);
    if (isDense(L) && ov === "spalten") return this._ovSpalten(fav);
    if (isDense(L) && ov === "fokus") return this._ovFokus(fav);
    if (isDense(L)) {
      const tabs = this._isNarrow ? (this._floorTab && m.floors.some((f) => f.id === this._floorTab) ? this._floorTab : m.floors[0].id) : null;
      return `${this._topbarDense()}${alertsCardHTML("slim")}${fcastCardHTML(h, L)}${weckCardHTML(this)}${applCardHTML(h, L)}${sgCardHTML(h, L)}${esCardHTML(h, L)}${lsCardHTML(h, L)}${msCardHTML(h, L)}${vkCardHTML(h, L)}${houseHTML(m, L, h, { dense: true, tab: tabs })}
        ${fav.length ? `<div class="secttitle">${icon("mdi:star")}Favoriten</div><div class="glass"><div class="rows favrows">${fav.map((e) => rowHTML(h, e, null)).join("")}</div></div>` : ""}`;
    }
    return `${this._topbar()}${this._chips()}
      ${houseHTML(m, L, this._hass)}
      ${fcastCardHTML(h, L)}${weckCardHTML(this)}${applCardHTML(h, L)}${sgCardHTML(h, L)}${esCardHTML(h, L)}${lsCardHTML(h, L)}${msCardHTML(h, L)}${vkCardHTML(h, L)}
      ${fav.length ? `<div class="secttitle">${icon("mdi:star")}Favoriten</div><div class="glass"><div class="tiles">${fav.map((e) => tileHTML(h, e, null)).join("")}</div></div>` : ""}`;
  }

  /* ---------- Raumseite ---------- */
  _vRoom(id) {
    const m = this._model, h = this._hass;
    const a = m.areas.get(id);
    if (!a) return `<div class="empty">${icon("mdi:help-circle-outline")}Bereich „${esc(id)}“ nicht gefunden.<br><br><button class="pbtn" data-act="go" data-to="">Zur Übersicht</button></div>`;
    const floor = m.floors.find((f) => f.areas.includes(a));
    const list = m.visibleAreas;
    const idx = list.indexOf(a);
    const prev = idx > 0 ? list[idx - 1] : null, next = idx >= 0 && idx < list.length - 1 ? list[idx + 1] : null;
    const pic = a.picture ? `<div class="pic" style="background-image:url('${esc(a.picture)}')"></div>` : "";

    const sections = [];
    if (a.pins.length) sections.push(sectionHTML(h, a, "pins", a.pins, "Angeheftet", "mdi:pin"));
    for (const [k] of GROUPS) {
      const eids = a.groups[k];
      if (!eids || !eids.length) continue;
      if (k === "sensor") {
        const rest = eids.filter((e) => e !== a.tempId && e !== a.humId);
        if (!rest.length) continue;
        sections.push(sectionHTML(h, a, k, rest));
      } else if (k === "scene" && this._roomScenesHTML) {
        // Szenen stehen als Knöpfe im Kopf, hier bleiben nur Skripte
        const rest = eids.filter((e) => dom(e) !== "scene");
        if (rest.length) sections.push(sectionHTML(h, a, k, rest, "Skripte", "mdi:script-text-play"));
      } else sections.push(sectionHTML(h, a, k, eids));
    }
    if (a.batteries.length) sections.push(sectionHTML(h, a, "batt", a.batteries, "Batterien", "mdi:battery-heart-variant"));

    return `<div class="hero glass" data-u="hero" data-area="${esc(a.id)}">${pic}
      <div class="hero-top">
        <button class="iconbtn" data-act="go" data-to="" aria-label="Übersicht" title="Übersicht">${icon("mdi:arrow-left")}</button>
        <span class="crumb">${esc(floor ? floor.name : "")}</span><span class="sp"></span>
        ${prev ? `<button class="iconbtn" data-act="go" data-to="raum/${esc(prev.id)}" aria-label="${esc(prev.name)}" title="${esc(prev.name)}">${icon("mdi:chevron-left")}</button>` : ""}
        ${next ? `<button class="iconbtn" data-act="go" data-to="raum/${esc(next.id)}" aria-label="${esc(next.name)}" title="${esc(next.name)}">${icon("mdi:chevron-right")}</button>` : ""}
        ${bellHTML(false)}
      </div>
      <div class="hero-main">
        <div><h1>${icon(a.icon)}${esc(a.name)}</h1>
          <div class="hero-clim"><span class="ht"></span><span class="hh"></span>${a.co2Id || a.vocId ? '<span class="haq" hidden><i></i><span></span></span>' : ""}</div>
          <div class="hero-badges"></div></div>
        <div class="hero-acts">
          ${a.lights.length ? `<button class="pbtn hl" data-act="area-lights" data-area="${esc(a.id)}">${icon("mdi:lightbulb-group")}<span>Licht</span></button>` : ""}
          ${a.covers.length ? `<button class="pbtn" data-act="area-covers" data-svc="open_cover" data-area="${esc(a.id)}">${icon("mdi:arrow-up")}Auf</button>
            <button class="pbtn" data-act="area-covers" data-svc="close_cover" data-area="${esc(a.id)}">${icon("mdi:arrow-down")}Zu</button>` : ""}
        </div>
      </div>${this._roomScenesHTML ? this._roomScenesHTML(a) : ""}</div>
      ${weckCardHTML(this, a.id)}${p2HTML([  // große Monitore: Verlauf und Technik rechts neben den Gerätegruppen
    { html: this._techCards(a) + (this._layout.show_trends !== false ? trendCardHTML(a) : ""), r: true },
    { html: sections.length ? `<div class="sections">${sections.join("")}</div>` : `<div class="glass empty">${icon("mdi:package-variant")}In diesem Bereich sind noch keine Geräte.</div>`, x: true },
  ], "breit")}`;
  }

  _techCards(a) {
    const T = this._model.tech || {};
    return `${T.heat && T.heat.area === a.id ? heatCardHTML(a) : ""}${T.wb && T.wb.area === a.id ? wbCardHTML(a) : ""}`;
  }

  /* ---------- Kategorieseiten ---------- */
  /** Räume je Etage; nebeneinander = Etagen an großen Monitoren als Spalten (CSS `.etagen.multi`) */
  _byFloor(kind, pick, extraHead, nebeneinander = true) {
    const m = this._model, h = this._hass;
    const out = [];
    for (const f of m.floors) {
      const rooms = f.areas.map((a) => [a, pick(a)]).filter(([, e]) => e.length);
      if (!rooms.length) continue;
      const all = rooms.flatMap(([, e]) => e);
      out.push(`<div class="fhead">${esc(f.name)}<span class="sp"></span>${extraHead ? extraHead(all) : ""}</div>
        <div class="sgrid">${rooms.map(([a, e]) => sectionHTML(h, a, kind, e, a.name, a.icon, true)).join("")}</div>`);
    }
    return nebeneinander ? etagenHTML(out) : out.join("");
  }

  _vLights(titel = "Licht") {
    const all = this._model.agg.lights;
    if (!all.length) return pageEmpty("Licht", "mdi:lightbulb-off-outline", "Keine Lichter in den Bereichen gefunden.");
    return `<div class="ptitle"><h1>${titel}</h1><span class="psub" data-u="chip" data-k="lights"><span class="ic" hidden>${icon("mdi:circle")}</span><span class="ct"></span></span><span class="sp"></span>
      <button class="pbtn" data-act="lights-off" data-eids="${esc(all.join(","))}">${icon("mdi:lightbulb-off-outline")}Alle aus</button></div>
      ${this._byFloor("light", (a) => a.lights, (e) => `<button class="pbtn" data-act="lights-off" data-eids="${esc(e.join(","))}">${icon("mdi:lightbulb-off-outline")}Etage aus</button>`)}`;
  }

  _vCovers(titel = "Beschattung") {
    const all = this._model.agg.covers.concat(this._model.visibleAreas.flatMap((a) => a.covers).filter((e) => !this._model.agg.covers.includes(e)));
    if (!all.length) return pageEmpty("Beschattung", "mdi:window-shutter", "Keine Rollos, Jalousien oder Markisen gefunden.");
    const btns = (e) => `<button class="pbtn" data-act="list-covers" data-svc="open_cover" data-eids="${esc(e.join(","))}">${icon("mdi:arrow-up")}Auf</button>
      <button class="pbtn" data-act="list-covers" data-svc="close_cover" data-eids="${esc(e.join(","))}">${icon("mdi:arrow-down")}Zu</button>`;
    return `<div class="ptitle"><h1>${titel}</h1><span class="psub" data-u="chip" data-k="covers"><span class="ic" hidden>${icon("mdi:circle")}</span><span class="ct"></span></span><span class="sp"></span>${btns(this._model.agg.covers)}</div>
      ${this._shadeCard()}${this._byFloor("cover", (a) => a.covers, btns)}`;
  }

  /** Karte „Sonne & Wetter“ über den Rollos (Vorhersage und Hinweise), nur mit Wetter-Entität */
  _shadeCard() {
    const wid = weatherIdOf(this._hass, this._layout);
    return wid ? shadeCardHTML(wid) : "";
  }

  /* Klimaseite: Kopfkarten (Temperatur, Feuchte) und Wahl der Größe für die Raum-Verläufe (je Gerät gemerkt) */
  _climKindSel() {
    if (!this._ck) { let v = null; try { v = localStorage.getItem("hv-clim-kind"); } catch (err) { /* egal */ } this._ck = v === "h" ? "h" : "t"; }
    return this._ck === "h" && !humRooms(this._model).length ? "t" : this._ck;
  }
  _climKindTog() {
    if (this._layout.show_trends === false || !humRooms(this._model).length) return "";
    const k = this._climKindSel();
    return `<span class="cktog" role="group" aria-label="Verlauf je Raum"><small>Verlauf je Raum</small>${[["t", "Temperatur"], ["h", "Feuchte"]].map(([v, t]) => `<button class="altab sm${k === v ? " on" : ""}" data-act="clim-kind" data-k="${v}" aria-pressed="${k === v}"><span>${t}</span></button>`).join("")}</span>`;
  }
  _climCards() {
    const m = this._model;
    if (this._layout.show_trends === false) return "";
    const cards = [climRooms(m).length ? climTrendHTML("t") : "", humRooms(m).length ? climTrendHTML("h") : ""].filter(Boolean);
    return cards.length ? `<div class="ctwrap">${cards.join("")}</div>` : "";
  }

  _vClimate(titel = "Klima") {
    const m = this._model, h = this._hass;
    const rooms = m.visibleAreas.filter((a) => a.tempId || a.climates.length), vent = wrapIf("kpaar", airCardHTML(m, this._layout) + ventCardHTML(m.lueftung, h));
    if (!rooms.length && vent) return `<div class="ptitle"><h1>${titel}</h1><span class="sp"></span>${jumpBtnsHTML(h, this._layout, CLIM_JUMPS)}</div>${vent}`;
    if (!rooms.length) return pageEmpty("Klima", "mdi:thermometer-off", "Keine Temperatur-Sensoren oder Thermostate in den Bereichen gefunden.");
    const tr = this._layout.show_trends !== false, k = this._climKindSel();
    let out = `<div class="ptitle"><h1>${titel}</h1><span class="psub" data-u="chip" data-k="temp"><span class="ic" hidden>${icon("mdi:circle")}</span><span class="ct"></span></span><span class="sp"></span>${jumpBtnsHTML(h, this._layout, CLIM_JUMPS)}${this._climRaeume() ? this._climKindTog() : ""}</div>`;
    // Thermostate stehen in der Raumkachel (Soll − / +), nicht mehr als eigene Blöcke darunter
    let raeume = "";
    for (const f of m.floors) {
      const list = f.areas.filter((a) => a.tempId || a.climates.length);
      if (!list.length) continue;
      raeume += `<div class="fhead">${esc(f.name)}<span class="sp"></span></div><div class="rooms" style="padding:0">${list.map((a) => roomTileHTML(a, true, { spark: tr && !!(k === "h" ? a.humId : a.tempId), kind: k, dp: true, clim: h })).join("")}</div>`;
    }
    return out + this._climBody(vent, raeume);
  }
  /** Reiter der Klimaseite am Handy: Räume sichtbar? (nur dort gehört die Auswahl „Verlauf je Raum“ hin) */
  _climRaeume() { return !this._isNarrow || ((this._ptab || {}).klima || "raeume") === "raeume"; }
  /** Inhalt der Klimaseite: am Handy Reiter, sonst Verläufe oben, darunter Räume neben Luft, Lüftung und Heizungs-Analyse */
  _climBody(vent, raeume) {
    const cards = this._climCards(), ha = haCardHTML();
    return ptabsHTML(this, "klima", [
      { k: "raeume", t: "Räume", i: "mdi:floor-plan", html: raeume },
      { k: "verlauf", t: "Verlauf", i: "mdi:chart-line", html: cards },
      { k: "luft", t: "Luft & Heizung", i: "mdi:air-filter", html: vent + ha },
    ]) || cards + p2HTML([{ html: vent, r: true }, { html: raeume, x: true }, { html: ha, r: true }], "breit");
  }

  /* ---------- Energie ---------- */
  _vEnergy(titel = "Energie") {
    const c = this._model.energy, wc = waterCardHTML(this._model.water);
    if (!c && wc) return `<div class="ptitle"><h1>${titel}</h1></div>${wc}`;
    if (!c) return pageEmpty("Energie", "mdi:lightning-bolt-outline", "Keine Energiedaten gefunden. Unter Einstellungen → Energie PV-Leistung, Netz, Hausverbrauch oder Speicher eintragen.");
    const L = this._layout, T = this._model.tech || {};
    const solar = activeLinks(this._hass, L).find((l) => l.path && /(solar|pv|energ)/i.test(`${l.path} ${l.title}`));
    const tr = L.show_trends !== false;
    const head = `<div class="ptitle"><h1>${titel}</h1><span class="psub ensub"><span class="ct"></span></span><span class="sp"></span>
      ${svJumpsHTML(this._hass) || (solar ? `<button class="pbtn" data-act="link" data-path="${esc(solar.path)}">${icon(solar.icon || "mdi:solar-power-variant")}${esc(solar.title)}</button>` : "")}</div>`;
    const flow = `<div class="engrid">${energyFlowHTML(c)}${enDayHTML(tr)}</div>`, price = enPriceCard(c, this._model.price), base = ewCardHTML(), back = tr ? rbCard(this) : "";
    const trend = tr ? `<div class="voll">${enTrendHTML(c)}</div>` : "";
    const wb = T.wb ? wbCardHTML(this._model.areas.get(T.wb.area) || { id: "" }) : "";
    // Handy: Reiter statt einer langen Seite
    const tabs = ptabsHTML(this, "energie", [
      { k: "jetzt", t: "Jetzt", i: "mdi:lightning-bolt", html: `${flow}<div class="pcards">${trend}${wrapIf("voll", wb)}</div>` },
      { k: "kosten", t: "Kosten", i: "mdi:currency-eur", html: wrapIf("pcards", price + base + (wc || "")) },
      { k: "rueck", t: "Rückblick", i: "mdi:calendar-month-outline", html: wrapIf("pcards", back) },
    ]);
    return head + (tabs || `${flow}
      <div class="pcards">${price}${trend}${base}${wrapIf("pstapel", (wc || "") + wb)}${back}</div>`);
  }

  _vSecurity(titel = "Sicherheit") {
    const m = this._model, h = this._hass;
    const contacts = (a) => a.contacts;
    const locks = m.visibleAreas.flatMap((a) => (a.groups.lock || []).map((e) => [a, e]));
    const anCard = anCardHTML(h);
    // Mit Karte „Alarmanlage“ die Anlage nicht noch einmal als Kachel unter „Melder & Alarm“
    const safety = m.visibleAreas.flatMap((a) => (a.groups.safety || []).filter((e) => !anCard || !e.startsWith("alarm_control_panel.")).map((e) => [a, e]));
    const pres = m.visibleAreas.flatMap((a) => a.presence.map((e) => [a, e]));
    const cams = m.visibleAreas.flatMap((a) => (a.groups.camera || []).map((e) => [a, e]));
    if (!anCard && !m.agg.contacts.length && !locks.length && !safety.length && !pres.length && !cams.length)
      return pageEmpty("Sicherheit", "mdi:shield-off-outline", "Keine Fenster-/Türkontakte, Schlösser, Melder oder Kameras gefunden.");
    const flat = (title, ic, pairs) => pairs.length ? `<div class="section glass${langCls(pairs)}"><div class="shead">${icon(ic)}<span class="st">${title}</span></div>
      <div class="tiles">${pairs.map(([a, e]) => tileHTML(h, e, a, { sub: a.name })).join("")}</div></div>` : "";
    // Mit der Protect Visualisierung trägt die Karte „Kameras“ die Sprünge, sonst der Knopf oben
    const camLink = findLink(this._hass, this._layout, /protect|kamera|camera/i);
    return `<div class="ptitle"><h1>${titel}</h1><span class="psub" data-u="chip" data-k="contacts"><span class="ic" hidden>${icon("mdi:circle")}</span><span class="ct"></span></span><span class="sp"></span>
        ${camLink ? `<button class="pbtn" data-act="link" data-path="${esc(camLink.path)}">${icon(camLink.icon || "mdi:cctv")}${esc(camLink.title)}</button>` : ""}</div>
      ${p2HTML([
    { html: anCard + this._byFloor("contact", contacts, null, false) + wrapIf("sgrid", flat("Melder & Alarm", "mdi:smoke-detector-variant", safety) + flat("Schlösser", "mdi:lock", locks) + flat("Bewegung & Präsenz", "mdi:motion-sensor", pres)) },
    // Große Monitore: Kameras und Zeitleiste rechts neben Meldern und Kontakten
    { html: `${camCfg(this._layout) ? camCardHTML(h, cams, false) : flat("Kameras", "mdi:cctv", cams)}${zlCard()}`, r: true, x: true },
  ])}`;
  }

  /** Batterien nach Ladestand: { list, crit, low, ok } (ausgeblendete Räume bleiben weg) */
  _battLists() {
    const m = this._model, h = this._hass, L = this._layout;
    const list = m.batteries.filter((b) => !b.areaId || !L.hidden_areas.includes(b.areaId))
      .map((b) => ({ ...b, v: dom(b.eid) === "binary_sensor" ? (isOn(h.states[b.eid]) ? 0 : 100) : num(h.states[b.eid]) }))
      .sort((x, y) => (x.v ?? 101) - (y.v ?? 101));
    return {
      list,
      crit: list.filter((b) => b.v !== null && b.v < L.battery_critical),
      low: list.filter((b) => b.v !== null && b.v >= L.battery_critical && b.v < L.battery_low),
      ok: list.filter((b) => b.v === null || b.v >= L.battery_low),
    };
  }

  /** Teil „Batterien“ der Seite „Pflege“ (Kacheln; kompakt: Zeilen in panel-kompakt.js) */
  _battPart(B) {
    const m = this._model, h = this._hass, L = this._layout;
    const sec = (title, ic, items) => items.length ? `<div class="section glass${langCls(items)}"><div class="shead">${icon(ic)}<span class="st">${title}</span><span class="gc">${items.length}</span></div>
      <div class="tiles">${items.map((b) => tileHTML(h, b.eid, m.areas.get(b.areaId), battOpts(b, (m.areas.get(b.areaId) || {}).name || "Ohne Bereich", L))).join("")}</div></div>` : "";
    return `<div class="sgrid">${sec("Kritisch", "mdi:battery-alert-variant-outline", B.crit)}${sec("Schwach", "mdi:battery-30", B.low)}${sec("In Ordnung", "mdi:battery-check", B.ok)}</div>`;
  }

  /** Seite „Pflege“: Wartung oben, Batterien darunter (früher zwei Seiten; /wartung und /batterien führen hierher) */
  _vPflege() {
    const h = this._hass, L = this._layout;
    const W = maintPartHTML(L, !!(h.user && h.user.is_admin), h, this._model), B = this._battLists();
    if (!W.html && !B.list.length) {
      return `<div class="ptitle"><h1>Pflege</h1><span class="sp"></span>${W.edit}</div>
        <div class="glass empty">${icon("mdi:wrench-clock")}Noch keine Wartungsaufgaben und keine Batterie-Sensoren.<br><small>Aufgaben anlegen unter Einstellungen → Haustechnik → Wartungsplaner, z. B. Lüftungsfilter, Rauchmelder oder Kaminkehrer.</small></div>`;
    }
    const sub = [W.n ? `${W.n} ${W.n === 1 ? "Aufgabe" : "Aufgaben"}${W.due ? ` · ${W.due} fällig` : ""}` : "",
      B.list.length ? `${B.list.length} Batterien${B.crit.length ? ` · ${B.crit.length} kritisch` : ""}` : ""].filter(Boolean).join(" · ");
    const batt = B.list.length ? `<div class="secttitle" id="batterien">${icon("mdi:battery-heart-variant")}Batterien<span class="gc">kritisch unter ${L.battery_critical} %, schwach unter ${L.battery_low} %</span></div>
      ${isDense(L) ? this._battPartDense(B) : this._battPart(B)}` : "";
    return `<div class="ptitle"><h1>Pflege</h1><span class="psub">${sub}</span><span class="sp"></span>${W.edit}</div>
      ${W.html ? `<div class="secttitle">${icon("mdi:wrench-clock")}Wartung</div>${W.html}` : ""}${batt}`;
  }

  /* ---------- Übersicht: Varianten ---------- */
  _floorBody(f) {
    const big = f.outdoor ? [] : f.areas.filter(isBigRoom), small = f.outdoor ? f.areas : f.areas.filter((a) => !isBigRoom(a));
    return `${big.length ? `<div class="rooms" style="--n:${big.length}">${big.map((a) => roomTileHTML(a)).join("")}</div>` : ""}${small.length ? `<div class="rchips">${small.map(roomChipHTML).join("")}</div>` : ""}`;
  }
  _floorHead(f) {
    return `<div class="cfhead"><span class="cfn">${esc(f.name)}</span><span class="sp"></span><span class="fstat"><span class="fl-lw">${icon("mdi:lightbulb-on-outline")}<span class="fl-l"></span></span><span class="fl-t"></span></span></div>`;
  }
  _quickBtns(cls = "qbtn") {
    const m = this._model;
    const l = esc(m.agg.lights.join(",")), c = esc(m.agg.covers.join(","));
    return `${m.agg.lights.length ? `<button class="${cls}" data-act="lights-off" data-confirm="1" data-eids="${l}">${icon("mdi:lightbulb-off-outline")}<span>Alle Lichter aus</span></button>` : ""}
      ${m.agg.covers.length ? `<button class="${cls}" data-act="list-covers" data-svc="open_cover" data-confirm="1" data-eids="${c}">${icon("mdi:window-shutter-open")}<span>Rollos auf</span></button>
      <button class="${cls}" data-act="list-covers" data-svc="close_cover" data-confirm="1" data-eids="${c}">${icon("mdi:window-shutter")}<span>Rollos zu</span></button>` : ""}
      ${this._checkBtns ? this._checkBtns(cls) : ""}`;
  }
  _sceneChips(fav) {
    const h = this._hass;
    return fav.filter((e) => ["scene", "script"].includes(dom(e))).map((e) => `<button class="schip" data-act="run" data-confirm="1" data-eid="${esc(e)}">${icon(dom(e) === "script" ? "mdi:script-text-play" : (h.states[e].attributes.icon || "mdi:palette"))}<span>${esc(entName(h, e))}</span></button>`).join("");
  }
  // Durchsage am Handy hier, in der Kopfzeile ist dort kein Platz
  _ebar(fav) {
    const pills = energyPills(this._layout, this._hass);
    return `<div class="ebar glass"><span class="ebar-e" data-u="roof" tabindex="0" role="button" data-act="roof"><span class="sun">${icon("mdi:white-balance-sunny")}</span>${pills}</span>
      <span class="sp"></span>${this._sceneChips(fav)}${this._quickBtns("pbtn sm")}${this._isNarrow ? dsBtnHTML(this._hass, this._layout, true) : ""}</div>`;
  }

  _ovCockpit(fav) {
    const m = this._model, L = this._layout, h = this._hass;
    const H = headerOf(h, L);
    const rows = [["pv", "mdi:solar-power-variant", "PV"], ["battery", "mdi:battery", "Akku"], ["power", "mdi:home-lightning-bolt-outline", "Haus"], ["grid", "mdi:transmission-tower", "Netz"]]
      .filter(([k]) => H[k] && h.states[H[k]]).map(([k, i, t]) => `<div class="erow ep-${k}">${icon(i)}<span class="el">${t}</span><b></b></div>`).join("");
    const other = fav.filter((e) => !["scene", "script"].includes(dom(e)));
    const scenes = this._sceneChips(fav);
    return `${this._topbarDense()}
      <div class="cockpit">
        <div class="cmain">${m.floors.map((f) => `<section class="cfloor glass${f.outdoor ? " out" : ""}" data-u="floor" data-floor="${esc(f.id)}">${this._floorHead(f)}<div class="fbody">${this._floorBody(f)}</div></section>`).join("")}</div>
        <aside class="cside">
          ${alertsCardHTML()}
          ${rows ? `<div class="glass ecard" data-u="roof" tabindex="0" role="button" data-act="roof"><div class="qhead"><span class="sun">${icon("mdi:white-balance-sunny")}</span>Energie<span class="sp"></span>${icon("mdi:chevron-right")}</div>${rows}</div>` : ""}
          ${heatSideHTML(m.heizung)}
          ${ventSideHTML(m.lueftung, h)}
          ${fcastCardHTML(h, L, "side")}
          ${weckCardHTML(this)}${applCardHTML(h, L, "side")}
          ${sgCardHTML(h, L, "side")}
          ${esCardHTML(h, L, "side")}${lsCardHTML(h, L, "side")}${msCardHTML(h, L, "side")}${vkCardHTML(h, L, "side")}
          <div class="glass qcard"><div class="qhead">${icon("mdi:gesture-tap")}Schnellzugriff</div><div class="qbtns">${this._quickBtns()}</div>${scenes ? `<div class="qscenes">${scenes}</div>` : ""}</div>
          ${other.length ? `<div class="glass qcard"><div class="qhead">${icon("mdi:star")}Favoriten</div><div class="rows">${other.map((e) => rowHTML(h, e, null)).join("")}</div></div>` : ""}
        </aside>
      </div>`;
  }

  _ovSpalten(fav) {
    const m = this._model, h = this._hass;
    const other = fav.filter((e) => !["scene", "script"].includes(dom(e)));
    return `${this._topbarDense()}${this._ebar(fav)}${alertsCardHTML("slim")}${fcastCardHTML(h, this._layout)}${weckCardHTML(this)}${applCardHTML(h, this._layout)}${sgCardHTML(h, this._layout)}${esCardHTML(h, this._layout)}${lsCardHTML(h, this._layout)}${msCardHTML(h, this._layout)}${vkCardHTML(h, this._layout)}
      <div class="fcols">${m.floors.map((f) => `<section class="fcol glass${f.outdoor ? " out" : ""}" data-u="floor" data-floor="${esc(f.id)}">${this._floorHead(f)}
        <div class="rrows">${f.areas.map(roomRowHTML).join("")}</div></section>`).join("")}</div>
      ${other.length ? `<div class="secttitle">${icon("mdi:star")}Favoriten</div><div class="glass"><div class="rows favrows">${other.map((e) => rowHTML(h, e, null)).join("")}</div></div>` : ""}`;
  }

  _ovFokus(fav) {
    const m = this._model, h = this._hass;
    const active = focusRooms(h, m, this._layout);
    const calm = m.floors.map((f) => [f, f.areas.filter((a) => !active.includes(a))]).filter(([, l]) => l.length);
    const other = fav.filter((e) => !["scene", "script"].includes(dom(e)));
    return `${this._topbarDense()}${alertsCardHTML("fokus")}${this._ebar(fav)}${fcastCardHTML(h, this._layout)}${weckCardHTML(this)}${applCardHTML(h, this._layout)}${sgCardHTML(h, this._layout)}${esCardHTML(h, this._layout)}${lsCardHTML(h, this._layout)}${msCardHTML(h, this._layout)}${vkCardHTML(h, this._layout)}
      <div data-u="focus" data-ids="${esc(active.map((a) => a.id).join(","))}">
        ${active.length
          ? `<div class="secttitle">${icon("mdi:flash")}Jetzt aktiv<span class="gc">${active.length} ${active.length === 1 ? "Raum" : "Räume"}</span></div><div class="factive">${active.map((a) => roomTileHTML(a, true, { act: true })).join("")}</div>`
          : `<div class="glass calm">${icon("mdi:weather-night")}<div><b>Alles ruhig</b><small>Keine Lichter an, alle Fenster zu, keine Bewegung.</small></div></div>`}
        ${calm.length ? `<div class="secttitle">${icon("mdi:home-outline")}Übrige Räume</div><div class="glass fcalm">${calm.map(([f, l]) => `<div class="crow2"><span class="cfl">${esc(f.short || f.name)}</span><div class="rchips">${l.map(roomChipHTML).join("")}</div></div>`).join("")}</div>` : ""}
      </div>
      ${other.length ? `<div class="secttitle">${icon("mdi:star")}Favoriten</div><div class="glass"><div class="rows favrows">${other.map((e) => rowHTML(h, e, null)).join("")}</div></div>` : ""}`;
  }
};

export { AnsichtenMixin };
