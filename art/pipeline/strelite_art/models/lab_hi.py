"""Laboratory levels 6-9 in the HQ's chosen direction B „Царски град“ (user 2026-11-28).

The lab's silhouette rule holds: a long workshop with a tall chimney at its back-left corner.
Each level changes the material and adds a new kind of research machine:

  L6  stone and brick bands (Tarnovo), clay roof; an alchemist's athanor with glass alembics
  L7  white Preslav limestone, glazed ceramic friezes, roof terrace; a great brass orrery
  L8  marble and gold, gilded dome; a crystal prism splitting sunlight into a spectrum fan
  L9  marble, lapis and gold; three glass spheres of glowing elixir floating over a font,
      held by violet magic (the fantasy top, like the HQ 9 amethyst)
"""
import math

from mathutils import Matrix, Vector

from . import building as bd
from . import defender
from .hq_hi import (_arch, _arched_window, _ball, _dome, _mixtum, _octa, _rail_rect, _tiles_frieze, _walls)

PI = math.pi


def build_level(k, root, rnd, level):
    if level >= 10:                                   # levels 10-11 in lab_top.py
        from . import lab_top
        {10: lab_top.l10, 11: lab_top.l11}[level](k, root, rnd)
        return
    {6: _l6, 7: _l7, 8: _l8, 9: _l9}[level](k, root, rnd)


def _chimney(k, root, rnd, x, y, z0, h, bands=None, mat="stone_white", cap="gold_trim", w=0.75):
    if bands:
        z, i = z0, 0
        while z < z0 + h - 0.05:
            bh = min(0.6 if i % 2 == 0 else 0.24, z0 + h - z)
            m, course, unit = (bands[0], 0.3, (0.3, 0.5)) if i % 2 == 0 else (bands[1], 0.08, (0.2, 0.26))
            for p0, p1 in (((x - w / 2, y - w / 2), (x + w / 2, y - w / 2)), ((x + w / 2, y - w / 2), (x + w / 2, y + w / 2)),
                           ((x + w / 2, y + w / 2), (x - w / 2, y + w / 2)), ((x - w / 2, y + w / 2), (x - w / 2, y - w / 2))):
                bd.masonry(k, root, p0, p1, z, bh, 0.2, rnd, mat=m, course=course, unit=unit, rough=0.01)
            z += bh
            i += 1
    else:
        for p0, p1 in (((x - w / 2, y - w / 2), (x + w / 2, y - w / 2)), ((x + w / 2, y - w / 2), (x + w / 2, y + w / 2)),
                       ((x + w / 2, y + w / 2), (x - w / 2, y + w / 2)), ((x - w / 2, y + w / 2), (x - w / 2, y - w / 2))):
            bd.masonry(k, root, p0, p1, z0, h, 0.2, rnd, mat=mat, course=0.36, unit=(0.3, 0.6), rough=0.004)
    k.box("chimney_core", (w - 0.1, w - 0.1, h), (x, y, z0 + h / 2), "iron_black", parent=root, bevel=False)
    k.box("chimney_cap", (w + 0.2, w + 0.2, 0.14), (x, y, z0 + h + 0.07), cap, parent=root, bevel=0.02)
    k.box("chimney_hood", (w * 0.6, w * 0.6, 0.1), (x, y, z0 + h + 0.35), cap, parent=root, bevel=0.02)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        k.box("chimney_pier", (0.08, 0.08, 0.22), (x + sx * w * 0.25, y + sy * w * 0.25, z0 + h + 0.2), cap,
              parent=root, bevel=False)


def _flask(k, root, base, r, h, glass="glass_clear", liquid="bee_amber", fill=0.45, neck=0.08):
    """Round-bottomed alchemist's flask with a long neck, part filled with glowing liquid."""
    b = Vector(base)
    prof = [(0, 0.0), (0.02, r * 0.5), (r * 0.3, r * 0.92), (r * 0.9, r), (r * 1.5, r * 0.85), (r * 1.85, r * 0.4),
            (r * 1.95, neck), (h, neck * 0.9), (h, 0.0)]
    k.lathe("flask", prof, glass, segs=32, loc=b, rot=(PI / 2, 0, 0), parent=root)
    lz = r * 1.9 * fill
    lp = [(0, 0.0), (0.03, r * 0.45), (r * 0.3, r * 0.86), (min(lz, r * 0.9), r * 0.94), (lz, 0.0)]
    k.lathe("elixir", lp, liquid, segs=28, loc=b + Vector((0, 0, 0.02)), rot=(PI / 2, 0, 0), parent=root)
    return b + Vector((0, 0, h))


# -- L6 ------------------------------------------------------------------------------------------

# -- lab props ------------------------------------------------------------------------------------
def _retort(k, root, base, r, yaw, glass="glass_amber", liquid="bee_garnet"):
    """Retort: a round glass belly with a long neck bent down and away, on a little iron ring stand."""
    b = Vector(base)
    for i in range(3):
        a = 2 * PI * i / 3
        k.tube("ret_leg", b + Vector((r * 0.9 * math.cos(a), r * 0.9 * math.sin(a), 0)),
               b + Vector((r * 0.7 * math.cos(a), r * 0.7 * math.sin(a), r * 0.8)), 0.008, "iron_black", parent=root,
               segs=4, bevel=False)
    k.torus("ret_ring", r * 0.72, 0.01, b + Vector((0, 0, r * 0.8)), "iron_black", parent=root, segs=16, tube_segs=4)
    c = b + Vector((0, 0, r * 1.55))
    _ball(k, root, c, r, glass, subdiv=3)
    _ball(k, root, c - Vector((0, 0, r * 0.35)), r * 0.62, liquid, subdiv=2)
    d = Vector((math.cos(yaw), math.sin(yaw), 0))
    k.hose("ret_neck", [c + Vector((0, 0, r * 0.8)), c + Vector((0, 0, r * 1.25)) + d * r * 0.5,
                        c + d * r * 2.6 - Vector((0, 0, r * 0.6))], r * 0.16, glass, parent=root)


def _alembic(k, root, base, r, liquid="bee_amber", pipe_to=None):
    """Big glass cucurbit on a stone foot with a copper still-head and spout."""
    b = Vector(base)
    k.cylinder("alb_foot", r * 0.75, 0.35, b, "stone_pale", segs=20, radius_top=r * 0.6, parent=root)
    top = _flask(k, root, b + Vector((0, 0, 0.35)), r, r * 2.15, glass="glass_clear", liquid=liquid, fill=0.55,
                 neck=r * 0.35)
    k.lathe("alb_head", [(0, r * 0.35), (r * 0.15, r * 0.5), (r * 0.45, r * 0.55), (r * 0.75, r * 0.3),
                         (r * 0.85, 0.0)], "copper", segs=24, loc=top - Vector((0, 0, 0.05)), rot=(PI / 2, 0, 0),
            parent=root)
    if pipe_to is not None:
        s = top + Vector((0, 0, r * 0.4))
        k.hose("alb_spout", [s, s.lerp(Vector(pipe_to), 0.5) + Vector((0, 0, 0.2)), Vector(pipe_to)], r * 0.07,
               "copper", parent=root)
    return top


def _tank(k, root, base, r, h, mat="copper", legs=True, gauge=True, cap="dome"):
    """Riveted copper vessel on iron legs, with hoops, a gauge and a valve wheel."""
    b = Vector(base)
    z0 = 0.45 if legs else 0.0
    if legs:
        for i in range(4):
            a = 2 * PI * i / 4 + PI / 4
            k.tube("tank_leg", b + Vector((r * 0.9 * math.cos(a), r * 0.9 * math.sin(a), 0)),
                   b + Vector((r * 0.8 * math.cos(a), r * 0.8 * math.sin(a), z0 + 0.1)), 0.035, "iron_black",
                   parent=root, segs=8)
    k.cylinder("tank", r, h, b + Vector((0, 0, z0)), mat, segs=32, parent=root)
    k.lathe("tank_cap", [(0, r), (r * 0.25, r * 0.85), (r * 0.42, r * 0.5), (r * 0.5, 0.0)] if cap == "dome" else
            [(0, r), (r * 0.6, 0.08), (r * 0.6, 0.0)], mat, segs=32, loc=b + Vector((0, 0, z0 + h)),
            rot=(PI / 2, 0, 0), parent=root)
    k.lathe("tank_base", [(0, 0.0), (0.0, r * 0.4), (r * 0.15, r * 0.9), (r * 0.22, r)], mat, segs=32,
            loc=b + Vector((0, 0, z0 - r * 0.22)), rot=(PI / 2, 0, 0), parent=root)
    for zz in (0.1, h * 0.5, h - 0.1):
        k.torus("tank_hoop", r + 0.01, 0.018, b + Vector((0, 0, z0 + zz)), "brass", parent=root, segs=32,
                tube_segs=4)
    if gauge:
        d = Vector((math.cos(-2.3), math.sin(-2.3), 0))
        g = b + Vector((0, 0, z0 + h * 0.7)) + d * (r + 0.04)
        k.cylinder("gauge", 0.11, 0.05, g, "brass", segs=20, rot=(PI / 2, 0, -2.3 + PI / 2), parent=root)
        k.cylinder("gauge_face", 0.09, 0.02, g + d * 0.03, "enamel_white", segs=20, rot=(PI / 2, 0, -2.3 + PI / 2),
                   parent=root, bevel=False)
        w = b + Vector((0, 0, z0 + h * 0.35)) + d * (r + 0.12)
        k.torus("valve_wheel", 0.14, 0.015, w, "paint_red", rot=(PI / 2, 0, -2.3 + PI / 2), parent=root, segs=20,
                tube_segs=4)
        k.tube("valve_stem", w, w - d * 0.12, 0.02, "brass", parent=root, segs=8)
    return b + Vector((0, 0, z0 + h + r * 0.5))


