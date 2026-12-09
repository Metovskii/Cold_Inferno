"""Demonic enemies: Kosucu Iblis (32x48), Pas Devi (48x64), Pas Rahibi boss (48x64), green fireball (16x16)."""
import math
import random
from PIL import Image, ImageDraw
from pixel import blank, outline, shade_rows, tint, sheet, preview

# shared demon palette
SKIN, SKIN_L, SKIN_D = (132, 30, 30, 255), (184, 60, 44, 255), (74, 14, 22, 255)
BONE, BONE_D = (226, 212, 178, 255), (140, 120, 94, 255)
EYE_Y = (255, 226, 70, 255)
EYE_G = (150, 255, 100, 255)
MAW = (26, 8, 10, 255)
RUST, RUST_L, RUST_D = (126, 74, 40, 255), (176, 112, 62, 255), (78, 42, 24, 255)
EMBER1, EMBER2 = (255, 200, 80, 255), (230, 90, 30, 255)
ASH, ASH_D = (70, 62, 60, 255), (44, 38, 38, 255)
FIRE_G, FIRE_L, FIRE_W = (70, 200, 60, 255), (150, 255, 110, 255), (235, 255, 220, 255)


def thick(d, pts, fill, w=2):
    d.line(pts, fill=fill, width=w)


def flash(img):
    return tint(img, (255, 255, 255), 0.6)


