"""Шеметофар (game id flasher): a searchlight that blinds and stuns with a cone of light, no
damage. A lamp head on a fork, its face to the enemy, raised a little. Front is local +Y.

Look per level (sketch v4, approved 2026-11-22):
  1  one bare lime-light bulb in a light leather shade on a small iron lamp house; a log
     sledge with a plank turntable; leather gas bags strapped behind
  2  no shade: four open bulbs on a brass cross with a concave mirror behind them;
     a two-wheel cart with a drawbar
  3  the drum: a riveted olive drum with a Fresnel lens and louvre slats worked by a cam;
     cruciform outriggers on screw-jack feet
  4  blackened steel and bronze; a ring of six magnesium flash trays round the face;
     a low armoured pedestal
  5  silver and gold; a coloured filter wheel beside the face; a marble octagon with a
     gilded azimuth ring
Ammo pile beside it: lime and gas, gas bottles, carbon rods and accumulators, magnesium
ribbon and powder, a lacquered case of coloured glasses.

Levels 6-7 (SOP 7a, legend: the anglerfish and its shining lure):
  6  the head is a living anglerfish in glossy black and silver; its lure, grown to the size of
     the searchlight, glows in the gaping mouth with the fanged jaws round it; the rod (illicium)
     arcs from its brow down into the mouth. Fork in black iron, a black stone plinth with a
     turntable of silver scales. New (faster): a drum of four spare glowing lures beside the head
     feeds the next one. Small fish skeletons half in the soil.
  7  a giant anglerfish of bone (Thaumatichthys: the lure hangs from the roof of its mouth),
     drawn bigger; the lure glows with a soul in glass. The turntable is a great vertebra. New
     (stronger): a soul condenser column with a copper coil feeds the lure. Bigger skeletons.

Returns (root, turret). The base is static; the fork and head turn.
Firing animation: the flash. The glowing parts swell for a frame and settle back; the light
cone itself is an effect.
"""
import math

import bpy
from mathutils import Vector

from .. import materials_photoreal as mp
from ..geo import Kit
from .trebuchet import _ball

LEVELS = (1, 2, 3, 4, 5, 6, 7)
FRAME_M = 8.0
TARGET_Z = 1.2
SPRITE_FRAME_M = 9.0
SWEEP_M = 1.9
FOOTPRINT_M = 3.0        # 2x2 tiles of 4 m
EL = math.radians(12)    # the head looks a little up

STYLE = {
    1: dict(arm="timber_raw", fit="iron_forged", base="log", deck="timber_raw", band="iron_forged"),
    2: dict(arm="timber_tarred", fit="brass", base="timber_tarred", deck="brass", band="brass"),
    3: dict(arm="paint_olive", fit="steel_worn", base="paint_olive_worn", deck="paint_olive", band="steel_worn",
            drum="paint_olive"),
    4: dict(arm="iron_black", fit="bronze_old", base="iron_black", deck="bronze_old", band="bronze_old",
            drum="iron_black"),
    5: dict(arm="silver_satin", fit="gold_trim", base="stone_pale", deck="gold_trim", band="gold_trim",
            drum="silver_satin"),
    6: dict(arm="iron_black", fit="silver", base="stone_jet", deck="silver", band="silver", drum="black_gloss"),
    7: dict(arm="obsidian", fit="gold_trim", base="stone_jet", deck="silver_satin", band="gold_trim",
            drum="b67_soul_veil"),
}
R_DRUM = {3: 0.66, 4: 0.7, 5: 0.72}
R_FISH = {6: 0.95, 7: 1.08}          # 6-7: the anglerfish's body radius (7 is drawn bigger)
DECK_Z = {1: 0.5, 2: 0.78, 3: 0.66, 4: 0.72, 5: 0.6, 6: 0.6, 7: 0.62}

FIRE = [1.9, 1.45, 1.15, 1.0]        # glow scale per frame after the trigger
FIRE_FRAMES = len(FIRE)
RELEASE_FRAME = 1
RELOAD_FROM = 3
FIRE_FPS = 12
LOOP = False
_RIG = {}

ROT_Y = (-math.pi / 2, 0, 0)         # Kit cylinder (+Z) turned to point along +Y
ROT_TY = (math.pi / 2, 0, 0)         # Kit torus (around Z) turned to ring the +Y axis


# 7 is richer (user 2026-12-01): lacquered bone, obsidian for the black stone, platinum for silver
RICH = {"silver_satin": "b67_bone_pearl", "stone_jet": "obsidian", "silver": "gold_trim"}


def build(style, level=1):
    k = Kit(style)
    if level == 7:
        k.remap = dict(RICH)
    s = STYLE[level]
    _RIG.clear()
    _RIG["glow"] = []
    root = k.empty("flasher")
    zb = _base(k, root, level, s)
    _ammo(k, root, level, s)
    turret = k.empty("turret", (0, 0, 0), parent=root)
    turret["node"] = "turret"
    mp.set_reference(turret)
    if level >= 6:
        zc = zb + 0.5 + R_FISH[level] + 0.3
        fx = R_FISH[level] * 0.9 + 0.16
    else:
        zc = zb + (1.05 if level <= 2 else 0.5 + R_DRUM[level] + 0.42)
        fx = {1: 0.6, 2: 0.82}.get(level, R_DRUM.get(level, 0.6) + 0.15)
    _fork(k, turret, level, s, zb, zc, fx)
    head = k.empty("head", (0, 0, zc), parent=turret)
    head["node"] = "elevating"
    head.rotation_euler = (EL, 0, 0)
    if level == 1:
        face = _shade_lamp(k, head, s)
    elif level == 2:
        face = _four_bulbs(k, head, s, fx)
    elif level >= 6:
        face = _angler(k, head, level, s) if level == 6 else _angler_bones(k, head, s)
        if level == 6:
            _lure_drum(k, turret, zb, zc, fx)
        else:
            _condenser(k, turret, zb, zc, fx)
    else:
        face = _drum(k, head, level, s)
    m = k.empty("muzzle", (0, face, 0), parent=head)
    m["marker"] = "muzzle"
    set_fire_frame(0)
    return root, turret


def ground(level):
    from ..terrain import Patch
    return Patch(r_solid=FOOTPRINT_M, r_out=FOOTPRINT_M + 0.6, r_bare=2.4, seed=61, ragged=0.5)


def _glow(o):
    _RIG["glow"].append((o, tuple(o.scale)))
    return o


