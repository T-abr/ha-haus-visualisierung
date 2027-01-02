/* Haus Visualisierung – Panel: Navigation, Lebenszyklus, Gerüst und Seitenwahl. Die übrigen Methoden kommen aus den panel-*.js-Teilen. */

import { blattHalten, blattMerken } from "./blatt.js";
import { DOMAIN, FRONTEND, VERSION } from "./version.js";
import { esc, hideHaChrome, icon, installNavGuard, isDense, panelPathOf, setText, themeFrame, UPD, weit, withDefaults } from "./grundlagen.js";
import { linkMode } from "./modell.js";
import { isRing } from "./aktualisierer.js";
import { trendHover } from "./verlauf.js";
import { heatHover } from "./technik.js";
import { climHover, sparkHover } from "./klima.js";
import { enHover } from "./energie.js";
import { fcListen, fcUnlisten } from "./wetter.js";
import { essenSeite, kalenderSeite, listenSeite, musikSeite } from "./design-alltag.js";
import { alarmSeite, automationenSeite, pflegeSeite } from "./design-haus.js";
import { raumSeite } from "./design-raum.js";
import { termListen, termUnlisten } from "./termine.js";
import { autoPageHTML } from "./automationen.js";
import { kalPageHTML } from "./kalender.js";
import { esListen, esPageHTML, esStop, esTabsHTML, esUnlisten, esVerlassen, esZeigt } from "./essen.js";
import { ideenHTML } from "./rezeptideen.js";
import { lsListen, lsPageHTML, lsStop, lsUnlisten } from "./listen.js";
import { msListen, msPageHTML, msPlayers, msUnlisten } from "./musik.js";
import { planPageHTML } from "./grundriss.js";
import { MAINT, maintDueCount, setMaint } from "./wartung.js";
import { bellHTML, navHTML, navSheet, OLD_VIEWS } from "./navigation.js";
import { LOGO, pageCss, setCssRoot, STYLES } from "./stile.js";
import { HvBase } from "./basis.js";
import { KlingelMixin } from "./panel-klingel.js";
import { WandpanelMixin } from "./panel-wandpanel.js";
import { EchoMixin } from "./echo.js";
import { AlarmseiteMixin } from "./panel-alarmseite.js";
import { AnsichtenMixin } from "./panel-ansichten.js";
import { KompaktMixin } from "./panel-kompakt.js";
import { AktionenMixin } from "./panel-aktionen.js";
import { GuteNachtMixin } from "./gutenacht.js";
import { SzenenMixin } from "./szenen.js";
import { asFirstRun, NachladeMixin } from "./nachladen.js";
import { energyPrefs, energyPrefsDa } from "./erkennung.js";
import { anBtnHTML, anHostHTML } from "./alarmanlage.js";
import { clientSubscribe, startView } from "./verbunden.js";
import { designAnwenden, formKlassen } from "./design.js";
import { paketDa, paketHaus, paketLaden } from "./hauspaket.js";
import { bilderUebernehmen, buehnenBilder } from "./buehne.js";
import { energieSeite, klimaSeite, sicherSeite } from "./design-fachseiten.js";
import { rolloSeite } from "./design-rollos.js";
import { nfWeg, nfZeigen } from "./design-notfall.js";
import { dsBtnHTML } from "./durchsage.js";
import { schliesse } from "./design-tag.js";
import { dzVeraltet, lichtSeite, uebersichtSeite, W2_AB } from "./design-seiten.js";

/* Relative module_url fremder Panels wie bisher gegen den Einstiegspunkt auflösen, nicht gegen modules/. */
/* Beim Start höchstens so lange auf Einstellungen, Gerätevorgaben, Energie-Dashboard und Hauspaket warten */
const START_MS = 2500;
const ENTRY_URL = new URL("haus-visualisierung.js", FRONTEND);

