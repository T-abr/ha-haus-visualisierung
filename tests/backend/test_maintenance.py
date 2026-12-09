"""Wartungsplaner: Intervalle, Einstellungen, Erledigt/Rückgängig und Hinweis in den Meldungen (pytest tests/backend)."""
from datetime import date, timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_mock_service
from test_push import _setup, _tick

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.maintenance import add_interval, due_info, due_text, hours_info, task_due
from custom_components.haus_visualisierung.store import sanitize
from hilfen import aenderungen


def test_intervalle() -> None:
    assert add_interval(date(2026, 1, 31), 1, "monate") == date(2026, 2, 28)
    assert add_interval(date(2024, 2, 29), 1, "jahre") == date(2025, 2, 28)
    assert add_interval(date(2026, 11, 23), 6, "monate") == date(2027, 5, 23)
    assert add_interval(date(2026, 11, 23), 2, "wochen") == date(2026, 12, 7)
    assert add_interval(date(2026, 12, 30), 3, "tage") == date(2027, 1, 2)
    t = {"id": "f", "interval": 6, "unit": "monate", "since": "2026-01-10"}
    today = date(2026, 7, 15)
    assert due_info(t, {}, today) == (date(2026, 7, 10), -5)
    # Erledigt später als das Startdatum zählt, früher nicht
    assert due_info(t, {"f": {"last": "2026-07-14"}}, today) == (date(2027, 1, 14), 183)
    assert due_info(t, {"f": {"last": "2025-01-01"}}, today)[1] == -5
    assert due_info({**t, "since": ""}, {}, today) == (None, None)
    assert [due_text(d) for d in (None, 0, -1, -5)] == ["noch nie erledigt", "heute fällig", "seit 1 Tag fällig", "seit 5 Tagen fällig"]


def test_einstellungen_pruefen() -> None:
    lay = sanitize({"maintenance": {"enabled": False, "lead_days": 500, "tasks": [
        {"id": "filter", "title": "Filter" * 20, "icon": "evil", "interval": 0, "unit": "jahrhunderte", "since": "gestern", "note": "x"},
        {"id": "filter", "title": "Doppelt", "interval": 3, "unit": "wochen", "since": "2026-11-01"},
        {"id": "Böse ID!", "title": "Rauch"}, "kaputt"]}})
    m = lay["maintenance"]
    assert m["enabled"] is False and m["lead_days"] == 90
    assert [t["id"] for t in m["tasks"]] == ["filter", "w1", "w2"]
    a, b = m["tasks"][0], m["tasks"][1]
    assert len(a["title"]) == 60 and a["icon"] == "mdi:wrench-clock" and a["interval"] == 1 and a["unit"] == "monate" and a["since"] == ""
    assert b["unit"] == "wochen" and b["interval"] == 3 and b["since"] == "2026-11-01"
    assert a["mode"] == "zeit" and a["sensor"] == "" and a["hours"] == 1000 and a["since_hours"] is None
    assert sanitize({})["maintenance"] == {"enabled": True, "lead_days": 14, "cw300": True, "tasks": []}
    h = sanitize({"maintenance": {"cw300": False, "tasks": [
        {"id": "p", "mode": "stunden", "sensor": "sensor.pumpe_h", "hours": 500, "since_hours": "1200.5"},
        {"id": "q", "mode": "egal", "sensor": "kein sensor", "hours": -3, "since_hours": "abc"}]}})["maintenance"]
    assert h["cw300"] is False
    assert {k: h["tasks"][0][k] for k in ("mode", "sensor", "hours", "since_hours")} == {"mode": "stunden", "sensor": "sensor.pumpe_h", "hours": 500, "since_hours": 1200.5}
    assert {k: h["tasks"][1][k] for k in ("mode", "sensor", "hours", "since_hours")} == {"mode": "zeit", "sensor": "", "hours": 1, "since_hours": None}


class _St:
    def __init__(self, state) -> None:
        self.state = state


