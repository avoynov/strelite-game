"""Ракети (game id rockets): anti-air fireworks. A bundle of rockets raised to the sky on a
fork; it fires only at flyers, the rockets wobble up and burst. Front is local +Y.

Look per level (sketch v4, approved 2026-11-22):
  1  a few open paper rockets on bamboo sticks tied together with rope, resting in a raw
     timber fork; three logs and a ring of stones
  2  the same open bundle with bigger rockets; a stone drum with a tarred turntable
  3  a bigger bundle bound with chain inside an open iron cage (two bands, four riveted
     bars) on a planed oak fork with trunnions; an iron turntable on timber feet
  4  the cask: an olive steel cask full of tubes, every rocket standing proud of its
     mouth; a toothed elevation quadrant with a crank and an AA ring sight; a sandbag nest
  5  blackened steel and gold; two brass sound-locator horns and electric firing from a
     battery box; a marble octagon with a brass rail
  6  (SOP 7a, legend: the bat) a black bat, wings spread, carries the rocket pods on its
     wings: velvet black body, big ears, silver fangs and nose leaf, real wing anatomy (arm,
     thumb claw, four long fingers in silver, membranes between them, to the legs and tail).
     Four pods of three tubes ride the wings. Black stone column, silver-scale turntable.
     New (faster): a revolving reload drum of rockets beside the column.
  7  the skeleton of a giant bat (skull with long canines, ribcage, spine, arm and finger
     bones in silver-bone), a faint ghost veil of souls for the wing skin, the rockets ride on
     bone rails with soul-lit warheads, a soul in the ribs. The column is a stack of
     vertebrae, the turntable a great vertebra. New (stronger): a soul condenser in front.
Ammo pile: a wicker basket of stick rockets, a crate in straw, a leaning rack, stencilled
crates, a lacquered case of gilded rockets.

Returns (root, turret). The base is static; the fork and the bundle turn.
Firing animation: a short kick of the bundle and the next rocket gone from its place; it is
back from RELOAD_FROM. The flying rocket is the projectile (build_round).
"""
import math
import random

import bpy
from mathutils import Vector

from .. import materials_photoreal as mp
from .. import fort
from ..geo import Kit
from .trebuchet import _ball

LEVELS = (1, 2, 3, 4, 5, 6, 7)
FRAME_M = 8.0
TARGET_Z = 1.2
SPRITE_FRAME_M = 9.0
SWEEP_M = 2.0
FOOTPRINT_M = 3.0        # 2x2 tiles of 4 m
ROUND_DIRS = 32          # the flying rocket is drawn per heading
ROUND_FRAME_M = 2.0
EL = math.radians(50)    # the bundle looks up at the sky

STYLE = {
    1: dict(fork="timber_raw", fit="iron_forged", stick="bamboo", band="hemp"),
    2: dict(fork="timber_tarred", fit="iron_forged", stick="timber_raw", band="hemp"),
    3: dict(fork="timber_oak", fit="iron_black", stick="timber_raw", band="iron_black"),
    4: dict(fork="paint_olive", fit="steel_worn", cask="paint_olive", hoop="gunmetal", tube="gunmetal",
            body="paint_olive", cap="paint_red"),
    5: dict(fork="iron_black", fit="gold_trim", cask="iron_black", hoop="gold_trim", tube="gold_trim",
            body="iron_black", cap="gold_trim"),
    6: dict(fork="stone_jet", fit="silver", body="iron_black", cap="silver"),
    7: dict(fork="silver_satin", fit="gold_trim", body="b67_platinum", cap="b67_red_lacquer"),
}
# 7 is richer (user 2026-12-01): lacquered bone, obsidian for the black stone, platinum for silver
RICH = {"silver_satin": "b67_bone_pearl", "stone_jet": "obsidian", "silver": "gold_trim"}
BUNDLE = {1: (0.075, 0.85, 7), 2: (0.115, 1.15, 10), 3: (0.12, 1.25, 13)}   # rocket radius, length, count
PAPER = ["paper_red", "paper_ochre", "paper_cream", "paper_blue", "paper_red", "paper_green", "paper_ochre",
         "paper_cream", "paper_red", "paper_blue", "paper_green", "paper_ochre", "paper_red"]
CAPS = ["paper_red", "paper_ochre", "paper_blue", "paper_green"]
R_CASK = {4: 0.58, 5: 0.6}
DECK_Z = {1: 0.42, 2: 0.5, 3: 0.45, 4: 0.62, 5: 0.5, 6: 0.55, 7: 0.55}

FIRE = [(-0.07, False), (-0.05, False), (-0.03, False), (-0.015, False), (0.0, True), (0.0, True)]
FIRE_FRAMES = len(FIRE)
RELEASE_FRAME = 1
RELOAD_FROM = 5
FIRE_FPS = 12
LOOP = False
_RIG = {}

ROT_Y = (-math.pi / 2, 0, 0)         # Kit cylinder (+Z) turned to point along +Y
ROT_TY = (math.pi / 2, 0, 0)         # Kit torus (around Z) turned to ring the +Y axis


def build(style, level=1):
    k = Kit(style)
    if level == 7:
        k.remap = dict(RICH)
    s = STYLE[level]
    _RIG.clear()
    _RIG["next"] = []
    root = k.empty("rockets")
    zb = _base(k, root, level)
    _ammo(k, root, level, s)
    turret = k.empty("turret", (0, 0, 0), parent=root)
    turret["node"] = "turret"
    mp.set_reference(turret)
    zc = zb + {1: 0.85, 2: 0.95, 3: 1.0, 4: 0.95, 5: 0.95, 6: 1.15, 7: 1.15}[level]
    if level >= 6:
        _mount(k, turret, level, zb, zc)
        elev = k.empty("elevating", (0, 0, zc), parent=turret)
        elev["node"] = "elevating"
        _RIG["elev"] = elev
        front = _bat(k, elev, level)
        m = k.empty("muzzle", (0, front, 0.3), parent=elev)
        m["marker"] = "muzzle"
        elev.rotation_euler = (EL, 0, 0)
        if level == 6:
            _reload_drum(k, turret, zb, zc)
        else:
            _condenser(k, turret, zb, zc)
        set_fire_frame(0)
        return root, turret
    if level <= 3:
        rr, ln, n = BUNDLE[level]
        R = rr * (3.3 if level < 3 else 3.75)
        fx = R + 0.12
    else:
        R = R_CASK[level]
        fx = R + 0.16
    _fork(k, turret, level, s, zb, zc, fx)
    elev = k.empty("elevating", (0, 0, zc), parent=turret)
    elev["node"] = "elevating"
    _RIG["elev"] = elev
    if level <= 3:
        front = _bundle(k, elev, level, s, R, fx)
    else:
        front = _cask(k, elev, level, s, R, fx)
    m = k.empty("muzzle", (0, front, 0), parent=elev)
    m["marker"] = "muzzle"
    elev.rotation_euler = (EL, 0, 0)
    if level == 5:
        _battery(k, turret, zb, fx)
    set_fire_frame(0)
    return root, turret


def ground(level):
    from ..terrain import Patch
    return Patch(r_solid=FOOTPRINT_M, r_out=FOOTPRINT_M + 0.6, r_bare=2.4, seed=73, ragged=0.5)


# -- one rocket ----------------------------------------------------------------------------------
def _rocket(k, parent, tail, d, ln, r, body, cap, stick=None, stick_len=0.0):
    """A rocket from `tail` along unit `d`: paper body, cone nose, optional guide stick."""
    tail, d = Vector(tail), Vector(d).normalized()
    out = [k.tube("rocket_body", tail, tail + d * ln, r, body, parent=parent, segs=14, bevel=False)]
    out.append(k.tube("rocket_nose", tail + d * ln, tail + d * (ln + 0.08 + r * 1.7), r * 1.04, cap,
                      radius_end=0.004, parent=parent, segs=14, bevel=False))
    out.append(k.tube("rocket_band", tail + d * (ln * 0.12), tail + d * (ln * 0.17), r * 1.03, cap, parent=parent,
                      segs=14, bevel=False))
    if stick:
        side = d.cross(Vector((1, 0, 0)))
        side = side.normalized() if side.length > 1e-6 else Vector((0, 0, 1))
        s0 = tail + d * (ln * 0.35) - side * r * 1.1
        out.append(k.beam("rocket_stick", s0, s0 - d * stick_len, (0.022, 0.022), stick, parent=parent, bevel=False))
    return out


