/* Haus Visualisierung – Wächter über die Verbindung, geladen mit dem Panel (haus-visualisierung.js).
 * Nach einem Neustart von Home Assistant: War beim Verbindungsabbruch die Visualisierung offen, bleibt Home
 * Assistant nach dem Wiederverbinden manchmal im Ladekreis hängen (Safari, aktuelle HA-Versionen); Neuladen hilft.
 * Ab dem Abbruch prüft der Wächter alle 2 s (nur bei sichtbarer Seite, ein Tab im Hintergrund wartet einfach): Ist
 * wieder verbunden, das Panel angemeldet und Home Assistant gestartet, das Panel aber nicht zu sehen, lädt er die
 * Seite einmal neu. Zu sehen = das zuletzt angehängte Panel (window.__HAUS_VIS_PANEL__) hängt im Dokument und hat
 * eine Höhe. Höchstens einmal pro Minute, damit keine Schleife entsteht.
 * Bleibt die Verbindung weg, obwohl die Seite sichtbar ist (iPad/Handy nach dem Hintergrund), hilft er in zwei Stufen:
 * 1. Home Assistant verbindet im Hintergrund absichtlich nicht neu und wartet auf „visibilitychange“. Manche Browser und
 *    Apps melden das nach dem Auftauen nicht, dann bliebe es für immer getrennt → Ereignis nachreichen.
 * 2. Hängt der Verbindungsaufbau selbst, Home Assistant antwortet aber mehrmals hintereinander → Seite neu laden (nicht bei
 *    Klingel oder ungespeicherten Einstellungen; Wandpanels machen das selbst, siehe _reconnectTick in modules/echo.js). */
const PANEL_TAG = "haus-visualisierung-panel";
const haHass = () => { const ha = document.querySelector("home-assistant"); return ha && ha.hass; };
const pfad = () => decodeURIComponent(location.pathname.split("/")[1] || "");
const istUnser = (hass, seg) => {
  const p = hass && hass.panels && hass.panels[seg];
  return !!(p && p.config && p.config._panel_custom && p.config._panel_custom.name === PANEL_TAG);
};
const panelZuSehen = () => {
  const el = window.__HAUS_VIS_PANEL__;
  return !!(el && el.isConnected && el.getBoundingClientRect().height > 0);
};
export const WACHE = { takt: 2000, gnade: 5, start: 30, max: 300, sperre: 60000, wecken: 5, haengt: 5, antworten: 3 };
let wache = null;

/** Antwortet Home Assistant? Adresse ohne Anmeldung: /api/ würde dort als fehlgeschlagener Anmeldeversuch gemeldet. */
async function haErreichbar(ms = 4000) {
  const ctl = typeof AbortController === "function" ? new AbortController() : null;
  const t = ctl && setTimeout(() => ctl.abort(), ms);
  try {
    const r = await fetch(`/auth/providers?hv=${Date.now()}`, { cache: "no-store", credentials: "omit", signal: ctl ? ctl.signal : undefined });
    return r.status < 500;
  } catch (err) { return false; } finally { clearTimeout(t); }
}

/** Seite neu laden, höchstens einmal pro Minute (keine Schleife, falls es nicht hilft). */
function neuLaden(grund) {
  const zuletzt = Number(sessionStorage.getItem("haus_vis_neu") || 0);
  if (Date.now() - zuletzt < WACHE.sperre) return false;
  sessionStorage.setItem("haus_vis_neu", String(Date.now()));
  console.info(`Haus Visualisierung: ${grund}, lade neu`);
  location.reload();
  return true;
}
/** Darf der Wächter wegen fehlender Verbindung neu laden? */
const darfNeuLaden = () => {
  const el = window.__HAUS_VIS_PANEL__;
  if (!el || !el.isConnected) return true;
  return !(el._wallIsOn && el._wallIsOn()) && !(el._reloadOk && !el._reloadOk());
};
function wachen(seg) {
  clearInterval(wache);
  let n = 0, verbunden = 0, fehlt = 0, weg = 0, antworten = 0, fragt = false;
  // sichtbar, aber ohne Verbindung
  const getrennt = () => {
    if (weg++ % WACHE.wecken === 0) document.dispatchEvent(new Event("visibilitychange"));
    if (weg <= WACHE.haengt || fragt) return;
    fragt = true;
    const lauf = wache;
    haErreichbar().then((ja) => {
      fragt = false;
      if (wache !== lauf || !weg) return;  // inzwischen verbunden, verdeckt oder beendet
      if (!ja) { antworten = 0; weg = 1; return; }  // Netz weg oder Neustart: später wieder fragen
      if (++antworten < WACHE.antworten) return;
      if (!darfNeuLaden() || !neuLaden("Verbindung kommt nicht zurück")) weg = 1;  // gerade nicht: später noch einmal
    });
  };
  const ende = (grund) => { clearInterval(wache); wache = null; console.info(`Haus Visualisierung: Wächter beendet (${grund})`); };
  console.info("Haus Visualisierung: Verbindung weg, Wächter aktiv");
  wache = setInterval(() => {
    if (pfad() !== seg) return ende("andere Seite");
    if (document.hidden) { weg = 0; antworten = 0; return; }  // Hintergrund-Tab: warten, nicht mitzählen
    const hass = haHass();
    if (!hass || !hass.connected) { verbunden = 0; fehlt = 0; getrennt(); return; }
    weg = 0; antworten = 0;
    if (++n > WACHE.max) return ende("Zeit abgelaufen");
    verbunden += 1;
    if (!istUnser(hass, seg)) return;
    // Erst entscheiden, wenn Home Assistant gestartet ist (oder eine Minute nach dem Wiederverbinden)
    if ((!hass.config || hass.config.state !== "RUNNING") && verbunden < WACHE.start) return;
    if (panelZuSehen()) return ende("Panel steht");
    if (++fehlt < WACHE.gnade) return;
    ende("Panel fehlt");
    neuLaden("Seite hing nach dem Neustart");
  }, WACHE.takt);
}
if (!window.__HAUS_VIS_WACHE__) {
  window.__HAUS_VIS_WACHE__ = true;
  window.addEventListener("connection-status", (e) => {
    if (e.detail === "disconnected" && istUnser(haHass(), pfad())) wachen(pfad());
  });
}
