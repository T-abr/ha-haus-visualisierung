"""Heizungs-Analyse: Kennzahlen je Raum, Empfehlungen, Recorder und Hinweise (pytest tests/backend)."""
from datetime import datetime, timedelta

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from test_push import _ent, _setup

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.heizanalyse import analyse_days, deviation, recommend, summarize
from custom_components.haus_visualisierung.store import sanitize

TZ = dt_util.get_time_zone("Europe/Berlin")
T = {"device_class": "temperature", "unit_of_measurement": "°C", "state_class": "measurement"}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(recorder_mock, enable_custom_integrations):
    """Recorder vor hass einrichten (sonst Reihenfolge-Fehler der Fixtures)."""
    yield


def _room_curve(soll: float, day: float, low: float, rec: int, h: int) -> float:
    """Raumtemperatur zur Stunde h: Tag `day`, ab 22 Uhr linear bis `low` um 5 Uhr, danach in `rec` Stunden zurück."""
    if 5 <= h < 22:
        k = h - 5
        return low + (day - low) * min(1.0, (k + 1) / rec) if rec and k < rec else day
    k = (h - 22) % 24  # 0 … 6 in der Pause
    return day - (day - low) * (k + 1) / 7


def _series(days: list[datetime], soll: float, day_of, low_of, rec_of) -> dict[float, float]:
    out = {}
    for d0 in days:
        for h in range(-2, 22):  # 22 Uhr am Vorabend bis 21 Uhr
            t = d0 + timedelta(hours=h)
            out[t.timestamp()] = _room_curve(soll, day_of(d0), low_of(d0), rec_of(d0), h % 24)
    return out


def _days(n: int, last: datetime) -> list[datetime]:
    return [last - timedelta(days=n - 1 - k) for k in range(n)]


def test_abweichung_ohne_soll_wie_klimaseite() -> None:
    assert deviation(20.4, 21.0) == pytest.approx(-0.6)
    assert deviation(21.5, None) == 0 and deviation(19.0, None) == -1.0 and deviation(24.0, None) == 1.0


def test_auskuehlung_aufheizen_und_tag() -> None:
    dt_util.set_default_time_zone(TZ)
    days = _days(6, datetime(2026, 12, 8, tzinfo=TZ))
    temps = _series(days, 21.0, lambda d: 21.0, lambda d: 19.5, lambda d: 4)
    out = {t: 2.0 for t in temps}
    rows = analyse_days(temps, out, 21.0, days, 22, 5)
    assert len(rows) == 6
    r = rows[-1]
    assert r["d"] == "2026-12-08" and r["out"] == 2.0 and abs(r["dev"]) < 0.01
    assert r["cool"] == pytest.approx(1.5, abs=0.25) and r["rec"] == 2  # um 7 Uhr wieder über 20,5 °C
    s = summarize(rows)
    assert s["n"] == 6 and s["reached"] == 1.0 and s["rec"] == 2 and s["buckets"] == {"1": 0.0}
    # warme Tage zählen nicht (keine Heizung)
    assert analyse_days(temps, {t: 16.0 for t in temps}, 21.0, days, 22, 5) == []
    # ohne Pause: nur die Abweichung über den ganzen Tag
    assert all(r["cool"] is None for r in analyse_days(temps, out, 21.0, days, 0, 0))


def _rooms(devs: dict[str, dict], cool=1.0, rec=2.0, rec_buckets=None) -> list[dict]:
    return [{"name": n, "s": {"n": 20, "dev": sum(b.values()) / len(b), "cool": cool, "rec": rec, "reached": 1.0,
                              "buckets": b, "rec_buckets": rec_buckets or {}}} for n, b in devs.items()]


