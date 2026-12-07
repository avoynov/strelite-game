"""HQ levels 6-9 (sketch stage, 2026-11-28): two directions, picked with env HQ_DIR=A|B.

The silhouette rule of hq.py holds: a rectangular house on the 2 x 2 tile square, the blue
defender flag on a mast at its front-left corner, a supply pile by the door. Each level
changes the building's own material and adds a new kind of command / signalling machine.

A „Стоманена цитадела“ (WWII military with steampunk accents)
  A6  board-formed concrete casemate, armoured shutters; carbon-arc searchlight
  A7  granite command block with steel bands, observation tower; 4-horn acoustic locator
  A8  riveted armour plate on a granite plinth, ship-bridge tier; parabolic radar dish
  A9  black granite Art-Deco stepped tower, bronze fins, gold; mooring mast + airship

B „Царски град“ (Bulgarian medieval: Tarnovo, Preslav, Nesebar; fantasy at the top)
  B6  stone and brick bands (opus mixtum), arched windows, round tower; beacon fire
  B7  white Preslav palace, glazed ceramic friezes, front arcade; lighthouse lantern
  B8  marble and gold, gilded domes on drums; great armillary sphere
  B9  marble, lapis and gold citadel; floating amethyst held by violet magic from obelisks
"""
import math
import os

from mathutils import Euler, Matrix, Vector

from . import building as bd
from . import defender

DIR = os.environ.get("HQ_DIR", "B")          # B „Царски град“ chosen 2026-11-28
PI = math.pi
CAM = -2.5            # yaw that turns a +Y facing thing toward the camera (screen front)


def build_level(k, root, rnd, level, supplies):
    if level >= 10:                                   # levels 10-11 in hq_top.py
        from . import hq_top
        {10: hq_top.l10, 11: hq_top.l11}[level](k, root, rnd)
        return
    fn = {("A", 6): _a6, ("A", 7): _a7, ("A", 8): _a8, ("A", 9): _a9,
          ("B", 6): _b6, ("B", 7): _b7, ("B", 8): _b8, ("B", 9): _b9}[(DIR, level)]
    fn(k, root, rnd)
    supplies(k, root, 5, rnd)


# -- helpers -------------------------------------------------------------------------------------
def _walls(k, root, rnd, x0, x1, y0, y1, bands, door_x, wins_f, wins_s, door=(1.2, 2.4), win=(0.7, 1.2),
           arch=0.0, mortar="slate"):
    """Masonry box of horizontal bands [(z0, h, mat, course, unit, rough)], openings on the two
    camera faces (front -Y, side +X). win openings: (s, za); arch adds height above for arched tops."""
    dw, dh = door
    ww, wh = win
    skip_f = ((door_x - dw / 2 - 0.05, door_x + dw / 2 + 0.05, 0, dh + arch),) + tuple(
        (s - ww / 2 - 0.05, s + ww / 2 + 0.05, za, za + wh + arch) for s, za in wins_f)
    skip_s = tuple((s - ww / 2 - 0.05, s + ww / 2 + 0.05, za, za + wh + arch) for s, za in wins_s)
    for z0, h, mat, course, unit, rough in bands:
        for p0, p1, sk in (((x0, y0), (x1, y0), skip_f), ((x1, y0), (x1, y1), skip_s),
                           ((x1, y1), (x0, y1), ()), ((x0, y1), (x0, y0), ())):
            bd.masonry(k, root, p0, p1, z0, h, 0.6, rnd, mat=mat, course=course, unit=unit, rough=rough,
                       skip=sk, mortar=mortar)
    top = max(z0 + h for z0, h, *_ in bands)
    k.box("core", (x1 - x0 - 0.5, y1 - y0 - 0.5, top), (0, 0, top / 2), "iron_black", parent=root, bevel=False)
    return top


def _arch(k, root, c, normal, w, mat, depth=0.62, n=11, t=0.16):
    """Semicircular arch of voussoirs springing at centre c (bottom of the half circle)."""
    nn = Vector(normal).normalized()
    yaw = math.atan2(nn.y, nn.x) + PI / 2
    tx = Vector((math.cos(yaw), math.sin(yaw), 0))
    r = w / 2 + t / 2
    for i in range(n):
        a = PI * (i + 0.5) / n
        p = Vector(c) + tx * (-math.cos(a) * r) + Vector((0, 0, math.sin(a) * r)) + nn * 0.02
        L = PI * r / n - 0.015
        m = Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(-(a - PI / 2), 4, "Y")
        k.box("voussoir", (L, depth, t), p, mat, rot=m.to_euler(), parent=root, bevel=0.01)
    k.cylinder("tympanum", w / 2, 0.02, Vector(c) - nn * 0.04, "glass", segs=24,
               rot=(PI / 2, 0, yaw), parent=root, bevel=False)


def _arched_window(k, root, c, normal, w, h, frame, arch_mat):
    bd.window(k, root, c, normal, w, h, frame=frame, sill="stone_pale", panes=(2, 3))
    _arch(k, root, Vector(c) + Vector((0, 0, h / 2)) - Vector(normal) * 0.25, normal, w + 0.08, arch_mat)


def _rot_dir(tilt, yaw):
    """Euler that points local +Y along yaw (around Z) with `tilt` up."""
    return Euler((tilt, 0, yaw), "XYZ")


def _axis(e):
    m = e.to_matrix()
    return m @ Vector((0, 1, 0)), m @ Vector((1, 0, 0)), m @ Vector((0, 0, 1))


def _railing(k, root, c, r, z, mat="iron_black", n=16, h=0.9):
    k.torus("rail", r, 0.025, Vector(c) + Vector((0, 0, z + h)), mat, parent=root, segs=40, tube_segs=6)
    k.torus("rail_mid", r, 0.015, Vector(c) + Vector((0, 0, z + h * 0.5)), mat, parent=root, segs=40, tube_segs=4)
    for i in range(n):
        a = 2 * PI * i / n
        p = Vector(c) + Vector((r * math.cos(a), r * math.sin(a), z))
        k.tube("rail_post", p, p + Vector((0, 0, h)), 0.02, mat, parent=root, segs=6, bevel=False)


def _ball(k, root, loc, r, mat, subdiv=2):
    from .trebuchet import _ball as tb
    return tb(k, root, loc, r, mat, subdiv=subdiv)


def _frustum(k, root, name, cx, cy, z, sx, sy, h, taper, mat):
    """Box with sloped sides (square frustum), half sizes sx, sy, top shrunk by `taper` (0..1)."""
    o = k.cylinder(name, 1.0, h, (cx, cy, z), mat, segs=4, radius_top=1.0 - taper, smooth=False, parent=root,
                   bevel=0.02)
    o.scale = (sx * math.sqrt(2), sy * math.sqrt(2), 1.0)
    return o


def _rivets(k, root, p0, p1, n, mat="iron_black", r=0.022, normal=(0, -1, 0)):
    nn = Vector(normal)
    rot = (PI / 2, 0, 0) if abs(nn.y) > 0.5 else (0, PI / 2, 0)
    for i in range(n):
        p = Vector(p0).lerp(Vector(p1), (i + 0.5) / n) + nn * 0.01
        k.cylinder("rivet", r, 0.025, p, mat, segs=8, rot=rot, parent=root, bevel=False)


def _lattice(k, root, base, top, r0, r1, mat, legs=4, rungs=6, rad=0.03):
    base, top = Vector(base), Vector(top)
    pts = []
    for i in range(legs):
        a = 2 * PI * i / legs + PI / legs
        d = Vector((math.cos(a), math.sin(a), 0))
        pts.append((base + d * r0, top + d * r1))
        k.tube("lat_leg", base + d * r0, top + d * r1, rad, mat, parent=root, segs=8)
    for j in range(rungs):
        t0, t1 = j / rungs, (j + 1) / rungs
        for i in range(legs):
            a0, b0 = pts[i]
            a1, b1 = pts[(i + 1) % legs]
            k.tube("lat_x", a0.lerp(b0, t0), a1.lerp(b1, t1), rad * 0.5, mat, parent=root, segs=6, bevel=False)
            k.tube("lat_r", a0.lerp(b0, t1), a1.lerp(b1, t1), rad * 0.6, mat, parent=root, segs=6, bevel=False)


