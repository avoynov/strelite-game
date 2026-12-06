"""Giants for the trebuchet's levels 6 and 7 (legend: the giants who hurl rocks, SOP 7a).

- `giant_arm`: a real human arm (the MakeHuman hm08 body, CC0, at giant size and full muscle),
  posed on the Rigify rig with the arm straight and the fist closed round a bar, then frozen into
  one mesh and cut off at the shoulder. Used as the trebuchet's throwing arm at level 6.
- Human bones at any size, anatomically laid out (level 7, the trebuchet built from a giant's
  skeleton): `femur`, `tibia_fibula`, `humerus`, `forearm_bones`, `hand_bones` (from the posed rig's
  own joints, so every phalanx sits where the fist puts it), `scapula`, `ribcage`, `vertebra`,
  `skull` (with `mandible`).

All points are in the parent's space, metres. Bones are smooth single meshes (`harpoon._sweep`).
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from .harpoon import _sweep, _curve3

BONE = "silver_satin"
_THICK = [1.0]           # bone thickness factor, set with `thick()`


class thick:
    """`with thick(1.5): humerus(...)` builds those bones 1.5 times as thick."""
    def __init__(self, f):
        self.f = f

    def __enter__(self):
        _THICK.append(self.f)

    def __exit__(self, *a):
        _THICK.pop()


# ---------------------------------------------------------------------------------------------
# small shapes
def ellipsoid(k, parent, c, axes, radii, mat, name="ellipsoid", subdiv=3):
    """An ellipsoid at c with semi-axes radii along the three (orthonormal) vectors `axes`."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    M = Matrix([Vector(a).normalized() * r * _THICK[-1] for a, r in zip(axes, radii)]).transposed()
    c = Vector(c)
    for v in bm.verts:
        v.co = M @ v.co + c
    if M.determinant() < 0:                               # a mirrored frame: keep the normals outward
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    k._finish(o, mat, bevel=False, parent=parent)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def frame(d, hint=Vector((0, 0, 1))):
    """Orthonormal (side, d, up) with d the main axis and up as close to `hint` as it can be."""
    d = Vector(d).normalized()
    hint = Vector(hint)
    if abs(d.dot(hint.normalized())) > 0.98:
        hint = Vector((1, 0, 0))
    up = (hint - d * hint.dot(d)).normalized()
    side = d.cross(up).normalized()
    return side, d, up


def shaft(k, parent, p0, p1, radii, mat=BONE, name="shaft", bow=None, flats=None, n=14):
    """A long bone's shaft from p0 to p1, radii sampled along it, optionally bowed toward `bow`
    (a vector: the mid-shaft is pushed by it)."""
    p0, p1 = Vector(p0), Vector(p1)
    m = len(radii)
    pts = []
    for i in range(m):
        t = i / (m - 1)
        p = p0.lerp(p1, t)
        if bow is not None:
            p = p + Vector(bow) * math.sin(math.pi * t)
        pts.append(p)
    return _sweep(k, parent, pts, [r * _THICK[-1] for r in radii], mat, flats, None, n=n, name=name)


# ---------------------------------------------------------------------------------------------
# the living silver arm (level 6)
ARM_SET = ("DEF-upper_arm", "DEF-forearm", "DEF-hand", "DEF-f_", "DEF-thumb", "DEF-palm")


