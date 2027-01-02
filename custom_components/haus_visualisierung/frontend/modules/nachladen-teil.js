/* Haus Visualisierung – Teile des Panels, die nachladen.js erst bei Bedarf holt: Einstellungen und Einrichtungsassistent. */

import { AssistentMixin } from "./assistent.js";
import { EinstAktionenMixin } from "./einstellungen-aktionen.js";
import { EinstellungenMixin } from "./panel-einstellungen.js";
import { setupChecks } from "./system.js";

const teile = (Base) => AssistentMixin(EinstAktionenMixin(EinstellungenMixin(Base)));

if (window.__HAUS_VIS__) window.__HAUS_VIS__.setupChecks = setupChecks;  // für Tests

export { teile };
