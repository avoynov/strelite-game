"""Light cavalry of the Iron Concord (bg: „Конник“, game id `rider`): one trooper on a
galloping horse; they come in packs of six. Real size: horse 1.55 m at the withers,
2.5 m nose to tail; the trooper 1.78 m.

The horse is the tarkan's horse (pegasus.horse_head, the same measured head, torso and
neck sweeps) at real size, a bay with a black mane and tail, in field tack: bridle,
reins, a saddle on an oxblood saddle cloth with the emblem, stirrups, a rolled cloak and
a sabre on the saddle. Its legs are jointed (shoulder or hip, elbow or stifle, carpus or
hock, fetlock) and move in a four-beat gallop (the transverse gallop, right lead).

The trooper is the infantry's man (MakeHuman on the Rigify meta-rig, SOP 5a) with the
infantry's helmet, scarf and belt kit, a carbine slung across the back, seated by
mh.Rider: pelvis in the saddle, boots in the stirrups, hands on the reins.

What makes it unmistakable at game zoom: a horse (four legs, long head and neck, tail)
with a man upright on it, an oxblood cloth under the saddle. The bikers are lower, with
wheels.

Movement: the gallop, distance driven (8 frames per stride of MOVE_CYCLE_M metres).
"""
import math

from mathutils import Matrix, Vector

from .. import materials_photoreal as mp
from .. import mhuman as mh
from ..geo import Kit
from . import faction as fx
from . import infantry as inf
from .giant import ellipsoid
from .harpoon import _sweep, _curve3
from .pegasus import HEAD_A, HEAD_D, HEAD_O, horse_head

SPRITE_FRAME_M = 6.0
LENGTH_M = 2.6
RADIUS_M = 1.28
MOVE_FRAMES = 8
MOVE_KIND = "walk"
MOVE_CYCLE_M = 4.0           # metres per gallop stride
HS = 1.2                     # the pegasus horse's points are a 1.3 m pony: scaled to a 1.55 m horse
COAT, MANE, HOOF = "horsehair_brown", "hair", "black_gloss"
# leg chains in the horse's (unscaled) space: top joint, elbow/stifle, carpus/hock, fetlock, pastern, toe
FORE = [Vector(v) for v in ((0.19, 0.62, 1.02), (0.17, 0.5, 0.77), (0.16, 0.55, 0.42), (0.16, 0.57, 0.14),
                            (0.16, 0.61, 0.06), (0.16, 0.64, 0.0))]
HIND = [Vector(v) for v in ((0.2, -0.72, 1.02), (0.22, -0.42, 0.82), (0.18, -0.78, 0.5), (0.17, -0.72, 0.14),
                            (0.17, -0.7, 0.06), (0.17, -0.68, 0.0))]
# transverse gallop, right lead: phase of each foot's touch-down within the stride
PHASE = {("hind", -1): 0.0, ("hind", 1): 0.12, ("fore", -1): 0.38, ("fore", 1): 0.5}
_RIG = {"legs": [], "bob": None}


def set_move_frame(f, scene=None):
    ph = f / MOVE_FRAMES
    for kind, sx, joints in _RIG["legs"]:
        a, b, c, d = _gait(kind, (ph - PHASE[(kind, sx)]) % 1.0)
        for e, ang in zip(joints, (a, b, c, d)):
            e.rotation_euler = (ang, 0, 0)
    bob = _RIG["bob"]
    if bob is not None:
        bob.location.z = 0.05 * math.cos(2 * math.pi * (ph - 0.25))
        bob.rotation_euler = (0.04 * math.sin(2 * math.pi * ph), 0, 0)


def _gait(kind, q):
    """Joint angles (top, middle, lower, fetlock) about +X at stride fraction q, q = 0 at
    touch-down. Stance (q < 0.4): the leg sweeps from forward to back, straight; swing:
    it folds and reaches forward again."""
    st = 0.4
    if q < st:
        t = q / st
        A = 0.45 if kind == "fore" else 0.4
        top = A * (1 - 2 * t)
        sw = 0.0
        fet = -0.35 * math.sin(math.pi * t)            # the fetlock sinks under the weight
    else:
        t = (q - st) / (1 - st)
        A = 0.45 if kind == "fore" else 0.4
        top = -A + 2 * A * (0.5 - 0.5 * math.cos(math.pi * t))
        sw = math.sin(math.pi * t)
        fet = 0.0
    if kind == "fore":
        return top, 0.35 * sw, -1.5 * sw, fet - 0.4 * sw
    return top, 0.55 * sw, -0.95 * sw, fet - 0.3 * sw


