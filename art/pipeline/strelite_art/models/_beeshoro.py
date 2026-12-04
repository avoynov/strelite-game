"""Стоманени пчели, levels 6-7 (SOP 7a, the mythic tier): harmony, the horo, folk magic.

The legend (user 2026-12-01): the bee loves harmony and concord; the phiale's bees answer the dance.
No hornets anywhere, no skeletons. 6-7 keep level 5's white-violet harmony and its magic: the dancers'
violet magic lifts the phiale and holds it in the air (user 16:50).
6  the horo: a bigger phiale, its swell rounder and higher (no point), white porcelain with violet bees
   in black sockets, a black rim, silver bands; it floats over a black dance floor (white and violet
   inlays) on a column of violet light, inside level 5's armillary rings of bees. Round it
   nineteen silver dancers (real women, MakeHuman + Rigify) dance a whole horo hand in hand, skirts
   to mid-calf, bare feet (user 2026-12-02); a ribbon of violet magic rises from every pair of joined hands to the
   phiale's belly. New: a big tapan; each beat lifts the next bees (faster feed): a silver rod runs
   from its stand to the light column's stone. Herb wreaths with silver flowers.
7  the horo of twenty real maidens in violet linen with gold girdles, hand in hand, dancing the
   pravo horo (idle clip: set_horo); gold bands and rings, and as at 5 a small upturned phiale floats
   on top with a helix of bees; a ring of violet flowers grows round the floor. New: a gaida of white
   goatskin, its bag full of violet magic that streams into the phiale (stronger charge).
Nothing turns (as at 1-5).
"""
import math

import bpy
from mathutils import Vector

from .. import materials_photoreal as mp
from . import bees as B
from .trebuchet import _ball

R_HORO = {6: 3.3, 7: 3.5}           # a tight ring: neighbours hold hands (user 2026-12-02)
N_HORO = {6: 19, 7: 20}
HOLD = 0.58              # joined hands at this fraction of the dancers' height (V hold, arms down and out)
HEM = 0.14               # skirts end at mid-calf: shins and bare feet show
SC = {6: 1.1, 7: 1.18}
LIFT = {6: 2.2, 7: 2.4}
HORO = {}                 # the live horo (people, links) for set_horo


def build_horo(k, level, s):
    root = k.empty("bees")
    mp.set_reference(root)
    turret = k.empty("turret", (0, 0, 0), parent=root)
    turret["node"] = "turret"
    sc, lift = SC[level], LIFT[level]
    _floor(k, root, level)
    g = k.empty("phiale", (0, 0, lift), parent=root)
    g.scale = (sc, sc, sc)
    B._bowl(k, g, level, s, under=True)
    B._omphalos(k, g, level, s)
    B.BEES.clear()
    B._bosses(k, g, level, s, reg=B.BEES)
    top = lift + sc * (B.surf(0) + 0.2)
    _column(k, root, level, s, lift, sc)
    _horo(k, root, level, s, lift, sc)
    _wreaths(k, root, level)
    if level == 6:
        _tapan(k, root, sc)
    else:
        _gaida(k, root, sc, lift)
    _rings(k, root, level, s, lift, sc, top)
    _fliers(k, root, level, s, sc, lift)
    if level == 7:
        set_horo(0.0)                             # the still = the idle clip's rest frame (the overlays sit on it)
    for o in list(k.collection.objects):          # loose parts (tubes, boxes) ride on the root
        if o.parent is None and o is not root:
            o.parent = root
    m = k.empty("muzzle", (0, 0, top + 0.1), parent=turret)
    m["marker"] = "muzzle"
    return root, turret


