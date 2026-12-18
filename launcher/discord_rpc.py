"""Minimaler Discord Rich-Presence-Client (nur Standardbibliothek, kein pypresence noetig).

Spricht ueber die lokale IPC-Schnittstelle mit dem laufenden Discord-Desktop-Programm.
Alle Methoden fangen Fehler ab und liefern True/False - ein fehlendes Discord darf den
Launcher nie stoeren.
"""
from __future__ import annotations

import json
import os
import struct
import sys
import time
import uuid
from pathlib import Path


def _candidates() -> list[str]:
    if os.name == "nt":
        return [rf"\\?\pipe\discord-ipc-{i}" for i in range(10)]
    bases = [os.environ.get(k) for k in ("XDG_RUNTIME_DIR", "TMPDIR", "TMP", "TEMP")] + ["/tmp"]
    out = []
    for b in filter(None, bases):
        for sub in ("", "snap.discord/", "app/com.discordapp.Discord/"):
            out += [str(Path(b) / f"{sub}discord-ipc-{i}") for i in range(10)]
    return out


class DiscordPresence:
    def __init__(self, app_id: str):
        self.app_id = app_id.strip()
        self._io = None  # Datei (Windows) oder Socket (Unix)
        self.user = ""

    # ------------------------------------------------------------- Rohverbindung
    def _open(self, path: str) -> bool:
        try:
            if os.name == "nt":
                self._io = open(path, "r+b", buffering=0)
            else:
                import socket
                s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                s.settimeout(3)
                try:
                    s.connect(path)
                except OSError:
                    s.close()
                    raise
                self._io = s
            return True
        except OSError:
            self._io = None
            return False

    def _send(self, op: int, payload: dict) -> None:
        data = json.dumps(payload).encode("utf-8")
        frame = struct.pack("<ii", op, len(data)) + data
        if os.name == "nt":
            self._io.write(frame)  # type: ignore[union-attr]
        else:
            self._io.sendall(frame)  # type: ignore[union-attr]

    def _read_exact(self, n: int) -> bytes:
        buf = b""
        while len(buf) < n:
            chunk = self._io.read(n - len(buf)) if os.name == "nt" else self._io.recv(n - len(buf))  # type: ignore
            if not chunk:
                raise OSError("Verbindung geschlossen")
            buf += chunk
        return buf

    def _recv(self) -> tuple[int, dict]:
        op, length = struct.unpack("<ii", self._read_exact(8))
        return op, json.loads(self._read_exact(length).decode("utf-8"))

    # ------------------------------------------------------------- API
    @property
    def connected(self) -> bool:
        return self._io is not None

    def connect(self) -> bool:
        """Verbindet und fuehrt den Handshake aus. True, wenn Discord antwortet."""
        if self.connected:
            return True
        if not self.app_id.isdigit():
            return False
        for path in _candidates():
            if not self._open(path):
                continue
            try:
                self._send(0, {"v": 1, "client_id": self.app_id})
                op, data = self._recv()
                if data.get("evt") == "READY":
                    self.user = (data.get("data", {}).get("user", {}) or {}).get("username", "")
                    return True
            except (OSError, ValueError, struct.error):
                pass
            self.close()
        return False

    def set_activity(self, details: str, state: str = "", start: float | None = None, image: str = "",
                     image_text: str = "") -> bool:
        if not self.connect():
            return False
        activity: dict = {"details": details[:120], "timestamps": {"start": int(start or time.time())}}
        if state:
            activity["state"] = state[:120]
        if image:  # Schluessel eines hochgeladenen Bildes ODER eine https-Adresse
            activity["assets"] = {"large_image": image[:300], "large_text": image_text[:120] or "Legenden Insel"}
        return self._command({"pid": os.getpid(), "activity": activity})

    def clear(self) -> bool:
        if not self.connected:
            return False
        return self._command({"pid": os.getpid()})

    def _command(self, args: dict) -> bool:
        try:
            self._send(1, {"cmd": "SET_ACTIVITY", "args": args, "nonce": str(uuid.uuid4())})
            _op, data = self._recv()
            return data.get("evt") != "ERROR"
        except (OSError, ValueError, struct.error):
            self.close()
            return False

    def close(self) -> None:
        try:
            if self._io is not None:
                self._io.close()
        except OSError:
            pass
        self._io = None
