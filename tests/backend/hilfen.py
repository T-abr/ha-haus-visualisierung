"""Gemeinsame Hilfen der Backend-Tests."""


def aenderungen(layout: dict) -> list[dict]:
    """Einstellungen als ``changes`` für ``haus_visualisierung/save`` (je Schlüssel der obersten Ebene ein Eintrag)."""
    return [{"path": [k], "value": v} for k, v in layout.items()]
