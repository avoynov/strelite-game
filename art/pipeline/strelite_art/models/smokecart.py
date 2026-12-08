"""Smoke cart of the Iron Concord (bg: „Димна кола“, game id `smokecart`): a reserve
enemy that lays a smoke screen; enemies in the smoke are hidden from far guns. Built one
to one to the user's Gemini reference (art-briefs/reserve-gemini/smokecart.jpg).
Real size: 4.6 m long, 1.8 m wide, 2.6 m to the top of the stacks.

- Front: a faceted armoured cab of riveted grey plate: vertical radiator front with a
  two-leaf armoured door, a long sloped glacis with two hooded vision slits, slanted
  upper sides, a side door with a slit, two headlamps on the front corners, mudguards
  over the front wheels, an oxblood stripe across the glacis and down the left front
  corner, the emblem on the cab sides.
- Middle: a big horizontal riveted boiler (1.25 m across) with banded seams, a manhole
  on top and four splayed smoke stacks with flared mouths; copper pipes, valves and
  pressure gauges on its left side; an open coal bin full of coal and a tool box under
  it; small gas bottles on the step.
- Rear: a rack with two steel drums lying lengthwise, coils of corrugated hose looped
  over the rear mudguards.
- Four wooden artillery wheels with iron tyres (rear larger).

Smoke comes from the game's effects (the model carries no smoke).
What makes it unmistakable at game zoom: a grey armoured nose, a fat barrel boiler behind
it with four stacks, drums on the back, the red stripe.

Movement: wheels roll (4 frames, the spoke pattern repeats every 1/12 turn of the rear
wheel; the front wheel has 10 spokes and is sized to repeat in step).
"""
import math

from mathutils import Vector

from .. import materials_photoreal as mp
from ..geo import Kit
from . import faction as fx
from . import vehicle
from .vehicle import arc_yz

SPRITE_FRAME_M = 9.0
LENGTH_M = 4.6
RADIUS_M = 2.4
G, WORN = "hull_steel_small", "hull_steel_small_dark"
R_REAR = 0.55
R_FRONT = R_REAR * 10 / 12
Y_REAR, Y_FRONT = -1.3, 1.55
X_REAR, X_FRONT = 0.8, 0.74
FRAME_Z = 0.62
BOILER_R, BOILER_Z, BOILER_Y = 0.72, 1.45, (-1.1, 0.7)
MOVE_FRAMES = 4
MOVE_KIND = "wheels"
MOVE_CYCLE_M = 2 * math.pi * R_REAR / 12
_MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)


def set_move_frame(f, scene=None):
    _MOTION.set(f)


def build(style, level=1):
    global _MOTION
    _MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)
    k = Kit(style)
    root = k.empty("smokecart")
    mp.set_reference(root)
    for sx in (-1, 1):
        _wheel(k, root, (sx * X_REAR, Y_REAR, R_REAR), R_REAR, 0.16, 12, sx)
        _wheel(k, root, (sx * X_FRONT, Y_FRONT, R_FRONT), R_FRONT, 0.13, 10, sx)
    _chassis(k, root)
    _cab(k, root)
    _boiler(k, root)
    _rear(k, root)
    return root, root


