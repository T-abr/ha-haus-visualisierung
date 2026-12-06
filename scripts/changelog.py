#!/usr/bin/env python3
"""CHANGELOG-Einträge als eigene Dateien in changelog.d/ (vermeidet Merge-Konflikte im CHANGELOG.md).

Jeder Pull Request legt eine Datei changelog.d/<thema>.md an, z. B. changelog.d/handy-navigation.md:

    ### Neu
    - **Etwas Neues:** …

    ### Tests
    - Bedienprüfung „…“

Erlaubte Überschriften: siehe ABSCHNITTE. Beim Release fügt scripts/bump_version.py alle Dateien (und einen
eventuell noch vorhandenen Abschnitt „## Unveröffentlicht“ im CHANGELOG.md) nach Überschrift zusammengefasst
unter der neuen Version ein und löscht die Dateien.

  python3 scripts/changelog.py            zeigt, was beim nächsten Release im CHANGELOG stünde
  python3 scripts/changelog.py --pruefen  prüft nur die Dateien (Aufbau, Überschriften)
"""
import re
import sys
from pathlib import Path

from _versions import CHANGELOG, ROOT

ORDNER = ROOT / "changelog.d"
# Reihenfolge im fertigen Versionsabschnitt
ABSCHNITTE = ("Neu", "Behoben", "Geändert", "Verbessert", "Performance", "Tests")
UNRELEASED_RE = re.compile(r"^## Unveröffentlicht[ \t]*$", re.M)  # nur die Überschrift, nicht Erwähnungen im Text


def dateien() -> list[Path]:
    """Alle Eintragsdateien, nach Namen sortiert (README.md im Ordner zählt nicht)."""
    if not ORDNER.is_dir():
        return []
    return sorted(p for p in ORDNER.glob("*.md") if p.name.lower() != "readme.md")


def zerlegen(text: str, quelle: str) -> tuple[dict[str, list[str]], list[str]]:
    """Text mit „### Überschrift“-Blöcken → {Überschrift: Zeilen}, dazu Fehlermeldungen."""
    teile: dict[str, list[str]] = {}
    fehler: list[str] = []
    aktuell = None
    for nr, zeile in enumerate(text.splitlines(), 1):
        if zeile.startswith("### "):
            aktuell = zeile[4:].strip()
            if aktuell not in ABSCHNITTE:
                fehler.append(f"{quelle}:{nr}: unbekannte Überschrift „### {aktuell}“ (erlaubt: {', '.join(ABSCHNITTE)})")
            teile.setdefault(aktuell, [])
        elif zeile.startswith("#"):
            fehler.append(f"{quelle}:{nr}: nur Überschriften „### …“ erlaubt, nicht „{zeile.split()[0]}“")
        elif zeile.strip():
            if aktuell is None:
                fehler.append(f"{quelle}:{nr}: Text vor der ersten Überschrift „### …“")
                continue
            teile[aktuell].append(zeile.rstrip())
    for k, zeilen in teile.items():
        if not zeilen:
            fehler.append(f"{quelle}: Abschnitt „### {k}“ ist leer")
    if not teile and not fehler:
        fehler.append(f"{quelle}: keine Einträge")
    return teile, fehler


def unveroeffentlicht(text: str) -> tuple[str, int, int] | None:
    """Inhalt von „## Unveröffentlicht“ im CHANGELOG.md samt Start/Ende des ganzen Abschnitts, sonst None."""
    m = UNRELEASED_RE.search(text)
    if not m:
        return None
    rest = text[m.end():]
    n = rest.find("\n## ")
    ende = m.end() + (n + 1 if n >= 0 else len(rest))
    return text[m.end():ende], m.start(), ende


def pruefen() -> list[str]:
    fehler: list[str] = []
    for p in dateien():
        fehler += zerlegen(p.read_text(encoding="utf-8"), str(p.relative_to(ROOT)))[1]
    return fehler


def sammeln(changelog_text: str) -> tuple[str, list[str]]:
    """Zusammengefasster Inhalt für die nächste Version (ohne Versionsüberschrift), dazu Fehlermeldungen."""
    alle: dict[str, list[str]] = {}
    fehler: list[str] = []
    quellen = []
    alt = unveroeffentlicht(changelog_text)
    if alt and alt[0].strip():
        quellen.append(("CHANGELOG.md (Unveröffentlicht)", alt[0]))
    quellen += [(str(p.relative_to(ROOT)), p.read_text(encoding="utf-8")) for p in dateien()]
    for name, text in quellen:
        teile, f = zerlegen(text, name)
        fehler += f
        for k, zeilen in teile.items():
            alle.setdefault(k, []).extend(zeilen)
    reihenfolge = [k for k in ABSCHNITTE if k in alle] + [k for k in alle if k not in ABSCHNITTE]
    body = "\n\n".join(f"### {k}\n" + "\n".join(alle[k]) for k in reihenfolge if alle[k])
    return body, fehler


def main() -> int:
    if "--pruefen" in sys.argv[1:]:
        fehler = pruefen()
        print("\n".join(fehler) if fehler else f"✓ changelog.d: {len(dateien())} Datei(en) in Ordnung")
        return 1 if fehler else 0
    body, fehler = sammeln(CHANGELOG.read_text(encoding="utf-8"))
    for f in fehler:
        print(f"✗ {f}", file=sys.stderr)
    print(body or "(keine Einträge)")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
