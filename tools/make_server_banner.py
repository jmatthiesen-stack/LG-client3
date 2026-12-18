"""Erzeugt die Banner-Bilder fuer legendeninsel.net (Launcher-Banner, Serverliste-Banner, server-icon.png).
Aufruf:  python3 tools/make_server_banner.py   -> schreibt nach launcher/server_banners/ und dist_banners/"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "launcher"))
import logo  # noqa: E402
import scene  # noqa: E402

FONT = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf"
CREAM, GOLD, AQUA = (241, 242, 248), (255, 184, 77), (45, 226, 230)


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def background(w, h):
    grad = Image.linear_gradient("L").rotate(90).resize((w, h))
    left = Image.new("RGB", (w, h), (30, 22, 70))
    right = Image.new("RGB", (w, h), (10, 12, 28))
    img = Image.composite(left, right, grad).convert("RGBA")
    art = scene.profile_art(w // 2 * 2, h * 2, "#2DE2E6", 7).convert("RGBA").resize((w // 2 + h, h), Image.LANCZOS)
    ramp = Image.linear_gradient("L").rotate(90, expand=True).resize(art.size)
    ramp = ramp.point(lambda v: min(255, int(v * 2.2)))              # weicher Uebergang am linken Rand
    from PIL import ImageChops
    art.putalpha(ImageChops.multiply(art.getchannel("A").point(lambda v: int(v * 0.6)), ramp))
    img.alpha_composite(art, (w - art.width, 0))
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    d.ellipse((-h, -h // 2, h * 2, h * 2), fill=(139, 124, 255, 60))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(h // 4)))
    return img


def text_with_shadow(img, xy, text, f, fill):
    d = ImageDraw.Draw(img)
    x, y = xy
    d.text((x + max(1, f.size // 22), y + max(1, f.size // 22)), text, font=f, fill=(0, 0, 0, 170))
    d.text(xy, text, font=f, fill=fill)


def fit(text, path, size, max_w):
    """Groesste Schrift <= size, deren Text in max_w passt."""
    d = ImageDraw.Draw(Image.new("RGB", (4, 4)))
    while size > 8:
        f = font(path, size)
        if d.textlength(text, font=f) <= max_w:
            return f
        size -= 2
    return font(path, 8)


def banner(w, h, sub=True):
    img = background(w, h)
    bs = int(min(h * 0.86, w * 0.2))
    badge = logo.badge(bs, glow=AQUA)
    img.alpha_composite(badge, (int(h * 0.04), (h - badge.height) // 2))
    x = int(h * 0.04) + badge.width - bs // 6
    avail = w - x - int(h * 0.12)
    big = fit("LEGENDEN INSEL", FONT, int(h * (0.4 if sub else 0.5)), avail)
    d = ImageDraw.Draw(img)
    y = int(h * (0.14 if sub else 0.22))
    text_with_shadow(img, (x, y), "LEGENDEN", big, CREAM)
    wl = d.textlength("LEGENDEN ", font=big)
    text_with_shadow(img, (x + wl, y), "INSEL", big, GOLD)
    if sub:
        small = fit("legendeninsel.net  \u00b7  Java & Bedrock", FONT_REG, int(h * 0.2), avail)
        text_with_shadow(img, (x + 2, int(h * 0.66)), "legendeninsel.net  \u00b7  Java & Bedrock", small, AQUA)
    return img.convert("RGB")


def icon(size=64):
    im = Image.new("RGBA", (size, size), (12, 14, 30, 255))
    im.alpha_composite(logo.logo(size))
    return im.convert("RGB")


if __name__ == "__main__":
    out1, out2 = ROOT / "launcher" / "server_banners", ROOT / "dist_banners"
    out1.mkdir(exist_ok=True)
    out2.mkdir(exist_ok=True)
    banner(1220, 144).save(out1 / "legendeninsel.png")            # Launcher (610x72 in doppelter Schaerfe)
    banner(1200, 300).save(out2 / "legendeninsel-banner-1200x300.png")
    banner(936, 120, sub=False).save(out2 / "legendeninsel-banner-468x60.png")   # 2x
    icon().save(out2 / "server-icon.png")
    icon(512).save(out2 / "discord-icon-512.png")                  # Bild fuer den Discord-Status
    print("ok")
