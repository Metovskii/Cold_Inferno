"""Cold Inferno - decoration sprites sculpted like the characters (v1.0).

    blender -b --factory-startup -P Tools/Blender/ci_decor.py [-- Name ...]   -> Blender/Decor/raw
    python Tools/Blender/ci_pixelize.py decor                                 -> Art/Decor/T_<Name>.png (twice the old resolution)

Every prop stands on z = 0, is about one unit tall and looks toward -Y. The pixelizer fits it into the footprint of the
v0.10 drawing, so sizes and places in the maps stay as they are.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ci_lib as L
from ci_sculpt import Sculpt, cloth, painted, rgb

OUT = os.path.join(L.RAW, "Decor", "raw")
SNOW, IRON, GOLD, WOOD, BONE = "#eaf4ff", "#48505f", "#d8a040", "#7a4c2c", "#dccfa8"


def M(kind):
    k = dict(stone=dict(rough=0.85, grain=0.4, scale=16, bump=0.6, edge=0.6), wood=dict(rough=0.75, grain=0.45, scale=26, bump=0.5, edge=0.55),
             iron=dict(rough=0.4, metal=0.5, grain=0.3, scale=24, bump=0.25, edge=0.9), gold=dict(rough=0.28, metal=0.7, grain=0.2, scale=26, bump=0.12, edge=0.9),
             bone=dict(rough=0.6, grain=0.3, scale=30, bump=0.35, edge=0.6), snow=dict(rough=0.7, grain=0.06, scale=14, bump=0.2, edge=0.15),
             ice=dict(rough=0.12, grain=0.2, scale=9, bump=0.12, edge=0.9), wax=dict(rough=0.5, grain=0.12, scale=20, bump=0.15, edge=0.3),
             cloth=dict(rough=0.9, grain=0.25, scale=50, bump=0.3, edge=0.3), leaf=dict(rough=0.85, grain=0.5, scale=34, bump=0.7, edge=0.6))[kind]
    return painted("D_" + kind, size=1.0, **k)


def glow():
    """Vertex colours shown as light."""
    m = bpy.data.materials.get("D_glow")
    if not m:
        m = bpy.data.materials.new("D_glow")
        m.use_nodes = True
        n, k = m.node_tree.nodes, m.node_tree.links
        e, c = n.new("ShaderNodeEmission"), n.new("ShaderNodeVertexColor")
        c.layer_name = "Col"
        k.new(c.outputs[0], e.inputs[0])
        k.new(e.outputs[0], next(x for x in n if x.type == "OUTPUT_MATERIAL").inputs[0])
    return m


def arc(r, a0, a1, z=0.0, n=16, y=0.0, plane="xy"):
    p = []
    for a in np.radians(np.linspace(a0, a1, n)):
        p.append((math.cos(a) * r, y + math.sin(a) * r, z) if plane == "xy" else (math.cos(a) * r, y, z + math.sin(a) * r))
    return p


FIRE = ("#d83010", "#ff8a18", "#ffd040", "#fff6c8")
VIOLET = ("#5a18b0", "#9a48f0", "#cf98ff", "#f8ecff")
FROST = ("#1450c8", "#2c98ff", "#7ae0ff", "#f0ffff")


def flame(root, x, y, z, w, h, cols, f, seed=0):
    """Tongues of fire in four shells; the hotter shells lie nearer to the camera. f = animation frame."""
    ph = f * 2.1 + seed
    for i, c in enumerate(cols):
        s = 1 - 0.24 * i
        S = Sculpt(c, k=w * 0.35)
        for j, (dx, hh, ww) in enumerate(((0.0, 1.0, 1.0), (-0.55, 0.62, 0.62), (0.5, 0.72, 0.66), (0.12, 0.5, 0.8))):
            hh *= 1 + 0.16 * math.sin(ph * 1.7 + j * 2.4)
            sway = w * 0.3 * math.sin(ph + j * 1.9)
            bx, r = x + dx * w * 0.6 * s, w * 0.5 * ww * s
            top = h * hh * (s ** 1.25)
            S.limb([(bx, y - i * w * 0.4, z + r * 0.7), (bx + sway * 0.5, y - i * w * 0.4, z + top * 0.5), (bx - sway * 0.6, y - i * w * 0.4, z + top)], [r, r * 0.72, r * 0.05])
        if i == 0:
            S.ball((x + w * 0.5 * math.sin(ph * 1.3), y, z + h * (1.08 + 0.05 * math.sin(ph * 3))), w * 0.09, cols[1], k=0.001)
        S.build("Fire%d" % i, glow(), root, voxel=max(0.006, h / 70))
    L.point_light("FireLight", (x, y - w * 1.5, z + h * 0.35), L.hex_rgb(cols[1]), 9 * h * h + 1.2, radius=0.08)


def skull(S, c, r, yaw=0.0, eye="#120c0c", glow_eye=None):
    """A skull of radius r at c, looking toward -Y turned by yaw degrees."""
    a = math.radians(yaw)
    cs, sn = math.cos(a), math.sin(a)

    def P(x, y, z):
        return (c[0] + (x * cs - y * sn) * r, c[1] + (x * sn + y * cs) * r, c[2] + z * r)
    S.ball(P(0, 0.08, 0.25), (0.86 * r, 0.95 * r, 0.82 * r), BONE, k=0.1 * r)
    S.limb([P(-0.38, -0.5, -0.35), P(0.38, -0.5, -0.35)], 0.34 * r, BONE, k=0.22 * r)
    S.limb([P(-0.3, -0.58, -0.72), P(0.3, -0.58, -0.72)], 0.17 * r, BONE, k=0.14 * r)
    for s in (-1, 1):
        S.ball(P(s * 0.62, -0.5, -0.1), 0.2 * r, BONE, k=0.15 * r)
        S.limb([P(s * 0.1, -0.86, 0.3), P(s * 0.5, -0.74, 0.34)], 0.11 * r, BONE, k=0.1 * r)
        S.cut_ball(P(s * 0.36, -0.86, 0.02), (0.29 * r, 0.42 * r, 0.27 * r), eye, k=0.05 * r)
        S.cut_ball(P(s * 0.88, -0.3, 0.12), (0.2 * r, 0.3 * r, 0.24 * r), k=0.12 * r)          # temples
    S.cut_limb([P(0, -0.86, -0.2), P(0, -0.86, -0.38)], [0.06 * r, 0.14 * r], eye, k=0.03 * r)
    S.cut_limb([P(-0.36, -0.78, -0.6), P(0.36, -0.78, -0.6)], 0.07 * r, eye, k=0.02 * r)
    for t in np.linspace(-0.3, 0.3, 6):
        S.cut_limb([P(t, -0.86, -0.46), P(t, -0.78, -0.8)], 0.035 * r, "#3a2c1c", k=0.015 * r)
    return [P(s * 0.34, -0.68, 0.04) for s in (-1, 1)]


def bone(S, a, b, r):
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    n = np.cross(d, (0, 1, 0.2))
    n /= max(np.linalg.norm(n), 1e-5)
    S.limb([a, (a + b) / 2, b], [r, r * 0.72, r], BONE, k=r * 0.5)
    for e in (a, b):
        S.ball(e + n * r * 0.8, r * 1.15, BONE, k=r * 0.4).ball(e - n * r * 0.8, r * 1.15, BONE, k=r * 0.4)


def snow_on(root, pts, rad, seed=0, drip=0.05):
    """A soft snow cap along pts with little drips."""
    rng = np.random.default_rng(seed)
    S = Sculpt(SNOW, k=0.04)
    p = np.array(pts, float)
    t = np.linspace(0, len(p) - 1, max(6, int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / (rad * 0.8))))
    for u in t:
        i = min(int(u), len(p) - 2)
        c = p[i] + (p[i + 1] - p[i]) * (u - i)
        r = rad * rng.uniform(0.75, 1.2)
        S.ball(c + (0, 0, r * 0.25), (r * 1.25, r * 1.3, r * 0.75))
        if drip and rng.random() < 0.55:
            S.limb([c + (0, -r * 0.9, 0), c + (0, -r * 1.05, -drip * rng.uniform(0.6, 1.8))], [r * 0.5, r * 0.22])
    S.build("Snow", M("snow"), root, voxel=max(0.007, rad / 6))


# ------------------------------------------------------------------ props
def torch(root, f, cols, hold="wood"):
    S = Sculpt(WOOD, k=0.02).limb([(0, 0, 0), (0.008, 0, 0.3), (0, 0, 0.62)], [0.034, 0.042, 0.05])
    for a in range(5):
        t = a * 1.26
        S.cut_limb([(math.cos(t) * 0.05, math.sin(t) * 0.05, 0.02), (math.cos(t + 0.5) * 0.054, math.sin(t + 0.5) * 0.054, 0.55)], 0.007, "#40240f", k=0.008)
    S.limb(arc(0.05, 0, 360, 0.2), 0.016, "#a88858", k=0.005).limb(arc(0.05, 0, 360, 0.23), 0.016, "#a88858", k=0.005)
    S.build("Shaft", M("wood"), root, voxel=0.008)
    S = Sculpt(IRON, k=0.012).rod((0, 0, 0.56), (0, 0, 0.62), 0.062, r1=0.085, edge=0.01).rod((0, 0, 0.66), (0, 0, 0.7), 0.11, edge=0.01, bore=0.085)
    for a in range(6):
        t = a * math.pi / 3 + 0.5
        S.limb([(math.cos(t) * 0.07, math.sin(t) * 0.07, 0.6), (math.cos(t) * 0.115, math.sin(t) * 0.115, 0.68), (math.cos(t) * 0.125, math.sin(t) * 0.125, 0.77)], [0.014, 0.014, 0.004])
    S.build("Basket", M("iron"), root, voxel=0.007)
    flame(root, 0, 0, 0.66, 0.14, 0.32, cols, f)


def skulltorch(root, f):
    S = Sculpt(IRON, k=0.02).limb([(0, 0, 0), (0, 0, 0.62)], [0.03, 0.036]).rod((0, 0, 0), (0, 0, 0.03), 0.075, edge=0.01)
    for z in (0.16, 0.34, 0.52):
        S.rod((0, 0, z), (0, 0, z + 0.03), 0.052, GOLD, edge=0.01, k=0.004)
    S.both(lambda s: S.limb([(s * 0.03, 0, 0.5), (s * 0.12, 0, 0.56), (s * 0.13, 0, 0.66), (s * 0.09, 0, 0.7)], [0.018, 0.018, 0.013, 0.004]))
    S.build("Pole", M("iron"), root, voxel=0.008)
    S = Sculpt(BONE)
    eyes = skull(S, (0, 0, 0.71), 0.125)
    S.build("Skull", M("bone"), root, voxel=0.0065)
    E = Sculpt("#d8a0ff")
    for e in eyes:
        E.ball(e, 0.018)
    E.build("Eyes", glow(), root, voxel=0.005)
    flame(root, 0, 0.03, 0.8, 0.12, 0.26, VIOLET, f)


def brazier(root, f):
    S = Sculpt("#4c5668", k=0.02).rod((0, 0, 0), (0, 0, 0.05), 0.2, r1=0.17, edge=0.015).limb([(0, 0, 0.05), (0, 0, 0.16), (0, 0, 0.34)], [0.1, 0.05, 0.07], k=0.05)
    S.ball((0, 0, 0.2), (0.085, 0.085, 0.045), GOLD, k=0.01)
    S.ball((0, 0, 0.54), (0.27, 0.27, 0.22)).cut_slab((0, 0, 0.72), (1, 1, 0.3), r=0.01).cut_ball((0, 0, 0.6), (0.22, 0.22, 0.16), "#15181f", k=0.01)
    for a in range(10):
        t = a * math.pi / 5 + 0.3
        S.limb([(math.cos(t) * r, math.sin(t) * r, z) for r, z in ((0.1, 0.34), (0.225, 0.42), (0.265, 0.54))], 0.013, k=0.01)
    S.build("Bowl", M("iron"), root, voxel=0.0095)
    S = Sculpt(GOLD, k=0.01).limb(arc(0.262, 0, 360, 0.57, 40), 0.024)
    for a in range(4):
        t = a * math.pi / 2 + math.pi / 4
        S.limb([(math.cos(t) * 0.26, math.sin(t) * 0.26, 0.56), (math.cos(t) * 0.32, math.sin(t) * 0.32, 0.6), (math.cos(t) * 0.31, math.sin(t) * 0.31, 0.68)], [0.025, 0.02, 0.005])
    S.build("Rim", M("gold"), root, voxel=0.009)
    S = Sculpt("#20242e", k=0.01)
    for i in range(5, 16):
        t, r = i * 2.4, 0.17 * math.sqrt(i / 16)
        S.ball((math.cos(t) * r, math.sin(t) * r, 0.57), 0.05, "#2c66c0" if i % 3 == 0 else None)
    S.build("Coal", M("stone"), root, voxel=0.01)
    flame(root, 0, 0.12, 0.6, 0.25, 0.42, FROST, f)


def candelabra(root, f):
    S = Sculpt("#565e70", k=0.02).rod((0, 0, 0), (0, 0, 0.035), 0.17, r1=0.14, edge=0.012).limb([(0, 0, 0.03), (0, 0, 0.12), (0, 0, 0.7)], [0.075, 0.03, 0.026], k=0.03)
    for z, r in ((0.2, 0.05), (0.42, 0.045), (0.64, 0.055)):
        S.ball((0, 0, z), (r, r, r * 0.6), GOLD, k=0.008)
    spots = [(0, 0.8), (-0.12, 0.74), (0.12, 0.74), (-0.235, 0.7), (0.235, 0.7)]
    for x, z in spots:
        if x:
            S.limb([(0, 0, 0.6), (x * 0.6, 0, 0.56), (x, 0, 0.6), (x, 0, z - 0.03)], [0.018, 0.017, 0.015, 0.015], k=0.01)
        S.rod((x, 0, z - 0.03), (x, 0, z), 0.03, r1=0.05, edge=0.006)
    S.limb([(0, 0, 0.6), (0, 0, 0.8)], 0.02)
    S.build("Stand", M("iron"), root, voxel=0.0075)
    W = Sculpt("#ece0c0", k=0.012)
    for i, (x, z) in enumerate(spots):
        W.rod((x, 0, z), (x, 0, z + 0.1), 0.026, edge=0.008).limb([(x + 0.02, -0.018, z + 0.09), (x + 0.022, -0.02, z + 0.02)], [0.008, 0.012])
    W.build("Wax", M("wax"), root, voxel=0.0065)
    for i, (x, z) in enumerate(spots):
        flame(root, x, 0, z + 0.1, 0.045, 0.1, FIRE[1:], f, seed=i * 1.7)


def candles(root, f):
    S = Sculpt("#8a7458", k=0.03).ball((0, 0, 0.02), (0.5, 0.3, 0.05))
    S.build("Plate", M("stone"), root, voxel=0.012)
    W = Sculpt("#eee2c4", k=0.03)
    for i, (x, y, h, r) in enumerate(((-0.27, 0, 0.42, 0.1), (0.02, 0.03, 0.62, 0.115), (0.3, 0.02, 0.36, 0.095), (-0.1, -0.14, 0.22, 0.08), (0.15, -0.14, 0.16, 0.075))):
        W.rod((x, y, 0.03), (x, y, h), r, edge=0.025).ball((x, y, 0.05), (r * 1.5, r * 1.4, 0.035))
        W.cut_ball((x, y, h + 0.015), (r * 0.7, r * 0.7, 0.035), "#fff4d0", k=0.015)
        for j in range(3):
            t = -0.5 - j * 1.05 + i
            W.limb([(x + math.cos(t) * r, y - abs(math.sin(t)) * r, h - 0.02), (x + math.cos(t) * r * 1.04, y - abs(math.sin(t)) * r * 1.04, h * (0.35 + 0.18 * j))], [0.016, 0.024], k=0.02)
        flame(root, x, y, h + 0.01, 0.09, 0.24 + 0.05 * (i == 1), FROST, f, seed=i * 1.3)
    W.build("Wax", M("wax"), root, voxel=0.0095)


def barrel(root, snow=False):
    S = Sculpt("#8c5832", k=0.004)
    n = 14
    for i in range(n):
        t = i * 2 * math.pi / n
        c = rgb("#8c5832") * (0.78 + 0.4 * ((i * 7) % 5) / 4)
        S.limb([(math.cos(t) * r, math.sin(t) * r, z) for r, z in ((0.245, 0.03), (0.3, 0.25), (0.318, 0.5), (0.3, 0.75), (0.245, 0.97))], [0.062, 0.072, 0.076, 0.072, 0.062], c)
    S.rod((0, 0, 0.03), (0, 0, 0.92), 0.25, "#5a3418")
    S.cut_slab((0, 0, 1.05), (1, 1, 0.2), r=0.005).cut_slab((0, 0, -0.06), (1, 1, 0.12), r=0.005)
    S.build("Staves", M("wood"), root, voxel=0.0095)
    S = Sculpt(IRON, k=0.006)
    for z, r in ((0.13, 0.345), (0.33, 0.383), (0.67, 0.383), (0.87, 0.345)):
        S.rod((0, 0, z - 0.032), (0, 0, z + 0.032), r, edge=0.008, bore=r - 0.035)
        for a in range(9):
            t = a * 0.7 + z
            S.ball((math.cos(t) * r, math.sin(t) * r, z), 0.014, "#8c96a8")
    S.build("Hoops", M("iron"), root, voxel=0.0095)
    if snow:
        snow_on(root, [(-0.2, 0, 0.98), (0.2, 0, 0.98)], 0.15, 3, 0.1)
        snow_on(root, arc(0.25, 180, 360, 0.95, 10), 0.075, 4, 0.07)


def crate(root, snow=False):
    S = Sculpt("#8a5c34", k=0.005)
    rng = np.random.default_rng(4)
    for i in range(5):
        S.slab(((i - 2) * 0.186, 0, 0.47), (0.18, 0.86, 0.86), rgb("#8a5c34") * rng.uniform(0.7, 1.15), r=0.01)
    for i in range(12):
        x = rng.uniform(-0.42, 0.42)
        z = rng.uniform(0.15, 0.6)
        S.cut_limb([(x, -0.435, z), (x + rng.uniform(-0.01, 0.01), -0.435, z + rng.uniform(0.1, 0.3))], 0.006, "#3c220e", k=0.006)
    F_ = "#a4703e"
    for y in (-0.44, 0.44):
        S.both(lambda s: S.slab((s * 0.43, y, 0.47), (0.12, 0.07, 0.94), F_, r=0.014))
        for z in (0.06, 0.88):
            S.slab((0, y, z), (0.98, 0.07, 0.12), F_, r=0.014)
        S.slab((0, y * 0.995, 0.47), (1.0, 0.05, 0.11), "#96643a", r=0.012, rot=(0, 43, 0))
    S.both(lambda s: S.slab((s * 0.44, 0, 0.88), (0.09, 0.94, 0.12), F_, r=0.014))
    S.build("Planks", M("wood"), root, voxel=0.0115)
    S = Sculpt(IRON, k=0.006)
    for x in (-0.42, 0.42):
        for z in (0.07, 0.87):
            S.slab((x, -0.465, z), (0.15, 0.03, 0.15), r=0.012).both(lambda s: [S.ball((x + s * 0.04, -0.485, z + q * 0.04), 0.015, "#a0a8b8") for q in (-1, 1)])
    S.build("Corners", M("iron"), root, voxel=0.009)
    if snow:
        for y in (-0.33, 0.0, 0.33):
            snow_on(root, [(-0.4, y, 0.96), (0.4, y, 0.96)], 0.12, int(y * 10) + 9, 0.1 if y < 0 else 0)


def bones(root):
    S = Sculpt("#2a2026", k=0.05).ball((0, 0.05, 0.02), (0.95, 0.42, 0.14)).ball((-0.4, 0.05, 0.08), (0.4, 0.3, 0.12))
    S.build("Dirt", M("stone"), root, voxel=0.016)
    S = Sculpt(BONE)
    rng = np.random.default_rng(12)
    for i in range(16):
        x, y = rng.uniform(-0.7, 0.7), rng.uniform(-0.28, 0.25)
        a, ln = rng.uniform(0, 3.14), rng.uniform(0.14, 0.26)
        z = 0.15 + 0.12 * (1 - abs(x)) + rng.uniform(-0.03, 0.05)
        bone(S, (x - math.cos(a) * ln, y - math.sin(a) * ln * 0.4, z - 0.03), (x + math.cos(a) * ln, y + math.sin(a) * ln * 0.4, z + rng.uniform(-0.03, 0.1)), 0.026)
    for i in range(5):
        x = -0.14 + i * 0.085
        S.limb([(x, 0.12, 0.2), (x - 0.02, -0.12, 0.5 - i * 0.03), (x, -0.3, 0.26)], [0.02, 0.022, 0.012], BONE, k=0.01)
    skull(S, (-0.42, -0.22, 0.36), 0.16, -18)
    skull(S, (0.46, -0.2, 0.32), 0.17, 22)
    skull(S, (0.2, 0.05, 0.52), 0.14, 6)
    S.build("Bones", M("bone"), root, voxel=0.0095)


def skulls(root):
    S, E = Sculpt(BONE), Sculpt("#58f0ff")
    for c, r, yaw in (((-0.32, 0, 0.26), 0.27, -14), ((0.32, 0, 0.25), 0.27, 14), ((0.0, 0.14, 0.64), 0.28, 2), ((0.0, -0.26, 0.17), 0.19, -4)):
        for e in skull(S, c, r, yaw):
            E.ball(e, r * 0.13)
    S.build("Skulls", M("bone"), root, voxel=0.0105)
    E.build("Eyes", glow(), root, voxel=0.007)


def chain(S, x, z0, z1, link=0.1, r=0.012, col=None):
    n = max(1, int(round((z1 - z0) / (link * 1.35))))
    for i in range(n):
        z = z0 + (i + 0.5) * (z1 - z0) / n
        a = np.linspace(0, 6.283, 14)
        w, h = link * 0.42, link * 0.82
        S.limb([(x + math.cos(t) * w * (0.95 if i % 2 else 0.35), math.cos(t) * w * (0.3 if i % 2 else 0.95), z + math.sin(t) * h) for t in a], r, col, k=0.002)


def chains(root):
    S = Sculpt("#6c7484", k=0.004)
    chain(S, 0, 0.12, 1.0, 0.085, 0.015)
    S.limb([(0, 0, 0.12), (0, 0, 0.07), (0.05, 0, 0.02), (0.02, 0, -0.03), (-0.04, 0, -0.01), (-0.055, 0, 0.03)], [0.017, 0.02, 0.022, 0.02, 0.014, 0.004], "#8c94a4")
    S.build("Chain", M("iron"), root, voxel=0.0055)


def cage(root):
    S = Sculpt("#525a6a", k=0.008)
    chain(S, 0, 0.86, 1.0, 0.06, 0.009)
    for z, r in ((0.03, 0.2), (0.35, 0.215), (0.66, 0.2)):
        S.limb(arc(r, 0, 360, z, 36), 0.015)
    S.rod((0, 0, 0.0), (0, 0, 0.03), 0.2, edge=0.008)
    for a in range(12):
        t = a * math.pi / 6 + 0.13
        S.limb([(math.cos(t) * r, math.sin(t) * r, z) for r, z in ((0.2, 0.03), (0.215, 0.35), (0.2, 0.66), (0.13, 0.78), (0.01, 0.85))], 0.0085)
        S.limb([(math.cos(t) * 0.2, math.sin(t) * 0.2, 0.03), (math.cos(t) * 0.225, math.sin(t) * 0.225, -0.03)], [0.012, 0.002])
    S.ball((0, 0, 0.85), 0.03, GOLD)
    S.build("Bars", M("iron"), root, voxel=0.0065)
    S = Sculpt(BONE, k=0.008)
    skull(S, (0.01, 0, 0.55), 0.075, 14)
    S.limb([(0, 0.03, 0.47), (0.01, 0.05, 0.3), (0, 0.02, 0.17)], 0.013)
    for i in range(5):
        z, w = 0.42 - i * 0.034, 0.075 - i * 0.006
        S.both(lambda s: S.limb([(0, 0.04, z), (s * w, 0.0, z - 0.01), (s * w * 0.5, -0.055, z - 0.03)], 0.008))
    S.both(lambda s: [bone(S, (s * 0.09, 0, 0.44), (s * 0.12, -0.03, 0.29), 0.011), bone(S, (s * 0.12, -0.03, 0.28), (s * 0.06, -0.09, 0.17), 0.01), bone(S, (s * 0.05, 0, 0.16), (s * 0.12, -0.12, 0.13), 0.013), bone(S, (s * 0.12, -0.12, 0.12), (s * 0.08, -0.05, 0.05), 0.011)])
    S.build("Prisoner", M("bone"), root, voxel=0.0055)


def altar(root, f):
    S = Sculpt("#5c5468", k=0.02).slab((0, 0, 0.06), (1.7, 0.62, 0.12), r=0.02).slab((0, 0, 0.3), (1.5, 0.5, 0.42), r=0.02).slab((0, 0, 0.56), (1.78, 0.66, 0.11), "#6c6478", r=0.025)
    for x in (-0.68, 0.68):
        S.rod((x, -0.25, 0.12), (x, -0.25, 0.5), 0.07, "#6c6478", edge=0.01).rod((x, -0.25, 0.12), (x, -0.25, 0.17), 0.095, edge=0.01).rod((x, -0.25, 0.45), (x, -0.25, 0.5), 0.095, edge=0.01)
    S.both(lambda s: S.cut_slab((s * 0.38, -0.28, 0.31), (0.28, 0.08, 0.26), "#3a3444", r=0.02))
    S.cut_slab((0, -0.28, 0.31), (0.36, 0.08, 0.32), "#2c2636", r=0.02)
    for a in ([(-0.8, -0.33, 0.6), (-0.62, -0.34, 0.5)], [(0.5, -0.33, 0.62), (0.58, -0.34, 0.48), (0.54, -0.3, 0.34)]):
        S.cut_limb(a, 0.008, "#28222e", k=0.006)
    skull(S, (-0.38, -0.25, 0.31), 0.085)
    skull(S, (0.38, -0.25, 0.31), 0.085)
    S.build("Stone", M("stone"), root, voxel=0.0115)
    R = Sculpt("#b050ff", k=0.004)
    R.limb([(0, -0.27, 0.44), (0.1, -0.27, 0.31), (0, -0.27, 0.18), (-0.1, -0.27, 0.31), (0, -0.27, 0.44)], 0.012).ball((0, -0.265, 0.31), 0.035, "#f0d0ff")
    R.build("Rune", glow(), root, voxel=0.007)
    C = Sculpt("#7a1830", k=0.01).slab((0, 0, 0.62), (0.7, 0.68, 0.025), r=0.008)
    C.slab((0, -0.335, 0.56), (0.7, 0.025, 0.13), r=0.008)
    for i in range(9):
        C.limb([(-0.32 + i * 0.08, -0.335, 0.5), (-0.32 + i * 0.08, -0.335, 0.455)], [0.012, 0.018], GOLD)
    C.build("Cloth", M("cloth"), root, voxel=0.0095)
    G = Sculpt(GOLD, k=0.02).rod((0, 0, 0.63), (0, 0, 0.65), 0.08, edge=0.006).limb([(0, 0, 0.64), (0, 0, 0.72)], 0.02).ball((0, 0, 0.8), (0.09, 0.09, 0.09)).cut_ball((0, 0, 0.88), (0.07, 0.07, 0.06), "#600818", k=0.01)
    G.build("Chalice", M("gold"), root, voxel=0.008)
    W = Sculpt("#e8dcc0", k=0.012)
    for i, (x, h) in enumerate(((-0.72, 0.16), (-0.6, 0.1), (0.62, 0.11), (0.74, 0.17))):
        W.rod((x, -0.05, 0.61), (x, -0.05, 0.61 + h), 0.042, edge=0.01).ball((x, -0.05, 0.62), (0.07, 0.07, 0.02))
        flame(root, x, -0.05, 0.61 + h, 0.07, 0.17, VIOLET, f, seed=i * 2.0)
    W.build("Wax", M("wax"), root, voxel=0.009)


def banner(root, king=False):
    h = 2.05 if king else 1.75
    base, trim = ("#1c3c9c", GOLD) if king else ("#5a1c8c", GOLD)
    n, m = 90, 150
    X, Z = np.meshgrid(np.linspace(-0.42, 0.42, n), np.linspace(0, 1, m))
    tail = (0.2 * (1 - np.abs(X) / 0.42)) if not king else 0.2 * np.abs(X) / 0.42 + 0.03
    if not king:
        tail = tail + 0.05 * np.abs(np.sin(X * 30))
    zz = h - 0.09 - Z * (h - 0.32) - tail * Z ** 6
    fold = np.sin(X * 15 + 1.2 * Z) * (0.25 + 0.75 * Z)
    V = np.stack([X * (1 - 0.05 * Z), 0.045 * fold, zz], -1).reshape(-1, 3)
    c = np.broadcast_to(rgb(base), (m, n, 3)) * (1 - 0.38 * np.clip(fold, 0, 1) + 0.35 * np.clip(-fold, 0, 1))[..., None]

    def ink(mask, col):
        c[mask] = (rgb(col) * (1 - 0.3 * np.clip(fold, 0, 1) + 0.25 * np.clip(-fold, 0, 1))[..., None])[mask]
    y = (0.56 - Z) * (h - 0.32)                          # emblem coordinates
    r = np.hypot(X, y - 0.2)
    ink((np.abs(X) > 0.36) | (Z < 0.03) | (Z > 0.955), trim)
    if king:
        u = y - 0.16
        crown = (np.abs(X) < 0.24) & (u > -0.16) & (u < -0.05 + 0.22 * np.abs(np.abs(((X / 0.12) % 2) - 1)))
        ink(crown, GOLD)
        ink((np.abs(X) < 0.24) & (np.abs(u + 0.1) < 0.018), "#8c5818")
        for x0 in (-0.12, 0, 0.12):
            ink(np.hypot(X - x0, u + 0.03) < 0.022, "#58e0ff")
        for k in range(6):
            t = k * math.pi / 3
            d = np.abs(-math.sin(t) * X + math.cos(t) * (y + 0.32))
            ink((d < 0.013) & (np.hypot(X, y + 0.32) < 0.17), "#bfe8ff")
    else:
        ink(np.abs(r - 0.18) < 0.026, trim)
        ink((np.abs(X) < 0.022) & (y < 0.38) & (y > -0.42), trim)
        ink((np.abs(np.abs(X) - (-y - 0.2) * 0.8) < 0.022) & (y < -0.2) & (y > -0.42), trim)
        ink((np.abs(np.abs(X) - 0.11) < 0.05) & (np.abs(y - 0.2) < 0.018), trim)
        ink(np.hypot(X, (y - 0.2) * 1.5) < 0.055, "#ff70ff")
    idx = np.arange(n * m).reshape(m, n)
    Q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("Banner")
    me.from_pydata(V.tolist(), [], Q[:, ::-1].tolist())
    me.polygons.foreach_set("use_smooth", np.ones(len(Q), bool))
    me.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate([np.clip(c, 0, 1).reshape(-1, 3), np.ones((n * m, 1))], 1).astype(np.float32).ravel())
    ob = bpy.data.objects.new("Banner", me)
    me.materials.append(M("cloth"))
    L.link(ob)
    ob.parent = root
    S = Sculpt(GOLD, k=0.01).limb([(-0.46, -0.01, h - 0.06), (0.46, -0.01, h - 0.06)], 0.032)
    S.both(lambda s: S.ball((s * 0.47, -0.01, h - 0.06), 0.055))
    for i in range(6):
        S.limb(arc(0.045, 0, 360, h - 0.06, 12, plane="xy"), 0.001)
    S.build("Rod", M("gold"), root, voxel=0.011)


def cart(root):
    S = Sculpt("#80502c", k=0.006)
    for i in range(4):
        S.slab((0, -0.3, 0.4 + i * 0.085), (1.32, 0.05, 0.078), rgb("#80502c") * (0.8 + 0.12 * ((i * 3) % 4)), r=0.01)
    S.slab((0, 0, 0.38), (1.36, 0.6, 0.06), r=0.01).slab((0, 0.3, 0.52), (1.32, 0.05, 0.34), "#5c3818", r=0.01)
    for x in (-0.62, -0.2, 0.2, 0.62):
        S.slab((x, -0.335, 0.53), (0.07, 0.04, 0.4), "#a06c3c", r=0.01)
    S.limb([(0.66, -0.1, 0.42), (0.95, -0.1, 0.3), (1.1, -0.1, 0.2)], [0.035, 0.03, 0.03], "#a06c3c")
    S.build("Box", M("wood"), root, voxel=0.0115)
    S = Sculpt("#6a4024", k=0.008)
    for x in (-0.42, 0.42):
        y = -0.4
        S.limb([(x + math.cos(a) * 0.25, y, 0.28 + math.sin(a) * 0.25) for a in np.linspace(0, 6.283, 36)], 0.032)
        S.rod((x, y - 0.05, 0.28), (x, y + 0.05, 0.28), 0.065, "#8a5830", edge=0.01)
        for a in range(8):
            t = a * math.pi / 4 + 0.2
            S.limb([(x, y, 0.28), (x + math.cos(t) * 0.24, y, 0.28 + math.sin(t) * 0.24)], 0.02, "#8a5830")
    S.build("Wheels", M("wood"), root, voxel=0.0095)
    S = Sculpt(IRON, k=0.004)
    for x in (-0.42, 0.42):
        S.limb([(x + math.cos(a) * 0.278, -0.4, 0.28 + math.sin(a) * 0.278) for a in np.linspace(0, 6.283, 36)], 0.014).rod((x, -0.47, 0.28), (x, -0.44, 0.28), 0.028)
    S.build("Tyres", M("iron"), root, voxel=0.009)
    S = Sculpt("#a88450", k=0.05)
    for x, z, r in ((-0.4, 0.78, 0.2), (0.0, 0.82, 0.24), (0.38, 0.78, 0.2)):
        S.ball((x, 0, z), (r, 0.26, r * 0.85))
        S.limb(arc(r * 0.3, 0, 360, z + r * 0.75, 10), 0.02, "#6c4c24", k=0.01)
    S.build("Sacks", M("cloth"), root, voxel=0.013)
    for i, (x, z) in enumerate(((-0.4, 0.94), (0.0, 1.01), (0.38, 0.94))):
        snow_on(root, [(x - 0.13, -0.04, z - 0.03), (x + 0.13, -0.04, z - 0.03)], 0.1, i, 0.06)
    snow_on(root, [(-0.62, -0.31, 0.73), (0.62, -0.31, 0.73)], 0.04, 8, 0.05)


def coffin(root):
    def outline_(w, z0, z1, zs):
        return [(-w * 0.55, z0), (w * 0.55, z0), (w, zs), (w * 0.52, z1), (-w * 0.52, z1), (-w, zs)]
    wood = M("wood")
    S = Sculpt("#6c3c24", k=0.01)
    P = outline_(0.4, 0.0, 1.72, 1.2)
    inner = Sculpt("#6c3c24", k=0.004)
    for i in range(6):
        t = (i - 2.5) * 0.13
        top = 1.72 - max(0, abs(t) - 0.2) * 2.6
        bottom = max(0, (abs(t) - 0.21) * 5.5)
        inner.slab((t, 0, (top + bottom) / 2), (0.124, 0.16, top - bottom), rgb("#6c3c24") * (0.75 + 0.13 * ((i * 5) % 4)), r=0.01)
    inner.build("Lid", wood, root, voxel=0.0115)
    for a, b in zip(P, P[1:] + P[:1]):
        S.limb([(a[0], -0.05, a[1]), (b[0], -0.05, b[1])], 0.045, "#8a5430")
    S.build("Frame", wood, root, voxel=0.0115)
    G = Sculpt(GOLD, k=0.012).limb([(0, -0.11, 0.55), (0, -0.11, 1.42)], 0.028).limb([(-0.17, -0.11, 1.16), (0.17, -0.11, 1.16)], 0.028).ball((0, -0.11, 1.16), 0.06)
    G.both(lambda s: G.ball((s * 0.18, -0.11, 1.16), 0.04)).ball((0, -0.11, 1.43), 0.04).ball((0, -0.11, 0.54), 0.04)
    for x, z in P:
        G.ball((x * 0.97, -0.1, z), 0.028)
    G.build("Cross", M("gold"), root, voxel=0.01)
    S = Sculpt(BONE)
    skull(S, (0, -0.14, 1.16), 0.085)
    S.build("Skull", M("bone"), root, voxel=0.007)


def crystal_shards(root, spec, colours, voxel=0.012, mat_="ice"):
    """Faceted shards: (x, y, radius, height, lean x, lean y, sides)."""
    for i, (x, y, r, h, lx, ly, n) in enumerate(spec):
        me = bpy.data.meshes.new("Shard")
        V, C = [], []
        for z, k in ((0, 0.72), (h * 0.72, 1.0)):
            for a in range(n):
                t = a * 2 * math.pi / n + i * 0.7
                V.append((x + math.cos(t) * r * k + lx * z / h, y + math.sin(t) * r * k + ly * z / h, z))
                C.append(rgb(colours[0]) if z == 0 else rgb(colours[1]))
        V.append((x + lx * 1.05, y + ly, h))
        C.append(rgb(colours[2]))
        Q = [(a, (a + 1) % n, n + (a + 1) % n, n + a) for a in range(n)] + [(n + a, n + (a + 1) % n, 2 * n) for a in range(n)]
        me.from_pydata(V, [], Q)
        me.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.array([[*c, 1] for c in C], np.float32).ravel())
        ob = bpy.data.objects.new("Shard", me)
        me.materials.append(M(mat_))
        L.link(ob)
        ob.parent = root
        b = ob.modifiers.new("Bevel", "BEVEL")
        b.width, b.segments = r * 0.09, 1


ICE = ("#1c6cb0", "#48c0ec", "#e8fcff")


def crystal(root):
    crystal_shards(root, [(0, 0, 0.17, 1.0, 0.03, 0, 6), (-0.2, 0.02, 0.13, 0.66, -0.12, 0, 6), (0.22, 0.02, 0.14, 0.74, 0.1, 0, 6), (-0.09, -0.16, 0.11, 0.5, -0.05, -0.05, 5), (0.13, -0.17, 0.1, 0.42, 0.06, -0.06, 5), (-0.31, -0.06, 0.08, 0.34, -0.1, -0.02, 5), (0.33, -0.06, 0.08, 0.36, 0.1, 0, 5)], ICE)
    S = Sculpt("#3c4656", k=0.05).ball((0, 0, 0.02), (0.42, 0.3, 0.08)).ball((-0.3, -0.12, 0.03), (0.13, 0.1, 0.07)).ball((0.28, -0.14, 0.03), (0.15, 0.1, 0.08))
    S.build("Rock", M("stone"), root, voxel=0.013, noise=0.012, noise_scale=22)
    L.point_light("Inner", (0, -0.5, 0.5), (0.4, 0.9, 1.0), 6, 0.1)


def explosive(root, f):
    crystal_shards(root, [(-0.27, 0.03, 0.16, 0.82, -0.08, 0, 6), (0.27, 0.03, 0.16, 0.86, 0.08, 0, 6), (0, 0.14, 0.2, 1.3, 0, 0, 6), (-0.4, -0.05, 0.1, 0.46, -0.09, 0, 5), (0.41, -0.05, 0.1, 0.5, 0.08, 0, 5), (-0.17, -0.24, 0.1, 0.34, -0.05, -0.05, 5), (0.18, -0.24, 0.1, 0.32, 0.05, -0.05, 5)], ("#2a5c9c", "#60b0e8", "#eafaff"))
    S = Sculpt("#2c323e", k=0.05).ball((0, 0, 0.03), (0.52, 0.36, 0.1))
    S.build("Rock", M("stone"), root, voxel=0.014, noise=0.012, noise_scale=20)
    p = 1.0 + 0.16 * f
    C = Sculpt("#ff7a10", k=0.03).ball((0, -0.16, 0.6), (0.19 * p, 0.12, 0.21 * p)).ball((0, -0.24, 0.6), (0.13 * p, 0.09, 0.145 * p), "#ffd040").ball((0, -0.3, 0.6), (0.07 * p, 0.05, 0.08 * p), "#fff6d0")
    for a, ln in ((20, 0.3), (75, 0.42), (125, 0.36), (165, 0.3), (215, 0.36), (262, 0.4), (318, 0.38)):
        t = math.radians(a)
        d = Vector((math.cos(t), 0, math.sin(t)))
        q = Vector((-d.z, 0, d.x))
        o = Vector((0, -0.17, 0.6))
        C.limb([o + d * 0.14, o + d * (ln * 0.62) + q * 0.035, o + d * ln - q * 0.02 + Vector((0, 0.04, 0))], [0.03, 0.02, 0.006], "#ff9a20", k=0.01)
    C.build("Core", glow(), root, voxel=0.0095)
    S = Sculpt(IRON, k=0.01).limb([(-0.36, -0.1, 0.24), (0, -0.3, 0.2), (0.36, -0.1, 0.24)], 0.03).limb([(-0.3, -0.12, 0.96), (0, -0.1, 0.99), (0.3, -0.12, 0.96)], 0.001)
    S.build("Band", M("iron"), root, voxel=0.011)
    L.point_light("Core", (0, -0.55, 0.6), (1.0, 0.5, 0.1), 10 * p, 0.1)


def stalagmite(root):
    crystal_shards(root, [(0, 0.03, 0.17, 1.3, 0.02, 0, 7), (0.22, 0, 0.12, 0.8, 0.05, 0, 6), (-0.2, 0, 0.13, 0.62, -0.04, 0, 6), (0.08, -0.16, 0.11, 0.48, 0.0, -0.03, 6), (-0.1, -0.17, 0.09, 0.34, -0.03, -0.03, 5), (0.31, -0.08, 0.07, 0.36, 0.03, 0, 5)], ("#4a88c4", "#8cc8ee", "#f4fdff"))
    S = Sculpt("#a8d4f0", k=0.06).ball((0, 0, 0.02), (0.4, 0.26, 0.09)).ball((-0.22, -0.12, 0.04), 0.1).ball((0.2, -0.14, 0.04), 0.11)
    S.build("Foot", M("ice"), root, voxel=0.014)


def icepillar(root):
    S = Sculpt("#8cc4ec", k=0.012).rod((0, 0, 0.1), (0, 0, 2.2), 0.19, edge=0.01)
    for a in range(12):
        t = a * math.pi / 6
        S.cut_limb([(math.cos(t) * 0.2, math.sin(t) * 0.2, 0.2), (math.cos(t) * 0.2, math.sin(t) * 0.2, 2.1)], 0.032, "#4c88c0", k=0.012)
    for a, b in (((-0.1, -0.17, 1.6), (0.04, -0.19, 1.2)), ((0.04, -0.19, 1.2), (-0.02, -0.19, 0.9)), ((0.14, -0.14, 0.8), (0.03, -0.19, 0.5))):
        S.cut_limb([a, b], 0.01, "#f0fcff", k=0.006)
    S.build("Shaft", M("ice"), root, voxel=0.0125)
    G = Sculpt(GOLD, k=0.012)
    for z0, z1, r0, r1 in ((0, 0.07, 0.29, 0.29), (0.07, 0.15, 0.26, 0.215), (2.14, 2.22, 0.215, 0.26), (2.22, 2.29, 0.29, 0.29)):
        G.rod((0, 0, z0), (0, 0, z1), r0, r1=r1, edge=0.012)
    G.build("Caps", M("gold"), root, voxel=0.012)
    crystal_shards(root, [(0, 0, 0.17, 0.5, 0, 0, 6), (-0.14, -0.02, 0.09, 0.28, -0.04, 0, 5), (0.14, -0.02, 0.09, 0.3, 0.04, 0, 5)], ICE)
    for ob in bpy.context.scene.objects:
        if ob.name.startswith("Shard"):
            ob.location.z = 2.28


def tree(root, snow):
    rng = np.random.default_rng(21 if snow else 7)
    S = Sculpt("#4c382e", k=0.03)
    caps = []

    def branch(p, d, ln, r, depth):
        pts, rad = [Vector(p)], [r]
        for i in range(4):
            d = (d + Vector((rng.uniform(-0.28, 0.28), rng.uniform(-0.12, 0.12), rng.uniform(-0.04, 0.2)))).normalized()
            pts.append(pts[-1] + d * ln / 4)
            rad.append(r * (1 - 0.17 * (i + 1)))
        S.limb([tuple(q) for q in pts], rad, k=r * 0.6)
        if d.z < 0.85:
            caps.append(([tuple(q + Vector((0, 0, rr * 0.7))) for q, rr in zip(pts[1:], rad[1:])], max(0.012, rad[2] * 0.62)))
        if depth:
            for s in (-1, 1):
                e = pts[rng.integers(2, 4)] if s < 0 else pts[-1]
                branch(e, Vector((s * rng.uniform(0.6, 1.0), rng.uniform(-0.25, 0.25), rng.uniform(0.35, 0.8))).normalized(), ln * rng.uniform(0.58, 0.74), r * 0.52, depth - 1)
    S.limb([(0, 0, 0), (0.02, 0, 0.3), (-0.03, 0, 0.62), (0.01, 0, 0.9)], [0.12, 0.085, 0.075, 0.065])
    for a in range(6):
        t = a * 1.05 + 0.2
        S.limb([(math.cos(t) * 0.05, math.sin(t) * 0.05, 0.14), (math.cos(t) * 0.16, math.sin(t) * 0.12, 0.03), (math.cos(t) * 0.26, math.sin(t) * 0.18, 0.0)], [0.05, 0.035, 0.012])
    for a in range(7):
        t = a * 0.9
        S.cut_limb([(math.cos(t) * 0.1, math.sin(t) * 0.1, 0.1), (math.cos(t + 0.4) * 0.085, math.sin(t + 0.4) * 0.085, 0.5), (math.cos(t + 0.7) * 0.075, math.sin(t + 0.7) * 0.075, 0.85)], 0.01, "#241812", k=0.012)
    S.cut_ball((0.0, -0.09, 0.52), (0.035, 0.04, 0.055), "#120a08", k=0.02)
    for d, z, ln in ((Vector((-0.7, 0, 0.6)), 0.72, 0.42), (Vector((0.75, 0.05, 0.6)), 0.8, 0.42), (Vector((-0.2, 0, 1)), 0.88, 0.45), (Vector((0.3, -0.1, 0.9)), 0.88, 0.4)):
        branch((0, 0, z), d.normalized(), ln, 0.05, 2)
    S.build("Tree", M("wood"), root, voxel=0.0105)
    if snow:
        W = Sculpt(SNOW, k=0.012)
        for pts, r in caps:
            W.limb(pts, r)
        W.build("SnowB", M("snow"), root, voxel=0.0095)
        snow_on(root, [(-0.24, -0.05, 0.02), (0.24, -0.05, 0.02)], 0.09, 2, 0)


def pine(root, seed):
    S = Sculpt("#5c3c28", k=0.02).limb([(0, 0, 0), (0, 0, 0.4)], [0.075, 0.06])
    S.build("Trunk", M("wood"), root, voxel=0.013)
    rng = np.random.default_rng(seed)
    G, W = Sculpt("#1f5a44", k=0.02), Sculpt(SNOW, k=0.02)
    tiers = 7
    for i in range(tiers):
        u = i / (tiers - 1)
        z, r = 0.3 + u * 1.12, 0.52 * (1 - u) ** 0.85 + 0.07
        n = int(15 - 7 * u)
        for a in range(n):
            t = a * 2 * math.pi / n + i * 0.7 + rng.uniform(-0.12, 0.12)
            rr = r * rng.uniform(0.84, 1.1)
            c, s = math.cos(t), math.sin(t)
            tip = (c * rr, s * rr, z - 0.1 - 0.05 * (1 - u) + rng.uniform(-0.02, 0.02))
            G.limb([(0, 0, z + 0.13), (c * rr * 0.55, s * rr * 0.55, z + 0.04), tip], [0.055 - 0.028 * u, 0.052 - 0.022 * u, 0.012], rgb("#1f5a44") * rng.uniform(0.75, 1.35), k=0.018)
            if rng.random() < 0.85:
                W.limb([(c * rr * 0.4, s * rr * 0.4, z + 0.105), (c * rr * 0.72, s * rr * 0.72, z + 0.035), (tip[0] * 0.98, tip[1] * 0.98, tip[2] + 0.025)], [0.02, 0.034 - 0.01 * u, 0.012])
    G.limb([(0, 0, 1.45), (0, 0, 1.72)], [0.03, 0.004])
    W.limb([(-0.012, -0.02, 1.52), (0, -0.01, 1.72)], [0.02, 0.008])
    G.build("Needles", M("leaf"), root, voxel=0.0125)
    W.build("SnowP", M("snow"), root, voxel=0.0115)
    snow_on(root, [(-0.2, -0.05, 0.0), (0.2, -0.05, 0.0)], 0.08, seed, 0)


def fence(root):
    S = Sculpt("#74482a", k=0.008)
    rng = np.random.default_rng(6)
    xs = np.linspace(-1.12, 1.12, 8)
    for i, x in enumerate(xs):
        h = 0.72 + rng.uniform(-0.04, 0.05)
        S.slab((x, -0.03, h / 2), (0.15, 0.07, h), rgb("#74482a") * rng.uniform(0.75, 1.2), r=0.014, rot=(0, rng.uniform(-3, 3), 0))
        S.limb([(x, -0.03, h - 0.02), (x, -0.03, h + 0.07)], [0.055, 0.008], k=0.02)
        for z in (0.24, 0.54):
            S.ball((x, -0.075, z), 0.017, "#aab0bc", k=0.002)
    for z in (0.24, 0.54):
        S.slab((0, 0.04, z), (2.5, 0.06, 0.1), "#8c5a34", r=0.012)
    S.build("Fence", M("wood"), root, voxel=0.0125)
    for i, x in enumerate(xs):
        snow_on(root, [(x - 0.045, -0.03, 0.77), (x + 0.045, -0.03, 0.77)], 0.055, i + 3, 0.06)
    for a, b in zip(xs[:-1], xs[1:]):
        snow_on(root, [(a + 0.1, 0.03, 0.6), (b - 0.1, 0.03, 0.6)], 0.032, int(a * 9) + 30, 0.03)


def gravestone(root, snow=False):
    S = Sculpt("#6a6678", k=0.02).slab((0, 0, 0.4), (0.64, 0.18, 0.74), r=0.03).rod((0, -0.09, 0.74), (0, 0.09, 0.74), 0.32, edge=0.02).slab((0, 0, 0.05), (0.8, 0.32, 0.12), "#575364", r=0.02)
    S.cut_rod((0, -0.16, 0.74), (0, -0.075, 0.74), 0.255, "#565266").cut_slab((0, -0.12, 0.45), (0.51, 0.09, 0.6), "#565266", r=0.01)
    S.limb([(0, -0.08, 0.5), (0, -0.08, 0.9)], 0.038, "#7c788c", k=0.01).limb([(-0.13, -0.08, 0.77), (0.13, -0.08, 0.77)], 0.038, "#7c788c", k=0.01)
    for z, w in ((0.4, 0.17), (0.33, 0.13), (0.26, 0.16)):
        for x in np.arange(-w, w, 0.05):
            S.cut_limb([(x, -0.085, z), (x + 0.03, -0.085, z)], 0.011, "#2c2836", k=0.004)
    S.cut_limb([(0.32, -0.1, 0.85), (0.2, -0.1, 0.72), (0.24, -0.1, 0.6), (0.14, -0.09, 0.5)], 0.011, "#2c2836", k=0.006).cut_ball((-0.33, -0.05, 0.6), (0.05, 0.1, 0.07), k=0.02)
    for x, z in ((-0.27, 0.2), (-0.24, 0.27), (0.28, 0.16), (-0.29, 0.13)):
        S.paint((x, -0.1, z), 0.06, "#4c6a4a", soft=0.04)
    S.build("Stone", M("stone"), root, voxel=0.0095)
    if snow:
        snow_on(root, arc(0.32, 158, 22, 0.76, 12, plane="xz"), 0.075, 5, 0.09)
        snow_on(root, [(-0.36, -0.1, 0.1), (0.36, -0.1, 0.1)], 0.07, 6, 0.02)


def lamppost(root, f):
    S = Sculpt("#444c5c", k=0.02).rod((0, 0, 0), (0, 0, 0.1), 0.15, r1=0.11, edge=0.015).limb([(0, 0, 0.08), (0, 0, 0.3), (0, 0, 1.95)], [0.08, 0.045, 0.036], k=0.03)
    for z in (0.32, 0.95, 1.75):
        S.ball((0, 0, z), (0.065, 0.065, 0.032), GOLD, k=0.006)
    S.both(lambda s: S.limb([(0, 0, 1.68), (s * 0.12, 0, 1.76), (s * 0.13, 0, 1.88), (s * 0.05, 0, 1.94)], 0.015))
    S.slab((0, 0, 1.97), (0.27, 0.27, 0.035), r=0.008).slab((0, 0, 2.35), (0.33, 0.33, 0.035), r=0.008).limb([(0, 0, 2.36), (0, 0, 2.48)], [0.15, 0.03], k=0.02).ball((0, 0, 2.52), 0.03, GOLD)
    for x in (-0.11, 0.11):
        for y in (-0.11, 0.11):
            S.limb([(x, y, 1.97), (x * 1.15, y * 1.15, 2.35)], 0.014)
    S.build("Post", M("iron"), root, voxel=0.0105)
    G = Sculpt("#ffb030" if f == 0 else "#ffc850", k=0.02).slab((0, 0, 2.16), (0.2, 0.2, 0.34), r=0.02).paint((0, -0.12, 2.14), (0.075, 0.05, 0.12), "#fff2b8" if f == 0 else "#fffbe0", soft=0.06)
    G.build("Glass", glow(), root, voxel=0.0095)
    snow_on(root, [(-0.12, -0.02, 2.4), (0, -0.02, 2.49), (0.12, -0.02, 2.4)], 0.06, 3, 0.05)
    snow_on(root, [(-0.12, -0.03, 0.08), (0.12, -0.03, 0.08)], 0.055, 4, 0.02)
    L.point_light("Lamp", (0, -0.4, 2.1), (1.0, 0.7, 0.3), 5, 0.1)


def mushroom(root, f):
    k = 1.0 + 0.25 * f
    S = Sculpt("#c8d8dc", k=0.03)
    C = Sculpt("#20b89c", k=0.02)
    E = Sculpt("#a8fff0", k=0.004)
    for x, y, h, r, lean in ((-0.24, 0, 0.5, 0.25, -0.05), (0.2, 0.05, 0.72, 0.33, 0.06), (0.0, -0.16, 0.26, 0.15, 0.0), (0.42, -0.1, 0.22, 0.12, 0.03), (-0.42, -0.1, 0.18, 0.1, -0.02)):
        S.limb([(x, y, 0), (x + lean * 0.4, y, h * 0.5), (x + lean, y, h)], [r * 0.34, r * 0.24, r * 0.28])
        S.rod((x + lean, y, h * 0.8), (x + lean, y, h * 0.84), r * 0.34, r1=r * 0.42, edge=0.01, k=0.02)
        C.ball((x + lean, y, h), (r, r * 0.95, r * 0.72)).cut_ball((x + lean, y, h - r * 0.42), (r * 1.1, r * 1.05, r * 0.55), "#a0f0dc", k=0.02)
        for a in range(9):
            t = a * 0.7 + x * 5
            q = 0.35 + 0.4 * ((a * 3) % 4) / 4
            E.ball((x + lean + math.cos(t) * r * q, y - abs(math.sin(t)) * r * q, h + r * 0.72 * math.sqrt(max(0.05, 1 - q * q))), r * 0.09 * k)
    S.build("Stems", M("bone"), root, voxel=0.0095)
    C.build("Caps", M("wax"), root, voxel=0.0095)
    E.build("Spots", glow(), root, voxel=0.0075)
    L.point_light("Spores", (0, -0.4, 0.25), (0.2, 1.0, 0.8), 3.5 * k * k, 0.1)


def rune_stone(root, on):
    S = Sculpt("#4c5a6c", k=0.03).slab((0, 0, 0.6), (0.62, 0.22, 1.1), r=0.05).ball((0, 0, 1.15), (0.31, 0.11, 0.33)).slab((0, 0, 0.05), (0.8, 0.36, 0.13), "#3c4858", r=0.03)
    line = [[(0, 1.3), (0.15, 1.02), (0, 0.76), (-0.15, 1.02), (0, 1.3)], [(-0.2, 0.86), (0.2, 0.86)], [(-0.2, 0.86), (0, 0.5), (0.2, 0.86)], [(0, 0.76), (0, 0.2)], [(-0.1, 0.38), (0, 0.28), (0.1, 0.38)]]
    G = Sculpt("#58f4ff", k=0.004)
    for ln in line:
        p = [(x, -0.115, z) for x, z in ln]
        S.cut_limb(p, 0.026, "#18222e" if not on else "#1c5a70", k=0.008)
        G.limb([(x, -0.105, z) for x, z in ln], 0.015, "#c8ffff")
    S.cut_limb([(0.31, -0.1, 1.1), (0.2, -0.12, 0.98), (0.26, -0.12, 0.8)], 0.01, "#202a36", k=0.006).cut_ball((-0.32, -0.08, 0.55), (0.05, 0.08, 0.09), k=0.02)
    S.build("Stone", M("stone"), root, voxel=0.0105)
    if on:
        G.ball((0, -0.12, 1.02), 0.036, "#ffffff")
        G.build("Rune", glow(), root, voxel=0.0075)
        L.point_light("RuneL", (0, -0.45, 0.9), (0.2, 0.9, 1.0), 9, 0.1)


def secret_rune(root, on):
    S = Sculpt(GOLD if on else "#4c3a68", k=0.015)
    z0 = 0.5
    S.limb(arc(0.44, 0, 360, z0, 48, plane="xz"), 0.045).limb(arc(0.34, 0, 360, z0, 40, plane="xz"), 0.016)
    for a in range(12):
        t = a * math.pi / 6
        S.ball((math.cos(t) * 0.44, -0.035, z0 + math.sin(t) * 0.44), 0.024, "#ffe8a0" if on else "#7c5cb0", k=0.004)
    S.build("Ring", M("gold" if on else "stone"), root, voxel=0.0085)
    G = Sculpt("#ffcf50" if on else "#7a44c0", k=0.012)
    G.limb([(0, 0, z0 - 0.33), (0, 0, z0 + 0.33)], 0.026)
    for s in (-1, 1):
        G.limb([(0, 0, z0 + 0.03), (s * 0.13, 0, z0 + 0.1), (s * 0.25, 0, z0 + 0.22)], 0.022).limb([(0, 0, z0 - 0.03), (s * 0.13, 0, z0 - 0.1), (s * 0.25, 0, z0 - 0.22)], 0.022)
    G.limb([(-0.17, 0, z0), (0.17, 0, z0)], 0.018).ball((0, -0.03, z0), 0.06, "#fffbe0" if on else "#a878f0")
    G.build("Sign", glow(), root, voxel=0.0085)
    if on:
        L.point_light("SignL", (0, -0.5, 0.5), (1.0, 0.8, 0.3), 4, 0.1)


def snowman(root):
    S = Sculpt(SNOW, k=0.05).ball((0, 0, 0.3), (0.34, 0.32, 0.31)).ball((0, 0, 0.72), (0.235, 0.225, 0.22))
    S.build("Body", M("snow"), root, voxel=0.0115, noise=0.006, noise_scale=16)
    S = Sculpt("#20242c", k=0.008).rod((0, 0, 0.9), (0, 0, 0.925), 0.24, edge=0.008).rod((0, 0, 0.92), (0, 0, 1.15), 0.155, r1=0.17, edge=0.015).rod((0, 0, 0.925), (0, 0, 0.975), 0.166, "#b02028")
    S.both(lambda s: S.ball((s * 0.08, -0.21, 0.78), 0.028))
    for i in range(5):
        S.ball(((i - 2) * 0.045, -0.212, 0.655 + abs(i - 2) * 0.016), 0.014)
    for z in (0.42, 0.32, 0.21):
        S.ball((0, -0.325, z), 0.027)
    S.build("Coal", M("cloth"), root, voxel=0.0085)
    S = Sculpt("#ff8020", k=0.01).limb([(0, -0.2, 0.72), (0.03, -0.42, 0.7)], [0.038, 0.006])
    S.limb([(0, -0.2, 0.72), (0.12, -0.36, 0.7)], [0.036, 0.008])
    S.build("Nose", M("wax"), root, voxel=0.007)
    S = Sculpt("#c02430", k=0.015).limb(arc(0.2, 0, 360, 0.54, 30), 0.045).limb([(0.1, -0.2, 0.53), (0.14, -0.31, 0.38), (0.15, -0.33, 0.26)], [0.045, 0.045, 0.05])
    for i in range(3):
        S.paint((0.14, -0.33, 0.3 + i * 0.07), (0.08, 0.08, 0.014), "#f4e4c0", soft=0.006)
    S.build("Scarf", M("cloth"), root, voxel=0.0085)
    S = Sculpt("#5a3c28", k=0.01)
    S.both(lambda s: S.limb([(s * 0.18, 0, 0.55), (s * 0.36, -0.04, 0.66), (s * 0.47, -0.05, 0.8)], [0.017, 0.014, 0.008]).limb([(s * 0.38, -0.04, 0.68), (s * 0.5, -0.05, 0.7)], [0.012, 0.005]))
    S.build("Arms", M("wood"), root, voxel=0.0075)


def stall(root):
    S = Sculpt("#7c4c2a", k=0.008)
    for i in range(8):
        S.slab((-0.86 + i * 0.246, -0.3, 0.33), (0.236, 0.06, 0.66), rgb("#7c4c2a") * (0.78 + 0.13 * ((i * 5) % 4)), r=0.012)
    S.slab((0, -0.12, 0.69), (2.05, 0.56, 0.06), "#a06c3e", r=0.015)
    for x in (-0.95, 0.95):
        S.limb([(x, -0.3, 0), (x, -0.3, 1.4)], 0.05, "#8c5a34").limb([(x, 0.35, 0), (x, 0.35, 1.55)], 0.05, "#5c3a20")
    S.slab((0, 0.34, 0.95), (1.9, 0.04, 0.6), "#3c2414", r=0.01)
    S.build("Counter", M("wood"), root, voxel=0.0135)
    A = Sculpt("#c42c34", k=0.004)
    n = 9
    for i in range(n):
        x, w = (i - (n - 1) / 2) * 0.262, 0.256
        c = "#c42c34" if i % 2 == 0 else "#efe4d0"
        A.slab((x, 0.0, 1.55), (w, 0.96, 0.04), c, r=0.008, rot=(20, 0, 0))
        A.slab((x, -0.46, 1.33), (w, 0.035, 0.13), c, r=0.008).rod((x, -0.477, 1.27), (x, -0.443, 1.27), w / 2, c, edge=0.006)
    A.build("Awning", M("cloth"), root, voxel=0.0125)
    G = Sculpt("#8a5c34", k=0.008)
    F_ = Sculpt("#d83828", k=0.008)
    rng = np.random.default_rng(3)
    for i, c in enumerate(("#d83828", "#e8b030", "#5c9c3c", "#e07028")):
        x = -0.66 + i * 0.44
        G.slab((x, -0.18, 0.78), (0.36, 0.3, 0.12), r=0.012).cut_slab((x, -0.18, 0.85), (0.3, 0.24, 0.1), r=0.01)
        for j in range(11):
            F_.ball((x + rng.uniform(-0.12, 0.12), -0.18 + rng.uniform(-0.09, 0.09), 0.85 + rng.uniform(0, 0.07)), 0.048, rgb(c) * rng.uniform(0.75, 1.2))
    G.build("Boxes", M("wood"), root, voxel=0.0105)
    F_.build("Fruit", M("wax"), root, voxel=0.0095)
    for j, (y, z) in enumerate(((-0.34, 1.46), (-0.1, 1.55), (0.15, 1.64), (0.36, 1.71))):
        snow_on(root, [(-1.1, y, z), (1.1, y, z)], 0.085, j + 3, 0.05 if j == 0 else 0)
    H = Sculpt("#ffc050").ball((0.62, -0.42, 1.08), (0.055, 0.055, 0.075), "#ffd878").ball((-0.62, -0.42, 1.08), (0.055, 0.055, 0.075), "#ffd878")
    H.build("Lamps", glow(), root, voxel=0.0095)
    S = Sculpt(IRON, k=0.005)
    S.both(lambda s: S.limb([(s * 0.62, -0.42, 1.14), (s * 0.62, -0.42, 1.25)], 0.01).rod((s * 0.62, -0.42, 1.14), (s * 0.62, -0.42, 1.17), 0.045, edge=0.005))
    S.build("Hooks", M("iron"), root, voxel=0.0095)
    L.point_light("StallL", (0, -0.7, 1.05), (1.0, 0.7, 0.35), 8, 0.2)


def statue(root, snow):
    c = "#8c98ac" if snow else "#585064"
    S = Sculpt(c, k=0.03).slab((0, 0, 0.12), (0.72, 0.6, 0.24), r=0.025).slab((0, 0, 0.29), (0.6, 0.5, 0.12), r=0.025)
    S.cut_slab((0, -0.31, 0.12), (0.46, 0.04, 0.12), "#3c3848", r=0.01)
    # robed guardian: robe, breastplate, pauldrons, hooded helmet, hands on a spear
    S.limb([(0, 0, 0.36), (0, 0, 0.8), (0, 0, 1.15)], [0.25, 0.19, 0.17], k=0.06)
    for a in range(11):
        t = a * 2 * math.pi / 11
        S.cut_limb([(math.cos(t) * 0.265, math.sin(t) * 0.265, 0.36), (math.cos(t) * 0.2, math.sin(t) * 0.2, 0.85)], [0.03, 0.01], k=0.03)
    S.ball((0, -0.02, 1.2), (0.215, 0.16, 0.19)).limb(arc(0.185, 0, 360, 1.0, 24), 0.024, k=0.01)
    S.both(lambda s: S.ball((s * 0.235, 0, 1.33), (0.115, 0.115, 0.09)).limb([(s * 0.15, 0, 1.4), (s * 0.34, 0, 1.36)], 0.018, k=0.01))
    S.limb([(-0.25, 0, 1.3), (-0.29, -0.06, 1.08), (-0.13, -0.2, 0.96)], [0.075, 0.065, 0.05]).limb([(0.25, 0, 1.3), (0.33, -0.08, 1.12), (0.27, -0.24, 1.16)], [0.075, 0.065, 0.05])
    S.ball((0, 0, 1.58), (0.135, 0.145, 0.17)).limb([(0, 0.02, 1.72), (0, 0.05, 1.82)], [0.06, 0.012]).cut_ball((0, -0.125, 1.55), (0.085, 0.07, 0.115), "#17141c", k=0.015)
    S.limb([(-0.09, -0.11, 1.66), (0, -0.155, 1.64), (0.09, -0.11, 1.66)], 0.02, k=0.01)
    S.limb([(0.27, -0.26, 0.36), (0.27, -0.26, 1.98)], 0.024, k=0.005).limb([(0.27, -0.26, 1.96), (0.27, -0.26, 2.08), (0.27, -0.26, 2.32)], [0.02, 0.062, 0.004], k=0.01).ball((0.27, -0.26, 1.15), 0.055, k=0.02)
    S.ball((-0.13, -0.19, 0.78), (0.15, 0.045, 0.22), k=0.01).limb([(-0.13, -0.24, 0.62), (-0.13, -0.245, 0.94)], 0.014, k=0.005)
    S.cut_limb([(-0.1, -0.16, 1.28), (0.02, -0.18, 1.18), (0.0, -0.17, 1.06)], 0.009, "#2c2834", k=0.006)
    S.build("Guardian", M("stone"), root, voxel=0.0105)
    E = Sculpt("#58e8ff" if snow else "#c060ff")
    E.both(lambda s: E.ball((s * 0.04, -0.125, 1.57), (0.02, 0.012, 0.011)))
    E.build("Eyes", glow(), root, voxel=0.005)
    if snow:
        snow_on(root, [(-0.32, 0, 1.4), (-0.18, 0, 1.43)], 0.06, 1, 0.05)
        snow_on(root, [(0.18, 0, 1.43), (0.32, 0, 1.4)], 0.06, 2, 0.05)
        snow_on(root, [(-0.05, -0.02, 1.7), (0.05, -0.02, 1.7)], 0.04, 3, 0.03)
        snow_on(root, [(-0.3, -0.26, 0.26), (0.3, -0.26, 0.26)], 0.055, 4, 0.05)


def well(root):
    S = Sculpt("#7a8494", k=0.006)
    rng = np.random.default_rng(8)
    for row in range(5):
        for a in range(13):
            t = (a + 0.5 * (row % 2)) * 2 * math.pi / 13
            S.ball((math.cos(t) * 0.47, math.sin(t) * 0.42, 0.08 + row * 0.125), (0.13, 0.13, 0.075), rgb("#7a8494") * rng.uniform(0.65, 1.2), k=0.008)
    S.build("Ring", M("stone"), root, voxel=0.0125)
    S = Sculpt("#7c4c2a", k=0.008)
    S.both(lambda s: S.limb([(s * 0.5, 0, 0.3), (s * 0.5, 0, 1.38)], 0.045))
    S.limb([(-0.56, 0, 1.08), (0.6, 0, 1.08)], 0.05, "#8c5a34").limb([(0.6, 0, 1.08), (0.68, 0, 1.08), (0.68, -0.02, 0.92), (0.76, -0.02, 0.92)], 0.018)
    for y0, y1 in ((-0.36, 0), (0.36, 0)):
        for i in range(9):
            S.slab(((i - 4) * 0.158, (y0 + y1) / 2, 1.44), (0.15, 0.48, 0.035), rgb("#94383a") * (0.75 + 0.14 * ((i * 5) % 4)), r=0.008, rot=(40 if y0 < 0 else -40, 0, 0))
    S.rod((0.0, 0, 0.62), (0.0, 0, 0.78), 0.085, r1=0.105, edge=0.008, bore=0.0)
    S.build("Frame", M("wood"), root, voxel=0.0115)
    R = Sculpt("#c8a870", k=0.004).limb([(0, 0, 0.8), (0, 0, 1.06)], 0.013)
    for i in range(7):
        R.limb(arc(0.055, 0, 360, 0, 10), 0.0005)
        R.rod((-0.1 + i * 0.03, 0, 1.08), (-0.078 + i * 0.03, 0, 1.08), 0.064, edge=0.004)
    R.build("Rope", M("cloth"), root, voxel=0.0085)
    I = Sculpt(IRON, k=0.004).limb(arc(0.1, 0, 180, 0.77, 12, plane="xz"), 0.01).limb(arc(0.1, 0, 360, 0.74, 20), 0.012)
    I.build("Handle", M("iron"), root, voxel=0.0075)
    for j, (y, z) in enumerate(((-0.3, 1.36), (-0.17, 1.48), (-0.03, 1.6))):
        snow_on(root, [(-0.66, y, z), (0.66, y, z)], 0.075, j + 12, 0.06 if j == 0 else 0)
    snow_on(root, arc(0.5, 200, 340, 0.62, 12), 0.07, 20, 0.07)


def window(root, f):
    S = Sculpt("#74482a", k=0.008)
    S.both(lambda s: S.slab((s * 0.42, 0, 0.62), (0.16, 0.18, 1.24), r=0.02))
    S.slab((0, 0, 1.2), (1.06, 0.22, 0.14), "#8c5a34", r=0.02).slab((0, -0.03, 0.06), (1.06, 0.28, 0.13), "#8c5a34", r=0.02)
    S.slab((0, -0.01, 0.62), (0.06, 0.11, 1.1), r=0.01).slab((0, -0.01, 0.66), (0.76, 0.11, 0.06), r=0.01)
    S.both(lambda s: [S.ball((s * 0.42, -0.095, z), 0.022, "#a8aebc", k=0.003) for z in (0.2, 0.62, 1.04)])
    S.build("Frame", M("wood"), root, voxel=0.0105)
    G = Sculpt("#ff9c30" if f == 0 else "#ffb040", k=0.01).slab((0, 0.05, 0.62), (0.76, 0.04, 1.1), r=0.005)
    G.paint((0.05, 0.02, 0.4), (0.3, 0.2, 0.32), "#ffe890" if f == 0 else "#fff0b0", soft=0.2)
    for s in (-1, 1):
        G.paint((s * 0.36, 0.02, 0.75), (0.12, 0.1, 0.55), "#a83c20", soft=0.03)
    for i in range(9):
        G.paint_line([(-0.4, 0.02, 0.1 + i * 0.14), (-0.2 + i * 0.03, 0.02, 0.1 + i * 0.12)], 0.0005, "#c86820")
    G.build("Glass", glow(), root, voxel=0.0095)
    snow_on(root, [(-0.48, -0.08, 0.14), (0.48, -0.08, 0.14)], 0.075, 3, 0.07)
    snow_on(root, [(-0.48, -0.04, 1.28), (0.48, -0.04, 1.28)], 0.06, 5, 0.05)


ITEMS = {}
for _f in range(3):
    ITEMS.update({f"Torch_{_f}": lambda r, f=_f: torch(r, f, FIRE), f"TorchV_{_f}": lambda r, f=_f: torch(r, f, VIOLET), f"SkullTorch_{_f}": lambda r, f=_f: skulltorch(r, f),
                  f"Brazier_{_f}": lambda r, f=_f: brazier(r, f), f"Candelabra_{_f}": lambda r, f=_f: candelabra(r, f), f"AltarDark_{_f}": lambda r, f=_f: altar(r, f)})
for _f in range(2):
    ITEMS.update({f"Candles_{_f}": lambda r, f=_f: candles(r, f), f"ExplosiveCrystal_{_f}": lambda r, f=_f: explosive(r, f), f"LampPost_{_f}": lambda r, f=_f: lamppost(r, f),
                  f"Mushroom_{_f}": lambda r, f=_f: mushroom(r, f), f"Window_Lit_{_f}": lambda r, f=_f: window(r, f)})
ITEMS.update({"Banner": banner, "BannerKing": lambda r: banner(r, True), "Barrel": barrel, "Barrel_Snow": lambda r: barrel(r, True), "BonePile": bones, "Cage": cage, "Cart": cart,
              "Chains": chains, "Coffin": coffin, "Crate": crate, "Crate_Snow": lambda r: crate(r, True), "Crystal": crystal, "DeadTree": lambda r: tree(r, False), "DeadTree_Snow": lambda r: tree(r, True),
              "Fence": fence, "Gravestone": gravestone, "Gravestone_Snow": lambda r: gravestone(r, True), "IcePillar": icepillar, "Pine_Snow": lambda r: pine(r, 1), "Pine_Snow2": lambda r: pine(r, 5),
              "Rune_Off": lambda r: rune_stone(r, False), "Rune_On": lambda r: rune_stone(r, True), "SecretRune_Off": lambda r: secret_rune(r, False), "SecretRune_On": lambda r: secret_rune(r, True),
              "Skulls": skulls, "Snowman": snowman, "Stalagmite": stalagmite, "Stall": stall, "Statue_Dark": lambda r: statue(r, False), "Statue_Snow": lambda r: statue(r, True), "Well": well})
FLAT = ("Banner", "BannerKing", "SecretRune_Off", "SecretRune_On", "Window_Lit_0", "Window_Lit_1", "Coffin", "Chains")


def main(only=None):
    for name, fn in ITEMS.items():
        if only and name not in only:
            continue
        L.fresh_scene("CI_Decor")
        fn(L.empty("Root"))
        sc = bpy.context.scene
        bpy.context.view_layer.update()
        tilt = 3 if name in FLAT else 13
        pts = np.array([ob.matrix_world @ Vector(c) for ob in sc.objects if ob.type == "MESH" for c in ob.bound_box])
        t = math.radians(tilt)
        up = pts[:, 2] * math.cos(t) + pts[:, 1] * math.sin(t)      # height on the picture
        w, h = np.ptp(pts[:, 0]) * 1.06, np.ptp(up) * 1.06
        cx, cu = (pts[:, 0].max() + pts[:, 0].min()) / 2, (up.max() + up.min()) / 2
        cam = L.camera("Front", (0, 0, 0), (90 - tilt, 0, 0), ortho=max(w, h))
        cam.location = Vector((cx, 0, 0)) + Vector((0, math.sin(t), math.cos(t))) * cu + Vector((0, -math.cos(t), math.sin(t))) * 6
        L.sun("Key", (50, 0, -35), (1.0, 0.95, 0.88), 3.6)
        L.sun("Rim", (-60, 0, 25), (0.55, 0.8, 1.0), 3.6)
        bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
        bg.inputs[0].default_value = (0.4, 0.47, 0.6, 1.0)
        bg.inputs[1].default_value = 0.75
        L.use_cycles(sc, 40)
        s = 1100 / max(w, h)
        L.render(os.path.join(OUT, f"T_{name}.png"), int(w * s), int(h * s))
    print("[CI] decor")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
