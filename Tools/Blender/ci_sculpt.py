"""Cold Inferno - sculpting with distance fields (runs inside Blender, numpy only).

A Sculpt is a list of soft-blended shapes, cuts and paint strokes. It is evaluated on a grid and turned into one smooth
mesh with vertex colours, so faces, muscles, hands and cloth look modelled instead of stacked from balls and boxes.

    s = Sculpt((0.4, 0.5, 0.3))              # base colour (sRGB hex or linear tuple)
    s.ball((0, 0, 0.1), (0.1, 0.12, 0.13))   # ellipsoid
    s.limb([(0, 0, 0), (0, 0, -0.3)], [0.06, 0.04])
    s.cut_ball((0.04, -0.1, 0.12), 0.03, col="#100808")
    s.paint((0, -0.12, 0.0), 0.05, "#802020")
    ob = s.build("Head", material, parent=joint)
"""
import math

import bpy
import numpy as np
from mathutils import Euler

import ci_lib as L

F = np.float32


def rgb(c):
    return np.array(L.hex_rgb(c) if isinstance(c, str) else c, F)


def _rot(deg):
    return np.array(Euler([math.radians(a) for a in deg]).to_matrix(), F)


class Sculpt:
    def __init__(self, col="#808080", k=0.02):
        self.col, self.k, self.ops = rgb(col), k, []
        self.lo, self.hi = np.full(3, 1e9), np.full(3, -1e9)

    # -------------------------------------------------------------- shapes
    def _push(self, kind, fn, col, k, box):
        self.ops.append((kind, fn, self.col if col is None else rgb(col), self.k if k is None else k, col is not None, box))
        if kind == "add":
            self.lo, self.hi = np.minimum(self.lo, box[0]), np.maximum(self.hi, box[1])
        return self

    @staticmethod
    def _ball(c, r, rot):
        c, r = np.array(c, F), np.array((r, r, r) if np.isscalar(r) else r, F)
        m = _rot(rot) if rot else None

        def fn(P):
            q = P - c
            if m is not None:
                q = q @ m
            a = np.linalg.norm(q / r, axis=1)
            return a * (a - 1.0) / np.maximum(np.linalg.norm(q / (r * r), axis=1), 1e-6)
        e = float(r.max())
        return fn, (c - e, c + e)

    @staticmethod
    def _limb(pts, rad):
        pts = np.array(pts, F)
        rad = np.array(rad if hasattr(rad, "__len__") else [rad] * len(pts), F)

        def fn(P):
            d = None
            for a, b, ra, rb in zip(pts, pts[1:], rad, rad[1:]):
                ab = b - a
                t = np.clip(((P - a) @ ab) / max(float(ab @ ab), 1e-9), 0, 1)
                e = np.linalg.norm(P - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)
                d = e if d is None else np.minimum(d, e)
            return d
        m = float(rad.max())
        return fn, (pts.min(0) - m, pts.max(0) + m)

    @staticmethod
    def _slab(c, size, rot, r):
        c, h = np.array(c, F), np.array(size, F) / 2 - r
        m = _rot(rot) if rot else None

        def fn(P):
            q = P - c
            if m is not None:
                q = q @ m
            q = np.abs(q) - h
            return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
        e = float(np.linalg.norm(np.array(size) / 2))
        return fn, (c - e, c + e)

    @staticmethod
    def _rod(a, b, r0, r1, edge, bore):
        """Flat-ended cylinder / cone from a to b with rounded rims; bore > 0 makes it a tube."""
        a, b = np.array(a, F), np.array(b, F)
        ln = float(np.linalg.norm(b - a))
        u = (b - a) / ln

        def fn(P):
            q = P - a
            t = q @ u
            rad = np.linalg.norm(q - t[:, None] * u, axis=1)
            x = rad - (r0 + (r1 - r0) * np.clip(t / ln, 0, 1))
            if bore:
                x = np.maximum(x, bore - rad)
            x, y = x + edge, np.abs(t - ln / 2) - ln / 2 + edge
            return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - edge
        m = max(r0, r1)
        return fn, (np.minimum(a, b) - m, np.maximum(a, b) + m)

    def rod(self, a, b, r, col=None, k=None, r1=None, edge=0.001, bore=0.0):
        return self._push("add", *self._pack(self._rod(a, b, r, r if r1 is None else r1, edge, bore), col, k))

    def cut_rod(self, a, b, r, col=None, k=None, r1=None, edge=0.0005):
        return self._push("cut", *self._pack(self._rod(a, b, r, r if r1 is None else r1, edge, 0.0), col, k))

    def ball(self, c, r, col=None, k=None, rot=None):
        return self._push("add", *self._pack(self._ball(c, r, rot), col, k))

    def limb(self, pts, rad, col=None, k=None):
        return self._push("add", *self._pack(self._limb(pts, rad), col, k))

    def slab(self, c, size, col=None, k=None, rot=None, r=0.01):
        return self._push("add", *self._pack(self._slab(c, size, rot, r), col, k))

    def cut_ball(self, c, r, col=None, k=None, rot=None):
        return self._push("cut", *self._pack(self._ball(c, r, rot), col, k))

    def cut_limb(self, pts, rad, col=None, k=None):
        return self._push("cut", *self._pack(self._limb(pts, rad), col, k))

    def cut_slab(self, c, size, col=None, k=None, rot=None, r=0.003):
        return self._push("cut", *self._pack(self._slab(c, size, rot, r), col, k))

    def paint(self, c, r, col, soft=0.02, rot=None):
        return self._push("paint", *self._pack(self._ball(c, r, rot), col, soft))

    def paint_line(self, pts, rad, col, soft=0.008):
        return self._push("paint", *self._pack(self._limb(pts, rad), col, soft))

    @staticmethod
    def _pack(shape, col, k):
        return shape[0], col, k, shape[1]

    def both(self, fn):
        """Mirror helper: fn(s) is called for s = -1 and 1."""
        for s in (-1, 1):
            fn(s)
        return self

    # -------------------------------------------------------------- evaluation
    def field(self, P, colour=False, margin=0.0):
        d = np.full(len(P), 1e3, F)
        c = np.repeat(self.col[None], len(P), 0) if colour else None
        lo, hi = P.min(0), P.max(0)
        every = (d, c)
        for kind, fn, col, k, has, box in self.ops:
            if kind == "paint" and not colour:
                continue
            k = max(k, 1e-4)
            m = k + margin                      # an operation only matters around its own bounding box
            if (box[0] - m > hi).any() or (box[1] + m < lo).any():
                continue
            sel = None
            if colour:
                sel = np.flatnonzero(((P >= box[0] - m) & (P <= box[1] + m)).all(1))
                if not len(sel):
                    continue
                d, c = every[0][sel], every[1][sel]
                e = fn(P[sel])
            else:
                e = fn(P)
            if kind == "add":
                h = np.clip(0.5 + 0.5 * (d - e) / k, 0, 1)
                d = d + (e - d) * h - k * h * (1 - h)
            elif kind == "cut":
                h = np.clip(0.5 - 0.5 * (d + e) / k, 0, 1)
                d = d + (-e - d) * h + k * h * (1 - h)
            else:
                h = np.clip(0.5 - 0.5 * e / k, 0, 1)
            if sel is not None:
                if has or kind == "add":
                    c = c + (col - c) * h[:, None]
                every[0][sel], every[1][sel] = d, c
        return every if colour else d

    def build(self, name, material, parent=None, voxel=0.008, noise=0.0, noise_scale=20.0, col=None):
        lo, hi = self.lo - 3 * voxel, self.hi + 3 * voxel
        n = np.ceil((hi - lo) / voxel).astype(int) + 1
        ax = [(lo[i] + np.arange(n[i]) * voxel).astype(F) for i in range(3)]
        D = np.empty(n, F)
        B = 24                                  # evaluate block by block: most operations touch only a few blocks
        for i in range(0, n[0], B):
            for j in range(0, n[1], B):
                for l in range(0, n[2], B):
                    g = np.stack(np.meshgrid(ax[0][i:i + B], ax[1][j:j + B], ax[2][l:l + B], indexing="ij"), -1)
                    D[i:i + B, j:j + B, l:l + B] = self.field(g.reshape(-1, 3), margin=4 * voxel).reshape(g.shape[:3])
        if noise:
            q = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3) * noise_scale
            D += noise * (np.sin(q[:, 0] + 1.7 * np.sin(q[:, 1])) * np.sin(q[:, 1] * 1.3 + np.sin(q[:, 2])) * np.sin(q[:, 2] * 0.9 + 2.1 * np.sin(q[:, 0]))).astype(F).reshape(D.shape)
        V, Q = surface_nets(D, lo.astype(F), voxel)
        me = bpy.data.meshes.new(name)
        me.from_pydata(V.tolist(), [], Q.tolist())
        me.polygons.foreach_set("use_smooth", np.ones(len(Q), bool))
        C = self.field(V.astype(F), True, 4 * voxel)[1]
        at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        at.data.foreach_set("color", np.concatenate([C, np.ones((len(C), 1), F)], 1).ravel())
        me.update()
        ob = bpy.data.objects.new(name, me)
        me.materials.append(material)
        L.link(ob, col)
        if parent:
            ob.parent = parent
        return ob


