"""Boss sheets (64x96 cells, 6 columns, rows: walk 4, attack 3, ring 3, slam 3, summon 2, pain 1, death 5)."""
import math, random
from PIL import Image, ImageDraw
from lib9 import *

FW, FH = 64, 96

# ------------------------------------------------------------------ Kar Kolosu (ice golem)
ROCK = ramp3((104, 120, 146), 0.38)
ROCK_D = ramp3((76, 88, 112), 0.38)
FROST = C(220, 240, 255)
CORE = (110, 240, 255)


def frost_spots(img, seed, n=40):
    rng = random.Random(seed)
    a = img.load()
    for i in range(n):
        x, y = rng.randint(2, FW - 3), rng.randint(2, FH - 3)
        if a[x, y][3] and a[x, y - 1][3]:
            a[x, y] = FROST
    return img


def rockball(img, cx, cy, rx, ry, ramp=ROCK, seed=0):
    rng = random.Random(seed)
    pts = []
    for k in range(10):
        a = 2 * math.pi * k / 10
        pts.append((cx + math.cos(a) * rx * rng.uniform(0.88, 1.06), cy + math.sin(a) * ry * rng.uniform(0.88, 1.06)))
    return poly(img, pts, ramp)


def colossus(step=0, lfist=(0, 0), rfist=(0, 0), core=0.5, mouth=False, head_dy=0, held=False, crouch=0, dust=False):
    img = blank(FW, FH)
    sw = (0, 2, 0, -2)[step % 4]
    by = 95
    # legs
    img = rockball(img, 22 - sw * 0.5, 82 + crouch, 9, 13, ROCK_D, 1)
    img = rockball(img, 42 + sw * 0.5, 82 + crouch, 9, 13, ROCK_D, 2)
    oy = crouch
    # torso
    img = rockball(img, 32, 52 + oy, 21, 22, ROCK, 3)
    # shoulders
    img = rockball(img, 12, 36 + oy, 9, 8, ROCK, 4)
    img = rockball(img, 52, 36 + oy, 9, 8, ROCK, 5)
    # arms + fists (offsets move the fists)
    for side, (fx, fy), seed in ((-1, lfist, 6), (1, rfist, 7)):
        sx = 32 + side * 21
        ex, ey = sx + side * 4 + fx, 66 + oy + fy
        d = ImageDraw.Draw(img)
        d.line([(sx, 38 + oy), (ex, ey)], fill=ROCK_D[1], width=9)
        img = rockball(img, ex, ey + 3, 8, 8, ROCK, seed)
    # head
    img = rockball(img, 32, 25 + oy + head_dy, 8, 7, ROCK, 8)
    d = ImageDraw.Draw(img)
    eye = C(140, 250, 255)
    hy = 24 + oy + head_dy
    d.line([(27, hy), (30, hy)], fill=eye); d.line([(34, hy), (37, hy)], fill=eye)
    if mouth:
        d.rectangle([29, hy + 4, 35, hy + 7], fill=C(10, 20, 30))
    # glowing core in the chest
    cy = 50 + oy
    d.polygon([(32, cy - 7), (38, cy), (32, cy + 7), (26, cy)], fill=C(*CORE))
    d.polygon([(32, cy - 3), (35, cy), (32, cy + 3), (29, cy)], fill=C(240, 255, 255))
    img = glow(img, 32, cy, 8 + core * 10, CORE, 0.35 + core * 0.4)
    img = glow(img, 32, hy, 4, (140, 250, 255), 0.35)
    img = frost_spots(img, step + 11, 55)
    if held:
        img = rockball(img, 32 + rfist[0] + 25, 66 + oy + rfist[1] - 9, 8, 8, ramp3((140, 170, 200), 0.35), 9)
    if dust:
        d = ImageDraw.Draw(img)
        rng = random.Random(3)
        for k in range(16):
            x = rng.randint(0, 63); y = rng.randint(84, 95)
            d.ellipse([x - 2, y - 1, x + 2, y + 1], fill=C(200, 215, 235, 200))
    return outline(img)


