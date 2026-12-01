"""Scorpion levels 6 and 7 (SOP 7a): the silver scorpion, then the husk of Pulmonoscorpius.

6  The machine becomes a living silver scorpion: the stock is its body (a carapace and seven
   tergites under it, black joints between), the two level arms are its pedipalps with a chela at
   each tip, its tail (five metasomal segments, the venom bulb and the sting) arches up from the
   back over the stock, and its eight walking legs grip a silver ring that turns on top of a tall
   pedestal of jet stone girt with silver thorns. New mechanism: a revolving drum of four bolts on
   the right of the stock (faster). Ammo: bolts held up by silver chelae on a jet sill. Ground:
   small silver scorpions half in the soil.
7  Pulmonoscorpius kirktonensis (the 70 cm scorpion of the Carboniferous), drawn as a giant: its
   empty husk in silver bone stands on its own eight legs as the stand, glowing from inside; the
   machine turns on its back. The pedipalps, the tergites under the stock and the tail are bone;
   the sting is a glass bulb holding a coil of souls (the condenser: stronger), piped to the
   skeins, and carries the fore-sight ring. Ammo: two great chelae as a cradle. Ground: the husk
   of an Arthropleura, the giant millipede.
"""
import math

from mathutils import Vector

from . import _myth as my
from .harpoon import _ball, _bone, _sweep
from .trebuchet import ground_spot

BONE = my.BONE
S = "silver"
J = "black_gloss"
TOP = 1.8               # top of the stand (= 1.2 + H in scorpion.py)


def _mat(level, alive, dead):
    return alive if level == 6 else dead


# -- the static stand ------------------------------------------------------------------------------
def base(k, root, level, s):
    if level == 6:
        my.jet_plinth(k, root, 1.05, 0.9, 0.3, sides=10)
        k.cylinder("jet_column", 0.44, TOP - 0.36, (0, 0, 0.34), my.JET, segs=10, radius_top=0.36, parent=root,
                   bevel=0.015)
        k.cylinder("jet_capital", 0.36, 0.08, (0, 0, TOP - 0.06), my.JET, segs=10, radius_top=0.42, parent=root,
                   bevel=0.01)
        for z, r in ((0.95, 0.4), (1.5, 0.375)):
            k.torus("thorn_band", r + 0.01, 0.025, (0, 0, z), S, parent=root, segs=40, tube_segs=6)
            my.thorns(k, root, (0, 0, 0), r, z, n=14, L=0.2, droop=-0.04, rb=0.03, phase=0.5 * (z > 1))
        my.thorns(k, root, (0, 0, 0), 1.0, 0.18, n=16, L=0.22, droop=0.02, rb=0.035)
        my.scale_ring(k, root, TOP + 0.02, 0.34, n=18, size=0.06)
    else:
        _husk_stand(k, root)
    k.cylinder("turn_plate", 0.26, 0.05, (0, 0, TOP), S, segs=24, parent=root)
    # the traverse kit of levels 3-5, kept: ground rail, gear ring, ball race
    R = 2.05
    k.torus("rail", R, 0.035, (0, 0, 0.07), S, parent=root, segs=96, tube_segs=6)
    for i in range(24):
        a = 2 * math.pi * i / 24
        d = Vector((math.cos(a), math.sin(a), 0))
        k.box("sleeper", (0.34, 0.1, 0.05), d * R + Vector((0, 0, 0.025)), my.JET if level == 6 else BONE,
              rot=(0, 0, a), parent=root, bevel=0.004)
    k.cylinder("traverse_ring", 0.5, 0.06, (0, 0, TOP - 0.1), S, segs=48, parent=root)
    for i in range(36):
        a = 2 * math.pi * i / 36
        d = Vector((math.cos(a), math.sin(a), 0))
        k.box("tooth", (0.05, 0.03, 0.06), d * 0.52 + Vector((0, 0, TOP - 0.07)), S, rot=(0, 0, a), parent=root,
              bevel=False)
    for i in range(18):
        a = 2 * math.pi * i / 18
        _ball(k, root, (0.3 * math.cos(a), 0.3 * math.sin(a), TOP + 0.08), 0.05, S, subdiv=2)


