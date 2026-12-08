"""Steam repair wagon of the Iron Concord (bg: „Ремонтна кола“, game id `wagon`): a road
locomotive that carries its own workshop. Matched to the user's Gemini reference
(art-briefs/new-enemies-gemini/wagon.jpg, wagon_views.jpg), 2026-12-07.

Layout (front +Y): a horizontal riveted boiler with two red bands, its smokebox and tall
chimney at the front, a tall brass steam dome behind the chimney, a single cylinder on
top driving a big spoked flywheel on the left; small spoked front wheels under the
smokebox; a tall gabled workshop box over two pairs of big spoked iron rear wheels
(tandem); on the left wall a top-hinged awning flap propped open over a tool board and a
bench; cog wheels on the front wall corners; a red gantry crane on the roof (two A-frames,
a top beam running out past the rear, a diagonal down to the hook and chain); welding gas
bottles and a hose coil between the rear wheels; an anvil on the roof front; a toolbox on
the frame.

Colour (user rule 2026-12-07): everything that mends other units is weathered red / rust,
so the body is `paint_repair`; the crane is bright `paint_red`, bands faction oxblood.

Movement: iron wheels roll (4 frames). Rear: 8 spokes, r 0.8 m; front: 5 spokes,
r 0.5 m; both repeat every 2*pi*r/n_spokes = 0.6283 m.
"""
import math

from .. import materials_photoreal as mp
from ..geo import Kit
from . import faction as fx
from . import vehicle

SPRITE_FRAME_M = 13.0
LENGTH_M = 6.4
RADIUS_M = 3.1
G, WORN = "paint_repair", "paint_repair_worn"
CRANE = "paint_red"
# measured off the user's Gemini sheet (side view, 47 px/m, 2026-12-08)
R_REAR = 0.85
R_FRONT = R_REAR * 8 / 12           # 12 rear spokes, 8 front: both repeat every 0.445 m
REAR_Y = (-0.42, -2.12)
Y_FRONT = 2.67
X_REAR, X_FRONT = 1.2, 0.75
FRAME_Z = 1.05
WS_Y0, WS_Y1 = -3.2, 0.12          # workshop box, rear .. front
WS_W = 0.95                        # half width
WS_ZB, WS_ZT = 1.55, 3.35          # floor, eaves
WS_ZR = 3.55                       # ridge
BOILER_OFS = (0.0, 0.35, 0.33)     # the boiler group sits here (its own axis at ZC0)
ZC = 1.44 + 0.33                   # boiler axis (world)

MOVE_FRAMES = 4
MOVE_KIND = "wheels"
MOVE_CYCLE_M = 2 * math.pi * R_REAR / 12
_MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)


def set_move_frame(f, scene=None):
    _MOTION.set(f)


def build(style, level=1):
    global _MOTION
    _MOTION = vehicle.Motion(MOVE_FRAMES, MOVE_CYCLE_M)
    k = Kit(style)
    root = k.empty("wagon")
    mp.set_reference(root)
    for sx in (-1, 1):
        for y in REAR_Y:
            _iron_wheel(k, root, (sx * X_REAR, y, R_REAR), R_REAR, 0.28, 12, 24, sx)
        _iron_wheel(k, root, (sx * X_FRONT, Y_FRONT, R_FRONT), R_FRONT, 0.16, 8, 16, sx)
    _frame(k, root)
    _boiler(k, root)
    _workshop(k, root)
    _crane(k, root)
    return root, root