def test_empfehlungen() -> None:
    # bei Kälte zu kühl, bei mildem Wetter passend: steiler, mit Werten der Heizkurve
    r = recommend(_rooms({"Wohnen": {"0": -1.0, "2": 0.0}, "Bad": {"0": -0.9, "2": 0.1}}), 22, 5, {"slope": 0.6, "level": 0})
    assert [x["key"] for x in r] == ["kurve"] and "steiler" in r[0]["title"] and "von 0,6 auf 0,7" in r[0]["text"]
    # überall zu warm: Niveau absenken
    r = recommend(_rooms({"Wohnen": {"1": 0.8, "2": 0.9}}), 22, 5, {"slope": 0.5, "level": 1})
    assert r[0]["key"] == "niveau" and "absenken" in r[0]["title"] and "von +1,0 auf −0,5 K" in r[0]["text"]
    # Aufheizen dauert zu lange, nur bei Frost
    r = recommend(_rooms({"Wohnen": {"0": 0.0, "2": 0.0}}, rec=4.0, rec_buckets={"0": 5.0, "2": 2.0}), 22, 5, None)
    assert [x["key"] for x in r] == ["pause"] and r[0]["title"] == "Pause bei Frost früher beenden" and "um 3 Uhr" in r[0]["text"]
    # kaum Auskühlung: Pause kann früher beginnen
    r = recommend(_rooms({"Wohnen": {"1": 0.0}}, cool=0.1, rec=0), 22, 5, None)
    assert r[0]["title"] == "Heizpause kann früher beginnen" and "ab 21 Uhr" in r[0]["text"]
    # Abgleich: ein Raum deutlich kühler als die anderen
    r = recommend(_rooms({"Wohnen": {"1": 0.2}, "Bad": {"1": 0.1}, "Kind": {"1": -1.0}}), 22, 5, None)
    assert [x["key"] for x in r] == ["abgleich"] and "mehr Durchfluss: Kind" in r[0]["text"]
    # zu wenige Tage: nichts
    few = _rooms({"Wohnen": {"0": -2.0}})
    few[0]["s"]["n"] = 3
    assert recommend(few, 22, 5, None) == []


def test_empfehlungen_heizkoerper() -> None:
    # Aufheizen in 2 h: bei Fußbodenheizung in Ordnung, bei Heizkörpern zu lang (Ziel 1 h)
    rooms = _rooms({"Wohnen": {"1": 0.0}}, rec=2.0)
    assert recommend(rooms, 22, 5, None) == []
    r = recommend(rooms, 22, 5, None, "hk")
    assert [x["key"] for x in r] == ["pause"] and "um 4 Uhr" in r[0]["text"]
    # Niveau: Richtwert 3 K Vorlauf je K Raum, Hinweis auf Thermostatventile
    r = recommend(_rooms({"Wohnen": {"1": -1.0, "2": -1.0}}), 22, 5, {"slope": 1.2, "level": 0}, "hk")
    assert r[0]["key"] == "niveau" and "von ±0,0 auf +3,0 K" in r[0]["text"] and "Thermostatventile" in r[0]["text"]
    # Abgleich über Thermostatventile statt Heizkreisverteiler
    r = recommend(_rooms({"Wohnen": {"1": 0.2}, "Bad": {"1": 0.1}, "Kind": {"1": -1.0}}, rec=1.0), 22, 5, None, "hk")
    assert r[0]["title"] == "Heizkörper angleichen" and "höher stellen: Kind" in r[0]["text"] and "Verteiler" not in r[0]["text"]
    # Einschwingzeit nach der Pause: Heizkörper zählen den Tag schon ab 7 Uhr
    dt_util.set_default_time_zone(TZ)
    days = _days(6, datetime(2026, 12, 8, tzinfo=TZ))
    temps = _series(days, 21.0, lambda d: 21.0, lambda d: 19.5, lambda d: 4)
    out = {t: 2.0 for t in temps}
    assert analyse_days(temps, out, 21.0, days, 22, 5, 2)[-1]["dev"] < analyse_days(temps, out, 21.0, days, 22, 5)[-1]["dev"]


