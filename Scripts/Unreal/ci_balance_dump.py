"""Cold Inferno - dump every campaign map's combat content to JSON for Tools/ci_balance.py.

    UnrealEditor-Cmd.exe Doomlike.uproject -run=pythonscript -script="Scripts/Unreal/ci_balance_dump.py"

Writes Saved/ci_balance_dump.json: per map, the arena directors (waves, resupply, refill), static pickups
(type, amount, position) and explosive crystals. Read-only: nothing in the project is changed.
"""
import json
import os

import unreal

MAPS = ["MAP_Arena", "MAP_04_Sehir", "MAP_05_Surlar", "MAP_06_Meydan", "MAP_07_Mahzen", "MAP_08_Sarnic", "MAP_09_Katedral",
        "MAP_10_Taht"]
ROOT = "/Game/ColdInferno/Maps"
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "ci_balance_dump.json")


def prop(obj, name, default=None):
    try:
        return obj.get_editor_property(name)
    except Exception:
        return default


def dump_map(name):
    world = unreal.EditorLoadingAndSavingUtils.load_map(f"{ROOT}/{name}")
    actors = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor)
    data = {"directors": [], "pickups": [], "crystals": 0, "enemies": []}
    for a in actors:
        loc = a.get_actor_location()
        pos = [round(loc.x), round(loc.y), round(loc.z)]
        if isinstance(a, unreal.CIArenaDirector):
            data["directors"].append({
                "label": a.get_actor_label(), "pos": pos,
                "waves": [str(w) for w in prop(a, "waves", [])],
                "resupply": prop(a, "resupply_per_wave", 0),
                "resupply_interval": prop(a, "resupply_interval", 0.0),
                "refill_pool": str(prop(a, "refill_pool", "")),
                "refill_below": prop(a, "refill_below", 0),
                "refill_batch": prop(a, "refill_batch", 0),
                "max_alive": prop(a, "max_alive", 0),
            })
        elif isinstance(a, unreal.CIPickup):
            t = prop(a, "type")
            data["pickups"].append({"type": str(t).split(".")[-1].split(":")[0].strip("<> "), "amount": prop(a, "amount", 0),
                                    "pos": pos, "label": a.get_actor_label()})
        elif isinstance(a, unreal.CIEnemy):
            data["enemies"].append({"class": a.get_class().get_name(), "pos": pos})
        elif "Kristal" in a.get_actor_label() or "Crystal" in a.get_class().get_name():
            data["crystals"] += 1
    return data


result = {}
for m in MAPS:
    try:
        result[m] = dump_map(m)
    except Exception as e:  # keep going: one broken map should not hide the others
        result[m] = {"error": str(e)}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(result, f, indent=1, ensure_ascii=False)
