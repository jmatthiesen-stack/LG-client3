import socket
import struct
import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_backend  # noqa: F401,E402
import backend as be  # noqa: E402


def _fake_server(sock, motd):
    data, addr = sock.recvfrom(1024)
    assert data[0] == 0x01
    text = motd.encode()
    reply = b"\x1c" + data[1:9] + b"\x00" * 8 + be._RAKNET_MAGIC + struct.pack(">H", len(text)) + text
    sock.sendto(reply, addr)


class Bedrock(unittest.TestCase):
    def test_online_server_is_parsed(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        t = threading.Thread(target=_fake_server, args=(s, "MCPE;Legenden Insel;800;1.21.80;3;50;123;x;Survival;1;19132;19133;"))
        t.start()
        st = be.bedrock_status("127.0.0.1", port, timeout=2)
        t.join()
        s.close()
        self.assertTrue(st["online"])
        self.assertEqual((st["players"], st["max"], st["version"]), (3, 50, "1.21.80"))

    def test_offline_server(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]   # niemand antwortet
        st = be.bedrock_status("127.0.0.1", port, timeout=0.3)
        s.close()
        self.assertFalse(st["online"])


if __name__ == "__main__":
    unittest.main()