def _floor(k, root, level):
    """The round black dance floor, white and violet rings and the horo's steps inlaid; at 7 a ring of
    violet flowers round it."""
    edge = "silver" if level == 6 else "gold_trim"
    k.cylinder("dance_floor", 4.45, 0.12, (0, 0, 0), "stone_jet", segs=96, radius_top=4.4, parent=root, bevel=0.02)
    k.torus("floor_ring_white", 2.2, 0.05, (0, 0, 0.115), "porcelain", parent=root, segs=96, tube_segs=6)
    k.torus("floor_ring_violet", 2.38, 0.02, (0, 0, 0.12), "bee_violet", parent=root, segs=96, tube_segs=5)
    k.torus("floor_edge", 4.42, 0.035, (0, 0, 0.115), edge, parent=root, segs=128, tube_segs=6)
    k.torus("step_ring", R_HORO[level], 0.02, (0, 0, 0.122), edge, parent=root, segs=128, tube_segs=5)
    for i in range(N_HORO[level] * 2):            # the steps of the horo inlaid in the floor: a pair per dancer
        a = 2 * math.pi * (i + 0.5) / (N_HORO[level] * 2)
        p = Vector((math.cos(a), math.sin(a), 0)) * R_HORO[level] + Vector((0, 0, 0.122))
        o = _ball(k, root, p, 0.09, "porcelain" if i % 2 else "bee_violet", subdiv=1)
        o.scale = (1.0, 0.45, 0.12)
        o.rotation_euler = (0, 0, a)
    if level == 7:
        for i in range(90):                       # violet flowers in the grass round the floor
            a = 2 * math.pi * (i + 0.3 * math.sin(i * 7.1)) / 90
            r = 4.75 + 0.12 * math.sin(i * 3.7)
            p = Vector((r * math.cos(a), r * math.sin(a), 0.06))
            o = _ball(k, root, p, 0.06, "bee_violet" if i % 3 == 0 else "c_linen_violet", subdiv=1)
            o.scale = (1.0, 1.0, 0.55)
            k.tube("stalk", p, p - Vector((0, 0, 0.12)), 0.012, "c_herb", parent=root, segs=4, bevel=False)


def _column(k, root, level, s, lift, sc):
    """The black stone on the floor's centre and the column of violet light the phiale floats on."""
    trim = "silver" if level == 6 else "gold_trim"
    k.cylinder("stump", 0.55, 0.32, (0, 0, 0.12), "obsidian", segs=32, radius_top=0.44, parent=root, bevel=0.03)
    k.cylinder("stump_cap", 0.46, 0.06, (0, 0, 0.44), trim, segs=32, parent=root)
    low = B._under_z(0, lift, sc)
    k.tube("light", (0, 0, 0.5), (0, 0, low), 0.06, "bee_violet", parent=root, segs=12, bevel=False)
    for i in range(5):                            # rings of light rising up the column
        z = 0.7 + (low - 0.8) * i / 4
        k.torus("light_ring", 0.16 + 0.04 * i, 0.012, (0, 0, z), "magic_violet", parent=root, segs=24, tube_segs=4)


