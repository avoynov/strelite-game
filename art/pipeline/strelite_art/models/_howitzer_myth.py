"""Howitzer levels 6 and 7 (SOP 7a): the aurochs, the Thracian bull, then the giant bison.

6  The aurochs (Bos primigenius) alive, in jet and silver: a silver aurochs head is set on the
   cradle with its head lowered to charge, and the barrel leaves its broad flat forehead; the
   wide horns of a bull aurochs (out, then forward and up, pale with black tips), a curly forelock,
   the pale muzzle. New mechanism: a revolving magazine of eight shells under the steam crane, so
   the crane lifts from it (faster). Base: a turntable of jet stone with a rim of silver scales, a
   crown of silver horns rising out of the ground round the whole position. Ammo: shells standing
   between horn posts on a jet base. Ground: calf skeletons.
7  Bison latifrons in bone and soul: the barrel leaves the forehead of its skull, the horn cores
   over two metres across, the eyes soul light; a hump of tall neural spines rides along the
   cradle with ribs hanging down its sides. New mechanism: a soul condenser on the left trail,
   piped to the trunnion (stronger). Base: the turntable is a great vertebra; great ribs rise out
   of the ground round the back of the position. Ammo: two bison mandibles as a cradle. Ground:
   a bison skeleton and a calf.
"""
import math

from mathutils import Matrix, Vector

from . import _myth as my
from .harpoon import _ball, _bone, _sweep
from ..fort import pol

BONE = my.BONE
S = "silver"
SKULL7 = 1.4             # VII: Bison latifrons' skull scaled up about the forehead
HEAD_Y = 2.98            # forehead plane on the cradle (elevating-node space); the barrel leaves it
SKB = "a7_platinum_bone"   # the VII skull: polished platinum, rough enough that its bones read
SHELL = [(0.0, 0.0), (0.0, 0.068), (0.035, 0.0775), (0.44, 0.0775), (0.58, 0.066), (0.69, 0.042), (0.69, 0.0)]
FUZE = [(0.69, 0.0), (0.69, 0.04), (0.73, 0.033), (0.79, 0.012), (0.795, 0.0)]


def _shell(k, parent, loc, rot, body="paint_shell_dark", fuze="silver"):
    e = k.empty("shell", loc, parent=parent)
    e.rotation_euler = rot
    k.lathe("shell", SHELL, body, segs=24, parent=e)
    k.lathe("band", [(0.05, 0.0), (0.05, 0.0795), (0.085, 0.0795), (0.085, 0.0)], "copper", segs=24, parent=e)
    k.lathe("fuze", FUZE, fuze, segs=16, parent=e)
    return e


# -- the head on the cradle ----------------------------------------------------------------------------


def on_cradle(k, piv, rec, level):
    if level == 6:
        _aurochs_head(k, piv)
    else:
        import bpy
        from .ballista import _keep_world
        before = set(bpy.data.objects)
        _latifrons_skull(k, piv)
        new = set(bpy.data.objects) - before
        sk = k.empty("skull_scale", (0, HEAD_Y - 0.1, 0.12), parent=piv)
        for o in new:
            _keep_world(o, sk)
        sk.scale = (SKULL7,) * 3                     # the skull drawn bigger (user 2026-12-01)
        _hump(k, piv)


def _horn(k, parent, pts, r0, mat, tip_mat, name="horn"):
    pts = [Vector(p) for p in pts]
    n = len(pts)
    radii = [r0 * (1.0 - 0.8 * (i / (n - 1)) ** 1.2) for i in range(n)]
    _sweep(k, parent, pts[:-1], radii[:-1], mat, n=14, name=name)
    if tip_mat:
        d = (pts[-1] - pts[-2])
        _bone(k, parent, [pts[-2] - d * 0.25, pts[-1] + d * 0.15], radii[-2] * 1.02, 0.004, tip_mat, name + "_tip", n=6)


