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
            wave.set_editor_property("looping", name.startswith("S_Hum_") or name == "S_Portal_Loop")
            EAL.save_loaded_asset(wave, False)
    log(f"{len(files)} ses ice aktarildi")


# ------------------------------------------------------------------ 2-3: enemies
A = unreal.CIEnemyAttack
ENEMIES = {
    # name: sheet, cell size, {anim: (row, frames, fps, hold last)}, stats
    # Hitboxes are fitted to the walk sprite (bAutoHitbox); hitbox_width_share trims the empty sides of the cell.
    "Kultist": ("T_Kultist_Sheet", (32, 48),
                {"Walk": (0, 4, 6, 1), "Attack": (1, 3, 7, 1), "Pain": (2, 1, 4, 1), "Death": (3, 4, 8, 1)},
                dict(max_health=60.0, walk_speed=290.0, attack_type=A.PROJECTILE, attack_range=2400.0, keep_distance=700.0,
                     attack_damage=8.0, attack_cooldown=2.2, attack_windup=0.35, projectile_speed=1000.0, projectile_count=1,
                     body_scale=3.6, hitbox_width_share=0.7, voice_pitch=1.15, pain_chance=0.7, drop_chance=0.12)),
    "Kosucu": ("T_Kosucu_Sheet", (32, 48),
               {"Walk": (0, 4, 10, 1), "Attack": (1, 3, 10, 1), "Pain": (2, 1, 4, 1), "Death": (3, 4, 8, 1)},
               dict(max_health=90.0, walk_speed=540.0, attack_type=A.MELEE, attack_range=150.0, attack_damage=10.0, knockback=250.0,
                    attack_cooldown=1.1, attack_windup=0.3, body_scale=3.4, hitbox_width_share=0.65,
                    voice_pitch=1.3, pain_chance=0.5, drop_chance=0.1)),
    "PasDevi": ("T_PasDevi_Sheet", (48, 64),
                {"Walk": (0, 4, 5, 1), "Attack": (1, 3, 6, 1), "Pain": (2, 1, 4, 1), "Death": (3, 4, 7, 1)},
                dict(max_health=600.0, walk_speed=240.0, attack_type=A.STOMP, attack_range=300.0, stomp_radius=420.0,
                     attack_damage=30.0, knockback=900.0, attack_cooldown=2.4, attack_windup=0.45, body_scale=4.6,
                     voice_pitch=0.6, pain_chance=0.12, drop_chance=0.5, drop_rolls=1,
                     auto_hitbox=False, collision_radius=60.0, collision_half_height=140.0,
                     use_shot_box=True, shot_box_width=190.0, shot_box_bottom=5.0, shot_box_top=294.0)),
    "PasRahibi": ("T_PasRahibi_Sheet", (48, 64),
                  {"Walk": (0, 4, 6, 1), "Attack": (2, 2, 5, 1), "Pain": (3, 1, 4, 1), "Death": (4, 4, 8, 1)},
                  dict(max_health=280.0, walk_speed=310.0, attack_type=A.PROJECTILE, attack_range=2800.0, keep_distance=900.0,
                       attack_damage=10.0, attack_cooldown=2.3, attack_windup=0.35, projectile_speed=1150.0,
                       projectile_count=3, projectile_spread_degrees=10.0, body_scale=3.8, hover_height=40.0,
                       voice_pitch=0.85, pain_chance=0.3, drop_chance=0.3, drop_rolls=1,
                       auto_hitbox=False, collision_radius=45.0, collision_half_height=125.0,
                       use_shot_box=True, shot_box_width=125.0, shot_box_bottom=45.0, shot_box_top=265.0)),
}
P = unreal.CIPickupType
BOSS = ("T_Boss_Sheet", (64, 96),
        {"Walk": (0, 4, 6, 1), "Attack": (1, 3, 7, 1), "Ring": (2, 3, 7, 1), "Slam": (3, 3, 6, 1),
         "Summon": (4, 2, 4, 1), "Pain": (5, 1, 4, 1), "Death": (6, 5, 6, 2)},
        dict(max_health=3200.0, max_minions=8, body_scale=5.0, hover_height=70.0, auto_hitbox=False, collision_radius=75.0, collision_half_height=250.0,
             use_shot_box=True, shot_box_width=220.0, shot_box_bottom=80.0, shot_box_top=545.0,
             guaranteed_drops=[P.BIG_HEALTH, P.BIG_ARMOR, P.CELLS, P.SHELLS]))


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
    sheet_name, (w, h), anims, stats = BOSS
    sheet = EAL.load_asset(f"{ROOT}/Textures/Enemies/{sheet_name}")
    if sheet:
        folder = f"{ENEMY_DIR}/Boss"
        books = {a: unreal.CIEditorTools.make_flipbook_from_sheet(sheet, folder, f"Boss_{a}", w, h, r, n, float(f), hold)
                 for a, (r, n, f, hold) in anims.items()}
        values = dict(stats)
        values.update(walk_flipbook=books["Walk"], attack_flipbook=books["Attack"], ring_flipbook=books["Ring"],
                      slam_flipbook=books["Slam"], summon_flipbook=books["Summon"], pain_flipbook=books["Pain"],
                      death_flipbook=books["Death"])
        set_defaults(make_blueprint("BP_Enemy_Boss", ENEMY_DIR, unreal.CIBoss), values)
    else:
        warn("T_Boss_Sheet bulunamadi")
    EAL.save_directory(ENEMY_DIR, only_if_is_dirty=True, recursive=True)
    log(f"{len(ENEMIES)} dusman + boss: flipbook + BP_Enemy_*")


