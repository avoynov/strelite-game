"""Counterweight trebuchet (bg: „Требушет“): the heavy, slow siege engine.

Built at real size for the game: frame 6.3 m long and 2.4 m wide on a turntable,
throwing arm 6.8 m (long end 5.2 m, short end 1.6 m) on an axle 4.3 m up, cocked
with the long end latched at the back and the sling laid forward in its trough.
The whole machine turns on the turntable to aim; front is local +Y.

The levels keep the silhouette and change the machine itself, and what it throws:
  1  rough-hewn timber, rope lashings, a plank box of field stones; throws a field stone
  2  tarred timber with forged iron bands, the stone box strapped with iron; an iron-bound stone
  3  dark oak under heavy iron straps and bolts, an iron-hooped chest; a cast-iron ball
  4  frame sheathed in blackened iron plate with bronze fittings, riveted iron counterweight,
     chain sling; a spiked iron ball
  5  polished silver frame with gold fittings, a cast silver counterweight; a silver orb banded in gold

Returns (root, turret). `turret` (the whole machine) rotates around Z to aim.

Firing animation: set_fire_frame(f) poses the built machine for frame f of FIRE (1-based;
frame 0 is the cocked machine of the aim sprites). The arm swings on its axle, the
counterweight hangs plumb from its pin, the sling whips round and lets the round go at
RELEASE_FRAME, the arm rocks to a stop, then the crew winches it back down (from
RELOAD_FROM on) and a new round is laid in the pouch on the last frame. Call it only
after materials_photoreal.stamp(), which must see the machine cocked.
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector

from .. import materials_photoreal as mp
from ..geo import Kit

LEVELS = (1, 2, 3, 4, 5, 6, 7)
FRAME_M = 14.0
TARGET_Z = 2.2
SPRITE_FRAME_M = 16.0
SWEEP_M = 4.15           # rear corners of the frame turn inside this radius
FOOTPRINT_M = 5.6        # 3x3 tiles of 4 m
PLATFORM_Z = 0.2         # top of the turntable
PIVOT = Vector((0.0, 0.0, 4.3))
LONG, SHORT = 5.2, 1.6
COCK = math.radians(45)  # long arm points back and down by this much
POUCH = Vector((0.0, -1.15, 0.56))     # pouch at rest, in the trough (turret space)

# Sprite frame: 18 m wide, 18 m tall, the tower's ground point 5 m above the bottom edge,
# so the sling at the top of its swing stays inside.
SPRITE_WH_M = (18.0, 18.0)
ANCHOR_FROM_BOTTOM_M = 5.0

# Firing animation, key poses: arm angle theta (deg; the long end points along
# (0, -cos, -sin), 45 = cocked), sling angle alpha (deg, absolute; 0 = forward, 90 = up),
# round still in the pouch, winch rope hooked on.
FIRE_KEYS = [
    (30, -20, True, False),      # latch tripped, the pouch slides back along the trough
    (10, -80, True, False),
    (-15, -130, True, False),
    (-45, -170, True, False),
    (-70, 150, True, False),
    (-90, 75, False, False),     # release: the round leaves the pouch here
    (-110, 40, False, False),
    (-125, 0, False, False),
    (-132, -40, False, False),   # arm at the end of its throw
    (-122, -70, False, False),
    (-112, -85, False, False),   # rocked back, at rest
    (-80, -90, False, True),     # crew hooks the winch rope and hauls the arm down
    (-35, -90, False, True),
    (0, -90, False, True),
    (25, -90, False, True),
    (40, 0, True, True),         # nearly cocked, a new round in the pouch
]
# In-between frames per gap between key poses (user 2026-12-05: smooth, natural pace).
# The throw is fast and blurred: 2 per gap. The arm rocking to rest: 3. The winch: one
# frame for about every 6.5 degrees of arm, so the haul reads as a steady pull.
FIRE_STEPS = [2, 2, 2, 2, 2, 2, 2, 2, 3, 3, 5, 7, 5, 4, 2]


def _unwrap(keys):
    """Sling angles made continuous (it whips all the way round) so in-betweens turn the short way."""
    out, prev = [], None
    for th, al, *rest in keys:
        if prev is not None:
            al = prev + (al - prev + 180) % 360 - 180
        prev = al
        out.append((th, al, *rest))
    return out


def _fire_rows(keys, steps):
    """Key poses with linear in-betweens. A round stays in the pouch only while both keys
    hold one; the rope is on for every in-between leading to a key that has it (the crew
    hauls the arm toward that key)."""
    keys = _unwrap(keys)
    rows, marks = [keys[0]], [1]
    for (k0, k1, n) in zip(keys, keys[1:], steps):
        for i in range(1, n + 1):
            t = i / n
            th = k0[0] + (k1[0] - k0[0]) * t
            al = k0[1] + (k1[1] - k0[1]) * t
            flags = k1[2:] if i == n else (k0[2] and k1[2], k1[3])
            rows.append((th, al, *flags))
        marks.append(len(rows))
    return rows, marks


FIRE, _KEY_FRAME = _fire_rows(FIRE_KEYS, FIRE_STEPS)
FIRE_FRAMES = len(FIRE)
RELEASE_FRAME = _KEY_FRAME[5]
RELOAD_FROM = _KEY_FRAME[11]
FIRE_FPS = 24
# The throw has twice the frames it had at 16, so a full-frame shutter keeps the same streak
# per frame as the old half-frame one (user 2026-12-05: keep the motion blur).
MOTION_BLUR_SHUTTER = 1.0
_RIG = {}

STYLE = {
    1: dict(wood="timber_raw", arm="timber_raw", fit="iron_forged", rope="hemp", cable="hemp",
            plat="timber_raw", rim=None, bolt=None, band_w=0.09),
    2: dict(wood="timber_tarred", arm="timber_tarred", fit="iron_forged", rope="hemp", cable="hemp",
            plat="timber_tarred", rim="iron_forged", bolt=None, band_w=0.09),
    3: dict(wood="timber_oak", arm="timber_oak", fit="iron_black", rope="hemp", cable="hemp",
            plat="timber_oak", rim="iron_black", bolt="iron_black", band_w=0.16),
    4: dict(wood="iron_black", arm="timber_oak", fit="bronze_old", rope="hemp", cable="iron_forged",
            plat="timber_oak", rim="bronze_old", bolt="bronze_old", band_w=0.14),
    5: dict(wood="silver_satin", arm="silver_satin", fit="gold_trim", rope="steel_cable",
            cable="steel_cable", plat="timber_oak", rim="silver", bolt="gold_trim", band_w=0.12),
    # 6-7 (SOP 7a, legend: the giants): black stone and silver; 7 is built from a giant's bones
    6: dict(wood="stone_jet", arm="iron_black", fit="silver", rope="steel_cable", cable="steel_cable",
            plat="stone_jet", rim="silver", bolt="silver", band_w=0.12),
    7: dict(wood="stone_jet", arm="iron_black", fit="gold_trim", rope="steel_cable", cable="steel_cable",
            plat="stone_jet", rim="gold_trim", bolt="gold_trim", band_w=0.12),
}
# 7 is richer (user 2026-12-01): lacquered bone, obsidian for the black stone, platinum for silver
RICH = {"silver_satin": "b67_bone_pearl", "stone_jet": "obsidian", "silver": "gold_trim"}


def build(style, level=1):
    k = Kit(style)
    if level == 7:
        k.remap = dict(RICH)
    s = STYLE[level]
    root = k.empty("trebuchet")
    _platform(k, root, level, s)
    _ammo_pile(k, root, level, s)
    if level >= 6:
        _ground_bones(k, root, level)
    turret = k.empty("turret", (0, 0, PLATFORM_Z), parent=root)
    turret["node"] = "turret"
    mp.set_reference(turret)
    if level == 7:
        _frame_bones(k, turret, s)
    else:
        _frame(k, turret, level, s)
    _traverse(k, turret, level, s)
    if level >= 6:
        _arm_giant(k, turret, level, s)
    else:
        _arm(k, turret, level, s)
    if level > 1:                                        # level 1: no winding wheels (user 2026-11-22)
        _windlass(k, turret, level, s)
    if level >= 6:
        _treadwheels(k, turret, level, s)
    th, al = FIRE[RELEASE_FRAME - 1][:2]
    tip, pouch = _sling_pose(th, al)
    m = k.empty("muzzle", pouch, parent=turret)              # where the round leaves the sling
    m["marker"] = "muzzle"
    _rig(k, turret)
    return root, turret


# -- firing animation -----------------------------------------------------------------------
def _pv():
    return PIVOT - Vector((0, 0, PLATFORM_Z))


def _long_dir(theta_deg):
    t = math.radians(theta_deg)
    return Vector((0, -math.cos(t), -math.sin(t)))


TIP0 = PIVOT - Vector((0, 0, PLATFORM_Z)) + Vector((0, -math.cos(COCK), -math.sin(COCK))) * LONG
END0 = PIVOT - Vector((0, 0, PLATFORM_Z)) - Vector((0, -math.cos(COCK), -math.sin(COCK))) * SHORT
SLING_LEN = (POUCH - TIP0).length
ALPHA0 = math.atan2(POUCH.z - TIP0.z, POUCH.y - TIP0.y)


def _sling_pose(theta, alpha):
    """Arm tip and pouch (turret space) for arm angle theta and wanted sling angle alpha
    (degrees); a pouch that would go below its rest height slides along the trough instead."""
    tip = _pv() + _long_dir(theta) * LONG
    a = math.radians(alpha)
    if tip.z + SLING_LEN * math.sin(a) < POUCH.z:
        sn = max(-1.0, min(1.0, (POUCH.z - tip.z) / SLING_LEN))
        a = math.atan2(sn, math.copysign(math.sqrt(1 - sn * sn), math.cos(a)))
    return tip, tip + Vector((0, math.cos(a), math.sin(a))) * SLING_LEN


def _rig(k, t):
    """Hang the moving parts on three pivots: arm (axle), counterweight (its pin, under the
    arm) and sling (arm tip). Parts keep their place; only the pivots move later."""
    bpy.context.view_layer.update()
    arm = k.empty("arm_pivot", _pv(), parent=t)
    cw = k.empty("cw_pivot", END0 - _pv(), parent=arm)
    sling = k.empty("sling_pivot", TIP0, parent=t)
    bpy.context.view_layer.update()
    for o in list(t.children):
        role = o.get("rig")
        target = {"arm": arm, "cw": cw, "sling": sling}.get(role)
        if target is not None:
            mw = o.matrix_world.copy()
            o.parent = target
            o.matrix_world = mw
    _RIG.update(arm=arm, cw=cw, sling=sling, turret=t)


def _pose_values():
    """Per frame 0..FIRE_FRAMES: arm angle, sling root and sling angle, with the sling angle
    unwrapped so that it turns continuously (it whips all the way round)."""
    out, prev = [], None
    rows = [(45, math.degrees(ALPHA0), True, True)] + FIRE
    for theta, alpha, loaded, winch in rows:
        beta = math.radians(theta) - COCK
        tip, pouch = _sling_pose(theta, alpha)
        d = pouch - tip
        sa = math.atan2(d.z, d.y) - ALPHA0
        if prev is not None:
            sa = prev + (sa - prev + math.pi) % (2 * math.pi) - math.pi
        prev = sa
        out.append((beta, tip, sa, loaded, winch))
    return out


def key_fire_animation(scene):
    """Keyframe the pivots at scene frames 0..FIRE_FRAMES (linear), so Cycles can blur the
    motion of the fast frames. Frame 0 is the cocked pose."""
    prefs = bpy.context.preferences.edit
    old = prefs.keyframe_new_interpolation_type
    prefs.keyframe_new_interpolation_type = "LINEAR"
    for f, (beta, tip, sa, _, _) in enumerate(_pose_values()):
        _RIG["arm"].rotation_euler = (beta, 0, 0)
        _RIG["cw"].rotation_euler = (-beta, 0, 0)
        _RIG["sling"].location = tip
        _RIG["sling"].rotation_euler = (sa, 0, 0)
        for o, path in ((_RIG["arm"], "rotation_euler"), (_RIG["cw"], "rotation_euler"),
                        (_RIG["sling"], "rotation_euler"), (_RIG["sling"], "location")):
            o.keyframe_insert(path, frame=f)
    prefs.keyframe_new_interpolation_type = old
    scene.frame_set(0)


def set_fire_frame(f, scene=None):
    """Pose the machine for animation frame f (0 = cocked, 1..FIRE_FRAMES)."""
    beta, tip, sa, loaded, winch = _pose_values()[f]
    if scene is not None and _RIG["arm"].animation_data is not None:
        scene.frame_set(f)
    else:
        _RIG["arm"].rotation_euler = (beta, 0, 0)
        _RIG["cw"].rotation_euler = (-beta, 0, 0)
        _RIG["sling"].location = tip
        _RIG["sling"].rotation_euler = (sa, 0, 0)
    stack = [_RIG["turret"]]
    while stack:
        o = stack.pop()
        stack.extend(o.children)
        if o.get("rig") == "round":
            o.hide_render = not loaded
        if o.name.startswith("winch_rope"):
            o.hide_render = not winch
    bpy.context.view_layer.update()


def _tag(before, role):
    for o in set(bpy.data.objects) - before:
        o["rig"] = role


def ground(level):
    from ..terrain import Patch
    return Patch(r_solid=FOOTPRINT_M, r_out=FOOTPRINT_M + 0.7, r_bare=4.2, seed=37, ragged=0.5)


# -- helpers -----------------------------------------------------------------------------
def _beam(k, t, name, p0, p1, sec, mat):
    return k.beam(name, p0, p1, sec, mat, parent=t, bevel=0.012)


def _band(k, t, p, d, sec, level, s, width=None):
    """What holds a joint together: rope lashing (1), forged iron band with bolts (2),
    heavier straps (3, 4), gold collar (5). d = direction of the member, sec = its section."""
    width = width or s["band_w"]
    d = Vector(d).normalized()
    p = Vector(p)
    if level == 1:
        rot = d.to_track_quat("Z", "Y").to_euler()
        r = max(sec) * 0.62
        for i in range(3):
            k.torus("lashing", r, 0.018, p + d * (i - 1) * 0.04, s["rope"], rot=rot, parent=t,
                    segs=20, tube_segs=6)
        return
    k.beam("band", p - d * width / 2, p + d * width / 2, (sec[0] + 0.03, sec[1] + 0.03), s["fit"],
           parent=t, bevel=0.004)
    if s["bolt"]:
        side = d.cross(Vector((0, 0, 1)))
        if side.length < 0.1:
            side = Vector((1, 0, 0))
        side.normalize()
        for sg in (-1, 1):
            q = p + side * sg * (sec[0] / 2 + 0.016)
            k.cylinder("bolt", 0.026, 0.02, q, s["bolt"], segs=6,
                       rot=(side * sg).to_track_quat("Z", "Y").to_euler(), parent=t, bevel=False,
                       smooth=False)


def _rock(k, parent, loc, r, seed, rounded=False, mat="stone"):
    rnd = random.Random(seed)
    me = bpy.data.meshes.new("rock")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3 if rounded else 2, radius=r)
    if rounded:     # a picked, roughly dressed throwing stone
        sx, sy, sz, jit = rnd.uniform(0.95, 1.1), rnd.uniform(0.9, 1.05), rnd.uniform(0.82, 0.95), 0.07
    else:
        sx, sy, sz, jit = rnd.uniform(0.8, 1.2), rnd.uniform(0.75, 1.1), rnd.uniform(0.6, 0.9), 0.12
    lumps = [(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized(), rnd.uniform(-0.2, 0.1))
             for _ in range(9)] if rounded else []
    for v in bm.verts:
        j = 1 + rnd.uniform(-jit, jit) * (0.4 if rounded else 1.0)
        n = v.co.normalized()
        for d, h in lumps:                 # broad flats and bulges instead of facets
            j += h * max(0.0, n.dot(d)) ** 4
        v.co.x *= sx * j
        v.co.y *= sy * j
        v.co.z *= sz * j
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("rock", me)
    o.location = loc
    o.rotation_euler = (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), rnd.uniform(0, 6.3))
    return k._finish(o, mat, bevel=False, parent=parent)


def ground_spot(r, turn_deg):
    """A point on the ground r metres out, toward the camera turned by turn_deg (so ground
    props sit in front of the machine on screen, where they are seen)."""
    from ..scene import camera_vectors
    _, back, right = camera_vectors()
    b = Vector((back.x, back.y, 0)).normalized()
    rr = Vector((right.x, right.y, 0)).normalized()
    a = math.radians(turn_deg)
    return (b * math.cos(a) + rr * math.sin(a)) * r


def _ammo_pile(k, root, level, s):
    """Spare rounds stacked on the ground beside the machine: three below, one on top, on a
    plank pallet from level 2."""
    c = ground_spot(4.75, -38)
    if level >= 6:
        return _ammo_myth(k, root, level, s, c)
    r = PROJ_R
    z0 = 0.0
    if level >= 2:
        for i in range(4):
            k.beam("pallet", c + Vector((-0.75, -0.5 + i * 0.33, 0.05)), c + Vector((0.75, -0.5 + i * 0.33, 0.05)),
                   (0.3, 0.07), s["plat"], parent=root, bevel=0.006)
        z0 = 0.09
    pts = [Vector((-0.33, -0.2, 0)), Vector((0.33, -0.2, 0)), Vector((0.0, 0.37, 0))]
    for i, p in enumerate(pts):
        _projectile(k, root, c + p + Vector((0, 0, z0 + r)), r, level, seed=10 + i)
    _projectile(k, root, c + Vector((0, -0.01, z0 + r + 0.48)), r, level, seed=20)


# -- static turntable ----------------------------------------------------------------------
def _platform(k, root, level, s):
    if level >= 6:
        return _platform_myth(k, root, level, s)
    R = 2.35
    n = 16
    for i in range(n):                                   # planks across the disc, ends cut round
        _plank(k, root, R, -R + i * 2 * R / n + 0.008, -R + (i + 1) * 2 * R / n - 0.008, s["plat"])
    if s["rim"]:
        k.torus("rim", R, 0.06, (0, 0, PLATFORM_Z * 0.55), s["rim"], parent=root, segs=64, tube_segs=8)
    k.cylinder("pivot", 0.22, 0.08, (0, 0, PLATFORM_Z), s["rim"] or "iron_forged", segs=20, parent=root)
    if level >= 3:                                       # rack teeth round the rim for the traverse pinion
        m = s["rim"]
        for i in range(72):
            a = 2 * math.pi * i / 72
            d = Vector((math.cos(a), math.sin(a), 0))
            k.box("rack_tooth", (0.08, 0.06, 0.1), d * (R + 0.08) + Vector((0, 0, PLATFORM_Z * 0.55)), m,
                  rot=(0, 0, a), parent=root, bevel=False)
    if level >= 4:                                       # ring rail for the rear wheels
        RR = math.hypot(1.05, 3.8)
        k.torus("rail", RR, 0.045, (0, 0, 0.08), "iron_forged" if level == 4 else "steel_worn", parent=root,
                segs=128, tube_segs=6)
        for i in range(40):
            a = 2 * math.pi * i / 40
            d = Vector((math.cos(a), math.sin(a), 0))
            k.box("sleeper", (0.45, 0.14, 0.06), d * RR + Vector((0, 0, 0.03)), "timber_oak", rot=(0, 0, a),
                  parent=root, bevel=0.004)


def _plank(k, root, R, y0, y1, mat, m=5):
    """One floor plank between y0 and y1 whose ends follow the platform circle. Built with its
    length along local Z (the timber grain) and turned so that runs along world X."""
    from mathutils import Matrix
    ys = [y0 + (y1 - y0) * j / (m - 1) for j in range(m)]
    half = [math.sqrt(max(R * R - y * y, 0.0004)) for y in ys]
    outline = [(y, h) for y, h in zip(ys, half)] + [(y, -h) for y, h in zip(reversed(ys), reversed(half))]
    t = PLATFORM_Z
    verts = [(u, v, w) for v in (-t / 2, t / 2) for (u, w) in outline]
    n = len(outline)
    faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    obj = k.mesh("plank", verts, faces)
    obj.rotation_euler = Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))).to_euler()
    obj.location = (0, 0, t / 2)
    return k._finish(obj, mat, bevel=0.01, parent=root)


# -- traverse: a new kind of mechanism per level ---------------------------------------------
def _traverse(k, t, level, s):
    """How the crew turns the machine: pushed on the platform (1), rollers under the tail (2),
    a pinion with capstan bars on the rim rack (3), flanged wheels on a ring rail (4), a small
    steam engine driving the pinion (5)."""
    if level < 2:
        return
    W = s["wood"]
    zg = -PLATFORM_Z                                     # the ground, in the turret's frame
    for sx in (-1, 1):                                   # tail wheels under the rear of the sills
        x, y = sx * 1.05, -3.8
        r = 0.17
        c = Vector((x, y, zg + r))
        if level < 4:
            k.cylinder("tail_roller", r, 0.26, c - Vector((0.13, 0, 0)), W if level == 2 else s["fit"], segs=18,
                       rot=(0, math.pi / 2, 0), parent=t)
        else:                                            # flanged rail wheel
            k.cylinder("rail_wheel", r, 0.12, c - Vector((0.06, 0, 0)), s["fit"], segs=24,
                       rot=(0, math.pi / 2, 0), parent=t)
            k.cylinder("wheel_flange", r + 0.04, 0.025, c - Vector((0.08, 0, 0)), s["fit"], segs=24,
                       rot=(0, math.pi / 2, 0), parent=t)
        for dx in (-0.17, 0.17):
            _beam(k, t, "roller_cheek", (x + dx, y, 0.02), (x + dx, y, c.z), (0.05, 0.22), s["fit"] if level > 2 else W)
    if level >= 3:                                       # pinion on the rim rack, turned by capstan bars
        R = 2.35
        c = Vector((R + 0.27, 0.0, 0.0))
        _beam(k, t, "pinion_arm", (2.2, 0, 0.18), (c.x, 0, 0.18), (0.2, 0.2), W)
        k.cylinder("pinion", 0.18, 0.12, c + Vector((0, 0, -0.1)), s["fit"], segs=12, parent=t)
        for i in range(10):
            a = 2 * math.pi * i / 10
            d = Vector((math.cos(a), math.sin(a), 0))
            k.box("pinion_tooth", (0.08, 0.06, 0.12), c + d * 0.2 + Vector((0, 0, -0.04)), s["fit"], rot=(0, 0, a),
                  parent=t, bevel=False)
        k.tube("capstan", c + Vector((0, 0, 0.2)), c + Vector((0, 0, 0.95)), 0.08, W, parent=t, segs=12)
        if level < 5:
            for i in range(4):
                a = math.pi / 4 + i * math.pi / 2
                d = Vector((math.cos(a), math.sin(a), 0))
                k.tube("capstan_bar", c + Vector((0, 0, 0.82)), c + Vector((0, 0, 0.82)) + d * 0.8, 0.035, W,
                       parent=t, segs=8, bevel=False)
        else:                                            # a small steam engine turns it
            b = Vector((c.x + 0.05, -0.85, 0.2))
            bm = "bronze_old" if level == 5 else "iron_black"
            gm = "gold_trim" if level == 5 else "silver"
            k.cylinder("boiler", 0.3, 1.0, b, bm, segs=28, parent=t)
            k.cylinder("boiler_top", 0.3, 0.22, b + Vector((0, 0, 1.0)), bm, segs=28, radius_top=0.08,
                       parent=t)
            k.tube("chimney", b + Vector((0, 0, 1.2)), b + Vector((0, 0, 1.75)), 0.06, "iron_black", parent=t,
                   segs=12)
            for z in (0.2, 0.5, 0.8):
                k.torus("boiler_band", 0.305, 0.015, b + Vector((0, 0, z)), gm, parent=t, segs=28,
                        tube_segs=5)
            g = b + Vector((0, 0.3, 0.7))
            k.cylinder("gauge", 0.09, 0.03, g, gm, segs=20, rot=(-math.pi / 2, 0, 0), parent=t)
            k.cylinder("gauge_face", 0.075, 0.01, g + Vector((0, 0.03, 0)), "paint_white", segs=20,
                       rot=(-math.pi / 2, 0, 0), parent=t, bevel=False)
            k.tube("steam_pipe", b + Vector((0, 0.25, 0.95)), c + Vector((0, -0.12, 0.6)), 0.035, bm,
                   parent=t, segs=8)
            k.cylinder("piston", 0.1, 0.45, c + Vector((0, -0.12, 0.25)), "silver", segs=16, parent=t)
            k.box("firebox_door", (0.02, 0.24, 0.2), b + Vector((0.3, 0, 0.18)), "iron_black", parent=t, bevel=0.004)


# -- rotating frame ------------------------------------------------------------------------
def _frame(k, t, level, s):
    W = s["wood"]
    z = 0.16
    sill = (0.3, 0.3)
    for sx in (-1, 1):
        x = sx * 1.05
        _beam(k, t, "sill", (x, -3.95, z), (x, 2.45, z), sill, W)
        top = Vector((x, 0, PIVOT.z + 0.25))
        _beam(k, t, "post", (x, 0, z + 0.15), top, (0.3, 0.3), W)
        for y0 in ((2.15, -2.25) if level > 1 else (-2.25,)):   # A-frame struts (level 1: rear only)
            a, b = Vector((x, y0, z + 0.15)), Vector((x, math.copysign(0.14, y0), PIVOT.z - 0.15))
            _beam(k, t, "strut", a, b, (0.24, 0.24), W)
            _band(k, t, a.lerp(b, 0.06), b - a, (0.24, 0.24), level, s)
            _band(k, t, a.lerp(b, 0.93), b - a, (0.24, 0.24), level, s)
        if level == 1:                                       # prototype: few legs, no braces or props (user 2026-11-22)
            continue
        for y0 in (1.3, -1.35):                              # X-bracing in the side frame
            a, b = Vector((x, y0, z + 0.2)), Vector((x, 0.0, 2.2))
            _beam(k, t, "brace", a, b, (0.16, 0.16), W)
        # outrigger and its raking prop
        o0, o1 = Vector((sx * 2.2, 0, z - 0.02)), Vector((sx * 1.2, 0, 2.55))
        _beam(k, t, "prop", o0 + Vector((0, 0, 0.12)), o1, (0.2, 0.2), W)
        _band(k, t, o0.lerp(o1, 0.85), o1 - o0, (0.2, 0.2), level, s)
        _band(k, t, (x, 0, PIVOT.z - 0.55), (0, 0, 1), (0.3, 0.3), level, s)
        _band(k, t, (x, 0, z + 0.45), (0, 0, 1), (0.3, 0.3), level, s)
        k.box("post_cap", (0.36, 0.36, 0.08), (x, 0, PIVOT.z + 0.29), s["fit"] if level > 1 else W, parent=t,
              bevel=0.01)
    if level > 1:
        _beam(k, t, "outrigger", (-2.25, 0, z - 0.02), (2.25, 0, z - 0.02), (0.24, 0.24), W)
    else:                                                    # level 1: the post caps the band would have given
        for sx in (-1, 1):
            k.box("post_cap", (0.36, 0.36, 0.08), (sx * 1.05, 0, PIVOT.z + 0.29), W, parent=t, bevel=0.01)
    for y in ((2.3, -2.5, -3.8) if level > 1 else (2.3, -3.8)):
        _beam(k, t, "tie", (-1.25, y, z + 0.02), (1.25, y, z + 0.02), (0.26, 0.26), W)
    for sx in (-1, 1):
        for y in (2.3, -2.5, -3.8):
            if level > 1:
                _band(k, t, (sx * 1.05, y, z), (0, 1, 0), (0.3, 0.3), level, s, width=0.34)
    # axle through both posts
    k.tube("axle", (-1.42, 0, PIVOT.z), (1.42, 0, PIVOT.z), 0.11, s["fit"] if level > 1 else W, parent=t,
           segs=20)
    for sx in (-1, 1):
        k.cylinder("axle_cap", 0.16, 0.06, (sx * 1.4, 0, PIVOT.z), s["fit"] if level > 1 else "iron_forged",
                   segs=18, rot=(0, sx * math.pi / 2, 0), parent=t)
    # trough for the sling and the latch that holds the cocked arm
    _beam(k, t, "trough", (0, -3.7, z + 0.2), (0, -0.2, z + 0.2), (0.75, 0.05), W)
    for sx in (-1, 1):
        _beam(k, t, "trough_side", (sx * 0.38, -3.7, z + 0.27), (sx * 0.38, -0.2, z + 0.27), (0.04, 0.16), W)
    k.box("latch_block", (0.5, 0.3, 0.35), (0, -3.82, z + 0.32), W, parent=t, bevel=0.012)
    k.tube("latch_pin", (0, -3.9, z + 0.6), (0, -3.6, z + 0.65), 0.035, s["fit"] if level > 1 else "iron_forged",
           parent=t, segs=10)


def _arm(k, t, level, s):
    W = s["arm"]
    before = set(bpy.data.objects)
    back = Vector((0, -math.cos(COCK), -math.sin(COCK)))
    pv = PIVOT - Vector((0, 0, PLATFORM_Z))
    tip, end = pv + back * LONG, pv - back * SHORT
    _beam(k, t, "arm", end, tip, (0.34, 0.42), W)
    # hub around the axle, bands along the arm
    k.box("hub", (0.5, 0.62, 0.62), pv, s["fit"] if level > 1 else W, rot=(COCK, 0, 0), parent=t,
          bevel=0.02)
    for f in (0.25, 0.5, 0.75, 0.92):
        _band(k, t, pv.lerp(tip, f), tip - pv, (0.3 - 0.1 * f, 0.38 - 0.12 * f), level, s)
    _band(k, t, pv.lerp(end, 0.7), end - pv, (0.34, 0.42), level, s)
    k.box("tip_cap", (0.24, 0.3, 0.26), tip + back * 0.05, s["fit"] if level > 1 else "iron_forged",
          rot=(COCK, 0, 0), parent=t, bevel=0.01)
    # counterweight hangs from a hinge pin at the short end
    k.tube("cw_pin", end + Vector((-0.42, 0, 0)), end + Vector((0.42, 0, 0)), 0.06, s["fit"] if level > 1 else
           "iron_forged", parent=t, segs=12)
    _tag(before, "arm")
    before = set(bpy.data.objects)
    box_top = end.z - 0.5
    for sx in (-1, 1):
        mat = s["fit"] if level > 1 else s["rope"]
        k.beam("hanger", end + Vector((sx * 0.36, 0, 0)), Vector((sx * 0.55, end.y, box_top)), (0.07, 0.03) if level > 1 else (0.05, 0.05), mat, parent=t, bevel=False)
    c = Vector((0, end.y, box_top - 0.55))
    if level == 1:                                           # a leather sack with a stone in it (user 2026-11-22)
        _sack(k, t, Vector((0, end.y, box_top - 0.1)), s)
    elif level == 2:                                         # a clearly smaller strapped box
        _stone_box(k, t, c + Vector((0, 0, 0.2)), s, strapped=True, scale=0.68)
    elif level <= 4:
        _iron_chest(k, t, c, s)
    else:
        _silver_weight(k, t, c, s)
    _tag(before, "cw")
    before = set(bpy.data.objects)
    # sling: two lines from the arm tip forward along the trough to the pouch and its round
    pouch = POUCH
    for sx in (-1, 1):
        k.tube("sling", TIP0 + Vector((sx * 0.08, 0, 0)), pouch + Vector((sx * 0.3, 0, 0.04)),
               0.016 if level < 4 else 0.013, s["cable"], parent=t, segs=8, bevel=False)
    if level >= 4:
        for i in range(10):                                  # chain links on the metal sling
            p = TIP0.lerp(pouch, 0.12 + i * 0.07) + Vector((0.08, 0, 0.01))
            k.torus("link", 0.035, 0.008, p, s["cable"], rot=(0, math.pi / 2 * (i % 2), math.pi / 2),
                    parent=t, segs=10, tube_segs=5)
    po = k.lathe("pouch", [(-0.4, 0.0), (-0.36, 0.16), (-0.14, 0.3), (0.14, 0.3), (0.36, 0.16), (0.4, 0.0)],
                 "leather", segs=20, loc=pouch, parent=t)
    po.scale = (1.0, 1.0, 0.45)
    _tag(before, "sling")
    before = set(bpy.data.objects)
    _projectile(k, t, pouch + Vector((0, 0, 0.3)), PROJ_R, level, seed=1)
    _tag(before, "round")
    # spare rounds in a cradle at the front of the frame, where the camera sees them
    for sx in (-1, 1):
        k.beam("cradle", (sx * 0.85, 1.25, 0.32), (sx * 0.85, 1.95, 0.32), (0.16, 0.14), s["wood"], parent=t,
               bevel=0.01)
    for i, sx in enumerate((-0.42, 0.42)):
        _projectile(k, t, Vector((sx, 1.6, 0.39 + PROJ_R)), PROJ_R, level, seed=2 + i)


PROJ_R = 0.3     # radius of the round, m (larger than history so it reads at game zoom)


def _ball(k, parent, loc, r, mat, subdiv=3):
    me = bpy.data.meshes.new("ball")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=r)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("ball", me)
    o.location = loc
    return k._finish(o, mat, bevel=False, parent=parent)


def _projectile(k, t, c, r, level, seed):
    """What the machine throws: stone, iron-bound stone, cast-iron ball, spiked iron ball,
    silver orb banded in gold; 6 a boulder of black stone bound in silver, 7 the same bound with
    bands of glowing souls."""
    c = Vector(c)
    if level >= 6:
        _boulder(k, t, c, r, level, seed)
        return
    if level <= 2:
        _rock(k, t, c, r * 1.02, seed=40 + seed + level * 7, rounded=True)
        if level == 2:                                       # two crossed iron straps
            for a in (0.0, math.pi / 2):
                k.torus("strap", r * 0.9, 0.032, c, "iron_forged", rot=(math.pi / 2, 0, a), parent=t, segs=24,
                        tube_segs=6)
        return
    if level == 3:
        _ball(k, t, c, r, "iron_forged")
        k.torus("lug", 0.06, 0.016, c + Vector((0, 0, r + 0.04)), "iron_forged", rot=(math.pi / 2, 0, 0),
                parent=t, segs=12, tube_segs=5)
        return
    if level == 4:
        _ball(k, t, c, r * 0.92, "iron_black")
        k.torus("band", r * 0.92, 0.035, c, "bronze_old", parent=t, segs=28, tube_segs=6)
        rnd = random.Random(seed)
        for i in range(14):                                  # spikes, evenly spread on the sphere
            zf = 1 - 2 * (i + 0.5) / 14
            a = i * 2.39996 + rnd.uniform(-0.1, 0.1)
            d = Vector((math.sqrt(1 - zf * zf) * math.cos(a), math.sqrt(1 - zf * zf) * math.sin(a), zf))
            k.cylinder("spike", 0.055, 0.2, c + d * (r * 0.92 + 0.08), "iron_forged", segs=8, radius_top=0.004,
                       rot=d.to_track_quat("Z", "Y").to_euler(), parent=t, bevel=False)
        return
    _ball(k, t, c, r * 0.95, "silver_satin")
    for a in (0.0, math.pi / 2):
        k.torus("band", r * 0.96, 0.03, c, "gold_trim", rot=(math.pi / 2, 0, a), parent=t, segs=28, tube_segs=6)
    k.torus("band", r * 0.96, 0.03, c, "gold_trim", parent=t, segs=28, tube_segs=6)


def _sack(k, t, top, s):
    """Level 1 counterweight: a leather sack tied at the neck, a big field stone bulging inside."""
    h = 0.95
    prof = [(-h, 0.0), (-h, 0.22), (-h + 0.08, 0.4), (-h + 0.3, 0.47), (-0.3, 0.42), (-0.12, 0.2),
            (-0.04, 0.11), (0.0, 0.14), (0.04, 0.0)]
    bag = k.lathe("cw_sack", [(z, r) for z, r in prof], "leather", segs=24, loc=top, rot=(math.pi / 2, 0, 0),
                  parent=t)
    bag.scale = (1.0, 0.92, 1.0)
    k.torus("cw_sack_tie", 0.12, 0.025, top + Vector((0, 0, -0.06)), s["rope"], parent=t, segs=16, tube_segs=5)
    _rock(k, t, top + Vector((0.05, 0.02, -0.02)), 0.11, seed=140)
    k.tube("cw_sack_rope", top + Vector((0, 0, -0.04)), top + Vector((0, 0, 0.12)), 0.03, s["rope"], parent=t,
           segs=8, bevel=False)


def _stone_box(k, t, c, s, strapped=False, scale=1.0):
    W = s["arm"]
    w, d, h = 1.3 * scale, 1.1 * scale, 1.1 * scale
    for i in range(5):                                       # plank walls, nailed to corner posts
        zz = c.z - h / 2 + (i + 0.5) * h / 5
        for sy in (-1, 1):
            k.beam("cw_plank", (-w / 2, c.y + sy * d / 2, zz), (w / 2, c.y + sy * d / 2, zz), (0.05, h / 5 - 0.012),
                   W, parent=t, bevel=0.006)
        for sx in (-1, 1):
            k.beam("cw_plank", (sx * w / 2, c.y - d / 2, zz), (sx * w / 2, c.y + d / 2, zz), (0.05, h / 5 - 0.012),
                   W, parent=t, bevel=0.006)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.beam("cw_corner", (sx * (w / 2 + 0.03), c.y + sy * (d / 2 + 0.03), c.z - h / 2 - 0.04),
                   (sx * (w / 2 + 0.03), c.y + sy * (d / 2 + 0.03), c.z + h / 2 + 0.04), (0.1, 0.1), W, parent=t,
                   bevel=0.008)
    if strapped:                                             # iron straps round the box
        for zz in (-0.33 * h, 0.33 * h):
            k.box("cw_strap", (w + 0.1, d + 0.1, 0.07), c + Vector((0, 0, zz)), "iron_forged", parent=t,
                  bevel=0.005)
    k.box("cw_fill", (w - 0.05, d - 0.05, 0.1), (c.x, c.y, c.z + h / 2 - 0.12), "dirt_fill", parent=t,
          bevel=False)
    rnd = random.Random(4)
    for i in range(16):                                      # field stones heaped on top
        p = Vector((rnd.uniform(-0.37, 0.37) * w / 1.0, c.y + rnd.uniform(-0.36, 0.36) * d, c.z + h / 2 - 0.02))
        _rock(k, t, p, rnd.uniform(0.09, 0.17) * scale, seed=100 + i)


def _iron_chest(k, t, c, s):
    w, d, h = 1.3, 1.1, 1.1
    k.box("cw_chest", (w, d, h), c, s["wood"], parent=t, bevel=0.02)
    for zz in (-0.42, 0.0, 0.42):                            # iron hoops round the chest
        k.box("cw_hoop", (w + 0.03, d + 0.03, 0.08), c + Vector((0, 0, zz)), s["fit"], parent=t, bevel=0.005)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box("cw_corner", (0.1, 0.1, h + 0.04), c + Vector((sx * w / 2, sy * d / 2, 0)), s["fit"], parent=t,
                  bevel=0.008)
            for zz in (-0.42, 0.0, 0.42):
                k.cylinder("rivet", 0.025, 0.02, c + Vector((sx * (w / 2 + 0.02), sy * 0.3, zz)), s["bolt"],
                           segs=8, rot=(0, sx * math.pi / 2, 0), parent=t, bevel=False)
    k.torus("cw_ring", 0.1, 0.02, c + Vector((0, 0, h / 2 + 0.02)), s["fit"], parent=t, segs=16, tube_segs=6)


def _silver_weight(k, t, c, s):
    w, d, h = 1.3, 1.1, 1.1
    k.box("cw_block", (w, d, h), c, "silver", parent=t, bevel=0.07)
    k.box("cw_band", (w + 0.03, d + 0.03, 0.12), c + Vector((0, 0, 0.32)), s["fit"], parent=t, bevel=0.01)
    k.box("cw_band", (w + 0.03, d + 0.03, 0.06), c + Vector((0, 0, -0.42)), s["fit"], parent=t, bevel=0.01)
    for sy in (-1, 1):                                       # crest on the faces the camera sees
        k.cylinder("crest", 0.22, 0.03, c + Vector((0, sy * (d / 2 + 0.005), -0.05)), s["fit"], segs=32,
                   rot=(-sy * math.pi / 2, 0, 0), parent=t)
        k.cylinder("crest_in", 0.15, 0.04, c + Vector((0, sy * (d / 2 + 0.01), -0.05)), "silver", segs=6,
                   rot=(-sy * math.pi / 2, 0, 0), parent=t)
    for sx in (-1, 1):
        k.cylinder("crest", 0.22, 0.03, c + Vector((sx * (w / 2 + 0.005), 0, -0.05)), s["fit"], segs=32,
                   rot=(0, sx * math.pi / 2, 0), parent=t)


def _windlass(k, t, level, s):
    W = s["wood"]
    y, z = -2.95, 0.72
    k.tube("drum", (-0.95, y, z), (0.95, y, z), 0.17, s["arm"], parent=t, segs=20)
    for sx in (-1, 1):
        x = sx * 1.32
        k.tube("hub", (sx * 0.9, y, z), (x + sx * 0.1, y, z), 0.07, s["fit"] if level > 1 else W, parent=t, segs=12)
        if level >= 6:                                       # a sprocket for the treadwheel's chain instead
            k.cylinder("sprocket", 0.2, 0.06, (x, y, z), s["fit"], segs=16, rot=(0, math.pi / 2, 0), parent=t)
            continue
        r = 0.5
        k.torus("wheel_rim", r, 0.045, (x, y, z), W if level == 1 else s["fit"], rot=(0, math.pi / 2, 0), parent=t,
                segs=32, tube_segs=8)
        for i in range(8):                                   # spokes that double as handles
            a = 2 * math.pi * i / 8
            d = Vector((0, math.cos(a), math.sin(a)))
            k.tube("spoke", Vector((x, y, z)), Vector((x, y, z)) + d * (r + 0.18), 0.028,
                   s["arm"], parent=t, segs=8, bevel=False)
    rope_mat = s["rope"]
    back = Vector((0, -math.cos(COCK), -math.sin(COCK)))
    tip = PIVOT - Vector((0, 0, PLATFORM_Z)) + back * LONG
    k.hose("winch_rope", [(0, y, z + 0.17), (0, y - 0.3, z + 0.2), (0, tip.y + 0.15, tip.z - 0.05)], 0.02,
           rope_mat, parent=t)


def build_round(k, parent, level):
    """The round of this level alone, centred on `parent` (for the flying-round sprites)."""
    _projectile(k, parent, Vector((0, 0, 0)), PROJ_R, level, seed=1)


# -- levels 6 and 7 (SOP 7a): the giants ----------------------------------------------------------
# 6: the machine stands on black stone and silver; its throwing arm is the living arm of a giant
#    cast in silver, the fist closed round the sling bar; it throws boulders bound in silver.
#    New mechanism (faster): two treadwheels drive the winding drum by chains.
# 7: the machine is built from a giant's skeleton: femurs for posts, shin bones (tibia and fibula)
#    for struts, upper-arm bones for the props; the throwing arm is the giant's arm skeleton with
#    the hand bones round the bar, the humeral head on the axle and the collarbone for the short end;
#    the counterweight is the giant's ribcage with a glowing soul held in glass (the soul
#    counterweight, the stronger throw). Bones are laid out as a human's (models/giant.py).
_ARM_CACHE = {}


def _posed(k):
    from . import giant
    if "arm" not in _ARM_CACHE:
        _ARM_CACHE["arm"] = giant.posed_arm(k)
    return _ARM_CACHE["arm"]


def _wedge(k, root, r0, r1, a0, a1, z0, z1, mat, name="slab", n=6):
    v = []
    for z in (z0, z1):
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            v.append((r1 * math.cos(a), r1 * math.sin(a), z))
        for i in range(n, -1, -1):
            a = a0 + (a1 - a0) * i / n
            v.append((r0 * math.cos(a), r0 * math.sin(a), z))
    m = 2 * (n + 1)
    f = [tuple(range(m))[::-1], tuple(range(m, 2 * m))]
    f += [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)]
    o = k.mesh(name, v, f)
    return k._finish(o, mat, bevel=0.012, parent=root)


def _platform_myth(k, root, level, s):
    """6: a disc of black stone slabs with a silver rim and a ring of silver scales round its edge.
    7: a giant's vertebra: the bone face of the centrum, its raised rim of knuckles."""
    from . import giant
    R = 2.35
    if level >= 6:
        for i in range(12):
            a0 = 2 * math.pi * i / 12
            _wedge(k, root, 0.28, R, a0 + 0.006, a0 + 2 * math.pi / 12 - 0.006, 0.0, PLATFORM_Z, "stone_jet")
        k.torus("rim", R, 0.05, (0, 0, PLATFORM_Z), "silver" if level == 6 else "gold_trim", parent=root, segs=96, tube_segs=8)
        for row, z in enumerate((0.06, 0.14)):
            for j in range(56):
                a = 2 * math.pi * (j + 0.5 * row) / 56
                n = Vector((math.cos(a), math.sin(a), 0))
                tg = Vector((-math.sin(a), math.cos(a), 0))
                giant.ellipsoid(k, root, n * (R + 0.01) + Vector((0, 0, z)), (n, tg, Vector((0, 0, 1))),
                                (0.025, 0.15, 0.075), "silver", "scale", subdiv=2)
    else:
        k.cylinder("centrum", R, PLATFORM_Z - 0.03, (0, 0, 0), "silver_satin", segs=96, parent=root, bevel=0.03)
        k.cylinder("centrum_face", R - 0.3, 0.03, (0, 0, PLATFORM_Z - 0.03), "silver_satin", segs=96, parent=root,
                   bevel=0.01)
        k.torus("epiphyseal_ring", R - 0.15, 0.09, (0, 0, PLATFORM_Z - 0.03), "silver_satin", parent=root, segs=96,
                tube_segs=10)
        for j in range(36):                              # the knuckles round the rim
            a = 2 * math.pi * j / 36
            n = Vector((math.cos(a), math.sin(a), 0))
            giant.ellipsoid(k, root, n * (R - 0.02) + Vector((0, 0, 0.09)), (n, Vector((-n.y, n.x, 0)),
                            Vector((0, 0, 1))), (0.1, 0.15, 0.09), "silver_satin", "knuckle", subdiv=2)
    k.cylinder("pivot", 0.26, 0.08, (0, 0, PLATFORM_Z), "silver", segs=20, parent=root)
    for i in range(72):                                  # rack for the traverse pinion
        a = 2 * math.pi * i / 72
        d = Vector((math.cos(a), math.sin(a), 0))
        k.box("rack_tooth", (0.08, 0.06, 0.1), d * (R + 0.1) + Vector((0, 0, PLATFORM_Z * 0.55)), "silver",
              rot=(0, 0, a), parent=root, bevel=False)
    RR = math.hypot(1.05, 3.8)
    k.torus("rail", RR, 0.045, (0, 0, 0.08), "silver", parent=root, segs=128, tube_segs=6)
    for i in range(40):
        a = 2 * math.pi * i / 40
        d = Vector((math.cos(a), math.sin(a), 0))
        k.box("sleeper", (0.45, 0.14, 0.06), d * RR + Vector((0, 0, 0.03)), "stone_jet", rot=(0, 0, a),
              parent=root, bevel=0.004)


