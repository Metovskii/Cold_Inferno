"""
Cold Inferno - enemies, pickup Blueprints and the arena level. Run after cold_inferno_setup.py and after the
C++ code (CIEnemy, CIArenaDirector, CIEditorTools) has compiled:

  py "<project>/Scripts/Unreal/cold_inferno_arena.py"

Safe to run again: assets are updated and the arena's own actors are rebuilt.
  1. Imports SourceArt/ColdInferno/Art/Enemies (sprite sheets) and the new FX frames
  2. Cuts the sheets into Paper2D sprites + flipbooks  -> /Game/ColdInferno/Enemies/<Name>/
  3. Creates BP_Enemy_<Name> (child of CIEnemy) with the flipbooks and stats
  4. Creates BP_Pickup_<Type> (child of CIPickup) for every pickup, weapons included
  5. Builds /Game/ColdInferno/Maps/MAP_Arena ("Buzlu Cukur") from the ColdInferno materials and decor
  6. Removes the old music assets
"""
import math
import os
import unreal

ROOT = "/Game/ColdInferno"
ARENA_MAP = f"{ROOT}/Maps/MAP_Arena"
ENEMY_DIR = f"{ROOT}/Enemies"
PICKUP_DIR = f"{ROOT}/Pickups"
ORIGINAL_ENEMY = "/Game/Doomlike/Blueprints/BP_Enemy"

EAL = unreal.EditorAssetLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
ACT = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
ART = os.path.join(PROJECT, "SourceArt", "ColdInferno", "Art")


def log(msg):
    unreal.log(f"[ColdInferno] {msg}")


def warn(msg):
    unreal.log_warning(f"[ColdInferno] {msg}")


# ------------------------------------------------------------------ 1: textures
def import_sprites(folder, only_prefix=None):
    src = os.path.join(ART, folder)
    files = sorted(os.path.join(src, f) for f in os.listdir(src)
                   if f.lower().endswith(".png") and (not only_prefix or f.startswith(only_prefix)))
    tasks = []
    for path in files:
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", path)
        t.set_editor_property("destination_path", f"{ROOT}/Textures/{folder}")
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("save", False)
        tasks.append(t)
    TOOLS.import_asset_tasks(tasks)
    for path in files:
        tex = EAL.load_asset(f"{ROOT}/Textures/{folder}/{os.path.splitext(os.path.basename(path))[0]}")
        if not tex:
            continue
        tex.set_editor_property("filter", unreal.TextureFilter.TF_NEAREST)
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_PIXELS2D)
        tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        tex.set_editor_property("never_stream", True)
        EAL.save_loaded_asset(tex, False)
    return len(files)


def import_audio():
    src = os.path.join(PROJECT, "SourceArt", "ColdInferno", "Audio")
    files = sorted(os.path.join(src, f) for f in os.listdir(src) if f.lower().endswith(".wav"))
    tasks = []
    for path in files:
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", path)
        t.set_editor_property("destination_path", f"{ROOT}/Audio")
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("save", False)
        tasks.append(t)
    TOOLS.import_asset_tasks(tasks)
    for path in files:
        name = os.path.splitext(os.path.basename(path))[0]
        wave = EAL.load_asset(f"{ROOT}/Audio/{name}")
        if wave:
            wave.set_editor_property("looping", name.startswith("S_Hum_"))
            EAL.save_loaded_asset(wave, False)
    log(f"{len(files)} ses ice aktarildi")


