"""Navigation: feste Seiten auf dem Handy (nav_mobile) und am Wandpanel (nav_wall) sowie Leiste am Computer (nav_desktop) werden geprüft gespeichert (pytest tests/backend)."""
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


def test_nav_desktop_standard_und_grenzen():
    assert sanitize({})["nav_desktop"] == {"order": [], "hidden": []}
    out = sanitize({"nav_desktop": {"order": ["klima", "klima", 3, "", "link:/protect"], "hidden": ["kalender", None], "foo": 1}})
    assert out["nav_desktop"] == {"order": ["klima", "link:/protect"], "hidden": ["kalender"]}
    assert sanitize({"nav_desktop": {"order": "klima"}})["nav_desktop"]["order"] == []


def test_nav_wall_standard_und_grenzen():
    assert sanitize({})["nav_wall"] == {"count": 6, "pages": ["overview", "licht", "klima", "sicherheit", "energie", "musik"]}
    out = sanitize({"nav_wall": {"count": 3, "pages": ["musik", "musik", "kalender"]}, "nav_mobile": {"count": 5}})
    assert out["nav_wall"] == {"count": 4, "pages": ["musik", "kalender"]}
    assert out["nav_mobile"]["count"] == 5
