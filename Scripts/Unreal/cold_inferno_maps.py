"""
Cold Inferno v0.9 - campaign maps 4-10, new enemies and bosses, v0.9 assets.
Run AFTER cold_inferno_arena.py (which builds maps 1-3 in MAP_Arena):

  py "C:/.../Scripts/Unreal/cold_inferno_maps.py"            (everything)
  py "C:/.../Scripts/Unreal/cold_inferno_maps.py" 6          (assets + only map 6)

Maps (one level each; weapons, ammo, health and abilities carry over):
  4  MAP_04_Sehir     Kale Sehri: snowing market, narrow streets, church yard (Buz Bombacisi arrives)
  5  MAP_05_Surlar    Donmus Surlar: ramparts, frozen moat, inner keep
  6  MAP_06_Meydan    Kraliyet Meydani: royal plaza, boss Kar Kolosu -> Cig Hucumu (F)
  7  MAP_07_Mahzen    Kemik Mahzenleri: dark catacombs (Golge arrives)
  8  MAP_08_Sarnic    Kara Su Sarnici: black cistern with walkways
  9  MAP_09_Katedral  Golge Katedrali: boss Golge Rahibe -> Buz Meteoru (R)
  10 MAP_10_Taht      Kis Kralinin Tahti: long canyon road, then the throne arena (endless horde, Kis Krali)
"""
import math
import os
import random
import sys

import unreal

ROOT = "/Game/ColdInferno"
MAPS = f"{ROOT}/Maps"
ENEMY_DIR = f"{ROOT}/Enemies"
PICKUP_DIR = f"{ROOT}/Pickups"
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
ACT = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SOURCE = os.path.join(PROJECT, "SourceArt", "ColdInferno")
CUBE = "/Engine/BasicShapes/Cube"
P = unreal.CIPickupType
A = unreal.CIEnemyAttack
RNG = random.Random(9)


def log(msg):
    unreal.log(f"[ColdInferno] {msg}")


def warn(msg):
    unreal.log_warning(f"[ColdInferno] {msg}")


# ================================================================== assets
def import_folder(folder, pixel=True):
    src = os.path.join(SOURCE, "Art", folder)
    files = sorted(os.path.join(src, f) for f in os.listdir(src) if f.lower().endswith(".png"))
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
        if pixel:
            tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_PIXELS2D)
            tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
            tex.set_editor_property("never_stream", True)
        else:
            tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
            # bluish textures (ice) get auto-detected as normal maps on import: force colour textures
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
            tex.set_editor_property("srgb", True)
        EAL.save_loaded_asset(tex, False)
    return len(files)


def import_audio():
    src = os.path.join(SOURCE, "Audio")
    files = sorted(os.path.join(src, f) for f in os.listdir(src) if f.lower().endswith(".wav"))
    tasks = []
    for path in files:
        name = os.path.splitext(os.path.basename(path))[0]
        if EAL.does_asset_exist(f"{ROOT}/Audio/{name}") and not name.startswith(("S_Ability", "S_Meteor", "S_Bomber", "S_Shade", "S_Colossus",
                                                                                    "S_Priestess", "S_King", "S_Shield", "S_Wall", "S_Clock", "S_Amb", "S_Music")):
            continue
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
            wave.set_editor_property("looping", name.startswith(("S_Hum_", "S_Amb_", "S_Music_")) or name == "S_Portal_Loop")
            EAL.save_loaded_asset(wave, False)
    log(f"{len(tasks)} yeni ses")


def import_fonts():
    src = os.path.join(SOURCE, "Fonts")
    tasks = []
    for f in sorted(os.listdir(src)):
        if f.lower().endswith(".ttf"):
            t = unreal.AssetImportTask()
            t.set_editor_property("filename", os.path.join(src, f))
            t.set_editor_property("destination_path", f"{ROOT}/Fonts")
            t.set_editor_property("automated", True)
            t.set_editor_property("replace_existing", True)
            t.set_editor_property("save", True)
            tasks.append(t)
    TOOLS.import_asset_tasks(tasks)
    for f in ("F_Pixel_Regular", "F_Pixel_Bold"):
        face = EAL.load_asset(f"{ROOT}/Fonts/{f}")
        if not face:
            warn(f"Font yuklenemedi: {f}")
            continue
        if not isinstance(face, unreal.FontFace):
            warn(f"{f} bir FontFace degil: {type(face)}")
        else:
            try:
                face.set_editor_property("hinting", unreal.FontHinting.NONE)
            except Exception:
                pass
            EAL.save_loaded_asset(face, False)
    log("Pixel font ice aktarildi")


def env_instances():
    parent = EAL.load_asset(f"{ROOT}/Materials/M_CI_Surface")
    folder = f"{ROOT}/Textures/Env"
    for asset_path in EAL.list_assets(folder, recursive=False, include_folder=False):
        tex = EAL.load_asset(asset_path)
        if not isinstance(tex, unreal.Texture2D):
            continue
        name = "MI_Env_" + tex.get_name()[2:]
        path = f"{ROOT}/Materials/{name}"
        if EAL.does_asset_exist(path):
            continue
        mi = TOOLS.create_asset(name, f"{ROOT}/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, parent)
        MEL.set_material_instance_texture_parameter_value(mi, "Tex", tex)
        EAL.save_loaded_asset(mi, False)


def snow_material():
    path = f"{ROOT}/Materials/M_CI_Snow"
    if EAL.does_asset_exist(path):
        return
    mat = TOOLS.create_asset("M_CI_Snow", f"{ROOT}/Materials", unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("used_with_instanced_static_meshes", True)
    col = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -400, 0)
    col.set_editor_property("constant", unreal.LinearColor(0.85, 0.9, 1.0, 1.0))
    MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    # round flake: 1 - distance from the UV centre
    uv = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -900, 300)
    half = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant2Vector, -900, 450)
    half.set_editor_property("r", 0.5)
    half.set_editor_property("g", 0.5)
    dist = MEL.create_material_expression(mat, unreal.MaterialExpressionDistance, -700, 300)
    MEL.connect_material_expressions(uv, "", dist, "A")
    MEL.connect_material_expressions(half, "", dist, "B")
    one = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -700, 450)
    one.set_editor_property("r", 0.5)
    sub = MEL.create_material_expression(mat, unreal.MaterialExpressionSubtract, -500, 300)
    MEL.connect_material_expressions(one, "", sub, "A")
    MEL.connect_material_expressions(dist, "", sub, "B")
    MEL.connect_material_property(sub, "", unreal.MaterialProperty.MP_OPACITY_MASK)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, False)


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


def snd(name):
    return EAL.load_asset(f"{ROOT}/Audio/{name}")


ENEMY_ROWS = {"Walk": (0, 4, 8, 1), "Attack": (1, 3, 8, 1), "Pain": (2, 1, 4, 1), "Death": (3, 4, 8, 1)}
BOSS_ROWS = {"Walk": (0, 4, 6, 1), "Attack": (1, 3, 7, 1), "Ring": (2, 3, 7, 1), "Slam": (3, 3, 6, 1),
             "Summon": (4, 2, 4, 1), "Pain": (5, 1, 4, 1), "Death": (6, 5, 6, 2)}

NEW_ENEMIES = {
    "Bombaci": ("T_Bombaci_Sheet", (32, 48), dict(
        max_health=45.0, walk_speed=520.0, attack_type=A.EXPLODE, attack_range=200.0, attack_damage=36.0, stomp_radius=340.0,
        knockback=600.0, attack_cooldown=1.0, attack_windup=0.7, body_scale=3.0, hitbox_width_share=0.7, voice_pitch=1.4,
        pain_chance=0.4, drop_chance=0.06, sounds=("S_Bomber_Fuse", "S_Bomber_Fuse", "S_Bomber_Death"))),
    "Golge": ("T_Golge_Sheet", (32, 48), dict(
        max_health=110.0, walk_speed=380.0, attack_type=A.MELEE, attack_range=170.0, attack_damage=14.0, knockback=220.0,
        attack_cooldown=1.3, attack_windup=0.3, teleporter=True, teleport_interval=4.5, ghostly=True, body_scale=3.7,
        hover_height=24.0, hitbox_width_share=0.7, voice_pitch=1.0, pain_chance=0.45, drop_chance=0.1,
        sounds=("S_Shade_Wail", "S_Shade_Attack", "S_Shade_Death"))),
}

BOSSES = {
    "Kolos": ("T_Kolos_Sheet", dict(
        kind=unreal.CIBossKind.COLOSSUS, boss_name=unreal.Text("KAR KOLOSU"), max_health=5200.0, walk_speed=230.0, body_scale=5.6,
        hover_height=0.0, auto_hitbox=False, collision_radius=95.0, collision_half_height=260.0, use_shot_box=True,
        shot_box_width=300.0, shot_box_bottom=5.0, shot_box_top=520.0, slam_damage=30.0, slam_radius=900.0, boulder_damage=32.0,
        charge_damage=38.0, ring_damage=10.0, volley_damage=12.0, attack_cooldown=1.7, attack_windup=0.45, keep_distance=500.0,
        minion_types=["Kosucu", "Bombaci", "Bombaci", "Kultist"], max_minions=8, minions_per_summon=4, summon_interval=16.0,
        freeze_resistance=0.3, voice_pitch=0.45, shot_frames="T_IceSpear_", shot_color=unreal.LinearColor(0.6, 0.9, 1.0, 1.0),
        guaranteed_drops=[P.ABILITY_DASH, P.BIG_HEALTH, P.BIG_ARMOR, P.CELLS])),
    "Rahibe": ("T_Rahibe_Sheet", dict(
        kind=unreal.CIBossKind.PRIESTESS, boss_name=unreal.Text("G\u00d6LGE RAH\u0130BE"), max_health=4600.0, walk_speed=300.0,
        body_scale=5.2, hover_height=60.0, auto_hitbox=False, collision_radius=60.0, collision_half_height=240.0, use_shot_box=True,
        shot_box_width=200.0, shot_box_bottom=40.0, shot_box_top=500.0, keep_distance=1200.0, attack_cooldown=1.5,
        volley_damage=11.0, ring_damage=9.0, spiral_damage=6.0, orb_damage=14.0, slam_damage=20.0,
        minion_types=["Golge", "Golge", "Yarasa", "Kultist"], max_minions=9, minions_per_summon=4, summon_interval=15.0,
        freeze_resistance=0.3, voice_pitch=1.2, shot_frames="T_DarkOrb_", shot_color=unreal.LinearColor(0.6, 0.3, 1.0, 1.0),
        guaranteed_drops=[P.ABILITY_METEOR, P.BIG_HEALTH, P.BIG_ARMOR, P.SHELLS])),
    "KisKrali": ("T_KisKrali_Sheet", dict(
        kind=unreal.CIBossKind.WINTER_KING, boss_name=unreal.Text("KI\u015e KRALI"), max_health=11000.0, walk_speed=260.0,
        body_scale=6.4, hover_height=0.0, auto_hitbox=False, collision_radius=90.0, collision_half_height=300.0, use_shot_box=True,
        shot_box_width=300.0, shot_box_bottom=5.0, shot_box_top=600.0, keep_distance=900.0, attack_cooldown=1.4,
        volley_damage=13.0, ring_damage=11.0, spiral_damage=7.0, slam_damage=30.0, slam_radius=900.0, boulder_damage=30.0,
        charge_damage=40.0, orb_damage=14.0, shield_phases=True, shield_down_time=22.0,
        minion_types=["Kosucu", "Bombaci", "Golge", "Yarasa", "PasRahibi"], max_minions=10, minions_per_summon=5,
        summon_interval=14.0, freeze_resistance=0.25, voice_pitch=0.4, shot_frames="T_IceSpear_",
        shot_color=unreal.LinearColor(0.6, 0.95, 1.0, 1.0), guaranteed_drops=[])),
}


ART_X = 6  # v0.11: Blender-rendered sheets at 6x the design size (cells ART x bigger, body_scale ART x smaller)


def build_enemies():
    for name, (sheet_name, (w, h), stats) in NEW_ENEMIES.items():
        w, h = w * ART_X, h * ART_X
        sheet = EAL.load_asset(f"{ROOT}/Textures/Enemies/{sheet_name}")
        if not sheet:
            warn(f"{sheet_name} yok")
            continue
        folder = f"{ENEMY_DIR}/{name}"
        books = {a: unreal.CIEditorTools.make_flipbook_from_sheet(sheet, folder, f"{name}_{a}", w, h, r, n, float(f), hold)
                 for a, (r, n, f, hold) in ENEMY_ROWS.items()}
        values = dict(stats)
        values["body_scale"] = values["body_scale"] / ART_X
        for key, s in zip(("growl_override", "attack_override", "death_override"), values.pop("sounds", ())):
            if snd(s):
                values[key] = snd(s)
        values.update(walk_flipbook=books["Walk"], attack_flipbook=books["Attack"], pain_flipbook=books["Pain"], death_flipbook=books["Death"])
        set_defaults(make_blueprint(f"BP_Enemy_{name}", ENEMY_DIR, unreal.CIEnemy), values)
    for name, (sheet_name, stats) in BOSSES.items():
        sheet = EAL.load_asset(f"{ROOT}/Textures/Enemies/{sheet_name}")
        if not sheet:
            warn(f"{sheet_name} yok")
            continue
        folder = f"{ENEMY_DIR}/{name}"
        books = {a: unreal.CIEditorTools.make_flipbook_from_sheet(sheet, folder, f"{name}_{a}", 64 * ART_X, 96 * ART_X, r, n, float(f), hold)
                 for a, (r, n, f, hold) in BOSS_ROWS.items()}
        values = dict(stats)
        values["body_scale"] = values["body_scale"] / ART_X
        values.update(walk_flipbook=books["Walk"], attack_flipbook=books["Attack"], ring_flipbook=books["Ring"],
                      slam_flipbook=books["Slam"], summon_flipbook=books["Summon"], pain_flipbook=books["Pain"], death_flipbook=books["Death"])
        set_defaults(make_blueprint(f"BP_Enemy_{name}", ENEMY_DIR, unreal.CIBoss), values)
    # the Cardinal now drops Buz Novasi and summons bats too
    bp = EAL.load_asset(f"{ENEMY_DIR}/BP_Enemy_Boss")
    if bp:
        set_defaults(bp, {"guaranteed_drops": [P.ABILITY_NOVA, P.BIG_HEALTH, P.BIG_ARMOR, P.CELLS, P.SHELLS],
                          "minion_types": ["Kosucu", "Yarasa", "Yarasa", "Kultist"]})
    EAL.save_directory(ENEMY_DIR, only_if_is_dirty=True, recursive=True)
    log("Yeni dusmanlar ve bosslar hazir")


PICKUPS = {"Shotgun": "SHOTGUN", "MachineGun": "MACHINE_GUN", "Plasma": "PLASMA", "Pistol": "PISTOL", "Cryo": "CRYO",
           "Health": "HEALTH", "BigHealth": "BIG_HEALTH", "Armor": "ARMOR", "BigArmor": "BIG_ARMOR", "Bullets": "BULLETS",
           "Shells": "SHELLS", "Cells": "CELLS", "Belt": "BELT", "KeyRed": "KEY_RED", "KeyBlue": "KEY_BLUE"}


def pickup_classes():
    out = {}
    for name, kind in PICKUPS.items():
        bp = make_blueprint(f"BP_Pickup_{name}", PICKUP_DIR, unreal.CIPickup)
        set_defaults(bp, {"type": getattr(P, kind)})
        out[name] = bp.generated_class()
    return out


