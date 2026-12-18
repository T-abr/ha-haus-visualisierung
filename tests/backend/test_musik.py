"""Musik und Medien: Einstellungen, Erkennung (Music Assistant zuerst, Zwillinge), Klingel und Hausmodus, Befehl
``musik`` mit Favoriten, Seite und Kachel „Musik“ am Wanddisplay (pytest tests/backend)."""
import io

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service
from test_display import _attr
from test_push import _setup, _tick

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.display_musik import progress
from custom_components.haus_visualisierung.musik import _COVER, _FAV, _RING, accent, cover_key, players
from custom_components.haus_visualisierung.store import sanitize

MA_PLATFORM = "music_assistant"
# Pause, Lautstärke, Stumm, Zurück, Weiter, Medien abspielen, Play, Gruppen
FT = 1 | 4 | 8 | 16 | 32 | 512 | 16384 | 524288


def test_standard_und_pruefung() -> None:
    m = sanitize({})["musik"]
    assert m["enabled"] is True and m["ma_user"] == "" and m["bell"] == "leiser" and m["bell_vol"] == 10 and m["pause_modes"] == [] and m["favs"] == []
    m = sanitize({"musik": {
        "mini": False, "evil": 1, "ma_user": "  tobias ", "bell": "laut", "bell_vol": 99, "bell_s": 1, "pause_modes": ["abwesend", "quatsch", "urlaub"],
        "players": {"media_player.tv": "tv", "media_player.x": "radio", "light.y": "musik", "media_player.alt": "-"},
        "favs": [{"n": "Radio Bob", "id": "https://stream.example/bob.mp3", "t": "music"}, {"n": "ohne"}, "x",
                 {"id": "spotify:playlist:1", "t": "unsinn"}],
    }})["musik"]
    assert m["mini"] is False and "evil" not in m and m["ma_user"] == "tobias" and m["bell"] == "leiser" and m["bell_vol"] == 50 and m["bell_s"] == 10
    assert m["pause_modes"] == ["abwesend", "urlaub"]
    assert m["players"] == {"media_player.tv": "tv", "media_player.alt": "-"}
    assert m["favs"] == [{"n": "Radio Bob", "id": "https://stream.example/bob.mp3", "t": "music"},
                         {"n": "spotify:playlist:1", "id": "spotify:playlist:1", "t": "music"}]


def _player(hass, reg, platform, uid, obj, state, attrs, area=None):
    e = reg.async_get_or_create("media_player", platform, uid, suggested_object_id=obj)
    if area:
        reg.async_update_entity(e.entity_id, area_id=area)
    hass.states.async_set(e.entity_id, state, {"supported_features": FT, **attrs})
    return e.entity_id


def _house(hass: HomeAssistant) -> dict:
    areas = ar.async_get(hass)
    wohn, kueche = areas.async_create("Wohnzimmer").id, areas.async_create("Küche").id
    reg = er.async_get(hass)
    return {
        "areas": (wohn, kueche),
        # Sonos im Wohnzimmer und derselbe Player in Music Assistant (gleiche unique_id, ohne Raum)
        "sonos": _player(hass, reg, "sonos", "RINCON_1", "wohnzimmer", "playing", {"friendly_name": "Wohnzimmer"}, wohn),
        "ma": _player(hass, reg, MA_PLATFORM, "RINCON_1", "wohnzimmer_2", "playing",
                      {"friendly_name": "Wohnzimmer Player", "media_title": "Song", "media_artist": "Band", "volume_level": 0.4,
                       "entity_picture": "/api/media_player_proxy/media_player.wohnzimmer_2?token=abc&cache=1"}),
        # Küche: Cast und Music Assistant mit gleichem Namen
        "cast": _player(hass, reg, "cast", "uuid-kueche", "kueche", "idle", {"friendly_name": "Küche"}, kueche),
        "ma_k": _player(hass, reg, MA_PLATFORM, "kueche-ma", "kueche_2", "idle", {"friendly_name": "Küche", "volume_level": 0.2}),
        "tv": _player(hass, reg, "test", "tv", "fernseher", "on", {"friendly_name": "Fernseher", "device_class": "tv"}, wohn),
    }


