"""Schreibt die Bundle-Liste fuer den Shop im Spiel (aus launcher/shop.py): python3 tools/gen_bundles.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "launcher"))
import shop  # noqa: E402


def j(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


rows = []
for b in shop.BUNDLES + shop.CREATOR_BUNDLES:
    r, g, bl = b["color"]
    rows.append(f'        new Bundle({j(b["name"])}, {j(b.get("creator", ""))}, {j(b["desc"])}, '
                f'0xFF{r:02X}{g:02X}{bl:02X}, {", ".join(j(i) for i in b["items"])}),')
out = f'''package de.legendeninsel.modules;

import java.util.List;

/** Bundles (Sets aus mehreren Kosmetik-Teilen) - automatisch erzeugt von tools/gen_bundles.py, nicht von Hand aendern. */
public final class Bundles {{
    private Bundles() {{}}

    public static final class Bundle {{
        public final String name, creator, desc;
        public final int color;
        public final String[] items;

        Bundle(String name, String creator, String desc, int color, String... items) {{
            this.name = name;
            this.creator = creator;
            this.desc = desc;
            this.color = color;
            this.items = items;
        }}
    }}

    public static final List<Bundle> ALL = List.of(
{chr(10).join(rows)[:-1]}
    );
}}
'''
target = ROOT / "mod26/src/client/java/de/legendeninsel/modules/Bundles.java"
target.write_text(out, encoding="utf-8")
print(len(rows), "Bundles")
