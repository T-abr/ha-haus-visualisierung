/* Haus Visualisierung – Basisklasse für Panel und Karten: Bindungen, sparsame Aktualisierung, Aktionen. */

import { blattAlleZu, blattAuf, blattWeg } from "./blatt.js";
import { dom, entName, esc, icon, isOn, MODE_ICON, MODE_NAME, num, setText, setWidth, UPD, withDefaults } from "./grundlagen.js";
import { buildModel } from "./modell.js";
import { updateTile } from "./aktualisierer.js";
import "./bindungen.js"; // füllt UPD
import { pinOk } from "./pin.js";
import { schieberTouch } from "./regler.js";
import { defCss, useCss } from "./stile.js";

/* Rückmeldung beim Schalten und bei getrennter Verbindung (Kacheln, Knöpfe, Banner) */
const BUSY_MS = 5000;  // so lange darf ein Gerät brauchen, bevor ein Hinweis kommt
const KLICK_MS = 400, FINGER_MS = 1500;  // Neuaufbau warten lassen: so lange nach dem Loslassen auf den Klick, höchstens so lange insgesamt
const VOL_STEP = 2;  // Lautstärke-Stufe in % je Druck auf − / + (wie die Sonos-App)
const HHMM = new Intl.DateTimeFormat("de-DE", { hour: "2-digit", minute: "2-digit" });
const STIL = defCss("rueckmeldung", `
.busy{cursor:progress}
.tile.busy{border-color:rgba(90,160,255,.45);animation:hvbusy 1s ease-in-out infinite alternate}
.tile.busy .tstate{color:var(--hv-accent)}
.gbtn.busy,.mini.busy,.btn.busy{opacity:.55}
@keyframes hvbusy{from{border-color:rgba(90,160,255,.15)}to{border-color:rgba(90,160,255,.6)}}
.toast.warn{border-color:rgba(255,107,91,.55);color:#ffd2cc}
.offbar{position:fixed;top:calc(max(var(--hv-top,0px),var(--safe-area-inset-top,env(safe-area-inset-top,0px))) + 10px);left:50%;transform:translateX(-50%);z-index:45;display:flex;align-items:center;gap:8px;padding:8px 14px;border-radius:12px;
  background:rgba(60,22,20,.94);border:1px solid rgba(255,107,91,.55);color:#ffd2cc;font-size:13px;font-weight:600;box-shadow:0 10px 30px rgba(0,0,0,.4);pointer-events:none;white-space:nowrap}
.offbar ha-icon{--mdc-icon-size:18px;color:var(--hv-alert)}
.offbar.inl{position:static;transform:none;margin:0 0 8px;justify-content:center;box-shadow:none}
:host([data-offline]) [data-u]{filter:grayscale(1);opacity:.5;transition:opacity .3s,filter .3s}
@media (prefers-reduced-motion:reduce){.tile.busy{animation:none}}
`);

/** Ändert der Rollo-Befehl sichtbar etwas? (Stopp oder „öffnen“ bei offenem Rollo nicht – sonst käme „reagiert nicht“.) */
const coverMoves = (st, svc) => !!st && (svc === "open_cover" ? st.state !== "open" : svc === "close_cover" ? st.state !== "closed" : false);