def _husk_stand(k, root):
    """L7: the empty husk of Pulmonoscorpius standing on its eight legs, head toward +X (over the feed
    hatch), the soul light inside it; a short column from its back carries the gear ring."""
    zb = 1.2
    k.cylinder("husk_neck", 0.3, TOP - zb - 0.2, (0, 0, zb + 0.15), BONE, segs=20, radius_top=0.34, parent=root)
    for i in range(3):
        k.torus("neck_ring", 0.32 + 0.01 * i, 0.03, (0, 0, zb + 0.3 + i * 0.1), BONE, parent=root, segs=24,
                tube_segs=5)
    # carapace (prosoma) at +X, seven tergites behind it, gaps of soul light between
    pro = _ball(k, root, (0.55, 0, zb + 0.05), 0.4, BONE, subdiv=3)
    pro.scale = (0.95, 1.05, 0.42)
    for sx in (-1, 1):                                       # median and lateral eyes
        _ball(k, root, (0.72, sx * 0.07, zb + 0.2), 0.035, "soul_core", subdiv=2)
        for j in range(3):
            _ball(k, root, (0.88 - 0.04 * j, sx * (0.25 + 0.02 * j), zb + 0.1), 0.02, "soul_core", subdiv=1)
    for i in range(7):
        x = 0.12 - i * 0.2
        w = 0.5 - 0.035 * max(0, i - 3) ** 1.4
        tg = _ball(k, root, (x, 0, zb + 0.02), w, BONE, subdiv=3)
        tg.scale = (0.24, 1.0, 0.36)
        k.box("soul_gap", (0.05, w * 1.6, 0.12), (x - 0.1, 0, zb + 0.02), "soul_core", parent=root, bevel=False)
    _ball(k, root, (-0.4, 0, zb - 0.1), 0.42, "soul_smoke", subdiv=2).scale = (1.9, 1.0, 0.5)
    # a short metasoma, broken off and curled under the back (the machine carries the living tail)
    pts = [Vector((-1.25, 0, zb)), Vector((-1.5, 0.05, zb - 0.25)), Vector((-1.45, 0.1, zb - 0.55))]
    for a, b in zip(pts, pts[1:]):
        seg = _ball(k, root, a.lerp(b, 0.5), 0.13, BONE, subdiv=2)
        seg.scale = (1.0, 0.9, 1.6)
    # eight walking legs, splayed on both sides; none toward the feed hatch at 0 deg
    for side in (-1, 1):
        for j, deg in enumerate((40, 68, 112, 140)):
            a = math.radians(side * deg)
            nv = Vector((math.cos(a), math.sin(a), 0))
            hip = Vector((0.55 - j * 0.28, side * 0.32, zb))
            knee = nv * 1.02 + Vector((0, 0, 1.5))
            ankle = nv * 1.28 + Vector((0, 0, 0.42))
            foot = nv * 1.3 + Vector((0, 0, 0.0))
            _bone(k, root, [hip, hip.lerp(knee, 0.5) + Vector((0, 0, 0.12)), knee], 0.07, 0.055, BONE, "femur", n=6)
            _ball(k, root, knee, 0.075, BONE, subdiv=2)
            _bone(k, root, [knee, knee.lerp(ankle, 0.5) + nv * 0.05, ankle], 0.055, 0.04, BONE, "tibia", n=6)
            _ball(k, root, ankle, 0.05, BONE, subdiv=1)
            _bone(k, root, [ankle, foot + Vector((0, 0, 0.05))], 0.04, 0.02, BONE, "tarsus", n=4)
            my.mound(k, root, foot, 0.12, 0.04)


