"""The winged horse for the tarkan gun's levels 6 and 7 (legend: the Madara rider's horse, given
wings; SOP 7a). The horse stands on the turret facing +Y, charging: neck reached forward, head
down, ears pinned back, the left foreleg raised; the gun rides over its back on a saddle mount,
the wings rise on both sides of it.

- `horse_flesh` (6): a polished silver horse with a black mane and tail, black hooves, glossy
  black feathered wings with silver quills.
- `horse_skeleton` (7): a horse's skeleton laid out on the same joints (skull and jaw, seven
  neck vertebrae, eighteen thoracic with the tall withers spines, eighteen pairs of ribs on a keeled
  sternum, six lumbar, the sacrum and tail; scapula, humerus, radius and ulna, carpus, cannon,
  pastern, coffin bone; pelvis, femur, tibia, the hock with its point, cannon, pastern), the wings'
  bones (humerus, radius and ulna, carpometacarpus, digits) with ghost feathers.
- `horse_skull` on its own (ground bones).

Points are in the parent's space, metres; z = 0 is the deck the horse stands on.
"""
import math

from mathutils import Vector

from .giant import ellipsoid, shaft, vertebra, frame
from .harpoon import _sweep, _curve3
from .trebuchet import _ball

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
POLL = Vector((0, 1.2, 1.52))
NOSE = Vector((0, 1.55, 1.02))
NECK_SPINE = [Vector(p) for p in ((0, 1.16, 1.46), (0, 1.04, 1.38), (0, 0.92, 1.31), (0, 0.8, 1.26), (0, 0.68, 1.23),
                                  (0, 0.56, 1.21), (0, 0.46, 1.22))]
BACK_SPINE = [Vector((0, 0.42 - i * 0.045, 1.23 + 0.01 * math.sin(math.pi * i / 17))) for i in range(18)]
LOIN = [Vector((0, -0.4 - i * 0.045, 1.25 + 0.006 * i)) for i in range(6)]
SACRUM = [Vector((0, -0.67, 1.29)), Vector((0, -0.85, 1.25))]
TAIL = [Vector(p) for p in ((0, -0.88, 1.23), (0, -0.98, 1.12), (0, -1.03, 0.95), (0, -1.05, 0.75))]


def legs(sx):
    """Joints of one side's legs: fore (shoulder joint, elbow, carpus, fetlock, pastern, hoof)
    and hind (hip, stifle, hock, fetlock, pastern, hoof). The left foreleg (sx -1) is raised."""
    def P(x, y, z):
        return Vector((sx * x, y, z))
    if sx > 0:
        fore = [P(0.19, 0.62, 1.02), P(0.17, 0.5, 0.77), P(0.16, 0.55, 0.42), P(0.16, 0.57, 0.14), P(0.16, 0.61, 0.06),
                P(0.16, 0.64, 0.0)]
        hind = [P(0.2, -0.72, 1.02), P(0.22, -0.42, 0.82), P(0.18, -0.78, 0.5), P(0.17, -0.72, 0.14),
                P(0.17, -0.7, 0.06), P(0.17, -0.68, 0.0)]
    else:
        fore = [P(0.19, 0.62, 1.02), P(0.17, 0.52, 0.8), P(0.17, 0.8, 0.6), P(0.17, 0.72, 0.34), P(0.17, 0.76, 0.27),
                P(0.17, 0.8, 0.21)]
        hind = [P(0.2, -0.72, 1.02), P(0.22, -0.48, 0.8), P(0.18, -0.86, 0.5), P(0.17, -0.86, 0.14),
                P(0.17, -0.85, 0.06), P(0.17, -0.84, 0.0)]
    return fore, hind


def wing_joints(sx):
    """Root, elbow, wrist, tip of one wing, raised up and out beside the gun."""
    def P(x, y, z):
        return Vector((sx * x, y, z))
    W0 = P(0.2, 0.35, 1.45)
    f = 0.8                                               # wing size (the horse is drawn bigger)
    return W0, W0 + (P(0.66, 0.12, 1.88) - W0) * f, W0 + (P(1.18, 0.24, 2.2) - W0) * f, \
        W0 + (P(1.7, -0.04, 2.45) - W0) * f


