"""Packt bedrock/LegendenInsel_BP zu LegendenInsel-Bedrock.mcaddon (Zip mit dem Pack-Ordner)."""
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "bedrock" / "LegendenInsel_BP"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "LegendenInsel-Bedrock.mcaddon"
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(SRC.rglob("*")):
        if f.is_file():
            z.write(f, Path("LegendenInsel_BP") / f.relative_to(SRC))
print("geschrieben:", OUT)
