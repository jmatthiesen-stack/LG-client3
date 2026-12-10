"""Tests fuer Profile, Sparmodus-Voreinstellung, options.txt und Mod-Pruefintervall."""
import json
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_backend  # noqa: F401,E402
from test_backend import Mods  # noqa: E402
import backend as be  # noqa: E402


class Profiles(test_backend.Base):
    def test_default_and_create_delete_rename(self):
        cfg = be.Config()
        self.assertEqual([p["id"] for p in cfg.profiles], ["default"])
        pr = be.create_profile(cfg, "Mein PvP!")
        self.assertEqual(cfg.active_profile, pr["id"])
        self.assertNotEqual(pr["id"], "default")
        self.assertEqual(be.profile_dir(pr), be.game_dir() / "instances" / pr["id"])
        self.assertTrue(be.profile_dir(pr).is_dir())
        with self.assertRaises(ValueError):
            be.create_profile(cfg, "mein pvp!")
        with self.assertRaises(ValueError):
            be.create_profile(cfg, "  ")
        be.rename_profile(cfg, pr["id"], "Bauen")
        self.assertEqual(be.Config.load().profile["name"], "Bauen")
        be.delete_profile(cfg, pr["id"])
        self.assertEqual(cfg.active_profile, "default")
        self.assertTrue(be.profile_dir(pr).is_dir())  # Welten bleiben erhalten
        with self.assertRaises(ValueError):
            be.delete_profile(cfg, "default")

    def test_properties_proxy_active_profile(self):
        cfg = be.Config()
        cfg.ram_gb, cfg.mods = 6, {"sodium": False}
        be.create_profile(cfg, "Zweit", copy_from=cfg.profiles[0])
        self.assertEqual((cfg.ram_gb, cfg.mods), (6, {"sodium": False}))
        cfg.ram_gb = 2
        cfg.active_profile = "default"
        self.assertEqual(cfg.ram_gb, 6)  # Profile sind unabhaengig
        c2 = be.Config.load() if cfg.save() is None else None
        self.assertEqual([p["ram_gb"] for p in c2.profiles], [6, 2])

    def test_legacy_config_migrates(self):
        (be.data_dir() / "config.json").write_text(
            json.dumps({"client_id": "abc", "ram_gb": 7, "mods": {"sodium": False}}), encoding="utf-8")
        cfg = be.Config.load()
        self.assertEqual((cfg.client_id, cfg.ram_gb, cfg.mods), ("abc", 7, {"sodium": False}))
        self.assertEqual(cfg.active_profile, "default")

    def test_broken_active_profile_falls_back(self):
        (be.data_dir() / "config.json").write_text(
            json.dumps({"profiles": [be.new_profile("a", "A")], "active_profile": "zzz"}), encoding="utf-8")
        self.assertEqual(be.Config.load().active_profile, "a")


class Preset(test_backend.Base):
    def test_options_written_once_and_merged(self):
        cfg = be.Config()
        d = be.profile_dir(cfg.profile)
        (d / "options.txt").write_text("lang:de_de\nrenderDistance:16\n", encoding="utf-8")
        be.apply_preset(cfg, "sparsam")
        self.assertEqual(cfg.ram_gb, 3)
        self.assertFalse(cfg.mods["xaeros-minimap"])
        self.assertTrue(be.apply_pending_preset(cfg))
        text = (d / "options.txt").read_text(encoding="utf-8")
        self.assertIn("lang:de_de", text)
        self.assertIn("renderDistance:6", text)
        self.assertNotIn("renderDistance:16", text)
        self.assertIn('cloudStatus:"off"', text)
        (d / "options.txt").write_text("renderDistance:12\n", encoding="utf-8")  # Spieler stellt selbst um
        self.assertFalse(be.apply_pending_preset(cfg))  # wird nicht erneut ueberschrieben
        self.assertIn("renderDistance:12", (d / "options.txt").read_text(encoding="utf-8"))

    def test_normal_keeps_ram_and_writes_nothing(self):
        cfg = be.Config()
        cfg.ram_gb = 8
        be.apply_preset(cfg, "normal")
        self.assertEqual(cfg.ram_gb, 8)
        self.assertFalse(be.apply_pending_preset(cfg))
        with self.assertRaises(ValueError):
            be.apply_preset(cfg, "kaputt")

    def test_lower_ram_not_raised(self):
        cfg = be.Config()
        cfg.ram_gb = 2
        be.apply_preset(cfg, "sparsam")
        self.assertEqual(cfg.ram_gb, 2)


