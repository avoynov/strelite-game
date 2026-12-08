"""Siege bombard of the Iron Concord (bg: „Бомбарда“), a siege enemy (thread "Plan
modernised siege enemies", user 2026-12-07). Built at real size from the user's Gemini
references (art-briefs/siege-refs/bombard_*.jpg): a heavy short siege mortar on a
turntable, carried by a riveted platform on flanged rail wheels that runs on the short
rail sections its crew lays ahead of it (spare rails stacked on the deck).

Front to rear: a rounded riveted nose; a raised loading deck with the shell winch,
hand wheel, ready shells and a brass range-finder on a post; the turntable with two
tall cheek plates (emblems, elevation gears and hand wheels) holding the fat hooped
barrel raised at 45 degrees, a curved shield behind its breech; the steam plant: a
horizontal boiler with its round door and ladder at the rear, a vertical donkey
boiler, the stack, gauges, valves and brass pipes.

What makes it unmistakable at game zoom: a flat platform with one fat barrel pointing
up and two tall cheeks. Movement: the rail wheels roll (4 frames). Faces local +Y.
Returns (root, root).
"""
import math

from mathutils import Vector

from .. import materials_photoreal as mp
from ..geo import Kit
from . import faction as fx
from . import vehicle

# The machine is modelled in "machine units" and scaled by SCALE as a whole (the crew
# stay life size); 1.0 matches the crew-to-hull ratio of the hero reference.
SCALE = 1.0
SPRITE_FRAME_M = 11.0 * SCALE
LENGTH_M = 7.2 * SCALE
RADIUS_M = 3.0 * SCALE    # proposed game radius 0.75 tiles
G, WORN = "paint_siege", "paint_siege_worn"
RED = fx.RED
WHEEL = "iron_rust"
RAIL_X, RAIL_TOP = 1.06, 0.2      # rails run under the two wheel planes (read as one track)
HW = 0.88                         # half width of the body, nose drum and tail tank
R_SMALL, R_BIG, R_TINY = 0.3, 0.45, 0.225
SPOKES_SMALL, SPOKES_BIG, SPOKES_TINY = 8, 12, 6   # r / spokes equal: all repeat after the same roll
BIG_Y = (2.95, 2.05, 1.15, -1.15, -2.05, -2.95)
SMALL_Y = (2.5, 1.6, -1.6, -2.5)
TINY_Y = (0.36, -0.36)                              # under the middle skirt
SMALL_X, BIG_X, TINY_X = 1.15, 0.99, 1.08
DECK_Z = 1.12
Y_BODY0, Y_BODY1 = -2.3, 2.85                      # deck between the tail tank and the nose drum
TURN_Y = 0.0
TT_RX, TT_RY, TT_H = 1.2, 1.55, 0.22                # oval turntable (as in the top view)
Z0 = DECK_Z + TT_H                                  # top of the turntable, foot of the cheeks
PIVOT = Vector((0.0, -0.45, Z0 + 0.6))
ELEV = math.radians(47)
CHEEK_X = 0.7
WINCH_HW = (0.36, 2.05, DECK_Z + 1.0)   # winch hand wheel centre
R_HAND = 0.27

# where the game puts its smoke_plume effect (stack mouths, model metres, unit facing +Y)
SMOKE_POINTS = [(0.0, -2.63 * SCALE, (DECK_Z + 1.05 + 1.29) * SCALE)]

MOVE_FRAMES = 4
MOVE_KIND = "wheels"
MOVE_CYCLE_M = 2 * math.pi * R_SMALL * SCALE / SPOKES_SMALL
_MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)


def set_move_frame(f, scene=None):
    _MOTION.set(f)


def build(style, level=1):
    global _MOTION
    _MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)
    k = Kit(style)
    top = k.empty("bombard")
    mp.set_reference(top)
    root = k.empty("bombard_machine", parent=top)
    root.scale = (SCALE, SCALE, SCALE)
    _rails(k, root)
    for sx in (-1, 1):
        for y in SMALL_Y:
            _rail_wheel(k, root, (sx * SMALL_X, y, RAIL_TOP + R_SMALL), R_SMALL, SPOKES_SMALL, sx)
        for y in BIG_Y:
            _rail_wheel(k, root, (sx * BIG_X, y, RAIL_TOP + R_BIG), R_BIG, SPOKES_BIG, sx)
        for y in TINY_Y:
            _rail_wheel(k, root, (sx * TINY_X, y, RAIL_TOP + R_TINY), R_TINY, SPOKES_TINY, sx)
    _hull(k, root)
    _front_deck(k, root)
    _mount(k, root)
    _steam_plant(k, root)
    _crew(k, top)
    return top, top