def _treadwheels(k, t, level, s):
    """6-7: a treadwheel on each side, outside the frame, on its own trestle cantilevered from the
    sills; a chain from its hub sprocket turns the winding drum: the arm is hauled down fast."""
    r = 1.2
    for sx in (-1, 1):
        c = Vector((sx * 1.58, -2.35, 1.42))
        for dx in (-0.25, 0.25):
            k.torus("tread_rim", r, 0.045, c + Vector((dx, 0, 0)), "silver", rot=(0, math.pi / 2, 0), parent=t,
                    segs=48, tube_segs=8)
            for i in range(10):
                a = 2 * math.pi * (i + 0.25) / 10
                d = Vector((0, math.cos(a), math.sin(a)))
                k.tube("tread_spoke", c + Vector((dx, 0, 0)), c + Vector((dx, 0, 0)) + d * (r - 0.03), 0.03,
                       "iron_black", parent=t, segs=8, bevel=False)
        for i in range(30):
            a = 2 * math.pi * i / 30
            d = Vector((0, math.cos(a), math.sin(a)))
            p = c + d * (r - 0.02)
            k.box("tread", (0.56, 0.1, 0.04), p, "iron_black", rot=(a + math.pi / 2, 0, 0), parent=t, bevel=0.004)
        k.tube("tread_hub", c - Vector((0.36, 0, 0)), c + Vector((0.36, 0, 0)), 0.09, "silver", parent=t, segs=16)
        for dx in (-0.36, 0.36):                         # trestles on beams cantilevered from the sill
            x = c.x + dx
            for dy in (-0.62, 0.62):
                k.beam("tread_leg", (x, c.y + dy, 0.24), (x, c.y + dy * 0.12, c.z - 0.05), (0.1, 0.1), "iron_black",
                       parent=t, bevel=0.006)
        for dy in (-0.62, 0.62):
            k.beam("tread_beam", (sx * 0.9, c.y + dy, 0.16), (sx * 2.06, c.y + dy, 0.16), (0.14, 0.16), "iron_black",
                   parent=t, bevel=0.008)
        # the chain: hub sprocket down to the drum's sprocket
        hs = c + Vector((-sx * 0.3, 0, 0))
        k.cylinder("tread_sprocket", 0.22, 0.06, hs - Vector((0.03, 0, 0)), "silver", segs=16,
                   rot=(0, math.pi / 2, 0), parent=t)
        ds = Vector((sx * 1.32, -2.95, 0.72))
        a = (ds - hs)
        a.x = 0
        a.normalize()
        nrm = Vector((0, -a.z, a.y))
        for o in (0.2, -0.2):
            k.tube("drive_chain", Vector((hs.x, hs.y, hs.z)) + nrm * o * 1.1, Vector((hs.x, ds.y, ds.z)) + nrm * o,
                   0.022, "steel_cable", parent=t, segs=6, bevel=False)


