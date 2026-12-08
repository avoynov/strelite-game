"""Land dreadnought of the Iron Concord (bg: „Дредноут“, game id `dreadnought`), the last
boss: a battleship on four track bogies, 17.6 m long and 7.4 m wide, 11 m to the top of the mast.

Built after the all-big-gun battleships: a long hull with a sharp ship's bow and a ram
foot, two twin turrets forward (the second superfiring over the first), one twin turret
aft, a tall tripod mast with a fighting top and a searchlight platform over the bridge,
and three slim raked funnels in a row. Casemates with secondary guns along both sides.
Four track bogies (two a side, fore and aft, user's Gemini ref 2026-12-07), four road
wheels each; the hull is narrow below the knuckle so the bogies show under it.

Concord touches: oxblood turret, funnel and gun bands, a stripe along the hull, emblems
on the bow, the turret roofs and the sides, brass rims, gauges, lamps and the rangefinder
hoods; a battle flag on the mast.

What makes it unmistakable at game zoom (and never the fortress): longer and narrower
with a pointed bow, three turrets in a line, the tall tripod mast and three funnels.
The fortress is a square block with one turret, a conning tower and two funnels.

Movement: tracks run (3 frames per link, like the fortress, to keep the sheet small).
"""
import math

from mathutils import Vector

from .. import materials_photoreal as mp
from ..geo import Kit
from . import faction as fx
from . import vehicle
from .fortress import _band, _lamp

SCALE = 22.0 / 17.6       # user 2026-12-08: the boss is 22 m long, clearly the biggest unit
SPRITE_FRAME_M = 30.0 * SCALE
LENGTH_M = 22.0
RADIUS_M = 8.0 * SCALE
G, WORN, TRACK = "hull_steel", "hull_steel_dark", "track_steel"
# measured off the user's Gemini picture (dreadnought_ship.jpg, 2026-12-07): a long narrow
# ship hull (about 3.8 : 1), tall sides with two red stripes, riding high on four tall
# track bogies, two a side, fore and aft
HW = 1.55               # half beam: the ref hull is about 6 times as long as it is wide
DECK = 2.65            # deck amidships (ref: the hull side is only ~1.3 m over the tall bogies)
HULL_Z = 1.5           # flat hull bottom over the bogies
BOW_Y = 2.6            # the bow (6 m of it) comes down to the ground in front of the front bogies
TRACK_W = 0.9
TRACKS_X = (-1.05, 1.05)


def _plan(dy):
    """One tall track bogie (ref: about 2 m high, 5 m long), the idler and sprocket high
    at the ends, six road wheels along the bottom."""
    return vehicle.TrackPlan(road_y=tuple(1.65 - 0.55 * i + dy for i in range(7)), idler_yz=(2.1 + dy, 0.95),
                             sprocket_yz=(-2.1 + dy, 0.95), n_road=7, n_idler=11, n_sprocket=11, pitch=0.22,
                             thick=0.08, grouser=0.03)


PLANS = (_plan(0.0), _plan(-5.8))
PLAN = PLANS[0]
MOVE_FRAMES = 3
MOVE_KIND = "tracks"
MOVE_CYCLE_M = PLAN.step * SCALE      # world metres per cycle (the model is built at 17.6 m, then scaled)
_MOTION = vehicle.Motion(MOVE_FRAMES, PLAN.step)


def set_move_frame(f, scene=None):
    _MOTION.set(f)


def build(style, level=1):
    global _MOTION
    _MOTION = vehicle.Motion(MOVE_FRAMES, PLAN.step)
    k = Kit(style)
    root = k.empty("dreadnought")
    mp.set_reference(root)
    for x in TRACKS_X:
        for pl in PLANS:
            pl.build(k, root, _MOTION, x, TRACK_W, G, WORN, TRACK, horn=False, arms=True)
        for pl in PLANS:
            _track_frame(k, root, x, pl)
    _hull(k, root)
    _superstructure(k, root)
    _turret(k, root, "turret_a", (0, 5.3, _deck(5.3)), 0.0, 0.78)
    _turret(k, root, "turret_b", (0, 2.7, DECK + 0.85), 0.0, 0.82, barbette=0.85 / 0.82)
    _turret(k, root, "turret_c", (0, -6.5, DECK), math.pi, 0.8)
    _mast(k, root)
    _funnels(k, root)
    _casemates(k, root)
    root.scale = (SCALE, SCALE, SCALE)
    return root, root


