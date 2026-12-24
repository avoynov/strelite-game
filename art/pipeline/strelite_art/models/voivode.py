"""The Войвода (bg: „Войвода“): the player's hero commander, a Bulgarian hajduk band
leader of the defenders. One man on the field; one look for every level (user
2026-12-07: „Не, един вид“). Matched to the Gemini reference the user chose
(art-briefs/voivode-gemini/A_chosen_v1.jpg, look А).

Built to the people standard (SOP 5a): MakeHuman body on the Rigify meta-rig, clothes
grown from the body, gear placed on the clothed surface, hands closed on the rifle by IK.

Real sizes: man 1.82 m, broad (weight 0.62); kalpak 0.24 m tall; rifle 1.42 m (a long
muzzle-loader of the 1860s with a brass telescope 0.62 m); sabre a 0.8 m kilij.

What he wears (from the reference): a tall black lambswool kalpak with a brass lion and
a green sprig; a thick dark moustache; a black embroidered shirt under a dark green
waistcoat faced with riveted brass plates; the defenders' blue tower shield on his left
chest; brass pauldrons of four lames with gold fringe; brass vambraces and brown leather
gloves; two crossed bandoliers of brass cartridges; a wide red-brown leather belt with
pouches, a flintlock pistol and a brass lamp-grenade; a knee-long dark-blue coat skirt,
open in front, with gold embroidered borders; a dark-blue cape with a blue-grey hood
collar, a gold border and gold fringe, the tower shield on its back; dark breeches,
grey wool leg wraps laced criss-cross, white socks and leather opanci; a curved sabre
in a gilt scabbard at the left hip.

What makes him unmistakable at game zoom: the only defender on foot alone, the tall
black hat, the dark cape with the gold edge, the brass shoulders and the long rifle.

Frames (all in 32 directions, render_commander.py):
- move: 12-frame run, distance-driven (MOVE_CYCLE_M), rifle carried at port, the cape
  streams back.
- actions (ACTIONS): idle (breathing, loop), shoot (shouldered, recoil), fall (to his
  back, holds the last frame), forward („Напред!“: draws the sabre and raises it),
  strike („Удар“: kneels, aims long, one heavy shot).
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from .. import human as hu
from .. import materials_photoreal as mp
from .. import mhuman as mh
from ..geo import Kit
from . import defender
from . import infantry as inf

SPRITE_FRAME_M = 4.4
LENGTH_M = 1.0
RADIUS_M = 0.5
HEIGHT_M = 1.82
MOVE_FRAMES = 12
MOVE_KIND = "walk"
MOVE_CYCLE_M = 2.3

ACTIONS = {
    "idle": dict(frames=8, fps=6, loop=True),
    "shoot": dict(frames=8, fps=16, loop=False, release=1),
    "fall": dict(frames=10, fps=12, loop=False),
    "forward": dict(frames=12, fps=12, loop=False),
    "strike": dict(frames=14, fps=12, loop=False, release=8),
}

_S = {}          # the built man: person, runner, rifle, sabres, cape keys


# ---------------------------------------------------------------------------
def build(style, level=1, only=None):
    k = Kit(style)
    root = k.empty("voivode")
    mp.set_reference(root)
    _S.clear()
    man = k.empty("voivode_man", parent=root)
    shape = dict(ancestry={"caucasian": 0.92, "asian": 0.08}, muscle=0.56, weight=0.64,
                 height=0.5 + (HEIGHT_M - 1.78) * 2.0)
    p = mh.Person(k, man, "vman", HEIGHT_M, shape, "skin_battle")
    _S["p"] = p
    outfit(p)
    bvh = p.surface()
    _S["bvh"] = bvh
    _kalpak(k, p)
    _moustache(k, p)
    _stubble(p)
    _bandage(k, p)
    _vest_plates(k, p)
    _pauldrons(k, p)
    _vambraces(k, p)
    _bandoliers(k, p)
    _belt(k, p)
    _coat_skirt(k, p)
    _cape(k, p)
    _sabre_scabbard(k, p)
    rifle = k.empty("rifle", parent=p.g)
    _rifle(k, rifle)
    _S["rifle"] = rifle
    sabre = k.empty("sabre_hand", parent=p.g)
    _sabre(k, sabre)
    _S["sabre"] = sabre
    _S["runner"] = mh.Runner(p, cycle_m=MOVE_CYCLE_M, lean=0.16, kick=0.22)
    set_action_frame("idle", 0)
    return root, root


# ---------------------------------------------------------------------------
# outfit: shirt, waistcoat, breeches, leg wraps, opanci, gloves, hair
def outfit(p):
    b = p.body
    V = b.verts
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    J = b.J
    s = p.s
    side = np.sign(x)
    neck_z = J("neck").z
    waist_z = J("spine-3").z + 0.01 * s
    hip_z = J("l-upper-leg").z
    knee_z = J("l-knee").z
    an_z = J("l-ankle").z
    head_w = mh._wsum(p, "DEF-spine.004", "DEF-spine.005", "DEF-spine.006")
    hand_w = mh._wsum(p, "DEF-hand", "DEF-f_", "DEF-thumb", "DEF-palm")
    arm_w = mh._wsum(p, "DEF-upper_arm", "DEF-forearm") + hand_w
    leg_w = mh._wsum(p, "DEF-thigh", "DEF-shin", "DEF-foot", "DEF-toe")
    t = np.zeros(len(V))
    for sd, sx in (("l", 1), ("r", -1)):
        el, wr = np.array(J(f"{sd}-elbow")), np.array(J(f"{sd}-hand"))
        d = wr - el
        tt = (V - el) @ d / d.dot(d)
        t = np.where(side == sx, tt, t)
    armish = arm_w > 0.5
    head = (head_w > 0.35) & (z > neck_z - 0.025 * s)
    glove = (hand_w > 0.5) | (armish & (t > 0.80))
    hem_z = hip_z - 0.06 * s
    # black shirt: torso and full sleeves
    shirt = ~head & (z > hem_z) & ~((hand_w > 0.5) | (armish & (t > 0.95)))
    off = 0.016 * s + 0.004 * s * (armish & (t < 0.6))
    cuts = [((0, 0, hem_z), (0, 0, -1), 0.7), ((0, J("neck").y, neck_z - 0.02 * s), (0, -0.5, 1), 0.15)]
    for sd in ("l", "r"):
        el, wr = J(f"{sd}-elbow"), J(f"{sd}-hand")
        cuts.append((el.lerp(wr, 0.94), wr - el, 0.13))
    p.shell("shirt", shirt, "shirt_black", off, iters=20, cuts=cuts)
    # dark green waistcoat over it: torso only, from the belt to the shoulders
    vest = ~head & (z > waist_z - 0.05 * s) & (arm_w < 0.25) & (z < neck_z - 0.01 * s)
    vcuts = [((0, 0, waist_z - 0.04 * s), (0, 0, -1), 0.7),
             ((0, J("neck").y, neck_z - 0.06 * s), (0, -0.7, 1), 0.2)]
    p.shell("vest", vest, "vest_green", 0.042 * s, iters=24, cuts=vcuts)
    # breeches: waist to just below the knee
    top_z = knee_z - 0.06 * s
    br = (z < waist_z + 0.03 * s) & (z > top_z - 0.03 * s) & (arm_w < 0.3)
    outward = np.clip(p.nrm[:, 0] * side, 0, 1) ** 0.7 + 0.35 * np.clip(-p.nrm[:, 1], 0, 1)
    thigh_c = 0.5 * (hip_z + knee_z) + 0.03 * s
    off = 0.009 * s + 0.026 * s * mh._bump(z, thigh_c, 0.12 * s) * np.clip(outward, 0, 1)
    p.shell("breeches", br, "breeches_dark", off, iters=12)
    # grey wool leg wraps from the knee to the ankle
    wr = (z < top_z + 0.04 * s) & (z > an_z - 0.03 * s) & (leg_w > 0.5)
    off = 0.012 * s + 0.006 * s * mh._bump(z, knee_z - 0.16 * s, 0.08 * s)
    p.shell("wraps", wr, "wool_grey", off, iters=10, cuts=[((0, 0, top_z + 0.02 * s), (0, 0, 1), 0.6)])
    p.covered[(z < an_z + 0.02 * s) & (leg_w > 0.5)] = True
    # feet: white wool socks shaped as a last, leather opanci round the lower half
    for sd in ("l", "r"):
        _opanak(p, sd)
    p.lift = 0.012
    # brown leather gloves
    gcuts = []
    for sd in ("l", "r"):
        el, wrr = J(f"{sd}-elbow"), J(f"{sd}-hand")
        gcuts.append((el.lerp(wrr, 0.80), el - wrr, 0.13))
    p.shell("gloves", glove, "glove_worn", 0.0035 * s + 0.006 * s * (t < 0.95) * armish, iters=1, cuts=gcuts)
    # short dark hair showing under the kalpak
    ey = J("l-eye")
    hd = J("head")
    y0, z0 = ey.y + 0.07 * s, ey.z + 0.005 * s
    y1, z1 = hd.y + 0.10 * s, neck_z + 0.035 * s
    kk = (z1 - z0) / (y1 - y0)
    above = z > z0 + kk * (y - y0)
    forehead = (y < ey.y + 0.05 * s) & (z < ey.z + 0.075 * s)
    scalp = (head_w > 0.5) & above & ~forehead
    p.shell("hair", scalp, "hair", 0.005 * s, iters=3, cover=False, cuts=[((0, y0, z0), (0, kk, -1), 0.3)])
    brows = (head_w > 0.5) & (np.abs(np.abs(x) - abs(ey.x) - 0.002) < 0.028 * s) & \
        (z > ey.z + 0.012 * s) & (z < ey.z + 0.028 * s) & (y < ey.y + 0.01)
    if brows.sum() > 6:
        p.shell("brows", brows, "hair", 0.0025 * s, cover=False, subsurf=1)
    p.hide_covered()
    p.finish_skin()
    p.eyes()
    p.rig.location = (0, 0, p.lift)


def _opanak(p, sd):
    """White wool sock on a foot last, a leather opanak round its lower half with the
    toe drawn up into a short beak, and thongs over the instep."""
    b = p.body
    a, ball, tip, heel = b.J(f"{sd}-ankle"), b.J(f"{sd}-foot-1"), b.J(f"{sd}-foot-2"), b.J(f"{sd}-heel")
    s = p.s
    x0 = 0.5 * (a.x + ball.x)
    yb, yt = heel.y + 0.012 * s, tip.y - 0.012 * s
    L = yb - yt
    st = [(0.0, 0.034, 0.09, 0.0), (0.06, 0.043, 0.115, 0.0), (0.22, 0.047, 0.125, 0.0),
          (0.45, 0.05, 0.098, 0.004), (0.66, 0.053, 0.07, 0.007), (0.82, 0.048, 0.055, 0.008),
          (0.94, 0.036, 0.045, 0.008), (1.0, 0.016, 0.034, 0.006)]
    inward = -1 if sd == "l" else 1
    sock = [dict(c=(x0 + inward * dx * s, yb - t * L, 0.006 + h * s / 2), rx=hw * s, ry=h * s / 2,
                 p=2.6 if t < 0.9 else 2.2) for t, hw, h, dx in st]
    o = hu.loft(p.k, f"{p.name}_sock_{sd}", sock, "wool_grey", p.rig, segs=20, subsurf=1)
    p.skin_near(o)
    # opanak: lower 45 % of the last, a little wider, the toe beak curling up
    op = []
    for t, hw, h, dx in st + [(1.07, 0.01, 0.03, 0.006)]:
        hh = min(h * 0.72, 0.065) * s
        lift = 0.0 if t < 0.9 else (t - 0.9) * 0.25
        op.append(dict(c=(x0 + inward * dx * s, yb - t * L, -0.002 + hh / 2 + lift * s), rx=hw * s + 0.007,
                       ry=hh / 2 + 0.004, p=3.2))
    o = hu.loft(p.k, f"{p.name}_opanak_{sd}", op, "glove_worn", p.rig, segs=20, subsurf=1)
    p.skin_near(o)


# ---------------------------------------------------------------------------
# helpers
def _front(p, bvh):
    def f(xx, zz):
        return p.hit(bvh, (xx, 1.0, zz), (0, -1, 0))
    return f


def _back(p, bvh):
    def f(xx, zz):
        return p.hit(bvh, (xx, -1.0, zz), (0, 1, 0))
    return f


def _curve_mesh(obj):
    """Curves (hoses) do not deform with the rig: turn one into a mesh in place."""
    if obj.type != "CURVE":
        return obj
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    new = bpy.data.objects.new(obj.name, me)
    for c in obj.users_collection:
        c.objects.link(new)
    new.parent = obj.parent
    new.matrix_parent_inverse = obj.matrix_parent_inverse.copy()
    new.matrix_basis = obj.matrix_basis.copy()
    bpy.data.objects.remove(obj)
    return new


def _grid_mesh(k, name, verts, faces, mats, face_mats, parent):
    obj = k.mesh(name, verts, faces)
    k._finish(obj, mats[0], bevel=False, parent=parent)
    for m in mats[1:]:
        obj.data.materials.append(k.material(m))
    for poly, mi in zip(obj.data.polygons, face_mats):
        poly.material_index = mi
    return obj


def _weights(p, obj, rows):
    """rows: per vertex {bone: weight}; binds the mesh to the rig."""
    groups = {}
    for i, w in enumerate(rows):
        tot = sum(w.values()) or 1.0
        for bn, ww in w.items():
            if ww <= 1e-4:
                continue
            g = groups.get(bn) or obj.vertex_groups.new(name=bn)
            groups[bn] = g
            g.add([i], ww / tot, "REPLACE")
    p.bind(obj)


def _dome(k, name, c, axis, r, half, mat, parent, t=0.004, n_a=8, n_b=16):
    """Spherical cap round `axis` through centre `c`, `half` radians from the axis."""
    ax = Vector(axis).normalized()
    e1 = ax.orthogonal().normalized()
    e2 = ax.cross(e1)
    verts, faces = [], []
    for layer, rr in enumerate((r, r + t)):
        verts.append(tuple(Vector(c) + ax * rr))
        for i in range(1, n_a + 1):
            th = half * i / n_a
            for j in range(n_b):
                ph = 2 * math.pi * j / n_b
                d = ax * math.cos(th) + (e1 * math.cos(ph) + e2 * math.sin(ph)) * math.sin(th)
                verts.append(tuple(Vector(c) + d * rr))
    per = 1 + n_a * n_b

    def vid(layer, i, j):
        return layer * per + (0 if i == 0 else 1 + (i - 1) * n_b + j % n_b)
    for layer in (0, 1):
        for j in range(n_b):
            f = (vid(layer, 0, 0), vid(layer, 1, j), vid(layer, 1, j + 1))
            faces.append(f if layer else f[::-1])
        for i in range(1, n_a):
            for j in range(n_b):
                f = (vid(layer, i, j), vid(layer, i + 1, j), vid(layer, i + 1, j + 1), vid(layer, i, j + 1))
                faces.append(f if layer else f[::-1])
    for j in range(n_b):
        faces.append((vid(0, n_a, j), vid(0, n_a, j + 1), vid(1, n_a, j + 1), vid(1, n_a, j)))
    obj = k.mesh(name, verts, faces)
    k._finish(obj, mat, bevel=False, parent=parent)
    return obj


def _arc_plate(k, name, o, axis, ref, r0, r1, a0, a1, w, t, mat, parent, segs=10):
    """A curved plate (a lame): part of a cone round `axis` through `o`, from angle a0
    to a1 measured from `ref`, width w along the axis, radius r0 at the near edge and r1
    at the far edge, thickness t. All in person space."""
    ax = Vector(axis).normalized()
    e1 = (Vector(ref) - ax * Vector(ref).dot(ax)).normalized()
    e2 = ax.cross(e1)
    verts, faces = [], []
    for j in range(segs + 1):
        a = a0 + (a1 - a0) * j / segs
        d = e1 * math.cos(a) + e2 * math.sin(a)
        for along, r in ((0.0, r0), (w, r1)):
            for dr in (0.0, t):
                verts.append(Vector(o) + ax * along + d * (r + dr))
    for j in range(segs):
        a, b = j * 4, (j + 1) * 4
        faces += [(a + 1, b + 1, b + 3, a + 3), (a, a + 2, b + 2, b), (a, b, b + 1, a + 1), (a + 2, a + 3, b + 3, b + 2)]
    faces += [(0, 1, 3, 2), (segs * 4, segs * 4 + 2, segs * 4 + 3, segs * 4 + 1)]
    obj = k.mesh(name, [tuple(v) for v in verts], faces)
    k._finish(obj, mat, bevel=False, parent=parent)
    return obj


# ---------------------------------------------------------------------------
# head
def _kalpak(k, p):
    """Tall black lambswool kalpak, a little wider at the crown, curly fleece (displaced),
    a brass rampant lion on the front and a green sprig tucked at the left."""
    c, hw, hl = inf._head_box(p)
    zb = c.z - 0.085 * p.s
    H = 0.16
    rx, ry = hw + 0.038, hl + 0.03
    st = []
    for i in range(13):
        f = i / 12
        g = 1.0 + 0.1 * f - 0.05 * (1 - f) ** 6
        st.append(dict(c=(0, c.y - 0.01, zb + H * f), rx=rx * g, ry=ry * g, p=2.2))
    top = st[-1]
    for f, rr in ((0.2, 0.92), (0.45, 0.72), (0.7, 0.42), (0.9, 0.12)):
        st.append(dict(c=(0, c.y - 0.01, zb + H + 0.012 * (1 + f)), rx=top["rx"] * rr, ry=top["ry"] * rr, p=2.2))
    kal = hu.loft(k, "kalpak", st, "lambswool_black", p.g, side=(1, 0, 0), segs=56, subsurf=3,
                  caps=(True, False))
    tex = bpy.data.textures.new("fleece", "VORONOI")
    tex.noise_scale = 0.0075
    tex.distance_metric = "DISTANCE"
    tex.noise_intensity = 1.2
    dm = kal.modifiers.new("fleece", "DISPLACE")
    dm.texture = tex
    dm.texture_coords = "OBJECT"
    dm.strength = -0.016
    sm = kal.modifiers.new("fine", "SUBSURF")
    sm.levels, sm.render_levels = 0, 1
    dm.mid_level = 0.5
    p.attach(kal, "DEF-spine.006")
    # brass lion on the front
    u = 0.0062
    lion = [(-2, -5), (-1, -2), (-2, 0), (-3, 2), (-1, 3), (-2, 5), (0, 6), (1, 4), (2, 5), (3, 3), (1, 2),
            (3, 0), (2, -2), (3, -5), (1, -3), (0, -5)]
    hf, nf = p.hit(_kal_bvh(kal), (0, 1.0, zb + 0.09), (0, -1, 0))
    nf = (nf + Vector((0, 0, 0.7))).normalized()       # tipped up so it catches the sky
    e = defender._frame(k, p.g, hf + Vector((0, 0.02, 0)), nf)
    k.prism("kalpak_lion", [(a * u, b * u) for a, b in lion], 0.004, "gold_fringe", y=0.0, parent=e, bevel=False)
    p.attach(e, "DEF-spine.006")
    # green sprig (zdravets) on the left side, leaning back
    hs, ns = p.hit(_kal_bvh(kal), (-1.0, c.y - 0.02, zb + 0.16), (1, 0, 0))
    sp = k.empty("sprig", hs + ns * 0.005, parent=p.g)
    sp.rotation_euler = (-0.35, -0.25, 0)
    k.tube("sprig_stem", (0, 0, -0.06), (0, -0.01, 0.07), 0.003, "leaf_green", parent=sp, segs=6, bevel=False)
    for i, (zz, ang, sx) in enumerate(((0.0, 0.6, 1), (0.02, -0.7, -1), (0.04, 0.5, 1), (0.055, -0.4, -1),
                                       (0.07, 0.1, 1))):
        lf = k.prism(f"sprig_leaf{i}", [(0, 0), (0.012, 0.012), (0.014, 0.03), (0.004, 0.045), (-0.008, 0.028),
                                        (-0.007, 0.01)], 0.002, "leaf_green", y=0.0, parent=sp, bevel=False)
        lf.location = (0, 0, zz)
        lf.rotation_euler = (0.3 * sx, ang, 0.4 * i)
    p.attach(sp, "DEF-spine.006")


def _kal_bvh(obj):
    from mathutils.bvhtree import BVHTree
    me = obj.data
    V = [(-v.co.x, -v.co.y, v.co.z) for v in me.vertices] if False else [tuple(v.co) for v in me.vertices]
    return BVHTree.FromPolygons(V, [tuple(pp.vertices) for pp in me.polygons])


def _stubble(p):
    """Several days' dark stubble on the jaw, chin and cheeks below the cheekbones."""
    b = p.body
    V = b.verts
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    ey = b.J("l-eye")
    head_w = mh._wsum(p, "DEF-spine.004", "DEF-spine.005", "DEF-spine.006")
    jaw = (head_w > 0.5) & (z < ey.z - 0.045 * p.s) & (z > ey.z - 0.15 * p.s) & (y < ey.y + 0.06 * p.s)
    lips = (np.abs(x) < 0.028 * p.s) & (z < ey.z - 0.07 * p.s) & (z > ey.z - 0.1 * p.s) & (p.nrm[:, 1] < -0.6)
    m = jaw & ~lips
    if m.sum() > 6:
        p.shell("stubble", m, "stubble", 0.0012 * p.s, cover=False, subsurf=1)


