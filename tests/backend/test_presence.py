"""Anwesenheits-Simulation: Planen nach Verlauf, Schalten, Start und Ende (pytest tests/backend)."""
import copy
import random
from datetime import date, datetime, timedelta

from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service
from test_push import _setup, _tick

from custom_components.haus_visualisierung.presence import build_plan, day_events, fold_moves, home_seconds, pick_day
from custom_components.haus_visualisierung.store import sanitize

DOMAIN = "haus_visualisierung"


def _st(eid, state, at, **attrs):
    return State(eid, state, attrs, last_changed=dt_util.as_utc(at), last_updated=dt_util.as_utc(at))


def _at(day: date, h: int, m: int = 0) -> datetime:
    return dt_util.start_of_local_day(day) + timedelta(hours=h, minutes=m)


def test_sanitize_presence_sim() -> None:
    out = sanitize({"presence_sim": {"enabled": True, "modes": ["abwesend", "quatsch"], "switch": "light.x",
                                     "entities": ["light.a", "light.a", "sensor.t", "cover.r", "bad id"], "weeks": 9, "jitter": -3}})
    ps = out["presence_sim"]
    assert ps["enabled"] and ps["modes"] == ["abwesend"] and ps["switch"] == ""
    assert ps["entities"] == ["light.a", "cover.r"] and ps["weeks"] == 4 and ps["jitter"] == 0
    assert sanitize({})["presence_sim"] == {"enabled": False, "modes": ["urlaub"], "switch": "", "entities": [], "weeks": 2, "jitter": 15,
                                             "only_dark": True, "behind_covers": True, "visible": [], "safe": True, "away_h": 2,
                                             "cleanup": True, "tv_light": "", "tv_from": "20:00", "tv_to": "22:30"}
    ps = sanitize({"presence_sim": {"visible": ["flur", "flur", 3], "away_h": 99, "tv_light": "switch.tv", "tv_from": "19:5", "safe": False}})["presence_sim"]
    assert ps["visible"] == ["flur"] and ps["away_h"] == 48 and ps["tv_light"] == "" and ps["tv_from"] == "19:05" and ps["safe"] is False


def test_day_events_and_plan() -> None:
    src, today = date(2026, 11, 16), date(2026, 11, 23)
    hist = {"light.flur": [
        _st("light.flur", "off", _at(src, 0) - timedelta(hours=2)),
        _st("light.flur", "on", _at(src, 18, 30), brightness=120),
        _st("light.flur", "on", _at(src, 18, 31), brightness=120),  # doppelt → weg
        _st("light.flur", "unavailable", _at(src, 20)),             # nicht verwertbar → weg
        _st("light.flur", "off", _at(src, 22, 45)),
        _st("light.flur", "on", _at(src + timedelta(days=1), 7)),  # anderer Tag
    ], "cover.wohn": [
        _st("cover.wohn", "closed", _at(src, 0) - timedelta(hours=1), current_position=0),
        _st("cover.wohn", "open", _at(src, 7, 15), current_position=100),
    ]}
    evs = day_events(hist["light.flur"], src)
    assert [(e[1], e[2]) for e in evs] == [("off", None), ("on", 120), ("off", None)]
    assert evs[1][0] == 18.5 * 3600
    # Jetzt 12 Uhr: Rollo-Öffnen liegt schon zurück → Sollzustand, Licht an/aus kommt noch
    now = _at(today, 12)
    tag = {e: day_events(s, src) for e, s in hist.items()}
    plan, initial = build_plan(tag, today, now, 20, random.Random(1))
    assert [(p["entity"], p["target"]) for p in plan] == [("light.flur", "on"), ("light.flur", "off")]
    assert initial["cover.wohn"]["target"] == "open" and initial["cover.wohn"]["value"] == 100
    assert initial["light.flur"]["target"] == "off"
    for p, (h, m) in zip(plan, ((18, 30), (22, 45))):
        assert abs(p["ts"] - _at(today, h, m).timestamp()) <= 20 * 60
    # Ohne Versatz exakt die Zeiten der Vorlage
    plan0, _ = build_plan(tag, today, now, 0, random.Random(1))
    assert plan0[0]["ts"] == _at(today, 18, 30).timestamp()