def _hub_cuff(k, t, pv, back, thorns=True):
    """The shoulder at the axle: a black iron cuff with silver rims and a ring of silver thorns."""
    k.tube("shoulder_cuff", pv - back * 0.32, pv + back * 0.42, 0.6, "iron_black", parent=t, segs=32)
    for f in (-0.32, 0.42):
        k.torus("cuff_rim", 0.6, 0.04, pv + back * f, "silver", rot=back.to_track_quat("Z", "Y").to_euler(),
                parent=t, segs=32, tube_segs=6)
    if thorns:
        side, _, up = (Vector((1, 0, 0)), back, back.cross(Vector((1, 0, 0))))
        for j in range(14):
            a = 2 * math.pi * j / 14
            n = side * math.cos(a) + up * math.sin(a)
            if abs(n.x) > 0.8:
                continue                                 # keep clear of the posts and the axle
            b = pv + back * 0.05 + n * 0.58
            k.tube("cuff_thorn", b, b + n * 0.32 - back * 0.05, 0.05, "silver", radius_end=0.0, parent=t, segs=8,
                   bevel=False)


def _arm_radius(V, S, a, d, w=0.06):
    best = 0.0
    for v in V:
        q = Vector(v) - S
        u = q.dot(a)
        if abs(u - d) < w:
            best = max(best, (q - a * u).length)
    return best


