"""Pickups (24x24) and an explosion (48x48 x 6 frames)."""
import math
import random
from PIL import Image, ImageDraw
from pixel import blank, outline, shade_rows, sheet, preview

GOLD = (214, 170, 70, 255)
GOLD_D = (140, 98, 36, 255)
GOLD_L = (250, 222, 140, 255)


def health():
    img = blank(24, 24)
    d = ImageDraw.Draw(img)
    GLASS = (150, 170, 175, 255)
    RED, RED_L, RED_D = (190, 30, 34, 255), (240, 80, 70, 255), (110, 14, 20, 255)
    d.ellipse([5, 8, 18, 21], fill=GLASS)          # flask body
    d.rectangle([9, 4, 14, 9], fill=GLASS)         # neck
    d.ellipse([6, 11, 17, 20], fill=RED)           # liquid
    shade_rows(img, RED, RED_L, RED_D)
    d = ImageDraw.Draw(img)
    d.rectangle([8, 2, 15, 4], fill=GOLD)          # cap
    d.line([(8, 2), (15, 2)], fill=GOLD_L)
    d.line([(8, 4), (15, 4)], fill=GOLD_D)
    d.point([(8, 12), (8, 13), (9, 11)], fill=(255, 235, 230, 255))  # glint
    d.line([(10, 16), (13, 16)], fill=GOLD)        # little cross
    d.line([(11, 14), (11, 18)], fill=GOLD)
    d.line([(12, 14), (12, 18)], fill=GOLD)
    return img


def armor():
    img = blank(24, 24)
    d = ImageDraw.Draw(img)
    ST, ST_L, ST_D = (120, 128, 136, 255), (176, 184, 190, 255), (70, 74, 82, 255)
    d.polygon([(4, 4), (9, 3), (12, 5), (15, 3), (20, 4), (21, 12), (17, 20), (12, 22), (7, 20), (3, 12)], fill=ST)
    shade_rows(img, ST, ST_L, ST_D)
    d = ImageDraw.Draw(img)
    d.line([(4, 4), (9, 3), (12, 5), (15, 3), (20, 4)], fill=GOLD)    # gold collar
    d.line([(12, 6), (12, 21)], fill=ST_D)                            # centre ridge
    d.ellipse([10, 10, 14, 14], fill=(170, 24, 30, 255))              # gem
    d.point([(11, 11)], fill=(255, 140, 130, 255))
    d.line([(6, 16), (9, 18)], fill=GOLD_D)
    d.line([(18, 16), (15, 18)], fill=GOLD_D)
    return img


def ammo():
    img = blank(24, 24)
    d = ImageDraw.Draw(img)
    BOX, BOX_L, BOX_D = (92, 98, 70, 255), (128, 136, 96, 255), (58, 62, 44, 255)
    BRASS, BRASS_D = (226, 180, 80, 255), (150, 110, 40, 255)
    TIP = (120, 60, 40, 255)
    for x in (6, 10, 14):                       # three shells sticking out
        d.rectangle([x, 4, x + 3, 11], fill=BRASS)
        d.line([(x + 3, 4), (x + 3, 11)], fill=BRASS_D)
        d.rectangle([x, 3, x + 3, 4], fill=TIP)
    d.rectangle([3, 10, 20, 21], fill=BOX)
    shade_rows(img, BOX, BOX_L, BOX_D)
    d = ImageDraw.Draw(img)
    d.line([(3, 10), (20, 10)], fill=BOX_L)
    d.rectangle([9, 14, 14, 17], fill=(214, 196, 150, 255))   # label
    d.line([(10, 15), (13, 15)], fill=BOX_D)
    return img


def red_key():
    img = blank(24, 24)
    d = ImageDraw.Draw(img)
    RED, RED_L, RED_D = (200, 34, 40, 255), (250, 96, 90, 255), (120, 16, 22, 255)
    d.ellipse([3, 3, 12, 12], fill=RED)               # bow
    d.rectangle([11, 7, 20, 9], fill=RED)             # shaft
    d.rectangle([16, 10, 17, 13], fill=RED)           # teeth
    d.rectangle([19, 10, 20, 12], fill=RED)
    shade_rows(img, RED, RED_L, RED_D)
    d = ImageDraw.Draw(img)
    d.ellipse([6, 6, 9, 9], fill=(0, 0, 0, 0))        # hole in the bow
    d.point([(5, 5), (6, 4)], fill=GOLD_L)
    d.line([(12, 6), (12, 10)], fill=GOLD)            # gold collar
    return img


def explosion(n=6, size=48, seed=7):
    rng = random.Random(seed)
    puffs = [(rng.uniform(0, 2 * math.pi), rng.uniform(0.35, 1.0), rng.uniform(0.5, 1.0)) for _ in range(14)]
    WHITE, YEL, ORA, RED = (255, 250, 210, 255), (255, 214, 80, 255), (240, 120, 36, 255), (170, 44, 24, 255)
    frames = []
    c = size / 2
    for i in range(n):
        t = (i + 1) / n
        img = blank(size, size)
        d = ImageDraw.Draw(img)
        R = 6 + 16 * math.sqrt(t)
        smoke_amt = max(0.0, (t - 0.45) / 0.55)
        for ang, dist, pr in puffs:
            x = c + math.cos(ang) * R * dist * 0.8
            y = c + math.sin(ang) * R * dist * 0.8 - 4 * smoke_amt
            r = R * 0.45 * pr
            m = min(1.0, smoke_amt * 1.6)
            col = (int(170 + (84 - 170) * m), int(44 + (78 - 44) * m), int(24 + (74 - 24) * m), 255)
            r *= 1 - 0.25 * max(0.0, smoke_amt - 0.6)
            d.ellipse([x - r, y - r, x + r, y + r], fill=col)
        layers = [(ORA, 0.75), (YEL, 0.52), (WHITE, 0.28)]
        for col, k in layers:
            rr = R * k * (1 - smoke_amt * 1.1)
            if rr < 1:
                continue
            for ang, dist, pr in puffs[:8]:
                x = c + math.cos(ang) * rr * 0.4
                y = c + math.sin(ang) * rr * 0.4
                r = rr * 0.6 * pr
                d.ellipse([x - r, y - r, x + r, y + r], fill=col)
        if smoke_amt > 0.6:  # dither the last frames so the smoke fades out
            px = img.load()
            final = smoke_amt > 0.95
            for yy in range(size):
                for xx in range(size):
                    gone = (xx + yy) % 2 == 0 if final else (xx + 2 * yy) % 4 == 0
                    if px[xx, yy][3] and gone:
                        px[xx, yy] = (0, 0, 0, 0)
        frames.append(img)
    return frames


if __name__ == "__main__":
    pickups = [outline(f) for f in (health(), armor(), ammo(), red_key())]
    sheet([pickups], 24, 24, 4).save("out/pickup_sheet.png")
    exp = explosion()
    sheet([exp], 48, 48, 6).save("out/patlama_sheet.png")
    # preview: pickups upscaled 8x, explosion 4x
    a = preview([pickups], ["Pickup'lar"], 24, 24, 4, 8, "Can · Zırh · Mermi · Kırmızı anahtar · 24x24")
    b = preview([exp], ["Patlama, 6 kare"], 48, 48, 6, 4, "Patlama · 48x48")
    W = max(a.width, b.width)
    out = Image.new("RGB", (W, a.height + b.height), (34, 30, 30))
    out.paste(a, (0, 0))
    out.paste(b, (0, a.height))
    out.save("out/pickup_patlama_onizleme.png")
