"""Cold Inferno - first-person weapons, modelled in Blender and rendered as HUD sprites.

Builds the five weapons (Tabanca, Kesik Namlu, Makineli, Plazma Topu, Kriyo Topu) from primitives,
then renders the idle and fire frames that UCIWeaponComponent loads by name
(T_<Weapon>_Idle_0, T_<Weapon>_Fire_<n>). Raw renders go to SourceArt/ColdInferno/Blender/Weapons/raw;
run Tools/Blender/ci_pixelize.py weapons afterwards.

Convention: every weapon points along +Y (away from the player), X is right, Z is up, units are metres.
The camera sits at the eye and the weapon is held low on the right, like a classic boomer shooter.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals()
                else r"C:\Users\user\Documents\Unreal Projects\Doomlike\Tools\Blender")
import importlib
import ci_lib as L
import ci_cast
from ci_sculpt import Sculpt, painted
importlib.reload(L)

OUT = os.path.join(L.RAW, "Weapons", "raw")
SCALE = 3                 # raw renders are SCALE x the final sprite size
SPRITE = (480, 240)       # final sprite size (HUD scales it by an integer factor)

# ------------------------------------------------------------------ palette
STEEL = L.mat("W_Steel", L.hex_rgb("#4a5262"), metal=0.6, rough=0.38)
STEEL_DARK = L.mat("W_SteelDark", L.hex_rgb("#262b36"), metal=0.6, rough=0.4)
STEEL_LIGHT = L.mat("W_SteelLight", L.hex_rgb("#a7b2c4"), metal=0.6, rough=0.38)
BLUED = L.mat("W_Blued", L.hex_rgb("#2c3a55"), metal=0.6, rough=0.38)
BRASS = L.mat("W_Brass", L.hex_rgb("#d4a24c"), metal=0.6, rough=0.38)
COPPER = L.mat("W_Copper", L.hex_rgb("#b8643a"), metal=0.6, rough=0.38)
WOOD = L.mat("W_Wood", L.hex_rgb("#7a4325"), rough=0.55)
WOOD_DARK = L.mat("W_WoodDark", L.hex_rgb("#4a2614"), rough=0.6)
LEATHER = L.mat("W_Leather", L.hex_rgb("#3b2419"), rough=0.75)
BONE = L.mat("W_Bone", L.hex_rgb("#d9ccb0"), rough=0.6)
ICE_GLOW = L.mat("W_IceGlow", L.hex_rgb("#7fe8ff"), emit=L.hex_rgb("#6fe0ff"), strength=6.0)
ICE = L.mat("W_Ice", L.hex_rgb("#5fc4f0"), rough=0.2, emit=L.hex_rgb("#3aa8e8"), strength=0.5)
VIOLET = L.mat("W_Violet", L.hex_rgb("#9a5cff"), emit=L.hex_rgb("#9a5cff"), strength=5.0)
EMBER = L.mat("W_Ember", L.hex_rgb("#ff8a30"), emit=L.hex_rgb("#ff7a20"), strength=6.0)
GLASS = L.mat("W_Glass", L.hex_rgb("#3dd8ff"), rough=0.05, emit=L.hex_rgb("#40d0ff"), strength=3.0)
RUBBER = L.mat("W_Rubber", L.hex_rgb("#17181c"), rough=0.85)
FLASH_HOT = L.mat("W_FlashHot", (1, 1, 1), emit=L.hex_rgb("#fff2c0"), strength=5.0)
FLASH_FIRE = L.mat("W_FlashFire", L.hex_rgb("#ffb040"), emit=L.hex_rgb("#ff9a30"), strength=2.5)
FLASH_RED = L.mat("W_FlashRed", L.hex_rgb("#ff5020"), emit=L.hex_rgb("#ff4a18"), strength=1.6)
FLASH_CYAN = L.mat("W_FlashCyan", L.hex_rgb("#80f0ff"), emit=L.hex_rgb("#60e8ff"), strength=3.0)
FLASH_ICE = L.mat("W_FlashIce", L.hex_rgb("#e8faff"), emit=L.hex_rgb("#c8f4ff"), strength=2.5)
FLASH_VIOLET = L.mat("W_FlashViolet", L.hex_rgb("#c090ff"), emit=L.hex_rgb("#a070ff"), strength=2.0)


# ------------------------------------------------------------------ shared parts
def serrations(prefix, n, x, y0, y1, z, size, material, parent, axis="x"):
    for i in range(n):
        y = y0 + (y1 - y0) * i / max(1, n - 1)
        L.box(f"{prefix}{i}", size, (x, y, z), material=material, parent=parent)


def bolt_heads(prefix, pts, r, material, parent, axis_rot=(0, 90, 0)):
    for i, p in enumerate(pts):
        L.cyl(f"{prefix}{i}", r, r * 0.8, p, axis_rot, material=material, verts=8, parent=parent)


def star_flash(name, radius, spikes, material, parent, loc, depth=0.002, inner=0.45, twist=0.0, seed=0):
    """Flat spiky star in the XZ plane (faces the camera, which looks along +Y)."""
    rng = random.Random(seed)
    pts = []
    for i in range(spikes * 2):
        a = twist + math.pi * i / spikes
        r = radius * (rng.uniform(0.75, 1.15) if i % 2 == 0 else inner * rng.uniform(0.8, 1.2))
        pts.append((math.cos(a) * r, math.sin(a) * r))
    return L.prism(name, pts, depth, loc, material=material, parent=parent)


def muzzle_flash(prefix, parent, at, size, hot, fire, outer, seed=0, cone=True):
    """Layered muzzle flash: outer ragged star, fire star, white-hot core and a forward cone."""
    obs = [
        star_flash(prefix + "_Outer", size, 7, outer, parent, at + Vector((0, 0.004, 0)), inner=0.35, seed=seed),
        star_flash(prefix + "_Fire", size * 0.72, 6, fire, parent, at, inner=0.45, twist=0.3, seed=seed + 1),
        star_flash(prefix + "_Core", size * 0.38, 5, hot, parent, at - Vector((0, 0.004, 0)), inner=0.6, twist=0.7, seed=seed + 2),
    ]
    if cone:
        obs.append(L.cyl(prefix + "_Cone", size * 0.35, size * 1.6, at + Vector((0, size * 0.8, 0)), (90, 0, 0), material=fire,
                         verts=10, radius2=size * 0.05, parent=parent))
    return obs


def casing(name, parent, loc, rot, material=BRASS, r=0.006, length=0.02):
    return [L.cyl(name, r, length, loc, rot, material=material, verts=10, parent=parent),
            L.cyl(name + "_Rim", r * 1.12, length * 0.12, Vector(loc), rot, material=material, verts=10, parent=parent)]


# ------------------------------------------------------------------ v0.11: sculpted parts with painted wear
VOX = 0.0011


def W(kind):
    """Painted surfaces at weapon scale: bright worn edges, grime in the seams."""
    k = dict(steel=dict(rough=0.34, metal=0.65, grain=0.28, scale=130, bump=0.12, edge=0.9),
             gold=dict(rough=0.28, metal=0.75, grain=0.25, scale=150, bump=0.15, edge=0.9),
             wood=dict(rough=0.5, grain=0.4, scale=90, bump=0.3, edge=0.4),
             skin=dict(rough=0.7, grain=0.35, scale=200, bump=0.4, edge=0.5),
             bone=dict(rough=0.5, grain=0.3, scale=160, bump=0.3, edge=0.6),
             ice=dict(rough=0.08, grain=0.25, scale=80, bump=0.2, edge=0.9))[kind]
    return painted("W_" + kind, size=0.15, **k)


def screw(S, c, axis, r=0.0032, col="#c0c8d8"):
    """A slotted screw head on a side face (axis x) or on top (axis z)."""
    d = np.array(axis, float) * 0.0016
    c = np.array(c, float)
    S.rod(c - d, c + d, r, col, k=0.0004, edge=0.0005)
    u = np.array((0, 1, 1.0)) if axis[0] else np.array((1.0, 1, 0))
    S.cut_limb([c + d - u * r * 0.6, c + d + u * r * 0.6], 0.0006, "#101218", k=0.0002)


def ring_pts(c, r, n=26, a0=0.0, a1=2 * math.pi, plane="xz"):
    return [(c[0] + math.cos(a) * r, c[1], c[2] + math.sin(a) * r) if plane == "xz" else (c[0], c[1] + math.cos(a) * r, c[2] + math.sin(a) * r)
            for a in np.linspace(a0, a1, n)]


def guard(S, y0, y1, z0, z1, r=0.0034, col=None):
    """Trigger guard loop under the frame, and the trigger."""
    S.limb([(0, y1, z0), (0, y1 + 0.003, (z0 + z1) / 2), (0, y1 - 0.008, z1), (0, y0 + 0.012, z1 - 0.001), (0, y0, z1 + 0.008)], r, col, k=0.002)
    S.limb([(0, (y0 + y1) / 2 - 0.002, z0), (0, (y0 + y1) / 2 + 0.004, (z0 + z1) / 2), (0, (y0 + y1) / 2 + 0.001, z1 + 0.007)], 0.0026, "#b8c0d0", k=0.001)


def skull(S, c, r, side=0, eye="#0a0a10", col="#e0d4b8"):
    """Small relief skull. side = -1/1: on a flank; 0: facing the player (-Y)."""
    def at(u, d, v):
        return (c[0] + side * d, c[1] + u * -side, c[2] + v) if side else (c[0] + u, c[1] - d, c[2] + v)

    def rr(u, d, v):
        return (d, u, v) if side else (u, d, v)
    S.ball(at(0, 0, 0.25 * r), rr(r, 0.6 * r, 0.95 * r), col, k=0.0015)
    S.ball(at(0, 0.05 * r, -0.65 * r), rr(0.58 * r, 0.5 * r, 0.5 * r), col, k=0.0025)
    for s in (-1, 1):
        S.cut_ball(at(s * 0.4 * r, 0.6 * r, 0.12 * r), rr(0.29 * r, 0.45 * r, 0.3 * r), eye, k=0.0006)
    S.cut_ball(at(0, 0.6 * r, -0.3 * r), rr(0.12 * r, 0.3 * r, 0.2 * r), "#0a0a10", k=0.0004)
    for k in range(4):
        S.cut_limb([at((k - 1.5) * 0.25 * r, 0.56 * r, -0.68 * r), at((k - 1.5) * 0.25 * r, 0.56 * r, -1.05 * r)], 0.05 * r, "#2a2018", k=0.0002)


# ------------------------------------------------------------------ 1. Tabanca: frost magnum
def build_pistol(root):
    P = root
    st, dk, lt = "#7486a8", "#2c3448", "#b4c0d4"
    S = Sculpt(st, k=0.002)                              # slide: faceted, scalloped, serrated
    S.slab((0, 0.105, 0.056), (0.036, 0.215, 0.034), r=0.0045)
    S.slab((0, 0.105, 0.074), (0.022, 0.205, 0.012), lt, r=0.003)
    S.slab((0, 0.205, 0.05), (0.038, 0.03, 0.04), "#55658a", r=0.005)
    for s in (-1, 1):
        for i in range(8):
            S.cut_slab((s * 0.0185, 0.012 + i * 0.0066, 0.056), (0.004, 0.0028, 0.028), dk, rot=(14, 0, 0), k=0.0005, r=0.0008)
        S.cut_slab((s * 0.0195, 0.13, 0.055), (0.006, 0.09, 0.013), "#1a2440", k=0.0012, r=0.002)
        S.cut_limb([(s * 0.0185, 0.075, 0.068), (s * 0.0185, 0.185, 0.068)], 0.0011, dk, k=0.0006)
        for y in (0.196, 0.206, 0.216):
            S.cut_slab((s * 0.012, y, 0.074), (0.012, 0.005, 0.02), "#0c0e16", rot=(0, s * 30, 0), k=0.0006, r=0.001)
    S.cut_slab((0.018, 0.09, 0.066), (0.014, 0.036, 0.016), "#0e1018", k=0.0008, r=0.0015)
    for i in range(16):
        S.cut_limb([(-0.0085, 0.03 + i * 0.0098, 0.0805), (0.0085, 0.03 + i * 0.0098, 0.0805)], 0.0007, "#6a7690", k=0.0004)
    S.cut_rod((0, 0.21, 0.058), (0, 0.24, 0.058), 0.0095, "#07080c")
    S.build("Slide", W("steel"), P, voxel=VOX)
    S = Sculpt(lt, k=0.001).rod((0, 0.18, 0.058), (0, 0.23, 0.058), 0.0118, bore=0.0078)   # barrel, sights, hammer
    S.slab((0, 0.206, 0.0845), (0.0045, 0.014, 0.011), dk, r=0.001).slab((0, 0.008, 0.0835), (0.026, 0.012, 0.011), dk, r=0.0015)
    S.cut_slab((0, 0.008, 0.0885), (0.006, 0.02, 0.008), "#0a0c12", k=0.0004, r=0.0005)
    S.limb([(0, -0.004, 0.05), (0, -0.011, 0.066), (0, -0.018, 0.074)], [0.0055, 0.005, 0.0035], lt)
    for i in range(4):
        S.cut_limb([(-0.006, -0.0195 + i * 0.0018, 0.0765 - i * 0.0004), (0.006, -0.0195 + i * 0.0018, 0.0765 - i * 0.0004)], 0.0005, dk, k=0.0002)
    S.build("Barrel", W("steel"), P, voxel=0.0009)
    for s in (-1, 1):
        for i, (y, w, a) in enumerate(((0.095, 0.0025, 0), (0.106, 0.0025, 35), (0.117, 0.0025, -35), (0.13, 0.0025, 0), (0.143, 0.0025, 35), (0.156, 0.0025, 0), (0.166, 0.0025, -35))):
            L.box(f"Rune{s}{i}", (0.0015, w, 0.0105), (s * 0.0172, y, 0.055), (a, 0, 0), material=ICE_GLOW, parent=P)
        L.box(f"Rear_Dot{s}", (0.0028, 0.001, 0.0028), (s * 0.0075, 0.0015, 0.086), material=ICE_GLOW, parent=P)
    L.box("Front_Dot", (0.003, 0.001, 0.003), (0, 0.1985, 0.0878), material=ICE_GLOW, parent=P)
    S = Sculpt(dk, k=0.003)                              # frame, rail, controls, guard
    S.slab((0, 0.095, 0.028), (0.031, 0.18, 0.022), r=0.003).slab((0, -0.004, 0.041), (0.028, 0.034, 0.011), rot=(14, 0, 0), r=0.004)
    for i in range(5):
        S.cut_slab((0, 0.125 + i * 0.0125, 0.016), (0.05, 0.005, 0.005), "#0a0c12", k=0.0006, r=0.0008)
    for s in (-1, 1):
        S.slab((s * 0.0165, 0.062, 0.034), (0.004, 0.034, 0.006), "#8a96ae", r=0.0014, k=0.0006).slab((s * 0.0168, 0.018, 0.036), (0.0045, 0.014, 0.008), "#8a96ae", rot=(-20, 0, 0), r=0.0015, k=0.0006)
        S.rod((s * 0.014, 0.083, 0.026), (s * 0.0178, 0.083, 0.026), 0.0042, "#8a96ae", k=0.0006)
    guard(S, 0.03, 0.088, 0.018, -0.014, col=dk)
    S.build("Frame", W("steel"), P, voxel=VOX)
    grip = L.empty("Grip", (0, 0.022, 0.022), (-17, 0, 0), parent=P)
    S = Sculpt(dk, k=0.003).slab((0, 0, -0.06), (0.027, 0.045, 0.125), r=0.008).slab((0, -0.0015, -0.126), (0.031, 0.05, 0.012), "#c89a48", r=0.003, k=0.0006)
    for i in range(9):
        S.cut_limb([(-0.012, -0.0235, -0.03 - i * 0.009), (0.012, -0.0235, -0.03 - i * 0.009)], 0.0012, "#10131c", k=0.0008)
    S.build("Grip_Core", W("steel"), grip, voxel=VOX)
    S = Sculpt("#dccfae", k=0.001)                       # carved bone scales with a brass skull
    for s in (-1, 1):
        S.slab((s * 0.0145, 0.001, -0.062), (0.006, 0.036, 0.096), r=0.0028)
        for i in range(7):
            S.cut_limb([(s * 0.0178, -0.015, -0.082 - i * 0.004), (s * 0.0178, 0.018, -0.072 - i * 0.004)], 0.0007, "#7a6a48", k=0.0004)
        skull(S, (s * 0.0178, 0.001, -0.044), 0.0085, s, eye="#103848", col="#d8a850")
        screw(S, (s * 0.0178, 0.001, -0.022), (1, 0, 0), 0.003, "#d8a850")
    S.build("Grip_Bone", W("bone"), grip, voxel=0.0009)
    return {"muzzle": Vector((0, 0.232, 0.058)), "eject": Vector((0.03, 0.085, 0.075)), "flash": 0.07}


# ------------------------------------------------------------------ 2. Kesik Namlu: engraved sawn-off double barrel
def build_shotgun(root):
    P = root
    st, dk, br, wd = "#64728e", "#282e3e", "#d8a348", "#8a4a26"
    S = Sculpt(st, k=0.0015)
    for s in (-1, 1):
        S.rod((s * 0.0188, 0.075, 0.05), (s * 0.0188, 0.385, 0.05), 0.0192, r1=0.0178)
        S.rod((s * 0.0188, 0.37, 0.05), (s * 0.0188, 0.386, 0.05), 0.0196, "#8a98b2", k=0.0006)
        S.cut_rod((s * 0.0188, 0.34, 0.05), (s * 0.0188, 0.40, 0.05), 0.0145, "#06070a")
        for y in (0.205, 0.215, 0.31, 0.32):
            S.cut_limb(ring_pts((s * 0.0188, y, 0.05), 0.0192), 0.0008, dk, k=0.0006)
        for k in range(4):                               # hacksaw marks and scratches
            S.cut_limb([(s * (0.008 + k * 0.007), 0.23 + k * 0.021, 0.0685), (s * (0.014 + k * 0.006), 0.245 + k * 0.02, 0.067)], 0.0005, "#c8d2e4", k=0.0003)
    S.slab((0, 0.23, 0.0695), (0.0095, 0.31, 0.008), dk, r=0.0015)
    for i in range(30):
        S.cut_limb([(-0.005, 0.085 + i * 0.0098, 0.074), (0.005, 0.085 + i * 0.0098, 0.074)], 0.0007, "#141824", k=0.0003)
    S.ball((0, 0.375, 0.0755), 0.0035, br, k=0.0004)
    S.build("Barrels", W("steel"), P, voxel=VOX)
    S = Sculpt(br, k=0.0015)                             # brass bands with thorn relief
    for y in (0.17, 0.275, 0.35):
        for s in (-1, 1):
            S.rod((s * 0.0188, y - 0.008, 0.05), (s * 0.0188, y + 0.008, 0.05), 0.0222, edge=0.002)
        S.slab((0, y, 0.05), (0.03, 0.016, 0.0445), r=0.002)
        for s in (-1, 1):
            S.cut_limb(ring_pts((s * 0.0188, y, 0.05), 0.0224), 0.0011, "#5a3a14", k=0.0008)
            S.rod((s * 0.0385, y, 0.05), (s * 0.0425, y, 0.05), 0.006, k=0.0006)
        S.slab((0, y, 0.0755), (0.012, 0.012, 0.007), r=0.002)
    S.build("Bands", W("gold"), P, voxel=VOX)
    for y in (0.17, 0.275, 0.35):
        for s in (-1, 1):
            L.sphere(f"BandGem{y}{s}", 0.0042, (s * 0.0425, y, 0.05), material=VIOLET, segs=10, parent=P)
    S = Sculpt(wd, k=0.004)                              # chequered walnut fore-end
    S.slab((0, 0.135, 0.028), (0.052, 0.115, 0.034), r=0.012).slab((0, 0.19, 0.03), (0.044, 0.03, 0.026), "#5a2e16", r=0.01)
    for s in (-1, 1):
        for i in range(8):
            S.cut_limb([(s * 0.0262, 0.09 + i * 0.011, 0.018), (s * 0.0262, 0.10 + i * 0.011, 0.037)], 0.0009, "#3a1c0c", k=0.0006)
            S.cut_limb([(s * 0.0262, 0.10 + i * 0.011, 0.018), (s * 0.0262, 0.09 + i * 0.011, 0.037)], 0.0009, "#3a1c0c", k=0.0006)
    S.build("Forend", W("wood"), P, voxel=VOX)
    S = Sculpt(dk, k=0.002)                              # receiver, engraved plates, hammers, lever
    S.slab((0, 0.045, 0.046), (0.05, 0.08, 0.055), r=0.007).slab((0, 0.02, 0.07), (0.044, 0.03, 0.016), r=0.005)
    S.rod((-0.027, 0.075, 0.03), (0.027, 0.075, 0.03), 0.0065, "#98a4ba", k=0.0006)
    for s in (-1, 1):
        S.slab((s * 0.0255, 0.043, 0.047), (0.005, 0.062, 0.042), "#a8b4c8", r=0.002, k=0.0006)
        S.cut_limb(ring_pts((s * 0.0282, 0.047, 0.048), 0.0165, plane="yz"), 0.0008, "#303a50", k=0.0004)
        for k in range(5):                               # scrollwork
            S.cut_limb([(s * 0.0282, 0.047 + math.cos(a) * (0.0035 + 0.0008 * a) - 0.021 + k * 0.0105, 0.0315 + math.sin(a) * (0.001 + 0.0006 * a)) for a in np.linspace(0, 5, 12)],
                       0.0005, "#303a50", k=0.0003)
        for y, z in ((0.019, 0.062), (0.019, 0.033), (0.069, 0.062)):
            screw(S, (s * 0.0285, y, z), (1, 0, 0), 0.0028, br)
        S.limb([(s * 0.013, 0.012, 0.072), (s * 0.013, 0.004, 0.084), (s * 0.014, -0.008, 0.091), (s * 0.015, -0.016, 0.089)], [0.0062, 0.005, 0.0042, 0.0026], "#a8b4c8", k=0.001)
        for i in range(4):
            S.cut_limb([(s * 0.013 - 0.005, -0.006 - i * 0.0025, 0.0952 - i * 0.0006), (s * 0.013 + 0.006, -0.006 - i * 0.0025, 0.0952 - i * 0.0006)], 0.0005, dk, k=0.0002)
    S.limb([(0, 0.022, 0.08), (0.004, 0.002, 0.081), (0.012, -0.014, 0.08)], [0.005, 0.0045, 0.0055], br, k=0.001)
    guard(S, 0.0, 0.066, 0.02, -0.018, 0.0036, br)
    S.build("Receiver", W("steel"), P, voxel=0.001)
    S = Sculpt("#e0d4b8", k=0.001)
    for s in (-1, 1):
        skull(S, (s * 0.0278, 0.047, 0.049), 0.0115, s, eye="#ff7a20")
    S.build("Skulls", W("bone"), P, voxel=0.0008)
    grip = L.empty("Grip", (0, 0.004, 0.036), (-32, 0, 0), parent=P)
    S = Sculpt(wd, k=0.006).limb([(0, 0.0, 0.0), (0, -0.002, -0.06), (0, 0.006, -0.145)], [0.023, 0.0215, 0.026]).slab((0, 0, 0.004), (0.045, 0.05, 0.03), r=0.012)
    S.build("Grip_Wood", W("wood"), grip, voxel=VOX)
    S = Sculpt("#4a2c1c", k=0.0012)                      # leather wrap and brass cap
    for i in range(9):
        z = -0.032 - i * 0.0105
        S.limb([(math.cos(a) * 0.0235, -0.0005 + math.sin(a) * 0.0235, z - a * 0.0016) for a in np.linspace(0, 6.4, 18)], 0.0052, "#5a3824" if i % 2 else "#452818", k=0.0008)
    S.build("Wrap", W("skin"), grip, voxel=VOX)
    S = Sculpt(br, k=0.002).rod((0, 0.004, -0.142), (0, 0.007, -0.165), 0.0285, r1=0.022, edge=0.003)
    S.build("Grip_Cap", W("gold"), grip, voxel=VOX)
    return {"muzzle": Vector((0, 0.39, 0.05)), "eject": Vector((0.02, 0.0, 0.085)), "flash": 0.13, "double": 0.0188}


# ------------------------------------------------------------------ 3. Makineli: belt-fed gun with a red-hot shroud
def build_machinegun(root):
    P = root
    st, dk, lt, ol = "#66728a", "#2a303c", "#a4b0c2", "#5a6244"
    S = Sculpt(dk, k=0.002)
    S.slab((0, 0.06, 0.044), (0.05, 0.215, 0.056), r=0.005).slab((0, -0.045, 0.05), (0.042, 0.02, 0.046), st, r=0.006)
    S.rod((0, -0.066, 0.05), (0, -0.045, 0.05), 0.0165, "#3c4454", edge=0.003).cut_rod((0, -0.07, 0.05), (0, -0.06, 0.05), 0.0095, "#0a0b10")
    for s in (-1, 1):
        S.cut_slab((s * 0.026, 0.055, 0.047), (0.005, 0.12, 0.02), "#171b24", k=0.0008, r=0.0015)
        S.slab((s * 0.0255, 0.055, 0.02), (0.004, 0.17, 0.006), st, r=0.0015, k=0.0006)
        for y in (-0.03, 0.03, 0.09, 0.15):
            screw(S, (s * 0.026, y, 0.031), (1, 0, 0), 0.003, lt)
            screw(S, (s * 0.026, y, 0.064), (1, 0, 0), 0.0022, lt)
    S.limb([(0.025, 0.08, 0.047), (0.043, 0.08, 0.047)], 0.0036, lt, k=0.0008).ball((0.046, 0.08, 0.047), 0.0066, "#1c1e26", k=0.0006)
    guard(S, -0.004, 0.052, 0.018, -0.016, 0.0034, st)
    S.build("Receiver", W("steel"), P, voxel=VOX)
    S = Sculpt(st, k=0.0015).slab((0, 0.045, 0.08), (0.047, 0.165, 0.02), r=0.006)          # top cover with ribs, latch, rear sight
    for i in range(7):
        S.cut_slab((0, -0.018 + i * 0.0185, 0.091), (0.034, 0.0075, 0.005), dk, k=0.0008, r=0.0015)
    S.slab((0, -0.036, 0.082), (0.03, 0.012, 0.022), lt, r=0.003).slab((0, -0.022, 0.0965), (0.022, 0.01, 0.014), dk, r=0.0016).cut_slab((0, -0.022, 0.103), (0.005, 0.02, 0.009), "#0a0b10", k=0.0003, r=0.0005)
    S.slab((-0.018, 0.115, 0.09), (0.008, 0.02, 0.008), lt, r=0.002)
    S.build("Cover", W("steel"), P, voxel=VOX)
    S = Sculpt("#4a5a80", k=0.0012).rod((0, 0.165, 0.05), (0, 0.39, 0.05), 0.0265, bore=0.022, edge=0.0012)     # perforated shroud
    for i in range(9):
        for j in range(8):
            a = math.radians(j * 45 + (22.5 if i % 2 else 0))
            c = (math.cos(a), math.sin(a))
            y = 0.186 + i * 0.0225
            S.cut_limb([(c[0] * 0.018, y - 0.0045, 0.05 + c[1] * 0.018), (c[0] * 0.018, y + 0.0045, 0.05 + c[1] * 0.018), (c[0] * 0.03, y + 0.0045, 0.05 + c[1] * 0.03),
                        (c[0] * 0.03, y - 0.0045, 0.05 + c[1] * 0.03), (c[0] * 0.018, y - 0.0045, 0.05 + c[1] * 0.018)], 0.0052, "#ffa040", k=0.0008)
    for y in (0.163, 0.386):
        S.rod((0, y, 0.05), (0, y + 0.012, 0.05), 0.0295, lt, edge=0.002, bore=0.012)
    S.build("Shroud", W("steel"), P, voxel=VOX)
    L.cyl("HotBarrel", 0.0145, 0.225, (0, 0.28, 0.05), (90, 0, 0), material=EMBER, verts=20, parent=P)
    S = Sculpt(dk, k=0.001).rod((0, 0.39, 0.05), (0, 0.435, 0.05), 0.0115).rod((0, 0.43, 0.05), (0, 0.475, 0.05), 0.0135, st, r1=0.0185, edge=0.0015)
    for j in range(6):
        a = math.radians(j * 60 + 30)
        S.cut_slab((math.cos(a) * 0.017, 0.458, 0.05 + math.sin(a) * 0.017), (0.012, 0.028, 0.0045), "#0a0b10", rot=(0, -math.degrees(a), 0), k=0.0005, r=0.001)
    S.cut_rod((0, 0.44, 0.05), (0, 0.48, 0.05), 0.0098, "#060709")
    S.slab((0, 0.39, 0.088), (0.006, 0.01, 0.024), st, r=0.0012).limb(ring_pts((0, 0.39, 0.103), 0.0085, 18), 0.0016, st, k=0.0006)
    S.build("Muzzle", W("steel"), P, voxel=VOX)
    L.box("Front_Dot", (0.003, 0.002, 0.003), (0, 0.386, 0.102), material=EMBER, parent=P)
    S = Sculpt(st, k=0.002).limb([(0.017, 0.005, 0.09), (0.019, 0.005, 0.114), (0.019, 0.02, 0.12)], 0.0042).limb([(0.019, 0.095, 0.12), (0.019, 0.112, 0.112), (0.017, 0.112, 0.09)], 0.0042)
    S.limb([(0.019, 0.018, 0.12), (0.019, 0.1, 0.12)], 0.0062, "#3a2618", k=0.0006)
    for i in range(9):
        S.cut_limb(ring_pts((0.019, 0.026 + i * 0.0085, 0.12), 0.0062, 14), 0.0008, "#1a100a", k=0.0004)
    S.build("Handle", W("skin"), P, voxel=0.001)
    S = Sculpt(ol, k=0.002)                              # ammo box: pressed ribs, latch, stencil, chipped paint
    S.slab((-0.064, 0.035, 0.002), (0.062, 0.1, 0.076), r=0.006).slab((-0.064, 0.035, 0.042), (0.066, 0.104, 0.012), "#6c7650", r=0.003, k=0.0008)
    for z in (-0.02, 0.022):
        S.slab((-0.0955, 0.035, z), (0.004, 0.09, 0.006), "#6c7650", r=0.0018)
    S.slab((-0.064, -0.0165, 0.036), (0.018, 0.006, 0.022), lt, r=0.002, k=0.0006)
    for c, r in (((-0.095, -0.012, 0.045), 0.008), ((-0.035, -0.016, 0.03), 0.007), ((-0.095, 0.08, -0.02), 0.01)):
        S.paint(c, r, "#a8a090", 0.003)
    for i in range(4):
        S.slab((-0.0955, 0.012 + i * 0.0145, 0.001), (0.0024, 0.0075, 0.014), "#e8d8a0", r=0.0008, k=0.0003, rot=(12, 0, 0))
    S.build("Ammo_Box", W("skin"), P, voxel=VOX)
    S = Sculpt("#dca84c", k=0.0004)                      # belt of cartridges curling into the feed tray
    for i in range(11):
        t = i / 10.0
        x, z, a = -0.072 + t * 0.05, 0.05 + math.sin(t * math.pi * 0.85) * 0.032 + t * 0.012, 0
        S.rod((x, 0.012, z), (x, 0.043, z), 0.0046, edge=0.0008).rod((x, 0.0105, z), (x, 0.0125, z), 0.005, "#a87830")
        S.rod((x, 0.043, z), (x, 0.049, z), 0.0044, r1=0.0028).limb([(x, 0.049, z), (x, 0.059, z)], [0.0028, 0.0008], "#d07848")
        S.cut_ball((x, 0.0095, z), 0.0016, "#5a3c14", k=0.0003)
        if i % 1 == 0 and i < 10:
            S.slab((x + 0.0026, 0.031, z + 0.0005), (0.0066, 0.008, 0.0105), "#4a5262", r=0.0012)
    S.build("Belt", W("gold"), P, voxel=0.0009)
    grip = L.empty("Grip", (0, -0.018, 0.018), (-16, 0, 0), parent=P)
    S = Sculpt("#33353e", k=0.003).slab((0, 0, -0.056), (0.031, 0.044, 0.118), r=0.011)
    for s in (-1, 1):
        for i in range(7):
            for j in range(3):
                S.ball((s * 0.0152, -0.011 + j * 0.011, -0.025 - i * 0.012), (0.0022, 0.0035, 0.0035), "#4c505c", k=0.0008)
    for i in range(3):
        S.cut_ball((0, 0.026, -0.032 - i * 0.022), (0.02, 0.0085, 0.01), k=0.003)
    S.build("Grip_Core", W("skin"), grip, voxel=VOX)
    S = Sculpt(st, k=0.001)                              # folded bipod with spiked feet
    for s in (-1, 1):
        S.limb([(s * 0.012, 0.37, 0.018), (s * 0.021, 0.2, 0.013)], 0.0042).limb([(s * 0.021, 0.21, 0.013), (s * 0.022, 0.185, 0.011)], [0.006, 0.004], dk)
    S.slab((0, 0.372, 0.021), (0.034, 0.014, 0.012), dk, r=0.003)
    S.build("Bipod", W("steel"), P, voxel=VOX)
    return {"muzzle": Vector((0, 0.48, 0.05)), "eject": Vector((0.04, 0.07, 0.07)), "flash": 0.10}


# ------------------------------------------------------------------ 4. Plazma Topu: caged star in a brass and copper reactor
def build_plasma(root):
    P = root
    st, dk, br, cu, lt = "#66789c", "#283048", "#dca64a", "#cc7444", "#b4c4dc"
    S = Sculpt(dk, k=0.004)                              # armoured rear housing with vents and a dial
    S.rod((0, -0.035, 0.05), (0, 0.12, 0.05), 0.0405, edge=0.007).slab((0, 0.045, 0.05), (0.09, 0.11, 0.05), st, r=0.01).slab((0, 0.05, 0.088), (0.046, 0.12, 0.018), st, r=0.006)
    S.rod((0, 0.118, 0.05), (0, 0.15, 0.05), 0.0405, st, r1=0.033, edge=0.003)
    for s in (-1, 1):
        for i in range(5):
            S.cut_slab((s * 0.046, 0.012 + i * 0.0155, 0.05), (0.008, 0.0065, 0.034), "#0c1220", rot=(18, 0, 0), k=0.001, r=0.0015)
        for y, z in ((-0.001, 0.069), (0.09, 0.069), (0.09, 0.031)):
            screw(S, (s * 0.0445, y, z), (1, 0, 0), 0.0034, br)
    S.rod((0, -0.041, 0.052), (0, -0.033, 0.052), 0.027, br, k=0.0008, edge=0.002).cut_rod((0, -0.045, 0.052), (0, -0.0385, 0.052), 0.0215, "#10283a", k=0.0006)
    for i in range(9):
        a = math.radians(-210 + i * 30 + 180)
        S.slab((math.cos(a) * 0.017, -0.0385, 0.052 + math.sin(a) * 0.017), (0.0055, 0.002, 0.0014), "#e8f4ff", rot=(0, -math.degrees(a), 0), r=0.0005, k=0.0002)
    S.build("Body", W("steel"), P, voxel=VOX)
    L.box("Needle", (0.0022, 0.0015, 0.02), (0.005, -0.0405, 0.058), (0, 35, 0), material=EMBER, parent=P)
    L.sphere("Hub", 0.0038, (0, -0.0405, 0.052), material=EMBER, segs=10, parent=P)
    L.cyl("Chamber_Core", 0.0195, 0.125, (0, 0.212, 0.05), (90, 0, 0), material=GLASS, verts=24, parent=P)
    rng = random.Random(3)
    S = Sculpt("#e8ffff", k=0.002)                       # lightning crawling over the core
    for k in range(5):
        a, pts = k * 1.257, []
        for i in range(8):
            a += rng.uniform(-0.55, 0.55)
            pts.append((math.cos(a) * 0.0215, 0.155 + i * 0.0165, 0.05 + math.sin(a) * 0.0215))
        S.limb(pts, 0.0013)
    S.build("Arcs", FLASH_ICE, P, voxel=0.0009)
    S = Sculpt(br, k=0.0015)                             # brass cage
    for y in (0.152, 0.272):
        S.rod((0, y - 0.009, 0.05), (0, y + 0.009, 0.05), 0.0425, edge=0.003, bore=0.02)
        for i in range(12):
            a = i * math.pi / 6
            S.ball((math.cos(a) * 0.0425, y, 0.05 + math.sin(a) * 0.0425), 0.0032, "#ffd888", k=0.0004)
    S.rod((0, 0.209, 0.05), (0, 0.215, 0.05), 0.0385, edge=0.002, bore=0.0315)
    for i in range(6):
        a = i * math.pi / 3 + 0.52
        S.limb([(math.cos(a) * 0.0355, 0.155, 0.05 + math.sin(a) * 0.0355), (math.cos(a) * 0.0385, 0.212, 0.05 + math.sin(a) * 0.0385), (math.cos(a) * 0.0355, 0.27, 0.05 + math.sin(a) * 0.0355)], 0.0034)
    S.build("Cage", W("gold"), P, voxel=VOX)
    S = Sculpt(st, k=0.001).rod((0, 0.275, 0.05), (0, 0.365, 0.05), 0.0285, r1=0.024, edge=0.002).cut_rod((0, 0.345, 0.05), (0, 0.38, 0.05), 0.0165, "#0a1a2a")
    for i in range(3):                                   # claw prongs
        a = math.radians(90 + i * 120)
        c = (math.cos(a), math.sin(a))
        S.limb([(c[0] * 0.027, 0.33, 0.05 + c[1] * 0.027), (c[0] * 0.04, 0.37, 0.05 + c[1] * 0.04), (c[0] * 0.036, 0.41, 0.05 + c[1] * 0.036), (c[0] * 0.018, 0.435, 0.05 + c[1] * 0.018)],
               [0.0085, 0.0075, 0.006, 0.002], lt, k=0.002)
    S.build("Emitter", W("steel"), P, voxel=VOX)
    S = Sculpt(cu, k=0.0006)                             # copper winding
    for i in range(7):
        S.limb(ring_pts((0, 0.289 + i * 0.0085, 0.05), 0.0305, 30), 0.0041, cu if i % 2 else "#e89058")
    S.build("Coils", W("gold"), P, voxel=VOX)
    L.sphere("Star", 0.0135, (0, 0.392, 0.05), material=FLASH_CYAN, segs=14, parent=P)
    for i, y in enumerate((0.0, 0.066)):                 # power cells in clips on the left
        S = Sculpt(lt, k=0.0008).rod((-0.063, y - 0.004, 0.022), (-0.063, y + 0.054, 0.022), 0.0165, edge=0.003)
        S.cut_rod((-0.063, y + 0.012, 0.022), (-0.063, y + 0.038, 0.022), 0.0172, dk).rod((-0.063, y + 0.012, 0.022), (-0.063, y + 0.038, 0.022), 0.011)
        S.rod((-0.063, y - 0.009, 0.022), (-0.063, y - 0.003, 0.022), 0.0085, br).slab((-0.047, y + 0.005, 0.03), (0.018, 0.008, 0.026), dk, r=0.002).slab((-0.047, y + 0.045, 0.03), (0.018, 0.008, 0.026), dk, r=0.002)
        S.build(f"Cell{i}", W("steel"), P, voxel=VOX)
        L.cyl(f"Cell_Glow{i}", 0.0148, 0.025, (-0.063, y + 0.025, 0.022), (90, 0, 0), material=ICE_GLOW, verts=20, parent=P)
    S = Sculpt("#20232c", k=0.0008)                      # ribbed cables and brass couplings
    for i, (x, z, col) in enumerate(((-0.022, 0.098, "#20232c"), (0.0, 0.103, "#7a2c22"), (0.022, 0.098, "#20232c"))):
        pts = [(x, 0.095, z - 0.006), (x, 0.13, z + 0.008), (x * 1.05, 0.19, z + 0.006), (x * 0.95, 0.25, z - 0.002), (x * 0.8, 0.285, z - 0.018)]
        S.limb(pts, 0.0046, col)
        for q in (pts[0], pts[-1]):
            S.ball(q, 0.0072, br, k=0.0006)
    S.build("Cables", W("skin"), P, voxel=VOX)
    S = Sculpt(st, k=0.002).slab((0, 0.045, 0.105), (0.01, 0.1, 0.024), r=0.003).cut_slab((0, 0.045, 0.107), (0.03, 0.07, 0.0085), dk, r=0.003, k=0.0008)
    S.slab((0, 0.002, 0.121), (0.004, 0.006, 0.01), br, r=0.001)
    S.build("Top_Fin", W("steel"), P, voxel=VOX)
    L.box("Top_Glow", (0.005, 0.066, 0.006), (0, 0.045, 0.107), material=ICE_GLOW, parent=P)
    grip = L.empty("Grip", (0, 0.01, 0.014), (-13, 0, 0), parent=P)
    S = Sculpt("#2c303c", k=0.003).slab((0, 0, -0.056), (0.034, 0.046, 0.118), r=0.011)
    for i in range(8):
        S.cut_limb([(-0.018, -0.0245, -0.022 - i * 0.011), (0.018, -0.0245, -0.022 - i * 0.011)], 0.0018, "#12141a", k=0.001)
    S.build("Grip_Core", W("skin"), grip, voxel=VOX)
    return {"muzzle": Vector((0, 0.44, 0.05)), "eject": None, "flash": 0.11}


# ------------------------------------------------------------------ 5. Kriyo Topu: dragon-jawed glacier cannon
def build_cryo(root):
    P = root
    st, dk, br, lt, ic = "#4a64a4", "#242c48", "#d8a448", "#b8c8e0", "#7cd4ff"
    S = Sculpt(st, k=0.004)
    S.slab((0, 0.085, 0.048), (0.07, 0.235, 0.066), r=0.014).slab((0, 0.08, 0.084), (0.046, 0.2, 0.02), "#6a84c0", r=0.006)
    S.slab((0, -0.036, 0.05), (0.056, 0.02, 0.052), dk, r=0.008)
    for s in (-1, 1):
        S.limb([(s * 0.03, -0.025, 0.078), (s * 0.036, 0.09, 0.076), (s * 0.034, 0.2, 0.072)], [0.005, 0.0055, 0.0045], br, k=0.0012)
        for i in range(5):
            S.cut_slab((s * 0.036, 0.0 + i * 0.022, 0.054), (0.008, 0.01, 0.024), "#0c1430", rot=(22, 0, 0), k=0.001, r=0.002)
        for y in (-0.018, 0.115, 0.185):
            screw(S, (s * 0.0355, y, 0.035), (1, 0, 0), 0.0036, br)
    S.rod((0, -0.052, 0.05), (0, -0.044, 0.05), 0.021, br, edge=0.002, k=0.0006).cut_rod((0, -0.056, 0.05), (0, -0.0485, 0.05), 0.016, "#0a1a30", k=0.0004)
    for i in range(6):
        S.cut_slab((0, 0.0 + i * 0.03, 0.0945), (0.03, 0.01, 0.005), dk, k=0.0008, r=0.0015)
    S.build("Body", W("steel"), P, voxel=VOX)
    for i in range(6):                                   # snowflake sight glass on the back
        L.box(f"Flake{i}", (0.026, 0.0015, 0.0022), (0, -0.0498, 0.05), (0, i * 30, 0), material=ICE_GLOW, parent=P)
        if i < 5:
            L.box(f"TopGlow{i}", (0.024, 0.006, 0.002), (0, 0.0 + i * 0.03, 0.0935), material=VIOLET, parent=P)
    for s in (-1, 1):                                    # pressure tanks: gauge glass, valves, hoses
        S = Sculpt(lt, k=0.001).limb([(s * 0.056, 0.012, 0.012), (s * 0.056, 0.158, 0.012)], 0.0225)
        S.cut_rod((s * 0.056, 0.066, 0.012), (s * 0.056, 0.106, 0.012), 0.0235, dk).rod((s * 0.056, 0.06, 0.012), (s * 0.056, 0.11, 0.012), 0.014)
        for y in (0.022, 0.06, 0.112, 0.15):
            S.rod((s * 0.056, y - 0.004, 0.012), (s * 0.056, y + 0.004, 0.012), 0.0248, br, edge=0.0015, k=0.0005)
        S.rod((s * 0.056, -0.018, 0.012), (s * 0.056, -0.008, 0.012), 0.008, br).slab((s * 0.056, -0.022, 0.012), (0.026, 0.005, 0.007), "#c04030", r=0.002)
        S.limb([(s * 0.056, 0.178, 0.012), (s * 0.058, 0.205, 0.02), (s * 0.04, 0.222, 0.036)], 0.0055, "#20232c")
        S.paint((s * 0.06, 0.02, 0.03), 0.012, "#f4fcff", 0.01).paint((s * 0.056, 0.14, 0.034), 0.014, "#f4fcff", 0.01)
        S.build(f"Tank{s}", W("steel"), P, voxel=VOX)
        L.cyl(f"Tank_Glow{s}", 0.0198, 0.04, (s * 0.056, 0.086, 0.012), (90, 0, 0), material=ICE_GLOW, verts=20, parent=P)
    S = Sculpt(dk, k=0.002).rod((0, 0.19, 0.05), (0, 0.262, 0.05), 0.043, r1=0.047, edge=0.004)                   # muzzle: iron jaws
    S.cut_rod((0, 0.235, 0.05), (0, 0.28, 0.05), 0.034, "#0a1830")
    S.rod((0, 0.192, 0.05), (0, 0.202, 0.05), 0.0475, br, edge=0.002, bore=0.03)
    for i in range(8):
        a = math.radians(i * 45 + 22.5)
        c = (math.cos(a), math.sin(a))
        S.limb([(c[0] * 0.043, 0.245, 0.05 + c[1] * 0.043), (c[0] * 0.052, 0.275, 0.05 + c[1] * 0.052), (c[0] * 0.044, 0.31, 0.05 + c[1] * 0.044)], [0.009, 0.0075, 0.0012], lt, k=0.002)
    for s in (-1, 1):                                    # horns sweeping back and ember eyes: a dragon's head
        S.limb([(s * 0.026, 0.225, 0.088), (s * 0.036, 0.195, 0.104), (s * 0.046, 0.155, 0.113)], [0.0095, 0.007, 0.001], "#dccfae", k=0.002)
    S.build("Jaws", W("steel"), P, voxel=VOX)
    ice_items = [((0, 0.24, 0.05), (0, 0.42, 0.05), 0.032, ic)]
    rng = random.Random(4)
    for i in range(7):
        a = i * 0.9
        ice_items.append(((math.cos(a) * 0.02, 0.24, 0.05 + math.sin(a) * 0.02), (math.cos(a) * 0.045, 0.33 + rng.uniform(-0.02, 0.03), 0.05 + math.sin(a) * 0.045), 0.012, "#a8e8ff"))
    for i in range(16):                                  # frost growing over the housing
        s = rng.choice((-1, 1))
        b = (s * rng.uniform(0.015, 0.033), rng.uniform(0.09, 0.2), 0.084)
        ice_items.append((b, (b[0] + s * rng.uniform(0.0, 0.016), b[1] + rng.uniform(-0.015, 0.015), 0.084 + rng.uniform(0.014, 0.036)), rng.uniform(0.004, 0.0075), "#b8f0ff"))
    ci_cast.spikes("Ice", ice_items, W("ice"), P, sides=6, tip=1.2, base=0.75)
    L.cyl("Spike_Core", 0.015, 0.14, (0, 0.31, 0.05), (-90, 0, 0), material=ICE_GLOW, verts=6, radius2=0.0, parent=P, smooth=False)
    grip = L.empty("Grip", (0, -0.008, 0.02), (-15, 0, 0), parent=P)
    S = Sculpt("#4a2c1c", k=0.0015).slab((0, 0, -0.058), (0.034, 0.046, 0.118), r=0.013)
    for i in range(8):
        S.limb([(-0.0165, -0.018, -0.018 - i * 0.0115), (0, -0.0245, -0.022 - i * 0.0115), (0.0165, -0.018, -0.026 - i * 0.0115)], 0.0036, "#5e3a26" if i % 2 else "#452818", k=0.0008)
    S.build("Grip_Core", W("skin"), grip, voxel=VOX)
    S = Sculpt(br, k=0.002).slab((0, 0, -0.121), (0.041, 0.054, 0.014), r=0.004)
    S.build("Grip_Cap", W("gold"), grip, voxel=VOX)
    return {"muzzle": Vector((0, 0.42, 0.05)), "eject": None, "flash": 0.12}


# ------------------------------------------------------------------ frames
WEAPONS = {
    # name: builder, hold position (camera space), hold rotation, scale, fire frames, flash palette, flash size scale
    # v0.11: still aimed at the crosshair, but held further out and turned a little more, so the flank, the top and the
    # barrel are all visible instead of the back plate
    "Pistol": (build_pistol, (0.10, 0.27, -0.125), (13, 0, 17), 1.0, 3, "fire"),
    "Shotgun": (build_shotgun, (0.115, 0.27, -0.14), (13, 0, 17), 1.0, 3, "fire"),
    "MachineGun": (build_machinegun, (0.13, 0.35, -0.16), (14, 0, 17), 1.0, 2, "fire"),
    "Plasma": (build_plasma, (0.13, 0.34, -0.165), (15, 0, 18), 1.0, 3, "cyan"),
    "Cryo": (build_cryo, (0.13, 0.34, -0.165), (15, 0, 17), 1.0, 3, "ice"),
}
PALETTES = {"fire": (FLASH_HOT, FLASH_FIRE, FLASH_RED, (1.0, 0.6, 0.25)),
            "cyan": (FLASH_HOT, FLASH_CYAN, FLASH_ICE, (0.4, 0.9, 1.0)),
            "ice": (FLASH_HOT, FLASH_ICE, FLASH_VIOLET, (0.7, 0.85, 1.0))}
# per fire frame: (recoil back, recoil up degrees, flash scale, casing)
RECOIL = {3: [(0.014, 6.0, 1.0, False), (0.009, 3.5, 0.55, True), (0.004, 1.2, 0.0, False)],
          2: [(0.008, 2.0, 1.0, True), (0.005, 1.2, 0.75, False)]}


def setup_rig():
    sc = L.fresh_scene("CI_Weapons")
    cam = L.camera("Eye", (0, 0, 0), (90, 0, 0), lens=24.0)
    cam.data.sensor_fit = "HORIZONTAL"
    # light: cold moon key from the upper left, warm fire rim from the right, soft fill
    L.sun("Key", (-48, -28, -35), (0.82, 0.9, 1.0), 4.0)
    L.sun("Top", (20, 25, 0), (0.7, 0.85, 1.0), 1.6)
    L.area("Rim", (0.55, 0.5, 0.15), (0, 70, 0), (1.0, 0.6, 0.3), 9.0, 0.5)
    L.area("Fill", (-0.5, -0.1, 0.1), (75, 0, -70), (0.6, 0.72, 1.0), 7.0, 0.8)
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.35, 0.42, 0.55, 1.0)  # cold sky for the metals to reflect
    bg.inputs[1].default_value = 0.6
    L.use_cycles(sc, 48)
    L.tame_glow()
    return sc


def render_weapon(name):
    builder, hold, hold_rot, scale, fire_n, palette = WEAPONS[name]
    holder = L.empty(f"{name}_Hold", hold, hold_rot)
    holder.scale = (scale, scale, scale)
    kick = L.empty(f"{name}_Kick", (0, 0, 0), (0, 0, 0), parent=holder)
    info = builder(kick)
    hot, fire, outer, light_col = PALETTES[palette]

    w, h = SPRITE[0] * SCALE, SPRITE[1] * SCALE
    files = [L.render(os.path.join(OUT, f"T_{name}_Idle_0.png"), w, h)]
    for i, (back, up, flash, shell) in enumerate(RECOIL[fire_n]):
        kick.location = (0, -back, back * 0.3)
        kick.rotation_euler = (math.radians(up), 0, 0)
        extra = []
        if flash > 0:
            m = info["muzzle"]
            spots = [m]
            if info.get("double"):
                spots = [m + Vector((-info["double"], 0, 0)), m + Vector((info["double"], 0, 0))]
            for j, at in enumerate(spots):
                extra += muzzle_flash(f"Flash{i}_{j}", kick, at + Vector((0, 0.01, 0)), info["flash"] * flash, hot, fire, outer,
                                      seed=i * 7 + j)
            lamp = L.point_light(f"Flash_Light{i}", (0, 0, 0), light_col, 1.6 * flash, 0.03)
            lamp.parent = kick
            lamp.location = m + Vector((0, 0.02, 0.02))
            extra.append(lamp)
        if shell and info.get("eject") is not None:
            e = info["eject"]
            extra += casing(f"Shell{i}", kick, e + Vector((0.03, -0.01, 0.03)), (30, 70, 10))
        files.append(L.render(os.path.join(OUT, f"T_{name}_Fire_{i}.png"), w, h))
        for ob in extra:
            bpy.data.objects.remove(ob, do_unlink=True)
    kick.location = (0, 0, 0)
    kick.rotation_euler = (0, 0, 0)
    return holder, files


def remove_tree(ob):
    for c in list(ob.children_recursive):
        bpy.data.objects.remove(c, do_unlink=True)
    bpy.data.objects.remove(ob, do_unlink=True)


def preview(name, hold=None, rot=None):
    """Build one weapon in its idle pose (for framing in the camera view)."""
    holds = [ob for ob in bpy.context.scene.objects if ob.name.endswith("_Hold")]
    for ob in holds:
        remove_tree(ob)
    builder, h0, r0, scale, _, _ = WEAPONS[name]
    holder = L.empty(f"{name}_Hold", hold or h0, rot or r0)
    builder(L.empty(f"{name}_Kick", parent=holder))
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = SPRITE[0] * SCALE, SPRITE[1] * SCALE
    return holder


def main(only=None, keep=False):
    setup_rig()
    done = []
    for name in WEAPONS:
        if only and name not in only:
            continue
        holder, files = render_weapon(name)
        done += files
        if not keep:
            remove_tree(holder)
    print(f"[CI] {len(done)} weapon frames -> {OUT}")
    return done


if __name__ == "__main__" and not globals().get("CI_NO_MAIN"):
    # blender -b --factory-startup -P ci_weapons.py -- Pistol Cryo     (no names: all)
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
