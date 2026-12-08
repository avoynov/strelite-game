"""Steam battering ram of the Iron Concord (bg: „Парен таран“), a siege enemy (thread
"Plan modernised siege enemies", user 2026-12-07). Built at real size from the user's
Gemini references (art-briefs/siege-refs/ram_*.jpg): a long tracked chassis, 6.8 m
over the hull, 3.1 m wide, the ram head 1.7 m ahead of the bow (8.5 m in all).

Three sections, front to rear:
- an open timber frame (posts, rails, X braces, iron corner plates) under a steel-edged
  gable, with the square steel ram beam running through it on slide rails, driven by
  three steam cylinders through a crosshead and hung from the roof timbers on chains;
  the ram ends in a forged steel bull's head with horns;
- a riveted steel gable house (the crew), oxblood cross bands and the Concord emblem
  on both roof sides, the stack on the ridge;
- the boiler box: low armour with sloped sides, an open coal bunker under a bar
  grille on top (the weak spot the gameplay asks for), hatches, rear exhaust stubs and
  a timber bumper.

Running gear: four sprung bogies of paired small road wheels a side, big spoked idler
and sprocket raised at the ends; tracks run like the tank's (MOVE_FRAMES frames).
The vehicle faces local +Y; render_sprites.py --enemy turns it. Returns (root, root).
"""
import math
import random

from .. import materials_photoreal as mp
from ..geo import Kit
from . import faction as fx
from . import vehicle

SPRITE_FRAME_M = 13.0
LENGTH_M = 9.1
RADIUS_M = 3.4            # body half length (proposed game radius 0.85 tiles)
G, WORN, TRACK = "steel_pale", "steel_pale", "track_steel"
RUN = "gunmetal"         # running gear: dark oily cast steel (refs)
WOOD = "timber_tarred"
RED = fx.RED
BAND = "paint_brick"        # the bright brick-red cross of the refs

TRACK_X, TRACK_W, THICK, GROUSER = 1.32, 0.72, 0.07, 0.034   # big wide tracks (user 2026-12-08)
ROAD_Y = (2.59, 1.97, 1.07, 0.45, -0.45, -1.07, -1.97, -2.59)
IDLER_YZ, SPROCKET_YZ = (3.3, 0.78), (-3.3, 0.78)
N_ROAD, N_IDLER, N_SPROCKET = 9, 16, 16      # 16 teeth, 8 spokes: both repeat per link
PITCH = 0.196

DECK_Z = 1.04            # in the body's frame; the body sits DZ higher on the tall tracks
DZ = 0.32
RAM_Z = 1.62
RAM_TIP_Y = 4.95          # front face of the beam collar; the head goes on from here
FRONT_Y, MID_Y, REAR_Y = 3.12, 1.82, -0.98   # front gable, house front, house rear

# where the game puts its smoke_plume effect (stack mouths, model metres, unit facing +Y)
SMOKE_POINTS = [(0.32, (MID_Y + REAR_Y) / 2 + 0.35, 3.4 - 0.38 + 0.45 + DZ)]   # 3.4 = HOUSE_APEX_Z

MOVE_FRAMES = 4
MOVE_KIND = "tracks"

PLAN = vehicle.TrackPlan(ROAD_Y, IDLER_YZ, SPROCKET_YZ, N_ROAD, N_IDLER, N_SPROCKET, PITCH, THICK, GROUSER)
STEP = PLAN.step
MOVE_CYCLE_M = STEP
_MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)


def set_move_frame(f, scene=None):
    _MOTION.set(f)


def build(style, level=1):
    global _MOTION
    _MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)
    k = Kit(style)
    root = k.empty("ram")
    mp.set_reference(root)
    _running_gear(k, root)
    body = k.empty("ram_body", (0, 0, DZ), parent=root)
    _chassis(k, body)
    _front_frame(k, body)
    _ram(k, body)
    _bull(k, body)
    _house(k, body)
    _boiler(k, body)
    return root, root


# ---------------------------------------------------------------------------
# small helpers
def _chain(k, parent, p0, p1, r=0.035, mat="iron_black"):
    """A hanging chain of alternating links from p0 to p1."""
    from mathutils import Vector
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    n = max(2, int(d.length / (r * 2.2)))
    q = d.to_track_quat("Z", "Y")
    for i in range(n):
        c = p0.lerp(p1, (i + 0.5) / n)
        e = q.to_euler()
        e.rotate_axis("Z", (math.pi / 2) * (i % 2))
        e.rotate_axis("X", math.pi / 2)
        lk = k.torus("chain_link", r, r * 0.28, c, mat, rot=e, parent=parent, segs=10, tube_segs=4)
        lk.scale = (1.0, 1.5, 1.0)


