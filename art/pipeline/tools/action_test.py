"""Quick look at a unit with actions (the Войвода): render chosen frames of a move or
an action at chosen headings.

  python3 tools/action_test.py --model voivode --action idle --frames 0 --dirs 0 4 8 \
      --frame-m 2.4 --target-z 0.95 --ppm 200 --out /tmp/vv

--action move renders movement frames. Writes <out>/<action>_dDD_fFF.png; headings
are indexes of 32 (0 = grid +x, screen lower right)."""
import argparse
import importlib
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy  # noqa: E402

from strelite_art import materials, materials_photoreal, scene as stage  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="voivode")
ap.add_argument("--action", default="idle")
ap.add_argument("--frames", type=int, nargs="+", default=[0])
ap.add_argument("--dirs", type=float, nargs="+", default=[8])
ap.add_argument("--frame-m", type=float, default=None)
ap.add_argument("--target-z", type=float, default=0.0)
ap.add_argument("--ppm", type=float, default=64)
ap.add_argument("--samples", type=int, default=16)
ap.add_argument("--out", default="/tmp/act")
a = ap.parse_args()

model = importlib.import_module(f"strelite_art.models.{a.model}")
materials.clear_cache()
frame_m = a.frame_m or model.SPRITE_FRAME_M
size = int(round(frame_m * a.ppm / 2)) * 2
scene = stage.build_stage("photoreal", size, a.samples, frame_m=frame_m, ground="patch",
                          target_z=a.target_z, projection="ortho", catcher_hole=0.0)
scene.render.film_transparent = True
scene.cycles.seed = 1
root, _ = model.build("photoreal", 1)
materials_photoreal.stamp(scene)
os.makedirs(a.out, exist_ok=True)
for f in a.frames:
    if a.action == "move":
        model.set_move_frame(f)
    else:
        model.set_action_frame(a.action, f)
    for d in a.dirs:
        heading = 2 * math.pi * d / 32
        root.rotation_euler = (0, 0, -heading - math.pi / 2)
        scene.render.filepath = os.path.join(a.out, f"{a.action}_d{int(d):02d}_f{f:02d}.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"{a.action} d{d} f{f}: {time.time() - t:.1f}s", flush=True)
