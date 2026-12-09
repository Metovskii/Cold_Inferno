"""Shared pixel-art helpers: outline, shading, preview sheets."""
from PIL import Image, ImageDraw, ImageFont

K = (22, 14, 14, 255)  # outline


def blank(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def outline(img, color=K):
    """Add a 1px outline around every opaque pixel (4-neighbour)."""
    w, h = img.size
    src = img.load()
    out = img.copy()
    dst = out.load()
    for y in range(h):
        for x in range(w):
            if src[x, y][3] != 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] != 0:
                    dst[x, y] = color
                    break
    return out


def shade_rows(img, base, light, dark):
    """Light from the left: per row, left third of `base` pixels -> light, right third -> dark."""
    w, h = img.size
    px = img.load()
    for y in range(h):
        xs = [x for x in range(w) if px[x, y][:3] == base[:3] and px[x, y][3]]
        if len(xs) < 3:
            continue
        lo, hi = min(xs), max(xs)
        span = hi - lo + 1
        for x in xs:
            t = (x - lo) / span
            if t < 0.28:
                px[x, y] = light
            elif t > 0.70:
                px[x, y] = dark
    return img


def tint(img, color, amount):
    """Blend every opaque pixel toward `color` (used for hit flash)."""
    out = img.copy()
    px = out.load()
    w, h = out.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a:
                px[x, y] = (
                    int(r + (color[0] - r) * amount),
                    int(g + (color[1] - g) * amount),
                    int(b + (color[2] - b) * amount),
                    a,
                )
    return out


def sheet(frames_by_row, fw, fh, cols):
    """Pack rows of frames into one grid sheet (transparent background)."""
    rows = len(frames_by_row)
    out = blank(fw * cols, fh * rows)
    for r, frames in enumerate(frames_by_row):
        for c, f in enumerate(frames):
            out.paste(f, (c * fw, r * fh), f)
    return out


def preview(frames_by_row, labels, fw, fh, cols, scale=6, title=""):
    """Upscaled contact sheet on a dark background with row labels."""
    pad, label_w, head = 12, 170, 44
    cw, ch = fw * scale, fh * scale
    W = label_w + cols * (cw + pad) + pad
    H = head + len(frames_by_row) * (ch + pad) + pad
    out = Image.new("RGB", (W, H), (34, 30, 30))
    d = ImageDraw.Draw(out)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
        small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    except OSError:
        font = small = ImageFont.load_default()
    d.text((pad, 12), title, fill=(235, 225, 210), font=font)
    for r, frames in enumerate(frames_by_row):
        y = head + r * (ch + pad)
        d.text((pad, y + ch // 2 - 9), labels[r], fill=(200, 190, 175), font=small)
        for c, f in enumerate(frames):
            x = label_w + c * (cw + pad)
            d.rectangle([x, y, x + cw - 1, y + ch - 1], fill=(52, 46, 46))
            big = f.resize((cw, ch), Image.NEAREST)
            out.paste(big, (x, y), big)
    return out
