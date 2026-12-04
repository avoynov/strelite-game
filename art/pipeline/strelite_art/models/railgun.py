"""Rail cannon (bg: „Релсотрон“): the one gun of the far future in a world of steam and
torsion. Two copper rails held apart by porcelain insulators throw an iron slug along a
straight line; the charge comes from a bank of glass capacitor jars fed by a dynamo.
Built on a turning pedestal. Front is local +Y.

Every level adds a new kind of mechanism that explains a stronger shot:
  1  the prototype: bare rails in a timber cradle, exposed cables, Leyden jars in a rack,
     a hand-cranked dynamo
  2  a closed iron housing around the rails and a capacitor cabinet; a flywheel dynamo
  3  armour, and a water jacket with cooling fins along the barrel so it can fire again
  4  a ring of glowing booster coils along the barrel (coil stages that add speed)
  5  white enamel and chrome with gold, a crown of discharge spheres over the breech
The traverse changes too: timber crib and pivot (1), iron pedestal (2), wheels on a ring
rail (3), a geared ring and handwheel (4), a ball race under a gilded ring (5).

Returns (root, turret). The base is static; the turret turns.

Firing animation: a short recoil of the barrel on its slide and back; the charge glow and
the beam are effects (render_effects.py).
"""
import math

import bpy
from mathutils import Vector

from .. import materials_photoreal as mp
from ..geo import Kit
from . import faction as fx
from .ballista import _beam, _keep_world
from .trebuchet import _ball

LEVELS = (1, 2, 3, 4, 5, 6, 7)
FRAME_M = 9.0
TARGET_Z = 1.2
SPRITE_FRAME_M = 12.5     # room for the long barrel of levels 3-5
SWEEP_M = 5.4
FOOTPRINT_M = 3.0        # 2x2 tiles of 4 m
AXIS_Z = 1.75            # line of the rails

STYLE = {
    1: dict(body="timber_raw", fit="iron_forged", rail="copper", house=None, wheel="timber_raw"),
    2: dict(body="iron_forged", fit="iron_forged", rail="copper", house="paint_enemy_worn", wheel="iron_forged"),
    3: dict(body="iron_black", fit="steel_worn", rail="copper", house="iron_black", wheel="iron_black"),
    4: dict(body="iron_black", fit="bronze_old", rail="copper", house="iron_black", wheel="bronze_old"),
    5: dict(body="enamel_white", fit="gold_trim", rail="chrome", house="enamel_white", wheel="gold_trim"),
    6: dict(body="iron_black", fit="silver", rail="chrome", house="black_gloss", wheel="silver"),
    7: dict(body="iron_black", fit="silver", rail="chrome", house="black_gloss", wheel="silver"),
}

FIRE = [-0.55, -0.4, -0.26, -0.15, -0.07, -0.02]       # barrel slide (m) per frame
FIRE_FRAMES = len(FIRE)
RELEASE_FRAME = 1
RELOAD_FROM = 2
FIRE_FPS = 16
LOOP = False
_RIG = {}


def build(style, level=1):
    k = Kit(style)
    s = STYLE[level]
    root = k.empty("railgun")
    if level >= 6:
        return _build_myth(k, root, level, s)
    _base(k, root, level, s)
    _slug_pile(k, root, level, s)
    turret = k.empty("turret", (0, 0, 0), parent=root)
    turret["node"] = "turret"
    mp.set_reference(turret)
    _mount(k, turret, level, s)
    tip = _barrel(k, turret, level, s)
    m = k.empty("muzzle", tip, parent=turret)
    m["marker"] = "muzzle"
    _power(k, turret, level, s)
    set_fire_frame(0)
    return root, turret


def ground(level):
    from ..terrain import Patch
    return Patch(r_solid=FOOTPRINT_M, r_out=FOOTPRINT_M + 0.6, r_bare=2.6, seed=97, ragged=0.5)


# -- static base ----------------------------------------------------------------------------
def _base(k, root, level, s):
    if level == 1:                                       # timber crib
        for i, z in enumerate((0.1, 0.3, 0.5)):
            for sy in (-1, 1):
                if i % 2:
                    k.box("crib", (0.24, 2.2, 0.2), (sy * 0.85, 0, z), "timber_raw", parent=root, bevel=0.01)
                else:
                    k.box("crib", (2.2, 0.24, 0.2), (0, sy * 0.85, z), "timber_raw", parent=root, bevel=0.01)
        k.box("crib_top", (1.9, 1.9, 0.08), (0, 0, 0.64), "timber_raw", parent=root, bevel=0.01)
        k.cylinder("pivot", 0.18, 0.1, (0, 0, 0.68), "iron_forged", segs=16, parent=root)
        return
    # stone plinth and an iron pedestal
    k.cylinder("plinth", 1.2, 0.35, (0, 0, 0), "concrete", segs=40, parent=root)
    k.cylinder("pedestal", 0.55, 0.38, (0, 0, 0.35), s["fit"] if level < 5 else "enamel_white", segs=32, parent=root,
               radius_top=0.48)
    for i in range(16):
        a = 2 * math.pi * i / 16
        k.cylinder("bolt", 0.035, 0.04, (0.95 * math.cos(a), 0.95 * math.sin(a), 0.35), "steel_worn", segs=8,
                   parent=root, bevel=False)
    if level >= 3:                                       # ring rail
        k.torus("ring_rail", 1.55, 0.04, (0, 0, 0.06), "steel_worn", parent=root, segs=72, tube_segs=6)
        for i in range(20):
            a = 2 * math.pi * i / 20
            d = Vector((math.cos(a), math.sin(a), 0))
            k.box("sleeper", (0.34, 0.1, 0.05), d * 1.55 + Vector((0, 0, 0.025)), "timber_oak", rot=(0, 0, a),
                  parent=root, bevel=0.004)
    if level >= 4:                                       # geared ring
        m = s["fit"]
        k.cylinder("traverse_ring", 0.62, 0.06, (0, 0, 0.66), m, segs=48, parent=root)
        for i in range(40):
            a = 2 * math.pi * i / 40
            d = Vector((math.cos(a), math.sin(a), 0))
            k.box("tooth", (0.05, 0.03, 0.06), d * 0.64 + Vector((0, 0, 0.69)), m, rot=(0, 0, a), parent=root,
                  bevel=False)
    if level >= 5:
        for i in range(20):
            a = 2 * math.pi * i / 20
            _ball(k, root, (0.4 * math.cos(a), 0.4 * math.sin(a), 0.78), 0.05, "chrome", subdiv=2)


