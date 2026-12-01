"""Shared parts for levels 6-7 (SOP 7a, the mythic tier) of the ricochet, railgun, devil glass and
steel bees (art thread C). Silver and jet black at 6; bone (silver_satin) and glowing souls at 7."""
import math

from mathutils import Vector

from .harpoon import _sweep, _bone, _closed, _mound, BONE   # noqa: F401  (re-exported for the guns)
from .trebuchet import _ball

JET = "stone_jet"
SIL = "silver"


def ellipsoid(k, parent, c, rx, ry, rz, mat, subdiv=4, name="ellipsoid"):
    o = _ball(k, parent, c, 1.0, mat, subdiv=subdiv)
    o.name = name
    o.scale = (rx, ry, rz)
    return o


def dome_point(c, rx, ry, rz, x, y, out=0.0):
    """Point and normal on the upper half of an ellipsoid above (x, y) given in units of rx, ry."""
    q = max(0.0, 1 - x * x - y * y)
    p = Vector((c[0] + x * rx, c[1] + y * ry, c[2] + rz * math.sqrt(q)))
    n = Vector((x / rx, y / ry, math.sqrt(q) / rz)).normalized()
    return p + n * out, n


def plate_on(k, parent, p, n, r, h, mat, segs=6, spin=0.0, sx=1.0, sy=1.0, name="plate"):
    """A flat polygonal plate (a scute) lying on a surface at p with normal n."""
    e = k.empty(name, p, parent=parent)
    e.rotation_euler = n.to_track_quat("Z", "Y").to_euler()
    o = k.cylinder(name, r, h, (0, 0, -h * 0.5), mat, segs=segs, rot=(0, 0, spin), parent=e, bevel=0.01)
    e.scale = (sx, sy, 1.0)
    return o


def sq_funnel(k, parent, y0, y1, z, a0, a1, t, mat, x=0.0, name="funnel"):
    """A hollow square-section funnel along +Y: inner side a0 at y0 opening to a1 at y1, walls t."""
    def ring(y, a):
        h = a / 2
        return [(x - h, y, z - h), (x + h, y, z - h), (x + h, y, z + h), (x - h, y, z + h)]
    v = ring(y0, a0 + 2 * t) + ring(y1, a1 + 2 * t) + ring(y1, a1) + ring(y0, a0)
    f = []
    for i in range(4):
        j = (i + 1) % 4
        f.append((i, j, 4 + j, 4 + i))             # outside
        f.append((4 + i, 4 + j, 8 + j, 8 + i))     # mouth lip
        f.append((8 + i, 8 + j, 12 + j, 12 + i))   # inside
        f.append((12 + i, 12 + j, j, i))           # back lip
    return _closed(k, name, v, f, mat, parent, bevel=0.012)


def sq_band(k, parent, y, z, a, w, t, mat, x=0.0):
    return sq_funnel(k, parent, y - w / 2, y + w / 2, z, a, a, t, mat, x=x, name="funnel_band")


def thorn_boss(k, parent, p, n, r=0.2, thorns=10, mat=SIL):
    """A silver boss with a ring of thorns round it, on a face with outward normal n."""
    e = k.empty("thorn_boss", p, parent=parent)
    e.rotation_euler = n.to_track_quat("Z", "Y").to_euler()
    b = _ball(k, e, (0, 0, 0), r, mat, subdiv=2)
    b.scale = (1, 1, 0.55)
    k.torus("boss_ring", r * 1.15, r * 0.12, (0, 0, 0.0), mat, parent=e, segs=24, tube_segs=6)
    for i in range(thorns):
        a = 2 * math.pi * i / thorns
        d = Vector((math.cos(a), math.sin(a), 0))
        k.tube("thorn", d * r * 1.2, d * r * 2.2 + Vector((0, 0, r * 0.35)), r * 0.13, mat, radius_end=0.004,
               parent=e, segs=6, bevel=False)
    return e


def scale_ring(k, parent, R, z, mat=SIL, n=22, w=0.28):
    """Turntable rim of overlapping silver scales (L6)."""
    for i in range(n):
        a = 2 * math.pi * i / n
        p = Vector((R * math.cos(a), R * math.sin(a), z))
        o = _ball(k, parent, p, 1.0, mat, subdiv=2)
        o.name = "scale"
        o.scale = (w * 0.55, w * 0.42, 0.06)
        o.rotation_euler = (0.25, 0, a + math.pi / 2)


def vertebra_disc(k, parent, R, z, h, mat=BONE, knuckles=14):
    """Turntable as a great vertebra (L7): a bone disc with knuckles round the rim."""
    k.cylinder("vertebra", R, h, (0, 0, z), mat, segs=48, parent=parent, radius_top=R * 0.96)
    k.torus("vertebra_rim", R * 0.98, h * 0.28, (0, 0, z + h * 0.55), mat, parent=parent, segs=48, tube_segs=8)
    for i in range(knuckles):
        a = 2 * math.pi * i / knuckles
        b = _ball(k, parent, (R * math.cos(a), R * math.sin(a), z + h * 0.5), h * 0.55, mat, subdiv=2)
        b.scale = (1.3, 1.3, 0.9)


