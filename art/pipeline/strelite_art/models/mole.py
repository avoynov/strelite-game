"""Steam tunnelling machine of the Iron Concord (bg: „Къртица“), a siege enemy (thread
"Plan modernised siege enemies", user 2026-12-07). Built at real size from the user's
Gemini references (art-briefs/siege-refs/mole_*.jpg): a fat riveted steel cylinder
(1.7 m across, 4.0 m long) on two short low tracks, a stepped rotary drill head of three
toothed cutter rings and a point in front, a domed rear cap with hoops and grab
handles, two oxblood bands, the emblem on both sides, a side hatch, the stack with a
gauge and pipes on the back. Mud caked on the drill and the lower hull.

In the game it spends most of its path underground (gameplay) and shows this sprite
when it surfaces. Movement: tracks run and the drill turns (4 frames).
Faces local +Y. Returns (root, root).
"""
import math
import random

from mathutils import Vector

from .. import materials_photoreal as mp
from ..geo import Kit
from . import faction as fx
from . import vehicle

SPRITE_FRAME_M = 9.0
LENGTH_M = 5.9
RADIUS_M = 2.4             # proposed game radius 0.6 tiles
G, WORN, TRACK = "steel_worn", "paint_siege_worn", "track_steel"   # bare riveted steel, as in the refs
RED = fx.RED
R_BODY, Z_BODY = 0.84, 1.15
Y_FRONT, Y_REAR = 1.3, -2.1

TRACK_X, TRACK_W, THICK, GROUSER = 0.86, 0.64, 0.065, 0.032   # big wide tracks (user 2026-12-08)
ROAD_Y = (0.72, 0.12, -0.48, -1.08)
IDLER_YZ, SPROCKET_YZ = (1.3, 0.52), (-1.62, 0.52)
N_ROAD, N_IDLER, N_SPROCKET = 11, 14, 14
PITCH = 0.165

# where the game puts its smoke_plume effect (stack mouths, model metres, unit facing +Y)
SMOKE_POINTS = [(0.0, -1.45, Z_BODY + R_BODY - 0.02 + 0.63)]

MOVE_FRAMES = 4
MOVE_KIND = "tracks"
PLAN = vehicle.TrackPlan(ROAD_Y, IDLER_YZ, SPROCKET_YZ, N_ROAD, N_IDLER, N_SPROCKET, PITCH, THICK, GROUSER)
MOVE_CYCLE_M = PLAN.step
_MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)
DRILL_SYM = 4             # tooth counts are multiples of 4: the drill turns a quarter per cycle


def set_move_frame(f, scene=None):
    _MOTION.set(f)


def build(style, level=1):
    global _MOTION
    _MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)
    k = Kit(style)
    root = k.empty("mole")
    mp.set_reference(root)
    for sx in (-1, 1):
        PLAN.build(k, root, _MOTION, sx * TRACK_X, TRACK_W, G, WORN, TRACK, arms=False)
        k.box("track_frame", (0.06, 2.7, 0.24), (sx * (TRACK_X - TRACK_W / 2 - 0.04), -0.15, PLAN.z_road + 0.12), WORN,
              parent=root, bevel=0.01)
        _track_side(k, root, sx)
    _body(k, root)
    _drill(k, root)
    _rear(k, root)
    _mud(k, root)
    return root, root


def _ring_rivets(k, root, y, r, n=22, a0=-20, a1=200):
    for i in range(n):
        a = math.radians(a0 + (a1 - a0) * i / (n - 1))
        p = (r * math.cos(a), y, Z_BODY + r * math.sin(a))
        k.cylinder("rivet", 0.018, 0.012, p, "paint_siege_worn", segs=6,
                   rot=Vector((math.cos(a), 0, math.sin(a))).to_track_quat("Z", "Y").to_euler(), parent=root,
                   bevel=False)


