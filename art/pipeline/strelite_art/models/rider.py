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
COAT, MANE, HOOF = "horsehair_bay", "hair", "black_gloss"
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
    k.cylinder("hoof", 0.055, 0.07, toe + Vector((0, -0.005, 0.0)), HOOF, segs=16, radius_top=0.042, parent=j3)
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    knee = (0.042, 0.04, 0.05) if kind == "fore" else (0.04, 0.055, 0.05)
    ellipsoid(k, j2, (0, 0, 0), (X, Y, Z), knee, MANE if kind == "fore" else COAT, f"{kind}_knee")
    ellipsoid(k, j3, (0, 0.005, 0), (X, Y, Z), (0.042, 0.048, 0.045), MANE, f"{kind}_fetlock")
    _RIG["legs"].append((kind, sx, joints))


# sections (y, z centre, half width, half depth) to a 1.55 m bay's conformation: withers
# over the shoulder, dip behind them, deep girth, belly rising to the flank, round croup
TORSO = [(0.8, 1.01, 0.12, 0.15), (0.7, 1.0, 0.19, 0.25), (0.5, 0.97, 0.25, 0.33), (0.25, 0.93, 0.28, 0.31),
         (-0.05, 0.92, 0.29, 0.29), (-0.32, 0.96, 0.29, 0.27), (-0.58, 1.02, 0.28, 0.24),
         (-0.8, 1.05, 0.23, 0.2), (-0.93, 1.07, 0.15, 0.13), (-0.99, 1.08, 0.06, 0.06)]


def _horse(k, p):
    torso = TORSO
    body = [_sweep(k, p, [Vector((0, y, z)) for y, z, w, h in torso], [h for *_, h in torso], COAT,
                   [(w / h, 1.0) for y, z, w, h in torso], None, n=24, name="torso")]
    neck = [(0.5, 1.18, 0.19, 0.32), (0.72, 1.3, 0.17, 0.29), (0.92, 1.4, 0.14, 0.23), (1.1, 1.48, 0.11, 0.17),
            (1.2, 1.52, 0.1, 0.13)]
    body += [_sweep(k, p, [Vector((0, y, z)) for y, z, w, h in neck], [h for *_, h in neck], COAT,
           [(w / h, 1.0) for y, z, w, h in neck], None, n=20, name="neck")]
    horse_head(k, p, HEAD_O, HEAD_A, HEAD_D, COAT, MANE, strap="leather", fit="brass")
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    for sx in (-1, 1):
        sh = Vector((0, 0.35, 1)).normalized()            # the shoulder blade slopes back
        body.append(ellipsoid(k, p, (sx * 0.15, 0.55, 1.0), (X, sh.cross(X), sh), (0.11, 0.17, 0.3), COAT,
                              "shoulder"))
        body.append(ellipsoid(k, p, (sx * 0.14, -0.62, 1.0), (X, Y, Z), (0.15, 0.3, 0.27), COAT, "haunch"))
        _leg(k, p, "fore", sx, FORE, ([0.11, 0.1, 0.08], [0.075, 0.055, 0.042], [0.036, 0.033], [0.04, 0.03, 0.032]))
        _leg(k, p, "hind", sx, HIND, ([0.14, 0.11, 0.085], [0.075, 0.05, 0.04], [0.038, 0.034], [0.04, 0.03, 0.032]))
    _blend(k, p, body)
    for i in range(28):                                   # mane: thick locks lying on the right of the neck
        f = i / 27
        b = Vector((0, 1.13, 1.6)).lerp(Vector((0, 0.45, 1.46)), f) + Vector((0, 0, 0.06 * math.sin(math.pi * f)))
        ln = 0.13 + 0.05 * math.sin(i * 2.3) ** 2
        q = [b, b + Vector((0.04, -0.03, 0.01)), b + Vector((0.09, -0.08 - ln * 0.3, -ln * 0.35)),
             b + Vector((0.11, -0.12 - ln * 0.5, -ln * 0.7))]
        _sweep(k, p, q, [0.03, 0.028, 0.018, 0.002], MANE, [(1.0, 0.5)] * 4, None, n=8, name="mane")
    for j, (dx, dz, w) in enumerate(((0, 0, 1.0), (0.04, -0.04, 0.7), (-0.04, -0.06, 0.7), (0.0, -0.1, 0.5))):
        tail = _curve3([tuple(q) for q in ((0, -0.95, 1.18), (0, -1.12, 1.17), (dx, -1.35, 1.0 + dz),
                                           (dx * 1.5, -1.55, 0.78 + dz), (dx * 2, -1.7, 0.55 + dz))], 12)
        m = len(tail)
        _sweep(k, p, tail, [w * (0.04 + 0.055 * math.sin(math.pi * min(1.0, 1.15 * i / (m - 1))) ** 0.6)
                            for i in range(m)], MANE, [(1.0, 0.6)] * m, None, n=12, name="tail")


