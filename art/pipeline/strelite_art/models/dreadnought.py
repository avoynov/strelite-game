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

SPRITE_FRAME_M = 30.0
LENGTH_M = 17.6
RADIUS_M = 8.0
G, WORN, TRACK = "steel_sheet", "steel_sheet_worn", "track_steel"
# measured off the user's Gemini picture (dreadnought_ship.jpg, 2026-12-07): a long narrow
# ship hull (about 3.8 : 1), tall sides with two red stripes, riding high on four tall
# track bogies, two a side, fore and aft
HW = 2.35               # half beam
DECK = 4.3
KEEL_Z = 1.2           # hull bottom between the bogies
TRACK_W = 1.0
TRACKS_X = (-1.85, 1.85)


def _plan(dy):
    """One track bogie, WWI style: the idler and sprocket stand high at the ends."""
    return vehicle.TrackPlan(road_y=tuple(2.3 - 0.9 * i + dy for i in range(6)), idler_yz=(3.3 + dy, 0.92),
                             sprocket_yz=(-2.4 + dy, 0.92), n_road=11, n_idler=14, n_sprocket=14, pitch=0.22,
                             thick=0.08, grouser=0.03)


PLANS = (_plan(3.6), _plan(-4.4))
PLAN = PLANS[0]
MOVE_FRAMES = 3
MOVE_KIND = "tracks"
MOVE_CYCLE_M = PLAN.step
_MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)


def set_move_frame(f, scene=None):
    _MOTION.set(f)


def build(style, level=1):
    global _MOTION
    _MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)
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
    _turret(k, root, "turret_a", (0, 5.4, _deck(5.4)), 0.0, 0.78)
    _turret(k, root, "turret_b", (0, 3.0, DECK + 0.95), 0.0, 0.78, barbette=0.95 / 0.78)
    _turret(k, root, "turret_c", (0, -6.0, DECK), math.pi, 0.72)
    _mast(k, root)
    _funnels(k, root)
    _casemates(k, root)
    return root, root


def _track_frame(k, root, x, pl):
    """Riveted side frame over the road wheels of one bogie (outer side), the track
    belt showing above and below it."""
    sx = 1 if x > 0 else -1
    y0, y1 = pl.sprocket_yz[0] + 0.25, pl.idler_yz[0] - 0.25
    xo = x + sx * (TRACK_W / 2 + 0.04)
    k.box("track_frame", (0.05, y1 - y0, 0.55), (xo, (y0 + y1) / 2, 0.62), G, parent=root, bevel=0.01)
    fx.rivets(k, root, (xo + sx * 0.03, y0 + 0.1, 0.84), (xo + sx * 0.03, y1 - 0.1, 0.84), 18, (sx, 0, 0), r=0.018)
    fx.rivets(k, root, (xo + sx * 0.03, y0 + 0.1, 0.4), (xo + sx * 0.03, y1 - 0.1, 0.4), 18, (sx, 0, 0), r=0.018)
    for i in range(4):
        y = y0 + (i + 0.5) * (y1 - y0) / 4
        k.box("frame_rib", (0.07, 0.1, 0.5), (xo + sx * 0.02, y, 0.62), WORN, parent=root, bevel=0.005)


def _deck(y):
    """Deck height: flat amidships, the sheer rising to the bow."""
    return DECK + 1.0 * max(0.0, (y - 3.5) / 5.3) ** 2


def _hw(y):
    """Half beam at y: a sharp raked bow forward, a rounded stern."""
    if y > 3.5:
        t = min(1.0, (y - 3.5) / 5.3)
        return HW * max(0.0, 1 - t ** 2.0) ** 0.85 + 0.06
    if y < -6.6:
        t = min(1.0, (-6.6 - y) / 1.2)
        return HW * math.sqrt(max(0.0, 1 - t ** 2)) * 0.8 + 0.2 * HW
    return HW


