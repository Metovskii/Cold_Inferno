"""Cold Inferno - Steam key art: the Winter King over his horde, built from the game's own enemy models.

    blender -b --factory-startup -P ci_keyart.py -- <out folder> [shot ...] [--draft]

Shots: hero (3840x1240), wide (2464x1412, with the fired shotgun), head (the same without it), tall (1496x1792), icon (1024x1024). Textless plates; the logo is added by
Tools/ColdInfernoUretici/v10/steam_assets.py.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ci_enemies as E
import ci_kit as K
import ci_weapons as W
L = E.L

ARGS = sys.argv[sys.argv.index("--") + 1:]
DRAFT = "--draft" in ARGS
ARGS = [a for a in ARGS if a != "--draft"]
OUT, ONLY = ARGS[0], ARGS[1:]

SHOTS = {
    # name: size, camera, target, lens, gun hold (camera space) or None
    "hero": ((3840, 1240), (0.0, -8.2, 1.0), (0.0, 0.0, 3.95), 26, None),
    "wide": ((2464, 1412), (0.0, -7.2, 0.7), (0.0, 0.0, 3.0), 30, (0.17, 0.42, -0.15)),
    "head": ((2464, 1412), (0.0, -7.2, 0.7), (0.0, 0.0, 3.0), 30, None),
    "tall": ((1496, 1792), (0.0, -8.4, 0.7), (0.0, 0.0, 2.75), 34, None),
    "icon": ((1024, 1024), (0.0, -4.6, 3.7), (0.0, 0.0, 4.72), 66, None),
}


def torch(x, y, z, power=260):
    L.point_light("Torch", (x, y, z), (1.0, 0.36, 0.08), power, 0.25)
    for k in range(3):
        L.cyl("Flame", 0.16 - k * 0.04, 0.55 + k * 0.2, (x, y, z + 0.1 * k), material=[W.FLASH_RED, W.FLASH_FIRE, W.FLASH_HOT][k],
              verts=5, radius2=0.0, smooth=False)


def scene():
    sc = L.fresh_scene("KeyArt")
    sc.render.film_transparent = False
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            break
        except TypeError:
            continue
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type != "CPU"
    sc.cycles.device = "GPU"
    sc.cycles.samples = 48 if DRAFT else 160
    sc.cycles.use_denoising = True
    sc.cycles.volume_bounces = 1
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - High Contrast"
    except TypeError:
        pass
    sc.view_settings.exposure = 0.0
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.02, 0.06, 0.14, 1)
    bg.inputs[1].default_value = 0.35

    # the King: 1.7 times life size, sword arm out to the side, the other hand gathering ice
    king, _ = E.build("KisKrali")
    king.pose({"shoulderR": (0, 118, 0), "elbowR": (0, 22, 0), "shoulderL": (-35, -48, 0), "elbowL": (-75, -20, 0),
               "head": (14, 0, 0), "chest": (6, 0, 0)}, root_rot=(0, 0, 0))
    king.root.scale = (1.7, 1.7, 1.7)
    hand = king.j["handL"]
    L.sphere("Orb", 0.1, (0, -0.05, -0.3), material=E.ICE_GLOW, segs=10, parent=hand, smooth=False)
    bpy.context.view_layer.update()
    at = hand.matrix_world @ Vector((0, -0.3, -0.5))
    L.point_light("OrbLight", at, (0.2, 0.7, 1.0), 60, 0.2)

    # the horde at his feet
    crowd = [("Boss", -2.7, 0.3, 1.15, {"shoulderR": (-120, 0, 0), "shoulderL": (-50, 0, 30)}),
             ("Rahibe", 2.75, 0.4, 1.15, {"shoulderL": (-90, 0, 30)}),
             ("Kolos", -5.4, 2.0, 1.45, {"shoulderL": (0, -60, 0), "shoulderR": (0, 60, 0)}),
             ("PasDevi", 5.4, 1.8, 1.45, {"shoulderL": (0, -50, 0), "shoulderR": (0, 50, 0)}),
             ("Kultist", -1.6, -1.3, 0.95, {"shoulderR": (-140, 0, 0)}),
             ("Kosucu", 1.55, -1.6, 0.95, {"shoulderR": (-110, 0, -20), "shoulderL": (-80, 0, 20), "spine": (18, 0, 0)}),
             ("Golge", -4.0, -0.6, 1.1, {"shoulderL": (-70, 0, 0), "shoulderR": (-70, 0, 0)}),
             ("PasRahibi", 4.0, -0.5, 1.1, {"shoulderL": (-120, 0, 0)}),
             ("Bombaci", -6.4, -0.4, 1.0, {}), ("Kultist", 6.6, -0.2, 1.0, {"shoulderL": (-130, 0, 0)})]
    for name, x, y, s, rot in crowd:
        p, _ = E.build(name)
        p.pose(rot, root=(x, y, 0), root_rot=(0, 0, -x * 5))
        p.root.scale = (s, s, s)

    # the ice hall: columns, a tall window with the cold light behind the King, shards in the floor
    stone = L.mat("KA_Stone", L.hex_rgb("#40506a"), rough=0.85, grain=0.4, grain_scale=6)
    trim = L.mat("KA_Trim", L.hex_rgb("#6c84a8"), rough=0.7, grain=0.3, grain_scale=8)
    floor = L.mat("KA_Floor", L.hex_rgb("#31506e"), rough=0.28, grain=0.4, grain_scale=3)
    glass = L.mat("KA_Glass", (0.4, 0.8, 1), emit=L.hex_rgb("#7fd8ff"), strength=2.2)
    L.box("Floor", (60, 60, 0.2), (0, 10, -0.1), material=floor)
    L.box("Wall", (60, 0.6, 26), (0, 13, 13), material=stone)
    column = K.column()
    column.data.materials[0], column.data.materials[1] = stone, trim
    spots = [(s * x, y) for s in (-1, 1) for x, y in ((4.6, 5.0), (6.6, 2.6), (9.5, 0.6), (8.5, 7.5), (12.5, 5.0))]
    for i, (x, y) in enumerate(spots):
        c = column if i == 0 else column.copy()
        if i:
            bpy.context.scene.collection.objects.link(c)
        c.location, c.scale = (x, y, 0), (1.35, 1.35, 1.9)
    for x, w, h in ((0, 3.0, 9.0), (-7.5, 1.9, 7), (7.5, 1.9, 7), (-14, 1.9, 7), (14, 1.9, 7)):
        pts = [(-w / 2, 0), (w / 2, 0), (w / 2, h * 0.7), (w * 0.3, h * 0.88), (0, h), (-w * 0.3, h * 0.88), (-w / 2, h * 0.7)]
        L.prism("Glass", pts, 0.1, (x, 12.6, 2.2), material=glass)
        for k in range(-1, 2):
            L.box("Mullion", (0.13, 0.2, h), (x + k * w / 4 * 1.0, 12.5, 2.2 + h / 2), material=stone)
        for k in range(1, 5):
            L.box("Transom", (w, 0.2, 0.12), (x, 12.5, 2.2 + h * k / 5), material=stone)
    rng = random.Random(7)
    for i in range(46):
        s = rng.choice((-1, 1))
        x, y = s * rng.uniform(2.2, 10), rng.uniform(-3.6, 6)
        h = rng.uniform(0.5, 1.9) * (1.5 if abs(x) > 5 else 0.8)
        L.cyl(f"Shard{i}", 0.09 + h * 0.07, h, (x, y, h / 2 - 0.05), (rng.uniform(-25, 25), s * rng.uniform(5, 35), 0), material=E.ICE,
              verts=5, radius2=0.0, smooth=False)
    # broken ice hanging in the air around the crown
    for i in range(70):
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(1.6, 6.5)
        L.cyl(f"Fly{i}", rng.uniform(0.02, 0.09), rng.uniform(0.1, 0.45), (math.cos(a) * r, rng.uniform(-3, 4), 4.2 + math.sin(a) * r * 0.6),
              tuple(rng.uniform(0, 360) for _ in range(3)), material=E.ICE_GLOW if i % 4 == 0 else E.ICE, verts=4, radius2=0.0, smooth=False)
    ember = L.mat("KA_Ember", (1, 0.4, 0.1), emit=(1, 0.28, 0.04), strength=14)
    for i in range(110):
        L.sphere(f"Ember{i}", rng.uniform(0.008, 0.026), (rng.uniform(-8, 8), rng.uniform(-5.5, 3), rng.uniform(0.2, 5.5)), material=ember,
                 segs=6)

    # light: cold beam from behind, warm fires from below, a soft cold key on the face
    L.point_light("Halo", (0, 2.2, 5.6), (0.3, 0.7, 1.0), 260, 0.5)
    back = L.area("Beam", (0, 11.5, 11), (0, 0, 0), (0.2, 0.55, 1.0), 2600, 5)
    L.look_at(back, (0, 0, 2.5))
    key = L.area("Key", (-3.5, -7, 7.5), (0, 0, 0), (0.3, 0.6, 1.0), 170, 2.5)
    L.look_at(key, (0, 0, 4))
    for s in (-1, 1):
        fire = L.area("FireRim", (s * 5.5, -2.5, 0.6), (0, 0, 0), (1.0, 0.25, 0.04), 700, 1.4)
        L.look_at(fire, (0, 0, 3.2))
        torch(s * 3.5, 3.4, 1.4)
        torch(s * 7.8, -0.9, 1.0)

    fog = L.box("Fog", (60, 34, 24), (0, 4, 11.9))
    m = bpy.data.materials.new("Fog")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    vol = nt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Density"].default_value = 0.006
    vol.inputs["Anisotropy"].default_value = 0.45
    nt.links.new(vol.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Volume"])
    fog.data.materials.append(m)
    return sc


def gun(cam, hold):
    """The player's sawed-off, fired: the one warm thing in the hall."""
    root = L.empty("Gun", hold, (0, 0, 0), parent=cam)
    # camera space looks along -Z with Y up; the weapon points along +Y with Z up
    root.rotation_euler = (math.radians(-90 + 9), 0, math.radians(0))
    root.location = (hold[0], hold[2], -hold[1])
    kick = L.empty("GunKick", (0, 0, 0), (0, 0, 8), parent=root)
    info = W.build_shotgun(kick)
    for s in (-1, 1):
        W.muzzle_flash(f"KF{s}", kick, info["muzzle"] + Vector((s * info["double"], 0.01, 0)), 0.1, W.FLASH_HOT, W.FLASH_FIRE, W.FLASH_RED, seed=5 + s)
    for m, c, e in ((W.FLASH_RED, (1.0, 0.06, 0.0), 1.3), (W.FLASH_FIRE, (1.0, 0.24, 0.0), 1.9), (W.FLASH_HOT, (1.0, 0.7, 0.2), 4.0)):
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")   # deeper orange than the HUD sprites: AgX washes them out
        b.inputs["Emission Color"].default_value = (*c, 1.0)
        b.inputs["Emission Strength"].default_value = e
        b.inputs["Base Color"].default_value = (*c, 1.0)
    lamp = L.point_light("KFL", (0, 0, 0), (1.0, 0.5, 0.15), 1.5, 0.05)
    lamp.parent = kick
    lamp.location = info["muzzle"] + Vector((0, 0.05, 0.05))


sc = scene()
for name, (size, loc, target, lens, hold) in SHOTS.items():
    if ONLY and name not in ONLY:
        continue
    cam = L.camera("Cam_" + name, loc, (0, 0, 0), lens=lens)
    cam.data.sensor_fit = "HORIZONTAL" if name != "tall" else "VERTICAL"
    L.look_at(cam, target)
    if hold:
        gun(cam, hold)
    sc.render.resolution_percentage = 35 if DRAFT else 100
    L.render(os.path.join(OUT, name + ".png"), *size)
    if hold:
        W.remove_tree(next(c for c in cam.children))
