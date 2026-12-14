"""Cold Inferno - placement geometry (pure Python: used inside Unreal by cold_inferno_v10.py and outside by
Tools/ci_place_check.py).

Solids are dicts {label, mesh, loc, rot (roll, pitch, yaw), scale, bmin, bmax, door?}; points are dicts
{kind: pickup | spawn | start | decor, label, loc, radius?}.
"""
import math

FLOOR_MAX = {"pickup": 120.0, "spawn": 260.0, "start": 260.0}


def axes(rot):
    """Unreal FRotator (roll, pitch, yaw in degrees) -> world X, Y, Z axes of the actor."""
    r, p, y = (math.radians(a) for a in rot)
    sr, cr, sp, cp, sy, cy = math.sin(r), math.cos(r), math.sin(p), math.cos(p), math.sin(y), math.cos(y)
    x = (cp * cy, cp * sy, sp)
    yv = (sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp)
    z = (-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp)
    return x, yv, z


def boxes_for(s):
    """Solid local boxes (min, max) in mesh units. A catwalk is its deck and two rails, not its bounding box."""
    if s["mesh"] == "SM_CI_Catwalk":
        return [((-200, -150, -12), (200, 150, 0)), ((-200, -150, 0), (200, -140, 110)), ((-200, 140, 0), (200, 150, 110))]
    return [(tuple(s["bmin"]), tuple(s["bmax"]))]


class Solid:
    def __init__(self, s):
        self.label = s["label"]
        self.door = s.get("door", False)
        self.loc = s["loc"]
        self.ax = axes(s["rot"])
        sc = s["scale"]
        self.boxes = []
        for lo, hi in boxes_for(s):
            a = [min(lo[i] * sc[i], hi[i] * sc[i]) for i in range(3)]
            b = [max(lo[i] * sc[i], hi[i] * sc[i]) for i in range(3)]
            self.boxes.append((a, b))
        self.reach = max(math.sqrt(sum(max(abs(a[i]), abs(b[i])) ** 2 for i in range(3))) for a, b in self.boxes)

    def local(self, p):
        d = [p[i] - self.loc[i] for i in range(3)]
        return [sum(d[j] * self.ax[k][j] for j in range(3)) for k in range(3)]

    def dist(self, p):
        q = self.local(p)
        return min(math.sqrt(sum(max(a[i] - q[i], 0, q[i] - b[i]) ** 2 for i in range(3))) for a, b in self.boxes)

    def ray_down(self, p, maxd):
        """Distance along world -Z to the first box hit (0 if p is inside), or None."""
        q = self.local(p)
        dirl = [-self.ax[k][2] for k in range(3)]
        best = None
        for a, b in self.boxes:
            t0, t1 = 0.0, maxd
            ok = True
            for i in range(3):
                if abs(dirl[i]) < 1e-9:
                    if q[i] < a[i] or q[i] > b[i]:
                        ok = False
                        break
                else:
                    ta, tb = (a[i] - q[i]) / dirl[i], (b[i] - q[i]) / dirl[i]
                    t0, t1 = max(t0, min(ta, tb)), min(t1, max(ta, tb))
                    if t0 > t1:
                        ok = False
                        break
            if ok and (best is None or t0 < best):
                best = t0
        return best


class World:
    def __init__(self, solids):
        self.solids = [Solid(s) for s in solids]

    def near(self, p, r):
        return [s for s in self.solids if math.hypot(p[0] - s.loc[0], p[1] - s.loc[1]) < s.reach + r + 1]

    def inside(self, p, r, near=None):
        return sorted({s.label for s in (near if near is not None else self.near(p, r)) if not s.door and s.dist(p) < r - 0.5})

    def floor(self, p, maxd=500.0, near=None):
        best = None
        for s in (near if near is not None else self.near(p, 0)):
            if s.door:
                continue
            t = s.ray_down(p, maxd)
            if t is not None and (best is None or t < best[0]):
                best = (t, s.label)
        return best


def probe_of(pt):
    """(probe point, radius, floor limit) for one point."""
    x, y, z = pt["loc"]
    kind = pt["kind"]
    if kind == "pickup":
        return [x, y, z + 10.0], 22.0, FLOOR_MAX["pickup"]
    if kind == "decor":
        r = max(10.0, pt.get("radius", 30.0) * 0.8)
        return [x, y, z + r + 8.0], r, r + 80.0
    return [x, y, z], 38.0, FLOOR_MAX.get(kind, 260.0)


def problems(world, pt):
    p, r, fmax = probe_of(pt)
    near = world.near(p, max(r, 600.0))
    out = []
    ins = world.inside(p, r, near)
    if ins:
        out.append("icinde: " + ", ".join(ins[:3]))
    fl = world.floor(p, 500.0, near)
    if fl is None:
        out.append("altinda zemin yok")
    elif fl[0] > fmax:
        out.append(f"zemin {fl[0]:.0f} cm asagida ({fl[1]})")
    return out


def find_free(world, pt, max_r=900.0):
    """Nearest spot on the same floor level where the point is clear and has a floor: (dx, dy, dz) or None."""
    p, r, fmax = probe_of(pt)
    near = world.near(p, max_r + r + 50)
    base = world.floor(p, 500.0, near)
    # same-level rule only for points that stood on a sensible floor (not inside a solid, not floating)
    base_h = None if base is None or base[0] == 0 or base[0] > fmax else base[0]
    ring = 50.0
    while ring <= max_r:
        n = max(8, int(2 * math.pi * ring / 60))
        for i in range(n):
            a = 2 * math.pi * i / n
            c = [p[0] + math.cos(a) * ring, p[1] + math.sin(a) * ring, p[2]]
            if world.inside(c, r, near):
                continue
            fl = world.floor(c, 500.0, near)
            if fl is None or fl[0] > fmax:
                continue
            if base_h is not None and abs(fl[0] - base_h) > 40:
                continue          # stay on the same level: never drop a gallery spawn to the floor below
            return c[0] - p[0], c[1] - p[1], 0.0
        ring += 50.0
    # last resort for a point buried in a low solid (a platform, a step): lift it on top
    for dz in (100.0, 200.0, 300.0, 400.0):
        c = [p[0], p[1], p[2] + dz]
        if world.inside(c, r, near):
            continue
        fl = world.floor(c, 500.0, near)
        if fl is not None and fl[0] <= fmax:
            return 0.0, 0.0, dz
    return None
