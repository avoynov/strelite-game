"""Ground by HQ tier (sketch stage, 2026-12-01): five looks of the field and the road, one per HQ band.

  1 Поле            HQ 1-3   today's grass and soil, packed-earth road (unchanged)
  2 Укрепен лагер   HQ 4-5   drier trampled grass, gravel and old stones; a coarse gravel road
  3 Царски път      HQ 6-7   dressed limestone paving with brick bands, worn, grass in the joints;
                             a road of small setts
  4 Мраморен двор   HQ 8-9   marble slabs in modules framed by gilt bronze strips, lapis insets;
                             a road of large polished marble flags
  5 Земя на легендите HQ 10-11 dark basalt flags with gold veins and a faint violet glow in the joints;
                             a road of pale ash-gold setts (kept light so enemies read on it)

Slabs are world-aligned (the game's grid), irregular setts and flags are Voronoi cells (no
direction, so the road tile can be cut for any heading). Everything a pattern repeats is a function
of the cell index modulo the tile's lattice, so the final seamless tile can be made exactly periodic.

Sketch: python3 tools/ground_tiers.py --out /tmp/gt --ppm 24 --samples 16  [--tiers 1 2 3 4 5]
renders each tier as a 24 m view with a ZIS-3 (L5) on the field and a tank on the road, then
writes a sheet <out>/ground_tiers.jpg.
"""
import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import numpy as np  # noqa: E402

TIER_NAMES = {1: "1 Поле (ЩАБ 1-3)", 2: "2 Укрепен лагер (ЩАБ 4-5)", 3: "3 Царски път (ЩАБ 6-7)",
              4: "4 Мраморен двор (ЩАБ 8-9)", 5: "5 Земя на легендите (ЩАБ 10-11)"}
ROAD_Y, ROAD_W = -6.8, 4.6          # road strip along world X (screen: toward the lower right)


# -- geometry ------------------------------------------------------------------------------------
def _prism_mesh(name, polys, z0s, z1s, tilts=None):
    """One mesh of many extruded convex polygons (plan polys, bottom z0, top z1, optional top tilt)."""
    import bpy
    verts, faces = [], []
    for pi_, poly in enumerate(polys):
        n = len(poly)
        b = len(verts)
        cx = sum(p[0] for p in poly) / n
        cy = sum(p[1] for p in poly) / n
        tx, ty = tilts[pi_] if tilts is not None else (0.0, 0.0)
        for x, y in poly:
            verts.append((x, y, z0s[pi_]))
        for x, y in poly:
            verts.append((x, y, z1s[pi_] + tx * (x - cx) + ty * (y - cy)))
        faces.append(tuple(range(b + n - 1, b - 1, -1)))
        faces.append(tuple(range(b + n, b + 2 * n)))
        for i in range(n):
            j = (i + 1) % n
            faces.append((b + i, b + j, b + n + j, b + n + i))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    return me


def _clip(poly, a, b, c):
    """Keep the part of a convex polygon where a*x + b*y <= c."""
    out = []
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        fp, fq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if fp <= 0:
            out.append(p)
        if fp * fq < 0:
            t = fp / (fp - fq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def voronoi_cells(x0, x1, y0, y1, step, jitter, seed, joint):
    """Irregular flags: Voronoi cells of a jittered grid, each shrunk by half the joint."""
    rnd = random.Random(seed)
    nx, ny = int((x1 - x0) / step) + 3, int((y1 - y0) / step) + 3
    pts = {}
    for i in range(-1, nx):
        for j in range(-1, ny):
            pts[(i, j)] = (x0 + (i + 0.5 + rnd.uniform(-jitter, jitter)) * step,
                           y0 + (j + 0.5 + rnd.uniform(-jitter, jitter)) * step)
    cells = []
    for (i, j), p in pts.items():
        if not (x0 - step <= p[0] <= x1 + step and y0 - step <= p[1] <= y1 + step):
            continue
        poly = [(p[0] - step * 2, p[1] - step * 2), (p[0] + step * 2, p[1] - step * 2),
                (p[0] + step * 2, p[1] + step * 2), (p[0] - step * 2, p[1] + step * 2)]
        for di in (-2, -1, 0, 1, 2):
            for dj in (-2, -1, 0, 1, 2):
                q = pts.get((i + di, j + dj))
                if q is None or (di == 0 and dj == 0):
                    continue
                a, b = q[0] - p[0], q[1] - p[1]
                L = math.hypot(a, b)
                c = (a * (p[0] + q[0]) / 2 + b * (p[1] + q[1]) / 2) - joint / 2 * L
                poly = _clip(poly, a, b, c)
                if len(poly) < 3:
                    break
        if len(poly) >= 3:
            cells.append(poly)
    return cells


def rect(cx, cy, w, h):
    return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]


