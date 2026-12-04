"""Shared parts for the mythic levels 6 and 7 of the ground guns (SOP 7a), art thread A:
самострел (ballista), ZIS-3, гаубица, скорпион, заднопер.

Level 6: jet-black stone (`stone_jet`) and silver, the legend's creature alive; rings of silver
thorns, a turntable of silver scales, small skeletons half-buried round the site.
Level 7: the same legend at its greatest, in silver bone (`silver_satin`) and soul light
(`soul_core` behind `glass_clear`); a great vertebra as the turntable, great ribs out of the
ground, bigger skeletons round the site.

Skeleton builders here follow real anatomy (SOP 7a rule 3): a mammal on its side (`mammal`:
skull with orbit and nasal opening, separate mandible, 7 cervicals, thoracic vertebrae with
neural spines and paired ribs joined to a segmented sternum, lumbar, sacrum and pelvis, tail,
scapula-humerus-radius/ulna-carpus-metacarpus-phalanges, femur-tibia-tarsus-metatarsus-
phalanges) and a bird (`bird`: skull with beak, long S-necked column, ribs with uncinate
processes, keeled sternum (flat in ratites), furcula and coracoids, synsacrum, pygostyle,
humerus-radius/ulna-carpometacarpus-digits, femur-tibiotarsus-tarsometatarsus-four toes).

User 2026-12-01: level 7 keeps level 6's bases, platforms and ammo stands (they read better), and
must look shinier and dearer than 6: remap7() turns bone into polished platinum, silver into gold
and iron into obsidian; the jet stone stays.
"""
import math

from mathutils import Vector

from .harpoon import _ball, _bone, _chain, _rope, _sweep  # noqa: F401  (shared with the harpoon)
from .trebuchet import ground_spot

BONE = "silver_satin"
SIL = "silver"
JET = "stone_jet"
# level VII (user 2026-12-01): dearer and shinier than VI, never duller. VI's jet bases and stands stay;
# bone becomes mirror-polished platinum, silver fittings gold, iron obsidian; see remap7()
PLAT = "a7_platinum"
OBS = "obsidian"
GOLD = "gold_trim"
BONE7 = PLAT
REMAP7 = {"silver_satin": PLAT, "silver": GOLD, "iron_black": OBS}


def remap7(root, extra=None):
    """Level VII: bone (silver_satin) -> polished platinum, silver -> gold, iron -> obsidian on every
    mesh under root (jet, glass, souls and lacquered black stay)."""
    from .. import materials
    table = dict(REMAP7, **(extra or {}))
    cache = {}
    stack = [root]
    while stack:
        o = stack.pop()
        stack.extend(o.children)
        if o.type != "MESH":
            continue
        for i, mt in enumerate(o.data.materials):
            if mt is None:
                continue
            key = mt.name.split("__")[0]
            if key in table:
                if table[key] not in cache:
                    cache[table[key]] = materials.get(table[key], "photoreal")
                o.data.materials[i] = cache[table[key]]


def V(*a):
    return Vector(a if len(a) == 3 else a[0])


# -- stone, thorns, scales, vertebra -------------------------------------------------------------
def thorns(k, parent, c, r, z, n=16, L=0.22, mat=SIL, droop=0.05, phase=0.0, skip=None, rb=0.045):
    """A ring of silver thorns on bosses round a vertical axis at c, radius r, height z."""
    c = V(c)
    for j in range(n):
        a = 2 * math.pi * (j + phase) / n
        if skip and skip(a):
            continue
        nv = Vector((math.cos(a), math.sin(a), 0))
        base = c + nv * r + Vector((0, 0, z))
        k.tube("spike_boss", base - nv * 0.02, base + nv * 0.03, rb * 1.4, mat, radius_end=rb * 1.1, parent=parent,
               segs=10, bevel=False)
        k.tube("thorn", base + nv * 0.025, base + nv * L - Vector((0, 0, droop)), rb, mat, radius_end=0.0,
               parent=parent, segs=8, bevel=False)


def scale_ring(k, parent, z, r, n=28, size=0.07, mat=SIL):
    """A turntable rim of overlapping silver scales."""
    for j in range(n):
        b = 2 * math.pi * j / n
        sc = _ball(k, parent, (r * math.cos(b), r * math.sin(b), z), size, mat, subdiv=1)
        sc.scale = (1.0, 0.75, 0.3)
        sc.rotation_euler = (0.25, 0, b + math.pi / 2)


def vertebra_disc(k, parent, z, r, h=0.1, mat=BONE, knuckles=10):
    """A great vertebra as a turntable: the centrum (a waisted disc) with knuckles round the rim."""
    k.cylinder("vert_disc", r, h * 0.5, (0, 0, z), mat, segs=40, radius_top=r * 0.9, parent=parent)
    k.cylinder("vert_disc_top", r * 0.9, h * 0.5, (0, 0, z + h * 0.5), mat, segs=40, radius_top=r * 0.96, parent=parent)
    for j in range(knuckles):
        b = 2 * math.pi * j / knuckles + 0.3
        _ball(k, parent, ((r + 0.01) * math.cos(b), (r + 0.01) * math.sin(b), z + h * 0.5), h * 0.55, mat, subdiv=1)