def _blend(k, p, objs):
    """Fuse the barrel, neck, shoulders and haunches into one skin: voxel remesh + smooth,
    so the muscles flow into each other instead of reading as separate balls."""
    import bmesh
    import bpy
    bm = bmesh.new()
    for o in objs:
        me = o.data.copy()
        me.transform(o.matrix_local)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    me = bpy.data.meshes.new("horse_body")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("horse_body", me)
    k._finish(o, COAT, bevel=False, parent=p)
    r = o.modifiers.new("fuse", "REMESH")
    r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", 0.012, True
    sm = o.modifiers.new("soften", "SMOOTH")
    sm.factor, sm.iterations = 0.8, 12
    return o


SADDLE_Y, SADDLE_Z = 0.12, 1.33        # horse space: top of the saddle seat


def _section(y):
    """(z centre, half width, half depth) of the barrel at y, from TORSO."""
    for (y0, z0, w0, h0), (y1, z1, w1, h1) in zip(TORSO, TORSO[1:]):
        if y1 <= y <= y0:
            t = (y0 - y) / (y0 - y1)
            return z0 + (z1 - z0) * t, w0 + (w1 - w0) * t, h0 + (h1 - h0) * t
    return TORSO[-1][1:]


def _drape(k, p, name, mat, sx, y0, y1, z0, z1, off, nu=8, nv=8):
    """A patch lying on the barrel's surface (y0..y1 along, z0..z1 up), `off` out from it."""
    verts, faces = [], []
    for i in range(nu + 1):
        y = y0 + (y1 - y0) * i / nu
        zc, w, h = _section(y)
        for j in range(nv + 1):
            z = z0 + (z1 - z0) * j / nv
            c = max(0.0, 1 - ((z - zc) / h) ** 2)
            verts.append(Vector((sx * ((w - 0.005) * math.sqrt(c) + off), y, z)))
    for i in range(nu):
        for j in range(nv):
            q = (i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1)
            faces.append(q if sx > 0 else q[::-1])
    o = k.mesh(name, verts, faces)
    k._finish(o, mat, bevel=False, parent=p)
    o.modifiers.new("solid", "SOLIDIFY").thickness = 0.008
    return o


def _saddle_cloth(k, p, sx):
    """Square oxblood saddle cloth draped over the barrel, grey border, emblem (Gemini close-up)."""
    yc = SADDLE_Y - 0.06
    y0, y1, z0, z1 = yc + 0.27, yc - 0.27, 0.8, 1.2
    _drape(k, p, "saddle_cloth", "cloth_oxblood", sx, y0, y1, z0, z1, 0.02)
    for a, b, c, d in ((y0, y1, z0, z0 + 0.035), (y0, y0 - 0.035, z0, z1), (y1 + 0.035, y1, z0, z1)):
        _drape(k, p, "cloth_border", "canvas_cream", sx, a, b, c, d, 0.026, nu=4, nv=4)
    zc, w, h = _section(yc)
    ze = 0.98
    c = math.sqrt(max(0.0, 1 - ((ze - zc) / h) ** 2))
    n = Vector((sx * c / w, 0, (ze - zc) / h ** 2)).normalized()
    fx.emblem(k, p, (sx * ((w - 0.005) * c + 0.03), yc, ze), n, r=0.1)


def _tack(k, p):
    # oxblood saddle cloth with the emblem on both sides, saddle, girth, rolled cloak, sabre
    for sx in (-1, 1):
        _saddle_cloth(k, p, sx)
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
    g = inf._helmet(k, p, crest=False)
    # Pickelhaube-style brass spike on a cross base (Gemini ref)
    for o in (k.cylinder("spike_base", 0.045, 0.02, (0, 0, 0.118), "brass", segs=16, radius_top=0.03, parent=g,
                         bevel=0.003),
              k.cylinder("spike", 0.016, 0.085, (0, 0, 0.136), "brass", segs=12, radius_top=0.002, parent=g,
                         bevel=False)):
        p.attach(o, "DEF-spine.006")
    inf._gear(k, p, "rifle", front, back, bvh, pack=False)
    zc = p.J("neck").z
    hb, _ = back(0.0, zc - 0.28 * s)
    u = Vector((-0.55, 0.0, 0.83)).normalized()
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