def posed_arm(k, height=13.5, muscle=1.0, weight=0.35):
    """Build a person, pose the right arm straight out with the fist closed round a bar, and
    return the frozen arm: {"verts", "faces" (np), "joints": {name: Vector}} in world space.
    Every object made on the way is removed again."""
    from .. import mhuman as mh
    before = set(bpy.data.objects)
    holder = k.empty("giant_tmp")
    p = mh.Person(k, holder, name="giant", height=height, shape=dict(muscle=muscle, weight=weight, height=0.6))
    rig = p.rig
    B = rig.pose.bones
    D = rig.data.bones
    sd = "R"
    sh = D[f"ORG-upper_arm.{sd}"].head_local.copy()
    el = D[f"ORG-forearm.{sd}"].head_local.copy()
    wr = D[f"ORG-hand.{sd}"].head_local.copy()
    d0 = (wr - sh).normalized()
    reach = ((el - sh).length + (wr - el).length) * 0.993
    y = d0
    z = Vector((0, -1, 0))                            # thumb forward (the rig faces -Y)
    z = (z - y * z.dot(y)).normalized()
    x = y.cross(z)
    volar = -x
    wrist = sh + d0 * reach
    P = wrist + y * 0.075 * p.s + volar * 0.028 * p.s
    mh.close_hands(p, {sd: (P, y, z)})
    for n, a in (("f_index", (1.45, 1.5, 0.9)), ("f_middle", (1.5, 1.55, 0.9)),
                 ("f_ring", (1.55, 1.55, 0.9)), ("f_pinky", (1.6, 1.5, 0.9))):
        for j, ang in enumerate(a):                   # a tight fist
            fb = B[f"{n}.0{j + 1}.{sd}"]
            fb.rotation_quaternion = mh._q_local(fb, Matrix.Rotation(ang, 3, fb.bone.x_axis))
    for j, ang in enumerate((0.45, 0.7, 0.6)):
        tb = B[f"thumb.0{j + 1}.{sd}"]
        tb.rotation_quaternion = mh._q_local(tb, Matrix.Rotation(ang, 3, tb.bone.x_axis))
    bpy.context.view_layer.update()
    W = rig.matrix_world
    joints = {"shoulder": W @ sh, "grip": W @ P}
    for pb in B:
        if pb.name.startswith("DEF-") and pb.name.endswith(f".{sd}") or (pb.name.startswith("DEF-") and
                                                                     f".{sd}." in pb.name):
            joints[pb.name + ":h"] = W @ pb.head
            joints[pb.name + ":t"] = W @ pb.tail
    obj = p.skin_obj
    deps = bpy.context.evaluated_depsgraph_get()
    eo = obj.evaluated_get(deps)
    me = eo.to_mesh()
    Mw = obj.matrix_world
    V = np.array([tuple(Mw @ v.co) for v in me.vertices])
    F = [tuple(f.vertices) for f in me.polygons]
    eo.to_mesh_clear()
    # keep the vertices the arm bones carry (dominant weight), beyond a plane at the shoulder
    names = {g.index: g.name for g in obj.vertex_groups}
    keep = np.zeros(len(V), bool)
    S = joints["shoulder"]
    G = joints["grip"]
    ax = (G - S).normalized()
    cut = S + ax * 0.02 * height                      # just outside the joint: hidden in the shoulder cuff
    for v in obj.data.vertices:
        best, bw = "", 0.0
        for ge in v.groups:
            if ge.weight > bw:
                best, bw = names[ge.group], ge.weight
        arm = best.startswith(ARM_SET) and best.endswith(f".{sd}") or (best.startswith(ARM_SET) and f".{sd}." in best)
        q = Vector(V[v.index]) - cut
        u = q.dot(ax)
        if (arm or best.startswith(f"DEF-shoulder.{sd}")) and u > 0 and (q - ax * u).length < 0.06 * height:
            keep[v.index] = True                          # on the arm, not a flap of chest or back
    F = [f for f in F if all(keep[i] for i in f)]
    used = sorted({i for f in F for i in f})
    remap = {o: n for n, o in enumerate(used)}
    out = {"verts": V[used], "faces": [tuple(remap[i] for i in f) for f in F], "joints": joints}
    for o in set(bpy.data.objects) - before:
        bpy.data.objects.remove(o, do_unlink=True)
    return out


def arm_map(arm, S2, a2, t2, length):
    """A function mapping the frozen arm's world points onto the machine: shoulder -> S2, the
    shoulder-to-grip axis -> a2 (scaled so that grip lands `length` along it), the thumb side
    (world -Y of the posed rig, turned 180 degrees with it) -> as close to t2 as it can."""
    J = arm["joints"]
    S, G = J["shoulder"], J["grip"]
    a = (G - S).normalized()
    t = Vector((0, 1, 0))                                     # the rig is turned 180 degrees
    t = (t - a * t.dot(a)).normalized()
    a2 = Vector(a2).normalized()
    t2 = Vector(t2)
    t2 = (t2 - a2 * t2.dot(a2)).normalized()
    R0 = Matrix((a, t, a.cross(t))).transposed()
    R1 = Matrix((a2, t2, a2.cross(t2))).transposed()
    R = R1 @ R0.inverted()
    f = length / (G - S).length
    S2 = Vector(S2)
    return lambda p: S2 + R @ (Vector(p) - S) * f, f


