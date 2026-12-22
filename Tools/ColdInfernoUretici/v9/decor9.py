"""Decoration sprites for maps 4-10 (transparent, outlined, bottom-centred)."""
import math, random
from PIL import Image, ImageDraw
from lib9 import *

SNOW = C(226, 238, 250); SNOW_S = C(170, 192, 220)
IRON = ramp3((60, 64, 76), 0.4)
WOOD = ramp3((104, 68, 44), 0.35)
STONE = ramp3((120, 128, 146), 0.3)
DSTONE = ramp3((70, 64, 84), 0.3)
FLAME = [C(255, 250, 200), C(255, 200, 90), C(240, 120, 40), C(180, 50, 30)]
VFLAME = [C(240, 220, 255), C(200, 140, 255), C(140, 70, 230), C(80, 30, 150)]


def snow_on(img, thickness=2, seed=0):
    """Puts a cap of snow on every upward-facing edge."""
    rng = random.Random(seed)
    a = img.load()
    w, h = img.size
    out = img.copy(); o = out.load()
    for x in range(w):
        for y in range(1, h):
            if a[x, y][3] and not a[x, y - 1][3]:
                t = thickness + (1 if rng.random() < 0.3 else 0)
                for k in range(t):
                    if y + k < h and a[x, y + k][3]:
                        o[x, y + k] = SNOW if k < t - 1 else SNOW_S
                if y - 1 >= 0 and rng.random() < 0.35:
                    o[x, y - 1] = SNOW
    return out


def flame(img, cx, by, size, frame, pal=FLAME):
    d = ImageDraw.Draw(img)
    rng = random.Random(frame * 7 + int(cx))
    hgt = size * (1.0 + 0.25 * math.sin(frame * 2.1))
    for i, col in enumerate(reversed(pal)):
        k = 1 - i / len(pal)
        w = size * 0.55 * k
        top = by - hgt * k - rng.randint(0, 1)
        sway = math.sin(frame * 1.7 + i) * 1.2
        d.polygon([(cx - w, by), (cx + sway, top), (cx + w, by)], fill=col)
    return img


def lamp_post(frame=0):
    img = blank(24, 96)
    img = rect(img, [10, 30, 13, 92], IRON)
    img = rect(img, [7, 90, 16, 95], IRON)
    img = rect(img, [5, 26, 18, 29], IRON)
    # lantern
    img = rect(img, [6, 10, 17, 26], ramp3((255, 190, 90), 0.3))
    d = ImageDraw.Draw(img)
    d.rectangle([6, 10, 17, 26], outline=IRON[2])
    d.line([(11, 10), (11, 26)], fill=IRON[2])
    d.polygon([(4, 10), (11, 3), (19, 10)], fill=IRON[1])
    img = glow(img, 11.5, 18, 6 + frame % 2, (255, 230, 150), 0.7)
    img = snow_on(img, 2, frame)
    return outline(img)


def pine_snow(seed=1):
    rng = random.Random(seed)
    img = blank(64, 96)
    img = rect(img, [28, 78, 35, 95], WOOD)
    green = ramp3((40, 84, 70), 0.45)
    for i, (w, y0, y1) in enumerate([(30, 56, 82), (25, 38, 64), (19, 20, 46), (12, 4, 28)]):
        pts = [(32 - w, y1), (32 + w, y1), (32 + rng.randint(-1, 1), y0)]
        img = poly(img, pts, green)
    img = snow_on(img, 3, seed)
    # loose snow on the branches
    d = ImageDraw.Draw(img); a = img.load()
    for i in range(50):
        x, y = rng.randint(4, 60), rng.randint(6, 80)
        if a[x, y][3]:
            a[x, y] = SNOW
    return outline(img)


def dead_tree(seed=2, snowy=True):
    rng = random.Random(seed)
    img = blank(64, 96)
    d = ImageDraw.Draw(img)
    bark = ramp3((70, 58, 56), 0.35)

    def branch(x, y, ang, length, width, depth):
        if depth == 0 or length < 4:
            return
        x2, y2 = x + math.cos(ang) * length, y - math.sin(ang) * length
        d.line([(x, y), (x2, y2)], fill=bark[1], width=max(1, int(width)))
        for s in (-1, 1):
            if rng.random() < 0.85:
                branch(x2, y2, ang + s * rng.uniform(0.3, 0.7), length * rng.uniform(0.55, 0.75), width * 0.6, depth - 1)
    d.polygon([(26, 95), (38, 95), (35, 60), (29, 60)], fill=bark[1])
    d.line([(29, 95), (31, 60)], fill=bark[0])
    branch(32, 62, math.pi / 2, 22, 5, 5)
    if snowy:
        img = snow_on(img, 1, seed)
    return outline(img)


