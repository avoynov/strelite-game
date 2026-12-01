"""ZIS-3 levels 6 and 7 (SOP 7a): the wolf of the Thracian draco, then the dire wolf.

6  The gun becomes the wolf (alive, black and silver): the barrel ends in a silver wolf's head and
   the shell leaves its open jaws (canines, ears laid back, a ruff round the barrel); the shield is
   a silver mane of layered locks. New mechanism: a revolving drum of six rounds beside the breech
   with a feed arm (faster). Base: a turntable of jet stone ringed with silver thorns; the silver
   skeleton of a draco (the Thracian standard: a wolf's skull on a serpent's body; real snake
   column and a real wolf skull) lies coiled round the track; a draco standard flies from the left
   trail. Ammo: rounds racked between posts wound by silver serpents on a jet base. Ground: hare
   skeletons.
7  The dire wolf (Aenocyon dirus) in bone and soul: the barrel ends in its great skull (massive
   carnassials, a high sagittal crest), the jaws open; its spine runs along the barrel with the
   neural spines raised; the shield is its rib cage with souls glowing behind the ribs. New
   mechanism: a soul condenser behind the breech, piped into it (stronger). Base: the turntable is
   a great vertebra; great ribs rise low out of the ground round the back of the site. Ammo: two
   dire-wolf mandibles as a cradle. Ground: horse and deer skeletons, the dire wolf's prey.
"""
import math

from mathutils import Vector

from . import _myth as my
from .harpoon import _ball, _bone, _snake_column, _sweep
from ..fort import pol

BONE = my.BONE
DECK_R = 1.55
TRACK_R = 2.45


# -- muzzle -------------------------------------------------------------------------------------
def muzzle_head(k, rec, level, BR):
    """Build the head round the end of the barrel (recoil-node space, +Y along the bore) and return
    the y of the bore's mouth."""
    r = 0.05 * BR
    k.tube("barrel_ext", (0, 2.7, 0), (0, 3.08, 0), r, "black_gloss", parent=rec, segs=24, bevel=False)
    if level == 6:
        _wolf_head(k, rec)
        return 3.1
    my.canid_skull(k, rec, (0, 2.38, 0.03), (0, 1, 0), 0.92, BONE, gape=0.32, eyes="soul_core", crest=1.4)
    return 3.12


def _wolf_head(k, rec):
    S = "silver"
    cr = _ball(k, rec, (0, 2.6, 0.1), 0.21, S, subdiv=3)         # cranium
    cr.scale = (1.0, 1.15, 0.85)
    for sx in (-1, 1):                                            # cheeks / jowls
        ch = _ball(k, rec, (sx * 0.14, 2.72, 0.02), 0.13, S, subdiv=2)
        ch.scale = (0.7, 1.1, 0.9)
    _sweep(k, rec, [(0, 2.68, 0.15), (0, 2.95, 0.15), (0, 3.15, 0.13), (0, 3.28, 0.12)], [0.15, 0.11, 0.085, 0.07], S,
           flats=[(1.0, 0.75)] * 4, n=16, name="snout")
    _ball(k, rec, (0, 3.33, 0.15), 0.045, "black_gloss", subdiv=2).scale = (1.2, 0.8, 0.9)   # nose
    _sweep(k, rec, [(0, 2.7, -0.08), (0, 2.95, -0.15), (0, 3.18, -0.22)], [0.1, 0.075, 0.045], S,
           flats=[(1.0, 0.6)] * 3, n=12, name="lower_jaw")
    _ball(k, rec, (0, 3.0, -0.04), 0.09, "flesh_dark", subdiv=2).scale = (0.9, 1.4, 0.6)       # the mouth inside
    for sx in (-1, 1):
        k.tube("canine", (sx * 0.055, 3.2, 0.07), (sx * 0.06, 3.22, -0.06), 0.022, "ivory", radius_end=0.003, parent=rec,
               segs=8, bevel=False)
        k.tube("canine_low", (sx * 0.05, 3.12, -0.19), (sx * 0.055, 3.14, -0.08), 0.019, "ivory", radius_end=0.003,
               parent=rec, segs=8, bevel=False)
        for f in (2.95, 3.05):
            k.tube("tooth", (sx * 0.08, f, 0.06), (sx * 0.08, f, 0.0), 0.012, "ivory", radius_end=0.003, parent=rec,
                   segs=6, bevel=False)
        k.torus("eye_ring", 0.034, 0.01, (sx * 0.12, 2.85, 0.2), "gold_trim", rot=(0, math.pi / 2 - sx * 0.5, 0),
                parent=rec, segs=14, tube_segs=4)
        _ball(k, rec, (sx * 0.118, 2.85, 0.2), 0.028, "black_gloss", subdiv=2)
        # ears laid back, pointed
        k.cylinder("ear", 0.08, 0.26, (sx * 0.1, 2.55, 0.22), S, segs=3, radius_top=0.005,
                   rot=(-0.55, sx * 0.35, 0), parent=rec)
    for i in range(22):                                            # the ruff: silver locks swept back over the barrel
        a = 2 * math.pi * i / 22
        n = Vector((math.cos(a), 0, math.sin(a)))
        base = Vector((0, 2.5, 0.05)) + n * 0.2
        tip = base + n * 0.12 - Vector((0, 0.42, 0)) + Vector((0, 0, 0.02))
        k.beam("ruff_lock", base, tip, (0.09, 0.02), S, section_end=(0.01, 0.01), parent=rec, bevel=False)


