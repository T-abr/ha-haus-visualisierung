### Neu
- Karte „Grundlast & Stromfresser“ auf der Energie-Seite: Grundlast jeder Nacht (ruhigste Stunde zwischen 0 und 5 Uhr,
  aus der Langzeitstatistik wie im Energie-Dashboard), Verlauf der letzten 30 Nächte mit Schnitt, Vergleich der letzten
  3 Nächte mit den 4 Wochen davor und die 5 größten Verbraucher heute bzw. gestern mit Kosten.
- Warnregel „Grundlast“ (Hinweis): meldet, wenn die Grundlast der letzten 3 Nächte deutlich über den 4 Wochen davor liegt.
- PV-Ertrag gegen Prognose: Zeile „heute bisher … von … kWh erwartet“ in der Vorhersage-Karte, farbig bei Abweichung.
- Warnregel „PV-Ertrag“ (Warnung): Ertrag deutlich unter der Stundenprognose bis jetzt, oder die Anlage liefert
  30 Minuten lang nichts, obwohl Leistung erwartet ist.
- Einstellungen → Energie → „Grundlast und PV-Ertrag“: beide Regeln mit Hausmodi und Schwellen unter „Erweitert“.

### Geändert
- Die Wanddisplays holen die Stunden-Solarprognose über dieselbe Funktion wie die neue Regel (`energiewacht.py`).

### Tests
- Backend: Grundlast je Nacht, Anstiegsregel, PV-Prognose bis jetzt, Quellen aus dem Energie-Dashboard, Regeln mit
  Entwarnung und „PV liefert nichts“, dazu Grundlast und Stromfresser aus dem echten Recorder.
- Bedienprüfungen: Gruppe „grundlast“ (Karte, Umschalter Heute/Gestern, Vorhersage-Zeile, Einstellungen).
