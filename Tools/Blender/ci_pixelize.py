"""Cold Inferno - turn Blender renders into pixel-art sprites (run with the system Python, needs Pillow and numpy).

    python Tools/Blender/ci_pixelize.py weapons        raw weapon renders -> SourceArt/ColdInferno/Art/Weapons
    python Tools/Blender/ci_pixelize.py enemies [Name] raw enemy frames   -> SourceArt/ColdInferno/Art/Enemies/T_<Sheet>.png
    python Tools/Blender/ci_pixelize.py pickups        raw pickup renders -> SourceArt/ColdInferno/Art/Pickups

Steps per frame: area downscale with premultiplied alpha, hard alpha edge, a shared palette per
weapon / per enemy (so all frames match), a light contrast lift and a 1 px dark outline.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageEnhance

PROJECT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
RAW = os.path.join(PROJECT, "SourceArt", "ColdInferno", "Blender")
ART = os.path.join(PROJECT, "SourceArt", "ColdInferno", "Art")
OUTLINE = (14, 14, 22, 255)


def downscale(img, size):
    """Area-average downscale that does not bleed the transparent background into the edges."""
    pre = img.convert("RGBa").resize(size, Image.BOX)
    return pre.convert("RGBA")


def harden(img, cut=110):
    a = np.array(img)
    solid = a[..., 3] >= cut
    a[..., 3] = 255
    a[~solid] = 0
    return Image.fromarray(a)


def lift(img, contrast=1.12, saturation=1.15):
    rgb = img.convert("RGB")
    rgb = ImageEnhance.Contrast(rgb).enhance(contrast)
    rgb = ImageEnhance.Color(rgb).enhance(saturation)
    out = rgb.convert("RGBA")
    out.putalpha(img.getchannel("A"))
    return out


def build_palette(frames, colors):
    """One palette for a set of frames: quantize a strip of all opaque pixels together."""
    strip_w = sum(f.width for f in frames)
    strip = Image.new("RGB", (strip_w, max(f.height for f in frames)), (0, 0, 0))
    x = 0
    for f in frames:
        bg = Image.new("RGB", f.size, (0, 0, 0))
        bg.paste(f.convert("RGB"), mask=f.getchannel("A"))
        strip.paste(bg, (x, 0))
        x += f.width
    return strip.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)


def apply_palette(img, pal):
    q = img.convert("RGB").quantize(palette=pal, dither=Image.Dither.NONE).convert("RGBA")
    q.putalpha(img.getchannel("A"))
    return q


def outline(img, color=OUTLINE):
    a = np.array(img)
    solid = a[..., 3] > 0
    src = np.pad(solid & (a[..., :3] != color[:3]).any(-1), 1)
    near = src[1:-1, 2:] | src[1:-1, :-2] | src[2:, 1:-1] | src[:-2, 1:-1]
    a[near & ~solid] = color
    return Image.fromarray(a)


def pixelize_set(paths, size, colors=48, cut=110, edge=True):
    frames = [lift(harden(downscale(Image.open(p).convert("RGBA"), size), cut)) for p in paths]
    pal = build_palette(frames, colors)
    return [outline(apply_palette(f, pal)) if edge else apply_palette(f, pal) for f in frames]


# ------------------------------------------------------------------ weapons
WEAPON_SIZE = (480, 240)


def weapons():
    src = os.path.join(RAW, "Weapons", "raw")
    dst = os.path.join(ART, "Weapons")
    names = sorted(f for f in os.listdir(src) if f.endswith(".png"))
    groups = {}
    for n in names:
        groups.setdefault(n.split("_")[1], []).append(n)
    for weapon, files in groups.items():
        out = pixelize_set([os.path.join(src, f) for f in files], WEAPON_SIZE, colors=80)
        for f, img in zip(files, out):
            img.save(os.path.join(dst, f))
        print(f"{weapon}: {len(files)} kare")


# ------------------------------------------------------------------ enemies
def enemies(only=None):
    """Each enemy folder holds frames <row>_<col>.png plus layout.json {sheet, cell:[w,h], cols, rows, colors}."""
    root = os.path.join(RAW, "Enemies", "raw")
    for name in sorted(os.listdir(root)):
        if only and name not in only:
            continue
        folder = os.path.join(root, name)
        layout = json.load(open(os.path.join(folder, "layout.json"), encoding="utf-8"))
        cw, ch = layout["cell"]
        files = sorted(f for f in os.listdir(folder) if f.endswith(".png"))
        frames = pixelize_set([os.path.join(folder, f) for f in files], (cw, ch), colors=layout.get("colors", 40),
                              cut=layout.get("cut", 110))
        sheet = Image.new("RGBA", (cw * layout["cols"], ch * layout["rows"]), (0, 0, 0, 0))
        for f, img in zip(files, frames):
            row, col = (int(v) for v in os.path.splitext(f)[0].split("_"))
            sheet.paste(img, (col * cw, row * ch))
        sheet.save(os.path.join(ART, "Enemies", layout["sheet"] + ".png"))
        print(f"{name}: {len(files)} kare -> {layout['sheet']} {sheet.size}")


# ------------------------------------------------------------------ pickups
def pickups():
    """Trimmed to the drawing: the game sizes a pickup by its texture."""
    src = os.path.join(RAW, "Pickups", "raw")
    for f in sorted(os.listdir(src)):
        raw = Image.open(os.path.join(src, f)).convert("RGBA")
        img = lift(harden(downscale(raw, (raw.width // 4, raw.height // 4))))
        x0, y0, x1, y1 = img.getbbox()
        img = img.crop((x0 - 1, y0 - 1, x1 + 1, y1 + 1))
        outline(apply_palette(img, build_palette([img], 64))).save(os.path.join(ART, "Pickups", f))
        print(f, img.size)


# ------------------------------------------------------------------ decor
def decor(only=None):
    """Raw prop renders -> Art/Decor at twice the v0.10 resolution, fitted into the footprint of the old drawing.

    Blender/Decor/footprint.json keeps canvas size and drawing box of every v0.10 sprite, so the maps keep their sizes."""
    src = os.path.join(RAW, "Decor", "raw")
    dst = os.path.join(ART, "Decor")
    spec = os.path.join(RAW, "Decor", "footprint.json")
    if not os.path.exists(spec):
        boxes = {}
        for f in sorted(os.listdir(dst)):
            if f.endswith(".png"):
                im = Image.open(os.path.join(dst, f)).convert("RGBA")
                boxes[f[:-4]] = [list(im.size), list(im.getbbox())]
        json.dump(boxes, open(spec, "w"), indent=0)
    foot = json.load(open(spec))
    sets = {}
    for f in sorted(os.listdir(src)):
        n = f[:-4]
        if n in foot and (not only or n[2:].rsplit("_", 1)[0] in only or n[2:] in only):
            sets.setdefault(n[:-2] if n[-2:] in ("_0", "_1", "_2") else n, []).append(n)
    for names in sets.values():
        raw = [Image.open(os.path.join(src, n + ".png")).convert("RGBA") for n in names]
        # Frames of one animation share the scale and the foot line: they are framed differently because the flames move.
        crops = [r.crop(r.getchannel("A").point(lambda a: 255 if a > 90 else 0).getbbox()) for r in raw]
        out = []
        for n, c in zip(names, crops):
            (cw, ch), _ = foot[n]
            x0 = min(foot[m][1][0] for m in names)
            y0 = min(foot[m][1][1] for m in names)
            x1 = max(foot[m][1][2] for m in names)
            y1 = max(foot[m][1][3] for m in names)
            bw, bh = (x1 - x0) * 2 - 2, (y1 - y0) * 2 - 2
            # thin props may grow a little wider than the old drawing, inside the canvas
            k = min((cw * 2 - 4) / c.width, bh / c.height) if bw / bh < 0.8 else min((bw * 1.06) / c.width, (ch * 2 - 4) / c.height)
            k = min(k, (cw * 2 - 2) / c.width, (ch * 2 - 2) / c.height)
            out.append((n, c, k, (x0 + x1) if n[2:] not in ("Cart",) else cw, y1 * 2 - 1))
        k = min(o[2] for o in out)
        imgs = []
        for n, c, _, cx, foot_y in out:
            (cw, ch), _b = foot[n]
            im = lift(harden(downscale(c, (max(1, round(c.width * k)), max(1, round(c.height * k)))), 120), 1.1, 1.12)
            sheet = Image.new("RGBA", (cw * 2, ch * 2), (0, 0, 0, 0))
            x = min(max(round(cx - im.width / 2), 1), cw * 2 - im.width - 1)
            sheet.paste(im, (x, max(1, min(foot_y, ch * 2 - 1) - im.height)))
            imgs.append((n, sheet))
        pal = build_palette([i for _, i in imgs], 72)
        for n, im in imgs:
            outline(apply_palette(im, pal)).save(os.path.join(dst, n + ".png"))
    print("decor", sum(map(len, sets.values())))


if __name__ == "__main__":
    kind = sys.argv[1] if len(sys.argv) > 1 else "weapons"
    if kind == "weapons":
        weapons()
    elif kind == "pickups":
        pickups()
    elif kind == "decor":
        decor(sys.argv[2:] or None)
    elif kind == "enemies":
        enemies(sys.argv[2:] or None)
