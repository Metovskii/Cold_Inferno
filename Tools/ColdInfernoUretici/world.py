"""World sprites, environment textures and UI art for Cold Inferno."""
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pixel import blank, outline, shade_rows

GOLD, GOLD_D, GOLD_L = (214, 170, 70, 255), (140, 98, 36, 255), (250, 222, 140, 255)
CYAN, CYAN_L, WHITE = (40, 200, 230, 255), (150, 245, 255, 255), (240, 255, 255, 255)
GUN, GUN_L, GUN_D = (72, 80, 94, 255), (124, 134, 150, 255), (36, 40, 50, 255)
BONE, BONE_D = (220, 208, 176, 255), (140, 120, 94, 255)
PURPLE, PURPLE_L, PURPLE_D = (84, 40, 120, 255), (122, 70, 170, 255), (44, 18, 66, 255)


# =============================================================== pickups (24x24)
def p_health():
    img = blank(24, 24); d = ImageDraw.Draw(img)
    RED, RED_L, RED_D = (200, 30, 40, 255), (250, 90, 90, 255), (120, 14, 22, 255)
    d.ellipse([5, 8, 18, 21], fill=(150, 190, 200, 255)); d.rectangle([9, 4, 14, 9], fill=(150, 190, 200, 255))
    d.ellipse([6, 11, 17, 20], fill=RED); shade_rows(img, RED, RED_L, RED_D); d = ImageDraw.Draw(img)
    d.rectangle([8, 2, 15, 4], fill=GOLD); d.line([(10, 15), (13, 15)], fill=WHITE); d.line([(11, 13), (11, 17)], fill=WHITE); d.line([(12, 13), (12, 17)], fill=WHITE)
    d.point([(8, 12), (9, 11)], fill=WHITE)
    return outline(img)


def p_armor():
    img = blank(24, 24); d = ImageDraw.Draw(img)
    ST, ST_L, ST_D = (70, 100, 160, 255), (120, 150, 210, 255), (34, 46, 90, 255)
    d.polygon([(4, 4), (9, 3), (12, 5), (15, 3), (20, 4), (21, 12), (17, 20), (12, 22), (7, 20), (3, 12)], fill=ST)
    shade_rows(img, ST, ST_L, ST_D); d = ImageDraw.Draw(img)
    d.line([(4, 4), (9, 3), (12, 5), (15, 3), (20, 4)], fill=GOLD); d.line([(12, 6), (12, 21)], fill=ST_D)
    d.ellipse([10, 10, 14, 14], fill=CYAN); d.point([(11, 11)], fill=WHITE)
    return outline(img)


def p_box(content):
    img = blank(24, 24); d = ImageDraw.Draw(img)
    BOX, BOX_L, BOX_D = (50, 66, 80, 255), (84, 104, 122, 255), (28, 36, 46, 255)
    if content == "bullets":
        for x in range(6, 18, 3):
            d.rectangle([x, 5, x + 2, 11], fill=GOLD); d.point([(x + 1, 4)], fill=GOLD_D)
    elif content == "shells":
        for x in (6, 10, 14):
            d.rectangle([x, 4, x + 3, 11], fill=(190, 40, 40, 255)); d.rectangle([x, 10, x + 3, 11], fill=GOLD)
    d.rectangle([3, 10, 20, 21], fill=BOX); shade_rows(img, BOX, BOX_L, BOX_D); d = ImageDraw.Draw(img)
    d.rectangle([8, 14, 15, 17], fill=GOLD if content == "bullets" else (190, 40, 40, 255))
    return outline(img)


def p_cells():
    img = blank(24, 24); d = ImageDraw.Draw(img)
    d.rounded_rectangle([6, 4, 17, 21], radius=2, fill=GUN); shade_rows(img, GUN, GUN_L, GUN_D); d = ImageDraw.Draw(img)
    d.rectangle([8, 7, 15, 18], fill=CYAN); d.rectangle([9, 8, 11, 17], fill=CYAN_L); d.rectangle([9, 2, 14, 4], fill=GOLD)
    return outline(img)


