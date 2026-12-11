"""FX frames, ability icons/pickups and the layered animated title screen."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from lib9 import *


def boulder(i):
    rng = random.Random(4)
    img = blank(32, 32)
    pts = []
    for k in range(9):
        a = 2 * math.pi * k / 9 + i * 0.35
        r = 12 + rng.randint(-2, 2)
        pts.append((16 + math.cos(a) * r, 16 + math.sin(a) * r))
    img = poly(img, pts, ramp3((110, 130, 160), 0.35))
    d = ImageDraw.Draw(img)
    for k in range(5):
        a = rng.random() * 6.28 + i * 0.35
        d.line([(16 + math.cos(a) * 3, 16 + math.sin(a) * 3), (16 + math.cos(a) * 9, 16 + math.sin(a) * 9)], fill=C(200, 230, 255))
    return outline(img)


def dark_orb(i):
    img = blank(24, 24)
    r = 7 + (i % 2)
    img = ellipse(img, [12 - r, 12 - r, 12 + r, 12 + r], ramp3((110, 50, 200), 0.4))
    img = ellipse(img, [9, 8, 14, 13], ramp3((230, 190, 255), 0.2))
    img = glow(img, 12, 12, 11, (170, 90, 255), 0.5)
    d = ImageDraw.Draw(img)
    for k in range(3):
        a = i * 0.8 + k * 2.1
        d.point([(12 + math.cos(a) * 10, 12 + math.sin(a) * 10)], fill=C(220, 170, 255))
    return img


def shadow_burst(i, n=5):
    rng = random.Random(i)
    img = blank(48, 48)
    d = ImageDraw.Draw(img)
    t = i / (n - 1)
    for k in range(14):
        a = rng.random() * 6.28
        dist = 4 + t * 18 + rng.random() * 4
        r = max(1, int((1 - t) * 6 + rng.random() * 3))
        x, y = 24 + math.cos(a) * dist, 24 + math.sin(a) * dist - t * 6
        col = C(60, 20, 90, int(255 * (1 - t * 0.6))) if k % 3 else C(170, 100, 255, int(255 * (1 - t)))
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)
    return img


def meteor(i):
    img = blank(48, 48)
    d = ImageDraw.Draw(img)
    for k in range(6):  # tail streaks (up-left)
        L = 18 + k * 3 + (i % 2) * 3
        d.line([(24, 30), (24 - L * 0.7, 30 - L)], fill=C(150, 220, 255, 200 - k * 25), width=6 - k)
    img = ellipse(img, [14, 20, 34, 40], ramp3((170, 220, 255), 0.35))
    img = glow(img, 24, 30, 16, (200, 240, 255), 0.6)
    d = ImageDraw.Draw(img)
    for k in range(4):
        a = i * 0.9 + k * 1.5
        d.point([(24 + math.cos(a) * 8, 30 + math.sin(a) * 8)], fill=C(255, 255, 255))
    return img


def dust(i, n=5):
    rng = random.Random(10 + i)
    img = blank(48, 48)
    d = ImageDraw.Draw(img)
    t = i / (n - 1)
    for k in range(18):
        a = rng.random() * 6.28
        dist = 3 + t * 16 + rng.random() * 5
        r = max(1, int(3 + t * 4 + rng.random() * 2))
        x, y = 24 + math.cos(a) * dist, 26 + math.sin(a) * dist * 0.7 - t * 4
        v = rng.randint(-15, 15)
        d.ellipse([x - r, y - r, x + r, y + r], fill=C(150 + v, 150 + v, 160 + v, int(230 * (1 - t))))
    for k in range(6):  # stone chips
        a = rng.random() * 6.28
        x, y = 24 + math.cos(a) * (6 + t * 20), 26 + math.sin(a) * (6 + t * 20) + t * t * 10
        d.rectangle([x, y, x + 2, y + 2], fill=C(90, 90, 104, int(255 * (1 - t * 0.5))))
    return img


# ------------------------------------------------------------------ abilities
def icon_base(col):
    img = blank(32, 32)
    img = rect(img, [1, 1, 30, 30], ramp3((14, 26, 44), 0.3))
    d = ImageDraw.Draw(img)
    d.rectangle([1, 1, 30, 30], outline=C(*col))
    d.rectangle([2, 2, 29, 29], outline=C(col[0] // 2, col[1] // 2, col[2] // 2))
    return img


def icon_nova():
    img = icon_base((120, 230, 255))
    d = ImageDraw.Draw(img)
    for k in range(8):
        a = k * math.pi / 4
        d.line([(16 + math.cos(a) * 4, 16 + math.sin(a) * 4), (16 + math.cos(a) * 12, 16 + math.sin(a) * 12)], fill=C(200, 245, 255), width=2)
        d.point([(16 + math.cos(a + 0.4) * 9, 16 + math.sin(a + 0.4) * 9)], fill=C(120, 200, 255))
    d.ellipse([11, 11, 21, 21], outline=C(255, 255, 255))
    return glow(img, 16, 16, 8, (170, 240, 255), 0.5)


def icon_dash():
    img = icon_base((150, 210, 255))
    d = ImageDraw.Draw(img)
    for k, y in enumerate((9, 16, 23)):
        d.line([(5 + k * 2, y), (17 + k * 2, y)], fill=C(120, 180, 230))
    d.polygon([(14, 6), (27, 16), (14, 26), (18, 16)], fill=C(220, 245, 255))
    d.polygon([(14, 6), (27, 16), (14, 26), (18, 16)], outline=C(90, 160, 220))
    return img


def icon_meteor():
    img = icon_base((255, 200, 120))
    d = ImageDraw.Draw(img)
    for k in range(4):
        d.line([(19, 19), (6 + k * 2, 5 + k)], fill=C(150, 220, 255, 220 - k * 40), width=3 - (k > 1))
    img = ellipse(img, [15, 15, 26, 26], ramp3((180, 225, 255), 0.35))
    img = glow(img, 20, 20, 9, (210, 245, 255), 0.5)
    d = ImageDraw.Draw(img)
    d.line([(4, 28), (28, 28)], fill=C(255, 190, 100))
    return img


def orb_pickup(icon):
    img = blank(40, 40)
    img = glow(img, 20, 20, 19, (140, 220, 255), 0.7)
    small = icon.resize((24, 24), Image.NEAREST)
    img.alpha_composite(small, (8, 8))
    d = ImageDraw.Draw(img)
    d.ellipse([3, 3, 36, 36], outline=C(220, 250, 255))
    return img


# ------------------------------------------------------------------ title screen layers (480x270)
W, H = 480, 270


def menu_sky():
    a = np.zeros((H, W, 4), np.uint8)
    top, bot = np.array((6, 8, 26)), np.array((40, 52, 96))
    for y in range(H):
        t = (y / H) ** 1.3
        col = top + (bot - top) * t
        a[y, :, :3] = col
    a[..., 3] = 255
    img = Image.fromarray(a).copy()
    # ordered dithering bands so the gradient reads as pixel art
    px = img.load()
    for y in range(H):
        for x in range(W):
            if BAYER[y % 4, x % 4] > 0.6 and y % 2 == 0:
                r, g, b, _ = px[x, y]
                px[x, y] = (max(0, r - 3), max(0, g - 3), max(0, b - 5), 255)
    return img


def menu_aurora():
    img = blank(W, H)
    a = np.array(img).astype(float)
    xs = np.arange(W)
    for band, (col, y0, amp, ph) in enumerate([((60, 220, 170), 52, 16, 0.0), ((120, 120, 255), 70, 22, 1.7), ((80, 255, 200), 40, 10, 3.1)]):
        centre = y0 + np.sin(xs / 47.0 + ph) * amp + np.sin(xs / 13.0 + ph * 2) * 3
        for x in range(W):
            for y in range(max(0, int(centre[x]) - 26), min(H, int(centre[x]) + 6)):
                d = (centre[x] - y) / 26.0
                curtain = 0.55 + 0.45 * math.sin(x * 0.55 + ph * 3) * math.sin(x * 0.13 + ph)
                k = np.clip(1 - abs(d - 0.35) / 0.65, 0, 1) ** 1.2 * max(0.0, curtain) * (0.6 + 0.4 * math.sin(x / 31.0 + ph))
                k = round(k * 4) / 4
                if k > 0:
                    a[y, x, :3] = np.maximum(a[y, x, :3], np.array(col) * 1.0)
                    a[y, x, 3] = max(a[y, x, 3], k * 120)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).copy()


def menu_moon():
    img = blank(W, H)
    img = glow(img, 360, 58, 46, (150, 190, 255), 0.35)
    img = ellipse(img, [340, 38, 380, 78], ramp3((226, 236, 255), 0.25))
    d = ImageDraw.Draw(img)
    for cx, cy, r in ((352, 52, 4), (366, 64, 3), (358, 70, 2)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=C(190, 204, 232))
    return img


def ridge(seed, base_y, amp, rough, col, snow=True):
    rng = random.Random(seed)
    img = blank(W, H)
    d = ImageDraw.Draw(img)
    pts = []
    y = base_y
    peaks = [(rng.randint(0, W), rng.randint(amp // 2, amp)) for _ in range(7)]
    heights = []
    for x in range(0, W + 1):
        h = base_y
        for px_, pa in peaks:
            h -= max(0, pa - abs(x - px_) * (pa / 70.0))
        h += math.sin(x / 7.0 + seed) * rough
        heights.append(h)
        pts.append((x, h))
    d.polygon(pts + [(W, H), (0, H)], fill=C(*col))
    if snow:
        for x, h in enumerate(heights[:W]):
            depth = 3 + (6 if h < base_y - amp * 0.5 else 0)
            for k in range(int(depth)):
                if 0 <= h + k < H:
                    img.putpixel((x, int(h + k)), C(200, 214, 236) if k < depth - 2 else C(150, 168, 200))
    return img


def menu_mountains():
    img = ridge(3, 200, 110, 2, (44, 54, 88))
    img.alpha_composite(ridge(8, 215, 70, 1.5, (32, 40, 70)))
    return img


def menu_castle():
    """Castle silhouette with towers, spires and battlements on a crag."""
    img = blank(W, H)
    d = ImageDraw.Draw(img)
    body = C(18, 20, 40)
    rim = C(70, 90, 140)
    d.polygon([(130, 270), (150, 200), (200, 188), (300, 186), (340, 196), (370, 270)], fill=body)  # crag
    d.rectangle([170, 140, 330, 200], fill=body)
    for x in range(170, 331, 10):
        d.rectangle([x, 134, x + 5, 140], fill=body)
    towers = [(160, 96, 22), (205, 70, 18), (250, 40, 26), (296, 74, 18), (338, 104, 20)]
    for cx, top, w in towers:
        d.rectangle([cx - w // 2, top, cx + w // 2, 200], fill=body)
        d.polygon([(cx - w // 2 - 3, top), (cx, top - w * 1.4), (cx + w // 2 + 3, top)], fill=body)
        d.line([(cx - w // 2 - 3, top), (cx, top - w * 1.4)], fill=rim)
        d.line([(cx - w // 2, top + 1), (cx - w // 2, 200)], fill=rim)
    d.polygon([(250, 40 - 36), (246, 4), (254, 4)], fill=body)
    d.line([(170, 140), (330, 140)], fill=rim)
    # snow on the roofs
    for cx, top, w in towers:
        for k in range(3):
            d.line([(cx - w // 2 - 2 + k, top - 1 - k), (cx - 1, top - w * 1.4 + 3 + k)], fill=C(160, 180, 220))
    return img


def menu_windows():
    rng = random.Random(5)
    img = blank(W, H)
    d = ImageDraw.Draw(img)
    spots = [(160, 120), (160, 150), (205, 100), (205, 130), (250, 70), (250, 100), (250, 130), (296, 104), (296, 140),
             (338, 130), (190, 170), (220, 170), (280, 170), (310, 170), (245, 165)]
    for x, y in spots:
        d.rectangle([x - 1, y - 2, x + 1, y + 2], fill=C(255, 196, 100))
        d.point([(x, y - 3)], fill=C(255, 220, 150))
    img = glow(img, 250, 100, 3, (255, 200, 110), 0.0)
    big = img.filter(ImageFilter.GaussianBlur(3))
    out = blank(W, H)
    ba = np.array(big).astype(float); ba[..., 3] *= 0.6
    out.alpha_composite(Image.fromarray(ba.astype(np.uint8)))
    out.alpha_composite(img)
    return out


def menu_fog():
    a = np.zeros((H, W, 4), np.uint8)
    rng = np.random.default_rng(3)
    g = rng.random((6, 24))
    big = np.array(Image.fromarray((g * 255).astype(np.uint8)).resize((W, 120), Image.BICUBIC)).astype(float) / 255
    for y in range(120):
        for x in range(W):
            k = big[y, x] * (1 - abs(y - 60) / 60.0)
            k = round(k * 5) / 5
            yy = 160 + y
            if k > 0.2 and yy < H:
                a[yy, x] = (150, 170, 210, int(k * 120))
    return Image.fromarray(a).copy()


def menu_fore():
    """Snowy foreground: dead trees, gravestones and a frozen ridge."""
    rng = random.Random(9)
    img = blank(W, H)
    d = ImageDraw.Draw(img)
    pts = [(0, 236)]
    for x in range(0, W + 1, 8):
        pts.append((x, 236 + math.sin(x / 40.0) * 8 + rng.randint(-2, 2)))
    d.polygon(pts + [(W, H), (0, H)], fill=C(196, 212, 236))
    for x, y in pts[1:]:
        d.line([(x - 8, y + 4), (x, y + 4)], fill=C(150, 170, 206))
    dark = C(10, 10, 20)

    def tree(x, y, s):
        d.line([(x, y), (x, y - 50 * s)], fill=dark, width=max(1, int(4 * s)))
        for k in range(5):
            by = y - (18 + k * 7) * s
            L = (16 - k * 2) * s
            d.line([(x, by), (x - L, by - L * 0.7)], fill=dark, width=max(1, int(2 * s)))
            d.line([(x, by - 3), (x + L * 0.8, by - L * 0.9)], fill=dark, width=max(1, int(2 * s)))
    tree(30, 246, 1.6); tree(70, 250, 1.1); tree(440, 248, 1.7); tree(405, 252, 1.0)
    for x in (110, 128, 370, 352):
        d.rectangle([x - 4, 238, x + 4, 252], fill=dark)
        d.ellipse([x - 4, 233, x + 4, 243], fill=dark)
        d.line([(x - 4, 233), (x + 4, 233)], fill=C(200, 214, 236))
    return img


def menu_vignette():
    a = np.zeros((H, W, 4), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    k = np.clip((d - 0.75) / 0.6, 0, 1)
    k = np.round(k * 6) / 6
    a[..., 3] = (k * 200).astype(np.uint8)
    return Image.fromarray(a).copy()


def tiny(col, n):
    img = blank(n, n)
    d = ImageDraw.Draw(img)
    if n == 3:
        d.point([(1, 0), (0, 1), (1, 1), (2, 1), (1, 2)], fill=col)
    else:
        d.rectangle([0, 0, n - 1, n - 1], fill=col)
    return img


def build():
    F, U, P = "FX", "UI", "Pickups"
    for i in range(4):
        save(F, f"T_Boulder_{i}", boulder(i))
        save(F, f"T_DarkOrb_{i}", dark_orb(i))
        save(F, f"T_Meteor_{i}", meteor(i))
    for i in range(5):
        save(F, f"T_ShadowBurst_{i}", shadow_burst(i))
        save(F, f"T_Dust_{i}", dust(i))
    nova, dash, met = icon_nova(), icon_dash(), icon_meteor()
    save(U, "T_Ability_Nova", nova); save(U, "T_Ability_Dash", dash); save(U, "T_Ability_Meteor", met)
    save(P, "T_Pickup_AbilityNova", orb_pickup(nova))
    save(P, "T_Pickup_AbilityDash", orb_pickup(dash))
    save(P, "T_Pickup_AbilityMeteor", orb_pickup(met))
    save(U, "T_Menu_Sky", menu_sky())
    save(U, "T_Menu_Aurora", menu_aurora())
    save(U, "T_Menu_Moon", menu_moon())
    save(U, "T_Menu_Mountains", menu_mountains())
    save(U, "T_Menu_Castle", menu_castle())
    save(U, "T_Menu_Windows", menu_windows())
    save(U, "T_Menu_Fog", menu_fog())
    save(U, "T_Menu_Fore", menu_fore())
    save(U, "T_Menu_Vignette", menu_vignette())
    save(U, "T_Menu_Star", tiny(C(230, 240, 255), 3))
    save(U, "T_Menu_Flake", tiny(C(235, 242, 255), 2))
    save(F, "T_Snowflake", tiny(C(255, 255, 255), 4))


if __name__ == "__main__":
    build()
    comp = blank(W, H)
    for n in ("Sky", "Aurora", "Moon", "Mountains", "Castle", "Windows", "Fog", "Fore", "Vignette"):
        comp.alpha_composite(Image.open(f"{OUT}/UI/T_Menu_{n}.png"))
    preview(comp, 2, "/tmp/menu9.png")
    import glob
    ims = [Image.open(p) for p in sorted(glob.glob(OUT + "/FX/*.png")) + sorted(glob.glob(OUT + "/Pickups/*.png")) + sorted(glob.glob(OUT + "/UI/T_Ability*.png"))]
    sh = blank(12 * 52, ((len(ims) + 11) // 12) * 52)
    for i, im in enumerate(ims):
        sh.paste(im, ((i % 12) * 52, (i // 12) * 52), im)
    preview(sh, 3, "/tmp/fx9.png", bg=(60, 66, 80))
