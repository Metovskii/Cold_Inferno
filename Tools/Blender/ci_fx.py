"""Cold Inferno - effect sprites painted with numpy (run with the system Python; needs numpy and Pillow).

    python Tools/Blender/ci_fx.py [EnemyBurst IceBurst ...]     -> SourceArt/ColdInferno/Art/FX/T_<Name>_<n>.png

The sprite material is masked (no half transparency), so everything dissolves through noise holes instead of fading.
Frame counts and what fills the frame match v0.10; only the resolution and the painting changed.
"""
import math
import os
import sys

import numpy as np
from PIL import Image

ART = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "SourceArt", "ColdInferno", "Art", "FX"))


def hexs(*cols):
    return np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in cols], float)


FIRE = hexs("#2a0c10", "#5e1512", "#a42a12", "#e2561a", "#ff9a2c", "#ffd45c", "#fff6c8")
ICE = hexs("#12305e", "#1f5c9c", "#3a94d4", "#74ccf4", "#b4ecff", "#e6fbff", "#ffffff")
PLASMA = hexs("#0c1c5e", "#153ca8", "#1c74e4", "#22b4f4", "#6ce8ff", "#c4faff", "#ffffff")
SHADOW = hexs("#12061e", "#260c40", "#44186c", "#6c2ca4", "#9a54e0", "#c896ff", "#f0dcff")
GREEN = hexs("#0a2a10", "#14581c", "#239a2c", "#4cd83c", "#94ff5c", "#d8ffa0", "#ffffe8")
DUST = hexs("#2e3038", "#454852", "#5e626e", "#7c808c", "#9ca0aa", "#bcc0c8", "#dcdfe4")
SPARK = hexs("#4a3a30", "#8a6a48", "#c89858", "#f0c878", "#ffe8a8", "#fff8dc", "#ffffff")
ICHOR = hexs("#200410", "#4a0820", "#860f2c", "#c01c34", "#e84848", "#ff9080", "#ffd8c8")


def grid(n):
    a = (np.arange(n) + 0.5) / n * 2 - 1
    x, y = np.meshgrid(a, -a)
    return x, y


def fbm(n, cells, seed, octaves=4, shift=(0.0, 0.0)):
    """Smooth value noise in 0..1."""
    rng = np.random.default_rng(seed)
    out, amp, tot = np.zeros((n, n)), 1.0, 0.0
    for o in range(octaves):
        c = cells * 2 ** o
        g = rng.random((c + 3, c + 3))
        u = np.arange(n) / n * c
        ux, uy = (u + shift[0] * c) % (c + 1), (u + shift[1] * c) % (c + 1)
        ix, iy = ux.astype(int), uy.astype(int)
        fx, fy = ux - ix, uy - iy
        fx, fy = fx * fx * (3 - 2 * fx), (fy * fy * (3 - 2 * fy))[:, None]
        a, b = g[np.ix_(iy, ix)], g[np.ix_(iy, ix + 1)]
        d, e = g[np.ix_(iy + 1, ix)], g[np.ix_(iy + 1, ix + 1)]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (d * (1 - fx) + e * fx) * fy)
        tot += amp
        amp *= 0.55
    return out / tot


def paint(heat, mask, ramp, bands=12):
    """heat 0..1 -> banded ramp colour, RGBA."""
    t = np.clip(np.floor(np.clip(heat, 0, 0.999) * bands) / (bands - 1), 0, 1) * (len(ramp) - 1)
    i = np.minimum(t.astype(int), len(ramp) - 2)
    f = (t - i)[..., None]
    c = ramp[i] * (1 - f) + ramp[i + 1] * f
    return np.dstack([c, np.where(mask, 255.0, 0.0)])


def over(base, top):
    m = top[..., 3:] > 0
    return np.where(m, top, base)


def blank(n):
    return np.zeros((n, n, 4))