class ProfileMods(Mods):
    def test_profiles_have_separate_mod_folders(self):
        g, d = self._fake_modrinth()
        cfg = self._cfg(sodium=True)
        with g, d:
            be.sync_mods(cfg, lambda t: None, lambda v: None)
            second = be.create_profile(cfg, "Leer")
            cfg.mods = {m.slug: False for m in be.CATALOG}
            be.sync_mods(cfg, lambda t: None, lambda v: None)
        self.assertEqual(sorted(p.name for p in (be.game_dir() / "mods").glob("*.jar")),
                         ["fabric-api-0.92.jar", "lib-1.jar", "sodium-1.jar"])
        self.assertEqual(sorted(p.name for p in (be.profile_dir(second) / "mods").glob("*.jar")),
                         ["fabric-api-0.92.jar"])

    def test_check_interval_skips_network(self):
        g, d = self._fake_modrinth()
        cfg = self._cfg(sodium=True)
        cfg.mod_check_hours = 24
        with g, d:
            be.sync_mods(cfg, lambda t: None, lambda v: None)
        net = mock.Mock(side_effect=AssertionError("Netz darf nicht benutzt werden"))
        logs = []
        with mock.patch.object(be, "_get", net):
            be.sync_mods(cfg, logs.append, lambda v: None)
        self.assertTrue(any("spart Daten" in x for x in logs))
        # abgelaufen -> wieder pruefen
        state_file = be.data_dir() / "mods_state.json"
        st = json.loads(state_file.read_text())
        st["_checked"] = time.time() - 25 * 3600
        state_file.write_text(json.dumps(st))
        with g, d:
            be.sync_mods(cfg, lambda t: None, lambda v: None)
        # 0 = immer pruefen
        cfg.mod_check_hours = 0
        with mock.patch.object(be, "_get", net), self.assertRaises(AssertionError):
            be.sync_mods(cfg, lambda t: None, lambda v: None)

    def test_missing_file_forces_resync(self):
        g, d = self._fake_modrinth()
        cfg = self._cfg(sodium=True)
        with g, d:
            be.sync_mods(cfg, lambda t: None, lambda v: None)
            (be.game_dir() / "mods" / "sodium-1.jar").unlink()
            be.sync_mods(cfg, lambda t: None, lambda v: None)
        self.assertTrue((be.game_dir() / "mods" / "sodium-1.jar").exists())


class Defaults(test_backend.Base):
    def test_builtin_ids_used_unless_overridden(self):
        cfg = be.Config()
        with mock.patch.object(be, "DEFAULT_CLIENT_ID", "builtin"), \
                mock.patch.object(be, "DEFAULT_DISCORD_APP_ID", "123"), \
                mock.patch.object(be, "DEFAULT_DISCORD_INVITE", "https://discord.gg/x"):
            self.assertEqual((cfg.eff_client_id, cfg.eff_discord_app_id, cfg.eff_discord_invite),
                             ("builtin", "123", "https://discord.gg/x"))
            cfg.client_id = " eigene "
            self.assertEqual(cfg.eff_client_id, "eigene")


class OfflineAccount(unittest.TestCase):
    def test_uuid_matches_minecraft(self):
        # bekannte Minecraft-Offline-UUID fuer "Notch"
        self.assertEqual(be.offline_uuid("Notch"), "b50ad385829d3141a2167e7d7539ba7f")

    def test_validation_and_play_ready(self):
        self.assertTrue(be.valid_offline_name("Test_01"))
        self.assertFalse(be.valid_offline_name("a b"))
        self.assertFalse(be.valid_offline_name("ab"))

if __name__ == "__main__":
    unittest.main()
