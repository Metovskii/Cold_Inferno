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
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals()
                else r"C:\Users\user\Documents\Unreal Projects\Doomlike\Tools\Blender")
import importlib
import ci_lib as L
importlib.reload(L)

OUT = os.path.join(L.RAW, "Weapons", "raw")
SCALE = 4                 # raw renders are SCALE x the final sprite size
SPRITE = (320, 160)       # final sprite size (HUD scales it by an integer factor)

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


# ------------------------------------------------------------------ 1. Tabanca (heavy frost pistol)
def build_pistol(root):
    P = root
    # slide with front taper, serrations and a frost rune strip
    L.box("Slide", (0.034, 0.20, 0.036), (0, 0.10, 0.055), material=STEEL, bevel=0.004, parent=P)
    L.box("Slide_Top", (0.022, 0.19, 0.008), (0, 0.10, 0.076), material=STEEL_LIGHT, bevel=0.002, parent=P)
    serrations("Serr_L", 7, -0.0175, 0.02, 0.06, 0.058, (0.003, 0.004, 0.026), STEEL_DARK, P)
    serrations("Serr_R", 7, 0.0175, 0.02, 0.06, 0.058, (0.003, 0.004, 0.026), STEEL_DARK, P)
    L.box("Rune_L", (0.002, 0.10, 0.006), (-0.0178, 0.125, 0.052), material=ICE_GLOW, parent=P)
    L.box("Rune_L2", (0.002, 0.03, 0.004), (-0.0178, 0.155, 0.062), material=ICE_GLOW, parent=P)
    L.box("Eject_Port", (0.004, 0.035, 0.016), (0.017, 0.085, 0.062), material=STEEL_DARK, parent=P)
    # barrel and heavy compensator
    L.cyl("Barrel", 0.0085, 0.05, (0, 0.215, 0.058), (90, 0, 0), material=STEEL_DARK, parent=P)
    L.box("Comp", (0.036, 0.045, 0.034), (0, 0.222, 0.058), material=BLUED, bevel=0.005, parent=P)
    for i, y in enumerate((0.207, 0.222, 0.237)):
        L.box(f"Comp_Port{i}", (0.038, 0.006, 0.010), (0, y, 0.071), material=STEEL_DARK, parent=P)
    L.cyl("Bore", 0.0065, 0.004, (0, 0.2455, 0.058), (90, 0, 0), material=RUBBER, verts=12, parent=P)
    # sights
    L.box("Front_Sight", (0.005, 0.008, 0.010), (0, 0.205, 0.083), material=STEEL_DARK, parent=P)
    L.box("Front_Dot", (0.003, 0.002, 0.003), (0, 0.2005, 0.085), material=ICE_GLOW, parent=P)
    L.box("Rear_Sight", (0.026, 0.010, 0.010), (0, 0.012, 0.083), material=STEEL_DARK, bevel=0.001, parent=P)
    # frame, dust cover rail, trigger guard
    L.box("Frame", (0.030, 0.16, 0.020), (0, 0.09, 0.028), material=STEEL_DARK, bevel=0.003, parent=P)
    for i in range(4):
        L.box(f"Rail{i}", (0.032, 0.006, 0.004), (0, 0.125 + i * 0.012, 0.016), material=STEEL, parent=P)
    L.box("Guard_Front", (0.010, 0.006, 0.030), (0, 0.085, 0.004), (0, 0, 0), material=STEEL_DARK, parent=P)
    L.box("Guard_Bottom", (0.010, 0.05, 0.006), (0, 0.062, -0.010), material=STEEL_DARK, parent=P)
    L.box("Trigger", (0.006, 0.006, 0.020), (0, 0.055, 0.006), (20, 0, 0), material=STEEL_LIGHT, parent=P)
    # hammer and beavertail
    L.box("Hammer", (0.010, 0.012, 0.018), (0, -0.004, 0.072), (-25, 0, 0), material=STEEL_LIGHT, bevel=0.002, parent=P)
    L.box("Beaver", (0.028, 0.025, 0.010), (0, -0.002, 0.040), (15, 0, 0), material=STEEL_DARK, bevel=0.003, parent=P)
    # grip: angled, bone panels with brass medallion
    grip = L.empty("Grip", (0, 0.025, 0.02), (-18, 0, 0), parent=P)
    L.box("Grip_Core", (0.028, 0.040, 0.12), (0, 0, -0.06), material=STEEL_DARK, bevel=0.004, parent=grip)
    for s in (-1, 1):
        L.box(f"Grip_Panel{s}", (0.004, 0.034, 0.095), (s * 0.0155, 0.001, -0.058), material=BONE, bevel=0.002, parent=grip)
        L.cyl(f"Grip_Medal{s}", 0.008, 0.003, (s * 0.018, 0.001, -0.05), (0, 90, 0), material=BRASS, verts=12, parent=grip)
        L.cyl(f"Grip_Gem{s}", 0.004, 0.003, (s * 0.0195, 0.001, -0.05), (0, 90, 0), material=ICE_GLOW, verts=8, parent=grip)
    L.box("Mag_Base", (0.032, 0.046, 0.010), (0, -0.001, -0.122), material=BRASS, bevel=0.002, parent=grip)
    return {"muzzle": Vector((0, 0.25, 0.058)), "eject": Vector((0.03, 0.085, 0.075)), "flash": 0.07}


