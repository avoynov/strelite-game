"""HQ levels 10-11, direction B „Царски град“ continued (2026-12-01).

Both levels grow out of B9 (marble, lapis and gold citadel with a floating amethyst) and must read
as a clear step above it. The silhouette rule of hq.py still holds: a rectangular palace on the
2 x 2 tile square, the blue defender flag at its front-left corner, supplies by the gate.

  10 „Златният Преслав“: the citadel stands on a raised marble acropolis with a stair cut into its
     front; the keep becomes the Golden Round Church of Preslav (twelve-sided rotunda with blind
     niches between gilded columns, a windowed drum, a ribbed gilded dome); four octagonal corner
     towers with open loggias and gilded domes, the front-left one flying the flag; gilded
     crenellations join them. New machine: the tsar's crown (a kamelaukion: gold band of enamel
     plaques and gems, two crossing arches, a cross, pendilia of pearls) floating over the dome
     inside a ring of golden light that reaches down to the four towers.
  11 „Небесен Търновград“: the acropolis rises in two terraces; on it an open throne hall
     (colonnade round a glowing glass core). The upper citadel (the Golden Church, four domed
     turrets and the crown) has left the ground: it floats over the hall on an inverted stepped
     cone hung with amethyst, moored by four gold chains to four lapis obelisks whose tips feed
     it violet magic. New machine: the floating citadel itself.

Glowing ribbons are tagged with a glow group (magic_link): damage.py removes a whole ribbon when
its source or target is destroyed, so no magic dangles from a ruin.
"""
import math

from mathutils import Matrix, Vector

from . import building as bd
from . import defender
from .hq_hi import _arch, _arched_window, _ball, _dome, _octa, _tiles_frieze

PI = math.pi


# -- shared helpers (also used by lab_top and the B9 / lab 9 magic) ----------------------------------
def magic_link(k, root, start, end, mat="magic_violet", seed=0, turns=1.2, group=None):
    """bees._magic ribbon whose pieces carry a glow group, so a damage state removes it whole."""
    import bpy
    from .bees import _magic
    before = set(bpy.data.objects.keys())
    _magic(k, root, Vector(start), Vector(end), mat, seed=seed, turns=turns)
    g = group or f"magic_{seed}"
    for n in set(bpy.data.objects.keys()) - before:
        bpy.data.objects[n]["glow_group"] = g
    return g


def ribbon(k, root, start, end, mat="magic_violet", seed=0, turns=1.6, w=2.6, group=None, lift=0.9):
    """magic_link drawn w times thicker, for building-sized magic that must read at game zoom."""
    import random
    import bpy
    rnd = random.Random(seed)
    start, end = Vector(start), Vector(end)
    before = set(bpy.data.objects.keys())
    up = Vector((0, 0, 1))
    c1 = start + up * lift + (end - start) * 0.15
    c2 = end - up * lift * 0.8

    def bez(t):
        u = 1 - t
        return start * u ** 3 + c1 * 3 * u * u * t + c2 * 3 * u * t * t + end * t ** 3
    n = 40
    path = [bez(i / n) for i in range(n + 1)]
    for i in range(n):
        r0 = (0.007 * (1 - 0.5 * i / n) + 0.002) * w
        k.tube("magic", path[i], path[i + 1], r0, mat, radius_end=r0, parent=root, segs=6, bevel=False)
    for strand in (0.0, PI):
        for i in range(1, n):
            t = i / n
            q = path[i]
            tan = (path[min(i + 1, n)] - path[i - 1]).normalized()
            a1 = tan.cross(up).normalized() if abs(tan.z) < 0.98 else Vector((1, 0, 0))
            a2 = tan.cross(a1).normalized()
            ang = strand + 2 * PI * turns * t
            rr = (0.03 + 0.07 * math.sin(PI * t)) * w * 0.8
            _ball(k, root, q + (a1 * math.cos(ang) + a2 * math.sin(ang)) * rr,
                  (0.009 + 0.006 * math.sin(PI * t) * rnd.random()) * w, mat, subdiv=1)
    g = group or f"ribbon_{seed}"
    for nm in set(bpy.data.objects.keys()) - before:
        bpy.data.objects[nm]["glow_group"] = g
    return g


# „Тъмен царски град“ (user 2026-12-01): levels 6-8 keep „Царски град“, levels 9-11 are dark (same forms,
# moderately dark stone; gold, lapis and lights unchanged). Env HQ_TONE=light|dark forces one tone for tests.
DARK = {"stone_white": "stone_dk_marble", "stone_pale": "stone_dk_pale", "stone": "stone_dk_pale",
        "stone_red": "stone_dk_brick", "concrete": "stone_dk_pale", "slate": "stone_dk_pale"}
DARK_FROM = 9


def apply_tone(k, level):
    """Swap the pale stones for the dark ones on this kit for the dark levels."""
    import os
    tone = os.environ.get("HQ_TONE") or ("dark" if level >= DARK_FROM else "light")
    if tone != "dark":
        return k
    base = k.material
    k.material = lambda name: base(DARK.get(name, name))
    return k


def tag(obj, group):
    obj["glow_group"] = group
    return obj


def light_ray(k, root, p0, p1, mat="rune_gold", r=0.02, group=None):
    """A thin straight beam of light (a glowing rod with soft motes), tagged like magic_link."""
    import bpy
    before = set(bpy.data.objects.keys())
    p0, p1 = Vector(p0), Vector(p1)
    k.tube("magic_ray", p0, p1, r, mat, radius_end=r * 0.6, parent=root, segs=6, bevel=False)
    n = max(3, int((p1 - p0).length / 0.35))
    for i in range(1, n):
        q = p0.lerp(p1, i / n)
        _ball(k, root, q + Vector((math.sin(i * 2.3), math.cos(i * 1.7), math.sin(i * 3.1))) * 0.05, 0.012, mat,
              subdiv=1)
    g = group or f"ray_{round(p0.x, 2)}_{round(p0.y, 2)}"
    for nm in set(bpy.data.objects.keys()) - before:
        bpy.data.objects[nm]["glow_group"] = g
    return g