def _track_frame(k, root, x, pl):
    """Big riveted side frame of one bogie (outer side), as on the ref: a dark plate from
    the top run down over the road wheel arms, with lightening holes; the belt shows
    above and below it."""
    sx = 1 if x > 0 else -1
    y0, y1 = pl.sprocket_yz[0] + 0.1, pl.idler_yz[0] - 0.1
    xo = x + sx * (TRACK_W / 2 + 0.05)
    zt = pl.idler_yz[1] + 0.2
    zb = pl.z_road + 0.05
    yc, L, zm = (y0 + y1) / 2, y1 - y0, (zt + zb) / 2
    # girder frame (ref): top and bottom booms, posts and diagonals; wheels and belt show through
    for z, h in ((zt, 0.16), (zb + 0.05, 0.12)):
        k.box("frame_boom", (0.1, L + 0.1, h), (xo, yc, z), G, parent=root, bevel=0.012)
        fx.rivets(k, root, (xo + sx * 0.055, y0 + 0.1, z), (xo + sx * 0.055, y1 - 0.1, z), 22, (sx, 0, 0), r=0.018)
    n = 5
    for i in range(n + 1):
        y = y0 + i * L / n
        k.beam("frame_post", (xo, y, zb + 0.08), (xo, y, zt - 0.06), (0.08, 0.12), WORN, parent=root, bevel=0.008)
        if i < n:
            y2 = y + L / n
            k.beam("frame_brace", (xo, y + 0.05, zb + 0.1), (xo, y2 - 0.05, zt - 0.1), (0.06, 0.07), WORN,
                   parent=root, bevel=0.006)
    k.box("frame_web", (0.03, L, 0.32), (xo - sx * 0.02, yc, zt - 0.2), WORN, parent=root, bevel=0.006)


def _deck(y):
    """Deck height: flat amidships, the sheer rising to the bow."""
    return DECK + 0.9 * max(0.0, (y - 3.0) / 5.8) ** 2


def _hw(y):
    """Half beam at y: a long fine bow, a rounded stern."""
    if y > 2.0:
        t = min(1.0, (y - 2.0) / 6.8)
        return HW * max(0.0, 1 - t ** 1.5) ** 0.9 + 0.04
    if y < -7.9:
        t = min(1.0, (-7.9 - y) / 0.8)
        return HW * math.sqrt(max(0.0, 1 - t ** 2)) * 0.8 + 0.2 * HW
    return HW


def _keel(y):
    """Bottom of the hull at y: flat over the bogies, sweeping down to the forefoot."""
    if y <= BOW_Y:
        return HULL_Z + (0.15 if y < -8.2 else 0.0)
    u = min(1.0, (y - BOW_Y) / 5.4)
    return HULL_Z - 1.1 * (1 - (1 - u) ** 1.6)


def _side_low(y):
    """Lower edge of the flat side (the bottom red stripe runs along it)."""
    return _keel(y) + (0.18 if y <= BOW_Y else 0.18 + 0.45 * min(1.0, (y - BOW_Y) / 2.0))


def _painted_band(k, root, sx, zf, y0, y1, h, n=60):
    """A flat oxblood band painted on the hull side (a thin strip lying on the plating)."""
    verts, faces = [], []
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        x = sx * (_hw(y) + 0.026)
        z = zf(y)
        verts += [Vector((x, y, z - h / 2)), Vector((x, y, z + h / 2))]
        if i:
            q = (2 * i - 2, 2 * i, 2 * i + 1, 2 * i - 1)
            faces.append(q if sx > 0 else q[::-1])
    o = k.mesh("hull_band", verts, faces)
    k._finish(o, fx.RED, bevel=False, parent=root)
    o.modifiers.new("solid", "SOLIDIFY").thickness = 0.006
    return o