# == A: steel citadel ============================================================================
def _a6(k, root, rnd):
    """Board-formed concrete casemate; armoured shutters; carbon-arc searchlight."""
    x0, x1, y0, y1 = -3.1, 3.1, -2.8, 2.8
    h = 3.6
    door_x = 3.6
    slits_f = ((1.3, 2.0), (5.2, 2.0))
    slits_s = ((1.4, 2.0), (4.2, 2.0))
    _walls(k, root, rnd, x0, x1, y0, y1, [(0, h, "concrete", 0.3, (1.4, 2.6), 0.008)], door_x, slits_f, slits_s,
           door=(1.2, 2.3), win=(1.3, 0.45), mortar="concrete")
    k.box("slab", (x1 - x0 + 0.6, y1 - y0 + 0.6, 0.55), (0, 0, h + 0.27), "concrete", parent=root, bevel=0.07)
    # armoured shutters, propped open over each slit
    for s, za in slits_f:
        k.box("visor", (1.5, 0.07, 0.6), (x0 + s, y0 - 0.45, za + 0.62), "steel_dark",
              rot=(-0.9, 0, 0), parent=root, bevel=0.01)
        k.box("slit_back", (1.3, 0.05, 0.45), (x0 + s, y0 + 0.05, za + 0.22), "iron_black", parent=root,
              bevel=False)
    for s, za in slits_s:
        k.box("visor", (0.07, 1.5, 0.6), (x1 + 0.45, y0 + s, za + 0.62), "steel_dark",
              rot=(0, -0.9, 0), parent=root, bevel=0.01)
    bd.door(k, root, (x0 + door_x, y0 - 0.25, 0.0), bd.FRONT, 1.1, 2.2, mat="steel_dark", strap="iron_black")
    k.box("door_hood", (1.8, 0.7, 0.25), (x0 + door_x, y0 - 0.45, 2.55), "concrete", parent=root, bevel=0.04)
    # upper command block, set back, with a slit window band
    z = h + 0.55
    bx0, bx1, by0, by1 = -2.7, 0.4, -0.6, 2.4
    k.box("cmd", (bx1 - bx0, by1 - by0, 2.0), ((bx0 + bx1) / 2, (by0 + by1) / 2, z + 1.0), "concrete",
          parent=root, bevel=0.05)
    k.box("cmd_slit", (bx1 - bx0 - 0.6, 0.05, 0.3), ((bx0 + bx1) / 2, by0 - 0.01, z + 1.3), "glass", parent=root,
          bevel=False)
    k.box("cmd_slit", (0.05, by1 - by0 - 0.6, 0.3), (bx1 + 0.01, (by0 + by1) / 2, z + 1.3), "glass", parent=root,
          bevel=False)
    k.box("cmd_visor", (bx1 - bx0, 0.5, 0.08), ((bx0 + bx1) / 2, by0 - 0.22, z + 1.55), "steel_dark", parent=root,
          bevel=0.01)
    k.box("cmd_visor", (0.5, by1 - by0, 0.08), (bx1 + 0.22, (by0 + by1) / 2, z + 1.55), "steel_dark", parent=root,
          bevel=0.01)
    k.box("cmd_roof", (bx1 - bx0 + 0.3, by1 - by0 + 0.3, 0.25), ((bx0 + bx1) / 2, (by0 + by1) / 2, z + 2.12),
          "concrete", parent=root, bevel=0.04)
    for i in range(3):                                            # ventilation mushrooms
        p = Vector((bx0 + 0.6 + i * 1.0, by1 - 0.6, z + 2.25))
        k.cylinder("vent", 0.09, 0.4, p, "steel_dark", segs=12, parent=root, bevel=False)
        k.cylinder("vent_cap", 0.2, 0.08, p + Vector((0, 0, 0.4)), "steel_dark", segs=16, parent=root)
    k.tube("whip", Vector((bx0 + 0.3, by0 + 0.3, z + 2.2)), Vector((bx0 + 0.3, by0 + 0.3, z + 6.0)), 0.015,
           "steel_polished", radius_end=0.006, parent=root, segs=6)
    defender.emblem(k, root, (x0 + door_x, y0 - 0.32, 2.95 + 0.2), (0, -1, 0), h=0.8)
    defender.emblem(k, root, (x1 + 0.32, 0.0, 2.9), (1, 0, 0), h=0.8)
    # carbon-arc searchlight on a round platform (A6 mechanism)
    c = Vector((1.75, -1.2, z))
    k.cylinder("sl_plinth", 1.0, 0.3, c, "concrete", segs=40, parent=root, bevel=0.03)
    _railing(k, root, c, 1.0, 0.3)
    k.cylinder("sl_turntable", 0.45, 0.18, c + Vector((0, 0, 0.3)), "steel_dark", segs=32, parent=root)
    e = _rot_dir(0.35, CAM)
    fwd, side, up = _axis(e)
    pv = c + Vector((0, 0, 1.25))
    for s in (-1, 1):
        k.beam("sl_yoke", c + Vector((0, 0, 0.45)) + side * s * 0.25, pv + side * s * 0.68, (0.08, 0.14),
               "paint_olive", parent=root)
        k.cylinder("sl_trunnion", 0.1, 0.12, pv + side * s * 0.62, "steel_dark", segs=16,
                   rot=(e.to_matrix() @ Matrix.Rotation(PI / 2, 3, "Y")).to_euler(), parent=root)
    drum = k.cylinder("sl_drum", 0.58, 1.0, pv - fwd * 0.45, "paint_olive", segs=40,
                      rot=(e.to_matrix() @ Matrix.Rotation(-PI / 2, 3, "X")).to_euler(), parent=root)
    for i in range(5):                                            # cooling fins round the lamp house
        k.torus("sl_fin", 0.6, 0.02, pv - fwd * (0.35 - i * 0.07) + up * 0.0, "steel_dark",
                rot=(e.to_matrix() @ Matrix.Rotation(PI / 2, 3, "X")).to_euler(), parent=root, segs=40, tube_segs=4)
    k.torus("sl_bezel", 0.58, 0.05, pv + fwd * 0.56, "brass", rot=(e.to_matrix() @ Matrix.Rotation(PI / 2, 3, "X")).to_euler(),
            parent=root, segs=40, tube_segs=8)
    k.cylinder("sl_lens", 0.55, 0.03, pv + fwd * 0.54, "lamp_glow", segs=40,
               rot=(e.to_matrix() @ Matrix.Rotation(-PI / 2, 3, "X")).to_euler(), parent=root, bevel=False)
    for i in range(6):                                            # louvre slats over the lens
        q = pv + fwd * 0.6 + up * (-0.42 + i * 0.17)
        k.box("sl_louvre", (1.0, 0.03, 0.06), q, "iron_black", rot=e, parent=root, bevel=False)
    k.cylinder("sl_vent", 0.16, 0.25, pv + up * 0.55 - fwd * 0.2, "steel_dark", segs=16, rot=e, parent=root)
    bd.flag_mast(k, root, (x0 - 0.55, y0 - 0.55, 0), 7.8, mat="steel_dark", finial="brass")


def _horn(k, root, throat, e, L=1.7, r0=0.07, r1=0.42, mat="paint_olive", rim="brass"):
    prof = [(L * t, r0 + (r1 - r0) * (math.exp(3.2 * t) - 1) / (math.exp(3.2) - 1)) for t in
            [i / 10 for i in range(11)]]
    inner = [(y - 0.0, max(r - 0.025, 0.0)) for y, r in reversed(prof)]
    k.lathe("horn", prof + inner, mat, segs=32, loc=throat, rot=e, parent=root)
    fwd = e.to_matrix() @ Vector((0, 1, 0))
    k.torus("horn_rim", r1, 0.025, Vector(throat) + fwd * L, rim,
            rot=(e.to_matrix() @ Matrix.Rotation(PI / 2, 3, "X")).to_euler(), parent=root, segs=40, tube_segs=6)