def podium(k, root, rnd, x0, x1, y0, y1, P, gx, sw, z0=0.0, mat="stone_white", frieze=True, cap="gold_trim"):
    """Marble podium (z0..z0+P) with a stair cut into its front (-Y) at gx, sw wide."""
    n = max(2, int(round(P / 0.2)))
    rise, run = P / n, 0.3
    depth = n * run
    a, b = gx - sw / 2, gx + sw / 2
    for (bx0, bx1, by0, by1) in ((x0, x1, y0 + depth, y1), (x0, a, y0, y0 + depth), (b, x1, y0, y0 + depth)):
        k.box("podium", (bx1 - bx0, by1 - by0, P), ((bx0 + bx1) / 2, (by0 + by1) / 2, z0 + P / 2), mat, parent=root,
              bevel=0.03)
    k.box("podium_base", (x1 - x0 + 0.24, y1 - y0 - depth + 0.24, 0.22),
          ((x0 + x1) / 2, (y0 + depth + y1) / 2 - 0.12 + 0.12, z0 + 0.11), mat, parent=root, bevel=0.02)
    for (bx0, bx1) in ((x0, a), (b, x1)):
        k.box("podium_base", (bx1 - bx0 + 0.12, depth + 0.24, 0.22), ((bx0 + bx1) / 2, y0 + depth / 2 - 0.06, z0 + 0.11),
              mat, parent=root, bevel=0.02)
    if frieze:
        zf = z0 + P * 0.55
        _tiles_frieze(k, root, (x0, y0 + 0.31), (a, y0 + 0.31), zf, (0, -1, 0), mats=("lapis", "gold_trim"))
        _tiles_frieze(k, root, (b, y0 + 0.31), (x1, y0 + 0.31), zf, (0, -1, 0), mats=("lapis", "gold_trim"))
        _tiles_frieze(k, root, (x1 - 0.31, y0), (x1 - 0.31, y1), zf, (1, 0, 0), mats=("lapis", "gold_trim"))
    for (bx0, bx1, by0, by1) in ((x0, x1, y0 + depth, y1), (x0, a, y0, y0 + depth), (b, x1, y0, y0 + depth)):
        k.box("podium_cap", (bx1 - bx0 + 0.08, by1 - by0 + 0.08, 0.08), ((bx0 + bx1) / 2, (by0 + by1) / 2, z0 + P - 0.065),
              cap, parent=root, bevel=0.005)
    for i in range(n):                                            # the stair, rising toward the palace
        k.box("stair", (sw - 0.04, run + 0.02, rise * (i + 1)), (gx, y0 + run * (i + 0.5), z0 + rise * (i + 1) / 2),
              mat, parent=root, bevel=0.015)
    for s in (a, b):
        _ball(k, root, (s, y0 + 0.15, z0 + P + 0.2), 0.16, cap)
        k.box("stair_post", (0.3, 0.3, 0.2), (s, y0 + 0.15, z0 + P + 0.0), mat, parent=root, bevel=0.02)
    return depth


def rail(k, root, pts, z, mat="gold_trim", h=0.55, post=0.6):
    """Balustrade rail through plan points pts (open polyline) at height z."""
    for p, q in zip(pts[:-1], pts[1:]):
        p3, q3 = Vector((p[0], p[1], z)), Vector((q[0], q[1], z))
        k.tube("rail", p3 + Vector((0, 0, h)), q3 + Vector((0, 0, h)), 0.03, mat, parent=root, segs=8, bevel=False)
        n = max(1, int((q3 - p3).length / post))
        for i in range(n + 1):
            r = p3.lerp(q3, i / n)
            k.tube("rail_post", r, r + Vector((0, 0, h)), 0.022, mat, parent=root, segs=6, bevel=False)


def palace(k, root, rnd, x0, x1, y0, y1, z0, h, gx, wf, ws, door=(1.4, 2.7), win=(0.6, 1.1), arch=0.4,
           frame="gold_trim", arch_mat="lapis", mat="stone_white"):
    """Marble palace block from z0, gate at gx on the front, arched windows (s along face, za above z0)."""
    dw, dh = door
    ww, wh = win
    skip_f = ((gx - x0 - dw / 2 - 0.05, gx - x0 + dw / 2 + 0.05, z0, z0 + dh + arch),) + tuple(
        (s - ww / 2 - 0.05, s + ww / 2 + 0.05, z0 + za, z0 + za + wh + arch) for s, za in wf)
    skip_s = tuple((s - ww / 2 - 0.05, s + ww / 2 + 0.05, z0 + za, z0 + za + wh + arch) for s, za in ws)
    for p0, p1, sk in (((x0, y0), (x1, y0), skip_f), ((x1, y0), (x1, y1), skip_s), ((x1, y1), (x0, y1), ()),
                       ((x0, y1), (x0, y0), ())):
        bd.masonry(k, root, p0, p1, z0, h, 0.6, rnd, mat=mat, course=0.5, unit=(0.9, 1.6), rough=0.003,
                   skip=sk, mortar="stone_pale")
    k.box("core", (x1 - x0 - 0.5, y1 - y0 - 0.5, h), ((x0 + x1) / 2, (y0 + y1) / 2, z0 + h / 2), "iron_black",
          parent=root, bevel=False)
    for s, za in wf:
        _arched_window(k, root, (x0 + s, y0 - 0.27, z0 + za + wh / 2), bd.FRONT, ww, wh, frame, arch_mat)
    for s, za in ws:
        _arched_window(k, root, (x1 + 0.27, y0 + s, z0 + za + wh / 2), bd.SIDE, ww, wh, frame, arch_mat)
    bd.door(k, root, (gx, y0 - 0.25, z0), bd.FRONT, dw - 0.1, dh - 0.1, mat="gold_trim", strap="lapis")
    _arch(k, root, (gx, y0 - 0.02, z0 + dh - 0.1), bd.FRONT, dw, "lapis", n=13)
    _tiles_frieze(k, root, (x0, y0), (x1, y0), z0 + 2.85, (0, -1, 0), mats=("lapis", "gold_trim"))
    _tiles_frieze(k, root, (x1, y0), (x1, y1), z0 + 2.85, (1, 0, 0), mats=("lapis", "gold_trim"))
    k.box("cornice", (x1 - x0 + 0.6, y1 - y0 + 0.6, 0.35), ((x0 + x1) / 2, (y0 + y1) / 2, z0 + h + 0.17), mat,
          parent=root, bevel=0.03)
    k.box("cornice_gold", (x1 - x0 + 0.66, y1 - y0 + 0.66, 0.1), ((x0 + x1) / 2, (y0 + y1) / 2, z0 + h + 0.02),
          "gold_trim", parent=root, bevel=0.005)
    k.box("roof", (x1 - x0, y1 - y0, 0.2), ((x0 + x1) / 2, (y0 + y1) / 2, z0 + h + 0.4), "stone_pale", parent=root,
          bevel=0.01)
    return z0 + h + 0.5


