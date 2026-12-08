"""Armoured assault tower of the Iron Concord (bg: „Щурмова кула“), a siege enemy
(thread "Plan modernised siege enemies", user 2026-12-07; the reserve „обсадна кула“
modernised). Built at real size from the user's Gemini reference
(art-briefs/siege-refs/tower_hero.jpg): a tapering riveted steel girder tower, 6 m over
the deck, on a tracked chassis 6 m long. Three armoured bands with firing slits and
oxblood stripes, open lattice storeys between them where the soldiers stand, the
parapet on top with a chain winch, the timber drawbridge on a steel frame folded up
against the front on chains, a door at the foot, the emblem on the front, a horizontal
boiler with a stack behind the tower, the Concord flag on the rear corner.

The tallest enemy on the field. Movement: tracks run (4 frames). Faces local +Y.
Returns (root, root).
"""
import math

from mathutils import Vector

from .. import materials_photoreal as mp
from ..geo import Kit
from . import faction as fx
from . import vehicle

SPRITE_FRAME_M = 15.0
LENGTH_M = 6.2
RADIUS_M = 3.0            # proposed game radius 0.75 tiles
G, WORN, TRACK = "paint_siege", "paint_siege_worn", "track_steel"
RED = fx.RED
WOOD = "timber_tarred"

TRACK_X, TRACK_W, THICK, GROUSER = 1.45, 0.8, 0.07, 0.035   # big wide tracks (user 2026-12-08)
ROAD_Y = (1.85, 1.1, 0.35, -0.4, -1.15, -1.9)
IDLER_YZ, SPROCKET_YZ = (2.8, 0.5), (-2.8, 0.5)
N_ROAD, N_IDLER, N_SPROCKET = 12, 16, 16
PITCH = 0.18
DECK_Z = 1.05

TY = 0.55                  # tower centre on the hull
Z0, Z1 = DECK_Z, 7.1       # tower foot and top
H0, H1 = 1.25, 1.02        # half width at foot and top
# from the reference: a tall solid foot with the door, then two storeys that are each a
# chest-high slit wall with an open gap above it where the soldiers show, the parapet
BANDS = [(Z0, 2.5, "solid"), (2.5, 3.4, "slits"), (4.3, 5.2, "slits"), (6.0, Z1, "parapet")]
FLOORS = (2.5, 4.3, 6.0)
OPEN = ((3.4, 4.3), (5.2, 6.0))

# where the game puts its smoke_plume effect (stack mouths, model metres, unit facing +Y)
SMOKE_POINTS = [(0.35, -1.25, DECK_Z + 0.62 + 1.87)]

MOVE_FRAMES = 4
MOVE_KIND = "tracks"
PLAN = vehicle.TrackPlan(ROAD_Y, IDLER_YZ, SPROCKET_YZ, N_ROAD, N_IDLER, N_SPROCKET, PITCH, THICK, GROUSER)
MOVE_CYCLE_M = PLAN.step
_MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)


def set_move_frame(f, scene=None):
    _MOTION.set(f)


def build(style, level=1):
    global _MOTION
    _MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)
    k = Kit(style)
    root = k.empty("siegetower")
    mp.set_reference(root)
    for sx in (-1, 1):
        PLAN.build(k, root, _MOTION, sx * TRACK_X, TRACK_W, G, WORN, TRACK, arms=True)
    _hull(k, root)
    _tower(k, root)
    _ramp(k, root)
    _boiler(k, root)
    from . import crew
    # two riflemen per storey, standing at the side walls looking out over them
    for i, (x, y, z, yaw) in enumerate(((0.88, TY + 0.4, FLOORS[0], -1.45), (-0.88, TY - 0.35, FLOORS[0], 1.6),
                                         (0.8, TY - 0.3, FLOORS[1], -1.7), (-0.8, TY + 0.35, FLOORS[1], 1.45),
                                         (0.35, TY - 0.8, FLOORS[0], 2.9), (-0.3, TY - 0.75, FLOORS[1], 3.3))):
        crew.rifleman(k, root, (x, y, z + 0.04), yaw, i)
    return root, root


def hw(z):
    """Half width of the tower at height z."""
    return H0 + (H1 - H0) * (z - Z0) / (Z1 - Z0)