def _rings(k, root, level, s, lift, sc, top):
    """Level 5's round magic over the phiale, kept (user 17:22): a flat sun ring of bees and two tilted
    rings crossing it like an armillary sphere; 7 also the small upturned phiale floating on top, a
    gold sun on its back and a helix of bees rising between the two."""
    mat = "silver" if level == 6 else "gold_trim"
    tip = s["tip"]
    c = Vector((0, 0, lift + sc * 1.3))
    R = 1.32 * B.RB * sc
    B._orbit(k, root, c, R, (0, 0, 0), mat, "bee_violet", tip, 40, rays=44)
    B._orbit(k, root, c, R * 0.93, (1.05, 0, 0.8), mat, "bee_violet", tip, 24, seed=1)
    B._orbit(k, root, c, R * 0.93, (-1.05, 0, 0.8), mat, "bee_violet", tip, 24, seed=2)
    if level == 6:
        return
    s2 = 0.45
    g2z = top + 0.6 + s2 * (B.surf(0) + 0.31)
    g2 = k.empty("phiale_up", (0, 0, g2z), parent=root)
    g2.scale = (s2, s2, s2)
    g2.rotation_euler = (math.pi, 0, 0)
    B._bowl(k, g2, level, s, under=True)
    B._omphalos(k, g2, level, s)
    B._bosses(k, g2, level, s)
    k.tube("light_mid", (0, 0, top), (0, 0, g2z - s2 * (B.surf(0) + 0.31)), 0.06, "bee_violet", parent=root,
           segs=12, bevel=False)

    def back(r):                                  # world height of the upper bowl's back
        return g2z - s2 * B._under_z(r / s2, 0, 1.0) + 0.015
    for i in range(24):                           # a gold sun of rays on its back
        a = 2 * math.pi * i / 24
        u = Vector((math.cos(a), math.sin(a), 0))
        r1 = 1.25 if i % 2 else 1.0
        k.beam("sun_ray", u * 0.3 + Vector((0, 0, back(0.3))), u * r1 + Vector((0, 0, back(r1))),
               (0.07, 0.035), "gold_trim", section_end=(0.015, 0.02), parent=root)
    b = _ball(k, root, (0, 0, back(0) + 0.02), 0.26, "gold_trim", subdiv=3)
    b.scale = (1, 1, 0.45)
    for j in range(30):                           # the bee helix between the two bowls
        f = j / 29
        a = j * 0.62
        r = 0.6 + 0.55 * math.sin(f * math.pi)
        B._flier(k, root, Vector((r * math.cos(a), r * math.sin(a), top + 0.1 + (g2z - top - 0.9) * f)),
                 Vector((-math.sin(a), math.cos(a), 0.3)), "bee_violet", tip, 0.08)


# -- the horo ----------------------------------------------------------------------------------------------
def _horo(k, root, level, s, lift, sc):
    """The dancers in a ring facing in, turned a little along the ring (the horo moves to the right),
    hand in hand (user 2026-12-02); a ribbon of violet magic rises from each pair of joined hands."""
    n, R = N_HORO[level], R_HORO[level]
    if level == 6:
        mats = dict(skin="silver", linen="silver_satin", gold="gold_trim", hair="silver", eye="silver")
    else:
        mats = dict(skin="skin_fair", linen="c_linen_violet", gold="gold_trim", hair="hair_brown")
    h = 1.72 if level == 6 else 1.74
    people = []
    for i in range(n):
        a = 2 * math.pi * i / n - math.pi / 4
        c = Vector((math.cos(a), math.sin(a), 0)) * R + Vector((0, 0, 0.12))
        if level == 6:                            # (6 is still: every other one on the up-step)
            c.z += 0.0 if i % 2 else 0.06
        hh = h + (0.03 * ((i * 5) % 3 - 1) if level == 6 else 0.0)   # 7 all alike: the loop hands one to the next
        p = B._maiden(k, root, c, a + math.pi + 0.25, "shoulder", seed=i, mats=mats, h=hh,
                      fold_seed=(None if level == 6 else 1), hem=HEM)
        p.a0 = a
        p.h = hh
        people.append(p)
    HORO.clear()
    HORO.update(k=k, root=root, level=level, people=people, lift=lift, sc=sc, links=[])
    _join_hands(people)
    HORO["links"] = _links(k, root, level, people, lift, sc)


