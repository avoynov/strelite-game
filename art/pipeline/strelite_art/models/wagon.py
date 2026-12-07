"""Steam repair wagon of the Iron Concord (bg: „Ремонтна кола“, game id `wagon`): a road
locomotive that pulls its own workshop. Real size 6.2 x 2.4 m, 3.9 m to the chimney cap.

Layout (front +Y): a horizontal fire-tube boiler on a riveted iron frame, its tall
chimney at the smokebox end; small steered front wheels under the smokebox; big iron
drive wheels with diagonal strakes under the rear; an armoured workshop body over the
drive wheels with a slanted roof, a fold-down side flap showing the tool rack, a slewing
crane jib on the roof (hook and chain hanging), two welding gas bottles in a cage on the
right, a coal bunker and water tank behind the footplate. It mends armoured machines in
the field, so it carries what a field workshop needs: spare track links, a spare wheel,
an anvil, a vice.

Concord touches: slate paint, oxblood band round the workshop, brass chimney band, dome,
whistle, gauges and lamp, the emblem on both workshop sides and the boiler front.

What makes it unmistakable at game zoom: tall chimney at the front, round boiler, a box
on huge spoked rear wheels, the crane jib sticking out behind. No other enemy has spoked
iron wheels or a chimney.

Movement: iron wheels roll (4 frames). Rear: 8 spokes, 16 strakes, r 0.85 m; front:
5 spokes, 10 strakes, r 0.53125 m; both repeat every 2*pi*r/n_spokes = 0.6676 m.
"""
import math

from .. import materials_photoreal as mp
from ..geo import Kit
from . import faction as fx
from . import vehicle

SPRITE_FRAME_M = 13.0
LENGTH_M = 6.2
RADIUS_M = 3.1
G, WORN = "paint_enemy", "paint_enemy_worn"
R_REAR, R_FRONT = 0.85, 0.85 * 5 / 8
Y_REAR, Y_FRONT = -1.55, 1.95
X_REAR, X_FRONT = 1.02, 0.82
FRAME_Z = 0.78

MOVE_FRAMES = 4
MOVE_KIND = "wheels"
MOVE_CYCLE_M = 2 * math.pi * R_REAR / 8
_MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)


def set_move_frame(f, scene=None):
    _MOTION.set(f)


def build(style, level=1):
    global _MOTION
    _MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)
    k = Kit(style)
    root = k.empty("wagon")
    mp.set_reference(root)
    for sx in (-1, 1):
        _iron_wheel(k, root, (sx * X_REAR, Y_REAR, R_REAR), R_REAR, 0.32, 8, 16, sx)
        _iron_wheel(k, root, (sx * X_FRONT, Y_FRONT, R_FRONT), R_FRONT, 0.2, 5, 10, sx)
    _frame(k, root)
    _boiler(k, root)
    _workshop(k, root)
    _crane(k, root)
    return root, root


def _iron_wheel(k, parent, loc, r, width, spokes, strakes, sx):
    """Traction-engine wheel: flat iron tyre with diagonal strakes, T-section spokes, a
    cast hub with a brass cap."""
    w = k.empty("wheel", loc, parent=parent)
    h = width / 2
    vehicle.ring_lathe(k, "iron_tyre", [(-h, r * 0.9), (-h, r * 0.985), (h, r * 0.985), (h, r * 0.9)],
                       "iron_worn", segs=56, rot=vehicle.AXLE_X, parent=w)
    for i in range(strakes):
        a = 2 * math.pi * i / strakes
        k.box("strake", (width * 1.05, 0.06, 0.035), (0, r * 1.0 * math.cos(a), r * 1.0 * math.sin(a)), "iron_black",
              rot=(a - math.pi / 2, 0, 0.5), parent=w, bevel=0.006)
    for i in range(spokes):
        a = 2 * math.pi * (i + 0.5) / spokes
        c, s = math.cos(a), math.sin(a)
        k.tube("spoke", (sx * 0.02, r * 0.16 * c, r * 0.16 * s), (sx * 0.0, r * 0.9 * c, r * 0.9 * s), 0.028,
               "iron_worn", parent=w, segs=8, bevel=False)
    k.cylinder("hub", r * 0.17, width * 0.9, (0, 0, 0), "iron_black", segs=20, rot=(0, math.pi / 2, 0), parent=w,
               bevel=0.01)
    k.cylinder("hub_cap", r * 0.09, 0.06, (sx * width * 0.5, 0, 0), "brass", segs=16, rot=(0, math.pi / 2, 0),
               parent=w, bevel=0.006)
    _MOTION.wheel(w, r)
    return w


