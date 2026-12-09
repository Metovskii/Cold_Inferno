"""Doom-style first-person weapons: centred, pointing forward into the screen, weapon only (no hand).
Classic models: Glock-type pistol, double-barrel sawed-off, UZI, plasma pistol, combat knife.
160x160 frames, light-tan skin, dithered shading lit from the upper left."""
import math
import random
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

W = H = 160
CX = 80

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0

SKIN = [(96, 58, 42), (142, 96, 70), (182, 132, 100), (212, 164, 128), (234, 194, 160), (247, 218, 190)]
STEEL = [(14, 15, 18), (26, 28, 32), (40, 42, 48), (58, 61, 68), (82, 86, 95), (118, 123, 134), (166, 171, 180)]
POLY = [(10, 10, 11), (20, 20, 22), (32, 32, 35), (46, 46, 50), (64, 64, 70), (92, 92, 98)]
WOOD = [(44, 24, 14), (70, 40, 24), (98, 60, 36), (128, 82, 50), (156, 106, 66)]
BLADE = [(70, 74, 82), (104, 110, 120), (140, 146, 156), (178, 184, 194), (214, 220, 228), (244, 248, 252)]
CYAN = [(10, 60, 90), (20, 120, 170), (40, 190, 235), (140, 240, 255), (235, 255, 255)]
OUT_GUN = (6, 6, 8, 255)
OUT_SKIN = (58, 32, 22, 255)


class Layer:
    """RGBA canvas plus helpers that fill shapes with a dithered ramp."""

    def __init__(self, dither=0.9):
        self.a = np.zeros((H, W, 4), np.uint8)
        self.dither = dither

    def _mask(self, draw_fn):
        m = Image.new("L", (W, H), 0)
        draw_fn(ImageDraw.Draw(m))
        return np.array(m) > 0

    def fill(self, mask, ramp, shade):
        """shade: array in 0..1 (same shape) -> ramp index with ordered dithering."""
        ys, xs = np.nonzero(mask)
        if len(xs) == 0:
            return
        t = np.clip(shade[ys, xs], 0, 1) * (len(ramp) - 1)
        t = t + (BAYER[ys % 4, xs % 4] - 0.5) * self.dither
        idx = np.clip(np.round(t), 0, len(ramp) - 1).astype(int)
        cols = np.array(ramp)[idx]
        self.a[ys, xs, :3] = cols
        self.a[ys, xs, 3] = 255

    def poly(self, pts, ramp, light=(-0.6, -0.8), lo=0.15, hi=0.9, cyl=False):
        mask = self._mask(lambda d: d.polygon(pts, fill=255))
        self.fill(mask, ramp, self._shade(mask, light, lo, hi, cyl))
        return mask

    def ellipse(self, box, ramp, light=(-0.6, -0.8), lo=0.15, hi=0.9):
        mask = self._mask(lambda d: d.ellipse(box, fill=255))
        self.fill(mask, ramp, self._shade(mask, light, lo, hi, False))
        return mask

    def flat(self, pts, col):
        mask = self._mask(lambda d: d.polygon(pts, fill=255))
        self.a[mask] = col
        return mask

    def line(self, p0, p1, col, width=1):
        mask = self._mask(lambda d: d.line([p0, p1], fill=255, width=width))
        self.a[mask] = col

    def _shade(self, mask, light, lo, hi, cyl):
        yy, xx = np.mgrid[0:H, 0:W].astype(float)
        ys, xs = np.nonzero(mask)
        if cyl:
            # cylinder: brightest a third of the way across each row, dark at both edges
            s = np.zeros((H, W))
            for y in np.unique(ys):
                row = xs[ys == y]
                l, r = row.min(), row.max() + 1
                t = (np.arange(l, r) - l) / max(r - l, 1)
                prof = np.clip(1 - np.abs(t - 0.35) / 0.65, 0, 1) ** 0.8
                s[y, l:r] = lo + (hi - lo) * prof
            return s
        lx, ly = light
        p = -(xx * lx + yy * ly)
        pv = p[ys, xs]
        t = (p - pv.min()) / max(pv.max() - pv.min(), 1)
        return lo + (hi - lo) * (1 - t)

    def image(self, outline_col=None):
        a = self.a.copy()
        if outline_col is not None:
            m = a[..., 3] > 0
            ring = ndimage.binary_dilation(m, structure=np.ones((3, 3))) & ~m
            a[ring] = outline_col
        return Image.fromarray(a)