def _crew(k, top):
    """Life-size crew on the scaled machine: one turning the winch hand wheel (he faces it
    across the deck), one bringing a shell up to the winch."""
    from . import crew
    S = SCALE
    deck = (DECK_Z + 0.025) * S
    hw = Vector(WINCH_HW) * S
    hz = hw.z - deck
    rw = R_HAND * S
    x1 = hw.x + 0.42
    crew.crewman(k, top, (x1, hw.y, deck), math.pi / 2, 1,
                 hands={"R": ((rw * 0.85, 0.42, hz - rw * 0.5), (0, 1, 0), (0, 0, 1)),
                        "L": ((-rw * 0.7, 0.42, hz + rw * 0.7), (0, 1, 0), (0, 0, 1))})
    crew.crewman(k, top, (-0.62 * S, 1.42 * S, deck), -0.35, 2,
                 hands={"R": ((-0.15, 0.34, 1.0), (0.4, 1, 0), (0, 0, 1)), "L": ((0.15, 0.34, 1.0), (-0.4, 1, 0), (0, 0, 1))},
                 prop=crew.shell_prop)


# ---------------------------------------------------------------------------
def _rails(k, root):
    """Two rail sections on timber sleepers under the platform."""
    y0, y1 = -3.95, 3.95
    for sx in (-1, 1):
        x = sx * RAIL_X
        k.box("rail_head", (0.075, y1 - y0, 0.05), (x, (y0 + y1) / 2, RAIL_TOP - 0.025), "steel_worn", parent=root,
              bevel=0.006)
        k.box("rail_web", (0.025, y1 - y0, 0.07), (x, (y0 + y1) / 2, RAIL_TOP - 0.085), "iron_worn", parent=root,
              bevel=False)
        k.box("rail_foot", (0.14, y1 - y0, 0.02), (x, (y0 + y1) / 2, RAIL_TOP - 0.13), "iron_worn", parent=root,
              bevel=False)
    n = 13
    for i in range(n):
        y = y0 + 0.25 + i * (y1 - y0 - 0.5) / (n - 1)
        k.box("sleeper", (2.7, 0.24, 0.1), (0, y, 0.05), "timber_tarred", parent=root, bevel=0.012)
        for sx in (-1, 1):
            k.box("rail_clip", (0.2, 0.12, 0.03), (sx * RAIL_X, y, 0.115), "iron_black", parent=root, bevel=False)


def _rail_wheel(k, root, loc, r, spokes, sx):
    """Rusty cast flanged rail wheel: thick rim, spokes, a big hub with a bolt ring and a
    crank pin; rolls about X."""
    w = k.empty("rail_wheel", loc, parent=root)
    h = 0.07
    vehicle.ring_lathe(k, "wheel_tyre", [(-h, r * 0.78), (-h, r), (h - 0.03, r), (h - 0.03, r * 1.1),
                                         (h, r * 1.1), (h, r * 0.78)], WHEEL, segs=36,
                       rot=vehicle.AXLE_X, parent=w)
    vehicle.ring_lathe(k, "wheel_rim_lip", [(h, r * 0.8), (h + 0.015, r * 0.82), (h + 0.015, r * 0.9),
                                            (h, r * 0.92)], "iron_worn", segs=36, rot=vehicle.AXLE_X, parent=w)
    for i in range(spokes):
        a = 2 * math.pi * i / spokes
        k.box("wheel_spoke", (0.06, r * 0.6, r * 0.16), (0.01, r * 0.5 * math.cos(a), r * 0.5 * math.sin(a)), WHEEL,
              rot=(a - math.pi / 2, 0, 0), parent=w, bevel=0.01)
    k.cylinder("wheel_hub", r * 0.3, 0.18, (-0.04, 0, 0), WHEEL, segs=18, rot=(0, math.pi / 2, 0), parent=w,
               bevel=0.012)
    for i in range(6):
        a = 2 * math.pi * i / 6
        k.cylinder("hub_bolt", 0.014, 0.03, (0.06, r * 0.2 * math.cos(a), r * 0.2 * math.sin(a)), "iron_black",
                   segs=6, rot=(0, math.pi / 2, 0), parent=w, bevel=False)
    k.cylinder("hub_cap", r * 0.12, 0.06, (0.075, 0, 0), "iron_worn", segs=14, rot=(0, math.pi / 2, 0),
               parent=w, bevel=0.006)
    k.cylinder("crank_pin", 0.03, 0.08, (0.09, r * 0.5, 0), "iron_forged", segs=10, rot=(0, math.pi / 2, 0),
               parent=w, bevel=False)
    w.rotation_euler = (0.0, 0.0, 0.0) if sx > 0 else (0.0, 0.0, math.pi)
    _MOTION.wheel(w, (r if sx > 0 else -r) * SCALE)
    return w


