"""Pixel-art toolkit for Cold Inferno v0.9 (matches the existing banded 3-tone + black outline style)."""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw

K = (16, 12, 20, 255)
OUT = "/home/claude/v9/out"
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def C(*rgb, a=255):
    if len(rgb) == 4:
        rgb, a = rgb[:3], rgb[3]
    return tuple(int(max(0, min(255, v))) for v in rgb) + (int(max(0, min(255, a))),)


def ramp3(base, k=0.35):
    """light / base / dark from one colour."""
    r, g, b = base[:3]
    light = C(r + (255 - r) * k * 0.6 + 10, g + (255 - g) * k * 0.6 + 10, b + (255 - b) * k * 0.6 + 10)
    dark = C(r * (1 - k), g * (1 - k), b * (1 - k))
    return light, C(r, g, b), dark


def blank(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def save(folder, name, img):
    d = os.path.join(OUT, folder)
    os.makedirs(d, exist_ok=True)
    img.save(os.path.join(d, name + ".png"))


def mask_of(size, fn):
    m = Image.new("L", size, 0)
    fn(ImageDraw.Draw(m))
    return np.array(m) > 0


def band_fill(img, mask, ramp, lo=0.3, hi=0.68, vertical=False):
    """Fill mask with a 3-tone ramp, light on the left (or top), dark on the right (or bottom)."""
    a = np.array(img)
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return img
    light, base, dark = ramp
    if vertical:
        for x in np.unique(xs):
            col = ys[xs == x]
            t0, t1 = col.min(), col.max() + 1
            for y in col:
                t = (y - t0) / max(t1 - t0, 1)
                a[y, x] = light if t < lo else dark if t > hi else base
    else:
        for y in np.unique(ys):
            row = xs[ys == y]
            l, r = row.min(), row.max() + 1
            for x in row:
                t = (x - l) / max(r - l, 1)
                a[y, x] = light if t < lo else dark if t > hi else base
    return Image.fromarray(a).copy()


def poly(img, pts, ramp, **kw):
    m = mask_of(img.size, lambda d: d.polygon(pts, fill=255))
    return band_fill(img, m, ramp, **kw)


def ellipse(img, box, ramp, **kw):
    m = mask_of(img.size, lambda d: d.ellipse(box, fill=255))
    return band_fill(img, m, ramp, **kw)


def rect(img, box, ramp, **kw):
    m = mask_of(img.size, lambda d: d.rectangle(box, fill=255))
    return band_fill(img, m, ramp, **kw)


def flat(img, fn, col):
    d = ImageDraw.Draw(img)
    fn(d, col)
    return img


def outline(img, col=K):
    a = np.array(img)
    m = a[..., 3] > 0
    from scipy import ndimage
    ring = ndimage.binary_dilation(m, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])) & ~m
    a[ring] = col
    return Image.fromarray(a).copy()


def glow(img, cx, cy, r, col, strength=0.8):
    """Soft additive glow (for cores, orbs, eyes) – quantised to keep the pixel look."""
    a = np.array(img).astype(float)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / max(r, 0.5)
    t = np.clip(1 - d, 0, 1) ** 1.6 * strength
    t = np.round(t * 4) / 4
    for c in range(3):
        a[..., c] = a[..., c] + (col[c] - a[..., c]) * t * (a[..., 3] > 0)
    add = (a[..., 3] == 0) & (t > 0.24)
    a[add, :3] = np.array(col[:3]) * 1.0
    a[add, 3] = np.clip(t[add] * 255 * 1.2, 0, 255)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).copy()


def tint(img, col, amount):
    a = np.array(img).astype(float)
    m = a[..., 3] > 0
    for c in range(3):
        a[..., c][m] += (col[c] - a[..., c][m]) * amount
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).copy()


def flash(img):
    return tint(img, (255, 255, 255), 0.6)


def noise(img, seed, amount):
    rng = np.random.default_rng(seed)
    a = np.array(img).astype(int)
    n = rng.integers(-amount, amount + 1, a.shape[:2])
    for c in range(3):
        a[..., c] += n
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).copy()


def dissolve(img, k, seed, rise=0, col=None):
    """Death helper: drops a share k of pixels, shifts the rest up/down."""
    rng = random.Random(seed)
    src = img.load()
    out = blank(*img.size)
    dst = out.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            if src[x, y][3] and rng.random() > k:
                ny = max(0, min(h - 1, y - rise + rng.randint(-1, 1) * (k > 0.3)))
                dst[x, ny] = src[x, y] if not col or rng.random() > k else col
    return out


def sheet(rows, fw, fh, cols):
    out = blank(fw * cols, fh * len(rows))
    for r, frames in enumerate(rows):
        for c, f in enumerate(frames):
            out.paste(f, (c * fw, r * fh), f)
    return out


def preview(img, scale, path, bg=(30, 34, 44)):
    big = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    canvas = Image.new("RGBA", big.size, bg + (255,))
    canvas.alpha_composite(big)
    canvas.convert("RGB").save(path)


def tile_noise_tex(w, h, base, seed, amount=6):
    img = Image.new("RGBA", (w, h), C(*base))
    return noise(img, seed, amount)