def jet_plinth(k, parent, r0, r1, h, sides=10, mat=JET, z0=0.0):
    """A plinth of jet stone: a faceted frustum with a chamfered top."""
    k.cylinder("jet_plinth", r0, h, (0, 0, z0), mat, segs=sides, radius_top=r1, parent=parent, bevel=0.02)
    k.cylinder("jet_cap", r1, 0.05, (0, 0, z0 + h), mat, segs=sides, radius_top=r1 - 0.06, parent=parent, bevel=0.01)


def great_ribs(k, parent, r, n=8, h=2.2, lean=0.9, avoid=None, mat=BONE, rr=0.075, seed=0):
    """L7: great ribs rising out of the ground round the site and curving inward over it (the
    'building is a skeleton' rule for ground guns): each rib a real rib's flat, bowed blade, its
    head sunk in the soil."""
    for j in range(n):
        a = 2 * math.pi * (j + 0.5) / n + seed
        if avoid and avoid(a):
            continue
        nv = Vector((math.cos(a), math.sin(a), 0))
        tg = Vector((-nv.y, nv.x, 0))
        pts = []
        for i in range(9):
            t = i / 8
            rad = r - lean * t ** 1.6
            pts.append(nv * rad + tg * 0.15 * math.sin(math.pi * t) + Vector((0, 0, -0.15 + h * math.sin(t * math.pi * 0.5))))
        _sweep(k, parent, pts, [rr * (1.0 - 0.55 * i / 8) for i in range(9)], mat,
               flats=[(1.0, 0.55)] * 9, n=10, name="great_rib")
        _ball(k, parent, pts[0] + Vector((0, 0, 0.12)), rr * 1.6, "dirt_fill", subdiv=2).scale = (1.4, 1.4, 0.5)


def condenser(k, t, b, hgt=0.9, r=0.11, pipe=None, mat=SIL):
    """L7 soul condenser: a glass column of souls in a copper coil, bellows at its foot, a copper pipe
    from its crown along the points `pipe` (into the breech or the string)."""
    b = V(b)
    k.cylinder("cond_foot", r * 1.7, 0.09, b, mat, segs=24, radius_top=r * 1.35, parent=t)
    k.cylinder("cond_glass", r, hgt, b + Vector((0, 0, 0.09)), "glass_clear", segs=24, parent=t)
    k.cylinder("cond_souls", r * 0.62, hgt - 0.05, b + Vector((0, 0, 0.11)), "soul_core", segs=16, parent=t)
    turns = 5
    coil = [b + Vector((r * 1.2 * math.cos(u), r * 1.2 * math.sin(u), 0.18 + (hgt - 0.22) * u / (2 * math.pi * turns)))
            for u in [2 * math.pi * turns * i / 100 for i in range(101)]]
    _rope(k, t, coil, 0.01, "copper", "coil")
    for z in (0.11, hgt * 0.55, hgt + 0.09):
        k.torus("cond_hoop", r * 1.08, 0.014, b + Vector((0, 0, z)), mat, parent=t, segs=24, tube_segs=5)
    k.cylinder("cond_crown", r * 1.35, 0.1, b + Vector((0, 0, hgt + 0.09)), mat, segs=24, radius_top=r * 0.4, parent=t)
    _ball(k, t, b + Vector((0, 0, hgt + 0.23)), r * 0.42, "soul_smoke", subdiv=2)
    bel = b + Vector((r * 2.6, 0.0, 0.0))
    k.box("bellows", (0.16, 0.22, 0.1), bel + Vector((0, 0, 0.05)), "leather", parent=t, bevel=0.018)
    k.box("bellows_board", (0.18, 0.24, 0.02), bel + Vector((0, 0, 0.11)), "timber_varnish", parent=t, rot=(0.15, 0, 0),
          bevel=0.004)
    k.tube("bellows_pipe", bel + Vector((-0.08, 0, 0.05)), b + Vector((r * 1.2, 0, 0.05)), 0.02, "copper", parent=t,
           segs=8, bevel=False)
    if pipe:
        top = b + Vector((0, 0, hgt + 0.2))
        _rope(k, t, [top] + [V(p) for p in pipe], 0.016, "copper", "soul_pipe")


def at_ground(r, turn):
    q = ground_spot(r, turn)
    return Vector((q.x, q.y, 0))


def mound(k, root, p, r, h=0.06):
    m = _ball(k, root, (p.x, p.y, 0.0), r, "dirt_fill", subdiv=2)
    m.scale = (1.0, 0.8, h / r)
    return m