# ------------------------------------------------------------------ 4: pickups
PICKUPS = {
    "Shotgun": "SHOTGUN", "MachineGun": "MACHINE_GUN", "Plasma": "PLASMA", "Pistol": "PISTOL",
    "Health": "HEALTH", "BigHealth": "BIG_HEALTH", "Armor": "ARMOR", "BigArmor": "BIG_ARMOR",
    "Bullets": "BULLETS", "Shells": "SHELLS", "Cells": "CELLS", "Belt": "BELT",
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


def decor(prefix, count, size, light_intensity, loc, stand=True, folder="Dekor"):
    names = [f"{prefix}{i}" for i in range(count)] if count > 1 else [prefix]
    frames = [t for t in (EAL.load_asset(f"{ROOT}/Textures/Decor/{n}") for n in names) if t]
    if not frames:
        return
    d = ACT.spawn_actor_from_class(unreal.CISpriteActor, unreal.Vector(*loc), unreal.Rotator())
    d.set_editor_property("frames", frames)
    d.set_editor_property("world_size", float(size))
    d.set_editor_property("frame_time", 0.12)
    d.set_editor_property("light_intensity", float(light_intensity))
    d.set_editor_property("stand_on_ground", stand)
    place(d, f"Dekor_{prefix.strip('_')[2:]}", folder)
    return d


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
        ("MachineGun", (1600, HALF - 400, LZ)), ("Belt", (-1200, HALF - 400, LZ)), ("Bullets", (1600, -2400, 40)),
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
        "PasRahibi:2, Kultist:5, Kosucu:4",
        "PasDevi:1, PasRahibi:1, Kosucu:5, Kultist:4",
        "PasDevi:2, PasRahibi:2, Kosucu:5, Kultist:4",
    ])
    director.set_editor_property("finish_message", "ARENA TEM\u0130ZLEND\u0130! Sunaktaki portala gir.")
    director.set_editor_property("first_wave_delay", 7.0)
    director.set_editor_property("spawn_interval", 0.4)
    place(director, "Arena_Yonetici", "Oynanis")

    nav = ACT.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(0, 0, 400), unreal.Rotator())
    nav.set_actor_scale3d(unreal.Vector(42.0, 42.0, 6.0))
    place(nav, "Nav_Sinirlari", "Oynanis")
    return director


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


