"""Zadnoper levels 6 and 7 (SOP 7a): the eagle-owl that looks back, then Ornimegalonyx.

The zadnoper strikes the rearmost enemy, so its creature looks backward: the wide back end of
the cone is the owl's head, its face turned to the rear.
6  The eagle-owl (Bubo bubo) alive, in jet and silver: the cone is the owl's feathered body
   (silver feather scales on black), the back end is its face (facial disc, the orange eyes, the
   hooked beak over the gate, the ear tufts); the drop weight hangs in the owl's talons from the
   tower. New mechanism: a belt of four spears strapped round the cone (faster). Base: jet
   stone ringed with silver thorns, silver scales on the turning ring. Ammo: spears fletched with
   owl feathers on a jet rack. Ground: mouse skeletons.
7  Ornimegalonyx oteroi, the metre-tall owl of Cuba, in platinum bone and soul: the head is its
   skull with the tubular scleral rings of its huge eyes lit by souls; its skeleton lies along a
   glass cone round a column of soul light (backbone, ribs to the keeled sternum, pelvis,
   pygostyle, folded wing bones); the tower is the owl's leg skeleton, its toes and talons gripping
   the deck. New mechanism: a soul condenser beside the gate (stronger). Base: a great vertebra
   for the floor, a bone platform, great ribs out of the ground at the back. Ammo: two jaws of the
   giant hutia, the owl's prey, as a cradle. Ground: a giant hutia's skeleton.
"""
import math

import bpy
from mathutils import Quaternion, Vector

from . import _myth as my
from .ballista import _keep_world
from .harpoon import _ball, _bone, _sweep
from .trebuchet import ground_spot

BONE = my.BONE
S = "silver"
J = "black_gloss"


def _Z():
    from . import zadnoper as z
    return z


def _face_frame():
    """The face looks back and a little up; returns (centre, back normal, up, side)."""
    z = _Z()
    g = z.GATE
    n = Vector((0, -0.9, 0.44)).normalized()               # facing out of the back, toward the camera's height
    side = Vector((1, 0, 0))
    up = n.cross(side).normalized() * -1
    if up.z < 0:
        up = -up
    return g - z.D * 0.02, n, up, side


# -- the head on the back end ---------------------------------------------------------------------
# The owl lies along the cone like an owl in flight seen from above: its head at the wide back end,
# its face turned to the rear, its back along the top of the cone, its folded wings down the flanks
# and its short tail at the narrow front (user 2026-12-01: shape, build and head of a real owl).
def _head_frame():
    """Head centre, face normal (back and a little up), up of the face, side."""
    z = _Z()
    n = Vector((0, -0.9, 0.44)).normalized()
    side = Vector((1, 0, 0))
    up = side.cross(n).normalized()
    if up.z < 0:
        up = -up
    hc = z.GATE - z.D * 0.22 + z.N * 0.14
    return hc, n, up, side


def head(k, t, level):
    hc, n, up, side = _head_frame()
    rot = n.to_track_quat("Z", "Y").to_euler()
    if level == 6:
        _owl_head(k, t, hc, n, up, side, rot)
    else:
        _ornimegalonyx_skull(k, t, hc, n, up, side, rot)


