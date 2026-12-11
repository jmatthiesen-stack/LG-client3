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
