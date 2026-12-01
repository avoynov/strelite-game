"""Капан за крака (trap id leg): a jaw trap set in the road, one tile. It snaps on the first unit
that steps on its pan and holds it. Three armed looks (base and two research levels,
Game.trapLevel 1-3) and the spent look once it has sprung. Nothing turns.

Looks (each level a new kind of mechanism, not the same trap made bigger):
  1  a hand-forged iron trap: two round jaws with filed teeth lying open, ONE leaf spring, a
     dog-and-pan trigger, a short chain to a wooden stake; half hidden under leaves
  2  a heavy double-spring trap in black iron: TWO leaf springs, long serrated teeth, a chain
     to an iron staple on a thick oak post driven into the ground
  3  a steel man-catcher: polished steel jaws with long offset teeth, two COIL springs in brass
     housings, a ratchet arc and pawl that lock the jaws once shut, a brass pan, and a screw
     anchor driven into the ground
  4  spent: the level-2 trap snapped shut, jaws upright and teeth meshed, the chain pulled taut,
     the soil scuffed and furrowed where something fought it (LEVEL 4 here is the spent look)
Built larger than life (SCALE) so it reads on a 4 m tile and could hold a wheel or a track.
"""
import math
import random

from mathutils import Vector

from .. import materials_photoreal as mp
from ..geo import Kit
from .trebuchet import _ball
from .harpoon import _sweep

LEVELS = (1, 2, 3, 4)
FRAME_M = 4.0
TARGET_Z = 0.2
SPRITE_FRAME_M = 4.5
FOOTPRINT_M = 1.7
SCALE = 1.3

# per look: jaw radius, jaw metal, spring metal, tooth length, teeth per jaw
LOOK = {
    1: dict(R=0.42, jaw="iron_forged", spring="iron_forged", tooth=0.06, teeth=7, bar=(0.022, 0.05)),
    2: dict(R=0.52, jaw="iron_black", spring="iron_black", tooth=0.09, teeth=9, bar=(0.026, 0.06)),
    3: dict(R=0.56, jaw="steel_worn", spring="iron_clean", tooth=0.12, teeth=8, bar=(0.028, 0.065)),
}


def build(style, level=1):
    k = Kit(style)
    root = k.empty("leg")
    root.scale = (SCALE, SCALE, SCALE)
    turret = k.empty("turret", (0, 0, 0), parent=root)     # nothing turns; kept for the renderer
    turret["node"] = "turret"
    mp.set_reference(root)
    rnd = random.Random(20 + level)
    look = 2 if level == 4 else level
    shut = level == 4
    c = LOOK[look]
    _bed(k, root, rnd, c["R"], spent=shut)
    _frame(k, root, c, look)
    for sg in (1, -1):
        _jaw(k, root, c, sg, shut)
    if look == 1:
        _leaf_spring(k, root, c, 1, shut)
        _trigger(k, root, c, "iron_forged", shut)
        _chain(k, root, Vector((-c["R"] - 0.08, 0, 0.03)), Vector((-1.05, 0.35, 0.05)), 0.035, "iron_forged")
        _stake_wood(k, root, Vector((-1.08, 0.37, 0)))
        _leaves(k, root, rnd, c["R"])
    elif look == 2:
        for sg in (1, -1):
            _leaf_spring(k, root, c, sg, shut)
        _trigger(k, root, c, "iron_black", shut)
        a = Vector((0.0, -c["R"] - 0.04, 0.03))
        e = Vector((0.35, -1.1, 0.06)) if not shut else Vector((0.28, -1.12, 0.05))
        _chain(k, root, a, e, 0.045, "iron_black", taut=shut)
        _drag(k, root, e)
    else:
        for sg in (1, -1):
            _coil_spring(k, root, c, sg)
        _ratchet(k, root, c)
        _trigger(k, root, c, "brass", shut)
        a = Vector((0.0, -c["R"] - 0.04, 0.03))
        e = Vector((-0.45, -1.05, 0.04))
        _chain(k, root, a, e, 0.045, "steel_worn")
        _screw_anchor(k, root, e)
    return root, turret


def ground(level):
    from ..terrain import Patch
    return Patch(r_solid=1.8, r_out=2.2, r_bare=2.2, seed=60 + level, ragged=0.3)