def _iron_wheel(k, parent, loc, r, width, spokes, strakes, sx):
    """Traction-engine wheel: flat iron tyre with diagonal strakes, red-painted spokes
    and felloe, a cast hub with a brass cap."""
    w = k.empty("wheel", loc, parent=parent)
    h = width / 2
    vehicle.ring_lathe(k, "iron_tyre", [(-h, r * 0.9), (-h, r * 0.985), (h, r * 0.985), (h, r * 0.9)],
                       "iron_worn", segs=56, rot=vehicle.AXLE_X, parent=w)
    vehicle.ring_lathe(k, "felloe", [(-h * 0.6, r * 0.8), (-h * 0.6, r * 0.9), (h * 0.6, r * 0.9), (h * 0.6, r * 0.8)],
                       G, segs=48, rot=vehicle.AXLE_X, parent=w)
    for i in range(strakes):
        a = 2 * math.pi * i / strakes
        k.box("strake", (width * 1.05, 0.06, 0.035), (0, r * math.cos(a), r * math.sin(a)), "iron_black",
              rot=(a - math.pi / 2, 0, 0.5), parent=w, bevel=0.006)
    for i in range(spokes):
        a = 2 * math.pi * (i + 0.5) / spokes
        c, s = math.cos(a), math.sin(a)
        k.tube("spoke", (0, r * 0.16 * c, r * 0.16 * s), (0, r * 0.82 * c, r * 0.82 * s), 0.032 * r / 0.8 + 0.008,
               G, parent=w, segs=8, bevel=False)
    k.cylinder("hub", r * 0.17, width * 0.9, (0, 0, 0), "iron_black", segs=20, rot=(0, math.pi / 2, 0), parent=w,
               bevel=0.01)
    k.cylinder("hub_cap", r * 0.09, 0.06, (sx * width * 0.5, 0, 0), "brass", segs=16, rot=(0, math.pi / 2, 0),
               parent=w, bevel=0.006)
    _MOTION.wheel(w, r)
    return w


def _frame(k, root):
    """Riveted iron frame, axles, front perch, toolbox, drive chain."""
    for sx in (-1, 1):
        k.box("frame_rail", (0.1, 6.2, 0.26), (sx * 0.5, -0.2, FRAME_Z - 0.05), "iron_black", parent=root, bevel=0.01)
        fx.rivets(k, root, (sx * 0.555, -3.2, FRAME_Z), (sx * 0.555, 2.4, FRAME_Z), 20, (sx, 0, 0), r=0.014)
        for y in REAR_Y:
            k.box("spring", (0.12, 0.8, 0.08), (sx * 0.68, y, FRAME_Z - 0.12), "iron_black", parent=root, bevel=0.01)
    for y in REAR_Y:
        k.tube("rear_axle", (-X_REAR, y, R_REAR), (X_REAR, y, R_REAR), 0.07, "iron_black", parent=root, segs=12)
    k.tube("front_axle", (-X_FRONT, Y_FRONT, R_FRONT), (X_FRONT, Y_FRONT, R_FRONT), 0.06, "iron_black", parent=root,
           segs=12)
    k.cylinder("perch", 0.14, 0.3, (0, Y_FRONT, R_FRONT + 0.2), "iron_black", segs=16, parent=root)
    # toolbox hung on the left rail under the boiler's back end, drive chain to the front axle
    k.box("toolbox", (0.34, 0.5, 0.34), (-0.72, 0.45, FRAME_Z - 0.2), WORN, parent=root, bevel=0.012)
    k.box("toolbox_lid", (0.36, 0.52, 0.04), (-0.72, 0.45, FRAME_Z - 0.01), G, parent=root, bevel=0.006)
    k.tube("steer_chain", (-0.45, 0.1, FRAME_Z - 0.2), (-0.45, Y_FRONT - 0.2, R_FRONT + 0.1), 0.012, "steel_worn",
           parent=root, segs=6, bevel=False)


