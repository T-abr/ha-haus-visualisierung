"""Wanddisplays: Raumregler, Solltemperatur und Seite „Laden“ (display_regler.py, pytest tests/backend)."""
import json
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_mock_service
from test_push import _ent, _setup, _tick
from test_wallbox import Evcc

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.display import C_ALERT, C_OK, sanitize_displays

EID = "sensor.haus_display_flur"
TEMP = {"device_class": "temperature", "unit_of_measurement": "°C"}


def _attr(hass, key):
    return json.loads(hass.states.get(EID).attributes[key])


async def _tap(hass, ziel):
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "flur", "ziel": ziel}, blocking=True)
    await hass.async_block_till_done()


async def _save(hass, layout=None, **display):
    await hass.data[DOMAIN]["store"].async_save({"displays": [{"name": "Flur", **display}], **(layout or {})})
    await _tick(hass)
    await _tick(hass)


def _raum(hass):
    wz = ar.async_get(hass).async_create("Wohnzimmer").id
    reg = er.async_get(hass)
    _ent(hass, reg, wz, "sensor", "wz_temp", "21.4", TEMP)
    _ent(hass, reg, wz, "sensor", "wz_feuchte", "48", {"device_class": "humidity", "unit_of_measurement": "%"})
    _ent(hass, reg, wz, "light", "decke", "on", {"friendly_name": "Decke", "brightness": 179, "supported_color_modes": ["brightness"]})
    _ent(hass, reg, wz, "light", "steh", "off", {"friendly_name": "Stehlampe", "supported_color_modes": ["onoff"]})
    for i in range(3):
        _ent(hass, reg, wz, "cover", f"rollo_{i}", "open", {"friendly_name": f"Rollo {i}", "current_position": 100, "supported_features": 15})
    _ent(hass, reg, wz, "climate", "wz", "heat", {"friendly_name": "Thermostat", "temperature": 21.5, "current_temperature": 21.4,
                                                 "min_temp": 5, "max_temp": 30, "target_temp_step": 0.5, "hvac_action": "heating"})
    return wz


def test_startseite() -> None:
    d = sanitize_displays([{"name": "A", "start": "regler", "pages": ["laden"]}, {"name": "B", "start": "quatsch"}])
    assert (d[0]["start"], d[0]["pages"], d[1]["start"]) == ("regler", ["start", "laden"], "kacheln")


async def test_raum(hass: HomeAssistant) -> None:
    wz = _raum(hass)
    fremd = ar.async_get(hass).async_create("Küche").id
    _ent(hass, er.async_get(hass), fremd, "light", "kueche", "on", {"friendly_name": "Küche"})
    toggle = async_mock_service(hass, "light", "toggle")
    on = async_mock_service(hass, "light", "turn_on")
    off = async_mock_service(hass, "light", "turn_off")
    pos = async_mock_service(hass, "cover", "set_cover_position")
    await _setup(hass)
    await _save(hass, area=wz, start="regler", tiles=["entity:light.decke", "entity:light.steh"])
    assert _attr(hass, "einstellungen")["start"] == "regler"
    r = _attr(hass, "raum")
    assert [(s["n"], s["v"], s["w"], s["wa"], s["an"]) for s in r["s"]] == [
        ("Decke", "70 %", 70, "hell", True), ("Stehlampe", "aus", -1, "hell", False),
        ("Rollo 0", "offen", 100, "pos", True), ("Rollo 1", "offen", 100, "pos", True)]
    assert r["klima"] == {"t": "21,4°", "s": "Soll 21,5°", "ziel": f"thermo:{wz}"}
    assert [k["ziel"] for k in r["k"]] == ["raum:aus"]
    a, b = _attr(hass, "kacheln")[:2]
    assert a["an"] is True and "an" not in b  # eingeschaltetes Licht färbt die Kachel
    await _tap(hass, "raum:light.steh")
    await _tap(hass, "wert:raum:light.decke:35")
    await _tap(hass, "wert:raum:cover.rollo_1:40")
    await _tap(hass, "raum:aus")
    assert toggle[0].data["entity_id"] == ["light.steh"] and on[0].data["brightness_pct"] == 35
    assert pos[0].data == {"entity_id": "cover.rollo_1", "position": 40} and off[0].data["entity_id"] == ["light.decke"]
    # Entitäten außerhalb des Raums bzw. der gezeigten Säulen bleiben unberührt
    for ziel in ("raum:light.kueche", "wert:raum:light.kueche:10", "raum:cover.rollo_2", "wert:raum:cover.rollo_2:0"):
        await _tap(hass, ziel)
    assert (len(toggle), len(on), len(off), len(pos)) == (1, 1, 1, 1)
    # Schalten am Gerät kommt ohne den 30-s-Takt am Display an
    hass.states.async_set("light.decke", "off", {"friendly_name": "Decke", "supported_color_modes": ["brightness"]})
    await _tick(hass, 5)
    assert _attr(hass, "raum")["s"][0]["v"] == "aus"
    await _save(hass, start="regler")
    assert _attr(hass, "raum") is None


