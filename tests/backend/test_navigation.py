"""Handy-Navigation: feste Seiten unten (Layout nav_mobile) werden geprüft gespeichert (pytest tests/backend)."""
from custom_components.haus_visualisierung.store import sanitize


def test_nav_mobile_standard():
    assert sanitize({})["nav_mobile"] == {"count": 4, "pages": ["overview", "licht", "klima", "sicherheit"]}


def test_nav_mobile_grenzen_und_doppelte():
    out = sanitize({"nav_mobile": {"count": 12, "pages": ["alarme", "alarme", "klima", 3, "", "link:/solar-visualisierung", *[f"p{i}" for i in range(10)]], "foo": 1}})
    assert out["nav_mobile"]["count"] == 8
    assert out["nav_mobile"]["pages"][:3] == ["alarme", "klima", "link:/solar-visualisierung"]
    assert len(out["nav_mobile"]["pages"]) == 8
    assert "foo" not in out["nav_mobile"]
    assert sanitize({"nav_mobile": {"count": 1}})["nav_mobile"]["count"] == 4
    assert sanitize({"nav_mobile": {"count": True}})["nav_mobile"]["count"] == 4
    assert sanitize({"nav_mobile": {"count": "6"}})["nav_mobile"]["count"] == 4
