"""Aendert den Legenden-Insel-Plus-Code im Client.  Aufruf: python3 tools/set_plus_code.py NEUERCODE
Danach committen und pushen - der naechste Build enthaelt den neuen Code. Wer den alten Code schon
eingeloest hat, behaelt Plus."""
import hashlib
import re
import sys
from pathlib import Path

if len(sys.argv) != 2 or not sys.argv[1].strip():
    sys.exit("Aufruf: python3 tools/set_plus_code.py NEUERCODE")
code = sys.argv[1].strip()
f = Path(__file__).resolve().parent.parent / "mod26/src/client/java/de/legendeninsel/net/PlusRedeem.java"
s = f.read_text(encoding="utf-8")
h = hashlib.sha256(code.encode("utf-8")).hexdigest()
s2 = re.sub(r'(CODE_HASH = ")[0-9a-f]{64}(")', r"\g<1>" + h + r"\2", s)
if s2 == s and h not in s:
    sys.exit("CODE_HASH nicht gefunden")
f.write_text(s2, encoding="utf-8")
js = f.parent.parent.parent.parent.parent.parent.parent.parent / "bedrock/LegendenInsel_BP/scripts/main.js"
if js.exists():   # dasselbe fuer das Bedrock-Add-on
    t = js.read_text(encoding="utf-8")
    js.write_text(re.sub(r'(CODE_HASH = ")[0-9a-f]{64}(")', r"\g<1>" + h + r"\2", t), encoding="utf-8")
print("Neuer Code gesetzt (Pruefsumme", h[:12] + "...)")
