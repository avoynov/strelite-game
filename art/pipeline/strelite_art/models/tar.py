"""Катран (trap id tar): a store of hot tar set by the road, one tile. When something trips it the
tar pours out into a patch up to 1.5 tiles across that slows and wounds everything in it (the game
draws the spreading patch; look 5 gives it a picture). Three armed looks (base and two research
levels, Game.trapLevel 1-3), the spent look, and the pool. Nothing turns.

Looks (each level a new kind of mechanism):
  1  an oak barrel of tar lying on a wedge at the roadside, a wooden bung on a trip cord stretched
     over the road to a peg: pull the cord, out comes the bung, out runs the tar
  2  an iron-hooped barrel upright in a TIPPING CRADLE: an A-frame on a pivot bar, held by a catch
     lever with a stone counterweight; a trip cord lets the catch go and the barrel tips over
  3  a riveted iron TANK on four legs with a little firebox under it keeping the tar hot, a
     spring-loaded dump flap and a fan-shaped spreader spout, a brass valve wheel, and a rod
     running to a pressure plate in the road
  4  spent: the level-2 cradle tipped, the barrel lying empty on its side, a dull dried stain with
     drips and runs (LEVEL 4 here is the spent look)
  5  pool: a glossy black pool of fresh tar with soft edges, bubbles and a few thin runs, filling
     the frame; the game stretches it to the patch's size (LEVEL 5 here)
Built a little larger than life (SCALE) so it reads on a 4 m tile.
"""
import math
import random

from mathutils import Vector

from .. import materials_photoreal as mp
from ..geo import Kit
from .trebuchet import _ball

LEVELS = (1, 2, 3, 4, 5)
FRAME_M = 4.0
TARGET_Z = 0.3
SPRITE_FRAME_M = 4.5
FOOTPRINT_M = 1.7
SCALE = 1.3


def build(style, level=1):
    k = Kit(style)
    root = k.empty("tar")
    root.scale = (SCALE, SCALE, SCALE)
    turret = k.empty("turret", (0, 0, 0), parent=root)     # nothing turns; kept for the renderer
    turret["node"] = "turret"
    mp.set_reference(root)
    rnd = random.Random(30 + level)
    (_barrel_wedge, _cradle, _tank, _spent, _pool)[level - 1](k, root, rnd)
    return root, turret


def ground(level):
    from ..terrain import Patch
    return Patch(r_solid=1.8, r_out=2.2, r_bare=2.2, seed=70 + level, ragged=0.3)


# -- parts ----------------------------------------------------------------------------------------
def _barrel(k, parent, h=0.85, r=0.3, wood="timber_tarred", hoop="hemp", hoops=(0.12, 0.3, 0.7, 0.88), name="barrel"):
    """A coopered barrel along the parent's +Y: bulging staves, hoops, heads at both ends."""
    prof = [(h * (i / 12 - 0.5), r * (0.86 + 0.14 * math.cos(math.pi * (i / 12 - 0.5)))) for i in range(13)]
    k.lathe(name, prof, wood, segs=22, parent=parent, outline=False)
    for f in hoops:
        y = h * (f - 0.5)
        rr = r * (0.86 + 0.14 * math.cos(math.pi * (f - 0.5))) + 0.006
        k.torus("hoop", rr, 0.012 if hoop != "hemp" else 0.016, (0, y, 0), hoop, rot=(math.pi / 2, 0, 0), parent=parent,
                segs=24, tube_segs=5)
    for sy in (-1, 1):
        k.cylinder("barrel_head", r * 0.84, 0.012, (0, sy * (h / 2 - 0.02), 0), "timber_raw", segs=22,
                   rot=(math.pi / 2, 0, 0), parent=parent, bevel=False)


