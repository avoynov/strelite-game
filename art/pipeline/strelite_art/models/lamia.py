"""The lamia for the Greek fire siphon's levels 6 and 7 (Bulgarian legend: the many-headed lamia
of the caves; SOP 7a). She lies on the carriage, her three thin necks rise through a collar and
her three narrow small heads are the nozzles (user 2026-12-01: thin necks, narrow small heads,
no wings).

- 6: the living lamia, black scales with a pale silver belly, silver spines, ember eyes.
- 7: her skeleton (a snake's column and ribs, a lizard's legs and girdles, three gharial skulls
  on the necks) round the soul heater, a glass and gold furnace of souls that warms the fuel.

Points are in the turret's space, metres; the carriage deck top is z0.
"""
import math

from mathutils import Vector

from .giant import ellipsoid, shaft
from .harpoon import _sweep, _curve3, _snake_column
from .trebuchet import _ball

DOWN = Vector((0, 0, -1))


def _body_path(z0):
    """The lamia's spine, tail first: the tail hangs off the back of the carriage and curls round,
    the trunk lies along the middle, the chest lifts toward the necks."""
    key = [((-0.62, -1.42, 0.3), 0.025), ((-0.45, -1.62, 0.3), 0.04), ((-0.15, -1.55, 0.32), 0.06),
           ((0.0, -1.33, z0 + 0.0 - 0.46 + 0.42), 0.09), ((0.04, -1.1, z0 + 0.18), 0.16), ((0.0, -0.8, z0 + 0.28), 0.25),
           ((0.0, -0.4, z0 + 0.32), 0.3), ((0.0, -0.02, z0 + 0.4), 0.28), ((0.0, 0.2, z0 + 0.6), 0.23),
           ((0.0, 0.34, z0 + 0.84), 0.16)]
    pts = _curve3([p for p, _ in key], 40)
    rr = []
    for i in range(len(pts)):
        f = i / (len(pts) - 1) * (len(key) - 1)
        j = min(int(f), len(key) - 2)
        rr.append(key[j][1] + (key[j + 1][1] - key[j][1]) * (f - j))
    return [Vector(p) for p in pts], rr


def _necks():
    """Three thin necks from the chest, through the collar, out to the heads; (points, head dir)."""
    out = []
    for sx in (-1, 0, 1):
        if sx == 0:
            key = [(0, 0.36, 1.28), (0, 0.6, 1.55), (0, 0.85, 1.85), (0, 1.15, 2.02), (0, 1.4, 2.05)]
        else:
            key = [(sx * 0.06, 0.34, 1.25), (sx * 0.1, 0.58, 1.5), (sx * 0.24, 0.82, 1.72), (sx * 0.38, 1.08, 1.82),
                   (sx * 0.46, 1.3, 1.82)]
        pts = [Vector(p) for p in _curve3(key, 16)]
        hd = (pts[-1] - pts[-3]).normalized()
        hd = (hd + Vector((sx * 0.15, 0.4, -0.25))).normalized()
        out.append((pts, hd))
    return out


def _legs(z0):
    """Sprawling legs: (girdle joint, elbow/knee, wrist/ankle, toe direction) per leg."""
    L = []
    for sx in (-1, 1):
        L.append((Vector((sx * 0.2, 0.12, z0 + 0.5)), Vector((sx * 0.4, 0.28, z0 + 0.34)),
                  Vector((sx * 0.38, 0.48, z0 + 0.03)), Vector((sx * 0.25, 1, 0)).normalized()))
        L.append((Vector((sx * 0.2, -0.98, z0 + 0.3)), Vector((sx * 0.42, -0.9, z0 + 0.3)),
                  Vector((sx * 0.4, -1.12, z0 + 0.03)), Vector((sx * 0.35, 0.6, 0)).normalized()))
    return L


def _frame(hd):
    up = Vector((0, 0, 1))
    up = (up - hd * up.dot(hd)).normalized()
    return hd.cross(up).normalized(), up


