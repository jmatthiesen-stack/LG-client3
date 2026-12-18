"""Rauchtest der Oberflaeche ohne Tk: customtkinter/tkinter werden durch Attrappen ersetzt, dann
wird die ganze App aufgebaut und die wichtigsten Aktionen ausgefuehrt. Faengt Tippfehler und
fehlende Attribute ab (ersetzt keinen Blick auf die echte Oberflaeche)."""
import os
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_backend  # noqa: F401,E402


class Any:
    """Beliebiges Widget: nimmt alle Argumente/Aufrufe an."""
    def __init__(self, *a, **k):
        self._text = ""

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return mock.MagicMock(name=name)

    def get(self):
        return self._text

    def insert(self, idx, text, *a):
        self._text = text

    def winfo_children(self):
        return []

    def after(self, *a, **k):
        return "id"

    def mainloop(self):
        pass


class Var:
    def __init__(self, value=None):
        self.v = value

    def get(self):
        return self.v

    def set(self, v):
        self.v = v


def install_fakes():
    ctk = types.ModuleType("customtkinter")
    ctk.set_appearance_mode = lambda m: None
    ctk.BooleanVar = Var
    ctk.CTk = type("CTk", (Any,), {})
    for n in ("CTkFrame", "CTkButton", "CTkLabel", "CTkSwitch", "CTkCheckBox", "CTkSlider", "CTkEntry", "CTkTextbox",
              "CTkProgressBar", "CTkScrollableFrame", "CTkOptionMenu", "CTkToplevel", "CTkSegmentedButton",
              "CTkImage"):
        setattr(ctk, n, type(n, (Any,), {}))
    tk = types.ModuleType("tkinter")
    tk.Canvas = type("Canvas", (Any,), {})
    fd = types.ModuleType("tkinter.filedialog")
    fd.askopenfilename = lambda **k: ""
    tk.filedialog = fd
    pil_tk = types.ModuleType("PIL.ImageTk")
    pil_tk.PhotoImage = lambda img: ("photo", img.size)
    sys.modules.update({"customtkinter": ctk, "tkinter": tk, "tkinter.filedialog": fd, "PIL.ImageTk": pil_tk})
    import PIL
    PIL.ImageTk = pil_tk


install_fakes()
import main  # noqa: E402
import backend as be  # noqa: E402