def _blob(k, root, rnd, c, R, mat, h=0.015, wob=1.0):
    """One organic puddle: a lobed outline (sum of random waves) and a soft, rounded edge that
    meets the ground, as poured tar settles."""
    waves = [(n, rnd.uniform(0, 2 * math.pi), amp * wob) for n, amp in ((2, 0.1), (3, 0.16), (5, 0.1), (8, 0.06),
                                                                         (13, 0.035), (21, 0.02))]
    rad = lambda t: R * (1 + sum(a * math.sin(n * t + ph) for n, ph, a in waves))
    na, nr = 96, 7
    v = [(c.x, c.y, 0.004 + h)]
    for i in range(1, nr + 1):
        rho = i / nr
        z = 0.004 + h * (1 - rho ** 5)
        for j in range(na):
            t = 2 * math.pi * j / na
            r = rad(t) * rho
            v.append((c.x + r * math.cos(t), c.y + r * math.sin(t), z))
    f = [(0, 1 + j, 1 + (j + 1) % na) for j in range(na)]
    for i in range(nr - 1):
        o0, o1 = 1 + i * na, 1 + (i + 1) * na
        for j in range(na):
            jj = (j + 1) % na
            f.append((o0 + j, o1 + j, o1 + jj, o0 + jj))
    obj = k._finish(k.mesh("tar_pool", v, f), mat, bevel=False, parent=root)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return rad


def _stain(k, root, rnd, c, r, mat="tar", blobs=7, h=0.012):
    """A puddle of tar round c: one lobed main pool and a few drops thrown off its edge."""
    rad = _blob(k, root, rnd, c, r, mat, h)
    for i in range(max(0, blobs - 3)):
        t = rnd.uniform(0, 2 * math.pi)
        d = rad(t) * rnd.uniform(1.05, 1.3)
        _blob(k, root, rnd, c + Vector((d * math.cos(t), d * math.sin(t), 0)), r * rnd.uniform(0.05, 0.12), mat,
              h * 0.6, 0.6)


def _cord(k, root, a, b, sag=0.03):
    pts = [a.lerp(b, t) + Vector((0, 0, -sag * math.sin(math.pi * t))) for t in (0, 0.25, 0.5, 0.75, 1)]
    k.hose("trip_cord", [tuple(p) for p in pts], 0.008, "hemp", parent=root)


def _peg(k, root, p, h=0.22):
    k.tube("peg", p + Vector((0, 0, -0.05)), p + Vector((0.01, 0, h)), 0.025, "timber_raw", radius_end=0.022,
           parent=root, segs=8)


def _barrel_wedge(k, root, rnd):
    """1: a barrel lying on a wedge, bung on a trip cord over the road to a peg."""
    b = k.empty("barrel_at", (0.15, 0.2, 0.33), parent=root)
    b.rotation_euler = (0, 0, math.radians(20))
    _barrel(k, b)
    for sy in (-1, 1):                               # two wedge chocks under it
        q = b.matrix_basis @ Vector((0, sy * 0.26, -0.33))
        k.box("chock", (0.5, 0.1, 0.12), (q.x, q.y, 0.06), "timber_raw", rot=(0, 0, math.radians(20)), parent=root,
              bevel=0.01)
    bung = b.matrix_basis @ Vector((0, 0, 0.31))
    k.cylinder("bung", 0.04, 0.07, bung, "timber_raw", segs=10, parent=root)
    _cord(k, root, bung + Vector((0, 0, 0.07)), Vector((-0.75, -0.75, 0.2)))
    _peg(k, root, Vector((-0.75, -0.75, 0.0)))
    for i in range(3):                               # tar has dribbled from the bung down the staves
        a = math.radians(-20 + 20 * i)
        p = b.matrix_basis @ Vector((0.29 * math.sin(a), 0.03 * i - 0.03, 0.29 * math.cos(a) * 0.9))
        k.tube("dribble", p, p + Vector((0.08 * math.sin(a), 0.0, -0.25)), 0.012, "tar", radius_end=0.006, parent=root,
               segs=6, bevel=False)
    _stain(k, root, rnd, Vector((0.2, 0.15, 0)), 0.32, "tar_dull", 5)


