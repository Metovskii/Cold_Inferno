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


if __name__ == "__main__":
    kind = sys.argv[1] if len(sys.argv) > 1 else "weapons"
    if kind == "weapons":
        weapons()
    elif kind == "pickups":
        pickups()
    elif kind == "enemies":
        enemies(sys.argv[2:] or None)
