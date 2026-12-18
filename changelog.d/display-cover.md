### Behoben
- 4"-Display, Seite „Musik“: Das Cover erscheint jetzt. Die Integration suchte den Zugangsschlüssel des Players als
  Attribut `access_token`, das haben aber nur Kameras; bei Mediaplayern steht er nur an der Entität. Die Cover-Adresse
  blieb deshalb immer leer.

### Tests
- Backend: Cover-Adresse mit dem Schlüssel der Entität, Abruf liefert JPEG 220 × 220, falscher Schlüssel 401.