def barrel(snowy=True):
    img = blank(24, 32)
    img = ellipse(img, [2, 2, 21, 31], WOOD)
    img = rect(img, [2, 6, 21, 27], WOOD)
    d = ImageDraw.Draw(img)
    for y in (8, 24):
        d.line([(2, y), (21, y)], fill=IRON[1], width=2)
    d.ellipse([3, 1, 20, 7], fill=WOOD[2])
    if snowy:
        d.ellipse([3, 0, 20, 6], fill=SNOW)
        d.line([(4, 6), (19, 6)], fill=SNOW_S)
    return outline(img)


def crate(snowy=True):
    img = blank(32, 32)
    img = rect(img, [1, 3, 30, 31], ramp3((120, 86, 52), 0.35))
    d = ImageDraw.Draw(img)
    d.rectangle([1, 3, 30, 31], outline=WOOD[2])
    d.rectangle([4, 6, 27, 28], outline=WOOD[2])
    d.line([(4, 6), (27, 28)], fill=WOOD[2], width=2)
    if snowy:
        d.rectangle([1, 1, 30, 4], fill=SNOW)
        d.line([(1, 5), (30, 5)], fill=SNOW_S)
    return outline(img)


def cart():
    img = blank(64, 40)
    img = rect(img, [6, 10, 57, 24], WOOD)
    d = ImageDraw.Draw(img)
    d.line([(6, 10), (57, 10)], fill=WOOD[0])
    for x in (14, 48):
        d.ellipse([x - 9, 21, x + 9, 39], fill=WOOD[2])
        d.ellipse([x - 7, 23, x + 7, 37], fill=WOOD[1])
        d.ellipse([x - 2, 28, x + 2, 32], fill=IRON[1])
        for a in range(0, 360, 60):
            r = math.radians(a)
            d.line([(x, 30), (x + math.cos(r) * 7, 30 + math.sin(r) * 7)], fill=WOOD[2])
    d.line([(57, 18), (64, 26)], fill=WOOD[1], width=2)
    img = snow_on(img, 3)
    d = ImageDraw.Draw(img)
    d.ellipse([12, 4, 50, 14], fill=SNOW)  # snow heap in the cart
    return outline(img)


def well():
    img = blank(48, 56)
    img = rect(img, [4, 30, 43, 55], STONE)
    d = ImageDraw.Draw(img)
    for y in range(32, 54, 6):
        d.line([(4, y), (43, y)], fill=STONE[2])
    img = rect(img, [6, 8, 9, 30], WOOD)
    img = rect(img, [38, 8, 41, 30], WOOD)
    d = ImageDraw.Draw(img)
    d.polygon([(0, 10), (24, 0), (47, 10)], fill=C(110, 50, 50))
    d.line([(9, 18), (38, 18)], fill=WOOD[2], width=2)
    d.line([(24, 18), (24, 28)], fill=C(150, 140, 120))
    d.rectangle([21, 28, 27, 33], fill=WOOD[1])
    img = snow_on(img, 3, 5)
    return outline(img)


def statue(snowy=True, dark=False):
    img = blank(32, 88)
    st = DSTONE if dark else STONE
    img = rect(img, [4, 74, 27, 87], st)
    img = poly(img, [(9, 74), (22, 74), (20, 30), (11, 30)], st)        # robe
    img = ellipse(img, [10, 16, 21, 30], st)                              # head
    img = poly(img, [(5, 36), (11, 32), (11, 50), (6, 48)], st)          # arm
    img = poly(img, [(26, 36), (20, 32), (20, 50), (25, 48)], st)
    img = rect(img, [24, 6, 26, 60], ramp3((150, 150, 170), 0.3))          # spear
    d = ImageDraw.Draw(img)
    d.polygon([(22, 8), (25, 0), (28, 8)], fill=C(180, 190, 210))
    if dark:
        d.point([(13, 23), (18, 23)], fill=C(200, 120, 255))
        img = glow(img, 15.5, 23, 3, (200, 120, 255), 0.6)
    if snowy:
        img = snow_on(img, 2, 9)
    return outline(img)