def _arm_giant(k, t, level, s):
    from . import giant
    before = set(bpy.data.objects)
    back = Vector((0, -math.cos(COCK), -math.sin(COCK)))
    pv = PIVOT - Vector((0, 0, PLATFORM_Z))
    tip, end = pv + back * LONG, pv - back * SHORT
    X = Vector((1, 0, 0))
    arm = _posed(k)
    S2 = pv + back * 0.1
    if level == 6:
        obj, m = giant.giant_arm(k, t, S2, back, X, LONG - 0.1, "silver_satin", arm)
        V = [m(v) for v in arm["verts"]]
        for d in (1.25,):                               # a black iron armlet with silver thorns
            r = _arm_radius(V, S2, back, d)
            c = S2 + back * d
            q = back.to_track_quat("Z", "Y").to_euler()
            k.cylinder("armlet", r + 0.03, 0.28, c - back * 0.14, "iron_black", segs=32, rot=q, parent=t)
            for f in (-0.14, 0.14):
                k.torus("armlet_rim", r + 0.04, 0.02, c + back * f, "silver", rot=q, parent=t, segs=32, tube_segs=5)
            up = back.cross(X)
            for j in range(10):
                a = 2 * math.pi * j / 10
                n = X * math.cos(a) + up * math.sin(a)
                if abs(n.x) > 0.85:
                    continue
                b = c + n * (r + 0.02)
                k.tube("armlet_thorn", b, b + n * 0.2, 0.035, "silver", radius_end=0.0, parent=t, segs=8, bevel=False)
        _hub_cuff(k, t, pv, back)
        _beam(k, t, "short_arm", pv, end, (0.34, 0.42), s["arm"])
        for f in (0.45, 0.85):
            _band(k, t, pv.lerp(end, f), end - pv, (0.34, 0.42), 6, s)
    else:
        J = arm["joints"]
        m, f = giant.arm_map(arm, S2, back, X, LONG - 0.1)
        sh, el, wr = m(J["DEF-upper_arm.R:h"]), m(J["DEF-forearm.R:h"]), m(J["DEF-hand.R:h"])
        up = back.cross(X)
        with giant.thick(1.6):                           # a giant's arm: heavy bones
            giant.humerus(k, t, sh, el, up)
            giant.forearm_bones(k, t, el, wr, X)
        with giant.thick(1.3):
            giant.hand_bones(k, t, J, m, f)
        # the collarbone is the short end: an S-curved bone from the shoulder to the counterweight pin
        cl = _curve_pts([pv - back * 0.2, pv.lerp(end, 0.35) + X * 0.12, pv.lerp(end, 0.7) - X * 0.1, end], 12)
        from .harpoon import _sweep
        _sweep(k, t, cl, [r * 1.3 for r in [0.2, 0.17, 0.15, 0.15, 0.16, 0.16, 0.15, 0.15, 0.17, 0.2, 0.22, 0.24,
                                             0.24][:len(cl)]],
               "silver_satin", None, None, n=12, name="clavicle")
        k.tube("hub_bearing", pv - X * 0.45, pv + X * 0.45, 0.24, "obsidian", parent=t, segs=24)
        for sx in (-1, 1):
            k.torus("hub_ring", 0.25, 0.04, pv + X * sx * 0.45, "gold_trim", rot=(0, math.pi / 2, 0), parent=t,
                    segs=24, tube_segs=6)
    # the sling bar in the fist; the sling hangs from its ends
    k.tube("sling_bar", tip - X * 0.5, tip + X * 0.5, 0.06, "silver", parent=t, segs=12)
    for sx in (-1, 1):
        k.cylinder("bar_knob", 0.1, 0.08, tip + X * sx * 0.5, s["fit"], segs=12, rot=(0, sx * math.pi / 2, 0),
                   parent=t)
    k.tube("cw_pin", end + Vector((-0.42, 0, 0)), end + Vector((0.42, 0, 0)), 0.07, "silver", parent=t, segs=12)
    _tag(before, "arm")
    before = set(bpy.data.objects)
    if level == 6:                                       # a giant's boulder in a silver cage
        c = Vector((0, end.y, end.z - 1.15))
        _rock(k, t, c, 0.62, seed=161, rounded=True, mat="stone_jet")
        for a in (0.0, math.pi / 2):
            k.torus("cw_strap", 0.6, 0.035, c, "silver", rot=(math.pi / 2, 0, a), parent=t, segs=32, tube_segs=6)
        k.torus("cw_strap", 0.6, 0.035, c + Vector((0, 0, 0.1)), "silver", parent=t, segs=32, tube_segs=6)
        for sx in (-1, 1):
            _chain_links(k, t, end + Vector((sx * 0.36, 0, 0)), c + Vector((sx * 0.3, 0, 0.5)), 0.05)
    else:                                                # the giant's ribcage holding a soul
        top = Vector((0, end.y, end.z - 0.35))
        cav = giant.ribcage(k, t, top, Vector((0, 0, -1)), Vector((0, 1, 0)), 1.35)
        k.cylinder("soul_glass", 0.36, 0.7, cav - Vector((0, 0, 0.35)), "glass_clear", segs=24, parent=t)
        soul = _ball(k, t, cav, 0.26, "soul_core", subdiv=3)
        soul.scale = (1.0, 1.0, 1.25)
        for z in (-0.35, 0.35):
            k.torus("soul_hoop", 0.37, 0.02, cav + Vector((0, 0, z)), "gold_trim", parent=t, segs=24, tube_segs=5)
        for sx in (-1, 1):
            _chain_links(k, t, end + Vector((sx * 0.36, 0, 0)), top + Vector((sx * 0.3, 0.0, -0.1)), 0.045)
    _tag(before, "cw")
    before = set(bpy.data.objects)
    pouch = POUCH
    for sx in (-1, 1):
        k.tube("sling", TIP0 + Vector((sx * 0.46, 0, 0)), pouch + Vector((sx * 0.3, 0, 0.04)), 0.014, s["cable"],
               parent=t, segs=8, bevel=False)
    po = k.lathe("pouch", [(-0.4, 0.0), (-0.36, 0.16), (-0.14, 0.3), (0.14, 0.3), (0.36, 0.16), (0.4, 0.0)],
                 "leather", segs=20, loc=pouch, parent=t)
    po.scale = (1.0, 1.0, 0.45)
    _tag(before, "sling")
    before = set(bpy.data.objects)
    _projectile(k, t, pouch + Vector((0, 0, 0.3)), PROJ_R, level, seed=1)
    _tag(before, "round")
    for sx in (-1, 1):
        k.beam("cradle", (sx * 0.85, 1.25, 0.32), (sx * 0.85, 1.95, 0.32), (0.16, 0.14), "stone_jet", parent=t,
               bevel=0.01)
    for i, sx in enumerate((-0.42, 0.42)):
        _projectile(k, t, Vector((sx, 1.6, 0.39 + PROJ_R)), PROJ_R, level, seed=2 + i)
    if level == 7:                                       # the giant's skull at the front of the machine
        giant.skull(k, t, Vector((0, 2.95, 0.95)), Vector((0, 1, 0.25)), 1.5, "silver_satin", "soul_smoke", gape=0.12)


