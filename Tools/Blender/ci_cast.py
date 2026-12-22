"""Cold Inferno - the cast, v0.11: every enemy and boss sculpted with a real face, muscles, hands and layered costume.

Each builder returns (Puppet, info) like before; ci_enemies.py owns the puppet, the poses, the gore and the sheets.
Sizes, joints and silhouettes match v0.10, so hit boxes, body scales and flipbook timings keep working.
Front is -Y, +X is the character's left, units are metres.
"""
import math
import random

import bpy
import numpy as np

import ci_lib as L
import ci_sculpt as X
from ci_sculpt import Sculpt, cloth, painted, rgb

E = None        # set by ci_enemies: Puppet, shared materials, gore


def mats():
    """Shared painted surfaces (created on demand: a fresh scene may have dropped them)."""
    return dict(
        flesh=painted("Flesh", rough=0.5, grain=0.3, scale=34, bump=0.35, edge=0.3),
        hide=painted("Hide", rough=0.62, grain=0.4, scale=26, bump=0.55, edge=0.4),
        bone=painted("Bone", rough=0.55, grain=0.3, scale=40, bump=0.4, edge=0.55),
        cloth=painted("Cloth", rough=0.92, grain=0.22, scale=70, bump=0.35, edge=0.3, sheen=0.25),
        leather=painted("Leather", rough=0.6, grain=0.35, scale=40, bump=0.5, edge=0.5),
        plate=painted("Plate", rough=0.36, metal=0.55, grain=0.3, scale=22, bump=0.18, edge=0.95),
        gold=painted("Gold", rough=0.3, metal=0.7, grain=0.25, scale=36, bump=0.25, edge=0.9),
        stone=painted("Stone", rough=0.9, grain=0.45, scale=12, bump=0.9, edge=0.7),
        ice=painted("Ice", rough=0.12, grain=0.25, scale=14, bump=0.3, edge=0.8),
        fur=painted("Fur", rough=0.95, grain=0.3, scale=50, bump=0.2, edge=0.2, sheen=0.4),
    )


# ------------------------------------------------------------------ mesh helpers
def _mesh(name, V, Q, C, material, parent, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(V).tolist(), [], [list(map(int, q)) for q in Q])
    at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    C = np.clip(np.asarray(C, np.float32), 0, 1)
    at.data.foreach_set("color", np.concatenate([C, np.ones((len(C), 1), np.float32)], 1).ravel())
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.update()
    ob = bpy.data.objects.new(name, me)
    me.materials.append(material)
    L.link(ob)
    if parent:
        ob.parent = parent
    return ob


def spikes(name, items, material, parent, sides=5, tip=1.25, base=0.7):
    """Many cones in one mesh: teeth, fur, icicles, beards. items: (base point, tip point, radius, colour)."""
    V, Q, C = [], [], []
    for a, b, r, c in items:
        a, b, c = np.array(a, float), np.array(b, float), rgb(c)
        d = b - a
        d /= max(np.linalg.norm(d), 1e-9)
        u = np.cross(d, (0.3, 0.9, 0.2))
        u /= np.linalg.norm(u)
        v = np.cross(d, u)
        n = len(V)
        for i in range(sides):
            t = 2 * math.pi * i / sides
            V.append(a + r * (math.cos(t) * u + math.sin(t) * v))
            C.append(c * base)
        V.append(b)
        C.append(c * tip)
        for i in range(sides):
            Q.append((n + i, n + (i + 1) % sides, n + sides))
    return _mesh(name, V, Q, C, material, parent)