def _bandage(k, p):
    """A stained field dressing knotted round the left thigh, over the breeches."""
    s = p.s
    hip, kn = p.J("l-upper-leg"), p.J("l-knee")
    c = hip.lerp(kn, 0.55)
    bvh = p.surface(["breeches"])
    ring = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        d = Vector((math.sin(a), math.cos(a), 0))
        h, n = p.hit(bvh, Vector((c.x, c.y, c.z)) + d * 0.3, -d)
        ring.append((h, n))
    for band in range(3):
        verts, faces = [], []
        dz = (band - 1) * 0.024 * s
        for i, (h, n) in enumerate(ring):
            n = Vector((n.x, n.y, 0)).normalized()
            tilt = 0.01 * math.sin(2 * math.pi * i / 24 + band)
            for zz, o in ((-0.014, 0.003), (0.014, 0.003), (0.014, 0.008), (-0.014, 0.008)):
                verts.append(tuple(h + n * (o + 0.002 * band) + Vector((0, 0, dz + zz * s + tilt))))
        for i in range(24):
            ii = (i + 1) % 24
            for j in range(4):
                jj = (j + 1) % 4
                faces.append((i * 4 + j, i * 4 + jj, ii * 4 + jj, ii * 4 + j))
        ob = k.mesh("bandage", verts, faces)
        k._finish(ob, "linen_bandage", bevel=False, parent=p.g)
        p.skin_near(ob)
    h, n = p.hit(bvh, Vector((c.x - 0.3, c.y + 0.1, c.z)), Vector((1, -0.3, 0)))
    for i, (ang, ln) in enumerate(((0.3, 0.07), (-0.25, 0.09))):
        t = k.box("bandage_end", (0.022 * s, 0.004, ln), h + n * 0.012 + Vector((0, 0, -ln / 2)), "linen_bandage",
                  rot=(0.1, ang, 0), parent=p.g, bevel=0.002)
        p.skin_near(t)