def _curve_pts(pts, n):
    from .harpoon import _curve3
    return _curve3([tuple(p) for p in pts], n)


def _chain_links(k, t, a, b, r):
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    n = max(2, int(L / (r * 3.2)))
    d = (b - a).normalized()
    q = d.to_track_quat("Z", "Y").to_euler()
    for i in range(n):
        p = a.lerp(b, (i + 0.5) / n)
        e = k.torus("chain_link", r, r * 0.28, p, "silver", rot=q, parent=t, segs=10, tube_segs=4)
        e.scale = (0.6, 1.0, 1.0) if i % 2 else (1.0, 0.6, 1.0)


def _frame_bones(k, t, s):
    """7: the frame from a giant's bones on black stone sills: femurs for the posts (heads out, the
    axle through their necks), tibia and fibula for the struts, humeri for the raking props."""
    from . import giant
    W = "stone_jet"
    z = 0.16
    for sx in (-1, 1):
        x = sx * 1.05
        _beam(k, t, "sill", (x, -3.95, z), (x, 2.45, z), (0.3, 0.3), W)
        giant.femur(k, t, Vector((x, 0, PIVOT.z + 0.05)), Vector((x, 0, z + 0.32)), Vector((sx, 0, 0)))
        for y0 in (2.15, -2.25):
            a, b = Vector((x, y0, z + 0.2)), Vector((x, math.copysign(0.25, y0), PIVOT.z - 0.35))
            giant.tibia_fibula(k, t, b, a, Vector((sx, 0, 0)))
            k.torus("bone_shoe", 0.2, 0.05, a + Vector((0, 0, -0.02)), "gold_trim", parent=t, segs=20, tube_segs=6)
        o0, o1 = Vector((sx * 2.2, 0, z + 0.05)), Vector((sx * 1.22, 0, 2.55))
        giant.humerus(k, t, o1, o0, Vector((0, 1, 0)))
        k.box("post_shoe", (0.5, 0.5, 0.12), (x, 0, z + 0.2), "gold_trim", parent=t, bevel=0.01)
        k.box("prop_shoe", (0.36, 0.36, 0.1), (sx * 2.2, 0, z - 0.02), "gold_trim", parent=t, bevel=0.01)
        for y in (2.3, -2.5, -3.8):
            _band(k, t, (x, y, z), (0, 1, 0), (0.3, 0.3), 6, s, width=0.34)
    _beam(k, t, "outrigger", (-2.25, 0, z - 0.06), (2.25, 0, z - 0.06), (0.24, 0.2), W)
    for y in (2.3, -2.5, -3.8):
        _beam(k, t, "tie", (-1.25, y, z + 0.02), (1.25, y, z + 0.02), (0.26, 0.26), W)
    k.tube("axle", (-1.5, 0, PIVOT.z - 0.2), (1.5, 0, PIVOT.z - 0.2), 0.12, "silver", parent=t, segs=20)
    for sx in (-1, 1):
        k.cylinder("axle_cap", 0.17, 0.06, (sx * 1.48, 0, PIVOT.z - 0.2), "silver", segs=18,
                   rot=(0, sx * math.pi / 2, 0), parent=t)
    _beam(k, t, "trough", (0, -3.7, z + 0.2), (0, -0.2, z + 0.2), (0.75, 0.05), W)
    for sx in (-1, 1):
        _beam(k, t, "trough_side", (sx * 0.38, -3.7, z + 0.27), (sx * 0.38, -0.2, z + 0.27), (0.04, 0.16), "silver")
    k.box("latch_block", (0.5, 0.3, 0.35), (0, -3.82, z + 0.32), W, parent=t, bevel=0.012)
    k.tube("latch_pin", (0, -3.9, z + 0.6), (0, -3.6, z + 0.65), 0.035, "silver", parent=t, segs=10)