def crenels(k, root, x0, x1, y0, y1, z, mat="stone_white", cap="gold_trim", gap=0.75):
    """Merlons with gilded caps round a roof edge."""
    for p0, p1 in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        a, b = Vector((*p0, z)), Vector((*p1, z))
        d = b - a
        n = max(2, int(d.length / gap))
        yaw = math.atan2(d.y, d.x)
        for i in range(n):
            if i % 2:
                continue
            c = a.lerp(b, (i + 0.5) / n)
            k.box("merlon", (d.length / n * 0.9, 0.32, 0.55), c + Vector((0, 0, 0.27)), mat, rot=(0, 0, yaw),
                  parent=root, bevel=0.02)
            k.box("merlon_cap", (d.length / n * 0.95, 0.36, 0.06), c + Vector((0, 0, 0.58)), cap, rot=(0, 0, yaw),
                  parent=root, bevel=0.005)
        k.box("parapet", (d.length + 0.32, 0.3, 0.35), a.lerp(b, 0.5) + Vector((0, 0, -0.1)), mat, rot=(0, 0, yaw),
              parent=root, bevel=0.02)


def octa_tower(k, root, c, r, h, mat="stone_white", dome="gold_trim", rib="lapis", loggia=True, finial=None):
    """Octagonal tower from c (bottom) with gold bands, an open loggia under a gilded dome.
    Returns the top point (dome tip)."""
    c = Vector(c)
    k.cylinder("ot_base", r * 1.22, 0.5, c, mat, segs=8, parent=root, bevel=0.02, rot=(0, 0, PI / 8))
    body = h - (1.6 if loggia else 0.0)
    k.cylinder("ot", r, body, c, mat, segs=8, parent=root, bevel=0.01, rot=(0, 0, PI / 8))
    for zz in (body * 0.38, body * 0.72):
        k.cylinder("ot_gold", r * 1.03, 0.1, c + Vector((0, 0, zz)), "gold_trim", segs=8, parent=root,
                   rot=(0, 0, PI / 8), bevel=0.004)
    for j in range(8):                                            # slit windows on each face
        a = 2 * PI * j / 8
        if math.cos(a) * 1 - math.sin(a) * 1 < -0.2:              # only the faces the camera sees
            continue
        for zz in (body * 0.55,):
            k.box("ot_slit", (0.08, 0.2, 0.7), c + Vector((r * 0.93 * math.cos(a), r * 0.93 * math.sin(a), zz)),
                  "iron_black", rot=(0, 0, a), parent=root, bevel=False)
    z = c + Vector((0, 0, body))
    k.cylinder("ot_floor", r * 1.15, 0.18, z, mat, segs=8, parent=root, rot=(0, 0, PI / 8), bevel=0.02)
    if loggia:
        for j in range(8):
            a = 2 * PI * j / 8
            p = z + Vector((r * 0.92 * math.cos(a), r * 0.92 * math.sin(a), 0.18))
            k.cylinder("ot_col", 0.07, 1.25, p, mat, segs=10, parent=root)
            k.box("ot_cap", (0.18, 0.18, 0.08), p + Vector((0, 0, 1.25)), "gold_trim", parent=root, bevel=0.005)
        k.cylinder("ot_core", r * 0.55, 1.3, z + Vector((0, 0, 0.18)), "lamp_glow" if finial == "glow" else "lapis",
                   segs=16, parent=root)
        z = z + Vector((0, 0, 1.4))
        k.cylinder("ot_ent", r * 1.12, 0.22, z, mat, segs=8, parent=root, rot=(0, 0, PI / 8), bevel=0.02)
        k.cylinder("ot_ent_gold", r * 1.14, 0.06, z + Vector((0, 0, 0.2)), "gold_trim", segs=8, parent=root,
                   rot=(0, 0, PI / 8), bevel=0.004)
        z = z + Vector((0, 0, 0.26))
    prof = [(0, r * 0.98), (0.3 * r, r * 1.04), (0.75 * r, r * 0.86), (1.15 * r, r * 0.5), (1.45 * r, r * 0.18),
            (1.62 * r, r * 0.05), (1.7 * r, 0.0)]
    k.lathe("ot_dome", prof, dome, segs=32, loc=z, rot=(PI / 2, 0, 0), parent=root)
    for j in range(8):
        a = 2 * PI * j / 8
        k.hose("ot_rib", [z + Vector(((rr + 0.01) * math.cos(a), (rr + 0.01) * math.sin(a), y)) for y, rr in prof],
               0.022, rib, parent=root)
    k.cylinder("ot_spire", 0.05, 0.45, z + Vector((0, 0, 1.68 * r)), "gold_trim", segs=8, parent=root)
    return z + Vector((0, 0, 1.68 * r + 0.5))


