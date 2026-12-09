"""Einkauf und Pinnwand: Einstellungen werden geprüft (Schalter, Art je To-do-Liste)."""
from custom_components.haus_visualisierung.store import sanitize


def test_standard() -> None:
    assert sanitize({})["listen"] == {"enabled": True, "page": True, "card": True, "header": True, "saver": True, "lists": {}}


def test_werte_geprueft() -> None:
    ls = sanitize({"listen": {
        "enabled": "ja", "card": False, "evil": 1,
        "lists": {"todo.einkauf": "shop", "todo.pinnwand": "board", "todo.aufgaben": "list", "todo.alt": "-",
                  "todo.falsch": "zettel", "calendar.familie": "list", "<script>": "shop"},
    }})["listen"]
    assert ls["enabled"] is True and ls["card"] is False and "evil" not in ls
    assert ls["lists"] == {"todo.einkauf": "shop", "todo.pinnwand": "board", "todo.aufgaben": "list", "todo.alt": "-"}
    assert sanitize({"listen": {"lists": "x"}})["listen"]["lists"] == {}