def build(style, level=1):
    k = Kit(style)
    root = k.empty("rider")
    mp.set_reference(root)
    _RIG["legs"] = []
    bob = k.empty("gallop_bob", (0, 0, 0), parent=root)
    _RIG["bob"] = bob
    horse = k.empty("horse", (0, 0.15, 0), parent=bob)
    horse.scale = (HS, HS, HS)
    _horse(k, horse)
    _tack(k, horse)
    _trooper(k, bob, horse)
    set_move_frame(0)
    return root, root


def _leg(k, horse, kind, sx, chain, radii):
    pts = [Vector((sx * v.x, v.y, v.z)) for v in chain]
    joints, parent, prev = [], horse, Vector((0, 0, 0))
    for i in range(4):
        e = k.empty(f"{kind}_joint{i}", pts[i] - prev, parent=parent)
        joints.append(e)
        parent, prev = e, pts[i]
    # segments in each joint's own space
    j0, j1, j2, j3 = joints
    _sweep(k, j0, [Vector((0, (0.05 if kind == "hind" else -0.05), 0.06)), pts[1] - pts[0],
                   (pts[1] - pts[0]).lerp(pts[2] - pts[0], 0.15)], radii[0], COAT, None, None, n=14,
           name=f"{kind}_upper")
    # each segment starts a little above its joint so the joints stay closed when they bend
    _sweep(k, j1, [Vector((0, 0, 0.07)), Vector((0, 0, 0.0)), (pts[2] - pts[1]) * 0.5, pts[2] - pts[1]],
           [radii[1][0] * 0.9] + radii[1], COAT, None, None, n=14, name=f"{kind}_middle")
    _sweep(k, j2, [Vector((0, 0, 0.05)), Vector((0, 0, 0.0)), pts[3] - pts[2]], [radii[2][0]] + radii[2], MANE,
           None, None, n=12, name=f"{kind}_cannon")
    _sweep(k, j3, [Vector((0, 0, 0.04)), Vector((0, 0, 0.0)), pts[4] - pts[3], pts[4] - pts[3] + Vector((0, 0.01, -0.03))],
           [radii[3][0] * 1.1] + radii[3], MANE, None, None, n=12, name=f"{kind}_pastern")
    toe = pts[5] - pts[3]
    k.cylinder("hoof", 0.065, 0.085, toe + Vector((0, 0, 0.0425)), HOOF, segs=16, radius_top=0.052, parent=j3)
    _RIG["legs"].append((kind, sx, joints))


