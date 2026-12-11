"""Erzeugt die Cape-Textur aus dem Server-Logo (assets/logo.png): Logo auf Vorder- und Rueckseite des Capes."""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
logo = Image.open(ROOT / "assets/logo.png").convert("RGBA")
cape = Image.new("RGBA", (64, 64), (11, 26, 46, 255))
small = logo.resize((10, 10), Image.NEAREST)
for ox in (1, 12):
    cape.paste(small, (ox, 3), small)
for d in ("mod", "mod26/src/main"):
    p = ROOT / d / "resources" if d == "mod26/src/main" else ROOT / "mod/src/main/resources"
    out = p / "assets/legendeninsel/textures/cosmetics"
    out.mkdir(parents=True, exist_ok=True)
    cape.save(out / "cape.png")