def _boiler(k, root):
    """Boiler barrel, smokebox, chimney, brass dome, cylinder and flywheel."""
    zc = 1.44
    root = k.empty("boiler_grp", BOILER_OFS, parent=root)
    k.tube("boiler", (0, 0.0, zc), (0, 2.3, zc), 0.5, G, parent=root, segs=32)
    for y in (0.55, 1.5):
        k.torus("boiler_band", 0.512, 0.03, (0, y, zc), "brass", rot=(math.pi / 2, 0, 0), parent=root, segs=40,
                tube_segs=6)
    for y in (0.15, 1.0, 2.1):
        for i in range(16):
            a = 2 * math.pi * i / 16
            k.cylinder("rivet", 0.016, 0.02, (0.505 * math.cos(a), y, zc + 0.505 * math.sin(a)), "iron_black",
                       segs=6, parent=root, bevel=False)
    k.tube("smokebox", (0, 2.3, zc), (0, 2.8, zc), 0.53, WORN, parent=root, segs=32)
    k.torus("smokebox_ring", 0.53, 0.025, (0, 2.3, zc), "iron_black", rot=(math.pi / 2, 0, 0), parent=root, segs=40,
            tube_segs=4)
    k.cylinder("smokebox_door", 0.46, 0.06, (0, 2.83, zc), "iron_worn", segs=32, rot=(math.pi / 2, 0, 0),
               parent=root, bevel=0.02)
    for i in range(12):
        a = 2 * math.pi * i / 12
        k.cylinder("door_rivet", 0.018, 0.03, (0.4 * math.cos(a), 2.87, zc + 0.4 * math.sin(a)), "iron_black",
                   segs=6, rot=(math.pi / 2, 0, 0), parent=root, bevel=False)
    k.box("door_dog", (0.05, 0.05, 0.36), (0.3, 2.88, zc), "iron_black", parent=root, bevel=False)
    k.box("saddle", (0.6, 0.4, 0.7), (0, 2.35, zc - 0.7), "iron_black", parent=root, bevel=0.01)
    # chimney: tall black stack, brass band low, brass rim at the top
    k.tube("chimney", (0, 2.55, zc + 0.45), (0, 2.55, 3.75), 0.13, "iron_black", parent=root, segs=20)
    k.cylinder("chimney_base", 0.2, 0.14, (0, 2.55, zc + 0.56), "brass", segs=20, parent=root, radius_top=0.15)
    k.cylinder("chimney_rim", 0.17, 0.2, (0, 2.55, 3.75), "brass", segs=20, parent=root, radius_top=0.15)
    k.cylinder("chimney_mouth", 0.13, 0.04, (0, 2.55, 3.84), "stone_black", segs=20, parent=root, bevel=False)
    # tall brass steam dome (bell top with a pip), safety valve
    k.lathe("dome", [(0.0, 0.26), (0.06, 0.26), (0.08, 0.21), (0.55, 0.21), (0.7, 0.17), (0.8, 0.08), (0.84, 0.0)],
            "brass", segs=28, loc=(0, 1.95, zc + 0.42), rot=(math.pi / 2, 0, 0), parent=root)
    k.cylinder("dome_pip", 0.035, 0.12, (0, 1.95, zc + 1.26), "brass", segs=10, parent=root)
    k.cylinder("safety_valve", 0.045, 0.22, (0.12, 1.65, zc + 0.6), "brass", segs=12, parent=root)
    # single cylinder on top behind the dome, crosshead, crank to the flywheel on the left
    k.tube("cylinder_block", (0, 0.65, zc + 0.6), (0, 1.35, zc + 0.6), 0.16, "iron_worn", parent=root, segs=18)
    k.tube("piston_rod", (0, 0.65, zc + 0.6), (0, 0.2, zc + 0.6), 0.03, "steel_polished", parent=root, segs=8)
    k.box("guide_bar", (0.2, 0.5, 0.04), (0, 0.4, zc + 0.52), "steel_worn", parent=root, bevel=False)
    k.box("governor", (0.08, 0.08, 0.3), (0.25, 0.9, zc + 0.6), "brass", parent=root, bevel=0.01)
    fw = (-0.72, 0.4, 2.47 - 0.33)
    k.tube("crank_shaft", (0.1, fw[1], fw[2]), fw, 0.04, "steel_worn", parent=root, segs=10)
    vehicle.ring_lathe(k, "flywheel_rim", [(-0.05, 0.6), (-0.05, 0.68), (0.05, 0.68), (0.05, 0.6)], "iron_worn",
                       segs=48, loc=fw, rot=vehicle.AXLE_X, parent=root)
    for i in range(6):
        a = 2 * math.pi * i / 6
        k.tube("flywheel_spoke", (fw[0], fw[1] + 0.08 * math.cos(a), fw[2] + 0.08 * math.sin(a)),
               (fw[0], fw[1] + 0.61 * math.cos(a), fw[2] + 0.61 * math.sin(a)), 0.025, "iron_worn", parent=root,
               segs=8, bevel=False)
    k.cylinder("flywheel_hub", 0.1, 0.14, fw, "brass", segs=16, rot=(0, math.pi / 2, 0), parent=root, bevel=False)
    fx.gauge(k, root, (0.3, 0.02, zc + 0.3), (0, -1, 0), r=0.07)
    fx.lamp(k, root, (0.42, 2.85, zc + 0.4), (0, 1, 0), r=0.08)
    k.hose("feed_pipe", [(0.45, 0.1, zc - 0.25), (0.5, 1.0, zc - 0.2), (0.48, 2.2, zc - 0.15)], 0.025, "copper",
           parent=root)


