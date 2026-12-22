"""Cold Inferno epic trailer (English). Gameplay frames from the -CIDemo recorder (Saved/Demo: f#####.jpg + scenes.txt),
cut to the sections of trailer_music.py (cues.json), with slam-in titles, grade and letterbox. 1920x1080, 30 fps.

Editing rules:
  * every stretch of footage is used once: each scene has a cursor that only moves forward
  * the build is a match-cut montage: every scene's "_M" shot is the same move with the same weapon, so the cuts
    jump from map to map on the same frame of that move and the walk carries on across them
  * the drop is grouped by weapon (shotgun, machine gun, plasma, cryo), so neighbouring cuts share the gun in hand
  * slow motion blends neighbouring frames, so it glides instead of stuttering

Steam cut: set LOGO=<end card png>; it also drops "COMING SOON".

    python trailer_edit.py <Saved/Demo> <out.mp4>      (run in this folder, after trailer_music.py)
"""
import math
import os
import subprocess
import sys
import json

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
DEMO = sys.argv[1]
OUT = sys.argv[2]
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
FONT = ROOT + "/Tools/ColdInfernoUretici/v10/fonts/Anton-Regular.ttf"
try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    FFMPEG = "ffmpeg"
cues = json.load(open("cues.json"))
B, beat = cues["bar"], cues["beat"]
build, drop, climax, gap, final, TOTAL = cues["build"], cues["drop"], cues["climax"], cues["gap"], cues["final"], cues["total"]

# --- scenes from the recorder: "S01_Arena_M" (match-cut shot) and "S01_Arena" (fight)
scenes = {}
lines = [l.split() for l in open(os.path.join(DEMO, "scenes.txt")).read().split("\n") if l.strip()]
for (a, name), (b, _) in zip(lines, lines[1:]):
    scenes[name.split("_", 1)[1]] = (int(a), int(b))
cursor = {k: 0 for k in scenes}

_cache = {}
def load(i):
    if i not in _cache:
        if len(_cache) > 16:
            _cache.clear()
        im = cv2.imread(os.path.join(DEMO, "f%05d.jpg" % i))
        _cache[i] = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    return _cache[i]

def scene_frame(name, k):
    """Frame k (may be fractional: blended) of a scene."""
    a, b = scenes[name]
    k = min(max(0.0, k), b - a - 1.001)
    i = int(k)
    f = k - i
    if f < 0.05:
        return load(a + i).copy()
    return load(a + i) * (1 - f) + load(a + i + 1) * f

# --- edit list: (start, end, kind, args)
edit = []
def black(s, e):
    edit.append((s, e, "black", {}))
def clip(s, e, name, speed=1.0, offset=None, ramp=False, punch=False):
    """A cut of scene name from s to e. Without offset it takes the scene's next unused footage."""
    if offset is None:
        offset = cursor[name]
    frames = (e - s) * FPS * speed + (FPS * 0.25 if ramp else 0)
    cursor[name] = max(cursor[name], int(offset + frames) + 2)
    a, b = scenes[name]
    if offset + frames > b - a:
        print("warning: %s runs out (%d > %d frames)" % (name, offset + frames, b - a))
    edit.append((s, e, "clip", dict(scene=name, speed=speed, offset=offset, ramp=ramp, punch=punch)))

# intro: two slow establishing shots out of black
black(0.0, B)
clip(B, B * 2, "Taht", 0.45, offset=20)
black(B * 2, B * 3)
clip(B * 3, build, "Katedral", 0.5, offset=30)

# build: the match-cut montage. Pass 1 at half speed, one map per half bar; pass 2 faster, one map per beat,
# landing on the shot. The offsets carry the walk on from cut to cut.
match = [m[:-2] for m in sorted(scenes, key=lambda n: scenes[n][0]) if m.endswith("_M")]
# Meydan's match shot faces a wall, and Kolos is filmed in the same spot: both stay out of the montage
maps = [m for m in match if m not in ("Meydan", "Kolos")]
pass1, pass2 = maps[:4], maps[4:]
t = build
for i, name in enumerate(pass1):
    clip(t, t + B / 2, name + "_M", 0.5, offset=i * B / 2 * FPS * 0.5)
    t += B / 2
