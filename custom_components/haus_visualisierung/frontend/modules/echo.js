/* Haus Visualisierung – Echo-Modus: hält das Panel im Browser Silk eines Amazon Echo Show offen.
 * Der Echo kehrt sonst nach einer Weile zur Alexa-Startseite zurück. Gegenmittel, alle nur auf Geräten mit Echo-Modus:
 * - stumme Audio-Schleife (Silk bleibt im Vordergrund, solange „Musik“ läuft; startet erst nach einer Berührung),
 * - Neuladen, wenn die Seite hing, und einmal nachts.
 * Für jedes Wandpanel (auch ohne Echo-Modus) gilt das Neuverbinden nach einem Neustart oder Update von Home Assistant
 * (_reconnectTick): ohne Verbindung fragt die Seite mit wachsendem Abstand (5 s … 60 s) bei Home Assistant nach und
 * lädt erst neu, wenn es wieder antwortet, die Seite sich aber nicht binnen 30 s von selbst verbunden hat. So landet
 * der Browser nie auf seiner Fehlerseite (dort liefe kein Code mehr, der es erneut versucht). Meldet Home Assistant
 * eine neue Version der Integration, lädt das Wandpanel sie von selbst (einmal je Version).
 * Gegen Einbrennen sorgt der Bildschirmschoner (mit Fotos), daher keine eigene Pixelverschiebung.
 * Ob ein Gerät ein Echo ist, gilt je Browser (localStorage „hv-echo“, auch per Adresse ?echo=1 bzw. =0). Ohne eigene
 * Wahl gilt der Browser Silk (Amazon) als Echo: Echo- und Wandpanel-Modus sind dort von selbst an, der Schalter wirkt weiter.
 * Diagnose (warum beendet sich Silk?): das Gerät meldet ins Protokoll der Geräteliste (Backend: clients.py, client_log),
 * wie die Seite startete (neu geöffnet oder neu geladen samt Grund) und was es zuletzt davor tat (Takt alle 5 s in
 * localStorage „hv-echo-alive“), dazu verdeckte Zeiten und angehaltene Audio-Schleife.
 * Erweitert (02.12.): wie lange die Seite lief, ob Silk sie eingefroren (Page Lifecycle „freeze“/„resume“) oder
 * verworfen hat (document.wasDiscarded), Takt-Lücken ab 15 s, Netz weg/da, Fehler der Audio-Schleife und das
 * Speicherlimit der Seite.
 * Erweitert (03.12.): Hängt Home Assistant das Panel aus (Ladekreis in der Mitte, z. B. beim Neuaufbau der Panels), stehen
 * Takt und Neuverbinden still; das steht jetzt im Protokoll und beim nächsten Start („ausgehängt“). Ungesendete Einträge
 * liegen in localStorage „hv-echo-q“ und überstehen so ein Neuladen. Verdeckt/eingefroren/ohne Netz steht auch nach einem
 * Neuladen von Hand dabei, wenn es mehr als 10 s davor begann. */

import { DOMAIN, VERSION } from "./version.js";
import { clientId } from "./verbunden.js";
import { NAV } from "./grundlagen.js";

const KEY = "hv-echo", Q_KEY = "hv-echo-q", RELOAD_KEY = "hv-echo-reload", ALIVE_KEY = "hv-echo-alive", WHY_KEY = "hv-echo-why", VER_KEY = "hv-reload-version";
const UP_WAIT_MS = 30e3;       // Home Assistant antwortet wieder, Seite seit so langer Zeit nicht verbunden: neu laden
const PROBE_MS = [5e3, 60e3];  // Abstand der Nachfrage bei Home Assistant: von 5 s verdoppelt bis höchstens 60 s
const PROBE_TIMEOUT_MS = 8e3;
const STALL_MS = 60e3;         // so lange kein Takt (Seite eingefroren), dann neu laden
const MIN_GAP_MS = 300e3;      // höchstens alle 5 Minuten neu laden (keine Schleife bei dauerhaft fehlendem Netz)
const NIGHT = [3 * 60 + 30, 3 * 60 + 40]; // nächtliches Neuladen 3:30–3:40 (einmal je Nacht)
const GAP_LOG_MS = 15e3;       // Takt-Lücke ab dieser Länge ins Protokoll (Takt alle 5 s; gedrosselt oder kurz eingefroren)
const GAP_LOG_EVERY = 600e3;   // Takt-Lücken höchstens alle 10 min melden
const PAGE_T0 = Date.now();    // Start dieser Seite (für „lief … lang“)
const MARK_MIN_MS = 10e3;      // Neuladen von Hand: Verdeckt/Eingefroren/Netz nur, wenn es so lange vorher begann (sonst Teil des Neuladens)

