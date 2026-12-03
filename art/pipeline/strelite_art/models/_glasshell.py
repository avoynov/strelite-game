"""Дяволско стъкло, levels 6-7 (SOP 7a, the mythic tier): hell.

6  the rock turns jet black, cracked with ember light and ringed with ember runes. Out of its top
   rises a horned devil in silver (a real male body, MakeHuman + Rigify), waist up, bat wings spread
   low behind him: with both hands he holds the ring of the burning glass over his head. The optics
   work as before (heliostat mirror behind the lens, focus on the target, see glass.set_aim). Imps,
   small horned and winged, stand on the steps cut round the rock. New: a wheel of three spare
   lenses on the yoke that turns a fresh glass in (faster). Black bowing guns with silver fittings,
   half-buried horned skulls.
7  the gate of hell: the rock becomes a built black tower (same waisted silhouette) with a gate like
   a jaw of fangs at its foot, hellfire burning inside, and slit windows where the damned souls
   glow. The devil, drawn bigger, is bone-white; more imps on the tower, two karakonjuls (shaggy,
   horned, one burning eye) at the gate. New: a hellfire condenser on the capital behind him:
   a brazier under a glass column of fire, a bronze pipe into the ring (stronger beam). Bigger
   horned skulls in the soil.
The top stays still and the optical bench turns (as at 1-5). Front is local +Y.
"""
import math

import bpy
from mathutils import Matrix, Vector

from .. import materials_photoreal as mp
from . import glass as GL
from . import _glassbase as G
from ._glasskit import limb, rock, stele, slab, _glyph, _horn, _ball, rnd_for   # noqa: F401
from ._glassbase import set_fire_frame, ROT_TY
from . import _mythc as M

SILVER = {6: "silver", 7: "silver_satin"}


def _upd():
    bpy.context.view_layer.update()


def build_hell(k, root, level):
    rnd = rnd_for(90 + level)
    if level == 6:
        GL._spire(k, root, level, rnd)
    else:
        _tower(k, root, level, rnd)
    GL._sanctuary(k, root, level, rnd)
    for side in (-1, 1):
        GL._mountain_gun(k, root, level, side)
    _ammo(k, root, level)
    _skulls(k, root, level)
    _imps(k, root, level)
    if level == 7:
        for i, a in enumerate((-0.05, -1.5)):
            _karakonjul(k, root, Vector((1.75 * math.cos(a), 1.75 * math.sin(a), 0)), a, seed=i)
    turret = k.empty("turret", (0, 0, 0), parent=root)
    turret["node"] = "turret"
    mp.set_reference(turret)
    _top(k, turret, level, rnd)
    set_fire_frame(0)
    return root, turret


# -- the gate of hell (7) -----------------------------------------------------------------------------
GATE_A = math.radians(-45)         # the gate faces the camera (the camera sits towards +X -Y)


