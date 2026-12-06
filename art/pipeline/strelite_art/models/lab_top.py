"""Laboratory levels 10-11, direction B „Царски град“ continued (2026-12-01).

The lab must read as a LABORATORY (user 2026-11-28): glass vessels, furnaces, condensers, benches,
shelves of reagents. Lab 9 („небесен институт“) was approved only after it got much richer, so 10
and 11 grow from it and clearly surpass it. The chimney stays at the back-left corner.

  10 „Голямото дело“ (the Great Work): a marble acropolis with a stair; in its middle a tall gilded
     athanor (tower furnace, fire ports glowing at its foot) carries a sand bath and the giant
     philosopher's egg (vas hermeticum), a glass ovoid ~2.3 m tall with the work in its colours
     (black at the bottom, white, gold, red at the top) and a crystal forming inside; two glass
     serpentine condensers spiral down from its neck into receivers; pelicans and retorts on
     benches; a glazed gallery of glowing columns along the back; marble flue tower back-left.
  11 „Философският камък“ (the Philosopher's Stone): two terraces; a five-stage glass
     distillation column (one colour of the work per stage, gold trays and flanges) rises from an
     athanor; on top the red stone floats in a gold gyroscope of three rings; three glazed
     pavilions with gilded vaults stand on the corners and feed the column through gold pipes; the
     flue tower is now the fourth corner.

Glowing ribbons carry a glow group (hq_top.ribbon), so a damage state removes them whole.
"""
import math

from mathutils import Matrix, Vector

from . import building as bd
from . import defender
from .hq_hi import _ball, _octa
from .hq_top import podium, rail, ribbon, tag
from .lab_hi import (_alembic, _bench, _chimney, _flask, _glass_column, _pipe, _retort, _ring, _shelf, _tank)

PI = math.pi
WORK = ("obsidian", "enamel_white", "bee_sun", "bee_garnet")      # nigredo, albedo, citrinitas, rubedo


def _egg(k, root, base, R, H, group="egg"):
    """The philosopher's egg (vas hermeticum): a tall glass ovoid raised on a gold tripod over the sand
    bath, a flame under it; inside, the work in layers (black, white, gold) with the red stone forming as
    a glowing crystal above them; gold meridian straps outline the egg; a hermetic seal on the neck.
    Returns the neck top."""
    b = Vector(base)
    for i in range(3):                                            # tripod over the bath, a flame under the egg
        a = 2 * PI * i / 3 + 0.3
        k.tube("egg_leg", b + Vector((R * 0.85 * math.cos(a), R * 0.85 * math.sin(a), 0)),
               b + Vector((R * 0.5 * math.cos(a), R * 0.5 * math.sin(a), 0.62)), 0.04, "gold_trim", parent=root,
               segs=8)
    k.torus("egg_ring", R * 0.5, 0.04, b + Vector((0, 0, 0.62)), "gold_trim", parent=root, segs=32, tube_segs=6)
    _ball(k, root, b + Vector((0, 0, 0.2)), 0.16, "ember", subdiv=2)
    _ball(k, root, b + Vector((0, 0, 0.3)), 0.09, "lamp_glow", subdiv=2)
    b = b + Vector((0, 0, 0.5))
    yc = 0.4 * H                                                  # widest point: an egg, blunt end down
    prof = []
    for i in range(29):
        y = H * i / 28
        e = (y - yc) / (yc if y < yc else H - yc)
        prof.append((y, R * math.sqrt(max(0.0, 1 - e * e)) ** 0.95))
    prof[-1] = (H, R * 0.11)
    prof.append((H + 0.35, R * 0.11))
    prof.append((H + 0.35, 0.0))
    k.lathe("egg", prof, "glass_clear", segs=48, loc=b, rot=(PI / 2, 0, 0), parent=root)
    z = 0.05
    for m, f in (("obsidian", 0.1), ("enamel_white", 0.08), ("bee_amber", 0.17)):   # nigredo, albedo, citrinitas
        hh = H * f
        pr = [(y - z, max(r - 0.05, 0.0)) for y, r in prof if z <= y <= z + hh]
        if len(pr) >= 2:
            pr = [(0.0, 0.0)] + pr + [(pr[-1][0], 0.0)]
            k.lathe("egg_work", pr, m, segs=40, loc=b + Vector((0, 0, z)), rot=(PI / 2, 0, 0), parent=root)
        z += hh
    sc = b + Vector((0, 0, H * 0.6))                              # rubedo: the red stone forming
    _octa(k, root, sc, R * 0.2, R * 0.32, "garnet", rot=(0, 0, 0.4))
    _ball(k, root, sc, R * 0.1, "bee_garnet", subdiv=2)
    nz = b + Vector((0, 0, H + 0.05))
    k.cylinder("egg_seal", R * 0.2, 0.2, nz, "gold_trim", segs=24, parent=root)
    k.lathe("egg_seal_cap", [(0, R * 0.22), (0.1, R * 0.24), (0.25, R * 0.12), (0.32, 0.0)], "gold_trim", segs=24,
            loc=nz + Vector((0, 0, 0.2)), rot=(PI / 2, 0, 0), parent=root)
    for i in range(6):                                            # gold meridians outline the egg
        a = 2 * PI * i / 6 + PI / 6
        pts = [b + Vector(((r + 0.02) * math.cos(a), (r + 0.02) * math.sin(a), y)) for y, r in prof[1:-2]]
        k.hose("egg_strap", pts, 0.028, "gold_trim", parent=root)
    k.torus("egg_belt", R * 1.01, 0.04, b + Vector((0, 0, yc)), "gold_trim", parent=root, segs=48, tube_segs=6)
    return nz + Vector((0, 0, 0.5))


