"""Стоманени пчели (game id bees): the last gun. The gun IS a Thracian phiale (user 2026-11-23):
a huge shallow libation bowl with a central omphalos, its inside covered with rows of bosses
that line up into a swirling spiral (like the Panagyurishte gold phiale, whose staggered rows of
acorns and heads read as curving arms). Each boss is one "bee": a self-guided dart-drone that
lifts off and flies at its target; new ones rise from inside the bowl into the empty sockets
for the next volley. Nothing aims or turns.

Grounding: phiale mesomphalos (shallow bowl, central navel boss, repousse rows). Panagyurishte
gold phiale (early 3rd c. BC, Plovdiv): concentric rows of acorns and heads round rosettes.
Phiale of Achyris / Met 62.11.1: three rings of 36 acorns and an inner ring of beechnuts, bees
between, 23 cm across, 4 cm high (height ~ 1/6 of the diameter).

The bees are laid out as a sunflower's seeds (golden-angle spiral), so they form the round
swirling arms the user asked for. Each level's bees take a colour that stands out against it.

Look per level (1 steel, then each more beautiful):
  1  forged steel, convex side up (user: not a cup, gently swelling in the middle) on a riveted
     steel plinth; polished copper bees with brass tips; a riveted omphalos
  2  dark bronze, bright silver bees, a beaded silver rim, silver bands, a rosette on the omphalos
  3  dark polished steel (user 2026-11-23), glowing blue bees, chrome rim, bands and beads
  4-5  to come

Returns (root, turret); the turret is an empty with nothing on it (kept for the renderer).
"""
import math
import os

from mathutils import Euler, Matrix, Vector

from .. import materials_photoreal as mp
from ..geo import Kit
from .trebuchet import _ball, ground_spot
from ._glasskit import limb

LEVELS = (1, 2, 3, 4, 5, 6, 7)
FRAME_M = 12.0
TARGET_Z = 1.2
SPRITE_FRAME_M = 16.0     # 6-7 float high in their rings (levels 1-5 were baked at 13 m; each level is trimmed and anchored)
FOOTPRINT_M = 5.6        # 3x3 tiles of 4 m

RB = 2.55                # radius at the rim
ZB = 1.0                 # height of the rim edge above the ground (a thick, heavy body)
DOME = 0.8               # how far the middle swells up above the rim (gently convex, not a cup)
WALL = 0.07
ROWS = (0.95, 1.27, 1.57, 1.85, 2.1, 2.32)    # radii of the rows of bosses
PER_ROW = 24
TWIST = 0.55             # each row turns this share of a step: the rows line up into spiral arms

# the bees take a colour that stands out against each level's phiale
# levels 1-3 stand firmly on the ground and look plain, no magic (user 2026-11-24)
STYLE = {
    1: dict(bowl="granite_grey", boss="flint_white", tip="flint_white", foot="granite_grey", rim="granite_grey",
            omph="granite_grey", band=None, beads=False, petal="granite_grey"),
    2: dict(bowl="granite_dark", boss="basalt_black", tip="basalt_black", foot="granite_dark", rim="granite_dark",
            omph="granite_dark", band=None, beads=False, petal="granite_dark"),
    3: dict(bowl="silver_satin", boss="obsidian", tip="obsidian", foot="steel_polished", rim="steel_polished",
            omph="steel_polished", band="silver", beads=True, petal="silver"),
}
# body per level: rim height, swell, plinth top, rim lip radius; 2-3 are especially massive
GEOM = {1: dict(zb=1.0, dome=0.8, pz=0.24, lip=0.15), 2: dict(zb=1.35, dome=0.85, pz=0.56, lip=0.2),
        3: dict(zb=1.35, dome=0.85, pz=0.56, lip=0.2), 4: dict(zb=1.0, dome=0.8, pz=0.24, lip=0.15),
        5: dict(zb=1.0, dome=0.8, pz=0.24, lip=0.15),
        # 6-7 (user 2026-12-01): bigger, the swell rounder (no point) so it reaches much higher
        6: dict(zb=1.25, dome=1.55, pz=0.56, lip=0.2, se=0.72), 7: dict(zb=1.3, dome=1.75, pz=0.56, lip=0.22, se=0.68)}
SE = 1.3                 # shape of the swell: lower is rounder (6-7)
PZ, LIP = 0.24, 0.15
# levels 4-5: two directions to choose from (sketches, user 2026-11-23); BEES_DIR=A or B
DIR = os.environ.get("BEES_DIR", "B")         # B chosen 2026-11-23
STYLE_DIR = {
    ("A", 4): dict(bowl="silver", boss="bee_amber", tip="gold_trim", foot="stone_white", rim="gold_trim",
                   omph="silver", band="gold_trim", beads=True, petal="gold_trim"),
    ("A", 5): dict(bowl="gold_trim", boss="bee_garnet", tip="gold_trim", foot="stone_white", rim="gold_trim",
                   omph="gold_trim", band="garnet", beads=True, petal="garnet"),
    ("B", 4): dict(bowl="lapis", boss="bee_sun", tip="gold_trim", foot="stone_dark", rim="gold_trim",
                   omph="gold_trim", band="gold_trim", beads=True, petal="gold_trim"),
    ("B", 5): dict(bowl="gold_trim", boss="bee_violet", tip="silver", foot="stone_white", rim="silver",
                   omph="gold_trim", band="silver", beads=True, petal="bee_violet"),
    # 6-7 keep L5's white-violet harmony on a dark ground (user 2026-12-01 16:50, 17:22): a white porcelain
    # dome with violet bees in black obsidian sockets, black rim; silver (6) or gold (7) bands
    ("B", 6): dict(bowl="porcelain", boss="bee_violet", tip="silver", foot="stone_jet", rim="obsidian",
                   omph="obsidian", band="silver", beads=True, petal="bee_violet"),
    ("B", 7): dict(bowl="porcelain", boss="bee_violet", tip="gold_trim", foot="stone_jet", rim="obsidian",
                   omph="obsidian", band="gold_trim", beads=True, petal="bee_violet"),
}
for _l in (6, 7):
    STYLE_DIR[("A", _l)] = STYLE_DIR[("B", _l)]
# (lift above the ground, scale, tilt toward the camera) of the phiale per direction and level
POSE = {("A", 4): (1.9, 0.8, 0.0), ("A", 5): (1.6, 0.8, 0.0), ("B", 4): (2.3, 0.78, 0.18),
        ("B", 5): (2.3, 0.8, 0.0)}


def style_for(level, d=None):
    d = d or DIR
    return STYLE_DIR[(d, level)] if level >= 4 else STYLE[level]


def build(style, level=1):
    global ZB, DOME, PZ, LIP, SE
    G = GEOM[level]
    ZB, DOME, PZ, LIP, SE = G["zb"], G["dome"], G["pz"], G["lip"], G.get("se", 1.3)
    k = Kit(style)
    s = style_for(level)
    if level >= 6:
        from ._beeshoro import build_horo
        return build_horo(k, level, s)
    root = k.empty("bees")
    mp.set_reference(root)
    turret = k.empty("turret", (0, 0, 0), parent=root)     # nothing turns; kept for the renderer
    turret["node"] = "turret"
    lift, sc, tilt = POSE.get((DIR, level), (0.0, 1.0, 0.0))
    g = k.empty("phiale", (0, 0, lift), parent=root)
    g.scale = (sc, sc, sc)
    if tilt:
        g.rotation_euler = Matrix.Rotation(tilt, 3, Vector((1, 1, 0)).normalized()).to_euler()
    if lift == 0:
        _foot(k, root, level, s)
    _bowl(k, g, level, s, under=lift > 0)
    _omphalos(k, g, level, s)
    BEES.clear()
    _bosses(k, g, level, s, reg=BEES)
    top = lift + sc * (surf(0) + 0.31)
    if level >= 4:
        {"A": _libation, "B": _heavens}[DIR](k, root, level, s, lift, sc, top)
    m = k.empty("muzzle", (0, 0, top + 0.1), parent=turret)
    m["marker"] = "muzzle"
    return root, turret


