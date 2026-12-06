#!/usr/bin/env python3
"""Prüft, ob manifest.json, const.py und das Frontend dieselbe Version tragen und changelog.d/ in Ordnung ist."""
import sys

from _versions import found_versions
from changelog import dateien, pruefen


def main() -> int:
    found = found_versions()
    ref = found["manifest.json"]
    bad = {k: v for k, v in found.items() if v != ref}
    for k, v in found.items():
        print(f"{'✓' if v == ref else '✗'} {k}: {v}")
    if bad:
        print(f"Versionen stimmen nicht überein (Quelle: manifest.json = {ref}). Mit scripts/bump_version.py {ref} angleichen.")
        return 1
    fehler = pruefen()
    for f in fehler:
        print(f"✗ {f}")
    if fehler:
        print("Einträge in changelog.d/ korrigieren (Aufbau: scripts/changelog.py).")
        return 1
    print(f"✓ changelog.d: {len(dateien())} Eintragsdatei(en)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
