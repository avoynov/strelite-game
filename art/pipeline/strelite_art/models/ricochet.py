"""Рикошетен топ (game id ricochet): throws heavy discs flat out of a slot so they skip from
enemy to enemy. Ground only, small range, a big slow hit. A tall pedestal narrowing upward; on
top a turning housing with a flat slot mouth (+Y), two throwing wheels that spin against each
other (as in a clay-pigeon trap or Wallis' backspin drum), a stack of discs behind.
Thracian look (user 2026-11-22): bronze, silver and gold, running spirals and torque rings; the
discs are made like Thracian phalerae (a boss in the middle, a ring round it).

Look per level (sketch v2):
  1  raw timber housing on a log crib; the wheels worked by a hand crank and a leather belt;
     clay discs
  2  tarred timber with bronze spiral plaques; a tall gravity magazine of discs over the back;
     bronze discs
  3  bronze housing on cut-rock masonry; a mainspring barrel on the side; iron discs
  4  bronze and silver on dark slate ashlar with a bronze band of spirals; a small steam engine behind;
     silver phalerae
  5  gold on white stone with gold bands and medallions; a flyball governor on top; gold phalerae
Ammo pile: clay discs, a crate of bronze discs, a rack of iron discs, a coal bin and silver
phalerae, a lacquered chest of gold phalerae.

Returns (root, turret). The pedestal is static; the housing turns. Front is local +Y.
Firing animation: the wheels spin, the disc in the mouth shoots out, a new one drops in.
"""
import math

import bpy
from mathutils import Vector

from .. import materials_photoreal as mp
from ..geo import Kit
from .trebuchet import _ball

LEVELS = (1, 2, 3, 4, 5, 6, 7)
FRAME_M = 12.0
TARGET_Z = 2.2
SPRITE_FRAME_M = 13.0
SWEEP_M = 1.9
FOOTPRINT_M = 5.6        # 3x3 tiles of 4 m

PH = 2.7                 # pedestal height
W0, W1 = 3.3, 1.75       # pedestal width at the foot and at the top
SLOPE = math.atan((W0 - W1) / 2 / PH)

STYLE = {
    1: dict(box="timber_raw", fit="iron_forged", orn="leather", disc="clay", wheel="timber_raw"),
    2: dict(box="timber_tarred", fit="bronze_old", orn="bronze_old", disc="bronze_old", wheel="timber_tarred"),
    3: dict(box="bronze_old", fit="iron_black", orn="copper", disc="iron_forged", wheel="iron_black"),
    4: dict(box="bronze_old", fit="silver", orn="silver", disc="silver", wheel="iron_black"),
    5: dict(box="gold_trim", fit="silver", orn="silver", disc="gold_trim", wheel="silver"),
    6: dict(box="black_gloss", fit="silver", orn="silver", disc="silver", wheel="iron_black"),
    7: dict(box="black_gloss", fit="silver", orn="silver", disc="silver_satin", wheel="iron_black"),
}
PHL = {6: 3.1, 7: 3.5}   # 6-7: the pedestal rises 0.4 m per level (SOP 7a rule 6)
GSL = {6: 1.2, 7: 1.45}  # drawn bigger so the turtle reads at game zoom; 7 bigger still

HB = (1.8, 1.35, 0.7)    # housing size
HY = 0.1                 # housing centre, y
FIRE = [(0.6, 0.15), (1.3, 0.9), (2.0, None), (2.6, None), (3.0, -0.4), (3.2, 0.0)]   # wheel turn, disc y
FIRE_FRAMES = len(FIRE)
RELEASE_FRAME = 2
RELOAD_FROM = 5
FIRE_FPS = 16
LOOP = False
_RIG = {}


def build(style, level=1):
    global PH, SLOPE
    PH = PHL.get(level, 2.7)
    SLOPE = math.atan((W0 - W1) / 2 / PH)
    k = Kit(style)
    s = STYLE[level]
    _RIG.clear()
    root = k.empty("ricochet")
    if level >= 6:
        return _build_myth(k, root, level, s)
    _pedestal(k, root, level)
    _ammo(k, root, level, s)
    turret = k.empty("turret", (0, 0, 0), parent=root)
    turret["node"] = "turret"
    mp.set_reference(turret)
    _thrower(k, turret, level, s)
    m = k.empty("muzzle", (0, HY + HB[1] / 2 + 0.05, PH + 0.1 + HB[2] / 2), parent=turret)
    m["marker"] = "muzzle"
    set_fire_frame(0)
    return root, turret


def ground(level):
    from ..terrain import Patch
    return Patch(r_solid=FOOTPRINT_M - 1.6, r_out=FOOTPRINT_M - 0.8, r_bare=3.0, seed=71, ragged=0.5)


# -- ornament helpers ------------------------------------------------------------------------------
def _spiral(k, parent, r, mat, turns=2.3, wire=None, name="spiral"):
    """A flat spiral in the parent's XZ plane (a plaque facing -Y... +Y), as a wire."""
    n = int(turns * 14)
    pts = []
    for i in range(n + 1):
        t = turns * 2 * math.pi * i / n
        rr = r * (0.12 + 0.88 * i / n)
        pts.append((rr * math.cos(t), 0.0, rr * math.sin(t)))
    return k.hose(name, pts, wire or max(0.008, r * 0.08), mat, parent=parent)


def _face_plaques(k, root, z, half, mat, r, disc_mat=None):
    """On each of the four sloped faces at height z: a spiral (on a round plaque if disc_mat)."""
    for i in range(4):
        yaw = math.pi / 2 * i
        e = k.empty("face", (0, 0, 0), parent=root)
        e.rotation_euler = (0, 0, yaw)
        p = k.empty("plaque", (0, half + 0.02, z), parent=e)
        p.rotation_euler = (SLOPE, 0, 0)
        if disc_mat:
            k.cylinder("medallion", r * 1.3, 0.04, (0, -0.02, 0), disc_mat, segs=28, rot=(-math.pi / 2, 0, 0),
                       parent=p)
            _spiral(k, p, r, mat).location = (0, 0.03, 0)
        else:
            _spiral(k, p, r, mat)


def _w(z):
    return W0 + (W1 - W0) * z / PH