def _moustache(k, p):
    """Thick dark moustache with the ends drawn down and out past the mouth corners."""
    mh.moustache(p)
    ey = p.J("l-eye")
    bvh = _S["bvh"]
    for sx in (-1, 1):
        a, n = p.hit(bvh, (sx * 0.026 * p.s, 1.0, ey.z - 0.06 * p.s), (0, -1, 0))
        pts = [a + n * 0.004, a + n * 0.006 + Vector((sx * 0.022, -0.006, -0.01)),
               a + Vector((sx * 0.042, -0.018, -0.028))]
        for i in range(2):
            o = k.tube(f"moustache_end{i}", pts[i], pts[i + 1], 0.0075 - 0.0025 * i, "hair",
                       radius_end=0.005 - 0.002 * i, parent=p.g, segs=8, bevel=False)
            p.attach(o, "DEF-spine.006")


# ---------------------------------------------------------------------------
# torso armour and straps
def _vest_plates(k, p):
    """Two columns of riveted brass plates down each side of the waistcoat front, gold
    cord on their edges, and the defenders' tower shield on the left chest."""
    s = p.s
    vest = p.surface(["vest", "shirt"])
    front = _front(p, vest)
    J = p.J
    zt = J("neck").z - 0.07 * s
    zb = J("spine-3").z + 0.02 * s
    for sx in (-1, 1):
        for col, xx in enumerate((0.075, 0.145)):
            n = 4
            h = (zt - zb) / n
            for i in range(n):
                zz = zb + h * (i + 0.5)
                if col == 1 and i == n - 1:
                    continue                            # armpit
                hit = front(sx * xx * s, zz)
                pl = inf._on(k, p, "vest_plate", (0.062 * s, 0.006, h * 0.9), hit, "brass_worn", out=0.0, bevel=0.003)
                for dx in (-1, 1):
                    for dz in (-1, 1):
                        hh = front(sx * xx * s + dx * 0.022 * s, zz + dz * h * 0.33)
                        inf._on(k, p, "rivet", (0.008, 0.006, 0.008), hh, "brass_worn", out=0.006, bevel=False)
            # gold cord down the front edge
        pts, ns = [], []
        for i in range(9):
            zz = zb - 0.02 + (zt - 0.03 - zb) * i / 8
            h, nn = front(sx * 0.04 * s, zz)
            pts.append(h)
            ns.append(nn)
        inf._ribbon(k, p, "vest_cord", pts, ns, 0.016 * s, 0.006, "gold_embroidery")
    hit, n = front(-0.125 * s, zt - 0.09 * s)
    em = defender.emblem(k, p.g, hit + n * 0.03, n, h=0.13 * s)
    p.attach(em, "DEF-spine.003")


def _pauldrons(k, p):
    """Brass shoulder guards: a domed cap and three lames down the upper arm, rivets,
    a gold bullion fringe hanging from the cap's outer edge."""
    s = p.s
    for sd, sx in (("l", -1), ("r", 1)):
        side = "L" if sd == "l" else "R"
        sh, el = p.J(f"{sd}-shoulder"), p.J(f"{sd}-elbow")
        ax = (el - sh).normalized()
        out = Vector((sx, 0, 0.35)).normalized()
        o = sh + ax * 0.02
        r = 0.075 * s
        cap = _dome(k, f"pauldron_{sd}cap", sh + Vector((-sx * 0.01, 0.0, -0.01)), Vector((sx * 0.75, 0.0, 1.0)), r + 0.03,
                    1.15, "brass_worn", p.g)
        p.attach(cap, f"DEF-upper_arm.{side}")
        for i in range(4):
            lame = _arc_plate(k, f"pauldron_{sd}{i}", o + ax * (0.055 * i), ax, out, r + 0.012 * i,
                              r + 0.012 * i + 0.012, -1.75, 1.75, 0.075, 0.004, "brass_worn", p.g)
            p.attach(lame, f"DEF-upper_arm.{side}")
            for a in (-1.5, -0.9, -0.3, 0.3, 0.9, 1.5):
                e1 = (out - ax * out.dot(ax)).normalized()
                e2 = ax.cross(e1)
                d = e1 * math.cos(a) + e2 * math.sin(a)
                rv = k.cylinder("rivet", 0.005, 0.004, o + ax * (0.055 * i + 0.06) + d * (r + 0.012 * i + 0.016),
                                "brass_worn", segs=8, parent=p.g, bevel=False)
                rv.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
                p.attach(rv, f"DEF-upper_arm.{side}")
        # gold fringe on the outer edge of the top lame
        e1 = (out - ax * out.dot(ax)).normalized()
        e2 = ax.cross(e1)
        for j in range(15):
            a = -1.2 + 2.4 * j / 14
            d = e1 * math.cos(a) + e2 * math.sin(a)
            base = o + ax * 0.03 + d * (r + 0.008)
            f = k.tube("fringe", base, base + Vector((0, 0, -0.065)) + d * 0.01, 0.0035, "gold_fringe",
                       parent=p.g, segs=5, bevel=False)
            p.attach(f, f"DEF-upper_arm.{side}")