def _spoked(k, root, loc, r, sx, n_teeth):
    """Big cast spoked wheel (drive sprocket / idler): toothed rim, 8 spokes, hub with
    a brass cap. Turns with the track (n_teeth per turn, 8 spokes repeat every 2 teeth)."""
    w = k.empty("spoked_wheel", loc, parent=root)
    h = TRACK_W * 0.34
    vehicle.ring_lathe(k, "spoked_rim", [(-h, r * 0.8), (-h, r * 0.9), (h, r * 0.9), (h, r * 0.8)], "iron_worn",
                       segs=48, rot=vehicle.AXLE_X, parent=w)
    for i in range(n_teeth):
        a = 2 * math.pi * (i + 0.5) / n_teeth
        k.box("spoked_tooth", (0.07, 0.08, r * 0.22), (0, r * 0.97 * math.cos(a), r * 0.97 * math.sin(a)), "iron_worn",
              rot=(a - math.pi / 2, 0, 0), parent=w, bevel=0.012)
    for sd in (-1, 1):
        for i in range(8):
            a = 2 * math.pi * i / 8 + 0.2
            k.box("spoke", (0.05, r * 0.66, 0.06), (sd * h * 0.7, r * 0.48 * math.cos(a), r * 0.48 * math.sin(a)),
                  "iron_worn", rot=(a - math.pi / 2, 0, 0), parent=w, bevel=0.012)
    k.cylinder("spoked_hub", r * 0.2, 2 * h + 0.12, (-h - 0.06, 0, 0), WORN, segs=18, rot=(0, math.pi / 2, 0),
               parent=w, bevel=0.01)
    k.cylinder("spoked_cap", r * 0.11, 0.05, (sx * (h + 0.08), 0, 0), "brass", segs=12, rot=(0, math.pi / 2, 0),
               parent=w, bevel=False)
    for i in range(6):
        a = 2 * math.pi * i / 6
        k.cylinder("hub_bolt", 0.018, 0.03, (sx * (h + 0.07), r * 0.15 * math.cos(a), r * 0.15 * math.sin(a)),
                   "steel_worn", segs=6, rot=(0, math.pi / 2, 0), parent=w, bevel=False)
    _MOTION.wheel(w, r)
    return w


def _timber(k, parent, p0, p1, s=0.2):
    return k.beam("timber", p0, p1, (s, s), WOOD, parent=parent, bevel=0.015)


def _corner_plate(k, parent, loc, normal_x, size=(0.04, 0.3, 0.3)):
    """Riveted iron strap plate on a timber joint (side faces, normal along X)."""
    x, y, z = loc
    k.box("joint_plate", size, loc, WORN, parent=parent, bevel=0.006)
    for dy in (-0.09, 0.09):
        for dz in (-0.09, 0.09):
            k.cylinder("bolt", 0.018, 0.02, (x + normal_x * size[0] / 2, y + dy, z + dz), "iron_black", segs=6,
                       rot=(0, math.pi / 2, 0), parent=parent, bevel=False)


# ---------------------------------------------------------------------------
# running gear and chassis
def _running_gear(k, root):
    for sx in (-1, 1):
        x = sx * TRACK_X
        f = TRACK_W / 0.58
        path, total = vehicle.belt(PLAN.circles())
        vehicle.belt_links(k, root, _MOTION, x, path, total, PLAN.n, TRACK_W, TRACK, thick=PLAN.thick)
        for y in ROAD_Y:
            vehicle.road_wheel_pair(k, root, _MOTION, (x, y, PLAN.z_road), PLAN.r_road, sx, f, N_ROAD, RUN)
        _spoked(k, root, (x, IDLER_YZ[0], IDLER_YZ[1]), PLAN.r_idler, sx, N_IDLER)
        _spoked(k, root, (x, SPROCKET_YZ[0], SPROCKET_YZ[1]), PLAN.r_sprocket, sx, N_SPROCKET)
        # return rollers under the top run, one over each bogie
        zt = IDLER_YZ[1] + PLAN.r_idler - 0.1
        for i in range(0, len(ROAD_Y), 2):
            yc = (ROAD_Y[i] + ROAD_Y[i + 1]) / 2
            w = k.empty("return_roller", (x, yc, zt), parent=root)
            k.cylinder("roller", 0.085, 0.3, (-0.15, 0, 0), RUN, segs=16, rot=(0, math.pi / 2, 0), parent=w,
                       bevel=0.01)
            k.cylinder("roller_cap", 0.04, 0.04, (sx * 0.16, 0, 0), "brass", segs=10, rot=(0, math.pi / 2, 0),
                       parent=w, bevel=False)
            _MOTION.wheel(w, -0.085)
            k.box("roller_arm", (0.08, 0.1, 0.3), (x - sx * 0.2, yc, zt + 0.1), "iron_black", parent=root,
                  bevel=False)
        xi = sx * (TRACK_X - TRACK_W / 2 - 0.07)
        for i in range(0, len(ROAD_Y), 2):
            y0, y1 = ROAD_Y[i], ROAD_Y[i + 1]
            yc = (y0 + y1) / 2
            zr = PLAN.z_road
            # bogie: a cast beam across both wheel hubs, a pivot boss, a coil spring up to the hull
            k.box("bogie", (0.1, (y0 - y1) + 0.22, 0.14), (xi, yc, zr), RUN, parent=root, bevel=0.02)
            k.cylinder("bogie_pivot", 0.09, 0.14, (xi - sx * 0.05, yc, zr + 0.08), "iron_black", segs=14,
                       rot=(0, math.pi / 2, 0), parent=root, bevel=False)
            k.box("spring_seat", (0.16, 0.24, 0.05), (xi - sx * 0.02, yc, zr + 0.2), RUN, parent=root, bevel=0.006)
            for j in range(5):
                k.torus("spring_coil", 0.07, 0.018, (xi - sx * 0.02, yc, zr + 0.26 + j * 0.065), "iron_forged",
                        parent=root, segs=14, tube_segs=4)
            k.box("spring_bracket", (0.2, 0.32, 0.18), (xi - sx * 0.04, yc, zr + 0.64), G, parent=root, bevel=0.02)
            # outer cast bogie bracket (refs): a post with arms to both hubs, bolted bosses
            xo = sx * (TRACK_X + TRACK_W / 2 + 0.06)
            k.beam("bogie_post", (xo, yc, zr + 0.12), (xo, yc, zr + 0.7), (0.1, 0.16), "iron_worn", parent=root,
                   bevel=0.012)
            k.box("bogie_head", (0.12, 0.28, 0.16), (xo, yc, zr + 0.66), "iron_worn", parent=root, bevel=0.015)
            for yy in (y0, y1):
                k.beam("bogie_arm", (xo, yc, zr + 0.16), (xo, yy, zr), (0.08, 0.1), "iron_worn", parent=root,
                       bevel=0.01)
                k.cylinder("hub_boss", 0.075, 0.06, (xo - sx * 0.03, yy, zr), "iron_worn", segs=14,
                           rot=(0, math.pi / 2, 0), parent=root, bevel=0.008)
            k.cylinder("bogie_pivot_out", 0.07, 0.08, (xo - sx * 0.04, yc, zr + 0.16), "iron_worn", segs=14,
                       rot=(0, math.pi / 2, 0), parent=root, bevel=0.008)
            for dz in (0.58, 0.72):
                for dy in (-0.08, 0.08):
                    k.cylinder("bolt", 0.022, 0.03, (xo + sx * 0.06, yc + dy, zr + dz), "iron_black", segs=6,
                               rot=(0, math.pi / 2, 0), parent=root, bevel=False)
            fx.rivets(k, root, (xi + sx * 0.06, yc - 0.12, zr + 0.64), (xi + sx * 0.06, yc + 0.12, zr + 0.64), 3,
                      (sx, 0, 0), r=0.024)


