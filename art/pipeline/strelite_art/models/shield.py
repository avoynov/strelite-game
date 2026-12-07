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

from mathutils import Vector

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
MOVE_FRAMES = 8
MOVE_KIND = "wheels"
MOVE_CYCLE_M = 2 * 2 * math.pi * R_WHEEL / 6   # two bolt periods: one stride of the crew
_MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)


def set_move_frame(f, scene=None):
    _MOTION.set(f)
    if _CREW:
        _pose_crew(f)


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
    _crew(k, root)
    _pose_crew(0)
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
                mat = fx.RED if i == 0 else (WORN if (i + j) % 3 == 0 else G)
                k.box("roof_plate", (h, pl + 0.03, 0.035), (x, y, z), mat,
                      rot=(0, sx * (th - 0.05), 0), parent=root, bevel=0.006)
            # rivet line along the plate's lower edge
            s0 = s - h / 2 + 0.05
            x0 = sx * (W_EAVE - s0 * math.cos(th) + (out + 0.02) * math.sin(th))
            z0 = Z_EAVE + s0 * math.sin(th) + (out + 0.02) * math.cos(th) * 0.4
            fx.rivets(k, root, (x0, -L2, z0), (x0, L2, z0), 16, (sx * math.sin(th), 0, math.cos(th)), r=0.018)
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
    outline = [(-1.45, 0.3), (1.45, 0.3), (1.45, 1.12), (0.0, Z_RIDGE - 0.05), (-1.45, 1.12)]
    k.prism("front_gable", outline, 0.05, G, y=y, parent=root)
    for sx in (-1, 1):
        k.box("vision_slit", (0.22, 0.03, 0.05), (sx * 0.35, y + 0.03, 1.95), "iron_black", parent=root,
              bevel=False)
        k.box("slit_rim", (0.28, 0.02, 0.1), (sx * 0.35, y + 0.025, 1.95), "brass", parent=root, bevel=False)
    k.box("gable_sill", (2.9, 0.08, 0.1), (0, y + 0.02, 1.52), "iron_black", parent=root, bevel=0.006)
    k.box("ram_port", (1.1, 0.03, 0.55), (0, y + 0.02, 0.95), "iron_black", parent=root, bevel=False)
    fx.rivets(k, root, (-1.4, y + 0.03, 0.38), (1.4, y + 0.03, 0.38), 14, (0, 1, 0), r=0.015)
    fx.emblem(k, root, (0, y + 0.035, 2.35), (0, 1, 0), r=0.22)


def _ram(k, root):
    """The ram as the reference draws it: a bronze ram housing on the ground in front of
    the gable, a jointed bronze pipe rising from it in a swan neck to a second, upper
    ram head, hung on chains; brass flanges and valves, a gauge."""
    y0 = L2 + 0.15
    z = 0.62
    yb = y0 + 0.55                     # where the neck rises
    k.tube("ram_housing", (0, y0, z), (0, y0 + 1.05, z), 0.24, "bronze_old", parent=root, segs=24)
    for y in (y0 + 0.1, y0 + 0.5, y0 + 0.95):
        k.cylinder("ram_flange", 0.29, 0.07, (0, y, z), "iron_black", segs=24, rot=(math.pi / 2, 0, 0),
                   parent=root, bevel=0.006)
    k.lathe("ram_head", [(0.0, 0.26), (0.12, 0.3), (0.22, 0.3), (0.3, 0.22), (0.34, 0.12), (0.35, 0.0)],
            "iron_worn", segs=24, loc=(0, y0 + 1.05, z), parent=root)
    k.cylinder("ram_bore", 0.1, 0.04, (0, y0 + 1.41, z), "iron_black", segs=16, rot=(math.pi / 2, 0, 0),
               parent=root, bevel=False)
    k.box("ram_cradle", (0.7, 1.1, 0.2), (0, y0 + 0.5, 0.25), "iron_black", parent=root, bevel=0.01)
    # swan neck: up, then over and forward
    zt = 3.45
    pts = [(0, yb, z + 0.2), (0, yb, 2.2), (0, yb + 0.02, 2.9), (0, yb + 0.22, zt - 0.08), (0, yb + 0.6, zt)]
    k.hose("ram_neck", pts, 0.16, "bronze_old", parent=root)
    for (x, y, zz) in ((0, yb, 1.2), (0, yb, 1.9), (0, yb, 2.55), (0, yb + 0.1, 3.15)):
        k.cylinder("neck_joint", 0.2, 0.1, (x, y, zz), "brass", segs=20, parent=root, bevel=0.008)
    k.tube("upper_head", (0, yb + 0.5, zt), (0, yb + 1.05, zt), 0.2, "iron_worn", parent=root, segs=20)
    k.cylinder("upper_flange", 0.24, 0.07, (0, yb + 0.55, zt), "brass", segs=20, rot=(math.pi / 2, 0, 0),
               parent=root, bevel=0.006)
    k.cylinder("upper_bore", 0.09, 0.04, (0, yb + 1.07, zt), "iron_black", segs=16, rot=(math.pi / 2, 0, 0),
               parent=root, bevel=False)
    for sx in (-1, 1):
        k.tube("neck_chain", (sx * 0.12, yb + 0.35, zt - 0.05), (sx * 0.22, y0 + 0.95, z + 0.24), 0.016,
               "steel_worn", parent=root, segs=6, bevel=False)
        k.tube("neck_stay", (sx * 0.15, yb, 2.4), (sx * 0.8, L2 + 0.13, 2.0), 0.03, "iron_black", parent=root,
               segs=8, bevel=False)
    k.cylinder("valve_wheel", 0.08, 0.02, (0.2, yb, 1.55), "brass", segs=12, rot=(0, math.pi / 2, 0), parent=root,
               bevel=False)
    k.hose("steam_line", [(0.15, yb, 1.4), (0.35, yb - 0.1, 1.0), (0.3, y0 + 0.2, z + 0.25)], 0.03, "copper",
           parent=root)
    fx.gauge(k, root, (-0.17, yb + 0.03, 2.05), (-1, 0.3, 0), r=0.07)


