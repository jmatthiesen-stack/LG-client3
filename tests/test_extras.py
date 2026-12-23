import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_backend  # noqa: F401,E402
import backend as be  # noqa: E402
import mascot  # noqa: E402


class CrashAnalysis(unittest.TestCase):
    def test_detects_known_causes(self):
        r = be.analyze_crash("Exception: java.lang.OutOfMemoryError: Java heap space", 1)
        self.assertIn("Arbeitsspeicher", r[0]["title"])
        r = be.analyze_crash("Mixin apply failed legendeninsel.mixins.json", 1)
        self.assertIn("Mod passt nicht", r[0]["title"])

    def test_unknown_gives_generic_hint(self):
        r = be.analyze_crash("alles ok", 7)
        self.assertIn("Code 7", r[0]["title"])

    def test_report_file_is_found_and_read(self):
        with tempfile.TemporaryDirectory() as d:
            inst = Path(d)
            (inst / "crash-reports").mkdir()
            (inst / "crash-reports" / "crash-1.txt").write_text("java.lang.OutOfMemoryError", encoding="utf-8")
            s = be.crash_summary(inst, 0, 1, "")
            self.assertTrue(s["report"].endswith("crash-1.txt"))
            self.assertIn("Arbeitsspeicher", s["findings"][0]["title"])


class Updater(unittest.TestCase):
    def _resp(self, tag):
        r = mock.Mock()
        r.json.return_value = {"tag_name": tag, "body": "x", "assets": [
            {"name": "LegendenInsel.exe", "browser_download_url": "https://x/e"},
            {"name": "legendeninsel-0.9.jar", "browser_download_url": "https://x/m"}]}
        r.raise_for_status = lambda: None
        return r

    def test_newer_build_is_offered(self):
        with mock.patch.object(be.requests, "get", return_value=self._resp("build-12")), \
                mock.patch.object(be, "current_build", return_value=5):
            info = be.check_update()
        self.assertEqual(info["build"], 12)
        self.assertIn("LegendenInsel.exe", info["assets"])

    def test_same_or_unreachable_gives_none(self):
        with mock.patch.object(be.requests, "get", return_value=self._resp("build-5")), \
                mock.patch.object(be, "current_build", return_value=5):
            self.assertIsNone(be.check_update())
        with mock.patch.object(be.requests, "get", side_effect=be.requests.ConnectionError()):
            self.assertIsNone(be.check_update())


class Mascot(unittest.TestCase):
    def test_every_state_draws_without_error(self):
        c = mock.MagicMock()
        m = mascot.Mascot(c)
        for st in ("idle", "wave", "binoculars"):
            m.state, m.until = st, 1e18
            m.draw()
        self.assertTrue(c.create_oval.called)

    def test_skin_figure_renders_for_all_states(self):
        from PIL import Image
        import mascot_skin
        for h in (64, 32):
            skin = Image.new("RGBA", (64, h), (200, 150, 120, 255))
            parts = mascot_skin.build_parts(skin)
            for st in ("idle", "wave", "binoculars"):
                img = mascot_skin.render(parts, st, 1.0, 3, blink=True)
                self.assertEqual(img.size, (72, 102))
        slim = Image.new("RGBA", (64, 64), (200, 150, 120, 255))
        slim.putpixel((55, 20), (0, 0, 0, 0))
        self.assertTrue(mascot_skin.build_parts(slim)["slim"])

    def test_skin_url_from_profile(self):
        import base64, json
        import mascot_skin
        val = base64.b64encode(json.dumps({"textures": {"SKIN": {"url": "https://x/y.png"}}}).encode()).decode()
        self.assertEqual(mascot_skin.skin_url_from_profile({"properties": [{"name": "textures", "value": val}]}),
                         "https://x/y.png")
        self.assertIsNone(mascot_skin.skin_url_from_profile({}))

    def test_click_gives_different_tips(self):
        got = []
        m = mascot.Mascot(mock.MagicMock(), on_click=got.append)
        m._clicked()
        m._clicked()
        self.assertEqual(len(got), 2)
        self.assertNotEqual(got[0], got[1])


if __name__ == "__main__":
    unittest.main()