# -- on the turret ---------------------------------------------------------------------------------
def chela(k, t, tip, d, level):
    """A pedipalp's chela at the end of a level arm: the hand (manus) and the two fingers, pointing
    forward and out. Returns the parts (they ride with the arm)."""
    M = _mat(level, S, BONE)
    tip = Vector(tip)
    sx = 1 if d.x > 0 else -1
    f = Vector((sx * 0.35, 1.0, 0.0)).normalized()
    hand = tip + f * 0.2
    parts = [_ball(k, t, hand, 0.17, M, subdiv=3)]
    parts[0].scale = (0.75, 1.5, 0.6)
    parts[0].rotation_euler = (0, 0, math.atan2(-f.x, f.y))
    side = Vector((-f.y, f.x, 0)) * sx
    for g, z in ((0.02, 0.04), (-0.02, -0.04)):                      # fixed and movable finger, slightly open
        a = hand + f * 0.22 + Vector((0, 0, z))
        b = a + f * 0.42 + side * (0.06 if z > 0 else -0.02) + Vector((0, 0, z * 1.5))
        c = b + f * 0.08 - side * 0.06
        parts.append(_bone(k, t, [a, b, c], 0.06, 0.012, M, "chela_finger", n=6))
    if level == 6:
        parts.append(k.torus("chela_band", 0.11, 0.015, hand + f * 0.2, J, rot=(math.pi / 2, 0, math.atan2(-f.x, f.y)),
                             parent=t, segs=16, tube_segs=4))
    parts.append(_ball(k, t, tip, 0.1, J if level == 6 else BONE, subdiv=2))   # the patella joint
    return parts