def _hull(k, root):
    """Long riveted body with a rounded nose drum in front and the low oval tail tank
    behind (as in the references: both ends round), a middle skirt with the emblem,
    spare rail bundles along both deck edges, axle-box frames and brass cylinders."""
    y0, y1 = Y_BODY0, Y_BODY1
    k.box("body", (2 * HW, y1 - y0, DECK_Z - 0.5), (0, (y0 + y1) / 2, (DECK_Z + 0.5) / 2), G, parent=root,
          bevel=0.03)
    k.box("deck_plate", (2 * HW + 0.04, y1 - y0, 0.05), (0, (y0 + y1) / 2, DECK_Z), WORN, parent=root, bevel=0.006)
    for sx in (-1, 1):
        fx.rivets(k, root, (sx * (HW + 0.005), y0 + 0.1, DECK_Z - 0.06), (sx * (HW + 0.005), y1 - 0.05,
                  DECK_Z - 0.06), 30, (sx, 0, 0), r=0.014)
        fx.rivets(k, root, (sx * (HW + 0.005), y0 + 0.1, 0.6), (sx * (HW + 0.005), y1 - 0.05, 0.6), 30, (sx, 0, 0),
                  r=0.014)
    # nose: a riveted half drum across the body, its top flush with the deck
    zc, r = DECK_Z - 0.46, 0.46
    prof = [(-HW, 0.0), (-HW + 0.01, 0.25), (-HW + 0.05, 0.38), (-HW + 0.13, 0.45), (-HW + 0.28, r),
            (HW - 0.28, r), (HW - 0.13, 0.45), (HW - 0.05, 0.38), (HW - 0.01, 0.25), (HW, 0.0)]
    k.lathe("nose_drum", prof, G, segs=40, loc=(0, y1, zc), rot=vehicle.AXLE_X, parent=root)
    for a in range(-90, 91, 30):
        t = math.radians(a)
        p = (y1 + (r + 0.005) * math.cos(t), zc + (r + 0.005) * math.sin(t))
        fx.rivets(k, root, (-HW + 0.3, p[0], p[1]), (HW - 0.3, p[0], p[1]), 11, (0, math.cos(t), math.sin(t)),
                  r=0.015)
    # tail: a low oval tank lying along the body, a domed riveted end with the ladder
    t = k.empty("tail_tank", (0, y0, DECK_Z - 0.5), parent=root)
    t.scale = (HW / 0.5, 1.0, 1.0)
    k.tube("tank_shell", (0, 0.05, 0), (0, -0.95, 0), 0.5, G, parent=t, segs=40)
    k.lathe("tank_end", [(0.0, 0.5), (-0.1, 0.49), (-0.2, 0.44), (-0.27, 0.34), (-0.31, 0.2), (-0.32, 0.0)], G,
            segs=40, loc=(0, -0.95, 0), parent=t)
    for y in (-0.3, -0.93):
        k.tube("tank_band", (0, y, 0), (0, y - 0.05, 0), 0.508, WORN, parent=t, segs=40, bevel=False)
    for i in range(22):
        a = 2 * math.pi * i / 22
        k.cylinder("rivet", 0.016, 0.01, (0.45 * math.cos(a), -1.02, 0.45 * math.sin(a)), "paint_enemy_worn", segs=8, rot=(math.pi / 2, 0, 0), parent=t, bevel=False)
    tz = DECK_Z - 0.5
    for sx in (-1, 1):
        k.tube("ladder_rail", (sx * 0.2, y0 - 1.3, 0.25), (sx * 0.2, y0 - 1.08, DECK_Z + 0.25), 0.02, "iron_black",
               parent=root, segs=6)
    for i in range(6):
        f = (i + 0.5) / 6
        k.tube("ladder_rung", (-0.2, y0 - 1.3 + f * 0.22, 0.25 + f * (DECK_Z)), (0.2, y0 - 1.3 + f * 0.22,
               0.25 + f * DECK_Z), 0.015, "iron_black", parent=root, segs=6, bevel=False)
    k.box("tank_bumper", (1.3, 0.12, 0.16), (0, y0 - 1.24, tz - 0.28), "timber_tarred", parent=root, bevel=0.015)
    # middle skirt with the emblem and an oxblood band; small wheels peek out under it
    for sx in (-1, 1):
        x = sx * 1.24
        k.box("skirt", (0.06, 1.5, 0.64), (x, 0.0, DECK_Z - 0.3), G, parent=root, bevel=0.012)
        k.box("skirt_top", (0.4, 1.5, 0.05), (sx * 1.06, 0.0, DECK_Z - 0.01), WORN, parent=root, bevel=0.004)
        for z in (DECK_Z - 0.06, DECK_Z - 0.58):
            fx.rivets(k, root, (x + sx * 0.035, -0.7, z), (x + sx * 0.035, 0.7, z), 10, (sx, 0, 0), r=0.015)
        for yy in (-0.72, 0.72):
            fx.rivets(k, root, (x + sx * 0.035, yy, DECK_Z - 0.55), (x + sx * 0.035, yy, DECK_Z - 0.1), 4,
                      (sx, 0, 0), r=0.015)
        fx.emblem(k, root, (x + sx * 0.035, 0.02, DECK_Z - 0.3), (sx, 0, 0), r=0.2)
        # axle-box frames: a sill over each wheel group with hangers down to the big wheels
        for ys in (1, -1):
            ya, yb = ys * 0.8, ys * 3.35
            k.box("side_sill", (0.08, abs(yb - ya), 0.09), (sx * 1.26, (ya + yb) / 2, DECK_Z - 0.17), "iron_black",
                  parent=root, bevel=0.008)
        for y in BIG_Y:
            k.box("horn_guide", (0.06, 0.2, DECK_Z - 0.2 - (RAIL_TOP + R_BIG) + 0.1),
                  (sx * 1.26, y, (DECK_Z - 0.2 + RAIL_TOP + R_BIG) / 2), "iron_black", parent=root, bevel=False)
            k.box("axle_box", (0.1, 0.24, 0.2), (sx * 1.27, y, RAIL_TOP + R_BIG), "iron_black", parent=root,
                  bevel=0.01)
        # brass steam cylinders and rods between the wheels
        for y, d in ((0.78, 1), (-0.78, -1)):
            k.tube("drive_cyl", (sx * 1.32, y, 0.5), (sx * 1.32, y + d * 0.5, 0.5), 0.085, "brass", parent=root,
                   segs=16)
            for e in (0.0, 0.5):
                k.tube("cyl_flange", (sx * 1.32, y + d * (e - 0.02), 0.5), (sx * 1.32, y + d * (e + 0.02), 0.5),
                       0.1, "iron_black", parent=root, segs=16, bevel=False)
            k.tube("drive_rod", (sx * 1.32, y + d * 0.5, 0.5), (sx * 1.32, y + d * 0.95, 0.46), 0.022,
                   "steel_cable", parent=root, segs=8)
    # spare rail bundles along both deck edges (front and rear), strapped on brackets
    for sx in (-1, 1):
        for ya, yb in ((1.25, 2.75), (-1.35, -2.25)):
            for j, (dx, dz) in enumerate(((0.0, 0.0), (0.1, 0.0), (0.2, 0.0), (0.05, 0.09), (0.15, 0.09))):
                x = sx * (HW + 0.06 + dx)
                k.box("spare_rail", (0.07, yb - ya if ya > 0 else ya - yb, 0.085),
                      (x, (ya + yb) / 2, DECK_Z + 0.06 + dz), "steel_worn", parent=root, bevel=0.008)
            for f in (0.15, 0.85):
                yy = ya + (yb - ya) * f
                k.box("rail_strap", (0.3, 0.05, 0.03), (sx * (HW + 0.16), yy, DECK_Z + 0.2), "iron_black",
                      parent=root, bevel=False)
                k.box("rail_bracket", (0.32, 0.06, 0.05), (sx * (HW + 0.14), yy, DECK_Z), "iron_black",
                      parent=root, bevel=False)