def soul_condenser(k, parent, c, h=1.6, r=0.3, to=None, name="condenser"):
    """7a soul condenser: a glass column of swirling souls in a copper coil, bellows at the foot,
    a copper pipe from the top to `to` (the breech)."""
    c = Vector(c)
    k.cylinder(name + "_foot", r * 1.35, 0.14, c, "iron_black", segs=24, parent=parent)
    k.cylinder(name + "_glass", r, h, c + Vector((0, 0, 0.14)), "glass_clear", segs=24, parent=parent, bevel=False)
    k.cylinder(name + "_souls", r * 0.62, h * 0.94, c + Vector((0, 0, 0.17)), "soul_core", segs=16, parent=parent,
               bevel=False)
    pts = []
    turns = 6
    for i in range(turns * 16 + 1):
        a = 2 * math.pi * i / 16
        pts.append(c + Vector((math.cos(a) * r * 1.08, math.sin(a) * r * 1.08, 0.22 + (h - 0.2) * i / (turns * 16))))
    k.hose(name + "_coil", pts, 0.022, "copper", parent=parent)
    k.cylinder(name + "_cap", r * 1.3, 0.12, c + Vector((0, 0, h + 0.14)), "copper", segs=24, parent=parent)
    # bellows at the foot: leather folds between two boards
    b = c + Vector((r * 1.35 + 0.25, 0, 0.0))
    k.box(name + "_board", (0.5, 0.36, 0.04), b + Vector((0, 0, 0.04)), "timber_varnish", parent=parent, bevel=0.005)
    for i in range(4):
        k.box(name + "_fold", (0.46 - 0.03 * (i % 2), 0.32, 0.06), b + Vector((0, 0, 0.1 + i * 0.06)), "leather",
              parent=parent, bevel=0.01)
    k.box(name + "_board", (0.5, 0.36, 0.04), b + Vector((0, 0, 0.36)), "timber_varnish", parent=parent, bevel=0.005)
    k.tube(name + "_nozzle", b + Vector((-0.25, 0, 0.2)), c + Vector((r, 0, 0.2)), 0.03, "copper", parent=parent,
           segs=8)
    if to is not None:
        top = c + Vector((0, 0, h + 0.26))
        to = Vector(to)
        mid = (top + to) / 2 + Vector((0, 0, 0.35))
        k.hose(name + "_pipe", [top, mid, to], 0.045, "copper", parent=parent)
    return c


def bone_limb(k, parent, pts, r0, r1, n=8, name="bone"):
    return _bone(k, parent, pts, r0, r1, mat=BONE, name=name, n=n)


def horn_profile(y0, y1, r0, r1, p=2.6):
    """Old horn loudspeaker flare: a narrow throat that opens fast near the mouth."""
    L = y1 - y0
    return lambda y: r0 + (r1 - r0) * ((y - y0) / L) ** p


def round_horn(k, parent, y0, y1, z, r0, r1, t, mat, p=2.6, x=0.0, rings=16, segs=40, name="horn"):
    """A hollow horn loudspeaker along +Y (throat r0 at y0, mouth r1 at y1, wall t), as on old station
    and army-camp tannoys. Returns the radius function so bands and the rolled lip can follow it."""
    R = horn_profile(y0, y1, r0, r1, p)
    prof = [(y0 + (y1 - y0) * i / rings, R(y0 + (y1 - y0) * i / rings) + t) for i in range(rings + 1)]
    prof += [(y1 - (y1 - y0) * i / rings, R(y1 - (y1 - y0) * i / rings)) for i in range(rings + 1)]
    v, f = [], []
    for (y, r) in prof:
        for i in range(segs):
            a = 2 * math.pi * i / segs
            v.append((x + r * math.cos(a), y, z + r * math.sin(a)))
    n = len(prof)
    for kk in range(n):
        kn = (kk + 1) % n
        for i in range(segs):
            j = (i + 1) % segs
            f.append((kk * segs + i, kk * segs + j, kn * segs + j, kn * segs + i))
    _closed(k, name, v, f, mat, parent, bevel=0.0)
    return R


def horn_band(k, parent, R, y, z, w, t, mat, x=0.0, name="horn_band"):
    """A clamp band round the horn at y (follows its flare)."""
    r = R(y)
    o = k.torus(name, r + t, w, (x, y, z), mat, rot=(math.pi / 2, 0, 0), parent=parent, segs=40, tube_segs=6)
    return o


def remap(k, root, table):
    """Swap materials on root and everything under it: {old name: new name} (VII costly pass)."""
    objs = [root] + list(root.children_recursive)
    for o in objs:
        if o.type not in ("MESH", "CURVE"):
            continue
        for sl in o.material_slots:
            m = sl.material
            if m is None:
                continue
            base = m.name.split("__")[0]
            if base in table:
                sl.material = k.material(table[base])
