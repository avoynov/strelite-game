"""Standard-bearer of the Iron Concord (bg: „Знаменосец“, game id `banner`): a reserve
enemy that marches with the column and lifts the men round him. One man, infantry size,
under a big battle flag. Built one to one to the user's Gemini reference
(art-briefs/reserve-gemini/banner.jpg).

The man is the infantry's (MakeHuman body on the Rigify meta-rig, SOP 5a; slate tunic,
oxblood scarf, belt kit), with:
- a plain steel helmet (no crest) with the goggles, steel bowl as the sappers wear,
- the sappers' steel breastplate with brass rims,
- a brass steam pack on his back: upright riveted boiler with domed ends, a pressure
  gauge, a stack with a cap on the right shoulder, a crank on the side, a pipe looping
  down to the hip,
- the standard in both hands across his body (right hand at the shoulder, left at the
  belt), the pole leaning out over his right shoulder.

The standard (3.4 m to the tip): dark wooden pole with oxblood bindings and a brass shoe,
a brass finial of a cog wheel under a spearhead, a crossbar with spear-tipped ends, and a
crimson flag (1.35 x 0.9 m) with a black border, the emblem (black cog, crimson disc with
a gold ring, brass spear on the diagonal), a tattered fly edge and bullet holes.

What makes him unmistakable at game zoom: a lone man under a large red flag.

Movement: the infantry's running cycle (12 frames, distance driven); the flag waves in
step (two waves per cycle).
"""
import math
import random

from mathutils import Matrix, Vector

from .. import materials_photoreal as mp
from .. import mhuman as mh
from ..geo import Kit
from . import faction as fx
from . import infantry as inf
from . import sapper

SPRITE_FRAME_M = 7.5
LENGTH_M = 1.6
RADIUS_M = 0.9
MOVE_FRAMES = inf.MOVE_FRAMES
MOVE_KIND = inf.MOVE_KIND
MOVE_CYCLE_M = inf.MOVE_CYCLE_M
FLAG_W, FLAG_H = 1.35, 0.9
POLE_TOP_Z = 3.25            # top of the pole (person space, before posing)
FLAG_RED = "tunic_red"
_MAN = []
_FLAG = []                   # (obj, [(base co)]) of every mesh that waves with the cloth


def build(style, level=1):
    k = Kit(style)
    root = k.empty("banner")
    mp.set_reference(root)
    _MAN.clear()
    _FLAG.clear()
    saved = inf._pack
    inf._pack = _steam_pack
    try:
        man = k.empty("bearer_root", (0, 0, 0), parent=root)
        p, grips = _bearer(k, man)
    finally:
        inf._pack = saved
    steel = k.material("steel_worn")
    for o in root.children_recursive:
        if o.name.startswith(("helmet_bowl", "helmet_brim")) and o.type == "MESH":
            o.data.materials.clear()
            o.data.materials.append(steel)
    _MAN.append((mh.Runner(p, cycle_m=MOVE_CYCLE_M), 0.0, grips))
    set_move_frame(0)
    return root, root


def set_move_frame(f, scene=None):
    mh.pose_group([r for r, _, _ in _MAN], [(f / MOVE_FRAMES + ph) % 1.0 for _, ph, _ in _MAN],
                  [g for _, _, g in _MAN])
    ph = 2 * math.pi * 2 * f / MOVE_FRAMES
    for obj, base in _FLAG:
        for v, co in zip(obj.data.vertices, base):
            v.co = co + Vector((0, _wave(co.x, co.z, ph), 0))
        obj.data.update()


def _wave(x, z, ph):
    """Cloth displacement off the flag plane: nothing at the pole, growing to the fly."""
    t = max(0.0, x) / FLAG_W
    return 0.11 * t ** 1.2 * math.sin(2 * math.pi * x / 0.95 - ph + 0.6 * z) + 0.03 * t * math.sin(3.1 * z - ph)