def _front_deck(k, root):
    """Winch on a riveted pedestal: cable drum between arched frames, a big spoked hand
    wheel, a brass telescope on a post, a ready shell upright on its brass ring."""
    top = DECK_Z + 0.45
    k.box("winch_base", (0.9, 0.8, top - DECK_Z), (-0.1, 2.05, (top + DECK_Z) / 2), G, parent=root, bevel=0.015)
    fx.rivets(k, root, (-0.52, 2.455, top - 0.04), (0.32, 2.455, top - 0.04), 8, (0, 1, 0), r=0.014)
    fx.rivets(k, root, (-0.52, 1.645, top - 0.04), (0.32, 1.645, top - 0.04), 8, (0, -1, 0), r=0.014)
    dz = WINCH_HW[2]
    for x in (-0.46, 0.22):
        k.plate("winch_frame", [(1.75, top), (2.35, top), (2.28, dz), (2.18, dz + 0.2), (1.92, dz + 0.2),
                                (1.82, dz)], 0.06, x, WORN, parent=root, bevel=0.01)
    k.cylinder("winch_drum", 0.22, 0.62, (-0.12, 2.05, dz), "iron_black", segs=28, rot=(0, math.pi / 2, 0),
               parent=root, bevel=0.01)
    for x in (-0.42, 0.18):
        k.cylinder("drum_flange", 0.3, 0.03, (x, 2.05, dz), "iron_forged", segs=28, rot=(0, math.pi / 2, 0),
                   parent=root, bevel=False)
    for i in range(9):
        k.torus("winch_cable", 0.235, 0.021, (-0.38 + i * 0.065, 2.05, dz), "steel_cable",
                rot=(0, math.pi / 2, 0), parent=root, segs=28, tube_segs=5)
    k.hose("winch_cable_run", [(-0.1, 2.05, dz - 0.25), (-0.1, 1.6, DECK_Z + 0.6), (-0.1, 0.8, Z0 + 0.5)],
           0.02, "steel_cable", parent=root)
    k.cylinder("winch_axle", 0.045, 0.9, (0.0, 2.05, dz), "steel_worn", segs=12, rot=(0, math.pi / 2, 0),
               parent=root, bevel=False)
    hw = Vector(WINCH_HW)
    k.torus("hand_wheel", R_HAND, 0.02, hw, "iron_black", rot=(0, math.pi / 2, 0), parent=root, segs=32, tube_segs=6)
    for i in range(6):
        a = 2 * math.pi * i / 6
        k.tube("hand_spoke", hw, hw + Vector((0, R_HAND * math.cos(a), R_HAND * math.sin(a))), 0.013, "iron_black",
               parent=root, segs=6, bevel=False)
    k.cylinder("hand_hub", 0.06, 0.08, hw, "iron_black", segs=12, rot=(0, math.pi / 2, 0), parent=root,
               bevel=False)
    k.tube("winch_crank", hw + Vector((0.02, 0.0, R_HAND)), hw + Vector((0.12, 0.0, R_HAND)), 0.018, "brass",
           parent=root, segs=6)
    # telescope on a post at the front corner of the winch
    p = Vector((-0.42, 2.38, top))
    k.tube("rf_post", p, p + Vector((0, 0, 0.72)), 0.03, "iron_black", parent=root, segs=8)
    k.box("rf_yoke", (0.08, 0.1, 0.12), p + Vector((0, 0, 0.75)), "brass", parent=root, bevel=False)
    k.tube("rf_tube", p + Vector((0, -0.3, 0.83)), p + Vector((0, 0.32, 0.89)), 0.045, "brass", parent=root,
           segs=16, radius_end=0.06)
    k.tube("rf_eyepiece", p + Vector((0, -0.42, 0.82)), p + Vector((0, -0.3, 0.83)), 0.028, "iron_black",
           parent=root, segs=10)
    k.cylinder("rf_hood", 0.07, 0.08, p + Vector((0, 0.34, 0.89)), "iron_black", segs=14,
               rot=(-math.pi / 2, 0, 0), parent=root, bevel=False)
    # a ready shell standing on its brass ring by the winch
    x, y = -0.66, 2.3
    k.cylinder("shell_ring", 0.17, 0.08, (x, y, DECK_Z + 0.04), "brass", segs=20, parent=root, bevel=0.01)
    k.lathe("shell", [(0.0, 0.13), (0.34, 0.13), (0.4, 0.14), (0.42, 0.13), (0.6, 0.1), (0.72, 0.04),
                      (0.75, 0.0)], "gunmetal", segs=20, loc=(x, y, DECK_Z + 0.08), rot=(math.pi / 2, 0, 0),
            parent=root)
    k.tube("shell_band", (x, y, DECK_Z + 0.42), (x, y, DECK_Z + 0.48), 0.142, "copper", parent=root, segs=20,
           bevel=False)