def _chassis(k, root):
    k.box("chassis", (1.9, 6.5, 0.62), (0, 0.0, 0.73), WORN, parent=root, bevel=0.02)
    k.box("deck", (3.06, 6.72, 0.06), (0, 0.0, DECK_Z), G, parent=root, bevel=0.008)
    for sx in (-1, 1):
        k.box("deck_lip", (0.05, 6.72, 0.12), (sx * 1.53, 0.0, DECK_Z - 0.06), WORN, parent=root, bevel=0.004)
        fx.rivets(k, root, (sx * 1.56, -3.2, DECK_Z - 0.06), (sx * 1.56, 3.2, DECK_Z - 0.06), 26, (sx, 0, 0),
                  r=0.022)
        k.box("mudguard_front", (TRACK_W + 0.04, 0.34, 0.03), (sx * TRACK_X, 3.62, 0.98), WORN, rot=(-0.5, 0, 0),
              parent=root, bevel=False)
        k.box("mudguard_rear", (TRACK_W + 0.04, 0.3, 0.03), (sx * TRACK_X, -3.62, 1.0), WORN, rot=(0.5, 0, 0), parent=root,
              bevel=False)
    k.box("bow_plate", (2.0, 0.08, 0.55), (0, 3.24, 0.75), G, rot=(-0.35, 0, 0), parent=root, bevel=0.01)
    for sx in (-1, 1):
        k.torus("tow_hook", 0.08, 0.024, (sx * 0.6, 3.36, 0.62), "iron_black", rot=(0, math.pi / 2, 0),
                parent=root, segs=12, tube_segs=5)


# ---------------------------------------------------------------------------
# front: the open timber frame and the gable the ram comes out of
POST_Y = (MID_Y + 0.08, FRONT_Y - 0.1)
EAVE_Z, APEX_Z, RAIL_Z = 2.27, 3.35, 2.27      # tall walls, steep roof (front view of the refs)
HOUSE_APEX_Z = 3.4
TIE_Y = (MID_Y + 0.42, MID_Y + 0.92)
ROOF_EAVE_Z = 2.25


def _front_frame(k, root):
    """Open timber frame: posts and rails with X braces up to the eaves, then an open
    gable skeleton (steel-shod rafters, the ridge beam the chains hang from), the same
    profile as the plated house behind it (references: side and front views)."""
    z0 = DECK_Z + 0.03
    for sx in (-1, 1):
        x = sx * 1.36
        for y in POST_Y:
            _timber(k, root, (x, y, z0), (x, y, EAVE_Z), 0.2)
            _corner_plate(k, root, (x + sx * 0.12, y, EAVE_Z - 0.1), sx)
            _corner_plate(k, root, (x + sx * 0.12, y, z0 + 0.12), sx)
        _timber(k, root, (x, MID_Y - 0.05, EAVE_Z), (x, FRONT_Y + 0.05, EAVE_Z), 0.22)
        _timber(k, root, (x, POST_Y[0], z0 + 0.1), (x, POST_Y[-1], z0 + 0.1), 0.17)
        for ya, yb in zip(POST_Y[:-1], POST_Y[1:]):
            za, zb = z0 + 0.2, EAVE_Z - 0.12
            _timber(k, root, (x, ya + 0.1, za), (x, yb - 0.1, zb), 0.12)
            _timber(k, root, (x, ya + 0.1, zb), (x, yb - 0.1, za), 0.12)
            _corner_plate(k, root, (x + sx * 0.075, (ya + yb) / 2, (za + zb) / 2), sx, size=(0.03, 0.24, 0.24))
    # open gable skeleton: a rafter pair over the house end, the ridge beam, steel shoes
    for sx in (-1, 1):
        a, b = (sx * 1.5, MID_Y + 0.12, EAVE_Z), (0, MID_Y + 0.12, APEX_Z)
        _timber(k, root, a, b, 0.18)
    _timber(k, root, (0, MID_Y, APEX_Z - 0.04), (0, FRONT_Y + 0.08, APEX_Z - 0.04), 0.22)
    k.box("ridge_shoe", (0.26, FRONT_Y - MID_Y + 0.1, 0.04), (0, (FRONT_Y + MID_Y) / 2, APEX_Z + 0.08), WORN,
          parent=root, bevel=0.004)
    fx.rivets(k, root, (0.0, MID_Y + 0.1, APEX_Z + 0.105), (0.0, FRONT_Y, APEX_Z + 0.105), 8, (0, 0, 1), r=0.024)
    _gable(k, root, FRONT_Y, front=True)