# ---------------------------------------------------------------------------
def _hull(k, root):
    k.box("hull", (2.1, 5.6, 0.6), (0, 0.0, 0.75), WORN, parent=root, bevel=0.02)
    k.box("deck", (3.2, 5.9, 0.07), (0, 0.0, DECK_Z), G, parent=root, bevel=0.01)
    for sx in (-1, 1):
        k.box("fender", (TRACK_W + 0.1, 5.9, 0.03), (sx * TRACK_X, 0.0, DECK_Z - 0.02), WORN, parent=root, bevel=False)
        fx.rivets(k, root, (sx * 1.6, -2.85, DECK_Z), (sx * 1.6, 2.85, DECK_Z), 24, (sx, 0, 0), r=0.015)
        for y in (-2.4, 2.4):
            k.box("deck_box", (0.4, 0.5, 0.3), (sx * 1.2, y, DECK_Z + 0.18), G, parent=root, bevel=0.015)
    k.box("glacis", (2.2, 0.08, 0.6), (0, 2.98, 0.82), G, rot=(-0.5, 0, 0), parent=root, bevel=0.01)
    for sx in (-1, 1):
        fx.lamp(k, root, (sx * 0.8, 3.05, 1.1), (0, 1, 0.1), r=0.09)


def _girder(k, root, p0, p1, w=0.16):
    """Riveted steel member (angle iron look: a box with a lip)."""
    k.beam("girder", p0, p1, (w, w), WORN, parent=root, bevel=0.01)


def _tower(k, root):
    # corner posts (tapering) and ring beams at each band edge
    rings = sorted({Z0 + 0.05, 2.5, 3.4, 4.3, 5.2, 6.0, Z1})
    for sx in (-1, 1):
        for sy in (-1, 1):
            p0 = (sx * hw(Z0), TY + sy * hw(Z0), Z0)
            p1 = (sx * hw(Z1), TY + sy * hw(Z1), Z1)
            _girder(k, root, p0, p1, 0.2)
    for z in rings:
        h = hw(z)
        for s in (-1, 1):
            _girder(k, root, (-h, TY + s * h, z), (h, TY + s * h, z), 0.13)
            _girder(k, root, (s * h, TY - h, z), (s * h, TY + h, z), 0.13)
    # mid posts on each face
    for s in (-1, 1):
        _girder(k, root, (0, TY + s * hw(Z0), Z0), (0, TY + s * hw(Z1), Z1), 0.12)
        _girder(k, root, (s * hw(Z0), TY, Z0), (s * hw(Z1), TY, Z1), 0.12)
    # open storeys: X bracing in each half face
    for za, zb in OPEN:
        ha, hb = hw(za), hw(zb)
        for s in (-1, 1):
            for half in (-1, 1):
                # front/back faces (along X)
                a0, a1 = (half * 0.0, half * ha), (half * 0.0, half * hb)
                _girder(k, root, (0, TY + s * ha, za), (half * hb, TY + s * hb, zb), 0.08)
                _girder(k, root, (half * ha, TY + s * ha, za), (0, TY + s * hb, zb), 0.08)
                # side faces (along Y)
                _girder(k, root, (s * ha, TY, za), (s * hb, TY + half * hb, zb), 0.08)
                _girder(k, root, (s * ha, TY + half * ha, za), (s * hb, TY, zb), 0.08)
    # armour bands: plates on all four faces, rivets, slits, red stripes
    for za, zb, kind in BANDS:
        zm = (za + zb) / 2
        h = hw(zm) + 0.05
        for s in (-1, 1):
            for face in ("y", "x"):
                if face == "y":
                    loc, size, n = (0, TY + s * h, zm), (2 * h, 0.05, zb - za), (0, s, 0)
                else:
                    loc, size, n = (s * h, TY, zm), (0.05, 2 * h, zb - za), (s, 0, 0)
                k.box("armour_plate", size, loc, G, parent=root, bevel=0.008)
                _face_details(k, root, face, s, h, za, zb, kind)
    # floors (timber) seen through the open storeys
    for z in FLOORS:
        h = hw(z) - 0.05
        k.box("floor", (2 * h, 2 * h, 0.08), (0, TY, z), WOOD, parent=root, bevel=0.01)
    # door at the foot (left side), emblem on the front
    k.box("door", (0.04, 0.8, 1.35), (-hw(1.7) - 0.09, TY - 0.45, DECK_Z + 0.72), WORN, parent=root, bevel=0.012)
    for dz in (0.35, 1.05):
        k.cylinder("door_hinge", 0.03, 0.12, (-hw(1.7) - 0.12, TY - 0.86, DECK_Z + dz), "brass", segs=8, parent=root,
                   bevel=False)
    k.box("door_handle", (0.04, 0.05, 0.16), (-hw(1.7) - 0.12, TY - 0.15, DECK_Z + 0.75), "iron_black",
          parent=root, bevel=False)
    fx.emblem(k, root, (hw(1.9) + 0.085, TY + 0.55, 1.9), (1, 0, 0), r=0.34)
    fx.emblem(k, root, (-hw(1.9) - 0.085, TY + 0.55, 2.1), (-1, 0, 0), r=0.3)
    # winch on the parapet front and the flag on the rear corner
    zt = Z1 + 0.05
    h = hw(Z1)
    for sx in (-1, 1):
        k.box("winch_stand", (0.08, 0.3, 0.5), (sx * 0.55, TY + h - 0.25, zt + 0.25), WORN, parent=root, bevel=0.01)
    k.cylinder("winch_drum", 0.16, 1.0, (-0.5, TY + h - 0.25, zt + 0.42), "iron_black", segs=20,
               rot=(0, math.pi / 2, 0), parent=root, bevel=0.01)
    for i in range(10):
        k.torus("winch_chain", 0.17, 0.02, (-0.42 + i * 0.09, TY + h - 0.25, zt + 0.42), "iron_black",
                rot=(0, math.pi / 2, 0), parent=root, segs=18, tube_segs=4)
    k.torus("winch_wheel", 0.25, 0.02, (0.65, TY + h - 0.25, zt + 0.42), "iron_black", rot=(0, math.pi / 2, 0),
            parent=root, segs=24, tube_segs=5)
    fx.pennant(k, root, (-h + 0.05, TY - h + 0.05, zt), h=1.6, w=0.9)


