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

/* Wächter nach einem Neustart von Home Assistant: War beim Verbindungsabbruch die Visualisierung offen, kann Home
 * Assistant nach dem Wiederverbinden im Ladekreis hängen bleiben (das Panel fehlt während des Starts kurz in der
 * Liste). Sobald das Panel wieder angemeldet und Home Assistant gestartet ist, die Seite einmal neu laden, wenn das
 * Panel dann nicht innerhalb weniger Sekunden selbst erscheint. Das Panel zählt sich in __HAUS_VIS_PANELS__. */
const PANEL_TAG = "haus-visualisierung-panel";
const haHass = () => { const ha = document.querySelector("home-assistant"); return ha && ha.hass; };
const pfad = () => decodeURIComponent(location.pathname.split("/")[1] || "");
const istUnser = (hass, seg) => {
  const p = hass && hass.panels && hass.panels[seg];
  return !!(p && p.config && p.config._panel_custom && p.config._panel_custom.name === PANEL_TAG);
};
export const WACHE = { takt: 2000, gnade: 3, max: 150, sperre: 60000 };
let wache = null;
function wachen(seg) {
  clearInterval(wache);
  let n = 0, fehlt = 0;
  wache = setInterval(() => {
    n += 1;
    const hass = haHass();
    if (pfad() !== seg || n > WACHE.max) { clearInterval(wache); return; }
    if (document.hidden || !hass || !hass.connected || !istUnser(hass, seg)) return;
    // Erst entscheiden, wenn Home Assistant gestartet ist (oder nach einer Minute ohne Rückmeldung)
    const gestartet = (hass.config && hass.config.state === "RUNNING") || n * WACHE.takt >= 60000;
    if (!gestartet) return;
    if (window.__HAUS_VIS_PANELS__ > 0) { clearInterval(wache); return; }
    if (++fehlt < WACHE.gnade) return;
    clearInterval(wache);
    const zuletzt = Number(sessionStorage.getItem("haus_vis_neu") || 0);
    if (Date.now() - zuletzt < WACHE.sperre) return;  // keine Schleife, falls das Neuladen nicht hilft
    sessionStorage.setItem("haus_vis_neu", String(Date.now()));
    console.info("Haus Visualisierung: Seite hing nach dem Neustart, lade neu");
    location.reload();
  }, WACHE.takt);
}
if (!window.__HAUS_VIS_WACHE__) {
  window.__HAUS_VIS_WACHE__ = true;
  let offen = null;
  window.addEventListener("connection-status", (e) => {
    if (e.detail === "disconnected") offen = istUnser(haHass(), pfad()) ? pfad() : null;
    else if (e.detail === "connected" && offen) { wachen(offen); offen = null; }
  });
}

if (!window.__HAUS_VIS_LOADED__) {
  window.__HAUS_VIS_LOADED__ = VERSION;
  console.info(
    `%c HAUS VISUALISIERUNG v${VERSION} `,
    "background:#1c2740;color:#ffc457;font-weight:700;border-radius:4px;padding:2px 4px"
  );
}
