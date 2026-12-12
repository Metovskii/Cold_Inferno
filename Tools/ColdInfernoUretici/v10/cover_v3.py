"""Cold Inferno cover v3: faceted low-poly Frost King emblem (crowned ice mask with glowing eyes and a cloak),
backlit burst, shards flying out, fog, frost-cracked title. Light map -> black / deep navy / white palette."""
import math, os, sys
import numpy as np, cv2, cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont
FONT_PATH = "/home/claude/ci_push/Tools/ColdInfernoUretici/v10/fonts/Anton-Regular.ttf"
OUT = sys.argv[1] if len(sys.argv) > 1 else "out3"
os.makedirs(OUT, exist_ok=True)

def blur(x, r): return cv2.GaussianBlur(x, (0, 0), max(0.1, r))
def radial(w, h, cx, cy, r, p=2.0):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return np.clip(1 - np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r, 0, 1) ** p
def palette_map(L):
    stops = [(0.0, (1, 3, 8)), (0.15, (5, 11, 26)), (0.32, (12, 28, 60)), (0.5, (30, 62, 112)),
             (0.68, (88, 132, 188)), (0.84, (186, 214, 240)), (1.0, (255, 255, 255))]
    x = np.clip(L, 0, 1); out = np.zeros(L.shape + (3,), np.float32)
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        m = (x >= a) & (x <= b); u = ((x - a) / (b - a))[m][:, None]
        out[m] = np.array(ca) * (1 - u) + np.array(cb) * u
    return out