def ground(level):
    from ..terrain import Patch
    return Patch(r_solid=FOOTPRINT_M - 1.6, r_out=FOOTPRINT_M - 0.8, r_bare=3.0, seed=91, ragged=0.5)


def surf(r):
    """Height of the top at radius r: a gentle swell, rounder in the middle, flatter to the rim."""
    t = min(1.0, r / RB)
    return ZB + DOME * (1 - t * t) ** SE


def _slope(r):
    e = 0.01
    return math.atan2(surf(r + e) - surf(r - e), 2 * e)


def _lathe_z(k, root, name, prof, mat, segs=96):
    e = k.empty(name + "_axis", (0, 0, 0), parent=root)
    e.rotation_euler = (math.pi / 2, 0, 0)          # lathe +Y -> world +Z
    return k.lathe(name, [(z, r) for r, z in prof], mat, segs=segs, parent=e, outline=False)


def _foot(k, root, level, s):
    """The plinth the phiale stands on: 1 one low stone drum; 2 two courses of big dressed blocks;
    3 a two-tier forged steel base with heavy bolts and a silver band."""
    if level == 1:
        k.cylinder("foot", RB - 0.05, PZ, (0, 0, 0), s["foot"], segs=64, radius_top=RB - 0.15, parent=root,
                   bevel=0.03)
        return
    tiers = ((RB + 0.22, 0.0, 0.3), (RB + 0.06, 0.3, PZ - 0.3))
    if level == 2:
        for t, (r, z0, h) in enumerate(tiers):              # rings of dressed blocks, joints staggered
            n = 18 - 2 * t
            k.cylinder("foot_core", r - 0.4, h, (0, 0, z0), s["foot"], segs=n, parent=root, bevel=0.01)
            for i in range(n):
                a = 2 * math.pi * (i + 0.5 * t) / n
                w = 2 * math.pi * r / n - 0.03
                k.box("block", (0.5, w, h - 0.01), ((r - 0.25) * math.cos(a), (r - 0.25) * math.sin(a), z0 + h / 2),
                      s["foot"], rot=(0, 0, a), parent=root, bevel=0.03)
        return
    for t, (r, z0, h) in enumerate(tiers):                  # forged steel tiers
        k.cylinder("foot", r, h, (0, 0, z0), s["foot"], segs=96, radius_top=r - 0.04, parent=root, bevel=0.03)
        n = 48 - 8 * t
        for i in range(n):
            a = 2 * math.pi * i / n
            _ball(k, root, ((r + 0.005) * math.cos(a), (r + 0.005) * math.sin(a), z0 + h * 0.5), 0.045,
                  s["foot"], subdiv=2)
    k.torus("foot_band", RB + 0.23, 0.035, (0, 0, 0.3), s["band"], parent=root, segs=96, tube_segs=6)


def _bowl(k, root, level, s, under=False):
    """The phiale itself, convex side up and thick: the swelling top, a heavy rolled rim, a deep
    bulging side going down to the plinth."""
    n = 48
    top = [(RB * i / n, surf(RB * i / n)) for i in range(n + 1)]
    zr = surf(RB)
    L = LIP / 0.15
    mid = 0.5 * (zr - 0.42 * L + PZ + 0.18)
    side = [(RB + 0.1 * L, zr - 0.06 * L), (RB + 0.15 * L, zr - 0.2 * L), (RB + 0.1 * L, zr - 0.34 * L),  # rolled rim
            (RB + 0.02, zr - 0.42 * L), (RB + 0.06, mid), (RB + 0.03, PZ + 0.18),                       # bulging side
            (RB - 0.12, PZ), (0.001, PZ)]
    if under:                                        # seen from below: a shallow rounded belly
        side = side[:-2] + [(RB - 0.2, 0.3), (1.8, 0.2), (1.0, 0.1), (0.001, 0.06)]
    _lathe_z(k, root, "phiale", [(max(r, 0.001), z) for r, z in top + side], s["bowl"])
    k.torus("rim_lip", RB + 0.06 * L, LIP, (0, 0, zr - 0.18 * L), s["rim"], parent=root, segs=96, tube_segs=12)
    mid = mid if not under else 0.62
    k.torus("side_band", RB + 0.07, 0.045, (0, 0, mid), s["rim"], parent=root, segs=96, tube_segs=6)
    if level == 3:
        for i in range(48):                          # heavy bolts round the side band
            a = 2 * math.pi * i / 48
            _ball(k, root, ((RB + 0.11) * math.cos(a), (RB + 0.11) * math.sin(a), mid), 0.045, s["foot"], subdiv=2)
    if s["beads"]:
        for i in range(120):                         # a beaded rim
            a = 2 * math.pi * i / 120
            _ball(k, root, ((RB - 0.06) * math.cos(a), (RB - 0.06) * math.sin(a), surf(RB - 0.06) + 0.01), 0.035,
                  s["rim"], subdiv=1)
        for i in range(96):                          # and beads on the side band
            a = 2 * math.pi * i / 96
            _ball(k, root, ((RB + 0.12) * math.cos(a), (RB + 0.12) * math.sin(a), mid), 0.04, s["rim"], subdiv=1)
    if s["band"]:                                    # thin raised bands between the rows
        edges = [0.62, 2.47]
        for r in edges:
            k.torus("row_band", r, 0.014, (0, 0, surf(r) + 0.006), s["band"], parent=root, segs=96, tube_segs=5)


def _omphalos(k, root, level, s):
    """The navel boss in the middle, with a collar."""
    z = surf(0)
    o = _ball(k, root, (0, 0, z), 0.5, s["omph"], subdiv=4)
    o.scale = (1.0, 1.0, 0.62)
    k.torus("omph_collar", 0.53, 0.05, (0, 0, z + 0.02), s["rim"], parent=root, segs=48, tube_segs=6)
    if level >= 6:                                   # 6-7: a low round navel, no point
        o.scale = (1.0, 1.0, 0.36)
        for i in range(16):
            a = 2 * math.pi * i / 16
            _ball(k, root, (0.4 * math.cos(a), 0.4 * math.sin(a), z + 0.07), 0.04, s["petal"], subdiv=1)
    elif level <= 2:
        k.cylinder("omph_cap", 0.14, 0.05, (0, 0, z + 0.3), s["omph"], segs=24, parent=root)
    else:
        for i in range(12):                          # a rosette of petals on the navel
            a = 2 * math.pi * i / 12
            p = _ball(k, root, (0.22 * math.cos(a), 0.22 * math.sin(a), z + 0.27), 0.09, s.get("petal", s["boss"]),
                      subdiv=2)
            p.scale = (1.0, 0.5, 0.35)
            p.rotation_euler = (0, 0, a)
        _ball(k, root, (0, 0, z + 0.32), 0.09, s["tip"], subdiv=2)


