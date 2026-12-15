"""Cold Inferno cover art v4: the Blender key-art renders (SourceArt/ColdInferno/Blender/Cover, made with the game's own
enemy models in a gothic ice hall) turned into the game's pixel look, with the pixel-font logo, in every store size.

    python cover_v4.py          -> Marketing/ColdInferno_*.png (cover, capsules, header, vertical, no-logo)
"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
RAW = os.path.join(ROOT, "SourceArt", "ColdInferno", "Blender", "Cover")
OUT = os.path.join(ROOT, "Marketing")
# Anton (OFL): the pixel font's C reads as an O at logo size, so the logo is Anton drawn at pixel resolution
FONT = os.path.join(HERE, "fonts", "Anton-Regular.ttf")

ICE_TOP = (240, 252, 255)
ICE_BOTTOM = (120, 200, 245)
INK = (6, 12, 28)

# name: (width, height, source, focus x, focus y, zoom, logo: None or (centre y, text height share, lines))
SIZES = {
    "ColdInferno_Cover_1920x1080.png": (1920, 1080, "wide", 0.5, 0.45, 1.0, (0.85, 0.17, 1)),
    "ColdInferno_Cover_NoLogo_1920x1080.png": (1920, 1080, "wide", 0.5, 0.45, 1.0, None),
    "ColdInferno_Capsule_920x430.png": (920, 430, "wide", 0.5, 0.42, 1.0, (0.82, 0.24, 1)),
    "ColdInferno_Capsule_616x353.png": (616, 353, "wide", 0.5, 0.42, 1.0, (0.82, 0.24, 1)),
    "ColdInferno_Header_460x215.png": (460, 215, "wide", 0.5, 0.40, 1.0, (0.80, 0.27, 1)),
    "ColdInferno_Cover_630x500.png": (630, 500, "wide", 0.5, 0.45, 1.0, (0.85, 0.15, 1)),
    "ColdInferno_Vertical_600x900.png": (600, 900, "tall", 0.5, 0.50, 1.0, (0.14, 0.10, 2)),
}


def crop_to(img, w, h, fx, fy, zoom):
    """Largest crop of img with the aspect w:h (divided by zoom) centred on (fx, fy), scaled to w x h."""
    sw, sh = img.size
    aspect = w / h
    cw = min(sw, sh * aspect) / zoom
    ch = cw / aspect
    x0 = min(max(0, fx * sw - cw / 2), sw - cw)
    y0 = min(max(0, fy * sh - ch / 2), sh - ch)
    return img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((w, h), Image.LANCZOS)


def pixelize(img, px):
    """The game's look: area downscale, a light contrast lift, nearest-neighbour back up."""
    if px <= 1:
        return img
    w, h = img.size
    small = img.resize((max(1, w // px), max(1, h // px)), Image.BOX)
    small = ImageEnhance.Contrast(small).enhance(1.12)
    small = ImageEnhance.Color(small).enhance(1.1)
    return small.resize((small.width * px, small.height * px), Image.NEAREST).resize((w, h), Image.NEAREST)


def grade(img, logo_y):
    """Vignette plus a dark band behind the logo so it reads on the bright floor or windows."""
    w, h = img.size
    vign = Image.radial_gradient("L").resize((w, h))
    vign = vign.point(lambda v: int(min(255, max(0, (v - 90) * 1.25))))
    out = Image.composite(Image.new("RGB", (w, h), INK), img, vign.point(lambda v: int(v * 0.75)))
    if logo_y is not None:
        band = Image.new("L", (w, h), 0)
        bd = ImageDraw.Draw(band)
        cy = logo_y * h
        bd.rectangle((0, cy - h * 0.16, w, cy + h * 0.16), fill=200)
        band = band.filter(ImageFilter.GaussianBlur(h * 0.07))
        out = Image.composite(Image.new("RGB", (w, h), INK), out, band)
    return out


def logo(img, cy, share, lines, px):
    """COLD INFERNO, drawn small and scaled up by px so its pixels match the picture."""
    w, h = img.size
    text = ["COLD INFERNO"] if lines == 1 else ["COLD", "INFERNO"]
    lw, lh = w // px, h // px
    size = max(8, int(share * h / px))
    font = ImageFont.truetype(FONT, size)
    widest = max(font.getbbox(t)[2] - font.getbbox(t)[0] for t in text)
    while widest > lw * 0.9 and size > 8:   # never wider than 90 % of the picture
        size -= 1
        font = ImageFont.truetype(FONT, size)
        widest = max(font.getbbox(t)[2] - font.getbbox(t)[0] for t in text)
    line_h = int(size * 1.15)
    mask = Image.new("L", (lw, lh), 0)
    md = ImageDraw.Draw(mask)
    top = int(cy * lh - line_h * len(text) / 2)
    for i, t in enumerate(text):
        b = font.getbbox(t)
        md.text(((lw - (b[2] - b[0])) // 2 - b[0], top + i * line_h - b[1] + (line_h - (b[3] - b[1])) // 2), t, font=font, fill=255)
    # ice gradient fill, top to bottom of the text block
    grad = Image.new("RGB", (lw, lh))
    gd = ImageDraw.Draw(grad)
    y0, y1 = top, top + line_h * len(text)
    for y in range(lh):
        t = min(1.0, max(0.0, (y - y0) / max(1, y1 - y0)))
        gd.line((0, y, lw, y), fill=tuple(int(a + (b - a) * t) for a, b in zip(ICE_TOP, ICE_BOTTOM)))
    outline = mask.filter(ImageFilter.MaxFilter(3))
    shadow = Image.new("L", (lw, lh), 0)
    shadow.paste(outline, (1, 2))
    layer = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
    layer.paste((*INK, 200), (0, 0), shadow)
    layer.paste((*INK, 255), (0, 0), outline)
    layer.paste(grad, (0, 0), mask)
    glow = mask.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.55))
    big_glow = glow.resize((w, h), Image.BILINEAR)
    base = Image.composite(Image.new("RGB", (w, h), (110, 210, 255)), img, big_glow)
    big = layer.resize((lw * px, lh * px), Image.NEAREST)
    canvas = base.convert("RGBA")
    canvas.alpha_composite(big, (0, 0))
    return canvas.convert("RGB")


def main():
    sources = {"wide": Image.open(os.path.join(RAW, "cover_wide.png")).convert("RGB"),
               "tall": Image.open(os.path.join(RAW, "cover_tall.png")).convert("RGB")}
    for name, (w, h, src, fx, fy, zoom, lg) in SIZES.items():
        px = max(1, round(min(w, h * 16 / 9) / 480))   # 4 at 1920, 2 at 920, 1 at 460
        img = crop_to(sources[src], w, h, fx, fy, zoom)
        img = pixelize(img, px)
        img = grade(img, lg[0] if lg else None)
        if lg:
            img = logo(img, lg[0], lg[1], lg[2], px)
        img.save(os.path.join(OUT, name))
        print(name, px)


if __name__ == "__main__":
    main()
