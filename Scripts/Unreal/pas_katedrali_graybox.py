"""
Pas Katedrali (E1M1) - graybox builder for Unreal Engine 5.

What it builds in the CURRENTLY OPEN level:
  - 6 areas from the level design doc + corridors, the shortcut loop and 3 secret alcoves
  - Cultist / runner / heavy / rifleman / boss spawn markers (TargetPoint actors)
  - Pickup markers (health, armor, ammo, red key)
  - Trigger boxes for the ambush, waves, boss and the level exit
  - Placeholder doors (red door, shortcut door, exit door, breakable secret walls)
  - PlayerStart, NavMeshBoundsVolume, coloured point lights, a bell landmark

How to run:
  1. Edit > Plugins: enable "Python Editor Script Plugin" and "Editor Scripting Utilities", restart.
  2. File > New Level > Basic (or open an empty test level).
  3. Tools > Execute Python Script... and pick this file.
  Running it again deletes the previous build (everything in the "PasKatedrali" outliner folder) first.
  One Ctrl+Z undoes the whole build.

Units: 1 uu = 1 cm. X = north, Y = east, Z = up.
"""
import math
import unreal

ROOT = "PasKatedrali"
T = 50            # wall thickness
DOOR_H = 450      # height of door openings

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
CUBE = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cube.Cube")
CYL = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cylinder.Cylinder")

stats = {"mesh": 0, "spawn": 0, "pickup": 0, "trigger": 0, "light": 0}


# ---------------------------------------------------------------- materials
def make_material(name, rgb):
    """Material instance of the engine's basic shape material with a flat colour."""
    path = f"/Game/{ROOT}/Materials"
    full = f"{path}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(full):
        mi = unreal.EditorAssetLibrary.load_asset(full)
    else:
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        mi = tools.create_asset(name, path, unreal.MaterialInstanceConstant,
                                unreal.MaterialInstanceConstantFactoryNew())
        parent = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/BasicShapeMaterial")
        unreal.MaterialEditingLibrary.set_material_instance_parent(mi, parent)
    unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
        mi, "Color", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    unreal.EditorAssetLibrary.save_loaded_asset(mi)
    return mi


# ---------------------------------------------------------------- helpers
def clear_previous():
    for a in actors.get_all_level_actors():
        if str(a.get_folder_path()).startswith(ROOT):
            actors.destroy_actor(a)


def place(actor, label, folder):
    actor.set_actor_label(label)
    actor.set_folder_path(f"{ROOT}/{folder}")
    return actor


def box(label, folder, x, y, z, sx, sy, sz, mat=None, rot=None, mesh=None):
    """Cube centred on (x, y, z) with size (sx, sy, sz) in uu."""
    a = actors.spawn_actor_from_object(mesh or CUBE, unreal.Vector(x, y, z),
                                       rot or unreal.Rotator(0, 0, 0))
    a.set_actor_scale3d(unreal.Vector(sx / 100.0, sy / 100.0, sz / 100.0))
    if mat:
        a.static_mesh_component.set_material(0, mat)
    stats["mesh"] += 1
    return place(a, label, folder)


def segments(lo, hi, gaps):
    """Split [lo, hi] into pieces, leaving out (centre, width) gaps."""
    cuts = sorted((c - w / 2.0, c + w / 2.0) for c, w in gaps)
    out, cur = [], lo
    for a, b in cuts:
        if a > cur:
            out.append((cur, a))
        cur = max(cur, b)
    if cur < hi:
        out.append((cur, hi))
    return out


def wall_line(name, folder, axis, fixed, lo, hi, h, gaps, mat):
    """A wall running along `axis` ('x' or 'y') at the other coordinate `fixed`, with door gaps."""
    for i, (a, b) in enumerate(segments(lo, hi, gaps)):
        mid, length = (a + b) / 2.0, b - a
        if axis == "x":
            box(f"{name}_Duvar{i}", folder, mid, fixed, h / 2.0, length, T, h, mat)
        else:
            box(f"{name}_Duvar{i}", folder, fixed, mid, h / 2.0, T, length, h, mat)
    for j, (c, w) in enumerate(gaps):  # lintel above each door
        if h > DOOR_H:
            lh = h - DOOR_H
            if axis == "x":
                box(f"{name}_Lento{j}", folder, c, fixed, DOOR_H + lh / 2.0, w, T, lh, mat)
            else:
                box(f"{name}_Lento{j}", folder, fixed, c, DOOR_H + lh / 2.0, T, w, lh, mat)