shot = int(1.7 * FPS)   # MatchShot in CIDemo.cpp
offs = np.linspace(0, shot, len(pass2)).astype(int)
last = len(pass2) - 1
for i, name in enumerate(pass2):
    end = t + beat if i < last else drop - beat * 2
    clip(t, end, name + "_M", 0.7 if i < last else 0.4, offset=int(offs[i]))
    t = end
# flicker into the breath before the drop
flick = ["Kolos", "Sarnic", "Kripta", "Kardinal"]
for i, name in enumerate(flick):
    clip(t, t + beat * 0.25, name, 1.0)
    t += beat * 0.25
black(t, drop)

# drop: grouped by weapon, half bars and beats, a speed ramp on every downbeat
groups = [["Arena", "Surlar"], ["Pazar", "Meydan", "Katedral"], ["Kilise", "Sarnic", "Kolos", "Kardinal"], ["Kripta", "Taht"]]
order = [n for g in groups for n in g]
lens = [B / 2, B / 2, beat, beat, B / 2, B]
t, i = drop, 0
while t < climax - 0.01:
    d = min(lens[i % len(lens)], climax - t)
    down = abs(((t - drop) / B) - round((t - drop) / B)) < 1e-6
    clip(t, t + d, order[i % len(order)], 1.0, ramp=down, punch=down)
    t += d
    i += 1

# climax: slow motion, the two bosses
clip(climax, climax + B, "Kolos", 0.4)
clip(climax + B, gap, "Taht", 0.35)
black(gap, final)
edit.append((final, TOTAL, "logo", {}))

# --- titles: (start, end, text, size, style)
titles = [
    (0.3, B - 0.1, "THE KINGDOM FELL SILENT", 120, "ice"),
    (B * 2 + 0.1, B * 3 - 0.1, "THEN THE ICE AWOKE", 120, "ice"),
    (B * 3 + 0.9, build - 0.1, "ONE HUNTER REMAINS", 130, "fire"),
    (build + 0.15, build + 1.5, "10 FROZEN CHAPTERS", 120, "ice"),
    (build + B * 2 + 0.05, build + B * 2 + 1.3, "5 BRUTAL WEAPONS", 120, "fire"),
    (drop + 0.03, drop + 1.0, "FREEZE.", 230, "ice"),
    (drop + B * 2, drop + B * 2 + 1.0, "SHATTER.", 230, "ice"),
    (drop + B * 4, drop + B * 4 + 1.0, "BURN.", 230, "fire"),
    (drop + B * 6, drop + B * 6 + 1.0, "SURVIVE.", 230, "fire"),
    (climax + B + 0.3, gap - 0.1, "NO MERCY. NO WARMTH.", 120, "ice"),
]
# flash and shake only on the big moments, not on every cut
hits = [0.0, B * 2, drop, drop + B * 2, drop + B * 4, drop + B * 6, climax, final]

_tcache = {}
def text_layer(text, size, style):
    key = (text, size, style)
    if key in _tcache:
        return _tcache[key]
    f = ImageFont.truetype(FONT, size)
    pad = 80
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    sp = int(size * 0.08)
    widths = [d0.textlength(c, font=f) for c in text]
    tw = int(sum(widths) + sp * (len(text) - 1))
    th = int(size * 1.3)
    mask = Image.new("L", (tw + pad * 2, th + pad * 2))
    d = ImageDraw.Draw(mask)
    x = pad
    for c, w in zip(text, widths):
        d.text((x, pad), c, font=f, fill=255)
        x += w + sp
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
    x0 = int(W / 2 - w / 2 + dx)
    y0 = int(H * cy - h / 2 + dy)
    fx0, fy0 = max(0, x0), max(0, y0)
    fx1, fy1 = min(W, x0 + w), min(H, y0 + h)
    if fx1 <= fx0 or fy1 <= fy0:
        return
    sub = (slice(fy0 - y0, fy1 - y0), slice(fx0 - x0, fx1 - x0))
    aa = (a[sub] * alpha_mul)[..., None]
    region = frame[fy0:fy1, fx0:fx1]
    region[:] = region * (1 - aa) + rgb[sub] * aa

