"""Armoured car of the Iron Concord (bg: „Бронекола“, game id `armorcar`): a fast four-
wheeled scout that hunts the guns and sprays them with a machine gun. Real size 5.4 x
2.2 m, 2.5 m to the turret roof.

Built like the riveted armoured cars of the first motor war: a long armoured bonnet with
louvred radiator doors, a raised fighting compartment behind it, a round turret with a
water-cooled machine gun in a ball mantlet, big spoked-disc wheels with twin rear tyres
under deep mudguards, an unditching board on each side and a hooded searchlight.

Concord touches: slate paint, oxblood turret band and bonnet stripe, brass vision slits,
radiator rim and lamp, emblem on both sides and on the turret.

What makes it unmistakable at game zoom: small, four wheels, one round turret on a high
box, long nose. The APC is longer with eight wheels and a cone turret; the truck has no
turret.

Movement: wheels roll (4 frames; disc pattern repeats every 1/8 turn).
"""
import math

from .. import materials_photoreal as mp
from ..geo import Kit
from . import faction as fx
from . import vehicle

SPRITE_FRAME_M = 12.0
LENGTH_M = 5.4
RADIUS_M = 2.7
G, WORN = "paint_enemy", "paint_enemy_worn"
R_WHEEL, WHEEL_X = 0.5, 0.92
AXLES = (1.55, -1.45)
HOLES = 8
MOVE_FRAMES = 4
MOVE_KIND = "wheels"
MOVE_CYCLE_M = 2 * math.pi * R_WHEEL / HOLES
_MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)


def set_move_frame(f, scene=None):
    _MOTION.set(f)


def build(style, level=1):
    global _MOTION
    _MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)
    k = Kit(style)
    root = k.empty("armorcar")
    mp.set_reference(root)
    for sx in (-1, 1):
        vehicle.lug_wheel(k, root, _MOTION, (sx * WHEEL_X, AXLES[0], R_WHEEL), R_WHEEL, 0.26, WORN, holes=HOLES)
        vehicle.lug_wheel(k, root, _MOTION, (sx * (WHEEL_X - 0.05), AXLES[1], R_WHEEL), R_WHEEL, 0.42, WORN,
                          holes=HOLES)
    _hull(k, root)
    _turret(k, root)
    _kit(k, root)
    return root, root


def _sec(zb, xb, xw, zw, xu, zu, zr):
    return [(0.0, zb), (xb, zb), (xw, zw), (xu, zu), (0.0, zr)]