def _wheel(k, parent, loc, r, width, spokes, sx):
    """Artillery wheel: iron tyre, wooden felloe and spokes, iron hub with a cap."""
    w = k.empty("wheel", loc, parent=parent)
    h = width / 2
    vehicle.ring_lathe(k, "tyre", [(-h, r * 0.88), (-h, r * 0.97), (-h * 0.8, r), (h * 0.8, r), (h, r * 0.97),
                                   (h, r * 0.88)], "iron_worn", segs=56, rot=vehicle.AXLE_X, parent=w)
    vehicle.ring_lathe(k, "felloe", [(-h * 0.7, r * 0.76), (-h * 0.7, r * 0.88), (h * 0.7, r * 0.88),
                                     (h * 0.7, r * 0.76)], "iron_black", segs=48, rot=vehicle.AXLE_X, parent=w)
    for i in range(spokes):
        a = 2 * math.pi * (i + 0.5) / spokes
        c, s = math.cos(a), math.sin(a)
        k.tube("spoke", (sx * 0.02, r * 0.18 * c, r * 0.18 * s), (0, r * 0.78 * c, r * 0.78 * s), 0.026,
               "iron_black", radius_end=0.018, parent=w, segs=8, bevel=False)
    k.cylinder("hub", r * 0.2, width * 0.95, (-width * 0.475, 0, 0), "iron_black", segs=20, rot=(0, math.pi / 2, 0),
               parent=w, bevel=0.01)
    k.cylinder("hub_cap", r * 0.11, 0.07, (sx * width * 0.47, 0, 0), "iron_worn", segs=16,
               rot=(0, sx * math.pi / 2, 0), parent=w, bevel=0.006)
    for i in range(6):
        a = 2 * math.pi * i / 6
        k.cylinder("hub_bolt", 0.013, 0.02, (sx * width * 0.48, r * 0.15 * math.cos(a), r * 0.15 * math.sin(a)),
                   "iron_black", segs=6, rot=(0, sx * math.pi / 2, 0), parent=w, bevel=False)
    _MOTION.wheel(w, r)
    return w


def _chassis(k, root):
    for sx in (-1, 1):
        k.box("frame_rail", (0.09, 4.2, 0.2), (sx * 0.5, 0.05, FRAME_Z - 0.1), "iron_black", parent=root, bevel=0.01)
        fx.rivets(k, root, (sx * 0.548, -1.9, FRAME_Z - 0.1), (sx * 0.548, 2.0, FRAME_Z - 0.1), 18, (sx, 0, 0),
                  r=0.012)
        for y, r in ((Y_REAR, R_REAR), (Y_FRONT, R_FRONT)):
            k.box("spring", (0.1, 0.75, 0.07), (sx * 0.55, y, r + 0.08), "iron_black", parent=root, bevel=0.01)
    k.tube("rear_axle", (-X_REAR, Y_REAR, R_REAR), (X_REAR, Y_REAR, R_REAR), 0.055, "iron_black", parent=root, segs=12)
    k.tube("front_axle", (-X_FRONT, Y_FRONT, R_FRONT), (X_FRONT, Y_FRONT, R_FRONT), 0.05, "iron_black", parent=root,
           segs=12)
    k.box("floor", (1.1, 4.0, 0.05), (0, 0.05, FRAME_Z + 0.02), WORN, parent=root, bevel=0.006)
    # front mudguards (pressed wings) and rear mudguards
    for sx in (-1, 1):
        vehicle.sheet(k, "front_wing", arc_yz(Y_FRONT, R_FRONT, R_FRONT + 0.1, -5, 160, 14), sx * X_FRONT, 0.24, WORN,
                      root, lip=0.04, outward=sx)
        vehicle.sheet(k, "rear_wing", arc_yz(Y_REAR, R_REAR, R_REAR + 0.1, 0, 175, 16), sx * X_REAR, 0.28, WORN,
                      root, lip=0.05, outward=sx)
    # step on the left between the wheels with two small gas bottles
    k.box("step", (0.3, 0.5, 0.04), (-0.78, 0.55, 0.42), "iron_black", parent=root, bevel=0.005)
    for y in (0.42, 0.62):
        k.cylinder("bottle", 0.07, 0.28, (-0.82, y, 0.62), WORN, segs=16, rot=(math.pi / 2, 0, 0), parent=root,
                   bevel=0.02)