def streaks(img, n, count, r0, r1, width, ramp, seed, hot=0.9, spread=math.tau, a0=0.0, taper=True):
    """Sparks: thin wedges flying outward from r0 to r1."""
    rng = np.random.default_rng(seed)
    x, y = grid(n)
    for _ in range(count):
        a = a0 + rng.uniform(-0.5, 0.5) * spread
        k = rng.uniform(0.6, 1.0)
        lo, hi = r0 * k, r1 * k
        u = x * math.cos(a) + y * math.sin(a)
        v = np.abs(-x * math.sin(a) + y * math.cos(a))
        t = (u - lo) / max(hi - lo, 1e-6)
        w = width * rng.uniform(0.6, 1.2) * (np.sin(np.clip(t, 0, 1) * math.pi) ** 0.6 if taper else 1)
        img = over(img, paint(np.clip(hot - v / max(width, 1e-6) * 0.35 - (1 - t) * 0.25, 0, 1), (t > 0) & (t < 1) & (v < np.maximum(w, 0.7 / n * (t > 0.1))), ramp))
    return img


def shard(img, n, cx, cy, ln, wd, a, ramp, tone=0.0):
    """A faceted crystal: a kite with a lit and a dark side and a bright ridge."""
    x, y = grid(n)
    u = (x - cx) * math.cos(a) + (y - cy) * math.sin(a)
    v = -(x - cx) * math.sin(a) + (y - cy) * math.cos(a)
    t = u / ln
    w = wd * np.where(t > 0.25, (1 - t) / 0.75, (t + 0.45) / 0.7)
    lit = 1 if math.cos(a - 2.2) * 1 > 0 else -1
    heat = np.where(v * lit > 0, 0.74, 0.36) + tone + 0.14 * t
    heat = np.where(np.abs(v) < wd * 0.13, 0.97, heat)
    heat = np.where(np.abs(v) > w - 1.8 / n, 0.12, heat)
    return over(img, paint(heat, (np.abs(v) < w) & (t < 1) & (t > -0.45), ramp))


def cloud(n, radius, seed, ramp, core=1.0, holes=0.0, rough=0.55, cells=4, shift=(0, 0), swirl=0.0, dark=0.0):
    """A billowing ball: lit puffs, hot core, noise holes that grow as it burns out."""
    x, y = grid(n)
    r = np.hypot(x, y)
    if swirl:
        a = swirl * (1 - r)
        x, y = x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a)
    big, fine = fbm(n, cells, seed, 4, shift), fbm(n, cells * 3, seed + 7, 3, shift)
    if swirl:
        ix = np.clip(((x + 1) / 2 * n).astype(int), 0, n - 1)
        iy = np.clip(((1 - y) / 2 * n).astype(int), 0, n - 1)
        big, fine = big[iy, ix], fine[iy, ix]
    edge = radius * (1 - rough * 0.5 + rough * (big - 0.5) * 2.4)
    d = 1 - r / np.maximum(edge, 1e-3)
    gy, gx = np.gradient(big)
    light = np.clip((gx * -0.6 + gy * 0.8) * n * 0.16, -0.25, 0.25)
    heat = np.clip(d * 1.05, 0, 1) ** 0.8 * core + (fine - 0.5) * 0.55 + light + 0.16 - dark
    mask = (d > 0) & (fine * 0.55 + big * 0.45 > holes)
    return paint(np.clip(heat, 0.02, 1), mask, ramp)


def ring(n, r, w, ramp, seed, hot=0.9, rough=0.25, holes=0.0):
    x, y = grid(n)
    q, ns = np.hypot(x, y), fbm(n, 6, seed, 3)
    v = np.abs(q - r - (ns - 0.5) * rough) / w
    return paint(np.clip(hot - v * 0.5, 0, 1), (v < 1) & (ns > holes), ramp)


