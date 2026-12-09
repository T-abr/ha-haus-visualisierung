"""Energie-Überwachung: Grundlast, PV-Ertrag gegen Prognose, Regeln und Einstellungen (pytest tests/backend)."""
import time
from datetime import datetime, timedelta

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from test_push import _setup, _tick

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.energiewacht import (
    base_check,
    base_nights,
    dash_sources,
    expected_until,
)
from custom_components.haus_visualisierung.store import sanitize

TZ = dt_util.get_time_zone("Europe/Berlin")
PV = {"device_class": "power", "unit_of_measurement": "W", "state_class": "measurement", "friendly_name": "PV-Leistung"}


def _nights(values: list[float], last: str = "2026-12-09") -> list[dict]:
    d = datetime.fromisoformat(last)
    return [{"d": (d - timedelta(days=len(values) - 1 - i)).date().isoformat(), "w": v} for i, v in enumerate(values)]


async def test_ruhigste_stunde_je_nacht(hass: HomeAssistant) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    dt_util.set_default_time_zone(TZ)
    t0 = datetime(2026, 12, 8, 0, 0, tzinfo=TZ).timestamp()
    hours = {t0 + h * 3600: w for h, w in enumerate([310, 250, 270, 520, 300, 900, 1200])}  # 0–6 Uhr
    hours[t0 - 3600] = 100  # 23 Uhr zählt nicht zur Nacht
    assert base_nights(hours) == [{"d": "2026-12-08", "w": 250}]
    # zu wenige Stunden (Lücke): Nacht fällt weg
    assert base_nights({t0: 200, t0 + 3600: 210}) == []


def test_grundlast_gestiegen() -> None:
    ref = [200.0] * 28
    hit = base_check(_nights([*ref, 260, 250, 255]), "2026-12-09", 20, 40)
    assert hit and round(hit["recent"]) == 255 and hit["ref"] == 200 and hit["pct"] in (27, 28)
    # zu wenig Abstand in Watt oder Prozent
    assert base_check(_nights([*ref, 230, 235, 230]), "2026-12-09", 10, 40) is None
    assert base_check(_nights([*ref, 260, 250, 255]), "2026-12-09", 30, 40) is None
    # zu wenige Vergleichsnächte, letzte Nacht zu alt
    assert base_check(_nights([200] * 5 + [300] * 3), "2026-12-09", 20, 40) is None
    assert base_check(_nights([*ref, 300, 300, 300], "2026-12-05"), "2026-12-09", 20, 40) is None


def test_prognose_bis_jetzt() -> None:
    h = 1_765_000_800.0  # volle Stunde
    wh = {h: 1000.0, h + 3600: 2000.0, h + 7200: 3000.0}
    assert expected_until(wh, h, h + 3600) == 1.0
    assert expected_until(wh, h, h + 5400) == 2.0  # angebrochene Stunde anteilig
    assert expected_until(wh, h + 3600, h + 10800) == 5.0


def test_energie_dashboard_quellen() -> None:
    D = dash_sources({"energy_sources": [
        {"type": "grid", "flow_from": [{"stat_energy_from": "sensor.bezug"}], "flow_to": [{"stat_energy_to": "sensor.einspeisung"}]},
        {"type": "grid", "stat_energy_from": "sensor.bezug2"},
        {"type": "solar", "stat_energy_from": "sensor.pv_ertrag", "stat_rate": "sensor.pv_leistung"},
        {"type": "battery", "stat_energy_from": "sensor.akku_aus", "stat_energy_to": "sensor.akku_ein"}],
        "device_consumption": [{"stat_consumption": "sensor.waschmaschine_energie", "name": "Waschmaschine"}]})
    assert D["imp"] == ["sensor.bezug", "sensor.bezug2"] and D["exp"] == ["sensor.einspeisung"]
    assert D["solar"] == ["sensor.pv_ertrag"] and D["solar_rate"] == ["sensor.pv_leistung"]
    assert D["bat_out"] == ["sensor.akku_aus"] and D["bat_in"] == ["sensor.akku_ein"]
    assert D["devices"] == [("sensor.waschmaschine_energie", "Waschmaschine")]
    assert dash_sources(None)["imp"] == []