def _owl_head(k, t, hc, n, up, side, rot):
    """An eagle-owl's head: broad and round, the facial disc of two shallow dishes edged by a dark
    ruff in a heart shape, the great orange eyes looking straight out, pale brows in a V, the small
    hooked beak half hidden in bristles, and the long ear tufts."""
    hd = _ball(k, t, hc, 0.54, J, subdiv=3)
    hd.scale = (1.18, 1.0, 0.98)
    hd.rotation_euler = rot
    for row in range(3):                                           # crown feathers, pale tips
        for i in range(9):
            a = math.radians(30 + 120 * i / 8)
            q = hc + (side * math.cos(a) * 0.58 + up * math.sin(a) * 0.48) * (1.0 - 0.1 * row) - n * (0.05 + 0.14 * row)
            f = _ball(k, t, q, 0.06, S if (i + row) % 2 else "silver_satin", subdiv=1)
            f.scale = (1.0, 1.3, 0.25)
            f.rotation_euler = (q - hc).to_track_quat("Z", "Y").to_euler()
    fc = hc + n * 0.58 - up * 0.04                                 # the face, standing out of the head
    for sx in (-1, 1):
        dn = (n + side * sx * 0.32).normalized()                   # each dish turned a little outward
        e = fc + side * sx * 0.24 + up * 0.04
        dish = _ball(k, t, e - dn * 0.06, 0.3, S, subdiv=3)
        dish.scale = (1.0, 1.15, 0.32)
        dish.rotation_euler = dn.to_track_quat("Z", "Y").to_euler()
        for i in range(16):                                        # the fine feathers radiating from the eye
            a = 2 * math.pi * i / 16
            r = (side * math.cos(a) + up * math.sin(a))
            k.beam("disc_feather", e + r * 0.15 + dn * 0.04, e + r * 0.29 - dn * 0.01, (0.035, 0.007),
                   "silver_satin" if i % 2 else S, parent=t, bevel=False, section_end=(0.012, 0.004))
        eye = e + dn * 0.05
        k.cylinder("iris", 0.105, 0.02, eye, "copper", segs=24, rot=dn.to_track_quat("Z", "Y").to_euler(), parent=t,
                   bevel=False)
        k.cylinder("pupil", 0.05, 0.022, eye + dn * 0.002, J, segs=16, rot=dn.to_track_quat("Z", "Y").to_euler(),
                   parent=t, bevel=False)
        cor = _ball(k, t, eye + dn * 0.01, 0.1, "glass_clear", subdiv=2)          # the cornea
        cor.scale = (1.0, 1.0, 0.35)
        cor.rotation_euler = dn.to_track_quat("Z", "Y").to_euler()
        k.torus("eyelid", 0.115, 0.022, eye, J, rot=dn.to_track_quat("Z", "Y").to_euler(), parent=t, segs=24,
                tube_segs=6)
        # pale brow over the eye, rising to the centre in a V
        _bone(k, t, [e + up * 0.17 + side * sx * 0.16 + dn * 0.04, e + up * 0.16 + dn * 0.06,
                     fc + up * 0.06 + side * sx * 0.03 + n * 0.08], 0.03, 0.018, "silver_satin", "brow", n=6)
        # the ruff: dark feathers edging each dish, meeting at the chin and between the tufts
        for i in range(13):
            a = math.radians(-100 + 200 * i / 12) if sx > 0 else math.radians(280 - 200 * i / 12)
            r = side * math.cos(a) + up * math.sin(a)
            p = e + r * 0.33
            k.beam("ruff", p - n * 0.02, p + r * 0.08 - n * 0.06, (0.07, 0.025), J, parent=t, bevel=False,
                   section_end=(0.04, 0.012))
        # ear tufts: long feathers from the top corners, up and back
        b = hc + up * 0.42 + side * sx * 0.32 + n * 0.12
        for jx in range(4):
            tip = b + up * (0.42 - 0.07 * jx) + side * sx * (0.1 + 0.05 * jx) - n * (0.1 + 0.03 * jx)
            k.beam("ear_tuft", b + side * sx * 0.03 * jx, tip, (0.06, 0.02), J if jx % 2 else S, parent=t,
                   bevel=False, section_end=(0.006, 0.006))
    # beak: small and hooked between the eyes, bristles over its base
    b0 = fc + up * 0.0 + n * 0.08
    _bone(k, t, [b0, b0 + n * 0.08 - up * 0.04, b0 + n * 0.1 - up * 0.13, b0 + n * 0.05 - up * 0.19], 0.055, 0.006, J,
          "beak", n=8)
    for i in range(7):
        a = math.radians(60 + 60 * i / 6)
        r = side * math.cos(a) + up * math.sin(a)
        k.beam("bristle", b0 + r * 0.03, b0 + n * 0.06 - r * 0.02 - up * 0.08, (0.02, 0.006), "silver_satin", parent=t,
               bevel=False, section_end=(0.004, 0.003))


