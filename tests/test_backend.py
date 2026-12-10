"""Tests fuer launcher/backend.py - laufen ohne Internet und ohne minecraft-launcher-lib
(die Bibliothek und Modrinth werden durch Attrappen ersetzt).

Ausfuehren:  python -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import threading
import time
import types
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "launcher"))

# --- Attrappe fuer minecraft_launcher_lib (nur wenn nicht installiert) -----------------------
fake = types.ModuleType("minecraft_launcher_lib")
fake.utils = types.SimpleNamespace(get_installed_versions=lambda mc: [])
fake.install = types.SimpleNamespace(install_minecraft_version=lambda *a, **k: None)
fake.fabric = types.SimpleNamespace(install_fabric=lambda *a, **k: None)
fake.runtime = types.SimpleNamespace(get_version_runtime_information=lambda v, mc: None,
                                     get_executable_path=lambda n, mc: None,
                                     install_jvm_runtime=lambda *a, **k: None)
fake.microsoft_account = types.SimpleNamespace()
fake.command = types.SimpleNamespace()
sys.modules["minecraft_launcher_lib"] = fake

import backend as be  # noqa: E402


class Resp:
    def __init__(self, data=None, status=200, content=b""):
        self._d, self.status_code, self._c = data, status, content

    def json(self):
        return self._d

    def raise_for_status(self):
        if self.status_code >= 400:
            raise be.requests.HTTPError(str(self.status_code))

    def iter_content(self, n):
        yield self._c

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        home = Path(self.tmp.name)
        p = mock.patch.dict(os.environ, {"HOME": str(home), "APPDATA": str(home)})
        p.start()
        self.addCleanup(p.stop)
        p2 = mock.patch.object(be, "app_root", return_value=home / "app")
        p2.start()
        self.addCleanup(p2.stop)
        (home / "app" / "local_mods").mkdir(parents=True)
        self.home = home


class ErrorTexts(unittest.TestCase):
    def test_known_errors(self):
        class AzureAppNotPermitted(Exception):
            pass

        class AccountNotOwnMinecraft(Exception):
            pass

        self.assertIn("aka.ms/AppRegInfo", be.explain_error(AzureAppNotPermitted("x")))
        self.assertIn("kein Minecraft", be.explain_error(AccountNotOwnMinecraft("x")))
        self.assertIn("Internet", be.explain_error(be.requests.ConnectionError("boom")))
        self.assertIn("neu anmelden", be.explain_error(RuntimeError("AADSTS70000 expired")))
        self.assertEqual(be.explain_error(RuntimeError("etwas anderes")), "etwas anderes")


class FabricId(Base):
    def test_picks_newest_loader(self):
        ids = ["1.20.1", "fabric-loader-0.15.11-1.20.1", "fabric-loader-0.16.2-1.20.1",
               "fabric-loader-0.9.0-1.20.1", "fabric-loader-0.17.0-1.21"]
        with mock.patch.object(fake.utils, "get_installed_versions", lambda mc: [{"id": i} for i in ids]):
            self.assertEqual(be.find_fabric_id(), "fabric-loader-0.16.2-1.20.1")

    def test_none(self):
        self.assertIsNone(be.find_fabric_id())

    def test_offline_with_install_ok(self):
        ids = [{"id": "fabric-loader-0.15.11-1.20.1"}]
        boom = mock.Mock(side_effect=be.requests.ConnectionError("down"))
        with mock.patch.object(fake.utils, "get_installed_versions", lambda mc: ids), \
                mock.patch.object(fake.install, "install_minecraft_version", boom):
            logs = []
            self.assertEqual(be.ensure_installed({}, logs.append), "fabric-loader-0.15.11-1.20.1")
            self.assertTrue(any("Offline" in x for x in logs))

    def test_fabric_installer_gets_mojang_java(self):
        seen = {}

        def fake_install(version, mc, loader_version=None, callback=None, java=None):
            seen["java"] = java

        states = iter([[], [{"id": "fabric-loader-0.15.11-1.20.1"}]])
        with mock.patch.object(fake.utils, "get_installed_versions", lambda mc: next(states)), \
                mock.patch.object(fake.install, "install_minecraft_version", mock.Mock()), \
                mock.patch.object(be, "java_executable", return_value="C:/mc/runtime/javaw.exe"), \
                mock.patch.object(fake.fabric, "install_fabric", fake_install):
            be.ensure_installed({})
        self.assertEqual(seen["java"], "C:/mc/runtime/javaw.exe")

    def test_offline_without_install_fails(self):
        boom = mock.Mock(side_effect=be.requests.ConnectionError("down"))
        with mock.patch.object(fake.install, "install_minecraft_version", boom):
            with self.assertRaises(RuntimeError):
                be.ensure_installed({})


class JavaDetect(Base):
    def test_uses_installed_runtime(self):
        exe = self.home / "java"
        exe.write_text("x")
        with mock.patch.object(fake.runtime, "get_version_runtime_information", lambda v, mc: {"name": "gamma"}), \
                mock.patch.object(fake.runtime, "get_executable_path", lambda n, mc: str(exe)):
            self.assertEqual(be.java_executable({}), str(exe))

    def test_runtime_install_failure_falls_back_to_system(self):
        with mock.patch.object(fake.runtime, "get_version_runtime_information", lambda v, mc: {"name": "gamma"}), \
                mock.patch.object(fake.runtime, "install_jvm_runtime", mock.Mock(side_effect=OSError("x"))), \
                mock.patch.object(be.shutil, "which", return_value="/usr/bin/java"), \
                mock.patch.object(be, "_java_major", return_value=21):
            self.assertEqual(be.java_executable({}), "/usr/bin/java")

    def test_old_java_rejected(self):
        with mock.patch.object(be.shutil, "which", return_value="/usr/bin/java"), \
                mock.patch.object(be, "_java_major", return_value=8):
            with self.assertRaisesRegex(RuntimeError, "Java 17"):
                be.java_executable({})

    def test_java_major_parsing(self):
        for text, want in (('openjdk version "17.0.9" 2023', 17), ('java version "1.8.0_391"', 8),
                           ('openjdk version "21" 2023', 21)):
            with mock.patch.object(be.subprocess, "run",
                                   return_value=types.SimpleNamespace(stdout="", stderr=text)):
                self.assertEqual(be._java_major("java"), want, text)


class Mods(Base):
    def _fake_modrinth(self, fail_download=()):
        versions = {
            "fabric-api": {"project_id": "FAPI", "version_type": "release", "dependencies": [],
                           "files": [{"primary": True, "filename": "fabric-api-0.92.jar", "url": "u/fapi",
                                      "hashes": {}}]},
            "sodium": {"project_id": "SOD", "version_type": "release",
                       "dependencies": [{"dependency_type": "required", "project_id": "LIB"},
                                        {"dependency_type": "optional", "project_id": "OPT"}],
                       "files": [{"primary": True, "filename": "sodium-1.jar", "url": "u/sod", "hashes": {}}]},
            "LIB": {"project_id": "LIB", "version_type": "release", "dependencies": [],
                    "files": [{"primary": True, "filename": "lib-1.jar", "url": "u/lib", "hashes": {}}]},
        }

        def get(path, **params):
            slug = path.split("/")[2]
            if slug in versions:
                return Resp([versions[slug]])
            return Resp(status=404)

        def download(url, target, sha1):
            if url in fail_download:
                raise be.requests.ConnectionError("down")
            target.write_bytes(b"jar")

        return mock.patch.object(be, "_get", get), mock.patch.object(be, "_download", download)

    def _cfg(self, **mods):
        cfg = be.Config()
        cfg.mods = {m.slug: False for m in be.CATALOG}
        cfg.mods.update(mods)
        return cfg

    def test_sync_resolves_required_deps_and_skips_optional(self):
        g, d = self._fake_modrinth()
        with g, d:
            be.sync_mods(self._cfg(sodium=True), lambda t: None, lambda v: None)
        names = sorted(p.name for p in (be.game_dir() / "mods").glob("*.jar"))
        self.assertEqual(names, ["fabric-api-0.92.jar", "lib-1.jar", "sodium-1.jar"])

    def test_disabling_removes_mod(self):
        g, d = self._fake_modrinth()
        with g, d:
            be.sync_mods(self._cfg(sodium=True), lambda t: None, lambda v: None)
            be.sync_mods(self._cfg(sodium=False), lambda t: None, lambda v: None)
        names = sorted(p.name for p in (be.game_dir() / "mods").glob("*.jar"))
        self.assertEqual(names, ["fabric-api-0.92.jar"])

    def test_failed_download_is_not_fatal_but_missing_fabric_api_is(self):
        g, d = self._fake_modrinth(fail_download={"u/sod"})
        logs = []
        with g, d:
            be.sync_mods(self._cfg(sodium=True), logs.append, lambda v: None)  # kein Abbruch
        self.assertTrue(any("sodium-1.jar" in x and "!" in x for x in logs))
        g, d = self._fake_modrinth(fail_download={"u/fapi"})
        shutil_mods = be.game_dir() / "mods"
        for p in shutil_mods.glob("*.jar"):
            p.unlink()
        with g, d, self.assertRaisesRegex(RuntimeError, "Fabric API"):
            be.sync_mods(self._cfg(), lambda t: None, lambda v: None)

    def test_only_newest_own_mod_jar(self):
        libs = self.home / "app" / "mod" / "build" / "libs"
        libs.mkdir(parents=True)
        old, new = libs / "legendeninsel-0.1.0.jar", libs / "legendeninsel-0.2.0.jar"
        old.write_bytes(b"o")
        time.sleep(0.02)
        new.write_bytes(b"n")
        (libs / "legendeninsel-0.2.0-sources.jar").write_bytes(b"s")
        (self.home / "app" / "local_mods" / "extra.jar").write_bytes(b"e")
        mods = be.game_dir() / "mods"
        mods.mkdir(exist_ok=True)
        (mods / "legendeninsel-0.0.9.jar").write_bytes(b"stale")
        state = {}
        be._copy_local_mods(state, mods, lambda t: None)
        self.assertEqual(sorted(p.name for p in mods.glob("*.jar")),
                         ["extra.jar", "legendeninsel-0.2.0.jar"])
        self.assertEqual(sorted(state["_local"]), ["extra.jar", "legendeninsel-0.2.0.jar"])

    def test_modrinth_offline_keeps_installed_mods(self):
        mods = be.game_dir() / "mods"
        mods.mkdir(exist_ok=True)
        (mods / "fabric-api-0.92.jar").write_bytes(b"x")
        with mock.patch.object(be, "_get", mock.Mock(side_effect=be.requests.ConnectionError("down"))):
            be.sync_mods(self._cfg(), lambda t: None, lambda v: None)
        self.assertTrue((mods / "fabric-api-0.92.jar").exists())


class Login(Base):
    def _port(self):
        be.REDIRECT_PORT = 18765
        return 18765

    def test_redirect_captured_and_port_released(self):
        port = self._port()
        with mock.patch.object(be, "REDIRECT_URI", f"http://localhost:{port}"):
            out = {}
            t = threading.Thread(target=lambda: out.setdefault("r", be.wait_for_redirect(10)))
            t.start()
            time.sleep(0.6)
            urllib.request.urlopen(f"http://127.0.0.1:{port}/favicon.ico").read()  # wird ignoriert
            urllib.request.urlopen(f"http://127.0.0.1:{port}/?code=abc&state=xyz").read()
            t.join(5)
            self.assertEqual(out["r"], f"http://localhost:{port}/?code=abc&state=xyz")
            # Port muss sofort wieder frei sein
            out2 = {}
            t2 = threading.Thread(target=lambda: out2.setdefault("r", self._expect_cancel()))
            t2.start()
            time.sleep(0.6)
            be.cancel_login()
            t2.join(5)
            self.assertEqual(out2["r"], "Login abgebrochen.")

    def _expect_cancel(self):
        try:
            be.wait_for_redirect(10)
        except RuntimeError as e:
            return str(e)

    def test_second_login_while_running_is_refused(self):
        self._port()
        t = threading.Thread(target=self._expect_cancel)
        t.start()
        time.sleep(0.6)
        with self.assertRaisesRegex(RuntimeError, "bereits"):
            be.wait_for_redirect(1)
        be.cancel_login()
        t.join(5)

    def test_error_redirect(self):
        with self.assertRaisesRegex(RuntimeError, "ungueltig|abgelehnt"):
            be.finish_login("cid", f"{be.REDIRECT_URI}/?error=invalid_request&error_description=AADSTS700016+x",
                            "s", "v")


class Misc(Base):
    def test_total_ram_sane(self):
        self.assertTrue(2 <= be.total_ram_gb() <= 4096)

    def test_log_roundtrip(self):
        be.reset_log()
        be.append_log("hallo\n")
        be.append_log("welt")
        self.assertEqual(be.log_path().read_text(encoding="utf-8"), "hallo\nwelt\n")

    def test_config_roundtrip(self):
        c = be.Config()
        c.client_id, c.ram_gb, c.mods = "abc", 6, {"sodium": False}
        c.save()
        c2 = be.Config.load()
        self.assertEqual((c2.client_id, c2.ram_gb, c2.mods), ("abc", 6, {"sodium": False}))


if __name__ == "__main__":
    unittest.main()