def _horse(k, p):
    torso = [(0.76, 1.0, 0.15, 0.2), (0.62, 1.06, 0.23, 0.35), (0.4, 1.1, 0.27, 0.4), (0.12, 1.04, 0.29, 0.34),
             (-0.2, 1.04, 0.29, 0.33), (-0.5, 1.08, 0.27, 0.32), (-0.75, 1.1, 0.22, 0.27), (-0.92, 1.12, 0.1, 0.13)]
    _sweep(k, p, [Vector((0, y, z)) for y, z, w, h in torso], [h for *_, h in torso], COAT,
           [(w / h, 1.0) for y, z, w, h in torso], None, n=24, name="torso")
    neck = [(0.5, 1.22, 0.19, 0.3), (0.72, 1.32, 0.17, 0.26), (0.92, 1.4, 0.14, 0.2), (1.1, 1.48, 0.11, 0.15),
            (1.2, 1.52, 0.1, 0.13)]
    _sweep(k, p, [Vector((0, y, z)) for y, z, w, h in neck], [h for *_, h in neck], COAT,
           [(w / h, 1.0) for y, z, w, h in neck], None, n=20, name="neck")
    horse_head(k, p, HEAD_O, HEAD_A, HEAD_D, COAT, MANE, strap="leather", fit="brass")
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    for sx in (-1, 1):
        ellipsoid(k, p, (sx * 0.2, 0.5, 1.02), (X, Y, Z), (0.1, 0.2, 0.3), COAT, "shoulder")
        ellipsoid(k, p, (sx * 0.17, -0.6, 1.04), (X, Y, Z), (0.1, 0.26, 0.27), COAT, "haunch")
        _leg(k, p, "fore", sx, FORE, ([0.12, 0.11, 0.075], [0.075, 0.065, 0.055], [0.055, 0.045], [0.045, 0.05, 0.05]))
        _leg(k, p, "hind", sx, HIND, ([0.15, 0.12, 0.09], [0.09, 0.075, 0.06], [0.06, 0.045], [0.045, 0.05, 0.05]))
    for i in range(28):                                   # mane: thick locks lying on the right of the neck
        f = i / 27
        b = Vector((0, 1.13, 1.6)).lerp(Vector((0, 0.45, 1.46)), f) + Vector((0, 0, 0.06 * math.sin(math.pi * f)))
        ln = 0.13 + 0.05 * math.sin(i * 2.3) ** 2
        q = [b, b + Vector((0.04, -0.03, 0.01)), b + Vector((0.09, -0.08 - ln * 0.3, -ln * 0.35)),
             b + Vector((0.11, -0.12 - ln * 0.5, -ln * 0.7))]
        _sweep(k, p, q, [0.03, 0.028, 0.018, 0.002], MANE, [(1.0, 0.5)] * 4, None, n=8, name="mane")
    tail = _curve3([tuple(q) for q in ((0, -0.9, 1.2), (0, -1.08, 1.18), (0, -1.3, 1.05), (0.02, -1.5, 0.85))], 10)
    m = len(tail)
    _sweep(k, p, tail, [0.05 + 0.07 * math.sin(math.pi * min(1.0, 1.3 * i / (m - 1))) ** 0.7 for i in range(m)],
           MANE, None, None, n=12, name="tail")


SADDLE_Y, SADDLE_Z = 0.12, 1.36        # horse space: top of the saddle seat


def _tack(k, p):
    # oxblood saddle cloth with the emblem on both sides, saddle, girth, rolled cloak, sabre
    for sx in (-1, 1):
        k.box("saddle_cloth", (0.02, 0.8, 0.5), (sx * 0.3, SADDLE_Y - 0.08, 1.07), "cloth_oxblood",
              rot=(0, -sx * 0.15, 0), parent=p, bevel=0.01)
        k.box("cloth_trim", (0.022, 0.82, 0.04), (sx * 0.34, SADDLE_Y - 0.08, 0.83), "brass", rot=(0, -sx * 0.15, 0),
              parent=p, bevel=False)
        fx.emblem(k, p, (sx * 0.325, SADDLE_Y - 0.22, 1.03), (sx, 0, -0.15), r=0.11)
        k.box("girth", (0.03, 0.07, 0.42), (sx * 0.27, 0.32, 0.92), "leather", rot=(0, sx * 0.3, 0), parent=p,
              bevel=False)
        k.tube("stirrup_leather", (sx * 0.27, SADDLE_Y + 0.08, 1.28), (sx * 0.34, SADDLE_Y + 0.12, 0.82), 0.012,
               "leather", parent=p, segs=6, bevel=False)
        k.torus("stirrup", 0.055, 0.008, (sx * 0.34, SADDLE_Y + 0.12, 0.78), "steel_worn", rot=(0, math.pi / 2, 0),
                parent=p, segs=14, tube_segs=4)
    k.lathe("saddle", [(-0.25, 0.0), (-0.24, 0.09), (-0.1, 0.13), (0.12, 0.13), (0.22, 0.1), (0.25, 0.0)],
            "leather", segs=20, loc=(0, SADDLE_Y, SADDLE_Z - 0.1), parent=p).scale = (1.25, 1, 0.8)
    k.cylinder("pommel", 0.04, 0.08, (0, SADDLE_Y + 0.24, SADDLE_Z + 0.0), "brass", segs=12, parent=p, bevel=False)
    k.tube("cloak_roll", (-0.25, SADDLE_Y - 0.33, SADDLE_Z - 0.02), (0.25, SADDLE_Y - 0.33, SADDLE_Z - 0.02), 0.08,
           "tunic_slate", parent=p, segs=16)
    k.tube("cloak_roll_front", (-0.22, SADDLE_Y + 0.32, SADDLE_Z + 0.02), (0.22, SADDLE_Y + 0.32, SADDLE_Z + 0.02),
           0.065, "tunic_slate", parent=p, segs=16)
    for x in (-0.15, 0.15):
        k.torus("roll_strap", 0.085, 0.01, (x, SADDLE_Y - 0.33, SADDLE_Z - 0.02), "leather", rot=(0, math.pi / 2, 0),
                parent=p, segs=14, tube_segs=4)
    k.tube("scabbard", (-0.3, SADDLE_Y + 0.1, 1.2), (-0.33, SADDLE_Y - 0.6, 0.98), 0.02, "leather", parent=p,
           segs=8, radius_end=0.015)
    k.tube("sabre_hilt", (-0.3, SADDLE_Y + 0.1, 1.2), (-0.29, SADDLE_Y + 0.22, 1.24), 0.014, "brass", parent=p,
           segs=8, bevel=False)
    # reins from the bit rings back to the trooper's hands (the hands are set to meet them)
    bit = HEAD_O + HEAD_A * 0.5 + HEAD_D * -0.05
    for sx in (-1, 1):
        k.hose("rein", [bit + Vector((sx * 0.05, 0, 0)), Vector((sx * 0.09, 0.85, 1.3)),
                        Vector((sx * 0.09, REIN_HAND.y / HS - 0.12, REIN_HAND.z / HS))], 0.007, "leather", parent=p)