def _frame(k, root):
    """Riveted iron frame, axles, footplate, front perch for the steering."""
    for sx in (-1, 1):
        k.box("frame_rail", (0.1, 5.4, 0.28), (sx * 0.55, 0.0, FRAME_Z), "iron_black", parent=root, bevel=0.01)
        fx.rivets(k, root, (sx * 0.605, -2.5, FRAME_Z + 0.07), (sx * 0.605, 2.5, FRAME_Z + 0.07), 18, (sx, 0, 0),
                  r=0.014)
        # leaf springs over the rear axle
        k.box("spring", (0.12, 0.9, 0.08), (sx * 0.78, Y_REAR, FRAME_Z - 0.04), "iron_black", parent=root, bevel=0.01)
    k.tube("rear_axle", (-X_REAR, Y_REAR, R_REAR), (X_REAR, Y_REAR, R_REAR), 0.07, "iron_black", parent=root, segs=12)
    k.tube("front_axle", (-X_FRONT, Y_FRONT, R_FRONT), (X_FRONT, Y_FRONT, R_FRONT), 0.06, "iron_black", parent=root,
           segs=12)
    k.cylinder("perch", 0.14, 0.3, (0, Y_FRONT, R_FRONT + 0.2), "iron_black", segs=16, parent=root)
    k.box("footplate", (1.9, 0.75, 0.05), (0, -2.75, FRAME_Z - 0.05), "iron_worn", parent=root, bevel=0.006)
    for sx in (-1, 1):
        k.box("step", (0.3, 0.25, 0.03), (sx * 0.95, -2.85, 0.42), "iron_worn", parent=root, bevel=False)
        k.tube("step_hanger", (sx * 0.95, -2.85, 0.42), (sx * 0.9, -2.8, FRAME_Z - 0.05), 0.012, "iron_black",
               parent=root, segs=6, bevel=False)


def _boiler(k, root):
    """Boiler barrel, smokebox, chimney, dome, whistle, cylinder and flywheel."""
    zc = FRAME_Z + 0.62
    k.tube("boiler", (0, -0.35, zc), (0, 2.25, zc), 0.5, G, parent=root, segs=32)
    for y in (0.1, 0.85, 1.6):
        k.torus("boiler_band", 0.505, 0.014, (0, y, zc), "brass", rot=(math.pi / 2, 0, 0), parent=root, segs=40,
                tube_segs=4)
    k.tube("smokebox", (0, 2.25, zc), (0, 2.75, zc), 0.53, "iron_black", parent=root, segs=32)
    k.cylinder("smokebox_door", 0.46, 0.06, (0, 2.78, zc), "iron_worn", segs=32, rot=(math.pi / 2, 0, 0),
               parent=root, bevel=0.02)
    k.box("door_dog", (0.4, 0.05, 0.05), (0, 2.82, zc), "brass", parent=root, bevel=False)
    fx.emblem(k, root, (0, 2.815, zc + 0.18), (0, 1, 0), r=0.16)
    # chimney with a brass band and a flared cap
    k.tube("chimney", (0, 2.5, zc + 0.45), (0, 2.5, 3.65), 0.13, "iron_black", parent=root, segs=18)
    k.cylinder("chimney_band", 0.145, 0.1, (0, 2.5, 3.1), "brass", segs=18, parent=root, bevel=False)
    k.cylinder("chimney_cap", 0.2, 0.18, (0, 2.5, 3.72), "iron_black", segs=18, parent=root, radius_top=0.15)
    # steam dome, safety valve, whistle
    k.lathe("dome", [(0.0, 0.24), (0.12, 0.22), (0.24, 0.14), (0.3, 0.0)], "brass", segs=24,
            loc=(0, 0.9, zc + 0.42), rot=(math.pi / 2, 0, 0), parent=root)
    k.cylinder("safety_valve", 0.05, 0.25, (0, 0.2, zc + 0.6), "brass", segs=12, parent=root)
    k.cylinder("whistle", 0.035, 0.2, (0.12, 0.2, zc + 0.62), "brass", segs=12, parent=root, radius_top=0.05)
    # single cylinder on top, crosshead guide, crank to the flywheel on the right
    k.tube("cylinder_block", (0, 1.25, zc + 0.6), (0, 2.0, zc + 0.6), 0.17, "iron_worn", parent=root, segs=18)
    k.tube("piston_rod", (0, 1.25, zc + 0.6), (0, 0.55, zc + 0.6), 0.03, "steel_polished", parent=root, segs=8)
    k.box("guide_bar", (0.22, 0.7, 0.04), (0, 0.9, zc + 0.52), "steel_worn", parent=root, bevel=False)
    k.cylinder("flywheel", 0.55, 0.1, (0.62, 0.35, zc + 0.35), "iron_worn", segs=36, rot=(0, math.pi / 2, 0),
               parent=root, bevel=0.01)
    k.cylinder("flywheel_hub", 0.12, 0.16, (0.62, 0.35, zc + 0.35), "brass", segs=16, rot=(0, math.pi / 2, 0),
               parent=root, bevel=False)
    fx.gauge(k, root, (0.0, -0.37, zc + 0.15), (0, -1, 0), r=0.08)
    fx.lamp(k, root, (0.42, 2.8, zc + 0.35), (0, 1, 0), r=0.09)
    fx.lamp(k, root, (-0.42, 2.8, zc + 0.35), (0, 1, 0), r=0.09)
    # water pipe along the boiler side
    k.hose("feed_pipe", [(-0.45, -0.3, zc - 0.25), (-0.5, 0.8, zc - 0.2), (-0.48, 2.0, zc - 0.15)], 0.025,
           "copper", parent=root)