def surface_nets(D, origin, h):
    """Smooth quads around the zero level of the grid D (negative inside)."""
    S = D < 0
    n = D.shape
    c = [slice(0, -1), slice(1, None)]
    corner = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    cnt = sum(S[c[i], c[j], c[k]].astype(np.int8) for i, j, k in corner)
    cells = np.argwhere((cnt > 0) & (cnt < 8))
    idx = np.full((n[0] - 1, n[1] - 1, n[2] - 1), -1, np.int64)
    idx[tuple(cells.T)] = np.arange(len(cells))
    acc, w = np.zeros((len(cells), 3)), np.zeros(len(cells))
    for a in corner:
        for axis in range(3):
            if a[axis]:
                continue
            b = list(a)
            b[axis] = 1
            pa, pb = cells + np.array(a), cells + np.array(b)
            da, db = D[tuple(pa.T)], D[tuple(pb.T)]
            hit = (da < 0) != (db < 0)
            t = np.where(hit, da / np.where(da == db, 1, da - db), 0)
            acc += np.where(hit[:, None], np.array(a) + t[:, None] * (np.array(b) - np.array(a)), 0)
            w += hit
    V = origin + (cells + acc / np.maximum(w, 1)[:, None]) * h
    quads = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        lo = [slice(None)] * 3
        hi = [slice(None)] * 3
        lo[axis], hi[axis] = slice(0, -1), slice(1, None)
        A, B = S[tuple(lo)], S[tuple(hi)]
        E = np.argwhere(A != B)
        E = E[(E[:, u] > 0) & (E[:, v] > 0) & (E[:, u] < n[u] - 1) & (E[:, v] < n[v] - 1)]
        flip = A[tuple(E.T)]
        du, dv = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[v]
        q = np.stack([idx[tuple((E - x).T)] for x in (du + dv, dv, 0 * du, du)], 1)
        q = np.where(flip[:, None], q, q[:, ::-1])
        quads.append(q)
    Q = np.concatenate(quads)
    return V, Q[(Q >= 0).all(1)]