def _boss_at(k, root, r, a, size, s, level, rise=0.0, name="bee"):
    """One bee in its socket at radius r, angle a: an almond boss lying along the bowl, its point
    toward the rim, a bright tip; `rise` < 0 sinks it into the socket (a new one coming up)."""
    d = Vector((math.cos(a), math.sin(a), 0))
    p = d * r + Vector((0, 0, surf(r)))
    sl = _slope(r)
    k.torus("socket", size * 0.62, size * 0.1, p + Vector((0, 0, 0.005)), s["bowl"] if level == 1 else s["rim"],
            rot=(0, -sl, a), parent=root, segs=18, tube_segs=4)
    if rise <= -1:
        k.cylinder("socket_hole", size * 0.52, 0.02, p + Vector((0, 0, 0.003)), "bore", segs=18, rot=(0, -sl, a),
                   parent=root, bevel=False)
        return
    b = _ball(k, root, p + Vector((0, 0, size * 0.15 + rise * size * 0.5)), size * 0.5, s["boss"], subdiv=2)
    b.scale = (1.25, 0.8, 0.55)                      # almond: long along the radius
    b.rotation_euler = (0, -sl, a)
    tip = p + d * size * 0.48 + Vector((0, 0, size * 0.18 + rise * size * 0.5 + math.tan(sl) * size * 0.48))
    t = k.tube(name + "_tip", tip - d * size * 0.12, tip + d * size * 0.12, size * 0.12, s["tip"], radius_end=0.0,
               parent=root, segs=8, bevel=False)
    return b, t


def _bosses(k, root, level, s, reg=None):
    """The bees laid out as a sunflower is (Vogel's spiral: each one turned by the golden angle
    from the last, its distance growing with the count), so they line up into round spiral arms
    that swirl both ways about the omphalos; they grow toward the rim. A few sockets are empty and
    a few hold a new bee still rising from inside."""
    golden = math.pi * (3 - math.sqrt(5))
    r0, r1, n = 0.74, 2.38, 230
    for j in range(n):
        f = j / (n - 1)
        r = r0 + (r1 - r0) * f ** 0.72
        a = j * golden
        size = 0.13 + 0.09 * f
        h = (j * 7) % 23
        rise = -1 if h == 0 else (-0.6 if h == 5 else 0.0)
        objs = _boss_at(k, root, r, a, size, s, level, rise)
        if reg is not None and objs and rise == 0.0:
            reg.append(dict(j=j, f=f, r=r, a=a, size=size, objs=[(o, o.location.copy()) for o in objs],
                            mats=[(o, o.matrix_basis.copy()) for o in objs], parent=root))


ROUND_DIRS = 16            # a bee in flight is drawn by its heading, not tumbling (user 2026-12-05)
ROUND_FRAME_M = 2.0
ROUND_SCALE = 2.6          # flying bees drawn larger than the bosses so they read in flight (user 2026-12-05)
# wings per level: blades of the level's metal, or (5-7) violet light
WING = {1: "steel_polished", 2: "steel_polished", 3: "silver", 4: "gold_trim", 5: "bee_violet", 6: "bee_violet",
        7: "bee_violet"}


def build_round(k, parent, level):
    """One bee in flight along +Y: the almond boss of its level, its bright tip forward, two pairs of
    thin swept wings and a sting; drawn ROUND_SCALE times life size so it reads in the air."""
    s = style_for(level)
    g = k.empty("bee_fly", (0, 0, 0), parent=parent)
    g.scale = (ROUND_SCALE,) * 3
    b = _ball(k, g, (0, 0, 0), 0.12, s["boss"], subdiv=2)
    b.scale = (0.75, 1.3, 0.6)
    k.tube("bee_tip", (0, 0.11, 0.0), (0, 0.22, 0.0), 0.035, s["tip"], radius_end=0.0, parent=g, segs=8, bevel=False)
    k.tube("bee_sting", (0, -0.14, 0.0), (0, -0.22, 0.0), 0.02, s["tip"], radius_end=0.0, parent=g, segs=6, bevel=False)
    band = s.get("band") or s["tip"]
    k.torus("bee_band", 0.088, 0.012, (0, -0.03, 0), band, rot=(math.pi / 2, 0, 0), parent=g, segs=16, tube_segs=4)
    for sd in (1, -1):
        for i, (ln, w, sw) in enumerate(((0.3, 0.11, 0.3), (0.2, 0.075, 0.75))):
            a = -sd * sw                                  # swept back
            c = Vector((sd * 0.07, 0.03 - i * 0.05, 0.06)) + Vector((math.cos(a), math.sin(a), 0)) * sd * ln * 0.5
            c.z += ln * 0.5 * math.sin(0.3)               # raised in a shallow V
            wg = _ball(k, g, c, 0.5, WING[level], subdiv=2)
            wg.scale = (ln, w, 0.008)
            wg.rotation_euler = Euler((0, -sd * 0.3, a), "YXZ") if False else (0, -sd * 0.3, a)


# -- levels 4-5, direction A "Възлияние": the phiale lifted by figures, a rhyton pours glowing honey
def _at(c, d, side, f=0.0, s_=0.0, z=0.0):
    return c + d * f + side * s_ + Vector((0, 0, z))


def _caryatid(k, root, c, d, mat, hold_z, kalathos=True):
    """A Sveshtari-like caryatid: a wide bell skirt, raised arms and a kalathos holding the phiale."""
    side = Vector((-d.y, d.x, 0))
    e = k.empty("cary_axis", c, parent=root)
    e.rotation_euler = (math.pi / 2, 0, 0)
    prof = [(0.001, 0), (0.52, 0), (0.5, 0.16), (0.38, 0.7), (0.25, 1.12), (0.19, 1.25), (0.23, 1.5),
            (0.18, 1.66), (0.08, 1.74), (0.001, 1.76)]
    k.lathe("cary", [(z, r) for r, z in prof], mat, segs=20, parent=e, outline=False)
    for i in range(14):                                       # the folds of the skirt
        a = 2 * math.pi * i / 14
        u = Vector((math.cos(a), math.sin(a), 0))
        k.tube("fold", c + u * 0.5 + Vector((0, 0, 0.02)), c + u * 0.24 + Vector((0, 0, 1.12)), 0.035, mat,
               radius_end=0.012, parent=root, segs=6, bevel=False)
    head = c + Vector((0, 0, 1.9))
    h = _ball(k, root, head, 0.13, mat, subdiv=2)
    h.scale = (1, 1, 1.15)
    _ball(k, root, head - d * 0.06 + Vector((0, 0, 0.03)), 0.12, mat, subdiv=2)      # hair
    if kalathos:
        k.cylinder("kalathos", 0.15, hold_z - head.z - 0.13, head + Vector((0, 0, 0.13)), mat, segs=16,
                   radius_top=0.24, parent=root)
    else:
        k.cylinder("polos", 0.12, 0.1, head + Vector((0, 0, 0.1)), mat, segs=16, radius_top=0.15, parent=root)
    hin = 0.08 if kalathos else -0.3                          # hands reach in to the rim
    for sg in (-1, 1):
        sh = c + side * sg * 0.2 + Vector((0, 0, 1.6))
        el = c + side * sg * 0.42 + d * (0.05 + hin * 0.3) + Vector((0, 0, 1.86))
        ha = c + side * sg * 0.33 + d * hin + Vector((0, 0, hold_z - 0.04))
        limb(k, root, [sh, el, ha], 0.07, 0.05, mat, segs=8)
        p = _ball(k, root, ha, 0.07, mat, subdiv=2)
        p.scale = (1, 1, 0.6)


def _horns(k, root, head, d, kind, mat, sz=1.0):
    side = Vector((-d.y, d.x, 0)) * sz
    up = Vector((0, 0, 1)) * sz
    d = d * sz
    for sg in (-1, 1):
        b = head + side * sg * 0.06 + up * 0.08
        if kind == "ram":                                     # curled
            pts = [b + side * sg * 0.04 * t + d * 0.12 * math.sin(t * 1.4) - up * 0.1 * (1 - math.cos(t * 1.4))
                   + up * 0.06 * t for t in (0, 0.6, 1.2, 1.8, 2.4, 3.0)]
            limb(k, root, pts, 0.045, 0.015, mat, segs=6)
        elif kind == "goat":                                  # swept back
            pts = [b, b + up * 0.14 - d * 0.04 + side * sg * 0.03, b + up * 0.24 - d * 0.16 + side * sg * 0.05,
                   b + up * 0.26 - d * 0.3 + side * sg * 0.06]
            limb(k, root, pts, 0.035, 0.008, mat, segs=6)
        else:                                                 # stag: a beam with tines
            pts = [b, b + up * 0.18 + side * sg * 0.08, b + up * 0.36 + side * sg * 0.16 - d * 0.06,
                   b + up * 0.5 + side * sg * 0.18 - d * 0.04]
            limb(k, root, pts, 0.025, 0.01, mat, segs=6)
            for i in (1, 2):
                limb(k, root, [pts[i], pts[i] + d * 0.1 + up * 0.08], 0.014, 0.005, mat, segs=5)