async def test_erkennung(hass: HomeAssistant) -> None:
    H = _house(hass)
    wohn, kueche = H["areas"]
    rows = players(hass, {"musik": {}})
    by = {r["eid"]: r for r in rows}
    # Zwillinge fallen weg, Music Assistant übernimmt den Raum; Fernseher zuletzt
    assert [r["eid"] for r in rows] == [H["ma_k"], H["ma"], H["tv"]]
    assert by[H["ma"]] == {"eid": H["ma"], "name": "Wohnzimmer Player", "kind": "musik", "ma": True, "area": wohn, "mid": "RINCON_1"}
    assert "mid" not in by[H["tv"]] and not any(r.get("grp") for r in rows)
    assert by[H["ma_k"]]["area"] == kueche and by[H["tv"]]["kind"] == "tv"
    # ausdrücklich eingetragen: Zwilling bleibt; „-“ blendet aus; ausgeschaltet: nichts
    rows = players(hass, {"musik": {"players": {H["sonos"]: "musik", H["tv"]: "-"}}})
    assert {r["eid"] for r in rows} == {H["ma_k"], H["ma"], H["sonos"]}
    assert players(hass, {"musik": {"enabled": False}}) == []
    assert cover_key(hass.states.get(H["ma"])) and not cover_key(hass.states.get(H["cast"]))


async def test_klingel_und_hausmodus(hass: HomeAssistant) -> None:
    H = _house(hass)
    vol = async_mock_service(hass, "media_player", "volume_set")
    pause = async_mock_service(hass, "media_player", "media_pause")
    stop = async_mock_service(hass, "media_player", "media_stop")
    play = async_mock_service(hass, "media_player", "media_play")
    await _setup(hass)
    _RING["prev"].clear()
    store = hass.data[DOMAIN]["store"]
    hass.states.async_set("binary_sensor.klingel", "off", {"device_class": "sound", "friendly_name": "Klingel"})
    await store.async_save({"doorbell": {"entity": "binary_sensor.klingel"}, "musik": {"bell_vol": 5, "bell_s": 30}})
    hass.states.async_set("binary_sensor.klingel", "on", {"device_class": "sound", "friendly_name": "Klingel"})
    await hass.async_block_till_done()
    assert [c.data for c in vol] == [{"entity_id": H["ma"], "volume_level": 0.05}]
    hass.states.async_set("binary_sensor.klingel", "off", {"device_class": "sound", "friendly_name": "Klingel"})
    await _tick(hass, 31)
    assert vol[-1].data == {"entity_id": H["ma"], "volume_level": 0.4}  # wieder wie vorher
    # pausieren statt leiser, danach weiter
    await store.async_save({**store.data, "musik": {"bell": "pause", "bell_s": 20}})
    hass.states.async_set("binary_sensor.klingel", "on", {"device_class": "sound", "friendly_name": "Klingel"})
    await hass.async_block_till_done()
    assert [c.data for c in pause] == [{"entity_id": H["ma"]}]
    hass.states.async_set(H["ma"], "paused", {**hass.states.get(H["ma"]).attributes})
    await _tick(hass, 21)
    assert [c.data for c in play] == [{"entity_id": H["ma"]}]
    # Hausmodus: nur in den gewählten Modi pausieren (Fernseher ohne Pause → stoppen)
    hass.states.async_set(H["ma"], "playing", {**hass.states.get(H["ma"]).attributes})
    hass.states.async_set(H["tv"], "playing", {"friendly_name": "Fernseher", "device_class": "tv", "supported_features": 4096})
    pause.clear()
    house = hass.data[DOMAIN]["monitor"].house
    house.set_mode("nacht")
    await hass.async_block_till_done()
    assert pause == []
    await store.async_save({**store.data, "musik": {"pause_modes": ["abwesend"]}})
    house.set_mode("abwesend")
    await hass.async_block_till_done()
    assert [c.data for c in pause] == [{"entity_id": H["ma"]}] and [c.data for c in stop] == [{"entity_id": H["tv"]}]


