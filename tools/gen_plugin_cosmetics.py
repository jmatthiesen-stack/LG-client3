"""Erzeugt plugin/src/main/resources/cosmetics.yml (Kosmetik-Boxen fuer die Anzeige auf dem Server)
aus launcher/cosmetics3d.py. Aufruf: python3 tools/gen_plugin_cosmetics.py"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "launcher"))
import cosmetics3d as c  # noqa: E402

items = {}
for it in c.CATALOG:
    m = c.MODELS.get(it["id"])
    if not m:
        continue
    if "sides" in m:
        boxes = [b for side in m["sides"].values() for b in side["boxes"]]
    else:
        boxes = m["boxes"]
    items[it["id"]] = {
        "name": it["name"].replace(" (animiert)", "").replace(" (3D)", ""),
        "group": it["slot"] or m["parent"],
        "parent": m["parent"],
        "color": list(m["color"]),
        "boxes": [[round(v, 2) for v in b] for b in boxes],
    }
out = ROOT / "plugin/src/main/resources/cosmetics.yml"
out.write_text("# AUTOMATISCH ERZEUGT von tools/gen_plugin_cosmetics.py\nitems: " + json.dumps(items, ensure_ascii=False) + "\n",
               encoding="utf-8")
print(len(items), "Kosmetik-Teile")