def _a7(k, root, rnd):
    """Granite command block, steel bands, observation tower; four-horn acoustic locator."""
    x0, x1, y0, y1 = -3.1, 3.1, -2.8, 2.8
    h = 5.0
    door_x = 3.6
    wf = ((1.3, 0.9), (1.3, 3.0), (5.2, 3.0))
    ws = ((1.4, 0.9), (4.2, 0.9), (1.4, 3.0), (4.2, 3.0))
    _walls(k, root, rnd, x0, x1, y0, y1, [(0, h, "granite_grey", 0.42, (0.8, 1.5), 0.006)], door_x, wf, ws,
           door=(1.3, 2.4), win=(0.75, 1.15))
    for s, za in wf:
        bd.window(k, root, (x0 + s, y0 - 0.27, za + 0.58), bd.FRONT, 0.75, 1.15, frame="steel_dark", sill="granite_grey")
        for sx in (-1, 1):
            k.box("shutter", (0.42, 0.05, 1.2), (x0 + s + sx * 0.66, y0 - 0.33, za + 0.58), "steel_dark",
                  rot=(0, 0, sx * 0.35), parent=root, bevel=0.008)
    for s, za in ws:
        bd.window(k, root, (x1 + 0.27, y0 + s, za + 0.58), bd.SIDE, 0.75, 1.15, frame="steel_dark", sill="granite_grey")
        for sx in (-1, 1):
            k.box("shutter", (0.05, 0.42, 1.2), (x1 + 0.33, y0 + s + sx * 0.66, za + 0.58), "steel_dark",
                  rot=(0, 0, -sx * 0.35), parent=root, bevel=0.008)
    for zb in (2.45, h - 0.15):                                  # rolled steel band courses
        k.box("band", (x1 - x0 + 0.7, y1 - y0 + 0.7, 0.22), (0, 0, zb), "steel_dark", parent=root, bevel=0.01)
        _rivets(k, root, (x0 - 0.35, y0 - 0.35, zb), (x1 + 0.35, y0 - 0.35, zb), 18)
        _rivets(k, root, (x1 + 0.35, y0 - 0.35, zb), (x1 + 0.35, y1 + 0.35, zb), 16, normal=(1, 0, 0))
    bd.door(k, root, (x0 + door_x, y0 - 0.25, 0.0), bd.FRONT, 1.2, 2.3, mat="steel_dark", strap="brass")
    k.box("roof", (x1 - x0, y1 - y0, 0.25), (0, 0, h + 0.12), "granite_grey", parent=root, bevel=0.02)
    _rail_rect(k, root, x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, h + 0.25)
    # observation tower at the back-left corner
    tx0, tx1, ty0, ty1 = -2.9, -0.7, 0.3, 2.6
    tz = h + 0.25
    for p0, p1 in (((tx0, ty0), (tx1, ty0)), ((tx1, ty0), (tx1, ty1)), ((tx1, ty1), (tx0, ty1)), ((tx0, ty1), (tx0, ty0))):
        bd.masonry(k, root, p0, p1, tz, 2.3, 0.5, rnd, mat="granite_grey", course=0.42, unit=(0.7, 1.2), rough=0.006)
    k.box("tw_core", (tx1 - tx0 - 0.3, ty1 - ty0 - 0.3, 2.3), ((tx0 + tx1) / 2, (ty0 + ty1) / 2, tz + 1.15),
          "iron_black", parent=root, bevel=False)
    k.box("tw_glass", (tx1 - tx0 + 0.02, ty1 - ty0 + 0.02, 0.5), ((tx0 + tx1) / 2, (ty0 + ty1) / 2, tz + 2.6),
          "glass", parent=root, bevel=False)
    for (xa, ya) in ((tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1)):
        k.box("tw_post", (0.18, 0.18, 0.55), (xa, ya, tz + 2.6), "steel_dark", parent=root, bevel=0.01)
    k.box("tw_roof", (tx1 - tx0 + 0.5, ty1 - ty0 + 0.5, 0.22), ((tx0 + tx1) / 2, (ty0 + ty1) / 2, tz + 2.95),
          "steel_dark", parent=root, bevel=0.02)
    k.tube("tw_whip", Vector((tx0 + 0.3, ty1 - 0.3, tz + 3.0)), Vector((tx0 + 0.3, ty1 - 0.3, tz + 6.2)), 0.015,
           "steel_polished", radius_end=0.006, parent=root, segs=6)
    defender.emblem(k, root, (x0 + door_x, y0 - 0.32, 2.95), (0, -1, 0), h=0.85)
    defender.emblem(k, root, (x1 + 0.32, 0.0, 3.7), (1, 0, 0), h=0.85)
    # acoustic locator: turntable, fork, a frame with four exponential horns (A7 mechanism)
    c = Vector((1.3, -0.9, tz))
    k.cylinder("loc_base", 0.95, 0.22, c, "steel_dark", segs=40, parent=root)
    k.cylinder("loc_turn", 0.7, 0.14, c + Vector((0, 0, 0.22)), "paint_olive", segs=40, parent=root)
    e = _rot_dir(0.28, CAM + 0.25)
    fwd, side, up = _axis(e)
    hub = c + Vector((0, 0, 1.55))
    for s in (-1, 1):
        k.beam("loc_fork", c + Vector((0, 0, 0.36)) + side * s * 0.45, hub + side * s * 0.45, (0.1, 0.16),
               "paint_olive", parent=root)
    k.tube("loc_axle", hub - side * 0.55, hub + side * 0.55, 0.06, "steel_dark", parent=root, segs=16)
    for a, b in ((side, up), (up, side)):
        k.beam("loc_frame", hub - a * 0.85, hub + a * 0.85, (0.07, 0.07), "paint_olive", parent=root)
    for off in (side * 0.82, -side * 0.82, up * 0.78, -up * 0.78):
        _horn(k, root, hub + off - fwd * 0.75, e)
        k.hose("loc_tube", [hub + off - fwd * 0.75, hub + off * 0.5 - fwd * 1.0, c + Vector((0, 0, 0.9)) - fwd * 0.7],
               0.025, "rubber_black", parent=root)
    k.box("loc_seat", (0.45, 0.4, 0.08), c + Vector((0, 0, 0.75)) - fwd * 0.75, "leather", rot=(0, 0, CAM + 0.25),
          parent=root, bevel=0.02)
    k.tube("loc_seatpost", c + Vector((0, 0, 0.36)) - fwd * 0.6, c + Vector((0, 0, 0.72)) - fwd * 0.75, 0.035,
           "steel_dark", parent=root, segs=8)
    k.cylinder("loc_wheel", 0.22, 0.03, hub + side * 0.62, "brass", segs=24,
               rot=(e.to_matrix() @ Matrix.Rotation(PI / 2, 3, "Y")).to_euler(), parent=root)
    bd.flag_mast(k, root, (x0 - 0.55, y0 - 0.55, 0), 8.6, mat="steel_dark", finial="brass")


def _rail_rect(k, root, x0, x1, y0, y1, z, mat="steel_dark", h=0.9):
    for p0, p1 in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        a, b = Vector((*p0, z)), Vector((*p1, z))
        for zz, r in ((h, 0.025), (h * 0.5, 0.015)):
            k.tube("rail", a + Vector((0, 0, zz)), b + Vector((0, 0, zz)), r, mat, parent=root, segs=6, bevel=False)
        n = max(2, int((b - a).length / 1.0))
        for i in range(n):
            p = a.lerp(b, i / n)
            k.tube("rail_post", p, p + Vector((0, 0, h)), 0.02, mat, parent=root, segs=6, bevel=False)


def _armour_face(k, root, p0, p1, z0, h, rnd, mat="paint_steel", pw=1.25, ph=1.05, normal=(0, -1, 0)):
    """Riveted armour plates on one wall face from p0 to p1 (plan), rows of plates with seams."""
    a, b = Vector((*p0, 0)), Vector((*p1, 0))
    L = (b - a).length
    d = (b - a).normalized()
    nn = Vector(normal)
    yaw = math.atan2(d.y, d.x)
    rows = max(1, round(h / ph))
    cols = max(1, round(L / pw))
    for r in range(rows):
        off = 0.5 if r % 2 else 0.0
        for cc in range(cols + (1 if off else 0)):
            s0 = max((cc - off) * L / cols, 0)
            s1 = min((cc + 1 - off) * L / cols, L)
            if s1 - s0 < 0.2:
                continue
            m = a + d * ((s0 + s1) / 2) + nn * (0.04 + rnd.uniform(0, 0.012))
            zc = z0 + (r + 0.5) * h / rows
            k.box("plate", (s1 - s0 - 0.03, 0.06, h / rows - 0.03), m + Vector((0, 0, zc)), mat, rot=(0, 0, yaw),
                  parent=root, bevel=0.012)
            for zz in (zc - h / rows / 2 + 0.08, zc + h / rows / 2 - 0.08):
                _rivets(k, root, a + d * (s0 + 0.08) + nn * 0.075 + Vector((0, 0, zz)),
                        a + d * (s1 - 0.08) + nn * 0.075 + Vector((0, 0, zz)), max(2, int((s1 - s0) / 0.2)),
                        normal=normal)


