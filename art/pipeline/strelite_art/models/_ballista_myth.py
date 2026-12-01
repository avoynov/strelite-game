"""Самострел levels 6 and 7 (SOP 7a): the falcon of Krali Marko, then the Haast's eagle.

6  The machine becomes the falcon (alive, black iron and silver): the stock is its body under
   silver feather scales, the head with its hooked beak and the dark 'moustache' stripe sits in
   front of the skein frame, under the line of the bolt; the two bow arms are its wings (pointed
   falcon wings: ten primaries and the secondaries, swinging with the arms when it shoots); a
   fanned tail over the windlass. New mechanism: a revolving drum of six bolts over the trough
   in place of the hopper, turned one chamber per shot by an index rod from the slider (faster).
   Base: a plinth of jet stone ringed with silver thorns; three silver falcon legs (feathered
   thighs, scaled tarsi, four toes with black talons, three forward and one back) carry the
   turntable, a ring of silver scales. Ammo: bolts held by upturned silver falcon feet on a jet
   block. Ground: the half-buried skeletons of geese, the falcon's prey.
7  The Haast's eagle (Hieraaetus moorei, the greatest eagle, which hunted the moa) in silver bone
   and soul: the stock is its skeleton (vertebral column, ribs with uncinate processes, the
   sternum, the furcula), the skull with its deep hooked beak in front, the wings are wing
   skeletons (humerus, radius and ulna, carpometacarpus, digit) still carrying silver primaries.
   New mechanism: a soul condenser on the stock feeds the skeins; the bowstring glows with souls
   (stronger). Base: three great leg skeletons of the eagle (femur, tibiotarsus, tarsometatarsus,
   toes with huge talons) on a column of great vertebrae; the turntable is a great vertebra.
   Ammo: two great beaks of bone as a cradle. Ground: moa skeletons.
"""
import math

from mathutils import Vector

from . import _myth as my
from .ballista import ARM_L, CLAW_Y0, FRAME_Y, SKEIN_X, TILT, Z, _bolt, _z
from .harpoon import _ball, _bone, _chain, _sweep

BONE = my.BONE
UP = Vector((0, 0, 1))


# -- static base ------------------------------------------------------------------------------
def base(k, root, level, s):
    if level == 6:
        my.jet_plinth(k, root, 1.08, 0.98, 0.34, sides=10)
        my.thorns(k, root, (0, 0, 0), 1.06, 0.17, n=20, L=0.2, phase=0.5)
        k.cylinder("jet_post", 0.2, 0.62, (0, 0, 0.38), my.JET, segs=10, radius_top=0.16, parent=root, bevel=0.01)
        my.thorns(k, root, (0, 0, 0), 0.18, 0.72, n=8, L=0.14, rb=0.03)
        for i in range(3):
            a = math.radians(90 + 120 * i)
            _falcon_leg(k, root, a)
    else:
        for i in range(4):                               # a column of great vertebrae carries the turntable
            z = 0.02 + i * 0.25
            k.cylinder("post_vertebra", 0.2 - 0.015 * i, 0.17, (0, 0, z), BONE, segs=20, radius_top=0.22 - 0.015 * i,
                       parent=root)
            for sg in (1, -1):
                _bone(k, root, [Vector((0, 0, z + 0.1)), Vector((sg * 0.34, 0.05, z + 0.12))], 0.04, 0.015, BONE,
                      "transverse", n=6)
            _bone(k, root, [Vector((0, -0.12, z + 0.12)), Vector((0, -0.34, z + 0.2))], 0.035, 0.012, BONE, "spinous", n=6)
        for i in range(3):
            a = math.radians(90 + 120 * i)
            _eagle_leg_bones(k, root, a)
    # turntable on the post (the traverse ring and pinion carry on from level 3)
    zt = 1.0 if level == 6 else 1.02
    k.cylinder("traverse_ring", 0.3, 0.05, (0, 0, zt - 0.02), "silver", segs=40, parent=root)
    for i in range(28):
        a = 2 * math.pi * i / 28
        d = Vector((math.cos(a), math.sin(a), 0))
        k.box("tooth", (0.045, 0.028, 0.05), d * 0.315 + Vector((0, 0, zt + 0.005)), "silver", rot=(0, 0, a), parent=root,
              bevel=False)
    if level == 6:
        k.cylinder("turn_plate", 0.24, 0.06, (0, 0, zt + 0.03), "silver", segs=24, parent=root)
        my.scale_ring(k, root, zt + 0.07, 0.22, n=18, size=0.05)
    else:
        my.vertebra_disc(k, root, zt + 0.02, 0.26, h=0.09, knuckles=9)