# ---------------------------------------------------------------------------------------------
# feathers
def _feather(k, parent, base, d, L, w, mat, quill, n):
    d = Vector(d).normalized()
    n = Vector(n).normalized()
    wa = d.cross(n).normalized()
    ellipsoid(k, parent, base + d * L * 0.5, (wa, d, n), (w, L * 0.5, 0.007), mat, "feather", subdiv=2)
    if quill:
        k.tube("rachis", base, base + d * L * 0.92, 0.006, quill, radius_end=0.002, parent=parent, segs=5,
               bevel=False)


def wing_feathers(k, parent, sx, mat, quill, scale=0.85):
    """Primaries off the hand, secondaries and tertials off the forearm and arm, a row of coverts
    over their bases."""
    W0, WE, WW, WT = wing_joints(sx)
    lead = (WT - W0).normalized()
    back = Vector((0, -1, -0.3)).normalized()
    nrm = lead.cross(back).normalized()
    if nrm.z < 0:
        nrm = -nrm
    for i in range(10):                                   # primaries fan from back toward the tip
        f = i / 9
        b = WW.lerp(WT, f)
        d = back.lerp((WT - WW).normalized(), f ** 1.4 * 0.85)
        _feather(k, parent, b, d, (0.72 + 0.28 * f) * scale, 0.065 * scale, mat, quill, nrm)
    for i in range(12):                                   # secondaries along the forearm
        b = WE.lerp(WW, i / 11)
        _feather(k, parent, b, back + lead * 0.15, 0.6 * scale, 0.065 * scale, mat, quill, nrm)
    for i in range(5):                                    # tertials along the arm
        b = W0.lerp(WE, 0.3 + 0.7 * i / 4)
        _feather(k, parent, b, back, (0.38 + 0.08 * i) * scale, 0.06 * scale, mat, quill, nrm)
    for seg in ((W0, WE, 6), (WE, WW, 8), (WW, WT, 6)):  # coverts
        for i in range(seg[2]):
            b = seg[0].lerp(seg[1], (i + 0.5) / seg[2]) + nrm * 0.02
            _feather(k, parent, b, back + lead * 0.25, 0.28 * scale, 0.055 * scale, mat, None, nrm)