# ------------------------------------------------------------------ 2. Kesik Namlu (sawn-off double barrel)
def build_shotgun(root):
    P = root
    for s in (-1, 1):
        x = s * 0.0185
        L.tube(f"Barrel{s}", 0.0185, 0.0145, 0.30, (x, 0.23, 0.05), (90, 0, 0), material=STEEL, parent=P)
        L.cyl(f"Bore{s}", 0.0145, 0.004, (x, 0.379, 0.05), (90, 0, 0), material=RUBBER, verts=16, parent=P)
        L.cyl(f"Muzzle_Ring{s}", 0.0198, 0.012, (x, 0.372, 0.05), (90, 0, 0), material=STEEL_DARK, verts=20, parent=P)
    L.box("Rib", (0.010, 0.29, 0.008), (0, 0.23, 0.072), material=STEEL_DARK, parent=P)
    L.box("Rib_Under", (0.012, 0.29, 0.010), (0, 0.23, 0.028), material=STEEL_DARK, parent=P)
    L.cyl("Bead", 0.003, 0.004, (0, 0.37, 0.079), material=BRASS, verts=8, parent=P)
    # brass bands with violet runes
    for i, y in enumerate((0.16, 0.27, 0.355)):
        L.box(f"Band{i}", (0.082, 0.014, 0.046), (0, y, 0.05), material=BRASS, bevel=0.012, parent=P)
        L.box(f"Band_Rune{i}", (0.003, 0.008, 0.012), (-0.0415, y, 0.05), material=VIOLET, parent=P)
    # fore-end (wood, chequered)
    L.box("Forend", (0.042, 0.11, 0.026), (0, 0.13, 0.02), material=WOOD, bevel=0.008, parent=P)
    for i in range(5):
        L.box(f"Forend_Groove{i}", (0.044, 0.004, 0.018), (0, 0.09 + i * 0.02, 0.02), material=WOOD_DARK, parent=P)
    # receiver with engraved side plates
    L.box("Receiver", (0.050, 0.07, 0.055), (0, 0.045, 0.045), material=STEEL_DARK, bevel=0.006, parent=P)
    for s in (-1, 1):
        L.box(f"Plate{s}", (0.003, 0.055, 0.040), (s * 0.026, 0.045, 0.045), material=STEEL_LIGHT, bevel=0.002, parent=P)
        L.box(f"Plate_Skull{s}", (0.002, 0.016, 0.016), (s * 0.028, 0.045, 0.048), material=BONE, parent=P)
        L.box(f"Plate_Eyes{s}", (0.002, 0.010, 0.003), (s * 0.0292, 0.045, 0.051), material=EMBER, parent=P)
        L.box(f"Hammer{s}", (0.007, 0.016, 0.010), (s * 0.014, 0.012, 0.074), (-35, 0, 0), material=STEEL_LIGHT, bevel=0.002, parent=P)
        L.box(f"Hammer_Spur{s}", (0.008, 0.007, 0.003), (s * 0.014, 0.005, 0.081), (-35, 0, 0), material=STEEL, parent=P)
    L.box("Top_Lever", (0.012, 0.03, 0.006), (0.008, 0.01, 0.075), (0, 0, 20), material=STEEL_LIGHT, parent=P)
    L.box("Guard", (0.012, 0.05, 0.006), (0, 0.03, -0.012), material=BRASS, parent=P)
    L.box("Trigger", (0.006, 0.006, 0.022), (0, 0.04, 0.0), (15, 0, 0), material=STEEL_LIGHT, parent=P)
    # pistol grip stock, wrapped in leather
    grip = L.empty("Grip", (0, 0.005, 0.03), (-30, 0, 0), parent=P)
    L.box("Grip_Wood", (0.040, 0.055, 0.15), (0, 0, -0.07), material=WOOD, bevel=0.01, parent=grip)
    for i in range(4):
        L.box(f"Wrap{i}", (0.043, 0.058, 0.010), (0, 0, -0.035 - i * 0.025), (6, 0, 0), material=LEATHER, parent=grip)
    L.box("Grip_Cap", (0.042, 0.06, 0.012), (0, 0, -0.148), material=BRASS, bevel=0.003, parent=grip)
    return {"muzzle": Vector((0, 0.385, 0.05)), "eject": Vector((0.02, 0.0, 0.085)), "flash": 0.13, "double": 0.0185}