/** Ist dieser Browser ein Echo? ?echo=1 schaltet ein (und den Wandpanel-Modus mit), ?echo=0 aus; ohne Wahl: Silk erkannt. */
function echoFlag() {
  try {
    const q = new URLSearchParams(location.search).get("echo");
    if (q !== null) {
      const v = q !== "0" && q !== "false";
      localStorage.setItem(KEY, v ? "1" : "0");
      if (v) localStorage.setItem("hv-wallpanel", "1");
      return v;
    }
    const s = localStorage.getItem(KEY);
    return s === null ? isSilk() : s === "1";
  } catch (err) { return false; }
}

function echoStore(on) {
  try { localStorage.setItem(KEY, on ? "1" : "0"); } catch (err) { /* egal */ }
}

/** Läuft der Browser auf einem Echo bzw. Fire-Gerät (Silk)? Schaltet ohne eigene Wahl Echo- und Wandpanel-Modus ein. */
const isSilk = () => /\bSilk\//.test(navigator.userAgent || "");

/** Fast stille WAV-Datei (1 s, 8 kHz, 8 Bit) mit leisem Rauschen von ±1 Stufe: echte Stille erkennt manches System als „keine Wiedergabe“. */
function silentWav() {
  const n = 8000, buf = new ArrayBuffer(44 + n), v = new DataView(buf);
  const str = (o, s) => [...s].forEach((c, i) => v.setUint8(o + i, c.charCodeAt(0)));
  str(0, "RIFF"); v.setUint32(4, 36 + n, true); str(8, "WAVE"); str(12, "fmt ");
  v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, 8000, true); v.setUint32(28, 8000, true); v.setUint16(32, 1, true); v.setUint16(34, 8, true);
  str(36, "data"); v.setUint32(40, n, true);
  for (let i = 0; i < n; i++) v.setUint8(44 + i, 128 + (i % 2 ? 1 : -1) * (Math.random() < 0.5 ? 1 : 0));
  return URL.createObjectURL(new Blob([buf], { type: "audio/wav" }));
}

/** Liegt die Uhrzeit im Fenster fürs nächtliche Neuladen? */
const inNightReload = (d) => { const t = d.getHours() * 60 + d.getMinutes(); return t >= NIGHT[0] && t < NIGHT[1]; };

/** Antwortet Home Assistant? Jede HTTP-Antwort unter 500 zählt (Adresse ohne Anmeldung; /api/ würde Home Assistant
 *  als fehlgeschlagenen Anmeldeversuch melden), Netzfehler oder 5xx (Proxy vor dem noch startenden Home Assistant) nicht. */
async function haErreichbar() {
  const ctl = typeof AbortController === "function" ? new AbortController() : null;
  const t = ctl && setTimeout(() => ctl.abort(), PROBE_TIMEOUT_MS);
  try {
    const r = await fetch(`/auth/providers?hv=${Date.now()}`, { cache: "no-store", credentials: "omit", signal: ctl ? ctl.signal : undefined });
    return r.status < 500;
  } catch (err) { return false; } finally { clearTimeout(t); }
}

/* ---------- Diagnose ---------- */
const VIEW_TXT = { "": "Übersicht", ...Object.fromEntries(NAV), batterien: "Pflege", wartung: "Pflege" };
const hhmm = (ts) => new Date(ts).toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
const dur = (ms) => (ms < 90e3 ? `${Math.round(ms / 1000)} s` : ms < 5400e3 ? `${Math.round(ms / 60e3)} min` : `${(ms / 3600e3).toFixed(1).replace(".", ",")} h`);
const heapMB = () => { const m = performance && performance.memory; return m && m.usedJSHeapSize ? Math.round(m.usedJSHeapSize / 1048576) : null; };
const heapLimitMB = () => { const m = performance && performance.memory; return m && m.jsHeapSizeLimit ? Math.round(m.jsHeapSizeLimit / 1048576) : null; };
const lsGet = (k) => { try { return localStorage.getItem(k); } catch (err) { return null; } };
const lsSet = (k, v) => { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (err) { /* egal */ } };
let started = false; // Start-Eintrag nur einmal je Seitenaufruf
const panelSeg = () => location.pathname.split("/")[1] || ""; // Dashboard-Teil der Adresse (ohne Ansicht)
let sending = false; // gerade ein client_log unterwegs (je Seite, auch wenn das Panel neu eingehängt wird)

