"""Flying boat of the Iron Concord (bg: „Летяща лодка“, game id `boat`): a slow, armoured
flyer that bombs what is under it. Real size: a 12 m wooden boat hung under a 16 m
gas bag; 2.8 m beam, 9 m from keel to the top of the bag.

Build: a clinker-built, tarred oak hull with a keel, a raked stem carrying a brass ram
beak and a transom stern with a big rudder; a deck with a steam engine house amidships
(brass stack), hatches and rails; two outriggers at the stern carry the four-bladed
pusher propellers. Above it a soft gas bag of doped canvas gores in a rope net, oxblood
bands at both ends, joined to the gunwales by rows of rigging lines. Under the keel a
rack of bombs.

Concord touches: slate armour plates along the upper hull, oxblood bands, brass
fittings, the emblem on both sides of the bag and the hull, a pennant at the stern.

What makes it unmistakable at game zoom: a real boat in the sky, a pale bag over it.
The airship is one grey cigar with no boat.

FLYING: rendered without a ground shadow; the game draws a dark ellipse below it.
Movement: the propellers turn (4 frames, played at MOVE_FPS whatever the speed).
"""
import math

from mathutils import Vector

from .. import materials_photoreal as mp
from ..geo import Kit
from . import faction as fx
from . import vehicle

SPRITE_FRAME_M = 19.0
LENGTH_M = 16.0
RADIUS_M = 7.2
FLYING = True
FLIGHT_HEIGHT_M = 11.0
G, WORN = "paint_enemy", "paint_enemy_worn"
HULL_Y = 6.0          # half length of the hull
BAG_R, BAG_Z, BAG_L = 2.15, 5.9, 6.6   # measured off the Gemini picture: bag ~ hull length
MOVE_FRAMES = 4
MOVE_KIND = "props"
MOVE_CYCLE_M = None
MOVE_FPS = 20
_MOTION = vehicle.Motion(MOVE_FRAMES)


def set_move_frame(f, scene=None):
    _MOTION.set(f)


def build(style, level=1):
    global _MOTION
    _MOTION = vehicle.Motion(MOVE_FRAMES)
    k = Kit(style)
    root = k.empty("boat")
    mp.set_reference(root)
    body = k.empty("body", (0, 0, -2.5), parent=root)
    body.rotation_euler = (math.radians(-2), math.radians(2), 0)
    _hull(k, body)
    _deck(k, body)
    _bag(k, body)
    _rigging(k, body)
    _props(k, body)
    _bombs(k, body)
    _crew(k, body)
    return root, root


def _half_beam(y):
    t = y / HULL_Y
    return 1.4 * math.sqrt(max(0.0, 1 - t ** 4)) if t > 0 else 1.4 * (1 - 0.35 * (-t) ** 3)


def _sheer(y):
    """Gunwale height: the sheer line rises to the bow and a little to the stern."""
    t = y / HULL_Y
    return 0.15 + (0.9 * t ** 2 if t > 0 else 0.45 * t ** 2)