def _a8(k, root, rnd):
    """Riveted armour plate fortress on a granite plinth, a ship-bridge tier; radar dish."""
    x0, x1, y0, y1 = -3.15, 3.15, -2.85, 2.85
    plinth, h = 1.0, 5.2
    for p0, p1 in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        bd.masonry(k, root, p0, p1, 0, plinth, 0.7, rnd, mat="granite_dark", course=0.5, unit=(0.8, 1.4), rough=0.008)
    _frustum(k, root, "hull", 0, 0, plinth, (x1 - x0) / 2 - 0.15, (y1 - y0) / 2 - 0.15, h - plinth, 0.06, "steel_worn")
    _armour_face(k, root, (x0 + 0.15, y0 + 0.15), (x1 - 0.15, y0 + 0.15), plinth, h - plinth - 0.2, rnd)
    _armour_face(k, root, (x1 - 0.15, y0 + 0.15), (x1 - 0.15, y1 - 0.15), plinth, h - plinth - 0.2, rnd,
                 normal=(1, 0, 0))
    k.box("deck", (x1 - x0 - 0.2, y1 - y0 - 0.2, 0.2), (0, 0, h + 0.1), "steel_dark", parent=root, bevel=0.02)
    _rail_rect(k, root, x0 + 0.2, x1 - 0.2, y0 + 0.2, y1 - 0.2, h + 0.2)
    # door: armoured hatch with a hood
    dx = x0 + 3.6
    k.box("hatch", (1.2, 0.1, 2.2), (dx, y0 + 0.05, plinth + 1.1 - 0.9), "steel_dark", parent=root, bevel=0.03)
    k.box("hatch_frame", (1.45, 0.12, 2.4), (dx, y0 + 0.1, plinth + 1.2 - 0.9), "iron_black", parent=root, bevel=0.02)
    for zz in (0.5, 1.6):
        k.cylinder("hatch_dog", 0.07, 0.12, (dx + 0.45, y0 - 0.02, zz), "brass", segs=12, rot=(PI / 2, 0, 0),
                   parent=root)
    for i in range(3):
        k.box("step", (1.6, 0.35, 0.15), (dx, y0 - 0.25 - 0.35 * i, 0.1 * (2 - i) + 0.07), "granite_dark",
              parent=root, bevel=0.02)
    # gun ports with armoured lids on the two camera faces
    for s in (1.3, 5.3):
        k.box("port", (0.9, 0.05, 0.35), (x0 + s, y0 + 0.08, 3.4), "iron_black", parent=root, bevel=False)
        k.box("port_lid", (1.1, 0.08, 0.5), (x0 + s, y0 - 0.12, 3.75), "steel_dark", rot=(-0.6, 0, 0), parent=root)
    for s in (1.4, 4.3):
        k.box("port", (0.05, 0.9, 0.35), (x1 - 0.08, y0 + s, 3.4), "iron_black", parent=root, bevel=False)
        k.box("port_lid", (0.08, 1.1, 0.5), (x1 + 0.12, y0 + s, 3.75), "steel_dark", rot=(0, -0.6, 0), parent=root)
    defender.emblem(k, root, (dx, y0 - 0.02, 3.3), (0, -1, 0), h=0.9)
    defender.emblem(k, root, (x1 + 0.05, 0.0, 2.7), (1, 0, 0), h=0.9)
    # bridge tier: sloped armour with a glazed band and a visor
    bz = h + 0.2
    _frustum(k, root, "bridge", -0.3, 0.5, bz, 2.1, 1.8, 1.7, 0.1, "paint_steel")
    k.box("bridge_glass", (4.0, 3.4, 0.4), (-0.3, 0.5, bz + 1.15), "glass", parent=root, bevel=False)
    for t in range(9):
        x = -2.3 + t * 0.5
        k.box("mullion", (0.05, 3.45, 0.42), (x, 0.5, bz + 1.15), "iron_black", parent=root, bevel=False)
    k.box("bridge_visor", (4.6, 4.0, 0.12), (-0.3, 0.5, bz + 1.45), "steel_dark", parent=root, bevel=0.02)
    k.box("bridge_roof", (3.6, 3.0, 0.3), (-0.3, 0.5, bz + 1.7), "steel_dark", parent=root, bevel=0.03)
    # parabolic radar dish on a rotating pedestal (A8 mechanism)
    c = Vector((-0.3, 0.6, bz + 1.85))
    k.cylinder("rd_ped", 0.55, 0.9, c, "paint_steel", segs=32, radius_top=0.4, parent=root)
    k.cylinder("rd_ring", 0.62, 0.12, c + Vector((0, 0, 0.9)), "brass", segs=32, parent=root)
    e = _rot_dir(0.5, CAM + 0.15)
    fwd, side, up = _axis(e)
    pv = c + Vector((0, 0, 1.6))
    for s in (-1, 1):
        k.beam("rd_yoke", c + Vector((0, 0, 1.0)) + side * s * 0.35, pv + side * s * 0.45, (0.1, 0.12),
               "paint_steel", parent=root)
    f, R = 0.95, 1.6
    prof = [(R * (i / 12) ** 2 * R / (4 * f), R * i / 12) for i in range(13)]
    back = [(y - 0.05, r) for y, r in reversed(prof)]
    k.lathe("rd_dish", prof + back, "paint_steel", segs=48, loc=pv - fwd * 0.35, rot=e, parent=root)
    for i in range(12):                                           # ribs behind the dish
        a = 2 * PI * i / 12
        dd = side * math.cos(a) + up * math.sin(a)
        pts = [pv - fwd * 0.35 + fwd * (y - 0.07) + dd * r for y, r in prof[2::2]]
        k.hose("rd_rib", pts, 0.025, "steel_dark", parent=root)
    feed = pv - fwd * 0.35 + fwd * f
    for i in range(3):
        a = 2 * PI * i / 3 + 0.3
        dd = side * math.cos(a) + up * math.sin(a)
        k.tube("rd_strut", pv - fwd * 0.35 + fwd * prof[-1][0] + dd * R * 0.95, feed, 0.02, "steel_dark",
               parent=root, segs=6, bevel=False)
    k.cylinder("rd_feed", 0.09, 0.25, feed - fwd * 0.12, "brass", segs=16,
               rot=(e.to_matrix() @ Matrix.Rotation(-PI / 2, 3, "X")).to_euler(), parent=root)
    k.box("rd_cab", (0.8, 0.6, 0.6), c + Vector((0, 0, 0.4)) - fwd * 0.6, "paint_steel", rot=(0, 0, CAM + 0.15),
          parent=root, bevel=0.03)
    bd.flag_mast(k, root, (x0 - 0.55, y0 - 0.55, 0), 9.2, mat="steel_dark", finial="brass")