# -- static base ------------------------------------------------------------------------------
def _base(k, root, level):
    z = DECK_Z[level]
    if level >= 6:
        return _base_myth(k, root, level, z)
    if level == 1:                                        # three logs, a ring of stones, a pivot post
        for a in (90, 210, 330):
            r = math.radians(a)
            k.tube("foot_log", (0.15 * math.cos(r), 0.15 * math.sin(r), 0.12),
                   (1.25 * math.cos(r), 1.25 * math.sin(r), 0.1), 0.11, "log", parent=root, segs=12)
        rnd = random.Random(5)
        for i in range(10):
            a = 2 * math.pi * i / 10 + 0.15
            b = _ball(k, root, (0.82 * math.cos(a), 0.82 * math.sin(a), 0.04), 0.14, "stone", subdiv=2)
            b.scale = (rnd.uniform(1.0, 1.4), rnd.uniform(0.9, 1.2), rnd.uniform(0.5, 0.7))
            b.rotation_euler = (0, 0, rnd.uniform(0, 3))
        k.cylinder("pivot_post", 0.2, z, (0, 0, 0), "log", segs=14, parent=root)
        return z
    if level == 2:                                        # stone drum, tarred turntable
        k.cylinder("drum", 0.72, 0.4, (0, 0, 0), "stone_dressed", segs=28, parent=root)
        k.cylinder("turntable", 0.8, 0.1, (0, 0, 0.4), "timber_tarred", segs=32, parent=root)
        for i in range(6):
            a = math.pi * i / 6
            d = Vector((math.cos(a), math.sin(a), 0))
            k.box("plank_seam", (1.58, 0.015, 0.012), Vector((0, 0, 0.5)), "timber_oak", rot=(0, 0, a), parent=root,
                  bevel=False)
        return z
    if level == 3:                                        # iron turntable on a timber frame and feet
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.box("foot", (0.4, 0.4, 0.3), (sx * 0.75, sy * 0.75, 0.15), "timber_oak", parent=root, bevel=0.01)
        for sy in (-1, 1):
            k.box("frame_beam", (1.9, 0.22, 0.18), (0, sy * 0.75, 0.21), "timber_oak", parent=root, bevel=0.01)
            k.box("frame_beam", (0.22, 1.9, 0.18), (sy * 0.75, 0, 0.21), "timber_oak", parent=root, bevel=0.01)
        k.cylinder("turntable", 0.78, 0.15, (0, 0, 0.3), "iron_forged", segs=36, parent=root)
        for i in range(20):
            a = 2 * math.pi * i / 20
            k.cylinder("rivet", 0.025, 0.02, (0.7 * math.cos(a), 0.7 * math.sin(a), 0.45), "iron_forged", segs=6,
                       parent=root, bevel=False)
        return z
    if level == 4:                                        # sandbag nest, steel pedestal, traverse handwheel
        fort.sandbag_wall(k, root, 1.05, [(0, 360)], courses=3, seed=7, double_until=1)
        k.cylinder("pedestal", 0.3, 0.55, (0, 0, 0), "paint_olive_worn", segs=24, parent=root)
        k.cylinder("pedestal_cap", 0.5, 0.07, (0, 0, 0.55), "paint_olive_worn", segs=32, parent=root)
        hw = Vector((0.55, 0.2, 0.42))
        k.tube("handwheel_shaft", (0.25, 0.1, 0.42), hw, 0.02, "steel_worn", parent=root, segs=8, bevel=False)
        k.torus("handwheel", 0.16, 0.018, hw, "iron_black", rot=(0, math.pi / 2, 0), parent=root, segs=24,
                tube_segs=6)
        for i in range(4):
            a = math.pi * i / 4
            k.beam("handwheel_spoke", hw + Vector((0, 0.16 * math.cos(a), 0.16 * math.sin(a))),
                   hw - Vector((0, 0.16 * math.cos(a), 0.16 * math.sin(a))), (0.015, 0.015), "iron_black",
                   parent=root, bevel=False)
        return z
    # 5: marble octagon, brass rail, gilded azimuth ring
    k.cylinder("plinth", 1.1, 0.4, (0, 0, 0), "stone_pale", segs=8, parent=root)
    k.torus("azimuth_ring", 0.85, 0.035, (0, 0, 0.41), "gold_trim", parent=root, segs=64, tube_segs=6)
    for i in range(24):
        a = 2 * math.pi * i / 24
        d = Vector((math.cos(a), math.sin(a), 0))
        k.box("tick", (0.1, 0.025, 0.02), d * 0.96 + Vector((0, 0, 0.41)), "gold_trim", rot=(0, 0, a), parent=root,
              bevel=False)
    rail = []
    for i in range(8):
        a = math.pi / 8 + i * math.pi / 4
        p = Vector((1.0 * math.cos(a), 1.0 * math.sin(a), 0.4))
        if i in (2, 3):                                   # an opening at the back
            continue
        k.tube("rail_post", p, p + Vector((0, 0, 0.42)), 0.022, "brass", parent=root, segs=8)
        rail.append(p + Vector((0, 0, 0.42)))
    for a_, b_ in zip(rail[2:] + rail[:2], (rail[2:] + rail[:2])[1:]):
        k.tube("rail", a_, b_, 0.02, "brass", parent=root, segs=8)
    k.cylinder("turntable", 0.55, 0.1, (0, 0, 0.4), "gold_trim", segs=40, parent=root)
    return z


# -- fork ----------------------------------------------------------------------------------------
def _fork(k, t, level, s, zb, zc, fx):
    k.box("yoke", (2 * fx + 0.24, 0.4, 0.12), (0, 0, zb + 0.06), s["fork"], parent=t, bevel=0.015)
    for sx in (-1, 1):
        k.box("fork_arm", (0.15, 0.26, zc - zb + 0.12), (sx * (fx + 0.05), 0, zb + (zc - zb + 0.12) / 2), s["fork"],
              parent=t, bevel=0.015)
        k.cylinder("trunnion_cap", 0.1, 0.1, (sx * (fx + 0.13), 0, zc), s["fit"], segs=16, rot=(0, math.pi / 2, 0),
                   parent=t)