def _pos(eid, state, changed, updated, pos):
    return State(eid, state, {"current_position": pos}, last_changed=dt_util.as_utc(changed), last_updated=dt_util.as_utc(updated))


def test_cover_move_counts_once() -> None:
    """Zwischenpositionen einer Fahrt sind keine eigenen Schaltvorgänge (Meldung mit und ohne opening/closing)."""
    d = date(2026, 11, 16)
    s = lambda h, m, sec: _at(d, h, m) + timedelta(seconds=sec)  # noqa: E731
    hist = [
        _pos("cover.a", "closed", _at(d, 0) - timedelta(hours=2), _at(d, 0) - timedelta(hours=2), 0),
        # Morgens: „opening“ zuerst mit alter Position, dann Schritte, dann offen
        _pos("cover.a", "opening", s(7, 0, 0), s(7, 0, 0), 0), _pos("cover.a", "opening", s(7, 0, 0), s(7, 0, 20), 30),
        _pos("cover.a", "opening", s(7, 0, 0), s(7, 0, 40), 60), _pos("cover.a", "open", s(7, 1, 0), s(7, 1, 0), 100),
        # Mittags auf 50 %: Zustand bleibt „open“, nur last_updated läuft weiter
        _pos("cover.a", "open", s(7, 1, 0), s(12, 0, 0), 80), _pos("cover.a", "open", s(7, 1, 0), s(12, 0, 15), 50),
        _pos("cover.a", "open", s(7, 1, 0), s(14, 0, 0), 51),  # Ungenauigkeit
        # Abends: Start und Ende gemeldet, dazwischen zwei Minuten nichts
        _pos("cover.a", "closing", s(17, 30, 0), s(17, 30, 0), 50), _pos("cover.a", "closed", s(17, 32, 0), s(17, 32, 0), 0),
    ]
    assert day_events(hist, d) == [(0.0, "closed", 0), (7 * 3600.0, "open", 100), (12 * 3600.0, "open", 50), (17.5 * 3600, "closed", 0)]
    # Nur der Fahrtbeginn bekannt: nicht auf die alte Position fahren
    assert day_events(hist[:2], d)[-1] == (7 * 3600.0, "open", None)
    # Licht, das beim Einschalten hochdimmt
    an = _at(d, 18)
    licht = [State("light.a", "on", {"brightness": b}, last_changed=dt_util.as_utc(an), last_updated=dt_util.as_utc(an + timedelta(seconds=i))) for i, b in enumerate((20, 90, 200))]
    assert day_events(licht, d) == [(18 * 3600.0, "on", 200)]
    assert fold_moves([[0, "closed", 0], [25200, "open", 0], [25200, "open", 30], [25260, "open", 100], [61200, "closed", 0]]) == [
        [0, "closed", 0], [25200, "open", 100], [61200, "closed", 0]]


async def test_old_store_is_cleaned(hass: HomeAssistant, hass_storage, freezer) -> None:
    """Vorlagetage aus 5.4.0: Schritte zusammenfassen und aus dem Verlauf neu lesen, solange es ihn gibt."""
    alt = {"cover.wohn": [[0, "closed", 0], [28800, "open", 0], [28800, "open", 40], [28800, "open", 100]], "light.wohn": [[0, "off", None], [64800, "on", 90]]}
    hass_storage[f"{DOMAIN}.simulation"] = {"version": 1, "key": f"{DOMAIN}.simulation", "data": {
        "tage": {"2026-11-16": alt, "2026-11-10": copy.deepcopy(alt)}, "sim": [], "an": [], "heute": {}}}

    def hist(src):
        v = _verlauf(src)
        v["cover.wohn"].insert(0, _st("cover.wohn", "closed", _at(src, 0) - timedelta(hours=3), current_position=0))
        return v

    monitor, _calls, _today = await _start(hass, freezer, 12, hist=hist)
    tage = monitor.sim.data["tage"]
    assert tage["2026-11-10"]["cover.wohn"] == [[0, "closed", 0], [28800, "open", 100]]  # nicht mehr im Verlauf
    assert tage["2026-11-16"]["cover.wohn"] == [[0, "closed", 0], [28800, "open", 100], [63000, "closed", 0]]  # neu gelesen
    assert tage["2026-11-16"]["light.wohn"] == alt["light.wohn"] and monitor.sim.data["stand"] == 2


