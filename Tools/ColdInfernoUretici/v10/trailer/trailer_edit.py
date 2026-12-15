"""Cold Inferno epic trailer (English). Gameplay frames from the -CIDemo recorder (Saved/Demo: f#####.jpg + scenes.txt),
cut to the music cues, with slam-in titles, flashes, shake, grade and letterbox. 1920x1080, 30 fps."""
import os, sys, json, subprocess, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H, FPS = 1920, 1080, 30
DEMO = sys.argv[1]
OUT = sys.argv[2]
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    FFMPEG = "ffmpeg"
FONT = ROOT + "/Tools/ColdInfernoUretici/v10/fonts/Anton-Regular.ttf"
cues = json.load(open("cues.json"))
TOTAL = 47.0

# --- scenes from the recorder
scenes = {}
lines = [l.split() for l in open(os.path.join(DEMO, "scenes.txt")).read().split("\n") if l.strip()]
for (a, name), (b, _) in zip(lines, lines[1:]):
    scenes[name] = (int(a), int(b))
# the recorder tags scenes S01_Arena .. S11_Taht; the edit below names them by their short place name
alias = {n.split("_", 1)[1]: n for n in scenes}
def sframe(name, k):
    a, b = scenes[alias.get(name, name)]
    i = min(b - 1, a + k)
    return os.path.join(DEMO, "f%05d.jpg" % i)

_cache = {}
def load(path):
    if path not in _cache:
        if len(_cache) > 64: _cache.clear()
        im = cv2.imread(path)
        _cache[path] = cv2.resize(im, (W, H), interpolation=cv2.INTER_LINEAR)
    return _cache[path]

# --- edit: (start, end, kind, args)
B = cues["bar"]; drop = cues["drop"]; final = cues["final"]; send = cues["section_end"]
edit = []
def clip(s, e, scene, offset, speed=1.0, punch=False):
    edit.append((s, e, "clip", dict(scene=scene, offset=offset, speed=speed, punch=punch)))
def black(s, e): edit.append((s, e, "black", {}))
black(0.0, 3.0)
clip(3.0, 6.0, "Taht", 60, 0.6)
black(6.0, 9.0)
build = ["Pazar", "Surlar", "Kilise", "Kolos"]
t = 9.0
for i, sc in enumerate(build):
    clip(t, t + B, sc, 40, 0.9, True); t += B
# fast build tail: half bars until the drop
fast = ["Sarnic", "Katedral"]
while t < drop - 0.01:
    sc = fast[int((t - 18.6) * 10) % 2]
    clip(t, min(drop, t + 0.3), sc, 60 + int(t * 7) % 40, 1.0); t += 0.3
# drop: cuts every half bar
order = ["Taht", "Arena", "Kilise", "Kripta", "Meydan", "Sarnic", "Kardinal", "Katedral", "Kolos", "Pazar",
         "Surlar", "Taht", "Kripta", "Kilise", "Katedral", "Kardinal", "Taht"]
t = drop; i = 0
while t < send - 0.01:
    d = B / 2 if i % 4 != 3 else B
    clip(t, min(send, t + d), order[i % len(order)], 45 + (i * 23) % 70, 1.0, i % 4 == 0); t += d; i += 1
black(send, final)
edit.append((final, TOTAL, "logo", {}))

# --- titles: (start, end, text, size, style)
titles = [
    (0.15, 2.9, "THE KINGDOM FELL SILENT", 120, "ice"),
    (3.2, 5.9, "THEN THE ICE AWOKE", 110, "ice"),
    (6.1, 8.9, "ONE HUNTER REMAINS", 130, "fire"),
    (9.1, 11.3, "5 BRUTAL WEAPONS", 140, "ice"),
    (11.5, 13.7, "10 FROZEN CHAPTERS", 140, "ice"),
    (13.9, 16.1, "HORDES OF THE DAMNED", 140, "fire"),
    (16.3, 18.5, "COLOSSAL BOSSES", 150, "fire"),
    (drop + 0.05, drop + 1.1, "FREEZE.", 230, "ice"),
    (drop + B * 2, drop + B * 2 + 1.0, "BURN.", 230, "fire"),
    (drop + B * 4, drop + B * 4 + 1.0, "SHATTER.", 230, "ice"),
    (drop + B * 6, drop + B * 6 + 1.0, "SURVIVE.", 230, "fire"),
    (send + 0.1, final - 0.1, "NO MERCY. NO WARMTH.", 120, "ice"),
]
hits = [0.0, 3.0, 6.0, 9.0, 11.4, 13.8, 16.2, drop, drop + B * 2, drop + B * 4, drop + B * 6, final] + \
       [drop + B * k for k in range(1, 9, 2)]

def font(size): return ImageFont.truetype(FONT, size)
_tcache = {}
def text_layer(text, size, style):
    key = (text, size, style)
    if key in _tcache: return _tcache[key]
    f = font(size); pad = 80
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    sp = int(size * 0.08)
    widths = [d0.textlength(c, font=f) for c in text]
    tw = int(sum(widths) + sp * (len(text) - 1)); th = int(size * 1.3)
    mask = Image.new("L", (tw + pad * 2, th + pad * 2)); d = ImageDraw.Draw(mask)
    x = pad
    for c, w in zip(text, widths):
        d.text((x, pad), c, font=f, fill=255); x += w + sp
    m = np.array(mask).astype(np.float32) / 255
    hh = m.shape[0]
    grad = np.linspace(0, 1, hh)[:, None]
    if style == "ice":
        top, bot, glow = np.array([255, 255, 255]), np.array([120, 200, 255]), np.array([60, 160, 255])
    else:
        top, bot, glow = np.array([255, 245, 200]), np.array([255, 120, 40]), np.array([255, 70, 20])
    col = top * (1 - grad[..., None]) + bot * grad[..., None]
    col = np.broadcast_to(col, (hh, m.shape[1], 3))
    g = cv2.GaussianBlur(m, (0, 0), size * 0.18) * 1.4
    g2 = cv2.GaussianBlur(m, (0, 0), size * 0.5) * 0.8
    alpha = np.clip(np.maximum(m, np.maximum(g, g2) * 0.75), 0, 1)
    rgb = col * m[..., None] + glow * (1 - m[..., None])
    layer = (rgb[..., ::-1].astype(np.float32), alpha.astype(np.float32))  # BGR
    _tcache[key] = layer
    return layer