# -- L1-3: the open bundle -----------------------------------------------------------------------
def _bundle(k, e, level, s, R, fx):
    rr, ln, n = BUNDLE[level]
    offs = [(0.0, 0.0)] + [(math.cos(a), math.sin(a)) for a in [math.pi / 6 + i * math.pi / 3 for i in range(6)]]
    offs += [(1.73 * math.cos(a), 1.73 * math.sin(a)) for a in [i * math.pi / 3 for i in range(6)]]
    offs = offs[:n]
    stick_len = ln * (1.05 if level == 1 else 0.85)
    for i, (x, z) in enumerate(offs):
        tail = Vector((x * rr * 2.1, -ln / 2, z * rr * 2.1))
        parts = _rocket(k, e, tail, (0, 1, 0), ln, rr, PAPER[i % len(PAPER)], CAPS[(i + 1) % 4], s["stick"],
                        stick_len)
        if i == 0:
            _RIG["next"] += parts
    if level <= 2:                                        # rope lashings, a cradle under the bundle
        for f in (0.25, 0.7):
            k.torus("lashing", R, 0.025, (0, ln * (f - 0.5), 0), "hemp", rot=ROT_TY, parent=e, segs=32, tube_segs=6)
            k.torus("lashing", R, 0.025, (0, ln * (f - 0.5) + 0.05, 0), "hemp", rot=ROT_TY, parent=e, segs=32,
                    tube_segs=6)
        for sx in (-1, 1):
            k.box("cradle_cheek", (0.08, 0.6, 0.14), (sx * (R + 0.04), 0, -R * 0.35), s["fork"], parent=e, bevel=0.01)
        k.box("cradle_bar", (2 * R + 0.16, 0.12, 0.1), (0, -0.2, -R - 0.03), s["fork"], parent=e, bevel=0.01)
        k.box("cradle_bar", (2 * R + 0.16, 0.12, 0.1), (0, 0.2, -R - 0.03), s["fork"], parent=e, bevel=0.01)
        k.tube("pin", (-fx - 0.1, 0, 0), (fx + 0.1, 0, 0), 0.035, "iron_forged", parent=e, segs=10, bevel=False)
        return ln / 2 + 0.2
    # L3: chain wrapped twice round the bundle, an open iron cage, trunnion pins
    for f in (0.3, 0.68):
        _chain(k, e, ln * (f - 0.5), rr * 3.35)
    Rc = R
    for y in (-ln * 0.42, ln * 0.35):
        k.torus("cage_band", Rc, 0.032, (0, y, 0), "iron_black", rot=ROT_TY, parent=e, segs=40, tube_segs=6)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        d = Vector((math.cos(a), 0, math.sin(a)))
        k.beam("cage_bar", d * (Rc + 0.005) + Vector((0, -ln * 0.45, 0)), d * (Rc + 0.005) + Vector((0, ln * 0.38, 0)),
               (0.07, 0.02), "iron_black", parent=e, bevel=False)
        for y in (-ln * 0.3, 0.0, ln * 0.22):
            k.cylinder("rivet", 0.016, 0.02, d * (Rc + 0.016) + Vector((0, y, 0)), "iron_black", segs=6,
                       parent=e, bevel=False)
    for sx in (-1, 1):
        k.cylinder("cage_trunnion", 0.07, fx - Rc + 0.12, (sx * Rc, 0, 0), "iron_black", segs=12,
                   rot=(0, sx * math.pi / 2, 0), parent=e)
    return ln / 2 + 0.25


def _chain(k, e, y, r):
    n = int(2 * math.pi * r / 0.055)
    for i in range(n):
        a = 2 * math.pi * i / n
        p = Vector((r * math.cos(a), y, r * math.sin(a)))
        if i % 2:
            axis = Vector((0, 1, 0))
        else:
            axis = Vector((math.cos(a), 0, math.sin(a)))
        rot = Vector((0, 0, 1)).rotation_difference(axis).to_euler()
        k.torus("chain_link", 0.032, 0.008, p, "iron_black", rot=rot, parent=e, segs=10, tube_segs=4)


# -- L4-5: the cask ------------------------------------------------------------------------------
def _cask(k, e, level, s, R, fx):
    half = 0.72
    prof = []
    for i in range(9):
        f = i / 8
        prof.append((-half + 2 * half * f, R * (0.86 + 0.14 * math.sin(math.pi * f))))
    prof += [(half, R * 0.8), (half - 0.03, R * 0.8)]
    k.lathe("cask", prof, s["cask"], segs=40, parent=e)
    hoops = (0.08, 0.92) if level == 4 else (0.1, 0.5, 0.9)
    for f in hoops:
        k.torus("hoop", R * (0.86 + 0.14 * math.sin(math.pi * f)) + 0.012, 0.024, (0, -half + 2 * half * f, 0),
                s["hoop"], rot=ROT_TY, parent=e, segs=44, tube_segs=6)
    Rf = R * 0.8
    k.cylinder("face", Rf, 0.02, (0, half - 0.03, 0), "iron_black", segs=40, rot=ROT_Y, parent=e, bevel=False)
    rt = 0.075 if level == 4 else 0.072
    tubes = []
    for j in range(-4, 5):
        for i in range(-5, 6):
            x = (i + 0.5 * (j % 2)) * rt * 2.15
            z = j * rt * 1.86
            if x * x + z * z <= (Rf - rt * 1.05) ** 2:
                tubes.append((x, z))
    for n_, (x, z) in enumerate(tubes):
        k.cylinder("tube_mouth", rt, 0.05, (x, half - 0.02, z), s["tube"], segs=12, rot=ROT_Y, parent=e, bevel=False)
        stand = 0.2 + 0.06 * ((n_ * 5) % 3)
        parts = _rocket(k, e, (x, half - 0.25, z), (0, 1, 0), stand + 0.25, rt * 0.62, s["body"], s["cap"])
        if (x, z) == min(tubes, key=lambda q: q[0] ** 2 + q[1] ** 2):
            _RIG["next"] += parts
    k.torus("face_rim", Rf, 0.03, (0, half, 0), s["hoop"], rot=ROT_TY, parent=e, segs=40, tube_segs=6)
    for sx in (-1, 1):
        k.cylinder("cask_trunnion", 0.08, fx - R + 0.14, (sx * (R - 0.02), 0, 0), s["fit"], segs=14,
                   rot=(0, sx * math.pi / 2, 0), parent=e)
    # toothed elevation quadrant with a pinion and a crank on the near side
    qx = fx + 0.15
    teeth = []
    for i in range(13):
        a = math.radians(200 + i * 10)
        teeth.append(Vector((qx, 0.55 * math.cos(a), 0.55 * math.sin(a))))
    for a_, b_ in zip(teeth, teeth[1:]):
        k.beam("quadrant", a_, b_, (0.04, 0.05), s["fit"] if level == 5 else "steel_worn", parent=e, bevel=False)
    for p in teeth:
        k.beam("quadrant_tooth", p, p * 1.0 + Vector((0, p.y * 0.12, p.z * 0.12)), (0.035, 0.03), "steel_worn",
               parent=e, bevel=False)
    k.beam("quadrant_spoke", Vector((qx, 0, 0)), teeth[0], (0.04, 0.04), "steel_worn", parent=e, bevel=False)
    k.beam("quadrant_spoke", Vector((qx, 0, 0)), teeth[-1], (0.04, 0.04), "steel_worn", parent=e, bevel=False)
    pin = Vector((qx + 0.02, 0.66 * math.cos(math.radians(250)), 0.66 * math.sin(math.radians(250))))
    k.cylinder("pinion", 0.09, 0.05, pin, "steel_worn", segs=14, rot=(0, math.pi / 2, 0), parent=e)
    k.beam("crank_arm", pin + Vector((0.06, 0, 0)), pin + Vector((0.06, 0.14, -0.12)), (0.03, 0.03), "iron_black",
           parent=e, bevel=False)
    k.tube("crank_handle", pin + Vector((0.06, 0.14, -0.12)), pin + Vector((0.2, 0.14, -0.12)), 0.022, "timber_oak",
           parent=e, segs=8, bevel=False)
    if level == 4:                                        # AA ring sight on a stalk off the far side
        st0 = Vector((-R - 0.02, 0.1, R * 0.55))
        sc = Vector((-R - 0.18, 0.45, R * 0.55 + 0.22))
        k.tube("sight_stalk", st0, sc - Vector((0, 0.02, 0)), 0.015, "iron_black", parent=e, segs=6, bevel=False)
        for rr_ in (0.08, 0.16, 0.24):
            k.torus("ring_sight", rr_, 0.006, sc, "iron_black", rot=ROT_TY, parent=e, segs=28, tube_segs=4)
        k.beam("sight_cross", sc - Vector((0.24, 0, 0)), sc + Vector((0.24, 0, 0)), (0.008, 0.008), "iron_black",
               parent=e, bevel=False)
        k.beam("sight_cross", sc - Vector((0, 0, 0.24)), sc + Vector((0, 0, 0.24)), (0.008, 0.008), "iron_black",
               parent=e, bevel=False)
        k.tube("sight_bead", Vector((-R * 0.95, half - 0.05, R * 0.3)), Vector((-R * 0.95, half - 0.05, R * 0.3 + 0.12)),
               0.01, "iron_black", parent=e, segs=6, bevel=False)
    if level == 5:                                        # paired brass sound-locator horns
        for sx in (-1, 1):
            h0 = Vector((sx * (R + 0.6), -0.4, 0.05))
            k.beam("horn_arm", Vector((sx * (fx + 0.12), 0, 0)), h0 + Vector((0, 0.05, 0)), (0.05, 0.05), "iron_black",
                   parent=e, bevel=False)
            prof = [(0.0, 0.05), (0.2, 0.07), (0.38, 0.12), (0.5, 0.2), (0.55, 0.25), (0.55, 0.23), (0.48, 0.17),
                    (0.3, 0.08), (0.05, 0.035)]
            k.lathe("horn", prof, "brass", segs=28, loc=h0, parent=e)
            k.torus("horn_rim", 0.25, 0.015, h0 + Vector((0, 0.55, 0)), "gold_trim", rot=ROT_TY, parent=e, segs=28,
                    tube_segs=4)
        k.hose("firing_cable", [(0.1, -half - 0.02, -0.1), (0.3, -half - 0.25, -0.35), (0.5, -half - 0.1, -0.7)],
               0.018, "rubber", parent=e)
    return half + 0.45