def golden_church(k, root, c, R, H, rnd, dome="gold_trim", rib="lapis"):
    """The Golden Round Church of Preslav: twelve-sided rotunda with blind niches between gilded marble
    columns, a cornice, a windowed drum and a ribbed gilded dome. Returns the dome top."""
    c = Vector(c)
    k.cylinder("rot_plinth", R + 0.25, 0.3, c, "stone_white", segs=12, parent=root, rot=(0, 0, PI / 12), bevel=0.02)
    z = c + Vector((0, 0, 0.3))
    k.cylinder("rot_wall", R, H, z, "stone_white", segs=12, parent=root, rot=(0, 0, PI / 12), bevel=0.01)
    k.cylinder("core", R - 0.4, H, z, "iron_black", segs=12, parent=root, bevel=False)
    side = 2 * R * math.sin(PI / 12)
    for i in range(12):
        a = 2 * PI * i / 12
        d = Vector((math.cos(a), math.sin(a), 0))
        ap = R * math.cos(PI / 12)
        # blind niche: lapis recess with a gold arch
        nw = side * 0.62
        k.box("niche", (0.06, nw, H * 0.62), z + d * (ap + 0.005) + Vector((0, 0, H * 0.18 + H * 0.31)), "lapis",
              rot=(0, 0, a), parent=root, bevel=False)
        tx = Vector((-d.y, d.x, 0))
        r_ = nw / 2
        for j in range(9):
            t = PI * (j + 0.5) / 9
            p = z + d * (ap + 0.03) + tx * (-math.cos(t) * r_) + Vector((0, 0, H * 0.8 + math.sin(t) * r_))
            k.box("niche_arch", (0.07, PI * r_ / 9, 0.06), p, "gold_trim",
                  rot=(Matrix.Rotation(a, 3, "Z") @ Matrix.Rotation(-(t - PI / 2), 3, "X")).to_euler(), parent=root,
                  bevel=False)
        # gilded column at each corner of the twelve sides
        ca = a + PI / 12
        q = z + Vector((math.cos(ca), math.sin(ca), 0)) * (R + 0.08)
        k.cylinder("rot_col", 0.12, H - 0.25, q, "stone_white", segs=12, parent=root)
        k.cylinder("rot_col_base", 0.17, 0.12, q, "gold_trim", segs=12, parent=root)
        k.lathe("rot_col_cap", [(0, 0.12), (0.1, 0.17), (0.2, 0.22), (0.24, 0.22)], "gold_trim", segs=12,
                loc=q + Vector((0, 0, H - 0.25)), rot=(PI / 2, 0, 0), parent=root)
    z = z + Vector((0, 0, H))
    k.cylinder("rot_cornice", R + 0.32, 0.3, z, "stone_white", segs=12, parent=root, rot=(0, 0, PI / 12), bevel=0.03)
    k.cylinder("rot_cornice_lapis", R + 0.34, 0.1, z + Vector((0, 0, 0.1)), "lapis", segs=12, parent=root,
               rot=(0, 0, PI / 12), bevel=0.005)
    k.cylinder("rot_cornice_gold", R + 0.36, 0.05, z + Vector((0, 0, 0.29)), "gold_trim", segs=12, parent=root,
               rot=(0, 0, PI / 12), bevel=0.004)
    z = z + Vector((0, 0, 0.3))
    dr, dh = R * 0.74, 1.0
    k.cylinder("rot_drum", dr, dh, z, "stone_white", segs=12, parent=root, rot=(0, 0, PI / 12), bevel=0.01)
    for i in range(12):
        a = 2 * PI * i / 12
        k.box("rot_drum_win", (0.06, dr * 0.3, dh * 0.6), z + Vector((dr * math.cos(a), dr * math.sin(a), dh * 0.5)),
              "lamp_glow" if i % 2 else "iron_black", rot=(0, 0, a), parent=root, bevel=False)
    k.cylinder("rot_drum_gold", dr + 0.06, 0.08, z + Vector((0, 0, dh)), "gold_trim", segs=24, parent=root)
    z = z + Vector((0, 0, dh + 0.08))
    hd = dr * 0.95
    prof = [(hd * math.sin(PI / 2 * t), dr * math.cos(PI / 2 * t)) for t in [i / 14 for i in range(15)]]
    k.lathe("rot_dome", prof, dome, segs=48, loc=z, rot=(PI / 2, 0, 0), parent=root)
    from .hq_strike import ANCHORS
    ANCHORS.setdefault("church", []).append(dict(base=tuple(z), dr=dr, hd=hd))
    for i in range(12):
        a = 2 * PI * i / 12
        k.hose("rot_rib", [z + Vector(((rr + 0.012) * math.cos(a), (rr + 0.012) * math.sin(a), y)) for y, rr in prof],
               0.03, rib, parent=root)
    top = z + Vector((0, 0, hd))
    k.cylinder("rot_lantern", 0.22, 0.4, top - Vector((0, 0, 0.05)), "gold_trim", segs=16, parent=root)
    _ball(k, root, top + Vector((0, 0, 0.45)), 0.12, "gold_trim")
    return top + Vector((0, 0, 0.55))