def _hull(k, body):
    secs = []
    for i in range(17):
        y = -HULL_Y + 0.02 + (2 * HULL_Y - 0.1) * i / 16
        w = max(_half_beam(y), 0.06)
        keel = -1.7 + 0.9 * max(0.0, y / HULL_Y) ** 3 + 0.4 * max(0.0, -y / HULL_Y) ** 2
        sh = _sheer(y)
        secs.append((y, [(0.0, keel), (w * 0.3, keel + 0.1), (w * 0.85, keel + 0.75), (w, sh - 0.55), (w * 0.97, sh),
                         (0.0, 0.0)]))
    vehicle.hull(k, "hull", secs, "timber_tarred", body, bevel=0.01)
    # clinker strakes: planks overlapping along the sides
    for sx in (-1, 1):
        for row in range(4):
            f = 0.25 + row * 0.2
            pts = []
            for i in range(13):
                y = -HULL_Y + 0.3 + (2 * HULL_Y - 0.9) * i / 12
                w = max(_half_beam(y), 0.08)
                zk = -1.7 + 0.9 * max(0.0, y / HULL_Y) ** 3 + 0.4 * max(0.0, -y / HULL_Y) ** 2
                zs = _sheer(y) - 0.55
                g = 0.15 + 0.22 * row
                pts.append(Vector((sx * (w * (0.45 + 0.55 * g) + 0.015), y, zk + (zs - zk) * g)))
            k.hose("strake", pts, 0.022, "timber_oak", parent=body)
        # slate armour plates along the upper hull, oxblood band, rivets
        for j in range(6):
            y = -4.6 + j * 1.75
            w = _half_beam(y)
            k.box("armour_plate", (0.03, 1.74, 0.62), (sx * (w + 0.0), y, _sheer(y) - 0.36), G if j % 2 else WORN,
                  parent=body, bevel=0.006)
        k.hose("faction_band", [Vector((sx * (_half_beam(y) + 0.02), y, _sheer(y) - 0.07))
                                for y in [-5.4 + 10.4 * j / 12 for j in range(13)]], 0.05, fx.RED, parent=body)
        fx.emblem(k, body, (sx * 1.44, -1.3, _sheer(-1.3) - 0.3), (sx, 0, 0), r=0.2)
    k.box("keel", (0.12, 2 * HULL_Y - 2.6, 0.18), (0, -0.6, -1.72), "timber_oak", parent=body, bevel=0.01)
    # raked stem with the brass ram beak, rudder at the stern
    k.beam("stem", (0, HULL_Y - 0.6, -0.9), (0, HULL_Y + 0.25, 1.4), (0.14, 0.16), "timber_oak", parent=body)
    k.lathe("ram_beak", [(0.0, 0.14), (0.3, 0.12), (0.7, 0.0)], "brass", segs=16,
            loc=(0, HULL_Y - 0.05, -0.5), parent=body)
    k.plate("rudder", [(-HULL_Y - 0.05, 0.1), (-HULL_Y - 0.05, -1.4), (-HULL_Y - 0.9, -1.25),
                       (-HULL_Y - 0.9, -0.1)], 0.08, 0.0, "timber_tarred", parent=body, bevel=0.01)
    k.box("rudder_band", (0.1, 0.85, 0.1), (0, -HULL_Y - 0.47, -0.5), "brass", parent=body, bevel=False)


def _deck(k, body):
    for sx in (-1, 1):
        k.hose("gunwale", [Vector((sx * _half_beam(y) * 0.97, y, _sheer(y) + 0.03))
                           for y in [-HULL_Y + 0.1 + (2 * HULL_Y - 0.4) * j / 16 for j in range(17)]], 0.06,
               "timber_oak", parent=body)
        rail = [Vector((sx * _half_beam(y) * 0.93, y, _sheer(y) + 0.65)) for y in (-4.8, -2.4, 0.0, 2.4, 4.0)]
        k.hose("hand_rail", rail, 0.018, "brass", parent=body)
        for p in rail:
            k.tube("stanchion", p - Vector((0, 0, 0.62)), p, 0.014, "iron_black", parent=body, segs=6, bevel=False)
    # engine house amidships with the stack, hatches fore and aft
    k.box("engine_house", (1.5, 2.2, 1.0), (0, -1.6, 0.67), "steel_sheet", parent=body, bevel=0.02)
    k.cylinder("house_roof", 0.78, 2.3, (0, -0.47, 1.12), "steel_sheet_worn", segs=24, rot=(math.pi / 2, 0, 0),
               parent=body, bevel=0.01).scale = (1, 0.3, 1)
    for sx in (-1, 1):
        fx.rivets(k, body, (sx * 0.76, -2.65, 0.3), (sx * 0.76, -0.55, 0.3), 12, (sx, 0, 0), r=0.012)
        fx.rivets(k, body, (sx * 0.76, -2.65, 1.1), (sx * 0.76, -0.55, 1.1), 12, (sx, 0, 0), r=0.012)
    k.box("house_band", (1.52, 0.2, 1.01), (0, -0.7, 0.67), fx.RED, parent=body, bevel=False)
    for sx in (-1, 1):
        for i in range(3):
            k.cylinder("porthole", 0.09, 0.04, (sx * 0.76, -2.3 + i * 0.5, 0.85), "brass", segs=16,
                       rot=(0, math.pi / 2, 0), parent=body, bevel=False)
    fx.stack(k, body, (0.3, -2.2, 1.2), 1.1, r=0.12)
    fx.gauge(k, body, (0, -0.48, 0.9), (0, 1, 0), r=0.07)
    for y in (1.6, 3.2):
        k.box("hatch", (0.8, 0.9, 0.08), (0, y, 0.2), "timber_oak", parent=body, bevel=0.01)
        k.box("hatch_band", (0.82, 0.06, 0.09), (0, y, 0.2), "iron_black", parent=body, bevel=False)
    k.box("wheel_house", (0.5, 0.5, 0.9), (0, -4.6, 0.62), "timber_oak", parent=body, bevel=0.01)
    k.cylinder("helm", 0.3, 0.05, (0, -4.3, 1.0), "brass", segs=20, rot=(math.pi / 2, 0, 0), parent=body,
               bevel=False)
    fx.lamp(k, body, (0.35, HULL_Y - 0.4, 0.95), (0, 1, 0.2), r=0.1)
    # brass bow gun on a pivot, pointing over the stem
    zb = _sheer(HULL_Y - 0.6) + 0.15
    k.cylinder("bow_pivot", 0.22, 0.25, (0, HULL_Y - 0.9, zb), "iron_black", segs=16, parent=body, bevel=0.01)
    k.lathe("bow_gun", [(-0.4, 0.0), (-0.4, 0.14), (0.0, 0.15), (0.2, 0.11), (1.6, 0.08), (1.65, 0.11), (1.8, 0.11),
                        (1.8, 0.0)], "brass", segs=18, loc=(0, HULL_Y - 0.9, zb + 0.2), parent=body)
    fx.pennant(k, body, (0, -5.4, 0.2), h=1.4, w=0.6)