def _serpentine(k, root, top, bottom, r, turns, rt=0.05, mat="glass_clear", liquid="bee_sun", phase=0.0):
    """Glass spiral condenser from top to bottom round a vertical axis, with a glowing thread inside."""
    top, bottom = Vector(top), Vector(bottom)
    n = int(24 * turns)
    pts = []
    for i in range(n + 1):
        t = i / n
        a = phase + 2 * PI * turns * t
        c = top.lerp(bottom, t)
        pts.append(c + Vector((r * math.cos(a), r * math.sin(a), 0)))
    k.hose("serpentine", pts, rt, mat, parent=root)
    k.hose("serpentine_liquid", pts, rt * 0.45, liquid, parent=root)
    return pts[0], pts[-1]


def _pelican(k, root, base, r, liquid="bee_garnet"):
    """Pelican: a round flask whose two arms curve out of the neck and back into the belly."""
    b = Vector(base)
    top = _flask(k, root, b, r, r * 2.6, glass="glass_clear", liquid=liquid, fill=0.5, neck=r * 0.22)
    c = b + Vector((0, 0, r * 1.0))
    for s in (-1, 1):
        d = Vector((s, 0, 0))
        k.hose("pelican_arm", [top - Vector((0, 0, r * 0.25)), top - Vector((0, 0, r * 0.05)) + d * r * 0.7,
                               c + d * r * 1.25 + Vector((0, 0, r * 0.4)), c + d * r * 0.92], r * 0.1, "glass_clear",
               parent=root)