def _glass_column(k, root, base, r, h, liquid="bee_blue", cap="brass", bubbles=7, seed=0):
    """Tall glass cylinder of glowing liquid with brass caps and rising bubbles."""
    import random
    rr = random.Random(seed)
    b = Vector(base)
    k.cylinder("col_foot", r + 0.06, 0.18, b, cap, segs=24, parent=root)
    k.cylinder("col_glass", r, h, b + Vector((0, 0, 0.18)), "glass_clear", segs=24, parent=root, bevel=False)
    k.cylinder("col_liquid", r - 0.02, h * 0.82, b + Vector((0, 0, 0.19)), liquid, segs=20, parent=root, bevel=False)
    k.cylinder("col_head", r + 0.06, 0.16, b + Vector((0, 0, 0.18 + h)), cap, segs=24, parent=root)
    for i in range(4):
        a = 2 * PI * i / 4 + PI / 4
        k.tube("col_rod", b + Vector(((r + 0.04) * math.cos(a), (r + 0.04) * math.sin(a), 0.18)),
               b + Vector(((r + 0.04) * math.cos(a), (r + 0.04) * math.sin(a), 0.18 + h)), 0.012, cap, parent=root,
               segs=6, bevel=False)
    for i in range(bubbles):
        _ball(k, root, b + Vector((rr.uniform(-r, r) * 0.5, rr.uniform(-r, r) * 0.5, 0.3 + rr.uniform(0, h * 0.75))),
              rr.uniform(0.015, 0.035), "glass_clear", subdiv=1)
    return b + Vector((0, 0, 0.34 + h))


def _shelf(k, root, c, yaw, w=1.4, h=1.8, rnd=None, glow=("bee_amber", "bee_garnet", "bee_blue", "bee_sun", "bee_violet")):
    """Wooden shelf of jars, flasks and books against a wall."""
    import random
    rr = rnd or random.Random(3)
    c = Vector(c)
    tx = Vector((math.cos(yaw), math.sin(yaw), 0))
    for sx in (-1, 1):
        k.box("shelf_side", (0.04, 0.35, h), c + tx * sx * w / 2 + Vector((0, 0, h / 2)), "timber_oak",
              rot=(0, 0, yaw), parent=root, bevel=False)
    for j in range(4):
        z = 0.15 + j * (h - 0.2) / 3
        k.box("shelf_board", (w, 0.35, 0.03), c + Vector((0, 0, z)), "timber_oak", rot=(0, 0, yaw), parent=root,
              bevel=False)
        if j == 3:
            continue
        s = -w / 2 + 0.1
        while s < w / 2 - 0.1:
            kind = rr.random()
            p = c + tx * s + Vector((0, 0, z + 0.015))
            if kind < 0.45:
                r = rr.uniform(0.04, 0.07)
                _flask(k, root, p, r, r * 2.6 + 0.06, liquid=rr.choice(glow), fill=0.6, neck=0.018)
                s += r * 2 + 0.05
            elif kind < 0.75:
                r = rr.uniform(0.05, 0.08)
                k.cylinder("jar", r, r * 2.4, p, rr.choice(("glass_green", "glass_amber", "clay", "porcelain")),
                           segs=12, parent=root)
                k.cylinder("jar_lid", r * 0.8, 0.03, p + Vector((0, 0, r * 2.4)), "timber_oak", segs=12, parent=root,
                           bevel=False)
                s += r * 2 + 0.04
            else:
                n = rr.randint(3, 6)
                for q in range(n):
                    bh = rr.uniform(0.18, 0.26)
                    k.box("book", (0.05, 0.2, bh), p + tx * (q * 0.055) + Vector((0, 0, bh / 2)),
                          rr.choice(("cloth_oxblood", "leather", "paint_green_dark", "paint_blue", "leather_pale")),
                          rot=(0, 0, yaw), parent=root, bevel=0.005)
                s += n * 0.055 + 0.06