# ------------------------------------------------------------------ 5b: castle entrance hall (second arena)
OX = 20000.0          # the hall sits far from the first arena; portals move the player between them
HL, HW, HH = 5500.0, 1900.0, 1900.0   # half length (x), half width (y), ceiling height
SX, SY = HL / 4500.0, HW / 1500.0      # the hall was designed at 9000 x 3000; positions scale with it
GAL_H = 450.0         # side gallery height
DOOR_X0, DOOR_X1, DOOR_H = 3300.0, 4100.0, 500.0   # secret room opening in the west wall


def C(x, y, z):
    return (OX + x, y, z)


def castle_box(label, folder, c, size, material, yaw=0.0, pitch=0.0):
    a = box(label, folder, C(*c), size, material, yaw, pitch)
    a.set_folder_path(f"Arena2/{folder}")
    return a


def castle_geometry():
    B = castle_box
    B("Zemin", "Geometri", (0, -400, -50), (2 * HL + 400, 2 * HW + 2200, 100), "MI_Env_Floor_Tile")
    B("Tavan", "Geometri", (0, 0, HH + 50), (2 * HL + 400, 2 * HW + 400, 100), "MI_Env_Ceiling")
    B("Yolluk", "Geometri", (0, 0, 2), (2 * HL - 800, 700, 4), "MI_Env_Floor_Grate")
    # end walls: entrance (south) with the great door, throne wall (north)
    B("Duvar_Giris", "Geometri/Duvarlar", (-HL - 100, 0, HH / 2), (200, 2 * HW + 400, HH), "MI_Env_Wall_Brick")
    B("Buyuk_Kapi", "Geometri/Duvarlar", (-HL + 10, 0, 550), (20, 1000, 1100), "MI_Env_Door_Red")
    B("Buyuk_Kapi_Cerceve", "Geometri/Suslemeler", (-HL + 15, 0, 1130), (30, 1200, 60), "MI_Env_Trim_Gold")
    B("Duvar_Taht", "Geometri/Duvarlar", (HL + 100, 0, HH / 2), (200, 2 * HW + 400, HH), "MI_Env_Wall_Rune")
    # long walls; the west one has the hidden opening of the secret room
    B("Duvar_Dogu", "Geometri/Duvarlar", (0, HW + 100, HH / 2), (2 * HL + 400, 200, HH), "MI_Env_Wall_Brick")
    west_a = (-HL - 200, DOOR_X0)
    west_b = (DOOR_X1, HL + 200)
    B("Duvar_Bati_A", "Geometri/Duvarlar", ((west_a[0] + west_a[1]) / 2, -HW - 100, HH / 2), (west_a[1] - west_a[0], 200, HH), "MI_Env_Wall_Brick")
    B("Duvar_Bati_B", "Geometri/Duvarlar", ((west_b[0] + west_b[1]) / 2, -HW - 100, HH / 2), (west_b[1] - west_b[0], 200, HH), "MI_Env_Wall_Brick")
    B("Duvar_Bati_Lento", "Geometri/Duvarlar", ((DOOR_X0 + DOOR_X1) / 2, -HW - 100, (DOOR_H + HH) / 2),
      (DOOR_X1 - DOOR_X0, 200, HH - DOOR_H), "MI_Env_Wall_Brick")
    B("Supurgelik_Dogu", "Geometri/Suslemeler", (0, HW - 10, 30), (2 * HL, 20, 60), "MI_Env_Trim_Gold")
    # the west baseboard stops at the secret door: a 60-unit strip across the threshold is too high to step over
    for label, x0, x1 in (("A", -HL, DOOR_X0), ("B", DOOR_X1, HL)):
        B(f"Supurgelik_Bati_{label}", "Geometri/Suslemeler", ((x0 + x1) / 2, -HW + 10, 30), (x1 - x0, 20, 60), "MI_Env_Trim_Gold")
    for side, sy in (("Dogu", 1), ("Bati", -1)):
        B(f"UstBant_{side}", "Geometri/Suslemeler", (0, (HW - 10) * sy, HH - 80), (2 * HL, 20, 40), "MI_Env_Trim_Gold")

    # secret room behind the west wall
    rx = (DOOR_X0 + DOOR_X1) / 2
    B("Gizli_Arka", "Geometri/GizliOda", (rx, -HW - 1100, 300), (1000, 200, 600), "MI_Env_Wall_Rune")
    B("Gizli_Yan_1", "Geometri/GizliOda", (DOOR_X0 - 100, -HW - 600, 300), (200, 1000, 600), "MI_Env_Wall_Panel")
    B("Gizli_Yan_2", "Geometri/GizliOda", (DOOR_X1 + 100, -HW - 600, 300), (200, 1000, 600), "MI_Env_Wall_Panel")
    B("Gizli_Tavan", "Geometri/GizliOda", (rx, -HW - 600, DOOR_H + 50), (1000, 1000, 100), "MI_Env_Ceiling")

    # nave columns
    for x in (-3900, -2600, -1300, 0, 1300, 2600, 3900):
        for sy in (-1, 1):
            B(f"Sutun_{x}_{sy}", "Geometri/Sutunlar", (x, 1150 * sy, HH / 2), (320, 320, HH), "MI_Env_Wall_Rune")
            B(f"SutunKaide_{x}_{sy}", "Geometri/Sutunlar", (x, 1150 * sy, 40), (400, 400, 80), "MI_Env_Trim_Gold")
            B(f"SutunBaslik_{x}_{sy}", "Geometri/Sutunlar", (x, 1150 * sy, HH - 60), (400, 400, 60), "MI_Env_Trim_Gold")

    # side galleries with stairs at the entrance end
    gx0, gx1 = -4500.0, 3000.0
    for side, sy in (("Dogu", 1), ("Bati", -1)):
        y = (HW - 250) * sy
        B(f"Galeri_{side}", "Geometri/Galeriler", ((gx0 + gx1) / 2, y, GAL_H / 2), (gx1 - gx0, 500, GAL_H), "MI_Env_Wall_Panel")
        B(f"GaleriZemin_{side}", "Geometri/Galeriler", ((gx0 + gx1) / 2, y, GAL_H + 5), (gx1 - gx0, 500, 10), "MI_Env_Floor_Grate")
        B(f"GaleriKenar_{side}", "Geometri/Galeriler", ((gx0 + gx1) / 2, (HW - 450) * sy, GAL_H + 40), (gx1 - gx0, 20, 80), "MI_Env_Trim_Gold")
        a = ramp_xy(f"Merdiven_{side}", C(gx0 - 750, y, 0), C(gx0, y, GAL_H + 10), 380, "MI_Env_Floor_Grate")
        a.set_folder_path("Arena2/Geometri/Galeriler")

    # throne dais at the north end
    for i, (x, sx, sy) in enumerate([(HL - 700, 1400, 3200), (HL - 450, 900, 2600), (HL - 200, 400, 1900)]):
        B(f"Kursu_{i + 1}", "Geometri/Kursu", (x, 0, 20 + 40 * i), (sx, sy, 40), ["MI_Env_Floor_Grate", "MI_Env_Wall_Panel", "MI_Env_Trim_Gold"][i])
    B("Taht_Panosu", "Geometri/Kursu", (HL - 20, 0, 850), (40, 1600, 1300), "MI_Env_Wall_Panel")
    B("Taht_Cerceve", "Geometri/Kursu", (HL - 30, 0, 1530), (40, 1700, 60), "MI_Env_Trim_Gold")


