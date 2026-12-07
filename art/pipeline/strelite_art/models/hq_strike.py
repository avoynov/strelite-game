"""The hidden gun of the HQ (bg: „Залп на щаба“, the HQ strike), levels 8-11 (2026-12-07).

From level 8 the headquarters hides a gun in its domes. When the player calls the strike, a short
pre-rendered clip replaces the HQ sprite: the dome opens, the gun rises and leans, charges, fires
steeply into the sky (the round then falls on the target from above, so one clip serves a target in
any direction), and the clip played backwards closes it again. Beams and flashes are not baked into
the frames: the game plays rail_charge / rail_beam at the muzzle points the manifest gives.

  8  „Царски град“ marble palace: the front gilded dome splits in two like an observatory and an
     enamelled rail gun with gold bands and four booster coils rises on a telescopic piston.
  9  „Тъмен царски град“: the gilded domes of the three corner towers open in four petals each;
     the floating amethyst sends its violet magic down into three black-and-gold rail guns, which
     fan out on screen (front and back-left lean left, the right one right) and fire together.
 10  Golden Round Church: the ribbed gilded dome opens in twelve gores like a lotus (lapis inside),
     the crown's rings of light flare, and a triple-bored gilded rail cannon fires past the crown.
 11  The floating upper citadel sinks onto its cradle (the keel crystal docks in the violet pool),
     the obelisks pour in more magic, the church dome opens and an amethyst emitter rises; the two
     rings of light round the crown swing round and line up in front of it, so the beam passes
     through both rings.

How a clip frame is built (render_strike.py):
  1. hq.build() builds the static HQ exactly as for the static sprite, then rig() adds the hidden
     machine at REST (stowed below the roof, the domes closed) under pivot empties. Every rig object is
     renamed "zs_..." and tagged "strike", and materials_photoreal.stamp() gives tagged objects their
     own random tone, so the static building gets exactly the same tones as its static sprite.
  2. stamp() writes the pattern space with everything at rest, so patterns ride with moving parts.
  3. pose() moves the pivots for the frame, hides the original dome parts (they stay in the scene so
     nothing else shifts), moves the floating citadel (11), and sets the glow strengths.
Frame 0 of a clip is the static sprite itself; clip frames are 1..N.
"""
import math
import zlib

from mathutils import Matrix, Quaternion, Vector

PI = math.pi
ANCHORS = {}        # filled by the level builders: positions of domes, towers, crown, citadel
FRAME = None        # the clip frame being built (a dict from clip()), None for the static building
RIG = {}            # what pose() moves
LEVELS = (8, 9, 10, 11)
TILT = Vector((1.0, 1.0, 0.0)).normalized()   # screen right: guns lean this way (pure screen-horizontal)

OPEN_FRAMES = 14
FIRE_GLOW = [0.35, 0.7, 1.1, 1.6, 2.6, 1.4, 0.8, 0.45, 0.25, 0.15]
FIRE_RECOIL = [0.0, 0.0, 0.0, 0.0, -0.32, -0.22, -0.12, -0.05, -0.015, 0.0]
RELEASE = OPEN_FRAMES + 5           # the clip frame (1-based) where the round leaves the muzzle
FPS = 16


# -- timing -------------------------------------------------------------------------------------
def _ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def clip(level):
    """The clip of a level: frame dicts 1..N (open, then fire). Close = the open frames backwards."""
    frames = []
    for f in range(1, OPEN_FRAMES + 1):
        if level == 11:                 # dock, then open; the emitter leans while it rises (crown above)
            p = dict(dock=_ease(f / 5), open=_ease((f - 2) / 7), lift=_ease((f - 5) / 7), aim=_ease((f - 7) / 6))
        elif level == 10:               # the gun leans while it rises so it clears the crown
            p = dict(dock=0.0, open=_ease(f / 7), lift=_ease((f - 4) / 8), aim=_ease((f - 6) / 7))
        else:
            p = dict(dock=0.0, open=_ease(f / 7), lift=_ease((f - 4) / 7), aim=_ease((f - 10) / 4))
        p.update(glow=0.15 * p["aim"], recoil=0.0, phase="open")
        frames.append(p)
    for g, r in zip(FIRE_GLOW, FIRE_RECOIL):
        frames.append(dict(dock=1.0, open=1.0, lift=1.0, aim=1.0, glow=g, recoil=r, phase="fire"))
    for i, p in enumerate(frames):
        p["level"] = level
        p["index"] = i + 1
    return frames


