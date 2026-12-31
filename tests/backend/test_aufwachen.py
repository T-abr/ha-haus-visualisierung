"""Sanft aufwachen je Schlafzimmer: Weckzeit, Ablauf, Knöpfe (aufwachen.py, pytest tests/backend)."""
from datetime import datetime, timedelta

import pytest
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed
from test_push import _setup

from custom_components.haus_visualisierung.aufwachen import _room
from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.store import sanitize

TZ = "Europe/Berlin"
LICHT, ROLLO, BOX = "light.decke", "cover.fenster", "media_player.box"


def _ts(text):
    return datetime.fromisoformat(text).replace(tzinfo=dt_util.get_time_zone(TZ)).timestamp()


class Zimmer:
    """Schlafzimmer mit dimmbarer Lampe, Rollo, Garagentor und Lautsprecher, die auf Dienste reagieren."""

    def __init__(self, hass):
        self.hass, self.calls = hass, []
        self.area = ar.async_get(hass).async_create("Schlafzimmer").id
        reg = er.async_get(hass)
        for eid in (LICHT, ROLLO, "cover.tor", BOX):
            dom, obj = eid.split(".")
            reg.async_get_or_create(dom, "test", obj, suggested_object_id=obj)
            reg.async_update_entity(eid, area_id=self.area)
        self.licht("off")
        self.rollo(0)
        hass.states.async_set("cover.tor", "closed", {"device_class": "garage", "supported_features": 4, "current_position": 0})
        self.box("idle", 0.5)
        for dom, svc in (("light", "turn_on"), ("cover", "set_cover_position"), ("media_player", "volume_set"), ("media_player", "play_media"),
                         ("media_player", "media_play"), ("media_player", "media_pause")):
            hass.services.async_register(dom, svc, self.handle)

    def licht(self, state, pct=0):
        self.hass.states.async_set(LICHT, state, {"supported_color_modes": ["color_temp"], "min_color_temp_kelvin": 2300,
                                                  **({"brightness": round(pct * 2.55)} if state == "on" else {})})

    def rollo(self, pos):
        self.hass.states.async_set(ROLLO, "open" if pos else "closed", {"device_class": "shutter", "supported_features": 15, "current_position": pos})

    def box(self, state, vol=None):
        vol = self.hass.states.get(BOX).attributes["volume_level"] if vol is None else vol
        self.hass.states.async_set(BOX, state, {"supported_features": 1 | 4 | 16384, "volume_level": vol})

    async def handle(self, call):
        d = dict(call.data)
        self.calls.append((call.service, d))
        if call.service == "turn_on":
            self.licht("on", d["brightness_pct"])
        elif call.service == "set_cover_position":
            assert d["entity_id"] == ROLLO  # nie das Garagentor
            self.rollo(d["position"])
        elif call.service == "volume_set":
            self.box(self.hass.states.get(BOX).state, d["volume_level"])
        else:
            self.box("paused" if call.service == "media_pause" else "playing")

    def pct(self):
        st = self.hass.states.get(LICHT)
        return round(st.attributes.get("brightness", 0) / 2.55) if st.state == "on" else 0

    def pos(self):
        return self.hass.states.get(ROLLO).attributes["current_position"]

    def vol(self):
        return round(self.hass.states.get(BOX).attributes["volume_level"] * 100)


@pytest.fixture
async def zimmer(hass: HomeAssistant, freezer):
    await hass.config.async_set_time_zone(TZ)
    hass.config.latitude, hass.config.longitude = 52.5, 13.4
    freezer.move_to(datetime(2026, 6, 10, 5, 0, tzinfo=dt_util.get_time_zone(TZ)))  # Mittwoch, Sonne ist auf
    return Zimmer(hass)


async def _start(hass, z, **room):
    monitor = await _setup(hass)
    await _set(hass, z, monitor, **room)
    return monitor


async def _set(hass, z, monitor, **room):
    layout = {**monitor.layout, "wecken": {"rooms": {z.area: {"on": True, "fav": {"id": "http://radio", "n": "Radio"}, **room}}}}
    await monitor.store.async_save(layout)
    await _ruhe(hass)


async def _ruhe(hass):
    await hass.async_block_till_done(wait_background_tasks=True)


async def _bis(hass, freezer, text):
    ziel = _ts(text)
    while dt_util.utcnow().timestamp() < ziel:
        freezer.tick(timedelta(seconds=30))
        async_fire_time_changed(hass)
        await _ruhe(hass)


def test_sanitize() -> None:
    r = sanitize({"wecken": {"rooms": {"sz": {"on": True, "week": [{"on": False, "time": "25:00"}], "lead": 999, "vol_from": 30, "vol_to": 10,
                  "cal": "light.x", "off": ["light.a", "switch.b", 3], "fav": {"id": " x ", "q": "ma"}}, "leer": 5}}})["wecken"]["rooms"]
    assert list(r) == ["sz"]
    r = r["sz"]
    assert r["week"][0] == {"on": False, "time": "06:30"} and len(r["week"]) == 7 and r["week"][5]["on"] is False
    assert (r["lead"], r["vol_to"], r["cal"], r["off"]) == (240, 30, "", ["light.a"]) and r["fav"]["id"] == "x" and r["fav"]["q"] == "ma"
    assert _room({})["on"] is False