def creature(k, t, level, s, z_of):
    """Body under the stock, the eight legs (6), the tail with its sting, the bolt drum."""
    M = _mat(level, S, BONE)
    # carapace and tergites wrapping the underside of the stock, joints between
    pro = _ball(k, t, (0, 0.55, 2.02), 0.34, M, subdiv=3)
    pro.scale = (1.1, 1.25, 0.5)
    for sx in (-1, 1):
        _ball(k, t, (sx * 0.12, 0.88, 2.1), 0.035, J if level == 6 else "soul_core", subdiv=2)
    for i in range(7):
        y = 0.12 - i * 0.3
        w = 0.4 - 0.02 * max(0, i - 3) ** 1.5
        tg = _ball(k, t, (0, y, 1.98 + 0.01 * i), w, M, subdiv=3)
        tg.scale = (1.0, 0.42, 0.42)
        k.torus("tergite_joint", w * 0.86, 0.03, (0, y - 0.15, 1.98 + 0.01 * i), J if level == 6 else "soul_core",
                rot=(math.pi / 2, 0, 0), parent=t, segs=24, tube_segs=5)
    if level == 6:
        k.torus("leg_ring", 0.6, 0.04, (0, 0, TOP + 0.07), S, parent=t, segs=40, tube_segs=6)
        for side in (-1, 1):                                  # four walking legs a side, gripping the ring
            for j in range(4):
                hip = Vector((side * 0.3, 0.45 - j * 0.3, 1.98))
                fa = math.atan2(hip.y, hip.x)
                foot = Vector((0.6 * math.cos(fa), 0.6 * math.sin(fa), TOP + 0.1))
                knee = hip + Vector((side * 0.42, 0.06 * (1.5 - j), 0.32))
                ankle = foot + Vector((side * 0.16, 0, 0.12))
                _bone(k, t, [hip, knee], 0.05, 0.04, S, "leg_femur", n=4)
                _ball(k, t, knee, 0.05, J, subdiv=2)
                _bone(k, t, [knee, ankle], 0.04, 0.03, S, "leg_tibia", n=4)
                _ball(k, t, ankle, 0.035, J, subdiv=1)
                _bone(k, t, [ankle, foot], 0.03, 0.012, S, "leg_tarsus", n=4)
    # the tail: five metasomal segments from behind the winch, up and over the stock, the sting forward
    path = [Vector((0, -2.3, 2.05)), Vector((0, -2.55, 2.5)), Vector((0, -2.58, 3.0)), Vector((0, -2.35, 3.45)),
            Vector((0, -1.92, 3.7)), Vector((0, -1.48, 3.62))]
    rad = [0.15, 0.145, 0.14, 0.135, 0.13]
    for i, (a, b) in enumerate(zip(path, path[1:])):
        d = b - a
        seg = _sweep(k, t, [a + d * 0.04, a + d * 0.5, b - d * 0.04], [rad[i] * 0.8, rad[i], rad[i] * 0.85], M, n=14,
                     name="metasoma")
        for sx in (-1, 1):                                    # the paired dorsal keels of each segment
            k.beam("keel", a + d * 0.15 + Vector((sx * 0.08, 0, 0)) + d.cross(Vector((1, 0, 0))).normalized() * -0.1,
                   b - d * 0.15 + Vector((sx * 0.08, 0, 0)) + d.cross(Vector((1, 0, 0))).normalized() * -0.1,
                   (0.025, 0.04), J if level == 6 else BONE, parent=t, bevel=False)
        _ball(k, t, b, rad[i] * 0.7, J if level == 6 else "soul_core", subdiv=2)
    vc = Vector((0, -1.25, 3.48))                             # vesicle (venom bulb) and the aculeus
    if level == 6:
        v = _ball(k, t, vc, 0.19, S, subdiv=3)
        v.scale = (0.85, 1.25, 0.9)
    else:                                                     # a glass bulb: the soul coil inside
        v = _ball(k, t, vc, 0.21, "glass_clear", subdiv=3)
        v.scale = (0.85, 1.25, 0.9)
        _ball(k, t, vc, 0.12, "soul_core", subdiv=2).scale = (0.8, 1.3, 0.8)
        coil = [vc + Vector((0.14 * math.cos(u), -0.18 + 0.36 * u / (2 * math.pi * 5), 0.14 * math.sin(u)))
                for u in [2 * math.pi * 5 * i / 80 for i in range(81)]]
        my._rope(k, t, coil, 0.009, "copper", "sting_coil")
        for y in (-0.22, 0.22):
            k.torus("bulb_hoop", 0.16, 0.014, vc + Vector((0, y, 0)), S, rot=(math.pi / 2, 0, 0), parent=t, segs=18,
                    tube_segs=4)
        sk = Vector((0.55, 1.15, z_of(1.15) + 0.5))          # the pipe down to the right upright skein
        my._rope(k, t, [vc + Vector((0.12, -0.1, 0.05)), Vector((0.35, -0.6, 3.4)), Vector((0.5, 0.3, 3.2)), sk],
                 0.016, "copper", "soul_pipe")
    ac = [vc + Vector((0, 0.2, -0.05)), vc + Vector((0, 0.42, -0.12)), vc + Vector((0, 0.55, -0.3))]
    _bone(k, t, ac, 0.07, 0.004, J if level == 6 else BONE, "aculeus", n=8)
    if level == 7:                                            # the tail is the sight: a ring at the sting
        k.torus("sting_sight", 0.07, 0.012, ac[-1] + Vector((0, 0.02, 0.1)), S, rot=(math.pi / 2, 0, 0), parent=t,
                segs=16, tube_segs=4)
    _drum(k, t, level, z_of)


def _drum(k, t, level, z_of):
    """A revolving drum of four bolts on the right of the stock; a star wheel turns it, a feed arm
    swings each bolt into the channel."""
    y0, y1 = -0.45, 0.55
    c = Vector((0.4, (y0 + y1) / 2, z_of(0.05) + 0.1))
    k.cylinder("drum_case", 0.17, y1 - y0, c - Vector((0, (y1 - y0) / 2, 0)), "iron_black", segs=8,
               rot=(-math.pi / 2, 0, 0), parent=t, bevel=0.008)
    for y in (y0, y1):
        k.cylinder("drum_end", 0.19, 0.03, Vector((c.x, y - 0.015, c.z)), S, segs=24, rot=(-math.pi / 2, 0, 0), parent=t)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        p = Vector((c.x + 0.1 * math.cos(a), 0, c.z + 0.1 * math.sin(a)))
        k.tube("drum_bolt", (p.x, y0 - 0.5, p.z), (p.x, y1 + 0.05, p.z), 0.022, J, parent=t, segs=8, bevel=False)
        k.cylinder("drum_head", 0.04, 0.32, (p.x, y1 + 0.05, p.z), S, segs=4, rot=(-math.pi / 2, 0, 0),
                   radius_top=0.002, parent=t, bevel=False)
        for v in range(3):
            g = 2 * math.pi * v / 3
            n = Vector((math.cos(g), 0, math.sin(g)))
            k.beam("drum_vane", Vector((p.x, y0 - 0.45, p.z)) + n * 0.04, Vector((p.x, y0 - 0.15, p.z)) + n * 0.04,
                   (0.006, 0.06), S, parent=t, bevel=False, section_end=(0.005, 0.04))
    k.cylinder("star_wheel", 0.12, 0.03, Vector((c.x, y0 - 0.06, c.z)), S, segs=6, rot=(-math.pi / 2, 0, 0), parent=t)
    for y in (y0 + 0.1, y1 - 0.1):
        k.beam("drum_bracket", Vector((0.16, y, z_of(y) - 0.12)), Vector((c.x - 0.1, y, c.z - 0.08)), (0.05, 0.05), S,
               parent=t, bevel=False)
    k.beam("feed_arm", Vector((c.x - 0.1, y0 - 0.1, c.z + 0.05)), Vector((0.08, -0.9, z_of(-0.9) + 0.12)), (0.035, 0.03),
           S, parent=t, bevel=False)