def _frustum(k, root, name, z0, z1, mat, grow=0.0, bevel=True):
    r0 = (_w(z0) / 2 + grow) * math.sqrt(2)
    r1 = (_w(z1) / 2 + grow) * math.sqrt(2)
    return k.cylinder(name, r0, z1 - z0, (0, 0, z0), mat, segs=4, radius_top=r1, parent=root, bevel=bevel)


# -- static pedestal -------------------------------------------------------------------------------
def _pedestal(k, root, level):
    if level == 1:                                   # log crib: logs laid crosswise, ends sticking out
        _frustum(k, root, "crib_core", 0, PH, "timber_raw", grow=-0.12)
        n = 11
        for i in range(n):
            z = PH * (i + 0.5) / n
            h = _w(z) / 2
            for sgn in (-1, 1):
                if i % 2 == 0:
                    k.tube("crib_log", (-h - 0.12, sgn * (h - 0.1), z), (h + 0.12, sgn * (h - 0.1), z), 0.12, "log",
                           parent=root, segs=12)
                else:
                    k.tube("crib_log", (sgn * (h - 0.1), -h - 0.12, z), (sgn * (h - 0.1), h + 0.12, z), 0.12, "log",
                           parent=root, segs=12)
        return
    if level == 2:                                   # tarred timber frame with braces and bronze plaques
        _frustum(k, root, "pedestal", 0, PH, "timber_tarred")
        for z in (0.06, PH / 2, PH - 0.06):
            _frustum(k, root, "frame_band", z - 0.06, z + 0.06, "timber_tarred", grow=0.05, bevel=0.01)
        for i in range(4):
            e = k.empty("face", (0, 0, 0), parent=root)
            e.rotation_euler = (0, 0, math.pi / 2 * i)
            for a, b in (((-1, 0.1), (1, PH / 2 - 0.1)), ((1, 0.1), (-1, PH / 2 - 0.1)),
                         ((-1, PH / 2 + 0.1), (1, PH - 0.1)), ((1, PH / 2 + 0.1), (-1, PH - 0.1))):
                za, zb = a[1], b[1]
                pa = (a[0] * (_w(za) / 2 - 0.08), _w(za) / 2 + 0.04, za)
                pb = (b[0] * (_w(zb) / 2 - 0.08), _w(zb) / 2 + 0.04, zb)
                k.beam("brace", pa, pb, (0.1, 0.08), "timber_tarred", parent=e)
        _face_plaques(k, root, PH * 0.5, _w(PH * 0.5) / 2 + 0.05, "bronze_old", 0.16, disc_mat="bronze_old")
        return
    if level == 3:                                   # cut-rock masonry: big courses, a little uneven
        n = 5
        for i in range(n):
            z0, z1 = PH * i / n, PH * (i + 1) / n
            c = _frustum(k, root, "course", z0, z1, "stone", grow=0.03 * ((i * 7) % 3 - 1))
            c.rotation_euler = (0, 0, math.radians((i * 5) % 7 - 3))
        return
    if level == 4:                                   # ashlar with a bronze band of running spirals
        n = 7
        for i in range(n):
            _frustum(k, root, "course", PH * i / n, PH * (i + 1) / n, "slate", grow=0.012 * (i % 2))
        zb = PH * 0.62
        _frustum(k, root, "spiral_band", zb - 0.17, zb + 0.17, "bronze_old", grow=0.035, bevel=0.01)
        for i in range(4):
            e = k.empty("face", (0, 0, 0), parent=root)
            e.rotation_euler = (0, 0, math.pi / 2 * i)
            for j in range(-2, 3):
                p = k.empty("plaque", (j * _w(zb) / 5.5, _w(zb) / 2 + 0.06, zb), parent=e)
                p.rotation_euler = (SLOPE, 0, 0)
                _spiral(k, p, 0.12, "silver", wire=0.012)
        return
    # 5: white stone, gold bands, gold medallions with spirals
    _frustum(k, root, "pedestal", 0, PH, "stone_pale")
    for z in (0.15, PH * 0.55, PH - 0.1):
        _frustum(k, root, "gold_band", z - 0.06, z + 0.06, "gold_trim", grow=0.03, bevel=0.01)
    _face_plaques(k, root, PH * 0.3, _w(PH * 0.3) / 2 + 0.02, "silver", 0.22, disc_mat="gold_trim")


# -- the thrower (turns) ----------------------------------------------------------------------------
def _phalera(k, parent, loc, r, mat, rot=(0, 0, 0)):
    """A disc made like a Thracian phalera: a flat disc, a raised ring, a boss in the middle."""
    e = k.empty("phalera", loc, parent=parent)
    e.rotation_euler = rot
    k.cylinder("disc", r, r * 0.16, (0, 0, -r * 0.08), mat, segs=32, parent=e)
    k.torus("disc_ring", r * 0.62, r * 0.05, (0, 0, r * 0.08), mat, parent=e, segs=28, tube_segs=6)
    b = _ball(k, e, (0, 0, r * 0.07), r * 0.22, mat, subdiv=2)
    b.scale = (1, 1, 0.55)
    return e