# -- on the cradle: the shell drum (6+), the spine and the condenser (7) ------------------------------
def on_cradle(k, piv, rec, level):
    # 6+: a revolving drum of six rounds on the right of the breech, a feed arm swings each into the tray
    c = Vector((0.38, -0.78, 0.16))
    k.cylinder("drum_case", 0.22, 0.78, c - Vector((0, 0.39, 0)), "iron_black", segs=6, rot=(-math.pi / 2, 0, 0),
               parent=piv, bevel=0.01)
    for y in (-0.39, 0.39):
        k.cylinder("drum_end", 0.235, 0.035, c + Vector((0, y - 0.0175, 0)), "silver", segs=24,
                   rot=(-math.pi / 2, 0, 0), parent=piv)
    for i in range(6):
        a = 2 * math.pi * i / 6
        p = c + Vector((math.cos(a) * 0.14, 0.4, math.sin(a) * 0.14))
        k.cylinder("drum_round", 0.04, 0.05, p, "brass", segs=12, rot=(-math.pi / 2, 0, 0), parent=piv)
        k.cylinder("drum_primer", 0.012, 0.005, p - Vector((0, 0.84, 0)), "copper", segs=8, rot=(-math.pi / 2, 0, 0),
                   parent=piv, bevel=False)
    k.box("drum_bracket", (0.2, 0.12, 0.08), (0.24, -0.6, 0.08), "silver", parent=piv, bevel=0.005)
    k.beam("feed_arm", c + Vector((-0.12, -0.42, -0.06)), (0.06, -1.25, -0.06), (0.04, 0.03), "silver", parent=piv,
           bevel=0.004)
    k.cylinder("star_wheel", 0.1, 0.03, c + Vector((0, -0.43, 0)), "silver", segs=6, rot=(-math.pi / 2, 0, 0),
               parent=piv)
    if level < 7:
        return
    # 7: the dire wolf's spine along the barrel, neural spines raised
    for i in range(16):
        y = 0.25 + i * 0.145
        rr = 0.085 - 0.002 * i
        z = 0.075 * 1.5 - 0.005 * i + 0.04
        v = _ball(k, rec, (0, y, z + rr * 0.6), rr, BONE, subdiv=2)
        v.scale = (1.1, 0.7, 0.8)
        _bone(k, rec, [Vector((0, y, z + rr * 1.1)), Vector((0, y - 0.07, z + rr * 1.1 + 0.11 - 0.004 * i))], 0.022,
              0.008, BONE, "neural_spine", n=5)
        for sx in (-1, 1):
            _bone(k, rec, [Vector((sx * rr * 0.6, y, z + rr * 0.5)), Vector((sx * (rr + 0.06), y + 0.02, z + rr * 0.3))],
                  0.014, 0.006, BONE, "transverse", n=4)
    # the soul condenser on a bracket behind the breech, its pipe into the breech ring
    b = Vector((-0.42, -1.25, -0.25))
    k.beam("cond_bracket", (-0.12, -0.95, -0.12), b + Vector((0.05, 0, 0.04)), (0.06, 0.06), "silver", parent=piv,
           bevel=0.004)
    my.condenser(k, piv, b, hgt=0.7, r=0.1,
                 pipe=[Vector((-0.42, -1.1, 0.62)), Vector((-0.2, -0.9, 0.3)), Vector((-0.14, -0.78, 0.1))])


