"""Cold Inferno v0.10 - geometry dump for the placement check (read only).

  UnrealEditor-Cmd.exe Doomlike.uproject -run=pythonscript -script="<project>/Scripts/Unreal/ci_v10_check.py"
  python Tools/ci_place_check.py

A commandlet world has no physics scene, so traces do not work here: this dumps every solid (static mesh actors,
breakable walls) as location / rotation / scale + the mesh's local bounds, and every pickup, enemy spawn point and
player start. Tools/ci_place_check.py does the geometry. Output: Saved/ci_v10_geometry.json
"""
import json
import os

import unreal

ROOT = "/Game/ColdInferno/Maps"
MAPS = ["MAP_Arena", "MAP_04_Sehir", "MAP_05_Surlar", "MAP_06_Meydan", "MAP_07_Mahzen", "MAP_08_Sarnic", "MAP_09_Katedral", "MAP_10_Taht",
        "MAP_Demo"]
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())


def vec(v):
    return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]


def rot(r):
    return [round(r.roll, 3), round(r.pitch, 3), round(r.yaw, 3)]


def collect(world):
    """Solids and points of the open level, plus {label-index: actor} for the points (used to move them)."""
    solids, points, actors = [], [], []
    bounds_cache = {}
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
        label = a.get_actor_label()
        if isinstance(a, unreal.StaticMeshActor):
            comp = a.static_mesh_component
            mesh = comp.static_mesh
            if not mesh or comp.get_collision_enabled() == unreal.CollisionEnabled.NO_COLLISION:
                continue
            key = mesh.get_path_name()
            if key not in bounds_cache:
                b = mesh.get_bounding_box()
                bounds_cache[key] = (vec(b.min), vec(b.max))
            solids.append({"label": label, "mesh": mesh.get_name(), "loc": vec(a.get_actor_location()), "rot": rot(a.get_actor_rotation()),
                           "scale": vec(a.get_actor_scale3d()), "bmin": bounds_cache[key][0], "bmax": bounds_cache[key][1]})
        elif isinstance(a, (unreal.CIBreakableWall, unreal.CIDoor)):
            solids.append({"label": label, "mesh": "Cube", "door": isinstance(a, unreal.CIDoor), "loc": vec(a.get_actor_location()),
                           "rot": rot(a.get_actor_rotation()), "scale": vec(a.get_actor_scale3d()), "bmin": [-50, -50, -50], "bmax": [50, 50, 50]})
        elif isinstance(a, unreal.CIPickup):
            points.append({"kind": "pickup", "label": label, "loc": vec(a.get_actor_location())})
            actors.append(a)
        elif isinstance(a, unreal.TargetPoint) and any(str(t).startswith("CISpawn") for t in a.tags):
            points.append({"kind": "spawn", "label": label, "loc": vec(a.get_actor_location()), "tag": str(a.tags[0])})
            actors.append(a)
        elif isinstance(a, unreal.PlayerStart):
            points.append({"kind": "start", "label": label, "loc": vec(a.get_actor_location())})
            actors.append(a)
        elif isinstance(a, unreal.CISpriteActor) and a.get_editor_property("blocking"):
            points.append({"kind": "decor", "label": label, "loc": vec(a.get_actor_location()),
                           "radius": a.get_editor_property("block_radius")})
            actors.append(a)
    return {"solids": solids, "points": points}, actors


def dump_map(name):
    world = unreal.EditorLoadingAndSavingUtils.load_map(f"{ROOT}/{name}")
    return collect(world)[0]


def main():
    out = {}
    for m in MAPS:
        try:
            out[m] = dump_map(m)
        except Exception as e:
            out[m] = {"error": repr(e)}
    with open(os.path.join(PROJECT, "Saved", "ci_v10_geometry.json"), "w", encoding="utf-8") as f:
        json.dump(out, f)


if __name__ == "__main__":
    main()