def _battery(k, t, zb, fx):
    p = Vector((0.0, -0.75, zb + 0.12))
    k.box("battery_box", (0.45, 0.35, 0.32), p + Vector((0, 0, 0.16)), "iron_black", parent=t, bevel=0.015)
    for i in range(2):
        k.cylinder("terminal", 0.035, 0.06, p + Vector((-0.1 + 0.2 * i, 0, 0.32)), "gold_trim", segs=10, parent=t,
                   bevel=False)
    k.box("battery_shelf", (0.6, 0.5, 0.06), p + Vector((0, 0, -0.03)), "iron_black", parent=t, bevel=0.01)
    k.beam("battery_strut", p + Vector((0, 0.2, 0)), Vector((0, -0.18, zb + 0.06)), (0.06, 0.06), "iron_black",
           parent=t, bevel=False)


# -- ammo pile --------------------------------------------------------------------------------
def _ammo(k, root, level, s):
    g = Vector((1.55, 1.2, 0))
    if level >= 6:
        return _ammo_myth(k, root, level, g)
    up = Vector((0, 0, 1))
    if level == 1:                                        # wicker basket of stick rockets
        k.cylinder("basket", 0.3, 0.42, g, "wicker", segs=20, parent=root, radius_top=0.33)
        for i in range(6):
            a = 2 * math.pi * i / 6
            d = Vector((0.12 * math.cos(a), 0.12 * math.sin(a), 1)).normalized()
            _rocket(k, root, g + Vector((0.12 * math.cos(a), 0.12 * math.sin(a), 0.62)), d, 0.32, 0.04,
                    PAPER[i], CAPS[i % 4], "bamboo", 0.55)
    elif level == 2:                                      # crate of rockets in straw
        k.box("rocket_crate", (0.85, 0.6, 0.36), g + Vector((0, 0, 0.18)), "timber_raw", parent=root, bevel=0.01)
        k.box("straw", (0.78, 0.52, 0.05), g + Vector((0, 0, 0.36)), "hemp", parent=root, bevel=0.01)
        for i in range(4):
            _rocket(k, root, g + Vector((-0.3, -0.18 + 0.12 * i, 0.43)), (1, 0.1, 0.05), 0.4, 0.055, PAPER[i],
                    CAPS[i % 4])
    elif level == 3:                                      # A-frame rack, rockets leaning
        for y in (-0.3, 0.3):
            k.beam("rack_leg", g + Vector((-0.3, y, 0)), g + Vector((0, y, 0.8)), (0.06, 0.06), "timber_oak",
                   parent=root, bevel=False)
            k.beam("rack_leg", g + Vector((0.3, y, 0)), g + Vector((0, y, 0.8)), (0.06, 0.06), "timber_oak",
                   parent=root, bevel=False)
        k.beam("rack_top", g + Vector((0, -0.36, 0.8)), g + Vector((0, 0.36, 0.8)), (0.06, 0.06), "timber_oak",
               parent=root, bevel=False)
        for i in range(5):
            _rocket(k, root, g + Vector((-0.42, -0.25 + 0.12 * i, 0.03)), (0.38, 0, 1), 0.6, 0.06, PAPER[i],
                    "copper")
    elif level == 4:                                      # stencilled crates, one open with rockets
        k.box("crate", (0.75, 0.45, 0.32), g + Vector((0, 0, 0.16)), "paint_crate", parent=root, bevel=0.01)
        k.box("crate", (0.75, 0.45, 0.32), g + Vector((0.05, 0.05, 0.48)), "paint_crate", parent=root, bevel=0.01)
        k.box("crate_stripe", (0.6, 0.005, 0.05), g + Vector((0.05, 0.28, 0.55)), "paint_white", parent=root,
              bevel=False)
        o = g + Vector((-0.2, -0.75, 0))
        k.box("crate_open", (0.75, 0.45, 0.25), o + Vector((0, 0, 0.125)), "paint_crate", parent=root, bevel=0.01)
        for i in range(4):
            _rocket(k, root, o + Vector((-0.28 + 0.17 * i, -0.2, 0.27)), (0.05, 1, 0.08), 0.32, 0.045, "paint_olive",
                    "paint_red")
    else:                                                 # lacquered case, gilded rockets standing
        k.box("rocket_case", (0.85, 0.5, 0.3), g + Vector((0, 0, 0.15)), "timber_varnish", parent=root, bevel=0.015)
        k.box("case_trim", (0.89, 0.54, 0.03), g + Vector((0, 0, 0.315)), "gold_trim", parent=root, bevel=0.005)
        for i in range(5):
            _rocket(k, root, g + Vector((-0.3 + 0.15 * i, 0.05 * (i % 2), 0.33)), up, 0.45, 0.045, "iron_black",
                    "gold_trim")


# -- round and animation ---------------------------------------------------------------------------
def build_round(k, parent, level):
    """The flying rocket of this level, centred on `parent`, pointing along +Y."""
    s = STYLE[level]
    if level <= 3:
        rr, ln, _ = BUNDLE[level]
        _rocket(k, parent, (0, -ln / 2, 0), (0, 1, 0), ln, rr, PAPER[0], CAPS[1], s["stick"],
                ln * (1.05 if level == 1 else 0.85))
    else:
        _rocket(k, parent, (0, -0.25, 0), (0, 1, 0), 0.5, 0.045, s["body"], s["cap"])


def key_fire_animation(scene):
    prefs = bpy.context.preferences.edit
    old = prefs.keyframe_new_interpolation_type
    prefs.keyframe_new_interpolation_type = "CONSTANT"
    for f in range(FIRE_FRAMES + 1):
        set_fire_frame(f)
        _RIG["elev"].keyframe_insert("location", frame=f)
        for o in _RIG["next"]:
            o.keyframe_insert("hide_render", frame=f)
    prefs.keyframe_new_interpolation_type = old
    scene.frame_set(0)


def set_fire_frame(f, scene=None):
    e = _RIG["elev"]
    if scene is not None and e.animation_data is not None:
        scene.frame_set(f)
    else:
        kick, shown = (0.0, True) if f == 0 else FIRE[f - 1]
        z0 = e.location.z
        d = Vector((0, math.cos(EL), math.sin(EL)))
        e.location = Vector((0, 0, _RIG.setdefault("z0", z0))) + d * kick
        for o in _RIG["next"]:
            o.hide_render = not shown
    bpy.context.view_layer.update()


