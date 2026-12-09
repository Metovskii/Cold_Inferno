"""
Cold Inferno - one-time editor setup. Run AFTER the C++ code has compiled (the editor must have opened).

  Tools > Execute Python Script... > Scripts/Unreal/cold_inferno_setup.py

What it does (safe to run again; existing assets are updated, not duplicated):
  1. Imports SourceArt/ColdInferno/Art/**.png  -> /Game/ColdInferno/Textures/<folder>  (pixel-perfect settings)
  2. Imports SourceArt/ColdInferno/Audio/*.wav -> /Game/ColdInferno/Audio            
  3. Creates materials: M_CI_Sprite (billboard sprites), M_CI_Surface (world-aligned, no stretching)
     and one MI_Env_<name> per environment texture
  4. (after step 6) Creates the main menu level /Game/ColdInferno/Maps/MAP_MainMenu (game mode: CIMenuGameMode)
  5. Sets BP_DoomlikeGameMode's Player Controller Class to CIPlayerController
  6. If the Pas Katedrali graybox is in the open level: turns its Pickup_* markers into real pickups,
     adds weapons and decorations, and swaps the flat colours for the new turquoise textures

Save your open level before running: step 4 opens a new level and then reopens MAP_1.
"""
import os
import unreal

ROOT = "/Game/ColdInferno"
GAME_MAP = "/Game/Doomlike/Levels/MAP_1"
MENU_MAP = f"{ROOT}/Maps/MAP_MainMenu"
GAMEMODE_BP = "/Game/Doomlike/Blueprints/BP_DoomlikeGameMode"

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SOURCE = os.path.join(PROJECT, "SourceArt", "ColdInferno")


def log(msg):
    unreal.log(f"[ColdInferno] {msg}")


def warn(msg):
    unreal.log_warning(f"[ColdInferno] {msg}")


# ------------------------------------------------------------------ 1-2: import
def import_files(files, dest):
    tasks = []
    for path in files:
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", path)
        task.set_editor_property("destination_path", dest)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("save", False)
        tasks.append(task)
    if tasks:
        TOOLS.import_asset_tasks(tasks)
    return [f"{dest}/{os.path.splitext(os.path.basename(p))[0]}" for p in files]


def import_textures():
    art = os.path.join(SOURCE, "Art")
    if not os.path.isdir(art):
        warn(f"Klasor bulunamadi: {art}")
        return
    count = 0
    for folder in sorted(os.listdir(art)):
        src = os.path.join(art, folder)
        if not os.path.isdir(src):
            continue
        files = sorted(os.path.join(src, f) for f in os.listdir(src) if f.lower().endswith(".png"))
        for asset_path in import_files(files, f"{ROOT}/Textures/{folder}"):
            tex = EAL.load_asset(asset_path)
            if not tex:
                continue
            tex.set_editor_property("filter", unreal.TextureFilter.TF_NEAREST)
            if folder == "Env":
                tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
            else:
                # sprites and UI: exact pixels, no mips, no compression artefacts, always resident
                tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_PIXELS2D)
                tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
                tex.set_editor_property("never_stream", True)
            EAL.save_loaded_asset(tex, False)
            count += 1
    log(f"{count} doku ice aktarildi")


def import_audio():
    src = os.path.join(SOURCE, "Audio")
    if not os.path.isdir(src):
        warn(f"Klasor bulunamadi: {src}")
        return
    files = sorted(os.path.join(src, f) for f in os.listdir(src) if f.lower().endswith(".wav"))
    for asset_path in import_files(files, f"{ROOT}/Audio"):
        wave = EAL.load_asset(asset_path)
        if not wave:
            continue
        wave.set_editor_property("looping", os.path.basename(asset_path).startswith("M_"))
        EAL.save_loaded_asset(wave, False)
    log(f"{len(files)} ses ice aktarildi")


# ------------------------------------------------------------------ 3: materials
def new_material(name):
    path = f"{ROOT}/Materials/{name}"
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path), False
    return TOOLS.create_asset(name, f"{ROOT}/Materials", unreal.Material, unreal.MaterialFactoryNew()), True


