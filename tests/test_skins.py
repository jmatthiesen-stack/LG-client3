"""Tests fuer Skin-Renderer und Skin-Verwaltung (ohne Internet)."""
import base64
import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_backend  # noqa: F401,E402
import backend as be  # noqa: E402
import skin3d  # noqa: E402
import skins  # noqa: E402
from PIL import Image  # noqa: E402


def png(size=(64, 64)):
    b = io.BytesIO()
    Image.new("RGBA", size, (10, 20, 30, 255)).save(b, "PNG")
    return b.getvalue()


class Render(unittest.TestCase):
    def test_renders_all_angles_and_formats(self):
        for sk in (skin3d.default_skin(), Image.new("RGBA", (64, 32), (200, 100, 50, 255))):
            for slim in (False, True):
                for yaw in (0, 90, 180, 270):
                    im = skin3d.render(sk, yaw, 10, slim=slim, size=(200, 280))
                    self.assertEqual(im.size, (200, 280))
                    self.assertIsNotNone(im.getbbox())

    def test_rejects_bad_size(self):
        with self.assertRaises(ValueError):
            skin3d.render(Image.new("RGBA", (10, 10)))


class Library(test_backend.Base):
    def test_validate(self):
        skins.validate_png(png())
        skins.validate_png(png((64, 32)))
        for bad in (b"nope", png((128, 128)), b"x" * 30000):
            with self.assertRaises(ValueError):
                skins.validate_png(bad)

    def test_add_remove_unique_names(self):
        cfg = be.Config()
        a = skins.add_skin(cfg, "Mein Skin!", png(), False)
        b = skins.add_skin(cfg, "Mein Skin!", png(), True)
        self.assertNotEqual(a["file"], b["file"])
        self.assertTrue((skins.skins_dir() / a["file"]).exists())
        self.assertEqual(len(be.Config.load().skins), 2)
        skins.remove_skin(cfg, a["file"])
        self.assertFalse((skins.skins_dir() / a["file"]).exists())
        self.assertEqual(len(be.Config.load().skins), 1)

    def test_parse_textures(self):
        tex = {"textures": {"SKIN": {"url": "https://textures.minecraft.net/texture/x",
                                      "metadata": {"model": "slim"}}}}
        prof = {"properties": [{"name": "textures", "value": base64.b64encode(json.dumps(tex).encode()).decode()}]}
        self.assertEqual(skins.parse_textures(prof), ("https://textures.minecraft.net/texture/x", True))
        self.assertEqual(skins.parse_textures({"properties": []}), (None, False))


class Net(test_backend.Base):
    def test_upload_status_codes(self):
        for code, text in ((204, None), (401, "anmelden"), (429, "warten"), (400, "abgelehnt"), (500, "HTTP 500")):
            with mock.patch.object(skins.requests, "post", return_value=mock.Mock(status_code=code)) as post:
                if text is None:
                    skins.upload("tok", png(), True)
                    kw = post.call_args.kwargs
                    self.assertEqual(kw["data"], {"variant": "slim"})
                    self.assertEqual(kw["headers"]["Authorization"], "Bearer tok")
                else:
                    with self.assertRaisesRegex(RuntimeError, text):
                        skins.upload("tok", png(), False)

    def test_upload_validates_before_sending(self):
        with mock.patch.object(skins.requests, "post") as post:
            with self.assertRaises(ValueError):
                skins.upload("tok", b"kaputt", False)
            post.assert_not_called()

    def test_fetch_by_name(self):
        tex = {"textures": {"SKIN": {"url": "https://textures.minecraft.net/texture/x"}}}
        prof = {"properties": [{"name": "textures", "value": base64.b64encode(json.dumps(tex).encode()).decode()}]}
        resp = {skins.NAME_URL.format("Alex_1"): mock.Mock(status_code=200, json=lambda: {"id": "ab" * 16}),
                skins.SESSION_URL.format("ab" * 16): mock.Mock(status_code=200, json=lambda: prof),
                "https://textures.minecraft.net/texture/x": mock.Mock(status_code=200, content=png())}
        resp = {k: v for k, v in resp.items()}
        with mock.patch.object(skins.requests, "get", side_effect=lambda url, **k: resp[url]):
            data, slim = skins.fetch_by_name("Alex_1")
        self.assertFalse(slim)
        skins.validate_png(data)
        with self.assertRaises(ValueError):
            skins.fetch_by_name("a b")
        with mock.patch.object(skins.requests, "get", return_value=mock.Mock(status_code=204)):
            with self.assertRaisesRegex(RuntimeError, "gibt es nicht"):
                skins.fetch_by_name("Nobody")

    def test_foreign_texture_host_refused(self):
        tex = {"textures": {"SKIN": {"url": "https://evil.example/x.png"}}}
        prof = {"properties": [{"name": "textures", "value": base64.b64encode(json.dumps(tex).encode()).decode()}]}
        with mock.patch.object(skins.requests, "get", return_value=mock.Mock(status_code=200, json=lambda: prof)):
            with self.assertRaises(RuntimeError):
                skins.fetch_by_uuid("ab" * 16)


if __name__ == "__main__":
    unittest.main()
