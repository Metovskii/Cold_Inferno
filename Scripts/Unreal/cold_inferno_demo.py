"""Cold Inferno - MAP_Demo, the demo chapter "Buz Kiyameti" (chapter 0, FCIRun::bShowcase).

Built by cold_inferno_v10.py (`maps 11`). One straight line of set pieces, about ten minutes, in which the overpowered
player meets every system of the game once:

  Esik      open yard      shoot rune -> gate, explosive crystals, blast-only cracked wall (secret 1)
  Avlu      snow arena     3 waves (Kultist, Kosucu, Bombaci, Yarasa, PasDevi), galleries, checkpoint
  Mahzen    crypt          2 waves (Golge, PasRahibi), E rune switch, red key + red door, timed door (secret 2)
  Katedral  roofed hall    3 waves with everything, blue key + blue door, cracked wall on the gallery (secret 3)
  Ucurum    open bridge    jumps over a chasm, sleeping ambush, teleport portal
  Taht      ice ring       the horde, then the Winter King's reflection with shield phases (secret 4), victory portal

Signposts (triggers without a director) explain each mechanic; <7> in a text is the key bound to action 7.
Coordinates are final (S = 1.0). `v` holds the helpers of cold_inferno_v10.py (gallery, row, crenels, raw_pickup).
"""
import math

import unreal

import cold_inferno_maps as M

ACT = M.ACT
FROST, STONE, SNOW = "MI_Env_Wall_Stone_Frost", "MI_Env_Wall_Stone", "MI_Env_Snow_Ground"
CRYPT, BRICK, OBSID = "MI_Env_Wall_Catacomb", "MI_Env_Wall_DarkBrick", "MI_Env_Wall_Obsidian"
ICE = "MI_Env_Wall_Ice"
GATE_W, GATE_H = 600.0, 600.0
TX, TR = 24000.0, 3900.0        # centre and radius of the throne ring


def sign(k, label, loc, extent, text):
    return k.trigger(label, loc, extent, None, text)


def path(k, name, *points):
    """Test markers: the self test wants a complete navigation path from each point to the next one."""
    for i, p in enumerate(points):
        t = k.target(f"Yol_{name}_{i}", p)
        t.set_editor_property("tags", [unreal.Name(f"CIPath_{name}_{i}")])


def gate(k, label, x, mat, key=None, up=True):
    return k.door(label, (x, 0, GATE_H / 2), (70, GATE_W, GATE_H), mat, offset=(0, 0, GATE_H + 20 if up else -(GATE_H + 20)), key=key)


def gate_frame(k, label, x, out, mat, trim="MI_Env_Trim_Gold"):
    """Pilasters and a lintel round a gate; `out` is the side (-1 west, 1 east) they stand out to."""
    for s in (-1, 1):
        k.box(f"{label}_Sove_{s}", (x + out * 60, s * (GATE_W / 2 + 60), 340), (110, 120, 680), mat, sub="Geometri/Kapi")
        k.box(f"{label}_Taban_{s}", (x + out * 65, s * (GATE_W / 2 + 60), 30), (150, 160, 60), trim, sub="Geometri/Kapi")
    k.box(f"{label}_Lento", (x + out * 65, 0, 650), (130, GATE_W + 300, 100), mat, sub="Geometri/Kapi")
    k.box(f"{label}_Serit", (x + out * 70, 0, 712), (150, GATE_W + 340, 24), trim, sub="Geometri/Kapi")