def castle_lights():
    for i, x in enumerate((-4500, -2700, -900, 900, 2700, 4500)):
        light(f"Avize_Isigi_{i + 1}", C(x, 0, 1500), (0.55, 0.9, 1.0), 14000, 3000).set_folder_path("Arena2/Isiklar")
        decor("T_Crystal", 1, 150, 0, C(x, 0, 1600), stand=False, folder="Arena2/Dekor")
    for sy in (-1, 1):
        for x in (-3000, 0, 2500):
            light(f"Galeri_Isigi_{x}_{sy}", C(x, (HW - 300) * sy, 1000), (0.45, 0.4, 1.0), 5000, 1600).set_folder_path("Arena2/Isiklar")
    light("Taht_Isigi", C(HL - 450, 0, 800), (0.6, 0.3, 1.0), 14000, 2400).set_folder_path("Arena2/Isiklar")
    light("Gizli_Oda_Isigi", C((DOOR_X0 + DOOR_X1) / 2, -HW - 600, 380), (1.0, 0.75, 0.35), 7000, 900).set_folder_path("Arena2/Isiklar")
    light("Giris_Isigi", C(-HL + 500, 0, 800), (0.6, 0.85, 1.0), 6000, 1800).set_folder_path("Arena2/Isiklar")


def castle_decor():
    for x in (-3250, -1950, -650, 650, 1950, 3250):
        for sy in (-1, 1):
            decor("T_Brazier_", 3, 150, 4000, C(x, 620 * sy, 0), folder="Arena2/Dekor")
    for sy in (-1, 1):
        for x in (-3250, -1950, -650, 650, 1950):
            decor("T_Banner", 1, 280, 0, C(x, (HW - 30) * sy, GAL_H + 120), folder="Arena2/Dekor")
    for y in (-500, 500):
        decor("T_Banner", 1, 320, 0, C(HL - 60, y, 180), folder="Arena2/Dekor")
    for y in (-900, 900):
        decor("T_Crystal", 1, 160, 3000, C(HL - 200, y * 1.2, 120), folder="Arena2/Dekor")
    # a hint: bones piled against the hidden door
    decor("T_Skulls", 1, 80, 0, C((DOOR_X0 + DOOR_X1) / 2, -HW + 120, 0), folder="Arena2/Dekor")
    decor("T_Candles_", 2, 60, 900, C(DOOR_X0 + 100, -HW + 120, 0), folder="Arena2/Dekor")
    # inside the secret room
    rx = (DOOR_X0 + DOOR_X1) / 2
    for x in (DOOR_X0 + 120, DOOR_X1 - 120):
        decor("T_Candles_", 2, 60, 900, C(x, -HW - 1000, 0), folder="Arena2/Dekor")
    decor("T_Skulls", 1, 80, 0, C(rx, -HW - 1000, 0), folder="Arena2/Dekor")


