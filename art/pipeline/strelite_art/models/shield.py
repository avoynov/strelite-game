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
LENGTH_M = 6.0
RADIUS_M = 3.2
G, WORN = "steel_sheet", "steel_sheet_worn"
# measured off the user's Gemini sheet (side and front views, 2026-12-07)
L2 = 2.8            # half length of the shed
W_EAVE, Z_EAVE, Z_RIDGE = 1.7, 1.43, 3.55
W_FOOT, Z_FOOT = 1.82, 0.1          # skirt foot: the skirts flare out a little
R_WHEEL = 0.42
WHEELS_Y = (1.9, 0.0, -1.9)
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
            _solid_wheel(k, root, (sx * 1.45, y, R_WHEEL), R_WHEEL, 0.2, sx)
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
    """Iron sill beams, axles, ridge beam, the end rafters and collar beams."""
    for sx in (-1, 1):
        k.box("sill", (0.18, 2 * L2, 0.22), (sx * 1.6, 0, 0.8), "iron_black", parent=root, bevel=0.01)
    for y in WHEELS_Y:
        k.tube("axle", (-1.55, y, R_WHEEL), (1.55, y, R_WHEEL), 0.05, "iron_black", parent=root, segs=10)
    k.box("ridge_beam", (0.16, 2 * L2 + 0.2, 0.2), (0, 0, Z_RIDGE - 0.14), "iron_black", parent=root, bevel=0.01)
    for y in (-L2 + 0.05,):
        for sx in (-1, 1):
            k.beam("rafter", (sx * W_EAVE, y, Z_EAVE), (0, y, Z_RIDGE - 0.05), (0.14, 0.16), "iron_black",
                   parent=root)
            k.beam("post", (sx * (W_FOOT - 0.1), y, Z_FOOT), (sx * W_EAVE, y, Z_EAVE), (0.14, 0.14), "iron_black",
                   parent=root)
        k.beam("collar_beam", (-1.15, y, 2.4), (1.15, y, 2.4), (0.12, 0.14), "iron_black", parent=root)
        for sx in (-1, 1):
            k.beam("inner_post", (sx * 0.55, y, Z_FOOT), (sx * 0.55, y, 2.4), (0.1, 0.1), "iron_black", parent=root)


def _slope(s, sx):
    """Point s metres up the roof slope from the eave on side sx (x, z), and the slope
    angle."""
    dz, dx = Z_RIDGE - Z_EAVE, W_EAVE
    th = math.atan2(dz, dx)
    return sx * (W_EAVE - s * math.cos(th)), Z_EAVE + s * math.sin(th), th


def _roof(k, root):
    """Two slopes of overlapping riveted steel shingles, nine rows; the lowest row is a
    broad red band; brass ridge cap, pennant at the front of the ridge."""
    dz, dx = Z_RIDGE - Z_EAVE, W_EAVE
    th = math.atan2(dz, dx)
    slope = math.hypot(dz, dx)
    band = 0.36
    rows = 9
    rh = (slope - band) / rows
    import random
    rnd = random.Random(3)
    for sx in (-1, 1):
        nx, nz = sx * math.sin(th), math.cos(th)           # outward normal of this slope
        # red band: the lowest course, proud of the shingles above it
        x, z, _ = _slope(band / 2 - 0.04, sx)
        k.box("roof_band", (band + 0.06, 2 * L2 + 0.3, 0.04), (x + nx * 0.05, 0, z + nz * 0.05), fx.RED,
              rot=(0, sx * th, 0), parent=root, bevel=0.006)
        for i in range(rows):
            s = band + (i + 0.5) * rh
            out = 0.012 * (rows - i)
            x, z, _ = _slope(s, sx)
            n = 11 if i % 2 else 10
            pl = (2 * L2 + 0.3) / n
            for j in range(n):
                y = -L2 - 0.15 + (j + 0.5) * pl
                mat = WORN if rnd.random() < 0.3 else G
                k.box("shingle", (rh + 0.05, pl - 0.012, 0.025), (x + nx * out, y, z + nz * out), mat,
                      rot=(0, sx * (th - 0.03), 0), parent=root, bevel=0.004)
            s0 = s - rh / 2 + 0.04
            x0, z0, _ = _slope(s0, sx)
            fx.rivets(k, root, (x0 + nx * (out + 0.016), -L2, z0 + nz * (out + 0.016)),
                      (x0 + nx * (out + 0.016), L2, z0 + nz * (out + 0.016)), 22, (nx, 0, nz), r=0.011)
    k.box("ridge_cap", (0.22, 2 * L2 + 0.32, 0.07), (0, 0, Z_RIDGE + 0.06), "brass", parent=root, bevel=0.012)
    fx.pennant(k, root, (0, 0.6, Z_RIDGE + 0.08), h=1.2, w=0.6)