# ------------------------------------------------------------------ 2-3: enemies
A = unreal.CIEnemyAttack
ENEMIES = {
    # name: sheet, cell size, {anim: (row, frames, fps, hold last)}, stats
    "Kultist": ("T_Kultist_Sheet", (32, 48),
                {"Walk": (0, 4, 6, 1), "Attack": (1, 3, 7, 1), "Pain": (2, 1, 4, 1), "Death": (3, 4, 8, 1)},
                dict(max_health=50.0, walk_speed=280.0, attack_type=A.PROJECTILE, attack_range=2200.0, keep_distance=700.0,
                     attack_damage=8.0, attack_cooldown=2.3, attack_windup=0.35, projectile_speed=950.0, projectile_count=1,
                     body_scale=3.6, collision_radius=34.0, collision_half_height=86.0, voice_pitch=1.15, pain_chance=0.7)),
    "Kosucu": ("T_Kosucu_Sheet", (32, 48),
               {"Walk": (0, 4, 10, 1), "Attack": (1, 3, 10, 1), "Pain": (2, 1, 4, 1), "Death": (3, 4, 8, 1)},
               dict(max_health=70.0, walk_speed=520.0, attack_type=A.MELEE, attack_range=150.0, attack_damage=9.0, knockback=250.0,
                    attack_cooldown=1.2, attack_windup=0.35, body_scale=3.4, collision_radius=36.0,
                    collision_half_height=80.0, voice_pitch=1.3, pain_chance=0.5)),
    "PasDevi": ("T_PasDevi_Sheet", (48, 64),
                {"Walk": (0, 4, 5, 1), "Attack": (1, 3, 6, 1), "Pain": (2, 1, 4, 1), "Death": (3, 4, 7, 1)},
                dict(max_health=320.0, walk_speed=230.0, attack_type=A.STOMP, attack_range=280.0, stomp_radius=380.0,
                     attack_damage=28.0, knockback=900.0, attack_cooldown=2.6, attack_windup=0.45, body_scale=4.6, collision_radius=70.0,
                     collision_half_height=146.0, voice_pitch=0.6, pain_chance=0.15)),
    "PasRahibi": ("T_PasRahibi_Sheet", (48, 64),
                  {"Walk": (0, 4, 6, 1), "Attack": (2, 2, 5, 1), "Pain": (3, 1, 4, 1), "Death": (4, 4, 8, 1)},
                  dict(max_health=180.0, walk_speed=300.0, attack_type=A.PROJECTILE, attack_range=2600.0, keep_distance=900.0,
                       attack_damage=11.0, attack_cooldown=2.5, attack_windup=0.35, projectile_speed=1100.0,
                       projectile_count=3, projectile_spread_degrees=10.0, body_scale=3.8, hover_height=40.0,
                       collision_radius=44.0, collision_half_height=110.0, voice_pitch=0.85, pain_chance=0.35)),
}


def make_blueprint(name, folder, parent):
    path = f"{folder}/{name}"
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", parent)
    return TOOLS.create_asset(name, folder, unreal.Blueprint, factory)


def set_defaults(bp, values):
    cdo = unreal.get_default_object(bp.generated_class())
    for key, value in values.items():
        cdo.set_editor_property(key, value)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    EAL.save_loaded_asset(bp, False)


def build_enemies():
    for name, (sheet_name, (w, h), anims, stats) in ENEMIES.items():
        sheet = EAL.load_asset(f"{ROOT}/Textures/Enemies/{sheet_name}")
        if not sheet:
            warn(f"{sheet_name} bulunamadi")
            continue
        folder = f"{ENEMY_DIR}/{name}"
        books = {}
        for anim, (row, frames, fps, hold) in anims.items():
            books[anim] = unreal.CIEditorTools.make_flipbook_from_sheet(sheet, folder, f"{name}_{anim}", w, h, row, frames, float(fps), hold)
        values = dict(stats)
        values.update(walk_flipbook=books["Walk"], attack_flipbook=books["Attack"],
                      pain_flipbook=books["Pain"], death_flipbook=books["Death"])
        set_defaults(make_blueprint(f"BP_Enemy_{name}", ENEMY_DIR, unreal.CIEnemy), values)
    EAL.save_directory(ENEMY_DIR, only_if_is_dirty=True, recursive=True)
    log(f"{len(ENEMIES)} dusman: flipbook + BP_Enemy_*")


# ------------------------------------------------------------------ 4: pickups
PICKUPS = {
    "Shotgun": "SHOTGUN", "MachineGun": "MACHINE_GUN", "Plasma": "PLASMA", "Pistol": "PISTOL",
    "Health": "HEALTH", "BigHealth": "BIG_HEALTH", "Armor": "ARMOR", "BigArmor": "BIG_ARMOR",
    "Bullets": "BULLETS", "Shells": "SHELLS", "Cells": "CELLS",
}


def build_pickups():
    out = {}
    for name, kind in PICKUPS.items():
        bp = make_blueprint(f"BP_Pickup_{name}", PICKUP_DIR, unreal.CIPickup)
        set_defaults(bp, {"type": getattr(unreal.CIPickupType, kind)})
        out[name] = bp.generated_class()
    log(f"{len(PICKUPS)} pickup BP'si")
    return out