/* ------------------------------------------------------------------------ */
/*  Basisklasse: Bindungen, sparsame Aktualisierung, Aktionen                */
/* ------------------------------------------------------------------------ */
class HvBase extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._layout = withDefaults();
    this._model = null;
    this._binds = new Map();
    this._watchList = [];
    this._pending = new Set();
    this._dirty = true;
    this._raf = 0;
    this._stats = { renders: 0, updates: 0 };
    this._onClick = this._onClick.bind(this);
    this._fingerWeg = this._fingerWeg.bind(this);
    this._onDown = this._onDown.bind(this);
    this._onUp = this._onUp.bind(this);
    this._onChange = this._onChange.bind(this);
    // Feste Funktionen: addEventListener ignoriert dieselbe Funktion beim erneuten Einhängen (Ansichtswechsel im Dashboard
    // hängt Karten ab und wieder an), anonyme Funktionen kämen bei jedem connectedCallback doppelt dazu.
    this._onMove = this._onMove.bind(this);
    this._onMenu = (e) => { const t = e.target.closest("[data-long]"); if (t) { e.preventDefault(); this._longPress(t, e); } };
    // Tastatur: Enter/Leertaste auf fokussierten Kacheln und Zeilen (div/span mit data-act) wirkt wie Antippen
    this._onKey = (e) => {
      if ((e.key !== "Enter" && e.key !== " ") || e.isComposing || e.altKey || e.ctrlKey || e.metaKey) return;
      const t = e.target;
      if (!t || !t.matches || !t.matches('[data-act][tabindex]:not(button,a,input,select,textarea,label)')) return;
      e.preventDefault();
      t.click();
    };
    this._onVis = () => { if (!document.hidden) { this._schedule(); this._camTick(true); } };
  }

  connectedCallback() {
    this._connected = true;
    const r = this.shadowRoot;
    r.addEventListener("click", this._onClick);
    r.addEventListener("click", this._fingerWeg);
    r.addEventListener("pointerdown", this._onDown);
    r.addEventListener("pointerup", this._onUp);
    r.addEventListener("pointercancel", this._onUp);
    r.addEventListener("pointermove", this._onMove);
    r.addEventListener("contextmenu", this._onMenu);
    r.addEventListener("keydown", this._onKey);
    r.addEventListener("change", this._onChange);
    r.addEventListener("input", this._onChange);
    document.addEventListener("visibilitychange", this._onVis);
    this._dirty = true;
    this._schedule();
    this._startCams();
  }

  /** Zeiger bewegt: Langdruck abbrechen, Helligkeit per Wischen. */
  _onMove(e) {
    if (this._downAt && Math.hypot(e.clientX - this._downAt[0], e.clientY - this._downAt[1]) > 12) { this._downAt = null; clearTimeout(this._longT); }
    const dm = this._dim;
    if (!dm) return;
    const dx = e.clientX - dm.x0, dy = e.clientY - dm.y0;
    if (!dm.active && Math.abs(dx) > 10 && Math.abs(dx) > Math.abs(dy)) {
      dm.active = true;
      clearTimeout(this._longT);
      dm.el.classList.add("dragging");
      try { dm.el.setPointerCapture(e.pointerId); } catch (err) { /* egal */ }
    }
    if (dm.active) {
      dm.pct = Math.max(1, Math.min(100, Math.round(dm.pct0 + (dx / dm.w) * 100)));
      setWidth(dm.el.querySelector(".fill"), dm.pct);
      setText(dm.el, ".tstate", `${dm.pct} %`);
    }
  }

  disconnectedCallback() {
    this._connected = false;
    blattAlleZu(this);
    document.removeEventListener("visibilitychange", this._onVis);
    clearTimeout(this._finger);
    this._finger = 0;
    clearInterval(this._camTimer);
    if (this._camObs) this._camObs.disconnect();
    if (this._raf) cancelAnimationFrame(this._raf);
    this._raf = 0;
  }

  set hass(h) {
    const old = this._hass;
    this._hass = h;
    if (!this._connected || !h) return;
    // HA meldet die getrennte Websocket-Verbindung über hass.connected (neues hass-Objekt bei Abbruch und Wiederkehr)
    const off = h.connected === false;
    if (off !== !!this._offline) this._setOffline(off);
    if (this._busy && this._busy.size && (!old || h.states !== old.states)) this._busyCheck(h.states);
    if (!old || h.entities !== old.entities || h.areas !== old.areas || h.devices !== old.devices || h.floors !== old.floors) {
      this._dirty = true;
      this._schedule();
      return;
    }
    if (h.states === old.states) return;
    const s = h.states, o = old.states, w = this._watchList;
    for (let i = 0; i < w.length; i++) if (s[w[i]] !== o[w[i]]) this._pending.add(w[i]);
    if (this._pending.size) this._schedule();
  }
  get hass() { return this._hass; }

  _schedule() {
    if (this._raf || !this._connected) return;
    this._raf = requestAnimationFrame(() => { this._raf = 0; this._flush(true); });
  }

  /** Neuaufbau zurückstellen? Ein Neuaufbau zwischen Antippen und Klick tauscht den Knopf unter dem Finger aus: Der Browser
   *  meldet dann keinen Klick, der Tipp geht verloren. Beim Start wartet das Panel außerdem auf seine ersten Daten (panel.js). */
  _halten() { return !!this._finger; }
  _fingerWeg() {
    if (!this._finger) return;
    clearTimeout(this._finger);
    this._finger = 0;
    if (this._dirty) this._schedule();
  }

  /** leise = aus _schedule: Der Neuaufbau darf warten (_halten), Werte laufen weiter. Direkte Aufrufe bauen sofort neu auf. */
  _flush(leise = false) {
    if (!this._hass) return;
    if (this._dirty && !(leise && this._halten())) {
      this._dirty = this._sofort = false;
      this._pending.clear();
      this._model = buildModel(this._hass, this._layout);
      this._render();
      this._stats.renders++;
      return;
    }
    if (!this._pending.size) return;
    const runs = new Set();
    for (const eid of this._pending) { const l = this._binds.get(eid); if (l) for (const el of l) runs.add(el); }
    this._pending.clear();
    for (const el of runs) if (el.isConnected) { UPD[el.dataset.u].run(el, this); this._stats.updates++; }
  }

  /** Nach jedem Neuaufbau: Bindungen einsammeln und einmal füllen. */
  _wire(root) {
    this._binds = new Map();
    this._binden(root);
    root.querySelectorAll("input[type=range]").forEach(schieberTouch);
    // Lichtzeilen: waagerechtes Wischen dimmt, die Seite darf dabei nicht scrollen
    root.querySelectorAll("[data-dim]").forEach((el) => {
      if (el._dimT) return;
      el._dimT = true;
      el.addEventListener("touchmove", (e) => { if (this._dim && this._dim.active && e.cancelable) e.preventDefault(); }, { passive: false });
    });
    this._observeCams(root);
    if (this._offline) this._offBar();
  }

  /** Bindungen unter root dazunehmen und einmal füllen (auch für Ansichten, die ohne Neuaufbau der Seite dazukommen). */
  _binden(root) {
    root.querySelectorAll("[data-u]").forEach((el) => {
      const u = UPD[el.dataset.u];
      if (!u) return;
      for (const eid of u.watch(el, this)) {
        let l = this._binds.get(eid);
        if (!l) this._binds.set(eid, (l = []));
        l.push(el);
      }
      u.run(el, this);
    });
    this._watchList = [...this._binds.keys()];
  }

  /* ---------- Verbindung zu Home Assistant getrennt: Banner, Werte abgegraut, nichts schalten ---------- */
  _setOffline(off) {
    this._offline = off;
    if (off) this._offSince = this._offSince || new Date();
    else this._offSince = null;
    this.toggleAttribute("data-offline", off);
    if (off) { this._offBar(); return; }
    const b = this.shadowRoot.querySelector(".offbar");
    if (b) b.remove();
  }

  _offBar() {
    useCss(STIL);
    const r = this.shadowRoot;
    let b = r.querySelector(".offbar");
    if (!b) {
      b = document.createElement("div");
      b.setAttribute("role", "status");
      // Panel: oben über allem (auch über dem Bildschirmschoner); Dashboard-Karte: Zeile in der Karte
      const card = r.querySelector(".app") ? null : r.querySelector("ha-card");
      b.className = card ? "offbar inl" : "offbar";
      if (card) card.prepend(b); else r.appendChild(b);
    }
    const txt = `Verbindung getrennt, Stand ${HHMM.format(this._offSince || new Date())}`;
    if (b.dataset.txt !== txt) { b.dataset.txt = txt; b.innerHTML = `${icon("mdi:lan-disconnect")}<span>${esc(txt)}</span>`; }
  }

  /* ---------- Schalten: Kachel zeigt „schaltet …“, bis sich der Zustand ändert; nach BUSY_MS oder bei Fehler ein Hinweis ---------- */
  _busyOn(el, eids, txt) {
    useCss(STIL);
    if (!this._busy) this._busy = new Map();
    const prev = this._busy.get(el);
    if (prev) clearTimeout(prev.timer);
    const S = this._hass.states;
    this._busy.set(el, { eids, snap: eids.map((e) => S[e]), timer: setTimeout(() => this._busyOff(el, "slow"), BUSY_MS) });
    el.classList.add("busy");
    setText(el, ".tstate", txt || "schaltet …");
  }

  _busyCheck(S) {
    for (const [el, b] of this._busy) if (b.eids.some((e, i) => S[e] !== b.snap[i])) this._busyOff(el);
  }

  /** Markierung entfernen; why: "slow" (keine Reaktion) oder Fehlertext → Hinweis. */
  _busyOff(el, why) {
    const b = this._busy && this._busy.get(el);
    if (!b) return;
    clearTimeout(b.timer);
    this._busy.delete(el);
    el.classList.remove("busy");
    // Anzeige wiederherstellen (bei Zustandsänderung erledigt das die normale Aktualisierung gleich danach)
    if (why && el.isConnected && el.dataset.u && UPD[el.dataset.u]) UPD[el.dataset.u].run(el, this);
    if (!why) return;
    const h = this._hass, n = b.eids.length;
    const wer = n === 1 ? `„${entName(h, b.eids[0])}“` : `${n} Geräte`;
    if (why === "slow") this._toast(`${wer} ${n === 1 ? "reagiert" : "reagieren"} nicht – bitte Gerät prüfen`, true);
    else this._toast(`${wer}: Schalten fehlgeschlagen – ${why}`, true);
  }

  /* ---------- Kamera-Standbilder: nur sichtbare, nur bei sichtbarem Tab ---------- */
  _startCams() {
    clearInterval(this._camTimer);
    const sec = Math.max(3, this._layout.camera_interval || 10);
    this._camTimer = setInterval(() => this._camTick(false), sec * 1000);
  }
  _observeCams(root) {
    if (this._camObs) this._camObs.disconnect();
    this._camVisible = new Set();
    const imgs = root.querySelectorAll("img[data-cam]");
    if (!imgs.length) return;
    this._camObs = new IntersectionObserver((ents) => {
      for (const e of ents) {
        if (e.isIntersecting) { this._camVisible.add(e.target); this._loadCam(e.target); } else this._camVisible.delete(e.target);
      }
    });
    imgs.forEach((i) => this._camObs.observe(i));
  }
  _camTick() {
    if (document.hidden || !this._camVisible) return;
    for (const img of this._camVisible) if (img.isConnected) this._loadCam(img);
  }
  _loadCam(img) {
    const st = this._hass && this._hass.states[img.dataset.cam];
    if (!st || !st.attributes.access_token || img._loading) return;
    img._loading = true;
    const url = `/api/camera_proxy/${st.entity_id}?token=${st.attributes.access_token}&t=${Date.now()}`;
    const pre = new Image();
    pre.onload = () => { img.src = url; img.classList.add("ready"); img._loading = false; };
    pre.onerror = () => { img._loading = false; };
    pre.src = url;
  }

  /* ---------- Bedienung ---------- */
  _onDown(e) {
    clearTimeout(this._finger);
    this._finger = setTimeout(this._fingerWeg, FINGER_MS);
    const t = e.target.closest("[data-long]");
    if (!t || e.target.closest("button, input")) return;
    if (t.dataset.dim) {
      const f = t.querySelector(".fill");
      this._dim = { el: t, x0: e.clientX, y0: e.clientY, w: t.offsetWidth || 200, pct0: (f && f._w) || 0, pct: 0, active: false };
    }
    this._downAt = [e.clientX, e.clientY];
    clearTimeout(this._longT);
    const at = { clientX: e.clientX, clientY: e.clientY };
    this._longT = setTimeout(() => { this._suppress = true; this._longPress(t, at); }, 550);
  }
  /** Langer Tipp: Detaildialog; im Grundriss (data-long="gp") das Menü des Raums, am Raumschild (data-long="raum") die Seite des Raums */
  _longPress(t, at) {
    if (t.dataset.long === "gp") { this._pressAt = at; this._action("gp-menu", t); }
    else if (t.dataset.long === "raum") this._go(`raum/${t.dataset.area}`);
    else this._more(t.dataset.eid);
  }
  _onUp(e) {
    // Der Klick kommt gleich nach dem Loslassen; bei „pointercancel“ (Scrollen) kommt keiner
    if (e.type === "pointercancel") this._fingerWeg();
    else if (this._finger) { clearTimeout(this._finger); this._finger = setTimeout(this._fingerWeg, KLICK_MS); }
    clearTimeout(this._longT);
    this._downAt = null;
    const dm = this._dim;
    this._dim = null;
    if (dm && dm.active) {
      dm.el.classList.remove("dragging");
      this._suppress = true;
      setTimeout(() => { this._suppress = false; }, 400);
      this._call("light", "turn_on", { entity_id: dm.el.dataset.eid, brightness_pct: dm.pct });
    }
  }

  _onClick(e) {
    if (this._suppress) { this._suppress = false; e.preventDefault(); return; }
    const t = e.target.closest("[data-act]");
    if (!t || t.dataset.act === "noop") return;
    if (t.dataset.act === "confirm-ok" || t.dataset.act === "confirm-cancel") { this._closeConfirm(t.dataset.act === "confirm-ok"); return; }
    // „always“: Rückfrage auch ohne Abfrage beim Schnellzugriff (z. B. Hauptventil schließen)
    if (t.dataset.confirm && (this._layout.confirm_quick !== false || t.dataset.confirm === "always")) { this._askConfirm(t); return; }
    // Verlangt die Aktion selbst einen Neuaufbau, kommt er auch beim Start gleich; ein schon wartender wartet weiter
    const vorher = this._dirty;
    this._dirty = false;
    try { this._action(t.dataset.act, t, e); }
    finally { if (this._dirty) this._sofort = true; else this._dirty = vorher; }
  }

  /* ---------- Abfrage vor dem Ausführen (Schnellzugriff) ---------- */
  _askConfirm(t) {
    const h = this._hass, act = t.dataset.act;
    const eids = (t.dataset.eids || "").split(",").filter(Boolean);
    let title = "Wirklich ausführen?", text = "", ok = "Ausführen", ic = "mdi:help-circle-outline";
    if (act === "lights-off") {
      const n = eids.filter((e) => isOn(h.states[e])).length;
      if (!n) { this._toast("Alle Lichter sind bereits aus"); return; }
      title = "Alle Lichter ausschalten?"; text = `${n} ${n === 1 ? "Licht ist" : "Lichter sind"} gerade an.`; ok = "Ausschalten"; ic = "mdi:lightbulb-off-outline";
    } else if (act === "list-covers") {
      const open = t.dataset.svc === "open_cover";
      title = open ? "Alle Rollos öffnen?" : "Alle Rollos schließen?";
      text = `${eids.length} ${eids.length === 1 ? "Rollo" : "Rollos"} im ganzen Haus.`; ok = open ? "Öffnen" : "Schließen"; ic = open ? "mdi:window-shutter-open" : "mdi:window-shutter";
      if (t.dataset.ctitle) { title = t.dataset.ctitle; text = t.dataset.ctext || ""; }
    } else if (act === "hm-set") {
      const md = t.dataset.mode, arm = (this._layout.house_mode.arm || {})[md];
      title = `Hausmodus „${MODE_NAME[md]}“?`; ok = "Umschalten"; ic = MODE_ICON[md];
      text = { arm_away: "Die Alarmanlage wird scharf geschaltet (abwesend).", arm_night: "Die Alarmanlage wird scharf geschaltet (Nacht).", arm_vacation: "Die Alarmanlage wird scharf geschaltet (Urlaub).", arm_home: "Die Alarmanlage wird scharf geschaltet (zuhause)." }[arm] || "";
    } else if (act === "valve-close") {
      title = "Hauptventil schließen?"; text = `${entName(h, t.dataset.eid)} sperrt das Wasser im ganzen Haus, bis es wieder geöffnet wird.`; ok = "Schließen"; ic = "mdi:valve-closed";
    } else if (act === "ls-del") {
      title = "Zettel entfernen?"; text = `„${t.dataset.text || ""}“ verschwindet von der Pinnwand.`; ok = "Entfernen"; ic = "mdi:pin-off-outline";
    } else if (act === "run" && /^(input_)?button\./.test(t.dataset.eid)) {
      title = `„${entName(h, t.dataset.eid)}“ drücken?`; ok = "Drücken"; ic = "mdi:gesture-tap-button";
    } else if (act === "run") {
      const script = dom(t.dataset.eid) === "script";
      title = `${script ? "Skript" : "Szene"} „${entName(h, t.dataset.eid)}“ ausführen?`; ok = "Ausführen"; ic = script ? "mdi:script-text-play" : "mdi:palette";
    }
    // Eigene Rückfrage am Knopf (data-ctitle, data-ctext, data-cok, data-cicon), z. B. Filter der Lüftung in der Wartung
    if (t.dataset.ctitle && act !== "list-covers") { title = t.dataset.ctitle; text = t.dataset.ctext || ""; ok = t.dataset.cok || ok; ic = t.dataset.cicon || ic; }
    this._closeConfirm(false);
    this._confirmFor = t;
    const m = document.createElement("div");
    m.className = "mbg";
    m.innerHTML = `<div class="modal glass" role="dialog" aria-modal="true"><span class="mic">${icon(ic)}</span>
      <div class="mt">${esc(title)}</div>${text ? `<div class="mx">${esc(text)}</div>` : ""}
      <div class="mb"><button class="pbtn" data-act="confirm-cancel">Abbrechen</button><button class="pbtn primary" data-act="confirm-ok">${esc(ok)}</button></div></div>`;
    m.addEventListener("click", (ev) => { if (ev.target === m) this._closeConfirm(false); });
    // Eingabetaste führt aus; steht der Fokus auf einem der beiden Knöpfe, drückt sie diesen
    const taste = (ev) => { if (ev.key !== "Enter" || m.contains(this.shadowRoot.activeElement)) return false; this._closeConfirm(true); return true; };
    this._confirmEl = m;
    blattAuf(this, m, { zu: () => this._closeConfirm(false), taste });
    const b = m.querySelector('[data-act="confirm-ok"]');
    if (b) b.focus();
  }

  _closeConfirm(run) {
    blattWeg(this, this._confirmEl);
    this._confirmEl = null;
    const t = this._confirmFor;
    this._confirmFor = null;
    if (run && t) this._action(t.dataset.act, t);
  }

  _onChange(e) {
    const t = e.target;
    if (t.dataset && t.dataset.bri && e.type === "change") {
      this._call("light", "turn_on", { entity_id: t.dataset.bri, brightness_pct: Number(t.value) });
    }
    // Quelle eines Media-Players (Seite „Musik“)
    if (t.dataset && t.dataset.msSrc && e.type === "change") {
      this._call("media_player", "select_source", { entity_id: t.dataset.msSrc, source: t.value });
    }
  }

  /**
   * Lautstärke − / + (Raumkachel, Seite „Musik“): eine Stufe je Druck. data-vol = Player, bei Gruppen durch Komma
   * getrennt (alle auf den gemeinsamen Mittelwert ± Stufe). Schnell hintereinander zählt vom zuletzt gesetzten Wert,
   * nicht vom noch alten Zustand, damit kein Druck verloren geht; die Anzeige daneben folgt sofort.
   */
  _volStep(t) {
    const key = t.dataset.vol || "", ids = key.split(",").filter(Boolean), now = Date.now();
    const pend = (this._volPend ||= {})[key];
    let cur;
    if (pend && now - pend.t < 2500) cur = pend.v;
    else {
      const v = ids.map((e) => Number(((this._hass.states[e] || {}).attributes || {}).volume_level)).filter((x) => Number.isFinite(x));
      if (!v.length) return;
      cur = Math.round((v.reduce((a, b) => a + b, 0) / v.length) * 100);
    }
    const n = Math.max(0, Math.min(100, cur + Math.sign(Number(t.dataset.d) || 0) * VOL_STEP));
    this._volPend[key] = { v: n, t: now };
    const box = t.closest(".msvol, .mvol");
    // _pend: Aktualisierer überschreiben die Anzeige erst, wenn der neue Zustand da sein kann
    if (box) { box._pend = now; setText(box, ".msvv, .mvv", `${n} %`); }
    if (n !== cur || !pend) this._call("media_player", "volume_set", { entity_id: ids.length > 1 ? ids : ids[0], volume_level: n / 100 });
  }

  _more(entityId) {
    if (!entityId) return;
    this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true }));
  }

  _navigate(path) {
    history.pushState(null, "", path);
    window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
  }

  /**
   * Dienst aufrufen. Mit el (Kachel oder Knopf) zeigt es „schaltet …“, bis sich ein Zustand von data.entity_id ändert;
   * txt ersetzt den Text. Ohne Verbindung wird nichts geschickt (HA würde es sonst nach der Wiederkehr nachholen).
   */
  async _call(domain, service, data, el, txt) {
    if (this._offline) { this._toast("Keine Verbindung zu Home Assistant – nichts geschaltet", true); return false; }
    const eids = el ? [].concat((data && data.entity_id) || []) : [];
    if (eids.length) this._busyOn(el, eids, txt);
    try { await this._hass.callService(domain, service, data); return true; }
    catch (err) {
      const msg = err && err.message ? err.message : String(err);
      if (eids.length && this._busy && this._busy.has(el)) this._busyOff(el, msg);
      else this._toast(`Fehler: ${msg}`, true);
      return false;
    }
  }

  _toast(msg, warn) {
    const r = this.shadowRoot;
    let t = r.querySelector(".toast");
    if (!t) { t = document.createElement("div"); t.className = "toast"; r.appendChild(t); }
    if (warn) useCss(STIL);
    t.classList.toggle("warn", !!warn);
    t.setAttribute("role", warn ? "alert" : "status");
    t.textContent = msg;
    clearTimeout(this._toastT);
    this._toastT = setTimeout(() => t.remove(), 3500);
  }

  _toggleList(eids, el) {
    const h = this._hass;
    const anyOn = eids.some((e) => isOn(h.states[e]));
    const byDomain = {};
    for (const e of eids) (byDomain[dom(e)] = byDomain[dom(e)] || []).push(e);
    const groups = Object.entries(byDomain);
    // Knopf nur an einem Aufruf markieren (alle Geräte der Liste), sonst überschreibt der zweite den ersten
    if (el && groups.length > 1 && !this._offline) this._busyOn(el, eids);
    for (const [d, list] of groups) this._call(d === "light" ? "light" : "homeassistant", anyOn ? "turn_off" : "turn_on", { entity_id: list }, groups.length === 1 ? el : null);
  }

  _action(act, t) {
    const h = this._hass;
    const eid = t.dataset.eid;
    const tile = t.closest(".tile, .vchip") || t;  // zeigt „schaltet …“
    switch (act) {
      case "more": this._more(eid); break;
      case "toggle": {
        const d = dom(eid);
        this._call(["light", "switch", "fan", "input_boolean", "siren"].includes(d) ? d : "homeassistant", "toggle", { entity_id: eid }, tile);
        break;
      }
      case "run": {
        const d = dom(eid);
        const svc = d === "button" || d === "input_button" ? "press" : "turn_on";
        this._call(d, svc, { entity_id: eid }, tile, "startet …");
        t.classList.remove("flash"); void t.offsetWidth; t.classList.add("flash");
        setTimeout(() => t.classList.remove("flash"), 800);
        break;
      }
      case "cover": this._call("cover", t.dataset.svc, { entity_id: eid }, coverMoves(h.states[eid], t.dataset.svc) ? tile : null); break;
      case "select-opt": // Lüfter (fan, Lüftung): Voreinstellung bzw. „aus“
        if (dom(eid) === "fan") { if (t.dataset.opt === "aus") this._call("fan", "turn_off", { entity_id: eid }, isOn(h.states[eid]) ? t : null); else this._call("fan", "set_preset_mode", { entity_id: eid, preset_mode: t.dataset.opt }, (h.states[eid] || {}).attributes?.preset_mode !== t.dataset.opt || !isOn(h.states[eid]) ? t : null); }
        else this._call(dom(eid), "select_option", { entity_id: eid, option: t.dataset.opt }, (h.states[eid] || {}).state !== t.dataset.opt ? t : null);
        break;
      case "num-step": {
        const st = h.states[eid], v = num(st);
        if (v === null) break;
        const a = st.attributes, nv = Math.min(a.max ?? 100, Math.max(a.min ?? 0, v + Number(t.dataset.step)));
        this._call(dom(eid), "set_value", { entity_id: eid, value: nv }, nv !== v ? tile : null);
        break;
      }
      case "clim": {
        const st = h.states[eid];
        if (!st) return;
        const stepSize = st.attributes.target_temp_step || (dom(eid) === "water_heater" ? 1 : 0.5);
        const cur = st.attributes.temperature;
        if (cur == null) { this._more(eid); return; }
        const v = Math.round((cur + Number(t.dataset.step) * stepSize) * 10) / 10;
        const min = st.attributes.min_temp ?? -100, max = st.attributes.max_temp ?? 100;
        const nv = Math.min(max, Math.max(min, v));
        this._call(dom(eid), "set_temperature", { entity_id: eid, temperature: nv }, nv !== cur ? tile : null);
        break;
      }
      case "media": this._call("media_player", t.dataset.svc, { entity_id: eid }); break;
      case "vol": this._volStep(t); break;
      case "lock": {
        const st = h.states[eid];
        if (isOn(st)) { this._call("lock", "lock", { entity_id: eid }, tile, "verriegelt …"); break; }
        if (tile.dataset.confirm === "1") {
          tile.dataset.confirm = "";
          pinOk(this, "door", `${entName(h, eid)} entriegeln`).then((ok) => { if (ok) this._call("lock", "unlock", { entity_id: eid }, tile, "entriegelt …"); });
        } else {
          tile.dataset.confirm = "1";
          updateTile(tile, this);
          setTimeout(() => { tile.dataset.confirm = ""; if (tile.isConnected) updateTile(tile, this); }, 3500);
        }
        break;
      }
      case "area-lights": {
        if (t.closest(".damals")) { this._toast("Im Rückblick wird nichts geschaltet"); break; }  // design-tag.js
        const a = this._model.areas.get(t.dataset.area);
        if (a && a.lights.length) this._toggleList(a.lights, t);
        break;
      }
      case "area-covers": {
        const a = this._model.areas.get(t.dataset.area);
        if (a && a.covers.length) this._call("cover", t.dataset.svc, { entity_id: a.covers }, a.covers.some((e) => coverMoves(h.states[e], t.dataset.svc)) ? t : null);
        break;
      }
      case "list-lights": this._toggleList((t.dataset.eids || "").split(",").filter(Boolean), t); break;
      case "lights-off": {
        const list = (t.dataset.eids || "").split(",").filter((e) => e && isOn(h.states[e]));
        if (list.length) this._call("light", "turn_off", { entity_id: list }, t);
        break;
      }
      case "list-covers": {
        const list = (t.dataset.eids || "").split(",").filter(Boolean);
        if (list.length) this._call("cover", t.dataset.svc, { entity_id: list }, list.some((e) => coverMoves(h.states[e], t.dataset.svc)) ? t : null);
        break;
      }
      default: this._actionExtra && this._actionExtra(act, t);
    }
  }
}

export { HvBase };