def room(name, cx, cy, sx, sy, h, doors=None, floor_mat=None, wall_mat=None):
    """Floor + 4 walls. doors = {'S'|'N'|'W'|'E': [(centre, width), ...]}.
    S = low X, N = high X (these walls run along Y); W = low Y, E = high Y (run along X)."""
    doors = doors or {}
    box(f"{name}_Zemin", name, cx, cy, -25, sx, sy, 50, floor_mat)
    x0, x1, y0, y1 = cx - sx / 2.0, cx + sx / 2.0, cy - sy / 2.0, cy + sy / 2.0
    wall_line(f"{name}_G", name, "y", x0, y0 - T / 2.0, y1 + T / 2.0, h, doors.get("S", []), wall_mat)
    wall_line(f"{name}_K", name, "y", x1, y0 - T / 2.0, y1 + T / 2.0, h, doors.get("N", []), wall_mat)
    wall_line(f"{name}_B", name, "x", y0, x0, x1, h, doors.get("W", []), wall_mat)
    wall_line(f"{name}_D", name, "x", y1, x0, x1, h, doors.get("E", []), wall_mat)


def corridor(name, axis, a0, a1, fixed, width, h, floor_mat=None, wall_mat=None):
    """Floor + two side walls along `axis` from a0 to a1, centred on `fixed`."""
    mid, length = (a0 + a1) / 2.0, abs(a1 - a0)
    if axis == "x":
        box(f"{name}_Zemin", name, mid, fixed, -25, length, width, 50, floor_mat)
        for side, off in (("B", -1), ("D", 1)):
            box(f"{name}_{side}", name, mid, fixed + off * (width + T) / 2.0, h / 2.0, length, T, h, wall_mat)
    else:
        box(f"{name}_Zemin", name, fixed, mid, -25, width, length, 50, floor_mat)
        for side, off in (("G", -1), ("K", 1)):
            box(f"{name}_{side}", name, fixed + off * (width + T) / 2.0, mid, h / 2.0, T, length, h, wall_mat)


def marker(label, folder, x, y, z=100, yaw=0):
    a = actors.spawn_actor_from_class(unreal.TargetPoint, unreal.Vector(x, y, z), unreal.Rotator(0, 0, yaw))
    return place(a, label, folder)


def spawn(kind, area, x, y, z=100, n=1):
    stats["spawn"] += 1
    return marker(f"Spawn_{kind}_{area}_{n:02d}", f"Spawnlar/{area}", x, y, z)


def pickup(kind, area, x, y, z=60, n=1):
    stats["pickup"] += 1
    return marker(f"Pickup_{kind}_{area}_{n:02d}", f"Pickuplar/{area}", x, y, z)


def ring(kind, area, cx, cy, radius, count, start=1, z=100, phase=0.0):
    """`count` spawn markers on a circle; returns the next running number."""
    for i in range(count):
        ang = phase + 2 * math.pi * i / count
        spawn(kind, area, cx + math.cos(ang) * radius, cy + math.sin(ang) * radius, z, start + i)
    return start + count


def trigger(label, x, y, z, sx, sy, sz):
    a = actors.spawn_actor_from_class(unreal.TriggerBox, unreal.Vector(x, y, z), unreal.Rotator(0, 0, 0))
    comp = a.get_component_by_class(unreal.BoxComponent)
    comp.set_box_extent(unreal.Vector(sx / 2.0, sy / 2.0, sz / 2.0), True)
    stats["trigger"] += 1
    return place(a, label, "Tetikleyiciler")


