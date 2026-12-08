### Neu
- Grundriss: Alle Etagen werden an den Außenmauern ausgerichtet und erscheinen gleich groß und deckungsgleich (beim
  Wechseln, nebeneinander, in der 3D-Ansicht und mit Dach), unabhängig von Format, Größe und Rand der Bilder.
  Der Rahmen der Außenmauern kommt automatisch aus den Innenräumen; im Editor lässt er sich mit dem neuen Werkzeug
  „Außenmauern“ je Etage aufziehen („Automatisch“ setzt ihn zurück). Der Plan zeigt nur noch den gezeichneten Bereich plus Rand.

### Tests
- Bedienprüfung „GR-Mauern“: gleiche Größe und Lage bei unterschiedlichen Bildern, gesetzter Rahmen, 3D, Editor-Werkzeug.
- Backend: Feld `walls` im Layout wird geprüft und begrenzt.