def map_demo(k, v):
    k.atmosphere(0.013, (0.38, 0.5, 0.78), moon=(1.3, (0.62, 0.76, 1.0), -34.0, 35.0), exposure=(-0.4, 1.6, 0.25), vignette=0.42,
                 snow={"flake_count": 1900, "wind": unreal.Vector(150.0, -30.0, 0.0), "fall_speed": 220.0, "stop_under_roof": True},
                 ambient="S_Amb_Wind", sky_light=(0.9, (0.45, 0.55, 0.85)))
    red, blue = unreal.CIKey.RED, unreal.CIKey.BLUE

    # ================================================== 1 ESIK: x -13000..-10000
    k.slab("Esik_Zemin", -13000, -10000, -1500, 1500, 0, SNOW, thick=100)
    k.wall("Esik_Bati", (-13000, -1500), (-13000, 1500), 0, 1000, FROST, cap="MI_Env_Snow_Cap")
    k.wall("Esik_Kuzey", (-13000, 1500), (-10000, 1500), 0, 1000, FROST, cap="MI_Env_Snow_Cap")
    M.wall_gap(k, "Esik_Guney", (-13000, -1500), (-10000, -1500), 0, 1000, FROST, 60, 1300, 460, 460, cap="MI_Env_Snow_Cap")
    k.start((-12500, 0, 120), 0)
    for x in (-12300, -10900):
        for s in (-1, 1):
            M.lamp(k, x, s * 1050)
    for x, y, t, z in ((-12700, 1100, "T_Pine_Snow", 420), (-12650, -1150, "T_Pine_Snow2", 390), (-11200, 1250, "T_Statue_Snow", 330),
                       (-10350, -1200, "T_Pine_Snow", 400), (-12000, 1250, "T_Snowman", 130)):
        k.decor(t, (x, y, 0), z, block=45)
    for loc in ((-11050, -420, 0), (-10850, 420, 0), (-11950, -1180, 0)):
        k.crystal(loc)
    # secret 1: blast-only cracked wall, with the crystal that opens it
    k.breakable("Esik_Catlak", (-11700, -1500, 230), (460, 80, 460), "MI_Env_Wall_Stone_Cracked", health=120, explosive=True)
    M.hollow(k, "Esik_Gizli", -12000, -11400, -2200, -1550, 0, 480, STONE, "MI_Env_Floor_Tile", opening=("N", -11700, 460, 440))
    k.slab("Esik_Gizli_Esik", -11930, -11470, -1570, -1440, 0, "MI_Env_Floor_Tile", thick=15)
    k.pickup("BigArmor", (-11850, -1950, 40)); k.pickup("Cells", (-11550, -1950, 40))
    k.secret("Gizli_Alan_Esik", (-11700, -1900, 150), (260, 260, 120))
    k.light("Esik_Gizli_Isik", (-11700, -1880, 380), (1.0, 0.6, 0.3), 2500, 700)

    # ================================================== 2 AVLU: x -10000..-4800
    X0, X1, Y = -10000.0, -4800.0, 2600.0
    k.slab("Avlu_Zemin", X0, X1, -Y, Y, 0, "MI_Env_Cobble_Snow", thick=100)
    M.wall_gap(k, "Avlu_Bati", (X0, -Y), (X0, Y), 0, 1400, FROST, 90, Y, GATE_W, GATE_H, cap="MI_Env_Snow_Cap")
    M.wall_gap(k, "Avlu_Dogu", (X1, -Y), (X1, Y), 0, 1400, FROST, 90, Y, GATE_W, GATE_H, cap="MI_Env_Snow_Cap")
    for s, n in ((-1, "Guney"), (1, "Kuzey")):
        k.wall(f"Avlu_{n}", (X0, s * Y), (X1, s * Y), 0, 1400, FROST, thick=90, cap="MI_Env_Snow_Cap")
        v.crenels(k, f"Avlu_{n}", (X0, s * Y), (X1, s * Y), 1412)
    v.crenels(k, "Avlu_Dogu", (X1, -Y), (X1, Y), 1412)
    for y in (-Y, Y):
        for x in (X0, X1):
            k.box(f"Avlu_Kule_{x:.0f}_{y:.0f}", (x, y, 950), (620, 620, 1900), FROST, sub="Geometri/Kuleler")
            k.mesh("Spire", f"Avlu_Sivri_{x:.0f}_{y:.0f}", (x, y, 1890), 0, (2.6, 2.6, 1.9))
    for x in (X0, X1):
        for s in (-1, 1):
            M.torch(k, x + (70 if x == X0 else -70), s * 480, 420)
    g_yard = gate(k, "Kapi_Avlu", X0, "MI_Env_Door")
    # the rune over the gate faces the start
    k.rune("Run_Esik", (X0 - 62, 0, 830), [g_yard], "Kap\u0131 a\u00e7\u0131ld\u0131!", height=110)
    gate_frame(k, "Avlu", X0, -1, STONE)
    gate_frame(k, "Mahzen", X1, -1, STONE)
    for s in (-1, 1):
        k.decor("T_BannerKing", (X0 - 70, s * 1000, 560), 420, stand=False)
        k.decor("T_BannerKing", (X1 - 70, s * 1100, 620), 480, stand=False)
        k.light(f"Kapi_Mahzen_Isik_{s}", (X1 - 500, s * 700, 500), (1.0, 0.6, 0.3), 9000, 1500)
    k.light("Run_Esik_Isik", (X0 - 260, 0, 830), (0.3, 0.9, 1.0), 8000, 900)
    for s in (-1, 1):
        g = v.gallery(k, f"Avlu_Galeri_{s}", (-8800, s * 2150), (-5700, s * 2150), 450, stairs=(("start", 640),), spawn_tag="CISpawnD1", spawn_n=2)
        v.raw_pickup(k, "BigHealth" if s > 0 else "Armor", g(0.8))
    k.box("Avlu_Kaide", (-7400, 0, 60), (520, 520, 120), FROST)
    k.decor("T_Statue_Snow", (-7400, 0, 120), 460, block=60)
    for x, y in ((-8700, 1000), (-8700, -1000), (-6100, 1000), (-6100, -1000)):
        k.decor("T_Brazier_", (x, y, 0), 150, 3, light=7000, color=(1.0, 0.6, 0.25), radius=1300, flicker=0.4, block=35, frame_time=0.1)
    for loc in ((-8100, 700, 0), (-8100, -700, 0), (-6700, 700, 0), (-6700, -700, 0), (-5500, 0, 0)):
        k.crystal(loc)
    k.spawns("CISpawnD1", [(-5300, 1500, 120), (-5300, -1500, 120), (-6400, 1500, 120), (-6400, -1500, 120), (-7600, 1450, 120), (-7600, -1450, 120),
                           (-5400, 700, 120), (-5400, -700, 120)])
    g_crypt = gate(k, "Kapi_Mahzen", X1, "MI_Env_Door")
    d1 = k.director("Demo_1_Avlu", (-7400, 0, 300), "CISpawnD1", [
        "Kultist:8, Kosucu:6",
        "Bombaci:6, Kosucu:6, Kultist:4, Yarasa:6",
        "PasDevi:1, Kultist:8, Kosucu:8, Bombaci:6, Yarasa:6",
    ], "AVLU TEM\u0130ZLEND\u0130! Mahzen a\u00e7\u0131ld\u0131.", radius=3300, max_alive=22, doors=[g_crypt], resupply=5)
    k.trigger("Tetik_Avlu", (-9450, 0, 150), (260, 900, 150), d1, "AVLU")

    # ================================================== 3 MAHZEN: corridor, room x -3600..-1000, corridor
    k.theme = v.THEMES["crypt"]
    k.slab("Mahzen_Yol_Zemin", X1, -3600, -320, 320, 0, "MI_Env_Floor_Dark")
    k.slab("Mahzen_Yol_Tavan", X1, -3600, -380, 380, 680, BRICK)
    k.wall("Mahzen_Yol_Kuzey", (X1, 350), (-3600, 350), 0, 640, CRYPT)
    M.wall_gap(k, "Mahzen_Yol_Guney", (X1, -350), (-3600, -350), 0, 640, CRYPT, 60, 600, 420, 420)
    M.torch(k, -4500, 310, 340); M.torch(k, -3900, 310, 340)
    M.room(k, "Mahzen", -2300, 0, 2600, 3000, 900, floor="MI_Env_Floor_Bone", wall=CRYPT,
           doors=[("W", 0, 640), ("E", 0, GATE_W), ("N", 0, 460), ("S", 0, 460)])
    for x in (-3000, -1600):
        for y in (-800, 800):
            k.mesh("Column", f"Mahzen_Sutun_{x}_{y}", (x, y, 0), 0, (0.8, 0.8, 1.5))
            k.decor("T_SkullTorch_", (x + 110, y, 0), 170, 3, light=5000, color=(0.65, 0.4, 1.0), radius=1100, flicker=0.5, frame_time=0.09)
    for x, y, t, z in ((-3350, 1250, "T_Coffin", 150), (-3350, -1250, "T_BonePile", 90), (-1250, 1250, "T_BonePile", 90), (-1250, -1250, "T_Coffin", 150),
                       (-1850, 1300, "T_Skulls", 70)):
        k.decor(t, (x, y, 0), z)
    for s in (-1, 1):
        k.slab(f"Oda_Esik_{s}", -2530, -2070, min(s * 1440, s * 1600), max(s * 1440, s * 1600), 0, "MI_Env_Floor_Bone", thick=15)
    # both side chambers open when the crypt is cleared: north holds the E rune, south the red key
    side = []
    for s, n in ((1, "Kuzey"), (-1, "Guney")):
        side.append(k.door(f"Kapi_Oda_{n}", (-2300, s * 1500, 200), (460, 80, 400), "MI_Env_Wall_DarkBrick", offset=(0, 0, -420)))
        M.hollow(k, f"Oda_{n}", -2800, -1800, min(s * 1570, s * 2400), max(s * 1570, s * 2400), 0, 560, CRYPT, "MI_Env_Floor_Bone",
                 opening=("S" if s > 0 else "N", -2300, 460, 400))
    for x in (-3000, -1600):
        for y in (-800, 800):
            k.light(f"Mahzen_Isik_{x}_{y}", (x, y * 0.7, 620), (0.72, 0.5, 1.0), 16000, 1700)
    k.light("Mahzen_Orta", (-2300, 0, 700), (1.0, 0.72, 0.45), 22000, 2300)
    k.light("Kapi_Run_Isik", (-1350, 0, 330), (0.3, 0.9, 1.0), 9000, 900)
    for s in (-1, 1):
        M.torch(k, -2300 + 420, s * 1450, 330, power=9000); M.torch(k, -2300 - 420, s * 1450, 330, power=9000)
    k.light("Oda_Kuzey_Isik", (-2300, 2050, 430), (0.35, 0.9, 1.0), 4000, 900)
    k.light("Oda_Guney_Isik", (-2300, -2050, 430), (1.0, 0.25, 0.15), 4500, 900)
    g_hall_way = k.door("Kapi_Run", (-1000, 0, 200), (90, GATE_W, 400), "MI_Env_Wall_Rune", offset=(0, 0, -420))
    rune = ACT.spawn_actor_from_class(unreal.CISwitch, unreal.Vector(-2300, 2250, 80), unreal.Rotator())
    rune.set_editor_property("doors", [g_hall_way])
    rune.set_editor_property("prompt", unreal.Text("R\u00fcn ta\u015f\u0131na dokun"))
    k.place(rune, "Run_Tasi", "Oynanis")
    k.box("Anahtar_Kaide", (-2300, -2200, 40), (180, 180, 80), OBSID)
    k.pickup("KeyRed", (-2300, -2200, 125))
    k.decor("T_Candles_", (-2550, -2250, 0), 80, 2, light=2500, color=(1.0, 0.55, 0.3), radius=600, flicker=0.5)
    k.pickup("Health", (-2600, 1800, 40)); k.pickup("Shells", (-2000, 1800, 40))
    k.pickup("Armor", (-2600, -1800, 40)); k.pickup("Belt", (-2000, -1800, 40))
    k.spawns("CISpawnD2", [(-1400, 500, 120), (-1400, -500, 120), (-1500, 1250, 120), (-1500, -1250, 120), (-2900, 1250, 120), (-2900, -1250, 120)])
    d2 = k.director("Demo_2_Mahzen", (-2300, 0, 300), "CISpawnD2", [
        "Golge:6, Kultist:4",
        "Golge:6, Yarasa:6, PasRahibi:1",
    ], "MAHZEN TEM\u0130ZLEND\u0130! Yan odalar a\u00e7\u0131ld\u0131.", radius=1950, max_alive=14, doors=side, resupply=4, half_height=1200)
    k.trigger("Tetik_Mahzen", (-3150, 0, 150), (260, 420, 150), d2, "KEM\u0130K MAHZEN\u0130")
    # secret 2: a rune in the crypt opens a door back in the corridor for 12 seconds
    niche = k.door("Kapi_Sureli", (-4200, -355, 210), (420, 66, 420), CRYPT, offset=(0, 0, -440), stay=12.0)
    M.hollow(k, "Nis", -4500, -3900, -1000, -390, 0, 480, CRYPT, "MI_Env_Floor_Bone", opening=("N", -4200, 420, 420))
    k.slab("Nis_Esik", -4410, -3990, -420, -290, 0, "MI_Env_Floor_Dark", thick=15)
    k.pickup("BigHealth", (-4350, -800, 40)); k.pickup("Belt", (-4050, -800, 40))
    k.secret("Gizli_Alan_Nis", (-4200, -760, 150), (240, 200, 120))
    k.light("Nis_Isik", (-4200, -720, 380), (0.6, 0.4, 1.0), 2500, 700)
    k.rune("Run_Mahzen", (-3560, 1050, 560), [niche], "12 saniyen var: koridora ko\u015f!", height=56)

    # ---- corridor to the hall, closed by the red door
    M.corridor(k, "Salon_Yol", (-1000, 0), (600, 0), 640, 640, floor="MI_Env_Floor_Dark", wall=BRICK, torches=False)
    M.torch(k, -600, 310, 340, violet=True); M.torch(k, 200, 310, 340, violet=True)
    k.light("Kirmizi_Kapi_Isik", (420, 0, 480), (1.0, 0.15, 0.1), 5000, 800)
    k.door("Kapi_Kirmizi", (600, 0, GATE_H / 2), (70, GATE_W, GATE_H), "MI_Env_Door_Red", offset=(0, 0, GATE_H + 20), key=red)

    # ================================================== 4 KATEDRAL: x 600..6400
    k.theme = v.THEMES["church"]
    H0, H1, HY, HH = 600.0, 6400.0, 2400.0, 2000.0
    k.slab("Salon_Zemin", H0, H1, -HY, HY, 0, "MI_Env_Floor_Throne", thick=100)
    k.slab("Salon_Tavan", H0 - 60, H1 + 60, -HY - 60, HY + 60, HH + 60, BRICK, thick=100)
    M.wall_gap(k, "Salon_Bati", (H0, -HY), (H0, HY), 0, HH, OBSID, 90, HY, GATE_W, GATE_H)
    M.wall_gap(k, "Salon_Dogu", (H1, -HY), (H1, HY), 0, HH, OBSID, 90, HY, GATE_W, GATE_H)
    M.wall_gap(k, "Salon_Guney", (H0, -HY), (H1, -HY), 0, HH, OBSID, 90, 4000, 600, 520)
    M.wall_gap(k, "Salon_Kuzey", (H0, HY), (H1, HY), 0, HH, OBSID, 90, 4300, 460, 460, gap_z0=700)
    for i, x in enumerate((1500, 2700, 3900, 5100)):
        for s in (-1, 1):
            k.box(f"Salon_Sutun_{i}_{s}", (x, s * 1250, HH / 2), (240, 240, HH), OBSID, sub="Geometri/Sutunlar")
            k.box(f"Salon_Sutun_Taban_{i}_{s}", (x, s * 1250, 50), (320, 320, 100), "MI_Env_Trim_Gold", sub="Geometri/Sutunlar")
            M.torch(k, x, s * 1105, 620, violet=True, power=8000)
        k.light(f"Salon_Isik_{i}", (x, 0, 1500), (0.7, 0.58, 1.0), 42000, 3000)
        k.box(f"Salon_Kiris_{i}", (x, 0, HH - 130), (200, 2 * HY, 260), OBSID, sub="Geometri/Sutunlar")
        k.box(f"Salon_Kiris_Alt_{i}", (x, 0, HH - 275), (240, 2 * HY, 30), "MI_Env_Trim_Gold", sub="Geometri/Sutunlar")
        for s in (-1, 1):
            k.mesh("Buttress", f"Salon_Destek_{i}_{s}", (x, s * (HY + 45), 0), 90 * s, (1.6, 1.2, 1.9))
            k.light(f"Salon_Nef_{i}_{s}", (x, s * 1850, 420), (0.55, 0.45, 1.0), 14000, 1600)
    for s in (-1, 1):
        g = v.gallery(k, f"Salon_Galeri_{s}", (2000, s * 2000), (5900, s * 2000), 700, stairs=(("start", 900),), spawn_tag="CISpawnD3", spawn_n=3)
        v.raw_pickup(k, "BigArmor" if s > 0 else "BigHealth", g(0.35))
        v.row(k, "Window", f"Salon_Vitray_{s}", (H0 + 200, s * (HY - 55)), (H1 - 200, s * (HY - 55)), 1250, 1400.0, scale=(1.1, 1.0, 1.3),
              sub="Geometri/Kit/Vitray")
    for x in (H0 + 300, H1 - 300):
        for s in (-1, 1):
            k.mesh("Spire", f"Salon_Kule_{x:.0f}_{s}", (x, s * (HY - 250), HH + 60), 0, (3.0, 3.0, 2.6))
    k.light("Vitray_Isik", (3500, 0, 1850), (0.45, 0.6, 1.0), 26000, 3600)
    # secret 3: a cracked wall on the north gallery that only a blast opens
    k.breakable("Salon_Catlak", (4900, HY, 930), (460, 100, 460), "MI_Env_Wall_DarkBrick_Cracked", health=120, explosive=True)
    M.hollow(k, "Salon_Gizli", 4600, 5200, HY + 85, HY + 750, 700, 1240, BRICK, "MI_Env_Floor_Dark", opening=("S", 4900, 460, 440))
    k.pickup("BigHealth", (4750, HY + 500, 740)); k.pickup("Cells", (5050, HY + 500, 740))
    k.secret("Gizli_Alan_Galeri", (4900, HY + 450, 850), (260, 260, 120))
    k.light("Salon_Gizli_Isik", (4900, HY + 420, 1100), (1.0, 0.6, 0.3), 2500, 700)
    # the blue key waits in a cage in the south wall until the hall is clear
    cage = k.door("Kafes", (4600, -HY, 260), (600, 80, 520), "MI_Env_Floor_Grate", offset=(0, 0, -540))
    M.hollow(k, "Kafes_Oda", 4250, 4950, -HY - 750, -HY - 85, 0, 600, BRICK, "MI_Env_Floor_Dark", opening=("N", 4600, 600, 520))
    k.slab("Kafes_Esik", 4300, 4900, -HY - 110, -HY + 60, 0, "MI_Env_Floor_Dark", thick=15)
    k.box("Kafes_Kaide", (4600, -HY - 500, 40), (180, 180, 80), OBSID)
    k.pickup("KeyBlue", (4600, -HY - 500, 125))
    k.light("Kafes_Isik", (4600, -HY - 380, 430), (0.2, 0.45, 1.0), 6000, 1000)
    for loc in ((2100, 500, 0), (2100, -500, 0), (4500, 550, 0), (4500, -550, 0)):
        k.crystal(loc)
    for name, loc in (("Health", (1100, 900, 40)), ("Shells", (1100, -900, 40)), ("Cells", (3300, 0, 40)), ("Belt", (5700, 900, 40)),
                      ("Armor", (5700, -900, 40)), ("Health", (3300, 1500, 40)), ("Health", (3300, -1500, 40))):
        k.pickup(name, loc)
    k.spawns("CISpawnD3", [(5900, 600, 120), (5900, -600, 120), (4500, 1500, 120), (4500, -1500, 120), (3300, 700, 120), (3300, -700, 120),
                           (5600, 1500, 120), (5600, -1500, 120)])
    d3 = k.director("Demo_3_Katedral", (3500, 0, 300), "CISpawnD3", [
        "PasRahibi:2, Golge:6, Bombaci:6",
        "PasDevi:2, PasRahibi:1, Kosucu:8, Yarasa:8",
        "PasDevi:3, PasRahibi:2, Golge:6, Bombaci:8, Kultist:8",
    ], "KATEDRAL TEM\u0130ZLEND\u0130! Kafes a\u00e7\u0131ld\u0131: mavi anahtar\u0131 al.", radius=3700, max_alive=22, doors=[cage], resupply=6)
    k.trigger("Tetik_Katedral", (1150, 0, 150), (260, 900, 150), d3, "G\u00d6LGE SALONU")
    v.crenels(k, "Salon_Dogu", (H1, -HY), (H1, HY), HH + 62)
    v.row(k, "Window", "Salon_Dis_Vitray", (H1 + 60, -1900), (H1 + 60, 1900), 900, 1250.0, scale=(2.0, 1.0, 1.9), sub="Geometri/Kit/Vitray")
    gate_frame(k, "Mavi_Dis", H1, 1, BRICK)
    gate_frame(k, "Mavi_Ic", H1, -1, BRICK)
    gate_frame(k, "Kirmizi_Ic", H0, 1, BRICK)
    for s in (-1, 1):
        k.light(f"Salon_Dis_Isik_{s}", (H1 + 500, s * 700, 700), (0.45, 0.65, 1.0), 14000, 2200)
    k.light("Mavi_Kapi_Isik", (H1 - 220, 0, 700), (0.2, 0.45, 1.0), 6500, 1000)
    k.door("Kapi_Mavi", (H1, 0, GATE_H / 2), (70, GATE_W, GATE_H), "MI_Env_Door", offset=(0, 0, GATE_H + 20), key=blue)

    # ================================================== 5 UCURUM: broken bridge under the open sky
    k.slab("Ucurum_Bas", H1, 7500, -900, 900, 0, FROST, thick=700)
    k.slab("Kopru_1", 7500, 8400, -260, 260, 0, STONE, thick=120)
    k.slab("Kopru_2", 8800, 9500, -260, 260, 0, STONE, thick=120)
    k.slab("Kopru_3", 9950, 10700, -260, 260, 0, STONE, thick=120)
    k.slab("Ucurum_Son", 10700, 12700, -1000, 1000, 0, FROST, thick=700)
    # the bottom of the chasm (deeper than the fall that brings the player back) and the rock under the hall
    k.slab("Ucurum_Dip", 5500, 14500, -6500, 6500, -2950, SNOW, thick=100)
    k.box("Salon_Temel", (H1 - 200, 0, -1500), (500, 2 * HY + 90, 2900), STONE, sub="Geometri/Ucurum")
    for i, x in enumerate((7950, 9150, 10320)):
        k.box(f"Kopru_Ayak_{i}", (x, 0, -1620), (300, 360, 3000), STONE, sub="Geometri/Kopru")
    for s in (-1, 1):
        k.wall(f"Ucurum_Korkuluk_{s}", (H1 + 40, s * 880), (7500, s * 880), 0, 110, FROST, cap="MI_Env_Snow_Cap")
        k.wall(f"Ucurum_Korkuluk_On_{s}", (7480, s * 290), (7480, s * 880), 0, 110, FROST, cap="MI_Env_Snow_Cap")
        k.wall(f"Son_Yan_{s}", (10700, s * 980), (12700, s * 980), 0, 420, FROST, cap="MI_Env_Snow_Cap")
        k.wall(f"Son_On_{s}", (10720, s * 290), (10720, s * 980), 0, 110, FROST, cap="MI_Env_Snow_Cap")
        for i in range(7):
            x = 7000 + i * 950 + M.RNG.uniform(-150, 150)
            h = M.RNG.uniform(2600, 4300)
            k.box(f"Ucurum_Buz_{s}_{i}", (x, s * M.RNG.uniform(2100, 3000), -3000 + h / 2 + 700), (780, 780, h), ICE, yaw=M.RNG.choice((0, 9, -9)), sub="Geometri/Ucurum")
    k.wall("Son_Arka", (12700, -1000), (12700, 1000), 0, 900, FROST, cap="MI_Env_Snow_Cap")
    for x in (7300, 10950):
        for s in (-1, 1):
            M.lamp(k, x, s * 650)
    for x, y, t, z in ((11700, 700, "T_IcePillar", 420), (11700, -700, "T_IcePillar", 420), (11200, 780, "T_Gravestone_Snow", 120)):
        k.decor(t, (x, y, 0), z, light=4000 if "Ice" in t else 0, color=(0.6, 0.85, 1.0), radius=1200, flicker=0.05, block=40)
    k.pickup("BigHealth", (12350, 600, 40)); k.pickup("BigArmor", (12350, -600, 40)); k.pickup("Cells", (9150, 0, 40))
    k.crystal((11500, 0, 0))

    # ================================================== 6 TAHT: the ice ring
    k.theme = v.THEMES["ice"]
    k.slab("Taht_Zemin", TX - TR - 600, TX + TR + 600, -TR - 600, TR + 600, 0, "MI_Env_Floor_Throne", thick=100)
    n = 28
    for i in range(n):
        if i == 21:
            continue            # south slot: the cracked block (secret 4)
        a = 2 * math.pi * i / n
        k.box(f"Taht_Duvar_{i}", (TX + math.cos(a) * TR, math.sin(a) * TR, 1100), (1000, 500, 2200), ICE, yaw=math.degrees(a) + 90, sub="Geometri/Arena")
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.39
        k.box(f"Taht_Sutun_{i}", (TX + math.cos(a) * 2100, math.sin(a) * 2100, 600), (300, 300, 1200), ICE, sub="Geometri/Arena")
        k.decor("T_IcePillar", (TX + math.cos(a) * 2600, math.sin(a) * 2600, 0), 380, light=7000, color=(0.55, 0.85, 1.0), radius=1900, flicker=0.05, block=40)
    k.stairs("Taht_Basamak", (TX + 2000, 0, 0), (TX + 2800, 0, 320), 1800, ICE, steps=8)
    k.box("Taht_Platform", (TX + 3250, 0, 160), (900, 2400, 320), ICE)
    k.box("Taht_Koltuk", (TX + 3560, 0, 700), (280, 700, 760), "MI_Env_Floor_Throne")
    for y in (-900, 900):
        k.decor("T_BannerKing", (TX + 3600, y, 700), 420, stand=False)
        k.mesh("Spire", f"Taht_Sivri_{y}", (TX + 3560, y, 320), 0, (0.6, 0.6, 1.4))
    k.light("Taht_Isigi", (TX + 3100, 0, 1400), (0.6, 0.8, 1.0), 20000, 3500)
    k.light("Taht_Orta_Isik", (TX, 0, 1700), (0.55, 0.75, 1.0), 45000, 5000)
    k.breakable("Taht_Catlak", (TX, -TR, 600), (1000, 500, 1200), ICE, health=120, explosive=True)
    k.box("Taht_Catlak_Ust", (TX, -TR, 1700), (1000, 500, 1000), ICE, sub="Geometri/Arena")
    k.crystal((TX + 480, -TR + 520, 0))
    M.hollow(k, "Taht_Gizli", TX - 450, TX + 450, -TR - 1100, -TR - 250, 0, 600, ICE, "MI_Env_Ice_Floor", opening=("N", TX, 900, 560))
    k.pickup("BigHealth", (TX - 200, -TR - 700, 40)); k.pickup("BigArmor", (TX + 200, -TR - 700, 40)); k.pickup("Cells", (TX, -TR - 900, 40))
    k.secret("Gizli_Alan_Taht", (TX, -TR - 700, 150), (380, 350, 120))
    k.light("Taht_Gizli_Isik", (TX, -TR - 700, 450), (0.6, 0.9, 1.0), 2500, 800)
    for i, deg in enumerate((60, 120, 240, 300)):
        a = math.radians(deg)
        c = (TX + math.cos(a) * 3050, math.sin(a) * 3050)
        t = (-math.sin(a) * 600, math.cos(a) * 600)
        g = v.gallery(k, f"Taht_Balkon_{i}", (c[0] - t[0], c[1] - t[1]), (c[0] + t[0], c[1] + t[1]), 450, stairs=(("end", 520),),
                      spawn_tag="CISpawnD4", spawn_n=2)
        v.raw_pickup(k, ("BigHealth", "BigArmor", "BigHealth", "BigArmor")[i], g(0.5))
    for i in range(12):
        a = 2 * math.pi * i / 12 + 0.13
        k.pickup(("Shells", "Cells", "Belt", "Health", "Bullets", "Armor")[i % 6], (TX + math.cos(a) * 1400, math.sin(a) * 1400, 40))
        if i % 2 == 0:
            k.crystal((TX + math.cos(a + 0.26) * 1650, math.sin(a + 0.26) * 1650, 0))
    k.spawns("CISpawnD4", M.ring_points(TX, 0, 3150, 16, z=120, start=0.2) + M.ring_points(TX, 0, 1000, 5, z=120, start=0.5))
    boss_point = k.target("Kral_Dogma", (TX + 3100, 0, 700), 180)
    victory = k.portal("Portal_Zafer", (TX + 3000, 0, 480), victory=True, message="YANSIMA PAR\u00c7ALANDI!  Portal a\u00e7\u0131ld\u0131.")
    d4 = k.director("Demo_4_Taht", (TX, 0, 300), "CISpawnD4", [
        "Kultist:12, Kosucu:12, Bombaci:8, Golge:6, Yarasa:8, PasRahibi:2, PasDevi:2",
        "KisKrali:1, Golge:4, Bombaci:6, Kosucu:6, Yarasa:6",
    ], "YANSIMA PAR\u00c7ALANDI!", radius=TR + 300, max_alive=22, portal=victory, boss_point=boss_point, resupply=12,
        refill=("Kultist:3, Kosucu:3, Bombaci:3, Golge:2, Yarasa:4, PasRahibi:1", 9, 7), resupply_interval=14.0)
    arrive = k.target("Taht_Varis", (TX - 3000, 0, 120), 0)
    gatep = k.portal("Portal_Taht", (12250, 0, 160), message="")
    gatep.set_editor_property("start_active", True)
    gatep.set_editor_property("destination", arrive)
    gatep.set_editor_property("director_to_start", d4)
    gatep.set_editor_property("arrival_message", unreal.Text("KI\u015e KRALININ TAHTI"))

    k.theme = v.THEMES["snow"]
    # ================================================== signposts
    sign(k, "Tabela_Baslangic", (-12100, 0, 150), (120, 1450, 150),
         "[1-5]  Be\u015f silah\u0131n be\u015fi de sende. Cephane kendili\u011finden dolar: h\u0131zl\u0131 oyna!")
    sign(k, "Tabela_Run", (-11500, 0, 150), (120, 1450, 150), "Kap\u0131n\u0131n \u00fcst\u00fcndeki parlayan r\u00fcn\u00fc vur. Turuncu kristaller patlar.")
    sign(k, "Tabela_Yetenek", (-10250, 0, 150), (180, 900, 150), "[<7>] Buz Novas\u0131   [<8>] \u00c7\u0131\u011f H\u00fccumu   [<9>] Buz Meteoru: saniyeler i\u00e7inde yeniden haz\u0131r.")
    sign(k, "Tabela_RunTasi", (-2300, 1750, 150), (460, 120, 150), "[<6>]  R\u00fcn ta\u015f\u0131na dokun: ta\u015f kap\u0131 a\u00e7\u0131l\u0131r.")
    sign(k, "Tabela_Anahtar", (-2300, -1750, 150), (460, 120, 150), "K\u0131rm\u0131z\u0131 anahtar k\u0131rm\u0131z\u0131 kap\u0131y\u0131 a\u00e7ar.")
    sign(k, "Tabela_Kopru", (7050, 0, 150), (200, 850, 150), "[<4>]  K\u00f6pr\u00fc k\u0131r\u0131k: z\u0131pla. D\u00fc\u015fersen son bast\u0131\u011f\u0131n yere d\u00f6nersin.")
    sign(k, "Tabela_Kalkan", (12000, 0, 150), (160, 950, 150), "Kral\u0131n kalkan\u0131n\u0131 yaln\u0131z yetenekler k\u0131rar: [<7>] [<8>] [<9>]")

    path(k, "A", (-12500, 0, 100), (-9300, 300, 100), (-5300, 300, 100), (-3300, 200, 100), (-2300, 1900, 100))
    path(k, "B", (-2300, 1900, 100), (-2300, -1900, 100), (-1250, 200, 100), (900, 0, 100), (4600, -2650, 100), (6100, 0, 100), (7000, 0, 100))
    path(k, "C", (-4900, 0, 100), (-4200, -600, 100))
    path(k, "D", (900, 0, 100), (2100, 2000, 800), (4900, 2000, 800))
    path(k, "E", (11000, 0, 100), (12100, 0, 100))
    path(k, "F", (TX - 3000, 0, 100), (TX, 0, 100), (TX + 3000, 0, 420))
    k.nav((-300, 0, 500), (13200, 3600, 1300))
    n2 = k.nav((TX, 0, 500), (TR + 700, TR + 1300, 1300))
    n2.set_actor_label("Nav_Sinirlari_Taht")
