"""Armoured car of the Iron Concord (bg: „Бронекола“, game id `armorcar`): a fast four-
wheeled scout that hunts the guns and sprays them with a machine gun. Real size 5.4 x
2.1 m, 2.6 m to the turret roof.

Matched one to one to the user's Gemini reference (art-briefs/new-enemies-gemini/
armorcar.jpg, 2026-12-07), measured off its side view (68 px/m):
- a long flat-topped armoured bonnet with a brass-rimmed radiator, louvres on its sides
  and a red line along its top edges; headlamps on the front mudguards;
- a taller fighting compartment behind it with a sloped front plate, two vision hatches,
  a side door with brass hinges, the emblem behind the door, and a short rear deck
  sloping down to the tail;
- a tall drum turret with a red band, a round roof hatch and rivet rows, a long
  machine gun with a perforated brass cooling jacket;
- flowing mudguards over four dished disc wheels on smooth tyres, the front ones
  running back into wooden running boards; a spare wheel standing across the tail
  between two rust-red boxes.

Colour: the reference's grey-green (user 2026-12-07: "exactly like the picture").

Movement: wheels roll (4 frames; the 6 disc holes repeat every 1/6 turn).
"""
import math

from .. import materials_photoreal as mp
from ..geo import Kit
from . import faction as fx
from . import vehicle

SPRITE_FRAME_M = 12.0
LENGTH_M = 5.4
RADIUS_M = 2.7
G, WORN = "paint_car_green", "paint_car_green_worn"
R_WHEEL, WHEEL_X, TYRE_W = 0.46, 0.8, 0.2
AXLES = (2.0, -1.75)
HOLES = 6
MOVE_FRAMES = 4
MOVE_KIND = "wheels"
MOVE_CYCLE_M = 2 * math.pi * R_WHEEL / HOLES
_MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)
CAB_Z = 1.86            # roof of the fighting compartment
TUR = (0.0, -0.45)      # turret centre (x, y)
TUR_R, TUR_H = 0.64, 0.68


def set_move_frame(f, scene=None):
    _MOTION.set(f)


def build(style, level=1):
    global _MOTION
    _MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)
    k = Kit(style)
    root = k.empty("armorcar")
    mp.set_reference(root)
    for sx in (-1, 1):
        for y in AXLES:
            _wheel(k, root, (sx * WHEEL_X, y, R_WHEEL), sx)
    _chassis(k, root)
    _hull(k, root)
    _mudguards(k, root)
    _turret(k, root)
    _tail(k, root)
    return root, root