def _hull(k, root):
    secs = []
    for y in [-8.6, -8.4, -8.1, -7.9, BOW_Y, 3.4, 4.3, 5.2, 6.1, 7.0, 7.7, 8.2, 8.55, 8.8]:
        w = _hw(y)
        zs = _deck(y)
        zb = _keel(y)
        v = min(1.0, max(0.0, (y - BOW_Y) / 1.5))          # 0 flat bottom .. 1 V bow
        p1 = (w - 0.12 + (0.3 * w - (w - 0.12)) * v, zb + 0.1 * v)
        p2 = (w - 0.03 + (0.8 * w - (w - 0.03)) * v, zb + 0.06 + 0.3 * v)
        secs.append((y, [(0.0, zb), p1, p2, (w, _side_low(y)), (w, zs - 0.2), (w * 0.97, zs), (0.0, zs + 0.03)]))
    vehicle.hull(k, "hull", secs, G, root, bevel=0.02)
    # brass plough-ram at the foot of the bow
    # brass plough blade at the foot of the bow (ref: a curved blade sticking out forward)
    yb = 8.15
    for sx in (-1, 1):
        e = k.empty("plough_half", (0, yb, 0), parent=root)
        e.rotation_euler = (0, 0, sx * 0.5)
        k.prism("bow_plough", [(0.0, 0.08), (sx * 0.7, 0.18), (sx * 0.75, 0.75), (0.0, 0.95)], 0.07, "brass",
                parent=e, bevel=0.01)
    k.lathe("ram_foot", [(0.0, 0.3), (0.5, 0.22), (0.95, 0.0)], "brass", segs=16, loc=(0, 8.4, 0.35),
            rot=(-0.15, 0, 0), parent=root)
    for sx in (-1, 1):
        # red stripes: along the deck edge and lower down the side
        _painted_band(k, root, sx, lambda y: _deck(y) - 0.13, -8.1, 8.6, 0.16)
        _painted_band(k, root, sx, lambda y: _side_low(y) + 0.1, -8.0, 8.3, 0.13)
        # armour plates with rivet seams down the side
        zp0 = _side_low(0) + 0.15
        for i in range(8):
            y = -7.3 + i * 1.2
            k.box("side_plate", (0.03, 1.17, DECK - 0.25 - zp0), (sx * (HW + 0.005), y, (DECK - 0.25 + zp0) / 2),
                  WORN if i % 3 == 1 else G, parent=root, bevel=0.004)
            fx.rivets(k, root, (sx * (HW + 0.02), y - 0.6, zp0 + 0.05), (sx * (HW + 0.02), y - 0.6, DECK - 0.3), 8,
                      (sx, 0, 0), r=0.022)
        fx.rivets(k, root, (sx * (HW + 0.02), -7.8, DECK - 0.3), (sx * (HW + 0.02), 1.9, DECK - 0.3), 40,
                  (sx, 0, 0), r=0.022)
        fx.rivets(k, root, (sx * (HW + 0.02), -7.8, zp0 + 0.05), (sx * (HW + 0.02), 1.9, zp0 + 0.05), 40,
                  (sx, 0, 0), r=0.022)
        ye = 6.4
        we = _hw(ye)
        n = Vector((sx, (_hw(ye - 0.1) - _hw(ye + 0.1)) / 0.2, 0)).normalized()
        fx.emblem(k, root, (sx * (we + 0.06), ye, (_side_low(ye) + _deck(ye)) / 2), n, r=0.45)
        fx.emblem(k, root, (sx * (HW + 0.03), -0.4, DECK - 0.65), (sx, 0, 0), r=0.32)
        _lamp(k, root, (sx * 0.35, 8.2, _deck(8.2) + 0.25), (0, 1, 0.2), 0.16)
        k.cylinder("hawse", 0.17, 0.05, (sx * (_hw(7.8) - 0.02), 7.8, _deck(7.8) - 0.4), "iron_black", segs=16,
                   rot=(0, sx * math.pi / 2, 0.4 * sx), parent=root, bevel=False)
    # deck: plating strips, rails along the edge, bollards
    for i in range(4):
        x = -1.08 + i * 0.72
        k.box("deck_plate", (0.7, 9.6, 0.02), (x, -2.8, DECK + 0.03), G if i % 2 else WORN, parent=root, bevel=False)
    for sx in (-1, 1):
        rail = [Vector((sx * (_hw(y) - 0.08), y, _deck(y) + 0.55)) for y in [-8.0 + 16.4 * j / 22 for j in range(23)]]
        k.hose("rail", rail, 0.018, "steel_worn", parent=root)
        for p in rail[::2]:
            k.tube("stanchion", p - Vector((0, 0, 0.55)), p, 0.014, "steel_worn", parent=root, segs=6, bevel=False)
        for y in (6.8, -7.6):
            k.cylinder("bollard", 0.1, 0.25, (sx * 1.1, y, _deck(y)), "iron_black", segs=12, parent=root, bevel=0.01)