async def test_befehl_musik_mit_favoriten(hass: HomeAssistant, hass_ws_client) -> None:
    H = _house(hass)
    ma = MockConfigEntry(domain=MA_PLATFORM, title="Music Assistant")
    ma.add_to_hass(hass)
    ma.mock_state(hass, ConfigEntryState.LOADED)
    lib = async_mock_service(hass, MA_PLATFORM, "get_library", supports_response=SupportsResponse.ONLY,
                             response={"items": [{"name": "Radio Bob", "uri": "library://radio/1", "media_type": "radio", "image": "http://ma/bob.jpg"},
                                                 {"name": "kaputt"}]})
    await _setup(hass)
    _FAV.update(at=0.0, items=[], task=None)
    store = hass.data[DOMAIN]["store"]
    await store.async_save({"musik": {"favs": [{"n": "Bob", "id": "https://bob/stream.mp3", "t": "music"}]}})
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": f"{DOMAIN}/musik"})
    res = (await ws.receive_json())["result"]
    assert [p["eid"] for p in res["players"]] == [H["ma_k"], H["ma"], H["tv"]]
    assert {c.data["media_type"] for c in lib} == {"radio", "playlist", "album", "artist", "track", "podcast"}
    assert lib[0].data["favorite"] is True
    assert res["favs"][0] == {"n": "Radio Bob", "id": "library://radio/1", "t": "radio", "q": "ma", "bild": "http://ma/bob.jpg"}
    assert res["favs"][-1] == {"n": "Bob", "id": "https://bob/stream.mp3", "t": "music", "q": "ha", "bild": ""}
    assert len(res["favs"]) == 7  # je Art ein Radio Bob (Mock) + eigener
    # Zwischenspeicher: kein neuer Abruf ohne „neu“
    n = len(lib)
    await ws.send_json({"id": 2, "type": f"{DOMAIN}/musik"})
    await ws.receive_json()
    assert len(lib) == n
    assert "username" not in lib[0].data and res["fav_info"] == {"ma": True, "n": 6, "user": ""}
    ma.mock_state(hass, ConfigEntryState.NOT_LOADED)  # sonst lädt das Aufräumen die echte Integration


async def test_favoriten_eines_benutzers_und_gruppen_player(hass: HomeAssistant, hass_ws_client) -> None:
    """Music Assistant ab 2.7: Favoriten je Benutzer (``username``); Gruppen-Player bekommen ``grp``."""
    H = _house(hass)
    grp = _player(hass, er.async_get(hass), MA_PLATFORM, "ugp_erdgeschoss", "erdgeschoss", "playing",
                  {"friendly_name": "Erdgeschoss", "mass_player_type": "group", "group_members": [H["ma"], H["ma_k"]]})
    ma = MockConfigEntry(domain=MA_PLATFORM, title="Music Assistant")
    ma.add_to_hass(hass)
    ma.mock_state(hass, ConfigEntryState.LOADED)
    lib = async_mock_service(hass, MA_PLATFORM, "get_library", supports_response=SupportsResponse.ONLY, response={"items": []})
    await _setup(hass)
    _FAV.update(at=0.0, items=[], task=None)
    store = hass.data[DOMAIN]["store"]
    await store.async_save({"musik": {"ma_user": "tobias"}})
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": f"{DOMAIN}/musik"})
    res = (await ws.receive_json())["result"]
    assert lib and all(c.data["username"] == "tobias" for c in lib)
    assert res["favs"] == [] and res["fav_info"] == {"ma": True, "n": 0, "user": "tobias"}
    by = {r["eid"]: r for r in res["players"]}
    assert by[grp]["grp"] is True and by[grp]["mid"] == "ugp_erdgeschoss"
    # anderer Benutzer: sofort neu abfragen statt den Zwischenspeicher zu nehmen
    n = len(lib)
    await store.async_save({"musik": {"ma_user": "anna"}})
    await ws.send_json({"id": 2, "type": f"{DOMAIN}/musik"})
    await ws.receive_json()
    assert len(lib) > n and lib[-1].data["username"] == "anna"
    ma.mock_state(hass, ConfigEntryState.NOT_LOADED)


async def test_favoriten_ohne_geladenes_music_assistant(hass: HomeAssistant, hass_ws_client) -> None:
    """Music Assistant lädt nach der Visualisierung: die leere Liste wird nicht zwischengespeichert."""
    _house(hass)
    ma = MockConfigEntry(domain=MA_PLATFORM, title="Music Assistant")
    ma.add_to_hass(hass)
    ma.mock_state(hass, ConfigEntryState.SETUP_RETRY)  # Music Assistant wartet noch auf seinen Server
    lib = async_mock_service(hass, MA_PLATFORM, "get_library", supports_response=SupportsResponse.ONLY,
                             response={"items": [{"name": "Lieblingssong", "uri": "library://track/7", "media_type": "track", "image": None}]})
    await _setup(hass)
    _FAV.update(at=0.0, items=[], task=None)
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": f"{DOMAIN}/musik"})
    assert (await ws.receive_json())["result"]["favs"] == [] and lib == []
    ma.mock_state(hass, ConfigEntryState.LOADED)
    await ws.send_json({"id": 2, "type": f"{DOMAIN}/musik"})
    favs = (await ws.receive_json())["result"]["favs"]
    assert {"n": "Lieblingssong", "id": "library://track/7", "t": "track", "q": "ma", "bild": ""} in favs
    ma.mock_state(hass, ConfigEntryState.NOT_LOADED)