# ---------------------------------------------------------------------------
def _wheel(k, parent, loc, sx, motion=True):
    """Dished steel disc wheel on a smooth road tyre with fine ribs."""
    r, h = R_WHEEL, TYRE_W / 2
    w = k.empty("wheel", loc, parent=parent)
    k.lathe("tyre", [(-h, r * 0.66), (-h - 0.015, r * 0.8), (-h + 0.01, r * 0.95), (-h * 0.5, r), (h * 0.5, r),
                     (h - 0.01, r * 0.95), (h + 0.015, r * 0.8), (h, r * 0.66)], "tyre", segs=48,
            rot=vehicle.AXLE_X, parent=w)
    for i in range(3):
        vehicle.ring_lathe(k, "tyre_rib", [(-h * 0.6 + i * h * 0.6 - 0.008, r + 0.002), (-h * 0.6 + i * h * 0.6 + 0.008,
                                                                                         r + 0.002),
                                           (-h * 0.6 + i * h * 0.6 + 0.008, r - 0.01),
                                           (-h * 0.6 + i * h * 0.6 - 0.008, r - 0.01)], "tyre", segs=48,
                           rot=vehicle.AXLE_X, parent=w)
    o = sx
    # dish: rim lip, conical disc, raised hub
    k.lathe("disc", [(0.0, 0.0), (0.0, r * 0.68), (o * 0.03, r * 0.66), (o * 0.05, r * 0.6), (o * 0.06, r * 0.36),
                     (o * 0.1, r * 0.3), (o * 0.11, 0.0)], G, segs=40, rot=vehicle.AXLE_X, parent=w)
    k.torus("rim_lip", r * 0.665, 0.012, (o * 0.035, 0, 0), WORN, rot=(0, math.pi / 2, 0), parent=w, segs=40,
            tube_segs=6)
    for i in range(HOLES):
        a = 2 * math.pi * (i + 0.5) / HOLES
        k.cylinder("disc_hole", r * 0.075, 0.02, (o * 0.058, r * 0.48 * math.cos(a), r * 0.48 * math.sin(a)),
                   "iron_black", segs=12, rot=(0, o * math.pi / 2, 0), parent=w, bevel=False)
        b = a - math.pi / HOLES
        k.cylinder("lug_nut", 0.016, 0.03, (o * 0.115, r * 0.22 * math.cos(b), r * 0.22 * math.sin(b)),
                   "steel_worn", segs=6, rot=(0, o * math.pi / 2, 0), parent=w, bevel=False)
    k.cylinder("hub_cap", r * 0.15, 0.07, (o * 0.1, 0, 0), WORN, segs=18, rot=(0, o * math.pi / 2, 0), parent=w,
               bevel=0.008, radius_top=r * 0.12)
    k.cylinder("hub_nut", r * 0.05, 0.03, (o * 0.17, 0, 0), "steel_worn", segs=6, rot=(0, o * math.pi / 2, 0), parent=w,
               bevel=False)
    if motion:
        _MOTION.wheel(w, r)
    return w


def _chassis(k, root):
    for sx in (-1, 1):
        k.box("frame_rail", (0.1, 4.9, 0.16), (sx * 0.5, 0.0, 0.55), "iron_black", parent=root, bevel=0.008)
        for y in AXLES:
            k.box("leaf_spring", (0.08, 0.95, 0.07), (sx * 0.55, y, 0.46), "iron_black", parent=root, bevel=0.01)
    for y in AXLES:
        k.tube("axle", (-WHEEL_X, y, R_WHEEL), (WHEEL_X, y, R_WHEEL), 0.045, "iron_black", parent=root, segs=10)
    k.box("sump", (0.6, 2.6, 0.2), (0, 0.6, 0.42), "iron_black", parent=root, bevel=0.02)


