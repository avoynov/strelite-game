"""Душевадица (game id harpoon): a whaling harpoon gun set high on a tower, like the gun on the bow
of a whale catcher (Svend Foyn, 1870). Each hit tears out a share of the target's full health
through any armour; pale ghostly smoke shows at the target. Hits air. 2x2 tiles.
Sketch v3 approved 2026-11-23 (user: tall; winch up by the breech; springs from 3; vessels at 5).

How it works (every part has a job and hangs on something):
- The tower is static. On its platform sits a turntable (the turret); everything that must aim
  turns with it, so the line never twists: the pedestal, the gun, the harpoon, the line, the winch,
  the line basket, the accumulator mast and the soul vessels.
- The gun lies on trunnions in a fork on the pedestal and is aimed by hand (a tiller bar at 1-3,
  a pistol grip at 4-5). The harpoon sits in the bore and sticks out of the muzzle.
- The forerunner (the line's first length) is tied to a sliding ring on the harpoon shaft and
  hangs in a short loop under the muzzle. At 1 it runs back to a basket of coiled line on the
  turntable. From 2 it goes to a winch drum behind the gun (crank handles, a band brake on a flange,
  a brake lever). From 3 it first goes up over a sheave hung from springs on a mast (the
  accumulator): when a hit target pulls, the sheave is dragged down and the springs stretch,
  so the line does not snap. Then down to the drum.
- Firing: 1 a slow match on a linstock in a holder; 2-3 a percussion hammer with a lanyard;
  4-5 a sliding breech block with a lever, a pistol grip and a trigger rod.
- 5: glass vessels of pale smoke stand on the turntable, copper pipes run from their lids to the
  breech: the smoke charge goes into the harpoon's head.
- The crew climbs up a ladder (rope, timber, iron rungs, a caged steel ladder, black steel with
  silver hoops); from 2 a railing round the platform, lower than the barrel.

Look per level (tower / turning base / mechanism / ammo on the ground):
  1  three lashed logs, boards on top, rope ladder / a swivel post with an iron fork / slow match,
     line basket / two plain harpoons leaning on a leg
  2  tarred timber trestle with cross braces / cast-iron bow pedestal / + winch with band brake /
     a rack of fluked harpoons
  3  oak tower with iron bands on a dressed-stone foot / steel pedestal on a riveted ring /
     + accumulator mast with springs / a crate of grenade-headed harpoons
  4  riveted steel lattice tower, bronze trim / bronze-rimmed turntable / + sliding breech block,
     pistol grip / a rack of bronze-capped harpoons
  5  black steel tower on curved legs with silver bands / silver-banded turntable / + soul
     vessels / a lacquered case of silver-headed harpoons
Front is local +Y. Returns (root, turret).
"""
import math

import bpy
from mathutils import Vector

from .. import materials_photoreal as mp
from ..geo import Kit
from .trebuchet import _ball, ground_spot

LEVELS = (1, 2, 3, 4, 5, 6, 7)
FRAME_M = 12.0
TARGET_Z = 3.0
SPRITE_WH_M = (18.0, 16.0)        # tall tower; its shadow runs far to the right
ANCHOR_FROM_BOTTOM_M = 4.0
SWEEP_M = 0.9                     # turntable, winch and mast; the barrel passes above the railing
FOOTPRINT_M = 3.6                 # 2x2 tiles of 4 m
ROUND_DIRS = 32                   # the flying harpoon is drawn per heading
ROUND_FRAME_M = 2.8

HT = {1: 3.2, 2: 3.6, 3: 4.0, 4: 4.4, 5: 4.8, 6: 5.2, 7: 5.6}       # platform top
GUN_Z = 1.2                                          # gun axis above the platform
GS = 1.3                                             # the gun is drawn 1.3x so it reads at game zoom
GSL = {7: 1.75}                                      # 7: the bone whale is drawn bigger still
GUN_ZL = {7: 1.45}                                   # ... and stands higher on its pedestal
EL = math.radians(4)                                 # the gun's rest elevation

STYLE = {
    1: dict(gun="iron_worn", fit="iron_forged", wood="timber_raw", line="hemp", head="iron_worn"),
    2: dict(gun="iron_black", fit="iron_forged", wood="timber_tarred", line="hemp", head="iron_forged"),
    3: dict(gun="steel_worn", fit="iron_black", wood="timber_oak", line="rope", head="steel_worn"),
    4: dict(gun="gunmetal", fit="bronze_old", wood="timber_oak", line="rope", head="bronze_old"),
    5: dict(gun="iron_black", fit="silver", wood="timber_varnish", line="steel_cable", head="black_gloss"),
    6: dict(gun="iron_black", fit="silver", wood="timber_varnish", line="steel_cable", head="black_gloss"),
    7: dict(gun="iron_black", fit="silver", wood="timber_varnish", line="steel_cable", head="black_gloss"),
}
FIRE = [(-0.06, True), (-0.16, False), (-0.12, False), (-0.07, False), (-0.03, False), (0.0, True)]
FIRE_FRAMES = len(FIRE)
RELEASE_FRAME = 2
RELOAD_FROM = 6
FIRE_FPS = 12
LOOP = False
_RIG = {}


def build(style, level=1):
    k = Kit(style)
    s = STYLE[level]
    _RIG.clear()
    root = k.empty("harpoon")
    H = HT[level]
    _tower(k, root, level, s, H)
    _ammo(k, root, level, s)
    _skeletons(k, root, level)
    turret = k.empty("turret", (0, 0, 0), parent=root)
    turret["node"] = "turret"
    mp.set_reference(turret)
    _turret(k, turret, level, s, H)
    set_fire_frame(0)
    return root, turret


def ground(level):
    from ..terrain import Patch
    return Patch(r_solid=FOOTPRINT_M - 1.0, r_out=FOOTPRINT_M - 0.3, r_bare=2.2, seed=83, ragged=0.5)


