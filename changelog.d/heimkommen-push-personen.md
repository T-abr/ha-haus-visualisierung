### Neu
- Push-Meldungen je Person: Handys werden automatisch über die Companion-App den Personen zugeordnet (von Hand
  änderbar). Je Person einstellbar sind Stufen, „nur wenn zuhause“ bzw. „nur wenn unterwegs“, Themen (unter
  „Erweitert“) und eine Ruhezeit nach Uhrzeit oder solange der Hausmodus „Nacht“ ist. In der Ruhezeit kommen
  Warnungen und Hinweise lautlos an, Alarme immer laut; nicht quittierte Alarme eskalieren weiter an alle.
  Dienste ohne Person (z. B. Telegram) stehen als „Weitere Empfänger“ zur Wahl.
- Heimkommen (Einstellungen → Sicherheit → Heimkommen): erkennt aus dem GPS-Standort, wer gerade nach Hause kommt,
  und schätzt die Ankunft (ein Fahrzeit-Sensor wie Waze hat Vorrang). Schild „10′“ am Personenbild in der Kopfzeile,
  Hinweis im Bildschirmschoner und Popup „… kommt heim“ an den Wanddisplays (ohne neue Firmware). Ab der
  eingestellten Minutenzahl gibt es auf Wunsch eine leise Push-Meldung an alle, die zuhause sind, und je Person
  werden Szenen, Lichter, Schalter oder Skripte eingeschaltet und die Lüftung auf einen Modus gestellt,
  standardmäßig nur, wenn niemand zuhause ist. Alarmanlage und Türschloss werden nie automatisch geschaltet.

### Geändert
- Die bisherige Empfängerliste der Push-Meldungen wird beim ersten Öffnen der Einstellungen auf Personen und
  weitere Empfänger umgestellt; bis dahin gilt sie unverändert weiter.
- Entwarnen und Entfernen einer Push-Meldung geht nur an die Handys, die sie bekommen haben.

### Tests
- Backend: Empfänger je Person, Ruhezeit, Themen, Ort, alte Empfängerliste, Heimkommen mit GPS und Fahrzeit-Sensor.
- Bedienprüfungen: Push je Person, Schild am Personenbild, Abschnitt „Heimkommen“.