def _join_hands(people):
    """Each dancer holds her neighbours by the hand (V hold): the hand nearer the neighbour reaches to a
    point between them, a little in front, and the two hands close round each other. Returns those points."""
    bpy.context.view_layer.update()
    n = len(people)

    def shoulder(p, sd):
        return p.rig.matrix_world @ p.rig.pose.bones[f"DEF-upper_arm.{sd}"].head
    holds = []
    for i in range(n):
        a, b = people[i], people[(i + 1) % n]
        ca, cb = a.e.matrix_world.translation, b.e.matrix_world.translation
        sa = min("LR", key=lambda sd: (shoulder(a, sd) - cb).length)
        sb = min("LR", key=lambda sd: (shoulder(b, sd) - ca).length)
        mid = (ca + cb) / 2
        inward = -Vector((mid.x, mid.y, 0)).normalized()
        m = Vector((mid.x, mid.y, mid.z + HOLD * (a.h + b.h) / 2)) + inward * 0.1
        u = Vector((cb.x - ca.x, cb.y - ca.y, 0)).normalized()
        for p, sd, sg in ((a, sa, -1), (b, sb, 1)):
            pt = m + u * sg * 0.03
            fy = (pt - shoulder(p, sd)).normalized()     # fingers carry on along the arm, round the other hand
            Mi = p.rig.matrix_world.inverted()
            R3 = Mi.to_3x3()
            B._set_hand(p, sd, Mi @ pt, R3 @ fy, R3 @ (inward + Vector((0, 0, 0.3))), curl=0.95)
        holds.append(m)
    bpy.context.view_layer.update()
    for p in people:
        p.hands = [p.rig.matrix_world @ ((p.rig.pose.bones[f"DEF-hand.{sd}"].head +
                                          p.rig.pose.bones[f"DEF-hand.{sd}"].tail) * 0.5) for sd in ("L", "R")]
    HORO["holds"] = holds
    return holds


def _links(k, root, level, people, lift, sc):
    """The violet magic rising from every pair of joined hands to the phiale's belly (every pair, so the
    loop that carries each dancer to the next place closes); returns the new objects."""
    before = set(bpy.data.objects)
    holds = HORO.get("holds") or _join_hands(people)
    for i, lo in enumerate(holds):
        r_end = 2.1
        d = Vector((lo.x, lo.y, 0)).normalized()
        end = d * r_end + Vector((0, 0, B._under_z(r_end, lift, sc) - 0.03))
        B._magic(k, root, lo, end, "magic_violet", seed=(7 * i + level if level == 6 else 7), turns=1.4)   # 7 all alike: seamless loop
    new = [o for o in bpy.data.objects if o not in before]
    grp = k.empty("horolinks", (0, 0, 0), parent=root)   # set_horo turns the whole set with the ring
    for o in new:
        if o.parent in (None, root):
            o.parent = grp
        o.name = "horolink_" + o.name
    HORO["grp"] = grp
    return new


# pravo horo (user 2026-12-02: the steps exactly as it is danced). One figure = 3 measures of 2/4, 6 counts,
# facing the centre, travelling right (to the dancer's right), knees soft and bending on every step:
#   1 R steps right (a little forward)   2 L crosses in front of R   3 R steps right
#   4 L lifts (knee up, foot by the R shin)   5 L steps back to the left   6 R lifts and settles by L
# Net: one small step right per figure; the line drifts in toward the centre on 1-4 and back out on 5-6.
# Feet and body at the end of each count: (L along, L in, R along, R in, body along, body in); "along" in
# units of one figure's travel, "in" in metres toward the centre.
PRAVO = [(-0.2, 0.0, 0.8, 0.04, 0.4, 0.02),
         (0.72, 0.14, 0.8, 0.04, 0.7, 0.05),
         (0.72, 0.14, 1.4, 0.06, 1.05, 0.06),
         (1.22, 0.1, 1.4, 0.06, 1.12, 0.06),
         (0.8, -0.04, 1.4, 0.06, 0.98, 0.0),
         (0.8, 0.0, 1.2, 0.0, 1.0, 0.0)]
PRAVO0 = (-0.2, 0.0, 0.2, 0.0, 0.0, 0.0)
LIFTS = {3: ("L", 0.2), 5: ("R", 0.15)}            # counts where a foot lifts high (knee up)
STANCE = {"L": (0.07, 0.0, 0.0), "R": (-0.07, 0.0, 0.0)}   # feet close together (from the rest stance)
STEP_H = 0.05                                    # a step glides low
FIGURES = 3                                      # figures per loop: 3 figures carry each dancer to the next
HORO_FPS = 10
HORO_S = 6.0                                     # 3 figures of 2 s


