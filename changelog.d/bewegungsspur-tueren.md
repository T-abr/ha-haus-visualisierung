### Neu
- Grundriss: Neues Editor-Werkzeug „Türen“. Ein Tipp auf die Wand zwischen zwei Räumen setzt eine Tür, ein Tipp auf die Tür entfernt sie. Bei einem SVG-Plan werden Türen (Türbögen und Elemente mit „Tür“/„door“ im Namen) erkannt und zum Übernehmen vorgeschlagen.

### Verbessert
- Grundriss: Die Bewegungsspur führt von Melder zu Melder (platzierter Bewegungsmelder, sonst Raummitte) und über den kürzesten Weg durch die Türen statt quer durch die Wände. Ohne gesetzte Tür nimmt sie die Mitte der gemeinsamen Wand, ganz ohne Verbindung eine gestrichelte Linie.

### Tests
- Bewegungsspur durch gesetzte Türen, Ersatz an der gemeinsamen Wand, gestrichelt ohne Weg; Editor: Türen setzen, entfernen, aus dem SVG erkennen und übernehmen; Backend prüft `doors`.
