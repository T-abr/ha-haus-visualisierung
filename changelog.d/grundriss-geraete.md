### Neu
- Grundriss: Lampen, Fenster und Türen, Bewegungsmelder und Kameras lassen sich im Editor (Werkzeug „Geräte“) frei an ihre echte Stelle im Plan setzen und verschieben; sie rasten an Wänden ein. Platzierte Geräte zeigen ihren Zustand am eigenen Symbol (Licht gelb, offen rot, Bewegung pulsierend), ein Tipp auf eine Lampe schaltet nur diese. Nicht platzierte bleiben in der Symbolreihe unter dem Raumnamen.

### Geändert
- Grundriss: Raumfarbe nach Abweichung vom Soll des Thermostats im Raum in fünf Stufen (grün im Ziel ±0,5°, türkis/blau zu kühl, gelb/orange zu warm, je weiter weg desto kräftiger); ohne Thermostat gilt der Bereich 20–23 °C. Die Abweichung steht als Zahl unter der Temperatur, ein heizender Raum zeigt eine Flamme.

### Tests
- Bedienprüfungen „grundriss“: Farbe nach Soll-Abweichung, platzierte Geräte (Zustand, Symbolreihe, Licht einzeln), Editor (setzen, ziehen, vom Plan nehmen); Backend: Prüfung der `items`.