# -- ammo and ground --------------------------------------------------------------------------------
def ammo(k, root, level, s, bolt):
    c = ground_spot(2.95, -42)
    rot = Vector((c.x, c.y, 0)).to_track_quat("Y", "Z").to_euler()
    g = k.empty("rack", c, parent=root)
    g.rotation_euler = (0, 0, rot.z + math.pi / 2)
    if level == 6:
        k.box("rack_sill", (0.5, 1.4, 0.1), (0, 0, 0.05), my.JET, parent=g, bevel=0.01)
        for y in (-0.45, 0.45):                               # a silver chela standing up at each end, open
            _ball(k, g, (0, y, 0.25), 0.12, S, subdiv=2).scale = (0.7, 0.7, 1.4)
            for sx in (-1, 1):
                _bone(k, g, [Vector((sx * 0.04, y, 0.38)), Vector((sx * 0.16, y, 0.55)), Vector((sx * 0.1, y, 0.7))],
                      0.045, 0.01, S, "rack_finger", n=6)
        zb = 0.5
    else:
        for y in (-0.45, 0.45):                               # two great bone chelae lying as a cradle
            e = k.empty("cradle_chela", (0, y, 0), parent=g)
            _ball(k, e, (0.0, 0, 0.18), 0.22, BONE, subdiv=3).scale = (1.6, 0.55, 0.7)
            for sx in (-1, 1):
                _bone(k, e, [Vector((0.3, sx * 0.03, 0.22)), Vector((0.55, sx * 0.04, 0.3 + 0.08 * (sx > 0))),
                             Vector((0.66, 0, 0.36))], 0.06, 0.012, BONE, "cradle_finger", n=6)
            my.mound(k, g, Vector((-0.2, y, 0)), 0.22, 0.05)
        zb = 0.4
    for i in range(4):
        x = -0.12 + i * 0.08
        bolt(k, g, (x, -0.85, zb + (0.04 if i % 2 else 0.0)), (0, 1, 0))


def skeletons(k, root, level):
    at = my.at_ground
    if level == 6:
        for r, turn, ang, L in ((2.55, 55, 30, 0.5), (2.7, -85, 200, 0.45), (2.5, 130, -60, 0.4)):
            small_scorpion(k, root, at(r, turn), math.radians(ang), L, S)
    else:
        q = at(2.55, 70)
        arthropleura(k, root, q, math.atan2(q.y, q.x) + math.radians(100), 2.1)