def test_betriebsstunden() -> None:
    t = {"id": "p", "mode": "stunden", "sensor": "sensor.z", "hours": 500, "since_hours": 1200.0, "since": "2026-01-01", "interval": 1, "unit": "jahre"}
    today = date(2026, 7, 1)
    get = lambda v: (lambda e: _St(v) if e == "sensor.z" else None)  # noqa: E731
    assert hours_info(t, {}, 1650.0) == (450.0, 50.0)
    assert task_due(t, {}, today, get(1650)) == (False, "")
    assert task_due(t, {}, today, get(1720)) == (True, "520 h gelaufen (alle 500 h)")
    # Erledigt mit Zählerstand zählt ab dort; Zähler zurückgesetzt → zählt ab 0
    assert hours_info(t, {"p": {"last": "2026-06-01", "hours": 1700.0}}, 1750.0) == (50.0, 450.0)
    assert hours_info(t, {"p": {"last": "2026-06-01", "hours": 1700.0}}, 30.0) == (30.0, 470.0)
    # Startdatum in den Einstellungen später als „Erledigt“ → Stand aus den Einstellungen
    assert hours_info({**t, "since": "2026-06-15"}, {"p": {"last": "2026-06-01", "hours": 1700.0}}, 1750.0) == (550.0, -50.0)
    # Ohne Startstand: noch nie erledigt; Zähler nicht verfügbar → nicht fällig
    assert task_due({**t, "since_hours": None}, {}, today, get(10)) == (True, "noch nie erledigt")
    assert task_due(t, {}, today, get("unavailable")) == (False, "")
    # beides: was zuerst eintritt (hier die Zeit)
    b = {**t, "mode": "beides", "since": "2025-06-01"}
    assert task_due(b, {}, today, get(1300)) == (True, "seit 30 Tagen fällig")
    assert task_due(b, {}, today, get(1800))[1] == "seit 30 Tagen fällig · 600 h gelaufen (alle 500 h)"
    assert task_due({**t, "mode": "zeit"}, {}, today, get(9999)) == (False, "")
    assert sanitize({})["alerts"]["builtin"]["maintenance"] is True


