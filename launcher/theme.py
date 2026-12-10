"""Farben und kleine Helfer fuer das Legenden-Insel-Design."""

THEMES = {
    "insel": {"name": "Insel-Nacht", "BG": "#0B1A2E", "PANEL": "#12263F", "PANEL_HI": "#1A3557", "HOVER": "#24497A",
              "AQUA": "#2DE2E6", "GOLD": "#F2B84B", "CREAM": "#F4F1E8", "CORAL": "#FF5A5F", "MUTED": "#8FA3BF",
              "SKY_TOP": "#060E1C", "SKY_BOTTOM": "#0E3A52", "SEA_TOP": "#0F5A73", "SEA_BOTTOM": "#061B2B",
              "ROCK": "#3A4A63", "GRASS": "#1F8F6B", "TREE": "#0F6B4F"},
    "daemmerung": {"name": "Daemmerung", "BG": "#1A1030", "PANEL": "#261845", "PANEL_HI": "#3A2766", "HOVER": "#4D3585",
                   "AQUA": "#FF8FD0", "GOLD": "#FFC857", "CREAM": "#F7EEFF", "CORAL": "#FF5A7A", "MUTED": "#A596C8",
                   "SKY_TOP": "#12082A", "SKY_BOTTOM": "#7A2E6E", "SEA_TOP": "#5A2A6E", "SEA_BOTTOM": "#1A0B33",
                   "ROCK": "#4B3A63", "GRASS": "#8A4FBF", "TREE": "#5B2F8F"},
    "wald": {"name": "Wald", "BG": "#0C1F17", "PANEL": "#12301F", "PANEL_HI": "#1B4A30", "HOVER": "#276843",
             "AQUA": "#7DF0A8", "GOLD": "#E8C15A", "CREAM": "#F1F4E8", "CORAL": "#FF6B5A", "MUTED": "#8FB3A0",
             "SKY_TOP": "#06140E", "SKY_BOTTOM": "#14452F", "SEA_TOP": "#13573E", "SEA_BOTTOM": "#06201A",
             "ROCK": "#4A4A3A", "GRASS": "#3FAF5A", "TREE": "#1F7A3A"},
}


def _selected() -> str:
    """Liest das gewaehlte Farbschema direkt aus der Konfiguration (wirkt nach Neustart)."""
    try:
        import json
        from backend import data_dir
        key = json.loads((data_dir() / "config.json").read_text(encoding="utf-8")).get("theme", "insel")
        return key if key in THEMES else "insel"
    except Exception:  # noqa: BLE001
        return "insel"


_T = THEMES[_selected()]
BG, PANEL, PANEL_HI, HOVER = _T["BG"], _T["PANEL"], _T["PANEL_HI"], _T["HOVER"]
AQUA, GOLD, CREAM, CORAL, MUTED = _T["AQUA"], _T["GOLD"], _T["CREAM"], _T["CORAL"], _T["MUTED"]
SKY_TOP, SKY_BOTTOM, SEA_TOP, SEA_BOTTOM = _T["SKY_TOP"], _T["SKY_BOTTOM"], _T["SEA_TOP"], _T["SEA_BOTTOM"]
ROCK, GRASS, TREE = _T["ROCK"], _T["GRASS"], _T["TREE"]


def _rgb(h: str):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def lerp(c1: str, c2: str, t: float) -> str:
    """Mischt zwei Hex-Farben (t=0 -> c1, t=1 -> c2)."""
    t = max(0.0, min(1.0, t))
    a, b = _rgb(c1), _rgb(c2)
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
