"""Cold Inferno v0.8 art: cryo cannon (first person + pickup), ice spear and burst FX, explosive ice crystal,
ice bat sheet, red/blue keys, rating stars. Uses doomweapons.py's dithered layer style for the weapon."""
import math
import os
import random
import sys
from PIL import Image, ImageDraw

import doomweapons as dw
from doomweapons import Layer, STEEL, CX, W, H, OUT_GUN

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
ICE = [(30, 70, 110), (60, 130, 180), (110, 190, 230), (170, 230, 250), (225, 250, 255), (255, 255, 255)]
VIOLET = [(30, 14, 52), (56, 28, 96), (92, 52, 150), (130, 84, 200), (176, 130, 240)]
ICE_FLASH = [(40, 90, 150, 255), (110, 200, 245, 255), (210, 248, 255, 255), (255, 255, 255, 255)]


def save(folder, name, img):
    os.makedirs(os.path.join(OUT, folder), exist_ok=True)
    img.save(os.path.join(OUT, folder, name + ".png"))


def outline(img, col=(10, 12, 20, 255)):
    src = img.load()
    out = img.copy()
    dst = out.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            if src[x, y][3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3]:
                    dst[x, y] = col
                    break
    return out


# ------------------------------------------------------------------ cryo cannon, first person
def spear(L, tip_y, base_y, width=7):
    """Loaded ice spear: faceted crystal pointing into the screen."""
    L.poly([(CX - width, base_y), (CX + width, base_y), (CX + 2, tip_y + 6), (CX, tip_y), (CX - 2, tip_y + 6)], ICE, lo=0.35, hi=1.0)
    L.poly([(CX, tip_y + 2), (CX + width - 1, base_y), (CX + 1, base_y)], ICE, lo=0.2, hi=0.55)
    L.line((CX - 2, tip_y + 8), (CX - 3, base_y - 2), (*ICE[5], 255))


def cryo_cannon(dy=0, spear_len=1.0, glow=0):
    L = Layer()
    y0, y1 = 100 + dy, 58 + dy
    # side frost tanks
    for sx in (-1, 1):
        L.ellipse((CX + sx * 30 - 9, y0 - 26, CX + sx * 30 + 9, y0 + 4), ICE, lo=0.2, hi=0.85)
        L.ellipse((CX + sx * 30 - 5, y0 - 21, CX + sx * 30 + 1, y0 - 12), ICE, lo=0.9, hi=1.0)
        L.poly([(CX + sx * 22, y0 - 8), (CX + sx * 30, y0 - 8), (CX + sx * 30, y0 - 4), (CX + sx * 22, y0 - 4)], STEEL, lo=0.3, hi=0.6)
    # main body: wide, flat-topped launcher
    L.poly([(CX - 24, y0), (CX + 24, y0), (CX + 16, y1), (CX - 16, y1)], STEEL, lo=0.1, hi=0.75)
    L.poly([(CX - 24, y0), (CX + 24, y0), (CX + 24, y0 + 10), (CX - 24, y0 + 10)], STEEL, lo=0.05, hi=0.3)
    # violet energy rings
    c = VIOLET[min(4, 2 + glow)]
    for f in (0.3, 0.62):
        y = int(y0 - (y0 - y1) * f)
        hw = 24 - 8 * f
        L.line((CX - hw + 2, y), (CX + hw - 2, y), (*c, 255), 2)
    # launch rail and muzzle claws
    L.poly([(CX - 6, y1 + 2), (CX + 6, y1 + 2), (CX + 5, y1 - 6), (CX - 5, y1 - 6)], STEEL, lo=0.3, hi=0.9)
    for sx in (-1, 1):
        L.poly([(CX + sx * 15, y1 + 1), (CX + sx * 10, y1 + 1), (CX + sx * 8, y1 - 9), (CX + sx * 11, y1 - 11)], STEEL, lo=0.25, hi=0.85)
    # frost rime on top edges
    rng = random.Random(5)
    for _ in range(26):
        x = rng.randint(CX - 22, CX + 22)
        y = rng.randint(y1, y0 - 2)
        if abs(x - CX) > 16 - (y - y1) * 0.2:
            L.a[y, x] = (*ICE[rng.randint(3, 5)], 255)
    if spear_len > 0:
        spear(L, int(y1 - 6 - 30 * spear_len), y1 - 2)
    return L.image(OUT_GUN), (CX, y1 - 10)