# ------------------------------------------------------------------ 3. Makineli (belt-fed light machine gun)
def build_machinegun(root):
    P = root
    L.box("Receiver", (0.052, 0.20, 0.060), (0, 0.06, 0.045), material=STEEL_DARK, bevel=0.005, parent=P)
    L.box("Cover", (0.048, 0.15, 0.016), (0, 0.04, 0.083), material=STEEL, bevel=0.003, parent=P)
    for i in range(6):
        L.box(f"Cover_Rib{i}", (0.050, 0.006, 0.004), (0, -0.02 + i * 0.024, 0.092), material=STEEL_DARK, parent=P)
    # perforated cooling shroud with glowing heat slots
    L.cyl("Shroud", 0.026, 0.22, (0, 0.27, 0.05), (90, 0, 0), material=BLUED, verts=18, parent=P)
    for i in range(7):
        y = 0.18 + i * 0.026
        for a in (-60, 0, 60, 180):
            ang = math.radians(a + 90)
            L.box(f"Slot{i}_{a}", (0.010, 0.012, 0.004), (math.cos(ang) * -0.026, y, 0.05 + math.sin(ang) * 0.026),
                  (0, 90 - a, 0), material=EMBER if a == 180 or i % 2 else STEEL_DARK, parent=P)
    for i, y in enumerate((0.165, 0.38)):
        L.cyl(f"Shroud_Ring{i}", 0.029, 0.014, (0, y, 0.05), (90, 0, 0), material=STEEL, verts=18, parent=P)
    L.cyl("Barrel", 0.011, 0.07, (0, 0.41, 0.05), (90, 0, 0), material=STEEL_DARK, parent=P)
    L.cyl("Flash_Hider", 0.016, 0.04, (0, 0.445, 0.05), (90, 0, 0), material=STEEL, verts=6, parent=P)
    L.cyl("Bore", 0.009, 0.004, (0, 0.466, 0.05), (90, 0, 0), material=RUBBER, verts=10, parent=P)
    # carry handle and sights
    for y in (0.0, 0.11):
        L.box(f"Handle_Post{y}", (0.010, 0.010, 0.022), (0.018, y, 0.098), material=STEEL, parent=P)
    L.box("Handle", (0.014, 0.13, 0.010), (0.018, 0.055, 0.112), material=LEATHER, bevel=0.003, parent=P)
    L.box("Front_Post", (0.006, 0.008, 0.028), (0, 0.39, 0.085), material=STEEL_DARK, parent=P)
    L.box("Front_Dot", (0.003, 0.002, 0.003), (0, 0.386, 0.097), material=EMBER, parent=P)
    # ammo box on the left with a brass belt feeding the receiver
    L.box("Ammo_Box", (0.06, 0.09, 0.075), (-0.06, 0.03, 0.005), material=L.mat("W_Olive", L.hex_rgb("#3c4130"), metal=0.4, rough=0.6),
          bevel=0.005, parent=P)
    L.box("Ammo_Lid", (0.062, 0.092, 0.008), (-0.06, 0.03, 0.045), material=STEEL, bevel=0.002, parent=P)
    L.box("Ammo_Stencil", (0.002, 0.05, 0.02), (-0.0905, 0.03, 0.005), material=BONE, parent=P)
    for i in range(9):
        t = i / 8.0
        x = -0.055 + t * 0.03
        z = 0.05 + math.sin(t * math.pi) * 0.03
        y = 0.03 + t * 0.02
        L.cyl(f"Belt_Round{i}", 0.0055, 0.028, (x, y, z), (0, 90, -10), material=BRASS, verts=8, parent=P)
        L.cyl(f"Belt_Tip{i}", 0.0055, 0.008, (x + 0.018, y, z), (0, 90, -10), material=COPPER, verts=8, radius2=0.002, parent=P)
        L.box(f"Belt_Link{i}", (0.010, 0.006, 0.014), (x - 0.006, y, z), material=STEEL_DARK, parent=P)
    # pistol grip, trigger, folded bipod
    grip = L.empty("Grip", (0, -0.01, 0.015), (-15, 0, 0), parent=P)
    L.box("Grip_Core", (0.032, 0.042, 0.11), (0, 0, -0.055), material=RUBBER, bevel=0.006, parent=grip)
    for i in range(4):
        L.box(f"Grip_Ridge{i}", (0.034, 0.004, 0.010), (0, 0.021, -0.03 - i * 0.02), material=STEEL_DARK, parent=grip)
    L.box("Guard", (0.010, 0.05, 0.005), (0, 0.025, -0.012), material=STEEL, parent=P)
    L.box("Trigger", (0.006, 0.006, 0.02), (0, 0.03, 0.0), (15, 0, 0), material=STEEL_LIGHT, parent=P)
    for s in (-1, 1):
        L.cyl(f"Bipod{s}", 0.004, 0.16, (s * 0.012, 0.25, 0.017), (90, 0, s * 4), material=STEEL, verts=8, parent=P)
    return {"muzzle": Vector((0, 0.47, 0.05)), "eject": Vector((0.04, 0.07, 0.07)), "flash": 0.10}