def _gable(k, root, y, front, eave=EAVE_Z, apex=APEX_Z):
    """Gable end at y: steel-shod timber rafters, a triangle plate with a red stripe, and
    (front) the face plate around the ram port with its oxblood band."""
    side = 1 if front else -1
    for sx in (-1, 1):
        a, b = (sx * 1.52, y, eave - 0.04), (0, y, apex + 0.04)
        _timber(k, root, a, b, 0.2)
        k.beam("rafter_shoe", (a[0], a[1], a[2] + 0.12), (b[0], b[1], b[2] + 0.12), (0.24, 0.04), WORN,
               parent=root, bevel=0.004)
        fx.rivets(k, root, (sx * 1.3, y + side * 0.11, eave + 0.16), (sx * 0.15, y + side * 0.11, apex - 0.0),
                  6, (0, side, 0), r=0.024)
    tri = [(-1.32, eave + 0.02), (1.32, eave + 0.02), (0, apex - 0.1)]
    k.prism("gable_plate", tri, 0.04, G, y=y - side * 0.04, parent=root, bevel=0.005)
    k.box("gable_stripe", (0.22, 0.01, apex - eave - 0.14), (0, y + side * -0.015, (eave + apex) / 2 - 0.04),
          BAND, parent=root, bevel=False)
    if not front:
        return
    # face plate round the ram port: four plates, port 0.6 x 0.55
    pz0, pz1, px = RAM_Z - 0.3, RAM_Z + 0.3, 0.32
    fy = y - 0.02
    k.box("face_plate", (2.6, 0.04, EAVE_Z - pz1), (0, fy, (EAVE_Z + pz1) / 2), G, parent=root, bevel=0.005)
    k.box("face_plate", (2.6, 0.04, pz0 - DECK_Z - 0.32), (0, fy, (pz0 + DECK_Z + 0.32) / 2), G, parent=root,
          bevel=0.005)
    for sx in (-1, 1):
        k.box("face_plate", (1.3 - px, 0.04, pz1 - pz0), (sx * (px + (1.3 - px) / 2), fy, RAM_Z), G, parent=root,
              bevel=0.005)
        k.box("face_band", (1.3 - px - 0.1, 0.012, 0.2), (sx * (px + (1.3 - px) / 2 + 0.03), fy + 0.026, RAM_Z + 0.1),
              BAND, parent=root, bevel=False)
    k.box("face_band_top", (2.5, 0.012, 0.16), (0, fy + 0.026, EAVE_Z - 0.16), BAND, parent=root, bevel=False)
    # port collar the beam slides through, riveted
    for dz, w, h in ((0.3, 0.74, 0.08), (-0.3, 0.74, 0.08)):
        k.box("port_collar", (w, 0.14, h), (0, fy + 0.05, RAM_Z + dz), "iron_forged", parent=root, bevel=0.01)
    for sx in (-1, 1):
        k.box("port_collar", (0.08, 0.14, 0.68), (sx * 0.33, fy + 0.05, RAM_Z), "iron_forged", parent=root,
              bevel=0.01)
    fx.rivets(k, root, (-1.2, fy + 0.025, EAVE_Z - 0.05), (1.2, fy + 0.025, EAVE_Z - 0.05), 14, (0, 1, 0), r=0.024)
    # open bottom under the plate: posts and knee braces down to the deck
    for sx in (-1, 1):
        _timber(k, root, (sx * 0.5, y - 0.05, DECK_Z + 0.03), (sx * 0.5, y - 0.05, DECK_Z + 0.34), 0.16)
        _timber(k, root, (sx * 1.3, y - 0.05, DECK_Z + 0.06), (sx * 0.58, y - 0.05, DECK_Z + 0.33), 0.12)