def _face_details(k, root, face, s, h, za, zb, kind):
    """Slits, red stripe and rivet rows on one face of one armour band."""
    def P(u, z, out=0.03):
        if face == "y":
            return (u, TY + s * (h + out), z)
        return (s * (h + out), TY + u, z)

    n = (0, s, 0) if face == "y" else (s, 0, 0)
    for z in (za + 0.06, zb - 0.06):
        fx.rivets(k, root, P(-h + 0.08, z), P(h - 0.08, z), 12, n, r=0.016)
    stripe_z = zb - 0.28 if kind != "solid" else za + 0.95
    if face == "y":
        k.box("band_stripe", (2 * h - 0.04, 0.012, 0.16), P(0, stripe_z, 0.03), RED, parent=root, bevel=False)
    else:
        k.box("band_stripe", (0.012, 2 * h - 0.04, 0.16), P(0, stripe_z, 0.03), RED, parent=root, bevel=False)
    slit_z = {"solid": za + 1.05, "slits": (za + zb) / 2 + 0.05, "parapet": (za + zb) / 2 + 0.1}[kind]
    for u in (-h * 0.72, -h * 0.28, h * 0.28, h * 0.72):
        size = (0.3, 0.02, 0.13) if face == "y" else (0.02, 0.3, 0.13)
        k.box("firing_slit", size, P(u, slit_z, 0.035), "iron_black", parent=root, bevel=False)
        hood = (0.36, 0.06, 0.03) if face == "y" else (0.06, 0.36, 0.03)
        k.box("slit_hood", hood, P(u, slit_z + 0.09, 0.05), WORN, parent=root, bevel=False)
    seam = (0.09, 0.02, zb - za) if face == "y" else (0.02, 0.09, zb - za)
    k.box("plate_seam", seam, P(0.0, (za + zb) / 2, 0.035), WORN, parent=root, bevel=False)
    fx.rivets(k, root, P(0.0, za + 0.1, 0.05), P(0.0, zb - 0.1, 0.05), max(3, int((zb - za) / 0.16)), n, r=0.015)