async def test_erledigt_und_meldung(hass: HomeAssistant, hass_ws_client, hass_storage) -> None:
    calls = async_mock_service(hass, "notify", "mobile_app_handy")
    monitor = await _setup(hass)
    client = await hass_ws_client(hass)
    today = dt_util.now().date()
    old = (today - timedelta(days=200)).isoformat()
    await client.send_json({"id": 1, "type": f"{DOMAIN}/subscribe"})
    assert (await client.receive_json())["success"]
    first = await client.receive_json()
    assert first["event"]["maintenance"] == {}
    await client.send_json({"id": 2, "type": f"{DOMAIN}/save", "changes": aenderungen({"maintenance": {"tasks": [
        {"id": "filter", "title": "Lüftungsfilter", "interval": 6, "unit": "monate", "since": old},
        {"id": "rauch", "title": "Rauchmelder", "interval": 12, "unit": "monate", "since": today.isoformat()}]}})})
    got = [await client.receive_json(), await client.receive_json()]
    assert any(m["id"] == 2 and m["success"] for m in got)
    await _tick(hass)
    assert "maint:filter" in monitor._active and "maint:rauch" not in monitor._active
    al = monitor._active["maint:filter"]
    assert al.level == "info" and al.title == "Wartung fällig · Lüftungsfilter" and al.path == "wartung" and "fällig" in al.detail
    assert any("Lüftungsfilter" in c.data.get("title", "") + c.data.get("message", "") for c in calls)

    # Erledigt: Abo bekommt den neuen Stand, Meldung ist behoben
    await client.send_json({"id": 3, "type": f"{DOMAIN}/maintenance_done", "task": "filter"})
    got = [await client.receive_json(), await client.receive_json()]
    res = next(m for m in got if m["id"] == 3 and m["type"] == "result")
    ev = next(m for m in got if m["id"] == 1 and m["type"] == "event")
    st = res["result"]["maintenance"]["filter"]
    assert st["last"] == today.isoformat() and len(st["history"]) == 1 and ev["event"]["maintenance"] == res["result"]["maintenance"]
    await _tick(hass)
    assert "maint:filter" not in monitor._active

    # Rückgängig → wieder fällig; nichts mehr zum Zurücknehmen → Fehler
    await client.send_json({"id": 4, "type": f"{DOMAIN}/maintenance_done", "task": "filter", "undo": True})
    got = [await client.receive_json(), await client.receive_json()]
    assert next(m for m in got if m["id"] == 4)["result"]["maintenance"] == {}
    await _tick(hass)
    assert "maint:filter" in monitor._active
    await client.send_json({"id": 5, "type": f"{DOMAIN}/maintenance_done", "task": "filter", "undo": True})
    assert (await client.receive_json())["error"]["code"] == "not_found"

    # Datum in der Zukunft, unbekannte Aufgabe
    await client.send_json({"id": 6, "type": f"{DOMAIN}/maintenance_done", "task": "filter", "date": (today + timedelta(days=3)).isoformat()})
    assert (await client.receive_json())["error"]["code"] == "invalid"
    await client.send_json({"id": 7, "type": f"{DOMAIN}/maintenance_done", "task": "gibtsnicht"})
    assert (await client.receive_json())["error"]["code"] == "not_found"

    # an einem Datum erledigt; wird gespeichert
    day = (today - timedelta(days=2)).isoformat()
    await client.send_json({"id": 8, "type": f"{DOMAIN}/maintenance_done", "task": "rauch", "date": day})
    got = [await client.receive_json(), await client.receive_json()]
    assert next(m for m in got if m["id"] == 8)["result"]["maintenance"]["rauch"]["last"] == day
    await _tick(hass, 5)
    assert hass_storage[f"{DOMAIN}.wartung"]["data"]["tasks"]["rauch"]["last"] == day

    # Regel abgeschaltet → keine Meldung; Aufgabe gelöscht → Stand verworfen
    await client.send_json({"id": 9, "type": f"{DOMAIN}/save", "changes": aenderungen({"alerts": {"builtin": {"maintenance": False}}, "maintenance": {"tasks": [
        {"id": "filter", "title": "Lüftungsfilter", "interval": 6, "unit": "monate", "since": old}]}})})
    got = [await client.receive_json() for _ in range(3)]  # Ergebnis, Layout-Ereignis, Wartungs-Ereignis (rauch verworfen)
    assert any(m.get("event", {}).get("maintenance") == {} for m in got)
    await _tick(hass)
    assert "maint:filter" not in monitor._active
    assert "rauch" not in hass.data[DOMAIN]["maintenance"].data


async def test_erledigt_ohne_admin(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token) -> None:
    await _setup(hass)
    await hass.data[DOMAIN]["store"].async_save({"maintenance": {"tasks": [{"id": "kamin", "title": "Kaminkehrer", "interval": 1, "unit": "jahre"}]}})
    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/maintenance_done", "task": "kamin"})
    msg = await client.receive_json()
    assert msg["success"] and msg["result"]["maintenance"]["kamin"]["last"] == dt_util.now().date().isoformat()