def test_room_shifts_together() -> None:
    """Geräte eines Raums: gemeinsamer Versatz je Block, Reihenfolge bleibt."""
    today = date(2026, 11, 23)
    h = 3600
    tag = {"cover.a": [[0, "open", 100], [17 * h, "closed", 0]], "light.a": [[0, "off", None], [16.9 * h, "on", 90], [17.1 * h, "off", None], [22 * h, "on", 90]]}
    for seed in range(30):
        plan, initial = build_plan(tag, today, _at(today, 0, 1), 60, random.Random(seed), lambda e: "raum")
        assert [(p["entity"], p["target"]) for p in plan] == [("light.a", "on"), ("cover.a", "closed"), ("light.a", "off"), ("light.a", "on")]
        assert round(plan[1]["ts"] - plan[0]["ts"]) == 360 and round(plan[2]["ts"] - plan[1]["ts"]) == 360
        assert set(initial) == {"cover.a", "light.a"}


def test_home_seconds() -> None:
    d = date(2026, 11, 16)
    a = [_st("person.a", "home", _at(d, 0) - timedelta(days=1)), _st("person.a", "not_home", _at(d, 8)), _st("person.a", "home", _at(d, 20))]
    b = [_st("person.b", "home", _at(d, 7)), _st("person.b", "not_home", _at(d, 10))]
    assert home_seconds({"person.a": a, "person.b": b}, d) == 8 * 3600
    assert home_seconds({"person.a": [_st("person.a", "not_home", _at(d, 0))]}, d) == 0
    assert home_seconds({}, d) is None and home_seconds({"person.a": [_st("person.a", "unknown", _at(d, 1))]}, d) is None


def test_pick_day() -> None:
    today = date(2026, 11, 23)  # Montag
    rng = random.Random(3)
    days = {today - timedelta(days=i): (5 if i != 7 else 0) for i in range(1, 15)}
    assert pick_day(days, today, rng) == today - timedelta(days=14)  # Montag vor einer Woche ohne Schaltvorgänge
    days[today - timedelta(days=14)] = 0
    assert pick_day(days, today, rng).weekday() != today.weekday()
    assert pick_day({d: 0 for d in days}, today, rng) is None


async def _berlin(hass: HomeAssistant) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    hass.config.latitude, hass.config.longitude = 52.5, 13.4


async def _an(hass: HomeAssistant, **cfg) -> None:
    store = hass.data[DOMAIN]["store"]
    await store.async_save({**store.data, "presence_sim": {"enabled": True, "jitter": 0, **cfg}})
    await hass.async_block_till_done()


async def _bis(hass: HomeAssistant, freezer, at: datetime, schritt: int = 60) -> None:
    """Zeit in Minutenschritten vorstellen (Takt und geplante Schaltvorgänge laufen mit)."""
    while dt_util.now() < at:
        freezer.tick(schritt)
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()


def _haus(hass: HomeAssistant) -> dict[str, list]:
    """Wohnzimmer mit Licht, Rollo, Fenster; Flur mit Licht. Dienste ändern die Zustände wirklich."""
    raeume = ar.async_get(hass)
    reg = er.async_get(hass)
    ids = {n: raeume.async_create(n).id for n in ("Wohnzimmer", "Flur")}
    for eid, raum in (("light.wohn", "Wohnzimmer"), ("cover.wohn", "Wohnzimmer"), ("binary_sensor.fenster", "Wohnzimmer"), ("light.flur", "Flur"), ("light.tv", "Flur")):
        dom, oid = eid.split(".")
        reg.async_get_or_create(dom, "test", oid, suggested_object_id=oid)
        reg.async_update_entity(eid, area_id=ids[raum])
    for eid in ("light.wohn", "light.flur", "light.tv"):
        hass.states.async_set(eid, "off", {"supported_color_modes": ["brightness"]})
    hass.states.async_set("cover.wohn", "open", {"current_position": 100, "device_class": "shutter"})
    hass.states.async_set("binary_sensor.fenster", "off", {"device_class": "window", "friendly_name": "Fenster"})
    calls = []

    def dienst(name, zustand):
        async def _run(call):
            eid = call.data["entity_id"]
            calls.append((dt_util.now().strftime("%H:%M"), eid, name))
            st = hass.states.get(eid)
            pos = {"current_position": call.data["position"]} if "position" in call.data else {}
            hass.states.async_set(eid, zustand or ("open" if call.data["position"] else "closed"), {**st.attributes, **pos})
        return _run

    hass.services.async_register("light", "turn_on", dienst("on", "on"))
    hass.services.async_register("light", "turn_off", dienst("off", "off"))
    hass.services.async_register("cover", "set_cover_position", dienst("pos", None))
    return {"calls": calls, "ids": ids}


