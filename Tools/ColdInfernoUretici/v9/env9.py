"""Environment textures (64x64, tiling) for maps 4-10."""
import math, random
import numpy as np
from PIL import Image, ImageDraw
from lib9 import *

SNOW = (222, 234, 246)
SNOW_S = (168, 190, 216)
SNOW_D = (128, 150, 186)


def wrap_draw(d, fn):
    for dx in (-64, 0, 64):
        for dy in (-64, 0, 64):
            fn(d, dx, dy)


def snow_ground(seed=11):
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 64), C(*SNOW))
    d = ImageDraw.Draw(img)
    # soft drifts: darker blue waves
    for i in range(7):
        x, y, r = rng.randint(0, 63), rng.randint(0, 63), rng.randint(6, 14)
        wrap_draw(d, lambda d, dx, dy: d.ellipse([x - r + dx, y - r // 2 + dy, x + r + dx, y + r // 2 + dy], fill=C(200, 216, 236)))
    for i in range(5):
        x, y, r = rng.randint(0, 63), rng.randint(0, 63), rng.randint(3, 6)
        wrap_draw(d, lambda d, dx, dy: d.arc([x - r + dx, y - 2 + dy, x + r + dx, y + 3 + dy], 0, 180, fill=C(*SNOW_S)))
    img = noise(img, seed, 4)
    px = img.load()
    for i in range(40):  # sparkles
        px[rng.randint(0, 63), rng.randint(0, 63)] = C(255, 255, 255)
    for i in range(14):
        px[rng.randint(0, 63), rng.randint(0, 63)] = C(*SNOW_S)
    return img


def snow_cap(seed=12):
    img = snow_ground(seed)
    d = ImageDraw.Draw(img)
    return img


def cobble_snow(seed=13):
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 64), C(60, 66, 82))
    d = ImageDraw.Draw(img)
    for row in range(5):
        y0 = row * 13
        off = rng.randint(0, 10)
        x = -off
        while x < 64:
            w = rng.randint(9, 15)
            v = rng.randint(-10, 10)
            base = (92 + v, 100 + v, 118 + v)
            l, b, dk = ramp3(base, 0.3)
            for dx in (0, 64, -64):
                d.rounded_rectangle([x + 1 + dx, y0 + 1, x + w - 1 + dx, y0 + 11], 3, fill=b)
                d.line([(x + 2 + dx, y0 + 2), (x + w - 3 + dx, y0 + 2)], fill=l)
                d.line([(x + 2 + dx, y0 + 10), (x + w - 2 + dx, y0 + 10)], fill=dk)
            x += w
    img = noise(img, seed, 5)
    # snow packed into the cracks and some stones
    px = img.load()
    for y in range(64):
        for x in range(64):
            r, g, b, a = px[x, y]
            dark_gap = r < 70
            if dark_gap and rng.random() < 0.55:
                px[x, y] = C(*SNOW_S) if rng.random() < 0.5 else C(*SNOW)
    for i in range(3):
        cx, cy, rr = rng.randint(0, 63), rng.randint(0, 63), rng.randint(2, 4)
        for y in range(cy - rr, cy + rr):
            for x in range(cx - rr * 2, cx + rr * 2):
                if ((x - cx) / 2) ** 2 + (y - cy) ** 2 < rr * rr and rng.random() < 0.8:
                    px[x % 64, y % 64] = C(*SNOW) if rng.random() < 0.8 else C(255, 255, 255)
    return img


def stone_wall(seed=14, frost=False, cracked=False, base=(84, 94, 116)):
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 64), C(38, 42, 56))
    d = ImageDraw.Draw(img)
    for row in range(4):
        y0 = row * 16
        off = 0 if row % 2 == 0 else 12
        for col in range(-1, 4):
            x0 = col * 24 + off
            v = rng.randint(-12, 12)
            b0 = (base[0] + v, base[1] + v, base[2] + v)
            l, b, dk = ramp3(b0, 0.32)
            for dx in (0, 64, -64):
                d.rectangle([x0 + 1 + dx, y0 + 1, x0 + 22 + dx, y0 + 14], fill=b)
                d.line([(x0 + 1 + dx, y0 + 1), (x0 + 22 + dx, y0 + 1)], fill=l)
                d.line([(x0 + 1 + dx, y0 + 1), (x0 + 1 + dx, y0 + 14)], fill=l)
                d.line([(x0 + 1 + dx, y0 + 14), (x0 + 22 + dx, y0 + 14)], fill=dk)
                d.line([(x0 + 22 + dx, y0 + 1), (x0 + 22 + dx, y0 + 14)], fill=dk)
    img = noise(img, seed, 5)
    px = img.load()
    if frost:
        # frost settles on the top edge of every block and in a few patches
        for y in range(64):
            for x in range(64):
                if y % 16 in (1, 2) and rng.random() < 0.75:
                    px[x, y] = C(*SNOW) if y % 16 == 1 else C(*SNOW_S)
                elif y % 16 == 3 and rng.random() < 0.25:
                    px[x, y] = C(*SNOW_S)
        for i in range(4):
            cx, cy = rng.randint(0, 63), rng.randint(0, 63)
            for k in range(26):
                x, y = cx + rng.randint(-5, 5), cy + rng.randint(-3, 3)
                px[x % 64, y % 64] = C(*SNOW) if rng.random() < 0.6 else C(*SNOW_S)
    if cracked:
        # a subtle crack network: readable only when you look for it
        x, y = 30, 4
        for i in range(70):
            px[x % 64, y % 64] = C(22, 20, 30)
            if rng.random() < 0.3:
                px[(x + 1) % 64, y % 64] = C(150, 150, 170)
            x += rng.choice((-1, 0, 1, 1))
            y += 1 if rng.random() < 0.85 else 0
            if y > 60:
                break
        for i in range(3):
            bx, by = 30 + rng.randint(-8, 8), rng.randint(14, 50)
            for k in range(10):
                px[(bx + k * (1 if i % 2 else -1)) % 64, (by + k // 2) % 64] = C(22, 20, 30)
    return img


def wood_planks(seed=15, frost=True):
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 64), C(40, 26, 20))
    d = ImageDraw.Draw(img)
    for i in range(4):
        x0 = i * 16
        v = rng.randint(-10, 10)
        l, b, dk = ramp3((92 + v, 60 + v, 40 + v), 0.35)
        d.rectangle([x0 + 1, 0, x0 + 14, 63], fill=b)
        d.line([(x0 + 1, 0), (x0 + 1, 63)], fill=l)
        d.line([(x0 + 14, 0), (x0 + 14, 63)], fill=dk)
        for k in range(5):
            gy = rng.randint(0, 63)
            d.line([(x0 + 4, gy), (x0 + 11, gy + rng.randint(-1, 1))], fill=dk)
        ny = rng.randint(8, 56)
        d.point([(x0 + 4, ny), (x0 + 11, ny)], fill=C(150, 150, 160))
    img = noise(img, seed, 4)
    if frost:
        px = img.load()
        for x in range(64):
            for y in range(0, 5):
                if rng.random() < 0.8 - y * 0.15:
                    px[x, y] = C(*SNOW) if y < 2 else C(*SNOW_S)
    return img


