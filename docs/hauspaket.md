# Hauspaket

Das Design „3D-Haus“ zeigt fertig gerenderte Bilder deines Hauses. Sie kommen als **Hauspaket** in die Visualisierung:
eine ZIP-Datei mit den Bildern und einer Beschreibung `haus.json`, die sagt, wo auf den Bildern die Räume, Fenster,
Kameras usw. liegen. Am einfachsten rechnet sie der Hausbaukasten (Einstellungen → Haus → Hausbaukasten, Schritt „Bilder“) und übernimmt sie
gleich, mit zugeordneten Räumen. Wer selbst rendert, z. B. mit Blender, lädt die ZIP hoch unter Einstellungen → Haus → Hauspaket, ordnet die
Räume den Bereichen zu und speichert.
Bei Räumen mit mehreren Rollos lässt sich je Fenster das passende wählen. Bei den Autos lassen sich Ladestand und „zuhause“ (z. B. `device_tracker`) wählen; ohne Angabe steht das Auto immer da.

Das Paket zeigt dein echtes Haus. Es liegt nur in deinem Home Assistant (`/config/haus_visualisierung/hauspaket/`, also
auch in dessen Sicherung) und ist nur für angemeldete Benutzer abrufbar. Bilder, Grundrisse und Kamerastandorte bitte
nicht in ein öffentliches Repository oder in einen Fehlerbericht legen.

## Inhalt der ZIP

`haus.json` und alle Bilder liegen nebeneinander, entweder direkt in der ZIP oder gemeinsam in einem Ordner. Bilder
sind PNG, JPG (Endung `.jpg`) oder WebP, die Namen bestehen aus Buchstaben, Ziffern, `-` und `_`. Grenzen: ZIP 100 MB, je Bild
12 MB, ausgepackt 150 MB, 1000 Bilder. Dateien, die `haus.json` nicht nennt, werden nicht übernommen.

```json
{
  "format": 1,
  "name": "Beispielhaus",
  "stand": "2026-12-24",
  "etagen": [
    {
      "id": "eg", "name": "Erdgeschoss", "w": 900, "h": 675,
      "bilder": {"tag": "eg-tag.webp", "abend": "eg-abend.webp", "nacht": "eg-nacht.webp"},
      "boden": "eg-boden.webp",
      "raeume": [
        {
          "id": "wohnen", "name": "Wohnzimmer", "x": 240, "y": 160,
          "flaechen": [[[40, 40], [440, 40], [440, 280], [40, 280]]],
          "licht": {"bilder": {"abend": "eg-wohnen-licht.webp"}, "x": 30, "y": 20, "w": 430, "h": 290}
        }
      ]
    }
  ],
  "aussen": {
    "wand": {
      "w": 1280, "h": 800,
      "bilder": {"abend": "haus-abend.jpg"},
      "raeume": [],
      "autos": [{"id": "auto1", "name": "Auto", "x": 300, "y": 600,
                 "ebene": {"bilder": {"abend": "auto1.webp"}, "x": 200, "y": 520, "w": 220, "h": 130}}],
      "rollos": [{"id": "wohnen", "name": "Wohnzimmer", "raum": "wohnen", "ecken": [[500, 440], [560, 442], [560, 520], [500, 518]],
                  "ebene": {"bilder": {"tag": "rollo-wohnen-tag.webp", "abend": "rollo-wohnen-abend.webp"}, "x": 496, "y": 436, "w": 68, "h": 88}}],
      "punkte": [{"art": "fenster", "name": "Fenster vorn", "raum": "wohnen", "x": 520, "y": 480},
                 {"art": "kamera", "name": "Einfahrt", "x": 700, "y": 300, "blick": [[700, 300], [500, 700], [900, 700]]}]
    }
  },
  "nah": {
    "wohnen": {
      "w": 1680, "h": 1050,
      "bilder": {"tag": "nah-wohnen-tag.webp", "abend": "nah-wohnen-abend.webp", "nacht": "nah-wohnen-nacht.webp"},
      "raeume": [{"id": "wohnen", "name": "Wohnzimmer", "x": 640, "y": 500, "flaechen": [[[200, 200], [1000, 200], [1000, 800], [200, 800]]],
                  "licht": {"bilder": {"abend": "nah-wohnen-licht.webp"}, "x": 100, "y": 100, "w": 1000, "h": 800}}],
      "punkte": [{"art": "fenster", "name": "Fenster", "x": 300, "y": 260}, {"art": "lautsprecher", "name": "Regal", "x": 700, "y": 320}]
    }
  }
}
```

## Angaben

