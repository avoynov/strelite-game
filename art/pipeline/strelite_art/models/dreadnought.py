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
G, WORN, TRACK = "paint_enemy", "paint_enemy_worn", "track_steel"
TRACK_W = 1.0
TRACKS_X = (-3.05, 3.05)


def _plan(dy):
    """One track bogie; the ship rides on four of them (two a side, fore and aft), as
    the reference draws it."""
    return vehicle.TrackPlan(road_y=tuple(5.2 - 1.3 * i + dy for i in range(4)), idler_yz=(6.3 + dy, 0.72),
                             sprocket_yz=(0.2 + dy, 0.8), n_road=15, n_idler=13, n_sprocket=12, pitch=0.22,
                             thick=0.08, grouser=0.03)


PLANS = (_plan(0.0), _plan(-7.1))
PLAN = PLANS[0]
MOVE_FRAMES = 3
MOVE_KIND = "tracks"
MOVE_CYCLE_M = PLAN.step
_MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)
DECK = 3.3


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
            pl.build(k, root, _MOTION, x, TRACK_W, G, WORN, TRACK, horn=False, arms=False)
    _hull(k, root)
    _superstructure(k, root)
    _turret(k, root, "turret_a", (0, 4.6, DECK), 0.0, 1.0)
    _turret(k, root, "turret_b", (0, 2.0, DECK + 1.05), 0.0, 1.0, barbette=1.05)
    _turret(k, root, "turret_c", (0, -5.6, DECK), math.pi, 1.0)
    _mast(k, root)
    _funnels(k, root)
    _casemates(k, root)
    return root, root


def _hw(y):
    """Half width of the hull at y: a ship's bow forward, a rounded stern."""
    if y > 4.5:
        t = (y - 4.5) / 4.3
        return 3.7 * max(0.0, 1 - min(t, 1.0) ** 2.2) ** 0.9 + 0.08
    if y < -6.8:
        t = (-6.8 - y) / 1.0
        return 3.7 * math.sqrt(max(0.0, 1 - t ** 2)) + 0.3
    return 3.7


def _hull(k, root):
    secs = []
    for y in [-7.8, -7.5, -7.1, -6.8, 4.5, 5.6, 6.6, 7.4, 8.0, 8.45, 8.8]:
        w = _hw(y)
        zb = 1.0 + 0.9 * max(0.0, (y - 5.0) / 3.75) ** 1.5 + (0.5 if y < -7.2 else 0.0)
        zs = DECK + (1.0 * max(0.0, (y - 4.5) / 4.3) ** 2)      # sheer rises to the bow
        lo = min(w, 2.45)               # narrow bilge between the track bogies
        secs.append((y, [(0.0, zb), (min(w, 1.6), zb), (lo, max(zb + 0.2, 1.45)), (lo, max(zb + 0.4, 1.8)),
                         (w, max(zb + 0.6, 2.4)), (w, zs - 0.3), (w * 0.95, zs), (0.0, zs + 0.04)]))
    vehicle.hull(k, "hull", secs, G, root, bevel=0.02)
    # ram foot at the bow waterline
    k.lathe("ram_foot", [(0.0, 0.45), (0.5, 0.32), (1.0, 0.0)], "brass", segs=16, loc=(0, 8.45, 2.05),
            rot=(-0.35, 0, 0), parent=root)
    for sx in (-1, 1):
        k.box("hull_stripe", (0.012, 11.4, 0.24), (sx * 3.705, -1.15, DECK - 0.18), fx.RED, parent=root, bevel=False)
        k.box("hull_stripe", (0.012, 11.4, 0.2), (sx * 3.705, -1.15, 2.5), fx.RED, parent=root, bevel=False)
        fx.rivets(k, root, (sx * 3.71, -6.6, 2.7), (sx * 3.71, 4.4, 2.7), 30, (sx, 0, 0), r=0.028)
        fx.rivets(k, root, (sx * 3.71, -6.6, DECK - 0.2), (sx * 3.71, 4.4, DECK - 0.2), 30, (sx, 0, 0), r=0.028)
        for i in range(6):
            y = -6.0 + i * 1.95
            k.box("side_plate", (0.04, 1.9, 0.6), (sx * 3.71, y, DECK - 0.62), WORN if i % 2 else G, parent=root,
                  bevel=0.006)
        fx.emblem(k, root, (sx * 3.74, -0.8, DECK - 0.55), (sx, 0, 0), r=0.42)
        # anchor hawse and anchor on the bow
        k.cylinder("hawse", 0.2, 0.06, (sx * 1.9, 7.4, DECK + 0.1), "iron_black", segs=16,
                   rot=(0, sx * math.pi / 2, 0.5 * sx), parent=root, bevel=False)
        _lamp(k, root, (sx * 1.2, 8.15, DECK + 0.55), (0, 1, 0.3), 0.18)
    fx.emblem(k, root, (0, 8.0, DECK + 0.7), (0, 0.4, 1), r=0.5)
    for sx in (-1, 1):
        fx.emblem(k, root, (sx * (_hw(7.0) + 0.04), 7.0, DECK - 0.2), (sx, 0.55, 0), r=0.45)
    # deck planking strips
    for i in range(7):
        k.box("deck_plate", (0.95, 12.0, 0.02), (-2.85 + i * 0.95, -1.2, DECK + 0.03), G if i % 2 else WORN,
              parent=root, bevel=False)