class UpdateScriptTests(unittest.TestCase):
    def test_script_retries_and_resets_pyinstaller_env(self):
        from pathlib import Path
        txt = be.update_script(Path("C:/x/new.exe"), Path("C:/x/Legenden.exe"))
        self.assertIn("PYINSTALLER_RESET_ENVIRONMENT=1", txt)
        self.assertIn("goto wait", txt)          # wartet, bis die alte exe frei ist

    def test_clean_env_drops_pyinstaller_vars(self):
        import os
        os.environ["_PYI_APPLICATION_HOME_DIR"] = "x"
        os.environ["_MEIPASS2"] = "y"
        try:
            env = be._clean_env()
        finally:
            os.environ.pop("_PYI_APPLICATION_HOME_DIR", None)
            os.environ.pop("_MEIPASS2", None)
        self.assertNotIn("_PYI_APPLICATION_HOME_DIR", env)
        self.assertNotIn("_MEIPASS2", env)
        self.assertEqual(env["PYINSTALLER_RESET_ENVIRONMENT"], "1")

    def test_exe_check_rejects_small_or_wrong_files(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            small = Path(d) / "a.exe"
            small.write_bytes(b"MZ" + b"0" * 100)
            big_bad = Path(d) / "b.exe"
            big_bad.write_bytes(b"<html>" + b"0" * 2_000_000)
            ok = Path(d) / "c.exe"
            ok.write_bytes(b"MZ" + b"0" * 2_000_000)
            self.assertFalse(be._looks_like_exe(small))
            self.assertFalse(be._looks_like_exe(big_bad))
            self.assertTrue(be._looks_like_exe(ok))


class DownloadNamesTests(unittest.TestCase):
    def test_mod_download_and_update_download_are_different_functions(self):
        import inspect
        # Regression: der Updater hat frueher _download der Mod-Synchronisation ueberschrieben ('str' object is not callable)
        self.assertEqual(list(inspect.signature(be._download).parameters), ["url", "target", "sha1"])
        self.assertEqual(list(inspect.signature(be._download_update).parameters), ["url", "dest", "on_progress"])


class ReportTests(unittest.TestCase):
    def test_sanitize_removes_user_name_and_tokens(self):
        txt = r"C:\Users\Max Muster\AppData\x --accessToken abc123XYZ456 --uuid 1234 token=abcdefghijklmnop1"
        out = be.sanitize_report(txt)
        self.assertNotIn("Max", out)
        self.assertNotIn("abc123XYZ456", out)
        self.assertNotIn("abcdefghijklmnop1", out)

    def test_report_url_is_short_enough_and_points_to_issues(self):
        url = be.report_url("Fehler", "Boom\nTraceback", "x" * 50000)
        self.assertTrue(url.startswith("https://github.com/jmatthiesen-stack/LG-client3/issues/new"))
        self.assertLess(len(url), 14000)

    def test_frozen_exe_only_uses_bundled_mod(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "bundled").mkdir()
            (d / "bundled" / "legendeninsel-0.8.0.jar").write_bytes(b"x")
            (d / "legendeninsel-0.7.0.jar").write_bytes(b"old")      # Altlast neben der exe
            with mock.patch.object(be.sys, "frozen", True, create=True), \
                    mock.patch.object(be.sys, "_MEIPASS", str(d), create=True), \
                    mock.patch.object(be, "app_root", lambda: d):
                self.assertEqual(be._own_mod_jar().name, "legendeninsel-0.8.0.jar")


class ModBrowserTests(unittest.TestCase):
    def test_facets_include_version_fabric_and_category(self):
        import modbrowser as mb
        f = mb.build_facets("magic", "26.3")
        self.assertIn(["versions:26.3"], f)
        self.assertIn(["categories:fabric"], f)
        self.assertIn(["categories:magic"], f)
        self.assertNotIn(["categories:None"], mb.build_facets(None, "26.3"))

    def test_search_parses_hits(self):
        import modbrowser as mb
        resp = mock.MagicMock()
        resp.json.return_value = {"total_hits": 1, "hits": [
            {"slug": "sodium", "title": "Sodium", "description": "Schnell", "icon_url": "https://cdn.modrinth.com/a.png",
             "downloads": 123456, "author": "jelly"}]}
        with mock.patch("modbrowser.requests.get", return_value=resp) as g:
            hits, total = mb.search("sod", "optimization", "downloads", 20)
        self.assertEqual(total, 1)
        self.assertEqual(hits[0]["slug"], "sodium")
        self.assertEqual(g.call_args.kwargs["params"]["offset"], 20)

    def test_human_count(self):
        import modbrowser as mb
        self.assertEqual(mb.human_count(950), "950")
        self.assertEqual(mb.human_count(12000), "12 Tsd.")
        self.assertEqual(mb.human_count(2500000), "2,5 Mio.")

    def test_icons_only_from_modrinth_cdn(self):
        import modbrowser as mb
        self.assertIsNone(mb.icon_file("https://evil.example/x.png"))

    def test_extras_add_remove_and_sync_wanted(self):
        import modbrowser as mb
        cfg = mock.MagicMock()
        cfg.profile = {"id": "default", "mods": {}}
        mb.add_extra(cfg, {"slug": "xaeros-minimap", "title": "Xaero", "desc": "", "icon_url": ""})
        mb.add_extra(cfg, {"slug": "xaeros-minimap", "title": "Xaero", "desc": "", "icon_url": ""})
        self.assertEqual(mb.extra_slugs(cfg), ["xaeros-minimap"])
        mb.remove_extra(cfg, "xaeros-minimap")
        self.assertEqual(mb.extra_slugs(cfg), [])


class KitTests(unittest.TestCase):
    def _cfg(self, tmp):
        cfg = be.Config()
        cfg.profiles = [be.new_profile("crystal", "Crystal")]
        cfg.active_profile = "crystal"
        cfg.save = lambda: None
        return cfg

    def test_key_conversion(self):
        import kits
        self.assertEqual(kits.key_to_option("H"), "key.keyboard.h")
        self.assertEqual(kits.key_to_option("F5"), "key.keyboard.f5")
        self.assertEqual(kits.key_to_option("Shift"), "key.keyboard.left.shift")
        self.assertIsNone(kits.key_to_option("???"))
        self.assertEqual(kits.option_to_key("key.keyboard.h"), "H")
        self.assertEqual(kits.option_to_key("key.keyboard.left.shift"), "Shift")

    def test_apply_kit_sets_hotkeys_hud_and_files(self):
        import json
        import kits
        with tempfile.TemporaryDirectory() as td, mock.patch.object(be, "game_dir", return_value=Path(td)):
            cfg = self._cfg(td)
            kits.apply_kit(cfg, "crystal")
            pr = cfg.profile
            self.assertEqual(pr["hotkeys"]["key_key.hotbar.1"], "h")
            self.assertTrue(pr["hud"]["cps"])
            kits.apply_profile_files(cfg)
            d = be.profile_dir(pr)
            opts = (d / "options.txt").read_text()
            self.assertIn("key_key.hotbar.1:key.keyboard.h", opts)
            conf = json.loads((d / "config" / "legendeninsel.json").read_text())
            self.assertTrue(conf["cps"]["enabled"])
            self.assertFalse(conf["coords"]["enabled"])
            self.assertEqual(kits.read_hotkeys(d)["key_key.hotbar.1"], "H")

    def test_every_kit_is_valid(self):
        import kits
        slugs = {m.slug for m in be.CATALOG}
        hud_ids = {h for h, _ in kits.HUD_LABELS}
        opt_keys = {k for k, _ in kits.HOTKEY_ACTIONS}
        for key, kit in kits.KITS.items():
            self.assertIn(kit["preset"], be.PRESETS, key)
            self.assertTrue(set(kit["mods_off"]) <= slugs, key)
            self.assertTrue(set(kit["hud"]) <= hud_ids, key)
            self.assertTrue(set(kit["hotkeys"]) <= opt_keys, key)
            for v in kit["hotkeys"].values():
                self.assertIsNotNone(kits.key_to_option(v), key)


class LookTests(unittest.TestCase):
    def test_badge_is_rounded_with_transparent_corners(self):
        import logo
        b = logo.badge(112)
        self.assertEqual(b.mode, "RGBA")
        self.assertEqual(b.getpixel((0, 0))[3], 0)
        self.assertGreater(b.getpixel((b.width // 2, b.height // 2))[3], 200)

    def test_hex_validation_and_themes(self):
        import theme
        self.assertTrue(theme._valid_hex("#12aBef"))
        self.assertFalse(theme._valid_hex("red"))
        for key, t in theme.THEMES.items():
            for need in ("BG", "PANEL", "AQUA", "GOLD", "SKY_TOP", "TREE"):
                self.assertIn(need, t, key)

    def test_head_file_rejects_bad_names(self):
        self.assertIsNone(be.head_file("../evil"))
        self.assertIsNone(be.head_file(""))


class DiagnoseBedrockTests(unittest.TestCase):
    def test_scan_log_splits_harmless_and_real(self):
        import diagnose
        log = ("[21:16:13] [Download-2/ERROR]: Failed to fetch user properties\n"
               "[21:16:14] [Render thread/ERROR]: Something broke in legendeninsel\n"
               "\tat knot//x.y(Z.java:1)\n"
               "[21:16:15] [Download-2/ERROR]: Couldn't connect to realms\n")
        r = diagnose.scan_log(log)
        self.assertEqual(len(r["problems"]), 1)
        self.assertTrue(any("Offline" in k or "Mojang" in k for k in r["harmless"]))

    def test_hotkey_conflicts(self):
        import diagnose
        self.assertEqual(diagnose.hotkey_conflicts({"hotkeys": {}}), [])
        c = diagnose.hotkey_conflicts({"hotkeys": {"key_key.hotbar.1": "e"}})
        self.assertTrue(c and "E" in c[0])

    def test_report_and_feedback_text_are_sanitized(self):
        import diagnose
        res = {"info": ["Pfad C:\\Users\\jonte\\x"], "findings": [("fehler", "T", "boom")]}
        txt = diagnose.report_text(res, "Notiz")
        self.assertIn("[FEHLER] T: boom", txt)
        self.assertNotIn("jonte", txt)
        fb = diagnose.feedback_text("Idee / Wunsch", "mehr Capes", txt)
        self.assertIn("[IDEE]", fb)
        self.assertIn("mehr Capes", fb)

    def test_install_and_activate_addon(self):
        import json
        import subprocess
        import bedrock_local as bl
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            zpath = td / "a.mcaddon"
            subprocess.run([sys.executable, str(Path(__file__).resolve().parent.parent / "tools/build_bedrock.py"),
                            str(zpath)], check=True, capture_output=True)
            com = td / "com.mojang"
            w = com / "minecraftWorlds" / "w1"
            w.mkdir(parents=True)
            (w / "world_behavior_packs.json").write_text("[]")
            (com / "minecraftWorlds" / "w2").mkdir()
            with mock.patch.object(bl, "addon_zip", return_value=zpath):
                uuid, ver = bl.install_addon(com)
            self.assertTrue((com / "behavior_packs" / "LegendenInsel_BP" / "manifest.json").exists())
            self.assertEqual(bl.activate_in_worlds(com, uuid, ver), 2)
            data = json.loads((w / "world_behavior_packs.json").read_text())
            self.assertEqual(data[0]["pack_id"], uuid)
            bl.activate_in_worlds(com, uuid, ver)  # zweimal: kein Duplikat
            self.assertEqual(len(json.loads((w / "world_behavior_packs.json").read_text())), 1)

    def test_start_url(self):
        import bedrock_local as bl
        self.assertEqual(bl.start_url(False), "minecraft:")
        self.assertIn("serverUrl=legendeninsel.net", bl.start_url(True))


class ShareAndServerTests(unittest.TestCase):
    def test_profile_code_roundtrip_and_validation(self):
        cfg = be.Config()
        cfg.profiles = [be.new_profile("default", "Standard")]
        cfg.save = lambda: None
        src = be.new_profile("x", "Crystal")
        src.update(ram_gb=6, kit="crystal", hotkeys={"key_key.hotbar.1": "h"}, hud={"cps": True},
                   extra_mods=[{"slug": "sodium", "title": "Sodium"}])
        code = be.export_profile_code(src)
        pr = be.import_profile_code(cfg, code)
        self.assertEqual((pr["name"], pr["ram_gb"], pr["kit"]), ("Crystal", 6, "crystal"))
        self.assertEqual(pr["hotkeys"]["key_key.hotbar.1"], "h")
        self.assertEqual(pr["extra_mods"][0]["slug"], "sodium")
        pr2 = be.import_profile_code(cfg, code)
        self.assertEqual(pr2["name"], "Crystal 2")
        with self.assertRaises(ValueError):
            be.import_profile_code(cfg, "hallo")
        with self.assertRaises(ValueError):
            be.import_profile_code(cfg, "LI1:%%%")

    def test_server_status_offline(self):
        with mock.patch("socket.create_connection", side_effect=OSError):
            self.assertFalse(be.server_status("example.invalid")["online"])

    def test_launch_adds_quickplay(self):
        cfg = be.Config()
        with mock.patch.object(be.mll.command, "get_minecraft_command", side_effect=lambda *a, **k: ["java"], create=True) as g, \
                mock.patch.object(be.subprocess, "Popen") as p, \
                mock.patch.object(be, "profile_dir", return_value=Path(tempfile.mkdtemp())), \
                mock.patch.object(be, "game_dir", return_value=Path(tempfile.mkdtemp())), \
                mock.patch.object(be.shutil, "which", return_value="java"):
            be.launch(cfg, {"name": "n", "id": "i", "access_token": "t"}, "v", "java", join="legendeninsel.net")
            self.assertEqual(p.call_args.args[0][-2:], ["--quickPlayMultiplayer", "legendeninsel.net"])
            be.launch(cfg, {"name": "n", "id": "i", "access_token": "t"}, "v", "java", join="bad host;rm")
            self.assertEqual(p.call_args.args[0], ["java"])


class DesignMigrationTests(unittest.TestCase):
    def test_old_config_switches_to_modern_once(self):
        with tempfile.TemporaryDirectory() as td, mock.patch.object(be, "data_dir", return_value=Path(td)):
            (Path(td) / "config.json").write_text('{"theme": "insel"}')
            cfg = be.Config.load()
            self.assertEqual((cfg.theme, cfg.design), ("modern", 2))
            (Path(td) / "config.json").write_text('{"theme": "insel", "design": 2}')
            self.assertEqual(be.Config.load().theme, "insel")
            (Path(td) / "config.json").write_text('{"theme": "eis"}')
            self.assertEqual(be.Config.load().theme, "eis")


class ServerBannerTests(unittest.TestCase):
    def test_add_remove_validate_server(self):
        cfg = be.Config()
        cfg.save = lambda: None
        be.add_server(cfg, "Mein Server", "Play.Beispiel.net")
        self.assertEqual(cfg.servers[0]["ip"], "play.beispiel.net")
        for bad in (("", "a.de"), ("X", "bad address"), ("X", "play.beispiel.net"), ("X", "legendeninsel.net")):
            with self.assertRaises(ValueError):
                be.add_server(cfg, *bad)
        with tempfile.TemporaryDirectory() as td, mock.patch.object(be, "data_dir", return_value=Path(td)):
            be.remove_server(cfg, "play.beispiel.net")
        self.assertEqual(cfg.servers, [])

    def test_banner_is_cropped_to_size_and_synced(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as td, mock.patch.object(be, "data_dir", return_value=Path(td)):
            src = Path(td) / "x.png"
            Image.new("RGB", (300, 300), (200, 30, 30)).save(src)
            out = be.set_banner("play.beispiel.net:25566", src)
            self.assertEqual(Image.open(out).size, be.BANNER_SIZE)
            cfg = be.Config()
            cfg.servers = [{"name": "Mein", "ip": "play.beispiel.net:25566"}]
            inst = Path(td) / "inst"
            inst.mkdir()
            with mock.patch.object(be, "pin_official_server", return_value=True):
                be.sync_servers(cfg, inst)
            self.assertTrue((inst / "legendeninsel" / "banners" / "play.beispiel.net_25566.png").exists())
            be.remove_banner("play.beispiel.net:25566")
            with mock.patch.object(be, "pin_official_server", return_value=True):
                be.sync_servers(cfg, inst)
            self.assertFalse(list((inst / "legendeninsel" / "banners").glob("*.png")))
            bad = Path(td) / "evil.exe"
            bad.write_bytes(b"MZ")
            with self.assertRaises(ValueError):
                be.set_banner("a.de", bad)

    def test_slug(self):
        self.assertEqual(be.server_slug("Play.Beispiel.NET:25565"), "play.beispiel.net")
        self.assertEqual(be.server_slug("a.de:25566"), "a.de_25566")


class ScreenshotListTests(unittest.TestCase):
    def test_lists_newest_first(self):
        import tempfile, os, time
        from pathlib import Path
        from unittest import mock
        with tempfile.TemporaryDirectory() as d:
            inst = Path(d)
            sd = inst / "screenshots"
            sd.mkdir()
            a, b = sd / "a.png", sd / "b.png"
            a.write_bytes(b"x"); time.sleep(0.02); b.write_bytes(b"x")
            (sd / "c.txt").write_text("no")
            os.utime(a, (1, 1))
            with mock.patch.object(be, "profile_dir", return_value=inst):
                res = be.list_screenshots(be.Config())
            self.assertEqual([p.name for p in res], ["b.png", "a.png"])


class AvatarTests(unittest.TestCase):
    def test_every_model_renders_and_every_emote_poses(self):
        import avatar, cosmetics3d, skin3d
        sk = skin3d.default_skin()
        ids = list(cosmetics3d.MODELS)
        self.assertGreater(len(ids), 40)
        for i in ids:
            img = avatar.render_avatar(sk, 30, 6, size=(120, 160), emote="wave", t=0.3, equipped=[i])
            self.assertEqual(img.size, (120, 160))
        for e in avatar.EMOTES:
            self.assertIsInstance(avatar.emote_pose(e["id"], 0.4), dict)
        self.assertIsInstance(avatar.emote_pose(None, 1.0), dict)

    def test_toggle_keeps_one_item_per_slot(self):
        import avatar
        eq = avatar.toggle([], "hat_top")
        eq = avatar.toggle(eq, "crown")
        self.assertEqual(eq, ["crown"])
        self.assertEqual(avatar.toggle(eq, "crown"), [])

    def test_write_cosmetics_keeps_other_modules(self):
        import json, tempfile
        from pathlib import Path
        import kits
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "config").mkdir()
            (p / "config" / "legendeninsel.json").write_text(json.dumps({"fps": {"enabled": True}}))
            kits.write_cosmetics(p, ["crown", "bad id;"])
            data = json.loads((p / "config" / "legendeninsel.json").read_text())
            self.assertEqual(data["cosmetics"]["data"], "crown")
            self.assertTrue(data["fps"]["enabled"])


class EmoteTests(unittest.TestCase):
    def test_every_emote_has_a_pose_and_renders(self):
        import avatar
        import skin3d
        sk = skin3d.default_skin()
        ids = [e["id"] for e in avatar.EMOTES]
        for need in ("sit", "island", "highfive", "hug", "bow"):
            self.assertIn(need, ids)
        for i in ids:
            im = avatar.render_avatar(sk, size=(120, 160), emote=i, t=0.9)
            self.assertEqual(im.size, (120, 160))



class ShopTests(unittest.TestCase):
    def test_bundle_items_exist(self):
        import shop
        import cosmetics3d
        ids = {c["id"] for c in cosmetics3d.CATALOG}
        for b in shop.BUNDLES + shop.CREATOR_BUNDLES:
            self.assertTrue(b["items"])
            for x in b["items"]:
                self.assertIn(x, ids)

    def test_bundle_one_item_per_slot(self):
        import shop
        import cosmetics3d
        slot = {c["id"]: (c["slot"] or c["id"]) for c in cosmetics3d.CATALOG}
        for b in shop.BUNDLES + shop.CREATOR_BUNDLES:
            slots = [slot[x] for x in b["items"]]
            self.assertEqual(len(slots), len(set(slots)), b["name"])


class OfficialServerTests(unittest.TestCase):
    def test_official_server_cannot_be_removed(self):
        import backend as be
        class C:
            servers = []
            saved = 0
            def save(self): self.saved += 1
        c = C()
        be.remove_server(c, be.OFFICIAL_SERVER["ip"])
        self.assertEqual(c.saved, 0)
        self.assertTrue(be.all_servers(c)[0]["official"])


class InviteTests(unittest.TestCase):
    def test_parse_invite(self):
        import backend as be
        t = "Komm auf meine Minecraft-Welt! Direkt verbinden mit: 84.12.5.9:51234 (Minecraft Java 26.3)"
        self.assertEqual(be.parse_invite(t), "84.12.5.9:51234")
        self.assertEqual(be.parse_invite("play.beispiel.net:25566"), "play.beispiel.net:25566")
        self.assertIsNone(be.parse_invite("hallo welt 26.3"))


class CustomCapeTests(unittest.TestCase):
    def test_import_and_register(self):
        import tempfile
        from pathlib import Path
        from PIL import Image
        import backend as be
        import cosmetics3d
        import avatar
        import skin3d
        tmp = Path(tempfile.mkdtemp())
        old = be.data_dir
        be.data_dir = lambda: tmp
        try:
            im = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
            for x in range(1, 11):
                for y in range(1, 17):
                    im.putpixel((x, y), (200, 30 + x * 15, 100 + y * 8, 255))
            src = tmp / "Mein Cape.png"
            im.save(src)
            cid = be.import_cape(src)
            self.assertEqual(cid, "custom_Mein_Cape")
            out = Image.open(tmp / "capes" / "Mein_Cape.png")
            self.assertEqual(out.size, (64, 64))
            self.assertIn(cid, cosmetics3d.MODELS)
            r = avatar.render_avatar(skin3d.default_skin(), 160, 6, size=(100, 130), equipped=[cid], t=0.4)
            self.assertEqual(r.size, (100, 130))
            Image.new("RGBA", (50, 50)).save(tmp / "bad.png")
            with self.assertRaises(ValueError):
                be.import_cape(tmp / "bad.png")
            be.delete_custom_cape("Mein_Cape")
            self.assertNotIn(cid, cosmetics3d.MODELS)
        finally:
            be.data_dir = old


class CapeEditTests(unittest.TestCase):
    def test_tools_and_effects(self):
        import capeedit as ce
        g = ce.new_grid()
        ce.paint(g, 3, 3, 3, (255, 0, 0), 1.0)
        self.assertEqual(g[3][3], (255, 0, 0, 255))
        ce.erase(g, 3, 3, 1, soft=True, strength=0.5)
        self.assertTrue(0 < g[3][3][3] < 255)
        ce.erase(g, 3, 3, 3, soft=False)
        self.assertEqual(g[3][3][3], 0)
        ce.fill(g, 0, 0, (0, 255, 0))
        self.assertEqual(g[15][9], (0, 255, 0, 255))
        for eff in ce.EFFECTS:
            fr = ce.effect_frames(g, eff, 6)
            self.assertEqual(len(fr), 1 if eff in ("none", "manual") else 6)
            self.assertEqual(len(ce.to_hex_frame(fr[-1])), 960)
        tex = ce.to_texture(g)
        self.assertEqual(tex.size, (64, 64))
        self.assertEqual(ce.grid_from_str(ce.grid_to_str(g)), g)
        self.assertEqual(ce.from_texture(tex)[5][5], g[5][5])


class CapeSaveTests(unittest.TestCase):
    def test_animated_save(self):
        import tempfile
        from pathlib import Path
        import backend as be
        import capeedit as ce
        import cosmetics3d
        tmp = Path(tempfile.mkdtemp())
        old = be.data_dir
        be.data_dir = lambda: tmp
        try:
            g = ce.new_grid()
            ce.paint(g, 4, 4, 3, (255, 0, 0))
            frames = [ce.to_texture(f) for f in ce.effect_frames(g, "wave", 5)]
            cid = be.save_cape_frames("Welle", frames, 2, {"grid": ce.grid_to_str(g)})
            self.assertIn("Welle", be.list_custom_capes())
            self.assertEqual(len(cosmetics3d.MODELS[cid]["frames"]), 5)
            self.assertEqual(cosmetics3d.MODELS[cid]["fps"], 10.0)
            self.assertIsNotNone(be.load_cape_project("Welle"))
            be.delete_custom_cape("Welle")
            self.assertNotIn("Welle", be.list_custom_capes())
            self.assertEqual([f.name for f in be.custom_capes_dir().iterdir() if f.name.startswith("Welle")], [])
        finally:
            be.data_dir = old


class CapeShareTests(unittest.TestCase):
    def test_export_import_and_builtin(self):
        import tempfile
        from pathlib import Path
        import backend as be
        import capeedit as ce
        tmp = Path(tempfile.mkdtemp())
        old = be.data_dir
        be.data_dir = lambda: tmp
        try:
            be.register_custom_capes()
            names = be.list_custom_capes()
            for n in ("Minecraft_Experience", "Minecraft_Anniversary", "Mojang_Office"):
                self.assertIn(n, names)
            g = ce.new_grid()
            ce.paint(g, 2, 2, 2, (9, 99, 199))
            frames = [ce.to_texture(f) for f in ce.effect_frames(g, "pulse", 4)]
            be.save_cape_frames("Teil", frames, 2, {"grid": "x"})
            out = tmp / "Teil.licape"
            be.export_cape("Teil", out)
            be.delete_custom_cape("Teil")
            self.assertNotIn("Teil", be.list_custom_capes())
            cid = be.import_licape(out)
            self.assertEqual(cid, "custom_Teil")
            import cosmetics3d
            self.assertEqual(len(cosmetics3d.MODELS[cid]["frames"]), 4)
            be.delete_custom_cape("Mojang_Office")
            be.register_custom_capes()
            self.assertNotIn("Mojang_Office", be.list_custom_capes())   # kommt nicht zurueck
        finally:
            be.data_dir = old


class CapePngTests(unittest.TestCase):
    def test_png_export_and_official(self):
        import tempfile
        from pathlib import Path
        from PIL import Image
        import backend as be
        tmp = Path(tempfile.mkdtemp())
        old = be.data_dir
        be.data_dir = lambda: tmp
        try:
            be.register_custom_capes()
            self.assertIn("Legenden_Insel_Cape", be.list_custom_capes())
            out = tmp / "x.png"
            self.assertEqual(be.export_cape_png("Legenden_Insel_Cape", out), 1)
            self.assertEqual(Image.open(out).size, (64, 32))
        finally:
            be.data_dir = old


class TexMixTests(unittest.TestCase):
    def _png(self, color):
        import io
        from PIL import Image
        b = io.BytesIO()
        Image.new("RGBA", (16, 16), color).save(b, "PNG")
        return b.getvalue()

    def test_mix(self):
        import json
        import tempfile
        import zipfile
        from pathlib import Path
        import texmix
        tmp = Path(tempfile.mkdtemp())
        a = tmp / "Gelb.zip"
        with zipfile.ZipFile(a, "w") as z:
            z.writestr("pack.mcmeta", json.dumps({"pack": {"pack_format": 99, "description": "x"}}))
            z.writestr("assets/minecraft/textures/item/diamond_sword.png", self._png((255, 255, 0, 255)))
            z.writestr("assets/minecraft/textures/item/diamond_axe.png", self._png((255, 255, 0, 255)))
        b = tmp / "Blau"
        (b / "assets/minecraft/textures/item").mkdir(parents=True)
        (b / "pack.mcmeta").write_text(json.dumps({"pack": {"pack_format": 98, "description": "y"}}))
        (b / "assets/minecraft/textures/item/diamond_sword.png").write_bytes(self._png((0, 0, 255, 255)))
        packs = [texmix.Pack(p) for p in texmix.scan_folder(tmp)]
        self.assertEqual({p.name for p in packs}, {"Gelb", "Blau"})
        cov = texmix.coverage(packs)
        self.assertEqual(sorted(cov["diamond_sword"]), ["Blau", "Gelb"])
        self.assertEqual(cov["diamond_axe"], ["Gelb"])
        out = tmp / texmix.MIX_NAME
        r = texmix.build_mix({"diamond_sword": "Blau", "diamond_axe": "Gelb"}, packs, out)
        self.assertEqual(r["items"], 2)
        with zipfile.ZipFile(out) as z:
            self.assertEqual(json.loads(z.read("pack.mcmeta"))["pack"]["pack_format"], 98)
            self.assertIn("assets/minecraft/textures/item/diamond_axe.png", z.namelist())
        opt = tmp / "options.txt"
        opt.write_text('lang:de_de\nresourcePacks:["vanilla","file/Alt.zip"]\n')
        self.assertTrue(texmix.activate_in_options(opt))
        self.assertIn('"file/LegendenInsel-Mix.zip"]', opt.read_text())
        self.assertIsNotNone(texmix.thumbnail_bytes(packs[0], texmix.BY_ID["diamond_sword"]))
        for p in packs:
            p.close()


class CrashSuspectTests(unittest.TestCase):
    def _jar(self, folder, name, mod_id, pkg):
        import json
        import zipfile
        with zipfile.ZipFile(folder / name, "w") as z:
            z.writestr("fabric.mod.json", json.dumps({"id": mod_id, "name": mod_id.title()}))
            z.writestr(pkg.replace(".", "/") + "/Foo.class", b"x")

    def test_find_and_fix(self):
        import tempfile
        from pathlib import Path
        import backend as be
        tmp = Path(tempfile.mkdtemp())
        self._jar(tmp, "sodium-1.jar", "sodium", "me.jellysquid.mods")
        text = ("---- Minecraft Crash Report ----\nSuspected Mods: Sodium (sodium)\n"
                "java.lang.NullPointerException\n\tat net.minecraft.client.Foo.bar(Foo.java:1)\n"
                "\tat me.jellysquid.mods.Foo.render(Foo.java:5)\n")
        sus = be.find_suspects(text, tmp)
        self.assertEqual(sus[0]["id"], "sodium")
        self.assertEqual(sus[0]["file"], "sodium-1.jar")
        text2 = "java.lang.Error\n\tat me.jellysquid.mods.Foo.render(Foo.java:5)\n"
        self.assertEqual(be.find_suspects(text2, tmp)[0]["id"], "sodium")
        s = be.crash_summary(tmp, 0, 1, "java.lang.OutOfMemoryError: Java heap space")
        self.assertIn("ram_up", s["fixes"])
        cfg = be.Config()
        cfg.profile["mods"]["sodium"] = True
        cfg.save = lambda: None
        msgs = be.apply_fixes(cfg, ["ram_up"], sus)
        self.assertFalse(cfg.profile["mods"]["sodium"])
        self.assertTrue(any("ausgeschaltet" in m for m in msgs))


class ModpackTests(unittest.TestCase):
    def test_safe_path(self):
        import tempfile
        import modpacks
        base = Path(tempfile.mkdtemp())
        self.assertIsNotNone(modpacks.safe_path(base, "mods/a.jar"))
        for bad in ("../x", "mods/../../x", "C:/Windows/x", "..\\x"):
            self.assertIsNone(modpacks.safe_path(base, bad), bad)

    def test_mrpack_checks_and_jobs(self):
        import modpacks
        idx = {"dependencies": {"minecraft": be.MC_VERSION, "fabric-loader": "0.20.1"},
               "files": [{"path": "mods/sodium.jar", "downloads": ["https://x/a.jar"], "hashes": {"sha1": "1"}},
                         {"path": "mods/fabric-api-1.jar", "downloads": ["https://x/f.jar"]},
                         {"path": "mods/server.jar", "downloads": ["https://x/s.jar"], "env": {"client": "unsupported"}},
                         {"path": "mods/evil.jar", "downloads": ["http://x/e.jar"]}]}
        modpacks.check_mrpack(idx)
        jobs = modpacks.mrpack_jobs(idx)
        self.assertEqual([j["path"] for j in jobs], ["mods/sodium.jar", "mods/evil.jar"])
        self.assertEqual(jobs[1]["urls"], [])      # nur https
        with self.assertRaises(modpacks.PackError):
            modpacks.check_mrpack({"dependencies": {"minecraft": "1.7.10", "forge": "1"}})

    def test_cf_manifest_check(self):
        import modpacks
        ok = {"minecraft": {"version": be.MC_VERSION, "modLoaders": [{"id": "fabric-0.20.1"}]}}
        modpacks.check_cf_manifest(ok)
        with self.assertRaises(modpacks.PackError):
            modpacks.check_cf_manifest({"minecraft": {"version": be.MC_VERSION, "modLoaders": [{"id": "forge-1"}]}})

    def test_overrides_extract_is_safe(self):
        import io
        import tempfile
        import zipfile
        import modpacks
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("overrides/config/a.toml", "x")
            z.writestr("overrides/../evil.txt", "x")
            z.writestr("overrides/run.bat", "x")
            z.writestr("overrides/options.txt", "x")
        dest = Path(tempfile.mkdtemp()) / "p"
        dest.mkdir()
        with zipfile.ZipFile(buf) as z:
            n = modpacks.extract_overrides(z, "overrides/", dest)
        self.assertEqual(n, 1)
        self.assertTrue((dest / "config" / "a.toml").exists())
        self.assertFalse((dest.parent / "evil.txt").exists())


class CurseForgeTests(unittest.TestCase):
    def test_entries_and_dedupe(self):
        import tempfile
        import zipfile
        import json
        import curseforge as cf
        f = {"fileName": "m.jar", "downloadUrl": "https://edge/m.jar", "hashes": [{"algo": 1, "value": "ab"}]}
        self.assertEqual(cf.file_entry(f)["hashes"], {"sha1": "ab"})
        self.assertIsNone(cf.file_entry({"fileName": "x.jar", "downloadUrl": None}))
        d = Path(tempfile.mkdtemp())
        for name in ("a-cf.jar", "a-mr.jar", "b.jar"):
            with zipfile.ZipFile(d / name, "w") as z:
                z.writestr("fabric.mod.json", json.dumps({"id": "b" if name == "b.jar" else "same"}))
        be.dedupe_jars(d, {"a-cf.jar"}, lambda m: None)
        self.assertEqual(sorted(p.name for p in d.glob("*.jar")), ["a-mr.jar", "b.jar"])

    def test_cf_slug_in_extras(self):
        import modbrowser as mb
        class C:
            profile = {"extra_mods": []}
            def save(self): pass
        c = C()
        mb.add_extra(c, {"slug": "cf:5", "title": "T", "source": "curseforge", "cf_id": 5})
        self.assertTrue(mb.is_added(c, "cf:5"))
        self.assertEqual(c.profile["extra_mods"][0]["cf_id"], 5)


class VersionTests(unittest.TestCase):
    def test_version_helpers(self):
        self.assertTrue(be.is_supported_version("1.21.11"))
        self.assertTrue(be.is_supported_version("26.3"))
        self.assertFalse(be.is_supported_version("1.21.10"))
        self.assertFalse(be.is_supported_version("1.20.1"))
        self.assertFalse(be.is_supported_version("26w10a"))
        self.assertLess(be.version_key("1.21.11"), be.version_key("26.1"))
        self.assertEqual(be.mc_of({}), be.MC_VERSION)
        self.assertEqual(be.mc_of({"mc_version": "1.21.11"}), "1.21.11")

    def test_pack_checks_accept_older_supported(self):
        import modpacks
        self.assertEqual(modpacks.check_mrpack({"dependencies": {"minecraft": "1.21.11", "fabric-loader": "1"}}),
                         "1.21.11")
        self.assertEqual(modpacks.check_cf_manifest(
            {"minecraft": {"version": "1.21.11", "modLoaders": [{"id": "fabric-0.18"}]}}), "1.21.11")
        with self.assertRaises(modpacks.PackError):
            modpacks.check_mrpack({"dependencies": {"minecraft": "1.20.1", "fabric-loader": "1"}})

    def test_own_mod_only_for_default_version(self):
        d = Path(tempfile.mkdtemp())
        logs = []
        with mock.patch.object(be, "_own_mod_jar", return_value=None) as m:
            be._copy_local_mods({}, d, logs.append, "1.21.11")
            m.assert_not_called()
        self.assertTrue(any("nur fuer Minecraft" in l for l in logs))


class ThemeTests(unittest.TestCase):
    def test_all_themes_complete(self):
        import re
        import theme
        keys = set(theme.THEMES["insel"])
        self.assertGreaterEqual(len(theme.THEMES), 20)
        for k, t in theme.THEMES.items():
            self.assertEqual(set(t), keys, k)
            for c, v in t.items():
                if c != "name":
                    self.assertTrue(re.fullmatch(r"#[0-9a-fA-F]{6}", v), (k, c, v))


class ProfileShareTests(unittest.TestCase):
    def test_cf_extras_and_version_survive_share(self):
        cfg = mock.MagicMock()
        cfg.profiles = [be.new_profile("default", "Standard")]
        cfg.active_profile = "default"
        pr = {"id": "x", "name": "A", "ram_gb": 4, "mods": {}, "preset": "normal", "mc_version": "1.21.11",
              "extra_mods": [{"slug": "cf:123", "title": "T"}, {"slug": "sodium", "title": "S"}]}
        code = be.export_profile_code(pr)
        with mock.patch.object(be, "game_dir", return_value=Path(tempfile.mkdtemp())):
            new = be.import_profile_code(cfg, code)
        self.assertEqual(new["mc_version"], "1.21.11")
        self.assertEqual([m["slug"] for m in new["extra_mods"]], ["cf:123", "sodium"])


class PackInstallFlowTests(unittest.TestCase):
    """Modpack-Installation mit nachgebautem Netzwerk: Profil, Mods, Overrides, Fabric-API-Filter."""

    def test_mrpack_install(self):
        import io
        import json
        import zipfile
        import modpacks
        index = {"name": "Test Pack", "dependencies": {"minecraft": "1.21.11", "fabric-loader": "0.18"},
                 "files": [{"path": "mods/a.jar", "downloads": ["https://x/a.jar"], "hashes": {"sha1": "s"}},
                           {"path": "mods/fabric-api-1.jar", "downloads": ["https://x/f.jar"]}]}
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("modrinth.index.json", json.dumps(index))
            z.writestr("overrides/config/c.toml", "x")
        tmp = Path(tempfile.mkdtemp())
        cfg = mock.MagicMock()
        cfg.profiles = [be.new_profile("default", "Standard")]
        cfg.active_profile = "default"
        cfg.eff_cf_key = ""
        fetched = []

        def fake_download(url, target, sha1):
            fetched.append(url)
            if url.endswith("pack.mrpack"):
                target.write_bytes(buf.getvalue())
            else:
                target.write_bytes(b"jar")

        with mock.patch.object(be, "data_dir", return_value=tmp), \
                mock.patch.object(be, "game_dir", return_value=tmp), \
                mock.patch.object(be, "_download", side_effect=fake_download), \
                mock.patch.object(be, "_sha1", return_value="s"), \
                mock.patch.object(modpacks, "_modrinth_pack_file",
                                  return_value=("https://x/pack.mrpack", "pack.mrpack", None)):
            pr = modpacks.install(cfg, {"slug": "p", "title": "Test Pack", "source": "modrinth"},
                                  lambda f, t: None)
        self.assertEqual(pr["mc_version"], "1.21.11")
        self.assertTrue(all(v is False for v in pr["mods"].values()))
        root = tmp / "instances" / pr["id"]
        self.assertTrue((root / "mods" / "a.jar").exists())
        self.assertFalse((root / "mods" / "fabric-api-1.jar").exists())
        self.assertTrue((root / "config" / "c.toml").exists())
        self.assertNotIn("https://x/f.jar", fetched)


class PackFilesFlowTests(unittest.TestCase):
    def test_resource_pack_install_list_remove(self):
        import packfiles
        tmp = Path(tempfile.mkdtemp())
        cfg = mock.MagicMock()
        cfg.profiles = [be.new_profile("default", "Standard")]
        cfg.active_profile = "default"
        cfg.profile = cfg.profiles[0]
        hit = {"slug": "faithful", "title": "Faithful", "source": "modrinth", "icon_url": ""}
        with mock.patch.object(be, "game_dir", return_value=tmp), \
                mock.patch.object(be, "_download", side_effect=lambda u, t, s: t.write_bytes(b"zip")), \
                mock.patch.object(packfiles, "_modrinth_file",
                                  return_value=("https://x/f.zip", "Faithful 1.zip", None, True)):
            rec = packfiles.install(cfg, hit, "resource", lambda f, t: None)
            self.assertTrue((tmp / "resourcepacks" / "Faithful 1.zip").exists())
            self.assertIsNotNone(packfiles.installed(cfg, hit, "resource"))
            self.assertEqual(len(packfiles.records(cfg, "resource")), 1)
            packfiles.remove(cfg, rec)
            self.assertFalse((tmp / "resourcepacks" / "Faithful 1.zip").exists())
            self.assertEqual(packfiles.records(cfg), [])


class WornSkinTests(unittest.TestCase):
    def test_worn_skin_roundtrip(self):
        import io
        import skins
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGBA", (64, 64), (200, 10, 10, 255)).save(buf, "PNG")
        with mock.patch.object(be, "data_dir", return_value=Path(tempfile.mkdtemp())):
            self.assertIsNone(skins.load_worn())
            skins.save_worn(buf.getvalue(), True)
            img, slim = skins.load_worn()
        self.assertEqual(img.size, (64, 64))
        self.assertTrue(slim)


class DiagnoseOfflineTests(unittest.TestCase):
    def test_offline_401_and_foreign_mod_paths_are_harmless(self):
        import diagnose
        log = "\n".join([
            "[12:00:00] [Render thread/ERROR]: Failed to fetch user properties",
            "com.mojang.authlib.exceptions.InvalidCredentialsException: Status: 401",
            "\tat knot//com.mojang.authlib.exceptions.MinecraftClientHttpException.toAuthenticationException(X.java:70)",
            "Caused by: MinecraftClientHttpException[type=HTTP_ERROR, status=401, response=ErrorResponse[path=/player/attributes]",
            "[Worker-Main-4/ERROR]: Invalid path in mod resource-pack optimalaim: optimalaim:shaders/plainThreeDV.vert, ignoring",
            "[Render thread/ERROR]: Something really broken",
        ])
        r = diagnose.scan_log(log)
        self.assertEqual(list(r["problems"]), ["[Render thread/ERROR]: Something really broken"])
        self.assertTrue(r["harmless"])


class DiscordImageTests(unittest.TestCase):
    def test_activity_contains_image(self):
        import discord_rpc
        d = discord_rpc.DiscordPresence("1")
        sent = []
        d.connect = lambda: True
        d._command = lambda a: sent.append(a) or True
        d.set_activity("x", "y", image="https://e/x.png")
        self.assertEqual(sent[0]["activity"]["assets"]["large_image"], "https://e/x.png")


class CrashHintTests(unittest.TestCase):
    def test_plain_opengl_info_is_not_a_driver_problem(self):
        out = be.analyze_crash("Backend library: LWJGL version 3.3\nOpenGL version 4.6 NVIDIA\njava.lang.NullPointerException")
        self.assertFalse(any("OpenGL" in r["title"] for r in out))

    def test_real_gl_error_still_detected(self):
        out = be.analyze_crash("GLFW error 65543: WGL: The driver does not appear to support OpenGL")
        self.assertTrue(any("OpenGL" in r["title"] for r in out))


class ConsoleWindowTests(unittest.TestCase):
    def test_update_script_flags_not_detached(self):
        import inspect
        src = inspect.getsource(be.apply_update)
        self.assertNotIn("DETACHED_PROCESS", src)
        self.assertIn("CREATE_NO_WINDOW", src)

    def test_hide_console_windows_noop_off_windows(self):
        if os.name == "nt":
            self.skipTest("nur ausserhalb von Windows")
        orig = subprocess.Popen.__init__
        be.hide_console_windows()
        self.assertIs(subprocess.Popen.__init__, orig)


class KeyCrashHintTests(unittest.TestCase):
    def test_iskeydown_crash_is_recognised(self):
        log = "java.lang.IndexOutOfBoundsException\n at knot//com.mojang.blaze3d.platform.InputConstants.isKeyDown(InputConstants.java:626)"
        res = be.analyze_crash(log, 1)
        self.assertTrue(any("Tastenbelegung" in r["title"] for r in res))