def _falcon_leg(k, root, a):
    """A falcon's leg standing as one leg of the tripod: toes on the plinth, the scaled tarsus
    up to the ankle, the feathered thigh up under the turntable."""
    d = Vector((math.cos(a), math.sin(a), 0))
    side = Vector((-d.y, d.x, 0))
    foot = d * 0.68 + Vector((0, 0, 0.36))
    ank = d * 0.52 + Vector((0, 0, 0.7))
    knee = d * 0.36 + Vector((0, 0, 0.86))
    hip = d * 0.14 + Vector((0, 0, 0.98))
    _bone(k, root, [foot + Vector((0, 0, 0.03)), ank], 0.045, 0.04, "silver", "tarsus", n=10)
    for i in range(7):                                    # scutes up the front of the tarsus
        p = foot.lerp(ank, 0.12 + 0.12 * i)
        sc = _ball(k, root, p + d * 0.03, 0.04, "silver_satin", subdiv=1)
        sc.scale = (1.0, 1.0, 0.45)
        sc.rotation_euler = (0, 0, a)
    _sweep(k, root, [ank - (ank - knee) * 0.1, knee, hip], [0.06, 0.1, 0.085], "iron_black", n=12, name="trouser")
    for i in range(10):                                   # silver tips of the thigh feathers
        f = i / 9
        p = ank.lerp(knee, 0.3 + 0.7 * f) + side * (0.07 if i % 2 else -0.07) + d * 0.04
        k.beam("thigh_feather", p + Vector((0, 0, 0.05)), p - Vector((0, 0, 0.09)), (0.05, 0.01), "silver",
               section_end=(0.02, 0.008), parent=root, bevel=False)
    for tw, ln in ((-0.55, 0.26), (0.0, 0.3), (0.55, 0.26), (math.pi, 0.16)):   # 3 toes forward, the hallux back
        td = (d * math.cos(tw) + side * math.sin(tw)).normalized()
        p0 = foot
        p1 = foot + td * ln * 0.5 + Vector((0, 0, 0.015))
        p2 = foot + td * ln
        _chain(k, root, [p0, p1, p2], 0.032, 0.022, "silver", "toe", segs=8)
        tip = p2 + td * 0.07 - Vector((0, 0, 0.09)) if tw != math.pi else p2 + td * 0.05 - Vector((0, 0, 0.04))
        k.tube("talon", p2, tip, 0.022, "black_gloss", radius_end=0.002, parent=root, segs=8, bevel=False)


def _eagle_leg_bones(k, root, a):
    """A Haast's eagle's leg skeleton as a leg of the tripod: toes with great talons on the soil,
    the short, massive tarsometatarsus, the long tibiotarsus with its fibula, the femur up to the
    vertebral post (the hip)."""
    d = Vector((math.cos(a), math.sin(a), 0))
    side = Vector((-d.y, d.x, 0))
    foot = d * 0.98 + Vector((0, 0, 0.06))
    ank = d * 0.82 + Vector((0, 0, 0.36))
    knee = d * 0.5 + Vector((0, 0, 0.62)) + side * 0.06
    hip = d * 0.2 + Vector((0, 0, 0.88))
    _bone(k, root, [foot, ank], 0.055, 0.06, BONE, "tarsometatarsus", n=10)
    _ball(k, root, ank, 0.07, BONE, subdiv=2)
    _bone(k, root, [ank, knee], 0.05, 0.065, BONE, "tibiotarsus", n=10)
    _bone(k, root, [knee + side * 0.03, knee.lerp(ank, 0.6) + side * 0.04], 0.018, 0.006, BONE, "fibula", n=6)
    _ball(k, root, knee, 0.08, BONE, subdiv=2)
    _bone(k, root, [knee, hip], 0.06, 0.055, BONE, "femur", n=10)
    for tw, ln in ((-0.6, 0.36), (0.0, 0.42), (0.6, 0.36), (math.pi, 0.26)):
        td = (d * math.cos(tw) + side * math.sin(tw)).normalized()
        pts = [foot, foot + td * ln * 0.35 + Vector((0, 0, 0.02)), foot + td * ln * 0.7 + Vector((0, 0, 0.03)),
               foot + td * ln]
        _chain(k, root, pts, 0.035, 0.026, BONE, "phalanx", segs=8)
        for p in pts[1:3]:
            _ball(k, root, p, 0.033, BONE, subdiv=1)
        tip = pts[-1] + td * 0.1 - Vector((0, 0, 0.12))
        k.tube("talon", pts[-1] + Vector((0, 0, 0.02)), tip, 0.032, BONE, radius_end=0.002, parent=root, segs=8,
               bevel=False)


