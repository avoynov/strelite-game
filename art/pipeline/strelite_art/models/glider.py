"""Glider of the Iron Concord (bg: „Планер“, game id `glider`): a hang glider with one
soldier hanging under it; it lands in the base and lets the man out. Real size: 6.0 m
span, 3.2 m from nose to tail, the man 1.78 m.

Build: a delta wing of doped canvas on a light frame (two leading-edge spars of
bamboo bound with brass ferrules, a keel spar, a crossbar, battens sewn into the sail so
it billows between them), a small cruciform tail on a boom, and a triangular control
frame under the keel. The soldier (MakeHuman body on the Rigify meta-rig, SOP 5a, with
the infantry's helmet and kit and a carbine slung on his back) sits in a leather
harness slung from the keel, hands on the control bar, legs hanging.

Concord touches: oxblood stripes on the sail, emblem on the top of the sail, brass
fittings; the soldier's oxblood scarf and helmet band.

What makes it unmistakable at game zoom: a pale triangle in the air with a dark figure
under it; nothing else flies that small.

FLYING: rendered without a ground shadow; the game draws one. Movement: the sail
flutters a little (4 frames, time driven), the man stays still.
"""
import math

from mathutils import Matrix, Vector

from .. import materials_photoreal as mp
from .. import mhuman as mh
from ..geo import Kit
from . import faction as fx
from . import infantry as inf
from . import vehicle

SPRITE_FRAME_M = 8.0
LENGTH_M = 4.3
RADIUS_M = 2.76
FLYING = True
FLIGHT_HEIGHT_M = 6.0
MOVE_FRAMES = 4
MOVE_KIND = "props"
MOVE_CYCLE_M = None
MOVE_FPS = 8
KEEL_Z = 2.35            # keel height over the man's soles
# measured off the Gemini top view (span 6.0 m): LE swept 1.76 m back to the tip, tip chord
# 0.54 m, root chord 2.0 m, the trailing edge bowed forward between the swept tips
NOSE, TIP, TAIL = Vector((0, 1.3, KEEL_Z + 0.08)), Vector((3.0, -0.46, KEEL_Z - 0.12)), Vector((0, -0.7, KEEL_Z))
TE_TIP = -1.0            # trailing edge at the tip
BOOM = 1.2               # tail boom behind the sail's root
BAR_Z, BAR_W, BAR_Y = KEEL_Z - 1.27, 0.71, 0.6   # control bar: 1.27 m under the keel, 1.42 m wide
_SAIL = {"obj": None, "base": None}


def set_move_frame(f, scene=None):
    """Sail flutter: the trailing edge between the battens lifts and falls a few cm."""
    obj, base = _SAIL["obj"], _SAIL["base"]
    if obj is None:
        return
    ph = 2 * math.pi * f / MOVE_FRAMES
    for v, (co, w) in zip(obj.data.vertices, base):
        v.co = co + Vector((0, 0, 0.05 * w * math.sin(ph + co.x * 1.3)))
    obj.data.update()


def build(style, level=1):
    k = Kit(style)
    root = k.empty("glider")
    mp.set_reference(root)
    b = k.empty("body", (0, 0, -1.5), parent=root)
    b.rotation_euler = (math.radians(-6), math.radians(3), 0)
    _sail(k, b)
    _frame(k, b)
    _pilot(k, b)
    return root, root


def _edge(t, sx):
    """Point on the leading edge, t = 0 at the nose, 1 at the tip."""
    tip = Vector((sx * TIP.x, TIP.y, TIP.z))
    return NOSE.lerp(tip, t) + Vector((0, 0, 0.08 * math.sin(math.pi * t)))


def _sail_pt(t, s, sx):
    le = _edge(t, sx)
    te = Vector((sx * TIP.x * t, TAIL.y + (TE_TIP - TAIL.y) * t ** 1.6,
                 KEEL_Z + (TIP.z - KEEL_Z) * t))
    bill = 0.07 * math.sin(math.pi * s) * math.sin(math.pi * min(1.0, t * 1.15))
    return le.lerp(te, s) + Vector((0, 0, bill))