def composite(frame, layer, scale, alpha_mul, dx=0, dy=0, cy=0.5):
    rgb, a = layer
    if scale != 1.0:
        rgb = cv2.resize(rgb, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
        a = cv2.resize(a, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
    h, w = a.shape
    x0 = int(W / 2 - w / 2 + dx); y0 = int(H * cy - h / 2 + dy)
    fx0, fy0 = max(0, x0), max(0, y0); fx1, fy1 = min(W, x0 + w), min(H, y0 + h)
    if fx1 <= fx0 or fy1 <= fy0: return
    sub = (slice(fy0 - y0, fy1 - y0), slice(fx0 - x0, fx1 - x0))
    aa = (a[sub] * alpha_mul)[..., None]
    region = frame[fy0:fy1, fx0:fx1]
    region[:] = region * (1 - aa) + rgb[sub] * aa

logo = cv2.resize(cv2.imread(ROOT + "/Marketing/ColdInferno_Cover_1920x1080.png"), (W, H)).astype(np.float32)
yy, xx = np.mgrid[0:H, 0:W]
vign = (1 - 0.45 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)).clip(0.35, 1)[..., None].astype(np.float32)
rng = np.random.default_rng(3)
grain = [rng.normal(0, 6, (H // 2, W // 2, 1)).astype(np.float32) for _ in range(6)]

def grade(f):
    # teal shadows / warm highlights, a little contrast
    lum = f.mean(axis=2, keepdims=True) / 255
    f = f * (1.0 + 0.12 * (lum - 0.5))
    f[..., 0] += (1 - lum[..., 0]) * 10   # blue in shadows
    f[..., 2] += lum[..., 0] * 8          # red in highlights
    return f

os.makedirs("out", exist_ok=True)
nframes = int(TOTAL * FPS)
ONLY = [int(x) for x in os.environ.get("ONLY", "").split(",") if x]
for n in (ONLY or range(nframes)):
    t = n / FPS
    seg = next((s for s in edit if s[0] <= t < s[1]), edit[-1])
    s0, s1, kind, args = seg
    lt = t - s0
    if kind == "black":
        frame = np.zeros((H, W, 3), np.float32)
    elif kind == "clip":
        k = int(args["offset"] + lt * FPS * args["speed"])
        frame = load(sframe(args["scene"], k)).astype(np.float32)
        z = 1.0 + 0.04 * lt / max(0.1, s1 - s0)
        if args["punch"]: z += 0.08 * math.exp(-lt * 6)
        if z != 1.0:
            M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z); frame = cv2.warpAffine(frame, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        frame = grade(frame)
    else:  # logo
        z = 1.15 - 0.15 * (1 - math.exp(-lt * 2.2))
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z); frame = cv2.warpAffine(logo, M, (W, H))
        frame *= min(1.0, lt * 3)
        if lt > 1.2:
            layer = text_layer("COMING SOON", 70, "fire")
            composite(frame, layer, 1.0, min(1.0, (lt - 1.2) * 2), cy=0.14)
    # hit: shake + flash + chromatic split
    near = [t - h for h in hits if 0 <= t - h < 0.5]
    if near:
        e = math.exp(-near[0] * 9)
        sx, sy = rng.uniform(-1, 1) * 24 * e, rng.uniform(-1, 1) * 16 * e
        M = np.float32([[1, 0, sx], [0, 1, sy]]); frame = cv2.warpAffine(frame, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        sh = int(10 * e)
        if sh:
            frame[..., 2] = np.roll(frame[..., 2], sh, axis=1); frame[..., 0] = np.roll(frame[..., 0], -sh, axis=1)
        frame += 255 * max(0.0, 0.9 - near[0] * 6) * (1 if kind != "black" or near[0] < 0.1 else 0.4)
    # titles
    for (a, b, txt, size, style) in titles:
        if a <= t < b:
            u = t - a; v = b - t
            sc = 1.0 + 0.9 * math.exp(-u * 14) + 0.03 * u
            al = min(1.0, u * 10) * min(1.0, v * 5)
            layer = text_layer(txt, size, style)
            if kind == "clip":  # darken behind text
                frame *= 1 - 0.35 * al
            composite(frame, layer, sc, al)
    frame = frame * vign
    g = cv2.resize(grain[n % 6], (W, H))[..., None] if False else cv2.resize(grain[n % 6], (W, H)).reshape(H, W, 1)
    frame += g
    # letterbox
    bar = 70
    frame[:bar] = 0; frame[H - bar:] = 0
    cv2.imwrite("out/t%05d.jpg" % n, np.clip(frame, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
    if n % 150 == 0: print(n, "/", nframes, flush=True)
if ONLY: sys.exit(0)
subprocess.run([FFMPEG, "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", "out/t%05d.jpg", "-i", "trailer_music.wav",
                "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "27", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-shortest", OUT], check=True)
print("done", OUT)
