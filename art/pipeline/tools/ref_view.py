"""Render a model from any camera angle, to compare it one to one with a reference
picture (Gemini concept sheets): orthographic, transparent background, game lighting.

  python3 tools/ref_view.py --model armorcar --az 90 --el 5 --frame-m 7 --target-z 1.2 \
      --ppm 120 --out /tmp/ref/armorcar_left.png

--az: where the camera stands, degrees round the model from its front (+Y), counter-
clockwise seen from above: 0 front, 90 the model's left side, 180 rear, 270 right side.
--el: camera elevation in degrees (90 = straight down)."""
import argparse
import importlib
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from strelite_art import materials, materials_photoreal, scene as stage  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--az", type=float, default=135)
ap.add_argument("--el", type=float, default=30)
ap.add_argument("--frame", type=int, default=0)
ap.add_argument("--frame-m", type=float, default=None)
ap.add_argument("--target-z", type=float, default=1.0)
ap.add_argument("--target-y", type=float, default=0.0)
ap.add_argument("--ppm", type=float, default=100)
ap.add_argument("--samples", type=int, default=16)
ap.add_argument("--out", required=True)
ap.add_argument("--mirror-light", action="store_true",
                help="mirror the sun across the camera's vertical plane (light the other side, for refs lit there)")
a = ap.parse_args()

model = importlib.import_module(f"strelite_art.models.{a.model}")
materials.clear_cache()
frame_m = a.frame_m or model.SPRITE_FRAME_M
size = int(round(frame_m * a.ppm / 2)) * 2
scene = stage.build_stage("photoreal", size, a.samples, frame_m=frame_m, ground="none",
                          target_z=a.target_z, projection="ortho", catcher_hole=0.0)
scene.render.film_transparent = True
scene.cycles.seed = 1
root, _ = model.build("photoreal", 1)
materials_photoreal.stamp(scene)
if hasattr(model, "set_move_frame"):
    model.set_move_frame(a.frame)
cam = scene.camera
# keep the game's light: the camera stays on the game's side of the sun (its azimuth),
# the MODEL turns so that the requested side faces it; only the elevation changes.
gd = (cam.location - Vector((0, 0, a.target_z)))
gaz = math.atan2(gd.y, gd.x)                       # world angle of the camera, seen from above
el = math.radians(a.el)
d = Vector((math.cos(gaz) * math.cos(el), math.sin(gaz) * math.cos(el), math.sin(el)))
if a.mirror_light:
    def mirror(v):
        s_ = math.atan2(v.y, v.x)
        s2 = 2 * gaz - s_
        h = math.hypot(v.x, v.y)
        return Vector((h * math.cos(s2), h * math.sin(s2), v.z))
    for ob in scene.objects:
        if ob.type == "LIGHT" and ob.data.type == "SUN":
            dvec = ob.matrix_world.to_3x3() @ Vector((0, 0, 1))      # toward the sun
            ob.rotation_euler = mirror(dvec).to_track_quat("Z", "Y").to_euler()
    if scene.world and scene.world.use_nodes:
        for n in scene.world.node_tree.nodes:
            if n.type == "TEX_SKY":
                r = n.sun_rotation
                v = Vector((math.sin(r), math.cos(r), 0))
                m = mirror(v)
                n.sun_rotation = math.atan2(m.x, m.y)
# model front (+Y local) must point at world angle gaz - az(ccw): yaw = gaz - az - 90 deg
root.rotation_euler = (0, 0, gaz - math.radians(a.az) - math.pi / 2)
target = Vector((0, 0, a.target_z))
cam.location = target + d * 60.0
cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
cam.data.type = "ORTHO"
cam.data.ortho_scale = frame_m
cam.data.clip_end = 200
os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
scene.render.filepath = a.out
bpy.ops.render.render(write_still=True)
print("wrote", a.out)
