"""Steel bees: the empty sockets left by launched bees (user 2026-12-05). A bee flies off from its
own socket and leaves it empty; soon after, a new bee rises from inside and fills it, the hole
widening a little as it comes up.

For each level we render the still (the tower's base frame) and one "gone" frame with GONE_N bees
taken out (their sockets show a dark hole). The difference is split per bee (each changed pixel
goes to the nearest launched bee on screen) into small overlay patches drawn ON TOP of the base
frame, same anchor and scale. Patch i is shown from the moment the i-th dart of a burst leaves, for
EMPTY_S; then the rise clip of that socket plays (RISE_FRAMES at RISE_FPS) and the base shows again.

  python3 render_bees_shots.py --levels 1 2 3 4 5 6 7 --samples 32     # frames into ../out/bees_gone
  python3 render_bees_shots.py --levels 1 2 3 4 5 6 7 --pack           # atlas + towers.json "gone"

Same stage, camera, seed and ppm as render_sprites.py's tower base frame, so static pixels match.
"""
import argparse
import json
import math
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
PPM = 32.0
GONE_N = 26               # most darts a burst can have (22 at VII + 4 from research)
EMPTY_S = 0.8             # the socket stays empty this long after its bee leaves
RISE_FRAMES = 6
RISE_FPS = 12


def pick(model, n=GONE_N):
    """n bees the camera sees well, spread over the dome, in launch order (shuffled, fixed seed)."""
    front = [b for b in model.BEES if math.cos(b["a"] + math.pi / 4) > 0.05 and 0.12 < b["f"] < 0.97]
    front.sort(key=lambda b: b["j"])
    step = max(1, len(front) // n)
    chosen = front[::step][:n]
    random.Random(5).shuffle(chosen)
    return chosen


def render(a):
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    from strelite_art import materials, materials_photoreal, scene as stage
    from strelite_art.geo import Kit
    from strelite_art.models import bees as model
    from strelite_art.terrain import Patch

    for level in a.levels:
        out_dir = os.path.join(a.out, "bees_gone", f"L{level}")
        os.makedirs(out_dir, exist_ok=True)
        materials.clear_cache()
        frame_m = model.SPRITE_FRAME_M
        size = int(round(frame_m * a.ppm / 2)) * 2
        patch = model.ground(level)
        scene = stage.build_stage("photoreal", size, a.samples, frame_m=frame_m, ground="patch",
                                  target_z=0.0, projection="ortho",
                                  catcher_hole=getattr(patch, "catcher_hole", patch.r_solid - Patch.CATCHER_INSET))
        scene.cycles.seed = 1
        scene.render.use_persistent_data = True
        model.build("photoreal", level)
        k = Kit("photoreal")
        chosen = pick(model)
        holes = []
        for b in chosen:                                   # the empty socket, hidden until the bee leaves
            d = Vector((math.cos(b["a"]), math.sin(b["a"]), 0))
            p = d * b["r"] + Vector((0, 0, model.surf(b["r"]) + 0.004))
            h = k.cylinder("socket_hole", b["size"] * 0.5, 0.02, p, "bore", segs=18,
                           rot=(0, -model._slope(b["r"]), b["a"]), parent=b["parent"], bevel=False)
            h.hide_render = True
            holes.append(h)
        materials_photoreal.stamp(scene)
        patch.build(scene)
        bpy.context.view_layer.update()
        ndc0 = world_to_camera_view(scene, scene.camera, Vector((0, 0, 0)))
        anchor = [round(ndc0.x * size, 2), round((1 - ndc0.y) * size, 2)]
        pts = []
        for b in chosen:
            c = b["objs"][0][0].matrix_world.translation
            v = world_to_camera_view(scene, scene.camera, c)
            pts.append([round(v.x * size, 2), round((1 - v.y) * size, 2), round(c.z, 3)])

        def shoot(name):
            path = os.path.join(out_dir, name)
            if a.resume and os.path.exists(path) and os.path.getsize(path) > 0:
                return
            bpy.context.view_layer.update()
            scene.render.filepath = path
            t = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"[render] bees L{level} {name}: {time.time() - t:.1f}s", flush=True)

        shoot("still.png")
        for b, h in zip(chosen, holes):
            for o, _ in b["objs"]:
                o.hide_render = True
            h.hide_render = False
        shoot("gone.png")
        for f in range(RISE_FRAMES):                    # a new bee rises from inside, the hole widening
            u = (f + 1) / (RISE_FRAMES + 1)
            wide = 1 + 0.3 * math.sin(math.pi * u)
            for b, h in zip(chosen, holes):
                h.scale = (wide, wide, 1)
                for o, loc in b["objs"]:
                    o.hide_render = False
                    o.location = loc + Vector((0, 0, (u - 1) * 0.75 * b["size"] * 0.5))
            shoot(f"rise_{f:02d}.png")
        for b, h in zip(chosen, holes):
            h.hide_render = True
            for o, loc in b["objs"]:
                o.location = loc
        meta = {"level": level, "pxPerMetre": a.ppm, "frame": [size, size], "anchorPx": anchor, "bees": pts}
        with open(os.path.join(out_dir, "meta.json"), "w") as fh:
            json.dump(meta, fh, indent=1)