def _hull(k, root):
    secs = []
    for y in [-7.8, -7.5, -7.1, -6.6, 3.5, 5.0, 6.3, 7.3, 8.0, 8.45, 8.8]:
        w = _hw(y)
        zs = _deck(y)
        # the bow comes down low over the front bogies (forefoot ~0.75 m, brass plough)
        zb = (0.75 + 0.5 * max(0.0, (y - 8.0) / 0.8)) if y > 7.2 else (KEEL_Z + (0.4 if y < -7.2 else 0.0))
        lo = min(w, 1.25)
        secs.append((y, [(0.0, zb), (lo, zb), (min(w, 1.3), 1.55), (w, 1.75), (w, zs - 0.2),
                         (w * 0.97, zs), (0.0, zs + 0.03)]))
    vehicle.hull(k, "hull", secs, G, root, bevel=0.02)
    # brass plough-ram at the foot of the bow
    k.prism("bow_plough", [(-0.6, 0.55), (0.6, 0.55), (0.42, 1.3), (-0.42, 1.3)], 0.08, "brass", y=8.25,
            parent=root, bevel=0.01)
    k.lathe("ram_foot", [(0.0, 0.4), (0.4, 0.28), (0.8, 0.0)], "brass", segs=16, loc=(0, 8.3, 0.95),
            rot=(-0.25, 0, 0), parent=root)
    for sx in (-1, 1):
        # red stripes: along the deck edge and lower down the side
        k.hose("deck_stripe", [Vector((sx * (_hw(y) + 0.015), y, _deck(y) - 0.12))
                               for y in [-6.6 + 15.2 * j / 20 for j in range(21)]], 0.13, fx.RED, parent=root)
        k.hose("low_stripe", [Vector((sx * (_hw(y) + 0.015), y, 2.15 + 0.6 * max(0.0, (y - 5.5) / 3.0) ** 1.5))
                              for y in [-6.6 + 14.6 * j / 20 for j in range(21)]], 0.1, fx.RED, parent=root)
        # armour plates with rivet seams down the side
        for i in range(9):
            y = -6.2 + i * 1.3
            k.box("side_plate", (0.03, 1.26, DECK - 2.0), (sx * (HW + 0.005), y, (DECK + 1.8) / 2),
                  WORN if i % 3 == 1 else G, parent=root, bevel=0.004)
            fx.rivets(k, root, (sx * (HW + 0.02), y - 0.63, 1.85), (sx * (HW + 0.02), y - 0.63, DECK - 0.3), 9,
                      (sx, 0, 0), r=0.025)
        fx.rivets(k, root, (sx * (HW + 0.02), -6.6, DECK - 0.3), (sx * (HW + 0.02), 3.4, DECK - 0.3), 34,
                  (sx, 0, 0), r=0.025)
        fx.emblem(k, root, (sx * (_hw(7.2) + 0.05), 7.2, _deck(7.2) - 1.05), (sx, 0.45, 0), r=0.5)
        fx.emblem(k, root, (sx * (HW + 0.03), -0.4, DECK - 1.0), (sx, 0, 0), r=0.42)
        _lamp(k, root, (sx * 0.5, 8.3, _deck(8.3) + 0.25), (0, 1, 0.2), 0.16)
        k.cylinder("hawse", 0.17, 0.05, (sx * (_hw(7.8) - 0.02), 7.8, _deck(7.8) - 0.4), "iron_black", segs=16,
                   rot=(0, sx * math.pi / 2, 0.4 * sx), parent=root, bevel=False)
    # deck: plating strips, rails along the edge, bollards
    for i in range(5):
        x = -1.9 + i * 0.95
        k.box("deck_plate", (0.93, 10.2, 0.02), (x, -1.5, DECK + 0.03), G if i % 2 else WORN, parent=root, bevel=False)
    for sx in (-1, 1):
        rail = [Vector((sx * (_hw(y) - 0.08), y, _deck(y) + 0.55)) for y in [-7.0 + 15.3 * j / 18 for j in range(19)]]
        k.hose("rail", rail, 0.018, "steel_worn", parent=root)
        for p in rail[::2]:
            k.tube("stanchion", p - Vector((0, 0, 0.55)), p, 0.014, "steel_worn", parent=root, segs=6, bevel=False)
        for y in (6.8, -6.9):
            k.cylinder("bollard", 0.1, 0.25, (sx * 1.4, y, _deck(y)), "iron_black", segs=12, parent=root, bevel=0.01)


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
    vehicle.hull(k, "deckhouse", [(-4.6, s(DECK + 1.2, 1.35)), (1.5, s(DECK + 1.2, 1.55)),
                                  (1.8, s(DECK + 1.2, 1.3))], G, root, bevel=0.02)
    for sx in (-1, 1):
        k.box("house_band", (0.012, 6.0, 0.16), (sx * 1.56, -1.5, DECK + 0.95), fx.RED, parent=root, bevel=False)
        for i in range(8):
            k.cylinder("porthole", 0.09, 0.03, (sx * 1.56, -4.2 + i * 0.75, DECK + 0.55), "brass", segs=14,
                       rot=(0, sx * math.pi / 2, 0), parent=root, bevel=False)
        for y in (-3.0, -1.0):
            fx.gauge(k, root, (sx * 1.57, y, DECK + 0.3), (sx, 0, 0), r=0.08)
    # bridge: block with windows, round chart house in front with windows
    z1 = DECK + 1.2
    vehicle.hull(k, "bridge", [(-0.2, s(z1 + 1.25, 1.2)), (1.1, s(z1 + 1.25, 1.2))], G, root, bevel=0.02)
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
    k.hose("bridge_rail", [Vector((1.25 * math.cos(a), 0.45 + 0.85 * math.sin(a), z1 + 1.65))
                           for a in [i * 2 * math.pi / 16 for i in range(17)]], 0.015, "steel_worn", parent=root)
    # vents (cowls) and lifeboats on davits between the funnels and the aft turret
    for sx in (-1, 1):
        for y in (-1.4, -3.1):
            k.tube("vent", (sx * 1.0, y, z1), (sx * 1.0, y, z1 + 0.7), 0.12, "steel_worn", parent=root, segs=14)
            k.lathe("vent_cowl", [(0.0, 0.17), (0.12, 0.2), (0.25, 0.0)], "brass", segs=14,
                    loc=(sx * 1.0, y, z1 + 0.75), rot=(0.2, 0, sx * 0.6), parent=root)
        for j, y in enumerate((-2.2, -3.9)):
            b = k.lathe("lifeboat", [(-1.0, 0.0), (-0.9, 0.22), (0.0, 0.3), (0.85, 0.25), (1.0, 0.0)],
                        "timber_tarred", segs=16, loc=(sx * 1.15, y, z1 + 0.35), parent=root)
            b.scale = (1, 1, 0.65)
            k.box("boat_cover", (0.36, 1.6, 0.05), (sx * 1.15, y, z1 + 0.52), "canvas", parent=root, bevel=0.02)
            for dy in (-0.75, 0.75):
                k.hose("davit", [(sx * 1.55, y + dy, DECK + 0.2), (sx * 1.6, y + dy, z1 + 0.9),
                                 (sx * 1.2, y + dy, z1 + 1.0)], 0.03, "iron_black", parent=root)


