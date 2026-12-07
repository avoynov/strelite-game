"""Sappers of the Iron Concord (bg: „Сапьори“, game id `sapper`): three combat engineers
who disarm traps and blow up fences, at a combat jog, about 1.8 m across.

The same men, uniform, helmet and running cycle as the infantry (SOP "Human figures":
MakeHuman body on the Rigify meta-rig, uniform grown from the body, IK feet and hands),
with the engineer's kit instead of the rifleman's pack:
- a steel breastplate (cuirass) with a brass rim over the tunic,
- a demolition pack: a riveted steel box with a bundle of charges in oxblood paper bands
  strapped on top and a coil of fuse cord on the side,
- long-handled wire cutters strapped upright beside the pack (their red grips stand over
  the shoulder), a brass detonator box on the hip.

What makes them unmistakable at game zoom: three men, not five; a square box and two red
handles over each man's back where the riflemen have a pack with a blanket roll; the
breastplate catches the light.

Movement: the infantry's 12-frame running cycle, distance driven.
"""
import math

from mathutils import Vector

from .. import materials_photoreal as mp
from .. import mhuman as mh
from ..geo import Kit
from . import faction
from . import infantry as inf

SPRITE_FRAME_M = 5.0
LENGTH_M = 1.8
RADIUS_M = 1.2
MOVE_FRAMES = inf.MOVE_FRAMES
MOVE_KIND = inf.MOVE_KIND
MOVE_CYCLE_M = inf.MOVE_CYCLE_M

TEAM = [  # x, y, yaw deg, height m, phase, skin, body shape
    (0.0, 0.6, 0, 1.79, 0.10, "skin", dict(ancestry={"caucasian": 0.8, "asian": 0.2}, muscle=0.55)),
    (-0.75, -0.35, 5, 1.75, 0.62, "skin_olive",
     dict(ancestry={"caucasian": 0.6, "african": 0.4}, muscle=0.52, weight=0.48)),
    (0.7, -0.45, -6, 1.82, 0.35, "skin_fair", dict(ancestry={"caucasian": 1.0}, muscle=0.5, weight=0.44)),
]
_MEN = []


def build(style, level=1):
    k = Kit(style)
    root = k.empty("sapper")
    mp.set_reference(root)
    _MEN.clear()
    saved = inf._pack
    inf._pack = _demolition_pack          # the engineer's kit replaces the rifleman's pack
    saved_uniform = mh.field_uniform
    mh.field_uniform = lambda p, **kw: saved_uniform(p, **dict(dict(cloth="tunic_red", hem=0.3), **kw))
    try:
        for i, (x, y, yaw, h, ph, skin, shape) in enumerate(TEAM):
            man = k.empty(f"sapper{i}", (x, y, 0), parent=root)
            man.rotation_euler = (0, 0, math.radians(yaw))
            shape = dict(shape, height=0.5 + (h - 1.78) * 2.0)
            p, grips = inf.soldier(k, man, i, h, skin, shape, "rifle")
            _cuirass(k, p)
            _MEN.append((mh.Runner(p, cycle_m=MOVE_CYCLE_M), ph, grips))
    finally:
        inf._pack = saved
        mh.field_uniform = saved_uniform
    steel = k.material("steel_worn")
    for o in root.children_recursive:
        if o.name.startswith(("helmet_bowl", "helmet_brim")) and o.type == "MESH":
            o.data.materials.clear()
            o.data.materials.append(steel)
    set_move_frame(0)
    return root, root


def set_move_frame(f, scene=None):
    mh.pose_group([r for r, _, _ in _MEN], [(f / MOVE_FRAMES + ph) % 1.0 for _, ph, _ in _MEN],
                  [g for _, _, g in _MEN])