def _tower(k, root, level, rnd):
    """A built octagonal tower of black ashlar on the rock's waisted profile, a jaw-gate at its foot."""
    h = GL.H[level]
    n = 14
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        r0, r1 = GL._radius(t0, level) * 1.08, GL._radius(t1, level) * 1.08
        k.cylinder("course", r0 / math.cos(math.pi / 8), h / n - 0.02, (0, 0, h * t0), "stone_jet", segs=8,
                   radius_top=r1 / math.cos(math.pi / 8), parent=root, bevel=0.025).rotation_euler = (0, 0, math.pi / 8)
        k.cylinder("joint", r0 / math.cos(math.pi / 8) - 0.03, 0.03, (0, 0, h * t1 - 0.025), "iron_black", segs=8,
                   parent=root, bevel=False).rotation_euler = (0, 0, math.pi / 8)
    for t in (0.18, 0.62, 0.97):                    # silver bands
        r = GL._radius(t, level) * 1.08 / math.cos(math.pi / 8)
        k.cylinder("band", r + 0.03, 0.08, (0, 0, h * t - 0.04), M.SIL, segs=8, parent=root,
                   bevel=0.01).rotation_euler = (0, 0, math.pi / 8)
    # the gate: a recessed arch of hellfire, fangs above and below like a jaw
    d = Vector((math.cos(GATE_A), math.sin(GATE_A), 0))
    tg = Vector((-d.y, d.x, 0))
    r = GL._radius(0.12, level) * 1.08
    g = d * (r + 0.02)
    k.box("gate_fire", (0.9, 0.04, 1.35), g + Vector((0, 0, 0.68)), "rune_glow",
          rot=(0, 0, GATE_A + math.pi / 2), parent=root, bevel=False)
    k.box("gate_fire_floor", (0.9, 0.5, 0.04), g - d * 0.1 + Vector((0, 0, 0.02)), "ember",
          rot=(0, 0, GATE_A + math.pi / 2), parent=root, bevel=False)
    for j in range(9):                              # upper fangs on the lintel, lower fangs on the sill
        x = -0.4 + 0.1 * j
        L = 0.28 if j in (1, 7) else 0.17
        p = g + d * 0.12 + tg * x + Vector((0, 0, 1.4))
        k.tube("fang", p, p + Vector((0, 0, -L)) + d * 0.03, 0.035, M.BONE, radius_end=0.004, parent=root, segs=8)
        q = g + d * 0.12 + tg * x + Vector((0, 0, 0.04))
        k.tube("fang", q, q + Vector((0, 0, L * 0.7)) + d * 0.03, 0.03, M.BONE, radius_end=0.004, parent=root, segs=8)
    for sg in (-1, 1):                              # the jawbones framing it
        M.bone_limb(k, root, [g + d * 0.08 + tg * sg * 0.5, g + d * 0.15 + tg * sg * 0.55 + Vector((0, 0, 0.8)),
                              g + d * 0.12 + tg * sg * 0.48 + Vector((0, 0, 1.5))], 0.09, 0.06, name="jawbone")
    k.box("lintel", (1.2, 0.18, 0.16), g + d * 0.06 + Vector((0, 0, 1.48)), "stone_jet",
          rot=(0, 0, GATE_A + math.pi / 2), parent=root, bevel=0.02)
    # slit windows where the damned souls glow
    for t, a in ((0.4, -0.2), (0.4, -1.4), (0.62, -0.8), (0.8, 0.05), (0.8, -1.6), (0.3, 0.3)):
        rr = GL._radius(t, level) * 1.08
        dd = Vector((math.cos(a), math.sin(a), 0))
        k.box("soul_window", (0.22, 0.05, 0.7), dd * (rr + 0.005) + Vector((0, 0, h * t)), "c_soul_figure",
              rot=(0, 0, a + math.pi / 2), parent=root, bevel=False)
        k.box("window_frame", (0.32, 0.04, 0.8), dd * (rr + 0.02) + Vector((0, 0, h * t)), M.SIL,
              rot=(0, 0, a + math.pi / 2), parent=root, bevel=False).scale = (1, 1, 1)
    # ember cracks between the courses
    for i in range(8):
        t = rnd.uniform(0.2, 0.9)
        a = rnd.uniform(-0.6, 2.2)
        p = GL._surface(t, a, level, GL._radius(t, level) * 0.08 + 0.01)
        k.beam("crack", p, p + Vector((rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), rnd.uniform(0.2, 0.4))),
               (0.03, 0.03), "rune_glow", parent=root, bevel=False)


# -- figures ---------------------------------------------------------------------------------------------
def _pose_ready(p):
    for pb in p.rig.pose.bones:
        if pb.name in ("torso", "hips", "chest", "head", "neck") or pb.name.startswith(("hand_ik", "foot_ik", "f_",
                                                                                         "thumb")):
            pb.rotation_mode = "QUATERNION"


def _sides(p):
    """(side name, sign of x in person space) for the person's left and right."""
    return [("L", 1 if p.J("l-shoulder").x > 0 else -1), ("R", -1 if p.J("l-shoulder").x > 0 else 1)]


