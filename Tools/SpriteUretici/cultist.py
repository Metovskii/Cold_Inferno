"""Kultist enemy: 32x48 frames. Rows: walk(4), attack(3), hurt(1), death(4)."""
from PIL import Image, ImageDraw
from pixel import blank, outline, shade_rows, tint, sheet, preview

FW, FH = 32, 48

ROBE = (128, 36, 28, 255)
ROBE_L = (172, 64, 42, 255)
ROBE_D = (82, 20, 18, 255)
FOLD = (70, 18, 16, 255)
HOOD_IN = (30, 20, 20, 255)
EYE = (140, 255, 96, 255)
EYE_DEAD = (40, 50, 36, 255)
BELT = (66, 42, 28, 255)
BUCKLE = (196, 160, 80, 255)
SKIN = (176, 152, 130, 255)
FEET = (46, 30, 26, 255)
STEEL = (206, 196, 178, 255)
STEEL_D = (118, 100, 86, 255)
BLOOD = (96, 12, 12, 255)


def body(bob=0, leg=0, arm="down", eyes=EYE, sway=0):
    img = blank(FW, FH)
    d = ImageDraw.Draw(img)
    b = bob
    # feet
    d.rectangle([10 + leg, 43, 13 + leg, 45], fill=FEET)
    d.rectangle([18 - leg, 43, 21 - leg, 45], fill=FEET)
    # robe (hem sways with the step)
    d.polygon([(11, 17 + b), (21, 17 + b), (25 + sway, 43), (7 + sway, 43)], fill=ROBE)
    # left sleeve, hanging
    d.polygon([(10, 18 + b), (7, 30 + b), (10, 31 + b), (12, 20 + b)], fill=ROBE)
    d.rectangle([7, 31 + b, 9, 32 + b], fill=SKIN)
    # right arm + blade
    if arm == "down":
        d.polygon([(21, 18 + b), (25, 30 + b), (22, 31 + b), (20, 21 + b)], fill=ROBE)
        d.rectangle([23, 31 + b, 25, 32 + b], fill=SKIN)
        d.line([(25, 33 + b), (27, 40 + b)], fill=STEEL)
        d.line([(24, 33 + b), (26, 39 + b)], fill=STEEL_D)
    elif arm == "up":
        d.polygon([(21, 18 + b), (26, 8 + b), (28, 10 + b), (23, 21 + b)], fill=ROBE)
        d.rectangle([26, 6 + b, 28, 8 + b], fill=SKIN)
        d.line([(27, 5 + b), (30, 0)], fill=STEEL)
        d.line([(26, 5 + b), (29, 0)], fill=STEEL_D)
    elif arm == "swing":
        d.polygon([(21, 18 + b), (27, 23 + b), (26, 26 + b), (20, 22 + b)], fill=ROBE)
        d.rectangle([27, 24 + b, 29, 26 + b], fill=SKIN)
        d.line([(29, 27 + b), (30, 35 + b)], fill=STEEL)
        d.line([(28, 27 + b), (29, 34 + b)], fill=STEEL_D)
    # hood
    d.polygon([(17, 3 + b), (21, 8 + b), (22, 17 + b), (10, 17 + b), (11, 8 + b), (14, 4 + b)], fill=ROBE)
    shade_rows(img, ROBE, ROBE_L, ROBE_D)
    d = ImageDraw.Draw(img)
    # face opening + eyes
    d.ellipse([13, 9 + b, 19, 16 + b], fill=HOOD_IN)
    d.point([(14, 12 + b), (17, 12 + b)], fill=eyes)
    # belt, buckle, robe folds
    d.line([(10, 28 + b), (22, 28 + b)], fill=BELT)
    d.point([(16, 28 + b)], fill=BUCKLE)
    d.line([(14, 30 + b), (13 + sway, 42)], fill=FOLD)
    d.line([(18, 30 + b), (19 + sway, 42)], fill=FOLD)
    return img


def squash(img, sy):
    """Shrink vertically, keep feet on the ground."""
    h = max(1, int(FH * sy))
    small = img.resize((FW, h), Image.NEAREST)
    out = blank(FW, FH)
    out.paste(small, (0, FH - h), small)
    return out


def fall(img, angle, drop):
    rot = img.rotate(angle, resample=Image.NEAREST, center=(16, 45), expand=False)
    out = blank(FW, FH)
    out.paste(rot, (0, drop), rot)
    return out


def corpse():
    img = blank(FW, FH)
    d = ImageDraw.Draw(img)
    d.ellipse([3, 41, 29, 46], fill=BLOOD)
    d.ellipse([5, 37, 25, 44], fill=ROBE)
    d.ellipse([20, 36, 28, 42], fill=ROBE)  # hood
    shade_rows(img, ROBE, ROBE_L, ROBE_D)
    d = ImageDraw.Draw(img)
    d.point([(24, 39)], fill=EYE_DEAD)
    d.line([(4, 44), (10, 46)], fill=STEEL)  # dropped blade
    return img


def build():
    walk = [body(0, 1, sway=1), body(1, 0), body(0, -1, sway=-1), body(1, 0)]
    attack = [body(0, 0, "up"), body(1, 0, "swing"), body(0, 0, "down")]
    hurt = [tint(body(0, 0, eyes=(255, 255, 255, 255)), (255, 255, 255), 0.55)]
    d1 = body(0, 0, eyes=(255, 255, 255, 255))
    death = [
        fall(d1, 8, 0),
        squash(body(0, 0, eyes=EYE_DEAD), 0.78),
        fall(squash(body(0, 0, eyes=EYE_DEAD), 0.5), -14, 0),
        corpse(),
    ]
    rows = [walk, attack, hurt, death]
    rows = [[outline(f) for f in r] for r in rows]
    return rows


if __name__ == "__main__":
    rows = build()
    sheet(rows, FW, FH, 4).save("out/kultist_sheet.png")
    preview(rows, ["Yürüme", "Saldırı", "Hasar", "Ölüm"], FW, FH, 4, 6,
            "Kültist · 32x48 · satır başına 1 animasyon").save("out/kultist_onizleme.png")
