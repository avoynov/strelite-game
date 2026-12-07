"""Steel siege tortoise of the Iron Concord (bg: „Костенурка“, game id `shield`): the
true form of the medieval ram tortoise (testudo arietaria), only built of steel. Real
size 6.4 x 3.2 m, 3.0 m to the ridge.

Form kept from the middle ages (user, 2026-12-07): a long shed with a steep gabled roof
that comes down almost to the ground, low skirt walls between the eaves and the ground,
solid wheels hidden under the skirts, a boarded front gable, an open rear where the
crew push, and a heavy ram slung inside on chains, its head poking out under the front
gable. Changes, only where steel needs them: the roof is overlapping riveted steel
plates (shingles) instead of wet hides, the frame is iron beams, the ram head is cast
iron with a brass collar, and two vision slits are cut in the front gable.

Concord touches: slate paint, oxblood band along both eaves, brass ridge cap and
rivets, the emblem on both skirts and the front gable, a pennant on the ridge.

What makes it unmistakable at game zoom: a long steep roof like a house with no walls,
sitting on the ground, a ram sticking out in front. Nothing else in the game is a roof.

Movement: the solid wheels roll under the skirts (4 frames, 6 bolts: 2*pi*r/6).
"""
import math

from .. import materials_photoreal as mp
from ..geo import Kit
from . import faction as fx
from . import vehicle

SPRITE_FRAME_M = 13.0
LENGTH_M = 6.4
RADIUS_M = 3.2
G, WORN = "paint_enemy", "paint_enemy_worn"
L2 = 3.1            # half length of the shed
W_EAVE, Z_EAVE, Z_RIDGE = 1.6, 1.0, 3.0
R_WHEEL = 0.42
WHEELS_Y = (2.1, 0.0, -2.1)
MOVE_FRAMES = 4
MOVE_KIND = "wheels"
MOVE_CYCLE_M = 2 * math.pi * R_WHEEL / 6
_MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)


def set_move_frame(f, scene=None):
    _MOTION.set(f)


def build(style, level=1):
    global _MOTION
    _MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)
    k = Kit(style)
    root = k.empty("shield")
    mp.set_reference(root)
    for sx in (-1, 1):
        for y in WHEELS_Y:
            _solid_wheel(k, root, (sx * 1.25, y, R_WHEEL), R_WHEEL, 0.2, sx)
    _frame(k, root)
    _roof(k, root)
    _skirts(k, root)
    _gable(k, root)
    _ram(k, root)
    return root, root


def _solid_wheel(k, parent, loc, r, width, sx):
    w = k.empty("wheel", loc, parent=parent)
    k.cylinder("disc", r, width, (0, 0, 0), "iron_worn", segs=36, rot=(0, math.pi / 2, 0), parent=w, bevel=0.02)
    k.cylinder("hub", r * 0.25, width + 0.08, (0, 0, 0), "iron_black", segs=16, rot=(0, math.pi / 2, 0), parent=w,
               bevel=0.01)
    for i in range(6):
        a = 2 * math.pi * i / 6
        k.cylinder("bolt", 0.03, 0.03, (sx * (width / 2 + 0.01), r * 0.62 * math.cos(a), r * 0.62 * math.sin(a)),
                   "brass", segs=8, rot=(0, math.pi / 2, 0), parent=w, bevel=False)
    _MOTION.wheel(w, r)


def _frame(k, root):
    """Iron sill beams, axles, rafters at the ends, ridge beam."""
    for sx in (-1, 1):
        k.box("sill", (0.18, 2 * L2, 0.22), (sx * 1.45, 0, 0.75), "iron_black", parent=root, bevel=0.01)
    for y in WHEELS_Y:
        k.tube("axle", (-1.35, y, R_WHEEL), (1.35, y, R_WHEEL), 0.05, "iron_black", parent=root, segs=10)
    k.box("ridge_beam", (0.16, 2 * L2 + 0.3, 0.2), (0, 0, Z_RIDGE - 0.12), "iron_black", parent=root, bevel=0.01)
    for y in (L2 + 0.05, -L2 - 0.05):
        for sx in (-1, 1):
            k.beam("rafter", (sx * (W_EAVE + 0.05), y, Z_EAVE - 0.05), (0, y, Z_RIDGE), (0.14, 0.16), "iron_black",
                   parent=root)
        k.beam("collar_beam", (-0.95, y, 2.15), (0.95, y, 2.15), (0.12, 0.14), "iron_black", parent=root)


