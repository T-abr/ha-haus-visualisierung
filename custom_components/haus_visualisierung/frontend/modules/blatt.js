/* Haus Visualisierung – Blätter: gemeinsame Verwaltung aller Fenster, die über der Seite liegen (Rückfrage, PIN, Alarmanlage,
 * Saugroboter, Personen, Szenen, „Gute Nacht“, Karte, Klingel, Durchsage, Essensplan). Ein Neuaufbau ersetzt das ganze HTML des
 * Panels: Offene Blätter merken sich vorher (blattMerken) und hängen sich danach wieder ein (blattHalten), samt Eingaben, Fokus und
 * Bildlauf. Beim Wechsel der Seite schließen sie. Tasten bekommt nur das oberste Blatt; Escape schließt es.
 * Jedes Modul baut sein Element selbst und meldet es mit blattAuf an, blattWeg nimmt es weg. */

const liste = (p) => (p._blaetter ||= []);
const wurzel = (p) => p.shadowRoot.querySelector(".app") || p.shadowRoot;

/** Blatt zeigen. o: { zu (schließen ohne Ergebnis, ruft am Ende blattWeg), taste(ev) → true = erledigt, neu (nach dem Wiedereinhängen auffrischen),
 *  bleibt (auch beim Wechsel der Seite offen lassen) } */
function blattAuf(p, el, o) {
  liste(p).push({ el, ...o });
  wurzel(p).appendChild(el);
  if (p._blattTaste) return;
  p._blattTaste = (ev) => {
    const b = liste(p).at(-1);
    if (!b || !b.el.isConnected) return;
    if (b.taste && b.taste(ev)) { ev.preventDefault(); ev.stopImmediatePropagation(); return; }
    // ev.hvBlatt: schon verbraucht, die Notfall-Ansicht darunter bleibt offen (design-notfall.js)
    if (ev.key === "Escape") { ev.hvBlatt = true; b.zu(); }
  };
  window.addEventListener("keydown", p._blattTaste, true);
}
/** Blatt wegnehmen; ohne offenes Blatt hört niemand mehr auf Tasten */
function blattWeg(p, el) {
  if (!el) return;
  el.remove();
  p._blaetter = liste(p).filter((b) => b.el !== el);
  if (p._blaetter.length || !p._blattTaste) return;
  window.removeEventListener("keydown", p._blattTaste, true);
  p._blattTaste = null;
}
/** Alle schließen (Panel geschlossen) */
const blattAlleZu = (p) => [...liste(p)].reverse().forEach((b) => b.zu());

/** Vor dem Neuaufbau; gleich = dieselbe Seite. Liefert den Stand für blattHalten. */
function blattMerken(p, gleich) {
  if (!gleich) [...liste(p)].reverse().forEach((b) => { if (!b.bleibt) b.zu(); });
  const l = liste(p), fokus = p.shadowRoot.activeElement;
  return {
    meldung: p.shadowRoot.querySelector(".toast"),
    fokus: fokus && l.some((b) => b.el.contains(fokus)) ? fokus : null,
    lauf: l.flatMap((b) => [b.el, ...b.el.querySelectorAll("*")]).filter((e) => e.scrollTop > 0).map((e) => [e, e.scrollTop]),
  };
}
/** Nach dem Neuaufbau: offene Blätter und die laufende Meldung wieder einhängen */
function blattHalten(p, stand) {
  for (const b of liste(p)) { wurzel(p).appendChild(b.el); if (b.neu) b.neu(); }
  for (const [e, y] of stand.lauf) e.scrollTop = y;
  if (stand.fokus && stand.fokus.isConnected) stand.fokus.focus({ preventScroll: true });
  if (stand.meldung) p.shadowRoot.appendChild(stand.meldung);
}

export { blattAlleZu, blattAuf, blattHalten, blattMerken, blattWeg };
