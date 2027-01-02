"""Nur die Prüfungen ausführen, die zu geänderten oder neuen Dateien gehören (für die Entwicklung).

    python3 tests/changed.py            Änderungen gegenüber main prüfen (auch nicht committete und neue Dateien)
    python3 tests/changed.py --zeigen   nur anzeigen, was laufen würde
    python3 tests/changed.py --basis REF  gegen einen anderen Stand vergleichen (Standard: origin/main, sonst main)

Die Bedienprüfungen (tests/interact.py) sind in Gruppen aufgeteilt; aus den geänderten Dateien wird die
Auswahl bestimmt. Gemeinsam genutzte Module (Grundlagen, Modell, Panel, Stile …), das Harness und alles
Unbekannte im Frontend lösen alle Gruppen aus. Geänderte Abschnitte in tests/interact.py laufen selbst mit.
Die Backend-Tests (pytest) dauern nur Sekunden und laufen deshalb komplett, sobald Python-Code betroffen ist.

Die CI am Pull Request führt weiterhin immer alles aus.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = "custom_components/haus_visualisierung/frontend/"
ALLE = "*"

# Frontend-Datei (Pfad ab frontend/) → Gruppen der Bedienprüfungen (siehe python3 tests/interact.py --liste).
# Nicht aufgeführte Dateien im Frontend lösen alle Gruppen aus.
GRUPPEN_FUER = {
    # handy: prüft auf Raum- und Klimaseiten, dass nichts überlappt (Raum-Verläufe, Verlauf 24 h)
    "modules/klima.js": {"klima", "energie", "warnungen", "handy", "aufteilung"},
    "modules/verlauf.js": {"verlauf", "klima", "energie", "handy"},
    "modules/energie.js": {"energie", "panels"},
    "modules/solar.js": {"energie", "panels", "karten"},  # Anbindung an die Solar-Visualisierung
    "modules/technik.js": {"technik"},
    "modules/ladeplan.js": {"ladeplan", "technik", "energie"},  # Ladeplan der Wallbox (evcc): Karte, Strompreis, Einstellungen
    "modules/aufwachen.js": {"aufwachen"},  # Sanft aufwachen: Karte auf Raumseite und Übersicht, Einstellungen
    "modules/strompreis.js": {"energie", "technik"},
    "modules/panel-alarmseite.js": {"alarme"},
    "modules/panel-klingel.js": {"klingel", "kameras"},
    "modules/panel-wandpanel.js": {"wandpanel", "wetter", "barrierearm"},
    "modules/echo.js": {"wandpanel"},  # Echo-Modus (Echo Show im Browser Silk)
    "modules/wetter.js": {"wetter", "wandpanel", "kopfzeile", "prognose"},
    "modules/prognose.js": {"prognose", "grundlast"},
    "modules/grundlast.js": {"grundlast", "prognose", "energie"},  # Grundlast & Stromfresser, PV-Ertrag gegen Prognose
    "modules/heizanalyse.js": {"heizanalyse", "klima"},  # Heizungs-Analyse auf der Klimaseite
    "modules/gutenacht.js": {"gutenacht"},
    "modules/szenen.js": {"szenen"},
    "modules/anwesenheit.js": {"anwesenheit"},
    "modules/heimkommen.js": {"heimkommen", "wandpanel", "alarme"},  # Heimkommen: Schild in der Kopfzeile, Schoner, Einstellungen
    "modules/standorte.js": {"standorte", "heimkommen"},  # Standorte der Personen: „?“ am Personenbild, Einstellungen
    "modules/verkehr.js": {"verkehr", "wandpanel"},  # Verkehr: Karte Übersicht, Live-Karte, Schoner, Einstellungen
    "modules/saugroboter.js": {"saugroboter", "wandpanel", "wartung", "grundriss"},  # Karte, Räume, Raumseite, Pflege, Einstellungen
    "modules/personen.js": {"push"},  # Push je Person
    "modules/termine.js": {"termine", "wandpanel", "kopfzeile", "kalender"},
    "modules/kalender.js": {"kalender"},
    "modules/listen.js": {"listen"},
    "modules/rezeptideen.js": {"listen", "designseiten"},  # Essensplan: Karte „Neue Ideen“
    "modules/essen.js": {"listen", "designseiten"},  # Essensplan: Seite „Listen“, Übersicht, Schoner, Einstellungen
    "modules/musik.js": {"musik", "displays"},
    "modules/durchsage.js": {"durchsage"},  # Durchsage: Megafon, Blatt, Aufnahme, Einstellungen
    "modules/rueckblick.js": {"rueckblick"},
    "modules/jahresblick.js": {"rueckblick"},  # Jahresrückblick, beim Öffnen geladen
    "modules/zeitleiste.js": {"zeitleiste", "kameras"},
    "modules/geraete.js": {"geraete"},
    "modules/wartung.js": {"wartung", "aufteilung"},
    "modules/automationen.js": {"automationen", "aufteilung"},
    "modules/gewohnheiten.js": {"automationen", "designseiten"},  # Vorschläge aus Gewohnheiten: Seite Automationen, „Heute“, Einstellungen
    "modules/wanddisplay.js": {"displays"},
    "modules/standard.js": {"standard"},
    "modules/verbunden.js": {"verbunden", "design", "wandpanel", "standard", "barrierearm"},  # Verbundene Geräte (clients.py)
    "modules/design.js": {"design", "verbunden"},  # Design je Gerät: Schalter, Farben, Navigation
    "modules/regler.js": {"design"},  # Drehregler, Lichtsäule, Ring
    "modules/buehne.js": {"design", "designseiten", "grundriss"},  # Bild mit Licht, Autos, Schildern
    "modules/jahreszeit.js": {"design", "designseiten"},  # Herbst, Winter, Weihnachtsbeleuchtung am Haus
    "modules/design-personen.js": {"designseiten"},  # Personen und Hausmodus auf der Übersicht
    "modules/design-raeume.js": {"designseiten"},  # Räume je Etage unter dem 3D-Haus der Übersicht
    "modules/design-tag.js": {"designseiten"},  # Tagesrückblick am 3D-Haus der Übersicht
    "modules/design-notfall.js": {"designseiten", "wandpanel"},  # Notfall-Ansicht bei Rauch, Gas und Wasser
    "modules/design-heute.js": {"designseiten"},  # Abschnitt „Heute“ unter den Räumen
    "modules/design-seiten.js": {"designseiten"},  # Übersicht und Licht im neuen Design
    "modules/design-fachseiten.js": {"designseiten"},  # Klima, Energie und Sicherheit im neuen Design
    **{f"modules/design-{m}.js": {"designseiten"} for m in ("rahmen", "raum", "alltag", "haus")},  # Alltagsseiten im 3D-Haus
    "modules/design-rollos.js": {"designseiten"},  # Beschattung im neuen Design
    "modules/rollos.js": {"designseiten"},  # Rollos am Hausbild, Stand und Fahren
    "modules/design-weitere.js": {"design", "designseiten"},  # übrige Seiten, Schoner und Klingel im neuen Design (nur CSS)
    "modules/hausbau.js": {"hausbau"},  # Hausbaukasten: Abschnitt in Einstellungen → Haus
    "modules/hausbau-editor.js": {"hausbau"},  # Hausbaukasten: Bedienung, Foto als Vorlage, KI (bei Bedarf geladen)
    "modules/hausbau-form.js": {"hausbau"},  # Hausbaukasten: Rechnung (Umriss, Dach, Fenster, Kamera)
    "modules/hausbau-3d.js": {"hausbau"},  # Hausbaukasten: 3D-Modell
    "modules/hausbau-netz.js": {"hausbau"},  # Hausbaukasten: Netze und Muster für beide Modelle
    "modules/hausbau-innen.js": {"hausbau"},  # Hausbaukasten: Rechnung der Etagen (Wände, Türen, Treppen, Möbel)
    "modules/hausbau-moebel.js": {"hausbau"},  # Hausbaukasten: Möbel
    "modules/hausbau-etage.js": {"hausbau"},  # Hausbaukasten: 3D-Modell einer Etage
    "modules/hausbau-ablauf.js": {"hausbau"},  # Hausbaukasten: Schritte, Bilder starten und übernehmen
    "modules/hausbau-bilder.js": {"hausbau"},  # Hausbaukasten: Bilder und haus.json fürs Hauspaket
    "modules/hausbau-wetter.js": {"hausbau"},  # Hausbaukasten: Morgen, Regen, Schnee, Mülltonnen
    "modules/hausbau-rechner.js": {"hausbau"},  # Hausbaukasten: Lichtberechnung
    "vendor/pathtracer/pathtracer.min.js": {"hausbau"},
    "vendor/pathtracer/LICENSE": set(),
    "vendor/pathtracer/VERSION.txt": set(),
    "modules/hauspaket.js": {"design", "designseiten", "grundriss"},  # Hauspaket: hochladen, zuordnen, Vorschau
    "schrift/geist-latin.woff2": {"design"},
    "schrift/LIZENZ-geist.txt": set(),
    "modules/system.js": {"system"},
    "modules/pin.js": {"pin", "klingel", "alarme"},
    "modules/alarmanlage.js": {"alarmanlage", "alarme", "zeitleiste"},
    "modules/wetterwarnung.js": {"wetterwarnung", "system"},
    "modules/karten.js": {"karten"},  # Karten für eigene Dashboards
    "modules/blatt.js": {"fenster", "pin", "listen", "durchsage", "klingel"},  # Fenster über der Seite
    "modules/nachladen.js": {"einstellungen", "assistent", "automationen"},  # Einstellungen und Assistent erst bei Bedarf
    "modules/nachladen-teil.js": {"einstellungen", "assistent"},
    "modules/assistent.js": {"assistent"},  # Einrichtungsassistent
    "modules/alarmsensoren.js": {"alarme", "wasser", "lueftung", "kameras", "warnregeln"},
    "modules/briefkasten.js": {"warnregeln", "alarme"},  # Briefkasten „Post ist da“: Kopfzeile, Schoner, Erkennung  # Sensoren der festen Warnregeln (Einstellungen → Alarme)
    "modules/wasser.js": {"wasser", "energie", "alarme"},  # Wasser & Gas, Dauerfluss, Hauptventil
    "modules/lueftung.js": {"lueftung", "alarme", "uebersicht_technik", "luft"},
    "modules/luft.js": {"luft", "klima"},  # Luftqualität je Raum: Ampel, Kopfkarte, Hinweis „Jetzt lüften“, Einstellungen  # Lüftung CW300: Karte auf der Klima-Seite, Regel, Einstellungen, Karte Übersicht
    "modules/navigation.js": {"navigation", "handy", "alarme"},  # Leiste links/unten, Handy: feste Seiten + „Mehr“
    "modules/warmwasser.js": {"uebersicht_technik", "technik"},  # Warmwasser-Reichweite und Kamin-Hinweis
    "modules/heizung.js": {"uebersicht_technik", "lueftung"},  # Karten Heizung/Lüftung rechts in der Übersicht (Cockpit)
    "modules/grundriss.js": {"grundriss"},  # Grundriss je Etage: Seite, Übersicht-Variante, Editor
    "modules/grundriss-haus.js": {"grundriss"},  # Etagen aus dem Hauspaket im Design „3D-Haus“
    "modules/grundriss-3d.js": {"grundriss"},  # 3D-Ansicht mit Dach und PV (bei Bedarf geladen)
    "modules/grundriss-editor.js": {"grundriss"},  # Editor in Einstellungen → Haus (bei Bedarf geladen)
    "modules/grundriss-masse.js": {"grundriss"},  # Maßstab, Raumhöhe und Fenster im Editor
    "modules/kameras.js": {"kameras", "zeitleiste", "klingel", "alarme"},  # UniFi Protect: Karte auf Sicherheit, Sprünge, Einstellungen
    "modules/erkennung.js": {"assistent", "energie", "technik", "wetterwarnung", "termine", "klingel", "karten"},
    "karten-loader.js": {"karten"},  # Lader der Karten (auf jeder Seite von Home Assistant)
    "modules/waechter.js": {"karten"},  # Wächter über die Verbindung
    # alle Gruppen: grundlagen, modell, basis, bausteine, aktualisierer, bindungen, hausschnitt, stile,
    # warnungen, version, panel.js, panel-ansichten, panel-aktionen, panel-einstellungen, panel-kompakt
}

# Dateien, die alle Bedienprüfungen betreffen (außer dem Frontend selbst)
HARNESS = ("tests/harness/", "tests/harness_server.py", "tests/overlap.js", "tests/requirements.txt")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def basis_ref(wunsch):
    for ref in ([wunsch] if wunsch else ["origin/main", "main"]):
        try:
            return git("merge-base", "HEAD", ref).strip()
        except subprocess.CalledProcessError:
            continue
    sys.exit(f"Vergleichsstand nicht gefunden ({wunsch or 'origin/main, main'}). Mit --basis REF angeben.")


def geaendert(base):
    """Geänderte Dateien seit base: Commits, Arbeitsverzeichnis und neue, noch nicht erfasste Dateien."""
    files = set(git("diff", "--name-only", base).split())
    files |= set(git("ls-files", "--others", "--exclude-standard").split())
    return sorted(files)


def interact_abschnitte(base):
    """Abschnitte (Funktionsnamen) in tests/interact.py, deren Zeilen sich geändert haben; ALLE bei Änderungen außerhalb."""
    path = "tests/interact.py"
    if path in git("ls-files", "--others", "--exclude-standard").split():
        return ALLE
    lines = (ROOT / path).read_text(encoding="utf-8").split("\n")
    # Bereiche: von @gruppe bis vor das nächste @gruppe bzw. die erste Funktion danach (def auswahl)
    starts = [(i + 1, re.match(r"def (\w+)\(", lines[i + 1]).group(1))
              for i, s in enumerate(lines) if s.startswith("@gruppe(")]
    ends = [i for i, s in enumerate(lines) if s.startswith("def ") and i > (starts[-1][0] if starts else 0)]
    stop = ends[0] if ends else len(lines)
    ranges = [(a, (starts[k + 1][0] - 1 if k + 1 < len(starts) else stop), name) for k, (a, name) in enumerate(starts)]
    found = set()
    for m in re.finditer(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", git("diff", "-U0", base, "--", path), re.M):
        # neue Zeilen first … last (0-basiert); bei reiner Löschung (count 0) die Zeile davor
        first = int(m.group(1)) - 1
        last = first + max(int(m.group(2) or 1), 1) - 1
        hit = [name for a, e, name in ranges if a - 1 <= last and first < e]
        if not hit or not all(any(a - 1 <= i < e for a, e, _ in ranges) for i in (first, last)):
            return ALLE
        found.update(hit)
    return found


def plan(base):
    files = geaendert(base)
    gruppen, abschnitte, gruende, pytest = set(), set(), [], False
    for f in files:
        if f.endswith(".py") and (f.startswith("custom_components/") or f.startswith("tests/backend/") or f.startswith("scripts/")) \
                or f in ("pytest.ini", "tests/requirements.txt"):
            pytest = True
        if f.startswith(FRONTEND):
            pytest = True  # test_frontend.py prüft Importe und Auslieferung der Module
            rel = f[len(FRONTEND):]
            g = GRUPPEN_FUER.get(rel, ALLE)
            if g == ALLE:
                gruende.append(f"{f} → alle Gruppen")
                gruppen = ALLE
            elif gruppen != ALLE:
                gruppen |= g
        elif f.startswith(HARNESS):
            gruende.append(f"{f} → alle Gruppen")
            gruppen = ALLE
        elif f == "tests/interact.py":
            a = interact_abschnitte(base)
            if a == ALLE:
                gruende.append(f"{f} (außerhalb der Abschnitte) → alle Gruppen")
                gruppen = ALLE
            else:
                abschnitte |= a
    return files, gruppen, abschnitte, gruende, pytest


def main():
    args = sys.argv[1:]
    zeigen = "--zeigen" in args
    wunsch = args[args.index("--basis") + 1] if "--basis" in args else None
    base = basis_ref(wunsch)
    files, gruppen, abschnitte, gruende, pytest = plan(base)

    print(f"Vergleich mit {git('log', '-1', '--format=%h %s', base).strip()}")
    print(f"Geändert: {len(files)} Datei(en)" + ("".join(f"\n  {f}" for f in files) if len(files) <= 15 else ""))
    for g in gruende[:5]:
        print(f"  {g}")
    if len(gruende) > 5:
        print(f"  … und {len(gruende) - 5} weitere Dateien, die alle Gruppen auslösen")
    if gruppen == ALLE:
        auswahl = []  # leer = alle Abschnitte
        bedien = "alle"
    else:
        auswahl = sorted(gruppen) + sorted(abschnitte)
        bedien = " ".join(auswahl) if auswahl else "keine"
    run_bedien = gruppen == ALLE or bool(auswahl)
    print(f"Backend-Tests (pytest): {'ja' if pytest else 'nein'}")
    print(f"Bedienprüfungen: {bedien}")
    if zeigen:
        return 0

    py = sys.executable
    steps = [[py, "scripts/check_version.py"]]
    if pytest:
        steps.append([py, "-m", "pytest", "-q"])
    if run_bedien:
        steps.append([py, "tests/interact.py", *auswahl])
    rc = 0
    for cmd in steps:
        print(f"\n$ {' '.join(Path(c).name if c == py else c for c in cmd)}", flush=True)
        rc = subprocess.run(cmd, cwd=ROOT).returncode or rc
    return rc


if __name__ == "__main__":
    sys.exit(main())