# -- static base ------------------------------------------------------------------------------
def _base(k, root, level, s):
    z = DECK_Z[level]
    if level >= 6:
        return _base_myth(k, root, level, z)
    if level == 1:                                        # log sledge, plank turntable on a peg
        for x in (-0.72, 0.72):
            k.tube("runner", (x, -1.35, 0.15), (x, 1.25, 0.15), 0.15, "log", parent=root, segs=14)
            k.tube("runner_nose", (x, 1.25, 0.15), (x, 1.5, 0.32), 0.13, "log", parent=root, segs=14)
        for y in (-0.9, 0.0, 0.9):
            k.box("cross_log", (1.75, 0.2, 0.16), (0, y, 0.34), "timber_raw", parent=root, bevel=0.01)
        k.cylinder("peg", 0.12, 0.16, (0, 0, 0.3), "timber_raw", segs=12, parent=root)
        k.cylinder("turntable", 0.62, 0.06, (0, 0, z - 0.06), "timber_raw", segs=28, parent=root)
        k.box("drag_rope_ring", (0.08, 0.08, 0.08), (0, 1.55, 0.36), "iron_forged", parent=root, bevel=False)
        return z
    if level == 2:                                        # two-wheel cart, drawbar and a foot
        k.box("cart_bed", (1.6, 1.15, 0.12), (0, 0, 0.5), "timber_tarred", parent=root, bevel=0.01)
        for x in (-0.72, 0.72):
            k.box("cart_side", (0.1, 1.15, 0.22), (x, 0, 0.62), "timber_tarred", parent=root, bevel=0.008)
        k.tube("axle", (-1.0, 0, 0.45), (1.0, 0, 0.45), 0.04, "iron_forged", parent=root, segs=10, bevel=False)
        for x in (-0.94, 0.94):
            _wheel(k, root, (x, 0, 0.45), 0.45, "timber_tarred")
        k.beam("drawbar", (0, 0.55, 0.48), (0, 1.75, 0.16), (0.1, 0.1), "timber_tarred", parent=root)
        k.beam("prop_foot", (0, 1.65, 0.2), (0, 1.65, 0.0), (0.07, 0.07), "timber_tarred", parent=root)
        k.beam("rear_prop", (0, -0.5, 0.48), (0, -0.85, 0.0), (0.08, 0.08), "timber_tarred", parent=root)
        k.cylinder("turntable", 0.55, 0.08, (0, 0, z - 0.08), "brass", segs=32, parent=root)
        return z
    if level == 3:                                        # cruciform outriggers with screw-jack feet
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = Vector((d[0] * 0.35, d[1] * 0.35, 0.4)), Vector((d[0] * 1.5, d[1] * 1.5, 0.2))
            k.beam("outrigger", a, b, (0.14, 0.16), "paint_olive_worn", parent=root)
            k.cylinder("jack_pad", 0.16, 0.05, (b.x, b.y, 0), "steel_worn", segs=16, parent=root)
            k.tube("jack_screw", (b.x, b.y, 0.05), (b.x, b.y, 0.36), 0.03, "steel_worn", parent=root, segs=8)
            k.tube("jack_handle", (b.x - 0.12, b.y, 0.36), (b.x + 0.12, b.y, 0.36), 0.015, "iron_black",
                   parent=root, segs=6, bevel=False)
        k.cylinder("column", 0.45, 0.56, (0, 0, 0.0), "paint_olive_worn", segs=28, parent=root)
        k.cylinder("column_cap", 0.55, 0.1, (0, 0, 0.56), "steel_worn", segs=32, parent=root)
        return z
    if level == 4:                                        # low armoured pedestal, bronze bands, a step
        k.cylinder("pedestal", 0.85, 0.64, (0, 0, 0), "iron_black", segs=40, parent=root, radius_top=0.8)
        for zz in (0.12, 0.5):
            k.torus("pedestal_band", 0.85 - zz * 0.07, 0.03, (0, 0, zz), "bronze_old", parent=root, segs=48,
                    tube_segs=6)
        k.box("step", (0.5, 0.6, 0.24), (1.05, 0.3, 0.12), "iron_black", parent=root, bevel=0.02)
        k.cylinder("turntable", 0.62, 0.08, (0, 0, 0.64), "bronze_old", segs=40, parent=root)
        return z
    # 5: marble octagon plinth, gilded azimuth ring with ticks
    k.cylinder("plinth", 1.12, 0.45, (0, 0, 0), "stone_pale", segs=8, parent=root)
    k.torus("azimuth_ring", 0.86, 0.035, (0, 0, 0.46), "gold_trim", parent=root, segs=64, tube_segs=6)
    for i in range(24):
        a = 2 * math.pi * i / 24
        d = Vector((math.cos(a), math.sin(a), 0))
        k.box("tick", (0.12, 0.025, 0.02), d * 0.98 + Vector((0, 0, 0.455)), "gold_trim", rot=(0, 0, a), parent=root,
              bevel=False)
    k.cylinder("turntable", 0.56, 0.15, (0, 0, 0.45), "gold_trim", segs=40, parent=root)
    return z


def _wheel(k, parent, c, r, mat):
    c = Vector(c)
    k.torus("tyre", r, 0.045, c, "iron_forged", rot=(0, math.pi / 2, 0), parent=parent, segs=32, tube_segs=6)
    k.torus("felloe", r - 0.06, 0.04, c, mat, rot=(0, math.pi / 2, 0), parent=parent, segs=32, tube_segs=6)
    k.cylinder("hub", 0.09, 0.2, c - Vector((0.1, 0, 0)), mat, segs=12, rot=(0, math.pi / 2, 0), parent=parent)
    for i in range(10):
        a = 2 * math.pi * i / 10
        k.beam("spoke", c, c + Vector((0, math.cos(a), math.sin(a))) * (r - 0.06), (0.035, 0.035), mat,
               parent=parent, bevel=False)


# -- the fork -------------------------------------------------------------------------------------
def _fork(k, t, level, s, zb, zc, fx):
    k.box("yoke", (2 * fx + 0.2, 0.36, 0.12), (0, 0, zb + 0.06), s["arm"], parent=t, bevel=0.015)
    for sx in (-1, 1):
        k.box("fork_arm", (0.14, 0.24, zc - zb), (sx * fx, 0, zb + (zc - zb) / 2), s["arm"], parent=t, bevel=0.015)
        k.cylinder("trunnion", 0.1, 0.12, (sx * (fx + 0.07), 0, zc), s["fit"], segs=16,
                   rot=(0, math.pi / 2, 0), parent=t)
    if level == 1:                                        # leather gas bags strapped behind the lamp
        for x in (-0.32, 0.32):
            b = _ball(k, t, (x, -0.55, zb + 0.32), 0.3, "leather", subdiv=3)
            b.scale = (0.9, 0.75, 0.62)
            k.hose("gas_hose", [(x, -0.4, zb + 0.5), (x * 0.4, -0.45, zc - 0.25), (0, -0.4, zc - 0.05)], 0.018,
                   "leather", parent=t)
    if level == 3:                                        # cam on the near side, worked by a crank
        c = Vector((fx + 0.14, -0.15, zc - 0.32))
        k.cylinder("cam", 0.17, 0.05, c, "steel_worn", segs=20, rot=(0, math.pi / 2, 0), parent=t)
        k.box("cam_lobe", (0.05, 0.12, 0.08), c + Vector((0.02, 0.12, 0.08)), "steel_worn", parent=t, bevel=False)
        k.beam("cam_crank", c + Vector((0.06, 0, 0)), c + Vector((0.06, -0.12, -0.22)), (0.03, 0.03), "iron_black",
               parent=t, bevel=False)
        k.tube("cam_rod", c + Vector((0.04, 0.12, 0.08)), (fx + 0.05, 0.45, zc + 0.1), 0.015, "steel_worn",
               parent=t, segs=6, bevel=False)


