"""Boss 'Soguk Kardinal' (64x96), portal (64x64 x 8) and rune stone (32x48, off/on) for Cold Inferno.
Palette follows the blue / purple / dark-green theme; gold and icy cyan are the readable accents."""
import math
import random
from PIL import ImageDraw
from pixel import blank, outline, shade_rows, tint, sheet, preview
import demons

ROBE, ROBE_L, ROBE_D = (22, 74, 68, 255), (44, 116, 104, 255), (10, 40, 40, 255)
CAPE, CAPE_L, CAPE_D = (86, 44, 140, 255), (124, 76, 186, 255), (48, 22, 86, 255)
ICE, ICE_L, ICE_D = (110, 214, 240, 255), (200, 248, 255, 255), (40, 118, 166, 255)
BONE, BONE_D = (220, 228, 222, 255), (138, 150, 150, 255)
EYE = (140, 255, 255, 255)
GOLD = (255, 176, 60, 255)
CLAW = (52, 26, 80, 255)
MAW = (10, 6, 20, 255)
W, H = 64, 96


def thick(d, pts, fill, w=2):
    d.line(pts, fill=fill, width=w)


def orb(d, cx, cy, r):
    d.ellipse([cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1], fill=ICE_D)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ICE)
    if r > 1:
        d.ellipse([cx - r + 1, cy - r + 1, cx + r - 2, cy + r - 2], fill=ICE_L)


def shard(d, cx, cy, s=3):
    d.polygon([(cx, cy - s - 1), (cx + s, cy), (cx, cy + s + 1), (cx - s, cy)], fill=ICE)
    d.line([(cx, cy - s), (cx, cy + s)], fill=ICE_L)