def _mast(k, root):
    """Tripod mast from the bridge: one leg up from the bridge roof, two raked back;
    a round fighting top with a red band and windows, a searchlight platform with two
    lamps under it, topmast, yard, aerials, battle flag."""
    z1 = DECK + 1.2
    top = Vector((0, -0.2, 11.4))
    feet = [Vector((0, 0.45, z1 + 1.3)), Vector((-0.85, -1.3, z1)), Vector((0.85, -1.3, z1))]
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
        k.tube("funnel_casing", b, b + Vector((0, 0, 0.3)), 0.55, WORN, parent=root, segs=24, bevel=False)
        k.tube("funnel", b, top, 0.42, G, radius_end=0.4, parent=root, segs=24)
        d = (top - b).normalized()
        k.tube("funnel_band", b + d * 2.2, b + d * 2.5, 0.425, fx.RED, parent=root, segs=24, bevel=False)
        k.tube("funnel_cap", top - d * 0.35, top + d * 0.05, 0.43, "iron_black", parent=root, segs=24, bevel=False)
        k.tube("funnel_soot", top - d * 0.02, top + d * 0.06, 0.34, "bore", parent=root, segs=18, bevel=False)
        k.tube("steam_pipe", b + Vector((0.3, -0.35, 0.3)), top + Vector((0.3, -0.3, -0.1)), 0.05, "steel_worn",
               parent=root, segs=8, bevel=False)
    k.cylinder("whistle", 0.06, 0.3, (0.3, -1.25, z1 + 2.95), "brass", segs=10, parent=root, bevel=False)


def _casemates(k, root):
    """Secondary guns in boxy sponsons on both sides: four a side, a single barrel each
    under a hood, as in the reference."""
    for sx in (-1, 1):
        for y in (4.3, 1.6, -1.6, -4.4):
            w = _hw(y)
            z = DECK - 0.95
            c = Vector((sx * (w + 0.25), y, z))
            k.box("sponson", (0.5, 1.0, 0.7), c, G, parent=root, bevel=0.05)
            k.box("sponson_hood", (0.6, 1.1, 0.08), c + Vector((0, 0, 0.38)), WORN, parent=root, bevel=0.02)
            k.cylinder("sponson_mantlet", 0.17, 0.2, c + Vector((sx * 0.25, 0.1, 0)), "brass", segs=14,
                       rot=(0, sx * math.pi / 2, 0), parent=root, bevel=0.01)
            k.tube("secondary_gun", c + Vector((sx * 0.4, 0.1, 0)), c + Vector((sx * 0.75, 1.1, 0.05)), 0.055,
                   "gunmetal", parent=root, segs=10)