def _in_road(p, pad=0.0):
    return abs(p[1] - ROAD_Y) < ROAD_W / 2 + pad


def _centre(poly):
    return (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))


def _add(k, scene, name, polys, mat, rnd, h=0.07, dh=0.012, tilt=0.012, bevel=0.012, base=-0.02, sink=None):
    """Extruded flags as one object; tone varies per flag through the stamped rnd attribute."""
    import bpy
    if not polys:
        return None
    n = len(polys)
    z1 = [h + rnd.uniform(-dh, dh) - (sink[i] if sink else 0.0) for i in range(n)]
    tilts = [(rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt)) for _ in range(n)]
    me = _prism_mesh(name, polys, [base] * n, z1, tilts)
    o = bpy.data.objects.new(name, me)
    k._finish(o, mat, bevel=bevel)
    o["flag_rnd"] = [rnd.random() for _ in range(n)]
    o["flag_sizes"] = [2 * len(p) for p in polys]
    return o


def _restamp_rnd(scene):
    """Give every flag of a merged flag object its own random tone (stamp() writes one per object)."""
    for o in scene.objects:
        if o.type != "MESH" or "flag_rnd" not in o:
            continue
        att = o.data.attributes.get("rnd")
        if att is None or att.domain != "POINT":
            continue
        vals = []
        for r, s in zip(o["flag_rnd"], o["flag_sizes"]):
            vals += [r] * s
        if len(vals) == len(att.data):
            att.data.foreach_set("value", vals)


# -- tiers ---------------------------------------------------------------------------------------
def _field_soil(scene, size, grass, seed, keep=None, stones=1.0, road=False):
    """The soil under everything (and the grass that shows through)."""
    from strelite_art.terrain import Field, Road
    t = Road(size, seed=seed) if road else Field(size, seed=seed, grass=grass, patchiness=1.0)
    t.stone_count = int(t.stone_count * stones)
    if keep is not None:
        ax = t.ax
        t._keep = lambda j, i: keep(float(ax[i]), float(ax[j]))
    return t