# -- a bird's skeleton ----------------------------------------------------------------------------
BIRDS = {
    # L: skull tip to pygostyle (m, as drawn); proportions are shares of L
    "goose": dict(skull=0.14, beak=0.5, beak_h=0.32, neck=0.36, nneck=16, trunk=0.36, wing=0.95, leg=0.42, keel=0.5,
                  hook=0.0, flat=False),
    "moa": dict(skull=0.07, beak=0.45, beak_h=0.45, neck=0.42, nneck=18, trunk=0.42, wing=0.0, leg=1.15, keel=0.0,
                hook=0.0, flat=True),
    "eagle": dict(skull=0.17, beak=0.48, beak_h=0.62, neck=0.22, nneck=14, trunk=0.44, wing=1.6, leg=0.62, keel=0.55,
                  hook=1.0, flat=False),
}


def bird(k, root, c, ang, L, kind="goose", mat=BONE, sink=0.4, pose=0.0):
    """A bird's skeleton lying on its side on the ground, half sunk. d = toward the head, n = toward
    the back (dorsal), z up (the bird lies on its right side). Skull with orbit, beak (rhamphotheca
    gone: bony premaxilla and dentary), the S-curved neck of `nneck` cervicals, the trunk with ribs
    (each with an uncinate process; sternal parts to the sternum), the keel (or a flat ratite
    sternum), furcula and coracoids, the synsacrum fused with the pelvis, free caudals and the
    pygostyle; the upper wing folded on the body (humerus, radius and ulna, carpometacarpus, digit
    phalanges), the legs (femur, tibiotarsus, tarsometatarsus, four toes, three forward and the
    hallux back)."""
    P = BIRDS[kind]
    c = V(c)
    d = Vector((math.cos(ang), math.sin(ang), 0))
    nv = Vector((-d.y, d.x, 0))
    up = Vector((0, 0, 1))
    zc = L * 0.05 * (1 - sink)
    G = lambda s, v, w=0.0: c + d * L * s + nv * L * v + up * (zc + w * L)
    mound(k, root, c, L * 0.32, h=L * 0.04)
    # trunk: thoracic column from s=0 (pelvis) to s=trunk
    tr = P["trunk"]
    col = [G(-0.18, 0.0, 0.0), G(0.0, 0.0, 0.0), G(tr, 0.0, 0.0)]
    _bone(k, root, col, L * 0.018, L * 0.014, mat, "bird_column", n=8)
    # synsacrum + pelvis (ilium blades, ischium, pubis)
    for sg in (1, -1):
        _sweep(k, root, [G(-0.2, 0.0, sg * 0.01), G(-0.1, 0.02, sg * 0.045), G(0.04, 0.0, sg * 0.04)],
               [L * 0.012, L * 0.03, L * 0.012], mat, flats=[(1.0, 0.35)] * 3, n=8, name="ilium")
        _bone(k, root, [G(-0.18, -0.02, sg * 0.03), G(-0.28, -0.08, sg * 0.035)], L * 0.008, L * 0.004, mat, "pubis", n=5)
    # pygostyle and free caudals
    for i in range(5):
        _ball(k, root, G(-0.2 - 0.03 * i, 0.01 + 0.004 * i, 0.0), L * 0.012, mat, subdiv=1)
    _sweep(k, root, [G(-0.34, 0.02, 0), G(-0.38, 0.05, 0)], [L * 0.015, L * 0.006], mat, flats=[(0.4, 1.0)] * 2, n=6,
           name="pygostyle")
    # ribs (upper side arcs over, lower side sinks): 6 pairs, each with an uncinate process
    for i in range(6):
        s = tr * (0.2 + 0.13 * i)
        R = L * (0.09 + 0.03 * math.sin(math.pi * (i + 1) / 7)) * (1.25 if P["flat"] else 1.0)
        for sg in (1, -1):
            arc = [G(s, -R * (1 - math.cos(th)) / L, sg * R * math.sin(th) / L) - d * L * 0.02 * th
                   for th in [math.radians(10 + 160 * j / 8) for j in range(9)]]
            _bone(k, root, arc, L * 0.0075, L * 0.005, mat, "rib", n=5)
            q = arc[3]
            _bone(k, root, [q, q - d * L * 0.035 + up * sg * L * 0.006], L * 0.004, L * 0.002, mat, "uncinate", n=4)
    # sternum: a deep keel (carinate) or a flat shield (ratite)
    if P["flat"]:
        _sweep(k, root, [G(tr * 0.3, -0.22, 0), G(tr * 0.7, -0.2, 0)], [L * 0.05, L * 0.04], mat,
               flats=[(0.25, 1.0)] * 2, n=10, name="sternum")
    else:
        kl = P["keel"]
        _sweep(k, root, [G(tr * 0.2, -0.17, 0), G(tr * 0.6, -0.19, 0), G(tr * 1.0, -0.17, 0)],
               [L * 0.045, L * 0.06, L * 0.035], mat, flats=[(1.0, 0.3)] * 3, n=10, name="sternum")
        _sweep(k, root, [G(tr * 0.25, -0.19, 0.0), G(tr * 0.7, -0.19 - 0.1 * kl, 0.0), G(tr * 1.02, -0.18, 0.0)],
               [L * 0.004, L * 0.006, L * 0.003], mat, flats=[(1.0, 6.0)] * 3, n=8, name="keel")
        _bone(k, root, [G(tr * 1.02, -0.05, 0.04), G(tr * 1.08, -0.14, 0.01), G(tr * 1.02, -0.17, 0.0)], L * 0.006,
              L * 0.006, mat, "furcula", n=5)
        for sg in (1, -1):
            _bone(k, root, [G(tr * 0.98, -0.02, sg * 0.04), G(tr * 0.96, -0.16, sg * 0.03)], L * 0.012, L * 0.01, mat,
                  "coracoid", n=6)
        _bone(k, root, [G(tr * 0.95, 0.02, 0.05), G(tr * 0.55, 0.03, 0.06)], L * 0.008, L * 0.004, mat, "scapula", n=5)
    # neck: S-curve of cervical vertebrae, each a beaded centrum
    nk = P["neck"]
    pts = []
    for i in range(P["nneck"] + 1):
        t = i / P["nneck"]
        pts.append(G(tr + nk * t, 0.07 * math.sin(math.pi * t * 1.4 + pose) + 0.02 * t, 0.0))
    bead, br = [], []
    for i in range(len(pts) - 1):
        bead += [pts[i], pts[i].lerp(pts[i + 1], 0.5)]
        br += [L * 0.017, L * 0.009]
    _sweep(k, root, bead + [pts[-1]], br + [L * 0.017], mat, n=8, name="cervicals")
    # skull: braincase, big orbit, beak (premaxilla) and mandible
    sk = P["skull"]
    o = pts[-1]
    hd = (pts[-1] - pts[-2]).normalized()
    hd = (hd + d * 0.6).normalized()
    hn = Vector((-hd.y, hd.x, 0))
    bc = o + hd * L * sk * 0.28
    _ball(k, root, bc, L * sk * 0.3, mat, subdiv=2).scale = (1.0, 1.0, 0.85)
    k.torus("orbit", L * sk * 0.13, L * sk * 0.03, bc + hd * L * sk * 0.12 + up * L * sk * 0.22, mat, parent=root,
            segs=14, tube_segs=4)
    beak_l = L * sk * (0.6 + P["beak"])
    tip = bc + hd * beak_l
    if P["hook"]:
        tip_d = tip - up * L * sk * 0.25 + hn * L * sk * 0.02
        _sweep(k, root, [bc + hd * L * sk * 0.15, bc + hd * beak_l * 0.6 + hn * L * sk * 0.12, tip,
                         tip_d - hd * L * sk * 0.08],
               [L * sk * 0.26 * P["beak_h"] * 1.4, L * sk * 0.2 * P["beak_h"] * 1.4, L * sk * 0.07, L * sk * 0.02], mat,
               flats=[(0.6, 1.0)] * 4, n=10, name="premaxilla")
    else:
        _sweep(k, root, [bc + hd * L * sk * 0.15, bc + hd * beak_l * 0.6, tip],
               [L * sk * 0.16 * P["beak_h"], L * sk * 0.09 * P["beak_h"], L * sk * 0.02], mat, flats=[(1.0, 0.5)] * 3,
               n=10, name="premaxilla")
    _bone(k, root, [bc - hd * L * sk * 0.1 - hn * L * sk * 0.2, tip - hd * L * sk * 0.08 - hn * L * sk * 0.12],
          L * sk * 0.04, L * sk * 0.015, mat, "mandible", n=5)
    # wings folded on the body (the upper one): humerus back, forearm forward, hand back
    if P["wing"] > 0:
        wl = L * P["wing"] * 0.3
        sh = G(tr * 0.92, 0.04, 0.07)
        el = sh - d * wl * 0.8 + nv * wl * 0.08 + up * L * 0.02
        wr = el + d * wl * 0.85 + nv * wl * 0.12
        hand = wr - d * wl * 0.9 + nv * wl * 0.05
        _bone(k, root, [sh, el], L * 0.012, L * 0.009, mat, "humerus", n=6)
        for off in (0.0, 0.012):
            _bone(k, root, [el + up * L * off, wr + up * L * off], L * 0.007, L * 0.006, mat, "ulna_radius", n=5)
        _bone(k, root, [wr, wr.lerp(hand, 0.55)], L * 0.008, L * 0.006, mat, "carpometacarpus", n=5)
        _bone(k, root, [wr.lerp(hand, 0.55), hand], L * 0.005, L * 0.002, mat, "digit", n=5)
    # legs (upper leg folded, lower leg stretched on the ground)
    ll = L * P["leg"] * 0.35
    for sg, stretch in ((1, 0.3), (-1, 1.0)):
        hip = G(-0.08, -0.03, sg * 0.05)
        kn = hip + d * ll * 0.55 - nv * ll * 0.45 + up * sg * L * 0.01
        an = kn - d * ll * (0.9 * stretch) - nv * ll * (0.8 - 0.3 * stretch)
        ft = an + d * ll * 0.25 * (1.2 - stretch) - nv * ll * 0.8
        _bone(k, root, [hip, kn], L * 0.016, L * 0.012, mat, "femur", n=6)
        _bone(k, root, [kn, an], L * 0.012, L * 0.009, mat, "tibiotarsus", n=6)
        _bone(k, root, [an, ft], L * 0.01, L * 0.008, mat, "tarsometatarsus", n=6)
        fd = (ft - an).normalized()
        fs = fd.cross(up).normalized()
        for tw, tl in ((-0.5, 0.5), (0.0, 0.6), (0.5, 0.5), (math.pi, 0.25)):
            dirv = (fd * math.cos(tw) + fs * math.sin(tw)).normalized()
            seg = [ft, ft + dirv * ll * tl * 0.4, ft + dirv * ll * tl * 0.75, ft + dirv * ll * tl - up * L * 0.004]
            _chain(k, root, seg, L * 0.006, L * 0.003, mat, "toe", segs=6)