def colossus_death():
    base = colossus(0, core=0.1)
    frames = []
    for i in range(5):
        if i < 4:
            f = blank(FW, FH)
            src = base.load(); dst = f.load()
            rng = random.Random(i)
            for y in range(FH):
                for x in range(FW):
                    if src[x, y][3] and rng.random() > i * 0.18:
                        ny = min(FH - 1, y + int(i * i * 3 * (y / FH + 0.3)) + rng.randint(0, i))
                        dst[x, ny] = src[x, y]
            frames.append(f)
        else:
            f = blank(FW, FH)
            for k, (cx, cy, r) in enumerate(((20, 90, 7), (34, 88, 9), (47, 91, 6), (28, 84, 5), (40, 82, 4))):
                f = rockball(f, cx, cy, r, r * 0.7, ROCK_D, k)
            f = frost_spots(f, 4, 20)
            frames.append(outline(f))
    return frames


def build_colossus():
    walk = [colossus(i, (0, (0, -3, 0, 3)[i]), (0, (0, 3, 0, -3)[i])) for i in range(4)]
    attack = [colossus(0, rfist=(4, -14), held=True), colossus(0, rfist=(6, -34), held=True, core=0.8), colossus(0, rfist=(-6, -26), core=0.9)]
    ring = [colossus(0, (-8, -16), (8, -16), core=0.7), colossus(0, (-12, -26), (12, -26), core=0.9, mouth=True), colossus(0, (-12, -26), (12, -26), core=1.0, mouth=True)]
    slam = [colossus(0, (6, -40), (-6, -40), core=0.6, head_dy=-1), colossus(0, (4, -20), (-4, -20), core=0.8), colossus(0, (6, 14), (-6, 14), core=1.0, crouch=4, dust=True)]
    summon = [colossus(0, (-4, -8), (4, -8), core=0.9, mouth=True, head_dy=-3), colossus(0, (-10, -20), (10, -20), core=1.0, mouth=True, head_dy=-4)]
    pain = [flash(colossus(0))]
    return sheet([walk, attack, ring, slam, summon, pain, colossus_death()], FW, FH, 6)


# ------------------------------------------------------------------ Golge Rahibe (shadow priestess)
P_ROBE = ramp3((44, 26, 70), 0.55)
P_LINE = C(150, 80, 220)
MASK = ramp3((230, 226, 236), 0.25)
ORB = (190, 110, 255)


def priestess(phase=0, staff_up=0.0, arms=0.0, halo=0.5, orb=0.5, ring=False):
    img = blank(FW, FH)
    bob = int(round(math.sin(phase * math.pi / 2) * 2))
    oy = -bob - 4
    # halo (crescent) behind the head
    d = ImageDraw.Draw(img)
    d.arc([18, 2 + oy, 46, 30 + oy], 200, 520, fill=C(170, 100, 255), width=2)
    img = glow(img, 32, 14 + oy, 12 + halo * 6, (170, 100, 255), 0.25 + halo * 0.35)
    # robe: tall, flaring, hem waving
    hem = [(10 + k * 4.4 + math.sin(phase * 1.5 + k) * 1.5, 92 + (2 if k % 2 else -1)) for k in range(11)]
    img = poly(img, [(24, 28 + oy), (40, 28 + oy), (50, 70), (56, 92)] + list(reversed(hem)) + [(8, 92), (14, 70)], P_ROBE)
    d = ImageDraw.Draw(img)
    d.line([(32, 34 + oy), (32, 90)], fill=P_LINE)
    for y in range(44, 90, 12):
        d.line([(28, y), (36, y)], fill=P_LINE)
    # hood + mask
    img = poly(img, [(22, 30 + oy), (25, 12 + oy), (32, 7 + oy), (39, 12 + oy), (42, 30 + oy)], P_ROBE)
    img = ellipse(img, [26, 13 + oy, 38, 28 + oy], MASK)
    d = ImageDraw.Draw(img)
    d.line([(28, 19 + oy), (31, 20 + oy)], fill=C(20, 10, 30)); d.line([(33, 20 + oy), (36, 19 + oy)], fill=C(20, 10, 30))
    d.point([(29, 20 + oy), (35, 20 + oy)], fill=C(255, 80, 220))
    d.line([(32, 23 + oy), (32, 26 + oy)], fill=C(150, 140, 170))
    # left arm (raised with `arms`)
    lx, ly = 16 - arms * 6, 52 + oy - arms * 34
    d.line([(25, 34 + oy), (lx, ly)], fill=P_ROBE[2], width=4)
    d.ellipse([lx - 2, ly - 2, lx + 2, ly + 2], fill=MASK[1])
    # staff in the right hand
    sx, top = 50, 6 + oy - staff_up * 6
    hy = 54 + oy - staff_up * 18
    d.line([(39, 34 + oy), (sx, hy)], fill=P_ROBE[2], width=4)
    d.line([(sx, top + 8), (sx + 2 * (1 - staff_up), 95)], fill=C(60, 50, 70), width=2)
    d.arc([sx - 6, top, sx + 6, top + 12], 180, 360, fill=C(200, 180, 120))
    img = ellipse(img, [sx - 4, top + 2, sx + 4, top + 10], ramp3(ORB, 0.3))
    img = glow(img, sx, top + 6, 6 + orb * 10, ORB, 0.4 + orb * 0.4)
    if ring:
        d = ImageDraw.Draw(img)
        for k in range(12):
            a = 2 * math.pi * k / 12 + phase * 0.3
            x, y = 32 + math.cos(a) * 28, 54 + math.sin(a) * 12
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=C(200, 140, 255))
    return outline(img)