# ---------------------------------------------------------------------------
# crew: three men pushing on the crossbar inside the open rear
CREW = [  # x, height, phase, skin, shape
    (-0.75, 1.78, 0.0, "skin", dict(ancestry={"caucasian": 0.85, "asian": 0.15}, muscle=0.55)),
    (0.0, 1.82, 0.5, "skin_olive", dict(ancestry={"caucasian": 0.6, "african": 0.4}, muscle=0.58, weight=0.5)),
    (0.75, 1.75, 0.25, "skin_fair", dict(ancestry={"caucasian": 1.0}, muscle=0.5, weight=0.45)),
]
BAR_Y, BAR_Z = -L2 - 0.05, 1.22
CREW_Y = BAR_Y - 0.72
_CREW = []


def _crew(k, root):
    from .. import mhuman as mh
    from . import infantry as inf
    k.box("push_bar", (2.6, 0.09, 0.09), (0, BAR_Y, BAR_Z), "iron_black", parent=root, bevel=0.008)
    for sx in (-1, 1):
        k.box("bar_post", (0.09, 0.09, BAR_Z - 0.7), (sx * 1.3, BAR_Y, (BAR_Z + 0.7) / 2), "iron_black",
              parent=root, bevel=False)
    k.box("rear_dark", (2.9, 0.02, 1.7), (0, L2 - 0.2, 1.0), "iron_black", parent=root, bevel=False)
    _CREW.clear()
    for i, (x, h, ph, skin, shape) in enumerate(CREW):
        man = k.empty(f"pusher{i}", (x, CREW_Y, 0), parent=root)
        shape = dict(shape, height=0.5 + (h - 1.78) * 2.0)
        p = mh.Person(k, man, f"crewman{i}", h, shape, skin)
        mh.field_uniform(p)
        bvh = p.surface()
        tunic = p.surface(["tunic"])
        inf._helmet(k, p)
        inf._gear(k, p, "rifle", lambda a, b: p.hit(tunic, (a, 1.0, b), (0, -1, 0)),
                  lambda a, b: p.hit(tunic, (a, -1.0, b), (0, 1, 0)), bvh, pack=False)
        run = mh.Runner(p, cycle_m=MOVE_CYCLE_M, stance=0.62, kick=0.06, lean=0.42, bob=0.008, yaw=0.06)
        grips = {}
        for sd, hx in (("L", -0.2), ("R", 0.2)):
            pt = Vector((hx * p.s, BAR_Y - CREW_Y - 0.03, BAR_Z + 0.02))
            grips[sd] = (p.to_arm(pt), p.to_arm(Vector((0, 0.9, 0.45)).normalized()),
                         p.to_arm(Vector((1 if sd == "L" else -1, 0, 0))))
        _CREW.append((run, ph, grips, p))


def _pose_crew(f):
    import bpy
    from .. import mhuman as mh
    for run, ph, _, _ in _CREW:
        run.stage_body((f / MOVE_FRAMES + ph) % 1.0)
    bpy.context.view_layer.update()
    for run, _, g, p in _CREW:
        lift = Vector((0, 0, p.rig.location.z))
        mh.close_hands(p, {sd: (pt - lift, fy, fz) for sd, (pt, fy, fz) in g.items()})
    bpy.context.view_layer.update()