def _cab(k, root):
    """Faceted riveted armour cab from y 0.7 to the nose at 2.25."""
    z0 = FRAME_Z + 0.02

    def prof(wb, zs, ws, zt, wt):
        return [(0.0, z0), (wb, z0), (ws, zs), (wt, zt), (0.0, zt)]
    # ref: a tall box cab, a short steep visor over a tall flat front
    secs = [(0.7, prof(0.7, 1.4, 0.7, 1.96, 0.54)), (1.92, prof(0.7, 1.4, 0.7, 1.96, 0.54)),
            (2.25, prof(0.6, 1.4, 0.62, 1.52, 0.5))]
    vehicle.hull(k, "cab", secs, G, root)
    # rivets on the edges
    for sx in (-1, 1):
        fx.rivets(k, root, (sx * 0.705, 0.75, 1.38), (sx * 0.705, 1.7, 1.38), 10, (sx, 0, 0), r=0.014)
        fx.rivets(k, root, (sx * 0.63, 0.75, 1.7), (sx * 0.63, 1.65, 1.7), 9, (sx, 0, 0.4), r=0.013)
        fx.rivets(k, root, (sx * 0.69, 1.96, 1.46), (sx * 0.6, 2.22, 1.46), 3, (sx, 0.3, 0), r=0.013)
    for x in (-0.45, -0.15, 0.15, 0.45):
        fx.rivets(k, root, (x, 1.94, 1.96), (x * 0.9, 2.24, 1.55), 4, (0, 0.33, 0.44), r=0.012)
        fx.rivets(k, root, (x * 1.05, 2.262, 1.38), (x * 1.05, 2.262, 0.7), 6, (0, 1, 0), r=0.012)
    fx.rivets(k, root, (-0.5, 0.72, 1.97), (0.5, 0.72, 1.97), 8, (0, 0, 1), r=0.012)
    k.box("roof_hatch", (0.5, 0.5, 0.04), (0, 1.2, 1.98), WORN, parent=root, bevel=0.006)
    for x in (-0.18, 0.18):
        k.box("hatch_hinge", (0.08, 0.04, 0.03), (x, 0.97, 2.0), "iron_black", parent=root, bevel=False)
    # glacis: two hooded vision slits; side doors with slits
    gl = Vector((0, 0.44, 0.33)).normalized()
    for x in (-0.26, 0.26):
        c = Vector((x, 2.08, 1.755))
        k.box("slit_plate", (0.34, 0.2, 0.025), c + gl * 0.01, WORN, rot=(-math.atan2(0.33, 0.44), 0, 0),
              parent=root, bevel=0.004)
        k.box("slit", (0.24, 0.035, 0.03), c + gl * 0.025, "iron_black", rot=(-math.atan2(0.33, 0.44), 0, 0),
              parent=root, bevel=False)
        k.box("slit_hood", (0.3, 0.06, 0.03), c + gl * 0.04 + Vector((0, 0.03, 0.05)), G, rot=(0.25, 0, 0),
              parent=root, bevel=0.004)
    for sx in (-1, 1):
        k.box("door", (0.02, 0.62, 0.66), (sx * 0.71, 1.15, 1.03), WORN, parent=root, bevel=0.005)
        k.box("door_slit_hood", (0.06, 0.26, 0.05), (sx * 0.64, 1.15, 1.74), G, rot=(0, sx * 0.4, 0), parent=root,
              bevel=0.004)
        k.box("door_slit", (0.02, 0.2, 0.03), (sx * 0.645, 1.15, 1.68), "iron_black", rot=(0, sx * 0.4, 0),
              parent=root, bevel=False)
        for z in (0.82, 1.2):
            k.box("hinge", (0.03, 0.05, 0.08), (sx * 0.725, 0.86, z), "iron_black", parent=root, bevel=0.004)
        k.box("door_handle", (0.03, 0.1, 0.02), (sx * 0.73, 1.38, 1.05), "iron_black", parent=root, bevel=False)
        fx.emblem(k, root, (sx * 0.72, 1.15, 1.28), (sx, 0, 0.0), r=0.16)
    # raised armour plates bolted over the cab sides and the visor (ref): each with a bolt row
    for sx in (-1, 1):
        for y0, y1 in ((0.72, 0.82), (1.48, 1.92)):
            yc, ly = (y0 + y1) / 2, y1 - y0
            k.box("cab_plate", (0.014, ly, 0.7), (sx * 0.712, yc, 1.03), WORN, parent=root, bevel=0.004)
            for z in (0.72, 1.34):
                fx.rivets(k, root, (sx * 0.722, y0 + 0.03, z), (sx * 0.722, y1 - 0.03, z), max(2, int(ly / 0.08)),
                          (sx, 0, 0), r=0.013)
        k.box("cab_upper_plate", (0.014, 1.1, 0.4), (sx * 0.635, 1.3, 1.69), WORN, rot=(0, sx * 0.29, 0),
              parent=root, bevel=0.004)
    for x in (-0.3, 0.3):
        k.box("visor_plate", (0.5, 0.3, 0.014), (x, 2.08, 1.755), WORN, rot=(-math.atan2(0.33, 0.44), 0, 0),
              parent=root, bevel=0.004)
    # radiator front: two-leaf armoured door with hinges and a latch, bumper, lamps
    for x in (-0.22, 0.22):
        k.box("rad_door", (0.44, 0.025, 0.6), (x, 2.26, 1.0), WORN, parent=root, bevel=0.004)
        fx.rivets(k, root, (x - 0.17, 2.275, 1.24), (x + 0.17, 2.275, 1.24), 5, (0, 1, 0), r=0.01)
        for z in (0.8, 1.1):
            k.box("rad_hinge", (0.06, 0.03, 0.03), (x * 1.9, 2.28, z), "iron_black", parent=root, bevel=False)
    k.box("rad_latch", (0.03, 0.03, 0.14), (0.0, 2.285, 0.95), "iron_black", parent=root, bevel=False)
    k.box("bumper", (1.3, 0.08, 0.1), (0, 2.3, 0.6), "iron_black", parent=root, bevel=0.008)
    for sx in (-1, 1):
        fx.lamp(k, root, (sx * 0.64, 2.2, 1.12), (0.25 * sx, 1, 0), r=0.075)
        k.box("lamp_bracket", (0.05, 0.08, 0.1), (sx * 0.64, 2.14, 1.04), "iron_black", parent=root, bevel=False)
    # oxblood stripe: across the glacis and down the left front corner
    a = -math.atan2(0.44, 0.33)
    k.box("stripe_glacis", (1.0, 0.13, 0.012), (0.0, 2.105, 1.79), fx.RED, rot=(a, 0, 0), parent=root,
          bevel=False)
    # diagonal band across the front left corner (ref), continuing down the left front edge
    k.box("stripe_front", (0.5, 0.012, 0.13), (-0.38, 2.272, 1.25), fx.RED, rot=(0, -0.45, 0), parent=root,
          bevel=False)
    for sx in (-1, 1):
        k.box("stripe_side", (0.012, 0.14, 0.72), (sx * 0.715, 2.0, 1.02), fx.RED, parent=root, bevel=False)