def _turret(k, root, name, loc, yaw, scale, barbette=0.0):
    t = k.empty(name, loc, parent=root)
    t.rotation_euler = (0, 0, yaw)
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
    """Bridge block between the forward turrets and the funnels."""
    def s(zt, w):
        return [(0.0, DECK), (w, DECK), (w, zt - 0.1), (w - 0.2, zt), (0.0, zt)]
    vehicle.hull(k, "superstructure", [(-3.8, s(DECK + 1.3, 2.0)), (0.2, s(DECK + 1.3, 2.3)),
                                       (0.6, s(DECK + 1.3, 2.0))], G, root, bevel=0.02)
    vehicle.hull(k, "bridge", [(-0.6, s(DECK + 2.6, 1.3)), (0.4, s(DECK + 2.6, 1.3))], G, root, bevel=0.02)
    k.box("bridge_windows", (2.62, 0.9, 0.22), (0, -0.1, DECK + 2.3), "glass", parent=root, bevel=False)
    for i in range(9):
        k.box("window_frame", (0.04, 0.92, 0.26), (-1.3 + i * 0.325, -0.1, DECK + 2.3), "brass", parent=root,
              bevel=False)
    k.box("bridge_roof", (2.9, 1.3, 0.08), (0, -0.1, DECK + 2.64), WORN, parent=root, bevel=0.01)
    for sx in (-1, 1):
        k.box("wing_band", (0.012, 4.2, 0.18), (sx * 2.31, -1.6, DECK + 0.95), fx.RED, parent=root, bevel=False)
        for y in (-3.0, -1.0):
            fx.gauge(k, root, (sx * 2.32, y, DECK + 0.5), (sx, 0, 0), r=0.09)


