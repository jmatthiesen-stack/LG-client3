"""Prueft das Bedrock-Add-on mit einer nachgebauten Minecraft-Schnittstelle (braucht Node.js, sonst uebersprungen)."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@unittest.skipUnless(shutil.which("node"), "Node.js nicht vorhanden")
class BedrockAddonTests(unittest.TestCase):
    def test_menus_plus_and_hud(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "t"
            shutil.copytree(ROOT / "tests" / "bedrock_stub", work)
            shutil.copy(ROOT / "bedrock/LegendenInsel_BP/scripts/main.js", work / "main.mjs")
            r = subprocess.run(["node", "run.mjs"], cwd=work, capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("ALLES OK", r.stdout)
