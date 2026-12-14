"""Cold Inferno - enemies and bosses, modelled in Blender and rendered into the sprite sheets.

Every enemy is a jointed puppet (empties for pelvis, spine, chest, head, arms and legs) dressed with
primitive parts. Poses drive the animation rows that the Unreal scripts slice into flipbooks:

    regular enemies : row 0 Walk x4, 1 Attack x3, 2 Pain x1, 3 Death x4
    Pas Rahibi      : row 0 Walk x4, 1 Cast x2 (spare), 2 Attack x2, 3 Pain x1, 4 Death x4
    bosses          : row 0 Walk x4, 1 Attack x3, 2 Ring x3, 3 Slam x3, 4 Summon x2, 5 Pain x1, 6 Death x5

Frames go to SourceArt/ColdInferno/Blender/Enemies/raw/<Name>/<row>_<col>.png with a layout.json;
Tools/Blender/ci_pixelize.py enemies builds T_<Sheet>.png from them. Cells are ART_X (4) times the
original design size; the Unreal scripts divide body_scale by the same factor.

Characters face the camera (-Y). X is the character's left, Z is up, 1 unit = 1 metre.
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals()
                else r"C:\Users\user\Documents\Unreal Projects\Doomlike\Tools\Blender")
import importlib
import ci_lib as L
importlib.reload(L)

OUT = os.path.join(L.RAW, "Enemies", "raw")
ART_X = 4          # final cell = design cell x ART_X
SUPER = 2          # raw render = final cell x SUPER
R = math.radians


def M(name, hex_color, metal=0.0, rough=0.6, emit=None, strength=0.0, grain=None):
    """Enemy material; non-glowing surfaces get a noise grain for texture detail."""
    if grain is None:
        grain = 0.0 if emit else 0.35
    return L.mat("E_" + name, L.hex_rgb(hex_color), metal=metal, rough=rough,
                 emit=L.hex_rgb(emit) if emit else None, strength=strength, grain=grain, grain_scale=18.0)


# ------------------------------------------------------------------ shared materials
BLOOD = M("Blood", "#8a0c10", rough=0.3)
BLOOD_DARK = M("BloodDark", "#4a0608", rough=0.3)
ICHOR = M("Ichor", "#1d3a66", rough=0.2, emit="#2a6cff", strength=0.6)
BONE = M("Bone", "#d8ccb0")
BONE_DARK = M("BoneDark", "#9c8f74")
EYE_ICE = M("EyeIce", "#a8f4ff", emit="#7fe8ff", strength=8.0)
EYE_EMBER = M("EyeEmber", "#ffb060", emit="#ff8a30", strength=8.0)
EYE_VIOLET = M("EyeViolet", "#e0b0ff", emit="#b070ff", strength=8.0)
EYE_GREEN = M("EyeGreen", "#b0ff90", emit="#70ff50", strength=8.0)
GOLD = M("Gold", "#d4a24c", metal=0.6, rough=0.35)
IRON = M("Iron", "#3a3f4a", metal=0.6, rough=0.45)
IRON_LIGHT = M("IronLight", "#7d8796", metal=0.6, rough=0.4)
RUST = M("Rust", "#8a4a2a", metal=0.3, rough=0.7)
ICE = M("Ice", "#7fd0f0", rough=0.15, emit="#3aa8e8", strength=0.5)
ICE_GLOW = M("IceGlow", "#a0f0ff", emit="#6fe0ff", strength=6.0)
SHADOW = M("Shadow", "#0c0a14", rough=0.9)


# ------------------------------------------------------------------ puppet
class Puppet:
    """Joint hierarchy with named empties; parts are parented to joints."""

    def __init__(self, name, hip=0.95, spine=0.28, chest=0.32, neck=0.1, shoulder=0.24, upper_arm=0.32, forearm=0.3,
                 hip_w=0.11, thigh=0.45, shin=0.45):
        self.name = name
        self.dims = dict(hip=hip, spine=spine, chest=chest, neck=neck, shoulder=shoulder, upper_arm=upper_arm, forearm=forearm,
                         hip_w=hip_w, thigh=thigh, shin=shin)
        self.root = L.empty(name + "_Root")
        j = {}
        j["pelvis"] = L.empty(name + "_Pelvis", (0, 0, hip), parent=self.root)
        j["spine"] = L.empty(name + "_Spine", (0, 0, 0.02), parent=j["pelvis"])
        j["chest"] = L.empty(name + "_Chest", (0, 0, spine), parent=j["spine"])
        j["neck"] = L.empty(name + "_Neck", (0, 0, chest), parent=j["chest"])
        j["head"] = L.empty(name + "_Head", (0, 0, neck), parent=j["neck"])
        for side, s in (("L", 1), ("R", -1)):
            j["shoulder" + side] = L.empty(f"{name}_Shoulder{side}", (s * shoulder, 0, chest * 0.85), parent=j["chest"])
            j["elbow" + side] = L.empty(f"{name}_Elbow{side}", (0, 0, -upper_arm), parent=j["shoulder" + side])
            j["hand" + side] = L.empty(f"{name}_Hand{side}", (0, 0, -forearm), parent=j["elbow" + side])
            j["hip" + side] = L.empty(f"{name}_Hip{side}", (s * hip_w, 0, -0.04), parent=j["pelvis"])
            j["knee" + side] = L.empty(f"{name}_Knee{side}", (0, 0, -thigh), parent=j["hip" + side])
            j["foot" + side] = L.empty(f"{name}_Foot{side}", (0, 0, -shin), parent=j["knee" + side])
        self.j = j
        self.extra = {}       # named objects animations may toggle (glows, projectiles)
        self.rest = {k: (tuple(v.location), tuple(v.rotation_euler)) for k, v in j.items()}
        self.root_rest = tuple(self.root.location)

    # part helpers: a part hangs from a joint
    def limb(self, joint, name, r0, r1, length, material, verts=10, offset=(0, 0, 0)):
        return L.cyl(f"{self.name}_{name}", r0, length, (offset[0], offset[1], offset[2] - length / 2), material=material, verts=verts,
                     radius2=r1, parent=self.j[joint])

    def ball(self, joint, name, r, material, loc=(0, 0, 0), scale=(1, 1, 1), segs=12, smooth=True):
        return L.sphere(f"{self.name}_{name}", r, loc, scale, material=material, segs=segs, parent=self.j[joint], smooth=smooth)

    def block(self, joint, name, size, material, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0):
        return L.box(f"{self.name}_{name}", size, loc, rot, material=material, bevel=bevel, parent=self.j[joint])

    def cone(self, joint, name, r0, r1, depth, material, loc=(0, 0, 0), rot=(0, 0, 0), verts=12, smooth=True):
        return L.cyl(f"{self.name}_{name}", r0, depth, loc, rot, material=material, verts=verts, radius2=r1, parent=self.j[joint],
                     smooth=smooth)

    def lathe(self, joint, name, profile, material, loc=(0, 0, 0), rot=(0, 0, 0), segs=16):
        return L.lathe(f"{self.name}_{name}", profile, loc, rot, material=material, segs=segs, parent=self.j[joint])

    # posing
    def reset(self):
        for k, (loc, rot) in self.rest.items():
            self.j[k].location = loc
            self.j[k].rotation_euler = rot
        self.root.location = self.root_rest
        self.root.rotation_euler = (0, 0, 0)
        for ob in self.extra.values():
            L.set_visible([ob] if not isinstance(ob, list) else ob, False)

    def pose(self, rot=None, root=(0, 0, 0), root_rot=(0, 0, 0), show=()):
        """rot: {joint: (x, y, z) degrees}; root: offset from rest; show: extra objects to reveal."""
        self.reset()
        for k, v in (rot or {}).items():
            self.j[k].rotation_euler = Euler((R(v[0]), R(v[1]), R(v[2])))
        self.root.location = Vector(self.root_rest) + Vector(root)
        self.root.rotation_euler = Euler((R(root_rot[0]), R(root_rot[1]), R(root_rot[2])))
        for name in show:
            ob = self.extra.get(name)
            if ob is not None:
                L.set_visible(ob if isinstance(ob, list) else [ob], True)


# ------------------------------------------------------------------ generic poses
def walk(i, stride=24, arm=18, bob=0.03, lean=4):
    """4-frame walk cycle readable from the front: legs lift alternately, arms counter-swing, body sways."""
    ph = [0, 1, 0, -1][i]           # contact, left up, contact, right up
    up_l = max(ph, 0)
    up_r = max(-ph, 0)
    return dict(rot={
        "hipL": (-stride * up_l, 0, 0), "kneeL": (stride * 1.8 * up_l, 0, 0),
        "hipR": (-stride * up_r, 0, 0), "kneeR": (stride * 1.8 * up_r, 0, 0),
        "shoulderL": (arm * ph, 0, -6), "shoulderR": (-arm * ph, 0, 6),
        "elbowL": (-20, 0, 0), "elbowR": (-20, 0, 0),
        "spine": (lean, -3 * ph, 0), "head": (0, 3 * ph, 0),
    }, root=(0.02 * ph, 0, -bob * (1 - abs(ph))))


def melee(i):
    """Claw strike: raise (wind-up), slash down across, recover."""
    k = [(-150, -40), (-40, 25), (-70, 0)][i]
    return dict(rot={
        "shoulderR": (k[0], k[1], 0), "elbowR": (-40 if i == 0 else -10, 0, 0),
        "shoulderL": (k[0] * 0.6, -k[1] * 0.6 if i else 30, 0), "elbowL": (-30, 0, 0),
        "spine": (-8 if i == 0 else 14, 0, 0), "head": (-6 if i == 0 else 8, 0, 0),
        "hipL": (-10, 0, 0), "kneeL": (20, 0, 0),
    }, root=(0, -0.05 * i, 0))


def cast(i, n=3):
    """Ranged spell: hand drawn back, thrust forward with a glow, settle."""
    k = [(-60, 50, -50), (-95, 15, -10), (-80, 25, -20)][min(i, 2)]
    return dict(rot={
        "shoulderR": (k[0], k[1] * 0.4, 0), "elbowR": (k[2], 0, 0),
        "shoulderL": (-20, 0, 10), "elbowL": (-40, 0, 0),
        "spine": (6 if i else -6, 0, 0), "head": (4, 0, 0),
    }, show=("spell",) if i == 1 or (n == 2 and i == 0) else ())


def pain():
    return dict(rot={"spine": (-16, 8, 0), "head": (-18, -10, 0), "shoulderL": (-30, 0, 40), "shoulderR": (-30, 0, -40),
                     "elbowL": (-30, 0, 0), "elbowR": (-30, 0, 0), "kneeL": (12, 0, 0), "kneeR": (12, 0, 0)},
                root=(0.03, 0.04, -0.02))


def death(i, hip, n=4):
    """Knees buckle, the body twists and falls sideways, then lies in a pool with gore chunks."""
    t = i / (n - 1)
    fall = 82 * max(0.0, (t - 0.25) / 0.75) ** 1.2
    return dict(rot={
        "spine": (-20 * t, 10 * t, 0), "head": (-25 * t, 20 * t, 0),
        "shoulderL": (-60 * t, 0, 70 * t), "shoulderR": (-30 * t, 0, -100 * t),
        "kneeL": (60 * min(1, t * 2), 0, 0), "kneeR": (40 * min(1, t * 2), 0, 0),
        "hipL": (-30 * t, 0, 0), "hipR": (-10 * t, 0, 0),
    }, root=(0.0, 0, -hip * 0.3 * min(1, t * 1.6) * (1 - fall / 82) + 0.12 * (fall / 82)), root_rot=(-fall, 0, 0),
        show=(("gore%d" % i,) if i else ()) + (("pool",) if i >= n - 2 else ()))


# ------------------------------------------------------------------ gore
def add_gore(p, frames, spread=0.6, pool_r=0.5, ichor=False, seed=1):
    """Gore chunks and spray (shown in death frames 1..) plus a blood pool for the last frames."""
    rng = random.Random(seed)
    col = ICHOR if ichor else BLOOD
    for i in range(1, frames):
        obs = []
        for k in range(10 + i * 3):
            a = rng.uniform(0, 2 * math.pi)
            d = spread * (0.3 + 0.7 * i / frames) * rng.uniform(0.3, 1.0)
            loc = (math.cos(a) * d, -0.3, p.dims["hip"] * rng.uniform(0.3, 1.6) * (1.2 - i / frames))
            s = rng.uniform(0.03, 0.07)
            obs.append(L.box(f"{p.name}_Gore{i}_{k}", (s, s, s), loc, (rng.uniform(0, 90), rng.uniform(0, 90), 0),
                             material=col if k % 3 else (BONE if not ichor else ICE), parent=p.root))
        for ob in obs:
            ob.parent = None   # gore stays put while the body falls
            ob.location = ob.location + p.root.location
        p.extra[f"gore{i}"] = obs
    pool = L.cyl(f"{p.name}_Pool", pool_r, 0.01, (0.0, 0.3, 0.005), material=BLOOD_DARK if not ichor else ICHOR, verts=14)
    splats = [L.cyl(f"{p.name}_Splat{k}", pool_r * rng.uniform(0.15, 0.3), 0.012,
                    (rng.uniform(-pool_r, pool_r) * 1.4, rng.uniform(0.0, 0.6), 0.006), material=col, verts=8)
              for k in range(6)]
    p.extra["pool"] = [pool] + splats


# ------------------------------------------------------------------ 1. Kultist (hooded frost cultist, ranged)
def kultist():
    p = Puppet("Kultist", hip=0.9, chest=0.34, shoulder=0.22, upper_arm=0.3, forearm=0.28)
    robe = M("KultistRobe", "#2a2f6e", rough=0.8)
    robe_dark = M("KultistRobeDark", "#161942", rough=0.85)
    trim = M("KultistTrim", "#8a7a3a", metal=0.4, rough=0.5)
    p.lathe("pelvis", "Robe", [(0.0, -0.9), (0.42, -0.88), (0.34, -0.5), (0.25, -0.1), (0.2, 0.05), (0.0, 0.05)], robe)
    p.lathe("pelvis", "Robe_Hem", [(0.43, -0.9), (0.44, -0.84), (0.0, -0.84)], trim)
    p.block("pelvis", "Belt", (0.42, 0.3, 0.07), trim, (0, 0, 0.02))
    p.block("pelvis", "Belt_Skull", (0.08, 0.04, 0.08), BONE, (0, -0.16, 0.01))
    p.block("pelvis", "Robe_Front", (0.14, 0.04, 0.82), robe_dark, (0, -0.36, -0.45), (-12, 0, 0))
    for k in range(3):
        p.block("pelvis", f"Robe_Rune{k}", (0.06, 0.05, 0.06), trim, (0, -0.37, -0.25 - k * 0.2), (-12, 45, 0))
    p.lathe("chest", "Torso", [(0.0, -0.3), (0.22, -0.3), (0.26, 0.0), (0.24, 0.3), (0.12, 0.38), (0.0, 0.38)], robe)
    p.block("chest", "Sash", (0.06, 0.04, 0.5), trim, (0.06, -0.21, 0.05), (0, 22, 0))
    # hood with darkness and glowing eyes
    p.lathe("head", "Hood", [(0.0, -0.05), (0.2, -0.05), (0.21, 0.12), (0.16, 0.26), (0.05, 0.36), (0.0, 0.38)], robe_dark,
            loc=(0, 0.02, 0))
    p.ball("head", "Face", 0.13, SHADOW, (0, -0.17, 0.1), (0.95, 0.4, 1.05))
    for s in (-1, 1):
        p.ball("head", f"Eye{s}", 0.028, EYE_ICE, (s * 0.05, -0.225, 0.12), (1.3, 0.5, 0.8), segs=8)
        p.limb(f"shoulder{'L' if s > 0 else 'R'}", f"Sleeve{s}", 0.09, 0.12, 0.3, robe)
        p.limb(f"elbow{'L' if s > 0 else 'R'}", f"Fore{s}", 0.1, 0.13, 0.26, robe)
        p.ball(f"hand{'L' if s > 0 else 'R'}", f"Hand{s}", 0.06, BONE, (0, 0, -0.02), (0.8, 0.8, 1.2))
    # bone charms on the belt and a frost lantern
    for k, x in enumerate((-0.14, 0.15)):
        p.block("pelvis", f"Charm{k}", (0.04, 0.03, 0.12), BONE_DARK, (x, -0.17, -0.1))
    p.extra["spell"] = [p.ball("handR", "Spell", 0.12, EYE_ICE, (0, -0.1, -0.12), segs=10),
                        p.ball("handR", "Spell_Halo", 0.2, ICE, (0, -0.06, -0.12), (1, 0.3, 1), segs=12)]
    add_gore(p, 4, seed=2)
    return p, dict(cell=(32, 48), rows="enemy", ortho=2.2, hip=0.9, attack="cast")


# ------------------------------------------------------------------ 2. Kosucu (runner demon)
def kosucu():
    p = Puppet("Kosucu", hip=0.92, spine=0.25, chest=0.3, shoulder=0.24, upper_arm=0.36, forearm=0.36, thigh=0.46, shin=0.48)
    skin = M("KosucuSkin", "#3e7a3a", rough=0.6)
    skin_dark = M("KosucuSkinDark", "#1f4422", rough=0.7)
    belly = M("KosucuBelly", "#8aa868", rough=0.6)
    horn = M("KosucuHorn", "#e0d2b0", rough=0.5)
    p.ball("pelvis", "Hips", 0.15, skin_dark, (0, 0, 0.02), (1.3, 0.9, 0.8))
    p.ball("spine", "Waist", 0.13, skin, (0, 0, 0.14), (1.1, 0.8, 1.2))
    p.ball("chest", "Ribs", 0.22, skin, (0, 0, 0.1), (1.35, 0.9, 1.05))
    for k in range(4):
        p.block("chest", f"Rib{k}", (0.26 - k * 0.02, 0.03, 0.025), belly, (0, -0.16, 0.16 - k * 0.07))
    p.ball("head", "Skull", 0.13, skin, (0, -0.02, 0.1), (1.0, 1.1, 1.0))
    p.ball("head", "Jaw", 0.1, skin_dark, (0, -0.1, 0.02), (1.1, 0.8, 0.6))
    for k in range(6):
        p.cone("head", f"Tooth{k}", 0.012, 0.0, 0.04, BONE, (-0.06 + k * 0.024, -0.18, 0.04), (180, 0, 0), verts=4, smooth=False)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        p.ball("head", f"Eye{s}", 0.025, EYE_EMBER, (s * 0.055, -0.115, 0.14), (1.3, 0.5, 0.7), segs=8)
        p.cone("head", f"Horn{s}", 0.04, 0.0, 0.32, horn, (s * 0.12, 0, 0.3), (0, s * 35, 0), verts=8)
        p.limb("shoulder" + side, f"Arm{s}", 0.09, 0.07, 0.36, skin)
        p.limb("elbow" + side, f"Fore{s}", 0.075, 0.06, 0.36, skin)
        for c in range(3):
            p.cone("hand" + side, f"Claw{s}{c}", 0.02, 0.0, 0.16, horn, (-0.03 + c * 0.03, -0.02, -0.08), (180, 0, 0), verts=4,
                   smooth=False)
        p.limb("hip" + side, f"Thigh{s}", 0.13, 0.085, 0.46, skin)
        p.limb("knee" + side, f"Shin{s}", 0.085, 0.055, 0.48, skin_dark)
        p.block("foot" + side, f"Foot{s}", (0.1, 0.2, 0.05), skin_dark, (0, -0.06, 0.02))
        p.ball("shoulder" + side, f"Spikes{s}", 0.08, horn, (0, 0, 0.04), (0.8, 0.8, 1.4), segs=6, smooth=False)
    add_gore(p, 4, seed=3)
    return p, dict(cell=(32, 48), rows="enemy", ortho=2.4, hip=0.92)


# ------------------------------------------------------------------ 3. Bombaci (frost bomber with a keg)
def bombaci():
    p = Puppet("Bombaci", hip=0.55, spine=0.2, chest=0.28, neck=0.06, shoulder=0.26, upper_arm=0.28, forearm=0.26, hip_w=0.14,
               thigh=0.28, shin=0.27)
    skin = M("BombaciSkin", "#7c97ad", rough=0.6)
    skin_dark = M("BombaciSkinDark", "#4b6276", rough=0.7)
    keg = M("BombaciKeg", "#3a3d4c", metal=0.4, rough=0.5)
    p.ball("pelvis", "Belly", 0.3, skin, (0, -0.02, 0.15), (1.0, 0.9, 0.95))
    p.ball("chest", "Chest", 0.28, skin, (0, 0, 0.05), (1.1, 0.9, 0.85))
    p.block("chest", "Strap", (0.06, 0.04, 0.6), M("BombaciStrap", "#5a3a22"), (0.05, -0.26, 0.0), (0, 30, 0))
    p.ball("head", "Head", 0.17, skin, (0, -0.06, 0.1), (1.15, 1.0, 0.9))
    p.block("head", "Grin", (0.16, 0.02, 0.03), SHADOW, (0, -0.22, 0.04))
    for k in range(5):
        p.block("head", f"GrinTooth{k}", (0.02, 0.01, 0.022), BONE, (-0.06 + k * 0.03, -0.232, 0.045))
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        p.ball("head", f"Eye{s}", 0.03, EYE_ICE, (s * 0.065, -0.2, 0.13), (1.2, 0.5, 0.8), segs=8)
        p.cone("head", f"Ear{s}", 0.05, 0.0, 0.16, skin_dark, (s * 0.19, -0.02, 0.15), (0, s * 70, 0), verts=6)
        p.limb("shoulder" + side, f"Arm{s}", 0.08, 0.07, 0.28, skin)
        p.limb("elbow" + side, f"Fore{s}", 0.07, 0.08, 0.26, skin)
        p.ball("hand" + side, f"Fist{s}", 0.08, skin_dark)
        p.limb("hip" + side, f"Thigh{s}", 0.1, 0.08, 0.28, skin_dark)
        p.limb("knee" + side, f"Shin{s}", 0.08, 0.07, 0.27, skin_dark)
        p.block("foot" + side, f"Foot{s}", (0.14, 0.2, 0.06), keg, (0, -0.05, 0.02))
    # the frost keg on the back, banded, with a lit fuse
    p.cone("chest", "Keg", 0.22, 0.22, 0.55, keg, (0.2, 0.3, 0.1), (0, 0, 0), verts=14)
    for k, z in enumerate((-0.12, 0.1, 0.3)):
        p.cone("chest", f"Keg_Band{k}", 0.235, 0.235, 0.05, ICE_GLOW, (0.2, 0.3, z), verts=14)
    p.cone("chest", "Fuse", 0.015, 0.015, 0.25, M("Fuse", "#a08860"), (0.27, 0.3, 0.48), (0, 25, 0), verts=6)
    p.ball("chest", "Spark", 0.05, EYE_EMBER, (0.32, 0.3, 0.6), segs=8)
    p.extra["spell"] = [p.ball("chest", "Charge", 0.45, M("BombCharge", "#c8f4ff", emit="#a0f0ff", strength=3.0), (0.05, 0.2, 0.1),
                               segs=14)]
    add_gore(p, 4, ichor=True, seed=4, spread=0.9)
    return p, dict(cell=(32, 48), rows="enemy", ortho=1.75, hip=0.55, attack="charge")


# ------------------------------------------------------------------ 4. Golge (shade: floating tattered wraith)
def golge():
    p = Puppet("Golge", hip=0.75, chest=0.34, shoulder=0.24, upper_arm=0.36, forearm=0.34)
    cloth = M("GolgeCloth", "#3a2552", rough=0.9)
    cloth_dark = M("GolgeClothDark", "#1a1028", rough=0.95)
    rng = random.Random(7)
    pts = [(0.0, -0.75), (0.38, -0.75)]
    p.lathe("pelvis", "Shroud", pts + [(0.3, -0.4), (0.24, -0.05), (0.22, 0.05), (0.0, 0.05)], cloth)
    for k in range(9):  # tattered strips
        a = 2 * math.pi * k / 9
        p.block("pelvis", f"Tatter{k}", (0.1, 0.03, rng.uniform(0.25, 0.45)), cloth_dark,
                (math.cos(a) * 0.34, math.sin(a) * 0.34, -0.85), (rng.uniform(-15, 15), 0, math.degrees(a) + 90))
    p.lathe("chest", "Torso", [(0.0, -0.3), (0.24, -0.3), (0.27, 0.05), (0.2, 0.32), (0.0, 0.36)], cloth)
    p.lathe("head", "Hood", [(0.0, -0.05), (0.21, -0.05), (0.22, 0.14), (0.14, 0.3), (0.0, 0.42)], cloth_dark, (0, 0.03, 0))
    p.ball("head", "Void", 0.14, SHADOW, (0, -0.18, 0.1), (0.95, 0.4, 1.15))
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        p.ball("head", f"Eye{s}", 0.03, EYE_VIOLET, (s * 0.055, -0.235, 0.13), (1.0, 0.5, 1.2), segs=8)
        p.limb("shoulder" + side, f"Sleeve{s}", 0.08, 0.13, 0.36, cloth)
        p.limb("elbow" + side, f"Fore{s}", 0.06, 0.04, 0.3, cloth_dark)
        for c in range(4):
            p.cone("hand" + side, f"Claw{s}{c}", 0.018, 0.0, 0.22, BONE, (-0.045 + c * 0.03, -0.02, -0.08), (180, 0, 0), verts=4,
                   smooth=False)
    p.extra["spell"] = [p.ball("chest", "Wail", 0.35, M("GolgeWail", "#b080ff", emit="#9060ff", strength=2.0), (0, -0.2, 0.3),
                               (1, 0.2, 1), segs=12)]
    add_gore(p, 4, ichor=True, seed=8)
    return p, dict(cell=(32, 48), rows="enemy", ortho=2.3, hip=0.75, float=True)


# ------------------------------------------------------------------ 5. Yarasa (frost bat)
def yarasa():
    p = Puppet("Yarasa", hip=0.45, spine=0.08, chest=0.12, neck=0.04, shoulder=0.12, upper_arm=0.3, forearm=0.35, thigh=0.12,
               shin=0.1, hip_w=0.06)
    fur = M("BatFur", "#24305a", rough=0.9)
    wing = M("BatWing", "#3b6aa0", rough=0.6)
    wing_dark = M("BatWingDark", "#1d2f55", rough=0.7)
    p.ball("pelvis", "Body", 0.14, fur, (0, 0, 0.08), (1.0, 0.8, 1.2))
    p.ball("head", "Head", 0.11, fur, (0, -0.02, 0.06))
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        p.cone("head", f"Ear{s}", 0.05, 0.0, 0.16, wing, (s * 0.07, 0, 0.18), (0, s * 20, 0), verts=4, smooth=False)
        p.ball("head", f"Eye{s}", 0.022, EYE_ICE, (s * 0.04, -0.095, 0.08), (1.2, 0.5, 0.8), segs=8)
        p.cone("head", f"Fang{s}", 0.012, 0.0, 0.05, BONE, (s * 0.02, -0.1, 0.0), (180, 0, 0), verts=4, smooth=False)
        # wing: membrane panels between arm bones (arms point sideways at rest)
        p.limb("shoulder" + side, f"Bone{s}", 0.02, 0.015, 0.3, wing_dark)
        p.limb("elbow" + side, f"Bone2{s}", 0.015, 0.01, 0.35, wing_dark)
        p.block("shoulder" + side, f"Membrane{s}", (0.03, 0.01, 0.3), wing, (0, 0, -0.15))
        L.prism(f"Yarasa_Web{s}", [(0, 0), (s * 0.08, 0.05), (s * 0.3, -0.05), (s * 0.18, -0.3), (0, -0.35)], 0.01,
                (0, 0, 0), (0, 0, 0), material=wing, parent=p.j["elbow" + side])
        p.ball("foot" + side, f"Talon{s}", 0.025, BONE_DARK)
    add_gore(p, 4, seed=9, spread=0.4, pool_r=0.25)
    return p, dict(cell=(32, 24), rows="bat", ortho=1.05, hip=0.45, float=True)


# ------------------------------------------------------------------ 6. Pas Devi (rust giant, armoured brute)
def pasdevi():
    p = Puppet("PasDevi", hip=1.05, spine=0.32, chest=0.45, neck=0.08, shoulder=0.46, upper_arm=0.45, forearm=0.42, hip_w=0.2,
               thigh=0.5, shin=0.5)
    armor = M("DevArmor", "#5a4a8a", metal=0.5, rough=0.45)
    armor_dark = M("DevArmorDark", "#2e2650", metal=0.5, rough=0.5)
    hide = M("DevHide", "#4a3a60", rough=0.8)
    p.block("pelvis", "Belt", (0.6, 0.4, 0.22), armor_dark, (0, 0, 0.02), bevel=0.04)
    p.block("pelvis", "Fauld", (0.5, 0.06, 0.3), RUST, (0, -0.22, -0.15), bevel=0.02)
    p.block("spine", "Gut", (0.62, 0.45, 0.35), hide, (0, 0, 0.18), bevel=0.1)
    p.block("chest", "Breastplate", (0.86, 0.55, 0.55), armor, (0, 0, 0.18), bevel=0.08)
    p.block("chest", "Plate_Trim", (0.7, 0.04, 0.08), GOLD, (0, -0.29, 0.35))
    p.block("chest", "Grille", (0.3, 0.04, 0.22), armor_dark, (0, -0.29, 0.12))
    for k in range(4):
        p.block("chest", f"Grille_Bar{k}", (0.03, 0.05, 0.2), RUST, (-0.1 + k * 0.067, -0.3, 0.12))
    p.ball("chest", "Core", 0.07, EYE_EMBER, (0, -0.3, 0.12), (1, 0.4, 1), segs=8)
    p.block("head", "Helm", (0.36, 0.36, 0.36), armor_dark, (0, -0.06, 0.12), bevel=0.06)
    p.block("head", "Visor", (0.26, 0.04, 0.06), SHADOW, (0, -0.25, 0.14))
    p.block("head", "Jaw", (0.3, 0.04, 0.12), RUST, (0, -0.25, 0.02), bevel=0.02)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        p.ball("head", f"Eye{s}", 0.03, EYE_EMBER, (s * 0.07, -0.27, 0.15), (1.4, 0.4, 0.6), segs=8)
        p.cone("head", f"Horn{s}", 0.07, 0.0, 0.5, BONE, (s * 0.26, -0.02, 0.34), (0, s * 55, 0), verts=10)
        p.ball("shoulder" + side, f"Pauldron{s}", 0.24, armor, (s * 0.06, 0, 0.04), (1.1, 1.0, 0.8), segs=10, smooth=False)
        p.cone("shoulder" + side, f"Spike{s}", 0.06, 0.0, 0.25, IRON_LIGHT, (s * 0.12, 0, 0.24), (0, s * 20, 0), verts=6)
        p.limb("shoulder" + side, f"Arm{s}", 0.13, 0.12, 0.45, hide)
        p.limb("elbow" + side, f"Gauntlet{s}", 0.15, 0.17, 0.42, armor_dark)
        p.block("hand" + side, f"Fist{s}", (0.24, 0.22, 0.22), IRON, (0, 0, -0.06), bevel=0.04)
        p.limb("hip" + side, f"Thigh{s}", 0.16, 0.14, 0.5, hide)
        p.limb("knee" + side, f"Greave{s}", 0.15, 0.16, 0.5, armor)
        p.ball("knee" + side, f"Kneecap{s}", 0.12, IRON_LIGHT, (0, -0.06, 0), segs=8, smooth=False)
        p.block("foot" + side, f"Boot{s}", (0.26, 0.36, 0.12), armor_dark, (0, -0.08, 0.04), bevel=0.03)
    p.extra["spell"] = [L.cyl("PasDevi_Shock", 1.0, 0.03, (0, -0.2, 0.03),
                                                material=M("DevShock", "#ffb060", emit="#ff8a30", strength=2.0), verts=24)]
    add_gore(p, 4, seed=10, spread=1.1, pool_r=0.8)
    return p, dict(cell=(48, 64), rows="enemy", ortho=3.3, hip=1.05, attack="stomp")


# ------------------------------------------------------------------ 7. Pas Rahibi (rust priest with ram skull)
def pasrahibi():
    p = Puppet("PasRahibi", hip=1.0, chest=0.4, shoulder=0.28, upper_arm=0.36, forearm=0.34)
    robe = M("RahibRobe", "#4a2a7a", rough=0.8)
    robe_dark = M("RahibRobeDark", "#24123e", rough=0.85)
    green = M("RahibGreen", "#60ff70", emit="#40ff50", strength=5.0)
    p.lathe("pelvis", "Robe", [(0.0, -1.0), (0.5, -0.98), (0.42, -0.5), (0.3, -0.1), (0.26, 0.05), (0.0, 0.05)], robe)
    p.lathe("pelvis", "Hem", [(0.51, -1.0), (0.52, -0.93), (0.0, -0.93)], GOLD)
    p.block("pelvis", "Tabard", (0.3, 0.04, 0.85), robe_dark, (0, -0.33, -0.45), (8, 0, 0))
    p.block("pelvis", "Rune_V", (0.04, 0.05, 0.36), GOLD, (0, -0.37, -0.4), (8, 0, 0))
    p.block("pelvis", "Rune_H", (0.2, 0.05, 0.04), GOLD, (0, -0.37, -0.34), (8, 0, 0))
    p.ball("pelvis", "Rune_O", 0.06, GOLD, (0, -0.36, -0.2), (1, 0.5, 1), segs=8)
    p.lathe("chest", "Torso", [(0.0, -0.35), (0.28, -0.35), (0.32, 0.05), (0.3, 0.38), (0.0, 0.46)], robe)
    p.lathe("chest", "Mantle", [(0.0, 0.2), (0.42, 0.22), (0.38, 0.36), (0.0, 0.46)], GOLD)
    # ram skull head with curled horns and a green soul fire
    p.ball("head", "Skull", 0.15, BONE, (0, -0.04, 0.16), (1.0, 1.2, 1.1))
    p.block("head", "Snout", (0.14, 0.2, 0.12), BONE, (0, -0.16, 0.06), bevel=0.04)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        p.ball("head", f"Socket{s}", 0.04, SHADOW, (s * 0.07, -0.14, 0.2), (1, 0.5, 1), segs=8)
        p.ball("head", f"Eye{s}", 0.02, green, (s * 0.07, -0.165, 0.2), segs=6)
        for k in range(5):  # curled horn segments
            a = k * 0.9
            p.ball("head", f"Horn{s}{k}", 0.07 - k * 0.008, BONE_DARK,
                   (s * (0.17 + 0.1 * math.cos(a)), 0.02, 0.2 + 0.1 * math.sin(a) - k * 0.02), segs=8)
        p.limb("shoulder" + side, f"Sleeve{s}", 0.1, 0.15, 0.36, robe)
        p.limb("elbow" + side, f"Fore{s}", 0.12, 0.16, 0.32, robe_dark)
        p.ball("hand" + side, f"Hand{s}", 0.06, BONE)
        p.ball("hand" + side, f"Orb{s}", 0.1, green, (0, -0.06, -0.14), segs=10)
    p.extra["spell"] = [p.ball("handR", "Spell", 0.2, green, (0, -0.15, -0.16), segs=12),
                        p.ball("handL", "Spell2", 0.2, green, (0, -0.15, -0.16), segs=12)]
    add_gore(p, 4, seed=11, spread=0.9)
    return p, dict(cell=(48, 64), rows="priest", ortho=3.0, hip=1.0, float=True)


# ------------------------------------------------------------------ bosses
def boss_kardinal():
    """Soguk Kardinal: crowned skeleton priest in green and violet robes."""
    p = Puppet("Boss", hip=1.25, chest=0.5, shoulder=0.36, upper_arm=0.45, forearm=0.42)
    robe = M("KardRobe", "#1f5a4e", rough=0.8)
    mantle = M("KardMantle", "#5a2a8a", rough=0.7)
    p.lathe("pelvis", "Robe", [(0.0, -1.25), (0.62, -1.22), (0.52, -0.6), (0.36, -0.1), (0.32, 0.05), (0.0, 0.05)], robe)
    p.lathe("pelvis", "Hem", [(0.63, -1.25), (0.64, -1.15), (0.0, -1.15)], GOLD)
    p.block("pelvis", "Stole", (0.22, 0.05, 1.1), GOLD, (0, -0.4, -0.55), (7, 0, 0))
    p.block("pelvis", "Stole_Gem", (0.1, 0.06, 0.1), EYE_ICE, (0, -0.43, -0.3), (7, 45, 0))
    p.lathe("chest", "Torso", [(0.0, -0.4), (0.36, -0.4), (0.4, 0.1), (0.36, 0.48), (0.0, 0.56)], robe)
    p.lathe("chest", "Mantle", [(0.0, 0.2), (0.56, 0.24), (0.5, 0.42), (0.0, 0.56)], mantle)
    p.ball("head", "Skull", 0.2, BONE, (0, -0.04, 0.18), (0.95, 1.05, 1.15))
    p.block("head", "Jaw", (0.2, 0.16, 0.1), BONE_DARK, (0, -0.1, 0.0), bevel=0.03)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        p.ball("head", f"Socket{s}", 0.055, SHADOW, (s * 0.08, -0.17, 0.2), (1, 0.4, 1), segs=8)
        p.ball("head", f"Eye{s}", 0.025, EYE_ICE, (s * 0.08, -0.2, 0.2), segs=6)
        p.limb("shoulder" + side, f"Sleeve{s}", 0.13, 0.2, 0.45, robe)
        p.limb("elbow" + side, f"Fore{s}", 0.06, 0.05, 0.42, BONE)
        p.ball("hand" + side, f"Hand{s}", 0.08, BONE)
        p.ball("shoulder" + side, f"Pauldron{s}", 0.2, mantle, (s * 0.05, 0, 0.05), (1.1, 1, 0.7), segs=10)
    for k in range(7):  # ice crown
        a = math.radians(-90 + (k - 3) * 22)
        p.cone("head", f"Crown{k}", 0.04, 0.0, 0.22 + (0.1 if k == 3 else 0.0), ICE_GLOW if k % 2 == 0 else ICE,
               (math.cos(a) * 0.16, math.sin(a) * 0.12 + 0.0, 0.44), (0, 0, 0), verts=5, smooth=False)
    p.cone("head", "Crown_Band", 0.2, 0.2, 0.06, GOLD, (0, -0.02, 0.36), verts=16)
    return boss_extras(p, ICE_GLOW, seed=20), dict(cell=(64, 96), rows="boss", ortho=3.25, hip=1.25, float=True)


def boss_kolos():
    """Kar Kolosu: a snow and stone golem with an ice core."""
    p = Puppet("Kolos", hip=1.2, spine=0.35, chest=0.55, neck=0.05, shoulder=0.62, upper_arm=0.55, forearm=0.55, hip_w=0.3,
               thigh=0.55, shin=0.6)
    stone = M("KolosStone", "#7d8aa0", rough=0.85)
    stone_dark = M("KolosStoneDark", "#4a5468", rough=0.9)
    snow = M("KolosSnow", "#e8f2ff", rough=0.7)
    rng = random.Random(30)

    def rock(joint, name, size, loc, mat=stone):
        rot = (rng.uniform(-12, 12), rng.uniform(-12, 12), rng.uniform(-20, 20))
        p.block(joint, name, size, mat, loc, rot, bevel=min(size) * 0.18)

    rock("pelvis", "Hips", (0.8, 0.5, 0.4), (0, 0, 0.05), stone_dark)
    rock("spine", "Belly", (0.75, 0.55, 0.45), (0, 0, 0.2))
    rock("chest", "Chest", (1.15, 0.7, 0.7), (0, 0, 0.25))
    rock("chest", "Chest_Snow", (1.1, 0.6, 0.12), (0, 0.02, 0.62), snow)
    p.ball("chest", "Core", 0.16, ICE_GLOW, (0, -0.36, 0.25), (1, 0.5, 1), segs=10)
    for k in range(6):
        a = 2 * math.pi * k / 6
        p.cone("chest", f"CoreShard{k}", 0.05, 0.0, 0.25, ICE, (math.cos(a) * 0.2, -0.36, 0.25 + math.sin(a) * 0.2),
               (0, math.degrees(a) - 90, 0), verts=4, smooth=False)
    rock("head", "Head", (0.38, 0.36, 0.32), (0, -0.08, 0.12), stone_dark)
    p.block("head", "Brow", (0.42, 0.1, 0.08), snow, (0, -0.18, 0.24))
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        p.ball("head", f"Eye{s}", 0.035, EYE_ICE, (s * 0.09, -0.27, 0.15), (1.4, 0.4, 0.6), segs=8)
        rock("shoulder" + side, f"Shoulder{s}", (0.5, 0.5, 0.42), (s * 0.08, 0, 0.05))
        rock("shoulder" + side, f"Shoulder_Snow{s}", (0.46, 0.44, 0.1), (s * 0.08, 0, 0.28), snow)
        rock("shoulder" + side, f"Upper{s}", (0.34, 0.34, 0.5), (0, 0, -0.3))
        rock("elbow" + side, f"Fore{s}", (0.4, 0.4, 0.5), (0, 0, -0.28))
        rock("hand" + side, f"Fist{s}", (0.48, 0.44, 0.4), (0, 0, -0.12), stone_dark)
        rock("hip" + side, f"Thigh{s}", (0.4, 0.4, 0.52), (0, 0, -0.28))
        rock("knee" + side, f"Shin{s}", (0.42, 0.42, 0.56), (0, 0, -0.3), stone_dark)
        rock("foot" + side, f"Foot{s}", (0.5, 0.6, 0.2), (0, -0.08, 0.05))
        for k in range(2):
            p.cone("shoulder" + side, f"Icicle{s}{k}", 0.05, 0.0, 0.3, ICE, (s * (0.05 + k * 0.15), -0.1, 0.4), (0, s * 15, 0),
                   verts=5, smooth=False)
    return boss_extras(p, ICE_GLOW, seed=31, ichor=True), dict(cell=(64, 96), rows="boss", ortho=3.3, hip=1.2)


def boss_rahibe():
    """Golge Rahibe: tall shadow priestess with a pale mask and a violet orb staff."""
    p = Puppet("Rahibe", hip=1.3, chest=0.5, shoulder=0.3, upper_arm=0.45, forearm=0.42)
    robe = M("RahibeRobe", "#2a1a40", rough=0.85)
    robe_light = M("RahibeRobeLight", "#4c3470", rough=0.8)
    mask = M("RahibeMask", "#e8e4f0", rough=0.4)
    p.lathe("pelvis", "Robe", [(0.0, -1.3), (0.55, -1.28), (0.42, -0.6), (0.3, -0.1), (0.26, 0.05), (0.0, 0.05)], robe)
    p.block("pelvis", "Panel", (0.24, 0.05, 1.15), robe_light, (0, -0.33, -0.6), (6, 0, 0))
    for k in range(4):
        p.block("pelvis", f"Cross{k}", (0.14, 0.06, 0.03), EYE_VIOLET, (0, -0.37, -0.25 - k * 0.25), (6, 0, 0))
    p.lathe("chest", "Torso", [(0.0, -0.4), (0.3, -0.4), (0.32, 0.1), (0.26, 0.45), (0.0, 0.5)], robe)
    p.lathe("head", "Hood", [(0.0, -0.08), (0.24, -0.08), (0.25, 0.18), (0.16, 0.38), (0.05, 0.5), (0.0, 0.52)], robe, (0, 0.05, 0))
    p.ball("head", "Mask", 0.15, mask, (0, -0.19, 0.16), (0.85, 0.5, 1.15))
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        p.ball("head", f"Eye{s}", 0.03, EYE_VIOLET, (s * 0.055, -0.262, 0.2), (1.4, 0.4, 0.6), segs=8)
        p.limb("shoulder" + side, f"Sleeve{s}", 0.1, 0.2, 0.45, robe)
        p.limb("elbow" + side, f"Fore{s}", 0.05, 0.04, 0.42, mask)
        p.ball("hand" + side, f"Hand{s}", 0.06, mask)
    # staff in the right hand
    staff = L.cyl("Rahibe_Staff", 0.03, 2.2, (0, -0.05, 0.3), material=M("Staff", "#2a2030", metal=0.3), verts=8, parent=p.j["handR"])
    L.sphere("Rahibe_StaffOrb", 0.14, (0, -0.05, 1.45), material=EYE_VIOLET, segs=12, parent=p.j["handR"])
    for k in range(3):
        a = math.radians(k * 120)
        L.cyl(f"Rahibe_StaffClaw{k}", 0.025, 0.25, (math.cos(a) * 0.12, -0.05 + math.sin(a) * 0.12, 1.4), (0, 0, 0),
              material=GOLD, verts=4, radius2=0.0, parent=p.j["handR"])
    del staff
    return boss_extras(p, EYE_VIOLET, seed=40, ichor=True), dict(cell=(64, 96), rows="boss", ortho=3.45, hip=1.3, float=True)


def boss_kiskrali():
    """Kis Krali: an armoured king of ice with a frozen beard and a great crown."""
    p = Puppet("KisKrali", hip=1.35, spine=0.35, chest=0.55, neck=0.08, shoulder=0.48, upper_arm=0.5, forearm=0.48, hip_w=0.22,
               thigh=0.62, shin=0.66)
    armor = M("KingArmor", "#8fa6c8", metal=0.6, rough=0.35)
    armor_dark = M("KingArmorDark", "#3e4e72", metal=0.6, rough=0.45)
    cape = M("KingCape", "#3a5a9a", rough=0.8)
    face = M("KingFace", "#bcd6ee", rough=0.5)
    p.block("pelvis", "Belt", (0.62, 0.42, 0.2), GOLD, (0, 0, 0.02), bevel=0.04)
    p.block("pelvis", "Tasset", (0.7, 0.45, 0.45), armor_dark, (0, 0, -0.25), bevel=0.06)
    p.block("spine", "Waist", (0.6, 0.42, 0.4), armor, (0, 0, 0.18), bevel=0.06)
    p.block("chest", "Cuirass", (0.9, 0.55, 0.6), armor, (0, 0, 0.22), bevel=0.1)
    p.block("chest", "Cross_V", (0.06, 0.04, 0.5), GOLD, (0, -0.29, 0.2))
    p.block("chest", "Cross_H", (0.42, 0.04, 0.06), GOLD, (0, -0.29, 0.3))
    p.block("chest", "Cape", (1.0, 0.08, 1.9), cape, (0, 0.3, -0.45), (-6, 0, 0))
    p.ball("head", "Face", 0.17, face, (0, -0.06, 0.16), (0.9, 0.9, 1.1))
    p.block("head", "Visor", (0.24, 0.04, 0.05), SHADOW, (0, -0.21, 0.2))
    for k in range(5):  # frozen beard
        p.cone("head", f"Beard{k}", 0.05, 0.0, 0.38 - abs(k - 2) * 0.07, ICE, (-0.1 + k * 0.05, -0.14, -0.08), (180, 0, 0), verts=5,
               smooth=False)
    for k in range(9):  # great ice crown
        a = math.radians(-90 + (k - 4) * 18)
        p.cone("head", f"Crown{k}", 0.05, 0.0, 0.3 + (0.18 if k == 4 else 0.06 * (k % 2)), ICE_GLOW if k % 2 == 0 else ICE,
               (math.cos(a) * 0.18, math.sin(a) * 0.14, 0.48), (0, 0, 0), verts=5, smooth=False)
    p.cone("head", "Crown_Band", 0.21, 0.22, 0.08, GOLD, (0, -0.02, 0.38), verts=16)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        p.ball("head", f"Eye{s}", 0.03, EYE_ICE, (s * 0.06, -0.225, 0.2), (1.4, 0.4, 0.6), segs=8)
        p.ball("shoulder" + side, f"Pauldron{s}", 0.26, armor, (s * 0.06, 0, 0.05), (1.1, 1, 0.75), segs=10, smooth=False)
        for k in range(3):
            p.cone("shoulder" + side, f"Shard{s}{k}", 0.06, 0.0, 0.4 - k * 0.08, ICE, (s * (0.05 + k * 0.1), 0, 0.22),
                   (0, s * (10 + k * 20), 0), verts=5, smooth=False)
        p.limb("shoulder" + side, f"Arm{s}", 0.13, 0.12, 0.5, armor_dark)
        p.limb("elbow" + side, f"Vambrace{s}", 0.14, 0.15, 0.48, armor)
        p.block("hand" + side, f"Gauntlet{s}", (0.2, 0.2, 0.2), armor_dark, (0, 0, -0.06), bevel=0.04)
        p.limb("hip" + side, f"Thigh{s}", 0.15, 0.14, 0.62, armor_dark)
        p.limb("knee" + side, f"Greave{s}", 0.15, 0.16, 0.66, armor)
        p.block("foot" + side, f"Sabaton{s}", (0.26, 0.38, 0.12), armor_dark, (0, -0.08, 0.04), bevel=0.03)
    # ice greatsword in the right hand
    blade = L.box("KisKrali_Blade", (0.05, 0.16, 1.5), (0, -0.05, -0.95), material=ICE, parent=p.j["handR"])
    L.box("KisKrali_Guard", (0.08, 0.5, 0.08), (0, -0.05, -0.18), material=GOLD, parent=p.j["handR"])
    L.box("KisKrali_Edge", (0.02, 0.06, 1.4), (0, -0.05, -0.95), material=ICE_GLOW, parent=p.j["handR"])
    del blade
    return boss_extras(p, ICE_GLOW, seed=50, ichor=True), dict(cell=(64, 96), rows="boss", ortho=3.7, hip=1.35)


def boss_extras(p, glow, seed=0, ichor=False):
    """Ring spell halo, slam shockwave and summoning circle shared by the bosses, plus 5-frame gore."""
    top = p.dims["hip"] + p.dims["spine"] + p.dims["chest"] * 0.6
    p.extra["ring"] = [L.tube(f"{p.name}_Ring", 0.95, 0.86, 0.04, (0, -0.5, top), (90, 0, 0), material=glow, verts=32),
                       L.tube(f"{p.name}_Ring2", 0.7, 0.66, 0.04, (0, -0.52, top), (90, 0, 0), material=glow, verts=24)]
    p.extra["slam"] = [L.tube(f"{p.name}_Shock", 1.0, 0.88, 0.05, (0, -0.2, 0.03), material=glow, verts=32),
                       L.tube(f"{p.name}_Shock2", 0.7, 0.62, 0.05, (0, -0.2, 0.03), material=glow, verts=24)]
    p.extra["summon"] = [L.tube(f"{p.name}_Circle", 0.95, 0.88, 0.03, (0, 0, 0.02), material=glow, verts=6),
                         L.sphere(f"{p.name}_SumOrbL", 0.14, (0.75, -0.3, p.dims["hip"] * 2.1), material=glow, segs=10),
                         L.sphere(f"{p.name}_SumOrbR", 0.14, (-0.75, -0.3, p.dims["hip"] * 2.1), material=glow, segs=10)]
    p.extra["spell"] = [p.ball("handR", "Bolt", 0.2, glow, (0, -0.2, -0.15), segs=12)]
    add_gore(p, 5, seed=seed, spread=1.0, pool_r=0.9, ichor=ichor)
    return p


# ------------------------------------------------------------------ v0.10.1 detail pass
# Extra parts per enemy: trims, straps, rivets, chains, carried props. They hang from the same joints, so every pose
# and frame picks them up. Front is -Y, back is +Y.
def chain(p, joint, name, start, step, links, material=IRON):
    """A hanging chain of alternating links from start, each link offset by step."""
    for k in range(links):
        loc = (start[0] + step[0] * k, start[1] + step[1] * k, start[2] + step[2] * k)
        p.block(joint, f"{name}{k}", (0.03, 0.012, 0.05) if k % 2 else (0.012, 0.03, 0.05), material, loc, bevel=0.004)


def rivets(p, joint, name, xs, y, zs, material=IRON_LIGHT, r=0.022):
    for i, x in enumerate(xs):
        for j, z in enumerate(zs):
            p.ball(joint, f"{name}{i}{j}", r, material, (x, y, z), (1, 0.5, 1), segs=6, smooth=False)


def detail_kultist(p):
    fur = M("KultistFur", "#c8ccd8", rough=0.95)
    trim = M("KultistTrim", "#8a7a3a", metal=0.4, rough=0.5)
    p.lathe("chest", "Mantle", [(0.0, 0.18), (0.32, 0.2), (0.36, 0.28), (0.24, 0.38), (0.0, 0.4)], fur)
    for k in range(6):   # icicles on the hood tip and the mantle rim
        a = math.radians(200 + k * 28)
        p.cone("chest", f"MantleIcicle{k}", 0.025, 0.0, 0.1, ICE, (math.cos(a) * 0.33, math.sin(a) * 0.33, 0.13), (180, 0, 0),
               verts=4, smooth=False)
    chain(p, "chest", "Amulet_Chain", (-0.09, -0.25, 0.32), (0.03, 0.0, -0.035), 7, trim)
    p.cone("chest", "Amulet", 0.05, 0.0, 0.12, ICE_GLOW, (0.0, -0.27, 0.06), (180, 0, 0), verts=4, smooth=False)
    # grimoire hanging from the belt
    p.block("pelvis", "Book", (0.14, 0.06, 0.18), M("KultistBook", "#4a2414", rough=0.7), (0.24, -0.08, -0.1), (0, 0, -20), bevel=0.01)
    p.block("pelvis", "Book_Clasp", (0.03, 0.065, 0.05), GOLD, (0.24, -0.1, -0.1), (0, 0, -20))
    # bone staff with an ice shard in the left hand
    L.cyl("Kultist_Staff", 0.022, 1.55, (0, -0.03, 0.35), material=BONE_DARK, verts=6, parent=p.j["handL"])
    L.cyl("Kultist_StaffWrap", 0.03, 0.18, (0, -0.03, 0.0), material=M("KultistWrap", "#5a3a22"), verts=6, parent=p.j["handL"])
    L.cyl("Kultist_StaffShard", 0.06, 0.28, (0, -0.03, 1.22), material=ICE_GLOW, verts=4, radius2=0.0, parent=p.j["handL"])
    L.cyl("Kultist_StaffShard2", 0.06, 0.12, (0, -0.03, 1.05), (180, 0, 0), material=ICE, verts=4, radius2=0.0, parent=p.j["handL"])
    for k in range(2):
        L.cyl(f"Kultist_StaffFork{k}", 0.015, 0.2, ((k * 2 - 1) * 0.06, -0.03, 1.1), (0, (k * 2 - 1) * 30, 0), material=BONE,
              verts=4, radius2=0.0, parent=p.j["handL"])


def detail_kosucu(p):
    horn = M("KosucuHorn", "#e0d2b0", rough=0.5)
    scar = M("KosucuScar", "#c8f0ff", emit="#7fd8ff", strength=1.5)
    for k in range(6):   # spinal ridge down the back
        p.cone("chest" if k < 3 else "spine", f"Ridge{k}", 0.035, 0.0, 0.14 - k * 0.012, horn,
               (0, 0.2 - (k % 3) * 0.01, (0.28 - k * 0.1) if k < 3 else (0.22 - (k - 3) * 0.08)), (-70, 0, 0), verts=4, smooth=False)
    for k in range(3):   # frost-burn scars across the chest
        p.block("chest", f"Scar{k}", (0.2, 0.02, 0.018), scar, (0.02, -0.2, 0.22 - k * 0.07), (0, 25, 0))
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        p.cone("hand" + side, f"Manacle{s}", 0.085, 0.085, 0.06, IRON, (0, 0, 0.05), verts=8)
        chain(p, "hand" + side, f"Shackle{s}", (0.0, 0.03, 0.0), (0.0, 0.01, -0.04), 4)
        p.cone("knee" + side, f"KneeSpike{s}", 0.03, 0.0, 0.1, horn, (0, -0.08, 0.0), (90, 0, 0), verts=4, smooth=False)
    p.block("pelvis", "Loincloth", (0.22, 0.03, 0.3), M("KosucuCloth", "#3a2a1c", rough=0.9), (0, -0.15, -0.16), (8, 0, 0))
    p.block("pelvis", "Loin_Belt", (0.34, 0.26, 0.04), IRON, (0, 0, 0.06), bevel=0.01)


def detail_bombaci(p):
    lens = M("BombaciLens", "#b8f4ff", emit="#7fe8ff", strength=3.0)
    leather = M("BombaciLeather", "#5a3a22", rough=0.8)
    p.block("head", "Goggle_Strap", (0.38, 0.3, 0.04), leather, (0, -0.04, 0.17))
    for s in (-1, 1):
        p.cone("head", f"Goggle{s}", 0.05, 0.05, 0.05, IRON, (s * 0.065, -0.21, 0.17), (90, 0, 0), verts=10)
        p.cone("head", f"GoggleLens{s}", 0.04, 0.04, 0.02, lens, (s * 0.065, -0.24, 0.17), (90, 0, 0), verts=10)
    p.block("pelvis", "Bandolier", (0.6, 0.5, 0.06), leather, (0, -0.02, 0.0), bevel=0.01)
    for k in range(5):   # spare frost charges on the belt
        a = math.radians(-150 + k * 30)
        p.ball("pelvis", f"Grenade{k}", 0.045, ICE_GLOW if k % 2 else M("BombaciKeg", "#3a3d4c", metal=0.4, rough=0.5),
               (math.cos(a) * 0.3, math.sin(a) * 0.26, -0.02), segs=8)
    for k in range(3):   # coiled fuse cable from the keg to the hand
        p.cone("chest", f"Cable{k}", 0.012, 0.012, 0.18, M("Fuse", "#a08860"), (0.3 - k * 0.04, 0.12 - k * 0.08, 0.0 - k * 0.1),
               (40, 0, 30), verts=5)
    rivets(p, "chest", "KegRivet", (0.06, 0.34), 0.08, (-0.05, 0.2), r=0.018)
    p.block("chest", "Patch", (0.1, 0.02, 0.1), leather, (-0.14, -0.24, 0.12), (0, 10, 15))


def detail_golge(p):
    chain_mat = M("GolgeChain", "#5a5a70", metal=0.6, rough=0.4)
    rune = M("GolgeRune", "#c8a0ff", emit="#9060ff", strength=4.0)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        p.cone("hand" + side, f"Cuff{s}", 0.07, 0.07, 0.07, chain_mat, (0, 0, 0.06), verts=8)
        chain(p, "hand" + side, f"Chain{s}", (0.0, 0.0, -0.02), (s * 0.01, 0.01, -0.045), 8, chain_mat)
    # floating rune ring behind the head
    for k in range(10):
        a = 2 * math.pi * k / 10
        p.block("head", f"Halo{k}", (0.07, 0.015, 0.025), rune, (math.cos(a) * 0.3, 0.14, 0.16 + math.sin(a) * 0.3),
                (0, -math.degrees(a), 0))
    for k in range(5):   # bone collar spikes
        a = math.radians(-160 + k * 35)
        p.cone("chest", f"Collar{k}", 0.03, 0.0, 0.16, BONE, (math.cos(a) * 0.22, math.sin(a) * 0.18 + 0.02, 0.34), (0, 0, 0),
               verts=4, smooth=False)
    p.block("chest", "Sigil", (0.12, 0.02, 0.12), rune, (0, -0.25, 0.1), (0, 45, 0))


def detail_yarasa(p):
    for k in range(4):   # ice crystals along the back
        p.cone("pelvis", f"Crystal{k}", 0.035, 0.0, 0.12 - k * 0.015, ICE_GLOW if k % 2 == 0 else ICE,
               ((k - 1.5) * 0.05, 0.12, 0.18 - abs(k - 1.5) * 0.03), (-60, 0, 0), verts=4, smooth=False)
    p.ball("pelvis", "Tuft", 0.1, M("BatTuft", "#8aa0c8", rough=0.95), (0, -0.08, 0.14), (1.0, 0.6, 0.8), segs=8, smooth=False)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        p.cone("elbow" + side, f"WingClaw{s}", 0.015, 0.0, 0.08, BONE, (0, 0, 0.02), (0, 0, 0), verts=4, smooth=False)


def detail_pasdevi(p):
    chain_mat = M("DevChain", "#6a6070", metal=0.6, rough=0.4)
    rivets(p, "chest", "PlateRivet", (-0.36, -0.18, 0.18, 0.36), -0.285, (-0.02, 0.28), r=0.03)
    chain(p, "chest", "ChestChain", (-0.4, -0.29, 0.42), (0.066, 0.0, -0.05), 13, chain_mat)
    for s in (-1, 1):
        side = "L" if s > 0 else "R"
        for k in range(3):   # icicles under the pauldrons
            p.cone("shoulder" + side, f"PIcicle{s}{k}", 0.03, 0.0, 0.18 - k * 0.03, ICE, (s * (0.0 + k * 0.1), -0.08, -0.14),
                   (180, 0, 0), verts=4, smooth=False)
        for k in range(3):   # banded gauntlets
            p.cone("elbow" + side, f"Band{s}{k}", 0.18, 0.18, 0.04, RUST, (0, 0, -0.1 - k * 0.12), verts=10)
        p.block("foot" + side, f"ToeCap{s}", (0.24, 0.1, 0.1), IRON_LIGHT, (0, -0.24, 0.06), bevel=0.02)
    for k in range(3):   # trophy skulls on the belt
        p.ball("pelvis", f"Trophy{k}", 0.07, BONE, (-0.18 + k * 0.18, -0.23, -0.06), (1, 0.9, 1.1), segs=8)
        p.ball("pelvis", f"TrophyEye{k}", 0.018, SHADOW, (-0.18 + k * 0.18, -0.29, -0.05), segs=6)
    # back banner pole
    p.cone("chest", "BannerPole", 0.03, 0.03, 1.1, IRON, (0.3, 0.32, 0.6), verts=6)
    p.block("chest", "Banner", (0.32, 0.02, 0.5), M("DevBanner", "#6a1a1a", rough=0.9), (0.46, 0.33, 0.88))
    p.block("chest", "Banner_Mark", (0.1, 0.025, 0.1), GOLD, (0.46, 0.32, 0.88), (0, 45, 0))


def detail_pasrahibi(p):
    green = M("RahibGreen", "#60ff70", emit="#40ff50", strength=5.0)
    chain_mat = M("RahibChain", "#8a7a3a", metal=0.6, rough=0.4)
    # censer swinging from the left hand
    chain(p, "handL", "Censer_Chain", (0, -0.04, -0.06), (0.0, 0.0, -0.05), 6, chain_mat)
    p.ball("handL", "Censer", 0.1, GOLD, (0, -0.04, -0.4), (1, 1, 0.8), segs=8, smooth=False)
    p.ball("handL", "Censer_Fire", 0.06, green, (0, -0.04, -0.36), segs=8)
    for k in range(4):   # spiked collar
        a = math.radians(-155 + k * 43)
        p.cone("chest", f"Spike{k}", 0.035, 0.0, 0.18, BONE_DARK, (math.cos(a) * 0.33, math.sin(a) * 0.3, 0.42), (0, 0, 0), verts=4,
               smooth=False)
    p.block("pelvis", "Tome", (0.18, 0.08, 0.22), M("RahibTome", "#2a1a12"), (-0.33, -0.05, -0.12), (0, 0, 15), bevel=0.01)
    p.block("pelvis", "Tome_Eye", (0.06, 0.085, 0.06), green, (-0.33, -0.06, -0.12), (0, 0, 15))
    for k in range(3):   # dangling bone charms on the hem
        p.cone("pelvis", f"Charm{k}", 0.03, 0.0, 0.16, BONE, (-0.2 + k * 0.2, -0.47, -0.92), (180, 0, 0), verts=4, smooth=False)


def detail_boss(p):
    rivets(p, "chest", "BossRivet", (-0.2, 0.2), -0.42, (0.0, 0.25), GOLD, r=0.03)


def detail_kolos(p):
    rng = random.Random(33)
    for k in range(8):   # ice crystals growing from the back and arms
        joint = ("chest", "chest", "chest", "shoulderL", "shoulderR", "spine", "hipL", "hipR")[k]
        p.cone(joint, f"Growth{k}", 0.07, 0.0, rng.uniform(0.25, 0.45), ICE_GLOW if k % 3 == 0 else ICE,
               (rng.uniform(-0.3, 0.3), 0.3, rng.uniform(0.1, 0.5)), (-50 + rng.uniform(-15, 15), rng.uniform(-30, 30), 0), verts=5,
               smooth=False)
    for k in range(5):   # glowing cracks
        p.block("chest", f"Crack{k}", (0.03, 0.02, 0.22), ICE_GLOW, (-0.3 + k * 0.15, -0.37, 0.5 - (k % 2) * 0.2), (0, 20 * (k % 3 - 1), 0))


def detail_rahibe(p):
    rune = M("RahibeRune", "#c8a0ff", emit="#9060ff", strength=4.0)
    for k in range(12):   # orbiting rune halo
        a = 2 * math.pi * k / 12
        p.block("head", f"Halo{k}", (0.08, 0.015, 0.03), rune, (math.cos(a) * 0.42, 0.18, 0.22 + math.sin(a) * 0.42),
                (0, -math.degrees(a), 0))
    for s in (-1, 1):
        chain(p, "chest", f"Veil{s}", (s * 0.2, -0.26, 0.4), (0.0, 0.0, -0.06), 6, GOLD)


def detail_kiskrali(p):
    rivets(p, "chest", "KingRivet", (-0.36, 0.36), -0.285, (0.0, 0.42), GOLD, r=0.035)
    for k in range(4):   # fur trim on the cape
        p.ball("chest", f"Fur{k}", 0.14, M("KingFur", "#e8eef8", rough=0.95), (-0.36 + k * 0.24, 0.3, 0.52), (1, 0.6, 0.7), segs=8)
    for k in range(3):   # icicles hanging from the belt
        p.cone("pelvis", f"BeltIcicle{k}", 0.03, 0.0, 0.2, ICE, (-0.2 + k * 0.2, -0.23, -0.1), (180, 0, 0), verts=4, smooth=False)


DETAILS = {"Kultist": detail_kultist, "Kosucu": detail_kosucu, "Bombaci": detail_bombaci, "Golge": detail_golge,
           "Yarasa": detail_yarasa, "PasDevi": detail_pasdevi, "PasRahibi": detail_pasrahibi, "Boss": detail_boss,
           "Kolos": detail_kolos, "Rahibe": detail_rahibe, "KisKrali": detail_kiskrali}


def build(name):
    """Builder plus the v0.10.1 detail pass."""
    builder, _ = ENEMIES[name]
    p, info = builder()
    if name in DETAILS:
        DETAILS[name](p)
        p.rest = {k: (tuple(v.location), tuple(v.rotation_euler)) for k, v in p.j.items()}
    return p, info


ENEMIES = {
    # name: builder, sheet name
    "Kultist": (kultist, "T_Kultist_Sheet"),
    "Kosucu": (kosucu, "T_Kosucu_Sheet"),
    "Bombaci": (bombaci, "T_Bombaci_Sheet"),
    "Golge": (golge, "T_Golge_Sheet"),
    "Yarasa": (yarasa, "T_Bat_Sheet"),
    "PasDevi": (pasdevi, "T_PasDevi_Sheet"),
    "PasRahibi": (pasrahibi, "T_PasRahibi_Sheet"),
    "Boss": (boss_kardinal, "T_Boss_Sheet"),
    "Kolos": (boss_kolos, "T_Kolos_Sheet"),
    "Rahibe": (boss_rahibe, "T_Rahibe_Sheet"),
    "KisKrali": (boss_kiskrali, "T_KisKrali_Sheet"),
}


# ------------------------------------------------------------------ animation rows
def frames_for(kind, info):
    """[(row, col, pose dict)] for one sheet."""
    hip = info["hip"]
    fl = info.get("float", False)
    out = []

    def w(i):
        d = walk(i, stride=8 if fl else 24, bob=0.01 if fl else 0.03)
        if fl:
            d["root"] = (d["root"][0], 0, 0.06 * math.sin(i * math.pi / 2))
        return d

    if kind == "bat":
        flap = [60, 0, -50, 0]
        for i in range(4):
            out.append((0, i, dict(rot={"shoulderL": (0, 0, 0), "shoulderR": (0, 0, 0), "elbowL": (0, 0, 0), "elbowR": (0, 0, 0)},
                                   root=(0, 0, 0.05 * math.sin(i * math.pi / 2)), wing=flap[i])))
        out.append((1, 0, dict(rot={}, root=(0, -0.1, 0.05), wing=70, bite=True)))
        out.append((1, 1, dict(rot={"head": (25, 0, 0)}, root=(0, -0.2, -0.05), wing=-40, bite=True)))
        out.append((2, 0, dict(rot={"head": (-20, 15, 0)}, root=(0.05, 0.05, 0.08), wing=20)))
        for i in range(4):
            d = dict(rot={"head": (-30 * i, 0, 0)}, root=(0.05 * i, 0, -0.17 * i), root_rot=(0, -40 * i, 0), wing=-20 * i,
                     show=(("gore%d" % i,) if i else ()) + (("pool",) if i >= 2 else ()))
            out.append((3, i, d))
        return out

    for i in range(4):
        out.append((0, i, w(i)))
    if kind == "enemy":
        attack = info.get("attack", "melee")
        for i in range(3):
            if attack == "charge":       # bomber: crouch, swell, burst
                d = dict(rot={"kneeL": (30 + 15 * i, 0, 0), "kneeR": (30 + 15 * i, 0, 0), "hipL": (-20, 0, 0), "hipR": (-20, 0, 0),
                              "shoulderL": (-40, 0, 50), "shoulderR": (-40, 0, -50), "spine": (15, 0, 0)},
                         root=(0, 0, -0.06 - 0.03 * i), show=("spell",) if i == 2 else ())
            elif attack == "stomp":      # brute: raise a leg and both fists, then slam
                d = dict(rot={"hipL": (-60, 0, 0) if i == 0 else (0, 0, 0), "kneeL": (70 if i == 0 else 0, 0, 0),
                              "shoulderL": (-160 if i == 0 else -40, 0, 0), "shoulderR": (-160 if i == 0 else -40, 0, 0),
                              "elbowL": (-30, 0, 0), "elbowR": (-30, 0, 0), "spine": (-10 if i == 0 else 18, 0, 0)},
                         root=(0, 0, 0.05 if i == 0 else -0.06), show=("spell",) if i == 1 else ())
            elif attack == "cast":
                d = cast(i)
            else:
                d = melee(i)
            out.append((1, i, d))
        out.append((2, 0, pain()))
        for i in range(4):
            out.append((3, i, death(i, hip)))
    elif kind == "priest":
        for i in range(2):
            out.append((1, i, cast(i, n=2)))
        for i in range(2):
            d = cast(i, n=2)
            d["rot"]["shoulderL"] = d["rot"]["shoulderR"]
            d["rot"]["elbowL"] = d["rot"]["elbowR"]
            d["show"] = ("spell",)
            out.append((2, i, d))
        out.append((3, 0, pain()))
        for i in range(4):
            out.append((4, i, death(i, hip)))
    elif kind == "boss":
        for i in range(3):
            out.append((1, i, cast(i)))
        for i in range(3):  # ring: arms spread wide, halo grows
            a = [40, 85, 70][i]
            out.append((2, i, dict(rot={"shoulderL": (-20, 0, a), "shoulderR": (-20, 0, -a), "elbowL": (-10, 0, 0),
                                        "elbowR": (-10, 0, 0), "head": (-10, 0, 0)}, show=("ring",) if i else ())))
        for i in range(3):  # slam: both fists overhead, then down with a shockwave
            up = [-170, -60, -30][i]
            out.append((3, i, dict(rot={"shoulderL": (up, 0, 10), "shoulderR": (up, 0, -10), "elbowL": (-20, 0, 0),
                                        "elbowR": (-20, 0, 0), "spine": (-12 if i == 0 else 20, 0, 0),
                                        "kneeL": (0 if i == 0 else 30, 0, 0), "kneeR": (0 if i == 0 else 30, 0, 0)},
                                   root=(0, 0, 0.1 if i == 0 else -0.12), show=("slam",) if i else ())))
        for i in range(2):  # summon: arms raised, circle and orbs
            out.append((4, i, dict(rot={"shoulderL": (-10, 0, 150 - 20 * i), "shoulderR": (-10, 0, -150 + 20 * i),
                                        "head": (-20, 0, 0)}, show=("summon",))))
        out.append((5, 0, pain()))
        for i in range(5):
            out.append((6, i, death(i, hip, n=5)))
    return out


LAYOUT = {"enemy": (4, 4), "bat": (4, 4), "priest": (4, 5), "boss": (5, 7)}


# ------------------------------------------------------------------ rig and render
def setup_rig(info):
    sc = L.fresh_scene("CI_Enemies")
    cw, ch = info["cell"]
    ortho = info["ortho"]
    # orthographic front camera, slightly from above like the player's eye
    cam = L.camera("Front", (0, -10, ortho * 0.5 + 0.6), (84, 0, 0), ortho=ortho)
    cam.data.sensor_fit = "VERTICAL"
    # keep feet near the bottom edge: shift the view so z=0 sits 3% above the frame bottom
    cam.location.z = ortho * 0.47 + 10.0 * math.tan(R(6))
    L.sun("Key", (50, 15, -30), (1.0, 0.92, 0.85), 3.2)
    L.sun("Fill", (60, 0, 140), (0.45, 0.6, 1.0), 1.2)
    L.sun("Rim", (-20, 0, 180), (0.6, 0.85, 1.0), 4.0)
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.2, 0.24, 0.32, 1.0)
    bg.inputs[1].default_value = 0.5
    try:
        sc.eevee.taa_render_samples = 24
    except AttributeError:
        pass
    sc.render.resolution_x = cw * ART_X * SUPER
    sc.render.resolution_y = ch * ART_X * SUPER
    return sc


def apply_pose(p, d):
    p.pose(d.get("rot"), d.get("root", (0, 0, 0)), d.get("root_rot", (0, 0, 0)), d.get("show", ()))
    if "wing" in d:  # bats: wings are arms held sideways, flapping around the Y axis
        a = d["wing"]
        p.j["shoulderL"].rotation_euler = Euler((0, R(-90 - a), 0))
        p.j["shoulderR"].rotation_euler = Euler((0, R(90 + a), 0))
        p.j["elbowL"].rotation_euler = Euler((0, R(-20 + a * 0.3), 0))
        p.j["elbowR"].rotation_euler = Euler((0, R(20 - a * 0.3), 0))


def render_enemy(name):
    builder, sheet = ENEMIES[name]
    # the camera depends on the info, so build twice: once for info, then in the prepared scene
    L.fresh_scene("CI_Enemies")
    _, info = builder()
    setup_rig(info)
    p, info = build(name)
    kind = info["rows"]
    folder = os.path.join(OUT, name)
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):
        if f.endswith(".png"):
            os.remove(os.path.join(folder, f))
    sc = bpy.context.scene
    count = 0
    for row, col, d in frames_for(kind, info):
        apply_pose(p, d)
        bpy.context.view_layer.update()
        L.render(os.path.join(folder, f"{row}_{col}.png"), sc.render.resolution_x, sc.render.resolution_y)
        count += 1
    cols, rows = LAYOUT[kind]
    cw, ch = info["cell"]
    json.dump({"sheet": sheet, "cell": [cw * ART_X, ch * ART_X], "cols": cols, "rows": rows,
               "colors": 72 if kind == "boss" else 64}, open(os.path.join(folder, "layout.json"), "w"), indent=1)
    p.reset()
    return count


def preview(name, row=0, col=0):
    builder, sheet = ENEMIES[name]
    L.fresh_scene("CI_Enemies")
    _, info = builder()
    setup_rig(info)
    p, info = build(name)
    for r, c, d in frames_for(info["rows"], info):
        if (r, c) == (row, col):
            apply_pose(p, d)
    return p


def main(only=None):
    total = 0
    for name in ENEMIES:
        if only and name not in only:
            continue
        total += render_enemy(name)
        print(f"[CI] {name}")
    print(f"[CI] {total} enemy frames -> {OUT}")
    return total