def _rhyton(k, root, head, d, kind, mat, pour_to, glow, sz=1.0):
    """A rhyton in the air: a horn cup whose tip is an animal head; glowing honey pours from its mouth."""
    up = Vector((0, 0, 1))
    mouth = head - d * 0.55 * sz + up * 0.6 * sz
    pts = [mouth, mouth + d * 0.08 * sz - up * 0.25 * sz, head - d * 0.22 * sz + up * 0.12 * sz, head - d * 0.06 * sz]
    limb(k, root, pts, 0.2 * sz, 0.09 * sz, mat, segs=14)
    k.torus("rhyton_lip", 0.2 * sz, 0.025 * sz, mouth, mat, rot=(0.5 * d.y, -0.5 * d.x, 0), parent=root, segs=24,
            tube_segs=6)
    for i, f in enumerate((0.2, 0.45)):                      # gilded bands round the horn
        q = pts[1].lerp(pts[2], f)
        k.torus("rhyton_band", (0.17 - 0.03 * i) * sz, 0.018 * sz, q, mat, rot=(0.9 * d.y, -0.9 * d.x, 0), parent=root,
                segs=20, tube_segs=5)
    h = _ball(k, root, head, 0.12 * sz, mat, subdiv=2)
    h.scale = (1.5, 0.85, 0.85)
    h.rotation_euler = (0, 0.5, math.atan2(d.y, d.x))
    snout = head + d * 0.17 * sz - up * 0.08 * sz
    k.tube("snout", head + d * 0.05 * sz, snout, 0.075 * sz, mat, radius_end=0.05 * sz, parent=root, segs=10,
           bevel=False)
    side = Vector((-d.y, d.x, 0))
    for sg in (-1, 1):
        k.tube("ear", head + (side * sg * 0.08 + up * 0.06) * sz, head + (side * sg * 0.17 + up * 0.1 - d * 0.04) * sz,
               0.025 * sz, mat, radius_end=0.005, parent=root, segs=5, bevel=False)
    _horns(k, root, head - d * 0.02 * sz, d, kind, mat, sz)
    k.tube("honey", snout, pour_to, 0.022 * sz, glow, radius_end=0.03 * sz, parent=root, segs=8, bevel=False)


def _stag(k, root, c, d, mat, hold):
    """A kneeling golden stag facing out; its antlers rise to cradle the rim."""
    side = Vector((-d.y, d.x, 0))
    up = Vector((0, 0, 1))
    yaw = math.atan2(d.y, d.x)
    b = _ball(k, root, c + up * 0.5, 0.36, mat, subdiv=3)
    b.scale = (1.55, 0.8, 0.78)
    b.rotation_euler = (0, 0, yaw)
    head = c + d * 0.86 + up * 1.18
    limb(k, root, [c + d * 0.38 + up * 0.62, c + d * 0.62 + up * 0.95, head - d * 0.05], 0.2, 0.11, mat, segs=12)
    h = _ball(k, root, head, 0.12, mat, subdiv=2)
    h.scale = (1.7, 0.85, 0.85)
    h.rotation_euler = (0, 0.35, yaw)
    k.tube("muzzle", head + d * 0.08, head + d * 0.24 - up * 0.08, 0.07, mat, radius_end=0.045, parent=root, segs=10,
           bevel=False)
    for sg in (-1, 1):
        k.tube("ear", head + side * sg * 0.07 + up * 0.06, head + side * sg * 0.2 + up * 0.1 - d * 0.05, 0.03, mat,
               radius_end=0.006, parent=root, segs=5, bevel=False)
        # folded legs
        limb(k, root, [c + d * 0.35 + side * sg * 0.16 + up * 0.32, c + d * 0.62 + side * sg * 0.17 + up * 0.08,
                       c + d * 0.25 + side * sg * 0.18 + up * 0.06], 0.07, 0.04, mat, segs=8)
        limb(k, root, [c - d * 0.38 + side * sg * 0.2 + up * 0.35, c - d * 0.12 + side * sg * 0.24 + up * 0.08,
                       c - d * 0.55 + side * sg * 0.24 + up * 0.06], 0.09, 0.04, mat, segs=8)
        # antlers: a beam rising up and out to the rim, with tines
        a0 = head + side * sg * 0.06 + up * 0.1
        tip = Vector((hold[0].x, hold[0].y, 0)) * 0 + hold[1 if sg > 0 else 0]
        mid1 = a0.lerp(tip, 0.33) + side * sg * 0.25 + up * 0.05
        mid2 = a0.lerp(tip, 0.66) + side * sg * 0.18 + up * 0.1
        pts = [a0, mid1, mid2, tip]
        limb(k, root, pts, 0.045, 0.025, mat, segs=8)
        for p, q in ((mid1, 0.22), (mid2, 0.2), (a0.lerp(mid1, 0.5), 0.16)):
            limb(k, root, [p, p + d * q * 0.6 + up * q + side * sg * 0.05], 0.025, 0.006, mat, segs=6)
    tail = _ball(k, root, c - d * 0.58 + up * 0.62, 0.07, mat, subdiv=1)


def _under_z(r, lift, sc):
    """World height of the phiale's belly at radius r (world) for the lifted pose."""
    rl = r / sc
    pts = [(0.001, 0.06), (1.0, 0.1), (1.8, 0.2), (RB - 0.2, 0.3), (RB + 0.03, 0.42)]
    for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
        if rl <= r1:
            return lift + sc * (z0 + (z1 - z0) * (rl - r0) / (r1 - r0))
    return lift + sc * 0.42