# -- geometry helpers ---------------------------------------------------------------------------
def _shell(k, name, prof, a0, a1, mat_out, mat_in, parent, origin, segs=24, t=0.035):
    """A slice of a dome shell: the (z, r) profile revolved from angle a0 to a1 about the vertical
    axis through origin, with thickness t, closed at the rim and both cut edges. Vertices are relative
    to the parent pivot (origin is the dome axis at its base, in the pivot's space)."""
    import bpy
    o = Vector(origin)
    n = len(prof)
    m = max(2, segs)
    v, f = [], []
    for side, scale in ((0, 0.0), (1, 1.0)):
        for (z, r) in prof:
            rr = max(r - t * scale, 0.004)
            zz = z - t * scale * 0.8
            for j in range(m + 1):
                a = a0 + (a1 - a0) * j / m
                v.append(tuple(o + Vector((rr * math.cos(a), rr * math.sin(a), max(zz, 0.0)))))
    W = m + 1

    def idx(side, i, j):
        return side * n * W + i * W + j
    for i in range(n - 1):
        for j in range(m):
            f.append((idx(0, i, j), idx(0, i, j + 1), idx(0, i + 1, j + 1), idx(0, i + 1, j)))
            f.append((idx(1, i, j), idx(1, i + 1, j), idx(1, i + 1, j + 1), idx(1, i, j + 1)))
    for j in range(m):                                            # rim
        f.append((idx(0, 0, j), idx(1, 0, j), idx(1, 0, j + 1), idx(0, 0, j + 1)))
    for jj, flip in ((0, False), (m, True)):                      # the two cut edges
        for i in range(n - 1):
            q = (idx(0, i, jj), idx(0, i + 1, jj), idx(1, i + 1, jj), idx(1, i, jj))
            f.append(tuple(reversed(q)) if flip else q)
    obj = k.mesh(name, v, f)
    obj = k._finish(obj, mat_out, bevel=False, parent=parent)
    obj.data.materials.append(k.material(mat_in))
    for i in range(n - 1):                                        # inner faces use the lining
        for j in range(m):
            obj.data.polygons[(i * m + j) * 2 + 1].material_index = 1
    bm_fix(obj)
    return obj


def bm_fix(obj):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()


def _petal_dome(k, root, c, prof, centres, span, mat_out, mat_in, ribs, rib_mat, rib_r, rib_off=0.012,
                segs=24, t=0.035):
    """Cut a dome (profile prof, axis at c) into petals centred on the angles `centres`, each `span`
    wide, every petal on its own hinge pivot at the rim. Returns [(pivot, outward unit vector)]."""
    c = Vector(c)
    out = []
    for ci, phi in enumerate(centres):
        u = Vector((math.cos(phi), math.sin(phi), 0.0))
        r0 = prof[0][1]
        hinge = c + u * r0
        piv = k.empty("petal_hinge", hinge, parent=root)
        piv.rotation_mode = "AXIS_ANGLE"
        piv["axis"] = tuple(Vector((0, 0, 1)).cross(u).normalized())
        _shell(k, "petal", prof, phi - span / 2 + 0.002, phi + span / 2 - 0.002, mat_out, mat_in, piv,
               c - hinge, segs=max(4, int(segs * span / (2 * PI))), t=t)
        for a in ribs:                                            # ribs that fall inside this petal
            d = (a - phi + PI) % (2 * PI) - PI
            if abs(d) < span / 2 - 0.01:
                pts = [c - hinge + Vector(((rr + rib_off) * math.cos(a), (rr + rib_off) * math.sin(a), y))
                       for y, rr in prof]
                k.hose("petal_rib", pts, rib_r, rib_mat, parent=piv)
        for e in (-1, 1):                                         # a gold strip along each cut edge
            a = phi + e * (span / 2 - 0.012)
            pts = [c - hinge + Vector(((rr + rib_off * 0.6) * math.cos(a), (rr + rib_off * 0.6) * math.sin(a), y))
                   for y, rr in prof[:-1]]
            k.hose("petal_seam", pts, rib_r * 0.55, "gold_trim", parent=piv)
        out.append((piv, u))
    return out