def _aurochs_head(k, piv):
    """A bull aurochs' head lowered to charge (face across the bore, nose down), the barrel out of the
    middle of the forehead. Elevating-node space: +Y along the bore, z0 = 0.12 is the bore axis."""
    y, z = HEAD_Y, 0.12
    neck = _ball(k, piv, (0, y - 0.42, z), 0.36, "black_gloss", subdiv=3)       # the neck's thick end, over the
    neck.scale = (1.2, 0.95, 1.25)                                              # ends of the cradle tubes
    poll = _ball(k, piv, (0, y - 0.18, z + 0.24), 0.3, S, subdiv=3)            # the poll between the horns
    poll.scale = (1.35, 0.8, 0.75)
    fh = _ball(k, piv, (0, y, z), 0.32, S, subdiv=3)                            # broad flat forehead
    fh.scale = (1.1, 0.42, 1.05)
    for sx in (-1, 1):                                                          # cheeks and jowls
        ch = _ball(k, piv, (sx * 0.19, y - 0.08, z - 0.3), 0.17, S, subdiv=2)
        ch.scale = (0.75, 1.0, 1.4)
    _sweep(k, piv, [(0, y - 0.02, z - 0.2), (0, y + 0.06, z - 0.45), (0, y + 0.12, z - 0.68), (0, y + 0.15, z - 0.84)],
           [0.22, 0.18, 0.15, 0.13], S, n=16, name="face")
    mz = _ball(k, piv, (0, y + 0.17, z - 0.86), 0.16, "silver_satin", subdiv=2)  # the pale muzzle
    mz.scale = (1.2, 0.95, 0.75)
    for sx in (-1, 1):
        _ball(k, piv, (sx * 0.07, y + 0.31, z - 0.85), 0.035, "black_gloss", subdiv=2).scale = (1.0, 0.6, 1.4)
    ch = _ball(k, piv, (0, y + 0.02, z - 0.98), 0.11, S, subdiv=2)             # chin
    ch.scale = (1.0, 1.1, 0.7)
    k.torus("bore_collar", 0.16, 0.035, (0, y + 0.13, z), S, rot=(math.pi / 2, 0, 0), parent=piv, segs=28,
            tube_segs=8)
    for sx in (-1, 1):
        e = Vector((sx * 0.3, y - 0.1, z + 0.02))                              # eyes, set wide
        k.torus("eye_ring", 0.045, 0.012, e, "gold_trim", rot=(0, math.pi / 2, sx * 0.5), parent=piv, segs=14,
                tube_segs=4)
        _ball(k, piv, e, 0.04, "black_gloss", subdiv=2)
        k.cylinder("ear", 0.08, 0.26, (sx * 0.48, y - 0.3, z + 0.08), S, segs=6, radius_top=0.02,
                   rot=(0, sx * 1.35, 0), parent=piv)
        # horns: out of the poll sideways, then forward and up, the tips turned in; pale, black-tipped
        _horn(k, piv, [(sx * 0.28, y - 0.2, z + 0.32), (sx * 0.6, y - 0.16, z + 0.38), (sx * 0.85, y + 0.08, z + 0.52),
                       (sx * 0.9, y + 0.36, z + 0.78), (sx * 0.78, y + 0.52, z + 1.0), (sx * 0.6, y + 0.58, z + 1.12)],
              0.11, "ivory", "black_gloss")
    for i in range(14):                                                         # the curly forelock round the bore
        a = math.pi * (0.1 + 0.8 * i / 13)
        p = Vector((math.cos(a) * 0.24, y + 0.1, z + 0.08 + math.sin(a) * 0.2))
        k.torus("curl", 0.04, 0.014, p, "silver_satin", rot=(math.pi / 2, 0.3 * (i % 3), a), parent=piv, segs=12,
                tube_segs=5)
    for i in range(12):                                                         # dewlap locks under the neck
        x = -0.3 + i * 0.055
        k.beam("dewlap", (x, y - 0.5, z - 0.32), (x * 1.1, y - 0.42, z - 0.62 - 0.05 * (i % 2)), (0.05, 0.015), S,
               section_end=(0.01, 0.008), parent=piv, bevel=False)


