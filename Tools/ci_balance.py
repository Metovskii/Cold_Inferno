"""Cold Inferno - difficulty and supply balance report.

    python Tools/ci_balance.py [Saved/ci_balance_dump.json]

The dump comes from Scripts/Unreal/ci_balance_dump.py (headless Unreal). For each chapter and difficulty
it estimates:

  enemy HP     all wave enemies (+ boss minions over a typical fight) x EnemyHealthScale
  ammo dmg     damage the player can deal with the ammo found in the chapter: static pickups, wave
               resupply, enemy drops and the chapter-start kit, x an accuracy factor
  ammo ratio   ammo dmg / enemy HP. Below ~1.2 the player runs dry; above ~2.2 ammo stops mattering
  heal / 1k    health + armour available per 1000 enemy HP (comparable across chapters)

Numbers mirror the C++ defaults (CIWeaponComponent, CIPickup, CIGameSettings, CIRun). Edit TABLES below
when those change.
"""
import json
import os
import sys

PROJECT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

# ------------------------------------------------------------------ tables (mirror the game)
DIFFICULTY = {  # name: (DamageScale, EnemyHealthScale, SupplyScale, EnemyCountScale)
    "Kolay": (0.6, 0.8, 1.4, 0.75),
    "Normal": (1.0, 1.0, 1.0, 1.0),
    "Zor": (1.35, 1.25, 1.05, 1.05),
}
BOSS_NAMES = ("Boss", "Kolos", "Rahibe", "KisKrali")
ENEMY = {  # max_health, drop_chance, drop_rolls
    "Kultist": (60, 0.12, 1), "Kosucu": (90, 0.10, 1), "PasDevi": (600, 0.5, 1), "PasRahibi": (280, 0.3, 1),
    "Yarasa": (30, 0.04, 1), "Bombaci": (45, 0.06, 1), "Golge": (110, 0.10, 1),
    "Boss": (3200, 0, 0), "Kolos": (5200, 0, 0), "Rahibe": (4600, 0, 0), "KisKrali": (11000, 0, 0),
}
BOSS_MINIONS = {  # minions summoned over a typical fight: (types, per summon, interval s, fight seconds)
    "Boss": (["Kosucu", "Yarasa", "Yarasa", "Kultist"], 4, 16.0, 45.0),
    "Kolos": (["Kosucu", "Bombaci", "Bombaci", "Kultist"], 4, 16.0, 60.0),
    "Rahibe": (["Golge", "Golge", "Yarasa", "Kultist"], 4, 15.0, 55.0),
    "KisKrali": (["Kosucu", "Bombaci", "Golge", "Yarasa", "PasRahibi"], 5, 14.0, 110.0),
}
BOSS_DROPS = {"Boss": ["BIG_HEALTH", "BIG_ARMOR", "CELLS", "SHELLS"], "Kolos": ["BIG_HEALTH", "BIG_ARMOR", "CELLS"],
              "Rahibe": ["BIG_HEALTH", "BIG_ARMOR", "SHELLS"], "KisKrali": []}