def _ornimegalonyx_skull(k, t, hc, n, up, side, rot):
    """The skull of Ornimegalonyx as an owl's skull is: a broad rounded braincase, two huge orbits
    looking straight out, each holding a tubular scleral ring of bony plates (lit by a soul), a
    thin septum between them, a short deep hooked beak, the jugal bars and the mandible apart."""
    bc = _ball(k, t, hc - n * 0.12 + up * 0.06, 0.42, BONE, subdiv=3)
    bc.scale = (1.28, 0.92, 0.92)
    bc.rotation_euler = rot
    rr = n.to_track_quat("Z", "Y")
    for sx in (-1, 1):
        dn = (n + side * sx * 0.18).normalized()
        o = hc + n * 0.18 + side * sx * 0.25 + up * 0.03
        q = dn.to_track_quat("Z", "Y")
        k.torus("orbit_rim", 0.21, 0.04, o, BONE, rot=q.to_euler(), parent=t, segs=28, tube_segs=8)
        k.cylinder("orbit_dark", 0.19, 0.02, o - dn * 0.06, "iron_black", segs=24, rot=q.to_euler(), parent=t,
                   bevel=False)
        tube = o + dn * 0.02                                          # the scleral tube: 15 ossicles
        k.cylinder("eye_glass", 0.12, 0.16, tube, "glass_clear", segs=24, rot=q.to_euler(), parent=t)
        _ball(k, t, tube + dn * 0.08, 0.09, "soul_core", subdiv=2).scale = (1.0, 1.0, 0.7)
        for i in range(15):
            a = 2 * math.pi * i / 15
            p = k.box("scleral_ossicle", (0.07, 0.03, 0.17), tube + dn * 0.08, BONE, parent=t, bevel=0.006)
            p.rotation_euler = (q @ Quaternion((0, 0, 1), a)).to_euler()
            p.location = tube + dn * 0.08 + (q @ Quaternion((0, 0, 1), a) @ Vector((0.13, 0, 0)))
        _bone(k, t, [o - side * sx * 0.02 + up * 0.2 - n * 0.04, o + side * sx * 0.17 + up * 0.1,
                     o + side * sx * 0.2 - up * 0.17, o - up * 0.22 - side * sx * 0.05 + n * 0.05], 0.03, 0.022, BONE,
              "orbit_bar", n=8)
        _bone(k, t, [hc + side * sx * 0.38 - up * 0.12 - n * 0.1, o - up * 0.24 + n * 0.02,
                     hc + n * 0.36 - up * 0.2 + side * sx * 0.04], 0.025, 0.02, BONE, "jugal", n=6)
    k.box("septum", (0.03, 0.2, 0.24), hc + n * 0.2 + up * 0.02, BONE, rot=rot, parent=t, bevel=0.01)
    b0 = hc + n * 0.33 - up * 0.04
    _bone(k, t, [b0 + up * 0.08, b0 + n * 0.1, b0 + n * 0.14 - up * 0.14, b0 + n * 0.08 - up * 0.26], 0.07, 0.008,
          BONE, "premaxilla", n=8)
    _ball(k, t, b0 + n * 0.06 + up * 0.0, 0.025, "iron_black", subdiv=1)     # nostril
    for sx in (-1, 1):
        _bone(k, t, [hc + side * sx * 0.3 - up * 0.25 - n * 0.06, b0 - up * 0.26 + side * sx * 0.04],
              0.03, 0.022, BONE, "mandible", n=6)
    # the S of the neck down into the back of the cone
    z = _Z()
    for i in range(7):
        f = i / 6
        p = hc - n * (0.38 + 0.1 * f) - up * 0.1 * math.sin(f * math.pi) + z.D * (0.25 * f)
        _ball(k, t, p, 0.08 - 0.01 * f, BONE, subdiv=2).scale = (1.2, 0.8, 1.0)


# -- the body on the cone ---------------------------------------------------------------------------
def _flank(sv, a, out=0.02, lv=5):
    z = _Z()
    return z._along(lv, sv, z._radial(a) * (z._r(sv) + out))


