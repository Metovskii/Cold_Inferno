"""Cold Inferno teaser: key art + in-game shots with slow push-in, title cards, menu music. 1920x1080 30fps."""
import os, subprocess, sys
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
MK = ROOT + "/Marketing"
FONT = ROOT + "/Tools/ColdInfernoUretici/v10/fonts/Anton-Regular.ttf"
OUT = sys.argv[1] if len(sys.argv) > 1 else MK + "/ColdInferno_Teaser.mp4"
shots = sys.argv[2:] if len(sys.argv) > 2 else [MK + s for s in (  # one per caption below
    "/Screenshots/CI_01_Arena_Plazma.png", "/Screenshots/CI_02_Sehir_Makineli.png", "/Screenshots/CI_07_Golge_Katedrali.png",
    "/Steam/ekran_goruntuleri/10_taht.jpg", "/Steam/ekran_goruntuleri/03_bombaci.jpg", "/Screenshots/CI_08_Taht_Kis_Krali.png")]
W, H = 1920, 1080
os.makedirs("frames", exist_ok=True)

def fit(im):
    im = im.convert("RGB")
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    return im.crop((x, y, x + W, y + H))

def card(text, sub=None, size=110):
    im = Image.new("RGB", (W, H), (6, 8, 16))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, size)
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, H / 2 - size * 0.75), text, font=f, fill=(190, 230, 255))
    if sub:
        f2 = ImageFont.truetype(FONT, 46)
        w2 = d.textlength(sub, font=f2)
        d.text(((W - w2) / 2, H / 2 + size * 0.55), sub, font=f2, fill=(255, 170, 90))
    return im

def caption(im, text):
    im = im.copy()
    d = ImageDraw.Draw(im, "RGBA")
    f = ImageFont.truetype(FONT, 64)
    w = d.textlength(text, font=f)
    d.rectangle((0, H - 170, W, H - 70), fill=(0, 0, 0, 120))
    d.text(((W - w) / 2, H - 162), text, font=f, fill=(255, 210, 150))
    return im

segs = []  # (image, seconds, zoom_from, zoom_to)
key = Image.open(MK + "/ColdInferno_Cover_NoLogo_1920x1080.png")
logo = Image.open(MK + "/ColdInferno_Cover_1920x1080.png")
segs.append((card("BUZ CEHENNEMİ UYANDI", "AN INFERNO OF ICE HAS AWOKEN"), 2.5, 1.0, 1.0))
segs.append((key, 3.5, 1.0, 1.12))
caps = ["ALAN HASARLI PLAZMA", "BEŞ SİLAH", "ON BÖLÜM", "DÖRT BOSS", "DEV DÜŞMANLAR", "KIŞ KRALI SENİ BEKLİYOR"]
for i, s in enumerate(shots):
    segs.append((caption(fit(Image.open(s)), caps[i % len(caps)]), 2.6, 1.04, 1.12))
segs.append((logo, 5.0, 1.12, 1.0))
segs.append((card("COLD INFERNO", "YAKINDA · COMING SOON", 150), 3.0, 1.0, 1.0))
FPS = 30
n = 0
total = sum(s[1] for s in segs)
for im, sec, z0, z1 in segs:
    frames = int(sec * FPS)
    for k in range(frames):
        t = k / max(1, frames - 1)
        z = z0 + (z1 - z0) * (t * t * (3 - 2 * t))
        cw, ch = W / z, H / z
        x0, y0 = (W - cw) / 2, (H - ch) / 2
        fr = im.crop((round(x0), round(y0), round(x0 + cw), round(y0 + ch))).resize((W, H), Image.BILINEAR)
        fade = min(1.0, k / 8, (frames - 1 - k) / 8)
        if fade < 1:
            fr = Image.blend(Image.new("RGB", (W, H)), fr, max(0, fade))
        fr.save(f"frames/f{n:05d}.jpg", quality=92)
        n += 1
music = ROOT + "/SourceArt/ColdInferno/Audio/S_Music_Menu.wav"
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", "frames/f%05d.jpg", "-i", music,
                "-filter_complex", f"[1:a]atrim=0:{total:.2f},afade=t=in:d=1.5,afade=t=out:st={total-2.5:.2f}:d=2.5[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "160k", "-shortest", OUT], check=True)
print(OUT, n, "frames", total, "s")
