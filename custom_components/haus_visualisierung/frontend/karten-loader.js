/*
 * Haus Visualisierung – kleiner Lader für die Dashboard-Karten.
 *
 * Home Assistant lädt diese Datei auf jeder Seite (add_extra_js_url). Sie meldet nur die Karten
 * haus-raum-card und haus-hausschnitt-card an; der eigentliche Code (modules/karten.js mit Modell,
 * Bausteinen und Stilen) kommt erst, wenn eine Karte wirklich auf einem Dashboard steht.
 * Das Panel selbst lädt Home Assistant beim Öffnen über module_url (haus-visualisierung.js).
 */
import { VERSION } from "./modules/version.js";

let impl = null;
const loadCards = () => impl || (impl = import("./modules/karten.js"));

/* Hülle: nimmt Konfiguration und hass sofort an und reicht beides an die echte Karte weiter, sobald sie geladen ist. */
function lazyCard(tag, cls, size, stub) {
  if (customElements.get(tag)) return;
  customElements.define(tag, class extends HTMLElement {
    static getStubConfig(hass) { return stub(hass); }
    setConfig(config) {
      this._config = config;
      if (this._card) this._card.setConfig(config);
      else this._load();
    }
    set hass(h) {
      this._hass = h;
      if (this._card) this._card.hass = h;
    }
    get hass() { return this._hass; }
    get card() { return this._card || null; }
    getCardSize() { return this._card ? this._card.getCardSize() : size; }
    connectedCallback() {
      this.style.display = "block";
      this._load();
    }
    _load() {
      if (this._loading) return;
      this._loading = loadCards().then((m) => {
        const card = new m[cls]();
        card.setConfig(this._config || {});
        this._card = card;
        this.appendChild(card);
        if (this._hass) card.hass = this._hass;
      }).catch((err) => {
        this._loading = null;
        console.error("Haus Visualisierung: Karte nicht geladen", err);
      });
    }
  });
}

lazyCard("haus-raum-card", "HausRaumCard", 2, (hass) => ({ area: Object.keys((hass && hass.areas) || {})[0] || "" }));
lazyCard("haus-hausschnitt-card", "HausHausschnittCard", 8, () => ({}));

window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "haus-raum-card")) {
  window.customCards.push(
    { type: "haus-raum-card", name: "Haus Visualisierung – Raum", description: "Raumkachel mit Temperatur, Licht, Rollos und Hinweisen", preview: false },
    { type: "haus-hausschnitt-card", name: "Haus Visualisierung – Hausschnitt", description: "Alle Etagen und Räume als Hausschnitt", preview: false },
  );
}

/* Wächter nach einem Neustart von Home Assistant: War beim Verbindungsabbruch die Visualisierung offen, bleibt Home
 * Assistant nach dem Wiederverbinden manchmal im Ladekreis hängen (Safari, aktuelle HA-Versionen); Neuladen hilft.
 * Ab dem Abbruch prüft der Wächter alle 2 s (nur bei sichtbarer Seite, ein Tab im Hintergrund wartet einfach): Ist
 * wieder verbunden, das Panel angemeldet und Home Assistant gestartet, das Panel aber nicht zu sehen, lädt er die
 * Seite einmal neu. Zu sehen = das zuletzt angehängte Panel (window.__HAUS_VIS_PANEL__) hängt im Dokument und hat
 * eine Höhe. Höchstens einmal pro Minute, damit keine Schleife entsteht. */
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
export const WACHE = { takt: 2000, gnade: 5, start: 30, max: 300, sperre: 60000 };
let wache = null;
function wachen(seg) {
  clearInterval(wache);
  let n = 0, verbunden = 0, fehlt = 0;
  const ende = (grund) => { clearInterval(wache); wache = null; console.info(`Haus Visualisierung: Wächter beendet (${grund})`); };
  console.info("Haus Visualisierung: Verbindung weg, Wächter aktiv");
  wache = setInterval(() => {
    if (pfad() !== seg) return ende("andere Seite");
    if (document.hidden) return;  // Hintergrund-Tab: warten, nicht mitzählen
    if (++n > WACHE.max) return ende("Zeit abgelaufen");
    const hass = haHass();
    if (!hass || !hass.connected) { verbunden = 0; fehlt = 0; return; }
    verbunden += 1;
    if (!istUnser(hass, seg)) return;
    // Erst entscheiden, wenn Home Assistant gestartet ist (oder eine Minute nach dem Wiederverbinden)
    if ((!hass.config || hass.config.state !== "RUNNING") && verbunden < WACHE.start) return;
    if (panelZuSehen()) return ende("Panel steht");
    if (++fehlt < WACHE.gnade) return;
    ende("Panel fehlt");
    const zuletzt = Number(sessionStorage.getItem("haus_vis_neu") || 0);
    if (Date.now() - zuletzt < WACHE.sperre) return;  // keine Schleife, falls das Neuladen nicht hilft
    sessionStorage.setItem("haus_vis_neu", String(Date.now()));
    console.info("Haus Visualisierung: Seite hing nach dem Neustart, lade neu");
    location.reload();
  }, WACHE.takt);
}
if (!window.__HAUS_VIS_WACHE__) {
  window.__HAUS_VIS_WACHE__ = true;
  window.addEventListener("connection-status", (e) => {
    if (e.detail === "disconnected" && istUnser(haHass(), pfad())) wachen(pfad());
  });
}

if (!window.__HAUS_VIS_LOADED__) {
  window.__HAUS_VIS_LOADED__ = VERSION;
  console.info(
    `%c HAUS VISUALISIERUNG v${VERSION} `,
    "background:#1c2740;color:#ffc457;font-weight:700;border-radius:4px;padding:2px 4px"
  );
}
