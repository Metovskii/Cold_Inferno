"""Cold Inferno - placement check on Saved/ci_v10_geometry.json (from Scripts/Unreal/ci_v10_check.py).

    python Tools/ci_place_check.py [map substring]

Per pickup / enemy spawn / player start / blocking decor sprite:
  inside   the probe sphere overlaps a solid (pickup: r 22 at +10; spawn and start: r 38; decor: its block radius)
  floor    nothing solid within 500 cm straight below, or the floor is too far down (the thing floats)
The geometry lives in Scripts/Unreal/ci_geom.py (cold_inferno_v10.py uses the same code to move bad placements).
"""
import json
import os
import sys

PROJECT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(PROJECT, "Scripts", "Unreal"))
import ci_geom as G  # noqa: E402


def main():
    dump = json.load(open(os.path.join(PROJECT, "Saved", "ci_v10_geometry.json"), encoding="utf-8"))
    only = sys.argv[1] if len(sys.argv) > 1 else None
    total = 0
    for name, data in dump.items():
        if only and only not in name:
            continue
        if "error" in data:
            print(name, "HATA", data["error"])
            continue
        world = G.World(data["solids"])
        counts, issues = {}, []
        for pt in data["points"]:
            counts[pt["kind"]] = counts.get(pt["kind"], 0) + 1
            prob = G.problems(world, pt)
            if prob:
                issues.append((pt["kind"], pt["label"], [round(v) for v in pt["loc"]], "; ".join(prob)))
        total += len(issues)
        print(f"{name}: {counts}  -> {len(issues)} sorun")
        for kind, label, loc, prob in issues:
            print(f"   {kind:6} {label:30} {str(loc):24} {prob}")
    print(f"toplam {total} sorun")


if __name__ == "__main__":
    main()