class Canvas:
    """Gray 'light' polygons drawn with cairo (antialiased), read back as float."""
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); self.c = cairo.Context(self.s)
        self.c.set_source_rgba(0, 0, 0, 0); self.c.paint()
    def poly(self, pts, v, a=1.0):
        c = self.c; c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.close_path()
        c.set_source_rgba(v, v, v, a); c.fill()
    def line(self, pts, v, width, a=1.0, close=False):
        c = self.c; c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]
        if close: c.close_path()
        c.set_line_width(width); c.set_source_rgba(v, v, v, a); c.set_line_join(cairo.LINE_JOIN_MITER); c.stroke()
    def get(self):
        d = np.frombuffer(self.s.get_data(), np.uint8).reshape(self.h, self.s.get_stride() // 4, 4)[:, :self.w]
        a = d[..., 3].astype(np.float32) / 255
        v = d[..., 2].astype(np.float32) / 255   # premultiplied
        return v, a

def emblem(w, h, cx, cy, E, rng):
    """Returns (light, alpha, glow_light) for the cloak + mask + crown."""
    cv = Canvas(w, h)
    P = lambda x, y: (cx + x * E, cy + y * E)
    light_dir = np.array([-0.55, -0.83])
    def shade(pts, base=0.30, k=0.30, jitter=0.05):
        ccx = sum(p[0] for p in pts) / len(pts); ccy = sum(p[1] for p in pts) / len(pts)
        n = np.array([(ccx - cx) / E, (ccy - cy) / E]); nn = np.linalg.norm(n) + 1e-6
        return float(np.clip(base + k * np.dot(n / nn, light_dir) * min(1, nn * 3) + rng.uniform(-jitter, jitter), 0, 1))
    # --- cloak: big faceted silhouette, dark, flowing to the bottom
    cloak_outline = [P(-0.30, -0.10), P(-0.52, 0.18), P(-0.95, 0.70), P(-1.30, 1.25), P(1.30, 1.25), P(0.95, 0.70), P(0.52, 0.18), P(0.30, -0.10)]
    inner = [P(0, 0.42), P(-0.30, 0.55), P(0.30, 0.55), P(-0.55, 0.85), P(0.55, 0.85), P(0, 0.95), P(-0.25, 1.25), P(0.25, 1.25)]
    tri = [(0, 1, 8), (1, 2, 9), (2, 3, 11), (7, 6, 8), (6, 5, 10), (5, 4, 12), (8, 1, 9), (8, 9, 10), (8, 10, 6), (9, 2, 11), (10, 5, 12),
           (9, 11, 13), (10, 13, 12), (9, 13, 10), (11, 3, 14), (12, 15, 4), (13, 11, 14), (13, 14, 15), (13, 15, 12)]
    V = cloak_outline + inner
    for a, b, c_ in tri:
        pts = [V[a], V[b], V[c_]]
        cv.poly(pts, shade(pts, 0.17, 0.16, 0.04))
    for a, b, c_ in tri:
        cv.line([V[a], V[b], V[c_]], 0.32, max(1, E * 0.002), 0.5, True)
    # shoulder ice spikes
    for sgn in (-1, 1):
        for (bx, by, tx, ty, wd) in ((0.40, 0.10, 0.78, -0.30, 0.07), (0.50, 0.20, 0.98, -0.05, 0.06), (0.33, 0.05, 0.55, -0.42, 0.05)):
            b1 = P(sgn * (bx - wd), by + 0.02); b2 = P(sgn * (bx + wd), by + 0.04); tp = P(sgn * tx, ty); mid = P(sgn * bx, by + 0.03)
            cv.poly([b1, tp, mid], 0.55 if sgn < 0 else 0.35); cv.poly([mid, tp, b2], 0.32 if sgn < 0 else 0.20)
            cv.line([b1, tp, b2], 0.95, max(1, E * 0.003), 0.8)
    # --- mask (faceted dome)
    A, B, C, D = P(-0.20, -0.17), P(0, -0.19), P(0.20, -0.17), P(0.26, -0.04)
    Ee, F, G, H = P(0.24, 0.12), P(0.14, 0.30), P(0, 0.38), P(-0.14, 0.30)
    I, J, O, Pp = P(-0.24, 0.12), P(-0.26, -0.04), P(0, 0.03), P(0, 0.20)
    Q, R, S, T = P(-0.13, 0.06), P(0.13, 0.06), P(-0.11, -0.08), P(0.11, -0.08)
    faces = [(A, B, S), (B, T, S), (B, C, T), (A, S, J), (C, D, T), (S, T, O), (S, O, Q), (T, R, O), (J, S, Q), (D, R, T),
             (J, Q, I), (D, Ee, R), (Q, O, Pp), (R, Pp, O), (I, Q, H), (Ee, F, R), (Q, Pp, H), (R, F, Pp), (H, Pp, G), (Pp, F, G)]
    for f in faces:
        cv.poly(list(f), shade(list(f), 0.55, 0.32, 0.04))
    for f in faces:
        cv.line(list(f), 0.92, max(1, E * 0.0018), 0.55, True)
    cv.line([A, B, C, D, Ee, F, G, H, I, J], 1.0, max(1.5, E * 0.004), 0.9, True)
    # eyes (cut), nose, teeth
    eyes = []
    for sgn in (-1, 1):
        e = [P(sgn * 0.19, -0.035), P(sgn * 0.035, 0.005), P(sgn * 0.05, 0.045), P(sgn * 0.17, 0.02)]
        cv.poly(e, 0.02); eyes.append(e)
    cv.poly([P(0, 0.10), P(-0.035, 0.18), P(0.035, 0.18)], 0.05)
    for i in range(-3, 4):
        x = i * 0.032
        cv.poly([P(x - 0.010, 0.245), P(x + 0.010, 0.245), P(x + 0.006, 0.30 - abs(i) * 0.012), P(x - 0.006, 0.30 - abs(i) * 0.012)], 0.06)
    # --- crown: band + 9 crystal spikes fanned out
    band = [P(-0.25, -0.17), P(0, -0.15), P(0.25, -0.17), P(0.28, -0.245), P(0, -0.222), P(-0.28, -0.245)]
    cv.poly(band, 0.45); cv.line(band, 1.0, max(1, E * 0.003), 0.9, True)
    n = 9
    for i in range(n):
        u = (i - (n - 1) / 2) / ((n - 1) / 2)               # -1..1
        hgt = 0.50 * (1 - 0.62 * abs(u) ** 1.3)
        bx = u * 0.235; ang = u * 0.38
        tipx, tipy = bx + math.sin(ang) * hgt, -0.24 - math.cos(ang) * hgt
        wd = 0.032 * (1 - 0.3 * abs(u))
        b1, b2, tp = P(bx - wd, -0.235), P(bx + wd, -0.235), P(tipx, tipy)
        mid = P(bx + math.sin(ang) * hgt * 0.15, -0.24 - hgt * 0.15)
        cv.poly([b1, mid, tp], 0.88 - 0.1 * abs(u)); cv.poly([mid, b2, tp], 0.52 - 0.1 * abs(u))
        cv.line([b1, tp, b2], 1.0, max(1, E * 0.0025), 0.95)
        cv.line([mid, tp], 1.0, max(1, E * 0.0015), 0.6)
    light, alpha = cv.get()
    # glowing eyes layer
    g = Canvas(w, h)
    for e in eyes: g.poly(e, 1.0)
    gl, ga = g.get()
    return light, alpha, ga

def shards_field(w, h, cx, cy, E, rng, count):
    cv = Canvas(w, h); trails = np.zeros((h, w), np.float32)
    for i in range(count):
        a = rng.uniform(0, 2 * math.pi); d = rng.uniform(0.75, 2.2) * E
        x, y = cx + math.cos(a) * d * 1.3, cy - 0.15 * E + math.sin(a) * d * 0.8
        sz = rng.uniform(0.012, 0.05) * E * (d / E)
        rot = rng.uniform(0, 2 * math.pi)
        pts = [(x + math.cos(rot + k * 2.1 + rng.uniform(-0.3, 0.3)) * sz * (1.6 if k == 0 else 1), y + math.sin(rot + k * 2.1) * sz * (1.6 if k == 0 else 1)) for k in range(3)]
        ctr = (x, y)
        cv.poly([pts[0], pts[1], ctr], rng.uniform(0.55, 0.95)); cv.poly([pts[1], pts[2], ctr], rng.uniform(0.2, 0.5)); cv.poly([pts[2], pts[0], ctr], rng.uniform(0.35, 0.7))
        tx, ty = x - math.cos(a) * sz * 6, y - math.sin(a) * sz * 6 * 0.6
        cv2.line(trails, (int(x), int(y)), (int(tx), int(ty)), 0.5, max(1, int(sz * 0.35)), cv2.LINE_AA)
    l, a = cv.get()
    return l, a, blur(trails, 2)

def render(w, h, lay, rng):
    s_ = h / 1080.0
    cx, cy, E = lay["cx"] * w, lay["cy"] * h, lay["E"] * h
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    L = np.broadcast_to(0.05 + 0.08 * (1 - yy), (h, w)).copy()
    noise = cv2.resize(blur(rng.random((h // 24 + 2, w // 24 + 2)).astype(np.float32), 1.5), (w, h), interpolation=cv2.INTER_CUBIC)
    L += (noise - 0.5) * 0.12
    # backlight burst behind the crown
    by = cy - 0.45 * E
    L += radial(w, h, cx, by, 1.6 * E, 2.4) * 0.65 + radial(w, h, cx, by, 0.55 * E, 1.4) * 0.55
    rays = np.zeros((h, w), np.float32)
    for i in range(70):
        a = rng.uniform(0, 2 * math.pi); r1 = rng.uniform(0.4, 2.6) * E
        cv2.line(rays, (int(cx), int(by)), (int(cx + math.cos(a) * r1), int(by + math.sin(a) * r1)), rng.uniform(0.2, 0.8), max(1, int(rng.uniform(1, 5) * s_)), cv2.LINE_AA)
    L += blur(rays, 3 * s_) * 0.35 * radial(w, h, cx, by, 2.4 * E, 1.0)
    # far shards
    sl, sa, tr = shards_field(w, h, cx, cy, E, rng, lay.get("shards", 70))
    L += tr * 0.5
    L = L * (1 - sa * 0.9) + sl * 0.9
    # emblem
    el, ea, eyes = emblem(w, h, cx, cy, E, rng)
    # cast a soft dark halo around the emblem so it pops
    L *= 1 - blur(ea, 25 * s_) * 0.35
    L = L * (1 - ea) + el
    rim = np.clip(ea - cv2.erode(ea, np.ones((3, 3), np.uint8), iterations=max(1, int(2 * s_))), 0, 1)
    L += rim * radial(w, h, cx, by, 1.8 * E, 0.7) * 0.8
    L += eyes * 1.3 + blur(eyes, 8 * s_) * 1.0 + blur(eyes, 28 * s_) * 0.6 + blur(eyes, 70 * s_) * 0.25
    # bloom
    bright = np.clip(L - 0.7, 0, None)
    L += blur(bright, 12 * s_) * 0.8 + blur(bright, 40 * s_) * 0.5
    # bottom fog for the title
    fog_top = lay.get("fog", 0.62)
    fog = np.clip((yy - fog_top) / (1 - fog_top), 0, 1) ** 1.2
    fogtex = cv2.resize(blur(rng.random((8, 24)).astype(np.float32), 0.8), (w, h), interpolation=cv2.INTER_CUBIC)
    L = L * (1 - fog * 0.55) + fog * (0.10 + fogtex * 0.10)
    # snow
    snow = np.zeros((h, w), np.float32)
    for i in range(int(900 * w * h / (1920 * 1080))):
        r = rng.choice([1, 1, 1.5, 2, 2.5]) * s_
        cv2.circle(snow, (int(rng.uniform(0, w)), int(rng.uniform(0, h))), max(1, int(round(r))), rng.uniform(0.4, 1.0), -1, cv2.LINE_AA)
    L += blur(snow, 0.7 * s_) * 0.7
    bok = np.zeros((h, w), np.float32)
    for i in range(int(25 * w * h / (1920 * 1080))):
        cv2.circle(bok, (int(rng.uniform(0, w)), int(rng.uniform(0, h))), int(rng.uniform(10, 34) * s_), rng.uniform(0.3, 0.7), -1, cv2.LINE_AA)
    L += blur(bok, 7 * s_) * 0.25
    vx = np.linspace(-1, 1, w, dtype=np.float32)[None, :]; vy = np.linspace(-1, 1, h, dtype=np.float32)[:, None]
    L *= np.clip(1 - 0.5 * (vx ** 2 * 0.7 + vy ** 2 * 0.9), 0.3, 1)
    return L, s_

def text_mask(w, h, text, size, cx, top, spacing):
    f = ImageFont.truetype(FONT_PATH, int(size)); m = Image.new("L", (w, h)); d = ImageDraw.Draw(m)
    sp = size * spacing; widths = [d.textlength(ch, font=f) for ch in text]; total = sum(widths) + sp * (len(text) - 1)
    x = cx - total / 2
    for ch, wd in zip(text, widths):
        d.text((x, top), ch, font=f, fill=255); x += wd + sp
    return np.array(m).astype(np.float32) / 255, total

def title(L, w, h, s_, ty, size, tag, tsize, rng):
    tm, total = text_mask(w, h, "COLD INFERNO", size, w / 2, ty, 0.05)
    ys, xs = np.nonzero(tm > 0.5)
    cracks = np.zeros((h, w), np.float32)
    for i in range(int(70 * size / 170)):
        k = rng.integers(len(xs)); px, py = float(xs[k]), float(ys[k]); a = rng.uniform(0, 2 * math.pi); pts = [(px, py)]
        for j in range(rng.integers(3, 7)):
            a += rng.uniform(-1, 1); l = rng.uniform(0.04, 0.12) * size; px += math.cos(a) * l; py += math.sin(a) * l; pts.append((px, py))
        cv2.polylines(cracks, [np.int32(pts)], False, 1.0, max(1, int(size / 160)), cv2.LINE_AA)
    rows = np.nonzero(tm.max(axis=1) > 0.5)[0]; t0, t1 = rows.min(), rows.max()
    gy = np.clip((np.arange(h, dtype=np.float32)[:, None] - t0) / max(1, t1 - t0), 0, 1)
    letter = 1.0 - 0.30 * gy ** 1.4 - cracks * 0.45
    L *= 1 - blur(tm, size * 0.08) * 0.7
    L += blur(tm, size * 0.15) * 0.25 + blur(tm, size * 0.45) * 0.15
    L[:] = L * (1 - tm) + letter * tm
    if tag:
        t2, tw = text_mask(w, h, tag, tsize, w / 2, t1 + tsize * 0.55, 0.42)
        L[:] = L * (1 - t2) + 0.80 * t2
        ly = int(t1 + tsize * 1.25)
        for sgn in (-1, 1):
            x0 = int(w / 2 + sgn * (tw / 2 + tsize * 0.8)); x1 = int(w / 2 + sgn * (tw / 2 + tsize * 4.5))
            cv2.line(L, (x0, ly), (x1, ly), 0.65, max(1, int(tsize / 18)), cv2.LINE_AA)

TAG = "AN INFERNO OF ICE AWAITS"
JOBS = {
    "ColdInferno_Cover_1920x1080.png": (1920, 1080, dict(cx=0.5, cy=0.475, E=0.50, fog=0.62), (0.725, 0.165, TAG, 0.030)),
    "ColdInferno_Cover_NoLogo_1920x1080.png": (1920, 1080, dict(cx=0.5, cy=0.52, E=0.56, fog=0.75), None),
    "ColdInferno_Capsule_920x430.png": (920, 430, dict(cx=0.5, cy=0.46, E=0.46, fog=0.55), (0.665, 0.24, None, 0)),
    "ColdInferno_Capsule_616x353.png": (616, 353, dict(cx=0.5, cy=0.46, E=0.46, fog=0.55), (0.665, 0.24, None, 0)),
    "ColdInferno_Header_460x215.png": (460, 215, dict(cx=0.5, cy=0.46, E=0.46, fog=0.55), (0.645, 0.26, None, 0)),
    "ColdInferno_Cover_630x500.png": (630, 500, dict(cx=0.5, cy=0.43, E=0.44, fog=0.58), (0.71, 0.15, TAG, 0.025)),
    "ColdInferno_Vertical_600x900.png": (600, 900, dict(cx=0.5, cy=0.42, E=0.42, fog=0.60, shards=60), (0.72, 0.105, TAG, 0.021)),
}
for name in (sys.argv[2:] or JOBS):
    w, h, lay, ti = JOBS[name]
    rng = np.random.default_rng(21)
    L, s_ = render(w, h, lay, rng)
    if ti: title(L, w, h, s_, ti[0] * h, ti[1] * h, ti[2], ti[3] * h, rng)
    img = palette_map(L) + np.random.default_rng(2).normal(0, 2.5, (h, w))[..., None]
    cv2.imwrite(os.path.join(OUT, name), np.clip(img[..., ::-1], 0, 255).astype(np.uint8)); print(name)