def _sail(k, b):
    """Sail mesh: rows from the nose (leading edges) back to the trailing edge, billowing
    between the battens; oxblood stripes are separate thin strips."""
    nu, nv = 14, 6
    verts, base, faces = [], [], []
    for sx in (-1, 1):
        off = len(verts)
        for i in range(nu + 1):
            t = i / nu
            for j in range(nv + 1):
                s = j / nv
                p = _sail_pt(t, s, sx)
                verts.append(p)
                base.append((p.copy(), s ** 2 * (0.4 + 0.6 * (i % 2))))
        for i in range(nu):
            for j in range(nv):
                a = off + i * (nv + 1) + j
                q = (a, a + 1, a + nv + 2, a + nv + 1)
                faces.append(q if sx > 0 else q[::-1])
    sail = k.mesh("sail", verts, faces)
    k._finish(sail, "linen_white", bevel=False, parent=b)
    sm = sail.modifiers.new("solid", "SOLIDIFY")
    sm.thickness = 0.01
    _SAIL["obj"], _SAIL["base"] = sail, base
    # oxblood stripes near the tips and a band along the keel, battens, emblem on top
    for sx in (-1, 1):
        _strip(k, b, sx, 0.733, 0.8)
        for t in (1 / 14, 2 / 14, 3 / 14, 4 / 14, 5 / 14, 6 / 14, 8 / 14, 9.5 / 14, 11 / 14, 12.5 / 14):
            k.hose("seam", [_sail_pt(t, q / 6, sx) + Vector((0, 0, 0.008)) for q in range(7)], 0.004, "canvas_cream",
                   parent=b)
    _sail_emblem(k, b, Vector((0, NOSE.y - 1.13, KEEL_Z + 0.1)), 0.6)


def _strip(k, b, sx, t0, t1):
    """Oxblood band painted across the whole chord of the sail, following its billow."""
    verts, faces = [], []
    for j in range(7):
        for t in (t0, t1):
            verts.append(_sail_pt(t, j / 6, sx) + Vector((0, 0, 0.012)))
    for j in range(6):
        a = 2 * j
        q = (a, a + 1, a + 3, a + 2)
        faces.append(q if sx > 0 else q[::-1])
    m = k.mesh("sail_stripe", verts, faces)
    k._finish(m, "cloth_oxblood", bevel=False, parent=b)


def _sail_emblem(k, b, c, r):
    """Emblem painted on the sail (Gemini top view): black cog of 12 teeth, a ring of bare
    sail, an oxblood disc; the keel spar runs over it."""
    e = k.empty("sail_emblem", c, parent=b)
    e.rotation_euler = (math.radians(-2), 0, 0)
    k.cylinder("emblem_cog", r * 0.86, 0.006, (0, 0, 0), "iron_black", segs=48, parent=e, bevel=False)
    for i in range(12):
        a = 2 * math.pi * (i + 0.5) / 12
        k.box("emblem_tooth", (r * 0.2, r * 0.2, 0.006), (r * 0.9 * math.cos(a), r * 0.9 * math.sin(a), 0.003),
              "iron_black", rot=(0, 0, a), parent=e, bevel=False)
    k.cylinder("emblem_ring", r * 0.64, 0.006, (0, 0, 0.004), "linen_white", segs=48, parent=e, bevel=False)
    k.cylinder("emblem_disc", r * 0.56, 0.006, (0, 0, 0.008), "cloth_oxblood", segs=48, parent=e, bevel=False)