# ------------------------------------------------------------------ 5: arena
CUBE = "/Engine/BasicShapes/Cube"


def mi(name):
    return EAL.load_asset(f"{ROOT}/Materials/{name}")


def place(actor, label, folder):
    actor.set_actor_label(label)
    actor.set_folder_path(f"Arena/{folder}")
    return actor


def box(label, folder, center, size, material, yaw=0.0, pitch=0.0):
    a = ACT.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*center), unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
    comp = a.static_mesh_component
    comp.set_static_mesh(EAL.load_asset(CUBE))
    comp.set_material(0, mi(material))
    a.set_actor_scale3d(unreal.Vector(size[0] / 100.0, size[1] / 100.0, size[2] / 100.0))
    return place(a, label, folder)


def ramp(label, start, end, width, material):
    """Walkable slab whose top surface runs from start (x, y, z) to end along the X axis."""
    dx, dz = end[0] - start[0], end[2] - start[2]
    length = math.hypot(dx, dz)
    pitch = math.degrees(math.atan2(dz, dx))
    thick = 40.0
    cz = (start[2] + end[2]) / 2 - thick / 2 * math.cos(math.radians(pitch))
    return box(label, "Geometri/Rampalar", ((start[0] + end[0]) / 2, start[1], cz), (length + 20, width, thick), material, pitch=pitch)


def light(label, loc, color, intensity, radius):
    a = ACT.spawn_actor_from_class(unreal.PointLight, unreal.Vector(*loc), unreal.Rotator())
    c = a.point_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property("intensity_units", unreal.LightUnits.UNITLESS)
    c.set_intensity(intensity)
    c.set_light_color(unreal.LinearColor(*color, 1.0))
    c.set_attenuation_radius(radius)
    c.set_cast_shadows(False)
    return place(a, label, "Isiklar")


def decor(prefix, count, size, light_intensity, loc):
    names = [f"{prefix}{i}" for i in range(count)] if count > 1 else [prefix]
    frames = [t for t in (EAL.load_asset(f"{ROOT}/Textures/Decor/{n}") for n in names) if t]
    if not frames:
        return
    d = ACT.spawn_actor_from_class(unreal.CISpriteActor, unreal.Vector(*loc), unreal.Rotator())
    d.set_editor_property("frames", frames)
    d.set_editor_property("world_size", float(size))
    d.set_editor_property("frame_time", 0.12)
    d.set_editor_property("light_intensity", float(light_intensity))
    place(d, f"Dekor_{prefix.strip('_')[2:]}", "Dekor")


def pickup(classes, name, loc):
    p = ACT.spawn_actor_from_class(classes[name], unreal.Vector(*loc), unreal.Rotator())
    place(p, f"Pickup_{name}", "Pickuplar")


WALL_H = 1100.0
HALF = 4000.0      # inner face of the outer walls (8000 x 8000 arena)
CUT = 7100.0       # corner cut line |x| + |y| = CUT
LEDGE_H = 350.0


def ramp_xy(label, start, end, width, material):
    """Walkable slab from start (x, y, z) to end, in any horizontal direction."""
    dx, dy, dz = end[0] - start[0], end[1] - start[1], end[2] - start[2]
    horiz = math.hypot(dx, dy)
    pitch = math.degrees(math.atan2(dz, horiz))
    yaw = math.degrees(math.atan2(dy, dx))
    thick = 40.0
    cz = (start[2] + end[2]) / 2 - thick / 2 * math.cos(math.radians(pitch))
    length = math.hypot(horiz, dz) + 20
    return box(label, "Geometri/Rampalar", ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2, cz),
               (length, width, thick), material, yaw=yaw, pitch=pitch)