class _Ent:
    """Mediaplayer-Entität: Zugangsschlüssel nur an der Entität (kein Attribut), Cover als PNG."""

    access_token = "abc"

    async def async_get_media_image(self):
        from PIL import Image

        b = io.BytesIO()
        Image.new("RGB", (600, 500), (200, 30, 30)).save(b, "PNG")
        return b.getvalue(), "image/png"


class _Comp:
    def get_entity(self, eid):
        return _Ent()


async def test_display_musik(hass: HomeAssistant) -> None:
    H = _house(hass)
    hass.data["media_player"] = _Comp()
    wohn, kueche = H["areas"]
    pp = async_mock_service(hass, "media_player", "media_play_pause")
    nxt = async_mock_service(hass, "media_player", "media_next_track")
    vol = async_mock_service(hass, "media_player", "volume_set")
    play_media = async_mock_service(hass, "media_player", "play_media")
    await _setup(hass)
    _FAV.update(at=1e12, items=[{"n": "Radio Bob", "id": "library://radio/1", "t": "radio", "q": "ma", "bild": ""}], task=None)
    store = hass.data[DOMAIN]["store"]
    await store.async_save({"musik": {"favs": [{"n": "Bob", "id": "https://bob/stream.mp3", "t": "music"}]},
                            "displays": [{"name": "Flur", "pages": ["musik"], "tiles": ["musik", "entity:" + H["ma_k"]], "area": kueche}]})
    await _tick(hass)
    await _tick(hass)
    eid = "sensor.haus_display_flur"
    mu = _attr(hass, eid, "musik")
    # läuft woanders, aber nichts in der Küche → der laufende Player
    assert mu["n"] == "Wohnzimmer Player" and mu["r"] == "Wohnzimmer" and mu["t"] == "Song" and mu["s"] == "Band"
    assert mu["play"] is True and mu["vol"] == 40 and mu["knoepfe"] == 7 and mu["mehr"] == 1 and mu["z"] == "spielt"
    assert mu["f"] == [["Radio Bob", "musik:fav:0"], ["Bob", "musik:fav:1"]]
    assert mu["bild"].endswith(f"/api/haus_visualisierung/cover/{H['ma']}?token=abc&c={cover_key(hass.states.get(H['ma']))}")
    # Blatt mit allen Playern (Bits: 1 spielt, 4 gewählt), Fortschritt unbekannt, Farbe erst nach dem Cover
    assert [p[1] for p in mu["pl"]] == [f"musik:wahl:{H['ma_k']}", f"musik:wahl:{H['ma']}"]
    assert mu["pl"][1][3] == 5 and mu["pl"][1][2] == "Wohnzimmer · Song" and mu["pl"][0][3] == 0
    assert mu["pos"] == -1 and mu["dur"] == -1 and mu["farbe"] == ""
    tiles = _attr(hass, eid, "kacheln")
    assert tiles[0]["k"] == "musik" and tiles[0]["v"] == "Song" and tiles[0]["a"] is True and tiles[0]["w"] == 40 and tiles[0]["wa"] == "vol"
    assert tiles[1]["v"] == "bereit" and tiles[1]["wa"] == "vol" and tiles[1]["w"] == 20

    async def tap(ziel: str) -> None:
        await hass.services.async_call(DOMAIN, "display_tap", {"display": "flur", "ziel": ziel}, blocking=True)
        await _tick(hass)

    await tap("musik:play")
    await tap("musik:weiter")
    await tap("musik:vol:25")
    assert pp[-1].data == {"entity_id": H["ma"]} and nxt[-1].data == {"entity_id": H["ma"]}
    assert vol[-1].data == {"entity_id": H["ma"], "volume_level": 0.25}
    hass.states.async_set(H["ma"], "playing", {**hass.states.get(H["ma"]).attributes, "volume_level": 0.25})
    await tap("musik:lauter")
    assert vol[-1].data == {"entity_id": H["ma"], "volume_level": 0.27}
    await tap("musik:leiser")
    assert vol[-1].data == {"entity_id": H["ma"], "volume_level": 0.23}
    await tap("musik:fav:1")
    assert play_media[-1].data == {"entity_id": H["ma"], "media_content_id": "https://bob/stream.mp3", "media_content_type": "music"}
    # Favorit aus Music Assistant: für den Benutzer, aus dessen Bibliothek er stammt (das Display hat keinen HA-Benutzer)
    ma_play = async_mock_service(hass, MA_PLATFORM, "play_media")
    await tap("musik:fav:0")
    assert ma_play[-1].data == {"entity_id": H["ma"], "media_id": "library://radio/1", "media_type": "radio"}
    await store.async_save({**store.data, "musik": {**store.data["musik"], "ma_user": "tobias"}})
    _FAV.update(at=1e12, items=[{"n": "Radio Bob", "id": "library://radio/1", "t": "radio", "q": "ma", "bild": ""}], task=None, user="tobias")
    await _tick(hass)
    await tap("musik:fav:0")
    assert ma_play[-1].data == {"entity_id": H["ma"], "media_id": "library://radio/1", "media_type": "radio", "username": "tobias"}
    await tap("kachel:0")
    await tap("wert:kachel:0:60")
    assert len(pp) == 2 and vol[-1].data == {"entity_id": H["ma"], "volume_level": 0.6}
    await tap("wert:kachel:1:30")
    assert vol[-1].data == {"entity_id": H["ma_k"], "volume_level": 0.3}
    # anderer Player
    await tap("musik:wechseln")
    assert _attr(hass, eid, "musik")["n"] == "Küche"
    await tap(f"musik:wahl:{H['ma']}")
    assert _attr(hass, eid, "musik")["n"] == "Wohnzimmer Player"
    await tap("musik:wahl:media_player.gibts_nicht")
    assert _attr(hass, eid, "musik")["n"] == "Wohnzimmer Player"
    # Akzentfarbe aus dem zwischengespeicherten Cover
    st = hass.states.get(H["ma"])
    _COVER[H["ma"]] = (cover_key(st), b"", "#40a0ff")
    hass.states.async_set(H["ma"], "paused", {**st.attributes, "media_title": "Song 2"})
    await _tick(hass)
    assert _attr(hass, eid, "musik")["farbe"] == "#40a0ff"
    _COVER.clear()
    await store.async_save({**store.data, "musik": {"enabled": False}})
    await _tick(hass)
    assert _attr(hass, eid, "musik")["leer"] == "Kein Player gefunden"


