"""Durchsage: Einstellungen, Ziele je Raum, Text über die Sprachausgabe, Aufnahme, Lautstärke, Auslieferung (pytest tests/backend)."""
import io
import struct
import wave
from datetime import timedelta
from unittest.mock import patch

from homeassistant.components import media_source
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service
from test_push import _setup

from custom_components.haus_visualisierung import durchsage as ds
from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.store import sanitize

FT = 1 | 4 | 512  # Pause, Lautstärke, Medien abspielen
TON = struct.pack("<h", 1000) * ds.RATE  # 1 s


def _player(hass, platform, uid, obj, name, area=None, state="idle", **attrs):
    reg = er.async_get(hass)
    e = reg.async_get_or_create("media_player", platform, uid, suggested_object_id=obj)
    if area:
        reg.async_update_entity(e.entity_id, area_id=area)
    hass.states.async_set(e.entity_id, state, {"supported_features": FT, "friendly_name": name, "volume_level": 0.2, **attrs})
    return e.entity_id


def _haus(hass):
    areas = ar.async_get(hass)
    wohn, kueche = areas.async_create("Wohnzimmer").id, areas.async_create("Küche").id
    return {"wohn": wohn, "kueche": kueche,
            "ma": _player(hass, "music_assistant", "a", "wohnzimmer", "Wohnzimmer", wohn, "playing"),
            "sonos": _player(hass, "sonos", "b", "kueche", "Küche", kueche),
            "cast": _player(hass, "cast", "c", "kueche_box", "Box", kueche),
            "frei": _player(hass, "cast", "d", "garten", "Garten", None, "unavailable"),
            "gruppe": _player(hass, "music_assistant", "g", "alle", "Alle Player", None, mass_player_type="group"),
            "echo": _player(hass, "alexa_media", "e", "echo", "Echo", wohn),
            "tv": _player(hass, "cast", "t", "tv", "TV", wohn, device_class="tv")}


def test_einstellungen() -> None:
    d = sanitize({})["durchsage"]
    assert d["enabled"] and d["vol"] == 40 and d["gong"] and d["nacht"] and d["tts"] == "" and d["texte"][0] == "Essen ist fertig"
    d = sanitize({"durchsage": {"vol": 1, "tts": "light.x", "gong": "ja", "nacht": False, "evil": 1, "texte": [" Los ", "", None, 3, "x" * 200]}})["durchsage"]
    assert d["vol"] == 5 and d["tts"] == "" and d["gong"] is True and d["nacht"] is False and "evil" not in d
    assert d["texte"] == ["Los", "x" * 120]
    assert sanitize({"durchsage": {"tts": "tts.piper", "texte": []}})["durchsage"] == {**sanitize({})["durchsage"], "tts": "tts.piper", "texte": []}


def test_ton() -> None:
    assert ds.pcm(ds.wav(TON)) == TON
    # ffmpeg schreibt in eine Pipe ohne Längen und mit Zusatzblock
    fmt = b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, ds.RATE, ds.RATE * 2, 2, 16)
    assert ds.pcm(b"RIFF\xff\xff\xff\xffWAVE" + fmt + b"LIST" + struct.pack("<I", 3) + b"abc\0" + b"data\xff\xff\xff\xff" + TON) == TON
    for kaputt in (b"", b"RIFF", b"ID3" + bytes(50), ds.wav(TON)[:30], ds.wav(b""), ds.wav(TON).replace(struct.pack("<I", ds.RATE), struct.pack("<I", 8000), 1)):
        assert ds.pcm(kaputt) is None
    data, dauer = ds._mische(TON, True)
    with wave.open(io.BytesIO(data)) as w:
        assert w.getframerate() == ds.RATE and abs(w.getnframes() / ds.RATE - dauer) < 0.01 and 2.6 < dauer < 2.8
    assert max(abs(x) for x in struct.unpack(f"<{len(ds.gong()) // 2}h", ds.gong())) < 32000


async def test_ziele(hass: HomeAssistant) -> None:
    e = _haus(hass)
    z = ds.ziele(hass, sanitize({}))
    assert [(x["name"], x["ok"]) for x in z] == [("Garten", False), ("Küche", True), ("Wohnzimmer", True)]
    assert set(z[1]["eids"]) == {e["sonos"], e["cast"]} and z[2]["eids"] == [e["ma"]]
    assert ds.ziele(hass, sanitize({"musik": {"enabled": False}})) == []