REIN_HAND = Vector((0.1, 0.78, 1.83))      # trooper-space hands on the reins (bob space, metres)


def _trooper(k, bob, horse):
    shape = dict(ancestry={"caucasian": 0.75, "asian": 0.25}, muscle=0.52, weight=0.44, height=0.5)
    man = k.empty("trooper_root", (0, 0, 0), parent=bob)
    p = mh.Person(k, man, "trooper", 1.78, shape, "skin")
    mh.field_uniform(p)
    mh.moustache(p)
    s = p.s
    bvh = p.surface()
    tunic = p.surface(["tunic"])

    def front(x, z):
        return p.hit(tunic, (x, 1.0, z), (0, -1, 0))

    def back(x, z):
        return p.hit(tunic, (x, -1.0, z), (0, 1, 0))
    inf._helmet(k, p)
    inf._gear(k, p, "rifle", front, back, bvh, pack=False)
    zc = p.J("neck").z
    hb, _ = back(0.0, zc - 0.28 * s)
    u = Vector((-0.88, 0.0, 0.47)).normalized()
    rf = k.empty("carbine", hb + Vector((0.17 * s, -0.05, -0.07 * s)), parent=p.g)
    xa = Vector((0, -1, 0))
    rf.rotation_euler = Matrix((xa, u, xa.cross(u))).transposed().to_euler()
    inf._rifle(k, rf)
    rf.scale = (0.85, 0.85, 0.85)
    p.attach(rf, "DEF-spine.003")
    # seat: horse space -> bob space (the horse empty sits 0.15 m forward and is scaled HS)
    def hs(v):
        return Vector((v[0] * HS, v[1] * HS + 0.15, v[2] * HS))
    seat = hs((0, SADDLE_Y, SADDLE_Z)) + Vector((0, 0.0, 0.1 * s))
    pegs = {"R": hs((0.34, SADDLE_Y + 0.14, 0.8)), "L": hs((-0.34, SADDLE_Y + 0.14, 0.8))}
    fwd_down = Vector((0, 0.55, -0.45)).normalized()
    bars = {"R": (Vector((REIN_HAND.x, REIN_HAND.y, REIN_HAND.z)), fwd_down, Vector((-1, 0.3, 0.2)).normalized()),
            "L": (Vector((-REIN_HAND.x, REIN_HAND.y, REIN_HAND.z)), fwd_down, Vector((1, 0.3, 0.2)).normalized())}
    mh.Rider(p, seat, pegs, bars, lean=0.25, chest=0.08, toe_out=0.2).pose()
    return p