# -- on the gun: the mane (6) / rib cage (7) on the shield, the draco standard ---------------------------
def on_gun(k, gun, level):
    sh = next(o for o in gun.children if o.name.startswith("shield") and o.type == "EMPTY")
    if level == 6:
        for layer in range(2):
            for sx in (-1, 1):
                for i in range(13):
                    x0 = sx * (0.16 + 0.05 * i + 0.025 * layer)
                    top = Vector((x0 * 0.7, 0.03 + 0.025 * layer, 1.08 - 0.012 * i))
                    mid = Vector((x0 + sx * 0.12, 0.06 + 0.025 * layer, 0.62 - 0.02 * i))
                    end = Vector((x0 + sx * 0.2, 0.05 + 0.02 * layer, 0.12 + 0.01 * i + 0.08 * layer))
                    k.beam("mane_lock", top, mid, (0.09, 0.014), "silver" if (i + layer) % 3 else "silver_satin",
                           section_end=(0.075, 0.012), parent=sh, bevel=False)
                    k.beam("mane_lock", mid, end, (0.075, 0.012), "silver" if (i + layer) % 3 else "silver_satin",
                           section_end=(0.01, 0.008), parent=sh, bevel=False)
            for i in range(9):                               # standing crest of the mane over the top
                x = -0.5 + i * 0.125
                k.beam("mane_crest", (x, 0.0, 1.0), (x * 1.1, -0.18, 1.28 - 0.08 * abs(x)), (0.07, 0.02), "silver",
                       section_end=(0.005, 0.005), parent=sh, bevel=False)
        _draco_standard(k, gun)
    else:
        for sx in (-1, 1):                                   # the rib cage over the shield; souls behind it
            for i in range(7):
                z = 0.12 + i * 0.12
                pts = [Vector((sx * 0.14, 0.06, z + 0.05)), Vector((sx * 0.42, 0.11, z + 0.02)),
                       Vector((sx * 0.68, 0.08, z - 0.06)), Vector((sx * 0.8, 0.0, z - 0.16))]
                _bone(k, sh, pts, 0.03, 0.02, BONE, "rib", n=6)
        _sweep(k, sh, [Vector((0, 0.07, 0.05)), Vector((0, 0.08, 0.5)), Vector((0, 0.07, 0.98))], [0.06, 0.07, 0.05],
               BONE, flats=[(1.0, 0.45)] * 3, n=10, name="sternum")
        for i in range(8):
            _ball(k, sh, (0, 0.1, 0.1 + i * 0.12), 0.05, BONE, subdiv=1).scale = (1.2, 0.6, 0.8)
        for sx in (-1, 1):
            k.box("soul_panel", (0.55, 0.01, 0.75), (sx * 0.47, 0.012, 0.47), "soul_smoke", parent=sh, bevel=False)
        for i in range(9):                                   # the mane's crest (user: keep VI's horns), gold
            x = -0.5 + i * 0.125
            k.beam("mane_crest", (x, 0.0, 1.0), (x * 1.15, -0.22, 1.36 - 0.08 * abs(x)), (0.08, 0.024), "gold_trim",
                   section_end=(0.005, 0.005), parent=sh, bevel=False)
        _draco_standard(k, gun, level)


def _draco_standard(k, gun, level=6):
    """The Thracian draco on a pole at the left trail: a silver wolf's head and a cloth tube (VII: a
    gold pole, the head in lacquered bone with soul eyes)."""
    a = Vector((-0.95, -1.75, 0.36))
    top = a + Vector((0.0, 0.0, 1.9))
    k.tube("draco_pole", a, top, 0.025, "silver" if level == 6 else "gold_trim", parent=gun, segs=10, bevel=False)
    my.canid_skull(k, gun, top + Vector((0, -0.06, 0.04)), (0.25, 1, 0), 0.24, "silver" if level == 6 else my.BONE7,
                   gape=0.35, teeth="silver" if level == 6 else "gold_trim", crest=0.6,
                   eyes=None if level == 6 else "soul_core")
    pts = [top + Vector((-0.05, -0.12 - 0.18 * i, 0.05 - 0.07 * i * i * 0.1 + 0.04 * math.sin(i * 1.3)))
           for i in range(8)]
    _sweep(k, gun, pts, [0.08, 0.085, 0.08, 0.075, 0.07, 0.06, 0.05, 0.035], "cloth_oxblood", n=12, name="draco_cloth")


# -- static base ---------------------------------------------------------------------------------------
def base(k, root, level):
    if level == 6:
        k.cylinder("jet_deck", DECK_R, 0.12, (0, 0, 0), my.JET, segs=40, parent=root, bevel=0.015)
        k.torus("deck_rim", DECK_R, 0.022, (0, 0, 0.11), "silver", parent=root, segs=64, tube_segs=6)
        my.scale_ring(k, root, 0.125, DECK_R - 0.12, n=40, size=0.08)
        my.thorns(k, root, (0, 0, 0), DECK_R + 0.02, 0.06, n=28, L=0.2, droop=0.0, rb=0.035)
        _draco_coil(k, root)
    else:
        my.vertebra_disc(k, root, 0.0, DECK_R, h=0.14, knuckles=16)
        k.cylinder("neural_canal", 0.3, 0.005, (0, 0, 0.14), "iron_black", segs=24, parent=root, bevel=False)

        def avoid(a):
            d = math.degrees(a)
            return abs(((d + 45 + 180) % 360) - 180) < 75
        my.great_ribs(k, root, 3.45, n=10, h=1.0, lean=-0.35, avoid=avoid, rr=0.08)