def _turret(k, root, name, loc, yaw, scale, barbette=0.0):
    t = k.empty(name, loc, parent=root)
    t.rotation_euler = (0, 0, yaw)
    t.scale = (scale, scale, scale)
    if barbette:
        k.cylinder("barbette", 1.55, barbette, (0, 0, -barbette / 2), G, segs=40, parent=t, bevel=0.02)
        k.cylinder("barbette_rim", 1.57, 0.06, (0, 0, -0.04), "brass", segs=40, parent=t, bevel=False)

    def s(zt, w):
        return [(0.0, 0.0), (w, 0.0), (w + 0.1, 0.25), (w, zt - 0.25), (w - 0.45, zt - 0.02), (0.0, zt)]
    widths = [(-1.5, 1.05), (-1.2, 1.3), (0.9, 1.3), (1.45, 1.05)]
    vehicle.hull(k, name + "_body", [(y, s(1.25 if abs(y) > 1.3 else 1.35, w)) for y, w in widths], G, t, bevel=0.03)
    k.cylinder("turret_ring", 1.5, 0.12, (0, 0, -0.08), WORN, segs=40, parent=t, bevel=0.01)
    _band(k, t, widths, 0.3, 0.48, name + "_band", flare=0.1)
    k.box("mantlet", (1.9, 0.36, 0.8), (0, 1.5, 0.58), G, parent=t, bevel=0.1)
    for sx in (-1, 1):
        x = sx * 0.52
        k.lathe("gun", [(1.5, 0.0), (1.5, 0.24), (1.75, 0.19), (2.0, 0.16), (4.0, 0.13), (4.05, 0.17),
                        (4.25, 0.17), (4.3, 0.0)], G, segs=24, loc=(x, 0, 0.62), parent=t)
        k.tube("gun_band", (x, 3.4, 0.62), (x, 3.62, 0.62), 0.14, fx.RED, parent=t, segs=24, bevel=False)
        k.cylinder("bore", 0.085, 0.012, (x, 4.3, 0.62), "bore", segs=16, rot=(-math.pi / 2, 0, 0), parent=t,
                   bevel=False)
    k.tube("rangefinder", (-1.6, -0.9, 1.45), (1.6, -0.9, 1.45), 0.1, G, parent=t, segs=16)
    for sx in (-1, 1):
        k.box("rangefinder_hood", (0.26, 0.3, 0.28), (sx * 1.6, -0.9, 1.46), "brass", parent=t, bevel=0.05)
    k.cylinder("cupola", 0.32, 0.22, (-0.55, -0.2, 1.38), G, segs=20, parent=t, bevel=0.02)
    k.cylinder("cupola_ring", 0.34, 0.05, (-0.55, -0.2, 1.5), "brass", segs=20, parent=t, bevel=False)
    fx.emblem(k, t, (0.35, 0.4, 1.355), (0, 0, 1), r=0.36)


