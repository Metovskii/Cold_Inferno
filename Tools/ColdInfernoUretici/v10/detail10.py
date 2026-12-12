"""Cold Inferno v0.9.3 detail pass: doubles the resolution of the environment textures, props and enemy sheets
and adds detail (crisper 1-pixel outlines, light from the upper left, rim light, fine texture, frost sparkle).
Reads the v0.9 art from v10/base/<folder> and writes SourceArt/ColdInferno/Art/<folder> (safe to run again)."""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "base")
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "SourceArt", "ColdInferno", "Art"))
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47


def scale2x(a, wrap=False):
    """EPX / Scale2x on an (H, W, 4) uint8 array: doubles the size, keeps hard pixel edges but smooths diagonals."""
    h, w = a.shape[:2]
    if wrap:
        P = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode="wrap")
    else:
        P = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode="edge")
    E = P[1:-1, 1:-1]
    B, H = P[:-2, 1:-1], P[2:, 1:-1]
    D, F = P[1:-1, :-2], P[1:-1, 2:]
    eq = lambda x, y: np.all(x == y, axis=-1)
    c = (~eq(B, H)) & (~eq(D, F))
    e0 = np.where((c & eq(D, B))[..., None], D, E)
    e1 = np.where((c & eq(B, F))[..., None], F, E)
    e2 = np.where((c & eq(D, H))[..., None], D, E)
    e3 = np.where((c & eq(H, F))[..., None], F, E)
    out = np.zeros((h * 2, w * 2, 4), np.uint8)
    out[0::2, 0::2], out[0::2, 1::2], out[1::2, 0::2], out[1::2, 1::2] = e0, e1, e2, e3
    return out


def luma(rgb):
    return rgb[..., 0] * 0.3 + rgb[..., 1] * 0.59 + rgb[..., 2] * 0.11


def bayer(h, w):
    return np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]


def sprite_detail(img, cell=None):
    """Sprites with alpha: 2x, thin black outline, directional shading from the silhouette, rim light, texture."""
    a0 = np.array(img.convert("RGBA"))
    op0 = a0[..., 3] > 0
    # the outline is the ring of opaque pixels that touch transparency in the original art (not every dark colour)
    ring0 = op0 & ndimage.binary_dilation(~op0, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]], border_value=1)
    ring0 &= luma(a0[..., :3].astype(np.float32)) < 60
    a = scale2x(a0)
    H, W = a.shape[:2]
    rgb = a[..., :3].astype(np.float32)
    op = a[..., 3] > 0
    outline = op & np.kron(ring0, np.ones((2, 2), bool)).astype(bool)
    trans = ~op
    near_trans = ndimage.binary_dilation(trans, structure=np.ones((3, 3)), border_value=1)
    # 1) thin the doubled outline: outline pixels not touching transparency take their inner neighbour's colour
    inner_ol = outline & ~near_trans
    if inner_ol.any():
        src = op & ~outline
        _, (iy, ix) = ndimage.distance_transform_edt(~src, return_indices=True)
        far = ndimage.distance_transform_edt(~src) > 2.5
        fix = inner_ol & ~far
        rgb[fix] = rgb[iy[fix], ix[fix]]
        outline = outline & ~fix
    body = op & ~outline
    # 2) light from the upper left: the inward normal of the silhouette (per animation cell)
    dist = ndimage.distance_transform_edt(op)
    gy, gx = np.gradient(ndimage.gaussian_filter(dist, 1.6))
    n = np.sqrt(gx ** 2 + gy ** 2) + 1e-6
    # inward normal points away from the edge; the lit side is where the edge faces up-left
    facing = (gx * 0.6 + gy * 0.8) / n
    edge = np.clip(1.0 - (dist - 1.0) / 6.0, 0.0, 1.0)
    shade = 1.0 + 0.16 * facing * edge
    # internal relief from colour bands (folds, armour plates): gradient of the luminance
    Lb = ndimage.gaussian_filter(luma(rgb), 0.8)
    ly, lx = np.gradient(Lb)
    shade += np.clip(-(lx * 0.6 + ly * 0.8) / 90.0, -0.08, 0.08)
    # light from above: each column of the body is a little brighter at its top than at its bottom
    rows = np.arange(H, dtype=np.float32)[:, None].repeat(W, 1)
    big = 1e6
    top = np.minimum.accumulate(np.where(op, rows, big), axis=0)
    bot = np.flip(np.maximum.accumulate(np.flip(np.where(op, rows, -big), 0), axis=0), 0)
    span = np.clip(bot - top, 1.0, None)
    tcol = np.clip((rows - top) / span, 0.0, 1.0)
    shade += (0.07 - 0.15 * tcol) * (span > 6)
    # fine texture, dithered so it stays pixel art
    shade += bayer(H, W) * 0.06 * np.clip((dist - 2.0) / 3.0, 0.0, 1.0)
    # rim light: first body pixels below/right of transparency on the upper-left side
    up = np.roll(trans, 1, 0); up[0] = True
    left = np.roll(trans, 1, 1); left[:, 0] = True
    rim = body & (up | left) & (facing > 0.1)
    shade[rim] += 0.14
    # keep glowing parts (eyes, gems, flames) as they are
    bright = luma(a[..., :3].astype(np.float32)) > 200
    shade[bright] = np.maximum(shade[bright], 1.0)
    q = np.round(shade * 16.0) / 16.0  # quantised steps
    rgb[body] = np.clip(rgb[body] * q[body][:, None], 0, 255)
    rgb[outline] = np.minimum(rgb[outline], 26)
    out = np.dstack([rgb.astype(np.uint8), a[..., 3]])
    return Image.fromarray(out, "RGBA")