def _latifrons_skull(k, piv):
    """Bison latifrons' skull, true to the bone, lowered to charge: the barrel leaves the middle of the
    broad flat frontals. Built in a skull frame: d runs from the poll down the face to the nose, x is
    across, h is out of the face (+) or back toward the palate (-).
    Bones: the frontals (broad, flat, the supraorbital foramina in grooves), the nuchal crest across
    the poll, the occipital behind; the horn cores from the poll corners on short constricted
    pedicles, nearly straight, out and a little up and back, grooved lengthwise; the tubular orbits
    standing out at the sides; the long narrow nasals over the nasal aperture; the maxillae with the
    facial tuberosity; the zygomatic arches; the toothless premaxillae (the dental pad); six high
    cheek teeth a side; the mandible apart, its long body with eight spatulate incisors in front
    and the ascending ramus behind."""
    F = Vector((0, HEAD_Y, 0.12))
    fwd = Vector((0, 0.22, -1.0)).normalized()
    nrm = Vector((0, 1.0, 0.22)).normalized()
    X = Vector((1, 0, 0))

    def P(d, x=0.0, h=0.0):
        return F + fwd * d + X * x + nrm * h

    # cranium and face: one swept body, its front flat (the frontals), wide at the horn bases
    st = [(-0.12, 0.26, 0.15), (0.0, 0.33, 0.2), (0.14, 0.34, 0.21), (0.3, 0.29, 0.21), (0.46, 0.21, 0.19),
          (0.62, 0.16, 0.16), (0.78, 0.13, 0.13), (0.9, 0.12, 0.09), (0.98, 0.1, 0.06)]
    _sweep(k, piv, [P(d, 0, 0.02 - h) for d, w, h in st], [w for d, w, h in st], SKB,
           flats=[(1.0, h / w) for d, w, h in st], n=24, name="skull")
    # the frontals: a broad flat shield between the horn bases and the orbits, the grooves of the
    # supraorbital foramina running down from it
    _sweep(k, piv, [P(-0.04, 0, 0.0), P(0.12, 0, 0.02), P(0.3, 0, 0.0)], [0.3, 0.32, 0.24], SKB,
           flats=[(1.0, 0.18)] * 3, n=20, name="frontals")
    for sx in (-1, 1):
        k.cylinder("supraorbital_foramen", 0.018, 0.02, P(0.24, sx * 0.1, 0.035), "iron_black", segs=10,
                   rot=nrm.to_track_quat("Z", "Y").to_euler(), parent=piv, bevel=False)
        _bone(k, piv, [P(0.25, sx * 0.1, 0.035), P(0.42, sx * 0.08, 0.02)], 0.012, 0.008, "iron_black", "groove", n=4)
    # the nuchal crest across the poll and the occipital behind it, the condyles
    _bone(k, piv, [P(-0.13, -0.27, -0.08), P(-0.17, 0, -0.06), P(-0.13, 0.27, -0.08)], 0.05, 0.05, SKB, "nuchal_crest",
          n=10)
    occ = _ball(k, piv, P(-0.1, 0, -0.24), 0.2, SKB, subdiv=2)
    occ.scale = (1.35, 0.7, 0.9)
    for sx in (-1, 1):
        _ball(k, piv, P(-0.06, sx * 0.07, -0.4), 0.06, SKB, subdiv=2).scale = (1.0, 1.3, 0.8)
    k.cylinder("foramen_magnum", 0.05, 0.02, P(-0.08, 0, -0.42), "iron_black", segs=12,
               rot=fwd.to_track_quat("Z", "Y").to_euler(), parent=piv, bevel=False)
    for sx in (-1, 1):
        # horn core: a constricted pedicle (the burr) at the poll corner, then a long straight cone out to
        # the side, a little up toward the poll and back, the tip turned up; grooved along its length
        base = P(-0.02, sx * 0.3, -0.1)
        path = [base, base + X * sx * 0.14 - fwd * 0.01, P(-0.1, sx * 0.75, -0.2), P(-0.2, sx * 1.15, -0.26),
                P(-0.34, sx * 1.48, -0.26)]
        k.torus("burr", 0.14, 0.03, base + X * sx * 0.12, SKB, rot=(0, math.pi / 2, 0), parent=piv, segs=24,
                tube_segs=6)
        _sweep(k, piv, path, [0.13, 0.12, 0.1, 0.07, 0.035], SKB, n=18, name="horn_core")
        for g in range(5):
            a = 2 * math.pi * g / 5
            off = (fwd * math.cos(a) + nrm * math.sin(a))
            _bone(k, piv, [p + off * r for p, r in zip(path[1:4], (0.115, 0.095, 0.065))], 0.012, 0.006, SKB,
                  "core_ridge", n=6)
        # the tubular orbit standing out at the side, its rim and the dark socket, a soul in it
        o = P(0.3, sx * 0.31, -0.02)
        on = (X * sx + nrm * 0.45 - fwd * 0.1).normalized()
        q = on.to_track_quat("Z", "Y").to_euler()
        k.cylinder("orbit_tube", 0.1, 0.1, o - on * 0.06, SKB, segs=20, rot=q, parent=piv, radius_top=0.095)
        k.torus("orbit_rim", 0.09, 0.025, o + on * 0.04, SKB, rot=q, parent=piv, segs=20, tube_segs=6)
        k.cylinder("orbit_socket", 0.075, 0.02, o + on * 0.035, "iron_black", segs=16, rot=q, parent=piv, bevel=False)
        _ball(k, piv, o + on * 0.02, 0.05, "soul_core", subdiv=2)
        # zygomatic arch from under the orbit back to the temporal, the facial tuberosity on the maxilla
        _bone(k, piv, [o - nrm * 0.05 + fwd * 0.06, P(0.2, sx * 0.3, -0.18), P(0.05, sx * 0.26, -0.24)], 0.03, 0.025, SKB,
              "zygomatic", n=6)
        _ball(k, piv, P(0.52, sx * 0.2, -0.08), 0.045, SKB, subdiv=2).scale = (1.0, 1.4, 0.8)
        # nasal: long and narrow, down the face to its free point over the aperture
        _bone(k, piv, [P(0.32, sx * 0.045, 0.03), P(0.55, sx * 0.05, 0.035), P(0.78, sx * 0.035, 0.02)], 0.035, 0.02,
              SKB, "nasal", n=8)
        # premaxilla: thin bars curving down to the flat toothless tip (the dental pad)
        _bone(k, piv, [P(0.66, sx * 0.13, -0.04), P(0.86, sx * 0.1, -0.02), P(0.99, sx * 0.07, -0.05)], 0.025, 0.02,
              SKB, "premaxilla", n=8)
        # six high-crowned cheek teeth a side on the palate
        for f in range(6):
            k.box("cheek_tooth", (0.045, 0.06, 0.06), P(0.4 + 0.055 * f, sx * (0.15 - 0.006 * f), -0.24), "ivory",
                  rot=fwd.to_track_quat("Y", "Z").to_euler(), parent=piv, bevel=0.008)
        # the mandible: long body under the tooth row, the ascending ramus up to the condyle behind
        cond, ang = P(0.08, sx * 0.24, -0.36), P(0.34, sx * 0.2, -0.46)
        _bone(k, piv, [cond, P(0.2, sx * 0.23, -0.44), ang], 0.04, 0.05, SKB, "ramus", n=6)
        _sweep(k, piv, [ang, P(0.6, sx * 0.15, -0.38), P(0.86, sx * 0.08, -0.26), P(1.0, sx * 0.04, -0.17)],
               [0.06, 0.05, 0.035, 0.025], SKB, flats=[(0.45, 1.0)] * 4, n=12, name="mandible_body")
        _ball(k, piv, cond, 0.04, SKB, subdiv=1)
        for f in range(6):
            k.box("low_tooth", (0.04, 0.055, 0.05), P(0.42 + 0.05 * f, sx * (0.155 - 0.008 * f), -0.31), "ivory",
                  rot=fwd.to_track_quat("Y", "Z").to_euler(), parent=piv, bevel=0.007)
        for f in range(4):                                       # incisors and incisiform canines, spatulate
            k.box("incisor", (0.03, 0.055, 0.014), P(1.02, sx * (0.012 + 0.022 * f), -0.13 + 0.004 * f), "ivory",
                  rot=(fwd + nrm * 0.6).to_track_quat("Y", "Z").to_euler(), parent=piv, bevel=0.004)
    # the nasal aperture between the nasals' points and the premaxillae
    ap = _ball(k, piv, P(0.86, 0, 0.0), 0.07, "iron_black", subdiv=2)
    ap.scale = (1.0, 1.6, 0.4)
    ap.rotation_euler = nrm.to_track_quat("Z", "Y").to_euler()
    k.torus("bore_collar", 0.16, 0.035, P(0.0, 0, 0.06) + Vector((0, 0.04, 0)), SKB, rot=(math.pi / 2, 0, 0),
            parent=piv, segs=28, tube_segs=8)