def priestess_death():
    base = priestess(0, halo=0.2)
    return [dissolve(base, 0.12 + i * 0.2, i, rise=i * 4, col=C(180, 110, 255)) for i in range(5)]


def build_priestess():
    walk = [priestess(i) for i in range(4)]
    attack = [priestess(0, 0.4, orb=0.7), priestess(0, 0.8, orb=1.0), priestess(0, 1.0, orb=1.2)]
    ring = [priestess(0, 0.3, 0.6, halo=0.8, ring=True), priestess(1, 0.5, 0.9, halo=1.0, ring=True), priestess(2, 0.6, 1.0, halo=1.2, ring=True)]
    slam = [priestess(0, 0.9, 0.5, orb=1.0), priestess(1, 1.0, 0.7, orb=1.2), priestess(2, 0.6, 0.3, orb=0.8)]
    summon = [priestess(0, 0.5, 1.0, halo=1.2), priestess(1, 0.7, 1.0, halo=1.5)]
    pain = [flash(priestess(0))]
    return sheet([walk, attack, ring, slam, summon, pain, priestess_death()], FW, FH, 6)


# ------------------------------------------------------------------ Kis Krali (winter king)
ARMOR = ramp3((120, 150, 190), 0.4)
ARMOR_D = ramp3((70, 90, 130), 0.4)
CAPE = ramp3((30, 50, 120), 0.5)
GOLD = C(230, 190, 80)
ICE = ramp3((170, 225, 255), 0.3)