def _skirts(k, root):
    """Skirt walls from the eave down to just above the ground, flaring out a little:
    three riveted panels a side, a horizontal seam, the emblem low in the middle."""
    th = math.atan2(W_FOOT - W_EAVE, Z_EAVE - Z_FOOT)
    h = math.hypot(W_FOOT - W_EAVE, Z_EAVE - Z_FOOT)
    for sx in (-1, 1):
        xm = sx * (W_EAVE + W_FOOT) / 2
        zm = (Z_EAVE + Z_FOOT) / 2
        for j in range(3):
            y = -L2 + (j + 0.5) * (2 * L2) / 3
            k.box("skirt_panel", (0.035, (2 * L2) / 3 - 0.015, h), (xm, y, zm), G if j != 1 else WORN,
                  rot=(0, -sx * th, 0), parent=root, bevel=0.006)
            for yy in (y - L2 / 3 + 0.04, y + L2 / 3 - 0.04):
                fx.rivets(k, root, (sx * (W_FOOT + 0.012), yy, Z_FOOT + 0.06), (sx * (W_EAVE + 0.02), yy, Z_EAVE - 0.06),
                          8, (sx, 0, 0.08), r=0.012)
        for z in (Z_FOOT + 0.06, 0.78, Z_EAVE - 0.05):
            x = sx * (W_FOOT - (W_FOOT - W_EAVE) * (z - Z_FOOT) / (Z_EAVE - Z_FOOT) + 0.02)
            fx.rivets(k, root, (x, -L2 + 0.05, z), (x, L2 - 0.05, z), 30, (sx, 0, 0.08), r=0.012)
        k.box("skirt_seam", (0.01, 2 * L2, 0.025), (sx * (W_FOOT - (W_FOOT - W_EAVE) * 0.5 + 0.02), 0, 0.78),
              WORN, rot=(0, -sx * th, 0), parent=root, bevel=False)
        fx.emblem(k, root, (sx * (W_FOOT - 0.04), 0.0, 0.55), (sx, 0, 0.08), r=0.28)


def _gable(k, root):
    """Front wall: full gable down to the skirts, steel sheet with seams, a dark opening
    low in the middle where the ram's chains run, two vision slits."""
    y = L2 + 0.1
    outline = [(-W_FOOT, Z_FOOT), (W_FOOT, Z_FOOT), (W_EAVE, Z_EAVE), (0.0, Z_RIDGE - 0.02), (-W_EAVE, Z_EAVE)]
    k.prism("front_gable", outline, 0.05, G, y=y, parent=root)
    k.box("ram_opening", (1.3, 0.03, 0.75), (0, y + 0.02, 0.85), "iron_black", parent=root, bevel=False)
    k.box("opening_frame", (1.4, 0.04, 0.06), (0, y + 0.03, 1.25), WORN, parent=root, bevel=0.004)
    for x in (-0.68, 0.68):
        k.box("opening_frame", (0.06, 0.04, 0.8), (x, y + 0.03, 0.86), WORN, parent=root, bevel=0.004)
    for x in (-1.2, -0.7, 0.7, 1.2):
        k.box("gable_seam", (0.02, 0.03, 1.2), (x, y + 0.03, Z_FOOT + 0.65), WORN, parent=root, bevel=False)
    k.box("gable_seam", (3.3, 0.03, 0.025), (0, y + 0.03, Z_EAVE + 0.02), WORN, parent=root, bevel=False)
    fx.rivets(k, root, (-1.6, y + 0.03, Z_FOOT + 0.08), (1.6, y + 0.03, Z_FOOT + 0.08), 18, (0, 1, 0), r=0.012)
    fx.rivets(k, root, (-1.55, y + 0.03, Z_EAVE + 0.1), (1.55, y + 0.03, Z_EAVE + 0.1), 18, (0, 1, 0), r=0.012)
    for sx in (-1, 1):
        k.box("vision_slit", (0.3, 0.03, 0.05), (sx * 0.45, y + 0.03, 2.05), "iron_black", parent=root,
              bevel=False)
        k.box("slit_rim", (0.36, 0.02, 0.1), (sx * 0.45, y + 0.025, 2.05), "brass", parent=root, bevel=False)