def build_geometry():
    box("Zemin", "Geometri", (0, 0, -50), (2 * HALF + 800, 2 * HALF + 800, 100), "MI_Env_Floor_Tile")
    span = 2 * HALF + 400
    for label, c, s in [("Kuzey", (HALF + 100, 0, WALL_H / 2), (200, span, WALL_H)),
                        ("Guney", (-HALF - 100, 0, WALL_H / 2), (200, span, WALL_H)),
                        ("Dogu", (0, HALF + 100, WALL_H / 2), (span, 200, WALL_H)),
                        ("Bati", (0, -HALF - 100, WALL_H / 2), (span, 200, WALL_H))]:
        box(f"Duvar_{label}", "Geometri/Duvarlar", c, s, "MI_Env_Wall_Brick")
    inner = 2 * HALF - 400
    for label, c, s in [("Kuzey", (HALF - 10, 0), (20, inner)), ("Guney", (-HALF + 10, 0), (20, inner)),
                        ("Dogu", (0, HALF - 10), (inner, 20)), ("Bati", (0, -HALF + 10), (inner, 20))]:
        box(f"Supurgelik_{label}", "Geometri/Suslemeler", (c[0], c[1], 30), (s[0], s[1], 60), "MI_Env_Trim_Gold")
        box(f"UstBant_{label}", "Geometri/Suslemeler", (c[0], c[1], WALL_H - 60), (s[0], s[1], 40), "MI_Env_Trim_Gold")
    k = CUT / 2 + 100
    for label, sx, sy, yaw in [("KD", 1, 1, 135), ("KB", 1, -1, 45), ("GD", -1, 1, 45), ("GB", -1, -1, 135)]:
        box(f"Kose_{label}", "Geometri/Duvarlar", (k * sx, k * sy, WALL_H / 2), (1500, 300, WALL_H), "MI_Env_Wall_Rune", yaw=yaw)

    # centre ziggurat: five 40-unit steps
    for i, (size, mat) in enumerate([(2600, "MI_Env_Floor_Grate"), (2000, "MI_Env_Wall_Panel"), (1400, "MI_Env_Floor_Grate"),
                                     (900, "MI_Env_Wall_Panel"), (450, "MI_Env_Trim_Gold")]):
        box(f"Sunak_Basamak_{i + 1}", "Geometri/Sunak", (0, 0, 20 + 40 * i), (size, size, 40), mat)

    # inner ring of eight rune pillars
    for i in range(8):
        a = math.radians(45 * i + 22.5)
        x, y = 2300 * math.cos(a), 2300 * math.sin(a)
        box(f"Sutun_{i + 1}", "Geometri/Sutunlar", (x, y, WALL_H / 2), (340, 340, WALL_H), "MI_Env_Wall_Rune", yaw=45 * i + 22.5)
        box(f"SutunBaslik_{i + 1}", "Geometri/Sutunlar", (x, y, WALL_H - 20), (420, 420, 40), "MI_Env_Trim_Gold", yaw=45 * i + 22.5)
        box(f"SutunKaide_{i + 1}", "Geometri/Sutunlar", (x, y, 30), (420, 420, 60), "MI_Env_Trim_Gold", yaw=45 * i + 22.5)

    # low cover walls
    for label, c, s in [("GD", (-2700, 1500, 80), (100, 900, 160)), ("GB", (-2700, -1500, 80), (100, 900, 160)),
                        ("KD", (2700, 2600, 80), (700, 100, 160)), ("KB", (2700, -2600, 80), (700, 100, 160)),
                        ("D", (0, 2900, 80), (1200, 100, 160)), ("B", (0, -2900, 80), (1200, 100, 160)),
                        ("K", (3000, 0, 80), (100, 700, 160))]:
        box(f"Siper_{label}", "Geometri/Siperler", c, s, "MI_Env_Wall_Brick")

    # side ledges (east / west) with a ramp each
    for side, sy in (("Dogu", 1), ("Bati", -1)):
        y = (HALF - 400) * sy
        box(f"Balkon_{side}", "Geometri/Balkonlar", (200, y, LEDGE_H / 2), (4400, 800, LEDGE_H), "MI_Env_Wall_Panel")
        box(f"BalkonZemin_{side}", "Geometri/Balkonlar", (200, y, LEDGE_H + 5), (4400, 800, 10), "MI_Env_Floor_Grate")
        box(f"BalkonKenar_{side}", "Geometri/Balkonlar", (200, (HALF - 800) * sy, LEDGE_H), (4400, 20, 20), "MI_Env_Trim_Gold")
        ramp_xy(f"Rampa_{side}", (-3050, y, 0), (-2000, y, LEDGE_H + 10), 450, "MI_Env_Floor_Grate")

    # north balcony with two ramps
    box("Balkon_Kuzey", "Geometri/Balkonlar", (HALF - 400, 0, LEDGE_H / 2), (800, 3200, LEDGE_H), "MI_Env_Wall_Panel")
    box("BalkonZemin_Kuzey", "Geometri/Balkonlar", (HALF - 400, 0, LEDGE_H + 5), (800, 3200, 10), "MI_Env_Floor_Grate")
    box("BalkonKenar_Kuzey", "Geometri/Balkonlar", (HALF - 800, 0, LEDGE_H), (20, 3200, 20), "MI_Env_Trim_Gold")
    for sy in (-1, 1):
        ramp_xy(f"Rampa_Kuzey_{sy}", (2150, 1350 * sy, 0), (HALF - 800, 1350 * sy, LEDGE_H + 10), 400, "MI_Env_Floor_Grate")