# ---------------------------------------------------------------------------------------------
# level 6: the living silver horse
def horse_flesh(k, p, body="silver", hair="hair", hoof="black_gloss", wing="black_gloss", quill="silver"):
    torso = [(0.76, 1.0, 0.15, 0.2), (0.62, 1.06, 0.23, 0.35), (0.4, 1.1, 0.27, 0.4), (0.12, 1.04, 0.29, 0.34),
             (-0.2, 1.04, 0.29, 0.33), (-0.5, 1.08, 0.27, 0.32), (-0.75, 1.1, 0.22, 0.27), (-0.92, 1.12, 0.1, 0.13)]
    _sweep(k, p, [Vector((0, y, z)) for y, z, w, h in torso], [h for *_, h in torso], body,
           [(w / h, 1.0) for y, z, w, h in torso], None, n=24, name="torso")
    neck = [(0.5, 1.22, 0.19, 0.3), (0.72, 1.32, 0.17, 0.26), (0.92, 1.4, 0.14, 0.2), (1.1, 1.48, 0.11, 0.15),
            (1.2, 1.52, 0.1, 0.13)]
    _sweep(k, p, [Vector((0, y, z)) for y, z, w, h in neck], [h for *_, h in neck], body,
           [(w / h, 1.0) for y, z, w, h in neck], None, n=20, name="neck")
    head = [(1.18, 1.55, 0.1, 0.12), (1.25, 1.45, 0.12, 0.15), (1.33, 1.33, 0.09, 0.11), (1.42, 1.2, 0.072, 0.09),
            (1.5, 1.09, 0.066, 0.08), (1.55, 1.02, 0.05, 0.055)]
    _sweep(k, p, [Vector((0, y, z)) for y, z, w, h in head], [h for *_, h in head], body,
           [(w / h, 1.0) for y, z, w, h in head], None, n=20, name="head")
    for sx in (-1, 1):
        ellipsoid(k, p, (sx * 0.065, 1.24, 1.43), (X, Y, Z), (0.06, 0.09, 0.1), body, "jowl")
        ellipsoid(k, p, (sx * 0.2, 0.5, 1.02), (X, Y, Z), (0.1, 0.2, 0.3), body, "shoulder")
        ellipsoid(k, p, (sx * 0.2, -0.62, 1.02), (X, Y, Z), (0.11, 0.27, 0.3), body, "haunch")
        e = Vector((sx * 0.105, 1.26, 1.53))             # eye, ear pinned back, nostril
        ellipsoid(k, p, e, (X, Y, Z), (0.03, 0.035, 0.028), "black_gloss", "eye", subdiv=2)
        k.tube("ear", (sx * 0.05, 1.17, 1.62), (sx * 0.08, 1.02, 1.7), 0.035, body, radius_end=0.006, parent=p, segs=10)
        ellipsoid(k, p, (sx * 0.035, 1.555, 1.05), (X, Y, Z), (0.018, 0.02, 0.028), "bore", "nostril", subdiv=2)
        k.tube("bridle_cheek", (sx * 0.1, 1.2, 1.56), (sx * 0.075, 1.5, 1.08), 0.012, "black_gloss", parent=p, segs=6,
               bevel=False)
        fore, hind = legs(sx)
        _sweep(k, p, [fore[0] + Vector((0, -0.05, 0.05)), fore[1], fore[1].lerp(fore[2], 0.5), fore[2]],
               [0.12, 0.11, 0.075, 0.055], body, None, None, n=14, name="forearm")
        _sweep(k, p, fore[2:5], [0.055, 0.045, 0.05], body, None, None, n=12, name="cannon")
        _hoof(k, p, fore[4], fore[5], hoof)
        _sweep(k, p, [hind[0] + Vector((0, 0.05, 0.1)), hind[1], hind[1].lerp(hind[2], 0.5), hind[2]],
               [0.15, 0.12, 0.08, 0.06], body, None, None, n=14, name="gaskin")
        _sweep(k, p, hind[2:5], [0.06, 0.045, 0.05], body, None, None, n=12, name="cannon")
        _hoof(k, p, hind[4], hind[5], hoof)
        W0, WE, WW, WT = wing_joints(sx)
        _sweep(k, p, [W0, WE, WW, WT], [0.09, 0.06, 0.045, 0.015], body, None, None, n=12, name="wing_arm")
        wing_feathers(k, p, sx, wing, quill)
    for i in range(16):                                   # the mane falls to the right in locks
        f = i / 15
        b = Vector((0, 1.17, 1.62)).lerp(Vector((0, 0.42, 1.52)), f) + Vector((0, 0, 0.06 * math.sin(math.pi * f)))
        ellipsoid(k, p, b + Vector((0.05, -0.02, 0.0)), (Vector((0.4, 0, 1)).normalized(), Y, Vector((1, 0, -0.4)).normalized()),
                  (0.11, 0.045, 0.018), hair, "mane", subdiv=2)
    k.tube("forelock", (0, 1.2, 1.6), (0, 1.3, 1.52), 0.03, hair, radius_end=0.01, parent=p, segs=8)
    tail = _curve3([tuple(q) for q in ((0, -0.9, 1.2), (0, -1.02, 1.05), (0, -1.12, 0.8), (0.03, -1.12, 0.5))], 10)
    m = len(tail)
    _sweep(k, p, tail, [0.05 + 0.07 * math.sin(math.pi * min(1.0, 1.3 * i / (m - 1))) ** 0.7 for i in range(m)],
           hair, None, None, n=12, name="tail")


def _hoof(k, p, pastern, toe, mat):
    if toe.z < 0.02:                                      # planted
        k.cylinder("hoof", 0.07, 0.09, toe, mat, segs=16, radius_top=0.055, parent=p)
    else:                                                 # the raised foreleg: the sole shows
        k.tube("hoof", pastern, pastern + (toe - pastern) * 1.4, 0.065, mat, radius_end=0.055, parent=p, segs=16)