def p_weapon(kind):
    """Side-view weapon pickup, 48x24."""
    img = blank(48, 24); d = ImageDraw.Draw(img)
    if kind == "Shotgun":
        d.rectangle([6, 8, 40, 11], fill=GUN); d.rectangle([6, 12, 40, 14], fill=GUN)
        d.rectangle([14, 15, 26, 18], fill=(96, 60, 40, 255)); d.polygon([(36, 10), (46, 12), (46, 19), (36, 16)], fill=(96, 60, 40, 255))
    elif kind == "MachineGun":
        for y in (7, 10, 13): d.rectangle([4, y, 26, y + 1], fill=GUN)
        d.rectangle([22, 6, 40, 17], fill=GUN); d.ellipse([26, 9, 34, 16], fill=GUN_D); d.rectangle([30, 17, 34, 21], fill=GOLD)
    elif kind == "Plasma":
        d.polygon([(10, 6), (36, 6), (42, 18), (8, 18)], fill=GUN); d.rectangle([2, 9, 10, 15], fill=GUN)
        for x in range(14, 36, 5): d.line([(x, 8), (x, 16)], fill=CYAN, width=2)
        d.ellipse([0, 9, 5, 15], fill=CYAN_L)
    elif kind == "Blade":
        d.polygon([(4, 10), (36, 9), (40, 12), (36, 15), (4, 14)], fill=(190, 200, 214, 255))
        for x in range(6, 36, 4): d.polygon([(x, 9), (x + 2, 6), (x + 3, 9)], fill=(230, 230, 236, 255))
        d.rectangle([36, 7, 38, 17], fill=GOLD); d.rectangle([39, 10, 46, 14], fill=(60, 40, 30, 255))
    shade_rows(img, GUN, GUN_L, GUN_D)
    return outline(img)


# =============================================================== FX
def plasma_ball(n=4):
    out = []
    for k in range(n):
        img = blank(16, 16); d = ImageDraw.Draw(img)
        r = 6 + (k % 2)
        d.ellipse([8 - r, 8 - r, 8 + r, 8 + r], fill=(30, 120, 200, 200))
        d.ellipse([8 - r + 2, 8 - r + 2, 8 + r - 2, 8 + r - 2], fill=CYAN)
        d.ellipse([5, 5, 11, 11], fill=CYAN_L); d.ellipse([6 + k % 2, 6, 9 + k % 2, 9], fill=WHITE)
        out.append(img)
    return out


def burst(colors, n=6, size=48, seed=4, smoke=(60, 70, 90)):
    rng = random.Random(seed)
    puffs = [(rng.uniform(0, 2 * math.pi), rng.uniform(0.3, 1.0), rng.uniform(0.5, 1.0)) for _ in range(14)]
    frames = []; c = size / 2
    for i in range(n):
        t = (i + 1) / n
        img = blank(size, size); d = ImageDraw.Draw(img)
        R = 5 + 17 * math.sqrt(t); fade = max(0.0, (t - 0.5) / 0.5)
        for ang, dist, pr in puffs:
            x, y = c + math.cos(ang) * R * dist * 0.8, c + math.sin(ang) * R * dist * 0.8
            r = R * 0.45 * pr
            col = tuple(int(colors[-1][j] + (smoke[j] - colors[-1][j]) * fade) for j in range(3)) + (255,)
            d.ellipse([x - r, y - r, x + r, y + r], fill=col)
        for k, col in enumerate(colors[:-1]):
            rr = R * (0.7 - 0.22 * k) * (1 - fade)
            if rr >= 1:
                d.ellipse([c - rr, c - rr, c + rr, c + rr], fill=col)
        if fade > 0.5:
            px = img.load()
            for yy in range(size):
                for xx in range(size):
                    if px[xx, yy][3] and ((xx + yy) % 2 == 0 if fade > 0.9 else (xx + 2 * yy) % 4 == 0):
                        px[xx, yy] = (0, 0, 0, 0)
        frames.append(img)
    return frames


