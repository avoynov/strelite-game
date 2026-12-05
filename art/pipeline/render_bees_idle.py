"""Render and pack the steel bees' idle clips (levels 3-5). The bees never turn, so the whole gun is
the tower's base frame; a clip is a run of overlay frames drawn on top of that base frame at the
same anchor. Each overlay frame holds only the pixels that differ from the still (the bees that
move, their sparks and shadows), solved so that overlay-over-base gives the rendered frame.

  L3  three spark clips (a spark leaps from the slit under one bee on the camera's side); the game
      plays a random one every 6-7 s.
  L4  four jump figures (ripple, arms, rings, counter), played in turn, one every 8-9 s.
  L5  six slow figures (bloom, wave, vortex, breathe, fountain, then the stream), played in turn,
      one every 8-9 s (the stream takes 7 s).
  L7  the maidens dance the pravo horo: one 6 s loop (three figures carry each to the next one's
      place), played over and over (L6's silver dancers stand still).

  python3 render_bees_idle.py --levels 3 4 5 --samples 32            # frames into ../out/bees_idle
  python3 render_bees_idle.py --levels 3 4 5 --pack                  # atlas + towers.json idle entries
  python3 render_bees_idle.py --levels 4 --clips ripple --frames 0 8 # a few frames to check

Same stage, camera, seed and ppm as render_sprites.py's tower base frame, so static pixels match.
"""
import argparse
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
PPM = 32.0

SPARK_BEES = 3            # spark clips at L3, each under a different bee the camera sees
SPARK_FRAMES = 8
JUMP_FRAMES = 16
FPS = {3: 12, 4: 12, 5: 12, 7: 10}
EVERY_S = {3: [6.0, 7.0], 4: [8.0, 9.0], 5: [8.0, 9.0], 7: [6.0, 6.0]}   # 7: the horo loops without a pause


def clips_for(level, model):
    """[(clip id, frames)] for a level; frame f of a clip is posed by pose()."""
    if level == 3:
        return [(f"spark{i + 1}", SPARK_FRAMES) for i in range(SPARK_BEES)]
    if level == 4:
        return [(p, JUMP_FRAMES) for p in model.PATTERNS]
    if level == 7:                                   # the maidens dance the pravo horo (three figures, a loop)
        from strelite_art.models import _beeshoro as H
        return [("horo", int(round(H.HORO_S * FPS[7])))]
    out = []
    for fig in model.FLOWS:
        secs = model.STREAM_S if fig == "stream" else model.FLOW_S
        out.append((fig, int(round(secs * FPS[5]))))
    return out


def _spark_bees(model):
    import random
    rnd = random.Random(3)
    front = [b for b in model.BEES if math.cos(b["a"] + math.pi / 4) > 0.6 and b["f"] > 0.4]
    picks = []
    while len(picks) < SPARK_BEES:
        b = front[rnd.randrange(len(front))]
        if b not in picks:
            picks.append(b)
    return picks


def render(a):
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    from strelite_art import materials, materials_photoreal, scene as stage
    from strelite_art.geo import Kit
    from strelite_art.models import bees as model
    from strelite_art.terrain import Patch

    for level in a.levels:
        out_dir = os.path.join(a.out, "bees_idle", f"L{level}")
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
        materials_photoreal.stamp(scene)
        patch.build(scene)
        k = Kit("photoreal")
        bpy.context.view_layer.update()
        ndc0 = world_to_camera_view(scene, scene.camera, Vector((0, 0, 0)))
        anchor = [round(ndc0.x * size, 2), round((1 - ndc0.y) * size, 2)]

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
        sparks = _spark_bees(model) if level == 3 else []
        clips = clips_for(level, model)
        for ci, (cid, n) in enumerate(clips):
            if a.clips and cid not in a.clips:
                continue
            for f in range(n):
                if a.frames and f not in a.frames:
                    continue
                made = []
                if level == 3:
                    made = model.set_spark(k, sparks[ci], (f + 1) / (n + 1))
                    for o in made:      # not sampled as lights: the noise everywhere else stays as in the still
                        for slot in o.material_slots:
                            if slot.material:
                                slot.material.cycles.emission_sampling = "NONE"
                elif level == 4:
                    model.set_jump(cid, (f + 1) / (n + 1))
                elif level == 7:                     # a loop: the last frame is the still again
                    from strelite_art.models import _beeshoro as H
                    H.set_horo((f + 1) / n)
                elif cid == "stream":
                    model.set_stream((f + 1) / (n + 1))
                else:
                    model.set_flow(cid, (f + 1) / (n + 1))
                shoot(f"{cid}_{f:02d}.png")
                for o in made:
                    bpy.data.objects.remove(o, do_unlink=True)
            if level == 3:                               # back to the still
                model.set_spark(k, sparks[ci], 0.0)
            elif level == 4:
                model.set_jump(cid, 0.0)
            elif level == 7:
                from strelite_art.models import _beeshoro as H
                H.set_horo(0.0)
            elif cid == "stream":
                model.set_stream(0.0)
            else:
                model.set_flow(cid, 0.0)
        meta = {"level": level, "pxPerMetre": a.ppm, "frame": [size, size], "anchorPx": anchor,
                "fps": FPS[level], "everyS": EVERY_S[level], "clips": [[c, n] for c, n in clips]}
        with open(os.path.join(out_dir, "meta.json"), "w") as fh:
            json.dump(meta, fh, indent=1)