# ---------------------------------------------------------------------------
# ram beam, cylinders, crosshead, chains
def _ram(k, root):
    y0 = MID_Y - 0.3
    k.box("ram_beam", (0.34, RAM_TIP_Y - y0, 0.34), (0, (RAM_TIP_Y + y0) / 2, RAM_Z), "steel_worn", parent=root,
          bevel=0.03)
    for y in (3.75, 4.45):
        k.box("ram_hoop", (0.38, 0.1, 0.38), (0, y, RAM_Z), "iron_black", parent=root, bevel=0.01)
    k.box("ram_collar", (0.46, 0.14, 0.46), (0, RAM_TIP_Y, RAM_Z), "iron_forged", parent=root, bevel=0.02)
    # slide rails under the beam
    for sx in (-1, 1):
        k.box("slide_rail", (0.08, FRONT_Y - MID_Y, 0.1), (sx * 0.14, (FRONT_Y + MID_Y) / 2, RAM_Z - 0.23),
              "iron_black", parent=root, bevel=0.006)
        for y in (MID_Y + 0.3, MID_Y + 0.8, FRONT_Y - 0.2):
            k.box("rail_stand", (0.08, 0.1, RAM_Z - 0.28 - DECK_Z), (sx * 0.14, y, (RAM_Z - 0.28 + DECK_Z) / 2),
                  "iron_black", parent=root, bevel=False)
    # three steam cylinders (two low beside the beam, one high over it) and the crosshead
    xh = MID_Y + 0.92
    ce = MID_Y + 0.42
    cyls = [(-0.5, RAM_Z - 0.12, 0.16), (0.5, RAM_Z - 0.12, 0.16), (0.0, RAM_Z + 0.42, 0.13)]
    for x, z, r in cyls:
        k.tube("steam_cylinder", (x, MID_Y - 0.5, z), (x, ce, z), r, "iron_forged", parent=root, segs=22)
        for y in (MID_Y + 0.06, ce - 0.04):
            k.cylinder("cyl_flange", r + 0.035, 0.06, (x, y - 0.03, z), WORN, segs=22, rot=(-math.pi / 2, 0, 0),
                       parent=root, bevel=False)
        k.tube("cyl_band", (x, MID_Y + 0.2, z), (x, MID_Y + 0.28, z), r + 0.012, "brass", parent=root, segs=22,
               bevel=False)
        k.tube("piston_rod", (x, ce, z), (x, xh, z), 0.045, "steel_cable", parent=root, segs=12)
        k.tube("rod_gland", (x, ce, z), (x, ce + 0.1, z), 0.07, "brass", parent=root, segs=12)
    k.box("crosshead", (1.24, 0.22, 0.26), (0, xh, RAM_Z - 0.12), "iron_black", parent=root, bevel=0.015)
    k.box("crosshead_lug", (0.22, 0.22, 0.62), (0, xh, RAM_Z + 0.15), "iron_black", parent=root, bevel=0.015)
    fx.gauge(k, root, (0.28, MID_Y + 0.3, RAM_Z + 0.62), (0, 0.6, 1), r=0.07)
    k.hose("steam_pipe", [(0.5, MID_Y + 0.2, RAM_Z + 0.06), (0.62, MID_Y + 0.4, RAM_Z + 0.4),
                          (0.3, MID_Y + 0.5, RAM_Z + 0.55), (0.0, MID_Y + 0.4, RAM_Z + 0.56)], 0.035, "brass",
           parent=root)
    k.hose("steam_pipe", [(-0.5, MID_Y + 0.2, RAM_Z + 0.06), (-0.62, MID_Y + 0.4, RAM_Z + 0.4),
                          (-0.3, MID_Y + 0.5, RAM_Z + 0.55), (0.0, MID_Y + 0.4, RAM_Z + 0.56)], 0.035, "copper",
           parent=root)
    # chains from the cross ties down to the beam
    for y in TIE_Y:
        for sx in (-1, 1):
            _chain(k, root, (sx * 0.12, y, APEX_Z - 0.15), (sx * 0.12, y, RAM_Z + 0.2))
        k.box("chain_clamp", (0.4, 0.12, 0.06), (0, y, RAM_Z + 0.19), "iron_black", parent=root, bevel=False)