# -- heads ------------------------------------------------------------------------------------------
def _shade_lamp(k, h, s):
    """L1: iron lamp house, a light leather shade flaring forward, one bare bulb inside."""
    k.cylinder("lamp_house", 0.17, 0.22, (0, -0.5, 0), "iron_forged", segs=18, rot=ROT_Y, parent=h)
    k.tube("lamp_vent", (0, -0.4, 0.12), (0, -0.42, 0.52), 0.04, "iron_forged", parent=h, segs=10)
    k.cylinder("vent_cap", 0.08, 0.04, (0, -0.42, 0.52), "iron_forged", segs=12, parent=h)
    y0, y1 = -0.3, 0.42
    shade = k.lathe("shade", [(y0, 0.21), (y0 + 0.25, 0.36), (y1, 0.66), (y1, 0.63), (y0 + 0.25, 0.33),
                              (y0 + 0.02, 0.18)], "leather_pale", segs=40, parent=h)
    shade.data.polygons.foreach_set("use_smooth", [True] * len(shade.data.polygons))
    k.torus("shade_rim", 0.655, 0.028, (0, y1, 0), "leather", rot=ROT_TY, parent=h, segs=40, tube_segs=6)
    k.torus("shade_seam", 0.36, 0.012, (0, y0 + 0.25, 0), "leather", rot=ROT_TY, parent=h, segs=32, tube_segs=4)
    for i in range(8):                                    # stitched gores
        a = 2 * math.pi * i / 8 + 0.2
        p0 = Vector((0.215 * math.cos(a), y0 + 0.02, 0.215 * math.sin(a)))
        p1 = Vector((0.665 * math.cos(a), y1 - 0.01, 0.665 * math.sin(a)))
        k.tube("gore_seam", p0, p1, 0.008, "leather", parent=h, segs=4, bevel=False)
    k.cylinder("socket", 0.07, 0.16, (0, -0.28, 0), "iron_forged", segs=12, rot=ROT_Y, parent=h)
    _glow(_ball(k, h, (0, -0.0, 0), 0.17, "lamp_glow", subdiv=3))
    for x in (-0.6, 0.6):                                # side straps to the trunnions
        k.beam("shade_strap", (x, 0, 0), (x * 0.5, 0.0, 0), (0.04, 0.05), "iron_forged", parent=h, bevel=False)
    return y1


def _four_bulbs(k, h, s, fx):
    """L2: a brass cross with four open bulbs, a small concave mirror behind them."""
    k.box("crossbar", (2 * fx, 0.12, 0.12), (0, -0.26, 0), "timber_tarred", parent=h, bevel=0.01)
    k.lathe("mirror_back", [(-0.16, 0.0), (-0.16, 0.6), (-0.04, 0.62), (-0.04, 0.0)], "brass", segs=40,
            parent=h)
    k.lathe("mirror", [(-0.035, 0.0), (-0.05, 0.0), (-0.05, 0.58), (-0.0, 0.58), (-0.06, 0.3), (-0.08, 0.001)],
            "chrome", segs=40, parent=h)
    k.torus("mirror_rim", 0.61, 0.025, (0, -0.02, 0), "brass", rot=ROT_TY, parent=h, segs=40, tube_segs=6)
    k.cylinder("hub", 0.09, 0.12, (0, -0.02, 0), "brass", segs=16, rot=ROT_Y, parent=h)
    for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
        d = Vector((math.cos(a), 0, math.sin(a)))
        tip = d * 0.58 + Vector((0, 0.1, 0))
        k.beam("cross_arm", Vector((0, 0.08, 0)), tip, (0.04, 0.04), "brass", parent=h, bevel=False)
        k.cylinder("socket", 0.055, 0.12, tip, "brass", segs=12, rot=ROT_Y, parent=h)
        _glow(_ball(k, h, tip + Vector((0, 0.27, 0)), 0.17, "lamp_glow", subdiv=3))
        k.torus("bulb_neck", 0.06, 0.015, tip + Vector((0, 0.13, 0)), "brass", rot=ROT_TY, parent=h, segs=12,
                tube_segs=4)
    return 0.5


def _drum(k, h, level, s):
    """L3-5: the drum, lens and louvres (3), flash trays (4), filter wheel (5)."""
    R = R_DRUM[level]
    d, band = s["drum"], s["band"]
    yb, yf = -0.5, 0.48
    k.lathe("drum", [(yb, R * 0.94), (yb + 0.04, R), (yf, R), (yf, R * 0.95), (yb + 0.08, R * 0.9)], d, segs=44,
            parent=h)
    k.cylinder("back_plate", R * 0.95, 0.04, (0, yb, 0), d, segs=40, rot=ROT_Y, parent=h)
    k.cylinder("lamp_house", R * 0.62, 0.34, (0, yb - 0.34, 0), d, segs=32, rot=ROT_Y, parent=h)
    k.tube("chimney", (0, yb - 0.17, R * 0.55), (0, yb - 0.17, R * 0.55 + 0.22 + 0.03 * level), 0.1 + 0.01 * level, d,
           parent=h, segs=16)
    k.cylinder("chimney_cap", 0.17 + 0.01 * level, 0.06, (0, yb - 0.17, R * 0.55 + 0.22 + 0.03 * level), band,
               segs=16, parent=h)
    for f in (0.15, 0.85):
        k.torus("drum_band", R + 0.012, 0.022, (0, yb + (yf - yb) * f, 0), band, rot=ROT_TY, parent=h, segs=48,
                tube_segs=6)
    if level == 3:                                        # rivet rows
        for f in (0.08, 0.92):
            for i in range(24):
                a = 2 * math.pi * i / 24
                k.cylinder("rivet", 0.018, 0.02, (R * math.cos(a), yb + (yf - yb) * f, R * math.sin(a)), "steel_worn",
                           segs=6, parent=h, bevel=False)
    # the face: lens with Fresnel rings and a bright core
    k.cylinder("lens", R * 0.95, 0.03, (0, yf - 0.05, 0), "lens_glass", segs=44, rot=ROT_Y, parent=h)
    for f in (0.42, 0.58, 0.74, 0.88):
        k.torus("fresnel", R * f, 0.008, (0, yf - 0.015, 0), "lens_glass", rot=ROT_TY, parent=h, segs=40,
                tube_segs=4)
    _glow(k.cylinder("core", R * 0.3, 0.015, (0, yf - 0.02, 0), "lamp_glow", segs=28, rot=ROT_Y, parent=h,
                     bevel=False))
    k.torus("face_rim", R + 0.01, 0.035, (0, yf, 0), band, rot=ROT_TY, parent=h, segs=48, tube_segs=6)
    if level >= 3:                                        # louvre slats across the face, on pivots
        for i in range(-3, 4):
            z = i * R * 0.26
            w = math.sqrt(max(R * R * 0.9 - z * z, 0.01))
            k.box("louvre", (2 * w, 0.03, 0.07), (0, yf + 0.03, z), s["arm"] if level < 5 else "silver_satin",
                  rot=(math.radians(28), 0, 0), parent=h, bevel=False)
        k.box("louvre_link", (0.03, 0.03, R * 1.6), (R * 0.93, yf + 0.05, 0), s["fit"], parent=h, bevel=False)
    if level >= 4:                                        # ring of magnesium flash trays round the face
        for i in range(6):
            a = math.pi / 2 + 2 * math.pi * i / 6
            dv = Vector((math.cos(a), 0, math.sin(a)))
            p = dv * (R + 0.2) + Vector((0, yf + 0.06, 0))
            k.beam("tray_arm", dv * R + Vector((0, yf - 0.05, 0)), p, (0.03, 0.03), band, parent=h, bevel=False)
            k.cylinder("tray", 0.11, 0.04, p, "silver_satin" if level == 4 else "gold_trim", segs=16,
                       rot=(math.radians(-60), 0, 0), parent=h)
            _glow(k.cylinder("tray_powder", 0.08, 0.02, p + Vector((0, 0.01, 0.02)), "plaster", segs=14,
                             rot=(math.radians(-60), 0, 0), parent=h, bevel=False))
    if level == 5:                                        # coloured filter wheel beside the face
        wc = Vector((R * 1.05, yf + 0.12, R * 0.2))
        k.torus("filter_wheel", R * 0.62, 0.03, wc, "gold_trim", rot=ROT_TY, parent=h, segs=40, tube_segs=6)
        k.cylinder("filter_hub", 0.07, 0.1, wc - Vector((0, 0.05, 0)), "gold_trim", segs=16, rot=ROT_Y, parent=h)
        cols = ["glass_blue", "glass_amber", "glass_red"] * 2
        for i, col in enumerate(cols):
            a = 2 * math.pi * i / 6
            p = wc + Vector((math.cos(a), 0, math.sin(a))) * R * 0.38
            k.cylinder("filter_glass", R * 0.22, 0.02, p, col, segs=24, rot=ROT_Y, parent=h, bevel=False)
            k.beam("filter_spoke", wc, p, (0.02, 0.02), "gold_trim", parent=h, bevel=False)
        k.beam("filter_bracket", Vector((R * 0.8, yf - 0.1, 0)), wc, (0.04, 0.04), "gold_trim", parent=h,
               bevel=False)
    return yf