Alle Positionen zählen von links oben in den Einheiten, die `w` und `h` der Etage bzw. Ansicht vorgeben. Die Bilder
dürfen höher aufgelöst sein, müssen aber dasselbe Seitenverhältnis haben. Kennungen (`id`) bestehen aus Kleinbuchstaben, Ziffern
und `_`; bleiben sie in einem neuen Paket gleich, bleibt auch die Zuordnung zu den Bereichen erhalten.

| Angabe | Bedeutung |
| --- | --- |
| `format` | immer `1` |
| `name`, `stand` | Anzeige in den Einstellungen |
| `etagen` | mindestens eine; `bilder` ist das Grundbild ohne eingeschaltetes Licht |
| `bilder` | ein Bild je Tageszeit `tag`, `abend`, `nacht`; mindestens eins, fehlende ersetzt der Abend bzw. ein vorhandenes. Gewählt wird nach der Höhe der Sonne: Tag über 4°, Nacht unter −8°, dazwischen Abend |
| `bilder.morgen` | freiwillig, nur außen sinnvoll: tief stehende Sonne von der anderen Seite. Zu sehen vormittags bei klarem Himmel, solange die Sonne zwischen −3° und 8° steht |
| `bilder.tag_regen` … | freiwillig, nur außen sinnvoll: Tageszeit und Wetter, also `tag_`, `abend_` oder `nacht_` mit `bedeckt`, `regen` (nasser Boden) oder `schnee`. Gewählt wird nach der Wetter-Entität. Fehlt ein Bild, gilt bei Regen und Schnee das bedeckte, sonst das der Tageszeit. Hat eine Ansicht solche Bilder, legt die Visualisierung fallenden Regen und Schnee, Nebel und Blitze darüber; ins Bild gehören sie nicht. Autos und Rollos nehmen dieselben Angaben |
| `aussen.*.jahr` | freiwillig: eigene Grundbilder für `herbst` und `winter`, je mit denselben Schlüsseln wie `bilder` (`{"herbst": {"tag": …, "tag_regen": …}, "winter": {…}}`); `bilder` bleibt das grüne Haus für Frühling und Sommer. Ohne Autos, Tonnen und mit offenen Rollos, deren Ebenen gelten das ganze Jahr. Fehlt ein Wetterbild, gilt das bedeckte oder klare der Jahreszeit, sonst das Bild aus `bilder`; Schnee im Herbst nimmt das Winterbild. Gewechselt wird an festen Tagen, einstellbar unter Einstellungen → Haus → Hauspaket |
| `aussen.*.weihnacht` | freiwillig: Weihnachtsbeleuchtung als aufhellende Ebene (`bilder`, `x`, `y`, `w`, `h`), auf Schwarz gerendert, nur mit dem Licht der Ketten. Mit offenen Rollos rechnen; das Licht auf den Rollos leitet das Panel daraus ab. Für Schnee darf es eigene Bilder geben (`abend_schnee` …) |
| `etagen[].boden` | freiwillig: Bild so groß wie das Grundbild, das nur dort deckend ist, wo der Boden zu sehen ist (nicht hinter Wänden und Möbeln). Raumfarben, Bewegungsspur und Energiefluss erscheinen dann nur dort. In Blender: Boden einfärben, alles andere als Aussparung (Holdout) rendern. Fehlt es, liegt die Farbe weich und etwas kleiner in der Raumfläche |
| `raeume[].name` | Räume mit demselben Namen auf mehreren Etagen, z. B. das Treppenhaus, bekommen beim Hochladen denselben Bereich; ihr Licht geht überall gemeinsam an und aus. Jeder braucht eine eigene `id` (`treppe_eg`, `treppe_og`) und sein eigenes `licht`, im Grundbild bleibt die Lampe aus |
| `raeume[].x`, `y` | Mitte des Raumschilds |
| `raeume[].flaechen` | Bodenfläche als Vielecke (zum Antippen und Einfärben), auch mehrere je Raum |
| `raeume[].licht` | Bild mit dem Licht dieses Raums; wird aufhellend über das Grundbild gelegt (Schwarz bleibt unsichtbar) |
| `aussen` | Außenansichten: `wand` (Übersicht), `handy` (am Handy für Übersicht, Energie und Sicherheit), `energie`, `sicherheit`; alle freiwillig. Fehlt `energie`, nimmt die Seite `wand`; fehlt `sicherheit`, erscheint sie im Aufbau von „Dunkel“ |
| `aussen` für Alltagsseiten | `kalender` (Haus mit Platz für die Mülltonnen), `musik` (Raum mit Lautsprechern), `listen` (z. B. Küche), `pflege` (Technikraum); alle freiwillig. Fehlt `kalender`, nimmt die Seite `wand`; fehlen `musik` oder `listen`, die Nahansicht des Raums; fehlt `pflege`, die Etagen. Alarme nutzen `wand` oder `sicherheit`, Automationen `wand`, beide nach Tageszeit und Wetter |
| `nah` | freiwillig: Räume aus der Nähe für die Raumseite, Schlüssel ist die `id` des Raums, Aufbau wie eine Außenansicht. In `raeume` steht der Raum selbst mit seinem `licht`. Fehlt ein Raum, zeigt die Raumseite den Ausschnitt des Etagenbilds. Karten liegen rechts, den Raum deshalb etwas links der Mitte zeigen |
| `aussen.*.tonnen` | für `kalender`, `wand` und `handy` (Übersicht), freiwillig: Mülltonnen als eigene, durchsichtige Ebenen: `{"art": "gelb", "ebene": {…}}` mit `art` `rest`, `bio`, `gelb` oder `blau`; zu sehen sind sie nur vor der Abfuhr. Hat die Ansicht Bilder für Morgen und Wetter, sollten die Tonnen dieselben Angaben haben |
| `aussen.musik.effekt` | freiwillig: Ebene (Bild, `x`, `y`, `w`, `h`), die aufhellend erscheint, solange Musik läuft, z. B. leuchtende Lautsprecher |
| `aussen.*.raeume` | wie bei den Etagen, z. B. Fenster eines Raums mit seinem Licht |
| `aussen.*.autos` | Autos als eigene, durchsichtige Ebene (`ebene`), damit sie nur zu sehen sind, wenn sie da sind |
| `aussen.*.rollos` | Fenster mit Rollo, freiwillig: `ecken` der Fensteröffnung in der Reihenfolge oben links, oben rechts, unten rechts, unten links; `raum` ist ein Raum des Pakets. `ebene` ist das Bild mit ganz geschlossenem Rollo (deckend), gezeigt wird davon von oben so viel, wie das Rollo unten ist. Steht vor dem Fenster ein Strauch, der sich mit der Jahreszeit ändert, darf `ebene` unter `jahr` eigene Bilder für `herbst` und `winter` haben (aufgebaut wie `aussen.*.jahr`). Ohne `ebene` zeichnet die Visualisierung Lamellen. Im Grundbild sollten die Rollos ganz offen sein |
| `aussen.*.punkte` | Stellen am Haus: `art` ist `fenster`, `tuer`, `tor`, `kamera`, `pv`, `akku`, `wallbox`, `speicher`, `haus`, `licht`, `lautsprecher`, `melder`, `heizung`, `lueftung` oder `korb`; `raum` freiwillig |
| `aussen.*.punkte[].blick` | nur bei `kamera`, freiwillig: Blickfeld als Vieleck |

