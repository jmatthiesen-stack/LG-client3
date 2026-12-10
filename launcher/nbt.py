"""Minimaler NBT-Leser/-Schreiber (unkomprimiert, big-endian) - genug fuer servers.dat."""
from __future__ import annotations

import struct

END, BYTE, SHORT, INT, LONG, FLOAT, DOUBLE, BYTE_ARRAY, STRING, LIST, COMPOUND, INT_ARRAY, LONG_ARRAY = range(13)


class Tag:
    """Wert mit Tag-Typ (Python-Typen allein koennen Byte/Short/Int/Long nicht unterscheiden)."""
    def __init__(self, type_: int, value, item_type: int = END):
        self.type, self.value, self.item_type = type_, value, item_type

    def __repr__(self):
        return f"Tag({self.type}, {self.value!r})"

    def __eq__(self, o):
        return isinstance(o, Tag) and (self.type, self.value) == (o.type, o.value)


def _read(buf: memoryview, pos: int, t: int):
    if t == BYTE:
        return Tag(t, struct.unpack_from(">b", buf, pos)[0]), pos + 1
    if t == SHORT:
        return Tag(t, struct.unpack_from(">h", buf, pos)[0]), pos + 2
    if t == INT:
        return Tag(t, struct.unpack_from(">i", buf, pos)[0]), pos + 4
    if t == LONG:
        return Tag(t, struct.unpack_from(">q", buf, pos)[0]), pos + 8
    if t == FLOAT:
        return Tag(t, struct.unpack_from(">f", buf, pos)[0]), pos + 4
    if t == DOUBLE:
        return Tag(t, struct.unpack_from(">d", buf, pos)[0]), pos + 8
    if t in (BYTE_ARRAY, INT_ARRAY, LONG_ARRAY):
        n = struct.unpack_from(">i", buf, pos)[0]
        size = {BYTE_ARRAY: 1, INT_ARRAY: 4, LONG_ARRAY: 8}[t]
        pos += 4
        return Tag(t, bytes(buf[pos:pos + n * size])), pos + n * size
    if t == STRING:
        n = struct.unpack_from(">H", buf, pos)[0]
        return Tag(t, bytes(buf[pos + 2:pos + 2 + n]).decode("utf-8", "replace")), pos + 2 + n
    if t == LIST:
        it = buf[pos]
        n = struct.unpack_from(">i", buf, pos + 1)[0]
        pos += 5
        items = []
        for _ in range(n):
            v, pos = _read(buf, pos, it)
            items.append(v)
        return Tag(t, items, it), pos
    if t == COMPOUND:
        d = {}
        while True:
            tt = buf[pos]
            pos += 1
            if tt == END:
                return Tag(t, d), pos
            n = struct.unpack_from(">H", buf, pos)[0]
            name = bytes(buf[pos + 2:pos + 2 + n]).decode("utf-8", "replace")
            v, pos = _read(buf, pos + 2 + n, tt)
            d[name] = v
    raise ValueError(f"Unbekannter NBT-Tag {t}")


def loads(data: bytes) -> tuple[str, Tag]:
    buf = memoryview(data)
    if not data or buf[0] != COMPOUND:
        raise ValueError("Keine NBT-Daten.")
    n = struct.unpack_from(">H", buf, 1)[0]
    name = bytes(buf[3:3 + n]).decode("utf-8", "replace")
    tag, _ = _read(buf, 3 + n, COMPOUND)
    return name, tag


def _write(tag: Tag, out: bytearray) -> None:
    t, v = tag.type, tag.value
    if t == BYTE:
        out += struct.pack(">b", v)
    elif t == SHORT:
        out += struct.pack(">h", v)
    elif t == INT:
        out += struct.pack(">i", v)
    elif t == LONG:
        out += struct.pack(">q", v)
    elif t == FLOAT:
        out += struct.pack(">f", v)
    elif t == DOUBLE:
        out += struct.pack(">d", v)
    elif t in (BYTE_ARRAY, INT_ARRAY, LONG_ARRAY):
        size = {BYTE_ARRAY: 1, INT_ARRAY: 4, LONG_ARRAY: 8}[t]
        out += struct.pack(">i", len(v) // size) + v
    elif t == STRING:
        b = v.encode("utf-8")
        out += struct.pack(">H", len(b)) + b
    elif t == LIST:
        out += bytes([tag.item_type]) + struct.pack(">i", len(v))
        for item in v:
            _write(item, out)
    elif t == COMPOUND:
        for name, child in v.items():
            b = name.encode("utf-8")
            out += bytes([child.type]) + struct.pack(">H", len(b)) + b
            _write(child, out)
        out.append(END)


def dumps(root: Tag, name: str = "") -> bytes:
    out = bytearray([COMPOUND])
    b = name.encode("utf-8")
    out += struct.pack(">H", len(b)) + b
    _write(root, out)
    return bytes(out)


def string(s: str) -> Tag:
    return Tag(STRING, s)