def bolt(img, n, a, r0, r1, ramp, seed, w=0.012):
    """A jagged lightning arm."""
    rng = np.random.default_rng(seed)
    x, y = grid(n)
    pts = [(r0 * math.cos(a), r0 * math.sin(a))]
    for i in range(1, 7):
        q = r0 + (r1 - r0) * i / 6
        b = a + rng.uniform(-0.28, 0.28)
        pts.append((q * math.cos(b), q * math.sin(b)))
    d = np.full((n, n), 9.0)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        ex, ey = bx - ax, by - ay
        t = np.clip(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - ex * t, y - ay - ey * t))
    img = over(img, paint(np.full((n, n), 0.5), d < w * 2.4, ramp))
    return over(img, paint(np.full((n, n), 0.97), d < w, ramp))


# ------------------------------------------------------------------ bursts
def enemy_burst(i, n=160):
    r = (0.42, 0.68, 0.86, 0.94, 0.97, 0.98)[i]
    im = blank(n)
    if i < 4:
        im = streaks(im, n, 16, r * 0.5, min(1, r * 1.25), 0.03, FIRE, 5 + i, hot=0.95)
    if i:                                       # smoke first, fire over it
        im = over(im, cloud(n, r, 31, FIRE[:4] * 0.72, core=0.45, holes=(0, 0.2, 0.34, 0.46, 0.53, 0.6)[i], shift=(0, i * 0.03)))
    if i < 5:
        im = over(im, cloud(n, r * (1, 0.88, 0.8, 0.66, 0.45)[i], 12, FIRE, core=(1.5, 1.35, 1.15, 0.85, 0.6)[i], holes=(0, 0, 0.3, 0.44, 0.53)[i], shift=(0, i * 0.04)))
    return streaks(im, n, (0, 6, 14, 18, 14, 8)[i], r * 0.72, r * 0.9, 0.016, FIRE, 40, hot=1.0)


def ice_burst(i, n=160):
    r = (0.4, 0.62, 0.8, 0.9, 0.96, 1.0)[i]
    im = blank(n)
    if i < 5:
        im = over(im, cloud(n, r * (0.9, 0.95, 0.92, 0.86, 0.8)[i], 51, ICE, core=(1.6, 1.1, 0.8, 0.6, 0.5)[i], holes=(0, 0.25, 0.42, 0.51, 0.58)[i], shift=(0, i * 0.02)))
    if 0 < i < 5:
        im = over(im, ring(n, r * 0.86, 0.045 - 0.006 * i, ICE, 60 + i, holes=0.2 + 0.09 * i))
    rng = np.random.default_rng(8)
    for k in range(15):
        a = k * math.tau / 15 + rng.uniform(-0.15, 0.15)
        q = r * rng.uniform(0.45, 0.78)
        s = rng.uniform(0.7, 1.25) * (0.9, 1.15, 1.1, 0.9, 0.65, 0.4)[i]
        im = shard(im, n, q * math.cos(a), q * math.sin(a) - 0.05 * max(0, i - 2) ** 1.5 * 0.4, 0.21 * s, 0.05 * s, a + rng.uniform(-0.2, 0.2) * i, ICE)
    if i < 2:
        im = streaks(im, n, 10, 0.05, r * 1.1, 0.035, ICE, 9, hot=1.0)
    return streaks(im, n, (0, 8, 16, 18, 14, 10)[i], r * 0.8, r * 0.93, 0.013, ICE, 70 + i, hot=1.0)


def plasma_burst(i, n=160):
    r = (0.42, 0.66, 0.84, 0.93, 0.97, 0.98)[i]
    im = blank(n)
    if i < 5:
        im = over(im, cloud(n, r, 81, PLASMA, core=(1.4, 1.0, 0.75, 0.55, 0.4)[i], holes=(0, 0.18, 0.37, 0.48, 0.56)[i], swirl=1.2 + 0.7 * i))
    im = over(im, ring(n, r * 0.92, (0.06, 0.055, 0.045, 0.035, 0.025, 0.014)[i], PLASMA, 90, holes=(0, 0, 0.2, 0.34, 0.46, 0.55)[i], rough=0.12))
    if i < 5:
        for k in range((5, 8, 8, 6, 4)[i]):
            im = bolt(im, n, k * math.tau / (5, 8, 8, 6, 4)[i] + i * 0.5, r * (0.1, 0.2, 0.3, 0.45, 0.55)[i], r, PLASMA, 100 + i * 10 + k, 0.013 - 0.0015 * i)
    if i < 4:
        im = over(im, cloud(n, r * (0.62, 0.5, 0.38, 0.22)[i], 83, PLASMA, core=2.0, rough=0.3))
    return streaks(im, n, (0, 6, 12, 14, 12, 10)[i], r * 0.8, r * 0.95, 0.014, PLASMA, 110 + i, hot=1.0)


