/* Haus Visualisierung – Einstellungen und Einrichtungsassistent erst laden, wenn sie gebraucht werden. Die meisten Geräte öffnen sie nie,
 * sie machen aber knapp ein Fünftel des Codes aus. NachladeMixin steht als äußerster Teil in der Klasse des Panels: Bis zum Laden zeigt es
 * „Lade …“, danach hängt es nachladen-teil.js zwischen sich und die übrigen Teile. */

import { icon } from "./grundlagen.js";
import { autoInput } from "./automationen.js";

/** Beim ersten Öffnen: Assistent statt Startseite (nur Admins, nicht als Wandpanel). */
const asFirstRun = (L, isAdmin) => isAdmin && !!L.setup && L.setup.done === false;

let fehler = false, _laden = null, einhaengen = null;
/** Lädt einmal und hängt die Teile ein */
function teileLaden() {
  return _laden ||= import("./nachladen-teil.js")
    .then((m) => { einhaengen(m.teile); fehler = false; })
    .catch((err) => { _laden = null; fehler = true; console.warn("Einstellungen nicht geladen", err); });
}

const NachladeMixin = (Base) => {
  const Vorlauf = class extends Base {
    /** Platzhalter der beiden Seiten; baut nach dem Laden neu auf */
    _wartetAufTeile() {
      if (fehler) return `<div class="empty">${icon("mdi:alert")}Die Seite konnte nicht geladen werden. <button class="pbtn sm" data-act="neu-laden">${icon("mdi:refresh")}Neu laden</button></div>`;
      teileLaden().then(() => { this._dirty = true; this._flush(); });
      return `<div class="empty">${icon("mdi:loading", "spin")}Lade …</div>`;
    }
    _vSettings() { return this._wartetAufTeile(); }
    _vAssistent() { return this._wartetAufTeile(); }
    _sortStart() {}
    _sortKey() {}
    _onChange(e) {
      super._onChange(e);
      const t = e.target;
      if (t.dataset && t.dataset.auto) autoInput(this, t, e);  // Kurzformular der Seite „Automationen“
    }
  };
  const Platz = class extends Vorlauf {
    // HvBase bindet _onChange schon beim Anlegen: dieser Umweg findet auch die nachgeladene Fassung
    _onChange(e) { super._onChange(e); }
  };
  einhaengen = (teile) => Object.setPrototypeOf(Platz.prototype, teile(Vorlauf).prototype);
  return Platz;
};

export { asFirstRun, NachladeMixin };