def _a9(k, root, rnd):
    """Black granite Art-Deco stepped tower with bronze fins and gold; mooring mast with an airship."""
    tiers = ((3.2, 2.9, 0.0, 4.6), (2.35, 2.1, 4.6, 2.2), (1.5, 1.35, 6.8, 1.7))
    door_x = 3.7
    x0, y0 = -3.2, -2.9
    wf = ((1.35, 1.0), (5.8, 1.0))
    ws = ((1.3, 1.0), (4.5, 1.0))
    _walls(k, root, rnd, -3.2, 3.2, -2.9, 2.9, [(0, 4.6, "granite_dark", 0.5, (0.9, 1.6), 0.004)], door_x, wf, ws,
           door=(1.4, 2.9), win=(0.6, 2.8))
    for s, za in wf:
        bd.window(k, root, (x0 + s, y0 - 0.27, za + 1.4), bd.FRONT, 0.6, 2.8, frame="bronze_old", sill="gold_trim",
                  panes=(2, 5))
    for s, za in ws:
        bd.window(k, root, (3.2 + 0.27, y0 + s, za + 1.4), bd.SIDE, 0.6, 2.8, frame="bronze_old", sill="gold_trim",
                  panes=(2, 5))
    bd.door(k, root, (x0 + door_x, y0 - 0.25, 0.0), bd.FRONT, 1.3, 2.7, mat="bronze_old", strap="gold_trim")
    for sx in (-1, 1):                                            # bronze fins flanking the gate
        k.box("gate_fin", (0.18, 0.35, 4.2), (x0 + door_x + sx * 1.0, y0 - 0.45, 2.1), "bronze_old", parent=root,
              bevel=0.02)
    k.box("gate_lintel", (2.4, 0.5, 0.4), (x0 + door_x, y0 - 0.45, 3.2), "gold_trim", parent=root, bevel=0.02)
    for i, (sx, sy, z0, h) in enumerate(tiers):                   # stepped tiers with gold cornices
        if i:
            k.box("tier", (2 * sx - 0.1, 2 * sy - 0.1, h), (0, 0, z0 + h / 2), "granite_dark", parent=root, bevel=0.02)
            for t in range(int(2 * sx / 0.55)):                  # vertical bronze fins
                x = -sx + 0.3 + t * 0.55
                k.box("fin", (0.1, 0.16, h - 0.2), (x, -sy, z0 + h / 2), "bronze_old", parent=root, bevel=0.01)
            for t in range(int(2 * sy / 0.55)):
                y = -sy + 0.3 + t * 0.55
                k.box("fin", (0.16, 0.1, h - 0.2), (sx, y, z0 + h / 2), "bronze_old", parent=root, bevel=0.01)
        k.box("cornice", (2 * sx + 0.25, 2 * sy + 0.25, 0.18), (0, 0, z0 + h + 0.09), "gold_trim", parent=root,
              bevel=0.01)
        k.box("cornice_black", (2 * sx + 0.15, 2 * sy + 0.15, 0.2), (0, 0, z0 + h - 0.1), "stone_jet", parent=root,
              bevel=0.01)
    for (xa, ya) in ((-3.2, -2.9), (3.2, -2.9), (3.2, 2.9), (-3.2, 2.9)):   # corner pylons
        k.box("pylon", (0.7, 0.7, 5.2), (xa, ya, 2.6), "granite_dark", parent=root, bevel=0.02)
        k.cylinder("pylon_lamp", 0.22, 0.4, (xa, ya, 5.2), "glass_amber", segs=16, parent=root)
        k.cylinder("pylon_cap", 0.3, 0.12, (xa, ya, 5.6), "gold_trim", segs=16, parent=root)
    defender.emblem(k, root, (x0 + door_x, y0 - 0.72, 3.95), (0, -1, 0), h=1.1)
    defender.emblem(k, root, (3.2 + 0.32, 0.0, 3.6), (1, 0, 0), h=1.1)
    # mooring mast on top (A9 mechanism) and the moored airship
    top_z = 8.5
    mast_top = Vector((0, 0, 11.2))
    _lattice(k, root, (0, 0, top_z), mast_top, 0.9, 0.22, "bronze_old", legs=4, rungs=6, rad=0.045)
    k.cylinder("mast_platform", 0.6, 0.12, mast_top, "steel_dark", segs=24, parent=root)
    _railing(k, root, mast_top, 0.6, 0.12, mat="bronze_old", n=10, h=0.6)
    k.cylinder("mast_head", 0.22, 0.6, mast_top + Vector((0, 0, 0.12)), "bronze_old", segs=20, radius_top=0.12,
               parent=root)
    k.lathe("mast_cup", [(0, 0.05), (0.1, 0.18), (0.2, 0.22), (0.22, 0.2)], "brass", segs=20,
            loc=mast_top + Vector((0, 0, 0.72)), rot=(PI / 2, 0, 0), parent=root)
    nose = mast_top + Vector((0, 0, 0.95))
    d = Vector((0.95, 0.5, 0.04)).normalized()
    yaw = math.atan2(-d.x, d.y)
    e = _rot_dir(math.asin(d.z), yaw)
    fwd, side, up = _axis(e)
    L, R = 6.8, 1.1
    prof = []
    for i in range(25):
        t = i / 24
        r = R * (math.sin(PI * t) ** 0.62) * (1.0 - 0.18 * t)
        prof.append((L * t, max(r, 0.0)))
    k.lathe("airship", prof, "canvas_doped", segs=48, loc=nose + d * 0.15, rot=e, parent=root)
    for i in range(1, 10):                                        # gores: thin ring frames
        y, r = prof[i * 24 // 10]
        k.torus("frame_ring", r + 0.005, 0.012, nose + d * (0.15 + y), "canvas_doped_dark",
                rot=(e.to_matrix() @ Matrix.Rotation(PI / 2, 3, "X")).to_euler(), parent=root, segs=48, tube_segs=4)
    k.cylinder("nose_cone", 0.18, 0.2, nose - d * 0.02, "brass", segs=20,
               rot=(e.to_matrix() @ Matrix.Rotation(-PI / 2, 3, "X")).to_euler(), parent=root)
    tail = nose + d * (0.15 + L * 0.86)
    for a in (0, PI / 2, PI, 3 * PI / 2):                         # cruciform tail fins
        dd = side * math.cos(a) + up * math.sin(a)
        pts = [tail - d * 0.9 + dd * 0.55, tail + d * 0.85 + dd * 0.35, tail + d * 0.7 + dd * 1.3, tail - d * 0.2 + dd * 1.3]
        _quad(k, root, pts, 0.05, "canvas_doped_dark")
    g = nose + d * (0.15 + L * 0.42) - up * (R + 0.35)            # gondola under the hull
    k.box("gondola", (0.7, 2.2, 0.55), g, "paint_steel", rot=e, parent=root, bevel=0.12)
    k.box("gondola_glass", (0.72, 1.6, 0.18), g + up * 0.08, "glass", rot=e, parent=root, bevel=0.05)
    for s in (-1, 1):
        k.tube("gondola_strut", g + side * s * 0.3 + up * 0.25, g + side * s * 0.25 + up * 0.5 + d * 0.3, 0.02,
               "steel_dark", parent=root, segs=6, bevel=False)
        p = nose + d * (0.15 + L * 0.55) - up * 0.6 + side * s * (R + 0.25)   # engine pods with propellers
        k.lathe("engine", [(0, 0.0), (0.05, 0.12), (0.4, 0.17), (0.75, 0.1), (0.8, 0.0)], "paint_steel", segs=20,
                loc=p, rot=e, parent=root)
        k.tube("engine_strut", p + d * 0.4, p - side * s * 0.35 + up * 0.4 + d * 0.4, 0.025, "steel_dark",
               parent=root, segs=6, bevel=False)
        for j in range(2):
            ang = j * PI / 2 + 0.4
            bl = side * math.cos(ang) + up * math.sin(ang)
            k.tube("prop", p + d * 0.85 - bl * 0.45, p + d * 0.85 + bl * 0.45, 0.03, "timber_varnish", parent=root,
                   segs=6, bevel=False)
    for s in (-1, 1):                                             # mooring lines down to the tier corners
        a = nose + d * 3.0 - up * (R * 0.8) + side * s * 0.4
        b = Vector((1.4, s * 1.2, 6.8 + 1.7))
        k.hose("moor_line", [a, a.lerp(b, 0.5) - Vector((0, 0, 0.3)), b], 0.01, "steel_cable", parent=root)
    bd.flag_mast(k, root, (x0 - 0.75, y0 - 0.75, 0), 9.8, mat="bronze_old", finial="gold_trim")


def _quad(k, root, pts, t, mat):
    n = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized() * (t / 2)
    v = [tuple(p - n) for p in pts] + [tuple(p + n) for p in pts]
    f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    o = k.mesh("fin", v, f)
    return k._finish(o, mat, bevel=False, parent=root)


# == B: royal city ================================================================================
def _mixtum(z_top, z0=0.0, stone="stone_pale", brick="stone_red", sh=0.9, bh=0.32):
    bands, z, i = [], z0, 0
    while z < z_top - 0.05:
        if i % 2 == 0:
            h = min(sh, z_top - z)
            bands.append((z, h, stone, 0.3, (0.4, 0.8), 0.03))
        else:
            h = min(bh, z_top - z)
            bands.append((z, h, brick, 0.08, (0.24, 0.3), 0.008))
        z += h
        i += 1
    return bands


def _round_tower(k, root, c, r, h, stone, brick, roof="slate", crenel=True):
    z, i = 0.0, 0
    while z < h - 0.05:
        bh = min(0.9 if i % 2 == 0 else 0.32, h - z)
        k.cylinder("tower_band", r + (0.0 if i % 2 == 0 else -0.02), bh, Vector(c) + Vector((0, 0, z)),
                   stone if i % 2 == 0 else brick, segs=48, parent=root, bevel=0.01)
        z += bh
        i += 1
    if crenel:
        k.cylinder("tower_walk", r + 0.12, 0.2, Vector(c) + Vector((0, 0, h)), stone, segs=48, parent=root)
        for j in range(14):
            a = 2 * PI * j / 14
            k.box("merlon", (0.4, 0.35, 0.55), Vector(c) + Vector(((r + 0.02) * math.cos(a), (r + 0.02) * math.sin(a),
                                                                   h + 0.47)), stone, rot=(0, 0, a + PI / 2),
                  parent=root, bevel=0.02)


def _b6(k, root, rnd):
    """Tarnovo keep: opus mixtum bands, arched windows, round corner tower; beacon fire."""
    x0, x1, y0, y1 = -3.0, 2.6, -2.7, 2.7
    h = 4.9
    door_x = 3.0
    wf = ((1.1, 1.2), (1.1, 3.1), (4.6, 3.1))
    ws = ((1.4, 1.2), (3.9, 1.2), (1.4, 3.1), (3.9, 3.1))
    _walls(k, root, rnd, x0, x1, y0, y1, _mixtum(h), door_x, wf, ws, door=(1.2, 2.3), win=(0.6, 1.0), arch=0.4)
    for s, za in wf:
        _arched_window(k, root, (x0 + s, y0 - 0.27, za + 0.5), bd.FRONT, 0.6, 1.0, "timber_oak", "stone_red")
    for s, za in ws:
        _arched_window(k, root, (x1 + 0.27, y0 + s, za + 0.5), bd.SIDE, 0.6, 1.0, "timber_oak", "stone_red")
    bd.door(k, root, (x0 + door_x, y0 - 0.25, 0.0), bd.FRONT, 1.1, 2.2, mat="timber_oak", strap="iron_forged")
    _arch(k, root, (x0 + door_x, y0 - 0.02, 2.2), bd.FRONT, 1.2, "stone_red", n=13)
    rz = bd.gable_roof(k, root, x0, x1, y0, y1, h, 1.6, rnd, "clay", unit=(0.24, 0.2), over=0.3, thick=0.04,
                       ridge_mat="clay", along="x")
    bd.gable_ends(k, root, x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, h, rz - 0.1, "stone_pale", t=0.5, along="x")
    defender.emblem(k, root, (x0 + door_x, y0 - 0.32, 3.2), (0, -1, 0), h=0.8)
    # round tower at the front-right corner with a beacon fire (B6 mechanism)
    c = Vector((x1 + 0.3, y0 - 0.1, 0))
    th = 7.2
    _round_tower(k, root, c, 1.35, th, "stone_pale", "stone_red")
    for z in (2.0, 4.4):
        k.box("tower_slit", (0.12, 0.05, 0.7), c + Vector((0.6, -1.25, z)), "iron_black", rot=(0, 0, 0.45),
              parent=root, bevel=False)
    b = c + Vector((0, 0, th + 0.2))
    k.cylinder("brazier_base", 0.4, 0.5, b, "stone_dark", segs=24, radius_top=0.3, parent=root)
    bz = b + Vector((0, 0, 0.5))
    for i in range(3):
        a = 2 * PI * i / 3
        k.tube("brazier_leg", bz + Vector((0.25 * math.cos(a), 0.25 * math.sin(a), 0)),
               bz + Vector((0.55 * math.cos(a), 0.55 * math.sin(a), 0.75)), 0.03, "iron_forged", parent=root, segs=8)
    for zz, rr in ((0.35, 0.42), (0.75, 0.6)):
        k.torus("brazier_ring", rr, 0.03, bz + Vector((0, 0, zz)), "iron_forged", parent=root, segs=24, tube_segs=6)
    for i in range(12):
        a = 2 * PI * i / 12
        k.tube("brazier_bar", bz + Vector((0.42 * math.cos(a), 0.42 * math.sin(a), 0.35)),
               bz + Vector((0.62 * math.cos(a), 0.62 * math.sin(a), 0.85)), 0.015, "iron_forged", parent=root, segs=6,
               bevel=False)
    for i in range(7):
        a = rnd.uniform(0, 2 * PI)
        p = bz + Vector((0.2 * math.cos(a), 0.2 * math.sin(a), 0.5))
        k.beam("brazier_log", p, p + Vector((0.5 * math.cos(a + 2), 0.5 * math.sin(a + 2), 0.15)), (0.08, 0.08),
               "ember", parent=root)
    from .hq_strike import ANCHORS
    ANCHORS["signal"] = tuple(bz + Vector((0, 0, 0.6)))           # where the game's flare burns
    for i in range(9):                                            # flames: twisted glowing cones
        a = 2 * PI * i / 9
        rr = rnd.uniform(0.05, 0.28)
        p = bz + Vector((rr * math.cos(a), rr * math.sin(a), 0.6))
        hh = rnd.uniform(0.7, 1.4)
        k.cylinder("flame", rnd.uniform(0.1, 0.18), hh, p, "bee_amber", segs=10, radius_top=0.0,
                   rot=(rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), 0), parent=root, bevel=False)
    bd.flag_mast(k, root, (x0 - 0.55, y0 - 0.55, 0), 8.4, mat="timber_oak", finial="gold_trim")