def _well(k, root, c, r, z, rim="gold_trim"):
    """The opening the gun rises from: a dark shaft with a gold rim on the drum or tower top."""
    c = Vector((c[0], c[1], z))
    k.cylinder("well", r, 0.012, c, "iron_black", segs=40, parent=root, bevel=False)
    k.torus("well_rim", r + 0.02, 0.03, c + Vector((0, 0, 0.014)), rim, parent=root, segs=48, tube_segs=6)
    for i in range(8):                                            # guide rollers round the shaft
        a = 2 * PI * i / 8 + PI / 8
        k.cylinder("well_roller", 0.035, 0.05, c + Vector(((r - 0.06) * math.cos(a), (r - 0.06) * math.sin(a), 0.01)),
                   "steel_polished", segs=10, parent=root)


def _carriage(k, root, base_xy, z_low, yaw, s, w, piston=2.8):
    """Telescopic piston, turntable and trunnion yoke. Returns (carriage, elev) pivots; the gun is
    built along +Z from elev (the trunnion axis is local X, the gun leans toward local +Y)."""
    from .hq_hi import _ball
    car = k.empty("carriage", (base_xy[0], base_xy[1], z_low), parent=root)
    car.rotation_euler = (0, 0, yaw)
    k.tube("piston", (0, 0, -piston), (0, 0, 0.0), 0.12 + w * 0.12, "steel_polished", parent=car, segs=24)
    for zz in (-0.9, -0.3):
        k.torus("piston_collar", 0.14 + w * 0.12, 0.025, (0, 0, zz), s["band"], parent=car, segs=24, tube_segs=6)
    k.cylinder("turntable", 0.3 + w * 0.5, 0.07, (0, 0, 0), s["band"], segs=40, parent=car, bevel=0.01)
    k.cylinder("turntable_top", 0.26 + w * 0.5, 0.05, (0, 0, 0.07), s["body"], segs=40, parent=car, bevel=0.01)
    for i in range(16):                                           # bolts round the turntable
        a = 2 * PI * i / 16
        k.cylinder("tt_bolt", 0.014, 0.02, ((0.27 + w * 0.5) * math.cos(a), (0.27 + w * 0.5) * math.sin(a), 0.07),
                   "steel_polished", segs=6, parent=car, bevel=False)
    hz = 0.62
    for sx in (-1, 1):                                            # yoke cheeks with a gold edge
        x = sx * (w / 2 + 0.12)
        k.prism("yoke", [(-0.04, 0.0), (0.04, 0.0), (0.04, hz + 0.16), (-0.04, hz + 0.16)], 0.42, s["body"],
                parent=car).location = (x, 0, 0.12)
        k.box("yoke_edge", (0.1, 0.46, 0.05), (x, 0, 0.14), s["band"], parent=car, bevel=0.008)
        k.cylinder("yoke_boss", 0.11, 0.1, (x + sx * 0.04, 0, hz + 0.12), s["band"], segs=24,
                   rot=(0, PI / 2, 0), parent=car)
    k.torus("elev_arc", 0.32, 0.025, (w / 2 + 0.2, 0, hz + 0.12), "brass", rot=(0, PI / 2, 0), parent=car,
            segs=32, tube_segs=6)
    _ball(k, car, (-(w / 2 + 0.2), 0.0, hz + 0.12), 0.06, s["band"])
    elev = k.empty("elev", (0, 0, hz + 0.12), parent=car)
    return car, elev


