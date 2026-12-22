"""
Cold Inferno v0.10 - wider maps, a second (upper) level, the Blender level kit, the Blender sprites and the supply pass.
Run after cold_inferno_arena.py and cold_inferno_maps.py have built the game once (and after the C++ has compiled):

  UnrealEditor-Cmd.exe Doomlike.uproject -run=pythonscript -script="<project>/Scripts/Unreal/cold_inferno_v10.py"
  py "<project>/Scripts/Unreal/cold_inferno_v10.py" 6        (from the editor console: assets + only map 6)
  ... cold_inferno_v10.py sprites                           (textures, flipbooks and enemy stats; the maps are not touched)
  ... cold_inferno_v10.py maps                              (maps only, no texture/enemy re-import)

What it does:
  1. Re-imports the sprites rendered in Blender (Tools/Blender/ci_weapons.py, ci_enemies.py -> ci_pixelize.py) and rebuilds
     every enemy flipbook from the 6x sheets (ART_X = 6: cells 6x the design size, body_scale 6x smaller -> same world size)
  2. Imports the modular level kit from SourceArt/ColdInferno/Meshes (Tools/Blender/ci_kit.py): column, arch, buttress,
     truss, catwalk, railing, crenel, corbel, pipes, spire, window. Collision = the mesh itself (complex as simple), so
     catwalks are walkable and railings block. Material slots get the MI_Env_* triplanar materials (no UVs needed).
  3. Rebuilds maps 4-10 through ScaledKit: every position and footprint is scaled horizontally (x 1.1 - 1.25) while
     heights stay, so jumps, steps and ramps keep working. Then each map gets its own upper level built from the kit
     (galleries, bridges, roof walks, perches) with enemy spawns and risky pickups up there.
  4. MAP_Arena (chapters 1-3): a catwalk bridge across arena 1, more ammo where the model ran short, resupply 7 per wave.
  5. Supply pass (see Tools/ci_balance.py): every map 4-10 gets +4 Health, +2 Armor, +1 BigHealth, mostly up high.

Results go to Saved/ci_v10_log.txt (unreal.log does not reach the console in commandlet mode).
"""
import math
import random
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import cold_inferno_maps as M  # noqa: E402  (guarded by __main__, importing builds nothing)
import ci_geom as G  # noqa: E402
import ci_v10_check as CHK  # noqa: E402
import cold_inferno_demo as DEMO  # noqa: E402

ROOT = M.ROOT
EAL, ACT, LES = M.EAL, M.ACT, M.LES
PROJECT = M.PROJECT
MESH_SRC = os.path.join(PROJECT, "SourceArt", "ColdInferno", "Meshes")
KIT_DIR = f"{ROOT}/Meshes/Kit"
LOG_PATH = os.path.join(PROJECT, "Saved", "ci_v10_log.txt")
ART_X = 6


# ================================================================== logging to a file
def flog(msg):
    unreal.log(f"[ColdInferno] {msg}")
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(msg + "\n")


M.log = flog
M.warn = lambda msg: flog("UYARI: " + msg)


# ================================================================== level IO that also works in a commandlet
def load_map(name):
    path = f"{M.MAPS}/{name}"
    if not EAL.does_asset_exist(path):
        if name != "MAP_Demo":
            flog(f"UYARI: {path} yok")
            return False
        LES.new_level(path)
        return True
    unreal.EditorLoadingAndSavingUtils.load_map(path)
    return True


def clear_built(prefixes=("Harita", "Arena")):
    for a in ACT.get_all_level_actors():
        if str(a.get_folder_path()).startswith(prefixes) or isinstance(a, (unreal.StaticMeshActor, unreal.PlayerStart)):
            ACT.destroy_actor(a)


def save_map():
    unreal.EditorLoadingAndSavingUtils.save_current_level()


# ================================================================== 1: sprites + enemies
def load_arena_module():
    """cold_inferno_arena.py run as a module: its main() only runs when the script is started by itself."""
    path = os.path.join(HERE, "cold_inferno_arena.py")
    with open(path, encoding="utf-8") as f:
        src = f.read()
    g = {"__name__": "cold_inferno_arena", "__file__": path}
    exec(compile(src, path, "exec"), g)
    return g


# v0.10.1: every enemy is drawn bigger. The capsule of the hand-fitted ones (brutes, priests, bosses) stays as it is,
# so they still fit the 330-420 cm openings of the maps; their shot box grows with the sprite.
GROW = 1.2
GROW_BOSS = 1.1


def grow(stats, k):
    stats["body_scale"] = round(stats["body_scale"] * k, 3)
    for key in ("shot_box_width", "shot_box_bottom", "shot_box_top", "hover_height"):
        if key in stats:
            stats[key] = round(stats[key] * k, 1)


def grow_all(arena):
    for _, _, stats in M.NEW_ENEMIES.values():
        grow(stats, GROW)
    for _, stats in M.BOSSES.values():
        grow(stats, GROW_BOSS)
    for _, _, _, stats in arena["ENEMIES"].values():
        grow(stats, GROW)
    grow(arena["BOSS"][3], GROW_BOSS)


def rebuild_sprites():
    M.ART_X = ART_X
    # fonts and sounds are unchanged and already imported; the font import needs Slate, which a commandlet lacks
    M.import_fonts = lambda: None
    M.import_audio = lambda: None
    M.build_assets()             # all texture folders (weapons + enemy sheets included), materials, maps 4-10 enemies + bosses
    arena = load_arena_module()  # Kultist, Kosucu, PasDevi, PasRahibi... + the Cardinal
    arena["ART_X"] = ART_X
    grow_all(arena)
    arena["build_enemies"]()
    # build_enemies in cold_inferno_maps re-applies the Cardinal's v0.9 extras; run it last so they stay
    M.build_enemies()
    EAL.save_directory(ROOT, only_if_is_dirty=True, recursive=True)
    flog(f"Sprite'lar ve dusman flipbook'lari yenilendi (ART_X={ART_X})")