# -- ammo pile --------------------------------------------------------------------------------
def _ammo(k, root, level, s):
    g = Vector((1.55, 1.15, 0))
    if level >= 6:
        return _ammo_myth(k, root, level, g)
    if level == 1:                                        # basket of quicklime blocks
        k.cylinder("basket", 0.32, 0.34, g, "wicker", segs=20, parent=root, radius_top=0.35)
        for i in range(4):
            k.box("lime_block", (0.14, 0.14, 0.12), g + Vector((-0.12 + 0.08 * i, -0.05 + 0.05 * (i % 2), 0.36)),
                  "plaster", rot=(0, 0, 0.3 * i), parent=root, bevel=0.01)
    elif level == 2:                                      # crate of lime, two gas bottles
        k.box("lime_crate", (0.7, 0.5, 0.35), g + Vector((0, 0, 0.175)), "timber_raw", parent=root, bevel=0.01)
        for i, (mat, x) in enumerate((("paint_blue", -1.2), ("paint_red", -1.52))):
            k.cylinder("gas_bottle", 0.13, 0.9, (x, 1.4, 0), mat, segs=16, parent=root)
            k.cylinder("bottle_valve", 0.05, 0.12, (x, 1.4, 0.9), "brass", segs=10, parent=root)
    elif level == 3:                                      # accumulator crate, rack of carbon rods
        k.box("accumulators", (0.8, 0.55, 0.42), g + Vector((0, 0, 0.21)), "paint_olive_worn", parent=root,
              bevel=0.015)
        for i in range(3):
            k.cylinder("terminal", 0.035, 0.06, g + Vector((-0.2 + 0.2 * i, 0, 0.42)), "copper", segs=8,
                       parent=root, bevel=False)
        k.beam("rod_rack", (-1.45, 1.2, 0.5), (-0.85, 1.2, 0.5), (0.06, 0.06), "paint_olive_worn", parent=root)
        for i in range(6):
            k.tube("carbon_rod", (-1.35 + 0.08 * i, 1.2, 0.02), (-1.33 + 0.08 * i, 1.22, 0.85), 0.018, "iron_black",
                   parent=root, segs=6, bevel=False)
    elif level == 4:                                      # magnesium ribbon reels, powder tins
        for i in range(3):
            c = g + Vector((-0.35 * i, 0.1 * i, 0.22))
            k.cylinder("ribbon_reel", 0.22, 0.12, c, "silver_satin", segs=24, rot=(math.pi / 2, 0, 0), parent=root)
        for i in range(3):
            k.cylinder("powder_tin", 0.11, 0.3, (-1.25 + 0.25 * i, 1.35, 0), "bronze_old", segs=16, parent=root)
    else:                                                 # lacquered case of coloured glasses
        k.box("glass_case", (0.9, 0.6, 0.2), g + Vector((0, 0, 0.1)), "timber_varnish", parent=root, bevel=0.015)
        k.box("case_trim", (0.94, 0.64, 0.03), g + Vector((0, 0, 0.215)), "gold_trim", parent=root, bevel=0.005)
        for i, col in enumerate(("glass_blue", "glass_amber", "glass_red")):
            k.cylinder("spare_glass", 0.11, 0.025, g + Vector((-0.25 + 0.25 * i, 0, 0.23)), col, segs=20,
                       parent=root, bevel=False)


# -- animation -------------------------------------------------------------------------------------
def key_fire_animation(scene):
    prefs = bpy.context.preferences.edit
    old = prefs.keyframe_new_interpolation_type
    prefs.keyframe_new_interpolation_type = "LINEAR"
    for f in range(FIRE_FRAMES + 1):
        set_fire_frame(f)
        for o, _ in _RIG["glow"]:
            o.keyframe_insert("scale", frame=f)
    prefs.keyframe_new_interpolation_type = old
    scene.frame_set(0)


def set_fire_frame(f, scene=None):
    if scene is not None and _RIG["glow"] and _RIG["glow"][0][0].animation_data is not None:
        scene.frame_set(f)
    else:
        g = 1.0 if f == 0 else FIRE[f - 1]
        for o, s0 in _RIG["glow"]:
            o.scale = tuple(v * g for v in s0)
    bpy.context.view_layer.update()


