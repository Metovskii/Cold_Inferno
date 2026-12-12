"""Cold Inferno key art / store covers. Builds a 960x540 pixel scene from the game's own sprites, upscales 2x
(nearest) and adds soft light, then crops the store sizes. Output: Marketing/."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
ART = os.path.join(ROOT, "SourceArt", "ColdInferno", "Art")
FONT = os.path.join(HERE, "fonts", "Anton-Regular.ttf")
OUT = os.path.join(ROOT, "Marketing")
os.makedirs(OUT, exist_ok=True)
W, H = 960, 540


def img(rel):
    return Image.open(os.path.join(ART, rel)).convert("RGBA")


def cell(sheet, cw, ch, col, row):
    return img(sheet).crop((col * cw, row * ch, (col + 1) * cw, (row + 1) * ch))


def up(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def tint(im, rgb, amt):
    a = np.array(im).astype(np.float32)
    a[..., :3] = a[..., :3] * (1 - amt) + np.array(rgb, np.float32) * amt
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def glow(size, centre, radius, rgb, alpha):
    yy, xx = np.mgrid[0:size[1], 0:size[0]]
    d = np.sqrt((xx - centre[0]) ** 2 + (yy - centre[1]) ** 2) / radius
    a = np.clip(1 - d, 0, 1) ** 2 * alpha
    out = np.zeros((size[1], size[0], 4), np.float32)
    out[..., :3] = rgb
    out[..., 3] = a * 255
    return Image.fromarray(out.astype(np.uint8))


def paste(base, im, x, y):
    base.alpha_composite(im, (int(x), int(y)))


def scene():
    s = Image.new("RGBA", (480, 270))
    for n in ("Sky", "Aurora", "Moon", "Mountains"):
        s.alpha_composite(img(f"UI/T_Menu_{n}.png"))
    s = up(s, 2)
    # hellfire glow behind the castle: the "inferno" in the cold
    s.alpha_composite(glow((W, H), (480, 420), 460, (255, 60, 20), 0.85))
    s.alpha_composite(glow((W, H), (480, 330), 220, (255, 130, 50), 0.45))
    castle = Image.new("RGBA", (480, 270))
    for n in ("Castle", "Windows"):
        castle.alpha_composite(img(f"UI/T_Menu_{n}.png"))
    s.alpha_composite(up(castle, 2))

    # the boss looms over the gate, casting
    boss = up(cell("Enemies/T_Boss_Sheet.png", 128, 192, 1, 4), 2)
    s.alpha_composite(glow((W, H), (480, 230), 230, (90, 200, 255), 0.5))
    paste(s, boss, 480 - boss.width // 2, 132)

    fog = up(img("UI/T_Menu_Fog.png"), 2)
    s.alpha_composite(fog)

    # horde in the snow
    kult = cell("Enemies/T_Kultist_Sheet.png", 64, 64, 0, 0)
    devi = cell("Enemies/T_PasDevi_Sheet.png", 96, 128, 0, 0)
    golge = cell("Enemies/T_Golge_Sheet.png", 64, 64, 0, 0)
    for x, y, im, k in ((318, 318, kult, 2), (580, 314, kult, 2), (392, 346, golge, 2), (500, 350, kult, 2)):
        paste(s, tint(up(im, k), (20, 20, 50), 0.25), x, y)
    s.alpha_composite(up(img("UI/T_Menu_Fore.png"), 2))
    paste(s, tint(up(devi, 2), (10, 10, 30), 0.15), -14, 262)
    paste(s, tint(up(devi.transpose(Image.FLIP_LEFT_RIGHT), 2), (10, 10, 30), 0.15), 782, 268)

    # player: plasma rifle firing, bolt in flight
    gun = up(img("Weapons/T_Plasma_Fire_1.png"), 2)
    paste(s, gun, 480 - gun.width // 2 + 40, H - gun.height + 6)
    ball = up(img("FX/T_PlasmaBall_1.png"), 3)
    s.alpha_composite(glow((W, H), (500, 352), 110, (120, 220, 255), 0.75))
    paste(s, ball, 500 - ball.width // 2, 352 - ball.height // 2)
    burst = up(img("FX/T_PlasmaBurst_2.png"), 2)
    paste(s, burst, 160, 300)
    s.alpha_composite(up(img("UI/T_Menu_Vignette.png"), 2))
    return s


def snow(im, n, seed, big=False):
    r = np.random.default_rng(seed)
    d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y = r.uniform(0, im.width), r.uniform(0, im.height)
        k = int(r.choice([2, 2, 4, 4, 6] if big else [2, 2, 4]))
        a = int(r.uniform(140, 255))
        d.rectangle((x, y, x + k - 1, y + k - 1), fill=(235, 245, 255, a))


def title(im, cx, top, width):
    logo = img("UI/T_Logo.png")
    k = max(1, int(width / logo.width))
    lg = up(logo, k)
    shadow = Image.new("RGBA", lg.size, (0, 0, 0, 0))
    shadow.paste((10, 20, 40, 200), mask=lg.split()[3])
    gl = Image.new("RGBA", im.size)
    gl.alpha_composite(lg, (cx - lg.width // 2, top))
    gl = gl.filter(ImageFilter.GaussianBlur(k * 6))
    a = np.array(gl).astype(np.float32); a[..., 3] *= 1.4
    im.alpha_composite(Image.fromarray(a.clip(0, 255).astype(np.uint8)))
    im.alpha_composite(shadow, (cx - lg.width // 2 + k, top + k * 2))
    im.alpha_composite(lg, (cx - lg.width // 2, top))
    return top + lg.height


def text(im, s, cx, y, size, rgb, spacing=0):
    f = ImageFont.truetype(FONT, size)
    d = ImageDraw.Draw(im)
    w = d.textlength(s, font=f) + spacing * (len(s) - 1)
    x = cx - w / 2
    o = max(2, size // 12)
    for ch in s:
        d.text((x + o, y + o), ch, font=f, fill=(5, 10, 25, 230))
        d.text((x, y), ch, font=f, fill=rgb)
        x += d.textlength(ch, font=f) + spacing


def key_art():
    s = scene()
    big = up(s, 2)  # 1920x1080
    snow(big, 380, 3, big=True)
    return big


def save(im, name):
    p = os.path.join(OUT, name)
    im.convert("RGB").save(p)
    print(p, im.size)


art = key_art()
# 1920x1080 key art with logo
k1 = art.copy()
bottom = title(k1, 960, 28, 1000)
text(k1, "BUZ CEHENNEMİ SENİ BEKLİYOR", 960, bottom + 6, 52, (255, 170, 90), 8)
save(k1, "ColdInferno_KeyArt_1920x1080.png")
save(art, "ColdInferno_KeyArt_NoLogo_1920x1080.png")


def crop(src, cx, cy, w, h, out_w, out_h):
    x0 = int(max(0, min(src.width - w, cx - w / 2)))
    y0 = int(max(0, min(src.height - h, cy - h / 2)))
    return src.crop((x0, y0, x0 + w, y0 + h)).resize((out_w, out_h), Image.LANCZOS)


# itch.io cover 630x500 (from 1361x1080 region)
c = crop(art, 960, 540, 1361, 1080, 630, 500)
title(c, 315, 22, 560)
save(c, "ColdInferno_Cover_630x500.png")
# Steam main capsule 616x353 and header 460x215
for (w, h, name, lw, ty) in ((616, 353, "Capsule_616x353", 520, 14), (460, 215, "Header_460x215", 390, 10), (920, 430, "Capsule_920x430", 780, 22)):
    c = crop(art, 960, 520, 1920, int(1920 * h / w), w, h)
    title(c, w // 2, ty, lw)
    save(c, f"ColdInferno_{name}.png")
# vertical 600x900 (library / poster)
c = crop(art, 960, 540, 720, 1080, 600, 900)
b = title(c, 300, 40, 560)
text(c, "BUZ CEHENNEMİ SENİ BEKLİYOR", 300, b + 10, 30, (255, 170, 90), 3)
save(c, "ColdInferno_Vertical_600x900.png")
