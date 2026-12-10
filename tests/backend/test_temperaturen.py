"""Warnregeln „Kühlgerät zu warm“, „Frostgefahr“, „Hitze im Raum“ und Briefkasten „Post ist da“ (pytest tests/backend)."""
from datetime import datetime, timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import CLIENT_ID
from test_push import _ent, _setup, _tick

from custom_components.haus_visualisierung.actions import matches
from custom_components.haus_visualisierung.briefkasten import post_sensors
from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.store import sanitize

TZ = dt_util.get_time_zone("Europe/Berlin")
T = {"device_class": "temperature", "unit_of_measurement": "°C"}


def _t(name: str) -> dict:
    return {**T, "friendly_name": name}


def test_einstellungen_bereinigt() -> None:
    a = sanitize({"alerts": {"fridge_max": 99, "freezer_max": 5, "frost_min": "x", "heat_max": 30, "temp_min": -3,
                             "builtin": {"post": False}, "sensors": {"fridge": {"add": ["sensor.weinschrank"]}}}})["alerts"]
    assert a["fridge_max"] == 20 and a["freezer_max"] == 0 and a["frost_min"] == 3 and a["heat_max"] == 30 and a["temp_min"] == 0
    assert a["builtin"]["post"] is False and a["builtin"]["fridge"] is True
    assert a["sensors"]["fridge"] == {"off": [], "add": ["sensor.weinschrank"]}


def test_aktionen_je_regel() -> None:
    # „Hitze“ hat den Schlüssel hot:, nicht heat: (das ist „Fenster offen beim Heizen“)
    assert matches({"scope": "b:heat"}, "hot:sensor.x", "info") and not matches({"scope": "b:heat"}, "heat:kueche", "warn")
    assert matches({"scope": "b:window_heating"}, "heat:kueche", "warn")
    assert matches({"scope": "b:post"}, "post", "info") and matches({"scope": "b:fridge"}, "fridge:sensor.k", "warn")


async def test_temperaturregeln(hass: HomeAssistant, freezer) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(datetime(2026, 12, 9, 10, 0, tzinfo=TZ))
    areas = ar.async_get(hass)
    kueche, garage, wohn = (areas.async_create(n).id for n in ("Küche", "Garage", "Wohnzimmer"))
    reg = er.async_get(hass)
    ks = _ent(hass, reg, kueche, "sensor", "kuehlschrank_temperatur", "5", _t("Kühlschrank Temperatur"))
    gf = _ent(hass, reg, None, "sensor", "gefriertruhe_temperatur", "-18", _t("Gefriertruhe Temperatur"))
    kt = _ent(hass, reg, kueche, "sensor", "kueche_temperatur", "21", _t("Küche Temperatur"))
    gt = _ent(hass, reg, garage, "sensor", "garage_temperatur", "8", _t("Garage Temperatur"))
    wt = _ent(hass, reg, wohn, "sensor", "wohnzimmer_temperatur", "22", _t("Wohnzimmer Temperatur"))
    monitor = await _setup(hass)
    await _tick(hass)
    assert monitor.sensors("fridge") == sorted([ks, gf])
    assert monitor.sensors("frost") == [gt]
    # Kühlschrank zählt nicht als Raumtemperatur der Küche; Garage nicht als Hitze-Raum
    assert sorted(monitor.sensors("heat")) == sorted([kt, wt])

    hass.states.async_set(ks, "9.5", _t("Kühlschrank Temperatur"))
    hass.states.async_set(gf, "-10", _t("Gefriertruhe Temperatur"))
    hass.states.async_set(gt, "1", _t("Garage Temperatur"))
    hass.states.async_set(wt, "29", _t("Wohnzimmer Temperatur"))
    await _tick(hass)
    assert not [k for k in monitor._active if k.split(":")[0] in ("fridge", "frost", "hot")]
    freezer.tick(timedelta(minutes=31))
    await _tick(hass, 31)
    await _tick(hass)
    a = monitor._active
    assert a[f"fridge:{ks}"].title == "Kühlschrank zu warm · Küche · Kühlschrank Temperatur"
    assert a[f"fridge:{ks}"].detail == "9,5 °C, Grenze 8 °C" and a[f"fridge:{ks}"].level == "warn"
    assert a[f"fridge:{gf}"].title.startswith("Gefriergerät zu warm") and "Grenze -12 °C" in a[f"fridge:{gf}"].detail
    assert a[f"frost:{gt}"].title == "Frostgefahr · Garage" and a[f"frost:{gt}"].to == f"raum/{garage}"
    assert a[f"hot:{wt}"].level == "info" and a[f"hot:{wt}"].title == "Hitze · Wohnzimmer"

    # Entwarnung erst 1 °C zurück
    hass.states.async_set(ks, "7.5", _t("Kühlschrank Temperatur"))
    hass.states.async_set(gt, "3.5", _t("Garage Temperatur"))
    await _tick(hass)
    assert f"fridge:{ks}" in monitor._active and f"frost:{gt}" in monitor._active
    hass.states.async_set(ks, "6.5", _t("Kühlschrank Temperatur"))
    hass.states.async_set(gt, "4.5", _t("Garage Temperatur"))
    await _tick(hass)
    assert f"fridge:{ks}" not in monitor._active and f"frost:{gt}" not in monitor._active

    # abgeschaltete Regel meldet nichts
    store = hass.data[DOMAIN]["store"]
    await store.async_patch([{"path": ["alerts", "builtin", "fridge"], "value": False}])
    hass.states.async_set(gf, "-5", _t("Gefriertruhe Temperatur"))
    await _tick(hass)
    assert f"fridge:{gf}" not in monitor._active