# ---------------------------------------------------------------------------
def _bearer(k, man):
    shape = dict(ancestry={"caucasian": 0.85, "asian": 0.15}, muscle=0.55, weight=0.5, height=0.5)
    p = mh.Person(k, man, "bearer", 1.78, shape, "skin")
    mh.field_uniform(p)
    mh.moustache(p)
    s = p.s
    J = p.J
    bvh = p.surface()
    tunic = p.surface(["tunic"])

    def front(x, z):
        return p.hit(tunic, (x, 1.0, z), (0, -1, 0))

    def back(x, z):
        return p.hit(tunic, (x, -1.0, z), (0, 1, 0))

    # where the hands hold the pole: right at the shoulder, left at the belt buckle
    shr = J("r-shoulder")
    waist = J("spine-3").z
    fc, _ = front(0.1 * s, shr.z - 0.1 * s)
    fb, _ = front(0.0, waist + 0.04 * s)
    pr = Vector((0.08 * s, fc.y + 0.06, shr.z - 0.04 * s))
    u = Vector((0.22, -0.55, 1.0)).normalized()     # leans out over the right shoulder and back (ref)
    zl = waist + 0.06 * s
    pl = pr - u * ((pr.z - zl) / u.z)
    bot = pl - u * ((pl.z - 0.42) / u.z)
    top = pl + u * ((POLE_TOP_Z - pl.z) / u.z)
    std = k.empty("standard", bot, parent=p.g)
    side = Vector((-1, -0.25, 0))                  # the flag flies out to his left and a little back
    side = (side - u * side.dot(u)).normalized()
    n = u.cross(side)
    std.rotation_euler = Matrix((side, n, u)).transposed().to_euler()
    _standard(k, std, (top - bot).length)
    p.attach(std, "DEF-spine.003")
    # grips: fingers round the pole (across it), thumbs up the pole
    grips = {
        "R": (p.to_arm(pr), p.to_arm(Vector((-1, 0.35, 0)).normalized()), p.to_arm(u)),
        "L": (p.to_arm(pl), p.to_arm(Vector((1, 0.35, 0)).normalized()), p.to_arm(u)),
    }
    inf._helmet(k, p, crest=False)
    inf._gear(k, p, "rifle", front, back, bvh)
    sapper._cuirass(k, p)
    return p, grips


def _standard(k, g, L):
    """Pole along local +Z from the shoe (origin) to L; the flag plane is local XZ, flying
    to +X."""
    k.cylinder("pole", 0.022, L - 0.05, (0, 0, 0.05), "timber_tarred", segs=12, radius_top=0.019, parent=g,
               bevel=False)
    k.cylinder("pole_shoe", 0.024, 0.07, (0, 0, 0.0), "brass", segs=12, radius_top=0.022, parent=g, bevel=0.003)
    for z in (L * 0.5, L * 0.62, L - FLAG_H - 0.05):
        k.cylinder("pole_binding", 0.025, 0.06, (0, 0, z), "cloth_oxblood", segs=12, parent=g, bevel=0.003)
    zc = L - 0.22                                   # crossbar
    k.cylinder("crossbar", 0.016, FLAG_W + 0.25, (-0.12, 0, zc), "timber_tarred", segs=10, rot=(0, math.pi / 2, 0),
               parent=g, bevel=False)
    for x, d in ((FLAG_W + 0.13, 1), (-0.12, -1)):
        k.cylinder("bar_tip", 0.018, 0.1, (x, 0, zc), "brass", segs=10, radius_top=0.001,
                   rot=(0, d * math.pi / 2, 0), parent=g, bevel=False)
    for x in (0.0, FLAG_W * 0.45):
        k.box("bar_strap", (0.04, 0.05, 0.09), (x + 0.04, 0, zc - 0.02), "cloth_oxblood", parent=g, bevel=0.004)
    # finial: brass collar, cog wheel standing in the flag plane, spearhead
    k.cylinder("finial_collar", 0.03, 0.08, (0, 0, L - 0.04), "brass", segs=12, parent=g, bevel=0.003)
    zw = L + 0.12
    k.cylinder("finial_cog", 0.07, 0.022, (0, -0.011, zw), "brass", segs=24, rot=(-math.pi / 2, 0, 0), parent=g,
               bevel=0.002)
    for i in range(10):
        a = 2 * math.pi * i / 10
        k.box("finial_tooth", (0.026, 0.022, 0.026), (0.08 * math.cos(a), 0, zw + 0.08 * math.sin(a)), "brass",
              rot=(0, -a, 0), parent=g, bevel=False)
    k.cylinder("finial_hub", 0.028, 0.03, (0, -0.015, zw), "brass", segs=12, rot=(-math.pi / 2, 0, 0), parent=g,
               bevel=0.002)
    k.cylinder("finial_neck", 0.014, 0.12, (0, 0, L + 0.02), "brass", segs=10, parent=g, bevel=False)
    head = [(0.0, 0.0), (-0.045, 0.1), (0.0, 0.3), (0.045, 0.1)]
    k.prism("spearhead", [(x, z + L + 0.19) for x, z in head], 0.02, "brass", parent=g, bevel=0.002)
    k.prism("spearhead_x", [(x, z + L + 0.19) for x, z in head], 0.02, "brass", parent=g, bevel=0.002) \
        .rotation_euler = (0, 0, math.pi / 2)
    _flag(k, g, zc - 0.02)