def dots(layer, pts, col):
    for x, y in pts:
        layer.a[int(y), int(x)] = col


# ------------------------------------------------------------------ the hand
def hand(dx=0, dy=0):
    """Right hand seen from behind, gripping a pistol grip; forearm reaches the bottom edge."""
    L = Layer(dither=0.45)
    fx, fy = CX + 4 + dx, 112 + dy
    sx = dx * 0.3
    # forearm, a little to the right like a right arm, wider towards the elbow
    L.poly([(fx - 17, fy + 12), (fx + 19, fy + 8), (fx + 46 + sx, H + 2), (fx - 8 + sx, H + 2)], SKIN, light=(-0.9, -0.3), lo=0.15, hi=0.8)
    L.poly([(fx - 17, fy + 12), (fx + 19, fy + 8), (fx + 20, fy + 14), (fx - 16, fy + 19)], SKIN, lo=0.05, hi=0.3)   # wrist shadow
    # back of the hand
    back = [(fx - 22, fy - 6), (fx - 14, fy - 12), (fx - 2, fy - 14), (fx + 10, fy - 13), (fx + 19, fy - 9),
            (fx + 24, fy + 2), (fx + 22, fy + 13), (fx + 14, fy + 19), (fx - 8, fy + 20), (fx - 20, fy + 15), (fx - 25, fy + 5)]
    L.poly(back, SKIN, light=(-0.7, -0.7), lo=0.3, hi=1.0)
    for k, kx in enumerate((-8, 0, 8, 15)):                     # knuckles along the top edge
        L.ellipse((fx + kx - 4, fy - 15 + abs(k - 1.5), fx + kx + 4, fy - 9 + abs(k - 1.5)), SKIN, lo=0.55, hi=1.0)
    for kx in (-4, 4, 12):                                       # grooves between the knuckles
        L.line((fx + kx, fy - 10), (fx + kx + 1, fy - 4), (*SKIN[2], 255))
    # curled fingertips wrapping the front of the grip, on the left
    for k in range(4):
        y = fy - 3 + k * 6
        L.ellipse((fx - 31 + k, y, fx - 19 + k, y + 7), SKIN, light=(-0.8, -0.6), lo=0.3, hi=0.95)
        L.line((fx - 30 + k, y + 7), (fx - 21 + k, y + 7), (*SKIN[1], 255))
    # thumb along the left side of the frame, pointing forward
    L.poly([(fx - 23, fy - 2), (fx - 13, fy - 9), (fx - 9, fy - 26), (fx - 14, fy - 31), (fx - 21, fy - 25)], SKIN, light=(-0.9, -0.4), lo=0.35, hi=1.0)
    L.ellipse((fx - 17, fy - 34, fx - 9, fy - 24), SKIN, lo=0.45, hi=1.0)
    L.ellipse((fx - 15, fy - 33, fx - 11, fy - 29), SKIN, lo=0.8, hi=1.0)      # thumbnail
    L.line((fx - 13, fy - 9), (fx - 6, fy + 2), (*SKIN[1], 255))              # crease at the base of the thumb
    return L.image(OUT_SKIN)