def cardinal(bob=0, pose="float", k=0, orb_r=2):
    img = blank(W, H)
    d = ImageDraw.Draw(img)
    b = bob
    d.ellipse([18, 89, 46, 95], fill=(10, 20, 24, 150))          # ground shadow (does not bob)

    # robe with ragged hem
    hem = []
    for i, x in enumerate(range(10, 56, 4)):
        hem.append((x, 82 + b + (4 if (i + k) % 2 else 0)))
    d.polygon([(23, 34 + b), (41, 34 + b), (54, 80 + b)] + hem[::-1] + [(10, 80 + b)], fill=ROBE)
    # arms (sleeves) by pose
    hands = {
        "float": ((12, 58), (52, 58)),
        "cast": ((22, 44), (42, 44)),
        "ring": ((5, 30), (59, 30)),
        "slam0": ((15, 8), (49, 8)),
        "slam1": ((13, 36), (51, 36)),
        "slam2": ((16, 78), (48, 78)),
        "summon": ((11, 14), (53, 14)),
    }[pose]
    lh, rh = [(x, y + b) for x, y in hands]
    for sh, hand in (((24, 38 + b), lh), ((40, 38 + b), rh)):
        thick(d, [sh, hand], ROBE, 6)
    # purple mantle over the shoulders
    d.polygon([(16, 32 + b), (48, 32 + b), (52, 46 + b), (40, 50 + b), (32, 46 + b), (24, 50 + b), (12, 46 + b)], fill=CAPE)
    shade_rows(img, ROBE, ROBE_L, ROBE_D)
    shade_rows(img, CAPE, CAPE_L, CAPE_D)
    d = ImageDraw.Draw(img)
    # gold trim down the front and on the mantle
    d.line([(32, 46 + b), (32, 84 + b)], fill=GOLD)
    d.line([(16, 32 + b), (48, 32 + b)], fill=GOLD)
    # chest sigil: ring with an inverted triangle
    d.ellipse([27, 52 + b, 37, 62 + b], outline=GOLD)
    d.polygon([(29, 55 + b), (35, 55 + b), (32, 60 + b)], outline=GOLD)

    # skull face
    d.ellipse([25, 16 + b, 39, 32 + b], fill=BONE)
    d.polygon([(27, 28 + b), (37, 28 + b), (35, 35 + b), (29, 35 + b)], fill=BONE)
    d.line([(25, 24 + b), (27, 25 + b)], fill=BONE_D)
    d.line([(39, 24 + b), (37, 25 + b)], fill=BONE_D)
    for x in (29, 31, 33, 35):
        d.point([(x, 33 + b)], fill=MAW)
    d.rectangle([28, 22 + b, 30, 24 + b], fill=MAW)
    d.rectangle([34, 22 + b, 36, 24 + b], fill=MAW)
    d.point([(29, 23 + b), (35, 23 + b)], fill=EYE)
    if pose in ("ring", "summon", "slam0"):
        d.point([(28, 23 + b), (30, 23 + b), (34, 23 + b), (36, 23 + b)], fill=EYE)

    # crown of ice spikes (mitre)
    for x, top in ((26, 8), (29, 4), (32, 1), (35, 4), (38, 8)):
        d.polygon([(x - 2, 19 + b), (x, top + b), (x + 2, 19 + b)], fill=ICE)
        d.line([(x, top + 1 + b), (x, 18 + b)], fill=ICE_L)
    d.line([(24, 19 + b), (40, 19 + b)], fill=GOLD)

    # clawed hands with ice orbs
    for hx, hy in (lh, rh):
        d.rectangle([hx - 2, hy - 2, hx + 2, hy + 2], fill=CLAW)
        for dx in (-2, 0, 2):
            d.point([(hx + dx, hy + 3)], fill=BONE)
    if pose == "cast":
        orb(d, 32, 44 + b, orb_r)
    elif pose in ("ring", "summon", "slam0"):
        orb(d, lh[0], lh[1] - 4, orb_r)
        orb(d, rh[0], rh[1] - 4, orb_r)
    if pose == "ring":
        for i in range(8):
            a = math.radians(45 * i + 22.5 * k)
            shard(d, int(32 + 26 * math.cos(a)), int(54 + b + 14 * math.sin(a)), 2)
    if pose == "slam2":
        for x in range(10, 56, 6):
            shard(d, x, 86 + ((x // 6 + k) % 2) * 2, 3)

    # three ice shards orbiting the boss
    if pose in ("float", "cast"):
        for i in range(3):
            a = math.radians(120 * i + 30 * k)
            shard(d, int(32 + 24 * math.cos(a)), int(40 + b + 8 * math.sin(a)), 2)
    return img


def build_boss():
    float_ = [cardinal(0, "float", 0), cardinal(1, "float", 1), cardinal(2, "float", 2), cardinal(1, "float", 3)]
    cast = [cardinal(1, "cast", 0, 2), cardinal(1, "cast", 1, 4), cardinal(1, "cast", 0, 6)]
    ring = [cardinal(0, "ring", 0, 3), cardinal(0, "ring", 1, 4), cardinal(0, "ring", 0, 5)]
    slam = [cardinal(-2, "slam0", 0, 3), cardinal(0, "slam1", 1), cardinal(2, "slam2", 0)]
    summon = [cardinal(0, "summon", 0, 3), cardinal(0, "summon", 1, 6)]
    hurt = [tint(cardinal(0, "float"), (255, 255, 255), 0.6)]
    demons.EMBER1, demons.EMBER2 = (200, 250, 255, 255), (90, 190, 240, 255)  # icy embers
    death = demons.burn(cardinal(0, "float"), steps=5, seed=21)
    rows = [float_, cast, ring, slam, summon, hurt, death]
    return [[outline(f) for f in r] for r in rows]


# ---------------------------------------------------------------- portal 64x64
def portal_frames(n=8):
    frames = []
    rng = random.Random(4)
    for k in range(n):
        img = blank(64, 64)
        px = img.load()
        for y in range(64):
            for x in range(64):
                dx, dy = (x - 31.5) / 30, (y - 31.5) / 30
                r = math.hypot(dx, dy)
                if r > 1.0:
                    continue
                a = math.atan2(dy, dx)
                swirl = math.sin(a * 3 + r * 9 - k * (2 * math.pi / n))
                if r > 0.86:
                    px[x, y] = (200, 248, 255, 255) if swirl > 0.2 else (110, 214, 240, 255)
                elif r > 0.78:
                    px[x, y] = (86, 44, 140, 255)
                else:
                    if swirl > 0.55:
                        c = (124, 76, 186, 255)
                    elif swirl > -0.1:
                        c = (60, 30, 110, 255)
                    else:
                        c = (22, 74, 68, 255)
                    if r < 0.18:
                        c = (200, 248, 255, 255)
                    elif r < 0.3:
                        c = (110, 214, 240, 255)
                    px[x, y] = c
        d = ImageDraw.Draw(img)
        for _ in range(6):
            a = rng.random() * 2 * math.pi
            rr = 18 + rng.random() * 8
            d.point([(int(32 + rr * math.cos(a)), int(32 + rr * math.sin(a)))], fill=(255, 255, 255, 255))
        frames.append(img)
    return frames


# ---------------------------------------------------------------- rune stone 32x48
def rune(on):
    img = blank(32, 48)
    d = ImageDraw.Draw(img)
    stone, stone_l, stone_d = (58, 70, 86, 255), (92, 106, 124, 255), (32, 38, 50, 255)
    d.polygon([(8, 46), (6, 18), (10, 6), (16, 2), (22, 6), (26, 18), (24, 46)], fill=stone)
    shade_rows(img, stone, stone_l, stone_d)
    d = ImageDraw.Draw(img)
    glow = (140, 255, 255, 255) if on else (40, 60, 70, 255)
    core = (230, 255, 255, 255) if on else (60, 80, 90, 255)
    # invented rune: diamond with two crossing bars
    d.polygon([(16, 10), (23, 22), (16, 34), (9, 22)], outline=glow)
    d.line([(11, 18), (21, 18)], fill=glow)
    d.line([(11, 27), (21, 27)], fill=glow)
    d.line([(16, 34), (16, 40)], fill=glow)
    d.point([(16, 22)], fill=core)
    if on:
        for x, y in ((6, 10), (26, 12), (4, 30), (28, 28), (16, 0)):
            d.point([(x, y)], fill=(200, 248, 255, 255))
    return outline(img, (14, 18, 26, 255))


if __name__ == "__main__":
    rows = build_boss()
    sheet(rows, W, H, 6).save("out/soguk_kardinal_sheet.png")
    preview(rows, ["Süzülme", "Büyü", "Halka", "Ezme", "Çağırma", "Hasar", "Ölüm"], W, H, 6, 3,
            "Soğuk Kardinal (boss) · 64x96").save("out/soguk_kardinal_onizleme.png")
    import os
    os.makedirs("out/portal", exist_ok=True)
    for i, f in enumerate(portal_frames()):
        f.save(f"out/portal/T_Portal_{i}.png")
    rune(False).save("out/T_Rune_Off.png")
    rune(True).save("out/T_Rune_On.png")