def _athanor(k, root, c, R, H, mat="stone_white"):
    """Tower furnace: a marble drum in gold bands, fire ports glowing at the foot, a domed gold head."""
    c = Vector(c)
    k.cylinder("ath_base", R + 0.2, 0.3, c, mat, segs=32, parent=root, bevel=0.02)
    k.cylinder("ath", R, H, c + Vector((0, 0, 0.3)), mat, segs=32, parent=root, bevel=0.01)
    for zz in (0.75, H * 0.55, H - 0.1):
        k.torus("ath_band", R + 0.02, 0.05, c + Vector((0, 0, 0.3 + zz)), "gold_trim", parent=root, segs=40,
                tube_segs=6)
    for i in range(4):                                            # fire ports with their doors open
        a = -PI / 4 + 2 * PI * i / 4
        d = Vector((math.cos(a), math.sin(a), 0))
        p = c + d * (R - 0.02) + Vector((0, 0, 0.75))
        k.box("ath_port", (0.08, 0.45, 0.38), p, "ember", rot=(0, 0, a), parent=root, bevel=0.01)
        k.box("ath_port_frame", (0.06, 0.56, 0.5), p + d * 0.02, "gold_trim", rot=(0, 0, a), parent=root,
              bevel=0.01).scale = (1, 1, 1)
        k.box("ath_door", (0.04, 0.3, 0.44), p + d * 0.12 + Vector((-d.y, d.x, 0)) * 0.34, "iron_black",
              rot=(0, 0, a + 0.9), parent=root, bevel=0.005)
        _ball(k, root, p + d * 0.06, 0.09, "lamp_glow", subdiv=2)
    for i in range(8):                                            # vent holes round the head
        a = 2 * PI * i / 8
        k.box("ath_vent", (0.06, 0.12, 0.2), c + Vector(((R) * math.cos(a), (R) * math.sin(a), 0.3 + H * 0.8)),
              "iron_black", rot=(0, 0, a), parent=root, bevel=False)
    top = c + Vector((0, 0, 0.3 + H))
    k.cylinder("ath_bath", R + 0.15, 0.32, top, "gold_trim", segs=40, parent=root, radius_top=R + 0.3)
    k.cylinder("ath_sand", R + 0.22, 0.04, top + Vector((0, 0, 0.29)), "dirt_fill", segs=40, parent=root, bevel=False)
    return top + Vector((0, 0, 0.3))


def _gallery(k, root, x0, x1, y0, y1, z0, H, rnd):
    """Glazed gallery with a gilded glass vault (along X) and glowing columns inside."""
    from .lab_hi import _glass_wall, _vault
    k.box("gal_floor", (x1 - x0, y1 - y0, 0.12), ((x0 + x1) / 2, (y0 + y1) / 2, z0 + 0.06), "stone_white",
          parent=root, bevel=0.01)
    k.box("gal_back", (x1 - x0, 0.35, H), ((x0 + x1) / 2, y1 - 0.17, z0 + H / 2), "stone_white", parent=root,
          bevel=0.02)
    for p0, p1 in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1))):
        _glass_wall(k, root, p0, p1, z0 + 0.12, H - 0.12, frame="gold_trim", cols=5, rows=3)
    for x in (x0, x1):
        k.box("gal_pier", (0.3, 0.3, H + 0.1), (x, y0, z0 + H / 2), "stone_white", parent=root, bevel=0.02)
    k.box("gal_pier", (0.3, 0.3, H + 0.1), (x1, y1, z0 + H / 2), "stone_white", parent=root, bevel=0.02)
    k.box("gal_ent", (x1 - x0 + 0.3, y1 - y0 + 0.3, 0.22), ((x0 + x1) / 2, (y0 + y1) / 2, z0 + H + 0.11), "stone_white",
          parent=root, bevel=0.02)
    k.box("gal_ent_gold", (x1 - x0 + 0.34, y1 - y0 + 0.34, 0.06), ((x0 + x1) / 2, (y0 + y1) / 2, z0 + H + 0.2),
          "gold_trim", parent=root, bevel=0.004)
    _vault(k, root, x0, x1, (y0 + y1) / 2, z0 + H + 0.22, (y1 - y0) / 2 - 0.05, ribs=max(3, int((x1 - x0) / 0.9)),
           rib_mat="gold_trim")
    for i, liq in enumerate(("bee_blue", "bee_sun", "bee_garnet", "bee_violet", "bee_amber")):
        x = x0 + 0.5 + i * (x1 - x0 - 1.0) / 4
        _glass_column(k, root, (x, (y0 + y1) / 2 + 0.15, z0 + 0.12), 0.16, H - 0.6, liquid=liq, cap="gold_trim",
                      seed=30 + i)