def _hump(k, piv):
    """The bison's withers: thoracic vertebrae along the cradle, neural spines tallest at the front,
    ribs hanging down both sides of the cradle."""
    n = 14
    for i in range(n):
        t = i / (n - 1)                                     # 0 at the breech end, 1 at the skull
        y = 0.2 + t * 2.1
        zc = 0.56
        v = _ball(k, piv, (0, y, zc), 0.075, BONE, subdiv=2)
        v.scale = (1.2, 1.1, 0.9)
        h = 0.22 + 0.75 * t ** 1.4
        _bone(k, piv, [Vector((0, y, zc + 0.05)), Vector((0, y - 0.05 - 0.1 * h, zc + 0.05 + h))], 0.03, 0.012, BONE,
              "neural_spine", n=5)
        for sx in (-1, 1):
            _bone(k, piv, [Vector((sx * 0.06, y, zc)), Vector((sx * 0.16, y + 0.01, zc - 0.01))], 0.018, 0.01, BONE,
                  "transverse", n=4)
            if 2 <= i <= 12 and i % 2 == 0:
                _bone(k, piv, [Vector((sx * 0.12, y, zc)), Vector((sx * 0.42, y + 0.02, zc - 0.05)),
                               Vector((sx * 0.5, y + 0.04, zc - 0.35)), Vector((sx * 0.44, y + 0.05, zc - 0.62))],
                      0.026, 0.016, BONE, "rib", n=7)