def _gun(k, elev, L, s, w=0.34, bores=1, coils=4):
    """A rail gun along local +Z from the trunnion: breech block, tapered housing, rails or bores, booster
    coils with glowing cores, a crown of discharge spheres at the muzzle, capacitor globes on the
    breech fed by cables. Returns the recoil pivot; the muzzle marker sits on it."""
    from .hq_hi import _ball
    rec = k.empty("recoil", (0, 0, 0), parent=elev)
    k.box("breech", (w + 0.12, w + 0.12, 0.62), (0, 0, -0.22), s["body"], parent=rec, bevel=0.03)
    for zz in (-0.5, -0.02):
        k.box("breech_band", (w + 0.17, w + 0.17, 0.06), (0, 0, zz), s["band"], parent=rec, bevel=0.008)
    k.tube("trunnion", (-(w / 2 + 0.2), 0, 0), ((w / 2 + 0.2), 0, 0), 0.07, s["band"], parent=rec, segs=16)
    k.box("breech_cap", (w * 0.7, w * 0.7, 0.08), (0, 0, -0.57), s["band"], parent=rec, bevel=0.01)
    z1 = L * 0.8
    k.beam("housing", (0, 0, 0.08), (0, 0, z1), (w, w * 0.9), s["body"], section_end=(w * 0.78, w * 0.72),
           parent=rec)
    for zz in (0.12, z1 - 0.04):
        ww = w + 0.05 if zz < 1 else w * 0.78 + 0.05
        k.box("housing_band", (ww, ww * 0.92, 0.07), (0, 0, zz), s["band"], parent=rec, bevel=0.006)
    k.box("housing_stripe", (0.04, w * 0.9 + 0.01, z1 - 0.3), (0, 0, z1 / 2 + 0.05), s["band"], parent=rec,
          bevel=False)
    if bores == 1:
        for sx in (-1, 1):                                        # the two rails stand out of the housing
            k.beam("rail", (sx * 0.07, 0, z1 - 0.3), (sx * 0.07, 0, L), (0.05, 0.15), s["rail"], parent=rec)
            k.beam("rail_back", (sx * 0.105, 0, z1 - 0.2), (sx * 0.105, 0, L - 0.08), (0.025, 0.12), s["band"],
                   parent=rec)
        for zz in (z1 + 0.05, (z1 + L) / 2, L - 0.12):           # porcelain spacers between the rails
            k.box("rail_spacer", (0.24, 0.09, 0.05), (0, 0, zz), "porcelain", parent=rec, bevel=0.008)
    else:
        for i in range(3):                                        # three bores bound together
            a = 2 * PI * i / 3 + PI / 2
            o = Vector((0.1 * math.cos(a) * w / 0.34, 0.1 * math.sin(a) * w / 0.34, 0))
            k.tube("bore", o + Vector((0, 0, z1 - 0.3)), o + Vector((0, 0, L)), 0.07 * w / 0.34, s["rail"],
                   parent=rec, segs=18)
            k.tube("bore_mouth", o + Vector((0, 0, L - 0.02)), o + Vector((0, 0, L + 0.03)), 0.045 * w / 0.34,
                   "iron_black", parent=rec, segs=12, bevel=False)
        for zz in (z1 + 0.1, (z1 + L) / 2 + 0.05, L - 0.15):
            k.cylinder("bore_band", 0.2 * w / 0.34, 0.07, (0, 0, zz), s["band"], segs=32, parent=rec)
    for i in range(coils):                                        # booster coils, cores glow when charging
        z = 0.45 + (z1 - 0.75) * i / max(coils - 1, 1)
        rr = w * 0.72 - 0.03 * i / max(coils - 1, 1)
        for dz in (-0.05, 0.0, 0.05):
            k.torus("coil", rr, 0.026, (0, 0, z + dz), s["coil"], parent=rec, segs=40, tube_segs=6)
        k.torus("coil_core", rr - 0.03, 0.03, (0, 0, z), s["glow"], parent=rec, segs=40, tube_segs=6)
        k.torus("coil_clamp", rr + 0.03, 0.012, (0, 0, z), s["band"], parent=rec, segs=40, tube_segs=4)
        for j in range(4):                                        # spokes hold the coil off the housing
            a = PI / 4 + PI / 2 * j
            k.tube("coil_spoke", (w * 0.4 * math.cos(a), w * 0.4 * math.sin(a), z),
                   ((rr - 0.02) * math.cos(a), (rr - 0.02) * math.sin(a), z), 0.012, "porcelain", parent=rec,
                   segs=6, bevel=False)
    mz = L + 0.02
    k.torus("muzzle_ring", w * 0.42, 0.035, (0, 0, mz), s["band"], parent=rec, segs=40, tube_segs=6)
    for j in range(4):                                            # crown of discharge spheres
        a = PI / 4 + PI / 2 * j
        p = Vector((w * 0.42 * math.cos(a), w * 0.42 * math.sin(a), mz))
        q = p + Vector((math.cos(a) * 0.12, math.sin(a) * 0.12, 0.16))
        k.tube("spark_post", p, q, 0.014, s["band"], parent=rec, segs=8, bevel=False)
        _ball(k, rec, q, 0.045, "chrome")
    for sx in (-1, 1):                                            # capacitor globes on the breech
        g = Vector((sx * (w / 2 + 0.17), -0.06, -0.3))
        k.tube("cap_neck", g + Vector((-sx * 0.1, 0, 0)), g, 0.04, s["band"], parent=rec, segs=12)
        _ball(k, rec, g, 0.14, "glass_clear", subdiv=3)
        _ball(k, rec, g, 0.07, s["glow"], subdiv=2)
        k.torus("cap_band", 0.142, 0.012, g, s["band"], parent=rec, segs=32, tube_segs=4)
        k.hose("cable", [g + Vector((0, 0, -0.14)), g + Vector((sx * 0.05, -0.1, -0.35)),
                         Vector((sx * 0.1, -0.18, -0.62))], 0.022, "iron_black", parent=rec)
    m = k.empty("muzzle", (0, 0, L + 0.18), parent=rec)
    m["marker"] = "muzzle"
    RIG.setdefault("muzzles", []).append(m)
    return rec