def build_cryo():
    frames = [dw.frame(cryo_cannon()),
              dw.frame(cryo_cannon(-7, 0.0, 2), None, 24, ICE_FLASH, 11),
              dw.frame(cryo_cannon(-4, 0.0, 1), None, 12, ICE_FLASH, 12),
              dw.frame(cryo_cannon(-1, 0.55, 0))]
    frames = dw.settle(frames)
    return {"Idle": frames[:1], "Fire": frames[1:]}


def pickup_cryo():
    L = Layer(dither=0.6)
    x0, y0 = 26, 58
    L.poly([(x0 - 14, y0 + 7), (x0, y0 + 3), (x0, y0 + 11)], ICE, lo=0.5, hi=1.0)                                # spear tip out of the front
    L.poly([(x0, y0 + 2), (x0 + 60, y0), (x0 + 64, y0 + 4), (x0 + 64, y0 + 16), (x0, y0 + 14)], STEEL, light=(0, -1), lo=0.15, hi=0.85)
    for x in (x0 + 18, x0 + 38):
        L.line((x, y0 + 1), (x, y0 + 15), (*VIOLET[3], 255), 2)
    L.ellipse((x0 + 22, y0 - 8, x0 + 46, y0 + 2), ICE, lo=0.3, hi=0.95)                                          # frost tank
    L.poly([(x0 + 44, y0 + 15), (x0 + 56, y0 + 14), (x0 + 61, y0 + 36), (x0 + 50, y0 + 37)], STEEL, light=(-1, -0.2), lo=0.15, hi=0.7)
    L.poly([(x0 + 34, y0 + 15), (x0 + 45, y0 + 15), (x0 + 44, y0 + 22), (x0 + 35, y0 + 22)], STEEL, lo=0.3, hi=0.6)
    L.flat([(x0 + 36, y0 + 16), (x0 + 43, y0 + 16), (x0 + 42, y0 + 20), (x0 + 37, y0 + 20)], (0, 0, 0, 0))
    img = L.image(OUT_GUN)
    return img.crop(img.getbbox())


# ------------------------------------------------------------------ FX
def ice_spear_frames():
    out = []
    for k in range(4):
        img = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        a = math.radians(k * 22.5)
        pts = []
        for i, r in enumerate((11, 4, 11, 4)):
            ang = a + i * math.pi / 2
            pts.append((12 + r * math.cos(ang), 12 + r * math.sin(ang)))
        d.polygon(pts, fill=ICE[3] + (255,))
        d.polygon([pts[0], pts[1], (12, 12)], fill=ICE[5] + (255,))
        d.polygon([pts[2], pts[3], (12, 12)], fill=ICE[1] + (255,))
        for _ in range(3):
            d.point([(random.randint(3, 20), random.randint(3, 20))], fill=(255, 255, 255, 255))
        out.append(outline(img, (20, 50, 90, 255)))
    return out