class Smoke(test_backend.Base):
    def make(self):
        app = main.App()
        app.ui = lambda fn: fn()  # Threads/Queue ueberspringen: sofort ausfuehren
        return app

    def test_builds_and_switches_pages(self):
        app = self.make()
        for page in ("play", "profiles", "mods", "friends", "cosmetics", "skins", "capes", "capeedit", "settings", "legal", "tex"):
            app.show(page)
            self.assertEqual(app.page, page)
        app._spin()
        app._sk_draw()
        self.assertEqual(app.sk_photo[1], (320, 430))

    def test_updater_splash_displays_found_build_and_exe_link(self):
        import updater_ui

        class LabelProbe(Any):
            def __init__(self, *a, **k):
                super().__init__(*a, **k)
                self._text = k.get("text", "")

            def configure(self, **k):
                self._text = k.get("text", self._text)

        splash = object.__new__(updater_ui.UpdateSplash)
        splash.status = LabelProbe()
        splash.detail = LabelProbe()
        splash.bar = mock.Mock()
        splash.ui = lambda fn: fn()
        splash.download_link_frame = Any()
        splash.download_url = None
        exe_url = "https://example.test/LegendenInsel.exe"
        with mock.patch.object(updater_ui.threading, "Thread",
                               return_value=types.SimpleNamespace(start=lambda: None)), \\
                mock.patch.object(updater_ui, "AnimButton") as button, \\
                mock.patch.object(updater_ui.webbrowser, "open") as open_url:
            splash._download({"build": "test-build", "assets": {"LegendenInsel.exe": exe_url}})
            splash._open_exe_download()

        self.assertEqual(splash.status._text, "Update gefunden (Build test-build)")
        self.assertEqual(splash.detail._text, "Wird heruntergeladen ...")
        self.assertEqual(splash.download_url, exe_url)
        self.assertEqual(button.call_args.kwargs["text"], "Client-EXE direkt herunterladen")
        open_url.assert_called_once_with(exe_url)

    def test_profile_flow(self):
        app = self.make()
        app.pf_new._text = "PvP"
        app._pf_create(False)
        self.assertEqual(app.cfg.profile["name"], "PvP")
        app.pf_new._text = "PvP"
        app._pf_create(False)  # doppelt -> Meldung, kein zweites Profil
        self.assertEqual(len(app.cfg.profiles), 2)
        app._set_ram(3)
        self.assertEqual(app.cfg.profile["ram_gb"], 3)
        app._pf_preset("Sparsam (schwache PCs)")
        self.assertEqual(app.cfg.profile["preset"], "sparsam")
        self.assertFalse(app.mod_vars["xaeros-minimap"].get())  # Mods-Tab zeigt das Profil
        app._pick_profile_name("Standard")
        self.assertEqual(app.cfg.active_profile, "default")
        self.assertTrue(app.mod_vars["xaeros-minimap"].get())   # anderes Profil: Standard
        app.busy = True
        app._select_profile(app.cfg.profiles[1]["id"])           # waehrend Start gesperrt
        self.assertEqual(app.cfg.active_profile, "default")
        app.busy = False
        app._select_profile(app.cfg.profiles[1]["id"])
        app._pf_delete()
        self.assertEqual(app.cfg.active_profile, "default")
        app.pf_name._text = "Haupt"
        app._pf_rename()
        self.assertEqual(app.cfg.profile["name"], "Haupt")

    def test_settings_save(self):
        app = self.make()
        app.var_anim.set(False)
        app.var_check.set(False)
        app.var_min.set(True)
        app.java_entry._text = "-XX:+UseZGC"
        app._save_cid()
        c = be.Config.load()
        self.assertEqual((c.animations, c.mod_check_hours, c.minimize_on_launch, c.java_args),
                         (False, 0, True, "-XX:+UseZGC"))

    def test_hero_draws_with_and_without_skin(self):
        import skin3d
        with mock.patch.object(main.Hero, "winfo_width", lambda s: 800, create=True), \
                mock.patch.object(main.Hero, "winfo_height", lambda s: 500, create=True):
            hero = main.Hero(None, False)
            hero._draw()
            hero.set_skin(skin3d.default_skin(), False, "Alex")
            self.assertIsNotNone(hero._photo)
            hero.set_skin(skin3d.default_skin(), True, "Alex")
            hero.set_skin(None, False, "")

    def test_play_worker_reports_crash_exit_code_in_red(self):
        app = self.make()
        app.cfg.account = {"name": "n", "uuid": "u", "refresh_token": "r"}
        app.set_status = mock.Mock()
        proc = types.SimpleNamespace(stdout=["zeile 1\n"], wait=lambda: 1)
        b = main.be
        with mock.patch.object(b, "refresh_account", return_value={"name": "n", "id": "u", "access_token": "t"}), \
                mock.patch.object(b, "ensure_installed", return_value="fid"), \
                mock.patch.object(b, "java_executable", return_value="java"), \
                mock.patch.object(b, "sync_mods"), \
                mock.patch.object(b, "apply_pending_preset", return_value=False), \
                mock.patch.object(b, "pin_official_server", return_value=False), \
                mock.patch.object(b, "launch", return_value=proc):
            app._play_worker()
        texts = [c.args for c in app.set_status.call_args_list]
        self.assertTrue(any("Code 1" in a[0] and a[1] == main.CORAL for a in texts), texts)
        self.assertFalse(any(a[0].startswith("Fehler") for a in texts), texts)  # kein Folgefehler
        self.assertFalse(app.busy)

    def test_play_worker_restores_window_and_discord_on_error(self):
        app = self.make()
        app.cfg.minimize_on_launch = True
        app.iconify, app.deiconify = mock.Mock(), mock.Mock()
        proc = types.SimpleNamespace(stdout=iter(()), wait=mock.Mock(side_effect=OSError("kaputt")))
        b = main.be
        with mock.patch.object(b, "refresh_account", return_value={}), \
                mock.patch.object(b, "ensure_installed", return_value="fid"), \
                mock.patch.object(b, "java_executable", return_value="java"), \
                mock.patch.object(b, "sync_mods"), \
                mock.patch.object(b, "apply_pending_preset", return_value=False), \
                mock.patch.object(b, "pin_official_server", return_value=False), \
                mock.patch.object(b, "launch", return_value=proc):
            app._play_worker()
        app.iconify.assert_called_once()
        app.deiconify.assert_called_once()  # Fenster kommt auch nach einem Fehler zurueck

    def test_team_contact_row(self):
        app = self.make()
        with mock.patch.object(main.be, "TEAM_CONTACT", {"name": "Team", "discord_id": "123456789012345678"}):
            app._render_friends()
        self.assertTrue(be.TEAM_CONTACT["discord_id"].isdigit())

    def test_friends_flow(self):
        app = self.make()
        app.fr_mc._text, app.fr_dc._text, app.fr_note._text = "Alex_9", "123456789012345678", "hi"
        app._add_friend()
        self.assertEqual([f["mc"] for f in app.cfg.friends], ["Alex_9"])
        app.fr_mc._text = "x"
        app._add_friend()  # ungueltig -> nur Meldung
        self.assertEqual(len(app.cfg.friends), 1)
        app._del_friend("Alex_9")
        self.assertEqual(app.cfg.friends, [])

    def test_skin_library_flow(self):
        import io
        from PIL import Image
        app = self.make()
        b = io.BytesIO()
        Image.new("RGBA", (64, 64), (1, 2, 3, 255)).save(b, "PNG")
        app._sk_import(b.getvalue(), True, "Test")
        self.assertEqual(app.cfg.skins[0]["name"], "Test")
        self.assertTrue(app.sk_slim.get())
        app._sk_show(app.cfg.skins[0])
        app._sk_import(b"kaputt", False, "Bad")
        self.assertEqual(len(app.cfg.skins), 1)
        app._sk_remove(app.cfg.skins[0]["file"])
        self.assertEqual(app.cfg.skins, [])

    def test_apply_requires_login_then_uploads(self):
        app = self.make()
        app._sk_apply()  # nicht angemeldet -> kein Upload
        app.cfg.account = {"name": "n", "uuid": "u", "refresh_token": "r"}
        with mock.patch.object(main.be, "refresh_account", return_value={"access_token": "tok"}), \
                mock.patch.object(main.skins, "upload") as up, \
                mock.patch.object(main.threading, "Thread", lambda target, **k: types.SimpleNamespace(start=target)):
            app._sk_apply()
        up.assert_called_once()
        self.assertEqual(up.call_args.args[0], "tok")


if __name__ == "__main__":
    unittest.main()
