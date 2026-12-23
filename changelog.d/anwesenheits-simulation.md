### Neu
- **Anwesenheits-Simulation:** Kein Licht mehr in Räumen, deren Rollos alle unten sind; Licht, das schon brennt, geht kurz
  nach dem Schließen aus. Räume, deren Licht man von außen sieht, lassen sich ausnehmen.
- Licht schaltet nur noch bei Dunkelheit und geht sonst an, sobald es dunkel wird.
- Rollos bleiben bei Sturm stehen und schließen nicht, solange im Raum ein Fenster oder eine Tür offen ist. Sie holen die
  Fahrt nach, sobald der Grund wegfällt.
- „Abwesend“: Start erst nach einer einstellbaren Wartezeit (Standard 2 Stunden) und bei Dunkelheit.
- Eine Lampe kann abends einen Fernseher nachahmen (Zeitfenster einstellbar).
- Vorschau für heute und Grund bei wartenden Lichtern in den Einstellungen, Schild „Simulation“ in der Kopfzeile.

### Verbessert
- Vorlage der Simulation sind nur noch Tage, an denen jemand zu Hause war und die Simulation nicht lief. Gute Tage werden
  dauerhaft gespeichert, unabhängig davon, wie lange der Recorder den Verlauf behält.
- Licht und Rollo eines Raums werden gemeinsam verschoben und bleiben in der echten Reihenfolge.
- Am Ende gehen die Lichter aus, die die Simulation eingeschaltet hat (abschaltbar).
- Nach einem Neustart von Home Assistant bleibt die Simulation bei der Vorlage des Tages.

### Tests
- Backend: Dunkelheit, Rollos, Fenster und Sturm, Vorlagetage, Abwesend, Aufräumen, Fernseher, Vorschau; Bedienprüfungen
  für die neuen Einstellungen, die Vorschau und das Schild.