### Was an den Punkten erscheint

- **Energie:** `pv` zeigt die Anlage mit demselben Namen, bei gleicher Anzahl die Anlagen der Reihe nach, sonst die Summe am ersten Punkt.
  `akku`, `wallbox` und `pv` sind mit `haus` durch laufende Linien verbunden; `speicher` zeigt den Warmwasserspeicher.
- **Sicherheit:** `fenster`, `tuer` und `tor` finden ihre Sensoren über `raum` (Bereich aus der Zuordnung und passende Geräteklasse), ohne
  Raum über den `name`, z. B. „Haustür“ (Kontakt, sonst Schloss). Ohne passende Entität oder ohne Raum und Namen bleibt der Punkt unsichtbar. `kamera` gehört zur
  Kamera, deren Name den Namen des Punkts enthält, sonst bei gleicher Anzahl der Reihe nach.
- **Raumseite** (`nah`): `fenster`, `tuer` und `tor` zeigen der Reihe nach die Kontakte des Raums, `melder` den Rauchmelder, `lautsprecher`
  die laufende Musik. Was es im Raum nicht gibt, bleibt unsichtbar.
- **Pflege:** `heizung`, `speicher`, `lueftung` und `akku` zeigen die passende Wartungsaufgabe (nach ihrem Titel) oder den Stand des Geräts.
- **Musik** und **Listen:** Schallringe am `lautsprecher`, die offenen Einträge am `korb`.

`x`, `y`, `w`, `h` einer Ebene (`licht`, `ebene`) sagen, wo das Bild auf dem Grundbild liegt; so müssen die Bilder nur den
nötigen Ausschnitt enthalten. Unbekannte Angaben werden übergangen.