def _wings(k, p, span, mat_bone, mat_skin, droop=0.0):
    """Bat wings from the shoulder blades: arm, forearm, four long fingers and a scalloped membrane
    between them, raised and spread behind (person space, carried by the chest)."""
    w = k.empty("wings", (0, 0, 0), parent=p.g)
    s = p.s
    for sd, sx in _sides(p):
        sc = p.J(("l-" if sd == "L" else "r-") + "scapula")
        root = sc + Vector((sx * 0.02 * s, -0.08 * s, 0.02 * s))
        elbow = root + Vector((sx * 0.3 * span, -0.3 * span, 0.32 * span - droop))
        wrist = elbow + Vector((sx * 0.42 * span, -0.1 * span, 0.22 * span - droop))
        M._sweep(k, w, [root, elbow], [0.05 * s, 0.035 * s], mat_bone, n=10, name="wing_arm")
        M._sweep(k, w, [elbow, wrist], [0.035 * s, 0.025 * s], mat_bone, n=10, name="wing_forearm")
        _ball(k, w, wrist, 0.035 * s, mat_bone, subdiv=1)
        k.tube("wing_claw", wrist, wrist + Vector((sx * 0.02, 0.02, 0.12)) * s, 0.02 * s, mat_bone, radius_end=0.002,
               parent=w, segs=6, bevel=False)
        tips = []
        for f, (dx, dy, dz) in enumerate(((0.5, -0.05, 0.05), (0.48, -0.1, -0.38), (0.3, -0.14, -0.72),
                                          (0.08, -0.12, -0.86))):
            tip = wrist + Vector((sx * dx * span, dy * span, dz * span - droop))
            M._sweep(k, w, [wrist, (wrist + tip) / 2 + Vector((0, -0.02 * span, 0.05 * span)), tip],
                     [0.022 * s, 0.015 * s, 0.005 * s], mat_bone, n=8, name="wing_finger")
            tips.append(tip)
        body = root + Vector((0, 0.02 * s, -0.55 * s))
        edge = [root, elbow, wrist]
        v = [tuple(q) for q in edge]
        f = []
        prev = 1                                     # arm panel: root-elbow-... down to the body
        rim = [tips[0], tips[1], tips[2], tips[3], body]
        idx = []
        for q in rim:
            v.append(tuple(q))
            idx.append(len(v) - 1)
        for i in range(len(rim) - 1):               # a scallop between each pair of fingers
            a, b = rim[i], rim[i + 1]
            hub = edge[2] if i < 3 else edge[1]
            mid = (a + b) / 2
            mid = mid + (hub - mid) * 0.22           # the trailing edge sags in towards the wrist
            v.append(tuple(mid))
            m = len(v) - 1
            h = 2 if i < 3 else 1
            f.append((h, idx[i], m))
            f.append((h, m, idx[i + 1]))
        f.append((0, 1, idx[4]))
        f.append((1, 2, idx[3]))
        M._closed(k, "wing_membrane", v, f, mat_skin, w, bevel=False)
        del prev
    p.attach(w, "DEF-spine.003")
    return w


def _head_gear(k, p, horn_len, horn_r, horn_mat, ear_mat, curl=1.0):
    hg = k.empty("head_gear", (0, 0, 0), parent=p.g)
    s = p.s
    for sd, sx in _sides(p):
        eye = p.J(("l-" if sd == "L" else "r-") + "eye")
        base = eye + Vector((sx * 0.025 * s, -0.045 * s, 0.075 * s))
        _horn(k, hg, base, sx, horn_len, horn_r, horn_mat, curl=curl)
        ear = eye + Vector((sx * 0.07 * s, -0.085 * s, -0.01 * s))
        k.tube("ear", ear, ear + Vector((sx * 0.05 * s, -0.07 * s, 0.07 * s)), 0.018 * s, ear_mat,
               radius_end=0.002, parent=hg, segs=8, bevel=False)
    p.attach(hg, "DEF-spine.006")