# -- ammo and ground ---------------------------------------------------------------------------
def ammo(k, root, level, s):
    from .trebuchet import ground_spot
    c = ground_spot(2.6, -40)
    yaw = math.atan2(c.y, c.x) + math.pi / 2
    cr = k.empty("ammo", c, parent=root)
    cr.rotation_euler = (0, 0, yaw)
    if level == 6:
        k.box("ammo_block", (0.6, 1.05, 0.14), (0, 0, 0.07), my.JET, parent=cr, bevel=0.015)
        for sy in (-0.35, 0.35):                          # two upturned falcon feet hold the bolts
            for sx in (-0.18, 0.18):
                b = Vector((sx, sy, 0.14))
                _bone(k, cr, [b, b + Vector((0, 0, 0.32))], 0.03, 0.026, "silver", "foot_tarsus", n=8)
                for tw in (-0.7, 0.0, 0.7):
                    td = Vector((math.sin(tw) * 0.5, math.cos(tw) * 0.0 + 0.3 * (1 if sx < 0 else -1), 0)).normalized()
                    top = b + Vector((0, 0, 0.32))
                    _chain(k, cr, [top, top + td * 0.08 + Vector((0, 0, 0.06)), top + td * 0.12 + Vector((0, 0, 0.12))],
                           0.018, 0.012, "silver", "toe", segs=6)
                    k.tube("talon", top + td * 0.12 + Vector((0, 0, 0.12)), top + td * 0.08 + Vector((0, 0, 0.18)),
                           0.012, "black_gloss", radius_end=0.001, parent=cr, segs=6, bevel=False)
        for i in range(4):
            _bolt(k, cr, (-0.12 + 0.08 * i, -0.62, 0.4 + 0.035 * (i % 2)), (0, 1, 0.0), 6, s)
    else:
        for sy in (-0.38, 0.38):                          # two great beaks of bone, the bolts laid across
            b = Vector((0, sy, 0.0))
            _sweep(k, cr, [b + Vector((-0.32, 0, 0.0)), b + Vector((-0.1, 0, 0.18)), b + Vector((0.16, 0, 0.24)),
                           b + Vector((0.32, 0, 0.12)), b + Vector((0.3, 0, -0.02))],
                   [0.05, 0.11, 0.1, 0.05, 0.015], BONE, flats=[(0.45, 1.0)] * 5, n=12, name="beak_cradle")
            my.mound(k, cr, b + Vector((-0.2, 0, 0)), 0.22, 0.05)
        for i in range(5):
            _bolt(k, cr, (-0.24 + 0.1 * i, -0.62, 0.3 + 0.02 * (i % 2)), (0, 1, 0.0), 7, s)


def skeletons(k, root, level):
    at = my.at_ground
    if level == 6:
        for r, turn, ang, L in ((2.3, 60, 30, 1.0), (2.45, -95, 160, 0.9), (2.6, 115, -40, 0.85), (2.2, 15, 210, 0.8)):
            my.bird(k, root, at(r, turn), math.radians(ang), L, "goose", mat=BONE, sink=0.35)
    else:
        q = at(2.55, 75)
        my.bird(k, root, q, math.atan2(q.y, q.x) + math.radians(100), 2.4, "moa", mat=BONE, sink=0.3)
        q = at(2.5, -100)
        my.bird(k, root, q, math.atan2(q.y, q.x) - math.radians(80), 2.0, "moa", mat=BONE, sink=0.35, pose=1.0)
        my.bird(k, root, at(2.4, 20), math.radians(200), 1.0, "goose", mat=BONE, sink=0.35)