def _boulder(k, t, c, r, level, seed):
    _rock(k, t, c, r * 1.02, seed=60 + seed, rounded=True, mat="stone_jet" if level == 6 else "obsidian")
    for a in (0.0, math.pi / 2):
        k.torus("strap", r * 0.92, 0.03, c, "silver", rot=(math.pi / 2, 0, a), parent=t, segs=24, tube_segs=6)
    if level == 7:
        k.torus("soul_band", r * 0.95, 0.03, c, "soul_smoke", parent=t, segs=28, tube_segs=6)


def _ammo_myth(k, root, level, s, c):
    """6: boulders on a black stone plinth with a silver edge. 7: in the cradle of a giant's jaw."""
    from . import giant
    r = PROJ_R
    if level == 6:
        k.box("plinth", (1.7, 1.3, 0.16), c + Vector((0, 0, 0.08)), "stone_jet", parent=root, bevel=0.02)
        k.box("plinth_trim", (1.74, 1.34, 0.03), c + Vector((0, 0, 0.16)), "silver", parent=root, bevel=0.008)
        z0 = 0.18
        pts = [Vector((-0.33, -0.2, 0)), Vector((0.33, -0.2, 0)), Vector((0.0, 0.37, 0))]
        for i, p in enumerate(pts):
            _projectile(k, root, c + p + Vector((0, 0, z0 + r)), r, level, seed=10 + i)
        _projectile(k, root, c + Vector((0, -0.01, z0 + r + 0.48)), r, level, seed=20)
        return
    fw = Vector((0, 1, 0))
    S = 2.3
    giant.mandible(k, root, c + Vector((0, -0.25, S * 0.56)), fw, Vector((1, 0, 0)), Vector((0, 0, 1)), S,
                   "silver_satin")
    for i, p in enumerate((Vector((-0.3, 0.1, 0)), Vector((0.3, 0.1, 0)), Vector((0.0, 0.55, 0)))):
        _projectile(k, root, c + p + Vector((0, 0, 0.04 + r)), r, level, seed=10 + i)
    _projectile(k, root, c + Vector((0, 0.28, r * 2 + 0.02)), r, level, seed=20)