def build_sprite_material():
    mat, created = new_material("M_CI_Sprite")
    if not created:
        return mat
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    mat.set_editor_property("two_sided", True)
    tex = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -400, 0)
    tex.set_editor_property("parameter_name", "Tex")
    default = EAL.load_asset(f"{ROOT}/Textures/Pickups/T_Pickup_Health")
    if default:
        tex.set_editor_property("texture", default)
    MEL.connect_material_property(tex, "RGB", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(tex, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, False)
    log("M_CI_Sprite olusturuldu")
    return mat


def build_surface_material():
    mat, created = new_material("M_CI_Surface")
    if not created:
        return mat
    default = EAL.load_asset(f"{ROOT}/Textures/Env/T_Wall_Brick")
    rough = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 200)
    rough.set_editor_property("r", 0.85)
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)

    # World-aligned (triplanar) mapping: textures keep their size on cubes of any scale.
    tex_obj = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureObjectParameter, -900, 0)
    tex_obj.set_editor_property("parameter_name", "Tex")
    if default:
        tex_obj.set_editor_property("texture", default)
    tile = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -900, 200)
    tile.set_editor_property("parameter_name", "TileSize")
    tile.set_editor_property("default_value", 256.0)
    func = MEL.create_material_expression(mat, unreal.MaterialExpressionMaterialFunctionCall, -500, 0)
    func.set_editor_property("material_function",
        unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedTexture"))
    ok = (MEL.connect_material_expressions(tex_obj, "", func, "TextureObject")
          and MEL.connect_material_expressions(tile, "", func, "TextureSize")
          and MEL.connect_material_property(func, "XYZ Texture", unreal.MaterialProperty.MP_BASE_COLOR))
    if not ok:
        warn("WorldAlignedTexture baglanamadi; basit UV kullaniliyor")
        MEL.delete_all_material_expressions(mat)
        sample = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -400, 0)
        sample.set_editor_property("parameter_name", "Tex")
        if default:
            sample.set_editor_property("texture", default)
        MEL.connect_material_property(sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, False)
    log("M_CI_Surface olusturuldu")
    return mat