def _ram(k, root):
    """The ram as the reference draws it: a dark bronze ram cylinder low in front of the
    gable, a jointed bronze pipe rising from it in a swan neck well over the ridge to an
    upper ram head that points forward; brass joint collars, valves, chains from the
    upper head down to the lower one, a gauge."""
    y0 = L2 + 0.15
    z = 0.82
    yb = y0 + 0.5                      # where the neck rises
    B = "bronze_dark"
    k.box("ram_cradle", (0.8, 1.0, 0.14), (0, y0 + 0.45, 0.35), "iron_black", parent=root, bevel=0.01)
    for sx in (-1, 1):
        k.beam("cradle_leg", (sx * 0.3, y0 + 0.45, 0.35), (sx * 0.22, y0 + 0.45, z - 0.15), (0.08, 0.08),
               "iron_black", parent=root)
    k.tube("ram_housing", (0, y0, z), (0, y0 + 1.0, z), 0.27, B, parent=root, segs=28)
    for yy in (y0 + 0.05, y0 + 0.45, y0 + 0.9):
        k.cylinder("ram_flange", 0.32, 0.08, (0, yy + 0.04, z), "brass", segs=28, rot=(math.pi / 2, 0, 0),
                   parent=root, bevel=0.006)
    # muzzle of the lower ram: a flared steel mouth round a dark bore, as in the reference
    k.lathe("ram_head", [(0.0, 0.27), (0.12, 0.3), (0.2, 0.34), (0.26, 0.34), (0.26, 0.2), (0.2, 0.15)],
            "steel_worn", segs=32, loc=(0, y0 + 1.0, z), parent=root)
    k.cylinder("ram_bore", 0.15, 0.2, (0, y0 + 1.06, z), "iron_black", segs=24, rot=(-math.pi / 2, 0, 0),
               parent=root, bevel=False)
    k.tube("ram_tail", (0, y0 - 0.25, z), (0, y0, z), 0.2, "bronze_dark", parent=root, segs=24)
    # swan neck: up from the housing to well over the ridge, then over and forward
    # S-shaped neck (side view of the reference): up from the housing, bulging back toward
    # the gable at mid height, then up and over forward to the upper head
    zt = 3.95
    pts = [Vector((0, yb, z + 0.2)), Vector((0, yb - 0.05, 1.6)), Vector((0, yb - 0.25, 2.3)),
           Vector((0, yb - 0.2, 2.9)), Vector((0, yb - 0.02, 3.5)), Vector((0, yb + 0.25, zt - 0.05)),
           Vector((0, yb + 0.6, zt))]
    k.hose("ram_neck", pts, 0.17, B, parent=root)
    for (q0, q1, t) in ((1, 2, 0.1), (1, 2, 0.75), (2, 3, 0.5), (3, 4, 0.3), (3, 4, 0.9), (4, 5, 0.55)):
        c = pts[q0].lerp(pts[q1], t)
        d = (pts[q1] - pts[q0]).normalized()
        k.tube("neck_joint", c - d * 0.06, c + d * 0.06, 0.215, "brass", parent=root, segs=24, bevel=False)
        e = d.orthogonal().normalized()
        f = d.cross(e)
        for i in range(8):
            a = 2 * math.pi * i / 8
            k.cylinder("joint_bolt", 0.014, 0.02, c + (e * math.cos(a) + f * math.sin(a)) * 0.215, "iron_black",
                       segs=6, parent=root, bevel=False)
    # a thin service pipe running up beside the neck
    k.hose("service_pipe", [p + Vector((0.2, 0.05, 0)) for p in pts[:5]], 0.035, "copper", parent=root)
    k.tube("upper_head", (0, yb + 0.5, zt), (0, yb + 1.55, zt), 0.21, B, parent=root, segs=24)
    for yy in (yb + 0.55, yb + 0.95, yb + 1.45):
        k.cylinder("upper_flange", 0.25, 0.07, (0, yy + 0.035, zt), "brass", segs=24, rot=(math.pi / 2, 0, 0),
                   parent=root, bevel=0.006)
    k.lathe("upper_muzzle", [(0.0, 0.2), (0.1, 0.22), (0.2, 0.16), (0.22, 0.0)], "iron_worn", segs=24,
            loc=(0, yb + 1.55, zt), parent=root)
    k.cylinder("upper_bore", 0.09, 0.03, (0, yb + 1.78, zt), "iron_black", segs=16, rot=(-math.pi / 2, 0, 0),
               parent=root, bevel=False)
    for sx in (-1, 1):
        # chains from the upper head down to the lower housing, stays back to the gable
        k.tube("neck_chain", (sx * 0.14, yb + 1.1, zt - 0.15), (sx * 0.2, y0 + 0.85, z + 0.27), 0.018,
               "steel_worn", parent=root, segs=6, bevel=False)
        for t in range(9):
            q = t / 8
            c = ((sx * 0.14) * (1 - q) + sx * 0.2 * q, (yb + 1.1) * (1 - q) + (y0 + 0.85) * q,
                 (zt - 0.15) * (1 - q) + (z + 0.27) * q)
            k.torus("chain_link", 0.035, 0.008, c, "steel_worn", rot=(0, 0, t * math.pi / 2), parent=root, segs=10,
                    tube_segs=4)
        k.tube("neck_stay", (sx * 0.15, yb - 0.2, 2.9), (sx * 0.9, L2 + 0.13, 2.4), 0.03, "iron_black", parent=root,
               segs=8, bevel=False)
    k.cylinder("valve_wheel", 0.09, 0.02, (0.2, yb, 1.62), "brass", segs=14, rot=(0, math.pi / 2, 0), parent=root,
               bevel=False)
    k.cylinder("valve_wheel", 0.07, 0.02, (-0.2, yb + 0.05, 3.55), "brass", segs=14, rot=(0, -math.pi / 2, 0),
               parent=root, bevel=False)
    k.hose("steam_line", [(0.16, yb, 1.5), (0.38, yb - 0.1, 1.1), (0.3, y0 + 0.2, z + 0.28)], 0.035, "copper",
           parent=root)
    fx.gauge(k, root, (-0.18, yb - 0.25, 2.3), (-1, 0.3, 0), r=0.08)