# -- parts ----------------------------------------------------------------------------------------
def _bed(k, root, rnd, R, spent=False):
    """The shallow scrape the trap is set in, and loose soil round it."""
    m = _ball(k, root, (0, 0, -0.03), R + 0.25, "dirt_fill", subdiv=3)
    m.scale = (1.15, 1.0, 0.06)
    for i in range(16 if spent else 10):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(R + 0.15, R + (0.7 if spent else 0.45))
        cl = _ball(k, root, (d * math.cos(a), d * math.sin(a), 0.0), rnd.uniform(0.04, 0.08), "dirt_fill", subdiv=1)
        cl.scale = (1.3, 1.0, 0.55)
    if spent:                                        # furrows torn where the caught thing fought
        for i in range(5):
            a = rnd.uniform(-0.6, 0.6) + (math.pi if i % 2 else 0)
            p0 = Vector((math.cos(a), math.sin(a), 0)) * (R + 0.1)
            p1 = Vector((math.cos(a), math.sin(a), 0)) * (R + rnd.uniform(0.5, 0.8))
            for j in range(6):
                q = p0.lerp(p1, j / 5)
                cl = _ball(k, root, (q.x, q.y, 0.0), 0.06 - 0.006 * j, "dirt", subdiv=1)
                cl.scale = (1.6, 0.8, 0.5)
                cl.rotation_euler = (0, 0, a)


def _frame(k, root, c, look):
    """The base bar the jaws hinge on, and the cross bar that carries the pan."""
    R, m = c["R"], c["jaw"]
    k.box("base_bar", (2 * R + 0.24, 0.07, 0.03), (0, 0, 0.015), m, parent=root, bevel=0.004)
    k.box("cross_bar", (0.06, 0.5 * R, 0.025), (0, 0, 0.0125), m, parent=root, bevel=0.004)
    for sx in (-1, 1):                               # the hinge posts the jaw ends pivot in
        k.box("hinge_post", (0.07, 0.1, 0.07), (sx * R, 0, 0.05), m, parent=root, bevel=0.006)
        k.tube("hinge_pin", (sx * (R - 0.06), 0, 0.06), (sx * (R + 0.06), 0, 0.06), 0.014, "steel_worn" if look > 1
               else m, parent=root, segs=10)


def _jaw(k, root, c, sg, shut):
    """One half-round jaw: open it lies flat on the ground (teeth up); shut it stands up and meets
    its fellow over the pan with the teeth meshed."""
    R, (t, w) = c["R"], c["bar"]
    piv = k.empty("jaw_pivot", (0, 0, 0.06), parent=root)
    piv.rotation_euler = (sg * math.radians(88) if shut else 0.0, 0, 0)
    n = 24
    pts = [Vector((R * math.cos(math.pi * i / n), sg * R * math.sin(math.pi * i / n), 0.0)) for i in range(n + 1)]
    _sweep(k, piv, pts, [w * 0.5] * (n + 1), c["jaw"], [(1.0, t / w)] * (n + 1), None, n=8, name="jaw")
    nt = c["teeth"]
    for j in range(nt):                              # teeth along the inner edge, offset jaw to jaw
        a = math.pi * (j + (0.75 if sg > 0 else 0.25)) / nt
        if a < 0.2 or a > math.pi - 0.2:
            continue
        b = Vector((R * math.cos(a), sg * R * math.sin(a), 0.0)) * 0.97
        inw = -Vector((math.cos(a), sg * math.sin(a), 0.0))
        tip = b + Vector((0, 0, c["tooth"])) + inw * c["tooth"] * 0.25
        k.tube("tooth", b + Vector((0, 0, w * 0.2)), tip, w * 0.32, c["jaw"], radius_end=0.002, parent=piv, segs=6,
               bevel=False)
    for sx in (-1, 1):                               # the jaw's ends turn down into the hinge
        e = Vector((sx * R, 0, 0))
        k.tube("jaw_end", e, e + Vector((0, 0, 0.0)) + Vector((sx * 0.03, 0, 0)), w * 0.45, c["jaw"], parent=piv, segs=8)


def _leaf_spring(k, root, c, sx, shut):
    """A long U leaf spring beyond the hinge; its eye rides on the jaw ends and squeezes them shut."""
    R, m = c["R"], c["spring"]
    x0, x1 = sx * (R + 0.04), sx * (R + 0.62)
    lo = [Vector((x0, 0, 0.035)), Vector(((x0 + x1) / 2, 0, 0.03)), Vector((x1, 0, 0.035))]
    hi_z = 0.075 if not shut else 0.11
    hi = [Vector((x0, 0, hi_z)), Vector(((x0 + x1) / 2, 0, hi_z - 0.01)), Vector((x1, 0, 0.075))]
    for line in (lo, hi):
        _sweep(k, root, line, [0.035, 0.03, 0.03], m, [(1.0, 0.3)] * 3, None, n=8, name="leaf_spring")
    k.torus("spring_bend", 0.022, 0.012, (x1 + sx * 0.012, 0, 0.055), m, rot=(math.pi / 2, 0, 0), parent=root, segs=12,
            tube_segs=6)
    k.torus("spring_eye", 0.06, 0.013, (sx * (R + 0.01), 0, 0.075 if not shut else 0.11), m, rot=(0, math.pi / 2, 0),
            parent=root, segs=16, tube_segs=6)


