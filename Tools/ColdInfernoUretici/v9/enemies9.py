"""Buz Bombacisi and Golge sheets (32x48 cells, rows: walk 4, attack 3, pain 1, death 4)."""
import math, random
from PIL import Image, ImageDraw
from lib9 import *

FW, FH = 32, 48

SKIN = ramp3((120, 150, 170), 0.35)
KEG = ramp3((56, 58, 72), 0.4)
BAND = C(90, 220, 255)


def bomber(step=0, crouch=0, heat=0.0):
    img = blank(FW, FH)
    by = 47
    lift = (0, 1, 0, 1)[step % 4]
    # legs
    la = (0, 2, 0, -2)[step % 4]
    img = rect(img, [11 + la, 38 + crouch, 14 + la, by], SKIN)
    img = rect(img, [18 - la, 38 + crouch, 21 - la, by], SKIN)
    d = ImageDraw.Draw(img)
    d.rectangle([10 + la, by - 1, 15 + la, by], fill=SKIN[2]); d.rectangle([17 - la, by - 1, 22 - la, by], fill=SKIN[2])
    oy = crouch - lift
    # keg on the back (behind the body)
    img = rect(img, [4, 16 + oy, 15, 34 + oy], KEG)
    d = ImageDraw.Draw(img)
    for y in (20, 29):
        d.line([(4, y + oy), (15, y + oy)], fill=BAND if heat < 0.9 else C(255, 255, 255), width=2)
    d.line([(9, 16 + oy), (7, 11 + oy)], fill=C(160, 140, 110))
    spark = C(255, 240, 160) if step % 2 == 0 else C(255, 160, 60)
    d.point([(7, 10 + oy), (6, 9 + oy), (8, 9 + oy)], fill=spark)
    # hunched body
    img = ellipse(img, [9, 20 + oy, 24, 40 + oy], SKIN)
    # arm holding the strap
    img = rect(img, [20, 26 + oy, 23, 35 + oy], SKIN)
    d = ImageDraw.Draw(img)
    d.line([(12, 22 + oy), (16, 34 + oy)], fill=C(90, 60, 40), width=2)  # strap
    # head: big grin, ears
    img = ellipse(img, [14, 12 + oy, 27, 25 + oy], SKIN)
    d = ImageDraw.Draw(img)
    d.polygon([(15, 15 + oy), (11, 10 + oy), (17, 13 + oy)], fill=SKIN[1])
    d.polygon([(25, 14 + oy), (29, 9 + oy), (24, 12 + oy)], fill=SKIN[2])
    eye = C(120, 255, 255)
    d.point([(19, 17 + oy), (24, 17 + oy)], fill=eye)
    d.line([(18, 21 + oy), (25, 21 + oy)], fill=C(20, 20, 30))
    d.point([(19, 22 + oy), (21, 22 + oy), (23, 22 + oy)], fill=C(240, 240, 250))
    img = glow(img, 7, 9 + oy, 3, (255, 210, 120), 0.6)
    if heat > 0:
        img = glow(img, 10, 25 + oy, 6 + heat * 10, (140, 230, 255) if heat < 0.9 else (255, 255, 255), 0.4 + 0.5 * heat)
    return outline(img)


def bomber_death():
    frames = []
    for i in range(4):
        img = blank(FW, FH)
        d = ImageDraw.Draw(img)
        rng = random.Random(i)
        if i < 3:
            r = 6 + i * 6
            d.ellipse([16 - r, 30 - r, 16 + r, 30 + r], outline=C(200, 240, 255), width=2)
            if i == 0:
                d.ellipse([16 - r, 30 - r, 16 + r, 30 + r], fill=C(240, 250, 255))
            for k in range(10 + i * 4):
                a = rng.random() * 6.28
                dist = r * rng.uniform(0.6, 1.2)
                x, y = 16 + math.cos(a) * dist, 30 + math.sin(a) * dist
                d.rectangle([x, y, x + 1, y + 1], fill=C(60, 60, 70) if k % 3 else C(255, 200, 100))
        d.ellipse([8, 43, 24, 47], fill=C(30, 34, 44))
        for k in range(5):
            x = rng.randint(9, 23)
            d.point([(x, 44 + rng.randint(0, 2))], fill=C(90, 220, 255) if k % 2 else C(70, 70, 80))
        frames.append(img)
    return frames


ROBE = ramp3((60, 36, 92), 0.5)
ROBE_IN = C(14, 8, 24)
CLAW = C(210, 200, 230)


def shade(phase=0, reach=0.0, lean=0):
    img = blank(FW, FH)
    hover = int(round(math.sin(phase * math.pi / 2) * 1.5))
    oy = -hover
    # tattered robe: hem points sway with the phase
    hem = []
    for k in range(7):
        x = 6 + k * 3.4
        hem.append((x + math.sin(phase * 1.6 + k) * 1.5, 44 + oy + (3 if k % 2 else 0)))
    pts = [(12 + lean, 14 + oy), (20 + lean, 14 + oy), (27, 30 + oy)] + list(reversed(hem)) + [(5, 30 + oy)]
    img = poly(img, pts, ROBE)
    # hood
    img = poly(img, [(9 + lean, 22 + oy), (12 + lean, 6 + oy), (16 + lean, 3 + oy), (21 + lean, 7 + oy), (23 + lean, 22 + oy)], ROBE)
    d = ImageDraw.Draw(img)
    d.ellipse([12 + lean, 9 + oy, 20 + lean, 19 + oy], fill=ROBE_IN)
    eye = C(255, 90, 230)
    d.point([(14 + lean, 13 + oy), (18 + lean, 13 + oy)], fill=eye)
    img = glow(img, 16 + lean, 13 + oy, 4, (255, 90, 230), 0.5)
    # arms with claws
    d = ImageDraw.Draw(img)
    for s in (-1, 1):
        sx = 16 + lean + s * 6
        ex = sx + s * (2 + reach * 7)
        ey = 30 + oy - reach * 20
        d.line([(sx, 18 + oy), (ex, ey)], fill=ROBE[2], width=3)
        for c in range(3):
            tx = ex + s * (c - 1) * 2 + s * reach * 2
            ty = ey + (5 - reach * 10)
            d.line([(ex, ey), (tx, ty)], fill=CLAW)
    return outline(img)


def shade_death():
    base = shade(0)
    frames = []
    for i in range(4):
        frames.append(dissolve(base, 0.18 + i * 0.25, i, rise=i * 3, col=C(200, 120, 255)))
    return frames


def build():
    walk = [bomber(i) for i in range(4)]
    attack = [bomber(0, 2, 0.35), bomber(1, 3, 0.7), bomber(0, 3, 1.0)]
    pain = [flash(bomber(0))]
    sh = sheet([walk, attack, pain, bomber_death()], FW, FH, 4)
    save("Enemies", "T_Bombaci_Sheet", sh)
    preview(sh, 5, "/tmp/bombaci.png", bg=(60, 70, 90))

    walk = [shade(i) for i in range(4)]
    attack = [shade(0, 0.3, 1), shade(1, 0.8, 2), shade(2, 1.0, 3)]
    pain = [flash(shade(0))]
    sh = sheet([walk, attack, pain, shade_death()], FW, FH, 4)
    save("Enemies", "T_Golge_Sheet", sh)
    preview(sh, 5, "/tmp/golge.png", bg=(60, 70, 90))


if __name__ == "__main__":
    build()