# ---------------------------------------------------------------------------------------------
# skull (both the machine's skeleton and the ground bones)
def horse_skull(k, p, O, a, d, sd, s, mat, eye=None, teeth="ivory"):
    """A horse's skull from the poll O along a (toward the incisors), d its dorsal side, sd to its
    left/right; s scale (1 = 0.6 m skull). The long face, the orbits closed by the postorbital bar
    high at the back, the facial crest, the deep jaw with its wide ramus, cheek teeth and incisors."""
    a, d, sd = Vector(a).normalized(), Vector(d).normalized(), Vector(sd).normalized()

    def P(u, v, w):
        return O + (a * u + d * v + sd * w) * s
    ax = (sd, a, d)
    ellipsoid(k, p, P(0.07, 0.0, 0), ax, (0.1 * s, 0.11 * s, 0.09 * s), mat, "cranium")
    ellipsoid(k, p, P(-0.02, 0.02, 0), ax, (0.06 * s, 0.04 * s, 0.07 * s), mat, "occipital", subdiv=2)
    face = [(0.12, 0.0, 0.1, 0.09), (0.22, -0.01, 0.11, 0.1), (0.32, -0.025, 0.08, 0.085), (0.44, -0.035, 0.058, 0.06),
            (0.54, -0.04, 0.045, 0.04), (0.58, -0.05, 0.035, 0.03)]
    _sweep(k, p, [P(u, v, 0) for u, v, *_ in face], [h * s for *_, h in face], mat,
           [(w / h, 1.0) for u, v, w, h in face], None, n=16, name="face")
    for sg in (-1, 1):
        o = P(0.19, 0.0, sg * 0.105)
        ellipsoid(k, p, o, ax, (0.035 * s, 0.045 * s, 0.04 * s), "bore", "orbit", subdiv=2)
        _sweep(k, p, [P(0.14, 0.03, sg * 0.1), P(0.19, 0.055, sg * 0.125), P(0.24, 0.02, sg * 0.115),
                      P(0.22, -0.035, sg * 0.11), P(0.16, -0.03, sg * 0.105)], [0.012 * s] * 5, mat, None, None, n=8,
               name="orbital_rim")
        if eye:
            _ball(k, p, P(0.19, 0.0, sg * 0.11), 0.018 * s, eye, subdiv=2)
        _sweep(k, p, [P(0.22, -0.05, sg * 0.11), P(0.34, -0.06, sg * 0.085)], [0.014 * s, 0.01 * s], mat, None, None,
               n=8, name="facial_crest")
        _sweep(k, p, [P(0.1, -0.06, sg * 0.085), P(0.13, -0.2, sg * 0.08), P(0.22, -0.24, sg * 0.07),
                      P(0.36, -0.17, sg * 0.05), P(0.5, -0.11, sg * 0.03), P(0.57, -0.09, sg * 0.018)],
               [0.03 * s, 0.045 * s, 0.035 * s, 0.03 * s, 0.024 * s, 0.02 * s], mat, [(0.5, 1.7)] * 6, None, n=10,
               name="mandible")
        for i in range(6):                                # cheek teeth, upper and lower
            u = 0.24 + 0.028 * i
            k.box("cheek_tooth", (0.02 * s, 0.026 * s, 0.03 * s), P(u, -0.085, sg * 0.06), teeth, parent=p,
                  bevel=False)
    for i in range(6):                                    # incisors, upper and lower
        w = -0.025 + 0.01 * i
        k.tube("incisor", P(0.575, -0.05, w), P(0.6, -0.075, w), 0.007 * s, teeth, parent=p, segs=6, bevel=False)
        k.tube("incisor", P(0.575, -0.1, w), P(0.6, -0.08, w), 0.007 * s, teeth, parent=p, segs=6, bevel=False)