def puff(color, n=3):
    out = []
    for k in range(n):
        img = blank(12, 12); d = ImageDraw.Draw(img)
        r = 2 + k * 2
        for a in range(0, 360, 60):
            x, y = 6 + math.cos(math.radians(a + k * 20)) * r * 0.6, 6 + math.sin(math.radians(a + k * 20)) * r * 0.6
            d.ellipse([x - 1.5, y - 1.5, x + 1.5, y + 1.5], fill=color)
        if k == 2:
            px = img.load()
            for yy in range(12):
                for xx in range(12):
                    if (xx + yy) % 2 == 0: px[xx, yy] = (0, 0, 0, 0)
        out.append(img)
    return out


# =============================================================== decorations
def brazier(n=3):
    out = []
    for k in range(n):
        img = blank(32, 48); d = ImageDraw.Draw(img)
        d.rectangle([14, 26, 17, 44], fill=GUN); d.polygon([(8, 44), (24, 44), (20, 40), (12, 40)], fill=GUN)
        d.polygon([(6, 18), (26, 18), (22, 28), (10, 28)], fill=GUN)
        shade_rows(img, GUN, GUN_L, GUN_D); d = ImageDraw.Draw(img)
        d.line([(6, 18), (26, 18)], fill=GOLD)
        sway = (-1, 1, 0)[k]
        d.polygon([(8, 18), (12 + sway, 6), (16 + sway, 0), (20 + sway, 6), (24, 18)], fill=(30, 120, 220, 255))
        d.polygon([(11, 18), (14 + sway, 8), (17 + sway, 4), (20, 18)], fill=CYAN)
        d.polygon([(13, 18), (16 + sway, 10), (18, 18)], fill=WHITE)
        out.append(outline(img))
    return out


def candles(n=2):
    out = []
    for k in range(n):
        img = blank(24, 24); d = ImageDraw.Draw(img)
        for x, h in ((5, 10), (11, 14), (17, 8)):
            d.rectangle([x, 22 - h, x + 2, 22], fill=BONE)
            f = (k + x) % 2
            d.polygon([(x, 21 - h), (x + 1, 17 - h - f), (x + 2, 21 - h)], fill=CYAN_L)
        d.line([(3, 22), (21, 22)], fill=BONE_D)
        out.append(outline(img))
    return out


def skulls():
    img = blank(32, 24); d = ImageDraw.Draw(img)
    for cx, cy in ((9, 16), (22, 17), (16, 9)):
        d.ellipse([cx - 6, cy - 6, cx + 6, cy + 4], fill=BONE); d.rectangle([cx - 3, cy + 3, cx + 3, cy + 6], fill=BONE)
        shade_rows(img, BONE, (250, 240, 214, 255), BONE_D); d = ImageDraw.Draw(img)
        d.rectangle([cx - 4, cy - 2, cx - 2, cy], fill=(20, 20, 30, 255)); d.rectangle([cx + 2, cy - 2, cx + 4, cy], fill=(20, 20, 30, 255))
        d.point([(cx - 3, cy - 1), (cx + 3, cy - 1)], fill=CYAN)
        d.point([(cx - 1, cy + 5), (cx + 1, cy + 5)], fill=(20, 20, 30, 255))
    return outline(img)


def banner():
    img = blank(24, 48); d = ImageDraw.Draw(img)
    d.rectangle([2, 2, 21, 3], fill=GOLD)
    d.polygon([(4, 4), (19, 4), (19, 40), (15, 36), (11.5, 44), (8, 36), (4, 40)], fill=PURPLE)
    shade_rows(img, PURPLE, PURPLE_L, PURPLE_D); d = ImageDraw.Draw(img)
    d.ellipse([7, 12, 16, 21], outline=GOLD); d.line([(11, 13), (11, 30)], fill=GOLD)
    d.line([(11, 26), (8, 30)], fill=GOLD); d.line([(11, 26), (14, 30)], fill=GOLD)
    return outline(img)


