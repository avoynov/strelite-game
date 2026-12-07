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
G, WORN, TRACK = "paint_siege", "paint_siege_worn", "track_steel"
RED = fx.RED
R_BODY, Z_BODY = 0.84, 1.08
Y_FRONT, Y_REAR = 1.3, -2.1

TRACK_X, TRACK_W, THICK, GROUSER = 0.74, 0.46, 0.05, 0.022
ROAD_Y = (0.72, 0.12, -0.48, -1.08)
IDLER_YZ, SPROCKET_YZ = (1.3, 0.5), (-1.62, 0.5)
N_ROAD, N_IDLER, N_SPROCKET = 11, 14, 14
PITCH = 0.14

MOVE_FRAMES = 4
MOVE_KIND = "tracks"
PLAN = vehicle.TrackPlan(ROAD_Y, IDLER_YZ, SPROCKET_YZ, N_ROAD, N_IDLER, N_SPROCKET, PITCH, THICK, GROUSER)
MOVE_CYCLE_M = PLAN.step
_MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)
DRILL_SYM = 12            # the drill turns one tooth spacing (30 degrees) per cycle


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
        k.box("track_side", (0.04, 2.5, 0.3), (sx * (TRACK_X + TRACK_W / 2 + 0.03), -0.16, PLAN.z_road + 0.12), WORN, parent=root, bevel=False)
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
        a = math.radians(90 - sx * 75)
        p = Vector((R_BODY * math.cos(a), -1.5, Z_BODY + R_BODY * math.sin(a)))
        n = Vector((math.cos(a), 0, math.sin(a)))
        e = fx._frame(k, root, p, n, "hatch")
        k.box("hatch_door", (0.5, 0.62, 0.04), (0, 0, 0.02), WORN, parent=e, bevel=0.03)
        k.box("hatch_frame", (0.58, 0.7, 0.02), (0, 0, 0.0), "iron_black", parent=e, bevel=0.02)
        for dy in (-0.16, 0.16):
            k.box("hatch_latch", (0.18, 0.04, 0.05), (0.18, dy, 0.06), "iron_black", parent=e, bevel=False)
        for dy in (-0.2, 0.2):
            k.cylinder("hatch_hinge", 0.025, 0.1, (-0.26, dy, 0.04), "brass", segs=8, rot=(math.pi / 2, 0, 0),
                       parent=e, bevel=False)
    # stack, gauge and pipes on the back
    st = Vector((0, -1.45, Z_BODY + R_BODY - 0.02))
    k.cylinder("stack_flange", 0.2, 0.05, st, "iron_black", segs=20, parent=root, bevel=False)
    fx.stack(k, root, st, 0.55, r=0.13)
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
    rings = [(0.0, 0.4, 0.86, 0.8, 24), (0.4, 0.76, 0.72, 0.64, 24), (0.76, 1.08, 0.56, 0.48, 12),
             (1.08, 1.36, 0.4, 0.32, 12)]
    for y0, y1, r0, r1, n in rings:
        k.lathe("cutter_ring", [(y0, 0.0), (y0, r0), (y1 - 0.08, r1), (y1, r1 * 0.6), (y1, 0.0)], "iron_clean",
                segs=40, parent=d)
        k.tube("ring_groove", (0, y0 + 0.02, 0), (0, y0 + 0.08, 0), r0 + 0.01, "iron_forged", parent=d, segs=40,
               bevel=False)
        for row, (yy, rr) in enumerate(((y0 + 0.12, r0), (y1 - 0.12, (r0 + r1) / 2 * 0.98))):
            for i in range(n):
                a = 2 * math.pi * (i + 0.5 * row) / n
                c = Vector((rr * math.cos(a), yy, rr * math.sin(a)))
                rad = Vector((math.cos(a), 0, math.sin(a)))
                t = k.box("cutter_tooth", (0.1, 0.12, 0.11), c + rad * 0.045, "iron_clean",
                          rot=rad.to_track_quat("Z", "Y").to_euler(), parent=d, bevel=0.02)
                k.box("tooth_tip", (0.07, 0.07, 0.05), c + rad * 0.12 + Vector((0, 0.02, 0)), "steel_cable",
                      rot=rad.to_track_quat("Z", "Y").to_euler(), parent=d, bevel=0.015)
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
        k.torus("cap_hoop", r, 0.022, (0, Y_REAR + y, Z_BODY), WORN, rot=(math.pi / 2, 0, 0), parent=root, segs=40,
                tube_segs=5)
    k.cylinder("cap_door", 0.3, 0.05, (0, Y_REAR - 0.55, Z_BODY), WORN, segs=28, rot=(math.pi / 2, 0, 0),
               parent=root, bevel=0.012)
    k.box("door_bar", (0.5, 0.04, 0.06), (0, Y_REAR - 0.6, Z_BODY), "iron_black", parent=root, bevel=False)
    for sx in (-1, 1):
        k.hose("grab_handle", [(sx * 0.62, Y_REAR - 0.28, Z_BODY - 0.15), (sx * 0.68, Y_REAR - 0.36, Z_BODY),
                               (sx * 0.62, Y_REAR - 0.28, Z_BODY + 0.15)], 0.018, "iron_black", parent=root)
    _ring_rivets(k, root, Y_REAR - 0.05, R_BODY * 0.99, n=24, a0=-30, a1=210)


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