def test_akzentfarbe() -> None:
    from PIL import Image

    rot = Image.new("RGB", (220, 220), (180, 20, 30))
    farbe = accent(rot)
    r, g, b = (int(farbe[i:i + 2], 16) for i in (1, 3, 5))
    assert r > 200 and r > g + 60 and r > b + 60
    assert accent(Image.new("RGB", (220, 220), (90, 90, 90))) == ""
    # wenig Farbe auf Grau: der farbige Teil gewinnt, solange er nicht winzig ist
    bild = Image.new("RGB", (220, 220), (30, 30, 30))
    bild.paste((20, 60, 200), (0, 0, 220, 60))
    assert accent(bild).startswith("#") and int(accent(bild)[5:7], 16) > 200


def test_fortschritt(hass: HomeAssistant) -> None:
    from datetime import timedelta

    from homeassistant.util import dt as dt_util

    assert progress(None) == (-1, -1)
    hass.states.async_set("media_player.x", "paused", {"media_duration": 200, "media_position": 50,
                                                       "media_position_updated_at": dt_util.utcnow() - timedelta(seconds=30)})
    assert progress(hass.states.get("media_player.x")) == (50, 200)
    hass.states.async_set("media_player.x", "playing", {"media_duration": 200, "media_position": 50,
                                                        "media_position_updated_at": dt_util.utcnow() - timedelta(seconds=30)})
    assert progress(hass.states.get("media_player.x")) == (80, 200)
    hass.states.async_set("media_player.x", "playing", {"media_duration": 200, "media_position": 190,
                                                        "media_position_updated_at": dt_util.utcnow() - timedelta(seconds=30)})
    assert progress(hass.states.get("media_player.x")) == (200, 200)
    hass.states.async_set("media_player.x", "playing", {"media_title": "Radio"})
    assert progress(hass.states.get("media_player.x")) == (-1, -1)


async def test_cover_fuers_display(hass: HomeAssistant, hass_client_no_auth) -> None:
    """Cover-Adresse mit dem Schlüssel der Entität (Mediaplayer haben kein Attribut access_token): JPEG 220 × 220."""
    from PIL import Image

    await _setup(hass)
    hass.data["media_player"] = _Comp()
    hass.states.async_set("media_player.x", "playing", {"entity_picture": "/api/media_player_proxy/media_player.x?token=abc&cache=1"})
    c = await hass_client_no_auth()
    assert (await c.get("/api/haus_visualisierung/cover/media_player.x?token=falsch")).status == 401
    r = await c.get("/api/haus_visualisierung/cover/media_player.x?token=abc&c=1")
    assert r.status == 200 and r.headers["Content-Type"] == "image/jpeg"
    assert Image.open(io.BytesIO(await r.read())).size == (220, 220)
    _COVER.clear()