# ---------------------------------------------------------------------------
# crew: three men pushing on the crossbar inside the open rear
CREW = [  # x, height, phase, skin, shape
    (-0.75, 1.78, 0.0, "skin", dict(ancestry={"caucasian": 0.85, "asian": 0.15}, muscle=0.55)),
    (0.0, 1.82, 0.5, "skin_olive", dict(ancestry={"caucasian": 0.6, "african": 0.4}, muscle=0.58, weight=0.5)),
    (0.75, 1.75, 0.25, "skin_fair", dict(ancestry={"caucasian": 1.0}, muscle=0.5, weight=0.45)),
]
BAR_Y, BAR_Z = -L2 + 0.25, 1.72
CREW_Y = BAR_Y - 0.42
_CREW = []


def _crew(k, root):
    from .. import mhuman as mh
    from . import infantry as inf
    k.box("push_bar", (2.9, 0.1, 0.1), (0, BAR_Y, BAR_Z), "timber_oak", parent=root, bevel=0.01)
    for sx in (-1, 1):
        k.box("bar_post", (0.1, 0.1, BAR_Z), (sx * 1.45, BAR_Y, BAR_Z / 2), "iron_black", parent=root, bevel=False)
    k.box("rear_dark", (3.3, 0.02, 2.4), (0, L2 - 0.1, 1.25), "iron_black", parent=root, bevel=False)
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
        run = mh.Runner(p, cycle_m=MOVE_CYCLE_M, stance=0.62, kick=0.06, lean=0.12, bob=0.008, yaw=0.06)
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