async def test_solltemperatur(hass: HomeAssistant) -> None:
    wz = _raum(hass)
    setzen = async_mock_service(hass, "climate", "set_temperature")
    await _setup(hass)
    await _save(hass, pages=["klima"])
    assert _attr(hass, "klima") == [{"n": "Wohnzimmer", "t": "21,4°", "h": "48 %", "w": False, "i": 214, "s": 215, "z": f"thermo:{wz}"}]
    assert _attr(hass, "thermostat") is None
    await _tap(hass, "thermo:gibtsnicht")
    assert _attr(hass, "thermostat") is None
    await _tap(hass, f"thermo:{wz}")
    t = _attr(hass, "thermostat")
    assert (t["t"], t["ist"], t["soll"], t["min"], t["max"], t["step"], t["heizt"]) == ("Wohnzimmer", "ist 21,4°", 215, 50, 300, 5, True)
    assert t["w"][0][2:] == ["48 %", "Feuchte"] and t["verlauf"] == "detail:raum:0"
    for ziel in (f"soll:{wz}:220", f"soll:{wz}:990", f"soll:{wz}:-5", "soll:gibtsnicht:200", f"soll:{wz}:"):
        await _tap(hass, ziel)
    assert [c.data["temperature"] for c in setzen] == [22.0, 30.0] and setzen[0].data["entity_id"] == "climate.wz"
    n = t["n"]
    await _tap(hass, "thermo:zu")
    assert _attr(hass, "thermostat") is None
    await _tap(hass, f"thermo:{wz}")
    assert _attr(hass, "thermostat")["n"] == n + 1