# ------------------------------------------------------------------ 4. Plazma Topu (plasma cannon)
def build_plasma(root):
    P = root
    L.lathe("Body", [(0.0, -0.02), (0.034, -0.02), (0.04, 0.02), (0.04, 0.11), (0.03, 0.15), (0.0, 0.15)],
            (0, 0.0, 0.05), (-90, 0, 22.5), material=STEEL_DARK, segs=8, parent=P, smooth=False)
    # glass chamber with the glowing plasma core inside
    L.cyl("Chamber_Glass", 0.03, 0.11, (0, 0.21, 0.05), (90, 0, 0), material=GLASS, verts=20, parent=P)
    L.cyl("Chamber_Core", 0.018, 0.11, (0, 0.21, 0.05), (90, 0, 0), material=FLASH_CYAN, verts=12, parent=P)
    for i in range(4):
        a = math.radians(45 + i * 90)
        L.box(f"Cage{i}", (0.006, 0.11, 0.006), (math.cos(a) * 0.036, 0.21, 0.05 + math.sin(a) * 0.036), material=BRASS, parent=P)
    for i, y in enumerate((0.155, 0.265)):
        L.cyl(f"Cap{i}", 0.044, 0.016, (0, y, 0.05), (90, 0, 0), material=BRASS, verts=20, parent=P)
    # emitter with copper coils and three prongs
    L.cyl("Emitter", 0.030, 0.08, (0, 0.31, 0.05), (90, 0, 0), material=STEEL, verts=16, parent=P)
    for i in range(5):
        L.tube(f"Coil{i}", 0.038, 0.031, 0.008, (0, 0.285 + i * 0.013, 0.05), (90, 0, 0), material=COPPER, verts=18, parent=P)
    for i in range(3):
        a = math.radians(90 + i * 120)
        L.box(f"Prong{i}", (0.008, 0.07, 0.008), (math.cos(a) * 0.03, 0.375, 0.05 + math.sin(a) * 0.03), material=STEEL_LIGHT,
              bevel=0.002, parent=P)
        L.sphere(f"Prong_Tip{i}", 0.007, (math.cos(a) * 0.03, 0.41, 0.05 + math.sin(a) * 0.03), material=ICE_GLOW, segs=8, parent=P)
    # energy cells and cables on the left
    for i, y in enumerate((0.02, 0.08)):
        L.cyl(f"Cell{i}", 0.017, 0.05, (-0.055, y, 0.03), (90, 0, 0), material=STEEL, verts=12, parent=P)
        L.cyl(f"Cell_Glow{i}", 0.0175, 0.012, (-0.055, y, 0.03), (90, 0, 0), material=ICE_GLOW, verts=12, parent=P)
    for i in range(3):
        L.cyl(f"Cable{i}", 0.005, 0.15, (-0.03 + i * 0.006, 0.16, 0.088 - i * 0.004), (90, 0, 0), material=RUBBER, verts=8, parent=P)
    L.box("Top_Fin", (0.008, 0.12, 0.03), (0, 0.06, 0.105), material=STEEL, bevel=0.002, parent=P)
    L.box("Top_Glow", (0.009, 0.08, 0.006), (0, 0.07, 0.115), material=ICE_GLOW, parent=P)
    grip = L.empty("Grip", (0, 0.03, 0.01), (-12, 0, 0), parent=P)
    L.box("Grip_Core", (0.034, 0.045, 0.11), (0, 0, -0.055), material=RUBBER, bevel=0.006, parent=grip)
    L.box("Grip_Light", (0.036, 0.006, 0.07), (0, 0.022, -0.05), material=ICE_GLOW, parent=grip)
    return {"muzzle": Vector((0, 0.42, 0.05)), "eject": None, "flash": 0.11}


