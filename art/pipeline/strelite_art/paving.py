"""Ground by HQ tier: paved fields and roads for the seamless ground tiles (render_ground.py --tier).

  1 Поле            HQ 1-3   today's field and road tiles (not built here)
  2 Укрепен лагер   HQ 4-5   drier trampled grass, gravel and old stones; a coarse gravel road
  3 Царски път      HQ 6-7   well-laid medieval ashlar in courses, a few blocks cracked or gone;
                             a road of small setts
  4 Каменен двор    HQ 8-9   Pliska: its white limestone building quadras in red mortar joints, mason's
                             signs on a few; a road of brick in basket weave
  5 Земя на легендите HQ 10-11 dark basalt flags, gold veins, a faint violet glow in the joints,
                             carved reliefs; a road of pale ash setts (light, so enemies read on it)

Seamless tiles: the game's tile is a square of ground `metres` on a side, turned 45 deg to the
world grid, so it repeats by (a, a) and (a, -a) with a = metres / sqrt(2). Everything here that
has edges (flags, slabs, strips, stones, veins) repeats with period `a` along world X and Y, and
its random tone and height come from its index modulo the period, so the two copies of the
overlap that render_ground cross-fades are the same picture and the seam disappears. Soil and
grass under the joints are not periodic; the cross-fade hides them as it does for the field.

Irregular setts and flags are Voronoi cells (no direction), because the game cuts the road tile
for any heading.
"""
import math
import random

import numpy as np

TIER_HQ = {1: 1, 2: 4, 3: 6, 4: 8, 5: 10}       # first HQ level of each tier


# -- geometry ------------------------------------------------------------------------------------
def prism_mesh(name, polys, z0s, z1s, tilts=None):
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


def clip(poly, a, b, c):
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


def rect(cx, cy, w, h):
    return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]


def centre(poly):
    return (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))


def _cell_rnd(seed, key):
    return random.Random(f"{seed}:{key}")


def voronoi(inside, bounds, step, jitter, seed, joint, period=None):
    """Irregular flags: Voronoi cells of a jittered grid, each shrunk by half the joint.

    inside(x, y) picks the cells to keep (by centre); bounds = (x0, x1, y0, y1).
    With a period the jitter repeats every `period` metres along X and Y (step is adjusted to
    divide it). Returns [(poly, key)], key identifying the cell modulo the period."""
    x0, x1, y0, y1 = bounds
    if period:
        N = max(1, round(period / step))
        step = period / N
    rnd = random.Random(seed)
    jit = {}

    def pt(i, j):
        key = (i % N, j % N) if period else (i, j)
        if key not in jit:
            r = _cell_rnd(seed, key) if period else rnd
            jit[key] = (r.uniform(-jitter, jitter), r.uniform(-jitter, jitter))
        dx, dy = jit[key]
        return (i + 0.5 + dx) * step, (j + 0.5 + dy) * step, key

    i0, i1 = int(math.floor(x0 / step)) - 2, int(math.ceil(x1 / step)) + 2
    j0, j1 = int(math.floor(y0 / step)) - 2, int(math.ceil(y1 / step)) + 2
    pts = {(i, j): pt(i, j) for i in range(i0, i1 + 1) for j in range(j0, j1 + 1)}
    cells = []
    for (i, j), (px, py, key) in pts.items():
        if not (x0 <= px <= x1 and y0 <= py <= y1) or not inside(px, py):
            continue
        poly = [(px - step * 2, py - step * 2), (px + step * 2, py - step * 2),
                (px + step * 2, py + step * 2), (px - step * 2, py + step * 2)]
        for di in (-2, -1, 0, 1, 2):
            for dj in (-2, -1, 0, 1, 2):
                q = pts.get((i + di, j + dj))
                if q is None or (di == 0 and dj == 0):
                    continue
                a, b = q[0] - px, q[1] - py
                L = math.hypot(a, b)
                c = (a * (px + q[0]) / 2 + b * (py + q[1]) / 2) - joint / 2 * L
                poly = clip(poly, a, b, c)
                if len(poly) < 3:
                    break
        if len(poly) >= 3:
            cells.append((poly, key))
    return cells