def _cradle(k, root, rnd, tipped=False):
    """2: a barrel in a tipping cradle on an A-frame; a catch lever with a stone counterweight."""
    m = "timber_oak"
    for sx in (-1, 1):                               # two A-frames either side, a pivot bar across
        x = sx * 0.42
        k.beam("a_leg", (x, -0.35, 0.0), (x, 0.0, 0.55), (0.07, 0.07), m, parent=root)
        k.beam("a_leg", (x, 0.35, 0.0), (x, 0.0, 0.55), (0.07, 0.07), m, parent=root)
        k.beam("a_foot", (x, -0.42, 0.04), (x, 0.42, 0.04), (0.08, 0.06), m, parent=root)
    k.tube("pivot_bar", (-0.5, 0, 0.55), (0.5, 0, 0.55), 0.03, "iron_black", parent=root, segs=10)
    cr = k.empty("cradle", (0, 0, 0.55), parent=root)
    cr.rotation_euler = (math.radians(-100) if tipped else 0.0, 0, 0)
    for sx in (-1, 1):                               # the cradle's side straps hang from the pivot
        k.beam("strap", (sx * 0.34, 0, 0), (sx * 0.34, 0, -0.42), (0.05, 0.03), "iron_black", parent=cr)
    k.beam("cradle_floor", (-0.36, 0, -0.43), (0.36, 0, -0.43), (0.36, 0.05), m, parent=cr)
    b = k.empty("barrel_at", (0, 0, -0.02), parent=cr)
    b.rotation_euler = (math.radians(90), 0, 0)    # standing up, head to the sky
    _barrel(k, b, h=0.8, r=0.29, hoop="iron_black")
    k.torus("cradle_band", 0.3, 0.02, (0, 0, -0.2), "iron_black", parent=cr, segs=24, tube_segs=5)
    if not tipped:
        k.cylinder("barrel_lid_plug", 0.05, 0.03, (0.1, 0.0, 0.38), "timber_raw", segs=10, parent=cr)
        # the catch: a lever pinned on a post, its hook over the cradle's lip, a stone hung on the far end
        k.beam("catch_post", (0.62, -0.2, 0.0), (0.62, -0.2, 0.75), (0.07, 0.07), m, parent=root)
        k.beam("catch_lever", (0.62, -0.2, 0.75), (0.25, -0.05, 0.92), (0.05, 0.04), "iron_black", parent=root)
        k.beam("catch_tail", (0.62, -0.2, 0.75), (0.85, -0.3, 0.68), (0.05, 0.04), "iron_black", parent=root)
        k.hose("weight_rope", [(0.85, -0.3, 0.68), (0.86, -0.3, 0.45), (0.86, -0.3, 0.3)], 0.008, "hemp", parent=root)
        st = _ball(k, root, (0.86, -0.3, 0.22), 0.1, "stone", subdiv=2)
        st.scale = (1.1, 0.9, 0.85)
        _cord(k, root, Vector((0.85, -0.3, 0.68)), Vector((0.4, -1.05, 0.2)), 0.05)
        _peg(k, root, Vector((0.4, -1.05, 0.0)))
        _stain(k, root, rnd, Vector((0.05, 0.1, 0)), 0.3, "tar_dull", 4)