def build_assets():
    with unreal.ScopedSlowTask(6, "Cold Inferno v0.9 varliklari") as task:
        task.make_dialog(True)
        task.enter_progress_frame(1, "Dokular")
        n = 0
        for folder in ("Enemies", "FX", "Decor", "Pickups", "UI", "Weapons"):
            n += import_folder(folder)
        n += import_folder("Env", pixel=False)
        log(f"{n} doku")
        task.enter_progress_frame(1, "Sesler")
        import_audio()
        task.enter_progress_frame(1, "Font")
        import_fonts()
        task.enter_progress_frame(1, "Materyaller")
        env_instances()
        snow_material()
        task.enter_progress_frame(1, "Dusmanlar")
        build_enemies()
        task.enter_progress_frame(1, "Kaydet")
        EAL.save_directory(ROOT, only_if_is_dirty=True, recursive=True)


# ================================================================== level building kit
class Kit:
    """Spawns into the open level; every actor goes to a folder."""

    def __init__(self, classes):
        self.classes = classes
        self.mats = {}
        self.folder = "Harita"

    def mat(self, name):
        if name not in self.mats:
            self.mats[name] = EAL.load_asset(f"{ROOT}/Materials/{name}") or EAL.load_asset(f"{ROOT}/Materials/MI_Env_Wall_Brick")
        return self.mats[name]

    def place(self, actor, label, sub=""):
        actor.set_actor_label(label)
        actor.set_folder_path(f"{self.folder}/{sub}" if sub else self.folder)
        return actor

    def box(self, label, center, size, mat, yaw=0.0, pitch=0.0, roll=0.0, sub="Geometri"):
        a = ACT.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*center), unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw))
        comp = a.static_mesh_component
        comp.set_static_mesh(EAL.load_asset(CUBE))
        comp.set_material(0, self.mat(mat))
        a.set_actor_scale3d(unreal.Vector(size[0] / 100.0, size[1] / 100.0, size[2] / 100.0))
        return self.place(a, label, sub)

    def slab(self, label, x0, x1, y0, y1, z_top, mat, thick=40.0, sub="Geometri"):
        return self.box(label, ((x0 + x1) / 2, (y0 + y1) / 2, z_top - thick / 2), (x1 - x0, y1 - y0, thick), mat, sub=sub)

    def wall(self, label, p0, p1, z0, z1, mat, thick=60.0, sub="Geometri/Duvarlar", cap=None):
        """Wall from p0 to p1 (x, y). cap: material of a thin snow cap on top."""
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        yaw = math.degrees(math.atan2(dy, dx))
        c = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (z0 + z1) / 2)
        a = self.box(label, c, (L, thick, z1 - z0), mat, yaw=yaw, sub=sub)
        if cap:
            self.box(label + "_Kar", (c[0], c[1], z1 + 6), (L + 10, thick + 16, 12), cap, yaw=yaw, sub=sub)
        if L >= 1500 and z1 - z0 >= 500:
            # v0.9.3 detail: a stone plinth along the foot and pilasters every ~900 units break up the long flat faces
            ux, uy = dx / L, dy / L
            self.box(label + "_Kaide", (c[0], c[1], z0 + 35), (L, thick + 40, 70), mat, yaw=yaw, sub=sub + "/Detay")
            n = int((L - 600) // 900)
            for i in range(n + 1):
                s = 300 + (L - 600) * (i / max(1, n))
                px, py = p0[0] + ux * s, p0[1] + uy * s
                self.box(f"{label}_Payanda{i}", (px, py, (z0 + z1) / 2), (90, thick + 50, z1 - z0), mat, yaw=yaw, sub=sub + "/Detay")
                if cap:
                    self.box(f"{label}_PayandaKar{i}", (px, py, z1 + 14), (110, thick + 66, 14), cap, yaw=yaw, sub=sub + "/Detay")
        return a

    def ramp(self, label, start, end, width, mat, sub="Geometri/Rampalar"):
        dx, dy, dz = end[0] - start[0], end[1] - start[1], end[2] - start[2]
        horiz = math.hypot(dx, dy)
        pitch = math.degrees(math.atan2(dz, horiz))
        yaw = math.degrees(math.atan2(dy, dx))
        thick = 40.0
        cz = (start[2] + end[2]) / 2 - thick / 2 * math.cos(math.radians(pitch))
        return self.box(label, ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2, cz), (math.hypot(horiz, dz) + 20, width, thick), mat,
                        yaw=yaw, pitch=pitch, sub=sub)

    def stairs(self, label, start, end, width, mat, steps=None, sub="Geometri/Merdiven"):
        """Real steps (each 40 high or less) from start (x, y, z) to end."""
        dz = end[2] - start[2]
        n = steps or max(2, int(math.ceil(abs(dz) / 40.0)))
        dx, dy = (end[0] - start[0]) / n, (end[1] - start[1]) / n
        yaw = math.degrees(math.atan2(dy, dx))
        run = math.hypot(dx, dy)
        for i in range(n):
            top = start[2] + dz * (i + 1) / n
            cx, cy = start[0] + dx * (i + 0.5), start[1] + dy * (i + 0.5)
            self.box(f"{label}_{i}", (cx, cy, (top + min(start[2], end[2]) - 20) / 2), (run + 2, width, top - min(start[2], end[2]) + 20), mat, yaw=yaw, sub=sub)

    def light(self, label, loc, color, intensity, radius, sub="Isiklar"):
        a = ACT.spawn_actor_from_class(unreal.PointLight, unreal.Vector(*loc), unreal.Rotator())
        c = a.point_light_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_editor_property("intensity_units", unreal.LightUnits.UNITLESS)
        c.set_intensity(intensity)
        c.set_light_color(unreal.LinearColor(*color, 1.0))
        c.set_attenuation_radius(radius)
        c.set_cast_shadows(False)
        return self.place(a, label, sub)

    def decor(self, prefix, loc, size, count=1, light=0.0, color=(1.0, 0.75, 0.4), radius=700.0, flicker=0.15, block=0.0,
              stand=True, frame_time=0.12, sub="Dekor"):
        names = [f"{prefix}{i}" for i in range(count)] if count > 1 else [prefix]
        frames = [t for t in (EAL.load_asset(f"{ROOT}/Textures/Decor/{n}") for n in names) if t]
        if not frames:
            warn(f"dekor yok: {prefix}")
            return None
        d = ACT.spawn_actor_from_class(unreal.CISpriteActor, unreal.Vector(*loc), unreal.Rotator())
        d.set_editor_property("frames", frames)
        d.set_editor_property("world_size", float(size))
        d.set_editor_property("frame_time", frame_time)
        d.set_editor_property("light_intensity", float(light))
        d.set_editor_property("light_color", unreal.LinearColor(*color, 1.0))
        d.set_editor_property("light_radius", float(radius))
        d.set_editor_property("flicker", float(flicker))
        d.set_editor_property("stand_on_ground", stand)
        if block > 0:
            d.set_editor_property("blocking", True)
            d.set_editor_property("block_radius", float(block))
        return self.place(d, f"Dekor_{prefix.strip('_')[2:]}", sub)

    def pickup(self, name, loc, sub="Pickuplar"):
        p = ACT.spawn_actor_from_class(self.classes[name], unreal.Vector(*loc), unreal.Rotator())
        return self.place(p, f"Pickup_{name}", sub)

    def crystal(self, loc):
        c = ACT.spawn_actor_from_class(unreal.CIExplosiveCrystal, unreal.Vector(loc[0], loc[1], loc[2] + 60), unreal.Rotator())
        return self.place(c, "Patlayan_Kristal", "Oynanis/Kristaller")

    def secret(self, label, loc, extent):
        v = ACT.spawn_actor_from_class(unreal.CISecretArea, unreal.Vector(*loc), unreal.Rotator())
        v.set_actor_scale3d(unreal.Vector(extent[0] / 150.0, extent[1] / 150.0, extent[2] / 120.0))
        return self.place(v, label, "Oynanis/Gizli")

    def door(self, label, center, size, mat="MI_Env_Wall_Stone", offset=None, key=None, stay=0.0, yaw=0.0):
        d = ACT.spawn_actor_from_class(unreal.CIDoor, unreal.Vector(*center), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
        d.set_actor_scale3d(unreal.Vector(size[0] / 100.0, size[1] / 100.0, size[2] / 100.0))
        d.get_editor_property("mesh").set_material(0, self.mat(mat))
        d.set_editor_property("open_offset", unreal.Vector(*(offset or (0, 0, -(size[2] + 20)))))
        if key:
            d.set_editor_property("required_key", key)
            d.set_editor_property("prompt", unreal.Text("Kap\u0131y\u0131 a\u00e7"))
        if stay > 0:
            d.set_editor_property("stay_open_time", float(stay))
        return self.place(d, label, "Oynanis/Kapilar")

    def rune(self, label, loc, doors, message="", height=56.0):
        r = ACT.spawn_actor_from_class(unreal.CIShootSwitch, unreal.Vector(*loc), unreal.Rotator())
        r.set_editor_property("doors", doors)
        r.set_editor_property("sprite_height", height)
        if message:
            r.set_editor_property("lit_message", unreal.Text(message))
        return self.place(r, label, "Oynanis/Gizli")

    def breakable(self, label, center, size, mat, health=260.0, explosive=False, yaw=0.0):
        w = ACT.spawn_actor_from_class(unreal.CIBreakableWall, unreal.Vector(*center), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
        w.set_actor_scale3d(unreal.Vector(size[0] / 100.0, size[1] / 100.0, size[2] / 100.0))
        w.get_editor_property("mesh").set_material(0, self.mat(mat))
        w.set_editor_property("health", float(health))
        w.set_editor_property("explosive_only", explosive)
        return self.place(w, label, "Oynanis/Gizli")

    def spawns(self, tag, points, z=100.0):
        for i, p in enumerate(points):
            tp = ACT.spawn_actor_from_class(unreal.TargetPoint, unreal.Vector(p[0], p[1], p[2] if len(p) > 2 else z), unreal.Rotator())
            tp.set_editor_property("tags", [unreal.Name(tag)])
            self.place(tp, f"Dogma_{tag}_{i + 1}", "Oynanis/Dogma")

    def target(self, label, loc, yaw=0.0):
        tp = ACT.spawn_actor_from_class(unreal.TargetPoint, unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
        return self.place(tp, label, "Oynanis")

    def director(self, label, loc, tag, waves, finish, radius=5000.0, auto=False, delay=5.0, interval=0.35, max_alive=0,
                 resupply=6, doors=None, portal=None, boss_point=None, half_height=100000.0, refill=None, resupply_interval=0.0):
        d = ACT.spawn_actor_from_class(unreal.CIArenaDirector, unreal.Vector(*loc), unreal.Rotator())
        d.set_editor_property("waves", waves)
        d.set_editor_property("spawn_tag", unreal.Name(tag))
        d.set_editor_property("finish_message", finish)
        d.set_editor_property("arena_radius", float(radius))
        d.set_editor_property("arena_half_height", float(half_height))
        d.set_editor_property("auto_start", auto)
        d.set_editor_property("first_wave_delay", float(delay))
        d.set_editor_property("spawn_interval", float(interval))
        d.set_editor_property("max_alive", int(max_alive))
        d.set_editor_property("resupply_per_wave", int(resupply))
        d.set_editor_property("resupply_interval", float(resupply_interval))
        if doors:
            d.set_editor_property("doors_to_open", doors)
        if portal:
            d.set_editor_property("portal_to_open", portal)
        if boss_point:
            d.set_editor_property("boss_spawn_point", boss_point)
        if refill:
            d.set_editor_property("refill_pool", refill[0])
            d.set_editor_property("refill_below", refill[1])
            d.set_editor_property("refill_batch", refill[2])
        return self.place(d, label, "Oynanis")

    def trigger(self, label, loc, extent, director, message):
        t = ACT.spawn_actor_from_class(unreal.CIArenaTrigger, unreal.Vector(*loc), unreal.Rotator())
        t.set_actor_scale3d(unreal.Vector(extent[0] / 250.0, extent[1] / 250.0, extent[2] / 150.0))
        t.set_editor_property("director", director)
        t.set_editor_property("enter_message", unreal.Text(message))
        return self.place(t, label, "Oynanis")

    def portal(self, label, loc, next_map=None, victory=False, message="Portal a\u00e7\u0131ld\u0131!"):
        p = ACT.spawn_actor_from_class(unreal.CIPortal, unreal.Vector(*loc), unreal.Rotator())
        if next_map:
            p.set_editor_property("level_to_open", f"{MAPS}/{next_map}")
        p.set_editor_property("victory_portal", victory)
        p.set_editor_property("open_message", unreal.Text(message))
        return self.place(p, label, "Oynanis")

    def start(self, loc, yaw=0.0):
        s = ACT.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
        return self.place(s, "Oyuncu_Baslangic", "Oynanis")

    def nav(self, center, half):
        n = ACT.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(*center), unreal.Rotator())
        n.set_actor_scale3d(unreal.Vector(half[0] / 100.0, half[1] / 100.0, half[2] / 100.0))
        return self.place(n, "Nav_Sinirlari", "Oynanis")

    def atmosphere(self, fog_density, fog_color, moon=None, exposure=None, vignette=0.4, snow=False, ambient=None, saturation=1.0,
                   fog_height=0.0, sky_light=None):
        if moon:
            m = ACT.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 3000), unreal.Rotator(roll=0.0, pitch=moon[2], yaw=moon[3]))
            lc = m.light_component
            lc.set_mobility(unreal.ComponentMobility.MOVABLE)
            lc.set_intensity(moon[0])
            lc.set_light_color(unreal.LinearColor(*moon[1], 1.0))
            self.place(m, "Ay_Isigi", "Isiklar")
        if sky_light:
            s = ACT.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 2000), unreal.Rotator())
            sc = s.light_component
            sc.set_mobility(unreal.ComponentMobility.MOVABLE)
            sc.set_intensity(sky_light[0])
            sc.set_light_color(unreal.LinearColor(*sky_light[1], 1.0))
            self.place(s, "Gok_Isigi", "Isiklar")
        f = ACT.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, fog_height), unreal.Rotator())
        fc = f.component
        fc.set_editor_property("fog_density", fog_density)
        fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(*fog_color, 1.0))
        self.place(f, "Sis", "Isiklar")
        pp = ACT.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator())
        pp.set_editor_property("unbound", True)
        st = pp.get_editor_property("settings")
        if exposure is not None:
            for k, v in (("auto_exposure_min_brightness", exposure[0]), ("auto_exposure_max_brightness", exposure[1]),
                         ("auto_exposure_bias", exposure[2])):
                st.set_editor_property("override_" + k, True)
                st.set_editor_property(k, v)
        st.set_editor_property("override_vignette_intensity", True)
        st.set_editor_property("vignette_intensity", vignette)
        if saturation != 1.0:
            st.set_editor_property("override_color_saturation", True)
            st.set_editor_property("color_saturation", unreal.Vector4(saturation, saturation, saturation, 1.0))
        pp.set_editor_property("settings", st)
        self.place(pp, "Son_Islem", "Isiklar")
        if snow:
            s = ACT.spawn_actor_from_class(unreal.CISnowfall, unreal.Vector(0, 0, 500), unreal.Rotator())
            if isinstance(snow, dict):
                for k, v in snow.items():
                    s.set_editor_property(k, v)
            self.place(s, "Kar_Yagisi", "Isiklar")
        if ambient:
            a = ACT.spawn_actor_from_class(unreal.AmbientSound, unreal.Vector(0, 0, 300), unreal.Rotator())
            ac = a.get_editor_property("audio_component")
            ac.set_sound(snd(ambient))
            ac.set_editor_property("volume_multiplier", 0.5)
            ac.set_editor_property("allow_spatialization", False)
            self.place(a, "Ortam_Sesi", "Isiklar")