logo = cv2.resize(cv2.imread(os.environ.get("LOGO", ROOT + "/Marketing/ColdInferno_Cover_1920x1080.png")), (W, H)).astype(np.float32)
yy, xx = np.mgrid[0:H, 0:W]
vign = (1 - 0.45 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)).clip(0.35, 1)[..., None].astype(np.float32)
rng = np.random.default_rng(3)
grain = [cv2.resize(rng.normal(0, 4, (H // 2, W // 2)).astype(np.float32), (W, H)).reshape(H, W, 1) for _ in range(6)]

def grade(f, cold=1.0):
    """Teal shadows, a little contrast; cold > 1 pushes the slow-motion shots bluer."""
    f = 255 * (f / 255) ** 0.82   # the maps are dark: lift the mids
    lum = f.mean(axis=2, keepdims=True) / 255
    f = f * (1.0 + 0.14 * (lum - 0.5))
    f[..., 0] += (1 - lum[..., 0]) * 10 * cold
    f[..., 2] += lum[..., 0] * 6
    return f

def footage_pos(args, lt):
    """Frame position inside the scene lt seconds into the cut; a ramp starts at 0.3x and reaches speed by 0.4 s."""
    if not args["ramp"]:
        return args["offset"] + lt * FPS * args["speed"]
    r = 0.4
    if lt < r:   # integral of a speed going linearly from 0.3 to 1.0 (times the cut's speed)
        return args["offset"] + FPS * args["speed"] * (0.3 * lt + 0.7 * lt * lt / (2 * r))
    return args["offset"] + FPS * args["speed"] * (0.3 * r + 0.7 * r / 2 + (lt - r))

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
        frame = scene_frame(args["scene"], footage_pos(args, lt))
        z = 1.0 + 0.035 * lt / max(0.1, s1 - s0)   # slow push-in on every shot
        if args["punch"]:
            z += 0.07 * math.exp(-lt * 6)
        if z != 1.0:
            M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
            frame = cv2.warpAffine(frame, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        frame = grade(frame, 1.8 if args["speed"] < 0.6 else 1.0)
        # out of black: the intro shots fade in
        if s0 < build and lt < 0.6:
            frame *= lt / 0.6
    else:  # logo
        z = 1.12 - 0.12 * (1 - math.exp(-lt * 1.8))
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
        frame = cv2.warpAffine(logo, M, (W, H))
        frame *= min(1.0, lt * 3)
        if lt > 1.4 and "LOGO" not in os.environ:   # the Steam cut (own end card) must stay true after release
            composite(frame, text_layer("COMING SOON", 70, "fire"), 1.0, min(1.0, (lt - 1.4) * 2), cy=0.14)
    near = [t - h for h in hits if 0 <= t - h < 0.5]
    if near:
        e = math.exp(-near[0] * 9)
        sx, sy = rng.uniform(-1, 1) * 20 * e, rng.uniform(-1, 1) * 14 * e
        M = np.float32([[1, 0, sx], [0, 1, sy]])
        frame = cv2.warpAffine(frame, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        sh = int(9 * e)
        if sh:
            frame[..., 2] = np.roll(frame[..., 2], sh, axis=1)
            frame[..., 0] = np.roll(frame[..., 0], -sh, axis=1)
        frame += 255 * max(0.0, 0.8 - near[0] * 6) * (1 if kind != "black" else 0.3)
    for (a, b, txt, size, style) in titles:
        if a <= t < b:
            u, v = t - a, b - t
            sc = 1.0 + 0.9 * math.exp(-u * 14) + 0.03 * u
            al = min(1.0, u * 10) * min(1.0, v * 5)
            if kind == "clip":   # darken behind the text
                frame *= 1 - 0.35 * al
            composite(frame, text_layer(txt, size, style), sc, al)
    frame = frame * vign + grain[n % 6]
    bar_h = 70   # letterbox
    frame[:bar_h] = 0
    frame[H - bar_h:] = 0
    cv2.imwrite("out/t%05d.jpg" % n, np.clip(frame, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
    if n % 150 == 0:
        print(n, "/", nframes, flush=True)
if ONLY:
    sys.exit(0)
subprocess.run([FFMPEG, "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", "out/t%05d.jpg", "-i", "trailer_music.wav",
                "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "27", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT], check=True)
print("done", OUT)