async def test_ablauf(hass: HomeAssistant, zimmer, freezer) -> None:
    monitor = await _start(hass, zimmer)
    w, z = monitor.wecken, zimmer
    assert w.snapshot()[z.area]["next"] == {"at": _ts("2026-06-10T06:30"), "src": "plan"}
    await _bis(hass, freezer, "2026-06-10T05:59")
    assert not z.calls
    await _bis(hass, freezer, "2026-06-10T06:01")
    assert 1 <= z.pct() <= 4 and z.calls[0][1]["color_temp_kelvin"] == 2300  # nicht wärmer, als die Lampe kann
    assert w.snapshot()[z.area]["run"] == {"at": _ts("2026-06-10T06:30"), "snooze": False}
    await _bis(hass, freezer, "2026-06-10T06:14")
    assert 25 <= z.pct() <= 32 and z.pos() == 0
    await _bis(hass, freezer, "2026-06-10T06:25")
    assert z.pos() == 75 or z.pos() == 50
    assert not [c for c in z.calls if c[0] == "play_media"]
    await _bis(hass, freezer, "2026-06-10T06:30:30")
    assert z.pct() == 60 and z.pos() == 100 and z.vol() in (5, 6, 7)
    assert [c[1]["media_content_id"] for c in z.calls if c[0] == "play_media"] == ["http://radio"]
    await _bis(hass, freezer, "2026-06-10T06:36")
    assert z.vol() == 20
    mode = monitor.house.mode
    await _bis(hass, freezer, "2026-06-10T07:02")
    snap = w.snapshot()[z.area]
    assert snap["run"] is None and snap["next"]["at"] == _ts("2026-06-11T06:30")
    assert hass.states.get(BOX).state == "playing" and monitor.house.mode == mode == "zuhause"


async def test_knoepfe(hass: HomeAssistant, zimmer, freezer, hass_ws_client) -> None:
    monitor = await _start(hass, zimmer)
    z = zimmer

    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": f"{DOMAIN}/wecken", "area": z.area, "action": "snooze"})
    assert (await ws.receive_json())["result"]["ok"] is False
    await ws.close()

    async def send(action):
        res = monitor.wecken.command(z.area, action)
        await _ruhe(hass)
        return res
    await _bis(hass, freezer, "2026-06-10T06:32")
    assert await send("snooze") == {"ok": True}
    assert hass.states.get(BOX).state == "paused" and z.pct() == 60
    assert monitor.wecken.snapshot()[z.area]["run"]["snooze"] is True
    await _bis(hass, freezer, "2026-06-10T06:41")
    assert hass.states.get(BOX).state == "paused"
    await _bis(hass, freezer, "2026-06-10T06:43")
    assert hass.states.get(BOX).state == "playing" and z.calls[-1][0] in ("media_play", "volume_set")
    assert await send("awake") == {"ok": True}
    assert hass.states.get(BOX).state == "paused" and z.pct() == 60 and monitor.wecken.runs == {}
    n = len(z.calls)
    await _bis(hass, freezer, "2026-06-10T06:50")
    assert len(z.calls) == n


async def test_licht_aus_beendet(hass: HomeAssistant, zimmer, freezer) -> None:
    monitor = await _start(hass, zimmer)
    await _bis(hass, freezer, "2026-06-10T06:20")
    zimmer.licht("off")
    await _ruhe(hass)
    n = len(zimmer.calls)
    assert monitor.wecken.runs == {} and monitor.wecken.covers == {}
    await _bis(hass, freezer, "2026-06-10T06:40")
    assert len(zimmer.calls) == n


async def test_rollos_ab_sonnenaufgang(hass: HomeAssistant, zimmer, freezer) -> None:
    freezer.move_to(datetime(2026, 12, 16, 6, 0, tzinfo=dt_util.get_time_zone(TZ)))  # Sonne ab etwa 8:10
    monitor = await _start(hass, zimmer)
    await _bis(hass, freezer, "2026-12-16T06:45")
    assert zimmer.pct() == 60 and zimmer.pos() == 0
    monitor.wecken.command(zimmer.area, "awake")
    await _bis(hass, freezer, "2026-12-16T08:00")
    assert zimmer.pos() == 0
    await _bis(hass, freezer, "2026-12-16T08:35")
    assert zimmer.pos() == 100 and monitor.wecken.covers == {}


