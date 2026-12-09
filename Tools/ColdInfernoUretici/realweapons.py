"""Realistic one-handed HUD weapons in the style of the project's temp_pistol.png (Mutantleg LAB art, CC0).
The hand pose of every frame is taken from that sheet, re-toned to a light-tan skin, and new weapons are drawn
along the pistol's own axis so the fingers wrap them. Output frames are 160x160 like the original."""
import math
import random
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

FW = 160
SKIN_RAMP = [(66, 38, 28), (126, 82, 58), (178, 128, 96), (214, 164, 128), (236, 194, 160)]


# ------------------------------------------------------------------ analysis of the reference sheet
def split(sheet):
    return [sheet.crop((i * FW, 0, (i + 1) * FW, FW)) for i in range(sheet.width // FW)]


def analyse(frame):
    a = np.array(frame.convert("RGBA")).astype(int)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    opaque = al > 0
    gray = opaque & (np.abs(r - g) < 8) & (np.abs(g - b) < 8) & (r < 140)
    rest = opaque & ~gray
    lab, n = ndimage.label(rest, structure=np.ones((3, 3)))
    bottom = set(lab[-1][lab[-1] > 0]) | set(lab[:, -1][lab[:, -1] > 0])
    hand = np.isin(lab, list(bottom)) if bottom else np.zeros_like(rest)
    glab, gn = ndimage.label(gray, structure=np.ones((3, 3)))
    comps = [(glab == i) for i in range(1, gn + 1)]
    comps.sort(key=lambda m: -m.sum())
    slide = comps[0] if comps else np.zeros_like(gray)
    butt = np.zeros_like(gray)
    for m in comps[1:]:
        butt |= m
    # gun axis by PCA of the slide pixels; u points away from the hand (towards the muzzle)
    ys, xs = np.nonzero(slide)
    pts = np.stack([xs, ys], 1).astype(float)
    c = pts.mean(0)
    _, _, vt = np.linalg.svd(pts - c)
    u = vt[0]
    hy, hx = np.nonzero(hand)
    hc = np.array([hx.mean(), hy.mean()])
    if np.dot(u, c - hc) < 0:
        u = -u
    v = np.array([-u[1], u[0]])
    proj = (pts - c) @ u
    across = (pts - c) @ v
    rear = c + u * proj.min()
    length = proj.max() - proj.min()
    width = across.max() - across.min()
    return dict(arr=a, hand=hand, slide=slide, butt=butt, u=u, v=v, rear=rear, length=length, width=width)


def retone(arr, mask):
    """Map the hand's brown shades to a lighter skin ramp, keeping the original shading order."""
    out = arr.copy()
    px = arr[mask][:, :3].astype(float)
    lum = px @ np.array([0.3, 0.59, 0.11])
    lo, hi = np.percentile(lum, 1), np.percentile(lum, 99.5)
    t = np.clip((lum - lo) / max(hi - lo, 1), 0, 1) * (len(SKIN_RAMP) - 1)
    i0 = np.floor(t).astype(int).clip(0, len(SKIN_RAMP) - 2)
    f = (t - i0)[:, None]
    ramp = np.array(SKIN_RAMP, float)
    new = ramp[i0] * (1 - f) + ramp[i0 + 1] * f
    out[mask, :3] = np.round(new).astype(int)
    return out


# ------------------------------------------------------------------ drawing in the weapon's own frame
class Gun:
    def __init__(self, info, angle_offset=0.0, shift=(0, 0)):
        u = info["u"]
        if angle_offset:
            ca, sa = math.cos(angle_offset), math.sin(angle_offset)
            u = np.array([u[0] * ca - u[1] * sa, u[0] * sa + u[1] * ca])
        self.u, self.v = u, np.array([-u[1], u[0]])
        self.o = info["rear"] + np.array(shift, float)
        self.S = info["length"]
        self.img = Image.new("RGBA", (FW, FW), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def p(self, uu, vv):
        q = self.o + self.u * uu + self.v * vv
        return (float(q[0]), float(q[1]))

    def poly(self, pts, col):
        self.d.polygon([self.p(a, b) for a, b in pts], fill=col)

    def rect(self, u0, u1, v0, v1, col):
        self.poly([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], col)

    def line(self, u0, v0, u1, v1, col, w=1):
        self.d.line([self.p(u0, v0), self.p(u1, v1)], fill=col, width=w)

    def dot(self, uu, vv, r, col):
        x, y = self.p(uu, vv)
        self.d.ellipse([x - r, y - r, x + r, y + r], fill=col)

    def tip(self, uu):
        return self.p(uu, 0)


STEEL = [(14, 14, 16, 255), (30, 31, 34, 255), (48, 50, 54, 255), (72, 75, 80, 255), (104, 108, 114, 255)]
WOOD = [(46, 26, 16, 255), (78, 46, 28, 255), (108, 66, 40, 255)]
CYAN = [(20, 90, 120, 255), (40, 180, 220, 255), (150, 240, 255, 255), (240, 255, 255, 255)]


def draw_smg(g):
    S = g.S
    g.rect(-14, S + 12, -8, 8, STEEL[1])          # receiver
    g.rect(-14, S + 12, -8, -3, STEEL[2])         # lit upper face
    g.line(-14, -8, S + 12, -8, STEEL[3])         # edge highlight
    for k in range(0, int(S) + 8, 4):             # top rail teeth
        g.rect(k, k + 2, -10, -8, STEEL[2])
    g.rect(S * 0.45, S * 0.75, 1, 5, STEEL[0])    # ejection port
    g.rect(S + 12, S + 24, -5, 5, STEEL[2])       # barrel shroud
    g.rect(S + 12, S + 24, -5, -2, STEEL[3])
    for k in range(int(S) + 15, int(S) + 23, 4):  # cooling holes
        g.dot(k, 1.5, 1.1, STEEL[0])
    g.rect(S + 24, S + 28, -3.5, 3.5, STEEL[0])   # muzzle
    g.rect(S * 0.2, S * 0.35, -12, -10, STEEL[3]) # rear sight
    g.rect(S + 19, S + 22, -8, -5, STEEL[3])      # front sight
    return S + 28


def draw_shotgun(g):
    S = g.S
    g.rect(-14, 10, -10, 10, STEEL[1])            # receiver
    g.rect(-14, 10, -10, -4, STEEL[2])
    g.rect(6, S * 0.55, -10, 10, WOOD[1])         # wooden fore-end
    g.rect(6, S * 0.55, -10, -5, WOOD[2])
    for k in range(10, int(S * 0.55), 4):
        g.line(k, -9, k, 9, WOOD[0])
    for side in (-1, 1):                           # twin barrels
        v0, v1 = (-9, -0.5) if side < 0 else (0.5, 9)
        g.rect(0, S + 20, v0, v1, STEEL[1])
        g.rect(0, S + 20, v0, v0 + 3, STEEL[3])
        g.line(0, v0 + 1, S + 20, v0 + 1, STEEL[4])
    g.line(0, 0, S + 20, 0, STEEL[0], 2)
    for vv in (-4.7, 4.7):                         # muzzle bores
        g.dot(S + 20, vv, 3.2, STEEL[2])
        g.dot(S + 20.5, vv, 2.0, STEEL[0])
    g.rect(S + 14, S + 16, -10, -9, (180, 150, 90, 255))  # bead sight
    return S + 22


def draw_plasma(g):
    S = g.S
    g.poly([(-14, -10), (S + 4, -10), (S + 10, -6), (S + 10, 6), (S + 4, 10), (-14, 10)], STEEL[1])
    g.poly([(-14, -10), (S + 4, -10), (S + 10, -6), (S + 10, -3), (-14, -4)], STEEL[2])
    g.line(-14, -10, S + 4, -10, STEEL[3])
    for k in (0.15, 0.4, 0.65):                    # glowing coils
        g.rect(S * k, S * k + 3, -10, 10, CYAN[1])
        g.rect(S * k, S * k + 1, -10, 10, CYAN[2])
    g.rect(S + 10, S + 20, -5, 5, STEEL[2])        # emitter
    g.rect(S + 10, S + 20, -5, -2, STEEL[3])
    g.dot(S + 21, 0, 4.0, CYAN[1])
    g.dot(S + 21, 0, 2.4, CYAN[2])
    g.dot(S + 21, -0.6, 1.2, CYAN[3])
    return S + 24


def draw_blade(g):
    S = 78
    g.rect(-3, 3, -11, 11, STEEL[1])               # cross guard
    g.rect(-3, 3, -11, -5, STEEL[3])
    blade = [(3, -5), (S - 10, -5), (S, -1), (S - 6, 5), (3, 6)]
    g.poly(blade, (150, 156, 166, 255))
    g.poly([(3, 1), (S - 6, 2), (S - 3, 3.5), (3, 6)], (206, 212, 220, 255))   # honed edge
    g.line(3, -4, S - 10, -4, (110, 116, 126, 255))                           # spine shadow
    g.line(6, 0, S - 12, 0, (120, 126, 136, 255))                             # fuller
    for k in range(8, int(S) - 22, 5):                                        # spine serrations
        g.poly([(k, -5), (k + 2.5, -7.5), (k + 5, -5)], (130, 136, 146, 255))
    g.line(S - 10, -5, S, -1, (230, 236, 242, 255))
    return S


def outline(img, col=(0, 0, 0, 255)):
    a = np.array(img)
    m = a[..., 3] > 0
    ring = ndimage.binary_dilation(m, structure=np.ones((3, 3))) & ~m
    a[ring] = col
    return Image.fromarray(a.astype(np.uint8))


# ------------------------------------------------------------------ muzzle flash like the reference
def flash(img, centre, radius, palette, seed):
    rng = random.Random(seed)
    d = ImageDraw.Draw(img)
    cx, cy = centre
    for _ in range(int(radius * 9)):               # scattered sparks
        a = rng.uniform(0, 2 * math.pi)
        r = radius * rng.uniform(0.6, 1.9)
        x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
        d.point([(x, y)], fill=palette[0])
    for layer, scale in ((1, 1.0), (2, 0.72), (3, 0.45)):
        pts = []
        for i in range(14):
            a = i / 14 * 2 * math.pi
            rr = radius * scale * rng.uniform(0.75, 1.15)
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        d.polygon(pts, fill=palette[layer])


RED_FLASH = [(120, 30, 20, 255), (190, 70, 60, 255), (246, 196, 186, 255), (255, 255, 255, 255)]
CYAN_FLASH = [(20, 90, 140, 255), (40, 170, 230, 255), (160, 240, 255, 255), (255, 255, 255, 255)]


# ------------------------------------------------------------------ build
def compose(info, draw_fn, grip_col=None, flash_r=0, flash_pal=RED_FLASH, seed=0, angle=0.0, shift=(0, 0)):
    g = Gun(info, angle, shift)
    tip_u = draw_fn(g)
    gun = outline(g.img)
    base = Image.new("RGBA", (FW, FW), (0, 0, 0, 0))
    a = info["arr"]
    sx, sy = int(round(shift[0])), int(round(shift[1]))

    def layer(mask, arr):
        out = np.zeros((FW, FW, 4), np.uint8)
        out[mask] = arr[mask]
        shifted = Image.new("RGBA", (FW, FW), (0, 0, 0, 0))
        shifted.paste(Image.fromarray(out), (sx, sy))
        if sy < 0:  # keep the forearm attached to the bottom edge when the pose moves up
            strip = Image.fromarray(out).crop((0, FW - 1, FW, FW))
            for k in range(-sy):
                shifted.paste(strip, (sx, FW - 1 - k))
        return shifted

    if grip_col is not None:                       # grip / pommel below the fist
        base.alpha_composite(layer(info["butt"], a.astype(np.uint8)))
    base.alpha_composite(gun)
    base.alpha_composite(layer(info["hand"], retone(a, info["hand"]).astype(np.uint8)))
    if flash_r:
        x, y = g.tip(tip_u + flash_r * 0.9)
        m = flash_r * 0.7
        flash(base, (min(max(x, m), FW - m), min(max(y, m), FW - m)), flash_r, flash_pal, seed)
    return base


def build(sheet_path):
    frames = split(Image.open(sheet_path).convert("RGBA"))
    infos = [analyse(f) for f in frames]

    # Pistol: the original art, only the skin re-toned.
    pistol = []
    for f, info in zip(frames, infos):
        pistol.append(Image.fromarray(retone(info["arr"], info["hand"]).astype(np.uint8)))

    # Long guns keep the idle pose and kick back a little (recoil = small shift + tilt), so they stay in frame.
    I0 = infos[0]
    kick = lambda k: dict(angle=math.radians(-4 * k), shift=(3 * k, -4 * k))
    smg = [compose(I0, draw_smg, True)] + [compose(I0, draw_smg, True, r, seed=i, **kick(k)) for i, (r, k) in enumerate(((13, 2), (9, 1)))]
    shot = [compose(I0, draw_shotgun, True)] + [compose(I0, draw_shotgun, True, r, seed=10 + i, **kick(k)) for i, (r, k) in enumerate(((22, 3), (15, 2), (8, 1)))]
    plas = [compose(I0, draw_plasma, True)] + [compose(I0, draw_plasma, True, r, CYAN_FLASH, 20 + i, **kick(k)) for i, (r, k) in enumerate(((16, 2), (11, 2), (6, 1)))]
    blade = [compose(I0, draw_blade, None)] + [
        compose(I0, draw_blade, None, angle=math.radians(a), shift=sh)
        for a, sh in ((-20, (8, -8)), (25, (-22, 8)), (60, (-48, 24)), (10, (-8, 4)))]

    return {
        "Pistol": {"Idle": pistol[:1], "Fire": pistol[1:4]},
        "MachineGun": {"Idle": smg[:1], "Fire": smg[1:]},
        "Shotgun": {"Idle": shot[:1], "Fire": shot[1:]},
        "Plasma": {"Idle": plas[:1], "Fire": plas[1:]},
        "Blade": {"Idle": blade[:1], "Fire": blade[1:]},
    }


if __name__ == "__main__":
    import sys
    from pixel import preview
    w = build(sys.argv[1])
    rows = [v["Idle"] + v["Fire"] for v in w.values()]
    preview(rows, list(w.keys()), FW, FW, 5, 2, "Gercekci tek elli silahlar").save("/home/claude/ci/real_prev.png")


def pickups(sheet_path):
    """Side-view pickup sprites drawn with the same weapon functions (no hand), 80x32."""
    info = analyse(split(Image.open(sheet_path).convert("RGBA"))[0])
    out = {}
    for name, fn in (("Shotgun", draw_shotgun), ("MachineGun", draw_smg), ("Plasma", draw_plasma), ("Blade", draw_blade)):
        fake = dict(info)
        fake["u"] = np.array([1.0, 0.0])
        fake["rear"] = np.array([10.0, 16.0])
        g = Gun(fake)
        g.img = Image.new("RGBA", (96, 32), (0, 0, 0, 0))
        g.d = ImageDraw.Draw(g.img)
        fn(g)
        if name != "Blade":  # pistol grip below the receiver
            g.poly([(-8, 6), (4, 6), (0, 18), (-12, 18)], STEEL[1] if name != "Shotgun" else WOOD[1])
        else:
            g.rect(-16, -3, -3, 3, (40, 34, 30, 255))
        img = outline(g.img)
        bbox = img.getbbox()
        out[name] = img.crop(bbox) if bbox else img
    return out