def crown(k, root, c, r=0.95, group="crown"):
    """The tsar's crown (kamelaukion) hovering at c (centre of its band): a closed gold band of enamel
    plaques and set gems, two arches crossing over a lapis cap, a cross on an orb, pendilia of pearls."""
    c = Vector(c)
    bh = r * 0.62
    k.cylinder("crown_band", r, bh, c - Vector((0, 0, bh / 2)), "gold_trim", segs=48, parent=root, bevel=0.01)
    k.cylinder("crown_inner", r * 0.95, bh * 0.9, c - Vector((0, 0, bh / 2 - 0.02)), "lapis", segs=48, parent=root,
               bevel=False)
    for zz in (-bh / 2, bh / 2):
        k.torus("crown_rim", r + 0.01, 0.035, c + Vector((0, 0, zz)), "gold_trim", parent=root, segs=48, tube_segs=6)
        for i in range(24):                                       # pearl rows on the rims
            a = 2 * PI * i / 24
            _ball(k, root, c + Vector(((r + 0.04) * math.cos(a), (r + 0.04) * math.sin(a), zz)), 0.035, "ivory",
                  subdiv=1)
    for i in range(8):                                            # enamel plaques and big gems
        a = 2 * PI * i / 8
        d = Vector((math.cos(a), math.sin(a), 0))
        k.box("crown_plaque", (0.03, r * 0.5, bh * 0.62), c + d * (r + 0.015), "enamel_white" if i % 2 else "lapis",
              rot=(0, 0, a), parent=root, bevel=0.005)
        gem = ("garnet", "crystal_violet", "garnet", "glass_green")[i % 4]
        _octa(k, root, c + d * (r + 0.05), 0.08, 0.11, gem, rot=(0, PI / 2, a))
    cap = c + Vector((0, 0, bh / 2))
    prof = [(0, r * 0.95), (r * 0.25, r * 0.85), (r * 0.5, r * 0.6), (r * 0.66, r * 0.3), (r * 0.72, 0.0)]
    k.lathe("crown_cap", prof, "gold_trim", segs=40, loc=cap, rot=(PI / 2, 0, 0), parent=root)
    for yaw in (0.0, PI / 2):                                     # two arches crossing on top
        pts = [cap + Matrix.Rotation(yaw, 3, "Z") @ Vector((r * math.cos(t), 0, r * 0.78 * math.sin(t)))
               for t in [PI * j / 16 for j in range(17)]]
        k.hose("crown_arch", pts, 0.07, "gold_trim", parent=root)
        for j in (4, 12):
            _octa(k, root, pts[j] + Vector((0, 0, 0.02)), 0.07, 0.1, "garnet", rot=(0, PI / 2, yaw))
        for j in range(1, 16, 2):
            _ball(k, root, pts[j] + Vector((0, 0, 0.06)), 0.03, "ivory", subdiv=1)
    top = cap + Vector((0, 0, r * 0.78 + 0.05))
    _ball(k, root, top + Vector((0, 0, 0.12)), 0.14, "gold_trim")
    k.box("crown_cross", (0.07, 0.07, 0.55), top + Vector((0, 0, 0.5)), "gold_trim", parent=root, bevel=0.01)
    k.box("crown_cross", (0.34, 0.07, 0.07), top + Vector((0, 0, 0.6)), "gold_trim", rot=(0, 0, -0.7), parent=root,
          bevel=0.01)
    for sx in (-1, 1):                                            # pendilia: strings of pearls with a drop
        for side in (-1, 1):
            a = (-0.7 + PI / 2) + side * PI / 2 + sx * 0.2
            p = c + Vector((math.cos(a) * (r + 0.03), math.sin(a) * (r + 0.03), -bh / 2))
            for j in range(7):
                _ball(k, root, p - Vector((0, 0, 0.07 * j)), 0.03, "ivory", subdiv=1)
            _octa(k, root, p - Vector((0, 0, 0.55)), 0.05, 0.09, "garnet")
    return top + Vector((0, 0, 0.9))


def halo(k, root, c, R, group="halo", mat="rune_gold"):
    """A ring of golden light round the crown."""
    o = k.torus("magic_halo", R, 0.035, c, mat, parent=root, segs=96, tube_segs=6)
    tag(o, group)
    for i in range(36):
        a = 2 * PI * i / 36
        b = _ball(k, root, Vector(c) + Vector((R * math.cos(a), R * math.sin(a), 0.06 * math.sin(5 * a))), 0.035,
                  mat, subdiv=1)
        tag(b, group)
    return group


def _supplies_rich(k, root, base):
    """Royal supply pile: gilded chests, bound crates and oak barrels."""
    base = Vector(base)
    bd.crate(k, root, base + Vector((0, 0, 0.25)), (0.7, 0.5, 0.5), 0.1, mat="paint_olive")
    bd.crate(k, root, base + Vector((0.75, 0.05, 0.25)), (0.7, 0.5, 0.5), 0.2, mat="paint_olive")
    bd.crate(k, root, base + Vector((0.35, 0.05, 0.75)), (0.7, 0.5, 0.5), 0.0, mat="timber_red")
    k.box("chest", (0.75, 0.45, 0.4), base + Vector((0.4, -0.65, 0.2)), "timber_red", rot=(0, 0, 0.15),
          parent=root, bevel=0.03)
    k.box("chest_band", (0.78, 0.48, 0.06), base + Vector((0.4, -0.65, 0.3)), "gold_trim", rot=(0, 0, 0.15),
          parent=root, bevel=0.005)
    for i in range(2):
        bd.barrel(k, root, base + Vector((-0.7, 0.5 * i - 0.1, 0)), r=0.27, mat="timber_oak", hoop="gold_trim")


