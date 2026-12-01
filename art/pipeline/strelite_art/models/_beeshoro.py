"""Стоманени пчели, levels 6-7 (SOP 7a, the mythic tier): harmony, the horo, folk magic.

The legend (user 2026-12-01): the bee loves harmony and concord; the phiale's bees answer the dance.
No hornets anywhere, no skeletons: the legend is harmony.
6  the horo: the phiale, bigger and with a rounder, higher swell (no point), black obsidian with silver
   bees on a forged base, stands on a round dance floor. Round it eleven silver dancers (real women,
   MakeHuman + Rigify) dance a whole horo, joined by silver kerchiefs (horo s karpi), every other one on
   the up-step. New: a big tapan (double-headed drum) by the horo; each beat lifts the next bees
   (faster feed): a silver rod runs from its stand to the phiale's foot. Silver wreaths of herbs lie
   on the ground (folk magic).
7  the samodivi horo: twelve samodivi of glowing souls, bigger, floating over the floor, joined by
   threads of light; their dance ring is burnt into the grass and glows. The bees glow like the souls,
   gold rim and platinum bands. New: a gaida whose bag is full of souls; a glowing glass pipe feeds
   them into the phiale (stronger charge). Glowing herb wreaths.
Nothing turns (as at 1-5).
"""
import math

from mathutils import Vector

from .. import materials_photoreal as mp
from . import bees as B
from .trebuchet import _ball

R_HORO = {6: 3.75, 7: 4.0}
N_HORO = {6: 11, 7: 12}
SC = {6: 1.1, 7: 1.18}


def build_horo(k, level, s):
    root = k.empty("bees")
    mp.set_reference(root)
    turret = k.empty("turret", (0, 0, 0), parent=root)
    turret["node"] = "turret"
    sc = SC[level]
    _floor(k, root, level)
    g = k.empty("phiale", (0, 0, 0.12), parent=root)
    g.scale = (sc, sc, sc)
    B._foot(k, g, level, s)
    B._bowl(k, g, level, s)
    B._omphalos(k, g, level, s)
    B.BEES.clear()
    B._bosses(k, g, level, s, reg=B.BEES)
    top = 0.12 + sc * (B.surf(0) + 0.2)
    _horo(k, root, level)
    _wreaths(k, root, level)
    if level == 6:
        _tapan(k, root, sc)
    else:
        _gaida(k, root, sc)
    _fliers(k, root, level, s, sc)
    for o in list(k.collection.objects):          # loose parts (tubes, boxes) ride on the root
        if o.parent is None and o is not root:
            o.parent = root
    m = k.empty("muzzle", (0, 0, top + 0.1), parent=turret)
    m["marker"] = "muzzle"
    return root, turret


def _floor(k, root, level):
    """The round dance floor (the horo's ring of steps), and at 7 the samodivi ring burnt in the grass."""
    edge = "silver" if level == 6 else "gold_trim"
    k.cylinder("dance_floor", 4.45, 0.12, (0, 0, 0), "stone_jet", segs=96, radius_top=4.4, parent=root, bevel=0.02)
    k.torus("floor_edge", 4.42, 0.035, (0, 0, 0.115), edge, parent=root, segs=128, tube_segs=6)
    k.torus("step_ring", R_HORO[level], 0.02, (0, 0, 0.122), edge, parent=root, segs=128, tube_segs=5)
    for i in range(N_HORO[level] * 2):            # the steps of the horo inlaid in the floor: a pair per dancer
        a = 2 * math.pi * (i + 0.5) / (N_HORO[level] * 2)
        p = Vector((math.cos(a), math.sin(a), 0)) * R_HORO[level] + Vector((0, 0, 0.122))
        o = _ball(k, root, p, 0.09, edge, subdiv=1)
        o.scale = (1.0, 0.45, 0.12)
        o.rotation_euler = (0, 0, a)
    if level == 7:
        k.torus("samodivi_burn", 4.85, 0.3, (0, 0, -0.26), "ash", parent=root, segs=128, tube_segs=8)
        k.torus("samodivi_ring", 4.85, 0.07, (0, 0, 0.0), "c_samodiva", parent=root, segs=128, tube_segs=6)