def new_map(name):
    path = f"{MAPS}/{name}"
    if EAL.does_asset_exist(path):
        LES.load_level(path)
        for a in ACT.get_all_level_actors():
            if str(a.get_folder_path()).startswith(("Harita", "Arena")) or isinstance(a, (unreal.StaticMeshActor, unreal.PlayerStart)):
                ACT.destroy_actor(a)
        return True
    return LES.new_level(path)


def ring_points(cx, cy, r, n, z=100.0, start=0.0):
    return [(cx + math.cos(start + 2 * math.pi * i / n) * r, cy + math.sin(start + 2 * math.pi * i / n) * r, z) for i in range(n)]


def grid_points(x0, x1, y0, y1, nx, ny, z=100.0, jitter=120.0, skip=None):
    pts = []
    for i in range(nx):
        for j in range(ny):
            x = x0 + (x1 - x0) * (i + 0.5) / nx + RNG.uniform(-jitter, jitter)
            y = y0 + (y1 - y0) * (j + 0.5) / ny + RNG.uniform(-jitter, jitter)
            if skip and skip(x, y):
                continue
            pts.append((x, y, z))
    return pts



def hollow(k, label, x0, x1, y0, y1, z0, z1, wall, floor, opening=None, sub="Geometri/Gizli", t=40.0):
    """Hollow room: interior [x0,x1]x[y0,y1]x[z0,z1]. opening = (side N/S/E/W, centre along that side, width, height)."""
    k.slab(f"{label}_Zemin", x0 - t, x1 + t, y0 - t, y1 + t, z0, floor, sub=sub)
    k.slab(f"{label}_Tavan", x0 - t, x1 + t, y0 - t, y1 + t, z1 + t, wall, thick=t, sub=sub)
    sides = {"S": ((x0 - t, y0 - t / 2), (x1 + t, y0 - t / 2)), "N": ((x0 - t, y1 + t / 2), (x1 + t, y1 + t / 2)),
             "W": ((x0 - t / 2, y0), (x0 - t / 2, y1)), "E": ((x1 + t / 2, y0), (x1 + t / 2, y1))}
    for side, (a, b) in sides.items():
        if opening and opening[0] == side:
            _, c, w, h = opening
            if side in ("N", "S"):
                k.wall(f"{label}_{side}_A", a, (c - w / 2, a[1]), z0, z1, wall, thick=t, sub=sub)
                k.wall(f"{label}_{side}_B", (c + w / 2, a[1]), b, z0, z1, wall, thick=t, sub=sub)
                k.box(f"{label}_{side}_Lento", (c, a[1], (z0 + h + z1) / 2), (w, t, z1 - z0 - h), wall, sub=sub)
            else:
                k.wall(f"{label}_{side}_A", a, (a[0], c - w / 2), z0, z1, wall, thick=t, sub=sub)
                k.wall(f"{label}_{side}_B", (a[0], c + w / 2), b, z0, z1, wall, thick=t, sub=sub)
                k.box(f"{label}_{side}_Lento", (a[0], c, (z0 + h + z1) / 2), (t, w, z1 - z0 - h), wall, sub=sub)
        else:
            k.wall(f"{label}_{side}", a, b, z0, z1, wall, thick=t, sub=sub)


def wall_gap(k, label, p0, p1, z0, z1, mat, thick, gap_at, gap_w, gap_h, cap=None, gap_z0=None):
    """Straight wall (axis aligned) with a rectangular hole: gap_at = distance from p0 to the hole centre."""
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
    g0, g1 = gap_at - gap_w / 2, gap_at + gap_w / 2
    gz0 = z0 if gap_z0 is None else gap_z0
    k.wall(f"{label}_A", p0, (p0[0] + ux * g0, p0[1] + uy * g0), z0, z1, mat, thick=thick, cap=cap)
    k.wall(f"{label}_B", (p0[0] + ux * g1, p0[1] + uy * g1), p1, z0, z1, mat, thick=thick, cap=cap)
    c = (p0[0] + ux * gap_at, p0[1] + uy * gap_at)
    yaw = math.degrees(math.atan2(uy, ux))
    k.box(f"{label}_Ust", (c[0], c[1], (gz0 + gap_h + z1) / 2), (gap_w, thick, z1 - gz0 - gap_h), mat, yaw=yaw)
    if gz0 > z0:
        k.box(f"{label}_Alt", (c[0], c[1], (z0 + gz0) / 2), (gap_w, thick, gz0 - z0), mat, yaw=yaw)
    if cap:
        k.box(f"{label}_Ust_Kar", (c[0], c[1], z1 + 6), (gap_w + 10, thick + 16, 12), cap, yaw=yaw)
    return c