async def test_laden(hass: HomeAssistant, freezer) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(dt_util.start_of_local_day() + timedelta(hours=12))
    e = Evcc(hass)
    e.dienste()
    reg = er.async_get(hass)
    dev = reg.async_get(e.ids["mode"]).device_id
    for key, unit, val in (("chargePower", "W", "7400"), ("sessionSolarPercentage", "%", "71")):
        x = reg.async_get_or_create("sensor", "evcc_intg", f"evcc_{key}", config_entry=e.entry, device_id=dev, translation_key=key.lower())
        e.ids[key] = x.entity_id
        hass.states.async_set(x.entity_id, val, {"unit_of_measurement": unit})
    hass.states.async_set(e.ids["mode"], "pv", {"options": ["off", "pv", "minpv", "now"]})
    e.set(charging="on", vehicleSoc="64", effectiveLimitSoc="80")
    hass.states.async_set(e.ids["sessionEnergy"], "8.2", {"unit_of_measurement": "kWh"})
    t0 = dt_util.now().replace(minute=0, second=0, microsecond=0)
    ct = [30, 30, 12, 10, 11, 12, 30, 30, 30, 30]
    hass.states.async_set("sensor.preis", "0.30", {"unit_of_measurement": "EUR/kWh", "data": [
        {"start_time": (t0 + timedelta(hours=i)).isoformat(), "end_time": (t0 + timedelta(hours=i + 1)).isoformat(), "price_per_kwh": p / 100} for i, p in enumerate(ct)]})
    hass.states.async_set("sensor.pv", "8000", {"device_class": "power", "unit_of_measurement": "W"})
    hass.states.async_set("sensor.netz", "0", {"device_class": "power", "unit_of_measurement": "W"})
    monitor = await _setup(hass)
    sel = async_mock_service(hass, "select", "select_option")  # nach dem Einrichten: die Integration bringt select mit
    await _save(hass, {"header": {"pv": "sensor.pv", "grid": "sensor.netz"}, "price": {"sensor": "sensor.preis"}, "wallbox": {"mode_names": {"off": "-", "now": "Schnell"}}}, pages=["energie", "laden"])
    x = _attr(hass, "laden")
    assert (x["st"], x["f"], x["auto"], x["soc"], x["ziel"], x["p"]) == ("lädt", C_OK, "Ioniq", 64, "Ziel 80 %", "7,4 kW")
    assert x["ab"] == "" and x["modus"] == "pv" and x["modi"] == [["pv", "PV"], ["minpv", "Min + PV"], ["now", "Schnell"]]
    assert x["g"] == "Geladen 8,2 kWh" and x["g_s"] == "71 % Sonne"
    assert len(x["pr"]) == 10 and x["pr_an"] == [2, 5] and x["pr_t"] == f"Günstig ab {(t0 + timedelta(hours=2)).hour} Uhr"
    en = _attr(hass, "energie")
    assert en["jetzt"] == "100 % autark" and [t[0] for t in en["tag"]] == ["Erzeugt", "Verbraucht", "Preis jetzt"] and len(en["kpi"]) == 3
    assert en["auto"] == {"v": "7,4 kW", "n": "Auto 64 %", "an": 1}
    await _tap(hass, "laden:modus:now")
    await _tap(hass, "laden:modus:off")  # ausgeblendet
    await _tap(hass, "laden:modus:unsinn")
    assert [c.data for c in sel] == [{"entity_id": e.ids["mode"], "option": "now"}]
    # Ladeplan: Abfahrt und geplante Ladezeit; wird evcc erst später fertig, steht das rot da
    ab = t0 + timedelta(hours=19)
    monitor.wallbox.command("set", ab.replace(tzinfo=None).isoformat(), 80, None)
    e.set(planProjectedStart=(t0 + timedelta(hours=3)).isoformat(), planProjectedEnd=(t0 + timedelta(hours=5)).isoformat())
    await _tick(hass)
    x = _attr(hass, "laden")
    assert x["ab"].endswith(f"{ab.hour}:00") and x["ab_s"] == "fertig gegen 17:00" and x["ab_f"] == C_OK
    assert x["pr_an"] == [3, 4] and x["pr_t"] == "Lädt 15:00 bis 17:00"
    e.set(planProjectedEnd=(ab + timedelta(hours=1)).isoformat())
    await _tick(hass)
    assert _attr(hass, "laden")["ab_f"] == C_ALERT
    e.set(charging="off", connected="off")
    await _tick(hass)
    x = _attr(hass, "laden")
    assert x["st"] == "nicht angesteckt" and x["p"] == "" and _attr(hass, "energie")["auto"]["an"] == 0


async def test_laden_ohne_wallbox(hass: HomeAssistant) -> None:
    await _setup(hass)
    await _save(hass, pages=["energie", "laden"])
    assert _attr(hass, "laden") == {"leer": "Keine Wallbox gefunden"} and "auto" not in _attr(hass, "energie")
    await _tap(hass, "laden:modus:pv")
    await _save(hass, pages=["energie"])
    assert _attr(hass, "laden") is None