def roof_snow(seed=16):
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 64), C(70, 34, 36))
    d = ImageDraw.Draw(img)
    for row in range(8):
        y0 = row * 8
        off = 0 if row % 2 == 0 else 4
        for col in range(-1, 9):
            x0 = col * 8 + off
            l, b, dk = ramp3((120, 52, 50), 0.35)
            for dx in (0, 64, -64):
                d.pieslice([x0 + dx, y0 - 4, x0 + 8 + dx, y0 + 8], 0, 180, fill=b)
                d.arc([x0 + dx, y0 - 4, x0 + 8 + dx, y0 + 8], 0, 180, fill=dk)
    img = noise(img, seed, 4)
    # snowed over in soft drifts (low-frequency tileable noise), the tiles peek out where it is thin
    rs = np.random.default_rng(seed)
    g = rs.random((8, 8))
    g = np.tile(g, (3, 3))
    big = np.array(Image.fromarray((g * 255).astype(np.uint8)).resize((192, 192), Image.BICUBIC)).astype(float) / 255
    field = big[64:128, 64:128]
    px = img.load()
    for y in range(64):
        for x in range(64):
            n = field[y, x] + (0.18 if (y % 8) < 3 else 0.0)
            if n > 0.58:
                px[x, y] = C(*SNOW) if n > 0.7 else C(206, 222, 242)
            elif n > 0.5:
                px[x, y] = C(*SNOW_S)
    for i in range(24):
        x, y = rng.randint(0, 63), rng.randint(0, 63)
        if px[x, y][0] > 200:
            px[x, y] = C(255, 255, 255)
    return img