def light(label, x, y, z, rgb, intensity=5000, radius=2500):
    a = actors.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, z), unreal.Rotator(0, 0, 0))
    comp = a.get_component_by_class(unreal.PointLightComponent)
    comp.set_light_color(unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    comp.set_intensity(intensity)
    comp.set_attenuation_radius(radius)
    stats["light"] += 1
    return place(a, label, "Isiklar")


def label_text(text, x, y, z, yaw=0):
    a = actors.spawn_actor_from_class(unreal.TextRenderActor, unreal.Vector(x, y, z), unreal.Rotator(0, 0, yaw))
    comp = a.get_component_by_class(unreal.TextRenderComponent)
    comp.set_text(text)
    comp.set_editor_property("world_size", 90.0)
    comp.set_text_render_color(unreal.Color(r=255, g=220, b=170, a=255))
    return place(a, f"Etiket_{text.split(' ')[0]}", "Etiketler")


def ramp(label, folder, x0, y0, z0, yaw, length, rise, width, mat):
    """Sloped slab starting at (x0, y0, z0), heading `yaw` degrees (0 = +X, 90 = +Y)."""
    pitch = math.degrees(math.atan2(rise, length))
    slope = math.hypot(length, rise)
    dx, dy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cx, cy, cz = x0 + dx * length / 2.0, y0 + dy * length / 2.0, z0 + rise / 2.0 - 25
    box(label, folder, cx, cy, cz, slope, width, 50, mat, unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))