def _ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def _pravo(u):
    """Feet, body, foot heights and knee dip at phase u of one figure: (Lx, Ly, Rx, Ry, bx, by, hL, hR, bob)."""
    c = min(5, int(u * 6))
    w = u * 6 - c
    prev = PRAVO0 if c == 0 else PRAVO[c - 1]
    cur = PRAVO[c]
    e = _ease(w)
    eb = e
    v = [prev[j] + (cur[j] - prev[j]) * (e if j < 4 else eb) for j in range(6)]
    arc = math.sin(math.pi * min(1.0, w * 1.1))
    h = {"L": 0.0, "R": 0.0}
    for sd, j in (("L", 0), ("R", 2)):
        if abs(cur[j] - prev[j]) + abs(cur[j + 1] - prev[j + 1]) > 1e-6:
            h[sd] = STEP_H * arc
    if c in LIFTS:
        sd, hh = LIFTS[c]
        h[sd] = hh * arc
    bob = -0.035 * math.sin(math.pi * w)          # the knees give on every count
    return (*v, h["L"], h["R"], bob)


def set_horo(t):
    """Pose the level-7 horo at loop phase t (0..1): three pravo figures that carry each dancer exactly to
    the next one's place, so the loop closes on the still. Hands rejoin; the magic turns with the ring."""
    from .. import mhuman as mh
    H = HORO
    if not H or H["level"] != 7:
        return
    people, n, R = H["people"], N_HORO[7], R_HORO[7]
    span = 2 * math.pi * R / n                    # one dancer's place to the next, metres along the ring
    unit = span / FIGURES
    t = t % 1.0
    fig = min(FIGURES - 1, int(t * FIGURES))
    u = t * FIGURES - fig
    Lx, Ly, Rx, Ry, bx, by, hL, hR, bob = _pravo(u)
    base = fig * unit
    r = R - by
    for p in people:
        a = p.a0 + (base + bx * unit) / R
        p.e.location = Vector((r * math.cos(a), r * math.sin(a), 0.12 + bob))
        p.e.rotation_euler = (0, 0, a + math.pi + 0.25 - math.pi / 2)
        Bn = p.rig.pose.bones
        for sd, x, y, z in (("L", (Lx - bx - PRAVO0[0]) * unit, Ly - by, hL),
                            ("R", (Rx - bx - PRAVO0[2]) * unit, Ry - by, hR)):
            pb = Bn[f"foot_ik.{sd}"]
            Mr = pb.bone.matrix_local.to_3x3()
            b0 = Vector(STANCE[sd])
            pb.location = Mr.inverted() @ p.to_arm(b0 + Vector((x, y, z - bob)))
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = mh._q_local(pb, mh.Matrix.Rotation(2.0 * z, 3, "X")) if z > 0.03 else \
                mh._q_local(pb, mh.Matrix.Identity(3))
    _join_hands(people)
    # the joined hands move rigidly round the ring (every dancer takes the same steps), so the magic
    # turns (and draws in) with them instead of being rebuilt each frame
    H["grp"].rotation_euler = (0, 0, (base + bx * unit) / R)
    H["grp"].scale = (r / R, r / R, 1.0)
    H["grp"].location = (0, 0, bob)