/** Warteschlange ungesendeter Einträge, in localStorage: übersteht ein Neuladen (z. B. Einträge ohne Verbindung). */
function qGet() { try { const q = JSON.parse(lsGet(Q_KEY) || "[]"); return Array.isArray(q) ? q : []; } catch (err) { return []; } }
function qSet(q) { lsSet(Q_KEY, q.length ? JSON.stringify(q.slice(-20)) : null); }

/** Zustand in Worten, z. B. „Klima, Bildschirmschoner mit Fotos, Audio läuft, 42 MB“. */
function aliveText(a) {
  const v = String(a.view || "").split("/")[0];
  const parts = [a.saver === 2 ? "Bildschirmschoner mit Fotos" : a.saver === 1 ? "Bildschirmschoner" : (VIEW_TXT[v] || v)];
  parts.push(a.audio ? "Audio läuft" : "Audio aus");
  if (a.heap) parts.push(`${a.heap} MB`);
  if (a.fotos) parts.push(`${a.fotos} Fotos gezeigt`);
  return parts.join(", ");
}

/** Wie startete diese Seite? Grund des eigenen Neuladens, sonst Art der Navigation; dazu der letzte Takt davor. */
function startText(now) {
  const why = lsGet(WHY_KEY); lsSet(WHY_KEY, null);
  let nav = "";
  try { const n = performance.getEntriesByType("navigation")[0]; nav = n ? n.type : ""; } catch (err) { /* egal */ }
  let txt = why ? `Neu geladen vom Echo-Modus (${why})` : nav === "reload" ? "Neu geladen (von Hand, Browser oder Admin)" : "Silk neu geöffnet";
  let a = null;
  try { a = JSON.parse(lsGet(ALIVE_KEY) || "null"); } catch (err) { /* egal */ }
  // Silk hat die Seite im Hintergrund verworfen (Speicher) und lädt sie beim Zurückholen neu
  if (document.wasDiscarded) txt += " (Seite war von Silk verworfen)";
  if (a && a.ts) {
    txt += `; davor zuletzt aktiv ${hhmm(a.ts)} (vor ${dur(now - a.ts)})`;
    if (a.up && a.ts > a.up) txt += ` nach ${dur(a.ts - a.up)} Laufzeit`;
    txt += `: ${aliveText(a)}`;
    // nur ohne Neuladen aussagekräftig (beim Neuladen ist die Seite kurz vorher ohnehin verdeckt)
    // beim Neuladen von Hand nur, was deutlich vorher begann (das Neuladen selbst verdeckt die Seite kurz)
    const mark = (t) => t >= a.ts && !why && (nav !== "reload" || now - t > MARK_MIN_MS);
    if (a.detachedAt) txt += `, ab ${hhmm(a.detachedAt)} von Home Assistant ausgehängt (Ladekreis)`;
    if (mark(a.frozenAt)) txt += `, ab ${hhmm(a.frozenAt)} eingefroren`;
    if (mark(a.hiddenAt)) txt += `, ab ${hhmm(a.hiddenAt)} verdeckt`;
    if (mark(a.offAt)) txt += `, ab ${hhmm(a.offAt)} ohne Netz`;
  }
  const mem = navigator.deviceMemory ? `, Gerät ${navigator.deviceMemory} GB` : "";
  const lim = heapLimitMB();
  return `${txt}${mem}${lim ? `, Seitenlimit ${lim} MB` : ""}${nav && nav !== "navigate" && nav !== "reload" ? `, Art ${nav}` : ""}`;
}

