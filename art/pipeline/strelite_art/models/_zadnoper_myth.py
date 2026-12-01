"""Zadnoper levels 6 and 7 (SOP 7a): the eagle-owl that looks back, then Ornimegalonyx.

The zadnoper strikes the rearmost enemy, so its creature looks backward: the wide back end of
the cone is the owl's head, its face turned to the rear.
6  The eagle-owl (Bubo bubo) alive, in jet and silver: the cone is the owl's feathered body
   (silver feather scales on black), the back end is its face (facial disc, the orange eyes, the
   hooked beak over the gate, the ear tufts); the drop weight hangs in the owl's talons from the
   tower. New mechanism: a belt of four spears strapped round the cone (faster). Base: jet
   stone ringed with silver thorns, silver scales on the turning ring. Ammo: spears fletched with
   owl feathers on a jet rack. Ground: mouse skeletons.
7  Ornimegalonyx oteroi, the metre-tall owl of Cuba, in bone and soul: the face is its skull
   with the scleral rings of its huge eyes lit by souls; the cone is glass round a column of soul
   light, held in bone rings; the tower is the owl's leg skeleton, its toes and talons gripping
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
def head(k, t, level):
    c, n, up, side = _face_frame()
    rot = n.to_track_quat("Z", "Y").to_euler()
    if level == 6:
        _owl_face(k, t, c, n, up, side, rot)
    else:
        _ornimegalonyx_skull(k, t, c, n, up, side, rot)


def _owl_face(k, t, c, n, up, side, rot):
    fc = c + up * 0.18 + n * 0.05
    hd = _ball(k, t, fc - n * 0.12, 0.6, J, subdiv=3)               # the head behind the face
    hd.scale = (1.05, 1.0, 0.95)
    k.cylinder("facial_disc", 0.6, 0.04, fc + n * 0.42, S, segs=40, rot=rot, parent=t, radius_top=0.56)
    k.torus("disc_ruff", 0.6, 0.045, fc + n * 0.44, J, rot=rot, parent=t, segs=40, tube_segs=6)
    for i in range(30):                                            # the ruff of short feathers round the disc
        a = 2 * math.pi * i / 30
        r = side * math.cos(a) + up * math.sin(a)
        k.beam("ruff_feather", fc + n * 0.44 + r * 0.5, fc + n * 0.4 + r * 0.66, (0.08, 0.012), S if i % 2 else J,
               section_end=(0.02, 0.008), parent=t, bevel=False)
    for sx in (-1, 1):                                             # radiating disc feathers round each eye
        e = fc + n * 0.47 + side * sx * 0.23 + up * 0.08
        for i in range(14):
            a = 2 * math.pi * i / 14
            r = side * math.cos(a) + up * math.sin(a)
            k.beam("disc_feather", e + r * 0.16, e + r * 0.3 - n * 0.02, (0.03, 0.006), "silver_satin", parent=t,
                   bevel=False, section_end=(0.012, 0.004))
        k.torus("eye_rim", 0.13, 0.025, e + n * 0.01, J, rot=rot, parent=t, segs=24, tube_segs=6)
        _ball(k, t, e, 0.12, "copper", subdiv=3).scale = (1.0, 1.0, 1.0)     # the orange iris
        _ball(k, t, e + n * 0.08, 0.06, J, subdiv=2)                          # the pupil
        # ear tufts, swept up and out
        b = fc + up * 0.5 + side * sx * 0.3 + n * 0.25
        for j in range(3):
            k.beam("ear_tuft", b + side * sx * 0.04 * j, b + up * (0.45 - 0.08 * j) + side * sx * (0.18 + 0.04 * j)
                   - n * 0.08, (0.07, 0.02), J if j else S, section_end=(0.005, 0.005), parent=t, bevel=False)
    # the hooked beak over the gate, the gate below it is the owl's gape
    b0 = c + up * 0.12 + n * 0.5
    _bone(k, t, [b0, b0 + n * 0.12 - up * 0.04, b0 + n * 0.16 - up * 0.16, b0 + n * 0.1 - up * 0.24], 0.07, 0.008, J,
          "beak", n=8)
    _ball(k, t, b0 - up * 0.02, 0.07, "silver_satin", subdiv=2)          # cere


def _ornimegalonyx_skull(k, t, c, n, up, side, rot):
    fc = c + up * 0.18 + n * 0.05
    cr = _ball(k, t, fc - n * 0.05, 0.56, BONE, subdiv=3)               # braincase, wide and rounded
    cr.scale = (1.15, 1.0, 0.95)
    k.cylinder("face_plate", 0.5, 0.04, fc + n * 0.4, BONE, segs=40, rot=rot, parent=t, radius_top=0.46)
    for sx in (-1, 1):
        e = fc + n * 0.44 + side * sx * 0.24 + up * 0.06
        k.cylinder("orbit_dark", 0.19, 0.02, e - n * 0.02, "iron_black", segs=24, rot=rot, parent=t, bevel=False)
        k.cylinder("eye_glass", 0.15, 0.08, e, "glass_clear", segs=24, rot=rot, parent=t)
        _ball(k, t, e + n * 0.02, 0.11, "soul_core", subdiv=2).scale = (1.0, 1.0, 0.6)
        rr = n.to_track_quat("Z", "Y")
        for i in range(14):                                         # the scleral ring: 14 overlapping ossicles
            a = 2 * math.pi * i / 14
            r = side * math.cos(a) + up * math.sin(a)
            p = k.box("scleral_ossicle", (0.075, 0.05, 0.1), e + r * 0.17 + n * 0.06, BONE, parent=t, bevel=0.008)
            p.rotation_euler = (rr @ Quaternion((0, 0, 1), a + 0.25)).to_euler()
        # postorbital process and the jugal bar under the eye
        _bone(k, t, [fc + n * 0.3 + side * sx * 0.45 + up * 0.25, fc + n * 0.36 + side * sx * 0.5 - up * 0.1,
                     fc + n * 0.42 + side * sx * 0.2 - up * 0.2], 0.035, 0.025, BONE, "jugal", n=6)
    b0 = c + up * 0.1 + n * 0.48                                     # the hooked beak (rhamphotheca gone: bone)
    _bone(k, t, [b0, b0 + n * 0.14 - up * 0.04, b0 + n * 0.18 - up * 0.18, b0 + n * 0.1 - up * 0.28], 0.075, 0.008,
          BONE, "premaxilla", n=8)
    _ball(k, t, b0 + n * 0.04 - up * 0.02, 0.03, "iron_black", subdiv=1)     # nostril
    _bone(k, t, [fc + n * 0.3 + side * 0.3 - up * 0.2, b0 - up * 0.3 + n * 0.02, fc + n * 0.3 - side * 0.3 - up * 0.2],
          0.03, 0.03, BONE, "mandible", n=8)


# -- the body on the cone ---------------------------------------------------------------------------
def body(k, t, level, s, lv=5):
    z = _Z()
    rz = z.ROT_Z_TO_D
    if level == 6:
        for row, sv in enumerate((0.35, 0.6, 0.85, 1.1, 1.35, 1.6, 1.85, 2.1, 2.35)):      # feather scales
            rr = z._r(sv)
            m = max(6, int(2 * math.pi * rr / 0.13))
            for i in range(m):
                a = 2 * math.pi * (i + 0.5 * (row % 2)) / m
                if math.sin(a) < -0.5:                      # the underside is hidden
                    continue
                rad = z._radial(a)
                p = z._along(lv, sv, rad * (rr + 0.012))
                f = _ball(k, t, p, 0.075, S if (i + row) % 4 else "silver_satin", subdiv=1)
                f.scale = (0.85, 1.25, 0.18)
                f.rotation_euler = rad.to_track_quat("Z", "Y").to_euler()
        _spear_belt(k, t, s, lv)
    else:
        k.lathe("soul_column", [(0.15, 0.0), (0.15, z.RB * 0.6), (z.GL - 0.25, z.RM * 0.6), (z.GL - 0.25, 0.0)],
                "soul_core", segs=32, loc=z.GATE, rot=z.ROT_D, parent=t)
        for i in range(12):                                 # bone rings round the glass, like a windpipe's
            sv = 0.25 + i * 0.21
            k.torus("bone_ring", z._r(sv) + 0.02, 0.04, z._along(lv, sv), BONE, rot=rz, parent=t, segs=40, tube_segs=8)
        for a in (math.radians(90), math.radians(30), math.radians(150)):     # three keel bones along the top
            _bone(k, t, [z._along(lv, 0.2, z._radial(a) * (z._r(0.2) + 0.03)),
                         z._along(lv, 1.4, z._radial(a) * (z._r(1.4) + 0.05)),
                         z._along(lv, 2.6, z._radial(a) * (z._r(2.6) + 0.03))], 0.03, 0.02, BONE, "keel", n=8)


def _spear_belt(k, t, s, lv):
    """A belt round the cone with four spears strapped along it, ready for the feed."""
    z = _Z()
    rz = z.ROT_Z_TO_D
    for sv in (0.7, 1.8):
        k.torus("belt", z._r(sv) + 0.05, 0.03, z._along(lv, sv), J, rot=rz, parent=t, segs=40, tube_segs=6)
    for a in (math.radians(20), math.radians(160), math.radians(-15), math.radians(195)):
        rad = z._radial(a)
        p0 = z._along(lv, 0.35, rad * (z._r(0.35) + 0.09))
        p1 = z._along(lv, 2.25, rad * (z._r(2.25) + 0.09))
        d = (p1 - p0).normalized()
        z._spear(k, t, p0, d, lv, s)
        for sv in (0.7, 1.8):
            k.torus("belt_loop", 0.045, 0.012, z._along(lv, sv, rad * (z._r(sv) + 0.09)), S, rot=rz, parent=t, segs=12,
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
    if level == 6:
        z._floor(k, root, r0, 0.12, my.JET)
        z._annulus(k, root, "platform", z.SLOT[1] + 0.13, 2.15, 0.0, 0.12, my.JET, segs=64)
        z._annulus(k, root, "pivot_ring", 0.3, 1.12, 0.12, zt - 0.26, my.JET, segs=64)
        my.scale_ring(k, root, zt - 0.14, 1.0, n=36, size=0.07)
        k.torus("platform_rim", 2.15, 0.022, (0, 0, 0.11), S, parent=root, segs=80, tube_segs=6)
        my.thorns(k, root, (0, 0, 0), 2.16, 0.07, n=30, L=0.2, droop=0.0, rb=0.03)
    else:
        my.vertebra_disc(k, root, 0.0, r0, h=0.12, knuckles=14)
        z._annulus(k, root, "platform", z.SLOT[1] + 0.13, 2.15, 0.0, 0.12, BONE, segs=64)
        for j in range(20):
            a = 2 * math.pi * j / 20
            _ball(k, root, (2.16 * math.cos(a), 2.16 * math.sin(a), 0.06), 0.07, BONE, subdiv=1)
        z._annulus(k, root, "pivot_ring", 0.3, 1.12, 0.12, zt - 0.26, BONE, segs=64)

        def avoid(a):
            d = math.degrees(a)
            return abs(((d + 45 + 180) % 360) - 180) < 75
        my.great_ribs(k, root, 2.6, n=10, h=1.15, lean=0.3, avoid=avoid, rr=0.07, seed=0.2)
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
    if level == 6:
        k.box("rack", (0.55, 2.05, 0.14), (0, 0, 0.07), my.JET, parent=g, bevel=0.012)
        for sy in (-0.95, 0.95):
            my.thorns(k, g, (0, sy, 0), 0.26, 0.08, n=6, L=0.1, droop=-0.02, rb=0.022)
        zb = 0.17
    else:
        for sy in (-0.5, 0.5):                              # two giant hutia jaws, the incisors up
            e = k.empty("jaw", (0, sy, 0), parent=g)
            e.rotation_euler = (0, 0, math.pi / 2)
            pts = [Vector((-0.35, 0, 0.26)), Vector((-0.3, 0, 0.06)), Vector((0.1, 0, 0.08)), Vector((0.3, 0, 0.1))]
            _sweep(k, e, pts, [0.05, 0.07, 0.065, 0.05], BONE, n=12, name="hutia_jaw")
            for f in range(4):
                k.box("cheek_tooth", (0.04, 0.035, 0.05), (-0.1 + f * 0.06, 0, 0.17), "ivory", parent=e, bevel=0.005)
            k.tube("incisor", (0.28, 0, 0.1), (0.42, 0, 0.3), 0.025, "ivory", radius_end=0.008, parent=e, segs=8,
                   bevel=False)
            my.mound(k, g, Vector((0.25, sy, 0)), 0.18, 0.04)
        zb = 0.24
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