def _mount(k, root):
    """Oval turntable with a chain round its rim, two tall riveted cheeks (emblem with
    the spear, elevation gears and a hand wheel on the front foot), a dark hood behind
    the breech and the fat jacketed barrel."""
    tt = k.cylinder("turntable", 1.0, TT_H, (0, TURN_Y, DECK_Z + TT_H / 2), WORN, segs=64, parent=root,
                    bevel=0.015)
    tt.scale = (TT_RX, TT_RY, 1.0)
    rim = k.torus("turntable_rim", 1.0, 0.03, (0, TURN_Y, DECK_Z + TT_H - 0.03), "iron_forged", parent=root,
                  segs=64, tube_segs=6)
    rim.scale = (TT_RX + 0.01, TT_RY + 0.01, 1.0)
    for i in range(36):
        a = 2 * math.pi * i / 36
        p = (TT_RX * 0.93 * math.cos(a), TURN_Y + TT_RY * 0.93 * math.sin(a), DECK_Z + TT_H + 0.005)
        k.cylinder("rivet", 0.018, 0.012, p, "paint_enemy_worn", segs=8, parent=root, bevel=False)
    # the chain round the rim, hanging in shallow swags between hooks
    n = 80
    pts = []
    for i in range(n + 1):
        a = math.radians(-120) + math.radians(260) * i / n
        sag = 0.06 * abs(math.sin(a * 6))
        pts.append(Vector(((TT_RX + 0.05) * math.cos(a), TURN_Y + (TT_RY + 0.05) * math.sin(a),
                           DECK_Z + TT_H - 0.06 - sag)))
    for i in range(n):
        c, d = (pts[i] + pts[i + 1]) / 2, pts[i + 1] - pts[i]
        e = d.to_track_quat("Z", "Y").to_euler()
        e.rotate_axis("Z", (math.pi / 2) * (i % 2))
        e.rotate_axis("X", math.pi / 2)
        lk = k.torus("chain_link", 0.03, 0.009, c, "iron_black", rot=e, parent=root, segs=10, tube_segs=4)
        lk.scale = (1.0, 1.5, 1.0)
    k.box("carriage", (2 * CHEEK_X - 0.1, 1.7, 0.3), (0, TURN_Y - 0.35, Z0 + 0.15), "iron_forged", parent=root,
          bevel=0.02)
    # cheek outline (y, z over Z0): straight rear edge, flat top, a round shoulder, the
    # front edge falling to a sloped foot that carries the gears
    out = [(-1.2, 0.0), (0.78, 0.0), (0.78, 0.22), (-0.12, 1.0)]
    for i in range(7):
        t = math.radians(0 + 90 * i / 6)
        out.append((-0.57 + 0.45 * math.cos(t), 1.55 + 0.45 * math.sin(t)))
    out.append((-1.2, 2.0))
    for sx in (-1, 1):
        x = sx * CHEEK_X
        k.plate("cheek", [(TURN_Y + y, Z0 + z) for y, z in out], 0.09, x, G, parent=root, bevel=0.012)
        xo = x + sx * 0.05
        for (ya, za), (yb, zb) in zip(out, out[1:] + out[:1]):
            d = math.hypot(yb - ya, zb - za)
            if d < 0.12:
                continue
            cy, cz = -0.35, 0.9
            fa, fb = 0.07 / max(math.hypot(ya - cy, za - cz), 0.1), 0.07 / max(math.hypot(yb - cy, zb - cz), 0.1)
            fx.rivets(k, root, (xo, TURN_Y + ya - (ya - cy) * fa, Z0 + za - (za - cz) * fa),
                      (xo, TURN_Y + yb - (yb - cy) * fb, Z0 + zb - (zb - cz) * fb), max(2, int(d / 0.13)),
                      (sx, 0, 0), r=0.016)
        fx.emblem(k, root, (xo, TURN_Y - 0.62, Z0 + 0.95), (sx, 0, 0), r=0.19)
        # trunnion bearing
        k.cylinder("trunnion_cap", 0.2, 0.12, (x + sx * 0.04, PIVOT.y, PIVOT.z), "iron_forged", segs=22,
                   rot=(0, math.pi / 2, 0), parent=root, bevel=0.01)
        k.cylinder("trunnion_bolt", 0.07, 0.06, (x + sx * 0.12, PIVOT.y, PIVOT.z), "brass", segs=12,
                   rot=(0, math.pi / 2, 0), parent=root, bevel=False)
        # elevation train on the outer face of the foot: big spoked gear, upper gear with
        # the hand wheel, a small pinion at the toe
        g1 = Vector((x + sx * 0.1, TURN_Y + 0.28, Z0 + 0.42))
        _gear(k, root, g1, 0.38, 26)
        g2 = Vector((x + sx * 0.1, TURN_Y - 0.06, Z0 + 1.0))
        _gear(k, root, g2, 0.25, 18)
        g3 = Vector((x + sx * 0.1, TURN_Y + 0.74, Z0 + 0.2))
        _gear(k, root, g3, 0.13, 10)
        hw = g2 + Vector((sx * 0.13, 0.0, 0.0))
        k.torus("hand_wheel", 0.21, 0.02, hw, "steel_worn", rot=(0, math.pi / 2, 0), parent=root, segs=24,
                tube_segs=6)
        for i in range(6):
            a = i * math.pi / 3
            k.tube("hand_spoke", hw, hw + Vector((0, 0.2 * math.cos(a), 0.2 * math.sin(a))), 0.012,
                   "steel_worn", parent=root, segs=6, bevel=False)
        # the chain dropping from the toe of the cheek to the rim
        from .ram import _chain
        _chain(k, root, (x + sx * 0.08, TURN_Y + 0.7, Z0 + 0.05), (x + sx * 0.35, TURN_Y + 1.0, DECK_Z + 0.1),
               r=0.03)
    # dark arched guard behind the breech: a half ring standing across the mount between
    # the cheeks' rear edges (a C-shaped band from above, an arch with a hole from behind)
    hc = Vector((0.0, TURN_Y - 1.1, Z0 + 1.45))
    ro, ri = 0.98, 0.56
    outl = [(ro * math.cos(math.radians(a)), ro * math.sin(math.radians(a))) for a in range(-25, 206, 10)]
    outl += [(ri * math.cos(math.radians(a)), ri * math.sin(math.radians(a))) for a in range(205, -26, -10)]
    g = k.empty("breech_guard", hc, parent=root)
    g.rotation_euler = (math.radians(-12), 0, 0)
    k.prism("guard_plate", outl, 0.07, "iron_forged", parent=g)
    for a in range(-15, 196, 15):
        t = math.radians(a)
        k.cylinder("rivet", 0.017, 0.012, ((ro - 0.06) * math.cos(t), -0.04, (ro - 0.06) * math.sin(t)),
                   "paint_enemy_worn", segs=8, rot=(math.pi / 2, 0, 0), parent=g, bevel=False)
    # the barrel: a pale steel jacket, fat muzzle section with a rolled lip, a long red
    # riveted strap, a thick bolted collar at the breech
    b = k.empty("barrel", PIVOT, parent=root)
    b.rotation_euler = (ELEV, 0, 0)
    b.scale = (1.0, 1.12, 1.0)       # the references' barrel is long for its girth
    prof = [(-0.7, 0.0), (-0.7, 0.3), (-0.62, 0.38), (-0.3, 0.44), (-0.3, 0.55), (0.05, 0.55), (0.08, 0.46),
            (0.9, 0.46), (0.9, 0.52), (0.98, 0.52), (1.02, 0.5), (2.0, 0.5), (2.05, 0.56), (2.33, 0.56),
            (2.38, 0.52), (2.4, 0.38), (2.4, 0.0)]
    k.lathe("barrel_body", prof, G, segs=48, parent=b)
    k.cylinder("bore", 0.375, 0.02, (0, 2.395, 0), "bore", segs=32, rot=(-math.pi / 2, 0, 0), parent=b, bevel=False)
    for i in range(12):
        a = 2 * math.pi * i / 12
        k.cylinder("collar_bolt", 0.03, 0.04, (0.56 * math.cos(a), -0.12, 0.56 * math.sin(a)), "iron_black",
                   segs=8, rot=(0, math.pi / 2 - a, 0), parent=b, bevel=False)
    k.torus("barrel_hoop", 0.51, 0.025, (0, 1.6, 0), "iron_forged", rot=(math.pi / 2, 0, 0), parent=b, segs=48,
            tube_segs=6)
    for ya, yb, rr in ((0.35, 0.92, 0.47), (0.92, 1.98, 0.51)):
        k.box("barrel_strap", (0.13, yb - ya, 0.02), (0.0, (ya + yb) / 2, rr), RED, parent=b, bevel=False)
        fx.rivets(k, b, (0.0, ya + 0.06, rr + 0.012), (0.0, yb - 0.06, rr + 0.012),
                  max(2, int((yb - ya) / 0.16)), (0, 0, 1), r=0.016)
    k.cylinder("trunnion", 0.15, 1.3, (-0.65, 0, 0), "iron_forged", segs=20, rot=(0, math.pi / 2, 0), parent=b,
               bevel=0.01)
    # toothed elevation arc fixed to the barrel, just inside each cheek
    for sx in (-1, 1):
        for i in range(14):
            th = math.radians(-8 + i * 6)
            r = 0.78
            k.box("arc_tooth", (0.05, 0.05, 0.07), (sx * 0.6, r * math.sin(th), -r * math.cos(th)), "iron_forged",
                  rot=(th, 0, 0), parent=b, bevel=False)
        k.plate("arc_web", [(0.0, -0.2), (0.75 * math.sin(math.radians(75)), -0.75 * math.cos(math.radians(75))),
                            (0.72 * math.sin(math.radians(30)), -0.72 * math.cos(math.radians(30))),
                            (0.72 * math.sin(math.radians(-8)), -0.72 * math.cos(math.radians(-8)))], 0.04, sx * 0.6,
                "iron_forged", parent=b, bevel=False)


