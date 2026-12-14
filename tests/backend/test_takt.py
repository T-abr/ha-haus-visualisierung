"""Gemeinsamer Takt (takt.py): ein Zeitgeber für alle, jeder n-te Schlag, Abmelden, Fehler isoliert."""
from homeassistant.core import HomeAssistant, callback
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.haus_visualisierung.takt import SCHLAG, takt


async def test_takt_gemeinsam(hass: HomeAssistant, freezer) -> None:
    t = takt(hass)
    assert takt(hass) is t and not t.laeuft
    jeder, zweiter, asyn = [], [], []

    @callback
    def _a(_now):
        jeder.append(1)

    @callback
    def _b(_now):
        zweiter.append(1)

    @callback
    def _kaputt(_now):
        raise RuntimeError("absichtlich")

    async def _c(_now):
        asyn.append(1)

    ab_a = t.anmelden(_a)
    ab_k = t.anmelden(_kaputt)
    ab_b = t.anmelden(_b, alle=2)
    ab_c = t.anmelden(_c)
    assert t.laeuft and t.anzahl == 4
    for _ in range(4):
        freezer.tick(SCHLAG)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    assert len(jeder) == 4 and len(zweiter) == 2 and len(asyn) == 4  # der kaputte hält die anderen nicht auf
    ab_a()
    ab_b()
    ab_c()
    assert t.laeuft  # der kaputte ist noch angemeldet
    ab_k()
    ab_k()  # doppelt abmelden schadet nicht
    assert not t.laeuft and t.anzahl == 0