async def test_abwesend_und_einmalig(hass: HomeAssistant, zimmer, freezer) -> None:
    monitor = await _start(hass, zimmer)
    w, a = monitor.wecken, zimmer.area
    monitor.house.set_mode("urlaub")
    await _bis(hass, freezer, "2026-06-10T06:40")
    assert not zimmer.calls and w.snapshot()[a]["away"] == "urlaub"
    monitor.house.set_mode("zuhause")
    # auslassen: auch zwei Tage nacheinander, dann zurücknehmen
    w.command(a, "skip")
    w.command(a, "skip")
    assert w.snapshot()[a]["next"]["at"] == _ts("2026-06-15T06:30") and len(w.snapshot()[a]["skip"]) == 2
    w.command(a, "reset")
    assert w.snapshot()[a]["next"]["at"] == _ts("2026-06-11T06:30")
    # einmalig später ersetzt den Plan dieses Tages, anderer Tag kommt dazu
    assert w.command(a, "set", "2026-06-10T05:00:00")["ok"] is False
    w.command(a, "set", "2026-06-11T08:00:00")
    assert w.snapshot()[a]["next"] == {"at": _ts("2026-06-11T08:00"), "src": "einmal"}
    w.command(a, "set", "2026-06-13T09:00:00")
    assert w.snapshot()[a]["next"]["at"] == _ts("2026-06-11T06:30")
    w.command(a, "set", "2026-06-10T07:30:00")
    await _bis(hass, freezer, "2026-06-10T07:31")
    assert w.runs and w.once == {}
    # jemand geht: Wecken endet, Musik aus
    monitor.house.set_mode("abwesend")
    await _bis(hass, freezer, "2026-06-10T07:33")
    assert w.runs == {} and hass.states.get(BOX).state == "paused"


async def test_kalender_und_feiertag(hass: HomeAssistant, zimmer, freezer) -> None:
    events = [{"start": "2026-06-11", "end": "2026-06-12", "summary": "Ganztägig"},
              {"start": "2026-06-11T06:45:00+02:00", "end": "2026-06-11T07:00:00+02:00", "summary": "Zug"},
              {"start": "2026-06-12T11:00:00+02:00", "end": "2026-06-12T12:00:00+02:00", "summary": "Spät"},
              {"start": "2026-06-13T06:00:00+02:00", "end": "2026-06-13T07:00:00+02:00", "summary": "Samstag ohne Weckzeit"}]

    async def get(call):
        return {"calendar.tobias": {"events": events}}

    async def check(call):
        return {call.data["entity_id"]: {"workday": str(call.data["check_date"]) != "2026-06-12"}}
    hass.services.async_register("calendar", "get_events", get, supports_response=SupportsResponse.ONLY)
    hass.services.async_register("workday", "check_date", check, supports_response=SupportsResponse.ONLY)
    entry = MockConfigEntry(domain="workday", options={"workdays": ["mon", "tue", "wed", "thu", "fri"]})
    entry.add_to_hass(hass)
    er.async_get(hass).async_get_or_create("binary_sensor", "workday", "w", config_entry=entry)
    freezer.move_to(datetime(2026, 6, 10, 12, 0, tzinfo=dt_util.get_time_zone(TZ)))
    monitor = await _start(hass, zimmer, cal="calendar.tobias")
    w, a = monitor.wecken, zimmer.area
    assert w.snapshot()[a]["next"] == {"at": _ts("2026-06-11T05:45"), "src": "kalender", "title": "Zug"}
    w.command(a, "skip")
    assert w.snapshot()[a]["next"]["at"] == _ts("2026-06-15T06:30")  # Freitag frei, Wochenende ohne Weckzeit
    await _set(hass, zimmer, monitor, cal="calendar.tobias", holiday=False)
    assert w.snapshot()[a]["next"] == {"at": _ts("2026-06-12T06:30"), "src": "plan"}  # später Termin weckt nicht später


async def test_neustart(hass: HomeAssistant, zimmer, freezer) -> None:
    monitor = await _start(hass, zimmer)
    await _bis(hass, freezer, "2026-06-10T06:20")
    await hass.config_entries.async_reload(hass.config_entries.async_entries(DOMAIN)[0].entry_id)
    await _ruhe(hass)
    w = hass.data[DOMAIN]["monitor"].wecken
    assert w is not monitor.wecken
    assert w.runs[zimmer.area]["at"] == _ts("2026-06-10T06:30")


async def test_kalender_weg_keine_schleife(hass: HomeAssistant, zimmer, freezer, caplog) -> None:
    """Zwei gelöschte Kalender: höchstens einmal je Minute erneut lesen, nicht pausenlos."""
    gelesen = []

    async def get(call):
        gelesen.append(call.data["entity_id"])
        if len(gelesen) > 20:
            return {}  # Notbremse für den Test
        raise HomeAssistantError("Kalender fehlt")

    hass.services.async_register("calendar", "get_events", get, supports_response=SupportsResponse.ONLY)
    monitor = await _setup(hass)
    raum = {"on": True, "holiday": False}
    await monitor.store.async_save({**monitor.layout, "wecken": {"rooms": {zimmer.area: {**raum, "cal": "calendar.a"}, "gast": {**raum, "cal": "calendar.b"}}}})
    await _ruhe(hass)
    assert gelesen == ["calendar.a", "calendar.b"]
    await _bis(hass, freezer, "2026-06-10T05:02")
    assert len(gelesen) == 6  # nach einer und nach zwei Minuten noch einmal
    assert len([r for r in caplog.records if r.levelname == "WARNING" and "nicht lesbar" in r.getMessage()]) == 2  # je Kalender nur einmal warnen
