/* Haus Visualisierung – Versionsnummer und Domäne. Die Version setzt scripts/bump_version.py. */

const VERSION = "6.0.0-beta.11";
const DOMAIN = "haus_visualisierung";
/** Adresse des Ordners frontend/ – auch im Release, wo die Module zusammengefasst an anderer Stelle liegen (scripts/buendeln.py).
 *  Immer hierüber auf eigene Dateien verweisen, nicht relativ zu import.meta.url. */
const FRONTEND = new URL(import.meta.url.replace(/[?#].*$/, "").replace(/(modules\/)?[^/]*$/, ""));

export { DOMAIN, FRONTEND, VERSION };