def _horo(k, root, level):
    """The dancers in a ring facing in, each turned a little along the ring (the horo moves to the
    right), every other one on the up-step; linked by silver kerchiefs (6) or threads of light (7)."""
    n, R = N_HORO[level], R_HORO[level]
    if level == 6:
        mats = dict(skin="silver", linen="silver_satin", gold="gold_trim", hair="silver", eye="silver")
        h, z = 1.72, 0.12
    else:
        mats = dict(skin="c_samodiva", linen="c_samodiva", gold="gold_trim", hair="c_samodiva", eye="c_samodiva")
        h, z = 1.95, 0.55
    people = []
    for i in range(n):
        a = 2 * math.pi * i / n - math.pi / 4
        c = Vector((math.cos(a), math.sin(a), 0)) * R + Vector((0, 0, z + (0.0 if i % 2 else 0.06)))
        yaw = a + math.pi + 0.25
        p = B._maiden(k, root, c, yaw, "shoulder", seed=i, mats=mats, h=h + 0.03 * ((i * 5) % 3 - 1))
        people.append(p)
    link = "silver_satin" if level == 6 else "c_samodiva"
    for i in range(n):                            # each dancer's left hand to the next one's right
        a = people[i].hands[0]
        b = people[(i + 1) % n].hands[1]
        if (a - b).length > 2.2:
            a, b = people[i].hands[1], people[(i + 1) % n].hands[0]
        sag = 0.28 if level == 6 else 0.12
        mid = (a + b) / 2 - Vector((0, 0, sag))
        if level == 6:                            # a kerchief: a hanging band of silver cloth
            pts = [a + (mid - a) * t * 2 if t <= 0.5 else mid + (b - mid) * (t - 0.5) * 2 for t in
                   [j / 10 for j in range(11)]]
            pts = [q - Vector((0, 0, 0.08 * math.sin(math.pi * j / 10))) for j, q in enumerate(pts)]
            k.hose("kerchief", [tuple(q) for q in pts], 0.03, link, parent=root)
            for q in (a, b):                      # the kerchief's corners hanging from the hands
                k.tube("kerchief_end", q, q + Vector((0, 0, -0.22)), 0.045, link, radius_end=0.004, parent=root,
                       segs=4, bevel=False)
        else:
            k.hose("light_thread", [tuple(a), tuple(mid), tuple(b)], 0.018, link, parent=root)


