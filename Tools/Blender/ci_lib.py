"""Cold Inferno - shared Blender helpers (scene, materials, primitives, rendering).

All Cold Inferno Blender scripts build their models procedurally, so every asset can be rebuilt
from source. Run them inside Blender (Text editor > Run, or the MCP bridge):

    exec(open(r"<project>/Tools/Blender/ci_weapons.py", encoding="utf-8").read())

Renders go to SourceArt/ColdInferno/Blender/<kind>/raw; Tools/Blender/ci_pixelize.py turns them
into the final pixel-art PNGs in SourceArt/ColdInferno/Art/<kind>.
"""
import math
import os

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

PROJECT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")) \
    if "__file__" in globals() else r"C:\Users\user\Documents\Unreal Projects\Doomlike"
RAW = os.path.join(PROJECT, "SourceArt", "ColdInferno", "Blender")


# ------------------------------------------------------------------ scene
def fresh_scene(name):
    """A new empty scene (the old one with the same name is removed) set up for transparent renders."""
    old = bpy.data.scenes.get(name)
    if old:
        for ob in list(old.collection.all_objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.scenes.remove(old)
    sc = bpy.data.scenes.new(name)
    bpy.context.window.scene = sc
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    try:
        sc.render.engine = "BLENDER_EEVEE"
    except TypeError:
        sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.render.resolution_percentage = 100
    world = bpy.data.worlds.new(name + "_World")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.05, 0.06, 0.09, 1.0)
    bg.inputs[1].default_value = 0.6
    sc.world = world
    return sc


def collection(name, parent=None):
    col = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(col)
    return col


def link(ob, col=None):
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


# ------------------------------------------------------------------ materials
_MATS = {}


def mat(name, color, metal=0.0, rough=0.5, emit=None, strength=0.0, grain=0.0, grain_scale=40.0):
    """Principled material, cached by name. color/emit are linear RGB tuples.

    grain > 0 multiplies the base colour by a noise texture (1 - grain .. 1 + grain/2): worn cloth, stone
    and skin get surface detail that survives the pixel-art downscale."""
    key = name
    if key in _MATS and _MATS[key].name in bpy.data.materials:
        return _MATS[key]
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for n in [n for n in nt.nodes if n.type in ("TEX_NOISE", "MAP_RANGE", "MIX")]:
        nt.nodes.remove(n)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    if grain > 0:
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = grain_scale
        noise.inputs["Detail"].default_value = 6.0
        rng = nt.nodes.new("ShaderNodeMapRange")
        rng.inputs["To Min"].default_value = 1.0 - grain
        rng.inputs["To Max"].default_value = 1.0 + grain * 0.5
        rng.inputs["From Min"].default_value = 0.3
        rng.inputs["From Max"].default_value = 0.7
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        mix.inputs[6].default_value = (*color, 1.0)          # A (colour socket)
        nt.links.new(noise.outputs["Fac"], rng.inputs["Value"])
        nt.links.new(rng.outputs["Result"], mix.inputs[7])     # B (colour socket)
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = strength
    m.diffuse_color = (*color, 1.0)
    _MATS[key] = m
    return m


def hex_rgb(h):
    """'#rrggbb' -> linear RGB tuple."""
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb)


# ------------------------------------------------------------------ primitives
def _finish(ob, material, bevel, col, parent, smooth):
    if material:
        ob.data.materials.append(material)
    if bevel:
        mod = ob.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = "ANGLE"
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
    link(ob, col)
    if parent:
        ob.parent = parent
    return ob


def _mesh_from_bm(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return bpy.data.objects.new(name, me)


def box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), material=None, bevel=0.0, col=None, parent=None):
    """Axis box of full size (x, y, z) centred at loc; rot in degrees."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    ob = _mesh_from_bm(name, bm)
    ob.location = loc
    ob.rotation_euler = Euler([math.radians(a) for a in rot])
    return _finish(ob, material, bevel, col, parent, False)


def cyl(name, radius, depth, loc=(0, 0, 0), rot=(0, 0, 0), material=None, verts=16, bevel=0.0, col=None, parent=None,
        radius2=None, smooth=True):
    """Cylinder (or cone when radius2 is given) along local Z."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=radius, radius2=radius if radius2 is None else radius2,
                          depth=depth)
    ob = _mesh_from_bm(name, bm)
    ob.location = loc
    ob.rotation_euler = Euler([math.radians(a) for a in rot])
    return _finish(ob, material, bevel, col, parent, smooth)