def test_briefkasten_erkennung(hass: HomeAssistant) -> None:
    hass.states.async_set("binary_sensor.briefkasten_klappe", "off", {"friendly_name": "Briefkasten Klappe"})
    hass.states.async_set("binary_sensor.briefkasten_entnahme", "off", {"friendly_name": "Briefkasten Entnahme"})
    hass.states.async_set("binary_sensor.haustuer", "off", {"friendly_name": "Haustür"})
    assert post_sensors(hass.states.async_all("binary_sensor"), set()) == (["binary_sensor.briefkasten_klappe"], ["binary_sensor.briefkasten_entnahme"])
    assert post_sensors(hass.states.async_all("binary_sensor"), {"binary_sensor.haustuer"})[0] == ["binary_sensor.briefkasten_klappe"]


async def test_post_ist_da(hass: HomeAssistant, hass_ws_client, hass_admin_user, freezer) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(datetime(2026, 12, 9, 10, 42, tzinfo=TZ))
    reg = er.async_get(hass)
    ein = _ent(hass, reg, None, "binary_sensor", "briefkasten_klappe", "off", {"device_class": "opening", "friendly_name": "Briefkasten Klappe"})
    ent = _ent(hass, reg, None, "binary_sensor", "briefkasten_entnahme", "off", {"device_class": "door", "friendly_name": "Briefkasten Entnahme"})
    monitor = await _setup(hass)
    # Websocket-Client erst nach der Einrichtung (sonst je nach Testreihenfolge „Cannot register a resource into frozen
    # router“), mit einem Token aus der eingefrorenen Zeit (ein früher ausgestelltes gälte erst in der Zukunft)
    refresh = await hass.auth.async_create_refresh_token(hass_admin_user, CLIENT_ID)
    ws = await hass_ws_client(hass, hass.auth.async_create_access_token(refresh))
    await _tick(hass)
    assert monitor.sensors("post") == [ein]
    assert "post" not in monitor._active

    hass.states.async_set(ein, "on", {"device_class": "opening", "friendly_name": "Briefkasten Klappe"})
    await _tick(hass)
    a = monitor._active["post"]
    assert a.title == "Post ist da" and a.detail == "eingeworfen um 10:42" and a.level == "info" and a.eid == ein
    hass.states.async_set(ein, "off", {"device_class": "opening", "friendly_name": "Briefkasten Klappe"})
    await _tick(hass)
    assert "post" in monitor._active                  # Klappe zu: Post bleibt da

    # Entnahmeklappe öffnet → geleert
    hass.states.async_set(ent, "on", {"device_class": "door", "friendly_name": "Briefkasten Entnahme"})
    await _tick(hass)
    assert "post" not in monitor._active

    # erneut Post, dann „Geleert“ in der Kopfzeile
    hass.states.async_set(ein, "on", {"device_class": "opening", "friendly_name": "Briefkasten Klappe"})
    await _tick(hass)
    assert "post" in monitor._active
    await ws.send_json({"id": 1, "type": f"{DOMAIN}/post_clear"})
    res = await ws.receive_json()
    assert res["success"] and res["result"] == {"ok": True}
    await _tick(hass)
    assert "post" not in monitor._active

    # am nächsten Tag von selbst weg
    hass.states.async_set(ein, "off", {"device_class": "opening", "friendly_name": "Briefkasten Klappe"})
    await _tick(hass)
    hass.states.async_set(ein, "on", {"device_class": "opening", "friendly_name": "Briefkasten Klappe"})
    await _tick(hass)
    assert "post" in monitor._active
    freezer.move_to(datetime(2026, 12, 10, 0, 5, tzinfo=TZ))
    await _tick(hass, 31)
    await _tick(hass)
    assert "post" not in monitor._active
