"""Automationen aus Gewohnheiten: Erkennung (reine Rechnung), wer geschaltet hat, Vorschlag, Antworten (pytest tests/backend)."""
from datetime import timedelta
from types import SimpleNamespace

from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from test_push import _setup

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.gewohnheiten import HAND, finde

IMMER = (1 << 24) - 1


def _tage(n: int = 10, bits: int = IMMER) -> dict:
    return dict.fromkeys(range(n), bits)


def test_finde_uhrzeit() -> None:
    """8 von 10 Tagen innerhalb von 20 Minuten; 7 Tage oder zu weit auseinander reichen nicht."""
    evs = {t: [(1350 + t % 5 * 4, "off")] for t in range(8)}
    g, = finde(evs, _tage(), {}, "off")
    assert g["trig"] == "time" and g["treffer"] == 8 and g["von"] == 10 and abs(g["uhr"] - 1358) <= 4
    assert finde({t: evs[t] for t in range(7)}, _tage(), {}, "off") == []
    assert finde({t: [(1300 + t * 6, "off")] for t in range(10)}, _tage(), {}, "off") == []
    # Nur die letzten zehn passenden Tage: früher einmal regelmäßig zählt nicht
    assert finde(evs, _tage(20), {}, "off") == []


def test_finde_abwesend_kurz_und_oft() -> None:
    """Tage ohne jemanden zu Hause fehlen in der Rechnung; kurz an und ständiges Schalten ist keine Gewohnheit."""
    evs = {t: [(1350, "on")] for t in range(8)}
    da = {**_tage(8), **dict.fromkeys(range(8, 20), 1 << 7)}  # danach abends niemand da
    assert finde(evs, da, {}, "on")[0]["von"] == 8
    assert finde({t: [(1350, "on"), (1353, "off")] for t in range(10)}, _tage(), {}, "on") == []
    assert finde({t: [(m, "on") for m in range(400, 1400, 50)] for t in range(10)}, _tage(), {}, "on") == []


def test_finde_sonne() -> None:
    """Wandert die Zeit mit dem Sonnenuntergang, wird der Abstand zur Sonne vorgeschlagen."""
    sonne = {t: (400.0, 1000.0 + t * 4) for t in range(10)}
    g, = finde({t: [(1020 + t * 4 + t % 2, "closed")] for t in range(10)}, _tage(), sonne, "closed")
    assert g["trig"] == "sun" and g["sun"] == "sunset" and 20 <= g["wert"] <= 21 and g["treffer"] == 10
    fest, = finde({t: [(1020, "closed")] for t in range(10)}, _tage(), sonne, "closed")
    assert fest["trig"] == "time"


def _heute(g) -> dict:
    return g.data["tage"].get(dt_util.now().date().isoformat(), {"ev": {}})["ev"]


async def test_wer_hat_geschaltet(hass: HomeAssistant, hass_admin_user) -> None:
    g = (await _setup(hass)).gewohnheiten
    for e in ("light.a", "switch.garagentor", "light.gruppe"):
        hass.states.async_set(e, "off", {"entity_id": ["light.a"]} if e == "light.gruppe" else {})
    await hass.async_block_till_done()

    def schalte(eid, s, ctx):
        hass.states.async_set(eid, s, hass.states.get(eid).attributes, context=ctx)
        return len(_heute(g).get(eid, []))

    # Benutzer in Visu oder App, Wandschalter
    assert schalte("light.a", "on", Context(user_id=hass_admin_user.id)) == 1
    assert schalte("light.a", "off", Context()) == 2
    # Tor und Gruppe nie
    assert schalte("switch.garagentor", "on", Context()) == 0 and schalte("light.gruppe", "on", Context()) == 0

    async def dienst(call):
        hass.states.async_set("light.a", call.data["s"], context=call.context)
    hass.services.async_register("light", "test", dienst)
    # Dienstaufruf ohne Benutzer (Visu, Automation nach Uhrzeit): zählt nicht, auch nicht die Nachmeldung des Geräts
    await hass.services.async_call("light", "test", {"entity_id": "light.a", "s": "on"}, blocking=True)
    assert len(_heute(g)["light.a"]) == 2 and schalte("light.a", "off", Context()) == 2
    # Skript mit Benutzer zählt nicht
    c = Context(user_id=hass_admin_user.id)
    hass.bus.async_fire("script_started", {}, context=c)
    assert schalte("light.a", "on", c) == 2
    # Am Wanddisplay getippt zählt
    marke = HAND.set(True)
    await hass.services.async_call("light", "test", {"s": "off"}, blocking=True)
    HAND.reset(marke)
    assert len(_heute(g)["light.a"]) == 3
    # Ausgeschaltet: nichts mehr merken
    g.monitor = SimpleNamespace(layout={"gewohnheiten": {"enabled": False}})
    assert schalte("light.a", "on", Context()) == 3 and g.status()["items"] == []


async def test_rollofahrt(hass: HomeAssistant, monkeypatch) -> None:
    """Je Fahrt ein Eintrag mit der Endposition."""
    g = (await _setup(hass)).gewohnheiten
    uhr = [1000.0]
    monkeypatch.setattr("custom_components.haus_visualisierung.gewohnheiten.time", SimpleNamespace(monotonic=lambda: uhr[0]))
    hass.states.async_set("cover.r", "open", {"current_position": 100})
    await hass.async_block_till_done()
    for s, p in (("closing", 100), ("closing", 60), ("open", 30)):
        hass.states.async_set("cover.r", s, {"current_position": p})
        uhr[0] += 10
    g._fahrten()
    assert "cover.r" not in _heute(g)
    uhr[0] += 100
    g._fahrten()
    assert [x[1:] for x in _heute(g)["cover.r"]] == [["open", 30]]