def giant_arm(k, parent, S2, a2, t2, length, mat="silver", arm=None):
    """The level-6 throwing arm: the frozen arm mapped from the shoulder S2 along a2 so that the fist
    closes `length` out. Returns (object, map)."""
    arm = arm or posed_arm(k)
    m, f = arm_map(arm, S2, a2, t2, length)
    V = [tuple(m(v)) for v in arm["verts"]]
    obj = k.mesh("giant_arm", V, arm["faces"])
    k._finish(obj, mat, bevel=False, parent=parent)
    for p in obj.data.polygons:
        p.use_smooth = True
    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels, sub.render_levels = 0, 1
    return obj, m


# ---------------------------------------------------------------------------------------------
# bones (level 7)
def femur(k, parent, hip, knee, medial, mat=BONE):
    """A femur from the hip end (the head's height) to the knee. `medial` points to the body's
    midline. Head on a neck at 125 degrees, greater and lesser trochanters, a shaft bowed forward,
    two condyles behind at the knee and the patellar groove between them in front."""
    hip, knee = Vector(hip), Vector(knee)
    L = (hip - knee).length
    side, d, up = frame(hip - knee, Vector(medial))       # d: knee -> hip; up: medial
    fwd = side if side.dot(d.cross(Vector(medial))) >= 0 else -side
    top = knee + d * L * 0.9
    shaft(k, parent, knee + d * L * 0.12, top, [L * r for r in (0.05, 0.034, 0.029, 0.028, 0.03, 0.038, 0.048)],
          mat, "femur_shaft", bow=fwd * L * 0.02)
    neck0 = top - up * L * 0.01
    head = neck0 + (d * math.cos(math.radians(55)) + up * math.sin(math.radians(55))) * L * 0.13
    shaft(k, parent, neck0, head, [L * r for r in (0.04, 0.032, 0.03, 0.035)], mat, "femur_neck", n=12)
    ellipsoid(k, parent, head, (side, d, up), (L * 0.055,) * 3, mat, "femur_head")
    ellipsoid(k, parent, top - up * L * 0.045 + d * L * 0.03, (side, d, up), (L * 0.045, L * 0.075, L * 0.04),
              mat, "greater_trochanter")
    ellipsoid(k, parent, top - d * L * 0.08 + up * L * 0.025 - fwd * L * 0.02, (side, d, up),
              (L * 0.02, L * 0.03, L * 0.02), mat, "lesser_trochanter", subdiv=2)
    for sg in (1, -1):                                    # condyles, bulging behind
        c = knee + d * L * 0.035 + up * sg * L * 0.045 - fwd * L * 0.015
        ellipsoid(k, parent, c, (fwd, d, up), (L * 0.06, L * 0.05, L * 0.04), mat, "condyle")
    ellipsoid(k, parent, knee + d * L * 0.08, (fwd, d, up), (L * 0.05, L * 0.06, L * 0.075), mat, "epicondyles")
    return head


def tibia_fibula(k, parent, knee, ankle, lateral, mat=BONE):
    """Tibia (a wide plateau, the tuberosity in front, a three-edged shaft, the medial malleolus)
    with the thin fibula behind and outside it (its head under the plateau, the lateral
    malleolus reaching lower)."""
    knee, ankle = Vector(knee), Vector(ankle)
    L = (knee - ankle).length
    side, d, up = frame(knee - ankle, Vector(lateral))   # d: ankle -> knee, up: lateral
    fwd = side
    ellipsoid(k, parent, knee - d * L * 0.035, (fwd, d, up), (L * 0.11, L * 0.045, L * 0.13), mat, "tibial_plateau")
    ellipsoid(k, parent, knee - d * L * 0.1 + fwd * L * 0.05, (fwd, d, up), (L * 0.03, L * 0.05, L * 0.03), mat,
              "tuberosity", subdiv=2)
    shaft(k, parent, ankle + d * L * 0.05, knee - d * L * 0.06,
          [L * r for r in (0.05, 0.034, 0.03, 0.032, 0.04, 0.07)], mat, "tibia_shaft",
          flats=[(1.15, 0.9)] * 6)
    ellipsoid(k, parent, ankle + d * L * 0.03 - up * L * 0.03, (fwd, d, up), (L * 0.045, L * 0.06, L * 0.035), mat,
              "medial_malleolus", subdiv=2)
    f0 = ankle - d * L * 0.02 + up * L * 0.07 - fwd * L * 0.02
    f1 = knee - d * L * 0.09 + up * L * 0.085 - fwd * L * 0.025
    shaft(k, parent, f0, f1, [L * r for r in (0.022, 0.012, 0.011, 0.012, 0.02)], mat, "fibula")
    ellipsoid(k, parent, f1 + d * L * 0.01, (fwd, d, up), (L * 0.025,) * 3, mat, "fibula_head", subdiv=2)
    ellipsoid(k, parent, f0, (fwd, d, up), (L * 0.022, L * 0.04, L * 0.022), mat, "lateral_malleolus", subdiv=2)