# ---------------------------------------------------------------------------------------------
def _head(k, t, o, hd, skin, fang, eye, nozzle, sc=1.35):
    """6: a narrow small head: a slim wedge of a skull under the scales, the jaws a little open, a
    nozzle of silver in the mouth, ember eyes, two small spines behind them."""
    sd, up = _frame(hd)
    P = lambda u, s, v: o + (hd * u + sd * s + up * v) * sc
    st = [(0.0, 0.055, 1.0, 0.9, 0.0), (0.06, 0.062, 1.05, 0.85, 0.005), (0.13, 0.05, 1.0, 0.75, 0.0),
          (0.22, 0.034, 1.0, 0.7, -0.005), (0.3, 0.022, 1.0, 0.7, -0.008), (0.34, 0.012, 1.0, 0.7, -0.01)]
    _sweep(k, t, [P(u, 0, v) for u, _, _, _, v in st], [r * sc for _, r, _, _, _ in st], skin,
           [(a, b) for _, _, a, b, _ in st], [-up] * len(st), n=14, name="head")
    jaw = [P(0.02, 0, -0.04), P(0.12, 0, -0.06), P(0.22, 0, -0.065), P(0.31, 0, -0.06)]
    _sweep(k, t, jaw, [r * sc for r in (0.035, 0.03, 0.022, 0.012)], skin, [(1.0, 0.55)] * 4, [-up] * 4, n=10, name="lower_jaw")
    for sg in (1, -1):
        _ball(k, t, P(0.1, sg * 0.045, 0.03), 0.013 * sc, eye, subdiv=2)
        k.tube("head_spine", P(0.04, sg * 0.035, 0.04), P(-0.06, sg * 0.05, 0.09), 0.012 * sc, fang, radius_end=0.0,
               parent=t, segs=6, bevel=False)
        for u in (0.24, 0.3):
            k.tube("fang", P(u, sg * 0.02, -0.025), P(u + 0.008, sg * 0.022, -0.06), 0.006 * sc, fang, radius_end=0.0,
                   parent=t, segs=5, bevel=False)
    k.tube("nozzle", P(0.22, 0, -0.035), P(0.36, 0, -0.04), 0.02 * sc, nozzle, radius_end=0.016 * sc, parent=t, segs=10,
           bevel=False)
    k.cylinder("nozzle_bore", 0.012 * sc, 0.004, P(0.361, 0, -0.04), "bore", segs=10,
               rot=hd.to_track_quat("Z", "Y").to_euler(), parent=t, bevel=False)
    return P(0.36, 0, -0.04)


def gharial(k, t, o, hd, sc, mat, eye=None, teeth="ivory"):
    """A gharial's skull from the occiput o along hd (sc 1 = 0.5 m): the flat square skull table
    with the two supratemporal openings, raised orbits, the long thin rostrum ending in the narial
    bulb (ghara); the mandible's two rami meet in a long symphysis under the snout; long thin
    interlocking teeth, the upper ones down and out, the lower ones up and out."""
    sd, up = _frame(Vector(hd).normalized())
    hd = Vector(hd).normalized()
    P = lambda u, s, v: o + (hd * u + sd * s + up * v) * sc
    st = [(0.0, 0.055, 1.4, 0.5, 0.0), (0.06, 0.06, 1.35, 0.55, 0.0), (0.12, 0.045, 1.25, 0.6, -0.006),
          (0.17, 0.028, 1.2, 0.7, -0.012), (0.3, 0.021, 1.15, 0.75, -0.016), (0.43, 0.019, 1.15, 0.75, -0.016),
          (0.47, 0.028, 1.15, 0.85, -0.012), (0.5, 0.02, 1.1, 0.8, -0.014), (0.52, 0.008, 1.0, 0.8, -0.015)]
    _sweep(k, t, [P(u, 0, v) for u, _, _, _, v in st], [r * sc for _, r, _, _, _ in st], mat,
           [(a, b) for _, _, a, b, _ in st], None, n=14, name="skull")
    for sg in (1, -1):
        ellipsoid(k, t, P(0.015, sg * 0.028, 0.026), (sd, hd, up), (0.016 * sc, 0.02 * sc, 0.008 * sc), "bore",
                  "supratemporal_fenestra", subdiv=2)
        o_ = P(0.095, sg * 0.04, 0.03)
        k.torus("orbit_rim", 0.02 * sc, 0.006 * sc, o_, mat, rot=up.to_track_quat("Z", "Y").to_euler(), parent=t,
                segs=14, tube_segs=4)
        ellipsoid(k, t, o_ - up * 0.004 * sc, (sd, hd, up), (0.017 * sc, 0.017 * sc, 0.01 * sc), "bore", "orbit",
                  subdiv=2)
        if eye:
            _ball(k, t, o_, 0.009 * sc, eye, subdiv=2)
        shaft(k, t, P(-0.03, sg * 0.075, -0.025), P(0.0, sg * 0.07, 0.0), [0.012 * sc, 0.014 * sc], mat, "quadrate",
              n=6)
        ramus = [P(-0.05, sg * 0.075, -0.035), P(0.06, sg * 0.055, -0.04), P(0.16, sg * 0.022, -0.035),
                 P(0.2, sg * 0.006, -0.032)]
        _sweep(k, t, ramus, [0.012 * sc, 0.014 * sc, 0.011 * sc, 0.01 * sc], mat, [(0.7, 1.3)] * 4, None, n=8,
               name="mandible")
        for j in range(16):                               # interlocking teeth
            u = 0.17 + 0.021 * j
            w = 0.017 if u < 0.44 else 0.024
            a = P(u, sg * w, -0.02)
            k.tube("tooth", a, a + (sd * sg * 0.008 - up * 0.022) * sc, 0.0035 * sc, teeth, radius_end=0.0,
                   parent=t, segs=4, bevel=False)
            b = P(u + 0.01, sg * w * 0.95, -0.035)
            k.tube("tooth", b, b + (sd * sg * 0.008 + up * 0.02) * sc, 0.0032 * sc, teeth, radius_end=0.0,
                   parent=t, segs=4, bevel=False)
    _sweep(k, t, [P(0.19, 0, -0.033), P(0.35, 0, -0.035), P(0.5, 0, -0.033)], [0.012 * sc, 0.011 * sc, 0.01 * sc],
           mat, [(1.4, 0.7)] * 3, None, n=8, name="symphysis")
    return P(0.52, 0, -0.015)