# ================================================================== 2: level kit
KIT = ("Column", "Arch", "Buttress", "Truss", "Catwalk", "Railing", "Crenel", "Corbel", "Pipes", "Spire", "Window")


def import_kit():
    tasks = []
    for name in KIT:
        path = os.path.join(MESH_SRC, f"SM_CI_{name}.fbx")
        if not os.path.exists(path):
            flog(f"UYARI: {path} yok (once Tools/Blender/ci_kit.py)")
            continue
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_mesh", True)
        ui.set_editor_property("import_as_skeletal", False)
        ui.set_editor_property("import_materials", False)
        ui.set_editor_property("import_textures", False)
        ui.set_editor_property("import_animations", False)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        data = ui.get_editor_property("static_mesh_import_data")
        data.set_editor_property("combine_meshes", True)
        data.set_editor_property("auto_generate_collision", False)
        for prop, value in (("generate_lightmap_u_vs", False), ("remove_degenerates", True)):
            try:
                data.set_editor_property(prop, value)
            except Exception:
                pass
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", path)
        t.set_editor_property("destination_path", KIT_DIR)
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("save", False)
        t.set_editor_property("options", ui)
        tasks.append(t)
    M.TOOLS.import_asset_tasks(tasks)
    for name in KIT:
        mesh = EAL.load_asset(f"{KIT_DIR}/SM_CI_{name}")
        if not mesh:
            flog(f"UYARI: SM_CI_{name} ice aktarilamadi")
            continue
        body = mesh.get_editor_property("body_setup")
        if body:
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        EAL.save_loaded_asset(mesh, False)
        box = mesh.get_bounding_box()
        size = box.max - box.min
        flog(f"  SM_CI_{name}: {size.x:.0f} x {size.y:.0f} x {size.z:.0f} cm, slotlar {[str(m.material_slot_name) for m in mesh.static_materials]}")


# material per slot: Slot0 main, Slot1 trim, Slot2 metal / glass, Slot3 floor
THEMES = {
    "snow": {"Slot0": "MI_Env_Wall_Stone_Frost", "Slot1": "MI_Env_Wall_Stone", "Slot2": "MI_Env_Metal_Rust", "Slot3": "MI_Env_Wood_Planks"},
    "ice": {"Slot0": "MI_Env_Wall_Ice", "Slot1": "MI_Env_Wall_Stone_Frost", "Slot2": "MI_Env_Metal_Rust", "Slot3": "MI_Env_Floor_Grate"},
    "crypt": {"Slot0": "MI_Env_Wall_Catacomb", "Slot1": "MI_Env_Floor_Bone", "Slot2": "MI_Env_Metal_Rust", "Slot3": "MI_Env_Floor_Grate"},
    "dark": {"Slot0": "MI_Env_Wall_DarkBrick", "Slot1": "MI_Env_Wall_Catacomb", "Slot2": "MI_Env_Metal_Rust", "Slot3": "MI_Env_Floor_Grate"},
    "church": {"Slot0": "MI_Env_Wall_Obsidian", "Slot1": "MI_Env_Trim_Gold", "Slot2": "MI_Env_Wall_Rune", "Slot3": "MI_Env_Floor_Grate"},
    "arena": {"Slot0": "MI_Env_Wall_Panel", "Slot1": "MI_Env_Trim_Gold", "Slot2": "MI_Env_Metal_Rust", "Slot3": "MI_Env_Floor_Grate"},
}