# -- the creature on the turret -----------------------------------------------------------------
def creature(k, t, level, s):
    if level == 6:
        _falcon_body(k, t)
        _falcon_head(k, t)
        _tail(k, t, "iron_black", "silver")
    else:
        _eagle_skeleton(k, t)
        _eagle_skull(k, t)
        _tail(k, t, None, "silver")
        # the soul condenser on a bracket at the left of the stock feeds the skeins
        b = Vector((-0.5, -0.55, 1.28))
        k.beam("cond_bracket", (-0.12, -0.55, 1.38), b + Vector((0.05, 0, 0.04)), (0.06, 0.06), "silver", parent=t,
               bevel=0.004)
        zt = _z(FRAME_Y) + 0.42
        my.condenser(k, t, b, hgt=0.72, r=0.1,
                     pipe=[Vector((-0.5, -0.4, 2.1)), Vector((-0.48, 0.3, zt + 0.25)), Vector((-SKEIN_X, FRAME_Y, zt + 0.2))])
        for sx in (-1, 1):                                # soul glows in glass sleeves round the skeins
            zb = _z(FRAME_Y) - 0.36
            k.cylinder("skein_glass", 0.135, zt - zb - 0.1, (sx * SKEIN_X, FRAME_Y, zb + 0.05), "glass_clear", segs=20,
                       parent=t, bevel=False)
            k.cylinder("skein_soul", 0.06, zt - zb - 0.14, (sx * SKEIN_X + 0.0, FRAME_Y - 0.0, zb + 0.07), "soul_core",
                       segs=12, parent=t, bevel=False)


BODY = [(-1.95, 0.1, 0.08, 1.33), (-1.7, 0.16, 0.11, 1.32), (-1.2, 0.27, 0.15, 1.3), (-0.6, 0.35, 0.165, 1.3),
        (0.0, 0.36, 0.165, 1.3), (0.35, 0.32, 0.15, 1.31), (0.6, 0.24, 0.13, 1.33)]   # y, half-width, half-height, z


def _falcon_body(k, t):
    pts = [Vector((0, y, z)) for y, w, h, z in BODY]
    rad = [max(w, h) for y, w, h, z in BODY]
    fl = [(w / max(w, h), h / max(w, h)) for y, w, h, z in BODY]
    _sweep(k, t, pts, rad, "iron_black", flats=fl, n=20, name="falcon_body")
    # rows of silver feather scales on the flanks, overlapping toward the tail
    for i in range(11):
        y = 0.5 - 0.22 * i
        w = _tabw(y)
        for sx in (-1, 1):
            for j, f in enumerate((0.4, 0.7, 1.0)):
                ang = math.radians(10 + 32 * j)
                p = Vector((sx * w * math.cos(ang) * 1.0, y - 0.05 * j, _tabz(y) + _tabh(y) * math.sin(ang) * 0.9))
                sc = _ball(k, t, p, 0.1 - 0.003 * i, "silver", subdiv=1)
                sc.scale = (0.55, 1.0, 0.3)
                sc.rotation_euler = (0.25, sx * (0.6 + 0.4 * j), 0)
    # breast: pale silver bars across the chest under the frame
    for i in range(4):
        y = 0.35 + 0.08 * i
        k.torus("breast_bar", 0.24 - 0.02 * i, 0.012, (0, y, 1.3), "silver_satin", rot=(math.pi / 2, 0, 0), parent=t,
                segs=20, tube_segs=4)


def _tab(y, idx):
    for (y0, *a0), (y1, *a1) in zip(BODY, BODY[1:]):
        if y0 <= y <= y1:
            f = (y - y0) / (y1 - y0)
            return a0[idx] + (a1[idx] - a0[idx]) * f
    return BODY[0][idx + 1] if y < BODY[0][0] else BODY[-1][idx + 1]


def _tabw(y):
    return _tab(y, 0)