def timber_wall(seed=17):
    """Half-timbered plaster with dark beams (city houses)."""
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 64), C(190, 184, 170))
    img = noise(img, seed, 7)
    d = ImageDraw.Draw(img)
    beam_l, beam, beam_d = ramp3((70, 44, 30), 0.35)
    for x0 in (0, 32):
        d.rectangle([x0, 0, x0 + 3, 63], fill=beam)
        d.line([(x0, 0), (x0, 63)], fill=beam_l)
    d.rectangle([0, 30, 63, 33], fill=beam)
    d.line([(0, 30), (63, 30)], fill=beam_l)
    d.line([(4, 34), (31, 62)], fill=beam, width=3)
    d.line([(36, 29), (63, 1)], fill=beam, width=3)
    px = img.load()
    for i in range(10):
        cx, cy = rng.randint(0, 63), rng.randint(0, 63)
        for k in range(8):
            px[(cx + rng.randint(-2, 2)) % 64, (cy + rng.randint(-1, 1)) % 64] = C(160, 154, 140)
    for x in range(64):  # snow on the cross beam
        if rng.random() < 0.8:
            px[x, 29] = C(*SNOW)
    return img


def ice_floor(seed=18):
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 64), C(120, 180, 220))
    d = ImageDraw.Draw(img)
    for i in range(6):
        x, y, r = rng.randint(0, 63), rng.randint(0, 63), rng.randint(8, 18)
        wrap_draw(d, lambda d, dx, dy: d.ellipse([x - r + dx, y - r + dy, x + r + dx, y + r + dy], fill=C(100, 160, 210)))
    for i in range(5):  # cracks
        x, y = rng.randint(0, 63), rng.randint(0, 63)
        for k in range(rng.randint(8, 20)):
            nx, ny = x + rng.randint(-3, 3), y + rng.randint(-3, 3)
            wrap_draw(d, lambda d, dx, dy: d.line([(x + dx, y + dy), (nx + dx, ny + dy)], fill=C(230, 246, 255)))
            x, y = nx, ny
    img = noise(img, seed, 3)
    px = img.load()
    for y in range(64):  # glossy streaks
        for x in range(64):
            if (x + y) % 23 == 0 and rng.random() < 0.7:
                px[x, y] = C(200, 236, 255)
    return img


