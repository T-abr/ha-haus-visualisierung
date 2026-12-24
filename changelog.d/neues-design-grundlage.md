### Neu
- **Design je Gerät** (Einstellungen → Darstellung → Design, für andere Geräte unter „Verbundene Geräte“ → Bearbeiten):
  „3D-Haus“ und „Dunkel“ mit eigener Schrift, neuen Farben, Karten und einer schwebenden Navigation, dazu Drehregler und
  Lichtsäulen (Vorschau in den Einstellungen). Standard bleibt das bisherige Design. Die Seiten behalten vorerst ihren Aufbau.
- **Hauspaket** (Einstellungen → Haus → Hauspaket): eigene Hausbilder mit Positionen als ZIP hochladen, Räume den
  Bereichen zuordnen (Vorschlag nach Namen), Vorschau je Etage mit Licht. Das Paket bleibt in Home Assistant und ist nur für
  angemeldete Benutzer abrufbar; ohne Paket zeigt „3D-Haus“ das Design „Dunkel“. Aufbau der ZIP: `docs/hauspaket.md`.

### Behoben
- Grundriss: Hochgeladene Bilder ab etwa 128 KB konnten abgeschnitten gespeichert werden, jetzt wird immer der ganze Inhalt gelesen.

### Tests
- Hauspaket (Prüfung der Beschreibung, Upload, Auslieferung, Aufräumen), Design je Gerät und Regler, großer Grundriss-Upload;
  im Testaufbau mit einem erfundenen Beispielhaus.