def _thrower(k, t, level, s):
    z0 = PH + 0.1
    k.cylinder("turntable", 0.82, 0.1, (0, 0, PH), s["fit"], segs=40, parent=t)
    hx, hy, hz = HB
    k.box("housing", HB, (0, HY, z0 + hz / 2), s["box"], parent=t, bevel=0.02)
    for sx in (-1, 1):                               # corner straps
        for sy in (-1, 1):
            k.box("strap", (0.06, 0.06, hz + 0.02), (sx * (hx / 2 + 0.01), HY + sy * (hy / 2 + 0.01), z0 + hz / 2),
                  s["fit"], parent=t, bevel=False)
    yf = HY + hy / 2
    k.box("mouth", (1.35, 0.03, 0.2), (0, yf + 0.006, z0 + hz / 2), "bore", parent=t, bevel=False)
    for dz in (-1, 1):
        k.box("mouth_lip", (1.5, 0.06, 0.06), (0, yf + 0.02, z0 + hz / 2 + dz * 0.13), s["fit"], parent=t, bevel=False)
    d = _phalera(k, t, (0, yf - 0.1, z0 + hz / 2), 0.3, s["disc"])   # the disc in the mouth
    _RIG["disc"] = d
    _RIG["disc_y"] = d.location.y
    _RIG["wheels"] = []
    for sx in (-1, 1):                               # two throwing wheels, through the open top
        w = k.empty("wheel", (sx * 0.43, HY + 0.15, z0 + hz - 0.04), parent=t)
        _RIG["wheels"].append((w, sx))
        k.cylinder("wheel_body", 0.38, 0.12, (0, 0, 0), s["wheel"], segs=32, parent=w)
        k.torus("wheel_tyre", 0.38, 0.04, (0, 0, 0.06), "leather", parent=w, segs=32, tube_segs=6)
        for i in range(3):                           # spokes show the spin
            a = 2 * math.pi * i / 3
            k.box("wheel_spoke", (0.6, 0.05, 0.02), (0.15 * math.cos(a), 0.15 * math.sin(a), 0.13), s["fit"],
                  rot=(0, 0, a), parent=w, bevel=False)
        k.cylinder("wheel_hub", 0.07, 0.06, (0, 0, 0.12), s["fit"], segs=14, parent=w)
    if level >= 2:                                   # spirals on the housing sides
        for sx in (-1, 1):
            e = k.empty("side", (sx * (hx / 2 + 0.03), HY, z0 + hz / 2), parent=t)
            e.rotation_euler = (0, 0, -sx * math.pi / 2)
            _spiral(k, e, 0.2, s["orn"])
    if level >= 4:                                   # torque rings at the top corners
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.torus("torque", 0.09, 0.022, (sx * hx / 2, HY + sy * hy / 2, z0 + hz + 0.02), s["orn"], parent=t,
                        segs=20, tube_segs=6)
    if level != 2:                                   # stack of discs behind on a post
        st = Vector((0, HY - hy / 2 - 0.42, z0))
        k.cylinder("stack_post", 0.05, 0.75, st, s["fit"], segs=10, parent=t)
        for i in range(7 if level < 5 else 8):
            _phalera(k, t, st + Vector((0, 0, 0.06 + 0.085 * i)), 0.3, s["disc"])
    _mechanism(k, t, level, s, z0)


def _mechanism(k, t, level, s, z0):
    hx, hy, hz = HB
    if level == 1:                                   # hand crank and a leather belt to the wheels
        p = Vector((hx / 2 + 0.2, HY - 0.15, z0 + 0.38))
        k.cylinder("pulley", 0.28, 0.08, p, "timber_raw", segs=24, rot=(0, math.pi / 2, 0), parent=t)
        k.tube("crank_axle", p - Vector((0.2, 0, 0)), p + Vector((0.14, 0, 0)), 0.035, s["fit"], parent=t, segs=10)
        k.beam("crank_arm", p + Vector((0.14, 0, 0)), p + Vector((0.14, 0.0, 0.32)), (0.05, 0.05), s["fit"], parent=t)
        k.tube("crank_handle", p + Vector((0.14, 0, 0.32)), p + Vector((0.4, 0, 0.32)), 0.035, "timber_raw",
               parent=t, segs=10)
        k.box("crank_bracket", (0.2, 0.1, 0.4), (hx / 2 + 0.1, HY - 0.15, z0 + 0.2), "timber_raw", parent=t)
        top = Vector((0.43, HY + 0.15, z0 + hz + 0.02))
        k.hose("belt", [p + Vector((0.04, 0, 0.28)), (hx / 2 + 0.1, HY, z0 + hz + 0.1), top + Vector((0.3, 0, 0))],
               0.03, "leather", parent=t)
    elif level == 2:                                 # tall gravity magazine over the back
        st = Vector((0, HY - hy / 2 + 0.3, z0 + hz))
        for i in range(14):
            _phalera(k, t, st + Vector((0, 0, 0.04 + 0.075 * i)), 0.3, s["disc"])
        for a in (0.6, 2.5, 4.3):
            q = st + Vector((0.36 * math.cos(a), 0.36 * math.sin(a), 0))
            k.tube("magazine_rod", q, q + Vector((0, 0, 1.15)), 0.025, "bronze_old", parent=t, segs=8)
        for dz in (0.0, 1.15):
            k.torus("magazine_ring", 0.36, 0.025, st + Vector((0, 0, dz)), "bronze_old", parent=t, segs=28,
                    tube_segs=6)
        e = k.empty("cap", st + Vector((0, 0.37, 1.0)), parent=t)
        _spiral(k, e, 0.12, "bronze_old")
    elif level == 3:                                 # mainspring barrel on the side, with a ratchet
        p = Vector((hx / 2 + 0.02, HY - 0.2, z0 + 0.42))
        k.cylinder("spring_barrel", 0.42, 0.32, p, "iron_black", segs=36, rot=(0, math.pi / 2, 0), parent=t)
        k.torus("barrel_rim", 0.42, 0.03, p + Vector((0.32, 0, 0)), "copper", rot=(0, math.pi / 2, 0), parent=t,
                segs=36, tube_segs=6)
        e = k.empty("spring_face", p + Vector((0.34, 0, 0)), parent=t)
        e.rotation_euler = (0, 0, -math.pi / 2)
        _spiral(k, e, 0.34, "copper", turns=3.2, wire=0.012)
        k.beam("ratchet_lever", p + Vector((0.36, 0, 0)), p + Vector((0.42, -0.35, -0.3)), (0.05, 0.05),
               "iron_black", parent=t)
    elif level == 4:                                 # small steam engine at the back
        b = Vector((0.62, HY - hy / 2 - 0.45, z0))
        k.cylinder("boiler", 0.34, 1.1, b, "copper", segs=28, parent=t)
        for dz in (0.2, 0.55, 0.9):
            k.torus("boiler_band", 0.345, 0.025, b + Vector((0, 0, dz)), "silver", parent=t, segs=28, tube_segs=6)
        k.cylinder("chimney", 0.07, 0.75, b + Vector((0, 0, 1.1)), "iron_black", segs=12, parent=t)
        k.cylinder("chimney_cap", 0.12, 0.06, b + Vector((0, 0, 1.85)), "iron_black", segs=12, parent=t)
        k.cylinder("steam_cyl", 0.1, 0.4, b + Vector((-0.2, 0.32, 0.55)), "silver", segs=16, rot=(-math.pi / 2, 0, 0),
                   parent=t)
        k.tube("piston_rod", b + Vector((-0.2, 0.72, 0.55)), Vector((0.43, HY - 0.2, z0 + hz - 0.05)), 0.025,
               "silver", parent=t, segs=8)
        k.tube("steam_pipe", b + Vector((-0.25, 0.1, 1.0)), b + Vector((-0.2, 0.32, 0.65)), 0.03, "copper", parent=t,
               segs=8)
    else:                                            # flyball governor on top, gilded
        g = Vector((0, HY - 0.25, z0 + hz))
        k.cylinder("gov_base", 0.14, 0.08, g, "gold_trim", segs=20, parent=t)
        k.tube("gov_spindle", g, g + Vector((0, 0, 0.95)), 0.03, "gold_trim", parent=t, segs=10)
        for sx in (-1, 1):
            arm = g + Vector((sx * 0.32, 0, 0.5))
            k.tube("gov_arm", g + Vector((0, 0, 0.9)), arm, 0.018, "gold_trim", parent=t, segs=8)
            k.tube("gov_link", g + Vector((0, 0, 0.35)), arm + Vector((-sx * 0.06, 0, -0.05)), 0.014, "gold_trim",
                   parent=t, segs=8)
            _ball(k, t, arm, 0.12, "silver", subdiv=3)
        _ball(k, t, g + Vector((0, 0, 0.98)), 0.06, "gold_trim", subdiv=2)