const EchoMixin = (Base) => class extends Base {
  /** Diagnose-Eintrag vormerken; gesendet wird im Takt (und sofort, wenn verbunden). */
  _echoLog(kind, text) {
    const q = qGet();
    q.push({ ts: Date.now() / 1000, kind, text });
    qSet(q);
    this._echoFlushLog();
  }

  _echoFlushLog() {
    const h = this._hass;
    if (sending || !h || !h.callWS || h.connected === false) return;
    const events = qGet();
    if (!events.length) return;
    qSet([]);
    sending = true;
    // Gerät meldet sich gerade erst an bzw. Verbindung weg: später erneut versuchen (bleibt auch über ein Neuladen erhalten)
    h.callWS({ type: `${DOMAIN}/client_log`, client: clientId(), events })
      .catch(() => { qSet(events.concat(qGet())); })
      .finally(() => { sending = false; });
  }

  /** Aus disconnectedCallback: Home Assistant hängt das Panel aus (Ladekreis) oder es wird ein anderes Dashboard geöffnet.
   *  Danach laufen Takt und Neuverbinden nicht mehr; der Zeitpunkt kommt an den letzten Zustand. */
  _echoDetached() {
    if (!this._echoIsOn()) return;
    const now = Date.now(), h = this._hass;
    this._echoDetAt = now;
    this._echoAlive();
    const weg = panelSeg() !== this._echoPath;
    this._echoLog("panel", `Panel ausgehängt${weg ? ` (anderes Dashboard: ${location.pathname})` : " (Ladekreis von Home Assistant)"}: `
      + `Seite ${document.hidden ? "verdeckt" : "sichtbar"}, Verbindung ${h && h.connected === false ? "weg" : "da"}`);
  }

  /** Aus connectedCallback: Panel (wieder) eingehängt. */
  _echoAttached() {
    this._echoPath = panelSeg();
    const t = this._echoDetAt;
    if (!t) return;
    this._echoDetAt = 0;
    if (!this._echoIsOn()) return;
    this._echoAlive();
    this._echoLog("panel", `Panel nach ${dur(Date.now() - t)} wieder eingehängt`);
  }

  /** Letzten Zustand merken: nach einem Absturz sagt er, was die Seite zuletzt tat. */
  _echoAlive() {
    const a = this._echoAudio;
    lsSet(ALIVE_KEY, JSON.stringify({ ts: Date.now(), up: PAGE_T0, ...(this._echoDetAt ? { detachedAt: this._echoDetAt } : {}), view: this._view || "", saver: this._saverOn ? (this.shadowRoot.querySelector(".saver.ph") ? 2 : 1) : 0,
      audio: !!(a && !a.paused), heap: heapMB(), fotos: this._fotoShown || 0 }));
  }

  /** Zeitpunkt eines Ereignisses an den letzten Zustand hängen: endet die Seite danach, steht es beim nächsten Start dabei. */
  _echoMark(key, ts) {
    try { const a = JSON.parse(lsGet(ALIVE_KEY) || "null"); if (a) lsSet(ALIVE_KEY, JSON.stringify({ ...a, [key]: ts })); } catch (err) { /* egal */ }
  }

  /** Page Lifecycle: Silk friert die Seite ein (kein Takt, keine Verbindung) bzw. taut sie wieder auf. */
  _onEchoFreeze() { this._echoFrozenAt = Date.now(); this._echoMark("frozenAt", this._echoFrozenAt); }

  _onEchoResume() {
    const t = this._echoFrozenAt, now = Date.now(); this._echoFrozenAt = 0;
    this._echoLog("eingefroren", t ? `Silk hatte die Seite ${dur(now - t)} eingefroren (ab ${hhmm(t)})` : "Silk hat die Seite wieder aufgetaut");
  }

  _onEchoNet(on) {
    const now = Date.now();
    if (!on) { this._echoOffAt = now; this._echoMark("offAt", now); return; }
    const t = this._echoOffAt; this._echoOffAt = 0;
    this._echoLog("netz", t ? `WLAN/Netz war ${dur(now - t)} weg (ab ${hhmm(t)})` : "Netz wieder da");
  }

  _onEchoVis() {
    const now = Date.now();
    if (document.hidden) {
      this._echoHiddenAt = now;
      // Zeitpunkt zum letzten Zustand legen: wird Silk verdeckt beendet, steht das beim nächsten Start dabei
      this._echoMark("hiddenAt", now);
      return;
    }
    const t = this._echoHiddenAt; this._echoHiddenAt = 0;
    if (t && now - t >= 3000) this._echoLog("verdeckt", `Silk war ${dur(now - t)} verdeckt (ab ${hhmm(t)})`);
  }

  _echoIsOn() {
    if (this._echoFlag === undefined) this._echoFlag = echoFlag();
    return this._echoFlag && this._wallIsOn();
  }

  _echoSet(on) {
    this._echoFlag = !!on; echoStore(on);
    if (on && !this._wallIsOn()) this._wallSet(true);
    if (on) this._echoStart(); else this._echoStop();
    this._dirty = true; this._flush();
  }

  /** Aus _wallStart: Audio vorbereiten und Takt der Überwachung zurücksetzen. Ohne Hinweis: der erste Tipp startet die Schleife. */
  _echoStart() {
    if (!this._echoIsOn()) return;
    this._echoBeat = Date.now();
    if (!started) { started = true; this._echoLog("start", startText(Date.now())); }
    if (!this._echoAudio) {
      const a = new Audio();
      a.loop = true; a.preload = "auto"; a.src = silentWav();
      a.setAttribute("playsinline", "");
      this._echoAudio = a;
      this._onEchoTap = () => this._echoPlay();
      window.addEventListener("pointerdown", this._onEchoTap, true);
      // Audio-Zustand fürs Protokoll: Start nach dem ersten Tipp, Anhalten durch Silk/Alexa
      a.addEventListener("playing", () => { if (this._echoAudio === a && !this._echoPlaying) { this._echoPlaying = true; this._echoLog("audio", "Audio-Schleife läuft"); } });
      a.addEventListener("pause", () => { if (this._echoAudio === a && this._echoPlaying) { this._echoPlaying = false; this._echoLog("audio", `Audio-Schleife angehalten${document.hidden ? " (Silk verdeckt)" : ""}`); } });
      a.addEventListener("error", () => { if (this._echoAudio === a) this._echoLog("audio", `Audio-Schleife Fehler ${(a.error && a.error.code) || "?"}`); });
      this._onEchoVisFn = () => this._onEchoVis();
      document.addEventListener("visibilitychange", this._onEchoVisFn);
      // erweiterte Diagnose: Einfrieren/Auftauen durch Silk, Netz weg/da
      this._echoDocEv = [["freeze", () => this._onEchoFreeze()], ["resume", () => this._onEchoResume()]];
      this._echoWinEv = [["offline", () => this._onEchoNet(false)], ["online", () => this._onEchoNet(true)]];
      this._echoDocEv.forEach(([n, f]) => document.addEventListener(n, f));
      this._echoWinEv.forEach(([n, f]) => window.addEventListener(n, f));
    }
    this._echoPlay();
  }

  _echoStop() {
    if (this._echoAudio) {
      const a = this._echoAudio;
      this._echoAudio = null; this._echoPlaying = false;
      a.pause();
      URL.revokeObjectURL(a.src);
      window.removeEventListener("pointerdown", this._onEchoTap, true);
      document.removeEventListener("visibilitychange", this._onEchoVisFn);
      (this._echoDocEv || []).forEach(([n, f]) => document.removeEventListener(n, f));
      (this._echoWinEv || []).forEach(([n, f]) => window.removeEventListener(n, f));
    }
  }

  /** Wiedergabe starten; ohne vorherige Berührung lehnt der Browser ab, dann klappt es beim nächsten Tipp
   *  (auch nachdem Silk die Wiedergabe angehalten hat, etwa nach einem Alexa-Dialog). */
  _echoPlay() {
    const a = this._echoAudio;
    if (!a || !a.paused) return;
    const p = a.play();
    if (p && p.catch) p.catch(() => {});
  }

  /** Neu laden, aber höchstens alle 5 Minuten (Zeitpunkt im Browser gemerkt). */
  _echoReload(why) {
    let last = 0;
    try { last = Number(localStorage.getItem(RELOAD_KEY)) || 0; } catch (err) { /* egal */ }
    if (Date.now() - last < MIN_GAP_MS) return false;
    try { localStorage.setItem(RELOAD_KEY, String(Date.now())); } catch (err) { /* egal */ }
    console.info(`Haus Visualisierung: Echo-Modus lädt neu (${why})`);
    lsSet(WHY_KEY, why);
    this._echoAlive();
    (this._echoReloadFn || (() => location.reload()))();
    return true;
  }

  /** Aus _wallTick (alle 5 s, nur bei sichtbarem Tab): Hänger und Nacht (Verbindung: _reconnectTick).
   *  Ein langer Abstand seit dem letzten Takt heißt: die Seite war eingefroren oder lag im Hintergrund. */
  _echoTick() {
    if (!this._echoIsOn()) return;
    const now = Date.now(), d = new Date(now);
    this._echoAlive();
    this._echoFlushLog();
    // Takt kam lange nicht: Seite war eingefroren (Silk im Hintergrund, Speicher knapp)
    const gap = now - (this._echoBeat || now);
    this._echoBeat = now;
    // kürzere Lücken (gedrosselt oder kurz eingefroren) nur melden, höchstens alle 10 min
    if (gap >= GAP_LOG_MS && now - (this._echoGapLogAt || 0) >= GAP_LOG_EVERY) {
      this._echoGapLogAt = now;
      this._echoLog("info", `Takt-Lücke ${dur(gap)} (ab ${hhmm(now - gap)})${gap > STALL_MS ? ", lade neu" : ""}`);
    }
    if (gap > STALL_MS && this._echoReload("Seite hing")) return;
    // einmal je Nacht (nicht während Klingel oder ungespeicherter Einstellungen)
    if (inNightReload(d) && this._reloadOk()) {
      let last = 0;
      try { last = Number(localStorage.getItem(RELOAD_KEY)) || 0; } catch (err) { /* egal */ }
      if (now - last > 3600e3 && this._echoReload("nachts")) return;
    }
    this._echoPlay();
  }

  /** Neuladen stört gerade nicht (keine Klingel, keine ungespeicherten Einstellungen)? */
  _reloadOk() { return !this._bell && !(this._view === "einstellungen" && this._dirtySettings); }

  /** Aus _wallTick (alle 5 s, jedes Wandpanel): nach Neustart/Update von Home Assistant wieder verbinden, neue Version laden. */
  _reconnectTick() {
    const h = this._hass, now = Date.now();
    if (!h) return;
    if (h.connected !== false) {
      if (this._rcOff) this._rcReset();
      // Integration aktualisiert: neue Version einmal laden (gemerkt, damit ein hängender Zwischenspeicher keine Schleife macht)
      const sv = this._serverVersion;
      if (sv && sv !== VERSION && lsGet(VER_KEY) !== sv && this._reloadOk()) {
        if (this._echoReload(`neue Version ${sv}`)) lsSet(VER_KEY, sv);
      }
      return;
    }
    if (!this._rcOff) { this._rcOff = now; this._rcNext = now + PROBE_MS[0]; this._rcGap = PROBE_MS[0]; }
    if (this._rcBusy || now < this._rcNext) return;
    this._rcBusy = true;
    const off = this._rcOff;
    (this._probeFn || haErreichbar)().then((up) => {
      this._rcBusy = false;
      if (this._rcOff !== off) return; // inzwischen wieder verbunden
      const t = Date.now();
      if (!up) {
        // Home Assistant startet noch: seltener nachfragen, nicht neu laden (sonst Fehlerseite des Browsers)
        this._rcUp = 0;
        this._rcGap = Math.min(PROBE_MS[1], this._rcGap * 2);
        this._rcNext = t + this._rcGap;
        return;
      }
      this._rcUp = this._rcUp || t;
      this._rcNext = t + PROBE_MS[0];
      // antwortet wieder, verbindet sich aber nicht von selbst: neu laden (unmittelbar vorher noch einmal geprüft)
      if (t - this._rcUp >= UP_WAIT_MS && t - off >= UP_WAIT_MS && this._echoReload("keine Verbindung")) this._rcReset();
    });
  }

  _rcReset() { this._rcOff = 0; this._rcUp = 0; this._rcNext = 0; this._rcGap = 0; }
};

export { EchoMixin, inNightReload, isSilk, silentWav, startText };