def _frame(k, b):
    for sx in (-1, 1):
        tip = Vector((sx * TIP.x, TIP.y, TIP.z))
        k.tube("leading_edge", NOSE, tip, 0.03, "bamboo", parent=b, segs=10, bevel=False)
        for t in (0.3, 0.6, 0.9):
            k.cylinder("ferrule", 0.036, 0.06, NOSE.lerp(tip, t), "brass", segs=10,
                       rot=(tip - NOSE).to_track_quat("Z", "Y").to_euler(), parent=b, bevel=False)
    k.tube("keel", NOSE, TAIL + Vector((0, -BOOM, 0)), 0.03, "bamboo", parent=b, segs=10, bevel=False)
    # kingpost over the keel, wires to the nose, the tips and the tail
    kp = Vector((0, 0.2, KEEL_Z + 0.83))
    k.tube("kingpost", Vector((0, 0.2, KEEL_Z)), kp, 0.022, "bamboo", parent=b, segs=8, bevel=False)
    for end in (NOSE, Vector((TIP.x, TIP.y, TIP.z)), Vector((-TIP.x, TIP.y, TIP.z)), _edge(0.5, 1), _edge(0.5, -1),
                TAIL + Vector((0, -BOOM, 0))):
        k.tube("top_wire", kp, end, 0.004, "steel_cable", parent=b, segs=4, bevel=False)
    cb0, cb1 = _edge(0.5, -1), _edge(0.5, 1)
    k.tube("crossbar", cb0, cb1, 0.025, "bamboo", parent=b, segs=8, bevel=False)
    k.cylinder("nose_cap", 0.05, 0.1, NOSE, "brass", segs=12, rot=(-math.pi / 2, 0, 0), parent=b, bevel=False)
    # brass spearhead on the nose of the keel (Gemini top view)
    sp = k.prism("nose_spear", [(0, 0.42), (-0.07, 0.12), (-0.025, 0.14), (-0.02, 0.0), (0.02, 0.0),
                                (0.025, 0.14), (0.07, 0.12)], 0.02, "brass", parent=b)
    sp.rotation_euler = (-math.pi / 2, 0, 0)
    sp.location = (0, NOSE.y + 0.06, NOSE.z)
    # tail: small cross of canvas on the boom
    tb = TAIL + Vector((0, -BOOM, 0))
    k.plate("tail_fin", [(tb.y + 0.45, tb.z), (tb.y + 0.12, tb.z + 0.5), (tb.y - 0.08, tb.z + 0.5),
                         (tb.y - 0.08, tb.z - 0.32), (tb.y + 0.2, tb.z - 0.32)], 0.014, 0.0, "steel_sheet", parent=b,
            bevel=0.003)
    k.box("tail_plane", (1.1, 0.36, 0.014), (0, tb.y + 0.1, tb.z), "steel_sheet", parent=b, bevel=0.003)
    k.box("fin_stripe", (0.016, 0.1, 0.5), (0, tb.y - 0.02, tb.z + 0.09), fx.RED, parent=b, bevel=False)
    # control frame: two uprights down from the keel to a bar in front of the man
    top = Vector((0, 0.25, KEEL_Z - 0.02))
    for sx in (-1, 1):
        end = Vector((sx * BAR_W, BAR_Y, BAR_Z))
        k.tube("upright", top, end, 0.024, "bamboo", parent=b, segs=8, bevel=False)
        for t in (0.35, 0.7):
            k.cylinder("ferrule", 0.03, 0.05, top.lerp(end, t), "brass", segs=10,
                       rot=(end - top).to_track_quat("Z", "Y").to_euler(), parent=b, bevel=False)
        for e in (Vector((sx * TIP.x, TIP.y, TIP.z)), _edge(0.5, sx), NOSE, TAIL + Vector((0, -BOOM, 0))):
            k.tube("wire", e, end, 0.004, "steel_cable", parent=b, segs=4, bevel=False)
        k.cylinder("bar_cap", 0.03, 0.06, end + Vector((sx * 0.02, 0, 0)), "brass", segs=10,
                   rot=(0, math.pi / 2, 0), parent=b, bevel=False)
    k.tube("control_bar", (-BAR_W - 0.04, BAR_Y, BAR_Z), (BAR_W + 0.04, BAR_Y, BAR_Z), 0.02, "bamboo", parent=b, segs=8,
           bevel=False)
    _smg(k, b, Vector((BAR_W - 0.12, BAR_Y, BAR_Z)))
    k.tube("hang_strap", top + Vector((0, -0.25, 0)), Vector((0, -0.12, 1.05)), 0.018, "leather", parent=b,
           segs=8, bevel=False)


def _smg(k, b, at):
    """Drum-fed submachine gun clipped to the right end of the control bar, muzzle out to
    the side and forward (as on the Gemini close-up)."""
    g = k.empty("smg", at + Vector((0, 0.02, 0.06)), parent=b)
    g.rotation_euler = (0, 0, -1.0)
    k.box("smg_stock", (0.04, 0.22, 0.07), (0, -0.2, -0.01), "wood", parent=g, bevel=0.008)
    k.box("smg_body", (0.045, 0.3, 0.05), (0, 0.06, 0.0), "gunmetal", parent=g, bevel=0.004)
    k.cylinder("smg_jacket", 0.022, 0.26, (0, 0.2, 0.005), "brass", segs=12, rot=(-math.pi / 2, 0, 0), parent=g,
               bevel=0.002)
    k.cylinder("smg_drum", 0.07, 0.05, (-0.025, 0.05, -0.08), "brass", segs=20, rot=(0, math.pi / 2, 0), parent=g,
               bevel=0.004)
    k.box("smg_grip", (0.03, 0.04, 0.08), (0, 0.13, -0.05), "wood", rot=(0.3, 0, 0), parent=g, bevel=0.005)


def _pilot(k, b):
    shape = dict(ancestry={"caucasian": 0.8, "asian": 0.2}, muscle=0.5, weight=0.42, height=0.5)
    man = k.empty("glider_crew", (0, 0, 0), parent=b)
    p = mh.Person(k, man, "pilot", 1.78, shape, "skin")
    mh.field_uniform(p)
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
    rf.scale = (0.9, 0.9, 0.9)
    p.attach(rf, "DEF-spine.003")
    # harness seat under the pelvis, legs hanging a little forward, hands on the bar
    seat = Vector((0, -0.05, 0.98))
    k.box("harness_seat", (0.36, 0.3, 0.03), seat - Vector((0, 0, 0.06)), "leather", parent=b, bevel=0.01)
    pegs = {"R": Vector((0.14, 0.32, 0.12)), "L": Vector((-0.16, 0.2, 0.08))}
    fwd_down = Vector((0, 0.55, -0.45)).normalized()
    bars = {"R": (Vector((0.42, BAR_Y, BAR_Z)), fwd_down, Vector((-1, 0.3, -0.1)).normalized()),
            "L": (Vector((-0.42, BAR_Y, BAR_Z)), fwd_down, Vector((1, 0.3, -0.1)).normalized())}
    mh.Rider(p, seat, pegs, bars, lean=-0.05, chest=0.05, foot_pitch=-0.5).pose()
    return p