def _tiles_frieze(k, root, p0, p1, z, normal, mats=("enamel_white", "verdigris", "enamel_white", "gold_trim")):
    a, b = Vector((*p0, z)), Vector((*p1, z))
    d = (b - a).normalized()
    nn = Vector(normal)
    yaw = math.atan2(d.y, d.x)
    n = int((b - a).length / 0.3)
    for i in range(n):
        p = a.lerp(b, (i + 0.5) / n) + nn * 0.33
        m = mats[i % len(mats)]
        k.box("tile", (0.27, 0.04, 0.27), p, m, rot=(0, 0, yaw), parent=root, bevel=0.01)
        if m == "gold_trim":
            k.cylinder("rosette", 0.07, 0.03, p + nn * 0.025, "paint_red", segs=12,
                       rot=(PI / 2, 0, yaw), parent=root, bevel=False)
    k.box("frieze_band", ((b - a).length, 0.06, 0.06), a.lerp(b, 0.5) + nn * 0.32 + Vector((0, 0, 0.17)),
          "stone_red", rot=(0, 0, yaw), parent=root, bevel=False)
    k.box("frieze_band", ((b - a).length, 0.06, 0.06), a.lerp(b, 0.5) + nn * 0.32 - Vector((0, 0, 0.17)),
          "stone_red", rot=(0, 0, yaw), parent=root, bevel=False)


def _b7(k, root, rnd):
    """White Preslav palace: limestone, glazed ceramic friezes, front arcade; lighthouse lantern."""
    x0, x1, y0, y1 = -3.0, 3.0, -2.2, 2.8
    h = 5.2
    door_x = 3.6
    wf = ((1.2, 3.2), (3.6, 3.2), (5.2, 3.2))
    ws = ((1.2, 1.1), (3.5, 1.1), (1.2, 3.2), (3.5, 3.2))
    _walls(k, root, rnd, x0, x1, y0, y1, [(0, h, "stone_white", 0.36, (0.6, 1.1), 0.01)], door_x, wf, ws,
           door=(1.3, 2.5), win=(0.6, 1.1), arch=0.4)
    for s, za in wf:
        _arched_window(k, root, (x0 + s, y0 - 0.27, za + 0.55), bd.FRONT, 0.6, 1.1, "timber_red", "stone_red")
    for s, za in ws:
        _arched_window(k, root, (x1 + 0.27, y0 + s, za + 0.55), bd.SIDE, 0.6, 1.1, "timber_red", "stone_red")
    bd.door(k, root, (x0 + door_x, y0 - 0.25, 0.0), bd.FRONT, 1.2, 2.4, mat="timber_red", strap="gold_trim")
    _tiles_frieze(k, root, (x0, y0), (x1, y0), 2.95, (0, -1, 0))
    _tiles_frieze(k, root, (x1, y0), (x1, y1), 2.95, (1, 0, 0))
    _tiles_frieze(k, root, (x0, y0), (x1, y0), h - 0.2, (0, -1, 0))
    _tiles_frieze(k, root, (x1, y0), (x1, y1), h - 0.2, (1, 0, 0))
    # front arcade (loggia) with a terrace on top
    ay = y0 - 1.0
    k.box("loggia_floor", (x1 - x0 + 0.3, 1.2, 0.25), (0, ay + 0.35, 0.12), "stone_white", parent=root, bevel=0.02)
    cols = [x0 + 0.25 + i * (x1 - x0 - 0.5) / 4 for i in range(5)]
    for x in cols:
        k.cylinder("col", 0.14, 2.3, (x, ay, 0.25), "stone_white", segs=20, parent=root)
        k.box("col_cap", (0.38, 0.38, 0.16), (x, ay, 2.6), "gold_trim", parent=root, bevel=0.01)
        k.box("col_base", (0.36, 0.36, 0.14), (x, ay, 0.32), "stone_white", parent=root, bevel=0.01)
    for i in range(4):
        cx = (cols[i] + cols[i + 1]) / 2
        w = cols[i + 1] - cols[i] - 0.3
        _arch_open(k, root, (cx, ay, 2.68), w, "stone_red", "stone_white")
    k.box("loggia_top", (x1 - x0 + 0.3, 1.25, 0.3), (0, ay + 0.35, 2.68 + (cols[1] - cols[0]) / 2 + 0.12),
          "stone_white", parent=root, bevel=0.02)
    _rail_rect(k, root, x0 - 0.1, x1 + 0.1, ay - 0.25, y0 - 0.05, 2.68 + (cols[1] - cols[0]) / 2 + 0.27, mat="gold_trim",
               h=0.7)
    rz = bd.gable_roof(k, root, x0, x1, y0, y1, h, 1.5, rnd, "clay", unit=(0.24, 0.2), over=0.35, thick=0.04,
                       ridge_mat="clay", along="x")
    bd.gable_ends(k, root, x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, h, rz - 0.1, "stone_white", t=0.5, along="x")
    defender.emblem(k, root, (x1 + 0.32, 0.4, 4.3), (1, 0, 0), h=0.9)
    # lighthouse lantern tower at the back-left (B7 mechanism)
    tc = Vector((-1.8, 1.7, 0))
    tw = 1.0
    for p0, p1 in (((tc.x - tw, tc.y - tw), (tc.x + tw, tc.y - tw)), ((tc.x + tw, tc.y - tw), (tc.x + tw, tc.y + tw)),
                   ((tc.x + tw, tc.y + tw), (tc.x - tw, tc.y + tw)), ((tc.x - tw, tc.y + tw), (tc.x - tw, tc.y - tw))):
        bd.masonry(k, root, p0, p1, rz - 1.4, 8.4 - (rz - 1.4), 0.5, rnd, mat="stone_white", course=0.36,
                   unit=(0.5, 0.9), rough=0.01)
    _tiles_frieze(k, root, (tc.x - tw, tc.y - tw), (tc.x + tw, tc.y - tw), 7.8, (0, -1, 0))
    _tiles_frieze(k, root, (tc.x + tw, tc.y - tw), (tc.x + tw, tc.y + tw), 7.8, (1, 0, 0))
    gz = 8.4
    k.box("gallery", (2.6, 2.6, 0.18), tc + Vector((0, 0, gz + 0.09)), "stone_white", parent=root, bevel=0.02)
    _rail_rect(k, root, tc.x - 1.25, tc.x + 1.25, tc.y - 1.25, tc.y + 1.25, gz + 0.18, mat="iron_forged", h=0.7)
    lz = gz + 0.18
    k.cylinder("lantern_base", 0.75, 0.4, tc + Vector((0, 0, lz)), "iron_black", segs=8, parent=root)
    k.cylinder("lantern_glass", 0.72, 1.1, tc + Vector((0, 0, lz + 0.4)), "glass_clear", segs=8, parent=root,
               bevel=False)
    for i in range(8):
        a = 2 * PI * i / 8 + PI / 8
        k.tube("lantern_bar", tc + Vector((0.72 * math.cos(a), 0.72 * math.sin(a), lz + 0.4)),
               tc + Vector((0.72 * math.cos(a), 0.72 * math.sin(a), lz + 1.5)), 0.02, "brass", parent=root, segs=6)
    for j in range(7):                                            # Fresnel lens: stacked prism rings round a lamp
        zz = lz + 0.5 + j * 0.13
        rr = 0.42 - abs(j - 3) * 0.05
        k.torus("fresnel", rr, 0.05, tc + Vector((0, 0, zz)), "glass_clear", parent=root, segs=32, tube_segs=8)
    _ball(k, root, tc + Vector((0, 0, lz + 0.92)), 0.18, "lamp_glow")
    from .hq_strike import ANCHORS
    ANCHORS["signal"] = tuple(tc + Vector((0, 0, lz + 0.92)))     # the lamp: the game turns its beam
    k.lathe("lantern_cupola", [(0, 0.85), (0.25, 0.75), (0.5, 0.45), (0.65, 0.1), (0.7, 0.0)], "copper", segs=8,
            loc=tc + Vector((0, 0, lz + 1.5)), rot=(PI / 2, 0, PI / 8), parent=root)
    _ball(k, root, tc + Vector((0, 0, lz + 2.3)), 0.12, "gold_trim")
    bd.flag_mast(k, root, (x0 - 0.55, y0 - 1.55, 0), 8.6, mat="timber_oak", finial="gold_trim")


def _arch_open(k, root, c, w, brick, stone, n=11, depth=1.2):
    """Open arch over a loggia bay (spring line at c, axis along Y)."""
    r = w / 2 + 0.08
    for i in range(n):
        a = PI * (i + 0.5) / n
        p = Vector(c) + Vector((-math.cos(a) * r, 0.35, math.sin(a) * r))
        L = PI * r / n - 0.012
        m = Matrix.Rotation(-(a - PI / 2), 4, "Y")
        k.box("voussoir", (L, 0.35, 0.16), p + Vector((0, -0.42, 0)), brick if i % 2 else stone, rot=m.to_euler(),
              parent=root, bevel=0.01)
    k.box("spandrel", (w + 0.3, 0.3, r + 0.1), Vector(c) + Vector((0, -0.1, r / 2 + 0.38)), stone, parent=root,
          bevel=False).scale = (1, 1, 0.45)