# damage per unit of ammo for the weapon that uses it (Bullets: pistol, Shells: 8 pellets, Belt: machine gun,
# Cells: plasma direct hit + splash on an average of ~0.5 extra targets)
AMMO_DAMAGE = {"Bullets": 18.0, "Shells": 88.0, "Belt": 13.0, "Cells": 42.0 + 30.0 * 0.6}   # v0.10.2 plasma
ACCURACY = 0.6
RESUPPLY_SCALE = 1.2   # ACIArenaDirector::Resupply amount scale (v0.10: was 2.0)
PICKUP = {  # static pickup type: (kind, amount)
    "HEALTH": ("hp", 25), "BIG_HEALTH": ("hp", 100), "ARMOR": ("ap", 50), "BIG_ARMOR": ("ap", 100),
    "BULLETS": ("Bullets", 25), "SHELLS": ("Shells", 8), "CELLS": ("Cells", 25), "BELT": ("Belt", 60),
    "SHOTGUN": ("Shells", 8), "MACHINE_GUN": ("Belt", 80), "PLASMA": ("Cells", 30), "PISTOL": ("Bullets", 12), "CRYO": ("Cells", 30),
}
DROP_AMMO = {"Bullets": 24, "Shells": 5, "Belt": 30, "Cells": 20}
CELL_X = 1.6   # every placed cell pickup and cell weapon gives 1.6x (v0.10.2)
DROP_WEIGHT = {"Bullets": 0.7, "Shells": 1.0, "Belt": 1.0, "Cells": 0.7}   # need-weighting, at half-full ammo
OWNED_FROM = {"Bullets": 1, "Shells": 2, "Belt": 3, "Cells": 4}          # chapter the weapon is found in
START_KIT = {  # chapter: ammo carried in (CIRun fresh-start kit), health + armour
    1: ({"Bullets": 80}, 100), 2: ({"Bullets": 80, "Shells": 24}, 100), 3: ({"Bullets": 80, "Shells": 24, "Belt": 160}, 100),
}
for ch in range(4, 11):
    START_KIT[ch] = ({"Bullets": 80, "Shells": 24, "Belt": 160, "Cells": 250 if ch >= 7 else 160}, 200 if ch >= 7 else 150)

CHAPTERS = {  # chapter: (map, director labels or None for all)
    1: ("MAP_Arena", ["Arena_Yonetici"]), 2: ("MAP_Arena", ["Arena2_Yonetici"]),
    3: ("MAP_Arena", ["Kule_Yonetici_0", "Kule_Yonetici_1", "Kule_Yonetici_2", "Kule_Yonetici_3"]),
    4: ("MAP_04_Sehir", None), 5: ("MAP_05_Surlar", None), 6: ("MAP_06_Meydan", None), 7: ("MAP_07_Mahzen", None),
    8: ("MAP_08_Sarnic", None), 9: ("MAP_09_Katedral", None), 10: ("MAP_10_Taht", None),
}
# MAP_Arena holds chapters 1-3 side by side: static pickups are split by x (arena < 10000 < castle < 32000 < tower)
ARENA_SPLIT = {1: (-1e9, 10000), 2: (10000, 32000), 3: (32000, 1e9)}


def parse_waves(waves):
    out = {}
    for w in waves:
        for part in w.split(","):
            part = part.strip()
            if not part:
                continue
            name, _, n = part.partition(":")
            out[name.strip()] = out.get(name.strip(), 0) + int(n or 1)
    return out


def ammo_damage(ammo, chapter):
    return sum(amount * AMMO_DAMAGE[t] for t, amount in ammo.items() if chapter >= OWNED_FROM[t]) * ACCURACY


def drop_value(chapter):
    """Expected (ammo damage, heal) of one random drop (75% ammo by need, 15% health 20, 10% armour 15)."""
    owned = [t for t in DROP_AMMO if chapter >= OWNED_FROM[t]]
    wsum = sum(DROP_WEIGHT[t] for t in owned)
    dmg = sum(DROP_WEIGHT[t] / wsum * DROP_AMMO[t] * AMMO_DAMAGE[t] for t in owned) * ACCURACY
    return 0.75 * dmg, 0.15 * 20 + 0.10 * 15