# ================================================================== the scaled kit
class ScaledKit(M.Kit):
    """Kit that widens a map: x/y of every position and footprint times S, heights unchanged.
    The kit pieces themselves (mesh()) are never stretched; extras use final coordinates through raw()."""

    def __init__(self, classes, S=1.0, theme="snow"):
        super().__init__(classes)
        self.S = S
        self.theme = THEMES[theme]
        self.meshes = {}

    # -- coordinate helpers
    def p(self, loc):
        return (loc[0] * self.S, loc[1] * self.S) + tuple(loc[2:])

    def xy(self, size):
        return (size[0] * self.S, size[1] * self.S) + tuple(size[2:])

    class _Raw:
        def __init__(self, kit):
            self.kit, self.s = kit, kit.S

        def __enter__(self):
            self.kit.S = 1.0

        def __exit__(self, *exc):
            self.kit.S = self.s

    def raw(self):
        return ScaledKit._Raw(self)

    # -- scaled primitives (composites such as slab, wall, stairs go through box)
    def box(self, label, center, size, mat, yaw=0.0, pitch=0.0, roll=0.0, sub="Geometri"):
        return super().box(label, self.p(center), self.xy(size), mat, yaw, pitch, roll, sub)

    def ramp(self, label, start, end, width, mat, sub="Geometri/Rampalar"):
        start, end, width = self.p(start), self.p(end), width * self.S
        with self.raw():
            return super().ramp(label, start, end, width, mat, sub)

    def light(self, label, loc, color, intensity, radius, sub="Isiklar"):
        return super().light(label, self.p(loc), color, intensity, radius * self.S, sub)

    def decor(self, prefix, loc, size, *args, **kw):
        return super().decor(prefix, self.p(loc), size, *args, **kw)

    def pickup(self, name, loc, sub="Pickuplar"):
        return super().pickup(name, self.p(loc), sub)

    def crystal(self, loc):
        return super().crystal(self.p(loc))

    def secret(self, label, loc, extent):
        return super().secret(label, self.p(loc), self.xy(extent))

    def door(self, label, center, size, mat="MI_Env_Wall_Stone", offset=None, key=None, stay=0.0, yaw=0.0):
        return super().door(label, self.p(center), self.xy(size), mat, self.p(offset) if offset else None, key, stay, yaw)

    def rune(self, label, loc, doors, message="", height=56.0):
        return super().rune(label, self.p(loc), doors, message, height)

    def breakable(self, label, center, size, mat, health=260.0, explosive=False, yaw=0.0):
        return super().breakable(label, self.p(center), self.xy(size), mat, health, explosive, yaw)

    def spawns(self, tag, points, z=100.0):
        pts = [(q[0] * self.S, q[1] * self.S, q[2] if len(q) > 2 else z) for q in points]
        return super().spawns(tag, pts, z)

    def target(self, label, loc, yaw=0.0):
        return super().target(label, self.p(loc), yaw)

    def director(self, label, loc, tag, waves, finish, radius=5000.0, **kw):
        return super().director(label, self.p(loc), tag, waves, finish, radius * self.S, **kw)

    def trigger(self, label, loc, extent, director, message):
        return super().trigger(label, self.p(loc), self.xy(extent), director, message)

    def portal(self, label, loc, *args, **kw):
        return super().portal(label, self.p(loc), *args, **kw)

    def start(self, loc, yaw=0.0):
        return super().start(self.p(loc), yaw)

    def nav(self, center, half):
        return super().nav(self.p(center), self.xy(half))

    # -- kit meshes (final coordinates, never scaled)
    def mesh(self, piece, label, loc, yaw=0.0, scale=(1.0, 1.0, 1.0), sub="Geometri/Kit", mats=None):
        if piece not in self.meshes:
            self.meshes[piece] = EAL.load_asset(f"{KIT_DIR}/SM_CI_{piece}")
        sm = self.meshes[piece]
        if not sm:
            return None
        a = ACT.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
        comp = a.static_mesh_component
        comp.set_static_mesh(sm)
        theme = dict(self.theme, **(mats or {}))
        for slot, mat in theme.items():
            comp.set_material_by_name(unreal.Name(slot), self.mat(mat))
        a.set_actor_scale3d(unreal.Vector(*scale))
        return self.place(a, label, sub)


# ================================================================== kit structures (pre-scale coordinates in, scaled here)
def gallery(k, label, p0, p1, z, stairs=(), ground=0.0, support_every=2, avoid=None, rails=True, spawn_tag=None, spawn_n=0):
    """Walkable catwalk from p0 to p1 (x, y; pre-scale) with its deck at height z, column supports down to `ground`,
    and stairs at "start" / "end" (tuple of (end, run)): the stair foot lies `run` beyond that end on the gallery axis.
    Returns a function pos(t, dz) -> a point on the deck in final coordinates (t = 0..1)."""
    a = (p0[0] * k.S, p0[1] * k.S)
    b = (p1[0] * k.S, p1[1] * k.S)
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    yaw = math.degrees(math.atan2(dy, dx))
    n = max(1, int(math.ceil(L / 400.0)))
    step = L / n
    sx = step / 400.0          # stretch modules a little so n of them fill the span exactly
    with k.raw():
        for i in range(n):
            t = (i + 0.5) * step
            k.mesh("Catwalk", f"{label}_Yol_{i}", (a[0] + ux * t, a[1] + uy * t, z), yaw, (sx, 1.0, 1.0), sub=f"Geometri/Kit/{label}")
        col_h = z - 57.0 - ground
        if col_h > 60:
            for i in range(0, n + 1, support_every):
                t = i * step
                cx, cy = a[0] + ux * t, a[1] + uy * t
                if avoid and avoid(cx, cy):
                    continue
                k.mesh("Column", f"{label}_Ayak_{i}", (cx, cy, ground), yaw, (0.55, 0.55, col_h / 600.0), sub=f"Geometri/Kit/{label}")
        for i in range(n):
            t = (i + 0.5) * step
            k.mesh("Truss", f"{label}_Kiris_{i}", (a[0] + ux * t, a[1] + uy * t, z - 57.0 - 80.0), yaw, (sx, 1.0, 1.0),
                   sub=f"Geometri/Kit/{label}")
        for end, run in stairs:
            top = a if end == "start" else b
            d = -1.0 if end == "start" else 1.0
            foot = (top[0] + d * ux * run, top[1] + d * uy * run, ground)
            k.stairs(f"{label}_Merdiven_{end}", foot, (top[0], top[1], z), 300, k.theme["Slot0"], sub=f"Geometri/Kit/{label}")
    if spawn_tag and spawn_n:
        with k.raw():
            k.spawns(spawn_tag, [(a[0] + ux * L * (i + 0.5) / spawn_n, a[1] + uy * L * (i + 0.5) / spawn_n, z + 110) for i in range(spawn_n)])

    def pos(t, dz=45.0):
        return (a[0] + ux * L * t, a[1] + uy * L * t, z + dz)
    return pos


def raw_pickup(k, name, loc):
    with k.raw():
        return k.pickup(name, loc)