def _tapan(k, root, sc):
    """The big double-headed drum by the horo on a forged stand, its beater resting on it; a silver
    rod runs along the floor to the phiale's foot: each beat lifts the next bees."""
    a = 0.55
    d = Vector((math.cos(a), math.sin(a), 0))
    c = d * 5.2 + Vector((0, 0, 0.0))
    ax = Vector((-d.y, d.x, 0))
    zc = 0.95
    k.tube("tapan", c + ax * -0.32 + Vector((0, 0, zc)), c + ax * 0.32 + Vector((0, 0, zc)), 0.5, "timber_honey",
           segs=32)
    for sg in (-1, 1):
        q = c + ax * sg * 0.33 + Vector((0, 0, zc))
        k.tube("tapan_head", q - ax * 0.02, q + ax * 0.02, 0.48, "leather_pale", segs=32)
        k.torus("tapan_hoop", 0.5, 0.035, q, "cloth_oxblood", rot=(math.pi / 2, 0, a), parent=root, segs=40, tube_segs=6)
    for i in range(12):                           # the zigzag lacing between the hoops
        t = 2 * math.pi * i / 12
        t2 = 2 * math.pi * (i + 0.5) / 12
        p0 = c + ax * -0.33 + Vector((0, 0, zc)) + (d * math.cos(t) + Vector((0, 0, math.sin(t)))) * 0.5
        p1 = c + ax * 0.33 + Vector((0, 0, zc)) + (d * math.cos(t2) + Vector((0, 0, math.sin(t2)))) * 0.5
        k.tube("tapan_rope", p0, p1, 0.012, "hemp", segs=4, bevel=False)
    for sg in (-1, 1):                            # the forged stand
        for f in (-1, 1):
            k.tube("tapan_leg", c + ax * sg * 0.22 + d * f * 0.1 + Vector((0, 0, zc - 0.35)),
                   c + ax * sg * 0.32 + d * f * 0.38 + Vector((0, 0, 0.12)), 0.03, "silver", segs=8)
    k.box("tapan_cradle", (0.2, 0.72, 0.06), c + Vector((0, 0, zc - 0.47)), "silver", rot=(0, 0, a), bevel=0.01)
    k.tube("kukuda", c + d * 0.45 + Vector((0, 0, zc + 0.15)), c + d * 0.2 + ax * 0.2 + Vector((0, 0, zc + 0.55)),
           0.03, "timber_varnish", segs=8)
    _ball(k, root, c + d * 0.47 + Vector((0, 0, zc + 0.12)), 0.06, "timber_varnish", subdiv=2)
    foot = d * (B.RB + 0.25) * sc + Vector((0, 0, 0.2))
    k.tube("beat_rod", c - d * 0.2 + Vector((0, 0, 0.2)), foot, 0.035, "silver", segs=10)
    for t in (0.3, 0.6):
        q = c - d * 0.2 + (foot - c + d * 0.2) * t + Vector((0, 0, 0.2 - 0.2 * t))
        _ball(k, root, q, 0.06, "silver", subdiv=2)


def _gaida(k, root, sc):
    """The gaida on a gold stand: a goatskin bag full of souls (they glow through its gold-laced
    seams and the open neck), the long drone, the chanter, the blowpipe; a glass pipe of souls feeds
    the phiale (stronger charge)."""
    a = 0.55
    d = Vector((math.cos(a), math.sin(a), 0))
    ax = Vector((-d.y, d.x, 0))
    c = d * 5.25 + Vector((0, 0, 1.25))
    bag = _ball(k, root, c, 1.0, "leather", subdiv=3)
    bag.scale = (0.62, 0.42, 0.45)
    bag.rotation_euler = (0, 0, a)
    for t in (-0.25, 0.0, 0.25):                  # glowing seams: the souls inside show through
        k.torus("bag_seam", 0.42 * math.cos(t * 2), 0.03, c + d * t * 1.2, "c_soul_figure",
                rot=(0, math.pi / 2, a), parent=root, segs=32, tube_segs=5).scale = (1.0, 1.05, 1.0)
    for sg in (-1, 1):
        k.torus("bag_lace", 0.43, 0.012, c + d * sg * 0.15, "gold_trim", rot=(0, math.pi / 2, a), parent=root,
                segs=32, tube_segs=4)
    neck = c + d * 0.55 + Vector((0, 0, 0.1))
    _ball(k, root, neck, 0.12, "c_soul_figure", subdiv=2)
    drone0 = c + ax * 0.15 + Vector((0, 0, 0.35))
    drone1 = drone0 + Vector((0, 0, 1.55)) - d * 0.35
    k.tube("ruchilo", drone0, drone1, 0.045, "timber_varnish", radius_end=0.035, segs=10)
    for t in (0.25, 0.55, 0.85):                  # gold ferrules
        q = drone0 + (drone1 - drone0) * t
        k.tube("ferrule", q - (drone1 - drone0).normalized() * 0.04, q + (drone1 - drone0).normalized() * 0.04, 0.055,
               "gold_trim", segs=10)
    k.tube("drone_bell", drone1, drone1 + (drone1 - drone0).normalized() * 0.2, 0.06, "gold_trim", radius_end=0.1,
           segs=12)
    k.tube("gaidunitsa", c + d * 0.3 + Vector((0, 0, -0.25)), c + d * 0.42 + Vector((0, 0, -0.85)), 0.035,
           "timber_varnish", radius_end=0.04, segs=8)
    k.tube("duhalo", c - ax * 0.2 + Vector((0, 0, 0.3)), c - ax * 0.35 + d * 0.15 + Vector((0, 0, 0.65)), 0.025,
           "timber_varnish", segs=6)
    for f in (-1, 1):                             # a gold tripod stand
        for g in (0, 1):
            dd = (d * f * 0.4 + ax * (0.35 if g else -0.35))
            k.tube("gaida_leg", c + Vector((0, 0, -0.35)), c + dd + Vector((0, 0, -1.25)), 0.03, "gold_trim", segs=8)
    # the pipe of souls to the phiale: glass round a glowing core, gold collars
    foot = d * (B.RB + 0.25) * sc + Vector((0, 0, 0.45))
    pts = [c - d * 0.55 + Vector((0, 0, -0.1)), c - d * 1.2 + Vector((0, 0, -0.45)), foot + d * 0.4, foot]
    k.hose("soul_pipe_glass", [tuple(q) for q in pts], 0.07, "glass_clear", parent=root)
    k.hose("soul_pipe_core", [tuple(q) for q in pts], 0.035, "soul_core", parent=root)
    for q in (pts[1], foot + d * 0.4):
        k.tube("pipe_collar", q - d * 0.05, q + d * 0.05, 0.09, "gold_trim", segs=12)


