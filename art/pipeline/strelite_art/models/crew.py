"""Iron Concord crews standing on machines (siege enemies): the infantry's people,
uniform and helmet, posed still. A crewman's hands go to given points (working a
wheel, carrying a shell); a rifleman holds his rifle as the infantry do. The machine's
own movement (wheels, tracks) carries the animation; crews stand still.
"""
import math

import bpy
from mathutils import Vector

from .. import mhuman as mh
from . import infantry as inf


def _person(k, parent, loc, yaw, i, name):
    x, y, yw, h, ph, skin, shape, role = inf.SQUAD[i % len(inf.SQUAD)]
    e = k.empty(f"{name}_pos{i}", loc, parent=parent)
    e.rotation_euler = (0, 0, yaw)
    return e, h, skin, dict(shape, height=0.5 + (h - 1.78) * 2.0), role


def _ready(p):
    for pb in p.rig.pose.bones:
        if pb.name in ("torso", "hips", "chest", "head", "neck") or pb.name.startswith(
                ("foot_ik", "toe_ik", "hand_ik", "f_", "thumb")):
            pb.rotation_mode = "QUATERNION"


def crewman(k, parent, loc, yaw, i, hands=None, prop=None):
    """A crewman at loc, turned by yaw (radians) about Z from facing the parent's +Y.
    hands: {"L"/"R": (point, finger_dir, thumb_dir)} in person space (front +Y, feet at
    the origin). prop(k, person_space_empty) builds what he holds."""
    e, h, skin, shape, role = _person(k, parent, loc, yaw, i, "crew")
    p = mh.Person(k, e, f"crew{i}", h, shape, skin)
    mh.field_uniform(p)
    inf._helmet(k, p)
    if prop:
        prop(k, p.g)
    _ready(p)
    bpy.context.view_layer.update()
    if hands:
        lift = Vector((0, 0, p.rig.location.z))
        mh.close_hands(p, {sd: (p.to_arm(Vector(pt) - lift), p.to_arm(Vector(fy)), p.to_arm(Vector(fz)))
                           for sd, (pt, fy, fz) in hands.items()})
        bpy.context.view_layer.update()
    return p


def rifleman(k, parent, loc, yaw, i):
    """A soldier standing with his rifle across his body (the infantry's hold)."""
    e, h, skin, shape, role = _person(k, parent, loc, yaw, i, "rifleman")
    p, grips = inf.soldier(k, e, 100 + i, h, skin, shape, "rifle")
    r = mh.Runner(p, cycle_m=inf.MOVE_CYCLE_M)
    bpy.context.view_layer.update()
    r.stage_hands(grips)
    bpy.context.view_layer.update()
    return p


def shell_prop(k, g, s=1.0):
    """A heavy shell carried upright in front of the chest."""
    k.lathe("carried_shell", [(0.0, 0.12), (0.3, 0.12), (0.36, 0.13), (0.38, 0.12), (0.55, 0.09), (0.66, 0.03),
                              (0.68, 0.0)], "gunmetal", segs=20, loc=(0, 0.34 * s, 0.72 * s),
            rot=(math.pi / 2, 0, 0), parent=g)
    k.tube("carried_band", (0, 0.34 * s, 1.02 * s), (0, 0.34 * s, 1.07 * s), 0.132, "copper", parent=g, segs=20,
           bevel=False)
