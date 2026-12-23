"""Standorte der Personen: Alter, stille Abfrage, Rückfrage, Hausmodus, Warnregel (standort.py, pytest tests/backend)."""
from datetime import timedelta

from homeassistant.core import CoreState, HomeAssistant
from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service
from test_personen import _phone
from test_push import _setup

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.store import sanitize

GPS = {"source_type": "gps"}
ACTION = "mobile_app_notification_action"


def _report(hass, tracker, person, state):
    """Das Handy meldet sich (auch unverändert), die Person zieht nach."""
    hass.states.async_set(tracker, state, GPS)
    hass.states.async_set(person, state, hass.states.get(person).attributes)


async def _weiter(hass, freezer, minutes, step=1):
    """Zeit in Schritten vorstellen (der Takt läuft alle 30 s)."""
    for _ in range(int(minutes / step)):
        freezer.tick(timedelta(minutes=step))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()


def _texte(calls):
    return [c.data["message"] for c in calls]


def _fragen(calls):
    return [c for c in calls if c.data.get("title") == "🏠 Bist du zuhause?"]


async def _haus(hass, tobias="home", anna="home"):
    """Zwei Personen mit Handy; liefert (Monitor, Tracker, Aufrufe) je Person."""
    calls = {p: async_mock_service(hass, "notify", f"mobile_app_handy_{p}") for p in ("tobias", "anna")}
    trk = {}
    for p, state in (("tobias", tobias), ("anna", anna)):
        trk[p] = _phone(hass, f"person.{p}", f"Handy {p.capitalize()}", state)
        hass.states.async_set(trk[p], state, GPS)
    monitor = await _setup(hass)
    return monitor, trk, calls


def test_sanitize() -> None:
    s = sanitize({"standort": {"enabled": False, "stale_h": 999, "ask_min": 1, "off": ["tobias", "../x", 3]}})["standort"]
    assert s == {"enabled": False, "stale_h": 48, "ask_min": 15, "check_away": True, "ask_push": True, "off": ["tobias"]}


async def test_abfrage_frage_und_warnung(hass: HomeAssistant, freezer) -> None:
    monitor, trk, calls = await _haus(hass)
    ort = monitor.standort
    await _weiter(hass, freezer, 58)
    assert not calls["tobias"]
    # unveränderte Meldung zählt auch (state_reported)
    _report(hass, trk["anna"], "person.anna", "home")
    await _weiter(hass, freezer, 4)
    assert _texte(calls["tobias"]) == ["request_location_update"] and not calls["anna"]

    # Handy schweigt weiter: höchstens stündlich fragen, nach 3 h einmal beim Menschen, dann Hinweis (ohne Flackern)
    await _weiter(hass, freezer, 125)
    snap = monitor.book.snapshot()["standort"]
    assert snap["person.tobias"]["stale"] is True
    assert _texte(calls["tobias"]).count("request_location_update") in (3, 4)
    assert len(_fragen(calls["tobias"])) == 1
    assert monitor.book.alarms["standort:tobias"]["level"] == "info"
    n = len([e for e in monitor.book.log if e["type"] == "neu" and e["key"] == "standort:tobias"])
    await _weiter(hass, freezer, 125)
    assert n == 1 == len([e for e in monitor.book.log if e["type"] == "neu" and e["key"] == "standort:tobias"])
    assert len(_fragen(calls["tobias"])) == 1

    # Handy meldet sich: Frage weg, Hinweis weg
    _report(hass, trk["tobias"], "person.tobias", "home")
    await _weiter(hass, freezer, 2)
    assert "clear_notification" in _texte(calls["tobias"]) and "standort:tobias" not in monitor.book.alarms
    assert ort.snapshot()["person.tobias"]["stale"] is False


async def test_abwesend_wartet_auf_veraltetes_handy(hass: HomeAssistant, freezer) -> None:
    monitor, trk, calls = await _haus(hass, tobias="not_home")
    monitor.layout["house_mode"]["away_delay"] = 0
    await _weiter(hass, freezer, 170, 10)
    _report(hass, trk["anna"], "person.anna", "home")
    await _weiter(hass, freezer, 20, 10)
    vorher = len(calls["tobias"])
    # Anna geht, Tobias' „unterwegs“ ist über 3 h alt → erst abfragen, dann nach 5 min trotzdem umschalten
    _report(hass, trk["anna"], "person.anna", "not_home")
    await hass.async_block_till_done()
    assert monitor.house.mode == "zuhause" and "request_location_update" in _texte(calls["tobias"][vorher:])
    await _weiter(hass, freezer, 3)
    assert monitor.house.mode == "zuhause" and len(_fragen(calls["tobias"])) == 1
    await _weiter(hass, freezer, 3)
    assert monitor.house.mode == "abwesend"
    # „Zuhause“ auf die späte Frage schaltet nicht unscharf, sondern sagt, wo es geht
    hass.bus.async_fire(ACTION, {"action": "HV_ORT_HOME_tobias"})
    await hass.async_block_till_done()
    assert monitor.house.mode == "abwesend" and "Abwesend" in calls["tobias"][-1].data["title"]


