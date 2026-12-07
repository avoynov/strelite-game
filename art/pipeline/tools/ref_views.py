"""Render an enemy model from the angles of reference pictures and put each render
beside its reference (thread "Plan modernised siege enemies": match the user's Gemini
images view by view before the game render).

    python3 tools/ref_views.py --model ram --out /tmp/ram_cmp.jpg \
        --view ram_side34.jpg:35:195 --view ram_top.jpg:90:180 ...

Each --view is REF:ELEV:SCREEN_ANGLE: the camera keeps the game's azimuth and looks
down at ELEV degrees; the model's front points at SCREEN_ANGLE on screen (0 right,
90 up/away, 180 left, 270 toward the camera). Same sun, sky and materials as the game
render (scene.build_stage), orthographic, frame 0 of the movement.
"""
import argparse
import importlib
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from PIL import Image  # noqa: E402

from strelite_art import materials, materials_photoreal  # noqa: E402
from strelite_art import scene as stage  # noqa: E402

REFS = "/mnt/project-files/art-briefs/siege-refs"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--view", action="append", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ppm", type=float, default=64)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--frame", type=float, default=None)
    ap.add_argument("--h", type=int, default=520, help="row height of the sheet")
    a = ap.parse_args()

    model = importlib.import_module(f"strelite_art.models.{a.model}")
    materials.clear_cache()
    frame_m = a.frame or model.SPRITE_FRAME_M
    size = int(round(frame_m * a.ppm / 2)) * 2
    scene = stage.build_stage("photoreal", size, a.samples, frame_m=frame_m, ground="patch", target_z=0.0,
                              projection="ortho", catcher_hole=0.0)
    scene.render.film_transparent = True
    scene.cycles.seed = 1
    root, _ = model.build("photoreal", 1)
    materials_photoreal.stamp(scene)
    if hasattr(model, "set_move_frame"):
        model.set_move_frame(0, scene)
    cam = scene.camera
    _, back, right = stage.camera_vectors()
    right_h = Vector((right.x, right.y, 0)).normalized()
    back_h = Vector((back.x, back.y, 0)).normalized()
    target = Vector((0, 0, 0.9))
    rows = []
    for i, spec in enumerate(a.view):
        ref, elev, ang = spec.split(":")
        elev, ang = math.radians(float(elev)), math.radians(float(ang))
        d = right_h * math.cos(ang) - back_h * math.sin(ang)
        root.rotation_euler = (0, 0, math.atan2(-d.x, d.y))
        look = back_h * math.cos(elev) + Vector((0, 0, 1)) * math.sin(elev)
        if elev > math.radians(89):
            look = Vector((0, 0, 1))
        cam.location = target + look * 120
        up = Vector((0, 0, 1)) if elev < math.radians(89) else -back_h
        q = (-look).to_track_quat("-Z", "Y")
        # roll so that world up (or away, for the top view) is screen up
        cam.rotation_euler = q.to_euler()
        bpy.context.view_layer.update()
        cam_up = cam.matrix_world.to_3x3() @ Vector((0, 1, 0))
        cam_r = cam.matrix_world.to_3x3() @ Vector((1, 0, 0))
        roll = math.atan2(cam_r.dot(up), cam_up.dot(up))
        cam.matrix_world = cam.matrix_world @ _rot_z(-roll)
        path = f"/tmp/ref_views_{a.model}_{i}.png"
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        rows.append((os.path.join(REFS, ref) if not os.path.isabs(ref) else ref, path))
    _sheet(rows, a.out, a.h)


def _rot_z(a):
    from mathutils import Matrix
    return Matrix.Rotation(a, 4, "Z")


def _sheet(rows, out, h):
    bg = (152, 132, 102, 255)
    tiles = []
    for ref, path in rows:
        r = Image.open(ref).convert("RGBA")
        r = r.resize((int(r.width * h / r.height), h), Image.LANCZOS)
        m = Image.open(path).convert("RGBA")
        bbox = m.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox() or (0, 0, m.width, m.height)
        pad = 24
        bbox = (max(0, bbox[0] - pad), max(0, bbox[1] - pad), min(m.width, bbox[2] + pad), min(m.height, bbox[3] + pad))
        m = m.crop(bbox)
        s = min(h / m.height, r.width / m.width)
        m = m.resize((max(1, int(m.width * s)), max(1, int(m.height * s))), Image.LANCZOS)
        t = Image.new("RGBA", (r.width * 2 + 12, h), bg)
        t.alpha_composite(r, (0, 0))
        t.alpha_composite(m, (r.width + 12 + (r.width - m.width) // 2, (h - m.height) // 2))
        tiles.append(t)
    w = max(t.width for t in tiles)
    sheet = Image.new("RGBA", (w, sum(t.height + 10 for t in tiles)), (40, 40, 40, 255))
    y = 0
    for t in tiles:
        sheet.alpha_composite(t, (0, y))
        y += t.height + 10
    sheet.convert("RGB").save(out, quality=88)
    print("[ref_views] wrote", out)


if __name__ == "__main__":
    main()