# -- a mammal's skeleton ---------------------------------------------------------------------------
MAMMALS = {
    # L: snout to the end of the pelvis; shares of L
    "hare": dict(skull=0.2, sk_h=0.42, snout=0.55, neck=0.12, thor=0.3, lumb=0.22, ribs=12, spine=0.03, hump=0.0,
                 tail=0.06, ntail=8, fore=0.42, hind=0.75, incisors=True),
    "mouse": dict(skull=0.22, sk_h=0.4, snout=0.5, neck=0.1, thor=0.3, lumb=0.2, ribs=13, spine=0.02, hump=0.0,
                  tail=0.9, ntail=24, fore=0.3, hind=0.42, incisors=True),
    "hutia": dict(skull=0.22, sk_h=0.5, snout=0.45, neck=0.1, thor=0.32, lumb=0.22, ribs=13, spine=0.04, hump=0.0,
                  tail=0.35, ntail=16, fore=0.36, hind=0.46, incisors=True),
    "calf": dict(skull=0.26, sk_h=0.45, snout=0.55, neck=0.2, thor=0.34, lumb=0.18, ribs=13, spine=0.07, hump=0.03,
                 tail=0.3, ntail=16, fore=0.75, hind=0.8, horns=0.05),
    "horse": dict(skull=0.27, sk_h=0.36, snout=0.62, neck=0.3, thor=0.34, lumb=0.14, ribs=18, spine=0.1, hump=0.05,
                  tail=0.22, ntail=16, fore=0.7, hind=0.78, hoof=True),
    "bison": dict(skull=0.22, sk_h=0.55, snout=0.5, neck=0.18, thor=0.38, lumb=0.15, ribs=14, spine=0.08, hump=0.22,
                  tail=0.2, ntail=16, fore=0.62, hind=0.66, horns=0.45),
    "deer": dict(skull=0.22, sk_h=0.4, snout=0.58, neck=0.26, thor=0.32, lumb=0.18, ribs=13, spine=0.06, hump=0.02,
                 tail=0.06, ntail=8, fore=0.8, hind=0.88),
}