def humerus(k, parent, shoulder, elbow, back, mat=BONE):
    """Humerus: a round head turned back and in, the greater tubercle, a straight shaft, the flat
    wide lower end with both epicondyles, the trochlea and capitulum."""
    shoulder, elbow = Vector(shoulder), Vector(elbow)
    L = (shoulder - elbow).length
    side, d, up = frame(shoulder - elbow, Vector(back))   # d: elbow -> shoulder
    ellipsoid(k, parent, shoulder - d * L * 0.03 + up * L * 0.02, (side, d, up), (L * 0.075,) * 3, mat,
              "humeral_head")
    ellipsoid(k, parent, shoulder - d * L * 0.06 - up * L * 0.04 + side * L * 0.03, (side, d, up),
              (L * 0.04, L * 0.06, L * 0.04), mat, "greater_tubercle", subdiv=2)
    shaft(k, parent, elbow + d * L * 0.06, shoulder - d * L * 0.08,
          [L * r for r in (0.05, 0.035, 0.032, 0.034, 0.045)], mat, "humerus_shaft")
    ellipsoid(k, parent, elbow + d * L * 0.05, (side, d, up), (L * 0.1, L * 0.06, L * 0.035), mat, "epicondyles")
    ellipsoid(k, parent, elbow, (side, d, up), (L * 0.07, L * 0.035, L * 0.04), mat, "trochlea", subdiv=2)


def forearm_bones(k, parent, elbow, wrist, thumb_side, mat=BONE):
    """Ulna (the olecranon hook behind the elbow, thin at the wrist) and radius (a small disc head,
    a wide lower end on the thumb side), side by side."""
    elbow, wrist = Vector(elbow), Vector(wrist)
    L = (elbow - wrist).length
    side, d, up = frame(elbow - wrist, Vector(thumb_side))   # up: thumb side
    back = side
    u0, u1 = elbow - up * L * 0.05, wrist - up * L * 0.045
    shaft(k, parent, u1, u0 + back * L * 0.01, [L * r for r in (0.022, 0.02, 0.022, 0.028, 0.045)], mat, "ulna")
    ellipsoid(k, parent, u0 + d * L * 0.06 + back * L * 0.03, (side, d, up), (L * 0.04, L * 0.07, L * 0.04), mat,
              "olecranon", subdiv=2)
    r0, r1 = elbow + up * L * 0.05 - d * L * 0.04, wrist + up * L * 0.03
    shaft(k, parent, r1, r0, [L * r for r in (0.055, 0.035, 0.026, 0.022, 0.024)], mat, "radius")
    ellipsoid(k, parent, r0 + d * L * 0.01, (side, d, up), (L * 0.04, L * 0.02, L * 0.04), mat, "radial_head",
              subdiv=2)


