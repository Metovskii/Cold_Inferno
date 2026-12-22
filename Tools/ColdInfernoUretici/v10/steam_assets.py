"""Every Steam store and library graphic, from the key-art plates of Tools/Blender/ci_keyart.py.

    python steam_assets.py <folder with hero.png wide.png head.png tall.png icon.png>   -> Marketing/Steam/{magaza,kutuphane,simge,trailer}

Sizes follow Steamworks > Store Graphical Assets / Library Assets / Community and Client Icons (checked 22.12.2026).
Steam allows nothing but the game's name on capsules, and no text at all on the library hero.
"""
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "Marketing", "Steam")
FONT = os.path.join(HERE, "fonts", "Anton-Regular.ttf")
SRC = sys.argv[1]
INK = (4, 9, 22)

# file: size, plate, focus x, focus y, zoom, pixel size, logo (centre y, width share, lines) or None
SHEETS = {
    "magaza/header_capsule_920x430.png": ((920, 430), "head", 0.5, 0.36, 1.0, 1, (0.80, 0.74, 1)),
    "magaza/small_capsule_462x174.png": ((462, 174), "head", 0.5, 0.22, 1.0, 1, (0.66, 0.90, 1)),
    "magaza/main_capsule_1232x706.png": ((1232, 706), "wide", 0.5, 0.5, 1.0, 2, (0.82, 0.78, 1)),
    "magaza/vertical_capsule_748x896.png": ((748, 896), "tall", 0.5, 0.5, 1.0, 1, (0.77, 0.76, 2)),
    "magaza/page_background_1438x810.png": ((1438, 810), "head", 0.5, 0.5, 1.0, 2, None),
    "kutuphane/library_capsule_600x900.png": ((600, 900), "tall", 0.5, 0.5, 1.0, 1, (0.79, 0.84, 2)),
    "kutuphane/library_header_920x430.png": ((920, 430), "head", 0.5, 0.36, 1.0, 1, (0.80, 0.74, 1)),
    "kutuphane/library_hero_3840x1240.png": ((3840, 1240), "hero", 0.5, 0.5, 1.0, 4, None),
    "trailer/kapanis_1920x1080.png": ((1920, 1080), "wide", 0.5, 0.5, 1.0, 3, (0.82, 0.74, 1)),   # trailer end card
    "simge/shortcut_icon_512x512.png": ((512, 512), "icon", 0.5, 0.5, 1.0, 4, None),
    "simge/app_icon_184x184.jpg": ((184, 184), "icon", 0.5, 0.46, 1.1, 1, None),
}


def crop(img, size, fx, fy, zoom):
    w, h = size
    cw = min(img.width, img.height * w / h) / zoom
    ch = cw * h / w
    x = min(max(0, fx * img.width - cw / 2), img.width - cw)
    y = min(max(0, fy * img.height - ch / 2), img.height - ch)
    return img.resize(size, Image.LANCZOS, box=(x, y, x + cw, y + ch))


def pixelize(img, px):
    if px > 1:
        small = img.resize((img.width // px, img.height // px), Image.BOX)
        img = ImageEnhance.Contrast(small).enhance(1.08).resize(img.size, Image.NEAREST)
    return ImageEnhance.Color(img).enhance(1.18)


def logo(width, lines, px):
    """COLD INFERNO as RGBA, exactly `width` wide plus a margin: ice gradient, ink outline, drop shadow."""
    text = ["COLD INFERNO"] if lines == 1 else ["COLD", "INFERNO"]
    w = width // px
    size = 10
    while max(ImageFont.truetype(FONT, size + 1).getlength(t) for t in text) <= w:
        size += 1
    font = ImageFont.truetype(FONT, size)
    boxes = [font.getbbox(t) for t in text]
    cap, gap, pad = boxes[0][3] - boxes[0][1], int(size * 0.13), max(6, size // 5)
    W, H = w + pad * 2, cap * len(text) + gap * (len(text) - 1) + pad * 2
    mask, grad = Image.new("L", (W, H)), Image.new("RGB", (W, H))
    d, g = ImageDraw.Draw(mask), ImageDraw.Draw(grad)
    for i, (t, b) in enumerate(zip(text, boxes)):
        top = pad + i * (cap + gap)
        d.text(((W - (b[2] - b[0])) // 2 - b[0], top - b[1]), t, font=font, fill=255)
        for y in range(top, top + cap + 1):
            k = (y - top) / cap
            a, c, u = ((255, 255, 255), (170, 226, 255), k / 0.55) if k < 0.55 else ((108, 192, 250), (62, 140, 226), (k - 0.55) / 0.45)
            g.line((0, y, W, y), fill=tuple(int(p + (q - p) * u) for p, q in zip(a, c)))
    e = max(1, size // 34) * 2 + 1
    edge = mask.filter(ImageFilter.MaxFilter(e))
    shadow = ImageChops.offset(edge, 0, max(1, size // 22))
    out = Image.new("RGBA", (W, H))
    out.paste((*INK, 255), (0, 0), ImageChops.lighter(edge, shadow))
    out.paste(grad.convert("RGBA"), (0, 0), mask)
    return out.resize((W * px, H * px), Image.NEAREST)


def compose(size, plate, fx, fy, zoom, px, lg):
    img = pixelize(crop(plates[plate], size, fx, fy, zoom), px)
    w, h = size
    if not lg:
        return img
    cy, share, lines = lg
    mark = logo(int(w * share), lines, px)
    # darken behind the name so it reads at every size
    band = Image.new("L", size)
    reach = mark.height * 0.62
    ImageDraw.Draw(band).rectangle((0, cy * h - reach, w, h), fill=150 if w < 500 else 215)
    img = Image.composite(Image.new("RGB", size, INK), img, band.filter(ImageFilter.GaussianBlur(h * 0.09)))
    img = img.convert("RGBA")
    img.alpha_composite(mark, ((w - mark.width) // 2, min(h - mark.height, int(cy * h - mark.height / 2))))
    return img.convert("RGB")


plates = {n: Image.open(os.path.join(SRC, n + ".png")).convert("RGB") for n in ("hero", "wide", "head", "tall", "icon")}
for d in ("magaza", "kutuphane", "simge", "trailer"):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)
for name, spec in SHEETS.items():
    img = compose(*spec)
    if "page_background" in name:   # sits behind the page text: dark and quiet
        img = Image.blend(img.filter(ImageFilter.GaussianBlur(2)), Image.new("RGB", img.size, INK), 0.62)
    assert img.size == spec[0]
    img.save(os.path.join(OUT, name), **({"quality": 95} if name.endswith("jpg") else {}))
mark = logo(1200, 1, 4)
canvas = Image.new("RGBA", (1280, mark.height))
canvas.alpha_composite(mark, ((1280 - mark.width) // 2, 0))
canvas.save(os.path.join(OUT, "kutuphane", "library_logo_1280.png"))
print("ok", len(SHEETS) + 1)