# =================================================================================================
# levels 6-7 (SOP 7a): the bat. Elevating space: the bat flies toward +Y, its back is +Z.
def _J(sx):
    """Joints of one side (sx = 1 right, -1 left) of a bat with a 5 m span, in bat units."""
    def P(x, y, z):
        return Vector((sx * x, y, z))
    W = P(1.30, 0.40, 0.16)
    return dict(
        S=P(0.22, 0.36, 0.12), E=P(0.68, 0.02, 0.14), W=W,
        thumb=[W, P(1.36, 0.55, 0.18), P(1.41, 0.63, 0.12)],
        digits=[[W, P(1.78, 0.60, 0.17), P(1.92, 0.63, 0.17)],                                   # II
                [W, P(1.95, 0.52, 0.17), P(2.25, 0.36, 0.16), P(2.45, 0.13, 0.15), P(2.52, -0.02, 0.15)],  # III
                [W, P(1.85, 0.08, 0.17), P(2.05, -0.22, 0.16), P(2.12, -0.45, 0.15)],             # IV
                [W, P(1.52, -0.22, 0.17), P(1.56, -0.5, 0.16), P(1.5, -0.7, 0.15)]],              # V
        H=P(0.14, -0.42, 0.08), K=P(0.42, -0.62, 0.06), A=P(0.5, -0.9, 0.04),
        toe=P(0.5, -1.03, 0.03), calcar=P(0.27, -1.04, 0.05), sx=sx)


TAIL = [Vector((0, -0.44, 0.09)), Vector((0, -0.78, 0.07)), Vector((0, -1.1, 0.06))]
POD_X = (0.62, 1.02)


class _X:
    """A placement of the bat: origin, side/forward/up axes and scale (bat units -> metres)."""
    def __init__(self, o=(0, 0, 0), sd=(1, 0, 0), fw=(0, 1, 0), up=(0, 0, 1), s=1.0):
        self.o, self.sd, self.fw, self.up, self.s = Vector(o), Vector(sd), Vector(fw), Vector(up), s

    def __call__(self, p):
        p = Vector(p)
        return self.o + (self.sd * p.x + self.fw * p.y + self.up * p.z) * self.s

    def v(self, d):
        d = Vector(d)
        return self.sd * d.x + self.fw * d.y + self.up * d.z

    @property
    def axes(self):
        return (self.sd, self.fw, self.up)


def _resample(chain, n):
    pts = [Vector(p) for p in chain]
    acc = [0.0]
    for a, b in zip(pts, pts[1:]):
        acc.append(acc[-1] + (b - a).length)
    out = []
    j = 0
    for i in range(n + 1):
        d = acc[-1] * i / n
        while j < len(pts) - 2 and acc[j + 1] < d:
            j += 1
        seg = acc[j + 1] - acc[j]
        t = 0.0 if seg < 1e-9 else (d - acc[j]) / seg
        out.append(pts[j].lerp(pts[j + 1], min(1.0, max(0.0, t))))
    return out


def _membrane(k, parent, A, B, pull, sag, mat, droop=0.035, rows=12, cols=8, thick=0.012, name="membrane"):
    """Wing skin stretched between two bone chains A and B (both run from the root out to the
    trailing edge); the trailing edge between their ends is scalloped in toward `pull`, the skin
    droops under the bones."""
    import bmesh
    a, b = _resample(A, rows), _resample(B, rows)
    pull = Vector(pull)
    v = []
    for r in range(rows + 1):
        t = r / rows
        for c in range(cols + 1):
            u = c / cols
            w = math.sin(math.pi * u)
            p = a[r].lerp(b[r], u)
            if sag:
                p = p + (pull - p).normalized() * sag * w * t ** 3
            p = p - Vector((0, 0, droop * w * math.sin(math.pi * min(1.0, t * 1.15))))
            v.append(tuple(p))
    f = [(r * (cols + 1) + c, r * (cols + 1) + c + 1, (r + 1) * (cols + 1) + c + 1, (r + 1) * (cols + 1) + c)
         for r in range(rows) for c in range(cols)]
    obj = k.mesh(name, v, f)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    for p in obj.data.polygons:
        p.use_smooth = True
    mod = obj.modifiers.new("skin", "SOLIDIFY")
    mod.thickness = thick
    mod.offset = 0.0
    return k._finish(obj, mat, bevel=False, parent=parent)


def _wing_skins(k, e, J, mat, droop=0.035):
    """Chiropatagium between the fingers, plagiopatagium from the fifth finger to the leg,
    propatagium in front of the arm, uropatagium from the leg to the tail."""
    sx = J["sx"]
    d2, d3, d4, d5 = J["digits"]
    W = J["W"]
    _membrane(k, e, d2, d3, W, 0.05, mat, droop * 0.5, rows=8, cols=4)
    _membrane(k, e, d3, d4, W, 0.16, mat, droop)
    _membrane(k, e, d4, d5, W, 0.12, mat, droop)
    _membrane(k, e, [J["S"], J["E"], W] + d5[1:], [J["S"], Vector((sx * 0.2, 0.05, 0.1)), J["H"], J["K"], J["A"]],
              Vector((sx * 0.85, -0.3, 0.1)), 0.14, mat, droop * 1.3, rows=16, cols=8)
    _membrane(k, e, [J["S"], Vector((sx * 0.76, 0.38, 0.15)), W], [J["S"], J["E"], W], W, 0.0, mat, droop * 0.4,
              rows=8, cols=3)
    _membrane(k, e, [J["H"], J["K"], J["A"], J["calcar"]], TAIL, Vector((0, -0.55, 0.06)), 0.1, mat, droop * 0.6,
              rows=10, cols=5)


def _finger_bones(k, parent, X, chain, r0, mat, knuckle_mat=None):
    """A finger: metacarpal then phalanges, each thinner, knuckles at the joints."""
    from .giant import shaft, ellipsoid
    r = r0
    pts = [X(p) for p in chain]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        rr = r * X.s
        shaft(k, parent, a, b, [rr * 1.25, rr * 0.85, rr * 0.8, rr * 0.9, rr * 1.15], mat, "phalanx", n=8)
        if i:
            ellipsoid(k, parent, a, X.axes, (rr * 1.45,) * 3, knuckle_mat or mat, "knuckle", subdiv=2)
        r *= 0.78


def _bat_skull(k, parent, X, mat, eye_mat=None, teeth="ivory"):
    """A bat's skull (Vampyrum-like): round braincase with a sagittal crest, a short rostrum,
    zygomatic arches, big orbits, long canines over cusped cheek teeth, the lower jaw with its
    coronoid processes, slightly open."""
    from .giant import ellipsoid
    from .harpoon import _sweep
    s = X.s
    ellipsoid(k, parent, X((0, 0.56, 0.2)), X.axes, (0.12 * s, 0.14 * s, 0.1 * s), mat, "braincase")
    _sweep(k, parent, [X((0, 0.45, 0.27)), X((0, 0.56, 0.31)), X((0, 0.65, 0.28))], [0.012 * s, 0.016 * s, 0.01 * s],
           mat, None, None, n=8, name="sagittal_crest")
    _sweep(k, parent, [X((0, 0.63, 0.2)), X((0, 0.75, 0.165)), X((0, 0.86, 0.13))], [0.075 * s, 0.06 * s, 0.04 * s],
           mat, [(1.25, 0.8)] * 3, None, n=14, name="rostrum")
    for sg in (1, -1):
        _sweep(k, parent, [X((sg * 0.06, 0.8, 0.14)), X((sg * 0.115, 0.72, 0.15)), X((sg * 0.1, 0.62, 0.17))],
               [0.014 * s] * 3, mat, None, None, n=8, name="zygomatic_arch")
        o = X((sg * 0.068, 0.715, 0.205))
        ellipsoid(k, parent, o, X.axes, (0.034 * s, 0.032 * s, 0.03 * s), "bore", "orbit", subdiv=2)
        if eye_mat:
            _ball(k, parent, X((sg * 0.08, 0.72, 0.21)), 0.016 * s, eye_mat, subdiv=2)
        k.tube("canine", X((sg * 0.033, 0.85, 0.11)), X((sg * 0.037, 0.875, 0.015)), 0.016 * s, teeth,
               radius_end=0.0, parent=parent, segs=8, bevel=False)
        for i in range(4):                               # cheek teeth
            p = X((sg * (0.05 + 0.008 * i), 0.81 - 0.035 * i, 0.105))
            k.tube("cheek_tooth", p, p - X.v((0, 0, 0.03 * s)), 0.011 * s, teeth, radius_end=0.003 * s,
                   parent=parent, segs=6, bevel=False)
        k.tube("lower_canine", X((sg * 0.03, 0.82, 0.05)), X((sg * 0.03, 0.835, 0.13)), 0.013 * s, teeth,
               radius_end=0.0, parent=parent, segs=8, bevel=False)
        _sweep(k, parent, [X((sg * 0.07, 0.6, 0.05)), X((sg * 0.075, 0.62, 0.1)), X((sg * 0.08, 0.64, 0.13))],
               [0.014 * s, 0.011 * s, 0.006 * s], mat, None, None, n=8, name="coronoid")
    jaw = [X((0.07, 0.58, 0.05)), X((0.06, 0.7, 0.04)), X((0.035, 0.82, 0.04)), X((0, 0.85, 0.04)),
           X((-0.035, 0.82, 0.04)), X((-0.06, 0.7, 0.04)), X((-0.07, 0.58, 0.05))]
    _sweep(k, parent, jaw, [0.018 * s] * 7, mat, [(0.7, 1.4)] * 7, None, n=10, name="mandible")