def _hull(k, root):
    # bonnet (front), then the fighting compartment, then a sloped tail
    sections = [
        (2.7, _sec(0.6, 0.5, 0.52, 1.2, 0.42, 1.32, 1.34)),
        (2.55, _sec(0.55, 0.55, 0.58, 1.25, 0.48, 1.42, 1.44)),
        (0.55, _sec(0.55, 0.62, 0.66, 1.3, 0.56, 1.55, 1.58)),
        (0.45, _sec(0.55, 0.62, 0.9, 1.25, 0.82, 1.95, 1.97)),
        (-2.2, _sec(0.55, 0.62, 0.9, 1.25, 0.82, 1.95, 1.97)),
        (-2.7, _sec(0.75, 0.55, 0.85, 1.25, 0.7, 1.6, 1.62)),
    ]
    vehicle.hull(k, "hull", sections, G, root)
    # radiator doors (louvres) and brass rim on the nose
    k.box("radiator_rim", (0.86, 0.04, 0.62), (0, 2.71, 0.96), "brass", parent=root, bevel=0.01)
    for i in range(7):
        k.box("radiator_louvre", (0.8, 0.05, 0.05), (0, 2.74, 0.72 + i * 0.075), "iron_black", rot=(0.6, 0, 0),
              parent=root, bevel=False)
    k.box("bonnet_stripe", (0.2, 2.15, 0.012), (0, 1.55, 1.43), fx.RED, rot=(0.04, 0, 0), parent=root, bevel=False)
    # vision slits in the driver's plate
    for sx in (-1, 1):
        k.box("vision_slit", (0.26, 0.03, 0.05), (sx * 0.38, 0.47, 1.72), "brass", parent=root, bevel=False)
    k.box("visor", (0.7, 0.06, 0.18), (0, 0.5, 1.62), WORN, rot=(-0.4, 0, 0), parent=root, bevel=0.006)
    for sx in (-1, 1):
        # flowing mudguards: an arc over each wheel; the front one sweeps down and back
        # into the wooden running board, the rear one comes down to the tail
        rf = R_WHEEL + 0.14
        arc = lambda yc, a0, a1, n: [(yc + rf * math.cos(math.radians(a)), R_WHEEL + rf * math.sin(math.radians(a)))
                                     for a in [a0 + (a1 - a0) * i / n for i in range(n + 1)]]
        front = arc(AXLES[0], 15, 170, 12) + [(AXLES[0] - 0.95, 0.66), (AXLES[0] - 1.15, 0.64)]
        vehicle.sheet(k, "mudguard", front, sx * WHEEL_X, 0.36, G, root, segs=6)
        rear = [(AXLES[1] + 1.1, 0.64), (AXLES[1] + 0.85, 0.68)] + arc(AXLES[1], 10, 168, 12)
        vehicle.sheet(k, "mudguard", rear, sx * (WHEEL_X - 0.05), 0.5, G, root, segs=6)
        k.box("running_board", (0.34, AXLES[0] - AXLES[1] - 1.9, 0.05), (sx * 0.88, (AXLES[0] + AXLES[1]) / 2, 0.64),
              "timber_raw", parent=root, bevel=0.006)
        for i in range(2):
            k.box("board_iron", (0.36, 0.04, 0.06), (sx * 0.88, -0.6 + i * 0.9, 0.64), "iron_black", parent=root,
                  bevel=False)
        # bonnet louvres
        for i in range(2):
            for j in range(6):
                k.box("bonnet_louvre", (0.03, 0.04, 0.22), (sx * (0.555 + 0.025 * (1.0 - (1.75 + i * 0.5 - 0.55) / 2.15)),
                      1.55 + i * 0.5 + j * 0.06, 1.02), "iron_black", parent=root, bevel=False)
        fx.rivets(k, root, (sx * 0.9, -2.15, 1.85), (sx * 0.9, 0.4, 1.85), 14, (sx, 0, 0), r=0.015)
        fx.rivets(k, root, (sx * 0.9, -2.15, 1.32), (sx * 0.9, 0.4, 1.32), 14, (sx, 0, 0), r=0.015)
        fx.rivets(k, root, (sx * 0.62, 0.6, 1.32), (sx * 0.62, 2.5, 1.32), 10, (sx, 0, 0), r=0.013)
        fx.emblem(k, root, (sx * 0.905, -0.95, 1.6), (sx, 0, 0), r=0.22)
        k.box("side_door", (0.03, 0.6, 0.52), (sx * 0.9, -0.1, 1.55), WORN, parent=root, bevel=0.006)
        k.cylinder("door_hinge", 0.022, 0.12, (sx * 0.92, -0.42, 1.7), "brass", segs=10, parent=root, bevel=False)
        # unditching board strapped along the upper side
        k.box("unditch_board", (0.05, 1.9, 0.2), (sx * 0.95, -1.0, 1.08), "timber_raw", parent=root, bevel=0.01)
        for y in (-1.6, -0.4):
            k.box("board_strap", (0.06, 0.04, 0.24), (sx * 0.965, y, 1.08), "leather", parent=root, bevel=False)
        lx = sx * 0.62
        k.lathe("headlamp", [(-0.1, 0.0), (-0.08, 0.075), (0.0, 0.1), (0.03, 0.0)], "brass", segs=20,
                loc=(lx, 2.55, 1.5), parent=root)
        k.cylinder("lamp_glass", 0.085, 0.01, (lx, 2.585, 1.5), "glass", segs=20, rot=(-math.pi / 2, 0, 0),
                   parent=root, bevel=False)
    # storage boxes on the tail corners
    for sx in (-1, 1):
        k.box("tail_box", (0.26, 0.24, 0.3), (sx * 0.62, -2.72, 1.0), "leather", parent=root, bevel=0.015)
        k.box("tail_box_lid", (0.28, 0.26, 0.04), (sx * 0.62, -2.72, 1.16), "iron_black", parent=root, bevel=0.006)