def build_env_instances(parent):
    folder = f"{ROOT}/Textures/Env"
    for asset_path in EAL.list_assets(folder, recursive=False, include_folder=False):
        tex = EAL.load_asset(asset_path)
        if not isinstance(tex, unreal.Texture2D):
            continue
        name = "MI_Env_" + tex.get_name()[2:]
        path = f"{ROOT}/Materials/{name}"
        mi = EAL.load_asset(path) if EAL.does_asset_exist(path) else TOOLS.create_asset(
            name, f"{ROOT}/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, parent)
        MEL.set_material_instance_texture_parameter_value(mi, "Tex", tex)
        EAL.save_loaded_asset(mi, False)
    log("Cevre materyalleri hazir")


# ------------------------------------------------------------------ 4: main menu level
def current_level_path():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    return world.get_path_name().split(".")[0] if world else GAME_MAP


def build_menu_map():
    if EAL.does_asset_exist(MENU_MAP):
        log("MAP_MainMenu zaten var")
        return
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    previous = current_level_path()
    if not previous.startswith("/Game/"):
        previous = GAME_MAP
    if not les.new_level(MENU_MAP):
        warn("Ana menu haritasi olusturulamadi")
        return
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property("default_game_mode", unreal.CIMenuGameMode.static_class())
    les.save_current_level()
    les.load_level(previous)
    log("MAP_MainMenu olusturuldu")


# ------------------------------------------------------------------ 5: game mode
def hook_game_mode():
    bp = EAL.load_asset(GAMEMODE_BP)
    if not bp:
        warn(f"{GAMEMODE_BP} bulunamadi")
        return
    cdo = unreal.get_default_object(bp.generated_class())
    cdo.set_editor_property("player_controller_class", unreal.CIPlayerController.static_class())
    # Without a compile the running game keeps the old controller class.
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    EAL.save_loaded_asset(bp, False)
    log("BP_DoomlikeGameMode -> CIPlayerController")


# ------------------------------------------------------------------ 6: graybox
PICKUP_RULES = [  # (substring in marker label, pickup type, amount; 0 = default)
    ("Gizli_MaksCan", "BIG_HEALTH", 0), ("Gizli_Mermi_Ability", "CELLS", 0), ("Gizli_Zirh_Buyuk", "BIG_ARMOR", 0),
    ("Can_Buyuk", "BIG_HEALTH", 0), ("Can_Kucuk", "HEALTH", 0), ("Zirh_Buyuk", "BIG_ARMOR", 0),
    ("Zirh_Orta", "ARMOR", 0), ("Zirh_Kucuk", "ARMOR", 25), ("Mermi_Buyuk", "SHELLS", 16), ("Mermi_Kucuk", "BULLETS", 0),
]
EXTRA_PICKUPS = [  # (type, x, y, z) - weapons and extra ammo placed along the level's flow
    ("SHOTGUN", 2300, -700, 60), ("SHELLS", 2300, 700, 60), ("MACHINE_GUN", 6200, 600, 60),
    ("PLASMA", 7300, 3850, 1260), ("CELLS", 2600, 3200, 60), ("CELLS", 3400, 5800, 60), ("SHELLS", 2000, 4500, 60),
]
DECOR = [  # (frames prefix, count, size, light, x, y)
    ("T_Brazier_", 3, 140, 4000, 1900, -1100), ("T_Brazier_", 3, 140, 4000, 1900, 1100),
    ("T_Brazier_", 3, 140, 4000, 1700, 2700), ("T_Brazier_", 3, 140, 4000, 4300, 2700),
    ("T_Brazier_", 3, 140, 4000, 1700, 6300), ("T_Brazier_", 3, 140, 4000, 4300, 6300),
    ("T_Candles_", 2, 60, 800, 3700, 8700), ("T_Candles_", 2, 60, 800, 3700, 9300),
    ("T_Banner", 1, 180, 0, 2050, 8300), ("T_Banner", 1, 180, 0, 2050, 9700),
    ("T_Skulls", 1, 70, 0, 6200, 2650), ("T_Crystal", 1, 110, 2500, 6200, -1450),
]
RETEXTURE = [  # (label substring, MI)
    ("_Zemin", "MI_Env_Floor_Tile"), ("Sahanlik", "MI_Env_Floor_Grate"), ("Rampa", "MI_Env_Floor_Grate"),
    ("Balkon", "MI_Env_Wall_Panel"), ("Sutun", "MI_Env_Wall_Rune"), ("_Duvar", "MI_Env_Wall_Brick"),
    ("_Lento", "MI_Env_Wall_Panel"), ("Kapi_Kirmizi", "MI_Env_Door_Red"), ("Kapi_Kisayol", "MI_Env_Door_Red"),
]


def actors_in(folder_prefix):
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    return [a for a in actors.get_all_level_actors() if str(a.get_folder_path()).startswith(folder_prefix)]


def spawn_pickup(kind, loc, amount=0, label=None):
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    p = actors.spawn_actor_from_class(unreal.CIPickup, loc, unreal.Rotator(0, 0, 0))
    p.set_editor_property("type", getattr(unreal.CIPickupType, kind))
    p.set_editor_property("amount", amount)
    p.set_actor_label(label or f"CI_{kind}")
    p.set_folder_path("PasKatedrali/CI_Pickuplar")
    return p


def populate_graybox():
    graybox = actors_in("PasKatedrali")
    if not graybox:
        log("Pas Katedrali graybox'i bu seviyede yok; adim 6 atlandi")
        return
    for a in actors_in("PasKatedrali/CI_"):
        unreal.get_editor_subsystem(unreal.EditorActorSubsystem).destroy_actor(a)

    placed = 0
    for a in graybox:
        label = a.get_actor_label()
        if not label.startswith("Pickup_") or "Anahtar" in label:
            continue
        for key, kind, amount in PICKUP_RULES:
            if key in label:
                spawn_pickup(kind, a.get_actor_location(), amount, "CI_" + label[len("Pickup_"):])
                placed += 1
                break
    for kind, x, y, z in EXTRA_PICKUPS:
        spawn_pickup(kind, unreal.Vector(x, y, z))
        placed += 1

    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for prefix, count, size, light, x, y in DECOR:
        names = [f"{prefix}{i}" for i in range(count)] if count > 1 else [prefix]
        frames = [EAL.load_asset(f"{ROOT}/Textures/Decor/{n}") for n in names]
        frames = [f for f in frames if f]
        if not frames:
            continue
        d = actors.spawn_actor_from_class(unreal.CISpriteActor, unreal.Vector(x, y, 0), unreal.Rotator(0, 0, 0))
        d.set_editor_property("frames", frames)
        d.set_editor_property("world_size", float(size))
        d.set_editor_property("frame_time", 0.12)
        d.set_editor_property("light_intensity", float(light))
        d.set_actor_label(f"CI_Dekor_{prefix.strip('_')[2:]}")
        d.set_folder_path("PasKatedrali/CI_Dekor")
    
    swapped = 0
    for a in graybox:
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        label = a.get_actor_label()
        for key, mi_name in RETEXTURE:
            if key in label:
                mi = EAL.load_asset(f"{ROOT}/Materials/{mi_name}")
                if mi:
                    a.static_mesh_component.set_material(0, mi)
                    swapped += 1
                break
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log(f"Graybox: {placed} pickup, {len(DECOR)} dekor, {swapped} yuzey dokusu")


# ------------------------------------------------------------------ run
def main():
    with unreal.ScopedSlowTask(7, "Cold Inferno kurulumu") as task:
        task.make_dialog(True)
        task.enter_progress_frame(1, "Dokular")
        import_textures()
        task.enter_progress_frame(1, "Sesler")
        import_audio()
        task.enter_progress_frame(1, "Materyaller")
        build_sprite_material()
        surface = build_surface_material()
        build_env_instances(surface)
        task.enter_progress_frame(1, "Oyun modu")
        hook_game_mode()
        task.enter_progress_frame(1, "Graybox")
        populate_graybox()
        task.enter_progress_frame(1, "Ana menu haritasi")
        build_menu_map()
        task.enter_progress_frame(1, "Kaydediliyor")
        EAL.save_directory(ROOT, only_if_is_dirty=True, recursive=True)
    log("Kurulum tamamlandi. Play ile dene; ana menu icin MAP_MainMenu'yu ac.")


main()