def _bat_skeleton(k, parent, X, mat="silver_satin", eye_mat=None, soul=None, legs=True):
    """A bat's skeleton laid out in flight: skull, neck, thorax (ribs, keeled sternum), lumbar
    spine, pelvis, tail; collarbones and shoulder blades; humerus, radius and ulna, carpals, the
    clawed thumb and four long fingers; femur, tibia, the clawed feet and the calcar spur."""
    from .giant import ellipsoid, vertebra, ribcage, humerus, forearm_bones, femur, tibia_fibula, shaft
    from .harpoon import _sweep
    s = X.s
    _bat_skull(k, parent, X, mat, eye_mat)
    for i in range(3):
        vertebra(k, parent, X((0, 0.46 - 0.035 * i, 0.165)), X.fw, X.up, 0.042 * s, mat, process=0.5)
    cav = ribcage(k, parent, X((0, 0.36, 0.17)), -X.fw, -X.up, 0.42 * s, mat)
    if soul:
        _ball(k, parent, cav, 0.085 * s, soul, subdiv=3)
    for i in range(5):
        vertebra(k, parent, X((0, -0.07 - 0.065 * i, 0.16 - 0.004 * i)), X.fw, X.up, 0.05 * s, mat, process=0.6)
    for i in range(9):                                    # tail
        p = _resample(TAIL, 8)[i]
        ellipsoid(k, parent, X(p), X.axes, (0.016 * s * (1 - i / 14), 0.03 * s, 0.016 * s * (1 - i / 14)), mat,
                  "caudal", subdiv=2)
    for sx in (1, -1):
        J = _J(sx)
        _sweep(k, parent, [X((0, -0.36, 0.15)), X((sx * 0.08, -0.38, 0.13)), X(J["H"])], [0.02 * s, 0.018 * s, 0.02 * s],
               mat, [(1.5, 0.7)] * 3, None, n=8, name="ilium")
        _sweep(k, parent, [X(J["H"]), X((sx * 0.08, -0.5, 0.06)), X((sx * 0.02, -0.46, 0.04))],
               [0.016 * s, 0.013 * s, 0.012 * s], mat, None, None, n=8, name="ischium")
        _sweep(k, parent, [X((sx * 0.02, 0.3, 0.0)), X((sx * 0.12, 0.33, 0.06)), X(J["S"])],
               [0.014 * s, 0.013 * s, 0.016 * s], mat, None, None, n=8, name="clavicle")
        ellipsoid(k, parent, X((sx * 0.14, 0.24, 0.24)), (X.v((1, 0.2, 0)).normalized(), X.v((-0.2, 1, 0)).normalized(),
                  X.up), (0.07 * s, 0.11 * s, 0.012 * s), mat, "scapula", subdiv=2)
        humerus(k, parent, X(J["S"]), X(J["E"]), X.up, mat)
        forearm_bones(k, parent, X(J["E"]), X(J["W"]), X.fw, mat)
        ellipsoid(k, parent, X(J["W"]), X.axes, (0.045 * s, 0.04 * s, 0.03 * s), mat, "carpals", subdiv=2)
        _finger_bones(k, parent, X, J["thumb"][:2], 0.022, mat)
        k.tube("thumb_claw", X(J["thumb"][1]), X(J["thumb"][2]), 0.02 * s, mat, radius_end=0.0, parent=parent,
               segs=8, bevel=False)
        for chain in J["digits"]:
            _finger_bones(k, parent, X, chain, 0.026, mat)
        if not legs:
            continue
        femur(k, parent, X(J["H"]), X(J["K"]), X.v((-sx, 0, 0)), mat)
        tibia_fibula(k, parent, X(J["K"]), X(J["A"]), X.v((sx, 0, 0)), mat)
        shaft(k, parent, X(J["A"]), X(J["calcar"]), [0.012 * s, 0.008 * s, 0.004 * s], mat, "calcar", n=6)
        for i in range(5):                                # toes with hooked claws
            a = J["A"] + Vector((sx * (-0.04 + 0.02 * i), -0.08, -0.01))
            b = a + Vector((0, -0.06, -0.03))
            k.tube("toe", X(J["A"]), X(a), 0.01 * s, mat, parent=parent, segs=6, bevel=False)
            k.tube("toe_claw", X(a), X(b), 0.009 * s, mat, radius_end=0.0, parent=parent, segs=6, bevel=False)
    return cav


def _bat_flesh(k, e):
    """6: the living bat, velvet black with silver: big ears, nose leaf, fangs, glowing eyes,
    the arm in fur, the fingers silver through the black skin, silver claws."""
    from .giant import ellipsoid, frame
    from .harpoon import _sweep
    X = _X()
    fur, sv = "b67_fur", "silver"
    ellipsoid(k, e, (0, 0.02, 0.14), X.axes, (0.24, 0.48, 0.2), fur, "body")
    ellipsoid(k, e, (0, 0.38, 0.16), X.axes, (0.2, 0.16, 0.17), fur, "neck_ruff")
    ellipsoid(k, e, (0, 0.58, 0.2), X.axes, (0.16, 0.18, 0.14), fur, "head")
    ellipsoid(k, e, (0, 0.75, 0.16), X.axes, (0.085, 0.13, 0.075), fur, "snout")
    lf = Vector((0, 0.25, 1)).normalized()
    ellipsoid(k, e, (0, 0.84, 0.25), (Vector((1, 0, 0)), lf, lf.cross(Vector((1, 0, 0)))), (0.045, 0.075, 0.012), sv,
              "nose_leaf", subdiv=2)
    ellipsoid(k, e, (0, 0.84, 0.09), X.axes, (0.05, 0.04, 0.03), "flesh_dark", "mouth", subdiv=2)
    for sx in (1, -1):
        a = Vector((sx * 0.32, 0.3, 1)).normalized()
        sd, d, up = frame(a, Vector((0, 1, 0)))
        base = Vector((sx * 0.1, 0.55, 0.28))
        ellipsoid(k, e, base + a * 0.2, (up, a, sd), (0.115, 0.22, 0.022), fur, "ear")
        k.tube("ear_vein", base + a * 0.04 + up * 0.03, base + a * 0.38 + up * 0.012, 0.009, sv, radius_end=0.003,
               parent=e, segs=6, bevel=False)
        _ball(k, e, (sx * 0.08, 0.715, 0.23), 0.024, "lamp_glow", subdiv=2)
        k.tube("fang", (sx * 0.033, 0.85, 0.12), (sx * 0.037, 0.875, 0.035), 0.016, sv, radius_end=0.0, parent=e,
               segs=8, bevel=False)
        k.tube("fang_low", (sx * 0.03, 0.83, 0.06), (sx * 0.03, 0.845, 0.125), 0.012, sv, radius_end=0.0, parent=e,
               segs=8, bevel=False)
        J = _J(sx)
        _sweep(k, e, [J["S"], J["S"].lerp(J["E"], 0.5) + Vector((0, 0, 0.02)), J["E"]], [0.085, 0.06, 0.05], fur,
               None, None, n=12, name="upper_arm")
        _sweep(k, e, [J["E"], J["E"].lerp(J["W"], 0.5), J["W"]], [0.05, 0.038, 0.042], fur, None, None, n=12,
               name="forearm")
        _ball(k, e, J["W"], 0.05, sv, subdiv=2)
        _finger_bones(k, e, X, J["thumb"][:2], 0.022, fur)
        k.tube("thumb_claw", J["thumb"][1], J["thumb"][2], 0.022, sv, radius_end=0.0, parent=e, segs=8, bevel=False)
        for chain in J["digits"]:
            _finger_bones(k, e, X, chain, 0.024, sv)
        _sweep(k, e, [J["H"], J["K"], J["A"]], [0.055, 0.035, 0.028], fur, None, None, n=10, name="leg")
        for i in range(5):
            a_ = J["A"] + Vector((sx * (-0.04 + 0.02 * i), -0.08, -0.01))
            k.tube("toe_claw", a_, a_ + Vector((0, -0.06, -0.03)), 0.01, sv, radius_end=0.0, parent=e, segs=6,
                   bevel=False)
        _wing_skins(k, e, J, "b67_membrane")
    _sweep(k, e, TAIL, [0.03, 0.02, 0.008], fur, None, None, n=8, name="tail")


