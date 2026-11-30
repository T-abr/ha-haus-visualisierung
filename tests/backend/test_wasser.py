"""Warnregel „Dauerfluss nachts“ und Einstellungen Wasser & Gas (pytest tests/backend)."""
from datetime import datetime, timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from test_push import _ent, _setup, _tick

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.store import sanitize
from custom_components.haus_visualisierung.wasser import window_start

METER = {"device_class": "water", "unit_of_measurement": "m³", "state_class": "total_increasing", "friendly_name": "Wasserzähler"}
FLOW = {"device_class": "volume_flow_rate", "unit_of_measurement": "L/min", "friendly_name": "Durchfluss"}
TZ = dt_util.get_time_zone("Europe/Berlin")


def test_nachtfenster() -> None:
    d = lambda h, m=0: datetime(2026, 11, 30, h, m, tzinfo=TZ)
    assert window_start(d(1), "00:00", "05:00") == d(0)
    assert window_start(d(5), "00:00", "05:00") is None
    assert window_start(d(14), "00:00", "05:00") is None
    # über Mitternacht: vor Mitternacht heute, danach gestern begonnen
    assert window_start(d(23, 30), "23:00", "05:00") == d(23)
    assert window_start(d(2), "23:00", "05:00") == d(23) - timedelta(days=1)
    assert window_start(d(12), "23:00", "05:00") is None
    assert window_start(d(3), "04:00", "04:00") is None


def test_einstellungen_bereinigt() -> None:
    out = sanitize({"water": {"meter": "sensor.wz", "gas": "light.x", "valve": "valve.haupt", "price_m3": 99, "gas_ct": "x", "foo": 1},
                    "alerts": {"flow_from": "23:30", "flow_to": "kaputt", "flow_min": 2, "builtin": {"water_flow": False},
                               "sensors": {"water_flow": {"add": ["sensor.durchfluss"]}}}})
    w = out["water"]
    assert w["meter"] == "sensor.wz" and w["gas"] == "" and w["valve"] == "valve.haupt"
    assert w["price_m3"] == 50 and w["gas_ct"] == 11 and w["gas_kwh_m3"] == 10.3 and "foo" not in w
    a = out["alerts"]
    assert a["flow_from"] == "23:30" and a["flow_to"] == "05:00" and a["flow_min"] == 5
    assert a["builtin"]["water_flow"] is False and a["sensors"]["water_flow"] == {"off": [], "add": ["sensor.durchfluss"]}


async def _flow(hass, eid, start, steps, every=4):
    """Zählerstand alle `every` Minuten um 10 l erhöhen."""
    v = start
    for _ in range(steps):
        hass.freezer.tick(timedelta(minutes=every))
        v = round(v + 0.01, 3)
        hass.states.async_set(eid, str(v), METER)
        await _tick(hass)
    return v


async def test_dauerfluss_nachts(hass: HomeAssistant, freezer) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(datetime(2026, 11, 30, 4, 20, tzinfo=TZ))
    hass.freezer = freezer
    reg = er.async_get(hass)
    wz = _ent(hass, reg, None, "sensor", "wasserzaehler", "812.000", METER)
    monitor = await _setup(hass)
    await _tick(hass)
    assert monitor.sensors("water_flow") == [wz]
    key = f"water_flow:{wz}"
    v = await _flow(hass, wz, 812.0, 7)          # erster Anstieg 4:24, jetzt 4:48: 24 Minuten
    assert key not in monitor._active
    v = await _flow(hass, wz, v, 2)               # 4:56: 32 Minuten am Stück
    a = monitor._active.get(key)
    assert a and a.level == "warn" and a.title == "Dauerfluss · Wasserzähler" and a.to == "energie" and a.fmt == "since" and a.ts > 0
    v = await _flow(hass, wz, v, 4)               # 5:12: Fenster vorbei, Wasser läuft weiter → bleibt
    assert key in monitor._active
    # geht, wenn der Zähler länger als 5 Minuten steht
    freezer.tick(timedelta(minutes=6))
    await _tick(hass, 31)
    await _tick(hass)
    assert key not in monitor._active


async def test_tagsueber_und_pausen(hass: HomeAssistant, freezer) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(datetime(2026, 11, 30, 14, 0, tzinfo=TZ))
    hass.freezer = freezer
    reg = er.async_get(hass)
    wz = _ent(hass, reg, None, "sensor", "wasserzaehler", "100.000", METER)
    monitor = await _setup(hass)
    await _tick(hass)
    await _flow(hass, wz, 100.0, 15)               # eine Stunde am Tag: keine Meldung
    assert not [k for k in monitor._active if k.startswith("water_flow:")]
    # nachts mit Pausen über 5 Minuten (Toilettenspülung, Händewaschen): keine Meldung
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(datetime(2026, 12, 1, 1, 0, tzinfo=TZ))
    v = 101.0
    for _ in range(8):
        v = await _flow(hass, wz, v, 1, every=7)
    assert not [k for k in monitor._active if k.startswith("water_flow:")]


async def test_durchflusssensor_ergaenzt(hass: HomeAssistant, freezer) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(datetime(2026, 11, 30, 2, 0, tzinfo=TZ))
    reg = er.async_get(hass)
    df = _ent(hass, reg, None, "sensor", "durchfluss", "0", FLOW)
    monitor = await _setup(hass)
    # wie „Sensor ergänzen“ in den Einstellungen (websocket save → store.async_patch)
    await hass.data[DOMAIN]["store"].async_patch([{"path": ["alerts", "sensors", "water_flow"], "value": {"off": [], "add": [df]}}])
    await _tick(hass)
    assert monitor.sensors("water_flow") == [df] and df in monitor._watch
    hass.states.async_set(df, "1.5", FLOW)
    await _tick(hass)
    freezer.tick(timedelta(minutes=31))
    await _tick(hass, 31)
    await _tick(hass)
    assert f"water_flow:{df}" in monitor._active
    hass.states.async_set(df, "0", FLOW)
    await _tick(hass)
    assert f"water_flow:{df}" not in monitor._active
