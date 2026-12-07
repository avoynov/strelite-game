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
    set_move_frame(0)
    return root, root


def set_move_frame(f, scene=None):
    mh.pose_group([r for r, _, _ in _MEN], [(f / MOVE_FRAMES + ph) % 1.0 for _, ph, _ in _MEN],
                  [g for _, _, g in _MEN])


def _demolition_pack(k, p, role, back, zc, s):
    hb, _ = back(0.0, zc - 0.25 * s)
    pk = k.empty("demo_pack", (0, hb.y - 0.085, zc - 0.26 * s), parent=p.g)
    k.box("demo_box", (0.32 * s, 0.16, 0.34 * s), (0, 0, 0), "paint_enemy_worn", parent=pk, bevel=0.012)
    faction.rivets(k, pk, (-0.14 * s, -0.081, 0.15 * s), (0.14 * s, -0.081, 0.15 * s), 5, (0, -1, 0), r=0.006)
    faction.rivets(k, pk, (-0.14 * s, -0.081, -0.15 * s), (0.14 * s, -0.081, -0.15 * s), 5, (0, -1, 0), r=0.006)
    k.box("demo_band", (0.322 * s, 0.162, 0.04 * s), (0, 0, 0.06 * s), "paint_faction_red", parent=pk, bevel=False)
    # bundle of charges on top: six sticks in two oxblood paper bands
    # bundle of red dynamite sticks lying across the top of the box (user's Gemini ref)
    for row, (nz, z0) in enumerate(((4, 0.2), (3, 0.245))):
        for j in range(nz):
            y = (-0.06 + j * 0.04 + (0.02 if row else 0.0))
            k.cylinder("charge", 0.021 * s, 0.34 * s, (0, y, z0 * s), "paper_red", segs=12, rot=(0, math.pi / 2, 0),
                       parent=pk, bevel=0.004)
    for x in (-0.1, 0.1):
        k.box("charge_band", (0.03 * s, 0.17, 0.09 * s), (x * s, 0.0, 0.22 * s), "leather", parent=pk, bevel=0.004)
    # short shovel strapped on the back of the box
    k.tube("shovel_haft", (0.05 * s, -0.09, 0.3 * s), (0.05 * s, -0.09, -0.12 * s), 0.012, "wood", parent=pk,
           segs=8, bevel=False)
    k.box("shovel_blade", (0.15 * s, 0.015, 0.2 * s), (0.05 * s, -0.095, -0.24 * s), "steel_worn", parent=pk,
          bevel=0.006)
    # coil of fuse cord on the side
    k.torus("fuse_coil", 0.06 * s, 0.009, (-0.175 * s, 0.0, -0.05 * s), "hemp", rot=(0, math.pi / 2, 0),
            parent=pk, segs=18, tube_segs=5)
    k.torus("fuse_coil", 0.05 * s, 0.009, (-0.18 * s, 0.0, -0.05 * s), "hemp", rot=(0, math.pi / 2, 0),
            parent=pk, segs=18, tube_segs=5)
    # long-handled wire cutters strapped upright on the right of the pack
    cx = 0.2 * s
    k.box("cutter_jaw", (0.02, 0.05, 0.12 * s), (cx, 0.0, -0.22 * s), "steel_worn", parent=pk, bevel=0.004)
    for dx in (-0.016, 0.016):
        k.tube("cutter_handle", (cx + dx, 0.0, -0.17 * s), (cx + dx * 2.2, 0.0, 0.5 * s), 0.011, "steel_worn",
               parent=pk, segs=8, bevel=False)
        k.tube("cutter_grip", (cx + dx * 2.0, 0.0, 0.22 * s), (cx + dx * 2.2, 0.0, 0.62 * s), 0.018,
               "paint_faction_red", parent=pk, segs=10, bevel=False)
    k.box("cutter_strap", (0.06, 0.18, 0.02), (cx - 0.01, 0.0, 0.05 * s), "leather", parent=pk, bevel=False)
    p.attach(pk, "DEF-spine.003")
    # brass detonator box on the right hip
    J = p.J
    waist = J("spine-3").z
    bvh = p.surface()
    hd, nd = p.hit(bvh, (1.0, -0.03, waist - 0.1 * s), (-1, 0, 0))
    db = k.box("detonator", (0.05, 0.09 * s, 0.07 * s), hd + Vector((0.03, 0, 0)), "brass", parent=p.g, bevel=0.006)
    k.cylinder("detonator_key", 0.008, 0.04, hd + Vector((0.03, 0.0, 0.055 * s)), "iron_black", segs=8, parent=p.g,
               bevel=False)
    p.attach(db, "DEF-spine")


def _cuirass(k, p):
    """Steel breastplate with a brass rim over the tunic front, strapped at the sides."""
    s = p.s
    J = p.J
    tunic = p.surface(["tunic"])
    zc = J("neck").z
    waist = J("spine-3").z
    pts = []
    for z in [waist + 0.06 * s + i * 0.055 * s for i in range(6)]:
        row = []
        for x in (-0.13, -0.065, 0.0, 0.065, 0.13):
            h, n = p.hit(tunic, (x * s, 1.0, z), (0, -1, 0))
            row.append(h + n * 0.012)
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
    k._finish(plate, "steel_polished", bevel=False, parent=p.g)
    p.skin_near(plate)
    for row in (pts[0], pts[-1]):
        inf._ribbon(k, p, "cuirass_rim", [v + Vector((0, 0.006, 0)) for v in row], [Vector((0, 1, 0))] * nc,
                    0.022 * s, 0.006, "brass")
    del zc