def _verlauf(src: date) -> dict[str, list]:
    """Winterabend: Licht Wohnzimmer 15–23, Flur 18–22 Uhr, Rollo zu um 17:30."""
    return {"light.wohn": [_st("light.wohn", "off", _at(src, 1)), _st("light.wohn", "on", _at(src, 15)), _st("light.wohn", "off", _at(src, 23))],
            "light.flur": [_st("light.flur", "off", _at(src, 1)), _st("light.flur", "on", _at(src, 18)), _st("light.flur", "off", _at(src, 22))],
            "cover.wohn": [_st("cover.wohn", "open", _at(src, 8), current_position=100), _st("cover.wohn", "closed", _at(src, 17, 30), current_position=0)]}


ALLE = ["light.wohn", "light.flur", "cover.wohn"]


async def _start(hass, freezer, h, m=0, hist=None, modus="urlaub", **cfg):
    await _berlin(hass)
    freezer.move_to(datetime(2026, 11, 23, h, m, tzinfo=dt_util.get_time_zone("Europe/Berlin")))
    haus = _haus(hass)
    monitor = await _setup(hass)
    today = dt_util.now().date()
    src = today - timedelta(days=7)

    async def fetch(ids, start, end):
        return (hist or _verlauf)(src)

    monitor.sim.async_fetch = fetch
    if "visible" in cfg:
        cfg["visible"] = [haus["ids"][n] for n in cfg["visible"]]
    await _an(hass, entities=cfg.pop("entities", ALLE), **cfg)
    monitor.house.set_mode(modus, "Test")
    await _tick(hass)
    return monitor, haus["calls"], today


async def test_light_waits_for_dark_and_goes_off_behind_covers(hass: HomeAssistant, freezer) -> None:
    monitor, calls, today = await _start(hass, freezer, 14, 30)
    sim = monitor.sim
    assert sim.active
    vor = {(n["entity"], n["action"]): n["skip"] for n in sim.status()["next"]}
    assert vor[("light.wohn", "an")] == "noch hell" and vor[("light.flur", "an")] == ""
    await _bis(hass, freezer, _at(today, 15, 5))
    assert not calls and sim.status()["waiting"][0]["why"] == "noch hell"
    await _bis(hass, freezer, _at(today, 17, 0))  # Sonnenuntergang Berlin 23.11. etwa 16:00
    assert [c[1:] for c in calls] == [("light.wohn", "on")] and "15:3" < calls[0][0] < "16:30"
    await _bis(hass, freezer, _at(today, 17, 45))
    assert [c[1:] for c in calls[1:]] == [("cover.wohn", "pos"), ("light.wohn", "off")] and "17:31" < calls[2][0] < "17:39"
    # Flur ohne Rollo läuft normal, Wohnzimmer-Licht wird um 23 Uhr nicht noch einmal geschaltet
    await _bis(hass, freezer, _at(today, 23, 30), 120)
    assert [c[1:] for c in calls[3:]] == [("light.flur", "on"), ("light.flur", "off")]


async def test_visible_room_keeps_light(hass: HomeAssistant, freezer) -> None:
    _m, calls, today = await _start(hass, freezer, 16, 45, visible=["Wohnzimmer"])
    assert calls[0][1:] == ("light.wohn", "on")
    await _bis(hass, freezer, _at(today, 17, 50))
    assert ("light.wohn", "off") not in [c[1:] for c in calls] and calls[-1][1] == "cover.wohn"