def hand_bones(k, parent, J, m, f, mat=BONE):
    """Carpals, metacarpals and phalanges along the posed rig's own hand bones (J: joints from
    `posed_arm`, m: its map onto the machine, f: the map's scale)."""
    def P(n):
        return m(J[n])
    sd = "R"
    wr = P(f"DEF-hand.{sd}:h")
    knuckles = []
    for i, fn in enumerate(("index", "middle", "ring", "pinky")):
        a = P(f"DEF-palm.0{i + 1}.{sd}:h")
        b = P(f"DEF-palm.0{i + 1}.{sd}:t")
        L = (b - a).length
        shaft(k, parent, a.lerp(b, 0.12), b, [L * r for r in (0.09, 0.06, 0.055, 0.075)], mat, "metacarpal", n=10)
        ellipsoid(k, parent, b, frame(b - a)[0:3], (L * 0.09, L * 0.1, L * 0.09), mat, "metacarpal_head", subdiv=2)
        knuckles.append(b)
        for j in range(3):
            h = P(f"DEF-f_{fn}.0{j + 1}.{sd}:h")
            t = P(f"DEF-f_{fn}.0{j + 1}.{sd}:t")
            l = (t - h).length
            rr = L * (0.075, 0.062, 0.05)[j]
            shaft(k, parent, h, t, [rr * 1.15, rr * 0.8, rr * 0.75, rr * 1.05], mat, "phalanx", n=10)
            if j == 2:
                ellipsoid(k, parent, t, frame(t - h)[0:3], (rr * 1.1, rr * 0.9, rr * 0.8), mat, "tuft", subdiv=2)
    for j in range(3):
        h = P(f"DEF-thumb.0{j + 1}.{sd}:h")
        t = P(f"DEF-thumb.0{j + 1}.{sd}:t")
        l = (t - h).length
        rr = l * (0.16, 0.14, 0.13)[j]
        shaft(k, parent, h, t, [rr * 1.15, rr * 0.8, rr * 0.75, rr * 1.05], mat, "thumb_bone", n=10)
    # eight carpals between the wrist and the metacarpal bases, in two rows
    bases = [P(f"DEF-palm.0{i + 1}.{sd}:h") for i in range(4)]
    for row, tt in enumerate((0.35, 0.75)):
        for i in range(4):
            c = wr.lerp(bases[i].lerp(bases[0], 0.1), tt)
            rr = (bases[0] - bases[3]).length * 0.16
            ellipsoid(k, parent, c, frame(bases[i] - wr)[0:3], (rr, rr * 0.9, rr * 0.75), mat, "carpal", subdiv=2)
    return knuckles


def scapula(k, parent, glenoid, toward_spine, down, size, mat=BONE):
    """A shoulder blade: a flat triangle from the glenoid socket to the spine, its spine ridge and
    the acromion over the joint."""
    g = Vector(glenoid)
    s = Vector(toward_spine).normalized()
    dn = Vector(down)
    dn = (dn - s * dn.dot(s)).normalized()
    nrm = s.cross(dn).normalized()
    sup = g + s * size * 0.95 - dn * size * 0.05            # superior angle
    inf = g + s * size * 0.75 + dn * size * 1.15            # inferior angle
    pts = [g + dn * size * 0.12, g - dn * size * 0.12, sup, sup + s * size * 0.05 + dn * size * 0.35, inf]
    from .harpoon import _poly
    _poly(k, parent, pts, size * 0.05, mat, "scapula_blade")
    ridge = [g - dn * size * 0.02 + nrm * size * 0.08, g.lerp(sup, 0.5) + dn * size * 0.22 + nrm * size * 0.1,
             g + s * size * 0.92 + dn * size * 0.3 + nrm * size * 0.02]
    _sweep(k, parent, ridge, [size * 0.05, size * 0.06, size * 0.025], mat, None, None, n=10, name="scapular_spine")
    ellipsoid(k, parent, g - s * size * 0.05 - dn * size * 0.08 + nrm * size * 0.08, (s, dn, nrm),
              (size * 0.13, size * 0.08, size * 0.035), mat, "acromion", subdiv=2)
    ellipsoid(k, parent, g, (s, dn, nrm), (size * 0.06, size * 0.12, size * 0.08), mat, "glenoid", subdiv=2)