def _turret(k, root):
    t = k.empty("turret", (0, -0.75, 1.96), parent=root)
    TH = 0.8
    k.cylinder("turret_body", 0.68, TH, (0, 0, TH / 2), G, segs=32, parent=t, radius_top=0.67, bevel=0.02)
    k.cylinder("turret_band", 0.682, 0.12, (0, 0, TH * 0.6), fx.RED, segs=32, parent=t, bevel=False)
    k.cylinder("turret_roof", 0.68, 0.05, (0, 0, TH + 0.01), WORN, segs=32, parent=t, radius_top=0.64, bevel=0.01)
    k.cylinder("turret_hatch", 0.22, 0.04, (0.15, -0.2, TH + 0.05), WORN, segs=20, parent=t, bevel=0.008)
    k.cylinder("periscope", 0.05, 0.12, (-0.25, 0.25, TH + 0.08), "brass", segs=10, parent=t, bevel=False)
    for zz in (0.08, TH - 0.06):
        fx.rivets(k, t, (-0.55, 0.42, zz), (0.55, 0.42, zz), 8, (0, 1, 0), r=0.013)
    k.cylinder("turret_ring", 0.72, 0.04, (0, 0, 0.0), "gunmetal", segs=32, parent=t, bevel=False)
    fx.rivets(k, t, (-0.4, 0.52, 0.12), (0.4, 0.52, 0.12), 6, (0, 1, 0), r=0.014)
    # ball mantlet with the water-jacketed machine gun
    k.lathe("mantlet", [(-0.15, 0.0), (-0.12, 0.13), (0.0, 0.18), (0.12, 0.13), (0.15, 0.0)], WORN, segs=20,
            loc=(0, 0.66, 0.28), parent=t)
    k.tube("mg_breech", (0, 0.72, 0.28), (0, 1.0, 0.28), 0.05, "brass", parent=t, segs=16)
    k.tube("cooling_jacket", (0, 1.0, 0.28), (0, 1.75, 0.28), 0.06, "brass", parent=t, segs=18)
    for i in range(10):          # perforations: dark rings of holes
        for j in range(8):
            a = 2 * math.pi * (j + 0.5 * (i % 2)) / 8
            k.cylinder("jacket_hole", 0.011, 0.01, (0.061 * math.cos(a), 1.05 + i * 0.07, 0.28 + 0.061 * math.sin(a)),
                       "iron_black", segs=6, rot=(0, math.pi / 2 - a, 0),
                       parent=t, bevel=False)
    k.tube("mg_barrel", (0, 1.75, 0.28), (0, 2.75, 0.28), 0.03, "brass", parent=t, segs=12)
    k.cylinder("muzzle_ring", 0.04, 0.06, (0, 2.74, 0.28), "iron_black", segs=12, rot=(math.pi / 2, 0, 0),
               parent=t, bevel=False)
    k.hose("coolant_hose", [(0.06, 0.8, 0.22), (0.25, 0.6, 0.18), (0.4, 0.3, 0.2)], 0.018, "rubber", parent=t)
    fx.lamp(k, t, (-0.42, 0.45, TH - 0.1), (0, 1, 0.2), r=0.07)


def _kit(k, root):
    """Spare wheel on the tail, jerrycans, tow rope, shovel."""
    w = vehicle.lug_wheel(k, root, vehicle.Motion(1, 1.0), (0, -2.78, 1.2), R_WHEEL * 0.95, 0.24, WORN,
                          holes=HOLES)
    w.rotation_euler = (0, 0, math.pi / 2)
    for x in (-0.6, 0.6):
        k.box("jerrycan", (0.16, 0.34, 0.46), (x, -2.62, 1.05), WORN, parent=root, bevel=0.02)
    k.hose("tow_rope", [(0.55, 2.4, 1.36), (0.2, 2.1, 1.4), (-0.3, 2.2, 1.4), (-0.5, 2.5, 1.36)], 0.025, "rope",
           parent=root)
    k.tube("shovel_haft", (0.58, 1.9, 1.38), (0.58, 0.8, 1.42), 0.018, "wood", parent=root, segs=8)
    k.box("shovel_blade", (0.2, 0.26, 0.03), (0.58, 0.68, 1.42), "steel_worn", parent=root, bevel=False)