# ---------------------------------------------------------------------------------------------
def lamia(k, t, level, z0):
    """The lamia (6) or her skeleton round the soul heater (7) on the carriage; returns the
    middle head's nozzle mouth."""
    pts, rr = _body_path(z0)
    n = len(pts)
    necks = _necks()
    if level == 6:
        skin, sv = "b67_lamia_skin", "silver"
        _sweep(k, t, pts, rr, skin, [(1.08, 0.9)] * n, [DOWN] * n, n=20, name="body")
        for i in range(8, n - 4, 2):                     # silver spines down the back
            c = pts[i] + Vector((0, 0, rr[i] * 0.86))
            k.tube("dorsal_spine", c, c + Vector((0, -0.04, 0.05 + rr[i] * 0.25)), 0.012 + rr[i] * 0.05, sv,
                   radius_end=0.0, parent=t, segs=6, bevel=False)
        for g, e, w, toe in _legs(z0):
            _sweep(k, t, [g, g.lerp(e, 0.5) + Vector((0, 0, 0.03)), e], [0.09, 0.07, 0.055], skin, None,
                   [DOWN] * 3, n=12, name="upper_leg")
            _sweep(k, t, [e, e.lerp(w, 0.5), w], [0.055, 0.045, 0.04], skin, None, [DOWN] * 3, n=12, name="lower_leg")
            for j in range(5):                           # five clawed toes
                a = math.radians(-50 + 25 * j)
                d = Vector((toe.x * math.cos(a) - toe.y * math.sin(a), toe.x * math.sin(a) + toe.y * math.cos(a), 0))
                tip = w + d * 0.12 + Vector((0, 0, -0.02))
                k.tube("toe", w, tip, 0.016, skin, radius_end=0.01, parent=t, segs=6, bevel=False)
                k.tube("claw", tip, tip + d * 0.05 + Vector((0, 0, -0.012)), 0.01, sv, radius_end=0.0, parent=t,
                       segs=5, bevel=False)
        tips = []
        for npts, hd in necks:
            m = len(npts)
            _sweep(k, t, npts, [0.075 - 0.025 * i / (m - 1) for i in range(m)], skin, None, [DOWN] * m, n=14,
                   name="neck")
            tips.append(_head(k, t, npts[-1], hd, skin, sv, "ember", sv))
        _collar(k, t, sv)
        for sx in (-1, 1):                               # feed pipes from both pumps into her flanks
            k.hose("feed", [Vector((sx * 0.58, 0.35, z0 + 0.6)), Vector((sx * 0.45, 0.3, z0 + 0.62)),
                            Vector((sx * 0.25, 0.12, z0 + 0.4))], 0.03, sv, parent=t)
        return tips[1]
    # 7: the skeleton and the soul heater
    B = "silver_satin"
    _snake_column(k, t, pts, rr, [DOWN] * n, rib_from=int(n * 0.38), rib_to=n - 2, mat=B)
    for g, e, w, toe in _legs(z0):
        shaft(k, t, g, e, [0.03, 0.022, 0.02, 0.022, 0.028], B, "humerus_femur")
        shaft(k, t, e, w, [0.024, 0.018, 0.016, 0.018, 0.022], B, "radius_tibia")
        shaft(k, t, e + Vector((0, -0.02, 0)), w + Vector((0, -0.025, 0)), [0.016, 0.011, 0.01, 0.012], B,
              "ulna_fibula", n=8)
        ellipsoid(k, t, w, (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))), (0.035, 0.035, 0.025), B,
                  "carpus", subdiv=2)
        for j in range(5):
            a = math.radians(-50 + 25 * j)
            d = Vector((toe.x * math.cos(a) - toe.y * math.sin(a), toe.x * math.sin(a) + toe.y * math.cos(a), 0))
            tip = w + d * 0.12 + Vector((0, 0, -0.02))
            shaft(k, t, w, tip, [0.01, 0.007, 0.008], B, "digit", n=6)
            k.tube("claw", tip, tip + d * 0.05 + Vector((0, 0, -0.012)), 0.009, "gold_trim", radius_end=0.0, parent=t,
                   segs=5, bevel=False)
        ellipsoid(k, t, g.lerp(Vector((0, g.y, g.z + 0.08)), 0.5), (Vector((1, 0, 0)), Vector((0, 1, 0)),
                  Vector((0, 0, 1))), (0.12, 0.07, 0.02), B, "girdle", subdiv=2)
    # the soul heater inside the ribs: a glass furnace of souls in gold hoops
    c = Vector((0.0, -0.45, z0 + 0.22))
    ellipsoid(k, t, c, (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))), (0.18, 0.34, 0.15),
              "glass_clear", "heater_glass")
    soul = ellipsoid(k, t, c, (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))), (0.11, 0.25, 0.09),
                     "soul_core", "heater_souls")
    for y in (-0.25, 0.0, 0.25):
        r = 0.185 * math.sqrt(max(0.05, 1 - (y / 0.34) ** 2))
        k.torus("heater_hoop", r, 0.012, c + Vector((0, y, 0)), "gold_trim", rot=(math.pi / 2, 0, 0), parent=t,
                segs=24, tube_segs=5)
    k.hose("heater_pipe", [c + Vector((0, 0.32, 0.05)), Vector((0, 0.3, z0 + 0.55)), Vector((0, 0.4, 1.25))], 0.025,
           "gold_trim", parent=t)
    for sx in (-1, 1):
        k.hose("feed", [Vector((sx * 0.58, 0.35, z0 + 0.6)), Vector((sx * 0.4, 0.1, z0 + 0.45)),
                        c + Vector((sx * 0.16, 0.05, 0.02))], 0.025, "b67_platinum", parent=t)
    tips = []
    for npts, hd in necks:
        m = len(npts)
        _cervical_column(k, t, npts, 0.05, 0.036, B)
        o = npts[-1] + hd * 0.02
        tip = gharial(k, t, o, hd, 0.95, B, "soul_smoke")
        sd, up = _frame(hd)
        k.tube("nozzle", o + hd * 0.1 - up * 0.02, tip + hd * 0.02, 0.012, "gold_trim", parent=t, segs=8,
               bevel=False)
        tips.append(tip + hd * 0.02)
    _collar(k, t, "gold_trim", ring_r=0.115)
    return tips[1]