def body(k, t, level, s, lv=5):
    z = _Z()
    if level == 6:
        _plumage(k, t, lv)
        _spear_belt(k, t, s, lv)
    else:
        k.lathe("soul_column", [(0.15, 0.0), (0.15, z.RB * 0.6), (z.GL - 0.25, z.RM * 0.6), (z.GL - 0.25, 0.0)],
                "soul_core", segs=32, loc=z.GATE, rot=z.ROT_D, parent=t)
        _skeleton(k, t, lv)


def _plumage(k, t, lv):
    """The plump body round the back of the cone, feathered; the folded wings down the flanks with
    barred primaries; the short barred tail at the front."""
    z = _Z()
    svs = [-0.15, 0.1, 0.45, 0.85, 1.25, 1.65, 2.0]
    rad = [0.42, 0.62, 0.6, 0.52, 0.42, 0.32, 0.22]
    _sweep(k, t, [z._along(lv, v) for v in svs], rad, J, n=28, name="owl_body")
    for row, sv in enumerate((0.2, 0.42, 0.64, 0.86, 1.08, 1.3, 1.52, 1.74)):     # back feathers, pale-tipped
        rr = rad[0] + 0.0
        rr = max(0.25, 0.62 - 0.24 * max(0.0, sv - 0.2) / 1.0) if sv > 0.1 else 0.6
        m = 11
        for i in range(m):
            a = math.radians(40 + 100 * (i + 0.5 * (row % 2)) / m)
            p = z._along(lv, sv, z._radial(a) * (rr + 0.01))
            f = _ball(k, t, p, 0.07, S if (i + row) % 3 else "silver_satin", subdiv=1)
            f.scale = (0.9, 1.35, 0.2)
            f.rotation_euler = z._radial(a).to_track_quat("Z", "Y").to_euler()
    for sx in (-1, 1):
        a = math.radians(12 if sx > 0 else 168)
        # the wing's coverts: a long flattened shield along the flank
        pts = [_flank(v, a, 0.12, lv) for v in (0.05, 0.45, 0.9, 1.4)]
        _sweep(k, t, pts, [0.26, 0.38, 0.33, 0.18], S, flats=[(0.22, 1.0)] * 4, n=16, name="wing_coverts")
        for row, v in enumerate((0.3, 0.6, 0.9)):                 # covert rows, dark bars
            k.beam("covert_bar", _flank(v, a + math.radians(18), 0.2, lv), _flank(v + 0.05, a - math.radians(18), 0.2,
                   lv), (0.035, 0.012), J, parent=t, bevel=False)
        # primaries and secondaries: long barred feathers lying back toward the tail
        for i in range(7):
            da = math.radians(-14 + 4.5 * i) * (1 if sx > 0 else -1)
            a0 = _flank(0.75 + 0.06 * i, a + da, 0.12, lv)
            a1 = _flank(1.8 + 0.1 * i, a + da * 1.3, 0.09, lv)
            k.beam("primary", a0, a1, (0.03, 0.17), S if i % 2 else "silver_satin", parent=t, bevel=False,
                   section_end=(0.012, 0.035))
            for b in range(3):
                q = a0.lerp(a1, 0.25 + 0.22 * b)
                k.beam("primary_bar", q - (a1 - a0).normalized() * 0.025, q + (a1 - a0).normalized() * 0.025,
                       (0.034, 0.11 - 0.025 * b), J, parent=t, bevel=False)
    for i in range(9):                                          # the tail: short, fanned, barred
        a = math.radians(55 + 70 * i / 8)
        p0 = _flank(1.75, a, 0.02, lv)
        p1 = _flank(2.35, math.radians(90) + (a - math.radians(90)) * 1.6, 0.04, lv)
        k.beam("tail_feather", p0, p1, (0.1, 0.02), S if i % 2 else "silver_satin", parent=t, bevel=False,
               section_end=(0.06, 0.012))
        for b in range(2):
            q = p0.lerp(p1, 0.4 + 0.3 * b)
            k.beam("tail_bar", q - (p1 - p0).normalized() * 0.02, q + (p1 - p0).normalized() * 0.02, (0.105, 0.025), J,
                   parent=t, bevel=False)


