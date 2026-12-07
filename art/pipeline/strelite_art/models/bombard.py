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

SPRITE_FRAME_M = 11.0
LENGTH_M = 6.6
RADIUS_M = 3.0            # proposed game radius 0.75 tiles
G, WORN = "paint_siege", "paint_siege_worn"
RED = fx.RED
RAIL_X, RAIL_TOP = 1.05, 0.2      # rails run between the two wheel rows (read as one track)
R_SMALL, R_BIG = 0.3, 0.45
SPOKES_SMALL = 8
SPOKES_BIG = 12                       # 12 / 0.45 = 8 / 0.3: both repeat after the same roll
SMALL_Y = (-2.15, -1.25, 1.3, 2.2)
BIG_Y = (-2.6, -1.7, -0.8, 0.85, 1.75, 2.65)
SMALL_X, BIG_X = 0.92, 1.18
DECK_Z = 1.18
TURN_Y = -0.15
ELEV = math.radians(50)

MOVE_FRAMES = 4
MOVE_KIND = "wheels"
MOVE_CYCLE_M = 2 * math.pi * R_SMALL / SPOKES_SMALL
_MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)


def set_move_frame(f, scene=None):
    _MOTION.set(f)


def build(style, level=1):
    global _MOTION
    _MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)
    k = Kit(style)
    root = k.empty("bombard")
    mp.set_reference(root)
    _rails(k, root)
    for sx in (-1, 1):
        for y in SMALL_Y:
            _rail_wheel(k, root, (sx * SMALL_X, y, RAIL_TOP + R_SMALL), R_SMALL, SPOKES_SMALL, sx)
        for y in BIG_Y:
            _rail_wheel(k, root, (sx * BIG_X, y, RAIL_TOP + R_BIG), R_BIG, SPOKES_BIG, sx)
    _hull(k, root)
    _front_deck(k, root)
    _mount(k, root)
    _steam_plant(k, root)
    _crew(k, root)
    return root, root


def _crew(k, root):
    from . import crew
    # one at the winch hand wheel, one carrying a shell up to the loading deck
    crew.crewman(k, root, (0.62, 1.08, DECK_Z + 0.03), 0.0, 1,
                 hands={"R": ((0.0, 0.6, 0.92), (0, 1, 0), (0, 0, 1)), "L": ((0.0, 0.7, 1.13), (0, 1, 0.3), (0, 0, 1))})
    crew.crewman(k, root, (-0.55, 0.9, DECK_Z + 0.03), 0.25, 2,
                 hands={"R": ((-0.15, 0.34, 1.0), (0.4, 1, 0), (0, 0, 1)), "L": ((0.15, 0.34, 1.0), (-0.4, 1, 0), (0, 0, 1))},
                 prop=crew.shell_prop)


# ---------------------------------------------------------------------------
def _rails(k, root):
    """Two rail sections on timber sleepers under the platform."""
    y0, y1 = -3.55, 3.7
    for sx in (-1, 1):
        x = sx * RAIL_X
        k.box("rail_head", (0.075, y1 - y0, 0.05), (x, (y0 + y1) / 2, RAIL_TOP - 0.025), "steel_worn", parent=root,
              bevel=0.006)
        k.box("rail_web", (0.025, y1 - y0, 0.07), (x, (y0 + y1) / 2, RAIL_TOP - 0.085), "iron_worn", parent=root,
              bevel=False)
        k.box("rail_foot", (0.14, y1 - y0, 0.02), (x, (y0 + y1) / 2, RAIL_TOP - 0.13), "iron_worn", parent=root,
              bevel=False)
    n = 12
    for i in range(n):
        y = y0 + 0.25 + i * (y1 - y0 - 0.5) / (n - 1)
        k.box("sleeper", (2.7, 0.24, 0.1), (0, y, 0.05), "timber_tarred", parent=root, bevel=0.012)
        for sx in (-1, 1):
            k.box("rail_clip", (0.2, 0.12, 0.03), (sx * RAIL_X, y, 0.115), "iron_black", parent=root, bevel=False)