# -- on the gun: the shell magazine (6+), the condenser (7) ----------------------------------------------


def on_gun(k, gun, level, to_turret):
    # a revolving magazine of eight shells on the right trail, under the crane's reach
    c = Vector((1.3, -2.15, 0.42))
    k.beam("mag_arm", (0.82, -2.15, 0.5), c + Vector((-0.2, 0, 0.05)), (0.1, 0.08), "iron_black", parent=gun,
           bevel=0.008)
    k.cylinder("mag_post", 0.06, 0.15, c - Vector((0, 0, 0.12)), S, segs=12, parent=gun)
    k.cylinder("mag_plate", 0.36, 0.035, c, S, segs=32, parent=gun)
    k.cylinder("mag_case", 0.33, 0.56, c + Vector((0, 0, 0.035)), "iron_black", segs=8, parent=gun, bevel=0.01)
    k.cylinder("mag_top", 0.36, 0.035, c + Vector((0, 0, 0.595)), S, segs=32, parent=gun)
    k.tube("mag_spindle", c, c + Vector((0, 0, 0.85)), 0.035, S, parent=gun, segs=10)
    for i in range(8):
        a = 2 * math.pi * i / 8
        p = c + Vector((math.cos(a) * 0.23, math.sin(a) * 0.23, 0.04))
        _shell(k, gun, p, (math.pi / 2, 0, 0), fuze="gold_trim")
    for i in range(16):                                     # ratchet teeth round the base plate, pawl
        a = 2 * math.pi * i / 16
        k.box("ratchet", (0.05, 0.035, 0.03), c + Vector((math.cos(a) * 0.375, math.sin(a) * 0.375, 0.01)), S,
              rot=(0, 0, a + 0.4), parent=gun, bevel=False)
    k.beam("pawl", c + Vector((-0.5, 0.2, 0.05)), c + Vector((-0.38, 0.05, 0.03)), (0.03, 0.03), S, parent=gun,
           bevel=False)
    if level < 7:
        return
    b = Vector((-0.93, -2.6, 0.55))                         # soul condenser on the left trail
    k.box("cond_saddle", (0.36, 0.42, 0.05), b - Vector((0, 0, 0.02)), S, parent=gun, bevel=0.006)
    my.condenser(k, gun, b, hgt=0.85, r=0.11,
                 pipe=[Vector((-0.85, -2.0, 1.55)), Vector((-0.6, -1.2, 1.35)), Vector((-0.48, -0.75, 1.12)),
                       to_turret((-0.42, 0.0, 0.0))])