def burn(img, steps=4, seed=3):
    """Demon death: the body burns away from the top as embers, leaving an ash pile."""
    w, h = img.size
    rng = random.Random(seed)
    src = img.load()
    ys = [y for y in range(h) for x in range(w) if src[x, y][3]]
    top, bot = min(ys), max(ys)
    noise = {(x, y): 0.65 * (y - top) / max(1, bot - top) + 0.35 * rng.random()
             for y in range(h) for x in range(w)}
    frames = []
    for k in range(1, steps):
        t = k / steps * 1.05
        f = img.copy()
        px = f.load()
        for y in range(h):
            for x in range(w):
                if not px[x, y][3]:
                    continue
                n = noise[(x, y)]
                if n < t - 0.10:
                    px[x, y] = (0, 0, 0, 0)
                elif n < t - 0.04:
                    px[x, y] = EMBER1
                elif n < t + 0.03:
                    px[x, y] = EMBER2
        # a few sparks drifting up
        for _ in range(6 + 2 * k):
            sx, sy = rng.randint(w // 4, 3 * w // 4), rng.randint(top, top + int((bot - top) * t))
            if 0 <= sx < w and 0 <= sy < h:
                px[sx, sy] = EMBER1
        frames.append(f)
    pile = blank(w, h)
    d = ImageDraw.Draw(pile)
    d.ellipse([w * 0.22, h - 7, w * 0.78, h - 1], fill=ASH_D)
    d.ellipse([w * 0.30, h - 9, w * 0.66, h - 3], fill=ASH)
    for _ in range(5):
        d.point([(rng.randint(int(w * 0.3), int(w * 0.7)), rng.randint(h - 8, h - 3))], fill=EMBER2)
    frames.append(pile)
    return frames


# ======================================================== Kosucu Iblis 32x48
def imp(bob=0, leg=0, pose="walk", swing=0):
    img = blank(32, 48)
    d = ImageDraw.Draw(img)
    b = bob
    # tail
    thick(d, [(19, 27 + b), (25, 34), (27, 40), (29, 37)], SKIN_D, 2)
    d.polygon([(28, 35), (31, 36), (29, 39)], fill=SKIN_D)
    # legs (digitigrade)
    for side, off in ((-1, leg), (1, -leg)):
        hip = 16 + side * 3
        knee = (16 + side * 6 + off, 35)
        ankle = (16 + side * 4 + off, 41)
        thick(d, [(hip, 27 + b), knee], SKIN, 3)
        thick(d, [knee, ankle], SKIN, 2)
        d.line([(ankle[0] - 2, 44), (ankle[0] + 2, 44)], fill=BONE)
        d.line([ankle, (ankle[0], 44)], fill=SKIN, width=2)
    # torso, hunched
    d.polygon([(10, 14 + b), (22, 14 + b), (20, 28 + b), (12, 28 + b)], fill=SKIN)
    # arms
    if pose == "walk":
        la, ra = (6, 30 + b - swing), (26, 30 + b + swing)
    elif pose == "raise":
        la, ra = (4, 6 + b), (28, 6 + b)
    elif pose == "slash":
        la, ra = (5, 24 + b), (29, 22 + b)
    else:  # recover
        la, ra = (7, 28 + b), (25, 28 + b)
    for sh, hand in (((10, 15 + b), la), ((22, 15 + b), ra)):
        elbow = ((sh[0] + hand[0]) // 2 + (-2 if hand[0] < 16 else 2), (sh[1] + hand[1]) // 2)
        thick(d, [sh, elbow, hand], SKIN, 2)
    # head + horns
    d.ellipse([11, 5 + b, 21, 15 + b], fill=SKIN)
    shade_rows(img, SKIN, SKIN_L, SKIN_D)
    d = ImageDraw.Draw(img)
    for sh, hand in (((10, 15 + b), la), ((22, 15 + b), ra)):  # claws
        for k in (-1, 0, 1):
            dirx = -1 if hand[0] < 16 else 1
            d.line([hand, (hand[0] + dirx * 2 + k, hand[1] + (3 if pose != "raise" else -3))], fill=BONE)
    thick(d, [(12, 7 + b), (9, 3 + b), (8, 0 + b if b else 0)], BONE, 2)
    thick(d, [(20, 7 + b), (23, 3 + b), (24, 0 + b if b else 0)], BONE, 2)
    d.point([(8, 1 + b), (24, 1 + b)], fill=BONE_D)
    # face
    d.line([(13, 8 + b), (15, 9 + b)], fill=SKIN_D)
    d.line([(19, 8 + b), (17, 9 + b)], fill=SKIN_D)
    d.point([(14, 10 + b), (18, 10 + b)], fill=EYE_Y)
    d.line([(13, 12 + b), (19, 12 + b)], fill=MAW)
    d.rectangle([14, 13 + b, 18, 13 + b], fill=MAW)
    d.point([(14, 12 + b), (16, 12 + b), (18, 12 + b), (15, 13 + b), (17, 13 + b)], fill=BONE)
    # ribs
    for y in (18, 21, 24):
        d.line([(13, y + b), (15, y + b)], fill=SKIN_D)
        d.line([(17, y + b), (19, y + b)], fill=SKIN_D)
    return img


def build_imp():
    walk = [imp(0, 2, swing=2), imp(1, 0), imp(0, -2, swing=-2), imp(1, 0)]
    attack = [imp(0, 0, "raise"), imp(2, 1, "slash"), imp(1, 0, "recover")]
    hurt = [flash(imp(0, 0))]
    death = burn(imp(0, 0), seed=11)
    return [[outline(f) for f in r] for r in (walk, attack, hurt, death)]


# ============================================================ Pas Devi 48x64
def brute(bob=0, leg=0, pose="walk", sway=0):
    img = blank(48, 64)
    d = ImageDraw.Draw(img)
    b = bob
    # legs
    for side, off in ((-1, leg), (1, -leg)):
        x = 24 + side * 8
        d.polygon([(x - 5, 42 + b), (x + 5, 42 + b), (x + 4 + off, 57), (x - 4 + off, 57)], fill=SKIN)
        d.rectangle([x - 6 + off, 57, x + 5 + off, 61], fill=RUST)  # iron boots
    # torso
    d.ellipse([12, 15 + b, 36, 46 + b], fill=SKIN)
    # arms
    if pose == "walk":
        lf, rf = (5 + sway, 45 + b), (43 - sway, 45 + b)
    elif pose == "raise":
        lf, rf = (14, 2 + b), (34, 2 + b)
    elif pose == "slam":
        lf, rf = (16, 52), (32, 52)
    else:
        lf, rf = (8, 40 + b), (40, 40 + b)
    for sh, fist in (((12, 21 + b), lf), ((36, 21 + b), rf)):
        elbow = ((sh[0] + fist[0]) // 2 + (-3 if fist[0] < 24 else 3), (sh[1] + fist[1]) // 2)
        thick(d, [sh, elbow, fist], SKIN, 6)
        thick(d, [elbow, fist], SKIN_D, 1)
    # head
    d.ellipse([18, 8 + b, 30, 21 + b], fill=SKIN)
    shade_rows(img, SKIN, SKIN_L, SKIN_D)
    d = ImageDraw.Draw(img)
    # fists with iron knuckles
    for fist in (lf, rf):
        d.ellipse([fist[0] - 5, fist[1] - 5, fist[0] + 5, fist[1] + 5], fill=SKIN_D)
        d.line([(fist[0] - 4, fist[1] - 3), (fist[0] + 4, fist[1] - 3)], fill=RUST_L, width=2)
        d.point([(fist[0] - 3, fist[1] - 5), (fist[0], fist[1] - 6), (fist[0] + 3, fist[1] - 5)], fill=BONE)
    # rusted armour fused to the body
    d.polygon([(6, 17 + b), (17, 13 + b), (19, 23 + b), (8, 27 + b)], fill=RUST)
    d.polygon([(42, 17 + b), (31, 13 + b), (29, 23 + b), (40, 27 + b)], fill=RUST)
    d.polygon([(17, 26 + b), (31, 26 + b), (29, 38 + b), (19, 38 + b)], fill=RUST)
    shade_rows(img, RUST, RUST_L, RUST_D)
    d = ImageDraw.Draw(img)
    for p in ((9, 19), (39, 19), (20, 28), (28, 28), (24, 35)):
        d.point([(p[0], p[1] + b)], fill=BONE_D)  # rivets
    d.line([(24, 27 + b), (24, 37 + b)], fill=RUST_D)
    # big horns
    thick(d, [(19, 11 + b), (13, 7 + b), (11, 1 + b if b else 1), (14, 0)], BONE, 3)
    thick(d, [(29, 11 + b), (35, 7 + b), (37, 1 + b if b else 1), (34, 0)], BONE, 3)
    # three eyes, tusked jaw
    d.point([(21, 13 + b), (27, 13 + b), (24, 11 + b)], fill=EYE_Y)
    d.rectangle([20, 16 + b, 28, 19 + b], fill=MAW)
    d.line([(20, 16 + b), (20, 14 + b)], fill=BONE)
    d.line([(28, 16 + b), (28, 14 + b)], fill=BONE)
    d.point([(22, 19 + b), (24, 19 + b), (26, 19 + b)], fill=BONE)
    # chain belt
    for x in range(12, 37, 3):
        d.point([(x, 41 + b)], fill=RUST_L)
    return img


def build_brute():
    walk = [brute(0, 2, sway=1), brute(1, 0), brute(0, -2, sway=-1), brute(1, 0)]
    slam = brute(2, 0, "slam")
    sd = ImageDraw.Draw(slam)
    for x0, x1 in ((6, 14), (34, 42), (18, 30)):  # ground cracks
        sd.line([(x0, 62), (x1, 63)], fill=EMBER2)
    attack = [brute(0, 0, "raise"), slam, brute(1, 0, "recover")]
    hurt = [flash(brute(0, 0))]
    death = burn(brute(0, 0), seed=5)
    return [[outline(f) for f in r] for r in (walk, attack, hurt, death)]


# ======================================================== Pas Rahibi 48x64
ROBE, ROBE_L, ROBE_D = (58, 26, 52, 255), (92, 44, 80, 255), (30, 12, 28, 255)
GOLD = (210, 166, 70, 255)


def orb(d, cx, cy, r):
    d.ellipse([cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1], fill=FIRE_G)
    d.ellipse([cx - r + 1, cy - r + 1, cx + r - 1, cy + r - 1], fill=FIRE_L)
    if r > 2:
        d.ellipse([cx - r + 3, cy - r + 3, cx + r - 3, cy + r - 3], fill=FIRE_W)


def priest(bob=0, pose="float", flick=0, orb_r=2):
    img = blank(48, 64)
    d = ImageDraw.Draw(img)
    b = bob
    # shadow on the ground (does not bob)
    d.ellipse([14, 60, 34, 63], fill=(20, 10, 18, 160))
    # robe with ragged hem
    hem = [(8, 52 + b)]
    for i, x in enumerate(range(10, 41, 3)):
        hem.append((x, 56 + b + (3 if (i + flick) % 2 else 0)))
    d.polygon([(17, 20 + b), (31, 20 + b), (40, 52 + b)] + hem[::-1][:-1] + [(8, 52 + b)], fill=ROBE)
    # cowl behind the head
    d.polygon([(15, 10 + b), (24, 4 + b), (33, 10 + b), (34, 24 + b), (14, 24 + b)], fill=ROBE)
    # arms / sleeves
    if pose == "float":
        lh, rh = (9, 36 + b), (39, 36 + b)
    elif pose == "summon":
        lh, rh = (10, 8 + b), (38, 8 + b)
    else:  # beam: both hands forward, together
        lh, rh = (20, 34 + b), (28, 34 + b)
    for sh, hand in (((17, 23 + b), lh), ((31, 23 + b), rh)):
        thick(d, [sh, hand], ROBE, 5)
    shade_rows(img, ROBE, ROBE_L, ROBE_D)
    d = ImageDraw.Draw(img)
    # goat skull face
    d.ellipse([19, 9 + b, 29, 21 + b], fill=BONE)
    d.polygon([(21, 18 + b), (27, 18 + b), (25, 24 + b), (23, 24 + b)], fill=BONE)
    d.line([(19, 14 + b), (21, 15 + b)], fill=BONE_D)
    d.line([(29, 14 + b), (27, 15 + b)], fill=BONE_D)
    # ram horns curling outward
    thick(d, [(20, 10 + b), (15, 6 + b), (11, 8 + b), (11, 13 + b), (14, 15 + b)], BONE_D, 3)
    thick(d, [(28, 10 + b), (33, 6 + b), (37, 8 + b), (37, 13 + b), (34, 15 + b)], BONE_D, 3)
    # three green eyes
    d.point([(22, 14 + b), (26, 14 + b), (24, 11 + b)], fill=EYE_G)
    d.point([(23, 21 + b), (25, 21 + b)], fill=MAW)
    # gold sigil on the chest (invented: ring with a downward fork)
    d.ellipse([20, 30 + b, 28, 38 + b], outline=GOLD)
    d.line([(24, 31 + b), (24, 44 + b)], fill=GOLD)
    d.line([(24, 40 + b), (21, 44 + b)], fill=GOLD)
    d.line([(24, 40 + b), (27, 44 + b)], fill=GOLD)
    # hands = green fire
    if pose == "beam":
        orb(d, 24, 34 + b, orb_r)
    else:
        orb(d, lh[0], lh[1], orb_r)
        orb(d, rh[0], rh[1], orb_r)
    if pose == "summon" and orb_r >= 4:
        orb(d, 24, 4 + b, orb_r - 1)
    return img


def build_priest():
    float_ = [priest(0, flick=0), priest(1, flick=1), priest(2, flick=0), priest(1, flick=1)]
    summon = [priest(0, "summon", orb_r=3), priest(0, "summon", flick=1, orb_r=5)]
    beam = [priest(1, "beam", orb_r=3), priest(1, "beam", flick=1, orb_r=6)]
    hurt = [flash(priest(0))]
    death = burn(priest(0), seed=9)
    rows = [float_, summon, beam, hurt, death]
    return [[outline(f) for f in r] for r in rows]


# ======================================================== fireball 16x16
def fireball():
    frames = []
    for k in range(4):
        img = blank(16, 16)
        d = ImageDraw.Draw(img)
        # tail flicker
        for i in range(3):
            r = 2 - i * 0.5
            x = 4 - i * 2 + (k % 2)
            d.ellipse([x - r, 8 - r + (1 if (i + k) % 2 else -1), x + r, 8 + r + (1 if (i + k) % 2 else -1)], fill=FIRE_G)
        orb(d, 9, 8, 3 + (k % 2))
        frames.append(outline(img, (20, 60, 20, 255)))
    return frames


if __name__ == "__main__":
    imp_rows = build_imp()
    sheet(imp_rows, 32, 48, 4).save("out/kosucu_iblis_sheet.png")
    brute_rows = build_brute()
    sheet(brute_rows, 48, 64, 4).save("out/pas_devi_sheet.png")
    pr_rows = build_priest()
    sheet(pr_rows, 48, 64, 4).save("out/pas_rahibi_sheet.png")
    fb = fireball()
    sheet([fb], 16, 16, 4).save("out/yesil_ates_topu_sheet.png")

    a = preview(imp_rows, ["Yürüme", "Saldırı", "Hasar", "Ölüm"], 32, 48, 4, 5, "Koşucu İblis · 32x48")
    b = preview(brute_rows, ["Yürüme", "Ezme", "Hasar", "Ölüm"], 48, 64, 4, 4, "Pas Devi · 48x64")
    c = preview(pr_rows, ["Süzülme", "Çağırma", "Işın", "Hasar", "Ölüm"], 48, 64, 4, 4, "Pas Rahibi (boss) · 48x64")
    f = preview([fb], ["Ateş topu"], 16, 16, 4, 8, "Yeşil ateş topu · 16x16")
    a.save("out/kosucu_iblis_onizleme.png")
    b.save("out/pas_devi_onizleme.png")
    c.save("out/pas_rahibi_onizleme.png")
    f.save("out/ates_topu_onizleme.png")
