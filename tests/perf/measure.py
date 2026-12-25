"""Performance-Messung der Haus Visualisierung (python3 tests/perf/measure.py).

Gemessen wird das Design, das ein Gerät ohne eigene Wahl zeigt (?neu: ohne Hauspaket „Dunkel“).

Messaufbau: 4 Etagen × 6 Räume, je Raum 6 Lichter, 2 Rollos, Thermostat, Temperatur,
Feuchte, Fensterkontakt, Bewegungsmelder, Batterie (≈ 400 Entitäten) plus 300 fremde
Sensoren. Alle 250 ms ändert sich ein Zustand – abwechselnd ein fremder Sensor und
eine Entität aus den Räumen. Werte werden auf eine Minute hochgerechnet.

Der Aufbau der Seiten wird gegen die vorige Version gemessen (letzter Tag v*, anders: --gegen REF, aus: --ohne-vergleich):
beide Stände abwechselnd im selben Lauf, je 3 × 15 Aufbauten, Median. So fällt auf, was wirklich langsamer wurde;
Zahlen aus verschiedenen Läufen sind wegen der schwankenden Rechenleistung nicht vergleichbar.
"""
import argparse
import json
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parents[1]))
from harness_server import launch, start  # noqa: E402

SECONDS = 10
ROUNDS = 3
SLOWER = 1.15  # ab 15 % (und 1 ms) gilt eine Seite als langsamer
ROOT = Path(__file__).parents[2]

ap = argparse.ArgumentParser(description="Performance-Messung der Haus Visualisierung")
ap.add_argument("--gegen", metavar="REF", help="Vergleichsstand (Tag, Zweig, Commit); Standard: letzter Tag v*")
ap.add_argument("--ohne-vergleich", action="store_true")
ap.add_argument("--json", action="store_true")
args = ap.parse_args()