def l10(k, root, rnd):
    x0, x1, y0, y1 = -3.5, 3.5, -3.6, 3.4
    P = 1.1
    gx = -0.6
    podium(k, root, rnd, x0, x1, y0, y1, P, gx, 1.9)
    rail(k, root, [(gx + 0.95, y0 + 0.12), (x1 - 0.12, y0 + 0.12), (x1 - 0.12, y1 - 0.12)], P, h=0.5)
    rail(k, root, [(gx - 0.95, y0 + 0.12), (x0 + 0.12, y0 + 0.12)], P, h=0.5)
    # the glazed gallery along the back
    _gallery(k, root, x0 + 1.5, x1 - 0.2, y1 - 1.9, y1 - 0.2, P, 2.7, rnd)
    # the marble flue tower at the back-left with the athanor's flue
    fc = Vector((x0 + 0.7, y1 - 1.6, P))
    k.box("flue_base", (1.3, 1.3, 1.6), fc + Vector((0, 0, 0.8)), "stone_white", parent=root, bevel=0.03)
    k.box("flue_band", (1.36, 1.36, 0.1), fc + Vector((0, 0, 1.6)), "gold_trim", parent=root, bevel=0.005)
    _chimney(k, root, rnd, fc.x, fc.y, P + 1.6, 8.0, mat="stone_white", cap="gold_trim", w=0.72)
    # the great athanor and the philosopher's egg (L10 machine)
    ac = Vector((0.15, -0.1, P))
    bath = _athanor(k, root, ac, 1.2, 2.4)
    neck = _egg(k, root, bath - Vector((0, 0, 0.12)), 1.05, 3.1)
    _pipe(k, root, [ac + Vector((-0.9, 0.85, 2.6)), ac + Vector((-2.2, 2.0, 3.0)), fc + Vector((0.4, -0.45, 1.3))],
          r=0.08, mat="gold_trim")
    # two serpentine condensers from the neck down into receivers on gold stands
    for s, (rx, ry), liq in ((1, (2.45, -1.35), "bee_sun"), (-1, (-1.75, -1.45), "bee_garnet")):
        rc = Vector((rx, ry, P))
        k.cylinder("recv_stand", 0.45, 0.6, rc, "gold_trim", segs=24, parent=root, radius_top=0.35)
        _flask(k, root, rc + Vector((0, 0, 0.6)), 0.38, 1.0, glass="glass_clear", liquid=liq, fill=0.6, neck=0.08)
        top = rc + Vector((0, 0, 4.4))
        a, b_ = _serpentine(k, root, top, rc + Vector((0, 0, 1.75)), 0.36, 3.2, liquid=liq, phase=s)
        for i in range(3):                                        # gold stand for the coil
            ang = 2 * PI * i / 3
            k.tube("coil_rod", rc + Vector((0.5 * math.cos(ang), 0.5 * math.sin(ang), 0.55)),
                   top + Vector((0.5 * math.cos(ang), 0.5 * math.sin(ang), 0.1)), 0.018, "gold_trim", parent=root,
                   segs=6, bevel=False)
        k.torus("coil_ring", 0.5, 0.02, top + Vector((0, 0, 0.1)), "gold_trim", parent=root, segs=24, tube_segs=4)
        k.hose("egg_arm", [neck - Vector((0, 0, 0.3)), neck + (a - neck) * 0.5 + Vector((0, 0, 0.35)), a],
               0.05, "glass_clear", parent=root)
        k.hose("egg_arm_liquid", [neck - Vector((0, 0, 0.3)), neck + (a - neck) * 0.5 + Vector((0, 0, 0.35)), a],
               0.022, liq, parent=root)
        k.hose("recv_in", [b_, rc + Vector((0, 0, 1.6))], 0.05, "glass_clear", parent=root)
    # front terrace: a bench of pelicans and retorts, alembics, a tank
    _bench(k, root, (1.75, y0 + 0.85, P), 0.0, w=1.6, d=0.55, items=False, rnd=rnd)
    for i, liq in enumerate(("bee_garnet", "bee_sun")):
        _pelican(k, root, (1.35 + i * 0.75, y0 + 0.85, P + 0.94), 0.2, liquid=liq)
    _retort(k, root, (x1 - 0.55, -0.3, P), 0.26, 2.4)
    _alembic(k, root, (x1 - 0.55, 0.75, P), 0.3, liquid="bee_amber")
    _tank(k, root, (x0 + 0.65, y0 + 1.1, P), 0.3, 0.9, mat="gold_trim")
    _shelf(k, root, (x0 + 0.5, 0.4, P), -PI / 2, w=1.6, h=2.0, rnd=rnd)
    defender.emblem(k, root, (gx - 1.6, y0 - 0.02, P * 0.55), (0, -1, 0), h=0.5)
    defender.emblem(k, root, (x1 + 0.02, 0.4, P * 0.55), (1, 0, 0), h=0.5)