def shadow_burst(i, n=160):
    r = (0.48, 0.74, 0.9, 0.96, 0.98)[i]
    im = cloud(n, r, 121, SHADOW, core=(0.9, 0.62, 0.45, 0.32, 0.25)[i], holes=(0, 0.28, 0.42, 0.51, 0.585)[i], swirl=2.0 + 0.8 * i, cells=5)
    for k in range(9):                          # curling tendrils
        a = k * math.tau / 9 + i * 0.35
        x, y = grid(n)
        q, th = np.hypot(x, y), np.arctan2(y, x)
        d = np.angle(np.exp(1j * (th - a - 1.6 * q))) * q
        w = 0.05 * np.clip(1 - q / r, 0, 1) + 0.004
        im = over(im, paint(np.clip(0.75 - np.abs(d) / w * 0.4 - 0.06 * i, 0, 1), (np.abs(d) < w * (1 - 0.17 * i)) & (q < r) & (q > r * 0.18 * i), SHADOW))
    if i < 2:
        im = over(im, cloud(n, r * 0.4, 124, SHADOW, core=1.7, rough=0.4))
    return streaks(im, n, (4, 10, 14, 12, 8)[i], r * 0.8, r * 0.94, 0.014, SHADOW, 130 + i, hot=0.95)


def dust(i, n=128):
    r = (0.42, 0.68, 0.86, 0.94, 0.98)[i]
    im = cloud(n, r, 141, DUST, core=0.55, holes=(0, 0.26, 0.41, 0.5, 0.57)[i], cells=5, shift=(0, 0.04 * i), dark=-0.12)
    rng = np.random.default_rng(6)
    for k in range(12):
        a = rng.uniform(0, math.tau)
        q = r * rng.uniform(0.5, 0.92)
        im = shard(im, n, q * math.cos(a), q * math.sin(a) - 0.03 * i * i * 0.4, 0.07 * rng.uniform(0.6, 1.3), 0.035, a * 3 + i, DUST, -0.1)
    return im


# ------------------------------------------------------------------ balls and solids
def ball(i, ramp, n, seed, r=0.6, arcs=0, tail=False, flames=True):
    x, y = grid(n)
    q, th = np.hypot(x, y), np.arctan2(y, x)
    phase = i * math.tau / 4
    im = blank(n)
    lick = 0.5 + 0.5 * np.sin(th * 7 + phase + 3.5 * q) * np.cos(th * 3 - phase)
    if flames:
        edge = r * (1.12 + 0.42 * lick)
        im = over(im, paint(np.clip(0.62 - (q / edge) * 0.42, 0, 1), q < edge, ramp))
    ns = fbm(n, 4, seed, 3, (0.25 * i, 0.12 * i))
    rr = r * (1 + 0.05 * math.sin(phase))
    z = np.sqrt(np.clip(1 - (q / rr) ** 2, 0, 1))
    im = over(im, paint(np.clip(0.3 + 0.48 * z + (ns - 0.5) * 0.95, 0, 0.93), q < rr, ramp))
    im = over(im, paint(np.full((n, n), 1.0), np.hypot(x + r * 0.22, y - r * 0.24) < r * (0.24 + 0.03 * (i % 2)), ramp))
    for k in range(arcs):
        im = bolt(im, n, k * math.tau / arcs + phase * 0.7, r * 0.55, 0.96, ramp, seed + i * 9 + k, 0.022)
    return im