def ice_wall(seed=19):
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 64), C(70, 130, 180))
    d = ImageDraw.Draw(img)
    for i in range(14):
        x, w = rng.randint(0, 63), rng.randint(5, 12)
        v = rng.randint(-20, 20)
        col = C(90 + v, 160 + v, 210 + v)
        wrap_draw(d, lambda d, dx, dy: d.polygon([(x + dx, 0 + dy), (x + w + dx, 0 + dy), (x + w // 2 + rng.randint(-3, 3) + dx, 64 + dy)], fill=col))
    img = noise(img, seed, 4)
    px = img.load()
    for i in range(50):
        x, y = rng.randint(0, 63), rng.randint(0, 63)
        px[x, y] = C(220, 245, 255)
    return img


def throne_floor(seed=20):
    """Ornate ice tiles with gold inlay (Winter King's hall)."""
    img = Image.new("RGBA", (64, 64), C(60, 90, 140))
    d = ImageDraw.Draw(img)
    for x0 in (0, 32):
        for y0 in (0, 32):
            l, b, dk = ramp3((110, 160, 210), 0.3)
            d.rectangle([x0 + 1, y0 + 1, x0 + 30, y0 + 30], fill=b)
            d.line([(x0 + 1, y0 + 1), (x0 + 30, y0 + 1)], fill=l)
            d.line([(x0 + 1, y0 + 30), (x0 + 30, y0 + 30)], fill=dk)
            d.polygon([(x0 + 16, y0 + 5), (x0 + 26, y0 + 16), (x0 + 16, y0 + 27), (x0 + 6, y0 + 16)], outline=C(220, 180, 80))
            d.point([(x0 + 16, y0 + 16)], fill=C(255, 230, 140))
    return noise(img, seed, 3)


# ------------------------------------------------------------------ dark maps
def catacomb_wall(seed=21):
    rng = random.Random(seed)
    img = stone_wall(seed, base=(70, 62, 58))
    d = ImageDraw.Draw(img)
    # skull niches
    for (x0, y0) in ((6, 18), (38, 50)):
        d.rectangle([x0, y0, x0 + 18, y0 + 12], fill=C(14, 10, 12))
        sx, sy = x0 + 9, y0 + 7
        d.ellipse([sx - 4, sy - 4, sx + 4, sy + 3], fill=C(214, 204, 180))
        d.rectangle([sx - 2, sy + 2, sx + 2, sy + 4], fill=C(196, 186, 160))
        d.point([(sx - 2, sy - 1), (sx + 2, sy - 1)], fill=C(20, 14, 14))
        d.point([(sx - 1, sy - 1), (sx + 1, sy - 1)], fill=C(20, 14, 14))
    for i in range(12):  # bones
        x, y = rng.randint(0, 60), rng.randint(0, 60)
        if rng.random() < 0.5:
            d.line([(x, y), (x + 5, y + rng.randint(-1, 1))], fill=C(190, 180, 150))
    return img


def dark_brick(seed=22, cracked=False):
    img = stone_wall(seed, cracked=cracked, base=(52, 46, 66))
    return img


def dark_floor(seed=23):
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 64), C(22, 20, 28))
    d = ImageDraw.Draw(img)
    for x0 in range(0, 64, 16):
        for y0 in range(0, 64, 16):
            v = rng.randint(-6, 6)
            l, b, dk = ramp3((44 + v, 40 + v, 52 + v), 0.3)
            d.rectangle([x0 + 1, y0 + 1, x0 + 14, y0 + 14], fill=b)
            d.line([(x0 + 1, y0 + 1), (x0 + 14, y0 + 1)], fill=l)
            if rng.random() < 0.3:
                d.line([(x0 + 3, y0 + 3), (x0 + 3 + rng.randint(3, 9), y0 + 3 + rng.randint(3, 9))], fill=C(18, 16, 22))
    img = noise(img, seed, 4)
    px = img.load()
    for i in range(14):  # frost specks even in the dark
        px[rng.randint(0, 63), rng.randint(0, 63)] = C(90, 110, 140)
    return img


def bone_floor(seed=24):
    rng = random.Random(seed)
    img = dark_floor(seed)
    d = ImageDraw.Draw(img)
    for i in range(10):
        x, y = rng.randint(0, 60), rng.randint(0, 60)
        a = rng.random() * math.pi
        x2, y2 = x + math.cos(a) * 7, y + math.sin(a) * 7
        d.line([(x, y), (x2, y2)], fill=C(186, 176, 150), width=2)
        d.point([(x - 1, y), (x2 + 1, y2)], fill=C(210, 200, 176))
    for i in range(2):
        sx, sy = rng.randint(8, 56), rng.randint(8, 56)
        d.ellipse([sx - 3, sy - 3, sx + 3, sy + 2], fill=C(200, 190, 166))
        d.point([(sx - 1, sy - 1), (sx + 1, sy - 1)], fill=C(20, 14, 14))
    return img


def obsidian(seed=25):
    """Black ice with violet veins (shadow cathedral)."""
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 64), C(18, 14, 30))
    d = ImageDraw.Draw(img)
    for i in range(8):
        x, y = rng.randint(0, 63), rng.randint(0, 63)
        for k in range(rng.randint(10, 24)):
            nx, ny = x + rng.randint(-3, 3), y + rng.randint(0, 4)
            col = C(120, 60, 200) if k % 5 else C(200, 140, 255)
            wrap_draw(d, lambda d, dx, dy: d.line([(x + dx, y + dy), (nx + dx, ny + dy)], fill=col))
            x, y = nx, ny
    img = noise(img, seed, 4)
    return img


