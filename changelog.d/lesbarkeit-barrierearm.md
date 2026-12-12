### Neu
- Wandpanel: Option „Große Schrift“ (Einstellungen → Wandpanel, je Gerät auch unter „Verbundene Geräte“). Die Seiten
  werden etwa 15 % größer; Leiste und Bildschirmschoner bleiben, wie sie sind.
- Tastaturbedienung: Raumkacheln, Gerätekacheln, Energiekarten und Grundriss-Räume sind per Tab erreichbar und schalten
  mit Enter oder Leertaste; ein Fokusrahmen zeigt, wo man gerade ist.

### Verbessert
- Lesbarkeit: keine Schrift mehr unter 12 px, Nebentexte (`--hv-faint`) deutlich kontrastreicher; in Dashboard-Karten
  folgen sie der sekundären Textfarbe des Themes statt der Farbe für deaktivierten Text.
- Screenreader: alle Knöpfe, die nur ein Symbol zeigen, haben eine Beschriftung (`aria-label`).
- „Bewegung reduzieren“ des Systems schaltet jetzt alle Animationen und Übergänge ab, nicht nur einzelne.

### Tests
- Bedienprüfung „barrierearm“: Mindestschrift, Beschriftung der Symbolknöpfe, Fokusrahmen, Enter auf der Raumkachel,
  Bewegung reduzieren, Große Schrift nur am Wandpanel ohne Querscrollen.