def dark_orb(i, n=96):
    x, y = grid(n)
    q, th = np.hypot(x, y), np.arctan2(y, x)
    im = ball(i, SHADOW, n, 151, r=0.56)
    sw = np.sin(th * 3 + q * 12 - i * math.tau / 4)
    im = over(im, paint(np.clip(0.55 + 0.4 * sw, 0, 1) * np.clip(q / 0.5, 0.05, 1), q < 0.5, SHADOW))
    im = over(im, paint(np.full((n, n), 0.0), q < 0.2, SHADOW))
    im = over(im, paint(np.full((n, n), 1.0), (np.abs(q - 0.21) < 0.03), SHADOW))
    for k in range(5):
        a = k * math.tau / 5 + i * math.tau / 20
        im = shard(im, n, 0.86 * math.cos(a), 0.86 * math.sin(a), 0.11, 0.045, a + 1.57, SHADOW, 0.1)
    return im


def rock(i, n, ramp, seed, r=0.86, ice=False, cy=0.0, cx=0.0):
    """Faceted boulder: Voronoi facets with their own light, cracks, dark rim; turns a quarter over the four frames."""
    rng = np.random.default_rng(seed)
    x, y = grid(n)
    a = -i * math.tau / 16
    X, Y = (x - cx) / r, (y - cy) / r
    u, v = X * math.cos(a) - Y * math.sin(a), X * math.sin(a) + Y * math.cos(a)
    P = rng.uniform(-1, 1, (26, 2))
    D = np.stack([np.hypot(u - p[0], v - p[1]) for p in P])
    o = np.sort(D, 0)
    k = D.argmin(0)
    edge = 0.9 + 0.1 * np.cos(np.arctan2(v, u) * 5 + 1) * np.cos(np.arctan2(v, u) * 3)
    q = np.hypot(X, Y) / edge
    lx = P[:, 0] * math.cos(-a) - P[:, 1] * math.sin(-a)
    ly = P[:, 0] * math.sin(-a) + P[:, 1] * math.cos(-a)
    tone = (0.5 - 0.3 * lx + 0.32 * ly + rng.uniform(-0.1, 0.1, 26))[k]
    ns = fbm(n, 8, seed + 1, 3)
    heat = tone + (ns - 0.5) * 0.3 - np.clip(q - 0.7, 0, 1) * 0.5
    seam = o[1] - o[0] < 0.035
    heat = np.where(seam, heat + 0.22 if not ice else 0.98, heat)
    heat = np.where(q > 1 - 3.0 / n / r, 0.0, heat)
    return paint(np.clip(heat, 0, 1), q < 1, ramp)


ROCK = hexs("#10141e", "#2a3142", "#454f66", "#66738e", "#8c9cb8", "#bccce2", "#f0f8ff")


def boulder(i, n=128):
    im = rock(i, n, ROCK, 161, 0.92)
    x, y = grid(n)
    rng = np.random.default_rng(3)
    for k in range(5):                          # glowing cold cracks
        a = k * 1.25 + 0.4 - i * math.tau / 16
        crack = bolt(blank(n), n, a, 0.12, rng.uniform(0.55, 0.8), ICE, 170 + k, 0.012)
        im = over(im, crack)
    return im


def meteor(i, n=160):
    """Falls to the lower right: burning ice with a long ragged tail to the upper left."""
    x, y = grid(n)
    a = math.radians(135)
    u, v = (x - 0.28) * math.cos(a) + (y + 0.28) * math.sin(a), -(x - 0.28) * math.sin(a) + (y + 0.28) * math.cos(a)
    ns = fbm(n, 5, 181, 4, (0.13 * i, 0.13 * i))
    im = blank(n)
    for k, (w, ln, hot) in enumerate(((0.52, 1.6, 0.5), (0.4, 1.3, 0.75), (0.26, 1.0, 1.05))):
        t = np.clip(u / ln, 0, 1)
        wid = w * (1 - t) ** 0.7 * (0.72 + 0.7 * (ns - 0.3))
        im = over(im, paint(np.clip(hot - t * 0.45 + (ns - 0.5) * 0.5 - np.abs(v) / np.maximum(wid, 1e-3) * 0.2, 0, 1), (np.abs(v) < wid) & (u > -0.1) & (ns > 0.18 + 0.36 * t), ICE))
    q = np.hypot(x - 0.28, y + 0.28)
    im = over(im, paint(np.clip(0.95 - (q - 0.4) * 2.2, 0, 1), q < 0.5 + 0.1 * (ns - 0.5) * 2, ICE))
    return over(im, rock(i, n, ICE, 185, 0.44, True, -0.28, 0.28))


