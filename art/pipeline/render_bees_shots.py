"""Steel bees: the empty sockets left by launched bees (user 2026-12-05). Every bee of the phiale
flies in each burst (the game's darts per level = bees.BEES_N), each from its own socket, leaving it
empty; all the sockets stay visibly empty until shortly before the reload, then new bees rise from
inside and fill them, each hole widening a little as its bee comes up.

For each level we render the still (the tower's base frame), one "gone" frame with every bee taken
out (the sockets show dark holes) and RISE_FRAMES frames of the new bees coming up. The difference is split per bee (each changed pixel
goes to the nearest launched bee on screen) into small overlay patches drawn ON TOP of the base
frame, same anchor and scale. Patch i shows from the moment the i-th dart of a burst leaves; RISE_BEFORE_S
before the reload the rise clip of every empty socket plays (RISE_FRAMES at RISE_FPS) and the base
shows again.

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
RISE_BEFORE_S = 0.7       # the new bees start to rise this long before the reload
RISE_FRAMES = 6
RISE_FPS = 12


def pick(model):
    """Every bee of the phiale, in launch order: shuffled (fixed seed) so the holes open all over."""
    order = sorted(model.BEES, key=lambda b: b["j"])
    random.Random(5).shuffle(order)
    return order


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
        # dark bees (2 basalt, 3 obsidian) would look like holes: their empty socket shows the bowl's own
        # bright metal or stone instead of a dark bore
        bore = "bore" if model.style_for(level)["boss"] not in ("basalt_black", "obsidian") else None
        for b in chosen:                                   # the empty socket, hidden until the bee leaves
            d = Vector((math.cos(b["a"]), math.sin(b["a"]), 0))
            p = d * b["r"] + Vector((0, 0, model.surf(b["r"]) + 0.004))
            if bore is None:
                holes.append(None)
                continue
            h = k.cylinder("socket_hole", b["size"] * 0.5, 0.02, p, bore, segs=18,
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
            pts.append([round(v.x * size, 2), round((1 - v.y) * size, 2), round(c.x, 3), round(-c.y, 3), round(c.z, 3)])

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
            if h:
                h.hide_render = False
        shoot("gone.png")
        for f in range(RISE_FRAMES):                    # a new bee rises from inside, the hole widening
            u = (f + 1) / (RISE_FRAMES + 1)
            wide = 1 + 0.3 * math.sin(math.pi * u)
            for b, h in zip(chosen, holes):
                if h:
                    h.scale = (wide, wide, 1)
                for o, loc in b["objs"]:
                    o.hide_render = False
                    o.location = loc + Vector((0, 0, (u - 1) * 0.75 * b["size"] * 0.5))
            shoot(f"rise_{f:02d}.png")
        for b, h in zip(chosen, holes):
            if h:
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
            pts = [(b[0] * scale, b[1] * scale) for b in meta["bees"]]
            reach = 0.7 * ppm_out
            parts = split(still, gone, pts, a.tol, reach)
            names = [f"{sheet_id}_{i:02d}" for i in range(len(parts))]
            for f in range(RISE_FRAMES):
                fr = load_premultiplied(os.path.join(d, f"rise_{f:02d}.png"), scale)
                for i, pr in enumerate(split(still, fr, pts, a.tol, reach)):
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
        levels[level - 1]["gone"] = {
            "sheet": f"towers/{sheet_id}", "names": f"{sheet_id}_FF", "count": n, "riseBeforeS": RISE_BEFORE_S,
            "rise": {"names": f"bees_L{level}_rise_FF_KK", "frames": RISE_FRAMES, "fps": RISE_FPS},
            # each bee's socket: grid x, y and height in metres from the tower's centre (as muzzleM)
            "socketsM": [b[2:5] for b in meta["bees"]]}
    manifest["beesGoneNote"] = (
        "towers.bees.levels[i].gone: every bee of the phiale flies in each burst (count = the level's darts). "
        "Dart FF (00..count-1) of a burst starts at socketsM[FF] (grid x, y, height in metres from the tower, "
        "like muzzleM) and from then patch <names> is drawn ON TOP of the base frame (same anchor and scale): "
        "its socket is empty. riseBeforeS before the reload every empty socket plays rise.names (KK = "
        "00..frames-1) once at rise.fps, a little staggered (a new bee comes up, the hole widening); then only "
        "the base shows. The launch effect effects.bee_launch_L<n> plays at the socket. Hold back the idle "
        "clip while any socket is empty.")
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