# -- ammo pile ------------------------------------------------------------------------------------
def _ammo(k, root, level, s):
    g = Vector((2.55, 1.9, 0))
    if level == 1:                                   # leaning stack of clay discs
        for i in range(5):
            _phalera(k, root, g + Vector((0.03 * i, 0, 0.05 + 0.05 * i)), 0.3, "clay")
    elif level == 2:                                 # crate of bronze discs
        k.box("crate", (0.85, 0.7, 0.4), g + Vector((0, 0, 0.2)), "timber_tarred", parent=root, bevel=0.01)
        for i in range(2):
            _phalera(k, root, g + Vector((-0.18 + 0.36 * i, 0, 0.44)), 0.24, "bronze_old")
    elif level == 3:                                 # iron discs standing in a rack
        k.box("rack", (1.2, 0.4, 0.12), g + Vector((0, 0, 0.06)), "timber_oak", parent=root, bevel=0.01)
        for i in range(5):
            _phalera(k, root, g + Vector((-0.44 + 0.22 * i, 0, 0.4)), 0.28, "iron_forged",
                     rot=(0, math.pi / 2, 0))
    elif level == 4:                                 # coal bin and silver phalerae
        k.box("coal_bin", (0.8, 0.65, 0.35), g + Vector((0, 0, 0.175)), "iron_black", parent=root, bevel=0.01)
        for i in range(9):
            b = _ball(k, root, g + Vector((-0.25 + 0.06 * i, 0.08 * ((i * 3) % 4 - 1.5), 0.36)), 0.07, "slate",
                      subdiv=1)
        h = g + Vector((-0.85, 0.5, 0))
        for i in range(4):
            _phalera(k, root, h + Vector((0, 0, 0.05 + 0.06 * i)), 0.26, "silver")
    else:                                            # lacquered chest of gold phalerae
        k.box("chest", (1.0, 0.7, 0.34), g + Vector((0, 0, 0.17)), "timber_varnish", parent=root, bevel=0.015)
        k.box("chest_trim", (1.04, 0.74, 0.04), g + Vector((0, 0, 0.355)), "gold_trim", parent=root, bevel=0.005)
        for i in range(3):
            _phalera(k, root, g + Vector((-0.3 + 0.3 * i, 0, 0.42)), 0.14, "gold_trim")


# -- round and animation -----------------------------------------------------------------------------
def build_round(k, parent, level):
    """The disc of this level, flat, centred on `parent`."""
    _phalera(k, parent, (0, 0, 0), 0.3, STYLE[level]["disc"])


def key_fire_animation(scene):
    prefs = bpy.context.preferences.edit
    old = prefs.keyframe_new_interpolation_type
    prefs.keyframe_new_interpolation_type = "LINEAR"
    for f in range(FIRE_FRAMES + 1):
        set_fire_frame(f)
        for w, _ in _RIG["wheels"]:
            w.keyframe_insert("rotation_euler", frame=f)
        _RIG["disc"].keyframe_insert("location", frame=f)
        _RIG["disc"].keyframe_insert("scale", frame=f)
    prefs.keyframe_new_interpolation_type = old
    scene.frame_set(0)


def set_fire_frame(f, scene=None):
    if scene is not None and _RIG["disc"].animation_data is not None:
        scene.frame_set(f)
    else:
        turn, dy = (0.0, 0.0) if f == 0 else FIRE[f - 1]
        for w, sx in _RIG["wheels"]:                 # they turn against each other
            w.rotation_euler = (0, 0, sx * turn * 2 * math.pi)
        d = _RIG["disc"]
        if dy is None:
            d.scale = (0.001, 0.001, 0.001)
        else:
            d.scale = (1, 1, 1)
            d.location.y = _RIG["disc_y"] + dy
    bpy.context.view_layer.update()


# == levels 6-7 (SOP 7a): the turtle ==================================================================
# 6  the housing becomes a silver turtle: a black lacquered carapace under raised silver scutes, four
#    flippers on the deck. It gets a barrel at last: a square funnel out of the head opening (narrow at
#    the shell, wide at the mouth), the beaked head cast over its root. New: a revolving drum of discs on
#    the shell's back, its ratchet rod to the breech (faster feed). Jet pedestal with silver bands and
#    thorned bosses, turntable rimmed with silver scales. Half-buried small turtle skeletons.
# 7  the turtle as bone, drawn 1.25x: the real carapace of Archelon (neural plates, ribs with open gaps,
#    a ring of peripherals, the nuchal), souls glowing inside, the hooked-beak skull over a bigger funnel.
#    New: a soul condenser (glass column, copper coil, bellows, pipe to the breech). Bony flippers
#    (humerus, radius and ulna, long digits) climb down the pedestal corners; the turntable is a vertebra.
from . import _mythc as M                                     # noqa: E402