def build_lighting():
    for i in range(8):
        a = math.radians(45 * i + 22.5)
        light(f"Sutun_Isigi_{i + 1}", (1950 * math.cos(a), 1950 * math.sin(a), 750), (0.25, 0.9, 1.0), 9000, 2600)
    light("Sunak_Isigi", (0, 0, 650), (0.3, 1.0, 0.85), 16000, 3200)
    for sy in (-1, 1):
        for x in (-1200, 1600):
            light(f"Balkon_Isigi_{x}_{sy}", (x, (HALF - 500) * sy, 800), (0.45, 0.4, 1.0), 6000, 2000)
    light("Kuzey_Balkon_Isigi", (HALF - 500, 0, 800), (0.45, 0.4, 1.0), 7000, 2200)
    light("Baslangic_Isigi", (-3400, 0, 450), (0.6, 0.85, 1.0), 5000, 1800)

    moon = ACT.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 2500), unreal.Rotator(roll=0.0, pitch=-55.0, yaw=30.0))
    mc = moon.light_component
    mc.set_mobility(unreal.ComponentMobility.MOVABLE)
    mc.set_intensity(1.5)
    mc.set_light_color(unreal.LinearColor(0.55, 0.75, 1.0, 1.0))
    place(moon, "Ay_Isigi", "Isiklar")

    fog = ACT.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, -100), unreal.Rotator())
    fc = fog.component
    fc.set_editor_property("fog_density", 0.03)
    fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.02, 0.12, 0.14, 1.0))
    place(fog, "Sis", "Isiklar")


LZ = LEDGE_H + 45  # pickup height on ledges


def build_gameplay(classes):
    start = ACT.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(-3500, 0, 100), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    place(start, "Oyuncu_Baslangic", "Oynanis")

    # fewer pickups: every one is worth fighting for
    for name, loc in [
        ("Shotgun", (-2900, 0, 40)), ("Shells", (-1700, -2500, 40)),
        ("MachineGun", (1600, HALF - 400, LZ)), ("Bullets", (-1200, HALF - 400, LZ)), ("Bullets", (1600, -2400, 40)),
        ("Plasma", (0, 0, 240)), ("Cells", (400, 2500, 40)),
        ("BigArmor", (HALF - 400, 0, LZ)), ("Armor", (1600, -(HALF - 400), LZ)),
        ("BigHealth", (-1200, -(HALF - 400), LZ)),
        ("Health", (3000, 2900, 40)), ("Health", (-3000, -2900, 40)), ("Health", (2600, -2900, 40)),
    ]:
        pickup(classes, name, loc)

    spawns = [(3300, 0, 100), (3200, 2200, 100), (3200, -2200, 100), (1800, 3000, 100), (1800, -3000, 100),
              (-1200, 2600, 100), (-1200, -2600, 100), (-2400, 3000, 100), (-2400, -3000, 100), (2400, 1100, 100),
              (2400, -1100, 100), (2000, HALF - 400, LEDGE_H + 120), (2000, -(HALF - 400), LEDGE_H + 120),
              (-1500, HALF - 400, LEDGE_H + 120), (-1500, -(HALF - 400), LEDGE_H + 120),
              (HALF - 400, 1000, LEDGE_H + 120), (HALF - 400, -1000, LEDGE_H + 120)]
    for i, loc in enumerate(spawns):
        tp = ACT.spawn_actor_from_class(unreal.TargetPoint, unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0))
        tp.set_editor_property("tags", [unreal.Name("CISpawn")])
        place(tp, f"Dogma_Noktasi_{i + 1}", "Oynanis/Dogma")

    E = ORIGINAL_ENEMY
    director = ACT.spawn_actor_from_class(unreal.CIArenaDirector, unreal.Vector(0, 0, 300), unreal.Rotator())
    director.set_editor_property("waves", [
        "Kultist:5, Kosucu:3",
        f"Kultist:5, Kosucu:4, {E}:5",
        "PasRahibi:2, Kultist:5, Kosucu:5",
        f"PasDevi:1, Kosucu:6, Kultist:5, {E}:4",
        "PasDevi:2, PasRahibi:2, Kosucu:6, Kultist:4",
        f"PasRahibi:3, Kultist:6, Kosucu:6, {E}:6",
        f"PasDevi:3, PasRahibi:3, Kosucu:8, Kultist:6, {E}:4",
    ])
    director.set_editor_property("first_wave_delay", 7.0)
    director.set_editor_property("spawn_interval", 0.4)
    place(director, "Arena_Yonetici", "Oynanis")

    nav = ACT.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(0, 0, 400), unreal.Rotator())
    nav.set_actor_scale3d(unreal.Vector(42.0, 42.0, 6.0))
    place(nav, "Nav_Sinirlari", "Oynanis")