def _workshop(k, root):
    """Tall gabled workshop box over the tandem rear wheels."""
    y0, y1, w, zb, zt, zr = WS_Y0, WS_Y1, WS_W, WS_ZB, WS_ZT, WS_ZR
    sections = [(y, [(0.0, zb), (w, zb), (w, zt), (0.0, zr)]) for y in (y0, y1)]
    vehicle.hull(k, "workshop", sections, G, root)
    # roof plates overhang the walls; panel seams and rivet rows on the walls
    th = math.atan2(zr - zt, w)
    half = math.hypot(w + 0.18, (zr - zt) * (w + 0.18) / w) / 2
    for sx in (-1, 1):
        k.box("roof", (2 * half, y1 - y0 + 0.3, 0.05),
              (sx * (w + 0.18) / 2, (y0 + y1) / 2, zt + (zr - zt) / 2 - 0.02), G,
              rot=(0, sx * th, 0), parent=root, bevel=0.008)
        for y in (y0 + 0.02, (y0 + y1) / 2, y1 - 0.02):
            fx.rivets(k, root, (sx * (w + 0.012), y, zb + 0.1), (sx * (w + 0.012), y, zt - 0.1), 7, (sx, 0, 0),
                      r=0.014)
        fx.rivets(k, root, (sx * (w + 0.012), y0 + 0.1, zt - 0.08), (sx * (w + 0.012), y1 - 0.1, zt - 0.08), 14,
                  (sx, 0, 0), r=0.014)
    k.box("ridge_cap", (0.12, y1 - y0 + 0.3, 0.06), (0, (y0 + y1) / 2, zr + 0.02), "iron_black", parent=root,
          bevel=0.008)
    # front wall: emblem and two cog wheels in the upper corners
    fx.emblem(k, root, (0.3, y1 + 0.015, zb + 1.0), (0, 1, 0), r=0.3)
    for sx in (-1, 1):
        _cog(k, root, (sx * (w - 0.2), y1 + 0.05, zt - 0.2), 0.2, (0, 1, 0))
    # back wall: emblem, door
    k.box("rear_door", (0.75, 0.02, 1.3), (0, y0 - 0.01, zb + 0.75), WORN, parent=root, bevel=False)
    fx.emblem(k, root, (0, y0 - 0.025, zb + 1.1), (0, -1, 0), r=0.22)
    # right wall: emblem, spare track links
    fx.emblem(k, root, (w + 0.015, (y0 + y1) / 2, zb + 1.1), (1, 0, 0), r=0.3)
    # left wall: awning flap hinged at the eaves, propped open; tool board and bench
    ya, yb = y0 + 0.35, y1 - 0.2
    ym, ln = (ya + yb) / 2, yb - ya
    k.box("opening", (0.02, ln, 0.85), (-(w + 0.001), ym, zt - 0.55), "iron_black", parent=root, bevel=False)
    k.box("tool_board", (0.03, ln - 0.1, 0.7), (-(w - 0.02), ym, zt - 0.55), "timber_oak", parent=root, bevel=False)
    import random
    rnd = random.Random(7)
    for i in range(16):
        y = ya + 0.15 + i * (ln - 0.3) / 15
        hgt = 0.25 + 0.2 * rnd.random()
        k.box("tool", (0.025, 0.03, hgt), (-(w + 0.0), y, zt - 0.4 - hgt / 2), "steel_worn", parent=root,
              bevel=False)
    a = 0.35
    fl = 0.8
    k.box("awning", (fl, ln + 0.1, 0.04), (-(w + fl / 2 * math.cos(a)), ym, zt - 0.02 - fl / 2 * math.sin(a) + 0.04),
          WORN, rot=(0, -a, 0), parent=root, bevel=0.008)
    fx.emblem(k, root, (-(w + fl * 0.55 * math.cos(a)), ym + ln * 0.25, zt + 0.02 - fl * 0.55 * math.sin(a) + 0.04),
              (-math.sin(a), 0, math.cos(a)), r=0.2)
    for dy in (-ln / 2 + 0.05, ln / 2 - 0.05):
        k.tube("awning_prop", (-(w + 0.02), ym + dy, zt - 0.95), (-(w + fl * math.cos(a)), ym + dy,
                                                                   zt - fl * math.sin(a) + 0.02), 0.015,
               "iron_black", parent=root, segs=6, bevel=False)
    k.box("bench", (0.45, ln, 0.06), (-(w + 0.22), ym, zt - 1.0), WORN, parent=root, bevel=0.006)
    k.box("vice", (0.12, 0.2, 0.14), (-(w + 0.35), ym + 0.4, zt - 0.9), "iron_clean", parent=root, bevel=0.01)
    for i in range(4):
        k.box("bench_tool", (0.2, 0.04, 0.03), (-(w + 0.25), ym - 0.6 + i * 0.25, zt - 0.955), "steel_worn",
              parent=root, rot=(0, 0, 0.4 * (i - 1.5)), bevel=False)
    # rear wall: a rack of six welding gas bottles, hose coil hung beside them (reference rear view)
    for i in range(6):
        x = -0.62 + i * 0.25
        mat = "paint_red" if i in (1, 4) else ("brass" if i == 2 else "steel_worn")
        k.cylinder("gas_bottle", 0.1, 0.9, (x, y0 - 0.16, zb - 0.55), mat, segs=18, parent=root, bevel=0.04)
        k.cylinder("bottle_valve", 0.032, 0.1, (x, y0 - 0.16, zb + 0.35), "brass", segs=10, parent=root, bevel=False)
    for z in (zb - 0.35, zb + 0.1):
        k.box("bottle_rack", (1.6, 0.04, 0.04), (0, y0 - 0.28, z), "iron_black", parent=root, bevel=False)
    k.box("rack_floor", (1.6, 0.28, 0.04), (0, y0 - 0.15, zb - 0.57), "iron_black", parent=root, bevel=False)
    k.torus("hose_coil", 0.22, 0.03, (-0.85, y0 - 0.12, zb - 0.1), "rubber", rot=(math.pi / 2, 0, 0), parent=root,
            segs=24, tube_segs=6)
    k.box("torch_box", (0.3, 0.22, 0.2), (0.55, y0 - 0.14, zb + 0.75), "iron_worn", parent=root, bevel=0.01)
    # roof front: anvil on a block
    ax, ay = -0.35, y1 - 0.35
    az = zt + (zr - zt) * (1 - abs(ax) / w)
    k.box("anvil_block", (0.25, 0.3, 0.12), (ax, ay, az + 0.02), "iron_black", parent=root, bevel=0.01)
    k.box("anvil", (0.18, 0.4, 0.14), (ax, ay, az + 0.15), "iron_black", parent=root, bevel=0.02)
    k.cylinder("anvil_horn", 0.07, 0.25, (ax, ay + 0.3, az + 0.17), "iron_black", segs=12,
               rot=(-math.pi / 2, 0, 0), radius_top=0.01, parent=root)