def _hull(k, root):
    def sec(zb, xb, xs, zs, xt, zt):
        return [(0.0, zb), (xb, zb), (xs, zs), (xt, zt), (0.0, zt + 0.015)]
    bonnet_f = sec(0.66, 0.5, 0.52, 1.36, 0.44, 1.44)
    bonnet_r = sec(0.62, 0.56, 0.58, 1.5, 0.5, 1.6)
    cab = sec(0.6, 0.84, 0.86, 1.3, 0.8, CAB_Z)
    tail = sec(0.72, 0.8, 0.82, 1.3, 0.74, 1.58)
    vehicle.hull(k, "bonnet", [(0.92, bonnet_r), (2.36, bonnet_f)], G, root, bevel=0.012)
    # fighting compartment: the front plate slopes back from the bonnet to the roof
    cab_front = sec(0.6, 0.84, 0.86, 1.3, 0.8, 1.62)
    vehicle.hull(k, "cab", [(-2.3, tail), (-1.18, cab), (0.66, cab), (0.97, cab_front)], G, root, bevel=0.012)
    k.box("cab_roof", (1.64, 1.84, 0.04), (0, -0.26, CAB_Z + 0.02), WORN, parent=root, bevel=0.008)
    # radiator: brass shell, dark grille with vertical bars, starting handle
    k.box("radiator_shell", (0.9, 0.07, 0.74), (0, 2.39, 1.03), "brass", parent=root, bevel=0.03)
    k.box("radiator_core", (0.74, 0.03, 0.6), (0, 2.43, 1.03), "iron_black", parent=root, bevel=False)
    for i in range(13):
        k.box("grille_bar", (0.018, 0.03, 0.58), (-0.33 + i * 0.055, 2.445, 1.03), "gunmetal", parent=root,
              bevel=False)
    k.box("radiator_cap", (0.1, 0.1, 0.06), (0, 2.37, 1.4), "brass", parent=root, bevel=0.01)
    k.tube("crank", (0, 2.44, 0.66), (0, 2.62, 0.62), 0.015, "steel_worn", parent=root, segs=6, bevel=False)
    for sx in (-1, 1):
        # red line along the bonnet's top edge, louvres on its side
        k.hose("bonnet_line", [(sx * 0.505, 0.95, 1.585), (sx * 0.47, 2.34, 1.43)], 0.022, fx.RED, parent=root)
        for g in range(2):
            for i in range(7):
                y = 1.15 + g * 0.5 + i * 0.055
                t = (y - 0.92) / 1.44
                xs = 0.58 - 0.06 * t
                k.box("louvre", (0.025, 0.035, 0.3), (sx * (xs + 0.012), y, 1.1), "iron_black", parent=root,
                      rot=(0, 0, sx * 0.3), bevel=False)
        fx.rivets(k, root, (sx * 0.59, 0.97, 0.68), (sx * 0.54, 2.3, 0.7), 10, (sx, 0, 0), r=0.011)
        fx.rivets(k, root, (sx * 0.59, 0.97, 1.48), (sx * 0.53, 2.3, 1.34), 10, (sx, 0, 0), r=0.011)
        # cab side: door, hinges, handle, emblem, rivet rows, vision flap
        k.box("door", (0.025, 0.55, 0.82), (sx * 0.865, 0.15, 1.22), WORN, parent=root, bevel=0.006)
        for z in (0.95, 1.55):
            k.cylinder("hinge", 0.022, 0.12, (sx * 0.885, 0.43, z), "brass", segs=10, parent=root, bevel=False)
        k.box("door_handle", (0.03, 0.12, 0.025), (sx * 0.885, -0.08, 1.22), "brass", parent=root, bevel=False)
        k.box("door_flap", (0.03, 0.32, 0.08), (sx * 0.875, 0.15, 1.58), "iron_black", parent=root, bevel=0.004)
        fx.emblem(k, root, (sx * 0.875, -0.55, 1.38), (sx, 0, 0), r=0.2)
        for z in (0.68, 1.8):
            fx.rivets(k, root, (sx * 0.87, -1.15, z), (sx * 0.87, 0.65, z), 14, (sx, 0, 0), r=0.012)
        for y in (-1.15, -0.15, 0.45, 0.65):
            fx.rivets(k, root, (sx * 0.87, y, 0.7), (sx * 0.87, y, 1.78), 7, (sx, 0, 0), r=0.012)
        # brass side lamp on the cab corner, headlamp on the front mudguard
        # brass extinguisher on the cab's front corner, two small lamps on the rear quarter
        k.cylinder("extinguisher", 0.045, 0.5, (sx * 0.92, -1.05, 0.95), "brass", segs=14, parent=root, bevel=0.01)
        k.cylinder("ext_cap", 0.025, 0.08, (sx * 0.92, -1.05, 1.45), "brass", segs=10, parent=root, bevel=False)
        for dy in (-0.08, 0.08):
            k.cylinder("quarter_lamp", 0.045, 0.05, (sx * 0.83, -1.5 + dy, 1.32), "brass", segs=14,
                       rot=(0, sx * math.pi / 2, 0), parent=root, bevel=0.005)
        k.lathe("side_lamp", [(-0.06, 0.0), (-0.05, 0.05), (0.0, 0.06), (0.03, 0.0)], "brass", segs=16,
                loc=(sx * 0.9, 0.75, 1.55), parent=root)
    # front plate of the compartment: two vision hatches
    for sx in (-1, 1):
        k.box("vision_hatch", (0.34, 0.03, 0.16), (sx * 0.33, 0.8, 1.74), WORN, rot=(-0.55, 0, 0), parent=root,
              bevel=0.006)
        k.box("vision_slit", (0.26, 0.03, 0.025), (sx * 0.33, 0.82, 1.74), "iron_black", rot=(-0.55, 0, 0),
              parent=root, bevel=False)
    fx.rivets(k, root, (-0.75, 0.94, 1.64), (0.75, 0.94, 1.64), 10, (0, 1, 0.5), r=0.011)