def _coil_spring(k, root, c, sx):
    """3: a coil spring in a slotted brass housing beside each hinge, pulling a steel lever."""
    R = c["R"]
    a = Vector((sx * (R + 0.1), 0, 0.07))
    b = Vector((sx * (R + 0.55), 0, 0.07))
    k.tube("spring_housing", a, b, 0.07, "brass", parent=root, segs=20)
    for f in (0.0, 1.0):
        q = a.lerp(b, f)
        k.tube("housing_cap", q - Vector((sx * 0.015, 0, 0)), q + Vector((sx * 0.015, 0, 0)), 0.08, "iron_clean",
               parent=root, segs=20)
    pts = []
    for i in range(61):                              # the coil, seen through a slot along the top
        t = i / 60
        pts.append((a.x + (b.x - a.x) * t, 0.055 * math.cos(t * 16 * math.pi), 0.07 + 0.055 * math.sin(t * 16 * math.pi)))
    k.hose("coil", pts, 0.009, "iron_clean", parent=root)
    k.box("housing_slot", (abs(b.x - a.x) - 0.08, 0.05, 0.02), ((a.x + b.x) / 2, 0, 0.135), "iron_black", parent=root,
          bevel=False)
    k.box("lever", (0.05, 0.04, 0.16), (sx * (R + 0.06), 0, 0.09), "steel_worn", parent=root, bevel=0.005)
    for sy in (-1, 1):                               # feet bolted to the ground
        k.box("housing_foot", (0.08, 0.12, 0.02), (sx * (R + 0.32), sy * 0.06, 0.01), "iron_clean", parent=root,
              bevel=0.004)


def _ratchet(k, root, c):
    """3: a toothed ratchet arc on one hinge with a spring pawl: once shut, the jaws stay shut."""
    R = c["R"]
    o = Vector((R + 0.02, 0, 0.06))
    for i in range(12):
        a = math.radians(-80 + 160 * i / 11)
        p = o + Vector((0, 0.13 * math.cos(a), 0.13 * math.sin(a) * 0.6 + 0.05))
        k.box("ratchet_tooth", (0.025, 0.03, 0.03), p, "iron_clean", rot=(a, 0, 0), parent=root, bevel=False)
    arc = [o + Vector((0, 0.12 * math.cos(math.radians(a)), 0.12 * math.sin(math.radians(a)) * 0.6 + 0.05))
           for a in range(-80, 81, 20)]
    _sweep(k, root, arc, [0.015] * len(arc), "iron_clean", None, None, n=8, name="ratchet_arc")
    k.box("pawl", (0.03, 0.16, 0.025), o + Vector((0.04, -0.12, 0.14)), "brass", rot=(0.5, 0, 0), parent=root,
          bevel=0.004)


def _trigger(k, root, c, mat, shut):
    """The pan in the middle on its post, and the dog: a bar from one jaw into the pan's notch that
    holds the jaws down until the pan is trodden on."""
    pz = 0.035 if shut else 0.065
    k.cylinder("pan_post", 0.03, 0.05, (0, 0, 0.0), "iron_black", segs=10, parent=root)
    k.cylinder("pan", 0.16 * c["R"] / 0.45, 0.018, (0, 0, pz), mat, segs=28, parent=root)
    k.torus("pan_rim", 0.15 * c["R"] / 0.45, 0.007, (0, 0, pz + 0.018), mat, parent=root, segs=28, tube_segs=5)
    if not shut:
        k.beam("dog", (0, c["R"] * 0.98, 0.07), (0, 0.13 * c["R"] / 0.45, 0.085), (0.035, 0.015), c["jaw"], parent=root)