def _superstructure(k, root):
    """Deckhouse from behind turret B to the aft turret; the bridge on it with a row of
    windows and a round chart house; vents, gauges, lifeboats on davits."""
    def s(zt, w):
        return [(0.0, DECK), (w, DECK), (w, zt - 0.1), (w - 0.15, zt), (0.0, zt)]
    vehicle.hull(k, "deckhouse", [(-4.6, s(DECK + 1.2, 1.0)), (1.5, s(DECK + 1.2, 1.15)),
                                  (1.8, s(DECK + 1.2, 1.3))], G, root, bevel=0.02)
    for sx in (-1, 1):
        k.box("house_band", (0.012, 6.0, 0.16), (sx * 1.16, -1.5, DECK + 0.95), fx.RED, parent=root, bevel=False)
        for i in range(8):
            k.cylinder("porthole", 0.09, 0.03, (sx * 1.16, -4.2 + i * 0.75, DECK + 0.55), "brass", segs=14,
                       rot=(0, sx * math.pi / 2, 0), parent=root, bevel=False)
        for y in (-3.0, -1.0):
            fx.gauge(k, root, (sx * 1.17, y, DECK + 0.3), (sx, 0, 0), r=0.08)
    # bridge: block with windows, round chart house in front with windows
    z1 = DECK + 1.2
    vehicle.hull(k, "bridge", [(-0.2, s(z1 + 1.25, 1.0)), (1.1, s(z1 + 1.25, 1.0))], G, root, bevel=0.02)
    k.box("bridge_windows", (2.42, 1.0, 0.24), (0, 0.45, z1 + 0.85), "glass", parent=root, bevel=False)
    for i in range(10):
        k.box("window_frame", (0.035, 1.02, 0.28), (-1.2 + i * 0.267, 0.45, z1 + 0.85), "brass", parent=root,
              bevel=False)
    k.box("bridge_roof", (2.6, 1.5, 0.07), (0, 0.45, z1 + 1.28), WORN, parent=root, bevel=0.01)
    k.cylinder("chart_house", 0.85, 0.95, (0, 1.4, z1), G, segs=32, parent=root, bevel=0.02)
    k.cylinder("chart_windows", 0.86, 0.2, (0, 1.4, z1 + 0.55), "glass", segs=32, parent=root, bevel=False)
    for i in range(16):
        a = 2 * math.pi * i / 16
        k.box("chart_mullion", (0.03, 0.03, 0.22), (0.865 * math.cos(a), 1.4 + 0.865 * math.sin(a), z1 + 0.66),
              "brass", parent=root, bevel=False)
    k.cylinder("chart_roof", 0.92, 0.06, (0, 1.4, z1 + 0.95), WORN, segs=32, parent=root, bevel=0.01)
    # upper bridge (second level, ref): a round house with a ring of windows on the bridge roof
    zu = z1 + 1.32
    k.cylinder("upper_bridge", 0.72, 0.75, (0, 0.6, zu), G, segs=32, parent=root, bevel=0.02)
    k.cylinder("upper_windows", 0.73, 0.2, (0, 0.6, zu + 0.42), "glass", segs=32, parent=root, bevel=False)
    for i in range(14):
        a_ = 2 * math.pi * i / 14
        k.box("upper_mullion", (0.03, 0.03, 0.22), (0.735 * math.cos(a_), 0.6 + 0.735 * math.sin(a_), zu + 0.53),
              "brass", parent=root, bevel=False)
    k.cylinder("upper_roof", 0.8, 0.06, (0, 0.6, zu + 0.75), WORN, segs=32, parent=root, bevel=0.01)
    k.hose("upper_rail", [Vector((0.8 * math.cos(a_), 0.6 + 0.8 * math.sin(a_), zu + 1.2))
                          for a_ in [i * 2 * math.pi / 16 for i in range(17)]], 0.012, "steel_worn", parent=root)
    for sx in (-1, 1):
        _lamp(k, root, (sx * 0.45, 1.0, zu + 0.95), (0, 1, 0.05), 0.15)
    k.hose("bridge_rail", [Vector((1.25 * math.cos(a), 0.45 + 0.85 * math.sin(a), z1 + 1.65))
                           for a in [i * 2 * math.pi / 16 for i in range(17)]], 0.015, "steel_worn", parent=root)
    # vents (cowls) and lifeboats on davits between the funnels and the aft turret
    for sx in (-1, 1):
        for y in (-1.4, -3.1):
            k.tube("vent", (sx * 0.75, y, z1), (sx * 0.75, y, z1 + 0.7), 0.12, "steel_worn", parent=root, segs=14)
            k.lathe("vent_cowl", [(0.0, 0.17), (0.12, 0.2), (0.25, 0.0)], "brass", segs=14,
                    loc=(sx * 0.75, y, z1 + 0.75), rot=(0.2, 0, sx * 0.6), parent=root)
        for j, y in enumerate((-2.2, -3.9)):
            b = k.lathe("lifeboat", [(-1.0, 0.0), (-0.9, 0.22), (0.0, 0.3), (0.85, 0.25), (1.0, 0.0)],
                        "timber_tarred", segs=16, loc=(sx * 0.95, y, z1 + 0.35), parent=root)
            b.scale = (1, 1, 0.65)
            k.box("boat_cover", (0.36, 1.6, 0.05), (sx * 0.95, y, z1 + 0.52), "canvas", parent=root, bevel=0.02)
            for dy in (-0.75, 0.75):
                k.hose("davit", [(sx * 1.3, y + dy, DECK + 0.2), (sx * 1.35, y + dy, z1 + 0.9),
                                 (sx * 1.0, y + dy, z1 + 1.0)], 0.03, "iron_black", parent=root)