def tube(name, radius, inner, depth, loc=(0, 0, 0), rot=(0, 0, 0), material=None, verts=20, col=None, parent=None):
    """Hollow pipe (barrel) along local Z."""
    # an open cylinder made thick with Solidify
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=verts, radius1=(radius + inner) / 2, radius2=(radius + inner) / 2, depth=depth)
    ob = _mesh_from_bm(name, bm)
    sol = ob.modifiers.new("Wall", "SOLIDIFY")
    sol.thickness = radius - inner
    sol.offset = 0.0
    ob.location = loc
    ob.rotation_euler = Euler([math.radians(a) for a in rot])
    return _finish(ob, material, 0.0, col, parent, True)


def sphere(name, radius, loc=(0, 0, 0), scale=(1, 1, 1), material=None, segs=16, col=None, parent=None, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=max(6, segs // 2), radius=radius)
    ob = _mesh_from_bm(name, bm)
    ob.location = loc
    ob.scale = scale
    return _finish(ob, material, 0.0, col, parent, smooth)


def prism(name, points, depth, loc=(0, 0, 0), rot=(0, 0, 0), material=None, bevel=0.0, col=None, parent=None):
    """Extrude a 2D polygon (list of (x, z) in the XZ plane) along Y by depth (centred)."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, -depth / 2, z)) for x, z in points]
    face = bm.faces.new(vs)
    res = bmesh.ops.extrude_face_region(bm, geom=[face])
    moved = [e for e in res["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, depth, 0), verts=moved)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = _mesh_from_bm(name, bm)
    ob.location = loc
    ob.rotation_euler = Euler([math.radians(a) for a in rot])
    return _finish(ob, material, bevel, col, parent, False)


def lathe(name, profile, loc=(0, 0, 0), rot=(0, 0, 0), material=None, segs=24, col=None, parent=None, smooth=True):
    """Revolve a profile [(radius, z), ...] around local Z."""
    bm = bmesh.new()
    rings = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in profile])
    for i in range(segs):
        r0, r1 = rings[i], rings[(i + 1) % segs]
        for j in range(len(profile) - 1):
            bm.faces.new((r0[j], r1[j], r1[j + 1], r0[j + 1]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = _mesh_from_bm(name, bm)
    ob.location = loc
    ob.rotation_euler = Euler([math.radians(a) for a in rot])
    return _finish(ob, material, 0.0, col, parent, smooth)


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), col=None, parent=None):
    ob = bpy.data.objects.new(name, None)
    ob.location = loc
    ob.rotation_euler = Euler([math.radians(a) for a in rot])
    link(ob, col)
    if parent:
        ob.parent = parent
    return ob


def point_light(name, loc, color, energy, radius=0.05, col=None):
    ld = bpy.data.lights.new(name, "POINT")
    ld.color = color
    ld.energy = energy
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    return link(ob, col)


def sun(name, rot, color=(1, 1, 1), energy=3.0, col=None):
    ld = bpy.data.lights.new(name, "SUN")
    ld.color = color
    ld.energy = energy
    ld.angle = math.radians(8)
    ob = bpy.data.objects.new(name, ld)
    ob.rotation_euler = Euler([math.radians(a) for a in rot])
    return link(ob, col)


def area(name, loc, rot, color=(1, 1, 1), energy=200.0, size=2.0, col=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.color = color
    ld.energy = energy
    ld.size = size
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    ob.rotation_euler = Euler([math.radians(a) for a in rot])
    return link(ob, col)


def camera(name, loc, rot, lens=50.0, ortho=None, col=None):
    cd = bpy.data.cameras.new(name)
    if ortho:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho
    else:
        cd.lens = lens
    cd.clip_start = 0.01
    ob = bpy.data.objects.new(name, cd)
    ob.location = loc
    ob.rotation_euler = Euler([math.radians(a) for a in rot])
    link(ob, col)
    bpy.context.scene.camera = ob
    return ob


def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


# ------------------------------------------------------------------ rendering
def render(path, w, h):
    sc = bpy.context.scene
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def set_visible(obs, visible):
    for ob in obs:
        ob.hide_render = not visible
        ob.hide_viewport = not visible


def use_cycles(sc, samples=40):
    """Cycles on the GPU (the painted materials of ci_sculpt.py need its AO and edge nodes)."""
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
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.render.use_persistent_data = True


def tame_glow():
    """Cycles: glowing parts keep their own colour instead of burning out to white."""
    for mt in bpy.data.materials:
        for n in (mt.node_tree.nodes if mt.node_tree else ()):
            if n.type == "BSDF_PRINCIPLED" and n.inputs["Emission Strength"].default_value > 1.15:
                n.inputs["Emission Strength"].default_value = 1.15
                c = n.inputs["Base Color"].default_value
                n.inputs["Base Color"].default_value = (c[0] * 0.15, c[1] * 0.15, c[2] * 0.15, 1.0)