def _devil(k, top, level, h, Ro):
    """The devil stands on the capital facing the camera and holds the ring over his head, arms up in
    a V (6 silver, 7 gilded). Returns the ring height his hands set."""
    from .. import mhuman as mh
    Hd = 2.9 if level == 6 else 3.2
    skin = "silver" if level == 6 else "gold_trim"
    e = k.empty("devil_pos", (0, 0, h + 0.2), parent=top)
    e.rotation_euler = (0, 0, -3 * math.pi / 4)      # he faces the camera (+X -Y)
    p = mh.Person(k, e, name="devil", height=Hd, shape=dict(sex="male", muscle=0.9, weight=0.4), skin=skin)
    s = p.s
    sh, el, hd = p.J("l-shoulder"), p.J("l-elbow"), p.J("l-hand")
    L = ((el - sh).length + (hd - el).length) * 0.97 + 0.09 * s
    lat = Ro - abs(sh.x)
    zz = sh.z + math.sqrt(max(0.04, L * L - lat * lat))
    _head_gear(k, p, 0.46 * s, 0.06 * s, "black_gloss" if level == 6 else "obsidian", skin)
    _wings(k, p, 0.8 * s, skin, "c_imp_skin" if level == 6 else "cloth_oxblood", droop=0.0)
    p.eyes(white="rune_glow", iris="black_gloss")
    p.hide_covered()
    p.finish_skin(1)
    _pose_ready(p)
    B = p.rig.pose.bones
    B["head"].rotation_quaternion = mh._q_local(B["head"], Matrix.Rotation(-0.12, 3, "X"))
    _upd()
    grips = {}
    for sd, sx in _sides(p):
        pt = Vector((sx * Ro, sh.y, zz))
        grips[sd] = (p.to_arm(pt), p.to_arm(Vector((-sx * 0.45, 0.0, 1.0))), p.to_arm(Vector((0, 1.0, 0.0))))
    mh.close_hands(p, grips)
    _upd()
    return e.location.z + zz


def _imp(k, root, c, yaw, seed=0, s=1.0):
    """A small horned imp with bat wings and a tail, standing, one arm up."""
    from .. import mhuman as mh
    from .bees import _set_hand
    e = k.empty("imp_pos", c, parent=root)
    e.rotation_euler = (0, 0, yaw - math.pi / 2)
    h = (0.95 + 0.08 * (seed % 3)) * s
    p = mh.Person(k, e, name=f"imp{seed}", height=h, shape=dict(sex="male", muscle=0.65, weight=0.3),
                  skin="c_imp_skin")
    _head_gear(k, p, 0.16 * p.s, 0.03 * p.s, "black_gloss", "c_imp_skin", curl=0.6)
    _wings(k, p, 0.55 * p.s, "c_imp_skin", "c_imp_skin", droop=0.05)
    tail = k.empty("tail", (0, 0, 0), parent=p.g)
    pv = p.J("pelvis")
    pts = [pv + Vector((0, -0.12 * p.s, -0.05 * p.s)), pv + Vector((0.15, -0.45, -0.3)) * p.s,
           pv + Vector((0.35, -0.55, -0.15)) * p.s, pv + Vector((0.45, -0.5, 0.1)) * p.s]
    M._sweep(k, tail, pts, [0.035 * p.s, 0.025 * p.s, 0.015 * p.s, 0.006 * p.s], "c_imp_skin", n=8, name="tail")
    p.attach(tail, "DEF-spine")
    p.eyes(white="rune_glow", iris="black_gloss")
    p.hide_covered()
    p.finish_skin(1)
    _pose_ready(p)
    _upd()
    for sd, sx in _sides(p):
        if (sd == "L") == (seed % 2 == 0):           # one arm raised, shaking a fist at the enemy
            pt = Vector((sx * 0.25, 0.12, 1.12)) * h
            _set_hand(p, sd, p.to_arm(pt), p.to_arm(Vector((0, 0.2, 1))), p.to_arm(Vector((-sx, 0.3, 0))), curl=1.1)
        else:
            pt = Vector((sx * 0.28, 0.08, 0.5)) * h
            _set_hand(p, sd, p.to_arm(pt), p.to_arm(Vector((0.1 * sx, 0.3, -1))), p.to_arm(Vector((0, 1, 0))), curl=0.4)
    _upd()
    return p