def _boiler(k, root):
    y0, y1 = BOILER_Y
    zc, R = BOILER_Z, BOILER_R
    k.tube("boiler", (0, y0, zc), (0, y1, zc), R, WORN, parent=root, segs=40)
    k.cylinder("boiler_end", R * 0.98, 0.05, (0, y0 - 0.03, zc), G, segs=40, rot=(math.pi / 2, 0, 0), parent=root,
               bevel=0.015)
    for y in (y0 + 0.08, y0 + 0.62, y1 - 0.6, y1 - 0.08):
        k.torus("boiler_band", R + 0.01, 0.022, (0, y, zc), G, rot=(math.pi / 2, 0, 0), parent=root, segs=48,
                tube_segs=6)
        for i in range(28):
            a = 2 * math.pi * i / 28
            k.cylinder("rivet", 0.014, 0.02, (1.03 * R * math.cos(a), y + 0.045, zc + 1.03 * R * math.sin(a)),
                       "iron_worn", segs=6, parent=root, bevel=False)
    for i in range(14):                               # rear end rivet ring
        a = 2 * math.pi * i / 14
        k.cylinder("end_rivet", 0.016, 0.02, (0.82 * R * math.cos(a), y0 - 0.06, zc + 0.82 * R * math.sin(a)),
                   "iron_worn", segs=6, rot=(math.pi / 2, 0, 0), parent=root, bevel=False)
    k.box("boiler_cradle", (1.2, 0.18, 0.25), (0, y0 + 0.3, FRAME_Z + 0.15), "iron_black", parent=root, bevel=0.01)
    k.box("boiler_cradle", (1.2, 0.18, 0.25), (0, y1 - 0.3, FRAME_Z + 0.15), "iron_black", parent=root, bevel=0.01)
    # manhole on top
    k.cylinder("manhole", 0.17, 0.05, (0, -0.15, zc + R - 0.01), G, segs=24, parent=root, bevel=0.01)
    for i in range(10):
        a = 2 * math.pi * i / 10
        k.cylinder("manhole_bolt", 0.012, 0.02, (0.14 * math.cos(a), -0.15 + 0.14 * math.sin(a), zc + R + 0.04),
                   "iron_black", segs=6, parent=root, bevel=False)
    # four stacks splayed outward, flared mouths, collars at the base
    for x_ang, y in ((-0.55, 0.38), (0.45, 0.18), (-0.62, -0.55), (0.55, -0.72)):
        sx = 1 if x_ang > 0 else -1
        ang = abs(x_ang)
        base = Vector((sx * R * math.sin(ang), y, zc + R * math.cos(ang)))
        g = k.empty("stack", base, parent=root)
        g.rotation_euler = (0, sx * ang * 0.95, 0)
        k.cylinder("stack_collar", 0.15, 0.08, (0, 0, -0.04), "iron_black", segs=20, radius_top=0.12, parent=g,
                   bevel=0.006)
        k.cylinder("stack_pipe", 0.1, 0.3, (0, 0, 0.0), WORN, segs=20, radius_top=0.105, parent=g, bevel=False)
        k.cylinder("stack_mouth", 0.105, 0.2, (0, 0, 0.3), WORN, segs=20, radius_top=0.15, parent=g, bevel=0.006)
        k.cylinder("stack_soot", 0.135, 0.02, (0, 0, 0.49), "paint_soot", segs=20, parent=g, bevel=False)
        k.torus("stack_ring", 0.108, 0.014, (0, 0, 0.3), "iron_black", parent=g, segs=20, tube_segs=4)
    # left side: copper pipes with valves and gauges, coal bin and tool box under the boiler
    x = -R - 0.02
    k.hose("steam_pipe", [(x + 0.08, 0.55, zc + 0.45), (x - 0.02, 0.35, zc + 0.2), (x - 0.05, 0.1, zc + 0.05),
                          (x - 0.06, -0.3, zc + 0.02)], 0.022, "copper", parent=root)
    k.hose("feed_pipe", [(x + 0.1, -0.5, zc + 0.4), (x - 0.04, -0.45, zc + 0.1), (x - 0.05, -0.4, zc - 0.35),
                         (x + 0.05, -0.4, FRAME_Z + 0.1)], 0.02, "copper", parent=root)
    for y, z in ((0.3, zc + 0.2), (-0.45, zc + 0.15)):
        k.cylinder("valve_body", 0.04, 0.1, (x - 0.05, y, z - 0.05), "brass", segs=12, parent=root, bevel=0.005)
        k.torus("valve_wheel", 0.055, 0.009, (x - 0.12, y, z), "brass", rot=(0, math.pi / 2, 0), parent=root,
                segs=16, tube_segs=4)
    fx.gauge(k, root, (x - 0.03, 0.05, zc - 0.25), (-1, 0, 0.2), r=0.06)
    fx.gauge(k, root, (x - 0.03, 0.42, zc - 0.48), (-1, 0, 0.1), r=0.05)
    bin_c = Vector((-0.62, -0.25, FRAME_Z + 0.32))
    for dx, dy, lx, ly in ((0, 0.27, 0.42, 0.03), (0, -0.27, 0.42, 0.03), (-0.2, 0, 0.03, 0.56), (0.2, 0, 0.03, 0.56)):
        k.box("coal_bin", (lx, ly, 0.36), bin_c + Vector((dx, dy, 0)), WORN, parent=root, bevel=0.004)
    k.box("coal_bin_floor", (0.42, 0.56, 0.03), bin_c - Vector((0, 0, 0.17)), WORN, parent=root, bevel=False)
    import random
    rnd = random.Random(3)
    for i in range(40):
        p = bin_c + Vector((rnd.uniform(-0.16, 0.16), rnd.uniform(-0.23, 0.23), 0.1 + rnd.uniform(-0.04, 0.06)))
        k.cylinder("coal", rnd.uniform(0.03, 0.05), 0.05, p, "basalt_black", segs=6, rot=(rnd.random(), rnd.random(), 0),
                   parent=root, bevel=0.01)
    k.box("tool_box", (0.38, 0.5, 0.24), (-0.6, -0.25, FRAME_Z - 0.0), G, parent=root, bevel=0.01)
    k.box("tool_box_lid", (0.4, 0.52, 0.03), (-0.6, -0.25, FRAME_Z + 0.13), WORN, parent=root, bevel=0.004)