def _body(k, root):
    k.tube("hull", (0, Y_REAR, Z_BODY), (0, Y_FRONT, Z_BODY), R_BODY, G, parent=root, segs=48)
    # panel seams: hoops of rivets and raised strap plates
    for y in (1.45, 0.62, -0.25, -1.1, -1.95):
        k.tube("seam_strap", (0, y - 0.03, Z_BODY), (0, y + 0.03, Z_BODY), R_BODY + 0.008, WORN, parent=root, segs=48,
               bevel=False)
        _ring_rivets(k, root, y + 0.06, R_BODY + 0.006)
        _ring_rivets(k, root, y - 0.06, R_BODY + 0.006)
    for deg in (40, 140, 90):
        a = math.radians(deg)
        p0 = (R_BODY * 1.005 * math.cos(a), Y_REAR + 0.1, Z_BODY + R_BODY * 1.005 * math.sin(a))
        p1 = (R_BODY * 1.005 * math.cos(a), Y_FRONT - 0.1, Z_BODY + R_BODY * 1.005 * math.sin(a))
        fx.rivets(k, root, p0, p1, 26, (math.cos(a), 0, math.sin(a)), r=0.016)
    k.box("top_plate", (0.5, 1.1, 0.03), (0, 0.9, Z_BODY + R_BODY + 0.005), WORN, parent=root, bevel=0.006)
    # oxblood bands
    for y in (1.22, -0.85):
        k.tube("band", (0, y - 0.11, Z_BODY), (0, y + 0.11, Z_BODY), R_BODY + 0.004, RED, parent=root, segs=48,
               bevel=False)
    for sx in (-1, 1):
        n = Vector((sx, 0, 0.25)).normalized()
        fx.emblem(k, root, (sx * (R_BODY * 0.97 + 0.01), 0.2, Z_BODY + 0.21), n, r=0.27)
        # side hatch: frame, door, latch levers, hinges
        a = math.radians(90 - sx * 52)
        p = Vector((R_BODY * math.cos(a), -1.5, Z_BODY + R_BODY * math.sin(a)))
        n = Vector((math.cos(a), 0, math.sin(a)))
        e = fx._frame(k, root, p, n, "hatch")
        k.box("hatch_door", (0.5, 0.66, 0.04), (0, 0, 0.03), WORN, parent=e, bevel=0.05)
        k.box("hatch_frame", (0.6, 0.76, 0.025), (0, 0, 0.005), "iron_forged", parent=e, bevel=0.06)
        for i in range(14):
            t = i / 14 * 2 * math.pi
            k.cylinder("rivet", 0.014, 0.01, (0.27 * math.cos(t), 0.35 * math.sin(t), 0.02), "paint_enemy_worn",
                       segs=6, parent=e, bevel=False)
        for dy in (-0.18, 0.18):
            k.box("hatch_latch", (0.16, 0.04, 0.05), (0.14, dy, 0.07), "iron_black", parent=e, bevel=False)
        for dy in (-0.22, 0.22):
            k.cylinder("hatch_hinge", 0.025, 0.12, (-0.27, dy, 0.05), "iron_forged", segs=8,
                       rot=(math.pi / 2, 0, 0), parent=e, bevel=False)
        # pipe grab rails bent round the hatch
        for side in (-1, 1):
            k.hose("hatch_rail", [(side * 0.36, -0.36, 0.0), (side * 0.4, -0.32, 0.07), (side * 0.42, 0.0, 0.08),
                                  (side * 0.4, 0.32, 0.07), (side * 0.36, 0.36, 0.0)], 0.017, "iron_worn", parent=e)
        k.hose("hatch_rail", [(-0.22, 0.44, 0.0), (-0.18, 0.48, 0.07), (0.18, 0.48, 0.07), (0.22, 0.44, 0.0)],
               0.017, "iron_worn", parent=e)
    # stack, gauge and pipes on the back
    st = Vector((0, -1.45, Z_BODY + R_BODY - 0.02))
    k.cylinder("stack_flange", 0.2, 0.05, st, "iron_black", segs=20, parent=root, bevel=False)
    k.tube("stack", st, st + Vector((0, 0, 0.62)), 0.13, "iron_worn", parent=root, segs=20)
    k.torus("stack_lip", 0.135, 0.022, st + Vector((0, 0, 0.62)), "iron_forged", parent=root, segs=20, tube_segs=5)
    k.cylinder("stack_bore", 0.115, 0.01, st + Vector((0, 0, 0.615)), "bore", segs=20, parent=root, bevel=False)
    k.torus("stack_ring", 0.14, 0.018, st + Vector((0, 0, 0.2)), "iron_forged", parent=root, segs=20, tube_segs=5)
    fx.gauge(k, root, (0.28, -1.25, Z_BODY + R_BODY + 0.2), (0.3, 1, 0.4), r=0.065)
    k.tube("gauge_post", (0.28, -1.3, Z_BODY + R_BODY - 0.05), (0.28, -1.3, Z_BODY + R_BODY + 0.16), 0.018, "brass",
           parent=root, segs=6)
    k.hose("steam_pipe", [(0.16, -1.45, Z_BODY + R_BODY + 0.22), (0.3, -1.4, Z_BODY + R_BODY + 0.2),
                          (0.36, -1.3, Z_BODY + R_BODY + 0.02)], 0.022, "brass", parent=root)
    k.hose("steam_pipe", [(-0.16, -1.45, Z_BODY + R_BODY + 0.15), (-0.32, -1.5, Z_BODY + R_BODY + 0.12),
                          (-0.4, -1.65, Z_BODY + R_BODY - 0.04)], 0.022, "copper", parent=root)
    k.box("rail_strip", (0.06, 1.0, 0.05), (0.32, -0.6, Z_BODY + R_BODY - 0.04), WORN, rot=(0, 0.38, 0),
          parent=root, bevel=False)