def test_einstellungen_bereinigt() -> None:
    a = sanitize({"alerts": {"base_pct": 1, "base_w": "x", "pv_pct": 99, "pv_kwh": 3, "builtin": {"grundlast": False}}})["alerts"]
    assert a["base_pct"] == 5 and a["base_w"] == 40 and a["pv_pct"] == 95 and a["pv_kwh"] == 3
    assert a["builtin"]["grundlast"] is False and a["builtin"]["pv_ertrag"] is True


async def test_regeln(hass: HomeAssistant, freezer) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(datetime(2026, 12, 9, 13, 0, tzinfo=TZ))
    hass.states.async_set("sensor.pv_leistung", "2400", PV)
    monitor = await _setup(hass)
    store = hass.data[DOMAIN]["store"]
    store.data.setdefault("header", {})["pv"] = "sensor.pv_leistung"
    ew = monitor.energie
    ew.base = {"at": time.time(), "day": "2026-12-09", "nights": _nights([200.0] * 28 + [300.0] * 3), "src": "Hausverbrauch"}
    start = dt_util.start_of_local_day().timestamp()
    wh = {start + h * 3600: (1500.0 if 9 <= h < 16 else 0.0) for h in range(24)}
    ew.pv = {"at": time.time(), "wh": wh, "actual": 1.2, "upto": time.time(), "src": "Energie-Dashboard"}
    keys = {a.key: a for a in monitor.evaluate()}
    assert keys["grundlast"].level == "info" and "300 W statt 200 W" in keys["grundlast"].detail
    assert keys["pv_ertrag:niedrig"].level == "warn" and "1,2 von 6,0 kWh" in keys["pv_ertrag:niedrig"].detail
    assert "pv_ertrag:tot" not in keys
    # Entwarnung erst mit Abstand: 65 % reicht nicht, 75 % schon
    ew.pv["actual"] = 3.9
    assert "pv_ertrag:niedrig" in {a.key for a in monitor.evaluate()}
    ew.pv["actual"] = 4.5
    assert "pv_ertrag:niedrig" not in {a.key for a in monitor.evaluate()}
    # zu wenig erwartet (früh am Morgen): keine Meldung
    ew.pv.update(actual=0.1, upto=start + 9.5 * 3600)
    assert "pv_ertrag:niedrig" not in {a.key for a in monitor.evaluate()}
    # Regeln abschaltbar
    store.data["alerts"]["builtin"]["grundlast"] = False
    assert "grundlast" not in {a.key for a in monitor.evaluate()}


async def test_pv_liefert_nichts(hass: HomeAssistant, freezer) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(datetime(2026, 12, 9, 12, 5, tzinfo=TZ))
    hass.states.async_set("sensor.pv_leistung", "0", PV)
    monitor = await _setup(hass)
    hass.data[DOMAIN]["store"].data.setdefault("header", {})["pv"] = "sensor.pv_leistung"
    ew = monitor.energie
    hour = time.time() // 3600 * 3600
    ew.pv = {"at": time.time(), "wh": {hour: 1500.0, hour + 3600: 1400.0}, "actual": None, "upto": time.time(), "src": ""}
    assert "pv_ertrag:tot" not in {a.key for a in monitor.evaluate()}
    freezer.tick(timedelta(minutes=31))
    await _tick(hass)
    alerts = {a.key: a for a in monitor.evaluate()}
    assert alerts["pv_ertrag:tot"].title == "PV liefert nichts" and "1500 W" in alerts["pv_ertrag:tot"].detail
    # Leistung kommt zurück: Meldung weg
    hass.states.async_set("sensor.pv_leistung", "900", PV)
    assert "pv_ertrag:tot" not in {a.key for a in monitor.evaluate()}