def _flag(k, g, z0):
    fr = k.empty("flag_frame", (0.03, 0, z0), parent=g)
    rnd = random.Random(7)
    nx, nz = 30, 20
    holes = {(22, 5), (7, 15), (26, 14), (4, 6)}
    verts, faces = [], []
    for i in range(nx + 1):
        for j in range(nz + 1):
            x = FLAG_W * i / nx
            z = -FLAG_H * j / nz
            if i == nx:                                    # tattered fly edge
                x -= rnd.uniform(0.0, 0.09)
            if j == nz and i > nx * 0.55:
                z += rnd.uniform(0.0, 0.05)
            z -= 0.04 * (x / FLAG_W) ** 2                  # the fly droops a little
            verts.append(Vector((x, 0.0, z)))
    for i in range(nx):
        for j in range(nz):
            if (i, j) in holes:
                continue
            a = i * (nz + 1) + j
            faces.append((a, a + nz + 1, a + nz + 2, a + 1))
    _cloth(k, fr, "flag", verts, faces, FLAG_RED, 0.006)

    def strip(name, pts, w, y, mat):
        vs, fs = [], []
        for q, (x, z) in enumerate(pts):
            vs += [Vector((x, y, z + w / 2)), Vector((x, y, z - w / 2))]
            if q:
                fs.append((2 * q - 2, 2 * q - 1, 2 * q + 1, 2 * q))
        _cloth(k, fr, name, vs, fs, mat, 0.003)

    def vstrip(name, x, z0, z1, w, y, mat, n=8):
        vs, fs = [], []
        for q in range(n + 1):
            z = z0 + (z1 - z0) * q / n
            vs += [Vector((x - w / 2, y, z)), Vector((x + w / 2, y, z))]
            if q:
                fs.append((2 * q - 2, 2 * q - 1, 2 * q + 1, 2 * q))
        _cloth(k, fr, name, vs, fs, mat, 0.003)

    # black border, both faces
    for y in (-0.012, 0.01):
        strip("flag_border", [(FLAG_W * t / 30, -0.035 - 0.04 * (t / 30) ** 2) for t in range(31)], 0.05, y,
              "breeches_dark")
        strip("flag_border", [(FLAG_W * 0.95 * t / 30, -FLAG_H + 0.035 - 0.04 * (t / 30) ** 2) for t in range(31)],
              0.05, y, "breeches_dark")
        vstrip("flag_border", 0.035, 0.0, -FLAG_H, 0.05, y, "breeches_dark")
        _emblem(k, fr, Vector((FLAG_W * 0.56, y, -FLAG_H * 0.5)), 1 if y > 0 else -1)