def _mast(k, root):
    """Tripod mast from the bridge: one leg up from the bridge roof, two raked back;
    a round fighting top with a red band and windows, a searchlight platform with two
    lamps under it, topmast, yard, aerials, battle flag."""
    z1 = DECK + 1.2
    top = Vector((0, -0.2, 9.0))
    feet = [Vector((0, 0.45, z1 + 1.3)), Vector((-0.7, -1.3, z1)), Vector((0.7, -1.3, z1))]
    for f in feet:
        k.tube("mast_leg", f, top, 0.09, WORN, radius_end=0.07, parent=root, segs=12)
    ft = top + Vector((0, 0, -1.3))
    k.cylinder("fighting_top", 0.65, 0.65, ft, G, segs=24, parent=root, bevel=0.02, radius_top=0.72)
    k.cylinder("top_band", 0.69, 0.13, ft + Vector((0, 0, 0.2)), fx.RED, segs=24, parent=root, bevel=False)
    k.cylinder("top_windows", 0.7, 0.1, ft + Vector((0, 0, 0.42)), "glass", segs=24, parent=root, bevel=False)
    k.cylinder("top_rim", 0.76, 0.05, ft + Vector((0, 0, 0.64)), "brass", segs=24, parent=root, bevel=False)
    _lamp(k, root, ft + Vector((0, 0.45, 0.95)), (0, 1, 0.05), 0.22)
    sp = top + Vector((0, 0.05, -3.6))
    k.cylinder("light_platform", 0.8, 0.06, sp, "iron_black", segs=20, parent=root, bevel=False)
    k.hose("platform_rail", [sp + Vector((0.8 * math.cos(a), 0.8 * math.sin(a), 0.45))
                             for a in [i * 2 * math.pi / 14 for i in range(15)]], 0.012, "steel_worn", parent=root)
    for sx in (-1, 1):
        _lamp(k, root, sp + Vector((sx * 0.45, 0.25, 0.35)), (0, 1, 0.05), 0.2)
    k.tube("topmast", top, top + Vector((0, -0.1, 1.8)), 0.05, WORN, radius_end=0.03, parent=root, segs=8)
    y0 = top + Vector((0, -0.05, 0.5))
    k.tube("yard", y0 + Vector((-1.4, 0, 0)), y0 + Vector((1.4, 0, 0)), 0.035, WORN, parent=root, segs=8)
    for sx in (-1, 1):
        k.tube("aerial", y0 + Vector((sx * 1.35, 0, 0)), Vector((sx * 0.9, -7.0, DECK + 0.6)), 0.008, "gunmetal",
               parent=root, segs=4, bevel=False)
        k.tube("stay", y0 + Vector((sx * 1.35, 0, 0)), Vector((sx * 0.8, 7.5, _deck(7.5) + 0.4)), 0.008, "gunmetal",
               parent=root, segs=4, bevel=False)
    k.flag("battle_flag", 1.3, 0.8, top + Vector((0, -0.1, 1.35)), "cloth_oxblood", parent=root, waves=2, amp=0.06)