# ------------------------------------------------------------------ 5. Kriyo Topu (cryo launcher)
def build_cryo(root):
    P = root
    L.box("Body", (0.07, 0.24, 0.07), (0, 0.09, 0.05), material=BLUED, bevel=0.012, parent=P)
    L.box("Body_Top", (0.05, 0.20, 0.02), (0, 0.09, 0.093), material=STEEL, bevel=0.005, parent=P)
    for i in range(5):
        L.box(f"Vent{i}", (0.072, 0.008, 0.010), (0, 0.0 + i * 0.04, 0.072), material=STEEL_DARK, parent=P)
        L.box(f"Vent_Band{i}", (0.074, 0.006, 0.004), (0, 0.02 + i * 0.04, 0.03), material=VIOLET, parent=P)
    # frost tanks on both sides
    for s in (-1, 1):
        L.cyl(f"Tank{s}", 0.024, 0.15, (s * 0.05, 0.09, 0.015), (90, 0, 0), material=STEEL_LIGHT, verts=16, parent=P)
        for k, y in enumerate((0.04, 0.14)):
            L.cyl(f"Tank_Band{s}{k}", 0.026, 0.01, (s * 0.05, y, 0.015), (90, 0, 0), material=BRASS, verts=16, parent=P)
        L.cyl(f"Tank_Window{s}", 0.025, 0.04, (s * 0.05, 0.09, 0.015), (90, 0, 0), material=ICE_GLOW, verts=16, parent=P)
        # side crystal pods
        L.sphere(f"Pod{s}", 0.022, (s * 0.06, 0.17, 0.085), (0.8, 1.5, 1.0), material=ICE, segs=8, parent=P, smooth=False)
        L.box(f"Pod_Clamp{s}", (0.02, 0.012, 0.03), (s * 0.05, 0.17, 0.08), material=STEEL_DARK, parent=P)
    # muzzle crown and the big ice spike
    L.cyl("Crown", 0.042, 0.05, (0, 0.235, 0.05), (90, 0, 0), material=STEEL_DARK, verts=8, parent=P)
    for i in range(8):
        a = math.radians(i * 45 + 22.5)
        L.cyl(f"Crown_Tooth{i}", 0.008, 0.03, (math.cos(a) * 0.038, 0.27, 0.05 + math.sin(a) * 0.038), (90, 0, 0), material=STEEL_LIGHT,
              verts=4, radius2=0.0, parent=P)
    L.cyl("Spike", 0.036, 0.22, (0, 0.37, 0.05), (-90, 0, 0), material=ICE, verts=6, radius2=0.0, parent=P, smooth=False)
    L.cyl("Spike_Core", 0.016, 0.16, (0, 0.34, 0.05), (-90, 0, 0), material=ICE_GLOW, verts=6, radius2=0.0, parent=P, smooth=False)
    rng = random.Random(4)
    for i in range(7):  # frost crystals growing on the body
        L.cyl(f"Frost{i}", 0.006, rng.uniform(0.015, 0.03), (rng.uniform(-0.03, 0.03), rng.uniform(0.0, 0.2), 0.1),
              (rng.uniform(-30, 30), rng.uniform(-30, 30), 0), material=ICE, verts=4, radius2=0.0, parent=P, smooth=False)
    grip = L.empty("Grip", (0, 0.0, 0.02), (-15, 0, 0), parent=P)
    L.box("Grip_Core", (0.036, 0.05, 0.12), (0, 0, -0.06), material=LEATHER, bevel=0.006, parent=grip)
    L.box("Grip_Cap", (0.04, 0.054, 0.012), (0, 0, -0.12), material=BRASS, parent=grip)
    return {"muzzle": Vector((0, 0.42, 0.05)), "eject": None, "flash": 0.12}