def _dome(k, root, c, r, mat, rib=None, n_ribs=12, h=None, drum=None, drum_mat="stone_white"):
    c = Vector(c)
    if drum:
        dr, dh = drum
        k.cylinder("drum", dr, dh, c, drum_mat, segs=12, parent=root, bevel=0.01)
        for i in range(12):
            a = 2 * PI * i / 12 + PI / 12
            k.box("drum_win", (0.07, 0.3 * dr, dh * 0.5), c + Vector((dr * math.cos(a), dr * math.sin(a), dh * 0.5)),
                  "iron_black", rot=(0, 0, a), parent=root, bevel=False)
        k.cylinder("drum_cornice", dr + 0.08, 0.1, c + Vector((0, 0, dh)), "gold_trim", segs=24, parent=root)
        c = c + Vector((0, 0, dh + 0.1))
    h = h or r * 1.1
    prof = [(h * (1 - math.cos(PI / 2 * t)), r * math.cos(PI / 2 * t) ** 0.7) for t in [i / 10 for i in range(11)]]
    prof = [(y, rr) for (y, rr) in [(h * math.sin(PI / 2 * t), r * math.cos(PI / 2 * t)) for t in
                                    [i / 12 for i in range(13)]]]
    k.lathe("dome", prof, mat, segs=40, loc=c, rot=(PI / 2, 0, 0), parent=root)
    if rib:
        for i in range(n_ribs):
            a = 2 * PI * i / n_ribs
            pts = [c + Vector(((rr + 0.01) * math.cos(a), (rr + 0.01) * math.sin(a), y)) for y, rr in prof]
            k.hose("dome_rib", pts, 0.02 * r, rib, parent=root)
    top = c + Vector((0, 0, h))
    k.cylinder("finial", 0.05 * r + 0.02, 0.35 * r, top, "gold_trim", segs=12, parent=root)
    _ball(k, root, top + Vector((0, 0, 0.42 * r)), 0.08 * r + 0.03, "gold_trim")
    return top


def _b8(k, root, rnd):
    """Marble and gold palace with gilded domes on drums; great armillary sphere."""
    x0, x1, y0, y1 = -3.1, 3.1, -2.8, 2.8
    h = 5.4
    door_x = 3.6
    wf = ((1.2, 1.2), (6.0 - 0.0, 1.2), (1.2, 3.3), (6.0, 3.3))
    ws = ((1.3, 1.2), (4.3, 1.2), (1.3, 3.3), (4.3, 3.3))
    _walls(k, root, rnd, x0, x1, y0, y1, [(0, h, "stone_white", 0.5, (0.9, 1.6), 0.003)], door_x, wf, ws,
           door=(1.4, 2.7), win=(0.6, 1.1), arch=0.4, mortar="stone_pale")
    for s, za in wf:
        _arched_window(k, root, (x0 + s, y0 - 0.27, za + 0.55), bd.FRONT, 0.6, 1.1, "gold_trim", "gold_trim")
    for s, za in ws:
        _arched_window(k, root, (x1 + 0.27, y0 + s, za + 0.55), bd.SIDE, 0.6, 1.1, "gold_trim", "gold_trim")
    bd.door(k, root, (x0 + door_x, y0 - 0.25, 0.0), bd.FRONT, 1.3, 2.6, mat="timber_varnish", strap="gold_trim")
    _arch(k, root, (x0 + door_x, y0 - 0.02, 2.6), bd.FRONT, 1.4, "gold_trim", n=13)
    for sx in (-1, 1):
        k.cylinder("gate_col", 0.17, 3.3, (x0 + door_x + sx * 1.05, y0 - 0.45, 0), "stone_white", segs=20, parent=root)
        k.box("gate_cap", (0.42, 0.42, 0.16), (x0 + door_x + sx * 1.05, y0 - 0.45, 3.36), "gold_trim", parent=root,
              bevel=0.01)
    k.box("pediment_beam", (2.6, 0.5, 0.3), (x0 + door_x, y0 - 0.42, 3.58), "stone_white", parent=root, bevel=0.02)
    k.prism("pediment", [(-1.3, 0), (1.3, 0), (0, 0.8)], 0.4, "stone_white", y=y0 - 0.42, parent=root).location = (x0 + door_x, 0, 3.73)
    for zb in (2.75, h - 0.1):
        k.box("band_gold", (x1 - x0 + 0.66, y1 - y0 + 0.66, 0.12), (0, 0, zb), "gold_trim", parent=root, bevel=0.005)
    for xx in (x0, x1):                                           # pilasters on the camera faces
        pass
    for s in (0.05, 2.45, 4.75, 6.15):
        k.box("pilaster", (0.32, 0.12, h), (x0 + s, y0 - 0.32, h / 2), "stone_white", parent=root, bevel=0.01)
    for s in (0.05, 2.85, 5.55):
        k.box("pilaster", (0.12, 0.32, h), (x1 + 0.32, y0 + s, h / 2), "stone_white", parent=root, bevel=0.01)
    k.box("cornice", (x1 - x0 + 0.6, y1 - y0 + 0.6, 0.35), (0, 0, h + 0.17), "stone_white", parent=root, bevel=0.03)
    k.box("roof", (x1 - x0, y1 - y0, 0.2), (0, 0, h + 0.4), "stone_pale", parent=root, bevel=0.01)
    _rail_rect(k, root, x0 - 0.2, x1 + 0.2, y0 - 0.2, y1 + 0.2, h + 0.35, mat="gold_trim", h=0.6)
    for (xa, ya) in ((x1 - 0.7, y1 - 0.7), (x0 + 0.8, y1 - 0.7), (x1 - 0.7, y0 + 0.8)):   # three gilded domes
        _dome(k, root, (xa, ya, h + 0.45), 0.62, "gold_trim", rib="stone_white", n_ribs=8, drum=(0.62, 0.8))
    from .hq_strike import ANCHORS
    ANCHORS[8] = dict(c=(x1 - 0.7, y0 + 0.8, h + 0.45), r=0.62, dh=0.8)   # the front dome hides the gun
    defender.emblem(k, root, (x0 + door_x, y0 - 0.72, 4.15 - 0.2), (0, -1, 0), h=0.9)
    defender.emblem(k, root, (x1 + 0.4, 1.42, 4.3), (1, 0, 0), h=0.9)
    # great armillary sphere on a stepped pedestal (B8 mechanism)
    c = Vector((-0.3, -0.2, h + 0.5))
    k.cylinder("arm_step", 1.1, 0.25, c, "stone_white", segs=40, parent=root)
    k.cylinder("arm_step", 0.8, 0.25, c + Vector((0, 0, 0.25)), "stone_white", segs=40, parent=root)
    k.cylinder("arm_col", 0.18, 1.0, c + Vector((0, 0, 0.5)), "bronze_old", segs=20, radius_top=0.12, parent=root)
    o = c + Vector((0, 0, 2.9))
    R = 1.35
    tilt = math.radians(42.7)                                     # polar axis at the latitude of Tarnovo
    ax = Matrix.Rotation(tilt - PI / 2, 3, "X") @ Matrix.Rotation(CAM + PI, 3, "Z")
    ax = Matrix.Rotation(CAM + PI / 2, 3, "Z") @ Matrix.Rotation(PI / 2 - tilt, 3, "X")
    pole = ax @ Vector((0, 0, 1))
    k.torus("meridian", R, 0.045, o, "brass", rot=(Matrix.Rotation(CAM + PI / 2, 3, "Z") @ Matrix.Rotation(PI / 2, 3, "Y")).to_euler(),
            parent=root, segs=64, tube_segs=8)
    k.torus("horizon", R + 0.12, 0.06, o, "gold_trim", parent=root, segs=64, tube_segs=8)
    for i, (rr, deg) in enumerate(((R * 0.93, 0), (R * 0.93, 23.4), (R * 0.8, 0), (R * 0.8, 0))):
        m = ax @ Matrix.Rotation(math.radians(deg), 3, "X")
        off = Vector((0, 0, 0))
        if i >= 2:
            off = pole * (R * 0.55 if i == 2 else -R * 0.55)
            rr = math.sqrt(max(R * R * 0.86 - (R * 0.55) ** 2, 0.1))
        k.torus("arm_ring", rr, 0.03 if i != 1 else 0.07, o + off, "brass" if i != 1 else "gold_trim", rot=m.to_euler(),
                parent=root, segs=56, tube_segs=6)
    k.tube("arm_axis", o - pole * (R + 0.35), o + pole * (R + 0.35), 0.025, "steel_polished", parent=root, segs=8)
    _ball(k, root, o, 0.32, "lapis", subdiv=3)
    for zz in (-1, 1):
        _ball(k, root, o + pole * zz * (R + 0.38), 0.06, "gold_trim")
    for i in range(3):                                            # bronze supports from the horizon ring
        a = 2 * PI * i / 3 + 0.4
        k.hose("arm_leg", [c + Vector((0.18 * math.cos(a), 0.18 * math.sin(a), 1.45)),
                           c + Vector((0.8 * math.cos(a), 0.8 * math.sin(a), 1.9)),
                           o + Vector(((R + 0.12) * math.cos(a), (R + 0.12) * math.sin(a), -0.02))], 0.04, "bronze_old",
               parent=root)
    bd.flag_mast(k, root, (x0 - 0.55, y0 - 0.55, 0), 9.0, mat="bronze_old", finial="gold_trim")