def _tabh(y):
    return _tab(y, 1)


def _tabz(y):
    return _tab(y, 2)


NECK0 = Vector((0, 0.6, 1.34))
HEAD = Vector((0, 1.32, 1.37))
HS = 1.45                             # the head is drawn bigger so it reads


def _falcon_head(k, t):
    _sweep(k, t, [NECK0, Vector((0, 0.95, 1.36)), HEAD - Vector((0, 0.12, 0))], [0.13, 0.12, 0.15], "iron_black",
           flats=[(1.0, 0.85)] * 3, n=16, name="falcon_neck")
    h = _ball(k, t, HEAD, 0.15 * HS, "black_gloss", subdiv=3)          # the dark hood
    h.scale = (0.95, 1.1, 0.9)
    for sx in (-1, 1):
        ch = _ball(k, t, HEAD + Vector((sx * 0.085, 0.04, -0.05)) * HS, 0.085 * HS, "silver_satin", subdiv=2)   # pale cheek
        ch.scale = (0.45, 1.0, 0.9)
        ms = _ball(k, t, HEAD + Vector((sx * 0.112, 0.05, -0.06)) * HS, 0.06 * HS, "iron_black", subdiv=2)       # the moustache
        ms.scale = (0.3, 0.45, 1.2)
        k.torus("eye_ring", 0.034 * HS, 0.012, HEAD + Vector((sx * 0.115, 0.07, 0.025)) * HS, "gold_trim",
                rot=(0, math.pi / 2, 0), parent=t, segs=16, tube_segs=4)
        _ball(k, t, HEAD + Vector((sx * 0.11, 0.07, 0.025)) * HS, 0.03 * HS, "black_gloss", subdiv=2)
    th = _ball(k, t, HEAD + Vector((0, -0.02, -0.08)) * HS, 0.1 * HS, "silver_satin", subdiv=2)
    th.scale = (0.8, 1.0, 0.7)
    # the hooked beak: cere, upper mandible with its tomial tooth, the lower mandible
    k.cylinder("cere", 0.05 * HS, 0.04 * HS, HEAD + Vector((0, 0.15, -0.0)) * HS, "gold_trim", segs=14, rot=(-math.pi / 2, 0, 0),
               parent=t)
    _sweep(k, t, [HEAD + Vector((0, 0.17, 0.0)) * HS, HEAD + Vector((0, 0.25, -0.02)) * HS, HEAD + Vector((0, 0.3, -0.07)) * HS,
                  HEAD + Vector((0, 0.28, -0.13)) * HS], [0.05 * HS, 0.04 * HS, 0.025 * HS, 0.006], "silver", flats=[(0.75, 1.0)] * 4, n=12,
           name="beak")
    _sweep(k, t, [HEAD + Vector((0, 0.15, -0.06)) * HS, HEAD + Vector((0, 0.23, -0.085)) * HS], [0.03 * HS, 0.012 * HS], "silver_satin",
           flats=[(0.8, 0.6)] * 2, n=10, name="lower_mandible")


def _tail(k, t, body_mat, feather):
    """A fanned tail of twelve rectrices behind the windlass."""
    root = Vector((0, -1.98, 1.32))
    if body_mat:
        _ball(k, t, root, 0.1, body_mat, subdiv=2).scale = (1.4, 1.0, 0.7)
    else:                                                # the pygostyle and the last free caudals
        for i in range(4):
            _ball(k, t, root + Vector((0, 0.12 - 0.05 * i, 0.01 * i)), 0.04, BONE, subdiv=1)
        _sweep(k, t, [root, root + Vector((0, -0.1, 0.06))], [0.05, 0.02], BONE, flats=[(0.35, 1.0)] * 2, n=8,
               name="pygostyle")
    for i in range(12):
        a = math.radians(-34 + 68 * i / 11)
        d = Vector((math.sin(a), -math.cos(a), -0.06)).normalized()
        L = 0.72 - 0.08 * abs(i - 5.5) / 5.5
        k.beam("rectrix", root + d * 0.05 + Vector((0, 0, 0.004 * i)), root + d * L + Vector((0, 0, 0.004 * i)),
               (0.1, 0.012), feather, section_end=(0.075, 0.008), parent=t, bevel=False)
        if body_mat:                                     # a dark subterminal band on each
            p = root + d * (L - 0.1) + Vector((0, 0, 0.004 * i + 0.006))
            k.beam("tail_band", p, p + d * 0.04, (0.098, 0.006), "iron_black", parent=t, bevel=False)