def _emblem(k, fr, c, face):
    """Black cog ring, crimson disc with a gold ring, brass spear on the diagonal."""
    y = c.y
    R0, R1, RT = 0.2, 0.25, 0.29
    vs, fs = [], []
    n = 64
    for i in range(n):
        a = 2 * math.pi * i / n
        vs += [Vector((c.x + R0 * math.cos(a), y, c.z + R0 * math.sin(a))),
               Vector((c.x + R1 * math.cos(a), y, c.z + R1 * math.sin(a)))]
    for i in range(n):
        j = (i + 1) % n
        fs.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    for t in range(12):
        a0, a1 = 2 * math.pi * (t - 0.18) / 12, 2 * math.pi * (t + 0.18) / 12
        b = len(vs)
        vs += [Vector((c.x + R1 * 0.98 * math.cos(a0), y, c.z + R1 * 0.98 * math.sin(a0))),
               Vector((c.x + RT * math.cos(a0 + 0.04), y, c.z + RT * math.sin(a0 + 0.04))),
               Vector((c.x + RT * math.cos(a1 - 0.04), y, c.z + RT * math.sin(a1 - 0.04))),
               Vector((c.x + R1 * 0.98 * math.cos(a1), y, c.z + R1 * 0.98 * math.sin(a1)))]
        fs.append((b, b + 1, b + 2, b + 3))
    _cloth(k, fr, "flag_cog", vs, fs, "breeches_dark", 0.002, face)
    # gold ring and disc a hair further out
    y2 = y + face * 0.002
    vs, fs = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        vs += [Vector((c.x + 0.175 * math.cos(a), y2, c.z + 0.175 * math.sin(a))),
               Vector((c.x + 0.195 * math.cos(a), y2, c.z + 0.195 * math.sin(a)))]
    for i in range(n):
        j = (i + 1) % n
        fs.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    _cloth(k, fr, "flag_ring", vs, fs, "brass", 0.002, face)
    y3 = y + face * 0.001
    vs = [Vector((c.x, y3, c.z))] + [Vector((c.x + 0.175 * math.cos(2 * math.pi * i / n), y3,
                                             c.z + 0.175 * math.sin(2 * math.pi * i / n))) for i in range(n)]
    fs = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    _cloth(k, fr, "flag_disc", vs, fs, "paint_faction_red", 0.0, face)
    # spear: shaft from lower left to upper right, head past the cog
    d = Vector((0.62, 0, 0.78)).normalized()
    nrm = Vector((-d.z, 0, d.x))
    a, b = c - d * 0.3, c + d * 0.34
    a.y = b.y = y + face * 0.004
    w = 0.022
    vs, fs = [], []
    for q in range(17):
        m = a.lerp(b, q / 16)
        vs += [m + nrm * w, m - nrm * w]
        if q:
            fs.append((2 * q - 2, 2 * q - 1, 2 * q + 1, 2 * q))
    tip = b + d * 0.16
    o = len(vs)
    vs += [b + nrm * 0.06, b - nrm * 0.06, tip]
    fs.append((o, o + 1, o + 2))
    _cloth(k, fr, "flag_spear", vs, fs, "brass", 0.002, face)


def _cloth(k, fr, name, verts, faces, mat, thick, face=1):
    if face < 0:
        faces = [f[::-1] for f in faces]
    o = k.mesh(name, verts, faces)
    k._finish(o, mat, bevel=False, parent=fr)
    if thick:
        o.modifiers.new("solid", "SOLIDIFY").thickness = thick
    _FLAG.append((o, [v.co.copy() for v in o.data.vertices]))
    return o