def add_flags(k, name, polys, mat, seed, keys=None, h=0.07, dh=0.012, tilt=0.012, bevel=0.012, base=-0.02,
              sink=None):
    """Extruded flags as one object. Height, tilt and tone of each flag come from its key (so a
    periodic pattern stays periodic); without keys they follow the order of the list."""
    import bpy
    if not polys:
        return None
    seq = random.Random(seed)
    rs = [(_cell_rnd(f"{seed}{name}", keys[i]) if keys is not None else seq) for i in range(len(polys))]
    z1, tilts, tone = [], [], []
    for i, r in enumerate(rs):
        z1.append(h + r.uniform(-dh, dh) - (sink[i] if sink else 0.0))
        tilts.append((r.uniform(-tilt, tilt), r.uniform(-tilt, tilt)))
        tone.append(r.random())
    me = prism_mesh(name, polys, [base] * len(polys), z1, tilts)
    o = bpy.data.objects.new(name, me)
    k._finish(o, mat, bevel=bevel)
    o["flag_rnd"] = tone
    o["flag_sizes"] = [2 * len(p) for p in polys]
    return o


def restamp_rnd(scene):
    """Give every flag of a merged flag object its own random tone (stamp() writes one per object).
    Call after materials_photoreal.stamp()."""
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


def _copies(bounds, period, margin):
    """Offsets (ox, oy) of the period squares that reach into bounds."""
    x0, x1, y0, y1 = bounds
    return [(i * period, j * period)
            for i in range(int(math.floor((x0 - margin) / period)), int(math.ceil((x1 + margin) / period)) + 1)
            for j in range(int(math.floor((y0 - margin) / period)), int(math.ceil((y1 + margin) / period)) + 1)]


def _even(period, size):
    n = max(2, round(period / size))
    return n + (n % 2)