# == level 10 =====================================================================================
def l10(k, root, rnd):
    x0, x1, y0, y1 = -3.6, 3.6, -3.6, 3.4
    P = 1.2
    gx = 0.35
    podium(k, root, rnd, x0, x1, y0, y1, P, gx, 2.1)
    # the palace on the acropolis
    px0, px1, py0, py1 = -2.9, 2.9, -2.2, 2.7
    h = 4.6
    wf = ((0.9, 0.9), (4.9, 0.9), (0.9, 2.9), (4.9, 2.9), (1.9, 2.9), (3.9, 2.9))
    ws = ((1.2, 0.9), (3.7, 0.9), (1.2, 2.9), (3.7, 2.9))
    top = palace(k, root, rnd, px0, px1, py0, py1, P, h, gx, wf, ws)
    for zb in (P + 2.62, P + h - 0.1):
        k.box("band_gold", (px1 - px0 + 0.66, py1 - py0 + 0.66, 0.1), (0, (py0 + py1) / 2, zb), "gold_trim",
              parent=root, bevel=0.005)
    crenels(k, root, px0 - 0.15, px1 + 0.15, py0 - 0.15, py1 + 0.15, top - 0.1)
    # golden portico on the landing of the stair
    for sx in (-1, 1):
        for dx in (0.95, 1.4):
            k.cylinder("portico_col", 0.15, 3.3, (gx + sx * dx, py0 - 0.95, P), "stone_white", segs=20, parent=root)
            k.cylinder("portico_base", 0.21, 0.14, (gx + sx * dx, py0 - 0.95, P), "gold_trim", segs=20, parent=root)
            k.box("portico_cap", (0.4, 0.4, 0.14), (gx + sx * dx, py0 - 0.95, P + 3.35), "gold_trim", parent=root,
                  bevel=0.01)
    k.box("portico_beam", (3.4, 1.3, 0.35), (gx, py0 - 0.65, P + 3.6), "stone_white", parent=root, bevel=0.02)
    k.box("portico_frieze", (3.42, 1.32, 0.12), (gx, py0 - 0.65, P + 3.5), "lapis", parent=root, bevel=0.005)
    k.prism("portico_ped", [(-1.7, 0), (1.7, 0), (0, 0.9)], 1.3, "stone_white", y=py0 - 0.65,
            parent=root).location = (gx, 0, P + 3.77)
    k.prism("portico_ped_gold", [(-1.15, 0.12), (1.15, 0.12), (0, 0.7)], 0.05, "gold_trim", y=py0 - 1.31,
            parent=root).location = (gx, 0, P + 3.77)
    defender.emblem(k, root, (gx, py0 - 1.33, P + 4.15), (0, -1, 0), h=0.6)
    defender.emblem(k, root, (px1 + 0.32, 0.25, P + 3.4), (1, 0, 0), h=1.0)
    # four octagonal corner towers on the podium corners (front-left flies the flag)
    tips = []
    for xa, ya in ((x1 - 0.55, y0 + 0.55), (x1 - 0.55, y1 - 0.55), (x0 + 0.55, y1 - 0.55), (x0 + 0.55, y0 + 0.55)):
        tips.append(octa_tower(k, root, (xa, ya, P), 0.72, 7.4))
    bd.flag_mast(k, root, tips[3] - Vector((0, 0, 0.5)), 2.6, mat="gold_trim", finial="gold_trim")
    tips = tips[:3]
    # the Golden Round Church as the keep
    dome_top = golden_church(k, root, (0.0, 0.35, top), 2.05, 2.5, rnd)
    # the tsar's crown hovering over the dome in a ring of golden light (L10 machine)
    cc = dome_top + Vector((0, 0, 1.55))
    crown(k, root, cc, 1.05)
    halo(k, root, cc - Vector((0, 0, 0.25)), 1.7, group="halo")
    halo(k, root, cc - Vector((0, 0, 0.55)), 2.15, group="halo2")
    for i, t in enumerate(tips):
        d = (t - cc)
        d.z = 0
        light_ray(k, root, t, cc - Vector((0, 0, 0.55)) + d.normalized() * 2.15, group=f"ray{i}")
    _supplies_rich(k, root, (x0 - 0.1, y0 - 0.25, 0))


# == level 11 =====================================================================================
def obelisk(k, root, b, h, w=0.6, mat="stone_white", band="gold_trim"):
    """Square lapis obelisk with gold bands and a gilded pyramidion. Returns its tip."""
    b = Vector(b)
    k.box("ob_base", (w * 2.0, w * 2.0, 0.5), b + Vector((0, 0, 0.25)), "stone_white", parent=root, bevel=0.03)
    k.box("ob_base2", (w * 1.6, w * 1.6, 0.35), b + Vector((0, 0, 0.67)), "stone_white", parent=root, bevel=0.03)
    o = k.cylinder("ob", w * 0.71 * 1.0, h, b + Vector((0, 0, 0.85)), mat, segs=4, radius_top=w * 0.71 * 0.62,
                   smooth=False, parent=root, bevel=0.01, rot=(0, 0, PI / 4))
    o.scale = (math.sqrt(2) * 0.72, math.sqrt(2) * 0.72, 1)
    for t in (0.2, 0.5, 0.8):
        ww = w * (1 - 0.38 * t) * 1.02
        k.box("ob_band", (ww, ww, 0.1), b + Vector((0, 0, 0.85 + h * t)), band, parent=root, bevel=0.005)
        k.box("ob_lapis", (ww * 1.005, ww * 1.005, 0.28), b + Vector((0, 0, 0.85 + h * t + 0.19)), "lapis",
              parent=root, bevel=0.004)
    pz = b + Vector((0, 0, 0.85 + h))
    ww = w * 0.62
    k.cylinder("ob_pyr", ww * 0.71 * math.sqrt(2) * 0.72 * 1.0, 0.7, pz, band, segs=4, radius_top=0.0, smooth=False,
               parent=root, bevel=False, rot=(0, 0, PI / 4))
    return pz + Vector((0, 0, 0.85))


def _chain(k, root, p0, p1, link=0.26, mat="gold_trim"):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    L = d.length
    n = max(2, int(L / (link * 1.55)))
    yaw = math.atan2(d.y, d.x)
    pitch = math.atan2(d.z, math.hypot(d.x, d.y))
    base = Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(-pitch, 3, "Y")
    for i in range(n + 1):
        q = p0.lerp(p1, i / n)
        rot = base @ Matrix.Rotation(PI / 2 if i % 2 else 0.0, 3, "X") @ Matrix.Rotation(PI / 2, 3, "X")
        o = k.torus("chain_link", link * 0.55, link * 0.12, q, mat, rot=rot.to_euler(), parent=root, segs=12,
                    tube_segs=5)
        o.scale = (1.5, 1.0, 1.0)