def _ground_bones(k, root, level):
    """Bones of fallen giants half in the soil round the machine: a few at 6, bigger at 7."""
    from . import giant
    from .harpoon import _mound

    def at(r, turn):
        q = ground_spot(r, turn)
        return Vector((q.x, q.y, 0))

    def tang(turn):
        q = at(1, turn)
        return math.atan2(q.y, q.x) + math.pi / 2
    cam = at(1, 0).normalized()                          # toward the viewer
    if level == 6:
        c = at(4.95, 8)
        d = Vector((math.cos(tang(8)), math.sin(tang(8)), 0))
        giant.femur(k, root, c + d * 1.1 + Vector((0, 0, -0.02)), c - d * 1.1 + Vector((0, 0, -0.05)), Vector((0, 0, 1)))
        _mound(k, root, c, 1.2, 0.06)
        base = at(5.0, 72)                               # three ribs of a smaller giant
        d = Vector((math.cos(tang(72)), math.sin(tang(72)), 0))
        nrm = Vector((-d.y, d.x, 0))
        from .harpoon import _sweep
        for i in range(3):
            o = base + d * (i - 1) * 0.36
            R = 0.6 - 0.06 * abs(i - 1)
            pts = [o - nrm * R * math.cos(math.pi * j / 10) + Vector((0, 0, R * 0.8 * math.sin(math.pi * j / 10) - 0.04))
                   for j in range(11)]
            _sweep(k, root, pts, [0.045] * 11, "silver_satin", [(0.6, 1.4)] * 11, None, n=8, name="rib")
        _mound(k, root, base, 0.9, 0.06)
        q = at(4.75, -100)
        giant.skull(k, root, q + Vector((0, 0, 0.18)), cam.lerp(-q.normalized(), 0.3) + Vector((0, 0, 0.6)), 1.1,
                    "silver_satin", gape=0.2)
        _mound(k, root, q, 0.85, 0.12)
    else:
        q = at(4.6, 62)
        giant.skull(k, root, q + Vector((0, 0, 0.3)), cam.lerp(-q.normalized(), 0.3) + Vector((0, 0, 0.6)), 1.55,
                    "silver_satin", "soul_smoke", gape=0.3)
        _mound(k, root, q, 1.1, 0.18)
        base = at(4.95, -100)
        d = Vector((math.cos(tang(-100)), math.sin(tang(-100)), 0))
        nrm = Vector((-d.y, d.x, 0))
        from .harpoon import _sweep
        for i in range(5):                               # ribs of a buried ribcage arching out of the soil
            o = base + d * (i - 2) * 0.42
            R = 0.95 - 0.08 * abs(i - 2)
            pts = [o - nrm * R * math.cos(math.pi * j / 10) + Vector((0, 0, R * 0.85 * math.sin(math.pi * j / 10) - 0.05))
                   for j in range(11)]
            _sweep(k, root, pts, [0.06] * 11, "silver_satin", [(0.6, 1.4)] * 11, None, n=8, name="rib")
        _mound(k, root, base, 1.3, 0.08)
        c = at(5.0, 10)
        d = Vector((math.cos(tang(10)), math.sin(tang(10)), 0))
        giant.femur(k, root, c + d * 1.2 + Vector((0, 0, -0.02)), c - d * 1.2 + Vector((0, 0, -0.05)), Vector((0, 0, 1)))