def _arc_samples(pts, n):
    """n points spaced evenly by arc length along the polyline pts, with unit tangents."""
    pts = [Vector(p) for p in pts]
    seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
    total = sum(seg)
    out = []
    for j in range(n):
        d, i = total * j / (n - 1), 0
        while i < len(seg) - 1 and d > seg[i]:
            d -= seg[i]
            i += 1
        f = min(1.0, d / max(seg[i], 1e-9))
        out.append((pts[i].lerp(pts[i + 1], f), (pts[i + 1] - pts[i]).normalized()))
    return out, total


def _cervical_column(k, t, pts, r0, r1, mat, count=11):
    """A thick neck of real cervical vertebrae (a crocodilian's: user 2026-12-01, thicker necks of
    vertebrae, anatomically right), chest end first. Each vertebra: a waisted procoelous centrum
    (cup in front, ball behind), the neural arch with a tall blade-like spine raked back, paired
    pre- and postzygapophyses overlapping the next vertebra, and paired cervical ribs (two heads
    off the centrum, a shaft running back along the neck under the next vertebra). The atlas
    nearest the skull is a short ring without ribs."""
    st, total = _arc_samples(pts, count + 1)
    L = total / count
    for i in range(count):
        a, ta = st[i]
        b, tb = st[i + 1]
        T = (b - a).normalized()
        U = Vector((0, 0, 1))
        U = (U - T * U.dot(T)).normalized()
        S = T.cross(U).normalized()
        r = r0 + (r1 - r0) * i / (count - 1)
        c = a.lerp(b, 0.5)
        atlas = i == count - 1
        h = L * (0.3 if atlas else 0.44)
        # the centrum: waisted spool, cup (wider) to the head end, ball to the chest end
        shaft(k, t, c - T * h, c + T * h, [r * 0.95, r * 0.78, r * 0.7, r * 0.78, r * 1.02], mat, "centrum", n=12)
        ellipsoid(k, t, c - T * (h + r * 0.18), (T, U, S), (r * 0.32, r * 0.72, r * 0.72), mat, "condyle", subdiv=2)
        if atlas:
            k.torus("atlas_ring", r * 0.95, r * 0.22, c + U * r * 0.55, mat, rot=T.to_track_quat("Z", "Y").to_euler(),
                    parent=t, segs=16, tube_segs=5)
            continue
        # neural arch and the blade of the spine, raked toward the chest
        for sg in (1, -1):
            shaft(k, t, c + S * sg * r * 0.55 + U * r * 0.35, c + S * sg * r * 0.3 + U * r * 1.15,
                  [r * 0.26, r * 0.22, r * 0.2], mat, "neural_arch", n=8)
        ellipsoid(k, t, c + U * r * 1.75 - T * L * 0.08, (T, U, S), (L * 0.3, r * 0.75, r * 0.14), mat,
                  "neural_spine", subdiv=2)
        for sg in (1, -1):
            # zygapophyses: the front pair reaches forward, the back pair reaches over the next joint
            q = c + S * sg * r * 0.62 + U * r * 0.95
            shaft(k, t, q, q + T * L * 0.55 + S * sg * r * 0.05, [r * 0.2, r * 0.15], mat, "prezygapophysis", n=6)
            shaft(k, t, q, q - T * L * 0.55 + S * sg * r * 0.05, [r * 0.2, r * 0.15], mat, "postzygapophysis", n=6)
            # the cervical rib: two heads (para- and diapophysis) and a shaft along the neck
            head = c + S * sg * r * 1.25 - U * r * 0.55 + T * L * 0.25
            shaft(k, t, c + S * sg * r * 0.6 - U * r * 0.45, head, [r * 0.24, r * 0.2], mat, "parapophysis", n=6)
            shaft(k, t, c + S * sg * r * 0.7 + U * r * 0.2, head, [r * 0.2, r * 0.17], mat, "diapophysis", n=6)
            shaft(k, t, head + T * L * 0.12, head - T * L * 0.75 - U * r * 0.15,
                  [r * 0.22, r * 0.3, r * 0.22, r * 0.12], mat, "cervical_rib", n=8)