async def test_covers_wait_for_window_and_storm(hass: HomeAssistant, freezer) -> None:
    monitor, calls, today = await _start(hass, freezer, 17, 0, entities=["cover.wohn"])
    sim = monitor.sim
    hass.states.async_set("binary_sensor.fenster", "on", {"device_class": "window", "friendly_name": "Fenster"})
    await _bis(hass, freezer, _at(today, 17, 35))
    assert not calls and sim.status()["waiting"][0]["why"] == "Fenster offen"
    auf = {"entity": "cover.wohn", "target": "open", "value": 100, "ts": 0}
    assert sim._sperre(auf) == ""
    monitor.weather.info["wind"] = {"kmh": 80}
    assert sim._sperre(auf) == "Sturm"
    monitor.weather.info["wind"] = None
    hass.states.async_set("binary_sensor.fenster", "off", {"device_class": "window", "friendly_name": "Fenster"})
    await _bis(hass, freezer, _at(today, 17, 40))
    assert [c[1:] for c in calls] == [("cover.wohn", "pos")]


async def test_only_days_with_someone_home(hass: HomeAssistant, freezer) -> None:
    """Leere und simulierte Tage sind keine Vorlage; gute Tage bleiben, auch wenn der Recorder sie gelöscht hat."""
    hass.states.async_set("person.t", "not_home")

    def hist(src):
        weg = src + timedelta(days=2)
        return {"light.flur": [*_verlauf(src)["light.flur"], _st("light.flur", "on", _at(weg, 18)), _st("light.flur", "off", _at(weg, 19))],
                "person.t": [_st("person.t", "home", _at(src, 0)), _st("person.t", "not_home", _at(src + timedelta(days=1), 9))]}

    monitor, _calls, today = await _start(hass, freezer, 12, hist=hist, entities=["light.flur"])
    sim = monitor.sim
    src = today - timedelta(days=7)
    assert sorted(sim.data["tage"]) == [src.isoformat(), (src + timedelta(days=1)).isoformat()][:len(sim.data["tage"])]
    assert (src + timedelta(days=2)).isoformat() not in sim.data["tage"]
    assert sim.source == src and sim.data["sim"] == [today.isoformat()]

    async def leer(ids, start, end):
        return {}
    sim.async_fetch = leer
    await sim.async_replan()
    assert sim.source == src and sim.plan


async def test_away_starts_late_and_dark(hass: HomeAssistant, freezer) -> None:
    monitor, _calls, today = await _start(hass, freezer, 12, modus="abwesend", modes=["abwesend"], away_h=2)
    sim = monitor.sim
    await _bis(hass, freezer, _at(today, 14, 30), 120)
    assert not sim.active  # lange genug weg, aber noch hell
    await _bis(hass, freezer, _at(today, 16, 30), 60)
    assert sim.active and monitor.book.snapshot()["mode"]["sim"] is True
    monitor.house.set_mode("zuhause", "Test")
    await _tick(hass)
    assert not sim.active and monitor.book.snapshot()["mode"]["sim"] is False


async def test_cleanup_only_own_lights(hass: HomeAssistant, freezer) -> None:
    monitor, calls, _today = await _start(hass, freezer, 19)
    assert hass.states.get("light.flur").state == "on" and monitor.sim.data["an"] == ["light.flur"]
    hass.states.async_set("light.wohn", "on")  # von Hand
    monitor.house.set_mode("zuhause", "Test")
    await _tick(hass)
    await hass.async_block_till_done()
    assert hass.states.get("light.flur").state == "off" and hass.states.get("light.wohn").state == "on"
    assert monitor.sim.data["an"] == [] and ("light.wohn", "off") not in [c[1:] for c in calls]


async def test_tv_light(hass: HomeAssistant, freezer) -> None:
    monitor, calls, today = await _start(hass, freezer, 19, 30, entities=[], tv_light="light.tv")
    assert monitor.sim.active and not calls
    await _bis(hass, freezer, _at(today, 20, 30))
    assert len([c for c in calls if c[1:] == ("light.tv", "on")]) > 5
    await _bis(hass, freezer, _at(today, 23, 0))
    assert calls[-1][1:] == ("light.tv", "off") and hass.states.get("light.tv").state == "off"
    assert "22:1" < calls[-1][0] < "22:50"


