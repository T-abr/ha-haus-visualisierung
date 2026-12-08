### Neu
- Grundriss: Neues Editor-Werkzeug „Türen“. Ein Tipp auf die Wand zwischen zwei Räumen setzt eine Tür, ein Tipp auf die Tür entfernt sie. Bei einem SVG-Plan werden Türen (Türbögen und Elemente mit „Tür“/„door“ im Namen) erkannt und zum Übernehmen vorgeschlagen. Mit „Treppe“ lässt sich je Etage die Treppe markieren.
- Grundriss: Die Bewegungsspur erkennt Etagenwechsel. Sie läuft zur Treppe und zeigt dort „↑ OG 12:03“, auf der anderen Etage beginnt sie mit „von EG“ an der Treppe; ohne gesetzte Treppe steht die Markierung am Melder. In der 3D-Ansicht verbindet eine senkrechte Linie die Etagen.

### Verbessert
- Grundriss: Die Bewegungsspur führt von Melder zu Melder (platzierter Bewegungsmelder, sonst Raummitte) und über den kürzesten Weg durch die Türen statt quer durch die Wände. Ohne gesetzte Tür nimmt sie die Mitte der gemeinsamen Wand, ganz ohne Verbindung eine gestrichelte Linie. Bewegungen auf anderen Etagen unterbrechen die Linie, statt Räume fälschlich direkt zu verbinden.

### Tests
- Bewegungsspur durch gesetzte Türen, Ersatz an der gemeinsamen Wand, gestrichelt ohne Weg, Etagenwechsel mit Treppe, Markierung und 3D-Linie; Editor: Türen setzen, entfernen, aus dem SVG erkennen und übernehmen, Treppe setzen und entfernen; Backend prüft `doors`.