def _blob(k, name, elems, mat, parent, res=0.022):
    """Organic cast shape: metaball ellipsoids (centre, half sizes, (rx, ry, rz) radians)
    turned into a smooth mesh."""
    import bpy
    from mathutils import Euler
    mb = bpy.data.metaballs.new(name + "_mb")
    mb.resolution = res
    mb.render_resolution = res
    tmp = bpy.data.objects.new(name + "_mb", mb)
    k.collection.objects.link(tmp)
    for c, size, rot in elems:
        e = mb.elements.new(type="ELLIPSOID")
        e.co = c
        e.radius = 1.0
        # an ellipsoid element's surface lies at about 0.56 of its size (threshold 0.6,
        # stiffness 2): scale so `size` is the half size actually seen
        e.size_x, e.size_y, e.size_z = (v / 0.56 for v in size)
        e.rotation = Euler(rot).to_quaternion()
        e.stiffness = 2.0
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    obj = bpy.data.objects.new(name, me)
    obj = k._finish(obj, mat, bevel=False, parent=parent, outline=False) or obj
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def _bull(k, root):
    """Cast steel bull's head on the end of the beam (refs: long face, broad muzzle with
    nostrils, heavy brow, ears out to the sides, horns sweeping out then forward and up),
    on a bolted square flange."""
    fy = RAM_TIP_Y + 0.08
    k.box("head_flange", (0.62, 0.08, 0.62), (0, fy, RAM_Z), "iron_forged", parent=root, bevel=0.015)
    for t in (-0.2, 0.0, 0.2):
        for sd in (-1, 1):
            for x, z in ((t, sd * 0.26), (sd * 0.26, t)):
                k.cylinder("bolt", 0.026, 0.03, (x, fy + 0.04, RAM_Z + z), "iron_black", segs=6,
                           rot=(-math.pi / 2, 0, 0), parent=root, bevel=False)
    bull = k.empty("bull", (0, fy + 0.04, RAM_Z - 0.1), parent=root)
    bull.rotation_euler = (math.radians(-14), 0, 0)          # nose down a little
    bull.scale = (1.35, 1.0, 1.3)                            # a broad, heavy head (front view of the refs)
    E = []
    E.append(((0, 0.12, 0.02), (0.27, 0.22, 0.27), (0, 0, 0)))          # neck stub on the flange
    E.append(((0, 0.3, 0.1), (0.27, 0.24, 0.25), (0, 0, 0)))            # cranium
    E.append(((0, 0.5, 0.02), (0.22, 0.3, 0.2), (-0.35, 0, 0)))         # long face
    E.append(((0, 0.78, -0.12), (0.19, 0.16, 0.15), (0, 0, 0)))         # muzzle
    E.append(((0, 0.47, -0.12), (0.2, 0.22, 0.13), (0, 0, 0)))          # jaw and cheeks
    E.append(((0, 0.33, 0.3), (0.25, 0.1, 0.07), (0, 0, 0)))            # poll between the horns
    for sx in (-1, 1):
        E.append(((sx * 0.17, 0.48, 0.15), (0.07, 0.09, 0.06), (0, 0, 0)))   # brow over the eye
        E.append(((sx * 0.1, 0.86, -0.1), (0.07, 0.06, 0.07), (0, 0, 0)))    # nostril wing
    _blob(k, "bull_head", E, "steel_cast", bull)
    for sx in (-1, 1):
        k.cylinder("bull_nostril", 0.035, 0.03, (sx * 0.1, 0.915, -0.1), "iron_black", segs=10,
                   rot=(-math.pi / 2, 0, 0), parent=bull, bevel=False)
        eye = k.lathe("bull_eye", [(0.0, 0.035), (0.02, 0.03), (0.035, 0.0)], "black_gloss", segs=12,
                      loc=(sx * 0.2, 0.47, 0.09), rot=(0, 0, -sx * math.pi / 2), parent=bull)
        ear = _blob(k, "bull_ear", [((0, 0, 0), (0.13, 0.05, 0.07), (0, 0, 0)),
                                    ((sx * 0.06, 0.0, -0.01), (0.07, 0.035, 0.05), (0, 0, 0))], "steel_cast", bull)
        ear.location = (sx * 0.32, 0.3, 0.12)
        ear.rotation_euler = (0.3, sx * 0.35, sx * -0.4)
        # horn: out from the poll, then forward and up to a point; a band at the root
        pts = [(sx * 0.2, 0.3, 0.3), (sx * 0.36, 0.3, 0.32), (sx * 0.49, 0.35, 0.36), (sx * 0.56, 0.45, 0.44),
               (sx * 0.55, 0.55, 0.55), (sx * 0.49, 0.62, 0.64)]
        radii = (0.075, 0.064, 0.052, 0.038, 0.022, 0.005)
        for (p0, p1), (r0, r1) in zip(zip(pts[:-1], pts[1:]), zip(radii[:-1], radii[1:])):
            k.tube("bull_horn", p0, p1, r0, "steel_cast", radius_end=r1, parent=bull, segs=16, bevel=False)
        k.tube("horn_ring", (sx * 0.26, 0.3, 0.31), (sx * 0.3, 0.3, 0.315), 0.084, "iron_black",
               parent=bull, segs=16, bevel=False)