def _workshop(k, root):
    """Armoured workshop body over the drive wheels: slanted roof, fold-down flap with
    the tool rack, gas bottles, spare parts."""
    y0, y1 = -2.45, -0.4
    zb, zt = FRAME_Z + 0.16, FRAME_Z + 1.75
    w = 1.15
    sections = [(y, [(0.0, zb), (w, zb), (w, zt - 0.2), (w - 0.18, zt), (0.0, zt + 0.08)]) for y in (y0, y1)]
    vehicle.hull(k, "workshop", sections, G, root)
    # oxblood band round the body
    for sx in (-1, 1):
        k.box("faction_band", (0.012, y1 - y0 + 0.01, 0.22), (sx * (w + 0.006), (y0 + y1) / 2, zt - 0.42), fx.RED,
              parent=root, bevel=False)
        fx.rivets(k, root, (sx * (w + 0.012), y0 + 0.08, zb + 0.1), (sx * (w + 0.012), y1 - 0.08, zb + 0.1), 12,
                  (sx, 0, 0), r=0.015)
    k.box("faction_band", (2 * w + 0.01, 0.012, 0.22), (0, y0 - 0.006, zt - 0.42), fx.RED, parent=root, bevel=False)
    fx.emblem(k, root, (-(w + 0.015), (y0 + y1) / 2, zb + 0.6), (-1, 0, 0), r=0.24)
    fx.emblem(k, root, (0, y0 - 0.015, zb + 0.6), (0, -1, 0), r=0.2)
    # right side: flap folded down as a workbench, tool rack showing in the opening
    ym = (y0 + y1) / 2
    k.box("opening", (0.02, 1.3, 0.7), (w + 0.001, ym, zt - 0.85), "iron_black", parent=root, bevel=False)
    k.box("flap", (0.6, 1.3, 0.04), (w + 0.3, ym, zt - 1.2), WORN, parent=root, bevel=0.008)
    for dy in (-0.55, 0.55):
        k.hose("flap_chain", [(w, ym + dy, zt - 0.5), (w + 0.35, ym + dy, zt - 0.85), (w + 0.6, ym + dy, zt - 1.18)],
               0.008, "steel_worn", parent=root)
    k.box("vice", (0.12, 0.2, 0.14), (w + 0.45, ym - 0.35, zt - 1.1), "iron_clean", parent=root, bevel=0.01)
    for i in range(6):
        k.box("tool", (0.02, 0.025, 0.38 - 0.04 * (i % 3)), (w + 0.015, ym - 0.5 + i * 0.2, zt - 0.85), "steel_worn",
              parent=root, bevel=False)
    # welding gas bottles in a cage at the right front of the body
    for i, mat in enumerate(("paint_faction_red", "brass")):
        y = y1 - 0.25 - i * 0.32
        k.cylinder("gas_bottle", 0.13, 1.0, (w + 0.2, y, zb + 0.5), mat if i else "paint_red", segs=20, parent=root,
                   bevel=0.04)
        k.cylinder("bottle_valve", 0.04, 0.1, (w + 0.2, y, zb + 1.04), "brass", segs=10, parent=root, bevel=False)
    k.box("bottle_cage", (0.34, 0.75, 0.03), (w + 0.2, y1 - 0.41, zb + 0.75), "iron_black", parent=root, bevel=False)
    k.hose("weld_hose", [(w + 0.2, y1 - 0.25, zb + 1.08), (w + 0.4, y1 - 0.6, zb + 1.2), (w + 0.35, y1 - 1.4,
                                                                                        zb + 0.9),
                         (w + 0.55, y1 - 1.0, zb + 0.4)], 0.015, "rubber", parent=root)
    # left side: spare track links and a spare road wheel hung on the wall
    for i in range(5):
        k.box("spare_link", (0.06, 0.3, 0.14), (-(w + 0.04), y0 + 0.4 + i * 0.32, zb + 0.25), "track_steel",
              parent=root, bevel=0.01)
    k.cylinder("spare_wheel", 0.36, 0.14, (-(w + 0.08), y1 - 0.45, zb + 0.95), "iron_worn", segs=28,
               rot=(0, math.pi / 2, 0), parent=root, bevel=0.02)
    # roof: anvil, coal bunker at the back, tarpaulin
    k.box("anvil", (0.22, 0.45, 0.2), (-0.45, y0 + 0.5, zt + 0.15), "iron_black", parent=root, bevel=0.02)
    k.box("coal_bunker", (1.7, 0.4, 0.5), (0, y0 - 0.25, zb + 0.1), "iron_worn", parent=root, bevel=0.01)
    k.box("coal", (1.6, 0.34, 0.06), (0, y0 - 0.25, zb + 0.36), "stone_black", parent=root, bevel=False)
    k.cylinder("tarp_roll", 0.13, 1.5, (0, y1 - 0.2, zt + 0.18), "canvas", segs=18, rot=(0, math.pi / 2, 0),
               parent=root, bevel=0.03)
    fx.pennant(k, root, (-0.95, y0 + 0.15, zt), h=1.2, w=0.45)