def _draco_coil(k, root):
    """A draco's silver skeleton (wolf skull, serpent body) lying coiled on the ground round the track."""
    pts, radii, wall = [], [], []
    n = 90
    for i in range(n):
        t = i / (n - 1)
        deg = 240 - 250 * t                                  # tail far behind, head toward the camera
        r = 3.15 + 0.12 * math.sin(t * 9)
        p = pol(r, deg)
        rr = 0.05 + 0.12 * math.sin(math.pi * min(1.0, t * 1.15)) ** 0.5
        p.z = rr * 0.9 + (0.3 * max(0.0, t - 0.92) / 0.08)
        pts.append(p)
        radii.append(rr)
        wall.append(Vector((0, 0, -1)))
    _snake_column(k, root, pts, radii, wall, int(n * 0.2), n - 4, mat="silver")
    hd = (pts[-1] - pts[-2]).normalized()
    hd = (hd + Vector((0, 0, 0.15))).normalized()
    my.canid_skull(k, root, pts[-1] + hd * 0.02, hd, 0.62, "silver", gape=0.4, teeth="silver")


# -- ammo and ground ------------------------------------------------------------------------------------
def ammo(k, root, level):
    from .zis3 import _round76
    c = pol(3.45, -100)
    yaw = math.radians(-100)
    rk = k.empty("ammo", c, parent=root)
    rk.rotation_euler = (0, 0, yaw)
    if level == 6:
        k.box("rack_base", (0.38, 1.0, 0.1), (0, 0, 0.05), my.JET, parent=rk, bevel=0.012)
        for sy in (-0.48, 0.0, 0.48):                        # posts wound by silver serpents
            k.tube("rack_post", (0, sy, 0.1), (0, sy, 0.72), 0.025, "silver", parent=rk, segs=10, bevel=False)
            coil = [Vector((0.055 * math.cos(u), sy + 0.055 * math.sin(u), 0.12 + 0.55 * u / (2 * math.pi * 4)))
                    for u in [2 * math.pi * 4 * j / 60 for j in range(61)]]
            _sweep(k, rk, coil, [0.022] * 60 + [0.012], "silver", n=8, name="serpent")
            _ball(k, rk, coil[-1] + Vector((0, 0, 0.02)), 0.03, "silver", subdiv=2).scale = (1.4, 0.8, 0.7)
        for z in (0.35, 0.62):
            k.box("rack_rail", (0.32, 1.0, 0.025), (0, 0, z), "silver", parent=rk, bevel=0.003)
        for i in range(6):
            _round76(k, rk, Vector((0.0, -0.4 + i * 0.16, 0.1)), (math.pi / 2, 0, 0), "paint_shell_dark")
    else:
        for sy in (-0.4, 0.4):                               # two dire-wolf mandibles, teeth up
            e = k.empty("mandible", (0, sy, 0), parent=rk)
            pts = [Vector((-0.5, 0, 0.32)), Vector((-0.45, 0, 0.08)), Vector((0.0, 0, 0.1)), Vector((0.45, 0, 0.14)),
                   Vector((0.55, 0, 0.1))]
            _sweep(k, e, pts, [0.05, 0.08, 0.075, 0.065, 0.05], BONE, flats=[(0.45, 1.0)] * 5, n=12, name="mandible")
            for f in range(7):
                x = -0.2 + f * 0.1
                k.tube("tooth", (x, 0, 0.18), (x, 0, 0.26 + (0.08 if f == 6 else 0.0)), 0.018 + (0.01 if f == 6 else 0),
                       "ivory", radius_end=0.003, parent=e, segs=6, bevel=False)
            my.mound(k, rk, Vector((-0.4, sy, 0)), 0.2, 0.05)
        for i in range(5):
            _round76(k, rk, Vector((-0.42 + i * 0.12, -0.6, 0.28)), (0, 0, 0), "paint_shell_dark")


def skeletons(k, root, level):
    at = my.at_ground
    if level == 6:
        for r, turn, ang, L in ((3.2, 60, 30, 0.75), (3.35, -95, 160, 0.7), (3.1, 120, -40, 0.65), (3.4, 15, 210, 0.7)):
            my.mammal(k, root, at(r, turn), math.radians(ang), L, "hare", mat=BONE, sink=0.3)
    else:
        q = at(3.3, 80)
        my.mammal(k, root, q, math.atan2(q.y, q.x) + math.radians(95), 2.3, "horse", mat=BONE, sink=0.3)
        q = at(3.2, -105)
        my.mammal(k, root, q, math.atan2(q.y, q.x) - math.radians(80), 1.6, "deer", mat=BONE, sink=0.3, curl=1.0)
        my.mammal(k, root, at(3.4, 20), math.radians(200), 0.75, "hare", mat=BONE, sink=0.3)