# ---------------------------------------------------------------------------
# middle: the riveted gable house
def _house(k, root):
    z0 = DECK_Z + 0.03
    ln = MID_Y - REAR_Y
    yc = (MID_Y + REAR_Y) / 2
    for sx in (-1, 1):
        x = sx * 1.36
        # timber truss under the eaves, as on the front frame
        for y in (REAR_Y + 0.1, yc, MID_Y - 0.08):
            _timber(k, root, (x, y, z0), (x, y, ROOF_EAVE_Z), 0.2)
        _timber(k, root, (x, REAR_Y, RAIL_Z), (x, MID_Y, RAIL_Z), 0.17)
        _timber(k, root, (x, REAR_Y, z0 + 0.1), (x, MID_Y, z0 + 0.1), 0.17)
        for ya, yb in ((REAR_Y + 0.1, yc), (yc, MID_Y - 0.08)):
            za, zb = z0 + 0.18, RAIL_Z - 0.08
            _timber(k, root, (x, ya + 0.1, za), (x, yb - 0.1, zb), 0.12)
            _timber(k, root, (x, ya + 0.1, zb), (x, yb - 0.1, za), 0.12)
            _corner_plate(k, root, (x + sx * 0.075, (ya + yb) / 2, (za + zb) / 2), sx, size=(0.03, 0.24, 0.24))
        for y in (REAR_Y + 0.1, yc, MID_Y - 0.08):
            for z in (z0 + 0.12, RAIL_Z - 0.06):
                _corner_plate(k, root, (x + sx * 0.12, y, z), sx)
        # inner wall plate behind the truss (crew compartment)
        k.box("house_wall", (0.04, ln, ROOF_EAVE_Z + 0.2 - z0), (sx * 1.2, yc, (ROOF_EAVE_Z + 0.2 + z0) / 2), WORN, parent=root,
              bevel=False)
        # roof side: a frame lying on the slope, plate, cross bands, rivets, emblem
        run, rise = 1.6, HOUSE_APEX_Z - ROOF_EAVE_Z + 0.06
        slope = math.atan2(rise, run)
        w = math.hypot(run, rise)
        r = k.empty("roof_side", (sx * run / 2, yc, ROOF_EAVE_Z + rise / 2), parent=root)
        r.rotation_euler = (0, sx * slope, 0)
        k.box("roof_plate", (w, ln + 0.3, 0.05), (0, 0, 0), G, parent=r, bevel=0.008)
        k.box("roof_band", (w, 0.4, 0.012), (0, ln / 2 - 0.45, 0.03), BAND, parent=r, bevel=False)
        k.box("roof_band", (0.36, ln + 0.3, 0.012), (-sx * 0.05, 0, 0.03), BAND, parent=r, bevel=False)
        for dx in (-w / 2 + 0.06, w / 2 - 0.06):
            fx.rivets(k, r, (dx, -ln / 2 - 0.1, 0.03), (dx, ln / 2 + 0.1, 0.03), 13, (0, 0, 1), r=0.024)
        for dy in (-ln / 2 - 0.08, -ln / 6, ln / 6, ln / 2 + 0.08):
            k.box("roof_strap", (w, 0.1, 0.02), (0, dy, 0.035), WORN, parent=r, bevel=0.004)
            fx.rivets(k, r, (-w / 2 + 0.1, dy, 0.05), (w / 2 - 0.1, dy, 0.05), 9, (0, 0, 1), r=0.024)
        for dx in (-w / 2 + 0.04, w / 2 - 0.04):
            k.box("roof_edge", (0.08, ln + 0.3, 0.02), (dx, 0, 0.035), WORN, parent=r, bevel=0.004)
        em = fx.emblem(k, r, (-sx * 0.05, -0.2, 0.045), (0, 0, 1), r=0.44)
        em.rotation_euler = (0, 0, -sx * 0.7)       # spear on the diagonal, as in the refs
        k.box("eave_beam", (0.16, ln + 0.34, 0.14), (sx * 1.5, yc, ROOF_EAVE_Z - 0.04), WOOD, parent=root,
              bevel=0.012)
    k.box("ridge_cap", (0.2, ln + 0.36, 0.1), (0, yc, HOUSE_APEX_Z + 0.07), WORN, parent=root, bevel=0.01)
    _gable(k, root, MID_Y, front=False, eave=ROOF_EAVE_Z, apex=HOUSE_APEX_Z)
    _gable(k, root, REAR_Y + 0.02, front=False, eave=ROOF_EAVE_Z, apex=HOUSE_APEX_Z)
    k.box("house_front", (2.5, 0.04, ROOF_EAVE_Z - z0), (0, MID_Y - 0.02, (ROOF_EAVE_Z + z0) / 2), WORN, parent=root,
          bevel=False)
    # stack on the ridge, smoke-blackened, a gauge and two brass whistles at the front
    k.cylinder("stack_flange", 0.22, 0.06, (0.32, yc + 0.35, HOUSE_APEX_Z - 0.38), "iron_black", segs=20,
               rot=(0, 0.75, 0), parent=root, bevel=False)
    fx.stack(k, root, (0.32, yc + 0.35, HOUSE_APEX_Z - 0.38), 0.4, r=0.15)
    for sx in (-1, 1):
        k.tube("whistle", (sx * 0.5, MID_Y - 0.12, HOUSE_APEX_Z - 0.45), (sx * 0.5, MID_Y - 0.12, HOUSE_APEX_Z - 0.2), 0.03,
               "brass", parent=root, segs=10)
        k.cylinder("whistle_bell", 0.045, 0.12, (sx * 0.5, MID_Y - 0.12, HOUSE_APEX_Z - 0.2), "brass", segs=12,
                   parent=root, bevel=False)


# ---------------------------------------------------------------------------
# rear: boiler box with the coal bunker
def _sec(w, zs, wt, zt):
    return [(0.0, DECK_Z), (w, DECK_Z), (w, zs), (wt, zt), (0.0, zt)]