def _crane(k, root):
    """Slewing jib crane on the workshop roof, swung out over the left rear quarter, hook
    and chain hanging; a hand winch on its post."""
    zt = FRAME_Z + 1.75
    post = (0.55, -0.7, zt)
    k.cylinder("crane_post", 0.1, 0.9, (post[0], post[1], zt + 0.45), "iron_worn", segs=16, parent=root)
    k.cylinder("slew_ring", 0.2, 0.08, (post[0], post[1], zt + 0.04), "brass", segs=20, parent=root, bevel=False)
    tip = (-0.4, -3.4, zt + 1.4)
    k.beam("jib", (post[0], post[1], zt + 0.8), tip, (0.12, 0.16), "paint_faction_red", section_end=(0.08, 0.1),
           parent=root)
    k.tube("jib_tie", (post[0], post[1], zt + 0.92), (tip[0] * 0.5 + post[0] * 0.5, (tip[1] + post[1]) / 2,
                                                         (tip[2] + zt + 0.8) / 2 + 0.05), 0.02, "steel_worn",
           parent=root, segs=6, bevel=False)
    k.cylinder("winch_drum", 0.1, 0.25, (post[0] + 0.15, post[1], zt + 0.5), "iron_black", segs=16,
               rot=(0, math.pi / 2, 0), parent=root)
    k.tube("hook_chain", tip, (tip[0], tip[1], zt - 0.4), 0.015, "steel_worn", parent=root, segs=6, bevel=False)
    k.torus("hook", 0.08, 0.02, (tip[0], tip[1], zt - 0.5), "iron_black", rot=(math.pi / 2, 0, 0), parent=root,
            segs=14, tube_segs=4)