async def test_batteriewechsel(hass: HomeAssistant, hass_ws_client) -> None:
    """Batterieseite: Wechsel je Gerät quittieren (batt:<entity_id>), bleibt beim Aufräumen der Aufgaben erhalten."""
    from custom_components.haus_visualisierung.backup import clean_maintenance

    await _setup(hass)
    hass.states.async_set("sensor.kueche_fenster_batterie", "12", {"device_class": "battery", "unit_of_measurement": "%"})
    client = await hass_ws_client(hass)
    today = dt_util.now().date().isoformat()
    await client.send_json({"id": 1, "type": f"{DOMAIN}/maintenance_done", "task": "batt:sensor.kueche_fenster_batterie"})
    msg = await client.receive_json()
    assert msg["success"] and msg["result"]["maintenance"]["batt:sensor.kueche_fenster_batterie"]["last"] == today
    # unbekanntes Gerät → Fehler
    await client.send_json({"id": 2, "type": f"{DOMAIN}/maintenance_done", "task": "batt:sensor.gibtsnicht"})
    assert (await client.receive_json())["error"]["code"] == "not_found"
    # Aufgaben speichern verwirft den Batteriewechsel nicht
    await hass.data[DOMAIN]["store"].async_save({"maintenance": {"tasks": [{"id": "kamin", "title": "Kaminkehrer", "interval": 1, "unit": "jahre"}]}})
    await hass.async_block_till_done()
    assert "batt:sensor.kueche_fenster_batterie" in hass.data[DOMAIN]["maintenance"].data
    # Sicherung: langer Schlüssel bleibt vollständig
    key = "batt:sensor." + "x" * 60
    assert key in clean_maintenance({key: {"history": [{"date": today, "by": "Tobias"}]}})
    # Rückgängig
    await client.send_json({"id": 3, "type": f"{DOMAIN}/maintenance_done", "task": "batt:sensor.kueche_fenster_batterie", "undo": True})
    assert (await client.receive_json())["result"]["maintenance"] == {}


async def test_betriebsstunden_erledigt(hass: HomeAssistant, hass_ws_client) -> None:
    monitor = await _setup(hass)
    client = await hass_ws_client(hass)
    hass.states.async_set("sensor.pumpe_h", "1720", {"unit_of_measurement": "h"})
    await hass.data[DOMAIN]["store"].async_patch([{"path": ["maintenance", "tasks"], "value": [
        {"id": "pumpe", "title": "Pumpe", "mode": "stunden", "sensor": "sensor.pumpe_h", "hours": 500, "since_hours": 1200}]}])
    await _tick(hass)
    assert monitor._active["maint:pumpe"].detail == "520 h gelaufen (alle 500 h)"
    await client.send_json({"id": 1, "type": f"{DOMAIN}/maintenance_done", "task": "pumpe"})
    res = await client.receive_json()
    assert res["result"]["maintenance"]["pumpe"]["hours"] == 1720 and res["result"]["maintenance"]["pumpe"]["history"][0]["hours"] == 1720
    await _tick(hass)
    assert "maint:pumpe" not in monitor._active
    hass.states.async_set("sensor.pumpe_h", "2230", {"unit_of_measurement": "h"})
    await _tick(hass, 31)  # Stundenzähler werden nicht beobachtet, sondern mit dem 30-s-Takt ausgewertet
    await _tick(hass)
    assert monitor._active["maint:pumpe"].detail == "510 h gelaufen (alle 500 h)"


async def test_cw300_filter(hass: HomeAssistant, hass_ws_client) -> None:
    from test_lueftung import _anlage

    ids = _anlage(hass, "Lueftung", "CW300")
    await _setup(hass)
    press = async_mock_service(hass, "button", "press")
    runtime = async_mock_service(hass, "lueftung_cw300", "set_filter_runtime")
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/maintenance_done", "task": "cw300"})
    res = await client.receive_json()
    assert res["success"] and res["result"]["maintenance"]["cw300"]["history"][0]["hours"] == 120.5
    await hass.async_block_till_done()
    assert [c.data["entity_id"] for c in press] == [ids["filter_zurucksetzen"]]
    # Rückgängig: Laufzeit an der Lüftung wiederherstellen (für genau diese Anlage)
    await client.send_json({"id": 2, "type": f"{DOMAIN}/maintenance_done", "task": "cw300", "undo": True})
    assert (await client.receive_json())["success"]
    await hass.async_block_till_done()
    entry = er.async_get(hass).async_get(ids["filter_laufzeit"]).config_entry_id
    assert [dict(c.data) for c in runtime] == [{"hours": 120.5, "config_entry_id": entry}]
    # Schalter aus → keine Aufgabe
    await hass.data[DOMAIN]["store"].async_patch([{"path": ["maintenance", "cw300"], "value": False}])
    await client.send_json({"id": 3, "type": f"{DOMAIN}/maintenance_done", "task": "cw300"})
    assert (await client.receive_json())["error"]["code"] == "not_found"