def _emitter(k, elev, s):
    """Level 11: an amethyst focusing crystal in a gold gimbal on a short lapis lens barrel."""
    from .hq_hi import _ball, _octa
    rec = k.empty("recoil", (0, 0, 0), parent=elev)
    rec.scale = (1.3, 1.3, 1.3)                                   # drawn large so it reads at game zoom
    k.lathe("lens_barrel", [(-0.4, 0.3), (-0.2, 0.34), (0.3, 0.3), (0.9, 0.22), (1.1, 0.26), (1.16, 0.18)],
            s["body"], segs=36, rot=(-PI / 2, 0, 0), parent=rec)
    for zz in (-0.2, 0.3, 0.9):
        k.torus("lens_band", 0.31 if zz < 0.5 else 0.235, 0.025, (0, 0, zz), s["band"], parent=rec, segs=40,
                tube_segs=6)
    k.tube("trunnion", (-0.5, 0, 0), (0.5, 0, 0), 0.07, s["band"], parent=rec, segs=16)
    c = Vector((0, 0, 1.75))
    for rr, tl in ((0.62, 0.0), (0.55, PI / 2)):                  # gimbal rings
        k.torus("gimbal", rr, 0.035, c, s["band"], rot=(PI / 2, 0, tl), parent=rec, segs=48, tube_segs=6)
    for sx in (-1, 1):
        k.tube("gimbal_arm", (sx * 0.2, 0, 1.12), (sx * 0.62, 0, 1.75), 0.03, s["band"], parent=rec, segs=8)
    _octa(k, rec, c, 0.34, 0.6, "crystal_violet", rot=(0, 0, 0.4))
    _ball(k, rec, c, 0.16, s["glow"], subdiv=3)
    for i in range(6):                                            # small crystals round the gimbal
        a = 2 * PI * i / 6
        _octa(k, rec, c + Vector((0.62 * math.cos(a), 0, 0.62 * math.sin(a))), 0.05, 0.1, "crystal_violet",
              rot=(0, a, 0))
    m = k.empty("muzzle", (0, 0, 2.4), parent=rec)
    m["marker"] = "muzzle"
    RIG.setdefault("muzzles", []).append(m)
    return rec


# -- the rig per level --------------------------------------------------------------------------
STYLE = {
    8: dict(body="enamel_white", band="gold_trim", rail="chrome", coil="copper", glow="strike_arc"),
    9: dict(body="black_gloss", band="gold_trim", rail="chrome", coil="gold_trim", glow="strike_violet"),
    10: dict(body="enamel_white", band="gold_trim", rail="chrome", coil="gold_trim", glow="strike_gold"),
    11: dict(body="lapis", band="gold_trim", rail="chrome", coil="gold_trim", glow="strike_violet"),
}


def _dome_prof_b8(r):
    h = r * 1.1
    return [(h * math.sin(PI / 2 * t), r * math.cos(PI / 2 * t)) for t in [i / 12 for i in range(13)]]