def _octa(k, root, c, r, h, mat, rot=(0, 0, 0)):
    v = [(r, 0, 0), (0, r, 0), (-r, 0, 0), (0, -r, 0), (0, 0, h), (0, 0, -h)]
    f = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)]
    o = k.mesh("crystal", v, f)
    o.location = c
    o.rotation_euler = rot
    return k._finish(o, mat, smooth=False, bevel=False, parent=root)


def _b9(k, root, rnd):
    """Marble, lapis and gold citadel; a floating amethyst held up by violet magic (fantasy top)."""
    from .bees import _magic
    x0, x1, y0, y1 = -3.15, 3.15, -2.85, 2.85
    h = 5.4
    door_x = 3.65
    wf = ((1.2, 1.2), (6.1, 1.2), (1.2, 3.3), (6.1, 3.3))
    ws = ((1.3, 1.2), (4.4, 1.2), (1.3, 3.3), (4.4, 3.3))
    _walls(k, root, rnd, x0, x1, y0, y1, [(0, h, "stone_white", 0.5, (0.9, 1.6), 0.003)], door_x, wf, ws,
           door=(1.5, 2.8), win=(0.6, 1.1), arch=0.4, mortar="stone_pale")
    for s, za in wf:
        _arched_window(k, root, (x0 + s, y0 - 0.27, za + 0.55), bd.FRONT, 0.6, 1.1, "gold_trim", "lapis")
    for s, za in ws:
        _arched_window(k, root, (x1 + 0.27, y0 + s, za + 0.55), bd.SIDE, 0.6, 1.1, "gold_trim", "lapis")
    bd.door(k, root, (x0 + door_x, y0 - 0.25, 0.0), bd.FRONT, 1.4, 2.7, mat="gold_trim", strap="lapis")
    _arch(k, root, (x0 + door_x, y0 - 0.02, 2.7), bd.FRONT, 1.5, "lapis", n=13)
    _tiles_frieze(k, root, (x0, y0), (x1, y0), 2.85, (0, -1, 0), mats=("lapis", "gold_trim"))
    _tiles_frieze(k, root, (x1, y0), (x1, y1), 2.85, (1, 0, 0), mats=("lapis", "gold_trim"))
    k.box("cornice", (x1 - x0 + 0.6, y1 - y0 + 0.6, 0.35), (0, 0, h + 0.17), "stone_white", parent=root, bevel=0.03)
    k.box("cornice_gold", (x1 - x0 + 0.66, y1 - y0 + 0.66, 0.1), (0, 0, h + 0.02), "gold_trim", parent=root, bevel=0.005)
    k.box("roof", (x1 - x0, y1 - y0, 0.2), (0, 0, h + 0.4), "stone_pale", parent=root, bevel=0.01)
    # central drum with an open gold crown of ribs
    c = Vector((0.0, 0.2, h + 0.45))
    k.cylinder("drum", 1.7, 2.2, c, "stone_white", segs=16, parent=root, bevel=0.01)
    c = c + Vector((0, 0, 0.6))
    for i in range(16):
        a = 2 * PI * i / 16 + PI / 16
        k.box("drum_col", (0.16, 0.16, 1.5), c + Vector((1.74 * math.cos(a), 1.74 * math.sin(a), 0.78)), "gold_trim",
              rot=(0, 0, a), parent=root, bevel=0.01)
    k.cylinder("drum_band", 1.85, 0.16, c + Vector((0, 0, 1.6)), "lapis", segs=48, parent=root)
    k.torus("drum_gold", 1.86, 0.05, c + Vector((0, 0, 1.76)), "gold_trim", parent=root, segs=48, tube_segs=6)
    crown = c + Vector((0, 0, 1.8))
    for i in range(12):
        a = 2 * PI * i / 12
        pts = [crown + Vector((1.6 * math.cos(a) * (1 - t) ** 0.6, 1.6 * math.sin(a) * (1 - t) ** 0.6,
                               1.3 * math.sin(PI / 2 * t))) for t in [j / 8 for j in range(8)]]
        k.hose("crown_rib", pts, 0.045, "gold_trim", parent=root)
    # floating amethyst in two gold rings (B9 mechanism)
    gem = crown + Vector((0, 0, 3.1))
    _octa(k, root, gem, 0.75, 1.3, "crystal_violet", rot=(0.0, 0.0, 0.4))
    _ball(k, root, gem, 0.22, "magic_violet")
    for rr, tl in ((1.25, 0.35), (1.5, -0.5)):
        k.torus("gem_ring", rr, 0.04, gem, "gold_trim", rot=(tl, 0.3, 0.2), parent=root, segs=64, tube_segs=8)
    for i in range(10):
        a = 2 * PI * i / 10
        _octa(k, root, gem + Vector((1.6 * math.cos(a), 1.6 * math.sin(a), 0.25 * math.sin(3 * a))), 0.06, 0.12,
              "crystal_violet", rot=(0.3, 0.2, a))
    # three corner towers with gilded domes rise from the ground and send the magic up
    for i, (xa, ya) in enumerate(((x1 + 0.1, y0 - 0.1), (x1 + 0.1, y1 + 0.1), (x0 - 0.1, y1 + 0.1))):
        b0 = Vector((xa, ya, 0))
        th = 7.4
        k.cylinder("ct_base", 0.95, 0.6, b0, "stone_white", segs=32, parent=root, bevel=0.02)
        k.cylinder("ct", 0.78, th, b0, "stone_white", segs=32, parent=root, bevel=0.01)
        for zz in (2.85, h + 0.02, th - 0.6):
            k.torus("ct_gold", 0.8, 0.045, b0 + Vector((0, 0, zz)), "gold_trim", parent=root, segs=32, tube_segs=6)
        k.cylinder("ct_lapis", 0.8, 0.3, b0 + Vector((0, 0, th - 0.45)), "lapis", segs=32, parent=root)
        for j in range(8):                                        # slim arched lights round the top
            a = 2 * PI * j / 8 + 0.2
            k.box("ct_win", (0.09, 0.2, 0.75), b0 + Vector((0.79 * math.cos(a), 0.79 * math.sin(a), th - 1.5)),
                  "lamp_glow" if j % 2 else "iron_black", rot=(0, 0, a), parent=root, bevel=False)
        k.cylinder("ct_cornice", 0.92, 0.16, b0 + Vector((0, 0, th)), "stone_white", segs=32, parent=root)
        dz = b0 + Vector((0, 0, th + 0.16))
        prof = [(0, 0.78), (0.3, 0.8), (0.6, 0.7), (0.9, 0.45), (1.15, 0.18), (1.3, 0.05), (1.4, 0.0)]
        k.lathe("ct_dome", prof, "gold_trim", segs=32, loc=dz, rot=(PI / 2, 0, 0), parent=root)
        for j in range(8):
            a = 2 * PI * j / 8
            k.hose("ct_rib", [dz + Vector(((r + 0.01) * math.cos(a), (r + 0.01) * math.sin(a), y)) for y, r in prof],
                   0.02, "lapis", parent=root)
        tip = dz + Vector((0, 0, 1.75))
        k.cylinder("ct_spire", 0.05, 0.35, dz + Vector((0, 0, 1.4)), "gold_trim", segs=8, parent=root)
        from .hq_top import magic_link, tag
        tag(_ball(k, root, tip, 0.1, "magic_violet"), f"b9_{i}")
        from .hq_strike import ANCHORS
        ANCHORS.setdefault(9, dict(towers=[], gem=tuple(gem)))["towers"].append((tuple(b0), tuple(dz)))
        magic_link(k, root, tip, gem + (tip - gem).normalized() * 0.8, seed=40 + i, turns=1.4, group=f"b9_{i}")
    # portico with gold columns and pediment at the gate
    gx = x0 + door_x
    for sx in (-1, 1):
        for dx in (0.95, 1.45):
            k.cylinder("portico_col", 0.15, 3.4, (gx + sx * dx, y0 - 0.95, 0), "stone_white", segs=20, parent=root)
            k.box("portico_cap", (0.4, 0.4, 0.14), (gx + sx * dx, y0 - 0.95, 3.45), "gold_trim", parent=root,
                  bevel=0.01)
    k.box("portico_beam", (3.5, 1.3, 0.35), (gx, y0 - 0.65, 3.7), "stone_white", parent=root, bevel=0.02)
    k.box("portico_frieze", (3.52, 1.32, 0.12), (gx, y0 - 0.65, 3.6), "lapis", parent=root, bevel=0.005)
    k.prism("portico_ped", [(-1.75, 0), (1.75, 0), (0, 0.9)], 1.3, "stone_white", y=y0 - 0.65,
            parent=root).location = (gx, 0, 3.87)
    k.prism("portico_ped_gold", [(-1.2, 0.12), (1.2, 0.12), (0, 0.7)], 0.05, "gold_trim", y=y0 - 1.31,
            parent=root).location = (gx, 0, 3.87)
    defender.emblem(k, root, (x0 + door_x, y0 - 1.33, 4.25), (0, -1, 0), h=0.6)
    defender.emblem(k, root, (x1 + 0.32, 1.45, 4.3), (1, 0, 0), h=0.9)
    bd.flag_mast(k, root, (x0 - 0.55, y0 - 0.55, 0), 9.6, mat="gold_trim", finial="gold_trim")
