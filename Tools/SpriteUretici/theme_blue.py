"""Blue / purple / dark-green recolour of every character, plus a readability test on turquoise ground.
Warm accents (eyes, embers, fire) are kept bright so enemies pop out of a turquoise map."""
from PIL import Image, ImageDraw, ImageFont
import cultist
import demons
from pixel import sheet, preview

# ---------------------------------------------------------------- palettes
IMP = dict(SKIN=(34, 92, 58, 255), SKIN_L=(70, 140, 80, 255), SKIN_D=(16, 48, 34, 255))
BRUTE = dict(SKIN=(70, 52, 140, 255), SKIN_L=(112, 92, 190, 255), SKIN_D=(36, 24, 82, 255),
             RUST=(46, 52, 74, 255), RUST_L=(84, 94, 124, 255), RUST_D=(24, 26, 42, 255))
PRIEST = dict(ROBE=(64, 30, 104, 255), ROBE_L=(102, 56, 150, 255), ROBE_D=(32, 14, 58, 255),
              GOLD=(255, 170, 60, 255))
WARM = dict(EYE_Y=(255, 170, 40, 255), MAW=(10, 6, 20, 255))
CULT = dict(ROBE=(44, 40, 112, 255), ROBE_L=(76, 72, 160, 255), ROBE_D=(22, 20, 64, 255),
            FOLD=(18, 16, 52, 255), HOOD_IN=(10, 8, 24, 255), EYE=(255, 170, 40, 255),
            BELT=(30, 40, 30, 255), FEET=(20, 24, 30, 255))


def apply(module, values):
    for k, v in values.items():
        setattr(module, k, v)


def build_all():
    apply(demons, WARM)
    apply(demons, IMP)
    imp = demons.build_imp()
    apply(demons, BRUTE)
    brute = demons.build_brute()
    apply(demons, PRIEST)
    priest = demons.build_priest()
    apply(cultist, CULT)
    # the cultist's eye colour is a default argument, so rebuild its frames with the new eye passed in
    b = cultist.body
    cultist.body = lambda *a, **k: b(*a, **({"eyes": CULT["EYE"]} | k))
    cult = cultist.build()
    return {"kultist": (cult, 32, 48), "kosucu_iblis": (imp, 32, 48),
            "pas_devi": (brute, 48, 64), "pas_rahibi": (priest, 48, 64)}


def contrast_test(chars):
    """First idle frame of every character on three turquoise grounds."""
    grounds = [("Koyu turkuaz zemin", (14, 52, 58)), ("Turkuaz duvar", (30, 120, 128)),
               ("Açık turkuaz", (90, 190, 190))]
    scale, pad, head, label_w = 4, 14, 40, 210
    cols = [(rows[0][0], fw, fh) for rows, fw, fh in chars.values()]
    cw = max(fw for _, fw, _ in cols) * scale
    ch = max(fh for _, _, fh in cols) * scale
    W = label_w + len(cols) * (cw + pad) + pad
    H = head + len(grounds) * (ch + pad) + pad
    out = Image.new("RGB", (W, H), (24, 24, 28))
    d = ImageDraw.Draw(out)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)
    d.text((pad, 10), "Okunabilirlik testi: karakterler turkuaz zeminde", fill=(230, 230, 230), font=font)
    for r, (name, rgb) in enumerate(grounds):
        y = head + r * (ch + pad)
        d.text((pad, y + ch // 2 - 9), name, fill=(210, 210, 210), font=font)
        for c, (f, fw, fh) in enumerate(cols):
            x = label_w + c * (cw + pad)
            d.rectangle([x, y, x + cw - 1, y + ch - 1], fill=rgb)
            big = f.resize((fw * scale, fh * scale), Image.NEAREST)
            out.paste(big, (x + (cw - big.width) // 2, y + ch - big.height), big)
    return out


if __name__ == "__main__":
    chars = build_all()
    labels = {"kultist": ["Yürüme", "Saldırı", "Hasar", "Ölüm"],
              "kosucu_iblis": ["Yürüme", "Saldırı", "Hasar", "Ölüm"],
              "pas_devi": ["Yürüme", "Ezme", "Hasar", "Ölüm"],
              "pas_rahibi": ["Süzülme", "Çağırma", "Işın", "Hasar", "Ölüm"]}
    titles = {"kultist": "Kültist", "kosucu_iblis": "Koşucu İblis", "pas_devi": "Pas Devi",
              "pas_rahibi": "Pas Rahibi (boss)"}
    for key, (rows, fw, fh) in chars.items():
        sheet(rows, fw, fh, 4).save(f"out/mavi/{key}_sheet.png")
        preview(rows, labels[key], fw, fh, 4, 5 if fw == 32 else 4,
                f"{titles[key]} · {fw}x{fh} · mavi-mor-yeşil palet").save(f"out/mavi/{key}_onizleme.png")
    contrast_test(chars).save("out/mavi/okunabilirlik_testi.png")