def _libation(k, root, level, s, lift, sc, top):
    stone = "stone_white"
    gold = "gold_trim"
    glow = s["boss"]
    k.cylinder("dais", RB + 0.15, 0.14, (0, 0, 0), stone, segs=64, radius_top=RB, parent=root, bevel=0.02)
    if level == 4:
        for i in range(3):                                    # three caryatids lift it
            a = 2 * math.pi * i / 3 + math.pi / 6
            d = Vector((math.cos(a), math.sin(a), 0))
            _caryatid(k, root, d * 2.3 + Vector((0, 0, 0.14)), d, stone, lift + sc * (surf(RB) - 0.34),
                      kalathos=False)
        k.cylinder("altar", 0.75, 0.5, (0, 0, 0.14), stone, segs=40, radius_top=0.68, parent=root, bevel=0.02)
        k.torus("altar_channel", 0.5, 0.04, (0, 0, 0.64), glow, parent=root, segs=40, tube_segs=6)
        k.tube("drip", (0, 0, _under_z(0, lift, sc)), (0, 0, 0.64), 0.018, glow, radius_end=0.03, parent=root,
               segs=8, bevel=False)
        k.cylinder("honey_pool", 0.3, 0.012, (0, 0, 0.64), glow, segs=24, parent=root, bevel=False)
        d = Vector((1, -1, 0)).normalized()                   # a stag rhyton above the navel, pouring
        _rhyton(k, root, Vector((0, 0, top + 1.0)) - d * 0.45, d, "stag", gold, Vector((0, 0, top - 0.02)), glow,
                sz=1.9)
    else:
        n = 4
        for i in range(n):                                    # four kneeling stags carry it on their antlers
            a = 2 * math.pi * i / n + math.pi / 4
            d = Vector((math.cos(a), math.sin(a), 0))
            side = Vector((-d.y, d.x, 0))
            r = 2.0
            hold = [d * r + side * sg * 0.45 + Vector((0, 0, _under_z(r, lift, sc) - 0.02)) for sg in (-1, 1)]
            hold = [hold[0], hold[1]]
            _stag(k, root, d * 1.62 + Vector((0, 0, 0.14)), d, gold, hold)
        for i in range(48):                                   # a pebble rosette in gold and garnet on the dais
            a = 2 * math.pi * i / 48
            for rr in (0.6, 1.0, 1.4):
                p = _ball(k, root, (rr * math.cos(a + rr), rr * math.sin(a + rr), 0.14), 0.06,
                          "garnet" if (i + int(rr * 10)) % 2 else gold, subdiv=1)
                p.scale = (1, 1, 0.4)
        for i in range(72):                                   # garnet cells set round the rim
            a = 2 * math.pi * i / 72
            r = (RB + 0.1) * sc
            k.box("cell", (0.08, 0.12, 0.05), (r * math.cos(a), r * math.sin(a), lift + sc * (surf(RB) - 0.02)),
                  "garnet", rot=(0, 0, a), parent=root, bevel=False)
        for i, kind in enumerate(("ram", "stag", "goat")):   # three rhyta fly round and pour inward
            a = 2 * math.pi * i / 3 - math.pi / 4
            u = Vector((math.cos(a), math.sin(a), 0))
            head = u * 1.75 + Vector((0, 0, top + 0.55))
            _rhyton(k, root, head, -u, kind, gold, u * 0.8 + Vector((0, 0, lift + sc * surf(1.0) + 0.05)), glow,
                    sz=1.5)
        golden = math.pi * (3 - math.sqrt(5))
        for j in range(26):                                   # a crown of bees spiralling up from the navel
            f = j / 25
            a = j * golden * 2.2
            r = 0.45 + 0.55 * f
            p = Vector((r * math.cos(a), r * math.sin(a), top + 0.15 + 1.1 * f))
            _flier(k, root, p, Vector((-math.sin(a), math.cos(a), 0.35)), glow, gold, 0.09)


def _flier(k, root, p, t, mat, tip, size):
    """A bee in the air heading along t."""
    t = t.normalized()
    b = _ball(k, root, p, size, mat, subdiv=2)
    b.scale = (1.4, 0.8, 0.6)
    b.rotation_euler = t.to_track_quat('X', 'Z').to_euler()
    k.tube("bee_tip", p + t * size * 1.1, p + t * size * 1.9, size * 0.3, tip, radius_end=0.0, parent=root, segs=6,
           bevel=False)


# -- levels 4-5, direction B "Небесна": the phiale floats in a sun wheel of orbits, bees circling
def _orbit(k, root, c, R, rot, mat, bee, tip, nb, rays=0, seed=0):
    k.torus("orbit", R, 0.03, c, mat, rot=rot, parent=root, segs=160, tube_segs=6)
    M = Euler(rot).to_matrix()
    u, v = M @ Vector((1, 0, 0)), M @ Vector((0, 1, 0))
    for i in range(rays):                                     # short sun rays outward
        a = 2 * math.pi * i / rays
        w = u * math.cos(a) + v * math.sin(a)
        k.tube("ray", c + w * (R + 0.04), c + w * (R + (0.32 if i % 2 else 0.2)), 0.035, mat, radius_end=0.0,
               parent=root, segs=6, bevel=False)
    for i in range(nb):                                       # bees flying along the orbit
        a = 2 * math.pi * (i + 0.37 * seed) / nb + 0.05 * math.sin(i * 2.3)
        w = u * math.cos(a) + v * math.sin(a)
        t = -u * math.sin(a) + v * math.cos(a)
        _flier(k, root, c + w * (R + 0.09 * math.sin(i * 1.7)) + (M @ Vector((0, 0, 0.08 * math.cos(i * 2.9)))), t,
               bee, tip, 0.08)


def _heavens(k, root, level, s, lift, sc, top):
    gold = "gold_trim"
    stone = s["foot"]
    glow = s["boss"]
    k.cylinder("dais", 2.75 if level == 5 else 2.3, 0.3, (0, 0, 0), stone, segs=64,
               radius_top=2.62 if level == 5 else 2.15, parent=root, bevel=0.03)
    k.torus("dais_wheel", 1.7, 0.035, (0, 0, 0.3), gold, parent=root, segs=96, tube_segs=6)
    for i in range(12):                                       # a sun wheel inlaid in the dais
        a = 2 * math.pi * i / 12
        k.beam("spoke", (0.55 * math.cos(a), 0.55 * math.sin(a), 0.31), (1.7 * math.cos(a), 1.7 * math.sin(a), 0.31),
               (0.06, 0.02), gold, parent=root)
    k.cylinder("stump", 0.5, 0.3, (0, 0, 0.3), stone, segs=24, radius_top=0.4, parent=root, bevel=0.03)
    k.cylinder("stump_cap", 0.42, 0.06, (0, 0, 0.6), gold, segs=24, parent=root)
    low = _under_z(0, lift, sc)
    k.tube("light", (0, 0, 0.66), (0, 0, low), 0.05, glow, parent=root, segs=12, bevel=False)
    mid = lift + sc * 0.9
    if level == 4:
        _orbit(k, root, Vector((0, 0, 1.1)), 2.6, (0, 0, 0), gold, glow, gold, 36, rays=32)
        _orbit(k, root, Vector((0, 0, mid + 0.2)), 2.5, (1.0, 0, 0.8), gold, glow, gold, 24, seed=1)
    else:
        # a second, smaller phiale floats upside down above, mirroring the first: the bees spiral between
        g2z = top + 0.85 + 0.5 * (surf(0) + 0.31)
        g2 = k.empty("phiale_up", (0, 0, g2z), parent=root)
        g2.scale = (0.5, 0.5, 0.5)
        g2.rotation_euler = (math.pi, 0, 0)
        _bowl(k, g2, level, s, under=True)
        _omphalos(k, g2, level, s)
        _bosses(k, g2, level, s)
        k.tube("light_mid", (0, 0, top), (0, 0, g2z - 0.5 * (surf(0) + 0.31)), 0.06, glow, parent=root, segs=12,
               bevel=False)
        def back(r):                                          # world height of the upper bowl's back
            return g2z - 0.5 * _under_z(r / 0.5, 0, 1.0) + 0.015
        for i in range(24):                                   # a gold sun of rays on its back
            a = 2 * math.pi * i / 24
            u = Vector((math.cos(a), math.sin(a), 0))
            r1 = 1.2 if i % 2 else 0.95
            k.beam("sun_ray", u * 0.28 + Vector((0, 0, back(0.28))), u * r1 + Vector((0, 0, back(r1))),
                   (0.07, 0.035), gold, section_end=(0.015, 0.02), parent=root)
        b = _ball(k, root, (0, 0, back(0) + 0.02), 0.24, gold, subdiv=3)
        b.scale = (1, 1, 0.45)
        for i in range(12):
            a = 2 * math.pi * i / 12
            _ball(k, root, (0.34 * math.cos(a), 0.34 * math.sin(a), back(0.34) + 0.02), 0.045, glow, subdiv=2)
        _ball(k, root, (0, 0, back(0) + 0.13), 0.07, glow, subdiv=2)
        for j in range(34):                                   # the bee helix between the two bowls
            f = j / 33
            a = j * 0.62
            r = 0.55 + 0.5 * math.sin(f * math.pi)
            _flier(k, root, Vector((r * math.cos(a), r * math.sin(a), top + 0.1 + 0.75 * f)),
                   Vector((-math.sin(a), math.cos(a), 0.3)), glow, s["tip"], 0.07)
        # four maidens dance the horo round it, each in another hold and step; they never touch
        # the phiale, their magic holds it up
        for i, (pose, a) in enumerate((("W", -0.785), ("V", -0.785 - 1.35), ("belt", -0.785 + 1.35),
                                       ("shoulder", 2.36))):    # three on the side the camera sees
            d = Vector((math.cos(a), math.sin(a), 0))
            c = d * 2.45 + Vector((0, 0, 0.3))
            yaw = a + math.pi + 0.55                         # in toward the phiale, turned along the ring
            p = _maiden(k, root, c, yaw, pose, seed=i)
            for j, hnd in enumerate(p.hands):
                a2 = a + (j - 0.5) * 0.35
                end = Vector((math.cos(a2), math.sin(a2), 0)) * 1.6 + Vector((0, 0, _under_z(1.6, lift, sc) - 0.03))
                _magic(k, root, hnd, end, "magic_violet", seed=10 * i + j)
        c = Vector((0, 0, mid + 0.4))
        _orbit(k, root, c, 2.75, (0, 0, 0), gold, glow, s["tip"], 36, rays=40)
        _orbit(k, root, c, 2.55, (1.05, 0, 0.8), gold, glow, s["tip"], 22, seed=1)
        _orbit(k, root, c, 2.55, (-1.05, 0, 0.8), gold, glow, s["tip"], 22, seed=2)


