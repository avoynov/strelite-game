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
        # deep mudguards with running boards
        vehicle.sheet(k, "mudguard", [(AXLES[0] + 0.6, 0.75), (AXLES[0] + 0.35, 1.08), (AXLES[0] - 0.35, 1.08),
                                      (AXLES[0] - 0.6, 0.8)], sx * WHEEL_X, 0.34, WORN, root)
        vehicle.sheet(k, "mudguard", [(AXLES[1] + 0.6, 0.8), (AXLES[1] + 0.35, 1.1), (AXLES[1] - 0.35, 1.1),
                                      (AXLES[1] - 0.6, 0.78)], sx * (WHEEL_X - 0.05), 0.48, WORN, root)
        k.box("running_board", (0.32, 1.65, 0.04), (sx * 0.86, 0.05, 0.62), "iron_worn", parent=root, bevel=0.006)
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
    fx.stack(k, root, (0.6, -2.55, 1.5), 0.45, r=0.06)
    fx.pennant(k, root, (-0.7, -2.3, 1.95), h=1.1, w=0.4)


def _turret(k, root):
    t = k.empty("turret", (0, -0.75, 1.96), parent=root)
    k.cylinder("turret_body", 0.68, 0.52, (0, 0, 0.26), G, segs=24, parent=t, radius_top=0.64, bevel=0.02)
    k.cylinder("turret_band", 0.665, 0.1, (0, 0, 0.36), fx.RED, segs=24, parent=t, bevel=False)
    k.cylinder("turret_roof", 0.6, 0.06, (0, 0, 0.55), WORN, segs=24, parent=t, radius_top=0.45, bevel=0.01)
    k.cylinder("turret_hatch", 0.26, 0.04, (0.12, -0.1, 0.6), WORN, segs=20, parent=t, bevel=0.008)
    k.cylinder("turret_ring", 0.72, 0.04, (0, 0, 0.0), "gunmetal", segs=32, parent=t, bevel=False)
    fx.rivets(k, t, (-0.4, 0.52, 0.12), (0.4, 0.52, 0.12), 6, (0, 1, 0), r=0.014)
    # ball mantlet with the water-jacketed machine gun
    k.lathe("mantlet", [(-0.15, 0.0), (-0.12, 0.13), (0.0, 0.18), (0.12, 0.13), (0.15, 0.0)], WORN, segs=20,
            loc=(0, 0.66, 0.28), parent=t)
    k.tube("water_jacket", (0, 0.72, 0.28), (0, 1.45, 0.28), 0.065, "brass", parent=t, segs=16)
    for i in range(6):
        k.torus("jacket_rib", 0.069, 0.007, (0, 0.8 + i * 0.11, 0.28), "iron_black", rot=(math.pi / 2, 0, 0),
                parent=t, segs=16, tube_segs=4)
    k.tube("mg_barrel", (0, 1.45, 0.28), (0, 1.75, 0.28), 0.022, "gunmetal", parent=t, segs=10)
    k.lathe("muzzle_cone", [(0.0, 0.025), (0.12, 0.05), (0.14, 0.04)], "iron_black", segs=14,
            loc=(0, 1.72, 0.28), parent=t)
    k.hose("coolant_hose", [(0.06, 0.8, 0.22), (0.25, 0.6, 0.18), (0.4, 0.3, 0.2)], 0.018, "rubber", parent=t)
    fx.emblem(k, t, (-0.66, -0.15, 0.24), (-1, -0.2, 0), r=0.17)
    fx.emblem(k, t, (0.66, -0.15, 0.24), (1, -0.2, 0), r=0.17)
    fx.lamp(k, t, (-0.32, 0.3, 0.68), (0, 1, 0.2), r=0.08)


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