def _imps(k, root, level):
    if level == 6:                                   # on the steps cut round the rock, on the camera side
        for seed, i in enumerate((3, 7, 12, 17)):
            t = 0.05 + 0.9 * i / 22
            a = -math.pi / 4 + 0.21 * (i - 10)
            p = GL._surface(t, a, level, 0.14)
            _imp(k, root, p + Vector((0, 0, 0.035)), a, seed=seed)
        return
    h = GL.H[level]
    for seed, (t, a) in enumerate(((0.18, 0.1), (0.18, -1.75), (0.62, -0.2), (0.62, -1.35), (0.97, -0.8), (0.97, 0.45))):
        r = GL._radius(t, level) * 1.08 / math.cos(math.pi / 8)
        d = Vector((math.cos(a), math.sin(a), 0))
        _imp(k, root, d * (r + 0.12) + Vector((0, 0, h * t + 0.04)), a, seed=seed, s=1.05)
        k.box("ledge", (0.4, 0.3, 0.06), d * (r + 0.1) + Vector((0, 0, h * t + 0.01)), "stone_jet",
              rot=(0, 0, a + math.pi / 2), parent=root, bevel=0.01)


def _karakonjul(k, root, c, yaw, seed=0):
    """Karakonjul (Bulgarian folklore): a shaggy, horned night demon with one burning eye, hunched."""
    import numpy as np
    from .. import mhuman as mh
    from .bees import _set_hand
    e = k.empty("karakonjul_pos", c, parent=root)
    e.rotation_euler = (0, 0, yaw - math.pi / 2)
    p = mh.Person(k, e, name=f"karakonjul{seed}", height=1.95, shape=dict(sex="male", muscle=0.8, weight=0.75),
                  skin="c_fur_dark")
    V = p.body.verts
    p._kd()
    dom = np.array([p._dom.get(i, ("", 0))[0] for i in range(len(V))])
    fur = ~np.isin(dom, ["DEF-spine.006"]) | (V[:, 2] > p.body.J("l-eye").z + 0.03)
    p.shell("fur", fur, "c_fur_dark", 0.035, iters=2, cover=True)
    _head_gear(k, p, 0.3, 0.045, M.BONE, "c_fur_dark", curl=0.3)
    eye = (p.J("l-eye") + p.J("r-eye")) / 2 + Vector((0, 0.02, 0.025))
    o = _ball(k, p.g, eye, 0.035, "rune_glow", subdiv=2)
    p.attach(o, "DEF-spine.006")
    p.hide_covered()
    p.finish_skin(1)
    _pose_ready(p)
    B = p.rig.pose.bones
    B["chest"].rotation_quaternion = mh._q_local(B["chest"], Matrix.Rotation(0.35, 3, "X"))
    _upd()
    for sd, sx in _sides(p):
        pt = Vector((sx * 0.4, 0.35, 0.75))
        _set_hand(p, sd, p.to_arm(pt), p.to_arm(Vector((0, 0.6, -1))), p.to_arm(Vector((-sx, 0.3, 0))), curl=0.9)
    _upd()