def black_water(seed=26):
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 64), C(10, 16, 24))
    d = ImageDraw.Draw(img)
    for i in range(14):
        x, y, w = rng.randint(0, 63), rng.randint(0, 63), rng.randint(4, 12)
        wrap_draw(d, lambda d, dx, dy: d.line([(x + dx, y + dy), (x + w + dx, y + dy)], fill=C(34, 50, 70)))
    for i in range(6):
        x, y = rng.randint(0, 63), rng.randint(0, 63)
        d.point([(x, y)], fill=C(70, 100, 130))
    return img


def rust_metal(seed=27):
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 64), C(52, 54, 60))
    d = ImageDraw.Draw(img)
    for y0 in (0, 32):
        d.rectangle([0, y0, 63, y0 + 2], fill=C(30, 30, 36))
        for x in range(4, 64, 12):
            d.point([(x, y0 + 6), (x, y0 + 26)], fill=C(120, 120, 130))
    img = noise(img, seed, 6)
    px = img.load()
    for i in range(9):
        cx, cy = rng.randint(0, 63), rng.randint(0, 63)
        for k in range(30):
            px[(cx + rng.randint(-4, 4)) % 64, (cy + rng.randint(-3, 6)) % 64] = C(110, 56, 30) if rng.random() < 0.6 else C(80, 40, 26)
    return img


def build():
    E = "Env"
    save(E, "T_Snow_Ground", snow_ground())
    save(E, "T_Snow_Cap", snow_cap(31))
    save(E, "T_Cobble_Snow", cobble_snow())
    save(E, "T_Wall_Stone", stone_wall(14))
    save(E, "T_Wall_Stone_Frost", stone_wall(14, frost=True))
    save(E, "T_Wall_Stone_Cracked", stone_wall(14, frost=True, cracked=True))
    save(E, "T_Wood_Planks", wood_planks())
    save(E, "T_Roof_Snow", roof_snow())
    save(E, "T_Wall_Timber", timber_wall())
    save(E, "T_Ice_Floor", ice_floor())
    save(E, "T_Wall_Ice", ice_wall())
    save(E, "T_Floor_Throne", throne_floor())
    save(E, "T_Wall_Catacomb", catacomb_wall())
    save(E, "T_Wall_DarkBrick", dark_brick())
    save(E, "T_Wall_DarkBrick_Cracked", dark_brick(cracked=True))
    save(E, "T_Floor_Dark", dark_floor())
    save(E, "T_Floor_Bone", bone_floor())
    save(E, "T_Wall_Obsidian", obsidian())
    save(E, "T_Water_Black", black_water())
    save(E, "T_Metal_Rust", rust_metal())


if __name__ == "__main__":
    build()
    import glob
    ims = [Image.open(p) for p in sorted(glob.glob(OUT + "/Env/*.png"))]
    cols = 5
    sheet_img = blank(cols * 132, ((len(ims) + cols - 1) // cols) * 132)
    for i, im in enumerate(ims):
        t = Image.new("RGBA", (128, 128))
        for dx in (0, 64):
            for dy in (0, 64):
                t.paste(im, (dx, dy))
        sheet_img.paste(t, ((i % cols) * 132, (i // cols) * 132))
    preview(sheet_img, 2, "/tmp/env9.png")
    print(len(ims))
