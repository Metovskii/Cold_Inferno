"""Cold Inferno - modular level kit (gothic stone + frozen iron), exported as FBX for Unreal.

Every piece stands on z = 0, is centred on X/Y and runs along +X where it has a length. Units are
metres (Unreal imports them as centimetres x 100). Material slots are named Slot0, Slot1, ...;
Scripts/Unreal/cold_inferno_v10.py assigns the MI_Env_* triplanar materials per slot, so the meshes
need no UVs.

    exec(open(r"<project>/Tools/Blender/ci_kit.py", encoding="utf-8").read()); main()

Writes SourceArt/ColdInferno/Meshes/SM_CI_<Piece>.fbx and a catalogue render to
SourceArt/ColdInferno/Blender/Kit/kit_catalogue.png.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals()
                else r"C:\Users\user\Documents\Unreal Projects\Doomlike\Tools\Blender")
import importlib
import ci_lib as L
importlib.reload(L)

MESH_OUT = os.path.join(L.PROJECT, "SourceArt", "ColdInferno", "Meshes")
CAT_OUT = os.path.join(L.RAW, "Kit", "kit_catalogue.png")

# preview colours only; in Unreal each slot gets a real material
SLOTS = [L.mat("Slot0", L.hex_rgb("#7d8796"), rough=0.8),     # main: stone / ice
         L.mat("Slot1", L.hex_rgb("#c8a050"), rough=0.5),     # trim: gold / light stone
         L.mat("Slot2", L.hex_rgb("#3a3f4a"), metal=0.5, rough=0.5),  # metal
         L.mat("Slot3", L.hex_rgb("#5a4030"), rough=0.7)]     # floor: grate / planks


def join(name, parts):
    """Join parts into one object named name; materials are kept as slots."""
    for p in parts:
        for mod in list(p.modifiers):
            bpy.context.view_layer.objects.active = p
            try:
                bpy.ops.object.modifier_apply(modifier=mod.name)
            except RuntimeError:
                pass
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    # stable slot order Slot0..Slot3 regardless of which part came first
    used = [m.name for m in ob.data.materials]
    order = [s for s in SLOTS if s.name in used]
    remap = {used.index(m.name): i for i, m in enumerate(order)}
    new_idx = [remap[poly.material_index] for poly in ob.data.polygons]
    ob.data.materials.clear()          # clear() resets every polygon's index: reassign afterwards
    for m in order:
        ob.data.materials.append(m)
    ob.data.polygons.foreach_set("material_index", new_idx)
    ob.data.update()
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return ob


S0, S1, S2, S3 = SLOTS


def pointed_arc(prefix, half, spring, thick, depth, n, mats):
    """Blocks along a pointed (two-centred) arch over an opening of width 2*half springing at z=spring."""
    off = half * 0.43                     # each arc's centre sits this far across the axis
    r = half + off
    a_top = math.acos(off / r)            # angle where the arc reaches the axis
    out = []
    for s in (-1, 1):
        cx = -s * off
        for i in range(n):
            a = a_top * (i + 0.5) / n
            rad = r + thick / 2
            x = cx + s * rad * math.cos(a)
            z = spring + rad * math.sin(a)
            seg = r * a_top / n * 1.08
            b = L.box(f"{prefix}{s}{i}", (seg, depth, thick), (x, 0, z), material=mats[i % 2])
            b.rotation_euler = (0, math.atan2(s * math.cos(a), math.sin(a)), 0)
            out.append(b)
    return out


# ------------------------------------------------------------------ pieces
def column():
    """Gothic column, 6 m: square plinth, octagonal shaft with rings, flared capital."""
    p = [L.box("b", (1.1, 1.1, 0.35), (0, 0, 0.175), material=S0, bevel=0.04),
         L.box("b2", (0.9, 0.9, 0.2), (0, 0, 0.45), material=S1, bevel=0.03),
         L.cyl("shaft", 0.36, 4.7, (0, 0, 2.9), material=S0, verts=8, smooth=False),
         L.cyl("ring1", 0.42, 0.12, (0, 0, 1.6), material=S1, verts=8, smooth=False),
         L.cyl("ring2", 0.42, 0.12, (0, 0, 4.2), material=S1, verts=8, smooth=False),
         L.cyl("cap", 0.36, 0.45, (0, 0, 5.45), material=S0, verts=8, radius2=0.62, smooth=False),
         L.box("abacus", (1.3, 1.3, 0.25), (0, 0, 5.8), material=S1, bevel=0.03)]
    for i in range(8):  # fluting ribs
        a = 2 * math.pi * i / 8 + math.pi / 8
        p.append(L.box(f"rib{i}", (0.08, 0.08, 4.5), (math.cos(a) * 0.34, math.sin(a) * 0.34, 2.9), material=S0))
    return join("SM_CI_Column", p)


def arch():
    """Pointed arch frame, 4 m wide, 5.5 m tall, 0.8 m deep; opening 2.8 x 4.2 m."""
    p = []
    for s in (-1, 1):
        p.append(L.box(f"pier{s}", (0.6, 0.8, 3.0), (s * 1.7, 0, 1.5), material=S0, bevel=0.03))
        p.append(L.box(f"base{s}", (0.8, 1.0, 0.3), (s * 1.7, 0, 0.15), material=S1, bevel=0.03))
        p.append(L.box(f"impost{s}", (0.8, 1.0, 0.2), (s * 1.7, 0, 3.0), material=S1, bevel=0.02))
    # voussoirs: two arcs of blocks meeting at a point (pointed arch: each arc centred 0.6 m across the axis)
    p += pointed_arc("v", half=1.4, spring=3.1, thick=0.5, depth=0.8, n=7, mats=(S0, S1))
    p.append(L.box("key", (0.4, 0.9, 0.5), (0, 0, 4.95), material=S1, bevel=0.03))
    p.append(L.box("top", (4.0, 0.8, 0.4), (0, 0, 5.3), material=S0, bevel=0.03))
    for s in (-1, 1):   # spandrel fill between arc and top beam
        p.append(L.box(f"spandrel{s}", (0.9, 0.7, 1.4), (s * 1.6, 0, 4.4), material=S0))
    return join("SM_CI_Arch", p)


def buttress():
    """Stepped wall buttress, 1.2 m wide, projects 2.4 m, 7 m tall (put its back against a wall at -X)."""
    p = [L.box("s1", (2.4, 1.2, 2.5), (1.2, 0, 1.25), material=S0, bevel=0.03),
         L.box("s2", (1.7, 1.1, 2.5), (0.85, 0, 3.75), material=S0, bevel=0.03),
         L.box("s3", (1.0, 1.0, 2.0), (0.5, 0, 6.0), material=S0, bevel=0.03)]
    for z, w in ((2.5, 2.5), (5.0, 1.8)):   # sloped drip caps
        cap = L.box(f"cap{z}", (w * 0.35, 1.3, 0.18), (w - w * 0.15, 0, z + 0.1), (0, -25, 0), material=S1)
        p.append(cap)
    p.append(L.cyl("pinnacle", 0.35, 1.2, (0.5, 0, 7.6), material=S1, verts=4, radius2=0.0, smooth=False))
    return join("SM_CI_Buttress", p)


def truss():
    """Riveted iron truss beam, 4 m long, 0.8 m tall, 0.4 m wide (for bridges and ceilings)."""
    p = []
    for z in (0.05, 0.75):
        for y in (-0.17, 0.17):
            p.append(L.box(f"chord{z}{y}", (4.0, 0.08, 0.1), (0, y, z), material=S2))
    for i in range(5):
        x = -2.0 + i
        for y in (-0.17, 0.17):
            p.append(L.box(f"post{i}{y}", (0.08, 0.08, 0.7), (x, y, 0.4), material=S2))
            if i < 4:
                d = L.box(f"diag{i}{y}", (1.25, 0.06, 0.07), (x + 0.5, y, 0.4), (0, 35 if i % 2 else -35, 0), material=S2)
                p.append(d)
        p.append(L.box(f"tie{i}", (0.06, 0.34, 0.06), (x, 0, 0.75), material=S2))
    for i in range(9):
        for z in (0.05, 0.75):
            p.append(L.cyl(f"rivet{i}{z}", 0.025, 0.42, (-2.0 + i * 0.5, 0, z), (90, 0, 0), material=S1, verts=6))
    return join("SM_CI_Truss", p)


def catwalk():
    """Walkable iron catwalk module, 4 m long x 3 m wide: grate deck, rails, truss stringers below."""
    p = [L.box("deck", (4.0, 3.0, 0.12), (0, 0, -0.06), material=S3)]
    for y in (-1.45, 1.45):
        p.append(L.box(f"edge{y}", (4.0, 0.12, 0.25), (0, y, -0.12), material=S2))
        p.append(L.box(f"rail{y}", (4.0, 0.08, 0.08), (0, y, 1.05), material=S2))
        p.append(L.box(f"mid{y}", (4.0, 0.05, 0.05), (0, y, 0.55), material=S2))
        for x in (-1.95, 0.0, 1.95):
            p.append(L.box(f"post{x}{y}", (0.08, 0.08, 1.1), (x, y, 0.55), material=S2))
    for y in (-1.0, 1.0):  # stringers
        p.append(L.box(f"str{y}", (4.0, 0.12, 0.45), (0, y, -0.35), material=S2))
        for i in range(4):
            p.append(L.box(f"strd{y}{i}", (1.1, 0.06, 0.06), (-1.5 + i, y, -0.35), (0, 25 if i % 2 else -25, 0), material=S2))
    for x in (-1.5, -0.5, 0.5, 1.5):
        p.append(L.box(f"cross{x}", (0.08, 2.9, 0.08), (x, 0, -0.16), material=S2))
    return join("SM_CI_Catwalk", p)


def railing():
    """Stone balustrade, 4 m long, 1.1 m tall (for ledges, galleries, stairs)."""
    p = [L.box("plinth", (4.0, 0.4, 0.2), (0, 0, 0.1), material=S0, bevel=0.02),
         L.box("handrail", (4.0, 0.45, 0.16), (0, 0, 1.02), material=S1, bevel=0.03)]
    for i in range(9):
        x = -1.8 + i * 0.45
        p.append(L.lathe(f"bal{i}", [(0.0, 0.2), (0.1, 0.2), (0.14, 0.35), (0.07, 0.55), (0.12, 0.75), (0.08, 0.94), (0.0, 0.94)],
                         (x, 0, 0), material=S0, segs=8, smooth=False))
    for x in (-1.95, 1.95):
        p.append(L.box(f"newel{x}", (0.3, 0.45, 1.15), (x, 0, 0.575), material=S0, bevel=0.03))
    return join("SM_CI_Railing", p)


def crenel():
    """Battlement segment, 4 m long: parapet with two merlons and arrow slits (sits on a wall top)."""
    p = [L.box("parapet", (4.0, 0.8, 0.6), (0, 0, 0.3), material=S0, bevel=0.03),
         L.box("string", (4.1, 0.9, 0.15), (0, 0, 0.62), material=S1, bevel=0.02)]
    for x in (-1.0, 1.0):
        p.append(L.box(f"merlon{x}", (1.2, 0.8, 1.2), (x, 0, 1.3), material=S0, bevel=0.04))
        p.append(L.box(f"cap{x}", (1.3, 0.9, 0.12), (x, 0, 1.96), material=S1))
        p.append(L.box(f"slit{x}", (0.12, 0.9, 0.6), (x, 0, 1.3), material=S2))
    return join("SM_CI_Crenel", p)


def corbel():
    """Stone corbel bracket under ledges: 0.6 m wide, projects 0.9 m (+X), 1.2 m tall; top at z = 0."""
    p = [L.box("c1", (0.9, 0.6, 0.3), (0.45, 0, -0.15), material=S1, bevel=0.02),
         L.box("c2", (0.65, 0.5, 0.35), (0.33, 0, -0.47), material=S0, bevel=0.02),
         L.box("c3", (0.4, 0.4, 0.4), (0.2, 0, -0.85), material=S0, bevel=0.02)]
    return join("SM_CI_Corbel", p)


def pipes():
    """Two parallel iron pipes with flanges and wall brackets, 4 m long."""
    p = []
    for y, r in ((-0.25, 0.16), (0.2, 0.12)):
        p.append(L.cyl(f"pipe{y}", r, 4.0, (0, y, 0.4), (0, 90, 0), material=S2, verts=12))
        for x in (-1.9, 0.0, 1.9):
            p.append(L.cyl(f"fl{x}{y}", r * 1.35, 0.1, (x, y, 0.4), (0, 90, 0), material=S1 if x == 0 else S2, verts=12))
    for x in (-1.0, 1.0):
        p.append(L.box(f"brk{x}", (0.1, 0.8, 0.5), (x, 0, 0.2), material=S2))
    return join("SM_CI_Pipes", p)


def spire():
    """Gothic pinnacle / spire cap, 1.6 m base, 5 m tall (tops towers, buttresses and gates)."""
    p = [L.box("base", (1.6, 1.6, 0.8), (0, 0, 0.4), material=S0, bevel=0.04),
         L.box("band", (1.75, 1.75, 0.15), (0, 0, 0.85), material=S1),
         L.cyl("cone", 0.95, 3.6, (0, 0, 2.7), material=S0, verts=8, radius2=0.08, smooth=False),
         L.sphere("finial", 0.15, (0, 0, 4.6), material=S1, segs=8)]
    for i in range(4):
        a = math.pi / 2 * i + math.pi / 4
        p.append(L.cyl(f"crocket{i}", 0.12, 1.0, (math.cos(a) * 0.75, math.sin(a) * 0.75, 1.4), material=S1, verts=4, radius2=0.0,
                       smooth=False))
    return join("SM_CI_Spire", p)


def window():
    """Lancet window frame (gothic), 2 m wide x 4 m tall x 0.5 m deep; the glass pane is Slot2."""
    p = [L.box("sill", (2.2, 0.6, 0.2), (0, 0, 0.1), material=S1, bevel=0.02)]
    for s in (-1, 1):
        p.append(L.box(f"jamb{s}", (0.3, 0.5, 2.8), (s * 0.85, 0, 1.6), material=S0, bevel=0.02))
    p += pointed_arc("arc", half=0.7, spring=3.0, thick=0.3, depth=0.5, n=5, mats=(S0, S0))
    p.append(L.box("pane", (1.4, 0.06, 2.8), (0, 0, 1.6), material=S2))
    p.append(L.box("mullion", (0.1, 0.12, 3.0), (0, 0, 1.7), material=S1))
    p.append(L.box("transom", (1.4, 0.12, 0.1), (0, 0, 2.2), material=S1))
    return join("SM_CI_Window", p)


PIECES = [column, arch, buttress, truss, catwalk, railing, crenel, corbel, pipes, spire, window]


def export(ob):
    os.makedirs(MESH_OUT, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(MESH_OUT, ob.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, global_scale=1.0, apply_unit_scale=False, apply_scale_options="FBX_SCALE_NONE",   # Unreal reads metres as 100 cm (verified by import bounds)
                             axis_forward="X", axis_up="Z", mesh_smooth_type="FACE", use_mesh_modifiers=True,
                             add_leaf_bones=False, bake_anim=False)
    return path


def catalogue(obs):
    """Lay the pieces out in a row and render an overview for the docs."""
    x = 0.0
    for ob in obs:
        dims = ob.dimensions
        ob.location = (x + dims.x / 2, 0, 0)
        x += dims.x + 1.5
    L.camera("Cat", (x / 2, -22, 9), (70, 0, 0), lens=35)
    L.sun("Key", (50, 10, 30), (1.0, 0.92, 0.85), 3.5)
    L.sun("Fill", (60, 0, 200), (0.5, 0.6, 1.0), 1.2)
    bpy.context.scene.render.film_transparent = False
    L.render(CAT_OUT, 1920, 640)


def main(do_catalogue=True):
    L.fresh_scene("CI_Kit")
    obs = []
    for build in PIECES:
        ob = build()
        ob.location = (0, 0, 0)
        export(ob)
        obs.append(ob)
    if do_catalogue:
        catalogue(obs)
    print(f"[CI] {len(obs)} kit parcasi -> {MESH_OUT}")
    return [o.name for o in obs]