def _stamp(objs):
    """Pattern attributes for parts made after materials_photoreal.stamp (curves become meshes)."""
    import numpy as np
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in objs:
        if o.type == "CURVE":
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            new = bpy.data.objects.new(o.name, me)
            for coll in o.users_collection:
                coll.objects.link(new)
            new.parent = o.parent
            new.matrix_parent_inverse = o.matrix_parent_inverse.copy()
            new.matrix_basis = o.matrix_basis.copy()
            for poly in me.polygons:
                poly.use_smooth = True
            bpy.data.objects.remove(o)
            o = new
        out.append(o)
    bpy.context.view_layer.update()
    for i, o in enumerate(out):
        if o.type != "MESH":
            continue
        me = o.data
        nv = len(me.vertices)
        co = np.empty(nv * 3, np.float32)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        m = np.array(o.matrix_world, np.float32)
        pc = co @ m[:3, :3].T + m[:3, 3]
        for name, kind, key, vals in (("pcoord", "FLOAT_VECTOR", "vector", pc.ravel()),
                                      ("ocoord", "FLOAT_VECTOR", "vector", co.ravel()),
                                      ("rnd", "FLOAT", "value", np.full(nv, (i * 0.618) % 1.0, np.float32))):
            at = me.attributes.get(name) or me.attributes.new(name, kind, "POINT")
            at.data.foreach_set(key, vals)
    HORO["links"] = out
    return out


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
    foot = d * 0.6 + Vector((0, 0, 0.2))                 # to the white stone under the light column
    k.tube("beat_rod", c - d * 0.2 + Vector((0, 0, 0.2)), foot, 0.035, "silver", segs=10)
    for t in (0.3, 0.6):
        q = c - d * 0.2 + (foot - c + d * 0.2) * t + Vector((0, 0, 0.2 - 0.2 * t))
        _ball(k, root, q, 0.06, "silver", subdiv=2)


def _gaida(k, root, sc, lift):
    """The gaida on a gold stand: a white goatskin bag full of violet magic (it glows through the
    gold-laced seams and the open neck), the long drone, the chanter, the blowpipe; the magic streams
    from the drone's bell into the phiale (stronger charge)."""
    a = 0.55
    d = Vector((math.cos(a), math.sin(a), 0))
    ax = Vector((-d.y, d.x, 0))
    c = d * 5.25 + Vector((0, 0, 1.25))
    bag = _ball(k, root, c, 1.0, "leather_pale", subdiv=3)
    bag.scale = (0.62, 0.42, 0.45)
    bag.rotation_euler = (0, 0, a)
    for t in (-0.25, 0.0, 0.25):                  # glowing seams: the souls inside show through
        k.torus("bag_seam", 0.42 * math.cos(t * 2), 0.03, c + d * t * 1.2, "bee_violet",
                rot=(0, math.pi / 2, a), parent=root, segs=32, tube_segs=5).scale = (1.0, 1.05, 1.0)
    for sg in (-1, 1):
        k.torus("bag_lace", 0.43, 0.012, c + d * sg * 0.15, "gold_trim", rot=(0, math.pi / 2, a), parent=root,
                segs=32, tube_segs=4)
    neck = c + d * 0.55 + Vector((0, 0, 0.1))
    _ball(k, root, neck, 0.12, "bee_violet", subdiv=2)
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
    # the magic streams out of the drone's bell up into the phiale's belly
    bell = drone1 + (drone1 - drone0).normalized() * 0.2
    r_end = 2.3
    end = -d * 0 + d * r_end + Vector((0, 0, B._under_z(r_end, lift, sc) - 0.03))
    B._magic(k, root, bell, end, "magic_violet", seed=91, turns=2.0)


def _wreaths(k, root, level):
    """Wreaths of herbs on the ground (folk magic): green twigs, silver (6) or violet (7) flowers."""
    herb = "c_herb"
    flower = "silver" if level == 6 else "bee_violet"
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


def _fliers(k, root, level, s, sc, lift):
    """Bees flying out of the phiale to the dancers' steps, in time with the horo."""
    tip = s["tip"]
    for i in range(7):
        a0 = -math.pi / 4 + (i - 3) * 0.5
        for j in range(4):
            t = (j + 1) / 5
            r = 1.0 * sc + t * (R_HORO[level] - 0.6 - 1.0 * sc)
            a = a0 + 0.5 * t
            z = lift + 0.3 + 0.9 * math.sin(math.pi * t) - 0.9 * t
            p = Vector((r * math.cos(a), r * math.sin(a), z))
            B._flier(k, root, p, Vector((-math.sin(a) * 0.5 + math.cos(a), math.cos(a) * 0.5 + math.sin(a), 0.2)),
                     s["boss"], tip, 0.09)