def castle_gameplay(classes, director1):
    def pk(name, loc):
        p = ACT.spawn_actor_from_class(classes[name], unreal.Vector(*C(*loc)), unreal.Rotator())
        place(p, f"Pickup_{name}", "Pickuplar").set_folder_path("Arena2/Pickuplar")

    for name, loc in [("Shells", (-4700, 700, 40)), ("Bullets", (-4700, -700, 40)), ("Belt", (-4700, 0, 40)), ("Health", (0, HW - 250, GAL_H + 45)),
                      ("Armor", (0, -(HW - 250), GAL_H + 45)), ("Cells", (-2200, HW - 250, GAL_H + 45)), ("Health", (3200, 0, 40))]:
        pk(name, loc)
    rx = (DOOR_X0 + DOOR_X1) / 2
    for name, loc in [("BigHealth", (rx - 220, -HW - 500, 40)), ("BigArmor", (rx + 220, -HW - 500, 40)),
                      ("Cells", (rx - 220, -HW - 850, 40)), ("Shells", (rx + 220, -HW - 850, 40))]:
        pk(name, loc)

    # secret door (looks like the wall) and the rune stone that opens it, up on the east gallery
    door = ACT.spawn_actor_from_class(unreal.CIDoor, unreal.Vector(*C(rx, -HW - 100, DOOR_H / 2)), unreal.Rotator())
    door.set_actor_scale3d(unreal.Vector((DOOR_X1 - DOOR_X0) / 100.0, 2.0, DOOR_H / 100.0))
    door.get_editor_property("mesh").set_material(0, mi("MI_Env_Wall_Brick"))
    door.set_editor_property("open_offset", unreal.Vector(0, 0, -(DOOR_H + 20)))
    place(door, "Gizli_Kapi", "Oynanis").set_folder_path("Arena2/Oynanis")
    rune = ACT.spawn_actor_from_class(unreal.CISwitch, unreal.Vector(*C(2800.0, HW - 250, GAL_H + 60)), unreal.Rotator())
    rune.set_editor_property("doors", [door])
    place(rune, "Run_Tasi", "Oynanis").set_folder_path("Arena2/Oynanis")

    arrive = ACT.spawn_actor_from_class(unreal.TargetPoint, unreal.Vector(*C(-HL + 600, 0, 120)), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    place(arrive, "Varis_Noktasi", "Oynanis").set_folder_path("Arena2/Oynanis")
    boss_point = ACT.spawn_actor_from_class(unreal.TargetPoint, unreal.Vector(*C(HL - 400, 0, 450)), unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0))
    place(boss_point, "Boss_Dogma", "Oynanis").set_folder_path("Arena2/Oynanis")

    spawns = [(-3400, HW - 250, GAL_H + 120), (-3400, -(HW - 250), GAL_H + 120), (0, HW - 250, GAL_H + 120),
              (0, -(HW - 250), GAL_H + 120), (2300, HW - 250, GAL_H + 120), (2300, -(HW - 250), GAL_H + 120),
              (3200, 0, 150), (-600, 0, 150), (1300, 650, 150), (1300, -650, 150), (4100, 1400, 150), (4100, -1400, 150),
              (-2000, 650, 150), (-2000, -650, 150)]
    for i, loc in enumerate(spawns):
        tp = ACT.spawn_actor_from_class(unreal.TargetPoint, unreal.Vector(*C(*loc)), unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0))
        tp.set_editor_property("tags", [unreal.Name("CISpawn2")])
        place(tp, f"Dogma2_{i + 1}", "Oynanis").set_folder_path("Arena2/Oynanis/Dogma")

    final_portal = ACT.spawn_actor_from_class(unreal.CIPortal, unreal.Vector(*C(HL - 450, 0, 160)), unreal.Rotator())
    final_portal.set_editor_property("victory_portal", True)
    final_portal.set_editor_property("open_message", unreal.Text("Kale fethedildi! Portaldan ayrıl."))
    place(final_portal, "Portal_Cikis", "Oynanis").set_folder_path("Arena2/Oynanis")

    E = ORIGINAL_ENEMY
    director2 = ACT.spawn_actor_from_class(unreal.CIArenaDirector, unreal.Vector(*C(0, 0, 300)), unreal.Rotator())
    director2.set_editor_property("waves", [
        "Kultist:5, Kosucu:4",
        "PasRahibi:2, Kosucu:5, Kultist:3",
        "PasDevi:2, Kultist:5, Kosucu:4",
        "PasRahibi:2, PasDevi:1, Kosucu:6, Kultist:4",
        "Boss:1, Kosucu:3, Kultist:2",
    ])
    director2.set_editor_property("auto_start", False)
    director2.set_editor_property("first_wave_delay", 6.0)
    director2.set_editor_property("spawn_interval", 0.4)
    director2.set_editor_property("spawn_tag", unreal.Name("CISpawn2"))
    director2.set_editor_property("boss_spawn_point", boss_point)
    director2.set_editor_property("portal_to_open", final_portal)
    director2.set_editor_property("finish_message", "KALE FETHEDİLDİ!")
    director2.set_editor_property("arena_radius", 8000.0)
    place(director2, "Arena2_Yonetici", "Oynanis").set_folder_path("Arena2/Oynanis")

    # portal on top of the first arena's altar: opens when arena 1 is cleared, leads into the hall
    portal = ACT.spawn_actor_from_class(unreal.CIPortal, unreal.Vector(0, 0, 240), unreal.Rotator())
    portal.set_editor_property("destination", arrive)
    portal.set_editor_property("director_to_start", director2)
    portal.set_editor_property("arrival_message", unreal.Text("KALENİN GİRİŞ SALONU"))
    place(portal, "Portal_Kale", "Oynanis")
    director1.set_editor_property("portal_to_open", portal)

    nav = ACT.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(*C(0, -400, 800)), unreal.Rotator())
    nav.set_actor_scale3d(unreal.Vector(58.0, 36.0, 11.0))
    place(nav, "Nav_Sinirlari_2", "Oynanis").set_folder_path("Arena2/Oynanis")