# -- maidens (B5): real women from the MakeHuman body on a Rigify rig (SOP "Human figures")
# Bulgarian horo holds and steps (Handhold (dance), Bulgarian folk dance, Arizona folk dance
# text): V-hold hands down by the hips with a forward push, W-hold hands at shoulder height elbows
# bent, belt hold (na lesa: holding the neighbours' belts, left arm over right), shoulder hold
# (arms straight out to the sides); pravo steps right foot crossing in toward the centre,
# pajdushko lift-steps (hop), stamps. Hands: person space, x right, y front, z up, per height h.
HORO = {
    "W": dict(hands={"L": (-0.31, 0.13, 0.85), "R": (0.31, 0.13, 0.85)}, fingers=(0.25, 0.1, 1.0),
              feet={"R": (-0.13, 0.13, 0.0)}, twist=0.15, lean=0.04),
    "V": dict(hands={"L": (-0.36, 0.17, 0.5), "R": (0.36, 0.17, 0.5)}, fingers=(0.35, 0.3, -1.0),
              feet={"L": (0.02, 0.06, 0.12)}, twist=-0.1, lean=0.1),
    "belt": dict(hands={"L": (0.11, 0.2, 0.61), "R": (-0.11, 0.18, 0.585)}, fingers=(1.0, 0.2, -0.2),
                 feet={"R": (0.0, 0.14, 0.2)}, twist=0.2, lean=-0.02),
    "shoulder": dict(hands={"L": (-0.74, 0.04, 0.82), "R": (0.74, 0.04, 0.82)}, fingers=(1.0, 0.0, 0.05),
                     feet={"L": (-0.14, -0.03, 0.0)}, twist=-0.18, lean=0.0),
}


def _set_hand(p, sd, pt, fy, fz, curl=0.25):
    """hand_ik so the wrist sits by `pt` (armature space) with fingers along fy, thumb toward fz;
    fingers gently curved (open dancing hand)."""
    from .. import mhuman as mh
    rig = p.rig
    B = rig.pose.bones
    y = Vector(fy).normalized()
    z = Vector(fz)
    z = (z - y * z.dot(y)).normalized()
    x = y.cross(z)
    wrist = Vector(pt) - y * 0.075 * p.s
    F = Matrix((x, y, z)).transposed().to_4x4()
    F.translation = wrist
    hand_rest = rig.data.bones[f"ORG-hand.{sd}"].matrix_local
    ik = B[f"hand_ik.{sd}"]
    ik.matrix = F @ hand_rest.inverted() @ ik.bone.matrix_local
    for n in ("f_index", "f_middle", "f_ring", "f_pinky"):
        for j in range(3):
            fb = B[f"{n}.0{j + 1}.{sd}"]
            fb.rotation_quaternion = mh._q_local(fb, Matrix.Rotation(curl * (1 + 0.3 * j), 3, fb.bone.x_axis))