def _rail_wheel(k, root, loc, r, spokes, sx):
    """Cast iron flanged rail wheel with spokes, a brass hub cap; rolls about X."""
    w = k.empty("rail_wheel", loc, parent=root)
    h = 0.07
    vehicle.ring_lathe(k, "wheel_tyre", [(-h, r * 0.86), (-h, r), (h - 0.03, r), (h - 0.03, r * 1.12),
                                         (h, r * 1.12), (h, r * 0.86)], "iron_worn", segs=36,
                       rot=vehicle.AXLE_X, parent=w)
    for i in range(spokes):
        a = 2 * math.pi * i / spokes
        k.box("wheel_spoke", (0.05, r * 0.72, 0.045), (0, r * 0.5 * math.cos(a), r * 0.5 * math.sin(a)), WORN,
              rot=(a - math.pi / 2, 0, 0), parent=w, bevel=0.01)
    k.cylinder("wheel_hub", r * 0.24, 0.18, (-0.09, 0, 0), WORN, segs=16, rot=(0, math.pi / 2, 0), parent=w,
               bevel=0.01)
    k.cylinder("hub_cap", r * 0.14, 0.05, (-sx * 0.0 + 0.09 * 1, 0, 0), "brass", segs=14, rot=(0, math.pi / 2, 0),
               parent=w, bevel=0.006)
    k.cylinder("crank_pin", 0.035, 0.08, (0.08, r * 0.45, 0), "brass", segs=10, rot=(0, math.pi / 2, 0),
               parent=w, bevel=False)
    w.rotation_euler = (0.0, 0.0, 0.0) if sx > 0 else (0.0, 0.0, math.pi)
    _MOTION.wheel(w, r if sx > 0 else -r)
    return w


def _hull(k, root):
    """Narrow riveted body over the wheels, side frames with axle boxes and brass
    cylinders, a skirt plate with the emblem in the middle, the rounded nose."""
    y0, y1 = -2.0, 2.62
    k.box("body", (1.5, y1 - y0, DECK_Z - 0.62), (0, (y0 + y1) / 2, (DECK_Z + 0.62) / 2), G, parent=root,
          bevel=0.02)
    k.box("deck_plate", (1.95, y1 - y0 + 0.1, 0.06), (0, (y0 + y1) / 2, DECK_Z), WORN, parent=root, bevel=0.006)
    # nose: a riveted half drum across the full width
    prof = [(-1.36, 0.0), (-1.34, 0.22), (-1.28, 0.36), (-1.16, 0.46), (-1.0, 0.5), (1.0, 0.5), (1.16, 0.46),
            (1.28, 0.36), (1.34, 0.22), (1.36, 0.0)]
    k.lathe("nose_drum", prof, G, segs=40, loc=(0, y1, 0.72), rot=vehicle.AXLE_X, parent=root)
    for a in range(-60, 91, 30):
        t = math.radians(a)
        p = (y1 + 0.51 * math.cos(t), 0.72 + 0.51 * math.sin(t))
        fx.rivets(k, root, (-1.28, p[0], p[1]), (1.28, p[0], p[1]), 14, (0, math.cos(t), math.sin(t)), r=0.016)
    k.box("nose_deck", (2.7, 0.5, 0.06), (0, y1 + 0.25, 1.22 - 0.03), WORN, parent=root, bevel=0.004)
    for sx in (-1, 1):
        # side frame (sill) over both wheel rows with axle boxes and horn guides
        k.box("side_sill", (0.08, y1 - y0 + 0.9, 0.08), (sx * 1.38, (y0 + y1) / 2 - 0.45, RAIL_TOP + 2 * R_BIG + 0.08),
              WORN, parent=root, bevel=0.006)
        for y in BIG_Y:
            k.box("sill_bracket", (0.45, 0.08, 0.06), (sx * 1.17, y + 0.3, RAIL_TOP + 2 * R_BIG + 0.08), "iron_black",
                  parent=root, bevel=False)
        for y in BIG_Y:
            k.box("horn_guide", (0.08, 0.22, 0.42), (sx * 1.3, y, RAIL_TOP + R_BIG + 0.1), "iron_black", parent=root,
                  bevel=False)
        # middle skirt with the emblem and an oxblood band
        k.box("skirt", (0.06, 1.45, 0.82), (sx * 1.0, 0.02, DECK_Z - 0.5), G, parent=root, bevel=0.01)
        fx.rivets(k, root, (sx * 1.035, -0.66, DECK_Z - 0.85), (sx * 1.035, 0.7, DECK_Z - 0.85), 9, (sx, 0, 0),
                  r=0.015)
        fx.emblem(k, root, (sx * 1.035, 0.02, DECK_Z - 0.45), (sx, 0, 0), r=0.22)
        k.box("skirt_band", (0.012, 1.45, 0.08), (sx * 1.032, 0.02, DECK_Z - 0.16), RED, parent=root, bevel=False)
        # brass steam cylinders driving the wheel groups
        for y, d in ((1.3, 1), (-1.25, -1)):
            k.tube("drive_cyl", (sx * 1.06, y - d * 0.05, 0.62), (sx * 1.06, y - d * 0.55, 0.62), 0.09, "brass",
                   parent=root, segs=16)
            k.tube("drive_rod", (sx * 1.06, y - d * 0.05, 0.62), (sx * 1.06, y + d * 0.35, 0.55), 0.025,
                   "steel_cable", parent=root, segs=8)