def stall():
    img = blank(64, 56)
    img = rect(img, [6, 30, 57, 55], WOOD)
    img = rect(img, [6, 12, 9, 30], WOOD)
    img = rect(img, [54, 12, 57, 30], WOOD)
    d = ImageDraw.Draw(img)
    for i in range(8):  # striped awning
        col = C(170, 50, 50) if i % 2 == 0 else C(220, 210, 190)
        d.polygon([(2 + i * 7.5, 16), (9.5 + i * 7.5, 16), (9.5 + i * 7.5, 6), (2 + i * 7.5, 6)], fill=col)
    for x in range(2, 62, 6):
        d.polygon([(x, 16), (x + 6, 16), (x + 3, 20)], fill=C(170, 50, 50))
    for x, col in ((16, C(200, 60, 40)), (24, C(220, 180, 60)), (34, C(90, 140, 70)), (44, C(200, 60, 40))):
        d.ellipse([x, 25, x + 6, 31], fill=col)
    img = snow_on(img, 3, 3)
    return outline(img)


def window_lit(frame=0):
    img = blank(24, 32)
    img = rect(img, [1, 1, 22, 31], WOOD)
    warm = (255, 200 - frame * 15, 110)
    img = rect(img, [4, 4, 19, 28], ramp3(warm, 0.2))
    d = ImageDraw.Draw(img)
    d.line([(11, 4), (11, 28)], fill=WOOD[2], width=2)
    d.line([(4, 15), (19, 15)], fill=WOOD[2], width=2)
    d.rectangle([0, 27, 23, 31], fill=SNOW)
    img = glow(img, 11.5, 16, 10, (255, 220, 140), 0.35)
    return outline(img)


def snowman():
    img = blank(28, 40)
    white = ramp3((236, 244, 255), 0.25)
    img = ellipse(img, [2, 18, 25, 39], white)
    img = ellipse(img, [6, 6, 21, 21], white)
    d = ImageDraw.Draw(img)
    d.point([(11, 11), (16, 11)], fill=K)
    d.polygon([(13, 13), (19, 14), (13, 15)], fill=C(240, 120, 40))
    d.rectangle([7, 2, 20, 6], fill=C(30, 30, 40)); d.rectangle([5, 6, 22, 7], fill=C(30, 30, 40))
    d.line([(8, 19), (19, 19)], fill=C(170, 40, 40), width=2)
    return outline(img)


def fence():
    img = blank(64, 28)
    for x in range(2, 64, 10):
        img = rect(img, [x, 4, x + 4, 27], WOOD)
    d = ImageDraw.Draw(img)
    for y in (9, 19):
        d.line([(0, y), (63, y)], fill=WOOD[1], width=3)
    img = snow_on(img, 2, 4)
    return outline(img)


def torch_wall(frame=0, violet=False):
    img = blank(16, 40)
    img = rect(img, [6, 18, 9, 39], WOOD)
    img = rect(img, [4, 16, 11, 19], IRON)
    img = flame(img, 7.5, 17, 9, frame, VFLAME if violet else FLAME)
    img = glow(img, 7.5, 10, 6, (200, 140, 255) if violet else (255, 200, 110), 0.5)
    return outline(img)


def candelabra(frame=0):
    img = blank(28, 56)
    img = rect(img, [12, 14, 15, 52], IRON)
    img = rect(img, [7, 51, 20, 55], IRON)
    d = ImageDraw.Draw(img)
    d.line([(4, 22), (23, 22)], fill=IRON[1], width=2)
    for x in (4, 13, 22):
        d.rectangle([x - 1, 12, x + 2, 21], fill=C(220, 210, 190))
        img = flame(img, x + 0.5, 12, 4, frame + x)
    img = glow(img, 13.5, 8, 9, (255, 200, 120), 0.4)
    return outline(img)


def gravestone(seed=0, snowy=False):
    img = blank(24, 32)
    img = poly(img, [(3, 31), (20, 31), (20, 10), (3, 10)], DSTONE)
    img = ellipse(img, [3, 1, 20, 18], DSTONE)
    d = ImageDraw.Draw(img)
    d.line([(11, 8), (11, 22)], fill=DSTONE[2], width=2)
    d.line([(7, 13), (16, 13)], fill=DSTONE[2], width=2)
    if snowy:
        img = snow_on(img, 2, seed)
    return outline(img)


def coffin():
    img = blank(48, 24)
    img = poly(img, [(2, 12), (10, 3), (44, 5), (46, 12), (44, 20), (10, 22)], ramp3((60, 40, 34), 0.35))
    d = ImageDraw.Draw(img)
    d.line([(14, 12), (30, 12)], fill=C(170, 150, 90))
    d.line([(20, 8), (20, 17)], fill=C(170, 150, 90))
    return outline(img)