def _gear(k, root, c, r, teeth):
    """Spur gear in the YZ plane at c: rim, teeth, spokes, hub."""
    vehicle.ring_lathe(k, "gear_rim", [(-0.04, r * 0.82), (-0.04, r), (0.04, r), (0.04, r * 0.82)], "iron_forged",
                       segs=max(24, teeth * 2), loc=c, rot=vehicle.AXLE_X, parent=root)
    for i in range(teeth):
        a = 2 * math.pi * i / teeth
        k.box("gear_tooth", (0.08, 0.05, 0.06), c + Vector((0, (r + 0.025) * math.cos(a), (r + 0.025) * math.sin(a))),
              "iron_forged", rot=(a - math.pi / 2, 0, 0), parent=root, bevel=False)
    for i in range(6 if r > 0.25 else 0):
        a = 2 * math.pi * i / 6
        k.box("gear_spoke", (0.05, r * 0.7, 0.05), c + Vector((0, r * 0.45 * math.cos(a), r * 0.45 * math.sin(a))),
              "iron_forged", rot=(a - math.pi / 2, 0, 0), parent=root, bevel=False)
    k.cylinder("gear_hub", r * 0.22 if r > 0.25 else r * 0.82, 0.1, c - Vector((0.05, 0, 0)), "iron_forged",
               segs=18, rot=(0, math.pi / 2, 0), parent=root, bevel=0.006)
    k.cylinder("gear_boss", r * 0.1 + 0.02, 0.04, c + Vector((0.05, 0, 0)), "brass", segs=12,
               rot=(0, math.pi / 2, 0), parent=root, bevel=False)