def build_decor():
    for sx in (-1, 1):
        for sy in (-1, 1):
            decor("T_Brazier_", 3, 160, 4500, (1150 * sx, 1150 * sy, 40))
    for y in (-1700, 1700):
        decor("T_Crystal", 1, 130, 2500, (HALF - 120, y, 0))
    for y in (-2200, 2200):
        decor("T_Crystal", 1, 130, 2500, (-HALF + 120, y, 0))
    for sy in (-1, 1):
        for x in (-1200, 300, 1800):
            decor("T_Banner", 1, 220, 0, (x, (HALF - 30) * sy, LEDGE_H + 10))
        for x in (2200, -1800):
            decor("T_Candles_", 2, 60, 900, (x, (HALF - 750) * sy, LEDGE_H + 10))
    for y in (-900, 900):
        decor("T_Banner", 1, 220, 0, (HALF - 30, y, LEDGE_H + 10))
    for loc in [(-800, 1900, 0), (900, -1800, 0), (2900, 3100, 0), (-2900, -3100, 0), (3500, 300, 0), (-500, -3400, 0)]:
        decor("T_Skulls", 1, 70, 0, loc)
    for y in (-400, 400):
        decor("T_Candles_", 2, 60, 900, (-HALF + 120, y, 0))


def build_arena(classes):
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    current = world.get_path_name().split(".")[0] if world else ""
    if current == ARENA_MAP or EAL.does_asset_exist(ARENA_MAP):
        if current != ARENA_MAP:
            LES.load_level(ARENA_MAP)
        for a in ACT.get_all_level_actors():
            if str(a.get_folder_path()).startswith("Arena"):
                ACT.destroy_actor(a)
    elif not LES.new_level(ARENA_MAP):
        warn("MAP_Arena olusturulamadi")
        return
    build_geometry()
    build_lighting()
    build_decor()
    build_gameplay(classes)
    LES.save_current_level()
    log("MAP_Arena (Buzlu Cukur) kuruldu")


# ------------------------------------------------------------------ 6: music
def remove_music():
    for name in ("M_Menu_Loop", "M_Ambient_Loop", "M_Combat_Loop"):
        path = f"{ROOT}/Audio/{name}"
        if EAL.does_asset_exist(path):
            EAL.delete_asset(path)
    log("Muzik dosyalari silindi")


def main():
    with unreal.ScopedSlowTask(5, "Cold Inferno arena") as task:
        task.make_dialog(True)
        task.enter_progress_frame(1, "Dokular")
        import_sprites("Enemies")
        import_sprites("FX", "T_Enemy")
        import_audio()
        task.enter_progress_frame(1, "Dusmanlar")
        build_enemies()
        task.enter_progress_frame(1, "Pickuplar")
        classes = build_pickups()
        task.enter_progress_frame(1, "Arena")
        build_arena(classes)
        task.enter_progress_frame(1, "Temizlik")
        remove_music()
        EAL.save_directory(ROOT, only_if_is_dirty=True, recursive=True)
    log("Arena kurulumu tamamlandi")


main()