def overlay(still, frame, tol):
    """Premultiplied RGBA float arrays (H, W, 4). Returns the overlay o with o over still = frame where
    the two differ by more than tol (dilated a little so the edge of a change is covered), else 0."""
    import numpy as np
    from PIL import Image, ImageFilter
    diff = np.abs(frame - still).max(axis=2) > tol
    m = Image.fromarray((diff * 255).astype("uint8")).filter(ImageFilter.MaxFilter(5))
    mask = (np.asarray(m) > 0)
    ba, fa = still[..., 3:4], frame[..., 3:4]
    # o + still * (1 - oa) = frame  ->  choose oa as small as allowed, keep o premultiplied and in range
    oa = np.clip((fa - ba) / np.maximum(1 - ba, 1e-4), 0, 1)
    rgb = frame[..., :3] - still[..., :3] * (1 - oa)
    bad = (rgb < -1.5 / 255).any(axis=2, keepdims=True) | (rgb > oa + 1.5 / 255).any(axis=2, keepdims=True)
    bad |= fa < ba - 1.5 / 255
    # unreachable (an edge pixel that only changes colour, or one that gets less opaque): take the
    # overlay opacity, 0..1, that brings the result nearest to the frame
    best_err, best_rgb, best_a = None, None, None
    for t in np.linspace(0.0, 1.0, 11):
        c = np.clip(frame[..., :3] - still[..., :3] * (1 - t), 0, t)
        comp = np.concatenate([c + still[..., :3] * (1 - t), ba + t * (1 - ba)], axis=2)
        e = np.abs(comp - frame).max(axis=2, keepdims=True)
        if best_err is None:
            best_err, best_rgb, best_a = e, c, np.full_like(e, t)
        else:
            w = e < best_err
            best_err = np.where(w, e, best_err)
            best_rgb = np.where(w, c, best_rgb)
            best_a = np.where(w, t, best_a)
    rgb = np.where(bad, best_rgb, np.clip(rgb, 0, None))
    oa = np.where(bad, best_a, oa)
    rgb = np.minimum(rgb, oa)
    o = np.concatenate([rgb, oa], axis=2)
    return np.where(mask[..., None], o, 0.0)


def pack(a):
    from PIL import Image

    from pack_atlas import bbox, load_premultiplied, pack as pack_rects, to_image

    os.makedirs(os.path.join(a.dst, "towers"), exist_ok=True)
    path = os.path.join(a.dst, "towers.json")
    with open(path) as fh:
        manifest = json.load(fh)
    levels = manifest["towers"]["bees"]["levels"]
    for level in a.levels:
        d = os.path.join(a.out, "bees_idle", f"L{level}")
        with open(os.path.join(d, "meta.json")) as fh:
            meta = json.load(fh)
        name = f"bees_L{level}_idle"
        ax, ay = meta["anchorPx"][0] / meta["frame"][0], meta["anchorPx"][1] / meta["frame"][1]
        for cid, n in meta["clips"]:                     # one sheet per clip keeps each atlas small
            sheet_id = f"{name}_{cid}"
            for tag, ppm_out in (("@2x", PPM), ("@1x", PPM / 2)):
                scale = ppm_out / meta["pxPerMetre"]
                still = load_premultiplied(os.path.join(d, "still.png"), scale)
                H, W = still.shape[:2]
                names, imgs, boxes = [], [], []
                for f in range(n):
                    fr = load_premultiplied(os.path.join(d, f"{cid}_{f:02d}.png"), scale)
                    o = overlay(still, fr, a.tol)
                    names.append(f"{sheet_id}_{f:02d}")
                    imgs.append(o)
                    boxes.append(bbox(o))
                pos, AW, AH = pack_rects([(b[2] - b[0], b[3] - b[1]) for b in boxes])
                atlas = Image.new("RGBA", (AW, AH), (0, 0, 0, 0))
                sheet = {"frames": {}, "animations": {sheet_id: names}}
                for nm, o, b, (x, y) in zip(names, imgs, boxes, pos):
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
                print(f"[pack] {sheet_id}{tag}: {AW}x{AH}, {n} frames", flush=True)
        play = "random" if level == 3 else ("loop" if level == 7 else "inTurn")
        levels[level - 1]["idle"] = {
            "fps": meta["fps"], "everyS": meta["everyS"], "play": play,
            "clips": [{"id": cid, "sheet": f"towers/{name}_{cid}", "frames": n, "names": f"{name}_{cid}_FF",
                       "animation": f"{name}_{cid}"}
                      for cid, n in meta["clips"]]}
    manifest["beesIdleNote"] = (
        "towers.bees.levels[i].idle: overlay clips drawn ON TOP of the level's base frame, same anchor and "
        "scale (frames hold only what changes; between clips just the base shows). Every everyS seconds "
        "(a random time in the range, start to start) play one clip once at fps: play 'random' = a random "
        "clip each time (L3 sparks), 'inTurn' = the clips in order, looping (L4 jumps, L5 figures). "
        "Each clip has its own sheet towers/bees_L<n>_idle_<clip>@1x|@2x; frames <names> with FF = "
        "00..frames-1 (also the sheet's animation <animation>). play 'loop' (L7 horo) = play the one clip "
        "over and over without a gap; its last frame equals the base frame.")
    with open(path, "w") as fh:
        json.dump(manifest, fh, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--levels", type=int, nargs="+", default=[3, 4, 5])
    ap.add_argument("--clips", nargs="+", help="render only these clips")
    ap.add_argument("--frames", type=int, nargs="+", help="render only these frame numbers")
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--ppm", type=float, default=PPM)
    ap.add_argument("--tol", type=float, default=3 / 255, help="pack: smallest change kept in an overlay")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--out", default=os.path.join(HERE, "..", "out"))
    ap.add_argument("--dst", default=os.path.join(HERE, "..", "..", "public", "art"))
    ap.add_argument("--pack", action="store_true")
    a = ap.parse_args()
    if a.pack:
        pack(a)
    else:
        render(a)