def _pavilion(k, root, c, w, d, H, rnd, liquid, yaw=0.0):
    """A small glazed pavilion with a gilded glass cupola and apparatus inside."""
    from .lab_hi import _glass_wall
    c = Vector(c)
    x0, x1, y0, y1 = c.x - w / 2, c.x + w / 2, c.y - d / 2, c.y + d / 2
    k.box("pav_floor", (w + 0.2, d + 0.2, 0.15), (c.x, c.y, c.z + 0.075), "stone_white", parent=root, bevel=0.02)
    z = c.z + 0.15
    for p0, p1 in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        _glass_wall(k, root, p0, p1, z, H, frame="gold_trim", cols=3, rows=3)
    for xx, yy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        k.box("pav_pier", (0.22, 0.22, H + 0.1), (xx, yy, z + H / 2), "stone_white", parent=root, bevel=0.015)
        _ball(k, root, (xx, yy, z + H + 0.6), 0.09, "gold_trim")
        k.cylinder("pav_pin", 0.035, 0.45, (xx, yy, z + H + 0.1), "gold_trim", segs=8, parent=root)
    k.box("pav_ent", (w + 0.3, d + 0.3, 0.2), (c.x, c.y, z + H + 0.1), "stone_white", parent=root, bevel=0.02)
    k.box("pav_ent_gold", (w + 0.34, d + 0.34, 0.05), (c.x, c.y, z + H + 0.18), "gold_trim", parent=root, bevel=0.004)
    cz = Vector((c.x, c.y, z + H + 0.2))
    r = min(w, d) * 0.46
    prof = [(0, r), (r * 0.35, r * 0.93), (r * 0.65, r * 0.7), (r * 0.88, r * 0.36), (r * 0.98, 0.0)]
    k.lathe("pav_cupola", prof, "glass_clear", segs=32, loc=cz, rot=(PI / 2, 0, 0), parent=root)
    for i in range(8):
        a = 2 * PI * i / 8
        k.hose("pav_rib", [cz + Vector(((rr + 0.01) * math.cos(a), (rr + 0.01) * math.sin(a), y)) for y, rr in prof],
               0.02, "gold_trim", parent=root)
    k.cylinder("pav_finial", 0.05, 0.35, cz + Vector((0, 0, r * 0.98)), "gold_trim", segs=8, parent=root)
    _glass_column(k, root, (c.x, c.y, z), 0.18, H * 0.8, liquid=liquid, cap="gold_trim", seed=int(abs(c.x) * 10))
    _ball(k, root, cz + Vector((0, 0, r * 0.4)), 0.2, liquid, subdiv=2)
    return cz + Vector((0, 0, r * 0.4))