def _demolition_pack(k, p, role, back, zc, s):
    """The engineer's kit as the user's Gemini reference draws it: a tall riveted iron box
    on the back, a bundle of red dynamite strapped across its top, two spades and a pick
    on its back face, a big rope coil on the left, long bolt cutters with red handles on
    the right standing above the helmet, a brass detonator box on the left hip."""
    hb, _ = back(0.0, zc - 0.25 * s)
    W, D, H = 0.36 * s, 0.2, 0.46 * s
    pk = k.empty("demo_pack", (0, hb.y - D / 2 - 0.01, zc - 0.22 * s), parent=p.g)
    k.box("demo_box", (W, D, H), (0, 0, 0), "iron_worn", parent=pk, bevel=0.012)
    for z in (-H / 2 + 0.03, H / 2 - 0.03):
        faction.rivets(k, pk, (-W / 2 + 0.03, -D / 2 - 0.002, z), (W / 2 - 0.03, -D / 2 - 0.002, z), 7, (0, -1, 0),
                       r=0.006)
    for x in (-W / 2 + 0.02, W / 2 - 0.02):
        faction.rivets(k, pk, (x, -D / 2 - 0.002, -H / 2 + 0.06), (x, -D / 2 - 0.002, H / 2 - 0.06), 6, (0, -1, 0),
                       r=0.006)
    k.box("box_lid", (W + 0.01, D + 0.01, 0.025), (0, 0, H / 2), "iron_black", parent=pk, bevel=0.004)
    # red dynamite across the top: 4 + 3 sticks, two leather straps, fuse tails
    zt = H / 2 + 0.012
    for row, n in enumerate((4, 3)):
        for j in range(n):
            y = -0.075 + j * 0.05 + (0.025 if row else 0.0)
            k.cylinder("charge", 0.025 * s, 0.32 * s, (-0.16 * s, y, zt + 0.025 * s + row * 0.042 * s), "paper_red",
                       segs=14, rot=(0, math.pi / 2, 0), parent=pk, bevel=0.004)
    for x in (-0.09 * s, 0.09 * s):
        k.box("charge_strap", (0.035 * s, 0.215, 0.11 * s), (x, 0.0, zt + 0.05 * s), "leather", parent=pk,
              bevel=0.006)
    k.hose("fuse_tail", [(0.16 * s, 0.0, zt + 0.07 * s), (0.2 * s, -0.03, zt + 0.1 * s), (0.17 * s, -0.08,
                                                                                         zt + 0.02 * s)],
           0.004, "hemp", parent=pk)
    # back face: two spades (blades up) and a pick
    yb = -D / 2 - 0.02
    for x in (-0.09 * s, 0.07 * s):
        k.tube("spade_haft", (x, yb, -0.3 * s), (x, yb, 0.04 * s), 0.013, "timber_oak", parent=pk, segs=8, bevel=False)
        k.box("spade_grip", (0.09 * s, 0.025, 0.025), (x, yb, -0.31 * s), "timber_oak", parent=pk, bevel=0.004)
        k.prism("spade_blade", [(x - 0.09 * s, 0.0), (x + 0.09 * s, 0.0), (x + 0.09 * s, 0.18 * s),
                                (x, 0.27 * s), (x - 0.09 * s, 0.18 * s)], 0.008, "steel_worn", y=yb - 0.005,
                parent=pk, bevel=False)
    k.tube("pick_haft", (0.0, yb - 0.03, -0.18 * s), (0.0, yb - 0.03, 0.2 * s), 0.014, "timber_oak", parent=pk, segs=8,
           bevel=False)
    k.hose("pick_head", [(-0.17 * s, yb - 0.03, 0.17 * s), (0.0, yb - 0.03, 0.22 * s), (0.17 * s, yb - 0.03,
                                                                                      0.17 * s)],
           0.014, "iron_black", parent=pk)
    for z in (-0.12 * s, 0.1 * s):
        k.box("tool_strap", (W + 0.02, 0.03, 0.03 * s), (0, yb + 0.005, z), "leather", parent=pk, bevel=False)
    # left side: big rope coil
    for i in range(4):
        k.torus("rope_coil", (0.1 - 0.008 * i) * s, 0.011, (-W / 2 - 0.02 - 0.01 * i, 0.0, -0.04 * s), "hemp",
                rot=(0, math.pi / 2, 0), parent=pk, segs=24, tube_segs=6)
    # right side: bolt cutters, red handles from the hip up past the helmet, jaws on top
    cx = W / 2 + 0.03
    for dx in (-0.014, 0.014):
        k.tube("cutter_grip", (cx + dx * 1.6, 0.0, -0.36 * s), (cx + dx, 0.0, 0.42 * s), 0.016, "paint_red",
               parent=pk, segs=10, bevel=False)
        k.tube("cutter_arm", (cx + dx, 0.0, 0.42 * s), (cx + dx * 0.6, 0.0, 0.56 * s), 0.012, "steel_worn",
               parent=pk, segs=8, bevel=False)
    k.box("cutter_pivot", (0.05, 0.035, 0.05), (cx, 0.0, 0.57 * s), "iron_black", parent=pk, bevel=0.006)
    for dx in (-0.012, 0.012):
        k.prism("cutter_jaw", [(cx + dx - 0.012, 0.58 * s), (cx + dx + 0.012, 0.58 * s), (cx + dx * 0.2, 0.7 * s)],
                0.03, "steel_worn", y=0.0, parent=pk, bevel=False)
    k.box("cutter_strap", (0.05, D + 0.02, 0.025), (cx - 0.01, 0.0, 0.05 * s), "leather", parent=pk, bevel=False)
    p.attach(pk, "DEF-spine.003")
    # brass detonator box on the left hip, plunger on top
    J = p.J
    waist = J("spine-3").z
    bvh = p.surface()
    hd, nd = p.hit(bvh, (-1.0, 0.04, waist - 0.12 * s), (1, 0, 0))
    c = hd + Vector((-0.06, 0.03, 0))
    db = k.box("detonator", (0.11 * s, 0.13 * s, 0.11 * s), c, "brass", parent=p.g, bevel=0.008)
    k.box("detonator_band", (0.112 * s, 0.132 * s, 0.015 * s), c + Vector((0, 0, 0.03 * s)), "iron_black",
          parent=p.g, bevel=False)
    k.cylinder("plunger", 0.008, 0.07 * s, c + Vector((0, 0, 0.055 * s)), "steel_worn", segs=8, parent=p.g,
               bevel=False)
    k.box("plunger_t", (0.08 * s, 0.015, 0.015), c + Vector((0, 0, 0.125 * s)), "wood", parent=p.g, bevel=False)
    for o in list(p.g.children):
        if o.name.startswith(("detonator", "plunger")):
            p.attach(o, "DEF-spine")


