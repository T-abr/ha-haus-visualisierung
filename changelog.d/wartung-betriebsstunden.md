### Neu
- Wartung nach Betriebsstunden: Eine Aufgabe wird nach Zeit, nach Betriebsstunden oder nach dem fällig, was zuerst
  eintritt. Die Stunden liefert ein Stundenzähler (Sensor in h, z. B. über den HA-Helfer „Verlaufsstatistik“);
  „Erledigt“ merkt sich den Zählerstand. Beim Wählen des Zählers wird der aktuelle Stand als Startstand übernommen.
- Lüftungsfilter der CW300 als feste Aufgabe auf der Seite „Wartung“ (abschaltbar in Einstellungen → Haustechnik →
  Wartungsplaner): Laufzeit und Wechselintervall kommen von der Lüftung, „Erledigt“ setzt nach einer Rückfrage die
  Filterlaufzeit an der Lüftung zurück, „Rückgängig“ stellt sie wieder her.

### Geändert
- Die Meldung „Filter wechseln“ der Lüftung kommt jetzt aus der Wartung („Wartung fällig · Lüftungsfilter (CW300)“);
  die Regel „Lüftung“ meldet nur noch Störungen, solange die feste Aufgabe eingeschaltet ist.

### Tests
- Backend: Betriebsstunden (Zählerstand, Zurücksetzen des Zählers, „beides“), Erledigt mit Zählerstand, CW300-Filter
  zurücksetzen und wiederherstellen, keine doppelte Filtermeldung. Bedienprüfungen: Abschnitt „Wartung nach Betriebsstunden“.