# ---------------------------------------------------------------- build
def build():
    clear_previous()

    # turquoise / blue world; red (key, doors) and gold (secrets) stay warm so they stand out
    FLOOR = make_material("MI_Turkuaz_Zemin", (0.010, 0.045, 0.055))
    WALL = make_material("MI_Turkuaz_Duvar", (0.020, 0.190, 0.210))
    RUST = make_material("MI_Turkuaz_Metal", (0.010, 0.090, 0.160))
    RED = make_material("MI_Kirmizi", (0.70, 0.05, 0.05))
    GREEN = make_material("MI_Yesil_Cikis", (0.10, 0.55, 0.15))
    SECRET = make_material("MI_Gizli_Duvar", (0.45, 0.32, 0.06))

    # 1 - Inis Rampasi (start) ------------------------------------------
    room("1_InisRampasi", 0, 0, 1600, 1200, 600, {"N": [(0, 600)]}, FLOOR, WALL)
    box("Cikarma_Gemisi_Rampa", "1_InisRampasi", -500, 0, 40, 500, 500, 80, RUST)
    corridor("Koridor_1_2", "x", 800, 1750, 0, 600, 600, FLOOR, WALL)
    box("Bariyer", "Koridor_1_2", 1150, 0, 60, 80, 560, 120, RUST)
    for i, yy in enumerate((-180, 0, 180), 1):
        spawn("Kultist", "1_InisRampasi", 1500, yy, n=i)
    ps = actors.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(-500, 0, 200), unreal.Rotator(0, 0, 0))
    place(ps, "PlayerStart_E1M1", "Oyuncu")
    pickup("Mermi_Kucuk", "1_InisRampasi", 400, 450)
    label_text("1 · Inis Rampasi", 750, -500, 300, 180)

    # 2 - Avlu ------------------------------------------------------------
    room("2_Avlu", 3000, 0, 2500, 2500, 900,
         {"S": [(0, 600)], "N": [(0, 700), (900, 500)], "E": [(3000, 500)]}, FLOOR, WALL)
    box("Balkon", "2_Avlu", 3000, -1050, 425, 2000, 400, 50, WALL)          # west balcony, top at 450
    spawn("Tufekci", "2_Avlu", 2600, -1050, 550, 1)
    spawn("Tufekci", "2_Avlu", 3400, -1050, 550, 2)
    ring("Kultist", "2_Avlu", 3000, 150, 700, 6)
    pickup("Zirh_Orta", "2_Avlu", 3000, 0)                                  # in the open, risky
    pickup("Can_Kucuk", "2_Avlu", 1900, 1100)
    pickup("Mermi_Kucuk", "2_Avlu", 1900, -1100, n=1)
    pickup("Mermi_Kucuk", "2_Avlu", 4100, -1100, n=2)
    # secret 2: roof ledge reached by crate steps (UE default jump clears ~90 uu)
    for i, hh in enumerate((80, 160, 240), 1):
        box(f"Sandik_{i}", "Gizli/CatiCikintisi", 3400 + i * 150, 700, hh / 2.0, 150, 150, hh, RUST)
    box("Gizli_CatiCikintisi", "Gizli/CatiCikintisi", 4000, 700, 295, 400, 400, 50, SECRET)
    pickup("Gizli_Mermi_Ability", "2_Avlu", 4000, 700, 380)
    for i, (xx, yy) in enumerate(((2200, 600), (2400, -600), (3600, -400), (3800, 300)), 1):
        spawn("Kultist_Donus", "2_Avlu", xx, yy, n=i)                          # appear on the way back
    label_text("2 · Avlu", 1800, -1150, 350, 0)

    # 2->3 connector + 3 Dokumhane Koridoru --------------------------------
    corridor("Koridor_2_3", "x", 4250, 5800, 0, 700, 600, FLOOR, WALL)
    room("3_Dokumhane", 6200, 900, 800, 3800, 700,
         {"S": [(0, 700)], "E": [(6200, 600)], "W": [(6200, 400)]}, FLOOR, RUST)
    for i, yy in enumerate((-300, 300, 900, 1500), 1):                        # explosive barrels
        box(f"Varil_{i}", "3_Dokumhane", 6550, yy, 60, 90, 90, 120, RED, mesh=CYL)
    spawn("Kosucu", "3_Dokumhane", 5900, 1100, n=1)
    spawn("Kosucu", "3_Dokumhane", 6500, 1200, n=2)
    spawn("Kosucu", "3_Dokumhane", 5900, 1700, n=3)
    spawn("Kosucu", "3_Dokumhane", 6500, 1800, n=4)
    spawn("Agir", "3_Dokumhane", 6200, 2500, n=1)                             # alone at the far end
    pickup("Can_Kucuk", "3_Dokumhane", 5900, 200, n=1)
    pickup("Can_Kucuk", "3_Dokumhane", 6500, 1450, n=2)
    pickup("Mermi_Buyuk", "3_Dokumhane", 6200, 2000)
    # secret 1: cracked wall on the west side
    box("Gizli_CatlakDuvar_KirilabilirDuvar", "Gizli/CatlakDuvar", 6200, -1000, DOOR_H / 2.0, 400, T, DOOR_H, SECRET)
    room("Gizli_CatlakDuvar_Oda", 6200, -1325, 500, 650, 500, {"E": [(6200, 400)]}, FLOOR, WALL)
    pickup("Gizli_Zirh_Buyuk", "3_Dokumhane", 6200, -1450)
    label_text("3 · Dokumhane", 5900, -900, 350, 90)

    # 3->4 connector + 4 Can Kulesi ----------------------------------------
    corridor("Koridor_3_4", "y", 2800, 3500, 6200, 600, 600, FLOOR, WALL)
    room("4_CanKulesi", 6500, 4500, 2000, 2000, 2400,
         {"W": [(6200, 600)], "S": [(4000, 500)]}, FLOOR, WALL)
    # spiral ramp: 4 segments, 300 uu rise each, landings in the corners
    W_R = 400
    land = {"A": (7300, 3700, 0), "B": (7300, 5300, 300), "C": (5700, 5300, 600),
            "D": (5700, 3700, 900), "E": (7300, 3700, 1200)}
    for k in ("B", "C", "D", "E"):
        lx, ly, lz = land[k]
        box(f"Sahanlik_{k}", "4_CanKulesi", lx, ly, lz - 25, W_R, W_R, 50, WALL)
    ramp("Rampa_1", "4_CanKulesi", 7300, 3900, 0, 90, 1200, 300, W_R, RUST)
    ramp("Rampa_2", "4_CanKulesi", 7100, 5300, 300, 180, 1200, 300, W_R, RUST)
    ramp("Rampa_3", "4_CanKulesi", 5700, 5100, 600, 270, 1200, 300, W_R, RUST)
    ramp("Rampa_4", "4_CanKulesi", 5900, 3700, 900, 0, 1200, 300, W_R, RUST)
    pickup("Anahtar_Kirmizi", "4_CanKulesi", 7300, 3700, 1260)
    box("Can_Landmark", "4_CanKulesi", 6500, 4500, 2300, 500, 500, 600, RUST, mesh=CYL)
    # ambush when the key is taken
    for i, (lk, dx) in enumerate((("B", -100), ("B", 100), ("C", -100), ("C", 100)), 1):
        lx, ly, lz = land[lk]
        spawn("Kultist_Pusu", "4_CanKulesi", lx + dx, ly, lz + 100, n=i)
    spawn("Kosucu_Pusu", "4_CanKulesi", 6500, 4500, 100, n=1)
    spawn("Kosucu_Pusu", "4_CanKulesi", 6800, 4200, 100, n=2)
    pickup("Can_Buyuk", "4_CanKulesi", 6500, 4800)
    pickup("Zirh_Kucuk", "4_CanKulesi", 5700, 5300, 660)
    pickup("Mermi_Kucuk", "4_CanKulesi", 7300, 5300, 360, n=1)
    pickup("Mermi_Kucuk", "4_CanKulesi", 5700, 3700, 960, n=2)
    label_text("4 · Can Kulesi", 5600, 4200, 400, 90)

    # shortcut loop: tower -> junction 1 -> long leg -> junction 2 -> Avlu north wall
    box("Kapi_Kisayol", "Kapilar", 5450, 4000, DOOR_H / 2.0, T, 500, DOOR_H, RED)
    corridor("Kisayol_1", "x", 5300, 5500, 4000, 500, 600, FLOOR, WALL)
    room("Kisayol_Kavsak1", 5000, 4000, 600, 600, 600, {"N": [(4000, 500)], "W": [(5000, 500)]}, FLOOR, WALL)
    corridor("Kisayol_2", "y", 1200, 3700, 5000, 500, 600, FLOOR, WALL)
    room("Kisayol_Kavsak2", 5000, 900, 600, 600, 600, {"E": [(5000, 500)], "S": [(900, 500)]}, FLOOR, WALL)
    corridor("Kisayol_3", "x", 4250, 4700, 900, 500, 600, FLOOR, WALL)

    # 5 Ana Nef (red door) -------------------------------------------------
    corridor("Koridor_KirmiziKapi", "y", 1250, 2500, 3000, 500, 600, FLOOR, WALL)
    box("Kapi_Kirmizi", "Kapilar", 3000, 1700, DOOR_H / 2.0, 500, T, DOOR_H, RED)
    room("5_AnaNef", 3000, 4500, 3000, 4000, 1400,
         {"W": [(3000, 500)], "E": [(3000, 600)]}, FLOOR, WALL)
    for i, (xx, yy) in enumerate(((2000, 3300), (4000, 3300), (2000, 5700), (4000, 5700)), 1):
        box(f"Sutun_{i}", "5_AnaNef", xx, yy, 700, 300, 300, 1400, WALL)       # cover pillars
    n = ring("Kultist_D1", "5_AnaNef", 3000, 4500, 1300, 10)
    spawn("Tufekci_D1", "5_AnaNef", 1700, 4500, n=1)
    spawn("Tufekci_D1", "5_AnaNef", 4300, 4500, n=2)
    for i, yy in enumerate((2900, 3200, 5800, 6100), 1):                      # wave 2 from both sides
        spawn("Kosucu_D2", "5_AnaNef", 3000 + (300 if i % 2 else -300), yy, n=i)
    ring("Kultist_D2", "5_AnaNef", 3000, 4500, 1100, 6, phase=0.3)
    spawn("Agir_D3", "5_AnaNef", 1800, 4500, n=1)
    spawn("Agir_D3", "5_AnaNef", 4200, 4500, n=2)
    spawn("Tufekci_D3", "5_AnaNef", 3000, 2900, n=1)
    spawn("Tufekci_D3", "5_AnaNef", 3000, 6100, n=2)
    ring("Kultist_D3", "5_AnaNef", 3000, 4500, 1400, 8, phase=0.2)
    pickup("Can_Kucuk", "5_AnaNef", 1700, 2800, n=1)
    pickup("Can_Kucuk", "5_AnaNef", 4300, 6200, n=2)
    pickup("D3_Can_Buyuk", "5_AnaNef", 3000, 4400)
    pickup("D3_Zirh_Buyuk", "5_AnaNef", 3000, 4600)
    for i, (xx, yy) in enumerate(((1700, 6200), (4300, 2800), (2200, 4500)), 1):
        pickup("Mermi_Kucuk", "5_AnaNef", xx, yy, n=i)
    pickup("Mermi_Buyuk", "5_AnaNef", 3800, 4500)
    label_text("5 · Ana Nef", 1600, 2650, 500, 90)

    # 6 Sunak + exit -------------------------------------------------------
    corridor("Koridor_5_6", "y", 6500, 8000, 3000, 600, 600, FLOOR, WALL)
    room("6_Sunak", 3000, 9000, 2000, 2000, 1200,
         {"W": [(3000, 600)], "N": [(9000, 500)], "E": [(3000, 400)]}, FLOOR, WALL)
    box("Sunak", "6_Sunak", 3550, 9000, 60, 200, 400, 120, RUST)
    spawn("Boss_PasRahibi", "6_Sunak", 3300, 9400, n=1)
    pickup("Can_Kucuk", "6_Sunak", 2200, 8200, n=1)
    pickup("Can_Kucuk", "6_Sunak", 2200, 9800, n=2)
    pickup("Mermi_Kucuk", "6_Sunak", 3800, 8200, n=1)
    pickup("Mermi_Kucuk", "6_Sunak", 3800, 9800, n=2)
    # secret 3: organ pipes behind the east wall
    box("Gizli_OrgBorulari_KirilabilirDuvar", "Gizli/OrgBorulari", 3000, 10000, DOOR_H / 2.0, 400, T, DOOR_H, SECRET)
    for i, xx in enumerate((2300, 2500, 3500, 3700), 1):
        box(f"OrgBorusu_{i}", "6_Sunak", xx, 9900, 500, 120, 120, 1000, RUST, mesh=CYL)
    room("Gizli_OrgBorulari_Oda", 3000, 10325, 500, 650, 500, {"W": [(3000, 400)]}, FLOOR, WALL)
    pickup("Gizli_MaksCan", "6_Sunak", 3000, 10450)
    box("Kapi_Cikis", "Kapilar", 4050, 9000, DOOR_H / 2.0, T, 500, DOOR_H, GREEN)
    corridor("Koridor_Cikis", "x", 4000, 4800, 9000, 500, 600, FLOOR, WALL)
    room("Cikis", 5200, 9000, 800, 800, 500, {"S": [(9000, 500)]}, FLOOR, GREEN)
    label_text("6 · Sunak", 2100, 8100, 400, 90)

    # triggers -------------------------------------------------------------
    trigger("Trigger_Avlu_Giris", 1950, 0, 200, 300, 600, 400)
    trigger("Trigger_Dokumhane_Kosucular", 6200, 900, 200, 700, 300, 400)
    trigger("Trigger_Pusu_AnahtarAlindi", 7300, 3700, 1350, 400, 400, 300)
    trigger("Trigger_Avlu_Donus", 5000, 900, 200, 500, 500, 400)
    trigger("Trigger_Nef_Dalgalar", 3000, 2900, 200, 600, 600, 400)
    trigger("Trigger_Sunak_Boss", 3000, 8300, 200, 600, 600, 400)
    trigger("Trigger_BolumSonu", 5200, 9000, 200, 600, 600, 400)

    # lights: cyan = the way forward, green = enemy ground, red = key/door -------
    WARM, GRN, REDL = (0.35, 0.95, 1.0), (0.35, 1.0, 0.4), (1.0, 0.1, 0.08)  # WARM = cyan path light
    light("Isik_Inis", 0, 0, 500, WARM)
    light("Isik_Avlu", 3000, 0, 800, WARM, 8000, 3000)
    light("Isik_Avlu_Balkon", 3000, -1050, 700, GRN, 3000, 1500)
    light("Isik_Dokumhane_1", 6200, 0, 600, (0.2, 0.5, 1.0), 6000)
    light("Isik_Dokumhane_2", 6200, 2000, 600, GRN, 4000)
    light("Isik_Kule_Anahtar", 7300, 3700, 1500, REDL, 6000, 1500)
    light("Isik_Kule_Taban", 6500, 4500, 800, WARM, 6000, 2500)
    light("Isik_KirmiziKapi", 3000, 1900, 400, REDL, 4000, 1000)
    light("Isik_Nef", 3000, 4500, 1300, WARM, 15000, 4000)
    light("Isik_Sunak", 3550, 9000, 900, REDL, 8000, 2500)
    light("Isik_Cikis", 5200, 9000, 400, GRN, 4000, 1000)

    # navigation for enemy AI (press P in the viewport to check) -----------
    nav = actors.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(4000, 4500, 1200),
                                        unreal.Rotator(0, 0, 0))
    nav.set_actor_scale3d(unreal.Vector(55, 65, 14))   # default brush is 200 uu
    place(nav, "NavMeshBounds_E1M1", "Navigasyon")

    unreal.log(f"[PasKatedrali] tamamlandi: {stats}")


with unreal.ScopedEditorTransaction("Pas Katedrali graybox"):
    build()