def _collar(k, t, mat, ring_r=0.085):
    """The post in front of her chest with the triple collar the necks pass through."""
    rings = []
    for (npts, hd) in _necks():
        p = min(npts, key=lambda q: abs(q.y - 0.62))
        rings.append((npts, p))
    zy = min(p.z for _, p in rings) - 0.14
    k.beam("collar_post", Vector((0, 0.66, 0.46)), Vector((0, 0.66, zy)), (0.12, 0.12), "stone_jet", parent=t)
    k.beam("collar_yoke", Vector((-0.16, 0.64, zy + 0.02)), Vector((0.16, 0.64, zy + 0.02)), (0.05, 0.05), mat,
           parent=t, bevel=False)
    for npts, p in rings:
        d = (npts[min(len(npts) - 1, npts.index(p) + 1)] - p).normalized()
        k.torus("collar_ring", ring_r, 0.02, p, mat, rot=d.to_track_quat("Z", "Y").to_euler(), parent=t, segs=20,
                tube_segs=5)
        k.beam("collar_arm", p - Vector((0, 0, 0.08)), Vector((p.x * 0.6, 0.64, zy + 0.02)), (0.03, 0.03), mat, parent=t,
               bevel=False)


# ---------------------------------------------------------------------------------------------
def platform_myth(k, root, level):
    """6: a square floor of black stone with a silver edge, the carriage's track a ring of silver
    scales. 7: the same floor, the track a ring of great vertebrae. Lamia bones in the soil round it."""
    k.box("floor", (2.8, 2.6, 0.2), (0, 0, 0.1), "stone_jet", parent=root, bevel=0.02)
    k.box("floor_edge", (2.84, 2.64, 0.03), (0, 0, 0.2), "silver" if level == 6 else "b67_platinum", parent=root,
          bevel=0.006)
    if level == 7:  # 7: a platinum plate framed in gold
        for sx in (-1, 1):
            k.box("floor_rim", (0.08, 2.68, 0.05), (sx * 1.38, 0, 0.22), "gold_trim", parent=root, bevel=0.008)
            k.box("floor_rim", (2.68, 0.08, 0.05), (0, sx * 1.28, 0.22), "gold_trim", parent=root, bevel=0.008)
    k.cylinder("swivel_post", 0.16, 0.2, (0, 0, 0.2), "silver", segs=16, parent=root)
    if level >= 6:
        k.torus("track", 1.05, 0.04, (0, 0, 0.23), "silver", parent=root, segs=56, tube_segs=6)
        for j in range(36):
            a = 2 * math.pi * j / 36
            n_ = Vector((math.cos(a), math.sin(a), 0))
            ellipsoid(k, root, n_ * 1.05 + Vector((0, 0, 0.22)), (n_, Vector((-n_.y, n_.x, 0)), Vector((0, 0, 1))),
                      (0.07, 0.1, 0.03), "silver", "scale", subdiv=2)
    else:
        k.torus("track", 1.05, 0.05, (0, 0, 0.23), "silver_satin", parent=root, segs=56, tube_segs=6)
        for j in range(24):
            a = 2 * math.pi * j / 24
            n_ = Vector((math.cos(a), math.sin(a), 0))
            ellipsoid(k, root, n_ * 1.05 + Vector((0, 0, 0.24)), (n_, Vector((-n_.y, n_.x, 0)), Vector((0, 0, 1))),
                      (0.07, 0.09, 0.05), "silver_satin", "knuckle", subdiv=2)
    m = "silver" if level == 6 else "gold_trim"
    k.cylinder("traverse_ring", 0.42, 0.05, (0, 0, 0.21), m, segs=40, parent=root)
    _lamia_bones(k, root, level)