def _steam_plant(k, root):
    """Vertical boiler right behind the cheeks: riveted shell, steel dome with the stack
    rising from it, the firebox door facing the rear; gauges on posts, brass pipes and
    red valve wheels between it and the mount."""
    vb = Vector((0.0, -2.55, DECK_Z))
    h, r = 1.05, 0.38
    k.tube("boiler", vb, vb + Vector((0, 0, h)), r, G, parent=root, segs=36)
    k.tube("boiler_foot", vb, vb + Vector((0, 0, 0.12)), r + 0.04, "iron_forged", parent=root, segs=36)
    for z in (0.35, 0.75):
        k.tube("boiler_band", vb + Vector((0, 0, z)), vb + Vector((0, 0, z + 0.05)), r + 0.008, WORN, parent=root,
               segs=36, bevel=False)
        for i in range(16):
            a = 2 * math.pi * i / 16
            k.cylinder("rivet", 0.014, 0.01, vb + Vector(((r + 0.012) * math.cos(a), (r + 0.012) * math.sin(a),
                       z + 0.025)), "paint_enemy_worn", segs=8, rot=(0, math.pi / 2, a), parent=root, bevel=False)
    k.lathe("boiler_dome", [(0.0, r + 0.01), (0.1, r), (0.22, r * 0.78), (0.3, r * 0.45), (0.33, 0.0)], G, segs=36,
            loc=vb + Vector((0, 0, h)), rot=(math.pi / 2, 0, 0), parent=root)
    k.tube("dome_ring", vb + Vector((0, 0, h - 0.02)), vb + Vector((0, 0, h + 0.03)), r + 0.02, "brass",
           parent=root, segs=36, bevel=False)
    st = vb + Vector((0.0, -0.08, h + 0.25))
    k.tube("stack", st, st + Vector((0, 0, 0.95)), 0.1, "steel_worn", parent=root, segs=16)
    k.tube("stack_band", st + Vector((0, 0, 0.3)), st + Vector((0, 0, 0.36)), 0.112, "brass", parent=root, segs=16,
           bevel=False)
    k.cylinder("stack_cap", 0.14, 0.09, st + Vector((0, 0, 0.95)), "iron_black", segs=16, parent=root,
               radius_top=0.11)
    # firebox door and grate facing the rear, a coal chute below
    fd = vb + Vector((0, -r - 0.01, 0.38))
    k.box("firebox_frame", (0.4, 0.05, 0.38), fd, "iron_rust", parent=root, bevel=0.01)
    k.box("firebox_glow", (0.3, 0.02, 0.26), fd + Vector((0, -0.03, 0)), "ember", parent=root, bevel=False)
    for i in range(6):
        k.box("door_rib", (0.035, 0.03, 0.28), fd + Vector((-0.125 + i * 0.05, -0.05, 0)), "iron_black",
              parent=root, bevel=False)
    k.box("door_latch", (0.2, 0.03, 0.03), fd + Vector((0.06, -0.05, 0.05)), "brass", parent=root, bevel=False)
    # gauges on posts, valves and pipes between boiler and mount
    for x, y, hh, n in ((0.45, -1.85, 0.95, (0.2, 1, 0.1)), (-0.42, -1.95, 0.7, (-0.2, 1, 0.1)),
                        (0.2, -2.12, 1.3, (0, 1, 0.15))):
        k.tube("gauge_post", (x, y, DECK_Z), (x, y, DECK_Z + hh), 0.018, "brass", parent=root, segs=6)
        fx.gauge(k, root, (x, y + 0.02, DECK_Z + hh + 0.05), n, r=0.075)
    fx.gauge(k, root, (0.0, -2.55 + r + 0.01, DECK_Z + 0.62), (0, 1, 0), r=0.09)
    for x, y, z in ((0.32, -2.2, DECK_Z + 1.12), (-0.3, -2.25, DECK_Z + 0.9), (0.62, -1.6, DECK_Z + 0.45)):
        k.tube("valve_stem", (x, y, DECK_Z), (x, y, z), 0.022, "brass", parent=root, segs=6)
        k.torus("valve_wheel", 0.075, 0.013, (x, y, z), RED, parent=root, segs=16, tube_segs=4)
        for i in range(3):
            a = i * math.pi / 3
            k.box("valve_spoke", (0.14, 0.012, 0.012), (x, y, z), RED, rot=(0, 0, a), parent=root, bevel=False)
    k.hose("steam_pipe", [(0.3, -2.25, DECK_Z + 0.75), (0.45, -1.7, DECK_Z + 0.55), (0.55, -1.2, Z0 + 0.25)],
           0.035, "brass", parent=root)
    k.hose("steam_pipe", [(-0.28, -2.3, DECK_Z + 0.5), (-0.45, -1.7, DECK_Z + 0.35), (-0.5, -1.3, Z0 + 0.15)],
           0.035, "copper", parent=root)
    k.hose("feed_pipe", [(0.38, -2.7, DECK_Z + 0.2), (0.7, -2.0, DECK_Z + 0.12), (0.75, -1.0, DECK_Z + 0.08)],
           0.03, "copper", parent=root)
    k.tube("whistle", (0.12, -2.4, DECK_Z + h + 0.15), (0.12, -2.4, DECK_Z + h + 0.42), 0.03, "brass",
           parent=root, segs=10)
    for x, y, col in ((0.62, -2.35, "glass_green"), (-0.6, -2.4, RED)):
        k.cylinder("bottle", 0.08, 0.3, (x, y, DECK_Z + 0.15), col, segs=14, parent=root, bevel=0.02)
    fx.lamp(k, root, (0.7, -3.0, DECK_Z - 0.1), (0.3, -1, 0.1), r=0.08)