def _vambraces(k, p):
    s = p.s
    for sd in ("l", "r"):
        side = "L" if sd == "l" else "R"
        el, wr = p.J(f"{sd}-elbow"), p.J(f"{sd}-hand")
        ax = (wr - el)
        Lr = ax.length
        ax.normalize()
        ref = Vector((0, 0, 1))
        o = el + ax * Lr * 0.3
        vb = _arc_plate(k, f"vambrace_{sd}", o, ax, ref, 0.05 * s, 0.062 * s, -2.7, 2.7, Lr * 0.58, 0.004,
                        "brass_worn", p.g, segs=16)
        p.attach(vb, f"DEF-forearm.{side}.001")
        e1 = (ref - ax * ref.dot(ax)).normalized()
        e2 = ax.cross(e1)
        for i in range(3):
            for a in (-1.4, 0.0, 1.4):
                d = e1 * math.cos(a) + e2 * math.sin(a)
                along = Lr * 0.55 * (0.12 + 0.38 * i)
                rr = 0.05 * s + (0.062 * s - 0.05 * s) * (along / (Lr * 0.58)) + 0.004
                rv = k.cylinder("rivet", 0.0045, 0.004, o + ax * along + d * rr, "brass_worn", segs=8, parent=p.g,
                                bevel=False)
                rv.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
                p.attach(rv, f"DEF-forearm.{side}.001")


def _bandoliers(k, p):
    """Two leather bandoliers crossing on the chest, brass cartridges in loops."""
    s = p.s
    bvh = _S["bvh"]
    front, back = _front(p, bvh), _back(p, bvh)
    J = p.J
    waist = J("spine-3").z
    for sx in (-1, 1):                     # from the sx shoulder to the other hip
        pts, ns = [], []
        for i in range(8):
            f = i / 7
            xx = sx * (0.13 - 0.26 * f) * s
            zz = J("neck").z - 0.06 * s - f * (J("neck").z - 0.06 * s - waist + 0.02 * s)
            h, n = front(xx * 0.85, zz)
            pts.append(h + n * 0.012)
            ns.append(n)
        for yy in (0.05, -0.03):
            h, n = p.hit(bvh, (sx * 0.14 * s, yy * s, 2.2), (0, 0, -1))
            pts.insert(0, h)
            ns.insert(0, n)
        for i in range(4):
            h, n = back(sx * (0.12 - 0.06 * i) * s, J("neck").z - 0.1 * s - i * 0.09 * s)
            pts.insert(0, h)
            ns.insert(0, n)
        inf._ribbon(k, p, "bandolier", pts, ns, 0.045 * s, 0.006, "leather_brown")
        # cartridges in loops along the chest run, lying across the strap
        for i in range(9):
            f = 0.14 + 0.065 * i
            xx = sx * (0.13 - 0.26 * f) * s
            zz = J("neck").z - 0.06 * s - f * (J("neck").z - 0.06 * s - waist + 0.02 * s)
            h = front(xx * 0.85, zz)
            inf._on(k, p, "cartridge", (0.05 * s, 0.013, 0.012), h, "brass_worn", out=0.014, bevel=0.003,
                    spin=-sx * 0.75, bone="DEF-spine.003")
            inf._on(k, p, "cartridge_loop", (0.016, 0.016, 0.016), h, "leather_brown", out=0.012, bevel=0.002,
                    spin=-sx * 0.75, bone="DEF-spine.003")


def _belt(k, p):
    """Wide red-brown leather belt, brass buckle, pouches, a flintlock pistol tucked in
    front and a brass lamp-grenade on the right hip; a black fringed sash end hangs."""
    s = p.s
    bvh = p.surface(["vest", "breeches"])
    J = p.J
    waist = J("spine-3").z - 0.01 * s
    front = _front(p, bvh)
    yf, _ = front(0.0, waist)
    yb, _ = _back(p, bvh)(0.0, waist)
    cy = 0.5 * (yf.y + yb.y)
    ring = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        d = Vector((math.sin(a), math.cos(a), 0))
        hit, n = p.hit(bvh, Vector((0, cy, waist)) + d * 0.6, -d)
        ring.append((hit, n))
    verts, faces = [], []
    for c, n in ring:
        n = Vector((n.x, n.y, 0)).normalized()
        for dz, o in ((-0.05, 0.004), (0.05, 0.004), (0.05, 0.014), (-0.05, 0.014)):
            verts.append(c + n * o + Vector((0, 0, dz * s)))
    for i in range(48):
        ii = (i + 1) % 48
        for j in range(4):
            jj = (j + 1) % 4
            faces.append((i * 4 + j, i * 4 + jj, ii * 4 + jj, ii * 4 + j))
    belt = k.mesh("belt", [tuple(v) for v in verts], faces)
    k._finish(belt, "leather_red", bevel=False, parent=p.g)
    p.skin_near(belt)
    _S["belt_ring"] = ring
    inf._on(k, p, "buckle", (0.075 * s, 0.014, 0.075 * s), front(0.0, waist), "brass_worn", out=0.012, bevel=0.004)
    # pouches front right, with brass studs
    for xx in (0.1, 0.17):
        h = front(xx * s, waist - 0.07 * s)
        inf._on(k, p, "pouch", (0.07 * s, 0.04, 0.085 * s), h, "leather_red", out=0.016, bevel=0.008)
        for dx in (-0.02, 0.02):
            hh = front(xx * s + dx * s, waist - 0.05 * s)
            inf._on(k, p, "stud", (0.01, 0.008, 0.01), hh, "brass_worn", out=0.05, bevel=False)
    # flintlock pistol tucked in the belt, butt up and to the left
    h, n = front(-0.07 * s, waist)
    pg = k.empty("pistol", h + n * 0.03, parent=p.g)
    pg.rotation_euler = (0.0, 0.9, 0.0)
    k.tube("pistol_barrel", (0, -0.12, 0), (0, 0.06, 0), 0.009, "steel_dark", parent=pg, segs=10, bevel=False)
    k.beam("pistol_stock", (0, -0.12, -0.004), (0, 0.07, -0.004), (0.02, 0.02), "walnut_worn", parent=pg)
    k.lathe("pistol_butt", [(0.0, 0.0), (0.0, 0.016), (0.03, 0.022), (0.06, 0.02), (0.065, 0.0)], "brass_worn",
            segs=12, loc=(0, 0.06, -0.01), parent=pg)
    k.box("pistol_lock", (0.006, 0.05, 0.022), (0.012, 0.03, 0.002), "steel_worn_b", parent=pg, bevel=False)
    p.attach(pg, "DEF-spine")
    # brass lamp-grenade on the right hip
    hl, nl = p.hit(bvh, (1.0, 0.02, waist - 0.09 * s), (-1, 0, 0))
    lg = k.empty("lamp", hl + Vector((0.05, 0.0, 0.0)), parent=p.g)
    k.lathe("lamp_body", [(-0.045, 0.0), (-0.044, 0.03), (-0.02, 0.045), (0.02, 0.045), (0.044, 0.03),
                          (0.045, 0.0)], "brass_worn", segs=18, rot=(math.pi / 2, 0, 0), parent=lg)
    k.cylinder("lamp_glass", 0.03, 0.02, (0.03, 0, 0), "glass_amber", segs=16, rot=(0, math.pi / 2, 0), parent=lg,
               bevel=False)
    k.torus("lamp_ring", 0.032, 0.004, (0.045, 0, 0), "brass_worn", rot=(0, math.pi / 2, 0), parent=lg, segs=16,
            tube_segs=5)
    p.attach(lg, "DEF-spine")
    # black sash fringe hanging in front below the belt
    for i in range(14):
        xx = (-0.06 + 0.12 * i / 13) * s
        hh, nn = front(xx, waist - 0.05 * s)
        f = k.tube("sash_fringe", hh + nn * 0.012, hh + nn * 0.02 + Vector((0, 0, -0.09 - 0.02 * (i % 3))),
                   0.003, "shirt_black", parent=p.g, segs=5, bevel=False)
        p.skin_near(f)


def _sabre_scabbard(k, p):
    """Kilij in a gilt scabbard on the left hip: hilt forward and up, tip back and down."""
    s = p.s
    bvh = p.surface(["vest", "breeches"])
    waist = p.J("spine-3").z
    hs, _ = p.hit(bvh, (-1.0, 0.04, waist - 0.1 * s), (1, 0, 0))
    g = k.empty("scabbard", hs + Vector((-0.07, 0.0, 0.0)), parent=p.g)
    g.rotation_euler = (math.radians(-116), 0.0, math.radians(-10))
    _sabre(k, g, sheathed=True)
    p.attach(g, "DEF-spine")
    _S["scabbard"] = g


def _sabre(k, g, sheathed=False):
    """Built along local +Y from the hilt (origin at the grip): curved blade (or the
    scabbard over it), brass cross-guard and a pistol-grip pommel. Curves toward -Z."""
    L = 0.8
    st = []
    for i in range(13):
        f = i / 12
        yy = 0.06 + L * f
        zz = -0.11 * f ** 2
        if sheathed:
            st.append(dict(c=(0, yy, zz), rx=0.012 if f < 0.98 else 0.007, ry=0.024 - 0.006 * f, p=3.0))
        else:
            st.append(dict(c=(0, yy, zz - 0.004 * f), rx=0.0025, ry=0.019 - 0.006 * f ** 3 if f < 0.95 else 0.005,
                           p=2.0))
    o = hu.loft(k, "scabbard_body" if sheathed else "sabre_blade", st, "brass_worn" if sheathed
                else "steel_polished", g, side=(1, 0, 0), segs=14, subsurf=1)
    if sheathed:
        for f in (0.08, 0.45, 0.93):
            yy, zz = 0.06 + L * f, -0.11 * f ** 2
            k.box("scabbard_band", (0.03, 0.03, 0.054), (0, yy, zz), "brass_worn", parent=g, bevel=0.004)
    k.box("sabre_guard", (0.024, 0.018, 0.11), (0, 0.05, 0.0), "brass_worn", parent=g, bevel=0.004)
    k.tube("sabre_grip", (0, 0.04, 0), (0, -0.07, 0.012), 0.013, "walnut_worn", parent=g, segs=10)
    k.tube("sabre_pommel", (0, -0.07, 0.012), (0, -0.1, -0.02), 0.014, "brass_worn", parent=g, segs=10)
    return o