def _bag_r(y):
    t = y / BAG_L
    return BAG_R * math.sqrt(max(0.0, 1 - abs(t) ** 2.6))


def _bag(k, body):
    ys = [-BAG_L + 2 * BAG_L * i / 48 for i in range(49)]
    bag = k.lathe("gas_bag", [(y, _bag_r(y)) for y in ys], "canvas_cream", segs=32, loc=(0, 0, BAG_Z), parent=body)
    # wide oxblood bands round both ends (user's Gemini ref)
    for y in (-BAG_L + 0.75, BAG_L - 1.45):
        ring = [(y + 0.7 * i / 6, _bag_r(y + 0.7 * i / 6) + 0.015) for i in range(7)]
        vehicle.ring_lathe(k, "bag_band", [(ring[0][0], ring[0][1] - 0.03)] + ring + [(ring[-1][0], ring[-1][1] - 0.03)],
                           fx.RED, segs=24, loc=(0, 0, BAG_Z), parent=body)
    # rope net in diamonds: two families of helical lines over the bag
    ys = [-BAG_L + 0.5 + (2 * BAG_L - 1.0) * j / 36 for j in range(37)]
    for i in range(14):
        a0 = 2 * math.pi * i / 14
        for sgn in (-1, 1):
            pts = []
            for y in ys:
                a = a0 + sgn * y * 0.5
                r = _bag_r(y) + 0.03
                pts.append(Vector((r * math.cos(a), y, BAG_Z + r * math.sin(a))))
            k.hose("net_line", pts, 0.014, "rope", parent=body)
    for y in (-3.5, 0.0, 3.5):
        r = _bag_r(y) + 0.03
        vehicle.ring_lathe(k, "net_ring", [(y - 0.03, r - 0.01), (y - 0.03, r + 0.02), (y + 0.03, r + 0.02),
                                           (y + 0.03, r - 0.01)], "rope", segs=24, loc=(0, 0, BAG_Z), parent=body)
    for sx in (-1, 1):
        fx.emblem(k, body, (sx * (BAG_R + 0.04), 0.3, BAG_Z), (sx, 0, 0), r=0.9)
    fx.emblem(k, body, (0, 0.5, BAG_Z + BAG_R + 0.03), (0, 0, 1), r=0.7)


def _rigging(k, body):
    """Rigging lines from the net's lower edge down to the gunwales, a spar along each side."""
    a = -0.55
    for sx in (-1, 1):
        aa = math.pi - a if sx < 0 else a
        k.tube("bag_spar", (sx * 1.55, -4.6, BAG_Z - 1.45), (sx * 1.55, 4.2, BAG_Z - 1.45), 0.05, "timber_oak",
               parent=body, segs=8, bevel=False)
        for y in (-4.5, -2.5, -0.5, 1.5, 3.5):
            top = Vector((_bag_r(y) * math.cos(aa), y, BAG_Z + _bag_r(y) * math.sin(aa)))
            k.tube("rigging", Vector((sx * 1.33, y, 0.27)), top, 0.012, "rope", parent=body, segs=5, bevel=False)