def _maiden(k, root, c, yaw, pose="W", seed=0, mats=None, h=None, fold_seed=None, hem=None):
    """A young woman in a long white linen chiton with a gold girdle, hair up in a knot, dancing
    the horo at c (her front turned to `yaw`), in one of the HORO holds and steps. She does not
    touch the phiale: her magic holds it up (see _magic). hem (a fraction of her height): the skirt ends
    at mid-calf and her shins and bare feet show (the horo of 6-7, user 2026-12-02); None = to the ground."""
    import numpy as np
    from .. import mhuman as mh
    e = k.empty("maiden", c, parent=root)
    e.rotation_euler = (0, 0, yaw - math.pi / 2)                   # her +Y looks along yaw
    h = h or 1.66 + 0.03 * ((seed * 7) % 3 - 1)
    m = dict(skin="skin_fair", linen="linen_white", gold="gold_trim", hair="hair_brown", eye=None)
    m.update(mats or {})
    p = mh.Person(k, e, name=f"maiden{seed}", height=h, shape=dict(sex="female", weight=0.42), skin=m["skin"])
    V = p.body.verts
    p._kd()
    dom = np.array([p._dom.get(i, ("", 0))[0] for i in range(len(V))])
    z = V[:, 2]
    waist = 0.615 * h
    under_arm = 0.79 * h
    trunk = np.isin(dom, ["DEF-spine.001", "DEF-spine.002", "DEF-spine.003"])
    bodice = trunk & (z > waist - 0.03) & (z < under_arm)
    p.shell("bodice", bodice, m["linen"], 0.008, iters=3)
    belt = trunk & (z > waist - 0.035) & (z < waist + 0.03)
    p.shell("girdle", belt, m["gold"], 0.016, iters=2, cover=False)
    # the skirt: a long gathered linen cone from the waist to the ground, its folds deepening at the hem
    legs = (z < waist + 0.02) & ~np.isin(dom, ["DEF-foot.L", "DEF-foot.R", "DEF-toe.L", "DEF-toe.R"])
    if hem:                                                    # knees, shins and ankles stay: the feet join the legs
        legs &= z > 0.42 * h
    hem_z = (hem or 0.0) * h
    p.covered |= legs
    arm = np.array([any(t in n for t in ("arm", "hand", "f_", "thumb", "palm", "shoulder")) for n in dom])

    def half(z0, z1):
        sl = V[(z > z0) & (z < z1) & ~arm]
        return np.abs(sl[:, 0]).max(), 0.5 * (sl[:, 1].max() - sl[:, 1].min()), -sl[:, 1].mean()
    wx, wy, cy = half(waist - 0.02, waist + 0.02)
    hx, hy, hcy = half(0.49 * h, 0.53 * h)
    nseg, rows = 128, 28
    verts, faces = [], []
    for j in range(rows + 1):
        t = j / rows                                           # 0 at the waist, 1 at the hem
        zz = hem_z + (waist + 0.01 - hem_z) * (1 - t)
        if t < 0.14:                                           # waist -> hips, close to the body
            u = t / 0.14
            sx, sy, yc = wx + (hx - wx) * u + 0.012, wy + (hy - wy) * u + 0.012, cy + (hcy - cy) * u
        else:                                                  # hips -> hem, falling a little wider
            u = (t - 0.14) / 0.86
            fx, fy = (0.62, 0.75) if hem else (0.32, 0.5)      # a mid-calf skirt flares wider: room for the steps
            sx, sy, yc = (hx + 0.015) * (1 + fx * u ** 1.3), (hy + 0.015) * (1 + fy * u ** 1.3), hcy
        fold = 0.003 + 0.022 * t ** 1.3
        for i in range(nseg):
            a = 2 * math.pi * i / nseg
            fs = seed if fold_seed is None else fold_seed
            f = fold * (0.6 * math.sin(9 * a + fs) + 0.4 * math.sin(14 * a + 2 * fs))
            verts.append(((sx + f) * math.cos(a), yc + (sy + f) * math.sin(a), max(zz, 0.0)))
    for j in range(rows):
        for i in range(nseg):
            a0, a1 = j * nseg + i, j * nseg + (i + 1) % nseg
            faces.append((a0, a1, a1 + nseg, a0 + nseg))
    sk = k.mesh(f"maiden{seed}_skirt", verts, faces)
    k._finish(sk, m["linen"], smooth=True, bevel=False, parent=p.g, outline=False)
    if hem:                                                    # the skirt moves with her legs as she steps
        p.skin_near(sk, k=12)
    # hair: a close cap over the scalp, gathered into a knot at the back
    eye = p.body.J("l-eye")
    head = dom == "DEF-spine.006"
    cap = head & ((z > eye.z + 0.035) | ((V[:, 1] > eye.y + 0.085) & (z > eye.z - 0.07)))
    p.shell("hair", cap, m["hair"], 0.012, iters=5, cover=True)
    hj = p.J("head")
    for off, r in (((0, -0.1, 0.1), 0.065), ((0, -0.07, 0.15), 0.05)):
        b = _ball(k, p.rig, p.to_arm(hj + Vector(off)), r, m["hair"], subdiv=2)
        p.attach(b, "DEF-spine.006")
    band = _ball(k, p.rig, p.to_arm(hj + Vector((0, -0.04, 0.115))), 0.012, m["gold"], subdiv=1)
    p.attach(band, "DEF-spine.006")
    if m["eye"]:
        p.eyes(white=m["eye"], iris=m["eye"])
    else:
        p.eyes()
    p.hide_covered()
    p.finish_skin(1)
    # pose: a horo hold and step, head lifted a little toward the phiale she holds up
    hp = HORO[pose]
    rig = p.rig
    B = rig.pose.bones
    L = rig.data.bones
    for pb in B:
        if pb.name in ("torso", "hips", "chest", "head", "neck") or pb.name.startswith(
                ("hand_ik", "foot_ik", "f_", "thumb")):
            pb.rotation_mode = "QUATERNION"
    B["chest"].rotation_quaternion = mh._q_local(B["chest"], Matrix.Rotation(hp["twist"], 3, "Z") @
                                                 Matrix.Rotation(-hp["lean"], 3, "X"))
    B["head"].rotation_quaternion = mh._q_local(B["head"], Matrix.Rotation(-0.3, 3, "X") @
                                                Matrix.Rotation(-0.6 * hp["twist"], 3, "Z"))
    for sd, dv in hp["feet"].items():
        pb = B[f"foot_ik.{sd}"]
        Mr = pb.bone.matrix_local.to_3x3()
        pb.location = Mr.inverted() @ p.to_arm(Vector(dv))
        if dv[2] > 0.05:                                       # a lifted foot points its toe down
            pb.rotation_quaternion = mh._q_local(pb, Matrix.Rotation(0.5, 3, "X"))
    bpy_update()
    fx, fyy, fzz = hp["fingers"]
    for sd, sx in (("L", -1), ("R", 1)):
        hx, hy, hz = hp["hands"][sd]
        pt = Vector((hx, hy, hz * h))
        fy = Vector((sx * fx, fyy, fzz)) if pose != "belt" else Vector((-sx * fx, fyy, fzz))
        _set_hand(p, sd, p.to_arm(pt), p.to_arm(fy), p.to_arm(Vector((0, 1.0, 0.3))))
    bpy_update()
    hands = []
    for sd in ("L", "R"):
        pb = B[f"DEF-hand.{sd}"]
        hands.append(rig.matrix_world @ ((pb.head + pb.tail) * 0.5))
    p.hands = hands
    p.e = e
    return p


def _magic(k, root, start, end, mat, seed=0, turns=1.6):
    """A flowing ribbon of light from a dancer's hand up to the phiale: two thin strands
    twisting round a soft S-curve, with a few motes drifting beside it."""
    import random
    rnd = random.Random(seed)
    up = Vector((0, 0, 1))
    c1 = start + up * 0.9 + (end - start) * 0.15
    c2 = end - up * 0.7
    def bez(t):
        u = 1 - t
        return start * u ** 3 + c1 * 3 * u * u * t + c2 * 3 * u * t * t + end * t ** 3
    n = 48
    path = [bez(i / n) for i in range(n + 1)]
    for i in range(n):                                   # a fine bright core
        r0 = 0.007 * (1 - 0.5 * i / n) + 0.002
        k.tube("magic", path[i], path[i + 1], r0, mat, radius_end=r0, parent=root, segs=6, bevel=False)
    for strand in (0.0, math.pi):                        # two streams of sparkling dust twisting round it
        for i in range(1, n):
            t = i / n
            q = path[i]
            tan = (path[min(i + 1, n)] - path[i - 1]).normalized()
            a1 = tan.cross(up).normalized() if abs(tan.z) < 0.98 else Vector((1, 0, 0))
            a2 = tan.cross(a1).normalized()
            ang = strand + 2 * math.pi * turns * t
            rr = 0.03 + 0.07 * math.sin(math.pi * t)
            _ball(k, root, q + (a1 * math.cos(ang) + a2 * math.sin(ang)) * rr,
                  0.009 + 0.006 * math.sin(math.pi * t) * rnd.random(), mat, subdiv=1)
    for i in range(10):
        t = rnd.uniform(0.1, 0.95)
        q = bez(t) + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.3, 0.3))) * 0.18
        _ball(k, root, q, rnd.uniform(0.006, 0.014), mat, subdiv=1)


def bpy_update():
    import bpy
    bpy.context.view_layer.update()


# -- animation (user 2026-11-24) ------------------------------------------------------------------
# L3: every 6-7 s a spark jumps out of the slit under one random bee, nudging it up just enough.
# L4-5: every 8-9 s the bees jump in a figure; the figure changes from one jump to the next.
BEES = []
SPARK_EVERY_S = (6.0, 7.0)
JUMP_EVERY_S = (8.0, 9.0)
PATTERNS = ("ripple", "arms", "rings", "counter")      # played in turn


def _jump_delay(pattern, b):
    f, j = b["f"], b["j"]
    if pattern == "ripple":                    # a wave from the navel out to the rim
        return 0.55 * f, 0.32, 1.0
    if pattern == "arms":                      # the spiral arms one after another, turning round
        return 0.62 * (j % 13) / 13, 0.26, 0.9
    if pattern == "counter":                   # the other family of arms, turning the other way
        return 0.62 * (1 - (j % 21) / 21), 0.26, 0.9
    ring = min(4, int(f * 5))                  # rings: two beats, outer rings higher
    return (0.0 if ring % 2 == 0 else 0.42), 0.36, 0.7 + 0.15 * ring


def set_jump(pattern, t):
    """Pose the bees at time t (0..1) of one jump of `pattern`."""
    for b in BEES:
        d, dur, hk = _jump_delay(pattern, b)
        u = (t - d) / dur
        h = 0.0
        if 0.0 < u < 1.0:
            h = 0.95 * hk * math.sin(math.pi * u) * (0.6 + b["size"] / 0.22 * 0.4)
        for o, base in b["objs"]:
            o.location = base + Vector((0, 0, h))