def _boiler(k, root):
    y1 = REAR_Y + 0.04
    sections = [(-3.42, _sec(1.42, 1.58, 1.0, 2.06)), (-3.2, _sec(1.5, 1.7, 1.08, 2.32)),
                (y1, _sec(1.5, 1.7, 1.08, 2.32))]
    vehicle.hull(k, "boiler_box", sections, G, root)
    for sx in (-1, 1):
        fx.rivets(k, root, (sx * 1.52, -3.15, 1.66), (sx * 1.52, y1 - 0.05, 1.66), 16, (sx, 0, 0), r=0.024)
        fx.rivets(k, root, (sx * 1.1, -3.15, 2.33), (sx * 1.1, y1 - 0.05, 2.33), 16, (sx, 0, 1), r=0.024)
        fx.rivets(k, root, (sx * 1.52, -3.15, DECK_Z + 0.06), (sx * 1.52, y1 - 0.05, DECK_Z + 0.06), 16, (sx, 0, 0),
                  r=0.024)
        # side hatch with hinges, two grab handles, a small vent plate
        k.box("side_hatch", (0.03, 0.62, 0.36), (sx * 1.515, -1.75, 1.33), WORN, parent=root, bevel=0.01)
        for z in (1.22, 1.44):
            k.cylinder("hatch_hinge", 0.025, 0.1, (sx * 1.535, -2.08, z), "brass", segs=8, parent=root, bevel=False)
        for y in (-2.25, -2.75):
            k.hose("grab_handle", [(sx * 1.5, y - 0.18, 1.96), (sx * 1.56, y - 0.12, 2.0), (sx * 1.56, y + 0.12, 2.0),
                                   (sx * 1.5, y + 0.18, 1.96)], 0.015, "iron_black", parent=root)
        k.box("vent_plate", (0.03, 0.4, 0.14), (sx * 1.515, -2.5, 1.32), "iron_black", parent=root, bevel=False)
        for i in range(4):
            k.box("vent_slot", (0.035, 0.34, 0.012), (sx * 1.52, -2.5, 1.28 + i * 0.028), "iron_forged", parent=root,
                  bevel=False)
        # exhaust stubs out of the rear plate
        k.tube("exhaust", (sx * 0.95, -3.3, 1.62), (sx * 0.95, -3.62, 1.62), 0.08, "iron_forged", parent=root,
               segs=14)
        k.torus("exhaust_ring", 0.085, 0.012, (sx * 0.95, -3.62, 1.62), "iron_black", rot=(math.pi / 2, 0, 0),
                parent=root, segs=14, tube_segs=4)
        # rear stowage lockers
        k.box("locker", (0.62, 0.3, 0.32), (sx * 0.48, -3.55, 1.25), WORN, parent=root, bevel=0.012)
        k.box("locker_latch", (0.08, 0.02, 0.06), (sx * 0.48, -3.71, 1.3), "brass", parent=root, bevel=False)
    # coal bunker: open box in the roof, heaped coal, bar grille over it
    bx, by0, by1, bz = 0.82, -2.78, REAR_Y - 0.3, 2.32
    for sx in (-1, 1):
        k.box("bunker_wall", (0.06, by1 - by0, 0.2), (sx * bx, (by0 + by1) / 2, bz + 0.06), WORN, parent=root,
              bevel=0.006)
    for y in (by0, by1):
        k.box("bunker_wall", (2 * bx, 0.06, 0.2), (0, y, bz + 0.06), WORN, parent=root, bevel=0.006)
    rnd = random.Random(7)
    for i in range(170):
        x = rnd.uniform(-bx + 0.08, bx - 0.08)
        y = rnd.uniform(by0 + 0.08, by1 - 0.08)
        s = rnd.uniform(0.07, 0.14)
        k.box("coal", (s, s * rnd.uniform(0.7, 1.2), s * 0.8), (x, y, bz + 0.04 + rnd.uniform(0, 0.08)),
              "black_gloss" if i % 3 == 0 else "slate", rot=(rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3)),
              parent=root, bevel=0.015)
    # flat bar grid over the bunker (refs): a riveted frame, bars both ways
    gz = bz + 0.17
    for sx in (-1, 1):
        k.box("grille_frame", (0.07, by1 - by0, 0.05), (sx * bx, (by0 + by1) / 2, gz), "iron_black", parent=root,
              bevel=0.005)
    for y in (by0, by1):
        k.box("grille_frame", (2 * bx + 0.07, 0.07, 0.05), (0, y, gz), "iron_black", parent=root, bevel=0.005)
    n = 9
    for i in range(1, n):
        x = -bx + i * 2 * bx / n
        k.box("grille_bar", (0.025, by1 - by0, 0.03), (x, (by0 + by1) / 2, gz + 0.005), "iron_black", parent=root,
              bevel=False)
    n = 7
    for i in range(1, n):
        y = by0 + i * (by1 - by0) / n
        k.box("grille_bar", (2 * bx, 0.025, 0.03), (0, y, gz + 0.012), "iron_black", parent=root, bevel=False)
    k.box("toolbox", (0.7, 0.45, 0.4), (0.3, -3.1, 2.2), WORN, parent=root, bevel=0.015)
    k.box("toolbox_lid", (0.72, 0.47, 0.04), (0.3, -3.1, 2.41), G, parent=root, bevel=0.006)
    for x in (0.05, 0.55):
        k.hose("toolbox_handle", [(x, -3.1, 2.43), (x, -3.1, 2.5), (x + 0.1, -3.1, 2.5), (x + 0.1, -3.1, 2.43)],
               0.012, "iron_black", parent=root)
    k.tube("rear_exhaust", (-0.55, -3.25, 2.15), (-0.55, -3.7, 2.12), 0.09, "iron_forged", parent=root, segs=14)
    # rear timber bumper frame
    for sx in (-1, 1):
        _timber(k, root, (sx * 1.3, -3.5, 0.55), (sx * 1.3, -3.5, 1.08), 0.18)
        _timber(k, root, (sx * 1.3, -3.5, 0.6), (sx * 0.4, -3.5, 1.0), 0.12)
    _timber(k, root, (-1.42, -3.56, 0.66), (1.42, -3.56, 0.66), 0.2)
    k.box("bumper_shoe", (2.9, 0.04, 0.12), (0, -3.68, 0.66), WORN, parent=root, bevel=0.004)
    fx.gauge(k, root, (0.6, -3.29, 1.72), (0, -1, 0.3), r=0.06)