def _eagle_skeleton(k, t):
    """The eagle's trunk skeleton round the stock: the column under the case, ribs with uncinate
    processes curling down round the sides to the sternum, the furcula and coracoids at the frame."""
    col = []
    for i in range(16):
        y = -1.9 + 2.45 * i / 15
        col.append(Vector((0, y, 1.27)))
    bead, br = [], []
    for i in range(len(col) - 1):
        bead += [col[i], col[i].lerp(col[i + 1], 0.5)]
        br += [0.055, 0.035]
    _sweep(k, t, bead + [col[-1]], br + [0.055], BONE, n=10, name="eagle_column")
    for i in range(7):                                   # ribs: vertebral + sternal parts, uncinate processes
        y = -0.95 + 0.2 * i
        for sx in (-1, 1):
            arc = [Vector((sx * (0.06 + 0.3 * math.sin(a)), y - 0.06 * math.sin(a), 1.32 - 0.16 * (1 - math.cos(a))))
                   for a in [math.radians(15 + 150 * j / 10) for j in range(11)]]
            _bone(k, t, arc, 0.022, 0.016, BONE, "rib", n=6)
            q = arc[4]
            _bone(k, t, [q, q + Vector((sx * 0.02, -0.12, 0.02))], 0.011, 0.004, BONE, "uncinate", n=5)
    _sweep(k, t, [Vector((0, -1.0, 1.17)), Vector((0, -0.2, 1.15)), Vector((0, 0.45, 1.18))], [0.06, 0.08, 0.05], BONE,
           flats=[(2.6, 0.4)] * 3, n=12, name="sternum")
    _sweep(k, t, [Vector((0, -0.7, 1.14)), Vector((0, 0.0, 1.13)), Vector((0, 0.5, 1.16))], [0.004, 0.006, 0.004], BONE,
           flats=[(1.0, 4.0)] * 3, n=8, name="keel")
    for sx in (-1, 1):
        _bone(k, t, [Vector((sx * 0.1, 0.5, 1.18)), Vector((sx * 0.22, 0.62, 1.4))], 0.03, 0.025, BONE, "coracoid", n=8)
        _bone(k, t, [Vector((sx * 0.22, 0.6, 1.42)), Vector((sx * 0.25, -0.2, 1.4))], 0.022, 0.01, BONE, "scapula", n=6)
    _bone(k, t, [Vector((-0.2, 0.62, 1.42)), Vector((-0.09, 0.66, 1.2)), Vector((0.0, 0.68, 1.15)),
                 Vector((0.09, 0.66, 1.2)), Vector((0.2, 0.62, 1.42))], 0.02, 0.02, BONE, "furcula", n=6)
    # synsacrum with the pelvis at the back
    for sx in (-1, 1):
        _sweep(k, t, [Vector((sx * 0.03, -1.55, 1.3)), Vector((sx * 0.16, -1.35, 1.32)), Vector((sx * 0.12, -1.05, 1.31))],
               [0.03, 0.08, 0.03], BONE, flats=[(1.0, 0.3)] * 3, n=8, name="ilium")
    my.mound  # noqa


SKULL = Vector((0, 1.3, 1.38))
KS = 1.6                              # Haast's eagle's skull drawn big: its beak is the mark