def cage(frame=0):
    img = blank(32, 64)
    d = ImageDraw.Draw(img)
    d.line([(16, 0), (16, 14)], fill=IRON[1])
    d.ellipse([4, 12, 27, 24], outline=IRON[1])
    for x in range(5, 28, 5):
        d.line([(x, 18), (x, 58)], fill=IRON[1])
    d.rectangle([4, 56, 27, 59], fill=IRON[1])
    # skeleton inside
    d.ellipse([12, 28, 19, 35], fill=C(210, 200, 176))
    d.point([(14, 31), (17, 31)], fill=K)
    d.line([(15, 35), (15, 50)], fill=C(200, 190, 166))
    for y in range(38, 48, 3):
        d.line([(12, y), (18, y)], fill=C(200, 190, 166))
    return outline(img)


def chains():
    img = blank(16, 64)
    d = ImageDraw.Draw(img)
    for y in range(0, 62, 6):
        d.ellipse([5, y, 10, y + 7], outline=IRON[0] if (y // 6) % 2 else IRON[1])
    return outline(img)


def bone_pile():
    rng = random.Random(3)
    img = blank(48, 24)
    d = ImageDraw.Draw(img)
    bone = C(206, 196, 170); bone_d = C(160, 150, 126)
    d.ellipse([4, 12, 44, 24], fill=C(40, 34, 36))
    for i in range(14):
        x, y = rng.randint(6, 40), rng.randint(10, 20)
        a = rng.random() * math.pi
        d.line([(x, y), (x + math.cos(a) * 8, y - math.sin(a) * 3)], fill=bone if i % 3 else bone_d, width=2)
    for sx in (14, 30):
        d.ellipse([sx - 4, 6, sx + 4, 13], fill=bone)
        d.point([(sx - 2, 9), (sx + 1, 9)], fill=K)
    return outline(img)


def skull_torch(frame=0):
    img = blank(16, 48)
    img = rect(img, [7, 20, 9, 47], IRON)
    d = ImageDraw.Draw(img)
    d.ellipse([3, 12, 13, 22], fill=C(214, 204, 180))
    d.point([(6, 16), (10, 16)], fill=K)
    img = flame(img, 8, 13, 7, frame, VFLAME)
    img = glow(img, 8, 8, 6, (200, 140, 255), 0.5)
    return outline(img)


def ice_stalagmite(seed=0):
    rng = random.Random(seed)
    img = blank(32, 64)
    ice = ramp3((140, 200, 240), 0.3)
    img = poly(img, [(4, 63), (16, 2), (27, 63)], ice)
    img = poly(img, [(18, 63), (25, 26), (31, 63)], ramp3((110, 170, 220), 0.3))
    a = img.load()
    for i in range(18):
        x, y = rng.randint(6, 26), rng.randint(10, 60)
        if a[x, y][3]:
            a[x, y] = C(235, 250, 255)
    return outline(img)


def altar_dark(frame=0):
    img = blank(64, 40)
    img = rect(img, [4, 14, 59, 39], DSTONE)
    d = ImageDraw.Draw(img)
    d.rectangle([2, 12, 61, 16], fill=DSTONE[0])
    d.polygon([(32, 20), (38, 28), (32, 36), (26, 28)], outline=C(200, 120, 255))
    for x in (10, 52):
        d.rectangle([x - 1, 4, x + 2, 12], fill=C(220, 210, 190))
        img = flame(img, x + 0.5, 4, 4, frame + x, VFLAME)
    img = glow(img, 32, 28, 8, (200, 120, 255), 0.5)
    return outline(img)


def glow_mushroom(frame=0):
    img = blank(24, 24)
    for cx, cy, r, h in ((7, 12, 5, 10), (16, 9, 6, 13), (12, 17, 3, 6)):
        img = rect(img, [cx - 1, cy, cx + 1, cy + h], ramp3((190, 200, 210), 0.3))
        img = ellipse(img, [cx - r, cy - r // 2 - 1, cx + r, cy + 2], ramp3((60, 220, 200), 0.3))
    img = glow(img, 12, 10, 9 + frame, (90, 255, 220), 0.45)
    return outline(img)


def ice_pillar_crown():
    img = blank(32, 96)
    ice = ramp3((150, 205, 245), 0.3)
    img = rect(img, [8, 20, 23, 95], ice)
    img = poly(img, [(4, 22), (16, 0), (28, 22)], ice)
    d = ImageDraw.Draw(img)
    d.rectangle([6, 20, 25, 24], fill=C(220, 180, 80))
    d.rectangle([6, 88, 25, 95], fill=C(220, 180, 80))
    img = glow(img, 16, 10, 7, (200, 240, 255), 0.5)
    return outline(img)


def banner_king():
    img = blank(32, 72)
    d = ImageDraw.Draw(img)
    d.line([(2, 2), (29, 2)], fill=C(200, 160, 70), width=3)
    img = poly(img, [(5, 4), (26, 4), (26, 66), (16, 58), (5, 66)], ramp3((40, 70, 150), 0.35))
    d = ImageDraw.Draw(img)
    # crown emblem
    d.polygon([(9, 26), (11, 18), (14, 24), (16, 16), (18, 24), (21, 18), (23, 26)], fill=C(230, 190, 80))
    d.rectangle([9, 26, 23, 30], fill=C(230, 190, 80))
    d.point([(16, 28)], fill=C(150, 220, 255))
    return outline(img)


def secret_rune(on):
    img = blank(24, 24)
    col = C(255, 210, 120) if on else C(90, 60, 130)
    d = ImageDraw.Draw(img)
    d.ellipse([3, 3, 20, 20], outline=col)
    d.line([(12, 5), (12, 19)], fill=col)
    d.line([(7, 9), (17, 15)], fill=col)
    d.line([(17, 9), (7, 15)], fill=col)
    if on:
        img = glow(img, 11.5, 11.5, 11, (255, 200, 110), 0.6)
    return img


def build():
    D = "Decor"
    for i in range(2):
        save(D, f"T_LampPost_{i}", lamp_post(i))
    save(D, "T_Pine_Snow", pine_snow(1))
    save(D, "T_Pine_Snow2", pine_snow(7))
    save(D, "T_DeadTree", dead_tree(11, False))
    save(D, "T_DeadTree_Snow", dead_tree(5, True))
    save(D, "T_Barrel_Snow", barrel(True))
    save(D, "T_Barrel", barrel(False))
    save(D, "T_Crate_Snow", crate(True))
    save(D, "T_Crate", crate(False))
    save(D, "T_Cart", cart())
    save(D, "T_Well", well())
    save(D, "T_Statue_Snow", statue(True))
    save(D, "T_Statue_Dark", statue(False, True))
    save(D, "T_Stall", stall())
    for i in range(2):
        save(D, f"T_Window_Lit_{i}", window_lit(i))
    save(D, "T_Snowman", snowman())
    save(D, "T_Fence", fence())
    for i in range(3):
        save(D, f"T_Torch_{i}", torch_wall(i))
        save(D, f"T_TorchV_{i}", torch_wall(i, True))
        save(D, f"T_Candelabra_{i}", candelabra(i))
        save(D, f"T_SkullTorch_{i}", skull_torch(i))
        save(D, f"T_AltarDark_{i}", altar_dark(i))
    for i in range(2):
        save(D, f"T_Mushroom_{i}", glow_mushroom(i))
    save(D, "T_Gravestone", gravestone(0))
    save(D, "T_Gravestone_Snow", gravestone(1, True))
    save(D, "T_Coffin", coffin().transpose(Image.ROTATE_270))   # painted lying down, stands upright in the crypt
    save(D, "T_Cage", cage())
    save(D, "T_Chains", chains())
    save(D, "T_BonePile", bone_pile())
    save(D, "T_Stalagmite", ice_stalagmite(0))
    save(D, "T_IcePillar", ice_pillar_crown())
    save(D, "T_BannerKing", banner_king())
    save(D, "T_SecretRune_Off", secret_rune(False))
    save(D, "T_SecretRune_On", secret_rune(True))


if __name__ == "__main__":
    build()
    import glob
    ims = [(p.split('/')[-1][2:-4], Image.open(p)) for p in sorted(glob.glob(OUT + "/Decor/*.png"))]
    W = 8; cell = 100
    sh = blank(W * cell, ((len(ims) + W - 1) // W) * cell)
    for i, (n, im) in enumerate(ims):
        sh.paste(im, ((i % W) * cell + (cell - im.width) // 2, (i // W) * cell + cell - im.height - 2), im)
    preview(sh, 2, "/tmp/decor9.png", bg=(70, 80, 100))
    print(len(ims))