def crystal():
    img = blank(24, 32); d = ImageDraw.Draw(img)
    for pts in ([(12, 2), (17, 12), (14, 30), (9, 30), (7, 12)], [(5, 14), (8, 18), (7, 30), (3, 30), (2, 20)], [(19, 12), (22, 20), (21, 30), (16, 30), (17, 18)]):
        d.polygon(pts, fill=CYAN)
    shade_rows(img, CYAN, CYAN_L, (20, 110, 150, 255)); d = ImageDraw.Draw(img)
    d.line([(12, 4), (11, 28)], fill=WHITE)
    d.rectangle([1, 30, 22, 31], fill=(40, 50, 60, 255))
    return outline(img)


# =============================================================== environment textures (64x64, tileable)
def _noise(img, rng, amount, base_check=None):
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            n = rng.randint(-amount, amount)
            px[x, y] = (max(0, min(255, r + n)), max(0, min(255, g + n)), max(0, min(255, b + n)), a)


def tex_brick(rune=False, seed=1):
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 64), (14, 44, 50, 255)); d = ImageDraw.Draw(img)
    for row in range(8):
        off = 8 if row % 2 else 0
        for col in range(-1, 4):
            x0 = col * 16 + off; y0 = row * 8
            v = rng.randint(-14, 14)
            base = (34 + v, 116 + v, 122 + v, 255)
            for dx in (0, 64, -64):  # wrap horizontally so it tiles
                d.rectangle([x0 + 1 + dx, y0 + 1, x0 + 15 + dx, y0 + 7], fill=base)
                d.line([(x0 + 1 + dx, y0 + 1), (x0 + 15 + dx, y0 + 1)], fill=(base[0] + 22, base[1] + 26, base[2] + 26, 255))
                d.line([(x0 + 1 + dx, y0 + 7), (x0 + 15 + dx, y0 + 7)], fill=(base[0] - 14, base[1] - 30, base[2] - 30, 255))
    _noise(img, rng, 6)
    if rune:
        d = ImageDraw.Draw(img)
        d.ellipse([20, 18, 44, 42], outline=(120, 250, 255, 255), width=2)
        d.line([(32, 14), (32, 50)], fill=(120, 250, 255, 255), width=2)
        d.line([(32, 38), (24, 48)], fill=(120, 250, 255, 255), width=2); d.line([(32, 38), (40, 48)], fill=(120, 250, 255, 255), width=2)
    return img


def tex_panel(seed=2):
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 64), (22, 74, 90, 255)); d = ImageDraw.Draw(img)
    for x0 in (0, 32):
        for y0 in (0, 32):
            d.rectangle([x0, y0, x0 + 31, y0 + 31], outline=(10, 36, 46, 255))
            d.line([(x0 + 1, y0 + 1), (x0 + 30, y0 + 1)], fill=(60, 140, 160, 255)); d.line([(x0 + 1, y0 + 1), (x0 + 1, y0 + 30)], fill=(60, 140, 160, 255))
            d.line([(x0 + 1, y0 + 30), (x0 + 30, y0 + 30)], fill=(14, 50, 62, 255)); d.line([(x0 + 30, y0 + 1), (x0 + 30, y0 + 30)], fill=(14, 50, 62, 255))
            for rx, ry in ((4, 4), (27, 4), (4, 27), (27, 27)):
                d.point([(x0 + rx, y0 + ry)], fill=GOLD)
    d.rectangle([28, 0, 35, 63], fill=(16, 56, 70, 255))
    for y in range(2, 64, 8): d.line([(29, y), (34, y)], fill=(40, 110, 130, 255))
    _noise(img, rng, 5)
    return img


def tex_floor(seed=3):
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 64), (10, 28, 36, 255)); d = ImageDraw.Draw(img)
    for x0 in range(0, 64, 16):
        for y0 in range(0, 64, 16):
            v = rng.randint(-8, 8)
            d.rectangle([x0 + 1, y0 + 1, x0 + 15, y0 + 15], fill=(24 + v, 56 + v, 68 + v, 255))
            d.line([(x0 + 1, y0 + 1), (x0 + 15, y0 + 1)], fill=(40 + v, 84 + v, 96 + v, 255))
            if rng.random() < 0.3:
                cx, cy = x0 + rng.randint(3, 12), y0 + rng.randint(3, 12)
                d.line([(cx, cy), (cx + rng.randint(-4, 4), cy + rng.randint(2, 5))], fill=(12, 32, 40, 255))
    _noise(img, rng, 5)
    return img