def _eagle_skull(k, t):
    """Haast's eagle skull: a narrow braincase, a big orbit with its scleral ring, and the deep,
    heavy hooked beak (bony premaxilla), the mandible below; the neck's cervicals behind."""
    pts = [Vector((0, 0.55 + 0.05 * i, 1.33 + 0.012 * math.sin(i))) for i in range(13)]
    bead, br = [], []
    for i in range(len(pts) - 1):
        bead += [pts[i], pts[i].lerp(pts[i + 1], 0.5)]
        br += [0.06, 0.035]
    _sweep(k, t, bead + [pts[-1]], br + [0.06], BONE, n=10, name="cervicals")
    bc = _ball(k, t, SKULL, 0.15 * KS, BONE, subdiv=3)
    bc.scale = (0.85, 1.1, 0.85)
    for sx in (-1, 1):
        o = SKULL + Vector((sx * 0.1, 0.06, 0.02)) * KS
        k.torus("scleral_ring", 0.055 * KS, 0.02, o, BONE, rot=(0, math.pi / 2, 0), parent=t, segs=16, tube_segs=5)
        _ball(k, t, o - Vector((sx * 0.02, 0, 0)), 0.045 * KS, "soul_core", subdiv=2)   # souls in the empty orbit
    _sweep(k, t, [SKULL + Vector((0, 0.1, 0.03)) * KS, SKULL + Vector((0, 0.24, 0.02)) * KS, SKULL + Vector((0, 0.36, -0.04)) * KS,
                  SKULL + Vector((0, 0.38, -0.14)) * KS, SKULL + Vector((0, 0.33, -0.19)) * KS],
           [0.09 * KS, 0.08 * KS, 0.055 * KS, 0.025 * KS, 0.006], BONE, flats=[(0.6, 1.0)] * 5, n=14, name="premaxilla")
    _ball(k, t, SKULL + Vector((0, 0.22, 0.05)) * KS, 0.022 * KS, "iron_black", subdiv=1)        # the bony nostril
    _sweep(k, t, [SKULL + Vector((0, 0.02, -0.1)) * KS, SKULL + Vector((0, 0.2, -0.12)) * KS, SKULL + Vector((0, 0.3, -0.12)) * KS],
           [0.04 * KS, 0.03 * KS, 0.012 * KS], BONE, flats=[(0.9, 0.6)] * 3, n=10, name="mandible")


def wing(k, t, level, s, sx, a0, d):
    """The wing on one bow arm (built cocked; the caller parents it to the arm pivot)."""
    objs = []
    a0 = Vector(a0)
    d = Vector(d)
    up = UP
    if level == 7:                                       # wing skeleton laid along the arm
        el, wr, hd, tip = (a0 + d * ARM_L * f for f in (0.42, 0.78, 0.93, 1.06))
        objs.append(_bone(k, t, [a0 + d * 0.06 + up * 0.11, el + up * 0.1], 0.06, 0.05, BONE, "humerus", n=10))
        objs.append(_ball(k, t, el + up * 0.1, 0.07, BONE, subdiv=2))
        side = up.cross(d).normalized()
        objs.append(_bone(k, t, [el + up * 0.1, wr + up * 0.1], 0.035, 0.03, BONE, "ulna", n=8))
        objs.append(_bone(k, t, [el + up * 0.08 + side * 0.05, wr + up * 0.08 + side * 0.04], 0.022, 0.02, BONE, "radius",
                          n=8))
        objs.append(_ball(k, t, wr + up * 0.1, 0.05, BONE, subdiv=2))
        objs.append(_bone(k, t, [wr + up * 0.1, hd + up * 0.09], 0.035, 0.03, BONE, "carpometacarpus", n=8))
        objs.append(_bone(k, t, [hd + up * 0.09, tip + up * 0.07], 0.022, 0.004, BONE, "digit", n=8))
        fm, n_f = "silver", 14
    else:
        objs.append(k.tube("wing_edge", a0 + d * 0.1 + up * 0.09, a0 + d * (ARM_L + 0.02) + up * 0.06, 0.03, "silver",
                           radius_end=0.018, parent=t, segs=10, bevel=False))
        for i in range(6):                               # coverts: rows of small silver scales over the arm
            p = a0 + d * (0.2 + 0.16 * i) + up * 0.095
            sc = _ball(k, t, p, 0.07, "silver", subdiv=1)
            sc.scale = (1.0, 0.6, 0.25)
            sc.rotation_euler = (0, 0, math.atan2(d.y, d.x))
            objs.append(sc)
        fm, n_f = "silver", 13
    back_in = Vector((sx * 0.25, -1.0, 0)).normalized()
    out = Vector((sx * 1.0, -0.3, 0)).normalized()
    for i in range(n_f):
        f = i / (n_f - 1)
        root = a0 + d * ARM_L * (0.12 + 0.9 * f) + up * (0.06 - 0.004 * i)
        fd = back_in.lerp(out, f ** 1.6).normalized()
        L = (0.42 + 0.5 * f ** 1.5 - (0.12 if i == n_f - 1 else 0.0)) * 1.55
        if level == 7:
            L *= 1.1
        w0 = 0.22 if f < 0.6 else 0.17
        o = k.beam("feather", root, root + fd * L - up * 0.04 * f, (w0, 0.016), fm, section_end=(0.07, 0.01), parent=t,
                   bevel=False)
        objs.append(o)
        if f < 0.85:                                     # a row of coverts over the feather roots
            objs.append(k.beam("covert", root + up * 0.02, root + fd * L * 0.45 - up * 0.01 + up * 0.02, (w0 * 1.1, 0.014),
                               fm if level == 6 else BONE, section_end=(w0 * 0.7, 0.01), parent=t, bevel=False))
        objs.append(k.tube("rachis", root + up * 0.01, root + fd * L * 0.92 - up * 0.04 * f + up * 0.01, 0.007,
                           "iron_black" if level == 6 else BONE, parent=t, segs=5, bevel=False))
    return objs