def _gyroscope(k, root, c, R, group="stone"):
    """Three gold rings at right angles round the floating red stone."""
    c = Vector(c)
    for rot, rr in (((0.0, 0.0, 0.0), R), ((PI / 2, 0.0, 0.5), R * 0.9), ((0.4, PI / 2, 0.0), R * 0.8)):
        k.torus("gyro_ring", rr, 0.05, c, "gold_trim", rot=rot, parent=root, segs=64, tube_segs=8)
        k.torus("gyro_ring_in", rr - 0.06, 0.018, c, "lapis", rot=rot, parent=root, segs=64, tube_segs=4)
    for s in (-1, 1):
        _ball(k, root, c + Vector((s * R, 0, 0)), 0.07, "gold_trim")
    _octa(k, root, c, R * 0.36, R * 0.5, "garnet", rot=(0.2, 0.1, 0.5))
    _octa(k, root, c, R * 0.26, R * 0.36, "bee_garnet", rot=(0.2, 0.1, 1.2))
    return c


def l11(k, root, rnd):
    x0, x1, y0, y1 = -3.6, 3.6, -3.7, 3.5
    gx = -0.2
    P1 = 0.85
    podium(k, root, rnd, x0, x1, y0, y1, P1, gx, 2.1)
    P2 = 0.75
    ix0, ix1, iy0, iy1 = -2.9, 2.9, -2.6, 2.8
    podium(k, root, rnd, ix0, ix1, iy0, iy1, P2, gx, 1.8, z0=P1, frieze=False)
    rail(k, root, [(x0 + 0.12, y0 + 1.2), (x0 + 0.12, y1 - 0.12), (x1 - 0.12, y1 - 0.12), (x1 - 0.12, y0 + 1.2)],
         P1, h=0.5)
    P = P1 + P2
    # flue tower at the back-left corner (the lab's chimney)
    fc = Vector((ix0 + 0.75, iy1 - 1.7, P))
    k.box("flue_base", (1.4, 1.4, 2.2), fc + Vector((0, 0, 1.1)), "stone_white", parent=root, bevel=0.03)
    for zz in (0.9, 2.2):
        k.box("flue_band", (1.46, 1.46, 0.1), fc + Vector((0, 0, zz)), "gold_trim", parent=root, bevel=0.005)
    _chimney(k, root, rnd, fc.x, fc.y, P + 2.2, 6.6, mat="stone_white", cap="gold_trim", w=0.8)
    # three glazed pavilions on the other corners
    pav = []
    for (px, py), liq in (((ix1 - 0.95, iy0 + 0.95), "bee_sun"), ((ix1 - 0.95, iy1 - 0.95), "bee_blue"),
                          ((ix0 + 0.95, iy0 + 0.95), "bee_violet")):
        pav.append(_pavilion(k, root, (px, py, P), 1.55, 1.55, 2.2, rnd, liq))
    # the athanor and the five-stage glass distillation column (L11 machine)
    ac = Vector((-0.1, 0.25, P))
    top = _athanor(k, root, ac, 1.05, 1.8)
    R = 0.72
    z = top - Vector((0, 0, 0.1))
    stages = ("obsidian", "enamel_white", "bee_sun", "bee_amber", "bee_garnet")
    for i, liq in enumerate(stages):
        sh = 1.05
        k.cylinder("dc_flange", R + 0.14, 0.14, z, "gold_trim", segs=40, parent=root)
        for j in range(8):
            a = 2 * PI * j / 8
            _ball(k, root, z + Vector(((R + 0.12) * math.cos(a), (R + 0.12) * math.sin(a), 0.07)), 0.035, "gold_trim",
                  subdiv=1)
        k.cylinder("dc_glass", R, sh, z + Vector((0, 0, 0.14)), "glass_clear", segs=40, parent=root, bevel=False)
        k.cylinder("dc_liquid", R - 0.04, sh * 0.55, z + Vector((0, 0, 0.16)), liq, segs=32, parent=root, bevel=False)
        for b in range(6):                                        # bubbles rising through the stage
            a = 2 * PI * b / 6 + i
            _ball(k, root, z + Vector((0.4 * R * math.cos(a), 0.4 * R * math.sin(a), 0.2 + sh * 0.55 + 0.08 * (b % 3))),
                  0.03, "glass_clear", subdiv=1)
        k.cylinder("dc_cap", 0.12, 0.25, z + Vector((0, 0, 0.14 + sh * 0.55)), "gold_trim", segs=12, parent=root)
        for j in range(4):
            a = 2 * PI * j / 4 + PI / 4
            k.tube("dc_rod", z + Vector(((R + 0.1) * math.cos(a), (R + 0.1) * math.sin(a), 0.14)),
                   z + Vector(((R + 0.1) * math.cos(a), (R + 0.1) * math.sin(a), 0.14 + sh)), 0.02, "gold_trim",
                   parent=root, segs=6, bevel=False)
        z = z + Vector((0, 0, 0.14 + sh))
        R *= 0.93
    k.cylinder("dc_flange", R + 0.18, 0.18, z, "gold_trim", segs=40, parent=root)
    k.lathe("dc_head", [(0, R + 0.1), (0.25, R * 0.9), (0.5, R * 0.45), (0.65, 0.12), (0.9, 0.1), (0.9, 0.0)],
            "gold_trim", segs=40, loc=z + Vector((0, 0, 0.18)), rot=(PI / 2, 0, 0), parent=root)
    head = z + Vector((0, 0, 1.1))
    # the philosopher's stone floating in its gyroscope over the column
    sc = head + Vector((0, 0, 1.6))
    _gyroscope(k, root, sc, 1.25)
    _ball(k, root, sc, 0.22, "bee_garnet", subdiv=2)
    for i in range(4):                                            # the stone's red light falls on the head
        a = 2 * PI * i / 4 + 0.3
        ribbon(k, root, head + Vector((0.25 * math.cos(a), 0.25 * math.sin(a), -0.05)),
               sc + Vector((0.25 * math.cos(a + 1.0), 0.25 * math.sin(a + 1.0), -0.2)), mat="bee_garnet",
               seed=200 + i, turns=1.1, w=1.6, group="stone", lift=0.35)
    # gold feed pipes from the pavilions into the stages; glowing threads of their colours run up
    for i, p in enumerate(pav):
        d = (p - ac)
        d.z = 0
        d.normalize()
        entry = ac + d * 0.85 + Vector((0, 0, 1.4 + 0.75 + 1.2 * (i + 1)))
        _pipe(k, root, [p + Vector((0, 0, -0.1)) - d * 0.0, p + Vector((0, 0, 0.6)) - d * 0.6, entry], r=0.06,
              mat="gold_trim")
    # front: lecterns, a bench of pelicans, a tank and a retort
    _bench(k, root, (1.6, iy0 + 0.75 - 1.0, P1), 0.0, w=1.4, d=0.5, items=False, rnd=rnd)
    for i, liq in enumerate(("bee_garnet", "bee_sun")):
        _pelican(k, root, (1.3 + i * 0.6, iy0 - 0.25, P1 + 0.94), 0.17, liquid=liq)
    _retort(k, root, (x1 - 0.45, 0.6, P1), 0.24, 2.2)
    _tank(k, root, (x1 - 0.45, -0.6, P1), 0.26, 0.8, mat="gold_trim")
    _shelf(k, root, (-1.4, 1.9, P), 0.0, w=1.5, h=2.0, rnd=rnd)
    defender.emblem(k, root, (gx - 1.6, y0 - 0.02, P1 * 0.55), (0, -1, 0), h=0.45)
    defender.emblem(k, root, (x1 + 0.02, 0.0, P1 * 0.55), (1, 0, 0), h=0.45)