def ice_burst_frames():
    out = []
    rng = random.Random(9)
    shards = [(rng.uniform(0, 2 * math.pi), rng.uniform(0.6, 1.0), rng.randint(2, 4)) for _ in range(14)]
    for k in range(6):
        img = Image.new("RGBA", (48, 48), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        t = (k + 1) / 6
        if k < 3:
            r = 6 + 10 * t
            d.ellipse([24 - r, 24 - r, 24 + r, 24 + r], fill=ICE[4] + (255,) if k == 0 else ICE[3] + (200,))
        for ang, sp, s in shards:
            r = 4 + 20 * t * sp
            x, y = 24 + r * math.cos(ang), 24 + r * math.sin(ang) + 6 * t * t
            col = ICE[5] if k < 2 else ICE[3] if k < 4 else ICE[2]
            d.polygon([(x, y - s), (x + s * 0.6, y), (x, y + s), (x - s * 0.6, y)], fill=col + (255,))
        out.append(img)
    return out


def explosive_crystal(pulse):
    """Unstable ice crystal: pale ice with an orange core and cracks, so it reads as 'shoot me'."""
    img = Image.new("RGBA", (32, 44), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([4, 38, 28, 43], fill=(14, 24, 30, 170))
    d.polygon([(16, 1), (25, 14), (24, 38), (8, 38), (7, 14)], fill=ICE[3] + (255,))
    d.polygon([(16, 1), (25, 14), (24, 38), (16, 38)], fill=ICE[2] + (255,))
    d.polygon([(4, 22), (9, 18), (10, 38), (3, 38)], fill=ICE[2] + (255,))
    d.polygon([(28, 24), (23, 19), (22, 38), (29, 38)], fill=ICE[1] + (255,))
    core = [(255, 150, 40, 255), (255, 200, 90, 255)][pulse]
    d.ellipse([11, 16, 21, 30], fill=core)
    d.ellipse([13, 19, 19, 26], fill=(255, 240, 190, 255))
    for p0, p1 in (((16, 6), (14, 16)), ((22, 12), (19, 19)), ((10, 32), (13, 27)), ((20, 34), (18, 28))):
        d.line([p0, p1], fill=(255, 120, 40, 255))
    d.line([(9, 10), (10, 30)], fill=ICE[5] + (255,))
    return outline(img)


# ------------------------------------------------------------------ ice bat 32x24
BAT_BODY, BAT_BODY_D = (40, 34, 84, 255), (22, 18, 50, 255)
BAT_WING, BAT_WING_L = (60, 130, 180, 230), (150, 220, 245, 230)


def bat(flap, pose="fly"):
    img = Image.new("RGBA", (32, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cy = 12 + (1 if pose == "fly" and flap in (1, 2) else 0)
    # wings: flap is 0 (up) .. 3 (down)
    tip_y = [2, 7, 13, 18][flap] if pose != "dive" else 4
    for sx in (-1, 1):
        root = (16 + sx * 3, cy - 1)
        tip = (16 + sx * 15, tip_y)
        mid = (16 + sx * 9, (cy + tip_y) // 2 - 2)
        d.polygon([root, mid, tip, (16 + sx * 12, cy + 4), (16 + sx * 7, cy + 2), (16 + sx * 4, cy + 4)], fill=BAT_WING)
        d.line([root, mid, tip], fill=BAT_WING_L)
        d.line([mid, (16 + sx * 9, cy + 3)], fill=BAT_WING_L)
    # body and head
    d.ellipse([12, cy - 4, 20, cy + 6], fill=BAT_BODY)
    d.ellipse([16, cy - 3, 20, cy + 6], fill=BAT_BODY_D)
    d.polygon([(13, cy - 4), (14, cy - 8), (15, cy - 4)], fill=BAT_BODY)
    d.polygon([(17, cy - 4), (18, cy - 8), (19, cy - 4)], fill=BAT_BODY)
    eye = (140, 255, 255, 255)
    d.point([(14, cy - 1), (18, cy - 1)], fill=eye)
    if pose == "dive":
        d.rectangle([14, cy + 2, 18, cy + 4], fill=(10, 6, 20, 255))
        d.point([(14, cy + 2), (18, cy + 2), (15, cy + 4), (17, cy + 4)], fill=(235, 245, 255, 255))
    else:
        d.point([(15, cy + 2), (17, cy + 2)], fill=(235, 245, 255, 255))
    return img


def bat_death():
    frames = []
    base = bat(1)
    for k in range(3):
        f = Image.new("RGBA", (32, 24), (0, 0, 0, 0))
        rng = random.Random(k)
        src = base.load()
        dst = f.load()
        for y in range(24):
            for x in range(32):
                if src[x, y][3] and rng.random() > 0.25 * (k + 1):
                    ny = min(23, y + k * 3 + rng.randint(0, k))
                    dst[x, ny] = src[x, y] if rng.random() > 0.3 * k else ICE[4] + (255,)
        frames.append(f)
    pile = Image.new("RGBA", (32, 24), (0, 0, 0, 0))
    ImageDraw.Draw(pile).ellipse([10, 20, 22, 23], fill=(30, 26, 60, 255))
    ImageDraw.Draw(pile).point([(12, 21), (19, 21), (16, 20)], fill=ICE[4] + (255,))
    frames.append(pile)
    return frames


def build_bat_sheet():
    rows = [[bat(f) for f in (0, 1, 2, 3)],
            [bat(0, "dive"), bat(0, "dive")],
            [Image.blend(bat(1), Image.new("RGBA", (32, 24), (255, 255, 255, 0)), 0.0)],
            bat_death()]
    # pain frame: flash white
    hurt = rows[2][0].copy()
    px = hurt.load()
    for y in range(24):
        for x in range(32):
            r, g, b, a = px[x, y]
            if a:
                px[x, y] = (min(255, r + 140), min(255, g + 140), min(255, b + 140), a)
    rows[2] = [hurt]
    rows = [[outline(f) for f in r] for r in rows]
    sheet = Image.new("RGBA", (32 * 4, 24 * 4), (0, 0, 0, 0))
    for r, frames in enumerate(rows):
        for c, f in enumerate(frames):
            sheet.paste(f, (c * 32, r * 24), f)
    return sheet


# ------------------------------------------------------------------ keys and stars
def key(col, col_l, col_d):
    img = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([3, 3, 13, 13], fill=col)
    d.ellipse([6, 6, 10, 10], fill=(0, 0, 0, 0))
    d.line([(4, 5), (7, 4)], fill=col_l)
    d.polygon([(11, 11), (13, 9), (21, 17), (19, 19)], fill=col)
    d.polygon([(16, 16), (18, 14), (20, 16), (18, 18)], fill=col_d)
    d.polygon([(18, 18), (20, 16), (22, 18), (20, 20)], fill=col_d)
    d.line([(12, 9), (20, 17)], fill=col_l)
    d.point([(8, 4)], fill=(255, 255, 255, 255))
    return outline(img)


def star(on):
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = []
    for i in range(10):
        r = 14 if i % 2 == 0 else 6
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((16 + r * math.cos(a), 17 + r * math.sin(a)))
    d.polygon(pts, fill=(255, 190, 60, 255) if on else (40, 52, 64, 255))
    if on:
        d.polygon(pts[:3] + [(16, 17)], fill=(255, 230, 150, 255))
    return outline(img, (10, 12, 20, 255))


if __name__ == "__main__":
    random.seed(3)
    for state, frames in build_cryo().items():
        for i, f in enumerate(frames):
            save("Weapons", f"T_Cryo_{state}_{i}", f)
    save("Pickups", "T_Pickup_Cryo", pickup_cryo())
    save("Pickups", "T_Pickup_KeyRed", key((210, 50, 50, 255), (255, 140, 120, 255), (120, 20, 30, 255)))
    save("Pickups", "T_Pickup_KeyBlue", key((60, 120, 230, 255), (150, 200, 255, 255), (24, 50, 130, 255)))
    for i, f in enumerate(ice_spear_frames()):
        save("FX", f"T_IceSpear_{i}", f)
    for i, f in enumerate(ice_burst_frames()):
        save("FX", f"T_IceBurst_{i}", f)
    for i in range(2):
        save("Decor", f"T_ExplosiveCrystal_{i}", explosive_crystal(i))
    save("UI", "T_Star_On", star(True))
    save("UI", "T_Star_Off", star(False))
    save("Enemies", "T_Bat_Sheet", build_bat_sheet())
    print("ok")