# ------------------------------------------------------------------ weapons (far end = top of the screen)
def glock(dy=0, slide=0):
    L = Layer()
    y0, y1 = 98 + dy + slide, 52 + dy + slide          # near / far end of the slide
    L.poly([(CX - 8, 104 + dy), (CX + 8, 104 + dy), (CX + 11, H + 4), (CX - 11, H + 4)], POLY, lo=0.05, hi=0.6)   # grip down to the screen edge
    L.poly([(CX - 15, 102 + dy), (CX + 15, 102 + dy), (CX + 11, 116 + dy), (CX - 11, 116 + dy)], POLY, lo=0.1, hi=0.5)  # frame / trigger guard
    L.poly([(CX - 15, y0), (CX + 15, y0), (CX + 9, y1), (CX - 9, y1)], POLY, lo=0.1, hi=0.85)          # slide top
    L.poly([(CX - 15, y0), (CX - 13, y0), (CX - 8, y1), (CX - 9, y1)], POLY, lo=0.0, hi=0.2)            # left side
    L.poly([(CX + 13, y0), (CX + 15, y0), (CX + 9, y1), (CX + 8, y1)], POLY, lo=0.3, hi=0.5)            # right side
    L.poly([(CX + 2, y0 - 26), (CX + 9, y0 - 26), (CX + 8, y0 - 12), (CX + 1, y0 - 12)], POLY, lo=0.0, hi=0.15)  # ejection port
    L.poly([(CX - 15, y0), (CX + 15, y0), (CX + 15, y0 + 8), (CX - 15, y0 + 8)], POLY, lo=0.05, hi=0.35)  # rear plate
    for x in (CX - 13, CX + 10):                                                                        # rear serrations
        for y in range(y0 - 10, y0, 2):
            L.a[y, x:x + 3, :3] = POLY[0]
    L.flat([(CX - 12, y0 - 4), (CX - 5, y0 - 4), (CX - 5, y0 + 1), (CX - 12, y0 + 1)], (*POLY[2], 255))  # rear sight
    L.flat([(CX + 5, y0 - 4), (CX + 12, y0 - 4), (CX + 12, y0 + 1), (CX + 5, y0 + 1)], (*POLY[2], 255))
    dots(L, [(CX - 7, y0 - 2), (CX + 7, y0 - 2)], (230, 230, 230, 255))
    L.flat([(CX - 2, y1 - 3), (CX + 2, y1 - 3), (CX + 2, y1 + 2), (CX - 2, y1 + 2)], (*POLY[3], 255))  # front sight
    dots(L, [(CX, y1 - 1)], (240, 240, 240, 255))
    L.ellipse((CX - 4, y1 - 2, CX + 4, y1 + 3), POLY, lo=0.0, hi=0.1)                                 # muzzle
    return L.image(OUT_GUN), (CX, y1 - 6)


def sawedoff(dy=0):
    L = Layer()
    y0, y1 = 100 + dy, 38 + dy
    L.poly([(CX - 11, 104 + dy), (CX + 11, 104 + dy), (CX + 15, H + 4), (CX - 15, H + 4)], WOOD, lo=0.15, hi=0.85)   # wooden grip to the screen edge
    for y in range(112 + dy, H, 6):
        L.line((CX - 8, y), (CX + 8, y + 2), (*WOOD[1], 255))
    L.poly([(CX - 20, y0 - 6), (CX + 20, y0 - 6), (CX + 18, y0 + 8), (CX - 18, y0 + 8)], STEEL, lo=0.15, hi=0.8)  # action
    for side in (-1, 1):                                                                                # barrels
        near_o, near_i, far_o, far_i = CX + side * 21, CX + side * 1, CX + side * 14, CX + side * 1
        pts = [(near_o, y0 - 6), (near_i, y0 - 6), (far_i, y1), (far_o, y1)]
        L.poly(pts, STEEL, cyl=True, lo=0.1, hi=0.95)
    L.line((CX, y0 - 6), (CX, y1), (*STEEL[0], 255), 2)                                                 # rib
    L.poly([(CX - 19, y0 - 22), (CX + 19, y0 - 22), (CX + 17, y0 - 8), (CX - 17, y0 - 8)], WOOD, lo=0.2, hi=0.9)  # fore-end
    for x in range(CX - 15, CX + 16, 5):
        L.line((x, y0 - 21), (x, y0 - 9), (*WOOD[1], 255))
    L.flat([(CX - 3, y0 - 4), (CX + 3, y0 - 4), (CX + 2, y0 + 2), (CX - 2, y0 + 2)], (*STEEL[5], 255))  # top lever
    for side in (-1, 1):                                                                                # muzzles
        mx = CX + side * 7.5
        L.ellipse((mx - 7, y1 - 4, mx + 7, y1 + 4), STEEL, lo=0.4, hi=0.95)
        L.ellipse((mx - 4.5, y1 - 2.5, mx + 4.5, y1 + 2.5), STEEL, lo=0.0, hi=0.05)
    dots(L, [(CX, y1 - 1)], (210, 170, 90, 255))                                                        # brass bead
    return L.image(OUT_GUN), (CX, y1 - 8)


