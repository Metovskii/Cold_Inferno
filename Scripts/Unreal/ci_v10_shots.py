"""Cold Inferno v0.10 - editor screenshots of the rebuilt maps (opens maps, changes nothing, quits).

  UnrealEditor.exe Doomlike.uproject -ExecutePythonScript="<project>/Scripts/Unreal/ci_v10_shots.py" -unattended -nosplash

Each shot: load the map, park the level viewport camera, wait for streaming / shaders, HighResShot. The PNGs are
copied to Saved/ci_v10_shots/<map>_<n>.png and a log goes to Saved/ci_v10_shots/log.txt.
"""
import glob
import os
import shutil

import unreal

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "ci_v10_shots")
SHOT_DIR = os.path.join(PROJECT, "Saved", "Screenshots", "WindowsEditor")
MAPS = "/Game/ColdInferno/Maps"

# (map, camera location, (pitch, yaw))
SHOTS = [
    ("MAP_Arena", (-3600, 0, 700), (-6, 0)),
    ("MAP_06_Meydan", (1200, 1500, 900), (8, 90)),
    ("MAP_07_Mahzen", (-5625, -1200, 450), (-4, 90)),
    ("MAP_07_Mahzen", (-1500, -6250, 650), (-6, 0)),
    ("MAP_08_Sarnic", (-6600, 0, 1000), (-12, 20)),
    ("MAP_09_Katedral", (0, -600, 900), (6, 90)),
    ("MAP_10_Taht", (1400, 0, 1500), (-14, 0)),
]
WAIT_LOAD, WAIT_SHOT, WAIT_SAVE = 300, 120, 120

state = {"i": 0, "phase": "load", "wait": 0, "count": {}, "handle": None, "before": set()}


def log(msg):
    with open(os.path.join(OUT, "log.txt"), "a", encoding="utf-8") as f:
        f.write(msg + "\n")


def shots_now():
    return set(glob.glob(os.path.join(SHOT_DIR, "*.png")))


def tick(dt):
    if state["wait"] > 0:
        state["wait"] -= 1
        return
    i = state["i"]
    if i >= len(SHOTS):
        unreal.unregister_slate_post_tick_callback(state["handle"])
        log("bitti")
        unreal.SystemLibrary.quit_editor()
        return
    name, loc, (pitch, yaw) = SHOTS[i]
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    try:
        if state["phase"] == "load":
            world = ues.get_editor_world()
            if i == 0 or SHOTS[i - 1][0] != name or world is None:
                les.load_level(f"{MAPS}/{name}")
                state["wait"] = WAIT_LOAD
            state["phase"] = "aim"
        elif state["phase"] == "aim":
            ues.set_level_viewport_camera_info(unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
            state["phase"], state["wait"] = "shoot", WAIT_SHOT
        elif state["phase"] == "shoot":
            state["before"] = shots_now()
            unreal.SystemLibrary.execute_console_command(None, "HighResShot 1600x900")
            state["phase"], state["wait"] = "collect", WAIT_SAVE
        elif state["phase"] == "collect":
            new = sorted(shots_now() - state["before"], key=os.path.getmtime)
            n = state["count"].get(name, 0) + 1
            state["count"][name] = n
            if new:
                dst = os.path.join(OUT, f"{name}_{n}.png")
                shutil.copyfile(new[-1], dst)
                log(f"{name}_{n}: {dst}")
            else:
                log(f"{name}_{n}: goruntu yok")
            state["i"], state["phase"] = i + 1, "load"
    except Exception as e:
        log(f"HATA {name}: {e!r}")
        state["i"], state["phase"] = i + 1, "load"


os.makedirs(OUT, exist_ok=True)
for f in glob.glob(os.path.join(OUT, "*")):
    os.remove(f)
log("basladi")
state["handle"] = unreal.register_slate_post_tick_callback(tick)