# ---------------------------------------------------------------------------------------------
# level 7: the skeleton
def horse_skeleton(k, p, mat, eye=None, soul=None, veil=None, quill=None):
    a = (NOSE - POLL).normalized()
    d = X.cross(a).normalized()
    horse_skull(k, p, POLL - a * 0.04, a, d, X, 1.0, mat, eye)
    for i, c in enumerate(NECK_SPINE):                    # atlas to C7
        nxt = NECK_SPINE[i + 1] if i + 1 < len(NECK_SPINE) else BACK_SPINE[0]
        vertebra(k, p, c, (c - nxt).normalized(), Z, 0.075, mat, process=0.4)
    for i, c in enumerate(BACK_SPINE):                    # thoracic: the withers' tall spines
        vertebra(k, p, c, Y, Z, 0.06, mat, process=0.3)
        hgt = 0.08 + 0.24 * math.exp(-((i - 4.5) / 4.0) ** 2)
        k.tube("spinous_process", c + Z * 0.03, c + Z * hgt - Y * 0.04 * (1 if i < 14 else -0.3), 0.016,
               mat, radius_end=0.01, parent=p, segs=6, bevel=False)
    for c in LOIN:
        vertebra(k, p, c, Y, Z, 0.065, mat, process=1.0)
        for sg in (-1, 1):
            k.tube("lumbar_transverse", c, c + Vector((sg * 0.12, 0, 0.01)), 0.014, mat, radius_end=0.008, parent=p,
                   segs=6, bevel=False)
    shaft(k, p, SACRUM[0], SACRUM[1], [0.05, 0.045, 0.035, 0.025], mat, "sacrum", flats=[(1.8, 0.7)] * 4)
    tail = _curve3([tuple(q) for q in TAIL], 12)
    for i, c in enumerate(tail):
        ellipsoid(k, p, c, (X, Y, Z), (0.022 * (1 - i / 16),) * 3, mat, "caudal", subdiv=2)
    shaft(k, p, (0, 0.66, 0.9), (0, 0.05, 0.66), [0.05, 0.045, 0.04, 0.035, 0.03], mat, "sternum",
          flats=[(0.5, 1.6)] * 5)
    for i, c in enumerate(BACK_SPINE):                    # eighteen pairs of ribs
        w = 0.17 + 0.12 * math.sin(math.pi / 2 * min(1.0, (i + 2) / 11))
        zb = 0.72 + 0.12 * max(0, i - 8) / 9
        rake = -0.1 - 0.005 * i
        reach = math.pi if i < 8 else math.pi * (0.9 - 0.02 * (i - 8))
        for sg in (-1, 1):
            pts = []
            for j in range(13):
                t = reach * j / 12
                pts.append(Vector((sg * w * math.sin(t) ** 0.8, c.y + rake * (1 - math.cos(t)) / 2,
                                   c.z - (c.z - zb) * (1 - math.cos(t)) / 2)))
            if i < 8:
                pts[-1] = pts[-1].lerp(Vector((0, pts[-1].y, pts[-1].z)), 0.7)
            _sweep(k, p, pts, [0.018] * 12 + [0.012], mat, [(0.6, 1.5)] * 13, None, n=8, name="rib")
    if soul:
        s_ = _ball(k, p, Vector((0, 0.1, 1.0)), 0.2, soul, subdiv=3)
        s_.scale = (1.0, 1.4, 1.0)
    for sx in (-1, 1):
        fore, hind = legs(sx)
        sh, el, ca, fe, pa, ho = fore
        # scapula: a flat blade from the withers down to the shoulder joint, with its spine
        top = Vector((sx * 0.15, 0.32, 1.42))
        ellipsoid(k, p, top.lerp(sh, 0.5), (Vector((sx, 0, 0.25)).normalized(), (sh - top).normalized(),
                  Vector((0, 1, 0.3)).normalized()), (0.012, 0.22, 0.09), mat, "scapula", subdiv=3)
        shaft(k, p, top + Vector((sx * 0.015, 0, 0)), sh + Vector((sx * 0.02, 0, 0.05)), [0.012, 0.02, 0.016], mat,
              "scapular_spine", n=6)
        ellipsoid(k, p, sh, (X, Y, Z), (0.05, 0.055, 0.05), mat, "humeral_head", subdiv=2)
        shaft(k, p, sh, el, [0.045, 0.034, 0.032, 0.036, 0.045], mat, "humerus")
        shaft(k, p, el, ca, [0.04, 0.032, 0.028, 0.03, 0.04], mat, "radius")
        shaft(k, p, el + Vector((0, -0.04, 0.0)), el.lerp(ca, 0.45) + Vector((0, -0.02, 0)), [0.02, 0.012, 0.005],
              mat, "ulna", n=6)
        k.tube("olecranon", el, el + Vector((0, -0.07, 0.09)), 0.028, mat, radius_end=0.018, parent=p, segs=8)
        ellipsoid(k, p, ca, (X, Y, Z), (0.045, 0.045, 0.04), mat, "carpus", subdiv=2)
        shaft(k, p, ca, fe, [0.03, 0.024, 0.022, 0.024, 0.032], mat, "cannon")
        ellipsoid(k, p, fe, (X, Y, Z), (0.035, 0.035, 0.032), mat, "fetlock", subdiv=2)
        shaft(k, p, fe, pa, [0.026, 0.022, 0.026], mat, "pastern", n=8)
        _hoof(k, p, pa, ho, mat)
        hip, st, hk, hfe, hpa, hho = hind
        ellipsoid(k, p, hip, (X, Y, Z), (0.05, 0.05, 0.05), mat, "femoral_head", subdiv=2)
        shaft(k, p, hip, st, [0.05, 0.036, 0.034, 0.038, 0.05], mat, "femur")
        ellipsoid(k, p, st + Vector((0, 0.04, 0.01)), (X, Y, Z), (0.03, 0.025, 0.035), mat, "patella", subdiv=2)
        shaft(k, p, st, hk, [0.045, 0.034, 0.03, 0.032, 0.04], mat, "tibia")
        k.tube("calcaneus", hk, hk + Vector((0, -0.08, 0.08)), 0.03, mat, radius_end=0.022, parent=p, segs=8)
        ellipsoid(k, p, hk, (X, Y, Z), (0.045, 0.05, 0.05), mat, "hock", subdiv=2)
        shaft(k, p, hk, hfe, [0.03, 0.024, 0.022, 0.024, 0.032], mat, "cannon")
        ellipsoid(k, p, hfe, (X, Y, Z), (0.035, 0.035, 0.032), mat, "fetlock", subdiv=2)
        shaft(k, p, hfe, hpa, [0.026, 0.022, 0.026], mat, "pastern", n=8)
        _hoof(k, p, hpa, hho, mat)
        # pelvis: ilium from the sacrum out to the point of the hip, ischium back to the seat bone
        cox = Vector((sx * 0.27, -0.55, 1.2))
        isc = Vector((sx * 0.11, -0.95, 1.1))
        _sweep(k, p, [SACRUM[0] + Vector((sx * 0.03, 0, 0)), cox], [0.03, 0.045], mat, [(1.0, 0.45)] * 2, None, n=10,
               name="ilium")
        _sweep(k, p, [cox, hip, isc], [0.04, 0.045, 0.035], mat, [(0.7, 1.2)] * 3, None, n=10, name="ilium_shaft")
        _sweep(k, p, [isc, Vector((0, -0.85, 1.02)), hip], [0.03, 0.025, 0.03], mat, None, None, n=8, name="pubis")
        # wing bones and ghost feathers
        W0, WE, WW, WT = wing_joints(sx)
        shaft(k, p, W0, WE, [0.045, 0.032, 0.03, 0.034, 0.042], mat, "wing_humerus")
        shaft(k, p, WE, WW, [0.03, 0.022, 0.02, 0.022, 0.028], mat, "wing_ulna", bow=Vector((0, -0.03, 0)))
        shaft(k, p, WE, WW, [0.02, 0.015, 0.014, 0.016, 0.02], mat, "wing_radius", bow=Vector((0, 0.02, 0.02)))
        mc = WW.lerp(WT, 0.5)
        shaft(k, p, WW, mc, [0.028, 0.02, 0.02, 0.026], mat, "carpometacarpus", n=10)
        shaft(k, p, mc, WT, [0.02, 0.014, 0.01, 0.006], mat, "wing_digit", n=8)
        k.tube("alula", WW, WW + (WT - WW).normalized() * 0.12 + Vector((0, 0.06, 0)), 0.012, mat, radius_end=0.004,
               parent=p, segs=6, bevel=False)
        if veil:
            wing_feathers(k, p, sx, veil, quill)