def _chain(k, root, a, b, link, mat, taut=False):
    """A chain of linked oval rings lying slack on the ground from a to b."""
    d = (b - a)
    L = d.length
    n = max(3, int(L / (link * 1.7)))
    dn = d.normalized()
    sd = Vector((-dn.y, dn.x, 0))
    for i in range(n):
        t = (i + 0.5) / n
        sag = 0.0 if taut else 0.06 * math.sin(math.pi * t) * L
        p = a + d * t + sd * sag
        p.z = max(a.z + (b.z - a.z) * t, 0.02)
        if taut:
            p.z += 0.03 * math.sin(math.pi * t)
        ang = math.atan2(dn.y, dn.x)
        r = k.torus("chain_link", link * 0.55, link * 0.16, p, mat, parent=root, segs=12, tube_segs=5)
        r.scale = (1.5, 1.0, 1.0)
        r.rotation_euler = ((math.pi / 2 if i % 2 else 0.0), 0, ang)
        if not i % 2:                                # flat links lean on the ground
            r.rotation_euler = (0.25, 0, ang)


def _stake_wood(k, root, p):
    k.tube("stake", p + Vector((0, 0, -0.1)), p + Vector((0.02, 0.01, 0.2)), 0.045, "timber_raw", radius_end=0.04,
           parent=root, segs=10)
    k.cylinder("stake_top", 0.05, 0.03, p + Vector((0.02, 0.01, 0.2)), "timber_raw", segs=10, parent=root)
    k.torus("stake_ring", 0.05, 0.012, p + Vector((0.0, 0, 0.06)), "iron_forged", parent=root, segs=14, tube_segs=5)
    cl = _ball(k, root, p, 0.12, "dirt_fill", subdiv=1)
    cl.scale = (1.0, 1.0, 0.3)


def _drag(k, root, p):
    """2: a thick oak post driven into the ground, iron-banded at the top so the mallet blows did
    not split it, an iron staple the chain is fixed to, soil heaped where it went in."""
    top = p + Vector((0.03, -0.02, 0.42))
    k.tube("post", p + Vector((0, 0, -0.15)), top, 0.085, "log", radius_end=0.075, parent=root, segs=14)
    k.cylinder("post_top", 0.075, 0.02, top, "timber_raw", segs=14, parent=root)
    for z in (0.36, 0.4):
        k.torus("post_band", 0.078, 0.01, p + Vector((0.025, -0.018, z)), "iron_black", parent=root, segs=16,
                tube_segs=5)
    k.torus("post_staple", 0.04, 0.012, p + Vector((-0.07, 0.07, 0.07)), "iron_black", rot=(math.pi / 2, 0, 0.8),
            parent=root, segs=14, tube_segs=5)
    for i in range(6):                               # soil heaped round its foot
        a = 2 * math.pi * i / 6
        cl = _ball(k, root, p + Vector((0.12 * math.cos(a), 0.12 * math.sin(a), 0.0)), 0.06, "dirt_fill", subdiv=1)
        cl.scale = (1.3, 1.0, 0.5)


def _screw_anchor(k, root, p):
    """3: a screw anchor wound into the soil, its T handle and eye above ground."""
    k.tube("anchor_shaft", p + Vector((0, 0, -0.05)), p + Vector((0, 0, 0.22)), 0.02, "steel_worn", parent=root, segs=10)
    k.tube("anchor_handle", p + Vector((-0.16, 0, 0.22)), p + Vector((0.16, 0, 0.22)), 0.018, "steel_worn", parent=root,
           segs=10)
    for sx in (-1, 1):
        k.cylinder("handle_knob", 0.03, 0.04, p + Vector((sx * 0.17 - 0.02, 0, 0.22)), "brass", segs=12,
                   rot=(0, math.pi / 2, 0), parent=root)
    k.torus("anchor_eye", 0.045, 0.012, p + Vector((0, 0, 0.1)), "steel_worn", rot=(math.pi / 2, 0, 0), parent=root,
            segs=14, tube_segs=5)
    pts = [(p.x + 0.07 * math.cos(t * 2 * math.pi), p.y + 0.07 * math.sin(t * 2 * math.pi), 0.03 - 0.03 * t)
           for t in [i / 16 for i in range(17)]]
    k.hose("anchor_flight", pts, 0.012, "steel_worn", parent=root)
    cl = _ball(k, root, p, 0.14, "dirt_fill", subdiv=1)
    cl.scale = (1.0, 1.0, 0.25)


def _leaves(k, root, rnd, R):
    """1: leaves scattered over the jaws to hide it."""
    for i in range(34):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(0.0, R + 0.45)
        p = (d * math.cos(a), d * math.sin(a), 0.07 if d < R + 0.05 else 0.02)
        if d < 0.2:
            continue
        lf = k.cylinder("leaf", rnd.uniform(0.04, 0.07), 0.005, p, ("grass", "dirt_fill", "timber_raw")[i % 3], segs=6,
                        parent=root, bevel=False)
        lf.scale = (1.0, 0.5, 1.0)
        lf.rotation_euler = (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), rnd.uniform(0, math.pi))