def rig(k, root, level):
    """Build the hidden machine at rest (called by hq.build when FRAME is set)."""
    import bpy
    RIG.clear()
    if level not in LEVELS:
        return
    before = set(bpy.data.objects.keys())
    s = STYLE[level]
    yaw = math.atan2(TILT.y, TILT.x) - PI / 2
    if level == 8:
        a = ANCHORS[8]
        c, r = Vector(a["c"]), a["r"]
        base = c + Vector((0, 0, a["dh"] + 0.1))
        prof = _dome_prof_b8(r)
        phi = math.atan2(TILT.y, TILT.x)
        RIG["petals"] = _petal_dome(k, root, base, prof, [phi, phi + PI], PI, "gold_trim", "lapis",
                                    [2 * PI * i / 8 for i in range(8)], "stone_white", 0.02 * r, segs=40)
        pv = RIG["petals"][0][0]                                  # the finial rides on the right half
        from .hq_hi import _ball
        top = base + Vector((0, 0, r * 1.1)) - pv.location
        k.cylinder("finial", 0.05 * r + 0.02, 0.35 * r, top, "gold_trim", segs=12, parent=pv)
        _ball(k, pv, top + Vector((0, 0, 0.42 * r)), 0.08 * r + 0.03, "gold_trim")
        _well(k, root, base, r - 0.1, base.z)
        L, w = 3.3, 0.44
        z_low = base.z - 0.74 - L - 0.3
        car, elev = _carriage(k, root, (c.x, c.y), z_low, yaw, s, w)
        _gun(k, elev, L, s, w=w)
        RIG["guns"] = [dict(car=car, elev=elev, z_low=z_low, z_high=base.z + 0.12, tilt=math.radians(25))]
        RIG["hide"] = [dict(xy=(c.x, c.y), r=r + 0.15, z0=base.z - 0.005, z1=base.z + r * 1.1 + 0.6)]
    elif level == 9:
        a = ANCHORS[9]
        RIG["petals"], RIG["guns"], RIG["hide"] = [], [], []
        prof = [(0, 0.78), (0.3, 0.8), (0.6, 0.7), (0.9, 0.45), (1.15, 0.18), (1.3, 0.05), (1.4, 0.0)]
        for i, (b0, dz) in enumerate(a["towers"]):
            b0, dz = Vector(b0), Vector(dz)
            ps = _petal_dome(k, root, dz, prof, [PI / 8 + PI / 2 * j for j in range(4)], PI / 2, "gold_trim",
                             "lapis", [2 * PI * j / 8 for j in range(8)], "lapis", 0.02, segs=48)
            RIG["petals"] += ps
            _well(k, root, dz, 0.62, dz.z)
            # the three guns fan out on screen: front and back-left lean left, the right one leans right
            out, tilt = ((-TILT, 30), (TILT, 28), ((-TILT).lerp(Vector((-1, 1, 0)).normalized(), 0.5), 18))[i]
            out = Vector(out).normalized()
            L, w = 2.8, 0.36
            z_low = dz.z - 0.74 - L - 0.3
            car, elev = _carriage(k, root, (b0.x, b0.y), z_low, math.atan2(out.y, out.x) - PI / 2, s, w,
                                  piston=2.8)
            _gun(k, elev, L, s, w=w, coils=3)
            RIG["guns"].append(dict(car=car, elev=elev, z_low=z_low, z_high=dz.z + 0.1, tilt=math.radians(tilt)))
            RIG["hide"].append(dict(xy=(b0.x, b0.y), r=0.95, z0=dz.z - 0.005, z1=dz.z + 2.5))
        RIG["hide_groups"] = [f"b9_{i}" for i in range(3)]
        _b9_links(k, root, a)
    elif level in (10, 11):
        ch = ANCHORS["church"][-1]
        base, dr, hd = Vector(ch["base"]), ch["dr"], ch["hd"]
        prof = [(hd * math.sin(PI / 2 * t), dr * math.cos(PI / 2 * t)) for t in [i / 14 for i in range(15)]]
        parent = root
        if level == 11:
            parent = k.empty("citadel", (0, 0, 0), parent=root)
            RIG["citadel"] = parent
        RIG["petals"] = _petal_dome(k, parent, base, prof, [2 * PI * i / 12 for i in range(12)], PI / 6, "gold_trim",
                                    "lapis", [2 * PI * i / 12 for i in range(12)], "lapis", 0.03, segs=48, t=0.05)
        pv = RIG["petals"][0][0]                                  # the lantern rides on the first gore
        from .hq_hi import _ball
        top = base + Vector((0, 0, hd)) - pv.location
        k.cylinder("lantern", 0.22, 0.4, top - Vector((0, 0, 0.05)), "gold_trim", segs=16, parent=pv)
        _ball(k, pv, top + Vector((0, 0, 0.45)), 0.12, "gold_trim")
        _well(k, parent, base, dr - 0.18, base.z)
        if level == 10:
            # off the crown's axis and leaning 30 degrees, so the gun clears the crown (the rings are light)
            L, w = 3.6, 0.5
            off = base + TILT * 0.55
            z_low = base.z - 0.74 - L - 0.4
            car, elev = _carriage(k, parent, (off.x, off.y), z_low, yaw, s, w, piston=3.4)
            _gun(k, elev, L, s, w=w, bores=3, coils=4)
            RIG["guns"] = [dict(car=car, elev=elev, z_low=z_low, z_high=base.z + 0.35, tilt=math.radians(30))]
        else:
            off = base + TILT * 0.5
            z_low = base.z - 0.74 - 2.6
            car, elev = _carriage(k, parent, (off.x, off.y), z_low, yaw, s, 0.5, piston=2.0)
            _emitter(k, elev, s)
            RIG["guns"] = [dict(car=car, elev=elev, z_low=z_low, z_high=base.z + 0.25, tilt=math.radians(32))]
        RIG["hide"] = [dict(xy=(base.x, base.y), r=dr + 0.15, z0=base.z - 0.005, z1=base.z + hd + 0.62)]
        if level == 11:
            _l11_links(k, root)
    for n in set(bpy.data.objects.keys()) - before:
        o = bpy.data.objects[n]
        o["strike"] = 1
        o.name = "zs_" + n