# -- levels 6 and 7: the anglerfish -----------------------------------------------------------------
def _base_myth(k, root, level, z):
    """6: a black stone plinth with silver bands, a turntable of overlapping silver scales.
    7: the same plinth, the turntable a great vertebra with knuckles round its rim."""
    from .giant import ellipsoid
    k.cylinder("plinth", 1.12, z - 0.12, (0, 0, 0), "stone_jet", segs=48, parent=root, radius_top=1.02)
    for zz in (0.08, z - 0.2):
        k.torus("plinth_band", 1.12 - zz * 0.16 + 0.01, 0.025, (0, 0, zz), "silver" if level == 6 else "gold_trim", parent=root, segs=48,
                tube_segs=6)
    if level >= 6:
        k.cylinder("turntable", 0.8, 0.12, (0, 0, z - 0.12), "iron_black", segs=40, parent=root)
        for row, zz in enumerate((z - 0.09, z - 0.03)):
            for j in range(30):
                a = 2 * math.pi * (j + 0.5 * row) / 30
                n = Vector((math.cos(a), math.sin(a), 0))
                ellipsoid(k, root, n * 0.8 + Vector((0, 0, zz)), (n, Vector((-n.y, n.x, 0)), Vector((0, 0, 1))),
                          (0.02, 0.1, 0.05), "silver", "scale", subdiv=2)
    else:
        k.cylinder("centrum", 0.84, 0.12, (0, 0, z - 0.12), "silver_satin", segs=48, parent=root, bevel=0.02)
        k.torus("epiphyseal_ring", 0.76, 0.035, (0, 0, z - 0.005), "silver_satin", parent=root, segs=48, tube_segs=8)
        for j in range(22):
            a = 2 * math.pi * j / 22
            n = Vector((math.cos(a), math.sin(a), 0))
            ellipsoid(k, root, n * 0.84 + Vector((0, 0, z - 0.06)), (n, Vector((-n.y, n.x, 0)), Vector((0, 0, 1))),
                      (0.05, 0.08, 0.06), "silver_satin", "knuckle", subdiv=2)
    _fish_bones(k, root, level)
    return z


def _lure(k, h, c, r, level):
    """The esca: a great glass bulb with the light in it (6), with a soul in it (7)."""
    k.lathe("lure_glass", [(-r, 0.0), (-r * 0.7, r * 0.72), (0.0, r), (r * 0.7, r * 0.72), (r, 0.0)], "glass_clear",
            segs=36, loc=c, parent=h)
    _glow(_ball(k, h, c, r * 0.74, "lamp_glow" if level == 6 else "soul_smoke", subdiv=3))
    if level == 7:
        for i in range(5):                               # wisps of souls round the core
            a = 2 * math.pi * i / 5
            w = _ball(k, h, Vector(c) + Vector((math.cos(a) * r * 0.55, math.sin(a) * r * 0.2, math.sin(a) * r * 0.5)),
                      r * 0.16, "soul_smoke", subdiv=2)
            w.scale = (1.0, 1.0, 1.8)
            _glow(w)