def previous() -> str | None:
    """Letzter Versions-Tag ohne Betas (im flachen Klon vorher: git fetch --tags)."""
    tags = subprocess.run(["git", "tag", "--list", "v*", "--sort=-v:refname"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    return next((t for t in tags if "-" not in t), None)


def old_frontend(ref: str, target: str) -> Path:
    """Frontend eines älteren Stands nach target auspacken."""
    rel = "custom_components/haus_visualisierung/frontend"
    tar = subprocess.run(["git", "archive", ref, rel], cwd=ROOT, capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", target], input=tar, check=True)
    return Path(target) / rel


VIEWS = ["", "ov=cockpit", "ov=fokus", "raum/a1_1", "licht", "klima", "alarme", "energie"]
NAMES = {"": "Übersicht Hausschnitt", "ov=cockpit": "Übersicht Cockpit", "ov=fokus": "Übersicht Aktiv-Fokus"}
JS_BUILD = """() => { const p = window.__panel, a = [];
  for (let i = 0; i < 15; i++) { const t = performance.now(); p._dirty = true; p._flush(); p.offsetHeight; a.push(performance.now() - t); }
  return a.sort((x, y) => x - y)[7]; }"""


def page(b, origin: str, view: str):
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    pg.goto(f"{origin}/index.html?big&neu" + (f"&{view}" if view.startswith("ov=") else f"&view={view}" if view else ""))
    pg.wait_for_timeout(800)
    return pg


def build_ms(b, origin: str, view: str) -> float:
    pg = page(b, origin, view)
    ms = pg.evaluate(JS_BUILD)
    pg.close()
    return ms


srv, ORIGIN = start()
ref = None if args.ohne_vergleich else args.gegen or previous()
if not ref and not args.ohne_vergleich:
    print("Kein Tag v* gefunden (git fetch --tags), Messung ohne Vergleich.", file=sys.stderr)
tmp = tempfile.TemporaryDirectory()
srv_old, ORIGIN_OLD = start(old_frontend(ref, tmp.name)) if ref else (None, None)

JS_RUN = """async (seconds) => {
  const p = window.__panel, api = window.__api;
  const root = p.shadowRoot;
  let mutations = 0;
  const mo = new MutationObserver((l) => { mutations += l.length; });
  mo.observe(root, { subtree: true, childList: true, attributes: true, characterData: true });
  window.__setterTimes = [];
  const s0 = { ...p._stats };
  const room = Object.keys(api.hass.states).filter((e) => /^(light|cover|binary_sensor|sensor\\.a)/.test(e));
  const foreign = Object.keys(api.hass.states).filter((e) => e.startsWith("sensor.fremd_"));
  let i = 0;
  await new Promise((res) => {
    const t = setInterval(() => {
      i++;
      if (i % 2) { const e = foreign[(i * 7) % foreign.length]; api.set(e, Math.round(Math.random() * 1000)); }
      else {
        const e = room[(i * 13) % room.length];
        const st = api.hass.states[e];
        if (e.startsWith("light.") || e.startsWith("binary_sensor.")) api.set(e, st.state === "on" ? "off" : "on");
        else if (e.startsWith("cover.")) api.set(e, "open", { current_position: Math.round(Math.random() * 100) });
        else api.set(e, (20 + Math.random() * 3).toFixed(1));
      }
      if (i >= seconds * 4) { clearInterval(t); setTimeout(res, 300); }
    }, 250);
  });
  mo.disconnect();
  const st = window.__setterTimes;
  const avg = st.reduce((a, b) => a + b, 0) / st.length;
  return { changes: i, setterAvgUs: Math.round(avg * 1000), setterMaxUs: Math.round(Math.max(...st) * 1000),
           updates: p._stats.updates - s0.updates, renders: p._stats.renders - s0.renders, mutations, watched: p._binds.size };
}"""

rows = []
with sync_playwright() as p:
    b = launch(p)
    for view in VIEWS:
        new, old = [], []
        for _ in range(ROUNDS):
            new.append(build_ms(b, ORIGIN, view))
            if ref:
                old.append(build_ms(b, ORIGIN_OLD, view))
        t0 = statistics.median(new)
        t_old = statistics.median(old) if old else None
        pg = page(b, ORIGIN, view)
        r = pg.evaluate(JS_RUN, SECONDS)
        # Setter einzeln messen: performance.now() ist im Browser auf 0,1 ms gerundet,
        # daher 2000 Aufrufe mit wechselnden Zuständen am Stück.
        bench = pg.evaluate("""() => {
          const p = window.__panel, api = window.__api;
          const h1 = { ...api.hass }, e = "sensor.fremd_1";
          const h2 = { ...h1, states: { ...h1.states, [e]: { ...h1.states[e], state: "x" } } };
          const n = 2000, t = performance.now();
          for (let i = 0; i < n; i++) p.hass = i % 2 ? h2 : h1;
          const us = (performance.now() - t) * 1000 / n;
          p._pending.clear();
          return Math.round(us * 10) / 10;
        }""")
        r["setterAvgUs"] = bench
        f = 60 / SECONDS
        rows.append({"Seite": NAMES.get(view, view), "Aufbau ms": round(t0, 1),
                     **({f"Aufbau {ref} ms": round(t_old, 1), "Änderung": f"{(t0 / t_old - 1) * 100:+.0f} %"} if ref else {}),
                     "beobachtete Entitäten": r["watched"],
                     "Aktualisierer/min": round(r["updates"] * f), "DOM-Änderungen/min": round(r["mutations"] * f),
                     "Neuaufbauten/min": round(r["renders"] * f), "hass-Setter Ø µs": r["setterAvgUs"]})
        pg.close()
    b.close()
srv.shutdown()
if srv_old:
    srv_old.shutdown()
tmp.cleanup()

keys = list(rows[0].keys())
print("| " + " | ".join(keys) + " |")
print("| " + " | ".join("---" for _ in keys) + " |")
for r in rows:
    print("| " + " | ".join(str(r[k]) for k in keys) + " |")
slow = [r for r in rows if ref and r["Aufbau ms"] > r[f"Aufbau {ref} ms"] * SLOWER and r["Aufbau ms"] - r[f"Aufbau {ref} ms"] >= 1]
if ref:
    print(f"\nLangsamer als {ref}, Ursache vor dem Release prüfen: {', '.join(r['Seite'] for r in slow)}" if slow else f"\nKeine Seite baut langsamer auf als {ref}.")
if args.json:
    print(json.dumps(rows, ensure_ascii=False))