def set_spark(k, b, u, mat="spark"):
    """Spark at time u (0..1) under bee b; returns the streak objects made (delete them after)."""
    import random
    for o, base in b["objs"]:
        o.location = base + Vector((0, 0, 0.035 * math.sin(math.pi * min(1.0, u * 1.6)) if 0 < u < 1 else 0))
    out = []
    if not (0.0 < u < 1.0):
        return out
    rnd = random.Random(b["j"])
    d = Vector((math.cos(b["a"]), math.sin(b["a"]), 0))
    side = Vector((-d.y, d.x, 0))
    o0 = d * (b["r"] + b["size"] * 0.5) + Vector((0, 0, surf(b["r"]) + 0.02))
    for i in range(22):
        v = (d * rnd.uniform(0.4, 1.4) + side * rnd.uniform(-1.0, 1.0) + Vector((0, 0, rnd.uniform(0.8, 2.2))))
        v *= rnd.uniform(1.6, 3.0)
        tt = u * rnd.uniform(0.5, 0.75)
        pos = o0 + v * tt + Vector((0, 0, -4.9 * tt * tt))
        tail = pos - v.normalized() * (0.12 + 0.2 * (1 - u))
        if rnd.random() < 1.15 - u:
            out.append(k.tube("spark", tail, pos, 0.018, mat, radius_end=0.005, parent=b["parent"], segs=6,
                              bevel=False))
    if u < 0.35:                                   # the flash in the slit
        out.append(_ball(k, b["parent"], o0, 0.06 * (1 - u / 0.35) + 0.02, mat, subdiv=2))
    return out


# -- level 5: slow, smooth figures (user 2026-11-28). Inspired by ART+COM's Kinetic Rain (1216 bronze
# drops easing from one form into the next) and The Shapes of Things to Come, and John Edmark's
# golden-angle "Blooms". No hops: each bee rises, floats and settles with soft ease in and out;
# lifted bees may also turn about the navel. One figure lasts FLOW_S seconds, then a rest.
FLOWS = ("bloom", "wave", "vortex", "breathe", "fountain", "stream")
FLOW_S = 4.5


def _s2(x):
    """sin^2 bump on 0..1 (zero speed at both ends)."""
    x = min(max(x, 0.0), 1.0)
    return math.sin(math.pi * x) ** 2


def _flow(fig, b, t):
    """(lift, turn about the navel, outward drift) of bee b at time t (0..1) of figure fig."""
    f, a, j = b["f"], b["a"], b["j"]
    env = _s2(t)
    if fig == "bloom":                       # rise in spiral order from the navel, the spiral turning
        u = (t - 0.45 * f) / 0.55
        k = _s2(u)
        return 0.55 * k * (1.1 - 0.5 * f), 0.5 * k * (1.0 - 0.6 * f), 0.0
    if fig == "wave":                        # a soft travelling wave, then a second one across it
        x1 = b["r"] * math.cos(a - 0.6) / RB
        x2 = b["r"] * math.cos(a - 0.6 - math.pi / 2) / RB
        w1 = _s2((t * 1.6 - (x1 + 1) * 0.3) / 0.5)
        w2 = _s2(((t - 0.35) * 1.6 - (x2 + 1) * 0.3) / 0.5)
        return 0.38 * (w1 + w2), 0.0, 0.0
    if fig == "vortex":                      # the spiral arms rise as ribbons and turn slowly
        ph = 2 * math.pi * (j % 13) / 13
        crest = 0.5 + 0.5 * math.cos(ph - 2 * math.pi * 1.2 * t - 2.5 * f)
        return 0.5 * env * crest ** 2, 0.35 * env * crest ** 2, 0.0
    if fig == "breathe":                     # the outer rings rise into a crown while the inner rest,
        out = _s2(t / 0.6) * f ** 2          # then the inner rise as the crown settles
        inn = _s2((t - 0.4) / 0.6) * (1 - f) ** 1.5
        return 0.55 * out + 0.5 * inn, 0.0, 0.0
    u = (t - 0.55 * f) / 0.45                # fountain: an arch from the navel spilling to the rim
    k = _s2(u)
    return 0.8 * k * (1.15 - 0.6 * f), 0.0, 0.22 * math.sin(math.pi * min(max(u, 0), 1))


def set_flow(fig, t):
    """Pose the bees at time t (0..1) of figure `fig`."""
    for b in BEES:
        h, turn, drift = _flow(fig, b, t)
        d = Vector((math.cos(b["a"]), math.sin(b["a"]), 0))
        M = Matrix.Translation(Vector((0, 0, h)) + d * drift) @ Matrix.Rotation(turn, 4, "Z")
        for o, base in b["mats"]:
            o.matrix_basis = M @ base


# "stream" (user 2026-11-28): the bees leave their sockets in a sweep round the bowl and line up
# into a tail curling in to the navel, climb the column of light, then fall like the water of a
# fountain in an umbrella all round; near the bowl each one parts from the common arc and settles
# softly into its own socket (the nearest free place, as the umbrella turns back to its azimuth).
STREAM_S = 7.0


def _sm(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def _stream_pos(b, u, top_l, peak):
    """Position (phiale space) of bee b at its own time u (0..1) of the stream."""
    r0, a0 = b["r"], b["a"]
    c0 = b["objs"][0][1]
    if u <= 0.0:
        return c0.copy()
    if u < 0.3:                                  # curl in to the navel as part of the tail
        e = _sm(u / 0.3)
        r = r0 + (0.3 - r0) * e
        a = a0 + 0.9 * e
        z = c0.z + (top_l + 0.12 - c0.z) * e + 0.18 * math.sin(math.pi * e)
    elif u < 0.5:                                # climb round the column of light
        e = _sm((u - 0.3) / 0.2)
        r = 0.3 - 0.06 * e
        a = a0 + 0.9 + 2.0 * e
        z = top_l + 0.12 + (peak - top_l - 0.12) * e
    else:                                        # fall like fountain water, then part to the socket
        sp = (u - 0.5) / 0.5
        ru = 2.3
        r = 0.24 + (ru - 0.24) * sp
        a = a0 + 2.9 + (2 * math.pi - 2.9) * _sm(sp)
        z_end = surf(ru) + 0.08
        vz = 0.7
        g = peak + vz - z_end
        z = peak + vz * sp - g * sp * sp
        q = Vector((r * math.cos(a), r * math.sin(a), z))
        w = _sm((sp - 0.62) / 0.38)
        return q.lerp(c0, w)
    return Vector((r * math.cos(a), r * math.sin(a), z))


def set_stream(t):
    """Pose the bees at time t (0..1) of the stream figure."""
    top_l = surf(0) + 0.31
    peak = top_l + 0.85
    n = len(BEES)
    order = sorted(range(n), key=lambda i: (BEES[i]["a"] - 0.6) % (2 * math.pi))   # a sweep round the bowl
    for rank, i in enumerate(order):
        b = BEES[i]
        u = (t - 0.48 * rank / n) / 0.52
        u = min(max(u, 0.0), 1.0)
        c0 = b["objs"][0][1]
        P = _stream_pos(b, u, top_l, peak)
        if 0.0 < u < 1.0:
            v = _stream_pos(b, min(u + 0.01, 1.0), top_l, peak) - _stream_pos(b, max(u - 0.01, 0.0), top_l, peak)
            d0 = Vector((math.cos(b["a"]), math.sin(b["a"]), math.tan(_slope(b["r"]))))
            q = d0.rotation_difference(v) if v.length > 1e-6 else d0.rotation_difference(d0)
            w = _sm(u / 0.08) * (1 - _sm((u - 0.88) / 0.12))
            q = d0.rotation_difference(d0).slerp(q, w)          # ease into and out of the heading
            R = q.to_matrix().to_4x4()
        else:
            R = Matrix.Identity(4)
        M = Matrix.Translation(P) @ R @ Matrix.Translation(-c0)
        for o, base in b["mats"]:
            o.matrix_basis = M @ base