def fur(name, ring, material, parent, seed=0, count=90, length=0.12, r=0.03, col="#c8ccd8", down=0.7, out=0.7):
    """Shaggy collar. ring(t) -> (point, outward) for t in 0..1."""
    rng = random.Random(seed)
    items = []
    for i in range(count):
        p, o = ring((i + rng.random() * 0.8) / count)
        p, o = np.array(p, float), np.array(o, float)
        q = p + np.array((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * r * 0.9
        ln = length * rng.uniform(0.65, 1.2)
        tipp = q + (o * out + np.array((rng.uniform(-0.3, 0.3), rng.uniform(-0.2, 0.2), -down))) * ln
        items.append((q - o * r * 0.5, tipp, r * rng.uniform(0.8, 1.2), rgb(col) * rng.uniform(0.65, 1.1)))
    return spikes(name, items, material, parent, sides=5)


def oval(rx, ry, z, tilt=0.0, a0=0.0, a1=360.0, cy=0.0):
    """Ring function for fur(): an ellipse around the neck; tilt lowers the front."""
    def f(t):
        a = math.radians(a0 + (a1 - a0) * t)
        c, s = math.cos(a), math.sin(a)
        return (c * rx, cy + s * ry, z + tilt * s), (c, s, 0)
    return f


def panel(name, w0, w1, top, bot, material, parent, col, border="#c89a3c", motif=None, mcol="#e8c060", tatter=0.0, seed=0, bow=0.02,
          bw=0.14, x=0.0, x1=None):
    """A hanging embroidered strip from top (y, z) to bot (y, z): gold border and a repeating motif painted in."""
    rng = random.Random(seed)
    nx, nz = 57, 170
    V, C, Q = [], [], []
    h = abs(top[1] - bot[1])
    x1 = x if x1 is None else x1
    rag = [rng.random() for _ in range(nx)]
    for j in range(nz):
        t = j / (nz - 1)
        w = w0 + (w1 - w0) * t
        for i in range(nx):
            u = i / (nx - 1) * 2 - 1
            y = top[0] + (bot[0] - top[0]) * t + bow * u * u + 0.012 * math.sin(t * 9 + u * 2) * t
            z = top[1] + (bot[1] - top[1]) * t + tatter * rag[i] * max(0, t - 0.8) * 5
            V.append((x + (x1 - x) * t + u * w / 2, y, z))
            c = rgb(col) * (0.85 + 0.25 * math.cos(u * 5 + t * 3))
            if abs(u) > 1 - bw or t > 1 - bw * w / h * 0.6:
                c = rgb(border) * (0.8 + 0.3 * math.cos(j * 0.66))
            elif motif:
                period = h / max(1, round(h / (w * 1.25)))
                v = ((t * h) % period) / period * 2 - 1
                if {"cross": (abs(u) < 0.13 and abs(v) < 0.72) or (abs(v + 0.2) < 0.13 and abs(u) < 0.5),
                    "diamond": 0.38 < abs(u) + abs(v) < 0.62 or abs(u) + abs(v) < 0.16,
                    "rune": (abs(u) < 0.1 and abs(v) < 0.72) or (abs(v + 0.72 - abs(u) * 0.9) < 0.15 and abs(u) < 0.55) or (abs(v - 0.35 + u * 0.5) < 0.1 and abs(u) < 0.4),
                    "moon": (u * u + v * v < 0.3 and (u - 0.22) ** 2 + (v - 0.1) ** 2 > 0.2)}[motif]:
                    c = rgb(mcol)
            C.append(c)
    for j in range(nz - 1):
        for i in range(nx - 1):
            a = j * nx + i
            Q.append((a, a + nx, a + nx + 1, a + 1))
    ob = _mesh(name, V, Q, C, material, parent, smooth=True)
    ob.modifiers.new("T", "SOLIDIFY").thickness = 0.012
    return ob


def hand(p, side, s, material, col, size=1.0, claw=None, claw_len=0.05, curl=0.35, spread=1.0, thick=1.0, nail=None, fingers=4, voxel=0.0055):
    """A hand with jointed fingers hanging from the wrist, back of the hand to the front. Returns the sculpt's object."""
    S = Sculpt(col, k=0.012 * size)
    z = size
    S.limb([(0, 0, 0.03 * z), (0, 0, -0.03 * z)], [0.034 * z * thick, 0.036 * z * thick])
    S.ball((0, 0, -0.055 * z), (0.047 * z * thick, 0.026 * z * thick, 0.05 * z))
    tips = []
    for f in range(fingers):
        u = (f - (fingers - 1) / 2) / max(1, (fingers - 1) / 2)
        x0 = u * 0.036 * z * thick
        ln = (0.062 - 0.012 * abs(u - 0.15)) * z
        a = (x0, -0.006 * z, -0.092 * z)
        b = (x0 + u * 0.012 * z * spread, -(0.008 + 0.03 * curl) * z, -0.092 * z - ln * 0.62)
        c = (x0 + u * 0.018 * z * spread, (0.0 - 0.012 * curl) * z, -0.092 * z - ln * (1.35 - 0.45 * curl))
        r = 0.0125 * z * thick
        S.limb([a, b, c], [r * 1.15, r, r * 0.8], k=0.006 * z)
        S.ball(a, r * 1.35, k=0.01 * z)                       # knuckles
        S.paint(b, r * 1.2, rgb(col) * 0.72, soft=0.006 * z)
        if nail:
            S.paint(c, r * 0.95, nail, soft=0.004 * z)
        tips.append((c, b))
    t0, t1, t2 = (-s * 0.034 * z * thick, -0.012 * z, -0.045 * z), (-s * 0.062 * z, -0.032 * z, -0.082 * z), (-s * 0.058 * z, -0.04 * z, -0.118 * z)
    S.limb([t0, t1, t2], [0.017 * z * thick, 0.0135 * z * thick, 0.0105 * z * thick], k=0.012 * z)
    tips.append((t2, t1))
    ob = S.build(f"{p.name}_Hand{s}", material, p.j["hand" + side], voxel=voxel * max(1.0, z * 0.8))
    if claw:
        items = []
        for c, b in tips:
            d = np.array(c) - np.array(b)
            d /= np.linalg.norm(d)
            items.append((np.array(c) - d * 0.004, np.array(c) + d * claw_len * z + np.array((0, 0.012, 0)) * z, 0.0125 * z * thick, claw))
        spikes(f"{p.name}_Claws{s}", items, mats()["bone"], p.j["hand" + side], sides=6)
    return ob


def arm(p, side, material, col, r=(0.075, 0.085, 0.06, 0.066, 0.038), dark=None, extra=None, voxel=0.007, veins=None, delt=1.0):
    """Shoulder, biceps, triceps and forearm on the two arm joints. r: shoulder, biceps, elbow, forearm, wrist."""
    s = 1 if side == "L" else -1
    ua, fa = p.dims["upper_arm"], p.dims["forearm"]
    dark = rgb(col) * 0.55 if dark is None else rgb(dark)
    S = Sculpt(col, k=0.025)
    S.limb([(0, 0, 0.0), (0, 0, -ua)], [r[0] * 0.8, r[2] * 0.86])
    S.ball((s * 0.02, -0.01, -0.02), (r[0] * 1.15 * delt, r[0] * 1.1, r[0] * 1.45))
    S.ball((-s * 0.008, -0.028, -ua * 0.52), (r[1] * 0.8, r[1] * 0.78, ua * 0.3))
    S.ball((s * 0.03, 0.02, -ua * 0.5), (r[1] * 0.7, r[1] * 0.8, ua * 0.34))
    S.ball((0, 0, -ua), r[2] * 0.95)
    S.paint_line([(s * 0.02, -r[1] * 1.0, -ua * 0.26), (-s * 0.03, -r[1] * 0.9, -ua * 0.36)], 0.01, dark, 0.024)
    S.paint_line([(s * r[1] * 0.45, -r[1] * 0.75, -ua * 0.3), (s * r[1] * 0.3, -r[1] * 0.7, -ua * 0.85)], 0.008, dark, 0.022)
    if extra:
        extra(S, s, ua)
    S.build(f"{p.name}_UpperArm{s}", material, p.j["shoulder" + side], voxel=voxel)
    S = Sculpt(col, k=0.02)
    S.limb([(0, 0, 0.0), (0, 0, -fa)], [r[2] * 0.9, r[4]])
    S.ball((s * 0.014, -0.008, -fa * 0.26), (r[3] * 0.92, r[3] * 0.86, fa * 0.3))
    S.ball((-s * 0.016, -0.014, -fa * 0.32), (r[3] * 0.72, r[3] * 0.74, fa * 0.32))
    S.paint_line([(0, -r[3], -fa * 0.1), (s * 0.004, -r[4] * 1.1, -fa * 0.85)], 0.007, dark, 0.018)
    if veins:
        for k in range(3):
            S.paint_line([((k - 1) * 0.025, -r[3] * 0.95, -fa * 0.15), ((k - 1) * 0.012 + 0.012, -r[4] * 1.1, -fa * 0.5), ((k - 1) * 0.015, -r[4], -fa * 0.95)],
                         0.0022, veins, 0.006)
    S.build(f"{p.name}_ForeArm{s}", material, p.j["elbow" + side], voxel=voxel)


def sleeve(p, side, col, material, r=(0.09, 0.1, 0.11, 0.15), hem="#8a7a3a", seed=0, cut=1.0, folds=7, tatter=0.0):
    """Upper sleeve and a wide lower sleeve with folds; cut < 1 shows the forearm."""
    s = 1 if side == "L" else -1
    ua, fa = p.dims["upper_arm"], p.dims["forearm"]
    cloth(f"{p.name}_SleeveU{s}", [(0.02, 0.085), (r[0] * 0.8, 0.065), (r[0], 0.0), (r[1], -ua * 0.6), (r[1] * 0.95, -ua - 0.03)], material, p.j["shoulder" + side], folds=folds,
          depth=0.1, seed=seed, color=col, cols=72, rows=24)
    cloth(f"{p.name}_SleeveL{s}", [(r[1] * 0.75, 0.05), (r[1], 0.0), (r[2], -fa * cut * 0.5), (r[3], -fa * cut)], material, p.j["elbow" + side],
          folds=folds, depth=0.16, seed=seed + 1, color=col, hem=hem, cols=72, rows=26, hem_w=0.16, tatter=tatter)
    # dark lining so the wide cuff does not look hollow
    p.cone("elbow" + side, f"Lining{s}", r[3] * 0.86, r[2] * 0.8, 0.02, E.SHADOW, (0, 0, -fa * cut + 0.045), verts=16)


def strap(p, joint, name, pts, w, col, material, thick=0.022, buckle=None):
    S = Sculpt(col, k=0.004)
    S.limb(pts, [w] * len(pts))
    ob = S.build(f"{p.name}_{name}", material, p.j[joint], voxel=max(0.005, w * 0.3))
    if buckle:
        p.block(joint, name + "_Buckle", (w * 2.8, thick, w * 2.8), E.GOLD, buckle, bevel=0.004)
    return ob


def underside(p, r, z, col, material):
    """Closes a robe from below, so a fallen body shows cloth and not a black hole."""
    return cloth(f"{p.name}_Underside", [(0.02, z + 0.13), (r * 0.5, z + 0.11), (r * 0.93, z + 0.03)], material, p.j["pelvis"], folds=13, depth=0.1, seed=99, color=rgb(col) * 1.7, rows=16)


def eyes(p, joint, glow, x, y, z, r=0.022, scale=(1.35, 0.6, 0.75), tilt=14):
    """Glowing eyes, slanted toward the nose."""
    for s in (-1, 1):
        o = p.ball(joint, f"Eye{s}", r, glow, (s * x, y, z), scale, segs=10)
        o.rotation_euler = (0, math.radians(-s * tilt), 0)


# ------------------------------------------------------------------ 1. Kultist
def kultist():
    m = mats()
    p = E.Puppet("Kultist", hip=0.9, chest=0.34, shoulder=0.22, upper_arm=0.3, forearm=0.28)
    robe, under, trim = "#333a94", "#1a1d50", "#b8943c"
    cloth("Kultist_Under", [(0.2, 0.06), (0.24, -0.1), (0.33, -0.55), (0.42, -0.89)], m["cloth"], p.j["pelvis"], folds=13, depth=0.13, seed=3,
          color=under, tatter=0.05)
    cloth("Kultist_Robe", [(0.215, 0.07), (0.26, -0.08), (0.35, -0.45), (0.43, -0.76)], m["cloth"], p.j["pelvis"], folds=10, depth=0.17, seed=1,
          color=robe, hem=trim, tatter=0.1, arc=300, thick=0.012, hem_w=0.06)
    panel("Kultist_Stole", 0.17, 0.2, (-0.25, 0.02), (-0.45, -0.82), m["cloth"], p.j["pelvis"], "#23275e", trim, "rune", "#8fe6ff", tatter=0.03)
    # torso: a wrapped tunic with crossed leather harness
    cloth("Kultist_Torso", [(0.06, 0.4), (0.17, 0.36), (0.25, 0.26), (0.255, 0.05), (0.22, -0.3)], m["cloth"], p.j["chest"], folds=8, depth=0.1, seed=5,
          color=robe, squash=0.85)
    for s in (-1, 1):
        strap(p, "chest", f"Harness{s}", [(s * 0.2, -0.13, 0.25), (s * 0.06, -0.235, 0.1), (-s * 0.17, -0.17, -0.2)], 0.024, "#5a3820", m["leather"])
    S = Sculpt("#c89a3c", k=0.008)                     # harness clasp: a frost skull
    S.ball((0, -0.25, 0.1), (0.05, 0.022, 0.055)).ball((0, -0.262, 0.112), (0.034, 0.02, 0.034), "#e8dcc0").ball((0, -0.262, 0.078), (0.02, 0.016, 0.02), "#e8dcc0")
    S.both(lambda s: S.cut_ball((s * 0.014, -0.282, 0.112), 0.0095, "#0a0a14"))
    S.build("Kultist_Clasp", m["gold"], p.j["chest"], voxel=0.004)
    # belt, pouches, bone charms, grimoire
    cloth("Kultist_Belt", [(0.235, 0.075), (0.245, 0.04), (0.24, 0.0)], m["leather"], p.j["pelvis"], folds=3, depth=0.02, color="#4a2c18", squash=0.92, rows=6)
    p.block("pelvis", "Buckle", (0.09, 0.03, 0.075), E.GOLD, (0, -0.235, 0.035), bevel=0.008)
    S = Sculpt("#6a4224", k=0.01).slab((-0.17, -0.2, -0.05), (0.1, 0.06, 0.12), r=0.02).slab((-0.17, -0.215, -0.015), (0.108, 0.05, 0.05), "#54331b", r=0.015)
    S.slab((0.2, -0.17, -0.09), (0.14, 0.07, 0.19), "#5a2030", r=0.012, rot=(0, 0, 25)).slab((0.202, -0.205, -0.09), (0.06, 0.02, 0.06), "#c89a3c", r=0.006, rot=(0, 45, 25))
    S.build("Kultist_Pouches", m["leather"], p.j["pelvis"], voxel=0.006)
    spikes("Kultist_Charms", [((x, -0.25, -0.0), (x + 0.01, -0.28, -0.13 - 0.03 * (i % 2)), 0.014, "#d8ccb0") for i, x in enumerate((-0.09, -0.06, 0.07, 0.1))],
           m["bone"], p.j["pelvis"])
    # fur mantle with hanging ice
    fur("Kultist_Fur", oval(0.25, 0.19, 0.31, 0.05), m["fur"], p.j["chest"], seed=2, count=150, length=0.13, r=0.034, col="#c4cbdc", down=0.75)
    fur("Kultist_Fur2", oval(0.17, 0.13, 0.37, 0.04), m["fur"], p.j["chest"], seed=3, count=90, length=0.1, r=0.03, col="#e4e9f4", down=0.55)
    spikes("Kultist_Ice", [((0.27 * math.cos(a), 0.21 * math.sin(a), 0.2), (0.28 * math.cos(a), 0.22 * math.sin(a), 0.2 - 0.09 - 0.05 * (i % 3)), 0.013, "#9fe4ff")
                           for i, a in enumerate(np.linspace(math.radians(195), math.radians(345), 9))], m["ice"], p.j["chest"], sides=5)
    # the face: gaunt, frostbitten, stitched mouth, under a deep hood
    S = Sculpt("#8ea4c4", k=0.03)
    S.ball((0, 0.0, 0.13), (0.1, 0.115, 0.125)).ball((0, -0.045, 0.045), (0.062, 0.07, 0.06)).ball((0, -0.095, 0.0), (0.032, 0.03, 0.026))
    S.both(lambda s: S.ball((s * 0.058, -0.078, 0.095), (0.032, 0.026, 0.02), rot=(0, s * 25, 0)))          # cheekbones
    S.both(lambda s: S.ball((s * 0.045, -0.1, 0.16), (0.045, 0.02, 0.016), rot=(0, s * -14, 0), k=0.015))   # brow
    S.limb([(0, -0.105, 0.155), (0, -0.142, 0.092)], [0.013, 0.019], k=0.014)                                # nose
    S.both(lambda s: S.cut_ball((s * 0.045, -0.122, 0.128), (0.03, 0.026, 0.021), "#0c1022", k=0.012))
    S.both(lambda s: S.cut_ball((s * 0.062, -0.1, 0.045), (0.022, 0.024, 0.036), "#54688e", k=0.02))
    S.cut_limb([(-0.04, -0.106, 0.036), (0, -0.124, 0.042), (0.04, -0.106, 0.036)], 0.0065, "#2a0c1a", k=0.004)
    S.ball((0, -0.112, 0.052), (0.03, 0.013, 0.007), "#5c6c9c", k=0.006).ball((0, -0.11, 0.028), (0.026, 0.013, 0.008), "#5c6c9c", k=0.006)
    S.paint((0, -0.145, 0.088), 0.016, "#5a5a94", 0.02).paint((0, -0.09, 0.185), (0.02, 0.04, 0.03), "#c8e8ff", 0.02)
    for k in range(4):
        S.paint_line([(-0.03 + k * 0.02, -0.125, 0.056), (-0.03 + k * 0.02, -0.12, 0.022)], 0.0025, "#100c18", 0.003)
    S.build("Kultist_Face", m["flesh"], p.j["head"], voxel=0.0045)
    eyes(p, "head", E.EYE_ICE, 0.046, -0.112, 0.126, 0.017)
    hood(p, m, robe, trim, (0.185, 0.2, 0.225), "#141636")
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        sleeve(p, side, robe, m["cloth"], (0.095, 0.1, 0.115, 0.15), trim, seed=10 + s, cut=0.72)
        S = Sculpt("#b8ab90", k=0.006)                # bandaged forearm
        S.limb([(0, 0, -0.08), (0, 0, -0.29)], [0.05, 0.036])
        for k in range(6):
            z = -0.12 - k * 0.03
            S.limb([(-0.045, -0.02, z), (0, -0.05, z - 0.012), (0.045, -0.02, z + 0.004)], 0.011, "#d8ceb4" if k % 2 else "#a89878")
        S.build(f"Kultist_Wrap{s}", m["cloth"], p.j["elbow" + side], voxel=0.006)
        hand(p, side, s, m["flesh"], "#8ea4c4", size=1.15, claw="#2c3050", claw_len=0.03, curl=1.0 if s > 0 else 0.4, nail="#3c4468")
    # crooked staff: twisted wood, horned head, floating shard
    S = Sculpt("#6e5538", k=0.014)
    S.limb([(0.0, -0.05, -0.45), (0.012, -0.05, -0.1), (-0.008, -0.05, 0.3), (0.012, -0.05, 0.7), (0, -0.05, 1.0)], [0.02, 0.024, 0.022, 0.026, 0.034])
    S.both(lambda s: S.limb([(0, -0.05, 0.98), (s * 0.085, -0.05, 1.06), (s * 0.095, -0.05, 1.18), (s * 0.04, -0.05, 1.29)], [0.028, 0.022, 0.017, 0.006], "#c9b890"))
    for z in (0.0, 0.05, 0.85, 0.9):
        S.limb([(-0.022, -0.06, z), (0.022, -0.06, z + 0.012)], 0.02, "#3c2414", k=0.004)
    S.build("Kultist_Staff", m["leather"], p.j["handL"], voxel=0.008)
    L.cyl("Kultist_Shard", 0.042, 0.13, (0, -0.05, 1.2), material=E.ICE_GLOW, verts=5, radius2=0.0, parent=p.j["handL"], smooth=False)
    L.cyl("Kultist_Shard2", 0.042, 0.09, (0, -0.05, 1.09), (180, 0, 0), material=E.ICE_GLOW, verts=5, radius2=0.0, parent=p.j["handL"], smooth=False)
    p.extra["spell"] = [p.ball("handR", "Spell", 0.11, E.EYE_ICE, (0, -0.12, -0.12), segs=10),
                        p.ball("handR", "Spell_Halo", 0.19, E.ICE, (0, -0.08, -0.12), (1, 0.3, 1), segs=12)]
    E.add_gore(p, 4, seed=2)
    underside(p, 0.42, -0.89, under, m["cloth"])
    return p, dict(cell=(32, 48), rows="enemy", ortho=2.2, hip=0.9, attack="cast")


def hood(p, m, col, trim, size, inner, joint="head", y=0.03, peak=0.12, open_w=0.62, voxel=0.008, rim=True):
    """A deep hood: a hollow shell open at the front, folded cloth rim, drooping peak."""
    w, d, h = size
    S = Sculpt(col, k=0.03)
    S.ball((0, y, 0.13), (w, d, h)).limb([(0, y + 0.05, 0.13 + h * 0.75), (0, y + 0.03, 0.13 + h + peak * 0.7)], [w * 0.5, 0.02], k=0.08)
    S.ball((0, y + 0.02, -0.02), (w * 1.02, d * 0.95, 0.12))
    S.cut_ball((0, y - d * 0.55, 0.11), (w * open_w * 1.12, d * 0.95, h * 0.8), inner, k=0.02)
    for k in range(5):                                  # folds running to the peak
        u = (k - 2) * 0.5
        S.paint_line([(math.sin(u) * w * 1.0, y - math.cos(u) * d * 0.6, 0.0), (math.sin(u) * w * 0.86, y - math.cos(u) * d * 0.75, 0.2),
                      (math.sin(u) * 0.03, y - 0.03, 0.13 + h + 0.02)], 0.004, rgb(col) * 0.5, 0.02)
    S.build(f"{p.name}_Hood", m["cloth"], p.j[joint], voxel=voxel)
    if rim:                                             # embroidered edge around the opening
        pts = []
        for i in range(25):
            a = math.radians(-128 + 256 * i / 24)
            pts.append((math.sin(a) * w * open_w * 1.12, y - d * (0.94 - 0.42 * math.sin(a) ** 2 - 0.2 * max(0, math.cos(a))), 0.11 + math.cos(a) * h * 0.8))
        R = Sculpt(trim, k=0.003).limb(pts, 0.012)
        R.build(f"{p.name}_HoodRim", m["gold"], p.j[joint], voxel=0.006)


# ------------------------------------------------------------------ 2. Kosucu
def kosucu():
    m = mats()
    p = E.Puppet("Kosucu", hip=0.99, spine=0.25, chest=0.3, shoulder=0.24, upper_arm=0.36, forearm=0.36, thigh=0.46, shin=0.48)
    skin, dark, belly, horn = "#4c9440", "#1c4420", "#a8b868", "#d8c8a0"
    # torso: ribcage, pectorals, abs, traps
    S = Sculpt(skin, k=0.035)
    S.ball((0, 0.01, 0.12), (0.215, 0.15, 0.2)).ball((0, 0.02, -0.08), (0.155, 0.115, 0.17))
    S.both(lambda s: S.ball((s * 0.095, -0.105, 0.17), (0.105, 0.055, 0.075), rot=(0, s * 14, 0), k=0.018))
    S.both(lambda s: S.limb([(s * 0.05, 0.02, 0.36), (s * 0.2, 0.02, 0.27)], [0.045, 0.06]))
    S.both(lambda s: S.ball((s * 0.15, -0.04, 0.0), (0.06, 0.08, 0.12), k=0.03))
    for r_ in range(3):
        S.both(lambda s: S.ball((s * 0.043, -0.118 + r_ * 0.006, 0.045 - r_ * 0.072), (0.046, 0.034, 0.037), "#6aa650", k=0.012))
    S.paint_line([(0, -0.17, 0.24), (0, -0.16, -0.17)], 0.008, dark, 0.018)
    S.both(lambda s: S.paint((s * 0.1, -0.15, 0.19), (0.07, 0.04, 0.045), "#72b85c", 0.04))
    S.both(lambda s: S.paint_line([(s * 0.015, -0.17, 0.1), (s * 0.12, -0.16, 0.095), (s * 0.2, -0.1, 0.16)], 0.011, dark, 0.024))
    S.both(lambda s: [S.paint_line([(s * 0.11, -0.15, 0.06 - k * 0.05), (s * 0.18, -0.08, 0.03 - k * 0.05)], 0.008, dark, 0.014) for k in range(3)])
    for k in range(3):                                  # frost-burn claw scars
        S.cut_limb([(-0.15 + k * 0.05, -0.15, 0.26), (-0.06 + k * 0.05, -0.17, 0.11)], 0.012, "#bff4ff", k=0.005)
    S.build("Kosucu_Torso", m["hide"], p.j["chest"], voxel=0.0065)
    S = Sculpt(skin, k=0.03).ball((0, 0, 0.0), (0.16, 0.115, 0.1)).ball((0, 0.0, 0.12), (0.135, 0.1, 0.12))
    S.both(lambda s: S.limb([(s * 0.13, -0.07, 0.08), (s * 0.03, -0.11, -0.06)], [0.025, 0.02]))
    S.build("Kosucu_Hips", m["hide"], p.j["pelvis"], voxel=0.008)
    # head: heavy brow, flat slit nose, wide jaw full of teeth
    S = Sculpt(skin, k=0.03)
    S.ball((0, 0.015, 0.15), (0.115, 0.125, 0.115)).ball((0, -0.05, 0.06), (0.105, 0.09, 0.062)).ball((0, -0.075, 0.012), (0.082, 0.07, 0.036), k=0.02)
    S.both(lambda s: S.limb([(s * 0.012, -0.12, 0.158), (s * 0.085, -0.095, 0.195)], [0.022, 0.026], k=0.018))
    S.both(lambda s: S.ball((s * 0.085, -0.075, 0.095), (0.035, 0.035, 0.026), k=0.02))
    S.ball((0, -0.128, 0.105), (0.03, 0.026, 0.026), k=0.02)
    S.both(lambda s: S.cut_ball((s * 0.013, -0.156, 0.1), (0.006, 0.012, 0.011), "#081008", k=0.004))
    S.both(lambda s: S.cut_ball((s * 0.052, -0.122, 0.143), (0.034, 0.028, 0.021), "#0c1408", k=0.01, rot=(0, -s * 18, 0)))
    S.cut_limb([(-0.082, -0.095, 0.062), (-0.045, -0.145, 0.04), (0, -0.155, 0.036), (0.045, -0.145, 0.04), (0.082, -0.095, 0.062)], [0.01, 0.017, 0.019, 0.017, 0.01],
               "#3a0c10", k=0.006)
    S.both(lambda s: S.limb([(s * 0.105, 0.0, 0.14), (s * 0.19, 0.045, 0.19)], [0.026, 0.006], k=0.02))      # ears
    S.paint((0, 0.0, 0.26), (0.08, 0.1, 0.03), dark, 0.03)
    S.both(lambda s: S.paint_line([(s * 0.03, -0.14, 0.12), (s * 0.075, -0.115, 0.05)], 0.004, dark, 0.012))
    for k in range(3):
        S.paint_line([(-0.02, -0.13, 0.19 + k * 0.016), (0.02, -0.13, 0.19 + k * 0.016)], 0.003, dark, 0.006)
    S.build("Kosucu_Head", m["hide"], p.j["head"], voxel=0.0045)
    teeth = []
    for k in range(9):
        x = -0.064 + k * 0.016
        y = -0.158 + 0.5 * x * x * 12
        big = 1.7 if k in (1, 7) else 1.0
        teeth.append(((x, y, 0.055), (x, y - 0.004, 0.055 - 0.021 * big), 0.0078, "#f0e6c8"))
        teeth.append(((x + 0.008, y + 0.004, 0.016), (x + 0.008, y - 0.002, 0.016 + 0.02 * big), 0.0078, "#e0d2a8"))
    spikes("Kosucu_Teeth", teeth, m["bone"], p.j["head"], sides=5, base=0.9)
    eyes(p, "head", E.EYE_EMBER, 0.052, -0.118, 0.141, 0.017, tilt=20)
    S = Sculpt(horn, k=0.006)
    S.both(lambda s: S.limb([(s * 0.075, -0.02, 0.22), (s * 0.135, -0.03, 0.29), (s * 0.165, -0.035, 0.38), (s * 0.145, -0.05, 0.475)], [0.036, 0.03, 0.021, 0.004]))
    for k in range(6):
        t = k / 6
        S.both(lambda s: S.paint_line([(s * (0.055 + 0.09 * t), -0.07, 0.23 + 0.17 * t), (s * (0.12 + 0.075 * t), -0.06, 0.225 + 0.17 * t)], 0.004, "#7a6844", 0.006))
    S.build("Kosucu_Horns", m["bone"], p.j["head"], voxel=0.006)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        arm(p, side, m["hide"], skin, (0.08, 0.082, 0.058, 0.07, 0.04), dark, voxel=0.007, veins="#2a6028")
        spikes(f"Kosucu_ShoulderSpikes{s}", [((s * (0.0 + k * 0.035), 0, 0.055 - k * 0.02), (s * (0.03 + k * 0.075), -0.01, 0.19 - k * 0.045), 0.027 - k * 0.004, horn)
                                             for k in range(3)], m["bone"], p.j["shoulder" + side], sides=7)
        hand(p, side, s, m["hide"], "#3a7834", size=1.35, claw="#e8dcb4", claw_len=0.06, curl=0.45, spread=1.6, thick=1.05)
        S = Sculpt("#4a505e", k=0.003)                  # broken manacle
        S.limb([(math.cos(a) * 0.05, math.sin(a) * 0.05, 0.035) for a in np.linspace(0, 6.28, 14)], 0.018)
        S.limb([(0, -0.055, 0.035), (0, -0.075, 0.035)], 0.012)
        S.build(f"Kosucu_Manacle{s}", m["plate"], p.j["hand" + side], voxel=0.007)
        E.chain(p, "hand" + side, f"Shackle{s}", (s * 0.03, -0.07, 0.03), (s * 0.006, 0.0, -0.036), 5)
        S = Sculpt(skin, k=0.03)                        # thigh
        S.limb([(0, 0, 0.02), (0, 0, -0.46)], [0.1, 0.058]).ball((s * 0.02, -0.03, -0.17), (0.085, 0.075, 0.19)).ball((-s * 0.04, -0.01, -0.14), (0.055, 0.07, 0.15))
        S.ball((-s * 0.03, -0.05, -0.38), (0.032, 0.03, 0.055)).ball((s * 0.03, -0.045, -0.36), (0.032, 0.03, 0.06))
        S.paint_line([(s * 0.0, -0.1, -0.06), (-s * 0.01, -0.09, -0.38)], 0.004, dark, 0.016)
        S.build(f"Kosucu_Thigh{s}", m["hide"], p.j["hip" + side], voxel=0.008)
        S = Sculpt("#3a7834", k=0.025)                  # shin, kneecap, clawed foot
        S.limb([(0, 0, 0.0), (0, 0.0, -0.46)], [0.056, 0.036]).ball((s * 0.018, 0.022, -0.14), (0.055, 0.058, 0.13)).ball((0, -0.045, 0.0), (0.042, 0.03, 0.05), horn)
        S.limb([(0, -0.045, -0.06), (0, -0.034, -0.4)], [0.014, 0.01], skin)
        S.build(f"Kosucu_Shin{s}", m["hide"], p.j["knee" + side], voxel=0.007)
        S = Sculpt("#2c5c2a", k=0.02).ball((0, -0.02, 0.03), (0.055, 0.075, 0.045))
        for t in range(3):
            S.limb([((t - 1) * 0.028, -0.06, 0.028), ((t - 1) * 0.05, -0.15, 0.016)], [0.026, 0.018])
        S.build(f"Kosucu_Foot{s}", m["hide"], p.j["foot" + side], voxel=0.007)
        spikes(f"Kosucu_Toes{s}", [(((t - 1) * 0.05, -0.155, 0.018), ((t - 1) * 0.058, -0.215, 0.002), 0.016, "#e8dcb4") for t in range(3)], m["bone"], p.j["foot" + side])
    # rag loincloth, rope belt, trophy skull
    panel("Kosucu_Rag", 0.23, 0.17, (-0.13, 0.02), (-0.17, -0.38), m["cloth"], p.j["pelvis"], "#6a3a22", "#4a2616", None, tatter=0.09, seed=4)
    panel("Kosucu_Rag2", 0.15, 0.1, (-0.12, 0.02), (-0.14, -0.28), m["cloth"], p.j["pelvis"], "#54301e", "#3a2014", None, tatter=0.1, seed=6, x=0.12)
    S = Sculpt("#a08850", k=0.004)
    for k in range(2):
        S.limb([(math.cos(a) * 0.168, math.sin(a) * 0.128, 0.035 + k * 0.03 + 0.01 * math.sin(a * 3)) for a in np.linspace(0, 6.28, 20)], 0.015)
    S.build("Kosucu_Rope", m["cloth"], p.j["pelvis"], voxel=0.007)
    small_skull(p, "pelvis", "Trophy", (-0.115, -0.155, -0.02), 0.5, m)
    E.add_gore(p, 4, seed=3)
    return p, dict(cell=(32, 48), rows="enemy", ortho=2.45, hip=0.99)


def small_skull(p, joint, name, at, k, m, col="#dccfae"):
    S = Sculpt(col, k=0.012 * k)
    x, y, z = at
    S.ball((x, y, z + 0.02 * k), (0.075 * k, 0.08 * k, 0.075 * k)).ball((x, y - 0.03 * k, z - 0.05 * k), (0.045 * k, 0.045 * k, 0.035 * k))
    for s in (-1, 1):
        S.cut_ball((x + s * 0.03 * k, y - 0.075 * k, z + 0.012 * k), (0.021 * k, 0.03 * k, 0.022 * k), "#0c0a10", k=0.004)
    S.cut_ball((x, y - 0.085 * k, z - 0.022 * k), (0.009 * k, 0.02 * k, 0.014 * k), "#0c0a10", k=0.003)
    for t in range(4):
        S.paint_line([(x + (t - 1.5) * 0.016 * k, y - 0.09 * k, z - 0.046 * k), (x + (t - 1.5) * 0.016 * k, y - 0.09 * k, z - 0.08 * k)], 0.002 * k, "#2a2018", 0.004 * k)
    return S.build(f"{p.name}_{name}", m["bone"], p.j[joint], voxel=0.007 * k)


# ------------------------------------------------------------------ 3. Bombaci
def bombaci():
    m = mats()
    p = E.Puppet("Bombaci", hip=0.61, spine=0.2, chest=0.28, neck=0.06, shoulder=0.26, upper_arm=0.28, forearm=0.26, hip_w=0.14, thigh=0.28, shin=0.27)
    skin, dark = "#84a8c4", "#3c5470"
    S = Sculpt(skin, k=0.04)
    S.ball((0, 0.02, -0.08), (0.3, 0.26, 0.27)).ball((0, -0.03, -0.12), (0.26, 0.26, 0.21)).ball((0, 0.01, 0.12), (0.26, 0.2, 0.16))
    S.both(lambda s: S.ball((s * 0.11, -0.14, 0.09), (0.11, 0.075, 0.075), k=0.025))
    S.cut_ball((0, -0.292, -0.13), (0.016, 0.02, 0.022), dark, k=0.014)
    S.both(lambda s: S.paint_line([(s * 0.03, -0.24, 0.02), (s * 0.15, -0.2, 0.025), (s * 0.22, -0.12, 0.08)], 0.005, dark, 0.02))
    S.paint_line([(-0.2, -0.19, -0.24), (0, -0.28, -0.29), (0.2, -0.19, -0.24)], 0.006, dark, 0.02)
    for k in range(5):
        S.paint((0.1 - k * 0.055, -0.26, -0.05 - (k % 2) * 0.13), 0.016, "#5a7c9c", 0.008)
    S.build("Bombaci_Body", m["flesh"], p.j["chest"], voxel=0.009)
    # head: bulbous nose, jowls, huge grin
    S = Sculpt(skin, k=0.03)
    S.ball((0, 0.0, 0.13), (0.17, 0.155, 0.14)).ball((0, -0.05, 0.05), (0.155, 0.12, 0.085)).ball((0, -0.09, -0.005), (0.09, 0.07, 0.045), k=0.03)
    S.both(lambda s: S.ball((s * 0.105, -0.09, 0.075), (0.052, 0.05, 0.042), "#a8b8cc", k=0.02))
    S.ball((0, -0.185, 0.1), (0.042, 0.045, 0.036), "#c08aa0", k=0.016)
    S.both(lambda s: S.ball((s * 0.03, -0.168, 0.09), (0.022, 0.024, 0.02), "#a87890", k=0.01))
    S.both(lambda s: S.cut_ball((s * 0.022, -0.2, 0.078), (0.008, 0.012, 0.007), "#2a1420", k=0.004))
    S.both(lambda s: S.cut_ball((s * 0.066, -0.14, 0.15), (0.044, 0.035, 0.03), "#101828", k=0.012))
    S.both(lambda s: S.limb([(s * 0.015, -0.15, 0.178), (s * 0.115, -0.12, 0.205)], [0.016, 0.02], dark, k=0.012))
    S.cut_limb([(-0.115, -0.12, 0.052), (-0.06, -0.168, 0.018), (0, -0.182, 0.01), (0.06, -0.168, 0.018), (0.115, -0.12, 0.052)], [0.012, 0.022, 0.025, 0.022, 0.012],
               "#2a0a14", k=0.006)
    S.both(lambda s: S.limb([(s * 0.15, 0.0, 0.14), (s * 0.24, 0.02, 0.17), (s * 0.33, 0.04, 0.15)], [0.055, 0.045, 0.008], k=0.02))
    S.both(lambda s: S.cut_ball((s * 0.22, -0.028, 0.158), (0.055, 0.025, 0.022), "#5a4a68", k=0.012))
    S.build("Bombaci_Head", m["flesh"], p.j["head"], voxel=0.0055)
    teeth = []
    for k in range(8):
        x = -0.084 + k * 0.024
        y = -0.178 + 5.0 * x * x
        teeth.append(((x, y, 0.036 + 1.8 * x * x), (x + 0.002, y - 0.004, 0.008 + 2.2 * x * x), 0.0135, "#f0e2a8" if k != 5 else "#d8a040"))
        teeth.append(((x + 0.012, y + 0.006, -0.014 + 2 * x * x), (x + 0.012, y, 0.012 + 2.2 * x * x), 0.012, "#e4d498"))
    spikes("Bombaci_Teeth", teeth, m["bone"], p.j["head"], sides=4, base=0.95, tip=1.05)
    eyes(p, "head", E.EYE_ICE, 0.066, -0.136, 0.148, 0.026, (1.1, 0.6, 0.95), tilt=10)
    # flying cap and goggles pushed up on the forehead
    S = Sculpt("#6a4226", k=0.012)
    S.ball((0, 0.02, 0.185), (0.176, 0.165, 0.115)).cut_ball((0, -0.12, 0.08), (0.17, 0.14, 0.115), "#3a2214")
    S.both(lambda s: S.limb([(s * 0.158, -0.015, 0.15), (s * 0.165, -0.03, 0.02)], [0.035, 0.022]))
    S.limb([(math.cos(a) * 0.177, 0.02 + math.sin(a) * 0.166, 0.215) for a in np.linspace(math.radians(180), math.radians(360), 12)], 0.013, "#3a2214")
    S.paint_line([(0, -0.14, 0.24), (0, 0.0, 0.31)], 0.004, "#e8d8a8", 0.004)
    S.build("Bombaci_Cap", m["leather"], p.j["head"], voxel=0.007)
    lens = E.M("BombaciLens", "#ffb050", emit="#ff8a28", strength=2.0)
    for s in (-1, 1):
        L.tube(f"Bombaci_Goggle{s}", 0.052, 0.036, 0.045, (s * 0.062, -0.155, 0.235), (75, 0, 0), material=E.GOLD, parent=p.j["head"])
        p.cone("head", f"Lens{s}", 0.038, 0.038, 0.02, lens, (s * 0.062, -0.165, 0.237), (75, 0, 0), verts=16)
    # leather apron with burn marks, bandolier of frost grenades, tool belt
    cloth("Bombaci_Apron", [(0.262, 0.12), (0.293, 0.0), (0.318, -0.12), (0.305, -0.25), (0.31, -0.42)], m["leather"], p.j["chest"], loc=(0, -0.012, 0), folds=4, depth=0.03,
          color="#7a4a2a", hem="#4a2a16", arc=130, thick=0.012).rotation_euler = (0, 0, math.pi)
    S = Sculpt("#4a2a16", k=0.004)
    S.both(lambda s: S.limb([(s * 0.17, -0.2, 0.12), (s * 0.15, -0.12, 0.24), (s * 0.12, 0.02, 0.28)], 0.022))
    S.limb([(-0.24, -0.16, 0.16), (-0.08, -0.31, 0.02), (0.1, -0.325, -0.1), (0.25, -0.2, -0.22)], 0.026, "#3a2010")
    S.build("Bombaci_Straps", m["leather"], p.j["chest"], voxel=0.008)
    for k in range(4):
        t = (k + 0.5) / 4
        at = (-0.19 + 0.39 * t, -0.27 - 0.085 * math.sin(t * 3.1), 0.12 - 0.29 * t)
        S = Sculpt("#38405a", k=0.004).ball(at, (0.046, 0.046, 0.054)).limb([(at[0], at[1], at[2] + 0.05), (at[0], at[1], at[2] + 0.075)], 0.016, "#c89a3c")
        for a in range(3):
            S.cut_slab((at[0] + (a - 1) * 0.026, at[1] - 0.046, at[2]), (0.004, 0.03, 0.1), "#181c2c")
        S.build(f"Bombaci_Gren{k}", m["plate"], p.j["chest"], voxel=0.006)
        p.ball("chest", f"GrenLight{k}", 0.016, E.ICE_GLOW, (at[0], at[1] - 0.045, at[2]), segs=8)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        arm(p, side, m["flesh"], skin, (0.09, 0.08, 0.062, 0.076, 0.05), dark, voxel=0.008)
        if s > 0:
            S = Sculpt("#565e78", k=0.006).ball((0.03, -0.01, 0.0), (0.125, 0.12, 0.13)).cut_ball((0.0, -0.01, -0.06), (0.115, 0.112, 0.13), "#1c2030").cut_slab((0, 0, -0.14), (0.4, 0.4, 0.14))
            S.limb([(0.03 + math.cos(a) * 0.118, -0.01 + math.sin(a) * 0.112, -0.055) for a in np.linspace(0, 6.28, 20)], 0.012, "#a8783c")
            S.both(lambda q: S.ball((0.03 + q * 0.055, -0.105, 0.03), 0.016, "#d8a850"))
            S.build("Bombaci_Pauldron", m["plate"], p.j["shoulderL"], voxel=0.007)
        else:
            S = Sculpt("#f0f8ff", k=0.003)
            for k in range(3):
                S.limb([(-0.07 + k * 0.03, -0.092, 0.03 - k * 0.012), (-0.05 + k * 0.03, -0.1, -0.05 - k * 0.012)], 0.006)
            S.build("Bombaci_Paint", m["cloth"], p.j["shoulderR"], voxel=0.004)
        S = Sculpt("#5a3820", k=0.006)                  # studded bracer
        S.limb([(0, 0, -0.1), (0, 0, -0.24)], [0.082, 0.068])
        for z in (-0.12, -0.21):
            S.limb([(math.cos(a) * 0.08, math.sin(a) * 0.08, z) for a in np.linspace(3.0, 6.4, 9)], 0.01, "#c89a3c")
        S.build(f"Bombaci_Bracer{s}", m["leather"], p.j["elbow" + side], voxel=0.008)
        hand(p, side, s, m["flesh"], "#6c90ae", size=1.35, curl=0.9, thick=1.45, nail="#c8d8e0", fingers=3, voxel=0.007)
        cloth(f"Bombaci_Trouser{s}", [(0.06, 0.06), (0.125, 0.02), (0.135, -0.12), (0.115, -0.3)], m["cloth"], p.j["hip" + side], folds=6, depth=0.12, seed=20 + s, color="#3c4460",
              cols=60, rows=24)
        cloth(f"Bombaci_Trouser2{s}", [(0.09, 0.05), (0.115, 0.0), (0.11, -0.1), (0.085, -0.16)], m["cloth"], p.j["knee" + side], folds=6, depth=0.12, seed=22 + s, color="#3c4460",
              cols=60, rows=16)
        S = Sculpt("#4a2e1c", k=0.012).limb([(0, 0, -0.12), (0, 0, -0.27)], [0.09, 0.075]).limb([(0, 0, -0.13), (0, 0, -0.14)], 0.098, "#c4cbdc")
        S.ball((0, -0.06, -0.25), (0.085, 0.14, 0.055)).ball((0, -0.15, -0.25), (0.07, 0.055, 0.045), "#6a7488")
        for z in (-0.17, -0.21):
            S.limb([(-0.06, -0.075, z), (0.06, -0.075, z)], 0.009, "#c89a3c")
        S.build(f"Bombaci_Boot{s}", m["leather"], p.j["knee" + side], voxel=0.008)
    # the frost keg on his back: riveted iron bands, pressure gauge, burning fuse
    S = Sculpt("#4a5068", k=0.008).limb([(0.2, 0.3, -0.14), (0.2, 0.3, 0.36)], 0.2)
    for z in (-0.12, 0.1, 0.32):
        S.limb([(0.2 + math.cos(a) * 0.2, 0.3 + math.sin(a) * 0.2, z) for a in np.linspace(0, 6.28, 24)], 0.02, "#a8783c")
    S.build("Bombaci_Keg", m["plate"], p.j["chest"], voxel=0.011)
    for z in (-0.01, 0.21):
        for k in range(5):
            a = math.radians(-150 + k * 30)
            p.block("chest", f"KegGlow{z}{k}", (0.03, 0.03, 0.12), E.ICE_GLOW, (0.2 + math.cos(a) * 0.196, 0.3 + math.sin(a) * 0.196, z), (0, 0, math.degrees(a)), bevel=0.006)
    p.cone("chest", "KegNeck", 0.09, 0.06, 0.09, E.GOLD, (0.2, 0.3, 0.58), verts=14)
    S = Sculpt("#c8b080", k=0.004).limb([(0.2, 0.3, 0.6), (0.23, 0.28, 0.68), (0.3, 0.27, 0.7), (0.33, 0.26, 0.76)], 0.012)
    S.build("Bombaci_Fuse", m["cloth"], p.j["chest"], voxel=0.006)
    p.ball("chest", "Spark", 0.035, E.EYE_EMBER, (0.335, 0.26, 0.78), segs=8)
    for k in range(6):
        a = k * 1.05
        p.cone("chest", f"SparkRay{k}", 0.012, 0.0, 0.08, E.EYE_EMBER, (0.335 + math.cos(a) * 0.055, 0.25, 0.78 + math.sin(a) * 0.055), (0, 90 - math.degrees(a), 0), verts=4)
    p.extra["spell"] = [p.ball("chest", "Charge", 0.45, E.M("BombCharge", "#c8f4ff", emit="#a0f0ff", strength=3.0), (0.05, 0.2, 0.1), segs=14)]
    E.add_gore(p, 4, ichor=True, seed=4, spread=0.9)
    return p, dict(cell=(32, 48), rows="enemy", ortho=1.8, hip=0.61, attack="charge")


# ------------------------------------------------------------------ 4. Golge
def golge():
    m = mats()
    p = E.Puppet("Golge", hip=0.75, chest=0.34, shoulder=0.24, upper_arm=0.36, forearm=0.34)
    col, dark, lace = "#54357c", "#241440", "#9a7ad0"
    for k, (r0, zb, c, sd) in enumerate(((0.34, -0.86, dark, 7), (0.31, -0.7, "#3c2560", 8), (0.285, -0.48, col, 9))):
        cloth(f"Golge_Shroud{k}", [(0.2 + 0.006 * k, 0.07), (0.23 + 0.006 * k, -0.08), (r0 * 0.93 + 0.012 * k, zb * 0.6), (r0 + 0.04 + 0.01 * k, zb)], m["cloth"], p.j["pelvis"], folds=11 - k,
              depth=0.18, seed=sd, color=c, tatter=0.24)
    cloth("Golge_Torso", [(0.05, 0.4), (0.15, 0.36), (0.255, 0.27), (0.25, 0.05), (0.2, -0.3)], m["cloth"], p.j["chest"], folds=9, depth=0.12, seed=4, color=col, squash=0.82)
    # open ribs with a cold heart
    S = Sculpt("#cfc4dc", k=0.006)
    S.limb([(0, -0.232, 0.25), (0, -0.236, 0.0)], [0.016, 0.01])
    for k in range(4):
        z = 0.21 - k * 0.052
        S.both(lambda s: S.limb([(0, -0.236, z), (s * 0.07, -0.25, z + 0.012), (s * (0.145 - k * 0.012), -0.19, z - 0.012)], [0.012, 0.013, 0.007]))
    S.build("Golge_Ribs", m["bone"], p.j["chest"], voxel=0.0055)
    p.ball("chest", "Heart", 0.05, E.EYE_VIOLET, (0.02, -0.2, 0.14), (1, 0.6, 1.2), segs=8)
    # face: a screaming, hollow skull-like mask of skin
    S = Sculpt("#a99cc8", k=0.026)
    S.ball((0, 0.0, 0.15), (0.1, 0.115, 0.115)).ball((0, -0.05, 0.03), (0.058, 0.065, 0.075)).ball((0, -0.075, -0.035), (0.036, 0.034, 0.03))
    S.both(lambda s: S.ball((s * 0.06, -0.078, 0.095), (0.03, 0.026, 0.018), rot=(0, s * 30, 0), k=0.016))
    S.both(lambda s: S.limb([(s * 0.012, -0.112, 0.17), (s * 0.075, -0.085, 0.2)], [0.014, 0.012], k=0.014))
    S.limb([(0, -0.11, 0.16), (0, -0.13, 0.11)], [0.01, 0.012], k=0.012)
    S.both(lambda s: S.cut_ball((s * 0.044, -0.116, 0.143), (0.035, 0.034, 0.03), "#0c0618", k=0.01))
    S.cut_ball((0, -0.125, 0.028), (0.03, 0.05, 0.056), "#0c0416", k=0.01)
    S.both(lambda s: S.cut_ball((s * 0.064, -0.09, 0.03), (0.02, 0.03, 0.045), "#54407c", k=0.02))
    S.both(lambda s: S.cut_ball((s * 0.008, -0.142, 0.1), (0.005, 0.01, 0.01), "#0c0618", k=0.003))
    S.both(lambda s: S.paint_line([(s * 0.046, -0.12, 0.115), (s * 0.05, -0.1, 0.02), (s * 0.04, -0.09, -0.04)], 0.005, "#3a1c60", 0.008))
    S.build("Golge_Face", m["flesh"], p.j["head"], voxel=0.0045)
    spikes("Golge_Teeth", [((x, -0.112, 0.074), (x, -0.118, 0.052), 0.006, "#e4dcf0") for x in np.linspace(-0.02, 0.02, 5)]
           + [((x, -0.104, -0.012), (x, -0.112, 0.01), 0.006, "#cfc4dc") for x in np.linspace(-0.016, 0.016, 4)], m["bone"], p.j["head"], base=0.9)
    eyes(p, "head", E.EYE_VIOLET, 0.044, -0.108, 0.142, 0.017, (1.1, 0.6, 1.0), tilt=18)
    hood(p, m, "#3c2560", lace, (0.19, 0.2, 0.23), "#0e0618", peak=0.2)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        cloth(f"Golge_Sleeve{s}", [(0.02, 0.085), (0.085, 0.06), (0.1, 0.0), (0.105, -0.2), (0.13, -0.42)], m["cloth"], p.j["shoulder" + side], folds=7, depth=0.16, seed=30 + s,
              color=col, tatter=0.12, cols=72, rows=30)
        S = Sculpt("#b8acd0", k=0.012)                  # wasted forearm: two bones under skin
        S.limb([(0, 0, 0.04), (0, 0, -0.03)], [0.04, 0.04]).limb([(-0.014, 0, -0.02), (-0.016, 0, -0.33)], [0.02, 0.016]).limb([(0.016, -0.005, -0.02), (0.012, -0.004, -0.33)], [0.02, 0.014])
        for k in range(3):
            S.limb([(-0.034, -0.02, -0.1 - k * 0.07), (0.034, -0.024, -0.12 - k * 0.07)], 0.011, "#5a4a80")
        S.build(f"Golge_Fore{s}", m["flesh"], p.j["elbow" + side], voxel=0.006)
        hand(p, side, s, m["flesh"], "#b8acd0", size=1.45, claw="#efe8f8", claw_len=0.085, curl=0.25, spread=1.9, thick=0.72, nail="#54407c")
        S = Sculpt("#6a6a88", k=0.003).limb([(math.cos(a) * 0.045, math.sin(a) * 0.045, 0.03) for a in np.linspace(0, 6.28, 14)], 0.015)
        S.build(f"Golge_Cuff{s}", m["plate"], p.j["hand" + side], voxel=0.007)
        E.chain(p, "hand" + side, f"Chain{s}", (s * 0.045, -0.02, 0.0), (s * 0.008, 0.01, -0.042), 8)
    # torn cape points behind the shoulders and a rune halo
    spikes("Golge_Collar", [((math.cos(a) * 0.2, 0.05 + math.sin(a) * 0.12, 0.3), (math.cos(a) * 0.31, 0.06 + math.sin(a) * 0.14, 0.5 - 0.1 * abs(math.cos(a))), 0.026, "#cfc4dc")
                            for a in np.linspace(-0.5, math.pi + 0.5, 9)], m["bone"], p.j["chest"], sides=6)
    rune = E.M("GolgeRune", "#c8a0ff", emit="#9060ff", strength=4.0)
    for k in range(12):
        a = 2 * math.pi * k / 12
        p.block("head", f"Halo{k}", (0.065 if k % 3 else 0.1, 0.015, 0.018), rune, (math.cos(a) * 0.33, 0.16, 0.17 + math.sin(a) * 0.33), (0, -math.degrees(a), 0))
    p.extra["spell"] = [p.ball("chest", "Wail", 0.35, E.M("GolgeWail", "#b080ff", emit="#9060ff", strength=2.0), (0, -0.2, 0.3), (1, 0.2, 1), segs=12)]
    E.add_gore(p, 4, ichor=True, seed=8)
    underside(p, 0.36, -0.68, dark, m["cloth"])
    return p, dict(cell=(32, 48), rows="enemy", ortho=2.3, hip=0.75, float=True)


# ------------------------------------------------------------------ 5. Yarasa
def yarasa():
    m = mats()
    p = E.Puppet("Yarasa", hip=0.45, spine=0.08, chest=0.12, neck=0.04, shoulder=0.12, upper_arm=0.3, forearm=0.35, thigh=0.12, shin=0.1, hip_w=0.06)
    furc, skin, web = "#5a6ea8", "#8fa8dc", "#4a86c8"
    S = Sculpt(furc, k=0.03).ball((0, 0, 0.09), (0.115, 0.1, 0.15)).ball((0, -0.03, 0.15), (0.1, 0.08, 0.075), "#c8d6f4", k=0.03)
    S.build("Yarasa_Body", m["fur"], p.j["pelvis"], voxel=0.006)
    fur("Yarasa_Ruff", oval(0.095, 0.085, 0.2, 0.03), m["fur"], p.j["pelvis"], seed=5, count=70, length=0.09, r=0.02, col="#dfe8fa", down=0.8)
    fur("Yarasa_Belly", oval(0.09, 0.09, 0.09, 0.0, 180, 360), m["fur"], p.j["pelvis"], seed=6, count=40, length=0.08, r=0.018, col="#6a7eb8", down=1.0, out=0.3)
    S = Sculpt(furc, k=0.02)                            # face: pushed-up leaf nose, wide fanged mouth
    S.ball((0, 0.0, 0.07), (0.1, 0.09, 0.09)).ball((0, -0.06, 0.035), (0.062, 0.05, 0.042), skin)
    S.both(lambda s: S.ball((s * 0.055, -0.05, 0.05), (0.034, 0.034, 0.03), skin))
    S.ball((0, -0.1, 0.062), (0.022, 0.016, 0.026), "#e0a0b4", k=0.008)
    S.both(lambda s: S.cut_ball((s * 0.009, -0.116, 0.054), (0.0045, 0.008, 0.007), "#2a1020", k=0.002))
    S.cut_ball((0, -0.095, 0.012), (0.044, 0.03, 0.019), "#3a0c18", k=0.006)
    S.both(lambda s: S.cut_ball((s * 0.045, -0.072, 0.092), (0.026, 0.024, 0.02), "#0a1020", k=0.006))
    S.both(lambda s: S.limb([(s * 0.05, 0.0, 0.12), (s * 0.09, 0.0, 0.2), (s * 0.115, 0.005, 0.28)], [0.045, 0.04, 0.006], k=0.02))
    S.both(lambda s: S.cut_ball((s * 0.088, -0.034, 0.19), (0.022, 0.022, 0.05), "#c890a8", k=0.008, rot=(0, s * 20, 0)))
    S.build("Yarasa_Head", m["fur"], p.j["head"], voxel=0.0045)
    spikes("Yarasa_Fangs", [((s * 0.022, -0.098, 0.03), (s * 0.021, -0.106, -0.018), 0.0085, "#ffffff") for s in (-1, 1)]
           + [((s * 0.012, -0.09, -0.006), (s * 0.012, -0.098, 0.014), 0.005, "#e8e4d8") for s in (-1, 1)], m["bone"], p.j["head"], base=0.95)
    eyes(p, "head", E.EYE_ICE, 0.045, -0.07, 0.092, 0.016, tilt=22)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        # wing on the two arm joints (rest: hanging down; the poses spread it): finger bones and a scalloped membrane
        S = Sculpt("#33507e", k=0.01).limb([(0, 0, 0.02), (0, 0, -0.3)], [0.026, 0.018]).ball((0, 0, -0.3), 0.024)
        S.build(f"Yarasa_BoneA{s}", m["hide"], p.j["shoulder" + side], voxel=0.006)
        _membrane(f"Yarasa_WebA{s}", [(0, 0.02), (0, -0.3)], [(s * 0.17, -0.02), (s * 0.24, -0.3)], web, m["flesh"], p.j["shoulder" + side])
        S = Sculpt("#33507e", k=0.008).limb([(0, 0, 0), (0, 0, -0.35)], [0.018, 0.008])
        for tx, tz in ((0.15, -0.3), (0.24, -0.17)):
            S.limb([(0, 0, 0), (s * tx * 0.6, -0.008, tz * 0.5), (s * tx, 0, tz)], [0.014, 0.01, 0.005])
        S.build(f"Yarasa_BoneB{s}", m["hide"], p.j["elbow" + side], voxel=0.006)
        for q0, q1 in (((0, -0.35), (0.15, -0.3)), ((0.15, -0.3), (0.24, -0.17)), ((0.24, -0.17), (0.24, 0.0))):
            _membrane(f"Yarasa_WebB{s}{q0}", [(0, 0), (s * q0[0], q0[1])], [(0, 0), (s * q1[0], q1[1])], web, m["flesh"], p.j["elbow" + side], sag=0.14)
        spikes(f"Yarasa_Claw{s}", [((0, 0, 0.01), (-s * 0.02, -0.02, 0.085), 0.013, "#f0ead8")], m["bone"], p.j["elbow" + side])
        S = Sculpt(furc, k=0.015).limb([(0, 0, 0.06), (0, 0, -0.12)], [0.04, 0.02])
        S.build(f"Yarasa_Leg{s}", m["fur"], p.j["hip" + side], voxel=0.006)
        S = Sculpt("#33507e", k=0.01).limb([(0, 0, 0.01), (0, 0, -0.1)], [0.019, 0.013])
        S.build(f"Yarasa_Shin{s}", m["hide"], p.j["knee" + side], voxel=0.006)
        S = Sculpt("#33507e", k=0.006)
        for t in (-1, 0, 1):
            S.limb([(0, 0, 0.0), (t * 0.018, -0.02, -0.03)], [0.012, 0.007])
        S.build(f"Yarasa_Foot{s}", m["hide"], p.j["foot" + side], voxel=0.005)
    spikes("Yarasa_Crystals", [((x, 0.05, 0.2), (x * 1.7, 0.1, 0.33 - abs(x) * 0.6), 0.02, "#a8f0ff") for x in (-0.075, -0.03, 0.03, 0.075)], m["ice"], p.j["pelvis"], sides=5)
    E.add_gore(p, 4, seed=9, spread=0.4, pool_r=0.25)
    return p, dict(cell=(32, 24), rows="bat", ortho=1.05, hip=0.45, float=True)


def _membrane(name, a, b, col, material, parent, sag=0.0, n=12):
    """Skin between two edges given as ((x, z), (x, z)); the free end is scalloped by sag."""
    V, C, Q = [], [], []
    a, b = np.array(a, float), np.array(b, float)
    for j in range(n):
        t = j / (n - 1)
        e, f = a[0] + (a[1] - a[0]) * t, b[0] + (b[1] - b[0]) * t
        for i in range(n):
            u = i / (n - 1)
            q = e + (f - e) * u
            q = q * (1 - sag * 4 * u * (1 - u) * t)
            V.append((q[0], 0.006 + 0.02 * math.sin(u * math.pi) * t, q[1]))
            vein = 0.72 if (i + j) % 5 == 0 else 1.0
            C.append(rgb(col) * (0.55 + 0.6 * t * (1 - abs(u - 0.5))) * vein)
    for j in range(n - 1):
        for i in range(n - 1):
            k = j * n + i
            Q.append((k, k + 1, k + n + 1, k + n))
    return _mesh(name, V, Q, C, material, parent, smooth=True)


# ------------------------------------------------------------------ plate armour helpers
def pauldron(p, side, col, trim, size=0.24, layers=3, m=None, spikes_n=0, spike_col="#d8ccb0", skull=False):
    """Layered shoulder plates with rolled, gilded edges and rivets."""
    s = 1 if side == "L" else -1
    for k in range(layers):
        r = size * (1.0 - 0.1 * k)
        c = (s * (0.05 + 0.025 * k), -0.01, 0.045 - k * size * 0.4)
        S = Sculpt(rgb(col) * (1.0 - 0.12 * k), k=0.005)
        S.ball(c, (r * 1.08, r, r * 0.82))
        S.cut_ball((c[0] - s * 0.02, c[1], c[2] - r * 0.18), (r * 1.0, r * 0.93, r * 0.8), "#14141c")
        S.cut_slab((c[0], c[1], c[2] - r * 0.75 - 0.03), (r * 3, r * 3, r * 1.2))
        zz = c[2] - r * 0.15 - 0.028
        S.limb([(c[0] + math.cos(a) * r * 1.05, c[1] + math.sin(a) * r * 0.97, zz) for a in np.linspace(0, 6.283, 28)], 0.0155, trim)
        for a in (-2.5, -1.95, -1.2, -0.65):
            S.ball((c[0] + math.cos(a) * r * 1.0, c[1] + math.sin(a) * r * 0.93, zz + 0.042), 0.0135, trim)
        S.build(f"{p.name}_Pauldron{s}{k}", m["plate"], p.j["shoulder" + side], voxel=0.0085)
    if spikes_n:
        spikes(f"{p.name}_PSpikes{s}", [((s * (0.0 + 0.075 * k), -0.03, 0.045 + size * (0.75 - 0.1 * k)), (s * (0.05 + 0.13 * k), -0.05, 0.045 + size * (1.75 - 0.32 * k)),
                                         0.036 - 0.004 * k, spike_col) for k in range(spikes_n)], m["bone"], p.j["shoulder" + side], sides=7)
    if skull:
        small_skull(p, "shoulder" + side, f"PSkull{s}", (s * 0.06, -size * 0.97, 0.08), 0.95, m)


def plate_limb(p, joint, name, L_, r0, r1, col, trim, m, bands=2, knee=None, ridge=True, voxel=0.0085):
    """Vambrace or greave: a tapered shell with a centre ridge, rolled rims and bands."""
    S = Sculpt(col, k=0.012)
    S.limb([(0, 0, -0.03), (0, 0, -L_ * 0.4), (0, 0, -L_)], [r0, (r0 + r1) * 0.53, r1])
    if ridge:
        S.limb([(0, -r0 * 0.93, -0.05), (0, -(r0 + r1) * 0.52, -L_ * 0.5), (0, -r1 * 0.97, -L_ + 0.02)], [0.02, 0.018, 0.013], rgb(col) * 1.35, k=0.014)
    for k in range(bands):
        t = k / max(1, bands - 1)
        z = -0.04 - (L_ - 0.07) * t
        r = r0 + (r1 - r0) * t
        S.limb([(math.cos(a) * r * 1.03, math.sin(a) * r * 1.03, z) for a in np.linspace(0, 6.283, 24)], 0.0145, trim, k=0.004)
    for sx in (-1, 1):
        S.paint_line([(sx * r0 * 0.6, -r0 * 0.8, -0.08), (sx * r1 * 0.6, -r1 * 0.8, -L_ + 0.05)], 0.004, rgb(col) * 0.3, 0.008)
    if knee:
        S.ball((0, -r0 * 0.7, 0.0), (r0 * 0.85, 0.06, r0 * 0.95), knee, k=0.008).ball((0, -r0 * 0.7 - 0.05, 0.0), 0.024, trim, k=0.006)
    return S.build(f"{p.name}_{name}", m["plate"], p.j[joint], voxel=voxel)


def gauntlet(p, side, s, col, trim, m, size=1.7):
    """Armoured glove: hand with plated knuckles and a flared cuff."""
    hand(p, side, s, m["plate"], col, size=size, curl=1.0, thick=1.2, voxel=0.0065)
    z = size
    S = Sculpt(trim, k=0.004).slab((0, -0.03 * z, -0.082 * z), (0.095 * z, 0.018 * z, 0.018 * z), r=0.006)
    S.slab((0, -0.032 * z, -0.05 * z), (0.075 * z, 0.014 * z, 0.035 * z), rgb(col) * 1.3, r=0.006)
    S.limb([(math.cos(a) * 0.052 * z, math.sin(a) * 0.052 * z, 0.018) for a in np.linspace(0, 6.283, 18)], 0.012)
    S.build(f"{p.name}_Knuckles{s}", m["plate"], p.j["hand" + side], voxel=0.007)


def sabaton(p, side, s, col, trim, m, w=0.12, ln=0.2):
    S = Sculpt(col, k=0.012)
    S.ball((0, -0.02, 0.05), (w, 0.13, 0.09)).ball((0, -ln * 0.75, 0.03), (w * 0.95, ln * 0.62, 0.062))
    for k in range(4):
        y = -0.07 - k * ln * 0.24
        S.limb([(-w * 0.8, y, 0.035), (0, y - 0.012, 0.105 - k * 0.012), (w * 0.8, y, 0.035)], 0.011, trim if k == 0 else rgb(col) * 0.6, k=0.004)
    S.cut_slab((0, 0, -0.07), (1, 1, 0.1))
    S.build(f"{p.name}_Sabaton{s}", m["plate"], p.j["foot" + side], voxel=0.009)


# ------------------------------------------------------------------ 6. Pas Devi
def pasdevi():
    m = mats()
    p = E.Puppet("PasDevi", hip=1.08, spine=0.32, chest=0.45, neck=0.08, shoulder=0.46, upper_arm=0.45, forearm=0.42, hip_w=0.2, thigh=0.5, shin=0.5)
    steel, rust, hide, trim = "#6656a4", "#b0582c", "#8a5a6a", "#b07434"
    # gut and layered breastplate with a furnace behind bars
    S = Sculpt(hide, k=0.05).ball((0, 0.0, 0.08), (0.33, 0.25, 0.24)).ball((0, -0.08, 0.02), (0.25, 0.19, 0.17))
    S.cut_ball((0, -0.275, 0.0), (0.018, 0.02, 0.022), "#3c1c28", k=0.012)
    for k in range(3):
        S.paint_line([(-0.2, -0.17, 0.13 - k * 0.08), (0, -0.27, 0.11 - k * 0.085), (0.2, -0.17, 0.13 - k * 0.08)], 0.007, "#4c2838", 0.02)
    S.build("PasDevi_Gut", m["hide"], p.j["spine"], voxel=0.011)
    S = Sculpt(steel, k=0.03)
    S.ball((0, 0, 0.24), (0.46, 0.28, 0.3)).ball((0, 0, 0.05), (0.38, 0.25, 0.2))
    S.both(lambda s: S.ball((s * 0.19, -0.17, 0.29), (0.2, 0.13, 0.16), k=0.02))
    S.cut_ball((0, -0.32, 0.12), (0.13, 0.16, 0.14), "#1a0a06", k=0.012)
    S.limb([(math.cos(a) * 0.137, -0.258 - 0.02 * abs(math.sin(a)), 0.12 + math.sin(a) * 0.147) for a in np.linspace(0, 6.283, 24)], 0.024, trim, k=0.005)
    for x in (-0.066, -0.022, 0.022, 0.066):
        S.limb([(x, -0.275, 0.24 - abs(x) * 0.5), (x, -0.29, 0.12), (x, -0.275, 0.0 + abs(x) * 0.5)], 0.0125, "#4a3a34", k=0.003)
    S.both(lambda s: S.limb([(s * 0.05, -0.28, 0.44), (s * 0.24, -0.25, 0.47), (s * 0.4, -0.12, 0.42)], 0.02, trim, k=0.005))
    S.both(lambda s: [S.ball((s * (0.17 + 0.07 * k), -0.292 + 0.028 * k * k * 0.5, 0.4 - 0.005 * k), 0.018, "#e0b060", k=0.003) for k in range(3)])
    S.both(lambda s: S.paint((s * 0.28, -0.22, 0.14), (0.07, 0.08, 0.1), rust, 0.06))
    S.both(lambda s: S.paint((s * 0.12, -0.28, 0.34), (0.05, 0.05, 0.03), rust, 0.05))
    for a, b in (((0.12, 0.42), (0.27, 0.2)), ((-0.33, 0.36), (-0.2, 0.26))):
        S.cut_limb([(a[0], -0.3, a[1]), (b[0], -0.29, b[1])], 0.011, "#20183a", k=0.004)
    S.build("PasDevi_Breast", m["plate"], p.j["chest"], voxel=0.01)
    p.ball("chest", "Core", 0.1, E.EYE_EMBER, (0, -0.19, 0.11), (1, 0.4, 1), segs=10)
    # brute's head: tusked jaw under a horned iron half-helm
    S = Sculpt(hide, k=0.035)
    S.ball((0, 0.02, 0.15), (0.165, 0.165, 0.16)).ball((0, -0.08, 0.03), (0.155, 0.125, 0.095)).ball((0, -0.13, -0.03), (0.115, 0.075, 0.055))
    S.both(lambda s: S.ball((s * 0.09, -0.12, 0.09), (0.05, 0.045, 0.04)))
    S.ball((0, -0.175, 0.095), (0.045, 0.036, 0.036), k=0.02)
    S.both(lambda s: S.cut_ball((s * 0.02, -0.205, 0.088), (0.01, 0.014, 0.011), "#1c0c12", k=0.004))
    S.both(lambda s: S.cut_ball((s * 0.072, -0.155, 0.145), (0.044, 0.035, 0.026), "#14080c", k=0.012))
    S.cut_limb([(-0.115, -0.15, 0.028), (0, -0.21, 0.018), (0.115, -0.15, 0.028)], [0.012, 0.021, 0.012], "#2a080c", k=0.006)
    S.build("PasDevi_Face", m["hide"], p.j["head"], voxel=0.0065)
    spikes("PasDevi_Tusks", [((s * 0.078, -0.19, 0.0), (s * 0.108, -0.225, 0.13), 0.025, "#f0e2b8") for s in (-1, 1)]
           + [((x, -0.2 + 1.6 * x * x, 0.0), (x, -0.212 + 1.6 * x * x, 0.042), 0.0125, "#e0d0a0") for x in (-0.048, -0.024, 0, 0.024, 0.048)]
           + [((x, -0.2 + 1.6 * x * x, 0.044), (x, -0.206 + 1.6 * x * x, 0.012), 0.011, "#e8dab0") for x in (-0.06, -0.036, -0.012, 0.012, 0.036, 0.06)], m["bone"], p.j["head"], sides=6, base=0.9)
    eyes(p, "head", E.EYE_EMBER, 0.072, -0.155, 0.143, 0.022, tilt=16)
    S = Sculpt("#4a4a62", k=0.01)
    S.ball((0, 0.02, 0.19), (0.195, 0.2, 0.165)).cut_ball((0, -0.16, 0.07), (0.17, 0.16, 0.115), "#14141c", k=0.006).cut_slab((0, 0, -0.03), (1, 1, 0.12))
    S.limb([(0, -0.2, 0.15), (0, -0.19, 0.28), (0, 0.0, 0.37)], [0.022, 0.024, 0.018], trim, k=0.006)
    S.limb([(math.sin(a) * 0.178, 0.0 - math.cos(a) * 0.187, 0.185 + 0.012 * math.cos(a * 2)) for a in np.linspace(-1.9, 1.9, 20)], 0.019, trim, k=0.005)
    S.both(lambda s: S.ball((s * 0.182, 0.0, 0.22), (0.05, 0.062, 0.062), "#8a5a34", k=0.006))
    S.both(lambda s: S.paint((s * 0.09, -0.14, 0.29), (0.05, 0.05, 0.03), rust, 0.04))
    S.build("PasDevi_Helm", m["plate"], p.j["head"], voxel=0.0075)
    S = Sculpt("#d0c098", k=0.006)
    S.both(lambda s: S.limb([(s * 0.19, 0.0, 0.225), (s * 0.31, -0.02, 0.25), (s * 0.41, -0.05, 0.35), (s * 0.43, -0.08, 0.49)], [0.06, 0.05, 0.034, 0.005]))
    for k in range(6):
        S.both(lambda s: S.paint_line([(s * (0.23 + k * 0.032), -0.09, 0.19 + k * k * 0.006), (s * (0.23 + k * 0.026), -0.05, 0.31 + k * k * 0.008)], 0.005, "#6a5a3c", 0.008))
    S.build("PasDevi_Horns", m["bone"], p.j["head"], voxel=0.0085)
    # belt of skulls, chain, tattered tabard over a mail skirt
    cloth("PasDevi_Mail", [(0.3, 0.1), (0.34, -0.05), (0.37, -0.32)], m["plate"], p.j["pelvis"], folds=9, depth=0.09, seed=3, color="#565a72", squash=0.75, tatter=0.05)
    panel("PasDevi_Tabard", 0.3, 0.26, (-0.27, 0.04), (-0.32, -0.62), m["cloth"], p.j["pelvis"], "#8a2420", trim, "diamond", "#e8b850", tatter=0.1, seed=3)
    S = Sculpt("#5a3420", k=0.006)
    for z in (0.02, 0.075):
        S.limb([(math.cos(a) * 0.325, math.sin(a) * 0.255, z) for a in np.linspace(0, 6.283, 28)], 0.032)
    S.ball((0, -0.265, 0.045), (0.1, 0.04, 0.085), trim, k=0.008).ball((0, -0.295, 0.045), (0.05, 0.03, 0.045), E and "#3a2a40", k=0.006)
    S.build("PasDevi_Belt", m["leather"], p.j["pelvis"], voxel=0.01)
    p.ball("pelvis", "BeltGem", 0.03, E.EYE_EMBER, (0, -0.32, 0.045), segs=8)
    for x, y in ((-0.2, -0.245), (0.2, -0.245)):
        small_skull(p, "pelvis", f"Trophy{x}", (x, y, -0.03), 1.15, m)
    E.chain(p, "chest", "ChestChain", (-0.36, -0.24, 0.43), (0.052, -0.006, -0.032), 8, E.IRON_LIGHT)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        arm(p, side, m["hide"], hide, (0.15, 0.15, 0.11, 0.13, 0.085), "#4c2838", voxel=0.0105)
        pauldron(p, side, steel, trim, 0.255, 3, m, spikes_n=3, skull=s < 0)
        plate_limb(p, "elbow" + side, f"Vambrace{s}", 0.4, 0.152, 0.118, steel, trim, m, bands=3)
        gauntlet(p, side, s, "#5a5a74", trim, m, 2.3)
        S = Sculpt("#5c3c4a", k=0.03).limb([(0, 0, 0), (0, 0, -0.5)], [0.17, 0.12]).ball((s * 0.03, -0.05, -0.2), (0.14, 0.12, 0.2))
        S.build(f"PasDevi_Thigh{s}", m["hide"], p.j["hip" + side], voxel=0.012)
        plate_limb(p, "knee" + side, f"Greave{s}", 0.46, 0.155, 0.118, steel, trim, m, bands=3, knee="#8a86a8")
        spikes(f"PasDevi_KneeSpike{s}", [((0, -0.17, 0.0), (0, -0.28, 0.045), 0.03, "#d8ccb0")], m["bone"], p.j["knee" + side], sides=7)
        sabaton(p, side, s, "#5a5a74", trim, m, 0.14, 0.24)
    # war banner on his back
    S = Sculpt("#5a3a24", k=0.004).limb([(0.32, 0.32, 0.0), (0.32, 0.32, 1.2)], 0.022).limb([(0.3, 0.31, 1.12), (0.68, 0.31, 1.1)], 0.018)
    S.build("PasDevi_Pole", m["leather"], p.j["chest"], voxel=0.009)
    spikes("PasDevi_PoleTip", [((0.32, 0.32, 1.18), (0.32, 0.32, 1.36), 0.036, "#c8ccd8")], m["plate"], p.j["chest"], sides=4)
    panel("PasDevi_Banner", 0.33, 0.33, (0.3, 1.1), (0.3, 0.5), m["cloth"], p.j["chest"], "#8a2420", trim, "diamond", "#e8b850", tatter=0.12, seed=9, x=0.5)
    p.extra["spell"] = [L.cyl("PasDevi_Shock", 1.0, 0.03, (0, -0.2, 0.03), material=E.M("DevShock", "#ffb060", emit="#ff8a30", strength=2.0), verts=24)]
    E.add_gore(p, 4, seed=10, spread=1.1, pool_r=0.8)
    return p, dict(cell=(48, 64), rows="enemy", ortho=3.3, hip=1.08, attack="stomp")


# ------------------------------------------------------------------ 7. Pas Rahibi
def pasrahibi():
    m = mats()
    p = E.Puppet("PasRahibi", hip=1.0, chest=0.4, shoulder=0.28, upper_arm=0.36, forearm=0.34)
    robe, dark, gold = "#6c3ab0", "#2a1450", "#d8a43c"
    green = E.M("RahibGreen", "#60ff70", emit="#40ff50", strength=5.0)
    cloth("PasRahibi_Under", [(0.25, 0.05), (0.31, -0.12), (0.42, -0.6), (0.5, -0.98)], m["cloth"], p.j["pelvis"], folds=15, depth=0.12, seed=2, color=dark, hem="#6a4a20")
    cloth("PasRahibi_Robe", [(0.27, 0.07), (0.325, -0.1), (0.43, -0.5), (0.52, -0.86)], m["cloth"], p.j["pelvis"], folds=11, depth=0.17, seed=5, color=robe, hem=gold, arc=290, thick=0.014,
          tatter=0.07)
    panel("PasRahibi_Tabard", 0.28, 0.34, (-0.3, 0.05), (-0.52, -0.9), m["cloth"], p.j["pelvis"], "#1c3a2c", gold, "cross", "#f0c860", tatter=0.03)
    cloth("PasRahibi_Torso", [(0.06, 0.48), (0.2, 0.42), (0.315, 0.3), (0.32, 0.05), (0.27, -0.33)], m["cloth"], p.j["chest"], folds=9, depth=0.1, seed=7, color=robe, squash=0.82)
    for s in (-1, 1):
        panel(f"PasRahibi_Stole{s}", 0.1, 0.1, (-0.265, 0.36), (-0.275, -0.36), m["cloth"], p.j["chest"], "#1c3a2c", gold, "rune", "#8aff9a", x=s * 0.13, x1=s * 0.11, seed=s)
    # gorget of gold plates with spikes, holding a soul gem
    S = Sculpt(gold, k=0.008)
    for k, (r, z) in enumerate(((0.37, 0.31), (0.3, 0.38), (0.22, 0.44))):
        S.limb([(math.cos(a) * r, math.sin(a) * r * 0.78 - 0.01, z + 0.045 * math.sin(a)) for a in np.linspace(0, 6.283, 30)], 0.034 - k * 0.003, rgb(gold) * (1 - 0.12 * k))
    for a in np.linspace(math.radians(200), math.radians(340), 7):
        S.ball((math.cos(a) * 0.4, math.sin(a) * 0.315 - 0.01, 0.31 + 0.045 * math.sin(a)), 0.017, "#fff0b0", k=0.003)
    S.ball((0, -0.325, 0.27), (0.075, 0.035, 0.085)).cut_ball((0, -0.36, 0.27), (0.045, 0.03, 0.055), "#0a2010", k=0.004)
    S.build("PasRahibi_Gorget", m["gold"], p.j["chest"], voxel=0.008)
    p.ball("chest", "SoulGem", 0.04, green, (0, -0.345, 0.27), (1, 0.6, 1.25), segs=8)
    spikes("PasRahibi_Spikes", [((math.cos(a) * 0.33, math.sin(a) * 0.25, 0.36), (math.cos(a) * 0.47, math.sin(a) * 0.36, 0.56), 0.027, "#e0d0a0") for a in np.linspace(-0.4, math.pi + 0.4, 9)],
           m["bone"], p.j["chest"], sides=6)
    # ram skull: long snout, nasal cavity, cracked brow, teeth, ridged spiral horns, soul fire in the sockets
    b = "#e4d6b0"
    S = Sculpt(b, k=0.028)
    S.ball((0, 0.0, 0.2), (0.125, 0.14, 0.115)).limb([(0, -0.07, 0.16), (0, -0.17, 0.045), (0, -0.2, -0.035)], [0.092, 0.068, 0.05])
    S.both(lambda s: S.limb([(s * 0.02, -0.12, 0.235), (s * 0.115, -0.07, 0.225)], [0.025, 0.032], k=0.02))
    S.both(lambda s: S.ball((s * 0.09, -0.085, 0.13), (0.036, 0.045, 0.034), k=0.02))
    S.both(lambda s: S.cut_ball((s * 0.076, -0.12, 0.182), (0.044, 0.05, 0.037), "#081208", k=0.01))
    S.both(lambda s: S.cut_ball((s * 0.022, -0.235, 0.012), (0.014, 0.03, 0.036), "#1a0e14", k=0.006, rot=(0, s * 12, 0)))
    S.both(lambda s: S.cut_ball((s * 0.075, -0.17, 0.045), (0.028, 0.05, 0.05), "#8a7450", k=0.016))
    S.cut_limb([(0.0, -0.14, 0.3), (0.02, -0.142, 0.26), (0.005, -0.15, 0.225), (0.028, -0.16, 0.19)], 0.006, "#3a2818", k=0.003)
    S.build("PasRahibi_Skull", m["bone"], p.j["head"], voxel=0.0055)
    S = Sculpt(rgb(b) * 0.85, k=0.02).limb([(-0.07, -0.05, 0.07), (-0.035, -0.17, -0.055), (0, -0.19, -0.075), (0.035, -0.17, -0.055), (0.07, -0.05, 0.07)], [0.03, 0.025, 0.027, 0.025, 0.03])
    S.build("PasRahibi_Jaw", m["bone"], p.j["head"], voxel=0.006)
    spikes("PasRahibi_Teeth", [((x, -0.222 + 6 * x * x, -0.05), (x, -0.224 + 6 * x * x, -0.082), 0.0085, "#f4ead0") for x in np.linspace(-0.04, 0.04, 6)], m["bone"], p.j["head"], sides=4, base=0.95, tip=1.0)
    eyes(p, "head", green, 0.076, -0.118, 0.182, 0.021, (1, 0.8, 1), tilt=0)
    S = Sculpt("#a08a60", k=0.004)
    for s in (-1, 1):
        pts, rr = [], []
        for k in range(26):
            a = math.radians(100 - k * 19)
            r = 0.135 - k * 0.0036
            pts.append((s * (0.215 + math.cos(a) * r), 0.03 - k * 0.0052, 0.185 + math.sin(a) * r))
            rr.append(0.056 - k * 0.0019)
        S.limb([(s * 0.09, 0.03, 0.29)] + pts, [0.05] + rr)
        for k in range(0, 26, 2):
            S.cut_ball((pts[k][0], pts[k][1] - rr[k] * 1.0, pts[k][2]), (0.007, 0.014, rr[k] * 1.1), "#4a3a24", k=0.006, rot=(0, -s * (100 - k * 19) + 90, 0))
    S.build("PasRahibi_Horns", m["bone"], p.j["head"], voxel=0.0065)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        sleeve(p, side, robe, m["cloth"], (0.115, 0.13, 0.15, 0.2), gold, seed=40 + s, cut=0.82, folds=8)
        S = Sculpt("#d8caa4", k=0.008).limb([(0, 0, -0.1), (-0.012, 0, -0.33)], [0.02, 0.016]).limb([(0.02, 0, -0.1), (0.014, 0, -0.33)], [0.017, 0.014])
        S.limb([(math.cos(a) * 0.042, math.sin(a) * 0.042, -0.31) for a in np.linspace(0, 6.283, 16)], 0.013, gold, k=0.003)
        S.build(f"PasRahibi_Bones{s}", m["bone"], p.j["elbow" + side], voxel=0.006)
        hand(p, side, s, m["bone"], "#e4d6b0", size=1.35, claw="#f8f0d8", claw_len=0.035, curl=0.7, spread=1.5, thick=0.8)
        p.ball("hand" + side, f"Orb{s}", 0.07, green, (0, -0.1, -0.24), segs=10)
        rng = random.Random(s + 3)
        flame = [((rng.uniform(-0.04, 0.04), -0.1, -0.22), (rng.uniform(-0.09, 0.09), -0.1, -0.22 + rng.uniform(0.08, 0.17)), 0.026, "#ffffff") for _ in range(7)]
        spikes(f"PasRahibi_Flame{s}", flame, green, p.j["hand" + side])
    # chained tome and a censer on the belt
    S = Sculpt("#4a2414", k=0.004).slab((-0.31, -0.2, -0.13), (0.17, 0.08, 0.23), r=0.012, rot=(0, 0, -20)).slab((-0.315, -0.24, -0.13), (0.12, 0.03, 0.16), gold, r=0.006, rot=(0, 0, -20))
    S.slab((-0.317, -0.25, -0.13), (0.09, 0.03, 0.13), "#2a1408", r=0.006, rot=(0, 0, -20))
    S.build("PasRahibi_Tome", m["leather"], p.j["pelvis"], voxel=0.007)
    p.ball("pelvis", "TomeEye", 0.027, green, (-0.322, -0.27, -0.13), (1.3, 0.5, 0.9), segs=8)
    E.chain(p, "pelvis", "CenserChain", (0.31, -0.2, 0.02), (0.004, -0.008, -0.045), 7, E.GOLD)
    S = Sculpt(gold, k=0.008).ball((0.335, -0.26, -0.36), (0.065, 0.065, 0.055)).limb([(0.335, -0.26, -0.31), (0.335, -0.26, -0.27)], [0.035, 0.01])
    S.both(lambda s: S.cut_ball((0.335 + s * 0.028, -0.32, -0.355), (0.013, 0.03, 0.026), "#0a2010", k=0.003))
    S.build("PasRahibi_Censer", m["gold"], p.j["pelvis"], voxel=0.006)
    p.ball("pelvis", "CenserFire", 0.045, green, (0.335, -0.27, -0.36), segs=8)
    p.extra["spell"] = [p.ball("handR", "Spell", 0.2, green, (0, -0.15, -0.16), segs=12), p.ball("handL", "Spell2", 0.2, green, (0, -0.15, -0.16), segs=12)]
    E.add_gore(p, 4, seed=11, spread=0.9)
    underside(p, 0.5, -0.98, dark, m["cloth"])
    return p, dict(cell=(48, 64), rows="priest", ortho=3.0, hip=1.0, float=True)


# ------------------------------------------------------------------ bosses
def boss_kardinal():
    """Soguk Kardinal: a dead cardinal in full vestments; half his face is still there."""
    m = mats()
    p = E.Puppet("Boss", hip=1.25, chest=0.5, shoulder=0.36, upper_arm=0.45, forearm=0.42)
    robe, cope, gold, white = "#24705e", "#6a2ca4", "#e0ac40", "#d4e2ea"
    cloth("Boss_Alb", [(0.27, 0.06), (0.33, -0.15), (0.48, -0.75), (0.6, -1.23)], m["cloth"], p.j["pelvis"], folds=19, depth=0.1, seed=3, color=white, hem=gold, hem_w=0.05, cols=220)
    cloth("Boss_Robe", [(0.29, 0.08), (0.35, -0.12), (0.5, -0.7), (0.6, -1.08)], m["cloth"], p.j["pelvis"], folds=13, depth=0.14, seed=4, color=robe, hem=gold, arc=310, thick=0.016, cols=220, hem_w=0.07)
    panel("Boss_Tabard", 0.3, 0.38, (-0.32, 0.05), (-0.62, -1.12), m["cloth"], p.j["pelvis"], cope, gold, "cross", "#ffe08a")
    cloth("Boss_Torso", [(0.08, 0.58), (0.25, 0.52), (0.4, 0.38), (0.39, 0.1), (0.31, -0.4)], m["cloth"], p.j["chest"], folds=9, depth=0.08, seed=6, color=robe, squash=0.8)
    for s in (-1, 1):
        panel(f"Boss_Stole{s}", 0.14, 0.15, (-0.33, 0.44), (-0.36, -0.42), m["cloth"], p.j["chest"], "#f0e8d0", gold, "diamond", "#8a2ca4", x=s * 0.17, x1=s * 0.12, seed=s)
    # mozzetta: shoulder cape with a heavy gilt edge and a morse clasp
    cloth("Boss_Cape", [(0.15, 0.6), (0.3, 0.55), (0.46, 0.4), (0.52, 0.18)], m["cloth"], p.j["chest"], folds=12, depth=0.09, seed=8, color=cope, hem=gold, squash=0.72, arc=300, thick=0.016, hem_w=0.14)
    S = Sculpt(gold, k=0.008).ball((0, -0.36, 0.42), (0.085, 0.035, 0.085)).ball((0, -0.385, 0.42), (0.05, 0.02, 0.05), "#2a1050", k=0.004)
    for a in np.linspace(0, 6.283, 9)[:-1]:
        S.ball((math.cos(a) * 0.078, -0.375, 0.42 + math.sin(a) * 0.078), 0.016, "#fff0c0", k=0.003)
    for k in range(9):
        t = k / 8 * 2 - 1
        S.ball((t * 0.15, -0.375 + 0.02 * t * t, 0.33 - 0.17 * (1 - t * t)), 0.016, "#ffe9a8", k=0.002)
    S.limb([(0, -0.4, 0.14), (0, -0.4, -0.06)], 0.018, k=0.003).limb([(-0.06, -0.4, 0.075), (0.06, -0.4, 0.075)], 0.018, k=0.003)
    S.build("Boss_Morse", m["gold"], p.j["chest"], voxel=0.0075)
    p.ball("chest", "MorseGem", 0.034, E.ICE_GLOW, (0, -0.405, 0.42), (1, 0.6, 1), segs=8)
    # face: skull on his right, frozen flesh on his left
    fl, bn = "#8fb4b8", "#e8dcbc"
    S = Sculpt(fl, k=0.035)
    S.ball((0, 0.0, 0.22), (0.155, 0.17, 0.165)).ball((0, -0.06, 0.09), (0.105, 0.11, 0.1)).ball((0, -0.12, 0.0), (0.056, 0.05, 0.045))
    S.both(lambda s: S.ball((s * 0.095, -0.105, 0.15), (0.045, 0.04, 0.028), rot=(0, s * 24, 0), k=0.02))
    S.both(lambda s: S.limb([(s * 0.018, -0.158, 0.245), (s * 0.115, -0.12, 0.262)], [0.022, 0.018], k=0.02))
    S.limb([(0.004, -0.155, 0.235), (0.006, -0.2, 0.145)], [0.017, 0.026], k=0.018)
    S.both(lambda s: S.cut_ball((s * 0.068, -0.155, 0.205), (0.047, 0.045, 0.036), "#081014", k=0.012))
    S.paint((-0.12, -0.05, 0.12), (0.115, 0.22, 0.24), bn, 0.022)
    S.cut_ball((-0.014, -0.205, 0.135), (0.016, 0.04, 0.028), "#140c10", k=0.006)
    S.cut_ball((-0.085, -0.13, 0.085), (0.034, 0.05, 0.05), "#3a2c28", k=0.012)
    S.cut_ball((0.092, -0.12, 0.085), (0.026, 0.035, 0.05), "#4a7078", k=0.02)
    S.cut_limb([(-0.062, -0.145, 0.062), (0, -0.172, 0.058), (0.06, -0.145, 0.052)], [0.017, 0.012, 0.006], "#200c14", k=0.004)
    S.ball((0.032, -0.165, 0.074), (0.034, 0.014, 0.009), "#506e80", k=0.006).ball((0.03, -0.163, 0.04), (0.03, 0.014, 0.01), "#506e80", k=0.006)
    for k in range(3):
        S.paint_line([(0.05 + k * 0.028, -0.15, 0.29 - k * 0.01), (0.06 + k * 0.022, -0.14, 0.12)], 0.0025, "#3c6a80", 0.007)
    S.build("Boss_Face", m["flesh"], p.j["head"], voxel=0.0055)
    spikes("Boss_Teeth", [((x, -0.158 + 3 * x * x, 0.076), (x, -0.165 + 3 * x * x, 0.05), 0.0095, "#f4ecd4") for x in np.linspace(-0.058, 0.0, 5)]
           + [((x, -0.152 + 3 * x * x, 0.034), (x, -0.162 + 3 * x * x, 0.058), 0.009, "#e4d8b8") for x in np.linspace(-0.052, -0.004, 4)], m["bone"], p.j["head"], sides=4, base=0.95, tip=1.0)
    eyes(p, "head", E.EYE_ICE, 0.068, -0.15, 0.204, 0.025, tilt=14)
    # tall frozen mitre: split gold-banded peaks growing into ice
    S = Sculpt("#f0ead8", k=0.008)
    S.ball((0, 0.01, 0.34), (0.175, 0.185, 0.09))
    S.limb([(0, -0.09, 0.36), (0, -0.085, 0.5), (0, -0.05, 0.66)], [0.13, 0.115, 0.012], k=0.02)
    S.both(lambda s: S.limb([(s * 0.07, -0.06, 0.36), (s * 0.075, -0.05, 0.47)], [0.1, 0.06], k=0.03))
    S.limb([(math.cos(a) * 0.178, 0.01 + math.sin(a) * 0.19, 0.325) for a in np.linspace(0, 6.283, 30)], 0.026, gold, k=0.004)
    S.limb([(0, -0.222, 0.35), (0, -0.2, 0.5), (0, -0.075, 0.65)], 0.017, gold, k=0.004).limb([(-0.07, -0.19, 0.49), (0, -0.212, 0.49), (0.07, -0.19, 0.49)], 0.015, gold, k=0.004)
    S.build("Boss_Mitre", m["cloth"], p.j["head"], voxel=0.007)
    for k in range(5):
        a = math.radians(-150 + k * 30)
        p.ball("head", f"MitreGem{k}", 0.02, E.ICE_GLOW, (math.cos(a) * 0.203, 0.01 + math.sin(a) * 0.215, 0.325), segs=8)
    spikes("Boss_IceCrown", [((math.cos(a) * 0.17, math.sin(a) * 0.17, 0.33), (math.cos(a) * 0.27, math.sin(a) * 0.2, 0.62 - 0.12 * (k % 2)), 0.033, "#aef0ff")
                             for k, a in enumerate(np.linspace(math.radians(-172), math.radians(-8), 9)) if k not in (4,)], m["ice"], p.j["head"], sides=5)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        panel(f"Boss_Lappet{s}", 0.07, 0.08, (0.04, 0.3), (-0.1, -0.12), m["cloth"], p.j["head"], "#f0ead8", gold, None, x=s * 0.17, x1=s * 0.21)
        sleeve(p, side, white, m["cloth"], (0.12, 0.13, 0.14, 0.17), gold, seed=50 + s, cut=0.9, folds=9)
        sleeve_over = cloth(f"Boss_Over{s}", [(0.13, 0.03), (0.15, -0.02), (0.19, -0.18), (0.25, -0.33)], m["cloth"], p.j["elbow" + side], folds=8, depth=0.16, seed=60 + s, color=robe, hem=gold, cols=90,
                            rows=26, hem_w=0.14)
        del sleeve_over
        S = Sculpt(bn if s < 0 else fl, k=0.01).limb([(0, 0, -0.25), (0, 0, -0.42)], [0.035, 0.03])
        S.build(f"Boss_Wrist{s}", m["flesh"], p.j["elbow" + side], voxel=0.007)
        hand(p, side, s, m["bone" if s < 0 else "flesh"], bn if s < 0 else fl, size=1.55, claw="#dff4fa", claw_len=0.05, curl=0.6, spread=1.4, thick=0.85, nail="#3c5c70")
        p.ball("hand" + side, f"Ring{s}", 0.024, E.ICE_GLOW, (0.02, -0.045, -0.17), segs=8)
    underside(p, 0.6, -1.23, "#5c7078", m["cloth"])
    return E.boss_extras(p, E.ICE_GLOW, seed=20), dict(cell=(64, 96), rows="boss", ortho=3.25, hip=1.25, float=True)


def boss_kolos():
    """Kar Kolosu: a mountain that stood up. Cracked granite, packed snow, a caged ice heart, a carved face."""
    m = mats()
    p = E.Puppet("Kolos", hip=1.24, spine=0.35, chest=0.55, neck=0.05, shoulder=0.62, upper_arm=0.55, forearm=0.55, hip_w=0.3, thigh=0.55, shin=0.6)
    st, dk, sn = "#6c7c98", "#3c485e", "#c4d2e8"
    rng = random.Random(30)

    def rock(joint, name, c, size, mat=st, n=5, snow=0.0, voxel=0.014, cracks=1, seed=None):
        """A boulder: a rounded block knocked into facets by random cuts, snow on top, cracks with a cold light."""
        r = random.Random(seed if seed is not None else rng.random())
        S = Sculpt(mat, k=0.012)
        S.slab(c, size, r=min(size) * 0.22, rot=(r.uniform(-7, 7), r.uniform(-7, 7), r.uniform(-8, 8)))
        for _ in range(n):
            d = np.array((r.uniform(-1, 1), r.uniform(-1, 0.3), r.uniform(-1, 1)))
            d /= np.linalg.norm(d)
            q = np.array(c) + d * np.array(size) * 0.5
            S.slab(tuple(q - d * min(size) * 0.18), tuple(np.array(size) * r.uniform(0.3, 0.5)), rgb(mat) * r.uniform(0.75, 1.25), r=0.02, rot=(r.uniform(-40, 40), r.uniform(-40, 40), r.uniform(-40, 40)))
        front = c[1] - size[1] * 0.5
        for _ in range(cracks):
            x, z = c[0] + r.uniform(-0.3, 0.3) * size[0], c[2] + size[2] * 0.42
            pts = []
            for k in range(5):
                pts.append((x, front + 0.0, z))
                x += r.uniform(-0.12, 0.12) * size[0]
                z -= size[2] * 0.2
            S.cut_limb(pts, [0.02, 0.028, 0.022, 0.018, 0.006], "#1c2434", k=0.006)
        if snow:
            S.ball((c[0], c[1], c[2] + size[2] * 0.47), (size[0] * 0.52, size[1] * 0.55, snow), sn, k=0.03)
            for k in range(4):
                S.ball((c[0] + (k - 1.5) * size[0] * 0.26, front + 0.03, c[2] + size[2] * 0.42), (size[0] * 0.13, 0.05, snow * r.uniform(0.9, 1.7)), sn, k=0.03)
        return S.build(f"Kolos_{name}", m["stone"], p.j[joint], voxel=voxel, noise=0.006, noise_scale=16)

    rock("pelvis", "Hips", (0, 0, 0.04), (0.82, 0.5, 0.38), dk, seed=1)
    rock("spine", "Belly", (0, 0, 0.18), (0.72, 0.52, 0.44), st, seed=2, cracks=2)
    S = Sculpt(st, k=0.02)                              # chest with a hollow for the heart
    S.slab((0, 0, 0.27), (1.12, 0.62, 0.68), r=0.14)
    S.both(lambda s: S.slab((s * 0.33, -0.22, 0.42), (0.46, 0.3, 0.32), "#9caac0", r=0.07, rot=(12, s * 10, s * -10)))
    S.both(lambda s: S.slab((s * 0.36, -0.2, 0.08), (0.34, 0.28, 0.26), dk, r=0.05, rot=(-8, s * -12, s * -14)))
    S.cut_ball((0, -0.4, 0.24), (0.2, 0.25, 0.21), "#101c34", k=0.03)
    for a in range(9):
        an = a * 0.698 + 0.2
        S.cut_limb([(math.cos(an) * 0.19, -0.35, 0.24 + math.sin(an) * 0.2), (math.cos(an + 0.15) * 0.34, -0.37, 0.24 + math.sin(an + 0.15) * 0.3),
                    (math.cos(an) * 0.47, -0.33, 0.24 + math.sin(an) * 0.4)], [0.022, 0.016, 0.004], "#50c8ff", k=0.006)
    S.ball((0, 0.02, 0.62), (0.56, 0.34, 0.1), sn, k=0.05)
    for k in range(7):
        S.ball((-0.45 + k * 0.15, -0.27, 0.57), (0.085, 0.07, 0.07 + 0.05 * (k % 2)), sn, k=0.04)
    S.build("Kolos_Chest", m["stone"], p.j["chest"], voxel=0.013, noise=0.006, noise_scale=14)
    p.ball("chest", "Heart", 0.12, E.ICE_GLOW, (0, -0.24, 0.24), (1, 0.7, 1.1), segs=8, smooth=False)
    spikes("Kolos_HeartIce", [((math.cos(a) * 0.18, -0.33, 0.24 + math.sin(a) * 0.19), (math.cos(a) * 0.075, -0.42, 0.24 + math.sin(a) * 0.08), 0.03, "#a8ecff") for a in np.linspace(0.3, 6.0, 8)],
           m["ice"], p.j["chest"], sides=5)
    # head: a carved, furious face with an icicle beard
    S = Sculpt(st, k=0.022)
    S.slab((0, -0.05, 0.15), (0.4, 0.38, 0.38), r=0.09).slab((0, -0.17, 0.02), (0.33, 0.22, 0.17), dk, r=0.05)
    S.both(lambda s: S.slab((s * 0.095, -0.235, 0.235), (0.22, 0.13, 0.085), "#a8b6cc", r=0.028, rot=(0, s * -18, s * 8)))
    S.both(lambda s: S.slab((s * 0.13, -0.215, 0.09), (0.11, 0.1, 0.09), r=0.025, rot=(0, s * 20, 0)))
    S.slab((0, -0.27, 0.13), (0.085, 0.12, 0.15), "#a8b6cc", r=0.025, rot=(-12, 0, 0))
    S.both(lambda s: S.cut_ball((s * 0.095, -0.255, 0.163), (0.056, 0.055, 0.036), "#0a1222", k=0.01))
    S.cut_slab((0, -0.29, 0.02), (0.2, 0.1, 0.045), "#0a1222", r=0.01)
    S.ball((0, 0.0, 0.34), (0.22, 0.2, 0.08), sn, k=0.04)
    S.both(lambda s: S.ball((s * 0.1, -0.2, 0.3), (0.09, 0.07, 0.045), sn, k=0.03))
    S.build("Kolos_Head", m["stone"], p.j["head"], voxel=0.009, noise=0.004, noise_scale=24)
    eyes(p, "head", E.EYE_ICE, 0.093, -0.245, 0.16, 0.031, tilt=18)
    spikes("Kolos_Teeth", [((x, -0.28, 0.045), (x, -0.29, 0.005), 0.016, "#eaf6ff") for x in np.linspace(-0.08, 0.08, 6)], m["ice"], p.j["head"], sides=4)
    spikes("Kolos_Beard", [((x, -0.29 + abs(x) * 0.3, -0.01), (x * 1.15, -0.5 + abs(x) * 0.3, -0.3 + abs(x) * 0.95 - 0.04 * (k % 2)), 0.031, "#9fe0ff") for k, x in enumerate(np.linspace(-0.16, 0.16, 9))],
           m["ice"], p.j["head"], sides=5)
    spikes("Kolos_Horns", [((s * 0.17, 0.0, 0.28), (s * 0.4, -0.05, 0.62), 0.075, "#a8e4ff") for s in (-1, 1)] + [((s * 0.2, 0.0, 0.22), (s * 0.4, 0.0, 0.33), 0.045, "#80c8f0") for s in (-1, 1)],
           m["ice"], p.j["head"], sides=6)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        rock("shoulder" + side, f"Shoulder{s}", (s * 0.09, 0, 0.05), (0.56, 0.54, 0.46), st, snow=0.08, seed=10 + s, cracks=2)
        rock("shoulder" + side, f"Upper{s}", (0, 0, -0.32), (0.33, 0.34, 0.42), dk, n=3, seed=13 + s)
        rock("elbow" + side, f"Fore{s}", (0, 0, -0.27), (0.42, 0.42, 0.52), st, seed=16 + s, cracks=2)
        S = Sculpt("#3c4a60", k=0.004)                  # iron band with a chain stub: he was bound once
        S.limb([(math.cos(a) * 0.235, math.sin(a) * 0.235, -0.4) for a in np.linspace(0, 6.283, 24)], 0.036)
        S.build(f"Kolos_Band{s}", m["plate"], p.j["elbow" + side], voxel=0.012)
        for k in range(3):
            L.tube(f"Kolos_Link{s}{k}", 0.05, 0.028, 0.025, (s * 0.2, -0.22, -0.46 - k * 0.075), (90 if k % 2 else 70, 0, 0 if k % 2 else 80), material=E.IRON_LIGHT, parent=p.j["elbow" + side])
        S = Sculpt(dk, k=0.018)                         # fist with stone fingers
        S.slab((0, 0, -0.12), (0.42, 0.38, 0.3), r=0.07)
        for f in range(4):
            x = (f - 1.5) * 0.105
            S.slab((x, -0.185, -0.1), (0.098, 0.13, 0.15), "#66748c", r=0.03, k=0.006).slab((x, -0.2, -0.22), (0.092, 0.13, 0.12), r=0.028, k=0.006)
        S.slab((-s * 0.21, -0.14, -0.14), (0.11, 0.2, 0.13), "#66748c", r=0.035, rot=(0, 0, s * 25))
        S.build(f"Kolos_Fist{s}", m["stone"], p.j["hand" + side], voxel=0.012, noise=0.004, noise_scale=20)
        spikes(f"Kolos_Shards{s}", [((s * (0.0 + k * 0.1), 0.0, 0.26), (s * (0.05 + k * 0.17), -0.04 * k, 0.66 - k * 0.1), 0.07 - k * 0.01, "#90d8ff") for k in range(3)]
               + [((s * 0.17, -0.05, -0.1 - k * 0.13), (s * 0.42, -0.1, 0.02 - k * 0.13), 0.045, "#7cc8f4") for k in range(2)], m["ice"], p.j["shoulder" + side], sides=6)
        rock("hip" + side, f"Thigh{s}", (0, 0, -0.28), (0.4, 0.42, 0.54), st, n=4, seed=20 + s)
        rock("knee" + side, f"Shin{s}", (0, 0, -0.3), (0.42, 0.44, 0.54), dk, n=4, seed=23 + s, snow=0.05)
        rock("foot" + side, f"Foot{s}", (0, -0.1, 0.05), (0.52, 0.62, 0.19), st, n=4, seed=26 + s)
    return E.boss_extras(p, E.ICE_GLOW, seed=31, ichor=True), dict(cell=(64, 96), rows="boss", ortho=3.4, hip=1.24)


def boss_rahibe():
    """Golge Rahibe: a tall priestess behind a cracked porcelain face, crescent crown, bare arms bound in ribbon."""
    m = mats()
    p = E.Puppet("Rahibe", hip=1.3, chest=0.5, shoulder=0.3, upper_arm=0.45, forearm=0.42)
    gown, dark, silver, skin = "#4a2a78", "#1c1034", "#c8c0e0", "#cfc4e4"
    cloth("Rahibe_Train", [(0.2, 0.06), (0.27, -0.2), (0.42, -0.85), (0.62, -1.3)], m["cloth"], p.j["pelvis"], folds=17, depth=0.16, seed=2, color=dark, tatter=0.09, cols=220)
    cloth("Rahibe_Gown", [(0.205, 0.08), (0.275, -0.15), (0.38, -0.7), (0.53, -1.12)], m["cloth"], p.j["pelvis"], folds=13, depth=0.19, seed=3, color=gown, hem=silver, arc=295, thick=0.014,
          tatter=0.12, cols=220, hem_w=0.04)
    panel("Rahibe_Panel", 0.2, 0.3, (-0.24, 0.05), (-0.56, -1.12), m["cloth"], p.j["pelvis"], "#2a1650", silver, "moon", "#e4c8ff", tatter=0.05)
    # corset bodice with silver boning, bare collarbones
    S = Sculpt(skin, k=0.03)
    S.ball((0, 0.01, 0.34), (0.25, 0.13, 0.13)).ball((0, 0.02, 0.46), (0.1, 0.085, 0.08)).limb([(0, 0.01, 0.46), (0, 0.005, 0.6)], [0.062, 0.056])
    S.both(lambda s: S.limb([(s * 0.02, -0.1, 0.425), (s * 0.22, -0.045, 0.46)], [0.014, 0.018], k=0.016))
    S.both(lambda s: S.paint_line([(s * 0.02, -0.12, 0.405), (s * 0.2, -0.07, 0.435)], 0.006, "#8a78b0", 0.014))
    S.build("Rahibe_Neck", m["flesh"], p.j["chest"], voxel=0.0065)
    S = Sculpt(gown, k=0.03)
    S.ball((0, 0.01, 0.18), (0.255, 0.165, 0.2)).ball((0, 0.01, -0.1), (0.185, 0.14, 0.2)).ball((0, 0.01, -0.28), (0.2, 0.15, 0.12))
    S.both(lambda s: S.ball((s * 0.1, -0.085, 0.215), (0.11, 0.095, 0.1), k=0.025))
    S.cut_ball((0, -0.02, 0.47), (0.3, 0.3, 0.17), dark, k=0.008)
    for x in (-0.14, -0.07, 0.0, 0.07, 0.14):
        S.limb([(x * 1.2, -0.165 + abs(x) * 0.35, 0.12), (x * 0.9, -0.148 + abs(x) * 0.35, -0.1), (x * 1.05, -0.15 + abs(x) * 0.35, -0.3)], 0.0085, silver, k=0.004)
    for k in range(5):
        S.both(lambda s: S.paint_line([(-s * 0.03, -0.18, 0.08 - k * 0.07), (s * 0.03, -0.18, 0.04 - k * 0.07)], 0.004, "#f0e8ff", 0.004))
    S.build("Rahibe_Bodice", m["cloth"], p.j["chest"], voxel=0.007)
    p.ball("chest", "Brooch", 0.036, E.EYE_VIOLET, (0, -0.19, 0.24), (1, 0.5, 1.3), segs=8)
    # porcelain face
    S = Sculpt("#f2ecf6", k=0.026)
    S.ball((0, 0.0, 0.2), (0.125, 0.135, 0.145)).ball((0, -0.045, 0.1), (0.085, 0.088, 0.085)).ball((0, -0.095, 0.035), (0.032, 0.03, 0.026))
    S.both(lambda s: S.ball((s * 0.066, -0.09, 0.13), (0.032, 0.028, 0.024), k=0.024))
    S.both(lambda s: S.limb([(s * 0.018, -0.13, 0.228), (s * 0.06, -0.125, 0.244), (s * 0.1, -0.095, 0.23)], [0.009, 0.01, 0.006], k=0.014))
    S.limb([(0, -0.128, 0.215), (0, -0.158, 0.137)], [0.01, 0.016], k=0.014)
    S.both(lambda s: S.cut_ball((s * 0.052, -0.135, 0.19), (0.034, 0.028, 0.019), "#0c0418", k=0.008, rot=(0, -s * 12, 0)))
    S.ball((0, -0.134, 0.092), (0.026, 0.014, 0.008), "#5a1450", k=0.005).ball((0, -0.132, 0.077), (0.021, 0.014, 0.0085), "#5a1450", k=0.005)
    S.paint_line([(-0.024, -0.146, 0.085), (0.024, -0.146, 0.085)], 0.0018, "#1c0418", 0.003)
    S.both(lambda s: S.paint_line([(s * 0.052, -0.145, 0.172), (s * 0.058, -0.13, 0.11), (s * 0.05, -0.11, 0.045)], [0.0065, 0.004, 0.002], "#2a0c4a", 0.004))
    S.cut_limb([(0.03, -0.12, 0.33), (0.05, -0.135, 0.29), (0.035, -0.142, 0.265), (0.07, -0.13, 0.235)], 0.004, "#3a2050", k=0.002)
    S.cut_limb([(0.05, -0.135, 0.29), (0.09, -0.11, 0.28)], 0.003, "#3a2050", k=0.002)
    S.build("Rahibe_Face", painted("Porcelain", rough=0.18, grain=0.06, scale=20, bump=0.05, edge=0.2), p.j["head"], voxel=0.0045)
    eyes(p, "head", E.EYE_VIOLET, 0.052, -0.128, 0.189, 0.0185, (1.4, 0.6, 0.65), tilt=14)
    S = Sculpt(dark, k=0.03)                            # veil framing the face
    S.ball((0, 0.05, 0.22), (0.185, 0.19, 0.21)).limb([(0, 0.07, 0.1), (0, 0.08, -0.12)], [0.17, 0.2], k=0.05).cut_ball((0, -0.13, 0.165), (0.128, 0.16, 0.175), "#0c0618", k=0.012)
    S.build("Rahibe_Veil", m["cloth"], p.j["head"], voxel=0.008)
    S = Sculpt(silver, k=0.004)                         # crescent crown, drops and a brow gem
    S.limb([(math.cos(a) * 0.27, -0.03, 0.44 + math.sin(a) * 0.24) for a in np.linspace(math.radians(-205), math.radians(25), 26)], [0.004 + 0.034 * math.sin(math.pi * k / 25) for k in range(26)])
    S.limb([(math.sin(a) * 0.17, 0.02 - math.cos(a) * 0.18, 0.335 - 0.03 * math.cos(a)) for a in np.linspace(-1.7, 1.7, 20)], 0.0135)
    for k in range(7):
        t = (k - 3) / 3
        S.limb([(t * 0.12, -0.165 + 0.06 * t * t, 0.31), (t * 0.12, -0.172 + 0.06 * t * t, 0.292 - 0.018 * (1 - abs(t)))], [0.005, 0.009], "#f4f0ff")
    S.build("Rahibe_Crown", m["plate"], p.j["head"], voxel=0.0065)
    p.ball("head", "BrowGem", 0.021, E.EYE_VIOLET, (0, -0.19, 0.305), (0.8, 0.6, 1.4), segs=8)
    rune = E.M("RahibeRune", "#c8a0ff", emit="#9060ff", strength=4.0)
    for k in range(16):
        a = 2 * math.pi * k / 16
        p.block("head", f"Halo{k}", (0.09 if k % 4 == 0 else 0.05, 0.015, 0.02), rune, (math.cos(a) * 0.44, 0.18, 0.27 + math.sin(a) * 0.44), (0, -math.degrees(a), 0))
    # raven-feather collar
    items = []
    for row, (rx, ln) in enumerate(((0.33, 0.3), (0.27, 0.22))):
        for k in range(26):
            a = math.radians(-28 + 236 * k / 25)
            o = np.array((math.cos(a), math.sin(a) * 0.6, 0))
            b = np.array((o[0] * rx * 0.8, 0.02 + o[1] * rx * 0.7, 0.42 + 0.03 * row))
            items.append((b, b + o * ln * 0.62 + np.array((0, 0, 0.13 + 0.05 * (k % 2) - 0.02 * row)), 0.036, ("#2c1c48", "#4a3474")[(k + row) % 2]))
    spikes("Rahibe_Feathers", items, m["cloth"], p.j["chest"], sides=4, base=0.6, tip=1.5)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        arm(p, side, m["flesh"], skin, (0.068, 0.062, 0.047, 0.054, 0.032), "#8a78b0", voxel=0.0065)
        S = Sculpt("#3a2264", k=0.003)                  # ribbon binding
        for k in range(5):
            z = -0.08 - k * 0.062
            S.limb([(-0.052, -0.02, z), (0, -0.057, z - 0.022), (0.052, -0.02, z - 0.044)], 0.0095)
        S.build(f"Rahibe_Ribbon{s}", m["cloth"], p.j["elbow" + side], voxel=0.006)
        S = Sculpt(silver, k=0.003)
        for z in (-0.17, -0.2):
            S.limb([(math.cos(a) * 0.066, math.sin(a) * 0.066, z) for a in np.linspace(0, 6.283, 18)], 0.01)
        S.build(f"Rahibe_Armlet{s}", m["plate"], p.j["shoulder" + side], voxel=0.006)
        cloth(f"Rahibe_Drape{s}", [(0.05, -0.14), (0.085, -0.22), (0.12, -0.4), (0.17, -0.66)], m["cloth"], p.j["shoulder" + side], loc=(s * 0.02, 0.07, 0), folds=6, depth=0.25, seed=70 + s, color=gown,
              tatter=0.13, cols=72, rows=30)
        hand(p, side, s, m["flesh"], skin, size=1.35, claw="#3a1c5c", claw_len=0.055, curl=0.9 if s < 0 else 0.35, spread=1.3, thick=0.72, nail="#3a1c5c")
    # staff: silver crescent holding a violet star
    S = Sculpt("#3a3048", k=0.006).limb([(0, -0.06, -0.95), (0, -0.06, 1.2)], 0.021)
    for z in (-0.3, 0.1, 0.55, 1.0):
        S.ball((0, -0.06, z), (0.036, 0.036, 0.026), silver, k=0.004)
    S.limb([(math.cos(a) * 0.17, -0.06, 1.38 + math.sin(a) * 0.17) for a in np.linspace(math.radians(-215), math.radians(35), 24)], [0.004 + 0.026 * math.sin(math.pi * k / 23) for k in range(24)], silver, k=0.004)
    S.build("Rahibe_Staff", m["plate"], p.j["handR"], voxel=0.0075)
    L.sphere("Rahibe_StaffOrb", 0.075, (0, -0.06, 1.42), material=E.EYE_VIOLET, segs=10, parent=p.j["handR"], smooth=False)
    underside(p, 0.6, -1.25, dark, m["cloth"])
    return E.boss_extras(p, E.EYE_VIOLET, seed=40, ichor=True), dict(cell=(64, 96), rows="boss", ortho=3.45, hip=1.3, float=True)


def boss_kiskrali():
    """Kis Krali: an old king the cold kept alive. Furrowed face, beard of icicles, gilded frost plate, fur and a rune sword."""
    m = mats()
    p = E.Puppet("KisKrali", hip=1.38, spine=0.35, chest=0.55, neck=0.08, shoulder=0.48, upper_arm=0.5, forearm=0.48, hip_w=0.22, thigh=0.62, shin=0.66)
    steel, dark, gold, cape, skin = "#8aa8d8", "#40548c", "#e0ac44", "#2c4aa0", "#a8c4dc"
    # cape and tassets
    cloth("KisKrali_Cape", [(0.42, 0.52), (0.5, 0.3), (0.56, -0.6), (0.68, -1.84)], m["cloth"], p.j["chest"], folds=15, depth=0.1, seed=2, color=cape, hem=gold, arc=190, squash=0.75, tatter=0.14,
          thick=0.02, cols=220, rows=60, hem_w=0.03)
    cloth("KisKrali_Skirt", [(0.3, 0.05), (0.35, -0.1), (0.38, -0.55)], m["cloth"], p.j["pelvis"], folds=11, depth=0.13, seed=4, color="#26386e", squash=0.72, tatter=0.08, hem=gold, hem_w=0.08)
    for s in (-1, 1):
        S = Sculpt(steel, k=0.008)
        for k in range(3):
            S.slab((s * (0.2 + 0.015 * k), -0.225 - 0.012 * k, -0.06 - k * 0.11), (0.25, 0.05, 0.135), rgb(steel) * (1.05 - 0.12 * k), r=0.022, rot=(-6, s * 8, s * 24))
            S.limb([(s * 0.095, -0.265 - 0.012 * k, -0.118 - k * 0.11), (s * 0.31, -0.2 - 0.012 * k, -0.135 - k * 0.11)], 0.012, gold, k=0.003)
        S.build(f"KisKrali_Tasset{s}", m["plate"], p.j["pelvis"], voxel=0.0085)
    panel("KisKrali_Tabard", 0.24, 0.28, (-0.27, 0.0), (-0.34, -0.85), m["cloth"], p.j["pelvis"], "#1c3078", gold, "cross", "#ffe08a", tatter=0.05)
    S = Sculpt(gold, k=0.008)
    S.limb([(math.cos(a) * 0.33, math.sin(a) * 0.235, 0.03) for a in np.linspace(0, 6.283, 30)], 0.045, "#5a3a24")
    S.ball((0, -0.26, 0.03), (0.1, 0.04, 0.09)).ball((0, -0.285, 0.03), (0.06, 0.03, 0.055), "#2a4080", k=0.004)
    S.both(lambda s: S.ball((s * 0.19, -0.215, 0.03), (0.04, 0.03, 0.045), k=0.004))
    S.build("KisKrali_Belt", m["gold"], p.j["pelvis"], voxel=0.0085)
    p.ball("pelvis", "BeltGem", 0.034, E.ICE_GLOW, (0, -0.31, 0.03), segs=8)
    # waist lames and cuirass with filigree
    S = Sculpt(dark, k=0.01)
    for k in range(4):
        S.ball((0, 0, 0.02 + k * 0.095), (0.3 + 0.012 * k, 0.215, 0.07), rgb(dark) * (0.85 + 0.12 * k), k=0.006)
    S.build("KisKrali_Waist", m["plate"], p.j["spine"], voxel=0.01)
    S = Sculpt(steel, k=0.03)
    S.ball((0, 0, 0.26), (0.47, 0.28, 0.3)).ball((0, 0, 0.06), (0.37, 0.245, 0.17))
    S.both(lambda s: S.ball((s * 0.18, -0.16, 0.29), (0.19, 0.135, 0.17), k=0.025))
    S.limb([(0, -0.262, 0.5), (0, -0.305, 0.25), (0, -0.27, 0.0)], [0.02, 0.025, 0.018], rgb(steel) * 1.3, k=0.03)
    S.limb([(0, -0.31, 0.43), (0, -0.33, 0.02)], 0.022, gold, k=0.004).limb([(-0.17, -0.3, 0.31), (0, -0.33, 0.325), (0.17, -0.3, 0.31)], 0.021, gold, k=0.004)
    for e in ((0, -0.31, 0.45), (0, -0.325, 0.0), (-0.19, -0.295, 0.31), (0.19, -0.295, 0.31)):
        S.ball(e, 0.034, gold, k=0.004)
    for s in (-1, 1):                                   # filigree scrolls
        S.limb([(s * (0.2 + math.cos(a) * (0.075 - a * 0.009)), -0.3 + 0.13 * (0.2 + math.cos(a) * 0.07) ** 2 * 6, 0.17 + math.sin(a) * (0.075 - a * 0.009)) for a in np.linspace(0, 6.0, 18)], 0.0085, gold, k=0.003)
        S.limb([(s * 0.07, -0.27, 0.53), (s * 0.27, -0.24, 0.47), (s * 0.4, -0.14, 0.33)], 0.017, gold, k=0.004)
        S.limb([(s * 0.03, -0.262, -0.075), (s * 0.23, -0.2, -0.04), (s * 0.36, -0.08, 0.05)], 0.018, gold, k=0.004)
    S.build("KisKrali_Cuirass", m["plate"], p.j["chest"], voxel=0.009)
    p.ball("chest", "CrossGem", 0.036, E.ICE_GLOW, (0, -0.352, 0.322), segs=8)
    fur("KisKrali_Fur", oval(0.38, 0.26, 0.52, 0.07), m["fur"], p.j["chest"], seed=11, count=210, length=0.2, r=0.05, col="#dfe7f6", down=0.65)
    fur("KisKrali_Fur2", oval(0.26, 0.19, 0.59, 0.06), m["fur"], p.j["chest"], seed=12, count=130, length=0.15, r=0.042, col="#ffffff", down=0.45)
    # the face
    S = Sculpt(skin, k=0.032)
    S.ball((0, 0.0, 0.2), (0.15, 0.165, 0.17)).ball((0, -0.05, 0.08), (0.12, 0.115, 0.1))
    S.both(lambda s: S.ball((s * 0.088, -0.115, 0.145), (0.044, 0.036, 0.028), rot=(0, s * 24, 0), k=0.02))
    S.both(lambda s: S.limb([(s * 0.012, -0.165, 0.222), (s * 0.115, -0.125, 0.265)], [0.027, 0.024], k=0.016))
    S.limb([(0, -0.155, 0.225), (0, -0.212, 0.152), (0, -0.198, 0.135)], [0.018, 0.028, 0.024], k=0.018)
    S.both(lambda s: S.ball((s * 0.026, -0.18, 0.137), (0.017, 0.02, 0.015), k=0.01))
    S.both(lambda s: S.cut_ball((s * 0.064, -0.16, 0.195), (0.043, 0.038, 0.029), "#0c1830", k=0.012))
    S.both(lambda s: S.cut_ball((s * 0.09, -0.125, 0.095), (0.024, 0.03, 0.045), "#64849e", k=0.024))
    for k in range(3):
        S.paint_line([(-0.075, -0.145, 0.295 + k * 0.022), (0, -0.165, 0.288 + k * 0.022), (0.075, -0.145, 0.295 + k * 0.022)], 0.004, "#5a7896", 0.007)
    S.both(lambda s: S.paint_line([(s * 0.035, -0.18, 0.14), (s * 0.07, -0.15, 0.085)], 0.005, "#54708c", 0.009))
    S.both(lambda s: S.paint_line([(s * 0.012, -0.18, 0.235), (s * 0.016, -0.175, 0.265)], 0.004, "#54708c", 0.006))
    S.paint((0, -0.21, 0.15), 0.03, "#7a9cc8", 0.03)
    S.build("KisKrali_Face", m["flesh"], p.j["head"], voxel=0.0055)
    eyes(p, "head", E.EYE_ICE, 0.063, -0.158, 0.194, 0.024, tilt=18)
    rng = random.Random(4)
    it = []
    for row, (y, z, ln, n) in enumerate(((-0.15, 0.09, 0.34, 15), (-0.175, 0.095, 0.27, 13), (-0.19, 0.1, 0.17, 9))):   # beard
        for k in range(n):
            t = k / (n - 1) * 2 - 1
            a = (t * 0.125, y + 0.09 * t * t, z + 0.045 * t * t - 0.02 * row)
            it.append((a, (t * 0.1 + rng.uniform(-0.012, 0.012), y - 0.05 + 0.05 * t * t, a[2] - ln * (1 - 0.45 * t * t) * rng.uniform(0.85, 1.1)), 0.02, ("#bfe4ff", "#e8f6ff", "#93c8f0")[k % 3]))
    for s in (-1, 1):                                   # moustache, eyebrows, long hair
        for k in range(6):
            it.append(((s * (0.008 + k * 0.012), -0.205 + k * 0.004, 0.118), (s * (0.075 + k * 0.014), -0.185, 0.035 - k * 0.012), 0.013, "#f4fbff"))
        for k in range(5):
            it.append(((s * (0.02 + k * 0.02), -0.187 + k * 0.007, 0.24 + k * 0.006), (s * (0.06 + k * 0.026), -0.185 + k * 0.01, 0.272 + k * 0.007), 0.0125, "#e8f4ff"))
        for k in range(9):
            it.append(((s * 0.145, -0.07 + k * 0.022, 0.26), (s * (0.2 + 0.012 * (k % 3)), -0.12 + k * 0.022, -0.12 - 0.03 * (k % 4)), 0.026, ("#cfe6f8", "#a8ccec")[k % 2]))
    spikes("KisKrali_Beard", it, m["ice"], p.j["head"], sides=5, base=0.8, tip=1.25)
    # crown: engraved gold ring, jewels, tall ice points
    S = Sculpt(gold, k=0.006)
    for z, r in ((0.3, 0.018), (0.365, 0.016)):
        S.limb([(math.cos(a) * 0.17, math.sin(a) * 0.182, z) for a in np.linspace(0, 6.283, 34)], r)
    S.limb([(math.cos(a) * 0.166, math.sin(a) * 0.178, 0.333) for a in np.linspace(0, 6.283, 34)], 0.026, "#b8842c", k=0.003)
    for k in range(9):
        a = math.radians(-90 + (k - 4) * 21)
        h = 0.16 if k == 4 else 0.11 if k % 2 == 0 else 0.075
        S.limb([(math.cos(a) * 0.176, math.sin(a) * 0.188, 0.37), (math.cos(a) * 0.19, math.sin(a) * 0.2, 0.37 + h)], [0.027, 0.007])
        S.ball((math.cos(a) * 0.19, math.sin(a) * 0.202, 0.375 + h), 0.0125, "#fff0c0", k=0.002)
    S.build("KisKrali_Crown", m["gold"], p.j["head"], voxel=0.0065)
    for k in range(5):
        a = math.radians(-90 + (k - 2) * 33)
        p.ball("head", f"Jewel{k}", 0.024 if k == 2 else 0.017, E.ICE_GLOW if k % 2 == 0 else E.M("KingRuby", "#ff5a7a", emit="#ff2850", strength=2.0), (math.cos(a) * 0.196, math.sin(a) * 0.21, 0.333), segs=8)
    spikes("KisKrali_IceCrown", [((math.cos(a) * 0.155, math.sin(a) * 0.165, 0.36), (math.cos(a) * 0.25, math.sin(a) * 0.23, 0.36 + (0.38 if k == 5 else 0.3 if k % 2 else 0.2)), 0.034, "#b8f2ff")
                                 for k, a in enumerate(np.linspace(math.radians(-185), math.radians(5), 11))], m["ice"], p.j["head"], sides=5)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        plate_limb(p, "shoulder" + side, f"Rerebrace{s}", 0.48, 0.14, 0.115, dark, gold, m, bands=2)
        pauldron(p, side, steel, gold, 0.275, 3, m)
        spikes(f"KisKrali_Shards{s}", [((s * (0.0 + k * 0.095), 0.02 - 0.03 * k, 0.2 - 0.03 * k), (s * (0.05 + k * 0.17), -0.02, 0.62 - k * 0.11), 0.05 - 0.006 * k, "#a0e4ff") for k in range(4)],
               m["ice"], p.j["shoulder" + side], sides=6)
        plate_limb(p, "elbow" + side, f"Vambrace{s}", 0.44, 0.145, 0.105, steel, gold, m, bands=3)
        spikes(f"KisKrali_Elbow{s}", [((s * 0.11, 0.0, 0.0), (s * 0.25, 0.02, 0.09), 0.045, "#c8dcf4")], m["plate"], p.j["elbow" + side], sides=6)
        gauntlet(p, side, s, "#7088bc", gold, m, 2.0)
        plate_limb(p, "hip" + side, f"Cuisse{s}", 0.58, 0.165, 0.135, dark, gold, m, bands=2, voxel=0.01)
        plate_limb(p, "knee" + side, f"Greave{s}", 0.6, 0.15, 0.112, steel, gold, m, bands=3, knee="#b8cef0", voxel=0.0095)
        sabaton(p, side, s, steel, gold, m, 0.13, 0.24)
    # the sword: fullered ice blade with glowing runes, winged guard, wrapped grip
    S = Sculpt("#8cdcff", k=0.006)
    S.limb([(0, -0.07, -0.24), (0, -0.07, -1.0), (0, -0.07, -1.62)], [0.02, 0.018, 0.003])
    S.both(lambda s: S.limb([(s * 0.034, -0.07, -0.24), (s * 0.03, -0.07, -1.0), (0, -0.07, -1.64)], [0.034, 0.03, 0.002], k=0.012))
    S.build("KisKrali_Blade", m["ice"], p.j["handR"], voxel=0.0095)
    for k in range(7):
        p.block("handR", f"SwordRune{k}", (0.02 if k % 2 else 0.034, 0.05, 0.075), E.ICE_GLOW, (0, -0.075, -0.36 - k * 0.15), (0, 45 if k % 2 else 0, 0))
    S = Sculpt(gold, k=0.008)
    S.both(lambda s: S.limb([(0, -0.07, -0.2), (s * 0.14, -0.07, -0.205), (s * 0.23, -0.07, -0.28)], [0.036, 0.027, 0.008]))
    S.limb([(0, -0.07, -0.2), (0, -0.07, 0.09)], 0.024, "#3a2a50", k=0.004).ball((0, -0.07, 0.12), 0.042, k=0.004).ball((0, -0.085, -0.2), (0.05, 0.04, 0.05), k=0.006)
    S.build("KisKrali_Hilt", m["gold"], p.j["handR"], voxel=0.0075)
    p.ball("handR", "HiltGem", 0.027, E.ICE_GLOW, (0, -0.13, -0.2), segs=8)
    return E.boss_extras(p, E.ICE_GLOW, seed=50, ichor=True), dict(cell=(64, 96), rows="boss", ortho=3.75, hip=1.38)