def _pods(k, e, level):
    """The rockets ride the wings: 6, pods of three black tubes with silver bands strapped to the
    arm; 7, open bone rails, each with two rockets whose warheads glow with souls."""
    first = True
    for sx in (1, -1):
        for px in POD_X:
            x = sx * px
            J = _J(sx)
            # the arm's y under this pod (the strap goes down to it)
            a, b = (J["S"], J["E"]) if px < 0.68 else (J["E"], J["W"])
            yb = a.y + (b.y - a.y) * (x - a.x) / (b.x - a.x)
            if level == 6:
                for dx, dz in ((-0.065, 0.0), (0.065, 0.0), (0.0, 0.112)):
                    c0 = Vector((x + dx, -0.32, 0.29 + dz))
                    k.tube("pod_tube", c0, c0 + Vector((0, 0.94, 0)), 0.062, "iron_black", parent=e, segs=14)
                    k.tube("pod_mouth", c0 + Vector((0, 0.9, 0)), c0 + Vector((0, 0.95, 0)), 0.068, "silver",
                           parent=e, segs=14, bevel=False)
                    parts = [k.tube("rocket_nose", c0 + Vector((0, 0.94, 0)), c0 + Vector((0, 1.08, 0)), 0.048,
                                    "silver", radius_end=0.004, parent=e, segs=12, bevel=False)]
                    if first:
                        _RIG["next"] += parts
                        first = False
                for y in (-0.22, 0.2, 0.5):
                    k.torus("pod_band", 0.15, 0.016, (x, y, 0.33), "silver", rot=ROT_TY, parent=e, segs=24,
                            tube_segs=5)
                k.beam("pod_strap", Vector((x, yb, 0.27)), Vector((x, yb, 0.13)), (0.05, 0.03), "silver", parent=e,
                       bevel=False)
            else:
                from .giant import shaft, ellipsoid
                shaft(k, e, (x, -0.36, 0.22), (x, 0.72, 0.22), [0.03, 0.036, 0.032, 0.036, 0.03], "b67_gold_mirror",
                      "bone_rail", n=10)
                for y in (-0.22, 0.25):
                    k.torus("rail_ring", 0.13, 0.022, (x, y, 0.3), "gold_trim", rot=ROT_TY, parent=e, segs=24,
                            tube_segs=6)
                k.beam("rail_strap", Vector((x, yb, 0.22)), Vector((x, yb, 0.13)), (0.045, 0.03), "b67_gold_mirror",
                       parent=e, bevel=False)
                for dx in (-0.06, 0.06):
                    parts = _rocket(k, e, (x + dx, -0.3, 0.32), (0, 1, 0), 0.82, 0.05, "b67_platinum", "b67_red_lacquer")
                    if first:
                        _RIG["next"] += parts
                        first = False


def _bat(k, e, level):
    if level == 6:
        _bat_flesh(k, e)
    else:
        _bat_skeleton(k, e, _X(), "b67_gold_mirror", "soul_smoke", "soul_core")   # 7: golden bones (user 2026-12-01)
        for sx in (1, -1):
            _wing_skins(k, e, _J(sx), "b67_soul_veil", droop=0.03)
    _pods(k, e, level)
    return 1.0


def _mount(k, t, level, zb, zc):
    """6: a black stone column with silver bands; 7: a column of stacked vertebrae. A silver
    clevis at the top holds the pin the bat turns on."""
    from .giant import vertebra
    k.box("yoke", (0.6, 0.6, 0.08), (0, 0, zb + 0.04), "iron_black", parent=t,
          bevel=0.015)
    if level >= 6:
        k.cylinder("column", 0.2, zc - zb - 0.22, (0, 0, zb + 0.08), "stone_jet", segs=28, radius_top=0.14, parent=t)
        for z in (zb + 0.2, zc - 0.32):
            k.torus("column_band", 0.2 - (z - zb) * 0.05, 0.02, (0, 0, z), "silver" if level == 6 else "gold_trim", parent=t, segs=28, tube_segs=5)
    else:
        n = 5
        for i in range(n):
            z = zb + 0.17 + i * (zc - zb - 0.38) / (n - 1)
            vertebra(k, t, (0, 0, z), (0, 0, 1), (0, -1, 0), 0.24 - 0.012 * i, "silver_satin", process=0.7)
    m = "silver" if level == 6 else "gold_trim"
    k.cylinder("clevis_foot", 0.17, 0.08, (0, 0, zc - 0.22), m, segs=24, parent=t)
    for sx in (-1, 1):
        k.box("clevis_cheek", (0.05, 0.2, 0.3), (sx * 0.15, 0, zc - 0.06), m, parent=t, bevel=0.01)
    k.tube("pin", (-0.2, 0, zc), (0.2, 0, zc), 0.045, m, parent=t, segs=12)


def _reload_drum(k, t, zb, zc):
    """6 (faster): a revolving drum of six rockets on a post beside the column; a silver feed
    arm takes the next one up to the pods."""
    from .harpoon import _rope
    c = Vector((-0.7, -0.15, zb + 0.36))
    L, R = 0.5, 0.24
    k.tube("drum_post", Vector((c.x, c.y, zb)), c - Vector((0, 0, R)), 0.05, "iron_black", parent=t, segs=10)
    k.box("drum_bracket", (0.62, 0.14, 0.08), (c.x / 2, c.y, zb + 0.04), "iron_black", parent=t, bevel=0.01)
    for dy in (-L / 2, L / 2):
        k.tube("drum_disc", c + Vector((0, dy - 0.02, 0)), c + Vector((0, dy + 0.02, 0)), R, "iron_black", parent=t,
               segs=28)
        k.torus("drum_trim", R, 0.014, c + Vector((0, dy, 0)), "silver", rot=ROT_TY, parent=t, segs=28, tube_segs=4)
    k.tube("drum_axle", c - Vector((0, L / 2 + 0.1, 0)), c + Vector((0, L / 2 + 0.06, 0)), 0.03, "silver", parent=t,
           segs=8)
    k.tube("drum_ratchet", c - Vector((0, L / 2 + 0.08, 0)), c - Vector((0, L / 2 + 0.04, 0)), 0.15, "silver",
           parent=t, segs=16)
    for j in range(6):
        b = 2 * math.pi * j / 6
        p = c + Vector((0.15 * math.cos(b), 0, 0.15 * math.sin(b)))
        _rocket(k, t, p - Vector((0, L / 2 + 0.02, 0)), (0, 1, 0), L + 0.04, 0.045, "iron_black", "silver")
    _rope(k, t, [c + Vector((0.1, L / 2, 0.15)), c + Vector((0.25, L / 2 + 0.1, 0.4)),
                 Vector((-0.18, 0.12, zc - 0.12))], 0.022, "silver", "feed_arm")