def drum_magazine(k, t, level, s, zs):
    """A revolving drum of six bolts over the trough (in place of the hopper). The bottom chamber
    lies in line with the trough; a star wheel on the front plate is stepped one chamber per shot
    by an index rod from the slider."""
    y0, y1 = CLAW_Y0 + 0.25, CLAW_Y0 + 0.9
    zc = zs + 0.27
    R = 0.2
    yc = (y0 + y1) / 2
    zcy = zc + (yc - CLAW_Y0) * math.tan(TILT)
    for y in (y0, y1):
        k.cylinder("drum_plate", R + 0.06, 0.04, (0, y, zc + (y - CLAW_Y0) * math.tan(TILT)), "silver", segs=24,
                   rot=(-math.pi / 2, 0, 0), parent=t)
    k.tube("drum_axle", (0, y0 - 0.12, zc + (y0 - 0.12 - CLAW_Y0) * math.tan(TILT)),
           (0, y1 + 0.08, zc + (y1 + 0.08 - CLAW_Y0) * math.tan(TILT)), 0.03, "silver", parent=t, segs=10, bevel=False)
    k.tube("drum_body", (0, y0, zcy - (yc - y0) * math.tan(TILT)), (0, y1, zcy + (y1 - yc) * math.tan(TILT)), R * 0.62,
           "iron_black", parent=t, segs=6, bevel=0.01)
    for sx in (-1, 1):                                    # forks from the case up to the axle
        k.beam("drum_fork", (sx * 0.15, y0 - 0.1, zs - 0.08), (sx * 0.08, y0 - 0.1, zc + (y0 - 0.1 - CLAW_Y0) * math.tan(TILT)),
               (0.04, 0.05), "silver", parent=t, bevel=0.004)
        k.beam("drum_fork", (sx * 0.15, y1 + 0.05, zs - 0.06), (sx * 0.08, y1 + 0.05, zc + (y1 + 0.05 - CLAW_Y0) * math.tan(TILT)),
               (0.04, 0.05), "silver", parent=t, bevel=0.004)
    for i in range(6):                                    # the star wheel and the chambers
        a = 2 * math.pi * i / 6 + math.pi / 6
        off = Vector((math.cos(a) * R * 0.72, 0, math.sin(a) * R * 0.72))
        k.box("star_tooth", (0.05, 0.03, 0.09), Vector((0, y1 + 0.05, zc + (y1 + 0.05 - CLAW_Y0) * math.tan(TILT))) + off * 1.35,
              "silver", rot=(0, -a, 0), parent=t, bevel=False)
        if abs(math.sin(a) + 1) < 0.05:                    # the bottom chamber is the one in the trough
            continue
        _bolt(k, t, Vector((0, CLAW_Y0 + 0.02, zc)) + off, (0, 1, math.tan(TILT)), level, s)
    k.tube("index_rod", (0.12, y1 + 0.06, zc - R * 0.9), (0.12, y1 + 0.3, zs - 0.02), 0.012, "silver", parent=t, segs=6,
           bevel=False)