async def test_preview_switches_nothing(hass: HomeAssistant, freezer) -> None:
    monitor, calls, _today = await _start(hass, freezer, 12, modus="zuhause")
    res = await monitor.sim.async_preview()
    assert res["preview"] and not res["active"] and not calls and not monitor.sim._timers
    assert [(n["entity"], n["action"], n["skip"]) for n in res["next"]] == [
        ("light.wohn", "an", "noch hell"), ("cover.wohn", "zu", ""), ("light.flur", "an", ""), ("light.flur", "aus", "")]


async def test_simulation_runs_in_vacation(hass: HomeAssistant, freezer) -> None:
    await _berlin(hass)
    freezer.move_to(datetime(2026, 11, 23, 17, 0, tzinfo=dt_util.get_time_zone("Europe/Berlin")))
    on = async_mock_service(hass, "light", "turn_on")
    off = async_mock_service(hass, "light", "turn_off")
    pos = async_mock_service(hass, "cover", "set_cover_position")
    hass.states.async_set("light.flur", "off", {"friendly_name": "Flur"})
    hass.states.async_set("cover.wohn", "open", {"friendly_name": "Wohn Rollo", "current_position": 100})
    hass.states.async_set("input_boolean.urlaub_sim", "off")
    monitor = await _setup(hass)
    sim = monitor.sim
    today = dt_util.now().date()
    src = today - timedelta(days=7)
    hist = {"light.flur": [_st("light.flur", "on", _at(src, 16)), _st("light.flur", "off", _at(src, 22))],
            "cover.wohn": [_st("cover.wohn", "open", _at(src, 8), current_position=100),
                           _st("cover.wohn", "closed", _at(src, 17, 30), current_position=0)]}
    asked = []

    async def fake_fetch(ids, start, end):
        asked.append((sorted(ids), start, end))
        return hist

    sim.async_fetch = fake_fetch
    store = hass.data[DOMAIN]["store"]
    lay = dict(store.data)
    lay["presence_sim"] = {"enabled": True, "entities": ["light.flur", "cover.wohn"], "jitter": 0, "switch": "input_boolean.urlaub_sim"}
    await store.async_save(lay)
    await _tick(hass)
    assert not sim.active and not asked  # Zuhause → läuft nicht

    monitor.house.set_mode("urlaub", "Test")
    await _tick(hass)
    assert sim.active and sim.source == src
    assert asked[-1][0] == ["cover.wohn", "light.flur"] and asked[-1][1] == dt_util.start_of_local_day(today - timedelta(days=14))
    # Licht war um 17 Uhr an → sofort an; Rollo schließt um 17:30, Licht aus um 22 Uhr
    assert len(on) == 1 and on[0].data["entity_id"] == "light.flur"
    assert [p["entity"] for p in sim.plan] == ["cover.wohn", "light.flur"]
    async_fire_time_changed(hass, _at(today, 17, 31))
    await hass.async_block_till_done()
    assert pos and pos[-1].data == {"entity_id": "cover.wohn", "position": 0}

    # Websocket-Status
    st = sim.status()
    assert st["active"] and st["source"] == src.isoformat() and st["planned"] == 1 and st["next"][0]["action"] == "aus"
    assert any("Wohn Rollo zu" in e["text"] for e in st["log"])

    # Rückkehr → Zuhause: Simulation endet, geplanter Schaltvorgang entfällt
    monitor.house.set_mode("zuhause", "Test")
    await _tick(hass)
    assert not sim.active and not sim.plan and sim.log[-1]["type"] == "stop"
    async_fire_time_changed(hass, _at(today, 22, 1))
    await hass.async_block_till_done()
    assert not off  # das Licht blieb im Test „off“ (Dienste nur nachgebildet), also nichts aufzuräumen

    # Schalter an → läuft auch im Modus Zuhause
    hass.states.async_set("input_boolean.urlaub_sim", "on")
    await _tick(hass)
    assert sim.active and "Schalter" in [e for e in sim.log if e["type"] == "start"][-1]["text"]
    hass.states.async_set("input_boolean.urlaub_sim", "off")
    await _tick(hass)
    assert not sim.active


async def test_ws_presence_sim(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass)
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": f"{DOMAIN}/presence_sim"})
    res = await ws.receive_json()
    assert res["success"] and res["result"]["active"] is False and res["result"]["next"] == []

