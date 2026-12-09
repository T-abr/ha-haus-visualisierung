/* Haus Visualisierung – Briefkasten „Post ist da“: Knopf in der Kopfzeile (Tippen = geleert) und Zeile im
 * Bildschirmschoner. Ob Post da ist, entscheidet nur das Backend (briefkasten.py, Meldung „post“ im
 * Alarm-Schnappschuss); hier stehen Anzeige und die Erkennung der Sensoren (wie post_sensors in briefkasten.py). */

import { DOMAIN } from "./version.js";
import { esc, hasLabel, icon, setHidden, setText } from "./grundlagen.js";
import { ALARMS } from "./warnungen.js";

const POST_RE = /(briefkasten|briefeinwurf|postkasten|mailbox|letter ?box|post ?box)/i;
const CLEAR_RE = /(entnahme|entleer|geleert|leerung|t(ü|ue)r\b|door|retriev|empt)/i;
const POST_ICON = "mdi:mailbox-up-outline";
const label = (h, e) => `${e} ${(h.states[e] && h.states[e].attributes.friendly_name) || ""}`;

/** Sensoren des Briefkastens: { insert: [Einwurf], clear: [Entnahme] } */
function postSensors(h) {
  const found = Object.keys((h && h.states) || {}).filter((e) => e.startsWith("binary_sensor.")
    && (hasLabel(h, e, "haus_briefkasten") || POST_RE.test(label(h, e)))).sort();
  const clear = found.filter((e) => CLEAR_RE.test(label(h, e)));
  return { insert: found.filter((e) => !clear.includes(e)), clear };
}

/** Meldung „Post ist da“ aus dem Alarm-Schnappschuss: { at: "10:42" } oder null */
function postInfo(L) {
  const B = (L && L.alerts && L.alerts.builtin) || {};
  const a = ALARMS && ALARMS.alarms && ALARMS.alarms.post;
  if (B.post === false || !a) return null;
  const ts = (a.ts || a.since || 0) * 1000;
  return { at: ts ? new Date(ts).toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" }) : "" };
}
const postText = (p) => `Post ist da${p.at ? ` · ${p.at}` : ""}`;

/* ---------- Kopfzeile ---------- */
function postBtnHTML(h, L) {
  const B = (L && L.alerts && L.alerts.builtin) || {};
  if (B.post === false || !postSensors(h).insert.length) return "";
  return `<button class="termin glass hot post" data-u="post" data-act="post-clear" style="--tc:var(--hv-accent,#5aa0ff)" title="Tippen, wenn der Briefkasten geleert ist" hidden>${icon(POST_ICON)}<span class="tmt"></span></button>`;
}
function updatePost(el, ctx) {
  const p = postInfo(ctx._layout);
  setHidden(el, !p);
  if (p) setText(el, ".tmt", postText(p));
}
/** Tippen auf den Knopf: Briefkasten geleert */
async function postClear(ctx, el) {
  if (el) setHidden(el, true);
  try {
    await ctx._hass.callWS({ type: `${DOMAIN}/post_clear` });
    ctx._toast("Briefkasten geleert");
  } catch (err) {
    if (el) setHidden(el, false);
    ctx._toast(`Fehlgeschlagen: ${err && err.message ? err.message : err}`);
  }
}

/* ---------- Bildschirmschoner ---------- */
function saverPostHTML(L) {
  const p = postInfo(L);
  return p ? `<span class="svwaste hot" style="--tc:var(--hv-accent,#5aa0ff)">${icon(POST_ICON)}${esc(postText(p))}</span>` : "";
}

export { postBtnHTML, postClear, postInfo, postSensors, saverPostHTML, updatePost };
