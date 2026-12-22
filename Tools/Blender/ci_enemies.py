"""Cold Inferno - enemies and bosses, modelled in Blender and rendered into the sprite sheets.

Every enemy is a jointed puppet (empties for pelvis, spine, chest, head, arms and legs) dressed with
primitive parts. Poses drive the animation rows that the Unreal scripts slice into flipbooks:

    regular enemies : row 0 Walk x4, 1 Attack x3, 2 Pain x1, 3 Death x4
    Pas Rahibi      : row 0 Walk x4, 1 Cast x2 (spare), 2 Attack x2, 3 Pain x1, 4 Death x4
    bosses          : row 0 Walk x4, 1 Attack x3, 2 Ring x3, 3 Slam x3, 4 Summon x2, 5 Pain x1, 6 Death x5

Frames go to SourceArt/ColdInferno/Blender/Enemies/raw/<Name>/<row>_<col>.png with a layout.json;
Tools/Blender/ci_pixelize.py enemies builds T_<Sheet>.png from them. Cells are ART_X (6) times the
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

sys.modules.setdefault("ci_enemies", sys.modules[__name__])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals()
                else r"C:\Users\user\Documents\Unreal Projects\Doomlike\Tools\Blender")
import importlib
import ci_lib as L
import ci_sculpt
import ci_cast
importlib.reload(L)
importlib.reload(ci_sculpt)
importlib.reload(ci_cast)

OUT = os.path.join(L.RAW, "Enemies", "raw")
ART_X = 6          # final cell = design cell x ART_X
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


# The characters themselves live in ci_cast.py.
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


# ------------------------------------------------------------------ small parts
def chain(p, joint, name, start, step, links, material=IRON):
    """A hanging chain of alternating links from start, each link offset by step."""
    for k in range(links):
        loc = (start[0] + step[0] * k, start[1] + step[1] * k, start[2] + step[2] * k)
        p.block(joint, f"{name}{k}", (0.03, 0.012, 0.05) if k % 2 else (0.012, 0.03, 0.05), material, loc, bevel=0.004)


def rivets(p, joint, name, xs, y, zs, material=IRON_LIGHT, r=0.022):
    for i, x in enumerate(xs):
        for j, z in enumerate(zs):
            p.ball(joint, f"{name}{i}{j}", r, material, (x, y, z), (1, 0.5, 1), segs=6, smooth=False)


def build(name):
    ci_cast.E = sys.modules[__name__]
    return getattr(ci_cast, ENEMIES[name][0])()


ENEMIES = {
    # name: builder in ci_cast.py, sheet name
    "Kultist": ("kultist", "T_Kultist_Sheet"),
    "Kosucu": ("kosucu", "T_Kosucu_Sheet"),
    "Bombaci": ("bombaci", "T_Bombaci_Sheet"),
    "Golge": ("golge", "T_Golge_Sheet"),
    "Yarasa": ("yarasa", "T_Bat_Sheet"),
    "PasDevi": ("pasdevi", "T_PasDevi_Sheet"),
    "PasRahibi": ("pasrahibi", "T_PasRahibi_Sheet"),
    "Boss": ("boss_kardinal", "T_Boss_Sheet"),
    "Kolos": ("boss_kolos", "T_Kolos_Sheet"),
    "Rahibe": ("boss_rahibe", "T_Rahibe_Sheet"),
    "KisKrali": ("boss_kiskrali", "T_KisKrali_Sheet"),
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
    """Camera, lights and Cycles settings for the open scene (Cycles: the painted materials need its AO and edge nodes)."""
    sc = bpy.context.scene
    cw, ch = info["cell"]
    ortho = info["ortho"]
    # orthographic front camera, slightly from above like the player's eye
    cam = L.camera("Front", (0, -10, ortho * 0.5 + 0.6), (84, 0, 0), ortho=ortho)
    cam.data.sensor_fit = "VERTICAL"
    # keep feet near the bottom edge: shift the view so z=0 sits 3% above the frame bottom
    cam.location.z = ortho * 0.47 + 10.0 * math.tan(R(6))
    L.sun("Key", (52, 0, -38), (1.0, 0.93, 0.84), 4.2)
    L.sun("Fill", (65, 0, 50), (0.42, 0.55, 1.0), 0.9)
    L.sun("RimL", (-62, 0, -28), (0.55, 0.85, 1.0), 5.0)
    L.sun("RimR", (-62, 0, 28), (0.55, 0.85, 1.0), 5.0)
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.22, 0.26, 0.36, 1.0)
    bg.inputs[1].default_value = 0.55
    L.use_cycles(sc, 40)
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


def stage(name):
    """A fresh scene with the character, camera and lights."""
    L.fresh_scene("CI_Enemies")
    p, info = build(name)
    L.tame_glow()
    setup_rig(info)
    return p, info


def render_enemy(name):
    p, info = stage(name)
    sheet = ENEMIES[name][1]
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
               "colors": 160 if kind == "boss" else 128}, open(os.path.join(folder, "layout.json"), "w"), indent=1)
    p.reset()
    return count


def preview(name, row=0, col=0):
    p, info = stage(name)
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


if __name__ == "__main__" and "--" in sys.argv:
    # blender -b --factory-startup -P ci_enemies.py -- Kultist Boss          every frame -> raw
    # blender -b --factory-startup -P ci_enemies.py -- @<folder> Kultist:1:1  single preview frames
    args = sys.argv[sys.argv.index("--") + 1:]
    if args and args[0].startswith("@"):
        for a in args[1:]:
            n, r, c = (a + ":0:0").split(":")[:3]
            preview(n, int(r), int(c))
            bpy.context.view_layer.update()
            sc = bpy.context.scene
            L.render(os.path.join(args[0][1:], f"{n}_{r}_{c}.png"), sc.render.resolution_x, sc.render.resolution_y)
    else:
        main(args)
