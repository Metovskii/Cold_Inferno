import os
from PIL import Image, ImageDraw
import world
import pathlib
OUT = str(pathlib.Path(__file__).resolve().parents[2] / "SourceArt" / "ColdInferno" / "Art")
def save(folder, name, img):
    os.makedirs(f"{OUT}/{folder}", exist_ok=True); img.save(f"{OUT}/{folder}/{name}.png")
for folder, items in world.build().items():
    for name, img in items.items(): save("FX" if folder == "FX2" else folder, name, img)
# Weapon pickups use the side views from realweapons.py (reference art: SourceArt/ColdInferno/Reference, CC0).
import realweapons
REF = str(pathlib.Path(OUT).parent / "Reference" / "temp_pistol.png")
import doomweapons  # Doom-style front view, one right hand, classic models
for wname, states in doomweapons.build().items():
    for state, frames in states.items():
        for i, f in enumerate(frames): save("Weapons", f"T_{wname}_{state}_{i}", f)
for name, img in realweapons.pickups(REF).items():
    save("Pickups", f"T_Pickup_{name}", img)
# contact sheet
tiles = []
for folder in ("Pickups", "FX", "Decor", "Env", "UI"):
    for fn in sorted(os.listdir(f"{OUT}/{folder}")):
        tiles.append((folder, fn, Image.open(f"{OUT}/{folder}/{fn}")))
S = 3; cell = 200; cols = 8
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new("RGB", (cols * cell, rows * cell), (30, 30, 34)); d = ImageDraw.Draw(sheet)
for i, (folder, fn, im) in enumerate(tiles):
    x, y = (i % cols) * cell, (i // cols) * cell
    s = min(S, (cell - 24) // max(im.width, im.height)) or 1
    big = im.resize((im.width * s, im.height * s), Image.NEAREST).convert("RGBA")
    sheet.paste(big, (x + (cell - big.width) // 2, y + 4), big)
    d.text((x + 4, y + cell - 16), fn[2:-4][:28], fill=(200, 200, 200))
sheet.save("onizleme.png")
print(len(tiles), "tiles")