# ---------------------------------------------------------------------------
# coat skirt and cape: meshes built from a parametric drape, weighted by hand
def _coat_skirt(k, p):
    """Knee-long dark-blue coat skirt from the belt down, open at the front, hanging in
    soft folds, with a gold embroidered border along the front edges and the hem; the
    hem is frayed and caked with mud."""
    s = p.s
    J = p.J
    z0 = J("spine-3").z - 0.02 * s
    z1 = J("l-knee").z - 0.05 * s
    arm_w = mh._wsum(p, "DEF-upper_arm", "DEF-forearm", "DEF-hand", "DEF-f_", "DEF-thumb", "DEF-palm")
    V = p.body.verts[arm_w < 0.2]
    rng = np.random.default_rng(7)
    nu, nv = 64, 14
    ragged = np.convolve(rng.random(nu + 3), np.ones(3) / 3, "valid")[: nu + 1]
    verts, faces, fm, wts = [], [], [], []
    cyc = []
    for j in range(nv + 1):
        f = j / nv
        zz = z0 + (z1 - z0) * f
        band = np.abs(V[:, 2] - zz) < 0.04
        xs, ys = -V[band, 0], -V[band, 1]
        cy = 0.5 * (ys.max() + ys.min())
        rx = abs(xs).max() + 0.035 * s + 0.07 * s * f
        ry = 0.5 * (ys.max() - ys.min()) + 0.04 * s + 0.06 * s * f
        gap = math.radians(14 + 16 * f)
        ring = []
        for i in range(nu + 1):
            a = gap + (2 * math.pi - 2 * gap) * i / nu        # 0 = front (+Y), round by the left
            sa, ca = math.sin(a), math.cos(a)
            pw = 2.6
            u = math.copysign(abs(sa) ** (2 / pw), sa)
            v = math.copysign(abs(ca) ** (2 / pw), ca)
            fold = (0.006 + 0.022 * f) * math.sin(11 * a + 1.3) + 0.008 * f * math.sin(23 * a)
            sc = 1.0 + fold / max(rx, ry)
            hz = zz + (0.025 * ragged[i] * s if j == nv else 0.0)
            pt = Vector((-u * rx * sc, cy + v * ry * sc, hz))
            ring.append(len(verts))
            verts.append(tuple(pt))
            xr = max(min(pt.x / rx, 1.0), -1.0)
            wl, wr_ = 0.5 * (1 - xr), 0.5 * (1 + xr)
            leg = 0.7 * f ** 1.2
            wts.append({"DEF-spine": 1.0 - leg, "DEF-thigh.L": leg * wl, "DEF-thigh.R": leg * wr_})
        cyc.append(ring)
    for j in range(nv):
        for i in range(nu):
            faces.append((cyc[j][i], cyc[j + 1][i], cyc[j + 1][i + 1], cyc[j][i + 1]))
            edge = i < 3 or i >= nu - 3 or j >= nv - 2
            fm.append(1 if edge else 0)
    obj = _grid_mesh(k, "coat_skirt", verts, faces, ["cloth_navy", "gold_embroidery"], fm, p.g)
    sol = obj.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.008
    sol.offset = 1.0
    _weights(p, obj, wts)
    sm = obj.modifiers.new("Subsurf", "SUBSURF")
    sm.levels, sm.render_levels = 0, 1


def _inside(pt, poly):
    x, y = pt
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            c = not c
    return c


def _cape(k, p):
    """Heavy dark-blue wool cape from the back of the shoulders to below the knee, in
    deep folds, a blue-grey hood collar rolled on top. Campaign-worn: the hem ragged and
    torn, a slit and moth and shot holes, a sewn patch, dust and mud (material). Gold
    embroidered border and long bullion fringe down the front edges and round the hem;
    the defenders' shield embroidered large on his left side, a gold tower on blue.
    Shape keys: `wind` (running: streams back and lifts), `ripple`."""
    s = p.s
    J = p.J
    neck = J("neck")
    z_top = neck.z - 0.035 * s
    z_bot = J("l-knee").z - 0.12 * s
    rng = np.random.default_rng(11)
    nu, nv = 84, 40
    a0, a1 = math.radians(88), math.radians(272)          # 0 = front (+Y), via the back
    cy = neck.y - 0.03
    arm_w = mh._wsum(p, "DEF-upper_arm", "DEF-forearm", "DEF-hand", "DEF-f_", "DEF-thumb", "DEF-palm")
    V = p.body.verts
    P = np.stack([-V[:, 0], -V[:, 1], V[:, 2]], 1)[arm_w < 0.2]

    def support(d, zz, band=0.035):
        m = np.abs(P[:, 2] - zz) < band
        q = P[m]
        return float(((q[:, 0]) * d.x + (q[:, 1] - cy) * d.y).max())

    # hem: ragged (smoothed random length per column) with a few deeper bites
    rag = np.convolve(rng.random(nu + 5), np.ones(5) / 5, "valid")[: nu + 1]
    rag = (rag - rag.min()) / (rag.max() - rag.min() + 1e-9)
    hem = 1.0 - 0.06 * rag
    for c0 in rng.choice(nu - 6, 3, replace=False) + 3:
        for dc in range(-2, 3):
            hem[c0 + dc] -= 0.07 * (1 - abs(dc) / 3)
    folds = [(7, 0.4, 1.0), (13, 1.7, 0.55), (23, 0.2, 0.25)]
    cols = []
    for i in range(nu + 1):
        a = a0 + (a1 - a0) * i / nu
        d = Vector((-math.sin(a), math.cos(a), 0))
        side = abs(math.sin(a))
        zt = z_top - 0.05 * s * side ** 2
        r_top = support(d, zt - 0.03) + 0.035 * s
        col = []
        r_prev = r_top
        for j in range(nv + 1):
            f = j / nv * hem[i]
            zz = zt + (z_bot - zt) * f
            r = max(r_prev, support(d, zz) + 0.04 * s + 0.16 * s * f ** 1.3)
            if j == 0:
                r = r_top
            r_prev = r
            fold = sum(w * math.sin(n * a + ph) for n, ph, w in folds) * (0.004 + 0.045 * f ** 1.1)
            col.append((d, r + fold, zz, f, a))
        cols.append(col)
    # 2D layout for the embroidered shield: x along the hem line (metres), y = height
    arc = [0.0]
    for i in range(1, nu + 1):
        arc.append(arc[-1] + (cols[i][int(nv * 0.35)][1] + cols[i - 1][int(nv * 0.35)][1]) * 0.5 *
                   (a1 - a0) / nu)
    ia = int(nu * (math.radians(128) - a0) / (a1 - a0))     # his left, toward the back
    sxc, syc = arc[ia], z_top - 0.42 * s
    sw, sh_ = 0.17 * s, 0.24 * s
    shield = [(sxc - sw, syc + sh_), (sxc + sw, syc + sh_), (sxc + sw, syc - 0.05 * sh_),
              (sxc + 0.7 * sw, syc - 0.6 * sh_), (sxc, syc - sh_), (sxc - 0.7 * sw, syc - 0.6 * sh_),
              (sxc - sw, syc - 0.05 * sh_)]
    inner = [(sxc + (x - sxc) * 0.86, syc + (y - syc) * 0.86 + 0.01) for x, y in shield]
    u = sh_ * 0.165
    tower = [(-2 * u, -3.4 * u), (2 * u, -3.4 * u), (1.6 * u, 1.6 * u), (2.2 * u, 1.6 * u), (2.2 * u, 3.2 * u),
             (1.3 * u, 3.2 * u), (1.3 * u, 2.5 * u), (0.45 * u, 2.5 * u), (0.45 * u, 3.2 * u), (-0.45 * u, 3.2 * u),
             (-0.45 * u, 2.5 * u), (-1.3 * u, 2.5 * u), (-1.3 * u, 3.2 * u), (-2.2 * u, 3.2 * u), (-2.2 * u, 1.6 * u),
             (-1.6 * u, 1.6 * u)]
    tower = [(sxc + x, syc + y + 0.035 * s) for x, y in tower]
    gate = [(sxc - 0.65 * u, syc - 3.5 * u + 0.035 * s), (sxc + 0.65 * u, syc - 3.5 * u + 0.035 * s),
            (sxc + 0.65 * u, syc - 1.7 * u + 0.035 * s), (sxc, syc - 1.0 * u + 0.035 * s),
            (sxc - 0.65 * u, syc - 1.7 * u + 0.035 * s)]
    # holes, a slit up from the hem, a sewn patch (in grid cells)
    holes = [(int(nu * 0.62), int(nv * 0.72), 1.2), (int(nu * 0.78), int(nv * 0.5), 0.8),
             (int(nu * 0.4), int(nv * 0.85), 1.0), (int(nu * 0.27), int(nv * 0.6), 0.6)]
    slit_i, slit_len = int(nu * 0.55), int(nv * 0.22)
    patch = (int(nu * 0.7), int(nv * 0.3), 4, 5)

    verts, faces, fm, wts, wind, ripple = [], [], [], [], [], []
    idx = {}
    for i, col in enumerate(cols):
        for j, (d, r, zz, f, a) in enumerate(col):
            pt = Vector((0, cy, zz)) + d * r
            if patch[0] <= i <= patch[0] + patch[2] and patch[1] <= j <= patch[1] + patch[3]:
                pt += d * 0.004
            idx[i, j] = len(verts)
            verts.append(tuple(pt))
            wts.append(_cape_weight(d, f, a))
            wind.append(tuple(_cape_wind(d, f, a)))
            rip = d * (0.035 * f * math.sin(6 * a + 7 * f)) + Vector((0, 0, 0.02 * f * math.cos(5 * a)))
            ripple.append(tuple(rip))
    for i in range(nu):
        for j in range(nv):
            if any((i - hi) ** 2 + (j - hj) ** 2 <= hr * hr for hi, hj, hr in holes):
                continue
            if i == slit_i and j >= nv - slit_len:
                continue
            faces.append((idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]))
            m = 0
            if i < 3 or i >= nu - 3 or j >= nv - 2:
                m = 1
            elif patch[0] <= i < patch[0] + patch[2] and patch[1] <= j < patch[1] + patch[3]:
                m = 2
            fm.append(m)
    obj = _grid_mesh(k, "cape", verts, faces, ["cloth_navy", "gold_embroidery", "cloth_patch"], fm, p.g)
    sol = obj.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.009
    sol.offset = -1.0
    _keys(obj, wind, ripple)
    _weights(p, obj, wts)
    sm = obj.modifiers.new("Subsurf", "SUBSURF")
    sm.levels, sm.render_levels = 0, 1
    _S["cape"] = [obj]
    _cape_shield(k, p, cols, arc, idx, (verts, wts, wind, ripple), holes, (shield, inner, tower, gate))
    # bullion fringe: hem and both front edges; uneven, some torn away, matted in places
    fv, ff, fw, fwind, frip = [], [], [], [], []

    def strand(c, down, length, side_dir, wt, wd, rp):
        base = len(fv)
        w = side_dir.normalized() * 0.0028
        for q in (c - w, c + w, c + w + down * length, c - w + down * length):
            fv.append(tuple(q))
            fw.append(wt)
            fwind.append(tuple(Vector(wd) + Vector((0, -0.04, 0.02)) * (1.0 if q is not c else 0.0)))
            frip.append(rp)
        ff.append((base, base + 1, base + 2, base + 3))

    for i in range(nu * 4):
        if rng.random() < 0.14:
            continue
        uu = i / (nu * 4)
        ii = min(int(uu * nu), nu - 1)
        t = uu * nu - ii
        a, b = idx[ii, nv], idx[ii + 1, nv]
        pa, pb = Vector(verts[a]), Vector(verts[b])
        c = pa.lerp(pb, t)
        ln = 0.075 + 0.05 * rng.random()
        down = Vector((rng.normal(0, 0.12), rng.normal(0, 0.12), -1)).normalized()
        strand(c, down, ln, pb - pa, wts[a], Vector(wind[a]).lerp(Vector(wind[b]), t), ripple[a])
    for i_edge in (0, nu):
        for j in range(2, nv * 3):
            if rng.random() < 0.12:
                continue
            jj = min(int(j / 3), nv - 1)
            t = j / 3 - jj
            a, b = idx[i_edge, jj], idx[i_edge, jj + 1]
            c = Vector(verts[a]).lerp(Vector(verts[b]), t)
            d = cols[i_edge][jj][0]
            out = Vector((d.y, -d.x, 0)) * (1 if i_edge == 0 else -1)
            down = (out * 0.35 + Vector((0, 0, -1))).normalized()
            strand(c, down, 0.06 + 0.04 * rng.random(), Vector((0, 0, 1)), wts[a], wind[a], ripple[a])
    fr = k.mesh("cape_fringe", fv, ff)
    k._finish(fr, "gold_fringe", bevel=False, parent=p.g)
    _keys(fr, fwind, frip)
    _weights(p, fr, fw)
    _S["cape"].append(fr)
    # hood collar rolled along the top edge
    pts = [Vector(verts[idx[i, 0]]) + Vector((0, 0, 0.012)) for i in range(0, nu + 1, 6)]
    ccol = [dict(c=tuple(c), rx=0.032 * s, ry=0.024 * s, p=2.0, side=(0, 0, 1)) for c in pts]
    col = hu.loft(k, "cape_collar", ccol, "cloth_slateblue", p.g, segs=12, subsurf=1)
    g = col.vertex_groups.new(name="DEF-spine.003")
    g.add(list(range(len(col.data.vertices))), 1.0, "REPLACE")
    p.bind(col)