def _front_deck(k, root):
    """Raised loading deck: shell winch, hand wheel, ready shells, range-finder, spare rails."""
    y0, y1, top = 1.45, 2.55, DECK_Z + 0.32
    k.box("loading_deck", (1.7, y1 - y0, top - DECK_Z), (0.15, (y0 + y1) / 2, (top + DECK_Z) / 2), G, parent=root,
          bevel=0.015)
    fx.rivets(k, root, (-0.78, y1 + 0.005, top - 0.05), (1.08, y1 + 0.005, top - 0.05), 12, (0, 1, 0), r=0.015)
    # winch: drum with cable, two cheeks, a big spoked hand wheel
    for x in (-0.15, 0.45):
        k.box("winch_cheek", (0.06, 0.4, 0.72), (x, 1.95, top + 0.626), WORN, parent=root, bevel=0.01)
    k.cylinder("winch_drum", 0.18, 0.54, (-0.12, 1.95, top + 0.62), "iron_black", segs=24, rot=(0, math.pi / 2, 0),
               parent=root, bevel=0.01)
    for i in range(7):
        k.torus("winch_cable", 0.185, 0.018, (-0.08 + i * 0.07, 1.95, top + 0.62), "steel_cable",
                rot=(0, math.pi / 2, 0), parent=root, segs=24, tube_segs=4)
    hw = (0.62, 1.95, top + 0.62)
    k.torus("hand_wheel", 0.26, 0.022, hw, "iron_black", rot=(0, math.pi / 2, 0), parent=root, segs=28, tube_segs=6)
    for i in range(5):
        a = 2 * math.pi * i / 5
        k.tube("hand_spoke", hw, (hw[0], hw[1] + 0.25 * math.cos(a), hw[2] + 0.25 * math.sin(a)), 0.014,
               "iron_black", parent=root, segs=6, bevel=False)
    k.tube("winch_crank", (0.75, 1.95, top + 0.62), (0.75, 1.95 + 0.18, top + 0.62 + 0.18), 0.018, "brass",
           parent=root, segs=6)
    # ready shells standing on the deck
    for i, (x, y) in enumerate(((-0.5, 1.7), (-0.25, 1.7))):
        k.lathe("shell", [(0.0, 0.13), (0.34, 0.13), (0.4, 0.14), (0.42, 0.13), (0.6, 0.1), (0.72, 0.04),
                          (0.75, 0.0)], "gunmetal", segs=20, loc=(x, y, top), rot=(-math.pi / 2, 0, 0)
                if False else (math.pi / 2, 0, 0), parent=root)
        k.tube("shell_band", (x, y, top + 0.34), (x, y, top + 0.4), 0.142, "copper", parent=root, segs=20,
               bevel=False)
    # range-finder: post and a long brass tube with eyepieces
    p = Vector((0.75, 2.35, top))
    k.tube("rf_post", p, p + Vector((0, 0, 0.62)), 0.035, "iron_black", parent=root, segs=8)
    k.tube("rf_tube", p + Vector((-0.42, 0, 0.66)), p + Vector((0.42, 0, 0.66)), 0.055, "brass", parent=root,
           segs=16)
    for sx in (-1, 1):
        k.cylinder("rf_cap", 0.07, 0.06, p + Vector((sx * 0.42, 0, 0.66)), "iron_black", segs=14,
                   rot=(0, math.pi / 2, 0), parent=root, bevel=False)
    k.tube("rf_eyepiece", p + Vector((0, 0, 0.66)), p + Vector((0, -0.16, 0.66)), 0.03, "iron_black", parent=root,
           segs=10)
    # spare rail sections stacked along the left edge
    for j, (dx, dz) in enumerate(((0, 0), (0.12, 0), (0.24, 0), (0.06, 0.1), (0.18, 0.1))):
        x = -1.25 + dx
        k.box("spare_rail", (0.07, 1.7, 0.1), (x, 0.0 + 1.05 * 0.0 + 1.3, DECK_Z + 0.07 + dz), "steel_worn",
              parent=root, bevel=0.008)