class HausVisualisierungPanel extends NachladeMixin(SzenenMixin(GuteNachtMixin(AktionenMixin(KompaktMixin(AnsichtenMixin(
  AlarmseiteMixin(EchoMixin(WandpanelMixin(KlingelMixin(HvBase)))))))))) {
  constructor() {
    super();
    this._view = null;
    this._arg = null;
    this._draft = null;
    this._serverVersion = null;
  }

  set panel(p) {
    this._panel = p;
    this._applyTheme();
  }
  set narrow(n) { this._narrowProp = n; this._updateNarrow(); }
  set route(r) {
    this._route = r;
    const path = (r && r.path) || "";
    const [, view, arg, ...rest] = path.split("/");
    const v = view || null;
    this._rest = rest.join("/");
    if (this._extEl && v === "extern" && arg === this._arg) this._extEl.route = this._extRoute();
    if (v !== this._view || (arg || null) !== this._arg) {
      this._view = v;
      this._arg = arg ? decodeURIComponent(arg) : null;
      this._gp3d = this._gpArt = undefined;  // Grundriss öffnet wieder in 3D
      this._dirty = this._sofort = true;
      this._schedule();
    }
  }

  set hass(h) {
    const old = this._hass;
    super.hass = h;
    if (!h) return;
    // Energie-Dashboard von Home Assistant einmal lesen (Erkennung der Energiesensoren), danach neu aufbauen
    if (!old) {
      this._startWarten();
      energyPrefs(h, () => { this._dirty = true; this._schedule(); this._startDa("energie"); });
    }
    if (!this._sub && this._connected) this._subscribe();
    if (!old || h.themes !== old.themes) this._applyTheme();
    if (this._extEl && this._extEl.isConnected) this._extEl.hass = h;
    if (old && h.states !== old.states && this._layout.doorbell && this._layout.doorbell.enabled) {
      const bell = this._bellEntity();
      if (bell && h.states[bell] !== old.states[bell] && isRing(old.states[bell], h.states[bell])) this._showBell();
    }
    if (this._bell && this._bell.live) this._bell.live.hass = h;
    // HA-Profil „Seitenleiste immer ausblenden“: Menüknopf auch auf großen Bildschirmen zeigen
    if (old && h.dockedSidebar !== old.dockedSidebar) {
      const app = this.shadowRoot.querySelector(".app");
      if (app) app.classList.toggle("sbhide", this._sbHidden());
      this._updateNarrow();
    }
  }
  get hass() { return this._hass; }

  /* ---------- Start: erste Daten sammeln ---------- */
  /* Nach dem ersten Aufbau treffen Einstellungen, Gerätevorgaben, Energie-Dashboard und Hauspaket einzeln ein. Jedes davon
     baute die ganze Seite neu auf; auf dem iPad blockierte das die Navigation sekundenlang. Jetzt gibt es dafür einen Aufbau. */
  _startWarten() {
    this._start = new Set(["layout", "geraet", ...(energyPrefsDa() ? [] : ["energie"])]);
    this._startT = setTimeout(() => this._startEnde(), START_MS);
  }
  _startDa(was) { if (this._start && this._start.delete(was) && !this._start.size) this._startEnde(); }
  _startEnde() {
    clearTimeout(this._startT);
    this._start = null;
    if (this._dirty) this._schedule();
  }
  /** Solange Startdaten fehlen, wartet der zweite Aufbau; was der Benutzer antippt (_sofort), baut gleich auf. */
  _halten() { return super._halten() || !!(this._start && this._stats.renders && !this._sofort); }
  /** HA-Seitenleiste ausgeblendet (Profil oder Wandpanel): nur über den Menüknopf erreichbar. */
  _sbHidden() { return !!(this._hass && this._hass.dockedSidebar === "always_hidden"); }

  connectedCallback() {
    super.connectedCallback();
    window.__HAUS_VIS_PANEL__ = this;  // modules/waechter.js: Panel steht
    this._echoAttached();
    if (this._hass && !this._sub) this._subscribe();
    this._clockT = setInterval(() => { if (!document.hidden) this._tickClock(); }, 15000);
    this._alertT = setInterval(() => {
      if (document.hidden || !this._model) return;
      this.shadowRoot.querySelectorAll('[data-u="alerts"], [data-k="alerts"], [data-u="alarmpage"], [data-u="navbadge"], [data-u="shade"], [data-u="fcast"], [data-u="termin"], [data-u="appl"], [data-neu~="takt"]').forEach((el) => UPD[el.dataset.u].run(el, this));
    }, 30000);
    // Wettervorhersage: neue Daten frischen Kopfzeile, Karten „Sonne & Wetter“ und „Vorhersage“ sowie Bildschirmschoner auf
    this._onForecast = this._onForecast || (() => {
      if (!this._model) return;
      this.shadowRoot.querySelectorAll('[data-u="weather"], [data-u="shade"], [data-u="fcast"], [data-neu~="wetter"]').forEach((el) => UPD[el.dataset.u].run(el, this));
      this._saverDirty = true;
    });
    fcListen(this._onForecast);
    // Termine aus den Kalendern: Kopfzeile und Bildschirmschoner auffrischen, sobald sie da sind
    this._onTermine = this._onTermine || (() => {
      if (!this._model) return;
      this.shadowRoot.querySelectorAll('[data-u="termin"], [data-neu~="termine"]').forEach((el) => UPD[el.dataset.u].run(el, this));
      this._saverDirty = true;
    });
    termListen(this._onTermine);
    // Einkaufsliste und Pinnwand: Einträge kommen per Abo, nicht über Zustände – Listen, Karte, Kopfzeile und Schoner auffrischen
    this._onListen = this._onListen || (() => {
      if (!this._model) return;
      this.shadowRoot.querySelectorAll('[data-u="lslist"], [data-u="lscard"], [data-u="lshead"], [data-neu~="listen"]').forEach((el) => UPD[el.dataset.u].run(el, this));
      this._saverDirty = true;
    });
    lsListen(this._onListen);
    esListen(this._onListen);  // Essensplan: ebenso per Abo
    // Musik: Player und Favoriten vom Backend – Seite neu aufbauen, wenn sich die Player geändert haben, sonst auffrischen
    this._onMusik = this._onMusik || (() => {
      if (!this._model) return;
      const key = msPlayers(this._hass, this._layout, false).map((r) => `${r.eid}:${r.kind}`).join(",");
      if (this._view === "musik" && this._msKey !== undefined && key !== this._msKey) { this._dirty = true; this._flush(); }
      this._msKey = key;
      this.shadowRoot.querySelectorAll('[data-u="msfavs"], [data-u="msplayer"], [data-u="mshead"], [data-u="mscard"], [data-u="msstage"], [data-u="msfloor"], [data-u="mscount"], [data-neu~="musik"]').forEach((el) => UPD[el.dataset.u].run(el, this));
      this._saverDirty = true;
    });
    msListen(this._onMusik);
    if (!this._alWired) {
      this._alWired = true;
      const r = this.shadowRoot;
      r.addEventListener("pointerdown", (e) => this._alSwipeStart(e));
      r.addEventListener("pointermove", (e) => this._alSwipeMove(e));
      r.addEventListener("pointerup", () => this._alSwipeEnd());
      r.addEventListener("pointercancel", () => this._alSwipeEnd());
      r.addEventListener("click", (e) => { if (this._alSwiped && Date.now() - this._alSwiped < 400 && e.target.closest(".alrow")) { e.stopImmediatePropagation(); e.preventDefault(); } }, true);
      // Verlauf: Wert unter Maus oder Finger anzeigen
      const trMove = (e) => {
        const frac = (n) => { const b = n.getBoundingClientRect(); return b.width ? Math.min(1, Math.max(0, (e.clientX - b.left) / b.width)) : null; };
        const ct = e.target.closest && e.target.closest(".ctc");
        if (ct) { clearTimeout(this._trHideT); this._ctHover = ct.closest(".ctrend"); climHover(this._ctHover, frac(ct)); }
        else if (this._ctHover) { climHover(this._ctHover, null); this._ctHover = null; }
        const enc = e.target.closest && e.target.closest(".enc");
        if (enc) { clearTimeout(this._trHideT); this._enHover = enc.closest(".entrend"); enHover(this._enHover, frac(enc)); }
        else if (this._enHover) { enHover(this._enHover, null); this._enHover = null; }
        const spk = e.target.closest && e.target.closest(".kspark");
        if (spk && spk !== this._spHover && this._spHover) sparkHover(this._spHover, null);
        if (spk) { clearTimeout(this._trHideT); this._spHover = spk; sparkHover(spk, frac(spk.querySelector(".spw") || spk)); }
        else if (this._spHover) { sparkHover(this._spHover, null); this._spHover = null; }
        const hc = e.target.closest && e.target.closest(".hcc");
        if (hc) { const b = hc.getBoundingClientRect(); this._hcHover = hc; heatHover(hc, Math.min(1, Math.max(0, (e.clientX - b.left) / b.width))); }
        else if (this._hcHover) { heatHover(this._hcHover, null); this._hcHover = null; }
        const c = e.target.closest && e.target.closest(".trc");
        if (!c) { if (this._trHover) { trendHover(this._trHover, null); this._trHover = null; } return; }
        const el = c.closest(".trend"), b = c.getBoundingClientRect();
        if (!el || !b.width) return;
        clearTimeout(this._trHideT);
        this._trHover = el;
        trendHover(el, Math.min(1, Math.max(0, (e.clientX - b.left) / b.width)));
      };
      r.addEventListener("pointermove", trMove);
      r.addEventListener("pointerdown", trMove);
      r.addEventListener("pointerout", (e) => {
        if (e.pointerType === "touch") return;
        const to0 = e.relatedTarget;
        if (this._ctHover && !(to0 && to0.closest && to0.closest(".ctc"))) { climHover(this._ctHover, null); this._ctHover = null; }
        if (this._spHover && !(to0 && to0.closest && to0.closest(".kspark"))) { sparkHover(this._spHover, null); this._spHover = null; }
        if (this._enHover && !(to0 && to0.closest && to0.closest(".enc"))) { enHover(this._enHover, null); this._enHover = null; }
        if (!this._trHover) return;
        const to = e.relatedTarget;
        if (!to || !to.closest || !to.closest(".trc")) { trendHover(this._trHover, null); this._trHover = null; }
      });
      r.addEventListener("pointerup", (e) => {
        if (e.pointerType !== "touch" || !(this._trHover || this._ctHover || this._spHover || this._enHover)) return;
        clearTimeout(this._trHideT);
        // am Handy bleibt der Wert kurz stehen
        this._trHideT = setTimeout(() => {
          if (this._trHover) { trendHover(this._trHover, null); this._trHover = null; }
          if (this._ctHover) { climHover(this._ctHover, null); this._ctHover = null; }
          if (this._spHover) { sparkHover(this._spHover, null); this._spHover = null; }
          if (this._enHover) { enHover(this._enHover, null); this._enHover = null; }
        }, 2500);
      });
      // Einstellungen: Sortieren per Ziehen
      r.addEventListener("pointerdown", (e) => this._sortStart(e));
      r.addEventListener("keydown", (e) => this._sortKey(e));
      // Listen: Eingabetaste im Eingabefeld = Hinzufügen
      r.addEventListener("keydown", (e) => {
        const inp = e.key === "Enter" && !e.isComposing && e.target.closest && e.target.closest("[data-ls-in]");
        if (!inp) return;
        e.preventDefault();
        const b = inp.parentElement && inp.parentElement.querySelector('[data-act="ls-add"]');
        if (b) b.click();
      });
    }
    this._wallStart();
    this._ro = new ResizeObserver(() => this._updateNarrow());
    this._onWinResize = () => this._updateNarrow();
    window.addEventListener("resize", this._onWinResize);
    this._ro.observe(this);
  }
  disconnectedCallback() {
    super.disconnectedCallback();
    this._startEnde();
    this._echoDetached();
    clearInterval(this._clockT);
    clearInterval(this._alertT);
    fcUnlisten(this._onForecast);
    termUnlisten(this._onTermine);
    lsUnlisten(this._onListen);
    esUnlisten(this._onListen);
    esStop(this);
    msUnlisten(this._onMusik);
    lsStop();
    clearInterval(this._wallT); this._wallT = 0;
    if (this._wallWired) {
      window.removeEventListener("pointerdown", this._onWallAct, true);
      window.removeEventListener("click", this._onWallClick, true);
      window.removeEventListener("keydown", this._onWallAct, true);
      window.removeEventListener("wheel", this._onWallAct, { capture: true });
      this._wallWired = false;
    }
    this._closeBell();
    nfWeg(this);
    if (this._ro) this._ro.disconnect();
    if (this._restObs) this._restObs.disconnect();
    window.removeEventListener("resize", this._onWinResize);
    if (this._sub) { this._sub.then((un) => un && un()).catch(() => {}); this._sub = null; }
    if (this._alSub) { this._alSub.then((un) => un && un()).catch(() => {}); this._alSub = null; }
    if (this._clSub) { this._clSub.then((un) => un && un()).catch(() => {}); this._clSub = null; }
    if (window.__hvEmbed && window.__hvEmbed.owner === this) window.__hvEmbed = null;
  }

  _updateNarrow() {
    // Ältere HA-Versionen melden bei ausgeblendeter Seitenleiste „narrow“; das Layout richtet sich nach der Breite
    const n = (this._narrowProp && !this._sbHidden()) || this.clientWidth < 760;
    // Seitenfüllend: Höhe = sichtbarer Bereich ab Oberkante des Panels
    const top = `${Math.max(0, Math.round(this.getBoundingClientRect().top + window.scrollY))}px`;
    if (this._top !== top) { this._top = top; this.style.setProperty("--hv-top", top); }
    // Feste Navigationsleiste: an Lage und Breite des Panels ausrichten (z. B. neben der HA-Seitenleiste)
    if (n) {
      const r = this.getBoundingClientRect();
      const left = `${Math.round(r.left)}px`, width = `${Math.round(r.width || window.innerWidth)}px`;
      if (this._railLeft !== left) { this._railLeft = left; this.style.setProperty("--hv-rail-left", left); }
      if (this._railWidth !== width) { this._railWidth = width; this.style.setProperty("--hv-rail-width", width); }
    }
    if (n !== this._isNarrow) {
      this._isNarrow = n;
      const app = this.shadowRoot.querySelector(".app");
      if (app) app.classList.toggle("narrow", n);
      if (this._extEl) this._extEl.narrow = n;
      if (app && this._view !== "extern") { this._dirty = true; this._schedule(); }
    }
    // Schwelle „großer Monitor“ überschritten: klappbare Bereiche neu aufbauen (dort immer offen)
    const w = weit();
    if (this._isWide !== undefined && w !== this._isWide && this._view !== "extern") { this._dirty = true; this._schedule(); }
    this._isWide = w;
    this._updateW2();
  }

  /** Großer Monitor (Seiten zweispaltig, CSS `.w2` in stile.js): Breite des Inhaltsbereichs samt Rand ab 1550 px,
   *  also etwa 1500 px nutzbar. Gemessen mit Bildlaufleiste, damit das Umschalten nicht hin und her springt. */
  _updateW2() {
    const app = this.shadowRoot && this.shadowRoot.querySelector(".app"), main = app && app.querySelector(".main");
    if (!main) return;
    const w2 = !this._isNarrow && main.offsetWidth >= W2_AB;
    this._isW2 = w2;
    if (app.classList.contains("w2") !== w2) app.classList.toggle("w2", w2);
    this._updateForm(app);
    // Neue Designs bauen am großen Monitor andere Spalten (gross und rechtsFrei in design-seiten.js)
    if (dzVeraltet(this)) { this._dirty = true; this._schedule(); }
  }

  /** Form des Panels (formKlassen in design.js). Wird es nur niedriger (Bildschirmtastatur), bleibt der Aufbau stehen. */
  _updateForm(app) {
    const W = this.clientWidth, H = this.clientHeight, narrow = this._isNarrow;
    if (!W || (this._formVon && W === this._formVon.W && H <= this._formVon.H && narrow === this._formVon.narrow)) return;
    this._formVon = { W, H, narrow };
    const f = formKlassen(this);
    if (f === this._form) return;
    for (const k of ["f-hoch", "f-mittel", "f-breit"]) app.classList.toggle(k, f.split(" ").includes(k));
    this._form = f;
    if (this._view !== "extern") { this._dirty = true; this._schedule(); }
  }

  _subscribe() {
    if (!this._hass || !this._hass.connection) return;
    this._sub = this._hass.connection
      .subscribeMessage((msg) => {
        // Neue Version installiert (auch ohne Neustart von Home Assistant): Hinweis mit Knopf „Neu laden“
        if (msg.version && msg.version !== this._serverVersion) {
          const first = !this._serverVersion;
          this._serverVersion = msg.version;
          if (!first && msg.version !== VERSION) { this._dirty = true; this._schedule(); }
        }
        if (msg.maintenance) {
          // Wartungsplaner: neuer Erledigt-Stand (auch von anderen Geräten); gleicher Stand wie nach eigenem Tipp → nichts tun
          const same = JSON.stringify(msg.maintenance) === JSON.stringify(MAINT);
          setMaint(msg.maintenance);
          if (!same && !msg.layout && this._view !== "einstellungen") { this._dirty = true; this._schedule(); }
        }
        if (msg.layout) {
          this._layout = withDefaults(msg.layout);
          this._startCams();
          if (!this._dirtySettings) { this._draft = null; this._dirty = true; this._schedule(); }
          if (this._start && paketDa(this._layout) && !paketHaus(this._layout)) {
            this._start.add("paket");
            paketLaden(this._hass, this._layout).then(() => this._startDa("paket"));
          }
          this._startDa("layout");
        }
      }, { type: `${DOMAIN}/subscribe` })
      .catch((err) => {
        console.warn("Haus Visualisierung: Abo fehlgeschlagen", err);
        this._startDa("layout");
        this._dirty = true;
        this._schedule();
      });
    this._alSub = this._hass.connection
      .subscribeMessage((snap) => this._onAlarms(snap), { type: `${DOMAIN}/alarms_subscribe` })
      .catch((err) => console.warn("Haus Visualisierung: Alarmmanager nicht erreichbar", err));
    // Verbundene Geräte: anmelden und Vorgaben des Admins übernehmen
    this._clSub = clientSubscribe(this);
  }

  _applyTheme() {
    const name = this._panel && this._panel.config && this._panel.config.theme;
    const themes = this._hass && this._hass.themes;
    const key = `${name}|${themes && themes.darkMode}|${themes && themes.themes && name && !!themes.themes[name]}`;
    if (key === this._themeKey) return;
    this._themeKey = key;
    for (const p of this._themeProps || []) this.style.removeProperty(p);
    this._themeProps = [];
    if (!name || !themes || !themes.themes || !themes.themes[name]) return;
    let vars = { ...themes.themes[name] };
    if (vars.modes) {
      const m = themes.darkMode ? vars.modes.dark : vars.modes.light;
      vars = { ...vars, ...(m || {}) };
      delete vars.modes;
    }
    for (const [k, v] of Object.entries(vars)) {
      if (typeof v !== "string" && typeof v !== "number") continue;
      this.style.setProperty(`--${k}`, String(v));
      this._themeProps.push(`--${k}`);
    }
    const bg = vars["lovelace-background"];
    if (bg) { this.style.setProperty("--hv-bg", String(bg)); this._themeProps.push("--hv-bg"); }
  }

  get _base() { return `/${(this._panel && this._panel.url_path) || "haus-visualisierung"}`; }

  _tickClock() {
    const r = this.shadowRoot;
    const now = new Date();
    const c = r.querySelector(".clock");
    if (!c) return;
    setText(c, null, now.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" }));
    // Handy: kurzes Datum („Mo., 14. Dez.“), damit Glocke, Hausmodus und Wetter neben die Uhr passen
    setText(r, ".date", now.toLocaleDateString("de-DE", this._isNarrow ? { weekday: "short", day: "numeric", month: "short" } : { weekday: "long", day: "numeric", month: "long" }));
    const hr = now.getHours();
    setText(r, ".greet", hr < 5 ? "Gute Nacht" : hr < 11 ? "Guten Morgen" : hr < 17 ? "Guten Tag" : hr < 22 ? "Guten Abend" : "Gute Nacht");
  }

  /* ---------- Gerüst ---------- */
  _render() {
    setCssRoot(null);  // Stile, die beim Aufbau gebraucht werden, kommen mit pageCss() in den neuen Stand
    const h = this._hass;
    if (this._isNarrow === undefined) this._isNarrow = !!(this._narrowProp && !this._sbHidden()) || (this.clientWidth || window.innerWidth) < 760;
    this._form ??= formKlassen(this);
    this._isWide = weit();
    this._dzGross = this._dzFrei = undefined;  // setzt gross() beim Aufbau einer Seite der neuen Designs
    const L = this._layout;
    let view = this._view || startView(this);
    if (OLD_VIEWS[view]) view = OLD_VIEWS[view];  // /batterien und /wartung sind jetzt die Seite „Pflege“
    const isAdmin = !!(h.user && h.user.is_admin);
    // Erste Einrichtung: Assistent statt Startseite (nur Admins, nicht am Wandpanel)
    if (!this._view && asFirstRun(L, isAdmin) && !this._wallIsOn()) view = "einrichtung";
    if ((view === "einstellungen" || view === "automationen" || view === "einrichtung") && !isAdmin) view = "overview";
    if (view !== "einrichtung") this._as = null;
    const active = view === "raum" ? "overview" : view;

    // Leiste: Energie nur mit Energiedaten, Pflege nur mit Aufgaben oder Batterien (Zahl = fällige Aufgaben + kritische
    // Batterien); Alarme mit dem Zähler der Glocke; Handy: feste Seiten + „Mehr“ (navigation.js)
    const nCare = maintDueCount(L, h) + this._battLists().crit.length;
    const badge = (k) => (k === "pflege" && nCare ? `<i class="nbadge on wbadge">${nCare}</i>` : k === "alarme" ? '<i class="nbadge" data-u="navbadge"></i>' : "");
    const nav = navHTML(h, L, this._model, isAdmin, {
      active, badge, wall: this._wallIsOn(), logo: `${LOGO}<small>v${VERSION}</small>`,
      isLink: (path) => view === "extern" && panelPathOf(path) === this._arg,
    });

    let body;
    try {
      body = this._renderView(view);
    } catch (err) {
      console.error("Haus Visualisierung:", err);
      body = `<div class="empty">${icon("mdi:alert")}Fehler beim Aufbau: ${esc(err.message)}</div>`;
    }

    const old = this.shadowRoot.querySelector(".main");
    const gleich = old && this._lastView === `${view}/${this._arg}`;
    const keepScroll = gleich ? old.scrollTop : 0;
    const blattOffen = gleich && !!this.shadowRoot.querySelector(".msheet.open");  // „Mehr“ bleibt beim Neuaufbau offen
    const blaetter = blattMerken(this, gleich);
    const bilder = gleich ? buehnenBilder(old, L) : null;  // Bilder des 3D-Hauses behalten, sonst flackern sie
    this._lastView = `${view}/${this._arg}`;

    // Glocke: auf der Übersicht in der Kopfzeile, auf Raumseiten im Raumkopf (panel-ansichten.js), sonst schwebend oben rechts
    const bell = ["overview", "raum", "extern", "einrichtung"].includes(view) ? "" : bellHTML(view === "alarme", "float");
    // Alarmanlage: Banner/Vollbild auf jeder Seite, Schild schwebend neben der Glocke (nur wenn nicht unscharf)
    const anHost = view === "extern" ? "" : anHostHTML(this._hass) + (bell ? anBtnHTML(this._hass, true) : "");
    const verNote = this._serverVersion && this._serverVersion !== VERSION
      ? `<div class="notice">Version ${esc(this._serverVersion)} ist installiert, angezeigt wird noch ${VERSION}. <button class="pbtn sm" data-act="neu-laden">${icon("mdi:refresh")}Neu laden</button></div>` : "";

    const design = designAnwenden(this);
    this.shadowRoot.innerHTML = `<style>${STYLES}</style>${pageCss()}${design}
      <div class="app${L.glass ? " blur" : ""}${this._isNarrow ? " narrow" : ""}${this._sbHidden() ? " sbhide" : ""}${isDense(L) ? " dense" : ""}${this._wallIsOn() && this._wallCfg().big_font ? " big" : ""}${this._isW2 ? " w2" : ""}${this._form ? ` ${this._form}` : ""}">
        <div class="bg"></div>
        ${nav.rail}
        <main class="main${view === "extern" ? " ext" : ""}"><div class="wrap${bell ? " bp" : ""}">${view === "extern" ? "" : verNote}${bell}${anHost}${body}</div></main>
        ${nav.sheet}
      </div>`;
    if (bilder) bilderUebernehmen(this.shadowRoot, L, bilder);
    setCssRoot(this.shadowRoot);
    const main = this.shadowRoot.querySelector(".main");
    if (keepScroll) main.scrollTop = keepScroll;
    if (blattOffen) navSheet(this.shadowRoot, true);
    this._saverMount();
    this._wire(this.shadowRoot);
    esVerlassen(this);
    nfZeigen(this);
    blattHalten(this, blaetter);
    this._restRuhe();
    this._tickClock();
    // Misst (und berechnet damit das Layout) genau einmal, nach allen Änderungen; schaltet auch „w2“ um
    this._updateNarrow();
    if (view === "extern") this._mountExt(this._arg);
    else { this._extEl = null; if (window.__hvEmbed && window.__hvEmbed.owner === this) window.__hvEmbed = null; }
  }

  /** Bisherige Seite unter der Bühne: ihre Animationen laufen nur, solange sie zu sehen ist (Klasse „still“, stile.js). */
  _restRuhe() {
    if (this._restObs) this._restObs.disconnect();
    this._restObs = null;
    const rest = this.shadowRoot.querySelector(".dzrest");
    if (!rest) return;
    this._restObs = new IntersectionObserver((l) => rest.classList.toggle("still", !l[l.length - 1].isIntersecting));
    this._restObs.observe(rest);
  }

  /* ---------- Eingebettete Panels (Solar, Protect …) ---------- */
  /* custom = eigenes Panel (Solar, Protect …), builtin = Dashboard/HA-Seite, frame = nur als Rahmen */
  _embedKind(urlPath) {
    const p = this._hass && this._hass.panels && this._hass.panels[urlPath];
    if (!p || urlPath === panelPathOf(this._base)) return null;
    const pc = p.config && p.config._panel_custom;
    if (p.component_name === "custom") {
      if (pc && pc.name && !pc.embed_iframe && (pc.module_url || pc.js_url)) return "custom";
      return pc && pc.embed_iframe ? "frame" : null;
    }
    if (p.component_name === "iframe") return "frame";
    return "builtin";
  }
  _embeddable(urlPath) { return !!this._embedKind(urlPath); }

  _openLink(path) {
    if (!path) return;
    const up = panelPathOf(path);
    const link = (this._layout.links || []).find((l) => panelPathOf(l.path) === up);
    const mode = link ? linkMode(link) : "theme";
    // Unterseite (z. B. /solar-visualisierung/technik) wird ans eingebettete Panel weitergereicht
    const sub = String(path).replace(/^\/+/, "").split(/[?#]/)[0].split("/").slice(1).filter(Boolean).join("/");
    if (up !== panelPathOf(this._base) && this._embeddable(up) && mode !== "open") this._go(`extern/${encodeURIComponent(up)}${sub ? `/${sub}` : ""}`);
    else this._navigate(path);
  }

  _extRoute() {
    return { prefix: `${this._base}/extern/${this._arg}`, path: this._rest ? `/${this._rest}` : "" };
  }

  async _mountExt(up) {
    const host = this.shadowRoot.querySelector(".extwrap");
    if (!host) return;
    const panel = this._hass.panels && this._hass.panels[up];
    if (!this._embeddable(up)) {
      host.innerHTML = `<div class="glass empty" style="margin:20px">${icon("mdi:puzzle-remove-outline")}Das Panel „${esc(up)}“ lässt sich nicht einbetten${panel ? "" : " (nicht gefunden oder keine Berechtigung)"}.<br><br>
        <button class="pbtn" data-act="nav-raw" data-path="/${esc(up)}">${icon("mdi:open-in-new")}Im eigenen Panel öffnen</button></div>`;
      return;
    }
    this._extCache = this._extCache || new Map();
    const kind = this._embedKind(up);
    const link = (this._layout.links || []).find((l) => panelPathOf(l.path) === up);
    const themed = linkMode(link) !== "embed";
    host.classList.toggle("themed", themed);
    let el = this._extCache.get(up);
    if (!el && kind !== "custom") {
      const tag = `ha-panel-${panel.component_name}`;
      if (kind === "builtin" && customElements.get(tag)) {
        el = document.createElement(tag);              // Dashboard direkt, wie Home Assistant selbst
        this._extCache.set(up, el);
      } else {
        // Seite noch nicht geladen bzw. iFrame-Panel: als Rahmen ohne HA-Seitenleiste
        const fr = document.createElement("iframe");
        fr.className = "extframe";
        fr.title = panel.title || up;
        fr.src = panel.component_name === "iframe" && panel.config && panel.config.url ? panel.config.url : `/${up}${this._rest ? `/${this._rest}` : ""}`;
        const glass = !!this._layout.glass;
        fr.addEventListener("load", () => { if (themed) themeFrame(fr, glass); hideHaChrome(fr); });
        if (this._view !== "extern" || this._arg !== up || !host.isConnected) return;
        installNavGuard();
        window.__hvEmbed = { owner: this, up, base: this._base, active: () => this.isConnected && this._view === "extern" && this._arg === up };
        this._extEl = null;
        host.replaceChildren(fr);
        return;
      }
    }
    if (!el) {
      const pc = panel.config._panel_custom;
      try {
        if (!customElements.get(pc.name)) {
          if (pc.module_url) await import(/^\.\.?\//.test(pc.module_url) ? new URL(pc.module_url, ENTRY_URL).href : pc.module_url);
          else await new Promise((res, rej) => { const sc = document.createElement("script"); sc.src = pc.js_url; sc.onload = res; sc.onerror = rej; document.head.appendChild(sc); });
          await Promise.race([customElements.whenDefined(pc.name), new Promise((_, rej) => setTimeout(() => rej(new Error("Zeitüberschreitung")), 15000))]);
        }
      } catch (err) {
        host.innerHTML = `<div class="glass empty" style="margin:20px">${icon("mdi:alert")}Panel „${esc(panel.title || up)}“ konnte nicht geladen werden: ${esc(err.message || err)}</div>`;
        return;
      }
      el = document.createElement(pc.name);
      this._extCache.set(up, el);
    }
    if (this._view !== "extern" || this._arg !== up || !host.isConnected) return;
    el.panel = panel;
    el.narrow = !!this._isNarrow;
    el.route = this._extRoute();
    el.hass = this._hass;
    installNavGuard();
    window.__hvEmbed = { owner: this, up, base: this._base, active: () => this.isConnected && this._view === "extern" && this._arg === up };
    this._extEl = el;
    if (el.parentNode !== host) host.replaceChildren(el);
    // Hat das Panel beim Einhängen selbst die Adresse geändert, aktuelle Route nachreichen
    const r = this._extRoute();
    if (!el.route || el.route.path !== r.path) el.route = r;
  }

  _renderView(view) {
    const d = isDense(this._layout);
    switch (view) {
      case "raum": return raumSeite(this, this._arg, () => (d ? this._vRoomDense(this._arg) : this._vRoom(this._arg)));
      case "licht": return lichtSeite(this, (titel) => (d ? this._vLightsDense(titel) : this._vLights(titel)));
      case "beschattung": return rolloSeite(this, (titel) => (d ? this._vCoversDense(titel) : this._vCovers(titel)));
      case "klima": return klimaSeite(this, (titel) => (d ? this._vClimateDense(titel) : this._vClimate(titel)));
      case "energie": return energieSeite(this, (titel) => this._vEnergy(titel));
      case "sicherheit": return sicherSeite(this, (titel) => (d ? this._vSecurityDense(titel) : this._vSecurity(titel)));
      case "alarme": return alarmSeite(this, () => this._vAlarme());
      case "pflege": return pflegeSeite(this, () => this._vPflege());
      case "kalender": return kalenderSeite(this, () => kalPageHTML(this));
      case "listen": return esZeigt(this) ? essenSeite(this, (oben) => esPageHTML(this, oben, oben ? "" : ideenHTML(this)))
        : listenSeite(this, (oben) => lsPageHTML(this, "liste" in oben ? oben : { tabs: esTabsHTML(this) }));
      case "musik": return musikSeite(this, () => msPageHTML(this, dsBtnHTML(this._hass, this._layout, true)));
      case "grundriss": return planPageHTML(this);
      case "automationen": return this._hass.user && this._hass.user.is_admin ? automationenSeite(this, () => autoPageHTML(this)) : uebersichtSeite(this, () => this._vOverview());
      case "einstellungen": return this._vSettings();
      case "einrichtung": return this._vAssistent();
      case "extern": return `<div class="extwrap"><div class="extload">${icon("mdi:loading", "spin")}Lade …</div></div>`;
      default: return uebersichtSeite(this, () => this._vOverview());
    }
  }

  _go(sub) {
    sub = sub || "";
    if (this._tag) schliesse(this);  // Tagesrückblick endet beim Verlassen der Seite
    const toSettings = sub.split("/")[0] === "einstellungen";
    if (this._view === "einstellungen" && !toSettings && this._dirtySettings) {
      this._toast("Ungespeicherte Änderungen verworfen");
      this._dirtySettings = false;
    }
    if (!toSettings) this._draft = null;
    // „einstellungen/<reiter>“ wählt den Reiter auch dann, wenn dieselbe Adresse schon einmal offen war
    else { this._setTabArg = null; if (this._view !== "einstellungen") this._setList = true; }  // am Handy mit der Liste beginnen
    this._navigate(sub ? `${this._base}/${sub}` : this._base);
    // Falls Home Assistant die Route nicht zurückmeldet (z. B. im Test), selbst umschalten.
    const [view, arg] = sub.split("/");
    if ((view || null) !== this._view || (arg || null) !== this._arg) {
      this._view = view || null;
      this._arg = arg ? decodeURIComponent(arg) : null;
      this._gp3d = this._gpArt = undefined;
      this._dirty = true;
      this._schedule();
    }
    const m = this.shadowRoot.querySelector(".main");
    if (m) m.scrollTop = 0;
  }
}

export { HausVisualisierungPanel };