# -- the turning top -------------------------------------------------------------------------------------
def _top(k, turret, level, rnd):
    GL._AIM.clear()
    G._RIG["glow"] = G._RIG.get("glow", [])
    top = k.empty("top", (0, 0, 0), parent=turret)
    h = GL.H[level]
    mat = GL.ROCK[level]
    k.cylinder("capital", 1.0, 0.24, (0, 0, h - 0.04), mat, segs=11, radius_top=1.1, parent=top, bevel=0.03)
    R = 0.85 if level == 6 else 0.95
    Ro = R + 0.3
    zr = _devil(k, top, level, h, Ro)
    zl = zr
    for _ in range(4):
        dip = GL._dip(zl)
        zl = zr + R * math.cos(dip) + 0.14
    dip = GL._dip(zl)
    t = Vector((0, math.cos(dip), -math.sin(dip)))
    u = Vector((0, math.sin(dip), math.cos(dip)))
    Rm = 0.85 if level == 6 else 0.95
    d = Rm + 0.4
    bench = k.empty("bench", (0, 0, zl), parent=top)
    zb = zr - zl
    head = k.empty("head", (0, 0, 0), parent=bench)
    head["node"] = "elevating"
    head.rotation_euler = (-dip, 0, 0)
    GL._AIM.update(top=top, bench=bench, head=head, crystal=False, zl=zl, d=d)
    sv = SILVER[level]
    k.torus("holder_ring", Ro, 0.075, (0, 0, zr), sv, parent=top, segs=64, tube_segs=10)
    for i in range(16):                              # thorns on the held ring
        a = 2 * math.pi * (i + 0.5) / 16
        dd = Vector((math.cos(a), math.sin(a), 0))
        k.tube("ring_thorn", dd * (Ro + 0.06) + Vector((0, 0, zr)), dd * (Ro + 0.24) + Vector((0, 0, zr + 0.05)), 0.025,
               sv, radius_end=0.003, parent=top, segs=6, bevel=False)
    k.torus("turn_ring", R + 0.17, 0.05, (0, 0, zb), sv, parent=bench, segs=56, tube_segs=8)
    for sx in (-1, 1):
        k.tube("yoke", (sx * (R + 0.15), 0, zb), (sx * (R + 0.15), 0, 0.0), 0.05, sv, parent=bench, segs=10)
        _ball(k, bench, (sx * (R + 0.15), 0, 0), 0.07, sv, subdiv=2)
        k.tube("tilt_pin", (sx * (R + 0.03), 0, 0), (sx * (R + 0.15), 0, 0), 0.035, sv, parent=bench, segs=10)
    tip = GL._ribbed_lens(k, head, R, "glass_clear", sv, 0.075, 6)
    _lens_wheel(k, bench, R, sv)
    if level == 7:
        _hellfire(k, top, h, zr, Ro)
    GL._mirror(k, top, bench, level, R, Rm, d, t, u)
    m = k.empty("muzzle", (0, tip, 0), parent=head)
    m["marker"] = "muzzle"
    GL.set_aim(-math.pi / 2)


def _lens_wheel(k, bench, R, mat):
    """Three spare lenses on a wheel beside the right yoke: it turns a fresh glass in (faster)."""
    c = Vector((R + 0.32, 0, 0.0))
    k.tube("wheel_axle", Vector((R + 0.15, 0, 0)), c, 0.04, mat, parent=bench, segs=10)
    hub = k.empty("lens_wheel", c, parent=bench)
    hub.rotation_euler = (0, math.pi / 2, 0)         # the wheel turns about X, outside the yoke
    k.cylinder("wheel_hub", 0.1, 0.08, (0, 0, -0.04), mat, segs=16, parent=hub)
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.5
        q = Vector((0.5 * math.cos(a), 0.5 * math.sin(a), 0))
        k.tube("wheel_spoke", Vector((0, 0, 0)), q * 0.72, 0.03, mat, parent=hub, segs=8)
        k.torus("spare_rim", 0.24, 0.03, q, mat, parent=hub, segs=28, tube_segs=6)
        k.cylinder("spare_lens", 0.23, 0.05, q - Vector((0, 0, 0.025)), "glass_clear", segs=28, parent=hub,
                   bevel=False)