def _cape_shield(k, p, cols, arc, idx, data, holes, shapes, n=7):
    """The embroidered shield: a fine sheet (n x n cells per cell of the cape) laid on the
    cape's surface, so its outline is crisp and it folds and streams with the cloth."""
    verts, wts, wind, ripple = data
    shield, inner, tower, gate = shapes
    nu, nv = len(cols) - 1, len(cols[0]) - 1
    out = {}
    V, F, FM, W, WI, RI = [], [], [], [], [], []

    def vert(a, b):
        if (a, b) in out:
            return out[a, b]
        i, j = min(a // n, nu - 1), min(b // n, nv - 1)
        t, q = a / n - i, b / n - j
        corner = [(idx[i, j], (1 - t) * (1 - q)), (idx[i + 1, j], t * (1 - q)),
                  (idx[i, j + 1], (1 - t) * q), (idx[i + 1, j + 1], t * q)]

        def lerp(src):
            return sum((Vector(src[c]) * w for c, w in corner), Vector())
        w = {}
        for c, cw in corner:
            for bone, bw in wts[c].items():
                w[bone] = w.get(bone, 0.0) + bw * cw
        out[a, b] = len(V)
        V.append(tuple(lerp(verts) + cols[i][j][0] * 0.011))
        W.append(w)
        WI.append(tuple(lerp(wind)))
        RI.append(tuple(lerp(ripple)))
        return out[a, b]

    for i in range(nu):
        for j in range(nv):
            if any((i - hi) ** 2 + (j - hj) ** 2 <= hr * hr for hi, hj, hr in holes):
                continue
            for a in range(n):
                for b in range(n):
                    t, q = (a + 0.5) / n, (b + 0.5) / n
                    x = arc[i] * (1 - t) + arc[i + 1] * t
                    z = (cols[i][j][2] * (1 - q) + cols[i][j + 1][2] * q) * (1 - t) + \
                        (cols[i + 1][j][2] * (1 - q) + cols[i + 1][j + 1][2] * q) * t
                    if not _inside((x, z), shield):
                        continue
                    gold = not _inside((x, z), inner) or (_inside((x, z), tower) and not _inside((x, z), gate))
                    aa, bb = i * n + a, j * n + b
                    F.append((vert(aa, bb), vert(aa, bb + 1), vert(aa + 1, bb + 1), vert(aa + 1, bb)))
                    FM.append(1 if gold else 0)
    obj = _grid_mesh(k, "cape_shield", V, F, ["cloth_royal", "gold_couched"], FM, p.g)
    _keys(obj, WI, RI)
    _weights(p, obj, W)
    _S["cape"].append(obj)


def _cape_weight(d, f, a):
    sh = abs(math.sin(a)) ** 3 * (1 - f) ** 3
    sd = "L" if d.x < 0 else "R"
    w_ch = max(0.0, 1.0 - f * 1.6)
    w_mid = max(0.0, 1.0 - abs(f - 0.55) / 0.35)
    w_pel = max(0.0, (f - 0.4) / 0.6)
    return {"DEF-spine.003": w_ch * (1 - sh), f"DEF-shoulder.{sd}": w_ch * sh * 1.5,
            "DEF-spine.001": w_mid, "DEF-spine": w_pel}


def _cape_wind(d, f, a):
    back = -math.cos(a)
    off = Vector((0, -1, 0)) * (0.26 * f ** 1.3) + Vector((0, 0, 0.1 * f ** 2)) + d * 0.03 * f
    return off * (0.4 + 0.6 * back)


def _keys(obj, wind, ripple):
    obj.shape_key_add(name="Basis")
    for name, offs in (("wind", wind), ("ripple", ripple)):
        sk = obj.shape_key_add(name=name)
        for v, o in zip(sk.data, offs):
            v.co = Vector(v.co) + Vector(o)


# ---------------------------------------------------------------------------
def _rifle(k, rf):
    """Long hajduk rifle, origin at the wrist of the stock, barrel along +Y, 1:1.
    Dark walnut stock with brass furniture, a flintlock, a long brass telescope on two
    rings with two small pressure gauges (the steampunk accent), cord wraps."""
    stock = [(-0.42, -0.13), (-0.33, -0.11), (-0.08, -0.045), (-0.025, -0.08), (0.02, -0.075), (0.045, -0.032),
             (0.62, -0.026), (0.66, -0.012), (0.66, 0.012), (0.045, 0.018), (-0.04, 0.008), (-0.12, 0.02),
             (-0.42, 0.034)]
    k.plate("stock", stock, 0.044, 0.0, "walnut_worn", parent=rf, bevel=0.006)
    k.box("butt_plate", (0.046, 0.01, 0.165), (0, -0.425, -0.048), "brass_worn", rot=(-0.07, 0, 0), parent=rf, bevel=0.002)
    for yy in (-0.3, -0.2):
        k.box("stock_inlay", (0.047, 0.04, 0.02), (0, yy, -0.03), "brass_worn", parent=rf, bevel=0.002)
    k.box("lock_plate", (0.008, 0.13, 0.036), (0.024, 0.07, 0.006), "steel_worn_b", parent=rf, bevel=0.002)
    k.box("frizzen", (0.012, 0.018, 0.034), (0.028, 0.115, 0.03), "steel_worn_b", parent=rf, bevel=False)
    k.tube("cock", (0.026, 0.04, 0.02), (0.03, 0.07, 0.05), 0.006, "steel_worn_b", parent=rf, segs=8, bevel=False)
    k.torus("trigger_guard", 0.026, 0.004, (0, 0.06, -0.045), "brass_worn", rot=(0, math.pi / 2, 0), parent=rf, segs=16,
            tube_segs=5)
    k.tube("barrel", (0, 0.04, 0.03), (0, 1.0, 0.03), 0.011, "steel_dark", radius_end=0.0095, parent=rf, segs=8,
           bevel=False)
    k.cylinder("muzzle_ring", 0.013, 0.02, (0, 0.98, 0.03), "brass_worn", segs=12, rot=(-math.pi / 2, 0, 0), parent=rf,
               bevel=False)
    for yy in (0.24, 0.42, 0.6):
        k.box("band", (0.05, 0.018, 0.075), (0, yy, 0.0), "brass_worn", parent=rf, bevel=0.004)
    for yy in (0.66, 0.7, 0.74):
        k.torus("cord", 0.014, 0.004, (0, yy, 0.03), "rope", rot=(math.pi / 2, 0, 0), parent=rf, segs=12, tube_segs=4)
    k.box("front_sight", (0.005, 0.012, 0.02), (0, 0.985, 0.048), "brass_worn", parent=rf, bevel=False)
    # brass telescope on two rings
    zs = 0.088
    scope = [(-0.06, 0.0), (-0.06, 0.026), (-0.02, 0.026), (-0.012, 0.02), (0.38, 0.02), (0.44, 0.024),
             (0.5, 0.034), (0.56, 0.034), (0.56, 0.0)]
    k.lathe("scope", scope, "brass_worn", segs=20, loc=(0, 0.02, zs), parent=rf)
    k.cylinder("scope_lens", 0.03, 0.004, (0, 0.581, zs), "lens_glass", segs=16, rot=(-math.pi / 2, 0, 0), parent=rf,
               bevel=False)
    for yy in (0.06, 0.34):
        k.box("scope_mount", (0.016, 0.03, zs - 0.03), (0, yy, 0.03 + (zs - 0.03) / 2), "brass_worn", parent=rf, bevel=0.002)
        k.torus("scope_ring", 0.023, 0.005, (0, yy, zs), "brass_worn", rot=(math.pi / 2, 0, 0), parent=rf, segs=16,
                tube_segs=5)
    k.cylinder("scope_turret", 0.012, 0.022, (0, 0.18, zs + 0.016), "brass_worn", segs=12, parent=rf, bevel=False)
    for sx, yy in ((1, 0.22), (1, 0.29)):
        g = k.empty("gauge", (sx * 0.035, yy, zs - 0.02), parent=rf)
        k.cylinder("gauge_case", 0.022, 0.014, (0, 0, 0), "brass_worn", segs=16, rot=(0, math.pi / 2, 0), parent=g,
                   bevel=False)
        k.cylinder("gauge_face", 0.018, 0.002, (0.014, 0, 0), "enamel_white", segs=16, rot=(0, math.pi / 2, 0),
                   parent=g, bevel=False)
        k.tube("gauge_pipe", (0, 0, -0.02), (-0.03, 0, -0.05), 0.003, "copper", parent=g, segs=6, bevel=False)


# ---------------------------------------------------------------------------
# posing
_A = Matrix(((-1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))       # person <-> armature


def _arm(v):
    return Vector((-v[0], -v[1], v[2]))


def _reset(p):
    for pb in p.rig.pose.bones:
        if pb.name in ("torso", "hips", "chest", "head", "neck") or pb.name.startswith(
                ("foot_ik", "toe_ik", "hand_ik", "f_", "thumb")):
            pb.rotation_mode = "QUATERNION"
            pb.location = (0, 0, 0)
            pb.rotation_quaternion = (1, 0, 0, 0)


def _rot(pitch=0.0, yaw=0.0, roll=0.0):
    """Armature-space rotation: pitch + leans forward, yaw + turns to his left, roll + to his right."""
    return Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(pitch, 3, "X") @ Matrix.Rotation(roll, 3, "Y")


def _stage(p, torso=(0, 0, 0), lean=0.0, hips=(0.0, 0.0, 0.0), chest=(0.0, 0.0, 0.0), head=(0.0, 0.0, 0.0),
           feet=None):
    """torso: (x, y, z) shift in person space; hips/chest/head: (pitch, yaw, roll);
    feet: {"L"/"R": (ankle point in person space, yaw, pitch, toe)}; None = where they stand."""
    B = p.rig.pose.bones
    _reset(p)
    tor = B["torso"]
    M = tor.bone.matrix_local.to_3x3()
    tor.location = M.inverted() @ _arm(torso)
    tor.rotation_quaternion = mh._q_local(tor, _rot(lean))
    B["hips"].rotation_quaternion = mh._q_local(B["hips"], _rot(*hips))
    B["chest"].rotation_quaternion = mh._q_local(B["chest"], _rot(*chest))
    B["head"].rotation_quaternion = mh._q_local(B["head"], _rot(*head))
    L = p.rig.data.bones
    for sd in ("L", "R"):
        sx = 1 if sd == "L" else -1
        rest = L[f"foot_ik.{sd}"].head_local
        if feet and sd in feet:
            pt, yaw, pitch, toe = feet[sd]
            a = _arm(pt)
        else:
            a, yaw, pitch, toe = rest.copy(), 0.0, 0.0, 0.0
            a.x = sx * 0.13 * p.s
        pb = B[f"foot_ik.{sd}"]
        pb.location = pb.bone.matrix_local.to_3x3().inverted() @ (a - rest)
        pb.rotation_quaternion = mh._q_local(pb, Matrix.Rotation(pitch, 3, "X") @
                                             Matrix.Rotation(sx * (0.12 + yaw), 3, "Z"))
        tb = B[f"toe_ik.{sd}"]
        tb.rotation_quaternion = mh._q_local(tb, Matrix.Rotation(toe, 3, "X"))


def _bone_mat(p, name):
    """Pose-from-rest matrix of a bone in person space."""
    pb = p.rig.pose.bones[name]
    D = pb.matrix @ pb.bone.matrix_local.inverted()
    return _A @ D @ _A


def _foot_pt(p, sd, dx=0.0, dy=0.0, dz=0.0):
    a = _arm(p.rig.data.bones[f"foot_ik.{sd}"].head_local)
    a.x = (1 if sd == "L" else -1) * -0.13 * p.s
    return a + Vector((dx, dy, dz))


def _frame(grip, u, v):
    """Rifle frame in person space: origin at the grip, +Y along u (barrel), +Z along v (up)."""
    u = Vector(u).normalized()
    v = (Vector(v) - u * Vector(v).dot(u)).normalized()
    x = u.cross(v)
    M = Matrix((x, u, v)).transposed().to_4x4()
    M.translation = Vector(grip)
    return M


def _rifle_grips(M, left_at=0.33, left=True, right=True):
    """Hand grips on the rifle (person space): right on the wrist of the stock, left
    under the fore-end."""
    o = M.translation
    x, u, v = (M.col[i].xyz.normalized() for i in range(3))
    g = {}
    if right:
        g["R"] = (o - u * 0.012 - v * 0.03, (u - v * 0.9).normalized(), (u + v).normalized())
    if left:
        g["L"] = (o + u * left_at - v * 0.01, (x + u * 0.25).normalized(), u)
    return g


def _hold(p, grips, open_=()):
    arm = {sd: (_arm(pt), _arm(fy), _arm(fz)) for sd, (pt, fy, fz) in grips.items()}
    if arm:
        mh.close_hands(p, arm)
    B = p.rig.pose.bones
    for sd in open_:
        for n in ("f_index", "f_middle", "f_ring", "f_pinky"):
            for j in range(3):
                fb = B[f"{n}.0{j + 1}.{sd}"]
                fb.rotation_quaternion = mh._q_local(fb, Matrix.Rotation(0.25, 3, fb.bone.x_axis))


def _hand_free(p, sd, pt, fy=(0, 0, -1), fz=(0, 1, 0)):
    """Put a hand at a point with no grip (open fingers)."""
    _hold(p, {sd: (Vector(pt), Vector(fy), Vector(fz))})
    _hold(p, {}, open_=(sd,))


def _place(obj, M):
    obj.matrix_basis = M


def _cape_keys(wind, ripple):
    for o in _S["cape"]:
        sk = o.data.shape_keys.key_blocks
        sk["wind"].value = wind
        sk["ripple"].value = ripple


def _show_sabre(drawn):
    for o in [_S["sabre"]] + list(_S["sabre"].children_recursive):
        o.hide_render = not drawn
    sc = _S["scabbard"]
    for o in sc.children_recursive:
        if o.name.startswith(("sabre_guard", "sabre_grip", "sabre_pommel")):
            o.hide_render = drawn


def _upd():
    bpy.context.view_layer.update()


# port arms: rifle across the body, muzzle forward-left and up (the reference pose)
def _port(p, M_chest=None):
    s = p.s
    grip = Vector((0.13 * s, 0.17 * s, 1.0 * s))
    M = _frame(grip, (-0.55, 0.62, 0.5), (0.3, -0.1, 1))
    if M_chest is not None:
        M = M_chest @ M
    return M


def set_move_frame(f, scene=None):
    p = _S["p"]
    _show_sabre(False)
    r = _S["runner"]
    ph = f / MOVE_FRAMES
    r.stage_body(ph)
    _upd()
    M = _port(p, _bone_mat(p, "DEF-spine.003"))
    _place(_S["rifle"], M)
    _hold(p, _rifle_grips(M))
    _cape_keys(0.8 + 0.12 * math.sin(2 * math.pi * ph * 2), 0.5 * math.sin(2 * math.pi * ph))
    _upd()


def _stand(p, breathe=0.0, look=0.0):
    _stage(p, torso=(0, 0, -0.012 + 0.003 * breathe), lean=0.02, chest=(-0.02 + 0.012 * breathe, 0.0, 0.0),
           head=(-0.12, look, 0.0))


def _aim_frame(p, kick=0.0, rise=0.0, kneel=False):
    """Shouldered rifle aimed along +Y: butt in the right shoulder pocket."""
    sh = _bone_mat(p, "DEF-upper_arm.R") @ _arm_head(p, "DEF-upper_arm.R")
    pocket = sh + Vector((-0.07, 0.06, -0.035)) * p.s
    u = Vector((0, 1, math.tan(rise))).normalized()
    v = Vector((0, 0, 1))
    M = _frame(Vector((0, 0, 0)), u, v)
    butt = M.to_3x3() @ Vector((0, -0.4, -0.02))
    M.translation = pocket - butt - u * kick
    return M


def _arm_head(p, name):
    return _arm(p.rig.data.bones[name].head_local)


def set_action_frame(action, f, scene=None):
    p = _S["p"]
    s = p.s
    n = ACTIONS[action]["frames"]
    t = f / n
    _show_sabre(False)
    if action == "idle":
        b = math.sin(2 * math.pi * t)
        _stand(p, breathe=b, look=0.05 * math.sin(2 * math.pi * t + 1.0))
        _upd()
        M = _port(p, _bone_mat(p, "DEF-spine.003"))
        _place(_S["rifle"], M)
        _hold(p, _rifle_grips(M))
        _cape_keys(0.04 + 0.03 * b, 0.25 * math.sin(2 * math.pi * t + 0.5))
    elif action == "shoot":
        kick = [0.0, 0.05, 0.065, 0.045, 0.025, 0.012, 0.004, 0.0][f]
        rise = [0.0, 0.08, 0.13, 0.1, 0.06, 0.03, 0.01, 0.0][f]
        feet = {"L": (_foot_pt(p, "L", 0.02, 0.16), -0.3, 0.0, 0.0), "R": (_foot_pt(p, "R", 0.04, -0.14), 0.5, 0.0, 0.0)}
        _stage(p, torso=(0.02, -kick * 0.4, -0.03), lean=0.06 - kick, hips=(0.0, -0.35, 0.0),
               chest=(0.02 - kick, 0.25, 0.04), head=(0.12, 0.1, 0.12), feet=feet)
        _upd()
        M = _aim_frame(p, kick, rise)
        _place(_S["rifle"], M)
        _hold(p, _rifle_grips(M, left_at=0.36))
        _cape_keys(0.06, 0.2)
    elif action == "strike":
        # 0-3 drop to the right knee and shoulder, 4-7 aim, 8 fire, 9-10 heavy recoil, 11-13 recover
        down = min(1.0, f / 3.0)
        e = mh._ease(down)
        kick = {8: 0.08, 9: 0.11, 10: 0.07, 11: 0.035, 12: 0.012}.get(f, 0.0)
        rise = {8: 0.14, 9: 0.22, 10: 0.15, 11: 0.07, 12: 0.02}.get(f, 0.0)
        feet = {"L": (_foot_pt(p, "L", 0.0, 0.3 * e), -0.2 * e, 0.0, 0.0),
                "R": (_foot_pt(p, "R", 0.02, -0.42 * e, 0.06 * e), 0.4 * e, 1.25 * e, -0.9 * e)}
        _stage(p, torso=(0.03 * e, -0.06 * e - kick * 0.5, -0.47 * e), lean=0.1 * e - kick,
               hips=(0.0, -0.3 * e, 0.0), chest=(0.03 - kick, 0.25 * e, 0.04 * e), head=(0.12 * e, 0.1 * e, 0.1 * e),
               feet=feet)
        _upd()
        M_aim = _aim_frame(p, kick, rise)
        if f < 3:
            M0 = _port(p, _bone_mat(p, "DEF-spine.003"))
            M = _blend(M0, M_aim, e)
        else:
            M = M_aim
        _place(_S["rifle"], M)
        _hold(p, _rifle_grips(M, left_at=0.36))
        _cape_keys(0.1 + 0.4 * kick, 0.3)
    elif action == "forward":
        # 0-3 the right hand goes to the hilt and draws, 4-7 raises the sabre high, 8-11 holds and shouts
        dr = min(1.0, f / 3.0)
        up = mh._ease(min(1.0, max(0.0, (f - 3) / 4.0)))
        wave = 0.06 * math.sin(math.pi * max(0, f - 7) / 2.0) if f >= 8 else 0.0
        _stage(p, torso=(0, 0.02 * up, -0.02), lean=0.04 - 0.08 * up, chest=(-0.12 * up, 0.08 * up, 0.0),
               head=(-0.22 * up, 0.05 * up, 0.0),
               feet={"L": (_foot_pt(p, "L", 0.0, 0.18 * up), -0.1, 0.0, 0.0), "R": (_foot_pt(p, "R", 0.0, -0.08 * up),
                                                                                  0.2, 0.0, 0.0)})
        _upd()
        # rifle in the left hand, butt on the ground by the left foot, muzzle up
        lf = _foot_pt(p, "L", -0.12, 0.12 + 0.18 * up, -0.06)
        Mr = _frame(Vector((0, 0, 0)), (0.04, 0.18, 1.0), (0, -1, 0.1))
        butt = Mr.to_3x3() @ Vector((0, -0.43, -0.05))
        Mr.translation = lf - butt
        _place(_S["rifle"], Mr)
        grips = {}
        x, u, v = (Mr.col[i].xyz.normalized() for i in range(3))
        grips["L"] = (Mr.translation + u * 0.42 - v * 0.0, (x * -1 + u * 0.0).normalized(), u)
        # sabre
        hilt = Vector((-0.2, 0.12, 0.92)) * s
        if f <= 1:
            hand = Vector((-0.1, 0.18, 0.95)).lerp(hilt, f / 1.0) * 1.0
            _hold(p, grips)
            _hand_free(p, "R", hand, (0, 0, -1), (0, 1, 0))
        else:
            _show_sabre(True)
            draw = Vector((0.05, 0.35, 1.15)) * s
            high = Vector((0.25, 0.32, 1.95)) * s
            if f <= 3:
                pos = hilt.lerp(draw, (f - 1) / 2.0)
                bl = Vector((-0.5, 0.6, -0.4)).lerp(Vector((0.0, 1.0, 0.3)), (f - 1) / 2.0)
            else:
                pos = draw.lerp(high, up)
                bl = Vector((0.0, 1.0, 0.3)).lerp(Vector((0.0, 0.55, 1.0)), up)
                pos = pos + Vector((0, wave, wave * 0.5))
            Ms = _frame(pos, bl, Vector((0, -0.3, 0.2)).cross(bl).cross(bl) * -1 if False else (0.0, -bl.z, bl.y))
            _place(_S["sabre"], Ms)
            x, u, v = (Ms.col[i].xyz.normalized() for i in range(3))
            grips["R"] = (pos, (v * -1 + u * 0.1).normalized(), u)
            _hold(p, grips)
        _cape_keys(0.15 * up, 0.5 * up)
    elif action == "fall":
        # 0 hit, 1-3 the knees go, 4-7 down on his back, 8-9 still
        q = [0.0, 0.08, 0.22, 0.38, 0.55, 0.72, 0.86, 0.95, 1.0, 1.0][f]
        hip_rest = p.J("l-upper-leg").z
        knees = min(1.0, q / 0.38)
        back_ = max(0.0, (q - 0.3) / 0.7)
        eb = mh._ease(back_)
        lean = 0.12 * knees * (1 - eb) - 1.45 * eb - (0.12 if f == 0 else 0.0)
        dz = -0.32 * knees * (1 - eb) - (hip_rest - 0.13) * eb
        dy = -0.05 * knees - 0.42 * eb
        feet = {"L": (_foot_pt(p, "L", -0.04, 0.12 * eb), -0.2 * eb, -0.5 * eb, 0.0),
                "R": (_foot_pt(p, "R", 0.06, 0.32 * eb), 0.3 * eb, -0.3 * eb, 0.0)}
        _stage(p, torso=(0.0, dy, dz), lean=lean, chest=(0.05 * knees * (1 - eb) + 0.1 * eb, 0.0, 0.0),
               head=(0.2 * knees * (1 - eb) + 0.35 * eb, 0.25 * eb, 0.0), feet=feet)
        _upd()
        if f < 3:
            M = _port(p, _bone_mat(p, "DEF-spine.003"))
            _place(_S["rifle"], M)
            _hold(p, _rifle_grips(M, left=f < 2))
        else:
            # the rifle drops beside him: falls, then lies on the ground at his right
            g = min(1.0, (f - 3) / 3.0)
            M0 = _port(p, _bone_mat(p, "DEF-spine.003"))
            M1 = _frame(Vector((0.42, -0.05, -0.012 + 0.03)) * 1.0, (-0.3, 1.0, 0.0), (0.0, 0.0, 1.0))
            M1 = M1 @ Matrix.Rotation(1.5708, 4, "Y")
            _place(_S["rifle"], _blend(M0, M1, mh._ease(g)))
            ch = _bone_mat(p, "DEF-spine.003")
            out = Vector((0.0, 0.0, 0.0))
            for sd, sx in (("L", -1), ("R", 1)):
                sh = _bone_mat(p, f"DEF-upper_arm.{sd}") @ _arm_head(p, f"DEF-upper_arm.{sd}")
                pt = sh + Vector((sx * 0.45, 0.15, -0.25)) * (0.4 + 0.6 * eb)
                pt.z = max(pt.z, 0.04) if eb > 0.7 else pt.z
                _hand_free(p, sd, pt, (sx, 0.3, -0.3), (0, 1, 0))
        _cape_keys(0.3 * eb, 0.2)
    _upd()


def _blend(A, B, t):
    la, ra, _ = A.decompose()
    lb, rb, _ = B.decompose()
    M = ra.slerp(rb, t).to_matrix().to_4x4()
    M.translation = la.lerp(lb, t)
    return M
