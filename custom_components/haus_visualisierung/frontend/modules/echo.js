/* Haus Visualisierung – Echo-Modus: hält das Panel im Browser Silk eines Amazon Echo Show offen.
 * Der Echo kehrt sonst nach einer Weile zur Alexa-Startseite zurück. Gegenmittel, alle nur auf Geräten mit Echo-Modus:
 * - stumme Audio-Schleife (Silk bleibt im Vordergrund, solange „Musik“ läuft; startet erst nach einer Berührung),
 * - Neuladen, wenn die Verbindung zu Home Assistant über 2 Minuten fehlt oder die Seite hing, und einmal nachts.
 * Gegen Einbrennen sorgt der Bildschirmschoner (mit Fotos), daher keine eigene Pixelverschiebung.
 * Ob ein Gerät ein Echo ist, gilt je Browser (localStorage „hv-echo“, auch per Adresse ?echo=1 bzw. =0). Ohne eigene
 * Wahl gilt der Browser Silk (Amazon) als Echo: Echo- und Wandpanel-Modus sind dort von selbst an, der Schalter wirkt weiter.
 * Diagnose (warum beendet sich Silk?): das Gerät meldet ins Protokoll der Geräteliste (Backend: clients.py, client_log),
 * wie die Seite startete (neu geöffnet oder neu geladen samt Grund) und was es zuletzt davor tat (Takt alle 5 s in
 * localStorage „hv-echo-alive“), dazu verdeckte Zeiten und angehaltene Audio-Schleife. */

import { DOMAIN } from "./version.js";
import { clientId } from "./verbunden.js";
import { NAV } from "./grundlagen.js";

const KEY = "hv-echo", RELOAD_KEY = "hv-echo-reload", ALIVE_KEY = "hv-echo-alive", WHY_KEY = "hv-echo-why";
const OFFLINE_MS = 120e3;      // so lange ohne Verbindung, dann neu laden
const STALL_MS = 60e3;         // so lange kein Takt (Seite eingefroren), dann neu laden
const MIN_GAP_MS = 300e3;      // höchstens alle 5 Minuten neu laden (keine Schleife bei dauerhaft fehlendem Netz)
const NIGHT = [3 * 60 + 30, 3 * 60 + 40]; // nächtliches Neuladen 3:30–3:40 (einmal je Nacht)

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

/* ---------- Diagnose ---------- */
const VIEW_TXT = { "": "Übersicht", ...Object.fromEntries(NAV) };
const hhmm = (ts) => new Date(ts).toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
const dur = (ms) => (ms < 90e3 ? `${Math.round(ms / 1000)} s` : ms < 5400e3 ? `${Math.round(ms / 60e3)} min` : `${(ms / 3600e3).toFixed(1).replace(".", ",")} h`);
const heapMB = () => { const m = performance && performance.memory; return m && m.usedJSHeapSize ? Math.round(m.usedJSHeapSize / 1048576) : null; };
const lsGet = (k) => { try { return localStorage.getItem(k); } catch (err) { return null; } };
const lsSet = (k, v) => { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (err) { /* egal */ } };
let started = false; // Start-Eintrag nur einmal je Seitenaufruf

/** Zustand in Worten, z. B. „Klima, Bildschirmschoner mit Fotos, Audio läuft, 42 MB“. */
function aliveText(a) {
  const v = String(a.view || "").split("/")[0];
  const parts = [a.saver === 2 ? "Bildschirmschoner mit Fotos" : a.saver === 1 ? "Bildschirmschoner" : (VIEW_TXT[v] || v)];
  parts.push(a.audio ? "Audio läuft" : "Audio aus");
  if (a.heap) parts.push(`${a.heap} MB`);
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
  if (a && a.ts) {
    txt += `; davor zuletzt aktiv ${hhmm(a.ts)} (vor ${dur(now - a.ts)}): ${aliveText(a)}`;
    // nur ohne Neuladen aussagekräftig (beim Neuladen ist die Seite kurz vorher ohnehin verdeckt)
    if (!why && nav !== "reload" && a.hiddenAt >= a.ts) txt += `, ab ${hhmm(a.hiddenAt)} verdeckt`;
  }
  const mem = navigator.deviceMemory ? `, Gerät ${navigator.deviceMemory} GB` : "";
  return `${txt}${mem}`;
}