def tex_grate(seed=4):
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 64), (10, 60, 80, 255)); d = ImageDraw.Draw(img)
    for y in range(64):
        g = int(60 + 50 * (0.5 + 0.5 * math.sin(y / 64 * 2 * math.pi)))
        d.line([(0, y), (63, y)], fill=(10, g, g + 30, 255))
    for x in range(0, 64, 8):
        d.rectangle([x, 0, x + 2, 63], fill=(30, 40, 52, 255)); d.line([(x, 0), (x, 63)], fill=(70, 84, 100, 255))
    for y in range(0, 64, 16):
        d.rectangle([0, y, 63, y + 2], fill=(30, 40, 52, 255)); d.line([(0, y), (63, y)], fill=(70, 84, 100, 255))
    _noise(img, rng, 4)
    return img


def tex_ceiling(seed=5):
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 64), (14, 22, 44, 255)); d = ImageDraw.Draw(img)
    for x0 in range(0, 64, 8):
        v = rng.randint(-6, 6)
        d.rectangle([x0, 0, x0 + 7, 63], fill=(20 + v, 32 + v, 62 + v, 255)); d.line([(x0, 0), (x0, 63)], fill=(10, 16, 32, 255))
    for y in (0, 32):
        d.rectangle([0, y, 63, y + 3], fill=(40, 50, 70, 255)); d.point([(x, y + 1) for x in range(4, 64, 8)], fill=GOLD_D)
    _noise(img, rng, 4)
    return img


def tex_trim(seed=6):
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 16), (40, 34, 20, 255)); d = ImageDraw.Draw(img)
    d.rectangle([0, 2, 63, 13], fill=(150, 112, 44, 255)); d.line([(0, 2), (63, 2)], fill=GOLD_L); d.line([(0, 13), (63, 13)], fill=(80, 56, 20, 255))
    for x in range(0, 64, 16):
        d.polygon([(x + 8, 4), (x + 12, 8), (x + 8, 12), (x + 4, 8)], fill=(40, 200, 220, 255))
    _noise(img, rng, 5)
    return img


def tex_door(key=None, seed=7):
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 128), (20, 60, 76, 255)); d = ImageDraw.Draw(img)
    frame = {"red": (180, 30, 36, 255), None: (60, 120, 140, 255)}[key]
    d.rectangle([0, 0, 63, 127], outline=frame, width=4)
    d.rectangle([8, 8, 55, 119], fill=(26, 76, 94, 255), outline=(12, 40, 50, 255))
    for y in range(16, 120, 12): d.line([(10, y), (53, y)], fill=(40, 104, 124, 255))
    d.rectangle([28, 8, 35, 119], fill=(16, 50, 62, 255))
    d.ellipse([22, 54, 41, 73], fill=frame); d.ellipse([27, 59, 36, 68], fill=(10, 20, 30, 255))
    _noise(img, rng, 4)
    return img


# =============================================================== UI
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def logo():
    text = "COLD INFERNO"
    font = ImageFont.truetype(FONT_BOLD, 22)
    w, h = font.getbbox(text)[2] + 8, 34
    mask = Image.new("L", (w, h), 0); ImageDraw.Draw(mask).text((4, 4), text, font=font, fill=255)
    mask = mask.point(lambda v: 255 if v > 110 else 0)
    img = blank(w, h); px = img.load(); m = mask.load()
    for y in range(h):
        t = y / h
        col = (int(230 - 170 * t), int(250 - 120 * t), 255, 255)
        for x in range(w):
            if m[x, y]: px[x, y] = col
    # icy drips
    rng = random.Random(9)
    for x in range(w):
        bottom = max((y for y in range(h) if m[x, y]), default=None)
        if bottom and rng.random() < 0.12:
            for k in range(rng.randint(1, 4)):
                if bottom + 1 + k < h: px[x, bottom + 1 + k] = (40, 120, 220, 255)
    img = outline(img, (8, 14, 40, 255))
    shadow = blank(w + 2, h + 2); shadow.paste((0, 0, 0, 160), (2, 2), img.split()[3])
    shadow.paste(img, (0, 0), img)
    return shadow