def _skeleton(k, t, lv):
    """Ornimegalonyx's skeleton laid along the glass cone: the backbone on top, paired ribs with
    uncinate processes round the flanks to the keeled sternum below, the synsacrum and pelvis, the
    free caudals and the pygostyle at the front; the folded wing bones down each flank."""
    z = _Z()
    for i in range(16):                                          # backbone
        sv = 0.05 + i * 0.13
        p = _flank(sv, math.radians(90), 0.06, lv)
        _ball(k, t, p, 0.075 - 0.002 * i, BONE, subdiv=2).scale = (1.1, 1.3, 0.8)
        _bone(k, t, [p, p + z.N * 0.12 - z.D * 0.03], 0.025, 0.012, BONE, "neural_spine", n=4)
    for i in range(6):                                           # ribs and the sternum
        sv = 0.3 + i * 0.17
        for sx in (-1, 1):
            pts = [_flank(sv, math.radians(a), 0.05, lv) for a in ((85, 45, 5, -40, -80) if sx > 0 else
                                                                    (95, 135, 175, 220, 260))]
            _bone(k, t, pts, 0.032, 0.022, BONE, "rib", n=8)
            u0 = pts[2]
            _bone(k, t, [u0, _flank(sv + 0.12, math.radians(20 if sx > 0 else 160), 0.05, lv)], 0.014, 0.006, BONE,
                  "uncinate", n=4)
    _sweep(k, t, [_flank(v, math.radians(-90), 0.06, lv) for v in (0.25, 0.6, 1.0, 1.3)], [0.06, 0.09, 0.08, 0.04],
           BONE, n=12, name="sternum")
    for v in (0.4, 0.8, 1.15):
        k.beam("keel", _flank(v, math.radians(-90), 0.06, lv), _flank(v, math.radians(-90), 0.2, lv), (0.02, 0.1), BONE,
               parent=t, bevel=False)
    _sweep(k, t, [_flank(v, math.radians(90), 0.06, lv) for v in (1.3, 1.55, 1.8)], [0.12, 0.15, 0.08], BONE, n=14,
           name="synsacrum")
    for sx in (-1, 1):
        a = math.radians(55 if sx > 0 else 125)
        _bone(k, t, [_flank(1.35, a, 0.05, lv), _flank(1.65, math.radians(35 if sx > 0 else 145), 0.06, lv),
                     _flank(1.9, math.radians(15 if sx > 0 else 165), 0.04, lv)], 0.04, 0.025, BONE, "ilium", n=6)
    for i in range(5):                                           # free caudals and the pygostyle
        _ball(k, t, _flank(1.92 + 0.08 * i, math.radians(90), 0.05, lv), 0.045, BONE, subdiv=1)
    _bone(k, t, [_flank(2.3, math.radians(90), 0.05, lv), _flank(2.45, math.radians(90), 0.14, lv)], 0.05, 0.02, BONE,
          "pygostyle", n=5)
    for sx in (-1, 1):                                           # folded wing: humerus back, forearm forward, hand back
        a = math.radians(18 if sx > 0 else 162)
        sh, el = _flank(0.15, a + math.radians(15 * sx), 0.1, lv), _flank(0.95, a, 0.1, lv)
        wr = _flank(0.35, a - math.radians(8 * sx), 0.14, lv)
        tip = _flank(1.2, a - math.radians(5 * sx), 0.14, lv)
        _bone(k, t, [sh, sh.lerp(el, 0.5) + z.N * 0.03, el], 0.055, 0.045, BONE, "humerus", n=8)
        _bone(k, t, [el, wr], 0.04, 0.035, BONE, "ulna", n=8)
        _bone(k, t, [el + z.N * 0.04, wr + z.N * 0.04], 0.025, 0.022, BONE, "radius", n=8)
        _bone(k, t, [wr, tip], 0.035, 0.02, BONE, "carpometacarpus", n=8)
        for b in (el, wr, tip):
            _ball(k, t, b, 0.05, "gold_trim", subdiv=1)


