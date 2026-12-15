"""Cold Inferno v0.9.2 UI art: 9-slice frames, buttons, banners, divider, lock, achievement icons.
Writes PNGs to SourceArt/ColdInferno/Art/UI (imported by Scripts/Unreal/cold_inferno_maps.py)."""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "SourceArt", "ColdInferno", "Art", "UI"))

K = (8, 8, 16, 255)
ICE = {"hi": (170, 235, 255, 255), "mid": (70, 150, 205, 255), "lo": (25, 60, 105, 255), "fill": (10, 20, 38, 236), "fill2": (14, 28, 52, 236)}
GOLD = {"hi": (255, 222, 130, 255), "mid": (215, 150, 50, 255), "lo": (115, 70, 20, 255), "fill": (20, 16, 26, 238), "fill2": (30, 22, 32, 238)}


def save(name, img):
    os.makedirs(OUT, exist_ok=True)
    img.save(os.path.join(OUT, name + ".png"))


def frame(p):
    s = 32
    im = Image.new("RGBA", (s, s), p["fill"])
    px = im.load()
    for i in range(s):
        for j in range(s):
            if i == 0 or j == 0 or i == s - 1 or j == s - 1:
                px[i, j] = K
            elif i == 1 or j == 1:
                px[i, j] = p["hi"]
            elif i == s - 2 or j == s - 2:
                px[i, j] = p["mid"]
            elif i == 2 or j == 2 or i == s - 3 or j == s - 3:
                px[i, j] = p["lo"]
            elif j < 8:
                px[i, j] = p["fill2"]  # slightly lighter band under the top edge
    # corner gems: a diamond on each corner of the frame
    for cx, cy in ((3, 3), (s - 4, 3), (3, s - 4), (s - 4, s - 4)):
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                d = abs(dx) + abs(dy)
                x, y = cx + dx, cy + dy
                if d == 2:
                    px[x, y] = K
                elif d == 1:
                    px[x, y] = p["mid"]
                elif d == 0:
                    px[x, y] = p["hi"]
    # little icicles hanging from the top corners
    for x0 in (6, s - 7):
        for k, length in enumerate((3, 2, 4)):
            x = x0 + (k - 1) if x0 < s // 2 else x0 - (k - 1)
            for y in range(3, 3 + length):
                px[x, y] = p["hi"] if y < 3 + length - 1 else p["mid"]
    return im


def button(fill, top, bottom, edge, inset=False):
    s = 16
    im = Image.new("RGBA", (s, s), fill)
    px = im.load()
    for i in range(s):
        for j in range(s):
            if i == 0 or j == 0 or i == s - 1 or j == s - 1:
                px[i, j] = K
            elif j == 1 or i == 1:
                px[i, j] = bottom if inset else top
            elif j == s - 2 or i == s - 2:
                px[i, j] = top if inset else bottom
            elif j == 2 and not inset:
                px[i, j] = edge
    # notched corners
    for x, y in ((1, 1), (s - 2, 1), (1, s - 2), (s - 2, s - 2)):
        px[x, y] = K
    return im