def ice_spear(i, n=96):
    a = -i * math.tau / 8 * 0.5
    im = blank(n)
    im = shard(im, n, -0.3 * math.cos(a), -0.3 * math.sin(a), 0.6, 0.13, a + 0.22, ICE, -0.1)
    im = shard(im, n, -0.3 * math.cos(a), -0.3 * math.sin(a), 0.6, 0.13, a - 0.22, ICE, -0.1)
    im = shard(im, n, -0.4 * math.cos(a), -0.4 * math.sin(a), 1.36, 0.24, a, ICE)
    return streaks(im, n, 7, 0.55, 0.95, 0.03, ICE, 190 + i, hot=1.0, spread=2.4, a0=a + math.pi)


def impact(i, n=64):
    r = (0.6, 0.85, 0.96)[i]
    im = cloud(n, r * 0.8, 201, DUST, core=0.6, holes=(0.2, 0.42, 0.54)[i], cells=4, dark=-0.1)
    im = streaks(im, n, (9, 12, 9)[i], r * (0.05, 0.35, 0.65)[i], r, 0.05, SPARK, 210, hot=1.0)
    return over(im, cloud(n, 0.34, 203, SPARK, core=2.0, rough=0.4)) if i == 0 else im


def ichor(i, n=64):
    """Blood spray: droplets with tails, a wet highlight, then a fine mist."""
    r = (0.6, 0.86, 0.97)[i]
    im = cloud(n, r * (0.75, 0.7, 0.62)[i], 221, ICHOR, core=0.75, holes=(0.12, 0.43, 0.56)[i], cells=5)
    im = streaks(im, n, (9, 13, 10)[i], r * (0.2, 0.4, 0.62)[i], r, 0.075, ICHOR, 222, hot=0.62)
    x, y = grid(n)
    rng = np.random.default_rng(4)
    for k in range(11):
        a, q, s = rng.uniform(0, math.tau), r * rng.uniform(0.6, 0.92), rng.uniform(0.045, 0.095) * (1, 1, 0.75)[i]
        cx, cy = q * math.cos(a), q * math.sin(a) - 0.06 * i
        d = np.hypot(x - cx, y - cy)
        im = over(im, paint(np.clip(0.55 - d / s * 0.3 + 0.5 * (np.hypot(x - cx + s * 0.35, y - cy - s * 0.35) < s * 0.32), 0, 1), d < s, ICHOR))
    return im


ALL = {"EnemyBurst": (enemy_burst, 6), "IceBurst": (ice_burst, 6), "PlasmaBurst": (plasma_burst, 6), "ShadowBurst": (shadow_burst, 5), "Dust": (dust, 5),
       "Meteor": (meteor, 4), "Boulder": (boulder, 4), "DarkOrb": (dark_orb, 4), "IceSpear": (ice_spear, 4), "Impact": (impact, 3), "Ichor": (ichor, 3),
       "EnemyFire": (lambda i: ball(i, GREEN, 72, 231, r=0.58), 4), "PlasmaBall": (lambda i: ball(i, PLASMA, 72, 241, r=0.6, arcs=5), 4)}


def main(only=None):
    for name, (fn, count) in ALL.items():
        if only and name not in only:
            continue
        for i in range(count):
            a = np.clip(fn(i), 0, 255).astype(np.uint8)
            a[a[..., 3] == 0] = 0
            Image.fromarray(a, "RGBA").save(os.path.join(ART, f"T_{name}_{i}.png"))
        print(f"{name}: {count} kare")


if __name__ == "__main__":
    main(sys.argv[1:] or None)