def test_einstellungen_pause() -> None:
    L = sanitize({"heating": {"pause_from": 21, "pause_to": "x", "system": "hk"}, "alerts": {"builtin": {"heizanalyse": False}}})
    assert L["heating"]["pause_from"] == 21 and L["heating"]["pause_to"] == 5 and L["heating"]["system"] == "hk"
    assert sanitize({"heating": {"system": "luft"}})["heating"]["system"] == "fbh"
    assert L["alerts"]["builtin"]["heizanalyse"] is False
    assert sanitize({})["heating"]["pause_from"] == 22


def _meta(sid: str) -> dict:
    from homeassistant.components.recorder.models import StatisticMeanType

    return {"mean_type": StatisticMeanType.ARITHMETIC, "has_sum": False, "name": None, "source": "recorder",
            "statistic_id": sid, "unit_class": "temperature", "unit_of_measurement": "°C"}


async def test_recorder_karte_und_hinweis(hass: HomeAssistant, hass_ws_client) -> None:
    from homeassistant.components.recorder.statistics import async_import_statistics
    from homeassistant.components.recorder.util import get_instance

    await hass.config.async_set_time_zone("Europe/Berlin")
    areas, reg = ar.async_get(hass), er.async_get(hass)
    ids = {}
    for name in ("Wohnzimmer", "Bad", "Kinderzimmer"):
        a = areas.async_create(name).id
        ids[name] = _ent(hass, reg, a, "sensor", f"{a}_temperatur", "21", {**T, "friendly_name": f"{name} Temperatur"})
        _ent(hass, reg, a, "climate", f"{a}_fbh", "heat", {"temperature": 21.0, "friendly_name": f"{name} FBH"})
    hass.states.async_set("sensor.aussentemperatur", "1", {**T, "friendly_name": "Außentemperatur"})
    monitor = await _setup(hass)

    today = dt_util.start_of_local_day()
    days = _days(20, today - timedelta(days=1))
    out = {d0: (-3.0 if k % 2 else 7.0) for k, d0 in enumerate(days)}  # abwechselnd Frost und mild
    for name, sid in ids.items():
        # Kinderzimmer bei Frost deutlich zu kühl, sonst alle im Ziel
        ser = _series(days, 21.0, lambda d, n=name: 21.0 if n != "Kinderzimmer" or out[d] > 0 else 17.0, lambda d: 20.0, lambda d: 2)
        async_import_statistics(hass, _meta(sid), [{"start": dt_util.utc_from_timestamp(t), "mean": v, "min": v, "max": v}
                                                   for t, v in sorted(ser.items())])
    orows = []
    for d0 in days:
        for h in range(-2, 22):
            orows.append({"start": dt_util.as_utc(d0 + timedelta(hours=h)), "mean": out[d0], "min": out[d0], "max": out[d0]})
    async_import_statistics(hass, _meta("sensor.aussentemperatur"), orows)
    await hass.async_block_till_done()
    await get_instance(hass).async_block_till_done()

    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/heiz_analyse", "force": True})
    msg = await client.receive_json()
    assert msg["success"], msg
    r = msg["result"]
    assert r["pause"] == [22, 5] and r["outdoor"] == "sensor.aussentemperatur" and r["days"] == 20
    kind = next(x for x in r["rooms"] if x["name"] == "Kinderzimmer")
    assert kind["soll"] == 21.0 and kind["s"]["buckets"]["0"] == pytest.approx(-4.0, abs=0.05) and kind["s"]["buckets"]["2"] == pytest.approx(0, abs=0.05)
    keys = [x["key"] for x in r["recs"]]
    assert "abgleich" in keys and "Kinderzimmer" in next(x["text"] for x in r["recs"] if x["key"] == "abgleich")
    # Hinweis im Alarmmanager, abschaltbar
    a = {x.key: x for x in monitor.evaluate()}
    assert a["heizanalyse:abgleich"].level == "info" and a["heizanalyse:abgleich"].to == "klima"
    hass.data[DOMAIN]["store"].data["alerts"]["builtin"]["heizanalyse"] = False
    assert not [k for k in (x.key for x in monitor.evaluate()) if k.startswith("heizanalyse:")]