def banner(p):
    w, h = 48, 24
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    body_top, body_bot = 3, h - 4
    for x in range(w):
        for y in range(h):
            inside = body_top <= y <= body_bot
            # swallow-tail notch at both ends
            edge = min(x, w - 1 - x)
            mid = (body_top + body_bot) / 2
            if edge < 5 and abs(y - mid) < (5 - edge) * 0.9:
                inside = False
            if not inside:
                continue
            if y == body_top or y == body_bot:
                px[x, y] = K
            elif y == body_top + 1:
                px[x, y] = p["hi"]
            elif y == body_bot - 1:
                px[x, y] = p["lo"]
            else:
                px[x, y] = p["mid"] if y < mid else (p["mid"][0] * 3 // 4, p["mid"][1] * 3 // 4, p["mid"][2] * 3 // 4, 255)
    # outline the notch
    out = im.copy()
    opx = out.load()
    for x in range(w):
        for y in range(h):
            if px[x, y][3] == 0 and any(0 <= x + dx < w and 0 <= y + dy < h and px[x + dx, y + dy][3] > 0 and px[x + dx, y + dy] != K
                                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                opx[x, y] = K
    return out


def divider():
    w, h = 64, 6
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for x in range(w):
        fade = min(x, w - 1 - x)
        if fade < 3:
            continue
        a = min(255, 60 + fade * 30)
        px[x, 2] = (120, 210, 245, a)
        px[x, 3] = (40, 90, 140, a)
    for cx in (8, w - 9):  # small diamonds near the ends
        for dx, dy, c in ((0, 0, ICE["hi"]), (1, 0, ICE["mid"]), (-1, 0, ICE["mid"]), (0, 1, ICE["mid"]), (0, -1, ICE["mid"])):
            y = 2 + dy if dy <= 0 else 3 + dy - 1
            px[cx + dx, max(0, min(h - 1, 2 + dy + (1 if dy > 0 else 0)))] = c
        px[cx, 0], px[cx, 5] = ICE["mid"], ICE["mid"]
    return im


def sprite(rows, palette):
    h, w = len(rows), max(len(r) for r in rows)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in palette:
                px[x, y] = palette[ch]
    return im


PAL = {
    "k": K, "w": (240, 248, 255, 255), "i": (170, 235, 255, 255), "b": (70, 150, 205, 255), "d": (25, 60, 105, 255),
    "y": (255, 222, 130, 255), "o": (215, 150, 50, 255), "n": (115, 70, 20, 255),
    "r": (230, 60, 50, 255), "m": (140, 25, 30, 255), "p": (180, 110, 240, 255), "v": (90, 40, 150, 255),
    "g": (150, 160, 175, 255), "s": (85, 95, 110, 255), "f": (255, 150, 60, 255),
}

ICONS = {
    0: [  # first step: boot
        "................",
        "......kkkk......",
        ".....kbiibk.....",
        ".....kbiibk.....",
        ".....kbiibk.....",
        ".....kbiibk.....",
        ".....kbiibk.....",
        ".....kbiibkk....",
        "....kbbiiibbk...",
        "...kbbiiiiiibk..",
        "...kbiiiiiiiibk.",
        "...kddddddddddk.",
        "...kkkkkkkkkkkk.",
        "................",
        "..i...i...i.....",
        "................"],
    1: [  # cardinal: mitre
        ".......kk.......",
        "......kwwk......",
        ".....kwrrwk.....",
        "....kwrrrrwk....",
        "...kwrrwwrrwk...",
        "...kwrrwwrrwk...",
        "...kwwwwwwwwk...",
        "...kwrrwwrrwk...",
        "...kwrrwwrrwk...",
        "...kmrrwwrrmk...",
        "...kmmrwwrmmk...",
        "...kyyyyyyyyk...",
        "...kokkkkkkok...",
        "...kk......kk...",
        "................",
        "................"],
    2: [  # colossus breaker: cracked boulder
        "................",
        ".....kkkkkk.....",
        "...kkiiibbbkk...",
        "..kiiibbkbbbdk..",
        ".kiibbbbkbbbbdk.",
        ".kibbbbkbbbbbdk.",
        "kibbbbbkkbbbbddk",
        "kbbbbbbbkbbbbddk",
        "kbbbbbbkbbbbbddk",
        "kbbbbbkbbbbbdddk",
        ".kbbbbkbbbbbddk.",
        ".kdbbbbkbbbdddk.",
        "..kddbbkbbdddk..",
        "...kkddddddkk...",
        ".....kkkkkk.....",
        "................"],
    3: [  # shadow hunter: eye
        "................",
        "................",
        "................",
        ".....kkkkkk.....",
        "...kkvvvvvvkk...",
        "..kvvppppppvvk..",
        ".kvppwwkkwwppvk.",
        "kvppwwkppkwwppvk",
        "kvppwwkppkwwppvk",
        ".kvppwwkkwwppvk.",
        "..kvvppppppvvk..",
        "...kkvvvvvvkk...",
        ".....kkkkkk.....",
        "................",
        "................",
        "................"],
    4: [  # end of winter: ice crown
        "................",
        "................",
        "..k....kk....k..",
        ".kik..kiik..kik.",
        ".kiik.kiik.kiik.",
        ".kiiikkiikkiiik.",
        ".kiiiiiiiiiiiik.",
        ".kibbiiwwiibbik.",
        ".kibbbiwwibbbik.",
        ".kbbbbbbbbbbbbk.",
        ".kddddddddddddk.",
        ".kkkkkkkkkkkkkk.",
        "................",
        "................",
        "................",
        "................"],
    5: [  # star collector
        ".......kk.......",
        "......kyyk......",
        "......kyyk......",
        ".....kyyyyk.....",
        "kkkkkkyyyykkkkkk",
        "kyyyyyywyyyyyyyk",
        ".kooyyywyyyyook.",
        "..kooyyyyyyook..",
        "...kooyyyyook...",
        "...kooyooyook...",
        "..kooyykkyyook..",
        "..kooykk.kkook..",
        ".kookk....kkook.",
        ".kkk........kkk.",
        "................",
        "................"],
    6: [  # shining crown
        "..y....y....y...",
        ".yky..yky..yky..",
        "..k....k....k...",
        ".kyk..kyyk..kyk.",
        ".kyyk.kyyk.kyyk.",
        ".kyyykkyykkyyyk.",
        ".kyyyyyyyyyyyyk.",
        ".kyryyyyyyyyryk.",
        ".kyyyyybyyyyyyk.",
        ".koooooooooooook",
        ".knnnnnnnnnnnnk.",
        ".kkkkkkkkkkkkkk.",
        "................",
        "....y......y....",
        "................",
        "................"],
    7: [  # secret hunter: key
        "................",
        "....kkkk........",
        "...kyyyyk.......",
        "..kyokkoyk......",
        "..kyk..kyk......",
        "..kyk..kyk......",
        "..kyokkoyk......",
        "...kyyyyk.......",
        "....kyyk........",
        "....kyyk........",
        "....kyyykk......",
        "....kyyyyk......",
        "....kyyk........",
        "....kyyykk......",
        "....kyyyyk......",
        ".....kkkk......."],
    8: [  # undying: heart
        "................",
        "................",
        "..kkkk....kkkk..",
        ".krrrrk..krrrrk.",
        "krwwrrrkkrrrrrmk",
        "krwrrrrrrrrrrrmk",
        "krrrrrrrrrrrrrmk",
        "krrrrrrrrrrrrrmk",
        ".krrrrrrrrrrrmk.",
        "..krrrrrrrrrmk..",
        "...krrrrrrrmk...",
        "....krrrrrmk....",
        ".....krrrmk.....",
        "......krmk......",
        ".......kk.......",
        "................"],
    9: [  # massacre: skull
        "................",
        ".....kkkkkk.....",
        "...kkwwwwwwkk...",
        "..kwwwwwwwwwgk..",
        "..kwwwwwwwwwgk..",
        ".kwwkkkwwkkkwgk.",
        ".kwwkkkwwkkkwgk.",
        ".kwwkkkwwkkkwgk.",
        "..kwwwwkkwwwgk..",
        "..kgwwwwwwwwgk..",
        "...kgwkwkwkgk...",
        "...kgwwwwwwgk...",
        "....kkwkwkkk....",
        "......kkk.......",
        "................",
        "................"],
    10: [  # ice master: snowflake
        ".......kk.......",
        "....k..ki..k....",
        "...kik.ki.kik...",
        "....kikiikik....",
        ".k...kiwwik...k.",
        "kik...kwwk...kik",
        ".kiiiikwwkiiiik.",
        "kkiwwwwwwwwwwikk",
        "kkiwwwwwwwwwwikk",
        ".kiiiikwwkiiiik.",
        "kik...kwwk...kik",
        ".k...kiwwik...k.",
        "....kikiikik....",
        "...kik.ki.kik...",
        "....k..ki..k....",
        ".......kk......."],
    11: [  # nightmare: burning skull
        "...f...f...f....",
        "..frf.frf.frf...",
        "..frrffrrffrrf..",
        "...kkkkkkkkkk...",
        "..kwwwwwwwwwgk..",
        ".kwwwwwwwwwwwgk.",
        ".kwkkkwwwkkkwgk.",
        ".kwkrkwwwkrkwgk.",
        ".kwkkkwwwkkkwgk.",
        "..kwwwwkwwwwgk..",
        "..kgwwwwwwwwgk..",
        "...kgwkwkwkgk...",
        "...kgwwwwwwgk...",
        "....kkwkwkkk....",
        "......kkk.......",
        "................"],
}

# v0.10.2 achievements 12-19
ICONS.update({
    12: [  # 100 kills: cleaver
        "................",
        "..kkkkkkkk......",
        ".kwiiiiiigk.....",
        ".kiiiiiiiigk....",
        ".kiikkiiiiigk...",
        ".kiikkiiiiiigk..",
        ".kiiiiiiiiiiigk.",
        ".kgggggggggggggk",
        "..kkkkkkkkkkkkk.",
        "..........knnk..",
        "..........knnk..",
        "..........knnk..",
        "..........knnk..",
        "..........kook..",
        "...........kk...",
        "................"],
    13: [  # 500 kills: two skulls
        "................",
        "..kkkk....kkkk..",
        ".kwwwwk..kwwwwk.",
        "kwwwwwwkkwwwwwwk",
        "kwkkwkwkkwkkwkwk",
        "kwkrwkwkkwkrwkwk",
        "kwwwwwwkkwwwwwwk",
        ".kwwkwk..kwwkwk.",
        ".kwkwkk..kwkwkk.",
        "..kkkk....kkkk..",
        ".....kkkkkk.....",
        "....kwwwwwwk....",
        "...kwkkwwkkwk...",
        "...kwkrwwkrwk...",
        "....kwwkkwwk....",
        ".....kkkkkk....."],
    14: [  # headshots: crosshair on a head
        ".......kk.......",
        ".......rr.......",
        "....kkkrrkkk....",
        "...kgggrrgggk...",
        "..kgggg..ggggk..",
        "..kgg.kkkk.ggk..",
        "rrrr.kwwwwk.rrrr",
        "rrrr.kwkkwk.rrrr",
        "..kgg.kwwk.ggk..",
        "..kgggkwwkgggk..",
        "...kgggrrgggk...",
        "....kkkrrkkk....",
        ".......rr.......",
        ".......kk.......",
        "................",
        "................"],
    15: [  # shatter: broken ice shards
        "................",
        "...k.......k....",
        "..kik.....kik...",
        "..kiik...kiibk..",
        "...kiik.kiibk...",
        "....kib.kbbk....",
        ".kk..k...k...kk.",
        "kiik.........kik",
        ".kibk..kk...kibk",
        "..kk..kiik...kk.",
        "......kibk......",
        "...kk..kk...kk..",
        "..kiik.....kiik.",
        "...kbik...kibk..",
        "....kk.....kk...",
        "................"],
    16: [  # crystals: crystal with a burst
        "..f.....f.....f.",
        "...f...kk....f..",
        "....f.kiik..f...",
        "......kiibk.....",
        ".....kiwibbk....",
        ".....kiwiibk....",
        "f...kiiwiibbk..f",
        ".f..kiiwiibbk.f.",
        "....kbiiiibbk...",
        "....kbbiibbdk...",
        ".....kbbbbdk....",
        ".....kdbbbdk....",
        "f.....kdddk....f",
        "......kddk......",
        ".....f.kk.f.....",
        "....f......f...."],
    17: [  # rust priest: ram skull
        "..kkk......kkk..",
        ".kgggk....kgggk.",
        "kgk.kgk..kgk.kgk",
        "kgk..kgkkgk..kgk",
        ".kgk..kwwk..kgk.",
        "..kk.kwwwwk.kk..",
        "....kwwwwwwk....",
        "....kwkkwkkwk...",
        "....kwkpwkpwk...",
        "....kwwwwwwwk...",
        ".....kwwkwwk....",
        ".....kwwwwwk....",
        "......kwkwk.....",
        "......kwwwk.....",
        ".......kkk......",
        "................"],
    18: [  # untouchable: shield
        "................",
        "...kkkkkkkkkk...",
        "..kiiiiiiiiibk..",
        "..kiwwwiiiibbk..",
        "..kiwiiiiiibbk..",
        "..kiiiiyyiibbk..",
        "..kiiiyyyyibbk..",
        "..kiiiiyyiibbk..",
        "..kiiiiyyiibbk..",
        "...kiiiiiibbk...",
        "...kbiiiibbdk...",
        "....kbiibbdk....",
        ".....kbbbdk.....",
        "......kbdk......",
        ".......kk.......",
        "................"],
    19: [  # full arsenal: three shells
        "................",
        "...kk..kk..kk...",
        "..kyyk.kyyk.kyyk",
        "..kyyk.kyyk.kyyk",
        "..kook.kook.kook",
        "..krrk.krrk.krrk",
        "..krrk.krrk.krrk",
        "..krmk.krmk.krmk",
        "..krmk.krmk.krmk",
        "..krmk.krmk.krmk",
        "..krmk.krmk.krmk",
        "..kyyk.kyyk.kyyk",
        "..kook.kook.kook",
        "..kkkk.kkkk.kkkk",
        "................",
        "................"],
})

LOCK = [
    "...kkkk...",
    "..kgsssk..",
    ".kgk..ksk.",
    ".kgk..ksk.",
    "kkkkkkkkkk",
    "kooyyyyook",
    "koyykkyyok",
    "koyykkyyok",
    "kooyykyook",
    "koooooooon",
    "knnnnnnnnk",
    "kkkkkkkkkk"]

SLOT_EMPTY = [
    "........................",
    "...........kk...........",
    "..........kbbk..........",
    ".........kbiibk.........",
    "....kk...kbiibk...kk....",
    "...kbbk...kbbk...kbbk...",
    "...kbibk..kbbk..kbibk...",
    "....kbibk.kbbk.kbibk....",
    ".....kbibkkbbkkbibk.....",
    "......kbibbiibbibk......",
    ".kkkk..kbiiwwiibk..kkkk.",
    "kbbbbkkkbiwwwwibkkkbbbbk",
    "kbbbbkkkbiwwwwibkkkbbbbk",
    ".kkkk..kbiiwwiibk..kkkk.",
    "......kbibbiibbibk......",
    ".....kbibkkbbkkbibk.....",
    "....kbibk.kbbk.kbibk....",
    "...kbibk..kbbk..kbibk...",
    "...kbbk...kbbk...kbbk...",
    "....kk...kbiibk...kk....",
    ".........kbiibk.........",
    "..........kbbk..........",
    "...........kk...........",
    "........................"]


def main():
    save("T_UI_Frame", frame(ICE))
    save("T_UI_FrameGold", frame(GOLD))
    save("T_UI_Btn", button((18, 62, 86, 240), (90, 170, 210, 255), (8, 30, 46, 255), (40, 110, 150, 255)))
    save("T_UI_BtnHover", button((28, 105, 135, 250), (170, 240, 255, 255), (12, 50, 72, 255), (90, 200, 235, 255)))
    save("T_UI_BtnPress", button((60, 150, 180, 255), (170, 240, 255, 255), (12, 50, 72, 255), (90, 200, 235, 255), inset=True))
    save("T_UI_BtnOff", button((26, 30, 38, 220), (70, 78, 90, 255), (14, 16, 22, 255), (40, 46, 56, 255)))
    save("T_UI_Banner", banner(ICE))
    save("T_UI_BannerGold", banner(GOLD))
    save("T_UI_Divider", divider())
    save("T_UI_Lock", sprite(LOCK, PAL))
    save("T_UI_SlotEmpty", sprite(SLOT_EMPTY, PAL))
    for i, rows in ICONS.items():
        assert len(rows) == 16 and all(len(r) == 16 for r in rows), i
        save(f"T_Ach_{i}", sprite(rows, PAL))
    print("UI art ->", OUT)


if __name__ == "__main__":
    main()
