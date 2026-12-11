"""Programm-Symbol (Fenster, Taskleiste, exe) - wird mit Pillow gezeichnet, keine Bilddatei noetig."""
from __future__ import annotations

from PIL import Image


def make_icon(size: int = 256) -> Image.Image:
    """Das Legenden-Insel-Logo (Pixel-Look, deshalb ohne Glaettung vergroessert)."""
    import logo
    return logo.logo(size)


if __name__ == "__main__":  # python appicon.py  -> erzeugt icon.ico fuer die exe
    make_icon(256).save("icon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