SH = dict(c=(0.0, -0.15, 0.15), rx=1.0, ry=1.25, rz=0.72)    # carapace, local to the turtle node
FUN = dict(y0=0.55, y1=2.6, z=0.2, r0=0.36, r1=0.66, t=0.04)   # the horn barrel: an old camp tannoy


def _build_myth(k, root, level, s):
    _pedestal_myth(k, root, level)
    _ammo_myth(k, root, level)
    _skeletons_myth(k, root, level)
    turret = k.empty("turret", (0, 0, 0), parent=root)
    turret["node"] = "turret"
    mp.set_reference(turret)
    z0 = PH + 0.1
    # VI's turntable stays at VII (user 2026-12-01), its scales gilded
    k.cylinder("turntable", 1.0, 0.1, (0, 0, PH), M.JET, segs=48, parent=turret)
    M.scale_ring(k, turret, 1.0, PH + 0.09, mat=M.SIL if level == 6 else "gold_trim")
    g = GSL[level]
    tn = k.empty("turtle", (0, 0, z0), parent=turret)
    tn.scale = (g, g, g)
    _turtle(k, tn, level, s)
    if level == 7:                                   # VII shines more than VI: a gilded skeleton, platinum fittings
        M.remap(k, tn, {"silver_satin": "gold_trim", "silver": "c_platinum", "iron_black": "obsidian"})
    if level == 7:
        _condenser_ground(k, root)
    m = k.empty("muzzle", (0, FUN["y1"] * g + 0.05, z0 + FUN["z"] * g), parent=turret)
    m["marker"] = "muzzle"
    set_fire_frame(0)
    return root, turret