def mammal(k, root, c, ang, L, kind="hare", mat=BONE, sink=0.35, curl=0.0):
    """A four-footed mammal's skeleton lying on its right side, half sunk: d = toward the head,
    nv = toward the back (dorsal), z up. Skull (braincase, orbit ring, zygomatic arch, rostrum,
    nasal opening, incisors for rodents and lagomorphs, horn cores for bovids) and a separate
    mandible; 7 cervicals; thoracic vertebrae with neural spines (tall at the withers in bison:
    the hump) and paired ribs, the true ribs meeting a segmented sternum; lumbar vertebrae with
    transverse processes; sacrum and the pelvis (ilium, ischium, obturator gap); caudal vertebrae;
    the upper fore and hind legs (scapula, humerus, radius and ulna, carpals, metacarpals,
    phalanges / femur, patella, tibia, tarsals with the calcaneus, metatarsals, phalanges),
    the lower legs lying on the soil."""
    P = MAMMALS[kind]
    c = V(c)
    d = Vector((math.cos(ang), math.sin(ang), 0))
    nv = Vector((-d.y, d.x, 0))
    up = Vector((0, 0, 1))
    zc = L * 0.035 * (1 - sink)
    G = lambda s, v, w=0.0: c + d * L * s + nv * L * v + up * (zc + w * L)
    mound(k, root, c, L * 0.42, h=L * 0.045)
    sk, nk, th, lb = P["skull"], P["neck"], P["thor"], P["lumb"]
    s_pel0 = -0.5                       # back of the pelvis at s = -0.5, snout at +0.5
    s_lum0 = s_pel0 + 0.14
    s_th0 = s_lum0 + lb
    s_nk0 = s_th0 + th
    s_sk0 = s_nk0 + nk
    # vertebral column (beaded), slightly arched; tail curls on the ground
    col = []
    tl = P["tail"]
    for i in range(P["ntail"], 0, -1):
        t = i / P["ntail"]
        col.append(G(s_pel0 - tl * t, 0.03 * math.sin(t * 3 + curl) - 0.02 * t, -0.01 * t))
    n_lum, n_th = 6, P["ribs"]
    for i in range(n_lum + 1):
        col.append(G(s_lum0 + lb * i / n_lum - 0.12 * (1 - i / n_lum) * 0 , 0.012 * math.sin(math.pi * i / n_lum)))
    for i in range(1, n_th + 1):
        col.append(G(s_th0 + th * i / n_th, 0.01))
    for i in range(1, 8):
        t = i / 7
        col.append(G(s_nk0 + nk * t, 0.01 + 0.06 * math.sin(math.pi * t * 0.8)))
    bead, br = [], []
    ntail = P["ntail"]
    for i in range(len(col) - 1):
        r = L * (0.014 if i < ntail else 0.022)
        r *= max(0.35, 1 - 0.65 * (ntail - i) / ntail) if i < ntail else 1.0
        bead += [col[i], col[i].lerp(col[i + 1], 0.5)]
        br += [r, r * 0.55]
    bead.append(col[-1]); br.append(L * 0.02)
    _sweep(k, root, bead, br, mat, n=8, name="vertebrae")
    # neural spines (the hump) and transverse processes
    for i in range(n_th):
        p = col[ntail + n_lum + 1 + i]
        t = (i + 1) / n_th
        h = L * (P["spine"] + P["hump"] * math.exp(-((t - 0.2) / 0.25) ** 2))
        _bone(k, root, [p + nv * L * 0.015, p + nv * (L * 0.015 + h) - d * h * 0.35], L * 0.009, L * 0.004, mat,
              "neural_spine", n=5)
    for i in range(n_lum + 1):
        p = col[ntail + i]
        _bone(k, root, [p + nv * L * 0.012, p + nv * L * 0.05 + d * L * 0.01], L * 0.008, L * 0.004, mat, "neural_spine", n=5)
        for sg in (1, -1):
            _bone(k, root, [p, p + up * sg * L * 0.05 - nv * L * 0.01], L * 0.006, L * 0.003, mat, "transverse", n=4)
    # ribs and sternum
    st = []
    for i in range(n_th):
        p = col[ntail + n_lum + 1 + i]
        t = (i + 0.5) / n_th
        depth = L * (0.12 + 0.1 * math.sin(math.pi * (1 - t) * 0.9))
        true = i >= n_th - 8
        for sg in (1, -1):
            arc = []
            for j in range(9):
                a = math.radians(10 + (165 if true else 130) * j / 8)
                arc.append(p - nv * depth * (1 - math.cos(a)) * 0.5 + up * sg * depth * 0.5 * math.sin(a)
                           - d * L * 0.04 * j / 8)
            _bone(k, root, arc, L * 0.007, L * 0.005, mat, "rib", n=5)
        if true:
            st.append(p - nv * depth - d * L * 0.04)
    for i, q in enumerate(st):
        _ball(k, root, q, L * 0.014, mat, subdiv=1).scale = (1.4, 0.8, 0.8)
    # pelvis: ilium wing forward-up, ischium back, the obturator gap between
    for sg in (1, -1):
        _sweep(k, root, [G(s_lum0 + 0.02, 0.05, sg * 0.04), G(s_pel0 + 0.06, -0.02, sg * 0.05),
                         G(s_pel0, -0.06, sg * 0.03)], [L * 0.03, L * 0.018, L * 0.022], mat, flats=[(1.0, 0.35)] * 3,
               n=8, name="pelvis")
    # skull: braincase, zygomatic arch, rostrum, nasal opening; mandible apart
    hc = col[-1] + d * L * 0.01
    hd = (d + nv * 0.25).normalized()
    hn = hd.cross(up).normalized() * -1
    sl = L * sk
    bc = hc + hd * sl * 0.22
    _ball(k, root, bc, sl * 0.24, mat, subdiv=2).scale = (1.25, 1.0, 0.9)
    snout = bc + hd * sl * P["snout"] * 1.1
    _sweep(k, root, [bc + hd * sl * 0.1, bc.lerp(snout, 0.5) - hn * sl * 0.02, snout],
           [sl * 0.2 * P["sk_h"] * 2, sl * 0.13 * P["sk_h"] * 2, sl * 0.07], mat, flats=[(1.0, 0.8)] * 3, n=12,
           name="rostrum")
    orb = bc + hd * sl * 0.28 + up * sl * 0.12 + hn * sl * 0.06
    k.torus("orbit", sl * 0.1, sl * 0.022, orb, mat, parent=root, segs=14, tube_segs=4)
    _bone(k, root, [orb - hd * sl * 0.2 + up * sl * 0.02, orb + hd * sl * 0.12 + up * sl * 0.03], sl * 0.025, sl * 0.02,
          mat, "zygomatic", n=5)
    _ball(k, root, snout + hd * sl * 0.01, sl * 0.045, "iron_black", subdiv=1)          # nasal opening (dark)
    _bone(k, root, [bc - hd * sl * 0.05 - hn * sl * 0.18, bc + hd * sl * 0.3 - hn * sl * 0.26, snout - hn * sl * 0.12],
          sl * 0.05, sl * 0.03, mat, "mandible", n=6)
    if P.get("incisors"):
        for off in (0.0, -0.1):
            _bone(k, root, [snout - hn * sl * (0.04 - off), snout + hd * sl * 0.06 - hn * sl * (0.1 - off)], sl * 0.018,
                  sl * 0.012, "ivory", "incisor", n=4)
    if P.get("horns"):
        hl = L * P["horns"]
        for sg in (1, -1):
            b0 = bc + nv * sl * 0.12 + up * sg * sl * 0.15
            pts = [b0, b0 + up * sg * hl * 0.5 + nv * hl * 0.1, b0 + up * sg * hl * 0.9 + nv * hl * 0.25 + hd * hl * 0.1]
            _bone(k, root, pts, sl * 0.07 * (1 + P["horns"]), sl * 0.012, mat, "horn_core", n=8)
    # limbs: the upper side folded, the lower side stretched on the soil
    fo, hi = L * P["fore"], L * P["hind"]
    for sg, fold in ((1, 1.0), (-1, 0.3)):
        sc0 = G(s_th0 + th * 0.92, 0.04, sg * 0.06)
        sh = sc0 - nv * L * 0.08 - d * L * 0.03
        _sweep(k, root, [sc0 + nv * L * 0.03, sh], [L * 0.03, L * 0.015], mat, flats=[(1.0, 0.3)] * 2, n=8,
               name="scapula")
        el = sh - d * fo * 0.32 - nv * fo * 0.1
        wr = el + d * fo * (0.25 + 0.2 * fold) - nv * fo * (0.3 - 0.2 * fold)
        tip = wr + d * fo * 0.15 * fold - nv * fo * (0.28 - 0.1 * fold)
        _bone(k, root, [sh, el], L * 0.016, L * 0.012, mat, "humerus", n=6)
        _bone(k, root, [el, wr], L * 0.011, L * 0.009, mat, "radius", n=6)
        _bone(k, root, [el + nv * L * 0.01 + d * L * 0.012, wr + nv * L * 0.008], L * 0.007, L * 0.004, mat, "ulna", n=5)
        _digits(k, root, wr, tip, L, mat, P, up)
        hp = G(s_pel0 + 0.08, -0.03, sg * 0.06)
        kn = hp + d * hi * 0.3 - nv * hi * 0.16
        an = kn - d * hi * (0.35 - 0.1 * fold) - nv * hi * (0.2 + 0.1 * fold)
        ft = an + d * hi * 0.1 * fold - nv * hi * 0.3 - d * hi * 0.1 * (1 - fold)
        _bone(k, root, [hp, kn], L * 0.018, L * 0.013, mat, "femur", n=6)
        _ball(k, root, kn + d * L * 0.012, L * 0.01, mat, subdiv=1)                      # patella
        _bone(k, root, [kn, an], L * 0.014, L * 0.01, mat, "tibia", n=6)
        _bone(k, root, [an, an - (kn - an).normalized() * L * 0.035], L * 0.01, L * 0.008, mat, "calcaneus", n=4)
        _digits(k, root, an, ft, L, mat, P, up)