def king(step=0, sword=0.0, raise_l=0.0, aura=0.3, slam=False, crouch=0):
    img = blank(FW, FH)
    sw = (0, 1, 0, -1)[step % 4]
    oy = crouch
    # cape behind
    hem = [(6 + k * 5.2 + math.sin(step * 1.4 + k) * 1.2, 93 + (1 if k % 2 else -1)) for k in range(11)]
    img = poly(img, [(18, 30 + oy), (46, 30 + oy), (58, 92)] + list(reversed(hem)) + [(6, 92)], CAPE)
    # legs
    img = rect(img, [22 + sw, 70 + oy, 29 + sw, 94], ARMOR_D)
    img = rect(img, [35 - sw, 70 + oy, 42 - sw, 94], ARMOR_D)
    # body
    img = poly(img, [(18, 32 + oy), (46, 32 + oy), (44, 72 + oy), (20, 72 + oy)], ARMOR)
    d = ImageDraw.Draw(img)
    d.line([(32, 34 + oy), (32, 70 + oy)], fill=GOLD)
    d.line([(20, 54 + oy), (44, 54 + oy)], fill=GOLD, width=2)
    d.polygon([(28, 40 + oy), (32, 36 + oy), (36, 40 + oy), (32, 46 + oy)], fill=C(150, 230, 255))
    # spiky ice pauldrons
    for s in (-1, 1):
        cx = 32 + s * 16
        img = ellipse(img, [cx - 8, 28 + oy, cx + 8, 40 + oy], ARMOR)
        img = poly(img, [(cx - 3, 30 + oy), (cx + s * 7, 18 + oy), (cx + 4, 31 + oy)], ICE)
    # head: helm, frost beard, ice crown
    img = rect(img, [26, 16 + oy, 38, 30 + oy], ARMOR_D)
    d = ImageDraw.Draw(img)
    d.rectangle([28, 21 + oy, 36, 23 + oy], fill=C(10, 14, 30))
    d.point([(29, 22 + oy), (35, 22 + oy)], fill=C(220, 250, 255))
    img = poly(img, [(27, 27 + oy), (37, 27 + oy), (34, 36 + oy), (32, 38 + oy), (30, 36 + oy)], ramp3((220, 235, 250), 0.25))
    d = ImageDraw.Draw(img)
    d.rectangle([25, 14 + oy, 39, 17 + oy], fill=GOLD)
    for k, h in enumerate((8, 13, 18, 13, 8)):
        x = 26 + k * 3
        img = poly(img, [(x - 2, 15 + oy), (x + 0.5, 15 + oy - h), (x + 3, 15 + oy)], ICE)
    img = glow(img, 32, 6 + oy, 8 + aura * 6, (170, 230, 255), 0.2 + aura * 0.4)
    img = glow(img, 32, 22 + oy, 4, (220, 250, 255), 0.5)
    d = ImageDraw.Draw(img)
    # left arm (scepter hand)
    lx, ly = 12 - raise_l * 4, 60 + oy - raise_l * 34
    d.line([(18, 36 + oy), (lx, ly)], fill=ARMOR_D[1], width=5)
    if raise_l > 0:
        img = glow(img, lx, ly - 4, 5 + raise_l * 8, (170, 230, 255), 0.7)
    # right arm + ice greatsword
    if slam:
        hx, hy = 44, 64 + oy
        tip = (58, 95)
    else:
        ang = math.radians(-80 + sword * 170)   # -80: point down, 90: raised overhead
        hx, hy = 48 - sword * 4, 60 + oy - sword * 26
        tip = (hx + math.cos(ang) * 34 * 0.4, hy - math.sin(ang) * 34)
    d = ImageDraw.Draw(img)
    d.line([(46, 36 + oy), (hx, hy)], fill=ARMOR_D[1], width=5)
    bx, by = tip
    perp = (-(by - hy), bx - hx)
    L = max(1.0, math.hypot(*perp))
    px_, py_ = perp[0] / L * 3, perp[1] / L * 3
    img = poly(img, [(hx + px_, hy + py_), (bx, by), (hx - px_, hy - py_)], ICE)
    d = ImageDraw.Draw(img)
    d.line([(hx - py_ * 1.5, hy + px_ * 1.5), (hx + py_ * 1.5, hy - px_ * 1.5)], fill=GOLD, width=2)
    if sword > 0.5 or slam:
        img = glow(img, bx, by, 6, (200, 245, 255), 0.6)
    if slam:
        d = ImageDraw.Draw(img)
        rng = random.Random(4)
        for k in range(10):
            x = 46 + rng.randint(-14, 14); y = 92 - rng.randint(0, 12)
            d.polygon([(x, 95), (x + 2, y), (x + 4, 95)], fill=C(200, 240, 255))
    return outline(img)


def king_death():
    base = king(0, aura=0.2)
    frames = []
    for i in range(5):
        f = blank(FW, FH)
        src = base.load(); dst = f.load()
        rng = random.Random(i)
        for y in range(FH):
            for x in range(FW):
                if src[x, y][3] and rng.random() > i * 0.2:
                    dx = int((x - 32) * i * 0.12) + rng.randint(-i, i)
                    dy = int(i * i * 1.5 * (y / FH))
                    nx, ny = x + dx, min(FH - 1, y + dy)
                    if 0 <= nx < FW:
                        dst[nx, ny] = src[x, y] if rng.random() > i * 0.15 else C(200, 240, 255)
        frames.append(f)
    return frames


def build_king():
    walk = [king(i) for i in range(4)]
    attack = [king(0, 0.3, aura=0.5), king(0, 0.55, aura=0.8), king(0, 0.7, aura=1.0)]
    ring = [king(0, 0.8, 0.5, aura=1.0), king(1, 1.0, 0.8, aura=1.3), king(2, 1.0, 1.0, aura=1.5)]
    slam = [king(0, 1.0, aura=0.8), king(0, 0.6, aura=1.0), king(0, slam=True, aura=1.2, crouch=3)]
    summon = [king(0, 0.1, 0.8, aura=1.0), king(1, 0.1, 1.0, aura=1.4)]
    pain = [flash(king(0))]
    return sheet([walk, attack, ring, slam, summon, pain, king_death()], FW, FH, 6)


def build():
    for name, fn in (("T_Kolos_Sheet", build_colossus), ("T_Rahibe_Sheet", build_priestess), ("T_KisKrali_Sheet", build_king)):
        sh = fn()
        save("Enemies", name, sh)
        preview(sh, 2, f"/tmp/{name}.png", bg=(60, 70, 90))


if __name__ == "__main__":
    build()