def _condenser_ground(k, root):
    """7 (user 2026-12-01): the soul condenser is its own small machine standing on the ground by the
    pedestal, joined to a gold socket at the pedestal's foot by slack cables lying in the dust."""
    from .trebuchet import ground_spot
    q = ground_spot(4.9, 36)
    c = Vector((q.x, q.y, 0.0))
    grp = k.empty("condenser_machine", c, parent=root)
    grp.rotation_euler = (0, 0, math.atan2(c.y, c.x))       # its bellows on the far side from the gun
    grp.scale = (1.35, 1.35, 1.35)
    k.box("machine_slab", (1.25, 0.95, 0.14), (0, 0, 0.07), "obsidian", parent=grp, bevel=0.02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            _ball(k, grp, (sx * 0.55, sy * 0.4, 0.15), 0.05, "gold_trim", subdiv=1)
    M.soul_condenser(k, grp, (-0.15, 0.0, 0.14), h=1.35, r=0.26, to=None)
    M.remap(k, grp, {"copper": "gold_trim", "iron_black": "obsidian"})
    # the socket on the pedestal face that looks at the machine
    d = Vector((c.x, c.y, 0))
    ax = Vector((1, 0, 0)) if abs(d.x) >= abs(d.y) else Vector((0, 1, 0))
    ax = ax if ax.dot(d) > 0 else -ax
    zs = 0.35
    face = ax * (_w(zs) / 2) + Vector((0, 0, zs))
    n = (ax + Vector((0, 0, math.tan(SLOPE)))).normalized()
    M.plate_on(k, root, face + n * 0.02, n, 0.2, 0.05, "gold_trim", segs=16, name="cable_socket")
    side = Vector((-ax.y, ax.x, 0))
    rot = Vector((math.cos(grp.rotation_euler.z), math.sin(grp.rotation_euler.z), 0))
    rside = Vector((-rot.y, rot.x, 0))
    for i, (off, sag) in enumerate(((-0.12, 0.0), (0.0, 0.25), (0.12, -0.2))):
        a = face + n * 0.06 + side * off
        cam = ground_spot(1.0, 0)
        cam = Vector((cam.x, cam.y, 0)).normalized()
        col = c - rot * 0.2                                         # the column's axis
        b = col + (cam - rot).normalized() * 0.5 + rside * off + Vector((0, 0, 0.55 + 0.2 * i))  # into its coil
        mid = (a + b) / 2 + cam * (0.35 + sag)                      # slack, lying out toward the camera
        pts = [a, a + n * 0.25 + Vector((0, 0, -0.2)), Vector((mid.x, mid.y, 0.035)),
               Vector(((mid.x + b.x) / 2, (mid.y + b.y) / 2, 0.04)), b - rot * 0.2 + Vector((0, 0, -0.25)), b]
        k.hose("cable", [tuple(p) for p in pts], 0.042, "rubber_black", parent=root)
        for p_, dn in ((a, n), (b, (col - b + Vector((0, 0, b.z - col.z))).normalized())):
            k.tube("cable_ferrule", p_, p_ + dn * 0.1, 0.045, "gold_trim", parent=root, segs=10)


def _condenser_vii(k, turret, g, z0):
    """7: the soul condenser on its own outrigger behind the shell, clear of it; the pipe enters the
    carapace through a gold flange."""
    c = Vector((1.3, -1.95, PH + 0.12))
    a = Vector((0.55, -0.6, PH + 0.06))                       # the outrigger from the turntable rim
    k.beam("outrigger", a, Vector((c.x, c.y, c.z - 0.06)), (0.22, 0.1), "obsidian", parent=turret)
    k.cylinder("outrigger_pad", 0.42, 0.06, c - Vector((0, 0, 0.12)), "obsidian", segs=24, parent=turret)
    k.torus("outrigger_trim", 0.42, 0.025, c - Vector((0, 0, 0.06)), "gold_trim", parent=turret, segs=32, tube_segs=6)
    p, n = M.dome_point(SH["c"], SH["rx"], SH["ry"], SH["rz"], 0.6, -0.66)
    to = p * g + Vector((0, 0, z0))
    nt = n.copy()
    M.plate_on(k, turret, to, nt, 0.12, 0.04, "gold_trim", segs=12, name="pipe_flange")
    top = c + Vector((0, 0, 1.5 + 0.26))
    mid = Vector(((top.x + to.x) / 2 + 0.15, (top.y + to.y) / 2 - 0.1, max(top.z, to.z) + 0.3))
    M.soul_condenser(k, turret, c, h=1.5, r=0.26, to=None)
    k.hose("condenser_pipe", [top, mid, to + nt * 0.25, to], 0.045, "copper", parent=turret)


def _pedestal_myth(k, root, level):
    _frustum(k, root, "pedestal", 0, PH, M.JET)
    for z in (0.12, PH * 0.55, PH - 0.1):
        _frustum(k, root, "silver_band", z - 0.06, z + 0.06, M.SIL if level == 6 else "gold_trim", grow=0.03, bevel=0.01)
    if True:                                         # a thorned boss on every face (VI's stand kept at VII)
        for i in range(4):
            a = math.pi / 2 * i
            z = PH * 0.3
            d = Vector((math.cos(a), math.sin(a), 0))
            n = (d + Vector((0, 0, math.tan(SLOPE)))).normalized()
            M.thorn_boss(k, root, d * (_w(z) / 2 + 0.02) + Vector((0, 0, z)), n, r=0.2,
                         mat=M.SIL if level == 6 else "c_platinum")
        return
    for i in range(4):                               # 7: Archelon's flipper bones down the four corners
        a = math.pi / 4 + math.pi / 2 * i
        d = Vector((math.cos(a), math.sin(a), 0))
        tg = Vector((-d.y, d.x, 0))
        def P(t, lat=0.0, out=0.06):
            z = PH * (1 - t)
            return d * (_w(z) / 2 * math.sqrt(2) + out) + tg * lat + Vector((0, 0, z))
        M.bone_limb(k, root, [P(-0.02, 0, 0.1), P(0.12, 0, 0.12), P(0.26, 0, 0.1)], 0.13, 0.09, name="humerus")
        for lat in (-0.07, 0.07):                    # radius and ulna
            M.bone_limb(k, root, [P(0.27, lat), P(0.37, lat * 1.3), P(0.45, lat * 1.5)], 0.06, 0.05, name="forearm")
        for j in range(5):                           # carpals
            _ball(k, root, P(0.48, -0.14 + 0.07 * j, 0.07), 0.045, M.BONE, subdiv=1)
        for j in range(5):                           # long digits (hyperphalangy) fanning down the edge
            lat = -0.24 + 0.12 * j
            pts = [P(0.5 + 0.09 * q, lat * (0.6 + q * 0.12), 0.05) for q in range(6 - abs(j - 2))]
            for q in range(len(pts) - 1):
                M.bone_limb(k, root, [pts[q], pts[q + 1]], 0.032 - 0.004 * q, 0.026 - 0.004 * q, n=6, name="phalanx")


def _turtle(k, t, level, s):
    c, rx, ry, rz = SH["c"], SH["rx"], SH["ry"], SH["rz"]
    _RIG["wheels"] = []
    for sx in (-1, 1):                               # the throwing wheels, now inside the shell
        w = k.empty("wheel", (sx * 0.43, 0.25, 0.2), parent=t)
        _RIG["wheels"].append((w, sx))
    if level == 6:
        M.ellipsoid(k, t, c, rx, ry, rz, "black_gloss", name="carapace")
        M.ellipsoid(k, t, (c[0], c[1], c[2] - 0.05), rx * 0.95, ry * 0.95, 0.2, "silver_satin", name="plastron")
        _scutes(k, t)
        _flippers(k, t)
        head = "silver"
    else:
        _archelon_shell(k, t)
        head = M.BONE
    _head(k, t, level, head)
    # the barrel is an old horn loudspeaker, as on a railway station or an army camp: narrow throat, fast
    # flare, a rolled lip, clamp bands, and a bracket under it down to the plastron
    body, band, lip = ("silver_satin", "black_gloss", M.SIL) if level == 6 else ("c_platinum", "obsidian", "gold_trim")
    R = M.round_horn(k, t, FUN["y0"], FUN["y1"], FUN["z"], FUN["r0"], FUN["r1"], FUN["t"], body)
    k.torus("horn_lip", R(FUN["y1"]) + FUN["t"] * 0.5, 0.055, (0, FUN["y1"], FUN["z"]), lip,
            rot=(math.pi / 2, 0, 0), parent=t, segs=48, tube_segs=8)
    for y in (1.25, 1.75, 2.15):
        M.horn_band(k, t, R, y, FUN["z"], 0.035, FUN["t"] + 0.02, band)
    for sx in (-1, 1):
        a = math.radians(-90 + sx * 35)
        r = R(1.75) + FUN["t"] + 0.03
        k.tube("horn_bracket", (sx * 0.34, 0.92, 0.06), (r * math.cos(a), 1.75, FUN["z"] + r * math.sin(a)), 0.03,
               band, parent=t, segs=8)
    d = _phalera(k, t, (0, 0.95, FUN["z"]), 0.3, s["disc"])          # the disc at the funnel's root
    _RIG["disc"] = d
    _RIG["disc_y"] = d.location.y
    _drum(k, t, s)


def _scutes(k, t):
    c, rx, ry, rz = SH["c"], SH["rx"], SH["ry"], SH["rz"]
    for y in (-0.6, -0.3, 0.0, 0.3, 0.58):           # vertebral scutes along the ridge
        p, n = M.dome_point(c, rx, ry, rz, 0.0, y)
        M.plate_on(k, t, p, n, 0.25, 0.05, M.SIL, segs=6, sx=1.0, sy=0.95, name="vertebral")
    for sxx in (-1, 1):                              # four costal scutes a side
        for y in (-0.46, -0.15, 0.16, 0.45):
            p, n = M.dome_point(c, rx, ry, rz, sxx * 0.5, y)
            M.plate_on(k, t, p, n, 0.24, 0.05, M.SIL, segs=6, sx=1.15, sy=0.95, name="costal")
    rim = k.torus("marginal_rim", 1.0, 0.07, (c[0], c[1], c[2] + 0.04), M.SIL, parent=t, segs=64, tube_segs=8)
    rim.scale = (rx * 0.99, ry * 0.99, 1.0)
    for i in range(26):                              # the seams between the marginal scutes
        a = 2 * math.pi * (i + 0.5) / 26
        p = Vector((c[0] + rx * 1.0 * math.cos(a), c[1] + ry * 1.0 * math.sin(a), c[2] + 0.04))
        k.box("marginal_seam", (0.02, 0.16, 0.16), p, "black_gloss", rot=(0, 0, a), parent=t, bevel=False)


def _flippers(k, t):
    z = 0.12
    for sx in (-1, 1):
        pts = [(sx * 0.7, 0.55, z), (sx * 1.05, 0.72, z - 0.01), (sx * 1.38, 0.62, z - 0.05), (sx * 1.62, 0.36, z - 0.09),
               (sx * 1.8, 0.02, z - 0.12)]
        M._sweep(k, t, pts, [0.15, 0.19, 0.18, 0.12, 0.04], M.SIL, flats=[(1, 0.3)] * 5, n=14, name="front_flipper")
        pts = [(sx * 0.55, -0.95, z), (sx * 0.8, -1.2, z - 0.03), (sx * 1.0, -1.42, z - 0.06), (sx * 1.1, -1.58, z - 0.08)]
        M._sweep(k, t, pts, [0.12, 0.14, 0.1, 0.03], M.SIL, flats=[(1, 0.3)] * 4, n=12, name="hind_flipper")


def _head(k, t, level, mat):
    """Sea-turtle head (6) or the Archelon skull (7), over the root of the funnel."""
    if level == 6:
        # a sea turtle's head is short and blunt: a thick neck out of the shell, a rounded skull, a short beak
        pts = [(0, 0.85, 0.62), (0, 1.05, 0.86), (0, 1.25, 0.96), (0, 1.45, 0.95), (0, 1.58, 0.86), (0, 1.63, 0.76)]
        M._sweep(k, t, pts, [0.24, 0.25, 0.27, 0.25, 0.18, 0.06], mat, flats=[(1.0, 0.85)] * 6, n=16, name="head")
        for sx in (-1, 1):
            _ball(k, t, (sx * 0.2, 1.36, 1.0), 0.055, "black_gloss", subdiv=2)
            M.plate_on(k, t, Vector((sx * 0.09, 1.22, 1.17)), Vector((sx * 0.3, 0.1, 1)).normalized(), 0.09, 0.025,
                       M.SIL, segs=5, name="head_scale")
        return
    pts = [(0, 0.76, 0.55), (0, 1.04, 0.88), (0, 1.34, 1.0), (0, 1.64, 0.97), (0, 1.84, 0.84), (0, 1.94, 0.66),
           (0, 1.92, 0.52)]
    M._sweep(k, t, pts, [0.2, 0.25, 0.25, 0.19, 0.12, 0.06, 0.02], mat, flats=[(1.0, 0.9)] * 7, n=16, name="skull")
    for sx in (-1, 1):                               # orbits, jaw rami
        _ball(k, t, (sx * 0.19, 1.38, 1.02), 0.085, "black_gloss", subdiv=2)
        M.bone_limb(k, t, [(sx * 0.17, 1.0, 0.72), (sx * 0.15, 1.4, 0.68), (sx * 0.07, 1.75, 0.62), (0, 1.86, 0.58)],
                    0.045, 0.03, name="jaw")


def _archelon_shell(k, t):
    c, rx, ry, rz = SH["c"], SH["rx"], SH["ry"], SH["rz"]
    M.ellipsoid(k, t, (c[0], c[1], c[2] + 0.05), rx * 0.78, ry * 0.82, rz * 0.62, "soul_core", subdiv=3,
                name="souls")
    M.ellipsoid(k, t, (c[0], c[1], c[2] - 0.05), rx * 0.92, ry * 0.92, 0.12, M.BONE, name="plastron")
    for i in range(8):                               # neural plates along the spine
        y = -0.78 + i * 0.22
        p, n = M.dome_point(c, rx, ry, rz, 0.0, y, out=0.01)
        M.plate_on(k, t, p, n, 0.11, 0.05, M.BONE, segs=6, sx=1.0, sy=1.3, name="neural")
    for i in range(8):                               # ribs, wide at the spine, narrow at the rim, gaps between
        y = -0.7 + i * 0.2
        for sxx in (-1, 1):
            pts = []
            for q in range(7):
                x = sxx * (0.08 + 0.85 * q / 6)
                yy = y * (1 - 0.08 * q / 6)
                if x * x + yy * yy >= 0.97:
                    break
                pts.append(M.dome_point(c, rx, ry, rz, x, yy, out=0.0)[0])
            if len(pts) >= 3:
                M.bone_limb(k, t, pts, 0.085, 0.035, n=8, name="rib")
    for i in range(26):                              # peripherals round the rim
        a = 2 * math.pi * (i + 0.5) / 26
        p, n = M.dome_point(c, rx, ry, rz, 0.95 * math.cos(a), 0.95 * math.sin(a))
        M.plate_on(k, t, p, n, 0.12, 0.05, M.BONE, segs=4, spin=math.pi / 4, name="peripheral")
    p, n = M.dome_point(c, rx, ry, rz, 0.0, 0.88)
    M.plate_on(k, t, p, n, 0.24, 0.05, M.BONE, segs=6, sx=1.5, sy=0.7, name="nuchal")


def _drum(k, t, s):
    """Revolving drum of discs on the shell's back, its ratchet rod down to the breech."""
    c = Vector((0, -0.8, 0.5))
    k.cylinder("drum_saddle", 0.36, 0.12, c - Vector((0, 0, 0.1)), M.SIL, segs=24, parent=t)
    k.cylinder("drum", 0.46, 0.34, c, "iron_black", segs=24, parent=t)
    for dz in (0.0, 0.34):
        k.cylinder("drum_plate", 0.5, 0.04, c + Vector((0, 0, dz - 0.02)), M.SIL, segs=24, parent=t)
    for i in range(4):                               # four chambers: disc edges show round the drum
        a = math.pi / 4 + math.pi / 2 * i
        for j in range(3):
            _phalera(k, t, c + Vector((0.26 * math.cos(a), 0.26 * math.sin(a), 0.07 + 0.09 * j)), 0.3, s["disc"])
    for i in range(16):                              # ratchet teeth on top
        a = 2 * math.pi * i / 16
        k.box("ratchet_tooth", (0.06, 0.04, 0.05), c + Vector((0.42 * math.cos(a), 0.42 * math.sin(a), 0.37)), M.SIL,
              rot=(0, 0.4, a), parent=t, bevel=False)
    k.cylinder("drum_hub", 0.1, 0.12, c + Vector((0, 0, 0.34)), M.SIL, segs=12, parent=t)
    p = c + Vector((0.42, 0.2, 0.4))
    k.beam("pawl", p, p + Vector((0.12, 0.25, 0.04)), (0.05, 0.04), M.SIL, parent=t)
    k.hose("index_rod", [p + Vector((0.12, 0.25, 0.04)), (0.75, -0.2, 0.42), (0.6, 0.45, 0.3), (0.42, 0.75, 0.25)],
           0.025, M.SIL, parent=t)


def _ammo_myth(k, root, level):
    from .trebuchet import ground_spot
    g = ground_spot(3.6, -38)
    g = Vector((g.x, g.y, 0))
    yaw = math.atan2(g.y, g.x) + math.pi / 2
    e = k.empty("ammo", g, parent=root)
    e.rotation_euler = (0, 0, yaw)
    if level == 6:                                   # discs on edge on a jet block, flippers as end posts
        k.box("ammo_block", (1.3, 0.5, 0.26), (0, 0, 0.13), M.JET, parent=e, bevel=0.02)
        for i in range(4):
            _phalera(k, e, (-0.39 + 0.26 * i, 0, 0.56), 0.28, "silver", rot=(0, math.pi / 2, 0))
        for sx in (-1, 1):
            M._sweep(k, e, [(sx * 0.62, 0, 0.2), (sx * 0.7, 0.02, 0.55), (sx * 0.66, 0.05, 0.85)], [0.08, 0.1, 0.03],
                     M.SIL, flats=[(1, 0.35)] * 3, n=10, name="flipper_post")
        return
    for sx in (-1, 1):                               # 7: two great lower jaws as a cradle
        pts = [(sx * 0.55, -0.35, 0.05), (sx * 0.62, 0.0, 0.32), (sx * 0.55, 0.32, 0.55), (sx * 0.4, 0.45, 0.62)]
        M.bone_limb(k, e, pts, 0.09, 0.05, name="jaw_cradle")
    for i in range(3):
        _phalera(k, e, (0, -0.1 + 0.22 * i, 0.38 + 0.06 * i), 0.3, "silver_satin", rot=(math.pi / 2.4, 0, 0))


def _turtle_bones(k, root, c, ang, L, sink=0.35, open_=False):
    """A sea turtle's skeleton half sunk in the soil: carapace of neural plates, ribs and peripherals,
    the skull, a front flipper reaching out."""
    c = Vector(c)
    rx, ry, rz = 0.36 * L, 0.45 * L, 0.2 * L
    e = k.empty("turtle_bones", c + Vector((0, 0, -rz * sink)), parent=root)
    e.rotation_euler = (0.12, 0.0, ang)
    o = (0, 0, 0)
    if not open_:                                    # a real turtle's carapace: ribs fused into a bony dome
        M.ellipsoid(k, e, o, rx * 0.97, ry * 0.97, rz * 0.97, M.BONE, subdiv=3, name="carapace")
        for i in range(5):
            y = -0.6 + i * 0.3
            for sxx in (-1, 1):
                pts = [M.dome_point(o, rx, ry, rz, sxx * (0.06 + 0.84 * q / 4), y)[0] for q in range(5)]
                M.bone_limb(k, e, pts, 0.012 * L, 0.012 * L, n=5, name="suture")
    for i in range(6 if open_ else 0):
        y = -0.7 + i * 0.28
        for sxx in (-1, 1):
            pts = [M.dome_point(o, rx, ry, rz, sxx * (0.06 + 0.82 * q / 4), y)[0] for q in range(5)]
            M.bone_limb(k, e, pts, 0.03 * L, 0.014 * L, n=6, name="rib")
    for i in range(6):
        p, n = M.dome_point(o, rx, ry, rz, 0.0, -0.75 + i * 0.3, out=0.005)
        M.plate_on(k, e, p, n, 0.05 * L, 0.025 * L, M.BONE, segs=6, sy=1.3, name="neural")
    for i in range(18):
        a = 2 * math.pi * (i + 0.5) / 18
        p, n = M.dome_point(o, rx, ry, rz, 0.95 * math.cos(a), 0.95 * math.sin(a))
        M.plate_on(k, e, p, n, 0.05 * L, 0.02 * L, M.BONE, segs=4, spin=math.pi / 4, name="peripheral")
    M._sweep(k, e, [(0, ry * 1.0, rz * 0.2), (0, ry * 1.25, rz * 0.35), (0, ry * 1.5, rz * 0.3), (0, ry * 1.62, rz * 0.12)],
             [0.07 * L, 0.09 * L, 0.07 * L, 0.02 * L], M.BONE, n=10, name="skull")
    for sx in (-1, 1):
        a = (sx * rx * 0.8, ry * 0.45, 0.0)
        b = (sx * rx * 1.35, ry * 0.55, -0.02 * L)
        M.bone_limb(k, e, [a, b], 0.028 * L, 0.02 * L, n=6, name="humerus")
        for j in range(4):
            M.bone_limb(k, e, [b, (b[0] + sx * (0.22 + 0.05 * j) * L, b[1] - (0.05 + 0.08 * j) * L, -0.03 * L)],
                        0.012 * L, 0.006 * L, n=5, name="digit")
    for f in (-0.5, 0.4):
        M._mound(k, root, c + Vector((math.cos(ang) * rx * 1.1, math.sin(ang) * rx * 1.1, 0)) * 1.0 +
                 Vector((-math.sin(ang) * f * ry, math.cos(ang) * f * ry, 0)), 0.3 * L, 0.06 * L)


def _skeletons_myth(k, root, level):
    from .trebuchet import ground_spot
    def at(r, turn):
        q = ground_spot(r, turn)
        return Vector((q.x, q.y, 0))
    if level == 6:
        for r, turn, ang, L in ((3.3, 40, 0.4, 0.8), (3.6, 95, 2.1, 0.7), (3.4, -95, -0.8, 0.85), (3.9, 140, 1.3, 0.65),
                                (3.7, -145, 3.0, 0.75)):
            _turtle_bones(k, root, at(r, turn), ang, L)
    else:
        for r, turn, ang, L in ((3.7, 55, 0.6, 1.7), (3.8, -88, -0.5, 1.9), (4.0, 150, 2.4, 1.4), (4.1, -150, 3.4, 1.3)):
            _turtle_bones(k, root, at(r, turn), ang, L, sink=0.45, open_=(L > 1.5))