def tier_ground(k, scene, tier, S, seed=5):
    """Build field and road for a tier over a square of side S centred on the origin."""
    import bpy
    rnd = random.Random(seed * 7 + tier)
    h = S / 2
    if tier == 1:
        f = _field_soil(scene, S, 0.6, 31)
        f.build(scene)
        _road_patch(scene, S, 47)
        return
    if tier == 2:
        f = _field_soil(scene, S, 0.28, 31, stones=2.2)
        f.build(scene)
        _road_patch(scene, S, 47, stones=1.8)
        # old stones scattered in the camp ground
        polys = []
        for _ in range(int(S * S / 22)):
            x, y = rnd.uniform(-h, h), rnd.uniform(-h, h)
            if _in_road((x, y), 0.5):
                continue
            w, d = rnd.uniform(0.35, 0.8), rnd.uniform(0.25, 0.5)
            a = rnd.uniform(0, math.pi)
            ca, sa = math.cos(a), math.sin(a)
            polys.append([(x + ca * px - sa * py, y + sa * px + ca * py) for px, py in rect(0, 0, w, d)])
        _add(k, scene, "camp_stone", polys, "stone", rnd, h=0.16, dh=0.06, tilt=0.15, bevel=0.04, base=-0.05)
        return
    if tier == 3:
        joint = 0.035
        polys, bricks = [], []
        y = -h
        row = 0
        while y < h:
            band = row % 7 == 6
            hh = 0.24 if band else rnd.choice((0.55, 0.6, 0.65))
            x = -h - rnd.uniform(0, 1.0)
            while x < h:
                w = 0.26 if band else rnd.uniform(0.7, 1.15)
                p = rect(x + w / 2, y + hh / 2, w - joint, hh - joint)
                if not _in_road(_centre(p), 0.2):
                    (bricks if band else polys).append(p)
                x += w
            y += hh
            row += 1
        missing = set(rnd.sample(range(len(polys)), len(polys) // 40))
        sunk = [0.03 if rnd.random() < 0.08 else 0.0 for _ in polys]
        keep_polys = [p for i, p in enumerate(polys) if i not in missing]
        sink = [s for i, s in enumerate(sunk) if i not in missing]
        _add(k, scene, "paving_lime", keep_polys, "gt_limestone", rnd, h=0.07, sink=sink, tilt=0.01)
        _add(k, scene, "paving_brick", bricks, "stone_red", rnd, h=0.065)
        holes = [_centre(p) for i, p in enumerate(polys) if i in missing]

        def keep(x, y):                                           # grass only in joints and holes
            fx = ((x + h) % 1.0)
            return any(abs(x - c[0]) < 0.45 and abs(y - c[1]) < 0.3 for c in holes) or rnd.random() < 0.07
        f = _field_soil(scene, S, 0.55, 31, keep=keep, stones=0.2)
        f.grass_count = int(f.grass_count * 0.5)
        f.build(scene)
        setts = [c for c in voronoi_cells(-h, h, ROAD_Y - ROAD_W / 2, ROAD_Y + ROAD_W / 2, 0.3, 0.38, 9, 0.03)
                 if _in_road(_centre(c), -0.05)]
        _add(k, scene, "road_setts", setts, "stone_white", rnd, h=0.08, dh=0.018, tilt=0.04, bevel=0.03)
        return
    if tier == 4:
        joint = 0.012
        M, n = 4.8, 4                                             # module of 4 x 4 slabs
        s = M / n
        polys, insets, strips = [], [], []
        for i in range(int(-h / s) - 1, int(h / s) + 2):
            for j in range(int(-h / s) - 1, int(h / s) + 2):
                cx, cy = (i + 0.5) * s, (j + 0.5) * s
                if _in_road((cx, cy), 0.1):
                    continue
                polys.append(rect(cx, cy, s - joint - 0.05 * ((i % n in (0, n - 1)) or (j % n in (0, n - 1))) * 0,
                                  s - joint))
                if (i % n, j % n) in ((1, 1), (2, 2), (1, 2), (2, 1)):
                    pass
        for i in range(int(-h / M) - 1, int(h / M) + 2):              # lapis diamond at each module centre
            for j in range(int(-h / M) - 1, int(h / M) + 2):
                cx, cy = (i + 0.5) * M, (j + 0.5) * M
                if _in_road((cx, cy), 0.8):
                    continue
                d = 0.75
                insets.append([(cx - d, cy), (cx, cy - d), (cx + d, cy), (cx, cy + d)])
                insets.append([(cx - d * 0.45, cy), (cx, cy - d * 0.45), (cx + d * 0.45, cy), (cx, cy + d * 0.45)])
        for i in range(int(-h / M) - 1, int(h / M) + 2):              # gilt bronze strips round the modules
            x = i * M
            for y0_, y1_ in ((-h, ROAD_Y - ROAD_W / 2 - 0.1), (ROAD_Y + ROAD_W / 2 + 0.1, h)):
                strips.append(rect(x, (y0_ + y1_) / 2, 0.06, y1_ - y0_))
            y = i * M
            if not _in_road((0, y), 0.1):
                strips.append(rect(0, y, S, 0.06))
        _add(k, scene, "marble", polys, "gt_marble_grey", rnd, h=0.07, dh=0.004, tilt=0.002, bevel=0.006)
        _add(k, scene, "marble_lapis", insets[0::2], "lapis", rnd, h=0.072, dh=0.0, tilt=0.0, bevel=0.004)
        _add(k, scene, "marble_inner", insets[1::2], "stone_white", rnd, h=0.074, dh=0.0, tilt=0.0, bevel=0.004)
        _add(k, scene, "marble_gold", strips, "gold_trim", rnd, h=0.075, dh=0.0, tilt=0.0, bevel=0.002)
        k.box("joint_bed", (S, S, 0.04), (0, 0, 0.0), "iron_black", bevel=False)
        flags = [c for c in voronoi_cells(-h, h, ROAD_Y - ROAD_W / 2, ROAD_Y + ROAD_W / 2, 0.85, 0.3, 11, 0.02)
                 if _in_road(_centre(c), -0.05)]
        _add(k, scene, "road_marble", flags, "gt_marble_polished", rnd, h=0.075, dh=0.006, tilt=0.004, bevel=0.01)
        return
    if tier == 5:
        flags = [c for c in voronoi_cells(-h, h, -h, h, 1.15, 0.36, 13, 0.05) if not _in_road(_centre(c), -0.2)]
        _add(k, scene, "basalt", flags, "gt_basalt", rnd, h=0.09, dh=0.015, tilt=0.008, bevel=0.02)
        k.box("joint_glow", (S, S, 0.03), (0, 0, 0.0), "gt_violet_joint", bevel=False)
        # gold veins running across the flags
        for v in range(int(S * S / 60)):
            x, y = rnd.uniform(-h, h), rnd.uniform(-h, h)
            if _in_road((x, y), 1.5):
                continue
            a = rnd.uniform(0, math.pi)
            pts = []
            for t in range(9):
                a += rnd.uniform(-0.5, 0.5)
                x += math.cos(a) * 0.35
                y += math.sin(a) * 0.35
                pts.append((x, y, 0.1))
            if not any(_in_road(p, 0.3) for p in pts):
                k.hose("gold_vein", pts, 0.012, "gold_trim")
        # a few ancient reliefs: carved circles with a gold ring
        for _ in range(int(S * S / 260)):
            x, y = rnd.uniform(-h, h), rnd.uniform(-h, h)
            if _in_road((x, y), 1.8):
                continue
            k.cylinder("relief", 0.7, 0.1, (x, y, 0.0), "gt_basalt", segs=32, bevel=0.01)
            k.torus("relief_gold", 0.55, 0.02, (x, y, 0.1), "gold_trim", segs=32, tube_segs=4)
            for i in range(8):
                ang = 2 * math.pi * i / 8
                k.box("relief_rune", (0.18, 0.04, 0.02), (x + 0.36 * math.cos(ang), y + 0.36 * math.sin(ang), 0.1),
                      "gt_violet_rune", rot=(0, 0, ang), bevel=False)
        setts = [c for c in voronoi_cells(-h, h, ROAD_Y - ROAD_W / 2 - 0.6, ROAD_Y + ROAD_W / 2 + 0.6, 0.42, 0.36, 15,
                                          0.03) if _in_road(_centre(c), 0.35)]
        _add(k, scene, "road_ash", setts, "gt_ash_stone", rnd, h=0.09, dh=0.012, tilt=0.02, bevel=0.025)
        return


def _road_patch(scene, S, seed, stones=1.0):
    """Packed-earth road strip (today's road terrain) laid over the field."""
    from strelite_art.terrain import Road
    r = Road(S, seed=seed)
    r.stone_count = int(r.stone_count * stones)
    Y = np.meshgrid(r.ax, r.ax)[1]
    edge = np.abs(Y - ROAD_Y) - ROAD_W / 2
    r.alpha = np.clip(1.0 - edge / 0.5, 0.0, 1.0).astype(np.float32)
    r.h = (r.h + 0.01).astype(np.float32)
    r._keep = lambda j, i: r.alpha[j, i] > 0.4
    r.build(scene)


# -- render --------------------------------------------------------------------------------------
def render(a):
    import bpy

    from strelite_art import materials, materials_photoreal as mp, scene as stage
    from strelite_art.geo import Kit
    from strelite_art.models import tank, zis3
    W = 24.0
    for tier in a.tiers:
        path = os.path.join(a.out, f"tier{tier}.png")
        materials.clear_cache()
        w = int(W * a.ppm)
        scene = stage.build_stage("photoreal", w, a.samples, frame_m=W, ground="none", target_z=0.0,
                                  projection="ortho")
        scene.render.resolution_x, scene.render.resolution_y = w, int(w * 0.62)
        scene.render.film_transparent = False
        scene.cycles.seed = 1
        k = Kit("photoreal")
        root, turret = zis3.build("photoreal", 5)
        root.location = (0.0, 0.0, 0.0)
        turret.rotation_euler[2] = math.radians(-70)
        troot = tank.build("photoreal", 1)
        troot = troot[0] if isinstance(troot, tuple) else troot
        troot.location = (-1.5, ROAD_Y, 0.0)
        troot.rotation_euler[2] = -math.pi / 2
        mp.stamp(scene)
        tier_ground(k, scene, tier, 40.0)
        if tier == 1:                                             # today's look: the gun on its own soil patch
            zis3.ground(5).build(scene)                           # (patch at the origin: only a reference)
        mp.stamp(scene)
        _restamp_rnd(scene)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("[tier]", tier, path, flush=True)


def sheet(a):
    from PIL import Image, ImageDraw, ImageFont
    ims = [(t, Image.open(os.path.join(a.out, f"tier{t}.png")).convert("RGB")) for t in a.tiers]
    W, H = ims[0][1].size
    cols = 3 if len(ims) > 3 else len(ims)
    rows = (len(ims) + cols - 1) // cols
    out = Image.new("RGB", (W * cols, H * rows), (20, 20, 20))
    d = ImageDraw.Draw(out)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", max(14, W // 34))
    except OSError:
        font = None
    for n, (t, im) in enumerate(ims):
        x, y = (n % cols) * W, (n // cols) * H
        out.paste(im, (x, y))
        d.text((x + 10, y + 8), TIER_NAMES[t], fill=(255, 255, 255), font=font, stroke_width=2,
               stroke_fill=(0, 0, 0))
    p = os.path.join(a.out, "ground_tiers.jpg")
    out.save(p, quality=88)
    print("[sheet]", p)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/tmp/gt")
    ap.add_argument("--tiers", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    ap.add_argument("--ppm", type=float, default=24)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--sheet", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if not a.sheet:
        render(a)
    sheet(a)
