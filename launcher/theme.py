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
    "modern": {"name": "Modern (neu)", "BG": "#0D0E13", "PANEL": "#14161E", "PANEL_HI": "#1E212D", "HOVER": "#2C3042",
               "AQUA": "#8B7CFF", "GOLD": "#FFB84D", "CREAM": "#F1F2F8", "CORAL": "#FF5C7A", "MUTED": "#8A8FA6",
               "SKY_TOP": "#08090D", "SKY_BOTTOM": "#1D1B3A", "SEA_TOP": "#2A2760", "SEA_BOTTOM": "#0B0B1A",
               "ROCK": "#3A3C52", "GRASS": "#5B4FD6", "TREE": "#3E3499"},
    "lava": {"name": "Lava", "BG": "#1A0B0B", "PANEL": "#2A1212", "PANEL_HI": "#431B1B", "HOVER": "#612727",
             "AQUA": "#FF7A3D", "GOLD": "#FFD166", "CREAM": "#FFF1E8", "CORAL": "#FF4D5E", "MUTED": "#C79A90",
             "SKY_TOP": "#140505", "SKY_BOTTOM": "#6B1F12", "SEA_TOP": "#7A2A12", "SEA_BOTTOM": "#240A06",
             "ROCK": "#5A3A32", "GRASS": "#B5472A", "TREE": "#7A2A18"},
    "eis": {"name": "Eis", "BG": "#0B1822", "PANEL": "#132A3A", "PANEL_HI": "#1D4259", "HOVER": "#2A5E7E",
            "AQUA": "#8FE3FF", "GOLD": "#E6F4FF", "CREAM": "#F2FAFF", "CORAL": "#FF6B8A", "MUTED": "#8FB0C4",
            "SKY_TOP": "#08131C", "SKY_BOTTOM": "#1F5F80", "SEA_TOP": "#2A7DA0", "SEA_BOTTOM": "#0A2433",
            "ROCK": "#4A6375", "GRASS": "#6BB8D6", "TREE": "#3C8DB0"},
    "mitternacht": {"name": "Mitternacht (dunkel)", "BG": "#05070B", "PANEL": "#0D1117", "PANEL_HI": "#161C26",
                    "HOVER": "#222B3A", "AQUA": "#58A6FF", "GOLD": "#F2CC60", "CREAM": "#E6EDF3",
                    "CORAL": "#FF7B72", "MUTED": "#7D8590", "SKY_TOP": "#020305", "SKY_BOTTOM": "#0D1B2E",
                    "SEA_TOP": "#0F2A44", "SEA_BOTTOM": "#03070C", "ROCK": "#30363D", "GRASS": "#2EA043",
                    "TREE": "#196C2E"},
}


def _valid_hex(v) -> bool:
    import re
    return isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v) is not None


def _config() -> dict:
    try:
        import json
        from backend import data_dir
        return json.loads((data_dir() / "config.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def _selected() -> str:
    """Liest das gewaehlte Farbschema direkt aus der Konfiguration (wirkt nach Neustart)."""
    try:
        import json
        from backend import data_dir
        raw = json.loads((data_dir() / "config.json").read_text(encoding="utf-8"))
        key = raw.get("theme", "insel")
        if raw.get("design", 1) < 2 and key == "insel":   # einmalige Umstellung auf das neue Design
            key = "modern"
        return key if key in THEMES else "modern"
    except Exception:  # noqa: BLE001
        return "modern"


_T = dict(THEMES[_selected()])
_cfg = _config()
if _valid_hex(_cfg.get("accent")):       # eigene Akzentfarben ueberschreiben das Farbschema
    _T["AQUA"] = _cfg["accent"]
if _valid_hex(_cfg.get("accent2")):
    _T["GOLD"] = _cfg["accent2"]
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