def _cuirass(k, p):
    """Steel breastplate with a brass rim over the tunic front, strapped at the sides."""
    s = p.s
    J = p.J
    tunic = p.surface(["tunic"])
    zc = J("neck").z
    waist = J("spine-3").z
    pts = []
    # full front plate as the reference draws it: from just below the belt to the collar
    # bone, the whole width of the chest, narrowing to the neck
    z0, z1 = waist - 0.03 * s, zc - 0.07 * s
    for i in range(10):
        t = i / 9
        z = z0 + (z1 - z0) * t
        half = 0.165 - 0.05 * t ** 2
        row = []
        for j in range(9):
            x = -half + 2 * half * j / 8
            h, n = p.hit(tunic, (x * s, 1.0, z), (0, -1, 0))
            row.append(h + n * 0.016 + Vector((0, 0.01 * math.cos(math.pi * (j / 8 - 0.5)), 0)))
        pts.append(row)
    verts, faces = [], []
    for row in pts:
        verts += row
    th = []
    for row in pts:
        for v in row:
            th.append(v + Vector((0, 0.008, 0)))
    nr, nc = len(pts), len(pts[0])
    allv = verts + th
    for i in range(nr - 1):
        for j in range(nc - 1):
            a, b, c, d = i * nc + j, i * nc + j + 1, (i + 1) * nc + j + 1, (i + 1) * nc + j
            faces.append((a, b, c, d))
            o = nr * nc
            faces.append((o + d, o + c, o + b, o + a))
    plate = k.mesh("cuirass", allv, faces)
    k._finish(plate, "steel_worn", bevel=False, parent=p.g)
    p.skin_near(plate)
    for row in (pts[0], pts[-1]):
        inf._ribbon(k, p, "cuirass_rim", [v + Vector((0, 0.006, 0)) for v in row], [Vector((0, 1, 0))] * nc,
                    0.022 * s, 0.006, "brass")
    for j in (0, nc - 1):
        col = [r[j] + Vector((0, 0.006, 0)) for r in pts]
        inf._ribbon(k, p, "cuirass_rim", col, [Vector((0, 1, 0))] * nr, 0.02 * s, 0.006, "brass")
    del zc
