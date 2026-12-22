"""Cold Inferno - pickup sprites, rendered from the same models as the first-person weapons (v0.11).

    blender -b --factory-startup -P Tools/Blender/ci_pickups.py [-- Name ...]   -> Blender/Pickups/raw
    python Tools/Blender/ci_pixelize.py pickups                                 -> Art/Pickups/T_Pickup_<Name>.png
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ci_lib as L
import ci_cast
import ci_weapons as CW
from ci_sculpt import Sculpt, painted

OUT = os.path.join(L.RAW, "Pickups", "raw")
PX = 4          # raw pixels per final pixel


def M(kind):
    k = dict(steel=dict(rough=0.32, metal=0.6, grain=0.25, scale=24, bump=0.12, edge=0.9), gold=dict(rough=0.26, metal=0.75, grain=0.2, scale=26, bump=0.12, edge=0.9),
             glass=dict(rough=0.06, grain=0.1, scale=10, bump=0.05, edge=0.7), skin=dict(rough=0.7, grain=0.3, scale=40, bump=0.35, edge=0.5))[kind]
    return painted("K_" + kind, size=0.8, **k)


def ring(r, z, n=40, y=0.0):
    return [(math.cos(a) * r, y + math.sin(a) * r, z) for a in np.linspace(0, 2 * math.pi, n)]


# items are about 1 unit tall, front = -Y
def health(root):
    S = Sculpt("#c01c2c", k=0.03).ball((0, 0, 0.33), (0.33, 0.33, 0.31)).cut_slab((0, 0, 0.62), (1, 1, 0.2), "#ff6a60", r=0.01)
    S.ball((-0.12, -0.2, 0.44), 0.05, "#ff9088", k=0.02).ball((0.13, -0.24, 0.3), 0.03, "#ff9088", k=0.02).ball((0.02, -0.26, 0.5), 0.025, "#ff9088", k=0.02)
    S.build("Blood", M("glass"), root, voxel=0.012)
    S = Sculpt("#bfe4f0", k=0.05).limb([(0, 0, 0.6), (0, 0, 0.82)], [0.15, 0.1]).rod((0, 0, 0.78), (0, 0, 0.83), 0.145, "#e8f8ff", edge=0.02)
    S.ball((-0.2, -0.2, 0.42), (0.035, 0.03, 0.1), "#ffffff", k=0.01, rot=(0, 24, 0))
    S.build("Neck", M("glass"), root, voxel=0.01)
    S = Sculpt("#a87440", k=0.01).rod((0, 0, 0.82), (0, 0, 0.95), 0.1, r1=0.115, edge=0.02)
    S.build("Cork", M("skin"), root, voxel=0.01)
    S = Sculpt("#e0ac44", k=0.012)                       # gold cage with a cross and a foot
    for a in range(8):
        t = a * math.pi / 4 + 0.39
        S.limb([(math.cos(t) * r, math.sin(t) * r, z) for r, z in ((0.14, 0.03), (0.3, 0.14), (0.35, 0.33), (0.3, 0.5), (0.17, 0.65))], 0.014)
    S.limb(ring(0.352, 0.33), 0.018).limb(ring(0.17, 0.65), 0.028).rod((0, 0, 0), (0, 0, 0.05), 0.21, edge=0.02)
    S.slab((0, -0.35, 0.33), (0.085, 0.06, 0.28), "#ffffff", r=0.02).slab((0, -0.35, 0.33), (0.26, 0.06, 0.085), "#ffffff", r=0.02)
    S.build("Cage", M("gold"), root, voxel=0.0095)


def armor(root):
    S = Sculpt("#4668b8", k=0.02)                        # kite shield with a boss, gilded rim and frost gem
    S.ball((0, 0.1, 0.62), (0.44, 0.2, 0.36)).limb([(0, 0.06, 0.55), (0, 0.06, 0.08)], [0.34, 0.03], k=0.12).cut_slab((0, 0, 1.0), (2, 2, 0.2), r=0.01).cut_slab((0, 0.4, 0.5), (2, 0.6, 2), r=0.01)
    S.both(lambda s: S.limb([(s * 0.05, -0.12, 0.84), (s * 0.24, -0.1, 0.7), (s * 0.05, -0.17, 0.3)], [0.03, 0.035, 0.012], "#7c9ce0", k=0.03))
    S.build("Plate", M("steel"), root, voxel=0.0095)
    S = Sculpt("#e0ac44", k=0.01)
    S.both(lambda s: S.limb([(0, -0.02, 0.86), (s * 0.24, 0.0, 0.89), (s * 0.42, 0.02, 0.86), (s * 0.44, 0.02, 0.62), (s * 0.34, 0.02, 0.36), (s * 0.16, 0.02, 0.12), (0, 0.02, 0.01)], 0.034))
    S.limb([(0, -0.13, 0.86), (0, -0.2, 0.6), (0, -0.2, 0.4), (0, -0.03, 0.05)], 0.022).ball((0, -0.17, 0.56), (0.15, 0.07, 0.15)).cut_ball((0, -0.25, 0.56), (0.095, 0.07, 0.095), "#103050")
    S.both(lambda s: [S.ball((s * x, y, z), 0.026, "#ffe8a0", k=0.004) for x, y, z in ((0.36, -0.02, 0.76), (0.34, -0.02, 0.5), (0.2, -0.03, 0.26))])
    S.build("Rim", M("gold"), root, voxel=0.009)
    L.sphere("Gem", 0.075, (0, -0.225, 0.56), material=CW.ICE_GLOW, segs=8, parent=root, smooth=False)


def cartridges(root, n, rows, brass, tip, r, h, tray, shell=False):
    S = Sculpt(brass, k=0.004)
    for j in range(rows):
        for i in range(n):
            x, y, z = (i - (n - 1) / 2) * r * 2.18 + (j % 2) * r, 0.14 - j * r * 2.0, 0.2 + 0.05 * (rows - j)
            if shell:
                S.rod((x, y, z - 0.1), (x, y, z + h), r, tip, edge=0.014).rod((x, y, z + h * 0.5), (x, y, z + h * 0.88), r * 1.06, brass, edge=0.008)
                for a in range(6):
                    S.cut_limb([(x, y, z + h), (x + math.cos(a) * r, y + math.sin(a) * r, z + h)], 0.006, "#501010", k=0.003)
            else:
                S.rod((x, y, z - 0.1), (x, y, z + h * 0.6), r, edge=0.01).rod((x, y, z + h * 0.6), (x, y, z + h * 0.7), r, r1=r * 0.7)
                S.limb([(x, y, z + h * 0.7), (x, y, z + h * 0.88), (x, y, z + h * 1.08)], [r * 0.7, r * 0.6, r * 0.1], tip)
    S.build("Rounds", M("gold" if not shell else "skin"), root, voxel=0.009)
    S = Sculpt(tray, k=0.01).slab((0, 0, 0.17), (0.92, 0.52, 0.32), r=0.04).cut_slab((0, 0.02, 0.36), (0.82, 0.42, 0.3), "#101218", r=0.02)
    S.slab((0, -0.265, 0.17), (0.36, 0.03, 0.17), "#e8d8a0", r=0.015).both(lambda s: S.slab((s * 0.38, -0.26, 0.17), (0.07, 0.04, 0.34), rgbm(tray, 1.5), r=0.012))
    S.both(lambda s: S.rod((s * 0.38, -0.29, 0.26), (s * 0.38, -0.27, 0.26), 0.02, "#d8dce8"))
    S.both(lambda s: S.limb([(s * 0.46, 0, 0.24), (s * 0.52, 0, 0.2), (s * 0.46, 0, 0.12)], 0.022, "#a8b0c0"))
    return S


def rgbm(c, k):
    return np.clip(np.array(L.hex_rgb(c)) * k, 0, 1)


def bullets(root):
    S = cartridges(root, 7, 2, "#e0ac48", "#d07848", 0.056, 0.52, "#4c5a38")
    for i in range(3):
        S.limb([((i - 1) * 0.09, -0.29, 0.12), ((i - 1) * 0.09, -0.29, 0.21)], [0.026, 0.008], "#a83820", k=0.004)
    S.build("Tray", M("skin"), root, voxel=0.0095)


def shells(root):
    S = cartridges(root, 4, 2, "#e0ac48", "#c02828", 0.098, 0.34, "#5a3422", shell=True)
    small = [(0, -0.29, 0.19), 0.055]
    S.ball(small[0], (0.055, 0.02, 0.05), "#a82020", k=0.006).ball((0, -0.29, 0.135), (0.03, 0.02, 0.03), "#a82020", k=0.01)
    S.both(lambda s: S.cut_ball((s * 0.022, -0.315, 0.19), 0.014, "#201010", k=0.003))
    S.build("Tray", M("skin"), root, voxel=0.0095)


def cells(root):
    L.cyl("Core", 0.17, 0.56, (0, 0, 0.48), material=CW.GLASS, verts=28, parent=root)
    S = Sculpt("#6c7ea4", k=0.012).rod((0, 0, 0.02), (0, 0, 0.2), 0.27, edge=0.03).rod((0, 0, 0.76), (0, 0, 0.9), 0.27, edge=0.03).rod((0, 0, 0.9), (0, 0, 0.97), 0.13, "#e0ac44", edge=0.015)
    for a in range(5):
        t = a * 2 * math.pi / 5 + 0.94
        S.slab((math.cos(t) * 0.235, math.sin(t) * 0.235, 0.48), (0.06, 0.06, 0.62), "#3c4864", r=0.015, rot=(0, 0, math.degrees(t)))
    S.both(lambda s: S.rod((s * 0.12, -0.27, 0.11), (s * 0.12, -0.245, 0.11), 0.026, "#e0ac44"))
    S.build("Case", M("steel"), root, voxel=0.0095)
    S = Sculpt("#cc7444", k=0.004)
    for z in (0.27, 0.33, 0.63, 0.69):
        S.limb(ring(0.182, z), 0.02)
    S.build("Coil", M("gold"), root, voxel=0.009)
    S = Sculpt("#f0ffff", k=0.004)
    S.limb([(-0.03, -0.18, 0.38), (0.04, -0.185, 0.45), (-0.03, -0.185, 0.51), (0.03, -0.18, 0.6)], 0.013)
    S.build("Bolt", CW.FLASH_ICE, root, voxel=0.007)


def key(root, col, glow):
    S = Sculpt(col, k=0.015)                             # ornate skeleton key, slanted
    tilt = L.empty("Tilt", (0.0, 0, 0.5), (0, 42, 0), parent=root)
    S.limb([(math.cos(a) * 0.17, 0, 0.32 + math.sin(a) * 0.17) for a in np.linspace(0, 6.283, 30)], 0.045)
    for a in range(4):
        t = a * math.pi / 2 + math.pi / 4
        S.ball((math.cos(t) * 0.235, 0, 0.32 + math.sin(t) * 0.235), 0.05)
        S.limb([(math.cos(t) * 0.16, 0, 0.32 + math.sin(t) * 0.16), (math.cos(t) * 0.07, 0, 0.32 + math.sin(t) * 0.07)], 0.02)
    S.limb([(0, 0, 0.14), (0, 0, -0.52)], 0.045)
    for z in (0.1, 0.05, -0.02):
        S.rod((0, 0, z - 0.017), (0, 0, z + 0.017), 0.075, rgbm(col, 1.5), edge=0.01)
    S.slab((0.11, 0, -0.42), (0.18, 0.06, 0.18), r=0.01).cut_slab((0.13, 0, -0.42), (0.1, 0.2, 0.035), r=0.004).cut_slab((0.19, 0, -0.35), (0.06, 0.2, 0.05), r=0.004).ball((0, 0, -0.54), 0.055)
    S.build("Key", M("steel"), tilt, voxel=0.0085)
    L.sphere("KeyGem", 0.085, (0, 0, 0.32), (1, 0.7, 1), material=L.mat("KeyGlow" + glow, L.hex_rgb(glow), emit=L.hex_rgb(glow), strength=2.0), segs=10, parent=tilt, smooth=False)


def belt(root):
    S = Sculpt("#5a3420", k=0.008)
    pts = [(math.cos(a) * 0.42, math.sin(a) * 0.26, 0.34 + 0.05 * math.sin(a * 2)) for a in np.linspace(0, 6.283, 40)]
    for dz in (-0.07, 0.0, 0.07):
        S.limb([(x, y, z + dz) for x, y, z in pts], 0.05)
    S.both(lambda s: S.slab((s * 0.27, -0.26, 0.27), (0.19, 0.12, 0.26), "#7a4a2c", r=0.03, rot=(0, 0, s * 24)).slab((s * 0.27, -0.3, 0.35), (0.2, 0.09, 0.1), "#4a2816", r=0.02, rot=(0, 0, s * 24)))
    S.build("Leather", M("skin"), root, voxel=0.0095)
    S = Sculpt("#e0ac44", k=0.008).slab((0, -0.32, 0.34), (0.24, 0.06, 0.24), r=0.03).cut_slab((0, -0.35, 0.34), (0.14, 0.08, 0.14), "#20140c", r=0.02)
    S.both(lambda s: S.rod((s * 0.29, -0.36, 0.33), (s * 0.28, -0.33, 0.33), 0.022))
    S.build("Buckle", M("gold"), root, voxel=0.0085)
    L.sphere("BuckleGem", 0.055, (0, -0.33, 0.34), material=CW.ICE_GLOW, segs=8, parent=root, smooth=False)


ITEMS = {"Health": health, "Armor": armor, "Bullets": bullets, "Shells": shells, "Cells": cells, "KeyRed": lambda r: key(r, "#c83434", "#ff5a50"),
         "KeyBlue": lambda r: key(r, "#3a6cd8", "#60b0ff"), "Belt": belt}
GUNS = {"Pistol": CW.build_pistol, "Shotgun": CW.build_shotgun, "MachineGun": CW.build_machinegun, "Plasma": CW.build_plasma, "Cryo": CW.build_cryo}


def rig(gun):
    sc = bpy.context.scene
    if gun:                                             # flank view, slightly from above, barrel to the left
        L.camera("Side", (-3, 0.19, 1.1), (70, 0, -90), ortho=0.64)
        L.sun("Key", (50, 0, -60), (1.0, 0.95, 0.88), 3.6)
        L.sun("Rim", (-50, 0, -90), (0.55, 0.8, 1.0), 3.0)
    else:
        L.camera("Front", (0, -5, 0.5 + 5 * math.tan(math.radians(14))), (76, 0, 0), ortho=1.25)
        L.sun("Key", (50, 0, -35), (1.0, 0.95, 0.88), 3.8)
        L.sun("Rim", (-60, 0, 25), (0.55, 0.8, 1.0), 4.0)
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.4, 0.47, 0.6, 1.0)
    bg.inputs[1].default_value = 0.8
    L.tame_glow()
    L.use_cycles(sc, 48)


def main(only=None):
    for name, fn in {**ITEMS, **GUNS}.items():
        if only and name not in only:
            continue
        L.fresh_scene("CI_Pickups")
        fn(L.empty("Root"))
        rig(name in GUNS)
        w = 224 if name in GUNS else 128
        L.render(os.path.join(OUT, f"T_Pickup_{name}.png"), w * PX, w * PX)
    print("[CI] pickups")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