def _fuellen(g, eids, minute, ziel, tage=34, nur=lambda d: True, pos=None) -> None:
    heute = dt_util.now().date()
    for n in range(1, tage + 1):
        d = heute - timedelta(days=n)
        t = g.data["tage"].setdefault(d.isoformat(), {"da": IMMER, "ev": {}})
        if nur(d):
            for e in eids:
                t["ev"][e] = [[minute, ziel, pos]]


async def test_vorschlag_und_antworten(hass: HomeAssistant, hass_ws_client) -> None:
    g = (await _setup(hass)).gewohnheiten
    hass.states.async_set("person.a", "home")
    for e, n in (("light.flur", "Flur"), ("cover.a", "Rollo A"), ("cover.b", "Rollo B")):
        hass.states.async_set(e, "off" if e[0] == "l" else "open", {"friendly_name": n})
    _fuellen(g, ["light.flur"], 1351, "off", nur=lambda d: d.weekday() < 5)
    _fuellen(g, ["cover.a", "cover.b"], 1262, "open", pos=32)
    g.auswerten()
    client = await hass_ws_client(hass)

    async def ws(i, **kw):
        await client.send_json({"id": i, "type": f"{DOMAIN}/gewohnheiten", **kw})
        return await client.receive_json()

    r = (await ws(1))["result"]
    assert r["enabled"] and r["weg"] == 0 and len(r["items"]) == 2
    rollos, licht = r["items"]
    assert rollos["name"] == "2 Rollos auf 30 % um 21:00 (täglich)" and rollos["treffer"] == rollos["von"] == 20
    assert rollos["config"]["action"] == [{"service": "cover.set_cover_position", "target": {"entity_id": ["cover.a", "cover.b"]}, "data": {"position": 30}}]
    assert rollos["config"]["condition"] == [{"condition": "numeric_state", "entity_id": "zone.home", "above": 0}]
    assert licht["name"] == "Flur aus um 22:30 (Werktage)"
    assert licht["config"]["trigger"] == [{"platform": "time", "at": "22:30:00"}]
    assert licht["config"]["condition"][0] == {"condition": "time", "weekday": ["mon", "tue", "wed", "thu", "fri"]}
    assert licht["config"]["action"] == [{"service": "light.turn_off", "target": {"entity_id": ["light.flur"]}}]
    # Erledigt: bleibt auch nach der nächsten Auswertung weg, das Wochenende darf noch kommen
    assert [x["key"] for x in (await ws(2, erledigt=licht["key"]))["result"]["items"]] == [rollos["key"]]
    _fuellen(g, ["light.flur"], 1356, "off")
    g.auswerten()
    assert [v["tage"] for v in g.vorschlaege if v["was"] == "Flur"] == ["wochenende"]
    assert (await ws(3, erledigt="gibtsnicht"))["error"]["code"] == "not_found"
    assert len((await ws(4, zuruecksetzen=True))["result"]["items"]) == 2


async def test_vorschlag_config_gueltig(hass: HomeAssistant) -> None:
    """Home Assistant nimmt die Konfiguration an; danach gibt es für dieselbe Zeit keinen Vorschlag mehr."""
    from homeassistant.setup import async_setup_component
    g = (await _setup(hass)).gewohnheiten
    hass.states.async_set("light.flur", "off", {"friendly_name": "Flur"})
    hass.states.async_set("person.a", "home")
    _fuellen(g, ["light.flur"], 1351, "off", nur=lambda d: d.weekday() < 5)
    g.auswerten()
    cfg = g.vorschlaege[0]["config"]
    assert await async_setup_component(hass, "automation", {"automation": [{"id": "1", **cfg}]})
    await hass.async_block_till_done()
    assert hass.states.get("automation.flur_aus_um_22_30_werktage").state == "on"
    g.auswerten()
    assert g.vorschlaege == []
    # nur an Werktagen automatisiert: das Wochenende wird trotzdem vorgeschlagen
    _fuellen(g, ["light.flur"], 1351, "off")
    g.auswerten()
    assert [v["tage"] for v in g.vorschlaege] == ["wochenende"]


async def test_nur_admin_und_tageswechsel(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token) -> None:
    g = (await _setup(hass)).gewohnheiten
    ro = await hass_ws_client(hass, hass_read_only_access_token)
    await ro.send_json({"id": 1, "type": f"{DOMAIN}/gewohnheiten"})
    assert (await ro.receive_json())["error"]["code"] == "unauthorized"
    heute = dt_util.now().date()
    g.data["tage"] = {(heute - timedelta(days=n)).isoformat(): {"da": 1, "ev": {}} for n in (36, 35, 1)}
    hass.states.async_set("person.a", "not_home")
    g._tick(dt_util.utcnow())
    assert len(g.data["tage"]) == 2
    hass.states.async_set("person.a", "home")
    g._tick(dt_util.utcnow())
    assert g.data["tage"][heute.isoformat()]["da"]
    # Einstellungs-Schalter eines Geräts nicht beobachten
    from homeassistant.const import EntityCategory
    e = er.async_get(hass).async_get_or_create("switch", "test", "led", entity_category=EntityCategory.CONFIG)
    hass.states.async_set(e.entity_id, "off")
    assert not g._erlaubt(hass.states.get(e.entity_id))
