### Performance
- Grundriss: Editor und 3D-Ansicht stehen in eigenen Modulen (`grundriss-editor.js`, `grundriss-3d.js`) und werden erst geladen,
  wenn der Abschnitt „Grundriss“ in den Einstellungen bzw. die 3D-Ansicht geöffnet wird. Beim Start des Panels lädt
  `grundriss.js` damit 94 statt 154 KB (−39 %).

### Tests
- `tests/changed.py`: die neuen Module wählen die Gruppe „grundriss“.