# ------------------------------------------------------------------ frames
WEAPONS = {
    # name: builder, hold position (camera space), hold rotation, scale, fire frames, flash palette, flash size scale
    # v0.10.1: the guns face forward (barrel toward the crosshair, slight inward yaw, a little pitch up), seen from
    # behind and above like a classic viewmodel - no more side-on, barrel-down poses
    "Pistol": (build_pistol, (0.05, 0.21, -0.09), (8, 0, 5), 1.0, 3, "fire"),
    "Shotgun": (build_shotgun, (0.055, 0.2, -0.095), (8, 0, 5), 1.0, 3, "fire"),
    "MachineGun": (build_machinegun, (0.06, 0.26, -0.105), (9, 0, 6), 1.0, 2, "fire"),
    "Plasma": (build_plasma, (0.065, 0.28, -0.125), (17, 0, 10), 1.0, 3, "cyan"),
    "Cryo": (build_cryo, (0.06, 0.26, -0.108), (9, 0, 5), 1.0, 3, "ice"),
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
    L.sun("Key", (-50, -30, -35), (0.75, 0.85, 1.0), 5.0)
    L.area("Rim", (0.5, 0.6, 0.2), (0, -70, 0), (1.0, 0.6, 0.3), 120.0, 0.6)
    L.area("Fill", (-0.3, -0.2, 0.3), (60, 0, -60), (0.6, 0.7, 1.0), 40.0, 1.0)
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.35, 0.42, 0.55, 1.0)  # cold sky for the metals to reflect
    bg.inputs[1].default_value = 0.45
    try:
        sc.eevee.taa_render_samples = 32
    except AttributeError:
        pass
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
            lamp = L.point_light(f"Flash_Light{i}", (0, 0, 0), light_col, 40.0 * flash, 0.05)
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
    main()