def _rear(k, root):
    """Rack behind the boiler: two drums lying lengthwise, corrugated hoses in coils."""
    yb = BOILER_Y[0]
    k.box("rack_floor", (1.5, 0.95, 0.06), (0, yb - 0.5, 1.07), "iron_black", parent=root, bevel=0.006)
    for sx in (-1, 1):
        k.box("rack_rail", (0.05, 0.95, 0.05), (sx * 0.74, yb - 0.5, 1.35), "iron_black", parent=root, bevel=False)
        for y in (yb - 0.05, yb - 0.95):
            k.box("rack_post", (0.05, 0.05, 0.34), (sx * 0.74, y, 1.2), "iron_black", parent=root, bevel=False)
    for x in (-0.34, 0.34):
        k.tube("drum", (x, yb - 0.08, 1.4), (x, yb - 0.92, 1.4), 0.3, WORN, parent=root, segs=28)
        for y in (yb - 0.25, yb - 0.75):
            k.torus("drum_hoop", 0.305, 0.012, (x, y, 1.4), "iron_black", rot=(math.pi / 2, 0, 0), parent=root,
                    segs=28, tube_segs=4)
        k.cylinder("drum_bung", 0.04, 0.02, (x + 0.12, yb - 0.93, 1.5), "brass", segs=10, rot=(math.pi / 2, 0, 0),
                   parent=root, bevel=False)
        k.box("drum_strap", (0.62, 0.04, 0.012), (x, yb - 0.5, 1.71), "leather", parent=root, bevel=False)
    k.box("drum_label", (0.012, 0.2, 0.14), (-0.645, yb - 0.5, 1.4), "paper_cream", parent=root, bevel=False)
    # corrugated hoses: coils on the rack's left side, loops over the left rear wing
    for i in range(4):
        r = 0.42 - 0.06 * i
        pts = [(-0.86 - 0.012 * i, Y_REAR + 0.05 + r * math.cos(math.pi * t / 12),
                R_REAR + 0.05 + r * math.sin(math.pi * t / 12) * 0.85 + 0.25) for t in range(13)]
        k.hose("hose_coil", pts, 0.035, "hose", parent=root)
    k.hose("hose_run", [(-0.8, yb - 0.3, 1.12), (-0.86, yb - 0.1, 0.95), (-0.88, Y_REAR + 0.4, 0.8),
                        (-0.86, Y_REAR + 0.7, 0.6), (-0.7, Y_REAR + 0.85, 0.45)], 0.035, "hose", parent=root)
    k.hose("hose_run2", [(0.8, yb - 0.3, 1.12), (0.86, yb - 0.6, 1.25), (0.85, yb - 0.85, 1.05)], 0.03, "hose",
           parent=root)
    for sx in (-1, 1):
        k.box("tail_lamp", (0.08, 0.04, 0.08), (sx * 0.65, yb - 0.98, 0.95), "glass_red", parent=root, bevel=0.01)