def chapter_report(dump, chapter, diff):
    dmg_scale, hp_scale, supply, count_scale = DIFFICULTY[diff]
    map_name, labels = CHAPTERS[chapter]
    m = dump[map_name]
    directors = [d for d in m["directors"] if labels is None or d["label"] in labels]
    enemies = {}
    resupplies = 0
    for d in directors:
        for k, v in parse_waves(d["waves"]).items():
            enemies[k] = enemies.get(k, 0) + (v if k in BOSS_NAMES else max(1, round(v * count_scale)))
        resupplies += d["resupply"] * len(d["waves"])
        if d["resupply_interval"] > 0:      # periodic drops during the final arena (about two minutes)
            resupplies += 3 * int(120 / d["resupply_interval"])
        if d["refill_pool"]:                 # endless horde: count roughly one extra pool over the fight
            for k, v in parse_waves([d["refill_pool"]]).items():
                enemies[k] = enemies.get(k, 0) + v * 3
    # v0.10.2 placed ambush groups (BP_Enemy_<type>_C), outside the arenas; not scaled by difficulty
    if labels is None:
        for e in m.get("enemies", []):
            t = e["class"].replace("BP_Enemy_", "").replace("_C", "")
            if t in ENEMY:
                enemies[t] = enemies.get(t, 0) + 1
    # v0.10.2 the Rust Priest calls two helpers every 9 s; it lives ~20 s under fire: about four helpers each
    if "PasRahibi" in enemies:
        enemies["Kultist"] = enemies.get("Kultist", 0) + 2 * enemies["PasRahibi"]
        enemies["Kosucu"] = enemies.get("Kosucu", 0) + 2 * enemies["PasRahibi"]
    for boss, (types, per, interval, fight) in BOSS_MINIONS.items():
        if boss in enemies:
            n = int(fight / interval) * per
            for i in range(n):
                t = types[i % len(types)]
                enemies[t] = enemies.get(t, 0) + 1
    enemy_hp = sum(ENEMY[k][0] * v for k, v in enemies.items()) * hp_scale

    pickups = m["pickups"]
    if map_name == "MAP_Arena":
        lo, hi = ARENA_SPLIT[chapter]
        pickups = [p for p in pickups if lo <= p["pos"][0] < hi]
    ammo = {}
    heal = 0.0
    for p in pickups:
        kind, amount = PICKUP.get(p["type"], (None, 0))
        if p["amount"]:
            amount = p["amount"]
        if kind in ("hp", "ap"):
            heal += amount
        elif kind:
            ammo[kind] = ammo.get(kind, 0) + amount * (CELL_X if kind == "Cells" else 1)
    for boss, drops in BOSS_DROPS.items():
        if boss in enemies:
            for t in drops:
                kind, amount = PICKUP[t]
                if kind in ("hp", "ap"):
                    heal += amount
                else:
                    ammo[kind] = ammo.get(kind, 0) + amount
    static_dmg = ammo_damage(ammo, chapter)
    kit_ammo, kit_heal = START_KIT[chapter]
    kit_dmg = ammo_damage(kit_ammo, chapter)
    drop_dmg, drop_heal = drop_value(chapter)
    expected_drops = sum(ENEMY[k][1] * ENEMY[k][2] * v for k, v in enemies.items()) * supply
    resupply_dmg = resupplies * drop_dmg * RESUPPLY_SCALE * supply
    resupply_heal = resupplies * drop_heal * RESUPPLY_SCALE * supply
    total_dmg = static_dmg + kit_dmg + expected_drops * drop_dmg + resupply_dmg
    total_heal = heal + expected_drops * drop_heal + resupply_heal
    return {
        "enemies": sum(enemies.values()), "enemy_hp": enemy_hp, "static": static_dmg, "kit": kit_dmg,
        "drops": expected_drops * drop_dmg, "resupply": resupply_dmg, "ratio": total_dmg / max(1, enemy_hp),
        "ratio_no_kit": (total_dmg - kit_dmg) / max(1, enemy_hp), "heal": total_heal,
        "heal_per_k": total_heal / max(1, enemy_hp) * 1000.0 / max(0.2, dmg_scale), "ammo": ammo,
    }


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(PROJECT, "Saved", "ci_balance_dump.json")
    dump = json.load(open(path, encoding="utf-8"))
    for diff in DIFFICULTY:
        print(f"\n== {diff}")
        print(f"{'bolum':>5} {'dusman':>6} {'dusman HP':>9} {'statik':>7} {'kit':>6} {'dusme':>6} {'ikmal':>6} "
              f"{'oran':>5} {'kitsiz':>6} {'can':>5} {'can/1k':>6}")
        for ch in CHAPTERS:
            r = chapter_report(dump, ch, diff)
            print(f"{ch:>5} {r['enemies']:>6} {r['enemy_hp']:>9.0f} {r['static']:>7.0f} {r['kit']:>6.0f} {r['drops']:>6.0f} "
                  f"{r['resupply']:>6.0f} {r['ratio']:>5.2f} {r['ratio_no_kit']:>6.2f} {r['heal']:>5.0f} {r['heal_per_k']:>6.1f}")


if __name__ == "__main__":
    main()