async def test_text_lautstaerke_und_fehler(hass: HomeAssistant, hass_ws_client, hass_client, hass_client_no_auth) -> None:
    await _setup(hass)
    assert await async_setup_component(hass, "media_source", {})
    e = _haus(hass)
    play, vol = async_mock_service(hass, "media_player", "play_media"), async_mock_service(hass, "media_player", "volume_set")
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id({"type": f"{DOMAIN}/durchsage_ziele"})
    res = (await ws.receive_json())["result"]
    assert res["tts"] is False and len(res["ziele"]) == 3
    await ws.send_json_auto_id({"type": f"{DOMAIN}/durchsage", "eids": [e["ma"]], "text": "Hallo"})
    err = await ws.receive_json()
    assert not err["success"] and "Sprachausgabe" in err["error"]["message"]

    async def vorlesen(_h, _l, text):
        assert text == "Essen ist fertig"
        return TON, "wav"
    with patch.object(ds, "async_vorlesen", vorlesen):
        await ws.send_json_auto_id({"type": f"{DOMAIN}/durchsage", "eids": [e["ma"], e["sonos"], e["cast"], e["frei"], e["tv"], "light.x"], "text": " Essen  ist fertig "})
        assert (await ws.receive_json())["result"] == {"ok": 3, "fehler": ["Garten"]}
    by = {c.data["entity_id"][0] if isinstance(c.data["entity_id"], list) else c.data["entity_id"]: c.data for c in play}
    assert set(by) == {e["ma"], e["sonos"], e["cast"]} and all(d["announce"] for d in by.values())
    assert by[e["ma"]]["extra"] == {"announce_volume": 40, "use_pre_announce": False} and by[e["sonos"]]["extra"] == {"volume": 40}
    # nur der Player ohne eigene Durchsage-Lautstärke wird gestellt und danach zurückgesetzt
    assert [(c.data["entity_id"], c.data["volume_level"]) for c in vol] == [(e["cast"], 0.4)]
    mid = by[e["ma"]]["media_content_id"]
    url = (await media_source.async_resolve_media(hass, mid, None)).url
    r = await (await hass_client()).get(url)
    assert r.status == 200 and r.headers["Content-Type"] == "audio/wav" and len(ds.pcm(await r.read())) > len(TON) * 2
    assert (await (await hass_client_no_auth()).get(url)).status == 401
    hass.states.async_set(e["cast"], "playing", {"supported_features": FT, "volume_level": 0.4})
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=30))
    await hass.async_block_till_done()
    assert [c.data["volume_level"] for c in vol] == [0.4, 0.2] and not ds._RUECK
    # nach Ablauf ist die Datei weg
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=ds.CLIP_TTL + 5))
    await hass.async_block_till_done()
    assert (await (await hass_client()).get(url)).status == 404


async def test_zweite_durchsage_behaelt_lautstaerke(hass: HomeAssistant) -> None:
    e = _haus(hass)
    vol = async_mock_service(hass, "media_player", "volume_set")
    ds._zurueck(hass, e["cast"], 20, 5)
    ds._zurueck(hass, e["cast"], 40, 5)  # Lautstärke steht schon auf der Durchsage
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=10))
    await hass.async_block_till_done()
    assert [c.data["volume_level"] for c in vol] == [0.2]


async def test_aufnahme(hass: HomeAssistant, hass_ws_client, hass_client, hass_client_no_auth) -> None:
    await _setup(hass)
    e = _haus(hass)
    play = async_mock_service(hass, "media_player", "play_media")
    c = await hass_client()
    assert (await (await hass_client_no_auth()).post(ds.URL, data=ds.wav(TON))).status == 401
    assert (await c.post(ds.URL, data=b"kein ton")).status == 400
    assert (await c.post(ds.URL, data=bytes(ds.MAX_BYTES + 1))).status == 413
    clip = (await (await c.post(ds.URL, data=ds.wav(TON))).json())["clip"]
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id({"type": f"{DOMAIN}/durchsage", "eids": [e["ma"]], "clip": clip})
    assert (await ws.receive_json())["result"] == {"ok": 1, "fehler": []} and len(play) == 1 and clip not in play[0].data["media_content_id"]
    await ws.send_json_auto_id({"type": f"{DOMAIN}/durchsage", "eids": [e["ma"]], "clip": "../../etc/passwd"})
    assert "abgelaufen" in (await ws.receive_json())["error"]["message"]
    hass.data[DOMAIN]["store"].data["durchsage"]["enabled"] = False
    assert (await c.post(ds.URL, data=ds.wav(TON))).status == 403


async def test_fehler_des_players(hass: HomeAssistant) -> None:
    e = _haus(hass)

    async def kaputt(_call):
        raise HomeAssistantError("nein")
    hass.services.async_register("media_player", "play_media", kaputt)
    with patch.object(ds, "async_vorlesen", return_value=(TON, "wav")):
        assert await ds.async_durchsage(hass, sanitize({}), [e["ma"]], "Hallo") == {"ok": 0, "fehler": ["Wohnzimmer"]}


async def test_vorlesen_mit_echter_tts_komponente(hass: HomeAssistant, tmp_path) -> None:
    """Sprache passend zu Home Assistant; WAV mit Gong, ohne Umwandlung das MP3 der Sprachausgabe."""
    from homeassistant.components import tts
    from homeassistant.components.tts import TextToSpeechEntity
    gerufen = []

    class Stimme(TextToSpeechEntity):
        _attr_name = "Probe"
        _attr_supported_languages = ["en-US", "de-AT", "de-DE"]
        _attr_default_language = "en-US"

        def get_tts_audio(self, message, language, options):
            gerufen.append((message, language))
            return "mp3", b"MP3-TON"

    hass.config.language = "de"
    hass.config.config_dir = str(tmp_path)  # Zwischenspeicher der Sprachausgabe
    assert await async_setup_component(hass, "tts", {})
    await hass.data[tts.DATA_COMPONENT].async_add_entities([Stimme()])
    await hass.async_block_till_done()
    L = sanitize({})
    eid = ds.stimme(hass, L)
    assert eid.startswith("tts.")

    async def wandeln(*a, **k):
        quelle = k.get("audio_input") or a[2]
        assert b"".join([x async for x in quelle]) == b"MP3-TON"
        yield ds.wav(TON)
    with patch.object(tts, "_async_convert_audio", wandeln):
        assert await ds.async_vorlesen(hass, L, "Essen") == (TON, "wav")
    assert gerufen[-1] == ("Essen", "de-DE")

    async def kein_ffmpeg(*_a, **_k):
        raise HomeAssistantError("ffmpeg fehlt")
        yield b""
    with patch.object(tts, "_async_convert_audio", kein_ffmpeg):
        assert await ds.async_vorlesen(hass, L, "Runter") == (b"MP3-TON", "mp3")