def fuel_myth(k, root, level, c):
    """6: black stone jars with silver bands. 7: obsidian jars with gold bands beside a gharial's
    skull."""
    from .greekfire import _amphora
    band = "silver" if level == 6 else "gold_trim"
    for i, off in enumerate(((0, 0), (0.42, 0.1), (-0.36, 0.2))):
        p = c + Vector((off[0], off[1], 0.0))
        _amphora(k, root, p, 0.17, "stone_jet")
        k.torus("jar_band", 0.172, 0.014, p + Vector((0, 0, 0.42)), band, parent=root, segs=20, tube_segs=4)
    if level == 7:
        gharial(k, root, c + Vector((0.05, 0.45, 0.06)), Vector((1, 0.3, 0)), 1.2, "silver_satin")


def _lamia_bones(k, root, level):
    """Bones of lamias half in the soil: small at 6, a great one with its long skull at 7."""
    from .trebuchet import ground_spot

    def at(r, turn):
        q = ground_spot(r, turn)
        return Vector((q.x, q.y, 0))
    big = level == 7
    for r, turn, L, rad in (((2.05, 80, 1.1 if big else 0.7, 0.09 if big else 0.06),
                             (2.1, -110, 1.3 if big else 0.8, 0.1 if big else 0.06))):
        c = at(r, turn)
        tg = Vector((-c.y, c.x, 0)).normalized()
        pts = [c + tg * (-L / 2 + L * i / 14) + c.normalized() * 0.12 * math.sin(2.5 * i / 14 * math.pi)
               + Vector((0, 0, 0.02)) for i in range(15)]
        _snake_column(k, root, pts, [rad] * 15, [DOWN] * 15, rib_from=3, rib_to=13, mat="silver_satin")
    q = at(2.25 if big else 2.1, 160)
    d = Vector((-q.y, q.x, 0)).normalized()
    gharial(k, root, q - d * 0.4 * (1.5 if big else 0.8) + Vector((0, 0, 0.03)), d, 1.5 if big else 0.8,
            "silver_satin", "soul_smoke" if big else None)