def _spear_belt(k, t, s, lv):
    """A belt round the cone with four spears strapped low on the flanks, under the wings."""
    z = _Z()
    rz = z.ROT_Z_TO_D
    for sv in (0.7, 1.8):
        k.torus("belt", z._r(sv) + 0.07, 0.03, z._along(lv, sv), J, rot=rz, parent=t, segs=40, tube_segs=6)
    for a in (math.radians(-30), math.radians(-55), math.radians(-150), math.radians(-125)):
        rad = z._radial(a)
        p0 = z._along(lv, 0.35, rad * (z._r(0.35) + 0.11))
        p1 = z._along(lv, 2.25, rad * (z._r(2.25) + 0.11))
        d = (p1 - p0).normalized()
        z._spear(k, t, p0, d, lv, s)
        for sv in (0.7, 1.8):
            k.torus("belt_loop", 0.045, 0.012, z._along(lv, sv, rad * (z._r(sv) + 0.11)), S, rot=rz, parent=t, segs=12,
                    tube_segs=4)


# -- the talons on the weight (6), the leg skeleton tower and the condenser (7) ---------------------


def tower(k, t, level, lv=5):
    z = _Z()
    P = Vector((z.TOWER.x, z.TOWER.y, z.DECK[lv]))
    top = P + Vector((0, 0, 2.05))                          # the weight's foot, as built by _tower
    if level == 6:
        before = set(bpy.data.objects)
        blk = top + Vector((0, 0, 0.24))
        ank = top + Vector((0, 0, 0.75))
        leg = _ball(k, t, ank - Vector((0, 0, 0.1)), 0.13, S, subdiv=2)   # feathered tarsus down to the toes
        leg.scale = (1.0, 1.0, 1.6)
        for dx, dy in ((0.0, 1.0), (0.0, -1.0), (1.0, 0.3), (-1.0, 0.3)):   # zygodactyl: two forward, two back
            dv = Vector((dx, dy, 0)).normalized()
            p0 = ank - Vector((0, 0, 0.22))
            p1 = blk + dv * 0.2 + Vector((0, 0, 0.26))
            p2 = blk + dv * 0.27 + Vector((0, 0, 0.12))
            p3 = blk + dv * 0.24 + Vector((0, 0, -0.04))
            _bone(k, t, [p0, p1, p2], 0.045, 0.035, S, "toe", n=6)
            _bone(k, t, [p2, p3, p3 - dv * 0.06 - Vector((0, 0, 0.05))], 0.035, 0.004, J, "talon", n=6)
        for o in set(bpy.data.objects) - before:
            _keep_world(o, z._RIG["weight"])
        return
    # 7: the tower is the leg: condyles at the head, the tibiotarsus along the posts, the foot on the deck
    H = 2.75
    for sy in (-1, 1):
        _ball(k, t, P + Vector((0, sy * 0.3, H + 0.05)), 0.15, BONE, subdiv=2)
        _ball(k, t, P + Vector((0, sy * 0.3, 0.05)), 0.13, BONE, subdiv=2)
    k.beam("hypotarsus", P + Vector((0.12, 0, 0.3)), P + Vector((0.12, 0, H - 0.3)), (0.08, 0.5), BONE, parent=t,
           bevel=0.01, section_end=(0.06, 0.45))
    for deg, L in ((-20, 0.75), (25, 0.7), (150, 0.6), (200, 0.55)):    # toes and talons on the deck
        a = math.radians(deg)
        dv = Vector((math.cos(a), math.sin(a), 0))
        b = P + dv * 0.22 + Vector((0, 0, 0.06))
        pts = [b, b + dv * L * 0.4 + Vector((0, 0, 0.06)), b + dv * L * 0.75 + Vector((0, 0, 0.04))]
        _bone(k, t, pts, 0.055, 0.04, BONE, "toe", n=6)
        for p in pts[1:]:
            _ball(k, t, p, 0.05, BONE, subdiv=1)
        tip = pts[-1]
        _bone(k, t, [tip, tip + dv * 0.15 + Vector((0, 0, 0.03)), tip + dv * 0.2 - Vector((0, 0, 0.06))], 0.045,
              0.004, BONE, "talon", n=6)
    # the soul condenser beside the gate, piped into the chamber
    b = Vector((-0.58, 0.6, z.DECK[lv]))
    G = z.GATE
    my.condenser(k, t, b, hgt=0.55, r=0.09, pipe=[G + Vector((-0.5, -0.1, 0.0)), G + Vector((-0.35, -0.05, -0.05))
                                                  + z.D * 0.12])