def _condenser(k, t, zb, zc):
    """7 (stronger): the soul condenser in front of the column: a glass column of souls in a
    copper coil, bellows at its foot, a copper pipe up into the bat's chest."""
    from .harpoon import _rope
    b = Vector((0.0, 0.72, zb))
    hgt = 0.95
    k.box("cond_bracket", (0.14, 0.62, 0.08), (0, 0.38, zb + 0.04), "silver_satin", parent=t, bevel=0.01)
    k.cylinder("cond_foot", 0.2, 0.1, b, "silver", segs=24, radius_top=0.16, parent=t)
    k.cylinder("cond_glass", 0.13, hgt, b + Vector((0, 0, 0.1)), "glass_clear", segs=24, parent=t)
    k.cylinder("cond_souls", 0.08, hgt - 0.05, b + Vector((0, 0, 0.12)), "soul_core", segs=16, parent=t)
    coil = [b + Vector((0.155 * math.cos(u), 0.155 * math.sin(u), 0.2 + (hgt - 0.25) * u / (2 * math.pi * 6)))
            for u in [2 * math.pi * 6 * i / 120 for i in range(121)]]
    _rope(k, t, coil, 0.011, "copper", "coil")
    for z in (0.12, 0.55, hgt + 0.1):
        k.torus("cond_hoop", 0.14, 0.016, b + Vector((0, 0, z)), "silver", parent=t, segs=24, tube_segs=5)
    k.cylinder("cond_crown", 0.17, 0.12, b + Vector((0, 0, hgt + 0.1)), "silver", segs=24, radius_top=0.05, parent=t)
    _ball(k, t, b + Vector((0, 0, hgt + 0.25)), 0.05, "soul_smoke", subdiv=2)
    bel = b + Vector((0.34, 0.0, 0.0))
    k.box("bellows", (0.26, 0.2, 0.12), bel + Vector((0, 0, 0.06)), "leather", parent=t, bevel=0.02)
    k.box("bellows_board", (0.28, 0.22, 0.025), bel + Vector((0, 0, 0.13)), "timber_varnish", parent=t,
          rot=(0, 0.15, 0), bevel=0.005)
    top = b + Vector((0, 0, hgt + 0.22))
    _rope(k, t, [top, top + Vector((0, -0.08, 0.1)), Vector((0, 0.32, zc + 0.12)), Vector((0, 0.12, zc + 0.06))],
          0.02, "copper", "pipe")


def _base_myth(k, root, level, z):
    """6: a black stone plinth with silver bands, a turntable of overlapping silver scales.
    7: the same plinth, the turntable a great vertebra with knuckles round its rim."""
    from .giant import ellipsoid
    k.cylinder("plinth", 1.12, z - 0.12, (0, 0, 0), "stone_jet", segs=48, parent=root, radius_top=1.02)
    for zz in (0.08, z - 0.2):
        k.torus("plinth_band", 1.12 - zz * 0.16 + 0.01, 0.025, (0, 0, zz), "silver" if level == 6 else "gold_trim", parent=root, segs=48,
                tube_segs=6)
    if level >= 6:
        k.cylinder("turntable", 0.8, 0.12, (0, 0, z - 0.12), "iron_black", segs=40, parent=root)
        for row, zz in enumerate((z - 0.09, z - 0.03)):
            for j in range(30):
                a = 2 * math.pi * (j + 0.5 * row) / 30
                n = Vector((math.cos(a), math.sin(a), 0))
                ellipsoid(k, root, n * 0.8 + Vector((0, 0, zz)), (n, Vector((-n.y, n.x, 0)), Vector((0, 0, 1))),
                          (0.02, 0.1, 0.05), "silver", "scale", subdiv=2)
    else:
        k.cylinder("centrum", 0.84, 0.12, (0, 0, z - 0.12), "silver_satin", segs=48, parent=root, bevel=0.02)
        k.torus("epiphyseal_ring", 0.76, 0.035, (0, 0, z - 0.005), "silver_satin", parent=root, segs=48, tube_segs=8)
        for j in range(22):
            a = 2 * math.pi * j / 22
            n = Vector((math.cos(a), math.sin(a), 0))
            ellipsoid(k, root, n * 0.84 + Vector((0, 0, z - 0.06)), (n, Vector((-n.y, n.x, 0)), Vector((0, 0, 1))),
                      (0.05, 0.08, 0.06), "silver_satin", "knuckle", subdiv=2)
    _bat_bones(k, root, level)
    return z


def _bat_bones(k, root, level):
    """Bat skeletons half in the soil: small at 6, a great one at 7 (SOP 7a)."""
    from .trebuchet import ground_spot

    def lay(r, turn, s, tilt, head_out=True, eyes=None):
        q = ground_spot(r, turn)
        rad = Vector((q.x, q.y, 0)).normalized()
        fw = rad if head_out else -rad
        sd = fw.cross(Vector((0, 0, 1)))
        tl = math.radians(tilt)
        up = Vector((0, 0, 1)) * math.cos(tl) + sd * math.sin(tl)
        sd = fw.cross(up).normalized()
        X = _X(Vector((q.x, q.y, -0.05 * s)), sd, fw, up, s)
        _bat_skeleton(k, root, X, "silver_satin", eyes, None, legs=True)
    if level == 6:
        lay(2.15, 70, 0.28, 10)
        lay(2.2, -112, 0.3, -12, head_out=False)
    else:
        lay(2.35, -100, 0.55, 9, eyes="soul_smoke")
        lay(2.25, 75, 0.36, -10, head_out=False)


def _ammo_myth(k, root, level, g):
    """6: spare rockets in a silver cradle on a black stone block. 7: rockets with soul warheads
    in the cradle of a giant bat's lower jaw (dentary, great canines, cusped cheek teeth)."""
    from .harpoon import _sweep
    if level == 6:
        k.box("rocket_block", (0.85, 0.6, 0.2), g + Vector((0, 0, 0.1)), "stone_jet", parent=root, bevel=0.015)
        k.box("block_trim", (0.89, 0.64, 0.025), g + Vector((0, 0, 0.21)), "silver", parent=root, bevel=0.005)
        for y in (-0.18, 0.18):
            k.box("cradle_rib", (0.08, 0.06, 0.08), g + Vector((0, y, 0.26)), "silver", parent=root, bevel=0.005)
        for i in range(4):
            _rocket(k, root, g + Vector((-0.27 + 0.18 * i, -0.3, 0.29 + 0.0 * i)), (0, 1, 0), 0.5, 0.05, "iron_black",
                    "silver")
        return
    jaw = []
    for i in range(11):
        a = math.pi * i / 10
        jaw.append(g + Vector((math.cos(a) * 0.5, 0.05 + math.sin(a) * 0.4, 0.08)))
    _sweep(k, root, jaw, [0.07] * 11, "silver_satin", [(1.0, 1.4)] * 11, None, n=10, name="dentary")
    for i in (4, 6):                                     # the great canines
        p = jaw[i] + Vector((0, 0, 0.06))
        k.tube("canine", p, p + Vector((0, 0.02, 0.3)), 0.035, "ivory", radius_end=0.0, parent=root, segs=8,
               bevel=False)
    for i in (1, 2, 3, 7, 8, 9):
        p = jaw[i] + Vector((0, 0, 0.06))
        k.tube("cheek_tooth", p, p + Vector((0, 0, 0.09)), 0.03, "ivory", radius_end=0.008, parent=root, segs=6,
               bevel=False)
    for i in range(3):
        _rocket(k, root, g + Vector((-0.2 + 0.2 * i, -0.05, 0.2)), (0.0, 1, 0.12), 0.5, 0.05, "b67_platinum",
                "b67_red_lacquer")