def split(still, gone, pts, tol, reach):
    """Per-bee overlay patches: overlay(still -> gone) with each changed pixel given to the nearest
    launched bee (within reach px)."""
    import numpy as np

    from render_bees_idle import overlay
    o = overlay(still, gone, tol)
    H, W = o.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.stack([(xx - x) ** 2 + (yy - y) ** 2 for x, y in pts])
    near = d.argmin(axis=0)
    ok = d.min(axis=0) <= reach * reach
    return [np.where(((near == i) & ok)[..., None], o, 0.0) for i in range(len(pts))]


def pack(a):
    from PIL import Image

    from pack_atlas import bbox, load_premultiplied, pack as pack_rects, to_image

    os.makedirs(os.path.join(a.dst, "towers"), exist_ok=True)
    path = os.path.join(a.dst, "towers.json")
    with open(path) as fh:
        manifest = json.load(fh)
    levels = manifest["towers"]["bees"]["levels"]
    for level in a.levels:
        d = os.path.join(a.out, "bees_gone", f"L{level}")
        with open(os.path.join(d, "meta.json")) as fh:
            meta = json.load(fh)
        sheet_id = f"bees_L{level}_gone"
        ax, ay = meta["anchorPx"][0] / meta["frame"][0], meta["anchorPx"][1] / meta["frame"][1]
        for tag, ppm_out in (("@2x", PPM), ("@1x", PPM / 2)):
            scale = ppm_out / meta["pxPerMetre"]
            still = load_premultiplied(os.path.join(d, "still.png"), scale)
            gone = load_premultiplied(os.path.join(d, "gone.png"), scale)
            H, W = still.shape[:2]
            pts = [(x * scale, y * scale) for x, y, _ in meta["bees"]]
            parts = split(still, gone, pts, a.tol, 0.5 * ppm_out)
            names = [f"{sheet_id}_{i:02d}" for i in range(len(parts))]
            for f in range(RISE_FRAMES):
                fr = load_premultiplied(os.path.join(d, f"rise_{f:02d}.png"), scale)
                for i, pr in enumerate(split(still, fr, pts, a.tol, 0.5 * ppm_out)):
                    parts.append(pr)
                    names.append(f"bees_L{level}_rise_{i:02d}_{f:02d}")
            boxes = [bbox(p) for p in parts]
            pos, AW, AH = pack_rects([(b[2] - b[0], b[3] - b[1]) for b in boxes])
            atlas = Image.new("RGBA", (AW, AH), (0, 0, 0, 0))
            sheet = {"frames": {}, "animations": {sheet_id: names}}
            for nm, o, b, (x, y) in zip(names, parts, boxes, pos):
                w, h = b[2] - b[0], b[3] - b[1]
                atlas.paste(to_image(o[b[1]:b[3], b[0]:b[2]]), (x, y))
                sheet["frames"][nm] = {
                    "frame": {"x": x, "y": y, "w": w, "h": h}, "rotated": False, "trimmed": True,
                    "spriteSourceSize": {"x": b[0], "y": b[1], "w": w, "h": h},
                    "sourceSize": {"w": W, "h": H}, "anchor": {"x": round(ax, 5), "y": round(ay, 5)}}
            img = f"{sheet_id}{tag}.webp"
            atlas.save(os.path.join(a.dst, "towers", img), quality=92, method=6, alpha_quality=100)
            sheet["meta"] = {"app": "strelite art pipeline", "image": img, "format": "RGBA8888",
                             "size": {"w": AW, "h": AH}, "scale": "2" if tag == "@2x" else "1"}
            with open(os.path.join(a.dst, "towers", f"{sheet_id}{tag}.json"), "w") as fh:
                json.dump(sheet, fh, separators=(",", ":"))
            print(f"[pack] {sheet_id}{tag}: {AW}x{AH}, {len(parts)} patches", flush=True)
        n = len(meta["bees"])
        f2 = PPM / meta["pxPerMetre"]
        levels[level - 1]["gone"] = {
            "sheet": f"towers/{sheet_id}", "names": f"{sheet_id}_FF", "count": n, "emptyS": EMPTY_S,
            "rise": {"names": f"bees_L{level}_rise_FF_KK", "frames": RISE_FRAMES, "fps": RISE_FPS},
            # where each launched bee sits, in @2x px from the base frame's anchor, and its height (m)
            "fromPx": [[round((x - meta["anchorPx"][0]) * f2, 1), round((y - meta["anchorPx"][1]) * f2, 1), z]
                       for x, y, z in meta["bees"]]}
    manifest["beesGoneNote"] = (
        "towers.bees.levels[i].gone: the empty sockets of launched bees. When dart FF (00..count-1) of a burst "
        "leaves, draw patch <names> ON TOP of the base frame (same anchor and scale) for emptyS seconds, then "
        "play rise.names (KK = 00..frames-1) once at rise.fps (a new bee comes up, the hole widening), then "
        "only the base shows. Patches of one sheet never overlap. fromPx[FF] = that bee's place in @2x px from the "
        "anchor and its height in metres: the dart starts there and the launch effect plays there. "
        "Hold back the idle clip while any socket is empty.")
    with open(path, "w") as fh:
        json.dump(manifest, fh, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--levels", type=int, nargs="+", default=[1, 2, 3, 4, 5, 6, 7])
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--ppm", type=float, default=PPM)
    ap.add_argument("--tol", type=float, default=3 / 255)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--out", default=os.path.join(HERE, "..", "out"))
    ap.add_argument("--dst", default=os.path.join(HERE, "..", "..", "public", "art"))
    ap.add_argument("--pack", action="store_true")
    a = ap.parse_args()
    pack(a) if a.pack else render(a)
