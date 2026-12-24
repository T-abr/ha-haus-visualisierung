#!/usr/bin/env python3
"""Neue Version setzen.

  python3 scripts/bump_version.py patch|minor|major|X.Y.Z [--beta] [--commit] [--tag] [--immer]

Einzige Quelle ist manifest.json. Das Skript überträgt die Nummer nach const.py und ins
Frontend (frontend/modules/version.js) und fügt die Einträge aus changelog.d/ (plus einen noch vorhandenen
Abschnitt „## Unveröffentlicht“) als neuen Versionsabschnitt ins CHANGELOG.md ein; die Dateien werden gelöscht
(siehe scripts/changelog.py). Ohne „### Performance“ (Ergebnis von tests/perf/measure.py) wird keine Version gesetzt.
--immer: fehlt „### Performance“, gibt es nur eine Warnung; ohne Einträge bekommt die neue Version einen leeren
Abschnitt. Fehlerhafte Eintragsdateien brechen immer ab.
--beta: Vorabversion der Zielversion, z. B. minor bei 5.5.0 → 5.6.0-beta.1; gezählt wird nach den vorhandenen
Git-Tags v5.6.0-beta.*. Der Stand ist nur für den Beta-Tag gedacht und gehört nicht auf main.
"""
import argparse
import datetime as dt
import re
import subprocess
import sys

from _versions import CHANGELOG, ROOT, manifest_version, write_version
from changelog import dateien, sammeln, unveroeffentlicht



def next_version(cur: str, part: str) -> str:
    if re.fullmatch(r"\d+\.\d+\.\d+", part):
        return part
    major, minor, patch = (int(x) for x in cur.split("."))
    if part == "major":
        return f"{major + 1}.0.0"
    if part == "minor":
        return f"{major}.{minor + 1}.0"
    if part == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise SystemExit(f"Unbekannt: {part}")


def next_beta(ziel: str) -> str:
    """Nächste freie Vorabversion zur Zielversion (nach den Git-Tags, vorher: git fetch --tags)."""
    tags = subprocess.run(["git", "tag", "--list", f"v{ziel}*"], cwd=ROOT, check=True, capture_output=True, text=True).stdout.split()
    if f"v{ziel}" in tags:
        raise SystemExit(f"Version {ziel} ist schon veröffentlicht, davon gibt es keine Beta mehr.")
    nummern = [int(m[1]) for t in tags if (m := re.fullmatch(rf"v{re.escape(ziel)}-beta\.(\d+)", t))]
    return f"{ziel}-beta.{max(nummern, default=0) + 1}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("part")
    ap.add_argument("--beta", action="store_true")
    ap.add_argument("--commit", action="store_true")
    ap.add_argument("--tag", action="store_true")
    ap.add_argument("--immer", action="store_true")
    args = ap.parse_args()

    cur = manifest_version()
    new = next_version(cur, args.part)
    if args.beta:
        new = next_beta(new)
    text = CHANGELOG.read_text(encoding="utf-8")
    today = dt.date.today().isoformat()
    body, fehler = sammeln(text)
    if fehler:
        print("Einträge für das CHANGELOG fehlerhaft:\n" + "\n".join(fehler))
        return 1
    if not body:
        msg = "Keine Einträge in changelog.d/ (und kein Abschnitt „## Unveröffentlicht“ im CHANGELOG.md)."
        if not args.immer:
            print(msg)
            return 1
        print(f"::warning::{msg} Die neue Version bekommt einen leeren Abschnitt.")
        body = "- Keine Einträge."
    elif "### Performance" not in body:
        msg = "Unter den Einträgen fehlt „### Performance“ – erst tests/perf/measure.py laufen lassen (changelog.d/performance.md)."
        if not args.immer:
            print(msg)
            return 1
        print(f"::warning::{msg}")
    abschnitt = f"## {new} – {today}\n\n{body}\n\n"
    alt = unveroeffentlicht(text)
    if alt:
        text = text[:alt[1]] + abschnitt + text[alt[2]:]
    else:
        head, sep, rest = text.partition("\n## ")
        text = f"{head.rstrip()}\n\n{abschnitt}" + (sep.lstrip("\n") + rest if sep else "")

    CHANGELOG.write_text(text.rstrip("\n") + "\n", encoding="utf-8")
    for p in dateien():
        p.unlink()
    write_version(new)
    print(f"{cur} → {new}")

    if args.commit:
        subprocess.run(["git", "add", "-A"], cwd=ROOT, check=True)
        subprocess.run(["git", "commit", "-m", f"Version {new}"], cwd=ROOT, check=True)
    if args.tag:
        subprocess.run(["git", "tag", f"v{new}"], cwd=ROOT, check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