def _mast(k, root):
    """Tripod mast: one leg up from the bridge, two raked back; fighting top, searchlight
    platform, yard with aerials, battle flag."""
    top = Vector((0, -1.0, 10.6))
    feet = [Vector((0, 0.0, DECK + 2.65)), Vector((-1.0, -2.0, DECK + 1.3)), Vector((1.0, -2.0, DECK + 1.3))]
    for f in feet:
        k.tube("mast_leg", f, top, 0.1, WORN, radius_end=0.07, parent=root, segs=12)
    ft = top + Vector((0, 0, -1.4))
    k.cylinder("fighting_top", 0.75, 0.7, ft, G, segs=24, parent=root, bevel=0.02, radius_top=0.85)
    k.cylinder("top_band", 0.82, 0.14, ft + Vector((0, 0, 0.2)), fx.RED, segs=24, parent=root, bevel=False)
    k.box("top_windows", (1.0, 1.0, 0.12), ft + Vector((0, 0, 0.15)), "glass", parent=root, bevel=False)
    k.cylinder("top_rim", 0.88, 0.05, ft + Vector((0, 0, 0.37)), "brass", segs=24, parent=root, bevel=False)
    sp = top + Vector((0, 0.1, -3.4))
    k.box("light_platform", (1.6, 0.9, 0.06), sp, "iron_black", parent=root, bevel=False)
    for sx in (-1, 1):
        _lamp(k, root, sp + Vector((sx * 0.5, 0.2, 0.3)), (0, 1, 0.05), 0.24)
    k.tube("topmast", top, top + Vector((0, -0.1, 1.6)), 0.05, WORN, radius_end=0.03, parent=root, segs=8)
    y0 = top + Vector((0, -0.05, 0.6))
    k.tube("yard", y0 + Vector((-1.6, 0, 0)), y0 + Vector((1.6, 0, 0)), 0.035, WORN, parent=root, segs=8)
    for sx in (-1, 1):
        k.tube("aerial", y0 + Vector((sx * 1.55, 0, 0)), Vector((sx * 1.3, -7.4, DECK + 0.3)), 0.008, "gunmetal",
               parent=root, segs=4, bevel=False)
        k.tube("stay", y0 + Vector((sx * 1.55, 0, 0)), Vector((sx * 1.0, 6.5, DECK + 0.4)), 0.008, "gunmetal",
               parent=root, segs=4, bevel=False)
    k.flag("battle_flag", 1.4, 0.8, top + Vector((0, -0.1, 1.2)), "cloth_oxblood", parent=root, waves=2, amp=0.06)


def _funnels(k, root):
    for i, y in enumerate((-2.6, -3.6, -4.6)):
        b = Vector((0, y + 0.3, DECK + 1.3))
        top = b + Vector((0, -0.4, 2.9 - 0.2 * i))
        k.tube("funnel", b, top, 0.36, G, radius_end=0.34, parent=root, segs=22)
        d = (top - b).normalized()
        k.tube("funnel_band", b + d * 2.1, b + d * 2.4, 0.365, fx.RED, parent=root, segs=22, bevel=False)
        k.tube("funnel_ring", b + d * 1.7, b + d * 1.77, 0.37, "brass", parent=root, segs=22, bevel=False)
        k.tube("funnel_cap", top, top + d * 0.12, 0.38, "iron_black", parent=root, segs=22, bevel=False)
        k.tube("funnel_soot", top - d * 0.02, top + d * 0.13, 0.29, "bore", parent=root, segs=18, bevel=False)


def _casemates(k, root):
    """Secondary guns in casemates along both sides, a lifeboat each side aft."""
    for sx in (-1, 1):
        for y in (3.2, 0.6, -2.0, -4.0):
            c = Vector((sx * 3.72, y, DECK - 0.75))
            k.lathe("casemate", [(0.0, 0.5), (0.18, 0.45), (0.32, 0.28), (0.38, 0.0)], G, segs=24, loc=c,
                    rot=(0, 0, -sx * math.pi / 2), parent=root)
            k.tube("secondary_gun", c + Vector((sx * 0.3, 0, 0.02)), c + Vector((sx * 0.4, 1.4, 0.06)), 0.05,
                   "gunmetal", parent=root, segs=10)
        k.lathe("lifeboat", [(-1.2, 0.0), (-1.1, 0.25), (0.0, 0.38), (1.0, 0.3), (1.25, 0.0)], "timber_tarred",
                segs=16, loc=(sx * 2.85, -6.3, DECK + 0.45), parent=root).scale = (1, 1, 0.6)
        k.tube("davit", (sx * 3.3, -5.5, DECK), (sx * 3.0, -5.6, DECK + 1.1), 0.04, "iron_black", parent=root,
               segs=8)