def _tank(k, root, rnd):
    """3: a riveted iron tank on legs over a firebox, a dump flap and a fan spout, a valve wheel,
    and a rod to a pressure plate in the road."""
    c = Vector((0.1, 0.25, 0.0))
    z0, h, r = 0.42, 0.6, 0.38
    k.cylinder("tank", r, h, c + Vector((0, 0, z0)), "iron_worn", segs=28, parent=root, bevel=0.01)
    k.cylinder("tank_lid", r * 1.03, 0.04, c + Vector((0, 0, z0 + h)), "iron_black", segs=28, radius_top=r * 0.9,
               parent=root)
    k.cylinder("filler_cap", 0.07, 0.06, c + Vector((0.12, 0.05, z0 + h + 0.04)), "brass", segs=14, parent=root)
    for f in (0.12, 0.88):                           # riveted seams
        k.torus("seam", r + 0.005, 0.012, c + Vector((0, 0, z0 + h * f)), "iron_black", parent=root, segs=28,
                tube_segs=5)
        for j in range(18):
            a = 2 * math.pi * j / 18
            _ball(k, root, c + Vector(((r + 0.012) * math.cos(a), (r + 0.012) * math.sin(a), z0 + h * f + 0.02)),
                  0.011, "iron_clean", subdiv=1)
    for j in range(4):                               # legs
        a = math.pi / 4 + j * math.pi / 2
        p = c + Vector((r * 0.85 * math.cos(a), r * 0.85 * math.sin(a), 0))
        k.beam("tank_leg", p + Vector((0.08 * math.cos(a), 0.08 * math.sin(a), 0)), p + Vector((0, 0, z0 + 0.05)),
               (0.05, 0.05), "iron_black", parent=root)
    k.box("firebox", (0.4, 0.4, 0.22), c + Vector((0, 0, 0.11)), "iron_black", parent=root, bevel=0.01)
    _ball(k, root, c + Vector((-0.05, -0.2, 0.1)), 0.05, "ember", subdiv=1)
    k.box("firebox_door", (0.18, 0.02, 0.12), c + Vector((0, -0.205, 0.11)), "iron_worn", parent=root, bevel=0.004)
    k.tube("flue", c + Vector((0.18, 0.15, 0.22)), c + Vector((0.5, 0.2, 1.25)), 0.04, "iron_black", parent=root, segs=10)
    # the dump: a short pipe from the tank's foot, a spring flap, a fan spout toward the road
    d = Vector((-0.55, -0.6, 0)).normalized()
    p0 = c + d * r + Vector((0, 0, z0 + 0.08))
    p1 = p0 + d * 0.3 + Vector((0, 0, -0.1))
    k.tube("dump_pipe", p0 - d * 0.05, p1, 0.06, "iron_worn", parent=root, segs=14)
    k.box("dump_flap", (0.16, 0.03, 0.14), p1 + d * 0.02, "brass", rot=(0, 0, math.atan2(d.y, d.x) + math.pi / 2),
          parent=root, bevel=0.004)
    sp = p1 + d * 0.05
    k.lathe("spreader", [(0.0, 0.06), (0.12, 0.1), (0.22, 0.16)], "iron_worn", segs=16, loc=sp,
            rot=(math.pi / 2 - 0.2, 0, math.atan2(d.y, d.x) - math.pi / 2), parent=root, outline=False)
    pts = [(p1.x + 0.06 * math.cos(t * 10 * math.pi) * 0.0 + d.x * 0.0, p1.y, p1.z + 0.08 + 0.12 * t)
           for t in [i / 30 for i in range(31)]]
    sc = [(p1.x + 0.03 + 0.03 * math.cos(t * 12 * math.pi), p1.y + 0.03 * math.sin(t * 12 * math.pi), p1.z + 0.06 + 0.14 * t)
          for t in [i / 40 for i in range(41)]]
    k.hose("flap_spring", sc, 0.006, "iron_clean", parent=root)
    k.torus("valve_wheel", 0.08, 0.01, p0 + Vector((0, 0, 0.16)), "brass", parent=root, segs=18, tube_segs=5)
    k.tube("valve_stem", p0, p0 + Vector((0, 0, 0.16)), 0.012, "iron_clean", parent=root, segs=8)
    # rod to a pressure plate in the road
    pl = Vector((-0.65, -0.85, 0.0))
    k.box("pressure_plate", (0.4, 0.4, 0.03), pl + Vector((0, 0, 0.015)), "iron_worn", parent=root, bevel=0.006)
    for x in (-0.12, 0.0, 0.12):
        k.box("plate_rib", (0.03, 0.36, 0.012), pl + Vector((x, 0, 0.035)), "iron_black", parent=root, bevel=False)
    k.tube("trip_rod", pl + Vector((0.18, 0.18, 0.05)), p1 + Vector((0.0, 0.0, 0.02)), 0.012, "iron_clean", parent=root,
           segs=8)
    _stain(k, root, rnd, p1 + d * 0.25, 0.22, "tar_dull", 4)


def _spent(k, root, rnd):
    """4: the cradle tipped, the empty barrel thrown out on its side, a dull dried stain."""
    _cradle(k, root, rnd, tipped=True)
    _stain(k, root, rnd, Vector((-0.1, -0.55, 0)), 0.85, "tar_dull", 9, h=0.006)


def _pool(k, root, rnd):
    """5: a pool of fresh glossy tar for the game to stretch over the patch: one lobed pool with a
    soft edge, drops thrown off it, a few slow bubbles."""
    _stain(k, root, rnd, Vector((0, 0, 0)), 1.25, "tar", 12, h=0.025)
    for i in range(6):                               # bubbles rising in the hot tar
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(0, 0.8)
        bb = _ball(k, root, (d * math.cos(a), d * math.sin(a), 0.028), rnd.uniform(0.025, 0.05), "tar", subdiv=2)
        bb.scale = (1.0, 1.0, 0.5)