def vertebra(k, parent, c, axis, dorsal, size, mat=BONE, process=1.0):
    """One vertebra: a waisted centrum along `axis`, the neural arch, the spinous process raked
    back toward -axis, two transverse processes."""
    c = Vector(c)
    side, d, up = frame(axis, Vector(dorsal))
    _sweep(k, parent, [c - d * size * 0.45, c, c + d * size * 0.45], [size * 0.55, size * 0.46, size * 0.55], mat,
           None, None, n=14, name="centrum")
    a = c + up * size * 0.62
    _sweep(k, parent, [c + up * size * 0.3 + side * size * 0.3, a, c + up * size * 0.3 - side * size * 0.3],
           [size * 0.14] * 3, mat, None, None, n=8, name="neural_arch")
    _sweep(k, parent, [a, a + up * size * 0.7 * process - d * size * 0.45 * process],
           [size * 0.16, size * 0.08], mat, None, None, n=8, name="spinous_process")
    for sg in (1, -1):
        b = c + up * size * 0.5 + side * sg * size * 0.3
        _sweep(k, parent, [b, b + side * sg * size * 0.6 + up * size * 0.12],
               [size * 0.12, size * 0.08], mat, None, None, n=8, name="transverse_process")


def ribcage(k, parent, top, down, fwd, size, mat=BONE, spine_mat=None):
    """A human thorax `size` m tall hanging from `top` (the first thoracic vertebra), front toward
    `fwd`: twelve thoracic vertebrae, twelve pairs of ribs (1-7 joined to the sternum by costal
    cartilage, 8-10 to the cartilage above, 11-12 floating), the sternum (manubrium, body,
    xiphoid). Returns the centre of the chest cavity."""
    top = Vector(top)
    dn = Vector(down).normalized()
    fw = Vector(fwd)
    fw = (fw - dn * fw.dot(dn)).normalized()
    sd = dn.cross(fw).normalized()
    H = size
    spine = [top + dn * H * 0.92 * i / 11 - fw * H * 0.04 * math.sin(math.pi * i / 11) for i in range(12)]
    for i, c in enumerate(spine):
        vertebra(k, parent, c, -dn, -fw, H * (0.04 + 0.012 * i / 11), spine_mat or mat, process=0.8)
    stern_top = top + dn * H * 0.16 + fw * H * 0.42
    stern = [stern_top, stern_top + dn * H * 0.14 + fw * H * 0.03, stern_top + dn * H * 0.46 + fw * H * 0.1,
             stern_top + dn * H * 0.56 + fw * H * 0.11]
    _sweep(k, parent, stern, [H * 0.05, H * 0.035, H * 0.032, H * 0.012], mat, [(1.6, 0.5)] * 4, None, n=10,
           name="sternum")
    for i in range(12):
        c = spine[i]
        w = H * (0.2 + 0.2 * math.sin(math.pi * min(1.0, (i + 1.5) / 10.5) / 2) ** 0.9)   # half-width
        depth = H * (0.3 + 0.18 * min(1.0, i / 7))
        drop = H * (0.12 + 0.03 * i)                      # ribs slope down toward the front
        reach = 1.0 if i < 10 else (0.55 if i == 10 else 0.4)
        for sg in (1, -1):
            pts = []
            N = 12
            for j in range(N + 1):
                u = reach * j / N
                th = math.pi * u
                p = (c + sd * sg * (w * math.sin(th) + H * 0.03) - fw * H * 0.03 + fw * (depth * (1 - math.cos(th)) / 2)
                     + dn * drop * (u ** 1.4))
                pts.append(p)
            rr = H * (0.016 + 0.004 * math.sin(math.pi * i / 11))
            _sweep(k, parent, pts, [rr * (1.2 if j == 0 else 1.0) for j in range(N + 1)], mat,
                   [(0.55, 1.4)] * (N + 1), None, n=8, name="rib")
            if i < 10:                                    # costal cartilage to the sternum
                ti = min(i, 6)
                s_at = stern[1].lerp(stern[2], ti / 6) if i < 7 else stern[2].lerp(stern[3], 0.3)
                end = pts[-1]
                tgt = s_at + sd * sg * H * 0.04
                mid = end.lerp(tgt, 0.5) - dn * H * 0.03 * (1 if i >= 6 else 0)
                _sweep(k, parent, [end, mid, tgt], [rr * 0.9, rr * 0.8, rr * 0.75], spine_mat or mat, None, None,
                       n=8, name="costal_cartilage")
    return top + dn * H * 0.5 + fw * H * 0.2