def _prop(k, body, hub, r=1.0):
    p = k.empty("propeller", hub, parent=body)
    for q in range(4):
        a = q * math.pi / 2 + math.pi / 4
        d = Vector((math.cos(a), 0, math.sin(a)))
        k.beam("blade", d * 0.1, d * r, (0.18, 0.03), "timber_honey", section_end=(0.1, 0.02), parent=p,
               bevel=False)
        k.beam("blade_tip", d * (r - 0.08), d * r, (0.105, 0.024), "brass", parent=p, bevel=False)
    k.cylinder("spinner", 0.14, 0.24, (0, 0, 0), "brass", segs=16, rot=(math.pi / 2, 0, 0), parent=p,
               radius_top=0.02)
    _MOTION.prop(p, axis=1, symmetry=4)
    return p


def _props(k, body):
    for sx in (-1, 1):
        hub = Vector((sx * 2.6, -4.6, 0.6))
        k.beam("outrigger", (sx * 1.3, -4.2, 0.4), hub + Vector((0, 0.3, -0.05)), (0.12, 0.12), "timber_oak",
               parent=body, bevel=0.01)
        k.tube("outrigger_stay", (sx * 1.3, -4.9, 0.25), hub + Vector((0, 0.3, 0)), 0.03, "steel_worn",
               parent=body, segs=6, bevel=False)
        k.lathe("prop_housing", [(-0.4, 0.0), (-0.35, 0.18), (0.3, 0.2), (0.45, 0.0)], G, segs=20,
                loc=hub + Vector((0, 0.45, 0)), parent=body)
        _prop(k, body, hub)


def _bombs(k, body):
    k.box("bomb_rack", (0.5, 2.6, 0.06), (0, 0.2, -1.45), "iron_black", parent=body, bevel=False)
    for i in range(5):
        for sx in (-1, 1):
            c = Vector((sx * 0.16, -0.8 + i * 0.5, -1.65))
            k.lathe("bomb", [(-0.28, 0.0), (-0.24, 0.07), (0.05, 0.12), (0.2, 0.09), (0.28, 0.0)], G, segs=16,
                    loc=c, parent=body)
            k.cylinder("bomb_band", 0.121, 0.05, c + Vector((0, 0.1, 0)), fx.RED, segs=16, rot=(-math.pi / 2, 0, 0),
                       parent=body, bevel=False)


# crew on deck, as in the reference: men at the rails fore and aft, a helmsman
CREW = [  # x, y, yaw deg, height, skin, shape
    (0.75, 2.6, -70, 1.78, "skin", dict(ancestry={"caucasian": 0.8, "asian": 0.2}, muscle=0.5)),
    (-0.7, 2.2, 75, 1.75, "skin_fair", dict(ancestry={"caucasian": 1.0}, muscle=0.5, weight=0.45)),
    (0.4, 3.6, -20, 1.82, "skin_olive", dict(ancestry={"caucasian": 0.6, "african": 0.4}, muscle=0.55)),
    (-0.75, 0.6, 90, 1.76, "skin", dict(ancestry={"caucasian": 0.7, "asian": 0.3}, weight=0.5)),
    (0.8, -3.4, -95, 1.8, "skin_dark", dict(ancestry={"african": 0.9, "caucasian": 0.1}, muscle=0.52)),
    (0.0, -4.0, 0, 1.77, "skin_fair", dict(ancestry={"caucasian": 1.0}, muscle=0.5)),
]
DECK_Z = 0.17


def _crew(k, body):
    import bpy
    from .. import mhuman as mh
    from . import infantry as inf
    men = []
    for i, (x, y, yaw, h, skin, shape) in enumerate(CREW):
        man = k.empty(f"deckhand{i}", (x, y, DECK_Z), parent=body)
        man.rotation_euler = (0, 0, math.radians(yaw))
        shape = dict(shape, height=0.5 + (h - 1.78) * 2.0)
        p, grips = inf.soldier(k, man, 10 + i, h, skin, shape, "rifle")
        men.append((p, grips))
    bpy.context.view_layer.update()
    for p, grips in men:
        for pb in p.rig.pose.bones:
            if pb.name.startswith(("hand_ik", "f_", "thumb")):
                pb.rotation_mode = "QUATERNION"
        mh.close_hands(p, grips, carry="DEF-spine.003")
    bpy.context.view_layer.update()
