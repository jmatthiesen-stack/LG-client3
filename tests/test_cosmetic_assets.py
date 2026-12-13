"""Jede 3D-Kosmetik im Katalog braucht ein Modell, Texturen und ein Symbol."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "mod26/src"
JAVA = ROOT / "client/java/de/legendeninsel"
TEX = ROOT / "main/resources/assets/legendeninsel/textures/cosmetics"


class CosmeticAssets(unittest.TestCase):
    def setUp(self):
        self.catalog = (JAVA / "modules/CosmeticsModule.java").read_text(encoding="utf-8")
        self.models = (JAVA / "render/CosmeticModels.java").read_text(encoding="utf-8")
        self.icons = (JAVA / "gui/CosmeticIcons.java").read_text(encoding="utf-8")

    def ids(self):
        return re.findall(r'model\("([a-z0-9_]+)"', self.catalog)

    def test_ids_are_short_and_valid(self):
        for i in self.ids():
            self.assertRegex(i, r"^[a-z0-9_]{1,24}$")
        self.assertEqual(len(self.ids()), len(set(self.ids())))

    def test_texture_exists_for_every_model(self):
        for i in self.ids():
            ok = (TEX / f"{i}.png").exists() or all((TEX / f"{i}_f{f}.png").exists() for f in range(8))
            self.assertTrue(ok, f"Textur fehlt: {i}")

    def test_model_and_icon_registered(self):
        for i in self.ids():
            self.assertIn(f'"{i}"', self.models, f"Modell fehlt: {i}")
            self.assertIn(f'"{i}"', self.icons, f"Symbol fehlt: {i}")

    def test_animated_ids_have_eight_frames_in_code(self):
        for i in self.ids():
            if (TEX / f"{i}_f0.png").exists():
                self.assertTrue((TEX / f"{i}_f7.png").exists(), i)


if __name__ == "__main__":
    unittest.main()