def carve(k, base, unions=(), cutters=()):
    """Join `unions` into `base` and cut `cutters` out of it (exact booleans, applied one at a
    time), freezing the result into base's mesh; the helpers are deleted. All share base's parent."""
    for op, objs in (("UNION", unions), ("DIFFERENCE", cutters)):
        for o in objs:
            m = base.modifiers.new("bool", "BOOLEAN")
            m.operation, m.object, m.solver = op, o, "EXACT"
            bpy.context.view_layer.update()
            deps = bpy.context.evaluated_depsgraph_get()
            me = bpy.data.meshes.new_from_object(base.evaluated_get(deps))
            base.modifiers.remove(m)
            base.data = me
    for p in base.data.polygons:
        p.use_smooth = True
    for o in list(unions) + list(cutters):
        bpy.data.objects.remove(o, do_unlink=True)
    return base


def skull(k, parent, c, fwd, size, mat=BONE, eye_mat=None, gape=0.0):
    """A human skull `size` m long (glabella to the back of the head), centred on the braincase c,
    face toward fwd. Proportions of an adult skull (length 19 cm: width 0.74, the face from the
    nasion to the teeth 0.37, orbits 4 x 3.5 cm with 2.5 cm between them). One carved solid
    (braincase, frontal, the face block with the cheekbones) with the orbits, the pear-shaped nasal
    aperture and the temporal hollows cut in; brow ridges, zygomatic arches, the upper teeth,
    mastoid processes, and the mandible (opened by `gape` radians). eye_mat: a glow set deep in
    the orbits."""
    c = Vector(c)
    fw = Vector(fwd).normalized()
    up = Vector((0, 0, 1))
    up = (up - fw * up.dot(fw)).normalized()
    sd = fw.cross(up).normalized()
    S = size
    ax = (fw, sd, up)
    P = lambda f, s_, u: c + fw * S * f + sd * S * s_ + up * S * u
    head = ellipsoid(k, parent, P(-0.02, 0, 0.02), ax, (S * 0.5, S * 0.37, S * 0.37), mat, "skull", subdiv=4)
    uni = [ellipsoid(k, parent, P(0.2, 0, 0.04), ax, (S * 0.3, S * 0.32, S * 0.33), mat, "u"),
           ellipsoid(k, parent, P(0.3, 0, -0.27), ax, (S * 0.22, S * 0.27, S * 0.2), mat, "u"),     # face block
           ellipsoid(k, parent, P(0.38, 0, -0.4), ax, (S * 0.13, S * 0.17, S * 0.09), mat, "u")]    # upper jaw
    cut = []
    orbits = []
    for sg in (1, -1):
        o = P(0.47, sg * 0.165, -0.14)
        orbits.append(o)
        uni.append(ellipsoid(k, parent, P(0.37, sg * 0.25, -0.26), ax, (S * 0.08, S * 0.07, S * 0.06), mat, "u",
                             subdiv=2))                                                      # cheekbone
        cut.append(ellipsoid(k, parent, o + fw * S * 0.07, ax, (S * 0.17, S * 0.115, S * 0.1), mat, "c", subdiv=3))
        cut.append(ellipsoid(k, parent, P(0.12, sg * 0.42, -0.1), ax, (S * 0.2, S * 0.09, S * 0.13), mat, "c",
                             subdiv=2))                                                      # temporal hollow
    nose = P(0.5, 0, -0.3)
    cut.append(ellipsoid(k, parent, nose + fw * S * 0.06, ax, (S * 0.13, S * 0.06, S * 0.095), mat, "c", subdiv=3))
    carve(k, head, uni, cut)
    for sg, o in zip((1, -1), orbits):
        ellipsoid(k, parent, o - fw * S * 0.075, ax, (S * 0.07, S * 0.1, S * 0.088), "bore", "orbit_back", subdiv=2)
        if eye_mat:                                       # a small glow deep in the dark socket
            ellipsoid(k, parent, o - fw * S * 0.045, ax, (S * 0.018, S * 0.022, S * 0.022), eye_mat, "orbit_glow",
                      subdiv=2)
        brow = [o + up * S * 0.09 - sd * sg * S * 0.09 + fw * S * 0.0, o + up * S * 0.105 + fw * S * 0.03,
                o + up * S * 0.07 + sd * sg * S * 0.11]
        _sweep(k, parent, [b - fw * S * 0.012 for b in brow], [S * 0.018, S * 0.022, S * 0.014], mat, None, None,
               n=8, name="brow_ridge")
        arch = [P(0.36, sg * 0.31, -0.25), P(0.18, sg * 0.36, -0.24), P(-0.02, sg * 0.36, -0.22)]
        _sweep(k, parent, arch, [S * 0.03, S * 0.028, S * 0.032], mat, None, None, n=8, name="zygomatic_arch")
        ellipsoid(k, parent, P(-0.17, sg * 0.3, -0.31), ax, (S * 0.04, S * 0.035, S * 0.07), mat, "mastoid", subdiv=2)
    ellipsoid(k, parent, nose - fw * S * 0.05, ax, (S * 0.06, S * 0.05, S * 0.085), "bore", "nasal_cavity",
              subdiv=2)
    for i in range(16):                                   # the upper teeth on the alveolar arch
        a = math.pi * (i + 0.5) / 16 - math.pi / 2
        p = P(0.36 + 0.13 * math.cos(a), 0.16 * math.sin(a), -0.5)
        big = 1.25 if abs(i - 7.5) < 2.5 else 1.0
        ellipsoid(k, parent, p, ax, (S * 0.024, S * 0.021 * big, S * 0.045 * big), "ivory", "tooth", subdiv=2)
    mandible(k, parent, c, fw, sd, up, S, mat, gape)