def _slug_pile(k, root, level, s):
    """Spare slugs on the ground: iron bolts in a box, brighter with each level."""
    from .trebuchet import ground_spot
    c = ground_spot(2.6, -40)
    rot = Vector((c.x, c.y, 0)).to_track_quat("Y", "Z").to_euler()
    g = k.empty("slug_box", c, parent=root)
    g.rotation_euler = (0, 0, rot.z + math.pi / 2)
    box = "timber_raw" if level == 1 else ("paint_enemy_worn" if level < 5 else "enamel_white")
    k.box("box_floor", (0.5, 0.8, 0.04), (0, 0, 0.02), box, parent=g, bevel=0.004)
    for sx in (-1, 1):
        k.box("box_side", (0.03, 0.8, 0.18), (sx * 0.25, 0, 0.1), box, parent=g, bevel=0.003)
        k.box("box_end", (0.5, 0.03, 0.18), (0, sx * 0.4, 0.1), box, parent=g, bevel=0.003)
    slug = ("iron_forged", "iron_forged", "steel_worn", "copper", "gold_trim")[level - 1]
    for i in range(6):
        x = -0.15 + (i % 3) * 0.15
        z = 0.1 + (i // 3) * 0.1
        k.tube("slug", (x, -0.3, z), (x, 0.3, z), 0.05, slug, parent=g, segs=12)
        if level >= 3:
            k.torus("slug_band", 0.052, 0.012, (x, 0.0, z), "copper" if level < 5 else "chrome",
                    rot=(math.pi / 2, 0, 0), parent=g, segs=12, tube_segs=4)


# -- turret ---------------------------------------------------------------------------------
def _mount(k, t, level, s):
    B = s["body"]
    z0 = 0.7 if level == 1 else 0.74
    k.cylinder("turntable", 0.95, 0.12, (0, 0, z0), B if level > 1 else "timber_raw", segs=40, parent=t)
    for sx in (-1, 1):                                   # trunnion cheeks
        k.prism("cheek", [(-0.7, z0 + 0.1), (0.5, z0 + 0.1), (0.25, AXIS_Z + 0.25), (-0.45, AXIS_Z + 0.25)], 0.12,
                B if level > 1 else "timber_raw", y=-sx * 0.42, parent=t).rotation_euler = (0, 0, math.pi / 2)
    if level == 2:
        for sy in (-1, 1):
            k.tube("traverse_bar", (0.9, sy * 0.4, z0 + 0.1), (1.4, sy * 0.55, z0 + 0.2), 0.03, "steel_worn",
                   parent=t, segs=8, bevel=False)
    if level >= 3:                                       # wheels on the ring rail
        for a in (45, 135, 225, 315):
            d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
            c = d * 1.55 + Vector((0, 0, 0.17))
            tang = Vector((-d.y, d.x, 0))
            k.cylinder("rail_wheel", 0.13, 0.1, c - tang * 0.05, s["wheel"], segs=16,
                       rot=tang.to_track_quat("Z", "Y").to_euler(), parent=t)
            _beam(k, t, "wheel_arm", d * 0.85 + Vector((0, 0, z0)), c + Vector((0, 0, 0.08)), (0.1, 0.1), s["body"])
    if level >= 4:                                       # traverse handwheel on the geared ring
        c = Vector((-0.75, -0.55, z0 - 0.05))
        k.cylinder("pinion", 0.08, 0.08, c, s["fit"], segs=10, parent=t)
        k.tube("pinion_shaft", c, c + Vector((0, 0, 0.75)), 0.025, s["fit"], parent=t, segs=8, bevel=False)
        hw = c + Vector((0, 0, 0.78))
        k.torus("handwheel", 0.2, 0.022, hw, s["fit"], parent=t, segs=24, tube_segs=5)
        for i in range(4):
            a = i * math.pi / 2
            k.beam("hw_spoke", hw, hw + Vector((math.cos(a), math.sin(a), 0)) * 0.19, (0.02, 0.02), s["fit"], parent=t,
                   bevel=False)


def _barrel(k, t, level, s):
    """The rails (on a recoil slide) and whatever wraps them; returns the muzzle."""
    slide = k.empty("slide", (0, 0, 0), parent=t)
    y0, y1 = -1.6, (5.2 if level >= 3 else 3.4)       # levels 3-5: long barrel, coils stand apart (user 2026-11-22)
    z = AXIS_Z
    parts = []
    for sx in (-1, 1):                                   # the two rails
        parts.append(k.box("rail", (0.08, y1 - y0, 0.22), (sx * 0.1, (y0 + y1) / 2, z), s["rail"], parent=t,
                           bevel=0.006))
    n = 10 if level >= 3 else 7
    for i in range(n):                                   # porcelain insulators holding them apart
        y = y0 + 0.3 + i * (y1 - y0 - 0.5) / (n - 1)
        parts.append(k.box("clamp", (0.42, 0.1, 0.4), (0, y, z), s["fit"], parent=t, bevel=0.01))
        for sx in (-1, 1):
            parts.append(k.cylinder("insulator", 0.06, 0.16, (sx * 0.23, y, z + 0.1), "porcelain", segs=12,
                                    parent=t))
            for j in range(3):
                parts.append(k.cylinder("insulator_skirt", 0.075, 0.02, (sx * 0.23, y, z + 0.13 + j * 0.04),
                                        "porcelain", segs=12, parent=t, bevel=False))
    if s["house"]:                                       # closed housing (2+): an upper and lower shell
        for zz in (z + 0.24, z - 0.24):
            parts.append(k.box("housing", (0.5, y1 - y0 - 0.6, 0.08), (0, (y0 + y1) / 2 - 0.2, zz), s["house"],
                               parent=t, bevel=0.02))
        for sx in (-1, 1):
            parts.append(k.box("housing_side", (0.06, y1 - y0 - 0.6, 0.42), (sx * 0.26, (y0 + y1) / 2 - 0.2, z),
                               s["house"], parent=t, bevel=0.01))
            if level >= 2:
                fx.rivets(k, t, (sx * 0.29, y0 + 0.2, z + 0.15), (sx * 0.29, y1 - 0.8, z + 0.15), 12, (sx, 0, 0), r=0.025)
    if level >= 3:                                       # water jacket and cooling fins
        parts.append(k.tube("water_jacket", (0, y0 + 0.6, z + 0.42), (0, y1 - 1.2, z + 0.42), 0.12, s["fit"],
                            parent=t, segs=16))
        for i in range(14):
            y = y0 + 0.8 + i * 0.22
            parts.append(k.box("fin", (0.62, 0.025, 0.5), (0, y, z + 0.05), s["fit"] if level < 5 else "chrome",
                               parent=t, bevel=False))
    if level >= 4:                                       # booster coils
        for i in range(5):
            y = y1 - 2.55 + i * 0.6
            parts.append(k.torus("coil", 0.38, 0.08, (0, y, z), "copper", rot=(math.pi / 2, 0, 0), parent=t, segs=28,
                                 tube_segs=8))
            parts.append(k.torus("coil_glow", 0.38, 0.045, (0, y + 0.09, z), "arc_glow", rot=(math.pi / 2, 0, 0),
                                 parent=t, segs=28, tube_segs=6))
    if level >= 3:                                       # automatic sight: an angular armoured head, opaque
        ys, zs, G = -1.15, z + 0.72, 1.7                 # G: head scale, big enough to read at game zoom
        hm = s["house"]
        parts.append(k.cylinder("sight_post", 0.1, 0.4, (0, ys, zs - 0.36), s["fit"], segs=12, parent=t))
        parts.append(k.cylinder("sight_ring", 0.16, 0.05, (0, ys, zs - 0.02), s["fit"], segs=20, parent=t))
        prof = [(-0.42, 0.0), (0.28, 0.0), (0.46, 0.1), (0.34, 0.27), (-0.26, 0.3), (-0.44, 0.16)]
        parts.append(k.plate("sight_head", [(ys + a * G, zs + b * G) for a, b in prof], 0.36 * G, 0.0, hm, parent=t))
        for sx in (-1, 1):                               # sloped side cheeks make the head read as faceted
            cheek = [(-0.3, 0.03), (0.22, 0.03), (0.3, 0.12), (0.2, 0.24), (-0.22, 0.25), (-0.34, 0.14)]
            parts.append(k.plate("sight_cheek", [(ys + a * G, zs + b * G) for a, b in cheek], 0.06, sx * 0.21 * G, hm,
                                 parent=t))
        face = [(0.29, 0.03), (0.45, 0.1), (0.35, 0.25), (0.3, 0.24), (0.39, 0.11), (0.27, 0.06)]
        parts.append(k.plate("sight_face", [(ys + a * G, zs + b * G) for a, b in face], 0.26 * G, 0.0, "gunmetal",
                             parent=t))
        parts.append(k.box("sight_brow", (0.4 * G, 0.08, 0.05), (0, ys + 0.3 * G, zs + 0.29 * G), s["fit"], parent=t,
                           bevel=0.005))
        parts.append(k.hose("sight_cable", [(0.12, ys - 0.35, zs + 0.05), (0.2, ys - 0.6, z + 0.35),
                                            (0.2, y0 + 0.1, z + 0.28)], 0.02, "rubber", parent=t))
    # breech block with the cable terminals
    parts.append(k.box("breech", (0.6, 0.55, 0.6), (0, y0 - 0.15, z), s["body"] if level > 1 else "iron_forged",
                       parent=t, bevel=0.03))
    for sx in (-1, 1):
        parts.append(k.cylinder("terminal", 0.06, 0.18, (sx * 0.2, y0 - 0.25, z + 0.3), "copper", segs=12,
                                parent=t))
    parts.append(k.box("muzzle_cap", (0.42, 0.12, 0.42), (0, y1 + 0.02, z), s["fit"], parent=t, bevel=0.02))
    if level == 5:                                       # discharge spheres over the breech
        for x in (-0.25, 0.25):
            parts.append(k.tube("sphere_post", (x, y0 - 0.1, z + 0.3), (x, y0 - 0.1, z + 0.75), 0.025, "gold_trim",
                                parent=t, segs=8, bevel=False))
            parts.append(_ball(k, t, (x, y0 - 0.1, z + 0.85), 0.11, "chrome", subdiv=3))
        parts.append(k.torus("crown", 0.3, 0.02, (0, y0 - 0.1, z + 0.62), "gold_trim", parent=t, segs=24,
                             tube_segs=5))
    for o in parts:
        if o is not None and o.parent is t:
            _keep_world(o, slide)
    # the slide's bed on the cheeks (static)
    k.box("cradle", (0.7, 2.4, 0.12), (0, -0.2, z - 0.36), s["body"] if level > 1 else "timber_raw", parent=t,
          bevel=0.01)
    _RIG["slide"] = slide
    return Vector((0, y1 + 0.1, z))


def _power(k, t, level, s):
    """Capacitors and the dynamo at the back, cabled to the breech."""
    B = s["body"]
    yb = -2.2
    if level == 1:                                       # Leyden jars in a rack, hand dynamo
        for i in range(6):
            p = Vector((-0.55 + (i % 3) * 0.32, yb + 0.05 - (i // 3) * 0.32, 0.82))
            k.cylinder("jar", 0.12, 0.38, p, "glass", segs=16, parent=t)
            k.cylinder("jar_foil", 0.122, 0.2, p, "copper", segs=16, parent=t, bevel=False)
            k.tube("jar_rod", p + Vector((0, 0, 0.38)), p + Vector((0, 0, 0.55)), 0.012, "brass", parent=t, segs=6,
                   bevel=False)
            _ball(k, t, p + Vector((0, 0, 0.57)), 0.03, "brass", subdiv=1)
        k.box("jar_rack", (1.1, 0.75, 0.06), (-0.23, yb - 0.11, 0.79), "timber_raw", parent=t, bevel=0.005)
        d = Vector((0.6, yb, 0.95))
        k.cylinder("dynamo", 0.2, 0.4, d - Vector((0.2, 0, 0)), "iron_forged", segs=20, rot=(0, math.pi / 2, 0),
                   parent=t)
        k.beam("dynamo_crank", d + Vector((0.22, 0, 0)), d + Vector((0.22, -0.1, 0.3)), (0.04, 0.04), "iron_forged",
               parent=t, bevel=False)
        k.tube("crank_handle", d + Vector((0.22, -0.1, 0.3)), d + Vector((0.4, -0.1, 0.3)), 0.025, "wood", parent=t,
               segs=6, bevel=False)
        for x in (-0.3, 0.3):
            k.hose("cable", [(x, yb + 0.1, 1.3), (x, yb + 0.5, 1.6), (x * 0.6, -1.85, AXIS_Z + 0.4)], 0.025, "rubber",
                   parent=t)
        return
    # capacitor cabinet
    cab = s["house"]
    k.box("cabinet", (1.4, 0.8, 1.0), (-0.1, yb, 1.3), cab, parent=t, bevel=0.03)
    for i in range(4):
        k.cylinder("cap_core", 0.07, 0.04, (-0.6 + i * 0.33, yb - 0.41, 1.45), "arc_glow" if level >= 4 else "glass",
                   segs=14, rot=(math.pi / 2, 0, 0), parent=t, bevel=False)
    fx.gauge(k, t, (0.35, yb - 0.41, 1.1), (0, -1, 0), r=0.08)
    fx.gauge(k, t, (0.1, yb - 0.41, 1.1), (0, -1, 0), r=0.06)
    for x in (-0.4, 0.2):
        k.hose("cable", [(x, yb + 0.35, 1.75), (x, yb + 0.7, 1.95), (x * 0.5, -1.85, AXIS_Z + 0.4)], 0.035, "rubber",
               parent=t)
    # flywheel dynamo beside it
    d = Vector((0.85, yb + 0.1, 1.2))
    k.cylinder("dynamo", 0.24, 0.5, d - Vector((0.25, 0, 0)), s["fit"], segs=24, rot=(0, math.pi / 2, 0), parent=t)
    for j in range(5):
        k.torus("dynamo_winding", 0.245, 0.015, d + Vector((-0.2 + j * 0.1, 0, 0)), "copper",
                rot=(0, math.pi / 2, 0), parent=t, segs=24, tube_segs=4)
    fw = d + Vector((0.32, 0, 0))
    k.torus("flywheel", 0.42, 0.05, fw, s["wheel"], rot=(0, math.pi / 2, 0), parent=t, segs=32, tube_segs=6)
    for i in range(6):
        a = 2 * math.pi * i / 6
        k.beam("fw_spoke", fw, fw + Vector((0, math.cos(a), math.sin(a))) * 0.4, (0.03, 0.04), s["wheel"], parent=t,
               bevel=False)
    k.box("dynamo_base", (0.6, 0.5, 0.35), (0.85, yb + 0.1, 0.9), B, parent=t, bevel=0.02)


def key_fire_animation(scene):
    prefs = bpy.context.preferences.edit
    old = prefs.keyframe_new_interpolation_type
    prefs.keyframe_new_interpolation_type = "LINEAR"
    for f in range(FIRE_FRAMES + 1):
        set_fire_frame(f)
        _RIG["slide"].keyframe_insert("location", frame=f)
    prefs.keyframe_new_interpolation_type = old
    scene.frame_set(0)


def set_fire_frame(f, scene=None):
    if scene is not None and _RIG["slide"].animation_data is not None:
        scene.frame_set(f)
    else:
        _RIG["slide"].location = (0, 0.0 if f == 0 else FIRE[f - 1], 0)
    bpy.context.view_layer.update()


# == levels 6-7 (SOP 7a): the electric eel with a little of the zmey ================================
# 6  the L5 gun in black and silver on a jet plinth 0.4 m higher, rimmed with silver scales. A silver
#    electric eel coils three times round the barrel (its coils ride the recoil slide); its broad head
#    lies over the muzzle, jaws round it, with the zmey's traits: two small swept horns, a short mane,
#    pectoral fins spread like small wings. New: a revolving drum of slugs beside the breech, feeding it
#    through a chute (faster fire). Ammo on coiled-eel posts; half-buried small eel skeletons.
# 7  the giant eel as bone, bigger: a column of real vertebrae (centrum, neural and haemal spines, fine
#    ribs) wound round the barrel with a soul thread glowing inside the coils, a horned zmey skull with
#    toothed jaws round the muzzle, the fin bones spread like wings. New: the condenser of electric cells,
#    three glass columns of stacked electrocytes glowing with souls, copper pipes to the breech. Plinth
#    rimmed by a ring of vertebrae; ammo in a cradle of jawbones; bigger eel skeletons in the soil.
from . import _mythc as M                                          # noqa: E402

LIFT = {6: 0.4, 7: 0.8}


def _build_myth(k, root, level, s):
    dz = LIFT[level]
    _base_myth(k, root, level, dz)
    _ammo_myth(k, root, level)
    _skeletons_myth(k, root, level)
    turret = k.empty("turret", (0, 0, 0), parent=root)
    turret["node"] = "turret"
    mp.set_reference(turret)
    lift = k.empty("lift", (0, 0, dz), parent=turret)
    z0 = 0.74
    k.cylinder("turntable", 0.95, 0.12, (0, 0, z0), M.JET, segs=40, parent=lift)
    for sx in (-1, 1):                                   # trunnion cheeks
        k.prism("cheek", [(-0.7, z0 + 0.1), (0.5, z0 + 0.1), (0.25, AXIS_Z + 0.25), (-0.45, AXIS_Z + 0.25)], 0.12,
                s["body"], y=-sx * 0.42, parent=lift).rotation_euler = (0, 0, math.pi / 2)
    tip = _barrel(k, lift, 5, s)
    slide = _RIG["slide"]
    if level == 6:
        _eel_vi(k, lift, slide)
    else:
        _eel_vii(k, lift, slide)
    _slug_drum(k, lift, slide)
    if level == 6:
        _power(k, lift, 5, s)
    else:
        _electrocytes(k, lift)
    if level == 7:                                   # VII shines more than VI: a platinum skeleton, obsidian iron
        M.remap(k, lift, {"silver_satin": "c_platinum", "iron_black": "obsidian"})
    m = k.empty("muzzle", tip, parent=lift)
    m["marker"] = "muzzle"
    set_fire_frame(0)
    return root, turret


def _base_myth(k, root, level, dz):
    k.cylinder("plinth", 1.2, 0.35 + dz, (0, 0, 0), M.JET, segs=40, parent=root)
    k.cylinder("pedestal", 0.55, 0.38, (0, 0, 0.35 + dz), M.JET, segs=32, parent=root, radius_top=0.48)
    gild = M.SIL if level == 6 else "gold_trim"      # VI's stand kept at VII (user 2026-12-01), gilded
    k.torus("plinth_band", 1.21, 0.035, (0, 0, 0.12), gild, parent=root, segs=64, tube_segs=6)
    if True:
        M.scale_ring(k, root, 1.16, 0.33 + dz, n=24, w=0.3, mat=gild)
        for i in range(6):                               # thorned bosses round the plinth
            a = 2 * math.pi * (i + 0.5) / 6
            d = Vector((math.cos(a), math.sin(a), 0))
            M.thorn_boss(k, root, d * 1.2 + Vector((0, 0, (0.35 + dz) * 0.55)), d, r=0.14, thorns=9,
                         mat=M.SIL if level == 6 else "c_platinum")
    else:
        for i in range(20):                              # a ring of vertebrae carries the deck
            a = 2 * math.pi * i / 20
            d = Vector((math.cos(a), math.sin(a), 0))
            tg = Vector((-d.y, d.x, 0))
            c = d * 1.18 + Vector((0, 0, 0.35 + dz - 0.02))
            k.cylinder("centrum", 0.12, 0.3, c - tg * 0.15, M.BONE, segs=14,
                       rot=tg.to_track_quat("Z", "Y").to_euler(), parent=root)
            k.tube("neural_spine", c + Vector((0, 0, 0.08)), c + d * 0.1 + Vector((0, 0, 0.3)), 0.035, M.BONE,
                   radius_end=0.015, parent=root, segs=6)
            k.tube("rib", c + d * 0.05, c + d * 0.16 + Vector((0, 0, -(0.35 + dz) * 0.8)), 0.03, M.BONE,
                   radius_end=0.012, parent=root, segs=6)


# -- the eel ---------------------------------------------------------------------------------------------
def _helix(y0, y1, R, turns, n, a0=-math.pi / 2):
    """Points of a helix round the barrel axis, ending on top at y1."""
    pts = []
    total = turns * 2 * math.pi
    for i in range(n + 1):
        t = i / n
        a = math.pi / 2 - total * (1 - t)
        pts.append(Vector((R * math.cos(a), y0 + (y1 - y0) * t, AXIS_Z + R * math.sin(a))))
    return pts


def _to_slide(objs, slide):
    for o in objs:
        _keep_world(o, slide)


def _wing_fin(k, parent, root, tip, back, mat, rays=5, name="fin"):
    """A spread pectoral fin like a small wing: membrane fan between rays."""
    root, tip, back = Vector(root), Vector(tip), Vector(back)
    edge = [tip + (back - tip) * (i / (rays - 1)) for i in range(rays)]
    v = [tuple(root)] + [tuple(p) for p in edge]
    f = [(0, i, i + 1) for i in range(1, rays)]
    mem = M._closed(k, name + "_membrane", v, f, "silver_satin", parent, bevel=False)
    out = [mem]
    for p in edge:
        out.append(k.tube(name + "_ray", root, p, 0.018, mat, radius_end=0.006, parent=parent, segs=6, bevel=False))
    return out


def _eel_vi(k, t, slide):
    y0, y1, R = -0.55, 4.55, 0.64
    pts = _helix(y0, y1, R, 3.0, 72)
    rad = [0.04 + 0.12 * min(1.0, (i / 72) * 2.2) ** 0.7 for i in range(len(pts))]
    head = [Vector((0, 4.78, AXIS_Z + 0.58)), Vector((0, 5.08, AXIS_Z + 0.46)), Vector((0, 5.34, AXIS_Z + 0.34)),
            Vector((0, 5.52, AXIS_Z + 0.27))]
    body = pts + head
    rad = rad + [0.22, 0.23, 0.19, 0.08]
    flats = [(1.0, 1.0)] * len(pts) + [(1.25, 0.8), (1.35, 0.7), (1.3, 0.6), (1.1, 0.5)]   # a broad, flat head
    objs = [M._sweep(k, t, body, rad, M.SIL, flats=flats, n=14, name="eel")]
    objs.append(M._sweep(k, t, [Vector((0, 4.85, AXIS_Z - 0.28)), Vector((0, 5.15, AXIS_Z - 0.3)),
                                Vector((0, 5.42, AXIS_Z - 0.26))], [0.1, 0.09, 0.04], M.SIL,
                         flats=[(1.3, 0.55)] * 3, n=12, name="lower_jaw"))
    for sx in (-1, 1):
        objs.append(_ball(k, t, (sx * 0.22, 5.1, AXIS_Z + 0.55), 0.05, "black_gloss", subdiv=2))
        objs.append(M._sweep(k, t, [Vector((sx * 0.1, 4.85, AXIS_Z + 0.68)), Vector((sx * 0.17, 4.6, AXIS_Z + 0.86)),
                                    Vector((sx * 0.2, 4.4, AXIS_Z + 0.92))], [0.04, 0.025, 0.006], M.SIL, n=8,
                             name="horn"))
        objs += _wing_fin(k, t, (sx * 0.18, 4.55, AXIS_Z + 0.5), (sx * 1.05, 4.05, AXIS_Z + 1.1),
                          (sx * 0.8, 3.65, AXIS_Z + 0.3), M.SIL, rays=6, name="pectoral")
    for i in range(9):                                       # a short mane down the neck
        p = Vector((0, 4.7 - i * 0.14, AXIS_Z + 0.68 - i * 0.012))
        objs.append(k.tube("mane", p, p + Vector((0, -0.18, 0.2 - i * 0.012)), 0.018, M.SIL, radius_end=0.004,
                           parent=t, segs=5, bevel=False))
    _to_slide(objs, slide)


def _vertebra(k, t, p, d, r, out):
    """One eel vertebra on the column at p along d: amphicoelous centrum, neural spine outward, fine ribs."""
    objs = [k.cylinder("centrum", r, r * 1.5, p - d * r * 0.75, M.BONE, segs=10,
                       rot=d.to_track_quat("Z", "Y").to_euler(), parent=t, bevel=False)]
    objs.append(k.tube("neural_spine", p, p + out * r * 2.6 - d * r * 0.8, r * 0.28, M.BONE, radius_end=r * 0.08,
                       parent=t, segs=5, bevel=False))
    side = d.cross(out).normalized()
    for sg in (-1, 1):
        objs.append(k.tube("rib", p, p - out * r * 1.4 + side * sg * r * 1.9 - d * r * 0.6, r * 0.14,
                           M.BONE, radius_end=r * 0.05, parent=t, segs=4, bevel=False))
    return objs


def _orbit(k, t, skull, c, n, r=0.1):
    """A real empty eye socket: a boolean hollow in the skull, dark inside, ringed by the orbital rim."""
    cut = _ball(k, skull, c - n * r * 0.2, r, "stone_black", subdiv=3)
    cut.name = "orbit_cut"
    cut.rotation_euler = n.to_track_quat("Z", "Y").to_euler()
    cut.scale = (1.3, 1.0, 0.95)
    cut.hide_render = True
    cut.display_type = "WIRE"
    m = skull.modifiers.new("orbit", "BOOLEAN")
    m.operation = "DIFFERENCE"
    m.object = cut
    m.solver = "EXACT"
    try:
        m.material_mode = "TRANSFER"
    except AttributeError:
        pass
    e = k.empty("orbit_rim", c + n * 0.01, parent=skull)
    e.rotation_euler = n.to_track_quat("Z", "Y").to_euler()
    # the supraorbital ridge: heavy over the socket, thinning to a fine rim below (not a ring)
    up = [(r * 1.3 * math.cos(a), r * 1.02 * math.sin(a), 0.012 * math.sin(a))
          for a in [math.radians(-25 + 230 * i / 16) for i in range(17)]]
    k.hose("brow_ridge", up, 0.03, M.BONE, parent=e)
    lo = [(r * 1.25 * math.cos(a), r * 0.95 * math.sin(a), -0.01) for a in [math.radians(200 + 145 * i / 10)
                                                                           for i in range(11)]]
    k.hose("orbit_floor", lo, 0.014, M.BONE, parent=e)


def _eel_vii(k, t, slide):
    y0, y1, R = -0.5, 4.35, 0.76
    pts = _helix(y0, y1, R, 3.0, 130)
    objs = []
    for i in range(1, len(pts) - 1):
        p = pts[i]
        d = (pts[i + 1] - pts[i - 1]).normalized()
        out = Vector((p.x, 0, p.z - AXIS_Z)).normalized()
        r = 0.05 + 0.085 * min(1.0, (i / 130) * 2.0) ** 0.7
        objs += _vertebra(k, t, p, d, r, out)
    objs.append(k.hose("soul_thread", [tuple(p) for p in pts[::3]], 0.045, "soul_core", parent=t))
    # the horned zmey skull round the muzzle
    sk = [Vector((0, 4.45, AXIS_Z + 0.62)), Vector((0, 4.75, AXIS_Z + 0.6)), Vector((0, 5.05, AXIS_Z + 0.46)),
          Vector((0, 5.35, AXIS_Z + 0.34)), Vector((0, 5.6, AXIS_Z + 0.27))]
    skull = M._sweep(k, t, sk, [0.26, 0.27, 0.2, 0.14, 0.06], M.BONE, flats=[(1.2, 0.85)] * 5, n=14, name="skull")
    objs.append(skull)
    for sx in (-1, 1):                                   # empty orbits cut into the skull, a bony rim round each
        _orbit(k, t, skull, Vector((sx * 0.25, 4.82, AXIS_Z + 0.66)), Vector((sx * 0.85, 0.3, 0.45)).normalized())
    objs.append(M._sweep(k, t, [Vector((0, 4.6, AXIS_Z - 0.3)), Vector((0, 5.05, AXIS_Z - 0.34)),
                                Vector((0, 5.55, AXIS_Z - 0.28))], [0.11, 0.1, 0.04], M.BONE, flats=[(1.4, 0.5)] * 3,
                         n=12, name="lower_jaw"))
    for sx in (-1, 1):
        objs.append(M._sweep(k, t, [Vector((sx * 0.14, 4.6, AXIS_Z + 0.8)), Vector((sx * 0.3, 4.25, AXIS_Z + 1.12)),
                                    Vector((sx * 0.36, 3.85, AXIS_Z + 1.22)), Vector((sx * 0.33, 3.55, AXIS_Z + 1.15))],
                             [0.075, 0.055, 0.03, 0.006], "gold_trim", n=10, name="horn"))
        for j in range(6):                               # teeth on both jaws
            y = 4.9 + j * 0.11
            objs.append(k.tube("tooth", (sx * 0.15, y, AXIS_Z + 0.2), (sx * 0.15, y + 0.02, AXIS_Z + 0.02), 0.022,
                               "c_platinum", radius_end=0.003, parent=t, segs=5, bevel=False))
            objs.append(k.tube("tooth", (sx * 0.15, y, AXIS_Z - 0.22), (sx * 0.15, y + 0.02, AXIS_Z - 0.06), 0.02,
                               "c_platinum", radius_end=0.003, parent=t, segs=5, bevel=False))
        b = Vector((sx * 0.2, 4.35, AXIS_Z + 0.45))      # pectoral girdle and the fin rays, spread like wings
        for f in range(6):
            q = b + Vector((sx * (0.75 + 0.08 * f), -0.25 - 0.17 * f, 0.55 - 0.16 * f))
            objs.append(k.tube("fin_ray", b, q, 0.026, M.BONE, radius_end=0.008, parent=t, segs=5, bevel=False))
    _to_slide(objs, slide)


def _slug_drum(k, t, slide):
    """A revolving drum of slugs beside the breech, a chute into it (faster fire)."""
    c = Vector((0.72, -1.55, AXIS_Z - 0.05))
    objs = [k.tube("slug_drum", c - Vector((0, 0.32, 0)), c + Vector((0, 0.32, 0)), 0.36, "iron_black", segs=24)]
    for dy in (-0.33, 0.33):
        objs.append(k.tube("drum_plate", c + Vector((0, dy - 0.025, 0)), c + Vector((0, dy + 0.025, 0)), 0.4, M.SIL,
                           segs=24))
    for i in range(8):
        a = 2 * math.pi * i / 8
        q = c + Vector((0.24 * math.cos(a), 0, 0.24 * math.sin(a)))
        objs.append(k.tube("slug_end", q + Vector((0, 0.3, 0)), q + Vector((0, 0.42, 0)), 0.055, "chrome", segs=10))
    for i in range(16):                                  # ratchet teeth on the back plate
        a = 2 * math.pi * i / 16
        objs.append(k.box("ratchet_tooth", (0.05, 0.04, 0.05), c + Vector((0.4 * math.cos(a), -0.37, 0.4 * math.sin(a))),
                          M.SIL, rot=(0, a, 0), bevel=False))
    objs.append(k.box("chute", (0.42, 0.3, 0.18), c + Vector((-0.38, 0.1, 0.0)), "iron_black", bevel=0.01))
    for o in objs:
        o.parent = t
    _to_slide(objs, slide)


def _electrocytes(k, t):
    """Condenser of eel-like electric cells: glass columns of stacked electrocytes glowing with souls."""
    for x in (-0.55, 0.0, 0.55):
        c = Vector((x, -2.35 - 0.12 * (x != 0), 0.86))
        k.cylinder("cell_foot", 0.3, 0.12, c, "obsidian", segs=20, parent=t)
        k.cylinder("cell_glass", 0.24, 1.55, c + Vector((0, 0, 0.12)), "glass_clear", segs=20, parent=t, bevel=False)
        for j in range(12):
            z = 0.2 + j * 0.115
            k.cylinder("electrocyte", 0.18, 0.05, c + Vector((0, 0, z)), "soul_core" if j % 2 == 0 else "copper",
                       segs=18, parent=t, bevel=False)
        k.cylinder("cell_cap", 0.28, 0.1, c + Vector((0, 0, 1.67)), "gold_trim", segs=20, parent=t)
        top = c + Vector((0, 0, 1.77))
        k.hose("cell_pipe", [top, top + Vector((0, 0.4, 0.3)), Vector((x * 0.35, -1.85, AXIS_Z + 0.32))], 0.035,
               "copper", parent=t)
    k.box("cell_bench", (1.75, 0.75, 0.14), (0, -2.42, 0.8), "obsidian", parent=t, bevel=0.02)


# -- ammo and the ground ---------------------------------------------------------------------------------
def _ammo_myth(k, root, level):
    from .trebuchet import ground_spot
    c = ground_spot(2.6, -40)
    g = k.empty("slug_rack", (c.x, c.y, 0), parent=root)
    g.rotation_euler = (0, 0, math.atan2(c.y, c.x) + math.pi / 2)
    slug = "chrome" if level == 6 else "silver"
    if level == 6:
        k.box("rack_base", (0.6, 0.9, 0.16), (0, 0, 0.08), M.JET, parent=g, bevel=0.015)
        for sy in (-1, 1):                               # posts: silver eels coiled up a rod
            k.tube("rack_rod", (0, sy * 0.36, 0.16), (0, sy * 0.36, 0.55), 0.02, M.SIL, parent=g, segs=6)
            pts = [(0.07 * math.cos(a), sy * 0.36 + 0.07 * math.sin(a), 0.18 + 0.36 * a / (5 * math.pi))
                   for a in [i * math.pi / 6 for i in range(31)]]
            M._sweep(k, g, [Vector(p) for p in pts], [0.02 + 0.015 * math.sin(math.pi * i / 30) for i in range(31)],
                     M.SIL, n=8, name="eel_post")
        for i in range(5):
            x = -0.2 + 0.1 * i
            k.tube("slug", (x, -0.3, 0.24), (x, 0.3, 0.24), 0.045, slug, parent=g, segs=12)
        return
    for sx in (-1, 1):                                   # 7: a cradle of two jawbones
        M.bone_limb(k, g, [(sx * 0.3, -0.45, 0.03), (sx * 0.34, 0.0, 0.25), (sx * 0.3, 0.42, 0.45)], 0.07, 0.04,
                    name="jaw_cradle")
    for i in range(4):
        x = -0.18 + 0.12 * i
        k.tube("slug", (x, -0.3, 0.3 + 0.03 * i), (x, 0.3, 0.3 + 0.03 * i), 0.045, slug, parent=g, segs=12)


def _eel_bones(k, root, c, ang, L):
    """An eel's skeleton half sunk in the soil: a long sinuous column of small vertebrae with fine ribs,
    the skull and its jaws."""
    c = Vector(c)
    d = Vector((math.cos(ang), math.sin(ang), 0))
    n = Vector((-d.y, d.x, 0))
    pts = [c + d * L * (s - 0.5) + n * 0.09 * L * math.sin(s * 9) + Vector((0, 0, 0.01 * L - 0.03 * L * s))
           for s in [i / 40 for i in range(41)]]
    r = 0.012 * L
    for i in range(1, 40):
        p = pts[i]
        dd = (pts[i + 1] - pts[i - 1]).normalized()
        k.cylinder("centrum", r, r * 1.6, p - dd * r * 0.8, M.BONE, segs=8, rot=dd.to_track_quat("Z", "Y").to_euler(),
                   parent=root, bevel=False)
        side = dd.cross(Vector((0, 0, 1))).normalized()
        for sg in (-1, 1):
            k.tube("rib", p, p + side * sg * r * 3.0 - dd * r, r * 0.2, M.BONE, radius_end=r * 0.06, parent=root,
                   segs=4, bevel=False)
    h = pts[0]
    M._sweep(k, root, [h, h - d * 0.06 * L, h - d * 0.12 * L], [0.03 * L, 0.028 * L, 0.012 * L], M.BONE,
             flats=[(1.3, 0.6)] * 3, n=10, name="eel_skull")
    for f in (0.55, 0.85):
        M._mound(k, root, c + d * L * (f - 0.5), 0.1 * L, 0.025 * L)


def _skeletons_myth(k, root, level):
    from .trebuchet import ground_spot
    def at(r, turn):
        q = ground_spot(r, turn)
        return Vector((q.x, q.y, 0))
    spots = ((2.25, 40, 0.5), (2.5, 110, 2.0), (2.3, -100, -0.6), (2.6, 165, 1.2), (2.4, -150, 2.8))
    for (r, turn, ang), L in zip(spots, (1.3, 1.1, 1.4, 1.0, 1.2) if level == 6 else (2.6, 2.2, 2.8, 2.0, 2.4)):
        _eel_bones(k, root, at(r if level == 6 else r + 0.3, turn), ang, L)