def _drill(k, root):
    """Front collar (fixed) and the stepped cutter head (turns about Y)."""
    k.tube("collar", (0, Y_FRONT - 0.02, Z_BODY), (0, Y_FRONT + 0.14, Z_BODY), R_BODY + 0.05, "iron_forged",
           parent=root, segs=48)
    k.tube("collar_gap", (0, Y_FRONT + 0.14, Z_BODY), (0, Y_FRONT + 0.2, Z_BODY), R_BODY - 0.08, "iron_black",
           parent=root, segs=40, bevel=False)
    d = k.empty("drill", (0, Y_FRONT + 0.2, Z_BODY), parent=root)
    rings = [(0.0, 0.22, 0.86, 0.84, 24), (0.24, 0.46, 0.76, 0.74, 20), (0.48, 0.7, 0.66, 0.64, 20),
             (0.72, 0.94, 0.56, 0.54, 16), (0.96, 1.16, 0.46, 0.44, 12), (1.18, 1.36, 0.36, 0.34, 12)]
    for y0, y1, r0, r1, n in rings:
        k.lathe("cutter_ring", [(y0, 0.0), (y0, r0 * 0.9), (y0 + 0.03, r0), (y1 - 0.03, r1), (y1, r1 * 0.9),
                                (y1 + 0.02, r1 * 0.55), (y1 + 0.02, 0.0)], "iron_clean",
                segs=40, parent=d)
        k.tube("ring_groove", (0, y0 + 0.02, 0), (0, y0 + 0.08, 0), r0 + 0.01, "iron_forged", parent=d, segs=40,
               bevel=False)
        yy, rr = (y0 + y1) / 2, r0 * 0.97
        for i in range(n):
            a = 2 * math.pi * i / n
            c = Vector((rr * math.cos(a), yy, rr * math.sin(a)))
            rad = Vector((math.cos(a), 0, math.sin(a)))
            rot = rad.to_track_quat("Z", "Y").to_euler()
            w = min(0.14, 2 * math.pi * rr / n * 0.55)
            k.box("cutter_tooth", (w, 0.17, 0.12), c + rad * 0.05, "iron_clean", rot=rot, parent=d, bevel=0.02)
            k.cylinder("tooth_tip", w * 0.5, 0.06, c + rad * 0.13, "iron_clean", segs=4, rot=rot, parent=d,
                       radius_top=w * 0.25, bevel=False)
    # pilot point with a spiral of small teeth
    k.lathe("pilot", [(1.36, 0.0), (1.36, 0.24), (1.5, 0.2), (1.66, 0.08), (1.74, 0.0)], "iron_clean", segs=28,
            parent=d)
    for i in range(12):
        a = 2 * math.pi * i / 12
        t = i / 12
        rr = 0.22 - 0.12 * t
        rad = Vector((math.cos(a), 0, math.sin(a)))
        c = Vector((rr * math.cos(a), 1.4 + 0.28 * t, rr * math.sin(a)))
        k.box("pilot_tooth", (0.06, 0.08, 0.07), c + rad * 0.03, "iron_clean", rot=rad.to_track_quat("Z", "Y").to_euler(),
              parent=d, bevel=0.012)
    rnd = random.Random(5)
    for i in range(90):
        a = rnd.uniform(0, 2 * math.pi)
        y = rnd.uniform(0.05, 1.5)
        r = 0.86 - y * 0.42
        s = rnd.uniform(0.05, 0.13)
        k.box("mud", (s, s, s * 0.6), (r * math.cos(a), y, r * math.sin(a)), "dirt_fill",
              rot=(rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3)), parent=d, bevel=0.025)
    _MOTION.prop(d, axis=1, symmetry=DRILL_SYM)