def mandible(k, parent, c, fw, sd, up, S, mat=BONE, gape=0.0):
    """The lower jaw: a U-shaped body with its teeth and the chin, the gonial angles, and the rami
    rising to the jaw joints in front of the ears; opened about the joints by `gape`."""
    P = lambda f, s_, u: c + fw * S * f + sd * S * s_ + up * S * u
    hinge = P(-0.05, 0, -0.3)
    R = Matrix.Rotation(gape, 3, sd)

    def at(p):
        return hinge + R @ (Vector(p) - hinge)
    body = []
    for i in range(13):
        a = math.pi * i / 12 - math.pi / 2
        ca = math.cos(a)
        body.append(P(0.02 + 0.42 * ca ** 0.8, 0.29 * math.sin(a) * (0.75 + 0.25 * (1 - ca)), -0.6 - 0.05 * ca))
    _sweep(k, parent, [at(p) for p in body], [S * 0.05] * 13, mat, [(0.65, 1.5)] * 13, None, n=10, name="mandible")
    for sg in (1, -1):
        b = body[0] if sg < 0 else body[-1]
        top = P(-0.06, sg * 0.32, -0.32)
        _sweep(k, parent, [at(b - up * S * 0.01), at(b.lerp(top, 0.5) + fw * S * 0.03), at(top)],
               [S * 0.06, S * 0.05, S * 0.04], mat, [(0.5, 1.6)] * 3, None, n=10, name="ramus")
        ellipsoid(k, parent, at(top + up * S * 0.01), (fw, sd, up), (S * 0.035, S * 0.055, S * 0.03), mat, "condyle",
                  subdiv=2)
        ellipsoid(k, parent, at(P(0.08, sg * 0.3, -0.35)), (fw, sd, up), (S * 0.03, S * 0.02, S * 0.05), mat,
                  "coronoid", subdiv=2)
    ellipsoid(k, parent, at(P(0.43, 0, -0.66)), (fw, sd, up), (S * 0.05, S * 0.09, S * 0.05), mat, "chin", subdiv=2)
    for i in range(16):
        a = math.pi * (i + 0.5) / 16 - math.pi / 2
        p = P(0.34 + 0.12 * math.cos(a), 0.15 * math.sin(a), -0.55)
        ellipsoid(k, parent, at(p), (fw, sd, up), (S * 0.022, S * 0.019, S * 0.04), "ivory", "tooth", subdiv=2)


def long_bone_pile(k, parent, c, ang, L, mat=BONE, sink=0.4):
    """A femur lying half in the ground (for the soil round the machine)."""
    c = Vector(c)
    d = Vector((math.cos(ang), math.sin(ang), 0))
    z = -L * 0.03 * sink * 2
    femur(k, parent, c + d * L / 2 + Vector((0, 0, z)), c - d * L / 2 + Vector((0, 0, z)), Vector((0, 0, 1)), mat)