# -- the tower (static): the building itself is tall ---------------------------------------------------
def _frustum_sq(k, root, name, z0, z1, r0, r1, mat, bevel=True):
    """A square tower body tapering from half-width r0 at z0 to r1 at z1."""
    v = [(sx * r, sy * r, z) for z, r in ((z0, r0), (z1, r1)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return k._finish(k.mesh(name, v, f), mat, bevel=bevel, parent=root)


def _rz(z, z0, z1, r0, r1):
    return r0 + (r1 - r0) * (z - z0) / (z1 - z0)


def _slope(z0, z1, r0, r1):
    return math.atan2(r0 - r1, z1 - z0)


def _on_sq(face, u, z, z0, z1, r0, r1, out=0.0):
    """A point on face +X ('x') or +Y ('y') of a square frustum; u in -1..1 along the face."""
    r = _rz(z, z0, z1, r0, r1) + out
    if face == "x":
        return Vector((r, u * r, z))
    return Vector((u * r, -r, z)) if face == "-y" else Vector((u * r, r, z))


def _sq_opening(k, root, face, u, z, w, h, z0, z1, r0, r1, mat, frame=None):
    """A door or window on a square face: a dark (or lit) pane, leaning with the wall, and a frame."""
    c = _on_sq(face, u, z + h / 2, z0, z1, r0, r1, 0.01)
    tilt = _slope(z0, z1, r0, r1)
    rot = (0, -tilt, 0) if face == "x" else ((-tilt, 0, 0) if face == "-y" else (tilt, 0, 0))
    size = (0.04, w, h) if face == "x" else (w, 0.04, h)
    k.box("opening", size, c, mat, rot=rot, parent=root, bevel=False)
    if frame:
        fs = (0.05, w + 0.1, h + 0.1) if face == "x" else (w + 0.1, 0.05, h + 0.1)
        c2 = _on_sq(face, u, z + h / 2, z0, z1, r0, r1, -0.005)
        k.box("opening_frame", fs, c2, frame, rot=rot, parent=root, bevel=0.01)


def _round_opening(k, root, a, z, w, h, r, mat, frame=None, arch=False, tilt=0.0):
    n = Vector((math.cos(a), math.sin(a), 0))
    c = n * (r + 0.01) + Vector((0, 0, z + h / 2))
    e = k.empty("opening_at", c, parent=root)
    e.rotation_euler = (tilt, 0, a + math.pi / 2)                  # local Y = outward... X along wall
    e.rotation_euler = (0, 0, a - math.pi / 2)
    k.box("opening", (w, 0.06, h), (0, 0, 0), mat, parent=e, bevel=False)
    if arch:
        k.cylinder("opening_arch", w / 2, 0.06, (0, -0.03, h / 2), mat, segs=16, rot=(-math.pi / 2, 0, 0), parent=e,
                   bevel=False)
    if frame:
        k.box("opening_frame", (w + 0.12, 0.05, h + 0.08), (0, -0.02, 0), frame, parent=e, bevel=0.01)
        if arch:
            k.torus("arch_frame", w / 2 + 0.03, 0.035, (0, 0.0, h / 2), frame, rot=(math.pi / 2, 0, 0), parent=e,
                    segs=20, tube_segs=6)


def _gallery_sq(k, root, level, H, R, deck_mat, post, rail):
    k.box("deck", (2 * R + 0.05, 2 * R + 0.05, 0.12), (0, 0, H - 0.06), deck_mat, parent=root, bevel=0.01)
    _railing(k, root, level, H, R, True, post, rail)


def _railing(k, root, level, H, R, square, post="iron_black", top="iron_black"):
    h = 0.6
    if square:
        cs = [Vector((sx * R, sy * R, H)) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        for i in range(4):
            a, b = cs[i], cs[(i + 1) % 4]
            for t in (0.0, 0.5):
                p = a + (b - a) * t
                k.beam("rail_post", p, p + Vector((0, 0, h)), (0.06, 0.06), post, parent=root)
            k.beam("rail", a + Vector((0, 0, h)), b + Vector((0, 0, h)), (0.07, 0.05), top, parent=root)
            k.beam("rail_mid", a + Vector((0, 0, h / 2)), b + Vector((0, 0, h / 2)), (0.04, 0.04), post, parent=root)
    else:
        for j in range(16):
            b = 2 * math.pi * j / 16
            p = Vector((R * math.cos(b), R * math.sin(b), H))
            k.tube("rail_post", p, p + Vector((0, 0, h)), 0.025, post, parent=root, segs=8)
        k.torus("rail", R, 0.03, (0, 0, H + h), top, parent=root, segs=48, tube_segs=8)
        k.torus("rail_mid", R, 0.018, (0, 0, H + h / 2), post, parent=root, segs=48, tube_segs=6)


def _tower(k, root, level, s, H):
    if level == 1:
        _tower_logs(k, root, H)
    elif level == 2:
        _tower_planks(k, root, H)
    elif level == 3:
        _tower_stone(k, root, H)
    elif level == 4:
        _tower_iron(k, root, H)
    elif level == 5:
        _tower_dark(k, root, H)
    elif level == 6:
        _tower_serpent(k, root, H)
    else:
        _tower_skeleton(k, root, H)


def _tower_logs(k, root, H):
    """1: a crib of notched logs crossing at the corners, ends sticking out; a low door, a look-out
    slit; boards on top on log corbels."""
    r0, r1 = 0.95, 0.72
    _frustum_sq(k, root, "core", 0, H - 0.05, r0 - 0.1, r1 - 0.1, "timber_raw")
    lr = 0.11
    n = int((H - 0.05) / lr)
    for i in range(n):
        z = lr * (i + 0.5)
        r = _rz(z, 0, H, r0, r1)
        for sgn in (-1, 1):
            if i % 2 == 0:
                a, b = Vector((-r - 0.14, sgn * r, z)), Vector((r + 0.14, sgn * r, z))
            else:
                a, b = Vector((sgn * r, -r - 0.14, z)), Vector((sgn * r, r + 0.14, z))
            k.tube("log", a, b, lr * 0.55, "log", parent=root, segs=9, bevel=False)
    _sq_opening(k, root, "-y", 0.3, 0.0, 0.5, 1.05, 0, H, r0 + 0.05, r1 + 0.05, "slate", "timber_raw")
    _sq_opening(k, root, "x", 0.0, 2.2, 0.12, 0.35, 0, H, r0 + 0.05, r1 + 0.05, "slate")
    for j in range(7):
        k.box("board", (1.75, 0.24, 0.05), (0, -0.75 + 0.25 * j, H - 0.025), "timber_raw", parent=root, bevel=0.01)
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        k.tube("corbel", (sx * 0.78, sy * 0.78, H - 0.55), (sx * 0.85, sy * 0.85, H - 0.06), 0.07, "log", parent=root,
               segs=8)


def _tower_planks(k, root, H):
    """2: a timber frame clad in vertical tarred boards, iron hoops, lit windows, a door; a gallery
    on brackets with a railing."""
    r0, r1 = 1.0, 0.7
    _frustum_sq(k, root, "body", 0, H - 0.1, r0, r1, "timber_tarred", bevel=0.02)
    for face in ("x", "-y"):
        for j in range(1, 10):
            u = -1 + 2 * j / 10
            k.beam("batten", _on_sq(face, u, 0.0, 0, H - 0.1, r0, r1, 0.012),
                   _on_sq(face, u, H - 0.1, 0, H - 0.1, r0, r1, 0.012), (0.03, 0.02), "timber_oak", parent=root)
    for z in (0.15, 1.3, 2.4, H - 0.3):
        r = _rz(z, 0, H - 0.1, r0, r1) + 0.03
        cs = [Vector((sx * r, sy * r, z)) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        for i in range(4):
            k.beam("hoop", cs[i], cs[(i + 1) % 4], (0.05, 0.1), "iron_black", parent=root)
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):   # corner posts
        k.beam("corner", Vector((sx * (r0 + 0.02), sy * (r0 + 0.02), 0)), Vector((sx * (r1 + 0.02), sy * (r1 + 0.02), H - 0.1)),
               (0.1, 0.1), "timber_oak", parent=root)
    _sq_opening(k, root, "-y", 0.3, 0.0, 0.55, 1.1, 0, H - 0.1, r0, r1, "slate", "timber_oak")
    _sq_opening(k, root, "x", -0.1, 1.55, 0.3, 0.45, 0, H - 0.1, r0, r1, "lamp_glow", "timber_oak")
    _sq_opening(k, root, "-y", -0.4, 2.6, 0.26, 0.4, 0, H - 0.1, r0, r1, "lamp_glow", "timber_oak")
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1), (1, 0), (0, 1), (-1, 0), (0, -1)):   # gallery brackets
        a = Vector((sx * r1, sy * r1, H - 0.75))
        b = Vector((sx * 0.98, sy * 0.98, H - 0.12))
        k.beam("bracket", a, b, (0.07, 0.07), "timber_oak", parent=root)
    _gallery_sq(k, root, 2, H, 1.0, "timber_raw", "timber_tarred", "timber_tarred")


def _tower_stone(k, root, H):
    """3: a round tower of dressed stone courses, an arched door, arrow slits, a corbelled crown with
    merlons lower than the gun."""
    z1, r0, r1 = H - 0.45, 1.08, 0.82
    rnd = __import__("random").Random(31)
    n = 13
    for i in range(n):                               # courses, each a little proud or shy
        za, zb = z1 * i / n, z1 * (i + 1) / n
        ra, rb = _rz(za, 0, z1, r0, r1), _rz(zb, 0, z1, r0, r1)
        j = rnd.uniform(-0.012, 0.012)
        k.cylinder("course", ra + j, zb - za - 0.012, (0, 0, za), "stone_dressed", segs=40, radius_top=rb + j,
                   parent=root, bevel=0.012)
    k.cylinder("core", r0 - 0.03, z1, (0, 0, 0), "slate", segs=40, radius_top=r1 - 0.03, parent=root, bevel=False)
    _round_opening(k, root, math.radians(-45), 0.0, 0.55, 0.95, r0, "slate", "stone_pale", arch=True)
    for a, z in ((-80, 1.3), (-10, 2.2), (-50, 3.0)):
        _round_opening(k, root, math.radians(a), z, 0.1, 0.5, _rz(z + 0.25, 0, z1, r0, r1) - 0.01, "slate", "stone_pale")
    for j in range(16):                              # corbels carrying the crown
        a = 2 * math.pi * j / 16
        k.beam("corbel", Vector((r1 * math.cos(a), r1 * math.sin(a), z1 - 0.35)),
               Vector(((r1 + 0.2) * math.cos(a), (r1 + 0.2) * math.sin(a), z1 + 0.02)), (0.14, 0.14), "stone_dressed",
               parent=root)
    k.cylinder("crown", 1.08, 0.45, (0, 0, z1), "stone_dressed", segs=40, parent=root, bevel=0.02)
    for j in range(12):                              # merlons on the rim, gaps between
        a = 2 * math.pi * (j + 0.5) / 12
        e = k.empty("merlon_at", (1.0 * math.cos(a), 1.0 * math.sin(a), H), parent=root)
        e.rotation_euler = (0, 0, a)
        k.box("merlon", (0.16, 0.3, 0.32), (0, 0, 0.16), "stone_dressed", parent=e, bevel=0.015)
    for z in (1.0, 2.6):
        k.torus("iron_band", _rz(z, 0, z1, r0, r1) + 0.01, 0.025, (0, 0, z), "iron_black", parent=root, segs=48,
                tube_segs=6)


def _tower_iron(k, root, H):
    """4: riveted iron plates in courses, staggered seams, rivet rows, bronze bands, portholes, an iron
    door; a gallery deck with a railing."""
    z1, r0, r1 = H - 0.15, 1.0, 0.82
    n = 7
    for i in range(n):
        za, zb = z1 * i / n, z1 * (i + 1) / n
        ra, rb = _rz(za, 0, z1, r0, r1), _rz(zb, 0, z1, r0, r1)
        k.cylinder("plate_course", ra + 0.012 * (i % 2), zb - za, (0, 0, za), "gunmetal", segs=40,
                   radius_top=rb + 0.012 * (i % 2), parent=root, bevel=0.006)
        for j in range(24):                          # rivets on the lap
            a = 2 * math.pi * j / 24
            r = rb + 0.012 * (i % 2)
            _ball(k, root, (r * math.cos(a), r * math.sin(a), zb - 0.04), 0.017, "steel_worn", subdiv=1)
        for j in range(3):                           # staggered vertical seams
            a = 2 * math.pi * (j / 3 + 0.17 * (i % 2))
            k.beam("seam", Vector((ra * math.cos(a), ra * math.sin(a), za)), Vector((rb * math.cos(a), rb * math.sin(a), zb)),
                   (0.05, 0.02), "steel_worn", parent=root)
    for z in (0.35, 2.2):
        k.torus("bronze_band", _rz(z, 0, z1, r0, r1) + 0.02, 0.04, (0, 0, z), "bronze_old", parent=root, segs=48,
                tube_segs=8)
    _round_opening(k, root, math.radians(-45), 0.45, 0.55, 1.05, _rz(0.9, 0, z1, r0, r1), "iron_black", "bronze_old")
    for a, z in ((-80, 1.4), (-10, 1.4), (-45, 3.0)):
        r = _rz(z, 0, z1, r0, r1)
        n_ = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        c = n_ * (r + 0.02) + Vector((0, 0, z))
        rot = n_.to_track_quat("Z", "Y").to_euler()
        k.torus("porthole", 0.15, 0.035, c, "bronze_old", rot=rot, parent=root, segs=20, tube_segs=6)
        k.cylinder("porthole_glass", 0.13, 0.02, c - n_ * 0.01, "lamp_glow", segs=20, rot=rot, parent=root, bevel=False)
    k.cylinder("deck", 1.15, 0.15, (0, 0, H - 0.15), "gunmetal", segs=40, parent=root)
    k.torus("deck_trim", 1.15, 0.03, (0, 0, H - 0.02), "bronze_old", parent=root, segs=48, tube_segs=6)
    for j in range(12):
        a = 2 * math.pi * j / 12
        k.beam("deck_knee", Vector((r1 * math.cos(a), r1 * math.sin(a), H - 0.55)),
               Vector((1.1 * math.cos(a), 1.1 * math.sin(a), H - 0.15)), (0.05, 0.08), "gunmetal", parent=root)
    _railing(k, root, 4, H, 1.1, False, "gunmetal", "bronze_old")


def _dark_body(k, root, H, r0, r1, n=10):
    z1 = H - 0.16
    for i in range(n):
        za, zb = z1 * i / n, z1 * (i + 1) / n
        k.cylinder("course", _rz(za, 0, z1, r0, r1), zb - za - 0.01, (0, 0, za), "stone_jet", segs=48,
                   radius_top=_rz(zb, 0, z1, r0, r1), parent=root, bevel=0.01)
    return z1


def _dark_deck(k, root, level, H, r1, R=1.2):
    k.cylinder("deck", R, 0.16, (0, 0, H - 0.16), "iron_black", segs=48, parent=root)
    k.torus("deck_trim", R, 0.03, (0, 0, H - 0.02), "silver", parent=root, segs=48, tube_segs=6)
    for j in range(12):
        a = 2 * math.pi * j / 12
        k.beam("deck_knee", Vector((r1 * math.cos(a), r1 * math.sin(a), H - 0.6)),
               Vector(((R - 0.05) * math.cos(a), (R - 0.05) * math.sin(a), H - 0.16)), (0.05, 0.08), "iron_black",
               parent=root)
    _railing(k, root, level, H, R - 0.05, False, "iron_black", "silver")


def _tower_dark(k, root, H):
    """5: dark stone; four buttresses swept like a manta's wings, capped in silver; pointed windows
    glowing with pale smoke; silver bands; a dark gallery with a silver rail."""
    r0, r1 = 1.1, 0.8
    z1 = _dark_body(k, root, H, r0, r1)
    for j in range(4):                               # wing buttresses between the faces the camera sees
        a = math.pi / 4 + math.pi / 2 * j + math.pi / 4
        n = Vector((math.cos(a), math.sin(a), 0))
        inner, outer = [], []
        for i in range(9):
            t = i / 8
            z = 2.6 * t
            r = _rz(z, 0, z1, r0, r1) - 0.04
            w = 0.62 * (1 - t) ** 1.6 + 0.03
            sweep = 0.12 * math.sin(math.pi * t)
            inner.append(n * r + Vector((0, 0, z)))
            outer.append(n * (r + w) + Vector((0, 0, z + sweep)))
        _fin(k, root, inner, outer, 0.14, "stone_jet", "buttress")
        _chain(k, root, [p + n * 0.02 for p in outer], 0.035, 0.02, "silver", "buttress_cap")
    for z in (0.3, 2.4, 3.9):
        k.torus("silver_band", _rz(z, 0, z1, r0, r1) + 0.04, 0.04, (0, 0, z), "silver", parent=root, segs=48,
                tube_segs=8)
    _round_opening(k, root, math.radians(-45), 0.0, 0.55, 1.0, r0, "slate", "silver", arch=True)
    for a, z in ((-75, 1.2), (-15, 1.9), (-60, 2.9), (-30, 3.6)):
        _round_opening(k, root, math.radians(a), z, 0.3, 0.6, _rz(z + 0.25, 0, z1, r0, r1), "soul_smoke", "silver",
                       arch=True)
    _dark_deck(k, root, 5, H, r1)


def _frames(pts):
    """Twist-free (tangent, side, up) frames along a polyline, up kept on the sky side."""
    pts = [Vector(p) for p in pts]
    m = len(pts)
    T = [(pts[min(i + 1, m - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(m)]
    side = T[0].cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
    out = []
    for i in range(m):
        if i:
            side = (side - T[i] * side.dot(T[i])).normalized()
        u = side.cross(T[i]).normalized()
        out.append((T[i], side, u) if u.z >= 0 else (T[i], -side, -u))
    return out


def _arc_pts(c, side, up, r, a0, a1, n=10):
    return [c + (side * math.cos(a0 + (a1 - a0) * i / n) + up * math.sin(a0 + (a1 - a0) * i / n)) * r
            for i in range(n + 1)]


def _bone(k, parent, pts, r0, r1=None, mat="silver_satin", name="bone", n=8):
    """One bone as a single smooth mesh through pts, radius tapering r0 -> r1."""
    pts = [Vector(p) for p in pts]
    r1 = r0 if r1 is None else r1
    m = len(pts)
    return _sweep(k, parent, pts, [r0 + (r1 - r0) * i / max(m - 1, 1) for i in range(m)], mat, None, None, n=n,
                  name=name)


def _snake_column(k, parent, pts, radii, wall, rib_from, rib_to, mat="silver"):
    """A snake's backbone along pts (tail first): one procoelous vertebra per station, beaded (each
    centrum swells, the joints pinch), a low backward-raked neural spine and paired zygapophyses on
    each; paired ribs from rib_from to rib_to that leave the column at the side, sweep back and curve
    round the flank toward the belly (`wall` side) and end free short of it (snakes have no
    sternum); the ribless tail carries short transverse processes and paired haemapophyses."""
    m = len(pts)
    fr = _frames(pts)
    cen = []
    for i in range(m):
        W = Vector(wall[i]).normalized()
        cen.append(Vector(pts[i]) - W * radii[i] * 0.55)    # the column runs along the back
    bead, br = [], []
    for i in range(m):
        bead.append(cen[i])
        br.append(radii[i] * 0.3)
        if i < m - 1:
            bead.append(cen[i].lerp(cen[i + 1], 0.5))
            br.append((radii[i] + radii[i + 1]) * 0.5 * 0.17)
    _sweep(k, parent, bead, br, mat, None, None, n=10, name="vertebrae")
    for i in range(1, m - 1):
        T = fr[i][0]
        W = Vector(wall[i]).normalized()
        W = (W - T * W.dot(T)).normalized()
        D = -W                                       # dorsal
        side = T.cross(W).normalized()
        p, rr = cen[i], radii[i]
        _bone(k, parent, [p + D * rr * 0.22, p + D * rr * 0.42 - T * rr * 0.14], rr * 0.075, rr * 0.03, mat,
              "neural_spine", n=6)
        for sg in (1, -1):                           # pre-zygapophysis, reaching forward over the joint
            _bone(k, parent, [p + side * sg * rr * 0.18 + D * rr * 0.1, p + side * sg * rr * 0.3 + D * rr * 0.12
                              + T * rr * 0.16], rr * 0.06, rr * 0.035, mat, "zygapophysis", n=5)
        if rib_from <= i < rib_to:
            R = rr * 0.95
            O = p + W * R * 0.92
            for sg in (1, -1):
                arc = []
                for j in range(9):
                    th = math.radians(20 + 130 * j / 8)
                    arc.append(O + (D * math.cos(th) + side * sg * math.sin(th)) * R - T * R * 0.35 * j / 8)
                _bone(k, parent, arc, rr * 0.085, rr * 0.035, mat, "rib", n=6)
        elif i < rib_from:
            for sg in (1, -1):
                _bone(k, parent, [p + side * sg * rr * 0.2, p + side * sg * rr * 0.5 - T * rr * 0.15], rr * 0.06,
                      rr * 0.025, mat, "caudal_process", n=5)
                _bone(k, parent, [p + W * rr * 0.2 + side * sg * rr * 0.06, p + W * rr * 0.45 + side * sg * rr * 0.1
                                  - T * rr * 0.12], rr * 0.05, rr * 0.02, mat, "haemapophysis", n=5)


def _snake_skull(k, parent, o, hd, sc, mat="silver"):
    """A viper's skull from the occipital condyle o, looking along hd. Roof: braincase (parietal),
    narrow frontals between the open orbits, nasals and a tiny premaxilla. The orbit is a hole framed
    by the frontal, prefrontal and postorbital. On each side: a short rotating maxilla carrying the
    erected hollow fang with two reserve fangs behind; the ectopterygoid linking it to the toothed
    palatine-pterygoid bar; the supratemporal on the back of the braincase and the long quadrate
    swinging back-down to the jaw joint; a separate mandible (compound bone + toothed dentary, a
    coronoid bump, a retroarticular stub) — the two rami are not joined at the chin."""
    up = Vector((0, 0, 1))
    up = (up - hd * up.dot(hd)).normalized()
    side = hd.cross(up).normalized()
    # a viper's snout is short: everything ahead of the braincase is drawn in by 0.65
    P = lambda f, sd, u: o + (hd * (f if f <= 0.26 else 0.26 + (f - 0.26) * 0.65) + side * sd + up * u) * sc
    # (f, radius, sx, sz, u): braincase, then frontals, nasals, premaxilla
    st = [(0.0, 0.045, 1.0, 0.9, 0.02), (0.04, 0.068, 1.15, 0.85, 0.025), (0.12, 0.078, 1.2, 0.8, 0.03),
          (0.2, 0.072, 1.1, 0.75, 0.032), (0.26, 0.048, 1.0, 0.7, 0.035), (0.31, 0.034, 1.25, 0.55, 0.04),
          (0.38, 0.032, 1.3, 0.55, 0.038), (0.45, 0.028, 1.2, 0.5, 0.03), (0.51, 0.018, 1.1, 0.5, 0.02),
          (0.54, 0.01, 1.0, 0.5, 0.012)]
    _sweep(k, parent, [P(f, 0, u) for f, _, _, _, u in st], [r * sc for _, r, _, _, _ in st], mat,
           [(a, b) for _, _, a, b, _ in st], None, n=16, name="braincase")
    _bone(k, parent, [P(0.03, 0, 0.078), P(0.12, 0, 0.092), P(0.22, 0, 0.078)], 0.01 * sc, 0.005 * sc, mat,
          "parietal_crest")
    for sg in (1, -1):
        _bone(k, parent, [P(0.25, sg * 0.055, 0.05), P(0.265, sg * 0.075, 0.02), P(0.275, sg * 0.072, -0.012)],
              0.008 * sc, 0.005 * sc, mat, "postorbital", n=6)
        _bone(k, parent, [P(0.39, sg * 0.035, 0.045), P(0.395, sg * 0.058, 0.01), P(0.395, sg * 0.058, -0.025)],
              0.011 * sc, 0.008 * sc, mat, "prefrontal", n=6)
        mx = [P(0.42, sg * 0.058, -0.03), P(0.38, sg * 0.06, -0.035)]
        _bone(k, parent, mx, 0.015 * sc, 0.012 * sc, mat, "maxilla", n=8)
        fang = _curve3([tuple(P(0.41, sg * 0.058, -0.04)), tuple(P(0.45, sg * 0.06, -0.09)),
                        tuple(P(0.43, sg * 0.058, -0.15))], 8)
        _bone(k, parent, fang, 0.013 * sc, 0.0015 * sc, mat, "fang")
        for j in range(2):                           # reserve fangs folded behind the working one
            q = P(0.39 - 0.02 * j, sg * 0.062, -0.04)
            _bone(k, parent, [q, q - up * 0.04 * sc - hd * 0.03 * sc], 0.006 * sc, 0.001 * sc, mat, "reserve_fang",
                  n=5)
        _bone(k, parent, [P(0.37, sg * 0.06, -0.038), P(0.28, sg * 0.05, -0.058)], 0.007 * sc, 0.006 * sc, mat,
              "ectopterygoid", n=5)
        pal = [P(0.43, sg * 0.024, -0.035), P(0.3, sg * 0.032, -0.055), P(0.1, sg * 0.055, -0.07),
               P(-0.08, sg * 0.09, -0.105)]
        _bone(k, parent, pal, 0.009 * sc, 0.007 * sc, mat, "pterygoid", n=6)
        for j in range(7):
            q = pal[0].lerp(pal[2], j / 7)
            _bone(k, parent, [q, q - up * 0.02 * sc - hd * 0.012 * sc], 0.004 * sc, 0.0008 * sc, mat, "palate_tooth",
                  n=4)
        st_a, st_b = P(0.04, sg * 0.06, 0.06), P(-0.06, sg * 0.082, 0.058)
        _bone(k, parent, [st_a, st_b], 0.01 * sc, 0.008 * sc, mat, "supratemporal", n=6)
        J = P(-0.11, sg * 0.1, -0.11)
        _bone(k, parent, [st_b, J], 0.011 * sc, 0.014 * sc, mat, "quadrate", n=6)
        ga = math.radians(24)                        # the gape of a striking viper
        jd = (hd * math.cos(ga) - up * math.sin(ga)).normalized()
        ju = jd.cross(side).normalized()
        if ju.dot(up) < 0:
            ju = -ju
        F = lambda f: J + (jd * f + side * sg * (0.02 * math.sin(math.pi * f / 0.52) - 0.07 * f / 0.52)) * sc
        jaw = [F(f) for f in (-0.04, 0.0, 0.13, 0.26, 0.39, 0.52)]
        _sweep(k, parent, jaw, [r * sc for r in (0.008, 0.016, 0.017, 0.014, 0.011, 0.006)], mat, None, None, n=8,
               name="mandible")
        c = F(0.24)
        _bone(k, parent, [c, c + ju * 0.03 * sc + jd * 0.02 * sc], 0.01 * sc, 0.004 * sc, mat, "coronoid", n=5)
        for j in range(8):
            q = F(0.28 + 0.22 * j / 7)
            _bone(k, parent, _curve3([tuple(q), tuple(q + ju * 0.02 * sc), tuple(q + ju * 0.03 * sc - jd * 0.014 * sc)], 4),
                  0.0045 * sc, 0.0008 * sc, mat, "dentary_tooth", n=4)


def _sweep(k, parent, pts, radii, mat, flats=None, bellyv=None, n=18, name="sweep"):
    """A smooth living body swept along pts: round sections of the given radii (optionally flattened
    (sx, sz) per station, sz along the local up), twist-free frames, both ends closed to a point.
    bellyv: per-station vector; vertices facing it get the "belly" attribute 1."""
    import bmesh
    pts = [Vector(p) for p in pts]
    m = len(pts)
    T = [(pts[min(i + 1, m - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(m)]
    up = Vector((0, 0, 1))
    side = T[0].cross(up)
    if side.length < 1e-4:
        side = Vector((1, 0, 0))
    side.normalize()
    v, bel = [], []
    for i in range(m):
        if i:
            side = (side - T[i] * side.dot(T[i])).normalized()        # parallel transport
        u = side.cross(T[i]).normalized()
        if u.z < 0:
            u, side_i = -u, -side
        else:
            side_i = side
        sx, sz = flats[i] if flats else (1.0, 1.0)
        for j in range(n):
            ang = 2 * math.pi * j / n
            d = side_i * math.cos(ang) * sx + u * math.sin(ang) * sz
            v.append(tuple(pts[i] + d * radii[i]))
            nb = (side_i * math.cos(ang) + u * math.sin(ang))
            bel.append(max(0.0, nb.dot(bellyv[i])) if bellyv else 0.0)
    v.append(tuple(pts[0] - T[0] * radii[0] * 0.8))
    v.append(tuple(pts[-1] + T[-1] * radii[-1] * 0.8))
    bel += [0.0, 0.0]
    t0, t1 = len(v) - 2, len(v) - 1
    f = []
    for i in range(m - 1):
        for j in range(n):
            jj = (j + 1) % n
            f.append((i * n + j, i * n + jj, (i + 1) * n + jj, (i + 1) * n + j))
    for j in range(n):
        jj = (j + 1) % n
        f.append((t0, jj, j))
        f.append((t1, (m - 1) * n + j, (m - 1) * n + jj))
    obj = k.mesh(name, v, f)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    at = obj.data.attributes.new("belly", "FLOAT", "POINT")
    at.data.foreach_set("value", bel)
    k._finish(obj, mat, bevel=False, parent=parent)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    for e in obj.data.edges:
        e.use_edge_sharp = False
    return obj


def _tower_serpent(k, root, H):
    """6: black stone bristling with rings of silver thorns, wound by the silver skeleton of a great sea serpent, anatomically a snake's: a
    column of vertebrae with neural spines, a pair of free-ended ribs on every trunk vertebra (none on
    the tail or the first three), and a viper's skull rearing out under the gallery in profile."""
    r0, r1 = 1.15, 0.82
    z1 = _dark_body(k, root, H, r0, r1, 12)
    ah = math.radians(-45)                           # the head faces the camera
    turns = 1.75
    N = 190
    body, pts, radii, flats, bellyv = [], [], [], [], []
    for i in range(N + 1):
        t = i / N
        z = 1.3 + (z1 - 2.55) * t
        a = ah - (1 - t) * 2 * math.pi * turns
        rr = 0.03 + 0.17 * min(1.0, (t / 0.75)) ** 0.8 - 0.035 * max(0.0, (t - 0.88) / 0.12)   # thin tail, neck
        r = _rz(z, 0, z1, r0, r1) + rr * 0.85
        p = Vector((r * math.cos(a), r * math.sin(a), z))
        body.append((p, rr, a))
        pts.append(p)
        radii.append(rr)
        flats.append((1.0, 0.92))
        bellyv.append(-Vector((math.cos(a), math.sin(a), 0.0)))
    p_end, rr_end, a = body[-1]
    out = Vector((math.cos(a), math.sin(a), 0))
    tan = Vector((-math.sin(a), math.cos(a), 0))
    # the neck lifts off the wall and arches; the head points along the wall, nose a little down
    neck = _curve3([tuple(p_end), tuple(p_end + out * 0.22 + tan * 0.22 + Vector((0, 0, 0.18))),
                    tuple(p_end + out * 0.5 + tan * 0.32 + Vector((0, 0, 0.42))),
                    tuple(p_end + out * 0.62 + tan * 0.52 + Vector((0, 0, 0.5)))], 10)[1:]
    for i, q in enumerate(neck):
        f = (i + 1) / len(neck)
        pts.append(q)
        radii.append(rr_end * (1 - 0.12 * f))
        flats.append((1.0, 0.92))
        bellyv.append((-out * (1 - f) + Vector((0, 0, -1)) * f).normalized())
    hd = (tan * 1.0 + out * 0.25 + Vector((0, 0, -0.12))).normalized()
    h0 = pts[-1]
    # the column: ribless tail (last 16 %), ribs on every trunk vertebra, none on the first three
    _snake_column(k, root, pts, radii, bellyv, rib_from=int(0.16 * N), rib_to=len(pts) - 3)
    _snake_skull(k, root, h0, hd, 1.0)
    def clear(aw, zw):                               # windows only where no coil passes
        for p, rr, a in body:
            da = abs((a - aw + math.pi) % (2 * math.pi) - math.pi)
            if da < 0.45 and abs(p.z - (zw + 0.25)) < rr + 0.45:
                return False
        return True
    wins = []
    for a, z in ((-80, 1.0), (-10, 1.6), (-55, 2.2), (-25, 3.0), (-70, 3.6), (-40, 4.1), (-85, 2.6), (-5, 3.6),
                 (-60, 1.5), (-20, 2.2)):
        if clear(math.radians(a), z):
            _round_opening(k, root, math.radians(a), z, 0.26, 0.5, _rz(z + 0.25, 0, z1, r0, r1), "soul_smoke", "silver",
                           arch=True)
            wins.append((math.radians(a), z))
    # silver thorns: staggered rings of spikes on bosses, kept clear of the coils and the windows
    for row, zs in enumerate((0.5, 1.15, 1.8, 2.45, 3.1, 3.75, 4.35)):
        if zs > z1 - 0.35:
            continue
        for j in range(16):
            a = 2 * math.pi * (j + 0.5 * (row % 2)) / 16
            nv = Vector((math.cos(a), math.sin(a), 0))
            base = nv * _rz(zs, 0, z1, r0, r1) + Vector((0, 0, zs))
            tip = base + nv * 0.3 - Vector((0, 0, 0.05))
            if any((q - base).length < rq + 0.3 or (q - tip).length < rq + 0.15
                   for q, rq in zip(pts, radii)):
                continue
            if any(abs((a - aw + math.pi) % (2 * math.pi) - math.pi) < 0.38 and abs(zs - (zw + 0.25)) < 0.55
                   for aw, zw in wins):
                continue
            k.tube("spike_boss", base - nv * 0.03, base + nv * 0.035, 0.065, "silver", radius_end=0.05, parent=root,
                   segs=12, bevel=False)
            k.tube("tower_spike", base + nv * 0.03, tip, 0.04, "silver", radius_end=0.0, parent=root, segs=10,
                   bevel=False)
    _dark_deck(k, root, 6, H, r1, 1.25)


def _tower_skeleton(k, root, H):
    """7: a whale's skeleton: on a dark plinth, ten great silver ribs bow out from the ground and close
    round a column of glowing souls; a ring of vertebrae carries the gallery; two jawbones arch over
    the door like a gate."""
    z1 = H - 0.16
    k.cylinder("plinth", 1.35, 1.1, (0, 0, 0), "stone_jet", segs=48, radius_top=1.25, parent=root, bevel=0.01)
    k.cylinder("plinth_cap", 1.3, 0.1, (0, 0, 1.1), "iron_black", segs=48, parent=root)
    k.torus("plinth_band", 1.36, 0.035, (0, 0, 0.15), "silver", parent=root, segs=48, tube_segs=6)
    hc = z1 - 0.55 - 1.2
    k.cylinder("soul_glass", 0.62, hc, (0, 0, 1.2), "glass_clear", segs=32, radius_top=0.55, parent=root)
    k.cylinder("soul_column", 0.3, hc, (0, 0, 1.2), "soul_core", segs=24, radius_top=0.26, parent=root)
    import random
    rnd = random.Random(7)
    for i in range(26):                              # wisps of souls drifting up inside the glass
        z = 1.35 + (hc - 0.3) * rnd.random()
        a = rnd.random() * 2 * math.pi
        rr = 0.3 + 0.18 * rnd.random()
        w = _ball(k, root, (rr * math.cos(a), rr * math.sin(a), z), 0.09 + 0.06 * rnd.random(), "soul_smoke", subdiv=2)
        w.scale = (1.0, 1.0, 2.2 + rnd.random())
    for z in (2.3, 3.6):                             # dark stone collars bind the column
        k.cylinder("collar", 0.68, 0.22, (0, 0, z), "stone_jet", segs=32, parent=root, bevel=0.01)
        k.torus("collar_trim", 0.69, 0.025, (0, 0, z + 0.22), "silver", parent=root, segs=32, tube_segs=5)
    zt = z1 - 0.55
    k.cylinder("core_top", 0.75, 0.55, (0, 0, zt), "stone_jet", segs=32, radius_top=0.85, parent=root)
    for j in range(10):                              # the ribs
        a = 2 * math.pi * j / 10 + math.pi / 10
        if abs(((a + math.pi / 4) + math.pi) % (2 * math.pi) - math.pi) < 0.25:
            continue                                 # the gap over the door
        n = Vector((math.cos(a), math.sin(a), 0))
        pts = _curve3([(0, 1.55, 0.0), (0, 1.75, 1.2), (0, 1.6, 2.6), (0, 1.25, 3.9), (0, 0.98, zt + 0.2)], 12)
        P = [n * p.y + Vector((0, 0, p.z)) for p in pts]
        _chain(k, root, P, 0.11, 0.065, "silver_satin", "great_rib")
        for i in (3, 6, 9):
            _ball(k, root, P[i], 0.075, "silver_satin", subdiv=1)
    for j in range(12):                              # vertebrae under the gallery, spines pointing out-down
        a = 2 * math.pi * j / 12
        n = Vector((math.cos(a), math.sin(a), 0))
        p = n * 1.0 + Vector((0, 0, H - 0.42))
        _ball(k, root, p, 0.15, "silver_satin", subdiv=1)
        k.tube("vert_spine", p + n * 0.12, p + n * 0.4 + Vector((0, 0, -0.25)), 0.05, "silver", radius_end=0.004,
               parent=root, segs=6, bevel=False)
    ad = math.radians(-45)                           # jawbone gate over the door
    for sg in (1, -1):
        a = ad + sg * 0.38
        pts = _curve3([(1.6 * math.cos(a), 1.6 * math.sin(a), 0.0), (1.72 * math.cos(a), 1.72 * math.sin(a), 1.2),
                       (1.62 * math.cos(ad + sg * 0.18), 1.62 * math.sin(ad + sg * 0.18), 2.4),
                       (1.5 * math.cos(ad), 1.5 * math.sin(ad), 2.75)], 12)
        _chain(k, root, pts, 0.13, 0.05, "silver_satin", "jawbone")
    _round_opening(k, root, ad, 0.0, 0.6, 1.0, 1.3, "slate", "silver", arch=True)
    _dark_deck(k, root, 7, H, 0.85, 1.3)


# -- the turning gun --------------------------------------------------------------------------------
def build_harpoon(k, parent, level, y0, length=1.75):
    """The harpoon along +Y from y0: shaft, a sliding ring for the line, flukes at 2-3, a grenade
    head at 3, a trident from 4 (bronze, then lacquered black at 5). Returns the ring position (local)."""
    s = STYLE[level]
    y1 = y0 + length
    shaft_end = y1 - (0.5 if level >= 4 else 0.18)
    k.tube("shaft", (0, y0, 0), (0, shaft_end, 0), 0.032, s["gun"] if level < 5 else "black_gloss", parent=parent,
           segs=10)
    if level == 3:                                   # grenade head
        k.tube("grenade", (0, y1 - 0.42, 0), (0, y1 - 0.16, 0), 0.07, s["head"], radius_end=0.055, parent=parent,
               segs=14)
    if level < 4:
        k.tube("point", (0, y1 - 0.18, 0), (0, y1, 0), 0.06, s["head"], radius_end=0.004, parent=parent, segs=4,
               bevel=False)
    else:                                            # a sea-god's trident: a crescent yoke, three barbed spears
        h = s["head"]
        k.tube("ferrule", (0, y1 - 0.52, 0), (0, y1 - 0.4, 0), 0.042, h, radius_end=0.03, parent=parent, segs=12)
        k.torus("ferrule_ring", 0.04, 0.01, (0, y1 - 0.5, 0), "soul_smoke" if level == 6 else h,
                rot=(math.pi / 2, 0, 0), parent=parent, segs=12, tube_segs=4)
        arc = [Vector((0, y1 - 0.4 + 0.13 * t * t, 0.16 * t)) for t in [i / 4 - 1 for i in range(9)]]
        for i, (a, b) in enumerate(zip(arc, arc[1:])):
            rr = 0.024 - 0.008 * abs(i - 3.5) / 3.5
            k.tube("crescent", a, b, rr, "silver" if level == 7 else h, parent=parent, segs=8, bevel=False)
        k.tube("prong", (0, y1 - 0.42, 0), (0, y1 - 0.12, 0), 0.02, h, parent=parent, segs=8)
        _spear_point(k, parent, (0, y1 - 0.13, 0), (0, 1, 0), (0, 0, 1), 0.14, 0.045, 0.014, h)
        for sg in (1, -1):
            top = Vector((0, y1 - 0.15, sg * 0.145))
            k.tube("prong", arc[0 if sg < 0 else -1], top, 0.017, h, parent=parent, segs=8)
            _spear_point(k, parent, top - Vector((0, 0.01, 0)), (0, 1, -sg * 0.06), (0, 0, 1), 0.11, 0.036, 0.012, h)
    if 2 <= level <= 3:                              # hinged flukes, folded along the shaft
        for b in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
            d = Vector((math.cos(b), 0, math.sin(b)))
            k.tube("fluke", Vector((0, y1 - 0.2, 0)) + d * 0.05, Vector((0, y1 - 0.5, 0)) + d * 0.1, 0.012,
                   s["head"], parent=parent, segs=5, bevel=False)
    ring = Vector((0, y0 + 0.55 * length, 0))
    k.torus("slide_ring", 0.05, 0.014, ring, s["fit"], rot=(math.pi / 2, 0, 0), parent=parent, segs=14,
            tube_segs=6)
    return ring


def _rope(k, parent, pts, r, mat, name="line"):
    out = []
    pts = [Vector(p) for p in pts]
    for a, b in zip(pts, pts[1:]):
        out.append(k.tube(name, a, b, r, mat, parent=parent, segs=6, bevel=False))
    return out


def _sag(a, b, drop, n=6):
    a, b = Vector(a), Vector(b)
    return [a + (b - a) * (i / n) - Vector((0, 0, drop * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]


def _turret(k, t, level, s, H):
    zt = H                                           # turntable on the deck
    gs = GSL.get(level, GS)
    gz = GUN_ZL.get(level, GUN_Z)
    f = gs / GS                                      # fork, line and pedestal grow with the gun
    tr = {1: 0.42, 2: 0.6, 3: 0.62, 4: 0.66, 5: 0.7, 6: 0.72, 7: 0.85}[level]
    if level == 1:                                   # a swivel post through the boards, an iron fork
        k.cylinder("post", 0.13, GUN_Z - 0.12, (0, 0, zt), "log", segs=14, parent=t)
        k.cylinder("collar", 0.16, 0.06, (0, 0, zt + 0.02), s["fit"], segs=14, parent=t)
        fork_mat = s["fit"]
    else:
        k.cylinder("turntable", tr, 0.1, (0, 0, zt), {2: "iron_forged", 3: "steel_worn", 4: "gunmetal",
                                                       5: "iron_black"}[min(level, 5)], segs=36, parent=t)
        if level == 3:
            for j in range(12):
                b = 2 * math.pi * j / 12
                _ball(k, t, ((tr - 0.06) * math.cos(b), (tr - 0.06) * math.sin(b), zt + 0.1), 0.02, "iron_clean",
                      subdiv=1)
        if level >= 4:
            k.torus("turn_trim", tr, 0.025, (0, 0, zt + 0.1), s["fit"], parent=t, segs=40, tube_segs=6)
        if level == 6:                               # a ring of silver scales
            for j in range(28):
                b = 2 * math.pi * j / 28
                sc = _ball(k, t, ((tr - 0.07) * math.cos(b), (tr - 0.07) * math.sin(b), zt + 0.1), 0.045, "silver",
                           subdiv=1)
                sc.scale = (1.0, 1.0, 0.3)
                sc.rotation_euler = (0, 0, b)
        if level == 7:                               # the turntable is a great vertebra: knuckles round the rim
            k.cylinder("vert_disc", tr - 0.08, 0.08, (0, 0, zt + 0.1), "silver_satin", segs=36, radius_top=tr - 0.16,
                       parent=t)
            for j in range(10):
                b = 2 * math.pi * j / 10 + 0.3
                _ball(k, t, ((tr - 0.02) * math.cos(b), (tr - 0.02) * math.sin(b), zt + 0.08), 0.06, "silver_satin",
                      subdiv=1)
        ped = {2: "iron_black", 3: "steel_worn", 4: "gunmetal", 5: "iron_black"}[min(level, 5)]
        k.cylinder("pedestal", 0.17, gz - 0.45 * f, (0, 0, zt + 0.1), ped, segs=18, radius_top=0.13, parent=t)
        k.cylinder("ped_foot", 0.3, 0.08, (0, 0, zt + 0.1), ped, segs=18, radius_top=0.2, parent=t)
        fork_mat = ped
    zg = zt + gz
    for sx in (-1, 1):                               # the fork's cheeks carry the trunnions
        k.box("fork_cheek", (0.06 * f, 0.26 * f, 0.42 * f), (sx * 0.34 * f, 0, zg - 0.15 * f), fork_mat, parent=t,
              bevel=0.01)
    k.box("fork_saddle", (0.74 * f, 0.26 * f, 0.07 * f), (0, 0, zg - 0.36 * f), fork_mat, parent=t, bevel=0.01)
    gun = k.empty("gun", (0, 0, zg), parent=t)
    gun["node"] = "elevating"
    gun.rotation_euler = (EL, 0, 0)
    gun.scale = (gs, gs, gs)
    recoil = k.empty("recoil", (0, 0, 0), parent=gun)
    _RIG["recoil"] = recoil
    _barrel(k, recoil, level, s)
    seat = k.empty("harpoon_seat", (0, 0, 0), parent=recoil)
    ring = build_harpoon(k, seat, level, 0.15)
    _RIG["harpoon"] = seat
    m = k.empty("muzzle", (0, 0.95, 0), parent=gun)
    m["marker"] = "muzzle"
    # the line: from the sliding ring, a short loop under the muzzle, then back along the turntable
    ring_w = Vector((0, gs * ring.y * math.cos(EL), zg + gs * ring.y * math.sin(EL) - 0.045 * f))
    under = Vector((0.12 * f, 0.75 * f, zg - 0.38 * f))
    fore = _rope(k, t, _sag(ring_w, under, 0.06, 4) + [Vector((0.22 * f, 0.15 * f, zg - 0.42 * f))], 0.013, s["line"],
                 "forerunner")
    _RIG["forerunner"] = fore
    side = Vector((0.22 * f, 0.15 * f, zg - 0.42 * f))
    if level == 1:                                   # a basket of coiled line on the boards, behind right
        bc = Vector((0.3, -0.25, zt))
        k.cylinder("basket", 0.17, 0.22, bc, "wicker", segs=18, parent=t)
        for j in range(3):
            k.torus("coil", 0.05 + 0.04 * j, 0.012, bc + Vector((0, 0, 0.23)), s["line"], parent=t, segs=16,
                    tube_segs=5)
        _rope(k, t, _sag(side, bc + Vector((0, 0, 0.24)), 0.05, 4), 0.013, s["line"])
        _linstock(k, t, zt)
        _tiller(k, gun, s)
        return
    drum_c = Vector((0.0, -0.5, zt + 0.42))
    _winch(k, t, level, s, drum_c, zt)
    if level >= 3:                                   # accumulator: sheave hung on springs from a mast
        sheave = _mast(k, t, level, s, zt)
        if level >= 5:                               # under the gun, up its left flank, behind the wing, to the sheave
            pts = [side, Vector((0.0, 0.22 * f, zg - 0.47 * f)), Vector((-0.25 * f, 0.18 * f, zg - 0.47 * f)),
                   Vector((-0.31 * f, -0.24 * f, zg - 0.45 * f)), Vector((-0.31 * f, -0.24 * f, zg + 0.1)),
                   sheave + Vector((0.0, -0.06, 0.1))]
        else:
            pts = [side, Vector((0.3, -0.05, zg - 0.2)), sheave + Vector((0.0, 0.12, 0.08))]
        _rope(k, t, pts, 0.013, s["line"])
        if level >= 5:                               # down the left flank, clear of the stock, onto the drum
            _rope(k, t, [sheave + Vector((0.0, -0.12, 0.0)), Vector((-0.33 * f, -0.3 * f, zg - 0.4 * f)),
                         drum_c + Vector((-0.1, 0.0, 0.16))], 0.013, s["line"])
        else:
            _rope(k, t, [sheave + Vector((0.0, -0.12, 0.0)), drum_c + Vector((0.0, 0.0, 0.16))], 0.013, s["line"])
    else:
        _rope(k, t, _sag(side, drum_c + Vector((0.12, 0.08, 0.16)), 0.04, 4), 0.013, s["line"])
    if level <= 3:
        _tiller(k, gun, s)
        _hammer(k, recoil, s, level)
    elif level == 4:
        _breech(k, recoil, s, level)
    else:
        _breech5(k, recoil, s, level)
    if level >= 5:
        _souls(k, t, level, zt, zg, gs)
    if level >= 6:
        _magazine(k, t, level, s, zt, zg, gs)
    if level == 7:
        _condenser(k, t, zt, zg, gs)


def _blade(k, parent, inner, outer, ang, thick, mat, name="blade"):
    """A flat curved blade round the bore axis (+Y): inner and outer edges as (y, r) lists of the same
    length, standing out at angle ang round the axis, thick across."""
    ca, sa = math.cos(ang), math.sin(ang)
    side = Vector((-sa, 0, ca)) * (thick / 2)
    def P(y, r):
        return Vector((r * ca, y, r * sa))
    n = len(inner)
    v = []
    for sgn in (1, -1):
        for (y, r) in inner:
            v.append(tuple(P(y, r) + side * sgn))
        for (y, r) in outer:
            v.append(tuple(P(y, r) + side * sgn))
    f = []
    B = 2 * n
    for i in range(n - 1):
        f.append((i, i + 1, n + i + 1, n + i))                       # front face
        f.append((B + n + i, B + n + i + 1, B + i + 1, B + i))       # back face
        f.append((n + i, n + i + 1, B + n + i + 1, B + n + i))       # outer edge
        f.append((B + i, B + i + 1, i + 1, i))                       # inner edge
    f.append((0, n, B + n, B))
    f.append((n - 1, B + n - 1, B + 2 * n - 1, 2 * n - 1))
    return k._finish(k.mesh(name, v, f), mat, bevel=False, parent=parent)


def _catmull(pts, n):
    """n+1 points on a Catmull-Rom curve through pts (2D tuples)."""
    P = [Vector(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    seg = len(pts) - 1
    out = []
    for i in range(n + 1):
        u = i / n * seg
        j = min(int(u), seg - 1)
        t = u - j
        p0, p1, p2, p3 = P[j], P[j + 1], P[j + 2], P[j + 3]
        out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                          + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t))
    return out


def _lerp_table(tab, u):
    for (u0, v0), (u1, v1) in zip(tab, tab[1:]):
        if u <= u1:
            return v0 + (v1 - v0) * (u - u0) / (u1 - u0)
    return tab[-1][1]


# 5: the gun is a whale. Its spine runs from the muzzle (y 0.95) back and bends up into the tail stock;
# the bore is straight inside the front half, the curved rear is the stock that carries the flukes.
WHALE_SPINE = [(0.95, 0.0), (0.55, -0.015), (0.15, -0.035), (-0.2, -0.01), (-0.48, 0.08), (-0.68, 0.22),
               (-0.8, 0.4)]
WHALE_R = [(0.0, 0.105), (0.06, 0.125), (0.12, 0.12), (0.45, 0.2), (0.62, 0.18), (0.8, 0.12), (0.93, 0.085),
           (1.0, 0.07)]
NSEC = 10                                            # ten-sided section: crisp facets, a ridge on top, a keel


def _hull_frame(spine, rtab, n=30):
    """Stations along a spine in the gun's (y, z) plane: (centre, tangent, up, radius)."""
    pts = _catmull(spine, n)
    L = [0.0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + (b - a).length)
    out = []
    for i, p in enumerate(pts):
        q0, q1 = pts[max(i - 1, 0)], pts[min(i + 1, n)]
        t = (q1 - q0).normalized()
        up = Vector((0, -t.y, t.x))                  # the tangent turned 90 deg in the y-z plane
        if up.z < 0:
            up = -up
        out.append((Vector((0, p.x, p.y)), Vector((0, t.x, t.y)), up, _lerp_table(rtab, L[i] / L[-1])))
    return out


def _hull_ring(c, up, r, nsec, sx, ridge, keel):
    ring = []
    for j in range(nsec):
        a = math.pi / 2 + 2 * math.pi * j / nsec
        ca, sa = math.cos(a), math.sin(a)
        sz = ridge if sa > 0.95 else (keel if sa < -0.95 else 1.0)   # dorsal ridge and keel stand out
        ring.append(c + Vector((r * sx * ca, 0, 0)) + up * (r * sz * sa))
    return ring


def _closed(k, name, v, f, mat, parent, bevel=0.006):
    import bmesh
    obj = k.mesh(name, v, f)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    return k._finish(obj, mat, bevel=bevel, parent=parent)


def _swept_hull(k, g, spine, rtab, mat, nsec=10, sx=0.9, ridge=1.16, keel=1.08, bore=0.055, n=30, name="barrel"):
    """A faceted body swept along a curved spine; the first spine point is the muzzle, bored out."""
    st = _hull_frame(spine, rtab, n)
    rings = [_hull_ring(c, up, r, nsec, sx, ridge, keel) for c, T, up, r in st]
    if bore:
        c0, T0, up0, _ = st[0]
        rings = [_hull_ring(c0 - T0 * 0.35, up0, bore, nsec, 1, 1, 1), _hull_ring(c0, up0, bore, nsec, 1, 1, 1)] + rings
    v = [tuple(p) for ring in rings for p in ring]
    f = []
    for i in range(len(rings) - 1):
        for j in range(nsec):
            jj = (j + 1) % nsec
            f.append((i * nsec + j, i * nsec + jj, (i + 1) * nsec + jj, (i + 1) * nsec + j))
    f.append(tuple(range(nsec)))
    last = (len(rings) - 1) * nsec
    f.append(tuple(last + j for j in range(nsec)))
    _closed(k, name, v, f, mat, g)
    return st


def _whale_hull(k, g, mat):
    return _swept_hull(k, g, WHALE_SPINE, WHALE_R, mat, nsec=NSEC)


def _taper_box(k, parent, c0, w0, h0, c1, w1, h1, mat, name):
    """A box tapering from a w0 x h0 end at c0 to a w1 x h1 end at c1 (ends square to x and z)."""
    v = []
    for c, w, h in ((Vector(c0), w0, h0), (Vector(c1), w1, h1)):
        v += [tuple(c + Vector((x * w / 2, 0, z * h / 2))) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return _closed(k, name, v, f, mat, parent, bevel=0.005)


def _poly(k, parent, pts, thick, mat, name):
    """A flat convex plate through the 3D points pts (one plane), thick along its normal."""
    pts = [Vector(p) for p in pts]
    nrm = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized() * (thick / 2)
    n = len(pts)
    v = [tuple(p + nrm) for p in pts] + [tuple(p - nrm) for p in pts]
    f = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    for i in range(n):
        j = (i + 1) % n
        f.append((i, j, j + n, i + n))
    return _closed(k, name, v, f, mat, parent, bevel=False)


def _spear_point(k, parent, base, d, side, L, w, thick, mat, name="spear_point"):
    """A flat barbed spearhead from base along d: a leaf blade and two barbs hooked back."""
    base, d, side = Vector(base), Vector(d).normalized(), Vector(side).normalized()
    P = lambda a, b: base + d * a + side * b
    _poly(k, parent, [P(0, 0.016), P(0.3 * L, w), P(L, 0), P(0.3 * L, -w), P(0, -0.016)], thick, mat, name)
    for sg in (1, -1):
        _poly(k, parent, [P(0.3 * L, sg * w), P(0.08 * L, sg * 0.014), P(-0.22 * L, sg * w * 1.05)][::sg], thick * 0.8,
              mat, name + "_barb")


def _fin(k, parent, inner, outer, thick, mat, name):
    """A flat fin between two 3D edge polylines of the same length, thickened along their plane's normal."""
    inner = [Vector(p) for p in inner]
    outer = [Vector(p) for p in outer]
    n = len(inner)
    v = []
    for sgn in (1, -1):
        for e in (inner, outer):
            for i, p in enumerate(e):
                a = inner[min(i + 1, n - 1)] - inner[max(i - 1, 0)]
                b = outer[i] - inner[i]
                nrm = a.cross(b)
                nrm = nrm.normalized() if nrm.length > 1e-6 else Vector((1, 0, 0))
                taper = 1.0 - 0.6 * i / (n - 1)
                v.append(tuple(p + nrm * (thick / 2 * taper * sgn)))
    f = []
    B = 2 * n
    for i in range(n - 1):
        f.append((i, i + 1, n + i + 1, n + i))
        f.append((B + n + i, B + n + i + 1, B + i + 1, B + i))
        f.append((n + i, n + i + 1, B + n + i + 1, B + n + i))
        f.append((B + i, B + i + 1, i + 1, i))
    f.append((0, n, B + n, B))
    f.append((n - 1, B + n - 1, B + 2 * n - 1, 2 * n - 1))
    obj = k.mesh(name, v, f)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    return k._finish(obj, mat, bevel=False, parent=parent)


def _bez(p0, p1, p2, t):
    return p0 * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + p2 * t * t


def _fluke(k, g, p0, p1, p2, splay, root_w, mat, edge_mat):
    """A crescent tail fluke along a curved spine p0 -> p2 (gun y, z), leaning out sideways by splay
    (x per metre from the root); its swept outer edge is capped with a bright rib."""
    p0, p1, p2 = Vector(p0), Vector(p1), Vector(p2)
    N = 12
    inner, outer, rib = [], [], []
    for i in range(N + 1):
        t = i / N
        c = _bez(p0, p1, p2, t)
        d = (_bez(p0, p1, p2, min(t + 0.01, 1)) - _bez(p0, p1, p2, max(t - 0.01, 0))).normalized()
        nrm = Vector((-d.y, d.x))
        w = root_w * (1 - t) ** 0.7 * (1 + 0.6 * math.sin(math.pi * t))
        a = c - nrm * w * 0.35
        b = c + nrm * w * 0.65
        def X(q):
            return Vector((splay * (q - p0).length, q.x, q.y))
        inner.append(X(a))
        outer.append(X(b))
    _fin(k, g, inner, outer, 0.04, mat, "fluke")
    outer_pts = [outer[i] for i in range(0, N + 1, 2)]
    for a, b in zip(outer_pts, outer_pts[1:]):
        k.tube("fluke_rib", a, b, 0.012, edge_mat, parent=g, segs=6, bevel=False)


def _gun_whale(k, g, s):
    """5: the gun as a whale. A curved faceted hull with a ridge and keel; its stock bends up into a
    crescent tail of two flukes; three portholes on each flank show the souls fed in from the
    vessels; two barbs swept back from the muzzle, above and below, like a harpoon's."""
    st = _whale_hull(k, g, s["gun"])
    ct, Tt, upt, rt = st[-1]                          # the tail stock end
    root = (ct.y, ct.z + 0.02)
    _fluke(k, g, root, (ct.y - 0.12, ct.z + 0.42), (ct.y - 0.44, ct.z + 0.02), -0.45, 0.13, s["gun"], "silver")
    _fluke(k, g, root, (ct.y + 0.18, ct.z + 0.44), (ct.y + 0.44, ct.z + 0.14), 0.45, 0.13, s["gun"], "silver")
    # portholes: on the flat side facets (the facet at angle 0 / pi), one under the next toward the belly
    def at(y):
        best = min(st, key=lambda e: abs(e[0].y - y))
        return best
    for sx in (-1, 1):
        for y, dz in ((0.46, -0.03), (0.31, -0.045), (0.16, -0.035)):
            c, T, up, r = at(y)
            xf = r * 0.9 * math.cos(math.pi / NSEC)          # distance of the flat facet from the axis
            p = c + up * dz
            k.cylinder("port_glass", 0.04, 0.012, (sx * (xf - 0.004), p.y, p.z), "soul_smoke", segs=16,
                       rot=(0, sx * math.pi / 2, 0), parent=g, bevel=False)
            k.torus("port_rim", 0.046, 0.011, (sx * (xf + 0.006), p.y, p.z), "silver", rot=(0, math.pi / 2, 0),
                    parent=g, segs=16, tube_segs=5)
    # the barbs: leading edge from the muzzle lip back and out to a point, trailing edge back to the hull
    for side in (1, -1):
        inner, outer = [], []
        for i in range(9):
            t = i / 8
            y_in = 0.97 - 0.36 * t
            c, T, up, r = at(y_in)
            inner.append(Vector((0, y_in, c.z + side * (r * 1.0 - 0.01))))
            y_out = 0.99 - 0.52 * t
            rr = 0.11 + 0.33 * t ** 1.25 - 0.05 * math.sin(math.pi * t)
            outer.append(Vector((0, y_out, side * rr)))
        _fin(k, g, inner, outer, 0.035, "silver", "barb")
    for sx in (-1, 1):
        k.tube("trunnion", (0, 0, 0), (sx * 0.24, 0, 0), 0.05, s["gun"], parent=g, segs=8)
        k.cylinder("trunnion_cap", 0.065, 0.02, (sx * 0.22, 0, 0), "silver", rot=(0, math.pi / 2, 0), parent=g,
                   segs=10, bevel=False)
    ridge = [c + up * (r * 1.16 + 0.006) for c, T, up, r in st[8:]]   # a silver strip along the dorsal ridge
    for a, b in zip(ridge, ridge[1:]):
        k.tube("ridge", a, b, 0.012, "silver", parent=g, segs=6, bevel=False)
    for y in (0.88, 0.62):                            # silver bands round the muzzle swell
        c, T, up, r = at(y)
        k.torus("band", r * 0.98, 0.016, c, "silver", rot=(math.pi / 2, 0, 0), parent=g, segs=10, tube_segs=4)


def _at(st, y):
    return min(st, key=lambda e: abs(e[0].y - y))


def _trunnions(k, g, s):
    for sx in (-1, 1):
        k.tube("trunnion", (0, 0, 0), (sx * 0.24, 0, 0), 0.05, s["gun"], parent=g, segs=8)
        k.cylinder("trunnion_cap", 0.065, 0.02, (sx * 0.22, 0, 0), "silver", rot=(0, math.pi / 2, 0), parent=g,
                   segs=10, bevel=False)


def _chain(k, g, pts, r0, r1, mat, name, segs=8):
    pts = [Vector(p) for p in pts]
    n = len(pts) - 1
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        k.tube(name, a, b, r0 + (r1 - r0) * i / n, mat, parent=g, segs=segs, bevel=False,
               radius_end=r0 + (r1 - r0) * (i + 1) / n)


def _curve3(pts, n):
    """Catmull-Rom through 3D points."""
    xs = _catmull([(p[0], p[1]) for p in pts], n)
    zs = _catmull([(p[1], p[2]) for p in pts], n)
    return [Vector((a.x, a.y, b.y)) for a, b in zip(xs, zs)]


# -- direction A: Leviathan, a sea serpent. The harpoon leaves its open jaws; a sail of silver spines
# runs down its hexagonal back; the tail curls up over the breech and ends in a barbed spearhead.
LEV_SPINE = [(0.8, 0.0), (0.45, -0.01), (0.05, -0.02), (-0.35, 0.02), (-0.68, 0.12), (-0.9, 0.3), (-0.96, 0.52),
             (-0.86, 0.68), (-0.7, 0.72)]
LEV_R = [(0.0, 0.15), (0.12, 0.175), (0.35, 0.185), (0.55, 0.14), (0.72, 0.08), (0.88, 0.04), (1.0, 0.014)]


def _gun_leviathan(k, g, s):
    st = _swept_hull(k, g, LEV_SPINE, LEV_R, s["gun"], nsec=6, sx=0.88, ridge=1.25, keel=1.1, bore=0.06, n=36)
    # the jaws, gaping round the harpoon, with silver teeth and two long fangs
    for sg in (1, -1):
        c0, c1 = (0, 0.72, sg * 0.075), (0, 1.07, sg * 0.165)
        _taper_box(k, g, c0, 0.25, 0.1, c1, 0.05, 0.035, s["gun"], "jaw")
        for i in range(5):
            t = 0.12 + 0.17 * i
            c = Vector(c0).lerp(Vector(c1), t)
            w = 0.25 + (0.05 - 0.25) * t
            h = 0.1 + (0.035 - 0.1) * t
            for sx in (-1, 1):
                p = c + Vector((sx * (w / 2 - 0.012), 0, -sg * h / 2))
                k.tube("tooth", p, p + Vector((0, 0.012, -sg * 0.05)), 0.011, "silver", radius_end=0.0, parent=g,
                       segs=5, bevel=False)
        p = Vector(c1) + Vector((0, -0.01, -sg * 0.015))
        for sx in (-1, 1):
            q = p + Vector((sx * 0.02, 0, 0))
            k.tube("fang", q, q + Vector((0, 0.02, -sg * 0.09)), 0.014, "silver", radius_end=0.0, parent=g, segs=6,
                   bevel=False)
    # eyes: pale slits under a swept silver horn on each side
    for sx in (-1, 1):
        k.box("eye", (0.012, 0.075, 0.022), (sx * 0.118, 0.66, 0.05), "soul_smoke", rot=(0.0, 0.0, -sx * 0.18),
              parent=g, bevel=False)
        _chain(k, g, _curve3([(sx * 0.09, 0.72, 0.1), (sx * 0.15, 0.45, 0.2), (sx * 0.19, 0.18, 0.31)], 8), 0.03,
               0.004, "silver", "horn")
    # gill slits on the flat flank facets, glowing with the souls fed in from the vessels
    for sx in (-1, 1):
        for y in (0.5, 0.42, 0.34):
            c, T, up, r = _at(st, y)
            xf = r * 0.88 * math.cos(math.pi / 6)
            k.box("gill", (0.012, 0.016, 0.11), (sx * (xf - 0.002), y, c.z - 0.01), "soul_smoke", rot=(-0.4, 0, 0),
                  parent=g, bevel=False)
            k.box("gill_lip", (0.014, 0.012, 0.12), (sx * (xf + 0.004), y + 0.018, c.z - 0.01), "silver",
                  rot=(-0.4, 0, 0), parent=g, bevel=False)
    # dorsal sail: silver rays raked back, a dark web between them
    base, tips = [], []
    for j in range(10):
        y = 0.46 - 0.115 * j
        c, T, up, r = _at(st, y)
        b0 = c + up * (r * 1.25 - 0.01)
        hgt = 0.1 + 0.08 * math.sin(math.pi * (j + 0.5) / 10)
        tip = b0 + up * hgt + T * 0.07
        k.tube("sail_ray", b0, tip, 0.012, "silver", radius_end=0.003, parent=g, segs=5, bevel=False)
        base.append(b0)
        tips.append(b0 + up * hgt * (0.55 if j % 2 else 0.75) + T * 0.04)
    _fin(k, g, base, tips, 0.012, s["gun"], "sail")
    # armour bands and the barbed spearhead on the tail
    for y in (0.22, -0.2):
        c, T, up, r = _at(st, y)
        k.torus("band", r * 0.95, 0.016, c, "silver", rot=(math.pi / 2, 0, 0), parent=g, segs=6, tube_segs=4)
    ce, Te, upe, re_ = st[-1]
    _spear_point(k, g, ce - Te * 0.02, Te, upe, 0.2, 0.07, 0.03, "silver", "tail_spear")
    _wings(k, g, s)
    _trunnions(k, g, s)


# -- direction B: the bone whale. A black bore with the souls glowing round it inside a cage of silver
# ribs on a spine of vertebrae; jawbones reach forward along the harpoon; the tail ends in fanned bone flukes.
def _tusk(sx):
    """The jawbone running forward past the muzzle into a long tusk that sweeps up like an elephant's."""
    return _curve3([(sx * 0.11, 0.42, -0.07), (sx * 0.15, 0.75, -0.05), (sx * 0.135, 1.05, -0.02),
                    (sx * 0.115, 1.35, 0.05), (sx * 0.105, 1.58, 0.2), (sx * 0.095, 1.68, 0.38)], 20)


def _gun_bones(k, g, s):
    k.lathe("barrel", [(-0.6, 0.0), (-0.6, 0.08), (0.9, 0.075), (0.95, 0.085), (0.95, 0.045), (0.6, 0.045)],
            s["gun"], segs=12, parent=g)
    k.lathe("soul_core", [(-0.46, 0.0), (-0.42, 0.08), (-0.3, 0.125), (0.4, 0.125), (0.5, 0.085), (0.55, 0.0)],
            "soul_core", segs=18, parent=g)
    spine = _curve3([(0, 0.66, 0.15), (0, 0.3, 0.185), (0, -0.05, 0.19), (0, -0.4, 0.17), (0, -0.66, 0.24),
                     (0, -0.84, 0.4), (0, -0.92, 0.56)], 22)
    N = len(spine)
    for i, p in enumerate(spine):                    # vertebrae with a spinous process raked back
        f = 1 - 0.55 * i / (N - 1)
        d = (spine[min(i + 1, N - 1)] - spine[max(i - 1, 0)]).normalized()
        up = Vector((0, -d.z, d.y))
        if up.z < 0:
            up = -up
        _ball(k, g, p, 0.038 * f, "silver", subdiv=1)
        k.tube("process", p, p + up * 0.085 * f + d * 0.04 * f, 0.016 * f, "silver", radius_end=0.003, parent=g,
               segs=5, bevel=False)
        if i < N - 1:
            k.tube("disc", p, spine[i + 1], 0.024 * f, "silver_satin", parent=g, segs=8, bevel=False)
    for j, y in enumerate((0.5, 0.35, 0.2, 0.05, -0.1, -0.25, -0.38)):
        f = 0.8 + 0.2 * math.sin(math.pi * (j + 0.5) / 7)
        for sx in (-1, 1):
            pts = _curve3([(sx * 0.03, y, 0.17), (sx * 0.15 * f, y - 0.02, 0.14 * f), (sx * 0.2 * f, y - 0.04, 0.0),
                           (sx * 0.16 * f, y - 0.05, -0.13 * f), (sx * 0.035, y - 0.04, -0.2 * f)], 8)
            _chain(k, g, pts, 0.02, 0.013, "silver", "rib")
    k.tube("sternum", (0, 0.48, -0.19), (0, -0.44, -0.18), 0.022, "silver", parent=g, segs=8)
    for sx in (-1, 1):                               # jawbones, open round the harpoon, hooked at the tips
        _chain(k, g, _tusk(sx), 0.036, 0.004, "silver", "jawbone")
        _ball(k, g, (sx * 0.085, 0.58, 0.11), 0.026, "soul_smoke", subdiv=2)    # glowing eye sockets
        k.torus("socket", 0.032, 0.01, (sx * 0.085, 0.58, 0.11), "silver", rot=(0, math.pi / 2, 0), parent=g,
                segs=12, tube_segs=4)
    _taper_box(k, g, (0, 0.5, 0.15), 0.22, 0.06, (0, 0.9, 0.1), 0.08, 0.035, "silver_satin", "skull")
    for sx in (-1, 1):                               # teeth: up from the jawbones, down from the skull
        pts = _tusk(sx)
        for i in range(2, 9):
            p = pts[i]
            ln = 0.05 + 0.025 * math.sin(math.pi * (i - 3) / 7)
            k.tube("tooth", p + Vector((0, 0, 0.02)), p + Vector((-sx * 0.02, 0.012, 0.02 + ln)), 0.013, "silver",
                   radius_end=0.0, parent=g, segs=5, bevel=False)
        for i in range(6):
            y = 0.56 + 0.065 * i
            w = 0.22 + (0.08 - 0.22) * (y - 0.5) / 0.4
            z = 0.15 + (0.1 - 0.15) * (y - 0.5) / 0.4 - (0.06 + (0.035 - 0.06) * (y - 0.5) / 0.4) / 2
            q = Vector((sx * (w / 2 - 0.012), y, z))
            k.tube("tooth", q, q + Vector((sx * 0.01, 0.01, -0.06 - 0.01 * (i % 2))), 0.012, "silver", radius_end=0.0,
                   parent=g, segs=5, bevel=False)
    te = spine[-1]                                   # horizontal flukes of fanned bone, a dark web between
    for sx in (-1, 1):
        rays = []
        for j in range(5):
            a = math.radians(25 + 16 * j)
            L = 0.42 - 0.035 * j
            tip = te + Vector((sx * math.sin(a) * L, -math.cos(a) * L * 0.9, -0.04 + 0.03 * j))
            k.tube("fluke_bone", te, tip, 0.014, "silver", radius_end=0.004, parent=g, segs=5, bevel=False)
            rays.append(tip)
        n = 7
        front = [te.lerp(rays[0], i / n) for i in range(1, n + 1)]
        back = [te.lerp(rays[-1], i / n) for i in range(1, n + 1)]
        _fin(k, g, front, back, 0.01, s["gun"], "fluke_web")
    _wings(k, g, s, dy=0.1, bone=True)
    _trunnions(k, g, s)


# -- direction C: the manta. A flat diamond blade of a body with swept gull wings veined with soul-light,
# curled horn-fins either side of the muzzle and a whip tail ending in a barbed sting.
MANTA_SPINE = [(0.95, 0.0), (0.6, 0.0), (0.2, 0.01), (-0.2, 0.02), (-0.55, 0.04), (-0.78, 0.06)]
MANTA_R = [(0.0, 0.085), (0.15, 0.12), (0.4, 0.15), (0.65, 0.13), (0.85, 0.08), (1.0, 0.035)]


def _wings(k, g, s, dy=0.0, bone=False):
    """Swept gull wings either side of the body (the manta's, carried on to 6 and 7). bone: a bat-like
    wing of silver bone rays with a dark web between them."""
    for sx in (-1, 1):
        N = 10
        le, te_ = [], []
        for i in range(N + 1):
            t = i / N
            x = 0.08 + 0.56 * t
            z = 0.085 + 0.16 * t ** 2.2
            le.append(Vector((sx * x, 0.62 - 0.74 * t ** 1.4 + dy, z)))
            te_.append(Vector((sx * x, 0.02 - 0.15 * t - 0.01 * math.sin(math.pi * t * 2) + dy, z)))
        te_[-1] = le[-1] + Vector((0, -0.02, 0))
        tip = le[-1]
        if bone:
            _fin(k, g, le, te_, 0.012, s["gun"], "wing_web")
            _chain(k, g, [p + Vector((0, 0, 0.012)) for p in le], 0.026, 0.008, "silver", "wing_bone")
            for i in (3, 5, 7, 9):                   # finger rays from the shoulder to the trailing edge
                _chain(k, g, [le[0].lerp(te_[i], f) + Vector((0, 0, 0.012)) for f in (0.0, 0.35, 0.7, 1.0)], 0.018,
                       0.006, "silver", "wing_ray")
            k.tube("wing_spike", tip, tip + Vector((sx * 0.04, -0.16, 0.08)), 0.014, "silver", radius_end=0.0, parent=g,
                   segs=6, bevel=False)
            continue
        _fin(k, g, le, te_, 0.034, s["gun"], "wing")
        _chain(k, g, [p + Vector((0, 0.006, 0)) for p in le[1:]], 0.016, 0.007, "silver", "wing_edge")
        for fr in (0.3, 0.55, 0.8):                  # veins of soul-light on the wing's upper face
            vein = [le[i].lerp(te_[i], fr) + Vector((0, 0, 0.017)) for i in range(1, N)]
            _chain(k, g, vein, 0.008, 0.004, "soul_smoke", "vein")
        k.tube("wing_spike", tip, tip + Vector((sx * 0.05, -0.2, 0.06)), 0.018, "silver", radius_end=0.0, parent=g,
               segs=6, bevel=False)


def _gun_manta(k, g, s):
    st = _swept_hull(k, g, MANTA_SPINE, MANTA_R, s["gun"], nsec=4, sx=1.45, ridge=1.0, keel=1.0, bore=0.05)
    edge = [c + Vector((sx_ * r * 1.45 + sx_ * 0.004, 0, 0)) for c, T, up, r in st for sx_ in (1,)]
    for sx in (-1, 1):                               # silver line along the body's knife edges
        pts = [Vector((sx * e.x, e.y, e.z)) for e in edge[1:-1]]
        _chain(k, g, pts, 0.012, 0.012, "silver", "edge")
    _wings(k, g, s)
    for sx in (-1, 1):                               # horn-fins curling forward either side of the muzzle
        lo, hi = [], []
        for i in range(8):
            t = i / 7
            y = 0.76 + 0.42 * t
            x = sx * (0.1 + 0.035 * math.sin(math.pi * t) - 0.045 * t ** 3)
            z0 = -0.06 + 0.045 * t
            hgt = 0.12 * (1 - t ** 2) + 0.006
            lo.append(Vector((x, y, z0)))
            hi.append(Vector((x, y + 0.02, z0 + hgt)))
        _fin(k, g, lo, hi, 0.022, s["gun"], "horn_fin")
        _chain(k, g, hi, 0.01, 0.004, "silver", "horn_edge")
        _ball(k, g, (sx * 0.135, 0.7, 0.03), 0.022, "soul_smoke", subdiv=2)
    tail = _curve3([(0, -0.76, 0.06), (0, -1.0, 0.1), (0, -1.25, 0.17), (0, -1.48, 0.28)], 10)
    _chain(k, g, tail, 0.04, 0.012, s["gun"], "tail")
    d = (tail[-1] - tail[-2]).normalized()
    _spear_point(k, g, tail[-1], d, Vector((0, -d.z, d.y)), 0.2, 0.06, 0.025, "silver", "sting")
    _trunnions(k, g, s)


GUN_TOP = {5: (_gun_manta, 0.18), 6: (_gun_leviathan, 0.12), 7: (_gun_bones, 0.05)}   # gun, breech-lever root x


def _breech5(k, g, s, level):
    """5: no breech box (the stock curves up): a lever on the flank opens the breech, the grip and the
    trigger rod hang under the belly, a shoulder bar behind."""
    lx = GUN_TOP[level][1]
    k.tube("block_lever", (lx, -0.3, 0.02), (0.24, -0.55, 0.27), 0.02, "silver", parent=g, segs=8)
    _ball(k, g, (0.24, -0.55, 0.27), 0.038, "silver", subdiv=2)
    k.tube("grip", (0, -0.42, -0.12), (0, -0.55, -0.36), 0.04, "timber_varnish", parent=g, segs=10)
    k.tube("trigger_rod", (0.04, -0.5, -0.22), (0.04, -0.25, -0.17), 0.01, "silver", parent=g, segs=5)
    k.tube("shoulder_bar", (-0.2, -0.6, -0.36), (0.2, -0.6, -0.36), 0.025, "silver", parent=g, segs=8)


def _barrel(k, g, level, s):
    """Short heavy bore along +Y from the breech at y = -0.55 to the muzzle at 0.95."""
    if level >= 5:
        GUN_TOP[level][0](k, g, s)
        return
    rb = {1: 0.17, 2: 0.17, 3: 0.16, 4: 0.15, 5: 0.15}[level]
    prof = [(-0.62, 0.0), (-0.62, 0.07), (-0.58, 0.09), (-0.56, 0.06), (-0.53, rb), (-0.1, rb), (-0.05, rb * 0.86),
            (0.86, rb * 0.72), (0.9, rb * 0.82), (0.95, rb * 0.82), (0.95, 0.05), (0.6, 0.05)]
    k.lathe("barrel", prof, s["gun"], segs=28, parent=g)
    for sx in (-1, 1):
        k.tube("trunnion", (0, 0, 0), (sx * 0.24, 0, 0), 0.05, s["gun"], parent=g, segs=12)
    bands = {1: [], 2: [-0.3], 3: [-0.3, 0.4], 4: [-0.3, 0.4], 5: [-0.45, -0.3, 0.4, 0.88]}[level]
    for y in bands:
        k.torus("band", rb * (0.98 if y < 0 else 0.76), 0.018, (0, y, 0), s["fit"] if level >= 4 else "iron_black",
                rot=(math.pi / 2, 0, 0), parent=g, segs=28, tube_segs=6)


def _tiller(k, g, s):
    """Aiming bar from the breech back and down to the gunner's hands."""
    k.tube("tiller", (0, -0.6, 0), (0, -1.15, -0.15), 0.03, s["wood"], parent=g, segs=8)
    k.tube("tiller_grip", (-0.12, -1.15, -0.15), (0.12, -1.15, -0.15), 0.03, s["wood"], parent=g, segs=8)


def _linstock(k, t, zt):
    """Level 1: a slow match on a staff in an iron holder on the post."""
    k.tube("linstock", (-0.3, -0.2, zt), (-0.36, -0.26, zt + 1.1), 0.018, "timber_raw", parent=t, segs=6)
    k.tube("match", (-0.36, -0.26, zt + 1.1), (-0.3, -0.2, zt + 1.18), 0.01, "ember", parent=t, segs=5,
           bevel=False)
    k.torus("holder", 0.03, 0.008, (-0.31, -0.21, zt + 0.3), "iron_forged", parent=t, segs=10, tube_segs=4)
    k.tube("holder_arm", (-0.31, -0.21, zt + 0.3), (-0.12, -0.05, zt + 0.3), 0.01, "iron_forged", parent=t, segs=5)


def _hammer(k, g, s, level):
    """2-3: a percussion lock on the breech, a lanyard to the tiller."""
    k.box("lock_plate", (0.04, 0.16, 0.08), (0.15, -0.42, 0.05), s["fit"], parent=g, bevel=0.005)
    k.tube("hammer", (0.15, -0.46, 0.06), (0.15, -0.36, 0.17), 0.016, s["fit"], parent=g, segs=6)
    _rope(k, g, _sag((0.15, -0.36, 0.17), (0.1, -1.05, -0.14), 0.08, 4), 0.006, "hemp", "lanyard")


def _breech(k, g, s, level):
    """4-5: a sliding breech block in a housing, its lever, a pistol grip with a trigger rod."""
    k.box("breech_housing", (0.4, 0.3, 0.36), (0, -0.7, 0), s["gun"], parent=g, bevel=0.02)
    k.box("breech_block", (0.5, 0.2, 0.24), (0.09, -0.72, 0.02), s["fit"], parent=g, bevel=0.015)
    k.tube("block_lever", (0.32, -0.72, 0.02), (0.36, -0.95, 0.28), 0.022, s["fit"], parent=g, segs=8)
    _ball(k, g, (0.36, -0.95, 0.28), 0.04, s["fit"], subdiv=2)
    k.tube("grip", (0, -0.85, -0.12), (0, -0.95, -0.35), 0.04, "timber_varnish" if level == 5 else "timber_oak",
           parent=g, segs=10)
    k.tube("trigger_rod", (0.04, -0.9, -0.2), (0.04, -0.55, -0.2), 0.01, "brass", parent=g, segs=5)
    k.tube("shoulder_bar", (-0.2, -0.98, -0.35), (0.2, -0.98, -0.35), 0.025, s["fit"], parent=g, segs=8)


def _winch(k, t, level, s, c, zt):
    """Drum on two cheeks behind the gun; crank handles; a band brake on a flange with a lever."""
    cheek = {2: "timber_tarred", 3: "iron_black", 4: "gunmetal", 5: "iron_black"}[min(level, 5)]
    for sx in (-1, 1):
        k.box("winch_cheek", (0.05, 0.4, c.z - zt + 0.2), (sx * 0.27, c.y, zt + (c.z - zt + 0.2) / 2), cheek,
              parent=t, bevel=0.01)
    k.tube("drum", c + Vector((-0.22, 0, 0)), c + Vector((0.22, 0, 0)), 0.15, s["wood"] if level < 4 else cheek,
           parent=t, segs=20)
    for j in range(7):                               # line wound on the drum
        x = -0.18 + 0.06 * j
        k.torus("drum_line", 0.162, 0.013, c + Vector((x, 0, 0)), s["line"], rot=(0, math.pi / 2, 0), parent=t,
                segs=20, tube_segs=5)
    k.tube("axle", c + Vector((-0.38, 0, 0)), c + Vector((0.38, 0, 0)), 0.025, "iron_black", parent=t, segs=8)
    k.tube("flange", c + Vector((-0.25, 0, 0)), c + Vector((-0.23, 0, 0)), 0.21, s["fit"], parent=t, segs=24)
    k.torus("brake_band", 0.215, 0.012, c + Vector((-0.24, 0, 0)), "leather" if level < 4 else "bronze_old",
            rot=(0, math.pi / 2, 0), parent=t, segs=24, tube_segs=5)
    k.tube("brake_lever", c + Vector((-0.33, 0.0, -0.22)), c + Vector((-0.33, -0.3, 0.32)), 0.02, "iron_black",
           parent=t, segs=6)
    if level >= 4:                                   # geared crank: pinion on a lay shaft
        k.tube("gear", c + Vector((0.27, 0, 0)), c + Vector((0.3, 0, 0)), 0.2, s["fit"], parent=t, segs=24)
        p = c + Vector((0.3, -0.05, -0.25))
        k.tube("pinion", p, p + Vector((0.05, 0, 0)), 0.07, s["fit"], parent=t, segs=12)
        k.tube("crank", p + Vector((0.05, 0, 0)), p + Vector((0.1, -0.2, -0.05)), 0.018, "iron_black", parent=t, segs=6)
    else:
        for sx in (-1, 1):
            e = c + Vector((sx * 0.38, 0, 0))
            k.tube("crank", e, e + Vector((0, -0.22, 0.1)), 0.018, "iron_black", parent=t, segs=6)
            k.tube("crank_handle", e + Vector((0, -0.22, 0.1)), e + Vector((sx * 0.1, -0.22, 0.1)), 0.02,
                   "timber_raw", parent=t, segs=6)


def _mast(k, t, level, s, zt):
    """3+: a mast at the left rear of the turntable; at its top a bracket, from which a stack of
    springs hangs; the sheave block hangs at the springs' lower end. Returns the bracket point."""
    base = Vector((-0.62, -0.3, zt + 0.1)) if level == 7 else Vector((-0.42, -0.25, zt + 0.1))
    h = {3: 1.85, 4: 2.0, 5: 2.1, 6: 2.1, 7: 2.35}[level]
    mat = {3: "steel_worn", 4: "gunmetal", 5: "iron_black"}[min(level, 5)]
    k.cylinder("mast", 0.06, h, base, mat, segs=12, parent=t)
    k.cylinder("mast_foot", 0.12, 0.08, base, mat, segs=12, parent=t)
    top = base + Vector((0, 0, h))
    br = top + Vector((0.12 if level >= 5 else 0.32, 0.1, -0.05))
    k.tube("bracket", top + Vector((0, 0, -0.05)), br, 0.03, mat, parent=t, segs=8)
    k.tube("stay", base + Vector((0, 0, h * 0.55)), br, 0.02, mat, parent=t, segs=6)
    spring = {3: "iron_clean", 4: "brass", 5: "silver"}[min(level, 5)]
    n = 9
    for i in range(n):                               # the spring coils, hanging from the bracket
        k.torus("spring_coil", 0.06, 0.011, br + Vector((0, 0, -0.06 - 0.055 * i)), spring, parent=t, segs=14,
                tube_segs=5)
    shv = br + Vector((0, 0, -0.06 - 0.055 * n - 0.12))
    k.box("sheave_block", (0.06, 0.2, 0.2), shv, mat, parent=t, bevel=0.01)
    k.tube("sheave", shv + Vector((-0.035, 0, 0)), shv + Vector((0.035, 0, 0)), 0.1, s["fit"], parent=t, segs=18)
    return shv


SOUL_AT = {5: ((-0.42, 0.3), (0.42, 0.3), (0.5, -0.14)),
           6: ((-0.42, 0.34), (-0.56, 0.04), (-0.15, 0.55)),
           7: ((-0.48, 0.4), (-0.64, 0.06), (-0.17, 0.64))}


def _souls(k, t, level, zt, zg, gs):
    """5+: three big glass vessels with pale smoke; copper pipes from their lids to the breech."""
    for x, y in SOUL_AT[level]:
        b = Vector((x, y, zt + 0.1))
        k.cylinder("vessel_foot", 0.19, 0.06, b, "silver", segs=20, parent=t)
        k.cylinder("vessel", 0.17, 0.42, b + Vector((0, 0, 0.06)), "glass_clear", segs=24, parent=t)
        for z in (0.12, 0.42):
            k.torus("vessel_hoop", 0.175, 0.012, b + Vector((0, 0, z)), "silver", parent=t, segs=20, tube_segs=5)
        sm = _ball(k, t, b + Vector((0, 0, 0.27)), 0.13, "soul_smoke", subdiv=2)
        sm.scale = (1.0, 1.0, 1.4)
        k.cylinder("vessel_lid", 0.18, 0.06, b + Vector((0, 0, 0.48)), "silver", segs=20, radius_top=0.06, parent=t)
        lid = b + Vector((0, 0, 0.54))
        f = gs / GS
        sg = 1 if x > 0 else -1
        end = Vector((gs * 0.1 * sg, gs * -0.42, zg + gs * 0.04))
        # out to a lane outside the fork and under its cheeks, back along it, then up into the breech
        lane_y = min(y * 0.3, -0.05)
        _rope(k, t, [lid, lid + Vector((0, 0, 0.08)), Vector((sg * 0.5, lane_y, zg - 0.44 * f)),
                     Vector((sg * 0.5, -0.5 * f, zg - 0.44 * f)), Vector((sg * 0.3 * f, -0.6 * f, zg - 0.12 * f)), end],
              0.014, "copper", "pipe")


def _magazine(k, t, level, s, zt, zg, gs):
    """6+: a revolving magazine on the right of the gun: a drum of four harpoons turned by a ratchet;
    a rod from the breech lever indexes it after each shot."""
    c = Vector((0.52, 0.0, zt + 0.55)) if level == 6 else Vector((0.62, -0.3, zt + 0.62))
    L = 0.55
    for dy, nm in ((-L / 2, "mag_disc"), (L / 2, "mag_disc")):
        k.tube(nm, c + Vector((0, dy - 0.02, 0)), c + Vector((0, dy + 0.02, 0)), 0.2, "iron_black", parent=t, segs=24)
        k.torus("mag_trim", 0.2, 0.014, c + Vector((0, dy, 0)), "silver", rot=(math.pi / 2, 0, 0), parent=t, segs=24,
                tube_segs=4)
    k.tube("mag_axle", c + Vector((0, -L / 2 - 0.1, 0)), c + Vector((0, L / 2 + 0.05, 0)), 0.025, "silver", parent=t,
           segs=8)
    k.tube("ratchet", c + Vector((0, -L / 2 - 0.08, 0)), c + Vector((0, -L / 2 - 0.04, 0)), 0.12, "silver", parent=t,
           segs=16)
    k.tube("mag_post", Vector((c.x, c.y, zt + 0.1)), c - Vector((0, 0, 0.02)), 0.04, "iron_black", parent=t, segs=10)
    k.cylinder("mag_post_foot", 0.1, 0.05, Vector((c.x, c.y, zt + 0.1)), "iron_black", segs=12, parent=t)
    for j in range(4):                               # four harpoons, trident heads out of the front
        b = 2 * math.pi * j / 4 + math.pi / 4
        e = k.empty("mag_harpoon", c + Vector((0.11 * math.cos(b), -L / 2 - 0.02, 0.11 * math.sin(b))), parent=t)
        e.rotation_euler = (0, b, 0)
        build_harpoon(k, e, level, 0.0, L + 0.5)
    k.tube("index_rod", c + Vector((-0.06, -L / 2 - 0.06, 0.1)), Vector((gs * 0.13, gs * -0.42, zg + gs * 0.1)), 0.012,
           "silver", parent=t, segs=6)


def _condenser(k, t, zt, zg, gs):
    """7: the soul condenser: a tall glass column of swirling souls in a copper coil, pumped by a
    leather bellows at its foot; a copper pipe from its crown feeds the breech."""
    b = Vector((0.58, 0.62, zt + 0.1))
    hgt = 1.0
    k.cylinder("cond_foot", 0.2, 0.1, b, "silver", segs=24, radius_top=0.16, parent=t)
    k.cylinder("cond_glass", 0.12, hgt, b + Vector((0, 0, 0.1)), "glass_clear", segs=24, parent=t)
    k.cylinder("cond_souls", 0.075, hgt - 0.05, b + Vector((0, 0, 0.12)), "soul_core", segs=16, parent=t)
    coil = [b + Vector((0.145 * math.cos(u), 0.145 * math.sin(u), 0.2 + (hgt - 0.25) * u / (2 * math.pi * 6)))
            for u in [2 * math.pi * 6 * i / 120 for i in range(121)]]
    _rope(k, t, coil, 0.011, "copper", "coil")
    for z in (0.12, 0.6, hgt + 0.1):
        k.torus("cond_hoop", 0.13, 0.016, b + Vector((0, 0, z)), "silver", parent=t, segs=24, tube_segs=5)
    k.cylinder("cond_crown", 0.16, 0.12, b + Vector((0, 0, hgt + 0.1)), "silver", segs=24, radius_top=0.05, parent=t)
    _ball(k, t, b + Vector((0, 0, hgt + 0.25)), 0.05, "soul_smoke", subdiv=2)
    bel = b + Vector((0.05, -0.32, 0.0))
    k.box("bellows", (0.2, 0.26, 0.12), bel + Vector((0, 0, 0.06)), "leather", parent=t, bevel=0.02)
    k.box("bellows_board", (0.22, 0.28, 0.025), bel + Vector((0, 0, 0.13)), "timber_varnish", parent=t, rot=(0.15, 0, 0),
          bevel=0.005)
    k.tube("bellows_lever", bel + Vector((0, 0.1, 0.15)), bel + Vector((-0.05, 0.35, 0.4)), 0.015, "silver", parent=t,
           segs=6)
    top = b + Vector((0, 0, hgt + 0.22))
    # the feed runs back outside the gun's flank, then into the breech from behind
    _rope(k, t, [top, top + Vector((0.12, -0.2, 0.05)), Vector((0.62, -0.1, zg - 0.05)), Vector((0.5, -0.75, zg - 0.05)),
                 Vector((gs * 0.1, gs * -0.45, zg + gs * 0.12))], 0.016, "copper", "pipe")


# -- skeletons half-buried round the tower: small fish at 6, bigger sea beasts at 7 -------------------
BONE = "silver_satin"


def _mound(k, root, p, r, h=0.07):
    m = _ball(k, root, (p.x, p.y, 0.0), r, "dirt_fill", subdiv=2)
    m.scale = (1.0, 0.8, h / r)
    return m


def _flat_dirs(ang):
    return Vector((math.cos(ang), math.sin(ang), 0)), Vector((-math.sin(ang), math.cos(ang), 0))


def _tab(tab, s):
    """Linear lookup in a sorted ((s, v), ...) table."""
    if s <= tab[0][0]:
        return tab[0][1]
    for (s0, v0), (s1, v1) in zip(tab, tab[1:]):
        if s <= s1:
            return v0 + (v1 - v0) * (s - s0) / (s1 - s0)
    return tab[-1][1]


def _fan(k, root, base, tips, r0, r1, name):
    for b, t in zip(base, tips):
        k.tube(name, b, t, r0, BONE, radius_end=r1, parent=root, segs=5, bevel=False)


def _teleost(k, root, c, ang, L, kind="perch", sink=0.35):
    """A bony fish's skeleton lying on its side, its tail half sunk in the soil. Frame: s runs from
    the snout (0) to the end of the column, v toward the back (dorsal), w up off the ground.
    perch: skull with orbit, jaws, the opercle series (preopercle, opercle, subopercle), gill arches,
    post-temporal + cleithrum; 24 vertebrae (10 abdominal with pleural ribs, 14 caudal with haemal
    spines), neural spines on all; spiny then soft dorsal fin on pterygiophores; anal fin with 3
    spines; pectoral and pelvic fins; hypural plate and a forked tail of 17 rays.
    sword: the swordfish (Xiphias gladius): a long flat sword from the premaxillae, no teeth, 26
    vertebrae (15 precaudal), a tall sickle first dorsal and a tiny second one, two anal fins, no
    pelvic fins, a crescent tail."""
    d, n = _flat_dirs(ang)
    sw = kind == "sword"
    s_end = 0.88
    h = lambda s: 0.022 * L - sink * 0.09 * L * max(0.0, (s - 0.45) / 0.55) ** 1.3
    head = c + d * L * 0.45
    P = lambda s, v, w=0.0: head - d * L * s + n * L * v + Vector((0, 0, h(s) + w * L))
    if sw:
        dors = ((0, .02), (.1, .05), (.2, .075), (.3, .09), (.5, .085), (.7, .06), (.82, .035), (.88, .03))
        vent = ((0, -.02), (.1, -.05), (.2, -.075), (.3, -.09), (.5, -.085), (.7, -.06), (.82, -.035), (.88, -.03))
        nv, n_abd, s0 = 26, 15, 0.24
    else:
        dors = ((0, .02), (.1, .07), (.2, .11), (.3, .13), (.4, .13), (.5, .12), (.6, .1), (.7, .075), (.8, .05),
                (.88, .045))
        vent = ((0, -.02), (.1, -.06), (.2, -.11), (.3, -.14), (.4, -.15), (.5, -.14), (.6, -.11), (.7, -.08),
                (.8, -.05), (.88, -.045))
        nv, n_abd, s0 = 24, 10, 0.27
    Dv = lambda s: _tab(dors, s)
    Vv = lambda s: _tab(vent, s)
    rb = 0.017 * L
    # -- skull
    # neurocranium: a narrow roof over the orbit, the parasphenoid bar under it; the head stays open
    sk = [(0.03, 0.03, 0.008, 1.3), (0.07, 0.05, 0.013, 1.5), (0.13, 0.058, 0.017, 1.6), (0.2, 0.048, 0.022, 1.5),
          (0.25, 0.025, 0.02, 1.3), (s0, 0.0, 0.014, 1.0)]
    _sweep(k, root, [P(s, v) for s, v, _, _ in sk], [r * L for _, _, r, _ in sk], BONE, [(a, 0.6) for _, _, _, a in sk],
           None, n=12, name="fish_skull")
    _bone(k, root, [P(0.25, 0.04), P(0.2, 0.085), P(0.14, 0.065)], 0.007 * L, 0.004 * L, BONE, "supraoccipital", n=5)
    k.torus("fish_orbit", 0.03 * L, 0.0055 * L, P(0.105, 0.018, 0.004), BONE, parent=root, segs=16, tube_segs=5)
    _bone(k, root, [P(0.07, 0.0), P(0.16, -0.005), P(0.25, 0.0)], 0.005 * L, 0.006 * L, BONE, "parasphenoid", n=5)
    gape = 0.0 if sw else 0.012
    if sw:                                           # the sword: flat, wide side-to-side, so on its edge here
        sp = [P(-0.5 + 0.1 * j, 0.0, 0.0) for j in range(6)]
        _sweep(k, root, sp, [0.004 * L, 0.012 * L, 0.018 * L, 0.022 * L, 0.025 * L, 0.028 * L], BONE,
               [(0.35, 1.0)] * 6, None, n=10, name="sword")
        _bone(k, root, [P(0.1, -0.035), P(0.04, -0.03), P(-0.03, -0.018)], 0.009 * L, 0.003 * L, BONE, "dentary")
    else:
        _bone(k, root, [P(0.075, 0.035), P(0.02, 0.02), P(-0.005, 0.003)], 0.0055 * L, 0.004 * L, BONE, "premaxilla", n=6)
        _bone(k, root, [P(0.0, -0.002), P(0.05, -0.02), P(0.1, -0.035)], 0.005 * L, 0.008 * L, BONE, "maxilla", n=6)
        jaw = [P(0.005, -0.02 - gape), P(0.06, -0.05 - gape * 0.6), P(0.12, -0.068)]
        _bone(k, root, jaw, 0.005 * L, 0.008 * L, BONE, "dentary", n=6)
        for j in range(6):                           # small conical teeth on both jaws
            q = P(0.008 + 0.012 * j, -0.008 - 0.004 * j)
            k.tube("fish_tooth", q, q + n * 0.012 * L, 0.003 * L, BONE, radius_end=0.0004, parent=root, segs=4, bevel=False)
            q = P(0.01 + 0.012 * j, -0.025 - gape - 0.006 * j)
            k.tube("fish_tooth", q, q + n * 0.012 * L, 0.003 * L, BONE, radius_end=0.0004, parent=root, segs=4, bevel=False)
    _bone(k, root, [P(0.12, -0.068), P(0.15, 0.0), P(0.17, 0.045)], 0.005 * L, 0.004 * L, BONE, "hyomandibular", n=5)
    _bone(k, root, [P(0.155, 0.045), P(0.165, -0.03), P(0.15, -0.075), P(0.115, -0.085)], 0.007 * L, 0.005 * L, BONE,
          "preopercle", n=5)
    _sweep(k, root, [P(0.18, 0.035), P(0.205, 0.005), P(0.23, -0.03)], [0.02 * L, 0.036 * L, 0.02 * L], BONE,
           [(1.0, 0.15)] * 3, None, n=10, name="opercle")
    _sweep(k, root, [P(0.17, -0.07), P(0.2, -0.075), P(0.235, -0.065)], [0.008 * L, 0.014 * L, 0.006 * L], BONE,
           [(1.0, 0.2)] * 3, None, n=8, name="subopercle")
    for j in range(4):                               # gill arches peeping under the gill cover
        x = 0.17 + 0.015 * j
        _bone(k, root, [P(x, 0.05, -0.004), P(x + 0.02, 0.0, -0.004), P(x + 0.005, -0.06, -0.004)], 0.004 * L,
              0.003 * L, BONE, "gill_arch", n=4)
    _bone(k, root, [P(0.22, 0.075), P(0.245, 0.07)], 0.006 * L, 0.006 * L, BONE, "posttemporal", n=5)
    cl = [P(0.245, 0.07), P(0.26, 0.02), P(0.262, -0.04), P(0.245, -0.09), P(0.2, -0.115)]
    _bone(k, root, cl, 0.011 * L, 0.006 * L, BONE, "cleithrum", n=6)
    # -- column: centra beaded, spines raked back
    ss = [s0 + (s_end - s0) * i / (nv - 1) for i in range(nv)]
    bead, br = [], []
    for i, s in enumerate(ss):
        bead.append(P(s, 0.0))
        br.append(rb * (1 - 0.35 * i / nv))
        if i < nv - 1:
            bead.append(P((s + ss[i + 1]) / 2, 0.0))
            br.append(rb * 0.6 * (1 - 0.35 * i / nv))
    _sweep(k, root, bead, br, BONE, None, None, n=8, name="fish_vertebrae")
    for i, s in enumerate(ss):
        rake = 0.02 + 0.035 * i / nv
        k.tube("neural_spine", P(s, 0.01), P(s + rake, Dv(s) * 0.82), 0.006 * L, BONE, radius_end=0.0015 * L, parent=root,
               segs=5, bevel=False)
        if i < n_abd:                                # pleural ribs round the gut
            ln = -Vv(s) * 0.9
            _bone(k, root, [P(s, -0.01), P(s + 0.012, -ln * 0.5), P(s + 0.035, -ln)], 0.0055 * L, 0.0015 * L, BONE,
                  "pleural_rib", n=4)
        else:
            k.tube("haemal_spine", P(s, -0.01), P(s + rake, Vv(s) * 0.82), 0.006 * L, BONE, radius_end=0.0015 * L,
                   parent=root, segs=5, bevel=False)
    def fin(s_a, s_b, cnt, top, height, rake, rr, name, pteryg=True):
        sgn = 1 if top else -1
        for j in range(cnt):
            s = s_a + (s_b - s_a) * j / max(cnt - 1, 1)
            e = (Dv(s) if top else Vv(s))
            hh = height(j / max(cnt - 1, 1)) * L
            if pteryg:
                k.tube("pterygiophore", P(s - 0.01, e * 0.72), P(s, e), 0.004 * L, BONE, radius_end=0.003 * L,
                       parent=root, segs=4, bevel=False)
            k.tube(name, P(s, e), P(s + rake * hh / L, e + sgn * hh / L), rr * L, BONE, radius_end=0.0008 * L,
                   parent=root, segs=4, bevel=False)
    if sw:
        fin(0.27, 0.4, 14, True, lambda t: 0.17 * (1 - t) ** 1.6 + 0.01, 0.55, 0.004, "dorsal_ray")
        fin(0.82, 0.84, 3, True, lambda t: 0.025, 0.6, 0.003, "dorsal_ray")
        fin(0.55, 0.62, 8, False, lambda t: 0.08 * (1 - t) ** 1.4 + 0.008, 0.6, 0.0035, "anal_ray")
        fin(0.81, 0.83, 3, False, lambda t: 0.02, 0.6, 0.003, "anal_ray")
    else:
        fin(0.33, 0.52, 13, True, lambda t: 0.06 + 0.04 * math.sin(math.pi * min(1, t * 1.6)) - 0.03 * t, 0.25, 0.005,
            "dorsal_spine")
        fin(0.56, 0.72, 12, True, lambda t: 0.07 - 0.035 * t, 0.35, 0.003, "dorsal_ray")
        fin(0.58, 0.6, 3, False, lambda t: 0.035 + 0.015 * t, 0.3, 0.005, "anal_spine")
        fin(0.61, 0.71, 8, False, lambda t: 0.065 - 0.03 * t, 0.4, 0.003, "anal_ray")
    # pectoral fan from the cleithrum, pelvic fins (none on the swordfish)
    base = [P(0.27, -0.015 - 0.006 * j) for j in range(11)]
    pl = 0.16 if sw else 0.14
    _fan(k, root, base, [b - d * L * pl * (1 - 0.04 * j) * math.cos(0.2 + 0.05 * j) - n * L * pl * math.sin(0.25 + 0.07 * j)
                         for j, b in enumerate(base)], 0.0035 * L, 0.0008 * L, "pectoral_ray")
    if not sw:
        _bone(k, root, [P(0.25, -0.1), P(0.31, -0.13)], 0.007 * L, 0.005 * L, BONE, "pelvic_girdle", n=5)
        _fan(k, root, [P(0.31, -0.13)] * 6, [P(0.31 + 0.1 * math.cos(0.2 + 0.08 * j), -0.13 - 0.1 * math.sin(0.2 + 0.08 * j))
                                            for j in range(6)], 0.004 * L, 0.0008 * L, "pelvic_ray")
    # tail: hypural plate and rays (forked perch, crescent swordfish)
    hy = P(s_end + 0.02, 0.0)
    _sweep(k, root, [P(s_end - 0.005, 0.0), hy, P(s_end + 0.035, 0.0)], [0.01 * L, 0.03 * L, 0.035 * L], BONE,
           [(1.0, 0.2)] * 3, None, n=10, name="hypural")
    span = 55 if sw else 35
    for j in range(17):
        t = (j - 8) / 8
        a = math.radians(span * t)
        ln = (0.06 + 0.17 * abs(t) ** 1.5) if sw else (0.09 + 0.07 * abs(t) ** 1.2)
        b = P(s_end + 0.03, 0.018 * t)
        e = b - d * L * ln * math.cos(a) + n * L * ln * math.sin(a)
        k.tube("caudal_ray", b, e, 0.004 * L, BONE, radius_end=0.0008 * L, parent=root, segs=4, bevel=False)
    _mound(k, root, P(s_end, 0.0), 0.14 * L, 0.03 * L)
    _mound(k, root, P(0.7, Vv(0.7) * 0.7), 0.09 * L, 0.02 * L)


def _cetacean(k, root, c, ang, L, kind="dolphin"):
    """A cetacean's skeleton lying belly-down, sunk to the ribs in the soil. s runs from the snout tip
    (0) to the last tail vertebra (1; the flukes have no bones), v to the right, w up.
    dolphin: long toothed beak, domed cranium with the bony nares on top, fused mandibles; 7 fused
    cervicals, 13 thoracic (ribs; the first 5 joined to the sternum by sternal ribs), 16 lumbar, 26
    caudal with chevrons; tall neural spines and long transverse processes; flippers: scapula,
    humerus, radius/ulna, carpals, 5 digits with many phalanges (II and III longest).
    whale (a baleen whale, minke-like): a broad flat rostrum without teeth, nares far back, two great
    bowed mandibles not joined at the chin; 7 cervicals, 11 single-headed ribs on the transverse
    processes, only the first meets the small sternum; 12 lumbar, 20 caudal; a slender 4-digit flipper;
    vestigial pelvic bones in the flesh of the belly."""
    d, n = _flat_dirs(ang)
    wh = kind == "whale"
    sl = (0.27 if wh else 0.2)                       # skull length (share of the whole)
    zc = (0.1 if wh else 0.11)                       # height of the column above the ground (x L)
    head = c + d * L * 0.5
    W = lambda s: L * (zc * min(1.0, 0.3 + s / 0.3) - 0.16 * max(0.0, s - 0.68) ** 1.2)
    P = lambda s, v, w=0.0: head - d * L * s + n * L * v + Vector((0, 0, W(s) + w * L))
    G = lambda s, v, z=0.012: head - d * L * s + n * L * v + Vector((0, 0, z * L))   # lying on the soil
    # -- skull
    if wh:
        sk = [(0.0, 0.0, 0.01, 1.8, 0.4), (0.06, -0.005, 0.02, 1.8, 0.4), (0.14, -0.005, 0.035, 1.8, 0.4),
              (0.2, 0.0, 0.05, 1.5, 0.5), (0.24, 0.01, 0.055, 1.35, 0.6), (sl, 0.0, 0.04, 1.2, 0.75)]
    else:
        sk = [(0.0, 0.0, 0.005, 1.4, 0.8), (0.05, 0.0, 0.011, 1.5, 0.75), (0.1, 0.0, 0.018, 1.5, 0.75),
              (0.13, 0.005, 0.034, 1.3, 0.8), (0.16, 0.012, 0.044, 1.2, 0.8), (0.185, 0.01, 0.041, 1.1, 0.8),
              (sl, 0.0, 0.028, 1.0, 0.85)]
    _sweep(k, root, [P(s, 0, w) for s, w, _, _, _ in sk], [r * L for _, _, r, _, _ in sk], BONE,
           [(a, b) for _, _, _, a, b in sk], None, n=16, name=kind + "_skull")
    nar = 0.22 if wh else 0.145                      # bony nares (blowhole openings) on top
    for sg in (1, -1):
        k.cylinder("nares", 0.006 * L, 0.02 * L, P(nar, sg * 0.01, (0.035 if wh else 0.05) - 0.014), "iron_black",
                   segs=10, parent=root)
        # supraorbital wing and the orbit beneath its edge
        so = 0.235 if wh else 0.15
        ow = 0.08 if wh else 0.055                   # orbit's distance from the midline
        _sweep(k, root, [P(so - 0.02, sg * 0.025, 0.02), P(so, sg * ow * 0.75, 0.018),
                         P(so + 0.008, sg * ow * 1.05, 0.008)],
               [0.012 * L, 0.015 * L, 0.007 * L], BONE, [(1.0, 0.3)] * 3, None, n=8, name="supraorbital")
        k.torus("orbit", 0.014 * L, 0.0035 * L, P(so, sg * ow, -0.012), BONE,
                rot=n.to_track_quat("Z", "Y").to_euler(), parent=root, segs=14, tube_segs=4)
        _bone(k, root, [P(so - 0.005, sg * ow, -0.026), P(so + 0.04, sg * ow * 0.85, -0.03)],
              0.004 * L, 0.004 * L, BONE, "zygomatic", n=5)
        # lower jaw: whale = two bowed rami lying apart; dolphin = rami fused at the front
        if wh:
            jaw = [G(-0.015, sg * 0.012), G(0.08, sg * 0.06), G(0.17, sg * 0.078), G(0.25, sg * 0.074),
                   G(0.29, sg * 0.06, 0.02)]
            _bone(k, root, jaw, 0.016 * L, 0.024 * L, BONE, "mandible", n=10)
            _bone(k, root, [G(0.2, sg * 0.077, 0.02), G(0.205, sg * 0.074, 0.045)], 0.01 * L, 0.004 * L, BONE,
                  "coronoid", n=5)
        else:
            jaw = [G(0.005, sg * 0.004), G(0.06, sg * 0.011), G(0.13, sg * 0.026), G(0.19, sg * 0.042, 0.02)]
            _bone(k, root, jaw, 0.006 * L, 0.014 * L, BONE, "mandible", n=8)
            for j in range(14):                      # conical teeth, upper and lower rows
                s = 0.012 + 0.008 * j
                q = P(s, sg * (0.008 + 0.06 * s), -0.018)
                k.tube("dolphin_tooth", q, q - Vector((0, 0, 0.012 * L)), 0.0028 * L, "ivory", radius_end=0.0006,
                       parent=root, segs=5, bevel=False)
                q = G(s, sg * (0.004 + 0.06 * s), 0.016)
                k.tube("dolphin_tooth", q, q + Vector((0, 0, 0.011 * L)), 0.0028 * L, "ivory", radius_end=0.0006,
                       parent=root, segs=5, bevel=False)
    # -- column
    if wh:
        groups = (("cervical", 7, 0.018), ("thoracic", 11, 0.2), ("lumbar", 12, 0.22), ("caudal", 20, 0.26))
    else:
        groups = (("cervical", 7, 0.025), ("thoracic", 13, 0.21), ("lumbar", 16, 0.27), ("caudal", 26, 0.3))
    s, verts = sl + 0.005, []
    for g, cnt, span in groups:
        for i in range(cnt):
            verts.append((g, i, s + span * (i + 0.5) / cnt, span / cnt))
        s += span
    total = s
    sc_s = (1.0 - sl) / (total - sl)                 # fit the column to the body length
    verts = [(g, i, sl + (x - sl) * sc_s, ln * sc_s) for g, i, x, ln in verts]
    rv = lambda x: L * (0.026 if wh else 0.022) * (1.0 - 0.75 * max(0.0, (x - 0.62) / 0.38) ** 0.8)
    bead, br = [], []
    for g, i, x, ln in verts:
        bead += [P(x - ln * 0.42, 0), P(x, 0), P(x + ln * 0.42, 0)]
        br += [rv(x) * 0.85, rv(x), rv(x) * 0.85]
    _sweep(k, root, bead, br, BONE, None, None, n=10, name=kind + "_column")
    ribs = 0
    nth = 11 if wh else 13
    for g, i, x, ln in verts:
        r = rv(x)
        if g == "cervical":
            continue
        hgt = {"thoracic": 0.045 + 0.02 * i / nth, "lumbar": 0.075 - 0.01 * i / 16}.get(g, 0.065 * max(0.0, 1 - i / 12))
        if hgt > 0.004:                               # neural spine (lumbar spines lean forward)
            lean = -0.01 if g == "lumbar" else 0.012
            k.tube("neural_spine", P(x, 0, 0.01), P(x + lean, 0, hgt), 0.009 * L, BONE, radius_end=0.0045 * L, parent=root,
                   segs=6, bevel=False)
        tp = {"thoracic": 0.025 + 0.02 * i / nth, "lumbar": 0.07 - 0.015 * i / 16}.get(g, 0.055 * max(0.0, 1 - i / 9))
        for sg in (1, -1):
            if tp > 0.006:                           # transverse processes, broad and flat
                _sweep(k, root, [P(x, sg * r / L * 0.8), P(x, sg * tp)], [0.008 * L, 0.006 * L], BONE,
                       [(1.0, 0.45)] * 2, None, n=8, name="transverse")
            if g == "thoracic":
                lat = (0.09 + 0.04 * math.sin(math.pi * min(1, (i + 1) / 6))) * (1 - 0.45 * max(0, i - 7) / 6)
                a0 = P(x, sg * (tp if wh else 0.025), 0.0)
                rib = [a0 + n * sg * L * lat * math.sin(math.pi / 2 * f) ** 0.8 - d * L * 0.035 * f
                       + Vector((0, 0, L * (0.03 * math.sin(math.pi * f * 0.8) - (zc + 0.05) * f ** 1.8)))
                       for f in [j / 7 for j in range(8)]]
                _bone(k, root, rib, (0.013 if (wh and i == 0) else 0.007) * L, 0.004 * L, BONE, "rib", n=6)
                if (not wh and i < 5) or (wh and i == 0):   # sternal ribs to the sternum, under the sand
                    e = rib[-1]
                    _bone(k, root, [e, P(x + 0.02, sg * 0.02, -zc - 0.05)], 0.005 * L, 0.004 * L, BONE, "sternal_rib", n=5)
                ribs += 1
        if g == "caudal" and 1 <= i < 18:            # chevrons hanging under the tail
            k.tube("chevron", P(x + ln * 0.5, 0, -0.02), P(x + ln * 0.5 + 0.01, 0, -0.03 - 0.03 * (1 - i / 18)),
                   0.005 * L, BONE, radius_end=0.003 * L, parent=root, segs=5, bevel=False)
    th0 = [x for g, i, x, ln in verts if g == "thoracic"]
    st = [P(th0[0] - 0.01, 0, -zc - 0.05), P(th0[min(4, len(th0) - 1)] + 0.01, 0, -zc - 0.05)]
    _sweep(k, root, st, [0.012 * L, 0.008 * L], BONE, [(1.6, 0.4)] * 2, None, n=8, name="sternum")
    lum = [x for g, i, x, ln in verts if g == "lumbar"]
    for sg in (1, -1):                               # vestigial pelvic bones, floating in the belly
        pv = lum[-3]
        _bone(k, root, [P(pv, sg * 0.03, -0.08), P(pv + 0.05, sg * 0.04, -0.085)], 0.004 * L, 0.003 * L, BONE,
              "pelvic_vestige", n=5)
    # -- flippers, lying flat on the soil beside the chest
    for sg in (1, -1):
        sh = P(th0[1], sg * 0.09, -0.04)
        _sweep(k, root, [P(th0[0] - 0.01, sg * 0.06, 0.02), P(th0[1] + 0.01, sg * 0.085, -0.01), sh],
               [0.03 * L, 0.035 * L, 0.012 * L], BONE, [(1.0, 0.25)] * 3, None, n=10, name="scapula")
        out = (n * sg * 0.75 - d * 0.6).normalized()
        dn = Vector((0, 0, -1))
        z0 = sh.z
        def F(u, x):                                  # along the flipper (u) and across it (x)
            q = sh + out * u * L + (out.cross(dn) * sg) * x * L
            return Vector((q.x, q.y, max(0.012 * L, z0 - u * L * 0.3)))
        hu = 0.06 if wh else 0.035
        _bone(k, root, [F(0, 0), F(hu, 0)], 0.014 * L, 0.012 * L, BONE, "humerus", n=8)
        for x in (-0.008, 0.008):
            _bone(k, root, [F(hu + 0.004, x), F(hu + (0.09 if wh else 0.045), x * 1.2)], 0.007 * L, 0.006 * L, BONE,
                  "radius_ulna", n=6)
        cb = hu + (0.095 if wh else 0.05)
        for j in range(4):
            _ball(k, root, F(cb + 0.004 * (j % 2), -0.012 + 0.008 * j), 0.005 * L, BONE, subdiv=1)
        digits = ((-0.012, 0.12, 6), (-0.004, 0.2, 9), (0.004, 0.17, 7), (0.012, 0.08, 4)) if wh else \
            ((-0.016, 0.03, 2), (-0.008, 0.12, 9), (0.0, 0.1, 7), (0.008, 0.05, 3), (0.014, 0.02, 1))
        for x, ln, ph in digits:
            pts, rr = [], []
            for j in range(ph * 2 + 1):
                f = j / (ph * 2)
                pts.append(F(cb + 0.01 + ln * f, x + 0.006 * f * x / 0.01))
                rr.append(0.0045 * L * (1 - 0.6 * f) * (1.0 if j % 2 == 0 else 0.6))
            _sweep(k, root, pts, rr, BONE, None, None, n=6, name="phalanges")
    # half-buried: soil heaped over the flanks and the tail
    for f in (0.35, 0.55):
        x = sl + (1 - sl) * f
        for sg in (1, -1):
            _mound(k, root, P(x, sg * 0.15, -zc), 0.09 * L, 0.035 * L)
    _mound(k, root, P(0.93, 0, -zc), 0.12 * L, 0.04 * L)


def _skeletons(k, root, level):
    def at(r, turn):
        q = ground_spot(r, turn)
        return Vector((q.x, q.y, 0))
    a_tan = lambda turn, extra=0: math.atan2(at(1, turn).y, at(1, turn).x) + math.pi / 2 + math.radians(extra)
    if level == 6:
        for r, turn, ang, L in ((2.2, 45, 20, 0.85), (2.5, 80, 140, 0.75), (2.15, -100, -60, 0.95), (2.6, 118, 70, 0.7),
                                (2.35, -140, 200, 0.8), (2.7, 20, 250, 0.6)):
            _teleost(k, root, at(r, turn), math.radians(ang), L)
    elif level == 7:                                 # big enough to read at the game's zoom
        _cetacean(k, root, at(2.55, 82), a_tan(82, 4), 4.2, "whale")
        _cetacean(k, root, at(2.4, -118), a_tan(-118, -8), 3.0, "dolphin")
        q = at(2.15, 12)
        _teleost(k, root, q, math.atan2(q.y, q.x) + math.radians(28), 1.9, "sword", sink=0.5)
        for r, turn, ang, L in ((2.75, 150, 200, 1.3), (2.85, -70, 300, 1.3)):
            _teleost(k, root, at(r, turn), math.radians(ang), L)


def _ammo(k, root, level, s):
    g = ground_spot(2.5, -35)
    g = Vector((g.x, g.y, 0))
    def lean(p, d, lv, n, dx):
        for i in range(n):
            par = k.empty("spare", p + Vector((dx * i, 0, 0)), parent=root)
            par.rotation_euler = Vector(d).to_track_quat("Y", "Z").to_euler()
            build_harpoon(k, par, lv, 0.0, 1.5)
    if level == 1:                                   # two harpoons lying on two log chocks
        for dy in (-0.45, 0.45):
            k.tube("chock", g + Vector((-0.25, dy, 0.07)), g + Vector((0.25, dy, 0.07)), 0.07, "log", parent=root,
                   segs=10)
        for i in range(2):
            par = k.empty("spare", g + Vector((-0.1 + 0.2 * i, -0.8, 0.17)), parent=root)
            build_harpoon(k, par, 1, 0.0, 1.5)
    elif level == 2:                                 # a rack: two posts and a bar, harpoons leaning
        for sx in (-1, 1):
            k.beam("rack_post", g + Vector((sx * 0.4, 0.3, 0)), g + Vector((sx * 0.4, 0.3, 1.0)), (0.07, 0.07),
                   "timber_tarred", parent=root)
        k.beam("rack_bar", g + Vector((-0.45, 0.3, 0.95)), g + Vector((0.45, 0.3, 0.95)), (0.06, 0.06),
               "timber_tarred", parent=root)
        lean(g + Vector((-0.27, -0.05, 0.02)), (0, 0.33, 1), 2, 4, 0.18)
    elif level == 3:                                 # a crate of grenade-headed harpoons
        k.box("crate", (1.7, 0.5, 0.3), g + Vector((0, 0, 0.15)), "timber_oak", parent=root, bevel=0.012)
        for i in range(3):
            par = k.empty("spare", g + Vector((-0.75, -0.12 + 0.12 * i, 0.33)), parent=root)
            par.rotation_euler = (0, 0, -math.pi / 2)
            build_harpoon(k, par, 3, 0.0, 1.5)
    elif level == 4:                                 # a steel rack with bronze-capped harpoons
        k.box("rack_base", (1.0, 0.35, 0.1), g + Vector((0, 0, 0.05)), "gunmetal", parent=root, bevel=0.01)
        k.beam("rack_bar", g + Vector((-0.5, 0.25, 0.9)), g + Vector((0.5, 0.25, 0.9)), (0.05, 0.05), "bronze_old",
               parent=root)
        for sx in (-1, 1):
            k.beam("rack_post", g + Vector((sx * 0.48, 0.25, 0.1)), g + Vector((sx * 0.48, 0.25, 0.95)),
                   (0.05, 0.05), "gunmetal", parent=root)
        lean(g + Vector((-0.3, -0.05, 0.1)), (0, 0.33, 1), 4, 4, 0.2)
    elif level == 6:                                 # a rack whose posts are coiled serpents
        k.box("rack_base", (1.1, 0.4, 0.1), g + Vector((0, 0, 0.05)), "stone_jet", parent=root, bevel=0.01)
        for sx in (-1, 1):
            base = g + Vector((sx * 0.5, 0.25, 0.1))
            k.cylinder("rack_post", 0.035, 0.9, base, "iron_black", segs=10, parent=root)
            coil = [base + Vector((0.065 * math.cos(u), 0.065 * math.sin(u), 0.85 * u / (2 * math.pi * 3)))
                    for u in [2 * math.pi * 3 * i / 48 for i in range(49)]]
            _chain(k, root, coil, 0.012, 0.03, "silver_satin", "rack_serpent")
            _ball(k, root, coil[-1] + Vector((0, 0, 0.04)), 0.045, "silver_satin", subdiv=1)
        k.beam("rack_bar", g + Vector((-0.5, 0.25, 0.92)), g + Vector((0.5, 0.25, 0.92)), (0.05, 0.05), "silver",
               parent=root)
        lean(g + Vector((-0.3, -0.05, 0.1)), (0, 0.33, 1), 6, 4, 0.2)
    elif level == 7:                                 # a cradle of two great jawbones, harpoons laid across
        for dy in (-0.45, 0.45):
            pts = _curve3([(-0.75, dy, 0.02), (-0.4, dy, 0.2), (0.1, dy * 1.1, 0.24), (0.6, dy * 1.15, 0.12),
                           (0.85, dy * 1.2, 0.0)], 10)
            _chain(k, root, [g + p for p in pts], 0.07, 0.03, "silver_satin", "cradle_jaw")
        for i in range(3):
            par = k.empty("spare", g + Vector((-0.12 + 0.12 * i, -0.85, 0.3)), parent=root)
            build_harpoon(k, par, 7, 0.0, 1.7)
    else:                                            # a lacquered case of silver-headed harpoons
        k.box("case", (1.75, 0.55, 0.28), g + Vector((0, 0, 0.14)), "timber_varnish", parent=root, bevel=0.015)
        k.box("case_trim", (1.79, 0.59, 0.03), g + Vector((0, 0, 0.29)), "silver", parent=root, bevel=0.005)
        for i in range(3):
            par = k.empty("spare", g + Vector((-0.76, -0.14 + 0.14 * i, 0.33)), parent=root)
            par.rotation_euler = (0, 0, -math.pi / 2)
            build_harpoon(k, par, 5, 0.0, 1.5)


# -- round and animation -----------------------------------------------------------------------------
def build_round(k, parent, level):
    """The flying harpoon of this level, centred on `parent`, pointing along +Y."""
    build_harpoon(k, parent, level, -0.85, 1.7)


def key_fire_animation(scene):
    prefs = bpy.context.preferences.edit
    old = prefs.keyframe_new_interpolation_type
    prefs.keyframe_new_interpolation_type = "CONSTANT"
    for f in range(FIRE_FRAMES + 1):
        set_fire_frame(f)
        _RIG["recoil"].keyframe_insert("location", frame=f)
        for o in [_RIG["harpoon"]] + _RIG["forerunner"]:
            o.keyframe_insert("scale", frame=f)
    prefs.keyframe_new_interpolation_type = old
    scene.frame_set(0)


def set_fire_frame(f, scene=None):
    """The gun recoils along its bore; the harpoon and the forerunner leave at the release frame
    (the game draws the flying harpoon and the line) and a new one is in at the last frame."""
    if scene is not None and _RIG["recoil"].animation_data is not None:
        scene.frame_set(f)
    else:
        dy, there = (0.0, True) if f == 0 else FIRE[f - 1]
        _RIG["recoil"].location = (0, dy, 0)
        sc = (1, 1, 1) if there else (0.001, 0.001, 0.001)
        for o in [_RIG["harpoon"]] + _RIG["forerunner"]:
            o.scale = sc
    bpy.context.view_layer.update()