def _wreaths(k, root, level):
    """Wreaths of herbs on the ground (folk magic): green twigs, small flowers; 7 they glow."""
    herb = "c_herb" if level == 6 else "c_soul_figure"
    flower = "silver" if level == 6 else "gold_trim"
    for x, y in ((3.6, -3.4), (-4.4, -2.1), (1.2, -5.0)):
        c = Vector((x, y, 0.04))
        k.torus("wreath", 0.4, 0.045, c, herb, parent=root, segs=40, tube_segs=6)
        for i in range(36):                       # leaves and flowers bound round the twig
            a = 2 * math.pi * i / 36
            q = c + Vector((0.4 * math.cos(a), 0.4 * math.sin(a), 0.03))
            if i % 6 == 0:
                o = _ball(k, root, q + Vector((0, 0, 0.04)), 0.055, flower, subdiv=1)
                o.scale = (1.0, 1.0, 0.6)
            else:
                o = _ball(k, root, q + Vector((0.05 * math.cos(a + 1.2 * i), 0.05 * math.sin(a + 1.2 * i), 0)), 0.06,
                          herb, subdiv=1)
                o.scale = (1.0, 0.45, 0.25)
                o.rotation_euler = (0, 0.3, a + 0.8 * (i % 2) - 0.4)


def _fliers(k, root, level, s, sc):
    """Bees flying out of the phiale to the dancers' steps, in time with the horo."""
    tip = s["tip"]
    for i in range(7):
        a0 = -math.pi / 4 + (i - 3) * 0.5
        for j in range(4):
            t = (j + 1) / 5
            r = 1.0 * sc + t * (R_HORO[level] - 0.6 - 1.0 * sc)
            a = a0 + 0.5 * t
            z = 0.12 + sc * B.surf(min(B.RB, r / sc)) + 0.4 + 0.8 * math.sin(math.pi * t)
            p = Vector((r * math.cos(a), r * math.sin(a), z))
            B._flier(k, root, p, Vector((-math.sin(a) * 0.5 + math.cos(a), math.cos(a) * 0.5 + math.sin(a), 0.2)),
                     s["boss"], tip, 0.09)