def uzi(dy=0, bolt=0):
    L = Layer()
    y0, y1 = 98 + dy, 56 + dy
    L.poly([(CX - 9, 104 + dy), (CX + 9, 104 + dy), (CX + 12, H + 4), (CX - 12, H + 4)], STEEL, lo=0.05, hi=0.55)     # grip + magazine
    L.poly([(CX - 18, 105 + dy), (CX + 18, 105 + dy), (CX + 14, 118 + dy), (CX - 14, 118 + dy)], STEEL, lo=0.1, hi=0.45)  # trigger guard
    L.poly([(CX - 20, y0), (CX + 20, y0), (CX + 13, y1), (CX - 13, y1)], STEEL, lo=0.12, hi=0.8)        # receiver top
    L.poly([(CX - 20, y0), (CX + 20, y0), (CX + 20, y0 + 9), (CX - 20, y0 + 9)], STEEL, lo=0.05, hi=0.35)  # rear plate
    for k, y in enumerate(range(y0 - 4, y1 + 4, -4)):                                                   # top cover ribs
        f = (y0 - y) / (y0 - y1)
        hw = 19 - 6.5 * f
        L.line((CX - hw + 3, y), (CX + hw - 3, y), (*STEEL[1], 255))
    L.ellipse((CX - 5, y0 - 24 + bolt, CX + 5, y0 - 15 + bolt), STEEL, lo=0.3, hi=1.0)                 # cocking knob
    L.flat([(CX - 6, y0 - 4), (CX + 6, y0 - 4), (CX + 6, y0 + 1), (CX - 6, y0 + 1)], (*STEEL[3], 255))  # rear sight
    for x in (CX - 10, CX + 7):                                                                         # front sight ears
        L.poly([(x, y1 + 2), (x + 3, y1 + 2), (x + 3, y1 - 7), (x, y1 - 7)], STEEL, lo=0.2, hi=0.7)
    L.flat([(CX - 1, y1 - 5), (CX + 1, y1 - 5), (CX + 1, y1 + 1), (CX - 1, y1 + 1)], (*STEEL[4], 255))
    L.ellipse((CX - 5, y1 - 4, CX + 5, y1 + 3), STEEL, lo=0.35, hi=0.9)                                 # barrel nut
    L.ellipse((CX - 2.5, y1 - 2, CX + 2.5, y1 + 1.5), STEEL, lo=0.0, hi=0.05)                          # bore
    return L.image(OUT_GUN), (CX, y1 - 6)


def plasma_pistol(dy=0, glow=0):
    L = Layer()
    y0, y1 = 98 + dy, 60 + dy
    L.poly([(CX - 9, 104 + dy), (CX + 9, 104 + dy), (CX + 12, H + 4), (CX - 12, H + 4)], STEEL, lo=0.05, hi=0.55)
    L.poly([(CX - 18, 105 + dy), (CX + 18, 105 + dy), (CX + 14, 118 + dy), (CX - 14, 118 + dy)], STEEL, lo=0.1, hi=0.45)
    L.poly([(CX - 21, y0), (CX + 21, y0), (CX + 14, y1), (CX - 14, y1)], STEEL, lo=0.12, hi=0.8)
    L.poly([(CX - 21, y0), (CX + 21, y0), (CX + 21, y0 + 9), (CX - 21, y0 + 9)], STEEL, lo=0.05, hi=0.3)
    c = CYAN[min(4, 2 + glow)]
    for f in (0.25, 0.5, 0.75):                                                                         # glowing coils
        y = int(y0 - (y0 - y1) * f)
        hw = 21 - 7 * f
        L.line((CX - hw + 2, y), (CX + hw - 2, y), (*c, 255), 2)
    L.ellipse((CX - 13, y1 - 7, CX + 13, y1 + 6), STEEL, lo=0.3, hi=0.95)                               # emitter ring
    L.ellipse((CX - 9, y1 - 4.5, CX + 9, y1 + 3.5), CYAN, lo=0.4 + 0.15 * glow, hi=1.0)
    L.ellipse((CX - 3, y1 - 2, CX + 3, y1 + 1), CYAN, lo=1.0, hi=1.0)
    return L.image(OUT_GUN), (CX, y1 - 8)