# -- static base ---------------------------------------------------------------------------------------


def base(k, root, level, deck_r):
    deck = 0.12 if level == 6 else 0.14
    k.cylinder("jet_deck", deck_r, deck, (0, 0, 0), my.JET, segs=48, parent=root, bevel=0.015)
    k.torus("deck_rim", deck_r, 0.022, (0, 0, deck - 0.01), S, parent=root, segs=72, tube_segs=6)
    my.scale_ring(k, root, deck, deck_r - 0.14, n=44, size=0.085)
    my.scale_ring(k, root, deck, deck_r - 0.4, n=36, size=0.075)
    _horn_crown(k, root)


def _horn_crown(k, root):
    """A crown of silver bull's horns rising out of the ground round the position (outside the
    trails' sweep), the tips black."""
    for j in range(18):
        deg = j * 20 + 5
        d = ((deg + 100 + 180) % 360) - 180
        if abs(d) < 14:                                     # leave the ammunition point open
            continue
        a = math.radians(deg)
        nv = Vector((math.cos(a), math.sin(a), 0))
        tg = Vector((-nv.y, nv.x, 0)) * (1 if j % 2 else -1)
        pts = [nv * 4.12 + Vector((0, 0, -0.06)), nv * 4.24 + Vector((0, 0, 0.18)) + tg * 0.05,
               nv * 4.32 + Vector((0, 0, 0.42)) + tg * 0.12, nv * 4.22 + Vector((0, 0, 0.62)) + tg * 0.14,
               nv * 4.08 + Vector((0, 0, 0.72)) + tg * 0.08]
        _horn(k, root, pts, 0.1, S, "black_gloss", name="crown_horn")
        my.mound(k, root, nv * 4.12, 0.18, 0.05)


# -- ammo and ground ------------------------------------------------------------------------------------


def ammo(k, root, level):
    c = pol(4.95, -100)
    rk = k.empty("ammo", c, parent=root)
    rk.rotation_euler = (0, 0, math.radians(-100))
    k.box("rack_base", (0.46, 1.5, 0.1), (0, 0, 0.05), my.JET, parent=rk, bevel=0.012)
    k.box("rack_rail", (0.4, 1.5, 0.025), (0, 0, 0.5), S, parent=rk, bevel=0.003)
    for sy in (-0.72, 0.72):                             # horn posts at each end, lyre-shaped
        for sx in (-1, 1):
            _horn(k, rk, [(sx * 0.08, sy, 0.08), (sx * 0.16, sy, 0.35), (sx * 0.24, sy, 0.62), (sx * 0.2, sy, 0.84),
                          (sx * 0.1, sy, 0.94)], 0.05, S, "black_gloss", name="rack_horn")
    for i in range(7):
        _shell(k, rk, Vector((0.0, -0.54 + i * 0.18, 0.1)), (math.pi / 2, 0, 0))


def skeletons(k, root, level):
    at = my.at_ground
    if level == 6:
        for r, turn, ang, L in ((4.9, 70, 20, 1.3), (5.1, -60, 150, 1.2), (4.8, 140, -30, 1.1)):
            my.mammal(k, root, at(r, turn), math.radians(ang), L, "calf", mat=BONE, sink=0.3)
    else:
        q = at(5.0, 60)
        my.mammal(k, root, q, math.atan2(q.y, q.x) + math.radians(95), 2.8, "bison", mat=BONE, sink=0.3)
        my.mammal(k, root, at(5.0, -55), math.radians(150), 1.2, "calf", mat=BONE, sink=0.3, curl=1.0)