def _ramp(k, root):
    """Timber drawbridge on a steel frame, hinged at the front, folded up and leaning out,
    held by chains from the winch."""
    zh = 4.3
    yf = TY + hw(zh) + 0.12
    r = k.empty("ramp", (0, yf, zh), parent=root)
    r.rotation_euler = (math.radians(-36), 0, 0)     # top leans well forward, as in the reference
    L, W = 3.0, 2.2
    for sx in (-1, 1):
        k.box("ramp_side", (0.1, 0.14, L), (sx * (W / 2 - 0.05), 0.0, L / 2), WORN, parent=r, bevel=0.01)
        fx.rivets(k, r, (sx * (W / 2 - 0.05), 0.075, 0.1), (sx * (W / 2 - 0.05), 0.075, L - 0.1), 10, (0, 1, 0),
                  r=0.015)
    for z in (0.05, L - 0.05, L / 2):
        k.box("ramp_cross", (W, 0.12, 0.1), (0, 0.0, z), WORN, parent=r, bevel=0.008)
    for i in range(14):
        z = 0.12 + i * (L - 0.24) / 13
        k.box("ramp_plank", (W - 0.2, 0.06, (L - 0.24) / 13 - 0.012), (0, -0.04, z), "timber_raw", parent=r,
              bevel=0.006)
    for a, b in (((-W / 2 + 0.1, 0.1), (W / 2 - 0.1, L / 2)), ((W / 2 - 0.1, 0.1), (-W / 2 + 0.1, L / 2)),
                 ((-W / 2 + 0.1, L / 2), (W / 2 - 0.1, L - 0.1)), ((W / 2 - 0.1, L / 2), (-W / 2 + 0.1, L - 0.1))):
        k.beam("ramp_brace", (a[0], 0.04, a[1]), (b[0], 0.04, b[1]), (0.06, 0.03), WORN, parent=r, bevel=False)
    for sx in (-1, 1):
        k.cylinder("ramp_hinge", 0.07, 0.22, (sx * 0.6 - 0.11, -0.05, 0.0), "iron_forged", segs=12,
                   rot=(0, math.pi / 2, 0), parent=r, bevel=False)
    # chains from the winch to the top corners of the ramp
    from .ram import _chain
    ang = math.radians(-36)
    for sx in (-1, 1):
        cy = yf + L * math.sin(-ang) * 1.0
        cz = zh + L * math.cos(ang)
        corner = (sx * (W / 2 - 0.05), cy, cz)
        anchor = (sx * 0.45, TY + hw(Z1) - 0.25, Z1 + 0.47)
        _chain(k, root, anchor, corner, r=0.04)


def _boiler(k, root):
    """Horizontal boiler with a brass dome and the stack, behind the tower."""
    bx, zc = 0.35, DECK_Z + 0.62
    k.tube("boiler", (bx, -0.95, zc), (bx, -2.75, zc), 0.58, "iron_worn", parent=root, segs=36)
    for y in (-1.2, -1.75, -2.35):
        k.tube("boiler_band", (bx, y, zc), (bx, y - 0.06, zc), 0.595, "brass", parent=root, segs=36, bevel=False)
    k.cylinder("smokebox_door", 0.48, 0.05, (bx, -2.76, zc), WORN, segs=32, rot=(math.pi / 2, 0, 0), parent=root,
               bevel=0.015)
    k.lathe("steam_dome", [(0.0, 0.2), (0.12, 0.19), (0.22, 0.12), (0.26, 0.0)], "brass", segs=24,
            loc=(bx, -2.0, zc + 0.54), rot=(math.pi / 2, 0, 0), parent=root)
    k.tube("stack", (bx, -1.25, zc + 0.5), (bx, -1.25, zc + 1.75), 0.15, "iron_black", parent=root, segs=18)
    k.cylinder("stack_cap", 0.22, 0.12, (bx, -1.25, zc + 1.75), "iron_black", segs=18, parent=root,
               radius_top=0.16)
    k.tube("stack_band", (bx, -1.25, zc + 1.0), (bx, -1.25, zc + 1.08), 0.165, "brass", parent=root, segs=18,
           bevel=False)
    fx.gauge(k, root, (bx + 0.45, -2.3, zc + 0.45), (1, 0, 0.6), r=0.08)
    k.hose("steam_pipe", [(bx + 0.5, -1.0, zc + 0.1), (bx + 0.75, -0.7, zc), (bx + 0.8, -0.4, DECK_Z + 0.2)], 0.04,
           "brass", parent=root)
    k.hose("steam_pipe", [(bx - 0.4, -1.05, zc + 0.3), (bx - 0.6, -0.75, zc + 0.5), (bx - 0.7, -0.45, zc + 0.6)],
           0.035, "copper", parent=root)
    k.box("coal_box", (0.8, 0.9, 0.45), (-0.95, -2.2, DECK_Z + 0.26), WORN, parent=root, bevel=0.02)