# -- static base ---------------------------------------------------------------------------------------


def base(k, root, level, lv=5):
    z = _Z()
    zt = z.DECK[lv]
    r0 = z.SLOT[0] - 0.08
    z._floor(k, root, r0, 0.12, my.JET)
    z._annulus(k, root, "platform", z.SLOT[1] + 0.13, 2.15, 0.0, 0.12, my.JET, segs=64)
    z._annulus(k, root, "pivot_ring", 0.3, 1.12, 0.12, zt - 0.26, my.JET, segs=64)
    my.scale_ring(k, root, zt - 0.14, 1.0, n=36, size=0.07)
    k.torus("platform_rim", 2.15, 0.022, (0, 0, 0.11), S, parent=root, segs=80, tube_segs=6)
    my.thorns(k, root, (0, 0, 0), 2.16, 0.07, n=30, L=0.2, droop=0.0, rb=0.03)
    z._annulus(k, root, "race", 1.82, 1.9, 0.12, 0.05, S, segs=96)
    for i in range(36):
        a = 2 * math.pi * i / 36
        _ball(k, root, (math.cos(a) * 1.16, math.sin(a) * 1.16, zt - 0.11), 0.045, "chrome", subdiv=2)


# -- ammo and ground ------------------------------------------------------------------------------------


def ammo(k, root, level, s, lv=5):
    z = _Z()
    c = ground_spot(2.75, -40)
    g = k.empty("ammo", c, parent=root)
    g.rotation_euler = (0, 0, math.atan2(c.y, c.x) + math.pi / 2)
    k.box("rack", (0.55, 2.05, 0.14), (0, 0, 0.07), my.JET, parent=g, bevel=0.012)
    for sy in (-0.95, 0.95):
        my.thorns(k, g, (0, sy, 0), 0.26, 0.08, n=6, L=0.1, droop=-0.02, rb=0.022)
    zb = 0.17
    for i in range(4):
        z._spear(k, g, (-0.15 + i * 0.1, -0.95, zb), (0, 1, 0), lv, s)
        if level == 6:                                       # owl-feather fletching, barred black and silver
            tail = Vector((-0.15 + i * 0.1, -0.95, zb))
            for j in range(3):
                a = 2 * math.pi * j / 3
                v = Vector((math.cos(a), 0, math.sin(a)))
                k.beam("owl_vane", tail + Vector((0, 0.04, 0)) + v * 0.05, tail + Vector((0, 0.34, 0)) + v * 0.06,
                       (0.006, 0.09), S if j % 2 else J, parent=g, bevel=False, section_end=(0.006, 0.06))


def skeletons(k, root, level):
    at = my.at_ground
    if level == 6:
        for r, turn, ang, L in ((2.45, 55, 30, 0.28), (2.6, -85, 200, 0.25), (2.4, 130, -60, 0.26)):
            my.mammal(k, root, at(r, turn), math.radians(ang), L, "mouse", mat=BONE, sink=0.25)
    else:
        q = at(2.55, 70)
        my.mammal(k, root, q, math.atan2(q.y, q.x) + math.radians(100), 1.0, "hutia", mat=BONE, sink=0.3)
        my.mammal(k, root, at(2.6, -80), math.radians(160), 0.3, "mouse", mat=BONE, sink=0.25)


def silver_fittings(root):
    """6-7 reuse level 5's mechanisms; their gold and brass fittings turn to silver."""
    from .. import materials
    sil = materials.get("silver", "photoreal")
    stack = [root]
    while stack:
        o = stack.pop()
        stack.extend(o.children)
        if o.type != "MESH":
            continue
        for i, m in enumerate(o.data.materials):
            if m and (m.name.startswith("gold_trim") or m.name.startswith("brass")):
                o.data.materials[i] = sil