def small_scorpion(k, root, c, ang, L, mat):
    """A small scorpion half in the soil: carapace, tergites, the curled tail, chelae, legs."""
    d = Vector((math.cos(ang), math.sin(ang), 0))
    nv = Vector((-d.y, d.x, 0))
    c = Vector(c)
    sc = L / 0.5
    z = 0.03 * sc
    _ball(k, root, c + d * 0.1 * sc + Vector((0, 0, z)), 0.07 * sc, mat, subdiv=2).scale = (1.0, 1.0, 0.45)
    for i in range(6):
        _ball(k, root, c - d * (0.03 + 0.05 * i) * sc + Vector((0, 0, z)), (0.07 - 0.004 * i) * sc, mat,
              subdiv=1).scale = (1.0, 1.0, 0.4)
    tail = [c - d * 0.3 * sc + Vector((0, 0, z)), c - d * 0.4 * sc + Vector((0, 0, z + 0.1 * sc)),
            c - d * 0.36 * sc + Vector((0, 0, z + 0.2 * sc)), c - d * 0.25 * sc + Vector((0, 0, z + 0.24 * sc)),
            c - d * 0.17 * sc + Vector((0, 0, z + 0.2 * sc))]
    _bone(k, root, tail, 0.03 * sc, 0.01 * sc, mat, "small_tail", n=10)
    _ball(k, root, tail[-1], 0.03 * sc, mat, subdiv=1)
    for s_ in (-1, 1):
        sh = c + d * 0.13 * sc + nv * s_ * 0.05 * sc + Vector((0, 0, z))
        el = sh + (d * 0.05 + nv * s_ * 0.1) * sc
        hand = el + d * 0.12 * sc
        _bone(k, root, [sh, el, hand], 0.015 * sc, 0.02 * sc, mat, "small_palp", n=4)
        _ball(k, root, hand, 0.028 * sc, mat, subdiv=1).scale = (1.0, 1.0, 0.6)
        for j in range(4):
            hip = c + d * (0.06 - 0.04 * j) * sc + nv * s_ * 0.05 * sc + Vector((0, 0, z))
            kn = hip + (nv * s_ * 0.09 + d * (0.03 - 0.02 * j)) * sc + Vector((0, 0, 0.04 * sc))
            ft = kn + (nv * s_ * 0.06 - d * 0.02 * j) * sc - Vector((0, 0, 0.06 * sc))
            _bone(k, root, [hip, kn, ft], 0.008 * sc, 0.004 * sc, mat, "small_leg", n=4)
    my.mound(k, root, c - d * 0.1 * sc, 0.2 * sc, 0.03)


def arthropleura(k, root, c, ang, L):
    """The empty husk of an Arthropleura: a long flat body of ~30 overlapping tergites with lateral
    lobes (paranota), curved on the ground, half of it under the soil; a few pairs of legs."""
    c = Vector(c)
    n = 26
    pts = []
    for i in range(n):
        t = i / (n - 1)
        a = ang + 0.9 * (t - 0.5)
        pts.append(c + Vector((math.cos(a), math.sin(a), 0)) * (t - 0.5) * L + Vector((-math.sin(a), math.cos(a), 0))
                   * 0.25 * math.sin(t * math.pi))
    for i, p in enumerate(pts):
        nx = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        yaw = math.atan2(nx.y, nx.x)
        w = 0.24 * (1 - 0.5 * abs(i / (n - 1) - 0.45) ** 1.5)
        tg = _ball(k, root, (p.x, p.y, 0.03), w, BONE, subdiv=2)
        tg.scale = (0.32, 1.0, 0.32)
        tg.rotation_euler = (0, 0, yaw)
        if i % 3 == 0 and 2 < i < n - 3:
            side = Vector((-math.sin(yaw), math.cos(yaw), 0))
            for s_ in (-1, 1):
                a = Vector((p.x, p.y, 0.04)) + side * s_ * w * 0.8
                _bone(k, root, [a, a + side * s_ * 0.12 + Vector((0, 0, 0.04)), a + side * s_ * 0.2],
                      0.016, 0.008, BONE, "husk_leg", n=4)
    hd = pts[-1] + (pts[-1] - pts[-2]).normalized() * 0.08
    _ball(k, root, (hd.x, hd.y, 0.04), 0.12, BONE, subdiv=2).scale = (1.0, 1.1, 0.5)
    my.mound(k, root, pts[2], 0.32, 0.06)
    my.mound(k, root, pts[n // 2 + 3], 0.22, 0.04)
