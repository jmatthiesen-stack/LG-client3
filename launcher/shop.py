"""Shop-Inhalte: Bundles und Creator-Bundles (nur bestehende Kosmetik-IDs)."""
import cosmetics3d

BUNDLES = [
    {"name": "Piraten-Bundle", "color": (150, 90, 40), "desc": "Ahoi! Fuer alle Seeraeuber der Insel.",
     "items": ["hat_pirate", "cape_pirate", "eyepatch", "pet_chick"]},
    {"name": "Drachen-Bundle", "color": (200, 50, 40), "desc": "Feuer und Fluegel - nur fuer Plus.",
     "items": ["wings_dragon", "cape_dragon", "horns_devil", "dragon"]},
    {"name": "Koenigs-Bundle", "color": (220, 170, 40), "desc": "Wie es sich fuer Hoheit gehoert.",
     "items": ["crown", "cape_royal", "royal", "mustache"]},
    {"name": "Himmels-Bundle", "color": (90, 170, 230), "desc": "Engel, Wolken und Heiligenschein.",
     "items": ["wings_angel", "halo", "cape_snow", "pet_ghost"]},
    {"name": "Ninja-Bundle", "color": (60, 60, 80), "desc": "Leise, schnell, unsichtbar.",
     "items": ["mask_ninja", "band_ninja", "cape_shadow", "ash"]},
    {"name": "Cyber-Bundle", "color": (40, 200, 140), "desc": "Matrix, Neon und Jetpack.",
     "items": ["visor", "cape_matrix", "jetpack", "lightning"]},
    {"name": "Winter-Bundle", "color": (170, 220, 245), "desc": "Schnee, Muetze und Zuckerstange.",
     "items": ["hat_santa", "cape_candy", "antlers", "snow"]},
    {"name": "Magier-Bundle", "color": (130, 80, 200), "desc": "Zauberhut und Funken.",
     "items": ["hat_wizard", "cape_galaxy", "magic", "pet_crystal"]},
]

CREATOR_BUNDLES = [
    {"name": "NormalGlue Edition", "creator": "NormalGlue48817", "color": (250, 204, 40),
     "desc": "Das Original-Set vom Legenden-Insel-Gruender.",
     "items": ["cape_legend", "crown", "royal", "band_gold"]},
    {"name": "Insel-Vibes", "creator": "NormalGlue48817", "color": (40, 190, 190),
     "desc": "Ozean, Palmen-Feeling und gute Laune.",
     "items": ["cape_ocean", "glasses", "hat_straw", "bubbles"]},
    {"name": "Nachtschicht", "creator": "Legenden Insel Team", "color": (90, 60, 170),
     "desc": "Fuer lange Naechte auf dem Server.",
     "items": ["cape_nebula", "galaxy", "visor", "glow"]},
    {"name": "Blumen-Power", "creator": "Legenden Insel Team", "color": (240, 130, 170),
     "desc": "Kirschblueten und Herzen.",
     "items": ["cape_sakura", "sakura", "bunny_ears", "hearts"]},
]

def _cat():
    return {c["id"]: c for c in cosmetics3d.CATALOG}


def name_of(item_id):
    c = _cat().get(item_id)
    return c["name"] if c else item_id