const EchoMixin = (Base) => class extends Base {
  /** Diagnose-Eintrag vormerken; gesendet wird im Takt (und sofort, wenn verbunden). */
  _echoLog(kind, text) {
    (this._echoQ = this._echoQ || []).push({ ts: Date.now() / 1000, kind, text });
    if (this._echoQ.length > 20) this._echoQ.splice(0, this._echoQ.length - 20);
    this._echoFlushLog();
  }

  _echoFlushLog() {
    const h = this._hass, q = this._echoQ;
    if (!q || !q.length || this._echoSending || !h || !h.callWS || h.connected === false) return;
    const events = q.splice(0);
    this._echoSending = true;
    // Gerät meldet sich gerade erst an: bei Fehler später erneut versuchen
    h.callWS({ type: `${DOMAIN}/client_log`, client: clientId(), events })
      .catch(() => { this._echoQ = events.concat(this._echoQ || []).slice(-20); })
      .finally(() => { this._echoSending = false; });
  }

  /** Letzten Zustand merken: nach einem Absturz sagt er, was die Seite zuletzt tat. */
  _echoAlive() {
    const a = this._echoAudio;
    lsSet(ALIVE_KEY, JSON.stringify({ ts: Date.now(), view: this._view || "", saver: this._saverOn ? (this.shadowRoot.querySelector(".saver.ph") ? 2 : 1) : 0,
      audio: !!(a && !a.paused), heap: heapMB() }));
  }

  _onEchoVis() {
    const now = Date.now();
    if (document.hidden) {
      this._echoHiddenAt = now;
      // Zeitpunkt zum letzten Zustand legen: wird Silk verdeckt beendet, steht das beim nächsten Start dabei
      try { const a = JSON.parse(lsGet(ALIVE_KEY) || "null"); if (a) lsSet(ALIVE_KEY, JSON.stringify({ ...a, hiddenAt: now })); } catch (err) { /* egal */ }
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
      a.addEventListener("pause", () => { if (this._echoAudio === a && this._echoPlaying) { this._echoPlaying = false; this._echoLog("audio", "Audio-Schleife angehalten"); } });
      this._onEchoVisFn = () => this._onEchoVis();
      document.addEventListener("visibilitychange", this._onEchoVisFn);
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

  /** Aus _wallTick (alle 5 s, nur bei sichtbarem Tab): Hänger, Verbindung, Nacht.
   *  Ein langer Abstand seit dem letzten Takt heißt: die Seite war eingefroren oder lag im Hintergrund. */
  _echoTick() {
    if (!this._echoIsOn()) return;
    const now = Date.now(), d = new Date(now);
    this._echoAlive();
    this._echoFlushLog();
    // Takt kam lange nicht: Seite war eingefroren (Silk im Hintergrund, Speicher knapp)
    const gap = now - (this._echoBeat || now);
    this._echoBeat = now;
    if (gap > STALL_MS && this._echoReload("Seite hing")) return;
    // Verbindung zu Home Assistant weg
    const off = this._hass && this._hass.connected === false;
    if (!off) this._echoOff = 0;
    else if (!this._echoOff) this._echoOff = now;
    else if (now - this._echoOff > OFFLINE_MS && this._echoReload("keine Verbindung")) return;
    // einmal je Nacht (nicht während Klingel oder ungespeicherter Einstellungen)
    if (inNightReload(d) && !this._bell && !(this._view === "einstellungen" && this._dirtySettings)) {
      let last = 0;
      try { last = Number(localStorage.getItem(RELOAD_KEY)) || 0; } catch (err) { /* egal */ }
      if (now - last > 3600e3 && this._echoReload("nachts")) return;
    }
    this._echoPlay();
  }
};

export { EchoMixin, inNightReload, isSilk, silentWav, startText };