def _mudguards(k, root):
    rf = R_WHEEL + 0.1

    def arc(yc, a0, a1, n):
        return [(yc + rf * math.cos(math.radians(a)), R_WHEEL + rf * math.sin(math.radians(a)))
                for a in [a0 + (a1 - a0) * i / n for i in range(n + 1)]]
    yf, yr = AXLES
    for sx in (-1, 1):
        front = [(yf + 0.62, R_WHEEL + 0.02)] + arc(yf, 20, 172, 14) + [(yf - 0.72, 0.52), (yf - 0.95, 0.5)]
        vehicle.sheet(k, "mudguard", front, sx * (WHEEL_X + 0.02), 0.3, G, root, segs=6)
        rear = [(yr + 0.9, 0.5), (yr + 0.72, 0.52)] + arc(yr, 8, 165, 14) + [(yr - 0.7, R_WHEEL + 0.05)]
        vehicle.sheet(k, "mudguard", rear, sx * (WHEEL_X + 0.02), 0.3, G, root, segs=6)
        # wooden running board with iron edging between the mudguards
        y0, y1 = yr + 0.92, yf - 0.94
        for i in range(3):          # three planks with gaps
            k.box("running_board", (0.1, y1 - y0, 0.04), (sx * (WHEEL_X - 0.09 + i * 0.11), (y0 + y1) / 2, 0.5),
                  "timber_raw", parent=root, bevel=0.006)
        k.box("board_edge", (0.02, y1 - y0, 0.06), (sx * (WHEEL_X + 0.17), (y0 + y1) / 2, 0.5), "iron_black",
              parent=root, bevel=False)
        for y in (y0 + 0.4, (y0 + y1) / 2, y1 - 0.4):
            k.box("board_bracket", (0.3, 0.05, 0.12), (sx * (WHEEL_X - 0.05), y, 0.52), "iron_black", parent=root,
                  bevel=False)
        # headlamp on the front mudguard
        lx, ly = sx * (WHEEL_X - 0.12), yf + 0.42
        k.tube("lamp_stalk", (lx, ly, 1.0), (lx, ly, 1.12), 0.02, "iron_black", parent=root, segs=8, bevel=False)
        k.lathe("headlamp", [(-0.12, 0.0), (-0.1, 0.085), (0.0, 0.11), (0.04, 0.0)], "brass", segs=20,
                loc=(lx, ly, 1.2), parent=root)
        k.cylinder("lamp_glass", 0.095, 0.01, (lx, ly + 0.045, 1.2), "glass", segs=20, rot=(-math.pi / 2, 0, 0),
                   parent=root, bevel=False)