def _bench(k, root, c, yaw, w=1.6, d=0.6, items=True, rnd=None):
    import random
    rr = rnd or random.Random(5)
    c = Vector(c)
    tx = Vector((math.cos(yaw), math.sin(yaw), 0))
    ty = Vector((-math.sin(yaw), math.cos(yaw), 0))
    k.box("bench_top", (w, d, 0.07), c + Vector((0, 0, 0.9)), "timber_oak", rot=(0, 0, yaw), parent=root, bevel=0.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box("bench_leg", (0.07, 0.07, 0.88), c + tx * sx * (w / 2 - 0.08) + ty * sy * (d / 2 - 0.08)
                  + Vector((0, 0, 0.44)), "timber_oak", rot=(0, 0, yaw), parent=root, bevel=False)
    k.box("bench_low", (w - 0.2, d - 0.1, 0.03), c + Vector((0, 0, 0.25)), "timber_oak", rot=(0, 0, yaw), parent=root,
          bevel=False)
    if not items:
        return
    top = c + Vector((0, 0, 0.94))
    _retort(k, root, top - tx * w * 0.32, 0.1, yaw + 0.4)
    _flask(k, root, top - tx * w * 0.05 + ty * 0.1, 0.09, 0.32, liquid=rr.choice(("bee_blue", "bee_sun")))
    _flask(k, root, top + tx * w * 0.08 - ty * 0.12, 0.06, 0.24, liquid="bee_violet")
    k.lathe("mortar", [(0, 0.0), (0, 0.07), (0.1, 0.1), (0.1, 0.07), (0.03, 0.05)], "stone_dark", segs=16,
            loc=top + tx * w * 0.25, rot=(PI / 2, 0, 0), parent=root)
    k.tube("pestle", top + tx * w * 0.25 + Vector((0, 0, 0.06)), top + tx * (w * 0.25 + 0.06) + Vector((0, 0, 0.2)),
           0.015, "stone_white", parent=root, segs=6)
    k.box("book_open", (0.32, 0.22, 0.03), top + tx * w * 0.4 + ty * 0.1, "paper_cream", rot=(0, 0, yaw + 0.2),
          parent=root, bevel=0.005)
    k.box("book_cover", (0.34, 0.24, 0.015), top + tx * w * 0.4 + ty * 0.1 - Vector((0, 0, 0.02)), "cloth_oxblood",
          rot=(0, 0, yaw + 0.2), parent=root, bevel=False)
    k.cylinder("candle", 0.025, 0.16, top - tx * w * 0.45 + ty * 0.15, "enamel_white", segs=8, parent=root,
               bevel=False)
    _ball(k, root, top - tx * w * 0.45 + ty * 0.15 + Vector((0, 0, 0.2)), 0.025, "lamp_glow", subdiv=1)


def _scales(k, root, c):
    c = Vector(c)
    k.cylinder("scale_base", 0.12, 0.04, c, "brass", segs=16, parent=root)
    k.tube("scale_post", c, c + Vector((0, 0, 0.45)), 0.012, "brass", parent=root, segs=6)
    k.tube("scale_beam", c + Vector((-0.22, 0, 0.45)), c + Vector((0.22, 0, 0.45)), 0.01, "brass", parent=root, segs=6)
    for sx in (-1, 1):
        k.cylinder("scale_pan", 0.08, 0.015, c + Vector((sx * 0.22, 0, 0.22)), "brass", segs=16, parent=root)
        for j in range(3):
            a = 2 * PI * j / 3
            k.tube("scale_cord", c + Vector((sx * 0.22, 0, 0.45)),
                   c + Vector((sx * 0.22 + 0.07 * math.cos(a), 0.07 * math.sin(a), 0.235)), 0.003, "brass",
                   parent=root, segs=4, bevel=False)


def _cauldron(k, root, c, r=0.45, liquid="bee_sun"):
    c = Vector(c)
    for i in range(3):
        a = 2 * PI * i / 3 + 0.3
        k.tube("tripod", c + Vector((r * 1.3 * math.cos(a), r * 1.3 * math.sin(a), 0)), c + Vector((0, 0, r * 2.6)),
               0.025, "iron_black", parent=root, segs=6)
    k.hose("cauldron_chain", [c + Vector((0, 0, r * 2.6)), c + Vector((0, 0, r * 1.9))], 0.012, "iron_black",
           parent=root)
    k.lathe("cauldron", [(0, 0.0), (0.02, r * 0.6), (r * 0.4, r), (r * 0.9, r * 0.95), (r * 1.0, r * 0.9),
                         (r * 0.98, r * 0.85), (r * 0.15, r * 0.55)], "iron_black", segs=28,
            loc=c + Vector((0, 0, r * 0.75)), rot=(PI / 2, 0, 0), parent=root)
    k.cylinder("brew", r * 0.86, 0.02, c + Vector((0, 0, r * 0.75 + r * 0.82)), liquid, segs=28, parent=root,
               bevel=False)
    for i in range(5):
        a = 2 * PI * i / 5
        k.beam("firewood", c + Vector((0.3 * math.cos(a), 0.3 * math.sin(a), 0.05)),
               c + Vector((-0.1 * math.cos(a), -0.1 * math.sin(a), 0.25)), (0.07, 0.07), "ember", parent=root)
    _ball(k, root, c + Vector((0, 0, 0.3)), 0.14, "lamp_glow", subdiv=2)


def _bellows(k, root, c, yaw):
    c = Vector(c)
    k.box("bellows_low", (0.9, 0.5, 0.05), c + Vector((0, 0, 0.35)), "timber_oak", rot=(0, 0, yaw), parent=root)
    k.box("bellows_top", (0.9, 0.5, 0.05), c + Vector((0, 0, 0.62)), "timber_oak", rot=(-0.0, 0.25, yaw), parent=root)
    k.box("bellows_leather", (0.8, 0.46, 0.22), c + Vector((0.04, 0, 0.48)), "leather", rot=(0, 0.12, yaw),
          parent=root, bevel=0.04)
    d = Vector((math.cos(yaw), math.sin(yaw), 0))
    k.tube("bellows_nozzle", c + d * 0.45 + Vector((0, 0, 0.45)), c + d * 0.85 + Vector((0, 0, 0.4)), 0.04, "brass",
           radius_end=0.02, parent=root, segs=8)
    k.box("bellows_stand", (0.8, 0.4, 0.3), c + Vector((0, 0, 0.15)), "timber_oak", rot=(0, 0, yaw), parent=root)


def _pipe(k, root, pts, r=0.05, mat="copper", flanges=True):
    pts = [Vector(p) for p in pts]
    k.hose("pipe", pts, r, mat, parent=root)
    if flanges:
        for p in pts[1:-1]:
            k.cylinder("flange", r * 1.6, r * 0.8, p - Vector((0, 0, r * 0.4)), "brass", segs=12, parent=root,
                       bevel=False)


def _vault(k, root, x0, x1, yc, zc, r, mat="glass_clear", n=18, ribs=7, rib_mat="iron_black"):
    """Glass barrel vault along X (half tube) with iron ribs and purlins."""
    v, f = [], []
    for i in range(n + 1):
        a = PI * i / n
        y, z = yc - r * math.cos(a), zc + r * math.sin(a)
        v += [(x0, y, z), (x1, y, z)]
    for i in range(n):
        f.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    o = k.mesh("vault", v, f)
    k._finish(o, mat, smooth=True, bevel=False, parent=root)
    for j in range(ribs):
        x = x0 + (x1 - x0) * j / (ribs - 1)
        pts = [Vector((x, yc - (r + 0.02) * math.cos(PI * i / 12), zc + (r + 0.02) * math.sin(PI * i / 12))) for i in
               range(13)]
        k.hose("vault_rib", pts, 0.035, rib_mat, parent=root)
    for i in range(1, 6):
        a = PI * i / 6
        k.tube("purlin", Vector((x0, yc - (r + 0.02) * math.cos(a), zc + (r + 0.02) * math.sin(a))),
               Vector((x1, yc - (r + 0.02) * math.cos(a), zc + (r + 0.02) * math.sin(a))), 0.02, rib_mat,
               parent=root, segs=6, bevel=False)


def _glass_wall(k, root, p0, p1, z0, h, frame="iron_black", cols=4, rows=4):
    a, b = Vector((*p0, z0)), Vector((*p1, z0))
    d = b - a
    yaw = math.atan2(d.y, d.x)
    k.box("glazing", (d.length, 0.03, h), a.lerp(b, 0.5) + Vector((0, 0, h / 2)), "glass_clear", rot=(0, 0, yaw),
          parent=root, bevel=False)
    for i in range(1, cols):
        p = a.lerp(b, i / cols)
        k.box("glaz_mullion", (0.04, 0.06, h), p + Vector((0, 0, h / 2)), frame, rot=(0, 0, yaw), parent=root,
              bevel=False)
    for j in range(1, rows):
        k.box("glaz_transom", (d.length, 0.06, 0.035), a.lerp(b, 0.5) + Vector((0, 0, h * j / rows)), frame,
              rot=(0, 0, yaw), parent=root, bevel=False)


def _orrery(k, root, c, S=1.0):
    c = Vector(c)
    k.cylinder("orr_drum", 0.45 * S, 0.45 * S, c, "brass", segs=32, parent=root)
    for j in range(24):
        a = 2 * PI * j / 24
        k.box("orr_tooth", (0.06 * S, 0.08 * S, 0.1 * S), c + Vector((0.47 * S * math.cos(a), 0.47 * S * math.sin(a),
                                                                       0.35 * S)), "brass", rot=(0, 0, a),
              parent=root, bevel=False)
    k.tube("orr_shaft", c + Vector((0, 0, 0.45 * S)), c + Vector((0, 0, 1.8 * S)), 0.05 * S, "steel_polished",
           parent=root, segs=10)
    _ball(k, root, c + Vector((0, 0, 1.85 * S)), 0.32 * S, "bee_sun", subdiv=3)
    planets = ((0.65, 1.55, 0.08, "copper"), (0.95, 1.65, 0.11, "silver"), (1.25, 1.5, 0.13, "lapis"),
               (1.5, 1.7, 0.1, "garnet"), (1.8, 1.4, 0.2, "bronze_old"))
    for i, (r, z, pr, m) in enumerate(planets):
        a = 0.9 + i * 1.7
        hub = c + Vector((0, 0, (0.55 + i * 0.12) * S))
        k.torus("orr_track", r * S, 0.01, c + Vector((0, 0, z * S)), "brass", parent=root, segs=48, tube_segs=4)
        tip = c + Vector((r * S * math.cos(a), r * S * math.sin(a), z * S))
        k.tube("orr_arm", hub, Vector((tip.x, tip.y, hub.z)), 0.02 * S, "brass", parent=root, segs=6, bevel=False)
        k.tube("orr_post", Vector((tip.x, tip.y, hub.z)), tip - Vector((0, 0, pr * S)), 0.008, "brass", parent=root,
               segs=6, bevel=False)
        _ball(k, root, tip, pr * S, m, subdiv=2)
        if i == 4:
            k.torus("orr_saturn", pr * S * 1.8, 0.012, tip, "gold_trim", rot=(0.4, 0.2, 0), parent=root, segs=32,
                    tube_segs=4)


def _arch_between(k, root, p0, p1, z, mat_a, mat_b, depth=0.45, t=0.16, n=11):
    """Semicircular arch spanning between two pier faces p0..p1 (plan points), spring line at z."""
    a, b = Vector((*p0, z)), Vector((*p1, z))
    d = b - a
    w = d.length
    yaw = math.atan2(d.y, d.x)
    c = a.lerp(b, 0.5)
    tx = d.normalized()
    r = w / 2 + t / 2
    for i in range(n):
        ang = PI * (i + 0.5) / n
        p = c + tx * (-math.cos(ang) * r) + Vector((0, 0, math.sin(ang) * r))
        L = PI * r / n - 0.012
        m = Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(-(ang - PI / 2), 4, "Y")
        k.box("voussoir", (L, depth, t), p, mat_a if i % 2 else mat_b, rot=m.to_euler(), parent=root, bevel=0.01)
    k.box("spandrel", (w + 0.3, depth, 0.35), c + Vector((0, 0, r + 0.2)), mat_b, rot=(0, 0, yaw), parent=root,
          bevel=0.01)


def _pier(k, root, c, h, bands=None, mat="stone_white", w=0.42):
    c = Vector(c)
    if bands:
        z, i = 0.0, 0
        while z < h - 0.02:
            bh = min(0.5 if i % 2 == 0 else 0.16, h - z)
            k.box("pier", (w + (0 if i % 2 == 0 else -0.02), w + (0 if i % 2 == 0 else -0.02), bh),
                  c + Vector((0, 0, z + bh / 2)), bands[i % 2], parent=root, bevel=0.015)
            z += bh
            i += 1
    else:
        k.box("pier", (w, w, h), c + Vector((0, 0, h / 2)), mat, parent=root, bevel=0.015)
    k.box("pier_cap", (w + 0.12, w + 0.12, 0.12), c + Vector((0, 0, h + 0.06)), mat if not bands else bands[0],
          parent=root, bevel=0.01)


def _ring(k, root, c, r0, r1, h, mat, segs=64):
    """Flat annulus (an open ring) of height h: inner radius r0, outer r1."""
    v, f = [], []
    for i in range(segs):
        a = 2 * PI * i / segs
        for r in (r0, r1):
            for z in (0.0, h):
                v.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(segs):
        j = (i + 1) % segs
        a0, b0 = 4 * i, 4 * j          # per step: (r0,0) (r0,h) (r1,0) (r1,h)
        f += [(a0 + 2, b0 + 2, b0 + 3, a0 + 3), (a0, a0 + 1, b0 + 1, b0), (a0 + 1, a0 + 3, b0 + 3, b0 + 1),
              (a0, b0, b0 + 2, a0 + 2)]
    o = k.mesh("ring", v, f)
    o.location = c
    return k._finish(o, mat, smooth=False, bevel=False, parent=root)


# -- L6: alchemist's works round a great athanor ------------------------------------------------------
def _l6(k, root, rnd):
    """Open stone-and-brick arcade (opus mixtum) wrapped round a great brick athanor whose flue is the
    lab's chimney; under the arcade benches, shelves and big alembics; glass carboys on the terrace."""
    B = ("stone_pale", "stone_red")
    k.box("floor", (6.2, 5.6, 0.18), (0, 0, 0.09), "stone_pale", parent=root, bevel=0.03)
    # back and left walls (closed side), banded masonry
    x0, x1, y0, y1 = -3.0, 2.9, -2.6, 2.6
    bd.masonry(k, root, (x1, y1), (x0, y1), 0.18, 3.2, 0.5, rnd, mat="stone_pale", course=0.3, unit=(0.4, 0.8))
    bd.masonry(k, root, (x0, y1), (x0, y0), 0.18, 3.2, 0.5, rnd, mat="stone_pale", course=0.3, unit=(0.4, 0.8))
    for zb in (1.1, 2.3):
        k.box("brick_band", (x1 - x0, 0.52, 0.2), ((x0 + x1) / 2, y1, zb), "stone_red", parent=root, bevel=0.01)
        k.box("brick_band", (0.52, y1 - y0, 0.2), (x0, (y0 + y1) / 2, zb), "stone_red", parent=root, bevel=0.01)
    # open arcade on the two camera faces
    ph = 2.5
    fx = [x0, -1.4, 0.2, 1.6, x1]
    sy = [y0, -0.9, 0.8, y1]
    for x in fx:
        _pier(k, root, (x, y0, 0.18), ph, bands=B)
    for y in sy[1:]:
        _pier(k, root, (x1, y, 0.18), ph, bands=B)
    for a, b in zip(fx[:-1], fx[1:]):
        _arch_between(k, root, (a + 0.21, y0), (b - 0.21, y0), 0.18 + ph + 0.12, "stone_red", "stone_pale")
    for a, b in zip(sy[:-1], sy[1:]):
        _arch_between(k, root, (x1, a + 0.21), (x1, b - 0.21), 0.18 + ph + 0.12, "stone_red", "stone_pale")
    tz = 0.18 + ph + 0.12 + 0.85 + 0.25
    k.box("terrace", (x1 - x0 + 0.5, y1 - y0 + 0.5, 0.25), (0, 0, tz), "stone_pale", parent=root, bevel=0.03)
    k.box("terrace_brick", (x1 - x0 + 0.55, y1 - y0 + 0.55, 0.12), (0, 0, tz - 0.18), "stone_red", parent=root,
          bevel=0.01)
    _rail_rect(k, root, x0 - 0.15, x1 + 0.15, y0 - 0.15, y1 + 0.15, tz + 0.12, mat="iron_forged", h=0.7)
    k.box("ceiling", (x1 - x0, y1 - y0, 0.1), (0, 0, tz - 0.2), "timber_tarred", parent=root, bevel=False)
    for i in range(7):                                            # ceiling beams seen through the arches
        k.box("beam", (0.16, y1 - y0, 0.2), (x0 + 0.4 + i * 0.85, 0, tz - 0.32), "timber_oak", parent=root,
              bevel=0.01)
    defender.emblem(k, root, (0.9, y0 - 0.28, tz - 0.55), (0, -1, 0), h=0.6)
    # the great athanor: banded round furnace through the terrace, brick dome, tall flue = chimney
    a = Vector((-1.6, 1.2, 0.18))
    r = 1.15
    z, i = 0.0, 0
    while z < tz + 1.6:
        bh = 0.45 if i % 2 == 0 else 0.16
        k.cylinder("athanor", r + (0 if i % 2 == 0 else -0.02), bh, a + Vector((0, 0, z)),
                   B[i % 2], segs=40, parent=root, bevel=0.01)
        z += bh
        i += 1
    top = a + Vector((0, 0, z))
    k.lathe("athanor_dome", [(0, r), (0.3, r * 0.9), (0.6, r * 0.6), (0.78, r * 0.25), (0.82, 0.0)], "stone_red",
            segs=40, loc=top, rot=(PI / 2, 0, 0), parent=root)
    fl = top + Vector((-0.2, 0.25, 0.5))
    _chimney(k, root, rnd, fl.x, fl.y, fl.z, 3.0, bands=B, cap="stone_pale", w=0.6)
    for ang in (-PI / 2, -0.25):                                  # fire mouths on the camera sides
        d = Vector((math.cos(ang), math.sin(ang), 0))
        m = a + d * (r + 0.02) + Vector((0, 0, 0.75))
        k.box("fire_mouth", (0.55, 0.12, 0.5), m, "ember", rot=(0, 0, ang + PI / 2), parent=root, bevel=0.03)
        _ball(k, root, m + d * 0.02, 0.16, "lamp_glow", subdiv=2)
        k.box("fire_door", (0.6, 0.05, 0.55), m + d * 0.1 + Vector((0, 0, 0.0)) + Vector((-d.y, d.x, 0)) * 0.55,
              "iron_forged", rot=(0, 0, ang + PI / 2 + 0.9), parent=root, bevel=0.01)
        k.box("fire_lintel", (0.8, 0.2, 0.14), m + d * 0.06 + Vector((0, 0, 0.35)), "iron_black",
              rot=(0, 0, ang + PI / 2), parent=root, bevel=0.01)
    _bellows(k, root, a + Vector((0.1, -r - 1.05, 0)), PI / 2)
    # under the arcade: benches, shelves, big alembics fed from the athanor
    _bench(k, root, (0.85, -1.85, 0.18), 0.0, w=1.7, rnd=rnd)
    _shelf(k, root, (0.6, 2.25, 0.18), PI, w=1.6, h=2.0, rnd=rnd)
    _shelf(k, root, (-2.7, -0.6, 0.18), PI / 2, w=1.3, h=2.0, rnd=rnd)
    tops = []
    for j, (y, liq) in enumerate(((-1.5, "bee_amber"), (-0.1, "bee_garnet"), (1.3, "bee_sun"))):
        tops.append(_alembic(k, root, (2.25, y, 0.18), 0.32, liquid=liq,
                             pipe_to=(2.25 - 0.5, y + 0.55, 0.18 + 0.75)))
    _pipe(k, root, [a + Vector((r * 0.7, -r * 0.7, tz - 0.9)), Vector((0.5, -0.3, tz - 0.5)),
                    Vector((2.0, -0.6, tz - 0.55)), tops[1] + Vector((0, 0, 0.3))], r=0.045)
    _pipe(k, root, [a + Vector((r * 0.9, 0.2, tz - 1.1)), Vector((1.0, 1.4, tz - 0.6)), tops[2] + Vector((0, 0, 0.3))],
          r=0.04)
    _pipe(k, root, [Vector((0.5, -0.3, tz - 0.5)), Vector((1.3, -1.6, tz - 0.55)), tops[0] + Vector((0, 0, 0.3))],
          r=0.035)
    _scales(k, root, (0.25, -1.75, 1.12))
    # in the yard in front: a cauldron on a fire, barrels and crates of ingredients
    _cauldron(k, root, (2.3, -3.35, 0.0), r=0.38, liquid="bee_sun")
    bd.barrel(k, root, (-2.1, -3.2, 0.0), r=0.27, mat="timber_oak")
    bd.barrel(k, root, (-1.55, -3.35, 0.0), r=0.24, mat="timber_oak")
    bd.crate(k, root, (-0.9, -3.3, 0.22), (0.5, 0.45, 0.44), 0.2, mat="timber_raw")
    for j in range(5):
        k.lathe("amphora", [(0, 0.0), (0, 0.06), (0.15, 0.17), (0.4, 0.15), (0.55, 0.06), (0.62, 0.05), (0.66, 0.07)],
                "clay", segs=16, loc=(x1 + 0.45, 1.2 + j * 0.3 - 0.6, 0.0), rot=(PI / 2, 0, 0), parent=root)
    # on the terrace: glass carboys and a condenser coil in a water tub
    for j in range(4):
        p = Vector((0.3 + j * 0.62, 1.7, tz + 0.12))
        k.cylinder("carboy_basket", 0.24, 0.3, p, "wicker", segs=16, parent=root)
        _flask(k, root, p + Vector((0, 0, 0.05)), 0.24, 0.62, glass="glass_green",
               liquid=("bee_amber", "bee_blue", "bee_garnet", "bee_sun")[j], fill=0.5, neck=0.05)
    tub = Vector((1.9, -1.2, tz + 0.12))
    k.cylinder("coil_tub", 0.42, 0.55, tub, "timber_oak", segs=24, parent=root)
    for zz in (0.1, 0.45):
        k.torus("tub_hoop", 0.425, 0.015, tub + Vector((0, 0, zz)), "iron_forged", parent=root, segs=24, tube_segs=4)
    k.cylinder("tub_water", 0.39, 0.02, tub + Vector((0, 0, 0.52)), "glass_blue", segs=24, parent=root, bevel=False)
    pts = [tub + Vector((0.3 * math.cos(t), 0.3 * math.sin(t), 1.3 - t * 0.05)) for t in [i * 0.4 for i in range(30)]]
    k.hose("coil", [top + Vector((0.6, -0.5, -0.2))] + pts, 0.022, "copper", parent=root)


# -- L7: Preslav glass hall with an orrery tower ------------------------------------------------------
def _l7(k, root, rnd):
    """White Preslav limestone: a glazed hall with a glass barrel vault full of glowing apparatus,
    a square study tower with the orrery on its roof and the chimney behind; copper tanks outside."""
    P = 0.45
    x0, x1, y0, y1 = -3.0, 2.9, -2.6, 2.6
    k.box("plinth", (x1 - x0, y1 - y0, P), (0, 0, P / 2), "stone_white", parent=root, bevel=0.03)
    _tiles_frieze(k, root, (x0, y0), (x1, y0), P / 2, (0, -1, 0))
    _tiles_frieze(k, root, (x1, y0), (x1, y1), P / 2, (1, 0, 0))
    for i in range(3):
        k.box("step", (1.6, 0.32, 0.15), (-1.7, y0 - 0.2 - 0.3 * i, P - 0.15 * (i + 1) + 0.075), "stone_white",
              parent=root, bevel=0.02)
    # glass hall (front-right)
    hx0, hy1 = -0.4, 1.0
    hh = 2.9
    fx = [hx0 + i * (x1 - 0.2 - hx0) / 4 for i in range(5)]
    sy = [y0 + 0.2 + i * (hy1 - y0 - 0.2) / 3 for i in range(4)]
    for x in fx:
        _pier(k, root, (x, y0 + 0.2, P), hh, mat="stone_white", w=0.36)
    for y in sy[1:]:
        _pier(k, root, (x1 - 0.2, y, P), hh, mat="stone_white", w=0.36)
    for a, b in zip(fx[:-1], fx[1:]):
        _glass_wall(k, root, (a + 0.18, y0 + 0.2), (b - 0.18, y0 + 0.2), P, hh, frame="iron_black", cols=3, rows=4)
    for a, b in zip(sy[:-1], sy[1:]):
        _glass_wall(k, root, (x1 - 0.2, a + 0.18), (x1 - 0.2, b - 0.18), P, hh, frame="iron_black", cols=3, rows=4)
    _glass_wall(k, root, (hx0, hy1), (x1 - 0.2, hy1), P, hh, cols=6)
    k.box("architrave", (x1 - 0.2 - hx0 + 0.4, 0.4, 0.3), ((x1 - 0.2 + hx0) / 2, y0 + 0.2, P + hh + 0.15),
          "stone_white", parent=root, bevel=0.02)
    k.box("architrave", (0.4, hy1 - y0 + 0.2, 0.3), (x1 - 0.2, (hy1 + y0) / 2 + 0.1, P + hh + 0.15), "stone_white",
          parent=root, bevel=0.02)
    _tiles_frieze(k, root, (hx0, y0 + 0.2), (x1 - 0.2, y0 + 0.2), P + hh + 0.15, (0, -1, 0))
    _tiles_frieze(k, root, (x1 - 0.2, y0 + 0.2), (x1 - 0.2, hy1), P + hh + 0.15, (1, 0, 0))
    vr = (hy1 - y0 - 0.2) / 2
    _vault(k, root, hx0, x1 - 0.2, (hy1 + y0 + 0.2) / 2, P + hh + 0.3, vr, rib_mat="iron_black")
    for xx in (hx0, x1 - 0.2):
        k.box("vault_end", (0.2, 2 * vr + 0.3, 0.2), (xx, (hy1 + y0 + 0.2) / 2, P + hh + 0.4), "stone_white",
              parent=root, bevel=0.02)
    # inside the hall: glowing columns, a copper boiler, shelves and a bench
    for j, (x, liq) in enumerate(((0.3, "bee_blue"), (1.1, "bee_sun"), (1.9, "bee_violet"))):
        _glass_column(k, root, (x, -0.2, P), 0.2, 2.0, liquid=liq, seed=j)
    _pipe(k, root, [(0.3, -0.2, P + 2.4), (0.3, -0.2, P + 2.65), (1.9, -0.2, P + 2.65), (1.9, -0.2, P + 2.4)], r=0.035)
    _tank(k, root, (0.0, -1.6, P), 0.38, 1.0, mat="copper")
    _bench(k, root, (1.5, -1.6, P), 0.0, w=1.5, rnd=rnd)
    _shelf(k, root, (1.3, 0.8, P), PI, w=1.8, h=2.0, rnd=rnd)
    # study tower (back-left) with the orrery terrace; chimney at its back-left corner
    tx0, tx1, ty0, ty1 = x0, hx0 + 0.1, -0.6, y1
    th = 4.8
    wins = ((0.7, P + 0.9), (1.9, P + 0.9), (0.7, P + 2.9), (1.9, P + 2.9))
    for p0, p1, sk in (((tx0, ty0), (tx1, ty0), tuple((s - 0.33, s + 0.33, za, za + 1.3) for s, za in wins)),
                       ((tx1, ty0), (tx1, ty1), ((1.3, 1.95, P + 0.9, P + 2.2), (1.3, 1.95, P + 2.9, P + 4.2))),
                       ((tx1, ty1), (tx0, ty1), ()), ((tx0, ty1), (tx0, ty0), ())):
        bd.masonry(k, root, p0, p1, P, th, 0.5, rnd, mat="stone_white", course=0.36, unit=(0.6, 1.1), rough=0.01,
                   skip=sk)
    k.box("tw_core", (tx1 - tx0 - 0.4, ty1 - ty0 - 0.4, th), ((tx0 + tx1) / 2, (ty0 + ty1) / 2, P + th / 2),
          "iron_black", parent=root, bevel=False)
    for s, za in wins:
        _arched_window(k, root, (tx0 + s, ty0 - 0.25, za + 0.5), bd.FRONT, 0.55, 1.0, "timber_red", "stone_red")
    for za in (P + 0.9, P + 2.9):
        _arched_window(k, root, (tx1 + 0.25, ty0 + 1.62, za + 0.5), bd.SIDE, 0.55, 1.0, "timber_red", "stone_red")
    _tiles_frieze(k, root, (tx0, ty0), (tx1, ty0), P + th - 0.25, (0, -1, 0))
    _tiles_frieze(k, root, (tx1, ty0), (tx1, ty1), P + th - 0.25, (1, 0, 0))
    tz = P + th
    k.box("tw_terrace", (tx1 - tx0 + 0.4, ty1 - ty0 + 0.4, 0.25), ((tx0 + tx1) / 2, (ty0 + ty1) / 2, tz + 0.12),
          "stone_white", parent=root, bevel=0.02)
    _rail_rect(k, root, tx0 - 0.15, tx1 + 0.15, ty0 - 0.15, ty1 + 0.15, tz + 0.25, mat="gold_trim", h=0.6)
    _orrery(k, root, ((tx0 + tx1) / 2 + 0.1, (ty0 + ty1) / 2 - 0.1, tz + 0.25), S=0.72)
    _chimney(k, root, rnd, tx0 + 0.4, ty1 - 0.4, tz - 0.3, 2.6, mat="stone_white", cap="gold_trim", w=0.55)
    defender.emblem(k, root, ((tx0 + tx1) / 2, ty0 - 0.3, P + 2.35), (0, -1, 0), h=0.6)
    bd.door(k, root, ((tx0 + tx1) / 2, ty0 - 0.25, P), bd.FRONT, 0.9, 1.9, mat="timber_red", strap="gold_trim")
    # outside: two copper tanks on the plinth feeding the hall; crates
    for j, y in enumerate((-2.0, -0.6)):
        t = _tank(k, root, (x1 + 0.75, y, 0.0), 0.36, 1.3, mat="copper")
        _pipe(k, root, [t - Vector((0, 0, 0.3)), Vector((x1 + 0.75, y, P + hh - 0.3)), Vector((x1 - 0.2, y + 0.1, P + hh - 0.3))],
              r=0.035)
    bd.crate(k, root, (x1 + 0.6, 1.2, 0.22), (0.5, 0.45, 0.44), 0.15, mat="timber_oak")
    bd.crate(k, root, (x1 + 0.65, 1.25, 0.66), (0.4, 0.4, 0.4), 0.4, mat="timber_oak")


# -- L8: rotunda of light: glass cupola, prism, spectrum screen --------------------------------------
def _l8(k, root, rnd):
    """Marble rotunda with tall glass bays and a brass-ribbed glass cupola; on the lantern a crystal prism
    splits a sun beam into a spectrum that falls on a gold screen in the yard, read by a spectroscope."""
    c0 = Vector((-0.3, 0.3, 0))
    for i, r in enumerate((3.0, 2.75, 2.5)):
        k.cylinder("step", r, 0.16, c0 + Vector((0, 0, 0.16 * i)), "stone_white", segs=64, parent=root)
    z0 = 0.48
    R, H = 2.1, 3.6
    k.cylinder("rot_glass", R - 0.05, H, c0 + Vector((0, 0, z0)), "glass_clear", segs=40, parent=root, bevel=False)
    for i in range(10):
        a = 2 * PI * i / 10
        d = Vector((math.cos(a), math.sin(a), 0))
        k.box("rot_pier", (0.42, 0.5, H), c0 + d * R + Vector((0, 0, z0 + H / 2)), "stone_white", rot=(0, 0, a),
              parent=root, bevel=0.02)
        k.box("rot_pier_gold", (0.46, 0.54, 0.1), c0 + d * R + Vector((0, 0, z0 + H - 0.4)), "gold_trim",
              rot=(0, 0, a), parent=root, bevel=0.005)
        for zz in (1.2, 2.4):                                     # glazing bars between the piers
            a2 = a + PI / 10
            k.torus("rot_bar", R - 0.03, 0.015, c0 + Vector((0, 0, z0 + zz)), "gold_trim", parent=root, segs=48,
                    tube_segs=4) if i == 0 else None
    k.cylinder("rot_entab", R + 0.3, 0.45, c0 + Vector((0, 0, z0 + H)), "stone_white", segs=48, parent=root)
    k.torus("rot_gold", R + 0.31, 0.05, c0 + Vector((0, 0, z0 + H + 0.05)), "gold_trim", parent=root, segs=48,
            tube_segs=6)
    k.torus("rot_gold", R + 0.31, 0.04, c0 + Vector((0, 0, z0 + H + 0.42)), "gold_trim", parent=root, segs=48,
            tube_segs=6)
    cz = c0 + Vector((0, 0, z0 + H + 0.45))
    dome = [(0, R + 0.1), (0.55, R * 0.97), (1.05, R * 0.82), (1.45, R * 0.58), (1.72, R * 0.3), (1.82, 0.0)]
    k.lathe("cupola", dome, "glass_clear", segs=48, loc=cz, rot=(PI / 2, 0, 0), parent=root)
    for i in range(16):
        a = 2 * PI * i / 16
        pts = [cz + Vector(((rr + 0.015) * math.cos(a), (rr + 0.015) * math.sin(a), y)) for y, rr in dome]
        k.hose("cupola_rib", pts, 0.03, "brass", parent=root)
    for y, rr in dome[1:-1]:
        k.torus("cupola_hoop", rr + 0.015, 0.02, cz + Vector((0, 0, y)), "brass", parent=root, segs=48, tube_segs=4)
    # inside: a lens bench and a glowing crystal table, seen through the glass
    k.cylinder("table", 0.7, 0.9, c0 + Vector((0, 0, z0)), "stone_white", segs=24, radius_top=0.6, parent=root)
    _octa(k, root, c0 + Vector((0, 0, z0 + 1.3)), 0.25, 0.4, "crystal", rot=(0, 0, 0.3))
    _ball(k, root, c0 + Vector((0, 0, z0 + 1.3)), 0.12, "bee_sun", subdiv=2)
    _glass_column(k, root, c0 + Vector((1.2, -0.8, z0)), 0.16, 2.2, liquid="bee_blue", seed=3)
    _glass_column(k, root, c0 + Vector((-0.9, -1.1, z0)), 0.16, 2.2, liquid="bee_garnet", seed=4)
    _shelf(k, root, c0 + Vector((-0.2, 1.6, z0)), PI, w=1.6, h=2.2, rnd=rnd)
    # lantern on the cupola carrying the prism in a gold armature
    lz = cz + Vector((0, 0, 1.75))
    k.cylinder("lantern", 0.45, 0.35, lz, "gold_trim", segs=24, parent=root)
    for i in range(3):
        a = 2 * PI * i / 3
        k.tube("prism_arm", lz + Vector((0.35 * math.cos(a), 0.35 * math.sin(a), 0.3)),
               lz + Vector((0.55 * math.cos(a), 0.55 * math.sin(a), 1.0)), 0.03, "gold_trim", parent=root, segs=8)
    p = lz + Vector((0, 0, 1.15))
    o = k.prism("prism", [(-0.55, -0.32), (0.55, -0.32), (0.0, 0.62)], 0.9, "crystal", parent=root)
    o.location = p
    o.rotation_euler = (0, 0, -0.9)
    k.torus("prism_ring", 0.62, 0.035, p + Vector((0, 0, -0.35)), "gold_trim", parent=root, segs=40, tube_segs=6)
    sun = p + Vector((-3.4, -0.4, 2.3))
    k.tube("beam_in", sun, p, 0.07, "lamp_glow", radius_end=0.06, parent=root, segs=12, bevel=False)
    # gold spectrum screen in the yard (front-right) on two marble piers, and a spectroscope reading it
    sc = Vector((2.75, -2.1, 0))
    yaw = math.atan2(-(p.y - sc.y), -(p.x - sc.x))
    tx = Vector((-math.sin(yaw), math.cos(yaw), 0))
    k.box("screen", (0.1, 2.0, 1.2), sc + Vector((0, 0, 1.35)), "gold_trim", rot=(0, 0, yaw), parent=root, bevel=0.02)
    k.box("screen_cap", (0.25, 2.2, 0.14), sc + Vector((0, 0, 2.02)), "stone_white", rot=(0, 0, yaw), parent=root,
          bevel=0.02)
    for s in (-1, 1):
        k.box("screen_pier", (0.28, 0.28, 2.1), sc + tx * s * 1.05 + Vector((0, 0, 1.05)), "stone_white",
              rot=(0, 0, yaw), parent=root, bevel=0.02)
    cols = ("bee_garnet", "bee_amber", "bee_sun", "bee_blue", "bee_violet")
    nrm = Vector((math.cos(yaw), math.sin(yaw), 0))
    for i, m in enumerate(cols):
        e = sc + tx * ((i - 2) * 0.36) + Vector((0, 0, 1.35)) + nrm * 0.07
        k.tube("spectrum", p + Vector((0.05, -0.05, -0.1)), e, 0.02, m, radius_end=0.08, parent=root, segs=10,
               bevel=False)
        k.box("spectrum_spot", (0.04, 0.34, 1.0), e, m, rot=(0, 0, yaw), parent=root, bevel=False)
    sp = sc + nrm * 1.0 - tx * 1.6
    for i in range(3):
        a = 2 * PI * i / 3
        k.tube("tripod", sp + Vector((0.3 * math.cos(a), 0.3 * math.sin(a), 0)), sp + Vector((0, 0, 1.1)), 0.02,
               "timber_varnish", parent=root, segs=6)
    k.tube("spectroscope", sp + Vector((0, 0, 1.15)) - nrm * 0.1, sp + Vector((0, 0, 1.25)) - nrm * 0.7, 0.06, "brass",
           parent=root, segs=12)
    k.cylinder("spectro_drum", 0.1, 0.12, sp + Vector((0, 0, 1.1)), "brass", segs=16, parent=root)
    # porch and door facing front; chimney at the back-left
    dpos = c0 + Vector((-0.4, -R - 0.28, z0))
    bd.door(k, root, dpos, bd.FRONT, 1.0, 2.2, mat="timber_varnish", strap="gold_trim")
    for s in (-1, 1):
        k.cylinder("porch_col", 0.12, 2.6, dpos + Vector((s * 0.75, -0.5, 0)), "stone_white", segs=16, parent=root)
    k.box("porch_roof", (1.9, 0.9, 0.22), dpos + Vector((0, -0.3, 2.7)), "stone_white", parent=root, bevel=0.02)
    k.prism("porch_ped", [(-0.95, 0), (0.95, 0), (0, 0.5)], 0.9, "stone_white", y=dpos.y - 0.3,
            parent=root).location = (dpos.x, 0, dpos.z + 2.81)
    defender.emblem(k, root, dpos + Vector((0, -0.78, 2.98)), (0, -1, 0), h=0.4)
    _chimney(k, root, rnd, -2.6, 2.4, 0.0, 6.0, mat="stone_white", cap="gold_trim", w=0.6)
    _pipe(k, root, [(-2.3, 2.1, 1.0), (-1.7, 1.6, 1.0), c0 + Vector((-R * 0.7, R * 0.7, 1.0))], r=0.05)


# -- L9: the sky institute: podium, glass drum, open tholos on top, elixir spheres --------------------
def _l9(k, root, rnd):
    """Grows out of L8: a marble podium with a lapis frieze carries a glazed drum (the L8 rotunda, now
    bigger and gilded); on its roof an open tholos round a lapis font; above it three glass spheres of
    elixir orbit a crystal, fed by violet magic from three glass-domed lantern turrets. The chimney is a
    tall marble flue tower at the back-left. Gilded apparatus stands on the podium terrace."""
    from .hq_top import magic_link, tag
    x0, x1, y0, y1 = -3.1, 3.0, -2.8, 2.8
    P = 0.9
    # podium with a lapis frieze, gold bands and a stair
    k.box("podium", (x1 - x0, y1 - y0, P), ((x0 + x1) / 2, 0, P / 2), "stone_white", parent=root, bevel=0.03)
    k.box("podium_base", (x1 - x0 + 0.2, y1 - y0 + 0.2, 0.2), ((x0 + x1) / 2, 0, 0.1), "stone_white", parent=root,
          bevel=0.02)
    _tiles_frieze(k, root, (x0, y0), (x1, y0), P * 0.55, (0, -1, 0), mats=("lapis", "gold_trim"))
    _tiles_frieze(k, root, (x1, y0), (x1, y1), P * 0.55, (1, 0, 0), mats=("lapis", "gold_trim"))
    k.box("podium_gold", (x1 - x0 + 0.06, y1 - y0 + 0.06, 0.08), ((x0 + x1) / 2, 0, P - 0.04), "gold_trim",
          parent=root, bevel=0.005)
    for i in range(5):
        k.box("stair", (1.8, 0.3, 0.18), (-0.3, y0 - 0.15 - 0.28 * i, P - 0.18 * (i + 1) + 0.09), "stone_white",
              parent=root, bevel=0.02)
    for s in (-1, 1):
        k.box("stair_cheek", (0.3, 1.5, P), (-0.3 + s * 1.05, y0 - 0.65, P / 2), "stone_white", parent=root,
              bevel=0.02)
        _ball(k, root, (-0.3 + s * 1.05, y0 - 1.25, P + 0.2), 0.16, "gold_trim")
    _rail_rect(k, root, x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, P, mat="gold_trim", h=0.55)
    # the glazed drum (L8 rotunda grown and gilded)
    c0 = Vector((-0.2, 0.25, P))
    R, H = 2.0, 3.0
    k.cylinder("drum_glass", R - 0.05, H, c0, "glass_clear", segs=40, parent=root, bevel=False)
    for i in range(12):
        a = 2 * PI * i / 12
        d = Vector((math.cos(a), math.sin(a), 0))
        k.box("drum_pier", (0.36, 0.45, H), c0 + d * R + Vector((0, 0, H / 2)), "stone_white", rot=(0, 0, a),
              parent=root, bevel=0.02)
        k.box("drum_pier_gold", (0.4, 0.49, 0.12), c0 + d * R + Vector((0, 0, H - 0.35)), "gold_trim", rot=(0, 0, a),
              parent=root, bevel=0.005)
        k.box("drum_pier_gold", (0.4, 0.49, 0.12), c0 + d * R + Vector((0, 0, 0.3)), "gold_trim", rot=(0, 0, a),
              parent=root, bevel=0.005)
    for zz in (1.0, 2.0):
        k.torus("drum_bar", R - 0.03, 0.018, c0 + Vector((0, 0, zz)), "gold_trim", parent=root, segs=48, tube_segs=4)
    ez = c0 + Vector((0, 0, H))
    _ring(k, root, ez, 0.0 + 0.01, R + 0.35, 0.45, "stone_white")
    _ring(k, root, ez + Vector((0, 0, 0.1)), R + 0.25, R + 0.36, 0.25, "lapis")
    for zz in (0.06, 0.42):
        k.torus("drum_ent_gold", R + 0.37, 0.035, ez + Vector((0, 0, zz)), "gold_trim", parent=root, segs=56,
                tube_segs=4)
    # inside the drum: shelves, a crystal table, a glowing column (seen through the glass)
    k.cylinder("table", 0.6, 0.9, c0, "stone_white", segs=24, radius_top=0.5, parent=root)
    _octa(k, root, c0 + Vector((0, 0, 1.3)), 0.22, 0.36, "crystal", rot=(0, 0, 0.3))
    _ball(k, root, c0 + Vector((0, 0, 1.3)), 0.1, "bee_violet", subdiv=2)
    _shelf(k, root, c0 + Vector((-0.2, 1.4, 0)), PI, w=1.5, h=2.2, rnd=rnd)
    _glass_column(k, root, c0 + Vector((1.1, -0.9, 0)), 0.15, 2.0, liquid="bee_sun", cap="gold_trim", seed=5)
    # the open tholos on the drum roof with the lapis font
    tz = ez + Vector((0, 0, 0.45))
    k.cylinder("tholos_floor", R + 0.1, 0.12, tz, "stone_white", segs=48, parent=root)
    tz = tz + Vector((0, 0, 0.12))
    Rt, Ht = 1.7, 2.2
    for i in range(10):
        a = 2 * PI * i / 10 + PI / 10
        p = tz + Vector((Rt * math.cos(a), Rt * math.sin(a), 0))
        k.cylinder("t_base", 0.2, 0.14, p, "gold_trim", segs=16, parent=root)
        k.cylinder("t_col", 0.13, Ht - 0.3, p + Vector((0, 0, 0.14)), "stone_white", segs=16, radius_top=0.11,
                   parent=root, smooth=False)
        k.lathe("t_cap", [(0, 0.11), (0.08, 0.16), (0.15, 0.22), (0.17, 0.22)], "gold_trim", segs=16,
                loc=p + Vector((0, 0, Ht - 0.17)), rot=(PI / 2, 0, 0), parent=root)
    te = tz + Vector((0, 0, Ht))
    _ring(k, root, te, Rt - 0.3, Rt + 0.3, 0.38, "stone_white")
    _ring(k, root, te + Vector((0, 0, 0.08)), Rt + 0.25, Rt + 0.31, 0.22, "lapis")
    for zz in (0.05, 0.35):
        k.torus("t_gold", Rt + 0.32, 0.03, te + Vector((0, 0, zz)), "gold_trim", parent=root, segs=48, tube_segs=4)
    for i in range(16):                                           # gold crown of short spires on the ring
        a = 2 * PI * i / 16
        p = te + Vector((Rt * math.cos(a), Rt * math.sin(a), 0.38))
        k.cylinder("crown_spire", 0.05, 0.35, p, "gold_trim", segs=6, radius_top=0.0, parent=root, smooth=False)
    k.lathe("font", [(0, 0.0), (0, 0.4), (0.2, 0.26), (0.45, 0.3), (0.62, 0.85), (0.7, 0.93), (0.7, 0.8),
                     (0.5, 0.0)], "lapis", segs=48, loc=tz, rot=(PI / 2, 0, 0), parent=root)
    k.torus("font_rim", 0.9, 0.04, tz + Vector((0, 0, 0.68)), "gold_trim", parent=root, segs=48, tube_segs=6)
    k.cylinder("font_pool", 0.82, 0.03, tz + Vector((0, 0, 0.62)), "magic_violet", segs=48, parent=root, bevel=False)
    # elixir spheres orbiting a crystal above the tholos
    hub = te + Vector((0, 0, 1.9))
    k.torus("orbit", 1.55, 0.045, hub, "gold_trim", rot=(0.3, 0.15, 0), parent=root, segs=64, tube_segs=6)
    k.torus("orbit", 1.3, 0.035, hub + Vector((0, 0, 0.25)), "gold_trim", rot=(-0.4, 0.2, 0.6), parent=root,
            segs=64, tube_segs=6)
    spheres = []
    for i, liq in enumerate(("bee_amber", "bee_blue", "bee_violet")):
        a = 2 * PI * i / 3 + 1.3
        s = hub + Vector((1.55 * math.cos(a), 1.55 * math.sin(a) * math.cos(0.3), 0.45 * math.sin(a) + 0.1 * i))
        _ball(k, root, s, 0.45, "glass_clear", subdiv=3)
        _ball(k, root, s - Vector((0, 0, 0.08)), 0.36, liq, subdiv=3)
        k.torus("sphere_band", 0.46, 0.03, s, "gold_trim", rot=(PI / 2, 0, a), parent=root, segs=32, tube_segs=4)
        magic_link(k, root, tz + Vector((0.6 * math.cos(a), 0.6 * math.sin(a), 0.7)), s - Vector((0, 0, 0.45)),
                   seed=60 + i, turns=1.2, group=f"l9s{i}")
        spheres.append(s)
    _octa(k, root, hub + Vector((0, 0, 0.15)), 0.38, 0.65, "crystal_violet", rot=(0, 0, 0.3))
    for i in range(14):
        a = 2 * PI * i / 14
        _ball(k, root, hub + Vector((0.75 * math.cos(a), 0.75 * math.sin(a), -0.5 + 0.2 * math.sin(2 * a))), 0.03,
              "magic_violet", subdiv=1)
    # three glass-domed lantern turrets on the podium corners, each sending magic up to a sphere
    for j, (tx, ty) in enumerate(((x1 - 0.55, y0 + 0.55), (x1 - 0.55, y1 - 0.55), (x0 + 0.55, y0 + 0.55))):
        b = Vector((tx, ty, P))
        k.cylinder("turret", 0.45, 2.4, b, "stone_white", segs=24, parent=root)
        for zz in (0.5, 1.6):
            k.torus("turret_band", 0.46, 0.035, b + Vector((0, 0, zz)), "gold_trim", parent=root, segs=24, tube_segs=4)
        k.box("turret_slit", (0.1, 0.05, 0.6), b + Vector((0.3, -0.34, 1.05)), "iron_black", rot=(0, 0, 0.7),
              parent=root, bevel=False)
        k.cylinder("turret_cornice", 0.55, 0.14, b + Vector((0, 0, 2.4)), "stone_white", segs=24, parent=root)
        dz = b + Vector((0, 0, 2.54))
        k.lathe("turret_dome", [(0, 0.45), (0.2, 0.42), (0.38, 0.3), (0.5, 0.12), (0.53, 0.0)], "glass_clear",
                segs=24, loc=dz, rot=(PI / 2, 0, 0), parent=root)
        for i in range(8):
            a = 2 * PI * i / 8
            pts = [dz + Vector(((r + 0.01) * math.cos(a), (r + 0.01) * math.sin(a), y)) for y, r in
                   ((0, 0.45), (0.2, 0.42), (0.38, 0.3), (0.5, 0.12), (0.53, 0.0))]
            k.hose("turret_rib", pts, 0.015, "gold_trim", parent=root)
        _ball(k, root, dz + Vector((0, 0, 0.2)), 0.16, ("bee_amber", "bee_blue", "bee_violet")[j], subdiv=2)
        k.cylinder("turret_finial", 0.04, 0.3, dz + Vector((0, 0, 0.53)), "gold_trim", segs=8, parent=root)
        tip = dz + Vector((0, 0, 0.9))
        tag(_ball(k, root, tip, 0.06, "magic_violet", subdiv=1), f"l9t{j}")
        magic_link(k, root, tip, spheres[j] + (tip - spheres[j]).normalized() * 0.45, seed=80 + j, turns=1.0,
                   group=f"l9t{j}")
    # the chimney: a tall marble flue tower at the back-left with an athanor at its foot
    fc = Vector((x0 + 0.65, y1 - 0.65, P))
    k.box("flue_base", (1.2, 1.2, 1.4), fc + Vector((0, 0, 0.7)), "stone_white", parent=root, bevel=0.03)
    k.box("flue_band", (1.26, 1.26, 0.1), fc + Vector((0, 0, 1.4)), "gold_trim", parent=root, bevel=0.005)
    k.box("athanor_mouth", (0.45, 0.08, 0.35), fc + Vector((0.2, -0.62, 0.45)), "ember", parent=root, bevel=0.02)
    _ball(k, root, fc + Vector((0.2, -0.64, 0.45)), 0.11, "lamp_glow", subdiv=2)
    _chimney(k, root, rnd, fc.x, fc.y, P + 1.4, 6.2, mat="stone_white", cap="gold_trim", w=0.65)
    _pipe(k, root, [fc + Vector((0.6, -0.2, 1.0)), c0 + Vector((-1.4, 1.2, 1.1)), c0 + Vector((-R * 0.72, R * 0.6, 1.1))],
          r=0.05, mat="gold_trim")
    # gilded apparatus on the podium terrace
    _glass_column(k, root, (x1 - 0.55, -0.55, P), 0.18, 2.1, liquid="bee_garnet", cap="gold_trim", seed=7)
    _glass_column(k, root, (x1 - 0.55, 0.65, P), 0.18, 2.1, liquid="bee_blue", cap="gold_trim", seed=8)
    _pipe(k, root, [(x1 - 0.55, -0.55, P + 2.4), (x1 - 0.55, 0.05, P + 2.75), (x1 - 0.55, 0.65, P + 2.4)], r=0.03,
          mat="gold_trim")
    _pipe(k, root, [(x1 - 0.55, 0.05, P + 2.75), c0 + Vector((R + 0.2, -0.1, 2.6))], r=0.03, mat="gold_trim")
    for j, (x, liq) in enumerate(((0.85, "bee_sun"), (-1.55, "bee_amber"))):
        _alembic(k, root, (x, y0 + 0.75, P), 0.26, liquid=liq, pipe_to=(x + (0.6 if j == 0 else 0.55), y0 + 1.35, P + 1.4))
    _tank(k, root, (1.75, y0 + 0.85, P), 0.3, 0.9, mat="gold_trim")
    defender.emblem(k, root, (-0.3, y0 - 0.02, P * 0.55), (0, -1, 0), h=0.5)