def _digits(k, root, a, b, L, mat, P, up):
    """Metapodials and toes from a (wrist/ankle) toward b."""
    a, b = Vector(a), Vector(b)
    dd = (b - a)
    side = dd.cross(up).normalized()
    if P.get("hoof"):                                   # horse: one cannon bone, one toe, a hoof bone
        _bone(k, root, [a, a + dd * 0.6], L * 0.01, L * 0.009, mat, "cannon", n=5)
        _chain(k, root, [a + dd * 0.6, a + dd * 0.78, a + dd * 0.9, b], L * 0.01, L * 0.012, mat, "phalanx", segs=6)
        return
    n = 2 if P.get("horns") or P.get("hump") else 4
    for j in range(n):
        o = side * L * 0.012 * (j - (n - 1) / 2)
        _bone(k, root, [a + o * 0.4, a + dd * 0.55 + o], L * 0.006, L * 0.005, mat, "metapodial", n=4)
        _chain(k, root, [a + dd * 0.55 + o, a + dd * 0.75 + o * 1.2, a + dd * 0.9 + o * 1.3, b + o * 1.4], L * 0.005,
               L * 0.002, mat, "phalanx", segs=5)


# -- a canid's skull (wolf, dire wolf) ---------------------------------------------------------------
def canid_skull(k, parent, o, hd, sc, mat=BONE, gape=0.25, up=None, teeth="ivory", eyes=None, crest=1.0):
    """A wolf's skull from the occiput o looking along hd; sc = skull length (m). The braincase with
    the sagittal crest and the occipital ridge, the zygomatic arches swinging wide, the orbits
    (open behind: the postorbital bar is incomplete in canids), the long rostrum with the nasal
    opening; upper incisors, the great canines, the carnassial (P4) blades; the mandible apart, hinged
    at the jaw joint under the arch, opened by `gape` (rad), with its coronoid process, canines
    and carnassial (m1). eyes: material for glowing orbits (souls) or None."""
    o = V(o)
    hd = V(hd).normalized()
    up = V(up) if up is not None else Vector((0, 0, 1))
    up = (up - hd * up.dot(hd)).normalized()
    side = hd.cross(up).normalized()
    P = lambda f, s, u: o + hd * sc * f + side * sc * s + up * sc * u
    bc = _ball(k, parent, P(0.3, 0, 0.02), sc * 0.24, mat, subdiv=3)
    bc.scale = (1.0, 1.0, 1.0)
    bc.rotation_mode = "QUATERNION"
    bc.rotation_quaternion = hd.to_track_quat("Y", "Z")
    bc.scale = (0.82, 1.25, 0.78)
    if crest:
        _sweep(k, parent, [P(0.06, 0, 0.18), P(0.25, 0, 0.23 * crest + 0.02), P(0.5, 0, 0.17)],
               [sc * 0.01, sc * 0.016, sc * 0.008], mat, flats=[(0.4, 4.0)] * 3, n=8, name="sagittal_crest")
    _sweep(k, parent, [P(0.05, -0.15, 0.06), P(0.0, 0, 0.13), P(0.05, 0.15, 0.06)], [sc * 0.02] * 3, mat, n=8,
           name="occipital_ridge")
    for sg in (1, -1):
        _bone(k, parent, [P(0.3, sg * 0.15, -0.06), P(0.42, sg * 0.25, -0.05), P(0.58, sg * 0.22, -0.02),
                          P(0.68, sg * 0.14, 0.0)], sc * 0.03, sc * 0.025, mat, "zygomatic", n=6)
        orb = P(0.6, sg * 0.15, 0.08)
        k.torus("orbit", sc * 0.075, sc * 0.016, orb, mat, rot=(side * sg + hd * 0.6).normalized().to_track_quat("Z", "Y").to_euler(),
                parent=parent, segs=14, tube_segs=4)
        if eyes:
            _ball(k, parent, orb - side * sg * sc * 0.02, sc * 0.055, eyes, subdiv=2)
        _bone(k, parent, [P(0.5, sg * 0.15, 0.16), P(0.56, sg * 0.2, 0.12)], sc * 0.018, sc * 0.006, mat,
              "postorbital", n=4)
    _sweep(k, parent, [P(0.55, 0, 0.02), P(0.8, 0, 0.0), P(1.05, 0, -0.02), P(1.14, 0, -0.03)],
           [sc * 0.17, sc * 0.13, sc * 0.09, sc * 0.065], mat, flats=[(0.95, 0.8), (0.8, 0.85), (0.7, 0.85), (0.7, 0.8)],
           n=14, name="rostrum")
    _ball(k, parent, P(1.17, 0, -0.01), sc * 0.04, "iron_black", subdiv=1).scale = (1.0, 0.6, 1.0)   # nasal opening
    for sg in (1, -1):                                   # upper teeth
        k.tube("upper_canine", P(1.04, sg * 0.07, -0.07), P(1.06, sg * 0.075, -0.24), sc * 0.026, teeth,
               radius_end=sc * 0.004, parent=parent, segs=8, bevel=False)
        k.tube("carnassial", P(0.8, sg * 0.13, -0.08), P(0.82, sg * 0.135, -0.16), sc * 0.03, teeth,
               radius_end=sc * 0.006, parent=parent, segs=6, bevel=False)
        for f in (0.9, 0.97):
            k.tube("premolar", P(f, sg * 0.1, -0.08), P(f, sg * 0.1, -0.13), sc * 0.014, teeth, radius_end=sc * 0.004,
                   parent=parent, segs=6, bevel=False)
    for s_ in (-0.035, 0.0, 0.035):
        k.tube("incisor", P(1.14, s_, -0.07), P(1.15, s_, -0.13), sc * 0.01, teeth, radius_end=sc * 0.004,
               parent=parent, segs=6, bevel=False)
    # mandible, opened about the jaw joint
    jj = P(0.42, 0, -0.1)
    g = math.cos(gape), math.sin(gape)
    R = lambda f, s, u: jj + (hd * g[0] - up * g[1]) * sc * f + side * sc * s + (up * g[0] + hd * g[1]) * sc * u
    for sg in (1, -1):
        _sweep(k, parent, [R(-0.02, sg * 0.2, 0.0), R(0.2, sg * 0.16, -0.06), R(0.5, sg * 0.11, -0.07),
                           R(0.68, sg * 0.05, -0.05)], [sc * 0.04, sc * 0.05, sc * 0.045, sc * 0.035], mat,
               flats=[(0.45, 1.0)] * 4, n=10, name="mandible")
        _sweep(k, parent, [R(0.02, sg * 0.19, 0.0), R(0.04, sg * 0.18, 0.14)], [sc * 0.03, sc * 0.012], mat,
               flats=[(0.4, 1.0)] * 2, n=8, name="coronoid")
        k.tube("lower_canine", R(0.62, sg * 0.06, -0.02), R(0.63, sg * 0.065, 0.13), sc * 0.022, teeth,
               radius_end=sc * 0.003, parent=parent, segs=8, bevel=False)
        k.tube("lower_carnassial", R(0.4, sg * 0.12, -0.02), R(0.41, sg * 0.12, 0.06), sc * 0.026, teeth,
               radius_end=sc * 0.005, parent=parent, segs=6, bevel=False)
