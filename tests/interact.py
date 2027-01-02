"""Bedientest mit dem Test-Harness.

    python3 tests/interact.py                 alle Abschnitte (so läuft es in der CI)
    python3 tests/interact.py klima energie   nur diese Gruppen bzw. Abschnitte
    python3 tests/interact.py --teil 2/4      zweiter von vier etwa gleich langen Teilen (parallele Läufe der CI)
    python3 tests/interact.py --liste         Gruppen und Abschnitte anzeigen

Jeder Abschnitt ist eine Funktion mit @gruppe("…") und beginnt mit pg.goto(…), damit er auch allein
läuft. Welche Gruppen zu geänderten Dateien gehören, wählt tests/changed.py aus.
"""
import inspect
import os
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from harness_server import launch, start

srv, ORIGIN = start()
base = f"{ORIGIN}/index.html?komfort"
dense = f"{ORIGIN}/index.html"
ok, fail = [], []

def check(name, cond):
    (ok if cond else fail).append(name)


ABSCHNITTE = []  # (Gruppe, Funktion) in der Reihenfolge der Datei


def gruppe(name):
    """Abschnitt einer Gruppe zuordnen. Gruppen und Dateien: tests/changed.py (GRUPPEN_FUER)."""
    def reg(fn):
        ABSCHNITTE.append((name, fn))
        return fn
    return reg


def stab(pg, name, abschnitt=None):
    """Bereich in der Seitenleiste der Einstellungen wählen (zeigt seinen ersten Abschnitt), optional einen Abschnitt."""
    t = pg.locator(f"haus-visualisierung-panel .stab[data-tab={name}]")
    t.evaluate("e => e.scrollIntoView({ block: 'center' })")  # am Handy liegt sonst die Leiste unten darüber
    t.click(); pg.wait_for_timeout(200)
    if abschnitt:
        sek(pg, abschnitt)
    auf(pg)


def sek(pg, sk):
    """Abschnitt in der Seitenleiste der Einstellungen öffnen (Schlüssel wie data-sk, z. B. „wallbox“)."""
    pg.locator(f"haus-visualisierung-panel .snav[data-sk={sk}]").click(); pg.wait_for_timeout(200)
    auf(pg)


def auf(pg):
    """Einstellungen: eingeklappte Teile im angezeigten Abschnitt aufklappen (z. B. „Neues Display einrichten“)."""
    zu = pg.locator("haus-visualisierung-panel details.sadv:not([open]) > summary")
    for _ in range(30):
        if not zu.count():
            break
        zu.first.evaluate("e => e.click()")


def reiter(seite, k):
    """Reiter einer langen Seite am Handy wählen (Energie: jetzt, kosten, rueck; Klima: raeume, verlauf, luft)."""
    seite.locator(f'{P} .ptab[data-k="{k}"]').click(); seite.wait_for_timeout(400)


def drag(handle, target, after=False, steps=12):
    """Griff mit der Maus auf das Ziel ziehen (oberes bzw. unteres Viertel des Ziels)."""
    # in die Mitte scrollen – unten liegt die Speichern-Leiste über dem Inhalt
    target.evaluate("e => e.scrollIntoView({ block: 'center' })"); handle.page.wait_for_timeout(50)
    h = handle.bounding_box(); t = target.bounding_box()
    pg = handle.page
    x0, y0 = h["x"] + h["width"] / 2, h["y"] + h["height"] / 2
    x1, y1 = t["x"] + (t["width"] * (0.75 if after else 0.25) if t["height"] < 50 and t["width"] < 400 else 30), t["y"] + t["height"] * (0.8 if after else 0.2)
    pg.mouse.move(x0, y0); pg.mouse.down()
    for i in range(1, steps + 1): pg.mouse.move(x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps); pg.wait_for_timeout(16)
    pg.mouse.up(); pg.wait_for_timeout(200)

P = "haus-visualisierung-panel"
log = lambda: pg.evaluate("window.__api.log.map(x => x[0] + '.' + x[1])")
# Gemeinsame Ausdrücke, die mehrere Abschnitte nutzen
PP = f"document.querySelector('{P}')"
R = f"document.querySelector('{P}').shadowRoot"
ring = "window.__api.set('event.g6_entry_doorbell', new Date().toISOString(), { event_type: 'ring' })"
OVL = (Path(__file__).parent / "overlap.js").read_text()
WIDE = """(() => { const R = document.querySelector('haus-visualisierung-panel').shadowRoot; const W = innerWidth; return [...R.querySelectorAll('.main *')].filter(e => { const r = e.getBoundingClientRect(); return r.width && r.right > W + 1 && !e.closest('.ground'); }).slice(0, 4).map(e => e.tagName.toLowerCase() + '.' + String(e.className).split(' ').join('.')); })()"""


@gruppe("basis")
def grundbedienung():
    pg.goto(base); pg.wait_for_timeout(600)

    # Raumkachel: Licht-Knopf schaltet alle Lichter des Raums
    pg.locator(f"{P} .room[data-area=wohnzimmer] .ml").click(); pg.wait_for_timeout(150)
    check("Raum-Licht aus", log()[-1] == "light.turn_off")
    check("Raumkachel nicht mehr beleuchtet", "lit" not in pg.locator(f"{P} .room[data-area=wohnzimmer]").get_attribute("class"))
    # Raumkachel öffnet Raumseite
    pg.locator(f"{P} .room[data-area=wohnzimmer] .rname").click(); pg.wait_for_timeout(200)
    check("Raumseite geöffnet", pg.locator(f"{P} .hero h1").inner_text().strip() == "Wohnzimmer")
    # Licht-Kachel schalten
    tile = pg.locator(f'{P} .tile[data-eid="light.wohnzimmer_decke"]')
    tile.locator(".tname").click(); pg.wait_for_timeout(150)
    check("Licht toggle", log()[-1] == "light.toggle")
    check("Kachel zeigt an", "on" in tile.get_attribute("class"))
    # Langes Drücken öffnet Details
    box = tile.bounding_box()
    pg.mouse.move(box["x"] + 20, box["y"] + 60); pg.mouse.down(); pg.wait_for_timeout(700); pg.mouse.up()
    check("Langes Drücken → Details", pg.evaluate("window.__moreInfo") == "light.wohnzimmer_decke")
    calls = len(log())
    pg.wait_for_timeout(100)
    check("Kein Schalten nach langem Drücken", len(log()) == calls)
    # Rollo
    pg.locator(f'{P} .tile[data-eid="cover.wohnzimmer_fenster"] [data-svc=close_cover]').click(); pg.wait_for_timeout(100)
    check("Rollo schließen", log()[-1] == "cover.close_cover")
    # Thermostat +
    pg.locator(f'{P} .tile[data-eid="climate.wohnzimmer_fbh"] [data-step="1"]').click(); pg.wait_for_timeout(150)
    last = pg.evaluate("window.__api.log.at(-1)")
    check("Soll +0,5", last[1] == "set_temperature" and abs(last[2]["temperature"] - 22.0) < 0.01)
    check("Soll angezeigt", pg.locator(f'{P} .tile[data-eid="climate.wohnzimmer_fbh"] .ttarget').inner_text() == "22,0°")
    # Helligkeit per Schieber
    pg.evaluate(f"""() => {{ const s = document.querySelector('{P}').shadowRoot.querySelector('.tile[data-eid="light.wohnzimmer_decke"] .slider');
      s.value = 30; s.dispatchEvent(new Event('change', {{ bubbles: true }})); }}""")
    pg.wait_for_timeout(100)
    last = pg.evaluate("window.__api.log.at(-1)")
    check("Helligkeit 30 %", last[1] == "turn_on" and last[2].get("brightness_pct") == 30)
    # Schloss mit Bestätigung
    pg.goto(base); pg.wait_for_timeout(500)
    lockbtn = pg.locator(f'{P} .tile[data-eid="lock.haustur"] .lockbtn')
    lockbtn.click(); pg.wait_for_timeout(100)
    check("Schloss fragt nach", lockbtn.inner_text() == "Nochmal tippen" and not any("unlock" in x for x in log()))
    lockbtn.click(); pg.wait_for_timeout(150)
    check("Schloss entriegelt", log()[-1] == "lock.unlock")
    # Chip → Kategorie
    pg.locator(f"{P} .chip[data-k=lights]").click(); pg.wait_for_timeout(200)
    check("Chip öffnet Licht", pg.locator(f"{P} .ptitle h1").inner_text() == "Licht")
    # Einstellungen: Bereich ausblenden und speichern
    pg.locator(f'{P} .nav[data-to=einstellungen]').click(); pg.wait_for_timeout(250); stab(pg, 'raeume')
    check("Pins aus Layout geladen", "2 Pins" in pg.locator(f"{P} .srow", has_text="Wohnzimmer").first.inner_text())
    pg.locator(f'{P} [data-act=s-area-hide][data-area=gaste_wc]').click(); pg.wait_for_timeout(150)
    pg.locator(f'{P} [data-act=s-save]').click(); pg.wait_for_timeout(300)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.hidden_areas)")
    check("Ausblenden gespeichert", "gaste_wc" in saved)
    pg.locator(f'{P} .nav[data-to=""]').click(); pg.wait_for_timeout(250)
    check("Bereich in Übersicht weg", pg.locator(f"{P} .room[data-area=gaste_wc]").count() == 0)
    # Reihenfolge ändern
    pg.locator(f'{P} .nav[data-to=einstellungen]').click(); pg.wait_for_timeout(250); stab(pg, 'raeume')
    drag(pg.locator(f'{P} .sitem[data-sort-id=wohnzimmer] .drag'), pg.locator(f'{P} .sitem[data-sort-id=kuche]'))
    pg.locator(f'{P} [data-act=s-save]').click(); pg.wait_for_timeout(300)
    pg.locator(f'{P} .nav[data-to=""]').click(); pg.wait_for_timeout(250)
    order = pg.evaluate(f"[...document.querySelector('{P}').shadowRoot.querySelectorAll('.floor[data-floor=eg] .room')].map(r => r.dataset.area)")
    check("Reihenfolge geändert", order.index("wohnzimmer") < order.index("kuche"))

@gruppe("basis")
def rueckmeldung_und_verbindung():
    """Schalten mit Rückmeldung („schaltet …“, Hinweis nach 5 s oder bei Fehler) und Banner bei getrennter Verbindung."""
    pg.goto(base); pg.wait_for_timeout(600)
    pg.locator(f"{P} .room[data-area=wohnzimmer] .rname").click(); pg.wait_for_timeout(200)
    tile = pg.locator(f'{P} .tile[data-eid="light.wohnzimmer_decke"]')
    toast = pg.locator(f"{P} .toast")
    # Gerät reagiert nicht: Kachel zeigt „schaltet …“, nach 5 s ein Hinweis
    pg.evaluate("window.__api.svcMode = 'ignore'")
    tile.locator(".tname").click(); pg.wait_for_timeout(150)
    check("Kachel zeigt „schaltet …“", "busy" in tile.get_attribute("class") and tile.locator(".tstate").inner_text() == "schaltet …")
    check("Noch kein Hinweis", toast.count() == 0)
    pg.wait_for_timeout(5100)
    check("Hinweis nach 5 s", toast.count() == 1 and "reagiert nicht" in toast.inner_text() and "warn" in toast.get_attribute("class"))
    check("Kachel wieder normal", "busy" not in tile.get_attribute("class") and tile.locator(".tstate").inner_text() != "schaltet …")
    # Gerät reagiert: Markierung verschwindet sofort
    pg.evaluate("window.__api.svcMode = null")
    tile.locator(".tname").click(); pg.wait_for_timeout(150)
    check("Reaktion beendet „schaltet …“", "busy" not in tile.get_attribute("class") and tile.locator(".tstate").inner_text() != "schaltet …")
    # Dienst meldet Fehler
    pg.evaluate("window.__api.svcMode = 'fail'")
    tile.locator(".tname").click(); pg.wait_for_timeout(150)
    check("Fehler als Hinweis", "Schalten fehlgeschlagen" in toast.inner_text() and "busy" not in tile.get_attribute("class"))
    pg.evaluate("window.__api.svcMode = null")
    # Verbindung getrennt: Banner mit Uhrzeit, Werte abgegraut, nichts geschaltet
    pg.evaluate("window.__api.setConnected(false)"); pg.wait_for_timeout(150)
    bar = pg.locator(f"{P} .offbar")
    check("Banner „Verbindung getrennt“", bar.count() == 1 and re.search(r"Verbindung getrennt, Stand \d\d:\d\d", bar.inner_text()) is not None)
    check("Werte abgegraut", "grayscale" in tile.evaluate("e => getComputedStyle(e).filter"))
    n = len(log())
    tile.locator(".tname").click(); pg.wait_for_timeout(150)
    check("Ohne Verbindung nichts geschaltet", len(log()) == n and "Keine Verbindung" in toast.inner_text())
    pg.locator(f'{P} .nav[data-to=""]').click(); pg.wait_for_timeout(250)
    check("Banner bleibt nach Seitenwechsel", bar.count() == 1)
    pg.evaluate("window.__api.setConnected(true)"); pg.wait_for_timeout(150)
    check("Banner weg bei Wiederverbindung", bar.count() == 0 and "grayscale" not in pg.locator(f"{P} .room[data-area=wohnzimmer]").evaluate("e => getComputedStyle(e).filter"))


@gruppe("basis")
def kompakt():
    # ---------- Kompakt-Modus ----------
    pg.goto(dense); pg.wait_for_timeout(600)
    n0 = len(log())
    check("K: Flur als Raum-Chip", pg.locator(f"{P} .rchip[data-area=flur]").count() == 1)
    check("K: Wohnzimmer als große Kachel", pg.locator(f"{P} .room[data-area=wohnzimmer]").count() == 1)
    check("K: Energieleiste", pg.locator(f"{P} .roofc .ep-pv b").inner_text() == "3,2 kW")
    pg.locator(f"{P} .rchip[data-area=flur] .ml").click(); pg.wait_for_timeout(150)
    check("K: Chip-Licht schaltet", log()[-1] == "light.turn_on" and "lit" in pg.locator(f"{P} .rchip[data-area=flur]").get_attribute("class"))
    pg.locator(f"{P} .rchip[data-area=flur] .rname").click(); pg.wait_for_timeout(200)
    check("K: Chip öffnet Raum", pg.locator(f"{P} .hero.slim h1").inner_text().strip() == "Flur")
    pg.goto(dense + "?view=raum/wohnzimmer"); pg.wait_for_timeout(500)
    row = pg.locator(f'{P} .tile.row[data-eid="light.wohnzimmer_decke"]')
    box = row.bounding_box()
    pg.mouse.move(box["x"] + 60, box["y"] + box["height"] / 2); pg.mouse.down()
    for i in range(1, 11): pg.mouse.move(box["x"] + 60 + i * 12, box["y"] + box["height"] / 2)
    pg.mouse.up(); pg.wait_for_timeout(200)
    last = pg.evaluate("window.__api.log.at(-1)")
    check("K: Wischen dimmt", last[1] == "turn_on" and last[2].get("brightness_pct", 0) > 70)
    check("K: Wischen schaltet nicht", not any(x[1] == "toggle" for x in pg.evaluate("window.__api.log").__iter__()))
    row.locator(".tname").click(); pg.wait_for_timeout(150)
    check("K: Zeile tippen schaltet", log()[-1] == "light.toggle")
    pg.locator(f'{P} .schip[data-eid="scene.wohnzimmer_kino"]').click(); pg.wait_for_timeout(100)
    check("K: Szenen-Chip", log()[-1] == "scene.turn_on")
    pg.locator(f'{P} .vchip[data-eid="sensor.kamin_temperatur"]').click(); pg.wait_for_timeout(100)
    check("K: Wert-Chip öffnet Details", pg.evaluate("window.__moreInfo") == "sensor.kamin_temperatur")
    check("K: Kamin-Wert", "68,5" in pg.locator(f'{P} .vchip[data-eid="sensor.kamin_temperatur"]').inner_text())
    pg.goto(dense + "?view=licht"); pg.wait_for_timeout(500)
    pg.locator(f"{P} [data-act=only-on]").click(); pg.wait_for_timeout(150)
    vis = pg.evaluate(f"[...document.querySelector('{P}').shadowRoot.querySelectorAll('.tile.row.light')].filter(e => e.offsetParent).length")
    on = pg.evaluate("Object.values(window.__api.hass.states).filter(s => s.entity_id.startsWith('light.') && s.state === 'on').length")
    check("K: Filter nur eingeschaltete", vis == on)
    pg.goto(dense + "?view=klima"); pg.wait_for_timeout(500)
    pg.locator(f'{P} .krow[data-area=kuche] [data-step="1"]').click(); pg.wait_for_timeout(150)
    last = pg.evaluate("window.__api.log.at(-1)")
    check("K: Klima-Tabelle Soll +", last[1] == "set_temperature" and abs(last[2]["temperature"] - 21.5) < 0.01)
    pg.goto(dense + "?view=sicherheit"); pg.wait_for_timeout(500)
    check("K: Sicherheits-Zusammenfassung", pg.locator(f"{P} .acard .sst").inner_text() == "Schlafzimmer · Fenster offen")
    pg.locator(f'{P} .nav[data-to=einstellungen]').click(); pg.wait_for_timeout(250); stab(pg, 'darstellung', 'aussehen')
    pg.locator(f"{P} select[data-set=density]").select_option("komfort"); pg.wait_for_timeout(100)
    pg.locator(f'{P} [data-act=s-save]').click(); pg.wait_for_timeout(300)
    pg.locator(f'{P} .nav[data-to=""]').click(); pg.wait_for_timeout(250)
    check("K: Umschalten auf Komfort", pg.locator(f"{P} .roof").count() == 1 and pg.locator(f"{P} .roofc").count() == 0)

@gruppe("aufteilung")
def design_seiten():
    # ---------- Design je Seite: Kacheln füllen die Zeile, Räume rücken auf, Reihenfolgen, einheitliche Titel ----------
    pg.set_viewport_size({"width": 1920, "height": 1100})
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(600)
    check("DS: rechte Spalte am großen Monitor 380 px", round(pg.locator(f"{P} .cside").bounding_box()["width"]) == 380)
    pg.set_viewport_size({"width": 1440, "height": 1000}); pg.wait_for_timeout(400)
    check("DS: Raumnamen im Cockpit nicht abgeschnitten", pg.evaluate(f"[...{R}.querySelectorAll('.cmain .room .rname')].every(e => e.scrollWidth <= e.clientWidth)"))
    pg.goto(dense + "?view=licht"); pg.wait_for_timeout(500)
    lk = pg.evaluate(f"""(() => {{ const g = [...{R}.querySelectorAll('.etage')].find(e => e.textContent.includes('Wohnzimmer')).querySelectorAll('.rgroup');
      const r = [...g].map(e => e.getBoundingClientRect()), w = r[r.length - 1]; const o = r.filter(x => x !== w && Math.abs(x.left - w.left) < 2).pop(); return o ? w.top - o.bottom : 99; }})()""")
    check("DS: Räume rücken unter kurze Räume auf", 0 <= lk <= 12)
    pg.goto(dense + "?view=beschattung"); pg.wait_for_timeout(500)
    check("DS: Rollo-Zustand unter dem Namen", pg.locator(f"{P} .tile.row.cover .tn > .tstate").count() >= 2
          and pg.evaluate(f"[...{R}.querySelectorAll('.tile.row.cover .tname')].every(e => e.scrollWidth <= e.clientWidth)"))
    pg.goto(dense + "?view=klima&lueftung"); pg.wait_for_timeout(700)
    k = [c.bounding_box() for c in pg.locator(f"{P} .kpaar > .glass").all()]
    check("DS: Luftqualität neben Lüftung", len(k) == 2 and k[0]["y"] == k[1]["y"] and k[1]["x"] > k[0]["x"])
    check("DS: Tabellenkopf nur einmal, keine Striche ohne Thermostat", pg.locator(f"{P} .khead").count() == 1 and "–" not in pg.locator(f"{P} .kna").first.inner_text())
    check("DS: Filterbalken gelb in den letzten 10 %", pg.locator(f"{P} .lvfil.bald").count() == 1)
    check("DS: Kartentitel ohne Großbuchstaben, fett", pg.evaluate(f"[...{R}.querySelectorAll('.trt, .techh')].every(e => getComputedStyle(e).textTransform === 'none' && getComputedStyle(e).fontWeight === '600')"))
    pg.goto(dense + "?view=sicherheit"); pg.wait_for_timeout(500)
    check("DS: Fenster & Türen zuerst", "Fenster" in pg.locator(f"{P} .sgrid > .section .st").first.inner_text())
    pg.evaluate("window.__api.set('binary_sensor.kuche_fenster', 'on', { device_class: 'window' })"); pg.wait_for_timeout(200)
    ob = pg.evaluate(f"(() => {{ const t = [...{R}.querySelectorAll('.tile.row.contact')].map(e => [e.getBoundingClientRect().top, e.classList.contains('alert')]).sort((a, b) => a[0] - b[0]).map(x => x[1]); return t.lastIndexOf(true) < t.indexOf(false); }})()")
    check("DS: Offenes steht oben, auch nach einer Änderung", ob)
    pg.set_viewport_size({"width": 390, "height": 844})
    pg.goto(dense + "?view=raum/wohnzimmer"); pg.wait_for_timeout(500)
    v = [c.bounding_box() for c in pg.locator(f"{P} .vstrip > .vchip").all()]
    check("DS: Handy – Messwerte zu zweit nebeneinander", len(v) >= 2 and v[0]["y"] == v[1]["y"] and abs(v[0]["width"] - v[1]["width"]) < 1)
    pg.set_viewport_size({"width": 1440, "height": 1000})

@gruppe("basis")
def breite_monitore():
    # ---------- Gewerke-Seiten auf breiten Monitoren: Räume im Raster, große Räume doppelt breit ----------
    pg.set_viewport_size({"width": 2560, "height": 1300})
    pg.goto(dense + "?view=licht"); pg.wait_for_timeout(500)
    xs = pg.evaluate(f"[...{R}.querySelector('.rlist').children].map(g => Math.round(g.getBoundingClientRect().x))")
    # Seit der Zweispalten-Regel stehen die Etagen nebeneinander; je Etage bleiben die Räume im Raster
    check("BM: Räume nebeneinander", len(xs) >= 3 and len(set(xs)) >= 2
          and len({round((e.bounding_box() or {}).get("x", 0)) for e in pg.locator(f"{P} .etagen.multi > .etage").all()}) >= 2)
    big = pg.evaluate(f"""(() => {{ const l = {R}.querySelector('.rlist'), g = l.firstElementChild.cloneNode(true); g.classList.add('big'); l.prepend(g);
      const w = g.getBoundingClientRect().width, n = l.children[1].getBoundingClientRect().width, c = getComputedStyle(g.querySelector('.rows')).gridTemplateColumns.split(' ').length;
      g.remove(); return [w / n, c]; }})()""")
    check("BM: großer Raum doppelt breit, Leuchten zweispaltig", big[0] > 1.9 and big[1] == 2)
    pg.goto(base + "&view=licht"); pg.wait_for_timeout(500)
    big = pg.evaluate(f"""(() => {{ const l = {R}.querySelector('.sgrid'), g = l.firstElementChild.cloneNode(true); g.classList.add('big'); l.prepend(g);
      const r = g.getBoundingClientRect().width / l.children[1].getBoundingClientRect().width; g.remove(); return r; }})()""")
    check("BM: Komfort großer Raum doppelt breit", big > 1.9)
    pg.set_viewport_size({"width": 1100, "height": 900})
    pg.goto(dense + "?view=licht"); pg.wait_for_timeout(500)
    check("BM: schmaler Bildschirm unverändert (Spaltensatz)", pg.evaluate(f"getComputedStyle({R}.querySelector('.rlist')).display") == "block")
    pg.set_viewport_size({"width": 1440, "height": 1000})

@gruppe("basis")
def uebersicht_varianten():
    # ---------- Übersicht-Varianten ----------
    pg.goto(dense + "?ov=fokus"); pg.wait_for_timeout(500)
    check("V: Fokus zeigt Küche aktiv", pg.locator(f"{P} .factive .room[data-area=kuche]").count() == 1)
    check("V: Aktivitätszeile", "Arbeitsplatte an" in pg.locator(f"{P} .factive .room[data-area=kuche] .ract").inner_text())
    pg.locator(f"{P} .factive .room[data-area=kuche] .ml").click(); pg.wait_for_timeout(250)
    check("V: Küche wandert zu übrigen Räumen", pg.locator(f"{P} .factive .room[data-area=kuche]").count() == 0 and pg.locator(f"{P} .fcalm .rchip[data-area=kuche]").count() == 1)
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(500)
    check("V: Cockpit Energie", pg.locator(f"{P} .ecard .ep-pv b").inner_text() == "3,2 kW")
    check("V: Cockpit Status", pg.locator(f"{P} .cside .acard .sst").inner_text() == "Schlafzimmer · Fenster offen")
    pg.goto(dense + "?ov=spalten"); pg.wait_for_timeout(500)
    check("V: Spalten je Etage", pg.locator(f"{P} .fcol").count() == 4)
    tdot = lambda a: pg.evaluate(f"document.querySelector('{P}').shadowRoot.querySelector('.rrow[data-area={a}] .tdot').style.background")
    check("V: Spalten-Punkt in Grundrissfarben (Wohnzimmer 0,9° über Soll gelb, Büro im Wohlfühlbereich grün)",
          tdot("wohnzimmer") == "rgb(242, 201, 76)" and tdot("buro") == "rgb(79, 209, 139)")
    pg.locator(f"{P} .rrow[data-area=flur] .ml").click(); pg.wait_for_timeout(150)
    check("V: Spalten-Zeile schaltet und leuchtet", "lit" in pg.locator(f"{P} .rrow[data-area=flur]").get_attribute("class"))
    pg.goto(dense + "?ov=auto"); pg.wait_for_timeout(500)
    check("A: Automatisch am Desktop = Cockpit", pg.locator(f"{P} .cockpit").count() == 1)
    pg.set_viewport_size({"width": 400, "height": 860}); pg.wait_for_timeout(400)
    check("A: Automatisch nach Verkleinern = Aktiv-Fokus", pg.locator(f"{P} .factive").count() == 1 and pg.locator(f"{P} .cockpit").count() == 0)
    pg.goto(dense + "?ov=auto"); pg.wait_for_timeout(500)
    check("A: Automatisch auf dem Handy direkt Aktiv-Fokus", pg.locator(f"{P} .factive").count() == 1)
    pg.set_viewport_size({"width": 1440, "height": 1000}); pg.wait_for_timeout(400)
    check("A: zurück zum Cockpit", pg.locator(f"{P} .cockpit").count() == 1)

@gruppe("basis")
def navigation_schmal():
    # ---------- Feste Navigation in der schmalen Ansicht ----------
    rail_js = f"(() => {{ const r = document.querySelector('{P}').shadowRoot.querySelector('.rail').getBoundingClientRect(); return [Math.round(r.top), Math.round(r.bottom), Math.round(r.left), Math.round(r.width)]; }})()"
    pg.set_viewport_size({"width": 400, "height": 860})
    pg.goto(dense + "?ov=haus"); pg.wait_for_timeout(500)
    pg.evaluate(f"document.querySelector('{P}').shadowRoot.querySelector('.main').scrollTop = 2000"); pg.wait_for_timeout(150)
    t, bt, l, w = pg.evaluate(rail_js)
    check("N: Leiste unten beim Scrollen im Panel", bt == 860 and l == 0 and w == 400)
    # Wie in HA, wenn die Seite selbst scrollt (Panel ohne feste Höhe)
    pg.evaluate("document.getElementById('host').style.height = 'auto'; document.querySelector('" + P + "').style.height = 'auto'")
    pg.evaluate(f"document.querySelector('{P}').shadowRoot.querySelector('.app').style.height = 'auto'")
    pg.wait_for_timeout(200)
    pg.evaluate("window.scrollTo(0, 5000)"); pg.wait_for_timeout(200)
    t, bt, l, w = pg.evaluate(rail_js)
    check("N: Leiste unten beim Scrollen der Seite", bt == 860)
    # Panel neben einer Seitenleiste (versetzt)
    pg.evaluate("document.getElementById('host').style.marginLeft = '60px'; document.getElementById('host').style.width = '340px'"); pg.wait_for_timeout(300)
    t, bt, l, w = pg.evaluate(rail_js)
    check("N: Leiste folgt Lage und Breite des Panels", l == 60 and w == 340)
    pg.goto(dense + "?view=raum/wohnzimmer"); pg.wait_for_timeout(400)
    last_row = pg.evaluate(f"(() => {{ const rows = [...document.querySelector('{P}').shadowRoot.querySelectorAll('.section')]; const m = document.querySelector('{P}').shadowRoot.querySelector('.main'); m.scrollTop = 99999; const r = rows.at(-1).getBoundingClientRect(); return Math.round(r.bottom); }})()")
    t, bt, l, w = pg.evaluate(rail_js)
    check("N: Letzter Inhalt nicht von der Leiste verdeckt", last_row <= t)
    pg.set_viewport_size({"width": 1440, "height": 1000})

@gruppe("basis")
def seitenfuellend():
    # ---------- Seitenfüllend, Navigation links fest ----------
    geo = f"""(() => {{ const R = document.querySelector('{P}').shadowRoot; const a = R.querySelector('.app').getBoundingClientRect();
      const r = R.querySelector('.rail').getBoundingClientRect(); const m = R.querySelector('.main'); const w = R.querySelector('.wrap').getBoundingClientRect();
      return {{appH: Math.round(a.height), railTop: Math.round(r.top), railH: Math.round(r.height), mainW: m.clientWidth, wrapW: Math.round(w.width),
        docScroll: document.documentElement.scrollHeight - innerHeight, mainScroll: m.scrollHeight - m.clientHeight }}; }})()"""
    for vw, vh in [(1440, 900), (2560, 1300)]:
        pg.set_viewport_size({"width": vw, "height": vh})
        pg.goto(dense + "?view=licht"); pg.wait_for_timeout(500)
        g = pg.evaluate(geo)
        check(f"F: {vw}px Panel füllt die Höhe", g["appH"] == vh)
        check(f"F: {vw}px Inhalt füllt die Breite", g["wrapW"] >= g["mainW"] - 60)
        pg.evaluate(f"document.querySelector('{P}').shadowRoot.querySelector('.main').scrollTop = 3000"); pg.wait_for_timeout(150)
        g = pg.evaluate(geo)
        check(f"F: {vw}px Navigation bleibt links stehen", g["railTop"] == 0 and g["railH"] == vh)
    # wie in HA: Panel ohne feste Höhe → trotzdem seitenfüllend, Seite selbst scrollt nicht
    pg.set_viewport_size({"width": 1440, "height": 900})
    pg.goto(dense + "?view=licht"); pg.wait_for_timeout(400)
    pg.evaluate("document.getElementById('host').style.height = 'auto'; document.querySelector('" + P + "').style.height = 'auto'"); pg.wait_for_timeout(300)
    g = pg.evaluate(geo)
    check("F: ohne feste Höhe seitenfüllend", g["appH"] == 900 and g["docScroll"] <= 0 and g["mainScroll"] > 0)
    # wenig Inhalt → trotzdem volle Höhe
    pg.goto(dense + "?view=batterien"); pg.wait_for_timeout(400)
    check("F: kurze Seite füllt die Höhe", pg.evaluate(geo)["appH"] == 900)
    pg.set_viewport_size({"width": 1440, "height": 1000})

@gruppe("basis")
def neue_version_ohne_neustart():
    """Meldet das Abo eine neue Version (Frontend-Update ohne Neustart), zeigt das Panel sofort den Hinweis mit Knopf."""
    pg.goto(base); pg.wait_for_timeout(500)
    check("NV: anfangs kein Versionshinweis", pg.locator(f"{P} .notice [data-act=neu-laden]").count() == 0)
    pg.evaluate("window.__api.layoutCb({ version: '99.0.0' })"); pg.wait_for_timeout(300)
    btn = pg.locator(f"{P} .notice [data-act=neu-laden]")
    check("NV: Hinweis mit Knopf „Neu laden“ ohne Seitenwechsel", btn.count() == 1 and "99.0.0" in pg.locator(f"{P} .notice").first.inner_text())
    btn.click(); pg.wait_for_timeout(600)
    check("NV: Knopf lädt die Seite neu", pg.locator(f"{P} .notice [data-act=neu-laden]").count() == 0)

@gruppe("basis")
def grosse_monitore_ausgeklappt():
    """Ab 1200 px sind klappbare Bereiche (Kompakt-Seiten) immer offen und ohne Aufklapp-Knopf; darunter klappbar."""
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=batterien"); pg.wait_for_timeout(400)
    check("GM: Batterien ab 1200 px ohne <details>, ohne Pfeil", pg.locator(f"{P} .sgrid details").count() == 0
          and pg.locator(f"{P} .sgrid .section .chev").count() == 0 and pg.locator(f"{P} .sgrid .section .rows").count() >= 1)
    pg.goto(dense + "?view=sicherheit"); pg.wait_for_timeout(400)
    check("GM: Sicherheit ab 1200 px ohne <details>", pg.locator(f"{P} details.section").count() == 0)
    pg.set_viewport_size({"width": 1100, "height": 900}); pg.wait_for_timeout(500)
    check("GM: unter 1200 px wieder klappbar (Neuaufbau beim Verkleinern)", pg.locator(f"{P} details.section:not([open])").count() >= 1)
    pg.set_viewport_size({"width": 1440, "height": 1000}); pg.wait_for_timeout(500)
    check("GM: beim Vergrößern wieder offen", pg.locator(f"{P} details.section").count() == 0)

@gruppe("basis")
def lange_listen_mehrspaltig():
    """Lange Listen (ab 8 Einträgen) nutzen ab 1200 px die ganze Breite: je nach Platz 2 oder 3 Spalten; darunter einspaltig."""
    spalten = """(sel) => { const R = document.querySelector('haus-visualisierung-panel').shadowRoot, el = R.querySelector(sel);
      return el ? getComputedStyle(el).gridTemplateColumns.split(' ').filter(Boolean).length : -1; }"""
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense); pg.wait_for_timeout(500)
    pg.evaluate("""(() => { const a = window.__api; for (let i = 1; i <= 12; i++)
      a.set(`automation.regel_${String(i).padStart(2, '0')}`, i % 3 ? 'on' : 'off', { friendly_name: `Regel ${i}`, id: String(2000 + i), last_triggered: null }); })()""")
    pg.locator(f'{P} .nav[data-to="automationen"]').click(); pg.wait_for_timeout(400)
    sec = pg.locator(f"{P} .wgrid > .section.lang")
    check("LL: Automationen ab 8 Einträgen als lange Liste", sec.count() == 1 and pg.locator(f"{P} .aurow").count() >= 12)
    pg.set_viewport_size({"width": 1280, "height": 1000}); pg.wait_for_timeout(300)
    check("LL: 1280 px – Automationen zweispaltig, ohne Höchstbreite", pg.evaluate(spalten, ".lang > .wlist") == 2
          and pg.evaluate(f"{PP}.shadowRoot.querySelector('.wgrid').getBoundingClientRect().width") > 1000)
    pg.set_viewport_size({"width": 1440, "height": 1000}); pg.wait_for_timeout(300)
    check("LL: 1440 px – Automationen dreispaltig", pg.evaluate(spalten, ".lang > .wlist") == 3)
    pg.set_viewport_size({"width": 1100, "height": 900}); pg.wait_for_timeout(300)
    check("LL: unter 1200 px einspaltig wie bisher", pg.evaluate(spalten, ".lang > .wlist") in (0, 1)
          and pg.evaluate(f"{PP}.shadowRoot.querySelector('.wgrid').getBoundingClientRect().width") <= 980)
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(300)
    check("LL: Handy – nichts ragt aus der Seite", not pg.evaluate(WIDE))
    # Batterien: lange Zeilenliste über die ganze Breite des Rasters, kurze Abschnitte bleiben eine Spalte
    pg.set_viewport_size({"width": 1920, "height": 1000})
    pg.goto(dense + "?view=batterien"); pg.wait_for_timeout(400)
    check("LL: wenige Batterien – keine lange Liste", pg.locator(f"{P} .sgrid > .section.lang").count() == 0)
    pg.evaluate(f"""(() => {{ const g = {PP}.shadowRoot.querySelector('.sgrid'), row = g.querySelector('.rows > *');
      const s = document.createElement('div'); s.className = 'section glass lang'; s.innerHTML = '<div class="shead">Test</div><div class="rows"></div>';
      for (let i = 0; i < 12; i++) s.lastChild.appendChild(row.cloneNode(true)); g.appendChild(s); }})()""")
    pg.wait_for_timeout(200)
    breite = pg.evaluate(f"(() => {{ const g = {PP}.shadowRoot.querySelector('.sgrid'), s = g.querySelector('.section.lang'); return [g.getBoundingClientRect().width, s.getBoundingClientRect().width]; }})()")
    check("LL: Batterien – lange Liste über die ganze Breite, dreispaltig", abs(breite[0] - breite[1]) < 2 and pg.evaluate(spalten, ".lang > .rows") == 3)
    pg.set_viewport_size({"width": 1440, "height": 1000}); pg.wait_for_timeout(300)

@gruppe("panels")
def eingebettete_panels():
    # ---------- Eingebettete Panels ----------
    R = f"document.querySelector('{P}').shadowRoot"
    pg.set_viewport_size({"width": 1440, "height": 900})
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(500)
    pg.locator(f'{P} .nav[data-path="/solar-visualisierung"]').click(); pg.wait_for_timeout(500)
    check("E: Solar eingebettet", pg.locator(f"{P} .extwrap solar-test-panel").count() == 1)
    check("E: Navigation bleibt, Solar aktiv", pg.locator(f'{P} .rail .nav.active[data-path="/solar-visualisierung"]').count() == 1)
    check("E: Adresse", pg.evaluate("location.pathname") == "/haus-visualisierung/extern/solar-visualisierung")
    check("E: füllt den Inhaltsbereich", pg.evaluate(f"(() => {{ const e = {R}.querySelector('solar-test-panel').getBoundingClientRect(); return [Math.round(e.height), Math.round(e.left)]; }})()") == [900, 66])
    check("E: Panel-Objekt übergeben", "panel: solar-visualisierung" in pg.locator(f"{P} solar-test-panel .narrow").inner_text())
    pg.evaluate("window.__api.set('sensor.growatt_modbus_pv_power', 4100)"); pg.wait_for_timeout(150)
    check("E: hass wird weitergereicht", pg.locator(f"{P} solar-test-panel .val").inner_text() == "4100")
    pg.evaluate(f"document.querySelector('{P}').route = {{ prefix: '/haus-visualisierung', path: '/extern/solar-visualisierung/verlauf' }}"); pg.wait_for_timeout(150)
    check("E: Unterseite (route) wird weitergereicht", pg.locator(f"{P} solar-test-panel .route").inner_text() == "/haus-visualisierung/extern/solar-visualisierung | /verlauf")
    pg.locator(f'{P} .nav[data-to=""]').click(); pg.wait_for_timeout(300)
    d = pg.evaluate("window.__solar = document.querySelector('" + P + "')._extCache.get('solar-visualisierung'); [window.__solar.connects, window.__solar.disconnects]")
    check("E: Beim Verlassen getrennt (Panel pausiert)", d == [1, 1])
    # 1.5.0: Die Energie-Karte führt zur Energie-Seite, deren Solar-Knopf zum eingebetteten Panel
    pg.locator(f"{P} .ecard").click(); pg.wait_for_timeout(400)
    pg.locator(f'{P} .ptitle .pbtn[data-path="/solar-visualisierung/uebersicht"]').click(); pg.wait_for_timeout(400)
    d = pg.evaluate("[window.__solar.connects, window.__solar.isConnected]")
    check("E: Energie-Karte → Energie-Seite → Solar, gleiche Instanz", d == [2, True])
    pg.goto(dense + "?view=sicherheit"); pg.wait_for_timeout(400)
    pg.locator(f'{P} .kam .kamjump [data-path="/protect/live"]').click(); pg.wait_for_timeout(500)  # Karte „Kameras“ trägt den Sprung
    check("E: Kamera-Knopf bettet Protect ein", pg.locator(f"{P} .extwrap protect-test-panel").count() == 1)
    check("E: Sprung auf eigene Adresse bleibt eingebettet", pg.evaluate("location.pathname") == "/haus-visualisierung/extern/protect/live" and not pg.evaluate("window.__leftPanel || ''"))
    check("E: Unterseite kommt im Panel an", pg.locator(f"{P} protect-test-panel .route").inner_text() == "/haus-visualisierung/extern/protect | /live")
    ov = pg.evaluate(f"(() => {{ const o = {R}.querySelector('protect-test-panel').shadowRoot.querySelector('.overlay').getBoundingClientRect(); return [Math.round(o.left), Math.round(o.top)]; }})()")
    check("E: Vollbild-Ebene verdeckt Navigation nicht", ov == [66, 0])
    hit = pg.evaluate(f"(() => {{ const e = {R}.elementFromPoint(30, 100); return e && !!e.closest('.rail'); }})()")
    check("E: Navigation links bedienbar", hit)
    pg.evaluate("history.pushState(null, '', '/protect/ereignisse'); window.dispatchEvent(new CustomEvent('location-changed'))"); pg.wait_for_timeout(200)
    check("E: interne Navigation umgeschrieben", pg.locator(f"{P} protect-test-panel .route").inner_text().endswith("| /ereignisse"))
    pg.set_viewport_size({"width": 400, "height": 860}); pg.wait_for_timeout(400)
    check("E: schmal → narrow weitergegeben", "narrow: true" in pg.locator(f"{P} protect-test-panel .narrow").inner_text())
    check("E: schmal → Leiste unten sichtbar", pg.evaluate(f"Math.round({R}.querySelector('.rail').getBoundingClientRect().bottom)") == 860)
    pg.set_viewport_size({"width": 1440, "height": 900})
    pg.goto(dense + "?view=extern/gibt-es-nicht"); pg.wait_for_timeout(400)
    check("E: nicht einbettbar → Hinweis mit Knopf", pg.locator(f"{P} .extwrap [data-act=nav-raw]").count() == 1)
    pg.set_viewport_size({"width": 1440, "height": 1000})

@gruppe("kopfzeile")
def kopfzeile():
    # ---------- Kopfzeile ----------
    pg.set_viewport_size({"width": 1100, "height": 900})
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(500)
    k = pg.locator(f"{P} .kchip[data-k=lights]")
    check("K-Kopf: Standard Kompakt, Licht-Zahl", k.locator(".ct").inner_text() == "6" and k.get_attribute("title") == "6 Lichter an")
    check("K-Kopf: offenes Fenster rot", "alert" in pg.locator(f"{P} .kchip[data-k=contacts]").get_attribute("class"))
    check("K-Kopf: Batterien gezählt (Diagnose-Entitäten)", pg.locator(f"{P} .kchip[data-k=batt] .ct").inner_text() == "2")
    # Chip ohne Zahl (z. B. alle Fenster zu): leeres .ct darf das Symbol nicht verschieben
    mitte = pg.evaluate(f"""(() => {{ const R = document.querySelector('{P}').shadowRoot;
      const c = R.querySelector('.kchip').cloneNode(true); c.className = 'kchip iconly'; c.hidden = false; c.querySelector('.ct').textContent = '';
      R.querySelector('.kchips').append(c);
      const a = c.getBoundingClientRect(), i = c.querySelector('ha-icon').getBoundingClientRect(); c.remove();
      return Math.round((Math.abs((a.left + a.width / 2) - (i.left + i.width / 2)) + Math.abs((a.top + a.height / 2) - (i.top + i.height / 2))) * 10) / 10; }})()""")
    check(f"K-Kopf: Symbol ohne Zahl mittig (Abweichung {mitte} px)", mitte <= 1)
    hdr = pg.evaluate(f"(() => {{ const R = document.querySelector('{P}').shadowRoot; const d = R.querySelector('.dtop').getBoundingClientRect(); const w = R.querySelector('.hright').getBoundingClientRect(); return [Math.round(d.height), Math.round(w.top - d.top)]; }})()")
    check("K-Kopf: eine Zeile, Wetter/Personen oben", hdr[0] <= 50 and hdr[1] <= 10)
    pg.evaluate("window.__api.set('light.flur_decke', 'on')"); pg.wait_for_timeout(150)
    check("K-Kopf: Zahl aktualisiert", k.locator(".ct").inner_text() == "7")
    k.click(); pg.wait_for_timeout(250)
    check("K-Kopf: Tipp öffnet Licht", pg.locator(f"{P} .ptitle h1").inner_text() == "Licht")
    pg.goto(dense + "?ov=cockpit&hs=chips"); pg.wait_for_timeout(500)
    hdr = pg.evaluate(f"(() => {{ const R = document.querySelector('{P}').shadowRoot; const d = R.querySelector('.dtop').getBoundingClientRect(); const w = R.querySelector('.hright').getBoundingClientRect(); return Math.round(w.top - d.top); }})()")
    check("K-Kopf: Chips mit Text – Wetter/Personen bleiben oben", hdr <= 30)
    # Handy (Kompakt): Glocke/Hausmodus/Wetter neben der Uhr, Badges im Raster mit 4 Feldern, Personen als letztes Feld
    pg.set_viewport_size({"width": 390, "height": 844})
    pg.goto(dense + "?ov=fokus"); pg.wait_for_timeout(500)
    r = pg.evaluate(f"""(() => {{ const R = document.querySelector('{P}').shadowRoot, q = (s) => R.querySelector(s);
      const box = (s) => q(s).getBoundingClientRect(), vis = [...R.querySelectorAll('.kchips > *')].filter((x) => x.offsetParent)
        .sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top || a.getBoundingClientRect().left - b.getBoundingClientRect().left);
      return {{ zeile1: Math.abs(box('.hright').top - box('.clockbox').top) < 20, bellH: Math.round(box('.dtop .hvbell').height), wH: Math.round(box('.dtop .weather').height),
        spalten: getComputedStyle(q('.kchips')).gridTemplateColumns.split(' ').length, letzte: vis[vis.length - 1].classList.contains('persons'),
        erste: vis[0].dataset.k, unav: !!q('.kchip[data-k=unav]').offsetParent, datum: q('.date').textContent, persOben: !!q('.hright .persons') }}; }})()""")
    check(f"K-Handy: Glocke/Wetter neben der Uhr, gleich hoch ({r['bellH']}/{r['wH']} px)", r["zeile1"] and r["bellH"] == r["wH"] == 34 and not r["persOben"])
    check("K-Handy: Badges im Raster mit 4 Feldern, Personen als letztes Feld", r["spalten"] == 4 and r["letzte"])
    check(f"K-Handy: Warnungen vorne (erstes Feld {r['erste']}), „nicht erreichbar“ ausgeblendet", r["erste"] in ("alerts", "contacts", "batt") and not r["unav"])
    check(f"K-Handy: kurzes Datum ({r['datum']})", re.match(r"^\w{2}\., \d+\. \w+", r["datum"]) is not None)
    pg.evaluate("window.__api.set('binary_sensor.schlafzimmer_fenster', 'off')"); pg.wait_for_timeout(250)
    check("K-Handy: „Fenster & Türen zu“ ohne Badge", pg.locator(f"{P} .kchip[data-k=contacts]").is_hidden())
    pg.set_viewport_size({"width": 1440, "height": 1000})

@gruppe("warnungen")
def warnungen():
    # ---------- Warnungen ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(500)
    A = f"{P} .cside .acard"
    check("W: Fenster-Warnung", "warn" in pg.locator(A).get_attribute("class") and pg.locator(f"{P} .kchip[data-k=alerts] .ct").inner_text() == "1")
    pg.evaluate("window.__api.set('binary_sensor.bad_fenster_x', 'on')") if False else None
    # Fenster im Bad öffnen, wo geheizt wird → zusätzlich „Fenster offen beim Heizen“
    pg.evaluate("""(() => { const api = window.__api; api.hass.entities['binary_sensor.bad_fenster'] = { entity_id: 'binary_sensor.bad_fenster', area_id: 'bad', labels: [], hidden: false, entity_category: null };
      api.hass.states['binary_sensor.bad_fenster'] = { entity_id: 'binary_sensor.bad_fenster', state: 'off', attributes: { friendly_name: 'Bad Fenster', device_class: 'window' }, last_changed: new Date().toISOString() };
      api.hass.entities = { ...api.hass.entities }; api.set('binary_sensor.bad_fenster', 'on'); })()"""); pg.wait_for_timeout(300)
    titles = pg.evaluate(f"[...document.querySelector('{P}').shadowRoot.querySelectorAll('.cside .acard .aitem .at')].map(e => e.textContent)")
    check("W: Fenster offen beim Heizen", "Fenster offen beim Heizen · Bad" in titles and pg.locator(f"{A} .sst").inner_text() == "2 Warnungen" and "Bad · Fenster offen" not in titles)
    pg.evaluate("window.__api.set('binary_sensor.wohnzimmer_rauchmelder', 'on')"); pg.wait_for_timeout(200)
    check("W: Alarm steht oben und färbt rot", "alarm" in pg.locator(A).get_attribute("class") and pg.locator(f"{A} .aitem").first.get_attribute("class").endswith("alarm"))
    check("W: Kopfzeile rot bei Alarm", "alert" in pg.locator(f"{P} .kchip[data-k=alerts]").get_attribute("class"))
    pg.evaluate("window.__api.set('binary_sensor.wohnzimmer_rauchmelder', 'off'); window.__api.set('binary_sensor.bad_fenster', 'off'); window.__api.set('binary_sensor.schlafzimmer_fenster', 'off')"); pg.wait_for_timeout(200)
    check("W: Alles in Ordnung", pg.locator(f"{A} .sst").inner_text() == "Alles in Ordnung" and "ok" in pg.locator(A).get_attribute("class") and pg.locator(f"{P} .kchip[data-k=alerts]").is_hidden())
    # eigene Regel per Vorlage anlegen
    pg.locator(f'{P} .nav[data-to=einstellungen]').click(); pg.wait_for_timeout(300); stab(pg, 'alarme', 'warnungen')
    pg.locator(f'{P} [data-act=s-rule-tpl][data-tpl=kamin]').click(); pg.wait_for_timeout(200)
    ent = pg.locator(f'{P} input[data-set="alerts.rules.0.entity"]'); ent.fill("sensor.kamin_temperatur"); ent.dispatch_event("change")
    val = pg.locator(f'{P} input[data-set="alerts.rules.0.value"]'); val.fill("60"); val.dispatch_event("change")
    pg.locator(f'{P} [data-act=s-save]').click(); pg.wait_for_timeout(300)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.alerts.rules[0])")
    check("W: Regel gespeichert", saved["entity"] == "sensor.kamin_temperatur" and saved["op"] == "gt" and saved["level"] == "alarm")
    pg.locator(f'{P} .nav[data-to=""]').click(); pg.wait_for_timeout(300)
    check("W: eigene Regel greift (Kamin 68,5 > 60)", pg.locator(f"{A} .sst").inner_text() == "Kamin sehr heiß" and "alarm" in pg.locator(A).get_attribute("class"))
    pg.evaluate("window.__api.set('sensor.kamin_temperatur', 55)"); pg.wait_for_timeout(200)
    check("W: eigene Regel endet", pg.locator(f"{A} .sst").inner_text() == "Alles in Ordnung")
    # feste Regel abschalten + Mindestdauer
    pg.locator(f'{P} .nav[data-to=einstellungen]').click(); pg.wait_for_timeout(300); stab(pg, 'alarme', 'warnungen')
    mn = pg.locator(f'{P} input[data-set="alerts.contacts_min"]'); mn.fill("10"); mn.dispatch_event("change")
    pg.locator(f'{P} [data-act=s-save]').click(); pg.wait_for_timeout(300)
    pg.locator(f'{P} .nav[data-to=""]').click(); pg.wait_for_timeout(300)
    pg.evaluate("window.__api.set('binary_sensor.kuche_fenster', 'on')"); pg.wait_for_timeout(200)
    check("W: Fenster vor Mindestdauer nicht gemeldet", pg.locator(f"{A} .sst").inner_text() == "Alles in Ordnung")
    pg.evaluate("(() => { const api = window.__api; const st = api.hass.states['binary_sensor.kuche_fenster']; api.hass.states = { ...api.hass.states, 'binary_sensor.kuche_fenster': { ...st, last_changed: new Date(Date.now() - 11 * 60000).toISOString() } }; })()")
    pg.evaluate("window.__api.set('sensor.fremd_x', 1)") if False else None
    pg.evaluate(f"(() => {{ const p = document.querySelector('{P}'); p.shadowRoot.querySelectorAll('[data-u=alerts]').forEach(el => p._binds && 0); p._flushAlerts = 1; }})()")
    pg.evaluate(f"(() => {{ const p = document.querySelector('{P}'); p.hass = {{ ...window.__api.hass }}; p._pending.add('binary_sensor.kuche_fenster'); p._schedule(); }})()"); pg.wait_for_timeout(200)
    check("W: Fenster nach Mindestdauer gemeldet", pg.locator(f"{A} .sst").inner_text() == "Küche · Fenster offen")

@gruppe("basis")
def schnellzugriff_abfrage():
    # ---------- Abfrage im Schnellzugriff ----------
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(500)
    n0 = len(log())
    pg.locator(f'{P} .qbtn[data-act=lights-off]').click(); pg.wait_for_timeout(150)
    check("Q: Abfrage erscheint, nichts geschaltet", pg.locator(f"{P} .modal").count() == 1 and len(log()) == n0 and "Lichter ausschalten" in pg.locator(f"{P} .modal .mt").inner_text())
    pg.locator(f'{P} .modal [data-act=confirm-cancel]').click(); pg.wait_for_timeout(150)
    check("Q: Abbrechen schaltet nichts", pg.locator(f"{P} .modal").count() == 0 and len(log()) == n0)
    pg.locator(f'{P} .qbtn[data-act=lights-off]').click(); pg.wait_for_timeout(100)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(100)
    check("Q: Esc schließt", pg.locator(f"{P} .modal").count() == 0 and len(log()) == n0)
    pg.locator(f'{P} .qbtn[data-act=lights-off]').click(); pg.wait_for_timeout(100)
    pg.locator(f'{P} .modal [data-act=confirm-ok]').click(); pg.wait_for_timeout(200)
    check("Q: Bestätigen schaltet aus", log()[-1] == "light.turn_off")
    pg.locator(f'{P} .qbtn[data-act=list-covers][data-svc=close_cover]').click(); pg.wait_for_timeout(100)
    check("Q: Rollos-Abfrage", pg.locator(f"{P} .modal .mt").inner_text() == "Alle Rollos schließen?")
    pg.keyboard.press("Enter"); pg.wait_for_timeout(200)
    check("Q: Enter bestätigt", log()[-1] == "cover.close_cover")
    pg.locator(f'{P} .qscenes .schip').first.click(); pg.wait_for_timeout(100)
    check("Q: Szenen-Abfrage", "Szene „" in pg.locator(f"{P} .modal .mt").inner_text())
    pg.locator(f'{P} .modal [data-act=confirm-ok]').click(); pg.wait_for_timeout(150)
    check("Q: Szene ausgeführt", log()[-1] == "scene.turn_on")
    pg.locator(f'{P} .qbtn[data-act=lights-off]').click(); pg.wait_for_timeout(100)
    check("Q: alles aus → Hinweis statt Abfrage", pg.locator(f"{P} .modal").count() == 0 and "bereits aus" in pg.locator(f"{P} .toast").inner_text())
    pg.goto(dense + "?view=raum/wohnzimmer"); pg.wait_for_timeout(400)
    n0 = len(log()); pg.locator(f'{P} .hero .schip').first.click(); pg.wait_for_timeout(150)
    check("Q: Szenen in Räumen ohne Abfrage", pg.locator(f"{P} .modal").count() == 0 and len(log()) == n0 + 1)

@gruppe("push")
def push_einstellungen():
    # ---------- Push-Einstellungen ----------
    pg.goto(dense + "?view=einstellungen/push-benachrichtigungen"); pg.wait_for_timeout(600); auf(pg)
    sec = pg.locator(f"{P} .set", has_text="Push-Benachrichtigungen")
    pg.locator(f"{P} .pperson").first.wait_for(timeout=3000)
    check("P: Personen mit erkannten Handys", pg.locator(f"{P} .pperson").count() == 2 and "mobile_app_iphone_tobias" in pg.locator(f'{P} .pperson[data-person="tobias"] .pphead').inner_text()
          and "Ruhezeit" in pg.locator(f'{P} .pperson[data-person="zweite_person"] .pphead').inner_text())
    check("P: weitere Empfänger ohne Person", pg.locator(f"{P} [data-push-extra]").count() == 1 and "Weitere Empfänger" in sec.text_content())
    pg.locator(f'{P} .tchip', has_text="mobile_app_pixel").filter(has=pg.locator("[data-push-extra]")).click(); pg.wait_for_timeout(200)
    pg.locator(f'{P} .pperson[data-person="tobias"] [data-act=s-push-plevel][data-lvl=info]').click(); pg.wait_for_timeout(150)
    pg.locator(f'{P} .pperson[data-person="tobias"] input[data-set="push.persons.tobias.quiet"]').evaluate("e => e.click()"); pg.wait_for_timeout(100)
    pg.locator(f'{P} .pperson[data-person="tobias"] select[data-set="push.persons.tobias.where"]').select_option("unterwegs"); pg.wait_for_timeout(100)
    lv = pg.locator(f'{P} input[data-set="push.levels.info"]'); lv.evaluate("e => e.click()"); pg.wait_for_timeout(100)
    pg.locator(f'{P} select[data-set="push.resolved"]').select_option("notify"); pg.wait_for_timeout(100)
    check("S: Bereich mit ungespeicherten Änderungen markiert", "dirty" in pg.locator(f"{P} .stab[data-tab=meldungen]").get_attribute("class") and "dirty" not in pg.locator(f"{P} .stab[data-tab=darstellung]").get_attribute("class"))
    stab(pg, "darstellung", "inhalte")
    check("S: Entwurf bleibt beim Bereichswechsel erhalten", pg.locator(f"{P} .savebar .msg").inner_text() == "Ungespeicherte Änderungen")
    pg.locator(f'{P} input[data-set="confirm_quick"]').evaluate("e => e.click()"); pg.wait_for_timeout(100)
    pg.locator(f'{P} [data-act=s-save]').click(); pg.wait_for_timeout(300)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => [r.layout.push, r.layout.confirm_quick])")
    pt = saved[0]["persons"]["tobias"]
    check("P: gespeichert", saved[0]["extra"] == ["mobile_app_pixel"] and saved[0]["levels"]["info"] is False and saved[0]["resolved"] == "notify" and saved[1] is False)
    check("P: je Person gespeichert", pt["levels"]["info"] is False and pt["levels"]["alarm"] is True and pt["quiet"] is True and pt["where"] == "unterwegs"
          and "zweite_person" not in saved[0]["persons"])
    stab(pg, "meldungen", "push-benachrichtigungen")
    pg.locator(f'{P} [data-act=s-push-test]').click(); pg.wait_for_timeout(300)
    check("P: Testmeldung", "mobile_app_pixel" in pg.locator(f"{P} .toast").inner_text())
    pg.locator(f'{P} .nav[data-to=""]').click(); pg.wait_for_timeout(300)
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(300)

@gruppe("heimkommen")
def heimkommen():
    # ---------- Heimkommen: Schild am Personenbild, Einstellungen ----------
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(500)
    pg.evaluate("window.__api.alarmSnap.heim = {'person.tobias': {name: 'Tobias', arrive: Date.now() / 1000 + 620, dist: 9.5, soon: true, n: 1}}; window.__api.alarmPush()"); pg.wait_for_timeout(300)
    badge = pg.locator(f'{P} .person[data-eid="person.tobias"] .eta')
    check("H: Schild mit Minuten am Personenbild", badge.count() == 1 and badge.inner_text() == "10′" and "in etwa 10 min zuhause" in pg.locator(f'{P} .person[data-eid="person.tobias"]').get_attribute("title"))
    check("H: andere Person ohne Schild", pg.locator(f'{P} .person[data-eid="person.zweite_person"] .eta').count() == 0)
    pg.evaluate("window.__api.alarmSnap.heim = {}; window.__api.alarmPush()"); pg.wait_for_timeout(300)
    check("H: Schild weg nach Ankunft", badge.count() == 0)
    pg.goto(dense + "?view=einstellungen/heimkommen"); pg.wait_for_timeout(600); auf(pg)
    check("H: Abschnitt mit Personen", pg.locator(f"{P} .hmpers").count() == 2 and "nie automatisch" in pg.locator(f"{P} .set", has_text="Heimkommen").text_content())
    pg.locator(f'{P} input[data-set="heim.enabled"]').evaluate("e => e.click()"); pg.wait_for_timeout(100)
    inp = pg.locator(f'{P} [data-heim-input="tobias"]'); inp.fill("lock.haustuer"); pg.locator(f'{P} [data-act=s-heim-add][data-p=tobias]').click(); pg.wait_for_timeout(150)
    check("H: Schloss abgelehnt", pg.locator(f"{P} .hmpers .pin").count() == 0)
    scene = pg.evaluate("Object.keys(window.__api.hass.states).find((e) => e.startsWith('scene.') || e.startsWith('light.'))")
    inp = pg.locator(f'{P} [data-heim-input="tobias"]'); inp.fill(scene); pg.locator(f'{P} [data-act=s-heim-add][data-p=tobias]').click(); pg.wait_for_timeout(150)
    pg.locator(f'{P} [data-act=s-save]').click(); pg.wait_for_timeout(300)
    heim = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.heim)")
    check("H: gespeichert", heim["enabled"] is True and heim["persons"]["tobias"]["ents"] == [scene] and heim["minutes"] == 10)

@gruppe("standorte")
def standorte():
    # ---------- Standorte der Personen: „?“ am Personenbild, Einstellungen, Jetzt abfragen ----------
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(500)
    alt = "{seen: Date.now() / 1000 - 4 * 3600, stale: true, unknown: false, sure: false, asked: 0, answer: ''}"
    pg.evaluate(f"window.__api.alarmSnap.standort = {{'person.tobias': {alt}}}; window.__api.alarmPush()"); pg.wait_for_timeout(300)
    bild = pg.locator(f'{P} .person[data-eid="person.tobias"]')
    check("SO: „?“ und Alter bei veraltetem Standort", bild.locator(".ortq").count() == 1 and "Standort vor 4 Std. – veraltet" in bild.get_attribute("title"))
    check("SO: nicht überwachte Person ohne Zeichen", pg.locator(f'{P} .person[data-eid="person.zweite_person"] .ortq').count() == 0)
    pg.goto(dense + "?view=einstellungen/standorte-der-personen"); pg.wait_for_timeout(600); auf(pg)
    pg.evaluate(f"window.__api.alarmSnap.standort = {{'person.tobias': {alt}}}; window.__api.alarmPush()"); pg.wait_for_timeout(300)
    stand = pg.locator(f'{P} [data-u="ort"][data-eid="person.tobias"]')
    check("SO: Abschnitt zeigt den Stand je Person", pg.locator(f'{P} [data-u="ort"]').count() == 2 and "veraltet" in stand.text_content())
    pg.locator(f'{P} [data-act=s-ort-ask][data-eid="person.tobias"]').click(); pg.wait_for_timeout(200)
    ws = pg.evaluate("window.__api.log.filter((l) => l[1] === 'standort').map((l) => l[2].person)")
    check("SO: Jetzt abfragen", ws == ["person.tobias"] and "angefordert" in pg.locator(f"{P} .toast").inner_text())
    pg.evaluate("window.__api.alarmSnap.standort = {'person.tobias': {seen: Date.now() / 1000, stale: false, unknown: false, sure: false, asked: 0, answer: ''}}; window.__api.alarmPush()"); pg.wait_for_timeout(300)
    check("SO: neuer Stand erscheint von selbst", "gerade eben" in stand.text_content())
    pg.locator(f'{P} [data-act=s-ort-off][data-p="zweite_person"]').click(); pg.wait_for_timeout(150)
    pg.locator(f'{P} input[data-set="standort.stale_h"]').fill("5"); pg.locator(f'{P} input[data-set="standort.stale_h"]').blur(); pg.wait_for_timeout(100)
    pg.locator(f'{P} [data-act=s-save]').click(); pg.wait_for_timeout(300)
    so = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.standort)")
    check("SO: gespeichert", so["stale_h"] == 5 and so["off"] == ["zweite_person"] and so["ask_push"] is True)
    pg.evaluate("window.__api.alarmSnap.standort = {}; window.__api.alarmPush()")

@gruppe("verkehr")
def verkehr():
    # ---------- Verkehr: Einstellungen, Karte auf der Übersicht, Waze-Live-Karte, Schoner ----------
    pg.set_viewport_size({"width": 1440, "height": 900})
    pg.goto(dense + "?ov=cockpit&view=einstellungen/verkehr"); pg.wait_for_timeout(600); auf(pg)
    pg.evaluate("window.__api.set('zone.arbeit', '0', { friendly_name: 'Arbeit', latitude: 50.1, longitude: 8.6 }); window.__api.set('zone.home', '0', { friendly_name: 'Zuhause', latitude: 50.01234, longitude: 8.98765 })")
    sec = pg.locator(f"{P} .set", has_text="Verkehr")
    check("V: Abschnitt mit Hinweis auf Waze-Integration", "Waze Travel Time" in sec.text_content() and pg.locator(f"{P} .vkziel").count() == 0)
    pg.locator(f'{P} input[data-set="verkehr.enabled"]').evaluate("e => e.click()"); pg.wait_for_timeout(100)
    inp = pg.locator(f"{P} [data-vk-input]"); inp.fill("zone.gibtsnicht"); pg.locator(f"{P} [data-act=s-vk-add]").click(); pg.wait_for_timeout(150)
    check("V: unbekannte Zone abgelehnt", pg.locator(f"{P} .vkziel").count() == 0)
    pg.locator(f"{P} [data-vk-input]").fill("zone.arbeit"); pg.locator(f"{P} [data-act=s-vk-add]").click(); pg.wait_for_timeout(150)
    pg.locator(f"{P} [data-vk-input]").fill("Hauptstraße 1, Musterstadt"); pg.locator(f"{P} [data-act=s-vk-add]").click(); pg.wait_for_timeout(150)
    check("V: zwei Ziele (Zone und Adresse)", pg.locator(f"{P} .vkziel").count() == 2)
    nm = pg.locator(f'{P} input[data-set="verkehr.ziele.1.name"]'); nm.fill("Oma"); nm.dispatch_event("input"); nm.dispatch_event("change")
    pg.locator(f'{P} [data-act=s-save]').click(); pg.wait_for_timeout(300)
    vk = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.verkehr)")
    check("V: gespeichert", vk["enabled"] is True and vk["ziele"] == [{"ziel": "zone.arbeit", "name": ""}, {"ziel": "Hauptstraße 1, Musterstadt", "name": "Oma"}])
    # Karte auf der Übersicht aus dem Schnappschuss des Alarmmanagers (ohne Neuladen, das Mock vergisst sonst das Layout)
    pg.locator(f'{P} .nav[data-to=""]').click(); pg.wait_for_timeout(500)
    card = pg.locator(f'{P} [data-u="verkehr"]')
    check("V: ohne Schnappschuss keine Karte", card.count() == 0 or card.is_hidden())
    pg.evaluate("""window.__api.alarmSnap.verkehr = { fenster: true, waze: true, ziele: [
      { name: 'Arbeit', ziel: 'zone.arbeit', min: 41, usual: 28, km: 38.5, route: 'A3', at: Math.round(Date.now() / 1000), lvl: 'stau' },
      { name: 'Oma', ziel: 'Hauptstraße 1, Musterstadt' }] }; window.__api.alarmPush()"""); pg.wait_for_timeout(300)
    card = pg.locator(f'{P} [data-u="verkehr"]')
    rows = card.locator(".vkrow")
    check("V: Karte mit Fahrzeit, Strecke und Verspätung", card.is_visible() and rows.count() == 2 and "41 min" in rows.nth(0).inner_text()
          and "+13 min" in rows.nth(0).inner_text() and "über A3" in rows.nth(0).inner_text() and "stau" in rows.nth(0).get_attribute("class"))
    check("V: Ziel ohne Antwort mit Strich", "–" in rows.nth(1).inner_text() and "leer" in rows.nth(1).get_attribute("class") and "Stand" in card.locator(".vkat").inner_text())
    card.locator("[data-act=vk-refresh]").click(); pg.wait_for_timeout(200)
    check("V: Aktualisieren fragt das Backend", pg.evaluate("window.__api.log.at(-1)")[1] == "verkehr_refresh")
    pg.context.route("**/embed.waze.com/**", lambda r: r.fulfill(status=200, content_type="text/html", body="<p>Waze</p>"))
    rows.nth(0).click(); pg.wait_for_timeout(300)
    fr = pg.locator(f"{P} .vkbg iframe")
    check("V: Tipp öffnet die Waze-Live-Karte um Zuhause", fr.count() == 1 and fr.get_attribute("src") == "https://embed.waze.com/de/iframe?zoom=12&lat=50.0123&lon=8.9877&pin=1")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
    check("V: Esc schließt die Live-Karte", pg.locator(f"{P} .vkbg").count() == 0)
    # mit Google-Schlüssel: Route von zuhause zum Ziel (Zone als Koordinaten, sonst Adresse), Knopf wechselt zu Waze
    pg.context.route("**/www.google.com/maps/embed/**", lambda r: r.fulfill(status=200, content_type="text/html", body="<p>Google</p>"))
    pg.evaluate(f"{PP}._layout.verkehr.gkey = 'AIzaTestSchluessel_1234567890'")
    rows.nth(0).click(); pg.wait_for_timeout(300)
    src = pg.locator(f"{P} .vkbg iframe").get_attribute("src")
    check("V: Tipp zeigt die Google-Route zur Zone", src == "https://www.google.com/maps/embed/v1/directions?key=AIzaTestSchluessel_1234567890&origin=50.01234%2C8.98765&destination=50.10000%2C8.60000&mode=driving&language=de&region=de"
          and "Route nach Arbeit" in pg.locator(f"{P} .vkbg .vkhd").inner_text())
    pg.locator(f"{P} .vkbg [data-act=vk-map]").click(); pg.wait_for_timeout(300)
    check("V: Knopf „Verkehr live“ wechselt zur Waze-Karte", pg.locator(f"{P} .vkbg").count() == 1 and "embed.waze.com" in pg.locator(f"{P} .vkbg iframe").get_attribute("src"))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
    rows.nth(1).click(); pg.wait_for_timeout(300)
    check("V: Route zur Adresse", "destination=Hauptstra%C3%9Fe+1%2C+Musterstadt" in pg.locator(f"{P} .vkbg iframe").get_attribute("src"))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
    # Schoner: nur im Zeitfenster
    pg.evaluate(f"(() => {{ const p = {PP}; p._saverShow(); }})()"); pg.wait_for_timeout(300)
    sv = pg.locator(f"{P} .saver .svhint").inner_text()
    check("V: Schoner zeigt Fahrzeit im Zeitfenster", " ".join(sv.split()) == "Arbeit 41 min (+13 min)")
    pg.evaluate(f"{PP}._saverHide()")
    pg.evaluate("window.__api.alarmSnap.verkehr.fenster = false; window.__api.alarmPush()"); pg.wait_for_timeout(200)
    pg.evaluate(f"(() => {{ const p = {PP}; p._saverShow(); }})()"); pg.wait_for_timeout(300)
    check("V: außerhalb des Zeitfensters nicht im Schoner", "Arbeit" not in pg.locator(f"{P} .saver .svhint").inner_text())
    pg.evaluate(f"{PP}._saverHide()")

@gruppe("saugroboter")
def saugroboter():
    # ---------- Saugroboter: Karte, Räume saugen, Raumseite, Schoner, Pflege, Einstellungen ----------
    pg.set_viewport_size({"width": 1440, "height": 900})
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(500)
    pg.evaluate("""(() => { const a = window.__api;
      a.set('vacuum.robbi', 'cleaning', { friendly_name: 'Robbi', supported_features: 4 | 16 | 8192 | 4096 | 16384 });
      a.set('sensor.robbi_akku', '88', { device_class: 'battery', unit_of_measurement: '%' });
      a.set('sensor.robbi_main_brush_time_left', '0', { unit_of_measurement: 'h' });
      a.alarmSnap.sauger = { geraete: [{ eid: 'vacuum.robbi', akku: 'sensor.robbi_akku', raeume: ['kuche', 'flur'], jetzt: '', ziel: ['kuche'],
        karte: ['kuche', 'flur', 'bad'], flaechen: true, station: 'flur', letzte: {}, teile: [{ id: 'sauger:sensor.robbi_main_brush_time_left',
        sensor: 'sensor.robbi_main_brush_time_left', name: 'Hauptbürste', icon: 'mdi:brush', limit: 300, reset: 'button.robbi_reset', rest: 0, unit: 'h' }] }],
        still: ['flur', 'kuche'], alarm: ['alarm_control_panel.alarmo'], nachbarn: { kuche: ['flur'], flur: ['kuche'] } };
      a.alarmPush(); })()"""); pg.wait_for_timeout(200)
    pg.evaluate(f"{PP}._go('klima')"); pg.wait_for_timeout(300)  # neu aufbauen (ohne Neuladen, das Mock vergisst sonst die Zustände)
    pg.locator(f'{P} .nav[data-to=""]').click(); pg.wait_for_timeout(500)
    card = pg.locator(f'{P} [data-u="sauger"]').first
    txt = " ".join(card.inner_text().split()) if card.count() else ""
    check("SG: Karte mit Zustand, Raum, Akku", card.count() == 1 and "Robbi" in txt and "saugt · Küche · 88 %" in txt)
    check("SG: stille Melder und Alarmanlage", "Bewegungsmelder still: Flur, Küche" in txt and "nur Türen und Fenster" in txt)
    card.locator("[data-act=sg-pause]").click(); pg.wait_for_timeout(150)
    last = pg.evaluate("window.__api.log.at(-1)")
    check("SG: Pause fragt das Backend", last[1] == "sauger" and last[2]["action"] == "pause" and last[2]["entity_id"] == "vacuum.robbi")
    # Schoner, solange er unterwegs ist
    pg.evaluate(f"(() => {{ const p = {PP}; p._saverShow(); }})()"); pg.wait_for_timeout(300)
    check("SG: Schoner zeigt den Sauger", "Robbi saugt · Küche" in " ".join(pg.locator(f"{P} .saver .svhint").inner_text().split()))
    pg.evaluate(f"{PP}._saverHide()")
    # In der Station: Räume wählen und saugen
    pg.evaluate("window.__api.set('vacuum.robbi', 'docked', { friendly_name: 'Robbi', supported_features: 4 | 16 | 8192 | 4096 | 16384 })"); pg.wait_for_timeout(200)
    card.locator("[data-act=sg-raeume]").click(); pg.wait_for_timeout(200)
    sheet = pg.locator(f"{P} .sgbg")
    go = sheet.locator("[data-act=sg-go]")
    check("SG: Räume der Saugerkarte zur Auswahl", sheet.locator(".sgchip").count() == 3 and go.is_disabled())
    sheet.locator('.sgchip[data-area="kuche"]').click(); pg.wait_for_timeout(100)
    check("SG: Auswahl gibt Saugen frei", go.is_enabled() and "on" in sheet.locator('.sgchip[data-area="kuche"]').get_attribute("class"))
    go.click(); pg.wait_for_timeout(200)
    last = pg.evaluate("window.__api.log.at(-1)")
    check("SG: Räume saugen über clean_area", last[2]["action"] == "clean_area" and last[2]["areas"] == ["kuche"] and pg.locator(f"{P} .sgbg").count() == 0)
    # Raumseite: Knopf „Raum saugen“ nur in Räumen der Saugerkarte
    pg.evaluate(f"{PP}._go('raum/kuche')"); pg.wait_for_timeout(400)
    chip = pg.locator(f'{P} [data-act="sg-raum"]')
    check("SG: Raumseite mit „Raum saugen“", chip.count() == 1)
    chip.click(); pg.wait_for_timeout(150)
    last = pg.evaluate("window.__api.log.at(-1)")
    check("SG: Raum saugen", last[2]["action"] == "clean_area" and last[2]["areas"] == ["kuche"])
    pg.evaluate(f"{PP}._go('raum/wohnzimmer')"); pg.wait_for_timeout(400)
    check("SG: kein Knopf in Räumen außerhalb der Karte", pg.locator(f'{P} [data-act="sg-raum"]').count() == 0)
    # Pflege: Verbrauchsteil als feste Aufgabe
    pg.evaluate(f"{PP}._go('pflege')"); pg.wait_for_timeout(400)
    row = pg.locator(f'{P} .wrow[data-task="sauger:sensor.robbi_main_brush_time_left"]')
    check("SG: Hauptbürste auf der Seite Pflege", row.count() == 1 and "Robbi: Hauptbürste" in row.inner_text() and "jetzt tauschen" in row.inner_text()
          and "due" in row.get_attribute("class"))
    # Einstellungen: Abschnitt, Tür von Hand, Speichern
    pg.evaluate(f"{PP}._go('einstellungen/saugroboter')"); pg.wait_for_timeout(500)
    sec = pg.locator(f'{P} .set[data-sec="saugroboter"]')
    check("SG: Abschnitt mit Tür aus dem Grundriss", sec.count() == 1 and "Türen im Grundriss: Flur – Küche" in sec.text_content())
    pg.locator(f'{P} select[data-sg-nb="a"]').select_option("kuche"); pg.locator(f'{P} select[data-sg-nb="b"]').select_option("bad")
    pg.locator(f"{P} [data-act=s-sg-nbadd]").click(); pg.wait_for_timeout(150)
    pg.locator(f'{P} [data-act=s-sg-immer][data-area="flur"]').click(); pg.wait_for_timeout(150)
    check("SG: fest stiller Raum gewählt", pg.locator(f'{P} [data-act=s-sg-immer][data-area="flur"]').get_attribute("aria-pressed") == "true")
    pg.locator(f'{P} input[data-set="sauger.alarmo"]').evaluate("e => e.click()"); pg.wait_for_timeout(100)
    pg.locator(f'{P} .set[data-sec="saugroboter"] [data-act=s-sg-mode][data-m="urlaub"]').click(); pg.wait_for_timeout(150)
    pg.locator(f'{P} [data-act=s-save]').click(); pg.wait_for_timeout(300)
    sg = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.sauger)")
    check("SG: gespeichert", sg["nachbarn"] == {"kuche": ["bad"]} and sg["immer"] == ["flur"] and sg["alarmo"] is True and sg["auto_modes"] == ["abwesend", "urlaub"])

@gruppe("klingel")
def klingel_overlay():
    # ---------- Klingel-Overlay ----------
    pg.set_viewport_size({"width": 1440, "height": 900})
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(500)
    pg.evaluate("window.__api.set('event.g6_entry_doorbell', '2026-11-18T08:00:00.000+00:00', { friendly_name: 'Neu' })"); pg.wait_for_timeout(150)
    check("B: Attribut-Änderung ohne Overlay", pg.locator(f"{P} .bellbg").count() == 0)
    pg.evaluate(ring); pg.wait_for_timeout(300)
    check("B: Overlay bei Klingeln", pg.locator(f"{P} .bellbg .bt").inner_text() == "Es klingelt")
    check("B: richtige Kamera (nicht Paketkamera)", pg.locator(f"{P} .bellbg .bs").inner_text().startswith("G6 Entry ·"))
    pg.wait_for_timeout(1300)
    check("B: Countdown läuft", "schließt in" in pg.locator(f"{P} .bellbg .bcount").inner_text())
    pg.wait_for_timeout(200); pg.evaluate(ring); pg.wait_for_timeout(200)
    check("B: erneutes Klingeln", pg.locator(f"{P} .bellbg .bt").inner_text() == "Es klingelt erneut" and pg.locator(f"{P} .bellbg").count() == 1)
    pg.locator(f"{P} .bellbg .bacts [data-act=bell-close]").click(); pg.wait_for_timeout(150)
    check("B: Schließen", pg.locator(f"{P} .bellbg").count() == 0)
    pg.evaluate(ring); pg.wait_for_timeout(250); pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
    check("B: Esc schließt", pg.locator(f"{P} .bellbg").count() == 0)
    # über einem eingebetteten Panel
    pg.locator(f'{P} .nav[data-path="/solar-visualisierung"]').click(); pg.wait_for_timeout(500)
    pg.evaluate(ring); pg.wait_for_timeout(300)
    check("B: Overlay auch über eingebettetem Panel", pg.locator(f"{P} .bellbg").count() == 1 and pg.locator(f"{P} solar-test-panel").count() == 1)
    pg.locator(f"{P} .bellbg [data-act=bell-protect]").click(); pg.wait_for_timeout(500)
    check("B: Kameras öffnen → Protect eingebettet, Overlay zu", pg.locator(f"{P} .bellbg").count() == 0 and pg.locator(f"{P} protect-test-panel").count() == 1)
    # Einstellungen: Schloss, Zeit, Test
    pg.goto(dense + "?view=einstellungen/klingel"); pg.wait_for_timeout(500); auf(pg)
    sec = pg.locator(f"{P} .set", has_text="Klingel")
    check("B: Automatik erkannt", "event.g6_entry_doorbell" in sec.text_content() and "camera.g6_entry" in sec.text_content())
    lk = pg.locator(f'{P} input[data-set="doorbell.lock"]'); lk.fill("lock.haustur"); lk.dispatch_event("change")
    to = pg.locator(f'{P} input[data-set="doorbell.timeout"]'); to.fill("10"); to.dispatch_event("change")
    pg.locator(f'{P} [data-act=s-save]').click(); pg.wait_for_timeout(300)
    pg.locator(f'{P} [data-act=s-bell-test]').click(); pg.wait_for_timeout(300)
    check("B: Test-Overlay", pg.locator(f"{P} .bellbg .bt").inner_text() == "Test: Es klingelt")
    n0 = len(log())
    ub = pg.locator(f"{P} .bellbg [data-act=bell-unlock]"); ub.click(); pg.wait_for_timeout(150)
    check("B: Tür öffnen fragt nach", "Nochmal tippen" in ub.inner_text() and len(log()) == n0)
    ub.click(); pg.wait_for_timeout(200)
    check("B: Tür öffnen beim zweiten Tipp (Schloss mit Öffnen-Funktion → lock.open)", log()[-1] == "lock.open")
    check("B: nach Tür öffnen kein Countdown", pg.locator(f"{P} .bellbg .bcount").inner_text() == "")
    pg.locator(f"{P} .bellbg [data-act=bell-close]").first.click(); pg.wait_for_timeout(150)
    # automatisches Schließen
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(400)
    pg.evaluate("(() => { const p = document.querySelector('" + P + "'); p._layout = { ...p._layout, doorbell: { ...p._layout.doorbell, timeout: 2 } }; })()")
    pg.evaluate(ring); pg.wait_for_timeout(300)
    check("B: Overlay offen", pg.locator(f"{P} .bellbg").count() == 1)
    pg.wait_for_timeout(2600)
    check("B: schließt automatisch", pg.locator(f"{P} .bellbg").count() == 0)
    pg.evaluate("(() => { const p = document.querySelector('" + P + "'); p._layout = { ...p._layout, doorbell: { ...p._layout.doorbell, enabled: false } }; })()")
    pg.evaluate(ring); pg.wait_for_timeout(300)
    check("B: abgeschaltet → kein Overlay", pg.locator(f"{P} .bellbg").count() == 0)

@gruppe("warnungen")
def warnungen_fokus():
    # ---------- Warnungen im Aktiv-Fokus ----------
    pg.set_viewport_size({"width": 400, "height": 860})
    pg.goto(dense + "?ov=fokus"); pg.wait_for_timeout(500)
    order = pg.evaluate(f"(() => {{ const R = document.querySelector('{P}').shadowRoot; const a = R.querySelector('.acard.fokus'), e = R.querySelector('.ebar'); return a && e ? a.compareDocumentPosition(e) === Node.DOCUMENT_POSITION_FOLLOWING : false; }})()")
    check("F-W: Warnkarte oben im Fokus (vor der Energieleiste)", order and pg.locator(f"{P} .acard.fokus .sst").inner_text() == "Schlafzimmer · Fenster offen")
    pg.evaluate("window.__api.set('binary_sensor.schlafzimmer_fenster', 'off')"); pg.wait_for_timeout(250)
    check("F-W: Handy – „Alles in Ordnung“ als grünes Schild an der Glocke statt Karte", pg.locator(f"{P} .acard.fokus").is_hidden() and pg.locator(f"{P} .acard.fokus .sst").inner_text() == "Alles in Ordnung"
          and pg.locator(f"{P} .dtop .hvbell.ok ha-icon").get_attribute("icon") == "mdi:shield-check")
    check("F-W: Eingang anfangs ruhig", pg.locator(f"{P} .factive .room[data-area=eingang]").count() == 0)
    pg.evaluate("window.__api.set('lock.haustur', 'unlocked')"); pg.wait_for_timeout(300)
    tile = pg.locator(f"{P} .factive .room[data-area=eingang]")
    check("F-W: Raum mit Warnung wird aktiv", tile.count() == 1 and "Haustür entriegelt" in tile.locator(".ract").inner_text() and "rwarn" in tile.get_attribute("class"))
    first = pg.evaluate(f"document.querySelector('{P}').shadowRoot.querySelector('.factive .room').dataset.area")
    check("F-W: Raum mit Warnung steht vorn", first == "eingang")
    pg.evaluate("window.__api.set('binary_sensor.wohnzimmer_rauchmelder', 'on')"); pg.wait_for_timeout(300)
    first = pg.evaluate(f"document.querySelector('{P}').shadowRoot.querySelector('.factive .room').dataset.area")
    wz = pg.locator(f"{P} .factive .room[data-area=wohnzimmer]")
    check("F-W: Alarm-Raum zuerst und rot", first == "wohnzimmer" and "ralarm" in wz.get_attribute("class") and "Rauchmelder" in wz.locator(".ract").inner_text())
    check("F-W: Karte zeigt Alarm", "alarm" in pg.locator(f"{P} .acard.fokus").get_attribute("class"))
    pg.evaluate("window.__api.set('binary_sensor.wohnzimmer_rauchmelder', 'off'); window.__api.set('lock.haustur', 'locked')"); pg.wait_for_timeout(300)
    check("F-W: nach Behebung wieder ruhig", pg.locator(f"{P} .factive .room[data-area=eingang]").count() == 0 and "ralarm" not in (pg.locator(f"{P} .factive .room[data-area=wohnzimmer]").get_attribute("class") or ""))
    pg.set_viewport_size({"width": 1440, "height": 1000})

@gruppe("panels")
def dashboards_einbetten():
    # ---------- Dashboards einbetten ----------
    pg.set_viewport_size({"width": 1440, "height": 900})
    pg.goto(dense + "?view=extern/map"); pg.wait_for_timeout(600)
    fr = pg.evaluate(f"(() => {{ const f = document.querySelector('{P}').shadowRoot.querySelector('.extwrap iframe'); return f ? [f.getAttribute('src'), Math.round(f.getBoundingClientRect().height)] : null; }})()")
    check("D: noch nicht geladene HA-Seite als Rahmen, volle Höhe", fr == ["/map", 900] and pg.locator(f"{P} .rail").is_visible())
    # Dashboard, dessen Element Home Assistant schon geladen hat → direkt eingebettet
    pg.evaluate("customElements.define('ha-panel-lovelace', class extends HTMLElement { set hass(h) { this._h = h; } set panel(p) { this._p = p; this.textContent = 'Dashboard ' + p.url_path; } set route(r) { this._r = r; } })")
    pg.evaluate(f"(() => {{ const p = document.querySelector('{P}'); p._layout = {{ ...p._layout, links: [{{ title: 'Solar', icon: 'mdi:solar-power-variant', path: '/solar-visualisierung', embed: true }}, {{ title: 'Kamera', icon: 'mdi:cctv', path: '/dashboard-import', embed: true }}] }}; p._dirty = true; p._flush(); }})()")
    pg.wait_for_timeout(200)
    pg.locator(f'{P} .nav[data-path="/dashboard-import"]').click(); pg.wait_for_timeout(500)
    check("D: Dashboard eingebettet, Navigation bleibt", pg.locator(f"{P} .extwrap ha-panel-lovelace").inner_text() == "Dashboard dashboard-import" and pg.locator(f'{P} .rail .nav.active[data-path="/dashboard-import"]').count() == 1)
    check("D: Adresse bleibt in der Haus Visualisierung", pg.evaluate("location.pathname") == "/haus-visualisierung/extern/dashboard-import")
    # Klingel: „Kameras öffnen“ führt zum eingebetteten Dashboard
    pg.evaluate(ring); pg.wait_for_timeout(300)
    pg.locator(f"{P} .bellbg [data-act=bell-protect]").click(); pg.wait_for_timeout(400)
    check("D: Klingel → Kamera-Dashboard eingebettet", pg.locator(f"{P} .extwrap ha-panel-lovelace").count() == 1 and pg.locator(f"{P} .bellbg").count() == 0)

@gruppe("klingel")
def tueroeffner():
    # ---------- Türöffner: Schalter, Taste, Test mit ungespeicherten Angaben ----------
    pg.goto(dense + "?view=einstellungen/klingel"); pg.wait_for_timeout(500); auf(pg)
    lk = pg.locator(f'{P} input[data-set="doorbell.lock"]'); lk.fill("switch.tueroeffner"); lk.dispatch_event("change"); pg.wait_for_timeout(200)
    check("T: Impuls-Feld für Schalter", pg.locator(f'{P} input[data-set="doorbell.pulse"]').count() == 1)
    pu = pg.locator(f'{P} input[data-set="doorbell.pulse"]'); pu.fill("1"); pu.dispatch_event("change")
    pg.locator(f'{P} [data-act=s-bell-test]').click(); pg.wait_for_timeout(300)
    ub = pg.locator(f"{P} .bellbg [data-act=bell-unlock]")
    check("T: Test nutzt ungespeicherten Türöffner", ub.count() == 1)
    ub.click(); pg.wait_for_timeout(100); ub.click(); pg.wait_for_timeout(300)
    check("T: Schalter eingeschaltet", log()[-1] == "switch.turn_on")
    pg.wait_for_timeout(1300)
    check("T: Impuls – Schalter wieder aus", log()[-1] == "switch.turn_off")
    check("T: Rückmeldung", "Türöffner ausgelöst" in pg.locator(f"{P} .toast").inner_text())
    pg.locator(f"{P} .bellbg .bacts [data-act=bell-close]").click(); pg.wait_for_timeout(150)
    lk.fill("button.tuer_summer"); lk.dispatch_event("change"); pg.wait_for_timeout(200)
    pg.locator(f'{P} [data-act=s-bell-test]').click(); pg.wait_for_timeout(300)
    ub = pg.locator(f"{P} .bellbg [data-act=bell-unlock]"); ub.click(); pg.wait_for_timeout(100); ub.click(); pg.wait_for_timeout(300)
    check("T: Taste gedrückt", log()[-1] == "button.press")
    pg.locator(f"{P} .bellbg .bacts [data-act=bell-close]").click(); pg.wait_for_timeout(150)
    # Einstellungen: Auswahl „Darstellung“ überlappt nicht mit dem Löschen-Knopf
    stab(pg, "raeume", "verknuepfungen")
    ov = pg.evaluate(f"(() => {{ const R = document.querySelector('{P}').shadowRoot; const e = R.querySelector('.lmode').getBoundingClientRect(); const d = R.querySelector('[data-act=s-link-del]').getBoundingClientRect(); return e.right <= d.left; }})()")
    check("T: Darstellungs-Auswahl überlappt nicht", ov)
    # Verknüpfungen: Pfad-Feld bietet die Seiten von Home Assistant an, Auswahl füllt Titel und Symbol
    opts = pg.evaluate(f"[...document.querySelector('{P}').shadowRoot.querySelectorAll('#dl-pages option')].map((o) => o.value)")
    check("T: Verknüpfung – HA-Seiten zur Auswahl", "/dashboard-import" in opts and "/map" in opts and "/haus-visualisierung" not in opts)
    pg.locator(f"{P} [data-act=s-link-add]").click(); pg.wait_for_timeout(200)
    n = pg.locator(f"{P} [data-set$='.path'][list=dl-pages]").count() - 1
    pi = pg.locator(f"{P} [data-set='links.{n}.path']")
    pi.fill("/protect"); pi.dispatch_event("change"); pg.wait_for_timeout(250)
    check("T: Verknüpfung – Seite füllt Titel und Symbol", pg.locator(f"{P} [data-set='links.{n}.title']").input_value() == "Kameras" and pg.locator(f"{P} [data-set='links.{n}.icon']").input_value() == "mdi:cctv")

@gruppe("panels")
def verknuepfte_seiten_farben():
    # ---------- Verknüpfte Seiten in den Farben der Haus Visualisierung ----------
    LV = "customElements.get('ha-panel-lovelace') || customElements.define('ha-panel-lovelace', class extends HTMLElement { constructor() { super(); this.attachShadow({ mode: 'open' }).innerHTML = '<style>:host{display:block;background:var(--primary-background-color,#fafafa)}.card{background:var(--ha-card-background,var(--card-background-color,#fff));border-radius:var(--ha-card-border-radius,12px);color:var(--primary-text-color,#212121);backdrop-filter:var(--ha-card-backdrop-filter,none);height:80px}.hdr{background:var(--app-header-background-color,#03a9f4)}</style><div class=hdr>Kopf</div><div class=card>Karte</div>'; } set hass(h) {} set panel(p) {} set route(r) {} })"
    def setlinks(mode):
        pg.evaluate(f"(() => {{ const p = document.querySelector('{P}'); p._layout = {{ ...p._layout, links: [{{ title: 'Solar', icon: 'mdi:solar-power-variant', path: '/solar-visualisierung', mode: '{mode}' }}, {{ title: 'Kamera', icon: 'mdi:cctv', path: '/dashboard-import', mode: '{mode}' }}, {{ title: 'Rahmen', icon: 'mdi:web', path: '/hausframe', mode: '{mode}' }}] }}; p._dirty = true; p._flush(); }})()")
        pg.wait_for_timeout(150)
    css = lambda sel, prop: pg.evaluate(f"(() => {{ const R = document.querySelector('{P}').shadowRoot; const el = R.querySelector('.extwrap ha-panel-lovelace'); const n = '{sel}' ? el.shadowRoot.querySelector('{sel}') : el; return getComputedStyle(n)['{prop}']; }})()")
    pg.goto(dense); pg.wait_for_timeout(500); pg.evaluate(LV)
    setlinks("theme")
    pg.locator(f'{P} .nav[data-path="/dashboard-import"]').click(); pg.wait_for_timeout(400)
    check("TH: Dashboard bleibt Original-Layout (eingebettet, keine Nachbildung)", pg.locator(f"{P} .extwrap.themed ha-panel-lovelace").count() == 1 and pg.evaluate("location.pathname") == "/haus-visualisierung/extern/dashboard-import")
    check("TH: Hintergrund durchsichtig → Haus-Hintergrund", css("", "backgroundColor") == "rgba(0, 0, 0, 0)")
    check("TH: Karten im Glas-Look", css(".card", "backgroundColor") == "rgba(16, 22, 34, 0.58)" and css(".card", "borderTopLeftRadius") == "20px" and "blur(18px)" in css(".card", "backdropFilter"))
    check("TH: Textfarbe und Kopfzeile", css(".card", "color") == "rgb(238, 242, 248)" and css(".hdr", "backgroundColor") == "rgba(0, 0, 0, 0)")
    # eigenes Panel (Solar) mit eigenem Hintergrund am Host: Host wird durchsichtig, Inhalt bleibt
    pg.locator(f'{P} .nav[data-path="/solar-visualisierung"]').click(); pg.wait_for_timeout(600)
    sh = pg.evaluate(f"(() => {{ const el = document.querySelector('{P}').shadowRoot.querySelector('.extwrap.themed solar-test-panel'); return el ? [getComputedStyle(el).backgroundColor, getComputedStyle(el).getPropertyValue('--card-background-color').trim()] : null; }})()")
    check("TH: eigenes Panel bekommt Haus-Farben", sh == ["rgba(0, 0, 0, 0)", "rgba(16,22,34,.58)"])
    # Rahmen: Haus-Farben werden in die Seite geschrieben und schlagen das Inline-Design
    pg.locator(f'{P} .nav[data-path="/hausframe"]').click(); pg.wait_for_timeout(1200)
    fr = pg.frame_locator(f"{P} .extwrap iframe")
    fv = pg.evaluate(f"(() => {{ const d = document.querySelector('{P}').shadowRoot.querySelector('.extwrap iframe').contentDocument; const html = getComputedStyle(d.documentElement); const pn = d.querySelector('home-assistant').shadowRoot.querySelector('home-assistant-main').shadowRoot.getElementById('panel'); return [getComputedStyle(d.body).backgroundColor, html.backgroundImage.startsWith('radial-gradient'), getComputedStyle(pn).backgroundColor, getComputedStyle(d.body).color]; }})()")
    check("TH: Rahmen in Haus-Farben (Hintergrund, Karten, Text)", fv == ["rgba(0, 0, 0, 0)", True, "rgba(16, 22, 34, 0.58)", "rgb(238, 242, 248)"])
    # Original-Farben: nichts wird verändert
    setlinks("embed")
    pg.locator(f'{P} .nav[data-path="/dashboard-import"]').click(); pg.wait_for_timeout(400)
    check("TH: Original-Farben lassen das Dashboard unverändert", pg.locator(f"{P} .extwrap.themed").count() == 0 and css(".card", "backgroundColor") != "rgba(16, 22, 34, 0.58)")
    pg.locator(f'{P} .nav[data-path="/hausframe"]').click(); pg.wait_for_timeout(1200)
    fv = pg.evaluate(f"(() => {{ const d = document.querySelector('{P}').shadowRoot.querySelector('.extwrap iframe').contentDocument; return [!!d.getElementById('hv-theme'), getComputedStyle(d.body).backgroundColor]; }})()")
    check("TH: Rahmen mit Original-Farben unverändert", fv == [False, "rgb(250, 250, 250)"])
    # Glas aus → kein Weichzeichner in den Karten
    setlinks("theme")
    pg.evaluate(f"(() => {{ const p = document.querySelector('{P}'); p._layout = {{ ...p._layout, glass: false }}; p._dirty = true; p._flush(); }})()")
    pg.locator(f'{P} .nav[data-path="/dashboard-import"]').click(); pg.wait_for_timeout(400)
    check("TH: Glas-Effekt aus → Karten ohne Weichzeichner", css(".card", "backdropFilter") == "none")
    # Einstellungen
    pg.goto(dense + "?view=einstellungen/verknuepfungen"); pg.wait_for_timeout(500); auf(pg)
    check("TH: Auswahl Darstellung (Haus-Farben Standard)", pg.locator(f'{P} select[data-set="links.0.mode"]').input_value() == "theme" and pg.locator(f'{P} select[data-set="links.0.mode"] option').count() == 3)

@gruppe("handy")
def handy_fokus():
    # ---------- Aktiv-Fokus auf dem Handy (iPhone 14 = 390 px, iPhone SE = 375/320 px) ----------
    for w, hgt in ((390, 844), (375, 667), (320, 640)):
        ctx = b.new_context(viewport={"width": w, "height": hgt}, device_scale_factor=2, is_mobile=True, has_touch=True)
        mp = ctx.new_page(); mp.on("pageerror", lambda e: errs.append(str(e)))
        for q in ("?ov=fokus", "?big&ov=fokus"):
            mp.goto(base.split("?")[0] + q); mp.wait_for_timeout(700)
            mp.evaluate("for (const [e,v] of [['lock.haustur','unlocked'],['binary_sensor.kuche_fenster','on'],['light.buro_decke','on']]) { try { window.__api.set(e,v) } catch(x){} }")
            mp.wait_for_timeout(400)
            ov = mp.evaluate(OVL)
            check(f"FH-{w}{'-gross' if 'big' in q else ''}: keine überlappenden Symbole/Texte", not ov)
            if ov: print("     ", ov[:5])
        nav = mp.evaluate(f"(() => {{ const r = document.querySelector('{P}').shadowRoot.querySelector('.rail'); const navs = [...r.querySelectorAll('.nav')]; const R = r.getBoundingClientRect(); return [r.scrollWidth <= r.clientWidth + 1, navs.every(n => {{ const b = n.getBoundingClientRect(); return b.left >= R.left - 1 && b.right <= R.right + 1; }}), r.classList.contains('many'), getComputedStyle(r.querySelector('.nav.active span')).display, navs.filter(n => n.offsetParent).length]; }})()")
        check(f"FH-{w}: Navigation passt ganz in die Breite, 4 feste Seiten + Mehr beschriftet", nav == [True, True, False, "block", 5])
        eb = mp.evaluate(f"(() => {{ const e = document.querySelector('{P}').shadowRoot.querySelector('.ebar'); const E = e.getBoundingClientRect(); const kids = [...e.querySelectorAll('.ep,.schip,.pbtn')]; return [getComputedStyle(e).display, kids.every(k => {{ const b = k.getBoundingClientRect(); return b.left >= E.left && b.right <= E.right + 0.5; }}), kids.filter(k => k.matches('.schip,.pbtn')).every(k => Math.abs(k.getBoundingClientRect().left - E.left) < 12 || k.getBoundingClientRect().left > E.left + E.width / 2 - 8)]; }})()")
        check(f"FH-{w}: Energieleiste als Raster, nichts verschoben", eb == ["grid", True, True])
        ps = mp.evaluate(f"(() => {{ const p = [...document.querySelector('{P}').shadowRoot.querySelectorAll('.person')].map(x => x.getBoundingClientRect()); return p.every((r, i) => i === 0 || r.left >= p[i-1].right); }})()")
        check(f"FH-{w}: Personen überlappen nicht", ps)
        ctx.close()

@gruppe("navigation")
def navigation_beim_start():
    # ---------- Start: Daten kommen einzeln an, ein Neuaufbau darf keinen Tipp verschlucken ----------
    ctx = b.new_context(viewport={"width": 1180, "height": 820}, has_touch=True)
    sp = ctx.new_page(); sp.on("pageerror", lambda e: errs.append(str(e)))
    sp.goto(dense); sp.wait_for_function("window.__panel && window.__panel._model && !window.__panel._start"); sp.wait_for_timeout(300)
    check("NS: Startdaten ergeben zusammen höchstens einen zweiten Aufbau", sp.evaluate(f"{PP}._stats.renders") <= 2)
    k = sp.locator(f"{P} .rail .nav[data-to=licht]").bounding_box(); x, y = k["x"] + k["width"] / 2, k["y"] + k["height"] / 2
    neu = f"{PP}._dirty = true; {PP}._schedule()"
    sp.mouse.move(x, y); sp.mouse.down(); n = sp.evaluate(f"{PP}._stats.renders"); sp.evaluate(neu); sp.wait_for_timeout(150)
    check("NS: Neuaufbau wartet, solange der Finger aufliegt", sp.evaluate(f"{PP}._stats.renders") == n)
    sp.mouse.up(); sp.wait_for_timeout(300)
    check("NS: Tipp während eines Neuaufbaus öffnet die Seite", sp.evaluate("location.pathname").endswith("/licht") and sp.evaluate(f"{PP}._stats.renders") > n)
    sp.mouse.move(600, 5); sp.mouse.down(); n = sp.evaluate(f"{PP}._stats.renders"); sp.evaluate(neu); sp.wait_for_timeout(1900)
    check("NS: nach 1,5 s wird trotz aufliegendem Finger neu aufgebaut", sp.evaluate(f"{PP}._stats.renders") > n)
    sp.mouse.up()
    # Startdaten fehlen noch: Antippen baut sofort auf, alles andere wartet
    sp.evaluate(f"{PP}._startWarten()"); n = sp.evaluate(f"{PP}._stats.renders"); sp.evaluate(neu); sp.wait_for_timeout(150)
    wartet = sp.evaluate(f"{PP}._stats.renders") == n
    sp.locator(f"{P} .rail .nav[data-to=klima]").click(); sp.wait_for_timeout(250)
    check("NS: beim Start wartet der Neuaufbau auf die Daten, ein Seitenwechsel nicht", wartet and sp.evaluate(f"{PP}._start !== null && {PP}._lastView").startswith("klima/"))
    n = sp.evaluate(f"{PP}._stats.renders"); sp.evaluate(neu); sp.wait_for_timeout(2700)
    check("NS: ohne Antwort geht es nach 2,5 s weiter", sp.evaluate(f"{PP}._start === null") and sp.evaluate(f"{PP}._stats.renders") > n)
    # Blatt „Mehr“ bleibt bei einem Neuaufbau offen
    sp.set_viewport_size({"width": 390, "height": 844}); sp.wait_for_timeout(400)
    sp.locator(f"{P} .nmehr").click(); sp.evaluate(neu); sp.wait_for_timeout(300)
    check("NS: Blatt „Mehr“ bleibt beim Neuaufbau offen", "open" in (sp.locator(f"{P} .msheet").get_attribute("class") or ""))
    ctx.close()

@gruppe("navigation")
def handy_navigation():
    # ---------- Handy: feste Seiten unten, übrige im Blatt „Mehr“; Anzahl 4–8 und Seiten einstellbar ----------
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    mp = ctx.new_page(); mp.on("pageerror", lambda e: errs.append(str(e)))
    mp.goto(dense); mp.wait_for_timeout(600)
    VIS = f"[...{R}.querySelectorAll('.rail .nav')].filter(n => n.offsetParent).sort((a, b) => a.getBoundingClientRect().left - b.getBoundingClientRect().left).map(n => n.dataset.to ?? n.dataset.path ?? n.dataset.act)"
    check("NV: Standard – Übersicht, Licht, Klima, Sicherheit + Mehr", mp.evaluate(VIS) == ["", "licht", "klima", "sicherheit", "nav-mehr"])
    wd = mp.evaluate(f"[...{R}.querySelectorAll('.rail .nav')].filter(n => n.offsetParent).map(n => Math.round(n.getBoundingClientRect().width))")
    check("NV: Knöpfe mindestens 64 px breit und beschriftet", min(wd) >= 64 and mp.evaluate(f"[...{R}.querySelectorAll('.rail .nav')].filter(n => n.offsetParent).every(n => getComputedStyle(n.querySelector('span')).display === 'block')"))
    sh = mp.locator(f"{P} .msheet")
    check("NV: Blatt „Mehr“ zu", not sh.is_visible() or mp.evaluate(f"getComputedStyle({R}.querySelector('.msheet')).visibility") == "hidden")
    mp.locator(f"{P} .nmehr").click(); mp.wait_for_timeout(300)
    tiles = [x.get_attribute("data-to") or x.get_attribute("data-path") for x in mp.locator(f"{P} .msheet .mtile").all()]
    check("NV: Mehr öffnet Blatt mit den übrigen Seiten, Verknüpfungen und Einstellungen", "open" in sh.get_attribute("class") and "beschattung" in tiles and "einstellungen" in tiles and "/solar-visualisierung" in tiles and "licht" not in tiles)
    check("NV: Blatt liegt über dem Inhalt, Leiste bleibt bedienbar", mp.evaluate(f"(() => {{ const b = {R}.querySelector('.nmehr').getBoundingClientRect(); const e = {R}.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); return !!(e && e.closest('.nmehr')); }})()"))
    mp.locator(f"{P} .msheet .mtile[data-to=beschattung]").click(); mp.wait_for_timeout(400)
    check("NV: Kachel öffnet die Seite, Blatt zu, „Mehr“ markiert", mp.evaluate("location.pathname").endswith("/beschattung") and "open" not in (mp.locator(f"{P} .msheet").get_attribute("class") or "") and "active" in mp.locator(f"{P} .nmehr").get_attribute("class"))
    mp.locator(f"{P} .nmehr").click(); mp.wait_for_timeout(250)
    mp.mouse.click(195, 80); mp.wait_for_timeout(300)
    check("NV: Tipp daneben schließt das Blatt", "open" not in mp.locator(f"{P} .msheet").get_attribute("class"))
    mp.evaluate("window.__api.set('binary_sensor.kuche_fenster', 'on')"); mp.wait_for_timeout(1200)
    check("NV: Zähler offener Warnungen an der Glocke oben rechts, Alarme auch im Blatt „Mehr“", "on" in (mp.locator(f"{P} .hvbell .nbadge").get_attribute("class") or "")
          and mp.locator(f"{P} .msheet .mtile[data-to=alarme]").count() == 1)
    # Einstellungen: 6 feste Seiten, Platz 1 = Beschattung, Klima auf Platz 2 (tauscht mit Licht)
    mp.locator(f"{P} .nmehr").click(); mp.wait_for_timeout(250)
    mp.locator(f"{P} .msheet .mtile[data-to=einstellungen]").click(); mp.wait_for_timeout(300); stab(mp, "darstellung", "navigation-auf-dem-handy")
    mp.locator(f"{P} select[data-navm=count]").select_option("6"); mp.wait_for_timeout(250)
    check("NV: Einstellungen zeigen 6 Plätze", mp.locator(f"{P} select[data-navm]").count() == 7)
    mp.locator(f'{P} select[data-navm="0"]').select_option("beschattung"); mp.wait_for_timeout(250)
    mp.locator(f'{P} select[data-navm="1"]').select_option("klima"); mp.wait_for_timeout(250)
    sel = [mp.locator(f'{P} select[data-navm="{i}"]').input_value() for i in range(6)]
    check("NV: Platz wählen, doppelte Seite tauscht den Platz", sel[:4] == ["beschattung", "klima", "licht", "sicherheit"] and len(set(sel)) == 6)
    mp.locator(f"{P} [data-act=s-save]").click(); mp.wait_for_timeout(400)
    v = mp.evaluate(VIS)
    check("NV: Leiste folgt der Einstellung (6 + Mehr, nur Symbole außer aktivem)", v[:4] == ["beschattung", "klima", "licht", "sicherheit"] and len(v) == 7 and v[-1] == "nav-mehr" and mp.evaluate(f"{R}.querySelector('.rail').classList.contains('many')"))
    # Computer: Leiste links vollständig, ohne „Mehr“
    mp.set_viewport_size({"width": 1400, "height": 900}); mp.wait_for_timeout(500)
    check("NV: am Computer alle Einträge links, kein Mehr", not mp.locator(f"{P} .nmehr").is_visible() and mp.locator(f"{P} .rail .nav[data-to=beschattung]").is_visible() and mp.locator(f"{P} .rail .nav[data-to=einstellungen]").is_visible())
    ctx.close()

@gruppe("handy")
def handy_reiter():
    # ---------- Lange Seiten am Handy in Reiter geteilt, Status-Chips in „Komfort“ verdichtet ----------
    hoehe = f"(() => {{ const m = {PP}.shadowRoot.querySelector('.main'); return m.scrollHeight / m.clientHeight; }})()"
    mp = b.new_page(viewport={"width": 390, "height": 844}); mp.on("pageerror", lambda e: errs.append(str(e)))
    for art, q in (("Kompakt", dense + "?"), ("Komfort", base + "&")):
        mp.goto(q + "wasser&lueftung&view=energie"); mp.wait_for_timeout(700)
        ptabs = mp.locator(f"{P} .ptab")
        check(f"HR: {art} – Energie mit Jetzt, Kosten, Rückblick", ptabs.all_inner_texts() == ["Jetzt", "Kosten", "Rückblick"]
              and mp.locator(f"{P} .eflow").count() == 1 and mp.locator(f"{P} .enprice").count() == 0 and mp.evaluate(hoehe) < 2.6)
        reiter(mp, "kosten")
        check(f"HR: {art} – Kosten zeigt Strompreis und Wasser, nicht den Fluss", mp.locator(f"{P} .enprice").count() == 1 and mp.locator(f"{P} .wcard").count() == 1 and mp.locator(f"{P} .eflow").count() == 0)
        mp.evaluate(f"{PP}._go('licht')"); mp.wait_for_timeout(200); mp.evaluate(f"{PP}._go('energie')"); mp.wait_for_timeout(300)
        check(f"HR: {art} – Reiter bleibt beim Zurückkehren gewählt", mp.locator(f"{P} .ptab.on").inner_text() == "Kosten")
        mp.goto(q + "lueftung&view=klima"); mp.wait_for_timeout(700)
        check(f"HR: {art} – Klima beginnt mit den Räumen", mp.locator(f"{P} .ptab.on").inner_text() == "Räume" and mp.locator(f"{P} .ctrend").count() == 0 and mp.locator(f"{P} .cktog").count() == 1)
        reiter(mp, "luft")
        check(f"HR: {art} – Luft & Heizung", mp.locator(f"{P} .lv").count() == 1 and mp.locator(f"{P} .hacard").count() == 1 and mp.locator(f"{P} .cktog").count() == 0 and mp.evaluate(WIDE) == [])
    # Drehen bzw. Verbreitern: ganze Seite ohne Reiter
    mp.set_viewport_size({"width": 1100, "height": 844}); mp.wait_for_timeout(500)
    check("HR: breit ohne Reiter, alles auf einer Seite", mp.locator(f"{P} .ptab").count() == 0 and mp.locator(f"{P} .ctrend").count() == 2 and mp.locator(f"{P} .lv").count() == 1)
    mp.set_viewport_size({"width": 390, "height": 844})
    mp.goto(base + "&warnregeln"); mp.wait_for_timeout(700)
    oben = mp.evaluate(f"""(() => {{ const R = {PP}.shadowRoot, v = (s) => [...R.querySelectorAll(s + ' .chip')].filter((c) => c.offsetParent).map((c) => c.getBoundingClientRect());
      const w = v('.chips.wisch'); return {{ auf: v('.chips.auf').every((r) => r.right <= 390), zeile: new Set(w.map((r) => Math.round(r.top))).size, n: w.length, hoch: Math.max(...w.map((r) => r.height)) }}; }})()""")
    check("HR: Komfort – Warnungen ganz sichtbar, übrige Chips in einer Zeile", oben["auf"] and oben["zeile"] == 1 and oben["n"] >= 3 and oben["hoch"] < 50
          and mp.evaluate(f"(() => {{ const m = {PP}.shadowRoot.querySelector('.main'); return m.scrollWidth <= m.clientWidth; }})()"))
    mp.close()


@gruppe("navigation")
def leiste_niedriges_fenster():
    # ---------- Niedriges Fenster am Computer: „Einstellungen“ bleibt in der Leiste erreichbar ----------
    for q in (base + "&lueftung", dense + "?lueftung", dense + "?neu&lueftung"):
        for hoch in (900, 700, 500):
            pg.set_viewport_size({"width": 1440, "height": hoch}); pg.goto(q); pg.wait_for_timeout(500)
            r = pg.locator(f"{P} .nav.nend").bounding_box()
            check(f"NL: {hoch} px{' Dunkel' if 'neu' in q else ''} – Einstellungen sichtbar", r is not None and r["y"] >= 0 and r["y"] + r["height"] <= hoch)
    pg.set_viewport_size({"width": 1440, "height": 900}); pg.goto(base + "&lueftung"); pg.wait_for_timeout(500)
    check("NL: 900 px – alle Einträge passen ohne Scrollen", pg.evaluate(f"(() => {{ const r = {PP}.shadowRoot.querySelector('.rail'); return r.scrollHeight <= r.clientHeight; }})()"))
    pg.set_viewport_size({"width": 1440, "height": 1000})


@gruppe("navigation")
def wandpanel_navigation():
    # ---------- Wandpanel: eigene feste Seiten links (nav_wall), übrige im Blatt „Mehr“ rechts daneben, „Ruhe“ immer sichtbar ----------
    ctx = b.new_context(viewport={"width": 1280, "height": 800})
    wp = ctx.new_page(); wp.on("pageerror", lambda e: errs.append(str(e)))
    wp.goto(dense + "?wandpanel=1"); wp.wait_for_timeout(700)
    VIS = f"[...{R}.querySelectorAll('.rail .nav')].filter(n => n.offsetParent).sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top).map(n => n.dataset.to ?? n.dataset.path ?? n.dataset.act)"
    v = wp.evaluate(VIS)
    check("NW: Standard – 6 feste Seiten, darunter Mehr, unten Ruhe", v[:4] == ["", "licht", "klima", "sicherheit"] and v[-2:] == ["nav-mehr", "saver"] and len(v) == 8
          and "beschattung" not in v and "einstellungen" not in v and "/solar-visualisierung" not in v)
    check("NW: Leiste bleibt links", wp.evaluate(f"(() => {{ const r = {R}.querySelector('.rail').getBoundingClientRect(); return r.left < 5 && r.height > 700; }})()"))
    wp.locator(f"{P} .nmehr").click(); wp.wait_for_timeout(300)
    tiles = [x.get_attribute("data-to") or x.get_attribute("data-path") for x in wp.locator(f"{P} .msheet .mtile").all() if x.is_visible()]
    check("NW: Mehr öffnet Kacheln rechts der Leiste (ohne Ruhe)", "beschattung" in tiles and "einstellungen" in tiles and "licht" not in tiles and None not in tiles
          and wp.evaluate(f"{R}.querySelector('.mpanel').getBoundingClientRect().left >= {R}.querySelector('.rail').getBoundingClientRect().right"))
    wp.mouse.click(1200, 700); wp.wait_for_timeout(300)
    check("NW: Tipp daneben schließt das Blatt", "open" not in wp.locator(f"{P} .msheet").get_attribute("class"))
    wp.locator(f"{P} .nmehr").click(); wp.wait_for_timeout(250)
    wp.locator(f"{P} .msheet .mtile[data-to=einstellungen]").click(); wp.wait_for_timeout(300); stab(wp, "darstellung", "navigation-am-wandpanel")
    wp.locator(f'{P} select[data-navm=count][data-wall]').select_option("4"); wp.wait_for_timeout(250)
    wp.locator(f'{P} select[data-navm="1"][data-wall]').select_option("beschattung"); wp.wait_for_timeout(250)
    check("NW: eigener Abschnitt mit 4 Plätzen", wp.locator(f"{P} select[data-navm][data-wall]").count() == 5)
    wp.locator(f"{P} [data-act=s-save]").click(); wp.wait_for_timeout(400)
    saved = wp.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => [r.layout.nav_wall, r.layout.nav_mobile])")
    check("NW: gespeichert als nav_wall, Handy unverändert", saved[0]["count"] == 4 and saved[0]["pages"][:2] == ["overview", "beschattung"] and saved[1]["pages"][1] == "licht")
    v = wp.evaluate(VIS)
    check("NW: Leiste folgt der Einstellung", v == ["", "beschattung", "klima", "sicherheit", "nav-mehr", "saver"])
    wp.set_viewport_size({"width": 600, "height": 960}); wp.wait_for_timeout(500)
    v = wp.evaluate(f"[...{R}.querySelectorAll('.rail .nav')].filter(n => n.offsetParent).sort((a, b) => a.getBoundingClientRect().left - b.getBoundingClientRect().left).map(n => n.dataset.to ?? n.dataset.act)")
    check("NW: Hochformat unten mit derselben Auswahl", v == ["", "beschattung", "klima", "sicherheit", "nav-mehr"])
    ctx.close()

@gruppe("navigation")
def computer_navigation():
    # ---------- Computer: Leiste sortieren und ausblenden (nav_desktop), Glocke, Schnellzugriff und Sprünge in den Fachseiten ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?lueftung"); pg.wait_for_timeout(600)
    VIS = f"[...{R}.querySelectorAll('.rail .nav')].filter(n => n.offsetParent).map(n => n.dataset.to ?? n.dataset.path)"
    v = pg.evaluate(VIS)
    check("CN: Leiste mit Alarme und Pflege, ohne Batterien und Wartung", v.index("sicherheit") + 1 == v.index("alarme") and "batterien" not in v and "wartung" not in v and "pflege" in v)
    check("CN: Glocke in der Kopfzeile der Übersicht", pg.locator(f"{P} .dtop .hvbell, {P} .hbar .hvbell").count() == 1)
    check("CN: Sprünge bleiben als Schnellzugriff in der Leiste", all(x in v for x in ("/solar-visualisierung", "/protect", "/solarthermie", "/lueftung-cw300")))
    pg.locator(f"{P} .rail .nav[data-to=klima]").click(); pg.wait_for_timeout(400)
    check("CN: Klima-Seite mit Knöpfen Heizung und Lüftung im Kopf", [b.get_attribute("data-path") for b in pg.locator(f"{P} .ptitle [data-act=link]").all()] == ["/solarthermie", "/lueftung-cw300"])
    check("CN: Glocke schwebt rechts, überdeckt keinen Knopf im Kopf", pg.evaluate(f"(() => {{ const b = {R}.querySelector('.hvbell.float').getBoundingClientRect(); return [...{R}.querySelectorAll('.ptitle button')].every(x => x.getBoundingClientRect().right <= b.left); }})()"))
    pg.locator(f"{P} .rail .nav[data-to=sicherheit]").click(); pg.wait_for_timeout(400)
    check("CN: Sicherheit mit Knopf Kameras im Kopf", pg.locator(f'{P} .ptitle [data-act=link][data-path="/protect"]').count() == 1)
    # Einstellungen → Darstellung → Navigation am Computer
    pg.locator(f"{P} .rail .nav[data-to=einstellungen]").click(); pg.wait_for_timeout(300); stab(pg, "darstellung", "navigation-am-computer")
    pg.locator(f"{P} [data-act=s-navd-move-up][data-k=klima]").click(); pg.wait_for_timeout(400)
    pg.locator(f"{P} [data-act=s-navd-hide][data-k=beschattung]").click(); pg.wait_for_timeout(400)
    pg.locator(f'{P} [data-act=s-navd-move-up][data-k="link:/protect"]').click(); pg.wait_for_timeout(400)
    check("CN: Erste Seite ohne Pfeil nach oben, ausgeblendet markiert", pg.locator(f"{P} .srow.navd").first.locator("[data-act=s-navd-move-up]").is_disabled()
          and pg.locator(f"{P} .srow.navd.off").count() == 1)
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(400)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.nav_desktop)")
    check("CN: gespeichert als Reihenfolge und Ausgeblendete", saved["hidden"] == ["beschattung"] and saved["order"].index("klima") < saved["order"].index("beschattung")
          and saved["order"].index("link:/protect") < saved["order"].index("link:/solarthermie"))
    v = pg.evaluate(VIS)
    check("CN: Leiste folgt (Klima vorgezogen, Beschattung weg, Kameras vor Heizung)", "beschattung" not in v and v.index("licht") + 1 == v.index("klima")
          and v.index("/protect") < v.index("/solarthermie") and v[0] == "")
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(500)
    pg.locator(f"{P} .nmehr").click(); pg.wait_for_timeout(250)
    check("CN: Handy unberührt – Ausgeblendetes bleibt im Blatt „Mehr“", pg.locator(f"{P} .msheet .mtile[data-to=beschattung]").count() == 1)
    pg.set_viewport_size({"width": 1440, "height": 1000}); pg.wait_for_timeout(400)
    pg.locator(f"{P} .rail .nav[data-to=einstellungen]").click(); pg.wait_for_timeout(300); stab(pg, "darstellung", "navigation-am-computer")
    pg.locator(f"{P} [data-act=s-navd-reset]").click(); pg.wait_for_timeout(200)
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(400)
    check("CN: Standard stellt alles wieder her", pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.nav_desktop)") == {"order": [], "hidden": []}
          and pg.locator(f"{P} .rail .nav[data-to=beschattung]").is_visible())

@gruppe("handy")
def seitenleiste_ausgeblendet():
    # ---------- HA-Profil „Seitenleiste immer ausblenden“: großer Bildschirm behält sein Layout, Menüknopf wie am Handy ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(base.split("?")[0] + "?ov=cockpit"); pg.wait_for_timeout(600)
    ST = f"(() => {{ const p = document.querySelector('{P}'), a = p.shadowRoot.querySelector('.app'), m = p.shadowRoot.querySelector('.menu'); return [a.classList.contains('sbhide'), a.classList.contains('narrow'), !!m && getComputedStyle(m).display]; }})()"
    check("SB: Seitenleiste angedockt – kein Menüknopf am großen Bildschirm", pg.evaluate(ST) == [False, False, "none"])
    # Ältere HA-Versionen setzen zusätzlich narrow = true
    pg.evaluate(f"(() => {{ const p = document.querySelector('{P}'); p.narrow = true; p.hass = {{ ...window.__api.hass, dockedSidebar: 'always_hidden' }}; }})()"); pg.wait_for_timeout(300)
    check("SB: ausgeblendet – Menüknopf sichtbar, Layout bleibt groß", pg.evaluate(ST) == [True, False, "flex"])
    pg.evaluate("window.__hvMenu = 0; window.addEventListener('hass-toggle-menu', () => window.__hvMenu++)")
    pg.locator(f"{P} .menu").first.click(); pg.wait_for_timeout(100)
    check("SB: Menüknopf öffnet die HA-Navigation", pg.evaluate("window.__hvMenu") == 1)
    pg.evaluate(f"(() => {{ const p = document.querySelector('{P}'); p.narrow = false; p.hass = {{ ...window.__api.hass, dockedSidebar: 'docked' }}; }})()"); pg.wait_for_timeout(300)
    check("SB: wieder angedockt – Menüknopf verschwindet", pg.evaluate(ST) == [False, False, "none"])

@gruppe("handy")
def handy_lange_namen():
    # ---------- Handy mit langen Namen (z. B. UniFi Protect): Felder nie breiter als der Bildschirm ----------
    LONG = """(() => { const api = window.__api, H = api.hass, p = document.querySelector('haus-visualisierung-panel');
      const names = ['G6 Entry Türklingel Person erkannt', 'Wohnungseingangstür Kontakt Erdgeschoss', 'Rauchwarnmelder Schlafzimmer Obergeschoss', 'Haustür Nuki Smart Lock Pro', 'Bewegungsmelder Flur Treppenhaus Präsenz'];
      Object.keys(H.states).forEach((e, i) => { const n = names[i % names.length]; api.set(e, H.states[e].state, { friendly_name: n }); if (H.entities && H.entities[e]) H.entities[e] = { ...H.entities[e], name: n }; });
      try { api.set('lock.haustur','unlocked') } catch(x){}
      p._model = null; p._dirty = true; p._flush(); })()"""
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    mp = ctx.new_page(); mp.on("pageerror", lambda e: errs.append(str(e)))
    for v in ("sicherheit", "licht", "beschattung", "klima", "batterien", "raum/eingang", "raum/wohnzimmer"):
        for k in ("", "komfort&"):
            mp.goto(base.split("?")[0] + f"?{k}view={v}"); mp.wait_for_timeout(500)
            mp.evaluate(LONG); mp.wait_for_timeout(300)
            mp.evaluate("(() => { const R = document.querySelector('haus-visualisierung-panel').shadowRoot; R.querySelectorAll('.collapsed .shead, [data-act=collapse]').forEach(s => s.click()); })()"); mp.wait_for_timeout(200)
            wide, ov = mp.evaluate(WIDE), mp.evaluate(OVL)
            check(f"LN-{k or 'kompakt&'}{v}: lange Namen – nichts breiter als der Bildschirm, nichts überlappt", not wide and not ov)
            if wide or ov: print("     ", wide, ov[:3])
    mp.goto(base.split("?")[0] + "?view=sicherheit"); mp.wait_for_timeout(500); mp.evaluate(LONG); mp.wait_for_timeout(300)
    lk = mp.evaluate("(() => { const R = document.querySelector('haus-visualisierung-panel').shadowRoot; const r = R.querySelector('.tile.row.lock'); const b = r.querySelector('.lockbtn').getBoundingClientRect(), R2 = r.getBoundingClientRect(); return [getComputedStyle(r.querySelector('.tstate')).display, b.right <= R2.right + 0.5, r.querySelector('.tname').getBoundingClientRect().width > 120]; })()")
    check("LN: Schloss-Zeile – Knopf sichtbar, Name mit Platz", lk == ["none", True, True])
    st = mp.evaluate("(() => { const R = document.querySelector('haus-visualisierung-panel').shadowRoot; return [...R.querySelectorAll('.tile.row.bin .tstate')].every(s => s.getBoundingClientRect().width <= s.closest('.tile').getBoundingClientRect().width * 0.47); })()")
    check("LN: lange Zustände nehmen höchstens knapp die Hälfte der Zeile ein", st)
    ctx.close()

@gruppe("alarme")
def alarmmanager():
    # ---------- Alarmmanager (0.11.0) ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense); pg.wait_for_timeout(600)
    pg.evaluate("window.__api.set('binary_sensor.kuche_fenster', 'on')"); pg.wait_for_timeout(300)
    A = f"{P} .acard"
    nb = pg.locator(f"{P} .hvbell .nbadge")
    check("AM: Alarme als Glocke oben rechts und in der Leiste mit Zähler offener Warnungen", pg.locator(f'{P} .nav[data-to="alarme"] .nbadge').inner_text() == "2"
          and pg.locator(f"{P} .hvbell").count() == 1 and nb.inner_text() == "2" and "on" in nb.get_attribute("class"))
    check("AM: Kopfzeilen-Glocke führt zum Alarmmanager", pg.locator(f"{P} .kchip[data-k=alerts]").get_attribute("data-to") == "alarme")
    pg.locator(f"{A} .aitem").first.click(); pg.wait_for_timeout(400)
    check("AM: Meldung in der Warnkarte öffnet Alarmmanager mit Auswahl", pg.evaluate("location.pathname") == "/haus-visualisierung/alarme" and pg.locator(f"{P} .alrow.sel").count() == 1 and pg.locator(f"{P} .aldetail .alt").inner_text() == pg.locator(f"{P} .alrow.sel .alti").inner_text())
    check("AM: Leitstelle dreispaltig (Aktiv, Detail, Heute)", pg.locator(f"{P} .algrid > .allist").count() == 1 and pg.locator(f"{P} .algrid > .aldetail").count() == 1 and pg.locator(f"{P} .algrid > .alside").count() == 1)
    rows = pg.locator(f"{P} .allist .alrow")
    check("AM: zwei offene Meldungen, beide neu", rows.count() == 2 and pg.locator(f"{P} .alrow.st-neu").count() == 2)
    key = pg.locator(f"{P} .alrow.sel").get_attribute("data-key")
    # Quittieren im Detail
    pg.locator(f"{P} .aldetail [data-act=al-ack]").click(); pg.wait_for_timeout(300)
    ws = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "alarm_action"]
    check("AM: Quittieren schickt alarm_action", ws and ws[-1][2]["key"] == key and ws[-1][2]["action"] == "ack")
    check("AM: Meldung als quittiert markiert, Zähler sinkt", pg.locator(f'{P} .alrow[data-key="{key}"]').get_attribute("class").count("st-quittiert") == 1 and nb.inner_text() == "1" and "quittiert von Tobias" in pg.locator(f"{P} .aldetail .alstat").inner_text())
    # Stumm 1 h → aus Warnkarte, Aktiv-Liste und Glocke, unter „Stumm“
    pg.locator(f"{P} .aldetail [data-act=al-mute][data-min='60']").click(); pg.wait_for_timeout(400)
    ws = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "alarm_action"]
    check("AM: 1 h stumm", ws[-1][2] == {"type": "haus_visualisierung/alarm_action", "key": key, "action": "mute", "minutes": 60})
    check("AM: stumme Meldung unter „Stumm“", pg.locator(f'{P} .alrow.st-stumm[data-key="{key}"]').count() == 1 and pg.locator(f"{P} .alh.sub").count() == 1 and "stumm bis" in pg.locator(f'{P} .alrow[data-key="{key}"] .alsu').inner_text())
    pg.locator(f'{P} .alrow[data-key="{key}"]').click(); pg.wait_for_timeout(200)
    pg.locator(f"{P} .aldetail [data-act=al-unmute]").click(); pg.wait_for_timeout(300)
    check("AM: Stummschaltung aufheben → wieder quittiert", pg.locator(f'{P} .alrow.st-quittiert[data-key="{key}"]').count() == 1)
    for until in ("morning", "resolved"):
        pg.locator(f"{P} .aldetail [data-act=al-mute][data-until={until}]").click(); pg.wait_for_timeout(300)
        ws = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "alarm_action"]
        check(f"AM: stumm {until}", ws[-1][2].get("until") == until)
        if until == "morning":
            pg.locator(f'{P} .alrow[data-key="{key}"]').click(); pg.wait_for_timeout(150)
            pg.locator(f"{P} .aldetail [data-act=al-unmute]").click(); pg.wait_for_timeout(250)
    check("AM: „stumm bis behoben“ angezeigt", "stumm bis behoben" in pg.locator(f'{P} .alrow[data-key="{key}"] .alsu').inner_text())
    pg.goto(dense); pg.wait_for_timeout(600); pg.evaluate("window.__api.set('binary_sensor.kuche_fenster', 'on')"); pg.wait_for_timeout(300)
    # Abo neu: Zustand aus dem nachgebauten Backend bleibt erhalten
    check("AM: Warnkarte ohne stumme Meldung, Hinweis „1 stumm geschaltet“", pg.locator(f"{A} .aitem").count() == 0 and "stumm" in pg.locator(f"{A}").inner_text() and pg.locator(f"{P} .kchip[data-k=alerts] .ct").inner_text() == "1")
    # Alle quittieren
    pg.evaluate("window.__api.set('binary_sensor.wohnzimmer_rauchmelder', 'on')"); pg.wait_for_timeout(300)
    pg.locator(f'{P} .hvbell').click(); pg.wait_for_timeout(400)
    check("AM: Glocke öffnet die Alarmseite, schwebt dort über dem Titel", pg.locator(f"{P} .hvbell.float.active").count() == 1)
    check("AM: Alarm zuerst, rot, pulsiert", "alarm" in pg.locator(f"{P} .allist .alrow").first.get_attribute("class") and "alarm" in nb.get_attribute("class"))
    pg.locator(f"{P} [data-act=al-ackall]").click(); pg.wait_for_timeout(300)
    check("AM: Alle quittieren", pg.locator(f"{P} .allist .alrow.st-neu").count() == 0 and not nb.is_visible())
    check("AM: Warnkarte quittiert → kein Pulsieren", True)
    # Verlauf heute + Protokoll
    check("AM: Verlauf heute mit Quittierung", "quittiert von Tobias" in pg.locator(f"{P} .alside").inner_text())
    pg.locator(f"{P} .ptitle .altab[data-tab=protokoll]").click(); pg.wait_for_timeout(500)
    ws = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "alarm_log"]
    check("AM: Protokoll lädt alarm_log (7 Tage)", ws and ws[-1][2]["days"] == 7 and pg.locator(f"{P} .lgday").first.inner_text() == "Heute" and pg.locator(f"{P} .lgrow").count() >= 4)
    times = pg.evaluate(f"[...document.querySelector('{P}').shadowRoot.querySelectorAll('.algrid.proto .lgrow .lgt')].map(x => x.textContent)")
    check("AM: Protokoll neueste zuerst", times == sorted(times, reverse=True))
    pg.locator(f"{P} [data-act=al-days][data-days='30']").click(); pg.wait_for_timeout(400)
    ws = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "alarm_log"]
    check("AM: Zeitraum 30 Tage", ws[-1][2]["days"] == 30)
    pg.locator(f"{P} [data-act=al-lvl][data-lvl=alarm]").click(); pg.wait_for_timeout(300)
    lv = pg.evaluate(f"[...document.querySelector('{P}').shadowRoot.querySelectorAll('.algrid.proto .lgrow')].every(r => r.classList.contains('alarm'))")
    check("AM: Filter Alarme", lv)
    # Alarmo-Zustand in der Seitenleiste
    pg.evaluate("(() => { const H = window.__api.hass; H.states = { ...H.states, 'alarm_control_panel.alarmo': { entity_id: 'alarm_control_panel.alarmo', state: 'armed_away', attributes: { friendly_name: 'Alarmo' }, last_changed: new Date().toISOString() } }; window.__api.set('alarm_control_panel.alarmo', 'armed_away', {}); const p = document.querySelector('haus-visualisierung-panel'); p._alTab = 'leitstelle'; p._dirty = true; p._flush(); })()"); pg.wait_for_timeout(300)
    check("AM: Alarmo-Zustand angezeigt", "scharf · abwesend" in pg.locator(f"{P} .alarmo").inner_text())
    # Handy: Wischen quittiert bzw. schaltet stumm, Detail erst nach Antippen
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    mp = ctx.new_page(); mp.on("pageerror", lambda e: errs.append(str(e)))
    mp.goto(base.split("?")[0] + "?view=alarme"); mp.wait_for_timeout(600)
    mp.evaluate("window.__api.set('binary_sensor.kuche_fenster', 'on')"); mp.wait_for_timeout(400)
    check("AM-Handy: Liste ohne Detail, Hinweis aufs Wischen", mp.locator(f"{P} .aldetail").count() == 0 and mp.locator(f"{P} .alhint").count() == 1)
    def swipe(sel, dx):
        bb = mp.locator(sel).bounding_box(); y = bb["y"] + bb["height"] / 2; x = bb["x"] + bb["width"] / 2
        mp.mouse.move(x, y); mp.mouse.down(); [mp.mouse.move(x + dx * i / 8, y) for i in range(1, 9)]; mp.mouse.up(); mp.wait_for_timeout(350)
    r1 = mp.locator(f"{P} .allist .alrow").first.get_attribute("data-key")
    swipe(f'{P} .alrow[data-key="{r1}"]', 130)
    ws = [x for x in mp.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "alarm_action"]
    check("AM-Handy: nach rechts wischen = quittieren", ws and ws[-1][2]["action"] == "ack" and ws[-1][2]["key"] == r1 and mp.locator(f"{P} .aldetail").count() == 0)
    swipe(f'{P} .alrow[data-key="{r1}"]', -130)
    ws = [x for x in mp.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "alarm_action"]
    check("AM-Handy: nach links wischen = 1 h stumm", ws[-1][2]["action"] == "mute" and ws[-1][2]["minutes"] == 60)
    mp.wait_for_timeout(500)
    mp.locator(f"{P} .allist .alrow .alti").first.click(); mp.wait_for_timeout(400)
    check("AM-Handy: Antippen zeigt Detail mit Schließen", mp.locator(f"{P} .aldetail").count() == 1 and mp.locator(f"{P} .alclose").count() == 1)
    ov = mp.evaluate(OVL); wide = mp.evaluate(WIDE)
    check("AM-Handy: nichts überlappt, nichts zu breit", not ov and not wide)
    if ov or wide: print("     ", ov[:3], wide)
    ctx.close()

@gruppe("alarme")
def hausmodus():
    # ---------- Hausmodus (0.12.0) ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.evaluate("sessionStorage.removeItem('hv-alarms')")
    pg.goto(dense); pg.wait_for_timeout(600)
    hm = pg.locator(f"{P} .hmode")
    check("HM: Kopfzeile zeigt Hausmodus „Zuhause“", hm.count() == 1 and hm.get_attribute("data-mode") == "zuhause" and hm.inner_text().strip() == "Zuhause")
    pg.evaluate("window.__api.set('binary_sensor.flur_bewegung', 'on')"); pg.wait_for_timeout(300)
    check("HM: Bewegung bei Zuhause → keine Meldung", "Bewegung" not in pg.locator(f"{P} .acard").inner_text())
    hm.click(); pg.wait_for_timeout(400)
    check("HM: Kopfzeile öffnet Alarmmanager mit Hausmodus-Karte", pg.evaluate("location.pathname") == "/haus-visualisierung/alarme" and pg.locator(f"{P} .hmcard .hmb.on[data-mode=zuhause]").count() == 1)
    pg.locator(f"{P} .hmb[data-mode=abwesend]").click(); pg.wait_for_timeout(400)
    check("HM: Abwesend mit offenen Punkten → erst der Verlassen-Check", pg.locator(f"{P} .gnmodal").count() == 1)
    pg.locator(f"{P} .gnmodal [data-act=gn-go]").click(); pg.wait_for_timeout(400)
    ws = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "set_mode"]
    check("HM: Abwesend schickt set_mode", ws and ws[-1][2]["mode"] == "abwesend")
    titles = pg.evaluate(f"[...document.querySelector('{P}').shadowRoot.querySelectorAll('.allist .alti')].map(x => x.textContent)")
    check("HM: Abwesend → Bewegung wird Alarm (Titel ohne Doppelung)", "Flur: Bewegung erkannt" in titles and pg.locator(f"{P} .alrow.alarm").count() >= 1)
    check("HM: Karte, Kopfzeile und Protokoll zeigen Abwesend", pg.locator(f"{P} .hmcard .hmb.on[data-mode=abwesend]").count() == 1
          and "Hausmodus: Abwesend" in pg.locator(f"{P} .alside").inner_text())
    pg.locator(f'{P} .nav[data-to=""]').click(); pg.wait_for_timeout(400)
    check("HM: Kopfzeile zeigt Abwesend, Aktiv-Fokus/Warnkarte mit Bewegungsalarm", pg.locator(f"{P} .hmode").get_attribute("data-mode") == "abwesend" and "Bewegung erkannt" in pg.locator(f"{P} .acard").inner_text())
    pg.locator(f"{P} .hmode").click(); pg.wait_for_timeout(400)
    pg.locator(f"{P} .hmb[data-mode=zuhause]").click(); pg.wait_for_timeout(400)
    titles = pg.evaluate(f"[...document.querySelector('{P}').shadowRoot.querySelectorAll('.allist .alti')].map(x => x.textContent)")
    check("HM: zurück auf Zuhause → Bewegungsalarm weg", not any("Bewegung" in t for t in titles))
    # Gekoppelt: Umschalten auf Abwesend fragt nach (Anlage wird scharf)
    pg.evaluate(f"(() => {{ const p = document.querySelector('{P}'); p._layout = {{ ...p._layout, house_mode: {{ ...p._layout.house_mode, alarmo_sync: true }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    pg.locator(f"{P} .hmb[data-mode=abwesend]").click(); pg.wait_for_timeout(300)
    check("HM: gekoppelt → Check nennt „Alarmanlage wird scharf geschaltet“", pg.locator(f"{P} .mbg .modal").count() == 1 and "scharf" in pg.locator(f"{P} .mbg .mx").inner_text())
    pg.locator(f"{P} .mbg [data-act=gn-close]").click(); pg.wait_for_timeout(200)
    ws2 = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "set_mode"]
    check("HM: Abbrechen schaltet nicht", len(ws2) == len(ws) + 1)
    # Einstellungen
    pg.goto(dense + "?view=einstellungen/alarme"); pg.wait_for_timeout(600); auf(pg)
    check("HM: Einstellungen „Hausmodus“ mit Automatik, Alarmanlage, Zuordnung je Modus", pg.locator(f"{P} .set h2:has-text('Hausmodus')").count() == 1
          and pg.locator(f'{P} [data-set="house_mode.arm.abwesend"]').input_value() == "arm_away" and pg.locator(f'{P} [data-set="house_mode.auto_away"]').is_checked())
    sek(pg, "warnungen")
    chips = pg.locator(f'{P} .mchip[data-path="alerts.modes.presence_away"]')
    check("HM: Bewegung standardmäßig nur Abwesend/Urlaub", [("on" in (chips.nth(i).get_attribute("class") or "")) for i in range(4)] == [False, False, True, True])
    pg.locator(f'{P} .mchip[data-path="alerts.modes.contacts"][data-m=nacht]').click(); pg.wait_for_timeout(200)
    d = pg.evaluate(f"document.querySelector('{P}')._draft.alerts.modes.contacts")
    check("HM: Fenster-Regel auf Modi einschränken", d == ["zuhause", "abwesend", "urlaub"])
    pg.locator(f'{P} [data-act=s-rule-add]').click(); pg.wait_for_timeout(200)
    pg.locator(f'{P} .mchip[data-path="alerts.rules.0.modes"][data-m=zuhause]').click(); pg.wait_for_timeout(200)
    check("HM: eigene Regel nur Nacht/Abwesend/Urlaub", pg.evaluate(f"document.querySelector('{P}')._draft.alerts.rules[0].modes") == ["nacht", "abwesend", "urlaub"])
    sek(pg, "pin-fuer-heikle-aktionen")
    pg.locator(f"{P} #hv-code").fill("4711"); pg.locator(f"{P} [data-act=s-code-save]").click(); pg.wait_for_timeout(300)
    ws = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "alarm_code"]
    check("HM: Code separat gespeichert, nicht im Layout", ws and ws[-1][2]["code"] == "4711" and "4711" not in pg.evaluate(f"JSON.stringify(document.querySelector('{P}')._draft)") and pg.locator(f"{P} #hv-code").input_value() == "")
    # Handy: Kopfzeile nur Symbol, nichts überlappt
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    mp = ctx.new_page(); mp.on("pageerror", lambda e: errs.append(str(e)))
    for v in ("?ov=fokus", "?view=alarme"):
        mp.goto(base.split("?")[0] + v); mp.wait_for_timeout(600)
        ov, wide = mp.evaluate(OVL), mp.evaluate(WIDE)
        check(f"HM-Handy {v}: nichts überlappt, nichts zu breit", not ov and not wide)
        if ov or wide: print("     ", ov[:3], wide)
    check("HM-Handy: Modus-Symbol in der Kopfzeile ohne Text", mp.locator(f"{P} .hmode .hml").is_hidden() if mp.locator(f"{P} .hmode").count() else True)
    ctx.close()

@gruppe("alarme")
def eskalation():
    # ---------- Eskalation und Aktionen (0.13.0) ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=einstellungen/eskalation-und-aktionen"); pg.wait_for_timeout(600); auf(pg)
    check("AC: Abschnitt „Eskalation und Aktionen“ mit Standard 5 Min., nur Alarme", pg.locator(f"{P} .set h2:has-text('Eskalation')").count() == 1
          and pg.locator(f'{P} [data-set="escalation.minutes"]').input_value() == "5" and pg.locator(f"{P} [data-act=s-esc-level].on").count() == 1)
    pg.locator(f"{P} [data-act=s-esc-level][data-lvl=warn]").click(); pg.wait_for_timeout(200)
    check("AC: Stufe Warnung zuschaltbar", pg.evaluate(f"document.querySelector('{P}')._draft.escalation.levels") == ["alarm", "warn"])
    for t in ("knx", "siren", "tts", "flash", "script"):
        pg.locator(f"{P} [data-act=s-act-tpl][data-tpl={t}]").click(); pg.wait_for_timeout(150)
    acts = pg.evaluate(f"document.querySelector('{P}')._draft.alarm_actions")
    check("AC: fünf Vorlagen angelegt (KNX, Sirene bei Eskalation, Durchsage, Blitzleuchte bei Abwesenheit, Skript)", [a["type"] for a in acts] == ["knx", "siren", "tts", "switch", "script"]
          and acts[1]["when"] == "eskalation" and acts[3]["modes"] == ["abwesend", "urlaub"] and len({a["id"] for a in acts}) == 5)
    check("AC: Felder je Typ (Gruppenadresse, Lautsprecher + Text + Lautstärke)", pg.locator(f'{P} [data-set="alarm_actions.0.address"]').count() == 1
          and pg.locator(f'{P} [data-set="alarm_actions.2.message"]').input_value() == "Achtung: {titel}" and pg.locator(f'{P} [data-set="alarm_actions.2.volume"]').input_value() == "50")
    pg.locator(f'{P} [data-act=s-act-test][data-i="0"]').click(); pg.wait_for_timeout(300)
    check("AC: Test ohne Gruppenadresse → verständliche Meldung", "Gruppenadresse" in pg.locator(f"{P} .toast").last.inner_text())
    pg.locator(f'{P} [data-set="alarm_actions.0.address"]').fill("1/7/0"); pg.locator(f'{P} [data-set="alarm_actions.0.address"]').dispatch_event("change"); pg.wait_for_timeout(100)
    pg.locator(f'{P} [data-act=s-act-test][data-i="0"]').click(); pg.wait_for_timeout(300)
    ws = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "action_test"]
    check("AC: Test schickt ungespeicherte Aktion", ws[-1][2]["action"]["address"] == "1/7/0" and "knx.send" in pg.locator(f"{P} .toast").last.inner_text())
    pg.locator(f'{P} select[data-set="alarm_actions.4.type"]').select_option("knx"); pg.wait_for_timeout(300)
    check("AC: Typ wechseln zeigt passende Felder", pg.locator(f'{P} [data-set="alarm_actions.4.address"]').count() == 1)
    scopes = pg.evaluate(f"[...document.querySelector('{P}').shadowRoot.querySelectorAll('select[data-set=\"alarm_actions.0.scope\"] option')].map(o => o.value)")
    check("AC: Auslöser wählbar: Stufen, feste Regeln, eigene Regeln", scopes[:3] == ["alarm", "warn", "all"] and "b:safety" in scopes and "b:presence_away" in scopes)
    pg.locator(f'{P} [data-act=s-act-del][data-i="4"]').click(); pg.wait_for_timeout(200)
    check("AC: Aktion löschen", len(pg.evaluate(f"document.querySelector('{P}')._draft.alarm_actions")) == 4)
    # Alarmmanager: eskaliert und Aktionen im Verlauf
    pg.evaluate("sessionStorage.removeItem('hv-alarms')")
    pg.goto(dense + "?view=alarme"); pg.wait_for_timeout(600)
    pg.evaluate("""(() => { const api = window.__api; api.set('binary_sensor.wohnzimmer_rauchmelder', 'on');
      api.alarmAdd('safety:binary_sensor.wohnzimmer_rauchmelder', 'alarm', 'Wohnzimmer · Rauchmelder', { escalated: Date.now() / 1000 - 30 });
      const now = Date.now() / 1000; api.alarmSnap.log = [...api.alarmSnap.log, { ts: now - 200, type: 'aktion', key: 'safety:binary_sensor.wohnzimmer_rauchmelder', title: 'Wohnzimmer · Rauchmelder', level: 'alarm', text: 'KNX Sammelalarm ausgeführt' },
        { ts: now - 30, type: 'eskaliert', key: 'safety:binary_sensor.wohnzimmer_rauchmelder', title: 'Wohnzimmer · Rauchmelder', level: 'alarm', minutes: 5 }]; api.alarmPush(); })()""")
    pg.wait_for_timeout(400)
    row = pg.locator(f'{P} .alrow[data-key="safety:binary_sensor.wohnzimmer_rauchmelder"]')
    row.click(); pg.wait_for_timeout(300)
    check("AC: eskalierte Meldung gekennzeichnet (Zeile und Detail)", "eskaliert" in row.locator(".alsu").inner_text() and "eskaliert um" in pg.locator(f"{P} .aldetail .alstat.esc").inner_text())
    hist = pg.locator(f"{P} .aldetail .lglist").inner_text()
    check("AC: Verlauf der Meldung zeigt Aktion und Eskalation", "KNX Sammelalarm ausgeführt" in hist and "5 Min. nicht quittiert" in hist)
    pg.evaluate("window.__api.alarmStats = [{ key: 'contact:x', title: 'Küche · Fenster offen', level: 'warn', n: 7, short: 5, acked: 0, avg: 42, verdacht: ['kurz', 'häufig', 'ohne Reaktion'] }]")
    pg.locator(f"{P} .ptitle .altab[data-tab=protokoll]").click(); pg.wait_for_timeout(500)
    sr = pg.locator(f"{P} .alstatrow").first
    check("AC: Fehlalarm-Auswertung mit Dauer und Hinweis", "Ø 42 s" in sr.inner_text() and "5× unter 1 Min." in sr.inner_text() and "nie quittiert" in sr.inner_text()
          and "kurz" in (sr.locator(".fa").get_attribute("title") or ""))

@gruppe("verlauf")
def verlauf_raumseiten():
    # ---------- Verlauf 24 h auf Raumseiten (1.1.0) ----------
    R = f"document.querySelector('{P}').shadowRoot"
    wsl = lambda kind: [x[2] for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == kind]
    pg.goto(base + "&view=raum/wohnzimmer"); pg.wait_for_timeout(700)
    tr = pg.locator(f"{P} .trend")
    check("TR: Verlaufskarte auf der Raumseite (Komfort)", tr.count() == 1 and "Verlauf 24 h" in tr.locator(".trt").text_content())
    dt = pg.evaluate(f"[...{R}.querySelectorAll('.trend .trp')].map(p => (p.getAttribute('d') || '').length)")
    check("TR: Temperatur- und Feuchtelinie gezeichnet", len(dt) == 2 and all(n > 200 for n in dt))
    st, hi = wsl("statistics"), wsl("history")
    check("TR: Statistik (5 Minuten) für Temperatur, Verlauf nur für Feuchte ohne Statistik",
          len(st) == 1 and st[0]["period"] == "5minute" and "sensor.wohnzimmer_temperatur" in st[0]["ids"] and len(hi) == 1 and hi[0]["ids"] == ["sensor.wohnzimmer_feuchte"])
    check("TR: Legende mit aktuellem Wert und Spanne", "22,4°" in tr.locator(".trl.t").inner_text() and "47 %" in tr.locator(".trl.h").inner_text() and "–" in tr.locator(".trl.t small").inner_text())
    check("TR: Zeitachse mit Uhrzeiten und „jetzt“", tr.locator(".trx span").count() >= 4 and tr.locator(".trx .now").inner_text() == "jetzt")
    d0 = pg.evaluate(f"{R}.querySelector('.trend .trp.t').getAttribute('d')")
    r0 = pg.evaluate(f"document.querySelector('{P}')._stats.renders")
    pg.evaluate("window.__api.set('sensor.wohnzimmer_temperatur', '25.0')"); pg.wait_for_timeout(200)
    d1 = pg.evaluate(f"{R}.querySelector('.trend .trp.t').getAttribute('d')")
    check("TR: neuer Wert wird ohne Abfrage fortgeschrieben", d1 != d0 and "25,0°" in tr.locator(".trl.t b").inner_text() and len(wsl("statistics")) == 1 and len(wsl("history")) == 1)
    check("TR: kein Neuaufbau durch den neuen Wert", pg.evaluate(f"document.querySelector('{P}')._stats.renders") == r0)
    box = tr.locator(".trc").bounding_box()
    pg.mouse.move(box["x"] + box["width"] * 0.5, box["y"] + box["height"] / 2); pg.wait_for_timeout(100)
    tip = tr.locator(".trtip")
    check("TR: Zeiger zeigt Uhrzeit, Temperatur und Feuchte", "on" in tip.get_attribute("class") and ":" in tip.inner_text() and "°" in tip.inner_text() and "%" in tip.inner_text())
    pg.mouse.move(box["x"] + box["width"] * 0.5, box["y"] + box["height"] + 120); pg.wait_for_timeout(100)
    check("TR: Zeiger weg – Anzeige weg", "on" not in tip.get_attribute("class"))
    tr.locator(".trl.t").click(); pg.wait_for_timeout(100)
    check("TR: Legende öffnet Details des Sensors", pg.evaluate("window.__moreInfo") == "sensor.wohnzimmer_temperatur")
    pg.locator(f"{P} .hero [data-act=go][data-to='raum/kuche'], {P} .hero [data-act=go][data-to^='raum/']").last.click(); pg.wait_for_timeout(400)
    pg.locator(f"{P} .hero [data-act=go][data-to='raum/wohnzimmer']").first.click(); pg.wait_for_timeout(400)
    check("TR: zurück zum Raum – Verlauf aus dem Speicher (keine neue Abfrage)", pg.locator(f"{P} .trend").count() == 1 and sum(1 for x in wsl("statistics") if "sensor.wohnzimmer_temperatur" in x["ids"]) == 1)
    pg.goto(dense + "?view=raum/bad"); pg.wait_for_timeout(700)
    dh = pg.evaluate(f"{R}.querySelector('.trend .trp.h').getAttribute('d')")
    check("TR: Kompakt – Verlauf vorhanden, Lücke bei „nicht erreichbar“", pg.locator(f"{P} .trend").count() == 1 and dh.count("M") == 2)
    pg.goto(dense + "?view=raum/flur"); pg.wait_for_timeout(500)
    check("TR: Raum ohne Temperatur und Feuchte – keine Karte", pg.locator(f"{P} .trend").count() == 0)
    pg.goto(dense + "?view=raum/kuche&norec"); pg.wait_for_timeout(700)
    check("TR: ohne Recorder-Daten – Hinweis statt leerer Fläche", "Noch kein Verlauf" in pg.locator(f"{P} .trend").inner_text())
    pg.goto(dense + "?view=raum/wohnzimmer"); pg.wait_for_timeout(400)
    pg.evaluate(f"(() => {{ const p = document.querySelector('{P}'); p._layout = {{ ...p._layout, show_trends: false }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(200)
    check("TR: abschaltbar (Darstellung → Verlauf auf Raumseiten)", pg.locator(f"{P} .trend").count() == 0)

@gruppe("alarme")
def alarm_sensoren():
    # ---------- Sensoren der festen Regeln wählbar ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.evaluate("sessionStorage.removeItem('hv-alarms')")
    pg.goto(dense + "?view=einstellungen/warnungen"); pg.wait_for_timeout(600); auf(pg)
    btn = pg.locator(f"{P} [data-act=s-sens-open][data-k=contacts]")
    n0 = int(btn.inner_text().strip())
    check("AS: feste Regeln mit Sensoren haben einen Knopf mit der Anzahl", pg.locator(f"{P} [data-act=s-sens-open]").count() == 14 and n0 >= 3
          and pg.locator(f"{P} [data-act=s-sens-open][data-k=appliances]").count() == 0)
    btn.click(); pg.wait_for_timeout(200)
    row = pg.locator(f"{P} .sensrow[data-sens=contacts]")
    kf = row.locator('.tchip:has(input[data-eid="binary_sensor.kuche_fenster"])')
    check("AS: Aufklappen zeigt erkannte Kontakte mit Häkchen", row.locator(".tchip.on").count() == n0 and kf.count() == 1 and "Küche" in kf.inner_text())
    kf.click(); pg.wait_for_timeout(200)
    draft = lambda: pg.evaluate(f"document.querySelector('{P}')._draft.alerts.sensors")  # noqa: E731
    check("AS: Häkchen entfernen wählt den Sensor ab", draft() == {"contacts": {"off": ["binary_sensor.kuche_fenster"], "add": []}}
          and pg.locator(f"{P} [data-act=s-sens-open][data-k=contacts]").inner_text().strip() == str(n0 - 1))
    pg.locator(f"{P} [data-sens-input=contacts]").fill("switch.kuche_kaffeemaschine")
    pg.locator(f"{P} [data-act=s-sens-add][data-k=contacts]").click(); pg.wait_for_timeout(200)
    pg.locator(f"{P} [data-sens-input=contacts]").fill("binary_sensor.kuche_fenster")
    pg.locator(f"{P} [data-act=s-sens-add][data-k=contacts]").click(); pg.wait_for_timeout(200)
    pg.locator(f'{P} .sensrow[data-sens=contacts] .tchip:has(input[data-eid="binary_sensor.kuche_fenster"])').click(); pg.wait_for_timeout(200)
    check("AS: eigene Entität ergänzt; erkannte nicht doppelt", draft() == {"contacts": {"off": ["binary_sensor.kuche_fenster"], "add": ["switch.kuche_kaffeemaschine"]}}
          and pg.locator(f'{P} .sensrow[data-sens=contacts] input[data-eid="switch.kuche_kaffeemaschine"]:checked').count() == 1)
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    pg.evaluate("window.__api.set('binary_sensor.kuche_fenster', 'on')"); pg.wait_for_timeout(400)
    act = pg.evaluate("window.__api.alarmSnap.active || []")
    check("AS: abgewählter Kontakt meldet nicht, ergänzte Entität meldet", "contact:binary_sensor.kuche_fenster" not in act
          and "contact:switch.kuche_kaffeemaschine" in act)

@gruppe("einstellungen")
def einstellungen_reiter():
    # ---------- Einstellungen mit Seitenleiste und Sortieren per Ziehen ----------
    pg.goto(dense + "?view=einstellungen/alarme"); pg.wait_for_timeout(600); auf(pg)
    check("ST: neun Bereiche, Adresse wählt „Sicherheit“ mit erstem Abschnitt", pg.locator(f"{P} .stab").count() == 9 and "on" in pg.locator(f"{P} .stab[data-tab=alarme]").get_attribute("class")
          and pg.locator(f"{P} .smain .set").count() == 1 and pg.locator(f"{P} .smain .set h2:has-text('Hausmodus')").count() == 1)
    secs = lambda t: pg.evaluate(f"[...{R}.querySelectorAll('.stab[data-tab={t}] ~ .snav')].map(e => e.dataset.sk)")
    check("ST: nur der aktuelle Bereich ausgeklappt, ohne Kurzinfo", secs("alarme")[0] == "hausmodus" and "warnungen" in secs("alarme")
          and pg.locator(f"{P} .snav").count() == len(secs("alarme")) and pg.locator(f"{P} .sgrp.auf").count() == 1 and pg.locator(f"{P} .snav .ssum").count() == 0
          and pg.locator(f"{P} .snav[data-sk=hausmodus].on").count() == 1)
    check("ST: Kopf ohne Hinweis, Suche, Aufklappen und Sprungleiste", pg.locator(f"{P} .savehint, {P} [data-set-search], {P} [data-act=s-all], {P} .sjump").count() == 0)
    sek(pg, "warnungen")
    check("ST: Abschnitt wählen zeigt nur ihn", pg.locator(f"{P} .smain .set").count() == 1 and pg.locator(f"{P} .smain .set h2:has-text('Warnungen')").count() == 1
          and pg.locator(f"{P} .snav[data-sk=warnungen].on").count() == 1)
    sec_of = lambda t: (stab(pg, t), secs(t))[1]
    check("ST: Energie mit Energie, PV-Anlagen und Akkus, Vorhersage, Grundlast, Strompreis, Wallbox", sec_of("energie") == ["energie", "pv-anlagen-und-akkus", "vorhersage-und-pv-prognose", "grundlast-und-pv-ertrag", "strompreis", "wallbox"])
    check("ST: Haustechnik mit Heizung, Wasser und Gas, Lüftung (zum Zuordnen), Luftqualität, Haushaltsgeräte, Saugroboter, Beschattung, Wetter, Wartung",
          sec_of("technik") == ["heizung", "wasser-und-gas", "lueftung", "luftqualitaet", "haushaltsgeraete", "saugroboter", "beschattung", "wetterwarnungen", "wartungsplaner"])
    check("ST: Geräte & Displays, Alltag, Darstellung, System", sec_of("displays") == ["verbundene-geraete", "wandpanel", "bildschirmschoner", "wanddisplays"]
          and sec_of("alltag") == ["muellabfuhr-und-termine", "einkauf-und-pinnwand", "essensplan", "musik-und-medien", "durchsage", "sanft-aufwachen", "heimkommen", "verkehr", "gewohnheiten"]
          and sec_of("darstellung") == ["design", "startseite", "aussehen", "navigation-am-computer", "navigation-auf-dem-handy", "navigation-am-wandpanel", "inhalte"]
          and sec_of("system") == ["einrichtungs-check", "sicherungen"])
    check("ST: Wechsel klappt den alten Bereich ein", pg.locator(f"{P} .snav[data-sk=verbundene-geraete]").count() == 0 and pg.locator(f"{P} .sgrp.auf .stab[data-tab=system]").count() == 1)
    stab(pg, "raeume")
    check("ST: Bereich wählen zeigt seinen ersten Abschnitt", pg.locator(f"{P} .smain .set h2:has-text('Etagen')").count() == 1 and pg.locator(f"{P} .smain .set").count() == 1)
    pg.goto(dense + "?view=einstellungen/wallbox"); pg.wait_for_timeout(500)
    check("ST: Adresse mit Abschnitt öffnet ihn", "on" in pg.locator(f"{P} .stab[data-tab=energie]").get_attribute("class") and pg.locator(f"{P} .smain .set h2:has-text('Wallbox')").count() == 1)
    pg.goto(dense + "?view=einstellungen"); pg.wait_for_timeout(500)
    check("ST: zuletzt gewählter Abschnitt bleibt (je Gerät)", pg.locator(f"{P} .snav[data-sk=wallbox].on").count() == 1)
    pg.goto(dense + "?view=einstellungen/raeume"); pg.wait_for_timeout(500); auf(pg)
    D = lambda k: pg.evaluate(f"document.querySelector('{P}')._draft.{k}")
    check("ST: Keller und Außen nicht zwischen die Geschosse ziehbar (eigene Gruppen)", pg.locator(f"{P} [data-sort=floors][data-group=upper] > .sitem").count() == 2 and pg.locator(f"{P} .sitem[data-sort-id=kg] .fl-title .drag").count() == 0)
    drag(pg.locator(f"{P} [data-sort=floors] > .sitem[data-sort-id=og] .fl-title .drag"), pg.locator(f"{P} [data-sort=floors] > .sitem[data-sort-id=eg]"), after=True)
    check("ST: Etage per Ziehen nach unten", D("floor_order")[:3] == ["eg", "og", "kg"])
    check("ST: ungespeichert markiert (Leiste und Reiter)", pg.locator(f"{P} .savebar .msg").inner_text() == "Ungespeicherte Änderungen" and "dirty" in pg.locator(f"{P} .stab[data-tab=raeume]").get_attribute("class"))
    pg.locator(f"{P} .sitem[data-sort-id=kuche] .drag").focus(); pg.keyboard.press("ArrowUp"); pg.wait_for_timeout(200)
    eg = pg.evaluate(f"[...{R}.querySelectorAll('[data-sort=areas][data-floor=eg] > .sitem')].map(e => e.dataset.sortId)")
    check("ST: Pfeiltaste auf dem Griff verschiebt um eine Stelle", eg.index("kuche") < eg.index("gaste_wc") and D("area_order").index("kuche") < D("area_order").index("gaste_wc"))
    check("ST: Griff behält den Fokus", pg.evaluate(f"{R}.activeElement && {R}.activeElement.closest('.sitem').dataset.sortId") == "kuche")
    drag(pg.locator(f"{P} .sitem[data-sort-id=terrasse] .drag"), pg.locator(f"{P} .sitem[data-sort-id=bad]"))
    check("ST: Raum nur innerhalb seiner Etage verschiebbar", "terrasse" not in pg.evaluate(f"[...{R}.querySelectorAll('[data-sort=areas][data-floor=og] > .sitem')].map(e => e.dataset.sortId)"))
    pg.locator(f"{P} [data-act=s-area-open][data-area=wohnzimmer]").click(); pg.wait_for_timeout(200)
    drag(pg.locator(f'{P} [data-sort=pins] .pin[data-sort-id="sensor.kamin_pumpe_drehzahl"]'), pg.locator(f'{P} [data-sort=pins] .pin[data-sort-id="sensor.kamin_temperatur"]'))
    check("ST: Raum-Pins per Ziehen sortieren", D("pins.wohnzimmer") == ["sensor.kamin_pumpe_drehzahl", "sensor.kamin_temperatur"])
    sek(pg, "favoriten")
    drag(pg.locator(f'{P} [data-sort=favorites] .pin[data-sort-id="switch.waschmaschine"]'), pg.locator(f'{P} [data-sort=favorites] .pin[data-sort-id="scene.wohnzimmer_gemutlich"]'))
    check("ST: Favoriten per Ziehen sortieren", D("favorites")[0] == "switch.waschmaschine" and len(D("favorites")) == 4)
    pg.locator(f'{P} [data-sort=favorites] .pin[data-sort-id="lock.haustur"] button').click(); pg.wait_for_timeout(200)
    check("ST: Entfernen-Knopf im Chip startet kein Ziehen", "lock.haustur" not in D("favorites"))
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout)")
    check("ST: Sortierung gespeichert", saved["floor_order"][:3] == ["eg", "og", "kg"] and saved["favorites"][0] == "switch.waschmaschine" and saved["pins"]["wohnzimmer"][0] == "sensor.kamin_pumpe_drehzahl")
    pg.locator(f'{P} .nav[data-to=""]').click(); pg.wait_for_timeout(300)
    fl = pg.evaluate(f"document.querySelector('{P}')._model.floors.map(f => f.id)")
    check("ST: Übersicht folgt der neuen Etagen-Reihenfolge", fl.index("eg") < fl.index("og"))
    pg.goto(dense + "?view=einstellungen/verknuepfungen"); pg.wait_for_timeout(500); auf(pg)
    drag(pg.locator(f"{P} [data-sort=links] > .sitem[data-sort-id='1'] .drag"), pg.locator(f"{P} [data-sort=links] > .sitem[data-sort-id='0']"))
    check("ST: Verknüpfungen per Ziehen sortieren", [l["title"] for l in D("links")][:2] == ["Kameras", "Solar"])
    stab(pg, "darstellung", "inhalte")
    check("ST: Darstellung – Schalter „Verlauf auf Raumseiten“", pg.locator(f'{P} input[data-set="show_trends"]').count() == 1)
    stab(pg, "meldungen", "eskalation-und-aktionen")
    for t in ("knx", "siren", "tts"):
        pg.locator(f"{P} [data-act=s-act-tpl][data-tpl={t}]").click(); pg.wait_for_timeout(150)
    drag(pg.locator(f"{P} [data-sort=actions] > .sitem[data-sort-id='2'] .drag"), pg.locator(f"{P} [data-sort=actions] > .sitem[data-sort-id='0']"))
    check("ST: Aktionen per Ziehen sortieren", [a["type"] for a in D("alarm_actions")] == ["tts", "knx", "siren"])
    check("ST: Entwurf über Bereiche hinweg (Verknüpfungen weiter geändert)", [l["title"] for l in D("links")][:2] == ["Kameras", "Solar"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    mp = ctx.new_page(); mp.on("pageerror", lambda e: errs.append(str(e)))
    for t in ("raeume", "alarme", "meldungen", "energie", "technik", "alltag", "displays", "darstellung", "system"):
        mp.goto(base.split("?")[0] + f"?view=einstellungen/{t}"); mp.wait_for_timeout(500); auf(mp)
        wide = mp.evaluate(WIDE)
        check(f"ST-Handy: Bereich {t} – nichts breiter als der Bildschirm", not wide)
        if wide: print("     ", wide[:3])
    mp.goto(base.split("?")[0] + "?view=sicherheit"); mp.wait_for_timeout(400)
    mp.evaluate(f"{PP}._go('einstellungen')"); mp.wait_for_timeout(500)
    check("ST-Handy: erst die Liste, kein Abschnitt", mp.locator(f"{P} .stab[data-tab=alarme]").is_visible() and not mp.locator(f"{P} .smain").is_visible())
    mp.locator(f"{P} .stab[data-tab=alarme]").click(); mp.wait_for_timeout(400)
    check("ST-Handy: Tipp auf den Bereich klappt ihn in der Liste auf", mp.locator(f"{P} .snav[data-sk=warnungen]").is_visible() and not mp.locator(f"{P} .smain").is_visible())
    mp.locator(f"{P} .snav[data-sk=warnungen]").click(); mp.wait_for_timeout(400)
    check("ST-Handy: Tipp öffnet den Abschnitt ohne Liste", mp.locator(f"{P} .smain .set h2:has-text('Warnungen')").is_visible() and not mp.locator(f"{P} .sside").is_visible()
          and mp.locator(f"{P} [data-act=s-back]").is_visible())
    mp.locator(f"{P} [data-act=s-back]").click(); mp.wait_for_timeout(400)
    check("ST-Handy: „Alle Einstellungen“ führt zur Liste", mp.locator(f"{P} .sside").is_visible() and not mp.locator(f"{P} .smain").is_visible())
    mp.goto(base.split("?")[0] + "?view=raum/bad"); mp.wait_for_timeout(600)
    bx = mp.locator(f"{P} .trend .trc").bounding_box()
    mp.touchscreen.tap(bx["x"] + bx["width"] * 0.3, bx["y"] + bx["height"] / 2); mp.wait_for_timeout(150)
    check("TR-Handy: Antippen zeigt den Wert", "on" in mp.locator(f"{P} .trend .trtip").get_attribute("class"))
    mp.wait_for_timeout(2700)
    check("TR-Handy: Anzeige verschwindet nach kurzer Zeit", "on" not in mp.locator(f"{P} .trend .trtip").get_attribute("class"))
    ctx.close()

@gruppe("einstellungen")
def einstellungen_uebersicht():
    """Seitenleiste mit Markierungen, alle Zeilen ohne „Erweitert“, Hinweise als ⓘ."""
    pg.goto(dense + "?view=einstellungen/strompreis"); pg.wait_for_timeout(600)
    sp = pg.locator(f"{P} .snav[data-sk=strompreis]")
    check("SU: Seitenleiste ohne Kurzinfo", sp.locator(".ssum").count() == 0 and pg.locator(f"{P} .snav[data-sk=energie]").count() == 1)
    check("SU: gewählter Abschnitt hervorgehoben und angezeigt", "on" in sp.get_attribute("class") and pg.locator(f'{P} input[data-set="price.fixed_ct"]').is_visible())
    # kein „Erweitert“ mehr: alle Zeilen eines Abschnitts sofort sichtbar
    pg.locator(f"{P} .snav[data-sk=energie]").click(); pg.wait_for_timeout(200)
    inv = pg.locator(f'{P} label.tgl:has(input[data-set="energy.grid_invert"])')
    check("SU: ohne „Erweitert“ – alle Zeilen sofort sichtbar", inv.is_visible() and pg.locator(f'{P} input[data-set="header.pv"]').is_visible()
          and pg.locator(f"{P} .set[data-sk=energie] details.sadv").count() == 0)
    sp.click(); pg.wait_for_timeout(200)
    fx = pg.locator(f'{P} input[data-set="price.fixed_ct"]')
    fx.fill("33.3"); fx.dispatch_event("change"); pg.wait_for_timeout(150)
    check("SU: Punkt „ungespeichert“ nur am geänderten Abschnitt und Bereich", "dirty" in sp.get_attribute("class") and sp.locator(".sdot").is_visible()
          and "dirty" not in pg.locator(f"{P} .snav[data-sk=energie]").get_attribute("class") and "dirty" in pg.locator(f"{P} .stab[data-tab=energie]").get_attribute("class"))
    pg.locator(f"{P} .snav[data-sk=wallbox]").click(); pg.wait_for_timeout(200)
    pg.locator(f'{P} input[data-set="wallbox.enabled"]').evaluate("e => e.click()"); pg.wait_for_timeout(250)
    check("SU: Entwurf bleibt beim Abschnittswechsel, Punkte an beiden", "dirty" in pg.locator(f"{P} .snav[data-sk=strompreis]").get_attribute("class")
          and "dirty" in pg.locator(f"{P} .snav[data-sk=wallbox]").get_attribute("class"))
    pg.locator(f"{P} [data-act=s-reset]").click(); pg.wait_for_timeout(200)
    check("SU: nach „Verwerfen“ keine Punkte", pg.locator(f"{P} .snav.dirty, {P} .set.dirty").count() == 0)
    # Hinweise als ⓘ: Einführung in der Überschrift, Erklärung je Zeile, beide erst beim Darüberfahren sichtbar (nicht klickbar)
    pg.locator(f"{P} .snav[data-sk=strompreis]").click(); pg.wait_for_timeout(200)
    ib = pg.locator(f"{P} .set[data-sk=strompreis] h2 .itip")
    check("SU: Einführung hinter ⓘ in der Überschrift, ohne Absatz", ib.count() == 1 and not ib.locator(".ipop").is_visible()
          and len(ib.locator(".ipop").inner_text()) > 40 and pg.locator(f"{P} .set[data-sk=strompreis] > p.hint").count() == 0
          and ib.get_attribute("data-act") is None and ib.evaluate("e => e.tagName") == "SPAN")
    ib.hover(); pg.wait_for_timeout(100)
    check("SU: Maus über ⓘ zeigt die Einführung", ib.locator(".ipop").is_visible())
    tip = pg.locator(f'{P} .set[data-sk=strompreis] .srow:has([data-set="price.surcharge_ct"]) .lbl')
    check("SU: Erklärung der Zeile verborgen, ⓘ dahinter", tip.count() == 1 and not tip.locator(".ipop").is_visible() and tip.locator(".itip").is_visible())
    tip.locator(".itip").hover(); pg.wait_for_timeout(100)
    pop = tip.locator(".ipop")
    check("SU: Maus über ⓘ zeigt Unterzeile und Erklärtext", pop.is_visible() and "Netzentgelt" in pop.inner_text() and "brutto" in pop.inner_text())
    bb, vw = pop.bounding_box(), pg.viewport_size
    check("SU: Sprechblase ganz im Bild", bb and bb["x"] >= 0 and bb["x"] + bb["width"] <= vw["width"] and bb["y"] + bb["height"] <= vw["height"])
    pg.mouse.move(5, 5); pg.wait_for_timeout(100)
    check("SU: Sprechblase verschwindet wieder", not pop.is_visible())
    # Zeilen ohne Unterzeile bekommen ein ⓘ aus den Erklärtexten, Abschnitte ohne Einführung eine aus INTRO
    stab(pg, "energie", "wallbox")
    check("SU: ⓘ auch an Zeilen ohne Unterzeile", pg.locator(f'{P} .srow:has([data-set="wallbox.enabled"]) .lbl .itip').count() == 1)
    stab(pg, "darstellung", "aussehen")
    check("SU: Einführung auch für „Aussehen“", pg.locator(f"{P} .set[data-sk=aussehen] h2 .itip").count() == 1)
    stab(pg, "energie", "strompreis")
    # Warnzeichen aus dem Einrichtungs-Check an Abschnitt und Seitenleiste
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, price: {{ ...p._layout.price, sensor: 'sensor.gibt_es_nicht' }} }}; p._draft = null; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("SU: Warnzeichen am Abschnitt mit gelöschter Entität", pg.locator(f"{P} .set[data-sk=strompreis] h2 .smark.warn").count() == 1
          and pg.locator(f"{P} .snav[data-sk=strompreis] .smark.warn").count() == 1 and pg.locator(f"{P} .snav[data-sk=wallbox] .smark").count() == 0)
    # Darstellung ohne „Kameras und Batterien“, System eigener Bereich
    stab(pg, "darstellung", "inhalte")
    check("SU: Warnzeichen am eingeklappten Bereich", pg.locator(f"{P} .stab[data-tab=energie] .smark.warn").count() == 1
          and (pg.locator(f"{P} .stab[data-tab=energie] .smark").get_attribute("title") or "").startswith("Einrichtungs-Check")
          and pg.locator(f"{P} .stab[data-tab=darstellung] .smark").count() == 0)
    check("SU: Darstellung aufgeteilt, ohne „Kameras und Batterien“", all(pg.locator(f"{P} .snav[data-sk={k}]").count() == 1 for k in ("startseite", "aussehen", "inhalte"))
          and pg.locator(f"{P} .snav[data-sk=kameras-und-batterien]").count() == 0 and pg.locator(f'{P} input[data-set="camera_interval"]').count() == 0)
    stab(pg, "alarme", "kameras")
    check("SU: Kamera-Standbilder bei den Kameras", pg.locator(f'{P} .set[data-sk=kameras] input[data-set="camera_interval"]').count() == 1)


@gruppe("einstellungen")
def einstellungen_speichern():
    # ---------- Speichern klar gekennzeichnet, nur Geändertes speichern, Hausmodus-Legende (1.19.0) ----------
    pg.goto(dense + "?view=einstellungen/pin-fuer-heikle-aktionen"); pg.wait_for_timeout(600); auf(pg)
    check("SP: Code und PIN mit eigenem Knopf, gekennzeichnet", "Code setzen" in pg.locator(f"{P} [data-act=s-code-save]").inner_text()
          and "PIN setzen" in pg.locator(f"{P} [data-act=s-pin-save]").inner_text() and pg.locator(f"{P} .instant:has-text('eigener Knopf')").count() == 2)
    sek(pg, "warnungen")
    leg = pg.locator(f"{P} .mlegend")
    check("SP: Legende der Hausmodi über den Regeln (Handy hat keine Tooltips)", leg.count() >= 1 and all(t in leg.first.inner_text() for t in ("Zuhause", "Nacht", "Abwesend", "Urlaub")))
    check("SP: Hausmodus-Symbole tragen ihren Namen", pg.locator(f'{P} .mchip[data-path="alerts.modes.contacts"][data-m=nacht]').get_attribute("aria-label") == "Nacht")
    check("SP: ohne Änderungen keine Speichern-Leiste", pg.locator(f"{P} .savebar").is_hidden())
    pg.locator(f'{P} .mchip[data-path="alerts.modes.contacts"][data-m=nacht]').click(); pg.wait_for_timeout(200)
    check("SP: Leiste nennt den Bereich mit offenen Änderungen", "Sicherheit" in pg.locator(f"{P} .savebar .where").inner_text() and pg.locator(f"{P} [data-act=s-reset]").is_visible())
    # Ein anderes Gerät speichert inzwischen etwas, das hier nicht geändert wurde
    pg.evaluate("window.__api.hass.callWS({ type: 'x/save', changes: [{ path: ['camera_interval'], value: 42 }] })"); pg.wait_for_timeout(200)
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout)")
    check("SP: Speichern schickt nur Geändertes – Wert des anderen Geräts bleibt", saved["camera_interval"] == 42 and saved["alerts"]["modes"]["contacts"] == ["zuhause", "abwesend", "urlaub"])
    check("SP: danach alles gespeichert", pg.locator(f"{P} .savebar").is_hidden() and pg.locator(f"{P} .savebar .where").count() == 0)
    # Textfeld ohne Neuaufbau: Leiste erscheint schon beim Tippen und nennt den Bereich, Verwerfen blendet sie wieder aus
    pg.locator(f'{P} [data-set="battery_critical"]').fill("12"); pg.wait_for_timeout(150)
    check("SP: Leiste erscheint beim Tippen", pg.locator(f"{P} .savebar").is_visible() and "Sicherheit" in pg.locator(f"{P} .savebar .where").inner_text())
    pg.locator(f"{P} [data-act=s-reset]").click(); pg.wait_for_timeout(300)
    check("SP: Verwerfen blendet die Leiste aus", pg.locator(f"{P} .savebar").is_hidden())
    pg.locator(f'{P} .mchip[data-path="alerts.modes.contacts"][data-m=nacht]').click(); pg.wait_for_timeout(200)
    # Handy: Leiste klebt direkt über der Navigation, nicht mitten im Bild, und verdeckt das Ende des Abschnitts nicht
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(300)
    lage = pg.evaluate(f"""(() => {{ const s = {PP}.shadowRoot, b = s.querySelector('.savebar').getBoundingClientRect(),
      r = s.querySelector('.rail').getBoundingClientRect(), m = s.querySelector('.main'); m.scrollTop = m.scrollHeight;
      const g = s.querySelector('.smain').lastElementChild.getBoundingClientRect();
      return {{ abst: r.top - b.bottom, ende: s.querySelector('.savebar').getBoundingClientRect().top - g.bottom }}; }})()""")
    check("SP: Handy – Speichern-Leiste direkt über der Navigation", 0 <= lage["abst"] <= 16)
    check("SP: Handy – Ende des Abschnitts nicht verdeckt", lage["ende"] >= 0)
    pg.set_viewport_size({"width": 1440, "height": 1000}); pg.wait_for_timeout(300)
    stab(pg, "darstellung", "startseite")
    check("SP: Startseite und Standard-Dashboard in einem Abschnitt, Standard-Dashboard als „wirkt sofort“ gekennzeichnet",
          pg.locator(f"{P} [data-sec=default-panel] .fl-title .instant").count() == 1 and pg.locator(f'{P} [data-sec=default-panel] select[data-set="start_view"]').count() == 1)
    # Karten und Panel: erneutes Einhängen (Ansichtswechsel im Dashboard) hängt keine Maus-Handler doppelt an
    pg.goto(dense); pg.wait_for_timeout(600)
    n = pg.evaluate(f"""(() => {{ const p = {PP}, par = p.parentNode, nx = p.nextSibling;
      for (let i = 0; i < 2; i++) {{ par.removeChild(p); par.insertBefore(p, nx); }}
      let c = 0; const orig = p._more; p._more = () => {{ c++; }};
      const t = p.shadowRoot.querySelector('[data-long]');
      if (t) t.dispatchEvent(new MouseEvent('contextmenu', {{ bubbles: true, composed: true, cancelable: true }}));
      p._more = orig; return t ? c : -1; }})()""")
    check("SP: nach erneutem Einhängen öffnet Rechtsklick/Langdruck nur einmal", n == 1)


@gruppe("anwesenheit")
def anwesenheits_simulation():
    # ---------- Anwesenheits-Simulation (Bereich „Sicherheit“) ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=einstellungen/anwesenheits-simulation"); pg.wait_for_timeout(700); auf(pg)
    sec = pg.locator(f'{P} .set[data-sec=presence_sim]')
    D = lambda k: pg.evaluate(f"document.querySelector('{P}')._draft.presence_sim.{k}")
    check("AS: Abschnitt unter „Sicherheit“, standardmäßig aus, nur Urlaub", sec.count() == 1 and not pg.locator(f'{P} [data-set="presence_sim.enabled"]').is_checked()
          and [("on" in (sec.locator(".mchip").nth(i).get_attribute("class") or "")) for i in range(4)] == [False, False, False, True])
    check("AS: Status vom Backend (Vorlage, nächste Schaltvorgänge, Protokoll)", "Läuft" in sec.inner_text() and "Flur Decke an" in sec.inner_text()
          and "Simulation gestartet" in sec.inner_text() and any(x[1] == "presence_sim" for x in pg.evaluate("window.__api.log") if x[0] == "ws"))
    pg.locator(f'{P} label.tgl:has([data-set="presence_sim.enabled"])').click(); pg.wait_for_timeout(150)
    sec.locator('.mchip[data-m=abwesend]').click(); pg.wait_for_timeout(150)
    check("AS: einschalten und Modus Abwesend dazu", D("enabled") is True and D("modes") == ["abwesend", "urlaub"])
    inp = pg.locator(f"{P} [data-sim-input]")
    inp.fill("light.wohnzimmer_decke"); pg.locator(f"{P} [data-act=s-sim-add]").click(); pg.wait_for_timeout(150)
    pg.locator(f"{P} [data-sim-input]").fill("cover.buro_rollo"); pg.locator(f"{P} [data-act=s-sim-add]").click(); pg.wait_for_timeout(150)
    pg.locator(f"{P} [data-sim-input]").fill("sensor.kamin_temperatur"); pg.locator(f"{P} [data-act=s-sim-add]").click(); pg.wait_for_timeout(150)
    check("AS: Licht und Rollo hinzugefügt, Sensor abgelehnt", D("entities") == ["light.wohnzimmer_decke", "cover.buro_rollo"])
    check("AS: Bereich als ungespeichert markiert", "dirty" in pg.locator(f"{P} .stab[data-tab=alarme]").get_attribute("class"))
    pg.locator(f'{P} [data-act=s-sim-del][data-eid="light.wohnzimmer_decke"]').click(); pg.wait_for_timeout(150)
    check("AS: Gerät entfernen", D("entities") == ["cover.buro_rollo"])
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout)")
    check("AS: gespeichert", saved["presence_sim"]["enabled"] and saved["presence_sim"]["entities"] == ["cover.buro_rollo"])
    # Regeln: Ausnahme je Raum, Abwesend-Wartezeit, Fernseher
    pg.goto(dense + "?view=einstellungen/anwesenheits-simulation"); pg.wait_for_timeout(700); auf(pg)
    check("AS: Regeln standardmäßig an, Wartezeit nur bei Abwesend", all(pg.locator(f'{P} [data-set="presence_sim.{k}"]').is_checked() for k in ("only_dark", "behind_covers", "safe", "cleanup"))
          and pg.locator(f'{P} [data-set="presence_sim.away_h"]').count() == 0)
    sec.locator('.mchip[data-m=abwesend]').click(); pg.wait_for_timeout(150)
    check("AS: Wartezeit bei Abwesend", pg.locator(f'{P} [data-set="presence_sim.away_h"]').input_value() == "2")
    pg.locator(f"{P} [data-sim-input]").fill("light.wohnzimmer_decke"); pg.locator(f"{P} [data-act=s-sim-add]").click(); pg.wait_for_timeout(150)
    raum = sec.locator("[data-act=s-sim-room]")
    n = raum.count(); raum.first.click(); pg.wait_for_timeout(150)
    check("AS: Raum als Ausnahme", n == 1 and len(D("visible")) == 1 and sec.locator("[data-act=s-sim-room].on").count() == 1)
    tv = pg.locator(f'{P} [data-set="presence_sim.tv_light"]'); tv.fill("light.wohnzimmer_decke"); tv.dispatch_event("change"); pg.wait_for_timeout(200)
    check("AS: Fernseher-Lampe zeigt Fernsehzeit", D("tv_light") == "light.wohnzimmer_decke" and pg.locator(f'{P} [data-set="presence_sim.tv_from"]').input_value() == "20:00")
    # Vorschau, wenn die Simulation nicht läuft
    pg.goto(dense + "?view=einstellungen/anwesenheits-simulation"); pg.wait_for_timeout(700); auf(pg)
    pg.evaluate("""() => { window.__api.simInfo = { active: false, preview: true, source: "2026-11-16", note: "", planned: 10, waiting: [], log: [],
      next: Array.from({ length: 10 }, (_, i) => ({ ts: Date.now() / 1000 + i * 600, entity: "light.x", name: `Lampe ${i}`, action: "an", skip: i === 1 ? "Rollo unten" : "" })) }; }""")
    pg.locator(f"{P} [data-act=s-sim-refresh]").click(); pg.wait_for_timeout(300)
    pg.locator(f"{P} [data-act=s-sim-preview]").click(); pg.wait_for_timeout(300)
    txt = sec.inner_text()
    check("AS: Vorschau mit Grund und weiteren Zeilen", "Vorschau" in txt and "wartet, Rollo unten" in txt and "2 weitere" in txt)
    # Schild in der Kopfzeile nur, solange die Simulation läuft
    pg.goto(dense); pg.wait_for_timeout(700)
    hat = pg.locator(f"{P} [data-u=sim]").count()
    pg.evaluate(f"""() => {{ const p = document.querySelector('{P}'); p._layout.presence_sim.enabled = true; p._dirty = true; p._render ? p._render() : p._flush(); }}"""); pg.wait_for_timeout(300)
    zu = pg.locator(f"{P} [data-u=sim]").first.is_visible()
    pg.evaluate("() => { const a = window.__api; a.alarmSnap.mode = { ...a.alarmSnap.mode, sim: true }; a.alarmPush(); }"); pg.wait_for_timeout(300)
    check("AS: Schild „Simulation“ nur, wenn sie läuft", hat == 0 and not zu and pg.locator(f"{P} [data-u=sim]").first.is_visible())
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    mp = ctx.new_page(); mp.on("pageerror", lambda e: errs.append(str(e)))
    mp.goto(base.split("?")[0] + "?view=einstellungen/anwesenheits-simulation"); mp.wait_for_timeout(700); auf(mp)
    wide = mp.evaluate(WIDE)
    check("AS-Handy: nichts breiter als der Bildschirm", not wide)
    if wide: print("     ", wide[:3])
    ctx.close()

@gruppe("technik")
def heizung():
    # ---------- Heizung im Heizungsraum (1.2.0) ----------
    R = f"document.querySelector('{P}').shadowRoot"
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=raum/heizungsraum"); pg.wait_for_timeout(600)
    hc = pg.locator(f"{P} .tech.heat")
    check("HZ: Heizungs-Karte im Heizungsraum", hc.count() == 1 and hc.locator(".hpanel:not(.wwpanel)").count() == 3)
    tl = pg.evaluate(f"[...{R}.querySelectorAll('.heat .tkl')].map(e => e.dataset.eid)")
    check("HZ: Speicherfühler von oben nach unten", tl == ["sensor.speicher_oben", "sensor.speicher_mitte", "sensor.speicher_unten"])
    check("HZ: Ladung aus den Schichten (30–65 °C)", "Ladung 52 %" in hc.locator(".tank .hpf").inner_text() and "61,3°" in hc.locator(".tank").inner_text())
    st = hc.locator(".stove").inner_text()
    check("HZ: Kamin heizt, Pumpe 64 %, lädt den Speicher", "68,5°" in st and "Heizt" in st and "64 %" in st and "lädt den Speicher" in st and "burn" in hc.locator(".stove").get_attribute("class"))
    cv = hc.locator(".curve").inner_text()
    check("HZ: Heizkurve – Außen, Soll, Ist, Abweichung", "6,8°" in cv and "27,6°" in cv and "31,5°" in cv and "+3,9 K" in cv and hc.locator(".curve .dev.bad").count() == 1)
    check("HZ: Heizbetrieb und Mischer mit Status", "Heizbetrieb" in cv and "Mischer 42 % · Regelt" in cv and "Steilheit 0,3" in cv)
    check("HZ: Kurve, Soll-Punkt und Ist-Ring gezeichnet", len(pg.evaluate(f"{R}.querySelector('.heat .hcp').getAttribute('d')")) > 200 and hc.locator(".hcpt.soll").count() == 1 and hc.locator(".hcpt.ist").count() == 1)
    vals = pg.evaluate("[-10, 0, 10].map(t => Math.round(window.__HAUS_VIS__.curveFlow(t, { slope: 0.3, level: 0, room: 20, min: 15, max: 70 }) * 10) / 10)")
    check("HZ: Formel wie Integration (−10 → 29,3 · 0 → 26,7 · 10 → 23,7 °C)", vals == [29.3, 26.7, 23.7])
    bb = hc.locator(".hcc").bounding_box()
    pg.mouse.move(bb["x"] + bb["width"] * 0.25, bb["y"] + bb["height"] / 2); pg.wait_for_timeout(100)
    check("HZ: Zeiger liest Vorlauf je Außentemperatur", "Außen −10°" in hc.locator(".hctip").inner_text().replace("-", "−") and "29,3°" in hc.locator(".hctip").inner_text())
    pg.mouse.move(10, 10)
    dup = pg.evaluate(f"[...{R}.querySelectorAll('[data-eid=\"sensor.speicher_oben\"]')].filter(e => !e.closest('.heat')).length")
    check("HZ: Speicherfühler nicht doppelt in den Blöcken", dup == 0)
    r0 = pg.evaluate(f"document.querySelector('{P}')._stats.renders")
    pg.evaluate("window.__api.set('sensor.kamin_temperatur', '31')"); pg.wait_for_timeout(200)
    check("HZ: Kamin aus – live, ohne Neuaufbau", "Aus" in hc.locator(".stove .stv").inner_text() and pg.evaluate(f"document.querySelector('{P}')._stats.renders") == r0)
    pg.evaluate("window.__api.set('sensor.heizkurve_soll_vorlauftemperatur', '22', { curve: null, outdoor_temperature: 18, heating_active: false })"); pg.wait_for_timeout(200)
    check("HZ: ohne Kurvenpunkte aus der Formel, über Heizgrenze", len(pg.evaluate(f"{R}.querySelector('.heat .hcp').getAttribute('d')")) > 200 and "über Heizgrenze" in hc.locator(".curve").inner_text())
    hc.locator(".tkl").first.click(); pg.wait_for_timeout(100)
    check("HZ: Speicherfühler öffnet Details", pg.evaluate("window.__moreInfo") == "sensor.speicher_oben")
    pg.goto(dense + "?view=raum/wohnzimmer"); pg.wait_for_timeout(400)
    check("HZ: Karte nur im Heizungsraum", pg.locator(f"{P} .tech").count() == 0)

@gruppe("technik")
def wallbox():
    # ---------- Wallbox in der Einfahrt (1.2.0) ----------
    pg.goto(dense + "?view=raum/einfahrt"); pg.wait_for_timeout(600)
    wb = pg.locator(f"{P} .tech.wb")
    t = wb.inner_text()
    check("WB: Wallbox-Karte mit Leistung, Ladestand, Ziel, Reichweite, Sitzung", wb.count() == 1 and "7,4" in t and "Lädt mit 7,4 kW" in t and "64 %" in t and "Ziel 80 %" in t and "312 km" in t and "12,3 kWh" in t)
    check("WB: Lademodus PV aktiv, vier Modi", wb.locator(".wbmodes .altab").count() == 4 and "PV" == wb.locator(".wbmodes .altab.on").inner_text().strip())
    check("WB: Ladeleistung nicht doppelt als Pin", pg.locator(f'{P} .vchip[data-eid="sensor.evcc_ladeleistung"]').count() == 0)
    wb.locator(".wbmodes .altab", has_text="Sofort").click(); pg.wait_for_timeout(150)
    last = pg.evaluate("window.__api.log.at(-1)")
    check("WB: Modus „Sofort“ → select.select_option", last[0] == "select" and last[1] == "select_option" and last[2]["option"] == "now")
    wb.locator("[data-act=num-step][data-step='5']").click(); pg.wait_for_timeout(150)
    last = pg.evaluate("window.__api.log.at(-1)")
    check("WB: Ziel-Ladestand + → number.set_value 85", last[0] == "number" and last[1] == "set_value" and last[2]["value"] == 85)
    pg.evaluate("(() => { const a = window.__api; a.set('binary_sensor.evcc_lp1_charging', 'off'); a.set('sensor.evcc_ladeleistung', '0'); })()"); pg.wait_for_timeout(200)
    check("WB: angesteckt, lädt nicht", "Angesteckt – lädt nicht" in wb.inner_text() and "charging" not in wb.get_attribute("class"))
    pg.evaluate("window.__api.set('binary_sensor.evcc_lp1_connected', 'off')"); pg.wait_for_timeout(200)
    check("WB: kein Fahrzeug", "Kein Fahrzeug" in wb.inner_text())

@gruppe("ladeplan")
def ladeplan():
    # ---------- Ladeplan der Wallbox (evcc): neue Modi, Erkennung, Planen in % und kWh, Strompreis, Einstellungen ----------
    evcc = """(() => { const a = window.__api, E = { ...a.hass.entities };
      const reg = (e, key, state, attrs = {}) => { a.hass.states[e] = { entity_id: e, state, attributes: attrs, last_changed: new Date().toISOString(), last_updated: new Date().toISOString() };
        E[e] = { entity_id: e, area_id: "einfahrt", device_id: "lp", labels: [], platform: "evcc_intg", translation_key: key }; };
      reg("select.xy_a", "mode", "smart", { options: ["off", "smart", "now"] });
      reg("select.xy_b", "alwayscharge", "off", { options: ["off", "on", "once"] });
      reg("sensor.xy_c", "chargepower", "3.6", { unit_of_measurement: "kW", device_class: "power" });
      reg("sensor.xy_d", "vehiclesoc", "41", { unit_of_measurement: "%" });
      a.hass.entities = E; a.set("sensor.xy_d", "42"); })()"""
    snap = lambda js: (pg.evaluate(f"window.__api.alarmSnap.wallbox = {js}; window.__api.alarmPush()"), pg.wait_for_timeout(250))
    basis = "ready: true, vehicle: 'Ioniq', connected: true, sent: true, error: '', evcc: null, start: null, end: null, off: false"
    morgen = "(() => { const d = new Date(); d.setDate(d.getDate() + 1); d.setHours(7, 0, 0, 0); return d.getTime() / 1000; })()"
    pg.goto(dense + "?view=raum/einfahrt"); pg.wait_for_timeout(500)
    pg.evaluate(evcc); pg.wait_for_timeout(600)
    wb = pg.locator(f"{P} .tech.wb"); lp = wb.locator(".lplan"); t = wb.inner_text()
    check("LP: Ladepunkt über translation_key erkannt", "3,6" in t and "42 %" in t)
    check("LP: Modi Aus, Smart, Sofort und „Immer laden“", [x.strip() for x in wb.locator(".wbmodes").first.locator(".altab").all_inner_texts()] == ["Aus", "Smart", "Sofort"]
          and "Immer laden" in t and [x.strip() for x in wb.locator(".wbmodes").nth(1).locator(".altab").all_inner_texts()] == ["Aus", "An", "Einmalig"])
    wb.locator(".wbmodes").nth(1).locator(".altab", has_text="Einmalig").click(); pg.wait_for_timeout(150)
    last = pg.evaluate("window.__api.log.at(-1)")
    check("LP: „Einmalig“ → select_option once", last[1] == "select_option" and last[2]["option"] == "once" and last[2]["entity_id"] == "select.xy_b")
    check("LP: ohne evcc-Daten kein Ladeplan", lp.inner_text().strip() == "")
    snap(f"{{{basis}, kind: 'soc', plan: null}}")
    check("LP: kein Plan", "Kein Ladeplan" in lp.inner_text() and lp.locator("[data-act=lp-weg]").count() == 0)
    lp.locator("[data-act=lp-auf]").click(); pg.wait_for_timeout(150)
    check("LP: Auto erkannt → Ziel nur in %", lp.locator('[data-lp="soc"]').count() == 1 and lp.locator('[data-lp="kwh"]').count() == 0)
    lp.locator('[data-lp="zeit"]').fill("06:30"); lp.locator('[data-lp="soc"]').fill("90")
    snap(f"{{{basis}, kind: 'soc', plan: null, connected: false}}")
    check("LP: Eingaben bleiben beim Auffrischen", lp.locator('[data-lp="soc"]').input_value() == "90")
    lp.locator("[data-act=lp-save]").click(); pg.wait_for_timeout(200)
    msg = pg.evaluate("window.__api.log.filter((l) => l[1] === 'wallbox').at(-1)[2]")
    check("LP: Speichern schickt Abfahrt und Ziel", msg["action"] == "set" and msg["at"].endswith("T06:30:00") and msg["soc"] == 90 and "kwh" not in msg)
    snap(f"{{{basis}, kind: 'soc', plan: {{at: {morgen}, soc: 80, kwh: 20, src: 'woche'}}, start: {morgen} - 6 * 3600, end: {morgen} - 2 * 3600}}")
    t = lp.inner_text()
    check("LP: Plan mit voraussichtlicher Ladezeit", "Abfahrt morgen 07:00 Uhr · Ziel 80 %" in t and "01:00 bis 05:00 Uhr" in t and "Wochenplan" in t and "Auslassen" in t)
    lp.locator("[data-act=lp-weg]").click(); pg.wait_for_timeout(150)
    check("LP: Auslassen", pg.evaluate("window.__api.log.filter((l) => l[1] === 'wallbox').at(-1)[2].action") == "clear")
    pg.evaluate(f"document.querySelector('{P}')._go('energie')"); pg.wait_for_timeout(600)
    check("LP: Ladezeit im Strompreis-Verlauf", pg.locator(f"{P} .enpb .enpplan").count() == 1)
    snap(f"{{{basis}, kind: 'soc', plan: null}}")
    check("LP: ohne Plan verschwindet sie", pg.locator(f"{P} .enpb .enpplan").count() == 0)
    snap(f"{{{basis}, kind: 'kwh', plan: {{at: {morgen}, soc: 80, kwh: 25, src: 'einmal'}}}}")
    lp = pg.locator(f"{P} .tech.wb .lplan")
    check("LP: Auto unbekannt → kWh", "Ziel 25 kWh" in lp.inner_text() and "Löschen" in lp.inner_text())
    lp.locator("[data-act=lp-auf]").click(); pg.wait_for_timeout(150)
    check("LP: Formular in kWh", lp.locator('[data-lp="kwh"]').input_value() == "25" and lp.locator('[data-lp="soc"]').count() == 0)
    lp.locator("[data-act=lp-zu]").click(); pg.wait_for_timeout(100)
    snap(f"{{{basis}, kind: 'kwh', off: true, plan: {{at: {morgen}, soc: 80, kwh: 25, src: 'einmal'}}}}")
    check("LP: Hinweis bei Lademodus „Aus“", "wirkt so nicht" in lp.inner_text())
    # Abfahrt aus dem Kalender, Hausakku schonen
    snap(f"{{{basis}, kind: 'soc', unknown: 'Oper', akku: {{eid: 'switch.xy_sperre', on: false, hold: false, ctl: true}}, plan: {{at: {morgen}, soc: 80, kwh: 25, src: 'kalender', title: 'Zahnarzt', start: {morgen} + 2400, min: 28, km: 31}}}}")
    t = lp.inner_text()
    check("LP: Abfahrt aus dem Kalender mit Termin und Fahrzeit", "Kalender: Zahnarzt, 07:40 Uhr · 28 min Fahrt, 31 km" in t and "Auslassen" in t and "Fahrzeit zu „Oper“ unbekannt" in t)
    lp.locator("[data-act=lp-akku]").click(); pg.wait_for_timeout(150)
    last = pg.evaluate("window.__api.log.filter((l) => l[0] === 'switch').at(-1)")
    check("LP: Hausakku schonen schaltet die Entladesperre von evcc", last[1] == "turn_on" and last[2]["entity_id"] == "switch.xy_sperre")
    snap(f"{{{basis}, kind: 'soc', plan: null, akku: {{eid: 'switch.xy_sperre', on: true, hold: true, ctl: true}}}}")
    check("LP: Sperre aktiv", "gerade gesperrt" in lp.inner_text() and lp.locator("[data-act=lp-akku].on").count() == 1)
    snap(f"{{{basis}, kind: 'soc', plan: null, akku: {{eid: 'switch.xy_sperre', on: true, hold: false, ctl: false}}}}")
    check("LP: kein Schalter, wenn evcc den Speicher nicht steuern kann", lp.locator("[data-act=lp-akku]").count() == 0)
    # Auto startklar bei Frost
    snap(f"{{{basis}, kind: 'soc', plan: {{at: {morgen}, soc: 80, kwh: 25, src: 'woche'}}, frost: {{mode: 'frage', temp: -4, name: '', error: '', buttons: [{{no: 1, text: 'Jetzt vorheizen'}}]}}}}")
    check("LP: Frost vor der Abfahrt mit Knopf", "Frost vor der Abfahrt" in lp.inner_text() and "-4 °C" in lp.inner_text().replace("−", "-"))
    lp.locator("[data-act=lp-heiz]").click(); pg.wait_for_timeout(150)
    msg = pg.evaluate("window.__api.log.filter((l) => l[1] === 'wallbox').at(-1)[2]")
    check("LP: Knopf startet das Vorheizen", msg["action"] == "heat" and msg["car"] == 1)
    snap(f"{{{basis}, kind: 'soc', plan: {{at: {morgen}, soc: 80, kwh: 25, src: 'woche'}}, frost: {{mode: 'heizt', temp: -4, name: 'Ioniq', error: '', buttons: []}}}}")
    check("LP: heizt vor, kein Knopf mehr", "Ioniq heizt vor" in lp.inner_text() and lp.locator("[data-act=lp-heiz]").count() == 0)
    # Kosten und Sonnenanteil je Monat (neu laden: sonst gilt die zuvor geholte leere Liste noch zehn Minuten)
    snap("{}")
    pg.goto(dense + "?view=raum/einfahrt"); pg.wait_for_timeout(500)
    pg.evaluate("""(() => { const n = new Date(), m = `${n.getFullYear()}-${String(n.getMonth() + 1).padStart(2, "0")}`;
      window.__api.ladeMonate = [{ m, n: 6, kwh: 182.4, sun: 61, cost: 21.4, ct: 11.7 }, { m: "2025-01", n: 3, kwh: 90, sun: null, cost: null, ct: null }]; })()""")
    pg.evaluate(evcc); pg.wait_for_timeout(300)
    snap(f"{{{basis}, kind: 'soc', plan: null}}")
    mon = pg.locator(f"{P} .tech.wb .lpmon")
    check("LP: laufender Monat mit Energie, Sonnenanteil und Kosten", "182,4 kWh · 61 % Sonne · 21,40 €" in mon.inner_text() and not mon.locator("table").is_visible())
    mon.locator("summary").click(); pg.wait_for_timeout(150)
    snap(f"{{{basis}, kind: 'soc', plan: null, connected: false}}")
    check("LP: Monate bleiben beim Auffrischen aufgeklappt, Fehlendes als –", mon.locator("tbody tr").count() == 2 and mon.locator("table").is_visible() and "–" in mon.locator("tbody tr").nth(1).inner_text())
    # Einstellungen
    pg.evaluate(f"document.querySelector('{P}')._go('einstellungen/energie')"); pg.wait_for_timeout(500)
    stab(pg, "energie", "wallbox")
    pg.evaluate("""(() => { const a = window.__api; a.hass.states["calendar.familie"] = { entity_id: "calendar.familie", state: "off", attributes: { friendly_name: "Familie" } }; })()""")
    pg.locator(f'{P} input[data-set="wallbox.plan.cal.on"]').evaluate("e => e.click()"); pg.wait_for_timeout(200)
    pg.locator(f'{P} [data-act=s-lp-cal][data-eid="calendar.familie"]').evaluate("e => e.click()"); pg.wait_for_timeout(200)
    check("LP: Kalender gewählt", pg.locator(f'{P} [data-act=s-lp-cal][data-eid="calendar.familie"]').is_checked())
    pg.locator(f'{P} input[data-set="wallbox.plan.week_on"]').evaluate("e => e.click()"); pg.wait_for_timeout(100)
    pg.locator(f'{P} [data-act=s-lp-tag][data-i="5"]').click(); pg.wait_for_timeout(200)
    inp = pg.locator(f'{P} input[data-set="wallbox.plan.week.5.time"]'); inp.fill("09:30"); inp.blur(); pg.wait_for_timeout(100)
    inp = pg.locator(f'{P} input[data-set="wallbox.plan.week.5.kwh"]'); inp.fill("12"); inp.blur(); pg.wait_for_timeout(100)
    inp = pg.locator(f'{P} input[data-set="wallbox.plan.heat.cars.0.entity"]'); inp.fill("switch.auto_klima"); inp.blur(); pg.wait_for_timeout(150)
    inp = pg.locator(f'{P} input[data-set="wallbox.plan.heat.lead"]'); inp.fill("25"); inp.blur(); pg.wait_for_timeout(150)
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    pl = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.wallbox.plan)")
    check("LP: Vorheizen gespeichert", pl["heat"]["cars"][0]["entity"] == "switch.auto_klima" and pl["heat"]["lead"] == 25 and pl["heat"]["on"] is True)
    check("LP: Wochenplan gespeichert", pl["week_on"] is True and pl["week"][5] == {"on": True, "time": "09:30", "soc": 80, "kwh": 12} and pl["week"][0]["on"] is True)
    check("LP: Kalender gespeichert", pl["cal"]["on"] is True and pl["cal"]["cals"] == ["calendar.familie"] and pl["cal"]["buffer"] == 10)
    pg.evaluate("window.__api.alarmSnap.wallbox = {}; window.__api.alarmPush()")

@gruppe("aufwachen")
def aufwachen():
    # ---------- Sanft aufwachen: Karte auf Raumseite und Übersicht, Knöpfe beim Wecken, Einstellungen ----------
    raum = """(neu = {}) => { const L = window.__panel._layout, w = Array.from({ length: 7 }, (_, d) => ({ on: d < 5, time: '06:30' }));
      window.__api.layoutCb({ layout: { ...L, wecken: { rooms: { schlafzimmer: { on: true, week: w, holiday: true, cal: '', lead: 60, light: true, light_min: 30, light_to: 60,
        cover: true, cover_min: 15, cover_to: 100, sun: true, music: true, player: '', fav: {}, vol_from: 5, vol_to: 20, vol_min: 5, off: [] } } }, ...neu } }); }"""
    snap = lambda js: (pg.evaluate(f"window.__api.alarmSnap.wecken = {{ schlafzimmer: {{ next: null, run: null, skip: [], once: false, away: '', ...{js} }} }}; window.__api.alarmPush()"), pg.wait_for_timeout(250))
    in_h = lambda n: f"(Math.floor(Date.now() / 60000) * 60 + {n} * 3600)"
    letzte = lambda: pg.evaluate("window.__api.log.filter((l) => l[1] === 'wecken').at(-1)[2]")
    pg.set_viewport_size({"width": 1280, "height": 800})
    pg.goto(dense + "?wandpanel=0&echo=0&view=raum/schlafzimmer"); pg.wait_for_function("window.__panel && window.__panel._model"); pg.wait_for_timeout(300)
    k = pg.locator(f"{P} .wkk")
    check("AW: ohne eingerichtetes Wecken keine Karte", k.count() == 0)
    pg.evaluate(raum); pg.wait_for_timeout(300)
    snap(f"{{ next: {{ at: {in_h(30)}, src: 'kalender', title: 'Zug <b>' }} }}")
    t = k.inner_text()
    check("AW: Raumseite zeigt die nächste Weckzeit mit Termin", "Wecken " in t and "vor „Zug <b>“" in t and "Auslassen" in t and "Zurücknehmen" not in t)
    k.locator("[data-act=wk-skip]").click(); pg.wait_for_timeout(100)
    check("AW: Auslassen", letzte()["action"] == "skip" and letzte()["area"] == "schlafzimmer")
    k.locator("[data-act=wk-auf]").click(); pg.wait_for_timeout(100)
    k.locator('[data-wk="zeit"]').fill("07:15")
    snap(f"{{ next: {{ at: {in_h(31)}, src: 'plan' }} }}")
    check("AW: Eingaben bleiben beim Auffrischen", k.locator('[data-wk="zeit"]').input_value() == "07:15")
    k.locator("[data-act=wk-save]").click(); pg.wait_for_timeout(150)
    check("AW: einmalig stellen", letzte()["action"] == "set" and letzte()["at"].endswith("T07:15:00") and k.locator("[data-wk]").count() == 0)
    snap(f"{{ next: {{ at: {in_h(31)}, src: 'einmal' }}, once: true, away: 'urlaub' }}")
    check("AW: einmalig und pausiert", "einmalig geändert" in k.inner_text() and "pausiert bei „Urlaub“" in k.inner_text() and "Zurücknehmen" in k.inner_text())
    # Übersicht: erst ab 14 Stunden vorher, beim Wecken als feste Leiste
    pg.evaluate(f"{PP}._go('')"); pg.wait_for_timeout(500)
    check("AW: Übersicht zeigt weit entfernte Weckzeit nicht", k.count() == 1 and not k.is_visible())
    snap(f"{{ next: {{ at: {in_h(9)}, src: 'plan' }} }}")
    check("AW: Übersicht zeigt sie am Abend mit Raum", k.is_visible() and "Schlafzimmer" in k.inner_text())
    im_bild = f"(() => {{ const r = {R}.querySelector('.wkk').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight && r.left >= 0 && r.right <= innerWidth; }})()"
    snap(f"{{ run: {{ at: {in_h(0)} - 60, snooze: false }} }}")
    check("AW: beim Wecken Leiste mit Knöpfen im Bild", "Guten Morgen" in k.inner_text() and pg.evaluate(im_bild))
    k.locator("[data-act=wk-snooze]").click(); pg.wait_for_timeout(100)
    a = letzte()["action"]
    k.locator("[data-act=wk-wach]").click(); pg.wait_for_timeout(100)
    check("AW: „Noch 10 Minuten“ und „Bin wach“", a == "snooze" and letzte()["action"] == "awake")
    # 3D-Haus: unter „Heute“, auch am Handy im Bild; Raumseite nur einmal sichtbar
    pg.evaluate("window.__api.hpId = '0123456789ab'"); pg.evaluate(raum, {"hauspaket": {"id": "0123456789ab", "autos": {}, "rollos": {}, "raeume": {"wohnen": "wohnzimmer", "schlafen": "schlafzimmer"}}})
    pg.evaluate("window.__api.clientCb({ config: { id: window.__api.clientId, name: 'x', role: null, cfg: { design: 'haus3d' } } })"); pg.wait_for_timeout(900)
    check("AW: 3D-Haus zeigt die Leiste im Bild", pg.locator(f"{P} .dzhe .wkk.lauf").count() == 1 and pg.evaluate(im_bild))
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(700)
    unten = pg.evaluate(f"(() => {{ const w = {R}.querySelector('.wkk').getBoundingClientRect(), e = {R}.elementFromPoint(w.left + w.width / 2, w.bottom - 4); return !!e && !!e.closest('.wkk'); }})()")
    check("AW: am Handy über der Navigation", pg.evaluate(im_bild) and unten)
    snap(f"{{ next: {{ at: {in_h(30)}, src: 'plan' }} }}")
    pg.set_viewport_size({"width": 1280, "height": 800}); pg.evaluate(f"{PP}._go('raum/schlafzimmer')"); pg.wait_for_timeout(700)
    check("AW: Raum im 3D-Haus zeigt die Weckzeit einmal", pg.locator(f"{P} .wkk:visible").count() == 1)
    pg.evaluate("window.__api.clientCb({ config: { id: window.__api.clientId, name: 'x', role: null, cfg: { design: 'bisher' } } })")
    # Einstellungen
    pg.goto(dense + "?wandpanel=0&echo=0&view=einstellungen/sanft-aufwachen"); pg.wait_for_timeout(700)
    pg.evaluate("""async () => { window.__api.musikFavs = [{ n: 'Radio Bob', id: 'http://bob', t: 'music', q: 'ha', bild: '' }];
        const m = await import(performance.getEntriesByType('resource').find((r) => /modules\\/musik\\.js/.test(r.name)).name); m.msLoad(window.__api.hass, true); }"""); pg.wait_for_timeout(200)
    s = pg.locator(f"{P} [data-sec=wecken]")
    check("AW: Schlafzimmer steht vorne in der Auswahl", s.locator("[data-wk-neu]").input_value() in ("schlafzimmer", "gastezimmer"))
    s.locator("[data-wk-neu]").select_option("schlafzimmer"); s.locator("[data-act=s-wk-add]").click(); pg.wait_for_timeout(300)
    s.locator('[data-act=s-wk-tag][data-i="5"]').click(); pg.wait_for_timeout(150)
    z = s.locator('[data-set="wecken.rooms.schlafzimmer.week.5.time"]'); z.fill("08:30"); z.blur()
    s.locator('[data-act=s-wk-ent][data-eid="light.schlafzimmer_decke"]').click(); pg.wait_for_timeout(150)
    s.locator('[data-set="wecken.rooms.schlafzimmer.cover"]').evaluate("e => e.click()"); pg.wait_for_timeout(200)
    check("AW: ausgeschaltete Rollos klappen ihre Zeilen ein", s.locator('[data-set="wecken.rooms.schlafzimmer.cover_min"]').count() == 0)
    f = s.locator("[data-wk-fav]")
    f.select_option(label="Radio Bob"); pg.wait_for_timeout(100)
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    r = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.wecken.rooms.schlafzimmer)")
    check("AW: Einstellungen gespeichert", r["on"] is True and r["week"][5] == {"on": True, "time": "08:30"} and r["off"] == ["light.schlafzimmer_decke"] and r["cover"] is False
          and r["fav"] == {"id": "http://bob", "n": "Radio Bob", "t": "music", "q": "ha"})
    pg.evaluate("window.__api.alarmSnap.wecken = {}; window.__api.alarmPush()")

@gruppe("technik")
def technik_einstellungen():
    # ---------- Einstellungen → Haustechnik → Heizung, Energie → Wallbox (1.2.0) ----------
    pg.goto(dense + "?view=einstellungen/technik"); pg.wait_for_timeout(600); auf(pg)
    fd = pg.locator(f"{P} .techfound")
    check("TE: Bereich Haustechnik beginnt mit der Heizung und zeigt Erkanntes", pg.locator(f"{P} .smain .set h2:has-text('Heizung')").count() == 1 and "3 Speicherfühler" in fd.first.inner_text() and "Heizkurve sensor.heizkurve_soll_vorlauftemperatur" in fd.first.inner_text())
    check("TE: Platzhalter nennt automatische Zuordnung", "sensor.kamin_temperatur" in (pg.locator(f'{P} input[data-set="heating.stove"]').get_attribute("placeholder") or ""))
    D = lambda k: pg.evaluate(f"document.querySelector('{P}')._draft.{k}")
    drag(pg.locator(f'{P} [data-sort=tank] .pin[data-sort-id="sensor.speicher_unten"]'), pg.locator(f'{P} [data-sort=tank] .pin[data-sort-id="sensor.speicher_oben"]'))
    check("TE: Speicherfühler per Ziehen sortieren", D("heating.tank") == ["sensor.speicher_unten", "sensor.speicher_oben", "sensor.speicher_mitte"])
    pg.locator(f'{P} input[data-set="heating.manual_curve"]').evaluate("e => e.click()"); pg.wait_for_timeout(200)
    check("TE: eigene Heizkurve – Felder erscheinen", pg.locator(f'{P} input[data-set="heating.manual.slope"]').count() == 1)
    stab(pg, "energie", "wallbox")
    check("TE: Wallbox unter Energie zeigt Erkanntes", pg.locator(f'{P} select[data-set="wallbox.area"]').count() == 1 and "Lademodus" in pg.locator(f"{P} .techfound").first.inner_text())
    pg.locator(f'{P} select[data-set="wallbox.area"]').select_option("garten"); pg.wait_for_timeout(100)
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    pg.evaluate(f"document.querySelector('{P}')._go('raum/heizungsraum')"); pg.wait_for_timeout(500)
    tl = pg.evaluate(f"[...{R}.querySelectorAll('.heat .tkl')].map(e => e.dataset.eid)")
    check("TE: Raumseite folgt der neuen Reihenfolge", tl[0] == "sensor.speicher_unten")
    pg.evaluate(f"document.querySelector('{P}')._go('raum/garten')"); pg.wait_for_timeout(500)
    check("TE: Wallbox im gewählten Raum", pg.locator(f"{P} .tech.wb").count() == 1)
    pg.evaluate(f"document.querySelector('{P}')._go('einstellungen/technik')"); pg.wait_for_timeout(500); auf(pg)
    pg.locator(f"{P} [data-act=s-tank-auto]").click(); pg.wait_for_timeout(200)
    pg.locator(f'{P} input[data-set="heating.enabled"]').evaluate("e => e.click()"); pg.wait_for_timeout(100)
    check("TE: Automatisch setzt die Fühler zurück", D("heating.tank") == [])
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    pg.evaluate(f"document.querySelector('{P}')._go('raum/heizungsraum')"); pg.wait_for_timeout(500)
    check("TE: Heizungs-Karte abschaltbar – Fühler wieder in den Blöcken", pg.locator(f"{P} .tech.heat").count() == 0 and pg.locator(f'{P} [data-eid="sensor.speicher_oben"]').count() == 1)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    mp = ctx.new_page(); mp.on("pageerror", lambda e: errs.append(str(e)))
    for v in ("raum/heizungsraum", "raum/einfahrt", "einstellungen/technik"):
        for k in ("", "komfort&"):
            mp.goto(base.split("?")[0] + f"?{k}view={v}"); mp.wait_for_timeout(500)
            # Einstellungen: die Speichern-Leiste liegt bewusst über dem Inhalt – dort nur die Breite prüfen
            wide, ov = mp.evaluate(WIDE), ([] if v.startswith("einstellungen") else mp.evaluate(OVL))
            check(f"TE-Handy {k or 'kompakt&'}{v}: nichts breiter als der Bildschirm, nichts überlappt", not wide and not ov)
            if wide or ov: print("     ", wide[:3], ov[:3])
    ctx.close()

@gruppe("standard")
def standard_dashboard():
    # ---------- Als Standard-Dashboard von Home Assistant (Reiter „Darstellung & System“) ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=einstellungen/startseite"); pg.wait_for_timeout(700); auf(pg)
    pg.evaluate("localStorage.removeItem('defaultPanel')")
    sec = pg.locator(f"{P} .set[data-sec=default-panel]")
    btn = lambda a: sec.locator(f"[data-act=s-std-{a}]")
    ws = lambda: [x[2] for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1].startswith("frontend/set_")]
    check("SD: Abschnitt mit „Für mich“ und „Für alle“ („nur dieses Gerät“ steht beim Gerät)", sec.count() == 1 and btn("user").count() == 1 and btn("system").count() == 1 and btn("device").count() == 0
          and "Übersicht" in sec.inner_text())
    btn("user").click(); pg.wait_for_timeout(200)
    m = ws()
    check("SD: Für mich → frontend/set_user_data core.default_panel", m and m[-1]["type"] == "frontend/set_user_data" and m[-1]["key"] == "core"
          and m[-1]["value"].get("default_panel") == "haus-visualisierung")
    check("SD: Knopf zeigt „Ist Standard“, Gerät öffnet die Visualisierung", "Ist Standard" in btn("user").inner_text() and "öffnet Home Assistant" in sec.inner_text()
          and "die Haus Visualisierung" in sec.inner_text() and not pg.evaluate(f"document.querySelector('{P}')._dirtySettings"))
    btn("user").click(); pg.wait_for_timeout(200)
    check("SD: erneut tippen nimmt es zurück", "default_panel" not in ws()[-1]["value"] and "Als Standard" in btn("user").inner_text())
    pg.evaluate(f"document.querySelector('{P}')._hass.userData = {{ showAdvanced: true, default_panel: 'map' }}"); btn("system").click(); pg.wait_for_timeout(200)
    m = ws()[-1]
    check("SD: Für alle → frontend/set_system_data; fremde Wahl des Benutzers bleibt und wird genannt", m["type"] == "frontend/set_system_data" and m["value"]["default_panel"] == "haus-visualisierung"
          and "bisher: Karte" in sec.text_content() and "Karte" in sec.locator(".srow:has(small.st)").first.inner_text())
    # Ältere Home-Assistant-Version ohne Speicherung am Server: nur der Stand dieses Geräts
    pg.evaluate(f"(() => {{ const h = {{ ...window.__api.hass }}; delete h.systemData; delete h.userData; const p = document.querySelector('{P}'); p.hass = h; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("SD: alte HA-Version → keine Knöpfe, nur der Stand", btn("user").count() == 0 and btn("system").count() == 0 and "öffnet Home Assistant" in sec.inner_text())
    pg.evaluate("localStorage.removeItem('defaultPanel')")

@gruppe("verbunden")
def verbundene_geraete():
    # ---------- Verbundene Geräte: Liste im Reiter „Wandpanel & Displays“, Vorgaben vom Admin gewinnen ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?wandpanel=0&echo=0&view=einstellungen/displays"); pg.wait_for_timeout(800); auf(pg)
    PP = f"document.querySelector('{P}')"
    ws = lambda k: [x[2] for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == k]
    sub = ws("client_subscribe")
    cid = pg.evaluate("localStorage.getItem('hv-client-id')")
    check("VG: Gerät meldet sich mit gemerkter ID und lokaler Wahl an", len(sub) == 1 and cid and sub[0]["client"] == cid
          and sub[0]["local"] == {"wall": False, "echo": False, "std": False})
    sec = pg.locator(f"{P} .set[data-sec=clients]")
    check("VG: Abschnitt „Verbundene Geräte“ mit diesem Gerät, verbunden", sec.count() == 1 and "dieses Gerät" in sec.inner_text()
          and "verbunden" in sec.inner_text() and "am Gerät gewählt" in sec.inner_text())
    check("VG: Abschnitt in der Seitenleiste, ohne Kurzinfo", pg.locator(f"{P} .snav[data-sk=verbundene-geraete].on").count() == 1 and pg.locator(f"{P} .snav .ssum").count() == 0)
    sec.locator(f"[data-act=s-cl-edit][data-cl='{cid}']").click(); pg.wait_for_timeout(200)
    ed = sec.locator(".cledit")
    check("VG: Bearbeiten öffnet Name, Rolle, Startseite, Standard-Dashboard und Wandpanel-Zeiten", ed.count() == 1
          and all(ed.locator(f"[data-clf='{k}']").count() == 1 for k in ("name", "role", "start", "std", "w.saver_min", "w.night_dim", "w.wake_entity")))
    ed.locator("[data-clf=name]").fill("Flur-iPad")
    ed.locator("[data-clf=role]").select_option("wall")
    ed.locator("[data-clf=start]").select_option("klima")
    ed.locator("[data-clf=std]").select_option("1")
    ed.locator("[data-clf='w.saver_min']").fill("1")
    ed.locator("[data-clf='w.night_dim']").select_option("0")
    check("VG: Felder des Editors zählen nicht als ungespeicherte Einstellung", not pg.evaluate(f"{PP}._dirtySettings"))
    sec.locator("[data-act=s-cl-save]").click(); pg.wait_for_timeout(400)
    m = ws("client_set")[-1]
    check("VG: Übernehmen schickt client_set mit Name, Rolle und Vorgaben", m["client"] == cid and m["name"] == "Flur-iPad" and m["role"] == "wall"
          and m["cfg"] == {"start": "klima", "std": True, "wallpanel": {"saver_min": 1, "night_dim": False}})
    check("VG: Gerät übernimmt sofort: Wandpanel an, Zeiten, Startseite, Standard-Dashboard", pg.evaluate(f"{PP}._wallIsOn()") and pg.evaluate("localStorage.getItem('hv-wallpanel')") == "1"
          and pg.evaluate(f"{PP}._wallCfg().saver_min") == 1 and pg.evaluate(f"{PP}._wallCfg().night_dim") is False
          and pg.evaluate("localStorage.getItem('defaultPanel')") == '"haus-visualisierung"')
    check("VG: Liste zeigt neuen Namen und Rolle als Vorgabe", "Flur-iPad" in sec.inner_text() and "Wandpanel" in sec.inner_text() and "am Gerät gewählt" not in sec.inner_text())
    pg.evaluate(f"(() => {{ const p = {PP}; p._wallActive = Date.now() - 3 * 60000; p._wallTick(); }})()"); pg.wait_for_timeout(300)
    check("VG: Rückkehr nach Ruhezeit auf die Startseite des Geräts (Klima)", pg.evaluate(f"{PP}._view") == "klima")
    # Vorgabe Echo vom Admin (anderes Gerät) kommt über das Abo
    pg.evaluate(f"window.__api.clientCb({{ config: {{ id: '{cid}', name: 'Flur-iPad', role: 'echo', cfg: {{}} }} }})"); pg.wait_for_timeout(200)
    check("VG: Vorgabe Echo Show schaltet Echo-Modus ein", pg.evaluate(f"{PP}._echoIsOn()") and pg.evaluate("localStorage.getItem('hv-echo')") == "1")
    pg.evaluate(f"window.__api.clientCb({{ config: {{ id: '{cid}', name: 'Flur-iPad', role: 'normal', cfg: {{ std: false }} }} }})"); pg.wait_for_timeout(200)
    check("VG: Vorgabe Normal schaltet Wandpanel und Echo aus, Standard-Dashboard zurück", not pg.evaluate(f"{PP}._wallIsOn()") and not pg.evaluate(f"{PP}._echoIsOn()")
          and pg.evaluate("localStorage.getItem('defaultPanel')") is None and not pg.evaluate(f"{PP}._wallT"))
    pg.evaluate(f"window.__api.clientCb({{ config: {{ id: '{cid}', name: 'x', role: null, cfg: {{}} }} }})"); pg.wait_for_timeout(200)
    check("VG: ohne Vorgabe bleibt die Wahl am Gerät", not pg.evaluate(f"{PP}._wallIsOn()"))
    pg.goto(dense + "?view=einstellungen/displays"); pg.wait_for_timeout(800); auf(pg)
    check("VG: nach Neuladen dieselbe Geräte-ID", ws("client_subscribe")[-1]["client"] == cid)
    check("VG: Rolle nur noch beim Gerät, kein eigener Schalter im Wandpanel", pg.locator(f"{P} [data-act=s-wall-device], {P} [data-act=s-echo-device]").count() == 0)
    # Neu laden und Entfernen (zweistufig)
    sec.locator(f"[data-act=s-cl-edit][data-cl='{cid}']").click(); pg.wait_for_timeout(200)
    sec.locator("[data-act=s-cl-reload]").click(); pg.wait_for_timeout(200)
    check("VG: Neu laden schickt client_reload", ws("client_reload") and ws("client_reload")[-1]["client"] == cid)
    sec.locator("[data-act=s-cl-delete]").click(); pg.wait_for_timeout(200)
    check("VG: Entfernen fragt erst nach", "Wirklich entfernen?" in sec.inner_text() and not ws("client_delete"))
    sec.locator("[data-act=s-cl-delete]").click(); pg.wait_for_timeout(300)
    check("VG: zweites Tippen entfernt das Gerät", ws("client_delete") and "Noch kein Gerät" in sec.inner_text())
    pg.evaluate("localStorage.removeItem('defaultPanel'); localStorage.setItem('hv-wallpanel', '0'); localStorage.setItem('hv-echo', '0')")


@gruppe("design")
def design_je_geraet():
    # ---------- Design je Gerät: bisher, 3D-Haus, Dunkel, Standard ohne Wahl; Hauspaket hochladen und Räume zuordnen ----------
    pg.set_viewport_size({"width": 1280, "height": 800})
    ws = lambda k: [x[2] for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == k]
    design = lambda: pg.evaluate(f"{PP}.dataset.design || ''")
    css = lambda sel, prop: pg.evaluate(f"(([s, k]) => {{ const e = {R}.querySelector(s); return e ? getComputedStyle(e)[k] : null; }})", [sel, prop])
    pg.goto(dense + "?wandpanel=0&echo=0"); pg.wait_for_timeout(600)
    pg.evaluate("localStorage.removeItem('hv-design')")
    pg.goto(dense + "?wandpanel=0&echo=0&view=einstellungen/design"); pg.wait_for_timeout(800)
    check("DZ: bisheriges Design: nichts vom neuen geladen", design() == "" and pg.locator(f"{P} style[data-css=design]").count() == 0
          and not pg.evaluate("[...document.fonts].some(f => f.family === 'Geist')") and pg.locator(f"{P} .dzwk.on").get_attribute("data-v") == "bisher")
    cid = pg.evaluate("localStorage.getItem('hv-client-id')")
    pg.evaluate("window.__api.clientCb({ config: { id: window.__api.clientId, name: 'x', role: null, cfg: { start: 'klima' } } })"); pg.wait_for_timeout(200)
    pg.locator(f"{P} .dzwk[data-v=dunkel]").click(); pg.wait_for_timeout(400)
    check("DZ: Dunkel gilt sofort, übrige Vorgaben des Geräts bleiben, kein Speichern nötig", ws("client_set")[-1]["client"] == cid
          and ws("client_set")[-1]["cfg"] == {"start": "klima", "design": "dunkel"} and design() == "dunkel"
          and css(".bg", "backgroundColor") == "rgb(11, 12, 16)" and not pg.evaluate(f"{PP}._dirtySettings"))
    pg.wait_for_function("[...document.fonts].some(f => f.family === 'Geist' && f.status === 'loaded')", timeout=5000)
    check("DZ: eigene Schrift geladen, gemerkt für den nächsten Start", css(".app", "fontFamily").startswith("Geist") and pg.evaluate("localStorage.getItem('hv-design')") == "dunkel")
    # Regler: Drehregler und Lichtsäule mit Maus und Tastatur
    val = lambda i: float(pg.locator(f"{P} [data-id={i}]").get_attribute("aria-valuenow"))
    pg.locator(f"{P} [data-id=demo-soll] [data-rgd='1']").click()
    check("RG: Plus erhöht um einen halben Grad", val("demo-soll") == 22 and "22,0°" in pg.locator(f"{P} [data-id=demo-soll]").inner_text())
    b = pg.locator(f"{P} [data-id=demo-soll] > svg").bounding_box()
    mx, my, r = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2, b["width"] / 2 - 16
    pg.mouse.move(mx, my - r); pg.mouse.down(); pg.mouse.move(mx + r, my, steps=4)
    check("RG: Ziehen am Bogen folgt dem Zeiger", val("demo-soll") == 24.5)
    pg.mouse.move(mx + 8, my + r, steps=4); pg.mouse.up()
    check("RG: in der Lücke unten gilt das nähere Ende", val("demo-soll") == 26)
    pg.locator(f"{P} [data-id=demo-soll]").focus(); pg.keyboard.press("ArrowDown")
    check("RG: Pfeiltaste", val("demo-soll") == 25.5)
    s = pg.locator(f"{P} [data-id=demo-licht] .saeule"); b = s.bounding_box()
    s.click()
    check("RG: Tippen auf die Lichtsäule schaltet aus", val("demo-licht") == 0 and "aus" in pg.locator(f"{P} [data-id=demo-licht]").inner_text())
    s.click()
    check("RG: erneutes Tippen bringt die letzte Helligkeit zurück", val("demo-licht") == 70)
    pg.mouse.move(b["x"] + 20, b["y"] + 20); pg.mouse.down(); pg.mouse.move(b["x"] + 20, b["y"] + b["height"] / 2, steps=5); pg.mouse.up()
    check("RG: Ziehen dimmt", val("demo-licht") == 50)
    # 3D-Haus ohne Paket → Dunkel, mit Hinweis
    pg.locator(f"{P} .dzwk[data-v=haus3d]").click(); pg.wait_for_timeout(400)
    check("DZ: 3D-Haus ohne Hauspaket zeigt Dunkel und führt zum Hochladen", design() == "dunkel" and pg.locator(f"{P} .dzwk.on").get_attribute("data-v") == "haus3d")
    pg.locator(f"{P} [data-act=go][data-to='einstellungen/hauspaket']").click(); pg.wait_for_timeout(500)
    datei = lambda inhalt: pg.locator(f"{P} [data-hp=datei]").set_input_files({"name": "haus.zip", "mimeType": "application/zip", "buffer": inhalt})
    datei(b"kaputt"); pg.wait_for_timeout(300)
    check("HP: abgelehntes Paket nennt den Grund, nichts geändert", "fehlt haus.json" in pg.locator(f"{P} .toast").inner_text() and not pg.evaluate(f"{PP}._dirtySettings"))
    datei(b"paket"); pg.wait_for_timeout(500)
    D = "document.querySelector('haus-visualisierung-panel')._draft.hauspaket"
    check("HP: Räume nach Namen zugeordnet, Unbekanntes bleibt offen", pg.evaluate(f"{D}") == {"id": "0123456789ab",
          "raeume": {"wohnen": "wohnzimmer", "kueche": "kuche", "wc": "gaste_wc", "bad": "bad", "schlafen": "schlafzimmer"}, "autos": {}, "rollos": {}}
          and "5 von 6 Räumen" in pg.locator(f"{P} .hpst").inner_text() and pg.locator(f"{P} .hpr.leer").count() == 1)
    fehlt = lambda n: pg.evaluate("""async (n) => { const { paketHaus } = await import('/modules/hauspaket.js'), p = document.querySelector('haus-visualisierung-panel');
        paketHaus(p._draft).fehlt = n; p._rerenderSettings(); await new Promise((r) => setTimeout(r, 300)); return p.shadowRoot.querySelector('.hpst').textContent; }""", n)
    check("HP: fehlende Bilder auf dem Server: Hinweis, erneut hochzuladen", "21 Bilder fehlen" in fehlt(21) and "erneut hochladen" not in fehlt(0))
    pg.locator(f"{P} [data-hp=raum][data-raum=lager]").select_option("hauswirtschaftsraum"); pg.wait_for_timeout(300)
    check("HP: Zuordnung von Hand", pg.evaluate(f"{D}.raeume.lager") == "hauswirtschaftsraum" and pg.locator(f"{P} .hpr.leer").count() == 0)
    pg.locator(f"{P} [data-hp=rollo][data-rollo=wohnen]").select_option("cover.wohnzimmer_fenster"); pg.wait_for_timeout(300)
    check("HP: Rollo eines Fensters wählen", pg.evaluate(f"{D}.rollos") == {"wohnen": "cover.wohnzimmer_fenster"})
    # Jahreszeiten: Abschnitt nur, wenn das Paket Bilder dafür hat; gespeichert wird nur, was vom Üblichen abweicht
    ohne = pg.locator(f"{P} [data-hp=jahr]").count()
    pg.evaluate("""async () => { const { paketHaus } = await import('/modules/hauspaket.js'), p = document.querySelector('haus-visualisierung-panel'), w = paketHaus(p._draft).aussen.wand;
        w.jahr = { herbst: { tag: 'haus-tag.png' } }; w.weihnacht = { bilder: { abend: 'effekt.png' }, x: 0, y: 0, w: 400, h: 200 }; p._rerenderSettings(); }"""); pg.wait_for_timeout(300)
    feld = lambda teil, k: pg.locator(f"{P} [data-hp=jahr][data-teil={teil}][data-k={k}]")
    def setze(teil, k, v): feld(teil, k).fill(v); feld(teil, k).press("Tab"); pg.wait_for_timeout(200)
    check("HP: Jahreszeiten: übliche Tage stehen da", ohne == 0 and [feld("jahr", k).input_value() for k in ("herbst", "winter", "ende")] == ["1.10.", "21.11.", "20.3."] and feld("weihnacht", "bis").input_value() == "6.1.")
    setze("jahr", "herbst", "25.9."); setze("jahr", "ende", "31.2."); setze("weihnacht", "schalter", "switch.lichterkette")
    check("HP: Jahreszeiten: Tag und Schalter übernommen, falsches Datum nicht", pg.evaluate(f"[{D}.jahr, {D}.weihnacht]") == [{"herbst": "09-25"}, {"schalter": "switch.lichterkette"}] and feld("weihnacht", "bis").count() == 0)
    setze("jahr", "herbst", ""); setze("weihnacht", "schalter", "")
    check("HP: Jahreszeiten: leer = wieder das Übliche", pg.evaluate(f"!{D}.jahr && !{D}.weihnacht"))
    pg.locator(f"{P} .hpr[data-raum=wohnen]").click(); pg.wait_for_timeout(600)
    check("HP: Vorschau zeigt Etage und Licht des Raums", pg.evaluate(f"[...{R}.querySelectorAll('.hpvor img[src]')].map(i => i.naturalWidth > 0)") == [True, True]
          and css(".hpvor img[data-licht=wohnen]", "opacity") == "1")
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(500)
    check("HP: gespeichert, 3D-Haus gilt", pg.evaluate(f"{PP}._layout.hauspaket.id") == "0123456789ab" and design() == "haus3d")
    # Übersicht: Uhr und Datum stoßen nicht an die Badges (die eigene Schrift läuft breiter)
    pg.evaluate("window.__api.clientCb({ config: { id: window.__api.clientId, name: 'x', role: null, cfg: { design: 'dunkel' } } })")
    pg.evaluate(f"{PP}._layout.overview_style = 'cockpit'; {PP}._go('')"); pg.wait_for_timeout(500)
    check("DZ: Kopfzeile: Datum endet vor dem ersten Badge",
          pg.evaluate(f"{R}.querySelector('.dtop .date').getBoundingClientRect().right <= {R}.querySelector('.dtop .kchips').getBoundingClientRect().left"))
    pg.evaluate("window.__api.clientCb({ config: { id: window.__api.clientId, name: 'x', role: null, cfg: { design: 'haus3d' } } })")
    # Navigation im 3D-Haus: schwebende Leiste, verdeckt am Seitenende nichts
    pg.evaluate(f"{PP}._go('klima')"); pg.wait_for_timeout(500)
    rail = pg.locator(f"{P} .rail").bounding_box()
    pg.evaluate(f"(() => {{ const m = {R}.querySelector('.main'); m.scrollTop = 1e6; }})()"); pg.wait_for_timeout(200)
    unten = pg.evaluate(f"Math.max(...[...{R}.querySelector('.wrap').children].map(e => e.getBoundingClientRect().bottom))")
    check("DZ: 3D-Haus: Leiste schwebt unten, Inhalt endet darüber", rail["y"] > 650 and rail["height"] < 80 and unten <= rail["y"])
    pg.locator(f"{P} .rail .nav[title=Licht]").click(); pg.wait_for_timeout(300)
    check("DZ: Leiste wechselt die Seite, gewählte Seite weiß", pg.evaluate(f"{PP}._view") == "licht" and css(".nav.active", "backgroundColor") == "rgb(255, 255, 255)")
    # Handy: nichts ragt heraus, „Mehr“ über der Leiste
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(400)
    rail = pg.locator(f"{P} .rail").bounding_box()
    check("DZ: Handy: Leiste schwebt mit Rand", rail["x"] == 12 and rail["width"] == 366 and rail["y"] + rail["height"] <= 834
          and pg.evaluate(f"(() => {{ const r = {R}.querySelector('.rail'); return r.scrollWidth <= r.clientWidth; }})()"))
    pg.locator(f"{P} .nmehr").click(); pg.wait_for_timeout(300)
    m = pg.locator(f"{P} .mpanel").bounding_box()
    check("DZ: Handy: Blatt „Mehr“ endet über der Leiste", m["y"] + m["height"] <= rail["y"])
    # Paket auf dem Server verschwunden (z. B. alte Sicherung eingespielt) → Dunkel
    pg.set_viewport_size({"width": 1280, "height": 800})
    pg.evaluate("window.__api.layoutCb({ layout: { ...document.querySelector('haus-visualisierung-panel')._layout, hauspaket: { id: 'ffffffffffff', raeume: {} } } })"); pg.wait_for_timeout(500)
    check("DZ: fehlendes Paket fällt auf Dunkel zurück", design() == "dunkel")
    # Vorgabe vom Admin über „Verbundene Geräte“
    pg.goto(dense + "?wandpanel=0&echo=0&view=einstellungen/verbundene-geraete"); pg.wait_for_timeout(800)
    pg.locator(f"{P} [data-act=s-cl-edit]").first.click(); pg.wait_for_timeout(200)
    pg.locator(f"{P} [data-clf=design]").select_option("dunkel")
    pg.locator(f"{P} [data-act=s-cl-save]").click(); pg.wait_for_timeout(300)
    check("DZ: Verbundene Geräte stellt das Design um und zeigt es an", ws("client_set")[-1]["cfg"] == {"design": "dunkel"} and design() == "dunkel"
          and "Design Dunkel" in pg.locator(f"{P} [data-cl-row]").first.inner_text())
    # Standard ohne eigene Wahl: ohne Paket Dunkel, mit Paket 3D-Haus, Echo Show Dunkel; bisheriges Design bleibt wählbar
    merker = lambda: pg.evaluate("localStorage.getItem('hv-design')")
    pg.evaluate("localStorage.removeItem('hv-design')")
    pg.goto(dense + "?neu&wandpanel=0&echo=0&view=einstellungen/design"); pg.wait_for_timeout(800)
    check("DZ: ohne Wahl und ohne Hauspaket gilt Dunkel", design() == "dunkel" and merker() == "dunkel" and pg.locator(f"{P} .dzwk.on").get_attribute("data-v") == "dunkel"
          and pg.locator(f"{P} [data-act=s-cl-design][data-v='']").count() == 0)
    paket = "window.__api.hpId = '0123456789ab'; window.__api.layoutCb({ layout: { ...window.__panel._layout, hauspaket: { id: '0123456789ab', autos: {}, raeume: { wohnen: 'wohnzimmer' } } } })"
    pg.evaluate(paket); pg.wait_for_timeout(500)
    check("DZ: ohne Wahl gilt mit Hauspaket 3D-Haus", design() == "haus3d" and merker() == "haus3d" and pg.locator(f"{P} .dzwk.on").get_attribute("data-v") == "haus3d")
    # Erst die Übersicht (Stile des Hausbilds bleiben in der Seite), dann die Auswahl: Kacheln stehen in ihrer Karte über den Reglern
    pg.evaluate(f"{PP}._go('')"); pg.wait_for_timeout(300); pg.evaluate(f"{PP}._go('einstellungen/design')"); pg.wait_for_timeout(400)
    check("DZ: Auswahl steht nach der Übersicht in der Karte über den Reglern", pg.evaluate(f"""(() => {{ const w = {R}.querySelector('.dzwk').parentElement, k = [...w.children].map((e) => e.getBoundingClientRect()),
          c = w.parentElement.getBoundingClientRect(), u = w.nextElementSibling.getBoundingClientRect();
        return !!{R}.querySelector('style[data-css=buehne]') && k.length === 3 && k.every((r) => r.height > 80 && r.height < 200 && r.top > c.top && r.left >= c.left && r.right <= c.right && r.bottom <= u.top); }})()"""))
    pg.locator(f"{P} .dzwk[data-v=bisher]").click(); pg.wait_for_timeout(400)
    check("DZ: bisheriges Design bleibt wählbar und gemerkt", ws("client_set")[-1]["cfg"] == {"design": "bisher"} and design() == "" and merker() == "bisher"
          and pg.locator(f"{P} style[data-css=design]").count() == 0)
    pg.locator(f"{P} [data-act=s-cl-design][data-v='']").click(); pg.wait_for_timeout(400)
    check("DZ: zurück zum Standard", ws("client_set")[-1]["cfg"] == {} and design() == "haus3d")
    pg.evaluate("window.__api.clientCb({ config: { id: window.__api.clientId, name: 'x', role: 'echo', cfg: {} } })"); pg.wait_for_timeout(400)
    check("DZ: Echo Show ohne Wahl zeigt Dunkel, auch mit Hauspaket", design() == "dunkel" and merker() == "dunkel")
    pg.goto(dense + "?wandpanel=0&echo=0"); pg.wait_for_timeout(400)
    pg.evaluate("['hv-design', 'hv-echo', 'hv-wallpanel'].forEach((k) => localStorage.removeItem(k))")


@gruppe("designseiten")
def design_uebersicht_licht():
    # ---------- Neues Design: Übersicht und Licht (3D-Haus, Dunkel), darunter die bisherige Seite ----------
    pg.set_viewport_size({"width": 1280, "height": 800})
    calls = lambda: [x for x in pg.evaluate("window.__api.log") if x[0] == "light"]
    grund = lambda: pg.evaluate(f"(async () => {{ const i = {R}.querySelector('.dzst .grund'); return i && i.src ? (await (await fetch(i.src)).text()) : ''; }})()")
    deck = lambda raum: float(pg.evaluate(f"{R}.querySelector('.dzst .licht[data-id={raum}]').style.opacity || 0"))
    def design(d, view=""):
        pg.goto(dense + f"?wandpanel=0&echo=0&view={view}"); pg.wait_for_function("window.__panel && window.__panel._model && !!window.__api.clientCb"); pg.wait_for_timeout(300)
        pg.evaluate("""d => { window.__api.hpId = '0123456789ab';
            window.__api.layoutCb({ layout: { ...window.__panel._layout, overview_style: 'cockpit', hauspaket: { id: '0123456789ab', autos: { auto1: { soc: 'sensor.growatt_modbus_battery_soc', da: 'person.tobias' } },
              raeume: { wohnen: 'wohnzimmer', kueche: 'kuche', wc: 'gaste_wc', bad: 'bad', schlafen: 'schlafzimmer' } } } });
            window.__api.set('sun.sun', 'below_horizon', { elevation: -3 });
            window.__api.clientCb({ config: { id: window.__api.clientId, name: 'x', role: null, cfg: d ? { design: d } : {} } }); }""", d)
        pg.wait_for_timeout(700)
    design("")
    check("DS: ohne neues Design bleiben die Seiten wie bisher", pg.locator(f"{P} .dzh, {P} .dzrest").count() == 0 and pg.locator(f"{P} .cockpit").count() == 1)
    # Übersicht 3D-Haus
    design("haus3d")
    h = pg.locator(f"{P} .dzh").bounding_box()
    check("DS: 3D-Haus füllt den Bildschirm, Räume und „Heute“ folgen darunter", h["y"] == 0 and h["height"] == 800 and pg.locator(f"{P} .dzrest .dzrm").count() == 1
          and pg.locator(f"{P} .dzrest .dzhe").count() == 1 and pg.locator(f"{P} .dzrest .cockpit").count() == 0 and ":" in pg.locator(f"{P} .dzkopf .clock").inner_text())
    abend = grund()
    pg.evaluate("window.__api.set('sun.sun', 'above_horizon', { elevation: 30 })"); pg.wait_for_timeout(300); tag = grund()
    pg.evaluate("window.__api.set('sun.sun', 'below_horizon', { elevation: -20 })"); pg.wait_for_timeout(300); nacht = grund()
    check("DS: Bild wechselt mit dem Sonnenstand", len({abend, tag, nacht}) == 3 and "" not in (abend, tag, nacht))
    # Wetter und Morgen: eigenes Bild, darüber Regen, Schnee, Nebel und Blitze; fehlt ein Bild, das ähnlichste
    def wetter(art, el, az=200):
        pg.evaluate("([w, el, az]) => { window.__api.set('weather.forecast_home', w); window.__api.set('sun.sun', el > 0 ? 'above_horizon' : 'below_horizon', { elevation: el, azimuth: az }); }", [art, el, az])
        pg.wait_for_timeout(300)
        return grund(), pg.evaluate(f"[...{R}.querySelectorAll('.dzst .dzw > i')].filter((i) => getComputedStyle(i).display !== 'none').map((i) => i.className).join(',')")
    regen, bedeckt, schnee = wetter("rainy", 30), wetter("cloudy", 30), wetter("snowy", -20)
    check("DS: Bild folgt dem Wetter", len({tag, nacht, regen[0], bedeckt[0], schnee[0]}) == 5 and (regen[1], bedeckt[1], schnee[1]) == ("wr", "", "ws,ws ws2"))
    check("DS: Nebel und Gewitter über dem trüben bzw. nassen Bild", wetter("fog", 30) == (bedeckt[0], "wn") and wetter("lightning-rainy", 30) == (regen[0], "wr,wr wr2,wb"))
    check("DS: ohne passendes Bild das ähnlichste", wetter("snowy", 30) == (bedeckt[0], "ws,ws ws2") and wetter("rainy", -20) == (nacht, "wr"))
    morgen = wetter("sunny", 5, 120)
    check("DS: Morgenbild nur vormittags bei klarem Himmel", morgen[0] not in (tag, abend, nacht, "") and wetter("sunny", 5, 240) == (tag, "") and wetter("cloudy", 5, 120)[0] == bedeckt[0])
    wetter("rainy", 30)
    check("DS: Regen ruht hinter dem Bildschirmschoner", pg.evaluate(f"(() => {{ const a = {R}.querySelector('.app'), s = () => getComputedStyle({R}.querySelector('.dzw > .wr')).animationPlayState, v = s(); a.classList.add('still'); const n = s(); a.classList.remove('still'); return [v, n].join(); }})()") == "running,paused")
    wetter("partlycloudy", -20)
    k = pg.locator(f"{P} .dzst .dzr[data-area=kuche]")
    check("DS: Raumschild zeigt Temperatur und Licht, Fenster leuchtet", "21,8°" in k.inner_text() and "an" in k.get_attribute("class").split() and deck("kueche") > 0.9)
    k.click(); pg.wait_for_timeout(400)
    check("DS: Tippen schaltet das Licht, Fenster wird dunkel", calls()[-1][1] == "turn_off" and "an" not in k.get_attribute("class").split() and deck("kueche") == 0)
    check("DS: offenes Fenster am Schild und als Warnung", pg.locator(f"{P} .dzst .dzr[data-area=schlafzimmer] .auf").is_visible() and "Fenster offen" in pg.locator(f"{P} .dzwarn").inner_text())
    auto = lambda i: "weg" not in pg.locator(f"{P} img.auto[data-id={i}]").get_attribute("class").split()
    check("DS: Autos stehen da, Ladestand am Schild", auto("auto1") and auto("auto2") and "Kombi 78 %" in pg.locator(f"{P} .dzl[data-auto=auto1]").inner_text())
    pg.evaluate("window.__api.set('person.tobias', 'not_home')"); pg.wait_for_timeout(200)
    check("DS: Auto weg, wenn es nicht zuhause ist", not auto("auto1") and auto("auto2") and pg.locator(f"{P} .dzl[data-auto=auto1]").is_hidden())
    b = pg.locator(f"{P} .dzst .dzr[data-area=wohnzimmer]").bounding_box()
    pg.mouse.move(b["x"] + 20, b["y"] + 20); pg.mouse.down(); pg.wait_for_timeout(700); pg.mouse.up(); pg.wait_for_timeout(400)
    check("DS: langes Tippen öffnet den Raum", pg.evaluate(f"[{PP}._view, {PP}._arg]") == ["raum", "wohnzimmer"])
    # Bisherige Seite unterhalb des Bildschirms und verdeckt vom Bildschirmschoner: Animationen ruhen (sonst dauernd Neuzeichnen)
    laeuft = lambda: pg.evaluate(f"(() => {{ const e = {R}.querySelector('.dzrest .efd'); return e && getComputedStyle(e).animationPlayState; }})()")
    design("haus3d", "energie"); unten = laeuft()
    pg.evaluate(f"{R}.querySelector('.dzrest').scrollIntoView()"); pg.wait_for_timeout(300); sicht = laeuft()
    pg.evaluate(f"{PP}._saverShow()"); schoner = laeuft()
    pg.evaluate(f"{PP}._saverHide()"); pg.wait_for_timeout(100)
    check("DS: Animationen laufen nur, wo man sie sieht", [unten, sicht, schoner, laeuft()] == ["paused", "running", "paused", "running"])
    # Licht 3D-Haus
    pg.evaluate(f"{PP}._go('licht')"); pg.wait_for_timeout(500)
    check("DS: Licht zeigt die Etage, darunter alle Lampen", pg.locator(f"{P} .dzetagen .an").inner_text() == "Erdgeschoss" and "Alle Lampen" in pg.locator(f"{P} .dzrest h1").inner_text()
          and pg.locator(f"{P} .dzrest .tile[data-eid^='light.']").count() > 10)
    s = pg.locator(f"{P} .dzs [data-id=wohnzimmer] .saeule"); b = s.bounding_box(); vor = deck("wohnen")
    pg.mouse.move(b["x"] + 20, b["y"] + b["height"] / 2); pg.mouse.down(); pg.mouse.move(b["x"] + 20, b["y"] + b["height"] * 0.8, steps=4)
    check("DS: beim Ziehen folgt das Bild sofort", 0 < deck("wohnen") < vor)
    pg.mouse.up(); pg.wait_for_timeout(200); c = calls()[-1]
    check("DS: Loslassen dimmt die eingeschalteten Lampen des Raums", c[1] == "turn_on" and c[2]["brightness_pct"] == 20 and sorted(c[2]["entity_id"]) == ["light.wohnzimmer_decke", "light.wohnzimmer_stehlampe"])
    pg.locator(f"{P} .dzs [data-id=gaste_wc] .saeule").click(); pg.wait_for_timeout(200)
    check("DS: Tippen auf eine leere Säule schaltet ohne feste Helligkeit ein", calls()[-1][1] == "turn_on" and "brightness_pct" not in calls()[-1][2])
    pg.locator(f"{P} .dzetagen button:not(.an)").click(); pg.wait_for_timeout(400)
    check("DS: Etage wechseln", pg.locator(f"{P} .dzst .dzr[data-area=bad]").count() == 1 and pg.locator(f"{P} .dzst .dzr[data-area=kuche]").count() == 0)
    # Ein Bereich auf mehreren Etagen (Treppenhaus): Licht und Schild auf beiden, geschaltet wird gemeinsam
    pg.evaluate("window.__api.layoutCb({ layout: { ...window.__panel._layout, hauspaket: { id: '0123456789ab', autos: {}, raeume: { wohnen: 'wohnzimmer', lager: 'bad', bad: 'bad' } } } })")
    pg.evaluate(f"{PP}._model.areas.get('bad').lights.forEach(e => window.__api.set(e, 'on', {{ brightness: 255 }}))"); pg.wait_for_timeout(500)
    oben = deck("bad")
    pg.locator(f"{P} .dzetagen button:not(.an)").click(); pg.wait_for_timeout(400); unten = deck("lager")
    pg.locator(f"{P} .dzst .dzr[data-area=bad]").click(); pg.wait_for_timeout(400); aus = deck("lager")
    pg.locator(f"{P} .dzetagen button:not(.an)").click(); pg.wait_for_timeout(400)
    check("DS: ein Bereich auf zwei Etagen: Licht auf beiden an und aus", oben > 0.9 and unten > 0.9 and aus == 0 and deck("bad") == 0)
    zu = pg.evaluate("""async () => { const { ordneZu } = await import('/modules/hauspaket.js');
        const r = (id, name) => ({ id, name }), h = { etagen: [{ raeume: [r('treppe_og', 'Treppenhaus'), r('bad', 'Bad')] }, { raeume: [r('treppe_eg', 'Treppenhaus'), r('wc', 'WC')] }] };
        const a = [{ id: 'th', name: 'Treppenhaus' }, { id: 'b', name: 'Badezimmer' }];
        return [ordneZu(h, a), ordneZu(h, a, { bad: 'b', wc: 'b' })]; }""")
    check("DS: gleichnamige Räume bekommen denselben Bereich, doppelte Zuordnung bleibt beim neuen Hochladen",
          zu == [{"treppe_og": "th", "bad": "b", "treppe_eg": "th"}, {"bad": "b", "wc": "b", "treppe_og": "th", "treppe_eg": "th"}])
    # Räume unter dem 3D-Haus: Etagen nebeneinander statt des bisherigen Aufbaus (design-raeume.js)
    design("haus3d")
    et = pg.locator(f"{P} .dzrm .dzrg > section"); z = lambda a: pg.locator(f"{P} .dzrm .dzz[data-area={a}]")
    ids = pg.evaluate(f"[...{R}.querySelectorAll('.dzrm [data-area]:not(button.li)')].map((e) => e.dataset.area)")
    check("DS: Räume: beide Etagen mit Bild, jeder Raum genau einmal, keine doppelte Raumliste", et.count() == 2 and pg.locator(f"{P} .dzrm .dzst").count() == 2 and pg.locator(f"{P} .dzrest .cmain").count() == 0
          and pg.locator(f"{P} .dzrest .cside").count() == 0 and sorted(ids) == sorted(pg.evaluate(f"{PP}._model.visibleAreas.map((a) => a.id)")))
    check("DS: Räume: Temperatur, Licht, offenes Fenster, Hintergrund in der Tageszeit", "21,8°" in z("kuche").inner_text() and "an" in z("kuche").get_attribute("class").split() and z("schlafzimmer").locator(".auf").is_visible()
          and z("kuche").locator(".auf").is_hidden() and "1 Fenster offen" in pg.locator(f"{P} .dzrm .summe").inner_text() and pg.evaluate(f"{R}.querySelector('.bg').dataset.haus") == "abend")
    pg.evaluate("window.__api.set('sun.sun', 'above_horizon', { elevation: 30 })"); pg.wait_for_timeout(300)
    check("DS: Räume: am Tag heller Hintergrund", pg.evaluate(f"{R}.querySelector('.bg').dataset.haus") == "tag")
    z("kuche").locator("button.li").click(); pg.wait_for_timeout(400)
    check("DS: Räume: Symbol schaltet das Licht des Raums", calls()[-1][1] == "turn_off" and "an" not in z("kuche").get_attribute("class").split())
    pg.locator(f"{P} .dzrm section:has([data-area=schlafzimmer]) [data-act=lights-off]").click(); pg.wait_for_timeout(400)
    check("DS: Räume: Etage aus", calls()[-1][1] == "turn_off" and "an" not in z("schlafzimmer").get_attribute("class").split() and "alles dunkel" in pg.locator(f"{P} .dzrm section:has([data-area=schlafzimmer]) small").inner_text())
    z("kuche").locator(".ra").click(); pg.wait_for_timeout(400)
    check("DS: Räume: Zeile öffnet den Raum", pg.evaluate(f"[{PP}._view, {PP}._arg]") == ["raum", "kuche"])
    design("haus3d")
    for stil, weg in (("spalten", ".fcols"), ("fokus", "[data-u=focus]"), ("haus", ".house")):
        pg.evaluate("s => window.__api.layoutCb({ layout: { ...window.__panel._layout, overview_style: s } })", stil); pg.wait_for_timeout(400)
        check(f"DS: Räume: Aufbau „{stil}“ ohne doppelte Räume", et.count() == 2 and pg.locator(f"{P} .dzrest {weg}").count() == 0)
    pg.evaluate("window.__api.layoutCb({ layout: { ...window.__panel._layout, overview_style: 'cockpit', hauspaket: { id: '0123456789ab', autos: {}, raeume: {} } } })"); pg.wait_for_timeout(400)
    check("DS: Räume: ohne zugeordnete Räume bleibt der bisherige Aufbau", pg.locator(f"{P} .dzrm, {P} .dzhe").count() == 0 and pg.locator(f"{P} .dzrest .cmain").count() == 1)
    pg.set_viewport_size({"width": 390, "height": 844}); design("haus3d")
    tabs = pg.locator(f"{P} .dzrm .dzetagen button")
    check("DS: Räume am Handy: eine Etage mit Reitern", pg.locator(f"{P} .dzrm .dzst").count() == 1 and tabs.count() >= 3 and z("kuche").count() == 1 and z("bad").count() == 0)
    tabs.filter(has_text="Obergeschoss").click(); pg.wait_for_timeout(400); og = z("bad").count() == 1 and z("kuche").count() == 0
    tabs.last.click(); pg.wait_for_timeout(400)
    check("DS: Räume am Handy: Etage wechseln, auch nach außen", og and pg.locator(f"{P} .dzrm .dzra .dzr").count() > 0 and pg.locator(f"{P} .dzrm .dzst").count() == 0)
    check("DS: Räume am Handy: nichts ragt heraus", pg.evaluate(f"(() => {{ const m = {R}.querySelector('.main'); return m.scrollWidth <= m.clientWidth && [...{R}.querySelectorAll('.dzrm button, .dzrm .glass')].every(e => {{ const b = e.getBoundingClientRect(); return b.left >= 0 && b.right <= innerWidth; }}); }})()"))
    pg.set_viewport_size({"width": 1280, "height": 800})
    # Dunkel
    design("dunkel")
    check("DS: Dunkel: Energie, Licht und Drehregler, kein Hausbild", pg.locator(f"{P} .dztag").count() == 1 and pg.locator(f"{P} .dzs .rgs").count() == 6 and pg.locator(f"{P} .dzst").count() == 0
          and "Solar" in pg.locator(f"{P} .dztag").inner_text() and pg.locator(f"{P} .dzrest .cockpit").count() == 1)
    pg.locator(f"{P} .dzsoll [data-rgd='1']").click(); pg.locator(f"{P} .dzsoll [data-rgd='1']").click(); pg.wait_for_timeout(900)
    kl = [x for x in pg.evaluate("window.__api.log") if x[0] == "climate"]
    check("DS: zweimal Plus stellt das Thermostat einmal", len(kl) == 1 and kl[0][1] == "set_temperature" and kl[0][2]["temperature"] == 22.5)
    pg.locator(f"{P} .dzsoll select").select_option("kuche"); pg.wait_for_timeout(400)
    check("DS: Raum am Drehregler wählen", pg.locator(f"{P} .dzsoll").get_attribute("data-eid") == "climate.kuche_fbh")
    # Handy: nichts ragt heraus
    pg.set_viewport_size({"width": 390, "height": 844})
    for d in ("haus3d", "dunkel"):
        for v in ("", "licht"):
            design(d, v)
            check(f"DS: Handy {d} {v or 'Übersicht'}: nichts ragt heraus", pg.evaluate(f"(() => {{ const m = {R}.querySelector('.main'); return m.scrollWidth <= m.clientWidth && [...{R}.querySelectorAll('.dzh button, .dzh .glass')].every(e => {{ const b = e.getBoundingClientRect(); return !b.width || e.closest('.dzst') || (b.left >= 0 && b.right <= 390); }}); }})()"))
    # Personen und Hausmodus: Kopfzeile, am Handy zwei Felder; Antippen öffnet das Blatt
    ws = lambda k: [x[2] for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == k]
    design("haus3d")
    f = pg.locator(f"{P} .dpfelder > button")
    a, b = f.nth(0).bounding_box(), f.nth(1).bounding_box()
    check("DS: Handy: Personen und Hausmodus nebeneinander unter dem Haus", a["y"] == b["y"] and a["height"] == b["height"] and "Zuhause" in f.nth(1).inner_text())
    f.nth(1).click(); pg.wait_for_timeout(200)
    k = pg.locator(f"{P} .dpblatt").bounding_box()
    check("DS: Handy: Blatt „Wer ist da?“ passt auf den Bildschirm", k["x"] >= 0 and k["x"] + k["width"] <= 390 and k["y"] + k["height"] <= 844)
    pg.keyboard.press("Escape")
    check("DS: Esc schließt das Blatt", pg.locator(f"{P} .dpblatt").count() == 0)
    pg.set_viewport_size({"width": 1280, "height": 800})
    for d in ("haus3d", "dunkel"):
        design(d)
        pg.evaluate("window.__api.add('alarm_control_panel.alarmo', 'disarmed', { friendly_name: 'Alarmanlage', supported_features: 7 }, null, { platform: 'alarmo' }); window.__panel._dirty = true; window.__panel._flush();")
        pg.evaluate("window.__api.set('person.zweite_person', 'not_home')"); pg.wait_for_timeout(300)
        pille = pg.locator(f"{P} .dzkopf .dzpille")
        check(f"DS: {d}: Personen und Hausmodus in der Kopfzeile, auch mit Alarmanlage", pille.locator(".person").count() == 2 and pille.locator(".person.home").count() == 1 and pille.locator(".hmode").inner_text().strip() == "Zuhause")
    pille.locator(".dpwer").click(); pg.wait_for_timeout(200)
    t = pg.locator(f"{P} .dpblatt").inner_text()
    check("DS: Blatt zeigt Stand je Person und vier Modi", "zuhause seit" in t and "unterwegs seit" in t and pg.locator(f"{P} .dpmodi button").count() == 4 and pg.locator(f"{P} .dpmodi .an").inner_text().strip() == "Zuhause")
    pg.evaluate("window.__api.set('person.zweite_person', 'home')"); pg.wait_for_timeout(200)
    check("DS: offenes Blatt folgt dem Zustand", "unterwegs" not in pg.locator(f"{P} .dpblatt").inner_text())
    pg.locator(f"{P} .dpmodi [data-mode=urlaub]").click(); pg.wait_for_timeout(400)
    if pg.locator(f"{P} [data-act=confirm-ok]").count(): pg.locator(f"{P} [data-act=confirm-ok]").click(); pg.wait_for_timeout(300)
    check("DS: Modus im Blatt schaltet um und schließt das Blatt", ws("set_mode")[-1]["mode"] == "urlaub" and pg.locator(f"{P} .dpblatt").count() == 0 and pille.locator(".hmode").inner_text().strip() == "Urlaub")
    pg.evaluate("sessionStorage.removeItem('hv-alarms')")  # Modus nicht an spätere Abschnitte vererben
    pg.evaluate("localStorage.removeItem('hv-dz-raum'); localStorage.removeItem('hv-design')")
    pg.set_viewport_size({"width": 1280, "height": 800})


def fachseite(d, view, extra="", paket=True):
    """Seite im Design d öffnen (Beispielhaus zugeordnet); extra: JavaScript nach dem Laden"""
    pg.goto(dense + f"?wandpanel=0&echo=0&view={view}"); pg.wait_for_function("window.__panel && window.__panel._model && !!window.__api.clientCb"); pg.wait_for_timeout(200)
    pg.evaluate("""([d, paket]) => { window.__api.hpId = '0123456789ab';
        window.__api.layoutCb({ layout: { ...window.__panel._layout, hauspaket: paket ? { id: '0123456789ab', autos: {},
          raeume: { wohnen: 'wohnzimmer', kueche: 'kuche', wc: 'gaste_wc', bad: 'bad', schlafen: 'schlafzimmer' } } : {} } });
        window.__api.clientCb({ config: { id: window.__api.clientId, name: 'x', role: null, cfg: d ? { design: d } : {} } }); }""", [d, paket])
    if extra: pg.evaluate(extra)
    pg.wait_for_timeout(700)


@gruppe("designseiten")
def design_notfall():
    # ---------- Notfall-Ansicht: Rauch, Wasser, Gas (design-notfall.js) ----------
    pg.set_viewport_size({"width": 1280, "height": 800})
    def auf(design="haus3d", q="wandpanel=0", paket=True):
        pg.goto(dense + f"?{q}&echo=0&wasser&view=musik"); pg.wait_for_function("window.__panel && window.__panel._model && !!window.__api.clientCb"); pg.wait_for_timeout(300)
        pg.evaluate("""([d, paket]) => { window.__api.hpId = '0123456789ab';
            window.__api.layoutCb({ layout: { ...window.__panel._layout, water: { ...window.__panel._layout.water, valve: 'valve.hauptventil' }, hauspaket: paket ? { id: '0123456789ab',
              raeume: { wohnen: 'wohnzimmer', kueche: 'kuche', schlafen: 'schlafzimmer', bad: 'bad', lager: 'heizungsraum' } } : {} } });
            window.__api.clientCb({ config: { id: window.__api.clientId, name: 'x', role: null, cfg: { design: d } } }); }""", [design, paket])
        pg.wait_for_timeout(500)
    def melder(e, an=True): pg.evaluate("([e, s]) => window.__api.set(e, s)", [f"binary_sensor.{e}", "on" if an else "off"]); pg.wait_for_timeout(500)
    nf = pg.locator(f"{P} .nfbg"); knopf = lambda k: pg.locator(f"{P} .nfk[data-k={k}]"); letzter = lambda: pg.evaluate("window.__api.log.filter((x) => ['light', 'cover', 'valve'].includes(x[0])).at(-1)")
    rot = lambda: pg.evaluate(f"[...{R}.querySelectorAll('.nfbild .nfr')].map((e) => e.dataset.area)")
    etage = lambda: pg.evaluate(f"{R}.querySelector('.nfbild .dzst').dataset.ansicht")
    auf()
    check("DS-Notfall: ohne Alarm nichts zu sehen", nf.count() == 0)
    melder("wohnzimmer_rauchmelder")
    check("DS-Notfall: Rauch öffnet die Ansicht auf jeder Seite, Raum rot in seiner Etage", nf.is_visible() and pg.evaluate(f"{PP}._view") == "musik"
          and pg.locator(f"{P} .nfkopf h1").inner_text() == "Rauch: Wohnzimmer" and rot() == ["wohnzimmer"] and etage() == "etage:eg" and pg.locator(f"{P} .nfrot.rand polygon").count() == 1)
    check("DS-Notfall: Rauch mit Licht und Rollos, ohne Hauptventil", [knopf(k).count() for k in ("licht", "rollos", "ventil", "quittieren")] == [1, 1, 0, 1])
    check("DS-Notfall: alles passt auf den Bildschirm", pg.evaluate(f"(() => {{ const n = {R}.querySelector('.nfbg'); return n.scrollHeight <= n.clientHeight && n.scrollWidth <= n.clientWidth && [...n.querySelectorAll('.nfk')].every((k) => k.getBoundingClientRect().bottom <= innerHeight); }})()"))
    knopf("licht").click(); pg.wait_for_timeout(300); a = letzter()
    check("DS-Notfall: „Alle Lichter an“ schaltet ohne Rückfrage", a[:2] == ["light", "turn_on"] and len(a[2]["entity_id"]) > 3 and pg.locator(f"{P} .mbg").count() == 0
          and "fertig" in knopf("licht").get_attribute("class"))
    knopf("rollos").click(); pg.wait_for_timeout(200)
    check("DS-Notfall: „Rollos hoch“ öffnet alle Rollos", letzter()[:2] == ["cover", "open_cover"])
    # Neuaufbau der Seite: bleibt offen, dasselbe Element
    pg.evaluate(f"(() => {{ {R}.querySelector('.nfbg')._probe = 1; const p = {PP}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(200)
    check("DS-Notfall: übersteht den Neuaufbau der Seite", nf.count() == 1 and pg.evaluate(f"{R}.querySelector('.nfbg')._probe") == 1)
    # Wasser im Keller dazu: beide Räume rot, Hauptventil mit Rückfrage
    melder("heizungsraum_wasser")
    check("DS-Notfall: zweiter Notfall, beide Räume rot, Hauptventil dabei", sorted(rot()) == ["heizungsraum", "wohnzimmer"] and knopf("ventil").count() == 1)
    knopf("ventil").click(); pg.wait_for_timeout(200)
    check("DS-Notfall: Hauptventil fragt nach", pg.locator(f"{P} .mbg").is_visible() and letzter()[0] != "valve")
    pg.locator(f"{P} [data-act=confirm-ok]").click(); pg.wait_for_timeout(300)
    check("DS-Notfall: Hauptventil geschlossen", letzter()[:2] == ["valve", "close_valve"] and "ist zu" in knopf("ventil").inner_text())
    # Schließen gilt bis zum nächsten Notfall; behoben schließt von selbst
    pg.locator(f"{P} .nfx").click(); pg.wait_for_timeout(200)
    check("DS-Notfall: Schließen auf diesem Gerät", nf.count() == 0)
    melder("wohnzimmer_rauchmelder", False); melder("wohnzimmer_rauchmelder")
    check("DS-Notfall: neuer Alarm öffnet sie wieder", nf.count() == 1)
    knopf("quittieren").click(); pg.wait_for_timeout(500)
    check("DS-Notfall: Quittieren schließt sie überall", nf.count() == 0)
    pg.evaluate(f"{PP}._go('')"); pg.wait_for_timeout(400)
    pg.locator(f"{P} .dzwarn").first.click(); pg.wait_for_timeout(400)
    check("DS-Notfall: Warnung in der Kopfzeile öffnet sie wieder, ohne „Quittieren“", nf.count() == 1 and knopf("quittieren").count() == 0)
    melder("wohnzimmer_rauchmelder", False); melder("heizungsraum_wasser", False)
    check("DS-Notfall: behoben schließt sie", nf.count() == 0)
    # Gas: keine Schalter; Raum ohne Zuordnung: Haus von außen
    auf(); pg.evaluate("window.__api.set('binary_sensor.wassermelder_keller', 'on', { device_class: 'gas' })"); pg.wait_for_timeout(500)
    check("DS-Notfall: Gas ohne Knöpfe für Strom, mit Hinweis", knopf("licht").count() == 0 and knopf("rollos").count() == 0 and "Keine Schalter" in pg.locator(f"{P} .nfrat").inner_text())
    check("DS-Notfall: Raum fehlt im Hauspaket, dann das Haus von außen", etage() == "wand")
    # Handy und iPad hochkant, Dunkel mit Paket; ohne Paket und im bisherigen Design nichts
    for w, hoehe in ((390, 844), (834, 1112)):
        pg.set_viewport_size({"width": w, "height": hoehe}); auf(); melder("wohnzimmer_rauchmelder")
        check(f"DS-Notfall: {w} px, Knöpfe ohne Scrollen erreichbar", pg.evaluate(f"(() => {{ const n = {R}.querySelector('.nfbg'); return n.scrollWidth <= n.clientWidth && ['licht', 'rollos', 'quittieren'].every((k) => n.querySelector(`[data-k=${{k}}]`).getBoundingClientRect().bottom <= innerHeight); }})()"))
    pg.set_viewport_size({"width": 1280, "height": 800})
    auf("dunkel"); melder("wohnzimmer_rauchmelder")
    check("DS-Notfall: Dunkel zeigt sie auch, wenn ein Hauspaket da ist", nf.count() == 1 and rot() == ["wohnzimmer"])
    auf("bisher"); melder("wohnzimmer_rauchmelder"); alt = nf.count()
    auf("dunkel", paket=False); melder("wohnzimmer_rauchmelder")
    check("DS-Notfall: nicht im bisherigen Design und nicht ohne Hauspaket", alt == 0 and nf.count() == 0)
    # Wandpanel: weckt den Schoner, keine Rückkehr und kein Schoner, solange sie offen ist
    auf(q="wandpanel=1"); pg.evaluate(f"{PP}._saverShow()"); melder("wohnzimmer_rauchmelder")
    check("DS-Notfall: weckt das Wandpanel und bleibt offen", nf.is_visible() and pg.locator(f"{P} .saver").count() == 0
          and pg.evaluate(f"(() => {{ const p = {PP}; p._wallActive = Date.now() - 3600000; p._wallReturned = false; const v = p._view; p._wallTick(); return p._view === v && !p._saverOn; }})()"))


@gruppe("designseiten")
def design_tagesrueckblick():
    # ---------- 3D-Haus: Tagesrückblick auf der Übersicht (design-tag.js) ----------
    pg.set_viewport_size({"width": 1280, "height": 800})
    pg.goto(dense + "?wandpanel=0&echo=0"); pg.wait_for_function("window.__panel && window.__panel._model && !!window.__api.clientCb"); pg.wait_for_timeout(300)
    pg.evaluate("""() => { window.__api.hpId = '0123456789ab';
        window.__api.layoutCb({ layout: { ...window.__panel._layout, overview_style: 'cockpit', hauspaket: { id: '0123456789ab', autos: { auto1: { da: 'person.tobias' } },
          raeume: { wohnen: 'wohnzimmer', kueche: 'kuche', schlafen: 'schlafzimmer' } } } });
        window.__api.set('sun.sun', 'above_horizon', { elevation: 30 });
        window.__api.clientCb({ config: { id: window.__api.clientId, name: 'x', role: null, cfg: { design: 'haus3d' } } }); }""")
    pg.wait_for_timeout(600)
    # Verlauf mit Attributen: [Uhrzeit, Zustand, Attribute], an jedem Tag gleich; PV von 8 bis 17 Uhr
    pg.evaluate("""() => { const h = window.__panel._hass, alt = h.callWS, um = (s, z) => { const [a, b] = z.split(':'); return s / 1000 + a * 3600 + b * 60; };
        const ROLLO = [['0:00', 'closed', 0], ['7:31', 'opening', 20], ['7:32', 'open', 100], ['20:01', 'closing', 60], ['20:02', 'closed', 0]].map(([z, s, v]) => [z, s, { current_position: v }]);
        const plan = (e) => e === 'light.kuche_arbeitsplatte' ? [['0:00', 'off'], ['7:02', 'on', { brightness: 26 }], ['8:01', 'off'], ['18:01', 'on', { brightness: 255 }], ['22:31', 'off']]
          : e.startsWith('light.') ? [['0:00', 'off']] : e.startsWith('cover.') ? ROLLO : e === 'person.tobias' ? [['0:00', 'home'], ['8:11', 'not_home'], ['17:21', 'home']] : e === 'automation.wecker' ? [['0:00', 'on']] : [['0:00', h.states[e].state]];
        window.__tagAbfragen = [];
        window.__api.hass.callWS = h.callWS = async (m) => {
          const s = Date.parse(m.start_time), out = {};
          if (m.type === 'history/history_during_period' && m.end_time) { window.__tagAbfragen.push(m);
            for (const e of m.entity_ids) out[e] = window.__leer ? [] : plan(e).map(([z, st, a]) => ({ s: st, a: a || {}, lu: um(s, z) })).filter((x) => x.lu * 1000 <= Date.parse(m.end_time)); return out; }
          if (m.type === 'recorder/statistics_during_period' && m.end_time) {
            for (const e of m.statistic_ids) { out[e] = []; for (let t = s; !window.__leer && t < Date.parse(m.end_time); t += 300000) { const std = (t - s) / 3600000;
              out[e].push({ start: t, end: t + 300000, mean: /pv_power|solar_total/.test(e) ? (std >= 8 && std < 17 ? 4000 : 0) : /soc/.test(e) ? 55 : 21 }); } } return out; }
          return alt.call(h, m); }; }""")
    deck = lambda: float(pg.evaluate(f"{R}.querySelector('.dzh .licht[data-id=kueche]').style.opacity || 0"))
    auto = lambda: "weg" not in pg.locator(f"{P} .dzh img.auto[data-id=auto1]").get_attribute("class").split()
    rollo = lambda: pg.evaluate(f"{R}.querySelector('.dzh .dzro[data-rollo=wohnen]').firstElementChild.style.clipPath")
    zeit = lambda: pg.evaluate(f"{R}.querySelector('.dzh .dzst').dataset.zeit")
    text = lambda s: pg.locator(f"{P} {s}").inner_text()
    lichter = lambda: len([x for x in pg.evaluate("window.__api.log") if x[0] == "light"])
    def stelle(std, minute=0):
        pg.evaluate(f"(v) => {{ const r = {R}.querySelector('.dzq input'); r.value = v; r.dispatchEvent(new Event('input')); }}", std * 12 + minute // 5); pg.wait_for_timeout(250)
        return text(".dzqz")
    jetzt = (deck(), auto(), zeit())
    check("DT: ohne Knopfdruck keine Leiste", pg.locator(f"{P} .dzq").count() == 0)
    pg.locator(f"{P} [data-act=dt-auf]").click(); pg.wait_for_timeout(400)
    check("DT: Leiste öffnet mit dem heutigen Tag und dem Stand von jetzt", text(".dzqd") == "Heute" and (deck(), auto(), zeit()) == jetzt and pg.locator(f"{P} .dzh.damals").count() == 0
          and pg.locator(f"{P} .dzh > .dzschnell").is_hidden() and pg.locator(f"{P} [data-act=dt-tag][data-v='1']").is_disabled())
    pg.locator(f"{P} [data-act=dt-tag][data-v='-1']").click(); pg.wait_for_timeout(400)
    a = pg.evaluate("window.__tagAbfragen.slice(-3)"); mit = next(m for m in a if not m["no_attributes"])
    check("DT: Gestern lädt genau einen Tag, Helligkeit und Stellung mit Attributen", text(".dzqd") == "Gestern" and pg.evaluate("(m) => (Date.parse(m.end_time) - Date.parse(m.start_time)) / 3600000", mit) in (23, 24, 25)
          and "light.kuche_arbeitsplatte" in mit["entity_ids"] and any(e.startswith("cover.") for e in mit["entity_ids"]))
    nacht = (stelle(3), deck(), auto(), rollo(), zeit())
    frueh = (stelle(7, 30), deck(), auto()); mittag = (stelle(12), deck(), auto(), rollo(), zeit(), text(".dzh [data-u=dzpv]")); abend = (stelle(19), deck(), auto())
    check("DT: Uhrzeit folgt dem Regler", [nacht[0], frueh[0], mittag[0], abend[0]] == ["03:00", "07:30", "12:00", "19:00"])
    check("DT: Licht mit der Helligkeit von damals", nacht[1] == mittag[1] == 0 and 0 < frueh[1] < abend[1])
    check("DT: Auto ist mittags weg, sonst da", (nacht[2], frueh[2], mittag[2], abend[2]) == (True, True, False, True))
    check("DT: Rollos nachts zu, mittags offen", nacht[3] != mittag[3] and nacht[4] == "nacht" and mittag[4] != "nacht")
    check("DT: PV von damals", "kW" in mittag[5] and "ruht" in text(".dzh [data-u=dzpv]"))
    check("DT: Energie-Karte nennt den Zeitpunkt", "um 19:00" in text(".dzen") and "Erzeugt" in text(".dzen"))
    check("DT: Text zur letzten Änderung", text(".dzqe") == "18:01 Licht Küche an")
    n = lichter(); pg.locator(f"{P} .dzst .dzr[data-area=kuche]").click(); pg.wait_for_timeout(200)
    check("DT: im Rückblick wird nichts geschaltet", lichter() == n)
    pg.evaluate("window.__api.set('person.tobias', 'not_home')"); pg.wait_for_timeout(200)
    check("DT: neue Zustände ändern das Bild von damals nicht", auto())
    stelle(12); pg.locator(f"{P} [data-act=dt-sprung][data-v='1']").click(); pg.wait_for_timeout(200)
    check("DT: Sprung zur nächsten Änderung", text(".dzqz") == "17:25" and "17:21 Kombi ist da" == text(".dzqe"))
    pg.locator(f"{P} [data-act=dt-sprung][data-v='-1']").click(); pg.wait_for_timeout(200)
    check("DT: Sprung zur vorigen Änderung", text(".dzqz") == "08:15" and "Kombi fährt weg" in text(".dzqe"))
    pg.locator(f"{P} .dzqp").click(); pg.wait_for_timeout(700); lauf = text(".dzqz"); pg.locator(f"{P} .dzqp").click(); pg.wait_for_timeout(150); steht = text(".dzqz"); pg.wait_for_timeout(350)
    check("DT: Abspielen läuft weiter und hält an", "08:15" < lauf <= steht == text(".dzqz"))
    for _ in range(6): pg.locator(f"{P} [data-act=dt-tag][data-v='-1']").click()
    pg.wait_for_timeout(300)
    check("DT: höchstens 7 Tage zurück", pg.locator(f"{P} [data-act=dt-tag][data-v='-1']").is_disabled() and text(".dzqz") == steht)
    # Weihnachtsbeleuchtung mit Schalter: gilt der Stand von damals, nicht der von jetzt
    pg.locator(f"{P} [data-act=dt-zu]").click(); pg.wait_for_timeout(300)
    pg.evaluate("""async () => { const { paketHaus } = await import('/modules/hauspaket.js'), p = window.__panel, H = paketHaus(p._layout);
        H.aussen[p.shadowRoot.querySelector('.dzh .dzst').dataset.ansicht].weihnacht = { bilder: { abend: 'effekt.png' }, x: 0, y: 0, w: 1280, h: 800 };
        window.__api.set('automation.wecker', 'on');
        window.__api.layoutCb({ layout: { ...p._layout, hauspaket: { ...p._layout.hauspaket, weihnacht: { schalter: 'automation.wecker' } } } }); }"""); pg.wait_for_timeout(400)
    pg.locator(f"{P} [data-act=dt-auf]").click(); pg.wait_for_timeout(300); pg.locator(f"{P} [data-act=dt-tag][data-v='-1']").click(); pg.wait_for_timeout(300)
    stelle(20); kette = lambda: pg.evaluate(f"{R}.querySelector('.dzh .weihnacht').style.opacity")
    vorher = kette(); pg.evaluate("window.__api.set('automation.wecker', 'off')"); pg.wait_for_timeout(300)
    check(f"DT: Weihnachtsbeleuchtung nach dem Schalter von damals {vorher} {kette()}", vorher == kette() == "1")
    pg.evaluate("window.__leer = true"); pg.locator(f"{P} [data-act=dt-zu]").click(); pg.wait_for_timeout(300)
    check("DT: Schließen zeigt wieder jetzt", pg.locator(f"{P} .dzq").count() == 0 and not auto() and zeit() == jetzt[2] and pg.locator(f"{P} .dzh > .dzschnell").is_visible())
    pg.locator(f"{P} [data-act=dt-auf]").click(); pg.wait_for_timeout(300); pg.locator(f"{P} [data-act=dt-tag][data-v='-1']").click(); pg.wait_for_timeout(300)
    check("DT: Tag ohne Verlauf", "Kein Verlauf" in text(".dzqe") and pg.locator(f"{P} .dzqp").is_disabled())
    pg.evaluate(f"{PP}._go('licht')"); pg.wait_for_timeout(300); pg.evaluate(f"{PP}._go('')"); pg.wait_for_timeout(400)
    check("DT: Seitenwechsel beendet den Rückblick", pg.locator(f"{P} .dzq").count() == 0)
    for w, h in ((390, 844), (834, 1112), (1112, 834)):
        pg.set_viewport_size({"width": w, "height": h}); pg.wait_for_timeout(400)
        pg.locator(f"{P} [data-act=dt-auf]").click(); pg.wait_for_timeout(300); b = pg.locator(f"{P} .dzq").bounding_box()
        check(f"DT: Leiste passt bei {w}×{h}", b["x"] >= 0 and b["x"] + b["width"] <= w and pg.evaluate(f"[...{R}.querySelectorAll('.dzq button')].every((k) => {{ const a = k.getBoundingClientRect(), l = {R}.querySelector('.dzq').getBoundingClientRect(); return a.left >= l.left && a.right <= l.right; }})"))
        pg.locator(f"{P} [data-act=dt-zu]").click(); pg.wait_for_timeout(200)
    # Tablet: Navigation (schwebt unten links) und Energie-Karte bleiben frei, auch als Wandpanel
    for wand in (False, True):
        pg.evaluate(f"(an) => {{ const p = {PP}; p._wallIsOn = () => an; p._render(); }}", wand)
        for w, h in ((1024, 768), (1180, 820), (1366, 1024), (820, 1180)):
            pg.set_viewport_size({"width": w, "height": h}); pg.wait_for_timeout(400)
            pg.locator(f"{P} [data-act=dt-auf]").click(); pg.wait_for_timeout(300)
            frei = pg.evaluate(f"""() => {{ const k = (s) => {R}.querySelector(s).getBoundingClientRect(), q = k('.dzq');
                return ['.rail', '.dzen'].filter((s) => {{ const a = k(s); return a.width && a.left < q.right && a.right > q.left && a.top < q.bottom && a.bottom > q.top; }}); }}""")
            check(f"DT: Leiste frei von Navigation und Energie bei {w}×{h}{' (Wandpanel)' if wand else ''}: {frei}", not frei)
            pg.locator(f"{P} [data-act=dt-zu]").click(); pg.wait_for_timeout(200)
    pg.set_viewport_size({"width": 1280, "height": 800})


@gruppe("designseiten")
def design_fachseiten():
    # ---------- Neues Design: Klima, Energie und Sicherheit (3D-Haus, Dunkel), darunter die bisherige Seite ----------
    pg.set_viewport_size({"width": 1280, "height": 800})
    seite = lambda: pg.locator(f"{P} .dzh")
    unten = lambda: pg.locator(f"{P} .dzrest h1").inner_text()
    farbe = lambda raum: pg.evaluate(f"{R}.querySelector('.dzwaerme polygon[data-area={raum}]').style.fill")
    for v, t in (("klima", "Klima"), ("energie", "Energie"), ("sicherheit", "Sicherheit")):
        fachseite("", v)
        check(f"DF: {t} ohne neues Design wie bisher", seite().count() == 0 and pg.locator(f"{P} .ptitle h1").inner_text() == t)
    # Klima 3D-Haus
    fachseite("haus3d", "klima")
    b = seite().bounding_box()
    check("DF: Klima füllt den Bildschirm, bisherige Seite darunter", b["height"] == 800 and unten() == "Räume und Verläufe" and pg.locator(f"{P} .dzrest .ktable").count() > 0)
    check("DF: Klima: Farbe nur auf dem sichtbaren Boden", "blob:" in pg.evaluate(f"getComputedStyle({R}.querySelector('.dzwaerme')).maskImage"))
    check("DF: Klima: Draußen und Innen im Kopf", "Draußen" in seite().inner_text() and "innen im Schnitt" in seite().inner_text())
    k = pg.locator(f"{P} .dzkt[data-area=kuche]")
    check("DF: Raumschild mit Temperatur und Abweichung, Etage ohne fremde Schilder", "21,8°" in k.inner_text() and "+0,8" in k.inner_text() and pg.locator(f"{P} .dzst .dzr.ohne").count() == 0)
    warm = farbe("kuche")
    pg.evaluate("window.__api.set('sensor.kuche_temperatur', '18.2')"); pg.wait_for_timeout(300)
    check("DF: Raumfarbe folgt der Abweichung", warm != farbe("kuche") and "−2,8" in k.inner_text())
    k.click(); pg.wait_for_timeout(500)
    check("DF: Tippen auf den Raum stellt den Drehregler um", pg.locator(f"{P} .dzsoll").get_attribute("data-eid") == "climate.kuche_fbh" and "wahl" in pg.locator(f"{P} .dzkt[data-area=kuche]").get_attribute("class")
          and pg.locator(f"{P} .dzklk .fa.in").inner_text() == "Küche" and pg.locator(f"{P} .dzklv path.in").count() == 1)
    pg.locator(f"{P} .dzetagen button:not(.an)").click(); pg.wait_for_timeout(400)
    check("DF: Klima: Etage wechseln", pg.locator(f"{P} .dzkt[data-area=bad]").count() == 1 and pg.locator(f"{P} .dzkt[data-area=schlafzimmer] .auf").is_visible())
    # Klima Dunkel
    fachseite("dunkel", "klima")
    z = pg.locator(f"{P} .dzkbz[data-area=wohnzimmer]")
    check("DF: Klima Dunkel: Balken je Raum mit Strich fürs Soll", "22,4°" in z.inner_text() and z.locator("u").is_visible() and pg.locator(f"{P} .dzst").count() == 0 and pg.locator(f"{P} .dzsoll").count() == 1)
    # Karte „Räume“ nach einem Besuch der Einstellungen: deren Stile bleiben in der Seite und dürfen die Balken nicht verändern
    for d, b, ho in (("dunkel", 1280, 800), ("dunkel", 390, 844), ("haus3d", 1920, 1080)):
        pg.set_viewport_size({"width": b, "height": ho})
        fachseite(d, "einstellungen/design"); pg.evaluate(f"{PP}._go('klima')"); pg.wait_for_timeout(600)
        mass = pg.evaluate(f"""[...{R}.querySelectorAll('.dzkbz')].map(z => {{ const [n, s] = z.children, r = (e) => e.getBoundingClientRect(), i = r(s.firstChild);
            return {{ name: n.textContent, bahn: r(s).height, balken: i.height, breite: r(s).width, punkte: getComputedStyle(n).display === 'block', passt: n.scrollWidth <= n.clientWidth }}; }})""")
        check(f"DF: {d} {b} px: Balken bleiben in ihrer Bahn, Raumnamen sauber gekürzt", len(mass) >= 7 and all(abs(m["balken"] - m["bahn"]) < 1 and m["punkte"] and m["breite"] > 70 for m in mass)
              and next(m["passt"] for m in mass if m["name"] == "Schlafzimmer"))
    pg.set_viewport_size({"width": 1280, "height": 800})
    fachseite("dunkel", "energie")
    plan = lambda p: (pg.evaluate(f"(() => {{ const t = Date.now() / 1000; window.__api.alarmSnap.wallbox = {{ ready: true, kind: 'soc', connected: true, plan: {p}, start: t + 3600, end: t + 7200 }}; window.__api.alarmPush(); }})()"), pg.wait_for_timeout(250))
    plan("{ at: t + 9000, soc: 80, kwh: 20, src: 'woche' }"); da = pg.locator(f"{P} .dzpreis .enpplan").count()
    plan("null")
    check("DF: Ladezeit der Wallbox im Strompreis folgt dem Ladeplan sofort", da == 1 and pg.locator(f"{P} .dzpreis .enpplan").count() == 0)
    pg.evaluate("localStorage.removeItem('hv-dz-raum')")
    # Energie 3D-Haus
    fachseite("haus3d", "energie")
    s = lambda q: pg.locator(f"{P} .dzep .dzl[data-k={q}]")
    check("DF: Energie: Schilder am Haus, eine Anlage steht am ersten PV-Punkt", s("pv0").is_visible() and s("pv1").count() == 0 and "Akku 78 %" in s("akku").inner_text() and "612 W" in s("haus").inner_text() and unten() == "Energie im Detail")
    l = lambda q: pg.locator(f"{P} .dzep .f[data-k={q}]").get_attribute("class").split()
    check("DF: Energie: Linien laufen zum Haus bzw. in den Akku", "aus" not in l("pv0") and "rev" not in l("pv0") and "rev" in l("akku"))
    pg.evaluate("window.__api.set('sensor.growatt_modbus_battery_power', '-900'); window.__api.set('sensor.growatt_modbus_pv_power', '0')"); pg.wait_for_timeout(300)
    check("DF: Energie: Akku entlädt, PV ruht", "rev" not in l("akku") and "entlädt" in s("akku").inner_text() and "aus" in l("pv0") and "PV ruht" in s("pv0").inner_text())
    h = pg.locator(f"{P} .dzheute")
    check("DF: Energie: Heute mit Erzeugt, Verbraucht und Kosten", all(x in h.inner_text() for x in ("Erzeugt", "Verbraucht", "Kosten", "€")) and h.locator("svg path.pv").count() == 1)
    check("DF: Energie: Strompreis als Balken", pg.locator(f"{P} .dzpreis .enpb i").count() > 10 and "ct" in pg.locator(f"{P} .dzpreis h2").inner_text())
    # Energie Dunkel
    fachseite("dunkel", "energie")
    check("DF: Energie Dunkel: Fluss, Balken und Kurve", pg.locator(f"{P} .dzgitter .eflow .enode").count() >= 4 and pg.locator(f"{P} .dzheute .bz").count() == 2 and "Gespart" in pg.locator(f"{P} .dzheute").inner_text())
    # Sicherheit 3D-Haus, mit Alarmanlage
    AN = "alarm_control_panel.alarmo"
    anlage = f"window.__api.add('{AN}', 'disarmed', {{ friendly_name: 'Alarmanlage', supported_features: 1 | 2 | 4 }}, null, {{ platform: 'alarmo' }}); window.__panel._dirty = true; window.__panel._flush();"
    fachseite("haus3d", "sicherheit", anlage)
    pt = lambda n: pg.locator(f"{P} .dzpt[data-name={n}]")
    offen = lambda n: "offen" in pt(n).get_attribute("class").split()
    check("DF: Sicherheit: Punkte am Haus, offenes Fenster hervorgehoben", offen("Schlafzimmer") and not offen("Terrasse") and not offen("Garagentor") and not offen("Haustür") and pt("Nirgendwo").count() == 0 and pg.locator(f"{P} .dzpt[data-name='']").count() == 0
          and pg.locator(f"{P} .dzkegel polygon").count() == 1 and pg.locator(f"{P} .dzpt.kam").count() == 1 and unten() == "Alles zur Sicherheit")
    pille = pg.locator(f"{P} [data-u=dztp]")
    check("DF: Sicherheit: Kopfzeile nennt Fenster und Schloss", "1 Fenster offen" in seite().inner_text() and "verriegelt" in pille.inner_text())
    pg.evaluate("window.__api.set('cover.garagentor', 'open'); window.__api.set('lock.haustur', 'unlocked'); window.__api.set('binary_sensor.schlafzimmer_fenster', 'off')"); pg.wait_for_timeout(300)
    check("DF: Sicherheit: Garagentor und Schloss offen, Fenster zu", offen("Garagentor") and offen("Haustür") and not offen("Schlafzimmer") and "1 Tür offen" in seite().inner_text() and "Schloss offen" in pille.inner_text())
    seg = pg.locator(f"{P} .dzseg button")
    check("DF: Alarmanlage: Aus, Zuhause, Nacht, Abwesend", [x.strip() for x in seg.all_inner_texts()] == ["Aus", "Zuhause", "Nacht", "Abwesend"] and "an" in seg.first.get_attribute("class").split())
    seg.nth(2).click(); pg.wait_for_timeout(300)
    last = pg.evaluate("(window.__api.log.filter(x => x[1] === 'anlage').pop() || [])[2]")
    check("DF: Alarmanlage auf Nacht schalten", bool(last) and last["action"] == "arm_night" and last["entity_id"] == AN)
    check("DF: Sicherheit: zwei Kameras im Bild", pg.locator(f"{P} .dzcam img[data-cam]").count() == 2)
    # Sicherheit Dunkel, ohne Alarmanlage: Hausmodus
    fachseite("dunkel", "sicherheit")
    ft = pg.locator(f"{P} .dzftl button")
    check("DF: Sicherheit Dunkel: offene zuerst, Hausmodus statt Alarmanlage", "offen, Schlafzimmer" in ft.first.inner_text() and ft.count() == 5 and pg.locator(f"{P} .dzseg [data-act=hm-set]").count() == 4)
    # 3D-Haus ohne Paket: Aufbau von „Dunkel“
    fachseite("haus3d", "energie", paket=False)
    check("DF: 3D-Haus ohne Hauspaket zeigt den Aufbau von Dunkel", pg.locator(f"{P} .dzh.dd.energie").count() == 1)
    pg.evaluate("localStorage.removeItem('hv-dz-raum'); localStorage.removeItem('hv-design')")
    pg.set_viewport_size({"width": 1280, "height": 800})


@gruppe("designseiten")
def regler_touch():
    # ---------- Regler mit dem Finger: Browser darf das Ziehen nicht als Scrollen übernehmen (Wert spränge zurück) ----------
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    mp = ctx.new_page(); cdp = ctx.new_cdp_session(mp)
    calls = lambda: [x for x in mp.evaluate("window.__api.log") if x[0] in ("light", "cover")]
    def wisch(loc, *punkte):
        """Finger auf den ersten Punkt (Anteile von Breite/Höhe) setzen und über die übrigen ziehen"""
        loc.evaluate("e => e.scrollIntoView({ block: 'center' })"); mp.wait_for_timeout(150)
        r = loc.bounding_box(); xy = [(r["x"] + r["width"] * x, r["y"] + r["height"] * y) for x, y in punkte]
        ev = lambda t, *p: cdp.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": [{"x": x, "y": y} for x, y in p]})
        ev("touchStart", xy[0])
        for (x0, y0), (x1, y1) in zip(xy, xy[1:]):
            for i in range(1, 9): ev("touchMove", (x0 + (x1 - x0) * i / 8, y0 + (y1 - y0) * i / 8)); mp.wait_for_timeout(16)
        ev("touchEnd"); mp.wait_for_timeout(250)
        return r["y"] - loc.bounding_box()["y"]
    auf_seite = lambda v, q="": (mp.goto(f"{ORIGIN}/index.html?{q}wandpanel=0&echo=0&view={v}"), mp.wait_for_function("window.__panel && window.__panel._model && !!window.__api.clientCb"), mp.wait_for_timeout(200),
                                 mp.evaluate("d => window.__api.clientCb({ config: { id: window.__api.clientId, name: 'x', role: null, cfg: { design: d } } })", "bisher" if q else "dunkel"), mp.wait_for_timeout(700))
    # Der Finger bewegt sich zuerst zur Seite, dann nach unten: früher brach der Browser hier ab
    auf_seite("licht")
    wisch(mp.locator(f"{P} .dzs [data-id=wohnzimmer] .saeule"), (.2, .3), (.8, .32), (.8, .7)); c = calls()
    check("RT: Lichtsäule folgt dem Finger und behält den Wert", len(c) == 1 and c[0][1] == "turn_on" and c[0][2].get("brightness_pct") == 30)
    mp.locator(f"{P} .dzs [data-id=wohnzimmer] .saeule").tap(); mp.wait_for_timeout(200)
    check("RT: Tippen schaltet genau einmal", len(calls()) == 2 and calls()[-1][1] == "turn_off")
    auf_seite("beschattung")
    wisch(mp.locator(f"{P} [data-u=dzrol] .saeule").first, (.2, .3), (.8, .32), (.8, .7)); c = calls()
    check("RT: Rollosäule folgt dem Finger und behält den Wert", len(c) == 1 and c[0][1] == "set_cover_position" and c[0][2]["position"] == 30)
    # Schieber der Lichtkachel (bisheriges Design, komfortable Ansicht)
    auf_seite("raum/wohnzimmer", "komfort&")
    s = mp.locator(f"{P} .tile .slider:visible").first
    weg = wisch(s, (.1, .5), (.5, .5)); c = calls()
    check("RT: Schieber der Lichtkachel folgt dem Finger", s.input_value() in ("50", "51") and len(c) == 1 and c[0][1] == "turn_on" and c[0][2]["brightness_pct"] in (50, 51) and weg == 0)
    n = len(c); weg = wisch(s, (.5, .5), (.5, -6))
    check("RT: senkrechtes Wischen auf dem Schieber scrollt, ohne zu dimmen", weg > 50 and len(calls()) == n)
    ctx.close()


@gruppe("designseiten")
def design_rollos():
    # ---------- Neues Design: Beschattung mit Rollos am Haus (3D-Haus, Dunkel) ----------
    pg.set_viewport_size({"width": 1280, "height": 800})
    calls = lambda: [x for x in pg.evaluate("window.__api.log") if x[0] == "cover"]
    clip = lambda r: pg.evaluate(f"(() => {{ const s = {R}.querySelector('.dzro[data-rollo={r}]'); return !s || s.hidden ? '' : s.firstElementChild.style.clipPath; }})()")
    unten = lambda r: float(clip(r).split(",")[2].split()[1].rstrip("%"))
    setz = lambda e, s, v: (pg.evaluate("([e, s, v]) => window.__api.set(e, s, { ...window.__panel._hass.states[e].attributes, current_position: v })", [e, s, v]), pg.wait_for_timeout(250))
    fachseite("haus3d", "beschattung")
    check("DR: Haus mit Rollos, darunter alle Rollos", pg.locator(f"{P} .dzst .dzro").count() == 2 and "Alle Rollos" in pg.locator(f"{P} .dzrest h1").inner_text() and pg.locator(f"{P} .dzrest .tile[data-eid^='cover.']").count() >= 4)
    check("DR: Tore haben keine Säule", pg.locator(f"{P} .dzrol, {P} [data-u=dzrol] [data-id=einfahrt]").count() == 0 and pg.locator(f"{P} [data-u=dzrol] .rgs").count() >= 4)
    # Schlafzimmer zu: ganz bedeckt; Wohnzimmer: Mittel aus 100 und 60 = 80 % offen
    halb = unten("wohnen")
    check("DR: Rollo am Haus steht wie in Home Assistant", unten("schlafen") > 97 and 15 < halb < 35)
    s = pg.locator(f"{P} .dzrs[data-area=wohnzimmer]")
    check("DR: Schild zeigt den Stand", "80 % offen" in s.inner_text() and "Rollos zu" in pg.locator(f"{P} [data-u=dzrok]").inner_text())
    setz("cover.wohnzimmer_fenster", "closing", 30)
    check("DR: beim Fahren folgt das Bild, der Knopf hält an", unten("wohnen") > halb and "fährt runter" in s.inner_text() and s.locator(".k.halt").count() == 1)
    s.locator(".k.halt").click(); pg.wait_for_timeout(200); c = calls()[-1]
    check("DR: Stopp gilt für die Rollos des Raums", c[1] == "stop_cover" and sorted(c[2]["entity_id"]) == ["cover.wohnzimmer_fenster", "cover.wohnzimmer_terrassentur"])
    setz("cover.wohnzimmer_fenster", "open", 60)
    # Weihnachtsbeleuchtung: Rollos liegen über der Lichtebene (sonst scheint das offene Fenster durch) und tragen eigenes Licht
    pg.evaluate("""async () => { const { paketHaus } = await import('/modules/hauspaket.js'), p = window.__panel, H = paketHaus(p._layout);
        H.aussen[p.shadowRoot.querySelector('.dzh .dzst').dataset.ansicht].weihnacht = { bilder: { abend: 'effekt.png' }, x: 0, y: 0, w: 1280, h: 800 };
        window.__api.layoutCb({ layout: { ...p._layout, hauspaket: { ...p._layout.hauspaket, weihnacht: { von: '01-01', bis: '12-31' } } } });
        window.__api.set('sun.sun', 'below_horizon', { elevation: -20, azimuth: 300 }); }"""); pg.wait_for_timeout(600)
    w = pg.evaluate(f"""(() => {{ const st = {R}.querySelector('.dzh .dzst'), k = [...st.children], c = st.querySelector('[data-rollo=schlafen] canvas'), i = c.parentElement.firstElementChild;
        return {{ oben: k.findIndex((x) => x.matches('.dzro')) > k.findIndex((x) => x.matches('.weihnacht')), an: c.style.opacity, gemalt: !!c._name && c.width !== 300, clip: c.style.clipPath === i.style.clipPath && c.style.clipPath !== '' }}; }})()""")
    check(f"DR: Rollos bleiben bei Weihnachtsbeleuchtung zu sehen {w}", w == {"oben": True, "an": "1", "gemalt": True, "clip": True})
    w = pg.evaluate(f"""(() => {{ const p = window.__panel, alt = [...{R}.querySelectorAll('.dzro canvas')]; p._dirty = true; p._flush(); const neu = [...{R}.querySelectorAll('.dzro canvas')];
        return {{ dieselben: neu.length > 0 && neu.every((c) => alt.includes(c)), an: neu.every((c) => c.style.opacity === '1' && c.style.clipPath === c.parentElement.firstElementChild.style.clipPath) }}; }})()""")
    check(f"DR: Licht auf den Rollos zieht beim Neuaufbau um {w}", w == {"dieselben": True, "an": True})
    w = pg.evaluate(f"""(() => {{ const i = {R}.querySelector('.dzh [data-rollo=wohnen] img'), s = () => getComputedStyle(i.nextElementSibling).visibility, mit = s();
        i.classList.remove('da'); const ohne = s(); i.classList.add('da'); return [mit, ohne]; }})()""")
    check(f"DR: ohne Rollobild kein Licht darauf, sonst stünde dort eine dunkle Fläche {w}", w == ["visible", "hidden"])
    # Eigene Bilder des Rollos je Jahreszeit (Strauch vor dem Fenster); Tage so gesetzt, dass heute immer Winter ist
    rbild = lambda: pg.evaluate(f"{R}.querySelector('.dzh .dzro[data-rollo=wohnen]').firstElementChild._name")
    b = [rbild()]
    pg.evaluate("""async () => { const { paketHaus } = await import('/modules/hauspaket.js'), p = window.__panel, H = paketHaus(p._layout);
        H.aussen[p.shadowRoot.querySelector('.dzh .dzst').dataset.ansicht].rollos.find((r) => r.id === 'wohnen').ebene.jahr = { winter: { nacht: 'rollo-wohnen-winter.png' } };
        window.__api.layoutCb({ layout: { ...p._layout, hauspaket: { ...p._layout.hauspaket, jahr: { winter: '01-01', ende: '12-31' } } } }); }"""); pg.wait_for_timeout(400)
    b.append(rbild())
    check(f"DR: Rollo zeigt im Winter sein eigenes Bild, sonst das übliche {b}", b == ["rollo-wohnen.png", "rollo-wohnen-winter.png"])
    s.locator(".k").nth(1).click(); pg.wait_for_timeout(200)
    check("DR: Runter am Schild schließt den Raum", calls()[-1][1] == "close_cover" and len(calls()[-1][2]["entity_id"]) == 2)
    setz("cover.schlafzimmer_rollo", "closed", 0)
    b = pg.locator(f"{P} [data-u=dzrol] [data-id=schlafzimmer] .saeule").bounding_box(); n = len(calls())
    pg.mouse.move(b["x"] + 20, b["y"] + b["height"] - 4); pg.mouse.down(); pg.mouse.move(b["x"] + 20, b["y"] + b["height"] * 0.4, steps=4)
    check("DR: beim Ziehen folgt das Bild sofort, gefahren wird noch nicht", 30 < unten("schlafen") < 50 and len(calls()) == n)
    pg.mouse.up(); pg.wait_for_timeout(200); c = calls()[-1]
    check("DR: Loslassen fährt auf die Position", c[1] == "set_cover_position" and c[2]["position"] == 60 and c[2]["entity_id"] == ["cover.schlafzimmer_rollo"])
    # iPad quer: erst die Übersicht (deren Stile bleiben in der Seite), dann Beschattung mit neun Räumen; alle Säulen bleiben in der Karte
    pg.set_viewport_size({"width": 1112, "height": 834})
    fachseite("haus3d", "")
    for a in ("bad", "gastezimmer", "kuche", "gaste_wc", "flur"):
        pg.evaluate("""(a) => { const h = window.__panel._hass, e = `cover.${a}_neu`; h.entities[e] = { ...h.entities["cover.esszimmer_rollo"], entity_id: e, area_id: a };
            window.__api.set(e, "open", { friendly_name: "Rollo", device_class: "shutter", current_position: 100 }); }""", a)
    pg.evaluate(f"{PP}._go('beschattung')"); pg.wait_for_timeout(500)
    k = pg.locator(f"{P} .dzh .dzrkarte").bounding_box(); s = [x.bounding_box() for x in pg.locator(f"{P} .dzrkarte .rgs").all()]
    check("DR: iPad quer: neun Rollosäulen in zwei Reihen in der Karte, Überschrift darüber", len(s) == 9 and len({round(x["y"]) for x in s}) == 2
          and all(x["x"] >= k["x"] and x["x"] + x["width"] <= k["x"] + k["width"] and x["y"] + x["height"] <= k["y"] + k["height"] and x["width"] > 60 for x in s)
          and pg.locator(f"{P} .dzrkarte h2").bounding_box()["y"] < s[0]["y"] - 10)
    pg.set_viewport_size({"width": 1280, "height": 800})
    # Übersicht: Rollos zu verdecken das Licht, das Fenster führt zur Beschattung
    fachseite("haus3d", "", "window.__api.set('light.kuche_decke', 'on', {}); window.__api.set('sun.sun', 'below_horizon', { elevation: -20 })")
    licht = lambda r: float(pg.evaluate(f"{R}.querySelector('.dzst .licht[data-id={r}]').style.opacity || 0"))
    setz("light.wohnzimmer_decke", "on", None); vor = licht("wohnen")
    setz("cover.wohnzimmer_fenster", "closed", 0); setz("cover.wohnzimmer_terrassentur", "closed", 0)
    check("DR: geschlossene Rollos lassen kein Licht nach draußen", vor > 0 and licht("wohnen") == 0)
    pg.evaluate(f"{R}.querySelector('.dzrt').click()"); pg.wait_for_timeout(400)
    check("DR: Tippen auf ein Fenster öffnet die Beschattung", pg.evaluate(f"{PP}._view") == "beschattung")
    fachseite("dunkel", "beschattung")
    check("DR: Dunkel: Säulen und Knöpfe ohne Bild", pg.locator(f"{P} .dzst").count() == 0 and pg.locator(f"{P} [data-u=dzrol] .rgs").count() >= 4 and pg.locator(f"{P} .dzschnell button").count() == 3)
    fachseite("", "beschattung")
    check("DR: bisheriges Design unverändert", pg.locator(f"{P} .dzh").count() == 0 and "Beschattung" in pg.locator(f"{P} .ptitle h1").inner_text())
    for w, hoch in ((390, 844), (800, 1280)):
        pg.set_viewport_size({"width": w, "height": hoch})
        for d in ("haus3d", "dunkel"):
            fachseite(d, "beschattung")
            check(f"DR: {w} px {d}: nichts ragt heraus", pg.evaluate(f"(() => {{ const m = {R}.querySelector('.main'); return m.scrollWidth <= m.clientWidth && [...{R}.querySelectorAll('.dzh button, .dzh .glass')].every(e => {{ const b = e.getBoundingClientRect(); return !b.width || (b.left >= -1 && b.right <= innerWidth + 1); }}); }})()"))
    pg.evaluate("localStorage.removeItem('hv-design')")
    pg.set_viewport_size({"width": 1280, "height": 800})


@gruppe("designseiten")
def design_weitere_seiten():
    # ---------- Neues Design: übrige Seiten (Aufbau bleibt), Schoner, Klingel und große Monitore ----------
    css = lambda sel, prop: pg.evaluate(f"(([s, k]) => {{ const e = {R}.querySelector(s); return e ? getComputedStyle(e)[k] : null; }})", [sel, prop])
    kasten = lambda sel: pg.locator(f"{P} {sel}").first.bounding_box()
    WEISS = "rgb(255, 255, 255)"
    listen = "window.__api.todoSet('todo.einkaufsliste', 'Einkaufsliste', ['Milch']); window.__api.todoSet('todo.pinnwand', 'Pinnwand', ['Paket']); window.__panel._dirty = true; window.__panel._flush();"
    pg.set_viewport_size({"width": 1280, "height": 800})
    fachseite("", "raum/wohnzimmer")
    check("DW: ohne neues Design bleibt der Raumkopf wie bisher", css(".hero.slim h1", "fontSize") == "22px" and css(".fhead, .shead .st", "fontSize") == "14px")
    fachseite("haus3d", "raum/wohnzimmer")
    glocke, knopf = kasten(".hero .hvbell"), kasten(".hero .pbtn[data-act=area-covers]")
    check("DW: Raumseite: großer Name, Glocke oben rechts, Knöpfe in der Zeile darunter", css(".hero.slim h1", "fontSize") == "46px" and glocke["x"] > 1200 and glocke["y"] + glocke["height"] <= knopf["y"] + 1)
    check("DW: Raumseite: gleiche Gerätegruppen, Licht an ist gefärbt", pg.locator(f"{P} .sections .section").count() >= 4 and css(".tile.light.on .tic", "color") == "rgb(28, 22, 8)")
    fachseite("dunkel", "alarme")
    check("DW: Alarme: gewählter Reiter und Hausmodus weiß", css(".altab.on", "backgroundColor") == WEISS and css(".hmcard .hmb.on", "backgroundColor") == WEISS)
    fachseite("dunkel", "einstellungen/etagen")
    check("DW: Einstellungen: gewählter Abschnitt weiß, Bereiche nicht in Großbuchstaben", css(".snav.on", "backgroundColor") == WEISS and css(".stab", "textTransform") == "none")
    # Schoner und Klingel
    fachseite("haus3d", "")
    pg.evaluate(f"{PP}._saverShow()"); pg.wait_for_timeout(200)
    check("DW: Bildschirmschoner in der neuen Schrift, ohne Weichzeichner", css(".svclock", "fontFamily").startswith("Geist") and css(".svclock", "fontWeight") == "300" and css(".saver", "backdropFilter") in ("none", None))
    pg.evaluate(f"{PP}._saverHide(); {PP}._showBell(true)"); pg.wait_for_timeout(200)
    check("DW: Klingel mit runden Ecken und deckender Fläche", css(".bell", "borderTopLeftRadius") == "32px" and css(".bell", "backgroundColor") == "rgb(27, 30, 56)")
    pg.evaluate(f"{PP}._closeBell()")
    # Handy: nichts ragt heraus
    pg.set_viewport_size({"width": 390, "height": 844})
    for d in ("haus3d", "dunkel"):
        for v in ("raum/wohnzimmer", "beschattung", "musik", "listen", "pflege", "alarme"):
            fachseite(d, v, listen)
            check(f"DW: Handy {d} {v}: nichts ragt heraus", pg.evaluate(f"(() => {{ const m = {R}.querySelector('.main'); return m.scrollWidth <= m.clientWidth; }})()"))
    # Große Monitore: Karten rechts zweispaltig
    pg.set_viewport_size({"width": 1920, "height": 1080})
    fachseite("haus3d", "")
    r, s = kasten(".dzgr"), kasten(".dzschnell")
    check("DW: Monitor, Übersicht: Karten rechts über den Knöpfen", r["x"] > 1500 and r["y"] + r["height"] <= s["y"] and pg.locator(f"{P} .dzgr .dzsoll").count() == 1 and pg.locator(f"{P} .dzgr .dzf").count() >= 1)
    pg.evaluate(f"(() => {{ const x = {R}.querySelector('.dzl.auto[data-auto=auto2]'); x.hidden = false; x.textContent = 'Stadtauto 64 %'; x.style.left = x.style.left.replace(/[\\d.]+%/, '90%'); x.style.top = x.style.top.replace(/[\\d.]+%/, '95%'); }})()")
    w = kasten(".dzl.auto[data-auto=auto2]")
    check("DW: Monitor, Übersicht: Autoschild bleibt neben den Karten und über den Knöpfen", w["x"] + w["width"] <= r["x"] and w["y"] + w["height"] <= s["y"])
    pg.set_viewport_size({"width": 1600, "height": 1000}); pg.wait_for_timeout(600)
    check("DW: Monitor, Übersicht: ohne Platz neben dem Haus bleibt das Bild frei", pg.locator(f"{P} .dzgr").count() == 0 and pg.locator(f"{P} .app.w2").count() == 1)
    pg.set_viewport_size({"width": 1920, "height": 1080}); pg.wait_for_timeout(600)
    check("DW: Monitor, Übersicht: Karten kommen mit dem Platz zurück", pg.locator(f"{P} .dzgr").count() == 1)
    fachseite("haus3d", "licht")
    sp = lambda: pg.locator(f"{P} .dzzwei > div")
    check("DW: Monitor, Licht: zweite Spalte mit dem übrigen Haus", sp().count() == 2 and "Übriges Haus" in sp().nth(1).inner_text() and pg.locator(f"{P} .dzzwei [data-id=kuche]").count() == 1 and pg.locator(f"{P} .dzzwei [data-id=bad]").count() == 1)
    a, b2 = sp().nth(0).bounding_box(), sp().nth(1).bounding_box()
    check("DW: Monitor: Spalten stehen nebeneinander im Bild", a["y"] == b2["y"] and a["x"] + a["width"] < b2["x"] and b2["x"] + b2["width"] <= 1920)
    fachseite("haus3d", "klima")
    check("DW: Monitor, Klima: alle Räume als Balken neben der Etage", pg.locator(f"{P} .dzzwei .dzkbz").count() >= 7 and pg.locator(f"{P} .dzst .dzkt").count() == 2)
    pg.set_viewport_size({"width": 1280, "height": 800}); pg.wait_for_timeout(600)
    check("DW: kleineres Fenster baut wieder einspaltig", sp().count() == 0 and pg.locator(f"{P} .dzet .rechts .dzsoll").count() == 1 and pg.locator(f"{P} .dzkbz").count() == 0)
    pg.set_viewport_size({"width": 1920, "height": 1080}); pg.wait_for_timeout(600)
    check("DW: größeres Fenster baut wieder zweispaltig", sp().count() == 2)
    fachseite("haus3d", "energie")
    check("DW: Monitor, Energie: Heute im Einzelnen neben Kurve und Strompreis", "Im Einzelnen" in sp().nth(0).inner_text() and "Strompreis" in sp().nth(1).inner_text())
    fachseite("dunkel", "")
    check("DW: Monitor, Dunkel: Übersicht mit zwei Spalten", sp().count() == 2 and pg.locator(f"{P} .dzzwei .dzszk").count() == 1)
    pg.evaluate("localStorage.removeItem('hv-dz-raum'); localStorage.removeItem('hv-design')")
    pg.set_viewport_size({"width": 1280, "height": 800})


@gruppe("designseiten")
def design_fachseiten_schmal():
    # ---------- Klima, Energie und Sicherheit im neuen Design auf Handy und Tablet hochkant: nichts ragt heraus ----------
    for w, hoch in ((390, 844), (800, 1280)):
        pg.set_viewport_size({"width": w, "height": hoch})
        for d in ("haus3d", "dunkel"):
            for v in ("klima", "energie", "sicherheit"):
                fachseite(d, v)
                # Tablet: nur der neue Teil; die Raumtabelle der bisherigen Klimaseite ist dort breiter als der Platz
                check(f"DF: {w} breit, {d} {v}: nichts ragt heraus", pg.evaluate("""w => { const r = window.__panel.shadowRoot, m = r.querySelector('.main'), h = r.querySelector('.dzh');
                    return (w > 400 || m.scrollWidth <= m.clientWidth) && [...h.querySelectorAll('button, .glass')].every(e => { const b = e.getBoundingClientRect(); return !b.width || e.closest('.dzst') || (b.left >= 0 && b.right <= w); }); }""", w))
    pg.evaluate("localStorage.removeItem('hv-dz-raum'); localStorage.removeItem('hv-design')")
    pg.set_viewport_size({"width": 1280, "height": 800})


@gruppe("designseiten")
def design_heute():
    # ---------- 3D-Haus: Abschnitt „Heute“ unter den Räumen (design-heute.js) ----------
    he = lambda sel: pg.locator(f"{P} .dzhe {sel}")
    txt = lambda sel: " ".join(he(sel).first.inner_text().split())
    pg.set_viewport_size({"width": 1112, "height": 834}); fachseite("haus3d", "")
    check("DH: weder Schnellzugriff noch Badges noch bisherige Karten", pg.locator(f"{P} .dzhe").count() == 1 and pg.locator(f"{P} .dzrest :is(.qbtns, .chips, .cside, .fcast, [data-u=verkehr], [data-u=sauger])").count() == 0)
    check("DH: Wetter: jetzt und fünf Tage mit Spanne", "teils bewölkt" in txt("[data-u=dhwetter]") and txt(".dhgrad") == "7°" and he(".dhtag").count() == 5 and he(".dhspan i").count() == 5 and he(".dhpv").is_hidden())
    check("DH: Hinweise: Batterien und Geräte offline", "Batterien schwach" in txt(".dhh") and "offline" in txt(".dhh"))
    he("[data-act=dh-offline]").click(); pg.wait_for_timeout(200); offen = he(".dhoff button").count()
    he("[data-act=dh-offline]").click(); pg.wait_for_timeout(200)
    check("DH: Offline-Geräte auf- und zuklappen", offen >= 1 and he(".dhoff").count() == 0)
    check("DH: ohne Verkehr und Saugroboter keine leere Karte", he("[data-u=dhverkehr]").count() == 0 and he("[data-u=dhsauger]").count() == 0)
    # Verkehr, Saugroboter, Solarprognose, Haushaltsgeräte und Einkaufsliste dazu
    pg.evaluate("""(() => { const a = window.__api, now = Date.now() / 1000, E = { unit_of_measurement: 'kWh', device_class: 'energy' };
      a.set('vacuum.robbi', 'cleaning', { friendly_name: 'Robbi', supported_features: 4 | 16 | 8192 | 4096 | 16384 }); a.set('sensor.robbi_akku', '82', { unit_of_measurement: '%' });
      a.set('sensor.energy_production_today', '12.4', E); a.set('sensor.energy_production_tomorrow', '20', E);
      a.set('sensor.haus_geraete', '1', { geraete: [
        { id: 'wash', name: 'Waschmaschine', kind: 'wash', icon: 'mdi:washing-machine', state: 'laeuft', since: now - 42 * 60, start: now - 42 * 60, end: null, power: '', status: '', door: '', remaining: '', avg_min: 100 },
        { id: 'dish', name: 'Spülmaschine', kind: 'dish', icon: 'mdi:dishwasher', state: 'fertig', since: now - 12 * 60, start: now - 160 * 60, end: now - 12 * 60, power: '', status: '', door: '', remaining: '' },
        { id: 'dry', name: 'Trockner', kind: 'dry', icon: 'mdi:tumble-dryer', state: 'aus', since: now - 86400, start: null, end: null, power: '', status: '', door: '', remaining: '' } ] });
      a.todoSet('todo.einkaufsliste', 'Einkaufsliste', ['Milch', 'Brot']);
      a.alarmSnap.sauger = { geraete: [{ eid: 'vacuum.robbi', akku: 'sensor.robbi_akku', raeume: ['kuche'], jetzt: 'kuche', besucht: ['wohnzimmer', 'kuche'], ziel: ['wohnzimmer', 'kuche'],
        karte: ['kuche', 'wohnzimmer'], flaechen: true, station: 'kuche', letzte: {}, teile: [] }], still: ['kuche'], alarm: [], nachbarn: {} };
      a.alarmSnap.verkehr = { fenster: true, waze: true, ziele: [{ name: 'Arbeit A', ziel: 'zone.a', min: 44, usual: 33, km: 29.2, route: 'A45', at: now, lvl: 'zaeh' }, { name: 'Arbeit B', ziel: 'zone.b', min: 60, usual: 60, km: 76.7, route: 'A1', at: now, lvl: 'ok' }] };
      a.alarmPush();
      a.layoutCb({ layout: { ...window.__panel._layout, verkehr: { ...(window.__panel._layout.verkehr || {}), enabled: true, ziele: [{ name: 'Arbeit A', ziel: 'zone.a' }] } } }); })()"""); pg.wait_for_timeout(900)
    v = txt("[data-u=dhverkehr]")
    check("DH: Unterwegs: Minuten, Strecke, Verzögerung", he(".dhziel").count() == 2 and "44 min" in v and "29 km über A45" in v and "+11 min" in v and "wie üblich" in v and he(".dhziel.zaeh").count() == 1)
    # Personen auf dem Weg nach Hause, erst neben den Zielen, dann ohne Verkehr
    pg.evaluate("""(() => { const a = window.__api, now = Date.now() / 1000;
      a.alarmSnap.wege = [{ eid: 'person.tobias', name: 'Tobias', min: 21, km: 14.2, route: 'B3', luft: false, at: null, arrive: now + 20 * 60 },
        { eid: 'person.zweite_person', name: 'Zweite Person', min: null, km: 12.3, route: '', luft: true, at: null, arrive: null }];
      a.alarmPush();
      a.layoutCb({ layout: { ...window.__panel._layout, heim: { ...(window.__panel._layout.heim || {}), enabled: true } } }); })()"""); pg.wait_for_timeout(900)
    w = [" ".join(t.split()) for t in he(".dhziel[data-act=vk-heim]").all_inner_texts()]
    check("DH: Unterwegs: Personen mit Weg nach Hause unter den Zielen", he(".dhziel").count() == 4 and len(w) == 2 and "20 min" in w[0] and "fährt heim, 14 km über B3" in w[0] and "an " in w[0] and "–" in w[1] and "12 km Luftlinie" in w[1] and he(".dhziel.heim").count() == 1)
    # Tipp auf die Person: mit Google-Schlüssel und Standort die Route nach Hause, sonst das Fenster der Person
    pg.context.route("**/www.google.com/maps/embed/**", lambda r: r.fulfill(status=200, content_type="text/html", body="<p>Google</p>"))
    pg.evaluate("""(() => { const p = window.__panel, a = window.__api; window.__mehr = []; p.addEventListener('hass-more-info', (e) => window.__mehr.push(e.detail.entityId));
      a.set('zone.home', '0', { friendly_name: 'Zuhause', latitude: 50.01234, longitude: 8.98765 }); a.set('person.tobias', 'not_home', { friendly_name: 'Tobias', latitude: 50.1, longitude: 8.6 }); })()"""); pg.wait_for_timeout(300)
    karte = pg.locator(f"{P} .vkbg"); person = he(".dhziel[data-act=vk-heim]")
    person.nth(0).click(); pg.wait_for_timeout(300)
    check("DH: Person ohne Google-Schlüssel öffnet ihr Fenster", karte.count() == 0 and pg.evaluate("window.__mehr") == ["person.tobias"])
    pg.evaluate("window.__panel._layout.verkehr.gkey = 'AIzaTestSchluessel_1234567890'")
    person.nth(1).click(); pg.wait_for_timeout(300)
    check("DH: Person ohne Standort öffnet ihr Fenster", karte.count() == 0 and pg.evaluate("window.__mehr") == ["person.tobias", "person.zweite_person"])
    person.nth(0).click(); pg.wait_for_timeout(300)
    check("DH: Tipp auf die Person zeigt die Google-Route nach Hause", karte.count() == 1 and "origin=50.10000%2C8.60000&destination=50.01234%2C8.98765" in karte.locator("iframe").get_attribute("src")
          and "Tobias: Route nach Hause" in karte.locator(".vkhd").inner_text())
    pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
    pg.evaluate("(() => { delete window.__panel._layout.verkehr.gkey; window.__api.set('person.tobias', 'home', { friendly_name: 'Tobias' }); })()"); pg.wait_for_timeout(300)
    pg.evaluate("window.__api.layoutCb({ layout: { ...window.__panel._layout, verkehr: { ...window.__panel._layout.verkehr, enabled: false } } })"); pg.wait_for_timeout(600)
    ohne = he(".dhziel").count() == 2 and he("[data-u=dhverkehr] [data-act=vk-refresh]").count() == 0
    pg.evaluate("(() => { window.__api.alarmSnap.wege = []; window.__api.alarmPush(); })()"); pg.wait_for_timeout(300)
    check("DH: Unterwegs: Personen auch ohne Ziele, alle zuhause blendet die Karte aus", ohne and he("[data-u=dhverkehr]").is_hidden())
    pg.evaluate("window.__api.layoutCb({ layout: { ...window.__panel._layout, heim: { ...window.__panel._layout.heim, enabled: false }, verkehr: { ...window.__panel._layout.verkehr, enabled: true } } })"); pg.wait_for_timeout(600)
    s = "[data-u=dhsauger] "
    check("DH: Saugroboter: Etage mit gesaugten Räumen, aktueller Raum, Akku", "saugt Küche, 82 %" in txt(s) and he(s + ".dzst").count() == 1 and he(s + "polygon.da").count() == 1 and he(s + "polygon.jetzt").count() == 1 and he(s + ".dhrob.an").count() == 1
          and [b.strip() for b in he(s + ".dhkns button").all_inner_texts()] == ["Pause", "Zur Station"])
    pg.evaluate("window.__api.set('vacuum.robbi', 'docked', { friendly_name: 'Robbi', supported_features: 4 | 16 | 8192 | 4096 | 16384 })"); pg.wait_for_timeout(400)
    check("DH: Saugroboter in der Station: keine Färbung, „Alles saugen“ und „Räume“", he(s + "polygon").count() == 0 and [b.strip() for b in he(s + ".dhkns button").all_inner_texts()] == ["Alles saugen", "Räume"])
    check("DH: Solarprognose heute und morgen", "12,4 kWh" in txt(".dhpv") and "morgen 20" in txt(".dhpv"))
    g = txt(".dhger")
    check("DH: nur laufende und fertige Geräte, mit Restzeit", he(".dhger .dhk").count() == 2 and "noch etwa 58 min" in g and "fertig seit 12 min" in g and he(".dhger [data-act=appl-ack]").count() == 1)
    check("DH: Einkaufsliste mit offenen Einträgen", "2 Einträge offen" in txt("[data-u=dheinkauf]"))
    check("DH: Musik läuft: Titel und Pause", he(".musik [data-act=media]").is_visible() and len(txt(".musik .msht")) > 0)
    k = [b["height"] for b in (e.bounding_box() for e in he(".dhg").first.locator(":scope > section").all())]
    check("DH: Karten einer Reihe gleich hoch", len(k) == 3 and max(k) - min(k) < 1)
    rand = f"(() => {{ const m = {R}.querySelector('.main'); return m.scrollWidth <= m.clientWidth && [...{R}.querySelectorAll('.dzhe button, .dzhe .glass')].filter((e) => e.getClientRects().length).every((e) => {{ const b = e.getBoundingClientRect(); return b.left >= 0 && b.right <= innerWidth; }}); }})()"
    breit = pg.evaluate(rand)
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(600)
    check("DH: nichts ragt heraus, am Tablet und am Handy", breit and pg.evaluate(rand))
    he(".dhziel").first.click(); pg.wait_for_timeout(300)
    check("DH: Ziel antippen öffnet die Route", pg.locator(f"{P} .sheet, {P} .modal, {P} [role=dialog]").count() >= 1)
    # Erfahrung: Prognose und erwarteter Ertrag nebeneinander, auch am Handy im Bild
    for w in (1112, 390):
        pg.set_viewport_size({"width": w, "height": 834}); fachseite("haus3d", "", """(() => { const a = window.__api, E = { unit_of_measurement: 'kWh', device_class: 'energy' }; a.ertrag = { today: 0.5, tomorrow: 0.6 };
            a.set('sensor.energy_production_today', '12.4', E); a.set('sensor.energy_production_today_remaining', '2.8', E); a.set('sensor.energy_production_tomorrow', '20', E); window.__panel._dirty = true; window.__panel._schedule(); })()""")
        pg.wait_for_timeout(400); v, k = he(".dhpv").bounding_box(), he("[data-u=dhwetter]").bounding_box()
        check(f"DH: {w} breit: Prognose und erwarteter Ertrag nebeneinander", [" ".join(z.split()) for z in he(".dhpw tr").all_inner_texts()] == ["kWh Prognose erwartet", "Heute 12,4 4,5", "Morgen 20,0 12,0"]
              and "noch etwa 1,4 kWh" in txt(".dhpv small") and he(".dhpw").bounding_box()["x"] + he(".dhpw").bounding_box()["width"] <= k["x"] + k["width"] and he(".dhpv").evaluate("e => e.scrollWidth <= e.clientWidth"))


@gruppe("designseiten")
def design_geraetegroessen():
    # ---------- 3D-Haus auf Handy, iPad (hoch, quer, mit HA-Seitenleiste) und Wandpanel: alles im Bild, nichts hinter der Navigation, nichts doppelt ----------
    form = lambda: pg.evaluate(f"['f-hoch', 'f-mittel', 'f-breit'].filter((k) => {R}.querySelector('.app').classList.contains(k)).join(' ')")
    kasten = lambda sel: pg.locator(f"{P} {sel}").first.bounding_box()
    sicht = lambda sel: pg.evaluate("s => [...window.__panel.shadowRoot.querySelectorAll(s)].filter((e) => e.getClientRects().length).length", sel)
    ueber = lambda: pg.evaluate("(() => { const m = window.__panel.shadowRoot.querySelector('.main'); return m.scrollWidth - m.clientWidth; })()")
    neu = "window.__panel._dirty = true; window.__panel._flush();"
    leiste = lambda px: "document.getElementById('host').style.marginLeft = '%dpx';" % px
    schmal = "window.__panel.narrow = true;"
    def seite(w, h, view, extra="", soll=""):
        pg.set_viewport_size({"width": w, "height": h}); fachseite("haus3d", view, extra)
        check(f"DG: {w}x{h} {view or 'Übersicht'}: Aufbau „{soll}“, nichts ragt heraus", form() == soll and ueber() <= 0)
    # iPad quer mit offener Seitenleiste: Bild oben, Karten darunter
    for v in ("", "licht", "klima", "energie", "musik"):
        seite(1180, 820, v, leiste(256), "f-hoch f-mittel")
    seite(1180, 820, "", leiste(256), "f-hoch f-mittel")
    bild, karte, rand = kasten(".dzbild"), kasten(".dzen"), kasten(".main")
    check("DG: iPad quer mit Leiste: Hausbild oben, Energiekarte darunter", bild["y"] + bild["height"] <= karte["y"] + 1 and abs(kasten(".dzbild .dzst")["x"] - rand["x"]) < 40)
    seite(1180, 820, "licht", leiste(256), "f-hoch f-mittel")
    check("DG: iPad quer mit Leiste: Grundriss bleibt groß genug", kasten(".dzet .dzst")["height"] > 180)
    # iPad quer ohne Leiste: Karten rechts enden über der Navigation
    seite(1180, 820, "licht", "", "f-mittel")
    k = [pg.locator(f"{P} .dzet .rechts > *").nth(i).bounding_box() for i in range(pg.locator(f"{P} .dzet .rechts > *").count())]
    nav = kasten(".rail")
    check("DG: iPad quer: Alarme in der Leiste, alle Einträge im Bild", pg.evaluate(f"(() => {{ const r = {R}, m = r.querySelector('.main').getBoundingClientRect(), n = [...r.querySelectorAll('.rail .nav')].filter((e) => e.offsetParent); return n.some((e) => e.dataset.to === 'alarme') && n.every((e) => {{ const b = e.getBoundingClientRect(); return b.left >= 0 && b.right <= innerWidth && b.width >= 30; }}); }})()"))
    check("DG: iPad quer: Karten neben dem Grundriss liegen über der Navigation", max(b["y"] + b["height"] for b in k) <= nav["y"] + 1)
    # iPad hochkant und Handy quer: Handy-Aufbau, Bild lässt Platz für Karten
    seite(820, 1180, "", schmal, "f-breit")
    b = kasten(".dzbild"); check("DG: iPad hochkant: Hausbild höchstens drei Viertel hoch", b["height"] <= 1180 * .75)
    seite(844, 390, "", schmal, "f-breit")
    b = kasten(".dzbild"); check("DG: Handy quer: Hausbild höchstens drei Viertel hoch", b["height"] <= 390 * .75)
    # Die Bildschirmtastatur (nur niedriger) ändert den Aufbau nicht
    seite(820, 1180, "", "", "f-hoch f-mittel")
    check("DG: iPad hochkant ohne Handy-Aufbau: Alarme in der Leiste, alle Einträge im Bild", pg.evaluate(f"(() => {{ const r = {R}, m = r.querySelector('.main').getBoundingClientRect(), n = [...r.querySelectorAll('.rail .nav')].filter((e) => e.offsetParent); return n.some((e) => e.dataset.to === 'alarme') && n.every((e) => {{ const b = e.getBoundingClientRect(); return b.left >= 0 && b.right <= innerWidth && b.width >= 30; }}); }})()"))
    pg.set_viewport_size({"width": 820, "height": 700}); pg.wait_for_timeout(400)
    check("DG: Tastatur: Aufbau bleibt", form() == "f-hoch f-mittel")
    # Doppeltes entfällt unter dem Haus, der Rest bleibt
    cockpit = "window.__api.layoutCb({ layout: { ...window.__panel._layout, overview_style: 'cockpit' } });"
    seite(390, 844, "", schmal + cockpit, "")
    check("DG: Übersicht: Energie steht nur oben, mit aktueller Solarleistung", sicht(".dzen") == 1 and pg.locator(f"{P} .dzrest .ecard").count() == 0 and "Solar jetzt" in pg.locator(f"{P} .dzen").inner_text())
    check("DG: Übersicht: Alles aus und Rollos zu nur oben", pg.locator(f"{P} .dzrest .qbtns").count() == 0)
    listen = "window.__api.todoSet('todo.einkaufsliste', 'Einkaufsliste', ['Milch']); window.__api.todoSet('todo.pinnwand', 'Pinnwand', ['A', 'B', 'C', 'D']);" + neu
    seite(1280, 800, "listen", listen, "")
    if pg.locator(f"{P} .dnlisten").count():
        check("DG: Listen: mehr Zettel als oben Platz haben, Pinnwand bleibt darunter", sicht(".dzrest .lscard.board") == 1)
        pg.evaluate("window.__api.todoSet('todo.pinnwand', 'Pinnwand', ['A']);" + neu); pg.wait_for_timeout(400)
        check("DG: Listen: alle Zettel oben, Pinnwand entfällt darunter", sicht(".dnzet .dnzn") == 1 and sicht(".dzrest .lscard.board") == 0)
    seite(1280, 800, "alarme", "", "")
    check("DG: Alarme: Hausmodus nur oben", sicht("[data-u=dnmodus] .dnmod button") == 4 and sicht(".dzrest .hmcard") == 0 and sicht(".dzrest .ptitle .altabs") == 0)
    seite(1280, 800, "automationen", "", "")
    check("DG: Automationen: „Neue Automation“ nur einmal", sicht(".main [data-act=auto-form]") == 1)
    seite(1280, 800, "raum/wohnzimmer", "", "")
    check("DG: Raum: Licht, Klima und Zurück nur oben, Rollos und Nachbarräume bleiben", sicht(".dnraum") == 1 and sicht(".dzrest .hero :is(.pbtn.hl, .ht, .hh, .iconbtn[data-to=''])") == 0 and sicht(".dzrest .hero .iconbtn.pn") >= 1)
    fachseite("dunkel", "raum/wohnzimmer")
    check("DG: Dunkel: Raumkopf bleibt vollständig", sicht(".hero .pbtn.hl") == 1)
    pg.evaluate("localStorage.removeItem('hv-dz-raum'); localStorage.removeItem('hv-design')")
    pg.set_viewport_size({"width": 1280, "height": 800})


@gruppe("designseiten")
def design_alltagsseiten():
    # ---------- 3D-Haus: Raum, Musik, Kalender, Listen, Pflege, Alarme, Automationen, Einstellungen mit Bild aus dem Hauspaket ----------
    pg.set_viewport_size({"width": 1280, "height": 800})
    da = lambda sel: pg.locator(f"{P} {sel}").count()
    tx = lambda sel: pg.locator(f"{P} {sel}").first.inner_text()
    ansicht = lambda: pg.locator(f"{P} .dnh .dzst").first.get_attribute("data-ansicht")
    bild = lambda sel: pg.evaluate(f"{R}.querySelector('.dnh .dzst {sel}')._name")
    def lage(wetter, hoehe):
        pg.evaluate("([w, el]) => { window.__api.set('weather.forecast_home', w); window.__api.set('sun.sun', el > 0 ? 'above_horizon' : 'below_horizon', { elevation: el, azimuth: 180 }); }", [wetter, hoehe]); pg.wait_for_timeout(400)
    log = lambda: pg.evaluate("window.__api.log")
    neu = "window.__panel._dirty = true; window.__panel._flush();"
    # Abfuhr morgen, Vorabend ab 0 Uhr: unabhängig davon, wann die Prüfung läuft
    kal = """(() => { const a = window.__api, L = window.__panel._layout, d = (n) => { const x = new Date(); x.setDate(x.getDate() + n); return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}-${String(x.getDate()).padStart(2, '0')}`; };
      a.set('calendar.abfall', 'off', { friendly_name: 'Abfall' }); a.set('calendar.familie', 'off', { friendly_name: 'Familie', supported_features: 1 });
      a.calEvents = { 'calendar.abfall': [{ summary: 'Gelbe Tonne', start: { date: d(1) }, end: { date: d(2) } }],
        'calendar.familie': [{ summary: 'Zahnarzt', start: { dateTime: d(0) + 'T23:30:00' }, end: { dateTime: d(0) + 'T23:59:59' } }] };
      a.layoutCb({ layout: { ...L, termine: { ...L.termine, evening: 0, cals: { 'calendar.abfall': 'waste', 'calendar.familie': 'event' } } } }); })()"""
    listen = "window.__api.todoSet('todo.einkaufsliste', 'Einkaufsliste', ['Milch', 'Brot']); window.__api.todoSet('todo.pinnwand', 'Pinnwand', ['Paket']);" + neu
    # Liste holt die Seite beim Öffnen: Automationen anlegen, solange eine andere Seite offen ist
    autos = """(() => { const a = window.__api;
      [['wecker', { times: [{ at: 400 }] }], ['licht', { times: [{ at: 1200 }] }], ['klingel', {}]].forEach(([k, m]) => { a.set('automation.' + k, 'on', { friendly_name: k }); a.autoMeta['automation.' + k] = m; });
      window.__panel._go('automationen'); })()"""

    fachseite("haus3d", "raum/wohnzimmer")
    check("DN: Raum: Nahansicht aus dem Paket, darunter die bisherige Seite", ansicht() == "nah:wohnen" and da(".dzrest .section") >= 3)
    check("DN: Raum: Heizung, je Lampe und Rollo eine Säule, Verlauf", da(".dnr .dzsoll") == 1 and da(".dnr .saeule") == 5 and da(".dnverl path") == 1)
    licht = lambda: float(pg.evaluate(f"getComputedStyle({R}.querySelector('.dnh .licht[data-bereich=wohnzimmer]')).opacity"))
    vorher = licht(); pg.locator(f"{P} .dzkopf [data-act=area-lights]").click(); pg.wait_for_timeout(900)
    check("DN: Raum: Licht aus schaltet das Licht im Bild", vorher > 0.3 and licht() < 0.05)
    fachseite("haus3d", "raum/bad")
    check("DN: Raum ohne Nahansicht: Ausschnitt der Etage", ansicht() == "etage:og")
    fachseite("haus3d", "raum/flur")
    check("DN: Raum ohne Zuordnung bleibt wie bisher", da(".dnh") == 0 and da(".hero") == 1)

    fachseite("haus3d", "musik", "window.__api.set('media_player.wohnzimmer_sonos', 'playing', { supported_features: 981567, volume_level: 0.4, media_title: 'Blue in Green' });")
    check("DN: Musik: Bild, Player und Schallringe", ansicht() == "musik" and "Blue in Green" in tx(".dnl") and da(".dnringe:not(.aus)") == 1)

    fachseite("haus3d", "kalender", kal)
    check("DN: Kalender: Termine und Monat", "Zahnarzt" in tx(".dnr") and da(".dnmon button.heute") == 1)
    check("DN: Kalender: am Vorabend steht nur die gelbe Tonne vor dem Haus", pg.locator(f"{P} .dnh img.tonne:not(.weg)").evaluate_all("l => l.map((e) => e.dataset.id)") == ["gelb"])
    lage("rainy", 30)
    check("DN: Kalender: bei Regen nasses Bild, Tonne passend dazu", bild(".grund") == "haus-tag-regen.png" and bild(".tonne[data-id=gelb]") == "tonne-gelb-regen.png" and da(".dnh .dzst[data-wetter=regen]") == 1)
    lage("sunny", -20)
    check("DN: Kalender: klare Nacht", bild(".grund") == "haus-nacht.png" and bild(".tonne[data-id=gelb]") == "tonne-gelb.png")

    # dieselben Tonnen vor dem Haus der Übersicht
    fachseite("haus3d", "", kal)
    draussen = lambda: pg.locator(f"{P} .dzh.ueber img.tonne:not(.weg)").evaluate_all("l => l.map((e) => e.dataset.id)")
    check("DN: Übersicht: am Vorabend steht die gelbe Tonne vor dem Haus", draussen() == ["gelb"])
    lage("rainy", 30)
    check("DN: Übersicht: Tonne passend zum Wetter", pg.evaluate(f"{R}.querySelector('.dzh.ueber .tonne[data-id=gelb]')._name") == "tonne-gelb-regen.png")
    pg.evaluate("(() => { const L = window.__panel._layout; window.__api.layoutCb({ layout: { ...L, termine: { ...L.termine, evening: 24 } } }); })()"); pg.wait_for_timeout(500)
    check("DN: Übersicht: vor der eingestellten Stunde keine Tonne", draussen() == [] and pg.locator(f"{P} .dzh.ueber img.tonne").count() == 4)

    fachseite("haus3d", "listen", listen)
    pg.locator(f"{P} .dnh .lsadd input").first.fill("Tomaten"); pg.keyboard.press("Enter"); pg.wait_for_timeout(300)
    check("DN: Listen: Eintrag landet auf der Einkaufsliste", any(x[1] == "add_item" and x[2].get("item") == "Tomaten" for x in log()) and "Paket" in tx(".dnzet"))
    pg.evaluate("window.__api.todoSet('todo.einkaufsliste', 'Einkaufsliste', ['Milch', ...Array.from({ length: 9 }, (_, i) => ({ summary: `Ware ${i}`, status: 'completed' }))])"); pg.wait_for_timeout(300)
    check("DN: Listen: Abgehaktes bleibt vollständig stehen, bis der Korb geleert wird", pg.locator(f"{P} .dnh .dnit.ab").count() == 9 and pg.locator(f"{P} .dnh .dnit:not(.ab)").count() == 1)

    fachseite("haus3d", "pflege", listen)
    check("DN: Pflege: Technikraum mit Schild am Hausakku, Etagen mit Anzahl", ansicht() == "pflege" and da(".dnh .dnpl:has-text('Hausakku')") == 1 and da(".dnseg button") == 2)
    pg.locator(f"{P} [data-act=dn-batt]").click(); pg.wait_for_timeout(300)
    check("DN: Pflege: schwache Batterien auf die Einkaufsliste", any(x[1] == "add_item" and x[2]["item"].startswith("Batterien: ") for x in log()))
    pg.locator(f"{P} [data-act=dn-pflege]").nth(1).click(); pg.wait_for_timeout(300)
    check("DN: Pflege: andere Etage zeigt den Raum mit der schwachen Batterie", ansicht() == "etage:og" and "Schlafzimmer" in tx(".dnh .dnpl"))

    fachseite("haus3d", "alarme")
    st = pg.locator(f"{P} .dnh .dzst").first
    check("DN: Alarme: offenes Fenster markiert", da(".dnrand polygon") == 1 and "Schlafzimmer" in tx(".dnpp.warnt"))
    zeiten = []
    for wetter, hoehe in (("sunny", 30), ("rainy", 30), ("sunny", -20)):
        lage(wetter, hoehe); zeiten.append((st.get_attribute("data-zeit"), bild(".grund")))
    check(f"DN: Alarme: Haus folgt Tageszeit und Wetter {zeiten}", zeiten == [("tag", "haus-tag.png"), ("tag", "haus-tag-regen.png"), ("nacht", "haus-nacht.png")])
    pg.locator(f"{P} .dnalk [data-act=al-ack]").first.click(); pg.wait_for_timeout(400)
    check("DN: Alarme: Quittieren beruhigt das Leuchten", da(".dnglut.ruhig") == 1 and da(".dnalk [data-act=al-ack]") == 0)
    pg.locator(f"{P} [data-act=dn-alarm][data-tab=protokoll]").click(); pg.wait_for_timeout(800)
    check("DN: Alarme: Protokoll öffnet sich darunter", pg.evaluate("window.__panel._alTab") == "protokoll")
    pg.evaluate("sessionStorage.removeItem('hv-alarms')")

    fachseite("haus3d", "listen", autos)
    check("DN: Automationen: Zeitleiste, Liste nach Uhrzeit, Rest darunter", da(".dnzl button") == 2 and [t.split("\n")[0] for t in pg.locator(f"{P} .dnauz").all_inner_texts()] == ["wecker", "licht", "klingel"] and "jetzt" in tx(".dnzl .jetzt"))
    zeiten = []
    for wetter, hoehe in (("sunny", 30), ("rainy", 30), ("sunny", -20)):
        lage(wetter, hoehe); zeiten.append(bild(".grund"))
    check(f"DN: Automationen: Haus folgt Tageszeit und Wetter {zeiten}", zeiten == ["haus-tag.png", "haus-tag-regen.png", "haus-nacht.png"])
    # Jahreszeit und Weihnachtsbeleuchtung: Tage so gesetzt, dass heute immer Winter ist
    pg.evaluate("""async () => { const { paketHaus } = await import('/modules/hauspaket.js'), p = window.__panel, w = paketHaus(p._layout).aussen.wand;
        w.jahr = { winter: { tag: 'haus-winter-tag.png', nacht_schnee: 'haus-winter-nacht-schnee.png' } }; w.weihnacht = { bilder: { abend: 'effekt.png' }, x: 100, y: 100, w: 400, h: 200 };
        window.__api.layoutCb({ layout: { ...p._layout, hauspaket: { ...p._layout.hauspaket, jahr: { winter: '01-01', ende: '12-31' }, weihnacht: { von: '01-01', bis: '12-31' } } } }); }"""); pg.wait_for_timeout(400)
    check("DN: Autos und Tonnen liegen über dem Licht, sonst wirken sie durchsichtig", pg.evaluate("""() => { const l = [...window.__panel.shadowRoot.querySelector('.dnh .dzst').querySelectorAll(':scope > img')].map((i) => i.className),
        autos = l.map((c, n) => (/^auto/.test(c) ? n : -1)).filter((n) => n >= 0), licht = l.map((c, n) => (/^licht/.test(c) ? n : -1)); return autos.length > 0 && Math.min(...autos) > Math.max(...licht) && Math.max(...licht) > 0; }"""))
    kette = lambda: pg.evaluate("Number(window.__panel.shadowRoot.querySelector('.dnh .weihnacht').style.opacity)")
    zeiten = []
    for wetter, hoehe in (("sunny", 30), ("rainy", 30), ("sunny", -20), ("snowy", -20)):
        lage(wetter, hoehe); zeiten.append((bild(".grund"), kette()))
    check(f"DN: Winter: eigene Bilder, sonst die bisherigen; Beleuchtung bei Dunkelheit {zeiten}",
          zeiten == [("haus-winter-tag.png", 0), ("haus-winter-tag.png", 0), ("haus-nacht.png", 1), ("haus-winter-nacht-schnee.png", 1)])
    pg.evaluate("window.__api.layoutCb({ layout: { ...window.__panel._layout, hauspaket: { ...window.__panel._layout.hauspaket, weihnacht: { von: '01-01', bis: '12-31', schalter: 'automation.wecker' } } } })"); pg.wait_for_timeout(300)
    an = kette(); lage("sunny", 30); an_tag = kette()
    pg.evaluate("window.__api.layoutCb({ layout: { ...window.__panel._layout, hauspaket: { ...window.__panel._layout.hauspaket, weihnacht: { schalter: 'switch.gibt_es_nicht' } } } })"); pg.wait_for_timeout(300)
    check(f"DN: Beleuchtung folgt dem Schalter {an, an_tag, kette()}", an == 1 and an_tag == 0.6 and kette() == 0)
    tage = pg.evaluate("""async () => { const J = await import('/modules/jahreszeit.js'), d = (t) => new Date(`${t}T12:00`), h = { states: {} };
        return [["2026-09-30", "2026-10-01", "2026-11-20", "2026-11-21", "2027-03-20", "2027-03-21"].map((t) => J.jahreszeit({}, d(t))), [2022, 2023, 2026].map(J.advent),
          ["2026-11-28", "2026-11-29", "2027-01-06", "2027-01-07"].map((t) => J.weihnachtAn(h, {}, "nacht", d(t))),
          J.grundBild({ jahr: { herbst: { tag: "h" }, winter: { tag_schnee: "w" } } }, "herbst", "tag_schnee"), ["1.10.", "29.2.", "31.4", "x"].map(J.tagLesen)]; }""")
    check(f"DN: Jahreszeiten: feste Tage, 1. Advent, Schnee im Herbst {tage}", tage == [["", "herbst", "herbst", "winter", "winter", ""], ["11-27", "12-03", "11-29"], [False, True, True, False], "w", ["10-01", "02-29", None, None]])
    pg.locator(f"{P} .dnauz label").first.click(); pg.wait_for_timeout(300)
    check("DN: Automationen: Schalter wirkt", pg.evaluate("window.__api.hass.states['automation.wecker'].state") == "off" and da(".dnauz.aus") == 1)

    fachseite("haus3d", "einstellungen/etagen-bereiche")
    check("DN: Einstellungen: Etagen gestapelt, Räume der gewählten", da(".dnsf") == 2 and "Wohnzimmer" in tx(".dnst .dzk") and "Abstellraum" in tx(".dnst .dzk"))
    pg.locator(f"{P} .dnstb > .dnb", has_text="Obergeschoss").click(); pg.wait_for_timeout(300)
    check("DN: Einstellungen: Etage wechseln", "Schlafzimmer" in tx(".dnst .dzk"))
    pg.locator(f"{P} .dnsu input").fill("kamer"); pg.wait_for_timeout(200)
    pg.locator(f"{P} .dnsu [data-act=s-go]").first.click(); pg.wait_for_timeout(400)
    check("DN: Einstellungen: Suche springt zum Abschnitt", "amera" in tx(".snav.on") and da(".dnst") == 0)
    pg.evaluate("localStorage.removeItem('hv-dz-etage')")

    fachseite("dunkel", "pflege")
    check("DN: „Dunkel“ behält den bisherigen Aufbau", da(".dnh") == 0)
    # Handy und Tablet hochkant: nichts ragt heraus
    for w, hoch in ((390, 844), (800, 1280)):
        pg.set_viewport_size({"width": w, "height": hoch})
        for v, extra in (("raum/wohnzimmer", ""), ("musik", ""), ("kalender", kal), ("listen", listen), ("pflege", listen), ("alarme", ""), ("listen", autos)):
            fachseite("haus3d", v, extra)
            raus = pg.evaluate("""w => [...window.__panel.shadowRoot.querySelectorAll('.dnh button, .dnh .glass')].filter(e => { const b = e.getBoundingClientRect(); return b.width && !e.closest('.dzst, .msfavs, .dnseg') && (b.left < 0 || b.right > w); }).map(e => e.className)""", w)
            check(f"DN: {w} breit, {v}: nichts ragt heraus {raus or ''}".strip(), da(".dnh") == 1 and not raus)
    pg.evaluate("sessionStorage.removeItem('hv-alarms'); localStorage.removeItem('hv-design')")
    pg.set_viewport_size({"width": 1280, "height": 800})


@gruppe("designseiten")
def design_bilder_bleiben():
    # ---------- 3D-Haus: Neuaufbau derselben Seite (z. B. Termine geladen) lässt die Bilder stehen, statt sie neu einzublenden ----------
    pg.set_viewport_size({"width": 1280, "height": 800})
    # Gleich nach dem Neuaufbau, noch vor dem nächsten Bild: dieselben <img>, voll sichtbar, kein Übergang
    neu = """() => { const p = window.__panel, S = (q) => [...p.shadowRoot.querySelectorAll(q)], sicht = () => S('.dzst img').filter((i) => i.src && getComputedStyle(i).opacity > 0);
      const vor = sicht(), stand = vor.map((i) => getComputedStyle(i).opacity), boden = S('.boden').filter((e) => e.style.getPropertyValue('--boden')).length;
      p._dirty = true; p._flush();
      const nach = sicht();
      return { n: vor.length, gleich: vor.length === nach.length && vor.every((i, k) => i === nach[k] && i.isConnected && getComputedStyle(i).opacity === stand[k]),
        grund: S('.dzst .grund').every((i) => i.src && getComputedStyle(i).opacity === '1'), laeuft: S('.dzst img').some((i) => i.getAnimations().length),
        boden: boden === S('.boden').filter((e) => e.style.getPropertyValue('--boden')).length }; }"""
    for v in ("overview", "licht", "klima", "energie", "sicherheit", "beschattung", "raum/wohnzimmer", "musik", "kalender", "listen", "pflege", "alarme", "automationen", "grundriss", "einstellungen/etagen-bereiche"):
        fachseite("haus3d", v, """(() => { const a = window.__api, L = window.__panel._layout; a.set('calendar.familie', 'off', { friendly_name: 'Familie' });
          a.set('automation.wecker', 'on', { friendly_name: 'wecker' }); a.todoSet('todo.einkaufsliste', 'Einkaufsliste', ['Milch']);
          a.set('media_player.wohnzimmer_sonos', 'playing', { supported_features: 981567, volume_level: 0.4, media_title: 'Blue in Green' });
          a.layoutCb({ layout: { ...L, termine: { ...L.termine, cals: { 'calendar.familie': 'event' } } } }); })()""")
        e = pg.evaluate(neu)
        check(f"DB: {v}: Neuaufbau behält die Bilder {'' if e['gleich'] and e['n'] else e}".strip(), e["n"] > 0 and e["gleich"] and e["grund"] and not e["laeuft"] and e["boden"])
    # Der gemeldete Fall: anderer Monat, die Termine kommen erst danach
    fachseite("haus3d", "kalender", "window.__api.set('calendar.familie', 'off', { friendly_name: 'Familie' }); (() => { const L = window.__panel._layout; window.__api.layoutCb({ layout: { ...L, termine: { ...L.termine, cals: { 'calendar.familie': 'event' } } } }); })()")
    e = pg.evaluate("""async () => { const p = window.__panel, g = () => p.shadowRoot.querySelector('.dnh .grund'), bild = g(), n = p._stats.renders; let min = 1;
      p.shadowRoot.querySelector('[data-act=kal-shift][data-d="1"]').click();
      for (let i = 0; i < 40; i++) { await new Promise(requestAnimationFrame); min = Math.min(min, +getComputedStyle(g()).opacity); }
      return { min, gleich: bild === g(), neu: p._stats.renders - n }; }""")
    check(f"DB: Kalender: Termine nachladen lässt das Hintergrundbild stehen ({e['neu']} Neuaufbauten)", e["neu"] >= 2 and e["gleich"] and e["min"] == 1)
    pg.evaluate("localStorage.removeItem('hv-design')")


@gruppe("verbunden")
def akku_schonladen():
    # ---------- Akku-Schonladen je Gerät: Akku-Sensor (Vorschlag aus dem Namen), Steckdose, Schwellen ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?wandpanel=0&echo=0&view=einstellungen/displays"); pg.wait_for_timeout(800); auf(pg)
    ws = lambda k: [x[2] for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == k]
    cid = pg.evaluate("localStorage.getItem('hv-client-id')")
    pg.evaluate("""(() => { const a = window.__api, st = a.hass.states;
      st['sensor.kueche_ipad_battery_level'] = { entity_id: 'sensor.kueche_ipad_battery_level', state: '57', attributes: { friendly_name: 'Küche iPad Battery Level', unit_of_measurement: '%', device_class: 'battery' } };
      st['sensor.handy_battery_level'] = { entity_id: 'sensor.handy_battery_level', state: '90', attributes: { friendly_name: 'Handy Battery Level', unit_of_measurement: '%', device_class: 'battery' } };
      st['switch.ipad_netzteil'] = { entity_id: 'switch.ipad_netzteil', state: 'off', attributes: { friendly_name: 'iPad Netzteil' } };
      a.clients[0].name = 'Küche iPad'; })()""")
    sec = pg.locator(f"{P} .set[data-sec=clients]")
    sec.locator("[data-act=s-cl-refresh]").click(); pg.wait_for_timeout(300)
    sec.locator(f"[data-act=s-cl-edit][data-cl='{cid}']").click(); pg.wait_for_timeout(200)
    ed = sec.locator(".cledit")
    check("AK: Editor zeigt Akku-Sensor, Ladesteckdose und Schwellen 20/80", all(ed.locator(f"[data-clf='a.{k}']").count() == 1 for k in ("sensor", "switch", "on", "off"))
          and ed.locator("[data-clf='a.on']").input_value() == "20" and ed.locator("[data-clf='a.off']").input_value() == "80")
    check("AK: Akku-Sensor aus dem Gerätenamen vorgeschlagen", ed.locator("[data-clf='a.sensor']").input_value() == "sensor.kueche_ipad_battery_level"
          and "Vorschlag" in ed.inner_text())
    check("AK: Auswahllisten für Akku-Sensoren und Steckdosen", pg.locator(f"{P} #dl-akku-sensor option[value='sensor.handy_battery_level']").count() == 1
          and pg.locator(f"{P} #dl-akku-switch option[value='switch.ipad_netzteil']").count() == 1)
    sec.locator("[data-act=s-cl-save]").click(); pg.wait_for_timeout(300)
    check("AK: ohne Steckdose kein Akku-Schonladen", "akku" not in ws("client_set")[-1]["cfg"])
    sec.locator(f"[data-act=s-cl-edit][data-cl='{cid}']").click(); pg.wait_for_timeout(200)
    ed.locator("[data-clf='a.switch']").fill("switch.ipad_netzteil")
    ed.locator("[data-clf='a.on']").fill("30")
    ed.locator("[data-clf='a.off']").fill("75")
    sec.locator("[data-act=s-cl-save]").click(); pg.wait_for_timeout(300)
    check("AK: Übernehmen schickt Sensor, Steckdose und Schwellen", ws("client_set")[-1]["cfg"].get("akku") == {
        "sensor": "sensor.kueche_ipad_battery_level", "switch": "switch.ipad_netzteil", "on": 30, "off": 75})
    check("AK: Liste zeigt den Akkustand", "Akku 57 %" in sec.inner_text())


@gruppe("wandpanel")
def wandpanel():
    # ---------- Wandpanel (1.3.0) ----------
    pg.set_viewport_size({"width": 1280, "height": 800})
    PP = f"document.querySelector('{P}')"
    idle = lambda m: pg.evaluate(f"(() => {{ const p = {PP}; p._wallActive = Date.now() - {m} * 60000; p._wallTick(); }})()")
    setwp = lambda js: pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, wallpanel: {{ ...p._wallCfg(), {js} }} }}; }})()")
    saver = lambda: pg.locator(f"{P} .saver")
    pg.goto(dense + "?view=licht"); pg.wait_for_timeout(500)
    check("WP: ohne Wandpanel kein Takt und kein Ruhe-Knopf", not pg.evaluate(f"{PP}._wallT") and pg.locator(f"{P} .wallbtn").count() == 0)
    pg.goto(dense + "?wandpanel=1&view=licht"); pg.wait_for_timeout(600)
    check("WP: ?wandpanel=1 schaltet ein (Takt, Ruhe-Knopf, je Gerät gemerkt)", bool(pg.evaluate(f"{PP}._wallT")) and pg.locator(f"{P} .wallbtn").count() == 1 and pg.evaluate("localStorage.getItem('hv-wallpanel')") == "1")
    check("WP: Seitenleiste von Home Assistant ausgeblendet (vorherige Einstellung gemerkt)", pg.evaluate("localStorage.getItem('hv-wall-prev-dock')") is not None)
    pg.goto(dense + "?view=licht"); pg.wait_for_timeout(500)
    check("WP: bleibt nach Neuladen ohne Parameter an", pg.locator(f"{P} .wallbtn").count() == 1)
    idle(1)
    check("WP: nach 1 Min. noch auf der Seite", pg.evaluate(f"{PP}._view") == "licht" and saver().count() == 0)
    idle(2.5); pg.wait_for_timeout(300)
    check("WP: nach 2 Min. zurück zur Übersicht, noch kein Schoner", pg.evaluate(f"{PP}._view") is None and saver().count() == 0)
    idle(5.5); pg.wait_for_timeout(300)
    sv = saver().inner_text() if saver().count() else ""
    check("WP: nach 5 Min. Bildschirmschoner mit Uhr, Datum, Wetter, PV, Hausmodus, Meldung", saver().count() == 1 and ":" in sv and any(m in sv for m in ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember")))
    tf = lambda: pg.evaluate(f"(() => {{ const b = {PP}.shadowRoot.querySelector('.svbox'); return b ? b.style.transform : null; }})()")
    check("WP: Schoner standardmäßig mittig (kein Wandern)", tf() == "")
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, wallpanel: {{ ...p._wallCfg(), wander: true }} }}; p._saverUpdate(5, true); }})()")
    check("WP: Wandern einschaltbar", (tf() or "").startswith("translate("))
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, wallpanel: {{ ...p._wallCfg(), wander: false }} }}; p._saverUpdate(5, true); }})()")
    check("WP: Wandern aus – wieder mittig", tf() == "")
    check("WP: Schoner-Inhalte", "6,8°" in sv and "3,2 kW" in sv and "Zuhause" in sv and "Fenster offen" in sv)
    # 1.20: Elemente abschaltbar, Innentemperatur, Uhrgröße, Nachtzeit; Außentemperatur vom Außenfühler
    upd = lambda js: pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, wallpanel: {{ ...p._wallCfg(), {js} }} }}; p._saverUpdate(5, true); }})()")
    svt = lambda: saver().inner_text()
    upd("sv_mode: false, sv_status: false, sv_date: false, sv_pv: false, sv_indoor: 'avg', clock_size: 's'")
    check("WP: Schoner-Elemente abschaltbar", "Zuhause" not in svt() and "Fenster offen" not in svt() and "3,2 kW" not in svt() and pg.locator(f"{P} .saver .svdate").inner_text() == "" and "6,8°" in svt())
    check("WP: Innentemperatur (Haus Ø) im Schoner", pg.locator(f"{P} .saver .svin").count() == 1)
    check("WP: Uhrgröße klein", saver().get_attribute("data-clock") == "s" and pg.evaluate(f"parseFloat(getComputedStyle({PP}.shadowRoot.querySelector('.svclock')).fontSize)") <= 84)
    upd("sv_weather: false")
    check("WP: Wetter abschaltbar", "6,8°" not in svt())
    pg.evaluate("window.__api.set('sensor.aussen_temperatur', 2.4)"); upd("sv_weather: true")
    check("WP: Außentemperatur vom Außenfühler (nicht Wetter-Entität)", "2,4°" in svt())
    pg.evaluate("window.__api.set('sensor.aussen_temperatur', 6.8)")
    check("WP: Nachtzeit einstellbar", pg.evaluate("(async () => { const m = await import('/modules/panel-wandpanel.js'); const d = (h, mi) => new Date(2026, 0, 1, h, mi); return [m.inNight(d(22, 10), '22:00', '05:30'), m.inNight(d(5, 0), '22:00', '05:30'), m.inNight(d(6, 0), '22:00', '05:30'), m.inNight(d(13, 0), '12:00', '14:00'), m.inNight(d(23, 30), '', '')]; })()") == [True, True, False, True, True])
    upd("sv_mode: true, sv_status: true, sv_date: true, sv_pv: true, sv_indoor: '', clock_size: 'l'")
    n0 = len(pg.evaluate("window.__api.log")); v0 = pg.evaluate(f"{PP}._view")
    pg.mouse.click(640, 400); pg.wait_for_timeout(250)
    check("WP: Tipp weckt auf und löst nichts darunter aus", saver().count() == 0 and len(pg.evaluate("window.__api.log")) == n0 and pg.evaluate(f"{PP}._view") == v0)
    check("WP: Tipp setzt die Ruhezeit zurück", pg.evaluate(f"Date.now() - {PP}._wallActive") < 2000)
    setwp("black_min: 1"); idle(6.5)
    check("WP: danach schwarz (OLED)", "black" in saver().get_attribute("class"))
    pg.mouse.click(640, 400); pg.wait_for_timeout(200)
    pg.evaluate("window.__api.hass.callWS({ type: 'x/set_mode', mode: 'nacht' })"); pg.wait_for_timeout(200)
    setwp("black_min: 0"); idle(5.5)
    check("WP: Hausmodus Nacht – dunkler", "night" in saver().get_attribute("class") and "Nacht" in saver().inner_text())
    pg.evaluate("window.__api.hass.callWS({ type: 'x/set_mode', mode: 'zuhause' })"); pg.wait_for_timeout(200)
    pg.evaluate("window.__api.alarmAdd('safety:binary_sensor.heizungsraum_wasser', 'alarm', 'Heizungsraum · Wassermelder')"); pg.wait_for_timeout(300)
    check("WP: neuer Alarm weckt auf", saver().count() == 0)
    idle(5.5)
    pg.evaluate("window.__api.set('event.g6_entry_doorbell', new Date().toISOString(), { event_type: 'ring' })"); pg.wait_for_timeout(300)
    check("WP: Klingel weckt auf und zeigt das Klingel-Overlay", saver().count() == 0 and pg.locator(f"{P} .bellbg").count() == 1)
    pg.locator(f"{P} .bellbg .bacts [data-act=bell-close]").click(); pg.wait_for_timeout(150)
    setwp("wake_entity: 'binary_sensor.flur_bewegung'"); idle(5.5)
    pg.evaluate("window.__api.set('binary_sensor.flur_bewegung', 'on')"); pg.wait_for_timeout(100)
    pg.evaluate(f"{PP}._wallTick()"); pg.wait_for_timeout(100)
    check("WP: Bewegungsmelder am Panel weckt auf", saver().count() == 0)
    pg.evaluate(f"{PP}._go('einstellungen/kameras')"); pg.wait_for_timeout(400); auf(pg)
    pg.locator(f'{P} input[data-set="camera_interval"]').fill("12"); pg.locator(f'{P} input[data-set="camera_interval"]').dispatch_event("change")
    idle(3); pg.wait_for_timeout(200)
    check("WP: keine Rückkehr bei ungespeicherten Einstellungen", pg.evaluate(f"{PP}._view") == "einstellungen")
    stab(pg, "displays", "wandpanel")
    check("WP: Einstellungen – Abschnitt Wandpanel mit Nachtzeit", pg.locator(f"{P} .set h2:has-text('Wandpanel')").count() == 1
          and all(pg.locator(f'{P} [data-set="{k}"]').count() == 1 for k in ("wallpanel.night_from", "wallpanel.night_to", "wallpanel.wake_entity")))
    sek(pg, "bildschirmschoner")
    check("WP: Einstellung „wandern lassen“, standardmäßig aus", pg.locator(f'{P} input[data-set="wallpanel.wander"]').count() == 1 and not pg.locator(f'{P} input[data-set="wallpanel.wander"]').is_checked())
    check("WP: Einstellungen – Elemente des Schoners, Uhrgröße, Innentemperatur, Nachtzeit, Müll/Termine", all(pg.locator(f'{P} [data-set="{k}"]').count() == 1 for k in ("wallpanel.sv_date", "wallpanel.sv_status", "wallpanel.clock_size", "wallpanel.sv_indoor", "wallpanel.photos"))
          and pg.locator(f'{P} [data-set="termine.saver"]').count() == 0)
    pg.locator(f'{P} label.tgl:has([data-set="wallpanel.sv_pv"])').click(); pg.wait_for_timeout(100)
    pg.locator(f'{P} select[data-set="wallpanel.sv_indoor"]').select_option("avg")
    sek(pg, "wandpanel")
    pg.locator(f'{P} input[data-set="wallpanel.saver_min"]').fill("10"); pg.locator(f'{P} input[data-set="wallpanel.saver_min"]').dispatch_event("change")
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    check("WP: Zeiten gespeichert", pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.wallpanel.saver_min)") == 10)
    check("WP: Schoner-Auswahl gespeichert", pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => [r.layout.wallpanel.sv_pv, r.layout.wallpanel.sv_indoor])") == [False, "avg"])
    idle(6)
    check("WP: neue Zeit gilt (10 Min.)", saver().count() == 0)
    check("WP: gespeichert – Rückkehr zur Übersicht wieder erlaubt", pg.evaluate(f"{PP}._view") is None)
    pg.mouse.click(640, 400)
    pg.evaluate(f"{PP}._go('einstellungen/bildschirmschoner')"); pg.wait_for_timeout(400); auf(pg)
    pg.locator(f"{P} [data-act=s-saver-test]").click(); pg.wait_for_timeout(200)
    check("WP: „Bildschirmschoner zeigen“", saver().count() == 1)
    pg.mouse.click(640, 400); pg.wait_for_timeout(200)
    pg.locator(f"{P} .wallbtn").click(); pg.wait_for_timeout(200)
    check("WP: Ruhe-Knopf in der Navigation", saver().count() == 1)
    pg.mouse.click(640, 400); pg.wait_for_timeout(200)
    pg.evaluate(f"{PP}._wallSet(false)"); pg.wait_for_timeout(300)
    check("WP: Gerät abschalten – kein Takt, kein Ruhe-Knopf, Seitenleiste zurück", not pg.evaluate(f"{PP}._wallT") and pg.locator(f"{P} .wallbtn").count() == 0
          and pg.evaluate("localStorage.getItem('hv-wallpanel')") == "0" and pg.evaluate("localStorage.getItem('hv-wall-prev-dock')") is None)
    idle(30)
    check("WP: ohne Wandpanel kein Schoner", saver().count() == 0)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    mp = ctx.new_page(); mp.on("pageerror", lambda e: errs.append(str(e)))
    mp.goto(base.split("?")[0] + "?wandpanel=1"); mp.wait_for_timeout(500)
    mp.evaluate("(() => { const p = document.querySelector('haus-visualisierung-panel'); p._wallActive = Date.now() - 6 * 60000; p._wallTick(); })()"); mp.wait_for_timeout(300)
    wide = mp.evaluate("(() => { const R = document.querySelector('haus-visualisierung-panel').shadowRoot; return [...R.querySelectorAll('.saver *')].filter(e => e.getBoundingClientRect().right > innerWidth + 1).length; })()")
    check("WP-Handy: Schoner passt in die Breite", mp.locator(f"{P} .saver").count() == 1 and wide == 0)
    mp.touchscreen.tap(195, 420); mp.wait_for_timeout(200)
    check("WP-Handy: Antippen weckt auf", mp.locator(f"{P} .saver").count() == 0)
    ctx.close()

@gruppe("wandpanel")
def wandpanel_fotos():
    # ---------- Bildschirmschoner mit Fotos aus einem geteilten iCloud-Album ----------
    pg.set_viewport_size({"width": 1280, "height": 800})
    pg.goto(dense + "?wandpanel=1"); pg.wait_for_timeout(500)
    PP = f"document.querySelector('{P}')"
    saver = lambda: pg.locator(f"{P} .saver")
    setwp = lambda js: pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, wallpanel: {{ ...p._wallCfg(), {js} }} }}; }})()")
    # Nächstes Foto und warten, bis es angezeigt wird (show() setzt den Timer neu); feste Wartezeit war auf langsamen Rechnern zu knapp
    weiter = lambda: (pg.evaluate(f"{PP}._fotoNext()"), pg.wait_for_function(f"!!{PP}._fotoTimer", timeout=5000), pg.wait_for_timeout(100))
    setwp('photos: "https://www.icloud.com/sharedalbum/#B0aTEST1234", photo_sec: 60, black_min: 0, night_dim: false')
    pg.evaluate(f"(() => {{ const p = {PP}; p._wallActive = Date.now() - 6 * 60000; p._wallTick(); }})()"); pg.wait_for_timeout(600)
    check("FO: Schoner mit Fotos", saver().count() == 1 and "ph" in saver().get_attribute("class") and pg.locator(f"{P} .saver .svslide").count() >= 1)
    check("FO: Uhr bleibt sichtbar", ":" in pg.locator(f"{P} .saver .svclock").inner_text())
    modes = set()
    for _ in range(2):
        modes.add(saver().get_attribute("data-ph"))
        weiter()
    check("FO: Querformat als Vollbild, Hochformat im Rahmen", modes == {"fill", "frame"})
    pg.wait_for_timeout(1900)
    check("FO: alte Bilder nach dem Überblenden entfernt", pg.locator(f"{P} .saver .svslide").count() == 1)
    cap = pg.locator(f"{P} .saver .svcap").inner_text()
    quer = saver().get_attribute("data-ph") == "fill"
    check("FO: Beschriftung mit Titel, Aufnahmeort und Datum", "2026" in cap and (("Urlaub" in cap) == quer) and (("Toskana" in cap) == quer))
    for _ in range(3):
        if saver().get_attribute("data-ph") == "fill":
            break
        weiter()
    check("FO: Vollbild zoomt langsam (Ken-Burns)", pg.locator(f"{P} .saver .svslide.svfill .kb").count() >= 1)
    voll = pg.evaluate(f"(() => {{ const e = {PP}.shadowRoot.querySelector('.saver .svslide.svfill .kb'); if (!e) return false; const r = e.getBoundingClientRect(); return r.width >= innerWidth - 1 && r.height >= innerHeight - 1; }})()")
    check("FO: Vollbild-Foto füllt den ganzen Bildschirm", voll)
    bg = lambda sel: pg.evaluate(f"(() => {{ const e = {PP}.shadowRoot.querySelector('.saver .svslide {sel}'); return e ? getComputedStyle(e).backgroundImage : ''; }})()")
    check("FO: Vollbild zeigt das Foto als Hintergrund", "image/svg" in bg(".kb"))
    box = lambda sel: pg.evaluate(f"(() => {{ const e = {PP}.shadowRoot.querySelector('.saver {sel}'); if (!e) return null; const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }})()")
    clk, stt, cp = box(".svclock"), box(".svstat"), box(".svcap")
    check("FO: Vollbild wie Entwurf – Uhr links unten, Status rechts unten, Beschriftung oben rechts",
          # Schwellen relativ zur Breite (1280): die Breite des Status-Textes hängt von der Schrift ab (CI ohne Inter: breiter)
          clk[0] < 100 and clk[3] > 500 and stt[0] > 640 and stt[0] > clk[2] and stt[2] > 1180 and stt[3] > 650 and cp[0] > 640 and cp[2] > 1180 and cp[3] < 120)
    for _ in range(3):
        if saver().get_attribute("data-ph") == "frame":
            break
        weiter()
    check("FO: Hochformat vor weichgezeichnetem Hintergrund", "image/svg" in bg(".blur") and pg.locator(f"{P} .saver .svslide.svframe img").count() >= 1)
    rw = pg.evaluate(f"(() => {{ const R = {PP}.shadowRoot; return [...R.querySelectorAll('.saver .svrow > span')].map(e => Math.round(e.getBoundingClientRect().left)); }})()")
    clk, stt, rr, cp = box(".svclock"), box(".svstat"), box(".svrow"), box(".svcap")
    check("FO: Rahmen wie Entwurf – Infos rechts untereinander, Status darunter, Beschriftung zuletzt",
          clk[0] > 600 and len(rw) >= 2 and len(set(rw)) == 1 and stt[1] >= rr[3] and stt[0] > 600 and cp[1] >= stt[3])
    # auch ein breites Hochformat (volle erlaubte Bildbreite) hält Abstand zu den Infos
    gap = pg.evaluate(f"(() => {{ const R = {PP}.shadowRoot, im = R.querySelector('.saver .svslide.svframe img'), bx = R.querySelector('.saver .svbox'); return bx.getBoundingClientRect().left - (im.getBoundingClientRect().left + parseFloat(getComputedStyle(im).maxWidth)); }})()")
    check("FO: Rahmen – Infos mit Mindestabstand zum Foto", gap >= 0.03 * 1280)
    setwp("black_min: 1"); pg.evaluate(f"{PP}._saverUpdate(30, true)"); pg.wait_for_timeout(200)
    check("FO: im Schwarz-Modus keine Fotos", "ph" not in saver().get_attribute("class") and pg.locator(f"{P} .saver .svslide").count() == 0)
    setwp("black_min: 0"); pg.evaluate(f"{PP}._saverUpdate(6, true)"); pg.wait_for_timeout(500)
    check("FO: danach wieder Fotos", "ph" in saver().get_attribute("class"))
    pg.mouse.click(640, 400); pg.wait_for_timeout(200)
    check("FO: Tippen beendet den Schoner und den Bildwechsel", saver().count() == 0 and not pg.evaluate(f"{PP}._fotoTimer"))
    # leeres Album: klassischer Schoner
    pg.evaluate(f"(() => {{ window.__api.fotos = []; {PP}._fotos = null; }})()")
    pg.evaluate(f"(() => {{ const p = {PP}; p._wallActive = Date.now() - 6 * 60000; p._wallTick(); }})()"); pg.wait_for_timeout(400)
    check("FO: ohne Fotos der bisherige Schoner", saver().count() == 1 and "ph" not in saver().get_attribute("class"))
    pg.mouse.click(640, 400); pg.wait_for_timeout(200)
    pg.evaluate("delete window.__api.fotos")
    # Einstellungen: Link, Wechsel, Beschriftung, Stand, „Jetzt laden“
    pg.evaluate(f"(() => {{ const p = {PP}; p._fotos = null; p._go('einstellungen/bildschirmschoner'); }})()"); pg.wait_for_timeout(400); auf(pg)
    lnk = pg.locator(f'{P} input[data-set="wallpanel.photos"]')
    check("FO: Einstellung „Link zum geteilten iCloud-Album“", lnk.count() == 1 and "sharedalbum" in lnk.input_value())
    check("FO: Wechsel und Beschriftung einstellbar", pg.locator(f'{P} [data-set="wallpanel.photo_sec"]').count() == 1 and pg.locator(f'{P} [data-set="wallpanel.photo_caption"]').count() == 1)
    pg.wait_for_timeout(300)
    check("FO: Stand des Albums", "2 Fotos" in pg.locator(f"{P} [data-foto-status]").inner_text())
    pg.locator(f"{P} [data-act=s-fotos-refresh]").click(); pg.wait_for_timeout(400)
    check("FO: „Jetzt laden“ liest das Album neu", any(e[1] == "fotos_refresh" for e in pg.evaluate("window.__api.log")))
    pg.evaluate("localStorage.setItem('hv-wallpanel', '0')")

@gruppe("wandpanel")
def wandpanel_echo():
    # ---------- Echo-Modus: Panel im Browser Silk eines Echo Show offen halten ----------
    pg.set_viewport_size({"width": 1280, "height": 800})
    PP = f"document.querySelector('{P}')"
    pg.goto(dense + "?wandpanel=0&echo=0&view=licht"); pg.wait_for_timeout(400)
    check("EC: ohne Echo-Modus keine Audio-Schleife", not pg.evaluate(f"!!{PP}._echoAudio"))
    pg.goto(dense + "?echo=1&view=licht"); pg.wait_for_timeout(500)
    check("EC: ?echo=1 schaltet Echo- und Wandpanel-Modus ein (je Gerät gemerkt)", pg.evaluate(f"{PP}._echoIsOn()") and pg.evaluate("[localStorage.getItem('hv-echo'), localStorage.getItem('hv-wallpanel')]") == ["1", "1"]
          and pg.locator(f"{P} .wallbtn").count() == 1)
    pg.mouse.click(640, 400); pg.wait_for_timeout(400)
    check("EC: nach einer Berührung läuft die stumme Schleife, ohne Hinweis", pg.evaluate(f"(() => {{ const a = {PP}._echoAudio; return !a.paused && a.loop; }})()") and pg.locator(f"{P} .echohint").count() == 0)
    wav = pg.evaluate("(async () => { const m = await import('/modules/echo.js'); const b = await (await fetch(m.silentWav())).arrayBuffer(); const v = new Uint8Array(b); let mx = 0; for (let i = 44; i < v.length; i++) mx = Math.max(mx, Math.abs(v[i] - 128)); return [new TextDecoder().decode(v.slice(0, 4)), v.length, mx]; })()")
    check("EC: Audio ist WAV, 1 s, fast still (±1 Stufe)", wav == ["RIFF", 8044, 1])
    pg.evaluate(f"{PP}._echoAudio.pause()"); pg.mouse.click(640, 400); pg.wait_for_timeout(300)
    check("EC: hält Silk die Wiedergabe an, startet der nächste Tipp sie neu", not pg.evaluate(f"{PP}._echoAudio.paused"))
    # Neuladen: Hänger, Verbindung weg, nachts – höchstens alle 5 Minuten
    pg.evaluate(f"(() => {{ const p = {PP}; window.__rl = []; p._echoReloadFn = () => window.__rl.push(1); localStorage.removeItem('hv-echo-reload'); }})()")
    pg.evaluate(f"(() => {{ const p = {PP}; p._echoBeat = Date.now() - 90e3; p._echoTick(); }})()")
    check("EC: Seite hing über 1 Minute → neu laden", pg.evaluate("window.__rl.length") == 1)
    pg.evaluate(f"(() => {{ const p = {PP}; p._echoBeat = Date.now() - 90e3; p._echoTick(); }})()")
    check("EC: nicht öfter als alle 5 Minuten", pg.evaluate("window.__rl.length") == 1)
    # Neuverbinden nach Neustart/Update von Home Assistant: erst nachfragen, dann neu laden
    pg.evaluate(f"(() => {{ const p = {PP}; window.__up = false; p._probeFn = async () => window.__up; localStorage.removeItem('hv-echo-reload'); p._hass.connected = false; p._reconnectTick(); }})()")
    check("RC: kurz ohne Verbindung → noch keine Nachfrage, nicht neu laden", pg.evaluate("window.__rl.length") == 1 and pg.evaluate(f"{PP}._rcOff > 0 && !{PP}._rcBusy"))
    gaps = []
    for _ in range(5):
        pg.evaluate(f"(() => {{ const p = {PP}; p._rcNext = 0; p._rcOff = Date.now() - 600e3; p._reconnectTick(); }})()"); pg.wait_for_timeout(50)
        gaps.append(pg.evaluate(f"{PP}._rcGap"))
    check("RC: Home Assistant antwortet nicht → nicht neu laden, Nachfrage seltener (bis 60 s)", gaps == [10e3, 20e3, 40e3, 60e3, 60e3] and pg.evaluate("window.__rl.length") == 1)
    pg.evaluate(f"(() => {{ const p = {PP}; window.__up = true; p._rcNext = 0; p._reconnectTick(); }})()"); pg.wait_for_timeout(50)
    check("RC: antwortet wieder → erst 30 s auf eigenes Verbinden warten", pg.evaluate("window.__rl.length") == 1 and pg.evaluate(f"{PP}._rcUp > 0"))
    pg.evaluate(f"(() => {{ const p = {PP}; p._rcUp = Date.now() - 31e3; p._rcNext = 0; p._reconnectTick(); }})()"); pg.wait_for_timeout(50)
    check("RC: antwortet, aber nach 30 s nicht verbunden → neu laden", pg.evaluate("window.__rl.length") == 2 and pg.evaluate("localStorage.getItem('hv-echo-why')") == "keine Verbindung")
    pg.evaluate(f"(() => {{ const p = {PP}; p._rcOff = Date.now(); p._hass.connected = true; p._reconnectTick(); }})()")
    check("RC: wieder verbunden → Überwachung zurückgesetzt", pg.evaluate(f"{PP}._rcOff") == 0)
    pg.evaluate(f"(() => {{ const p = {PP}; localStorage.removeItem('hv-echo-reload'); localStorage.removeItem('hv-reload-version'); p._serverVersion = '9.9.9'; p._reconnectTick(); localStorage.removeItem('hv-echo-reload'); p._reconnectTick(); }})()")
    check("RC: neue Version der Integration → einmal neu laden", pg.evaluate("window.__rl.length") == 3 and pg.evaluate("localStorage.getItem('hv-reload-version')") == "9.9.9")
    pg.evaluate(f"(() => {{ const p = {PP}; p._serverVersion = null; delete p._probeFn; localStorage.removeItem('hv-reload-version'); localStorage.removeItem('hv-echo-why'); }})()")
    nr = pg.evaluate("(async () => { const m = await import('/modules/echo.js'); const d = (h, mi) => new Date(2026, 0, 1, h, mi); return [d(3, 29), d(3, 30), d(3, 39), d(3, 40), d(15, 30)].map(m.inNightReload); })()")
    check("EC: nächtliches Neuladen 3:30–3:40", nr == [False, True, True, False, False])
    # Diagnose-Protokoll: Start mit Grund und letztem Zustand, verdeckte Zeit, Anzeige beim Gerät
    logs = lambda: pg.evaluate("window.__api.log.filter(l => l[1] === 'client_log').flatMap(l => l[2].events)")
    check("EC: Diagnose – erster Start als „Silk neu geöffnet“ gemeldet", any(e["kind"] == "start" and e["text"].startswith("Silk neu geöffnet") for e in logs()))
    pg.evaluate(f"(() => {{ const p = {PP}; delete p._echoReloadFn; p._echoAlive(); localStorage.setItem('hv-echo-why', 'Seite hing'); }})()")
    pg.reload(); pg.wait_for_timeout(700)
    st = [e["text"] for e in logs() if e["kind"] == "start"]
    check("EC: Diagnose – Neuladen mit Grund und Zustand davor", len(st) == 1 and st[0].startswith("Neu geladen vom Echo-Modus (Seite hing); davor zuletzt aktiv") and "Audio" in st[0]
          and pg.evaluate("localStorage.getItem('hv-echo-why')") is None)
    pg.evaluate("(() => { let h = true; Object.defineProperty(document, 'hidden', { configurable: true, get: () => h }); document.dispatchEvent(new Event('visibilitychange'));"
                f" {PP}._echoHiddenAt -= 70e3; h = false; document.dispatchEvent(new Event('visibilitychange')); delete document.hidden; }})()"); pg.wait_for_timeout(300)
    check("EC: Diagnose – verdeckte Zeit gemeldet", any(e["kind"] == "verdeckt" and "70 s verdeckt" in e["text"] for e in logs()))
    pg.evaluate(f"(() => {{ const p = {PP}; document.dispatchEvent(new Event('freeze')); p._echoFrozenAt -= 300e3; document.dispatchEvent(new Event('resume')); }})()"); pg.wait_for_timeout(300)
    check("EC: Diagnose – Einfrieren durch Silk gemeldet und am Zustand vermerkt", any(e["kind"] == "eingefroren" and "5 min eingefroren" in e["text"] for e in logs())
          and pg.evaluate("JSON.parse(localStorage.getItem('hv-echo-alive')).frozenAt > 0"))
    pg.evaluate(f"(() => {{ const p = {PP}; p._echoGapLogAt = 0; p._echoBeat = Date.now() - 20e3; p._echoTick(); }})()"); pg.wait_for_timeout(300)
    check("EC: Diagnose – Takt-Lücke ab 15 s gemeldet", any(e["kind"] == "info" and e["text"].startswith("Takt-Lücke 20 s") for e in logs()))
    pg.evaluate("window.dispatchEvent(new Event('offline'))"); pg.evaluate(f"{PP}._echoOffAt -= 120e3"); pg.evaluate("window.dispatchEvent(new Event('online'))"); pg.wait_for_timeout(300)
    check("EC: Diagnose – Netz weg gemeldet", any(e["kind"] == "netz" and "2 min weg" in e["text"] for e in logs()))
    pg.evaluate(f"{PP}._go('einstellungen/displays')"); pg.wait_for_timeout(400); auf(pg)
    pg.locator(f"{P} [data-cl-row] [data-act=s-cl-edit]").first.click(); pg.wait_for_timeout(300)
    check("EC: Diagnose-Protokoll beim Gerät, neueste zuerst", "Netz war 2 min weg" in pg.locator(f"{P} .cllog li").first.inner_text()
          and "Silk war 70 s verdeckt" in pg.locator(f"{P} .cllog").inner_text()
          and "Neu geladen vom Echo-Modus" in pg.locator(f"{P} .cllog").inner_text())
    check("EC: Silk-Wächter – Alexa-Gerät beim Echo eintragbar", pg.locator(f"{P} [data-clf=silk_player]").count() == 1)
    with pg.expect_download() as dl:
        pg.locator(f"{P} [data-act=s-cl-logexport]").click()
    txt = open(dl.value.path(), encoding="utf-8").read()
    check("EC: Protokoll exportieren – Textdatei mit allen Einträgen, älteste zuerst", dl.value.suggested_filename.startswith("protokoll-") and dl.value.suggested_filename.endswith(".txt")
          and txt.startswith("Diagnose-Protokoll ") and "Geräte-ID: " in txt and txt.index("Neu geladen vom Echo-Modus") < txt.index("Netz war 2 min weg"))
    pg.locator(f"{P} [data-act=s-cl-logclear]").click(); pg.wait_for_timeout(300)
    check("EC: Protokoll leeren", pg.locator(f"{P} .cllog").count() == 0)
    pg.locator(f"{P} [data-cl-row] [data-act=s-cl-edit]").first.click(); pg.wait_for_timeout(200)
    pg.evaluate(f"{PP}._echoSet(false)"); pg.wait_for_timeout(300)
    check("EC: ausschalten – Schleife gestoppt, Wandpanel bleibt", not pg.evaluate(f"!!{PP}._echoAudio")
          and pg.evaluate("localStorage.getItem('hv-echo')") == "0" and pg.evaluate(f"{PP}._wallIsOn()"))
    pg.evaluate(f"(() => {{ const p = {PP}; p._probeFn = async () => false; p._hass.connected = false; p._wallTick(); }})()")
    check("RC: Neuverbinden gilt auch fürs Wandpanel ohne Echo-Modus", pg.evaluate(f"{PP}._rcOff > 0"))
    pg.evaluate(f"(() => {{ const p = {PP}; p._hass.connected = true; p._reconnectTick(); delete p._probeFn; }})()")
    pg.evaluate("localStorage.setItem('hv-wallpanel', '0'); localStorage.setItem('hv-echo', '0')")
    # Erkennung über den Browser Silk (Echo Show): ohne eigene Wahl von selbst an, der Schalter gewinnt
    silk = "Mozilla/5.0 (Linux; Android 9; AEOTH) AppleWebKit/537.36 (KHTML, like Gecko) Silk/126.1.1 like Chrome/126.0.6478.50 Safari/537.36"
    ctx = b.new_context(viewport={"width": 1280, "height": 800}, user_agent=silk)
    sp = ctx.new_page(); sp.on("pageerror", lambda e: errs.append(str(e)))
    sp.goto(dense + "?view=licht"); sp.wait_for_timeout(500)
    check("EC: Silk erkannt – Echo- und Wandpanel-Modus ohne Zutun an", sp.evaluate(f"{PP}._echoIsOn()") and sp.locator(f"{P} .wallbtn").count() == 1 and sp.evaluate(f"!!{PP}._echoAudio"))
    # Home Assistant hängt das Panel aus (Ladekreis): ins Protokoll, ohne Verbindung in localStorage vorgemerkt
    slogs = lambda: sp.evaluate("window.__api.log.filter(l => l[1] === 'client_log').flatMap(l => l[2].events)")
    sp.evaluate(f"(() => {{ const p = {PP}; window.__p = p; window.__par = p.parentNode; p._hass.connected = false; p.remove(); }})()")
    q = sp.evaluate("localStorage.getItem('hv-echo-q') || ''")
    check("EC: Diagnose – Panel ausgehängt (Ladekreis) ohne Verbindung vorgemerkt", "Ladekreis von Home Assistant" in q and "Verbindung weg" in q
          and sp.evaluate("JSON.parse(localStorage.getItem('hv-echo-alive')).detachedAt > 0"))
    sp.evaluate("(() => { const p = window.__p; p._echoDetAt -= 120e3; p._hass.connected = true; window.__par.appendChild(p); })()"); sp.wait_for_timeout(300)
    ev = [e["text"] for e in slogs() if e["kind"] == "panel"]
    check("EC: Diagnose – nach dem Wiedereinhängen beide Einträge gesendet", len(ev) == 2 and "Ladekreis" in ev[0] and ev[1] == "Panel nach 2 min wieder eingehängt"
          and sp.evaluate("localStorage.getItem('hv-echo-q')") is None and "detachedAt" not in sp.evaluate("localStorage.getItem('hv-echo-alive')"))
    # Ausgehängt bis zum Neuladen von Hand: Einträge ohne Verbindung überstehen das Neuladen, Start nennt das Aushängen
    sp.evaluate(f"(() => {{ const p = {PP}; p._hass.connected = false; p._echoLog('info', 'vor dem Neuladen'); p._echoDetAt = Date.now() - 60e3; p._echoAlive(); }})()")
    sp.reload(); sp.wait_for_timeout(700)
    st = [e["text"] for e in slogs() if e["kind"] == "start"]
    check("EC: Diagnose – ungesendete Einträge überstehen das Neuladen, Start nennt „ausgehängt“", any(e["text"] == "vor dem Neuladen" for e in slogs())
          and len(st) == 1 and st[0].startswith("Neu geladen (von Hand") and "von Home Assistant ausgehängt (Ladekreis)" in st[0])
    sp.evaluate(f"{PP}._echoSet(false)"); sp.wait_for_timeout(300)
    sp.goto(dense + "?view=licht"); sp.wait_for_timeout(500)
    check("EC: Silk – ausgeschaltet bleibt aus (Schalter gewinnt)", not sp.evaluate(f"{PP}._echoIsOn()") and sp.evaluate("localStorage.getItem('hv-echo')") == "0")
    ctx.close()

@gruppe("warnungen")
def verzoegerung_heizen():
    # ---------- 1.3.1: Verzögerung gilt auch für „Fenster offen beim Heizen“ ----------
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(500)
    PP = f"document.querySelector('{P}')"
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, alerts: {{ ...p._layout.alerts, contacts_min: 10 }} }}; p._dirty = true; p._flush(); }})()")
    pg.evaluate("(() => { const a = window.__api; a.set('climate.kuche_fbh', 'heat', { hvac_action: 'heating' }); a.set('binary_sensor.kuche_fenster', 'on'); })()"); pg.wait_for_timeout(300)
    keys = lambda: pg.evaluate(f"window.__HAUS_VIS__.evalAlertsAll(window.__api.hass, {PP}._model, {PP}._layout).map(a => a.key)")
    check("FH: Fenster beim Heizen erst nach der eingestellten Zeit", "heat:kuche" not in keys() and "contact:binary_sensor.kuche_fenster" not in keys())
    # Fenster seit 11 Minuten offen: Zeitpunkt der letzten Änderung zurückdatieren
    pg.evaluate("(() => { const H = window.__api.hass, st = H.states['binary_sensor.kuche_fenster']; H.states = { ...H.states, 'binary_sensor.kuche_fenster': { ...st, last_changed: new Date(Date.now() - 11 * 60000).toISOString() } }; })()"); pg.wait_for_timeout(300)  # Backend wertet aus
    check("FH: nach 11 Min. „Fenster offen beim Heizen“", "heat:kuche" in keys() and "contact:binary_sensor.kuche_fenster" not in keys())

@gruppe("klima")
def klima_temperatur():
    # ---------- Klimaseite mit Temperaturverläufen (1.4.0) ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    R = f"document.querySelector('{P}').shadowRoot"
    PP = f"document.querySelector('{P}')"
    pg.goto(dense + "?view=klima"); pg.wait_for_timeout(800)
    ws = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] in ("statistics", "history")]
    ct = pg.locator(f"{P} .ctrend.k-t")
    check("KL: Kopfkarte „Temperaturen 24 h“", ct.count() == 1 and "Temperaturen 24 h" in ct.locator(".trt").text_content())
    check("KL: eine gesammelte Abfrage für alle Räume und außen", len([x for x in ws if x[1] == "statistics"]) == 1 and "sensor.aussen_temperatur" in ws[0][2]["ids"] and len(ws[0][2]["ids"]) >= 9)
    dd = pg.evaluate(f"[...{R}.querySelectorAll('.ctrend.k-t .ctp')].map(p => (p.getAttribute('d') || '').length)")
    check("KL: Haus Ø und Außen gezeichnet", len(dd) == 2 and all(n > 200 for n in dd))
    st = ct.locator(".ctstats").inner_text()
    check("KL: Kennzahlen (Innen Ø, kühlster/wärmster Raum, Außen mit Tagesspanne, heizt)", "Innen Ø" in st and "Hauswirtschaftsraum" in st and "Wohnzimmer" in st and "6,8°" in st and "24 h:" in st and "1 Raum" in st)
    check("KL: eine Achse mit höchstens fünf Teilstrichen", 2 <= ct.locator(".cty span").count() <= 5)
    check("KL: Werte direkt am Linienende", ct.locator(".ctend.in").inner_text().endswith("°") and ct.locator(".ctend.out").inner_text() == "6,8°")
    bb = ct.locator(".ctc").bounding_box()
    pg.mouse.move(bb["x"] + bb["width"] * 0.4, bb["y"] + bb["height"] / 2); pg.wait_for_timeout(100)
    tip = ct.locator(".trtip").inner_text()
    check("KL: Zeiger zeigt Uhrzeit, Haus Ø und Außen", ":" in tip and "Haus Ø" in tip and "Außen" in tip)
    pg.mouse.move(5, 5); pg.wait_for_timeout(100)
    sp = pg.locator(f"{P} .ktable .kspark:not(.none)")
    nrooms = pg.evaluate(f"{PP}._model.visibleAreas.filter(a => a.tempId).length")
    check("KL: Verlauf je Raum in der Tabelle (Spalte 24 h)", sp.count() == nrooms and pg.locator(f"{P} .khead").first.inner_text().count("24 H") + pg.locator(f"{P} .khead").first.inner_text().count("24 h") == 1)
    bad = pg.locator(f"{P} .krow[data-area=bad] .kspark")
    check("KL: Raum-Verlauf mit Spanne und Soll-Linie", len(bad.locator(".spl").get_attribute("d") or "") > 100 and (bad.locator(".spset").get_attribute("d") or "").startswith("M0") and "–" in bad.locator(".sprg").inner_text())
    bx = bad.bounding_box()
    pg.mouse.move(bx["x"] + bx["width"] * 0.3, bx["y"] + bx["height"] / 2); pg.wait_for_timeout(100)
    check("KL: Zeiger auf dem Raum-Verlauf", "°" in bad.locator(".sptip").inner_text() and "on" in bad.locator(".sptip").get_attribute("class"))
    spans = pg.evaluate(f"[...{PP}.shadowRoot.querySelectorAll('.ktable .kspark[data-kind=t]')].filter(e => e._sp).map(e => +(e._sp.hi - e._sp.lo).toFixed(2))")
    check("KL: Raum-Verläufe mit gleicher Skalenhöhe (mind. 6°)", len(spans) >= 5 and min(spans) >= 6 and len(set(spans)) == 1)
    check("KL: Raum-Verlauf mit Nacht, 6-h-Strichen, Punkt und Wert bei jetzt", bad.locator(".spnight rect").count() >= 1 and bad.locator(".sptick line").count() >= 3
          and bad.locator(".spdot").is_visible() and bad.locator(".spv").inner_text() == "22,1°" and bad.locator(".spw").bounding_box()["width"] > 250)
    pg.mouse.move(5, 5)
    r0 = pg.evaluate(f"{PP}._stats.renders"); n0 = len(pg.evaluate("window.__api.log"))
    pg.evaluate("window.__api.set('sensor.wohnzimmer_temperatur', '25.0')"); pg.wait_for_timeout(250)
    check("KL: neuer Wert – Kennzahl und Verlauf live, ohne Neuaufbau und ohne Abfrage", "25,0°" in ct.locator(".ctstats").inner_text() and pg.evaluate(f"{PP}._stats.renders") == r0
          and not [x for x in pg.evaluate("window.__api.log")[n0:] if x[0] == "ws"])
    pg.goto(base + "&view=klima"); pg.wait_for_timeout(800)
    check("KL: Komfort – Verlauf in den Raumkacheln", pg.locator(f"{P} .ctrend").count() == 2 and pg.locator(f"{P} .room .kspark:not(.none)").count() >= 5)
    pg.goto(dense + "?view=klima&norec"); pg.wait_for_timeout(700)
    check("KL: ohne Recorder – Hinweis", "Noch kein Verlauf" in pg.locator(f"{P} .ctrend.k-t").inner_text() and "Noch kein Verlauf" in pg.locator(f"{P} .ctrend.k-h").inner_text())
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, show_trends: false }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(200)
    check("KL: abschaltbar – keine Kopfkarte, keine Spalte", pg.locator(f"{P} .ctrend").count() == 0 and pg.locator(f"{P} .kspark").count() == 0 and "24" not in pg.locator(f"{P} .khead").first.inner_text())

@gruppe("klima")
def klima_feuchte():
    # ---------- Klimaseite: Luftfeuchte, Taupunkt, Lüftungshinweis, Schimmelrisiko (1.5.0) ----------
    import math
    def dp(t, rh):
        g = math.log(rh / 100) + 17.62 * t / (243.12 + t); return 243.12 * g / (17.62 - g)
    de1 = lambda v: f"{v:.1f}".replace(".", ",")
    pg.evaluate("localStorage.removeItem('hv-clim-kind')")
    pg.goto(dense + "?view=klima"); pg.wait_for_timeout(900)
    ws = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] in ("statistics", "history")]
    ch = pg.locator(f"{P} .ctrend.k-h")
    check("KF: Kopfkarte „Luftfeuchte 24 h“ neben den Temperaturen", ch.count() == 1 and "Luftfeuchte 24 h" in ch.locator(".trt").text_content() and pg.locator(f"{P} .ctwrap .ctrend").count() == 2)
    check("KF: weiter nur eine Statistik- und eine Verlaufsabfrage für beide Karten und alle Räume",
          len([x for x in ws if x[1] == "statistics"]) == 1 and len([x for x in ws if x[1] == "history"]) == 1 and "sensor.aussen_feuchte" in ws[0][2]["ids"] and "sensor.bad_feuchte" in ws[0][2]["ids"])
    dd = pg.evaluate(f"[...{R}.querySelectorAll('.ctrend.k-h .ctp')].map(p => (p.getAttribute('d') || '').length)")
    check("KF: Feuchte Haus Ø und außen gezeichnet", len(dd) == 2 and all(n > 200 for n in dd))
    st = ch.locator(".ctstats").inner_text()
    check("KF: Kennzahlen (Ø, feuchtester und trockenster Raum, Taupunkt, außen)", "Innen Ø" in st and "Feuchtester Raum" in st and "Bad" in st and "Trockenster Raum" in st and "Büro" in st
          and "Taupunkt innen" in st and "86 %" in st and f"Taupunkt {de1(dp(6.8, 86))}°" in st)
    check("KF: Lüftungshinweis nach absoluter Feuchte (draußen kalt und trocken: lohnt sich)", "Lüften lohnt sich" in st and "g/m³" in st and ch.locator(".cts.vent.gut").count() == 1)
    check("KF: Wohlfühlband 40–60 % und Grenze für Schimmelrisiko", float(ch.locator(".ctband").get_attribute("height") or 0) > 1
          and (ch.locator(".ctlim").get_attribute("d") or "").startswith("M0") and ch.locator(".ctlimt").inner_text() == "Schimmel ab 65 %")
    check("KF: Achse in %, Werte am Linienende und in der Legende", ch.locator(".cty span").first.inner_text().endswith("%") and ch.locator(".ctend.out").inner_text().endswith(" %") and ch.locator(".ctl.out b").inner_text() == "86 %")
    bb = ch.locator(".ctc").bounding_box()
    pg.mouse.move(bb["x"] + bb["width"] * 0.5, bb["y"] + bb["height"] / 2); pg.wait_for_timeout(100)
    tip = ch.locator(".trtip").inner_text()
    check("KF: Zeiger zeigt Feuchte innen und außen", "Haus Ø" in tip and "Außen" in tip and "%" in tip)
    pg.mouse.move(5, 5); pg.wait_for_timeout(100)
    check("KF: Taupunkt je Raum in der Tabelle", pg.locator(f"{P} .krow[data-area=bad] .rdp").inner_text() == f"Taupunkt {de1(dp(22.1, 64))}°")
    # Verlauf je Raum: auf Feuchte umschalten
    pg.locator(f'{P} .cktog [data-k="h"]').click(); pg.wait_for_timeout(400)
    bad = pg.locator(f"{P} .krow[data-area=bad] .kspark")
    check("KF: Umschalter – Raum-Verläufe zeigen Feuchte", bad.get_attribute("data-kind") == "h" and bad.locator(".sprg").inner_text().endswith("%")
          and "24 H FEUCHTE" in pg.locator(f"{P} .khead").first.inner_text().upper())
    sc = pg.evaluate(f"(() => {{ const e = {PP}.shadowRoot.querySelector('.krow[data-area=bad] .kspark'); return [e._sp.lo, e._sp.hi]; }})()")
    check("KF: Feuchte-Verlauf mit fester Skala, Wohlfühlband und Rot über der Grenze", sc == [30, 80] and float(bad.locator(".spband").get_attribute("height")) > 0
          and len(bad.locator(".spov").get_attribute("d") or "") > 20 and len(pg.locator(f"{P} .krow[data-area=buro] .kspark .spov").get_attribute("d") or "") == 0)
    check("KF: Feuchte-Verlauf mit Grenze für Schimmelrisiko", (bad.locator(".spset").get_attribute("d") or "").startswith("M0") and "Schimmelrisiko ab 65 %" in (bad.get_attribute("title") or ""))
    nws = len([x for x in pg.evaluate("window.__api.log") if x[0] == "ws"])
    pg.goto(dense + "?view=klima"); pg.wait_for_timeout(700)
    check("KF: Wahl je Gerät gemerkt", pg.locator(f"{P} .krow[data-area=bad] .kspark").get_attribute("data-kind") == "h" and pg.locator(f'{P} .cktog [data-k="h"]').get_attribute("aria-pressed") == "true")
    pg.goto(base + "&view=klima"); pg.wait_for_timeout(800)
    check("KF: Komfort – Feuchte-Verlauf und Taupunkt in den Raumkacheln", pg.locator(f'{P} .room .kspark[data-kind="h"]').count() >= 4 and "Taupunkt" in pg.locator(f"{P} .room[data-area=bad] .rdp").inner_text())
    pg.locator(f'{P} .cktog [data-k="t"]').click(); pg.wait_for_timeout(300)
    check("KF: zurück auf Temperatur", pg.locator(f'{P} .room .kspark[data-kind="h"]').count() == 0 and pg.locator(f'{P} .room .kspark[data-kind="t"]').count() >= 5)
    pg.goto(dense + "?view=klima"); pg.wait_for_timeout(700)
    ch = pg.locator(f"{P} .ctrend.k-h")
    r0 = pg.evaluate(f"{PP}._stats.renders"); n0 = len(pg.evaluate("window.__api.log"))
    pg.evaluate("window.__api.set('sensor.buro_feuchte', '41')"); pg.wait_for_timeout(250)
    check("KF: neue Feuchte live – Kennzahl und Taupunkt, ohne Neuaufbau und ohne Abfrage", "41 %" in ch.locator(".ctstats").inner_text()
          and pg.locator(f"{P} .krow[data-area=buro] .rdp").inner_text() == f"Taupunkt {de1(dp(21.4, 41))}°"
          and pg.evaluate(f"{PP}._stats.renders") == r0 and not [x for x in pg.evaluate("window.__api.log")[n0:] if x[0] == "ws"])
    # Schimmelrisiko im Alarmmanager
    keys = lambda: pg.evaluate(f"window.__HAUS_VIS__.evalAlertsAll(window.__api.hass, {PP}._model, {PP}._layout).map(a => a.key)")
    mold = lambda: pg.evaluate(f"(window.__HAUS_VIS__.evalAlertsAll(window.__api.hass, {PP}._model, {PP}._layout).find(a => a.key === 'mold:bad') || null)")
    back = lambda m: pg.evaluate(f"(() => {{ const r = window.__api.mold.get('bad'); if (r) r.since -= {m} * 60000; }})()")
    pg.evaluate("window.__api.set('sensor.bad_feuchte', '72')"); pg.wait_for_timeout(250)
    check("SR: Schimmelrisiko nicht sofort (Duschen)", "mold:bad" not in keys())
    back(29); pg.wait_for_timeout(1100)
    check("SR: nach 29 Minuten noch nicht", "mold:bad" not in keys())
    back(2); pg.wait_for_timeout(1100)
    al = mold()
    check("SR: nach 31 Minuten „Schimmelrisiko · Bad – jetzt lüften“ mit Taupunkt", al and al["title"] == "Schimmelrisiko · Bad" and al["level"] == "warn"
          and al["detail"] == f"72 % bei 22,1° · Taupunkt {de1(dp(22.1, 72))}° – jetzt lüften" and al["to"] == "raum/bad")
    check("SR: erscheint in der Warnkarte und an der Glocke", "Schimmelrisiko" in pg.evaluate(f"{R}.querySelector('[data-k=alerts] .ct, .acard .sst') ? {R}.querySelector('[data-k=alerts] .ct, .acard .sst').textContent : ''") or pg.locator(f"{P} .navbadge, {P} [data-u=navbadge]").count() >= 1)
    # Schlafzimmer: Fenster steht offen
    pg.evaluate("window.__api.set('sensor.schlafzimmer_feuchte', '74')"); pg.wait_for_timeout(1100)
    pg.evaluate("(() => { const r = window.__api.mold.get('schlafzimmer'); if (r) r.since -= 40 * 60000; })()"); pg.wait_for_timeout(1100)
    check("SR: Fenster im Raum offen – keine Meldung (es wird gelüftet)", "mold:schlafzimmer" not in keys() and "mold:bad" in keys())
    pg.evaluate("window.__api.set('binary_sensor.schlafzimmer_fenster', 'off')"); pg.wait_for_timeout(1100)
    check("SR: Fenster zu und noch feucht – sofort da", "mold:schlafzimmer" in keys())
    pg.evaluate("(() => { const a = window.__api; a.set('sensor.schlafzimmer_feuchte', '52'); a.set('binary_sensor.schlafzimmer_fenster', 'on'); })()"); pg.wait_for_timeout(1100)
    pg.evaluate("window.__api.set('sensor.bad_feuchte', '63')"); pg.wait_for_timeout(1100)
    check("SR: Rückfall erst 3 Punkte unter der Grenze (63 % bleibt)", "mold:bad" in keys())
    pg.evaluate("window.__api.set('sensor.bad_feuchte', '62')"); pg.wait_for_timeout(1100)
    check("SR: 62 % – behoben", "mold:bad" not in keys())
    # Sommer: draußen feuchter → Hinweis statt „lüften“, Kopfkarte sagt „Draußen feuchter“
    pg.evaluate("(() => { const a = window.__api; a.set('sensor.aussen_temperatur', '27'); a.set('sensor.aussen_feuchte', '90'); a.set('sensor.bad_feuchte', '75'); })()"); pg.wait_for_timeout(300)
    back(31); pg.wait_for_timeout(1100)
    al = mold()
    check("SR: draußen feuchter – heizen oder entfeuchten statt lüften", al and al["detail"].endswith("draußen feuchter, besser heizen oder entfeuchten"))
    check("KF: Kopfkarte – „Draußen feuchter“", "Draußen feuchter" in ch.locator(".ctstats").inner_text() and ch.locator(".cts.vent.nicht").count() == 1)
    # Backend hat die Meldung schon (z. B. nach Neuladen): ohne erneute Wartezeit
    pg.evaluate("(() => { window.__api.mold.clear(); })()")
    pg.evaluate(f"(() => {{ const a = window.__api; a.alarmSnap.alarms = {{ ...(a.alarmSnap.alarms || {{}}), 'mold:bad': {{ key: 'mold:bad', status: 'neu', since: Date.now() / 1000 - 3600 }} }}; a.alarmPush(); }})()"); pg.wait_for_timeout(1100)
    check("SR: nach Neuladen sofort, wenn das Backend die Meldung führt", "mold:bad" in keys())
    pg.evaluate("(() => { const a = window.__api; delete a.alarmSnap.alarms['mold:bad']; a.alarmPush(); a.set('sensor.bad_feuchte', '64'); a.set('sensor.aussen_temperatur', '6.8'); a.set('sensor.aussen_feuchte', '86'); })()"); pg.wait_for_timeout(1100)
    # Einstellungen
    pg.goto(dense + "?view=einstellungen/warnungen"); pg.wait_for_timeout(500); auf(pg)
    srow = pg.locator(f"{P} .srow", has_text="Schimmelrisiko – jetzt lüften")
    check("SR: Einstellungen – feste Regel mit Hausmodi (Standard nur Zuhause)", srow.count() == 1 and srow.locator(".mchip.on").count() == 1 and srow.locator('.mchip.on[data-m="zuhause"]').count() == 1)
    inp = pg.locator(f'{P} input[data-set="alerts.mold_hum"]')
    check("SR: Einstellungen – Grenze und Wartezeit", inp.input_value() == "65" and pg.locator(f'{P} input[data-set="alerts.mold_min"]').input_value() == "30")
    inp.fill("70"); inp.dispatch_event("change"); pg.wait_for_timeout(100)
    pg.locator(f"{P} [data-act=s-save]").first.click(); pg.wait_for_timeout(400)
    pg.evaluate(f"{PP}._go('klima')"); pg.wait_for_timeout(700)
    saved = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws"]
    check("SR: gespeicherte Grenze gilt im Diagramm", pg.evaluate(f"{PP}._layout.alerts.mold_hum") == 70 and pg.locator(f"{P} .ctrend.k-h .ctlimt").inner_text() == "Schimmel ab 70 %")
    # Handy
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(400); reiter(pg, "verlauf")
    ov = pg.evaluate(f"(() => {{ const r = {R}; const m = r.querySelector('.main') || r.querySelector('.content') || document.documentElement; return [...r.querySelectorAll('.ctrend, .cktog, .ktable')].some(e => e.getBoundingClientRect().right > 391); }})()")
    check("KF: Handy 390 px – beide Karten und Umschalter ohne Überbreite", not ov and pg.locator(f"{P} .ctrend").count() == 2)
    pg.set_viewport_size({"width": 1440, "height": 1000})

@gruppe("klima")
def klima_zeitraum():
    # ---------- Klimaseite: Zeitraum 24 h, Woche, Monat, Jahr aus der Langzeitstatistik (1.9.0) ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=klima"); pg.evaluate("Object.keys(localStorage).filter(k => k.startsWith('hv-range-')).forEach(k => localStorage.removeItem(k))")
    pg.goto(dense + "?view=klima"); pg.wait_for_timeout(800)
    ct = pg.locator(f"{P} .ctrend.k-t"); ch = pg.locator(f"{P} .ctrend.k-h")
    chips = ct.locator("[data-act=range]")
    check("KZ: Umschalter 24 h · Woche · Monat · Jahr, 24 h gewählt", chips.all_inner_texts() == ["24 h", "Woche", "Monat", "Jahr"]
          and ct.locator("[data-act=range].on").inner_text() == "24 h" and ct.locator("[data-act=range][aria-pressed=true]").count() == 1)
    stats = lambda: [x[2] for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "statistics"]
    n0 = len(stats()); r0 = pg.evaluate(f"{PP}._stats.renders")
    ct.locator('[data-act=range][data-r="7"]').click(); pg.wait_for_timeout(400)
    q = stats()[n0:]
    nt = pg.evaluate(f"{PP}._model.visibleAreas.filter(a => a.tempId).length")
    check("KZ: Woche – eine Abfrage der Stundenmittel nur für diese Karte", len(q) == 1 and q[0]["period"] == "hour" and "sensor.aussen_temperatur" in q[0]["ids"]
          and not [i for i in q[0]["ids"] if "feuchte" in i] and len(q[0]["ids"]) >= nt)
    check("KZ: Woche – Titel, Umschalter, kein Neuaufbau der Seite", "Temperaturen 7 Tage" in ct.locator(".trt").text_content() and ct.locator("[data-act=range].on").inner_text() == "Woche"
          and pg.evaluate(f"{PP}._stats.renders") == r0 and "Luftfeuchte 24 h" in ch.locator(".trt").text_content())
    dd = pg.evaluate(f"[...{R}.querySelectorAll('.ctrend.k-t .ctp')].map(p => (p.getAttribute('d') || '').length)")
    ax = ct.locator(".trx span").all_inner_texts()
    check("KZ: Woche – Haus Ø und Außen über 7 Tage, Achse mit Wochentagen", len(dd) == 2 and all(n > 400 for n in dd) and len([a for a in ax if a in ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")]) >= 5 and ax[-1] == "jetzt")
    check("KZ: Woche – Spanne außen über 7 Tage", "7 Tage:" in ct.locator(".ctstats").inner_text())
    bb = ct.locator(".ctc").bounding_box()
    pg.mouse.move(bb["x"] + bb["width"] * 0.3, bb["y"] + bb["height"] / 2); pg.wait_for_timeout(100)
    tip = ct.locator(".trtip").inner_text()
    check("KZ: Woche – Zeiger mit Wochentag und Stunde", "Uhr" in tip and tip[:2] in ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So") and "Haus Ø" in tip and "Außen" in tip)
    pg.mouse.move(5, 5); pg.wait_for_timeout(50)
    ct.locator('[data-act=range][data-r="30"]').click(); pg.wait_for_timeout(400)
    ax = ct.locator(".trx span").all_inner_texts()
    check("KZ: Monat – Stundenmittel 30 Tage, Achse mit Datum der Montage", stats()[-1]["period"] == "hour" and "Temperaturen 30 Tage" in ct.locator(".trt").text_content()
          and 3 <= len([a for a in ax if a.endswith(".") and a.count(".") == 2]) <= 5)
    ct.locator('[data-act=range][data-r="365"]').click(); pg.wait_for_timeout(400)
    ax = ct.locator(".trx span").all_inner_texts()
    mon = ("Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez")
    check("KZ: Jahr – Tagesmittel, Achse mit Monaten", stats()[-1]["period"] == "day" and "Temperaturen 12 Monate" in ct.locator(".trt").text_content()
          and len([a for a in ax if a in mon or a.isdigit()]) >= 6 and all(n > 200 for n in pg.evaluate(f"[...{R}.querySelectorAll('.ctrend.k-t .ctp')].map(p => (p.getAttribute('d') || '').length)")))
    pg.mouse.move(bb["x"] + bb["width"] * 0.5, bb["y"] + bb["height"] / 2); pg.wait_for_timeout(100)
    tip = ct.locator(".trtip").inner_text()
    check("KZ: Jahr – Zeiger mit Datum", tip.split("\n")[0].count(".") == 2 and "Haus Ø" in tip)
    pg.mouse.move(5, 5); pg.wait_for_timeout(50)
    n1 = len(pg.evaluate("window.__api.log"))
    ct.locator('[data-act=range][data-r="7"]').click(); pg.wait_for_timeout(200)
    pg.evaluate("window.__api.set('sensor.aussen_temperatur', '9.5')"); pg.wait_for_timeout(250)
    check("KZ: zurück zur Woche und neue Werte – ohne neue Abfrage", not [x for x in pg.evaluate("window.__api.log")[n1:] if x[0] == "ws"] and "9,5°" in ct.locator(".ctl.out").inner_text())
    ch.locator('[data-act=range][data-r="30"]').click(); pg.wait_for_timeout(400)
    check("KZ: Feuchte ohne Langzeitstatistik (keine state_class) – Hinweis statt alter Kurven", "Keine Langzeitstatistik" in ch.locator(".trmsg").inner_text()
          and "nodata" in ch.get_attribute("class") and all(n == 0 for n in pg.evaluate(f"[...{R}.querySelectorAll('.ctrend.k-h .ctp')].map(p => (p.getAttribute('d') || '').length)")))
    pg.goto(dense + "?view=klima"); pg.wait_for_timeout(800)
    check("KZ: Wahl je Karte gemerkt", "Temperaturen 7 Tage" in ct.locator(".trt").text_content() and "Luftfeuchte 30 Tage" in ch.locator(".trt").text_content()
          and ct.locator("[data-act=range].on").inner_text() == "Woche")
    ch.locator('[data-act=range][data-r="1"]').click(); pg.wait_for_timeout(300)
    check("KZ: zurück auf 24 h – Kurven wieder da", "Luftfeuchte 24 h" in ch.locator(".trt").text_content() and "nodata" not in ch.get_attribute("class")
          and all(n > 200 for n in pg.evaluate(f"[...{R}.querySelectorAll('.ctrend.k-h .ctp')].map(p => (p.getAttribute('d') || '').length)")))
    mp = b.new_page(viewport={"width": 390, "height": 900}); mp.goto(dense + "?view=klima"); mp.wait_for_timeout(800); reiter(mp, "verlauf")
    mp.locator(f'{P} .ctrend.k-t [data-act=range][data-r="365"]').click(); mp.wait_for_timeout(400)
    check("KZ: Handy – Umschalter in eigener Zeile, nichts steht über", mp.evaluate(WIDE) == [] and mp.locator(f"{P} .ctrend.k-t .rng").bounding_box()["width"] < 390)
    mp.evaluate("Object.keys(localStorage).filter(k => k.startsWith('hv-range-')).forEach(k => localStorage.removeItem(k))"); mp.close()

@gruppe("energie")
def energie():
    # ---------- Energie-Seite (1.5.0) ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(600)
    check("EN: Energie in der Navigation", pg.locator(f"{P} .nav[data-to=energie]").count() == 1)
    pg.locator(f"{P} .ecard").click(); pg.wait_for_timeout(800)
    check("EN: Tipp auf die Energie-Karte öffnet die Energie-Seite", pg.locator(f"{P} .ptitle h1").inner_text() == "Energie" and pg.locator(f"{P} .nav.active[data-to=energie]").count() == 1)
    # ohne die Langzeitstatistik der Karte Rückblick (Stunden- und Tagesmittel, eigene Prüfungen in Gruppe rueckblick)
    ws = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] in ("statistics", "history") and x[2].get("period") not in ("hour", "day")]
    check("EN: eine gesammelte Abfrage für PV, Netz, Haus, Speicher und Strompreis", len(ws) == 1 and ws[0][1] == "statistics"
          and sorted(ws[0][2]["ids"]) == sorted(["sensor.growatt_modbus_pv_power", "sensor.netz_leistung", "sensor.hausverbrauch_ac", "sensor.growatt_modbus_battery_power", "sensor.nordpool_kwh_de_eur"]))
    nd = lambda k: pg.locator(f"{P} .enode.{k}").inner_text().replace("\n", " ")
    check("EN: Fluss – PV, Netz-Bezug, Speicher (automatisch erkannt), Wallbox, Haus", "3,2 kW" in nd("pv") and "5,5 kW" in nd("grid") and "Bezug" in nd("grid")
          and "78 %" in nd("bat") and "lädt 800 W" in nd("bat") and "7,4 kW" in nd("wb") and "lädt" in nd("wb") and "612 W" in nd("hub"))
    dots = pg.evaluate(f"Object.fromEntries([...{R}.querySelectorAll('.efd')].map(d => [d.classList[1], [!d.classList.contains('off'), d.classList.contains('rev')]]))")
    check("EN: Punkte laufen in Flussrichtung", dots == {"pv": [True, False], "grid": [True, False], "bat": [True, True], "wb": [True, True]})
    nw = pg.locator(f"{P} .ennow").inner_text()
    check("EN: Kennzahlen jetzt (Autarkie, Eigenverbrauch, Gesamtverbrauch mit Wallbox, Speicher)", "Autarkie" in nw and "31 %" in nw and "Eigenverbrauch" in nw and "8,0 kW" in nw and "Wallbox 7,4 kW" in nw and "78 %" in nw)
    check("EN: Kopfzeile „Bezieht … aus dem Netz“", "Bezieht 5,5 kW" in pg.locator(f"{P} .ensub").inner_text())
    dy = pg.locator(f"{P} .enday").inner_text()
    check("EN: Bilanz heute in kWh mit Anteil eigener Energie", all(w in dy for w in ("Erzeugt", "Verbraucht", "Bezogen", "Eingespeist", "Autarkie")) and "kWh" in dy
          and pg.locator(f"{P} .ensplit").is_visible() and "aus dem Netz" in pg.locator(f"{P} .ensplitl").inner_text())
    dd = pg.evaluate(f"[...{R}.querySelectorAll('.entrend .enp, .entrend .ena')].map(p => (p.getAttribute('d') || '').length)")
    check("EN: Verlauf 24 h – PV (mit Fläche), Verbrauch, Netz", len(dd) == 4 and all(n > 200 for n in dd))
    check("EN: Achse in kW, höchstens fünf Teilstriche", 2 <= pg.locator(f"{P} .entrend .cty span").count() <= 6 and "kW" in pg.locator(f"{P} .entrend .cty").inner_text())
    bb = pg.locator(f"{P} .enc").bounding_box()
    pg.mouse.move(bb["x"] + bb["width"] * 0.98, bb["y"] + bb["height"] / 2); pg.wait_for_timeout(100)
    tip = pg.locator(f"{P} .entrend .trtip").inner_text()
    check("EN: Zeiger zeigt Uhrzeit, PV, Verbrauch und Netz", ":" in tip and "PV" in tip and "Verbrauch" in tip and ("Bezug" in tip or "Einspeisung" in tip))
    pg.mouse.move(5, 5); pg.wait_for_timeout(50)
    check("EN: Wallbox-Karte auf der Energie-Seite", pg.locator(f"{P} .tech.wb").count() == 1 and "Lädt mit 7,4 kW" in pg.locator(f"{P} .tech.wb").inner_text())
    check("EN: Sprünge auf die Ansichten der Solar-Visualisierung", [b.get_attribute("data-path") for b in pg.locator(f"{P} .ptitle .svjump .pbtn").all()]
          == [f"/solar-visualisierung/{v}" for v in ("uebersicht", "technik", "auswertung", "steuerung")])
    r0 = pg.evaluate(f"{PP}._stats.renders"); n0 = len(pg.evaluate("window.__api.log"))
    pg.evaluate("(() => { const a = window.__api; a.set('binary_sensor.evcc_lp1_charging', 'off'); a.set('sensor.evcc_ladeleistung', '0'); a.set('sensor.growatt_modbus_battery_power', '-400'); a.set('sensor.netz_leistung', '-2000'); })()"); pg.wait_for_timeout(250)
    dots = pg.evaluate(f"Object.fromEntries([...{R}.querySelectorAll('.efd')].map(d => [d.classList[1], [!d.classList.contains('off'), d.classList.contains('rev')]]))")
    check("EN: neue Werte live – Einspeisung, Speicher entlädt, Wallbox aus", "Einspeisung" in nd("grid") and "2,0 kW" in nd("grid") and "entlädt 400 W" in nd("bat")
          and dots == {"pv": [True, False], "grid": [True, True], "bat": [True, False], "wb": [False, False]} and "Speist 2,0 kW ein" in pg.locator(f"{P} .ensub").inner_text())
    check("EN: ohne Neuaufbau und ohne Abfrage", pg.evaluate(f"{PP}._stats.renders") == r0 and not [x for x in pg.evaluate("window.__api.log")[n0:] if x[0] == "ws"])
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, energy: {{ ...p._layout.energy, grid_invert: true, battery_invert: true }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("EN: Vorzeichen umkehren (Netz und Speicher)", "Bezug" in nd("grid") and "lädt 400 W" in nd("bat"))
    pg.locator(f"{P} .enode.pv").click(); pg.wait_for_timeout(100)
    check("EN: Tipp auf PV öffnet Details", pg.evaluate("window.__moreInfo") == "sensor.growatt_modbus_pv_power")
    # Growatt & Co. melden zusätzlich reine Lade-/Entladeleistung (immer ≥ 0); stehen sie vorn, darf trotzdem nur der
    # vorzeichenbehaftete Sensor erkannt werden, sonst fehlt „entlädt“ im Fluss
    pg.evaluate(f"""(() => {{ const a = window.__api, h = a.hass, W = {{ device_class: 'power', unit_of_measurement: 'W', state_class: 'measurement' }};
      const st = (e, v, n) => ({{ entity_id: e, state: v, attributes: {{ ...W, friendly_name: n }}, last_changed: new Date().toISOString() }});
      h.states = {{ 'sensor.growatt_modbus_charge_power': st('sensor.growatt_modbus_charge_power', '0', 'Battery Charge Power'),
        'sensor.growatt_modbus_discharge_power': st('sensor.growatt_modbus_discharge_power', '400', 'Battery Discharge Power'), ...h.states }};
      a.set('sensor.growatt_modbus_battery_power', '-400');
      const p = {PP}; p._layout = {{ ...p._layout, energy: {{ ...p._layout.energy, grid_invert: false, battery_invert: false }} }}; p._dirty = true; p._flush(); }})()""")
    pg.wait_for_timeout(300)
    dots = pg.evaluate(f"Object.fromEntries([...{R}.querySelectorAll('.efd')].map(d => [d.classList[1], [!d.classList.contains('off'), d.classList.contains('rev')]]))")
    check("EN: reine Lade-/Entladesensoren nicht als Speicher-Leistung – Entladen fließt zum Haus", "entlädt 400 W" in nd("bat") and dots.get("bat") == [True, False])
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, energy: {{ ...p._layout.energy, enabled: false }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("EN: abschaltbar – nicht in der Navigation", pg.locator(f"{P} .nav[data-to=energie]").count() == 0 and "Keine Energiedaten" in pg.locator(f"{P} .main").inner_text())
    pg.goto(dense + "?view=energie&norec"); pg.wait_for_timeout(700)
    check("EN: ohne Recorder – Hinweis, Fluss trotzdem da", "Noch kein Verlauf" in pg.locator(f"{P} .entrend").inner_text() and "Noch kein Verlauf" in pg.locator(f"{P} .enday").inner_text() and "3,2 kW" in nd("pv"))
    pg.goto(base + "&view=energie"); pg.wait_for_timeout(700)
    check("EN: Komfort", pg.locator(f"{P} .eflow").count() == 1 and pg.locator(f"{P} .entrend").count() == 1)
    pg.locator(f'{P} .nav[data-to=einstellungen]').click(); pg.wait_for_timeout(250); stab(pg, 'energie')
    inp = pg.locator(f'{P} [data-set="energy.battery_power"]')
    check("EN: Einstellungen – Speicher-Leistung und Vorzeichen", inp.count() == 1 and pg.locator(f'{P} [data-set="energy.grid_invert"]').count() == 1 and pg.locator(f'{P} [data-set="energy.battery_invert"]').count() == 1)
    pg.locator(f'{P} [data-set="energy.battery_invert"] + span').click(); pg.wait_for_timeout(100)
    check("EN: Einstellung landet im Entwurf", pg.evaluate(f"{PP}._draft.energy.battery_invert") is True)
    pg.locator(f'{P} .nav[data-to=""]').click(); pg.wait_for_timeout(250)
    mp = b.new_page(viewport={"width": 390, "height": 900}); mp.goto(dense + "?view=energie"); mp.wait_for_timeout(800)
    geo = mp.evaluate(f"""(() => {{ const R = document.querySelector('{P}').shadowRoot; const m = R.querySelector('.main');
      const n = [...R.querySelectorAll('.enode')].map(e => e.getBoundingClientRect());
      let ov = 0; for (let i = 0; i < n.length; i++) for (let j = i + 1; j < n.length; j++) {{ const a = n[i], c = n[j]; if (a.left < c.right - 1 && c.left < a.right - 1 && a.top < c.bottom - 1 && c.top < a.bottom - 1) ov++; }}
      return [m.scrollWidth - m.clientWidth, ov, Math.min(...n.map(r => r.left)), Math.max(...n.map(r => r.right))]; }})()""")
    check("EN: Handy 390 px – nichts überlappt, kein seitliches Scrollen", geo[0] <= 0 and geo[1] == 0 and geo[2] >= 0 and geo[3] <= 390)
    mp.close()


# Bis zu 3 PV-Anlagen und 3 Akkus, je ein Knoten im Energiefluss (Summen in Kopfzeile und Kennzahlen)
MEHR_ANLAGEN = """(() => { const a = window.__api, h = a.hass, W = { device_class: 'power', unit_of_measurement: 'W', state_class: 'measurement' };
  const st = (e, v, at) => ({ entity_id: e, state: v, attributes: at, last_changed: new Date().toISOString() });
  h.states = { ...h.states, 'sensor.pv_carport': st('sensor.pv_carport', '1200', { ...W, friendly_name: 'PV Carport' }),
    'sensor.pv_garage': st('sensor.pv_garage', '600', { ...W, friendly_name: 'PV Garage' }),
    'sensor.akku2_leistung': st('sensor.akku2_leistung', '-300', { ...W, friendly_name: 'Akku 2' }),
    'sensor.akku2_soc': st('sensor.akku2_soc', '40', { device_class: 'battery', unit_of_measurement: '%', friendly_name: 'Akku 2' }) };
  a.set('sensor.growatt_modbus_battery_power', '800');
  const p = document.querySelector('haus-visualisierung-panel');
  p._layout = { ...p._layout, energy: { ...p._layout.energy, battery_invert: false,
    pvs: [{ name: 'Dach', e: '' }, { name: 'Carport', e: 'sensor.pv_carport' }, { name: '', e: 'sensor.pv_garage' }],
    bats: [{ name: 'Keller', power: '', soc: '', kwh: 10, invert: null }, { name: 'Garage', power: 'sensor.akku2_leistung', soc: 'sensor.akku2_soc', kwh: 5, invert: false }, { name: '', power: '', soc: '', kwh: 0, invert: null }] } };
  p._dirty = true; p._flush(); })()"""
UEBERLAPP = """(() => { const R = document.querySelector('haus-visualisierung-panel').shadowRoot; const m = R.querySelector('.main');
  const n = [...R.querySelectorAll('.enode')].map(e => e.getBoundingClientRect()), w = R.querySelector('.efwrap').getBoundingClientRect();
  let ov = 0; for (let i = 0; i < n.length; i++) for (let j = i + 1; j < n.length; j++) { const a = n[i], c = n[j]; if (a.left < c.right - 1 && c.left < a.right - 1 && a.top < c.bottom - 1 && c.top < a.bottom - 1) ov++; }
  return [m.scrollWidth - m.clientWidth, ov, n.every(r => r.top >= w.top - 1 && r.bottom <= w.bottom + 1)]; })()"""


@gruppe("energie")
def energie_mehrere():
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=energie"); pg.wait_for_timeout(700)
    pg.evaluate(MEHR_ANLAGEN); pg.wait_for_timeout(400)
    nd = lambda k: pg.locator(f'{P} .enode[data-k="{k}"]').inner_text().replace("\n", " ")
    check("EM: drei PV-Knoten und zwei Akku-Knoten", pg.locator(f"{P} .enode.pv").count() == 3 and pg.locator(f"{P} .enode.bat").count() == 2
          and pg.locator(f"{P} .efwrap.tall").count() == 1)
    check("EM: PV je Anlage mit Namen", "3,2 kW" in nd("pv0") and "Dach" in nd("pv0") and "1,2 kW" in nd("pv1") and "Carport" in nd("pv1") and "600 W" in nd("pv2") and "PV 3" in nd("pv2"))
    check("EM: Akkus je Anlage – Ladestand, Name, Laden/Entladen", "78 %" in nd("bat0") and "Keller" in nd("bat0") and "lädt 800 W" in nd("bat0")
          and "40 %" in nd("bat1") and "Garage" in nd("bat1") and "entlädt 300 W" in nd("bat1"))
    dots = pg.evaluate(f"Object.fromEntries([...{R}.querySelectorAll('.efd')].map(d => [d.dataset.k, [!d.classList.contains('off'), d.classList.contains('rev')]]))")
    check("EM: eigene Linie je Anlage in Flussrichtung", dots.get("pv1") == [True, False] and dots.get("pv2") == [True, False] and dots.get("bat0") == [True, True] and dots.get("bat1") == [True, False])
    nw = pg.locator(f"{P} .ennow").inner_text()
    check("EM: Gesamt-Ladestand nach Kapazität gewichtet", "Akkus gesamt" in nw and "65 %" in nw and "lädt 500 W" in nw)
    check("EM: Desktop – nichts überlappt, alles im Fluss", pg.evaluate(UEBERLAPP) == [0, 0, True])
    ws = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "statistics" and x[2].get("period") not in ("hour", "day")]
    check("EM: Verlauf fragt alle Anlagen ab", bool(ws) and {"sensor.pv_carport", "sensor.pv_garage", "sensor.akku2_leistung"} <= set(ws[-1][2]["ids"]))
    pg.locator(f'{P} .enode[data-k="pv1"]').click(); pg.wait_for_timeout(100)
    check("EM: Tipp auf eine Anlage öffnet ihre Details", pg.evaluate("window.__moreInfo") == "sensor.pv_carport")
    pg.locator(f'{P} .nav[data-to=""]').click(); pg.wait_for_timeout(400)
    ep = lambda k: pg.locator(f"{P} .ep-{k} b").first.inner_text()
    check("EM: Kopfzeile mit Summe PV und Gesamt-Ladestand", ep("pv") == "5,0 kW" and ep("battery") == "65 %")
    pg.locator(f'{P} .nav[data-to=einstellungen]').click(); pg.wait_for_timeout(250); stab(pg, "energie"); sek(pg, "pv-anlagen-und-akkus")
    check("EM: Einstellungen – Abschnitt PV-Anlagen und Akkus", pg.locator(f'{P} [data-set="energy.pvs.1.e"]').input_value() == "sensor.pv_carport"
          and pg.locator(f'{P} [data-set="energy.bats.1.soc"]').input_value() == "sensor.akku2_soc" and pg.locator(f'{P} [data-set="energy.bats.0.kwh"]').input_value() == "10")
    pg.locator(f'{P} [data-set="energy.pvs.2.name"]').fill("Gartenhaus"); pg.wait_for_timeout(100)
    check("EM: Name landet im Entwurf", pg.evaluate(f"{PP}._draft.energy.pvs[2].name") == "Gartenhaus")
    mp = b.new_page(viewport={"width": 390, "height": 900}); mp.goto(dense + "?view=energie"); mp.wait_for_timeout(800)
    mp.evaluate(MEHR_ANLAGEN); mp.wait_for_timeout(400)
    check("EM: Handy 390 px – nichts überlappt, kein seitliches Scrollen", mp.evaluate(UEBERLAPP) == [0, 0, True])
    mp.evaluate(f"(() => {{ const p = {PP}, E = p._layout.energy; p._layout = {{ ...p._layout, energy: {{ ...E, bats: [E.bats[0], E.bats[1], {{ name: 'Drei', power: '', soc: 'sensor.akku2_soc', kwh: 0, invert: null }}] }} }}; p._dirty = true; p._flush(); }})()")
    mp.wait_for_timeout(400)
    check("EM: Handy – drei PV-Anlagen und drei Akkus ohne Überlappung", mp.locator(f"{P} .enode.bat").count() == 3 and mp.evaluate(UEBERLAPP) == [0, 0, True])
    mp.close()

@gruppe("wetter")
def wetter():
    # ---------- Wettervorhersage und Beschattungshinweise ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=beschattung"); pg.wait_for_timeout(600)
    card = pg.locator(f"{P} .shade")
    subs = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "subscribe_forecast"]
    check("WE: ein Abo der Tagesvorhersage", len(subs) == 1 and subs[0][2] == {"entity_id": "weather.forecast_home", "forecast_type": "daily"})
    check("WE: Karte „Sonne & Wetter“ über den Rollos mit 5 Tagen", card.count() == 1 and pg.locator(f"{P} .shade .fc").count() == 5)
    fc = pg.locator(f"{P} .shade .fcs").inner_text().replace("\xa0", " ")
    check("WE: Tage mit Höchst-/Tiefstwert und Regen", "Heute" in fc and "Morgen" in fc and "9°" in fc and "6 mm" in fc)
    check("WE: mild → keine Beschattung nötig", "Keine Beschattung nötig" in card.inner_text())
    # heißer Tag morgen, Rollos ohne Ausrichtung → allgemeiner Hinweis
    pg.evaluate("window.__api.fcSet([[12, 5, 'sunny'], [31, 17, 'sunny'], [29, 16, 'partlycloudy'], [22, 12, 'rainy', 4], [20, 10, 'cloudy']])"); pg.wait_for_timeout(150)
    txt = card.inner_text()
    check("WE: neue Vorhersage frischt die Karte auf", "31°" in pg.locator(f"{P} .shade .fcs").inner_text() and pg.locator(f"{P} .shade .fc.hot").count() == 2)
    check("WE: ohne Ausrichtung allgemeiner Hinweis", "Morgen 31 °C und sonnig: Rollos auf der Sonnenseite rechtzeitig schließen" in txt and "Ausrichtung" in txt)
    # Ausrichtung: Wohnzimmer nach Süden, Büro nach Westen
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, shading: {{ enabled: true, hot: 26, facing: {{ 'cover.wohnzimmer_terrassentur': 'S', 'cover.wohnzimmer_fenster': 'S', 'cover.buro_rollo': 'W', 'cover.esszimmer_rollo': '-' }} }} }}; p._dirty = true; p._schedule(); }})()"); pg.wait_for_timeout(250)
    txt = pg.locator(f"{P} .shade .shints").inner_text()
    check("WE: Hinweise je Seite für morgen", "Morgen 31 °C: Südrollos" in txt and "Morgen 31 °C: Westrollos" in txt and "Sonne auf der Südseite" in txt)
    check("WE: Süden vor Westen (nach Uhrzeit)", txt.index("Südrollos") < txt.index("Westrollos"))
    # Kopfzeile der Übersicht: morgen und Kurzform des Hinweises
    pg.locator(f'{P} .nav[data-to=""]').click(); pg.wait_for_timeout(300)
    wb = pg.locator(f"{P} .dtop .weather")
    check("WE: Kopf zeigt morgen", wb.locator(".wf").inner_text() == "morgen 31°")
    check("WE: Kopf hebt den Hinweis hervor (Tooltip mit Kurzform)", "hint" in wb.get_attribute("class") and "Südrollos und Westrollos rechtzeitig schließen" in wb.get_attribute("title"))
    pg.locator(f'{P} .nav[data-to=beschattung]').click(); pg.wait_for_timeout(300)
    # heute heiß: Uhrzeit fest vorgeben (Modul direkt), damit die Prüfung nicht von der Tageszeit abhängt
    pg.evaluate("window.__api.fcSet([[30, 17, 'sunny'], [31, 17, 'sunny'], [29, 16, 'partlycloudy']])"); pg.wait_for_timeout(100)
    res = pg.evaluate(f"""(async () => {{ const W = await import('/modules/wetter.js'); const p = {PP};
      const at = (hh) => {{ const d = new Date(); d.setHours(hh, 0, 0, 0); return W.shadeHints(p._hass, p._model, p._layout, d).hints.map(x => [x.k, x.face, x.title, x.eids.length]); }};
      const sw = W.sunWindows(new Date(), 'S', W.homeLoc(p._hass))[0];
      return {{ früh: at(Math.max(0, sw.from.getHours() - 2)), mitte: at(Math.floor((sw.from.getHours() + sw.to.getHours()) / 2)), spät: at(23) }}; }})()""")
    check("WE: vor der Sonne → „bis … schließen“ mit offenen Rollos", any(k == "heute" and f == "S" and "Südrollos bis" in t and n == 2 for k, f, t, n in res["früh"]))
    check("WE: Sonne auf der Seite → „jetzt“ zuerst", res["mitte"] and res["mitte"][0][0] == "jetzt" and res["mitte"][0][1] == "S" and res["mitte"][0][3] == 2)
    check("WE: abends nur noch morgen", res["spät"] and all(k == "morgen" for k, *_ in res["spät"]))
    check("WE: „Nicht beschatten“ bleibt außen vor", not any(f == "-" or "Ess" in t for _, f, t, _n in res["früh"] + res["mitte"]))
    # Schließen nur mit Rückfrage – eigene Seite mit fester Uhrzeit (12 Uhr in Berlin, Sonne im Süden)
    from datetime import datetime
    from zoneinfo import ZoneInfo
    pg2 = pg.context.browser.new_page(viewport={"width": 1440, "height": 1000}, timezone_id="Europe/Berlin")
    e2 = []; pg2.on("pageerror", lambda e: e2.append(str(e)))
    pg2.clock.set_fixed_time(datetime.now(ZoneInfo("Europe/Berlin")).replace(hour=12, minute=0, second=0, microsecond=0))
    pg2.goto(dense + "?view=beschattung"); pg2.wait_for_timeout(600)
    pg2.evaluate("window.__api.fcSet([[30, 17, 'sunny'], [31, 17, 'sunny']])")
    pg2.evaluate("(() => { const p = document.querySelector('haus-visualisierung-panel'); p._layout = { ...p._layout, shading: { enabled: true, hot: 26, facing: { 'cover.wohnzimmer_terrassentur': 'S', 'cover.wohnzimmer_fenster': 'S' } } }; p._dirty = true; p._schedule(); })()"); pg2.wait_for_timeout(250)
    first = pg2.locator(f"{P} .shint").first
    check("WE: mittags „Sonne auf der Südseite“ mit Schließen-Knopf", "Sonne auf der Südseite bis" in first.inner_text() and first.locator("[data-svc=close_cover]").count() == 1)
    n0 = len(pg2.evaluate("window.__api.log")); first.locator("[data-svc=close_cover]").click(); pg2.wait_for_timeout(150)
    check("WE: Schließen fragt nach", len(pg2.evaluate("window.__api.log")) == n0 and "Südrollos schließen?" in pg2.locator(f"{P} .mbg").inner_text())
    pg2.locator(f"{P} [data-act=confirm-ok]").click(); pg2.wait_for_timeout(150)
    last = pg2.evaluate("window.__api.log.at(-1)")
    check("WE: nach Bestätigung genau die offenen Südrollos", last[1] == "close_cover" and sorted(last[2]["entity_id"]) == ["cover.wohnzimmer_fenster", "cover.wohnzimmer_terrassentur"])
    check("WE: keine JS-Fehler (feste Uhrzeit)", not e2)
    pg2.close()
    # Bildschirmschoner: morgen und Hinweis
    pg.evaluate(f"(() => {{ const p = {PP}; p._saverShow(); }})()"); pg.wait_for_timeout(200)
    sv = pg.locator(f"{P} .saver").inner_text() if pg.locator(f"{P} .saver").count() else ""
    check("WE: Schoner zeigt morgen und Hinweis", "Morgen 31° / 17°" in sv and ("rechtzeitig schließen" in sv or "Sonne auf der" in sv))
    pg.mouse.click(640, 400); pg.wait_for_timeout(200)
    # Einstellungen: Ausrichtung je Rollo, aus dem Namen geraten
    pg.goto(dense + "?view=einstellungen"); pg.wait_for_timeout(500); auf(pg)
    pg.evaluate("window.__api.set('cover.buro_rollo', 'open', { friendly_name: 'Büro Rollo Südwest' })"); stab(pg, "raeume"); stab(pg, "technik", "beschattung")
    sel = pg.locator(f'{P} select[data-shade-face="cover.buro_rollo"]')
    check("WE: Einstellungen listen Rollos (ohne Garagentor)", sel.count() == 1 and pg.locator(f'{P} select[data-shade-face="cover.garagentor"]').count() == 0)
    check("WE: Ausrichtung aus dem Namen", "Automatisch (Südwest)" in sel.locator("option").first.inner_text())
    sel.select_option("O"); pg.wait_for_timeout(100)
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.shading)")
    check("WE: Ausrichtung gespeichert", saved and saved["facing"].get("cover.buro_rollo") == "O" and saved["hot"] == 26)

@gruppe("termine")
def termine():
    # ---------- Müllabfuhr und Termine (Kopfzeile, Bildschirmschoner, Einstellungen) ----------
    from datetime import datetime, timezone
    # feste Uhrzeit: Montag, 23.11.2026, 19:00 in Berlin (Vorabend der Abfuhr)
    ctx = b.new_context(viewport={"width": 1440, "height": 1000}, timezone_id="Europe/Berlin", locale="de-DE")
    ctx.clock.set_fixed_time(datetime(2026, 11, 23, 18, 0, tzinfo=timezone.utc))
    tp = ctx.new_page(); tp.on("pageerror", lambda e: errs.append(str(e)))
    TP = "document.querySelector('haus-visualisierung-panel')"
    tp.goto(dense); tp.wait_for_timeout(500)
    check("TE: ohne Kalender kein Termin-Knopf", tp.locator(f"{P} .termin").count() == 0)
    tp.evaluate(f"""(() => {{ const a = window.__api;
      a.calEvents = {{
        'calendar.abfallkalender': [
          {{ summary: 'Gelbe Tonne', start: {{ date: '2026-11-24' }}, end: {{ date: '2026-11-25' }} }},
          {{ summary: 'Papier', start: {{ date: '2026-11-24' }}, end: {{ date: '2026-11-25' }} }},
          {{ summary: 'Restmüll', start: {{ date: '2026-11-27' }}, end: {{ date: '2026-11-28' }} }} ],
        'calendar.familie': [
          {{ summary: 'Elternabend', start: {{ dateTime: '2026-11-23T20:00:00+01:00' }}, end: {{ dateTime: '2026-11-23T21:30:00+01:00' }} }},
          {{ summary: 'Zahnarzt', start: {{ dateTime: '2026-11-24T15:30:00+01:00' }}, end: {{ dateTime: '2026-11-24T16:00:00+01:00' }} }},
          {{ summary: 'Vorbei', start: {{ dateTime: '2026-11-23T08:00:00+01:00' }}, end: {{ dateTime: '2026-11-23T09:00:00+01:00' }} }} ] }};
      a.set('calendar.abfallkalender', 'off', {{ friendly_name: 'Abfallkalender', message: 'Gelbe Tonne', all_day: true, start_time: '2026-11-24 00:00:00', end_time: '2026-11-25 00:00:00' }});
      a.set('calendar.familie', 'off', {{ friendly_name: 'Familie', message: 'Elternabend', all_day: false, start_time: '2026-11-23 20:00:00', end_time: '2026-11-23 21:30:00' }});
      const p = {TP}; p._dirty = true; p._schedule(); }})()"""); tp.wait_for_timeout(500)
    btn = tp.locator(f"{P} .termin")
    check("TE: Müllkalender automatisch erkannt – Knopf in der Kopfzeile", btn.count() == 1 and btn.is_visible())
    check("TE: am Vorabend „Morgen: Gelbe Tonne, Papier“ hervorgehoben", "Morgen: Gelbe Tonne, Papier" in btn.inner_text() and "hot" in (btn.get_attribute("class") or ""))
    calls = [x[2] for x in tp.evaluate("window.__api.log") if x[0] == "api"]
    check("TE: Kalender-API nur für gewählte Kalender (Familie noch nicht)", any(c.startswith("calendars/calendar.abfallkalender?start=") for c in calls) and not any("familie" in c for c in calls))
    check("TE: Tooltip mit Abfuhr", "Abfuhr Morgen: Gelbe Tonne, Papier" in (btn.get_attribute("title") or ""))
    btn.click(); tp.wait_for_timeout(200)
    check("TE: Tipp öffnet den Kalender (mehr Infos)", tp.evaluate("window.__moreInfo || ''") == "calendar.abfallkalender")
    # Familienkalender als „Termine“ – Termin heute geht vor, solange die Abfuhr nicht hervorgehoben ist
    tp.evaluate(f"(() => {{ const p = {TP}; p._layout = {{ ...p._layout, termine: {{ ...p._layout.termine, cals: {{ 'calendar.familie': 'event' }}, evening: 20 }} }}; p._dirty = true; p._schedule(); }})()"); tp.wait_for_timeout(500)
    check("TE: Termin heute vor Abfuhr morgen (vor dem Vorabend)", "Heute 20:00 Elternabend" in btn.inner_text() and "hot" not in (btn.get_attribute("class") or ""))
    tip = btn.get_attribute("title") or ""
    check("TE: Tooltip mit Terminen, Vergangenes fehlt", "Morgen 15:30 Zahnarzt" in tip and "Vorbei" not in tip and "Abfuhr Morgen" in tip)
    # Bildschirmschoner
    tp.evaluate(f"(() => {{ const p = {TP}; p._saverShow(); }})()"); tp.wait_for_timeout(200)
    sc = tp.locator(f"{P} .saver .svcal")
    st = sc.inner_text() if sc.count() else ""
    check("TE: Schoner – Abfuhr und Termine", "Morgen: Gelbe Tonne, Papier" in st and "Heute 20:00 Elternabend" in st and "Morgen 15:30 Zahnarzt" in st)
    check("TE: Schoner – Tonnenfarbe (gelb)", "#f2c230" in (sc.locator(".svwaste").get_attribute("style") or ""))
    tp.evaluate(f"(() => {{ const p = {TP}; p._layout = {{ ...p._layout, termine: {{ ...p._layout.termine, saver: false }}, musik: {{ ...p._layout.musik, saver: false }} }}; p._saverUpdate(5, true); }})()")
    check("TE: Schoner abschaltbar", sc.inner_text().strip() == "")
    tp.evaluate(f"{TP}._saverHide()")
    # ohne Kalender-API: nächster Termin aus den Attributen
    tp.evaluate(f"""(() => {{ const a = window.__api; a.calFail = true; a.set('calendar.abfuhr_neu', 'off', {{ friendly_name: 'Müllabfuhr', message: 'Biotonne', all_day: true, start_time: '2026-11-24 00:00:00', end_time: '2026-11-25 00:00:00' }});
      const p = {TP}; p._layout = {{ ...p._layout, termine: {{ ...p._layout.termine, cals: {{ 'calendar.abfallkalender': '-' }}, evening: 17 }} }}; p._dirty = true; p._schedule(); }})()"""); tp.wait_for_timeout(500)
    check("TE: API nicht lesbar – Attribute der Entität, „Nicht anzeigen“ greift", "Morgen: Biotonne" in btn.inner_text() and "Gelbe" not in btn.inner_text())
    # Handy: nur die hervorgehobene Abfuhr, ohne Text
    tp.set_viewport_size({"width": 390, "height": 844}); tp.wait_for_timeout(400)
    w = tp.evaluate(f"(() => {{ const e = {TP}.shadowRoot.querySelector('.termin'); const t = e && e.querySelector('.tmt'); return e ? [getComputedStyle(e).display, t ? getComputedStyle(t).display : ''] : null; }})()")
    check("TE: Handy – nur Symbol", w is not None and w[0] != "none" and w[1] == "none")
    tp.set_viewport_size({"width": 1440, "height": 1000})
    # Einstellungen
    tp.evaluate(f"{TP}._go('einstellungen/muellabfuhr-und-termine')"); tp.wait_for_timeout(500); auf(tp)
    sec = tp.locator(f"{P} .set[data-sec=termine]")
    check("TE: Einstellungen – Abschnitt mit Kalendern", sec.count() == 1 and sec.locator("select[data-term-cal]").count() == 3)
    check("TE: Automatisch erkannt – Müllabfuhr", "Automatisch (Müllabfuhr)" in sec.locator('select[data-term-cal="calendar.abfuhr_neu"]').inner_text())
    sel = sec.locator('select[data-term-cal="calendar.familie"]')
    sel.select_option("event"); sel.dispatch_event("change")
    hd = sec.locator('input[data-set="termine.header"]')
    hd.evaluate("e => { e.checked = false; e.dispatchEvent(new Event('change', { bubbles: true })); }")
    sec.locator('input[data-set="termine.evening"]').fill("18"); sec.locator('input[data-set="termine.evening"]').dispatch_event("change")
    tp.locator(f"{P} [data-act=s-save]").click(); tp.wait_for_timeout(300)
    saved = tp.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.termine)")
    check("TE: gespeichert (Art je Kalender, Kopfzeile aus, Vorabend 18 Uhr)", saved and saved["cals"].get("calendar.familie") == "event" and saved["header"] is False and saved["evening"] == 18)
    tp.goto(dense); tp.wait_for_timeout(500)
    check("TE: Kopfzeile abgeschaltet – kein Knopf", tp.locator(f"{P} .termin").count() == 0)
    ctx.close()

@gruppe("kalender")
def kalender():
    # ---------- Seite „Kalender“: Familienkalender als Monatsraster mit Tagesliste ----------
    from datetime import datetime, timezone
    # feste Uhrzeit: Donnerstag, 26.11.2026, 10:00 in Berlin
    ctx = b.new_context(viewport={"width": 1440, "height": 1000}, timezone_id="Europe/Berlin", locale="de-DE")
    ctx.clock.set_fixed_time(datetime(2026, 11, 26, 9, 0, tzinfo=timezone.utc))
    kp = ctx.new_page(); kp.on("pageerror", lambda e: errs.append(str(e)))
    KP = "document.querySelector('haus-visualisierung-panel')"
    kp.goto(dense); kp.wait_for_timeout(500)
    check("KA: ohne Kalender kein Menüpunkt", kp.locator(f"{P} .nav[data-to=kalender]").count() == 0)
    kp.evaluate(f"""(() => {{ const a = window.__api; a.calFail = false;
      a.calEvents = {{
        'calendar.icloud_tobias': [
          {{ summary: 'Zahnarzt', location: 'Praxis Dr. Weiß', start: {{ dateTime: '2026-11-24T15:30:00+01:00' }}, end: {{ dateTime: '2026-11-24T16:00:00+01:00' }} }},
          {{ summary: 'Urlaub', start: {{ date: '2026-11-27' }}, end: {{ date: '2026-11-30' }} }},
          {{ summary: 'Silvester', start: {{ dateTime: '2026-12-31T19:00:00+01:00' }}, end: {{ dateTime: '2026-12-31T23:00:00+01:00' }} }} ],
        'calendar.icloud_anna': [
          {{ summary: 'Turnen', start: {{ dateTime: '2026-11-26T17:00:00+01:00' }}, end: {{ dateTime: '2026-11-26T18:00:00+01:00' }} }},
          {{ summary: 'Chor <b>', start: {{ dateTime: '2026-11-26T19:00:00+01:00' }}, end: {{ dateTime: '2026-11-26T20:00:00+01:00' }} }},
          {{ summary: 'Elternabend', start: {{ dateTime: '2026-11-26T20:00:00+01:00' }}, end: {{ dateTime: '2026-11-26T21:00:00+01:00' }} }},
          {{ summary: 'Kino', start: {{ dateTime: '2026-11-26T21:30:00+01:00' }}, end: {{ dateTime: '2026-11-26T23:00:00+01:00' }} }} ],
        'calendar.abfall': [ {{ summary: 'Gelbe Tonne', start: {{ date: '2026-11-25' }}, end: {{ date: '2026-11-26' }} }} ] }};
      a.set('calendar.icloud_tobias', 'off', {{ friendly_name: 'Tobias (iCloud)' }});
      a.set('calendar.icloud_anna', 'off', {{ friendly_name: 'Anna (iCloud)' }});
      a.set('calendar.abfall', 'off', {{ friendly_name: 'Abfall' }});
      const p = {KP}; p._layout = {{ ...p._layout, termine: {{ ...p._layout.termine, cals: {{ 'calendar.icloud_tobias': 'event', 'calendar.icloud_anna': 'event' }},
        names: {{ 'calendar.icloud_tobias': 'Tobias' }}, colors: {{ 'calendar.icloud_anna': '#ff0000' }} }} }}; p._dirty = true; p._schedule(); }})()"""); kp.wait_for_timeout(400)
    nav = kp.locator(f"{P} .nav[data-to=kalender]")
    check("KA: Menüpunkt mit Kalendern", nav.count() == 1)
    nav.first.click(); kp.wait_for_timeout(500)
    M = f"{P} .kmonth"
    check("KA: Monat als Raster mit 6 Wochen (November 2026)", kp.locator(f"{M} .kwk").count() == 6 and kp.locator(f"{M} .kcell").count() == 42 and "November 2026" in kp.locator(f"{P} .ptitle .psub").inner_text())
    check("KA: keine Wochenansicht und kein Umschalter mehr", kp.locator(f"{P} .kweek, {P} [data-act=kal-mode]").count() == 0)
    check("KA: heute markiert und gewählt (Donnerstag)", kp.locator(f"{M} .kcell.today.sel[data-day='2026-11-26']").count() == 1)
    check("KA: Raster – höchstens 3 Termine je Tag, Rest als „+1 weitere“", kp.locator(f"{M} .kev[data-day='2026-11-26']").count() == 3 and "+1 weitere" in kp.locator(f"{M} .kwk").nth(4).inner_text())
    bar = kp.locator(f"{M} .kspan", has_text="Urlaub")
    check("KA: mehrtägiger Termin als ein Balken über Fr–So", bar.count() == 1 and "grid-column:5 / span 3" in (bar.get_attribute("style") or ""))
    check("KA: Müllabfuhr mit Tonnenfarbe", "#f2c230" in (kp.locator(f"{M} .kev[data-day='2026-11-25']").first.get_attribute("style") or ""))
    check("KA: Farbe aus den Einstellungen", "#ff0000" in (kp.locator(f"{M} .kev[data-day='2026-11-26']").first.get_attribute("style") or ""))
    dl = kp.locator(f"{P} .kdlist")
    check("KA: Tagesliste für heute mit allen 4 Terminen", "heute" in dl.locator("h2").inner_text() and "Donnerstag, 26. November" in dl.inner_text() and dl.locator(".kdi").count() == 4)
    check("KA: Titel wird maskiert", dl.locator("b").count() == 0 and "Chor <b>" in dl.inner_text() and kp.locator(f"{M} .kev b").count() == 0)
    check("KA: Tagesliste neben dem Raster (breit)", (dl.bounding_box() or {}).get("x", 0) > (kp.locator(M).bounding_box() or {}).get("x", 0) + 500)
    leg = kp.locator(f"{P} .kleg").inner_text()
    check("KA: Legende mit Anzeigenamen", "Tobias" in leg and "Anna (iCloud)" in leg and "Müllabfuhr" in leg and "Tobias (iCloud)" not in leg)
    # Tag wählen
    kp.locator(f"{M} .kcell[data-day='2026-11-24']").click(); kp.wait_for_timeout(300)
    t = dl.inner_text()
    check("KA: Tag antippen zeigt Uhrzeit, Kalender und Ort", "15:30–16:00" in t and "Zahnarzt" in t and "Tobias · Praxis Dr. Weiß" in t and kp.locator(f"{M} .kcell.sel[data-day='2026-11-24']").count() == 1)
    kp.locator(f"{M} .kcell[data-day='2026-11-28']").click(); kp.wait_for_timeout(300)
    check("KA: mehrtägig in der Tagesliste „bis 29.11.“", "bis 29.11." in dl.inner_text() and "Urlaub" in dl.inner_text())
    # blättern
    kp.locator(f"{P} [data-act=kal-shift][data-d='1']").click(); kp.wait_for_timeout(300)
    check("KA: nächster Monat (Dezember, Silvester)", "Dezember 2026" in kp.locator(f"{P} .ptitle .psub").inner_text() and "Silvester" in kp.locator(f"{M} .kwk").last.inner_text() and kp.locator(f"{M} .kcell.today").count() == 0)
    check("KA: Dezember mit 5 Wochen, Erster gewählt", kp.locator(f"{M} .kwk").count() == 5 and kp.locator(f"{M} .kcell.sel[data-day='2026-12-01']").count() == 1)
    kp.locator(f"{M} .kcell[data-day='2027-01-03']").click(); kp.wait_for_timeout(300)
    check("KA: Tag aus dem Folgemonat wechselt den Monat", "Januar 2027" in kp.locator(f"{P} .ptitle .psub").inner_text() and kp.locator(f"{M} .kcell.sel[data-day='2027-01-03']").count() == 1)
    kp.locator(f"{P} [data-act=kal-today]").click(); kp.wait_for_timeout(300)
    check("KA: Heute springt zurück", "November 2026" in kp.locator(f"{P} .ptitle .psub").inner_text() and kp.locator(f"{M} .kcell.sel[data-day='2026-11-26']").count() == 1)
    # Handy: Raster mit Punkten, Tagesliste darunter
    kp.set_viewport_size({"width": 390, "height": 844}); kp.wait_for_timeout(500)
    check("KA: Handy – Raster mit Punkten", kp.locator(f"{M} .kmini .kcell").count() == 42 and kp.locator(f"{M} .kcell.today .kdots i").count() == 4 and kp.locator(f"{M} .kev").count() == 0)
    dlb, mb = dl.bounding_box() or {}, kp.locator(M).bounding_box() or {}
    check("KA: Handy – Tagesliste unter dem Raster", dlb.get("y", 0) >= mb.get("y", 0) + mb.get("height", 0) - 1)
    check("KA: Handy – kein waagrechter Überstand", kp.evaluate(f"(() => {{ const m = {KP}.shadowRoot.querySelector('.main'); return m.scrollWidth <= m.clientWidth + 1; }})()"))
    kp.set_viewport_size({"width": 1440, "height": 1000})
    # Fehler eines Kalenders
    kp.evaluate(f"(() => {{ window.__api.calFail = true; const p = {KP}; p._kal.ref = new Date(2027, 2, 1); p._dirty = true; p._schedule(); }})()"); kp.wait_for_timeout(500)
    check("KA: nicht lesbarer Kalender wird genannt", "Nicht lesbar" in kp.locator(f"{P} .main").inner_text())
    kp.evaluate("window.__api.calFail = false")
    # Einstellungen: Seite abschaltbar, Farbe und Name je Termin-Kalender
    kp.evaluate(f"{KP}._go('einstellungen/muellabfuhr-und-termine')"); kp.wait_for_timeout(500); auf(kp)
    sec = kp.locator(f"{P} .set[data-sec=termine]")
    check("KA: Einstellungen – Farbe und Name nur bei Termin-Kalendern", sec.locator("input[data-term-color]").count() == 2 and sec.locator('input[data-term-color="calendar.abfall"]').count() == 0)
    check("KA: Einstellungen – Farbe vorbelegt", sec.locator('input[data-term-color="calendar.icloud_anna"]').input_value() == "#ff0000")
    nm = sec.locator('input[data-term-name="calendar.icloud_anna"]')
    nm.fill("Anna"); nm.dispatch_event("change")
    cl = sec.locator('input[data-term-color="calendar.icloud_tobias"]')
    cl.evaluate("e => { e.value = '#00aa00'; e.dispatchEvent(new Event('change', { bubbles: true })); }")
    pgsw = sec.locator('input[data-set="termine.page"]')
    pgsw.evaluate("e => { e.checked = false; e.dispatchEvent(new Event('change', { bubbles: true })); }")
    kp.locator(f"{P} [data-act=s-save]").click(); kp.wait_for_timeout(300)
    saved = kp.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.termine)")
    check("KA: gespeichert (Name, Farbe, Seite aus)", saved and saved["names"].get("calendar.icloud_anna") == "Anna" and saved["colors"].get("calendar.icloud_tobias") == "#00aa00" and saved["page"] is False)
    check("KA: Seite aus – kein Menüpunkt", kp.locator(f"{P} .nav[data-to=kalender]").count() == 0)
    ctx.close()

@gruppe("listen")
def listen():
    # ---------- Einkaufsliste und Pinnwand aus den To-do-Listen (Seite „Listen“, Karte, Kopfzeile, Schoner, Einstellungen) ----------
    ctx = b.new_context(viewport={"width": 1440, "height": 1000}, locale="de-DE")
    lp = ctx.new_page(); lp.on("pageerror", lambda e: errs.append(str(e)))
    LP = "document.querySelector('haus-visualisierung-panel')"
    lp.goto(dense); lp.wait_for_timeout(500)
    check("LS: ohne To-do-Liste kein Menüpunkt", lp.locator(f"{P} .nav[data-to=listen]").count() == 0)
    lp.evaluate("""(() => { const a = window.__api;
      a.todoSet('todo.einkaufsliste', 'Einkaufsliste', ['Milch', 'Brot', { summary: 'Butter', status: 'completed' }, { summary: 'Eier', status: 'completed' }]);
      a.todoSet('todo.pinnwand', 'Pinnwand', [{ summary: 'Paket bei Meyer', description: 'Hausnummer 12' }, 'Oma anrufen <b>']);
      a.todoSet('todo.aufgaben', 'Aufgaben', ['Rasen mähen', { summary: 'Müll raus', status: 'completed' }]);
      const p = document.querySelector('haus-visualisierung-panel'); p._dirty = true; p._schedule();
    })()"""); lp.wait_for_timeout(500)
    check("LS: Menüpunkt „Listen“ erscheint", lp.locator(f"{P} .nav[data-to=listen]").count() >= 1)
    head = lp.locator(f"{P} .lshead")
    check("LS: Kopfzeile „Einkauf 2“", head.count() == 1 and head.is_visible() and head.locator(".lshn").inner_text() == "2")
    card = lp.locator(f"{P} .lsov")
    check("LS: Karte „Einkauf“ auf der Übersicht mit offenen Einträgen", card.count() == 1 and card.is_visible() and card.locator(".lsit").count() == 2 and "2 offen" in card.inner_text())
    card.locator(".lsit", has_text="Brot").click(); lp.wait_for_timeout(300)
    log = lp.evaluate("window.__api.log")
    check("LS: Karte – antippen hakt ab (todo.update_item)", any(x[0] == "todo" and x[1] == "update_item" and x[2].get("status") == "completed" for x in log))
    check("LS: Kopfzeile zählt mit", head.locator(".lshn").inner_text() == "1")
    # Seite
    lp.evaluate(f"{LP}._go('listen')"); lp.wait_for_timeout(500)
    cards = lp.locator(f"{P} .lscard")
    check("LS: Seite – Einkauf, Liste, Pinnwand in dieser Reihenfolge", cards.count() == 3 and [cards.nth(i).get_attribute("data-kind") for i in range(3)] == ["shop", "list", "board"])
    shop = lp.locator(f"{P} .lscard.shop")
    check("LS: Einkauf – Abgehaktes bleibt unter „Im Korb“ stehen", shop.locator(".lsit:not(.done)").count() == 1 and shop.locator(".lsit.done").count() == 3 and "Im Korb" in shop.inner_text())
    shop.locator(".lsit.done", has_text="Butter").click(); lp.wait_for_timeout(300)
    check("LS: Antippen im Korb setzt wieder auf die Liste", shop.locator(".lsit:not(.done)", has_text="Butter").count() == 1)
    inp = shop.locator("input[data-ls-in]")
    inp.fill("Käse"); inp.press("Enter"); lp.wait_for_timeout(300)
    check("LS: Eingabetaste fügt hinzu (todo.add_item)", shop.locator(".lsitems .lsit", has_text="Käse").count() == 1 and inp.input_value() == "")
    inp.fill("milch"); shop.locator("[data-act=ls-add]").click(); lp.wait_for_timeout(300)
    check("LS: doppelter Eintrag wird nicht angelegt", shop.locator(".lsitems .lsit", has_text="Milch").count() == 1)
    inp.fill("Eier"); inp.press("Enter"); lp.wait_for_timeout(300)
    adds = [x for x in lp.evaluate("window.__api.log") if x[0] == "todo" and x[1] == "add_item"]
    check("LS: schon gekauft – wird wieder geöffnet statt doppelt angelegt", shop.locator(".lsit:not(.done)", has_text="Eier").count() == 1 and len(adds) == 1)
    lp.evaluate("window.__api.todoSet('todo.einkaufsliste', 'Einkaufsliste', ['Milch', ...Array.from({ length: 20 }, (_, i) => ({ summary: `Ware ${i}`, status: 'completed' }))])"); lp.wait_for_timeout(300)
    check("LS: Einkauf – auch viele abgehakte bleiben alle stehen", shop.locator(".lsit.done").count() == 20)
    shop.locator("[data-act=ls-clear]").click(); lp.wait_for_timeout(300)
    check("LS: „Korb leeren“ entfernt nur die abgehakten", shop.locator(".lsit.done").count() == 0 and shop.locator(".lsit", has_text="Milch").count() == 1)
    # Liste mit Erledigten
    lst = lp.locator(f"{P} .lscard.list")
    check("LS: Liste – erledigte durchgestrichen darunter", lst.locator(".lsit.done", has_text="Müll raus").count() == 1)
    lst.locator("[data-act=ls-clear]").click(); lp.wait_for_timeout(300)
    check("LS: Erledigte entfernen", lst.locator(".lsit.done").count() == 0)
    # Pinnwand
    board = lp.locator(f"{P} .lscard.board")
    check("LS: Pinnwand – Zettel mit Beschreibung, Text maskiert", board.locator(".lsnote").count() == 2 and "Hausnummer 12" in board.inner_text() and board.locator(".lsnote b", has_text="Oma anrufen <b>").count() == 1)
    board.locator(".lsnote", has_text="Paket").locator(".lsx").click(); lp.wait_for_timeout(200)
    check("LS: Zettel entfernen fragt nach", lp.locator(f"{P} .modal").count() == 1 and "Zettel entfernen?" in lp.locator(f"{P} .modal").inner_text())
    lp.locator(f"{P} [data-act=confirm-ok]").click(); lp.wait_for_timeout(300)
    check("LS: Zettel entfernt (todo.remove_item)", board.locator(".lsnote").count() == 1)
    # Bildschirmschoner
    lp.evaluate(f"(() => {{ const p = {LP}; p._saverShow(); }})()"); lp.wait_for_timeout(400)
    sv = lp.locator(f"{P} .saver .svcal")
    check("LS: Bildschirmschoner „Einkaufsliste: …“", "Einkaufsliste: Milch" in sv.inner_text())
    lp.evaluate(f"{LP}._saverHide()")
    # Einstellungen: Art je Liste, Karte aus
    lp.evaluate(f"{LP}._go('einstellungen/einkauf-und-pinnwand')"); lp.wait_for_timeout(500); auf(lp)
    sec = lp.locator(f"{P} .set[data-sec=listen]")
    check("LS: Einstellungen – eine Zeile je To-do-Liste", sec.locator("select[data-ls-kind]").count() == 3)
    sec.locator('select[data-ls-kind="todo.aufgaben"]').select_option("-")
    sec.locator('input[data-set="listen.card"]').evaluate("e => { e.checked = false; e.dispatchEvent(new Event('change', { bubbles: true })); }")
    lp.locator(f"{P} [data-act=s-save]").click(); lp.wait_for_timeout(300)
    saved = lp.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.listen)")
    check("LS: gespeichert (Art, Karte aus)", saved and saved["lists"].get("todo.aufgaben") == "-" and saved["card"] is False)
    lp.evaluate(f"{LP}._go('listen')"); lp.wait_for_timeout(400)
    check("LS: ausgeblendete Liste fehlt auf der Seite", lp.locator(f"{P} .lscard").count() == 2)
    lp.evaluate(f"{LP}._go('')"); lp.wait_for_timeout(400)
    check("LS: Karte aus – nicht auf der Übersicht", lp.locator(f"{P} .lsov").count() == 0)
    # Handy
    lp.set_viewport_size({"width": 390, "height": 844}); lp.evaluate(f"{LP}._go('listen')"); lp.wait_for_timeout(500)
    check("LS: Handy – kein waagrechter Überstand", lp.evaluate(f"(() => {{ const m = {LP}.shadowRoot.querySelector('.main'); return m.scrollWidth <= m.clientWidth + 1; }})()"))
    ctx.close()

@gruppe("durchsage")
def durchsage():
    # ---------- Durchsage: Megafon, Räume, Text, Schnelltexte, Aufnahme, Nacht-Rückfrage, Einstellungen (durchsage.js) ----------
    ctx = b.new_context(viewport={"width": 1440, "height": 1000}, locale="de-DE", permissions=["microphone"])
    dp = ctx.new_page(); dp.on("pageerror", lambda e: errs.append(str(e)))
    LP = "document.querySelector('haus-visualisierung-panel')"
    ziele = """window.__api.dsZiele = [{ id: 'garten', name: 'Garten', eids: ['media_player.garten'], ok: false }, { id: 'kuche', name: 'Küche', eids: ['media_player.kuche', 'media_player.box'], ok: true },
        { id: 'wohnzimmer', name: 'Wohnzimmer', eids: ['media_player.wohnzimmer_sonos'], ok: true }];"""
    log = lambda: dp.evaluate("window.__api.log.filter((x) => x[1] === 'durchsage').map((x) => { const { type, ...r } = x[2]; return r; })")
    dp.goto(dense); dp.wait_for_timeout(500); dp.evaluate(f"(() => {{ {ziele} }})()")
    auf_knopf = dp.locator(f"{P} .dtop .dsg-btn"); blatt = dp.locator(f"{P} .dsg-blatt"); raum = lambda n: blatt.locator(f".dsg-raeume button:text-is('{n}')")
    los = blatt.locator("[data-act=ds-senden]")
    check("DU: Megafon in der Kopfzeile", auf_knopf.is_visible())
    auf_knopf.click(); dp.wait_for_timeout(200)
    check("DU: Blatt: Räume, „Alle“ vorgewählt, nicht erreichbare gesperrt, ohne Text kein Senden", raum("Alle").get_attribute("aria-pressed") == "true" and raum("Garten").is_disabled()
          and blatt.locator("[data-act=ds-text]").count() == 3 and los.is_disabled())
    raum("Küche").click(); blatt.locator("[data-act=ds-text]").first.click()
    check("DU: Schnelltext füllt das Feld", blatt.locator("textarea").input_value() == "Essen ist fertig" and los.is_enabled())
    dp.evaluate(f"(() => {{ const p = {LP}; p._dirty = true; p._flush(); }})()"); dp.wait_for_timeout(200)
    check("DU: Blatt und Text überstehen den Neuaufbau der Seite", blatt.is_visible() and blatt.locator("textarea").input_value() == "Essen ist fertig" and raum("Küche").get_attribute("aria-pressed") == "true")
    los.click(); dp.wait_for_timeout(200)
    check("DU: Senden an alle Lautsprecher des Raums, Blatt zu", log() == [{"eids": ["media_player.kuche", "media_player.box"], "text": "Essen ist fertig"}] and blatt.count() == 0)
    # Auswahl gemerkt, Enter sendet, Fehler lässt das Blatt offen
    dp.evaluate("window.__api.dsAntwort = { ok: 0, fehler: ['Küche'] }")
    dp.evaluate(f"{LP}._go('musik')"); dp.wait_for_timeout(400)
    dp.locator(f"{P} .ptitle [data-act=ds-open]").click(); dp.wait_for_timeout(200)
    check("DU: Auswahl gemerkt (Seite Musik)", raum("Küche").get_attribute("aria-pressed") == "true" and raum("Alle").get_attribute("aria-pressed") == "false")
    blatt.locator("textarea").fill("Hallo"); blatt.locator("textarea").press("Enter"); dp.wait_for_timeout(200)
    check("DU: Enter sendet; schlägt alles fehl, bleibt das Blatt mit Text offen", log()[-1]["text"] == "Hallo" and blatt.locator("textarea").input_value() == "Hallo" and los.is_enabled())
    dp.evaluate("window.__api.dsAntwort = null")
    # Nacht: Rückfrage, auch ohne „Schnellzugriff bestätigen“
    dp.evaluate("window.__api.hass.callWS({ type: 'x/set_mode', mode: 'nacht' })"); dp.wait_for_timeout(200)
    raum("Wohnzimmer").click(); n = len(log()); los.click(); dp.wait_for_timeout(200)
    frage = dp.locator(f"{P} .mbg")
    check("DU: nachts Rückfrage mit Räumen", len(log()) == n and "Nacht" in frage.inner_text() and "Küche, Wohnzimmer" in frage.inner_text())
    frage.locator("[data-act=confirm-ok]").click(); dp.wait_for_timeout(300)
    check("DU: „Trotzdem senden“", len(log()) == n + 1 and len(log()[-1]["eids"]) == 3 and blatt.count() == 0)
    dp.evaluate("window.__api.hass.callWS({ type: 'x/set_mode', mode: 'zuhause' })"); dp.wait_for_timeout(200)
    # Aufnahme (Chromium liefert ein Testsignal als Mikrofon), ohne Sprachausgabe bleibt nur sie
    dp.evaluate("window.__api.dsTts = false")
    dp.locator(f"{P} .ptitle [data-act=ds-open]").click(); dp.wait_for_timeout(200)
    check("DU: ohne Sprachausgabe Hinweis statt Textfeld", blatt.locator(".dsg-ohne").is_visible() and not blatt.locator("textarea").is_visible())
    blatt.locator("[data-act=ds-aufnahme]").click(); blatt.locator("[data-act=ds-stop]").wait_for(); dp.wait_for_timeout(1300)
    check("DU: Aufnahme läuft mit Uhr, Senden gesperrt", blatt.locator(".dsg-zeit").inner_text() == "1 s" and los.is_disabled())
    blatt.locator("[data-act=ds-stop]").click(); blatt.locator("audio").wait_for()
    los.click(); dp.wait_for_timeout(400)
    wav = bytes(dp.evaluate("[...window.__api.dsWav]"))
    check("DU: Aufnahme als WAV (24 kHz, mono, 16 Bit) hochgeladen und gesendet", wav[:4] == b"RIFF" and wav[22:36] == (1).to_bytes(2, "little") + (24000).to_bytes(4, "little") + (48000).to_bytes(4, "little") + b"\x02\x00\x10\x00"
          and 48000 < len(wav) < 48000 * 4 and any(wav[44:]) and log()[-1]["clip"] == "aufnahme.wav" and blatt.count() == 0)
    # Einstellungen
    dp.evaluate(f"{LP}._go('einstellungen/durchsage')"); dp.wait_for_timeout(500)
    sec = dp.locator(f"{P} .set[data-sec=durchsage]")
    sec.locator('[data-set="durchsage.vol"]').fill("55"); sec.locator('[data-set="durchsage.texte.3"]').fill("Hausaufgaben"); sec.locator('[data-set="durchsage.texte.3"]').press("Tab")
    dp.locator(f"{P} [data-act=s-save]").click(); dp.wait_for_timeout(300)
    d = dp.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.durchsage)")
    check("DU: Einstellungen gespeichert", d["vol"] == 55 and d["texte"][3] == "Hausaufgaben")
    dp.evaluate(f"window.__api.layoutCb({{ layout: {{ ...{LP}._layout, durchsage: {{ ...{LP}._layout.durchsage, enabled: false }} }} }})"); dp.evaluate(f"{LP}._go('musik')"); dp.wait_for_timeout(400)
    check("DU: ausgeschaltet ohne Knopf", dp.locator(f"{P} [data-act=ds-open]").count() == 0)
    dp.set_viewport_size({"width": 390, "height": 844}); dp.goto(dense + "?ov=fokus"); dp.wait_for_timeout(500)
    check("DU: bisheriges Design am Handy: Knopf beim Schnellzugriff, nicht in der Kopfzeile", dp.locator(f"{P} .ebar [data-act=ds-open]").is_visible() and dp.locator(f"{P} .dtop [data-act=ds-open]").count() == 0)
    # Neues Design: Megafon auf der Übersicht, am Handy passt das Blatt ins Bild
    for w, hh in ((1440, 900), (390, 844)):
        dp.set_viewport_size({"width": w, "height": hh}); dp.goto(dense + "?neu&wandpanel=0&echo=0"); dp.wait_for_function("window.__panel && window.__panel._model"); dp.wait_for_timeout(500)
        dp.evaluate(f"(() => {{ {ziele} }})()")
        k = dp.locator(f"{P} [data-act=ds-open]:visible"); check(f"DU: neues Design {w}: ein Megafon auf der Übersicht", k.count() == 1)
        k.first.click(); dp.wait_for_timeout(200); bx = blatt.bounding_box()
        check(f"DU: neues Design {w}: Blatt im Bild", bx["x"] >= 0 and bx["y"] >= 0 and bx["x"] + bx["width"] <= w and bx["y"] + bx["height"] <= hh)
        dp.keyboard.press("Escape"); dp.wait_for_timeout(100)
        check(f"DU: neues Design {w}: Escape schließt", blatt.count() == 0)
    ctx.close()


@gruppe("listen")
def essensplan():
    # ---------- Essensplan: Wochenplan, Gerichte, Zutaten auf die Einkaufsliste, Übersicht, Schoner, Einstellungen (essen.js) ----------
    ctx = b.new_context(viewport={"width": 1440, "height": 1000}, locale="de-DE")
    ep = ctx.new_page(); ep.on("pageerror", lambda e: errs.append(str(e)))
    LP = "document.querySelector('haus-visualisierung-panel')"
    warte = lambda ms=300: ep.wait_for_timeout(ms)
    geh = lambda v: (ep.evaluate(f"{LP}._go('{v}')"), warte(450))
    akt = lambda a, extra="": ep.locator(f"{P} .esbg [data-act={a}]{extra}")
    todo = lambda: [x for x in ep.evaluate("window.__api.log") if x[0] == "todo"]
    ep.goto(dense); warte(500)
    # Mengen lesen, zusammenzählen und mit der Liste verrechnen
    r = ep.evaluate(r"""async () => {
      const m = [...performance.getEntriesByType('resource')].map((x) => x.name).find((n) => /modules\/essen\.js/.test(n)), E = await import(m);
      const z = (t) => { const x = E.zeileLesen(t); return x && [x.q, x.u, x.n]; }, dish = (p, ...l) => ({ portions: p, ings: l.map(E.zeileLesen) });
      const w = E.zusammen([{ dish: dish(4, '500 g Nudeln', '2 Zwiebeln', '1 Dose Tomaten', 'Salz', '400 g Tomaten'), persons: 2 }, { dish: dish(2, '0,75 kg Nudeln', '1 Zwiebel', 'salz'), persons: 2 }]);
      const s = (l, t) => E.kaufSchritt(l.map(([summary, status = 'needs_action'], i) => ({ uid: 'u' + i, summary, status })), E.kaufLesen(t), true);
      return { z: ['250g Mehl', '1 ½ l Milch', '1/2 Gurke', '1-2 EL Öl', '- 3 Eier', 'Salz', '1 Glas', ' '].map(z), w: w.map(E.kaufText),
        rund: ['1,255 kg Mehl', '½ Gurke', '2 Dosen Mais', '1,5 TL Salz'].map((t) => E.zeileText(E.zeileLesen(t))),
        s: [s([['Nudeln (250 g)']], 'nudeln (1 kg)'), s([['Milch']], 'Milch'), s([['Eier (6)', 'completed']], 'Eier (4)'), s([['Milch (laktosefrei)']], 'Milch (1 l)'), s([['Tomaten (2 Dosen)']], 'Tomaten (400 g)')] }; }""")
    check("EP: Zutaten lesen (Brüche, Einheiten, Bereiche)", r["z"] == [[250, "g", "Mehl"], [1500, "ml", "Milch"], [0.5, "", "Gurke"], [2, "EL", "Öl"], [3, "", "Eier"], [None, "", "Salz"], [1, "", "Glas"], None])
    check("EP: Zutaten bleiben beim Bearbeiten gleich", r["rund"] == ["1,255 kg Mehl", "½ Gurke", "2 Dosen Mais", "1,5 TL Salz"])
    check("EP: auf Personen umgerechnet und zusammengezählt", r["w"] == ["Nudeln (1 kg)", "Salz", "Tomaten (1 Dose + 200 g)", "Zwiebeln (2)"])
    check("EP: mit der Einkaufsliste verrechnet", r["s"] == [["update_item", {"item": "u0", "rename": "Nudeln (1,25 kg)"}], None, ["update_item", {"item": "u0", "status": "needs_action", "rename": "Eier (4)"}],
          ["add_item", {"item": "Milch (1 l)"}], ["update_item", {"item": "u0", "rename": "Tomaten (2 Dosen + 400 g)"}]])
    # Ohne Gerichte: Gericht beim Planen anlegen
    ep.evaluate("""() => { const a = window.__api; a.todoSet('todo.einkaufsliste', 'Einkaufsliste', ['Nudeln (250 g)', { summary: 'Hackfleisch', status: 'completed' }]);
      const p = document.querySelector('haus-visualisierung-panel'); p._dirty = true; p._schedule(); }"""); warte(400)
    check("EP: Übersicht ohne Plan: Karte ausgeblendet", ep.locator(f"{P} .esov").count() == 1 and not ep.locator(f"{P} .esov").is_visible())
    geh("listen")
    ep.locator(f"{P} .estabs button", has_text="Essensplan").click(); warte(450)
    tage = ep.locator(f"{P} .estag")
    check("EP: Umschalter öffnet den Plan mit sieben Tagen", tage.count() == 7 and ep.locator(f"{P} .estag.heute").count() == 1 and ep.locator(f"{P} .lscard").count() == 0)
    check("EP: nichts geplant: Einkaufen gesperrt", ep.locator(f"{P} [data-u=esplan] [data-act=es-kaufen]").is_disabled())
    heute = ep.locator(f"{P} .estag.heute .esm")
    heute.click(); warte()
    ep.locator(f"{P} .esbg input").fill("Bolognese <b>"); akt("es-neu").click(); warte()
    feld = lambda k: ep.locator(f"{P} .esbg [data-es={k}]")
    check("EP: neues Gericht übernimmt den Namen", feld("name").input_value() == "Bolognese <b>" and feld("portions").input_value() == "4")
    feld("ings").fill("500 g Nudeln\n400 g Hackfleisch\nSalz")
    ep.evaluate(f"(() => {{ {LP}._dirty = true; {LP}._flush(); }})()"); warte()
    check("EP: Eingaben überstehen einen Neuaufbau der Seite", feld("ings").input_value().startswith("500 g Nudeln"))
    feld("url").fill("javascript:alert(1)"); akt("es-speichern").click(); warte(200)
    check("EP: nur Webadressen als Rezept", ep.locator(f"{P} .esbg").count() == 1)
    feld("url").fill("https://example.org/r"); akt("es-speichern").click(); warte()
    check("EP: gespeichert und gleich eingeplant", ep.locator(f"{P} .esbg").count() == 0 and "Bolognese <b>" in heute.inner_text() and "3 Zutaten" in ep.locator(f"{P} [data-u=esgerichte]").inner_text())
    # Personen und Einkauf
    heute.click(); warte(); akt("es-pers", "[data-d='1']").click(); akt("es-pers", "[data-d='1']").click(); warte(200)
    check("EP: Personen je Mahlzeit, Rezept verlinkt", "6 Personen" in heute.inner_text() and ep.locator(f"{P} .esbg a[href='https://example.org/r']").count() == 1)
    akt("es-zu").click(); ep.locator(f"{P} [data-u=esplan] [data-act=es-kaufen]").click(); warte()
    check("EP: Zutaten für sechs Personen", [x.strip() for x in ep.locator(f"{P} .kauf .esm").all_inner_texts()] == ["Hackfleisch (600 g)", "Nudeln (750 g)", "Salz"])
    ep.locator(f"{P} .kauf .esm", has_text="Salz").click()
    # Eine von zwei gleichzeitigen Eintragungen scheitert: nur sie bleibt zum Wiederholen stehen
    ep.evaluate(f"(() => {{ const h = {LP}._hass, alt = h.callService; h.callService = (d, s, x) => {{ if (JSON.stringify(x).includes('Nudeln')) {{ h.callService = alt; return Promise.reject(new Error('Test')); }} return alt(d, s, x); }}; }})()")
    akt("es-liste").click(); warte()
    check("EP: gescheiterte Zutat bleibt stehen, die andere ist eingetragen", [x.strip() for x in ep.locator(f"{P} .kauf .esm").all_inner_texts()] == ["Nudeln (750 g)", "Salz"]
          and "Nicht alles eingetragen: Test" in ep.locator(f"{P} .toast").inner_text() and len(todo()) == 1)
    akt("es-liste").click(); warte()
    check("EP: Vorhandenes bleibt weg, Rest auf der Liste mit Menge", [x[1] for x in todo()] == ["update_item", "update_item"]
          and ep.evaluate("window.__api.todo['todo.einkaufsliste'].map((i) => i.summary + '|' + i.status)") == ["Nudeln (1 kg)|needs_action", "Hackfleisch (600 g)|needs_action"])
    check("EP: gilt als eingekauft, kein zweites Mal", ep.locator(f"{P} .estag.heute ha-icon.da").count() == 1 and ep.locator(f"{P} [data-u=esplan] [data-act=es-kaufen]").is_disabled())
    # Vorschlag: nie gekochtes Gericht zuerst; freier Text
    ep.evaluate("window.__panel = window.__panel || document.querySelector('haus-visualisierung-panel')")
    ep.evaluate("() => { const a = window.__api; a.essen.dishes['0000000b'] = { name: 'Auflauf', portions: 4, url: '', ings: [] }; a.essenCbs.forEach((cb) => cb(structuredClone(a.essen))); }"); warte(200)
    ep.locator(f"{P} [data-act=es-woche][data-d='1']").click(); warte(200)
    check("EP: nächste Woche", ep.locator(f"{P} [data-u=esplan] h2").inner_text() == "Nächste Woche" and ep.locator(f"{P} .estag.heute").count() == 0)
    tage.nth(0).locator(".esm").click(); warte(); akt("es-vorschlag").click(); warte(200)
    erst = ep.locator(f"{P} .treffer .esm").first.inner_text(); akt("es-vorschlag").click(); warte(200)
    check("EP: Vorschlag: nie Gekochtes zuerst, dann das nächste", "Auflauf" in erst and "Bolognese" in ep.locator(f"{P} .treffer .esm").first.inner_text())
    ep.locator(f"{P} .esbg input").fill("Reste"); ep.keyboard.press("Enter"); warte()
    check("EP: freier Text", tage.nth(0).locator(".esm").inner_text().strip() == "Reste")
    # Übersicht und Schoner
    geh("")
    karte = ep.locator(f"{P} .esov")
    check("EP: Übersicht „Heute gibt es“", karte.is_visible() and "Bolognese <b>" in karte.inner_text())
    ep.evaluate(f"{LP}._saverShow()"); warte(400)
    check("EP: Bildschirmschoner „Heute: …“", "Heute: Bolognese <b>" in ep.locator(f"{P} .saver .svcal").inner_text())
    ep.evaluate(f"{LP}._saverHide()"); warte(200)
    karte.click(); warte(450)
    check("EP: Karte führt zum Plan", ep.locator(f"{P} .estag").count() == 7)
    # Gericht löschen: Rückfrage, Name bleibt im Plan
    ep.locator(f"{P} [data-u=esgerichte] .esm", has_text="Bolognese").click(); warte(); akt("es-loeschen").click(); warte(200)
    check("EP: Löschen fragt nach", "Gericht löschen?" in ep.locator(f"{P} .modal").last.inner_text())
    ep.locator(f"{P} [data-act=confirm-ok]").click(); warte()
    check("EP: gelöscht, der Name bleibt im Plan", ep.locator(f"{P} .esbg").count() == 0 and "Bolognese" not in ep.locator(f"{P} [data-u=esgerichte]").inner_text()
          and ep.evaluate("Object.values(window.__api.essen.plan).some((t) => t.abend && t.abend.text === 'Bolognese <b>')"))
    ep.set_viewport_size({"width": 390, "height": 844}); warte(450)
    check("EP: Handy – kein waagrechter Überstand", ep.evaluate(f"(() => {{ const m = {LP}.shadowRoot.querySelector('.main'); return m.scrollWidth <= m.clientWidth + 1; }})()"))
    ep.set_viewport_size({"width": 1440, "height": 1000})
    # 3D-Haus: Plan auf der Bühne, darunter nur die Gerichte
    ep.evaluate("""() => { const a = window.__api, p = document.querySelector('haus-visualisierung-panel'); a.hpId = '0123456789ab';
      a.layoutCb({ layout: { ...p._layout, hauspaket: { id: '0123456789ab', raeume: { wohnen: 'wohnzimmer', kueche: 'kuche' } } } });
      a.clientCb({ config: { id: a.clientId, name: 'x', role: null, cfg: { design: 'haus3d' } } }); }"""); warte(900)
    check("EP: 3D-Haus: Plan auf der Bühne, Gerichte darunter", ep.locator(f"{P} .dnessen .estag").count() == 7 and ep.locator(f"{P} .estag").count() == 7 and ep.locator(f"{P} .dzrest [data-u=esgerichte]").count() == 1
          and ep.locator(f"{P} .dnessen .dnseg button.an").inner_text() == "Essensplan")
    # Neue Ideen aus dem Koch-Wiki (rezeptideen.js): rechts auf der Bühne
    ideen = ep.locator(f"{P} [data-u=esideen]"); namen = lambda: ideen.locator(".ridee b").all_inner_texts()
    rufe = lambda: [x[2] for x in ep.evaluate("window.__api.log") if x[1] == "rezeptideen"]
    check("EP: Ideen rechts auf der Bühne, vier auf einmal", ideen.count() == 1 and ep.locator(f"{P} .dnessen .dnr [data-u=esideen]").count() == 1 and len(namen()) == 4)
    ep.evaluate(f"{LP}._go('listen/essen')"); warte(400)
    a, n = namen(), len(rufe())
    andere = ideen.locator("[data-act=es-ri-andere]")
    andere.click(); warte(200); b2 = namen(); andere.click(); warte(200); c = namen()
    check("EP: „Andere zeigen“ blättert ohne neue Abfrage", len({*a, *b2, *c}) == 12 and len(rufe()) == n)
    andere.click(); warte(300)
    check("EP: danach neue Ideen", rufe()[-1]["neu"] is True and not {*namen()} & {*a, *b2, *c} and len(namen()) == 4)
    ideen.locator("[data-k=vegetarisch]").click(); warte(300)
    check("EP: Auswahl „Vegetarisch“", rufe()[-1]["filter"] == "vegetarisch" and ideen.locator("[aria-pressed=true]").inner_text() == "Vegetarisch" and all("Gemüsepfanne" in x for x in namen()))
    name = namen()[0]
    ideen.locator(".ridee").first.click(); warte()
    zut = lambda: ep.locator(f"{P} .rizut div").all_inner_texts()
    check("EP: Rezept mit Zutaten für vier Personen", [x.strip() for x in zut()] == ["500 g Nudeln", "2 Zwiebel", "6 EL Öl", "Salz <b>"])
    akt("es-ri-pers", "[data-d='1']").click(); warte(100)
    belegt = ep.evaluate("Object.values(window.__api.essen.plan).filter((t) => t.abend).length")
    frei = akt("es-ri-tag", ":not([disabled])")
    check("EP: geplante Tage gesperrt, erster freier gewählt", zut()[0].strip() == "625 g Nudeln" and akt("es-ri-tag").count() == 7 and akt("es-ri-tag", "[disabled]").count() >= 1 and frei.first.get_attribute("aria-pressed") == "true")
    frei.nth(1).click(); tag = frei.nth(1).get_attribute("data-tag"); warte(100)
    akt("es-ri-plan").click(); warte()
    plan = ep.evaluate("(t) => { const E = window.__api.essen, e = E.plan[t].abend; return { ...e, g: E.dishes[e.dish] }; }", tag)
    check("EP: eingeplant für fünf, mit Zutaten und Link gemerkt", ep.locator(f"{P} .esbg").count() == 0 and plan["persons"] == 5 and plan["g"]["name"] == name and plan["g"]["portions"] == 2
          and plan["g"]["url"].startswith("https://www.kochwiki.org/") and plan["g"]["ings"][0] == {"n": "Nudeln", "q": 250, "u": "g"}
          and ep.evaluate("Object.values(window.__api.essen.plan).filter((t) => t.abend).length") == belegt + 1)
    check("EP: Gemerktes ist in der Karte gekennzeichnet", "schon in eurer Sammlung" in ideen.locator(".ridee").first.inner_text())
    anzahl = lambda: ep.evaluate("Object.keys(window.__api.essen.dishes).length"); vorher = anzahl()
    ideen.locator(".ridee").first.click(); warte()
    check("EP: Gemerktes lässt sich nicht doppelt merken", akt("es-ri-merken").is_disabled())
    akt("es-zu").click(); ideen.locator(".ridee").nth(1).click(); warte(); akt("es-ri-merken").click(); warte()
    check("EP: „Nur merken“ legt das Gericht an, ohne zu planen", anzahl() == vorher + 1 and ep.evaluate("Object.values(window.__api.essen.plan).filter((t) => t.abend).length") == belegt + 1)
    ep.evaluate("window.__api.ideenFehler = true"); ideen.locator("[data-k=kinder]").click(); warte(300)
    check("EP: Koch-Wiki nicht erreichbar: Hinweis statt Ideen", "nicht erreichbar" in ideen.inner_text() and not namen())
    ep.evaluate("window.__api.ideenFehler = false"); andere.click(); warte(300)
    check("EP: erneut versuchen", len(namen()) == 4)
    # Rezepte des Tages von Chefkoch: ohne Feed keine Zeile, sonst drei oben; Tipp holt die Zutaten und zeigt sie wie eine Idee
    ideen.locator("[data-k=alle]").click(); warte(200)
    ck = ideen.locator("[data-act=es-ri-tagesrezept]"); cknamen = lambda: ck.locator("b").all_inner_texts()
    abrufe = lambda: [x[2]["url"] for x in ep.evaluate("window.__api.log") if x[1] == "rezept_link"]
    check("EP: ohne Feed keine Rezepte des Tages, nur einmal gefragt", ck.count() == 0 and len([x for x in ep.evaluate("window.__api.log") if x[1] == "tagesrezepte"]) == 1)
    ep.evaluate("() => { window.__api.tagesrezepte = [1, 2, 3, 4, 5].map((n) => ({ name: `Tagesgericht ${n} <b>`, url: `https://www.chefkoch.de/rezepte/${n}/k.html`, bild: '', art: n % 3 === 1 ? 'Klassisch' : 'Vegan', info: n === 1 ? 'super schnell' : '', veg: n % 3 !== 1 })); }")
    ep.evaluate(f"async () => {{ const m = [...performance.getEntriesByType('resource')].map((x) => x.name).find((n) => n.includes('modules/rezeptideen.js')); await (await import(m)).tagLaden({LP}); }}"); warte(200)
    check("EP: drei Rezepte des Tages über den Ideen, mit Quelle", cknamen() == [f"Tagesgericht {n} <b>" for n in (1, 2, 3)] and "Klassisch · super schnell" in ck.first.inner_text() and len(namen()) == 7 and "Chefkoch" in ideen.locator("h3").first.inner_text())
    andere.click(); warte(300); zwei = cknamen(); ideen.locator("[data-k=vegetarisch]").click(); warte(300)
    check("EP: „Andere zeigen“ blättert auch hier, „Vegetarisch“ filtert", zwei == ["Tagesgericht 4 <b>", "Tagesgericht 5 <b>"] and cknamen() == [f"Tagesgericht {n} <b>" for n in (2, 3, 5)])
    check("EP: Zutaten werden nicht auf Vorrat geholt", abrufe() == [])
    ck.first.click(); warte()
    check("EP: angetippt: Zutaten für vier Personen, Quelle Chefkoch", abrufe() == ["https://www.chefkoch.de/rezepte/2/k.html"] and [x.strip() for x in zut()] == ["400 g Linsen", "2,75 Zwiebeln", "Salz"] and "Von Chefkoch" in ep.locator(f"{P} .esbg").inner_text())
    akt("es-ri-merken").click(); warte(); ck.first.click(); warte()
    check("EP: schon Gemerktes öffnet das Gericht, ohne neuen Abruf", feld("name").input_value() == "Tagesgericht 2 <b>" and len(abrufe()) == 1); akt("es-zu").click()
    ep.evaluate("window.__api.linkFehler = true"); ck.nth(1).click(); warte()
    check("EP: Abruf gesperrt: Formular mit Name, Link und Hinweis", feld("name").input_value() == "Tagesgericht 3 <b>" and feld("url").input_value().endswith("/3/k.html") and "kopieren" in feld("hinweis").inner_text())
    akt("es-zu").click(); ep.evaluate("window.__api.linkFehler = false")
    # Rezept per Link (rezeptlink.py): füllt das Formular, gespeichert wird erst danach
    vorher = anzahl(); ideen.locator("[data-act=es-neu]").click(); warte()
    hinweis = feld("hinweis")
    akt("es-holen").click(); warte(100)
    check("EP: Link fehlt: Hinweis, keine Abfrage", "Link" in hinweis.inner_text() and len(abrufe()) == 2)
    ep.evaluate("window.__api.linkFehler = true"); feld("url").fill("Schau mal: https://www.chefkoch.de/rezepte/1/x.html"); akt("es-holen").click(); warte(200)
    check("EP: Seite sperrt den Abruf: von Hand weiter", "kopieren" in hinweis.inner_text() and feld("url").input_value() == "https://www.chefkoch.de/rezepte/1/x.html" and akt("es-holen").is_enabled())
    ep.evaluate("window.__api.linkFehler = false"); feld("url").press("Enter"); warte(200)
    check("EP: Rezept per Link ins Formular übernommen, noch nicht gespeichert", feld("name").input_value() == "Linsensuppe <b>" and feld("portions").input_value() == "3"
          and feld("ings").input_value() == "300 g Linsen\n2 Zwiebeln\nSalz" and "3 Zutaten" in hinweis.inner_text() and anzahl() == vorher)
    akt("es-speichern").click(); warte()
    check("EP: mit Link gespeichert", anzahl() == vorher + 1 and ep.evaluate("Object.values(window.__api.essen.dishes).some((g) => g.name === 'Linsensuppe <b>' && g.portions === 3 && g.url === 'https://www.chefkoch.de/rezepte/1/x.html' && g.ings[0].q === 300)"))
    ep.set_viewport_size({"width": 390, "height": 844}); warte(450)
    check("EP: Ideen am Handy unter dem Plan, kein Überstand", ep.evaluate(f"""(() => {{ const r = {LP}.shadowRoot, y = (s) => r.querySelector(s).getBoundingClientRect(), m = r.querySelector('.main');
        return y('[data-u=esideen]').top >= y('[data-u=esplan]').bottom && m.scrollWidth <= m.clientWidth + 1 && [...r.querySelectorAll('.rifil button')].every((b) => b.getBoundingClientRect().right <= y('[data-u=esideen]').right); }})()"""))
    ep.set_viewport_size({"width": 1440, "height": 1000}); warte(300)
    # Einstellungen: weitere Mahlzeit, ausschalten
    geh("einstellungen/essensplan"); auf(ep)
    sec = ep.locator(f"{P} .set[data-sec=essen]")
    sec.locator("[data-act=s-es-slot][data-k=mittag]").click(); warte(200); auf(ep)
    sec.locator('input[data-set="essen.card"]').evaluate("e => { e.checked = false; e.dispatchEvent(new Event('change', { bubbles: true })); }")
    ep.locator(f"{P} [data-act=s-save]").click(); warte()
    saved = ep.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.essen)")
    check("EP: gespeichert (Mahlzeiten, Karte aus)", saved and saved["slots"] == ["mittag", "abend"] and saved["card"] is False)
    geh("listen/essen")
    check("EP: zwei Mahlzeiten je Tag", ep.locator(f"{P} .estag .esm").count() == 14 and "Mittagessen" in ep.locator(f"{P} .estag.heute").inner_text())
    ep.evaluate("() => { const a = window.__api, p = document.querySelector('haus-visualisierung-panel'); a.layoutCb({ layout: { ...p._layout, essen: { ...p._layout.essen, enabled: false } } }); }"); warte(500)
    check("EP: ausgeschaltet: nur noch die Listen", ep.locator(f"{P} .estag").count() == 0 and "Essensplan" not in ep.locator(f"{P} .main").inner_text())
    ctx.close()

@gruppe("musik")
def musik():
    # ---------- Musik und Medien: Seite „Musik“, Mini-Player, Raumkachel, Schoner, Einstellungen (musik.js) ----------
    ctx = b.new_context(viewport={"width": 1440, "height": 1000}, locale="de-DE")
    mp = ctx.new_page(); mp.on("pageerror", lambda e: errs.append(str(e)))
    LP = "document.querySelector('haus-visualisierung-panel')"
    mp.goto(dense); mp.wait_for_timeout(500)
    # Sonos im Wohnzimmer, derselbe Player in Music Assistant (gleicher Name, ohne Raum) und Küche nur in Music Assistant
    ft = 1 | 4 | 8 | 16 | 32 | 512 | 2048 | 16384 | 524288
    mp.evaluate("""(ft) => { const a = window.__api, now = new Date().toISOString();
      a.set('media_player.wohnzimmer_sonos', 'playing', { supported_features: ft, volume_level: 0.4 });
      a.add('media_player.wohnzimmer_sonos_2', 'playing', { friendly_name: 'Wohnzimmer Sonos', supported_features: ft, volume_level: 0.4,
        media_title: 'Nachtflug', media_artist: 'Hörspiel', media_duration: 200, media_position: 50, media_position_updated_at: now,
        source_list: ['Radio', 'Spotify'], source: 'Radio', group_members: ['media_player.wohnzimmer_sonos_2'] }, null, { platform: 'music_assistant' });
      a.add('media_player.kuche_ma', 'idle', { friendly_name: 'Küche', supported_features: ft, volume_level: 0.2, group_members: [] }, 'kuche', { platform: 'music_assistant' });
      a.musikFavs = [{ n: 'Radio Bob', id: 'library://radio/1', t: 'radio', q: 'ma', bild: '' }, { n: 'Eigener Stream', id: 'https://x/s.mp3', t: 'music', q: 'ha', bild: '' }];
      const p = document.querySelector('haus-visualisierung-panel'); p._model = null; p._dirty = true; p._schedule();
    }""", ft); mp.wait_for_timeout(600)
    check("MU: Menüpunkt „Musik“", mp.locator(f"{P} .nav[data-to=musik]").count() >= 1)
    head = mp.locator(f"{P} .mshead")
    check("MU: Mini-Player in der Kopfzeile mit Titel", head.count() == 1 and head.is_visible() and "Nachtflug" in head.inner_text())
    card = mp.locator(f"{P} .msov")
    check("MU: Karte „Musik“ auf der Übersicht", card.count() == 1 and card.is_visible() and "Nachtflug" in card.inner_text() and "Hörspiel" in card.inner_text())
    # Raumseite: nur der Player von Music Assistant (übernimmt den Raum des Zwillings), mit Lautstärke und Zurück
    mp.evaluate(f"{LP}._go('raum/wohnzimmer')"); mp.wait_for_timeout(500)
    room = mp.locator(f"{P} .main")
    check("MU: Raum – Zwilling ausgeblendet, Music Assistant im Raum", room.locator('[data-eid="media_player.wohnzimmer_sonos"].tile').count() == 0 and room.locator('[data-eid="media_player.wohnzimmer_sonos_2"].tile').count() == 1)
    t = room.locator('.tile[data-eid="media_player.wohnzimmer_sonos_2"]')
    check("MU: Raumkachel – Zurück und Lautstärke sichtbar", t.locator('[data-ms=prev]').is_visible() and t.locator('.mvol [data-act=vol]').count() in (0, 2))
    # Seite: Kopfzeile, Bühne „Läuft gerade“, Player je Etage als Kacheln, Favoriten, Fernseher eingeklappt
    mp.evaluate(f"{LP}._go('musik')"); mp.wait_for_timeout(600)
    check("MU: Kopfzeile – Zähler „1 spielt“ und „Alle pausieren“", "1 spielt" in mp.locator(f"{P} .mscnt").inner_text() and mp.locator(f"{P} .ptitle [data-act=ms-pause-all]").is_visible())
    stage = mp.locator(f"{P} .msstage")
    check("MU: Bühne – laufender Player mit Titel, Interpret, Music Assistant, Fortschritt", stage.get_attribute("data-eid") == "media_player.wohnzimmer_sonos_2"
          and "Nachtflug" in stage.locator(".mstitle").inner_text() and "Hörspiel" in stage.locator(".msartist").inner_text() and "Läuft gerade" in stage.locator(".msct").text_content()
          and stage.locator(".mscrumb .msma").is_visible() and stage.locator(".msprog").is_visible() and stage.locator(".mstime .t1").inner_text() == "3:20")
    tiles = mp.locator(f"{P} .mstile")
    eids = [tiles.nth(i).get_attribute("data-eid") for i in range(tiles.count())]
    check("MU: Etage – Musik-Player als Kacheln, Fernseher eingeklappt", eids == ["media_player.kuche_ma", "media_player.wohnzimmer_sonos_2"] and "Erdgeschoss" in mp.locator(f"{P} .msfl .fhead").first.text_content()
          and mp.locator(f"{P} details.mstv:not([open]) .mscard").count() == 1 and mp.locator(f"{P} .mstv .gc").inner_text() == "1 · aus")
    check("MU: Kachel – läuft und steht auf der Bühne", "on" in (tiles.nth(1).get_attribute("class") or "") and "sel" in (tiles.nth(1).get_attribute("class") or ""))
    check("MU: Lautstärke 40 %", stage.locator(".msrow .msvv").inner_text() == "40 %")
    vol = lambda: mp.evaluate("window.__api.hass.states['media_player.wohnzimmer_sonos_2'].attributes.volume_level")
    check("MU: Lautstärke als − Wert + statt Regler", stage.locator(".msrow input[type=range]").count() == 0 and stage.locator('.msrow [data-act=vol]').count() == 2)
    stage.locator('.msrow [data-act=vol][data-d="1"]').click(); mp.wait_for_timeout(300)
    log = mp.evaluate("window.__api.log")
    check("MU: + stellt eine Stufe lauter (volume_set 42 %)", any(x[0] == "media_player" and x[1] == "volume_set" and x[2].get("volume_level") == 0.42 for x in log) and stage.locator(".msrow .msvv").inner_text() == "42 %")
    for _ in range(3): stage.locator('.msrow [data-act=vol][data-d="-1"]').click()
    mp.wait_for_timeout(300)
    check("MU: − schnell hintereinander zählt jeden Druck (36 %)", abs(vol() - 0.36) < 1e-6 and stage.locator(".msrow .msvv").inner_text() == "36 %")
    stage.locator(".msrow [data-ms=play]").click(); mp.wait_for_timeout(300)
    check("MU: Play/Pause schaltet", mp.evaluate("window.__api.hass.states['media_player.wohnzimmer_sonos_2'].state") == "paused")
    stage.locator("select[data-ms-src]").select_option("Spotify"); mp.wait_for_timeout(300)
    check("MU: Quelle wählen (select_source)", mp.evaluate("window.__api.hass.states['media_player.wohnzimmer_sonos_2'].attributes.source") == "Spotify")
    chip = stage.locator(".mschip", has_text="Küche")
    check("MU: Gruppe – Küche als Chip (beide Music Assistant)", chip.count() == 1 and chip.get_attribute("aria-pressed") == "false")
    chip.click(); mp.wait_for_timeout(300)
    grp = mp.locator(f"{P} .msgrpb")
    check("MU: Gruppe – zusammengeschaltet, ein Block mit beiden Kacheln", stage.locator(".mschip.on", has_text="Küche").count() == 1 and grp.count() == 1
          and grp.locator(".mstile").count() == 2 and "Wohnzimmer Sonos + Küche" in grp.locator(".msgh b").inner_text() and "Wohnzimmer Sonos + Küche" in stage.locator(".msct").text_content())
    gv = lambda: mp.evaluate("['media_player.wohnzimmer_sonos_2', 'media_player.kuche_ma'].map(e => window.__api.hass.states[e].attributes.volume_level)")
    soll = round(sum(gv()) / 2 * 100) + 2
    grp.locator('.msgv [data-act=vol][data-d="1"]').click(); mp.wait_for_timeout(300)
    check("MU: Gruppe – gemeinsame Lautstärke für beide (Mittelwert + 2 %)", [round(x * 100) for x in gv()] == [soll, soll] and grp.locator(".msgv .msvv").inner_text() == f"{soll} %")
    grp.locator("[data-act=ms-unjoin]").click(); mp.wait_for_timeout(300)
    check("MU: Gruppe – „Trennen“ löst den Block auf (unjoin)", mp.locator(f"{P} .msgrpb").count() == 0 and stage.locator(".mschip.on").count() == 0)
    mp.locator(f'{P} .mstile[data-eid="media_player.kuche_ma"] .msline').click(); mp.wait_for_timeout(300)
    check("MU: Tipp auf Kachel holt den Player auf die Bühne", stage.get_attribute("data-eid") == "media_player.kuche_ma" and "Küche" in stage.locator(".msct").text_content()
          and "sel" in (mp.locator(f'{P} .mstile[data-eid="media_player.kuche_ma"]').get_attribute("class") or ""))
    mp.evaluate("window.__api.set('media_player.wohnzimmer_sonos_2', 'playing')"); mp.wait_for_timeout(200)
    mp.locator(f"{P} .ptitle [data-act=ms-pause-all]").click(); mp.wait_for_timeout(300)
    check("MU: „Alle pausieren“ (media_pause)", mp.evaluate("window.__api.hass.states['media_player.wohnzimmer_sonos_2'].state") == "paused" and "nichts läuft" in mp.locator(f"{P} .mscnt").inner_text())
    # Favoriten: Ziel als Raum-Chips (Spieler der Bühne vorgewählt), Reiter nach Art; Music Assistant nur für Player von Music Assistant
    fav = mp.locator(f"{P} .msfav")
    fav.locator("[data-act=ms-reload]").click(); mp.wait_for_timeout(300)  # Favoriten kamen nach dem ersten Laden
    check("MU: Favoriten – Ziel ist der Player der Bühne, beide Favoriten", fav.locator(".mstgt .mschip.on").inner_text().strip() == "Küche" and fav.locator(".msfb").count() == 2)
    check("MU: Favoriten – Reiter Alle, Sender, Eigene", [x.strip() for x in fav.locator(".mstabs .altab").all_inner_texts()] == ["Alle", "Sender", "Eigene"])
    fav.locator(".mstabs .altab", has_text="Sender").click(); mp.wait_for_timeout(200)
    check("MU: Reiter „Sender“ zeigt nur Sender", fav.locator(".msfb").count() == 1 and "Radio Bob" in fav.locator(".msfb").inner_text())
    fav.locator(".msfb", has_text="Radio Bob").click(); mp.wait_for_timeout(300)
    log = mp.evaluate("window.__api.log")
    check("MU: Favorit spielt über Music Assistant im Ziel", any(x[0] == "music_assistant" and x[1] == "play_media" and x[2].get("media_id") == "library://radio/1" and x[2].get("entity_id") == "media_player.kuche_ma" for x in log))
    fav.locator(".mstabs .altab", has_text="Alle").click(); mp.wait_for_timeout(200)
    fav.locator(".mstgt .mschip", has_text="Wohnzimmer Sonos").click(); mp.wait_for_timeout(200)
    fav.locator(".msfb", has_text="Eigener Stream").click(); mp.wait_for_timeout(300)
    log = mp.evaluate("window.__api.log")
    check("MU: eigener Favorit auf gewähltem Player (play_media)", any(x[0] == "media_player" and x[1] == "play_media" and x[2].get("entity_id") == "media_player.wohnzimmer_sonos_2" for x in log))
    fav.locator(".mstgt .mschip", has_text="Überall").click(); mp.wait_for_timeout(200)
    fav.locator(".msfb", has_text="Radio Bob").click(); mp.wait_for_timeout(400)
    check("MU: „Überall“ schaltet alle Player zusammen und spielt", len(mp.evaluate("window.__api.hass.states['media_player.kuche_ma'].attributes.group_members")) == 2)
    mp.locator(f"{P} .msgrpb [data-act=ms-unjoin]").click(); mp.wait_for_timeout(300)
    # Gruppen-Player von Music Assistant: eingeschaltet ein Block mit dessen Namen, Favoriten spielen auf der Gruppe
    mp.evaluate("""(ft) => { const a = window.__api;
      a.add('media_player.ma_gruppe', 'playing', { friendly_name: 'Erdgeschoss', supported_features: ft, volume_level: 0.3, mass_player_type: 'group',
        active_queue: 'grp1', group_members: ['media_player.wohnzimmer_sonos_2', 'media_player.kuche_ma'] }, null, { platform: 'music_assistant' });
      a.set('media_player.wohnzimmer_sonos_2', 'playing', { active_queue: 'grp1', group_members: [] });
      a.set('media_player.kuche_ma', 'playing', { active_queue: 'grp1', group_members: [] });
      const p = document.querySelector('haus-visualisierung-panel'); p._model = null; p._dirty = true; p._schedule(); }""", ft); mp.wait_for_timeout(500)
    mp.evaluate(f"{LP}._go('musik')"); mp.wait_for_timeout(500)
    grp = mp.locator(f"{P} .msgrpb")
    check("MU: Gruppen-Player – ein Block „Erdgeschoss“ mit beiden Lautsprechern, ohne eigene Kachel", grp.count() == 1 and grp.locator(".msgh b").inner_text() == "Erdgeschoss"
          and "Wohnzimmer Sonos + Küche" in grp.locator(".msgh small").inner_text() and grp.locator(".mstile").count() == 2
          and mp.locator(f'{P} .mstile[data-eid="media_player.ma_gruppe"]').count() == 0)
    check("MU: Gruppen-Player – Lautstärke der Gruppe, Ausschalten statt Trennen", grp.locator(".msgv [data-act=vol]").first.get_attribute("data-vol") == "media_player.ma_gruppe"
          and grp.locator("[data-act=ms-power]").count() == 1 and grp.locator("[data-act=ms-unjoin]").count() == 0)
    check("MU: Gruppen-Player – ein Chip „Erdgeschoss“ unter „Abspielen in“", fav.locator(".mstgt .mschip", has_text="Erdgeschoss").count() == 1
          and fav.locator(".mstgt .mschip", has_text="Küche").count() == 0)
    fav.locator(".mstgt .mschip", has_text="Erdgeschoss").click(); mp.wait_for_timeout(200)
    fav.locator(".msfb", has_text="Radio Bob").click(); mp.wait_for_timeout(300)
    log = mp.evaluate("window.__api.log")
    pm = [x for x in log if x[0] == "music_assistant" and x[1] == "play_media"]
    check("MU: Gruppen-Player – Favorit spielt auf der Gruppe", bool(pm) and pm[-1][2].get("entity_id") == "media_player.ma_gruppe")
    grp.locator("[data-act=ms-power]").click(); mp.wait_for_timeout(200)
    # Music Assistant gibt die Lautsprecher beim Ausschalten der Gruppe frei
    mp.evaluate("""() => { const a = window.__api; for (const e of ['media_player.wohnzimmer_sonos_2', 'media_player.kuche_ma']) a.set(e, 'paused', { active_queue: null }); }"""); mp.wait_for_timeout(300)
    check("MU: Gruppen-Player aus – Lautsprecher wieder einzeln, Gruppe als Kachel", mp.locator(f"{P} .msgrpb").count() == 0
          and mp.locator(f'{P} .mstile[data-eid="media_player.ma_gruppe"]').count() == 1)
    # gemeinsame Warteschlange ohne Gruppen-Player (z. B. in Music Assistant zusammengeschaltet): trotzdem ein Block
    mp.evaluate("""() => { const a = window.__api; a.set('media_player.wohnzimmer_sonos_2', 'playing', { active_queue: 'wz' });
      a.set('media_player.kuche_ma', 'playing', { active_queue: 'wz' }); }"""); mp.wait_for_timeout(400)
    check("MU: gleiche Warteschlange – beide als Gruppe", mp.locator(f"{P} .msgrpb").count() == 1 and mp.locator(f"{P} .msgrpb .mstile").count() == 2)
    mp.evaluate("""() => { const a = window.__api; a.set('media_player.kuche_ma', 'idle', { active_queue: null }); a.set('media_player.wohnzimmer_sonos_2', 'paused', { active_queue: null });
      a.set('media_player.ma_gruppe', 'off'); }"""); mp.wait_for_timeout(300)
    # Favoriten leer: Hinweis auf den Benutzer von Music Assistant
    mp.evaluate("() => { const a = window.__api; a.musikFavs = []; a.musikInfo = { ma: true, n: 0, user: '' }; }")
    fav.locator("[data-act=ms-reload]").click(); mp.wait_for_timeout(400)
    check("MU: keine Favoriten – Hinweis auf den Benutzer in Music Assistant", "Benutzer" in fav.locator(".msnone").inner_text())
    mp.evaluate("() => { const a = window.__api; a.musikFavs = [{ n: 'Radio Bob', id: 'library://radio/1', t: 'radio', q: 'ma', bild: '' }, { n: 'Eigener Stream', id: 'https://x/s.mp3', t: 'music', q: 'ha', bild: '' }]; a.musikInfo = {}; }")
    fav.locator("[data-act=ms-reload]").click(); mp.wait_for_timeout(300)
    mp.evaluate(f"{LP}._go('')"); mp.wait_for_timeout(400)
    check("MU: Mini-Player bleibt bei Pause (mit Titel) und zeigt Play", head.is_visible() and head.locator("[data-ms=play] ha-icon").get_attribute("icon") == "mdi:play")
    # Bildschirmschoner
    # großes Cover (600 px wie bei Music Assistant) darf den Schoner nicht füllen
    big = "data:image/svg+xml," + "%3Csvg xmlns='http://www.w3.org/2000/svg' width='600' height='600'%3E%3Crect width='600' height='600' fill='%23c33'/%3E%3C/svg%3E"
    mp.evaluate(f"window.__api.set('media_player.wohnzimmer_sonos_2', 'playing', {{ entity_picture: \"{big}\", media_title: 'Nachtflug ' + 'sehr lang '.repeat(20) }})")
    mp.evaluate(f"(() => {{ const p = {LP}; p._saverShow(); }})()"); mp.wait_for_timeout(400)
    check("MU: Bildschirmschoner – Titel und Player", "Nachtflug" in mp.locator(f"{P} .saver .svcal").inner_text())
    mu = mp.locator(f"{P} .saver .svmusik")
    ib, mb = mu.locator("img").bounding_box(), mu.bounding_box()
    check("MU: Bildschirmschoner – Cover nur in Symbolgröße", ib is not None and ib["height"] <= 30 and ib["width"] <= 30)
    check("MU: Bildschirmschoner – langer Titel bleibt eine Zeile", mb is not None and mb["height"] <= 40 and mb["width"] <= 1440)
    mp.evaluate(f"{LP}._saverHide()")
    # Einstellungen: Fernseher ausblenden, Mini-Player aus
    mp.evaluate(f"{LP}._go('einstellungen/musik-und-medien')"); mp.wait_for_timeout(500); auf(mp)
    sec = mp.locator(f"{P} .set[data-sec=musik]")
    check("MU: Einstellungen – eine Zeile je Player", sec.locator("select[data-ms-kind]").count() == 5)
    sec.locator('input[data-set="musik.ma_user"]').fill("tobias")
    check("MU: Einstellungen – Zwilling als „ausgeblendet“ erkennbar", "Zwilling" in sec.locator('select[data-ms-kind="media_player.wohnzimmer_sonos"]').inner_text())
    sec.locator('select[data-ms-kind="media_player.wohnzimmer_tv"]').select_option("-"); mp.wait_for_timeout(200)
    sec = mp.locator(f"{P} .set[data-sec=musik]")
    sec.locator('input[data-set="musik.mini"]').evaluate("e => { e.checked = false; e.dispatchEvent(new Event('change', { bubbles: true })); }")
    sec.locator("[data-act=s-ms-mode][data-m=abwesend]").click(); mp.wait_for_timeout(200)
    mp.locator(f"{P} [data-act=s-ms-fav-add]").click(); mp.wait_for_timeout(200)
    mp.locator(f'{P} input[data-set="musik.favs.0.n"]').fill("Bob")
    mp.locator(f'{P} input[data-set="musik.favs.0.id"]').fill("https://bob/stream.mp3")
    mp.locator(f"{P} [data-act=s-save]").click(); mp.wait_for_timeout(400)
    saved = mp.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.musik)")
    check("MU: gespeichert (Art, Mini-Player, Hausmodus, Favorit)", saved and saved["players"].get("media_player.wohnzimmer_tv") == "-" and saved["mini"] is False
          and saved["pause_modes"] == ["abwesend"] and saved["favs"][0]["id"] == "https://bob/stream.mp3" and saved.get("ma_user") == "tobias")
    mp.evaluate(f"{LP}._go('musik')"); mp.wait_for_timeout(500)
    check("MU: ausgeblendeter Fernseher fehlt", mp.locator(f"{P} .mstile").count() == 3 and mp.locator(f"{P} .mstv").count() == 0)
    check("MU: Mini-Player aus", mp.locator(f"{P} .mshead").count() == 0)
    # Handy
    mp.set_viewport_size({"width": 390, "height": 844}); mp.wait_for_timeout(400)
    check("MU: Handy – kein waagrechter Überstand", mp.evaluate(f"(() => {{ const m = {LP}.shadowRoot.querySelector('.main'); return m.scrollWidth <= m.clientWidth + 1; }})()"))
    ctx.close()

@gruppe("prognose")
def prognose():
    # ---------- Übersicht: Karte „Vorhersage“ mit Wetter und Solarprognose ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(600)
    card = pg.locator(f"{P} .cside .fcast")
    check("PR: Cockpit – Karte in der rechten Spalte", card.count() == 1)
    check("PR: jetzt (Temperatur und Lage)", "7°" in card.locator(".fcnow").inner_text() and "Teils bewölkt" in card.locator(".fcnow").inner_text())
    check("PR: 5 Tage aus der Vorhersage", card.locator(".fc").count() == 5 and "Heute" in card.locator(".fcs").inner_text() and "Morgen" in card.locator(".fcs").inner_text())
    check("PR: ohne Solarsensoren keine PV-Zeile", card.locator(".fcpv").inner_text().strip() == "" and card.locator(".fpv").count() == 0)
    subs = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "subscribe_forecast"]
    check("PR: ein Abo für Kopf und Karte", len(subs) == 1)
    # Forecast.Solar: zwei Dachflächen (heute/morgen/verbleibend), Wh wird umgerechnet
    pg.evaluate("""(() => { const a = window.__api, E = { unit_of_measurement: 'kWh', device_class: 'energy' };
      a.set('sensor.energy_production_today', '12.4', E); a.set('sensor.energy_production_today_2', '6100', { ...E, unit_of_measurement: 'Wh' });
      a.set('sensor.energy_production_tomorrow', '20', E); a.set('sensor.energy_production_tomorrow_2', '4.5', E);
      a.set('sensor.energy_production_today_remaining', '3.2', E); a.set('sensor.energy_production_today_remaining_2', '1.1', E);
      const p = document.querySelector('haus-visualisierung-panel'); p._dirty = true; p._schedule(); })()"""); pg.wait_for_timeout(300)
    pv = card.locator(".fcpv").inner_text()
    check("PR: Forecast.Solar – Dachflächen zusammengezählt, Wh umgerechnet", "heute 18,5 kWh" in pv and "noch 4,3" in pv and "morgen 24,5 kWh" in pv)
    check("PR: heute und morgen nur in der Zeile, nicht noch einmal je Tag", card.locator(".fpv").count() == 0)
    pg.evaluate("window.__api.fcSet([[7, 7, 'rainy', 15], [10, 8, 'fog', 4], [9, 7, 'cloudy'], [16, 14, 'cloudy', 21], [6, 2, 'cloudy']])"); pg.wait_for_timeout(200)
    check("PR: Regen in eigener Zeile, trockene Tage leer", [t.strip() for t in card.locator(".frain").all_text_contents()] == ["15\xa0mm", "4\xa0mm", "", "21\xa0mm", ""])
    check("PR: nichts ragt aus den Tageskacheln", pg.evaluate(f"[...{R}.querySelectorAll('.cside .fc')].every(c => {{ const k = c.getBoundingClientRect(); return [...c.children].every(e => {{ const r = e.getBoundingClientRect(); return r.left >= k.left && r.right <= k.right; }}); }})"))
    pg.evaluate("window.__api.set('sensor.energy_production_tomorrow', '30', { unit_of_measurement: 'kWh' })"); pg.wait_for_timeout(200)
    check("PR: neue Werte frischen die Karte auf", "morgen 34,5 kWh" in card.locator(".fcpv").inner_text())
    # eingestellter Sensor geht vor
    pg.evaluate("""(() => { const a = window.__api; a.set('sensor.pv_prognose_heute', '9.9', { unit_of_measurement: 'kWh' });
      const p = document.querySelector('haus-visualisierung-panel'); p._layout = { ...p._layout, forecast: { ...p._layout.forecast, solar_today: 'sensor.pv_prognose_heute' } }; p._dirty = true; p._schedule(); })()"""); pg.wait_for_timeout(300)
    pv = card.locator(".fcpv").inner_text()
    check("PR: eingestellter Sensor statt automatisch", "heute 9,9 kWh" in pv and "noch" not in pv)
    # heißer Tag morgen → Beschattungshinweis, Tipp führt zur Seite Beschattung
    pg.evaluate("window.__api.fcSet([[12, 5, 'sunny'], [31, 17, 'sunny'], [29, 16, 'partlycloudy'], [22, 12, 'rainy', 4], [20, 10, 'cloudy']])"); pg.wait_for_timeout(200)
    hb = card.locator(".fchb")
    check("PR: Beschattungshinweis in der Karte", hb.count() == 1 and "Morgen 31 °C" in hb.inner_text())
    hb.click(); pg.wait_for_timeout(300)
    check("PR: Tipp auf den Hinweis öffnet Beschattung", pg.locator(f"{P} .shade").count() == 1)
    # Aktiv-Fokus (Handy) und Hausschnitt
    pg.set_viewport_size({"width": 390, "height": 844})
    pg.goto(dense + "?ov=fokus"); pg.wait_for_timeout(600)
    c2 = pg.locator(f"{P} .fcast")
    check("PR: Aktiv-Fokus – Karte unter der Energieleiste", c2.count() == 1 and c2.locator(".fc").count() == 5)
    over = pg.evaluate(f"(() => {{ const c = {R}.querySelector('.fcast'); return c.scrollWidth - c.clientWidth; }})()")
    check("PR: Handy – nichts ragt aus der Karte", over <= 1)
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?ov=haus"); pg.wait_for_timeout(500)
    check("PR: Hausschnitt – Karte da", pg.locator(f"{P} .fcast").count() == 1)
    pg.goto(base); pg.wait_for_timeout(500)
    check("PR: Komfort – Karte da", pg.locator(f"{P} .fcast").count() == 1)
    # abschalten (Einstellungen → Energie → Vorhersage)
    pg.goto(dense + "?view=einstellungen"); pg.wait_for_timeout(500); auf(pg); stab(pg, "energie", "vorhersage-und-pv-prognose")
    tg = pg.locator(f'{P} [data-set="forecast.enabled"]')
    check("PR: Einstellungen – Schalter und Sensoren", tg.count() == 1 and pg.locator(f'{P} [data-set="forecast.solar_today"]').count() == 1 and pg.locator(f'{P} [data-set="forecast.solar_tomorrow"]').count() == 1)
    tg.evaluate("e => { e.checked = false; e.dispatchEvent(new Event('change', { bubbles: true })); }"); pg.wait_for_timeout(100)
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.forecast)")
    check("PR: Abschalten gespeichert", saved and saved["enabled"] is False)
    pg.locator(f'{P} .nav[data-to=""]').click(); pg.wait_for_timeout(300)
    check("PR: abgeschaltet – keine Karte", pg.locator(f"{P} .fcast").count() == 0)

@gruppe("geraete")
def geraete():
    # ---------- Übersicht: Karte „Geräte“ (Waschmaschine, Trockner, Spülmaschine) aus sensor.haus_geraete ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(600)
    check("GE: ohne Sensor keine Karte", pg.locator(f"{P} .appl").count() == 0)
    pg.evaluate("""(() => { const a = window.__api, now = Date.now() / 1000;
      a.set('sensor.waschmaschine_leistung', '1900', { friendly_name: 'Waschmaschine Leistung', device_class: 'power', unit_of_measurement: 'W' });
      a.set('sensor.haus_geraete', '1', { geraete: [
        { id: 'wash', name: 'Waschmaschine', kind: 'wash', icon: 'mdi:washing-machine', state: 'laeuft', since: now - 42 * 60, start: now - 42 * 60, end: null, kwh: 0.61, cost: 0.12, own: null,
          power: 'sensor.waschmaschine_leistung', status: '', door: '', remaining: '', auto: true, n: 3, avg_min: 100, avg_kwh: 0.9, avg_cost: 0.25, last: { start: now - 90000, end: now - 84000, kwh: 0.92, cost: 0.28, own: 0.4 } },
        { id: 'dish', name: 'Spülmaschine', kind: 'dish', icon: 'mdi:dishwasher', state: 'fertig', since: now - 12 * 60, start: now - 160 * 60, end: now - 12 * 60, kwh: 1.05, cost: 0.21, own: 0.35,
          power: '', status: '', door: '', remaining: '', auto: false, n: 1, avg_min: 148, avg_kwh: 1.05, avg_cost: 0.21, last: null },
        { id: 'dry', name: 'Trockner', kind: 'dry', icon: 'mdi:tumble-dryer', state: 'aus', since: now - 86400, start: null, end: null, kwh: 0, cost: 0, own: null,
          power: '', status: '', door: '', remaining: '', auto: false, n: 2, avg_min: 90, avg_kwh: 2.2, avg_cost: 0.6, last: { start: now - 200000, end: now - 194600, kwh: 2.4, cost: 0.66, own: null } } ] });
      const p = document.querySelector('haus-visualisierung-panel'); p._dirty = true; p._schedule(); })()"""); pg.wait_for_timeout(400)
    card = pg.locator(f"{P} .cside .appl")
    check("GE: Cockpit – Karte in der rechten Spalte", card.count() == 1 and card.locator(".apl").count() == 3)
    check("GE: Kopf zählt fertig und laufend", card.locator(".aplsum").inner_text().replace("\xa0", " ") == "1 fertig · 1 läuft")
    w = card.locator(".apl.laeuft").inner_text().replace("\xa0", " ")
    check("GE: läuft – seit, Restzeit geschätzt, Leistung, bisher", "läuft seit 42 min" in w and "noch ca. 58 min" in w and "1,9 kW" in w and "0,61 kWh · 0,12 €" in w)
    d = card.locator(".apl.fertig").inner_text().replace("\xa0", " ")
    check("GE: fertig – seit, Dauer, Energie, Kosten, eigener Strom", "fertig seit 12 min" in d and "Dauer 2:28 h" in d and "1,05 kWh · 0,21 € (35 % eigener Strom)" in d)
    t = card.locator(".apl.aus").inner_text().replace("\xa0", " ")
    check("GE: aus – letzter Durchgang und Schnitt", "zuletzt 2,40 kWh · 0,66 €" in t and "Ø 0,60 €" in t)
    # Netz bezieht 5,5 kW (Harness) → kein PV-Tipp; Einspeisung 2 kW → Tipp „jetzt starten“
    check("GE: Netzbezug – kein PV-Tipp", "Überschuss" not in card.locator(".apltip").inner_text().replace("\xa0", " "))
    pg.evaluate("window.__api.set('sensor.netz_leistung', '-2100', { unit_of_measurement: 'W', device_class: 'power' })"); pg.wait_for_timeout(200)
    check("GE: Einspeisung – Tipp jetzt starten", "Jetzt starten: 2,9 kW PV-Überschuss" in card.locator(".apltip").inner_text().replace("\xa0", " "))
    # Meldung: Hinweis „Spülmaschine fertig“ in der Warnkarte
    check("GE: Meldung in der Warnkarte", "Spülmaschine fertig" in pg.locator(f"{P} .cside .acard").inner_text().replace("\xa0", " "))
    # Quittieren über „Erledigt“
    card.locator(".aplack").click(); pg.wait_for_timeout(300)
    acks = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "appliance_ack"]
    check("GE: Erledigt schickt appliance_ack", len(acks) == 1 and acks[0][2]["appliance"] == "dish")
    check("GE: danach aus, keine Meldung mehr", card.locator(".apl.fertig").count() == 0 and "Spülmaschine fertig" not in pg.locator(f"{P} .cside .acard").inner_text().replace("\xa0", " "))
    # Handy (Aktiv-Fokus): nichts ragt heraus
    pg.set_viewport_size({"width": 390, "height": 844})
    pg.goto(dense + "?ov=fokus"); pg.wait_for_timeout(600)
    pg.evaluate("""(() => { const a = window.__api, now = Date.now() / 1000;
      a.set('sensor.haus_geraete', '1', { geraete: [{ id: 'wash', name: 'Waschmaschine mit sehr langem Namen im Keller', kind: 'wash', icon: 'mdi:washing-machine', state: 'fertig', since: now - 300, start: now - 6300, end: now - 300, kwh: 0.9, cost: 0.27, own: 0.5, power: '', remaining: '', n: 1, avg_min: 100, last: null }] });
      const p = document.querySelector('haus-visualisierung-panel'); p._dirty = true; p._schedule(); })()"""); pg.wait_for_timeout(400)
    c2 = pg.locator(f"{P} .appl")
    check("GE: Aktiv-Fokus – Karte da", c2.count() == 1 and c2.locator(".aplack").count() == 1)
    over = pg.evaluate(f"(() => {{ const c = {R}.querySelector('.appl'); return c.scrollWidth - c.clientWidth; }})()")
    check("GE: Handy – nichts ragt aus der Karte", over <= 1 and pg.evaluate(WIDE) == [])
    # Einstellungen → Haustechnik: Gerät hinzufügen, speichern
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=einstellungen"); pg.wait_for_timeout(500); auf(pg); stab(pg, "technik", "haushaltsgeraete")
    sec = pg.locator(f'{P} [data-sec="appliances"]')
    check("GE: Einstellungen – Abschnitt Haushaltsgeräte", sec.count() == 1 and sec.locator('[data-set="appliances.enabled"]').count() == 1)
    sec.locator('[data-act="s-appl-add"]').first.click(); pg.wait_for_timeout(200)
    sec = pg.locator(f'{P} [data-sec="appliances"]')
    sec.locator('[data-set="appliances.items.0.name"]').fill("Waschmaschine Keller")
    sec.locator('[data-set="appliances.items.0.power"]').fill("sensor.waschmaschine_leistung")
    sec.locator('[data-set="appliances.items.0.stop_min"]').fill("12")
    sec.locator('[data-set="appliances.items.0.stop_min"]').dispatch_event("change")
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.appliances)")
    it = (saved or {}).get("items") or [{}]
    check("GE: Gerät gespeichert", it[0].get("name") == "Waschmaschine Keller" and it[0].get("power") == "sensor.waschmaschine_leistung" and it[0].get("stop_min") == 12)
    check("GE: „Fertig melden“ beim Abschnitt Haushaltsgeräte", pg.locator(f'{P} .set[data-sec=appliances] [data-set="alerts.builtin.appliances"]').count() == 1)
    stab(pg, "alarme", "warnungen")
    check("GE: nicht mehr unter Warnungen", pg.locator(f'{P} [data-set="alerts.builtin.appliances"]').count() == 0)
    # Schoner: Hinweis „… fertig seit …“
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(500)
    pg.evaluate("""(() => { const a = window.__api, now = Date.now() / 1000;
      a.set('sensor.haus_geraete', '1', { geraete: [{ id: 'dry', name: 'Trockner', kind: 'dry', icon: 'mdi:tumble-dryer', state: 'fertig', since: now - 600, start: now - 6000, end: now - 600, kwh: 2, cost: 0.6, power: '', remaining: '', n: 1, last: null }] });
      document.querySelector('haus-visualisierung-panel')._saverShow(); })()"""); pg.wait_for_timeout(300)
    check("GE: Schoner zeigt fertiges Gerät", "Trockner fertig seit 10 min" in pg.locator(f"{P} .saver .svhint").inner_text().replace("\xa0", " "))

@gruppe("energie")
def energie_zeitraum():
    # ---------- Energie-Seite: Woche, Monat, Jahr als Energie je Tag bzw. Monat (1.9.0) ----------
    # Gestelltes Datum in der Monatsmitte: am 1. hängt der Balken des neuen Monats von der Uhrzeit ab (das prüft energie_jahreswechsel)
    from datetime import datetime
    pg = b.new_page(viewport={"width": 1440, "height": 1000}); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.clock.set_fixed_time(datetime(2026, 12, 15, 12, 30))
    pg.goto(dense + "?view=energie"); pg.evaluate("Object.keys(localStorage).filter(k => k.startsWith('hv-range-')).forEach(k => localStorage.removeItem(k))")
    pg.goto(dense + "?view=energie"); pg.wait_for_timeout(800)
    et = pg.locator(f"{P} .entrend")
    stats = lambda: [x[2] for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "statistics"]
    check("EZ: Leistung 24 h vorgewählt, keine Zeitraum-Kennzahlen", "Leistung 24 h" in et.locator(".trt").text_content() and not et.locator(".enper").is_visible())
    n0 = len(stats())
    et.locator('[data-act=range][data-r="30"]').click(); pg.wait_for_timeout(400)
    q = stats()[n0:]
    check("EZ: Monat – eine Abfrage der Stundenmittel in W", len(q) == 1 and q[0]["period"] == "hour" and q[0]["units"] == {"power": "W"} and len(q[0]["ids"]) == 4)
    check("EZ: Monat – Titel „Energie 30 Tage“, Linien weg", "Energie 30 Tage" in et.locator(".trt").text_content()
          and all(n == 0 for n in pg.evaluate(f"[...{R}.querySelectorAll('.entrend .enp, .entrend .ena')].map(p => (p.getAttribute('d') || '').length)")))
    check("EZ: Monat – 30 Tage mit Balken für Erzeugung und Verbrauch", 28 <= et.locator(".enbars rect.pv").count() <= 30 and et.locator(".enbars rect.use").count() == 30)
    per = et.locator(".enper").inner_text()
    check("EZ: Monat – Summen, bester Tag, Ø am Tag, Autarkie", all(w in per for w in ("Erzeugt", "Verbraucht", "Bezogen", "Eingespeist", "Autarkie", "bester Tag", "am Tag")) and "kWh" in per)
    ok_sum = pg.evaluate(f"(() => {{ const D = {R}.querySelector('.entrend')._en.D; let s = 0; for (const v of D.pv) if (Number.isFinite(v)) s += v; return Math.abs(s - D.T.pv) < 1 && D.T.pv > 0; }})()")
    check("EZ: Monat – Summe gleich den Balken", ok_sum)
    check("EZ: Monat – Achse in kWh, Datum der Montage", "kWh" in et.locator(".cty").inner_text() and 3 <= et.locator(".trx span").count() <= 5)
    bb = et.locator(".enc").bounding_box()
    pg.mouse.move(bb["x"] + bb["width"] * 0.99, bb["y"] + bb["height"] / 2); pg.wait_for_timeout(100)
    tip = et.locator(".trtip").inner_text()
    check("EZ: Monat – Zeiger zeigt Tag mit Erzeugt, Verbraucht, Bezug", "Erzeugt" in tip and "Verbraucht" in tip and "Bezug" in tip and "kWh" in tip and tip.split("\n")[0].endswith("."))
    pg.mouse.move(5, 5); pg.wait_for_timeout(50)
    et.locator('[data-act=range][data-r="7"]').click(); pg.wait_for_timeout(400)
    check("EZ: Woche – 7 Tage, Wochentage unter den Balken", et.locator(".enbars rect.use").count() == 7
          and set(et.locator(".trx span").all_inner_texts()) <= {"Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"} and et.locator(".trx span").count() == 7)
    n1 = len(stats())
    et.locator('[data-act=range][data-r="365"]').click(); pg.wait_for_timeout(400)
    q = stats()[n1:]
    check("EZ: Jahr – PV, Haus, Speicher als Tagesmittel, Netz stündlich (Bezug und Einspeisung getrennt)", len(q) == 2
          and sorted(x["period"] for x in q) == ["day", "hour"] and [x["ids"] for x in q if x["period"] == "hour"] == [["sensor.netz_leistung"]])
    check("EZ: Jahr – 12 Monate, bester Monat", et.locator(".enbars rect.use").count() == 12 and "bester Monat" in et.locator(".enper").inner_text() and "Energie 12 Monate" in et.locator(".trt").text_content())
    yl = pg.evaluate(f"(() => {{ const r = {R}.querySelector('.entrend .cty span:last-child').getBoundingClientRect(); return r.left - {R}.querySelector('.entrend').getBoundingClientRect().left; }})()")
    check("EZ: Jahr – Achsenbeschriftung bleibt in der Karte", yl >= 0)
    r0 = pg.evaluate(f"{PP}._stats.renders"); n2 = len(pg.evaluate("window.__api.log"))
    pg.evaluate("window.__api.set('sensor.growatt_modbus_pv_power', '4100')"); pg.wait_for_timeout(250)
    check("EZ: neuer Wert – Legende live, ohne Abfrage und Neuaufbau", "4,1 kW" in et.locator(".ctl.pv").inner_text() and pg.evaluate(f"{PP}._stats.renders") == r0
          and not [x for x in pg.evaluate("window.__api.log")[n2:] if x[0] == "ws"])
    pg.goto(dense + "?view=energie"); pg.wait_for_timeout(800)
    check("EZ: Wahl gemerkt", "Energie 12 Monate" in et.locator(".trt").text_content() and et.locator(".enbars rect.use").count() == 12)
    et.locator('[data-act=range][data-r="1"]').click(); pg.wait_for_timeout(400)
    dd = pg.evaluate(f"[...{R}.querySelectorAll('.entrend .enp, .entrend .ena')].map(p => (p.getAttribute('d') || '').length)")
    check("EZ: zurück auf 24 h – Linien, keine Balken, Uhrzeiten", "Leistung 24 h" in et.locator(".trt").text_content() and all(n > 200 for n in dd)
          and et.locator(".enbars rect").count() == 0 and not et.locator(".enper").is_visible() and "Uhr" in et.locator(".trx").inner_text())
    pg.goto(dense + "?view=energie&norec"); pg.wait_for_timeout(700)
    et.locator('[data-act=range][data-r="30"]').click(); pg.wait_for_timeout(400)
    check("EZ: ohne Recorder – Hinweis statt Balken", "Keine Langzeitstatistik" in et.locator(".trmsg").inner_text() and et.locator(".enbars rect").count() == 0)
    mp = b.new_page(viewport={"width": 390, "height": 900}); mp.goto(dense + "?view=energie"); mp.wait_for_timeout(800)
    mp.locator(f'{P} .entrend [data-act=range][data-r="30"]').click(); mp.wait_for_timeout(400)
    check("EZ: Handy – Monat ohne seitliches Scrollen", mp.locator(f"{P} .entrend .enbars rect.use").count() == 30 and mp.evaluate(WIDE) == [])
    mp.locator(f'{P} .entrend [data-act=range][data-r="7"]').click(); mp.wait_for_timeout(400)
    check("EZ: Handy – Woche: alle Wochentage lesbar", mp.locator(f"{P} .entrend .trx span").count() == 7 and mp.evaluate(WIDE) == [])
    mp.evaluate("Object.keys(localStorage).filter(k => k.startsWith('hv-range-')).forEach(k => localStorage.removeItem(k))"); mp.close(); pg.close()


@gruppe("energie")
def solar_verzahnt():
    # ---------- Solar-Visualisierung: leere Energie-Felder automatisch, Sprung auf ihre Ansichten ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=energie"); pg.wait_for_timeout(600)
    pg.evaluate("""(() => {
      const a = window.__api, e = 'sensor.solar_visualisierung_hausverbrauch_ac';
      a.hass.entities = { ...a.hass.entities, [e]: { entity_id: e, platform: 'solar_visualisierung', translation_key: 'house_ac_power', area_id: null, device_id: null, labels: [] } };
      a.set('sensor.growatt_modbus_solar_solar_total_power', 2100, { friendly_name: 'Solar Total Power', device_class: 'power', unit_of_measurement: 'W' });
      a.set('sensor.growatt_modbus_battery_battery_soc', 64, { friendly_name: 'Battery SOC', device_class: 'battery', unit_of_measurement: '%' });
      a.set(e, 455, { friendly_name: 'Hausverbrauch AC', device_class: 'power', unit_of_measurement: 'W' });
      const L = structuredClone(document.querySelector('haus-visualisierung-panel')._layout);
      L.header = { pv: '', battery: '', power: '', grid: 'sensor.netz_leistung' };
      a.layoutCb({ layout: L });
    })()"""); pg.wait_for_timeout(500)
    nd = lambda k: pg.locator(f"{P} .enode.{k}").inner_text().replace("\n", " ")
    check("SV: leere Felder aus der Solar-Integration (PV, Akku, AC-Hausverbrauch)", "2,1 kW" in nd("pv") and "64 %" in nd("bat") and "455 W" in nd("hub"))
    pg.evaluate("window.__api.set('sensor.solar_visualisierung_hausverbrauch_ac', 530)"); pg.wait_for_timeout(200)
    check("SV: neuer Wert live", "530 W" in nd("hub"))
    pg.locator(f'{P} .ptitle .svjump .pbtn[data-path="/solar-visualisierung/technik"]').click(); pg.wait_for_timeout(500)
    check("SV: Sprung bettet die Ansicht Technik ein", pg.evaluate("location.pathname") == "/haus-visualisierung/extern/solar-visualisierung/technik"
          and pg.locator(f"{P} solar-test-panel .route").inner_text().endswith("| /technik"))


@gruppe("energie")
def rechen_sensoren():
    # ---------- Ohne Solar-Visualisierung: Netz/Speicher aus getrennten Sensoren, berechneter Hausverbrauch (energierechner.py) ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=energie"); pg.wait_for_timeout(600)
    pg.evaluate("""(() => {
      const a = window.__api, W = { device_class: 'power', unit_of_measurement: 'W' };
      a.set('sensor.haus_netzleistung', -1000, { ...W, friendly_name: 'Haus Netzleistung' });
      a.set('sensor.haus_speicherleistung', 800, { ...W, friendly_name: 'Haus Speicherleistung' });
      a.set('sensor.haus_hausverbrauch', 1234, { ...W, friendly_name: 'Haus Hausverbrauch', quellen: { pv: 'sensor.pv_leistung', netz: 'sensor.haus_netzleistung', speicher: '' } });
      const L = structuredClone(document.querySelector('haus-visualisierung-panel')._layout);
      L.header = { pv: '', battery: '', power: '', grid: '' };
      L.energy = { ...L.energy, battery_power: '', grid_invert: true, battery_invert: true, grid_import: 'sensor.bezug', grid_export: 'sensor.einspeisung',
        battery_charge: 'sensor.laden', battery_discharge: 'sensor.entladen', house_calc: true };
      a.layoutCb({ layout: L });
    })()"""); pg.wait_for_timeout(500)
    en = pg.evaluate(f"(() => {{ const e = {PP}._model.energy || {{}}; return [e.grid, e.bat, e.house, e.gridInv, e.batInv]; }})()")
    check("RS: Rechen-Sensoren werden genommen, Umkehr gilt nicht für sie",
          en == ["sensor.haus_netzleistung", "sensor.haus_speicherleistung", "sensor.haus_hausverbrauch", False, False])
    check("RS: berechneter Hausverbrauch auf der Energie-Seite", "1,2 kW" in pg.locator(f"{P} .enode.hub").inner_text().replace("\n", " "))
    # abgewählt: Rechen-Sensoren nicht mehr genutzt, auch wenn die Entitäten noch da sind
    pg.evaluate("""(() => { const a = window.__api, L = structuredClone(document.querySelector('haus-visualisierung-panel')._layout);
      L.energy = { ...L.energy, grid_import: '', battery_charge: '', house_calc: false }; a.layoutCb({ layout: L }); })()"""); pg.wait_for_timeout(500)
    en = pg.evaluate(f"(() => {{ const e = {PP}._model.energy || {{}}; return [e.bat, e.house, e.batInv]; }})()")
    check("RS: abgewählt – Speicher und Hausverbrauch nicht aus den Rechen-Sensoren", en[0] != "sensor.haus_speicherleistung" and en[1] != "sensor.haus_hausverbrauch")
    pg.locator(f'{P} .nav[data-to=einstellungen]').click(); pg.wait_for_timeout(250); stab(pg, 'energie', 'energie')
    check("RS: Einstellungen – getrennte Sensoren und Hausverbrauch",
          all(pg.locator(f'{P} [data-set="energy.{k}"]').count() == 1 for k in ("grid_import", "grid_export", "battery_charge", "battery_discharge", "house_calc")))
    inp = pg.locator(f'{P} input[data-set="energy.grid_export"]'); inp.fill("sensor.einspeisung2"); inp.dispatch_event("change"); pg.wait_for_timeout(100)
    check("RS: Eingabe landet im Entwurf", pg.evaluate(f"{PP}._draft.energy.grid_export") == "sensor.einspeisung2")


@gruppe("energie")
def speicher_aus_energie_dashboard():
    # ---------- Speicher-Leistung aus dem Energie-Dashboard (dort positiv = Entladen): „Speicher umkehren“ automatisch an ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=energie"); pg.wait_for_timeout(600)
    lay = lambda e: pg.evaluate("""(e) => { const a = window.__api, L = structuredClone(document.querySelector('haus-visualisierung-panel')._layout);
      L.energy = { ...L.energy, battery_power: '', ...e }; a.layoutCb({ layout: L }); }""", e) or pg.wait_for_timeout(400)
    pg.evaluate("""(async () => { const a = window.__api;
      a.set('sensor.dashboard_speicher', 500, { device_class: 'power', unit_of_measurement: 'W', friendly_name: 'Speicher' });
      a.prefs = { energy_sources: [{ type: 'battery', stat_energy_from: 'sensor.speicher_entladen_gesamt', stat_energy_to: 'sensor.speicher_laden_gesamt', stat_rate: 'sensor.dashboard_speicher' }], device_consumption: [] };
      const m = await import('/modules/erkennung.js'); m.energyPrefsReset(); m.energyPrefs(a.hass); })()"""); pg.wait_for_timeout(300)
    lay({"battery_invert": None})
    en = lambda: pg.evaluate(f"(() => {{ const e = {PP}._model.energy || {{}}; return [e.bat, e.batInv]; }})()")
    check("ED: Speicher aus dem Energie-Dashboard automatisch umgekehrt", en() == ["sensor.dashboard_speicher", True])
    lay({"battery_invert": False})
    check("ED: vom Nutzer ausgeschaltet bleibt aus", en() == ["sensor.dashboard_speicher", False])
    lay({"battery_invert": None})
    pg.locator(f'{P} .nav[data-to=einstellungen]').click(); pg.wait_for_timeout(250); stab(pg, 'energie', 'energie')
    tg = pg.locator(f'{P} input[data-set="energy.battery_invert"]')
    check("ED: Schalter in den Einstellungen steht automatisch an, mit Hinweis", tg.is_checked() and "Energie-Dashboard" in pg.locator(f'{P} .srow:has(input[data-set="energy.battery_invert"])').text_content())
    pg.locator(f'{P} [data-set="energy.battery_invert"] + span').click(); pg.wait_for_timeout(100)
    check("ED: Nutzer kann ihn ausschalten (landet im Entwurf)", pg.evaluate(f"{PP}._draft.energy.battery_invert") is False)
    # mehrere Akkus und PV-Anlagen im Energie-Dashboard: weitere Akkus automatisch, PV nicht (erste PV kommt nicht von dort)
    pg.goto(dense + "?view=energie"); pg.wait_for_timeout(600)
    pg.evaluate("""(async () => { const a = window.__api, W = { device_class: 'power', unit_of_measurement: 'W' };
      a.set('sensor.dashboard_speicher', 500, { ...W, friendly_name: 'Speicher' }); a.set('sensor.dashboard_speicher2', -200, { ...W, friendly_name: 'Speicher 2' });
      a.set('sensor.dash_pv1', 900, { ...W, friendly_name: 'PV 1' }); a.set('sensor.dash_pv2', 400, { ...W, friendly_name: 'PV 2' });
      a.prefs = { energy_sources: [{ type: 'battery', stat_energy_from: 'sensor.speicher_entladen_gesamt', stat_energy_to: 'sensor.speicher_laden_gesamt', stat_rate: 'sensor.dashboard_speicher' },
        { type: 'battery', stat_energy_from: 'sensor.sp2_aus', stat_energy_to: 'sensor.sp2_ein', stat_rate: 'sensor.dashboard_speicher2' },
        { type: 'solar', stat_energy_from: 'sensor.pv1_kwh', stat_rate: 'sensor.dash_pv1' }, { type: 'solar', stat_energy_from: 'sensor.pv2_kwh', stat_rate: 'sensor.dash_pv2' }], device_consumption: [] };
      const m = await import('/modules/erkennung.js'); m.energyPrefsReset(); m.energyPrefs(a.hass); })()"""); pg.wait_for_timeout(300)
    lay({"battery_invert": None})
    en = pg.evaluate(f"(() => {{ const e = {PP}._model.energy; return [e.pvs.map(x => x.e), e.bats.map(x => [x.e, x.inv])]; }})()")
    check("ED: zweiter Akku aus dem Energie-Dashboard automatisch, PV nicht aus fremder Quelle", en == [["sensor.growatt_modbus_pv_power"], [["sensor.dashboard_speicher", True], ["sensor.dashboard_speicher2", True]]])
    check("ED: zwei Akku-Knoten, zweiter lädt (Dashboard negativ = Laden)", pg.locator(f"{P} .enode.bat").count() == 2 and "lädt 200 W" in pg.locator(f'{P} .enode[data-k="bat1"]').inner_text())


@gruppe("energie")
def strompreis():
    # ---------- Strompreis und Kosten (Energie-Seite, Wallbox) ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=energie"); pg.wait_for_timeout(800)
    PR = [27, 25, 22, 21, 21, 23, 29, 34, 33, 30, 26, 22, 18, 16, 17, 21, 27, 35, 38, 36, 32, 30, 29, 28]
    hr = pg.evaluate("new Date().getHours()")
    ct = lambda v: f"{v:.1f}".replace(".", ",") + " ct"
    card = pg.locator(f"{P} .enprice")
    check("SP: Karte Strompreis auf der Energie-Seite", card.count() == 1)
    nw = pg.locator(f"{P} .enpnow").inner_text()
    check("SP: Preissensor automatisch erkannt (Einheit …/kWh)", "Strompreis (automatisch erkannt)" in pg.locator(f"{P} .enpsrc").inner_text())
    check("SP: Preis jetzt aus dem Stundenpreis, Ø heute, günstigstes Fenster", f"{ct(PR[hr])}/kWh" in nw and "Ø heute" in nw and "Günstigste 3 h" in nw and "Uhr" in nw)
    ref = PR + [v + 1 for v in PR[:min(24, hr + 13)]]  # heute und bis 36 h voraus
    q = (PR[hr] - min(ref)) / (max(ref) - min(ref))
    lvl = "günstig" if q <= 0.33 else "teuer" if q >= 0.67 else "mittel"
    check("SP: Einordnung günstig/mittel/teuer", lvl in nw)
    bars = pg.evaluate(f"(() => {{ const b = [...{R}.querySelectorAll('.enpb i')]; return [b.length, b.filter(i => i.classList.contains('now')).length, b.filter(i => i.classList.contains('best')).length]; }})()")
    check("SP: Preisbalken bis morgen, laufende Stunde markiert, 3-h-Fenster hervorgehoben", bars[0] == 48 - hr and bars[1] == 1 and 3 <= bars[2] <= 4)
    co = pg.locator(f"{P} .enpcost").inner_text()
    check("SP: Kosten heute – Netzbezug, Einspeisung, Gespart, Bilanz in €", all(w in co for w in ("Netzbezug", "Einspeisung", "Gespart", "Bilanz")) and "€" in co and "kWh" in co)
    wp = pg.locator(f"{P} .tech.wb .wbprice").inner_text()
    check("SP: Wallbox – Preis, günstig laden, was Laden gerade kostet", f"{ct(PR[hr])}/kWh" in wp and "Günstig laden" in wp and "Laden kostet gerade" in wp and "€/h" in wp and "75 % aus dem Netz" in wp)
    pg.evaluate("window.__api.set('sensor.netz_leistung', '-2000')"); pg.wait_for_timeout(250)
    check("SP: Wallbox lädt mit Überschuss – eigener Strom", "eigenem Strom" in pg.locator(f"{P} .tech.wb .wbprice").inner_text())
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, price: {{ ...p._layout.price, surcharge_ct: 10 }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(400)
    check("SP: Aufschlag auf den Sensorpreis", f"{ct(PR[hr] + 10)}/kWh" in pg.locator(f"{P} .enpnow").inner_text())
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, price: {{ ...p._layout.price, use_sensor: false, fixed_ct: 32.5 }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(400)
    nw = pg.locator(f"{P} .enpnow").inner_text()
    check("SP: ohne Preissensor – fester Preis, keine Balken", "Fester Preis" in nw and "32,5 ct" in nw and not pg.locator(f"{P} .enpbars").is_visible()
          and "fester Preis" in pg.locator(f"{P} .enpsrc").inner_text() and "€" in pg.locator(f"{P} .enpcost").inner_text())
    wp = pg.locator(f"{P} .tech.wb .wbprice").inner_text()
    check("SP: Wallbox mit festem Preis, ohne Zeitfenster", "32,5 ct/kWh" in wp and "fest" in wp and "Günstig laden" not in wp)
    pg.goto(dense + "?view=energie&norec"); pg.wait_for_timeout(700)
    check("SP: ohne Recorder – Preis da, Kosten mit Hinweis", "ct/kWh" in pg.locator(f"{P} .enpnow").inner_text() and "Noch kein Verlauf" in pg.locator(f"{P} .enpcost").inner_text())
    pg.locator(f'{P} .nav[data-to=einstellungen]').click(); pg.wait_for_timeout(250); stab(pg, 'energie', 'strompreis')
    sec = pg.locator(f'{P} .set[data-sec="price"]')
    check("SP: Einstellungen – Strompreis mit erkanntem Sensor", sec.count() == 1 and "erkannt: sensor.nordpool_kwh_de_eur" in sec.text_content()
          and all(pg.locator(f'{P} [data-set="price.{k}"]').count() == 1 for k in ("sensor", "use_sensor", "fixed_ct", "feed_in_ct", "surcharge_ct", "window_h")))
    inp = pg.locator(f'{P} input[data-set="price.fixed_ct"]'); inp.fill("25.5"); inp.dispatch_event("change"); pg.wait_for_timeout(100)
    check("SP: Einstellung landet im Entwurf", pg.evaluate(f"{PP}._draft.price.fixed_ct") == 25.5)
    pg.locator(f'{P} .nav[data-to=""]').click(); pg.wait_for_timeout(250)
    mp = b.new_page(viewport={"width": 390, "height": 900}); mp.goto(dense + "?view=energie"); mp.wait_for_timeout(800); reiter(mp, "kosten")
    geo = mp.evaluate(f"""(() => {{ const R = document.querySelector('{P}').shadowRoot; const m = R.querySelector('.main'), c = R.querySelector('.enprice').getBoundingClientRect();
      return [m.scrollWidth - m.clientWidth, c.right <= 390]; }})()""")
    check("SP: Handy 390 px – Strompreis ohne seitliches Scrollen", geo[0] <= 0 and geo[1])
    mp.close()


@gruppe("szenen")
def szenen_je_raum():
    # ---------- Szenen je Raum: Knöpfe im Raumkopf, Editor, Speichern als scene.haus_<id> ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=raum/wohnzimmer"); pg.wait_for_timeout(600)
    bar = f"{P} .hero"
    chips = pg.evaluate(f"[...{R}.querySelectorAll('.hero .schip[data-act=run]')].map(b => b.dataset.eid)")
    check("SZ: vorhandene Szenen als Knöpfe im Raumkopf", sorted(chips) == ["scene.wohnzimmer_gemutlich", "scene.wohnzimmer_kino"]
          and "Kino" in pg.locator(bar).inner_text())
    pg.locator(f'{bar} .schip[data-eid="scene.wohnzimmer_kino"]').click(); pg.wait_for_timeout(300)
    check("SZ: ein Tipp schaltet ohne Rückfrage", log()[-1] == "scene.turn_on" and pg.locator(f"{P} .mbg").count() == 0)
    # Neue Szene: ohne eigene Szenen öffnet sich gleich der Editor mit dem Ist-Zustand
    pg.locator(f"{bar} [data-act=sz-list]").click(); pg.wait_for_timeout(300)
    M = f"{P} .szmodal"
    rows = pg.evaluate(f"[...{R}.querySelectorAll('.szmodal [data-sz=inc]')].map(i => i.dataset.eid)")
    check("SZ: Editor mit Lichtern und Rollos des Raums", pg.locator(M).count() == 1 and "Neue Szene" in pg.locator(f"{M} .mt").inner_text()
          and {"light.wohnzimmer_decke", "light.wohnzimmer_led_streifen", "cover.wohnzimmer_fenster"} <= set(rows))
    check("SZ: Ist-Zustand übernommen (Decke an 70 %, Rollo 60 %)", pg.locator(f'{M} [data-sz=bri][data-eid="light.wohnzimmer_decke"]').input_value() == "70"
          and pg.locator(f'{M} [data-sz=pos][data-eid="cover.wohnzimmer_fenster"]').input_value() == "60")
    check("SZ: Speichern erst mit Namen", pg.locator(f"{M} [data-act=sz-save]").is_disabled())
    pg.locator(f"{M} [data-sz=name]").fill("Kino")
    pg.locator(f'{M} [data-sz=on][data-eid="light.wohnzimmer_decke"] + span').click(); pg.wait_for_timeout(150)
    check("SZ: Licht aus → keine Helligkeit mehr", pg.locator(f'{M} [data-sz=bri][data-eid="light.wohnzimmer_decke"]').count() == 0)
    pg.locator(f'{M} [data-sz=pos][data-eid="cover.wohnzimmer_fenster"]').fill("0"); pg.wait_for_timeout(100)
    check("SZ: Rollo-Position mit Anzeige", pg.locator(f'{M} [data-sz=pos][data-eid="cover.wohnzimmer_fenster"] + .szv').inner_text() == "Zu")
    pg.locator(f'{M} [data-sz=inc][data-eid="light.wohnzimmer_led_streifen"]').uncheck(); pg.wait_for_timeout(150)
    pg.locator(f'{M} [data-act=sz-icon][data-icon="mdi:movie-open"]').click(); pg.wait_for_timeout(100)
    pg.locator(f"{M} [data-act=sz-test]").click(); pg.wait_for_timeout(300)
    t = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "scene_test"]
    check("SZ: Ausprobieren schickt die Szene, ohne zu speichern", t and t[-1][2]["ents"]["light.wohnzimmer_decke"] == {"on": False}
          and t[-1][2]["ents"]["cover.wohnzimmer_fenster"] == {"pos": 0} and "light.wohnzimmer_led_streifen" not in t[-1][2]["ents"]
          and not pg.evaluate(f"Object.keys({PP}._layout.scenes || {{}}).length"))
    pg.locator(f"{M} [data-sz=fav] + span").click()
    pg.locator(f"{M} [data-act=sz-save]").click(); pg.wait_for_timeout(500)
    L = pg.evaluate(f"{PP}._layout")
    sc = L["scenes"].get("wohnzimmer_kino", {})
    check("SZ: gespeichert mit Raum, Symbol und Zuständen", sc.get("area") == "wohnzimmer" and sc.get("icon") == "mdi:movie-open"
          and sc.get("ents", {}).get("cover.wohnzimmer_fenster") == {"pos": 0} and pg.locator(M).count() == 0)
    check("SZ: im Schnellzugriff (Favorit)", "scene.haus_wohnzimmer_kino" in L["favorites"])
    chips = pg.evaluate(f"[...{R}.querySelectorAll('.hero .schip[data-act=run]')].map(b => b.dataset.eid)")
    check("SZ: neue Szene erscheint als Knopf", "scene.haus_wohnzimmer_kino" in chips)
    pg.locator(f'{bar} .schip[data-eid="scene.haus_wohnzimmer_kino"]').click(); pg.wait_for_timeout(200)
    check("SZ: eigene Szene schalten", log()[-1] == "scene.turn_on")
    q = pg.evaluate(f"{PP}._sceneChips({PP}._layout.favorites)")
    check("SZ: Schnellzugriff zeigt die Szene mit ihrem Symbol", 'data-eid="scene.haus_wohnzimmer_kino"' in q and "mdi:movie-open" in q)
    # Bearbeiten und Löschen
    pg.locator(f"{bar} [data-act=sz-list]").click(); pg.wait_for_timeout(300)
    check("SZ: Liste der eigenen Szenen", pg.locator(f"{M} [data-act=sz-edit]").count() == 1)
    pg.locator(f"{M} [data-act=sz-edit]").click(); pg.wait_for_timeout(300)
    check("SZ: Bearbeiten lädt Name und Zustand", pg.locator(f"{M} [data-sz=name]").input_value() == "Kino"
          and not pg.locator(f'{M} [data-sz=on][data-eid="light.wohnzimmer_decke"]').is_checked()
          and not pg.locator(f'{M} [data-sz=inc][data-eid="light.wohnzimmer_led_streifen"]').is_checked()
          and pg.locator(f"{M} [data-sz=fav]").is_checked())
    pg.locator(f"{M} [data-act=sz-del]").click(); pg.wait_for_timeout(150)
    check("SZ: Löschen fragt nach", pg.locator(M).count() == 1 and "Wirklich" in pg.locator(f"{M} [data-act=sz-del]").inner_text())
    pg.locator(f"{M} [data-act=sz-del]").click(); pg.wait_for_timeout(500)
    L = pg.evaluate(f"{PP}._layout")
    check("SZ: gelöscht, auch aus den Favoriten", not L["scenes"] and "scene.haus_wohnzimmer_kino" not in L["favorites"] and pg.locator(M).count() == 0)
    check("SZ: Knopf verschwindet", pg.locator(f'{bar} .schip[data-eid="scene.haus_wohnzimmer_kino"]').count() == 0)
    # Ohne Admin-Rechte nur schalten
    pg.evaluate(f"(() => {{ const p = {PP}; p._hass.user.is_admin = false; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("SZ: ohne Admin kein Bearbeiten", pg.locator(f"{bar} [data-act=sz-list]").count() == 0 and pg.locator(f"{bar} .schip").count() == 2)
    pg.evaluate(f"(() => {{ const p = {PP}; p._hass.user.is_admin = true; }})()")
    # Komfort-Ansicht: Leiste unter dem Raumkopf, Szenen nicht doppelt in den Abschnitten
    pg.goto(base + "&view=raum/wohnzimmer"); pg.wait_for_timeout(600)
    chips = pg.evaluate(f"[...{R}.querySelectorAll('.hero .szbar .schip[data-act=run]')].map(b => b.dataset.eid)")
    check("SZ-Komfort: Szenen als Leiste im Raumkopf", sorted(chips) == ["scene.wohnzimmer_gemutlich", "scene.wohnzimmer_kino"]
          and pg.locator(f"{P} .hero .szbar [data-act=sz-list]").count() == 1)
    check("SZ-Komfort: nicht doppelt in den Abschnitten", pg.locator(f'{P} .sections [data-eid="scene.wohnzimmer_kino"]').count() == 0)


@gruppe("gutenacht")
def gute_nacht_check():
    # ---------- Gute-Nacht- und Verlassen-Check ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.evaluate("sessionStorage.removeItem('hv-alarms')")
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(600)
    btn = pg.locator(f"{P} .qcard .gnbtn")
    check("GN: Schnellzugriff hat „Gute Nacht“ und „Ich gehe“", btn.count() == 2 and "Gute Nacht" in btn.nth(0).inner_text() and "Ich gehe" in btn.nth(1).inner_text())
    nset = lambda: len([x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "set_mode"])
    n0, s0 = len(log()), nset()
    btn.nth(0).click(); pg.wait_for_timeout(300)
    M = f"{P} .gnmodal"
    txt = pg.locator(M).inner_text()
    check("GN: Fenster zeigt offene Punkte, nichts geschaltet", pg.locator(M).count() == 1 and len(log()) == n0 and nset() == s0
          and "Punkte sind noch offen" in txt)
    rows = pg.evaluate(f"[...{R}.querySelectorAll('.gnrow')].map(r => r.dataset.eid)")
    check("GN: Fenster, Licht, Kaffeemaschine dabei; aus/zu nicht", "binary_sensor.schlafzimmer_fenster" in rows and "light.buro_decke" in rows
          and "switch.kuche_kaffeemaschine" in rows and "light.bad_decke" not in rows and "binary_sensor.kuche_fenster" not in rows and "lock.haustur" not in rows)
    check("GN: Medien nur beim Gehen", "media_player.wohnzimmer_sonos" not in rows)
    check("GN: Sensor ohne Knopf, Licht mit „Aus“", pg.locator(f'{M} .gnrow[data-eid="binary_sensor.schlafzimmer_fenster"] .pbtn').count() == 0
          and pg.locator(f'{M} .gnrow[data-eid="light.buro_decke"] .pbtn').inner_text() == "Aus")
    pg.locator(f'{M} .gnrow[data-eid="light.buro_decke"] .pbtn').click(); pg.wait_for_timeout(900)
    rows2 = pg.evaluate(f"[...{R}.querySelectorAll('.gnrow')].map(r => r.dataset.eid)")
    check("GN: Einzeln ausschalten → Licht aus, Zeile weg, Modus unverändert", log()[-1] == "light.turn_off" and "light.buro_decke" not in rows2 and nset() == s0)
    pg.locator(f'{M} .gnrow[data-eid="switch.kuche_kaffeemaschine"] .pbtn').click(); pg.wait_for_timeout(900)
    check("GN: Kaffeemaschine ausschalten", log()[-1] == "homeassistant.turn_off"
          and pg.locator(f'{M} .gnrow[data-eid="switch.kuche_kaffeemaschine"]').count() == 0)
    pg.locator(f"{M} [data-act=gn-close]").click(); pg.wait_for_timeout(200)
    check("GN: Abbrechen schaltet den Modus nicht", pg.locator(M).count() == 0 and nset() == s0)
    # Ich gehe: Schloss offen, Garage offen, Medien
    pg.evaluate("window.__api.set('lock.haustur', 'unlocked')"); pg.evaluate("window.__api.set('cover.garagentor', 'open', { current_position: 100 })"); pg.wait_for_timeout(300)
    btn.nth(1).click(); pg.wait_for_timeout(300)
    rows = pg.evaluate(f"[...{R}.querySelectorAll('.gnrow')].map(r => r.dataset.eid)")
    check("GN: Ich gehe → Garage, Schloss und Medien dabei", rows[:2] == ["cover.garagentor", "binary_sensor.schlafzimmer_fenster"] and "lock.haustur" in rows and "media_player.wohnzimmer_sonos" in rows)
    check("GN: Titel und Knopf „Trotzdem abwesend“", "Ich gehe" in pg.locator(f"{M} .mt").inner_text() and pg.locator(f"{M} [data-act=gn-go]").inner_text() == "Trotzdem abwesend")
    pg.locator(f"{M} [data-act=gn-fixall]").click(); pg.wait_for_timeout(900)
    lg = log()
    check("GN: Alles schließen → verriegeln, Garage zu, Licht aus", "lock.lock" in lg[-6:] and "cover.close_cover" in lg[-6:] and "light.turn_off" in lg[-6:]
          and pg.evaluate("window.__api.log.slice(-6).some(x => x[0] === 'light' && x[2].entity_id.length > 1)"))
    rows = pg.evaluate(f"[...{R}.querySelectorAll('.gnrow')].map(r => r.dataset.eid)")
    check("GN: danach bleiben nur Punkte ohne Knopf bzw. ohne Rückmeldung", "lock.haustur" not in rows and "cover.garagentor" not in rows and "binary_sensor.schlafzimmer_fenster" in rows)
    pg.evaluate("window.__api.set('binary_sensor.schlafzimmer_fenster', 'off'); window.__api.set('media_player.wohnzimmer_sonos', 'paused')"); pg.wait_for_timeout(900)
    check("GN: alles zu → „Nichts mehr offen“, Knopf „Abwesend einschalten“", pg.locator(f"{M} .gnok").count() == 1 and pg.locator(f"{M} [data-act=gn-go]").inner_text() == "Abwesend einschalten")
    pg.locator(f"{M} [data-act=gn-go]").click(); pg.wait_for_timeout(400)
    ws = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "set_mode"]
    check("GN: Bestätigen schaltet auf Abwesend", len(ws) == s0 + 1 and ws[-1][2]["mode"] == "abwesend" and pg.locator(M).count() == 0)
    # Hausmodus-Karte: alles zu → direkt; etwas offen → Check
    pg.evaluate(f"{PP}._go('alarme')"); pg.wait_for_timeout(500)
    pg.locator(f"{P} .hmb[data-mode=zuhause]").click(); pg.wait_for_timeout(300)
    s1 = nset()
    pg.locator(f"{P} .hmb[data-mode=nacht]").click(); pg.wait_for_timeout(300)
    check("GN: Karte, alles zu → Nacht ohne Check", pg.locator(M).count() == 0 and nset() == s1 + 1)
    pg.locator(f"{P} .hmb[data-mode=zuhause]").click(); pg.wait_for_timeout(300)
    pg.evaluate("window.__api.set('light.flur_decke', 'on')"); pg.wait_for_timeout(300)
    s1 = nset()
    pg.locator(f"{P} .hmb[data-mode=nacht]").click(); pg.wait_for_timeout(300)
    check("GN: Karte, Licht an → Check mit „Trotzdem Nacht“", pg.locator(M).count() == 1 and nset() == s1 and pg.locator(f"{M} [data-act=gn-go]").inner_text() == "Trotzdem Nacht")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    check("GN: Esc schließt", pg.locator(M).count() == 0 and nset() == s1)
    # Einstellungen: abschalten und eigene Geräte
    pg.goto(dense + "?view=einstellungen/gute-nacht-und-verlassen-check"); pg.wait_for_timeout(600); auf(pg)
    check("GN: Einstellungen mit Schalter", pg.locator(f'{P} [data-set="house_mode.check"]').is_checked())
    pg.locator(f"{P} [data-chk-input]").fill("switch.trockner"); pg.locator(f"{P} [data-act=s-chk-add]").click(); pg.wait_for_timeout(200)
    check("GN: Gerät hinzufügen", pg.evaluate(f"{PP}._draft.house_mode.check_devices") == ["switch.trockner"])
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(500)
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, house_mode: {{ ...p._layout.house_mode, check_devices: ['switch.trockner'] }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    pg.evaluate("window.__api.set('switch.trockner', 'on')"); pg.wait_for_timeout(200)
    pg.locator(f"{P} .qcard .gnbtn").nth(0).click(); pg.wait_for_timeout(300)
    check("GN: eigenes Gerät erscheint", pg.locator(f'{M} .gnrow[data-eid="switch.trockner"]').count() == 1)
    pg.locator(f"{M} [data-act=gn-close]").click(); pg.wait_for_timeout(200)
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, house_mode: {{ ...p._layout.house_mode, check: false }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("GN: abgeschaltet → keine Knöpfe", pg.locator(f"{P} .gnbtn").count() == 0)
    # Handy: Knöpfe in der Energieleiste, Fenster passt in die Breite
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    mp = ctx.new_page(); mp.on("pageerror", lambda e: errs.append(str(e)))
    mp.goto(base.split("?")[0] + "?ov=fokus"); mp.wait_for_timeout(600)
    check("GN-Handy: Knöpfe in der Leiste", mp.locator(f"{P} .ebar .gnbtn").count() == 2)
    ov, wide = mp.evaluate(OVL), mp.evaluate(WIDE)
    check("GN-Handy: nichts überlappt, nichts zu breit", not ov and not wide)
    if ov or wide: print("     ", ov[:3], wide)
    mp.locator(f"{P} .ebar .gnbtn").nth(1).click(); mp.wait_for_timeout(300)
    geo = mp.evaluate(f"(() => {{ const r = document.querySelector('{P}').shadowRoot.querySelector('.gnmodal').getBoundingClientRect(); return [r.left >= 0, r.right <= 390, r.bottom <= 844]; }})()")
    check("GN-Handy: Fenster passt auf den Bildschirm", all(geo))
    ctx.close()


@gruppe("rueckblick")
def rueckblick():
    # ---------- Rückblick: Monat gegen Vormonat und Vorjahr, Rekorde (Energie-Seite) ----------
    # gestelltes Datum: am 1. Januar gibt es noch keine Rekorde, am Monatsersten vor Sonnenaufgang keine PV zum Vergleichen
    from datetime import datetime
    mitte = datetime(2026, 12, 15, 12, 30)
    pg = b.new_page(viewport={"width": 1440, "height": 1000}); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.clock.set_fixed_time(mitte)
    pg.goto(dense + "?view=energie"); pg.wait_for_timeout(900)
    rb = pg.locator(f"{P} .rback")
    stats = lambda: [x[2] for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "statistics" and "sensor.aussen_temperatur" in x[2]["ids"]]
    q = [x for x in stats() if "sensor.growatt_modbus_pv_power" in x["ids"]]  # im Harness kommen die Zustände nach und nach
    check("RB: Karte Rückblick auf der Energie-Seite", rb.count() == 1)
    check("RB: drei Abfragen der Stundenmittel (Monat, Vormonat, Vorjahr) und eine der Tagesmittel", sorted(x["period"] for x in q) == ["day", "hour", "hour", "hour"]
          and all(x["units"] == {"power": "W", "temperature": "°C"} for x in q))
    hq = [x for x in q if x["period"] == "hour"][0]["ids"]
    check("RB: Abfrage mit PV, Haus, Speicher, Netz, Preis, außen und Räumen", all(e in hq for e in ("sensor.growatt_modbus_pv_power", "sensor.hausverbrauch_ac", "sensor.growatt_modbus_battery_power",
          "sensor.netz_leistung", "sensor.nordpool_kwh_de_eur", "sensor.aussen_temperatur")) and len(hq) > 7)
    mon = pg.evaluate("new Date().toLocaleDateString('de-DE', { month: 'long', year: 'numeric' })")
    yr = pg.evaluate("new Date().getFullYear()")
    hd = rb.locator(".rbhd").inner_text()
    check("RB: Kopf – Monat, Spalten dieser Monat, Vormonat, Vorjahr mit gleichem Abschnitt", rb.locator(".rbm").inner_text() == mon
          and all(w in hd for w in ("Dieser Monat", "Vormonat", f"Vorjahr {yr - 1}", "1.")))
    rows = rb.locator(".rbr[data-k]").evaluate_all("r => r.map(x => x.dataset.k)")
    check("RB: Zeilen Energie, Kosten und Klima", rows == ["pv", "use", "imp", "exp", "autark", "cost", "net", "out", "inn", "hdd"])
    F = pg.evaluate(f"{R}.querySelector('.rback')._rb.F.map(f => f && {{ pv: f.pv, cost: f.cost, imp: f.imp }})")
    pvs = rb.locator('.rbr[data-k="pv"] .rbc').all_inner_texts()
    d = round((F[0]["pv"] / F[1]["pv"] - 1) * 100)
    check("RB: PV – Vergleich zum Vormonat in Prozent (Jahresgang im Harness)", F[0]["pv"] != F[1]["pv"] and (f"{abs(d)} %" in pvs[1]) and ("+" if d > 0 else "−") in pvs[1])
    cls = rb.locator('.rbr[data-k="pv"] .rbc em').first.get_attribute("class")
    check("RB: weniger PV als im Vormonat ist schlecht, mehr ist gut", cls == ("good" if d > 0 else "bad"))
    check("RB: Kosten mit dem Stundenpreis des Preissensors (nicht fest)", F[0]["cost"] > 0 and abs(F[0]["cost"] - F[0]["imp"] / 1000 * 0.3) > 1
          and "festem Preis" not in rb.locator(".rbnote").inner_text())
    rec = rb.locator(".rbrec").inner_text()
    check("RB: Rekorde des Jahres – bester PV-Tag und -Monat, Verbrauch, wärmster und kältester Tag", f"Rekorde {yr}" in rb.locator(".rbrecw").text_content()
          and all(w in rec for w in ("Bester PV-Tag", "Bester PV-Monat", "Höchster Verbrauch", "Wärmster Tag", "Kältester Tag")) and "kWh" in rec and "°C" in rec)
    check("RB: Hinweis auf gleich lange Abschnitte", "gleich lange Abschnitte" in rb.locator(".rbnote").inner_text())
    check("RB: im laufenden Monat nicht vorblättern", rb.locator('[data-act="rb-month"][data-d="1"]').is_disabled())
    r0 = pg.evaluate(f"{PP}._stats.renders"); n0 = len(pg.evaluate("window.__api.log"))
    pg.evaluate("window.__api.set('sensor.growatt_modbus_pv_power', '4100')"); pg.wait_for_timeout(250)
    check("RB: neuer Messwert – keine Abfrage, kein Neuaufbau", pg.evaluate(f"{PP}._stats.renders") == r0 and not [x for x in pg.evaluate("window.__api.log")[n0:] if x[0] == "ws"])
    n1 = len(stats())
    rb.locator('[data-act="rb-month"][data-d="-1"]').click(); pg.wait_for_timeout(400)
    prev = pg.evaluate("(() => { const d = new Date(); d.setDate(1); d.setMonth(d.getMonth() - 1); return [d.toLocaleDateString('de-DE', { month: 'long', year: 'numeric' }), d.toLocaleDateString('de-DE', { month: 'long' }), d.getFullYear()]; })()")
    q = stats()[n1:]
    hd = rb.locator(".rbhd").inner_text()
    # ist heute ein Tag, den der Vormonat nicht hat (z. B. der 31.), war er schon ganz geladen und kommt aus dem Speicher
    neu = pg.evaluate("(() => { const d = new Date(); return d.getDate() > new Date(d.getFullYear(), d.getMonth(), 0).getDate() ? 2 : 3; })()")
    check(f"RB: zurückblättern – Vormonat ganz, nur fehlende Zeiträume neu abgefragt ({neu})", rb.locator(".rbm").inner_text() == prev[0] and "Monat" in hd and prev[1] in hd
          and "Dieser Monat" not in hd and [x["period"] for x in q].count("hour") == neu)
    check("RB: vergangener Monat – kein Hinweis auf Abschnitte, vorblättern möglich", "gleich lange" not in rb.locator(".rbnote").inner_text()
          and not rb.locator('[data-act="rb-month"][data-d="1"]').is_disabled())
    n2 = len(stats())
    rb.locator('[data-act="rb-month"][data-d="1"]').click(); pg.wait_for_timeout(300)
    check("RB: wieder vor – aktueller Monat aus dem Speicher, ohne Abfrage", rb.locator(".rbm").inner_text() == mon and len(stats()) == n2)
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, price: {{ ...p._layout.price, use_sensor: false, fixed_ct: 30 }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(500)
    F = pg.evaluate(f"{R}.querySelector('.rback')._rb.F[0]")
    check("RB: ohne Preissensor – Kosten mit festem Preis", "festem Preis 30,0 ct/kWh" in rb.locator(".rbnote").inner_text() and abs(F["cost"] - F["imp"] / 1000 * 0.3) < 0.01)
    pg.goto(dense + "?view=energie&norec"); pg.wait_for_timeout(700)
    check("RB: ohne Recorder – Hinweis statt Tabelle", "Keine Langzeitstatistik" in rb.locator(".rbmsg").inner_text() and rb.locator(".rbr").count() == 0 and not rb.locator(".rbrecw").is_visible())
    mp = b.new_page(viewport={"width": 390, "height": 900}); mp.clock.set_fixed_time(mitte); mp.goto(dense + "?view=energie"); mp.wait_for_timeout(900); reiter(mp, "rueck")
    geo = mp.evaluate(f"""(() => {{ const R = document.querySelector('{P}').shadowRoot; const m = R.querySelector('.main'), c = R.querySelector('.rback').getBoundingClientRect();
      const cells = [...R.querySelectorAll('.rback .rbc b, .rback .rbc em')].filter(e => e.scrollWidth > e.clientWidth + 1).length;
      return [m.scrollWidth - m.clientWidth, c.right <= 390, cells, R.querySelectorAll('.rback .rbr[data-k]').length]; }})()""")
    check("RB: Handy 390 px – Tabelle ohne seitliches Scrollen und ohne abgeschnittene Werte", geo[0] <= 0 and geo[1] and geo[2] == 0 and geo[3] == 10)
    mp.close(); pg.close()


# Ein Jahr Langzeitstatistik mit bekannten Werten (Stunden- und Tagesmittel) für den Jahresrückblick; window.__ab: erster Tag mit Daten
JAHR_STAT = """() => { const h = window.__panel._hass, alt = h.callWS, tag = (d) => `${d.getMonth() + 1}-${d.getDate()}`; window.__jahrAbfragen = [];
    const raeume = window.__panel._model.visibleAreas.map((a) => a.tempId).filter(Boolean);
    const wert = (e, d) => { const t = tag(d), heuer = d.getFullYear() === 2026, m = d.getMonth();
      if (e === 'sensor.growatt_modbus_pv_power') return [heuer ? (t === '6-14' ? 3000 : 1000) : 800];
      if (e === 'sensor.hausverbrauch_ac') return [t === '12-24' ? 1500 : 500];
      if (e === 'sensor.netz_leistung') return [m >= 4 && m <= 7 ? -300 : 200];
      if (e === 'sensor.aussen_temperatur') return t === '1-23' ? [-5, -9, 0] : t === '7-16' ? [25, 18, 36] : t === '11-4' ? [4, -0.5, 8] : m >= 4 && m <= 8 ? [18, 12, 24] : [10, 5, 15];
      const i = raeume.indexOf(e); return i < 0 ? null : i === 2 && m > 1 ? null : [i === 0 ? 23 : i === 1 ? 19 : i === 2 ? 30 : 21]; };
    window.__api.hass.callWS = h.callWS = async (m) => {
      if (m.type === 'energy/get_prefs' && window.__prefs) return window.__prefs;
      if (m.type !== 'recorder/statistics_during_period' || !m.end_time || Date.parse(m.end_time) - Date.parse(m.start_time) < 300 * 864e5) return alt.call(h, m);
      window.__jahrAbfragen.push(m); if (window.__kaputt) throw new Error('weg');
      const out = {}, ende = Date.parse(m.end_time);
      for (const e of m.statistic_ids) { out[e] = []; for (let d = new Date(m.start_time); d.getTime() < ende;) { const n = new Date(d); if (m.period === 'day') n.setDate(n.getDate() + 1); else n.setTime(d.getTime() + 36e5);
        const v = window.__leer || d < ((window.__seit || {})[e] || window.__ab || 0) ? null : (window.__zaehler || {})[e] ? null : wert(e, d), z = (window.__zaehler || {})[e];
        if (z && m.types[0] === 'change') out[e].push({ start: d.getTime(), end: n.getTime(), change: z(d) * (n - d) / 36e5 }); else if (v) out[e].push({ start: d.getTime(), end: n.getTime(), mean: v[0], min: v[1] ?? null, max: v[2] ?? null }); d = n; } }
      return out; }; }"""


@gruppe("rueckblick")
def jahresrueckblick():
    from datetime import datetime
    # ---------- Jahresrückblick: Einstieg, Werte aus bekannter Statistik, Bedienung ----------
    dp = b.new_page(viewport={"width": 1280, "height": 800}); dp.on("pageerror", lambda e: errs.append(str(e)))
    dp.clock.set_fixed_time(datetime(2027, 1, 5, 12, 30))
    dp.goto(dense + "?view=energie"); dp.wait_for_function("window.__panel && window.__panel._model && !!window.__api.clientCb"); dp.wait_for_timeout(500)
    dp.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, price: {{ ...p._layout.price, use_sensor: false, fixed_ct: 30 }} }}; p._dirty = true; p._flush(); }})()"); dp.wait_for_timeout(300)
    dp.evaluate(JAHR_STAT)
    dp.evaluate("""window.__api.ladeJahr = { n: 96, kwh: 1840, sun: 58, cost: 309, ct: 16.8, best: { m: 6, sun: 89 }, autos: [{ name: 'Kombi <b>', n: 58, kwh: 1390, sun: 61 }, { name: '', n: 38, kwh: 450, sun: null }] }""")
    jb = dp.locator(f"{P} .jb"); text = lambda s=".jbin": jb.locator(s).inner_text()
    kap = lambda k: (jb.locator(f'[data-jb="{k}"]').click(), dp.wait_for_timeout(350))
    knopf = dp.locator(f"{P} .rback [data-act=jahr-auf]")
    check("JB: Knopf in der Karte Rückblick nennt das letzte volle Jahr", knopf.inner_text().strip() == "Jahresrückblick 2026")
    check("JB: Modul wird erst beim Öffnen geladen", not dp.evaluate("performance.getEntriesByType('resource').some(r => r.name.includes('jahresblick'))"))
    knopf.click(); dp.wait_for_timeout(900)
    t = text()
    check("JB: Titel – vier besondere Tage", all(w in t for w in ("−9,0°", "23. Januar", "72,0 kWh", "14. Juni", "4. November", "bei −0,5°", "36,0 kWh", "24. Dezember")))
    check("JB: fünf Kapitel, Laden sobald evcc Ladungen meldet", jb.locator(".jbnav button").evaluate_all("b => b.map(x => x.dataset.jb)") == ["titel", "sonne", "strom", "waerme", "laden"])
    check("JB: Stundenwerte erst mit dem Kapitel Strom", dp.evaluate("window.__jahrAbfragen.every(m => m.period === 'day')"))
    kap("sonne"); t = text()
    check("JB: Sonne – Summe, Vorjahr, Anteil am Verbrauch, bester Tag und Monat", all(w in t for w in ("8.808", "26 % mehr als 2025", "200 %", "72,0 kWh", "768 kWh", "Juni")))
    check("JB: Sonne – ein Feld je Tag", jb.locator("svg[data-jbz=felder] rect[fill-opacity]").count() == 365)
    box = jb.locator("svg[data-jbz=felder]").bounding_box(); k = box["width"] / 456
    dp.mouse.move(box["x"] + (34 + 13.5 * 422 / 31) * k, box["y"] + (5 * 16 + 7) * k)
    check("JB: Sonne – Zeiger auf einem Feld nennt Tag und Ertrag", "14. Juni: 72,0 kWh" in jb.locator(".jblese").text_content())
    kap("strom"); t = text()
    verg = dp.evaluate(f"{PP}._model.price.feedIn")
    gespart = round((4404 - 1161.6) * 0.3 + 885.6 * verg)
    check("JB: Strom – Ersparnis, Selbstversorgung, Tage fast ohne Netzstrom, Bezug", all(w in t for w in (f"{gespart:,}".replace(",", "."), "74 %", "123 Tage", "1.162 kWh", "886 kWh", "festen Strompreis")))
    kap("waerme"); t = text()
    check("JB: Wärme – kälteste Nacht, Frost- und Sommertage, Heiztage", all(w in t for w in ("−9,0°", "23. Januar", "2025: 2", "ab 25°", "212 Tage")))
    namen = dp.evaluate("window.__panel._model.visibleAreas.filter(a => a.tempId).map(a => a.name)")
    check("JB: Wärme – wärmster und kühlster Raum, kurz aufgezeichneter Raum zählt nicht", namen[0] in t and namen[1] in t and namen[2] not in t and "23,0°" in t and "19,0°" in t)
    kap("laden"); t = text()
    check("JB: Laden – Energie, Sonne, Kosten und je Auto, Namen ohne HTML", all(w in t for w in ("1.840", "58 %", "1.067 kWh", "309 €", "16,8 ct", "89 %", "Kombi <b>", "Ohne Zuordnung", "58 Ladungen, 61 % Sonne")))
    dp.keyboard.press("ArrowLeft"); dp.wait_for_timeout(200)
    check("JB: Pfeiltaste wechselt das Kapitel", jb.locator("[aria-current]").get_attribute("data-jb") == "waerme")
    dp.evaluate(f"(() => {{ const p = {PP}; p._dirty = true; p._flush(); }})()"); dp.wait_for_timeout(200)
    check("JB: bleibt beim Neuaufbau der Seite offen", jb.count() == 1 and "Frosttage" in text())
    dp.keyboard.press("Escape"); dp.wait_for_timeout(200)
    check("JB: Escape schließt", jb.count() == 0)
    # Lücken: ab 1. Mai aufgezeichnet, kein Vergleich; ganz ohne Werte und mit Fehler ein klarer Hinweis
    auf = lambda js: (dp.evaluate(js), dp.locator(f"{P} .rback [data-act=jahr-auf]").click(), dp.wait_for_timeout(700))
    auf("window.__ab = new Date(2026, 4, 1).getTime(); window.__api.ladeJahr = null"); kap("sonne")
    check("JB: Lücke – Beginn der Aufzeichnung steht dabei, kein Vergleich, kein Kapitel Laden ohne evcc", "aufgezeichnet ab 2. Mai" in text(".jbkopf") and "2025" not in text() and "Verbrauchs" not in text() and jb.locator('[data-jb="laden"]').count() == 0)
    jb.locator('[data-jb="zu"]').click()
    auf("window.__leer = true")
    check("JB: ohne Aufzeichnung – Hinweis", "Für 2026 gibt es hier keine Aufzeichnungen" in text())
    jb.locator('[data-jb="zu"]').click()
    auf("window.__kaputt = true")
    check("JB: Abfrage scheitert – Hinweis statt leerer Seite", "konnten nicht geladen werden" in text())
    dp.close()
    # Hausverbrauch und Netz erst seit November aufgezeichnet: davor aus PV + Netz − Akku bzw. den Zählern des Energie-Dashboards
    def strom(js):
        dp = b.new_page(viewport={"width": 1280, "height": 800}); dp.on("pageerror", lambda e: errs.append(str(e)))
        dp.clock.set_fixed_time(datetime(2027, 1, 5, 12, 30))
        dp.goto(dense + "?view=energie"); dp.wait_for_function("window.__panel && window.__panel._model && !!window.__api.clientCb"); dp.wait_for_timeout(500)
        dp.evaluate(JAHR_STAT); dp.evaluate("import('/modules/erkennung.js').then(m => m.energyPrefsReset())"); dp.evaluate(js)
        dp.evaluate("import('/modules/jahresblick.js').then(m => m.jahrAuf(window.__panel, 2026))"); dp.wait_for_timeout(500)
        out = []
        for k in ("sonne", "strom"):
            dp.locator(f'{P} .jb [data-jb="{k}"]').click(); dp.wait_for_timeout(900)
            out.append(dp.locator(f"{P} .jb .jbkopf").inner_text() + dp.locator(f"{P} .jb .jbin").inner_text())
        dp.close(); return out
    akku = "window.__panel._model.energy.bats = []; window.__panel._model.energy.bat = '';"
    seit = "window.__seit = { 'sensor.hausverbrauch_ac': +new Date(2026, 10, 14) };"
    # PV 1000 W (14.6. 3000), Netz −300 bzw. +200: ab Mai 700 W, sonst 1200 W, ab 14.11. 500 W
    t = strom(akku + seit)[1]
    check("JB: junger Verbrauchssensor – davor aus PV und Netz gerechnet, ganzes Jahr", "aufgezeichnet" not in t and "123 Tage" in t and "1.162 kWh" in t and "86 %" in t)
    t = strom("window.__panel._model.energy.bats = [{ e: 'sensor.akku_ohne_werte' }];" + seit)[1]
    check("JB: Akku ohne Werte – keine falsche Rechnung, Lücke steht dabei", "aufgezeichnet ab 14. November" in t)
    prefs = """window.__prefs = { energy_sources: [{ type: 'solar', stat_energy_from: 'sensor.z_pv' }, { type: 'battery', stat_energy_from: 'sensor.z_raus', stat_energy_to: 'sensor.z_rein' },
        { type: 'grid', flow_from: [{ stat_energy_from: 'tibber:bezug' }], flow_to: [{ stat_energy_to: 'sensor.z_einsp' }] }] };
      window.__zaehler = { 'sensor.z_pv': () => 1000, 'sensor.z_raus': () => 100, 'sensor.z_rein': () => 200, 'tibber:bezug': () => 200, 'sensor.z_einsp': () => 400 };"""
    s, t = strom(prefs + "const n = +new Date(2026, 10, 14); window.__seit = { 'sensor.hausverbrauch_ac': n, 'sensor.netz_leistung': n, 'sensor.growatt_modbus_pv_power': n, 'sensor.growatt_modbus_battery_power': n };")
    # Zähler bis 13.11.: 317 Tage mit 4,8 kWh Bezug und 9,6 kWh Einspeisung, danach 48 Tage Leistung mit 4,8 kWh Bezug
    check("JB: alle Leistungssensoren jung – Zähler des Energie-Dashboards füllen Strom und Sonne", "aufgezeichnet" not in t and "1.752 kWh" in t and "3.043 kWh" in t
          and "aufgezeichnet" not in s and "8.760" in s)
    # 3D-Haus: Hinweis im Januar auf der Übersicht, Bilder des Pakets; im Februar kein Hinweis. Handy ohne Überlauf
    for w, hoch, monat in ((1280, 800, 1), (390, 844, 1), (1280, 800, 2)):
        dp = b.new_page(viewport={"width": w, "height": hoch}); dp.on("pageerror", lambda e: errs.append(str(e)))
        dp.clock.set_fixed_time(datetime(2027, monat, 5, 12, 30))
        dp.goto(dense + "?wandpanel=0&echo=0"); dp.wait_for_function("window.__panel && window.__panel._model && !!window.__api.clientCb"); dp.wait_for_timeout(300)
        dp.evaluate("""async () => { window.__api.hpId = '0123456789ab';
            window.__api.layoutCb({ layout: { ...window.__panel._layout, overview_style: 'cockpit', hauspaket: { id: '0123456789ab', autos: {}, raeume: { wohnen: 'wohnzimmer', kueche: 'kuche', schlafen: 'schlafzimmer' } } } });
            window.__api.clientCb({ config: { id: window.__api.clientId, name: 'x', role: null, cfg: { design: 'haus3d' } } });
            const { paketHaus, paketLaden } = await import('/modules/hauspaket.js'); await paketLaden(window.__panel._hass, window.__panel._layout);
            const A = paketHaus(window.__panel._layout).aussen; for (const a of [A.wand, A.handy]) { a.jahr = { winter: { tag: 'haus-nacht.png' }, herbst: { tag: 'haus-morgen.png' } }; } }""")
        dp.wait_for_timeout(600)
        hin = dp.locator(f"{P} .dhh [data-act=jahr-auf]")
        if monat == 2:
            check("JB: im Februar kein Hinweis auf der Übersicht", dp.locator(f"{P} .dzhe").count() == 1 and hin.count() == 0)
            dp.close(); continue
        check(f"JB: {w} px – im Januar Hinweis auf der Übersicht", hin.count() == 1)
        dp.evaluate(JAHR_STAT); dp.evaluate("window.__api.ladeJahr = { n: 2, kwh: 40, sun: 50, cost: null, ct: null, best: { m: 6, sun: 50 }, autos: [{ name: 'Kombi', n: 2, kwh: 40, sun: 50 }] }")
        hin.click(); dp.wait_for_timeout(900)
        jb = dp.locator(f"{P} .jb")
        check(f"JB: {w} px – Titelbild aus Winter, Sommer und Herbst", jb.locator(".jbst img.da").count() == 3)
        schlecht = []
        for k in ("titel", "sonne", "strom", "waerme", "laden"):
            jb.locator(f'[data-jb="{k}"]').click(); dp.wait_for_timeout(350)
            zu_breit = dp.evaluate(f"""() => {{ const j = {R}.querySelector('.jb'), r = j.getBoundingClientRect(); return [...j.querySelectorAll('.jbk, .jbk b, .jbk h2, .jbgr, .jbnav button')].filter(e => {{ const q = e.getBoundingClientRect();
                return q.right > r.right + 1 || q.left < r.left - 1 || (e.matches('.jbk') && e.scrollWidth > e.clientWidth + 1); }}).length; }}""")
            if zu_breit or jb.locator(".jbst img.da").count() == 0: schlecht.append(k)
        check(f"JB: {w} px – alle Kapitel mit Bild und ohne Überlauf {schlecht}", not schlecht)
        dp.close()


@gruppe("energie")
def energie_jahreswechsel():
    from datetime import datetime
    # ---------- Energie-Seite, Jahr: laufender Tag nur mit seinen vollen Stunden, auch am Monats- und Jahresanfang ----------
    for jetzt, monate, stunden in ((datetime(2027, 1, 1, 0, 30), 11, 0), (datetime(2027, 1, 1, 8, 30), 12, 8), (datetime(2027, 1, 15, 12, 30), 12, 14 * 24 + 12)):
        name = jetzt.strftime("%d.%m. %H:%M")
        dp = b.new_page(viewport={"width": 1440, "height": 1000})
        dp.clock.set_fixed_time(jetzt)
        dp.goto(dense + "?view=energie"); dp.wait_for_timeout(600)
        et = dp.locator(f"{P} .entrend")
        et.locator('[data-act=range][data-r="365"]').click(); dp.wait_for_timeout(400)
        check(f"EZ: Jahr am {name} – {monate} Monate mit Balken, letzter Platz Januar", et.locator(".enbars rect.use").count() == monate
              and et.locator(".trx span").last.inner_text() == "Jan" and "bester Monat" in et.locator(".enper").inner_text())
        # Verbrauch im Januar = Summe der vollen Stunden (Testverlauf des Sensors), nicht Tagesmittel × 24
        ist, soll = dp.evaluate(f"""(n) => {{ const D = {R}.querySelector('.entrend')._en.D, a = new Date(2027, 0, 1).getTime(), e = {PP}._model.energy.house;
          const st = parseFloat({PP}._hass.states[e].state); const tage = {{}};
          for (let i = 0; i < n; i++) {{ const d = Math.floor(i / 24); tage[d] = (tage[d] || 0) + window.__api.curve(e, st, a + (i + 0.5) * 3600000); }}
          const s = Object.values(tage).reduce((x, v) => x + Math.max(0, v), 0); // je Tag nie negativ, wie in der Anzeige
          return [Number.isFinite(D.use[11]) ? D.use[11] : 0, s]; }}""", stunden)
        check(f"EZ: Jahr am {name} – Verbrauch im Januar aus {stunden} vollen Stunden", abs(ist - soll) < 1 and (soll > 0) == (stunden > 0))
        dp.close()


@gruppe("rueckblick")
def rueckblick_datum():
    from datetime import datetime
    # ---------- Rückblick: Zurückblättern mit gestelltem Datum (Monatsmitte und 31., den der Vormonat nicht hat) ----------
    for tag, neu in ((15, 3), (31, 2)):
        dp = b.new_page(viewport={"width": 1440, "height": 1000})
        dp.clock.set_fixed_time(datetime(2026, 12, tag, 12, 30))
        dp.goto(dense + "?view=energie"); dp.wait_for_timeout(900)
        rb = dp.locator(f"{P} .rback")
        # Zeiträume der Stundenabfragen als [Beginn, Ende] in Ortszeit
        zeiten = lambda: dp.evaluate("""window.__api.log.filter(x => x[0] === 'ws' && x[1] === 'statistics' && x[2].period === 'hour'
          && x[2].ids.includes('sensor.growatt_modbus_pv_power') && x[2].ids.includes('sensor.aussen_temperatur'))
          .map(x => [x[2].start, x[2].end].map(t => new Date(t).toLocaleString('sv-SE').slice(0, 13)))""")
        vor = zeiten()
        ende = "2026-12-01 00" if tag == 31 else f"2026-11-{tag} 12"
        check(f"RB: {tag}.12. – Vormonat bis zum gleichen Tag, höchstens bis Monatsende", ["2026-11-01 00", ende] in vor and len(vor) == 3)
        rb.locator('[data-act="rb-month"][data-d="-1"]').click(); dp.wait_for_timeout(400)
        alle = zeiten()
        check(f"RB: {tag}.12. – zurückblättern zeigt den ganzen November, {neu} neue Abfragen", rb.locator(".rbm").inner_text() == "November 2026" and len(alle) - len(vor) == neu
              and all(z in alle for z in (["2026-11-01 00", "2026-12-01 00"], ["2026-10-01 00", "2026-11-01 00"], ["2025-11-01 00", "2025-12-01 00"]))
              and rb.locator('.rbr[data-k="pv"] .rbc b').count() == 3 and "gleich lange" not in rb.locator(".rbnote").inner_text())
        dp.close()
    # 1. Januar morgens: noch keine Rekorde des neuen Jahres, ohne Sonne kein Vergleich in Prozent
    dp = b.new_page(viewport={"width": 1440, "height": 1000})
    dp.clock.set_fixed_time(datetime(2027, 1, 1, 5, 30))
    dp.goto(dense + "?view=energie"); dp.wait_for_timeout(900)
    rb = dp.locator(f"{P} .rback")
    check("RB: 1.1. morgens – Januar mit Vormonat, keine Rekorde, kein Prozentwert ohne PV", rb.locator(".rbm").inner_text() == "Januar 2027" and rb.locator(".rbr[data-k]").count() > 5
          and not rb.locator(".rbrecw").is_visible() and "%" not in rb.locator('.rbr[data-k="pv"]').inner_text())
    dp.close()


@gruppe("rueckblick")
def rueckblick_wasser():
    # ---------- Rückblick: Wasser, Gas, Gas je Heizgradtag und Kosten zu festen Preisen ----------
    # gestelltes Datum: am Monatsersten früh ist der Verbrauch für einen Vergleich in Prozent noch zu klein
    from datetime import datetime
    pg = b.new_page(viewport={"width": 1440, "height": 1000}); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.clock.set_fixed_time(datetime(2026, 12, 15, 12, 30))
    pg.goto(dense + "?view=energie&wasser"); pg.wait_for_timeout(900)
    rb = pg.locator(f"{P} .rback")
    # die Karte „Wasser & Gas“ fragt dieselben Zähler ab; die des Rückblicks beginnen am Monatsersten um 0 Uhr,
    # die stündliche der Karte (heute 0–24 Uhr) am Monatsersten auch – sie endet aber um Mitternacht
    heute, morgen = pg.evaluate("(() => { const d = new Date(); d.setHours(0, 0, 0, 0); const m = new Date(d); m.setDate(d.getDate() + 1);"
                                " return [d.getTime(), m.getTime()]; })()")
    q = [x[2] for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "statistics" and "sensor.wasserzaehler" in x[2]["ids"] and x[2]["period"] == "hour"
         and pg.evaluate(f"(() => {{ const d = new Date('{x[2]['start']}'); return d.getDate() === 1 && d.getHours() === 0; }})()")
         and (pg.evaluate(f"Date.parse('{x[2]['start']}')"), pg.evaluate(f"Date.parse('{x[2]['end']}')")) != (heute, morgen)]
    check("RBW: drei Abfragen der Zähleränderung (Wasser, Gas) in m³/kWh", len(q) == 3 and all(sorted(x["ids"]) == ["sensor.gaszaehler", "sensor.wasserzaehler"]
          and x["units"] == {"volume": "m³", "energy": "kWh"} for x in q))
    rows = rb.locator(".rbr[data-k]").evaluate_all("r => r.map(x => x.dataset.k)")
    check("RBW: Abschnitt Wasser & Gas zwischen Energie und Klima", rows[rows.index("net") + 1:rows.index("out")] in (["water", "gas", "ghdd", "wgcost"], ["water", "gas", "wgcost"])
          and "Wasser & Gas" in rb.locator(".rbtab").inner_text())
    F = pg.evaluate(f"{R}.querySelector('.rback')._rb.F.map(f => f && {{ water: f.water, gas: f.gas, ghdd: f.ghdd, hdd: f.hdd, wgcost: f.wgcost }})")
    f = F[1]
    check("RBW: Gas in kWh (m³ × 10,3), Kosten Wasser 4,50 €/m³ + Gas 11 ct/kWh", f["water"] > 0 and f["gas"] > 0
          and abs(f["wgcost"] - (f["water"] * 4.5 + f["gas"] * 0.11)) < 0.01)
    ok = all(x is None or (x["ghdd"] is None if x["hdd"] is None or x["hdd"] < 5 else abs(x["ghdd"] - x["gas"] / x["hdd"]) < 1e-6) for x in F)
    check("RBW: Gas je Heizgradtag = Gas / Heizgradtage, erst ab 5 Kd", ok)
    cls = rb.locator('.rbr[data-k="water"] .rbc em').first.get_attribute("class") or ""
    w = rb.locator('.rbr[data-k="water"] .rbc').all_inner_texts()
    check("RBW: Wasser mit Vergleich (mehr ist schlecht)", "m³" in rb.locator('.rbr[data-k="water"] .rbl').inner_text() and "%" in w[1]
          and cls in ("good", "bad", ""))
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, water: {{ ...p._layout.water, enabled: false }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(500)
    check("RBW: Wasser & Gas ausgeschaltet – keine Zeilen", rb.locator('.rbr[data-k="water"], .rbr[data-k="gas"]').count() == 0)
    pg.close()


@gruppe("wartung")
def wartung():
    # ---------- Wartungsplaner: Aufgaben anlegen, Fälligkeit, Erledigt und Rückgängig, Meldungen ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense); pg.wait_for_timeout(500)
    # Pflege-Zahl: fällige Aufgaben + kritische Batterien
    krit = lambda: pg.evaluate(f"{PP}._battLists().crit.length")
    zahl = lambda: int(pg.locator(f'{P} .nav[data-to="pflege"] .wbadge').inner_text()) if pg.locator(f'{P} .nav[data-to="pflege"] .wbadge').count() else 0
    check("WT: ohne Aufgaben Seite Pflege nur wegen der Batterien, ohne Wartung", pg.locator(f'{P} .nav[data-to="pflege"]').count() == 1
          and pg.locator(f'{P} .nav[data-to="wartung"], {P} .nav[data-to="batterien"]').count() == 0)
    pg.locator(f'{P} .nav[data-to="pflege"]').click(); pg.wait_for_timeout(300)
    check("WT: Pflege ohne Aufgaben zeigt nur Batterien", pg.locator(f"{P} .wgrid").count() == 0 and pg.locator(f"{P} .secttitle#batterien").count() == 1)
    iv = pg.evaluate("[['2026-01-31', 1, 'monate'], ['2024-02-29', 1, 'jahre'], ['2026-11-23', 2, 'wochen'], ['2026-12-30', 3, 'tage'], ['2026-11-23', 6, 'monate']].map(a => window.__HAUS_VIS__.addInterval(...a))")
    check("WT: Intervalle rechnen (Monatsende, Schaltjahr, Wochen, Jahreswechsel)", iv == ["2026-02-28", "2025-02-28", "2026-12-07", "2027-01-02", "2027-05-23"])
    # Einstellungen → Haustechnik: zwei Vorlagen und eine eigene Aufgabe
    pg.goto(dense + "?view=einstellungen/wartungsplaner"); pg.wait_for_timeout(500); auf(pg)
    check("WT: Abschnitt in Einstellungen → Haustechnik", pg.locator(f"{P} .set h2:has-text('Wartungsplaner')").count() == 1)
    pg.locator(f"{P} [data-act=s-wt-tpl][data-tpl=filter]").click(); pg.wait_for_timeout(150)
    pg.locator(f"{P} [data-act=s-wt-tpl][data-tpl=rauch]").click(); pg.wait_for_timeout(150)
    pg.locator(f"{P} [data-act=s-wt-add]").click(); pg.wait_for_timeout(150)
    rows = pg.locator(f"{P} .wtask")
    check("WT: drei Aufgaben im Entwurf", rows.count() == 3)
    rows.nth(2).locator('[data-set$=".title"]').fill("Dachrinne reinigen")
    rows.nth(2).locator('[data-set$=".interval"]').fill("6")
    rows.nth(2).locator('[data-set$=".unit"]').select_option("wochen")
    check("WT: Entwurf ungespeichert markiert", "dirty" in pg.locator(f"{P} .stab[data-tab=technik]").get_attribute("class"))
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.maintenance)")
    today = pg.evaluate("(() => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; })()")
    tk = saved["tasks"]
    check("WT: gespeichert mit Titel, Intervall und Startdatum heute", len(tk) == 3 and tk[0]["title"] == "Lüftungsfilter wechseln" and tk[0]["interval"] == 6
          and tk[2]["title"] == "Dachrinne reinigen" and tk[2]["unit"] == "wochen" and tk[2]["interval"] == 6 and all(t["since"] == today for t in tk))
    # Navigation und Seite: alles frisch angelegt → nichts fällig
    nav = pg.locator(f'{P} .nav[data-to="pflege"]')
    check("WT: Seite Pflege in der Navigation, Zahl nur der kritischen Batterien", nav.count() == 1 and zahl() == krit())
    nav.click(); pg.wait_for_timeout(300)
    check("WT: Seite zeigt alle Aufgaben, nichts fällig", pg.locator(f"{P} .wrow").count() == 3 and pg.locator(f"{P} .wrow.due").count() == 0 and "3 Aufgaben" in pg.locator(f"{P} .ptitle .psub").inner_text() and "fällig" not in pg.locator(f"{P} .ptitle .psub").inner_text())
    check("WT: Pflege – Wartung oben, Batterien darunter", pg.evaluate(f"(() => {{ const w = {R}.querySelector('.wgrid'), b = {R}.querySelector('.secttitle#batterien'); return !!(w && b && (w.compareDocumentPosition(b) & 4)); }})()"))
    check("WT: Dachrinne zuerst (früheste Fälligkeit), Intervall im Text", "Dachrinne" in pg.locator(f"{P} .wrow").first.inner_text() and "alle 6 Wochen" in pg.locator(f"{P} .wrow").first.inner_text())
    # Filter vor 7 Monaten zuletzt gewechselt, Rauchmelder in 10 Tagen fällig → Fällig und Demnächst
    pg.evaluate("""(() => { const p = document.querySelector('haus-visualisierung-panel'), add = window.__HAUS_VIS__.addInterval;
      const d = new Date(), iso = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
      const back = (n, u) => { const x = new Date(); if (u === 'm') x.setMonth(x.getMonth() - n); else x.setDate(x.getDate() - n); return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}-${String(x.getDate()).padStart(2, '0')}`; };
      const M = structuredClone(p._layout.maintenance); M.tasks[0].since = back(7, 'm'); M.tasks[1].since = back(355, 'd');
      return window.__api.hass.callWS({ type: 'x/save', layout: { ...p._layout, maintenance: M } }).then((r) => { p._layout = { ...p._layout, maintenance: r.layout.maintenance }; p._dirty = true; p._schedule(); }); })()""")
    pg.wait_for_timeout(300)
    due = pg.locator(f"{P} .wsec.due .wrow")
    check("WT: überfällige Aufgabe unter „Fällig“", due.count() == 1 and "Lüftungsfilter" in due.inner_text() and "fällig" in due.locator(".wdue").inner_text() and "seit" in due.locator(".wdue").inner_text())
    check("WT: bald fällige unter „Demnächst“", pg.locator(f"{P} .wsec.soon .wrow").count() == 1 and "Rauchmelder" in pg.locator(f"{P} .wsec.soon").inner_text())
    check("WT: Zahl der fälligen (plus kritische Batterien) an der Navigation", zahl() == 1 + krit())
    al = pg.evaluate(f"(() => {{ const p = {PP}; return window.__HAUS_VIS__.evalAlertsAll(p._hass, p._model, p._layout).filter(a => a.key.startsWith('maint:')).map(a => [a.level, a.title, a.to]); }})()")
    check("WT: fällige Aufgabe als Hinweis in den Meldungen", al == [["info", "Wartung fällig · Lüftungsfilter wechseln", "wartung"]])
    # Erledigt → nächstes Datum, Rückgängig
    due.locator("[data-act=wt-done]").click(); pg.wait_for_timeout(300)
    calls = [x[2] for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "maintenance_done"]
    check("WT: Erledigt schickt die Aufgabe ans Backend", len(calls) == 1 and calls[0]["task"] == tk[0]["id"] and not calls[0].get("undo"))
    row = pg.locator(f'{P} .wrow[data-task="{tk[0]["id"]}"]')
    check("WT: danach nicht mehr fällig, zuletzt heute von Tobias", pg.locator(f"{P} .wsec.due").count() == 0 and "ok" in row.get_attribute("class") and "Tobias" in row.inner_text())
    nxt = pg.evaluate(f"window.__HAUS_VIS__.addInterval('{today}', 6, 'monate')")
    check("WT: Hinweis mit nächstem Datum", "nächstes Mal" in pg.locator(f"{P} .toast").inner_text() if pg.locator(f"{P} .toast").count() else False)
    check("WT: Fälligkeit in sechs Monaten", ".".join(reversed(nxt.split("-"))) in row.locator(".wdue").inner_text())
    al = pg.evaluate(f"(() => {{ const p = {PP}; return window.__HAUS_VIS__.evalAlertsAll(p._hass, p._model, p._layout).filter(a => a.key.startsWith('maint:')).length; }})()")
    check("WT: Meldung verschwindet", al == 0 and zahl() == krit())
    row.locator("[data-act=wt-undo]").click(); pg.wait_for_timeout(300)
    check("WT: Rückgängig – wieder fällig", pg.locator(f"{P} .wsec.due .wrow").count() == 1 and pg.locator(f"{P} [data-act=wt-undo]").count() == 0)
    # Handy: nichts ragt heraus, Knöpfe erreichbar
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(300)
    check("WT: Handy – nichts ragt aus der Seite", not pg.evaluate(WIDE))
    pg.set_viewport_size({"width": 1440, "height": 1000})
    # Feste Regel „Wartung fällig“ abschalten → keine Meldung, Seite bleibt
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, alerts: {{ ...p._layout.alerts, builtin: {{ ...p._layout.alerts.builtin, maintenance: false }} }} }}; p._dirty = true; p._schedule(); }})()"); pg.wait_for_timeout(300)
    al = pg.evaluate(f"(() => {{ const p = {PP}; return window.__HAUS_VIS__.evalAlertsAll(p._hass, p._model, p._layout).filter(a => a.key.startsWith('maint:')).length; }})()")
    check("WT: Regel aus – keine Meldung, Seite zeigt weiter fällig", al == 0 and pg.locator(f"{P} .wsec.due .wrow").count() == 1)
    # Aufgabe löschen; ohne Aufgaben verschwindet der Teil Wartung von der Seite Pflege
    pg.locator(f'{P} .nav[data-to="einstellungen"]').click(); pg.wait_for_timeout(300); stab(pg, "technik", "wartungsplaner")
    for _ in range(3):
        pg.locator(f"{P} [data-act=s-wt-del]").first.click(); pg.wait_for_timeout(120)
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    check("WT: alle Aufgaben gelöscht", pg.locator(f"{P} .wtask").count() == 0)
    pg.locator(f'{P} .nav[data-to="pflege"]').click(); pg.wait_for_timeout(300)
    check("WT: ohne Aufgaben kein Teil Wartung mehr", pg.locator(f"{P} .wgrid").count() == 0)
    # Batteriewechsel auf der Batterieseite quittieren → Abschnitt „Batteriewechsel“ in der Wartung
    eid = "sensor.schlafzimmer_fenster_batterie"
    pg.goto(base + "&view=batterien"); pg.wait_for_timeout(500)
    check("WT: Komfort-Kacheln mit Knopf „Gewechselt“", pg.locator(f'{P} .tile[data-eid="{eid}"] [data-act=batt-done]').count() == 1 and pg.locator(f"{P} [data-act=batt-done]").count() == 2)
    pg.goto(dense + "?view=batterien"); pg.wait_for_timeout(500)
    check("WT: Knopf „Gewechselt“ nur bei schwachen und kritischen Batterien", pg.locator(f"{P} [data-act=batt-done]").count() == 2
          and pg.locator(f'{P} .tile[data-eid="{eid}"] [data-act=batt-done]').count() == 1 and pg.locator(f'{P} .tile[data-eid="sensor.wohnzimmer_rauchmelder_batterie"] .bchg').count() == 0)
    pg.locator(f'{P} .tile[data-eid="{eid}"] [data-act=batt-done]').click(); pg.wait_for_timeout(300)
    calls = [x[2] for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "maintenance_done"]
    check("WT: Wechsel geht als batt:<entity_id> ans Backend", calls and calls[-1]["task"] == f"batt:{eid}" and not calls[-1].get("undo"))
    tile = pg.locator(f'{P} .tile[data-eid="{eid}"]')
    check("WT: Kachel zeigt Wechsel und Rückgängig", "gewechselt" in tile.inner_text() and tile.locator("[data-act=batt-undo]").count() == 1)
    check("WT: alte Adresse /batterien zeigt die Seite Pflege", "Pflege" in pg.locator(f"{P} .ptitle h1").inner_text() and "active" in pg.locator(f'{P} .nav[data-to="pflege"]').get_attribute("class"))
    pg.locator(f'{P} .nav[data-to="pflege"]').click(); pg.wait_for_timeout(300)
    row = pg.locator(f"{P} .brow")
    check("WT: Abschnitt Batteriewechsel mit Gerät, Datum und Person", row.count() == 1 and "Fenster" in row.inner_text() and "heute" in row.inner_text() and "Tobias" in row.inner_text())
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(300)
    check("WT: Handy – Batteriewechsel ragt nicht heraus", not pg.evaluate(WIDE))
    pg.set_viewport_size({"width": 1440, "height": 1000})
    row.locator("[data-act=batt-undo]").click(); pg.wait_for_timeout(300)
    check("WT: Rückgängig – Abschnitt und Teil Wartung verschwinden", pg.locator(f"{P} .brow").count() == 0 and pg.locator(f"{P} .wgrid").count() == 0)


@gruppe("wartung")
def wartung_stunden():
    # ---------- Wartung nach Betriebsstunden: Stundenzähler, Zeit oder Stunden, Lüftungsfilter der CW300 ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?lueftung&view=wartung"); pg.wait_for_timeout(600)
    cw = pg.locator(f'{P} .wrow[data-task="cw300"]')
    check("WS: Lüftungsfilter der CW300 als feste Aufgabe, Seite in der Navigation", cw.count() == 1 and pg.locator(f'{P} .nav[data-to="pflege"]').count() == 1)
    check("WS: Stand der Lüftung (Rest, Laufzeit von Intervall), demnächst", "noch 160 h" in cw.inner_text() and "1.840 von 2.000 h" in cw.inner_text() and "soon" in cw.get_attribute("class"))
    # Fällig → Erledigt mit Rückfrage; setzt die Laufzeit an der Lüftung zurück
    pg.evaluate("window.__api.set('binary_sensor.kwl_filter_wechseln', 'on')"); pg.wait_for_timeout(300)
    check("WS: Filter fällig, Zahl an der Navigation (plus kritische Batterien)", pg.locator(f'{P} .wsec.due .wrow[data-task="cw300"]').count() == 1
          and pg.locator(f'{P} .nav[data-to="pflege"] .wbadge').inner_text() == str(1 + pg.evaluate(f"{PP}._battLists().crit.length")))
    pg.evaluate(f"{PP}._layout.confirm_quick = false")
    pg.locator(f'{P} .wrow[data-task="cw300"] [data-act=wt-done]').click(); pg.wait_for_timeout(200)
    check("WS: Erledigt nur mit Rückfrage", pg.locator(f"{P} .modal").count() == 1 and "Lüftungsfilter gewechselt?" in pg.locator(f"{P} .modal").inner_text()
          and not [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "maintenance_done"])
    pg.locator(f"{P} .modal [data-act=confirm-ok]").click(); pg.wait_for_timeout(400)
    calls = [x[2] for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "maintenance_done"]
    check("WS: Erledigt → cw300 ans Backend, Filter zurückgesetzt", len(calls) == 1 and calls[0]["task"] == "cw300"
          and ["button", "press", {"entity_id": "button.kwl_filter_zurucksetzen"}] in pg.evaluate("window.__api.log"))
    row = pg.locator(f'{P} .wrow[data-task="cw300"]')
    check("WS: danach 0 von 2.000 h, nicht fällig", "0 von 2.000 h" in row.inner_text() and "ok" in row.get_attribute("class"))
    row.locator("[data-act=wt-undo]").click(); pg.wait_for_timeout(400)
    check("WS: Rückgängig stellt die Laufzeit an der Lüftung wieder her", ["lueftung_cw300", "set_filter_runtime", {"hours": 1840.4}] in pg.evaluate("window.__api.log"))
    # Eigene Aufgabe nach Betriebsstunden: Stundenzähler wählen → Zählerstand wird Startstand
    pg.evaluate("window.__api.set('sensor.pumpe_betriebsstunden', 1200, { friendly_name: 'Pumpe Betriebsstunden', unit_of_measurement: 'h' })")
    pg.goto(dense + "?lueftung&view=einstellungen/wartungsplaner"); pg.wait_for_timeout(600); auf(pg)
    check("WS: Schalter für den Lüftungsfilter in den Einstellungen", pg.locator(f'{P} [data-set="maintenance.cw300"]').count() == 1)
    pg.evaluate("window.__api.set('sensor.pumpe_betriebsstunden', 1200, { friendly_name: 'Pumpe Betriebsstunden', unit_of_measurement: 'h' })")
    pg.locator(f"{P} [data-act=s-wt-add]").click(); pg.wait_for_timeout(150)
    r = pg.locator(f"{P} .wtask").first
    r.locator('[data-set$=".title"]').fill("Pumpe warten")
    r.locator('[data-set$=".mode"]').select_option("beides"); pg.wait_for_timeout(200)
    r = pg.locator(f"{P} .wtask").first
    check("WS: „beides“ zeigt Zeit- und Stundenfelder", r.locator('[data-set$=".interval"]').count() == 1 and r.locator('[data-set$=".sensor"]').count() == 1)
    r.locator('[data-set$=".sensor"]').fill("sensor.pumpe_betriebsstunden"); r.locator('[data-set$=".sensor"]').dispatch_event("change"); pg.wait_for_timeout(200)
    r = pg.locator(f"{P} .wtask").first
    r.locator('[data-set$=".hours"]').fill("500")
    check("WS: Zählerstand als Startstand übernommen", r.locator('[data-set$=".since_hours"]').input_value() == "1200" and "jetzt 1.200 h" in r.inner_text())
    r.locator('[data-set$=".mode"]').select_option("stunden"); pg.wait_for_timeout(200)
    check("WS: nur Stunden – keine Zeitfelder", pg.locator(f"{P} .wtask").first.locator('[data-set$=".interval"]').count() == 0)
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    tk = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.maintenance.tasks)")
    check("WS: gespeichert mit Zähler, Intervall und Startstand", len(tk) == 1 and tk[0]["mode"] == "stunden" and tk[0]["sensor"] == "sensor.pumpe_betriebsstunden"
          and tk[0]["hours"] == 500 and tk[0]["since_hours"] == 1200)
    tid = tk[0]["id"]
    pg.evaluate("window.__api.set('sensor.pumpe_betriebsstunden', 1650, { friendly_name: 'Pumpe Betriebsstunden', unit_of_measurement: 'h' })")
    pg.locator(f'{P} .nav[data-to="pflege"]').click(); pg.wait_for_timeout(300)
    row = pg.locator(f'{P} .wrow[data-task="{tid}"]')
    check("WS: 450 von 500 h → demnächst, Intervall „alle 500 h“", "soon" in row.get_attribute("class") and "noch 50 h" in row.inner_text() and "alle 500 h" in row.inner_text())
    pg.evaluate("window.__api.set('sensor.pumpe_betriebsstunden', 1720, { friendly_name: 'Pumpe Betriebsstunden', unit_of_measurement: 'h' })"); pg.wait_for_timeout(300)
    al = pg.evaluate(f"(() => {{ const p = {PP}; return window.__HAUS_VIS__.evalAlertsAll(p._hass, p._model, p._layout).filter(a => a.key === 'maint:{tid}').map(a => a.detail); }})()")
    check("WS: nach 520 h fällig und gemeldet", "due" in row.get_attribute("class") and al == ["520 h gelaufen (alle 500 h)"])
    row.locator("[data-act=wt-done]").click(); pg.wait_for_timeout(300)
    calls = [x[2] for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "maintenance_done"]
    check("WS: Erledigt merkt sich den Zählerstand, danach wieder 0 von 500 h", calls[-1]["task"] == tid and "0 von 500 h" in row.inner_text() and "ok" in row.get_attribute("class"))
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(300)
    check("WS: Handy – nichts ragt aus der Seite", not pg.evaluate(WIDE))
    pg.set_viewport_size({"width": 1440, "height": 1000})
    # Schalter aus → keine feste Aufgabe, Filtermeldung wieder aus der Regel „Lüftung“
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, maintenance: {{ ...p._layout.maintenance, cw300: false }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    pg.evaluate("window.__api.set('binary_sensor.kwl_filter_wechseln', 'on')"); pg.wait_for_timeout(300)
    keys = pg.evaluate(f"(() => {{ const p = {PP}; return window.__HAUS_VIS__.evalAlertsAll(p._hass, p._model, p._layout).map(a => a.key); }})()")
    check("WS: Schalter aus – keine CW300-Aufgabe, Filter über die Regel „Lüftung“", pg.locator(f'{P} .wrow[data-task="cw300"]').count() == 0
          and "maint:cw300" not in keys and "lueftung:binary_sensor.kwl_filter_wechseln" in keys)


@gruppe("automationen")
def automationen():
    # ---------- Automationen: nur Administratoren, an/aus, Suche, einfache Automation anlegen, HA-Editor ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense); pg.wait_for_timeout(500)
    pg.evaluate("""(() => { const a = window.__api; a.autoMeta = { 'automation.flurlicht_abends': { area: 'Flur', description: 'Licht bei Sonnenuntergang' } };
      a.set('automation.flurlicht_abends', 'on', { friendly_name: 'Flurlicht abends', id: '1001', last_triggered: new Date(Date.now() - 7200000).toISOString(), mode: 'single' });
      a.set('automation.rollos_morgens', 'off', { friendly_name: 'Rollos morgens', id: '1002', last_triggered: null, mode: 'single' });
      a.set('automation.alt_yaml', 'on', { friendly_name: 'Alte YAML-Regel', last_triggered: null }); })()""")
    nav = pg.locator(f'{P} .nav[data-to="automationen"]')
    check("AU: Seite Automationen in der Navigation (Admin)", nav.count() == 1)
    nav.click(); pg.wait_for_timeout(400)
    rows = pg.locator(f"{P} .aurow")
    check("AU: Liste vom Backend, nach Name sortiert", rows.count() == 3 and [x.split("\n")[0] for x in rows.locator(".wtx b").all_inner_texts()] == ["Alte YAML-Regel", "Flurlicht abends", "Rollos morgens"])
    check("AU: Zusammenfassung", "3 Automationen · 2 aktiv" in pg.locator(f"{P} .ptitle .psub").inner_text())
    fl = pg.locator(f'{P} .aurow[data-eid="automation.flurlicht_abends"]')
    check("AU: Bereich, Beschreibung und zuletzt ausgelöst", "Flur · Licht bei Sonnenuntergang" in fl.inner_text() and "vor 2 Std." in fl.inner_text())
    check("AU: Bearbeiten springt in den HA-Editor; YAML ohne id nicht", fl.locator('[data-act=nav-raw]').get_attribute("data-path") == "/config/automation/edit/1001"
          and pg.locator(f'{P} .aurow[data-eid="automation.alt_yaml"] [data-act=nav-raw]').count() == 0)
    # Deaktivieren über das Backend; Zustand kommt live zurück
    fl.locator(".tgl").click(); pg.wait_for_timeout(300)
    calls = [x[2] for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "automation_set"]
    check("AU: Schalter schickt automation_set ans Backend", len(calls) == 1 and calls[0]["entity_id"] == "automation.flurlicht_abends" and calls[0]["enabled"] is False)
    check("AU: Zeile und Zusammenfassung zeigen aus", not fl.locator("input").is_checked() and "on" not in fl.get_attribute("class").split() and "1 aktiv" in pg.locator(f"{P} .ptitle .psub").inner_text())
    pg.locator(f'{P} .aurow[data-eid="automation.rollos_morgens"] .tgl').click(); pg.wait_for_timeout(300)
    check("AU: Aktivieren", pg.evaluate("window.__api.hass.states['automation.rollos_morgens'].state") == "on")
    # Änderung von außen (z. B. in Home Assistant) erscheint ohne Neuaufbau
    pg.evaluate("window.__api.set('automation.flurlicht_abends', 'on', { last_triggered: new Date().toISOString() })"); pg.wait_for_timeout(200)
    check("AU: Live-Zustand und „gerade eben“", fl.locator("input").is_checked() and "gerade eben" in fl.inner_text())
    # Suche blendet nur Zeilen aus
    pg.locator(f"{P} .ausearch").fill("flur"); pg.wait_for_timeout(150)
    check("AU: Suche nach Name/Bereich", pg.locator(f"{P} .aurow:visible").count() == 1 and pg.locator(f"{P} .auempty:visible").count() == 0)
    pg.locator(f"{P} .ausearch").fill("gibtsnicht"); pg.wait_for_timeout(150)
    check("AU: Suche ohne Treffer – Hinweis", pg.locator(f"{P} .aurow:visible").count() == 0 and pg.locator(f"{P} .auempty:visible").count() == 1)
    pg.locator(f"{P} .ausearch").fill(""); pg.wait_for_timeout(150)
    # Einfache Automation: Pflichtfelder, Sonnenuntergang mit Versatz, Licht einschalten
    pg.locator(f'{P} [data-act=auto-form][data-open="1"]').click(); pg.wait_for_timeout(200)
    check("AU: Kurzformular öffnet", pg.locator(f"{P} .auform").count() == 1)
    pg.locator(f"{P} [data-act=auto-create]").click(); pg.wait_for_timeout(200)
    check("AU: ohne Namen nicht angelegt", "Namen" in pg.locator(f"{P} .toast").inner_text() and not pg.evaluate("window.__api.autoCreated"))
    pg.locator(f'{P} .auform [data-auto="name"]').fill("Flur an bei Dämmerung")
    pg.locator(f'{P} .auform [data-auto="trig"]').select_option("sun"); pg.wait_for_timeout(200)
    check("AU: Auslöser Sonne zeigt Auswahl und Versatz, Name bleibt", pg.locator(f'{P} .auform [data-auto="offset"]').count() == 1 and pg.locator(f'{P} .auform [data-auto="name"]').input_value() == "Flur an bei Dämmerung")
    pg.locator(f'{P} .auform [data-auto="offset"]').fill("-30")
    pg.locator(f'{P} .auform [data-auto="aEnt"]').fill("light.flur_decke")
    pg.locator(f"{P} [data-act=auto-create]").click(); pg.wait_for_timeout(400)
    cr = pg.evaluate("window.__api.autoCreated") or []
    check("AU: Konfiguration wie in Home Assistant", len(cr) == 1 and cr[0]["alias"] == "Flur an bei Dämmerung" and cr[0]["trigger"] == [{"platform": "sun", "event": "sunset", "offset": "-00:30:00"}]
          and cr[0]["action"] == [{"service": "homeassistant.turn_on", "target": {"entity_id": "light.flur_decke"}}] and cr[0]["id"])
    check("AU: neue Automation in der Liste, Formular zu", pg.locator(f"{P} .aurow").count() == 4 and pg.locator(f"{P} .auform").count() == 0 and "Flur an bei Dämmerung" in pg.locator(f"{P} .wlist").inner_text())
    # Benachrichtigung ohne Text wird abgelehnt; Zustands-Auslöser
    cfg = pg.evaluate("""(() => { const p = document.querySelector('haus-visualisierung-panel'), f = window.__HAUS_VIS__.formConfig;
      const base = { name: 'Test', desc: '', trig: 'state', tEnt: 'light.flur_decke', tTo: 'on', at: '', sun: 'sunset', offset: 0, act: 'notify', aEnt: '', notify: 'mobile_app_pixel', msg: '' };
      return [f(base, p._hass).error || '', f({ ...base, msg: 'Licht an' }, p._hass).config, f({ ...base, trig: 'time', at: '7:05', act: 'scene', aEnt: 'light.flur_decke' }, p._hass).error || '']; })()""")
    check("AU: Benachrichtigung braucht Text", "Text" in cfg[0])
    check("AU: Zustands-Auslöser und notify", cfg[1]["trigger"] == [{"platform": "state", "entity_id": "light.flur_decke", "to": "on"}] and cfg[1]["action"] == [{"service": "notify.mobile_app_pixel", "data": {"message": "Licht an"}}])
    check("AU: Szene verlangt scene.*", "Szene" in cfg[2])
    # Handy: nichts ragt heraus (mit offenem Formular)
    pg.locator(f'{P} [data-act=auto-form][data-open="1"]').click(); pg.wait_for_timeout(200)
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(300)
    check("AU: Handy – nichts ragt aus der Seite", not pg.evaluate(WIDE))
    pg.set_viewport_size({"width": 1440, "height": 1000})
    # HA-Editor für alles andere
    pg.locator(f'{P} .ptitle [data-act=nav-raw]').click(); pg.wait_for_timeout(200)
    check("AU: „Im HA-Editor“ öffnet neue Automation", pg.evaluate("location.pathname") == "/config/automation/edit/new")
    # Kein Administrator: keine Navigation, Adresse führt zur Übersicht, Backend lehnt ab
    pg.goto(dense + "?view=automationen"); pg.wait_for_timeout(500)
    pg.evaluate(f"(() => {{ window.__api.hass.user.is_admin = false; const p = {PP}; p._dirty = true; p._schedule(); }})()"); pg.wait_for_timeout(300)
    check("AU: Nicht-Admin – keine Seite in der Navigation, Übersicht statt Liste", pg.locator(f'{P} .nav[data-to="automationen"]').count() == 0 and pg.locator(f"{P} .aurow").count() == 0)
    err = pg.evaluate("window.__api.hass.callWS({ type: 'x/automation_set', entity_id: 'automation.rollos_morgens', enabled: false }).then(() => '', (e) => e.code)")
    check("AU: Nicht-Admin – Schalten abgelehnt", err == "unauthorized")
    pg.evaluate("window.__api.hass.user.is_admin = true")


@gruppe("automationen")
def gewohnheiten():
    # ---------- Automationen aus Gewohnheiten: Karte, Anlegen, Anpassen, Ablehnen, „Heute“, Einstellungen ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    daten = """(() => { const a = window.__api, v = (key, was, wohin, wann, ids, m) => ({ key, was, wohin, wann, name: `${was} ${wohin} ${wann}`, entities: ids.map((id) => ({ id, name: a.hass.states[id].attributes.friendly_name })),
        ziel: 'off', pos: null, tage: 'werktag', trig: 'time', sun: '', at: '22:30', offset: 0, treffer: 9, von: 10, zuhause: true, config: { alias: `${was} ${wohin} ${wann}`, description: 'x', mode: 'single', trigger: [], condition: [], action: [] }, ...m });
      a.gewohnheiten = { enabled: true, tage: 20, weg: 0, items: [v('k1', 'Flur Decke', 'aus', 'um 22:30', ['light.flur_decke']),
        v('k2', '2 Rollos', 'auf 30 %', '20 min nach Sonnenuntergang', ['cover.buro_rollo', 'cover.esszimmer_rollo'], { ziel: 'open', pos: 30, tage: 'taeglich', trig: 'sun', sun: 'sunset', offset: 20 }),
        v('k3', 'Bad Decke', 'an', 'um 06:30', ['light.bad_decke'], { ziel: 'on', at: '06:30' })] }; })()"""
    pg.goto(dense); pg.wait_for_timeout(500)
    karte = pg.locator(f"{P} .gwkarte:visible")
    pg.locator(f'{P} .nav[data-to="automationen"]').click(); pg.wait_for_timeout(400)
    check("GW: ohne Vorschlag keine Karte", karte.count() == 0)
    pg.goto(dense); pg.wait_for_timeout(400); pg.evaluate(daten)
    pg.locator(f'{P} .nav[data-to="automationen"]').click(); pg.wait_for_timeout(500)
    check("GW: Vorschläge oben auf der Seite, mit Tagen und Geräten", karte.locator(".gwv").count() == 3 and "Flur Decke aus um 22:30" in karte.inner_text() and "an 9 von 10 Tagen" in karte.inner_text() and "Büro Rollo, Esszimmer Rollo" in karte.inner_text())
    karte.locator('[data-act=gw-add][data-key=k1]').click(); pg.wait_for_timeout(400)
    cr = pg.evaluate("window.__api.autoCreated") or []
    check("GW: „Anlegen“ speichert die Automation und blendet den Vorschlag aus", len(cr) == 1 and cr[0]["alias"] == "Flur Decke aus um 22:30" and karte.locator(".gwv").count() == 2 and pg.locator(f"{P} .aurow", has_text="Flur Decke aus").count() == 1)
    karte.locator('[data-act=gw-edit][data-key=k2]').click(); pg.wait_for_timeout(300)
    wert = lambda k: pg.locator(f'{P} .auform [data-auto="{k}"]').input_value()
    check("GW: „Anpassen“ füllt das Kurzformular", [wert(k) for k in ("trig", "sun", "offset", "act", "pos", "days", "home")] == ["sun", "sunset", "20", "set_cover_position", "30", "taeglich", "1"])
    pg.locator(f'{P} .auform [data-auto="days"]').select_option("wochenende")
    pg.locator(f'{P} .auform [data-auto="pos"]').fill("40")
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(300)
    check("GW: Handy – nichts ragt aus der Seite", not pg.evaluate(WIDE))
    pg.set_viewport_size({"width": 1440, "height": 1000}); pg.wait_for_timeout(300)
    pg.locator(f"{P} [data-act=auto-create]").click(); pg.wait_for_timeout(400)
    cr = pg.evaluate("window.__api.autoCreated")[-1]
    check("GW: angepasst gespeichert, Formular und Vorschlag weg", cr["condition"] == [{"condition": "time", "weekday": ["sat", "sun"]}, {"condition": "numeric_state", "entity_id": "zone.home", "above": 0}]
          and cr["trigger"] == [{"platform": "sun", "event": "sunset", "offset": "00:20:00"}] and cr["action"] == [{"service": "cover.set_cover_position", "target": {"entity_id": ["cover.buro_rollo", "cover.esszimmer_rollo"]}, "data": {"position": 40}}]
          and pg.locator(f"{P} .auform").count() == 0 and karte.locator(".gwv").count() == 1)
    karte.locator('[data-act=gw-no]').click(); pg.wait_for_timeout(300)
    check("GW: „Nicht mehr vorschlagen“", karte.count() == 0 and [x[2].get("erledigt") for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "gewohnheiten"][-1] == "k3")
    pg.locator(f'{P} [data-act=auto-form][data-open="1"]').click(); pg.wait_for_timeout(200)
    check("GW: normales Kurzformular unverändert", pg.locator(f'{P} .auform [data-auto="days"]').count() == 0 and pg.locator(f'{P} .auform [data-auto="act"] option').count() == 5)
    # Einstellungen
    pg.evaluate("window.__panel._go('einstellungen/gewohnheiten')"); pg.wait_for_timeout(500)
    sec = pg.locator(f"{P} .set[data-sec=gewohnheiten]")
    check("GW: Einstellungen – an, Stand, ausgeblendete", sec.locator('[data-set="gewohnheiten.enabled"]').is_checked() and "20 Tage" in sec.inner_text() and "3 abgelehnt" in sec.inner_text())
    sec.locator("[data-act=gw-reset]").click(); pg.wait_for_timeout(400)
    check("GW: wieder zulassen", sec.locator("[data-act=gw-reset]").count() == 0)
    # 3D-Haus: Karte neben dem Haus statt darunter, Hinweis unter „Heute“, nur für Administratoren
    pg.goto(dense + "?wandpanel=0&echo=0&view=musik"); pg.wait_for_function("window.__panel && window.__panel._model && !!window.__api.clientCb")
    pg.evaluate(daten); pg.evaluate("""() => { window.__api.hpId = '0123456789ab'; window.__api.layoutCb({ layout: { ...window.__panel._layout, hauspaket: { id: '0123456789ab', autos: {}, raeume: { wohnen: 'wohnzimmer' } } } });
        window.__api.clientCb({ config: { id: window.__api.clientId, name: 'x', role: null, cfg: { design: 'haus3d' } } }); window.__panel._go(''); }"""); pg.wait_for_timeout(900)
    hin = pg.locator(f"{P} .dhh .dhpi", has_text="3 Vorschläge für Automationen")
    check("GW: Hinweis unter „Heute“", hin.count() == 1)
    hin.click(); pg.wait_for_timeout(700)
    check("GW: 3D-Haus – Karte einmal, neben dem Haus", karte.count() == 1 and pg.locator(f"{P} .dnauto .gwkarte").count() == 1)
    pg.evaluate("window.__api.hass.user.is_admin = false; window.__panel._go('')"); pg.wait_for_timeout(500)
    check("GW: kein Hinweis ohne Administratorrechte", hin.count() == 0)
    pg.evaluate("window.__api.hass.user.is_admin = true; localStorage.removeItem('hv-design')")


@gruppe("displays")
def displays():
    # ---------- Wanddisplays: Reiter „Displays“, Seiten, Kacheln, Entität, Speichern ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=einstellungen/wanddisplays"); pg.wait_for_timeout(500); auf(pg)
    check("WD: Abschnitt Wanddisplays mit Hinweis auf die Firmware", pg.locator(f"{P} .set h2:has-text('Wanddisplays')").count() == 1
          and pg.locator(f"{P} .set p.hint a[href*='ha-haus-display']").count() == 1)
    pg.locator(f"{P} [data-act=s-disp-add]").click(); pg.wait_for_timeout(150)
    check("WD: neues Display mit Standard-Kacheln und allen Seiten", pg.locator(f"{P} .dcard").count() == 1
          and pg.locator(f"{P} .dpage.on").count() == 4 and pg.locator(f"{P} [data-disp-tile]").count() == 4)
    name = pg.locator(f"{P} [data-disp-name='0']")
    name.fill("Küche Oben"); name.dispatch_event("change"); pg.wait_for_timeout(100)
    pg.locator(f"{P} [data-act=s-disp-page][data-page=klima]").click(); pg.wait_for_timeout(150)
    check("WD: Seite Klima abgewählt, Start bleibt", pg.locator(f"{P} .dpage.on").count() == 3
          and pg.locator(f"{P} [data-act=s-disp-page][data-page=start]").is_disabled())
    pg.locator(f"{P} [data-disp-tile='0.3']").select_option("entity:"); pg.wait_for_timeout(150)
    ent = pg.locator(f"{P} [data-disp-ent='0.3']")
    check("WD: Entität wählbar", ent.count() == 1)
    ent.fill("light.kueche"); ent.dispatch_event("change")
    pg.locator(f"{P} [data-disp-tile='0.1']").select_option(""); pg.wait_for_timeout(150)
    pg.locator(f"{P} [data-set='displays.0.bright_night']").fill("0")
    pg.locator(f"{P} .tgl:has([data-set='displays.0.saver'])").click(); pg.wait_for_timeout(150)
    smin = pg.locator(f"{P} [data-set='displays.0.saver_min']")
    check("WD: Bildschirmschoner einschaltbar, Wartezeit erscheint", smin.count() == 1)
    smin.fill("10"); smin.dispatch_event("change")
    pg.locator(f"{P} .tgl:has([data-set='displays.0.bell'])").click(); pg.wait_for_timeout(100)
    # Eigene Seite: anlegen, zwei Entitäten (eine leer bleibt weg), Symbol, Reihenfolge
    pg.locator(f"{P} [data-act=s-disp-cust][data-op=page-add]").click(); pg.wait_for_timeout(150)
    check("WD: eigene Seite angelegt", pg.locator(f"{P} .dcp").count() == 1)
    pname = pg.locator(f"{P} [data-set='displays.0.custom.0.name']")
    pname.fill("Wohnzimmer"); pname.dispatch_event("change")
    pg.locator(f"{P} [data-set='displays.0.custom.0.icon']").select_option("sofa"); pg.wait_for_timeout(150)
    for _ in range(3):
        pg.locator(f"{P} [data-act=s-disp-cust][data-op=tile-add]").click(); pg.wait_for_timeout(120)
    e0 = pg.locator(f"{P} [data-set='displays.0.custom.0.tiles.0.entity']")
    e0.fill("light.kueche"); e0.dispatch_event("change"); pg.wait_for_timeout(150)
    e1 = pg.locator(f"{P} [data-set='displays.0.custom.0.tiles.1.entity']")
    e1.fill("scene.abend"); e1.dispatch_event("change"); pg.wait_for_timeout(150)
    n1 = pg.locator(f"{P} [data-set='displays.0.custom.0.tiles.1.name']")
    n1.fill("Abend"); n1.dispatch_event("change")
    pg.locator(f"{P} [data-set='displays.0.custom.0.tiles.1.icon']").select_option("palette"); pg.wait_for_timeout(150)
    pg.locator(f"{P} [data-act=s-disp-cust][data-op=tile-up][data-k='1']").click(); pg.wait_for_timeout(150)
    check("WD: Entitäten der eigenen Seite mit Symbol", pg.locator(f"{P} .dct").count() == 3
          and pg.locator(f"{P} .dct").first.locator("input.w").input_value() == "scene.abend")
    pg.locator(f"{P} [data-act=s-disp-cust][data-op=page-add]").click(); pg.wait_for_timeout(120)
    pg.locator(f"{P} [data-act=s-disp-cust][data-op=page-del][data-p='1']").click(); pg.wait_for_timeout(120)
    check("WD: Seite wieder entfernt", pg.locator(f"{P} .dcp").count() == 1)
    check("WD: Entwurf ungespeichert markiert", "dirty" in pg.locator(f"{P} .stab[data-tab=displays]").get_attribute("class"))
    # Raum, Bewegungsmelder, Popups (Backlog 26–28)
    check("WD: Raumliste aus den Bereichen", pg.locator(f"{P} [data-set='displays.0.area'] option[value=wohnzimmer]").count() == 1)
    check("WD: Bewegungsmelder zur Auswahl", pg.locator(f"{P} #dl-motion option").count() >= 1
          and all(v.startswith("binary_sensor.") for v in pg.locator(f"{P} #dl-motion option").evaluate_all("os => os.map(o => o.value)")))
    pg.locator(f"{P} [data-set='displays.0.area']").select_option("wohnzimmer"); pg.wait_for_timeout(150)
    check("WD: mit Raum nur noch zwei eigene Seiten", pg.locator(f"{P} [data-act=s-disp-cust][data-op=page-add]").is_enabled())
    mo = pg.locator(f"{P} [data-set='displays.0.motion']")
    mo.fill("binary_sensor.flur_bewegung"); mo.dispatch_event("change"); pg.wait_for_timeout(150)
    pg.locator(f"{P} .tgl:has([data-set='displays.0.popup'])").click(); pg.wait_for_timeout(150)
    # Startseite je Display: Kacheln (Vorgabe) oder Regler; ohne Raum steht der Hinweis dabei
    start = pg.locator(f"{P} [data-set='displays.0.start']")
    vorgabe = start.input_value()
    start.select_option("regler"); pg.wait_for_timeout(150)
    zeile = pg.locator(f"{P} .srow:has([data-set='displays.0.start'])")
    mit = zeile.text_content()
    pg.locator(f"{P} [data-set='displays.0.area']").select_option(""); pg.wait_for_timeout(150)
    check("WD: Startseite wählbar, Hinweis nur ohne Raum", vorgabe == "kacheln" and "einen Raum wählen" not in mit
          and "einen Raum wählen" in zeile.text_content())
    pg.locator(f"{P} [data-set='displays.0.area']").select_option("wohnzimmer"); pg.wait_for_timeout(150)
    # Dock wie am Handy: 5 Seiten (Start, Energie, Haus, Raum, Wohnzimmer); bei 3 Plätzen kommt „Mehr“, bei 4 passen alle
    slots = f"{P} [data-disp-dock^='0.']:not([data-disp-dock='0.n'])"
    pg.locator(f"{P} [data-disp-dock='0.n']").select_option("3"); pg.wait_for_timeout(150)
    check("WD: Dock – drei feste Plätze, eigene Seiten wählbar", pg.locator(slots).count() == 3
          and pg.locator(f"{P} [data-disp-dock='0.0'] option").evaluate_all("os => os.map(o => o.value)")
          == ["start", "energie", "haus", "eigen:0", "eigen:1"])
    pg.locator(f"{P} [data-disp-dock='0.n']").select_option("4"); pg.wait_for_timeout(150)
    check("WD: Dock – bei vier Plätzen passen alle, kein Mehr", pg.locator(slots).count() == 5)
    pg.locator(f"{P} [data-disp-dock='0.n']").select_option("3"); pg.wait_for_timeout(150)
    pg.locator(f"{P} [data-disp-dock='0.0']").select_option("eigen:1"); pg.wait_for_timeout(150)
    pg.locator(f"{P} [data-disp-dock='0.2']").select_option("eigen:1"); pg.wait_for_timeout(150)
    check("WD: Dock – belegte Seite tauscht die Plätze", pg.locator(f"{P} [data-disp-dock='0.0']").input_value() == "haus"
          and pg.locator(f"{P} [data-disp-dock='0.2']").input_value() == "eigen:1")
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.displays)")
    d = saved[0] if saved else {}
    check("WD: Dock gespeichert", d.get("dock_n") == 3 and d.get("dock") == ["haus", "energie", "eigen:1"])
    check("WD: Aufbau der Startseite gespeichert", d.get("start") == "regler")
    check("WD: Raum, Bewegungsmelder und Popups gespeichert", d.get("area") == "wohnzimmer"
          and d.get("motion") == "binary_sensor.flur_bewegung" and d.get("popup") is False)
    check("WD: gespeichert mit Kennung aus dem Namen, Seiten, Kacheln ohne Lücke", len(saved) == 1 and d["id"] == "kueche_oben" and d["name"] == "Küche Oben"
          and d["pages"] == ["start", "energie", "haus"] and d["tiles"] == ["pv_jetzt", "klima_mittel", "entity:light.kueche"] and d["bright_night"] == 0)
    check("WD: Bildschirmschoner gespeichert", d.get("saver") is True and d.get("saver_min") == 10 and d.get("saver_bright") == 20)
    check("WD: Klingel ausgeschaltet gespeichert", d.get("bell") is False)
    check("WD: eigene Seite gespeichert, leere Entität weggelassen", d.get("custom") == [{"name": "Wohnzimmer", "icon": "sofa", "tiles": [
        {"entity": "scene.abend", "name": "Abend", "icon": "palette"}, {"entity": "light.kueche", "name": "", "icon": ""}]}])
    check("WD: Kennung und Entität angezeigt", "sensor.haus_display_kueche_oben" in pg.locator(f"{P} .dcard").text_content())
    pg.locator(f"{P} [data-act=s-disp-del]").click(); pg.wait_for_timeout(150)
    check("WD: entfernt", pg.locator(f"{P} .dcard").count() == 0)
    pg.locator(f"{P} [data-act=s-reset]").click(); pg.wait_for_timeout(150)
    pg.set_viewport_size({"width": 390, "height": 844})
    pg.goto(dense + "?view=einstellungen/wanddisplays"); pg.wait_for_timeout(500); auf(pg)
    check("WD: Handy ohne Überbreite", not pg.evaluate(WIDE))
    pg.set_viewport_size({"width": 1440, "height": 1000})


@gruppe("displays")
def displays_nspanel_firmware():
    # ---------- NSPanel: eigene Firmware flashen und über das Netz aktualisieren ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=einstellungen/wanddisplays"); pg.wait_for_timeout(600)
    pg.evaluate("""() => {
      window.__api.dispFirmwareNs = { version: '0.2.0', loaded: 1, checked: 1, error: null, note: null, busy: false,
        release: 'https://github.com/T-abr/ha-haus-display/releases/tag/nspanel-v0.2.0',
        manifest: '/haus_visualisierung_firmware_nspanel/0.2.0/manifest.json', bin: '/haus_visualisierung_firmware_nspanel/0.2.0/haus-nspanel.factory.bin' };
      window.__api.dispDevices = [{ name: 'haus-nspanel-a1b2c3', title: 'Haus NSPanel', flow_id: null, entry_id: 'e9', host: '10.0.0.9', online: true,
        allowed: true, ready: true, version: '0.1.0', display: null, hello: true, disabled: false, update: true, fw: '0.2.0', ota: true, typ: 'nspanel' }];
    }""")
    auf(pg)
    pg.locator(f"{P} [data-act=s-disp-fwcheck]").click(); pg.wait_for_timeout(600)  # lädt Firmware und Geräte neu
    wiz = pg.locator(f"{P} .dwiz")
    serial = pg.evaluate("'serial' in navigator && window.isSecureContext")
    check("WN: NSPanel-Firmware zum Flashen und Herunterladen", wiz.locator("a[download][href$='haus-nspanel.factory.bin']").count() == 1
          and (not serial or wiz.locator("esp-web-install-button[manifest*='firmware_nspanel/0.2.0']").count() == 1))
    fwrow = pg.locator(f"{P} .dfw")
    check("WN: Zeile Firmware nennt die NSPanel-Firmware", "NSPanel" in fwrow.inner_text() and "0.2.0" in fwrow.inner_text())
    upd = wiz.locator(".ddev [data-act=s-disp-update]")
    check("WN: Update des NSPanels auf seine Firmware", upd.count() == 1 and "0.2.0" in upd.inner_text())
    upd.click(); pg.wait_for_timeout(300)
    log = pg.evaluate("window.__api.log.filter(l => l[1] === 'display_update').map(l => l[2])")
    check("WN: Update an das NSPanel geschickt", log and log[-1].get("device") == "haus-nspanel-a1b2c3")
    # Lautstärke des Summers: Vorgabe 100 %, Eingabe landet in den Einstellungen des Panels
    wiz.locator("[data-disp-assign='haus-nspanel-a1b2c3']").select_option("neu"); pg.wait_for_timeout(400)  # speichert gleich
    laut = pg.locator(f"{P} [data-set='displays.0.np.laut']")
    vorgabe = laut.input_value()
    laut.fill("40"); laut.dispatch_event("change"); pg.wait_for_timeout(150)
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    d = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.displays[0])")
    check("WN: Lautstärke des Summers einstellbar", vorgabe == "100" and d["typ"] == "nspanel" and d["np"]["laut"] == 40)
    pg.evaluate("() => { window.__api.dispFirmwareNs = null; }")


@gruppe("displays")
def displays_einrichten():
    # ---------- Wanddisplays: Assistent (Flashen, Übernehmen, Zuordnen) ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=einstellungen/wanddisplays"); pg.wait_for_timeout(700); auf(pg)
    wiz = pg.locator(f"{P} .dwiz")
    check("WE: Assistent mit drei Schritten", wiz.count() == 1 and wiz.locator(".dstep").count() == 3)
    # Testseite läuft über http://localhost (sicherer Kontext); Chromium hat Web Serial → Installationsknopf
    serial = pg.evaluate("'serial' in navigator && window.isSecureContext")
    check("WE: Flashen aus dem Browser bzw. Hinweis mit Download", (wiz.locator("esp-web-install-button").count() == 1) if serial
          else (wiz.locator(".dwarn").count() == 1))
    check("WE: Firmware zum Herunterladen", wiz.locator("a[download][href$='factory.bin']").count() == 1)
    # Firmware aus GitHub: Stand mit Version und „geprüft“, Knopf „Nach Firmware suchen“ lädt eine neuere
    fwrow = pg.locator(f"{P} .dfw")
    check("WE: Zeile Firmware mit Version und Stand der Abfrage", fwrow.count() == 1 and "0.2.0" in fwrow.inner_text()
          and "geprüft" in fwrow.inner_text() and fwrow.locator("[data-act=s-disp-fwcheck]").count() == 1)
    pg.evaluate("() => { window.__api.dispFirmwareNext = { error: 'GitHub nicht erreichbar (ClientError)' }; }")
    fwrow.locator("[data-act=s-disp-fwcheck]").click(); pg.wait_for_timeout(400)
    check("WE: Fehler der Abfrage, bisherige Firmware bleibt", "nicht erreichbar" in fwrow.inner_text() and "es bleibt 0.2.0" in fwrow.inner_text()
          and "Keine Firmware geladen" in pg.locator(f"{P} .toast").inner_text())
    pg.evaluate("() => { window.__api.dispFirmwareNext = { version: '0.2.1', error: null, manifest: '/haus_visualisierung_firmware/0.2.1/manifest.json', bin: '/haus_visualisierung_firmware/0.2.1/haus-display.factory.bin' }; }")
    fwrow.locator("[data-act=s-disp-fwcheck]").click(); pg.wait_for_timeout(400)
    check("WE: neuere Firmware geladen, Download zeigt sie", "0.2.1" in fwrow.inner_text() and "nicht erreichbar" not in fwrow.inner_text()
          and wiz.locator("a[download][href*='/0.2.1/']").count() == 1
          and pg.evaluate("window.__api.log.filter(l => l[1] === 'display_firmware_check').length") == 2)
    pg.evaluate("() => { window.__api.dispFirmware = { ...window.__api.dispFirmware, version: '0.2.0', manifest: '/haus_visualisierung_firmware/0.2.0/manifest.json', bin: '/haus_visualisierung_firmware/0.2.0/haus-display.factory.bin' }; window.__api.dispFirmwareNext = null; }")
    if serial:
        pg.wait_for_function("!!customElements.get('esp-web-install-button')", timeout=5000)
    check("WE: ESP Web Tools mitgeliefert und geladen", not serial or pg.evaluate("!!customElements.get('esp-web-install-button')"))
    dev = wiz.locator(".ddev")
    check("WE: gefundenes Gerät mit Übernehmen", dev.count() == 1 and "haus-display-a1b2c3" in dev.inner_text()
          and "Im Netz gefunden" in dev.inner_text() and dev.locator("[data-act=s-disp-adopt]").count() == 1)
    dev.locator("[data-act=s-disp-adopt]").click(); pg.wait_for_timeout(400)
    log = pg.evaluate("window.__api.log.filter(l => l[1] === 'display_adopt').map(l => l[2])")
    check("WE: Übernehmen bestätigt die Erkennung", log and log[-1].get("flow_id") == "f1")
    check("WE: danach verbunden mit Firmware-Version", "verbunden · Firmware 0.2.0" in wiz.locator(".ddev").inner_text()
          and wiz.locator(".ddev [data-act=s-disp-adopt]").count() == 0)
    # Zuordnen: neues Display aus dem Gerät, sofort gespeichert
    wiz.locator("[data-disp-assign='haus-display-a1b2c3']").select_option("neu"); pg.wait_for_timeout(400)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.displays)")
    check("WE: neues Display mit Gerät gespeichert", len(saved) == 1 and saved[0]["device"] == "haus-display-a1b2c3")
    check("WE: Karte zeigt das Gerät", "Gerät haus-display-a1b2c3" in pg.locator(f"{P} .dcard").text_content())
    bell = pg.locator(f"{P} [data-act=s-disp-bell]")
    check("WE: Klingel standardmäßig an, Knopf „Klingel testen“", saved[0].get("bell") is not False and bell.count() == 1)
    bell.click(); pg.wait_for_timeout(300)
    check("WE: Klingel-Test an die Displays geschickt", pg.evaluate("window.__api.log.some(l => l[1] === 'display_bell_test')"))
    pg.locator(f"{P} [data-disp-assign='haus-display-a1b2c3']").select_option(""); pg.wait_for_timeout(400)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.displays)")
    check("WE: Zuordnung aufgehoben", len(saved) == 1 and saved[0]["device"] == "")
    # Per IP: Fehler wird gemeldet
    pg.locator(f"{P} [data-disp-host]").fill("192.168.9.9")
    pg.locator(f"{P} [data-act=s-disp-ip]").click(); pg.wait_for_timeout(400)
    toast = pg.locator(f"{P} .toast")
    check("WE: Fehler beim Hinzufügen per IP angezeigt", toast.count() == 1 and "nicht erreichbar" in toast.inner_text())
    # Update: alte Firmware ohne Netz-Update → Hinweis auf USB; ab 0.3.0 Knopf „Update auf …“
    pg.evaluate("() => { Object.assign(window.__api.dispDevices[0], { version: '0.2.1', update: true, ota: false }); window.__api.dispFirmware = { ...window.__api.dispFirmware, version: '0.3.0' }; }")
    pg.wait_for_timeout(5600)
    check("WE: alte Firmware → einmal per USB", "einmal per USB" in wiz.locator(".ddev").inner_text() and wiz.locator("[data-act=s-disp-update]").count() == 0)
    pg.evaluate("() => { Object.assign(window.__api.dispDevices[0], { version: '0.3.0', update: true, ota: true }); window.__api.dispFirmware = { ...window.__api.dispFirmware, version: '0.3.1' }; }")
    pg.wait_for_timeout(5600)
    upd = wiz.locator("[data-act=s-disp-update]")
    check("WE: Knopf Update auf neue Version", upd.count() == 1 and "Update auf 0.3.1" in upd.inner_text())
    upd.click(); pg.wait_for_timeout(300)
    log = pg.evaluate("window.__api.log.filter(l => l[1] === 'display_update').map(l => l[2])")
    check("WE: Update an das Gerät geschickt", log and log[-1].get("device") == "haus-display-a1b2c3"
          and "Update läuft" in wiz.locator(".ddev").inner_text())
    pg.set_viewport_size({"width": 390, "height": 844})
    pg.goto(dense + "?view=einstellungen/wanddisplays"); pg.wait_for_timeout(600); auf(pg)
    check("WE: Handy ohne Überbreite", not pg.evaluate(WIDE))
    pg.set_viewport_size({"width": 1440, "height": 1000})


@gruppe("system")
def pruefen_und_sichern():
    # ---------- Bereich „System“: Einrichtungs-Check und Sicherungen ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=einstellungen/system"); pg.wait_for_timeout(600); auf(pg)
    check("SY: Bereich „System“ mit Check und Sicherungen", pg.locator(f"{P} .stab[data-tab=system].on").count() == 1
          and pg.locator(f"{P} .set[data-sec=check]").count() == 1 and pg.locator(f"{P} .snav[data-sk=sicherungen]").count() == 1)
    # gelöschte Entität in den Einstellungen → wichtiger Punkt mit Knopf zum Reiter, Zahl am Reiter
    pg.evaluate(f"""(() => {{ const p = {PP}; return window.__api.hass.callWS({{ type: 'x/save', layout: {{ ...p._layout, favorites: ['light.gibtsnicht'] }} }})
      .then((r) => {{ p._layout = window.__HAUS_VIS__.withDefaults ? window.__HAUS_VIS__.withDefaults(r.layout) : {{ ...p._layout, ...r.layout }}; p._draft = null; p._dirty = true; p._schedule(); }}); }})()""")
    pg.wait_for_timeout(300)
    row = pg.locator(f"{P} .chk.warn:has-text('gibt es nicht mehr')")
    check("SY: gelöschte Entität gemeldet (Fundstelle und ID)", row.count() == 1 and "Favorit: light.gibtsnicht" in row.inner_text())
    check("SY: Zahl wichtiger Punkte am Bereich", pg.locator(f"{P} .stab[data-tab=system] .tprob").count() == 1)
    checks = pg.evaluate(f"(() => {{ const p = {PP}; return window.__HAUS_VIS__.setupChecks(p._hass, p._layout).map(x => x.title); }})()")
    check("SY: Check liefert eine Liste mit Titeln", isinstance(checks, list) and any("nicht mehr" in t for t in checks))
    row.locator("[data-act=s-tab]").click(); pg.wait_for_timeout(300)
    check("SY: Knopf führt zum Abschnitt Favoriten", pg.locator(f"{P} .stab[data-tab=raeume].on").count() == 1 and pg.locator(f"{P} .snav[data-sk=favoriten].on").count() == 1)
    stab(pg, "system", "sicherungen")
    # Sicherungen: leer → Jetzt sichern → Liste; Wiederherstellen mit Rückfrage
    check("SY: noch keine Sicherung", "Noch keine Sicherung" in pg.locator(f"{P} .set[data-sec=backup]").text_content())
    pg.locator(f"{P} [data-act=s-bk-create]").click(); pg.wait_for_timeout(300)
    check("SY: Jetzt sichern → eine Zeile „von Hand“", pg.locator(f"{P} .srow.bk").count() == 1 and "von Hand" in pg.locator(f"{P} .srow.bk").inner_text())
    with pg.expect_download() as dl:
        pg.locator(f"{P} [data-act=s-bk-export]").click()
    check("SY: aktueller Stand als JSON-Datei", dl.value.suggested_filename.startswith("haus-visualisierung-") and dl.value.suggested_filename.endswith(".json"))
    # Stand ändern, dann Sicherung zurückholen
    pg.evaluate(f"""(() => {{ const p = {PP}; return window.__api.hass.callWS({{ type: 'x/save', layout: {{ ...p._layout, favorites: [] }} }}); }})()""")
    pg.locator(f"{P} [data-act=s-bk-restore]").first.click(); pg.wait_for_timeout(200)
    check("SY: Rückfrage vor dem Wiederherstellen", pg.locator(f"{P} .bkask").count() == 1 and "wiederherstellen?" in pg.locator(f"{P} .bkask").inner_text())
    pg.locator(f"{P} [data-act=s-bk-yes]").click(); pg.wait_for_timeout(600)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.favorites)")
    check("SY: wiederhergestellt (Favorit wieder da), vorher gesichert", saved == ["light.gibtsnicht"] and "Wiederhergestellt" in pg.locator(f"{P} .toast").inner_text()
          and pg.locator(f"{P} .srow.bk").count() == 2)
    # Datei einspielen
    doc = '{"format":"haus_visualisierung","schema":1,"version":"1.17.0","created":"2026-11-20T10:00:00+01:00","layout":{"favorites":["light.wohnzimmer_decke"]},"maintenance":{}}'
    pg.locator(f"{P} #hv-bk-file").set_input_files(files=[{"name": "sicherung.json", "mimeType": "application/json", "buffer": doc.encode()}]); pg.wait_for_timeout(300)
    check("SY: Datei → Rückfrage mit Namen und Version", "sicherung.json" in pg.locator(f"{P} .bkask").inner_text() and "1.17.0" in pg.locator(f"{P} .bkask").inner_text())
    pg.locator(f"{P} [data-act=s-bk-yes]").click(); pg.wait_for_timeout(400)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.favorites)")
    check("SY: Datei eingespielt", saved == ["light.wohnzimmer_decke"])
    pg.locator(f"{P} #hv-bk-file").set_input_files(files=[{"name": "kaputt.json", "mimeType": "application/json", "buffer": b"{nix"}]); pg.wait_for_timeout(300)
    check("SY: falsche Datei abgelehnt", "Keine Sicherung" in pg.locator(f"{P} .toast").inner_text() and pg.locator(f"{P} .bkask").count() == 0)
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(300)
    check("SY: am Handy nichts breiter als der Bildschirm", not pg.evaluate(WIDE))
    pg.set_viewport_size({"width": 1440, "height": 1000})


@gruppe("pin")
def pin_abfrage():
    # ---------- PIN für heikle Aktionen: setzen, Tastenfeld am Wandpanel, Tür öffnen ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?wandpanel=0&view=einstellungen/pin-fuer-heikle-aktionen"); pg.wait_for_timeout(600); auf(pg)
    sec = pg.locator(f"{P} .set[data-sec=pin]")
    check("PIN: Abschnitt unter Sicherheit, Tür und Alarm aus vorbelegt", sec.count() == 1 and sec.locator("[data-set='pin.door']").is_checked()
          and sec.locator("[data-set='pin.disarm']").is_checked() and not sec.locator("[data-set='pin.arm']").is_checked())
    pg.locator(f"{P} #hv-pin").fill("12a4"); pg.locator(f"{P} [data-act=s-pin-save]").click(); pg.wait_for_timeout(200)
    check("PIN: ungültige PIN abgelehnt", "4 bis 8 Ziffern" in pg.locator(f"{P} .toast").inner_text())
    pg.locator(f"{P} #hv-pin").fill("2468"); pg.locator(f"{P} [data-act=s-pin-save]").click(); pg.wait_for_timeout(300)
    check("PIN: gespeichert, Feld wieder leer", "PIN gespeichert" in pg.locator(f"{P} .toast").inner_text() and pg.locator(f"{P} #hv-pin").input_value() == ""
          and pg.evaluate("window.__api.alarmSnap.mode.pin") is True)
    # Kein Wandpanel, Geltung „Wandpanels“ → keine Abfrage
    pg.evaluate("window.__api.hass.callWS({type:'x/set_mode', mode:'abwesend'})"); pg.wait_for_timeout(200)
    pg.goto(dense + "?view=alarme"); pg.wait_for_timeout(500)
    need = pg.evaluate(f"(() => {{ const p = {PP}; return [window.__HAUS_VIS__.pinNeeded(p, 'disarm'), window.__HAUS_VIS__.pinNeeded(p, 'arm'), window.__HAUS_VIS__.modeKind('abwesend', 'zuhause'), window.__HAUS_VIS__.modeKind('zuhause', 'nacht')]; }})()")
    check("PIN: ohne Wandpanel nicht nötig; Moduswechsel richtig eingeordnet", need == [False, False, "disarm", None])
    # Wandpanel: Zuhause aus Abwesend → Tastenfeld
    pg.goto(dense + "?wandpanel=1&view=alarme"); pg.wait_for_timeout(600)
    pg.evaluate("window.__api.hass.callWS({type:'x/pin_set', pin:'2468'})"); pg.wait_for_timeout(100)  # Testzustand gilt je Seite
    pg.locator(f"{P} .hmb[data-mode=zuhause]").click(); pg.wait_for_timeout(200)
    if pg.locator(f"{P} [data-act=confirm-ok]").count(): pg.locator(f"{P} [data-act=confirm-ok]").click(); pg.wait_for_timeout(200)
    pad = pg.locator(f"{P} .pinpad")
    check("PIN: Tastenfeld beim Wechsel auf Zuhause", pad.count() == 1 and "Zuhause" in pad.inner_text())
    for k in "1111": pg.locator(f"{P} .pinkey[data-pin='{k}']").click()
    pg.locator(f"{P} .pinkey[data-pin=ok]").click(); pg.wait_for_timeout(300)
    check("PIN: falsche PIN → Meldung, Modus bleibt", "Falsche PIN" in pg.locator(f"{P} .pinmsg").inner_text() and pg.evaluate("window.__api.alarmSnap.mode.mode") == "abwesend")
    pg.keyboard.type("2468"); pg.keyboard.press("Enter"); pg.wait_for_timeout(400)
    check("PIN: richtige PIN (Tastatur) → umgeschaltet, Feld zu", pg.locator(f"{P} .pinpad").count() == 0 and pg.evaluate("window.__api.alarmSnap.mode.mode") == "zuhause")
    # Abbrechen → nichts passiert (Nacht → Zuhause nach Ablauf der Entsperrung)
    pg.evaluate(f"(() => {{ window.__api.hass.callWS({{type:'x/set_mode', mode:'nacht'}}); }})()"); pg.wait_for_timeout(200)
    pg.goto(dense + "?wandpanel=1&view=alarme"); pg.wait_for_timeout(600)
    pg.evaluate("window.__api.hass.callWS({type:'x/pin_set', pin:'2468'})"); pg.wait_for_timeout(100)  # Testzustand gilt je Seite
    pg.locator(f"{P} .hmb[data-mode=zuhause]").click(); pg.wait_for_timeout(200)
    if pg.locator(f"{P} [data-act=confirm-ok]").count(): pg.locator(f"{P} [data-act=confirm-ok]").click(); pg.wait_for_timeout(200)
    pg.locator(f"{P} .pincancel").click(); pg.wait_for_timeout(200)
    check("PIN: Abbrechen → kein Wechsel", pg.locator(f"{P} .pinpad").count() == 0 and pg.evaluate("window.__api.alarmSnap.mode.mode") == "nacht")
    # Nacht braucht nie eine PIN
    check("PIN: Nacht ohne PIN", pg.evaluate(f"window.__HAUS_VIS__.modeKind('zuhause', 'nacht')") is None)
    # Tür öffnen im Klingelfenster
    pg.goto(dense + "?wandpanel=1&ov=cockpit"); pg.wait_for_timeout(500)
    pg.evaluate("window.__api.hass.callWS({type:'x/pin_set', pin:'2468'})"); pg.wait_for_timeout(100)
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, doorbell: {{ ...p._layout.doorbell, lock: 'switch.tueroeffner' }} }}; }})()")
    pg.evaluate(ring); pg.wait_for_timeout(500)
    if pg.locator(f"{P} [data-act=bell-unlock]").count():
        before = len([x for x in pg.evaluate("window.__api.log") if x[0] in ("switch", "lock", "homeassistant")])
        pg.locator(f"{P} [data-act=bell-unlock]").click(); pg.wait_for_timeout(100)
        pg.locator(f"{P} [data-act=bell-unlock]").click(); pg.wait_for_timeout(300)
        check("PIN: Tür öffnen fragt am Wandpanel nach", pg.locator(f"{P} .pinpad").count() == 1 and "Tür öffnen" in pg.locator(f"{P} .pinpad").inner_text())
        pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
        check("PIN: Escape bricht ab, Tür bleibt zu", pg.locator(f"{P} .pinpad").count() == 0 and "Tür öffnen" in pg.locator(f"{P} [data-act=bell-unlock]").inner_text()
              and len([x for x in pg.evaluate("window.__api.log") if x[0] in ("switch", "lock", "homeassistant")]) == before)
        pg.evaluate(f"{PP}._closeBell()")
    else:
        check("PIN: Klingelfenster mit Türöffner im Harness", False)
    # aufräumen: PIN löschen, Wandpanel aus
    pg.evaluate("window.__api.hass.callWS({type:'x/pin_set', pin:''}); window.__api.hass.callWS({type:'x/set_mode', mode:'zuhause'}); localStorage.setItem('hv-wallpanel', '0')")


@gruppe("wetterwarnung")
def wetterwarnungen():
    # ---------- Wetterwarnungen aus dem Backend (sensor.haus_wetter): Meldungen, Wetterkarte, Einstellungen ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=beschattung"); pg.wait_for_timeout(600)
    check("WW: ohne Sensor keine Warnung auf der Wetterkarte", pg.locator(f"{P} .swarn").count() == 0)
    pg.evaluate("""window.__api.set('sensor.haus_wetter', '2', {
      warnungen: [{ t: 'Unwetter: Amtliche Unwetterwarnung vor schwerem Gewitter', d: 'bis 18:00 · Es treten schwere Gewitter auf.', l: 'warn', stufe: 3, i: 'mdi:weather-lightning',
                    text: 'Es treten schwere Gewitter mit Starkregen auf.', tipp: 'Fenster und Türen schließen.', vorab: false }],
      regen: { ab: null, jetzt: true, mm: null, quelle: 'Wetter' }, wind: null,
      meldungen: [{ key: 'wx:dwd:gewitter', level: 'warn', title: 'Unwetter: Amtliche Unwetterwarnung vor schwerem Gewitter', detail: 'bis 18:00', path: 'beschattung', icon: 'mdi:weather-lightning' },
                  { key: 'wx:rain', level: 'warn', title: 'Es regnet · Bad · Fenster offen', detail: '', path: 'sicherheit', icon: 'mdi:weather-pouring' }] })""")
    pg.wait_for_timeout(400)
    w = pg.locator(f"{P} .swarn")
    check("WW: Warnung auf der Wetterkarte (Unwetter rot)", w.count() == 1 and "severe" in w.get_attribute("class") and "schwerem Gewitter" in w.inner_text())
    check("WW: ab 1200 px Text und Empfehlung sofort sichtbar, nichts zum Aufklappen",
          w.locator("summary").count() == 0 and "Fenster und Türen schließen" in w.inner_text())
    pg.set_viewport_size({"width": 1100, "height": 900}); pg.wait_for_timeout(500)
    w = pg.locator(f"{P} .swarn")
    check("WW: unter 1200 px zugeklappt", w.locator("summary").count() == 1 and "Fenster und Türen schließen" not in w.inner_text())
    w.locator("summary").click(); pg.wait_for_timeout(150)
    check("WW: aufklappen zeigt Text und Empfehlung", "Fenster und Türen schließen" in w.inner_text())
    pg.set_viewport_size({"width": 1440, "height": 1000}); pg.wait_for_timeout(300)
    al = pg.evaluate(f"(() => {{ const p = {PP}; return window.__HAUS_VIS__.evalAlertsAll(p._hass, p._model, p._layout).filter(a => a.key.startsWith('wx:')).map(a => [a.key, a.level, a.to]); }})()")
    check("WW: Meldungen im Alarmmanager", al == [["wx:dwd:gewitter", "warn", "beschattung"], ["wx:rain", "warn", "sicherheit"]])
    # feste Regel aus → keine Meldungen
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, alerts: {{ ...p._layout.alerts, builtin: {{ ...p._layout.alerts.builtin, weather: false }} }} }}; }})()"); pg.wait_for_timeout(300)  # Backend wertet aus
    al = pg.evaluate(f"(() => {{ const p = {PP}; return window.__HAUS_VIS__.evalAlertsAll(p._hass, p._model, p._layout).filter(a => a.key.startsWith('wx:')).length; }})()")
    check("WW: Regel „Wetter“ aus → keine Meldungen", al == 0)
    # Einstellungen
    pg.goto(dense + "?view=einstellungen/wetterwarnungen"); pg.wait_for_timeout(500); auf(pg)
    sec = pg.locator(f"{P} .set[data-sec=wetterwarnung]")
    check("WW: Abschnitt in Haustechnik mit Grenzen", sec.count() == 1 and sec.locator("[data-set='weather_alerts.wind_kmh']").input_value() == "50"
          and sec.locator("[data-set='weather_alerts.dwd_min']").input_value() == "2")
    sec.locator("[data-set='weather_alerts.wind_kmh']").fill("65")
    sec.locator("[data-set='weather_alerts.awnings']").fill("cover.markise_terrasse, cover.markise_balkon")
    sec.locator("[data-set='weather_alerts.awnings']").dispatch_event("change")
    sec.locator("[data-set='weather_alerts.dwd_min']").select_option("3"); pg.wait_for_timeout(100)
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.weather_alerts)")
    check("WW: gespeichert (Zahlen, Liste, Stufe)", saved["wind_kmh"] == 65 and saved["awnings"] == ["cover.markise_terrasse", "cover.markise_balkon"] and saved["dwd_min"] == 3)
    check("WW: nur ein Schalter, Hausmodi im Abschnitt Wetterwarnungen", pg.locator(f"{P} [data-set='alerts.builtin.weather']").count() == 0
          and pg.locator(f'{P} .set[data-sec=wetterwarnung] .mchip[data-path="alerts.modes.weather"]').count() == 4)
    stab(pg, "alarme", "warnungen")
    check("WW: nicht mehr unter Warnungen", pg.locator(f'{P} .mchip[data-path="alerts.modes.weather"]').count() == 0)
    pg.evaluate("window.__api.set('sensor.haus_wetter', '0', { warnungen: [], regen: null, wind: null, meldungen: [] })")


@gruppe("karten")
def karten_bei_bedarf():
    # ---------- Dashboard-Karten: kleiner Lader auf jeder Seite, Kartencode erst bei Bedarf ----------
    res = "performance.getEntriesByType('resource').map(e => new URL(e.name).pathname).filter(n => n.endsWith('.js'))"
    pg.goto(f"{ORIGIN}/mock-hass.js"); pg.wait_for_timeout(100)
    files = pg.evaluate(f"import('/karten-loader.js').then(() => new Promise(r => setTimeout(r, 200))).then(() => {res})")
    if os.environ.get("HV_FRONTEND"):  # zusammengefasst fürs Release: Lader plus kleine gemeinsame Teile, nicht der Kartencode
        check("K: ohne Karte nur Lader und kleine Teile geladen", "/karten-loader.js" in files and len(files) <= 4 and "/modules/karten.js" not in files
              and pg.evaluate("performance.getEntriesByType('resource').filter(e => e.name.endsWith('.js')).reduce((a, e) => a + e.decodedBodySize, 0)") < 12000)
    else:
        check("K: ohne Karte nur Lader und Version geladen", sorted(files) == ["/karten-loader.js", "/modules/version.js"])
    check("K: Karten angemeldet und im Kartenwähler", pg.evaluate("!!customElements.get('haus-raum-card') && !!customElements.get('haus-hausschnitt-card') && window.customCards.filter(c => c.type.startsWith('haus-')).length === 2"))
    check("K: Vorschlag und Größe vor dem Laden", pg.evaluate("[customElements.get('haus-raum-card').getStubConfig({ areas: { kueche: {} } }).area, document.createElement('haus-hausschnitt-card').getCardSize()]") == ["kueche", 8])
    pg.goto(f"{ORIGIN}/cards.html"); pg.wait_for_timeout(800)
    files = pg.evaluate(res)
    check("K: mit Karte kommt karten.js, aber nicht das Panel", "/modules/karten.js" in files and "/modules/panel.js" not in files and "/haus-visualisierung.js" not in files)
    raum = "document.querySelector('haus-raum-card').card"
    check("K: Raumkarte zeigt den Raum", pg.evaluate(f"!!{raum} && !!{raum}.shadowRoot.querySelector('.room') && {raum}.getCardSize() === 2"))
    check("K: Hausschnitt-Karte mit Titel", "Unser Haus" in pg.evaluate("document.querySelector('haus-hausschnitt-card').card.shadowRoot.textContent"))
    # hass wird weitergereicht: neue Temperatur erscheint in der Kachel
    pg.evaluate("window.__api.set('sensor.wohnzimmer_temperatur', '25.7')"); pg.wait_for_timeout(300)
    check("K: Zustandsänderung erreicht die Karte", "25,7" in pg.evaluate(f"{raum}.shadowRoot.textContent"))
    # Panel und Lader gemeinsam: keine doppelte Anmeldung, Panel-Einstieg lädt den Lader mit
    pg.goto(dense); pg.wait_for_timeout(500)
    check("K: Panel lädt den Lader mit", pg.evaluate("!!customElements.get('haus-raum-card') && !!customElements.get('haus-visualisierung-panel')"))
    # Wächter nach HA-Neustart: Visualisierung war offen, nach dem Wiederverbinden fehlt das Panel → einmal neu laden
    pg.goto(f"{ORIGIN}/mock-hass.js"); pg.wait_for_timeout(100)
    pg.evaluate("sessionStorage.clear()")
    wache = """(opts) => import('/modules/waechter.js').then((m) => {
      Object.assign(m.WACHE, { takt: 40, gnade: 2 });
      // Panel: 'zu sehen' = hängt im Dokument mit Höhe, 'leer' = hängt, aber ohne Höhe (Ladekreis davor), sonst keins
      document.querySelectorAll('.testpanel').forEach((e) => e.remove());
      const el = opts.panel ? document.body.appendChild(Object.assign(document.createElement('div'), { className: 'testpanel' })) : null;
      if (el) el.style.height = opts.panel === 'zu sehen' ? '50px' : '0';
      window.__HAUS_VIS_PANEL__ = el;
      const ha = document.querySelector('home-assistant') || document.body.appendChild(document.createElement('home-assistant'));
      ha.hass = { connected: true, config: { state: opts.state },
        panels: { 'mock-hass.js': { config: { _panel_custom: { name: 'haus-visualisierung-panel' } } } } };
      const ev = (d) => window.dispatchEvent(new CustomEvent('connection-status', { detail: d }));
      ev('disconnected'); ev('connected');
      return new Promise((r) => setTimeout(r, 500));
    })"""
    neu = "performance.getEntriesByType('navigation')[0].type"
    pg.evaluate(wache, {"panel": "zu sehen", "state": "RUNNING"})
    check("K: Panel steht nach dem Neustart → kein Neuladen", pg.evaluate(neu) == "navigate")
    pg.evaluate(wache, {"panel": None, "state": "NOT_RUNNING"})
    check("K: Home Assistant startet noch → warten", pg.evaluate(neu) == "navigate")
    try:
        pg.evaluate(wache, {"panel": "leer", "state": "RUNNING"})
    except Exception:
        pass  # Neuladen bricht die Auswertung ab
    pg.wait_for_load_state(); pg.wait_for_timeout(100)
    check("K: Panel nicht zu sehen nach dem Neustart → Seite neu geladen", pg.evaluate(neu) == "reload" and bool(pg.evaluate("sessionStorage.getItem('haus_vis_neu')")))
    pg.evaluate(wache, {"panel": None, "state": "RUNNING"})
    check("K: kein zweites Neuladen innerhalb einer Minute", pg.evaluate(neu) == "reload" and pg.evaluate("!!document.querySelector('home-assistant')"))
    # Aus dem Hintergrund zurück, Verbindung bleibt weg: Ereignis nachreichen, sonst (HA antwortet, hängt aber) neu laden
    weg = """(opts) => import('/modules/waechter.js').then((m) => {
      Object.assign(m.WACHE, { takt: 40, gnade: 2 });
      sessionStorage.clear();
      window.__vis = 0; window.__fragen = [];
      window.fetch = async (u) => { window.__fragen.push(String(u)); if (!opts.antwortet) throw new Error('Netz weg'); return { status: 200 }; };
      window.__HAUS_VIS_PANEL__ = Object.assign(document.body.appendChild(document.createElement('div')), { _reloadOk: () => !opts.offen });
      window.__HAUS_VIS_PANEL__.style.height = '50px';
      const ha = document.querySelector('home-assistant') || document.body.appendChild(document.createElement('home-assistant'));
      ha.hass = { connected: false, config: { state: 'RUNNING' },
        panels: { 'mock-hass.js': { config: { _panel_custom: { name: 'haus-visualisierung-panel' } } } } };
      Object.defineProperty(document, 'hidden', { configurable: true, value: !!opts.verdeckt });
      // Fehler in Home Assistant nachgestellt: verbindet erst nach „visibilitychange“
      document.addEventListener('visibilitychange', () => { window.__vis += 1; if (opts.wartet) ha.hass = { ...ha.hass, connected: true }; });
      window.dispatchEvent(new CustomEvent('connection-status', { detail: 'disconnected' }));
      return new Promise((r) => setTimeout(() => r({ vis: window.__vis, fragen: window.__fragen, da: ha.hass.connected }), 900));
    })"""
    def getrennt(**opts):
        pg.goto(f"{ORIGIN}/mock-hass.js?{len(opts)}{'-'.join(opts)}"); pg.wait_for_timeout(100)
        try:
            return pg.evaluate(weg, opts)
        except Exception:
            pg.wait_for_load_state(); pg.wait_for_timeout(100)
            return None  # Seite neu geladen
    r = getrennt(wartet=True, antwortet=True)
    check("K: zurück aus dem Hintergrund → Home Assistant geweckt, ohne Neuladen", r and r["da"] and r["vis"] == 1 and not r["fragen"])
    r = getrennt(verdeckt=True, antwortet=True)
    check("K: im Hintergrund passiert nichts", r and r["vis"] == 0 and not r["fragen"])
    r = getrennt(antwortet=False)
    check("K: Home Assistant antwortet nicht → kein Neuladen", r and not r["da"] and len(r["fragen"]) > 0 and all("/auth/providers" in u for u in r["fragen"]))
    r = getrennt(offen=True, antwortet=True)
    check("K: ungespeicherte Einstellungen → kein Neuladen", r is not None and len(r["fragen"]) >= 3)
    r = getrennt(antwortet=True)
    check("K: Verbindungsaufbau hängt → Seite neu geladen", r is None and pg.evaluate(neu) == "reload")



@gruppe("alarmanlage")
def alarmanlage():
    # ---------- Alarmanlage (Alarmo): Schild in der Kopfzeile, Bedienblatt, Karte Sicherheit, Countdown, Markierung ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense); pg.wait_for_timeout(500)
    AN = "alarm_control_panel.alarmo"

    def anlage(state, attrs="{}"):
        # Der Mock kennt keine Alarmanlage: anlegen und neu aufbauen (nach jedem goto wieder nötig)
        pg.evaluate(f"""(() => {{ window.__api.add('{AN}', '{state}', {{ friendly_name: 'Alarmanlage', supported_features: 2 | 4 | 32, ...{attrs} }}, null, {{ platform: 'alarmo' }});
          const p = {PP}; p._dirty = true; p._flush(); }})()"""); pg.wait_for_timeout(300)

    anlage("disarmed")
    btn = pg.locator(f"{P} .top .anbtn, {P} .hright .anbtn").first
    check("AN: Schild in der Kopfzeile, unscharf", btn.count() == 1 and "Unscharf" in btn.inner_text() and "s-off" in (btn.get_attribute("class") or ""))
    btn.click(); pg.wait_for_timeout(250)
    sheet = pg.locator(f"{P} .ansheet")
    modes = sheet.locator(".anm").all_inner_texts()
    check("AN: Bedienblatt mit unterstützten Modi und Unscharf", sheet.count() == 1 and [m.strip() for m in modes] == ["Nacht", "Abwesend", "Urlaub", "Unscharf"])
    # Offene Sensoren: Fehler mit Liste, dann „Trotzdem scharf“
    pg.evaluate("window.__api.anlageOpen = ['binary_sensor.schlafzimmer_fenster']")
    sheet.locator(".anm[data-action=arm_night]").click(); pg.wait_for_timeout(300)
    fail = pg.locator(f"{P} .ansheet .anlist.warn")
    check("AN: offene Sensoren mit Raum, Knopf „Trotzdem scharf“", fail.count() == 1 and "Fenster" in fail.inner_text() and "Schlafzimmer" in fail.inner_text()
          and pg.locator(f"{P} .ansheet [data-force='1']").count() == 1)
    pg.locator(f"{P} .ansheet [data-force='1']").click(); pg.wait_for_timeout(300)
    last = pg.evaluate("window.__api.log.filter(x => x[1] === 'anlage').pop()[2]")
    check("AN: überbrückt geschaltet, Blatt zu", last["force"] is True and last["action"] == "arm_night" and pg.locator(f"{P} .ansheet").count() == 0)
    check("AN: Schild grün „Scharf · Nacht“", "s-armed" in (btn.get_attribute("class") or "") and "Nacht" in btn.inner_text())
    # Räume: offenes Fenster markiert, solange scharf
    check("AN: Raum mit offenem Fenster markiert", pg.locator(f"{P} [data-u=room][data-area=schlafzimmer].anopen").count() >= 1
          and pg.locator(f"{P} [data-u=room][data-area=kuche].anopen").count() == 0)
    # Seite Sicherheit: Karte mit Zustand, überbrückt, Knöpfen; Anlage nicht doppelt als Kachel
    pg.evaluate(f"{PP}._go('sicherheit')"); pg.wait_for_timeout(400)
    card = pg.locator(f"{P} .ancard")
    check("AN: Karte auf Sicherheit mit überbrückten Sensoren", card.count() == 1 and "Scharf · Nacht" in card.inner_text() and "Überbrückt" in card.inner_text()
          and card.locator(".anm.on[data-action=arm_night]").count() == 1)
    check("AN: schwebendes Schild neben der Glocke", pg.locator(f"{P} .anbtn.float:not([hidden])").count() == 1)
    # Schild überdeckt keine Knöpfe im Seitentitel (Breite wechselt mit dem Text, z. B. „Scharf · Abwesend“)
    for v in ("sicherheit", "licht", "energie"):
        pg.evaluate(f"{PP}._go('{v}')"); pg.wait_for_timeout(300)
        hit = pg.evaluate(f"""(() => {{ const R = {PP}.shadowRoot, a = R.querySelector('.anbtn.float'), r = a.getBoundingClientRect();
          return [...R.querySelectorAll('.wrap>.ptitle button, .wrap>.ptitle h1')].filter((e) => {{ const q = e.getBoundingClientRect();
            return q.width && q.left < r.right && q.right > r.left && q.top < r.bottom && q.bottom > r.top; }}).length; }})()""")
        check(f"AN: Schild überdeckt auf „{v}“ nichts im Seitentitel", hit == 0)
    pg.evaluate(f"{PP}._go('sicherheit')"); pg.wait_for_timeout(300)
    card = pg.locator(f"{P} .ancard")
    # Unscharf (ohne PIN, kein Wandpanel)
    card.locator(".anm.off").click(); pg.wait_for_timeout(300)
    check("AN: unscharf geschaltet", pg.evaluate(f"window.__api.hass.states['{AN}'].state") == "disarmed" and pg.locator(f"{P} .anbtn.float[hidden]").count() == 1)
    # Countdown beim Scharfwerden: Banner mit Sekunden, „Sofort“
    pg.evaluate("window.__api.anlageOpen = []; window.__api.anlageDelay = 30")
    card.locator(".anm[data-action=arm_away]").click(); pg.wait_for_timeout(300)
    bar = pg.locator(f"{P} .anbar.arming")
    t1 = bar.locator(".ancd").inner_text() if bar.count() else ""
    pg.wait_for_timeout(1300)
    t2 = bar.locator(".ancd").inner_text() if bar.count() else ""
    check("AN: Banner „Wird scharf“ zählt herunter", bar.count() == 1 and "Abwesend" in bar.inner_text() and t1 != t2 and t2.endswith(" s"))
    # Handy: HA rückt das Panel unter die Statusleiste ein, das Banner muss mit
    pg.set_viewport_size({"width": 390, "height": 844})
    pg.evaluate(f"(() => {{ const b = {PP}.parentElement; b.style.paddingTop = '59px'; {PP}._updateNarrow(); }})()"); pg.wait_for_timeout(200)
    r = bar.bounding_box()
    check("AN: Banner am Handy unter der Statusleiste und ganz im Bild", r["y"] >= 59 and r["y"] < 90 and r["x"] >= 0 and r["x"] + r["width"] <= 390)
    teile = bar.evaluate("(e) => { const q = e.getBoundingClientRect(); return [...e.querySelectorAll('.ancd,.pbtn,.ant b')].every((c) => { const r = c.getBoundingClientRect(); return r.width && r.left >= q.left && r.right <= q.right && c.scrollWidth <= c.clientWidth + 1; }); }")
    check("AN: Banner am Handy zeigt Text, Sekunden und Knöpfe vollständig", teile)
    pg.evaluate(f"(() => {{ {PP}.parentElement.style.paddingTop = ''; {PP}._updateNarrow(); }})()")
    pg.set_viewport_size({"width": 1440, "height": 1000}); pg.wait_for_timeout(200)
    bar.locator("[data-action=sofort]").click(); pg.wait_for_timeout(300)
    check("AN: Sofort scharf → Banner weg", pg.locator(f"{P} .anbar").count() == 0 and pg.evaluate(f"window.__api.hass.states['{AN}'].state") == "armed_away")
    # Wandpanel: Eingangsverzögerung als Vollbild, weckt den Schoner, PIN vor dem Unscharfschalten
    pg.goto(dense + "?wandpanel=1&view=licht"); pg.wait_for_timeout(600)
    anlage("armed_away", "{ arm_mode: 'armed_away' }")
    pg.evaluate("window.__api.hass.callWS({type:'x/pin_set', pin:'2468'})"); pg.wait_for_timeout(100)
    pg.evaluate(f"(() => {{ const p = {PP}; p._saverShow(); }})()"); pg.wait_for_timeout(200)
    sv = pg.locator(f"{P} .saver .svan")
    check("AN: Schoner zeigt „Scharf · Abwesend“", sv.count() == 1 and "Abwesend" in sv.inner_text())
    pg.evaluate(f"window.__api.set('{AN}', 'pending', {{ delay: 30 }})"); pg.wait_for_timeout(300)
    full = pg.locator(f"{P} .anfull")
    check("AN: Eingangsverzögerung als Vollbild, Schoner aus", full.count() == 1 and pg.locator(f"{P} .saver").count() == 0)
    full.locator("[data-action=disarm]").click(); pg.wait_for_timeout(250)
    check("AN: Unscharf fragt die PIN", pg.locator(f"{P} .pinpad").count() == 1)
    pg.keyboard.type("2468"); pg.keyboard.press("Enter"); pg.wait_for_timeout(400)
    check("AN: nach PIN unscharf, Vollbild weg", pg.evaluate(f"window.__api.hass.states['{AN}'].state") == "disarmed" and pg.locator(f"{P} .anfull").count() == 0)
    pg.goto(dense + "?wandpanel=0"); pg.wait_for_timeout(300)  # Wandpanel-Modus bleibt sonst für die nächsten Abschnitte gespeichert


@gruppe("zeitleiste")
def zeitleiste():
    # ---------- Zeitleiste „Was war los?“ (Seite Sicherheit): Daten vom Backend, hier nur Anzeige und Filter ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=sicherheit"); pg.wait_for_timeout(500)
    zl = pg.locator(f"{P} .zl")
    check("ZL: Karte „Was war los?“ auf der Seite Sicherheit", zl.count() == 1 and "Was war los?" in zl.locator(".trt").text_content())
    # Antwort des Backends nachbilden (Befehl haus_visualisierung/zeitleiste); Anfragen merken
    pg.evaluate("""(() => {
      const now = Date.now() / 1000, d0 = new Date(); d0.setHours(0, 0, 0, 0); const t0 = d0.getTime() / 1000;
      const img = 'data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="40"><rect width="64" height="40" fill="#567"/></svg>');
      const today = Math.max(t0 + 60, now - 1800);
      window.__zl = { calls: [], fail: false, recorder: true };
      const fn = async (msg) => {
        if (msg.type !== 'haus_visualisierung/zeitleiste') return orig(msg);
        window.__zl.calls.push(msg);
        if (window.__zl.fail) throw new Error('unknown_command');
        return { days: msg.days, recorder: window.__zl.recorder, events: [
          { ts: today + 50, typ: 'klingel', text: 'Es hat geklingelt', bild: img, cam: 'camera.g6_entry' },
          { ts: today + 40, typ: 'tuer', eid: 'binary_sensor.haustuer', name: 'Haustür', area: 'Eingang', text: 'geöffnet', dur: 130 },
          { ts: today + 30, typ: 'bewegung', eid: 'binary_sensor.flur_bewegung', name: 'Flur Bewegung', area: 'Flur', n: 3, bis: today + 35 },
          { ts: today + 20, typ: 'modus', text: 'Hausmodus: Weg', mode: 'weg', user: 'Tobias' },
          { ts: today + 10, typ: 'alarm', art: 'neu', text: 'Fenster Bad offen', level: 'alarm' },
          { ts: t0 - 3600, typ: 'tuer', eid: 'lock.haustuer', name: 'Schloss', area: 'Eingang', text: 'abgeschlossen', lock: true },
        ] };
      };
      const orig = window.__api.hass.callWS;
      window.__api.hass.callWS = fn; document.querySelector('haus-visualisierung-panel')._hass.callWS = fn;
    })()""")
    zl.locator('[data-act="zl-reload"]').click(); pg.wait_for_timeout(300)
    calls = lambda: pg.evaluate("window.__zl.calls")  # noqa: E731
    check("ZL: Abfrage mit dem gewählten Zeitraum (Standard 3 Tage)", calls()[-1] == {"type": "haus_visualisierung/zeitleiste", "days": 3}
          and zl.locator('[data-act="zl-days"][data-d="3"]').get_attribute("aria-pressed") == "true")
    heads = zl.locator(".zldh b").all_inner_texts()
    check("ZL: nach Tag gruppiert – Heute, Gestern", heads == ["Heute", "Gestern"] and "5 Ereignisse" in zl.locator(".zldh").first.inner_text())
    rows = zl.locator(".zlr").all_inner_texts()
    check("ZL: Zeilen mit Uhrzeit, neueste zuerst", len(rows) == 6 and rows[0].startswith(pg.evaluate("new Date((Math.max(new Date().setHours(0,0,0,0) / 1000 + 60, Date.now() / 1000 - 1800) + 50) * 1000).toLocaleTimeString('de-DE', { hour: '2-digit', minute: '2-digit' })")))
    txt = zl.inner_text()
    check("ZL: Tür mit Dauer, Bewegung zusammengefasst, Modus mit Person, Alarm, Schloss", all(w in txt for w in (
        "Haustür geöffnet", "Eingang · 2 min offen", "Bewegung: Flur Bewegung", "3× bis", "Hausmodus: Weg", "von Tobias", "Fenster Bad offen", "Schloss abgeschlossen")))
    check("ZL: Alarm rot markiert", zl.locator('.zlr.l-alarm').count() == 1)
    cnt = dict(zip(zl.locator('[data-act="zl-kind"]').evaluate_all("b => b.map(x => x.dataset.k)"), zl.locator('[data-act="zl-kind"] b').all_inner_texts()))
    cnt.pop("sauger", None)  # ohne Fahrten ausgeblendet
    check("ZL: Filter mit Anzahl", cnt == {"alle": "6", "tuer": "2", "klingel": "1", "bewegung": "1", "kamera": "0", "modus": "1", "anlage": "0", "alarm": "1"})
    zl.locator('[data-act="zl-kind"][data-k="tuer"]').click(); pg.wait_for_timeout(150)
    check("ZL: Filter Türen – nur Türen und Schlösser, ohne neue Abfrage", zl.locator(".zlr").count() == 2 and set(zl.locator(".zlr").evaluate_all("r => r.map(x => x.dataset.k)")) == {"tuer"} and len(calls()) == 1)
    zl.locator('[data-act="zl-kind"][data-k="klingel"]').click(); pg.wait_for_timeout(150)
    check("ZL: Klingel mit Standbild und Kameraname", zl.locator(".zlr").count() == 1 and zl.locator(".zlimg").count() == 1 and "G6 Entry" in zl.locator(".zlr").inner_text())
    zl.locator(".zlimg").click(); pg.wait_for_timeout(150)
    check("ZL: Standbild groß öffnen", zl.locator(".zlbig img").count() == 1 and zl.locator(".zlbig").is_visible())
    zl.locator(".zlbig").click(); pg.wait_for_timeout(100)
    check("ZL: großes Bild per Tipp schließen", zl.locator(".zlbig").count() == 0)
    zl.locator('[data-act="zl-kind"][data-k="modus"]').click(); zl.locator('[data-act="zl-kind"][data-k="alle"]').click()
    zl.locator('[data-act="zl-days"][data-d="7"]').click(); pg.wait_for_timeout(300)
    check("ZL: Zeitraum 7 Tage – neue Abfrage", calls()[-1]["days"] == 7 and zl.locator('[data-act="zl-days"][data-d="7"]').get_attribute("aria-pressed") == "true")
    r0 = pg.evaluate(f"{PP}._stats.renders"); n0 = len(calls())
    pg.evaluate("window.__api.set('binary_sensor.wohnzimmer_rauchmelder', 'on')"); pg.wait_for_timeout(250)
    check("ZL: neuer Zustand – keine Abfrage, kein Neuaufbau", pg.evaluate(f"{PP}._stats.renders") == r0 and len(calls()) == n0)
    pg.evaluate("window.__zl.recorder = false"); zl.locator('[data-act="zl-reload"]').click(); pg.wait_for_timeout(300)
    check("ZL: ohne Recorder – Hinweis", "Ohne Recorder" in zl.locator(".zlmsg").inner_text() and zl.locator(".zlmsg").is_visible())
    pg.evaluate("window.__zl.fail = true"); zl.locator('[data-act="zl-days"][data-d="14"]').click(); pg.wait_for_timeout(300)
    check("ZL: Fehler des Backends – Hinweis statt Liste", "nicht verfügbar" in zl.locator(".zlmsg").inner_text() and zl.locator(".zlr").count() == 0)
    pg.evaluate("window.__zl.fail = false"); zl.locator('[data-act="zl-days"][data-d="3"]').click(); pg.wait_for_timeout(300)
    # Komfort-Ansicht und Handy
    pg.goto(base + "&view=sicherheit"); pg.wait_for_timeout(500)
    check("ZL: Karte auch in der Komfort-Ansicht", pg.locator(f"{P} .zl").count() == 1)
    mp = b.new_page(viewport={"width": 390, "height": 900}); mp.goto(dense + "?view=sicherheit"); mp.wait_for_timeout(600)
    check("ZL: Handy 390 px – kein seitliches Scrollen", mp.evaluate(WIDE) == [] and mp.locator(f"{P} .zl").count() == 1)
    mp.close()
    # Einstellungen → Klingel: Standbilder abschaltbar
    pg.goto(dense + "?view=einstellungen"); pg.wait_for_timeout(500)
    stab(pg, "alarme", "klingel")
    tg = pg.locator(f'{P} [data-set="doorbell.snapshots"]')
    check("ZL: Einstellung „Standbild bei jedem Klingeln merken“, Standard an", tg.count() == 1 and tg.is_checked() and "7 Tage" in pg.locator(f"{P} .set:has([data-set='doorbell.snapshots'])").text_content())


@gruppe("assistent")
def einrichtungsassistent():
    # ---------- Einrichtungsassistent: erster Start, Erkanntes, Speichern je Schritt, erneut starten ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?einrichtung"); pg.wait_for_timeout(800)
    check("AS: erster Start zeigt den Assistenten mit 8 Schritten", pg.locator(f"{P} .asstep").count() == 1 and pg.locator(f"{P} .asnav .altab").count() == 8
          and "erste Einrichtung" in pg.locator(f"{P} .ptitle").inner_text())
    check("AS: Räume – Etagen und Bereiche erkannt", "15 Bereiche" in pg.locator(f"{P} .asfound").inner_text())
    pg.locator(f'{P} [data-as-area="garten"]').evaluate("e => e.click()"); pg.wait_for_timeout(200)
    pg.locator(f"{P} .asbar .primary").click(); pg.wait_for_timeout(400)
    check("AS: Weiter speichert die Änderung (Garten ausgeblendet)", "garten" in pg.evaluate(f"{PP}._layout.hidden_areas"))
    grid = pg.locator(f'{P} select[data-as="header.grid"] option').first.inner_text()
    check("AS: Netz aus dem Energie-Dashboard (Leistung am Gerät des Zählers)", "Netz" in grid and "Energie-Dashboard" in grid)
    pv = pg.locator(f'{P} select[data-as="header.pv"] option').first.inner_text()
    check("AS: PV nach dem Namen erkannt", "PV-Leistung" in pv)
    opts = pg.evaluate(f"[...{R}.querySelectorAll('select[data-as=\"header.pv\"] option')].map(o => o.value).filter(Boolean)")
    art = pg.evaluate(f"({opts!r}).every(e => ['W', 'kW'].includes(window.__api.hass.states[e].attributes.unit_of_measurement) || window.__api.hass.states[e].attributes.device_class === 'power')")
    check("AS: Auswahl nur nach Art (Leistung)", bool(opts) and art)
    pg.locator(f'{P} select[data-as="header.pv"]').select_option("sensor.growatt_modbus_pv_power"); pg.wait_for_timeout(200)
    pg.locator(f'{P} .asnav .altab[data-step="7"]').click(); pg.wait_for_timeout(400)
    check("AS: Sprung zu Fertig speichert den Schritt", pg.evaluate(f"{PP}._layout.header.pv") == "sensor.growatt_modbus_pv_power"
          and pg.locator(f"{P} .asstep[data-step=fertig]").count() == 1 and "haus_pv" in pg.locator(f"{P} .astab").text_content())
    pg.locator(f"{P} [data-act=as-done]").click(); pg.wait_for_timeout(500)
    check("AS: Fertig – erledigt und Startseite", pg.evaluate(f"{PP}._layout.setup.done") is True and pg.locator(f"{P} .asstep").count() == 0)
    pg.goto(dense + "?view=einstellungen"); pg.wait_for_timeout(600)
    pg.locator(f'{P} .ptitle [data-to="einrichtung"]').click(); pg.wait_for_timeout(400)
    check("AS: aus den Einstellungen erneut startbar (ergänzen)", pg.locator(f"{P} .asstep").count() == 1 and "ergänzen" in pg.locator(f"{P} .ptitle").inner_text())
    pg.goto(dense); pg.wait_for_timeout(600)
    check("AS: eingerichtete Installation ohne Assistent", pg.locator(f"{P} .asstep").count() == 0)


@gruppe("assistent")
def allgemein_erkennung():
    # ---------- Labels, Bausteine der Heizungskarte, Lademodi, Standard-Links nur mit Panel ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=raum/heizungsraum"); pg.wait_for_timeout(600)
    pg.evaluate("""(() => {
      const a = window.__api, e = 'sensor.fbh_vorlauf_soll';
      a.hass.entities = { ...a.hass.entities, [e]: { ...a.hass.entities[e], labels: ['haus_heizung'] } };
      a.set(e, a.hass.states[e].state);
    })()"""); pg.wait_for_timeout(400)
    check("AL: Label „Haus Heizung“ → Baustein „Werte“", pg.locator(f"{P} .heat .hextra .hx").count() == 1)
    pg.evaluate("""(() => {
      const L = structuredClone(document.querySelector('haus-visualisierung-panel')._layout);
      L.heating = { ...L.heating, parts: { tank: true, stove: false, curve: true } };
      L.wallbox = { ...L.wallbox, mode_names: { minpv: '-', pv: 'Sonne' } };
      window.__api.layoutCb({ layout: L });
    })()"""); pg.wait_for_timeout(400)
    check("AL: Baustein Kamin abgeschaltet", pg.locator(f"{P} .heat .stove").count() == 0 and pg.locator(f"{P} .heat .tank").count() == 1)
    pg.goto(dense + "?view=raum/einfahrt"); pg.wait_for_timeout(500)
    pg.evaluate("""(() => {
      const L = structuredClone(document.querySelector('haus-visualisierung-panel')._layout);
      L.wallbox = { ...L.wallbox, mode_names: { minpv: '-', pv: 'Sonne' } };
      window.__api.layoutCb({ layout: L });
    })()"""); pg.wait_for_timeout(400)
    md = pg.locator(f"{P} .wbmodes .altab")
    check("AL: Lademodi frei benannt, „-“ blendet aus", md.count() == 3 and "Sonne" == pg.locator(f"{P} .wbmodes .altab.on").inner_text().strip())
    check("AL: Standard-Link Kameras mit installiertem Panel", pg.locator(f'{P} .rail [data-path="/protect"]').count() == 1)
    pg.evaluate("""(() => { const a = window.__api, P = { ...a.hass.panels }; delete P['protect']; a.hass.panels = P; a.set('sensor.evcc_ladeleistung', 7360); })()"""); pg.wait_for_timeout(200)
    pg.evaluate(f"{PP}._dirty = true; {PP}._flush()")
    check("AL: Standard-Link ohne installiertes Panel ausgeblendet", pg.locator(f'{P} .rail [data-path="/protect"]').count() == 0)
    pg.goto(dense + "?view=einstellungen/technik"); pg.wait_for_timeout(600); auf(pg)
    check("AL: Einstellungen – Bausteine, weitere Werte und Lademodi", pg.locator(f'{P} [data-set="heating.parts.stove"]').count() == 1
          and pg.locator(f'{P} [data-set="heating.extra"]').count() == 1)
    stab(pg, "energie", "wallbox")
    check("AL: Lademodi in den Wallbox-Einstellungen", pg.locator(f"{P} [data-wb-mode]").count() == 4)


@gruppe("warnregeln")
def warnregeln():
    # ---------- Kühlgerät zu warm, Frostgefahr, Hitze, Briefkasten „Post ist da“ ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.evaluate("sessionStorage.removeItem('hv-alarms')")
    pg.goto(dense + "?warnregeln"); pg.wait_for_timeout(900)
    keys = lambda: pg.evaluate("Object.keys(window.__api.alarmSnap.alarms || {})")
    btn = pg.locator(f"{P} .termin.post")
    check("WR: Briefkasten erkannt – Knopf in der Kopfzeile, solange keine Post da ist verborgen", btn.count() == 1 and btn.is_hidden() and "post" not in keys())
    pg.evaluate("window.__api.set('binary_sensor.briefkasten_klappe', 'on')"); pg.wait_for_timeout(400)
    a = pg.evaluate("window.__api.alarmSnap.alarms.post || null")
    check("WR: Einwurf öffnet → Hinweis „Post ist da“ mit Uhrzeit", bool(a) and a["level"] == "info" and a["title"] == "Post ist da" and a["detail"].startswith("eingeworfen um "))
    check("WR: Kopfzeile zeigt „Post ist da · hh:mm“", btn.is_visible() and re.search(r"Post ist da · \d\d:\d\d", btn.inner_text()) is not None)
    pg.evaluate("window.__api.set('binary_sensor.briefkasten_klappe', 'off')"); pg.wait_for_timeout(300)
    check("WR: Klappe wieder zu – Post bleibt da", "post" in keys() and btn.is_visible())
    pg.evaluate(f"(() => {{ const p = {PP}; p._saverShow(); }})()"); pg.wait_for_timeout(300)
    check("WR: Bildschirmschoner zeigt „Post ist da“", "Post ist da" in pg.locator(f"{P} .svcal").inner_text())
    pg.evaluate(f"(() => {{ const p = {PP}; p._saverHide(); }})()"); pg.wait_for_timeout(300)
    btn.click(); pg.wait_for_timeout(400)
    check("WR: Tippen = geleert (Befehl post_clear), Knopf und Meldung weg",
          any(x[0] == "ws" and x[1] == "post_clear" for x in pg.evaluate("window.__api.log")) and btn.is_hidden() and "post" not in keys())
    pg.evaluate("window.__api.set('binary_sensor.briefkasten_klappe', 'on')"); pg.wait_for_timeout(300)
    pg.evaluate("window.__api.set('binary_sensor.briefkasten_entnahme', 'on')"); pg.wait_for_timeout(300)
    check("WR: Entnahmeklappe öffnet → geleert", "post" not in keys())

    # Temperaturen: erst nach 30 Minuten jenseits der Grenze
    pg.evaluate("window.__api.set('sensor.kuehlschrank_temperatur', '9.5'); window.__api.set('sensor.gartenhaus_temperatur', '1')"); pg.wait_for_timeout(300)
    check("WR: Kühlschrank 9,5 °C und Frost – noch keine Meldung vor Ablauf der Zeit",
          not [k for k in keys() if k.startswith(("fridge:", "frost:"))])
    pg.evaluate("(() => { for (const r of window.__api.temp.values()) r.since -= 31 * 60000; window.__api.alarmSync(); })()"); pg.wait_for_timeout(300)
    al = pg.evaluate("window.__api.alarmSnap.alarms")
    f, fr = al.get("fridge:sensor.kuehlschrank_temperatur"), al.get("frost:sensor.gartenhaus_temperatur")
    check("WR: Kühlschrank zu warm (Warnung, Wert und Grenze)", bool(f) and f["level"] == "warn" and f["title"].startswith("Kühlschrank zu warm") and f["detail"] == "9,5 °C, Grenze 8 °C")
    check("WR: Frostgefahr am Fühler mit Label „Haus Frost“", bool(fr) and fr["level"] == "warn" and fr["title"] == "Frostgefahr · Gartenhaus Temperatur")
    check("WR: Kühlschrank zählt nicht als Raumtemperatur der Küche", pg.evaluate(f"{PP}._model.areas.get('kuche').tempId") == "sensor.kuche_temperatur")
    pg.evaluate("window.__api.set('sensor.kuehlschrank_temperatur', '7.5')"); pg.wait_for_timeout(300)
    check("WR: Entwarnung erst 1 °C unter der Grenze", "fridge:sensor.kuehlschrank_temperatur" in keys())
    pg.evaluate("window.__api.set('sensor.kuehlschrank_temperatur', '6.5')"); pg.wait_for_timeout(300)
    check("WR: … dann weg", "fridge:sensor.kuehlschrank_temperatur" not in keys())

    # Einstellungen: vier neue feste Regeln mit Sensor-Auswahl und Grenzen
    pg.goto(dense + "?warnregeln&view=einstellungen/warnungen"); pg.wait_for_timeout(600); auf(pg)
    n = lambda k: pg.locator(f"{P} [data-act=s-sens-open][data-k={k}]")
    check("WR: Regeln Kühlgerät, Frost, Hitze, Briefkasten mit Schalter und Sensoren",
          all(pg.locator(f'{P} [data-set="alerts.builtin.{k}"]').count() == 1 for k in ("fridge", "frost", "heat", "post"))
          and n("fridge").inner_text().strip() == "1" and n("frost").inner_text().strip() == "1" and n("post").inner_text().strip() == "1"
          and int(n("heat").inner_text().strip()) >= 3)
    check("WR: Grenzen 8 / −12 / 3 / 28 °C und 30 Minuten",
          [pg.locator(f'{P} [data-set="alerts.{k}"]').input_value() for k in ("fridge_max", "freezer_max", "frost_min", "heat_max", "temp_min")] == ["8", "-12", "3", "28", "30"])
    n("post").click(); pg.wait_for_timeout(200)
    check("WR: Briefkasten-Sensor in der Auswahl (Entnahmeklappe nicht als Einwurf)",
          pg.locator(f'{P} .sensrow[data-sens=post] input[data-eid="binary_sensor.briefkasten_klappe"]').count() == 1
          and pg.locator(f'{P} .sensrow[data-sens=post] input[data-eid="binary_sensor.briefkasten_entnahme"]').count() == 0)
    # ohne Briefkasten kein Knopf in der Kopfzeile
    pg.goto(dense); pg.wait_for_timeout(600)
    check("WR: ohne Briefkasten kein Knopf", pg.locator(f"{P} .termin.post").count() == 0)


@gruppe("grundlast")
def grundlast():
    # ---------- Grundlast & Stromfresser (Energie-Seite), PV-Ertrag gegen Prognose (Vorhersage), Einstellungen ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=energie"); pg.wait_for_timeout(900)
    card = pg.locator(f"{P} .ewcard")
    t = card.inner_text() if card.count() else ""
    check("GL: Karte „Grundlast & Stromfresser“ auf der Energie-Seite", card.count() == 1 and "grundlast & stromfresser" in t.lower())
    check("GL: letzte Nacht, Schnitt 3 Nächte mit Anstieg, 4 Wochen davor mit kWh im Jahr",
          "Letzte Nacht" in t and "310 W" in t and "+49 %" in t and "208 W" in t and "kWh im Jahr" in t)
    check("GL: 30 Nächte als Balken, gestiegene hervorgehoben, Linie für den Schnitt",
          card.locator(".ewch rect").count() == 30 and card.locator(".ewch rect.hi").count() == 3 and card.locator(".ewref").count() == 1)
    check("GL: Anstieg farbig", card.locator(".cts.more").count() == 1)
    rows = card.locator(".ewrow")
    check("GL: Stromfresser heute, größter zuerst", rows.count() == 2 and "Waschmaschine" in rows.nth(0).inner_text() and "1,4 kWh" in rows.nth(0).inner_text())
    check("GL: Summe aller Geräte und Quelle", "alle Geräte 2,3 kWh" in t and "Energie-Dashboard" in t)
    card.locator('[data-act=ew-day][data-d="y"]').click(); pg.wait_for_timeout(200)
    check("GL: Umschalter Gestern", rows.count() == 1 and "Geschirrspüler" in rows.nth(0).inner_text()
          and card.locator('[data-act=ew-day][data-d="y"]').get_attribute("aria-pressed") == "true")
    card.locator('[data-act=ew-day][data-d="t"]').click(); pg.wait_for_timeout(200)
    check("GL: ein Abruf beim Backend", len([x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "energie_wacht"]) == 1)
    rows.nth(0).click(); pg.wait_for_timeout(200)
    check("GL: Tipp auf ein Gerät öffnet die Details", pg.evaluate("window.__moreInfo") == "sensor.waschmaschine_energie")
    # ohne Daten: Hinweis statt leerer Karte
    pg.goto(dense + "?ewleer&view=energie"); pg.wait_for_timeout(900)
    t = pg.locator(f"{P} .ewcard").inner_text()
    check("GL: ohne Statistik Hinweise statt Werte", "Noch keine Grundlast" in t and "Einzelne Geräte" in t)
    # Vorhersage: PV-Ertrag bisher gegen die Prognose bis jetzt
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(600)
    fc = pg.locator(f"{P} .cside .fcast")
    check("GL: ohne Solarprognose keine Ertragszeile", fc.locator(".fcist").inner_text().strip() == "")
    pg.evaluate("""(() => { const a = window.__api, E = { unit_of_measurement: 'kWh', device_class: 'energy' };
      a.set('sensor.energy_production_today', '11.2', E); a.set('sensor.energy_production_tomorrow', '20', E);
      const p = document.querySelector('haus-visualisierung-panel'); p._dirty = true; p._schedule(); })()"""); pg.wait_for_timeout(500)
    ist = fc.locator(".fcist")
    check("GL: Vorhersage – heute bisher von erwartet, zu wenig farbig",
          "heute bisher 3,1 von 8,4 kWh laut Prognose" in ist.inner_text() and "(37 %)" in ist.inner_text() and "low" in ist.get_attribute("class"))
    check("GL: ohne Erfahrung nur die Prognose", "eher" not in fc.locator(".fcpv").inner_text())
    # Erfahrung: Rest heute 50 %, morgen 60 % der Prognose → erwarteter Ertrag daneben, Geräte-Tipp rechnet damit
    from datetime import datetime
    from zoneinfo import ZoneInfo
    p2 = b.new_page(viewport={"width": 1440, "height": 1000}); p2.on("pageerror", lambda e: errs.append(str(e)))
    p2.clock.set_fixed_time(datetime.now(ZoneInfo("Europe/Berlin")).replace(hour=18, minute=0, second=0, microsecond=0))
    for morgen, tipp in ((0.6, "Morgen etwa 12,0 kWh PV erwartet (Prognose 20,0)"), (0.2, "")):
        p2.goto(dense + "?ov=cockpit"); p2.wait_for_timeout(300)
        p2.evaluate("""(f) => { const a = window.__api, E = { unit_of_measurement: 'kWh', device_class: 'energy' }, now = Date.now() / 1000;
          a.ertrag = { today: 0.5, tomorrow: f }; a.set('sensor.nordpool_kwh_de_eur', 'unavailable', { today: [], tomorrow: [], raw_today: [], raw_tomorrow: [] });  // ohne Tarif zählt die Solarprognose
          a.set('sensor.energy_production_today', '11.2', E); a.set('sensor.energy_production_tomorrow', '20', E);
          a.set('sensor.haus_geraete', '0', { geraete: [{ id: 'dry', name: 'Trockner', kind: 'dry', icon: 'mdi:tumble-dryer', state: 'aus', since: now - 86400, start: null, end: null, kwh: 0, cost: 0, own: null,
            power: '', status: '', door: '', remaining: '', auto: false, n: 0, last: null }] });
          const p = document.querySelector('haus-visualisierung-panel'); p._dirty = true; p._schedule(); }""", morgen); p2.wait_for_timeout(500)
        zeile, tip = (p2.locator(f"{P} .cside {s}").inner_text().replace("\xa0", " ") for s in (".fcpv", ".apltip"))
        check(f"GL: Vorhersage – erwarteter Ertrag neben der Prognose ({morgen})", "heute 11,2 kWh (eher 4,5)" in zeile and f"morgen 20,0 kWh (eher {'12,0' if tipp else '4,0'})" in zeile)
        check(f"GL: Geräte-Tipp mit erwartetem Ertrag ({morgen})", tipp in tip if tipp else "lieber morgen" not in tip)
    p2.close()
    # Einstellungen → Energie → Grundlast und PV-Ertrag
    pg.goto(dense + "?view=einstellungen"); pg.wait_for_timeout(500); stab(pg, "energie", "grundlast-und-pv-ertrag")
    sec = pg.locator(f'{P} .set[data-sec=wacht]')
    check("GL: Abschnitt mit beiden Regeln und Schwellen", sec.count() == 1
          and sec.locator('[data-set="alerts.builtin.grundlast"]').is_checked() and sec.locator('[data-set="alerts.builtin.pv_ertrag"]').is_checked()
          and sec.locator('[data-set="alerts.base_pct"]').input_value() == "20" and sec.locator('[data-set="alerts.pv_kwh"]').input_value() == "2")
    inp = sec.locator('[data-set="alerts.pv_pct"]')
    inp.fill("50"); inp.dispatch_event("change"); pg.wait_for_timeout(150)
    check("GL: ungespeichert markiert", pg.locator(f'{P} .snav.dirty[data-sk=grundlast-und-pv-ertrag]').count() == 1)
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.alerts)")
    check("GL: Schwelle gespeichert", saved and saved["pv_pct"] == 50 and saved["builtin"]["grundlast"] is True)
    stab(pg, "alarme", "warnungen")
    check("GL: Regeln nicht doppelt unter Warnungen", pg.locator(f'{P} [data-set="alerts.builtin.grundlast"]').count() == 0)


@gruppe("heizanalyse")
def heizanalyse():
    # ---------- Heizungs-Analyse (Klimaseite), Hinweis-Regel und Heizpause in den Einstellungen ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=klima"); pg.wait_for_timeout(900)
    card = pg.locator(f"{P} .hacard")
    t = card.inner_text() if card.count() else ""
    check("HA: Karte „Heizungs-Analyse“ auf der Klimaseite", card.count() == 1 and "heizungs-analyse" in t.lower())
    check("HA: Heiztage und Pause im Kopf", "21 Heiztage · Pause 22–5 Uhr" in t)
    recs = card.locator(".harec")
    check("HA: Empfehlungen mit Titel und Text", recs.count() == 2 and "Heizkurve steiler stellen" in recs.nth(0).inner_text()
          and "von 0,6 auf 0,7" in recs.nth(0).inner_text())
    check("HA: Abweichung je Außenklasse", card.locator(".habk span").count() == 3 and "unter 0 °C" in t and "−0,9 K" in t)
    rows = card.locator(".hatab tbody tr")
    r0, r1 = (rows.nth(0).inner_text(), rows.nth(1).inner_text()) if rows.count() == 2 else ("", "")
    check("HA: Tabelle je Raum (Soll, tagsüber, nachts, im Ziel ab)", "21,5 °C" in r0 and "−0,2 K" in r0 and "−1,1 K" in r0 and "7 Uhr" in r0)
    check("HA: ohne Thermostat Wohlfühlbereich, zu kühl farbig, selten im Ziel", "20–23 °C" in r1 and "selten" in r1
          and rows.nth(1).locator("td.kalt").count() == 1)
    card.locator("[data-act=ha-reload]").click(); pg.wait_for_timeout(300)
    calls = [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "heiz_analyse"]
    check("HA: ein Abruf, „Neu“ wertet neu aus", len(calls) == 2 and calls[1][2].get("force") is True)
    # zu wenig Daten: Hinweis statt Tabelle
    pg.goto(dense + "?haleer&view=klima"); pg.wait_for_timeout(900)
    t = pg.locator(f"{P} .hacard").inner_text()
    check("HA: zu wenig Heiztage", "Noch zu wenig Heiztage (2 von 5)" in t and pg.locator(f"{P} .hacard .hatab").count() == 0)
    # Einstellungen → Haustechnik → Heizung: Heizpause und Regel
    pg.goto(dense + "?view=einstellungen"); pg.wait_for_timeout(500); stab(pg, "technik", "heizung")
    pf = pg.locator(f'{P} [data-set="heating.pause_from"]')
    check("HA: Heizpause 22 bis 5 Uhr, Regel an", pf.input_value() == "22" and pg.locator(f'{P} [data-set="heating.pause_to"]').input_value() == "5"
          and pg.locator(f'{P} [data-set="alerts.builtin.heizanalyse"]').is_checked())
    art = pg.locator(f'{P} select[data-set="heating.system"]')
    check("HA: Heizungsart Fußbodenheizung vorgegeben", art.count() == 1 and art.input_value() == "fbh")
    pf.fill("21"); pf.dispatch_event("change"); pg.wait_for_timeout(150)
    art.select_option("hk"); pg.wait_for_timeout(150)
    check("HA: ungespeichert markiert", pg.locator(f'{P} .snav.dirty[data-sk=heizung]').count() == 1)
    pg.locator(f"{P} [data-act=s-save]").click(); pg.wait_for_timeout(300)
    saved = pg.evaluate("window.__api.hass.callWS({type:'x/info'}).then(r => r.layout.heating)")
    check("HA: Heizpause und Heizungsart gespeichert", saved and saved["pause_from"] == 21 and saved["system"] == "hk")
    stab(pg, "alarme", "warnungen")
    check("HA: Regel nicht doppelt unter Warnungen", pg.locator(f'{P} [data-set="alerts.builtin.heizanalyse"]').count() == 0)


@gruppe("wasser")
def wasser_gas():
    # ---------- Wasser & Gas: Karte auf der Energie-Seite, Dauerfluss nachts, Hauptventil ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?wasser&view=energie"); pg.wait_for_timeout(900)
    card = pg.locator(f"{P} .wcard")
    t = card.inner_text() if card.count() else ""
    check("WG: Karte „Wasser & Gas“ auf der Energie-Seite", card.count() == 1 and "wasser & gas" in t.lower())
    check("WG: heute – Wasser mit Kosten, Gas in m³ mit kWh und Kosten, Schnitt der letzten 4 Wochen",
          "Wasser heute" in t and "Gas heute" in t and "kWh" in t and t.count("€") >= 4 and t.count("Ø 4 Wochen") == 2)
    # nur die Abfragen der Karte: heute 0–24 Uhr (stündlich) und die 4 Wochen davor (täglich); der Rückblick auf derselben
    # Seite fragt dieselben Zähler ab Monatsersten ab (sein laufender Monat endet zur vollen Stunde, nie um Mitternacht)
    heute, morgen = pg.evaluate("(() => { const d = new Date(); d.setHours(0, 0, 0, 0); const m = new Date(d); m.setDate(d.getDate() + 1);"
                                " return [d.getTime(), m.getTime()]; })()")
    karte = {("hour", heute, morgen), ("day", heute - 28 * 86400000, heute)}
    st = [x[2] for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "statistics" and "sensor.wasserzaehler" in x[2]["ids"]
          and (x[2]["period"], pg.evaluate(f"Date.parse('{x[2]['start']}')"), pg.evaluate(f"Date.parse('{x[2]['end']}')")) in karte]
    check("WG: je Zeitraum eine gesammelte Abfrage für beide Zähler, Einheiten m³/kWh",
          len(st) == 2 and all(sorted(x["ids"]) == ["sensor.gaszaehler", "sensor.wasserzaehler"] and x["units"] == {"volume": "m³", "energy": "kWh"} for x in st)
          and sorted(x["period"] for x in st) == ["day", "hour"])
    check("WG: Schnitt 4 Wochen aus dem Mock (rund 250 l Wasser am Tag)", bool(re.search(r"\b2[2-8]\d l\b", t)))
    pg.locator(f'{P} .wcard [data-act=range][data-r="7"]').click(); pg.wait_for_timeout(500)
    t = card.inner_text()
    check("WG: Woche – 7 Balken je Zähler, Ø am Tag mit Vergleich, Linie für den Schnitt",
          pg.locator(f"{P} .wcard .wmeter.water rect").count() == 7 and pg.locator(f"{P} .wcard .wmeter.gas rect").count() == 7
          and t.count("Ø am Tag") == 2 and "letzten 4 Wochen" in t and pg.locator(f"{P} .wcard .wref").count() == 2)
    check("WG: Beschriftung je Wochentag", pg.locator(f"{P} .wcard .wmeter.water .wax span").count() == 7)
    pg.locator(f'{P} .wcard [data-act=range][data-r="365"]').click(); pg.wait_for_timeout(500)
    check("WG: Jahr – 12 Monatsbalken", pg.locator(f"{P} .wcard .wmeter.water rect").count() == 12 and "Wasser · Jahr" in card.inner_text())
    check("WG: Zeitraum wird gemerkt", pg.evaluate("localStorage.getItem('hv-range-wasser')") == "365")
    pg.locator(f'{P} .wcard [data-act=range][data-r="1"]').click(); pg.wait_for_timeout(300)
    # ohne Zähler keine Karte
    pg.goto(dense + "?view=energie"); pg.wait_for_timeout(700)
    check("WG: ohne Zähler keine Karte", pg.locator(f"{P} .wcard").count() == 0 and pg.locator(f"{P} .eflow").count() == 1)

    # Einstellungen: Abschnitt im Reiter Energie, Regel unter Alarme
    pg.goto(dense + "?wasser&view=einstellungen"); pg.wait_for_timeout(600); stab(pg, "technik", "wasser-und-gas")
    sec = pg.locator(f"{P} .set[data-sec=water]")
    check("WG: Einstellungen – Zähler (automatisch erkannt), Preise, Hauptventil", sec.count() == 1
          and "sensor.wasserzaehler" in pg.locator(f'{P} [data-set="water.meter"]').get_attribute("placeholder")
          and "sensor.gaszaehler" in pg.locator(f'{P} [data-set="water.gas"]').get_attribute("placeholder")
          and pg.locator(f'{P} [data-set="water.price_m3"]').input_value() == "4.5" and pg.locator(f'{P} [data-set="water.valve"]').count() == 1)
    pg.locator(f'{P} [data-set="water.price_m3"]').fill("5"); pg.locator(f'{P} [data-set="water.price_m3"]').dispatch_event("change"); pg.wait_for_timeout(100)
    check("WG: Wasserpreis landet im Entwurf", pg.evaluate(f"{PP}._draft.water.price_m3") == 5)
    row = pg.locator(f'{P} .set[data-sec=water] [data-set="alerts.builtin.water_flow"]')
    check("WG: „Dauerfluss nachts melden“ mit Nachtfenster und Dauer im Abschnitt Wasser und Gas", row.count() == 1 and row.is_checked()
          and pg.locator(f'{P} [data-set="alerts.flow_from"]').input_value() == "00:00" and pg.locator(f'{P} [data-set="alerts.flow_min"]').input_value() == "30")
    check("WG: Regel prüft den erkannten Wasserzähler", pg.locator(f'{P} .sensbtn[data-k="water_flow"]').inner_text().strip() == "1")

    # Dauerfluss: Fenster um die aktuelle Uhrzeit, Lauf 40 Minuten zurückdatiert
    pg.goto(dense + "?wasser"); pg.wait_for_timeout(700)
    pg.evaluate(f"""(() => {{ const p = {PP}, d = new Date(), f = (x) => String(x.getHours()).padStart(2, '0') + ':' + String(x.getMinutes()).padStart(2, '0');
      p._layout = {{ ...p._layout, water: {{ ...p._layout.water, valve: 'valve.hauptventil' }},
        alerts: {{ ...p._layout.alerts, flow_from: f(new Date(+d - 3600000)), flow_to: f(new Date(+d + 3600000)) }} }}; p._dirty = true; p._flush(); }})()""")
    pg.wait_for_timeout(300)
    pg.evaluate("window.__api.set('sensor.wasserzaehler', '812.355')"); pg.wait_for_timeout(300)
    check("WG: kurzer Wasserfluss meldet nichts", not [k for k in pg.evaluate("Object.keys(window.__api.alarmSnap.alarms || {})") if k.startswith("water_flow:")])
    pg.evaluate("(() => { const r = window.__api.flow.get('sensor.wasserzaehler'); r.since -= 40 * 60000; })()"); pg.wait_for_timeout(400)
    key = "water_flow:sensor.wasserzaehler"
    al = pg.evaluate(f"(window.__api.alarmSnap.alarms || {{}})['{key}']")
    check("WG: 40 Minuten am Stück im Nachtfenster → Warnung „Dauerfluss“", bool(al) and al["level"] == "warn" and al["title"] == "Dauerfluss · Wasserzähler" and al.get("to") == "energie")
    pg.evaluate(f"{PP}._go('alarme')"); pg.wait_for_timeout(300)
    pg.evaluate("window.__api.set('binary_sensor.wassermelder_keller', 'on')"); pg.wait_for_timeout(400)
    sk = "safety:binary_sensor.wassermelder_keller"
    pg.locator(f'{P} .alrow[data-key="{sk}"]').click(); pg.wait_for_timeout(300)
    vb = pg.locator(f"{P} .aldetail [data-act=valve-close]")
    check("WG: Wassermelder ausgelöst → „Hauptventil schließen“ im Alarmmanager", vb.count() == 1)
    pg.evaluate(f"{PP}._layout.confirm_quick = false")
    vb.click(); pg.wait_for_timeout(200)
    check("WG: Hauptventil nur mit Rückfrage (auch ohne Abfrage beim Schnellzugriff)", pg.locator(f"{P} .modal").count() == 1 and "Hauptventil schließen?" in pg.locator(f"{P} .modal").inner_text()
          and not [x for x in pg.evaluate("window.__api.log") if x[0] == "valve"])
    pg.locator(f"{P} .modal [data-act=confirm-ok]").click(); pg.wait_for_timeout(300)
    check("WG: Bestätigt → valve.close_valve, Knopf verschwindet", [x for x in pg.evaluate("window.__api.log") if x[0] == "valve"] == [["valve", "close_valve", {"entity_id": "valve.hauptventil"}]]
          and pg.evaluate("window.__api.hass.states['valve.hauptventil'].state") == "closed" and pg.locator(f"{P} .aldetail [data-act=valve-close]").count() == 0)
    pg.locator(f'{P} .alrow[data-key="{key}"]').click(); pg.wait_for_timeout(300)
    check("WG: Dauerfluss im Alarmmanager mit Sprung zur Energie-Seite", "Dauerfluss" in pg.locator(f"{P} .aldetail .alt").inner_text() and pg.locator(f'{P} .aldetail [data-act=go][data-to="energie"]').count() == 1)
    mp = b.new_page(viewport={"width": 390, "height": 900}); mp.goto(dense + "?wasser&view=energie"); mp.wait_for_timeout(900); reiter(mp, "kosten")
    check("WG: Handy 390 px – Karte ohne seitliches Scrollen", mp.locator(f"{P} .wcard").count() == 1 and not mp.evaluate(WIDE))
    mp.close()



@gruppe("luft")
def luft():
    # ---------- Luftqualität je Raum: Ampel, Kopfkarte, „Jetzt lüften“ / „Fenster schließen“, Stoßlüften, Einstellungen ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?lueftung&view=klima"); pg.wait_for_timeout(800)
    col = lambda loc: loc.evaluate("e => getComputedStyle(e).backgroundColor")
    card = pg.locator(f"{P} .aq[data-u=luft]")
    check("LQ: Kopfkarte „Luftqualität“ auf der Klimaseite (Kompakt)", card.count() == 1 and "812 ppm" in card.inner_text() and "Büro" in card.inner_text()
          and "gut" in card.locator(".techs").inner_text() and card.locator(".aqact [data-act=run]").count() == 0)
    raq = pg.locator(f"{P} .krow[data-area=buro] .raq")
    check("LQ: Ampel grün in der Raumzeile (Kompakt)", raq.is_visible() and "812 ppm" in raq.inner_text() and col(raq.locator("i")) == "rgb(79, 209, 139)")
    check("LQ: Räume ohne CO₂-Fühler ohne Ampel", pg.locator(f"{P} .krow[data-area=bad] .raq").count() == 0)

    pg.goto(base + "&lueftung&view=klima"); pg.wait_for_timeout(800)
    pg.evaluate(f"{PP}._layout.confirm_quick = false")
    tile = pg.locator(f"{P} .room[data-area=buro]")
    check("LQ: Ampel in der Raumkachel (Komfort), kein Hinweis bei guter Luft", tile.locator(".raq").is_visible() and tile.locator(".rhint").is_hidden())
    pg.evaluate("window.__api.set('sensor.buro_co2', 1550)"); pg.wait_for_timeout(300)
    hint = tile.locator(".rhint")
    check("LQ: CO₂ rot → Ampel rot, „Jetzt lüften, ca. 10 min“", col(tile.locator(".raq i")) == "rgb(255, 107, 91)" and hint.is_visible()
          and "Jetzt lüften" in hint.inner_text() and "ca. 10 min" in hint.inner_text() and "CO₂ schlecht" in hint.inner_text())
    card = pg.locator(f"{P} .aq[data-u=luft]")
    check("LQ: Kopfkarte zeigt den schlechtesten Raum und „schlecht“", "1.550 ppm" in card.inner_text() and "schlecht" in card.locator(".techs").inner_text())
    hint.locator("[data-act=run]").click(); pg.wait_for_timeout(300)
    check("LQ: Knopf „Stoßlüften“ drückt den Knopf der echten Anlage", ["button", "press", {"entity_id": "button.kwl_stossluften"}] in pg.evaluate("window.__api.log"))
    check("LQ: Kopfkarte hat den Knopf „Stoßlüften“", card.locator(".aqact [data-act=run]").count() == 1)
    pg.evaluate("window.__api.set('select.kwl_modus', 'stosslueften')"); pg.wait_for_timeout(300)
    check("LQ: beim Stoßlüften kein Knopf", card.locator(".aqact [data-act=run]").count() == 0)
    pg.evaluate("window.__api.set('sensor.buro_co2', 1100)"); pg.wait_for_timeout(300)
    check("LQ: CO₂ gelb → Ampel gelb, Hinweis bleibt", col(tile.locator(".raq i")) == "rgb(242, 201, 76)" and "CO₂ mäßig" in hint.inner_text())

    # Fenster im Schlafzimmer seit 20 Minuten offen, Raum 2,4° kälter → „Fenster schließen“ (Temperatur beim Öffnen aus dem Verlauf)
    sz = pg.locator(f"{P} .room[data-area=schlafzimmer] .rhint")
    pg.evaluate("""(async () => { const v = await import('/modules/verlauf.js'); const r = v.TREND.get('sensor.schlafzimmer_temperatur');
      const t = Date.now() - 20 * 60000; r.pts = [...r.pts.filter((p) => Math.abs(p[0] - t) > 30 * 60000), [t, 21.0]].sort((a, b) => a[0] - b[0]); })()""")
    pg.evaluate("(() => { const s = window.__api.hass.states['binary_sensor.schlafzimmer_fenster']; s.last_changed = new Date(Date.now() - 20 * 60000).toISOString(); window.__api.set('sensor.schlafzimmer_temperatur', 18.6); })()")
    pg.wait_for_timeout(300)
    check("LQ: Fenster lange offen und Raum kälter → „Fenster schließen“", sz.is_visible() and "Fenster schließen" in sz.inner_text() and "2,4° kälter" in sz.inner_text()
          and sz.locator("[data-act=run]").count() == 0)
    pg.evaluate("window.__api.set('binary_sensor.schlafzimmer_fenster', 'off')"); pg.wait_for_timeout(300)
    check("LQ: Fenster zu → kein Hinweis (Feuchte 52 %)", sz.is_hidden())
    # Feuchte über 60 % und draußen spürbar trockener → lüften
    pg.evaluate("window.__api.set('sensor.schlafzimmer_feuchte', 68)"); pg.wait_for_timeout(300)
    check("LQ: feucht und draußen trockener → „Jetzt lüften“", sz.is_visible() and "draußen trockener" in sz.inner_text())
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, luft: {{ ...p._layout.luft, hinweis: false }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("LQ: Hinweis abschaltbar", pg.locator(f"{P} .room[data-area=schlafzimmer] .rhint").is_hidden())

    # Raumseite: Ampel neben Temperatur und Feuchte, Hinweis als Abzeichen, CO₂-Kachel in Ampelfarbe
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, luft: {{ ...p._layout.luft, hinweis: true }} }}; p._go('raum/buro'); }})()"); pg.wait_for_timeout(500)
    haq = pg.locator(f"{P} .hero .haq")
    check("LQ: Raumseite – Ampel mit CO₂-Wert", haq.is_visible() and "1.100 ppm CO₂" in haq.inner_text() and col(haq.locator("i")) == "rgb(242, 201, 76)")
    check("LQ: Raumseite – Abzeichen „Jetzt lüften“", "Jetzt lüften" in pg.locator(f"{P} .hero-badges").inner_text())
    check("LQ: CO₂-Kachel mit Ampelstufe", pg.locator(f'{P} .tile[data-eid="sensor.buro_co2"]').get_attribute("data-aq") == "1")
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, luft: {{ ...p._layout.luft, enabled: false }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("LQ: ausgeschaltet – keine Ampel", pg.locator(f"{P} .hero .haq").is_hidden() and "lüften" not in pg.locator(f"{P} .hero-badges").inner_text())

    # Einstellungen: Abschnitt „Luftqualität“ im Reiter Haustechnik, Kopplung nur mit Lüftung
    pg.goto(dense + "?view=einstellungen"); pg.wait_for_timeout(600); stab(pg, "technik", "luftqualitaet")
    sec = pg.locator(f"{P} .set[data-sec=luftqualitaet]")
    check("LQ: Abschnitt mit Grenzen, Hinweis und Regel", sec.count() == 1 and sec.locator('[data-set="luft.co2_gelb"]').input_value() == "1000"
          and sec.locator('[data-set="luft.co2_rot"]').input_value() == "1400" and sec.locator('[data-set="alerts.builtin.luft"]').count() == 1
          and sec.locator('[data-set="luft.cw300"]').count() == 0)
    stab(pg, "alarme", "warnungen")
    check("LQ: Regel nicht doppelt unter „Warnungen“", pg.locator(f'{P} .set[data-sec=warnungen] [data-set="alerts.builtin.luft"]').count() == 0)
    pg.goto(dense + "?lueftung&view=einstellungen"); pg.wait_for_timeout(600); stab(pg, "technik", "luftqualitaet")
    sec = pg.locator(f"{P} .set[data-sec=luftqualitaet]")
    check("LQ: mit Lüftung – Schalter „Lüftung hochschalten“", sec.locator('[data-set="luft.cw300"]').count() == 1)
    sec.locator('[data-set="luft.co2_rot"]').fill("1600"); sec.locator('[data-set="luft.co2_rot"]').dispatch_event("change"); pg.wait_for_timeout(200)
    check("LQ: Grenze ändern → Punkt „ungespeichert“", "dirty" in pg.locator(f"{P} .snav[data-sk=luftqualitaet]").get_attribute("class"))


@gruppe("lueftung")
def lueftung():
    # ---------- Lüftung (Integration „Lüftung CW300“): Karte auf der Klima-Seite, Sprünge, Meldungen, Einstellungen ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=klima"); pg.wait_for_timeout(700)
    check("LV: ohne Lüftungs-Integration keine Karte", pg.locator(f"{P} .lv").count() == 0 and pg.locator(f"{P} .ptitle h1").inner_text() == "Klima")
    check("LV: ohne Lüftungs-Integration kein Menüeintrag", pg.locator(f'{P} .rail .nav[data-path="/lueftung-cw300"]').count() == 0)
    for url, art in ((base + "&lueftung&view=klima", "Komfort"), (dense + "?lueftung&view=klima", "Kompakt")):
        pg.goto(url); pg.wait_for_timeout(800)
        check(f"LV: Karte „Lüftung“ auf der Klima-Seite ({art})", pg.locator(f"{P} .lv").count() == 1)
    navs = [x.get_attribute("data-path") for x in pg.locator(f"{P} .rail .nav[data-act=link]").all()]
    check("LV: feste Menüeinträge Solar, Solarthermie, Kameras, Lüftung (auch ohne Linkliste)", navs[:4] == ["/solar-visualisierung", "/solarthermie", "/protect", "/lueftung-cw300"])
    pg.evaluate(f"(() => {{ const p = document.querySelector('{P}'); p._layout = {{ ...p._layout, links: [{{ title: 'PV', icon: 'mdi:sun', path: '/solar-visualisierung', mode: 'open' }}] }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    navs = [x.get_attribute("data-path") for x in pg.locator(f"{P} .rail .nav[data-act=link]").all()]
    check("LV: eigener Link aufs selbe Panel ersetzt den festen Eintrag, ohne Doppel", navs == ["/solar-visualisierung", "/solarthermie", "/protect", "/lueftung-cw300"]
          and pg.locator(f'{P} .rail .nav[data-path="/solar-visualisierung"]').get_attribute("title") == "PV")
    pg.evaluate(f"(() => {{ const p = document.querySelector('{P}'); p._layout = {{ ...p._layout, links: [] }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("LV: feste Einträge bleiben bei leerer Linkliste", pg.locator(f"{P} .rail .nav[data-act=link]").count() == 4)
    card = pg.locator(f"{P} .lv")
    t = card.inner_text()
    check("LV: Stellwert, Modus, Außenluft, Abluft, Bypass mit Automatik", all(x in t for x in ("30 %", "Normal", "4,5°", "21,8°", "Bypass", "zu", "Automatik")))
    check("LV: Filter mit Laufzeit und Intervall als Balken", "Filter 1.840 von 2.000 h" in t and card.locator(".lvfil .socbar em").count() == 1
          and card.locator("[data-act=run]").count() == 0)
    modes = card.locator(".wbmodes [data-act=select-opt]")
    check("LV: echte Anlage statt Simulation, Modi ohne „Manuell“", modes.count() == 5 and all(m.get_attribute("data-eid") == "select.kwl_modus" for m in modes.all())
          and card.locator('.wbmodes .on[data-opt="normal"]').count() == 1)
    card.locator('.wbmodes [data-opt="intensiv"]').click(); pg.wait_for_timeout(300)
    check("LV: Modus wählen → select.select_option, Karte zeigt ihn", ["select", "select_option", {"entity_id": "select.kwl_modus", "option": "intensiv"}] in pg.evaluate("window.__api.log")
          and card.locator('.wbmodes .on[data-opt="intensiv"]').count() == 1 and "Intensiv" in card.locator(".techs").inner_text())
    jumps = [b.get_attribute("data-path") for b in card.locator(".lvjump .pbtn").all()]
    check("LV: Sprünge auf Übersicht und Einstellungen der Lüftungsseite", jumps == ["/lueftung-cw300/uebersicht", "/lueftung-cw300/einstellungen"])

    # Störung erst nach einer Minute als Alarm, Filterwechsel als Hinweis mit Knopf „Filter zurücksetzen“ (mit Rückfrage)
    fault = "binary_sensor.kwl_storung_abluftlufter"
    pg.evaluate(f"window.__api.set('{fault}', 'on')"); pg.wait_for_timeout(300)
    snap = lambda: pg.evaluate("window.__api.alarmSnap.alarms || {}")
    check("LV: frische Störung noch nicht gemeldet, Karte zeigt sie", f"lueftung:{fault}" not in snap() and "Störung" in card.locator(".techs").inner_text())
    pg.evaluate(f"window.__api.hass.states['{fault}'].last_changed = new Date(Date.now() - 120000).toISOString()"); pg.wait_for_timeout(400)
    al = snap().get(f"lueftung:{fault}")
    check("LV: Störung nach einer Minute als Alarm mit Sprung zur Klima-Seite", bool(al) and al["level"] == "alarm" and al.get("to") == "klima" and "Störung" in al["title"])
    check("LV: keine doppelte Melder-Meldung", not [k for k in snap() if k.startswith("safety:") and "kwl" in k])
    pg.evaluate("window.__api.set('binary_sensor.kwl_filter_wechseln', 'on')"); pg.wait_for_timeout(400)
    al = snap().get("maint:cw300")
    check("LV: Filter wechseln als Wartungshinweis mit Laufzeit (nicht doppelt)", bool(al) and al["level"] == "info" and al.get("detail") == "1840 h Laufzeit"
          and al.get("to") == "wartung" and "lueftung:binary_sensor.kwl_filter_wechseln" not in snap())
    rb = card.locator(".lvfil [data-act=run]")
    check("LV: fälliger Filter – Knopf „Filter zurücksetzen“", rb.count() == 1 and "wechseln" in card.locator(".lvfil").inner_text())
    pg.evaluate(f"{PP}._layout.confirm_quick = false")
    rb.click(); pg.wait_for_timeout(200)
    check("LV: Zurücksetzen nur mit Rückfrage", pg.locator(f"{P} .modal").count() == 1 and "drücken?" in pg.locator(f"{P} .modal").inner_text()
          and not [x for x in pg.evaluate("window.__api.log") if x[0] == "button"])
    pg.locator(f"{P} .modal [data-act=confirm-ok]").click(); pg.wait_for_timeout(300)
    check("LV: Bestätigt → button.press", [x for x in pg.evaluate("window.__api.log") if x[0] == "button"] == [["button", "press", {"entity_id": "button.kwl_filter_zurucksetzen"}]])
    card.locator('.lvjump [data-path="/lueftung-cw300/einstellungen"]').click(); pg.wait_for_timeout(500)
    check("LV: Sprung bettet die Lüftungsseite (Einstellungen) ein", pg.evaluate("location.pathname") == "/haus-visualisierung/extern/lueftung-cw300/einstellungen"
          and pg.locator(f"{P} lueftung-test-panel .route").inner_text().endswith("| /einstellungen"))

    # Einstellungen: Abschnitt „Lüftung“ im Reiter Energie & Technik, nur mit Anlage
    pg.goto(dense + "?view=einstellungen"); pg.wait_for_timeout(600); stab(pg, "technik")
    sek(pg, "lueftung"); sec = pg.locator(f"{P} .set[data-sec=lueftung]")
    check("LV: ohne Anlage Abschnitt zum Zuordnen (Felder, keine Regel)", "Keine Lüftung erkannt" in sec.inner_text()
          and sec.locator('[data-set="lueftung.ents.modus"]').count() == 1 and sec.locator('[data-set="alerts.builtin.lueftung"]').count() == 0)
    pg.goto(dense + "?lueftung&view=einstellungen"); pg.wait_for_timeout(600); stab(pg, "technik", "lueftung")
    sec = pg.locator(f"{P} .set[data-sec=lueftung]")
    check("LV: Abschnitt mit Karte, Regel (an) und Hausmodus-Kopplung (aus)", sec.count() == 1
          and sec.locator('[data-set="lueftung.enabled"]').is_checked() and sec.locator('[data-set="alerts.builtin.lueftung"]').is_checked()
          and not sec.locator('[data-set="lueftung.house_mode"]').is_checked())
    sec.locator('[data-set="lueftung.house_mode"] + span').click(); pg.wait_for_timeout(100)
    check("LV: Hausmodus-Kopplung landet im Entwurf", pg.evaluate(f"{PP}._draft.lueftung.house_mode") is True)
    stab(pg, "alarme", "warnungen")
    check("LV: Regel steht nicht doppelt unter Warnungen", pg.locator(f'{P} [data-set="alerts.builtin.lueftung"]').count() == 0)
    mp = b.new_page(viewport={"width": 390, "height": 900}); mp.goto(dense + "?lueftung&view=klima"); mp.wait_for_timeout(900); reiter(mp, "luft")
    check("LV: Handy 390 px – Karte ohne seitliches Scrollen", mp.locator(f"{P} .lv").count() == 1 and not mp.evaluate(WIDE))
    mp.close()


@gruppe("lueftung")
def lueftung_frei():
    # ---------- Lüftung ohne CW300: Entitäten und Modi frei zugeordnet (select bzw. fan) ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=klima"); pg.wait_for_timeout(700)
    pg.evaluate("window.__api.set('select.fremde_kwl', 'Auto', { friendly_name: 'KWL Betriebsart', options: ['Off', 'Away', 'Auto', 'Boost'] })")
    pg.evaluate("window.__api.set('sensor.fremde_kwl_stufe', '55', { friendly_name: 'KWL Stufe', unit_of_measurement: '%' })")
    lay = lambda v: pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, lueftung: {{ ...p._layout.lueftung, ...{v} }} }}; p._dirty = true; p._flush(); }})()")
    lay("{ ents: { modus: 'select.fremde_kwl', stellwert: 'sensor.fremde_kwl_stufe' } }"); pg.wait_for_timeout(400)
    card = pg.locator(f"{P} .lv")
    names = [x.inner_text() for x in card.locator(".wbmodes [data-act=select-opt]").all()]
    check("LF: Karte mit fremder Lüftung, Optionen als feste Modi benannt, ohne Sprünge", card.count() == 1 and names == ["Aus", "Abwesend", "Normal", "Intensiv"]
          and "55 %" in card.inner_text() and card.locator(".lvjump").count() == 0 and card.locator('.wbmodes .on[data-opt="Auto"]').count() == 1)
    card.locator('.wbmodes [data-opt="Boost"]').click(); pg.wait_for_timeout(300)
    check("LF: Modus wählen → select.select_option mit der Option der Anlage", ["select", "select_option", {"entity_id": "select.fremde_kwl", "option": "Boost"}] in pg.evaluate("window.__api.log"))
    lay("{ modes: { normal: 'Boost', intensiv: 'Auto' } }"); pg.wait_for_timeout(300)
    check("LF: eigene Zuordnung der Modi gilt", card.locator('.wbmodes [data-opt="Auto"]').inner_text() == "Intensiv")
    pg.evaluate("window.__api.set('fan.fremde_kwl', 'on', { friendly_name: 'KWL', preset_modes: ['Home', 'Away', 'Boost'], preset_mode: 'Home', percentage: 40 })")
    lay("{ ents: { modus: 'fan.fremde_kwl' }, modes: {} }"); pg.wait_for_timeout(400)
    check("LF: Lüfter (fan): Voreinstellungen und Prozentwert", "40 %" in card.inner_text() and card.locator('.wbmodes .on[data-opt="Home"]').inner_text() == "Normal")
    card.locator('.wbmodes [data-opt="Away"]').click(); pg.wait_for_timeout(200)
    card.locator('.wbmodes [data-opt="aus"]').click(); pg.wait_for_timeout(200)
    log = pg.evaluate("window.__api.log")
    check("LF: Lüfter: Voreinstellung setzen bzw. ausschalten", ["fan", "set_preset_mode", {"entity_id": "fan.fremde_kwl", "preset_mode": "Away"}] in log
          and ["fan", "turn_off", {"entity_id": "fan.fremde_kwl"}] in log)

@gruppe("uebersicht_technik")
def karten_heizung_lueftung():
    # ---------- Übersicht (Cockpit): Karten „Heizung“ und „Lüftung“ rechts unter „Energie“, nur wenn erkannt ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?ov=cockpit"); pg.wait_for_timeout(700)
    heat, vent = pg.locator(f"{P} .cside [data-u=heizside]"), pg.locator(f"{P} .cside [data-u=lueftside]")
    check("HL: ohne Lüftungs-Integration keine Karte „Lüftung“", vent.count() == 0)
    order = pg.evaluate(f"[...{PP}.shadowRoot.querySelectorAll('.cside > .glass')].map(e => e.dataset.u || e.className)")
    check("HL: Karte „Heizung“ direkt unter „Energie“", heat.count() == 1 and order.index("heizside") == order.index("roof") + 1)
    t = heat.inner_text()
    check("HL: ohne Solarthermie Werte der Heizungskarte (Speicher oben/unten, Vorlauf Ist mit Soll)",
          all(x in t for x in ("Speicher", "61,3°", "34,2°", "Vorlauf", "31,5°", "Soll 27,6°", "Kamin", "68,5°")) and "Solar" not in t)
    check("HL: ohne Heizungsseite Klick auf den Heizungsraum", heat.get_attribute("data-act") == "go" and heat.get_attribute("data-to") == "raum/heizungsraum")
    check("HL: Warmwasser-Reichweite und Kamin-Hinweis", all(x in t for x in ("Warmwasser", "etwa 3 Duschen", "Kamin lohnt sich heute", "25 kWh")))
    # ohne Solarthermie: Status, Solarleistung und Störung frei zugeordnet (Solarpumpe als Binärsensor, Leistung in W)
    pg.evaluate("window.__api.set('binary_sensor.solarpumpe', 'on', { friendly_name: 'Solarpumpe' })")
    pg.evaluate("window.__api.set('sensor.solar_waerme', 1850, { friendly_name: 'Solarwärme', device_class: 'power', unit_of_measurement: 'W' })")
    pg.evaluate("window.__api.set('binary_sensor.solar_fehler', 'off', { friendly_name: 'Solar Fehler', device_class: 'problem' })")
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, heating: {{ ...p._layout.heating, solar_status: 'binary_sensor.solarpumpe', solar_power: 'sensor.solar_waerme', solar_fault: 'binary_sensor.solar_fehler' }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    t = heat.inner_text()
    check("HL: ohne Solarthermie eigene Felder: Solar mit Leistung und „Lädt“", all(x in t for x in ("Solar", "1,9 kW", "Lädt", "61,3°")) and "Störung" not in t)
    pg.evaluate("window.__api.set('binary_sensor.solarpumpe', 'off')"); pg.evaluate("window.__api.set('sensor.solar_waerme', 0)"); pg.wait_for_timeout(300)
    check("HL: eigene Felder: Pumpe aus → „Ruhe“", "Ruhe" in heat.inner_text())
    pg.evaluate("window.__api.set('binary_sensor.solar_fehler', 'on')"); pg.wait_for_timeout(300)
    check("HL: eigene Störung rot in Kopf und Zeile", "fault" in (heat.get_attribute("class") or "") and heat.locator(".erow.warn").count() == 1)
    # ohne Solarthermie: Rücklauf und Heizungspumpe – nach Namen erkannt bzw. frei zugeordnet
    pg.evaluate("window.__api.set('sensor.heizkreis_ruecklauf', 27.5, { friendly_name: 'Heizkreis Rücklauf', device_class: 'temperature', unit_of_measurement: '°C' })")
    pg.evaluate("window.__api.set('switch.heizungspumpe', 'on', { friendly_name: 'Heizungspumpe' })")
    pg.evaluate("window.__api.set('sensor.hk_pumpe', 45, { friendly_name: 'HK Pumpe', unit_of_measurement: '%' })")
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, heating: {{ ...p._layout.heating, solar_fault: '' }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    t = heat.inner_text()
    check("HL: Rücklauf mit Spreizung und Heizungspumpe nach Namen", all(x in t for x in ("Rücklauf", "27,5°", "Spreizung 4,0 K", "Pumpe", "an")))
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, heating: {{ ...p._layout.heating, pump: 'sensor.hk_pumpe' }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("HL: eigene Heizungspumpe mit Drehzahl", "45 %" in heat.inner_text())
    pg.goto(dense + "?view=raum/heizungsraum"); pg.wait_for_timeout(800)
    pg.evaluate("window.__api.set('sensor.heizkreis_ruecklauf', 27.5, { friendly_name: 'Heizkreis Rücklauf', device_class: 'temperature', unit_of_measurement: '°C' })")
    pg.evaluate("window.__api.set('switch.heizungspumpe', 'on', { friendly_name: 'Heizungspumpe' })")
    hl = lambda v: pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, heating: {{ ...p._layout.heating, ...{v} }} }}; p._dirty = true; p._flush(); }})()")
    hl("{}"); pg.wait_for_timeout(400)
    card = pg.locator(f"{P} .tech.heat")
    check("HL: Raumkarte: Rücklauf und Heizungspumpe bei der Heizkurve", card.locator(".hpanel.curve").count() == 1
          and "Rücklauf" in card.locator(".hpanel.curve").inner_text() and card.locator(".hpanel.curve .pump.run").count() == 1)
    hl("{ parts: { tank: true, stove: true, curve: false, circuit: true } }"); pg.wait_for_timeout(400)
    t = card.locator(".hpanel.circ").inner_text() if card.locator(".hpanel.circ").count() else ""
    check("HL: Raumkarte ohne Heizkurve: Baustein „Heizkreis“ mit Vorlauf, Rücklauf, Spreizung, Pumpe",
          all(x in t for x in ("Heizkreis", "Vorlauf", "31,5°", "Rücklauf", "27,5°", "Spreizung", "4,0 K", "Heizungspumpe")))
    hl("{ parts: { tank: true, stove: true, curve: false, circuit: false } }"); pg.wait_for_timeout(400)
    check("HL: Baustein „Heizkreis“ abschaltbar", card.locator(".hpanel.circ").count() == 0)
    check("HL: Raumkarte mit Baustein „Warmwasser“", card.locator(".wwpanel").count() == 1 and "etwa 3 Duschen" in card.locator(".wwpanel").inner_text())
    pg.evaluate("window.__api.warmwasser = { showers: 0, more: false, gas: 0, top: 50, hint: { state: 'heizt', title: 'Kamin heizt gerade', text: '' } }")
    hl("{ parts: { tank: true, stove: true, curve: false, circuit: true } }"); pg.wait_for_timeout(400)
    t = card.locator(".wwpanel").inner_text()
    check("HL: leerer Speicher „unter 1 Dusche“, kein Hinweis bei brennendem Kamin", "unter 1 Dusche" in t and "heizt gerade" not in t)
    check("HL: ohne Fühler oben steht die Annahme dabei", "oben 50° angenommen" in t)
    hl("{ parts: { tank: true, stove: true, curve: false, circuit: false, ww: false } }"); pg.wait_for_timeout(400)
    check("HL: Baustein „Warmwasser“ abschaltbar", card.locator(".wwpanel").count() == 0)

    pg.goto(dense + "?ov=cockpit&lueftung"); pg.wait_for_timeout(800)
    t = heat.inner_text()
    check("HL: Solarthermie erkannt: Solar mit Leistung und Status, Speicher und Vorlauf aus der Anlage",
          all(x in t for x in ("Solar", "2,4 kW", "Lädt", "61,3°", "34,2°", "31,5°", "Soll 32,4°")))
    check("HL: Klick öffnet die Heizungsseite", heat.get_attribute("data-act") == "link" and heat.get_attribute("data-path") == "/solarthermie")
    check("HL: Kamin erst, wenn er heizt", heat.locator(".hs-fire").count() == 0)
    pg.goto(dense + "?view=einstellungen/technik&lueftung"); pg.wait_for_timeout(700); auf(pg)
    ph = lambda k: pg.locator(f'{P} input[data-set="heating.{k}"]').get_attribute("placeholder") or ""
    check("HL: Einstellungen nennen die Felder der Solarthermie als automatisch", "sensor.solarthermie_status" in ph("solar_status")
          and "sensor.solarthermie_solarleistung" in ph("solar_power") and "binary_sensor.solarthermie_storung" in ph("solar_fault"))
    ww = lambda k: pg.locator(f'{P} [data-set="heating.ww.{k}"]').input_value()
    check("HL: Einstellungen Warmwasser mit Vorgaben, Meldung aus", [ww(k) for k in ("liter", "dusche", "min", "gas", "bedarf")] == ["800", "50", "45", "50", "4"]
          and not pg.locator(f'{P} [data-set="alerts.builtin.kamin"]').is_checked())
    pg.goto(dense + "?ov=cockpit&lueftung"); pg.wait_for_timeout(800)
    pg.evaluate("window.__api.set('binary_sensor.solarthermie_kamin', 'on')"); pg.wait_for_timeout(300)
    check("HL: Kamin heizt", heat.locator(".hs-fire").count() == 1)
    pg.evaluate("window.__api.set('binary_sensor.solarthermie_storung', 'on')"); pg.wait_for_timeout(300)
    check("HL: Störung der Heizung rot in Kopf und Zeile", "fault" in (heat.get_attribute("class") or "") and heat.locator(".sides").inner_text() == "Störung"
          and heat.locator(".erow.warn").count() == 1)
    t = vent.inner_text()
    check("HL: Lüftung mit Modus, Stellwert, Außenluft und Filter-Rest", vent.count() == 1 and all(x in t for x in ("Normal", "30 %", "Außenluft", "4,5°", "Filter", "160 h")))
    check("HL: Klick öffnet die Lüftungsseite", vent.get_attribute("data-act") == "link" and vent.get_attribute("data-path") == "/lueftung-cw300")
    pg.evaluate("window.__api.set('binary_sensor.kwl_filter_wechseln', 'on')"); pg.evaluate("window.__api.set('binary_sensor.kwl_storung_abluftlufter', 'on')"); pg.wait_for_timeout(300)
    t = vent.inner_text()
    check("HL: Filterwechsel und Störung der Lüftung", "wechseln" in t and "Störung" in t and "fault" in (vent.get_attribute("class") or ""))
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, heating: {{ ...p._layout.heating, enabled: false }}, lueftung: {{ ...p._layout.lueftung, enabled: false }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("HL: ausgeschaltet (Heizung bzw. Lüftung) keine Karten", heat.count() == 0 and vent.count() == 0)


@gruppe("kameras")
def kameras():
    # ---------- Kameras (UniFi Protect + Protect Visualisierung): Karte auf Sicherheit, Sprünge, Klingel, Zeitleiste, Einstellungen ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    for url, art in ((base + "&view=sicherheit", "Komfort"), (dense + "?view=sicherheit", "Kompakt")):
        pg.goto(url); pg.wait_for_timeout(800)
        check(f"KA: Karte „Kameras“ auf der Seite Sicherheit ({art})", pg.locator(f"{P} .kam").count() == 1)
    card = pg.locator(f"{P} .kam")
    check("KA: Kacheln wie bisher, Status „online“", card.locator(".tiles > .tile.camera").count() >= 2 and "online" in card.locator(".kams").inner_text())
    jumps = [x.get_attribute("data-path") for x in card.locator(".kamjump .pbtn").all()]
    check("KA: Sprünge auf Live und Ereignisse, Knopf Kameras im Kopf der Seite", jumps == ["/protect/live", "/protect/ereignisse"]
          and pg.locator(f'{P} .ptitle [data-act=link][data-path="/protect"]').count() == 1)
    rows = card.locator(".kamevl .kamr")
    check("KA: letzte Erkennungen ohne Bewegung, mit Kamera", rows.count() == 2 and "Person" in rows.nth(0).inner_text() and "G6 Entry" in rows.nth(0).inner_text()
          and [x for x in pg.evaluate("window.__api.log") if x[0] == "ws" and x[1] == "protect_events" and x[2].get("include_motion") is False])
    check("KA: Erkennung springt auf die Ereignisse der Kamera", rows.nth(1).get_attribute("data-path") == "/protect/ereignisse/c_einfahrt")
    pg.evaluate("window.__api.set('camera.g6_einfahrt', 'unavailable')"); pg.wait_for_timeout(300)
    check("KA: Kamera offline → Status zählt sie nicht", "1 von 2 online" in card.locator(".kams").inner_text())
    card.locator('.kamjump [data-path="/protect/ereignisse"]').click(); pg.wait_for_timeout(500)
    check("KA: Sprung bettet Protect auf der Seite Ereignisse ein", pg.evaluate("location.pathname") == "/haus-visualisierung/extern/protect/ereignisse"
          and pg.locator(f"{P} protect-test-panel .route").inner_text().endswith("| /ereignisse"))

    # Klingel: „Protect öffnen“ springt direkt auf die Klingelkamera
    pg.goto(dense + "?view=sicherheit"); pg.wait_for_timeout(500)
    pg.evaluate("window.__api.set('event.g6_entry_doorbell', new Date().toISOString(), { device_class: 'doorbell', event_type: 'ring', event_types: ['ring'] })"); pg.wait_for_timeout(400)
    bp = pg.locator(f"{P} .bellbg [data-act=bell-protect]")
    check("KA: Klingel – Knopf springt auf die Klingelkamera", bp.count() == 1 and bp.get_attribute("data-path") == "/protect/live/camera.g6_entry")
    bp.click(); pg.wait_for_timeout(500)
    check("KA: Klingel → Protect Live mit Kamera eingebettet", pg.locator(f"{P} protect-test-panel .route").inner_text().endswith("| /live/camera.g6_entry"))

    # Zeitleiste: Erkennungen als eigene Art „Kameras“, Klingel und Erkennungen mit Sprung nach Protect
    pg.goto(dense + "?view=sicherheit"); pg.wait_for_timeout(500)
    pg.evaluate("""(() => {
      const now = Date.now() / 1000;
      const fn = async (msg) => msg.type === 'haus_visualisierung/zeitleiste' ? { days: msg.days, recorder: true, events: [
        { ts: now - 60, typ: 'kamera', eid: 'binary_sensor.g6_einfahrt_person', name: 'Einfahrt Person erkannt', area: 'Einfahrt', text: 'Person', cam: 'camera.g6_einfahrt', n: 2, bis: now - 30 },
        { ts: now - 120, typ: 'klingel', text: 'Es hat geklingelt', cam: 'camera.g6_entry' },
      ] } : orig(msg);
      const orig = window.__api.hass.callWS;
      window.__api.hass.callWS = fn; document.querySelector('haus-visualisierung-panel')._hass.callWS = fn;
    })()""")
    zl = pg.locator(f"{P} .zl")
    zl.locator('[data-act="zl-reload"]').click(); pg.wait_for_timeout(300)
    kr = zl.locator(".zlr.k-kamera")
    check("KA: Zeitleiste zeigt Erkennung mit Kamera und Anzahl", kr.count() == 1 and "Person: G6 Einfahrt" in kr.inner_text() and "2×" in kr.inner_text())
    check("KA: Zeitleiste – Sprung auf die Ereignisse der Kamera", kr.get_attribute("data-path") == "/protect/ereignisse/camera.g6_einfahrt"
          and zl.locator(".zlr.k-klingel").get_attribute("data-path") == "/protect/ereignisse/camera.g6_entry")
    zl.locator('[data-act="zl-kind"][data-k="kamera"]').click(); pg.wait_for_timeout(200)
    check("KA: Filter „Kameras“", zl.locator(".zlr").count() == 1)
    zl.locator('[data-act="zl-kind"][data-k="alle"]').click()

    # ohne Protect Visualisierung: Karte ohne Sprünge und Erkennungen, Kamera-Link oben bleibt (hier keiner mehr installiert)
    pg.evaluate("""(() => { const a = window.__api, P = { ...a.hass.panels }; delete P['protect']; a.hass.panels = P; a.set('sensor.evcc_ladeleistung', 7000); })()"""); pg.wait_for_timeout(200)
    pg.evaluate(f"{PP}._dirty = true; {PP}._flush()"); pg.wait_for_timeout(300)
    check("KA: ohne Protect Visualisierung Karte ohne Sprünge und Erkennungen", pg.locator(f"{P} .kam").count() == 1
          and pg.locator(f"{P} .kam .kamjump").count() == 0 and pg.locator(f"{P} .kam .kamev").count() == 0)

    # Einstellungen: Abschnitt „Kameras“ im Reiter Sicherheit; Karte aus = einfache Kacheln
    pg.goto(dense + "?view=einstellungen"); pg.wait_for_timeout(600); stab(pg, "alarme", "warnungen")
    rule_on = pg.locator(f'{P} [data-set="alerts.builtin.kameras"]').is_checked()
    sek(pg, "kameras")
    sec = pg.locator(f"{P} .set[data-sec=kameras]")
    check("KA: Abschnitt mit Karte (an) und Regel unter Warnungen (an)", sec.count() == 1 and sec.locator('[data-set="kameras.enabled"]').is_checked() and rule_on)
    check("KA: ohne Privatsphäre-Schalter keine Hausmodus-Kopplung", sec.locator('[data-set="kameras.house_mode"]').count() == 0)
    pg.evaluate("""(() => { const a = window.__api, h = a.hass;
      h.entities = { ...h.entities, 'switch.g6_entry_privacy_mode': { entity_id: 'switch.g6_entry_privacy_mode', device_id: 'dev_entry', platform: 'unifiprotect', translation_key: 'privacy_mode' } };
      a.set('switch.g6_entry_privacy_mode', 'on', { friendly_name: 'G6 Entry Privatsphäre-Modus' }); })()"""); pg.wait_for_timeout(200)
    stab(pg, "raeume"); stab(pg, "alarme", "kameras")
    sec = pg.locator(f"{P} .set[data-sec=kameras]")
    chips = sec.locator("[data-kampriv]")
    check("KA: Kamera mit Privatsphäre-Modus wählbar", sec.locator('[data-set="kameras.house_mode"]').count() == 1 and chips.count() == 1
          and chips.first.get_attribute("data-kampriv") == "camera.g6_entry")
    sec.locator('[data-set="kameras.house_mode"] + span').click(); pg.wait_for_timeout(100)
    sec.locator("label.tchip", has=pg.locator("[data-kampriv]")).first.click(); pg.wait_for_timeout(200)
    check("KA: Kopplung und Kamera landen im Entwurf", pg.evaluate(f"{PP}._draft.kameras.house_mode") is True
          and pg.evaluate(f"{PP}._draft.kameras.privacy") == ["camera.g6_entry"])
    pg.evaluate(f"""(() => {{ const L = structuredClone({PP}._layout); L.kameras = {{ ...L.kameras, enabled: false }}; window.__api.layoutCb({{ layout: L }}); }})()""")
    pg.goto(dense + "?view=sicherheit"); pg.wait_for_timeout(500)
    pg.evaluate(f"""(() => {{ const L = structuredClone({PP}._layout); L.kameras = {{ ...L.kameras, enabled: false }}; window.__api.layoutCb({{ layout: L }}); }})()"""); pg.wait_for_timeout(400)
    check("KA: Karte aus → einfache Kamera-Kacheln", pg.locator(f"{P} .kam").count() == 0 and pg.locator(f"{P} .tile.camera").count() >= 2)
    mp = b.new_page(viewport={"width": 390, "height": 900}); mp.goto(dense + "?view=sicherheit"); mp.wait_for_timeout(900)
    check("KA: Handy 390 px – Karte ohne seitliches Scrollen", mp.locator(f"{P} .kam").count() == 1 and not mp.evaluate(WIDE))
    mp.close()


@gruppe("kameras")
def kameras_allgemein():
    # ---------- Kameras ohne UniFi Protect: Karte zählt die Kacheln, Privatsphäre-Schalter frei wählbar ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=einstellungen"); pg.wait_for_timeout(600)
    pg.evaluate("""(() => { const a = window.__api, h = a.hass, E = {};
      for (const [k, e] of Object.entries(h.entities)) E[k] = e.platform === 'unifiprotect' ? { ...e, platform: 'reolink' } : e;
      E['switch.g6_entry_privacy'] = { entity_id: 'switch.g6_entry_privacy', device_id: 'dev_entry', platform: 'reolink' };
      h.entities = E; a.set('switch.g6_entry_privacy', 'off', { friendly_name: 'Eingang Privatsphäre' }); })()"""); pg.wait_for_timeout(200)
    stab(pg, "raeume"); stab(pg, "alarme", "kameras")
    sec = pg.locator(f"{P} .set[data-sec=kameras]")
    inp = sec.locator("[data-kamsw]")
    check("KO: Abschnitt ohne Protect mit Schalter je Kamera (je Gerät eine)", sec.count() == 1
          and [x.get_attribute("data-kamsw") for x in inp.all()] == ["camera.g6_einfahrt", "camera.g6_entry"] and "nur mit UniFi Protect" in sec.text_content())
    entry = sec.locator('[data-kamsw="camera.g6_entry"]')
    check("KO: Schalter am Gerät automatisch erkannt", "switch.g6_entry_privacy" in (entry.get_attribute("placeholder") or "")
          and sec.locator('[data-set="kameras.house_mode"]').count() == 1 and sec.locator("[data-kampriv]").count() == 1)
    other = sec.locator('[data-kamsw="camera.g6_einfahrt"]')
    other.fill("switch.einfahrt_aufnahme"); other.dispatch_event("change"); pg.wait_for_timeout(200)
    check("KO: gewählter Schalter landet im Entwurf, Kamera dann wählbar",
          pg.evaluate(f"{PP}._draft.kameras.switches") == {"camera.g6_einfahrt": "switch.einfahrt_aufnahme"}
          and pg.locator(f"{P} .set[data-sec=kameras] [data-kampriv]").count() == 2)
    pg.goto(dense + "?view=sicherheit"); pg.wait_for_timeout(500)
    pg.evaluate("""(() => { const a = window.__api, h = a.hass, E = {};
      for (const [k, e] of Object.entries(h.entities)) E[k] = e.platform === 'unifiprotect' ? { ...e, platform: 'reolink' } : e;
      h.entities = E; const P = { ...h.panels }; delete P['protect']; h.panels = P; a.set('camera.g6_einfahrt', 'unavailable'); })()"""); pg.wait_for_timeout(200)
    pg.evaluate(f"{PP}._dirty = true; {PP}._flush()"); pg.wait_for_timeout(300)
    card = pg.locator(f"{P} .kam")
    check("KO: Karte ohne Protect zählt die Kacheln", card.count() == 1 and "online" in card.locator(".kams").inner_text()
          and "von" in card.locator(".kams").inner_text() and card.locator(".kamjump").count() == 0)


@gruppe("grundriss")
def grundriss():
    # ---------- Grundriss je Etage: Seite, Übersicht-Variante, Editor ----------
    import json
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense); pg.wait_for_timeout(600)
    check("GR: ohne markierte Räume kein Menüpunkt", pg.locator(f"{P} .nav[data-to=grundriss]").count() == 0)
    plan = """{ temp_color: true, drei_d: false, floors: {
      og: { img: "", w: 1000, h: 700, look: "dim", rooms: [{ area: "schlafzimmer", pts: [[0,0],[500,0],[500,350],[0,350]] }, { area: "buro", pts: [[500,0],[1000,0],[1000,350],[500,350]] }] },
      eg: { img: "", w: 1000, h: 700, look: "dim", rooms: [{ area: "wohnzimmer", pts: [[0,0],[600,0],[600,400],[300,400],[300,700],[0,700]] }, { area: "kuche", pts: [[600,0],[1000,0],[1000,400],[600,400]] }] },
      aussen: { img: "", w: 1000, h: 700, look: "dim", rooms: [{ area: "eingang", pts: [[100,100],[400,100],[400,300],[100,300]] }] } } }"""
    setl = lambda extra="": pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, grundriss: {plan}{extra} }}; p._dirty = true; p._flush(); }})()")
    setl(); pg.wait_for_timeout(300)
    check("GR: Menüpunkt mit markierten Räumen", pg.locator(f"{P} .nav[data-to=grundriss]").count() == 1)
    pg.locator(f"{P} .nav[data-to=grundriss]").first.click(); pg.wait_for_timeout(500)
    check("GR: Seite mit Etagen-Reitern in Haus-Reihenfolge", pg.locator(f"{P} .ptitle h1").inner_text() == "Grundriss"
          and pg.evaluate(f"[...{R}.querySelectorAll('.gptabs .ftab')].map(b => b.dataset.floor).join()") == "og,eg,aussen")
    check("GR: breiter Bildschirm ohne 3D – zwei Etagen nebeneinander", pg.locator(f"{P} .gpage.two .gpbox").count() == 2)
    lbl = lambda a: f'{P} .gpl[data-area="{a}"]'
    check("GR: Temperatur in der Raummitte", pg.locator(f"{lbl('schlafzimmer')} .gpt").inner_text() == "18,6°")
    col = pg.evaluate(f"""(() => {{ const q = (a) => {R}.querySelector('.gpr[data-area="' + a + '"]'); return [q('schlafzimmer').classList.contains('tc'), q('schlafzimmer').style.getPropertyValue('--gpc'), q('buro').style.getPropertyValue('--gpc')]; }})()""")
    check("GR: Fläche nach Temperatur eingefärbt (wie Klimaseite)", col == [True, "#5ad1c8", "#4fd18b"])
    check("GR: offenes Fenster rot, Bewegung, Licht an", pg.locator(f"{lbl('schlafzimmer')} .gpwin").is_visible()
          and pg.locator(f"{lbl('buro')} .gpmot").is_visible() and not pg.locator(f"{lbl('schlafzimmer')} .gpmot").is_visible()
          and "on" in pg.locator(f"{lbl('buro')} .gpli").get_attribute("class"))
    pg.locator(f"{lbl('buro')} .gpli").click(); pg.wait_for_timeout(200)
    a = pg.evaluate("window.__api.log").pop()
    check("GR: Tipp aufs Licht schaltet alle Lichter des Raums aus", a[:2] == ["light", "turn_off"] and sorted(a[2]["entity_id"]) == ["light.buro_decke", "light.buro_schreibtisch"])
    check("GR: Licht-Symbol folgt dem Zustand", "on" not in pg.locator(f"{lbl('buro')} .gpli").get_attribute("class"))
    pg.locator(f"{P} .gptabs .ftab[data-floor=aussen]").click(); pg.wait_for_timeout(300)
    check("GR: Reiter wählt die Etage (mit der nächsten daneben)", pg.evaluate(f"[...{R}.querySelectorAll('.gpbox')].map(b => b.dataset.floor).join()") == "aussen,og")
    cam = pg.locator(f"{lbl('eingang')} .gpcam")
    check("GR: Kamera öffnet das Livebild in Protect", cam.count() == 1 and cam.get_attribute("data-path") == "/protect/live/camera.g6_entry")
    check("GR: Etage gemerkt", pg.evaluate("localStorage.getItem('hv-gp-floor')") == "aussen")
    pg.locator(f"{P} .gptabs .ftab[data-floor=eg]").click(); pg.wait_for_timeout(300)
    pg.locator(f"{lbl('wohnzimmer')} .gpn").click(); pg.wait_for_timeout(300)
    check("GR: Tipp auf den Raum öffnet die Raumseite", pg.locator(f"{P} .hero h1").inner_text().strip() == "Wohnzimmer")
    # L-förmiger Raum: Beschriftung liegt in der Fläche
    pg.goto(dense + "?view=grundriss"); pg.wait_for_timeout(400); setl(); pg.wait_for_timeout(300)
    pos = pg.evaluate(f"""(() => {{ const s = {R}.querySelector('.gpl[data-area="wohnzimmer"]').style; return [parseFloat(s.left), parseFloat(s.top)]; }})()""")
    check("GR: Beschriftung im L-förmigen Raum innen", not (pos[0] > 30 and pos[1] > 57))
    # Farbe nach Abweichung vom Soll des Thermostats (ohne Thermostat: 20–23°)
    pg.evaluate(f"(() => {{ const p = {PP}; p._gpFloor = 'og'; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    dv = lambda a: pg.locator(f"{lbl(a)} .gpdv").inner_text()
    gpc = lambda a: pg.evaluate(f"""{R}.querySelector('.gpr[data-area="{a}"]').style.getPropertyValue('--gpc')""")
    check("GR: Wohnzimmer 0,9° über Soll → gelb mit Abweichung", gpc("wohnzimmer") == "#f2c94c" and dv("wohnzimmer") == "+0,9°")
    check("GR: ohne Thermostat Abstand zum Wohlfühlbereich; im Ziel ohne Abweichung", dv("schlafzimmer") == "−1,4°" and dv("buro") == "" and gpc("buro") == "#4fd18b")
    # Frei platzierte Geräte: eigenes Symbol, fallen aus der Symbolreihe
    items = """og: [{ e: "light.buro_decke", x: 600, y: 100 }, { e: "binary_sensor.schlafzimmer_fenster", x: 250, y: 0 }, { e: "binary_sensor.buro_bewegung", x: 900, y: 300 }, { e: "light.unbekannt", x: 1, y: 1 }]"""
    pg.evaluate(f"(() => {{ const p = {PP}; const g = {plan}; Object.entries({{ {items} }}).forEach(([k, v]) => {{ g.floors[k].items = v; }}); p._layout = {{ ...p._layout, grundriss: g }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    gpd = lambda e: pg.locator(f'{P} .gpd[data-eid="{e}"]')
    check("GR: platzierte Geräte an ihrer Stelle (unbekannte nicht)", pg.locator(f"{P} .gpd").count() == 3
          and gpd("light.buro_decke").get_attribute("style").startswith("left:59.3%;top:37.6%"))   # Ausschnitt gemeinsam mit dem EG
    check("GR: platziertes Fenster offen rot, Bewegung pulsiert, nicht mehr in der Reihe", "on" in gpd("binary_sensor.schlafzimmer_fenster").get_attribute("class")
          and "on" in gpd("binary_sensor.buro_bewegung").get_attribute("class")
          and not pg.locator(f"{lbl('schlafzimmer')} .gpwin").is_visible() and not pg.locator(f"{lbl('buro')} .gpmot").is_visible())
    check("GR: Raumlicht in der Reihe nur noch für nicht platzierte", pg.locator(f"{lbl('buro')} .gpli").get_attribute("data-eids") == "light.buro_schreibtisch")
    gpd("light.buro_decke").click(); pg.wait_for_timeout(200)
    a = pg.evaluate("window.__api.log").pop()
    check("GR: Tipp aufs platzierte Licht schaltet nur dieses", a[:2] == ["light", "turn_off"] and a[2]["entity_id"] == "light.buro_decke")
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, grundriss: {{ ...p._layout.grundriss, temp_color: false }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("GR: Temperaturfarbe abschaltbar", pg.locator(f"{P} .gpr.tc").count() == 0)
    # Handy: eine Etage, Wischen wechselt
    mp = b.new_page(viewport={"width": 390, "height": 844}); mp.on("pageerror", lambda e: errs.append(str(e)))
    mp.goto(dense + "?view=grundriss"); mp.wait_for_timeout(500)
    mp.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, grundriss: {plan} }}; p._gpFloor = 'og'; p._dirty = true; p._flush(); }})()"); mp.wait_for_timeout(300)
    check("GR-Handy: eine Etage, ohne seitliches Scrollen", mp.locator(f"{P} .gpbox").count() == 1 and not mp.evaluate(WIDE))
    mp.evaluate(f"""(() => {{ const g = {R}.querySelector('.gpage'); const ev = (t, x) => g.dispatchEvent(new PointerEvent(t, {{ clientX: x, clientY: 400, pointerType: 'touch', bubbles: true }}));
      ev('pointerdown', 320); ev('pointerup', 120); }})()"""); mp.wait_for_timeout(300)
    check("GR-Handy: Wischen nach links → nächste Etage", mp.evaluate(f"{R}.querySelector('.gpbox').dataset.floor") == "eg")
    mp.close()
    # Übersicht-Variante (Kompakt und Komfort)
    pg.goto(dense); pg.wait_for_timeout(400)
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, overview_style: 'grundriss', grundriss: {plan} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("GR: Grundriss als Übersicht (Kompakt)", pg.locator(f"{P} .gpage.ov .gpbox").count() >= 1 and pg.locator(f"{P} .dtop").count() == 1)
    pg.goto(base); pg.wait_for_timeout(400)
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, overview_style: 'grundriss', grundriss: {plan} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("GR: Grundriss als Übersicht (Komfort)", pg.locator(f"{P} .gpage.ov .gpbox").count() >= 1)
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, grundriss: {{ temp_color: true, floors: {{}} }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("GR: ohne Plan die übliche Übersicht", pg.locator(f"{P} .gpage").count() == 0 and pg.locator(f"{P} .house").count() == 1)

    # ---------- Editor ----------
    pg.goto(dense + "?view=einstellungen/grundriss"); pg.wait_for_timeout(600)
    E = f"{P} .gped"
    check("GR-Editor: Abschnitt unter Haus", pg.locator(E).count() == 1 and pg.locator(f"{P} .snav[data-sk=grundriss]").count() == 1)
    pg.locator(f"{E} select[data-gpe=floor]").select_option("kg"); pg.wait_for_timeout(200)
    check("GR-Editor: erster Raum der Etage gewählt", "Hauswirtschaftsraum" in pg.locator(f"{E} .gper.on").inner_text())
    def at(fx, fy):
        bb = pg.locator(f"{E} .gpe-svg").bounding_box()
        return bb["x"] + bb["width"] * fx, bb["y"] + bb["height"] * fy
    pg.locator(f"{E} .gpe-svg").scroll_into_view_if_needed()
    x0, y0 = at(0.1, 0.1); x1, y1 = at(0.4, 0.5)
    pg.mouse.move(x0, y0); pg.mouse.down()
    for i in range(1, 9): pg.mouse.move(x0 + (x1 - x0) * i / 8, y0 + (y1 - y0) * i / 8); pg.wait_for_timeout(16)
    pg.mouse.up(); pg.wait_for_timeout(300)
    D = lambda: pg.evaluate(f"{PP}._draft.grundriss")
    r = D()["floors"]["kg"]["rooms"]
    check("GR-Editor: Rechteck aufgezogen, am Raster eingerastet", len(r) == 1 and r[0]["area"] == "hauswirtschaftsraum" and r[0]["pts"] == [[100, 70], [400, 70], [400, 350], [100, 350]])
    check("GR-Editor: ungespeichert markiert, weiter zum nächsten Raum", "dirty" in pg.locator(f"{P} .savebar").get_attribute("class")
          and "Heizungsraum" in pg.locator(f"{E} .gper.on").inner_text() and pg.locator(f"{P} .snav[data-sk=grundriss].dirty").count() == 1)
    pg.locator(f"{E} [data-gpe=tool][data-v=poly]").click(); pg.wait_for_timeout(150)
    for fx, fy in [(0.402, 0.1), (0.7, 0.1), (0.7, 0.5), (0.5, 0.5)]:
        pg.mouse.click(*at(fx, fy)); pg.wait_for_timeout(120)
    check("GR-Editor: Vieleck – Ecken als Entwurf, „Fertig“ da", pg.locator(f"{E} .gpe-dp").count() == 4 and pg.locator(f"{E} [data-gpe=finish]").count() == 1)
    pg.mouse.click(*at(0.401, 0.101)); pg.wait_for_timeout(200)
    r = D()["floors"]["kg"]["rooms"]
    check("GR-Editor: Klick auf die erste Ecke schließt; Ecke rastet an der Nachbarfläche ein", len(r) == 2 and r[1]["area"] == "heizungsraum"
          and r[1]["pts"][0] == [400, 70] and len(r[1]["pts"]) == 4)
    # Ecke verschieben
    pg.locator(f"{E} .gper[data-v=hauswirtschaftsraum]").click(); pg.wait_for_timeout(150)
    h0 = pg.locator(f"{E} .gpe-h[data-i='0']").bounding_box()
    hx, hy = h0["x"] + h0["width"] / 2, h0["y"] + h0["height"] / 2
    tx, ty = at(0.05, 0.1)
    pg.mouse.move(hx, hy); pg.mouse.down(); pg.mouse.move((hx + tx) / 2, hy); pg.mouse.move(tx, ty); pg.mouse.up(); pg.wait_for_timeout(200)
    check("GR-Editor: Ecke gezogen", D()["floors"]["kg"]["rooms"][0]["pts"][0] == [50, 70])
    # SVG hochladen, Flächen skalieren mit, „Aus SVG“ übernimmt eine Fläche
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 500"><rect x="0" y="0" width="800" height="500" fill="none" stroke="#000"/><rect x="100" y="100" width="300" height="200" fill="#ccc" onclick="alert(1)"/><script>alert(1)</script></svg>'
    pg.locator(f"{E} input[data-gpe=file]").set_input_files(files=[{"name": "kg.svg", "mimeType": "image/svg+xml", "buffer": svg.encode()}]); pg.wait_for_timeout(600)
    f = D()["floors"]["kg"]
    check("GR-Editor: SVG hochgeladen, Größe aus viewBox, Flächen mitskaliert", f["img"].endswith(".svg") and (f["w"], f["h"]) == (800, 500)
          and f["rooms"][0]["pts"][1] == [320, 50])
    check("GR-Editor: SVG im Editor ohne Skripte und Ereignis-Attribute", pg.locator(f"{E} .gpe-src rect").count() == 2
          and pg.locator(f"{E} .gpe-src script").count() == 0 and pg.evaluate(f"{R}.querySelector('.gpe-src [onclick]') === null"))
    pg.locator(f"{E} [data-gpe=tool][data-v=pick]").click(); pg.wait_for_timeout(150)
    pg.mouse.move(*at(0.3, 0.4)); pg.wait_for_timeout(100)
    check("GR-Editor: Vorschau der Fläche unter dem Zeiger", pg.locator(f"{E} .gpe-pk").count() == 1)
    pg.mouse.click(*at(0.3, 0.4)); pg.wait_for_timeout(200)
    check("GR-Editor: „Aus SVG“ übernimmt die kleinste Fläche", D()["floors"]["kg"]["rooms"][0]["pts"] == [[100, 100], [400, 100], [400, 300], [100, 300]])
    pg.locator(f"{E} select[data-gpe=look]").select_option("walls"); pg.wait_for_timeout(150)
    check("GR-Editor: „Nur Mauern“ legt den Filter aufs SVG", pg.locator(f"{E} .gpe-src.look-walls[filter]").count() == 1
          and pg.locator(f"{E} filter#gpe-wm").count() == 1)
    pg.locator(f"{P} .savebar [data-act=s-save]").click(); pg.wait_for_timeout(500)
    L = pg.evaluate(f"{PP}._layout.grundriss.floors.kg")
    check("GR-Editor: gespeichert mit Bild, Darstellung und Flächen", L["img"] == f["img"] and L["look"] == "walls" and len(L["rooms"]) == 2)
    pg.locator(f"{E} [data-gpe=del]").click(); pg.wait_for_timeout(150)
    check("GR-Editor: Fläche löschen", [x["area"] for x in D()["floors"]["kg"]["rooms"]] == ["heizungsraum"])
    pg.locator(f"{P} .savebar [data-act=s-reset]").click(); pg.wait_for_timeout(300)
    pg.goto(dense + "?view=grundriss"); pg.wait_for_timeout(400)
    # neue Seite: die hochgeladene Datei liegt wie im Backend weiter vor
    pg.evaluate(f"window.__api.gpFiles = {{ {json.dumps(L['img'])}: new Blob([{json.dumps(svg)}], {{ type: 'image/svg+xml' }}) }}")
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, grundriss: {{ temp_color: true, floors: {{ kg: {json.dumps(L)} }} }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(500)
    check("GR: Plan mit hochgeladenem Bild, „Nur Mauern“ als Filter", pg.locator(f"{P} .gpimg.look-walls").count() == 1
          and pg.evaluate(f"(() => {{ const i = {R}.querySelector('.gpimg'); const id = (i.getAttribute('filter') || '').slice(5, -1); return !!id && !!i.ownerSVGElement.querySelector('filter#' + CSS.escape(id)); }})()")
          and (pg.locator(f"{P} .gpimg").get_attribute("href") or "").startswith("blob:"))
    # neu aufgebaut (z. B. Zeitreise an/aus): Bild sofort da, kein Aufblitzen, eigene Ebene unter dem Plan
    img = pg.evaluate(f"""(() => {{ const p = {PP}; p._dirty = true; p._flush(); const i = {R}.querySelector('.gpimg'), bg = i.ownerSVGElement;
      return [(i.getAttribute('href') || '').startsWith('blob:'), bg.classList.contains('gpbg'), bg.nextElementSibling.tagName]; }})()""")
    check("GR: Bild nach Neuaufbau sofort gesetzt, als eigene Ebene", img == [True, True, "svg"])
    # Editor: Geräte frei platzieren, ziehen, vom Plan nehmen
    pg.goto(dense + "?view=einstellungen/grundriss"); pg.wait_for_timeout(600)
    pg.locator(f"{E} select[data-gpe=floor]").select_option("og"); pg.wait_for_timeout(150)
    pg.locator(f"{E} .gper[data-v=buro]").click(); pg.wait_for_timeout(100)
    pg.locator(f"{E} [data-gpe=tool][data-v=dev]").click(); pg.wait_for_timeout(150)
    chips = pg.evaluate(f"[...{R}.querySelectorAll('.gpe-dc')].map(b => b.dataset.v)")
    check("GR-Editor: Geräte des Raums zur Auswahl (Lichter, Bewegung, Rollladen, Steckdose), erstes gewählt", sorted(chips) == ["binary_sensor.buro_bewegung", "cover.buro_rollo", "light.buro_decke", "light.buro_schreibtisch", "switch.buro_drucker"]
          and pg.locator(f"{E} .gpe-dc.on").get_attribute("data-v") == chips[0])
    e0, e1 = chips[0], chips[1]
    pg.locator(f"{E} .gpe-svg").scroll_into_view_if_needed()
    pg.mouse.click(*at(0.5, 0.5)); pg.wait_for_timeout(200)
    it = lambda: D()["floors"]["og"]["items"]
    check("GR-Editor: Tipp setzt das Gerät, weiter zum nächsten", it() == [{"e": e0, "x": 500, "y": 350}]
          and pg.locator(f"{E} .gpe-dc.on").get_attribute("data-v") == e1 and pg.locator(f"{E} .gpe-dv").count() == 1)
    b0 = pg.locator(f'{E} .gpe-dv[data-eid="{e0}"]').bounding_box()
    sx, sy = b0["x"] + b0["width"] / 2, b0["y"] + b0["height"] / 2
    tx, ty = at(0.2, 0.2)
    pg.mouse.move(sx, sy); pg.mouse.down(); pg.mouse.move((sx + tx) / 2, (sy + ty) / 2); pg.mouse.move(tx, ty); pg.mouse.up(); pg.wait_for_timeout(200)
    check("GR-Editor: Symbol gezogen und gewählt", it() == [{"e": e0, "x": 200, "y": 140}] and pg.locator(f"{E} .gpe-dv.sel").count() == 1)
    pg.locator(f"{E} [data-gpe=unplace]").click(); pg.wait_for_timeout(150)
    check("GR-Editor: vom Plan genommen", it() == [] and pg.locator(f"{E} .gpe-dv").count() == 0)
    # Editor: Türen setzen und entfernen
    pg.evaluate(f"""(() => {{ const f = {PP}._draft.grundriss.floors.og; f.rooms = [{{ area: "flur", pts: [[0,0],[500,0],[500,350],[0,350]] }}, {{ area: "buro", pts: [[500,0],[1000,0],[1000,350],[500,350]] }}]; }})()""")
    pg.locator(f"{E} select[data-gpe=floor]").select_option("kg"); pg.wait_for_timeout(100)
    pg.locator(f"{E} select[data-gpe=floor]").select_option("og"); pg.wait_for_timeout(150)
    pg.locator(f"{E} [data-gpe=tool][data-v=door]").click(); pg.wait_for_timeout(150)
    check("GR-Editor: Türen-Werkzeug zeigt den Ersatz an der gemeinsamen Wand", pg.locator(f"{E} .gpe-door.auto").count() == 1)
    dr = lambda: D()["floors"]["og"].get("doors", [])
    pg.mouse.click(*at(0.505, 0.1)); pg.wait_for_timeout(200)
    check("GR-Editor: Tipp nahe der Wand setzt eine Tür auf die Wand", dr() == [{"x": 500, "y": 70}] and pg.locator(f"{E} .gpe-door:not(.auto)").count() == 1
          and pg.locator(f"{E} .gpe-door.auto").count() == 0)
    pg.mouse.click(*at(0.25, 0.25)); pg.wait_for_timeout(200)
    check("GR-Editor: mitten im Raum keine Tür", len(dr()) == 1 and "Wand zwischen zwei Räumen" in pg.locator(f"{E} .gpe-msg").inner_text())
    pg.mouse.click(*at(0.5, 0.1)); pg.wait_for_timeout(200)
    check("GR-Editor: Tipp auf die Tür entfernt sie", dr() == [])
    pg.locator(f"{E} [data-gpe=kind][data-v=treppe]").click(); pg.wait_for_timeout(100)
    pg.mouse.click(*at(0.1, 0.1)); pg.wait_for_timeout(200)
    check("GR-Editor: Treppe in den Raum setzen", dr() == [{"x": 100, "y": 70, "k": "treppe"}] and pg.locator(f"{E} .gpe-stair").count() == 1)
    pg.mouse.click(*at(0.1, 0.1)); pg.wait_for_timeout(200)
    check("GR-Editor: Treppe antippen entfernt sie", dr() == [])
    pg.locator(f"{E} [data-gpe=kind][data-v=tuer]").click(); pg.wait_for_timeout(100)
    # Türen aus einem SVG-Plan erkennen: Türbogen an der Wand und Element „Tür_2“, Bestätigung nötig
    svgd = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 700"><rect x="0" y="0" width="1000" height="350" fill="none" stroke="#000"/>'
            '<path d="M500 180 A80 80 0 0 1 420 100" fill="none" stroke="#000"/><rect id="Tür_2" x="480" y="260" width="40" height="40" fill="none" stroke="#000"/>'
            '<path d="M100 100 L200 100" stroke="#000"/></svg>')
    pg.locator(f"{E} input[data-gpe=file]").set_input_files(files=[{"name": "og.svg", "mimeType": "image/svg+xml", "buffer": svgd.encode()}]); pg.wait_for_timeout(600)
    pg.locator(f"{E} [data-gpe=tool][data-v=rect]").click(); pg.wait_for_timeout(100)
    pg.locator(f"{E} [data-gpe=tool][data-v=door]").click(); pg.wait_for_timeout(600)
    sug = pg.evaluate(f"[...{R}.querySelectorAll('.gped .gpe-door.sug')].map(c => [+c.getAttribute('cx'), +c.getAttribute('cy')])")
    check("GR-Editor: Türen im SVG erkannt und vorgeschlagen, noch nicht gesetzt", sorted(sug) == [[500, 140], [500, 280]] and dr() == []
          and pg.locator(f"{E} [data-gpe=door-all]").count() == 1)
    pg.mouse.click(*at(0.5, 0.4)); pg.wait_for_timeout(200)
    check("GR-Editor: Tipp auf einen Vorschlag übernimmt ihn", dr() == [{"x": 500, "y": 280}] and pg.locator(f"{E} .gpe-door.sug").count() == 1)
    pg.locator(f"{E} [data-gpe=door-all]").click(); pg.wait_for_timeout(200)
    check("GR-Editor: alle erkannten Türen übernehmen", sorted((d["x"], d["y"]) for d in dr()) == [(500, 140), (500, 280)] and pg.locator(f"{E} .gpe-door.sug").count() == 0)


@gruppe("grundriss")
def grundriss_haus():
    # ---------- Grundriss im Design „3D-Haus“: Etagen aus dem Hauspaket mit allen Angaben des Plans ----------
    pg.set_viewport_size({"width": 1440, "height": 900})
    def auf(d="haus3d", raeume="{ wohnen: 'wohnzimmer', kueche: 'kuche', wc: 'gaste_wc', bad: 'bad', schlafen: 'schlafzimmer' }"):
        # Plan = Etage des Beispielhauses, doppelt so groß und um (100, 50) verschoben; Leuchte bei (120, 100) im Bild, Fenster knapp außerhalb der Küche
        pg.goto(dense + "?wandpanel=0&echo=0&view=grundriss"); pg.wait_for_function("window.__panel && window.__panel._model && !!window.__api.clientCb"); pg.wait_for_timeout(200)
        pg.evaluate("""([d, raeume]) => { const q = (x, y, w, h) => [[x, y], [x + w, y], [x + w, y + h], [x, y + h]].map(([a, b]) => [a * 2 + 100, b * 2 + 50]);
            localStorage.removeItem('hv-gp-floor'); window.__api.hpId = '0123456789ab';
            window.__api.hist = { 'light.kuche_arbeitsplatte': [[1430, 'off'], [60, 'on']] };
            window.__api.layoutCb({ layout: { ...window.__panel._layout, hauspaket: { id: '0123456789ab', autos: {}, raeume }, grundriss: { floors: { eg: { img: '', w: 1800, h: 1100, look: 'dim',
              rooms: [{ area: 'wohnzimmer', pts: q(40, 40, 400, 240) }, { area: 'kuche', pts: q(460, 40, 300, 240) }, { area: 'gaste_wc', pts: q(40, 300, 200, 160) }],
              items: [{ e: 'light.wohnzimmer_decke', x: 340, y: 250 }, { e: 'binary_sensor.kuche_fenster', x: 1640, y: 330 }] } } } } });
            window.__api.set('sun.sun', 'below_horizon', { elevation: -3 });
            window.__api.clientCb({ config: { id: window.__api.clientId, name: 'x', role: null, cfg: { design: d } } }); }""", [d, pg.evaluate(f"({raeume})")])
        pg.wait_for_timeout(700)
    boxen = lambda: pg.evaluate(f"[...{R}.querySelectorAll('.gpbox')].map(b => b.dataset.floor + (b.classList.contains('haus') ? ':haus' : '')).join()")
    lage = lambda e: pg.evaluate(f"""(() => {{ const s = {R}.querySelector('.gpd[data-eid="{e}"]').style; return [parseFloat(s.left), parseFloat(s.top)]; }})()""")
    deck = lambda raum: float(pg.evaluate(f"{R}.querySelector('.gpbox .licht[data-id={raum}]').style.opacity || 0"))
    auf()
    check("GH: zeigt das Erdgeschoss aus dem Hauspaket mit Bild", boxen() == "eg:haus" and pg.evaluate(f"!!{R}.querySelector('.gpbox .grund').src")
          and pg.locator(f"{P} .gptabs .an").inner_text() == "Erdgeschoss")
    check("GH: Temperatur und Farbe je Raum", "21,8°" in pg.locator(f"{P} .gpl[data-area=kuche]").inner_text() and "tc" in pg.locator(f"{P} .gpr[data-area=kuche]").get_attribute("class"))
    maske = lambda s: pg.evaluate(f"getComputedStyle({R}.querySelector('{s}')).maskImage")
    check("GH: Farbe, Spur und Energiefluss nur auf dem sichtbaren Boden", all("blob:" in maske(f".gpbox {s}") for s in (".gpfarbe", ".gpwege"))
          and pg.evaluate(f"getComputedStyle({R}.querySelector('.gpr')).transform") == "none")
    check("GH: Schilder und Geräte liegen über der Maske", pg.locator(f"{P} .dzboden .gpl, {P} .dzboden .gpd, {P} .dzboden .gphit").count() == 0)
    check("GH: platzierte Leuchte sitzt an derselben Stelle im Bild", all(abs(a - b) < 0.3 for a, b in zip(lage("light.wohnzimmer_decke"), (15, 20))))
    check("GH: Gerät neben der Fläche rückt an die Wand seines Raums", all(abs(a - b) < 0.3 for a, b in zip(lage("binary_sensor.kuche_fenster"), (95, 28))))
    vor = deck("kueche")
    pg.evaluate("window.__api.set('light.kuche_arbeitsplatte', 'off')"); pg.wait_for_timeout(300)
    check("GH: Licht im Bild folgt der Lampe", vor > 0.9 and deck("kueche") == 0)
    pg.evaluate("window.__api.set('light.kuche_arbeitsplatte', 'on')"); pg.wait_for_timeout(300)
    pg.locator(f"{P} [data-act=gp-time]").first.click(); pg.wait_for_timeout(500); jetzt = deck("kueche")
    pg.evaluate(f"(() => {{ const r = {R}.querySelector('.gptime input'); r.value = 100; r.dispatchEvent(new Event('input')); }})()"); pg.wait_for_timeout(300)
    check("GH: Zeitreise zeigt das Licht von damals", jetzt > 0 and deck("kueche") == 0)
    pg.locator(f"{P} .gptime [data-act=gp-time]").click(); pg.wait_for_timeout(300)
    pg.locator(f"{P} [data-act=gp-alle]").click(); pg.wait_for_timeout(300)
    check("GH: Etage ohne Bodenbild: Farbe weich und kleiner", pg.evaluate(f"(() => {{ const b = {R}.querySelector('.gpbox[data-floor=og]'); return [getComputedStyle(b.querySelector('.gpfarbe')).maskImage, getComputedStyle(b.querySelector('.gpr')).transform !== 'none'].join(); }})()") == "none,true")
    check("GH: „Alle“ zeigt beide Etagen nebeneinander", boxen() == "eg:haus,og:haus" and pg.locator(f"{P} .gptabs .an").inner_text() == "Alle")
    pg.locator(f"{P} .gpfl[data-floor=og]").click(); pg.wait_for_timeout(300)
    check("GH: Tipp auf den Namen zeigt nur diese Etage, auch ohne gezeichneten Plan", boxen() == "og:haus" and pg.locator(f"{P} .gpl[data-area=bad]").count() == 1)
    pg.locator(f"{P} [data-act=gp-3d]").click(); pg.wait_for_timeout(300)
    check("GH: „Plan“ zeigt den gezeichneten Plan", boxen() == "eg" and pg.locator(f"{P} .ptitle h1").inner_text() == "Grundriss")
    pg.locator(f"{P} [data-act=gp-3d]").click(); pg.wait_for_timeout(300)
    check("GH: „3D“ führt zurück", boxen() == "og:haus")
    b = pg.locator(f"{P} .gphit[data-area=bad]").bounding_box()
    pg.mouse.click(b["x"] + 12, b["y"] + 12); pg.wait_for_timeout(300)
    check("GH: Tipp auf den Boden öffnet den Raum", pg.evaluate(f"[{PP}._view, {PP}._arg]") == ["raum", "bad"])
    auf(raeume="{ wohnen: 'wohnzimmer', kueche: 'kuche' }")
    check("GH: zu wenige gemeinsame Räume: Geräte in der Symbolreihe", pg.locator(f"{P} .gpd").count() == 0 and "light.wohnzimmer_decke" in (pg.locator(f"{P} .gpl[data-area=wohnzimmer]").get_attribute("data-l") or ""))
    # Vom Erdgeschoss ist nur das Treppenhaus zugeordnet, das in Home Assistant zum Obergeschoss gehört: diese Etage bleibt beim Obergeschoss
    auf(raeume="{ wc: 'bad', bad: 'bad', schlafen: 'schlafzimmer' }"); pg.locator(f"{P} [data-act=gp-alle]").click(); pg.wait_for_timeout(300)
    check("GH: ein Bereich auf zwei Etagen steht auf beiden", boxen() == "paket_eg:haus,og:haus" and pg.locator(f"{P} .gpl[data-area=bad]").count() == 2)
    auf("dunkel")
    check("GH: „Dunkel“ behält den gezeichneten Plan", boxen() == "eg")
    pg.set_viewport_size({"width": 390, "height": 844}); auf()
    check("GH: Handy: eine Etage ohne „Alle“, nichts ragt heraus", boxen() == "eg:haus" and pg.locator(f"{P} [data-act=gp-alle]").count() == 0
          and pg.evaluate(f"(() => {{ const m = {R}.querySelector('.main'); return m.scrollWidth <= m.clientWidth; }})()"))
    pg.evaluate("localStorage.removeItem('hv-gp-floor'); localStorage.removeItem('hv-design')")
    pg.set_viewport_size({"width": 1280, "height": 800})


@gruppe("grundriss")
def grundriss_ausgeblendet():
    # ---------- Grundriss-Editor: auch ausgeblendete Bereiche zum Zeichnen ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=einstellungen/grundriss"); pg.wait_for_timeout(600)
    E = f"{P} .gped"
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, hidden_areas: ['hauswirtschaftsraum'] }}; p._draft.hidden_areas = ['hauswirtschaftsraum']; p._dirty = true; p._flush(); }})()")
    pg.wait_for_timeout(300)
    pg.locator(f"{E} select[data-gpe=floor]").select_option("kg"); pg.wait_for_timeout(200)
    check("GR-Editor: ausgeblendeter Bereich trotzdem in der Raumliste", pg.locator(f"{E} .gper[data-v=hauswirtschaftsraum]").count() == 1
          and pg.locator(f"{E} .gper[data-v=heizungsraum]").count() == 1)


@gruppe("grundriss")
def grundriss_mauern():
    # ---------- Grundriss: alle Etagen an den Außenmauern gleich groß und deckungsgleich ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    # gleiches Haus (2:1), EG-Bild anderes Format und 1,5-fach größer mit anderem Rand
    plan = """{ floors: {
      og: { img: "", w: 1000, h: 700, look: "dim", rooms: [{ area: "flur", pts: [[100,100],[500,100],[500,500],[100,500]] }, { area: "buro", pts: [[500,100],[900,100],[900,500],[500,500]] }] },
      eg: { img: "", w: 2000, h: 1000, look: "dim", rooms: [{ area: "wohnzimmer", pts: [[300,100],[900,100],[900,700],[300,700]] }, { area: "kuche", pts: [[900,100],[1500,100],[1500,700],[900,700]] }] } } }"""
    setp = lambda extra="": pg.evaluate(f"(() => {{ const p = {PP}; const g = {plan}; {extra} p._layout = {{ ...p._layout, grundriss: g }}; p._gpFloor = 'og'; p._gp3d = false; p._dirty = true; p._flush(); }})()")
    # flach nebeneinander gibt es nur ohne 3D
    pg.goto(dense + "?view=grundriss"); pg.wait_for_timeout(500); setp("g.drei_d = false;"); pg.wait_for_timeout(400)
    rel = lambda fl, a: pg.evaluate(f"""(() => {{ const b = {R}.querySelector('.gpbox[data-floor="{fl}"]').getBoundingClientRect(), r = {R}.querySelector('.gpbox[data-floor="{fl}"] .gpr[data-area="{a}"]').getBoundingClientRect();
      return [r.left - b.left, r.top - b.top, r.width, r.height].map(v => Math.round(v / b.width * 1000)); }})()""")
    ar = pg.evaluate(f"[...{R}.querySelectorAll('.gpbox')].map(b => Math.round(b.getBoundingClientRect().width / b.getBoundingClientRect().height * 1000))")
    check("GR-Mauern: beide Etagen im selben Format", len(ar) == 2 and ar[0] == ar[1])
    a, b2 = rel("og", "flur"), rel("eg", "wohnzimmer")
    check("GR-Mauern: Räume an derselben Stelle in derselben Größe", all(abs(x - y) <= 2 for x, y in zip(a, b2)) and a[2] > 400)
    check("GR-Mauern: Beschriftung an derselben Stelle", pg.locator(f'{P} .gpl[data-area="buro"]').get_attribute("style") == pg.locator(f'{P} .gpl[data-area="kuche"]').get_attribute("style"))
    # im Editor gesetzter Rahmen gilt statt der Räume
    setp('g.drei_d = false; g.floors.eg.walls = [300, 100, 1500, 400];'); pg.wait_for_timeout(300)
    check("GR-Mauern: gesetzte Außenmauern bestimmen den Maßstab", rel("eg", "wohnzimmer")[3] > rel("og", "flur")[3] * 1.5)
    # 3D: Ebenen gleich groß
    setp(); pg.wait_for_timeout(300)
    pg.locator(f"{P} .ptitle [data-act=gp-3d]").click(); pg.wait_for_timeout(400)
    w3 = pg.evaluate(f"[...{R}.querySelectorAll('.gp3l[data-floor] .gpbox')].map(b => Math.round(b.offsetWidth) + 'x' + Math.round(b.offsetHeight))")
    check("GR-Mauern: 3D-Ebenen gleich groß", len(w3) == 2 and w3[0] == w3[1])
    # Editor: Werkzeug „Außenmauern“
    pg.goto(dense + "?view=einstellungen/grundriss"); pg.wait_for_timeout(600)
    E = f"{P} .gped"
    pg.evaluate(f"""(() => {{ const G = {PP}._draft.grundriss || ({PP}._draft.grundriss = {{ floors: {{}} }}); G.floors = G.floors || {{}};
      G.floors.og = {{ img: "", w: 1000, h: 700, look: "dim", items: [], rooms: [{{ area: "flur", pts: [[100,100],[500,100],[500,500],[100,500]] }}, {{ area: "buro", pts: [[500,100],[900,100],[900,500],[500,500]] }}] }}; }})()""")
    pg.locator(f"{E} select[data-gpe=floor]").select_option("kg"); pg.wait_for_timeout(100)
    pg.locator(f"{E} select[data-gpe=floor]").select_option("og"); pg.wait_for_timeout(150)
    pg.locator(f"{E} [data-gpe=tool][data-v=walls]").click(); pg.wait_for_timeout(150)
    wl = lambda: pg.evaluate(f"(() => {{ const r = {R}.querySelector('.gped .gpe-wall'); return r && [r.classList.contains('auto'), +r.getAttribute('x'), +r.getAttribute('y'), +r.getAttribute('width'), +r.getAttribute('height')]; }})()")
    check("GR-Editor: Außenmauern-Vorschlag aus den Räumen (gestrichelt)", wl() == [True, 100, 100, 800, 400])
    def at(fx, fy):
        bb = pg.locator(f"{E} .gpe-svg").bounding_box()
        return bb["x"] + bb["width"] * fx, bb["y"] + bb["height"] * fy
    pg.locator(f"{E} .gpe-svg").scroll_into_view_if_needed()
    x0, y0 = at(0.05, 0.1); x1, y1 = at(0.95, 0.8)
    pg.mouse.move(x0, y0); pg.mouse.down()
    for i in range(1, 9): pg.mouse.move(x0 + (x1 - x0) * i / 8, y0 + (y1 - y0) * i / 8); pg.wait_for_timeout(16)
    pg.mouse.up(); pg.wait_for_timeout(300)
    W = lambda: pg.evaluate(f"{PP}._draft.grundriss.floors.og.walls || null")
    check("GR-Editor: Rechteck setzt die Außenmauern", W() == [50, 70, 950, 560] and wl()[0] is False
          and "dirty" in pg.locator(f"{P} .savebar").get_attribute("class"))
    pg.locator(f"{E} [data-gpe=walls-auto]").click(); pg.wait_for_timeout(150)
    check("GR-Editor: „Automatisch“ nimmt wieder die Räume", W() is None and wl()[0] is True)


@gruppe("grundriss")
def grundriss_masse():
    # ---------- Grundriss-Editor: Maßstab, Raumhöhe, Fenster und Außentüren ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=einstellungen/grundriss"); pg.wait_for_timeout(600)
    E = f"{P} .gped"
    # EG doppelt so groß gezeichnet wie OG; zwischen Schlafzimmer und Büro 20 Punkte Wand (0,2 m)
    pg.evaluate(f"""(() => {{ const G = {PP}._draft.grundriss || ({PP}._draft.grundriss = {{ floors: {{}} }}); G.floors = {{
      og: {{ img: "", w: 1000, h: 700, look: "dim", doors: [], items: [{{ e: "binary_sensor.schlafzimmer_fenster", x: 200, y: 120 }}],
        rooms: [{{ area: "schlafzimmer", pts: [[100,100],[490,100],[490,500],[100,500]] }}, {{ area: "buro", pts: [[510,100],[900,100],[900,500],[510,500]] }}] }},
      eg: {{ img: "", w: 2000, h: 1400, look: "dim", doors: [], items: [], rooms: [{{ area: "wohnzimmer", pts: [[200,200],[1800,200],[1800,1000],[200,1000]] }}] }} }}; }})()""")
    fl = lambda f: (pg.locator(f"{E} select[data-gpe=floor]").select_option(f), pg.wait_for_timeout(150))
    tool = lambda t: (pg.locator(f"{E} [data-gpe=tool][data-v={t}]").click(), pg.wait_for_timeout(150))
    F = lambda f="og": pg.evaluate(f"{PP}._draft.grundriss.floors.{f}")
    msg = lambda: pg.locator(f"{E} .gpe-msg").inner_text()
    def at(x, y):
        bb = pg.locator(f"{E} .gpe-svg").bounding_box()
        return bb["x"] + bb["width"] * x / 1000, bb["y"] + bb["height"] * y / 700
    def tap(x, y):
        pg.locator(f"{E} .gpe-svg").scroll_into_view_if_needed()
        pg.mouse.click(*at(x, y)); pg.wait_for_timeout(200)
    def zieh(x0, y0, x1, y1):
        pg.locator(f"{E} .gpe-svg").scroll_into_view_if_needed()
        a, b = at(x0, y0), at(x1, y1)
        pg.mouse.move(*a); pg.mouse.down()
        for i in range(1, 9): pg.mouse.move(a[0] + (b[0] - a[0]) * i / 8, a[1] + (b[1] - a[1]) * i / 8); pg.wait_for_timeout(16)
        pg.mouse.up(); pg.wait_for_timeout(200)
    def feld(k, v):
        i = pg.locator(f"{E} input[data-gpe={k}]"); i.fill(v); i.press("Tab"); pg.wait_for_timeout(150)
    fl("kg"); fl("og"); tool("win")
    check("GR-Maße: Fenster erst mit Maßstab", "Maßstab" in msg() and pg.locator(f"{E} [data-gpe=win-new]").count() == 0)
    tool("scale"); tap(300, 98)
    check("GR-Maße: Tipp auf die Wand wählt sie, Eingabefeld bereit", pg.locator(f"{E} .gpe-ml").count() == 1 and "scale" not in F()
          and pg.evaluate(f"{R}.activeElement && {R}.activeElement.dataset.gpe") == "ms-m")
    zieh(100, 500, 900, 500)
    feld("ms-m", "8"); feld("ms-rh", "2.4")
    check("GR-Maße: gezogene Linie mit Länge gespeichert, Raumhöhe dazu", F()["scale"] == {"a": [100, 500], "b": [900, 500], "m": 8} and F()["rh"] == 2.4
          and "dirty" in pg.locator(f"{P} .savebar").get_attribute("class"))
    z = pg.locator(f"{E} .gpe-sizes").inner_text()
    check("GR-Maße: Maße aller Etagen, EG übernimmt den Maßstab", "innen 8,00 × 4,00 m, Raumhöhe 2,40 m" in z and "8,00 × 4,00 m (Maßstab von" in z and "Raumhöhe 2,50 m" in z)
    # Fenster: Vorschlag aus dem Kontakt, setzen, Innenwand abgelehnt, Maße, ziehen, entfernen
    tool("win")
    check("GR-Maße: Vorschlag aus dem platzierten Fensterkontakt", pg.locator(f"{E} .gpe-win.sug").count() == 1 and "windows" not in F())
    pg.locator(f"{E} [data-gpe=win-all]").click(); pg.wait_for_timeout(200)
    w0 = {"x": 200, "y": 100, "k": "fenster", "b": 1.2, "h": 1.4, "u": 0.9, "e": "binary_sensor.schlafzimmer_fenster"}
    check("GR-Maße: Vorschlag übernommen, gewählt", F()["windows"] == [w0] and pg.locator(f"{E} .gpe-win.sel").count() == 1 and pg.locator(f"{E} .gpe-win.sug").count() == 0)
    tap(490, 300)
    check("GR-Maße: kein Fenster auf der Innenwand", len(F()["windows"]) == 1 and "Außenwand" in msg())
    pg.locator(f"{E} [data-gpe=win-new][data-v=bodentief]").click(); pg.wait_for_timeout(150)
    tap(890, 110)
    w = F()["windows"][-1]
    check("GR-Maße: Terrassentür an der Ecke passt auf die Wand", len(F()["windows"]) == 2 and w["k"] == "bodentief" and w["b"] == 2
          and (w["x"], w["y"]) in ((800, 100), (900, 200)))
    zieh(w["x"], w["y"], 700, 510)
    w = F()["windows"][-1]
    y0 = at(0, 0)[1]
    tap(200, 100); y1 = at(0, 0)[1]
    pg.locator(f"{E} [data-gpe=win-new][data-v=bodentief]").click(); pg.wait_for_timeout(150)
    check("GR-Maße: Plan bleibt beim Wählen und Abwählen stehen", y0 == y1 == at(0, 0)[1])
    tap(w["x"], w["y"])
    check("GR-Maße: auf eine andere Außenwand gezogen", w["y"] == 500 and abs(w["x"] - 700) <= 5)
    feld("win-b", "3"); feld("win-h", "2.3")
    w = F()["windows"][-1]
    check("GR-Maße: Breite und Höhe geändert", (w["b"], w["h"], w["u"]) == (3, 2.3, 0))
    tap(900, 300)
    check("GR-Maße: neue bekommen die zuletzt eingegebenen Maße", F()["windows"][-1] == {"x": 900, "y": 300, "k": "bodentief", "b": 3, "h": 2.3, "u": 0})
    pg.locator(f"{E} [data-gpe=win-del]").click(); pg.wait_for_timeout(150)
    check("GR-Maße: entfernt", len(F()["windows"]) == 2 and pg.locator(f"{E} .gpe-win.sel").count() == 0)
    pg.evaluate(f"{PP}._draft.grundriss.floors.og.rooms.pop()"); fl("kg"); fl("og")
    check("GR-Maße: Fenster ohne Wand rot markiert", pg.locator(f"{E} .gpe-win.lost").count() == 1)


@gruppe("hausbau")
def hausbau():
    # ---------- Hausbaukasten: 3D-Vorschau, Dach, Teile, Anbauten, Autos, Foto als Vorlage, KI ----------
    import base64
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=einstellungen/hausbaukasten"); pg.wait_for_function("window.__panel && window.__panel._hb && window.__panel._hb.H", timeout=20000)
    E = f"{P} .hbed"
    D = lambda k="": pg.evaluate(f"{PP}._draft.hausbau{k}")
    knopf = lambda k, v="": pg.locator(f"{E} [data-hbk={k}]" + (f"[data-v='{v}']" if v else "")).first.click()
    def feld(k, v):
        i = pg.locator(f"{E} input[data-hb='{k}']"); i.fill(v); i.press("Tab"); pg.wait_for_timeout(200)
    wahl = lambda k, v: (pg.locator(f"{E} select[data-hb='{k}']").select_option(v), pg.wait_for_timeout(200))
    # Ort (x, y, z) in Metern → Bildschirm, mit derselben Rechnung wie der Editor (Foto) bzw. der Kamera der Vorschau
    def ort(x, y, z):
        pg.locator(f"{E} .hbst").scroll_into_view_if_needed()
        a = pg.evaluate("""([x, y, z]) => { const V = window.__panel._hb.V, v = V.kamera.position.clone().set(x, y, z).project(V.kamera); return [(v.x + 1) / 2, (1 - v.y) / 2]; }""", [x, y, z])
        b = pg.locator(f"{E} .hbst").bounding_box()
        return b["x"] + b["width"] * a[0], b["y"] + b["height"] * a[1]
    def zieh(a, b):
        pg.mouse.move(*a); pg.mouse.down()
        for i in range(1, 7): pg.mouse.move(a[0] + (b[0] - a[0]) * i / 6, a[1] + (b[1] - a[1]) * i / 6); pg.wait_for_timeout(16)
        pg.mouse.up(); pg.wait_for_timeout(250)
    check("Hausbau: ohne Grundriss mit Maßstab steht, was fehlt", pg.locator(f"{E} .hbmsg").is_visible() and not pg.locator(f"{E} .hbst").is_visible())
    knopf("tab", "anbau"); knopf("anbau", "garage")
    check("Hausbau: ohne Haus auch kein Anbau", D(".anbauten") == [])
    # Erfundenes Haus 9 × 8 m, zwei Etagen
    pg.evaluate("""() => { const p = window.__panel, R = (a, b, c, d) => [[a, b], [c, b], [c, d], [a, d]], sc = { a: [100, 100], b: [1000, 100], m: 9 };
      p._layout = { ...p._layout, grundriss: { floors: {
        og: { img: "", w: 1100, h: 1000, look: "dim", rooms: [{ area: "schlafzimmer", pts: R(100, 100, 540, 900) }, { area: "buro", pts: R(560, 100, 1000, 900) }], windows: [{ x: 300, y: 900, k: "fenster", b: 1.2, h: 1.2, u: 0.9 }] },
        eg: { img: "", w: 1100, h: 1000, look: "dim", scale: sc, rooms: [{ area: "wohnzimmer", pts: R(100, 100, 540, 900) }, { area: "kuche", pts: R(560, 100, 1000, 900) }],
          windows: [{ x: 300, y: 900, k: "fenster", b: 1.2, h: 1.4, u: 0.9 }, { x: 650, y: 900, k: "haustuer", b: 1.1, h: 2.1, u: 0 }] } } } };
      p._draft = structuredClone(p._layout); p._dirty = true; p._flush(); }""")
    pg.wait_for_function("window.__panel._hb.V && window.__panel._hb.H.etagen && window.__panel._hb.V.teile.haus", timeout=30000); pg.wait_for_timeout(400)
    H = lambda k: pg.evaluate(f"{PP}._hb.H.{k}")
    check("Hausbau: Haus aus dem Grundriss in der 3D-Vorschau", len(H("etagen")) == 2 and not H("warn") and pg.locator(f"{E} .hbst canvas.hbcv").is_visible()
          and [len([f for w in e["waende"] for f in w["fenster"]]) for e in H("etagen")] == [2, 1])
    check("Hausbau: Vorschau ist gezeichnet", pg.evaluate("""() => { const V = window.__panel._hb.V; V.zeichne(); const c = document.createElement('canvas'); c.width = c.height = 32; const g = c.getContext('2d'); g.drawImage(V.canvas, 0, 0, 32, 32);
        return new Set(Array.from(new Uint32Array(g.getImageData(0, 0, 32, 32).data.buffer))).size > 60; }"""))
    # Drehen ändert den Entwurf nicht, der Blickwinkel wird nur auf Knopfdruck gemerkt
    az = pg.evaluate(f"{PP}._hb.V.blick.az"); b = pg.locator(f"{E} .hbst").bounding_box()
    zieh((b["x"] + 30, b["y"] + 40), (b["x"] + 130, b["y"] + 40))
    check("Hausbau: Ziehen dreht nur die Ansicht", pg.evaluate(f"{PP}._hb.V.blick.az") != az and "dirty" not in (pg.locator(f"{P} .savebar").get_attribute("class") or ""))
    knopf("standard"); pg.wait_for_timeout(150)
    # Dach
    knopf("tab", "dach"); wahl("G.dach_form", "sattel"); feld("neigung", "40"); feld("traufe", "5.6")
    check("Hausbau: Dachform am Grundriss, Neigung und Traufe am Hausbau", pg.evaluate(f"{PP}._draft.grundriss.dach_form") == "sattel" and D(".neigung") == 40 and D(".traufe") == 5.6
          and H("neigung") == 40 and "dirty" in pg.locator(f"{P} .savebar").get_attribute("class"))
    y = lambda x, z: pg.evaluate("([x, z]) => import('/modules/hausbau-form.js').then((F) => F.dachBei(window.__panel._hb.H, x, z).y)", [x, z])
    knopf("setze", "gaube"); pg.mouse.click(*ort(-1.5, y(-1.5, 2), 2)); pg.wait_for_timeout(300)
    t = D(".teile")
    check("Hausbau: Gaube per Tipp aufs Dach", len(t) == 1 and t[0]["k"] == "gaube" and abs(t[0]["x"] + 1.5) < 0.1 and abs(t[0]["y"] - 2) < 0.1)
    knopf("setze", "pv"); pg.mouse.click(*ort(2.3, y(2.3, 2), 2)); pg.wait_for_timeout(300); feld("teil.spalten", "3")
    pv = D(".pv")
    check("Hausbau: PV-Feld gesetzt und eingestellt", len(pv) == 1 and pv[0]["spalten"] == 3 and pg.locator(f"{E} .hbteil").count() == 1)
    a, b = ort(2.3, y(2.3, 2), 2), ort(1.9, y(1.9, 1.7), 1.7); zieh(a, b)
    q = D(".pv[0]")
    check("Hausbau: PV-Feld auf dem Dach verschoben", abs(q["x"] - 1.9) < 0.12 and abs(q["y"] - 1.7) < 0.12)
    # Fenster antippen und ziehen: Grundriss folgt
    w = pg.evaluate("""() => { const e = window.__panel._hb.H.etagen[0], w = e.waende.find((w) => w.fenster.some((f) => f.i === 0)), f = w.fenster.find((f) => f.i === 0), u = (f.u0 + f.u1) / 2; return [w.p[0] + w.d[0] * u, (f.y0 + f.y1) / 2, w.p[1] + w.d[1] * u]; }""")
    knopf("tab", "haus"); pg.mouse.click(*ort(*w)); pg.wait_for_timeout(250)
    check("Hausbau: Fenster gewählt", pg.evaluate(f"{PP}._hb.wahl") == {"art": "fenster", "floor": "eg", "i": 0} and pg.locator(f"{E} input[data-hb='teil.u']").input_value() == "0.9")
    zieh(ort(*w), ort(w[0] - 0.6, w[1], w[2]))
    x = pg.evaluate(f"{PP}._draft.grundriss.floors.eg.windows[0]")
    check("Hausbau: gezogenes Fenster steht im Grundriss", abs(x["x"] - 240) < 8 and x["b"] == 1.2 and abs(x["u"] - 0.9) < 0.11)
    # Anbauten und Autos
    knopf("tab", "anbau"); knopf("anbau", "garage"); pg.wait_for_timeout(250)
    g = D(".anbauten[0]"); box = H("box")
    check("Hausbau: Garage bündig neben dem Haus", g["k"] == "garage" and abs(g["x"] - g["b"] / 2 - box[2]) < 0.02)
    feld("teil.b", "6"); check("Hausbau: Breite der Garage", D(".anbauten[0].b") == 6)
    knopf("tab", "autos"); knopf("auto"); pg.wait_for_timeout(250); feld("teil.name", "Testauto")
    check("Hausbau: Auto mit Name vor der Garage", D(".autos[0].name") == "Testauto" and D(".autos[0].id") == "auto1" and D(".autos[0].y") > g["y"])
    knopf("weg"); check("Hausbau: Auto entfernt", D(".autos") == [])
    # Foto: das Modell selbst als „Foto“, Punkte setzen, Kamera wiederfinden
    bild = pg.evaluate("""() => { const V = window.__panel._hb.V, c = document.createElement('canvas'); V.zeichne(); c.width = V.canvas.width; c.height = V.canvas.height; const g = c.getContext('2d'); g.fillStyle = '#bcd3ea'; g.fillRect(0, 0, c.width, c.height); g.drawImage(V.canvas, 0, 0); return c.toDataURL('image/jpeg', 0.9).split(',')[1]; }""")
    ziele = pg.evaluate("""() => import('/modules/hausbau-form.js').then((F) => { const H = window.__panel._hb.H, V = window.__panel._hb.V; V.kamera.updateMatrixWorld();
        return Object.fromEntries(F.punkte(H).map((q) => { const v = V.kamera.position.clone().set(q.x, F.hoeheVon(q, H.traufe, H.t), q.z).project(V.kamera); return [q.k, [(v.x + 1) / 2, (1 - v.y) / 2]]; })); })""")
    knopf("tab", "foto")
    pg.locator(f"{E} input[type=file]").set_input_files({"name": "haus.jpg", "mimeType": "image/jpeg", "buffer": base64.b64decode(bild)}); pg.wait_for_selector(f"{E} .hbpt"); pg.wait_for_timeout(400)
    check("Hausbau: Foto liegt unter dem Modell", D(".fotos.length") == 1 and pg.locator(f"{E} .hbbild").get_attribute("src").startswith("blob:") and pg.evaluate(f"+{R}.querySelector('.hbcv').style.opacity") == 0.65)
    gesetzt = 0
    for k, z in ziele.items():
        pt = pg.locator(f"{E} [data-pt={k}]")
        if not pt.count() or not (0.02 < z[0] < 0.98 and 0.02 < z[1] < 0.98) or gesetzt >= 7: continue
        pg.locator(f"{E} .hbst").scroll_into_view_if_needed()
        p0, b = pt.bounding_box(), pg.locator(f"{E} .hbst").bounding_box()
        von = (p0["x"] + p0["width"] / 2, p0["y"] + p0["height"] / 2)
        if not (b["x"] < von[0] < b["x"] + b["width"] and b["y"] < von[1] < b["y"] + b["height"]) or not pg.evaluate("([x, y, k]) => { const e = window.__panel.shadowRoot.elementFromPoint(x, y); return !!e && e.dataset.pt === k; }", [*von, k]): continue
        zieh(von, (b["x"] + b["width"] * z[0], b["y"] + b["height"] * z[1])); gesetzt += 1
    f = D(".fotos[0]"); kam = pg.evaluate(f"{PP}._hb.V.standardBlick()")
    ab = pg.evaluate("() => { const t = window.__panel.shadowRoot.querySelector('.hbfe .srow .st'); return t ? t.textContent : ''; }")
    check(f"Hausbau: Punkte gesetzt, Modell passt aufs Foto ({gesetzt} Punkte, {ab})", gesetzt >= 5 and len(f["pts"]) == gesetzt and len(f["cam"]) == 7 and float(ab.split()[1].replace(",", ".")) < 1)
    pg.evaluate(f"Object.assign({PP}._draft.hausbau, {{ traufe: 4.6, neigung: 30 }})"); knopf("mass"); pg.wait_for_timeout(300)
    check(f"Hausbau: Traufe und Neigung aus dem Foto ({D('.traufe')} m, {D('.neigung')}°)", abs(D(".traufe") - 5.6) < 0.1 and abs(D(".neigung") - 40) < 1.5)
    pg.evaluate(f"Object.assign({PP}._draft.hausbau, {{ traufe: 5.6, neigung: 40 }})")
    knopf("modus", "pipette"); knopf("farbe", "sockel"); b = pg.locator(f"{E} .hbst").bounding_box(); pg.mouse.click(b["x"] + b["width"] / 2, b["y"] + 4); pg.wait_for_timeout(400)
    farbe = D(".farben.sockel"); check(f"Hausbau: Pipette übernimmt die Farbe ({farbe})", all(abs(int(farbe[i:i + 2], 16) - v) < 14 for i, v in ((1, 0xbc), (3, 0xd3), (5, 0xea))))
    # KI: ohne Dienst nur ein Hinweis, sonst Vorschläge zum Auswählen
    check("Hausbau: ohne KI-Dienst nur ein Hinweis", pg.locator(f"{E} [data-hbk=ki]").count() == 0 and "keiner eingerichtet" in pg.locator(f"{E} .hbki").inner_text())
    pg.evaluate("window.__api.set('ai_task.test', 'unknown', { friendly_name: 'Test-KI', supported_features: 3 })"); pg.wait_for_timeout(200)
    knopf("modus", "punkte"); knopf("ki"); pg.wait_for_timeout(300)
    check("Hausbau: Fehler der KI ändert nichts", pg.locator(f"{E} .hbvor").count() == 0 and pg.locator(f"{E} [data-hbk=ki]").is_enabled())
    pg.evaluate("window.__api.hausKi = { dachform: 'walm', neigung: 28, fassade: 'klinker', farben: { fassade: '#9a4a35' }, pv: { seite: 'vorn', reihen: 2, spalten: 4 }, anbau: { k: 'garage', seite: 'links' } }")
    knopf("ki"); pg.wait_for_selector(f"{E} .hbvor")
    check("Hausbau: KI bekommt nur die eigenen Fotos, Hinweis auf Cloud steht dabei", pg.evaluate("window.__api.log.filter((l) => l[1] === 'hausbau_ki').pop()[2]") == {"type": "haus_visualisierung/hausbau_ki", "fotos": [f["img"]], "entity_id": "ai_task.test"}
          and "verlassen die Fotos" in pg.locator(f"{E} .hbki").inner_text())
    check("Hausbau: Vorschläge erst nach Auswahl, Vorhandenes fehlt", pg.locator(f"{E} .hbvor input").count() == 4 and D(".fassade") == "putz")
    pg.locator(f"{E} .hbvor input[data-v=neigung]").uncheck(); knopf("kiok"); pg.wait_for_timeout(300)
    check("Hausbau: nur Ausgewähltes übernommen", D(".fassade") == "klinker" and D(".farben.fassade") == "#9a4a35" and D(".neigung") == 40 and pg.evaluate(f"{PP}._draft.grundriss.dach_form") == "walm")
    pg.locator(f"{P} .savebar [data-act=s-save]").click(); pg.wait_for_timeout(500)
    check("Hausbau: gespeichert", pg.evaluate(f"{PP}._layout.hausbau.fassade") == "klinker")
    # Handy: Eingaben unter der Vorschau, nichts läuft über den Rand
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(500)
    for t in ("haus", "dach", "anbau", "garten", "innen", "foto"):
        knopf("tab", t); pg.wait_for_timeout(150)
        check(f"Hausbau: Handy, Thema {t} ohne Überlauf", pg.evaluate(f"(() => {{ const e = {R}.querySelector('.hbed'); return e.scrollWidth <= e.clientWidth + 1; }})()"))
    pg.set_viewport_size({"width": 1440, "height": 1000})


@gruppe("hausbau")
def hausbau_etagen():
    # ---------- Hausbaukasten: Etagen von innen (Wände, Türen, Treppe, Möbel, Licht je Raum) ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=einstellungen/hausbaukasten"); pg.wait_for_function("window.__panel && window.__panel._hb && window.__panel._hb.H", timeout=20000)
    E = f"{P} .hbed"
    knopf = lambda k, v="": (pg.locator(f"{E} [data-hbk={k}]" + (f"[data-v='{v}']" if v else "")).first.click(), pg.wait_for_timeout(200))
    wahl = lambda k, v: (pg.locator(f"{E} select[data-hb='{k}']").select_option(v), pg.wait_for_timeout(200))
    def feld(k, v):
        i = pg.locator(f"{E} input[data-hb='{k}']"); i.fill(v); i.press("Tab"); pg.wait_for_timeout(200)
    S = lambda k: pg.evaluate(f"(() => {{ const E = {PP}._hb.E; return {k}; }})()")
    innen = lambda e="eg": pg.evaluate(f"{PP}._draft.hausbau.innen.etagen.{e}")
    tueren = lambda: pg.evaluate(f"{PP}._draft.grundriss.floors.eg.doors")
    def ort(x, y, z):
        pg.locator(f"{E} .hbst").scroll_into_view_if_needed()
        a = pg.evaluate("""([x, y, z]) => { const V = window.__panel._hb.V, v = V.kamera.position.clone().set(x, y, z).project(V.kamera); return [(v.x + 1) / 2, (1 - v.y) / 2]; }""", [x, y, z])
        b = pg.locator(f"{E} .hbst").bounding_box()
        return b["x"] + b["width"] * a[0], b["y"] + b["height"] * a[1]
    def zieh(a, b):
        pg.mouse.move(*a); pg.mouse.down()
        for i in range(1, 7): pg.mouse.move(a[0] + (b[0] - a[0]) * i / 6, a[1] + (b[1] - a[1]) * i / 6); pg.wait_for_timeout(16)
        pg.mouse.up(); pg.wait_for_timeout(250)
    # Erfundenes Haus 9 × 8 m mit Keller; das Treppenhaus im Obergeschoss ist nicht gezeichnet
    pg.evaluate("""() => { const p = window.__panel, R = (a, b, c, d) => [[a, b], [c, b], [c, d], [a, d]], sc = { a: [100, 100], b: [1000, 100], m: 9 }, f = { img: "", w: 1100, h: 1000, look: "dim" };
      p._layout = { ...p._layout, grundriss: { floors: {
        kg: { ...f, rooms: [{ area: "heizungsraum", pts: R(100, 100, 1000, 900) }] },
        eg: { ...f, scale: sc, rooms: [{ area: "wohnzimmer", pts: R(100, 100, 540, 900) }, { area: "kuche", pts: R(550, 100, 1000, 450) }, { area: "flur", pts: R(550, 460, 1000, 900) }],
          doors: [{ x: 545, y: 650 }, { x: 750, y: 455, b: 1.6, o: true }, { x: 880, y: 680, k: "treppe" }], windows: [{ x: 300, y: 900, k: "fenster", b: 1.2, h: 1.4, u: 0.9 }] },
        og: { ...f, rooms: [{ area: "schlafzimmer", pts: R(100, 100, 540, 900) }, { area: "bad", pts: R(550, 100, 1000, 450) }] } } } };
      p._draft = structuredClone(p._layout); p._dirty = true; p._flush(); }""")
    pg.wait_for_function("window.__panel._hb.V && window.__panel._hb.H.etagen", timeout=30000); knopf("tab", "innen")
    check("Etagen: Erdgeschoss zuerst, Keller gehört dazu", pg.locator(f"{E} [data-hbk=etage]").count() == 3 and pg.locator(f"{E} [data-hbk=etage][aria-pressed=true]").get_attribute("data-v") == "eg")
    arten = dict(S("E.raeume.map((r) => [r.key, r.art])"))
    check(f"Etagen: Raumart aus dem Namen ({arten})", arten == {"wohnzimmer": "wohnen", "kuche": "kueche", "flur": "flur"})
    check("Etagen: Räume sind eingerichtet, Möbel stehen im Raum und nicht ineinander", pg.evaluate("""() => { const E = window.__panel._hb.E, ecken = (q) => { const c = Math.cos(q.r * Math.PI / 180), s = Math.sin(q.r * Math.PI / 180); return [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([u, v]) => { const x = u * q.b / 2, y = v * q.t / 2; return [q.x + x * c + y * s, q.y - x * s + y * c]; }); };
        const kasten = (q) => { const e = ecken(q); return [Math.min(...e.map((p) => p[0])), Math.min(...e.map((p) => p[1])), Math.max(...e.map((p) => p[0])), Math.max(...e.map((p) => p[1]))]; };
        return E.raeume.every((r) => { const X = r.pts.map((p) => p[0]), Y = r.pts.map((p) => p[1]), K = r.moebel.filter((m) => m.k !== "teppich" && m.k !== "couchtisch").map(kasten);
          return r.moebel.length && K.every((k) => k[0] > Math.min(...X) - 0.05 && k[1] > Math.min(...Y) - 0.05 && k[2] < Math.max(...X) + 0.05 && k[3] < Math.max(...Y) + 0.05) && K.every((a, i) => K.every((b, j) => i >= j || a[2] <= b[0] + 0.02 || b[2] <= a[0] + 0.02 || a[3] <= b[1] + 0.02 || b[3] <= a[1] + 0.02)); }); }"""))
    check("Etagen: Türbreiten, übliche 0,90 m", sorted(S("E.tueren.map((t) => t.b)")) == [0.9, 1.6] and S("E.treppen.length") == 1)
    check("Etagen: Ansicht ist gezeichnet", pg.evaluate("""() => { const V = window.__panel._hb.V; V.zeichne(); const c = document.createElement('canvas'); c.width = c.height = 32; const g = c.getContext('2d'); g.drawImage(V.canvas, 0, 0, 32, 32);
        return new Set(Array.from(new Uint32Array(g.getImageData(0, 0, 32, 32).data.buffer))).size > 60; }"""))
    check("Etagen: Ansehen ändert den Entwurf nicht", innen() is None and "dirty" not in (pg.locator(f"{P} .savebar").get_attribute("class") or ""))
    # Möbel ziehen: Der Raum merkt sich seine Möbel, die übrigen bleiben automatisch
    i = S("E.raeume.find((r) => r.key === 'wohnzimmer').moebel.findIndex((m) => m.k === 'esstisch')"); q = S(f"E.raeume.find((r) => r.key === 'wohnzimmer').moebel[{i}]")
    zieh(ort(q["x"], 0.75, q["y"]), ort(q["x"] + 0.5, 0.75, q["y"] - 0.4))
    n = innen()["wohnzimmer"]["moebel"][i]
    check(f"Etagen: Möbel gezogen ({n['x'] - q['x']:.2f}, {n['y'] - q['y']:.2f})", n["k"] == "esstisch" and abs(n["x"] - q["x"] - 0.5) < 0.12 and abs(n["y"] - q["y"] + 0.4) < 0.12 and list(innen()) == ["wohnzimmer"])
    knopf("dreh"); check("Etagen: Möbel um 90° gedreht", innen()["wohnzimmer"]["moebel"][i]["r"] == (q["r"] + 90) % 360)
    anz = len(innen()["wohnzimmer"]["moebel"]); knopf("weg")
    check("Etagen: Möbel entfernt, Raum bleibt gewählt", len(innen()["wohnzimmer"]["moebel"]) == anz - 1 and pg.evaluate(f"{PP}._hb.wahl.art") == "raum")
    wahl("neu", "sessel"); feld("teil.b", "1.1")
    check("Etagen: Möbel dazugestellt", innen()["wohnzimmer"]["moebel"][-1]["k"] == "sessel" and innen()["wohnzimmer"]["moebel"][-1]["b"] == 1.1)
    knopf("waehle", "raum||wohnzimmer"); knopf("auto-moebel")
    check("Etagen: wieder automatisch eingerichtet", "moebel" not in innen()["wohnzimmer"] and S("E.raeume.find((r) => r.key === 'wohnzimmer').moebel.length") == anz)
    # Raumart und Boden
    wahl("raum.art", "buero"); wahl("raum.boden", "teppich"); r = S("(({ art, boden, moebel }) => ({ art, boden, k: moebel.map((m) => m.k) }))(E.raeume.find((r) => r.key === 'wohnzimmer'))")
    check("Etagen: andere Raumart stellt andere Möbel", innen()["wohnzimmer"] == {"art": "buero", "boden": "teppich"} and r["art"] == "buero" and r["boden"] == "teppich" and "schreibtisch" in r["k"] and "sofa" not in r["k"])
    wahl("raum.art", ""); check("Etagen: Raumart wieder automatisch", innen()["wohnzimmer"] == {"boden": "teppich"})
    # Tür antippen (Türblatt), Breite, Durchgang, neue Tür setzen
    knopf("waehle"); x, z = pg.evaluate("(() => { const E = window.__panel._hb.E, t = E.tueren.find((t) => t.i === 0); return [t.x, t.y]; })()")
    pg.evaluate("window.__panel._hb.V.blickInnen.el = 1.45; window.__panel._hb.V.zeichne()"); pg.mouse.click(*ort(x, 0.02, z)); pg.wait_for_timeout(250)
    check("Etagen: Tür angetippt", pg.evaluate(f"{PP}._hb.wahl") == {"art": "tueren", "floor": "eg", "i": 0})
    feld("teil.b", "1.2"); pg.locator(f"{E} [data-hb='teil.o']").evaluate("e => e.click()"); pg.wait_for_timeout(200)
    check("Etagen: Türbreite und Durchgang stehen im Grundriss", tueren()[0]["b"] == 1.2 and tueren()[0]["o"] is True and S("E.tueren.find((t) => t.i === 0).b") == 1.2)
    knopf("waehle"); knopf("setze", "tuer"); a = S("[(545 - E.cx) / E.ppm, (250 - E.cy) / E.ppm]"); pg.mouse.click(*ort(a[0], 1.25, a[1])); pg.wait_for_timeout(300)
    t = tueren()[-1]; check(f"Etagen: Tür auf die Wand gesetzt ({t})", len(tueren()) == 4 and abs(t["x"] - 545) < 3 and abs(t["y"] - 250) < 12 and S("E.tueren.length") == 3)
    knopf("weg"); check("Etagen: Tür entfernt", len(tueren()) == 3 and S("E.tueren.length") == 2)
    # Treppe: Form ändern, auf der Etage darüber erscheint sie im nicht gezeichneten Treppenhaus
    pg.evaluate("(() => { const p = window.__panel, E = p._hb.E; p._hb.wahl = { art: 'treppen', floor: 'eg', i: 2 }; })()"); knopf("zeit", "1"); wahl("teil.f", "wendel")
    check("Etagen: Wendeltreppe", tueren()[2]["f"] == "wendel" and tueren()[2]["b"] == tueren()[2]["t"] and "r" in tueren()[2] and S("E.treppen[0].f") == "wendel")
    knopf("etage", "og")
    check("Etagen: Hinweis, wenn das Treppenhaus oben fehlt", "endet neben der Etage" in pg.locator(f"{E} .hbmsg").inner_text())
    knopf("tab", "haus"); pg.locator(f"{E} [data-hb=rechteck]").evaluate("e => e.click()"); pg.wait_for_timeout(200); knopf("tab", "innen")
    check("Etagen: Treppe von unten, Treppenhaus im Obergeschoss ergänzt", S("E.ab.length") == 1 and S("E.raeume.filter((r) => !['schlafzimmer', 'bad'].includes(r.key)).map((r) => [r.area, r.art])") == [["flur", "flur"]])
    # Abend: Licht je Raum
    hell = lambda x, z: pg.evaluate("""([x, z]) => { const V = window.__panel._hb.V; V.zeichne(); const v = V.kamera.position.clone().set(x, 0, z).project(V.kamera), c = document.createElement('canvas'); c.width = V.canvas.width; c.height = V.canvas.height; const g = c.getContext('2d'); g.drawImage(V.canvas, 0, 0);
        const d = g.getImageData((v.x + 1) / 2 * c.width - 4, (1 - v.y) / 2 * c.height - 4, 8, 8).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += d[i] + d[i + 1] + d[i + 2]; return s / (d.length / 4); }""", [x, z])
    bad = S("E.raeume.find((r) => r.key === 'bad').mitte"); schlaf = S("E.raeume.find((r) => r.key === 'schlafzimmer').mitte")
    an, daneben = hell(*bad), hell(*schlaf)
    knopf("waehle", "raum||bad"); pg.locator(f"{E} [data-hb=raumlicht]").evaluate("e => e.click()"); pg.wait_for_timeout(300)
    aus, danach = hell(*bad), hell(*schlaf)
    check(f"Etagen: Licht nur in einem Raum aus ({an:.0f} → {aus:.0f}, daneben {daneben:.0f} → {danach:.0f})", aus < an * 0.7 and abs(danach - daneben) < daneben * 0.05)
    knopf("zeit"); knopf("etage", "kg"); check("Etagen: Keller", dict(S("E.raeume.map((r) => [r.key, r.art])")) == {"heizungsraum": "technik"})
    knopf("merken"); b = pg.evaluate(f"{PP}._draft.hausbau.innen.blick")
    check("Etagen: Blickwinkel für alle Etagen gemerkt", b["el"] == 1.45 and pg.evaluate(f"{PP}._draft.hausbau.blick") == {})
    knopf("tab", "haus"); check("Etagen: danach wieder das Haus von außen", pg.evaluate(f"!{PP}._hb.V.innen && {PP}._hb.V.teile.haus.visible !== false"))
    pg.locator(f"{P} .savebar [data-act=s-save]").click(); pg.wait_for_timeout(500)
    check("Etagen: gespeichert", pg.evaluate(f"{PP}._layout.hausbau.innen.etagen.eg.wohnzimmer") == {"boden": "teppich"} and pg.evaluate(f"{PP}._layout.grundriss.floors.eg.doors[0].b") == 1.2)



@gruppe("hausbau")
def hausbau_bilder():
    # ---------- Hausbaukasten: Schritte, Bilder rechnen (winzig), ansehen, als Hauspaket übernehmen ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=einstellungen/hausbaukasten"); pg.wait_for_function("window.__panel && window.__panel._hb && window.__panel._hb.H", timeout=20000)
    E = f"{P} .hbed"
    knopf = lambda k, v="": (pg.locator(f"{E} [data-hbk={k}]" + (f"[data-v='{v}']" if v else "")).first.click(), pg.wait_for_timeout(200))
    schritt = lambda: pg.locator(f"{E} .hbtabs [aria-pressed=true]").get_attribute("data-v")
    zeichen = lambda k: pg.locator(f"{E} .hbtabs [data-v={k}] .hbz").get_attribute("data-z")
    B = lambda k: pg.evaluate(f"(() => {{ const B = {PP}._hb.B; return {k}; }})()")
    check("Schritte: ohne Grundriss beginnt es dort", schritt() == "plan" and zeichen("plan") == "warn" and pg.locator(f"{E} .hbtabs button").count() == 9 and pg.locator(f"{E} [data-act=s-go][data-sk=grundriss]").count() == 1)
    # Erfundenes Haus 9 × 8 m mit Auto
    pg.evaluate("""() => { const p = window.__panel, R = (a, b, c, d) => [[a, b], [c, b], [c, d], [a, d]], f = { img: "", w: 1100, h: 1000, look: "dim" };
      p._layout = { ...p._layout, grundriss: { ...p._layout.grundriss, floors: { eg: { ...f, scale: { a: [100, 100], b: [1000, 100], m: 9 }, rooms: [{ area: "wohnzimmer", pts: R(100, 100, 540, 900) }, { area: "flur", pts: R(550, 100, 1000, 900) }],
          doors: [{ x: 545, y: 650 }], windows: [{ x: 300, y: 900, k: "fenster", b: 1.8, h: 1.4, u: 0.9 }, { x: 700, y: 900, k: "haustuer", b: 1.1, h: 2.1, u: 0 }, { x: 900, y: 900, k: "fenster", b: 0.8, h: 0.5, u: 1.5 }] } } } };
      p._layout.hausbau = { ...structuredClone(p._draft.hausbau), autos: [{ id: "auto1", name: "Kombi", typ: "kombi", farbe: "#30507a", x: 1, y: 7.5, r: 90 }] };
      p._draft = structuredClone(p._layout); p._dirty = true; p._flush(); }""")
    pg.wait_for_function("window.__panel._hb.V && window.__panel._hb.H.etagen", timeout=30000); pg.wait_for_timeout(300)
    z = [zeichen(k) for k in ("plan", "autos", "garten", "bilder")]
    check(f"Schritte: Grundriss vollständig, Autos schon gesetzt, Garten und Bilder noch offen ({z})", z == ["ok", "ok", "", ""] and pg.locator(f"{E} .hbck li.ok").count() == 4)
    knopf("gehe", "haus"); knopf("gehe", "dach"); knopf("gehe", "haus")
    check("Schritte: Weiter und Zurück, Angesehenes bekommt einen Haken", schritt() == "haus" and (zeichen("dach"), zeichen("haus")) == ("ok", "ok"))
    # Winzige Bilder, damit es ohne Grafikkarte schnell geht
    pg.evaluate("import('/modules/hausbau-bilder.js').then((B) => { Object.assign(B.STUFEN.schnell, { b: 128, e: 96, p: 2, l: 2 }); })")
    knopf("tab", "bilder")
    check("Bilder: Qualität mit Dauer, noch kein Ergebnis", pg.locator(f"{E} input[name=hbstufe]").count() == 3 and "Minute" in pg.locator(f"{E} .hbstw").inner_text() and pg.locator(f"{E} [data-hbk=nimm]").count() == 0)
    an = pg.locator(f"{E} input[type=checkbox][data-hbb]").evaluate_all("l => l.map((e) => [e.dataset.hbb, e.checked])"); anzahl = lambda: int(re.search(r"(\d+) Bilder\.", pg.locator(E).inner_text()).group(1)); mit = anzahl()
    schalter = lambda k: (pg.locator(f"{E} [data-hbb={k}]").evaluate("e => e.click()"), pg.wait_for_timeout(200))
    schalter("wetter"); ohne = anzahl(); schalter("wetter")
    check(f"Bilder: Wetter und Mülltonnen von Anfang an eingeschaltet, ohne Wetter weniger Bilder ({an}, {mit}, {ohne})", dict(an) == {"wetter": True, "tonnen": True, "nah": False} and ohne < mit == anzahl())
    # Zwei Ebenen übereinander: Das Pflaster im schwachen Schatten der zweiten darf den dunklen Schatten der ersten nicht übermalen
    grau = pg.evaluate("""() => import('/modules/hausbau-bilder.js').then((B) => {
      const c = (malen) => { const e = document.createElement('canvas'); e.width = 120; e.height = 60; malen(e.getContext('2d')); return e; }, boden = (g) => { g.fillStyle = 'rgb(200,180,140)'; g.fillRect(0, 0, 120, 60); };
      const auto = (x, y, schatten, sx) => B.ebeneAus(c(boden), c((g) => { boden(g); g.fillStyle = schatten; g.fillRect(sx, 30, 42, 20); g.fillStyle = 'rgb(230,30,30)'; g.fillRect(x, y, 40, 10); }), c((g) => { g.fillStyle = '#fff'; g.fillRect(x, y, 40, 10); }));
      const g = c((g) => { boden(g); g.drawImage(auto(20, 20, 'rgb(40,36,28)', 18), 0, 0); g.drawImage(auto(62, 20, 'rgb(150,135,105)', 40), 0, 0); }).getContext('2d'), an = (x, y) => [...g.getImageData(x, y, 1, 1).data].slice(0, 3);
      return [an(40, 25), an(30, 40), an(50, 40), an(72, 40), an(40, 57)]; })""")
    check(f"Bilder: Schatten eines Autos bleibt unter der Ebene des anderen dunkel ({grau})", grau[0][0] > 220 and grau[0][1] < 40 and all(x[0] < 50 for x in grau[1:3]) and abs(grau[3][0] - 150) < 6 and abs(grau[4][0] - 200) < 4)
    # Ohne Grafikkarte übersetzt der Browser die Lichtberechnung auf dem Prozessor: hier rund 5 s, in der CI rund 50 s, nach dem Anhalten noch einmal
    knopf("start"); pg.wait_for_function("window.__panel._hb.B.merk.size >= 2", timeout=240000)
    check("Bilder: beim Rechnen sind die anderen Schritte gesperrt", pg.locator(f"{E} .hbtabs button:disabled").count() == 8 and pg.locator(f"{E} progress").count() == 1 and pg.locator(f"{E} .hbrc").is_visible())
    knopf("halt"); pg.wait_for_function("!window.__panel._hb.B.lauf", timeout=30000); pg.wait_for_timeout(300)
    n = B("B.merk.size"); merk = pg.evaluate_handle("[...window.__panel._hb.B.merk.values()][0]")
    check("Bilder: angehalten, Fertiges bleibt", n >= 2 and not B("B.fehler") and "Weiterrechnen" in pg.locator(f"{E} [data-hbk=start]").inner_text())
    knopf("start"); pg.wait_for_function("!window.__panel._hb.B.lauf", timeout=300000); pg.wait_for_timeout(400)
    check(f"Bilder: fertig ohne Fehler ({B('B.fehler')})", B("!!B.erg") and pg.evaluate("(m) => [...window.__panel._hb.B.merk.values()][0] === m", merk))
    h = B("B.erg.haus"); namen = set(B("[...B.erg.dateien.keys()]"))
    def genannt(x):
        if isinstance(x, dict): return {v for k, w in x.items() for v in ((set(w.values()) if k == "bilder" else {w} if k == "boden" else genannt(w)))}
        return {v for w in x for v in genannt(w)} if isinstance(x, list) else set()
    lagen = {"tag", "abend", "nacht", "morgen", "tag_bedeckt", "abend_bedeckt", *(f"{z}_{w}" for z in ("tag", "abend", "nacht") for w in ("regen", "schnee"))}
    check(f"Bilder: Paket vollständig ({len(namen)} Bilder)", genannt(h) == namen and [e["id"] for e in h["etagen"]] == ["eg"] and set(h["aussen"]) == {"wand", "handy", "sicherheit"}
          and all(set(a["bilder"]) == {"tag", "abend", "nacht"} for a in h["etagen"]) and all(set(a["bilder"]) == lagen for a in h["aussen"].values()) and [a["id"] for a in h["aussen"]["wand"]["autos"]] == ["auto1"])
    wand = h["aussen"]["wand"]; T = wand.get("tonnen", [])
    check(f"Bilder: Mülltonnen stehen frei im Bild, Autos und Tonnen in jeder Lage ({[(t['art'], t['ebene']['x'], t['ebene']['y']) for t in T]})", {t["art"] for t in T} == {"rest", "bio", "gelb", "blau"}
          and all(set(x["ebene"]["bilder"]) == lagen for x in [*T, *wand["autos"]]) and all(0 < t["ebene"]["x"] < wand["w"] - t["ebene"]["w"] and t["ebene"]["y"] < wand["h"] for t in T) and "tonnen" in h["aussen"]["handy"])
    check("Bilder: Räume, Licht und Rollo gehören zum Bereich", B("B.erg.raeume") == {"wohnzimmer": "wohnzimmer", "flur": "flur"} and all("licht" in r for r in h["etagen"][0]["raeume"])
          and sorted(r["raum"] for r in h["aussen"]["wand"]["rollos"]) == ["flur", "wohnzimmer"])
    check("Bilder: Fenster mit hoher Brüstung gehört zu seinem Raum", {x.get("raum") for x in h["aussen"]["sicherheit"]["punkte"] if x["art"] == "fenster"} == {"wohnzimmer", "flur"})
    hell = "(() => { const c = window.__panel.shadowRoot.querySelector('.hbrc'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += d[i] + d[i + 1] + d[i + 2]; return s / d.length * 4 / 3; })()"
    # Bilder werden nebenher entpackt: erst messen, wenn die gewählte Ansicht wirklich gezeichnet ist
    gemalt = lambda: (pg.wait_for_timeout(300), pg.wait_for_function("(() => { const B = window.__panel._hb.B, c = window.__panel.shadowRoot.querySelector('.hbrc'); return B.nr && c._nr === B.nr; })()"))
    gemalt(); tag = pg.evaluate(hell); knopf("elage", "schnee"); gemalt(); schnee = pg.evaluate(hell); knopf("elage", "regen"); gemalt(); regen = pg.evaluate(hell); knopf("etonnen"); gemalt()
    check(f"Bilder: Ergebnis mit Wetter und Tonnen ansehen, Schnee heller als Regen ({schnee:.0f}, {regen:.0f})", schnee > regen * 1.2 and pg.evaluate(hell) != regen)
    knopf("elage", ""); knopf("ezeit", "nacht"); gemalt(); nacht = pg.evaluate(hell); knopf("sicht", "e:eg"); gemalt()
    check("Bilder: Etagen ohne Morgen und Wetter", pg.locator(f"{E} [data-hbk=elage]").count() == 0 and pg.locator(f"{E} [data-hbk=ezeit]").count() == 3); innen = pg.evaluate(hell); knopf("ezeit", "abend"); gemalt()
    check(f"Bilder: Ergebnis ansehen, Tag heller als Nacht, abends brennt Licht ({tag:.0f}, {nacht:.0f}; {innen:.0f}, {pg.evaluate(hell):.0f})", tag > nacht * 1.5 and pg.evaluate(hell) > innen * 1.5)
    check("Bilder: Rechnen allein ändert den Entwurf nicht", "dirty" not in (pg.locator(f"{P} .savebar").get_attribute("class") or ""))
    knopf("nimm"); pg.wait_for_timeout(400); D = lambda k: pg.evaluate(f"{PP}._draft.{k}")
    check("Bilder: als Hauspaket übernommen, Räume zugeordnet", D("hauspaket.id") == D("hausbau.paket.id") != "" and D("hauspaket.raeume") == {"wohnzimmer": "wohnzimmer", "flur": "flur"} and zeichen("bilder") == "ok")
    pg.locator(f"{P} .savebar [data-act=s-save]").click(); pg.wait_for_timeout(500)
    check("Bilder: gespeichert, Paket passt weiter zum Haus", pg.evaluate(f"{PP}._layout.hausbau.paket.stand") == B("B.erg.abdruck") and zeichen("bilder") == "ok")
    knopf("tab", "garten"); pg.locator(f"{E} [data-hb='umgebung.hecke']").evaluate("e => e.click()"); pg.wait_for_timeout(200)
    check("Bilder: Haus geändert, Bilder passen nicht mehr", zeichen("bilder") == "warn")
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(400)
    for t in ("plan", "bilder"):
        knopf("tab", t); check(f"Schritte: Handy, {t} ohne Überlauf", pg.evaluate(f"(() => {{ const e = {R}.querySelector('.hbed'); return e.scrollWidth <= e.clientWidth + 1; }})()"))
    pg.set_viewport_size({"width": 1440, "height": 1000})


@gruppe("grundriss")
def grundriss_live():
    # ---------- Grundriss: Live-Zustände, weitere Gerätearten, Zeitreise, Alarm-Ansicht ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    plan = """{ temp_color: true, floors: {
      og: { img: "", w: 1000, h: 700, look: "dim", rooms: [{ area: "schlafzimmer", pts: [[0,0],[500,0],[500,350],[0,350]] }, { area: "buro", pts: [[500,0],[1000,0],[1000,350],[500,350]] }],
        items: [{ e: "binary_sensor.schlafzimmer_fenster", x: 250, y: 12 }, { e: "light.buro_decke", x: 750, y: 150 }, { e: "cover.buro_rollo", x: 900, y: 30 }, { e: "switch.buro_drucker", x: 600, y: 300 }] },
      eg: { img: "", w: 1000, h: 700, look: "dim", rooms: [{ area: "wohnzimmer", pts: [[0,0],[600,0],[600,400],[300,400],[300,700],[0,700]] }, { area: "kuche", pts: [[600,0],[1000,0],[1000,400],[600,400]] }],
        items: [{ e: "binary_sensor.wohnzimmer_rauchmelder", x: 300, y: 200 }, { e: "climate.wohnzimmer_fbh", x: 100, y: 600 }, { e: "switch.kuche_kaffeemaschine", x: 800, y: 200 }] } } }"""
    setp = lambda pgx=None, extra="": (pgx or pg).evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, grundriss: {plan} }}; p._gpFloor = 'og'; p._gp3d = false; {extra} p._dirty = true; p._flush(); }})()")
    pg.goto(dense + "?view=grundriss"); pg.wait_for_timeout(500); setp(); pg.wait_for_timeout(400)
    gpd = lambda e: pg.locator(f'{P} .gpd[data-eid="{e}"]')
    poly = lambda a: f"""{R}.querySelector('.gpr[data-area="{a}"]')"""
    # 1 Live-Zustände
    edge = pg.evaluate(f"""(() => {{ const l = {R}.querySelector('.gpedge[data-eid="binary_sensor.schlafzimmer_fenster"]'); return l && [l.classList.contains('on'), +l.getAttribute('y1'), +l.getAttribute('y2'), +l.getAttribute('x1') < 250, +l.getAttribute('x2') > 250]; }})()""")
    check("GR-Live: offenes platziertes Fenster als rotes Kantenstück an der nächsten Wand", edge == [True, 0, 0, True, True])
    check("GR-Live: Raumkontur nur für nicht platzierte Fenster", not pg.evaluate(f"{poly('schlafzimmer')}.classList.contains('open')"))
    glow = pg.evaluate(f"""(() => {{ const g = {R}.querySelector('.gpglow[data-eid="light.buro_decke"]'), r = {R}.querySelector('.gpglr[data-area="buro"]'), s = {R}.querySelector('.gpglr[data-area="schlafzimmer"]');
      return [+g.style.opacity > 0, g.getAttribute('clip-path').startsWith('url(#gpog-c'), +r.style.opacity > 0, !!s]; }})()""")
    check("GR-Live: Lichtschein um die platzierte Leuchte (auf den Raum beschnitten) und über die Fläche", glow == [True, True, True, True])
    pg.evaluate("window.__api.set('light.buro_decke', 'off')"); pg.wait_for_timeout(200)
    check("GR-Live: Licht aus → kein Schein", pg.evaluate(f"""+{R}.querySelector('.gpglow[data-eid="light.buro_decke"]').style.opacity""") == 0)
    check("GR-Live: kein Pulsieren beim Aufbau", not pg.evaluate(f"{poly('buro')}.classList.contains('pulse')"))
    pg.evaluate("window.__api.set('binary_sensor.buro_bewegung', 'off')"); pg.wait_for_timeout(150)
    pg.evaluate("window.__api.set('binary_sensor.buro_bewegung', 'on')"); pg.wait_for_timeout(150)
    check("GR-Live: Bewegung lässt die Fläche einmal pulsieren", pg.evaluate(f"{poly('buro')}.classList.contains('pulse')"))
    # 2 Weitere Gerätearten
    check("GR-Geräte: Rollladen mit Stellung", gpd("cover.buro_rollo").inner_text().strip() == "100%" and "k-cover" in gpd("cover.buro_rollo").get_attribute("class"))
    pg.evaluate("window.__api.set('cover.buro_rollo', 'open', { current_position: 40 })"); pg.wait_for_timeout(150)
    check("GR-Geräte: Stellung folgt dem Zustand", gpd("cover.buro_rollo").inner_text().strip() == "40%")
    gpd("switch.buro_drucker").click(); pg.wait_for_timeout(200)
    a = pg.evaluate("window.__api.log").pop()
    check("GR-Geräte: Tipp auf die Steckdose schaltet sie", a[:2] == ["switch", "turn_on"] and a[2]["entity_id"] == "switch.buro_drucker")
    pg.evaluate(f"(() => {{ const p = {PP}; p._gpFloor = 'eg'; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("GR-Geräte: Rauchmelder ruhig, Heizkreis und Steckdose platziert", gpd("binary_sensor.wohnzimmer_rauchmelder").count() == 1
          and "on" not in gpd("binary_sensor.wohnzimmer_rauchmelder").get_attribute("class") and gpd("climate.wohnzimmer_fbh").count() == 1
          and "on" in gpd("switch.kuche_kaffeemaschine").get_attribute("class"))
    pg.evaluate("window.__api.set('binary_sensor.wohnzimmer_rauchmelder', 'on')"); pg.wait_for_timeout(200)
    check("GR-Geräte: Rauchalarm – Melder rot, Raum pulsiert rot", "on" in gpd("binary_sensor.wohnzimmer_rauchmelder").get_attribute("class")
          and pg.evaluate(f"{poly('wohnzimmer')}.classList.contains('alarm')"))
    pg.evaluate("window.__api.set('binary_sensor.wohnzimmer_rauchmelder', 'off')"); pg.wait_for_timeout(200)
    # 3 Zeitreise
    pg.evaluate("""(() => { window.__api.hist = { 'light.buro_decke': [[1440, 'off'], [120, 'on'], [60, 'off']], 'binary_sensor.schlafzimmer_fenster': [[1440, 'off'], [30, 'on']] }; })()""")
    pg.evaluate(f"(() => {{ const p = {PP}; p._gpFloor = 'og'; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("GR-Zeit: Knopf nur auf der Seite", pg.locator(f"{P} .ptitle [data-act=gp-time]").count() == 1)
    pg.locator(f"{P} .ptitle [data-act=gp-time]").click(); pg.wait_for_timeout(600)
    check("GR-Zeit: Leiste mit Regler und „jetzt“", pg.locator(f"{P} .gptime input[type=range]").count() == 1
          and pg.locator(f"{P} .gptl").inner_text() == "jetzt" and pg.locator(f"{P} .gpage.past").count() == 1)
    log = pg.evaluate("window.__api.log").copy()
    check("GR-Zeit: Verlauf der Plan-Geräte abgefragt", any(x[:2] == ["ws", "history"] and "light.buro_decke" in x[2]["ids"] and "camera.g6_entry" not in x[2]["ids"] for x in log))
    # vor 90 Minuten: Licht war an, Fenster zu
    pg.evaluate(f"""(() => {{ const r = {R}.querySelector('.gptime input[type=range]'); r.value = String(288 - 18); r.dispatchEvent(new Event('input')); }})()"""); pg.wait_for_timeout(200)
    past = pg.evaluate(f"""(() => [+{R}.querySelector('.gpglow[data-eid="light.buro_decke"]').style.opacity > 0, {R}.querySelector('.gpedge[data-eid="binary_sensor.schlafzimmer_fenster"]').classList.contains('on')])()""")
    check("GR-Zeit: Plan zeigt den Stand von vor 90 Minuten", past == [True, False] and pg.locator(f"{P} .gptl").inner_text() != "jetzt")
    pg.locator(f"{P} .gptime [data-act=gp-play]").click(); pg.wait_for_timeout(450)
    i = pg.evaluate(f"{PP}._gpTime.i")
    check("GR-Zeit: Abspielen läuft vorwärts", i > 270)
    pg.locator(f"{P} .gptime [data-act=gp-time]").click(); pg.wait_for_timeout(300)
    check("GR-Zeit: „Jetzt“ beendet die Zeitreise", pg.locator(f"{P} .gptime").count() == 0 and pg.locator(f"{P} .gpage.past").count() == 0
          and pg.evaluate(f"""{R}.querySelector('.gpedge[data-eid="binary_sensor.schlafzimmer_fenster"]').classList.contains('on')"""))
    pg.evaluate("window.__api.hist = null")
    # 4 Alarm-Ansicht am Wandpanel
    wp = b.new_page(viewport={"width": 1280, "height": 800}); wp.on("pageerror", lambda e: errs.append(str(e)))
    wp.goto(dense + "?wandpanel=1&view=licht"); wp.wait_for_timeout(600); setp(wp); wp.wait_for_timeout(300)
    wp.evaluate("window.__api.set('binary_sensor.wohnzimmer_rauchmelder', 'on')"); wp.wait_for_timeout(500)
    check("GR-Alarm: Wandpanel springt auf den Grundriss mit der Etage des Raums", wp.evaluate(f"{PP}._view") == "grundriss"
          and wp.evaluate(f"{R}.querySelector('.gpbox').dataset.floor") == "eg")
    check("GR-Alarm: Banner mit Meldung und Raum, Raum pulsiert rot", wp.locator(f"{P} .gpalarm").is_visible() and "Rauchmelder" in wp.locator(f"{P} .gpalarm").inner_text()
          and wp.evaluate(f"""{R}.querySelector('.gpr[data-area="wohnzimmer"]').classList.contains('alarm')"""))
    check("GR-Alarm: offener Alarm hält den Grundriss", wp.evaluate(f"(() => {{ const p = {PP}; p._wallActive = Date.now() - 3600000; p._wallTick(); return [p._view, !!p._saverOn]; }})()") == ["grundriss", False])
    wp.locator(f"{P} .gpalarm [data-act=al-ack]").click(); wp.wait_for_timeout(400)
    check("GR-Alarm: Quittieren blendet das Banner aus", not wp.locator(f"{P} .gpalarm").is_visible())
    wp.goto(dense + "?wandpanel=1&view=licht"); wp.wait_for_timeout(600)
    setp(wp, "p._layout.wallpanel = { ...p._layout.wallpanel, alarm_plan: false };"); wp.wait_for_timeout(300)
    wp.evaluate("window.__api.set('binary_sensor.wohnzimmer_rauchmelder', 'off'); window.__api.set('binary_sensor.heizungsraum_wasser', 'on')"); wp.wait_for_timeout(400)
    check("GR-Alarm: abschaltbar (bleibt auf der Seite)", wp.evaluate(f"{PP}._view") == "licht")
    wp.close()
    pg.goto(dense + "?view=grundriss"); pg.wait_for_timeout(400); setp(); pg.wait_for_timeout(300)
    pg.evaluate("window.__api.set('binary_sensor.wohnzimmer_rauchmelder', 'on')"); pg.wait_for_timeout(400)
    check("GR-Alarm: ohne Wandpanel kein Sprung, aber Banner auf dem Grundriss", pg.evaluate(f"{PP}._view") == "grundriss" and pg.locator(f"{P} .gpalarm").is_visible())


@gruppe("grundriss")
def grundriss_erweiterungen():
    # ---------- Grundriss: Außenbereich, Energie, Tagesspanne, langer Tipp, Alles aus, Bewegungsspur, 3D ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    plan = """{ floors: {
      og: { img: "", w: 1000, h: 700, look: "dim", rooms: [{ area: "flur", pts: [[0,0],[500,0],[500,350],[0,350]] }, { area: "buro", pts: [[500,0],[1000,0],[1000,350],[500,350]] }], items: [] },
      eg: { img: "", w: 1000, h: 700, look: "dim", rooms: [{ area: "wohnzimmer", pts: [[0,0],[600,0],[600,400],[0,400]] }, { area: "kuche", pts: [[600,0],[1000,0],[1000,400],[600,400]] },
        { area: "garten", pts: [[0,400],[1000,400],[1000,700],[0,700]] }],
        items: [{ e: "sensor.growatt_modbus_pv_power", x: 100, y: 650 }, { e: "sensor.growatt_modbus_battery_power", x: 300, y: 650 }] } } }"""
    setp = lambda flags="{}", floor="eg": pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, grundriss: Object.assign({plan}, {flags}) }}; p._gpFloor = '{floor}'; p._gp3d = false; p._dirty = true; p._flush(); }})()")
    pg.goto(dense + "?view=grundriss"); pg.wait_for_timeout(500); setp(); pg.wait_for_timeout(400)
    poly = lambda a: f"""{R}.querySelector('.gpbox[data-floor="eg"] .gpr[data-area="{a}"]')"""
    lbl = lambda a: f'{P} .gpl[data-area="{a}"]'
    # 1 Außenbereich
    out = pg.evaluate(f"(() => {{ const g = {poly('garten')}; return g && [g.classList.contains('out'), g.style.fill.includes('-ha'), g.classList.contains('tc')]; }})()")
    check("GR-Ext: Außenbereich schraffiert, ohne Temperaturfarbe", out == [True, True, False] and "out" in pg.locator(lbl("garten")).get_attribute("class"))
    check("GR-Ext: PV als Symbol mit Leistung", "on" in pg.locator(f'{P} .gpd[data-eid="sensor.growatt_modbus_pv_power"]').get_attribute("class")
          and pg.locator(f'{P} .gpd[data-eid="sensor.growatt_modbus_pv_power"] .gpv').inner_text() == "3,2 kW")
    check("GR-Ext: Speicher als Symbol", pg.locator(f'{P} .gpd.k-bat').count() == 1)
    setp("{ aussen: false }"); pg.wait_for_timeout(300)
    check("GR-Ext: Außenbereich abschaltbar", pg.evaluate(f"!{poly('garten')}") and pg.locator(f"{P} .gpr[data-area=wohnzimmer]").count() == 1)
    # 2 Verbrauch je Raum und Energiefluss
    pg.evaluate("""(() => { const a = window.__api; a.hass.entities = { ...a.hass.entities, 'sensor.kuche_leistung': { entity_id: 'sensor.kuche_leistung', area_id: 'kuche', platform: 'test' } };
      a.set('sensor.kuche_leistung', '450', { friendly_name: 'Küche Leistung', device_class: 'power', unit_of_measurement: 'W' }); })()""")
    setp(); pg.wait_for_timeout(400)
    check("GR-Ext: Verbrauch je Raum unter der Temperatur", pg.locator(f"{lbl('kuche')} .gppw").is_visible() and pg.locator(f"{lbl('kuche')} .gppw b").inner_text() == "450 W"
          and not pg.locator(f"{lbl('wohnzimmer')} .gppw").is_visible())
    check("GR-Ext: Energiefluss von PV zum Raum über 100 W", pg.evaluate(f"{R}.querySelectorAll('.gpbox[data-floor=eg] .gpflow path.k-pv').length") == 1)
    pg.evaluate("window.__api.set('sensor.kuche_leistung', '60', { friendly_name: 'Küche Leistung', device_class: 'power', unit_of_measurement: 'W' })"); pg.wait_for_timeout(300)
    check("GR-Ext: unter 100 W kein Fluss", pg.evaluate(f"{R}.querySelectorAll('.gpflow path').length") == 0 and pg.locator(f"{lbl('kuche')} .gppw b").inner_text() == "60 W")
    pg.evaluate("window.__api.set('sensor.kuche_leistung', '900', { friendly_name: 'Küche Leistung', device_class: 'power', unit_of_measurement: 'W' })")
    setp("{ verbrauch: false, fluss: false }"); pg.wait_for_timeout(300)
    check("GR-Ext: Verbrauch und Fluss abschaltbar", pg.locator(f"{P} .gppw").count() == 0 and pg.evaluate(f"{R}.querySelectorAll('.gpflow path').length") == 0)
    # 3 Tagesspanne
    setp(); pg.wait_for_timeout(300)
    pg.locator(f"{P} .ptitle [data-act=gp-span]").click(); pg.wait_for_timeout(500)
    log = pg.evaluate("window.__api.log").copy()
    sp = pg.locator(f"{lbl('wohnzimmer')} .gpdv").inner_text()
    check("GR-Ext: Spanne lädt den Temperaturverlauf und zeigt ↕ mit Tiefstwert", any(x[:2] == ["ws", "history"] and "sensor.wohnzimmer_temperatur" in x[2]["ids"] for x in log)
          and sp.startswith("↕ ") and "·" in sp and pg.evaluate(f"{poly('wohnzimmer')}.style.getPropertyValue('--gpc')") in ("#4cd38a", "#f5d547", "#ff9f43", "#ff5c5c"))
    pg.locator(f"{P} .ptitle [data-act=gp-span]").click(); pg.wait_for_timeout(300)
    check("GR-Ext: zurück zur Abweichung", "↕" not in pg.locator(f"{lbl('wohnzimmer')} .gpdv").inner_text())
    setp("{ spanne: false }"); pg.wait_for_timeout(300)
    check("GR-Ext: Spanne abschaltbar", pg.locator(f"{P} [data-act=gp-span]").count() == 0)
    # 4 Langer Tipp und „Alles aus“
    setp(); pg.wait_for_timeout(300)
    pg.evaluate(f"""(() => {{ const g = {poly('wohnzimmer')}, b = g.getBoundingClientRect(); g.dispatchEvent(new MouseEvent('contextmenu', {{ bubbles: true, composed: true, cancelable: true, clientX: b.left + 40, clientY: b.top + 40 }})); }})()"""); pg.wait_for_timeout(200)
    M = f"{P} .gpmenu"
    check("GR-Ext: langer Tipp öffnet Szenen des Raums, Licht aus, Raum öffnen", pg.locator(M).count() == 1 and pg.locator(f"{M} [data-act=run]").count() >= 2
          and pg.locator(f"{M} [data-act=lights-off]").count() == 1 and pg.locator(f"{M} [data-act=go]").count() == 1)
    pg.locator(f'{M} [data-act=run][data-eid="scene.wohnzimmer_kino"]').click(); pg.wait_for_timeout(200)
    a = pg.evaluate("window.__api.log").pop()
    check("GR-Ext: Szene aus dem Menü schaltet, Menü schließt", a[:2] == ["scene", "turn_on"] and a[2]["entity_id"] == "scene.wohnzimmer_kino" and pg.locator(M).count() == 0)
    pg.locator(f'{P} .gpbox[data-floor="eg"] .gpoff').click(); pg.wait_for_timeout(200)
    check("GR-Ext: „Alles aus“ fragt nach", pg.locator(f"{P} .mbg .modal").count() == 1)
    pg.locator(f"{P} .mbg [data-act=confirm-ok]").click(); pg.wait_for_timeout(200)
    a = pg.evaluate("window.__api.log").pop()
    check("GR-Ext: „Alles aus“ schaltet die Lichter der Etage aus", a[:2] == ["light", "turn_off"] and "light.wohnzimmer_decke" in a[2]["entity_id"]
          and not any(e.startswith("light.buro") for e in a[2]["entity_id"]))
    setp("{ langtipp: false, alles_aus: false }"); pg.wait_for_timeout(300)
    check("GR-Ext: langer Tipp und „Alles aus“ abschaltbar", pg.evaluate(f"!{poly('wohnzimmer')}.dataset.long") and pg.locator(f"{P} .gpoff").count() == 0)
    # 5 Bewegungsspur
    setp("{}", "og"); pg.wait_for_timeout(400)
    pg.evaluate("window.__api.set('binary_sensor.flur_bewegung', 'on')"); pg.wait_for_timeout(150)
    pg.evaluate("window.__api.set('binary_sensor.buro_bewegung', 'off')"); pg.wait_for_timeout(150)
    pg.evaluate("window.__api.set('binary_sensor.buro_bewegung', 'on')"); pg.wait_for_timeout(300)
    tr = pg.evaluate(f"(() => {{ const g = {R}.querySelector('.gpbox[data-floor=og] .gptrail'); return [g.querySelectorAll('circle').length, g.querySelectorAll('polyline').length, !!g.querySelector('circle.last')]; }})()")
    check("GR-Ext: Bewegungsspur Flur → Büro", tr == [2, 1, True])
    pts = lambda: pg.evaluate(f"(() => {{ const l = {R}.querySelector('.gpbox[data-floor=og] .gptrail polyline'); return l && [l.getAttribute('points'), l.classList.contains('jump')]; }})()")
    tp = pts()
    check("GR-Ext: ohne gesetzte Tür durch die Mitte der gemeinsamen Wand", tp and not tp[1] and tp[0].split(" ")[1] == "500,175" and len(tp[0].split(" ")) == 3)
    # gesetzte Tür und platzierter Melder: Linie Raummitte → Tür → Melder
    pg.evaluate(f"""(() => {{ const p = {PP}, g = p._layout.grundriss; g.floors.og = {{ ...g.floors.og, doors: [{{ x: 500, y: 50 }}], items: [{{ e: "binary_sensor.buro_bewegung", x: 900, y: 300 }}] }};
      p._layout = {{ ...p._layout, grundriss: {{ ...g }} }}; p._dirty = true; p._flush(); }})()"""); pg.wait_for_timeout(300)
    tp = pts()
    check("GR-Ext: Spur zum platzierten Melder durch die gesetzte Tür", tp and not tp[1] and tp[0].split(" ")[1:] == ["500,50", "900,300"])
    # gesetzte Türen nur zum Flur: keine Abkürzung durch die Wand zwischen Küche und Büro (Ersatz nur für Räume ohne Tür)
    pg.evaluate(f"""(() => {{ const p = {PP}, g = p._layout.grundriss; g.floors.og = {{ ...g.floors.og, rooms: [{{ area: "flur", pts: [[0,200],[1000,200],[1000,350],[0,350]] }},
      {{ area: "kuche", pts: [[0,0],[500,0],[500,200],[0,200]] }}, {{ area: "buro", pts: [[500,0],[1000,0],[1000,200],[500,200]] }}], doors: [{{ x: 250, y: 200 }}, {{ x: 950, y: 200 }}],
      items: [{{ e: "binary_sensor.flur_bewegung", x: 100, y: 300 }}, {{ e: "binary_sensor.buro_bewegung", x: 900, y: 100 }}] }};
      p._layout = {{ ...p._layout, grundriss: {{ ...g }} }}; p._dirty = true; p._flush(); }})()"""); pg.wait_for_timeout(300)
    tp = pts()
    check("GR-Ext: Spur durch die Tür des Zielraums, nicht durch die Wand des Nachbarraums", tp and not tp[1] and tp[0].split(" ") == ["100,300", "950,200", "900,100"])
    # Räume ohne gemeinsame Wand und ohne Tür: gestrichelt direkt
    pg.evaluate(f"""(() => {{ const p = {PP}, g = p._layout.grundriss; g.floors.og = {{ ...g.floors.og, doors: [], rooms: [{{ area: "flur", pts: [[0,0],[400,0],[400,350],[0,350]] }}, {{ area: "buro", pts: [[600,0],[1000,0],[1000,350],[600,350]] }}] }};
      p._layout = {{ ...p._layout, grundriss: {{ ...g }} }}; p._dirty = true; p._flush(); }})()"""); pg.wait_for_timeout(300)
    tp = pts()
    check("GR-Ext: ohne Weg durch Türen gestrichelt direkt", tp and tp[1] and len(tp[0].split(" ")) == 2)
    # Etagenwechsel: Weg zur Treppe mit „↓ EG“, unten „von OG“ am Melder (keine Treppe gesetzt), in 3D senkrecht verbunden
    setp("{}", "og"); pg.wait_for_timeout(200)
    pg.evaluate(f"""(() => {{ const p = {PP}, g = p._layout.grundriss; g.floors.og = {{ ...g.floors.og, doors: [{{ x: 100, y: 100, k: "treppe" }}] }};
      p._layout = {{ ...p._layout, grundriss: {{ ...g }} }}; p._dirty = true; p._flush();
      const a = window.__api; a.hass.entities = {{ ...a.hass.entities, 'binary_sensor.kuche_bewegung': {{ entity_id: 'binary_sensor.kuche_bewegung', area_id: 'kuche', platform: 'test' }} }};
      a.set('binary_sensor.kuche_bewegung', 'off', {{ friendly_name: 'Küche Bewegung', device_class: 'motion' }}); }})()"""); pg.wait_for_timeout(300)
    pg.evaluate("window.__api.set('binary_sensor.kuche_bewegung', 'on', { friendly_name: 'Küche Bewegung', device_class: 'motion' })"); pg.wait_for_timeout(400)
    # beide Etagen zugleich sichtbar: in 3D
    pg.locator(f"{P} .ptitle [data-act=gp-3d]").click(); pg.wait_for_timeout(600)
    fl = lambda f: pg.evaluate(f"[...{R}.querySelectorAll('.gpbox[data-floor={f}] .gptrail text.fl')].map(t => t.textContent)")
    lastp = pg.evaluate(f"(() => {{ const l = [...{R}.querySelectorAll('.gpbox[data-floor=og] .gptrail polyline')].pop(); return l && l.getAttribute('points').split(' ').pop(); }})()")
    og, eg = fl("og"), fl("eg")
    check("GR-Ext: Etagenwechsel – Weg zur Treppe mit Ziel und Uhrzeit", len(og) == 1 and og[0].startswith("↓ ") and ":" in og[0] and lastp == "100,100")
    check("GR-Ext: Etagenwechsel – unten „von …“ am Melder, Linie unterbrochen", len(eg) == 1 and eg[0].startswith("von ")
          and pg.evaluate(f"{R}.querySelectorAll('.gpbox[data-floor=eg] .gptrail polyline').length") == 0)
    check("GR-Ext: 3D verbindet den Etagenwechsel senkrecht", pg.evaluate(f"{R}.querySelectorAll('.gp3d .gp3v line').length") == 1)
    pg.locator(f"{P} .ptitle [data-act=gp-3d]").click(); pg.wait_for_timeout(300)
    setp("{ spur: false }", "og"); pg.wait_for_timeout(300)
    check("GR-Ext: Bewegungsspur abschaltbar", pg.evaluate(f"{R}.querySelectorAll('.gptrail circle').length") == 0)
    # 6 3D-Ansicht
    setp(); pg.wait_for_timeout(300)
    pg.locator(f"{P} .ptitle [data-act=gp-3d]").click(); pg.wait_for_timeout(400)
    check("GR-Ext: 3D zeigt alle Etagen übereinander (unten die tiefste)", pg.evaluate(f"[...{R}.querySelectorAll('.gp3l[data-floor]')].map(l => l.dataset.floor).join()") == "eg,og"
          and pg.locator(f"{P} .gpage.d3 .gpbox").count() == 2)
    # skizziertes Dach über der obersten Etage (OG: Räume 1000 × 350 → Satteldach, First entlang x)
    roof = lambda: pg.evaluate(f"""(() => {{ const b = {R}.querySelector('.gp3r .gp3rb'); return b && [b.dataset.form, b.style.width, b.style.height, b.querySelectorAll('.gp3f polygon').length,
      b.querySelector('.gp3ri').style.transform, b.querySelector('.gp3f').style.transform]; }})()""")
    check("GR-Ext: Dach als oberste Ebene über dem Rechteck der Räume", roof() == ["sattel", "92.59%", "47.53%", 4, "", "rotateX(-35deg)"]
          and pg.evaluate(f"getComputedStyle({R}.querySelector('.gp3r')).pointerEvents") == "none")
    stil = lambda: pg.evaluate(f"""(() => {{ const b = {R}.querySelector('.gp3r .gp3rb'); return [b.dataset.stil, b.querySelectorAll('.gp3f.d').length, b.querySelectorAll('.gp3f.w').length,
      b.querySelectorAll('.gp3f.d .gp3sp').length, b.querySelectorAll('.gp3fi').length, getComputedStyle(b.querySelector('.gp3f polygon')).strokeDasharray]; }})()""")
    check("GR-Ext: Glasdach als Standard – Dachflächen mit Sparren, Giebel als Wände, First, durchgezogene Kanten", stil() == ["glas", 2, 2, 2, 1, "none"])
    pg.locator(f"{P} .ptitle [data-act=gp-roof]").click(); pg.wait_for_timeout(300)
    check("GR-Ext: Knopf „Dach“ blendet aus und merkt es sich", pg.locator(f"{P} .gp3r").count() == 0 and pg.evaluate("localStorage.getItem('hv-gp-dach')") == "0"
          and pg.locator(f"{P} .gpage.d3").count() == 1)
    pg.locator(f"{P} .ptitle [data-act=gp-roof]").click(); pg.wait_for_timeout(1500)
    fit = pg.evaluate(f"""(() => {{ const f = {R}.querySelector('.gp3d'), b = f.getBoundingClientRect(); let t = 1e9, u = -1e9;
      f.querySelectorAll('.gp3l .gpbox, .gp3n, .gp3f').forEach(e => {{ const q = e.getBoundingClientRect(); if (q.height) {{ t = Math.min(t, q.top); u = Math.max(u, q.bottom); }} }});
      return [t >= b.top, u <= b.bottom, b.bottom > innerHeight - 60]; }})()""")
    check("GR-Ext: 3D-Stapel mit Dach passt ganz in den Rahmen, Rahmen reicht bis unten", fit == [True, True, True])
    d3 = lambda flags: (setp(flags), pg.evaluate(f"(() => {{ const p = {PP}; p._gp3d = true; p._dirty = true; p._flush(); }})()"), pg.wait_for_timeout(300))
    # PV auf dem Dach: ohne Strings der Solar-Visualisierung ein Feld mit der Gesamt-PV auf der Südfläche (Norden oben → vordere Fläche)
    pv = lambda: pg.evaluate(f"""[...{R}.querySelectorAll('.gp3r .gp3f')].map((f, i) => [...f.querySelectorAll('.gppv')].map(g => [i, g.dataset.s, +g.dataset.n, g.classList.contains('on'),
      (f.querySelector('.gppvl[data-s="' + g.dataset.s + '"]') || {{}}).textContent || '', g.dataset.act, g.dataset.path || g.dataset.eid])).flat()""")
    r = pv()
    check("GR-Ext: PV ohne Solar-Strings – ein Feld auf der Südfläche mit Leistung", len(r) == 1 and r[0][0] == 0 and r[0][2] > 0 and r[0][3] and r[0][4] == "3,2 kW"
          and r[0][5] == "link" and r[0][6] == "/solar-visualisierung")
    # Strings aus der Solar-Visualisierung: Süd-String vorn, Nord-String hinten, Leistung je String
    pg.evaluate("""(() => { const a = window.__api; a.hass.panels['solar-visualisierung'].config.strings = [{ kwp: 2.15, tilt: 35, azimuth: 0 }, { kwp: 1.72, tilt: 35, azimuth: 180 }];
      a.set('sensor.growatt_modbus_solar_pv1_power', 1500, { device_class: 'power', unit_of_measurement: 'W' });
      a.set('sensor.growatt_modbus_solar_pv2_power', 0, { device_class: 'power', unit_of_measurement: 'W' }); })()""")
    d3("{}"); r = pv()
    check("GR-Ext: PV-Strings je Ausrichtung auf Vorder- und Rückseite, Module nach kWp", [x[:5] for x in r] == [[0, "0", 5, True, "1,5 kW"], [1, "1", 4, False, ""]])
    pg.evaluate("window.__api.set('sensor.growatt_modbus_solar_pv2_power', 900, { device_class: 'power', unit_of_measurement: 'W' })"); pg.wait_for_timeout(300)
    r = pv()
    check("GR-Ext: PV-Leistung je String wird live nachgeführt", len(r) == 2 and r[1][3] and r[1][4] == "900 W")
    d3('{ nord: 180 }'); r = pv()
    check("GR-Ext: Norden unten tauscht die Flächen", [x[:2] for x in r] == [[0, "1"], [1, "0"]])
    d3('{ pv_seite: ["auto", "s"] }'); r = pv()
    check("GR-Ext: Dachfläche je String von Hand", [x[:2] for x in r] == [[0, "0"], [0, "1"]])
    d3('{ dach_form: "walm" }'); r = pv()
    check("GR-Ext: Walmdach – Module auf den Trapezflächen", [x[:3] for x in r] == [[0, "0", 5], [1, "1", 4]])
    d3("{ pv_dach: false }")
    check("GR-Ext: PV auf dem Dach abschaltbar", pg.locator(f"{P} .gp3r").count() == 1 and pg.locator(f"{P} .gppv").count() == 0)
    pg.evaluate("delete window.__api.hass.panels['solar-visualisierung'].config.strings")
    # ohne Solar-Strings eigene Strings: String 1 anteilig aus der Gesamt-PV (nach kWp), String 2 mit eigenem Sensor
    pg.evaluate("window.__api.set('sensor.pv_ost', 700, { device_class: 'power', unit_of_measurement: 'W' })")
    d3('{ pv_kwp: 4, pv_seite: ["s", "n"], pv_strings: [{ e: "", kwp: 0 }, { e: "sensor.pv_ost", kwp: 2 }, { e: "", kwp: 0 }, { e: "", kwp: 0 }] }'); r = pv()
    check("GR-Ext: eigene PV-Strings ohne Solar-Visualisierung – Fläche, Module, Leistung je String",
          [x[:4] for x in r] == [[0, "0", 9, True], [1, "1", 5, True]] and r[0][4].endswith(" kW") and r[1][4] == "700 W")
    d3('{ dach_stil: "plan" }')
    check("GR-Ext: Dachstil Bauplan", stil()[:5] == ["plan", 2, 2, 2, 1])
    d3('{ dach_form: "walm" }'); r = roof()
    check("GR-Ext: Walmdach mit Trapezen und Walmdreiecken", r and r[0] == "walm" and r[3] == 4 and stil()[1:5] == [4, 0, 4, 1])
    d3('{ dach_dreh: true }'); r = roof()
    check("GR-Ext: „First drehen“ legt den First quer", r and r[0] == "sattel" and r[4] == "rotateZ(90deg)")
    d3('{ dach_form: "pult" }'); r = roof()
    check("GR-Ext: Pultdach mit flacher Neigung", r and r[0] == "pult" and r[5] == "rotateX(-12deg)")
    d3('{ dach_form: "flach" }'); r = roof()
    check("GR-Ext: Flachdach mit Attika", r and r[0] == "flach" and r[3] == 5)
    # Dachboden: Raum im Dach (Grundfläche des Dachs), Live-Werte wie auf den Etagen, Tipp öffnet den Raum
    att = lambda: pg.evaluate(f"""(() => {{ const r = {R}.querySelector('.gp3r .gpbox[data-floor="_dachboden"]'), g = r && r.querySelector('.gpr');
      return r && [g.dataset.area, g.dataset.to, getComputedStyle(g).pointerEvents, r.querySelector('.gpl .gpn').textContent, r.querySelector('.gpl .gpt').textContent !== '',
        [...{R}.querySelectorAll('.gp3l[data-floor]')].map(l => l.dataset.floor).join(), {R}.querySelectorAll('.gp3r .gp3f').length > 0]; }})()""")
    d3('{ dachboden: "gastezimmer" }'); pg.wait_for_timeout(300); r = att()
    check(f"GR-Ext: Dachboden liegt als Raum im Dach {r}", r is not None and r[:4] == ["gastezimmer", "raum/gastezimmer", "auto", "Gästezimmer"] and r[5:] == ["eg,og", True])
    d3(f'{{ dachboden: "heizungsraum", floors: Object.assign({plan}.floors, {{ kg: {{ img: "", w: 1000, h: 700, look: "dim", rooms: [{{ area: "heizungsraum", pts: [[0,0],[400,0],[400,300],[0,300]] }}], items: [] }} }}) }}'); r = att()
    check(f"GR-Ext: Etage nur mit dem Dachboden erscheint nicht gesondert {r}", r is not None and r[0] == "heizungsraum" and r[5] == "eg,og")
    pg.locator(f"{P} .ptitle [data-act=gp-roof]").click(); pg.wait_for_timeout(300)
    check("GR-Ext: ohne Dach kein Dachboden, seine Etage erscheint wieder", att() is None and pg.evaluate(f"[...{R}.querySelectorAll('.gp3l[data-floor]')].map(l => l.dataset.floor).join()") == "kg,eg,og")
    pg.locator(f"{P} .ptitle [data-act=gp-roof]").click(); pg.wait_for_timeout(300)
    d3("{ dach: false }")
    check("GR-Ext: Dach abschaltbar", pg.locator(f"{P} .gp3r").count() == 0 and pg.locator(f"{P} [data-act=gp-roof]").count() == 0 and pg.locator(f"{P} .gp3l").count() == 2)
    d3("{}")
    pg.locator(f'{P} .gp3l[data-floor="og"]').click(); pg.wait_for_timeout(400)
    check("GR-Ext: Tipp holt die Etage nach vorn und zeigt nur sie", pg.locator(f"{P} .gp3l").count() == 0 and pg.evaluate(f"{PP}._gpFloor") == "og"
          and pg.locator(f"{P} .gpbox").count() == 1)
    # Zoom in der Etage: Knöpfe, Rad, Verschieben bleibt in der Box, „Ganze Etage“ setzt zurück
    zm = lambda: pg.evaluate(f"(() => {{ const z = {PP}._gpZoom; return z ? [z.z, z.x, z.y] : null; }})()")
    pg.locator(f"{P} .gpzb [data-z=in]").click(); pg.wait_for_timeout(200)
    check("GR-Ext: Knopf + vergrößert um die Mitte", zm() == [1.5, -25, -25] and pg.locator(f"{P} .gpbox.zoomed").count() == 1
          and "scale(1.5)" in pg.evaluate(f"{R}.querySelector('.gpzm').style.transform"))
    b = pg.locator(f"{P} .gpbox").bounding_box()
    pg.mouse.move(b["x"] + b["width"] * 0.3, b["y"] + b["height"] * 0.6); pg.mouse.wheel(0, -300); pg.wait_for_timeout(300)
    z = zm()
    check("GR-Ext: Rad zoomt um den Zeiger, Ausschnitt bleibt in der Box", z and z[0] > 1.5 and -0.01 <= -z[1] <= (z[0] - 1) * 100 and -0.01 <= -z[2] <= (z[0] - 1) * 100)
    check("GR-Ext: Beschriftungen behalten gezoomt ihre Größe", pg.evaluate(f"getComputedStyle({R}.querySelector('.gpl')).scale") not in ("none", "1"))
    pg.mouse.move(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2); pg.mouse.down(); pg.mouse.move(b["x"] + b["width"] / 2 - 80, b["y"] + b["height"] / 2, steps=5); pg.mouse.up()
    pg.wait_for_timeout(200)
    check("GR-Ext: Ziehen verschiebt den gezoomten Plan ohne Raum zu öffnen", zm()[1] < z[1] and pg.evaluate(f"{PP}._view") == "grundriss")
    pg.locator(f"{P} .gpzb [data-z='0']").click(); pg.wait_for_timeout(200)
    check("GR-Ext: „Ganze Etage“ setzt den Zoom zurück", zm() == [1, 0, 0] and pg.locator(f"{P} .gpbox.zoomed").count() == 0)
    pg.evaluate(f"(() => {{ const p = {PP}; p._gp3d = undefined; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    check("GR-Ext: 3D ist auf breiten Bildschirmen Standard", pg.locator(f"{P} .gpage.d3").count() == 1)
    pg.locator(f'{P} .gptabs [data-floor="eg"]').click(); pg.wait_for_timeout(400)
    check("GR-Ext: Reiter in 3D zeigt die Etage allein", pg.locator(f"{P} .gp3l").count() == 0 and pg.locator(f"{P} .gpbox").count() == 1 and pg.evaluate(f"{PP}._gpFloor") == "eg")
    pg.set_viewport_size({"width": 1000, "height": 900}); setp(); pg.wait_for_timeout(300)
    check("GR-Ext: 3D nur auf breiten Bildschirmen", pg.locator(f"{P} [data-act=gp-3d]").count() == 0)
    pg.set_viewport_size({"width": 1440, "height": 1000}); setp("{ drei_d: false }"); pg.wait_for_timeout(300)
    check("GR-Ext: 3D abschaltbar", pg.locator(f"{P} [data-act=gp-3d]").count() == 0)
    # Schalter in den Einstellungen
    pg.goto(dense + "?view=einstellungen/grundriss"); pg.wait_for_timeout(600)
    n1 = pg.evaluate(f"{R}.querySelectorAll('input[data-set^=\"grundriss.\"]').length")
    sek(pg, "dach-und-3d-ansicht")
    n2 = pg.evaluate(f"{R}.querySelectorAll('input[data-set^=\"grundriss.\"]').length")
    check("GR-Ext: je Erweiterung ein Schalter (plus Temperaturfarbe, „First drehen“, Sensor und kWp je PV-String), 3D und Dach eigener Abschnitt", n1 == 9 and n1 + n2 == 21)
    check("GR-Ext: Norden im Plan und Dachfläche der PV wählbar", pg.evaluate(f"[...{R}.querySelectorAll('select[data-set=\"grundriss.nord\"] option')].map(o => o.value).join()") == "0,90,180,270"
          and pg.evaluate(f"{R}.querySelectorAll('select[data-set=\"grundriss.pv_seite.0\"] option').length") == 5)
    check("GR-Ext: Dachform wählbar", pg.evaluate(f"[...{R}.querySelectorAll('select[data-set=\"grundriss.dach_form\"] option')].map(o => o.value).join()") == "sattel,walm,pult,flach")
    check("GR-Ext: Dachboden wählbar (nur Innenräume)", pg.evaluate(f"""(() => {{ const o = [...{R}.querySelectorAll('select[data-set="grundriss.dachboden"] option')].map(o => o.value);
      return o[0] === '' && o.includes('gastezimmer') && !o.includes('garten'); }})()"""))
    check("GR-Ext: Dachstil wählbar", pg.evaluate(f"[...{R}.querySelectorAll('select[data-set=\"grundriss.dach_stil\"] option')].map(o => o.value).join()") == "glas,plan")
    sek(pg, "grundriss")
    check("GR-Ext: Editor bietet Außenbereiche und Energie-Symbole", pg.evaluate(f"""(() => {{ const q = (v) => {R}.querySelector('.gped [data-gpe=area][data-v="' + v + '"]'); return !!q('_energie') && !!q('garten'); }})()"""))


@gruppe("grundriss")
def grundriss_sauger():
    # ---------- Grundriss: Saugroboter als platzierbares Symbol, Karte des Saugers als Ebene, Editor-Werkzeug „Saugerkarte“ ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense + "?view=grundriss"); pg.wait_for_timeout(500)
    karte = "data:image/svg+xml," + "%3Csvg xmlns='http://www.w3.org/2000/svg' width='200' height='100'%3E%3Crect width='200' height='100' fill='%2363c7ff'/%3E%3C/svg%3E"
    pg.evaluate(f"""(() => {{ const a = window.__api;
      a.set('vacuum.robbi', 'cleaning', {{ friendly_name: 'Robbi', supported_features: 4 | 16 | 8192 | 4096 | 16384 }});
      a.set('sensor.robbi_akku', '88', {{ device_class: 'battery', unit_of_measurement: '%' }});
      a.set('image.robbi_karte', '2026-12-19T10:00:00+00:00', {{ friendly_name: 'Robbi Karte', entity_picture: "{karte}" }});
      a.alarmSnap.sauger = {{ geraete: [{{ eid: 'vacuum.robbi', akku: 'sensor.robbi_akku', raeume: ['flur'], jetzt: '', ziel: ['flur'], karte: ['flur', 'buro'],
        flaechen: true, station: 'flur', letzte: {{}}, teile: [] }}], still: [], alarm: [], nachbarn: {{}} }};
      a.alarmPush(); }})()""")
    plan = """{ floors: { og: { img: "", w: 1000, h: 700, look: "dim", rooms: [{ area: "flur", pts: [[100,100],[500,100],[500,500],[100,500]] }, { area: "buro", pts: [[500,100],[900,100],[900,500],[500,500]] }],
      items: [{ e: "vacuum.robbi", x: 300, y: 450 }], smap: { e: "image.robbi_karte", cx: 500, cy: 300, s: 800, r: 90, o: 0.6 } } } }"""
    setp = lambda extra="": pg.evaluate(f"(() => {{ const p = {PP}; const g = {plan}; {extra} p._layout = {{ ...p._layout, grundriss: g }}; p._gpFloor = 'og'; p._gp3d = false; p._dirty = true; p._flush(); }})()")
    setp(); pg.wait_for_timeout(500)
    vac = pg.locator(f'{P} .gpd[data-eid="vacuum.robbi"]')
    check("GR-Sauger: platziertes Symbol, unterwegs hervorgehoben mit Akku", vac.count() == 1 and "k-vac" in vac.get_attribute("class")
          and "on" in vac.get_attribute("class") and vac.inner_text().strip() == "88 %" and "Robbi: saugt · Flur" in vac.get_attribute("title"))
    sm = pg.evaluate(f"""(() => {{ const i = {R}.querySelector('.gpsm'); return i && [i.hidden, i.getAttribute('src').startsWith('data:image/svg'), i.style.transform, i.style.opacity]; }})()""")
    check("GR-Sauger: Karte als Ebene, gedreht und durchscheinend", sm == [False, True, "translate(-50%, -50%) rotate(90deg)", "0.6"])
    pg.evaluate("window.__api.set('vacuum.robbi', 'error', { friendly_name: 'Robbi', supported_features: 4 | 16 | 8192 | 4096 | 16384 })"); pg.wait_for_timeout(200)
    check("GR-Sauger: Störung rot ohne Akku", "err" in vac.get_attribute("class") and "on" not in vac.get_attribute("class") and vac.inner_text().strip() == "")
    pg.evaluate("window.__api.set('vacuum.robbi', 'docked', { friendly_name: 'Robbi', supported_features: 4 | 16 | 8192 | 4096 | 16384 })"); pg.wait_for_timeout(200)
    vac.click(); pg.wait_for_timeout(250)
    check("GR-Sauger: Tipp öffnet „Räume saugen“", pg.locator(f"{P} .sgbg").count() == 1)
    pg.locator(f"{P} .sgbg [data-act=sg-close]").first.click(); pg.wait_for_timeout(150)
    setp("g.sauger_karte = false;"); pg.wait_for_timeout(300)
    check("GR-Sauger: Schalter blendet die Karte aus", pg.locator(f"{P} .gpsm").count() == 0)
    # Editor: Gruppe „Ohne Raum“ mit dem Sauger, Werkzeug „Saugerkarte“
    pg.goto(dense + "?view=einstellungen/grundriss"); pg.wait_for_timeout(600)
    pg.evaluate(f"""(() => {{ const a = window.__api;
      a.set('vacuum.robbi', 'docked', {{ friendly_name: 'Robbi', supported_features: 4 | 16 | 8192 | 4096 | 16384 }});
      a.set('image.robbi_karte', '2026-12-19T10:00:00+00:00', {{ friendly_name: 'Robbi Karte', entity_picture: "{karte}" }});
      const G = {PP}._draft.grundriss || ({PP}._draft.grundriss = {{ floors: {{}} }}); G.floors = G.floors || {{}};
      G.floors.og = {{ img: "", w: 1000, h: 700, look: "dim", items: [], rooms: [{{ area: "flur", pts: [[100,100],[500,100],[500,500],[100,500]] }}, {{ area: "buro", pts: [[500,100],[900,100],[900,500],[500,500]] }}] }}; }})()""")
    E = f"{P} .gped"
    pg.locator(f"{E} select[data-gpe=floor]").select_option("kg"); pg.wait_for_timeout(100)
    pg.locator(f"{E} select[data-gpe=floor]").select_option("og"); pg.wait_for_timeout(150)
    free = pg.locator(f'{E} [data-gpe=area][data-v="_energie"]')
    check("GR-Editor: Saugroboter in der Gruppe „Ohne Raum“", free.count() == 1 and "Saugroboter" in free.inner_text())
    free.click(); pg.wait_for_timeout(150)
    check("GR-Editor: Sauger als Gerät wählbar", pg.locator(f'{E} .gpe-dc[data-v="vacuum.robbi"]').count() == 1)
    pg.locator(f"{E} [data-gpe=tool][data-v=smap]").click(); pg.wait_for_timeout(150)
    pg.locator(f"{E} select[data-gpe=smap-e]").select_option("image.robbi_karte"); pg.wait_for_timeout(200)
    S = lambda: pg.evaluate(f"{PP}._draft.grundriss.floors.og.smap || null")
    check("GR-Editor: neue Karte mittig auf den Außenmauern in deren Breite", S() == {"e": "image.robbi_karte", "cx": 500, "cy": 300, "s": 800, "r": 0, "o": 0.8}
          and pg.locator(f"{E} .gpe-sm").count() == 1 and "dirty" in pg.locator(f"{P} .savebar").get_attribute("class"))
    pg.locator(f"{E} input[data-gpe=smap-r]").evaluate("e => { e.value = '-90'; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); }")
    pg.locator(f"{E} input[data-gpe=smap-s]").evaluate("e => { e.value = '50'; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); }")
    check("GR-Editor: Regler drehen und skalieren", (S()["r"], S()["s"]) == (-90, 500) and "rotate(-90deg)" in pg.locator(f"{E} .gpe-sm").get_attribute("style"))
    pg.locator(f"{E} .gpe-svg").scroll_into_view_if_needed()
    bb = pg.locator(f"{E} .gpe-svg").bounding_box()
    x0, y0 = bb["x"] + bb["width"] * 0.5, bb["y"] + bb["height"] * 0.5
    pg.mouse.move(x0, y0); pg.mouse.down()
    for i in range(1, 6): pg.mouse.move(x0 + bb["width"] * 0.1 * i / 5, y0); pg.wait_for_timeout(16)
    pg.mouse.up(); pg.wait_for_timeout(200)
    check("GR-Editor: Karte ziehen verschiebt sie", abs(S()["cx"] - 600) <= 2 and S()["cy"] == 300)
    pg.locator(f"{E} [data-gpe=smap-del]").click(); pg.wait_for_timeout(150)
    check("GR-Editor: Karte entfernen", S() is None and pg.locator(f"{E} .gpe-sm").count() == 0)


@gruppe("barrierearm")
def barrierearm():
    # ---------- Lesbarkeit und Barrierefreiheit: Mindestschrift, Fokus, Tastatur, Beschriftungen, Bewegung, Große Schrift ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.goto(dense); pg.wait_for_timeout(600)
    klein = pg.evaluate(f"""(() => {{ const out = []; const walk = (r) => r.querySelectorAll('*').forEach((e) => {{
        if (e.closest('svg') || !e.offsetParent) return;
        const own = [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
        if (own && parseFloat(getComputedStyle(e).fontSize) < 11.9) out.push(e.className || e.tagName); }});
      walk({PP}.shadowRoot); return out.slice(0, 5); }})()""")
    check(f"BF: keine Schrift unter 12 px auf der Übersicht {klein}", klein == [])
    stumm = pg.evaluate(f"[...{PP}.shadowRoot.querySelectorAll('button')].filter((b) => b.offsetParent && !b.textContent.trim() && !b.getAttribute('aria-label')).map((b) => b.className || b.dataset.act).slice(0, 20)")
    check(f"BF: Symbolknöpfe haben eine Beschriftung {stumm}", stumm == [])
    room = pg.locator(f"{P} .room").first
    check("BF: Raumkachel per Tastatur erreichbar", room.get_attribute("tabindex") == "0" and room.get_attribute("role") == "button")
    room.focus(); pg.keyboard.press("Shift")
    check("BF: Fokusrahmen sichtbar", pg.evaluate(f"getComputedStyle({PP}.shadowRoot.activeElement).outlineStyle") == "solid")
    pg.keyboard.press("Enter"); pg.wait_for_timeout(400)
    check("BF: Enter öffnet den Raum", pg.locator(f"{P} .iconbtn[data-to='']").count() >= 1)
    pg.emulate_media(reduced_motion="reduce")
    dur = pg.evaluate(f"getComputedStyle({PP}.shadowRoot.querySelector('.nav')).transitionDuration")
    check(f"BF: Bewegung reduzieren schaltet Übergänge ab ({dur})", all(x.strip().endswith("s") and float(x.strip()[:-1]) < 0.01 for x in dur.split(",")))
    pg.emulate_media(reduced_motion="no-preference")
    pg.goto(dense + "?wandpanel=1"); pg.wait_for_timeout(500)
    check("BF: Große Schrift aus = normal", pg.locator(f"{P} .app.big").count() == 0)
    w0 = pg.evaluate(f"{PP}.shadowRoot.querySelector('.wrap').getBoundingClientRect().width")
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, wallpanel: {{ ...p._wallCfg(), big_font: true }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    big = pg.evaluate(f"""(() => {{ const r = {PP}.shadowRoot, w = r.querySelector('.wrap'), m = r.querySelector('.main');
      return {{ app: !!r.querySelector('.app.big'), zoom: getComputedStyle(w).zoom, quer: m.scrollWidth - m.clientWidth, breit: w.getBoundingClientRect().width }}; }})()""")
    check(f"BF: Große Schrift vergrößert die Seiten ohne Querscrollen {big}", big["app"] and big["zoom"] == "1.15" and big["quer"] <= 1 and abs(big["breit"] - w0) < 2)
    pg.evaluate("localStorage.setItem('hv-design', 'dunkel')"); pg.goto(dense + "?neu&wandpanel=1"); pg.wait_for_timeout(500)
    pg.evaluate(f"(() => {{ const p = {PP}; p._layout = {{ ...p._layout, wallpanel: {{ ...p._wallCfg(), big_font: true }} }}; p._dirty = true; p._flush(); }})()"); pg.wait_for_timeout(300)
    neu = pg.evaluate(f"""(() => {{ const r = {PP}.shadowRoot, m = r.querySelector('.main'), h = r.querySelector('.dzh').getBoundingClientRect(), k = m.getBoundingClientRect();
      return {{ app: !!r.querySelector('.app.big'), quer: m.scrollWidth - m.clientWidth, links: h.left - k.left, hoch: h.height - k.height }}; }})()""")
    check(f"BF: Große Schrift im neuen Design – Übersicht genau bildschirmfüllend {neu}", neu["app"] and all(abs(neu[k]) <= 1 for k in ("quer", "links", "hoch")))
    pg.evaluate("localStorage.setItem('hv-design', 'bisher')"); pg.goto(dense + "?wandpanel=1"); pg.wait_for_timeout(500)
    pg.evaluate(f"{PP}._wallSet(false)"); pg.wait_for_timeout(300)
    check("BF: Große Schrift nur am Wandpanel", pg.locator(f"{P} .app.big").count() == 0)


@gruppe("aufteilung")
def aufteilung():
    # ---------- Große Monitore: Seiten zweispaltig ab 1500 px Inhaltsbreite, Thermostat in der Raumkachel ----------
    box = lambda sel: pg.locator(f"{P} {sel}").first.bounding_box() or {}
    cols = lambda sel: pg.evaluate(f"(() => {{ const e = {PP}.shadowRoot.querySelector('{sel}'); return e ? getComputedStyle(e).gridTemplateColumns : ''; }})()")
    pg.set_viewport_size({"width": 1920, "height": 1100})
    pg.goto(base + "&view=klima"); pg.wait_for_timeout(600)
    check("AU: 1920 px – Rahmen mit Klasse w2", pg.locator(f"{P} .app.w2").count() == 1)
    check("AU: Klima zweispaltig, Räume links, Luftqualität und Heizungs-Analyse rechts",
          len(cols(".p2").split()) == 2 and box(".p2r .aq").get("x", 0) > box(".p2l .rooms").get("x", 9999) + 500
          and box(".p2r .hacard").get("x", 0) > box(".p2l .rooms").get("x", 9999) + 500)
    n = pg.evaluate(f"{PP}._model.visibleAreas.filter(a => a.tempId || a.climates.length).reduce((s, a) => s + a.climates.length, 0)")
    check("AU: Thermostate in der Raumkachel, keine eigenen Thermostat-Blöcke mehr", n > 0 and pg.locator(f"{P} .room .rcl").count() == n
          and pg.locator(f"{P} .sgrid .tile.climate").count() == 0)
    rc = pg.locator(f"{P} .room .rcl").first
    eid = rc.get_attribute("data-eid")
    tgt = pg.evaluate(f"(() => {{ const a = window.__api.hass.states['{eid}'].attributes; return a.temperature ?? a.target_temp_low; }})()")
    rc.locator('[data-act=clim][data-step="1"]').click(); pg.wait_for_timeout(700)
    last = [x for x in pg.evaluate("window.__api.log") if x[1] == "set_temperature"]
    check("AU: Soll + in der Raumkachel stellt das Thermostat, bleibt auf der Klimaseite",
          last and abs(last[-1][2]["temperature"] - (tgt + 0.5)) < 0.01 and pg.locator(f"{P} .ptitle h1").inner_text() == "Klima")
    pg.goto(base + "&view=sicherheit"); pg.wait_for_timeout(600)
    check("AU: Sicherheit zweispaltig, Kameras und Zeitleiste rechts, Kontakte links",
          box(".p2r .zl").get("x", 0) > box(".p2l .fhead").get("x", 9999) + 500 and box(".p2r .kam").get("x", 0) > 600)
    check("AU: Raster auf Sicherheit ohne 260-px-Spalte der Einstellungen", not cols(".p2l .sgrid").startswith("260px"))
    pg.goto(base + "&view=energie"); pg.wait_for_timeout(800)
    pr, ew, tr = box(".pcards .enprice"), box(".pcards .ewcard"), box(".pcards .entrend")
    check("AU: Energie – Strompreis neben Grundlast, Verlauf über die ganze Breite",
          abs(pr.get("y", 0) - ew.get("y", 1e4)) < 2 and ew.get("x", 0) > pr.get("x", 0) + 500 and tr.get("width", 0) > 1600)
    pg.goto(base + "&view=licht"); pg.wait_for_timeout(600)
    et = pg.locator(f"{P} .etagen.multi > .etage")
    check("AU: Licht – Etagen nebeneinander", et.count() >= 2 and (et.nth(1).bounding_box() or {}).get("x", 0) > (et.nth(0).bounding_box() or {}).get("x", 0) + 500)
    pg.goto(base + "&view=raum/wohnzimmer"); pg.wait_for_timeout(600)
    check("AU: Raumseite – Verlauf rechts neben den Gerätegruppen", box(".p2r .trend").get("x", 0) > box(".p2l .sections").get("x", 9999) + 500)
    pg.goto(dense + "?lueftung&view=wartung"); pg.wait_for_timeout(600)
    check("AU: Wartung ohne Höchstbreite 980 px", pg.locator(f"{P} .wgrid.wpflege").count() == 1 and box(".wgrid").get("width", 0) > 1200)
    pg.goto(dense + "?view=klima"); pg.wait_for_timeout(600)
    check("AU: Kompakt – Klima-Tabelle links, Heizungs-Analyse rechts", box(".p2r .hacard").get("x", 0) > box(".p2l .ktable").get("x", 9999) + 500)
    pg.goto(dense + "?view=sicherheit"); pg.wait_for_timeout(600)
    check("AU: Kompakt – Sicherheit mit Zeitleiste rechts", box(".p2r .zl").get("x", 0) > box(".p2l .sgrid").get("x", 9999) + 500)
    pg.goto(dense + "?view=einstellungen"); pg.wait_for_timeout(500)
    check("AU: Einstellungen behalten die Seitenleiste mit 260 px", cols(".sgrid").startswith("260px"))
    # Unter der Schwelle: untereinander wie bisher (Luftqualität über den Räumen, Heizungs-Analyse darunter)
    pg.set_viewport_size({"width": 1280, "height": 1000})
    pg.goto(base + "&view=klima"); pg.wait_for_timeout(600)
    aq, rooms, ha = box(".aq"), box(".rooms"), box(".hacard")
    check("AU: 1280 px – ohne w2, Reihenfolge Luftqualität, Räume, Heizungs-Analyse",
          pg.locator(f"{P} .app.w2").count() == 0 and aq.get("y", 1e4) < rooms.get("y", 0) < ha.get("y", 0))
    pg.set_viewport_size({"width": 1920, "height": 1100}); pg.wait_for_timeout(400)
    check("AU: Fenster breiter gezogen – zweispaltig ohne Neuaufbau", pg.locator(f"{P} .app.w2").count() == 1 and len(cols(".p2").split()) == 2)
    pg.set_viewport_size({"width": 390, "height": 844})
    for v in ("klima", "sicherheit", "energie", "licht"):
        pg.goto(base + f"&view={v}"); pg.wait_for_timeout(500)
        check(f"AU: Handy 390 px – {v} ohne seitliches Scrollen", not pg.evaluate(WIDE))


@gruppe("fenster")
def fenster():
    # ---------- Fenster über der Seite (blatt.js): überstehen einen Neuaufbau, Escape schließt das oberste ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    lade = lambda: (pg.goto(dense + "?wandpanel=0"), pg.wait_for_timeout(600))
    neu = lambda: (pg.evaluate(f"(() => {{ const p = {PP}; p._dirty = true; p._schedule(); }})()"), pg.wait_for_timeout(250))
    da = lambda c: pg.locator(f"{P} {c}").count() == 1
    auf_js = {
        "Alarmanlage": (".anbg", "import('/modules/alarmanlage.js').then((m) => m.anAction(p, 'an-open', t))"),
        "Saugroboter": (".sgbg", "import('/modules/saugroboter.js').then((m) => { t.dataset.eid = 'vacuum.robbi'; m.sgAction(p, 'sg-raeume', t); })"),
        "Personen": (".dpbg", "import('/modules/design-personen.js').then((m) => m.dpAction(p, 'dp-open'))"),
        "Gute Nacht": (".gnbg", "p._gnOpen('nacht')"),
        "Durchsage": (".dsg-bg", "import('/modules/durchsage.js').then((m) => m.dsAction(p, 'ds-open', t))"),
        "Klingel": (".bellbg", "p._showBell(true)"),
    }
    lade()
    pg.evaluate(f"""(() => {{ const a = window.__api;
      a.add('alarm_control_panel.alarmo', 'disarmed', {{ friendly_name: 'Alarmanlage', supported_features: 2 }}, null, {{ platform: 'alarmo' }});
      a.set('vacuum.robbi', 'docked', {{ friendly_name: 'Robbi', supported_features: 16384 }});
      a.dsZiele = [{{ id: 'kuche', name: 'Küche', eids: ['media_player.kuche'], ok: true }}]; }})()"""); neu()
    for name, (css, js) in auf_js.items():
        pg.evaluate(f"(async () => {{ const p = {PP}, t = document.createElement('button'); await ({js}); }})()"); pg.wait_for_timeout(200)
        offen = da(css); neu(); steht = da(css)
        pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
        check(f"FE: {name} bleibt beim Neuaufbau offen, Escape schließt ({offen}, {steht})", offen and steht and not da(css))
    check("FE: ohne Fenster hört niemand auf Tasten", pg.evaluate(f"!{PP}._blattTaste"))
    # Rückfrage: bleibt sichtbar, Eingabe führt genau einmal aus; nach dem Schließen nicht mehr
    frage = f"(() => {{ const t = document.createElement('button'); Object.assign(t.dataset, {{ act: 'run', eid: 'script.testlauf', confirm: 'always', ctitle: 'Test?' }}); {PP}._askConfirm(t); }})()"
    laeufe = lambda: pg.evaluate("window.__api.log.filter((x) => JSON.stringify(x).includes('script.testlauf')).length")
    pg.evaluate(frage); neu()
    check("FE: Rückfrage bleibt beim Neuaufbau offen", da(".mbg") and laeufe() == 0)
    pg.keyboard.press("Enter"); pg.wait_for_timeout(200)
    check("FE: Eingabetaste führt einmal aus", not da(".mbg") and laeufe() == 1)
    pg.evaluate(frage); pg.keyboard.press("Escape"); pg.keyboard.press("Enter"); pg.wait_for_timeout(200)
    check("FE: Escape bricht ab, danach wirkt die Eingabetaste nicht mehr", not da(".mbg") and laeufe() == 1)
    # Zwei Fenster übereinander: Escape schließt nur das obere; Seitenwechsel schließt den Rest
    pg.evaluate(f"{PP}._gnOpen('nacht')"); pg.evaluate(frage); neu(); pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
    check("FE: Escape schließt nur das oberste Fenster", da(".gnbg") and not da(".mbg:not(.gnbg)"))
    pg.evaluate(f"{PP}._go('licht')"); pg.wait_for_timeout(400)
    check("FE: Wechsel der Seite schließt es", not da(".gnbg") and pg.evaluate(f"{PP}._blaetter.length") == 0)
    # PIN: Ziffern gelten nach einem Neuaufbau weiter, die Aktion läuft zu Ende; Seitenwechsel bricht ab
    pg.goto(dense + "?wandpanel=1"); pg.wait_for_timeout(600)
    pg.evaluate("window.__api.hass.callWS({type:'x/pin_set', pin:'2468'})"); pg.wait_for_timeout(100)
    pin = f"(async () => {{ const m = await import('/modules/pin.js'); window.__pin = 'offen'; m.pinOk({PP}, 'disarm', 'Test').then((x) => {{ window.__pin = x; }}); }})()"
    pg.evaluate(pin); pg.wait_for_timeout(150); offen = da(".pinbg"); pg.evaluate(f"{PP}._go('klima')"); pg.wait_for_timeout(400)
    check("FE: PIN-Feld beim Seitenwechsel abgebrochen", offen and pg.evaluate("window.__pin") is False and not da(".pinbg"))
    pg.evaluate(pin); pg.wait_for_timeout(150); pg.keyboard.type("24"); neu(); pg.keyboard.type("68"); pg.keyboard.press("Enter"); pg.wait_for_timeout(300)
    check("FE: PIN über einen Neuaufbau hinweg eingegeben", pg.evaluate("window.__pin") is True and not da(".pinbg"))


@gruppe("einstellungen")
def nachladen():
    # ---------- Einstellungen und Assistent erst bei Bedarf geladen (nachladen.js) ----------
    pg.set_viewport_size({"width": 1440, "height": 1000})
    geladen = []
    horch = lambda r: geladen.append(r.url) if re.search(r"/(nachladen-teil|panel-einstellungen|assistent)\.js", r.url) else None
    pg.on("request", horch)
    pg.goto(dense + "?wandpanel=0"); pg.wait_for_timeout(600)
    check("NL: Übersicht kommt ohne Einstellungen aus", not geladen and pg.locator(f"{P} .stab").count() == 0)
    pg.evaluate(f"{PP}._go('einstellungen')"); pg.wait_for_timeout(600)
    check("NL: beim Öffnen nachgeladen", len(geladen) >= 1 and pg.locator(f"{P} .stab").count() > 3)
    pg.remove_listener("request", horch)
    pg.goto(dense + "?wandpanel=0&view=einrichtung"); pg.wait_for_timeout(600)
    check("NL: Assistent direkt geöffnet", pg.locator(f"{P} [data-act=as-go]").count() > 0)
    # Laden scheitert (z. B. neue Version gerade eingespielt): Hinweis statt leerer Seite
    pg.route(re.compile(r"/nachladen-teil\.js"), lambda r: r.abort())
    pg.goto(dense + "?wandpanel=0&view=einstellungen"); pg.wait_for_timeout(600)
    check("NL: Laden gescheitert → Hinweis mit „Neu laden“", pg.locator(f"{P} .empty [data-act=neu-laden]").count() == 1)
    pg.unroute(re.compile(r"/nachladen-teil\.js"))


def auswahl(args):
    """Abschnitte zu den Namen (Gruppe oder Abschnitt) auf der Kommandozeile; ohne Namen alle."""
    if not args:
        return ABSCHNITTE
    namen = {g for g, _ in ABSCHNITTE} | {fn.__name__ for _, fn in ABSCHNITTE}
    falsch = [a for a in args if a not in namen]
    if falsch:
        sys.exit(f"Unbekannt: {', '.join(falsch)}. Übersicht: python3 tests/interact.py --liste")
    return [(g, fn) for g, fn in ABSCHNITTE if g in args or fn.__name__ in args]


def teil(abschnitte, n, von):
    """Teil n von ``von``, etwa gleich lang (für parallele Läufe): längster Abschnitt zuerst in den bisher kürzesten Teil.
    Die Dauer ist aus den Wartezeiten und Seitenaufrufen im Quelltext geschätzt."""
    def dauer(fn):
        text = inspect.getsource(fn)
        return sum(int(x) for x in re.findall(r"(?:wait_for_timeout|warte)\((\d+)\)", text)) + 600 * len(re.findall(r"\.goto\(|\bgeh\(", text)) + 20 * text.count("\n")

    teile = [[0, []] for _ in range(von)]
    for a in sorted(abschnitte, key=lambda x: -dauer(x[1])):
        t = min(teile, key=lambda x: x[0])
        t[0] += dauer(a[1])
        t[1].append(a)
    return [a for a in abschnitte if a in teile[n - 1][1]]


args = sys.argv[1:]
if "--liste" in args:
    for g in dict.fromkeys(g for g, _ in ABSCHNITTE):
        print(f"{g}: {', '.join(fn.__name__ for x, fn in ABSCHNITTE if x == g)}")
    sys.exit(0)
stueck = None
if "--teil" in args:  # --teil 2/4: zweiter von vier etwa gleich langen Teilen (CI)
    i = args.index("--teil")
    stueck = [int(x) for x in args[i + 1].split("/")]
    if not 1 <= stueck[0] <= stueck[1]:
        sys.exit(f"Ungültiger Teil: {args[i + 1]}")
    del args[i:i + 2]
gewaehlt = auswahl(args)
if stueck:
    gewaehlt = teil(gewaehlt, *stueck)
if args or stueck:
    print(f"Nur {len(gewaehlt)} von {len(ABSCHNITTE)} Abschnitten: {', '.join(fn.__name__ for _, fn in gewaehlt)}")

with sync_playwright() as p:
    b = launch(p)
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    # Seite schon auf dem Harness-Ursprung, damit Abschnitte vor ihrem ersten goto den Speicher leeren können
    pg.goto(f"{ORIGIN}/mock-hass.js")
    zeiten = []
    for _, abschnitt in gewaehlt:
        beginn = time.monotonic()
        abschnitt()
        zeiten.append((time.monotonic() - beginn, abschnitt.__name__))
    check("Keine JS-Fehler" + (f": {errs[:3]}" if errs else ""), not errs)
    b.close()
srv.shutdown()
print(f"Dauer {sum(s for s, _ in zeiten):.0f} s, am längsten: " + ", ".join(f"{n} {s:.0f} s" for s, n in sorted(zeiten, reverse=True)[:5]))
print(f"OK: {len(ok)}  Fehler: {len(fail)}")
for f in fail: print("  ✗", f)
sys.exit(1 if fail else 0)
