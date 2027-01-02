#!/usr/bin/env python3
"""Frontend für das Release zusammenfassen und verkleinern: python3 scripts/buendeln.py [Zielordner]

Im Repo bleibt das Frontend in einzelnen Modulen (ohne Build-Schritt, so läuft es auch direkt aus dem Repo). Für das
Installations-ZIP fasst esbuild sie zu wenigen Dateien zusammen, weil das Laden vieler kleiner Dateien der langsamste
Teil beim Öffnen des Panels ist. Die Adressen bleiben gleich:
- haus-visualisierung.js (Panel) und karten-loader.js (auf jeder HA-Seite, bleibt klein)
- modules/karten.js, nachladen-teil.js (Einstellungen), grundriss-3d.js, grundriss-editor.js …: weiterhin erst bei Bedarf
- modules/teil-<Prüfsumme>.js: gemeinsam genutzte Teile
- vendor/ unverändert
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

from _versions import COMP, ROOT

FRONTEND = COMP / "frontend"
ESBUILD = "esbuild@0.25.12"  # feste Version, damit derselbe Stand dasselbe Ergebnis liefert
EINSTIEGE = ("haus-visualisierung", "karten-loader")


def bei_bedarf() -> list[str]:
    """Eigene Module, die per import("./…") nachgeladen werden; sie behalten ihren Namen."""
    gefunden = set()
    for f in FRONTEND.rglob("*.js"):
        if "vendor" in f.relative_to(FRONTEND).parts:
            continue
        for m in re.findall(r'\bimport\("(\.[^"]+)"\)', f.read_text(encoding="utf-8")):
            gefunden.add((f.parent / m).resolve().relative_to(FRONTEND.resolve()).with_suffix("").as_posix())
    return sorted(gefunden)


def buendeln(ziel: Path) -> Path:
    """Zusammengefasstes Frontend nach ``ziel`` schreiben (der Ordner wird neu angelegt)."""
    if ziel.exists():
        shutil.rmtree(ziel)
    ziel.mkdir(parents=True)
    namen = [*EINSTIEGE, *bei_bedarf()]
    subprocess.run(["npx", "--yes", ESBUILD, *(f"{n}={FRONTEND / n}.js" for n in namen), "--bundle", "--splitting", "--format=esm",
                    "--minify", "--target=esnext", "--charset=utf8", "--chunk-names=modules/teil-[hash]", f"--outdir={ziel}",
                    "--log-level=warning"], check=True, cwd=ROOT)
    for f in FRONTEND.rglob("*"):  # alles außer den eigenen Modulen unverändert (vendor/ …)
        rel = f.relative_to(FRONTEND)
        eigen = f.suffix == ".js" and (len(rel.parts) == 1 or rel.parts[0] == "modules")
        if f.is_file() and not eigen and f.suffix != ".gz":
            (ziel / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, ziel / rel)
    return ziel


if __name__ == "__main__":
    out = buendeln(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "dist" / "frontend")
    js = [f for f in out.rglob("*.js") if "vendor" not in f.relative_to(out).parts]
    print(f"✓ {out}: {len(js)} Dateien, {sum(f.stat().st_size for f in js) // 1024} KB")