def _fan(k, h, root, tips, mat_ray, mat_web, r0=0.018, web=0.012, name="fin"):
    """A fin: bony rays from root to each tip, a thin web between them."""
    from .harpoon import _fin
    for tp in tips:
        k.tube(name + "_ray", root, tp, r0, mat_ray, radius_end=r0 * 0.3, parent=h, segs=6, bevel=False)
    if mat_web:
        n = 6
        a = [Vector(root).lerp(Vector(tips[0]), i / n) for i in range(1, n + 1)]
        b = [Vector(root).lerp(Vector(tips[-1]), i / n) for i in range(1, n + 1)]
        mid = [Vector(root).lerp(Vector(tips[len(tips) // 2]), i / n) for i in range(1, n + 1)]
        _fin(k, h, a, mid, web, mat_web, name + "_web")
        _fin(k, h, mid, b, web, mat_web, name + "_web")


def _angler(k, h, level, s):
    """6: a deep-sea anglerfish (Melanocetus): a round black body, a huge gaping mouth with long
    silver fangs on both jaws (the lower jaw juts), the lure in the mouth, the rod from the brow.
    Small eyes high on the head, a fin fan at the tail, pectoral fins over the trunnions."""
    from .giant import ellipsoid, carve
    from .harpoon import _sweep, _curve3
    R = R_FISH[level]
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    ax = (X, Y, Z)
    body = ellipsoid(k, h, (0, -0.15 * R, 0.05 * R), ax, (0.76 * R, 1.0 * R, 0.98 * R), "black_gloss", "body",
                     subdiv=4)
    tail = _sweep(k, h, [Vector((0, y * R, z * R)) for y, z in ((-0.6, 0.0), (-1.0, 0.02), (-1.3, 0.05),
                                                                  (-1.45, 0.07))],
                  [0.55 * R, 0.32 * R, 0.14 * R, 0.08 * R], "black_gloss", [(0.7, 1.0)] * 4, None, n=16, name="tail")
    mouth = ellipsoid(k, h, (0, 0.82 * R, -0.08 * R), ax, (0.72 * R, 0.68 * R, 0.66 * R), "black_gloss", "c")
    carve(k, body, [tail], [mouth])
    k.lathe("throat", [(0.05 * R, 0.0), (0.12 * R, 0.62 * R), (0.36 * R, 0.66 * R), (0.36 * R, 0.0)],
            "flesh_dark", segs=32, loc=(0, 0, -0.08 * R), parent=h)
    # jaws: thick lips round the opening; the lower jaw juts forward and up
    up_lip, lo_lip = [], []
    for i in range(13):
        a = math.pi * i / 12
        up_lip.append(Vector((math.cos(a) * 0.7 * R, 0.62 * R + 0.12 * R * math.sin(a), -0.08 * R + 0.5 * R * math.sin(a) ** 0.9)))
        lo_lip.append(Vector((math.cos(a) * 0.8 * R, 0.66 * R + 0.5 * R * math.sin(a), -0.04 * R - 0.62 * R * math.sin(a) ** 0.9
                              + 0.12 * R * (1 - math.sin(a)))))
    _sweep(k, h, up_lip, [0.07 * R] * 13, "black_gloss", None, None, n=10, name="upper_jaw")
    _sweep(k, h, lo_lip, [0.11 * R] * 13, "black_gloss", None, None, n=10, name="lower_jaw")
    for i in (2, 10):                                     # the jaw joints behind the lips
        _sweep(k, h, [lo_lip[0 if i < 6 else 12], up_lip[0 if i < 6 else 12] - Vector((0, 0.1 * R, 0))],
               [0.1 * R, 0.08 * R], "black_gloss", None, None, n=8, name="jaw_hinge")
    for lip, sg, ln in ((up_lip, -1, 0.42), (lo_lip, 1, 0.55)):
        for i in range(1, 12):
            p = lip[i]
            c = Vector((0, 0.6 * R, -0.08 * R))
            inward = (c - p)
            inward.y = 0
            inward.normalize()
            L = ln * R * (0.55 + 0.45 * math.sin(math.pi * i / 12)) * (1.0 if i % 2 else 0.7)
            tip = p + inward * L * 0.45 + Z * sg * L * 0.75 + Y * L * 0.15
            k.tube("fang", p, tip, 0.032 * R, "silver", radius_end=0.0, parent=h, segs=6, bevel=False)
    lure_c = Vector((0, 0.66 * R, -0.08 * R))
    _lure(k, h, lure_c, 0.44 * R, level)
    rod = _curve3([(0, 0.05 * R, 0.93 * R), (0, 0.45 * R, 1.28 * R), (0, 0.95 * R, 1.12 * R), (0, 1.05 * R, 0.7 * R),
                   (0, 0.8 * R, 0.4 * R)], 16)
    from .harpoon import _chain
    _chain(k, h, rod, 0.06 * R, 0.03 * R, "silver", "illicium")
    k.tube("lure_stalk", rod[-1], lure_c + Z * 0.42 * R, 0.022 * R, "silver", parent=h, segs=8, bevel=False)
    for sx in (-1, 1):                                    # small eyes high on the head
        e = Vector((sx * 0.5 * R, 0.25 * R, 0.62 * R))
        ellipsoid(k, h, e, ax, (0.07 * R, 0.07 * R, 0.07 * R), "black_gloss", "eye", subdiv=2)
        k.torus("eye_ring", 0.075 * R, 0.012 * R, e, "silver", rot=(0, math.pi / 2 * sx * 0.6, 0), parent=h, segs=16,
                tube_segs=4)
        # pectoral fin over the trunnion
        root = Vector((sx * 0.84 * R, -0.25 * R, -0.15 * R))
        tips = [root + Vector((sx * 0.2 * R, -0.25 * R * math.cos(t), 0.4 * R * math.sin(t) - 0.1 * R))
                for t in (0.2, 0.7, 1.2, 1.7, 2.2)]
        _fan(k, h, root, tips, "silver", s["drum"], 0.018 * R, 0.018 * R, "pectoral")
    tt = Vector((0, -1.45 * R, 0.07 * R))                 # tail fan
    _fan(k, h, tt, [tt + Vector((0, -0.55 * R * math.cos(a), 0.55 * R * math.sin(a))) for a in
                    (-0.9, -0.45, 0.0, 0.45, 0.9)], "silver", s["drum"], 0.02 * R, 0.02 * R, "caudal")
    d0 = Vector((0, -0.95 * R, 0.62 * R))                 # soft dorsal fin near the tail
    _fan(k, h, d0, [d0 + Vector((0, -0.3 * R * f, 0.3 * R)) for f in (0.2, 0.6, 1.0, 1.4)], "silver", s["drum"],
         0.014 * R, 0.014 * R, "dorsal")
    for i in range(14):                                   # silver bristles along the lateral line
        a = math.pi * 0.15 + math.pi * 0.7 * i / 13
        for sx in (-1, 1):
            p = Vector((sx * 0.86 * R * math.sin(a), -0.15 * R - 0.9 * R * math.cos(a), 0.05 * R))
            n = (p - Vector((0, -0.15 * R, 0))).normalized()
            k.tube("bristle", p, p + n * 0.09 * R, 0.012 * R, "silver", radius_end=0.0, parent=h, segs=5, bevel=False)
    return 1.0 * R


def _jaw_arcs(R):
    """The two jaw rims of the gaping mouth (shared by the living fish and its skeleton)."""
    up_lip, lo_lip = [], []
    for i in range(13):
        a = math.pi * i / 12
        sa = math.sin(a)
        up_lip.append(Vector((math.cos(a) * 0.7 * R, 0.62 * R + 0.12 * R * sa, -0.08 * R + 0.5 * R * sa ** 0.9)))
        lo_lip.append(Vector((math.cos(a) * 0.8 * R, 0.66 * R + 0.5 * R * sa,
                              -0.04 * R - 0.62 * R * sa ** 0.9 + 0.12 * R * (1 - sa))))
    return up_lip, lo_lip


def _fangs(k, h, up_lip, lo_lip, R, scale=1.0):
    Z, Y = Vector((0, 0, 1)), Vector((0, 1, 0))
    for lip, sg, ln in ((up_lip, -1, 0.42), (lo_lip, 1, 0.55)):
        for i in range(1, 12):
            p = lip[i]
            inward = Vector((0, 0.6 * R, -0.08 * R)) - p
            inward.y = 0
            inward.normalize()
            L = ln * scale * R * (0.55 + 0.45 * math.sin(math.pi * i / 12)) * (1.0 if i % 2 else 0.7)
            tip = p + inward * L * 0.45 + Z * sg * L * 0.75 + Y * L * 0.15
            k.tube("fang", p, tip, 0.032 * R, "silver", radius_end=0.0, parent=h, segs=6, bevel=False)


def _angler_bones(k, h, s):
    """7: a giant anglerfish (Thaumatichthys), drawn bigger: its body a see-through glowing ghost of
    the living fish (the same body, mouth and fins as at 6), the skeleton inside it in lacquered
    bone: the braincase, the great jaws gaping with rows of long fangs round the lure, the quadrate
    hinges and gill covers, the backbone through the middle of the body with neural spines above,
    pleural ribs round the gut and haemal spines under the tail, the fins' rays carrying the ghost
    fin webs. A soul glows in the gut; the lure hangs from the roof of the mouth."""
    from .giant import ellipsoid, carve
    from .harpoon import _sweep, _curve3
    R = R_FISH[7]
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    ax = (X, Y, Z)
    B, V = "silver_satin", "b67_soul_veil"
    # the ghost of the body
    body = ellipsoid(k, h, (0, -0.15 * R, 0.05 * R), ax, (0.76 * R, 1.0 * R, 0.98 * R), V, "ghost_body", subdiv=4)
    tail = _sweep(k, h, [Vector((0, y * R, z * R)) for y, z in ((-0.6, 0.0), (-1.0, 0.02), (-1.3, 0.05),
                                                                  (-1.45, 0.07))],
                  [0.55 * R, 0.32 * R, 0.14 * R, 0.08 * R], V, [(0.7, 1.0)] * 4, None, n=16, name="ghost_tail")
    mouth = ellipsoid(k, h, (0, 0.82 * R, -0.08 * R), ax, (0.72 * R, 0.68 * R, 0.66 * R), V, "c")
    carve(k, body, [tail], [mouth])
    # jaws, fangs, skull
    up_lip, lo_lip = _jaw_arcs(R)
    _sweep(k, h, up_lip, [0.075 * R] * 13, B, None, None, n=10, name="premaxilla")
    _sweep(k, h, lo_lip, [0.1 * R] * 13, B, [(1.0, 1.4)] * 13, None, n=10, name="dentary")
    _fangs(k, h, up_lip, lo_lip, R, 1.1)
    ellipsoid(k, h, (0, 0.12 * R, 0.55 * R), ax, (0.4 * R, 0.5 * R, 0.26 * R), B, "braincase", subdiv=3)
    _sweep(k, h, [Vector((0, 0.5 * R, 0.62 * R)), Vector((0, 0.1 * R, 0.84 * R)), Vector((0, -0.3 * R, 0.8 * R))],
           [0.03 * R, 0.05 * R, 0.03 * R], B, [(0.5, 1.4)] * 3, None, n=8, name="supraoccipital_crest")
    for sx in (-1, 1):
        i0 = 0 if sx > 0 else 12
        q = Vector((sx * 0.66 * R, 0.25 * R, -0.12 * R))             # quadrate: both jaws hinge on it
        _sweep(k, h, [up_lip[i0], q], [0.075 * R, 0.08 * R], B, None, None, n=8, name="maxilla")
        _sweep(k, h, [lo_lip[i0], q], [0.1 * R, 0.085 * R], B, None, None, n=8, name="articular")
        _sweep(k, h, [q, Vector((sx * 0.38 * R, 0.0, 0.48 * R))], [0.07 * R, 0.055 * R], B, None, None, n=8,
               name="hyomandibular")
        _sweep(k, h, [q, Vector((sx * 0.55 * R, -0.05 * R, -0.45 * R)), Vector((sx * 0.25 * R, 0.1 * R, -0.62 * R))],
               [0.05 * R, 0.04 * R, 0.03 * R], B, None, None, n=8, name="ceratohyal")
        ellipsoid(k, h, (sx * 0.62 * R, -0.12 * R, 0.12 * R), (Vector((sx, 0, 0)), Y, Z),
                  (0.025 * R, 0.28 * R, 0.36 * R), B, "opercle", subdiv=3)
        for j in range(4):                                # gill arches behind the jaw hinge
            g0 = Vector((sx * 0.25 * R, -0.05 * R - 0.08 * R * j, 0.35 * R))
            _sweep(k, h, [g0, Vector((sx * 0.5 * R, -0.08 * R - 0.08 * R * j, 0.0)),
                          Vector((sx * 0.22 * R, 0.02 * R - 0.08 * R * j, -0.4 * R))],
                   [0.022 * R] * 3, B, None, None, n=6, name="gill_arch")
        o = Vector((sx * 0.3 * R, 0.32 * R, 0.6 * R))
        ellipsoid(k, h, o, ax, (0.1 * R, 0.1 * R, 0.1 * R), "bore", "orbit", subdiv=2)
        k.torus("orbit_ring", 0.1 * R, 0.016 * R, o + Vector((sx * 0.04 * R, 0, 0.02 * R)), "gold_trim",
                rot=(0, sx * 0.9, 0), parent=h, segs=20, tube_segs=5)
        ellipsoid(k, h, o + Vector((sx * 0.03 * R, 0.02 * R, 0.01 * R)), ax, (0.045 * R,) * 3, "soul_smoke",
                  "eye_glow", subdiv=2)
        # the shoulder girdle (cleithrum) behind the gill cover, the pectoral fin on it
        _sweep(k, h, [Vector((sx * 0.3 * R, -0.3 * R, 0.6 * R)), Vector((sx * 0.68 * R, -0.36 * R, 0.0)),
                      Vector((sx * 0.35 * R, -0.3 * R, -0.62 * R))], [0.035 * R, 0.04 * R, 0.03 * R], B, None, None,
               n=8, name="cleithrum")
        root = Vector((sx * 0.72 * R, -0.4 * R, -0.12 * R))
        _fan(k, h, root, [root + Vector((sx * 0.22 * R, -0.3 * R * math.cos(t), 0.42 * R * math.sin(t) - 0.1 * R))
                          for t in (0.2, 0.7, 1.2, 1.7, 2.2)], B, V, 0.02 * R, 0.014 * R, "pectoral")
    # the backbone through the middle of the body to the tail
    spine = _curve3([(0, 0.0, 0.42 * R), (0, -0.45 * R, 0.3 * R), (0, -0.9 * R, 0.14 * R), (0, -1.2 * R, 0.08 * R),
                     (0, -1.45 * R, 0.07 * R)], 18)
    n = len(spine)
    for i, p in enumerate(spine):
        f = 1 - 0.55 * i / (n - 1)
        ellipsoid(k, h, p, ax, (0.06 * R * f, 0.045 * R, 0.06 * R * f), B, "centrum", subdiv=2)
        # body depth above/below the column at this station (the ghost body's outline)
        yb = (p.y + 0.15 * R) / (1.0 * R)
        top = 0.05 * R + 0.98 * R * math.sqrt(max(0.0, 1 - yb * yb)) if p.y > -0.95 * R else 0.0
        hi = max(0.18 * R, top - p.z - 0.06 * R) if p.y > -0.95 * R else 0.18 * R * (1 - (i / n) * 0.6)
        k.tube("neural_spine", p, p + Vector((0, -0.18 * hi, hi)), 0.018 * R * f, B, radius_end=0.004, parent=h,
               segs=5, bevel=False)
        if p.y < -0.75 * R:                               # haemal spines under the tail
            k.tube("haemal_spine", p, p + Vector((0, -0.18 * hi, -hi * 0.9)), 0.016 * R * f, B, radius_end=0.004,
                   parent=h, segs=5, bevel=False)
        elif i % 2 == 0 and i > 0:                        # pleural ribs round the gut
            for sx in (-1, 1):
                rr = 0.62 * R * math.sqrt(max(0.2, 1 - ((p.y + 0.3 * R) / (0.75 * R)) ** 2))
                pts = [p + Vector((sx * rr * math.sin(t) * 0.95, -0.12 * R * t / 2.4, -rr * (1 - math.cos(t)) * 0.75))
                       for t in [0.15 + 2.2 * u / 7 for u in range(8)]]
                _sweep(k, h, [p] + pts, [0.022 * R] * 2 + [0.02 * R] * 6 + [0.006 * R], B, None, None, n=6,
                       name="rib")
    soul = _ball(k, h, Vector((0, -0.35 * R, -0.12 * R)), 0.34 * R, "soul_core", subdiv=3)
    soul.scale = (0.9, 1.15, 0.85)
    _glow(soul)
    tt = spine[-1]                                        # caudal fin rays on the hypural plate, ghost web
    ellipsoid(k, h, tt, ax, (0.03 * R, 0.07 * R, 0.12 * R), B, "hypural", subdiv=2)
    _fan(k, h, tt, [tt + Vector((0, -0.55 * R * math.cos(a), 0.55 * R * math.sin(a))) for a in
                    (-0.9, -0.55, -0.2, 0.2, 0.55, 0.9)], B, V, 0.022 * R, 0.014 * R, "caudal")
    d0 = Vector((0, -0.95 * R, 0.62 * R))                 # soft dorsal fin near the tail
    _fan(k, h, d0, [d0 + Vector((0, -0.3 * R * f, 0.3 * R)) for f in (0.2, 0.6, 1.0, 1.4)], B, V,
         0.016 * R, 0.012 * R, "dorsal")
    a0 = Vector((0, -0.95 * R, -0.5 * R))                 # anal fin under it
    _fan(k, h, a0, [a0 + Vector((0, -0.3 * R * f, -0.25 * R)) for f in (0.2, 0.6, 1.0, 1.4)], B, V,
         0.016 * R, 0.012 * R, "anal")
    lure_c = Vector((0, 0.66 * R, -0.08 * R))             # hanging from the roof of the mouth
    k.tube("lure_stalk", Vector((0, 0.55 * R, 0.45 * R)), lure_c + Z * 0.4 * R, 0.035 * R, "gold_trim", parent=h,
           segs=8, bevel=False)
    _lure(k, h, lure_c, 0.44 * R, 7)
    return 1.0 * R


def _lure_drum(k, t, zb, zc, fx):
    """6: a revolving drum of four spare lures on a post beside the fork (right side); a silver rod
    indexes it each flash and a feed arm passes the next lure to the head."""
    c = Vector((fx + 0.42, -0.25, zc - 0.25))
    k.tube("drum_post", Vector((c.x, c.y, zb)), c - Vector((0, 0, 0.3)), 0.05, "iron_black", parent=t, segs=10)
    k.box("drum_bracket", (0.5, 0.14, 0.08), (fx + 0.2, -0.25, zb + 0.04), "iron_black", parent=t, bevel=0.01)
    L = 0.5
    for dy in (-L / 2, L / 2):
        k.tube("drum_disc", c + Vector((0, dy - 0.02, 0)), c + Vector((0, dy + 0.02, 0)), 0.3, "iron_black", parent=t,
               segs=28)
        k.torus("drum_trim", 0.3, 0.015, c + Vector((0, dy, 0)), "silver", rot=ROT_TY, parent=t, segs=28, tube_segs=4)
    k.tube("drum_axle", c - Vector((0, L / 2 + 0.1, 0)), c + Vector((0, L / 2 + 0.06, 0)), 0.03, "silver", parent=t,
           segs=8)
    k.tube("drum_ratchet", c - Vector((0, L / 2 + 0.08, 0)), c - Vector((0, L / 2 + 0.04, 0)), 0.16, "silver",
           parent=t, segs=16)
    for j in range(4):
        b = 2 * math.pi * j / 4 + math.pi / 4
        p = c + Vector((0.18 * math.cos(b), 0, 0.18 * math.sin(b)))
        k.lathe("spare_lure", [(-0.13, 0.0), (-0.09, 0.09), (0.0, 0.13), (0.09, 0.09), (0.13, 0.0)], "glass_clear",
                segs=20, loc=p, parent=t)
        _glow(_ball(k, t, p, 0.09, "lamp_glow", subdiv=2))
    k.tube("index_rod", c + Vector((-0.1, -L / 2 - 0.06, 0.12)), Vector((fx + 0.07, -0.2, zc)), 0.015, "silver",
           parent=t, segs=6)


def _condenser(k, t, zb, zc, fx):
    """7: the soul condenser: a glass column of swirling souls in a copper coil, bellows at its
    foot, a copper pipe over to the trunnion and into the fish's back."""
    from .harpoon import _rope
    b = Vector((-fx - 0.45, -0.3, zb))
    hgt = 1.25
    k.cylinder("cond_foot", 0.2, 0.1, b, "silver", segs=24, radius_top=0.16, parent=t)
    k.box("cond_bracket", (0.55, 0.16, 0.08), (-fx - 0.22, -0.3, zb + 0.04), "iron_black", parent=t, bevel=0.01)
    k.cylinder("cond_glass", 0.13, hgt, b + Vector((0, 0, 0.1)), "glass_clear", segs=24, parent=t)
    k.cylinder("cond_souls", 0.08, hgt - 0.05, b + Vector((0, 0, 0.12)), "soul_core", segs=16, parent=t)
    coil = [b + Vector((0.155 * math.cos(u), 0.155 * math.sin(u), 0.2 + (hgt - 0.25) * u / (2 * math.pi * 7)))
            for u in [2 * math.pi * 7 * i / 140 for i in range(141)]]
    _rope(k, t, coil, 0.011, "copper", "coil")
    for z in (0.12, 0.7, hgt + 0.1):
        k.torus("cond_hoop", 0.14, 0.016, b + Vector((0, 0, z)), "silver", parent=t, segs=24, tube_segs=5)
    k.cylinder("cond_crown", 0.17, 0.12, b + Vector((0, 0, hgt + 0.1)), "silver", segs=24, radius_top=0.05, parent=t)
    _ball(k, t, b + Vector((0, 0, hgt + 0.25)), 0.05, "soul_smoke", subdiv=2)
    bel = b + Vector((0.0, -0.36, 0.0))
    k.box("bellows", (0.2, 0.26, 0.12), bel + Vector((0, 0, 0.06)), "leather", parent=t, bevel=0.02)
    k.box("bellows_board", (0.22, 0.28, 0.025), bel + Vector((0, 0, 0.13)), "timber_varnish", parent=t,
          rot=(0.15, 0, 0), bevel=0.005)
    top = b + Vector((0, 0, hgt + 0.22))
    _rope(k, t, [top, top + Vector((0.1, 0, 0.08)), Vector((-fx - 0.1, -0.3, zc + 0.15)), Vector((-fx + 0.05, 0, zc))],
          0.018, "copper", "pipe")


def _ammo_myth(k, root, level, g):
    """6: spare lures in a silver frame on a black stone block. 7: lures in the cradle of a great
    anglerfish jaw (dentary with its fangs)."""
    from .harpoon import _sweep
    if level == 6:
        k.box("lure_block", (0.8, 0.55, 0.18), g + Vector((0, 0, 0.09)), "stone_jet", parent=root, bevel=0.015)
        k.box("lure_trim", (0.84, 0.59, 0.025), g + Vector((0, 0, 0.19)), "silver", parent=root, bevel=0.005)
        for i in range(3):
            p = g + Vector((-0.24 + 0.24 * i, 0, 0.33))
            k.torus("lure_ring", 0.12, 0.015, p - Vector((0, 0, 0.1)), "silver", parent=root, segs=16, tube_segs=4)
            k.lathe("spare_lure", [(-0.14, 0.0), (-0.1, 0.1), (0.0, 0.14), (0.1, 0.1), (0.14, 0.0)], "glass_clear",
                    segs=20, loc=p, rot=(-math.pi / 2, 0, 0), parent=root)
            _ball(k, root, p, 0.09, "lamp_glow", subdiv=2)
        return
    jaw = []
    for i in range(11):
        a = math.pi * i / 10
        jaw.append(g + Vector((math.cos(a) * 0.45, 0.05 + math.sin(a) * 0.38, 0.08)))
    _sweep(k, root, jaw, [0.07] * 11, "silver_satin", [(1.0, 1.4)] * 11, None, n=10, name="dentary")
    for i in range(1, 10):
        p = jaw[i] + Vector((0, 0, 0.06))
        k.tube("fang", p, p + Vector((0, -0.04, 0.2 * (1.0 if i % 2 else 0.65))), 0.02, "silver", radius_end=0.0,
               parent=root, segs=6, bevel=False)
    for i in range(3):
        p = g + Vector((-0.22 + 0.22 * i, 0.18, 0.2))
        k.lathe("spare_lure", [(-0.13, 0.0), (-0.09, 0.09), (0.0, 0.13), (0.09, 0.09), (0.13, 0.0)], "glass_clear",
                segs=20, loc=p, rot=(-math.pi / 2, 0, 0), parent=root)
        _ball(k, root, p, 0.085, "soul_core", subdiv=2)


def _fish_bones(k, root, level):
    """Fish skeletons half in the soil: small at 6, bigger at 7 (SOP 7a)."""
    from .harpoon import _teleost
    from .trebuchet import ground_spot

    def at(r, turn):
        q = ground_spot(r, turn)
        return Vector((q.x, q.y, 0))
    if level == 6:
        for r, turn, ang, L in ((1.75, 70, 20, 0.6), (1.95, 100, 140, 0.5), (1.8, -95, -60, 0.65),
                                (2.0, -125, 200, 0.5)):
            _teleost(k, root, at(r, turn), math.radians(ang), L)
    else:
        q = at(1.85, -100)
        _teleost(k, root, q, math.atan2(q.y, q.x) + math.radians(80), 1.25, "sword", sink=0.45)
        for r, turn, ang, L in ((1.85, 80, 30, 0.85), (2.0, 115, 160, 0.75), (1.95, -135, 250, 0.7)):
            _teleost(k, root, at(r, turn), math.radians(ang), L)