def tile_detail(img, name):
    """Tileable surfaces: 2x, relief from the colour edges (light from the upper left), fine noise, frost sparkle."""
    a = scale2x(np.array(img.convert("RGBA")), wrap=True)
    H, W = a.shape[:2]
    rng = np.random.default_rng(abs(hash(name)) % (2 ** 31))
    rgb = a[..., :3].astype(np.float32)
    L = luma(rgb)
    Lb = ndimage.gaussian_filter(L, 1.0, mode="wrap")
    ly, lx = np.gradient(np.pad(Lb, 1, mode="wrap"))
    ly, lx = ly[1:-1, 1:-1], lx[1:-1, 1:-1]
    # bevel: bright where the surface turns towards the light, dark where it turns away
    relief = np.clip(-(lx * 0.6 + ly * 0.8) / 28.0, -0.26, 0.26)
    # cavities (mortar, cracks, plank gaps) a little deeper, raised faces a little fuller
    cav = (L - ndimage.gaussian_filter(L, 2.5, mode="wrap")) / 255.0
    relief += np.clip(cav * 0.9, -0.12, 0.06)
    # fine grain at two scales (tileable)
    n1 = ndimage.gaussian_filter(rng.standard_normal((H, W)), 0.7, mode="wrap")
    n2 = ndimage.gaussian_filter(rng.standard_normal((H, W)), 3.0, mode="wrap")
    n1 /= np.abs(n1).max() + 1e-6
    n2 /= np.abs(n2).max() + 1e-6
    grain = 0.06 * n1 + 0.07 * n2
    shade = 1.0 + relief + grain + bayer(H, W) * 0.035
    shade = np.round(shade * 24.0) / 24.0
    rgb = np.clip(rgb * shade[..., None], 0, 255)
    low = name.lower()
    if any(k in low for k in ("snow", "ice", "frost", "cap", "roof")):
        # frost sparkle: a few bright blue-white pixels
        sp = rng.random((H, W)) < (0.006 if "ice" in low else 0.004)
        rgb[sp] = np.maximum(rgb[sp], np.array([225, 240, 255]))
    if any(k in low for k in ("stone", "brick", "catacomb", "obsidian", "cobble")):
        # tiny chips and pits
        pits = rng.random((H, W)) < 0.012
        rgb[pits] *= 0.72
    out = np.dstack([rgb.astype(np.uint8), a[..., 3]])
    return Image.fromarray(out, "RGBA")


def run(folders):
    for folder in folders:
        src = os.path.join(BASE, folder)
        dst = os.path.join(OUT, folder)
        os.makedirs(dst, exist_ok=True)
        names = sorted(f for f in os.listdir(src) if f.endswith(".png"))
        for f in names:
            img = Image.open(os.path.join(src, f))
            stem = f[:-4]
            if folder == "Env" and not stem.startswith(("T_Door", "T_Trim")):
                res = tile_detail(img, stem)
            elif folder == "Env":
                res = tile_detail(img, stem)
            else:
                res = sprite_detail(img)
            res.save(os.path.join(dst, f))
        print(folder, len(names), "->", dst)


if __name__ == "__main__":
    run(sys.argv[1:] or ["Env", "Decor", "Enemies"])