def _l11_links(k, root):
    """Rebuild the chains and magic ribbons that join the moving citadel to the ground, at this frame's
    dock height (they are built in their final place; glow and gold do not need riding patterns)."""
    from .hq_top import _chain, ribbon, tag
    from .hq_hi import _ball
    a = ANCHORS[11]
    dz = -0.75 * FRAME["dock"]
    fc = Vector(a["fc"]) + Vector((0, 0, dz))
    keel = Vector(a["keel"]) + Vector((0, 0, dz))
    cz = Vector(a["cz"])
    for i in range(5):
        an = 2 * PI * i / 5
        ribbon(k, root, cz + Vector((1.05 * math.cos(an), 1.05 * math.sin(an), 0.4)),
               keel + Vector((0.5 * math.cos(an + 1.2), 0.5 * math.sin(an + 1.2), -0.2)), seed=111 + i, turns=1.0,
               w=2.0, group="zs_keel", lift=0.6 * (1 + dz / 1.5))
    for i, (tp, (xa, ya)) in enumerate(zip(a["tips"], a["corners"])):
        tp = Vector(tp)
        an = math.atan2(ya - fc.y, xa - fc.x)
        anchor = fc + Vector((3.0 * math.cos(an), 3.0 * math.sin(an), -0.15))
        _chain(k, root, Vector((xa, ya, a["P1"] + 4.2)), anchor)
        if i < 3:
            tag(_ball(k, root, tp, 0.18, "magic_violet"), f"zs_ob{i}")
            ribbon(k, root, tp, anchor + Vector((0, 0, -0.4)) + (Vector((xa, ya, 0)) - Vector((fc.x, fc.y, 0))).normalized() * -0.6,
                   seed=120 + i, turns=1.3, w=2.6, group=f"zs_ob{i}")


# -- posing after stamp() -----------------------------------------------------------------------
def _hide_region(scene, reg):
    c = Vector((reg["xy"][0], reg["xy"][1]))
    for o in scene.objects:
        if o.type != "MESH" or o.get("strike") or o.get("terrain"):
            continue
        bb = [o.matrix_world @ Vector(v) for v in o.bound_box]
        m = sum(bb, Vector()) / 8
        if (Vector((m.x, m.y)) - c).length < reg["r"] and reg["z0"] <= m.z <= reg["z1"]:
            o.hide_render = True


def set_strength(name, factor):
    """Scale the emission of a photoreal material (cached by materials.get) by factor."""
    from .. import materials
    mat = materials.get(name, "photoreal")
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            inp = n.inputs["Emission Strength"]
            if inp.is_linked:
                continue
            if "base_strength" not in mat:
                mat["base_strength"] = inp.default_value
            inp.default_value = mat["base_strength"] * factor