def menu_bg():
    W, H = 320, 180
    img = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(6 + 10 * t), int(10 + 70 * t * t), int(26 + 60 * t), 255))
    rng = random.Random(3)
    for _ in range(60):
        d.point([(rng.randint(0, W - 1), rng.randint(0, 70))], fill=(140, 200, 230, 255))
    sil = (6, 12, 24, 255)
    d.rectangle([110, 70, 210, 150], fill=sil)                       # nave
    d.polygon([(110, 70), (160, 40), (210, 70)], fill=sil)
    for x, h in ((96, 20), (130, 6), (190, 6), (224, 20)):            # spires
        d.rectangle([x - 6, 60 + h, x + 6, 150], fill=sil); d.polygon([(x - 7, 60 + h), (x, 20 + h), (x + 7, 60 + h)], fill=sil)
    d.rectangle([150, 10, 170, 60], fill=sil); d.polygon([(148, 10), (160, -10), (172, 10)], fill=sil)
    for x in range(120, 205, 14):                                     # glowing windows
        d.rectangle([x, 92, x + 5, 108], fill=(60, 220, 240, 255)); d.point([(x + 2, 90)], fill=(60, 220, 240, 255))
    d.ellipse([152, 52, 168, 68], fill=(80, 240, 255, 255))           # rose window
    d.rectangle([0, 150, W, H], fill=(8, 20, 30, 255))
    for x in range(0, W, 2):                                          # fog
        y = 148 + int(4 * math.sin(x / 13.0))
        d.line([(x, y), (x, 156)], fill=(30, 90, 110, 255))
    glow = img.filter(ImageFilter.GaussianBlur(4))
    return Image.blend(glow, img, 0.7)


def crosshair():
    img = blank(9, 9); d = ImageDraw.Draw(img)
    for p in ((4, 0), (4, 1), (4, 7), (4, 8), (0, 4), (1, 4), (7, 4), (8, 4)): d.point([p], fill=(170, 250, 255, 255))
    d.point([(4, 4)], fill=(255, 255, 255, 255))
    return img


def build():
    return {
        "Pickups": {"T_Pickup_Health": p_health(), "T_Pickup_Armor": p_armor(), "T_Pickup_Bullets": p_box("bullets"),
                    "T_Pickup_Shells": p_box("shells"), "T_Pickup_Cells": p_cells(),
                    **{f"T_Pickup_{k}": p_weapon(k) for k in ("Shotgun", "MachineGun", "Plasma", "Blade")}},
        "FX": {**{f"T_PlasmaBall_{i}": f for i, f in enumerate(plasma_ball())},
               **{f"T_PlasmaBurst_{i}": f for i, f in enumerate(burst([WHITE, CYAN_L, CYAN, (30, 90, 200, 255)], seed=5))}},
        "FX2": {**{f"T_Impact_{i}": f for i, f in enumerate(puff((150, 170, 180, 255)))},
                **{f"T_Ichor_{i}": f for i, f in enumerate(puff((120, 40, 160, 255)))}},
        "Decor": {**{f"T_Brazier_{i}": f for i, f in enumerate(brazier())}, **{f"T_Candles_{i}": f for i, f in enumerate(candles())},
                  "T_Skulls": skulls(), "T_Banner": banner(), "T_Crystal": crystal()},
        "Env": {"T_Wall_Brick": tex_brick(), "T_Wall_Rune": tex_brick(rune=True), "T_Wall_Panel": tex_panel(), "T_Floor_Tile": tex_floor(),
                "T_Floor_Grate": tex_grate(), "T_Ceiling": tex_ceiling(), "T_Trim_Gold": tex_trim(), "T_Door": tex_door(), "T_Door_Red": tex_door("red")},
        "UI": {"T_Logo": logo(), "T_MenuBG": menu_bg(), "T_Crosshair": crosshair()},
    }