def build_castle(classes, director1):
    castle_geometry()
    castle_lights()
    castle_decor()
    castle_gameplay(classes, director1)
    log("Kale giris salonu (Arena 2) kuruldu")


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
    director1 = build_gameplay(classes)
    build_castle(classes, director1)
    LES.save_current_level()
    log("MAP_Arena (Buzlu Cukur) kuruldu")


# ------------------------------------------------------------------ 5c: remove the project's original enemy
OLD_ENEMY_ASSETS = ["/Game/Doomlike/FlipBooks/MeleeMove", "/Game/Doomlike/FlipBooks/MeleeDeathh", "/Game/Doomlike/FlipBooks/DeadBody"]


def remove_original_enemy():
    if not EAL.does_asset_exist(ORIGINAL_ENEMY):
        return
    bp = EAL.load_asset(ORIGINAL_ENEMY)
    cls = bp.generated_class() if bp else None
    for level in ("/Game/Doomlike/Levels/MAP_1", ARENA_MAP):
        if not EAL.does_asset_exist(level):
            continue
        LES.load_level(level)
        removed = 0
        for a in ACT.get_all_level_actors():
            if cls and a.get_class() == cls:
                ACT.destroy_actor(a)
                removed += 1
        if removed:
            LES.save_current_level()
        log(f"{level}: {removed} eski dusman silindi")
    EAL.delete_asset(ORIGINAL_ENEMY)
    for path in OLD_ENEMY_ASSETS:
        if EAL.does_asset_exist(path) and not EAL.find_package_referencers_for_asset(path, False):
            EAL.delete_asset(path)
    if EAL.does_directory_exist("/Game/Doomlike/Textures/Enemies"):
        folder = "/Game/Doomlike/Textures/Enemies"
        still_used = [a for a in EAL.list_assets(folder, True, False)
                      if any(not str(r).startswith(folder) for r in EAL.find_package_referencers_for_asset(a.split(".")[0], False))]
        if not still_used:
            EAL.delete_directory("/Game/Doomlike/Textures/Enemies")
    log("BP_Enemy ve cizimleri silindi")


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
        import_sprites("FX", "T_Portal")
        import_sprites("Decor", "T_Rune")
        import_sprites("Pickups", "T_Pickup_Belt")
        import_audio()
        task.enter_progress_frame(1, "Dusmanlar")
        build_enemies()
        task.enter_progress_frame(1, "Pickuplar")
        classes = build_pickups()
        task.enter_progress_frame(1, "Arena")
        remove_original_enemy()
        build_arena(classes)
        task.enter_progress_frame(1, "Temizlik")
        remove_music()
        EAL.save_directory(ROOT, only_if_is_dirty=True, recursive=True)
    log("Arena kurulumu tamamlandi")


main()