def pose(scene, level):
    """Move the rig to FRAME and hide the static parts the rig replaces."""
    import bpy
    if level not in LEVELS or FRAME is None:
        return
    p = FRAME
    for reg in RIG.get("hide", []):
        _hide_region(scene, reg)
    groups = set(RIG.get("hide_groups", []))
    if level == 11:
        groups |= {"keel", "ob0", "ob1", "ob2"}
    for o in scene.objects:
        if o.get("glow_group") in groups and not o.get("strike"):
            o.hide_render = True
        if level == 11 and o.name.startswith("chain_link") and not o.get("strike"):
            o.hide_render = True
    ang = {8: 100, 9: 100, 10: 102, 11: 102}[level]
    for piv, u in RIG.get("petals", []):
        ax = Vector(piv["axis"])
        piv.rotation_axis_angle = (math.radians(ang) * p["open"], ax.x, ax.y, ax.z)
    for g in RIG.get("guns", []):
        g["car"].location.z = g["z_low"] + (g["z_high"] - g["z_low"]) * p["lift"]
        g["elev"].rotation_euler.x = -g["tilt"] * p["aim"]
        for ch in g["elev"].children:
            if ch.name.startswith("zs_recoil"):
                ch.location.z = p["recoil"]
    glow = p["glow"]
    s = STYLE[level]["glow"]
    set_strength(s, glow)
    if level == 9:
        set_strength("magic_violet", 1.0 + 0.8 * p["open"] + 0.5 * glow)
    if level == 10:
        set_strength("rune_gold", 1.0 + 1.5 * p["open"] + 0.8 * glow)
    if level == 11:
        dz = -0.75 * p["dock"]
        a = ANCHORS[11]
        fc = Vector(a["fc"])
        RIG["citadel"].location.z = dz
        for o in scene.objects:
            if o.get("strike") or o.hide_render or o.get("terrain") or o.type not in ("MESH", "EMPTY"):
                continue
            if o.parent is None or o.type != "MESH":
                continue
            bb = [o.matrix_world @ Vector(v) for v in o.bound_box]
            m = sum(bb, Vector()) / 8
            if (Vector((m.x - fc.x, m.y - fc.y))).length < 3.4 and m.z > a["ez"] + 0.9:
                o.location.z += dz
        set_strength("magic_violet", 1.0 + 0.6 * p["dock"] + 0.6 * glow)
        set_strength("rune_gold", 1.0 + 0.4 * p["aim"] + 0.5 * glow)
        _l11_halos(scene, p, dz)
    bpy.context.view_layer.update()


def _b9_links(k, root, a):
    """Level 9: the violet magic leaves the dome tips and runs from the amethyst down into each gun's
    breech as the guns rise (built in its final place for this frame)."""
    from .hq_top import magic_link, tag
    from .hq_hi import _ball
    gem = Vector(a["gem"])
    for i, g in enumerate(RIG["guns"]):
        tip = Vector(a["towers"][i][1]) + Vector((0, 0, 1.75))
        z = g["z_low"] + (g["z_high"] - g["z_low"]) * FRAME["lift"]
        brc = Vector((g["car"].location.x, g["car"].location.y, z + 0.5))
        t = _ease((FRAME["lift"] - 0.35) / 0.5)
        out = Vector((math.cos(g["car"].rotation_euler.z + PI / 2), math.sin(g["car"].rotation_euler.z + PI / 2), 0))
        coil = brc + out * 0.45 + Vector((0, 0, 0.7))           # beside the gun's coils, above the petals
        end = tip.lerp(coil, t)
        tag(_ball(k, root, end, 0.1, "magic_violet"), f"zs_b9_{i}")
        magic_link(k, root, end, gem + (end - gem).normalized() * 0.8, seed=40 + i, turns=1.4, group=f"zs_b9_{i}")


def _l11_halos(scene, p, dz):
    """Swing the two rings of light round the crown into line in front of the emitter."""
    import bpy
    a = ANCHORS[11]
    bpy.context.view_layer.update()
    g = RIG["guns"][0]
    m = RIG["muzzles"][0].matrix_world.translation
    d = (g["elev"].matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    t = _ease((p["aim"] - 0.0) / 1.0) if p["phase"] == "open" else 1.0
    for grp, c0, dist, scl in (("halo2", a["halo2"], 0.9, 0.65), ("halo", a["halo"], 2.0, 0.55)):
        c0 = Vector(c0) + Vector((0, 0, dz))
        target = m + d * dist
        c = c0.lerp(target, t)
        q = Quaternion().slerp(Vector((0, 0, 1)).rotation_difference(d), t)
        sc = 1.0 + (scl - 1.0) * t
        M = Matrix.Translation(c) @ q.to_matrix().to_4x4() @ Matrix.Scale(sc, 4) @ Matrix.Translation(-c0)
        for o in scene.objects:
            if o.get("glow_group") == grp and not o.get("strike"):
                o.matrix_world = M @ o.matrix_world.copy()
    for o in scene.objects:                                       # the crown's rays of light give way
        if str(o.get("glow_group", "")).startswith("ray") and not o.get("strike") and t > 0.02:
            o.hide_render = True