def _cog(k, root, loc, r, normal):
    """Exposed gear wheel on the front wall."""
    e = fx._frame(k, root, loc, normal)
    k.cylinder("cog", r * 0.85, 0.06, (0, 0, 0), "iron_black", segs=32, parent=e, bevel=0.006)
    for i in range(14):
        a = 2 * math.pi * i / 14
        k.box("cog_tooth", (0.05, r * 0.25, 0.06), (r * 0.9 * math.cos(a), r * 0.9 * math.sin(a), 0), "iron_black",
              rot=(0, 0, a - math.pi / 2), parent=e, bevel=False)
    k.cylinder("cog_hub", r * 0.22, 0.1, (0, 0, 0.02), "brass", segs=16, parent=e, bevel=False)


def _crane(k, root):
    """Red gantry crane on the roof: two A-frames straddling the ridge, a top beam running
    out past the rear wall, a diagonal down to the hook, chain and red hook."""
    w, zt, zr = WS_W, WS_ZT, WS_ZR
    ztop = zr + 0.5
    ys = (-0.6, -1.9)
    yt = -4.0
    for y in ys:
        for sx in (-1, 1):
            foot = (sx * (w - 0.1), y, zt + (zr - zt) * 0.12)
            k.beam("crane_leg", foot, (sx * 0.28, y, ztop), (0.11, 0.11), CRANE, parent=root)
        k.beam("crane_tie", (-(w - 0.3), y, zt + 0.55), ((w - 0.3), y, zt + 0.55), (0.08, 0.08), CRANE, parent=root)
    for sx in (-1, 1):
        k.beam("crane_top", (sx * 0.28, ys[0] + 0.25, ztop + 0.05), (sx * 0.28, yt, ztop + 0.05), (0.12, 0.16),
               CRANE, parent=root)
    for y in (ys[0] + 0.2, ys[1], -3.2, yt + 0.05):
        k.beam("crane_cross", (-0.32, y, ztop + 0.05), (0.32, y, ztop + 0.05), (0.07, 0.1), CRANE, parent=root)
    # diagonal brace between the A-frames (the "N" seen from the side)
    k.beam("crane_diag", (0.28, ys[0], zt + 0.6), (0.28, ys[1], ztop), (0.08, 0.08), CRANE, parent=root)
    # back-stay from the beam end down to the rear corner of the roof
    tip = (0, yt, ztop - 0.05)
    k.beam("crane_stay", (0, yt + 0.1, ztop), (0, -3.25 + 0.1, zt + 0.1), (0.1, 0.1), CRANE, parent=root)
    k.cylinder("sheave", 0.1, 0.06, (0, yt, ztop - 0.12), "iron_black", segs=16, rot=(0, math.pi / 2, 0),
               parent=root, bevel=False)
    k.tube("hook_chain", (0, yt, ztop - 0.2), (0, yt, zt - 0.7), 0.016, "steel_worn", parent=root, segs=6,
           bevel=False)
    k.cylinder("hook_block", 0.08, 0.2, (0, yt, zt - 0.78), CRANE, segs=12, parent=root, bevel=0.01)
    k.torus("hook", 0.08, 0.025, (0, yt, zt - 0.98), CRANE, rot=(math.pi / 2, 0, 0), parent=root, segs=14,
            tube_segs=5)
    k.cylinder("winch_drum", 0.1, 0.3, (0, ys[1] + 0.25, ztop - 0.25), "iron_black", segs=16,
               rot=(0, math.pi / 2, 0), parent=root)
    for i in range(3):
        k.tube("stay_wire", (0.2, ys[1], ztop + 0.1), (0.15, yt + 0.4 + i * 0.15, ztop - 0.3 - i * 0.25), 0.008,
               "steel_worn", parent=root, segs=4, bevel=False)
    fx.pennant(k, root, (-0.28, ys[0], ztop + 0.1), h=0.9, w=0.4)