def row(k, piece, label, p0, p1, z, spacing, yaw_off=0.0, scale=(1.0, 1.0, 1.0), skip=None, offset=0.0, sub="Geometri/Kit"):
    """Kit pieces every `spacing` cm along p0 -> p1 (pre-scale), facing along the line (+yaw_off)."""
    a = (p0[0] * k.S, p0[1] * k.S)
    b = (p1[0] * k.S, p1[1] * k.S)
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, ny = -uy, ux
    yaw = math.degrees(math.atan2(uy, ux)) + yaw_off
    n = max(1, int(L // spacing))
    with k.raw():
        for i in range(n):
            t = (i + 0.5) * L / n
            x, y = a[0] + ux * t + nx * offset, a[1] + uy * t + ny * offset
            if skip and skip(x, y):
                continue
            k.mesh(piece, f"{label}_{i}", (x, y, z), yaw, scale, sub=sub)


def crenels(k, label, p0, p1, z, offset=0.0):
    row(k, "Crenel", f"{label}_Mazgal", p0, p1, z, 400.0, offset=offset, sub="Geometri/Kit/Mazgal")


# ================================================================== per-map upper levels and supply
def v10_map04(k):
    S = k.S
    X0, X1, Y = -8000.0, 8000.0, 5000.0
    for lab, p0, p1 in (("G", (X0, -Y), (X1, -Y)), ("K", (X0, Y), (X1, Y)), ("D", (X1, -Y), (X1, Y)), ("B", (X0, -Y), (X0, Y))):
        crenels(k, f"Sur_{lab}", p0, p1, 1400 + 12)
    # market galleries over both rows of stalls: an upper ring for spawns and a risky route
    g1 = gallery(k, "Pazar_Galeri_G", (-7000, -2500), (-2600, -2500), 450, stairs=(("end", 500),), spawn_tag="CISpawnS1", spawn_n=3)
    g2 = gallery(k, "Pazar_Galeri_K", (-7000, 2500), (-2600, 2500), 450, stairs=(("start", 500),), spawn_tag="CISpawnS1", spawn_n=3)
    raw_pickup(k, "Armor", g1(0.5)); raw_pickup(k, "BigHealth", g2(0.5))
    # church balcony south of the nave, overlooking the graveyard
    g3 = gallery(k, "Kilise_Balkon", (4400, -2200), (6200, -2200), 500, stairs=(("start", 560),), spawn_tag="CISpawnS3", spawn_n=2)
    raw_pickup(k, "Health", g3(0.7))
    with k.raw():
        k.mesh("Spire", "Kilise_Kulesi_Sivri", (6500 * S, 0, 3820), 0, (3.5, 3.5, 2.2), sub="Geometri/Kit")
        for y in (-1, 1):
            k.mesh("Spire", f"Kilise_Sivri_{y}", (7000 * S + 500, y * 1400, 1820), 0, (1.2, 1.2, 1.2), sub="Geometri/Kit")
    for name, loc in (("Health", (-6000, -400, 40)), ("Health", (1600, -300, 40)), ("Health", (5600, 400, 40)), ("Armor", (3000, 300, 40))):
        k.pickup(name, loc)


def v10_map05(k):
    S = k.S
    R_OUT, R_IN = 7000.0, 4200.0
    for s, axis in ((1, "x"), (-1, "x"), (1, "y"), (-1, "y")):
        p0, p1 = ((s * R_OUT, -R_OUT + 1000), (s * R_OUT, R_OUT - 1000)) if axis == "x" else ((-R_OUT + 1000, s * R_OUT), (R_OUT - 1000, s * R_OUT))
        crenels(k, f"Dis_Sur_{axis}{s}", p0, p1, 1300 + 12)
    # inner keep: rampart walks along the inside of the north and south walls
    g1 = gallery(k, "Ic_Sur_Yolu_K", (-3400, 3700), (3400, 3700), 650, stairs=(("start", 700),), spawn_tag="CISpawnW2", spawn_n=4)
    g2 = gallery(k, "Ic_Sur_Yolu_G", (-3400, -3700), (3400, -3700), 650, stairs=(("end", 700),), spawn_tag="CISpawnW2", spawn_n=4)
    raw_pickup(k, "BigHealth", g1(0.5)); raw_pickup(k, "Armor", g2(0.5))
    with k.raw():
        k.mesh("Spire", "Donjon_Sivri", (1200 * S, 0, 2220), 0, (6.0, 6.0, 3.0))
        for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
            k.mesh("Spire", f"Kule_Sivri_{i}", (sx * (R_OUT - 500) * S, sy * (R_OUT - 500) * S, 1820), 0, (3.0, 3.0, 2.0))
    for name, loc in (("Health", (0, -6300, 40)), ("Health", (6300, 0, 40)), ("Health", (0, 6300, 40)), ("Health", (-1500, 2000, 40)),
                      ("Armor", (-2000, -2000, 40))):
        k.pickup(name, loc)


def v10_map06(k):
    S = k.S
    H = 6500.0
    # the colonnade roofs become a walkable upper ring: a stair up to each, railings on the plaza side
    for s in (-1, 1):
        roof_top = 1271.0
        sx = 1000 * S * s
        with k.raw():
            k.stairs(f"Revak_Merdiven_{s}", (sx, s * 4180, 0), (sx, s * (4650 * S + 10), roof_top), 300, k.theme["Slot0"], sub="Geometri/Kit")
        row(k, "Railing", f"Revak_Korkuluk_{s}", (-4500, s * 4660), (4500, s * 4660), roof_top, 400.0,
            skip=lambda x, y, sx=sx: abs(x - sx) < 350, sub="Geometri/Kit/Korkuluk")
        k.spawns("CISpawnM", [(x, s * 5200, roof_top + 110) for x in (-3500, -1000, 2500)])
    raw_pickup(k, "BigHealth", k.p((-3000, 5200, 1271 + 45)))
    raw_pickup(k, "Armor", k.p((3000, -5200, 1271 + 45)))
    with k.raw():
        for i, y in enumerate((-2400, 0, 2400)):
            k.mesh("Spire", f"Saray_Sivri_{i}", ((H - 900) * S, y * S, 2620), 0, (5.0, 5.0, 3.0) if y == 0 else (4.0, 4.0, 2.4))
    for name, loc in (("Health", (-5000, 0, 40)), ("Health", (1000, -2000, 40)), ("Health", (1000, 2000, 40)), ("Health", (-3500, -1000, 40)),
                      ("Armor", (2000, 0, 40))):
        k.pickup(name, loc)


def v10_map07(k):
    # ossuary: mezzanines along the north and south walls
    for s in (-1, 1):
        g = gallery(k, f"Kemiklik_Asma_{s}", (-5500, s * 1300), (-3700, s * 1300), 420, stairs=(("end", 460),), spawn_tag="CISpawnC1", spawn_n=2)
        if s > 0:
            raw_pickup(k, "Armor", g(0.4))
    # burial chamber: galleries along the east and west walls
    for s in (-1, 1):
        g = gallery(k, f"Gomu_Galeri_{s}", (s * 1600, -6400), (s * 1600, -3600), 550, stairs=(("end", 600),), spawn_tag="CISpawnC3", spawn_n=3)
        raw_pickup(k, "BigHealth" if s > 0 else "Health", g(0.35))
    for name, loc in (("Health", (-8800, 300, 40)), ("Health", (-2000, 0, 40)), ("Health", (0, -2500, 40)), ("Armor", (300, -300, 40))):
        k.pickup(name, loc)


def v10_map08(k):
    S = k.S
    Dp = 400.0
    # two high catwalks over the black water, reached from the ring walkway at both ends
    pillars = lambda x, y: any(abs(x - i * 1000 * S) < 250 and abs(y - j * 1000 * S) < 250
                               for i in range(-5, 6) for j in range(-5, 6) if (i + j) % 2 == 0)
    for s in (-1, 1):
        g = gallery(k, f"Sarnic_Kopru_{s}", (-4500, s * 2500), (4500, s * 2500), 700, ground=-Dp,
                    stairs=(("start", 1000), ("end", 1000)), avoid=pillars, spawn_tag="CISpawnK", spawn_n=4)
        if s > 0:
            raw_pickup(k, "BigHealth", g(0.5)); raw_pickup(k, "Armor", g(0.2))
        else:
            raw_pickup(k, "Health", g(0.3)); raw_pickup(k, "Health", g(0.7))
    with k.raw():
        # rusty pipes along the north and south walls under the ceiling
        for s in (-1, 1):
            for i in range(-6, 7):
                k.mesh("Pipes", f"Boru_{s}_{i}", (i * 400 * S * 1.0, s * (6000 * S - 250), 1250), 0, (S, 1.0, 1.0), sub="Geometri/Kit/Boru")
    for name, loc in (("Health", (-1500, 0, 40)), ("Health", (1500, 0, 40)), ("Armor", (0, -1500, 40))):
        k.pickup(name, loc)


def v10_map09(k):
    S = k.S
    L, Wd = 7000.0, 2600.0
    PX0, PX1, PY0, PY1 = -1250.0, -750.0, 1800.0, 2300.0
    cellar = lambda x, y: PX0 * S - 250 < x < PX1 * S + 250 and PY0 * S - 250 < y < PY1 * S + 250
    # triforium: galleries along both aisles at 10 m, stairs up at the west end
    for s in (-1, 1):
        g = gallery(k, f"Triforium_{s}", (-6000, s * 2050), (5000, s * 2050), 1000, stairs=(("start", 1000),), avoid=cellar,
                    support_every=2, spawn_tag="CISpawnK1", spawn_n=5)
        raw_pickup(k, "BigHealth" if s > 0 else "Armor", g(0.55))
        raw_pickup(k, "Health", g(0.25))
        # stained-glass lancets on the aisle walls above the gallery (the glass slot uses the glowing rune wall)
        row(k, "Window", f"Vitray_{s}", (-6500, s * (Wd - 110)), (6500, s * (Wd - 110)), 1250, 2500.0, yaw_off=0.0,
            scale=(1.2, 1.0, 1.4), sub="Geometri/Kit/Vitray")
        # buttresses between the windows on the inner face
        row(k, "Buttress", f"Payanda_{s}", (-6000, s * (Wd - 100)), (6000, s * (Wd - 100)), 0, 2500.0, yaw_off=-90.0 * s,
            scale=(0.5, 0.8, 0.9), skip=cellar, sub="Geometri/Kit/Payanda")
    for name, loc in (("Health", (-2000, 0, 40)), ("Health", (2000, 0, 40)), ("Armor", (3500, 0, 40))):
        k.pickup(name, loc)


def v10_map10(k):
    S = k.S
    AX, AR = 5200.0, 4200.0
    # four perches on the throne ring (tangent galleries at 4.5 m) for spawns and a risky route
    for i, deg in enumerate((45, 135, 225, 315)):
        a = math.radians(deg)
        c = (AX + math.cos(a) * 3300, math.sin(a) * 3300)
        t = (-math.sin(a) * 600, math.cos(a) * 600)
        g = gallery(k, f"Taht_Kurtarma_{i}", (c[0] - t[0], c[1] - t[1]), (c[0] + t[0], c[1] + t[1]), 450, stairs=(("end", 520),),
                    spawn_tag="CISpawnT", spawn_n=2)
        raw_pickup(k, ("BigHealth", "Armor", "Armor", "Health")[i], g(0.5))
        if i == 3:
            raw_pickup(k, "Health", g(0.2))
    with k.raw():
        for i, y in enumerate((-900, 900)):
            k.mesh("Spire", f"Taht_Sivri_{i}", ((AX + 3800) * S, y * S, 1080), 0, (0.6, 0.6, 1.2))
    for name, loc in (("Health", (-9000, 4000, 40)), ("Health", (-7000, 0, 40)), ("Health", (-4500, -2000, 40)), ("Health", (-1500, 0, 40))):
        k.pickup(name, loc)


# ================================================================== v0.10.2: ambushes between the arenas
# Small groups of sleeping enemies (they wake on sight, like the old games' placed monsters) guard the supplies that
# lie outside every arena, so the walk from one fight to the next is a fight too. Never inside an arena's radius:
# its director would wait for them before the wave could end.
FODDER = ("Kultist", "Kosucu", "Bombaci", "Golge", "Yarasa")

# The cistern and the cathedral are one arena each, so no spot lies outside it. Their groups are placed by hand
# (unscaled x, y, floor z), away from the start. ACIArenaDirector does not wait for enemies that are still asleep.
HAND_AMBUSHES = {
    "MAP_08_Sarnic": ((5650, -5650, 0), (5650, 5650, 0), (-5650, -5650, 0), (0, 5650, 0)),
    "MAP_Demo": ((-10950, 0, 0), (6950, 0, 0), (11500, 0, 0)),
    "MAP_09_Katedral": ((4000, 2000, 0), (4000, -2000, 0), (6100, 1500, 240), (6100, -1500, 240)),
}


def _stand_spot(geo, x, y, z_floor):
    q = [x, y, z_floor + 100.0]
    near = geo.near(q, 200.0)
    if geo.inside(q, 70.0, near):
        return False
    fl = geo.floor(q, 300.0, near)
    return fl is not None and abs(fl[0] - 100.0) <= 30.0


def place_ambushes(k, name, groups=6):
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    data, _ = CHK.collect(world)
    geo = G.World(data["solids"])
    rng = random.Random("pusu" + name)
    arenas, kinds = [], []
    for d in ACT.get_all_level_actors():
        if isinstance(d, unreal.CIArenaDirector):
            c = d.get_actor_location()
            arenas.append((c.x, c.y, d.get_editor_property("arena_radius") + 300.0))
            for w in d.get_editor_property("waves"):
                for part in str(w).split(","):
                    t = part.split(":")[0].strip()
                    if t in FODDER and t not in kinds:
                        kinds.append(t)
    kinds = kinds or ["Kultist", "Kosucu"]
    classes = {t: EAL.load_blueprint_class(f"{M.ENEMY_DIR}/BP_Enemy_{t}") for t in kinds}
    starts = [q["loc"] for q in data["points"] if q["kind"] == "start"]
    # supplies first (a guarded prize), then lights and props along the corridors between the fights
    seeds = []
    for kind in ("pickup", "decor"):
        group = [q["loc"] for q in data["points"] if q["kind"] == kind]
        rng.shuffle(group)
        seeds += group
    hand = HAND_AMBUSHES.get(name)
    chosen = [(x * k.S, y * k.S, float(z)) for x, y, z in hand] if hand else []
    if hand:
        seeds, arenas = [], []
    for loc in seeds:
        if len(chosen) >= groups:
            break
        if not all(math.hypot(loc[0] - ax, loc[1] - ay) > ar for ax, ay, ar in arenas):
            continue
        if any(math.hypot(loc[0] - st[0], loc[1] - st[1]) < 1800 for st in starts):
            continue
        if not all(math.hypot(loc[0] - cx, loc[1] - cy) > 2500 for cx, cy, _ in chosen):
            continue
        top = [loc[0], loc[1], loc[2] + 60.0]
        fl = geo.floor(top, 900.0)
        if fl is None:
            continue
        chosen.append((loc[0], loc[1], top[2] - fl[0]))
    placed = 0
    for gi, (sx, sy, sz) in enumerate(chosen):
        size = rng.randint(3, 5)
        n = 0
        taken = []
        for tries in range(80 if hand else 40):
            if n >= size:
                break
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(150 if hand else 350, 950)
            x, y = sx + math.cos(a) * r, sy + math.sin(a) * r
            if hand and any(math.hypot(x - tx, y - ty) < 160 for tx, ty in taken):
                continue
            if not all(math.hypot(x - ax, y - ay) > ar - 200.0 for ax, ay, ar in arenas):
                continue
            if not _stand_spot(geo, x, y, sz):
                continue
            t = kinds[rng.randrange(len(kinds))]
            cls = classes.get(t)
            if not cls:
                continue
            e = ACT.spawn_actor_from_class(cls, unreal.Vector(x, y, sz + 120.0), unreal.Rotator(0.0, 0.0, math.degrees(a) + 180.0))
            if e:
                k.place(e, f"Pusu_{gi}_{n}_{t}", "Pusu")
                taken.append((x, y))
                n += 1
        placed += n
    flog(f"  {name}: {len(chosen)} pusu, {placed} dusman")


# ================================================================== v0.10.1: arena cover and pacing
# Every arena gets cover in its open floor: low walls to duck behind, full pillars that break sight lines and broken
# stumps. A piece goes only where the floor is the arena's own floor and nothing else stands within CLEAR cm, so no
# corridor, stair, door or spawn is ever blocked and the brutes (60 cm capsule) can walk round every piece.
CLEAR = 480.0
COVER_GAP = 750.0


def _open_spot(geo, pts, x, y, z_floor, placed):
    """True when (x, y) on the floor at z_floor has nothing standing up within CLEAR cm, and floor all round the piece.
    Probes sit 100 cm over the floor, so slabs below it (moats, pits, the floor itself) never count as obstacles."""
    if any(math.hypot(q["loc"][0] - x, q["loc"][1] - y) < 380 for q in pts):
        return False
    if not all(math.hypot(px - x, py - y) > COVER_GAP for px, py in placed):
        return False
    near = geo.near([x, y, z_floor + 100.0], CLEAR + 80)
    for r in (0.0, 220.0, CLEAR - 60):
        for i in range(1 if r == 0 else 8):
            a = 2 * math.pi * i / 8
            q = [x + math.cos(a) * r, y + math.sin(a) * r, z_floor + 100.0]
            if geo.inside(q, 60.0, near):
                return False
            if r <= 220.0:
                fl = geo.floor(q, 300.0, near)
                if fl is None or abs(fl[0] - 100.0) > 30.0:
                    return False      # an edge, a step or a pit right next to the piece
    return True


def _arena_floor(geo, c, radius):
    """Floor height of the arena: the most common floor top under a ring of samples (a fountain or an altar under the
    director must not lift the whole arena)."""
    tops = {}
    for ring in (0.0, 0.3, 0.5):
        for i in range(1 if ring == 0 else 12):
            a = 2 * math.pi * i / 12
            q = [c.x + math.cos(a) * radius * ring, c.y + math.sin(a) * radius * ring, c.z]
            fl = geo.floor(q, 1500.0)
            if fl is not None and fl[0] > 0:
                key = round((c.z - fl[0]) / 20.0) * 20.0
                tops[key] = tops.get(key, 0) + 1
    return max(tops, key=tops.get) if tops else None


def dress_arenas(k, name):
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    data, _ = CHK.collect(world)
    geo = G.World(data["solids"])
    rng = random.Random(name)
    mat = k.theme["Slot0"]
    trim = k.theme["Slot1"]
    total = 0
    everywhere = []                       # covers of every arena, so two overlapping arenas never stack pieces
    for d in ACT.get_all_level_actors():
        if not isinstance(d, unreal.CIArenaDirector):
            continue
        c = d.get_actor_location()
        radius = min(d.get_editor_property("arena_radius"), 4200.0)
        z0 = _arena_floor(geo, c, radius)
        if z0 is None:
            continue
        want = 6 if radius < 3000 else 9
        placed = []
        label = d.get_actor_label()
        for ring in (0.35, 0.55, 0.75, 0.9):
            n = 10
            off = rng.uniform(0, 2 * math.pi)
            for i in range(n):
                if len(placed) >= want:
                    break
                a = off + 2 * math.pi * i / n
                x, y = c.x + math.cos(a) * radius * ring, c.y + math.sin(a) * radius * ring
                if not _open_spot(geo, data["points"], x, y, z0, everywhere):
                    continue
                placed.append((x, y))
                everywhere.append((x, y))
                kind = len(placed) % 3
                yaw = math.degrees(a) + 90.0       # walls face the arena centre
                tag = f"{label}_Siper_{len(placed)}"
                with k.raw():
                    if kind == 0:                  # pillar: breaks sight lines
                        k.mesh("Column", tag, (x, y, z0), yaw, (0.9, 0.9, 0.75), sub="Geometri/Siper")
                    elif kind == 1:                # low wall with a cap: duck behind it
                        k.box(tag, (x, y, z0 + 70), (380, 80, 140), mat, yaw=yaw, sub="Geometri/Siper")
                        k.box(tag + "_Kapak", (x, y, z0 + 146), (400, 100, 12), trim, yaw=yaw, sub="Geometri/Siper")
                    else:                          # broken stump plus rubble
                        k.mesh("Column", tag, (x, y, z0), yaw, (1.0, 1.0, 0.3), sub="Geometri/Siper")
                        k.box(tag + "_Moloz", (x + 140, y - 90, z0 + 30), (110, 90, 60), mat, yaw=yaw + 25, sub="Geometri/Siper")
        total += len(placed)
    flog(f"  {name}: {total} siper")


# Pacing: big arenas stream their waves instead of dumping 30 enemies at once, and give a longer breather after
# each cleared wave (resupply comes then). Enemy counts follow the difficulty in C++ (ACIArenaDirector::QueueFrom).
def pace_directors():
    for d in ACT.get_all_level_actors():
        if not isinstance(d, unreal.CIArenaDirector):
            continue
        waves = [str(w) for w in d.get_editor_property("waves")]
        boss = any(b in w for w in waves for b in ("Kolos", "Rahibe", "KisKrali", "Boss:"))
        cap = 22 if boss else 18
        ma = d.get_editor_property("max_alive")
        d.set_editor_property("max_alive", cap if ma <= 0 else min(ma, cap))
        # v0.10.2 classic tempo: a short breath after a wave (the resupply lands then), no long wait before the first
        d.set_editor_property("time_between_waves", 3.0 if len(waves) >= 3 else 2.5)
        d.set_editor_property("first_wave_delay", 1.5)
        d.set_editor_property("spawn_interval", 0.4)


# v0.10.2: tighter again (was 1.1-1.25): less walking between fights, closer to the old maps' density
MAPS10 = {4: (1.1, "snow", v10_map04), 5: (1.05, "snow", v10_map05), 6: (1.05, "snow", v10_map06), 7: (1.1, "crypt", v10_map07),
          8: (1.05, "dark", v10_map08), 9: (1.1, "church", v10_map09), 10: (1.0, "ice", v10_map10),
          11: (1.0, "snow", lambda k: None)}
M.MAP_BUILDERS[11] = ("MAP_Demo", lambda k: DEMO.map_demo(k, sys.modules[__name__]))   # the demo chapter ("chapter 0")


def build_maps(only=None):
    classes = M.pickup_classes()
    for num, (S, theme, extra) in MAPS10.items():
        if only is not None and num != only:
            continue
        name, fn = M.MAP_BUILDERS[num]
        try:
            if not load_map(name):
                continue
            clear_built()
            M.RNG.seed(9 + num)    # a stable layout per map, whichever maps are rebuilt
            k = ScaledKit(classes, S, theme)
            fn(k)
            extra(k)
            dress_arenas(k, name)
            pace_directors()
            place_ambushes(k, name)
            fix_placements(name)
            save_map()
            flog(f"{name}: x{S} genis, ust kat + ikmal eklendi")
        except Exception:
            flog(f"HATA {name}:\n{traceback.format_exc()}")


# ================================================================== placement fix (spawns, pickups, decor inside geometry)
def fix_placements(name):
    """Move every spawn point, pickup, player start and blocking decor sprite that sits inside a solid or over a
    drop to the nearest clear spot on the same level (Scripts/Unreal/ci_geom.py). Sprites that find none are removed."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    data, actors = CHK.collect(world)
    geo = G.World(data["solids"])
    moved, removed, left = 0, 0, []
    for pt, actor in zip(data["points"], actors):
        if not G.problems(geo, pt):
            continue
        d = G.find_free(geo, pt)
        if d:
            loc = actor.get_actor_location()
            actor.set_actor_location(unreal.Vector(loc.x + d[0], loc.y + d[1], loc.z + d[2]), False, False)
            moved += 1
        elif pt["kind"] == "decor":
            ACT.destroy_actor(actor)
            removed += 1
        else:
            left.append(f"{pt['label']} {[round(v) for v in pt['loc']]}")
    flog(f"  {name}: {moved} yer degistirdi, {removed} dekor silindi" + (f", COZULEMEDI: {left}" if left else ""))


# ================================================================== MAP_Arena (chapters 1-3)
def patch_arena():
    classes = M.pickup_classes()
    if not load_map("MAP_Arena"):
        return
    for a in ACT.get_all_level_actors():
        if str(a.get_folder_path()).startswith("Harita/V10") or a.get_actor_label().startswith("V10_"):
            ACT.destroy_actor(a)
    k = ScaledKit(classes, 1.0, "arena")
    k.folder = "Harita/V10"
    n = 0
    for a in ACT.get_all_level_actors():
        if isinstance(a, unreal.CIArenaDirector):
            a.set_editor_property("resupply_per_wave", 7)
            n += 1
    # chapter 1: a catwalk bridge from the east balcony to the west one (balcony floors at 360)
    HALF, LEDGE = 4000.0, 360.0
    g = gallery(k, "V10_Kopru", (-1600, -(HALF - 800)), (-1600, HALF - 800), LEDGE, support_every=4)
    raw_pickup(k, "Bullets", g(0.35)); raw_pickup(k, "Bullets", g(0.65))
    for y in (-700, 700):
        k.pickup("Bullets", (-2900, y, 40))
    k.spawns("CISpawn", [g(0.25, 110), g(0.75, 110)])
    # chapter 2 (castle hall, x + 20000)
    OX, HW, GAL_H = 20000.0, 1900.0, 450.0
    for name, loc in (("Bullets", (-4300, 350, 40)), ("Bullets", (-4300, -350, 40)), ("Shells", (3200, 500, 40)), ("Shells", (3200, -500, 40)),
                      ("Shells", (1000, HW - 250, GAL_H + 45))):
        k.pickup(name, (OX + loc[0], loc[1], loc[2]))
    # chapter 3 (tower, x + 40000; floors at 0 / 900 / 1800 / 2700)
    OX2, f = 40000.0, (0.0, 900.0, 1800.0, 2700.0)
    for name, loc in (("Belt", (1200, 1500, f[0] + 40)), ("Shells", (-1200, -1500, f[0] + 40)), ("Belt", (1200, 1600, f[1] + 40)),
                      ("Shells", (-1200, -1500, f[1] + 40)), ("Health", (-1200, 1500, f[2] + 40)), ("Health", (1500, 1800, f[3] + 40))):
        k.pickup(name, (OX2 + loc[0], loc[1], loc[2]))
    dress_arenas(k, "MAP_Arena")
    pace_directors()
    fix_placements("MAP_Arena")
    save_map()
    flog(f"MAP_Arena: {n} yonetici resupply=7, kopru + ek ikmal")


# ================================================================== main
def patch_enemy_bps():
    """v0.10.2 stat changes on the existing enemy Blueprints (the full sprite rebuild is not needed for them)."""
    arena = load_arena_module()
    for t in ("Kultist", "PasRahibi"):
        stats = dict(arena["ENEMIES"][t][3])
        keys = ("projectile_speed", "attack_cooldown", "pattern_attacks", "helper_types", "helper_count", "helper_interval", "helper_max")
        values = {key: stats[key] for key in keys if key in stats}
        bp = EAL.load_asset(f"{M.ENEMY_DIR}/BP_Enemy_{t}")
        if bp:
            M.set_defaults(bp, values)
            EAL.save_loaded_asset(bp, False)
            flog(f"  BP_Enemy_{t}: {sorted(values)}")


def main(argv):
    with open(LOG_PATH, "w", encoding="utf-8") as f:
        f.write("Cold Inferno v0.10\n")
    only = next((int(a) for a in argv if a.isdigit()), None)
    maps_only = "maps" in argv
    steps = [("Sprite + dusmanlar", rebuild_sprites)] if not maps_only else []
    if maps_only:
        steps.append(("UI dokulari", lambda: flog(f"  {M.import_folder('UI')} UI dokusu")))   # v0.10.2 achievement icons
    if "sprites" in argv:
        steps.append(("Dusman BP", patch_enemy_bps))
    else:
        steps += [("Kit", import_kit), ("Dusman BP", patch_enemy_bps)]
    if only is None and "sprites" not in argv:
        steps.append(("Arena", patch_arena))
    if "sprites" not in argv:
        steps.append(("Haritalar", lambda: build_maps(only)))
    for title, fn in steps:
        flog(f"== {title}")
        try:
            fn()
        except Exception:
            flog(f"HATA {title}:\n{traceback.format_exc()}")
    EAL.save_directory(ROOT, only_if_is_dirty=True, recursive=True)
    flog("v0.10 bitti")


if __name__ == "__main__" or "ci_v10_run" in sys.argv:
    main(sys.argv[1:])