# ---------------------------------------------------------------------------
def _steam_pack(k, p, role, back, zc, s):
    """Brass steam pack (Gemini ref): upright riveted boiler with domed ends, gauge on top,
    a stack with a cap over the right shoulder, a crank on the right side, a copper pipe
    looping down to the hip; leather straps hold it."""
    hb, _ = back(0.0, zc - 0.25 * s)
    R, H = 0.1 * s, 0.3 * s                       # drum lying across the back, axis along X
    pk = k.empty("steam_pack", (0.03, hb.y - R - 0.03, zc - 0.12 * s), parent=p.g)
    b = k.empty("drum", (0, 0, 0), parent=pk)
    b.rotation_euler = (0, math.pi / 2, 0)        # local Z of the drum = person X
    k.cylinder("boiler", R, H, (0, 0, -H / 2), "brass", segs=24, parent=b, bevel=0.006)
    for z, sg in ((H / 2, 1), (-H / 2, -1)):
        k.lathe("boiler_dome", [(R, 0.0), (R * 0.92, 0.03 * s), (R * 0.6, 0.05 * s), (0.0, 0.058 * s)], "brass",
                segs=24, loc=(0, 0, z), rot=(sg * math.pi / 2, 0, 0), parent=b)
    for z in (-H / 2 + 0.02, H / 2 - 0.02):
        k.torus("boiler_band", R + 0.004, 0.007, (0, 0, z), "bronze_dark", parent=b, segs=28, tube_segs=5)
    H = R * 2                                     # height of the drum for the fittings above it
    # gauge on a stalk at the top left
    k.cylinder("gauge_stalk", 0.008, 0.07, (-0.05 * s, -0.02, H / 2 + 0.03), "brass", segs=8, parent=pk, bevel=False)
    k.cylinder("gauge", 0.035, 0.022, (-0.05 * s, -0.02, H / 2 + 0.12), "brass", segs=18, rot=(math.pi / 2, 0, 0),
               parent=pk, bevel=0.003)
    k.cylinder("gauge_face", 0.03, 0.004, (-0.05 * s, 0.0, H / 2 + 0.12), "enamel_white", segs=18,
               rot=(-math.pi / 2, 0, 0), parent=pk, bevel=False)
    # stack and cap at the top right
    k.cylinder("stack", 0.02, 0.2, (0.07 * s, 0.0, H / 2 + 0.03), "copper", segs=12, parent=pk, bevel=False)
    k.cylinder("stack_cap", 0.032, 0.035, (0.07 * s, 0.0, H / 2 + 0.23), "brass", segs=14, radius_top=0.024,
               parent=pk, bevel=0.003)
    # crank on the right side
    xe = 0.15 * s + 0.06 * s                     # the drum's right end
    k.cylinder("crank_hub", 0.025, 0.03, (xe, 0, 0.0), "bronze_dark", segs=12, rot=(0, math.pi / 2, 0), parent=pk,
               bevel=0.003)
    k.box("crank_arm", (0.015, 0.012, 0.1), (xe + 0.03, -0.02, -0.04), "iron_black", rot=(0.5, 0, 0), parent=pk,
          bevel=False)
    k.cylinder("crank_handle", 0.012, 0.06, (xe + 0.03, -0.045, -0.085), "wood", segs=8, rot=(0, math.pi / 2, 0),
               parent=pk, bevel=False)
    # copper pipe looping from the bottom dome down round to the right hip
    k.hose("steam_pipe", [(xe - 0.02, 0.0, -R * 0.6), (xe + 0.02, 0.02, -R - 0.08), (xe - 0.02, 0.06, -R - 0.2),
                          (0.15 * s, 0.1, -R - 0.26)], 0.012, "copper", parent=pk)
    for x in (-0.09 * s, 0.09 * s):
        k.torus("pack_strap", R + 0.012, 0.006, (x, 0, 0), "leather", rot=(0, math.pi / 2, 0), parent=pk, segs=28,
                tube_segs=4)
    p.attach(pk, "DEF-spine.003")