# ------------------------------------------------------------------ materials
def painted(name, rough=0.6, metal=0.0, grain=0.25, scale=30.0, bump=0.3, edge=0.35, attr=True, color=(0.5, 0.5, 0.5), sheen=0.0, size=1.0):
    """Hand-painted look: vertex colour (or a flat colour) x mottling, light on raised edges, dark in the creases, fine bump.
    size scales the crease and bump distances (small props: 0.2)."""
    key = "P_" + name
    old = bpy.data.materials.get(key)
    if old:
        return old
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    N, K = nt.nodes, nt.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    if attr:
        src = N.new("ShaderNodeVertexColor")
        src.layer_name = "Col"
    else:
        src = N.new("ShaderNodeRGB")
        src.outputs[0].default_value = (*color, 1)
    tc = N.new("ShaderNodeTexCoord")
    noise = N.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 8
    K.new(tc.outputs["Object"], noise.inputs["Vector"])
    mot = N.new("ShaderNodeMapRange")
    for k, v in (("From Min", 0.3), ("From Max", 0.7), ("To Min", 1 - grain), ("To Max", 1 + grain * 0.6)):
        mot.inputs[k].default_value = v
    K.new(noise.outputs["Fac"], mot.inputs["Value"])
    geo = N.new("ShaderNodeNewGeometry")
    pt = N.new("ShaderNodeMapRange")          # creases dark, ridges light
    for k, v in (("From Min", 0.42), ("From Max", 0.58), ("To Min", 1 - edge * 1.4), ("To Max", 1 + edge * 1.6)):
        pt.inputs[k].default_value = v
    K.new(geo.outputs["Pointiness"], pt.inputs["Value"])
    ao = N.new("ShaderNodeAmbientOcclusion")
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.12 * size
    aor = N.new("ShaderNodeMapRange")
    for k, v in (("From Min", 0.2), ("From Max", 0.9), ("To Min", 0.35), ("To Max", 1.0)):
        aor.inputs[k].default_value = v
    K.new(ao.outputs["AO"], aor.inputs["Value"])
    val = mot.outputs["Result"]
    for other in (pt.outputs["Result"], aor.outputs["Result"]):
        x = N.new("ShaderNodeMath")
        x.operation = "MULTIPLY"
        K.new(val, x.inputs[0])
        K.new(other, x.inputs[1])
        val = x.outputs[0]
    sc = N.new("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    K.new(src.outputs[0], sc.inputs[0])
    K.new(val, sc.inputs["Scale"])
    K.new(sc.outputs[0], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.01 * size
    K.new(noise.outputs["Fac"], bp.inputs["Height"])
    K.new(bp.outputs[0], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
    return m


# ------------------------------------------------------------------ cloth
def cloth(name, profile, material, parent=None, loc=(0, 0, 0), folds=11, depth=0.12, seed=0, color="#404060", hem=None, tatter=0.0,
          front=None, arc=360.0, thick=0.0, col=None, cols=160, rows=40, hem_w=0.05, squash=1.0, dark=0.45):
    """A hanging garment: a revolved profile [(radius, z) top..bottom] whose folds deepen toward the bottom.

    hem: colour of the bottom border, front: colour of a centre panel, tatter: ragged bottom edge length, arc < 360: open garment
    (a cape: centred on the back). Folds are painted too: valleys darker, ridges lighter."""
    rng = np.random.default_rng(seed)
    prof = np.array(profile, float)
    zt, zb = prof[0, 1], prof[-1, 1]
    s = np.linspace(0, 1, rows)
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
    pr = np.interp(s * cum[-1], cum, prof[:, 0])
    pz = np.interp(s * cum[-1], cum, prof[:, 1])
    closed = arc >= 360
    A = np.radians(np.linspace(0, 360, cols, endpoint=False) if closed else np.linspace(90 - arc / 2, 90 + arc / 2, cols))
    ph = rng.uniform(0, 6.28, 4)
    wob = 0.5 * np.sin(2 * A + ph[0]) + 0.35 * np.sin(3 * A + ph[1])
    base = rgb(color)
    V, C = [], []
    rag = (0.5 + 0.5 * np.sin(A * folds * 1.7 + ph[2])) * 0.6 + rng.uniform(0, 1, cols) * 0.4
    for i in range(rows):
        t = s[i]
        amp = depth * (0.12 + 0.88 * t ** 1.3)
        f = np.cos(A * folds + wob * 1.6 + 0.9 * t * np.sin(A * 2 + ph[3]))
        f2 = np.cos(A * folds * 2.3 + ph[2])
        fold = 0.8 * np.sign(f) * np.abs(f) ** 0.8 + 0.2 * f2
        r = pr[i] * (1 + amp * fold)
        z = pz[i] + tatter * rag * max(0, (t - 0.72) / 0.28)
        V.append(np.stack([np.cos(A) * r, np.sin(A) * r * squash, np.broadcast_to(z, A.shape)], 1))
        c = base[None] * (1 - dark * np.clip(-fold, 0, 1) * (0.35 + 0.65 * t) + 0.35 * np.clip(fold, 0, 1) * (0.3 + 0.7 * t))[:, None]
        if front is not None:
            w = np.abs(np.degrees(np.angle(np.exp(1j * (A + math.pi / 2)))))
            half = 0.075 / max(pr[i], 0.05) * 57.3 * 1.25
            c = np.where((w < half)[:, None], rgb(front) * (0.75 + 0.25 * fold)[:, None], c)
        if hem is not None and (pz[i] - zb) < hem_w * (zt - zb):
            c = np.broadcast_to(rgb(hem) * (0.8 + 0.3 * fold)[:, None], c.shape)
        C.append(c)
    V, C = np.concatenate(V), np.concatenate(C)
    Q = []
    m = cols if closed else cols - 1
    for i in range(rows - 1):
        a = np.arange(m)
        b = (a + 1) % cols
        Q.append(np.stack([i * cols + a, i * cols + b, (i + 1) * cols + b, (i + 1) * cols + a], 1))
    Q = np.concatenate(Q)
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], Q[:, ::-1].tolist())
    me.polygons.foreach_set("use_smooth", np.ones(len(Q), bool))
    at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.concatenate([np.clip(C, 0, 1), np.ones((len(C), 1))], 1).astype(F).ravel())
    ob = bpy.data.objects.new(name, me)
    me.materials.append(material)
    ob.location = loc
    L.link(ob, col)
    if thick:
        md = ob.modifiers.new("Thick", "SOLIDIFY")
        md.thickness = thick
    if parent:
        ob.parent = parent
    return ob