async def test_antwort_zuhause_verhindert_abwesend(hass: HomeAssistant, freezer) -> None:
    monitor, trk, calls = await _haus(hass, tobias="not_home")
    await _weiter(hass, freezer, 170, 10)
    _report(hass, trk["anna"], "person.anna", "home")
    await _weiter(hass, freezer, 20, 10)
    _report(hass, trk["anna"], "person.anna", "not_home")
    await _weiter(hass, freezer, 3)
    assert len(_fragen(calls["tobias"])) == 1
    hass.bus.async_fire(ACTION, {"action": "HV_ORT_HOME_tobias"})
    await _weiter(hass, freezer, 30)
    assert monitor.house.mode == "zuhause" and monitor.standort.snapshot()["person.tobias"]["answer"] == "home"
    # Das Handy meldet sich wieder von unterwegs: Antwort hinfällig, jetzt Abwesend
    _report(hass, trk["tobias"], "person.tobias", "not_home")
    await _weiter(hass, freezer, 12)
    assert monitor.house.mode == "abwesend"


async def test_veraltetes_zuhause_und_antwort_unterwegs(hass: HomeAssistant, freezer) -> None:
    monitor, trk, calls = await _haus(hass, anna="not_home")
    for _ in range(19):
        _report(hass, trk["anna"], "person.anna", "not_home")
        await _weiter(hass, freezer, 10, 5)
    assert monitor.house.mode == "zuhause" and len(_fragen(calls["tobias"])) == 1
    hass.bus.async_fire(ACTION, {"action": "HV_ORT_WEG_tobias"})
    await _weiter(hass, freezer, 12)
    assert monitor.house.mode == "abwesend"
    # Antwort auf eine erledigte Frage zählt nicht
    assert monitor.standort.on_action("HV_ORT_HOME_tobias") is False


async def test_nachts_keine_rueckfrage(hass: HomeAssistant, freezer) -> None:
    monitor, _trk, calls = await _haus(hass)
    monitor.house.set_mode("nacht")
    await _weiter(hass, freezer, 240, 5)
    assert "request_location_update" in _texte(calls["tobias"]) and not _fragen(calls["tobias"])
    assert "standort:tobias" not in monitor.book.alarms


async def test_unbekannt_ist_nicht_weg(hass: HomeAssistant, freezer) -> None:
    monitor, trk, calls = await _haus(hass)
    for p in ("tobias", "anna"):
        _report(hass, trk[p], f"person.{p}", "unknown")
    await _weiter(hass, freezer, 30)
    assert monitor.house.mode == "zuhause" and "request_location_update" in _texte(calls["tobias"])
    for p in ("tobias", "anna"):
        _report(hass, trk[p], f"person.{p}", "not_home")
    await _weiter(hass, freezer, 12)
    assert monitor.house.mode == "abwesend"


async def test_person_ohne_ortung_zaehlt_nicht(hass: HomeAssistant, freezer) -> None:
    hass.states.async_set("person.gast", "unknown", {})
    monitor, trk, _calls = await _haus(hass)
    for p in ("tobias", "anna"):
        _report(hass, trk[p], f"person.{p}", "not_home")
    await _weiter(hass, freezer, 12)
    assert monitor.house.mode == "abwesend" and "person.gast" not in monitor.standort.snapshot()


async def test_router_zuhause_ist_sicher(hass: HomeAssistant, freezer) -> None:
    monitor, trk, calls = await _haus(hass)
    hass.states.async_set("device_tracker.wlan", "home", {"source_type": "router"})
    hass.states.async_set("person.tobias", "home", {"device_trackers": [trk["tobias"], "device_tracker.wlan"]})
    await _weiter(hass, freezer, 240, 5)
    assert "request_location_update" not in _texte(calls["tobias"]) and monitor.standort.snapshot()["person.tobias"]["sure"] is True


async def test_neustart_zaehlt_nicht_als_meldung(hass: HomeAssistant, freezer) -> None:
    monitor, trk, _calls = await _haus(hass)
    ort, t0 = monitor.standort, monitor.standort.seen[trk["tobias"]]
    await _weiter(hass, freezer, 30, 5)
    # Neu laden der Companion-App: nicht erreichbar, dann alter Ort
    hass.states.async_set(trk["tobias"], "unavailable", {})
    hass.states.async_set(trk["tobias"], "home", GPS)
    await hass.async_block_till_done()
    # Neustart: Wiederherstellen vor „gestartet“
    hass.set_state(CoreState.starting)
    hass.states.async_set(trk["tobias"], "home", {**GPS, "x": 1})
    await hass.async_block_till_done()
    hass.set_state(CoreState.running)
    await hass.async_block_till_done()
    assert ort.seen[trk["tobias"]] == t0


async def test_ws_jetzt_abfragen(hass: HomeAssistant, hass_ws_client) -> None:
    _monitor, _trk, calls = await _haus(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/standort"})
    assert (await client.receive_json())["result"] == {"asked": ["Tobias", "Anna"], "skipped": []}
    await client.send_json({"id": 2, "type": f"{DOMAIN}/standort", "person": "person.anna"})
    assert (await client.receive_json())["result"] == {"asked": [], "skipped": ["Anna"]}  # eben erst gefragt
    await hass.async_block_till_done()
    assert len(calls["tobias"]) == len(calls["anna"]) == 1