def _funnels(k, root):
    """Three tall funnels in a row behind the bridge, upright with a slight rake: grey,
    a red band near the top, a black cap, steam pipes and a whistle beside them."""
    z1 = DECK + 1.2
    for i, y in enumerate((-0.9, -2.2, -3.5)):
        b = Vector((0, y, z1))
        top = b + Vector((0, -0.25, 3.1))
        k.tube("funnel_casing", b, b + Vector((0, 0, 0.3)), 0.47, WORN, parent=root, segs=24, bevel=False)
        k.tube("funnel", b, top, 0.36, G, radius_end=0.34, parent=root, segs=24)
        d = (top - b).normalized()
        k.tube("funnel_band", b + d * 2.2, b + d * 2.5, 0.365, fx.RED, parent=root, segs=24, bevel=False)
        k.tube("funnel_cap", top - d * 0.35, top + d * 0.05, 0.37, "iron_black", parent=root, segs=24, bevel=False)
        k.tube("funnel_soot", top - d * 0.02, top + d * 0.06, 0.29, "bore", parent=root, segs=18, bevel=False)
        k.tube("steam_pipe", b + Vector((0.3, -0.35, 0.3)), top + Vector((0.3, -0.3, -0.1)), 0.05, "steel_worn",
               parent=root, segs=8, bevel=False)
    k.cylinder("whistle", 0.06, 0.3, (0.3, -1.25, z1 + 2.95), "brass", segs=10, parent=root, bevel=False)


def _casemates(k, root):
    """Secondary guns in boxy sponsons on both sides: four a side, a single barrel each
    under a hood, as in the reference."""
    for sx in (-1, 1):
        for y in (4.6, 2.6, 0.6, -1.4, -3.4, -5.6):
            w = _hw(y)
            z = DECK - 0.5
            c = Vector((sx * w, y, z))
            k.cylinder("sponson", 0.4, 0.55, c - Vector((0, 0, 0.28)), G, segs=24, parent=root, bevel=0.03)
            k.cylinder("sponson_hood", 0.44, 0.07, c + Vector((0, 0, 0.27)), WORN, segs=24, radius_top=0.38,
                       parent=root, bevel=0.015)
            fx.rivets(k, root, c + Vector((sx * 0.42, -0.25, 0.22)), c + Vector((sx * 0.42, 0.25, 0.22)), 5,
                      (sx, 0, 0), r=0.015)
            k.cylinder("sponson_mantlet", 0.17, 0.2, c + Vector((sx * 0.36, 0.12, 0)), "iron_worn", segs=14,
                       rot=(0, sx * math.pi / 2, 0), parent=root, bevel=0.01)
            k.tube("secondary_gun", c + Vector((sx * 0.4, 0.12, 0)), c + Vector((sx * 0.95, 1.0, 0.05)), 0.06,
                   "gunmetal", radius_end=0.05, parent=root, segs=10)
            k.cylinder("gun_muzzle", 0.07, 0.08, c + Vector((sx * 0.93, 0.97, 0.05)), "brass", segs=10,
                       rot=(-1.2, 0, -sx * 0.35), parent=root, bevel=False)
