"""Tests fuer NBT und das Anheften des offiziellen Servers in servers.dat."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_backend  # noqa: F401,E402
import backend as be  # noqa: E402
import nbt  # noqa: E402

SRV = {"name": "Legenden Insel", "ip": "play.beispiel.de"}


def make(entries):
    items = [nbt.Tag(nbt.COMPOUND, {"name": nbt.string(n), "ip": nbt.string(i),
                                    "icon": nbt.string("AAAA")}) for n, i in entries]
    return nbt.dumps(nbt.Tag(nbt.COMPOUND, {"servers": nbt.Tag(nbt.LIST, items, nbt.COMPOUND)}))


def names(path):
    _n, root = nbt.loads(path.read_bytes())
    return [(x.value["name"].value, x.value["ip"].value) for x in root.value["servers"].value]


class Nbt(unittest.TestCase):
    def test_roundtrip_all_types(self):
        root = nbt.Tag(nbt.COMPOUND, {
            "b": nbt.Tag(nbt.BYTE, -3), "s": nbt.Tag(nbt.SHORT, 300), "i": nbt.Tag(nbt.INT, -70000),
            "l": nbt.Tag(nbt.LONG, 2 ** 40), "f": nbt.Tag(nbt.FLOAT, 1.5), "d": nbt.Tag(nbt.DOUBLE, 2.25),
            "ba": nbt.Tag(nbt.BYTE_ARRAY, b"\x01\x02"), "str": nbt.string("Grüße ✔"),
            "li": nbt.Tag(nbt.LIST, [nbt.Tag(nbt.INT, 1), nbt.Tag(nbt.INT, 2)], nbt.INT),
            "ia": nbt.Tag(nbt.INT_ARRAY, b"\x00\x00\x00\x07"),
            "sub": nbt.Tag(nbt.COMPOUND, {"x": nbt.Tag(nbt.BYTE, 1)})})
        name, back = nbt.loads(nbt.dumps(root, "r"))
        self.assertEqual(name, "r")
        self.assertEqual(nbt.dumps(back, "r"), nbt.dumps(root, "r"))
        self.assertEqual(back.value["str"].value, "Grüße ✔")

    def test_garbage(self):
        with self.assertRaises(ValueError):
            nbt.loads(b"")


class Pin(test_backend.Base):
    def setUp(self):
        super().setUp()
        self.dir = Path(tempfile.mkdtemp(dir=self.home))

    def test_no_address_does_nothing(self):
        self.assertFalse(be.pin_official_server(self.dir, {"name": "x", "ip": ""}))
        self.assertFalse((self.dir / "servers.dat").exists())

    def test_creates_file(self):
        self.assertTrue(be.pin_official_server(self.dir, SRV))
        self.assertEqual(names(self.dir / "servers.dat"), [(be.VERIFIED_PREFIX + "Legenden Insel", "play.beispiel.de")])

    def test_pinned_first_others_kept_and_idempotent(self):
        f = self.dir / "servers.dat"
        f.write_bytes(make([("Freund", "a.b.c"), ("Alt", "PLAY.beispiel.de")]))
        self.assertTrue(be.pin_official_server(self.dir, SRV))
        self.assertEqual(names(f), [(be.VERIFIED_PREFIX + "Legenden Insel", "play.beispiel.de"), ("Freund", "a.b.c")])
        _n, root = nbt.loads(f.read_bytes())
        self.assertEqual(root.value["servers"].value[0].value["icon"].value, "AAAA")  # Icon bleibt
        self.assertFalse(be.pin_official_server(self.dir, SRV))  # zweiter Lauf: keine Aenderung

    def test_corrupt_file_replaced(self):
        (self.dir / "servers.dat").write_bytes(b"\x00\x01kaputt")
        self.assertTrue(be.pin_official_server(self.dir, SRV))
        self.assertEqual(len(names(self.dir / "servers.dat")), 1)


if __name__ == "__main__":
    unittest.main()