def _hellfire(k, top, h, zr, Ro):
    """Hellfire condenser on the capital behind the devil: a brazier, a glass column of fire, a bronze
    pipe up into the held ring."""
    b = Vector((-0.62, 0.62, h + 0.2))
    k.cylinder("brazier", 0.32, 0.28, b, "obsidian", segs=16, radius_top=0.42, parent=top)
    k.cylinder("brazier_coals", 0.38, 0.05, b + Vector((0, 0, 0.26)), "ember", segs=16, parent=top, bevel=False)
    for i in range(4):
        a = math.pi / 4 + math.pi / 2 * i
        k.tube("brazier_leg", b + Vector((0.3 * math.cos(a), 0.3 * math.sin(a), 0.05)),
               b + Vector((0.42 * math.cos(a), 0.42 * math.sin(a), -0.15)), 0.03, "gold_trim", parent=top, segs=6)
    c = b + Vector((0, 0, 0.32))
    k.cylinder("fire_glass", 0.2, 0.9, c, "glass_clear", segs=20, parent=top, bevel=False)
    k.cylinder("fire_core", 0.12, 0.85, c + Vector((0, 0, 0.02)), "rune_glow", segs=12, parent=top, bevel=False)
    k.cylinder("fire_cap", 0.24, 0.08, c + Vector((0, 0, 0.9)), "gold_trim", segs=20, parent=top)
    a = math.atan2(b.y, b.x)
    end = Vector((Ro * math.cos(a), Ro * math.sin(a), zr))
    k.hose("fire_pipe", [c + Vector((0, 0, 0.98)), c + Vector((0, 0, 1.25)), end - Vector((0, 0, 0.08))], 0.05,
           "gold_trim", parent=top)


# -- ammo and the ground -----------------------------------------------------------------------------
def _ammo(k, root, level):
    p = Vector((1.85, -1.55, 0.0))
    k.box("case", (0.8, 0.55, 0.22), p + Vector((0, 0, 0.11)), "stone_jet", parent=root, bevel=0.015)
    k.box("case_cloth", (0.72, 0.47, 0.03), p + Vector((0, 0, 0.215)), "cloth_oxblood", parent=root, bevel=False)
    for i in range(3):                               # spare lenses standing in the case
        q = p + Vector((-0.24 + 0.24 * i, 0, 0.45))
        k.cylinder("spare", 0.2, 0.05, q, "glass_clear", segs=28, rot=(math.pi / 2, 0, 0), parent=root, bevel=False)
        k.torus("spare_rim", 0.21, 0.025, q + Vector((0, 0.025, 0)), SILVER[level], rot=(math.pi / 2, 0, 0),
                parent=root, segs=28, tube_segs=6)
    for sx in (-1, 1):                               # horned posts
        _horn(k, root, p + Vector((sx * 0.42, 0, 0.2)), sx, 0.45, 0.05, M.BONE if level == 7 else "black_gloss",
              curl=0.4)


def _skull(k, root, c, yaw, s):
    """A horned (goat-like) skull half sunk in the soil: cranium, long snout, orbits, horn cores."""
    e = k.empty("horned_skull", c, parent=root)
    e.rotation_euler = (0.25, 0, yaw)
    M._sweep(k, e, [Vector((0, -0.12, 0.05)), Vector((0, 0.0, 0.1)), Vector((0, 0.14, 0.08)), Vector((0, 0.3, 0.02))],
             [0.08 * s / 0.25, 0.1 * s / 0.25, 0.07 * s / 0.25, 0.035 * s / 0.25], M.BONE, n=12, name="skull")
    for sx in (-1, 1):
        _ball(k, e, (sx * 0.06 * s / 0.25, 0.05, 0.13 * s / 0.25), 0.025 * s / 0.25, "black_gloss", subdiv=1)
        _horn(k, e, (sx * 0.04 * s / 0.25, -0.05, 0.16 * s / 0.25), sx, 0.3 * s / 0.25, 0.03 * s / 0.25, M.BONE,
              curl=-0.5)
    M._mound(k, root, c + Vector((0, 0, 0)), 0.18 * s / 0.25, 0.05 * s / 0.25)


def _skulls(k, root, level):
    s = 0.25 if level == 6 else 0.45
    for x, y, yaw in ((2.8, -0.6, 0.4), (-2.9, -0.3, 2.0), (0.3, 2.9, -0.8), (-1.6, 2.6, 1.2), (2.4, 1.9, 3.0)):
        _skull(k, root, Vector((x, y, 0.0)), yaw, s)