def _rear(k, root):
    """Domed rear cap with concentric hoops, a round access door and grab handles."""
    k.lathe("rear_cap", [(0.0, R_BODY), (-0.12, R_BODY * 0.98), (-0.3, R_BODY * 0.86), (-0.44, R_BODY * 0.62),
                         (-0.52, R_BODY * 0.3), (-0.54, 0.0)], G, segs=48, loc=(0, Y_REAR, Z_BODY), parent=root)
    for r, y in ((R_BODY * 0.92, -0.2), (R_BODY * 0.7, -0.4), (R_BODY * 0.45, -0.5)):
        k.torus("cap_hoop", r, 0.034, (0, Y_REAR + y, Z_BODY), "iron_forged", rot=(math.pi / 2, 0, 0), parent=root, segs=40,
                tube_segs=5)
    k.tube("cap_ring", (0, Y_REAR + 0.04, Z_BODY), (0, Y_REAR - 0.08, Z_BODY), R_BODY + 0.04, "iron_forged",
           parent=root, segs=48)
    k.cylinder("cap_door", 0.3, 0.05, (0, Y_REAR - 0.55, Z_BODY), WORN, segs=28, rot=(math.pi / 2, 0, 0),
               parent=root, bevel=0.012)
    k.torus("door_rim", 0.31, 0.03, (0, Y_REAR - 0.57, Z_BODY), "iron_forged", rot=(math.pi / 2, 0, 0),
            parent=root, segs=32, tube_segs=6)
    for i in range(12):
        t = 2 * math.pi * i / 12
        k.cylinder("rivet", 0.016, 0.012, (0.25 * math.cos(t), Y_REAR - 0.585, Z_BODY + 0.25 * math.sin(t)),
                   "paint_enemy_worn", segs=6, rot=(math.pi / 2, 0, 0), parent=root, bevel=False)
    k.box("door_bar", (0.5, 0.04, 0.06), (0, Y_REAR - 0.6, Z_BODY), "iron_black", parent=root, bevel=False)
    for sx in (-1, 1):
        k.hose("grab_handle", [(sx * 0.62, Y_REAR - 0.28, Z_BODY - 0.15), (sx * 0.68, Y_REAR - 0.36, Z_BODY),
                               (sx * 0.62, Y_REAR - 0.28, Z_BODY + 0.15)], 0.018, "iron_black", parent=root)
    _ring_rivets(k, root, Y_REAR - 0.05, R_BODY * 0.99, n=24, a0=-30, a1=210)


def _track_side(k, root, sx):
    """Outer side frame of a track: a riveted girder plate with round lightening holes."""
    x = sx * (TRACK_X + TRACK_W / 2 + 0.03)
    zc = PLAN.z_road + 0.14
    k.box("track_side", (0.04, 2.5, 0.32), (x, -0.16, zc), "iron_worn", parent=root, bevel=0.01)
    for y in (0.75, 0.3, -0.15, -0.6, -1.05):
        k.cylinder("side_hole", 0.085, 0.045, (x + sx * 0.005, y, zc), "iron_black", segs=16,
                   rot=(0, math.pi / 2, 0), parent=root, bevel=False)
        k.torus("hole_rim", 0.09, 0.012, (x + sx * 0.025, y, zc), "iron_forged", rot=(0, math.pi / 2, 0),
                parent=root, segs=16, tube_segs=4)
    for z in (zc - 0.12, zc + 0.12):
        fx.rivets(k, root, (x + sx * 0.025, 1.0, z), (x + sx * 0.025, -1.3, z), 16, (sx, 0, 0), r=0.013)
    k.box("side_lip", (0.08, 2.5, 0.04), (x + sx * 0.02, -0.16, zc + 0.17), "iron_forged", parent=root,
          bevel=False)


def _mud(k, root):
    """Clods of earth caked on the drill rings and the lower hull."""
    rnd = random.Random(11)
    for i in range(110):
        a = rnd.uniform(math.radians(-170), math.radians(-10))
        y = rnd.uniform(Y_REAR + 0.2, Y_FRONT - 0.1)
        r = R_BODY + 0.01
        s = rnd.uniform(0.06, 0.16)
        k.box("mud", (s, s * 1.4, s * 0.5), (r * math.cos(a), y, Z_BODY + r * math.sin(a)), "dirt_fill",
              rot=(rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3)), parent=root, bevel=0.03)
