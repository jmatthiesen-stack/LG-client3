"""Tests fuer Freundesliste und Discord-Rich-Presence (gegen einen Fake-Discord-Socket)."""
import json
import os
import socket
import struct
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_backend  # noqa: F401,E402  (legt die Attrappe fuer minecraft_launcher_lib an)
import backend as be  # noqa: E402
import discord_rpc  # noqa: E402


def read_frame(conn):
    hdr = b""
    while len(hdr) < 8:
        hdr += conn.recv(8 - len(hdr))
    op, n = struct.unpack("<ii", hdr)
    body = b""
    while len(body) < n:
        body += conn.recv(n - len(body))
    return op, json.loads(body)


def write_frame(conn, op, obj):
    d = json.dumps(obj).encode()
    conn.sendall(struct.pack("<ii", op, len(d)) + d)


class Friends(test_backend.Base):
    def test_add_validate_sort_remove(self):
        cfg = be.Config()
        be.add_friend(cfg, "Zed_1", "123456789012345678", "Kumpel")
        be.add_friend(cfg, "alex")
        self.assertEqual([f["mc"] for f in cfg.friends], ["alex", "Zed_1"])
        for bad in (("ab",), ("Name mit Leerzeichen",), ("ok_name", "12345"), ("ALEX",)):
            with self.assertRaises(ValueError):
                be.add_friend(cfg, *bad)
        be.remove_friend(cfg, "alex")
        self.assertEqual(len(be.Config.load().friends), 1)

    def test_links(self):
        self.assertEqual(be.discord_profile_url("123456789012345678"), "discord://-/users/123456789012345678")
        with self.assertRaises(ValueError):
            be.discord_profile_url("abc")
        self.assertTrue(be.valid_invite("https://discord.gg/abc-123"))
        self.assertTrue(be.valid_invite("https://discord.com/invite/xyz"))
        for bad in ("http://discord.gg/abc", "https://evil.com/discord.gg/abc", "javascript:alert(1)", ""):
            self.assertFalse(be.valid_invite(bad))

    def test_config_keeps_discord_fields(self):
        c = be.Config()
        c.discord_app_id, c.discord_invite, c.discord_presence = "111", "https://discord.gg/x", False
        c.save()
        c2 = be.Config.load()
        self.assertEqual((c2.discord_app_id, c2.discord_invite, c2.discord_presence), ("111", "https://discord.gg/x", False))


@unittest.skipIf(os.name == "nt", "Unix-Socket-Test")
class Presence(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(dir="/tmp")
        self.path = os.path.join(self.dir, "discord-ipc-0")
        self.srv = socket.socket(socket.AF_UNIX)
        self.srv.bind(self.path)
        self.srv.listen(1)
        self.seen = []
        p = mock.patch.dict(os.environ, {"XDG_RUNTIME_DIR": self.dir})
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(self.srv.close)
        threading.Thread(target=self._serve, daemon=True).start()

    def _serve(self):
        conn, _ = self.srv.accept()
        try:
            op, hs = read_frame(conn)
            self.seen.append((op, hs))
            write_frame(conn, 1, {"evt": "READY", "data": {"user": {"username": "tester"}}})
            while True:
                op, msg = read_frame(conn)
                self.seen.append((op, msg))
                write_frame(conn, 1, {"cmd": "SET_ACTIVITY", "evt": None, "nonce": msg["nonce"]})
        except Exception:
            pass

    def test_handshake_and_activity(self):
        r = discord_rpc.DiscordPresence("1234567890")
        self.assertTrue(r.connect())
        self.assertEqual(r.user, "tester")
        self.assertTrue(r.set_activity("Spielt Minecraft 1.20.1", "Legenden Insel"))
        self.assertTrue(r.clear())
        r.close()
        self.assertEqual(self.seen[0][1], {"v": 1, "client_id": "1234567890"})
        act = self.seen[1][1]
        self.assertEqual(act["cmd"], "SET_ACTIVITY")
        self.assertEqual(act["args"]["activity"]["details"], "Spielt Minecraft 1.20.1")
        self.assertEqual(act["args"]["activity"]["state"], "Legenden Insel")
        self.assertNotIn("activity", self.seen[2][1]["args"])

    def test_no_discord_is_harmless(self):
        with mock.patch.dict(os.environ, {"XDG_RUNTIME_DIR": "/nonexistent", "TMPDIR": "/nonexistent"}), \
                mock.patch.object(discord_rpc, "_candidates", return_value=["/nonexistent/x"]):
            r = discord_rpc.DiscordPresence("1234567890")
            self.assertFalse(r.connect())
            self.assertFalse(r.set_activity("x"))
            self.assertFalse(r.clear())

    def test_bad_app_id(self):
        self.assertFalse(discord_rpc.DiscordPresence("abc").connect())


if __name__ == "__main__":
    unittest.main()