def _mount(k, root):
    """Turntable, cheek plates with gears, the barrel and its shield."""
    z0 = DECK_Z + 0.2
    k.cylinder("turntable", 1.3, 0.18, (0, TURN_Y, DECK_Z + 0.02), WORN, segs=56, parent=root, bevel=0.012)
    k.cylinder("turntable_rim", 1.33, 0.05, (0, TURN_Y, DECK_Z + 0.1), "brass", segs=56, parent=root, bevel=False)
    for i in range(48):
        a = 2 * math.pi * i / 48
        k.box("ring_tooth", (0.06, 0.04, 0.06), (1.36 * math.cos(a), TURN_Y + 1.36 * math.sin(a), DECK_Z + 0.06),
              "iron_black", rot=(0, 0, a), parent=root, bevel=False)
    k.box("carriage", (1.2, 1.9, 0.3), (0, TURN_Y, z0 + 0.15), G, parent=root, bevel=0.02)
    piv = Vector((0, TURN_Y - 0.15, z0 + 1.05))
    out = [(-0.95, 0.0), (0.95, 0.0), (0.95, 0.4), (-0.15, 2.0), (-0.95, 2.0)]
    for sx in (-1, 1):
        x = sx * 0.64
        k.plate("cheek", [(TURN_Y + y, z0 + z) for y, z in out], 0.09, x, G, parent=root, bevel=0.012)
        for (ya, za), (yb, zb) in zip(out, out[1:] + out[:1]):
            fx.rivets(k, root, (x + sx * 0.05, TURN_Y + ya * 0.9, z0 + 0.08 + za * 0.92),
                      (x + sx * 0.05, TURN_Y + yb * 0.9, z0 + 0.08 + zb * 0.92), 7, (sx, 0, 0), r=0.016)
        fx.emblem(k, root, (x + sx * 0.05, TURN_Y - 0.55, z0 + 0.95), (sx, 0, 0), r=0.2)
        k.box("cheek_band", (0.012, 0.12, 1.5), (x + sx * 0.05, TURN_Y - 0.25, z0 + 1.0), RED, parent=root,
              bevel=False)
        # trunnion bearing
        k.cylinder("trunnion_cap", 0.2, 0.12, (x + sx * 0.04, piv.y, piv.z), "iron_forged", segs=22,
                   rot=(0, math.pi / 2, 0), parent=root, bevel=0.01)
        k.cylinder("trunnion_bolt", 0.07, 0.06, (x + sx * 0.12, piv.y, piv.z), "brass", segs=12,
                   rot=(0, math.pi / 2, 0), parent=root, bevel=False)
        # elevation train on the outside: big spoked gear, pinion, hand wheel
        g = Vector((x + sx * 0.1, TURN_Y + 0.3, z0 + 0.62))
        _gear(k, root, g, 0.42, 28)
        _gear(k, root, g + Vector((0, 0.48, -0.25)), 0.17, 12)
        hw = g + Vector((sx * 0.12, 0.48, -0.25))
        k.torus("hand_wheel", 0.22, 0.02, hw, "iron_black", rot=(0, math.pi / 2, 0), parent=root, segs=24,
                tube_segs=6)
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            k.tube("hand_spoke", hw, hw + Vector((0, 0.21 * math.cos(a), 0.21 * math.sin(a))), 0.012,
                   "iron_black", parent=root, segs=6, bevel=False)
    # curved shield behind the breech, between the cheeks
    for i in range(20):
        a0 = math.radians(95 + i * 6)
        a1 = a0 + math.radians(6)
        r = 1.2
        p0 = Vector((0, piv.y + r * math.cos(a0), piv.z + r * math.sin(a0) * 0.9))
        p1 = Vector((0, piv.y + r * math.cos(a1), piv.z + r * math.sin(a1) * 0.9))
        c = (p0 + p1) / 2
        d = p1 - p0
        k.box("shield_seg", (1.18, d.length + 0.01, 0.05), c, "iron_forged",
              rot=(math.atan2(d.z, d.y), 0, 0), parent=root, bevel=False)
    # the barrel: fat, short, hooped, raised forward
    b = k.empty("barrel", piv, parent=root)
    b.rotation_euler = (ELEV, 0, 0)
    prof = [(-0.9, 0.0), (-0.9, 0.38), (-0.8, 0.48), (0.3, 0.5), (0.34, 0.56), (0.7, 0.56), (0.74, 0.5),
            (1.55, 0.48), (1.6, 0.53), (1.85, 0.53), (1.9, 0.47), (2.3, 0.46), (2.38, 0.55), (2.62, 0.56),
            (2.66, 0.44), (2.66, 0.0)]
    k.lathe("barrel_body", prof, "steel_worn", segs=40, parent=b)
    k.cylinder("bore", 0.36, 0.02, (0, 2.655, 0), "bore", segs=28, rot=(-math.pi / 2, 0, 0), parent=b, bevel=False)
    k.tube("barrel_band", (0, 1.0, 0), (0, 1.3, 0), 0.487, RED, parent=b, segs=40, bevel=False)
    k.box("barrel_stripe", (0.14, 0.75, 0.02), (0, -0.2, 0.5), RED, parent=b, bevel=False)
    for y in (0.0, 2.05):
        k.torus("barrel_hoop", 0.5 if y < 0.6 else 0.47, 0.03, (0, y, 0), "iron_black", rot=(math.pi / 2, 0, 0),
                parent=b, segs=40, tube_segs=6)
    k.cylinder("trunnion", 0.15, 1.3, (-0.65, 0, 0), "iron_forged", segs=20, rot=(0, math.pi / 2, 0), parent=b,
               bevel=0.01)
    for sx in (-1, 1):
        k.box("lifting_lug", (0.06, 0.18, 0.12), (sx * 0.2, -0.2, 0.47), "iron_black", parent=b, bevel=False)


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
    """Horizontal boiler at the rear (round door, ladder), vertical donkey boiler, stack,
    gauges, valves and pipes."""
    zc = 0.95
    k.tube("boiler", (0, -1.95, zc), (0, -3.15, zc), 0.64, G, parent=root, segs=40)
    for y in (-2.2, -2.65, -3.05):
        k.tube("boiler_band", (0, y, zc), (0, y - 0.06, zc), 0.635, WORN, parent=root, segs=40, bevel=False)
    k.cylinder("smokebox_door", 0.5, 0.06, (0, -3.15, zc), WORN, segs=36, rot=(math.pi / 2, 0, 0), parent=root,
               bevel=0.02)
    k.cylinder("door_dart", 0.06, 0.08, (0, -3.2, zc), "brass", segs=14, rot=(math.pi / 2, 0, 0), parent=root,
               bevel=False)
    for dz in (-0.25, 0.25):
        k.box("door_hinge", (0.5, 0.04, 0.06), (0.25, -3.22, zc + dz), "iron_black", parent=root, bevel=False)
    fx.rivets(k, root, (-0.55, -3.13, zc + 0.2), (0.55, -3.13, zc + 0.2), 2, (0, -1, 0), r=0.016)
    # ladder down the tail to the rails
    for sx in (-1, 1):
        k.tube("ladder_rail", (sx * 0.22, -3.62, 0.3), (sx * 0.22, -3.2, zc + 0.55), 0.022, "iron_black",
               parent=root, segs=6)
    for i in range(7):
        t = (i + 0.5) / 7
        y = -3.62 + t * 0.42
        z = 0.3 + t * (zc + 0.25)
        k.tube("ladder_rung", (-0.22, y, z), (0.22, y, z), 0.016, "iron_black", parent=root, segs=6, bevel=False)
    # vertical donkey boiler, stack beside it
    vb = Vector((0.8, -1.55, DECK_Z))
    k.tube("donkey_boiler", vb, vb + Vector((0, 0, 1.25)), 0.3, WORN, parent=root, segs=28)
    k.lathe("boiler_dome", [(0.0, 0.31), (0.08, 0.3), (0.2, 0.22), (0.28, 0.1), (0.3, 0.0)], "brass", segs=28,
            loc=vb + Vector((0, 0, 1.25)), rot=(-math.pi / 2, 0, 0) if False else (math.pi / 2, 0, 0), parent=root)
    for z in (0.25, 0.7):
        k.tube("boiler_hoop", vb + Vector((0, 0, z)), vb + Vector((0, 0, z + 0.05)), 0.31, "brass", parent=root,
               segs=28, bevel=False)
    k.tube("stack_pipe", (0.85, -2.2, zc + 0.5), (0.85, -2.2, DECK_Z + 1.0), 0.11, "steel_worn", parent=root, segs=14)
    fx.stack(k, root, (0.85, -2.2, DECK_Z + 1.0), 0.85, r=0.11)
    fx.gauge(k, root, (0.85, -1.29, DECK_Z + 0.85), (0, 1, 0.2), r=0.08)
    fx.gauge(k, root, (0.57, -1.45, DECK_Z + 0.6), (-1, 0.6, 0.2), r=0.065)
    for i, (x, y) in enumerate(((1.05, -1.25), (0.6, -1.85))):
        k.tube("valve_stem", (x, y, DECK_Z + 1.05), (x, y, DECK_Z + 1.3), 0.02, "brass", parent=root, segs=6)
        k.torus("valve_wheel", 0.07, 0.012, (x, y, DECK_Z + 1.3), RED, parent=root, segs=14, tube_segs=4)
    k.hose("steam_pipe", [(0.85, -1.3, DECK_Z + 0.45), (0.8, -0.9, DECK_Z + 0.35), (0.72, -0.6, DECK_Z + 0.5)],
           0.035, "brass", parent=root)
    k.hose("steam_pipe", [(0.6, -1.7, DECK_Z + 0.2), (0.3, -1.95, DECK_Z + 0.5), (0.1, -2.05, DECK_Z + 0.7)],
           0.035, "copper", parent=root)
    for x in (-0.7, -0.95):
        k.tube("feed_pipe", (x, -1.3, DECK_Z + 0.05), (x, -2.1, DECK_Z + 0.05), 0.04, "copper", parent=root, segs=10)
    fx.gauge(k, root, (-0.82, -1.4, DECK_Z + 0.45), (0, 1, 0.3), r=0.07)
    k.tube("gauge_post", (-0.82, -1.45, DECK_Z), (-0.82, -1.45, DECK_Z + 0.4), 0.02, "brass", parent=root, segs=6)
    fx.lamp(k, root, (1.2, -3.0, DECK_Z + 0.2), (0.3, -1, 0.1), r=0.09)
