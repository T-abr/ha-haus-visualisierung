### Neu
- Energie: bis zu 3 PV-Anlagen und 3 Akkus, je als eigener Knoten mit Namen und eigener Linie im Energiefluss (PV oben
  in einer Reihe, Akkus rechts untereinander). Einstellungen → Energie → „PV-Anlagen und Akkus“ (Name, Leistung,
  Ladestand, Kapazität, Vorzeichen); ohne Eintrag automatisch aus mehreren Labels bzw. Quellen im Energie-Dashboard,
  wenn die erste Anlage von dort kommt.
- Kopfzeile, Kennzahlen, Bilanz, Verlauf 24 h, berechneter Hausverbrauch, Wanddisplays und Energiewacht rechnen mit der
  Summe aller Anlagen; Gesamt-Ladestand nach Kapazität gewichtet (ohne Kapazität Mittelwert).

### Tests
- Bedienprüfungen „EM“ (Fluss mit mehreren Anlagen, Summen, Einstellungen, Handy ohne Überlappung) und „ED“ (zweiter Akku
  aus dem Energie-Dashboard); Backend-Tests für Bereinigen, Summen und automatische Erkennung.
