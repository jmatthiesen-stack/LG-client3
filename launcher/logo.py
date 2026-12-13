"""Das Legenden-Insel-Logo (64x64 PNG, base64) - fuer Fenster-Symbol, exe und Menues."""
import base64
import io

from PIL import Image

DATA = "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAA0UlEQVR42u3bsQkCMRQG4Hdi5w7BORxBcAPB3hEcwBGcwA0E55HbwVpbCSLipUjM95dXvOIjyd3BnyGtdo/oOLPoPAB6B5jnD7bLy6SB59umbYCIiMM+/TTseBptgea3wGsWaf3VkPt4dQgCAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIAKM+Rt8alN0dqTN1mLNkVrz7smq6ZoFGiK1p5PTVZvAQAAAAAA4Dvg/26CWAFTVkCLt7+K/Q06BAEA6CpPtd4cOWI9MYwAAAAASUVORK5CYII="


def logo(size: int = 64) -> Image.Image:
    im = Image.open(io.BytesIO(base64.b64decode(DATA))).convert("RGBA")
    if size != 64:
        im = im.resize((size, size), Image.NEAREST)
    return im


def badge(size: int = 112, glow=(45, 226, 230)) -> Image.Image:
    """Logo als abgerundete App-Kachel mit weichem Leuchten (statt eines eckigen eingeklebten Bildes)."""
    from PIL import ImageDraw, ImageFilter
    pad = size // 4
    total = size + pad * 2
    out = Image.new("RGBA", (total, total), (0, 0, 0, 0))
    halo = Image.new("RGBA", (total, total), (0, 0, 0, 0))
    ImageDraw.Draw(halo).rounded_rectangle([pad - 2, pad - 2, pad + size + 2, pad + size + 2],
                                           radius=size // 4, fill=glow + (150,))
    out.alpha_composite(halo.filter(ImageFilter.GaussianBlur(pad * 0.55)))
    tile = logo(64).resize((size * 3, size * 3), Image.NEAREST).convert("RGBA")
    mask = Image.new("L", tile.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, tile.width - 1, tile.height - 1], radius=tile.width // 5, fill=255)
    tile.putalpha(mask)
    tile = tile.resize((size, size), Image.LANCZOS)
    out.alpha_composite(tile, (pad, pad))
    return out