def _roof(k, root):
    """Two steep slopes of overlapping riveted steel plates, brass ridge cap."""
    dz, dx = Z_RIDGE - Z_EAVE, W_EAVE
    th = math.atan2(dz, dx)
    slope = math.hypot(dz, dx)
    rows = 6
    h = slope / rows + 0.12
    for sx in (-1, 1):
        for i in range(rows):
            s = (i + 0.5) * slope / rows        # distance up the slope from the eave
            # each row sits a little proud of the one above it, so the lower edges step
            out = 0.045 * (rows - i)
            x = sx * (W_EAVE - s * math.cos(th) + out * math.sin(th))
            z = Z_EAVE + s * math.sin(th) + out * math.cos(th) * 0.4
            n = 5 if i % 2 else 4        # plates along the length, joints staggered row to row
            for j in range(n):
                pl = (2 * L2 + 0.2) / n
                y = -L2 - 0.1 + (j + 0.5) * pl
                mat = WORN if (i + j) % 3 == 0 else G
                k.box("roof_plate", (h, pl + 0.03, 0.035), (x, y, z), mat,
                      rot=(0, sx * (th - 0.05), 0), parent=root, bevel=0.006)
            # rivet line along the plate's lower edge
            s0 = s - h / 2 + 0.05
            x0 = sx * (W_EAVE - s0 * math.cos(th) + (out + 0.02) * math.sin(th))
            z0 = Z_EAVE + s0 * math.sin(th) + (out + 0.02) * math.cos(th) * 0.4
            fx.rivets(k, root, (x0, -L2, z0), (x0, L2, z0), 16, (sx * math.sin(th), 0, math.cos(th)), r=0.018)
        # oxblood band along the eave
        s = 0.12
        k.box("faction_band", (0.2, 2 * L2 + 0.22, 0.012),
              (sx * (W_EAVE - s * math.cos(th) + 0.32 * math.sin(th)), 0, Z_EAVE + s * math.sin(th) + 0.12),
              fx.RED, rot=(0, sx * (th - 0.05), 0), parent=root, bevel=False)
    k.box("ridge_cap", (0.3, 2 * L2 + 0.3, 0.06), (0, 0, Z_RIDGE + 0.02), "brass", parent=root, bevel=0.01)
    for y in (-L2, L2):
        k.cylinder("ridge_finial", 0.07, 0.25, (0, y, Z_RIDGE + 0.15), "brass", segs=12, parent=root,
                   radius_top=0.03)
    fx.pennant(k, root, (0, -L2 + 0.3, Z_RIDGE + 0.05), h=1.0, w=0.45)


def _skirts(k, root):
    """Low steel skirt walls between the eaves and the ground; a lifting ring per panel."""
    for sx in (-1, 1):
        for j in range(4):
            y = -L2 + (j + 0.5) * (2 * L2) / 4
            k.box("skirt_plate", (0.04, (2 * L2) / 4 - 0.02, 0.85), (sx * 1.56, y, 0.6), G if j % 2 else WORN,
                  rot=(0, sx * 0.08, 0), parent=root, bevel=0.006)
            k.torus("lift_ring", 0.05, 0.01, (sx * 1.6, y, 0.85), "iron_black", rot=(0, math.pi / 2, 0),
                    parent=root, segs=12, tube_segs=4)
        fx.rivets(k, root, (sx * 1.585, -L2 + 0.1, 0.25), (sx * 1.585, L2 - 0.1, 0.25), 18, (sx, 0, 0), r=0.015)
        fx.emblem(k, root, (sx * 1.6, 0.8, 0.55), (sx, 0, 0.1), r=0.24)


def _gable(k, root):
    """Front gable boarded with steel above the ram, two vision slits; rear left open."""
    y = L2 + 0.12
    outline = [(-1.3, 1.55), (1.3, 1.55), (0.0, Z_RIDGE - 0.05)]
    k.prism("front_gable", outline, 0.05, G, y=y, parent=root)
    for sx in (-1, 1):
        k.box("vision_slit", (0.22, 0.03, 0.05), (sx * 0.35, y + 0.03, 1.95), "iron_black", parent=root,
              bevel=False)
        k.box("slit_rim", (0.28, 0.02, 0.1), (sx * 0.35, y + 0.025, 1.95), "brass", parent=root, bevel=False)
    k.box("gable_sill", (2.7, 0.08, 0.1), (0, y + 0.02, 1.52), "iron_black", parent=root, bevel=0.006)
    fx.emblem(k, root, (0, y + 0.035, 2.35), (0, 1, 0), r=0.22)


def _ram(k, root):
    """The ram, slung on chains from the collar beams, its cast-iron head out in front."""
    z = 1.15
    k.tube("ram_beam", (0, -2.6, z), (0, L2 + 0.7, z), 0.2, "iron_worn", parent=root, segs=20)
    for y in (-1.8, 0.0, 1.8):
        k.torus("ram_hoop", 0.205, 0.02, (0, y, z), "iron_black", rot=(math.pi / 2, 0, 0), parent=root, segs=24,
                tube_segs=4)
    k.cylinder("ram_collar", 0.27, 0.16, (0, L2 + 0.62, z), "brass", segs=24, rot=(math.pi / 2, 0, 0), parent=root,
               bevel=0.01)
    k.lathe("ram_head", [(0.0, 0.3), (0.25, 0.32), (0.55, 0.24), (0.75, 0.1), (0.8, 0.0)], "iron_black", segs=24,
            loc=(0, L2 + 0.7, z), parent=root)
    for y in (L2 - 0.1, -L2 + 0.4):
        for sx in (-1, 1):
            k.tube("ram_chain", (sx * 0.15, y, z + 0.18), (sx * 0.5, y, 2.1), 0.015, "steel_worn", parent=root,
                   segs=6, bevel=False)