# -- tiers ---------------------------------------------------------------------------------------
class Tier:
    """Build the field or the road of a tier over the view.

    view_m   side of the screen-aligned square of ground the camera sees (render_ground's
             metres + overlap); flags are only made inside it (plus a margin)
    period   repeat of the pattern along world X and Y (metres / sqrt 2 for a seamless tile;
             None for a sketch)
    inside   optional extra filter on flag centres (the sketch uses it to cut a road strip)
    """

    def __init__(self, tier, kind, view_m, period=None, inside=None, seed=5):
        self.tier, self.kind, self.period, self.seed = tier, kind, period, seed
        half = view_m / 2 + 1.5
        r2 = math.sqrt(0.5)
        extra = inside or (lambda x, y: True)
        self.inside = lambda x, y: abs(x + y) * r2 <= half and abs(x - y) * r2 <= half and extra(x, y)
        e = half * math.sqrt(2)
        self.bounds = (-e, e, -e, e)
        self.soil_size = 2 * e + 4.0

    # soil under everything
    def _field(self, grass, seed=31, stones=1.0, keep=None, grass_mul=1.0, patchiness=1.0):
        from strelite_art.terrain import Field
        t = Field(self.soil_size, seed=seed, grass=grass, patchiness=patchiness)
        t.stone_count = int(t.stone_count * stones)
        t.grass_count = int(t.grass_count * grass_mul)
        if keep is not None:
            ax = t.ax
            t._keep = lambda j, i: keep(float(ax[i]), float(ax[j]))
        return t

    def _road(self, seed=47, stones=1.0):
        from strelite_art.terrain import Road
        t = Road(self.soil_size, seed=seed)
        t.stone_count = int(t.stone_count * stones)
        return t

    def _vor(self, step, jitter, seed, joint):
        return voronoi(self.inside, self.bounds, step, jitter, seed, joint, self.period)

    def build(self, k, scene):
        from . import materials_photoreal as mp
        mp.GROUND_PERIOD[0] = self.period
        getattr(self, f"t{self.tier}_{self.kind}")(k, scene)

    # 2 Укрепен лагер
    def t2_field(self, k, scene):
        self._field(0.28, stones=2.2).build(scene)
        P = self.period or (self.bounds[1] - self.bounds[0])
        base = random.Random(self.seed * 7 + 2)
        stones = []
        for n in range(int(P * P / 22)):
            stones.append((base.uniform(0, P), base.uniform(0, P), base.uniform(0.35, 0.8),
                           base.uniform(0.25, 0.5), base.uniform(0, math.pi)))
        polys, keys = [], []
        offs = _copies(self.bounds, P, 1.0) if self.period else [(self.bounds[0], self.bounds[2])]
        for ox, oy in offs:
            for n, (x, y, w, d, a) in enumerate(stones):
                x, y = x + ox, y + oy
                if not self.inside(x, y):
                    continue
                ca, sa = math.cos(a), math.sin(a)
                polys.append([(x + ca * px - sa * py, y + sa * px + ca * py) for px, py in rect(0, 0, w, d)])
                keys.append(n)
        add_flags(k, "camp_stone", polys, "stone", 2, keys, h=0.16, dh=0.06, tilt=0.15, bevel=0.04, base=-0.05)

    def t2_road(self, k, scene):
        self._road(stones=1.8).build(scene)

    # 3 Царски път
    def _courses(self, tag, heights, lengths, joint, gone=0.0, crack=0.0, chip=0.0, sunk=0.0, chip_size=(0.12, 0.22),
                 row_lengths=None, cut=None):
        """Blocks laid in courses along world X, one period of courses repeated: heights is the
        choice of course widths, lengths the (min, max) block length. A few blocks are gone,
        cracked through (two pieces, one sunk), chipped at a corner, or sunk.
        row_lengths(course index, rng) -> (min, max) overrides lengths per course; cut(x0, x1, y0, y1)
        returns the squares (x0, x1, y0, y1) a block must leave room for (inlaid motifs): such a
        block is cut to the parts outside them, as a mason trims stones round an inlay.
        Returns blocks, keys, sink, holes, and the whole blocks (for carved signs)."""
        P = self.period or 48.0
        cut_fn = cut
        r = random.Random(f"{self.seed}{tag}")
        hs = []                                        # one period of courses: heights sum to P
        while sum(hs) < P:
            hs.append(r.choice(heights))
        hs = [v * P / sum(hs) for v in hs]
        rows = []
        y = 0.0
        for ri, hh in enumerate(hs):
            lo_hi = row_lengths(ri, r) if row_lengths else lengths
            ws = []
            while sum(ws) < P:
                ws.append(r.uniform(*lo_hi))
            ws = [v * P / sum(ws) for v in ws]
            rows.append((y, hh, ws, r.uniform(0, lo_hi[0])))
            y += hh
        blocks, keys, sink, holes, whole = [], [], [], [], []
        for ox, oy in _copies(self.bounds, P, 1.5):
            for ri, (y, hh, ws, shift) in enumerate(rows):
                x = -shift
                for si, w in enumerate(ws):
                    key = (ri, si)
                    p = rect(ox + x + w / 2, oy + y + hh / 2, w - joint, hh - joint)
                    x += w
                    c = centre(p)
                    if not self.inside(*c):
                        continue
                    if cut_fn:
                        bx0, bx1 = p[0][0], p[1][0]
                        by0, by1 = p[0][1], p[2][1]
                        squares = cut_fn(bx0, bx1, by0, by1)
                        if squares:
                            parts = [(bx0, bx1, by0, by1)]
                            for sx0, sx1, sy0, sy1 in squares:
                                nxt = []
                                for (a0, a1, b0, b1) in parts:
                                    if a1 <= sx0 or a0 >= sx1 or b1 <= sy0 or b0 >= sy1:
                                        nxt.append((a0, a1, b0, b1))
                                        continue
                                    if a0 < sx0:
                                        nxt.append((a0, sx0 - joint, b0, b1))
                                    if a1 > sx1:
                                        nxt.append((sx1 + joint, a1, b0, b1))
                                    m0, m1 = max(a0, sx0), min(a1, sx1)
                                    if b0 < sy0:
                                        nxt.append((m0, m1, b0, sy0 - joint))
                                    if b1 > sy1:
                                        nxt.append((m0, m1, sy1 + joint, b1))
                                parts = nxt
                            for pi_, (a0, a1, b0, b1) in enumerate(parts):
                                if a1 - a0 > 0.12 and b1 - b0 > 0.12:
                                    blocks.append([(a0, b0), (a1, b0), (a1, b1), (a0, b1)])
                                    keys.append((ri, si, "cut", pi_))
                                    sink.append(0.0)
                            continue
                    cr = _cell_rnd(f"{self.seed}{tag}", key)
                    roll = cr.random()
                    if roll < gone:
                        holes.append(c)
                        continue
                    if roll < gone + crack:            # cracked through: two pieces, one sunk
                        a = cr.uniform(0, math.pi)
                        na, nb = math.cos(a), math.sin(a)
                        cc = na * c[0] + nb * c[1] + cr.uniform(-0.1, 0.1)
                        for part, sgn in ((clip(p, na, nb, cc - 0.006), 1), (clip(p, -na, -nb, -cc - 0.006), -1)):
                            if len(part) >= 3:
                                blocks.append(part)
                                keys.append((ri, si, sgn))
                                sink.append(0.012 if sgn > 0 else 0.0)
                        continue
                    if roll < gone + crack + chip:     # a corner knocked off
                        i = cr.randrange(len(p))
                        q, nq = p[i], p[(i + 1) % len(p)]
                        pq = p[i - 1]
                        cut = cr.uniform(*chip_size)
                        u = (nq[0] - q[0], nq[1] - q[1])
                        v = (pq[0] - q[0], pq[1] - q[1])
                        lu, lv = math.hypot(*u), math.hypot(*v)
                        a1 = (q[0] + u[0] / lu * cut, q[1] + u[1] / lu * cut)
                        a2 = (q[0] + v[0] / lv * cut, q[1] + v[1] / lv * cut)
                        na, nb = -(a2[1] - a1[1]), a2[0] - a1[0]       # normal of the cut line
                        if na * (q[0] - a1[0]) + nb * (q[1] - a1[1]) < 0:
                            na, nb = -na, -nb
                        p = clip(p, na, nb, na * a1[0] + nb * a1[1])         # keep the side away from the corner
                    else:
                        whole.append((c, w - joint, hh - joint, key))
                    blocks.append(p)
                    keys.append(key)
                    sink.append(0.012 if roll > 1.0 - sunk else 0.0)
        return blocks, keys, sink, holes, whole

    def _soil_in_holes(self, scene, holes, joint_grass=0.025, half=(0.5, 0.3)):
        grid = {}
        for c in holes:
            grid.setdefault((int(math.floor(c[0])), int(math.floor(c[1]))), []).append(c)
        gr = random.Random(self.seed + 33)

        def keep(x, y):                                # grass only in the holes and, sparsely, the joints
            gx, gy = int(math.floor(x)), int(math.floor(y))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for c in grid.get((gx + dx, gy + dy), ()):
                        if abs(x - c[0]) < half[0] and abs(y - c[1]) < half[1]:
                            return True
            return gr.random() < joint_grass
        soil = self._field(0.5, stones=0.2, keep=keep, grass_mul=0.5)
        soil.h = (soil.h * 0.3 - 0.02).astype(np.float32)       # stays under the blocks (top 0.07)
        soil.build(scene)

    def t3_field(self, k, scene):
        """Well-laid medieval ashlar in courses of different heights; here and there a block is
        cracked through, chipped at a corner, sunk, or gone (soil and grass in the hole)."""
        blocks, keys, sink, holes, _ = self._courses("t3", (0.42, 0.48, 0.55, 0.62), (0.6, 1.35), 0.045,
                                                     gone=0.012, crack=0.013, chip=0.025, sunk=0.015)
        add_flags(k, "paving_ashlar", blocks, "gt_ashlar", 3, keys, h=0.07, dh=0.008, sink=sink, tilt=0.008,
                  bevel=0.018)
        self._soil_in_holes(scene, holes)

    def t3_road(self, k, scene):
        self._road(stones=0.6).build(scene)
        cells = self._vor(0.3, 0.38, 9, 0.03)
        add_flags(k, "road_setts", [c for c, _ in cells], "stone_white", 9, [q for _, q in cells],
                  h=0.08, dh=0.018, tilt=0.04, bevel=0.03)

    # 4 Мраморен двор

    def t4_field(self, k, scene):
        """Pliska: the same white limestone quadras its palaces, walls and Great Basilica were built
        of (dressed cuboids of 300-400 kg, courses 0.5-0.65 m), laid flat in red joints of lime
        mortar with crushed brick. As the builders did, courses go by turns lengthwise (long
        stretchers) and breadthwise (short headers), never strictly, joints staggered.
        Rare, set with care: the plan of Pliska's square sanctuaries, two squares one inside the
        other, inlaid in the paving (2-3 per tile), a sign cut in the middle stone; mason's signs
        on a few blocks. Old: a few blocks cracked or chipped."""
        P = self.period or 48.0
        r = random.Random(f"{self.seed}motif")
        motifs = []                                    # centres of the nested squares in one period
        while len(motifs) < 3:
            m = (r.uniform(0, P), r.uniform(0, P))
            if all(min(abs(m[0] - q[0]), P - abs(m[0] - q[0])) > 14 or
                   min(abs(m[1] - q[1]), P - abs(m[1] - q[1])) > 14 for q in motifs):
                motifs.append(m)
        OUT = 2.7                                      # half side of the outer square
        cent = [(mx + ox, my + oy) for ox, oy in _copies(self.bounds, P, OUT + 1) for mx, my in motifs]

        def in_motif(x0, x1, y0, y1):
            return [(cx - OUT, cx + OUT, cy - OUT, cy + OUT) for cx, cy in cent
                    if x1 > cx - OUT and x0 < cx + OUT and y1 > cy - OUT and y0 < cy + OUT]

        def lengths(ri, rr):                           # by turns lengthwise and breadthwise, not strictly
            return (0.75, 1.05) if (ri % 2 == 0) != (rr.random() < 0.15) else (0.42, 0.62)
        blocks, keys, sink, holes, whole = self._courses(
            "t4", (0.5, 0.55, 0.6, 0.65), (0.6, 1.05), 0.07, gone=0.0, crack=0.012, chip=0.008, sunk=0.01,
            chip_size=(0.08, 0.16), row_lengths=lengths, cut=in_motif)
        add_flags(k, "paving_quadra", blocks, "gt_quadra", 41, keys, h=0.08, dh=0.006, sink=sink, tilt=0.005,
                  bevel=0.012)
        # the nested squares: an outer frame of long blocks, a ring of square slabs, an inner frame,
        # and one big stone in the middle
        mb, mk = [], []
        J = 0.07
        for n, (cx, cy) in enumerate(cent):
            if not self.inside(cx, cy):
                continue
            key = n % len(motifs)

            def frame(half, width, count, tag):
                side = 2 * half
                L = side / count
                for i in range(count):
                    a = -half + (i + 0.5) * L
                    for (x, y, w, h) in ((cx + a, cy - half + width / 2, L, width),        # bottom row
                                         (cx + a, cy + half - width / 2, L, width)):       # top row
                        mb.append(rect(x, y, w - J, h - J))
                        mk.append((key, tag, "h", i, y > cy))
                inner = side - 2 * width
                Li = inner / max(1, count - 1)
                for i in range(max(1, count - 1)):
                    b = -half + width + (i + 0.5) * Li
                    for x in (cx - half + width / 2, cx + half - width / 2):           # left and right
                        mb.append(rect(x, cy + b, width - J, Li - J))
                        mk.append((key, tag, "v", i, x > cx))
            frame(OUT, 0.6, 5, "outer")
            ring = OUT - 0.6
            s_ = (2 * ring) / 7                        # square slabs between the frames
            for i in range(7):
                for j in range(7):
                    x, y = cx - ring + (i + 0.5) * s_, cy - ring + (j + 0.5) * s_
                    if abs(x - cx) < 1.35 and abs(y - cy) < 1.35:
                        continue
                    mb.append(rect(x, y, s_ - J, s_ - J))
                    mk.append((key, "ring", i, j))
            frame(1.35, 0.45, 3, "inner")
            mb.append(rect(cx, cy, 1.8 - J, 1.8 - J))
            mk.append((key, "centre"))
            z = 0.08 + 0.004                          # IYI cut in the middle stone
            S = 0.7
            for dx in (-0.42, 0.42):
                k.box("mason_sign", (0.035, S, 0.006), (cx + dx * S, cy, z), "gt_carved", bevel=False)
            k.box("mason_sign", (0.035, S * 0.5, 0.006), (cx, cy - S * 0.25, z), "gt_carved", bevel=False)
            for sgn in (-1, 1):
                k.box("mason_sign", (0.035, S * 0.62, 0.006), (cx + sgn * S * 0.14, cy + S * 0.22, z), "gt_carved",
                      rot=(0, 0, -sgn * 0.45), bevel=False)
        add_flags(k, "paving_motif", mb, "gt_quadra_old", 45, mk, h=0.08, dh=0.004, tilt=0.003, bevel=0.012)
        z = 0.08 + 0.004
        for (cx, cy), w, hh, key in whole:             # mason's signs, cut shallow (dark lines), on a few blocks
            cr = _cell_rnd(f"{self.seed}sign", key)
            if cr.random() > 0.02 or w < 0.7:
                continue
            S = hh * 0.5
            x = cx + cr.uniform(-w / 2 + S * 0.7, w / 2 - S * 0.7)
            kind = cr.choice(("iyi", "y", "cross"))

            def line(dx, dy, length, ang):
                k.box("mason_sign", (0.025, length, 0.006), (x + dx, cy + dy, z), "gt_carved", rot=(0, 0, ang),
                      bevel=False)
            if kind in ("iyi", "y"):
                line(0, -S * 0.25, S * 0.5, 0)                         # Y stem
                for sgn in (-1, 1):
                    line(sgn * S * 0.14, S * 0.22, S * 0.6, -sgn * 0.45)  # Y arms
            if kind == "iyi":
                for sgn in (-1, 1):
                    line(sgn * S * 0.42, 0, S, 0)                      # the two uprights
            if kind == "cross":
                line(0, 0, S, 0)
                line(0, 0, S, math.pi / 2)
        L = self.bounds[1] - self.bounds[0] + 4
        k.box("joint_bed", (L, L, 0.1), (0, 0, 0.0), "gt_red_mortar", bevel=False)      # top 0.05: the colour shows

    def t4_road(self, k, scene):
        """Brick in basket weave (Pliska fired brick: the bands of its walls, gate arches and floors),
        darker than the white stone so the road reads; the weave has no direction."""
        P = self.period or 48.0
        N = max(2, 2 * round(P / 0.64 / 2))            # weave cells per period (even: the weave alternates)
        c = P / N
        j = 0.012
        x0, x1, y0, y1 = self.bounds
        bricks, keys = [], []
        for i in range(int(math.floor(x0 / c)) - 1, int(math.ceil(x1 / c)) + 2):
            for jj in range(int(math.floor(y0 / c)) - 1, int(math.ceil(y1 / c)) + 2):
                cx, cy = (i + 0.5) * c, (jj + 0.5) * c
                if not self.inside(cx, cy):
                    continue
                for b in (0, 1):                       # two bricks per cell, turned 90 deg in every other cell
                    off = (b - 0.5) * c / 2
                    if (i + jj) % 2:
                        bricks.append(rect(cx + off, cy, c / 2 - j, c - j))
                    else:
                        bricks.append(rect(cx, cy + off, c - j, c / 2 - j))
                    keys.append((i % N, jj % N, b))
        add_flags(k, "road_brick", bricks, "gt_brick_road", 11, keys, h=0.07, dh=0.006, tilt=0.01, bevel=0.012)
        L = x1 - x0 + 4
        k.box("joint_bed", (L, L, 0.04), (0, 0, 0.0), "gt_white_mortar", bevel=False)

    # 5 Земя на легендите
    def t5_field(self, k, scene):
        cells = self._vor(1.15, 0.36, 13, 0.05)
        add_flags(k, "basalt", [c for c, _ in cells], "gt_basalt", 13, [q for _, q in cells],
                  h=0.09, dh=0.015, tilt=0.008, bevel=0.02)
        L = self.bounds[1] - self.bounds[0] + 4
        k.box("joint_glow", (L, L, 0.03), (0, 0, 0.0), "gt_violet_joint", bevel=False)
        P = self.period or (self.bounds[1] - self.bounds[0])
        offs = _copies(self.bounds, P, 3.0) if self.period else [(self.bounds[0], self.bounds[2])]
        r = random.Random(self.seed * 7 + 5)
        veins = []                                     # gold veins running across the flags
        for _ in range(int(P * P / 90)):
            x, y = r.uniform(0, P), r.uniform(0, P)
            a = r.uniform(0, math.pi)
            pts = []
            for t in range(16):
                a += r.uniform(-0.22, 0.22)
                x += math.cos(a) * 0.35
                y += math.sin(a) * 0.35
                pts.append((x, y))
            veins.append(pts)
        reliefs = [(r.uniform(0, P), r.uniform(0, P)) for _ in range(int(P * P / 260))]
        for ox, oy in offs:
            for pts in veins:
                q = [(x + ox, y + oy, 0.1) for x, y in pts]
                if all(self.inside(p[0], p[1]) for p in q):
                    k.hose("gold_vein", q, 0.016, "gt_gold_inlay")
            for x, y in reliefs:               # ancient reliefs: carved discs with a gold ring and runes
                x, y = x + ox, y + oy
                if not self.inside(x, y):
                    continue
                k.cylinder("relief", 0.7, 0.1, (x, y, 0.0), "gt_basalt", segs=32, bevel=0.01)
                k.torus("relief_gold", 0.55, 0.02, (x, y, 0.1), "gold_trim", segs=32, tube_segs=4)
                for i in range(8):
                    ang = 2 * math.pi * i / 8
                    k.box("relief_rune", (0.18, 0.04, 0.02), (x + 0.36 * math.cos(ang), y + 0.36 * math.sin(ang), 0.1),
                          "gt_violet_rune", rot=(0, 0, ang), bevel=False)

    def t5_road(self, k, scene):
        cells = self._vor(0.42, 0.36, 15, 0.03)
        add_flags(k, "road_ash", [c for c, _ in cells], "gt_ash_stone", 15, [q for _, q in cells],
                  h=0.09, dh=0.012, tilt=0.02, bevel=0.025)
        L = self.bounds[1] - self.bounds[0] + 4
        k.box("joint_glow", (L, L, 0.03), (0, 0, 0.0), "gt_violet_joint", bevel=False)