def l11(k, root, rnd):
    x0, x1, y0, y1 = -3.7, 3.7, -3.7, 3.5
    gx = 0.35
    P1 = 0.9
    podium(k, root, rnd, x0, x1, y0, y1, P1, gx, 2.3)
    P2 = 0.8
    ix0, ix1, iy0, iy1 = -3.0, 3.0, -2.4, 2.9
    podium(k, root, rnd, ix0, ix1, iy0, iy1, P2, gx, 2.0, z0=P1, frieze=False)
    rail(k, root, [(x0 + 0.15, y0 + 1.2), (x0 + 0.15, y1 - 0.15), (x1 - 0.15, y1 - 0.15), (x1 - 0.15, y0 + 1.2)],
         P1, h=0.5)
    P = P1 + P2
    # the open throne hall: a colonnade round a glowing glass core
    hx0, hx1, hy0, hy1 = -2.6, 2.6, -1.9, 2.5
    H = 3.3
    k.box("hall_floor", (hx1 - hx0 + 0.3, hy1 - hy0 + 0.3, 0.12), (0, (hy0 + hy1) / 2, P + 0.06), "stone_white",
          parent=root, bevel=0.01)
    cw, cd = hx1 - hx0 - 1.6, hy1 - hy0 - 1.6                  # the marble cella inside the colonnade
    ccy = (hy0 + hy1) / 2 + 0.2
    k.box("core", (cw, cd, H), (0, ccy, P + H / 2), "stone_white", parent=root, bevel=0.02)
    for i in range(4):                                            # tall lit windows on the camera faces
        x = -cw / 2 + cw * (i + 0.5) / 4
        k.box("cella_win", (0.32, 0.04, 1.5), (x, ccy - cd / 2 - 0.01, P + 1.6), "lamp_glow", parent=root,
              bevel=False)
        k.box("cella_win_gold", (0.42, 0.05, 0.08), (x, ccy - cd / 2 - 0.02, P + 2.4), "gold_trim", parent=root,
              bevel=False)
    for j in range(3):
        y = ccy - cd / 2 + cd * (j + 0.5) / 3
        k.box("cella_win", (0.04, 0.32, 1.5), (cw / 2 + 0.01, y, P + 1.6), "lamp_glow", parent=root, bevel=False)
    k.box("cella_door", (1.0, 0.05, 2.2), (gx, ccy - cd / 2 - 0.02, P + 1.1), "gold_trim", parent=root, bevel=0.01)
    k.box("hall_back", (hx1 - hx0, 0.5, H), (0, hy1 - 0.25, P + H / 2), "stone_white", parent=root, bevel=0.02)
    k.box("hall_back", (0.5, hy1 - hy0, H), (hx0 + 0.25, (hy0 + hy1) / 2, P + H / 2), "stone_white", parent=root,
          bevel=0.02)
    for i in range(7):                                            # front colonnade
        x = hx0 + 0.35 + i * (hx1 - hx0 - 0.7) / 6
        if abs(x - gx) < 0.5:
            continue
        p = Vector((x, hy0 + 0.2, P + 0.12))
        k.cylinder("hall_col", 0.17, H - 0.4, p, "stone_white", segs=16, parent=root)
        k.cylinder("hall_col_base", 0.23, 0.14, p, "gold_trim", segs=16, parent=root)
        k.box("hall_col_cap", (0.44, 0.44, 0.16), p + Vector((0, 0, H - 0.4)), "gold_trim", parent=root, bevel=0.01)
    for j in range(5):                                            # side colonnade
        y = hy0 + 0.2 + (j + 1) * (hy1 - hy0 - 0.7) / 5
        p = Vector((hx1 - 0.2, y, P + 0.12))
        k.cylinder("hall_col", 0.17, H - 0.4, p, "stone_white", segs=16, parent=root)
        k.cylinder("hall_col_base", 0.23, 0.14, p, "gold_trim", segs=16, parent=root)
        k.box("hall_col_cap", (0.44, 0.44, 0.16), p + Vector((0, 0, H - 0.4)), "gold_trim", parent=root, bevel=0.01)
    for sx in (-1, 1):                                            # gate pylons framing the stair
        k.box("gate_pylon", (0.55, 0.55, H), (gx + sx * 1.05, hy0 + 0.2, P + H / 2), "stone_white", parent=root,
              bevel=0.02)
        k.box("gate_pylon_gold", (0.6, 0.6, 0.12), (gx + sx * 1.05, hy0 + 0.2, P + H - 0.3), "gold_trim",
              parent=root, bevel=0.005)
    ez = P + H
    k.box("hall_ent", (hx1 - hx0 + 0.5, hy1 - hy0 + 0.5, 0.45), (0, (hy0 + hy1) / 2, ez + 0.22), "stone_white",
          parent=root, bevel=0.03)
    k.box("hall_ent_lapis", (hx1 - hx0 + 0.54, hy1 - hy0 + 0.54, 0.16), (0, (hy0 + hy1) / 2, ez + 0.2), "lapis",
          parent=root, bevel=0.005)
    k.box("hall_ent_gold", (hx1 - hx0 + 0.58, hy1 - hy0 + 0.58, 0.05), (0, (hy0 + hy1) / 2, ez + 0.43), "gold_trim",
          parent=root, bevel=0.004)
    defender.emblem(k, root, (gx, hy0 - 0.06, ez + 0.2), (0, -1, 0), h=0.55)
    defender.emblem(k, root, (hx1 + 0.28, 0.3, ez + 0.2), (1, 0, 0), h=0.55)
    # cradle on the hall roof: a lapis ring the floating citadel rises from
    cz = Vector((0, 0.3, ez + 0.45))
    k.cylinder("cradle", 1.7, 0.35, cz, "stone_white", segs=48, parent=root, bevel=0.02)
    k.cylinder("cradle_lapis", 1.25, 0.06, cz + Vector((0, 0, 0.33)), "magic_violet", segs=48, parent=root,
               bevel=False)
    k.torus("cradle_gold", 1.72, 0.04, cz + Vector((0, 0, 0.33)), "gold_trim", parent=root, segs=64, tube_segs=6)
    # four lapis obelisks on the outer terrace
    corners = [(x1 - 0.55, y0 + 1.55), (x1 - 0.55, y1 - 0.5), (x0 + 0.5, y1 - 0.5), (x0 + 0.55, y0 + 1.55)]
    tips = [obelisk(k, root, (xa, ya, P1), 7.6) for xa, ya in corners]
    bd.flag_mast(k, root, (x0 + 0.35, y0 + 0.4, P1), 9.6, mat="gold_trim", finial="gold_trim")
    # the floating citadel: an inverted stepped cone, a marble deck, the Golden Church and four turrets
    fz = ez + 3.6
    fc = Vector((0, 0.3, fz))
    steps = [(2.95, 0.35, "stone_white"), (2.45, 0.35, "stone_white"), (1.85, 0.4, "stone_white"),
             (1.2, 0.45, "lapis"), (0.55, 0.5, "stone_white")]
    z = fz
    for i, (r, hh, m) in enumerate(steps):                        # stepped underside, gold rims
        z -= hh
        k.cylinder("fly_step", r, hh, (fc.x, fc.y, z), m, segs=8, parent=root, rot=(0, 0, PI / 8), bevel=0.02)
        k.cylinder("fly_rim", r + 0.03, 0.05, (fc.x, fc.y, z + hh - 0.06), "gold_trim", segs=8, parent=root,
                   rot=(0, 0, PI / 8), bevel=0.004)
        for j in range(8 if r > 1 else 0):                       # hanging amethyst on each ring
            a = 2 * PI * j / 8 + PI / 8 * (i % 2)
            q = Vector((fc.x + (r - 0.25) * math.cos(a), fc.y + (r - 0.25) * math.sin(a), z - 0.12))
            _octa(k, root, q, 0.1, 0.24, "crystal_violet", rot=(0, 0, a))
    _octa(k, root, Vector((fc.x, fc.y, z - 0.6)), 0.32, 0.65, "crystal_violet", rot=(0, 0, 0.3))
    keel = Vector((fc.x, fc.y, z - 0.6))
    for i in range(5):                                            # a spiral of magic lifts the keel
        a = 2 * PI * i / 5
        ribbon(k, root, cz + Vector((1.05 * math.cos(a), 1.05 * math.sin(a), 0.4)),
               keel + Vector((0.5 * math.cos(a + 1.2), 0.5 * math.sin(a + 1.2), -0.2)), seed=111 + i, turns=1.0,
               w=2.0, group="keel", lift=0.6)
    # deck with a gilded rail
    k.cylinder("fly_deck", 3.05, 0.25, fc, "stone_white", segs=8, parent=root, rot=(0, 0, PI / 8), bevel=0.02)
    k.cylinder("fly_deck_lapis", 3.08, 0.08, fc + Vector((0, 0, 0.08)), "lapis", segs=8, parent=root,
               rot=(0, 0, PI / 8), bevel=0.004)
    deck = fc + Vector((0, 0, 0.25))
    ring = [deck + Vector((2.95 * math.cos(2 * PI * j / 8), 2.95 * math.sin(2 * PI * j / 8), 0)) for j in range(9)]
    rail(k, root, [(p.x, p.y) for p in ring], deck.z, h=0.45, post=0.5)
    # turrets on four of the eight corners
    tt = []
    for j in (7, 1, 3, 5):
        a = 2 * PI * j / 8
        b = deck + Vector((2.45 * math.cos(a), 2.45 * math.sin(a), 0))
        tt.append(octa_tower(k, root, b, 0.42, 2.4, loggia=False))
    dome_top = golden_church(k, root, deck, 1.75, 2.0, rnd)
    cc = dome_top + Vector((0, 0, 1.35))
    crown(k, root, cc, 1.0)
    halo(k, root, cc - Vector((0, 0, 0.25)), 1.6, group="halo")
    halo(k, root, cc - Vector((0, 0, 0.55)), 2.05, group="halo2")
    for i, t in enumerate(tt[:3]):
        d = t - cc
        d.z = 0
        light_ray(k, root, t, cc - Vector((0, 0, 0.55)) + d.normalized() * 2.05, group=f"ray{i}")
    # gold chains moor the citadel to the obelisks; magic from their tips lifts it
    for i, (tp, (xa, ya)) in enumerate(zip(tips, corners)):
        a = math.atan2(ya - fc.y, xa - fc.x)
        anchor = fc + Vector((3.0 * math.cos(a), 3.0 * math.sin(a), -0.15))
        k.torus("chain_eye", 0.12, 0.035, anchor, "gold_trim", rot=(PI / 2, 0, a), parent=root, segs=12, tube_segs=4)
        _chain(k, root, Vector((xa, ya, P1 + 4.2)), anchor)
        if i < 3:
            tag(_ball(k, root, tp, 0.18, "magic_violet"), f"ob{i}")
            ribbon(k, root, tp, anchor + Vector((0, 0, -0.4)) + (Vector((xa, ya, 0)) - Vector((fc.x, fc.y, 0))).normalized() * -0.6,
                   seed=120 + i, turns=1.3, w=2.6, group=f"ob{i}")
    from .hq_strike import ANCHORS
    ANCHORS[11] = dict(fc=tuple(fc), keel=tuple(keel), cz=tuple(cz), tips=[tuple(t) for t in tips], corners=corners,
                       P1=P1, ez=ez, halo=tuple(cc - Vector((0, 0, 0.25))), halo2=tuple(cc - Vector((0, 0, 0.55))))
    _supplies_rich(k, root, (x0 + 1.25, y0 - 0.1, 0))
