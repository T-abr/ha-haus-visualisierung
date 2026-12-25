/* Haus Visualisierung – Hausbaukasten: Abschnitt in Einstellungen → Haus. Bedienung (hausbau-editor.js), Rechnung (hausbau-form.js),
 * 3D-Modell (hausbau-3d.js) und three.js lädt das Panel erst, wenn der Abschnitt geöffnet ist. Backend: hausbau.py. */

import { icon } from "./grundlagen.js";

let _laden = null;
const hausbauHTML = () => `<div class="set glass"><h2>${icon("mdi:home-edit")}Hausbaukasten</h2>
    <p class="hint">Baut dein Haus als 3D-Modell, von außen und jede Etage von innen: Räume, Maße, Fenster und Türen kommen aus dem Abschnitt „Grundriss“, hier kommen Dach, Farben, Anbauten, Garten, Autos und Möbel dazu. Das Modell ist die Grundlage für ein eigenes Hauspaket; die fertigen Bilder daraus zu rechnen folgt in einer späteren Version.</p>
    <div class="hbed" data-u="hausbau">Lädt …</div></div>`;
function mountHausbau(el, p) {
  if (!_laden) {
    _laden = import("./hausbau-editor.js")
      .catch((err) => { _laden = null; console.warn("Hausbaukasten nicht geladen", err); el.textContent = "Der Hausbaukasten konnte nicht geladen werden."; });
  }
  _laden.then((m) => { if (m && el.isConnected) m.mountEditor(el, p); });
}

export { hausbauHTML, mountHausbau };