# ------------------------------------------------------------------ city pieces
def house(k, label, x, y, w, d, h, wall="MI_Env_Wall_Timber", roof=True, windows=True, yaw_front=0, flat=False):
    """A snowed-in house: walls, pitched (or flat) roof with snow, lit windows on the long faces."""
    k.box(label, (x, y, h / 2), (w, d, h), wall, sub="Geometri/Evler")
    k.box(label + "_Kaide", (x, y, 20), (w + 20, d + 20, 40), "MI_Env_Wall_Stone_Frost", sub="Geometri/Evler")
    if roof and not flat:
        rise = min(w, d) * 0.28
        if w >= d:
            for s in (-1, 1):
                k.box(f"{label}_Cati{s}", (x, y + s * d * 0.25, h + rise / 2), (w + 60, d * 0.56, 24), "MI_Env_Roof_Snow",
                      roll=s * math.degrees(math.atan2(rise, d / 2)), sub="Geometri/Evler")
            k.box(f"{label}_Mahya", (x, y, h + rise + 4), (w + 64, 30, 18), "MI_Env_Snow_Cap", sub="Geometri/Evler")
        else:
            for s in (-1, 1):
                k.box(f"{label}_Cati{s}", (x + s * w * 0.25, y, h + rise / 2), (w * 0.56, d + 60, 24), "MI_Env_Roof_Snow",
                      pitch=-s * math.degrees(math.atan2(rise, w / 2)), sub="Geometri/Evler")
            k.box(f"{label}_Mahya", (x, y, h + rise + 4), (30, d + 64, 18), "MI_Env_Snow_Cap", sub="Geometri/Evler")
    else:
        k.box(f"{label}_DuzCati", (x, y, h + 10), (w + 30, d + 30, 20), "MI_Env_Snow_Cap", sub="Geometri/Evler")
    if windows:
        for s in (-1, 1):
            for i in range(max(1, int(w // 300))):
                wx = x - w / 2 + (i + 0.5) * w / max(1, int(w // 300))
                if RNG.random() < 0.75:
                    k.decor("T_Window_Lit_", (wx, y + s * (d / 2 + 4), h * 0.55), 80, 2, light=1800, color=(1.0, 0.72, 0.4),
                            radius=420, flicker=0.25, stand=False, frame_time=0.5, sub="Dekor/Pencereler")


def lamp(k, x, y, z=0.0):
    k.decor("T_LampPost_", (x, y, z), 260, 2, light=5200, color=(1.0, 0.74, 0.42), radius=1200, flicker=0.2, block=18, frame_time=0.4)


def scatter_city(k, x0, x1, y0, y1, n, avoid=None):
    kinds = [("T_Barrel_Snow", 70, 26), ("T_Crate_Snow", 80, 34), ("T_Pine_Snow", 330, 60), ("T_Pine_Snow2", 300, 55),
             ("T_DeadTree_Snow", 320, 26), ("T_Snowman", 120, 30), ("T_Cart", 150, 60), ("T_Fence", 90, 0)]
    for i in range(n):
        for _ in range(10):
            x, y = RNG.uniform(x0, x1), RNG.uniform(y0, y1)
            if not avoid or not avoid(x, y):
                break
        name, size, block = RNG.choice(kinds)
        k.decor(name, (x, y, 0), size, block=block)


# ================================================================== MAP 4: Kale Sehri
def map04(k):
    k.atmosphere(0.012, (0.55, 0.65, 0.8), moon=(1.2, (0.7, 0.8, 1.0), -40.0, 25.0), exposure=(0.6, 2.0, 0.0), vignette=0.35,
                 snow={"flake_count": 1800}, ambient="S_Amb_Wind", sky_light=(1.2, (0.55, 0.65, 0.85)))
    X0, X1, Y = -8000.0, 8000.0, 5000.0
    k.slab("Zemin_Kar", X0 - 500, X1 + 500, -Y - 500, Y + 500, 0, "MI_Env_Snow_Ground", thick=100)
    for label, p0, p1 in (("Guney", (X0, -Y), (X1, -Y)), ("Kuzey", (X0, Y), (X1, Y)), ("Dogu", (X1, -Y), (X1, Y))):
        k.wall(f"Sur_{label}", p0, p1, 0, 1400, "MI_Env_Wall_Stone_Frost", thick=300, cap="MI_Env_Snow_Cap")
    # the west wall has a hidden door (secret 1)
    wall_gap(k, "Sur_Bati", (X0, -Y), (X0, Y), 0, 1400, "MI_Env_Wall_Stone_Frost", 300, Y - 2600, 320, 400, cap="MI_Env_Snow_Cap")
    # cobbled main street through all three districts
    k.slab("Ana_Cadde", X0, X1, -500, 500, 4, "MI_Env_Cobble_Snow", thick=8)
    k.start((X0 + 400, 0, 120), 0)

    # ---- district walls with gates
    gates = {}
    for gx, name in ((-1000.0, "G1"), (4000.0, "G2")):
        k.wall(f"Ic_Sur_{name}_A", (gx, -Y), (gx, -400), 0, 1000, "MI_Env_Wall_Stone_Frost", thick=200, cap="MI_Env_Snow_Cap")
        k.wall(f"Ic_Sur_{name}_B", (gx, 400), (gx, Y), 0, 1000, "MI_Env_Wall_Stone_Frost", thick=200, cap="MI_Env_Snow_Cap")
        k.box(f"Ic_Sur_{name}_Lento", (gx, 0, 850), (200, 800, 300), "MI_Env_Wall_Stone_Frost")
        gates[name] = k.door(f"Kapi_{name}", (gx, 0, 350), (120, 800, 700), "MI_Env_Wood_Planks", offset=(0, 0, 720))
        for s in (-1, 1):
            k.decor("T_Torch_", (gx - 130, s * 480, 380), 110, 3, light=4000, color=(1.0, 0.6, 0.3), radius=900, flicker=0.4, stand=False)

    # ---- D1: market square
    for i, (x, y, w, d, h) in enumerate([(-7000, -3600, 1200, 1000, 700), (-5400, -3700, 1000, 900, 650), (-3700, -3600, 1300, 1000, 800),
                                         (-2200, -3700, 1000, 900, 600), (-7000, 3600, 1200, 1000, 750), (-5300, 3700, 1100, 800, 600),
                                         (-3600, 3600, 1300, 1000, 850), (-2100, 3700, 1000, 900, 650)]):
        house(k, f"Ev_Pazar_{i}", x, y, w, d, h, wall="MI_Env_Wall_Timber" if i % 2 else "MI_Env_Wall_Stone_Frost")
    for i, (x, y) in enumerate([(-6000, -1700), (-5000, 1600), (-4100, -1500), (-3200, 1700), (-2300, -1600)]):
        k.decor("T_Stall", (x, y, 0), 260, block=110)
    k.decor("T_Well", (-4500, 0, 0), 230, block=90)
    for x in range(-7400, -1000, 1500):
        for s in (-1, 1):
            lamp(k, x, s * 650)
    scatter_city(k, -7600, -1300, -2600, 2600, 26, avoid=lambda x, y: abs(y) < 700)
    # secret 1 (D1): a faint rune on the chimney of the tall house; shooting it opens a timed door in the west wall
    k.box("Baca", (-3700, -3300, 1100), (120, 120, 500), "MI_Env_Wall_Stone_Frost", sub="Geometri/Evler")
    cache_door = k.door("Gizli_Kapi_Pazar", (X0, -2600, 200), (300, 320, 400), "MI_Env_Wall_Stone_Frost", offset=(0, 0, -420))
    k.rune("Gizli_Run_Baca", (-3700, -3238, 1260), [cache_door], "Bat\u0131 surunda bir kap\u0131 a\u00e7\u0131ld\u0131...")
    hollow(k, "Gizli_Oda_Pazar", X0 - 850, X0 - 150, -2900, -2300, 0, 500, "MI_Env_Wall_Stone", "MI_Env_Wood_Planks", opening=("E", -2600, 320, 400))
    k.pickup("BigArmor", (X0 - 500, -2700, 40)); k.pickup("Cells", (X0 - 500, -2480, 40))
    k.secret("Gizli_Alan_Pazar", (X0 - 500, -2600, 150), (300, 260, 140))
    k.light("Gizli_Pazar_Isik", (X0 - 500, -2600, 380), (1.0, 0.7, 0.4), 2500, 500)

    # ---- D2: narrow streets (grid of houses with alleys)
    streets_x = [-200, 1600, 3200]
    blocks = []
    for bx in (300, 1100, 2100, 2900, 3600):
        for by in (-4200, -3000, -1700, 1700, 3000, 4200):
            if RNG.random() < 0.85:
                blocks.append((bx, by))
    for i, (bx, by) in enumerate(blocks):
        house(k, f"Ev_Sokak_{i}", bx, by, 640, 900, RNG.choice((600, 700, 800)), wall=RNG.choice(("MI_Env_Wall_Timber", "MI_Env_Wall_Stone_Frost")))
    for x in (0, 1600, 3200):
        for s in (-1, 1):
            lamp(k, x, s * 900)
    scatter_city(k, -700, 3800, -2400, 2400, 18, avoid=lambda x, y: abs(y) < 600)
    # secret 2 (D2): crate stairs to a shed roof, then roof hopping to a hidden attic on a flat roof
    k.decor("T_Crate_Snow", (1600, 1150, 0), 90, block=40)
    k.box("Sandik_Yigini", (1600, 1300, 60), (120, 120, 120), "MI_Env_Wood_Planks", sub="Geometri/Gizli")
    k.box("Sundurma", (1600, 1500, 115), (300, 260, 230), "MI_Env_Wood_Planks", sub="Geometri/Gizli")
    k.box("Sundurma_Kar", (1600, 1500, 236), (310, 270, 12), "MI_Env_Snow_Cap", sub="Geometri/Gizli")
    k.box("Kiris_1", (1600, 1900, 330), (90, 600, 30), "MI_Env_Wood_Planks", sub="Geometri/Gizli")
    k.box("Duz_Cati", (1600, 2600, 360), (500, 800, 40), "MI_Env_Snow_Cap", sub="Geometri/Gizli")
    k.box("Baca_Cati", (1600, 2900, 560), (160, 160, 400), "MI_Env_Wall_Stone_Frost", sub="Geometri/Gizli")
    k.pickup("BigHealth", (1520, 2560, 420)); k.pickup("Belt", (1700, 2560, 420)); k.pickup("Shells", (1600, 2420, 420))
    k.secret("Gizli_Alan_Cati", (1600, 2560, 470), (220, 260, 110))

    # ---- D3: church yard with fountain and graveyard
    k.box("Kilise", (7000, 0, 900), (1400, 2400, 1800), "MI_Env_Wall_Stone_Frost", sub="Geometri/Kilise")
    k.box("Kilise_Kulesi", (6500, 0, 1900), (600, 600, 3800), "MI_Env_Wall_Stone_Frost", sub="Geometri/Kilise")
    k.box("Kilise_Kulesi_Kar", (6500, 0, 3810), (640, 640, 20), "MI_Env_Snow_Cap", sub="Geometri/Kilise")
    k.box("Kilise_Kar", (7000, 0, 1810), (1420, 2420, 20), "MI_Env_Snow_Cap", sub="Geometri/Kilise")
    k.box("Cesme_Havuz", (5300, 0, 60), (700, 700, 120), "MI_Env_Wall_Stone_Frost", sub="Geometri/Kilise")
    k.box("Cesme_Buz", (5300, 0, 122), (620, 620, 6), "MI_Env_Ice_Floor", sub="Geometri/Kilise")
    k.decor("T_Statue_Snow", (5300, 0, 125), 320, block=50)
    for i in range(12):
        gx, gy = 4600 + (i % 4) * 300, -3600 + (i // 4) * 330
        k.decor("T_Gravestone_Snow", (gx, gy, 0), 90, block=24)
    for s in (-1, 1):
        for x in (4600, 5600, 6200):
            lamp(k, x, s * 1500)
    scatter_city(k, 4300, 6100, 1200, 4500, 10)
    # secret 3 (D3): a cracked crypt wall behind the graves; only a blast opens it (an explosive crystal stands next to it)
    hollow(k, "Mahzen", 4800, 5600, -4800, -4300, 0, 520, "MI_Env_Wall_Stone_Frost", "MI_Env_Floor_Dark", opening=("N", 5200, 320, 400), sub="Geometri/Kilise")
    k.breakable("Catlak_Duvar_Mahzen", (5200, -4280, 200), (320, 40, 400), "MI_Env_Wall_Stone_Cracked", health=200, explosive=True)
    k.crystal((5560, -4120, 0))
    k.pickup("BigHealth", (5050, -4550, 40)); k.pickup("Cells", (5350, -4550, 40)); k.pickup("Belt", (5200, -4650, 40))
    k.secret("Gizli_Alan_Mahzen", (5200, -4550, 150), (350, 200, 120))
    k.light("Mahzen_Isik", (5200, -4550, 400), (1.0, 0.6, 0.3), 2000, 500)

    # ---- gameplay
    for x in (-6000, -3000, 1000, 2400, 5000, 6000):
        for s in (-1, 1):
            k.crystal((x, s * RNG.uniform(1200, 2000), 0))
    for name, loc in [("Shells", (-6500, 400, 40)), ("Bullets", (-5600, -400, 40)), ("Belt", (-3000, 300, 40)), ("Health", (-2000, -300, 40)),
                      ("Armor", (-4500, 400, 40)), ("Cells", (500, 0, 40)), ("Health", (2400, 300, 40)), ("Shells", (3300, -300, 40)),
                      ("BigArmor", (4800, 1000, 40)), ("Cells", (5800, -1200, 40)), ("Health", (6000, 800, 40)), ("Belt", (4700, -900, 40))]:
        k.pickup(name, loc)
    k.spawns("CISpawnS1", grid_points(-7400, -1300, -2800, 2800, 4, 3, skip=lambda x, y: x < -6000 and abs(y) < 1800))
    k.spawns("CISpawnS2", grid_points(-500, 3800, -2400, 2400, 4, 3, skip=lambda x, y: False))
    k.spawns("CISpawnS3", grid_points(4400, 6100, -3600, 3600, 3, 4))
    exit_portal = k.portal("Portal_Cikis", (6000, 0, 160), "MAP_05_Surlar", message="\u015eehir temizlendi! Portal surlara a\u00e7\u0131l\u0131yor.")
    d1 = k.director("Pazar_Yonetici", (-4500, 0, 300), "CISpawnS1", [
        "Kultist:8, Kosucu:6",
        "Bombaci:5, Kosucu:6, Kultist:6, PasRahibi:1",
        "PasDevi:1, Bombaci:6, Kultist:8, Kosucu:6, Yarasa:6",
    ], "PAZAR TEM\u0130ZLEND\u0130! Kap\u0131 a\u00e7\u0131ld\u0131.", radius=4000, auto=True, delay=8.0, max_alive=26, doors=[gates["G1"]])
    d2 = k.director("Sokak_Yonetici", (1600, 0, 300), "CISpawnS2", [
        "Kosucu:8, Bombaci:6, Kultist:6",
        "PasRahibi:2, Yarasa:8, Bombaci:6, Kosucu:6",
        "PasDevi:2, Kultist:10, Bombaci:8, Kosucu:6",
    ], "SOKAKLAR TEM\u0130ZLEND\u0130! Kilise kap\u0131s\u0131 a\u00e7\u0131ld\u0131.", radius=3500, max_alive=28, doors=[gates["G2"]])
    d3 = k.director("Kilise_Yonetici", (5600, 0, 300), "CISpawnS3", [
        "PasRahibi:3, Kultist:8, Bombaci:6, Yarasa:8",
        "PasDevi:2, PasRahibi:2, Bombaci:8, Kosucu:8",
        "PasDevi:3, PasRahibi:3, Bombaci:10, Kosucu:8, Kultist:8",
    ], "K\u0130L\u0130SE AVLUSU TEM\u0130ZLEND\u0130!", radius=3800, max_alive=30, portal=exit_portal)
    k.trigger("Tetik_Sokak", (-700, 0, 150), (250, 800, 150), d2, "DAR SOKAKLAR")
    k.trigger("Tetik_Kilise", (4300, 0, 150), (250, 800, 150), d3, "K\u0130L\u0130SE AVLUSU")
    k.nav((0, 0, 600), (8600, 5600, 1500))


# ================================================================== MAP 5: Donmus Surlar
def map05(k):
    k.atmosphere(0.014, (0.5, 0.6, 0.78), moon=(1.0, (0.7, 0.8, 1.0), -35.0, -60.0), exposure=(0.6, 2.0, 0.0), vignette=0.4,
                 snow={"flake_count": 1600, "wind": unreal.Vector(160.0, 60.0, 0.0)}, ambient="S_Amb_Wind", sky_light=(1.0, (0.5, 0.6, 0.85)))
    R_OUT, R_MOAT, R_IN = 7000.0, 5600.0, 4200.0   # outer wall, moat edge, inner wall (half sizes)
    WALK = 600.0
    MD = 300.0  # moat depth
    # ground only outside the moat (four strips) - the moat and the inner island are built separately
    E = R_OUT + 400
    k.slab("Zemin_G", -E, E, -E, -R_MOAT, 0, "MI_Env_Snow_Ground", thick=100)
    k.slab("Zemin_K", -E, E, R_MOAT, E, 0, "MI_Env_Snow_Ground", thick=100)
    k.slab("Zemin_B", -E, -R_MOAT, -R_MOAT, R_MOAT, 0, "MI_Env_Snow_Ground", thick=100)
    k.slab("Zemin_D", R_MOAT, E, -R_MOAT, R_MOAT, 0, "MI_Env_Snow_Ground", thick=100)
    # outer wall with a wall-walk (WALK high) on its inner side
    for s, axis in ((1, "x"), (-1, "x"), (1, "y"), (-1, "y")):
        if axis == "x":
            p0, p1 = (s * R_OUT, -R_OUT), (s * R_OUT, R_OUT)
            walk_c, walk_s = (s * (R_OUT - 250), 0, WALK - 20), (500, 2 * R_OUT, 40)
        else:
            p0, p1 = (-R_OUT, s * R_OUT), (R_OUT, s * R_OUT)
            walk_c, walk_s = (0, s * (R_OUT - 250), WALK - 20), (2 * R_OUT, 500, 40)
        k.wall(f"Dis_Sur_{axis}{s}", p0, p1, 0, 1300, "MI_Env_Wall_Stone_Frost", thick=300, cap="MI_Env_Snow_Cap")
        k.box(f"Sur_Yolu_{axis}{s}", walk_c, walk_s, "MI_Env_Wood_Planks", sub="Geometri/SurYolu")
        k.box(f"Sur_Yolu_Kar_{axis}{s}", (walk_c[0], walk_c[1], WALK + 2), (walk_s[0], walk_s[1], 6), "MI_Env_Snow_Cap", sub="Geometri/SurYolu")
    # corner towers with stair ramps to the wall-walk
    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        cx, cy = sx * (R_OUT - 500), sy * (R_OUT - 500)
        k.box(f"Kule_{i}", (cx, cy, 900), (1000, 1000, 1800), "MI_Env_Wall_Stone_Frost", sub="Geometri/Kuleler")
        k.box(f"Kule_Kar_{i}", (cx, cy, 1810), (1040, 1040, 20), "MI_Env_Snow_Cap", sub="Geometri/Kuleler")
        k.ramp(f"Kule_Rampa_{i}", (cx - sx * 1600, sy * (R_OUT - 250), 0), (cx - sx * 600, sy * (R_OUT - 250), WALK), 420, "MI_Env_Wood_Planks")
        k.decor("T_Torch_", (cx - sx * 520, cy - sy * 520, 420), 110, 3, light=4500, color=(1.0, 0.6, 0.3), radius=1100, flicker=0.4, stand=False)
    # frozen moat ring (MD deep, ice) around a raised inner island
    k.slab("Hendek_Buz", -R_MOAT, R_MOAT, -R_MOAT, R_MOAT, -MD, "MI_Env_Ice_Floor", thick=40)
    for sx in (-1, 1):
        k.box(f"Hendek_Kenar_x{sx}", (sx * (R_MOAT + 60), 0, -MD / 2), (120, 2 * R_MOAT + 240, MD), "MI_Env_Wall_Stone_Frost")
        k.box(f"Hendek_Kenar_y{sx}", (0, sx * (R_MOAT + 60), -MD / 2), (2 * R_MOAT, 120, MD), "MI_Env_Wall_Stone_Frost")
    IS = R_IN + 300
    k.box("Ic_Ada", (0, 0, -MD / 2), (2 * IS, 2 * IS, MD), "MI_Env_Cobble_Snow")
    # ramps run along the banks: down into the moat and up onto the island
    for i, (x, y0, y1, w) in enumerate(((R_MOAT - 250, 1500, 3200, 1), (-R_MOAT + 250, -1500, -3200, 1), (IS + 250, -3200, -1500, 1), (-IS - 250, 3200, 1500, 1))):
        k.ramp(f"Hendek_Rampa_{i}", (x, y0, -MD), (x, y1, 0), 420, "MI_Env_Wall_Stone_Frost")
    for i, (y, x0, x1) in enumerate(((R_MOAT - 250, -1500, -3200), (-R_MOAT + 250, 1500, 3200), (IS + 250, 3200, 1500), (-IS - 250, -3200, -1500))):
        k.ramp(f"Hendek_RampaY_{i}", (x0, y, -MD), (x1, y, 0), 420, "MI_Env_Wall_Stone_Frost")
    # inner keep wall with one gate and bridges over the moat
    gate = None
    for s, axis in ((1, "x"), (-1, "x"), (1, "y"), (-1, "y")):
        if axis == "x" and s == -1:
            k.wall("Ic_Sur_Bati_A", (-R_IN, -R_IN), (-R_IN, -450), 0, 1100, "MI_Env_Wall_Stone_Frost", thick=260, cap="MI_Env_Snow_Cap")
            k.wall("Ic_Sur_Bati_B", (-R_IN, 450), (-R_IN, R_IN), 0, 1100, "MI_Env_Wall_Stone_Frost", thick=260, cap="MI_Env_Snow_Cap")
            k.box("Ic_Sur_Lento", (-R_IN, 0, 950), (260, 900, 300), "MI_Env_Wall_Stone_Frost")
            gate = k.door("Ic_Kapi", (-R_IN, 0, 400), (160, 900, 800), "MI_Env_Wood_Planks", offset=(0, 0, 820))
            continue
        p0, p1 = ((s * R_IN, -R_IN), (s * R_IN, R_IN)) if axis == "x" else ((-R_IN, s * R_IN), (R_IN, s * R_IN))
        k.wall(f"Ic_Sur_{axis}{s}", p0, p1, 0, 1100, "MI_Env_Wall_Stone_Frost", thick=260, cap="MI_Env_Snow_Cap")
    BX = -(R_MOAT + IS) / 2
    k.box("Kopru_Bati", (BX, 0, -10), (R_MOAT - IS + 400, 600, 20), "MI_Env_Wood_Planks")
    for sy in (-1, 1):
        k.box(f"Kopru_Korkuluk_{sy}", (BX, sy * 290, 40), (R_MOAT - IS + 400, 20, 100), "MI_Env_Wood_Planks")
    k.start((-R_OUT + 800, -R_OUT + 1500, 120), 45)
    # outer ring props
    for i in range(30):
        a = RNG.uniform(0, 2 * math.pi)
        r = RNG.uniform(R_MOAT + 300, R_OUT - 700)
        x, y = math.cos(a) * r, math.sin(a) * r
        x = max(-R_OUT + 700, min(R_OUT - 700, x)); y = max(-R_OUT + 700, min(R_OUT - 700, y))
        name, size, block = RNG.choice([("T_Barrel_Snow", 70, 26), ("T_Crate_Snow", 80, 34), ("T_Pine_Snow", 330, 60), ("T_DeadTree_Snow", 320, 26)])
        k.decor(name, (x, y, 0), size, block=block)
    for i in range(16):
        a = 2 * math.pi * i / 16
        lamp(k, math.cos(a) * (R_MOAT + 600), math.sin(a) * (R_MOAT + 600))
    # inner keep: central donjon + yard props
    k.box("Donjon", (1200, 0, 1100), (1800, 1800, 2200), "MI_Env_Wall_Stone_Frost", sub="Geometri/Donjon")
    k.box("Donjon_Kar", (1200, 0, 2210), (1840, 1840, 20), "MI_Env_Snow_Cap", sub="Geometri/Donjon")
    for i, (x, y) in enumerate(((-2500, -2500), (-2500, 2500), (2800, 2800), (2800, -2800), (-1000, 0))):
        k.decor("T_Statue_Snow", (x, y, 0), 320, block=50)
    for x in (-3000, -1500, 0, 2800):
        for s in (-1, 1):
            lamp(k, x, s * 2000)
    # secret 1: a faint rune low on the outer bank of the moat opens a cellar under the west bridge (the bridge is its roof)
    cellar = k.door("Kopru_Alti_Kapi", (BX, -300, -MD + 115), (300, 40, 230), "MI_Env_Wall_Stone_Frost", offset=(0, 0, -250))
    k.rune("Hendek_Run", (-R_MOAT + 10, -2400, -MD + 150), [cellar], "K\u00f6pr\u00fcn\u00fcn alt\u0131nda bir kap\u0131 a\u00e7\u0131ld\u0131...", height=40)
    hollow(k, "Kopru_Alti", BX - 300, BX + 300, -280, 280, -MD, -60, "MI_Env_Wall_Stone_Frost", "MI_Env_Wood_Planks", opening=("S", BX, 300, 230))
    k.pickup("BigHealth", (BX - 120, 60, -MD + 40)); k.pickup("Belt", (BX + 120, 60, -MD + 40))
    k.secret("Gizli_Alan_Kopru", (BX, 60, -MD + 120), (260, 180, 100))
    k.light("Kopru_Alti_Isik", (BX, 60, -120), (1.0, 0.7, 0.4), 1800, 450)
    # secret 2: two runes high on the courtyard faces of the two eastern towers must both be lit -> vault under the east wall-walk
    hollow(k, "Kasa", R_OUT - 900, R_OUT - 300, -300, 300, 0, 450, "MI_Env_Wall_Stone", "MI_Env_Wood_Planks", opening=("W", 0, 400, 400))
    vault = k.door("Kasa_Kapi", (R_OUT - 920, 0, 200), (40, 400, 400), "MI_Env_Wall_Stone_Frost", offset=(0, 0, -420))
    msg = "\u0130ki r\u00fcn de yand\u0131! Do\u011fu surunun alt\u0131ndaki kasa a\u00e7\u0131ld\u0131."
    r1 = k.rune("Kule_Run_KD", (R_OUT - 1010, R_OUT - 500, 1500), [vault], msg)
    r2 = k.rune("Kule_Run_GD", (R_OUT - 1010, -R_OUT + 500, 1500), [vault], msg)
    r1.set_editor_property("group", [r1, r2]); r2.set_editor_property("group", [r1, r2])
    k.pickup("BigArmor", (R_OUT - 600, -120, 40)); k.pickup("Cells", (R_OUT - 600, 120, 40)); k.pickup("Shells", (R_OUT - 450, 0, 40))
    k.secret("Gizli_Alan_Kasa", (R_OUT - 600, 0, 150), (260, 260, 120))
    # secret 3: from the north wall-walk, a jump onto a ledge of the NW tower
    k.box("Kule_Cikinti", (-R_OUT + 1150, R_OUT - 250, WALK + 160), (300, 400, 40), "MI_Env_Wood_Planks", sub="Geometri/Gizli")
    k.box("Kule_Cikinti_Sandik", (-R_OUT + 1500, R_OUT - 250, WALK + 60), (120, 120, 120), "MI_Env_Wood_Planks", sub="Geometri/Gizli")
    k.pickup("BigHealth", (-R_OUT + 1150, R_OUT - 250, WALK + 220))
    k.secret("Gizli_Alan_Cikinti", (-R_OUT + 1150, R_OUT - 250, WALK + 260), (150, 200, 100))
    # gameplay
    for a in range(10):
        ang = 2 * math.pi * a / 10 + 0.3
        k.crystal((math.cos(ang) * (R_MOAT + 700), math.sin(ang) * (R_MOAT + 700), 0))
        k.crystal((math.cos(ang) * 2600, math.sin(ang) * 2600, 0))
    for name, loc in [("Shells", (-R_OUT + 900, -R_OUT + 1800, 40)), ("Bullets", (0, R_OUT - 900, 40)), ("Belt", (R_OUT - 1200, 2000, 40)),
                      ("Health", (2000, -R_OUT + 900, 40)), ("Cells", (-R_OUT + 900, 2000, 40)), ("Armor", (R_OUT - 250, -3000, WALK + 40)),
                      ("Health", (-3000, R_OUT - 250, WALK + 40)), ("BigArmor", (-2500, 0, 40)), ("Cells", (2800, 1000, 40)), ("Health", (-1500, -2000, 40))]:
        k.pickup(name, loc)
    outer = [(math.cos(2 * math.pi * i / 16) * (R_MOAT + 650), math.sin(2 * math.pi * i / 16) * (R_MOAT + 650), 120) for i in range(16)]
    outer += [(s * (R_OUT - 250), y, WALK + 120) for s in (-1, 1) for y in (-4000, 0, 4000)]
    k.spawns("CISpawnW1", outer)
    k.spawns("CISpawnW2", ring_points(0, 0, 2800, 14) + ring_points(0, 0, 1700, 6, start=0.4))
    exit_portal = k.portal("Portal_Cikis", (-200, 0, 160), "MAP_06_Meydan", message="Kale avlusu d\u00fc\u015ft\u00fc! Portal meydana a\u00e7\u0131l\u0131yor.")
    d1 = k.director("Dis_Halka", (0, R_MOAT + 650, 300), "CISpawnW1", [
        "Kultist:10, Kosucu:8, Yarasa:6",
        "Bombaci:8, PasRahibi:2, Kultist:8, Kosucu:8",
        "PasDevi:2, Bombaci:8, Yarasa:10, Kultist:8, Kosucu:6",
    ], "SURLAR TEM\u0130ZLEND\u0130! \u0130\u00e7 kap\u0131 a\u00e7\u0131ld\u0131.", radius=9000, auto=True, delay=8.0, max_alive=30, doors=[gate])
    d2 = k.director("Ic_Avlu", (0, -2000, 300), "CISpawnW2", [
        "PasRahibi:3, Kosucu:10, Bombaci:8",
        "PasDevi:3, Kultist:10, Yarasa:10, Bombaci:6",
        "PasDevi:3, PasRahibi:4, Bombaci:10, Kosucu:10",
    ], "\u0130\u00c7 AVLU D\u00dc\u015eT\u00dc!", radius=4200, max_alive=30, portal=exit_portal)
    k.trigger("Tetik_Ic", (-R_IN + 500, 0, 150), (300, 900, 200), d2, "\u0130\u00c7 AVLU")
    k.slab("Kapi_Esigi", -R_IN - 300, -R_IN + 300, -450, 450, 2, "MI_Env_Cobble_Snow", thick=4)
    k.nav((0, 0, 400), (R_OUT + 300, R_OUT + 300, 1200))


# ================================================================== MAP 6: Kraliyet Meydani (boss: Kar Kolosu)
def map06(k):
    k.atmosphere(0.010, (0.6, 0.68, 0.85), moon=(1.3, (0.75, 0.82, 1.0), -45.0, 120.0), exposure=(0.6, 2.0, 0.0), vignette=0.35,
                 snow={"flake_count": 2000, "fall_speed": 210.0}, ambient="S_Amb_Wind", sky_light=(1.2, (0.55, 0.65, 0.9)))
    H = 6500.0
    k.slab("Zemin", -H - 400, H + 400, -H - 400, H + 400, 0, "MI_Env_Snow_Ground", thick=100)
    k.slab("Meydan_Tas", -4500, 4500, -4500, 4500, 4, "MI_Env_Cobble_Snow", thick=8)
    for s, axis in ((1, "x"), (-1, "x"), (1, "y"), (-1, "y")):
        p0, p1 = ((s * H, -H), (s * H, H)) if axis == "x" else ((-H, s * H), (H, s * H))
        k.wall(f"Sinir_{axis}{s}", p0, p1, 0, 1600, "MI_Env_Wall_Stone_Frost", thick=300, cap="MI_Env_Snow_Cap")
    # palace facade on the north side with a grand stair
    k.box("Saray", (H - 900, 0, 1300), (1600, 6000, 2600), "MI_Env_Wall_Stone_Frost", sub="Geometri/Saray")
    k.box("Saray_Kar", (H - 900, 0, 2610), (1640, 6040, 20), "MI_Env_Snow_Cap", sub="Geometri/Saray")
    for i, y in enumerate((-2400, -1200, 1200, 2400)):
        k.box(f"Saray_Sutun_{i}", (H - 1800, y, 700), (220, 220, 1400), "MI_Env_Wall_Stone", sub="Geometri/Saray")
    k.box("Saray_Balkon", (H - 1900, 0, 1420), (400, 5400, 40), "MI_Env_Wood_Planks", sub="Geometri/Saray")
    k.stairs("Saray_Merdiven", (H - 3400, 0, 0), (H - 2100, 0, 400), 1800, "MI_Env_Wall_Stone_Frost", steps=10)
    k.box("Saray_Teras", (H - 1950, 0, 380), (300, 2400, 40), "MI_Env_Wall_Stone_Frost")
    for y in (-900, 900):
        k.decor("T_BannerKing", (H - 1710, y, 600), 300, stand=False)
    # side colonnades
    for s in (-1, 1):
        for i in range(9):
            x = -4000 + i * 1000
            k.box(f"Revak_{s}_{i}", (x, s * 4800, 600), (220, 220, 1200), "MI_Env_Wall_Stone_Frost", sub="Geometri/Revak")
        k.box(f"Revak_Cati_{s}", (0, s * 5200, 1230), (9000, 1100, 60), "MI_Env_Wall_Stone_Frost", sub="Geometri/Revak")
        k.box(f"Revak_Cati_Kar_{s}", (0, s * 5200, 1265), (9020, 1120, 12), "MI_Env_Snow_Cap", sub="Geometri/Revak")
    # four frozen fountains with statues + big centre fountain
    for i, (x, y) in enumerate(((-2500, -2500), (-2500, 2500), (1500, -2500), (1500, 2500))):
        k.box(f"Cesme_{i}", (x, y, 60), (600, 600, 120), "MI_Env_Wall_Stone_Frost", sub="Geometri/Cesme")
        k.box(f"Cesme_Buz_{i}", (x, y, 122), (520, 520, 6), "MI_Env_Ice_Floor", sub="Geometri/Cesme")
        k.decor("T_Statue_Snow", (x, y, 125), 300, block=45)
    k.box("Merkez_Cesme", (-500, 0, 100), (1200, 1200, 200), "MI_Env_Wall_Stone_Frost", sub="Geometri/Cesme")
    k.box("Merkez_Cesme_Buz", (-500, 0, 202), (1100, 1100, 6), "MI_Env_Ice_Floor", sub="Geometri/Cesme")
    k.decor("T_IcePillar", (-500, 0, 205), 500, light=12000, color=(0.6, 0.9, 1.0), radius=2500, flicker=0.05, block=60)
    for x in (-4000, -2000, 0, 2000, 4000):
        for s in (-1, 1):
            lamp(k, x, s * 3800)
    scatter_city(k, -6000, -4800, -6000, 6000, 12)
    k.start((-H + 600, 0, 120), 0)
    # secret 1: a guard house against the palace; a banner hides the cracked front wall (bullets break it, 400 hp)
    hollow(k, "Muhafiz_Evi", H - 2500, H - 1700, 1700, 2300, 0, 520, "MI_Env_Wall_Stone_Frost", "MI_Env_Wood_Planks", opening=("W", 2000, 340, 420))
    k.box("Muhafiz_Evi_Kar", (H - 2100, 2000, 580), (900, 700, 20), "MI_Env_Snow_Cap", sub="Geometri/Gizli")
    k.breakable("Saray_Catlak", (H - 2520, 2000, 210), (40, 340, 420), "MI_Env_Wall_Stone_Cracked", health=400, explosive=False)
    k.decor("T_BannerKing", (H - 2560, 2000, 520), 260, stand=False)
    k.pickup("BigArmor", (H - 2100, 1880, 40)); k.pickup("Cells", (H - 2100, 2120, 40))
    k.secret("Gizli_Alan_Saray", (H - 2100, 2000, 150), (300, 250, 120))
    k.light("Muhafiz_Isik", (H - 2100, 2000, 420), (1.0, 0.7, 0.4), 2000, 500)
    # secret 2: a rune under the north colonnade roof opens a loggia on the palace balcony for 10 s; a stair of crates leads up
    loggia = k.door("Loca_Kapi", (H - 1850 - 100, -2320, 1650), (300, 40, 420), "MI_Env_Wall_Stone_Frost", offset=(0, 0, -440))
    k.rune("Revak_Run", (4300, 4800 - 140, 1150), [loggia], "Saray balkonunda bir loca a\u00e7\u0131ld\u0131...", height=44)
    hollow(k, "Loca", H - 2400, H - 1800, -2300, -1700, 1440, 1900, "MI_Env_Wall_Stone", "MI_Env_Wood_Planks", opening=("S", H - 1950, 300, 420))
    for i in range(11):
        k.box(f"Balkon_Basamak_{i}", (H - 2050, -4700 + i * 170, 70 * (i + 1)), (300, 180, 140 * (i + 1)), "MI_Env_Wall_Stone_Frost", sub="Geometri/Gizli")
    k.pickup("BigHealth", (H - 2100, -2100, 1480)); k.pickup("Belt", (H - 2100, -1900, 1480))
    k.secret("Gizli_Alan_Balkon", (H - 2100, -2000, 1560), (220, 220, 110))
    # gameplay
    for i in range(14):
        a = 2 * math.pi * i / 14
        k.crystal((math.cos(a) * 3300 - 300, math.sin(a) * 3300, 0))
    for name, loc in [("Shells", (-5000, -1500, 40)), ("Bullets", (-5000, 1500, 40)), ("Belt", (-3000, 0, 40)), ("Cells", (0, -3500, 40)),
                      ("Cells", (0, 3500, 40)), ("BigArmor", (-2500, 0, 40)), ("Health", (2500, -1000, 40)), ("Health", (2500, 1000, 40)),
                      ("BigHealth", (-4000, -4000, 40)), ("BigHealth", (-4000, 4000, 40)), ("Armor", (3000, 0, 40))]:
        k.pickup(name, loc)
    k.spawns("CISpawnM", ring_points(-300, 0, 4200, 18) + ring_points(-300, 0, 2400, 10, start=0.3))
    boss_point = k.target("Kolos_Dogma", (H - 2800, 0, 500), 180)
    exit_portal = k.portal("Portal_Cikis", (-500, 0, 380), "MAP_07_Mahzen", message="KAR KOLOSU YIKILDI! Portal mahzenlere iniyor.")
    k.director("Meydan_Yonetici", (-300, 0, 300), "CISpawnM", [
        "Kultist:12, Kosucu:10, Bombaci:6",
        "PasRahibi:3, Bombaci:10, Yarasa:10, Kosucu:8",
        "PasDevi:3, PasRahibi:3, Bombaci:10, Kultist:10",
        "Kolos:1, Kosucu:6, Bombaci:6",
    ], "KAR KOLOSU YIKILDI!", radius=6500, auto=True, delay=8.0, max_alive=30, portal=exit_portal, boss_point=boss_point, resupply=8)
    k.nav((0, 0, 700), (H + 300, H + 300, 1500))


# ================================================================== dark maps
def dark_atmo(k, ambient="S_Amb_Dark", fog=0.016, fog_col=(0.07, 0.06, 0.11), exposure=(-1.0, 0.7, 1.5)):
    # dark, but readable: brighter auto exposure and a stronger sky light than v0.9 (maps 7-9)
    k.atmosphere(fog, fog_col, moon=None, exposure=exposure, vignette=0.5, ambient=ambient, saturation=0.9, sky_light=(1.0, (0.45, 0.42, 0.65)))


def torch(k, x, y, z, violet=False, power=5000):
    return k.decor("T_TorchV_" if violet else "T_Torch_", (x, y, z), 110, 3, light=power, color=(0.65, 0.35, 1.0) if violet else (1.0, 0.55, 0.25),
                   radius=1000, flicker=0.5, stand=False, frame_time=0.09)


def corridor(k, label, p0, p1, width, height, floor="MI_Env_Floor_Dark", wall="MI_Env_Wall_DarkBrick", ceil=True, torches=True, violet=False):
    """Straight corridor along x or y between p0 and p1 (x, y), floor at z=0."""
    x0, y0 = p0; x1, y1 = p1
    if abs(x1 - x0) >= abs(y1 - y0):
        xa, xb = min(x0, x1), max(x0, x1)
        k.slab(f"{label}_Zemin", xa, xb, y0 - width / 2, y0 + width / 2, 0, floor)
        for s in (-1, 1):
            k.wall(f"{label}_Duvar{s}", (xa, y0 + s * (width / 2 + 30)), (xb, y0 + s * (width / 2 + 30)), 0, height, wall)
        if ceil:
            k.slab(f"{label}_Tavan", xa, xb, y0 - width / 2 - 60, y0 + width / 2 + 60, height + 40, "MI_Env_Wall_DarkBrick")
        if torches:
            for x in range(int(xa) + 400, int(xb), 900):
                torch(k, x, y0 + width / 2 - 10, height * 0.6, violet)
    else:
        ya, yb = min(y0, y1), max(y0, y1)
        k.slab(f"{label}_Zemin", x0 - width / 2, x0 + width / 2, ya, yb, 0, floor)
        for s in (-1, 1):
            k.wall(f"{label}_Duvar{s}", (x0 + s * (width / 2 + 30), ya), (x0 + s * (width / 2 + 30), yb), 0, height, wall)
        if ceil:
            k.slab(f"{label}_Tavan", x0 - width / 2 - 60, x0 + width / 2 + 60, ya, yb, height + 40, "MI_Env_Wall_DarkBrick")
        if torches:
            for y in range(int(ya) + 400, int(yb), 900):
                torch(k, x0 + width / 2 - 10, y, height * 0.6, violet)


def room(k, label, cx, cy, w, d, h, floor="MI_Env_Floor_Bone", wall="MI_Env_Wall_Catacomb", doors=(), ceil=True):
    """Closed room with openings: doors = list of (side, offset, width) where side in N,S,E,W."""
    k.slab(f"{label}_Zemin", cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, 0, floor)
    k.light(f"{label}_Isik", (cx, cy, h * 0.75), (0.75, 0.6, 1.0), 2500 + w * d / 4000.0, max(w, d) * 0.9)
    if ceil:
        k.slab(f"{label}_Tavan", cx - w / 2 - 60, cx + w / 2 + 60, cy - d / 2 - 60, cy + d / 2 + 60, h + 40, "MI_Env_Wall_DarkBrick")
    sides = {"N": ((cx - w / 2, cy + d / 2), (cx + w / 2, cy + d / 2)), "S": ((cx - w / 2, cy - d / 2), (cx + w / 2, cy - d / 2)),
             "E": ((cx + w / 2, cy - d / 2), (cx + w / 2, cy + d / 2)), "W": ((cx - w / 2, cy - d / 2), (cx - w / 2, cy + d / 2))}
    for side, (a, b) in sides.items():
        holes = sorted([(off, wd) for s, off, wd in doors if s == side])
        horizontal = side in ("N", "S")
        L = (b[0] - a[0]) if horizontal else (b[1] - a[1])
        cur = 0.0
        segs = []
        for off, wd in holes:
            c = L / 2 + off
            segs.append((cur, c - wd / 2))
            cur = c + wd / 2
            # lintel over the opening
            mid = (a[0] + c, a[1]) if horizontal else (a[0], a[1] + c)
            k.box(f"{label}_{side}_Lento", (mid[0], mid[1], (h + 400) / 2 + 0), ((wd if horizontal else 60), (60 if horizontal else wd), h - 400), wall)
        segs.append((cur, L))
        for i, (s0, s1) in enumerate(segs):
            if s1 - s0 < 5:
                continue
            p0 = (a[0] + s0, a[1]) if horizontal else (a[0], a[1] + s0)
            p1 = (a[0] + s1, a[1]) if horizontal else (a[0], a[1] + s1)
            k.wall(f"{label}_{side}{i}", p0, p1, 0, h, wall)


def map07(k):
    dark_atmo(k)
    k.start((-9000, 0, 120), 0)
    # entry -> corridor -> ossuary (arena 1) -> corridor -> hub -> north: crypt (arena 2) -> hub south gate -> burial chamber (arena 3)
    room(k, "Giris", -9000, 0, 1400, 1400, 600, doors=[("E", 0, 500)])
    corridor(k, "Koridor_1", (-8300, 0), (-6000, 0), 500, 500)
    room(k, "Kemiklik", -4500, 0, 3000, 3000, 900, doors=[("W", 0, 500), ("E", 0, 500)])
    for i in range(10):
        k.decor("T_BonePile", (-5800 + (i % 5) * 600, -1200 + (i // 5) * 2400, 0), 140)
    for x in (-5600, -3400):
        for y in (-1000, 1000):
            k.box(f"Kemiklik_Sutun_{x}_{y}", (x, y, 450), (260, 260, 900), "MI_Env_Wall_Catacomb")
            torch(k, x + 140, y, 500, violet=(x > -4500))
    k.decor("T_Cage", (-4500, 600, 520), 200, stand=False)
    k.decor("T_Cage", (-4500, -600, 560), 200, stand=False)
    corridor(k, "Koridor_2", (-3000, 0), (-1000, 0), 500, 500, violet=True)
    # hub: W from the ossuary, N to the crypt, S to the burial chamber, E = cracked wall (secret 1)
    room(k, "Merkez", 0, 0, 2000, 2000, 800, floor="MI_Env_Floor_Dark", wall="MI_Env_Wall_DarkBrick",
         doors=[("W", 0, 500), ("N", 0, 500), ("S", 0, 600), ("E", 0, 400)])
    k.decor("T_AltarDark_", (0, 0, 0), 240, 3, light=5000, color=(0.6, 0.3, 1.0), radius=1400, flicker=0.3, block=80)
    corridor(k, "Koridor_3", (0, 1000), (0, 2700), 500, 500)
    room(k, "Kripta", 0, 4000, 3000, 2600, 1000, floor="MI_Env_Floor_Dark", wall="MI_Env_Wall_DarkBrick", doors=[("S", 0, 500), ("E", 0, 500)])
    for i in range(8):
        k.decor("T_Coffin", (-1000 + (i % 4) * 650, 3200 + (i // 4) * 1600, 0), 160)
    for x in (-1000, 1000):
        k.decor("T_Candelabra_", (x, 4000, 0), 180, 3, light=4000, color=(1.0, 0.6, 0.3), radius=1100, flicker=0.5, frame_time=0.1, block=20)
    corridor(k, "Koridor_4", (0, -1000), (0, -3000), 600, 600, violet=True)
    room(k, "Gomu_Odasi", 0, -5000, 4000, 4000, 1200, floor="MI_Env_Floor_Bone", wall="MI_Env_Wall_Catacomb", doors=[("N", 0, 600)])
    for i, (x, y) in enumerate(((-1200, -3800), (1200, -3800), (-1200, -6200), (1200, -6200))):
        k.box(f"Gomu_Sutun_{i}", (x, y, 600), (300, 300, 1200), "MI_Env_Wall_Catacomb")
        k.decor("T_SkullTorch_", (x + 160, y, 0), 160, 3, light=4500, color=(0.65, 0.35, 1.0), radius=1300, flicker=0.5, frame_time=0.09)
    k.decor("T_AltarDark_", (0, -6500, 0), 260, 3, light=6000, color=(0.6, 0.3, 1.0), radius=1500, flicker=0.3, block=80)
    for i in range(8):
        k.decor("T_Mushroom_", (RNG.uniform(-1700, 1700), RNG.uniform(-6700, -3300), 0), 70, 2, light=800, color=(0.3, 1.0, 0.85), radius=400,
                flicker=0.05, frame_time=0.6)
    # secret 1: the hub's east opening is bricked up with a cracked wall (bullets work, 300 hp); a hidden ossuary behind
    k.breakable("Kemik_Duvar_Catlak", (1030, 0, 200), (60, 400, 400), "MI_Env_Wall_DarkBrick_Cracked", health=300)
    room(k, "Gizli_Kemiklik", 1550, 0, 900, 800, 500, doors=[("W", 0, 400)])
    k.slab("Gizli_Kemiklik_Esik", 990, 1110, -220, 220, 0, "MI_Env_Floor_Dark")
    k.pickup("BigHealth", (1650, -150, 40)); k.pickup("Belt", (1650, 150, 40)); k.pickup("Cells", (1800, 0, 40))
    k.secret("Gizli_Alan_Kemik", (1600, 0, 150), (350, 300, 120))
    k.decor("T_Candelabra_", (1850, 250, 0), 150, 3, light=2500, color=(1.0, 0.6, 0.3), radius=700, flicker=0.5, frame_time=0.1)
    # secret 2: three hidden runes in the crypt (one behind a coffin, one high on a wall, one in a ceiling corner) -> sarcophagus vault (E)
    vault = k.door("Lahit_Kapi", (1500, 4000, 250), (60, 500, 500), "MI_Env_Wall_DarkBrick", offset=(0, 0, -520))
    msg = "Üç rün yandı! Lahit odası açıldı."
    rs = [k.rune("Kripta_Run_1", (-1050, 3330, 50), [vault], msg, height=36),
          k.rune("Kripta_Run_2", (-1460, 5100, 820), [vault], msg, height=36),
          k.rune("Kripta_Run_3", (1440, 5240, 960), [vault], msg, height=36)]
    for r in rs:
        r.set_editor_property("group", rs)
    room(k, "Lahit_Odasi", 2100, 4000, 1100, 900, 700, floor="MI_Env_Floor_Dark", wall="MI_Env_Wall_DarkBrick", doors=[("W", 0, 500)])
    k.slab("Lahit_Esik", 1480, 1570, 3740, 4260, 0, "MI_Env_Floor_Dark")
    k.pickup("BigArmor", (2200, 3850, 40)); k.pickup("BigHealth", (2200, 4150, 40)); k.pickup("Shells", (2400, 4000, 40))
    k.secret("Gizli_Alan_Lahit", (2150, 4000, 150), (400, 350, 120))
    k.decor("T_SkullTorch_", (2500, 4000, 0), 140, 3, light=3000, color=(0.65, 0.35, 1.0), radius=800, flicker=0.5, frame_time=0.09)
    # gameplay
    for name, loc in [("Shells", (-9200, 300, 40)), ("Bullets", (-8800, -300, 40)), ("Health", (-6500, 0, 40)), ("Belt", (-4500, 1200, 40)),
                      ("Cells", (-1800, 0, 40)), ("Armor", (600, 600, 40)), ("Health", (0, 2000, 40)), ("Cells", (0, -2000, 40)),
                      ("BigArmor", (-1600, -6600, 40)), ("Shells", (1600, -6600, 40)), ("Health", (-600, -600, 40))]:
        k.pickup(name, loc)
    for loc in ((-5000, -1300, 0), (-4000, 1300, 0), (-800, 3300, 0), (900, 4700, 0), (-1000, -5000, 0), (1000, -4600, 0)):
        k.crystal(loc)
    k.spawns("CISpawnC1", ring_points(-4500, 0, 1200, 10))
    k.spawns("CISpawnC2", grid_points(-1300, 1300, 3000, 5100, 4, 3))
    k.spawns("CISpawnC3", ring_points(0, -5000, 1500, 12) + [(0, -5000, 120)])
    gate1 = k.door("Kemiklik_Kapi", (-3000, 0, 250), (60, 500, 500), "MI_Env_Metal_Rust", offset=(0, 0, 520))
    gate2 = k.door("Kripta_Kapi", (0, 2700, 300), (500, 60, 600), "MI_Env_Metal_Rust", offset=(0, 0, 620))
    gate3 = k.door("Gomu_Kapi", (0, -1000, 300), (600, 60, 600), "MI_Env_Metal_Rust", offset=(0, 0, 620))
    exit_portal = k.portal("Portal_Cikis", (0, -5000, 160), "MAP_08_Sarnic", message="Mezar odası sustu. Portal sarnıca iniyor.")
    d1 = k.director("Kemiklik_Yonetici", (-4500, 0, 300), "CISpawnC1", [
        "Kultist:6, Kosucu:6",
        "Golge:4, Kultist:6, Bombaci:4",
        "Golge:6, PasRahibi:2, Kosucu:8",
    ], "KEMİKLİK TEMİZLENDİ! Kapı açıldı.", radius=1700, max_alive=20, doors=[gate1, gate2], half_height=800)
    d2 = k.director("Kripta_Yonetici", (0, 4000, 300), "CISpawnC2", [
        "Golge:6, Yarasa:8, Kultist:6",
        "PasDevi:1, Golge:6, Bombaci:6",
        "PasRahibi:3, Golge:8, Kosucu:8",
    ], "KRİPTA TEMİZLENDİ! Güneydeki kapı açıldı.", radius=1600, max_alive=22, doors=[gate3], half_height=800)
    d3 = k.director("Gomu_Yonetici", (0, -5000, 300), "CISpawnC3", [
        "Golge:8, Kultist:8, Yarasa:8",
        "PasDevi:2, Golge:8, Bombaci:8",
        "PasDevi:2, PasRahibi:3, Golge:10, Kosucu:8",
    ], "GÖMÜ ODASI SUSTU!", radius=2200, max_alive=26, portal=exit_portal, half_height=800)
    k.trigger("Tetik_Kemiklik", (-5700, 0, 150), (200, 400, 200), d1, "KEMİKLİK  ·  Gölgelere dikkat: yanına ışınlanırlar!")
    k.trigger("Tetik_Kripta", (0, 2900, 150), (400, 200, 200), d2, "KRİPTA")
    k.trigger("Tetik_Gomu", (0, -3200, 150), (400, 200, 200), d3, "GÖMÜ ODASI")
    k.nav((-3500, -1000, 500), (6500, 6500, 1000))


def map08(k):
    dark_atmo(k, fog=0.014, fog_col=(0.05, 0.08, 0.1), exposure=(-0.3, 0.7, 1.6))
    for gx in range(-4500, 4600, 3000):
        for gy in range(-4500, 4600, 3000):
            k.light(f"Sarnic_Isik_{gx}_{gy}", (gx, gy, 1100), (0.45, 0.65, 0.95), 16000, 3200)
    for gx in range(-6000, 6001, 1500):  # low fill along the walkways so the floor reads
        k.light(f"Yol_Isik_{gx}", (gx, 0, 350), (0.35, 0.8, 0.85), 3500, 1200)
        k.light(f"Yol_IsikY_{gx}", (0, gx, 350), (0.35, 0.8, 0.85), 3500, 1200)
    W, Dp = 6000.0, 400.0   # half size, water depth
    k.start((-W + 600, 0, 120), 0)
    # the cistern: black water below, stone walkways and pillar grid
    k.slab("Su", -W - 200, W + 200, -W - 200, W + 200, -Dp, "MI_Env_Water_Black", thick=60)
    for sg, axis in ((1, "x"), (1, "y"), (-1, "y")):
        p0, p1 = ((sg * W, -W), (sg * W, W)) if axis == "x" else ((-W, sg * W), (W, sg * W))
        k.wall(f"Sarnic_Duvar_{axis}{sg}", p0, p1, -Dp, 1600, "MI_Env_Wall_DarkBrick", thick=300)
    wall_gap(k, "Sarnic_Duvar_Bati", (-W, -W), (-W, W), -Dp, 1600, "MI_Env_Wall_DarkBrick", 300, W + 3000, 440, 330)
    k.slab("Tavan", -W, W, -W, W, 1640, "MI_Env_Wall_DarkBrick", thick=80)
    for i in range(-5, 6):
        for j in range(-5, 6):
            if (i + j) % 2 == 0:
                k.box(f"Sutun_{i}_{j}", (i * 1000, j * 1000, (1600 - Dp) / 2), (220, 220, 1600 + Dp), "MI_Env_Wall_DarkBrick", sub="Geometri/Sutunlar")
    # walkways (z = 0): a ring and a cross; the water is shallow but slow - and enemies spawn on walkways
    for label, (x0, x1, y0, y1) in (("Halka_G", (-W, W, -W, -W + 700)), ("Halka_K", (-W, W, W - 700, W)), ("Halka_B", (-W, -W + 700, -W, W)),
                                     ("Halka_D", (W - 700, W, -W, W)), ("Hac_X", (-W, W, -300, 300)), ("Hac_Y", (-300, 300, -W, W))):
        k.slab(f"Yol_{label}", x0, x1, y0, y1, 0, "MI_Env_Floor_Dark", thick=40)
    k.box("Ada", (0, 0, -20), (2400, 2400, 40), "MI_Env_Floor_Bone")
    for i in range(4):
        a = math.radians(45 + 90 * i)
        k.stairs(f"Su_Basamak_{i}", (math.cos(a) * 1800, math.sin(a) * 1800, -Dp), (math.cos(a) * 1400, math.sin(a) * 1400, 0), 500, "MI_Env_Wall_DarkBrick", steps=8)
    for x in range(-5500, 5600, 1000):
        for y in (-W + 350, W - 350):
            torch(k, x, y + (-330 if y > 0 else 330), 400, violet=(x // 1000) % 2 == 0)
    for i in range(16):
        k.decor("T_Mushroom_", (RNG.uniform(-W + 200, W - 200), RNG.uniform(-W + 200, W - 200), -Dp + 30), 70, 2, light=700, color=(0.3, 1.0, 0.85), radius=500, flicker=0.05, frame_time=0.6)
    k.decor("T_AltarDark_", (0, 0, 0), 260, 3, light=7000, color=(0.6, 0.3, 1.0), radius=2200, flicker=0.3, block=80)
    for i in range(8):
        k.decor("T_Chains", (RNG.uniform(-W, W), RNG.uniform(-W, W), 1000), 400, stand=False)
    # secret 1: a rune under the west walkway (see it from the water) opens a grate in the west wall
    grate = k.door("Izgara", (-W, 3000, -Dp + 165), (300, 440, 330), "MI_Env_Metal_Rust", offset=(0, 0, 350))
    k.rune("Yol_Alti_Run", (-W + 350, 0, -60), [grate], "Su seviyesinde bir \u0131zgara kalkt\u0131...")
    hollow(k, "Izgara_Odasi", -W - 800, -W - 150, 2650, 3350, -Dp, -Dp + 400, "MI_Env_Wall_DarkBrick", "MI_Env_Floor_Dark", opening=("E", 3000, 440, 330))
    k.pickup("BigHealth", (-W - 450, 2850, -Dp + 40)); k.pickup("Cells", (-W - 450, 3150, -Dp + 40))
    k.secret("Gizli_Alan_Izgara", (-W - 450, 3000, -Dp + 150), (280, 300, 120))
    k.light("Izgara_Isik", (-W - 450, 3000, -Dp + 300), (0.3, 1.0, 0.85), 1500, 500)
    # secret 2: pillar-top route (crate -> broken pillar stubs -> high alcove in the north wall)
    for i, (x, h) in enumerate(((2000, 150), (2400, 290), (2800, 430), (3200, 570), (3600, 700))):
        k.box(f"Kirik_Sutun_{i}", (x, W - 1000, (h - Dp) / 2), (180, 180, h + Dp), "MI_Env_Wall_DarkBrick", sub="Geometri/Gizli")
    k.box("Yuksek_Oyuk", (4000, W - 300, 720), (500, 600, 40), "MI_Env_Floor_Dark", sub="Geometri/Gizli")
    k.box("Yuksek_Oyuk_Kopru", (3800, W - 650, 700), (300, 200, 30), "MI_Env_Floor_Dark", sub="Geometri/Gizli")
    k.pickup("BigArmor", (4000, W - 300, 780)); k.pickup("Belt", (4150, W - 300, 780))
    k.secret("Gizli_Alan_Oyuk", (4000, W - 300, 830), (220, 260, 100))
    torch(k, 4000, W - 40, 950, violet=True)
    # gameplay
    for name, loc in [("Shells", (-W + 400, -400, 40)), ("Bullets", (-W + 400, 400, 40)), ("Health", (-3000, 0, 40)), ("Belt", (0, -3000, 40)),
                      ("Cells", (0, 3000, 40)), ("Armor", (3000, 0, 40)), ("BigArmor", (W - 350, -W + 350, 40)), ("Health", (W - 350, W - 350, 40)),
                      ("Cells", (-W + 350, -W + 350, 40)), ("BigHealth", (800, 800, 40))]:
        k.pickup(name, loc)
    for loc in ((-3000, -W + 350, 0), (3000, W - 350, 0), (W - 350, 3000, 0), (-W + 350, -3000, 0), (-600, 600, 0), (600, -600, 0)):
        k.crystal(loc)
    walk_pts = [(x, y, 120) for x in (-4500, -2500, 2500, 4500) for y in (-W + 350, W - 350)] + [(x, 0, 120) for x in (-4000, -2000, 2000, 4000)] + \
               [(0, y, 120) for y in (-4000, -2000, 2000, 4000)] + [(s * (W - 350), y, 120) for s in (-1, 1) for y in (-3000, 3000)]
    k.spawns("CISpawnK", walk_pts)
    exit_portal = k.portal("Portal_Cikis", (0, 0, 280), "MAP_09_Katedral", message="Sarn\u0131\u00e7 durgunla\u015ft\u0131. Portal katedrale a\u00e7\u0131l\u0131yor.")
    k.director("Sarnic_Yonetici", (0, 0, 300), "CISpawnK", [
        "Golge:6, Kultist:8, Yarasa:8",
        "Bombaci:8, Golge:6, PasRahibi:2",
        "PasDevi:2, Golge:8, Kosucu:8, Yarasa:8",
        "PasDevi:3, PasRahibi:3, Golge:10, Bombaci:8",
    ], "SARNI\u00c7 TEM\u0130ZLEND\u0130!", radius=9000, auto=True, delay=8.0, max_alive=28, portal=exit_portal)
    k.nav((0, 0, 400), (W + 300, W + 300, 1200))


def map09(k):
    dark_atmo(k, fog=0.016, fog_col=(0.08, 0.05, 0.11))
    for gx in range(-6000, 6100, 2000):
        k.light(f"Nef_Isik_{gx}", (gx, 0, 1900), (0.6, 0.45, 1.0), 9000, 2800)
    L, Wd, Hh = 7000.0, 2600.0, 2400.0
    k.start((-L + 600, 0, 120), 0)
    PX0, PX1, PY0, PY1 = -1250.0, -750.0, 1800.0, 2300.0   # the hidden cellar under the north aisle
    k.slab("Zemin_A", -L, PX0, -Wd, Wd, 0, "MI_Env_Wall_Obsidian", thick=100)
    k.slab("Zemin_B", PX1, L, -Wd, Wd, 0, "MI_Env_Wall_Obsidian", thick=100)
    k.slab("Zemin_C", PX0, PX1, -Wd, PY0, 0, "MI_Env_Wall_Obsidian", thick=100)
    k.slab("Zemin_D", PX0, PX1, PY1, Wd, 0, "MI_Env_Wall_Obsidian", thick=100)
    k.slab("Tavan", -L, L, -Wd, Wd, Hh + 60, "MI_Env_Wall_DarkBrick", thick=120)
    k.wall("Yan_Duvar_K", (-L, Wd), (L, Wd), 0, Hh, "MI_Env_Wall_Obsidian", thick=200)
    wall_gap(k, "Yan_Duvar_G", (-L, -Wd), (L, -Wd), 0, Hh, "MI_Env_Wall_Obsidian", 200, L + 3000, 500, 600)
    k.wall("Giris_Duvar", (-L, -Wd), (-L, Wd), 0, Hh, "MI_Env_Wall_DarkBrick", thick=200)
    k.wall("Apsis_Duvar", (L, -Wd), (L, Wd), 0, Hh, "MI_Env_Wall_Obsidian", thick=200)
    # nave columns and side aisles
    for i in range(12):
        x = -L + 1000 + i * 1100
        for s in (-1, 1):
            k.box(f"Sutun_{i}_{s}", (x, s * 1400, Hh / 2), (300, 300, Hh), "MI_Env_Wall_Obsidian", sub="Geometri/Sutunlar")
            if i % 2 == 0:
                torch(k, x, s * 1240, 700, violet=True, power=6000)
    # pews
    for i in range(10):
        for s in (-1, 1):
            k.box(f"Sira_{i}_{s}", (-4500 + i * 650, s * 650, 50), (120, 900, 100), "MI_Env_Wood_Planks", sub="Geometri/Siralar")
    # apse: raised altar platform
    k.stairs("Apsis_Basamak", (L - 3000, 0, 0), (L - 2400, 0, 240), 3000, "MI_Env_Wall_DarkBrick", steps=6)
    k.box("Apsis", (L - 1200, 0, 120), (2400, 4000, 240), "MI_Env_Wall_DarkBrick")
    k.decor("T_AltarDark_", (L - 900, 0, 240), 320, 3, light=12000, color=(0.6, 0.25, 1.0), radius=3000, flicker=0.3, block=90)
    k.decor("T_Statue_Dark", (L - 400, -1200, 240), 380, block=50)
    k.decor("T_Statue_Dark", (L - 400, 1200, 240), 380, block=50)
    for x in (-L + 1600, -2000, 2000):
        k.decor("T_Candelabra_", (x, 0, 0), 200, 3, light=4000, color=(1.0, 0.6, 0.3), radius=1200, flicker=0.5, frame_time=0.1, block=20)
    # secret 1: rune behind the altar (behind, at floor level) opens a timed trapdoor stair in the north aisle (15 s)
    hatch = k.door("Mahzen_Kapak", ((PX0 + PX1) / 2, (PY0 + PY1) / 2, -15), (500, 500, 30), "MI_Env_Wall_Obsidian", offset=(0, 560, 0))
    k.rune("Sunak_Arkasi_Run", (L - 560, 0, 300), [hatch], "Kuzey nefte yerde bir kapak a\u00e7\u0131ld\u0131...", height=40)
    k.slab("Mahzen_Zemin", PX0 - 300, PX1, PY0, PY1, -400, "MI_Env_Floor_Bone")
    for i, (x0, x1, y0, y1) in enumerate(((PX0 - 340, PX1 + 40, PY0 - 40, PY0), (PX0 - 340, PX1 + 40, PY1, PY1 + 40), (PX1, PX1 + 40, PY0, PY1), (PX0 - 340, PX0 - 300, PY0, PY1))):
        k.box(f"Mahzen_Duvar_{i}", ((x0 + x1) / 2, (y0 + y1) / 2, -200), (x1 - x0, y1 - y0, 400), "MI_Env_Wall_DarkBrick")
    k.slab("Mahzen_Tavan", PX0 - 300, PX0, PY0, PY1, -100, "MI_Env_Wall_DarkBrick")
    for i, h in enumerate((100, 200, 300)):
        k.box(f"Mahzen_Basamak_{i}", (PX1 - 60 - i * 110, (PY0 + PY1) / 2, -400 + h / 2), (110, 300, h), "MI_Env_Wall_DarkBrick")
    k.pickup("BigHealth", (PX0 - 150, PY0 + 120, -360)); k.pickup("BigArmor", (PX0 - 150, PY1 - 120, -360))
    k.secret("Gizli_Alan_Mahzen", (PX0 - 100, (PY0 + PY1) / 2, -300), (220, 220, 100))
    k.light("Mahzen_Isik", (PX0 - 100, (PY0 + PY1) / 2, -150), (0.6, 0.3, 1.0), 2000, 500)
    # secret 2: blast-only cracked wall in the south aisle (crystal beside it)
    k.breakable("Catlak_Obsidyen", (3000, -Wd, 300), (500, 200, 600), "MI_Env_Wall_DarkBrick_Cracked", health=250, explosive=True)
    k.crystal((2600, -Wd + 260, 0))
    room(k, "Gizli_Sapel", 3000, -Wd - 500, 900, 800, 700, floor="MI_Env_Floor_Dark", wall="MI_Env_Wall_DarkBrick", doors=[("N", 0, 500)])
    k.pickup("Cells", (2900, -Wd - 500, 40)); k.pickup("Shells", (3100, -Wd - 500, 40)); k.pickup("Health", (3000, -Wd - 650, 40))
    k.secret("Gizli_Alan_Sapel", (3000, -Wd - 500, 150), (350, 300, 120))
    k.decor("T_Candelabra_", (3300, -Wd - 750, 0), 150, 3, light=2500, color=(1.0, 0.6, 0.3), radius=700, flicker=0.5, frame_time=0.1)
    # gameplay
    for name, loc in [("Shells", (-L + 800, 500, 40)), ("Bullets", (-L + 800, -500, 40)), ("Health", (-4000, 2000, 40)), ("Belt", (-4000, -2000, 40)),
                      ("Cells", (0, 2000, 40)), ("Cells", (0, -2000, 40)), ("BigArmor", (2500, 0, 40)), ("Health", (4000, 2000, 40)),
                      ("Health", (4000, -2000, 40)), ("BigHealth", (L - 1800, 1600, 280)), ("Shells", (L - 1800, -1600, 280))]:
        k.pickup(name, loc)
    for loc in ((-3000, 2000, 0), (-3000, -2000, 0), (1500, 2000, 0), (1500, -2000, 0), (L - 1600, 1000, 240), (L - 1600, -1000, 240)):
        k.crystal(loc)
    k.spawns("CISpawnK1", [(x, s * 2000, 120) for x in range(-5500, 5000, 1500) for s in (-1, 1)] + [(x, 0, 120) for x in (-3000, 0, 3000)])
    boss_point = k.target("Rahibe_Dogma", (L - 1200, 0, 600), 180)
    exit_portal = k.portal("Portal_Cikis", (L - 1200, 0, 400), "MAP_10_Taht", message="G\u00d6LGE RAH\u0130BE YOK OLDU! Portal K\u0131\u015f Kral\u0131'n\u0131n taht\u0131na a\u00e7\u0131l\u0131yor.")
    k.director("Katedral_Yonetici", (0, 0, 300), "CISpawnK1", [
        "Golge:8, Kultist:8, Yarasa:10",
        "PasRahibi:3, Golge:8, Bombaci:8",
        "PasDevi:3, Golge:10, Kosucu:10",
        "Rahibe:1, Golge:6, Yarasa:8",
    ], "G\u00d6LGE RAH\u0130BE YOK OLDU!", radius=8000, auto=True, delay=8.0, max_alive=28, portal=exit_portal, boss_point=boss_point, resupply=8)
    k.nav((0, 0, 600), (L + 300, Wd + 1500, 1400))


# ================================================================== MAP 10: Kis Kralinin Tahti
def map10(k):
    k.atmosphere(0.02, (0.35, 0.45, 0.7), moon=(0.8, (0.6, 0.75, 1.0), -30.0, 200.0), exposure=(0.4, 1.6, -0.2), vignette=0.55,
                 snow={"flake_count": 2200, "wind": unreal.Vector(220.0, -40.0, 0.0), "fall_speed": 260.0}, ambient="S_Amb_Wind",
                 sky_light=(0.6, (0.45, 0.55, 0.85)))
    # the road: a long ice canyon that zigzags from the west to the arena gate
    path = [(-16000, 0), (-12000, 0), (-12000, 4000), (-7000, 4000), (-7000, -2000), (-2500, -2000), (-2500, 0), (0, 0)]
    W = 900.0
    for i in range(len(path) - 1):
        (x0, y0), (x1, y1) = path[i], path[i + 1]
        xa, xb = min(x0, x1) - W, max(x0, x1) + W
        ya, yb = min(y0, y1) - W, max(y0, y1) + W
        k.slab(f"Yol_{i}", xa, xb, ya, yb, 0, "MI_Env_Snow_Ground", thick=100)
    # canyon walls: overlapping ice blocks along both sides of every segment; a block is skipped where another
    # segment's road runs, so the turns stay open
    rects = []
    for i in range(len(path) - 1):
        (x0, y0), (x1, y1) = path[i], path[i + 1]
        rects.append((min(x0, x1) - W - 50, max(x0, x1) + W + 50, min(y0, y1) - W - 50, max(y0, y1) + W + 50))

    def on_road(x, y, half):
        return any(r[0] - half < x < r[1] + half and r[2] - half < y < r[3] + half for r in rects)

    n = 0
    for i in range(len(path) - 1):
        (x0, y0), (x1, y1) = path[i], path[i + 1]
        horiz = y0 == y1
        a, b = (min(x0, x1) - W - 350, max(x0, x1) + W + 350) if horiz else (min(y0, y1) - W - 350, max(y0, y1) + W + 350)
        t = a
        while t <= b:
            for sd in (-1, 1):
                x, y = (t, y0 + sd * (W + 350)) if horiz else (x0 + sd * (W + 350), t)
                if not on_road(x, y, 300):
                    h = 1500 + RNG.randint(0, 900)
                    k.box(f"Kanyon_{n}", (x, y, h / 2), (720, 720, h), "MI_Env_Wall_Ice", yaw=RNG.choice((0, 8, -8)), sub="Geometri/Kanyon")
                    n += 1
            t += 600
    k.start((-15600, 0, 120), 0)
    # the road's west end is a cliff edge: close it with a tall ice wall (and a low snow bank in front of it)
    k.box("Kanyon_Bati_Duvar", (path[0][0] - W - 380, 0, 1400), (760, 2 * W + 1600, 2800), "MI_Env_Wall_Ice", sub="Geometri/Kanyon")
    k.box("Kanyon_Bati_Kar", (path[0][0] - W + 60, 0, 40), (160, 2 * W, 80), "MI_Env_Snow_Cap", sub="Geometri/Kanyon")
    for i, (x, y) in enumerate(path[:-1]):
        k.decor("T_IcePillar", (x + 500, y + 600, 0), 420, light=5000, color=(0.6, 0.85, 1.0), radius=1600, flicker=0.05, block=40)
        k.decor("T_Stalagmite", (x - 500, y - 600, 0), 260, block=40)
    for i in range(40):
        seg = RNG.randrange(len(path) - 1)
        (x0, y0), (x1, y1) = path[seg], path[seg + 1]
        t = RNG.random()
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        off = RNG.choice((-1, 1)) * RNG.uniform(500, 800)
        if y0 == y1:
            y += off
        else:
            x += off
        k.decor(RNG.choice(("T_Stalagmite", "T_DeadTree_Snow", "T_Gravestone_Snow")), (x, y, 0), RNG.choice((180, 240, 300)), block=30)
    # ambush points along the road: small directors started by triggers
    road_spawns = {"R1": [(-12000, 2500, 120), (-12000, 3600, 120), (-11000, 4000, 120), (-12500, 1500, 120), (-10200, 4200, 120), (-11500, 3200, 120)],
                   "R2": [(-7000, 1000, 120), (-7000, -1000, 120), (-6500, -2000, 120), (-7500, 2500, 120), (-5600, -1900, 120), (-7200, 0, 120)],
                   "R3": [(-2500, -1500, 120), (-3500, -2200, 120), (-2000, -600, 120), (-1800, 0, 120), (-3000, -1700, 120)]}
    for tag, pts in road_spawns.items():
        k.spawns(f"CISpawn{tag}", pts)
    r1 = k.director("Yol_Pusu_1", (-12000, 2500, 300), "CISpawnR1", ["Kultist:6, Kosucu:6", "Bombaci:6, Golge:4, Yarasa:6"], "Yol a\u00e7\u0131k. Devam!", radius=2600, max_alive=16, resupply=4)
    r2 = k.director("Yol_Pusu_2", (-7000, 500, 300), "CISpawnR2", ["Golge:6, Kosucu:8", "PasDevi:1, Bombaci:6, PasRahibi:2"], "Kanyon temiz.", radius=2800, max_alive=18, resupply=4)
    r3 = k.director("Yol_Pusu_3", (-2500, -1200, 300), "CISpawnR3", ["PasRahibi:2, Golge:6, Yarasa:8", "PasDevi:2, Bombaci:6, Kosucu:6"], "Taht salonunun kap\u0131s\u0131 \u00f6n\u00fcnde.", radius=2400, max_alive=18, resupply=6)
    k.trigger("Tetik_Pusu_1", (-12000, 800, 150), (900, 300, 200), r1, "KANYON YOLU")
    k.trigger("Tetik_Pusu_2", (-8200, 4000, 150), (300, 900, 200), r2, "BUZ GE\u00c7\u0130D\u0130")
    k.trigger("Tetik_Pusu_3", (-4000, -2000, 150), (300, 900, 200), r3, "TAHTIN E\u015e\u0130\u011e\u0130")
    for name, loc in [("Shells", (-15000, 300, 40)), ("Bullets", (-15000, -300, 40)), ("Health", (-12000, 1200, 40)), ("Cells", (-9500, 4000, 40)),
                      ("Belt", (-7000, 2000, 40)), ("Armor", (-6000, -2000, 40)), ("Health", (-4000, -2000, 40)), ("Cells", (-2500, -500, 40))]:
        k.pickup(name, loc)
    # road secret: a rune high on the canyon wall at the second turn opens an ice door into a side cave for 15 s
    cave_door = k.door("Buz_Kapi", (-12000 - W - 300, 4000, 300), (600, 500, 600), "MI_Env_Wall_Ice", offset=(0, 0, -620))
    k.rune("Kanyon_Run", (-11300, 4000 + W + 10, 1500), [cave_door], "Kanyonda bir buz kap\u0131 eridi...", height=48)
    k.slab("Magara_Zemin", -12000 - W - 1300, -12000 - W, 3500, 4500, 0, "MI_Env_Ice_Floor", thick=100)
    k.box("Magara_Tavan", (-12000 - W - 650, 4000, 640), (1300, 1000, 80), "MI_Env_Wall_Ice")
    for s in (-1, 1):
        k.box(f"Magara_Yan_{s}", (-12000 - W - 650, 4000 + s * 540, 300), (1300, 80, 600), "MI_Env_Wall_Ice")
    k.box("Magara_Arka", (-12000 - W - 1340, 4000, 300), (80, 1000, 600), "MI_Env_Wall_Ice")
    k.pickup("BigHealth", (-12000 - W - 900, 3850, 40)); k.pickup("BigArmor", (-12000 - W - 900, 4150, 40)); k.pickup("Cells", (-12000 - W - 1100, 4000, 40))
    k.secret("Gizli_Alan_Magara", (-12000 - W - 850, 4000, 150), (400, 380, 120))
    k.light("Magara_Isik", (-12000 - W - 800, 4000, 450), (0.6, 0.9, 1.0), 3000, 900)

    # ---- the throne arena (circle of ice pillars) east of the road
    AX, AR = 5200.0, 4200.0
    k.slab("Arena_Zemin", AX - AR - 600, AX + AR + 600, -AR - 600, AR + 600, 0, "MI_Env_Floor_Throne", thick=100)
    n = 28
    for i in range(n):
        a = 2 * math.pi * i / n
        if abs(math.cos(a) + 1) < 0.08:
            continue   # the entrance gap faces west
        if i == 21:
            continue   # south slot: the cracked wall (secret)
        k.box(f"Arena_Duvar_{i}", (AX + math.cos(a) * AR, math.sin(a) * AR, 1100), (1000, 500, 2200), "MI_Env_Wall_Ice", yaw=math.degrees(a) + 90, sub="Geometri/Arena")
    k.slab("Gecit", 0, AX - AR + 200, -W, W, 0, "MI_Env_Floor_Throne", thick=100)
    for s in (-1, 1):
        k.box(f"Gecit_Duvar_{s}", ((AX - AR) / 2, s * (W + 300), 900), (AX - AR + 400, 600, 1800), "MI_Env_Wall_Ice", sub="Geometri/Arena")
    gate = k.door("Taht_Kapisi", (AX - AR - 100, 0, 600), (200, 2 * W, 1200), "MI_Env_Wall_Ice", offset=(0, 0, 1240))
    # inner ring of pillars (cover) and the throne
    for i in range(10):
        a = 2 * math.pi * i / 10 + 0.3
        k.box(f"Ic_Sutun_{i}", (AX + math.cos(a) * 2300, math.sin(a) * 2300, 600), (320, 320, 1200), "MI_Env_Wall_Ice", sub="Geometri/Arena")
        k.decor("T_IcePillar", (AX + math.cos(a) * 2700, math.sin(a) * 2700, 0), 380, light=6000, color=(0.55, 0.85, 1.0), radius=1800, flicker=0.05, block=40)
    k.stairs("Taht_Basamak", (AX + 2200, 0, 0), (AX + 3000, 0, 320), 1800, "MI_Env_Wall_Ice", steps=8)
    k.box("Taht_Platform", (AX + 3500, 0, 160), (1000, 2400, 320), "MI_Env_Wall_Ice")
    k.box("Taht", (AX + 3800, 0, 700), (300, 700, 760), "MI_Env_Floor_Throne")
    for y in (-900, 900):
        k.decor("T_BannerKing", (AX + 3950, y, 700), 420, stand=False)
    k.light("Taht_Isigi", (AX + 3400, 0, 1400), (0.6, 0.8, 1.0), 20000, 3500)
    # arena secret: the south slot of the ring is a cracked block that only a blast opens; a crystal stands beside it
    k.breakable("Arena_Catlak", (AX, -AR, 600), (1000, 500, 1200), "MI_Env_Wall_Ice", health=250, explosive=True)
    k.box("Arena_Catlak_Ust", (AX, -AR, 1700), (1000, 500, 1000), "MI_Env_Wall_Ice", sub="Geometri/Arena")
    k.crystal((AX + 500, -AR + 520, 0))
    hollow(k, "Arena_Gizli", AX - 450, AX + 450, -AR - 1100, -AR - 250, 0, 600, "MI_Env_Wall_Ice", "MI_Env_Ice_Floor", opening=("N", AX, 900, 560))
    k.pickup("BigHealth", (AX - 200, -AR - 700, 40)); k.pickup("BigArmor", (AX + 200, -AR - 700, 40)); k.pickup("Cells", (AX, -AR - 900, 40))
    k.secret("Gizli_Alan_Arena", (AX, -AR - 700, 150), (380, 350, 120))
    k.light("Arena_Gizli_Isik", (AX, -AR - 700, 450), (0.6, 0.9, 1.0), 2500, 800)
    # heavy supply: armour/health/ammo scattered around the ring + crystals to blow up crowds
    for i in range(12):
        a = 2 * math.pi * i / 12
        k.pickup(("Shells", "Cells", "Belt", "Bullets", "Health", "Armor")[i % 6], (AX + math.cos(a) * 3200, math.sin(a) * 3200, 40))
        k.crystal((AX + math.cos(a + 0.26) * 1700, math.sin(a + 0.26) * 1700, 0))
    for loc in ((AX - 1200, 0, 40), (AX, 1200, 40), (AX, -1200, 40)):
        k.pickup("BigHealth", loc)
    k.pickup("BigArmor", (AX - 3000, 0, 40))
    k.spawns("CISpawnT", ring_points(AX, 0, 3500, 20) + ring_points(AX, 0, 1500, 6, start=0.5))
    boss_point = k.target("Kral_Dogma", (AX + 3300, 0, 700), 180)
    victory = k.portal("Portal_Zafer", (AX + 3300, 0, 480), victory=True, message="KI\u015e KRALI D\u00dc\u015eT\u00dc!  Kale senin.")
    arena = k.director("Taht_Yonetici", (AX, 0, 300), "CISpawnT", [
        "Kultist:10, Kosucu:10, Golge:6, Bombaci:6",
        "KisKrali:1, Golge:8, Bombaci:8, Kosucu:8, Yarasa:8",
    ], "KI\u015e KRALI D\u00dc\u015eT\u00dc!", radius=AR + 300, max_alive=26, portal=victory, boss_point=boss_point, resupply=12,
        refill=("Kultist:3, Kosucu:3, Bombaci:3, Golge:3, Yarasa:4, PasRahibi:1", 12, 8), resupply_interval=12.0, delay=3.0, interval=0.3)
    k.trigger("Tetik_Taht", (AX - AR + 900, 0, 150), (500, 900, 200), arena, "KI\u015e KRALININ TAHTI  \u00b7  Yeteneklerin haz\u0131r olsun!")
    # the arena gate opens once the last road ambush is cleared
    r3.set_editor_property("doors_to_open", [gate])
    k.nav((-4000, 1000, 600), (14000, 6000, 1400))


MAP_BUILDERS = {4: ("MAP_04_Sehir", map04), 5: ("MAP_05_Surlar", map05), 6: ("MAP_06_Meydan", map06), 7: ("MAP_07_Mahzen", map07),
                8: ("MAP_08_Sarnic", map08), 9: ("MAP_09_Katedral", map09), 10: ("MAP_10_Taht", map10)}


# ================================================================== maps 1-3 (MAP_Arena) changes
def patch_arena():
    path = f"{MAPS}/MAP_Arena"
    LES.load_level(path)
    for a in ACT.get_all_level_actors():
        label = a.get_actor_label()
        if label == "Arena_Yonetici":      # map 1: three waves
            a.set_editor_property("waves", ["Kultist:6, Kosucu:4", "PasRahibi:2, Kultist:6, Kosucu:5", "PasDevi:2, PasRahibi:1, Kosucu:6, Kultist:5"])
        elif label == "Arena2_Yonetici":   # map 2: four waves
            a.set_editor_property("waves", ["Kultist:6, Kosucu:4", "PasRahibi:2, Kosucu:6, Kultist:4", "PasDevi:2, Kultist:6, Kosucu:4",
                                            "PasDevi:2, PasRahibi:2, Kosucu:5"])
        elif label == "Portal_Zafer":       # map 3 now leads to the city
            a.set_editor_property("victory_portal", False)
            a.set_editor_property("level_to_open", f"{MAPS}/MAP_04_Sehir")
            a.set_editor_property("open_message", unreal.Text("SO\u011eUK KARD\u0130NAL D\u00dc\u015eT\u00dc!  Buz Novas\u0131'n\u0131 al [Q], sonra portala gir."))
    LES.save_current_level()
    log("MAP_Arena: 3 + 4 dalga, kule -> sehir")


def main(only=None):
    build_assets()
    classes = pickup_classes()
    if only is None:
        patch_arena()
    for num, (name, fn) in MAP_BUILDERS.items():
        if only is not None and num != only:
            continue
        if not new_map(f"{name}"):
            warn(f"{name} olusturulamadi")
            continue
        k = Kit(classes)
        fn(k)
        LES.save_current_level()
        log(f"{name} kuruldu")
    log("v0.9 haritalari tamam")


if __name__ == "__main__":
    arg = None
    for a in sys.argv[1:]:
        if a.isdigit():
            arg = int(a)
    main(arg)