def knife(angle=0.0, dx=0, dy=0):
    L = Layer()
    px, py = CX + 2 + dx, 98 + dy                                       # pivot in the fist
    a = math.radians(angle)
    ux, uy = math.sin(a), -math.cos(a)                                   # blade direction (0 = straight up)
    vx, vy = -uy, ux

    def P(u, v):
        return (px + ux * u + vx * v, py + uy * u + vy * v)

    L.poly([P(-90, -8), P(-90, 8), P(-2, 8), P(-2, -8)], POLY, lo=0.1, hi=0.7)                          # rubber handle, out of the bottom
    for k in range(-80, -4, 6):
        L.line(P(k, -7), P(k, 7), (*POLY[1], 255))
    L.poly([P(-2, -15), P(-2, 15), P(4, 15), P(4, -15)], STEEL, lo=0.2, hi=0.85)                       # guard
    L.poly([P(4, -6), P(56, -6), P(68, -1), P(58, 6), P(4, 7)], BLADE, lo=0.15, hi=0.95)               # blade
    L.poly([P(4, 2), P(58, 3), P(64, 1), P(58, 6), P(4, 7)], BLADE, lo=0.75, hi=1.0)                   # edge
    L.line(P(8, -1), P(50, -1), (*BLADE[1], 255))                                                      # fuller
    for k in range(10, 46, 5):                                                                        # spine teeth
        L.flat([P(k, -6), P(k + 2, -9), P(k + 4, -6)], (*BLADE[2], 255))
    return L.image(OUT_GUN), P(66, 0)


# ------------------------------------------------------------------ flash
def flash(img, centre, radius, palette, seed):
    rng = random.Random(seed)
    d = ImageDraw.Draw(img)
    cx, cy = centre
    for _ in range(int(radius * 10)):
        a = rng.uniform(0, 2 * math.pi)
        r = radius * rng.uniform(0.6, 1.9)
        d.point([(cx + math.cos(a) * r, cy + math.sin(a) * r * 0.85)], fill=palette[0])
    for layer, scale in ((1, 1.0), (2, 0.72), (3, 0.45)):
        pts = []
        for i in range(14):
            a = i / 14 * 2 * math.pi
            rr = radius * scale * rng.uniform(0.75, 1.15)
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr * 0.85))
        d.polygon(pts, fill=palette[layer])


RED_FLASH = [(120, 30, 20, 255), (196, 74, 58, 255), (250, 206, 170, 255), (255, 255, 240, 255)]
CYAN_FLASH = [(20, 90, 140, 255), (40, 170, 230, 255), (160, 240, 255, 255), (255, 255, 255, 255)]


def frame(gun_and_tip, hand_img=None, flash_r=0, palette=RED_FLASH, seed=0, flash_behind=False):
    """Weapon only (no hand): the grip runs off the bottom of the screen, as if held at the body."""
    gun, tip = gun_and_tip
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if flash_r and flash_behind:
        flash(out, tip, flash_r, palette, seed)
    out.alpha_composite(gun)
    if flash_r and not flash_behind:
        flash(out, tip, flash_r, palette, seed)
    return out


def build():
    H0 = hand()
    up = lambda k: hand(0, -k)
    pistol = {"Idle": [frame(glock(), H0)],
              "Fire": [frame(glock(-6, 5), up(6), 17, seed=1), frame(glock(-3, 2), up(3), 9, seed=2), frame(glock(-1), up(1))]}
    shotgun = {"Idle": [frame(sawedoff(), H0)],
               "Fire": [frame(sawedoff(-10), up(10), 26, seed=3), frame(sawedoff(-5), up(5), 14, seed=4), frame(sawedoff(-2), up(2))]}
    smg = {"Idle": [frame(uzi(), H0)],
           "Fire": [frame(uzi(-3, 3), up(3), 13, seed=5), frame(uzi(-1, 1), up(1), 9, seed=6)]}
    plasma = {"Idle": [frame(plasma_pistol(), H0)],
              "Fire": [frame(plasma_pistol(-2, 1), up(2), 12, CYAN_FLASH, 7), frame(plasma_pistol(-5, 2), up(5), 20, CYAN_FLASH, 8),
                       frame(plasma_pistol(-2, 1), up(2))]}
    swing = [(-15, 10, -6), (25, -22, 8), (55, -44, 22), (12, -8, 4)]
    blade = {"Idle": [frame(knife(), H0)],
             "Fire": [frame(knife(a, x, y), hand(x, y)) for a, x, y in swing]}
    return {"Pistol": pistol, "Shotgun": shotgun, "MachineGun": smg, "Plasma": plasma, "Blade": blade}