def _turret(k, root):
    t = k.empty("turret", (TUR[0], TUR[1], CAB_Z), parent=root)
    k.cylinder("turret_ring", TUR_R + 0.06, 0.06, (0, 0, 0.0), WORN, segs=40, parent=t, bevel=0.01)
    k.cylinder("turret_body", TUR_R, TUR_H, (0, 0, 0.05), G, segs=48, parent=t, bevel=0.015)
    k.cylinder("turret_band", TUR_R + 0.004, 0.13, (0, 0, 0.05 + TUR_H * 0.55 - 0.065), fx.RED, segs=48, parent=t,
               bevel=False)
    k.cylinder("turret_roof", TUR_R - 0.01, 0.04, (0, 0, TUR_H + 0.05), WORN, segs=48, parent=t, bevel=0.01)
    k.cylinder("hatch", 0.22, 0.04, (0.15, -0.18, TUR_H + 0.09), G, segs=24, parent=t, bevel=0.008)
    k.box("hatch_hinge", (0.08, 0.12, 0.03), (0.15, -0.42, TUR_H + 0.1), "brass", parent=t, bevel=False)
    k.cylinder("vent", 0.07, 0.05, (-0.25, 0.2, TUR_H + 0.09), "iron_black", segs=12, parent=t, bevel=False)
    for z in (0.1, TUR_H - 0.02):
        for i in range(28):
            a = 2 * math.pi * i / 28
            k.cylinder("rivet", 0.012, 0.012, (TUR_R * math.cos(a), TUR_R * math.sin(a), z + 0.05), "steel_worn",
                       segs=6, rot=(math.pi / 2, 0, a + math.pi / 2), parent=t, bevel=False)
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.3
        k.box("seam", (0.008, 0.012, TUR_H - 0.1), ((TUR_R + 0.002) * math.cos(a), (TUR_R + 0.002) * math.sin(a),
                                                   TUR_H / 2 + 0.05), WORN, rot=(0, 0, a), parent=t, bevel=False)
    # machine gun: ball mount, perforated brass cooling jacket, long barrel
    zg = 0.31
    k.lathe("ball_mount", [(-0.14, 0.0), (-0.11, 0.12), (0.0, 0.16), (0.11, 0.12), (0.14, 0.0)], "brass", segs=24,
            loc=(0, TUR_R - 0.02, zg), parent=t)
    y0, y1 = TUR_R + 0.12, TUR_R + 0.9
    k.tube("jacket", (0, y0, zg), (0, y1, zg), 0.055, "brass", parent=t, segs=20)
    k.cylinder("jacket_ring", 0.064, 0.04, (0, y0 + 0.02, zg), "gunmetal", segs=20, rot=(math.pi / 2, 0, 0),
               parent=t, bevel=False)
    k.cylinder("jacket_ring", 0.064, 0.04, (0, y1, zg), "gunmetal", segs=20, rot=(math.pi / 2, 0, 0), parent=t,
               bevel=False)
    for i in range(12):
        for j in range(10):
            a = 2 * math.pi * (j + 0.5 * (i % 2)) / 10
            k.cylinder("jacket_hole", 0.01, 0.008, (0.056 * math.cos(a), y0 + 0.1 + i * 0.07, zg + 0.056 * math.sin(a)),
                       "iron_black", segs=6, rot=(0, math.pi / 2 - a, 0), parent=t, bevel=False)
    k.tube("barrel", (0, y1, zg), (0, y1 + 1.56, zg), 0.024, "brass", parent=t, segs=12)
    k.cylinder("muzzle", 0.032, 0.08, (0, y1 + 1.56, zg), "gunmetal", segs=12, rot=(math.pi / 2, 0, 0), parent=t,
               bevel=False)
    k.box("mg_sight", (0.02, 0.06, 0.06), (0, y1 + 1.4, zg + 0.04), "gunmetal", parent=t, bevel=False)


def _tail(k, root):
    """Spare wheel standing across the tail between two rust-red boxes, tail lamp."""
    w = _wheel(k, root, (0, -2.55, 0.98), 1, motion=False)
    w.rotation_euler = (0, 0, math.pi / 2)
    k.box("spare_bracket", (0.5, 0.1, 0.1), (0, -2.45, 0.98), "iron_black", parent=root, bevel=False)
    for sx in (-1, 1):
        k.box("tail_box", (0.3, 0.26, 0.34), (sx * 0.68, -2.55, 0.92), "paint_faction_red", parent=root,
              bevel=0.015)
        k.box("tail_box_lid", (0.32, 0.28, 0.04), (sx * 0.68, -2.55, 1.1), "iron_black", parent=root, bevel=0.006)
        k.box("box_latch", (0.06, 0.02, 0.06), (sx * 0.68, -2.69, 1.0), "brass", parent=root, bevel=False)
    k.box("tail_plate", (1.5, 0.05, 0.28), (0, -2.43, 0.7), WORN, parent=root, bevel=0.006)
