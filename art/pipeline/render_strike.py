"""Render and pack the HQ strike clips (models/hq_strike.py): levels 8-11, the hidden gun opens,
fires and (played backwards) closes. Same camera, frame size and anchor as the HQ's static sprite,
without the soil patch (HQ 8-11 always stand on paved ground: ground.tiers paved from HQ 6).

  python3 render_strike.py --levels 8 9 10 11 --samples 32            # frames 1..N per level
  python3 render_strike.py --levels 8 --frames 7 14 19 --ppm 64 --samples 16 --out /tmp/s   # key frames
  python3 render_strike.py --levels 8 9 10 11 --pack                  # atlases + towers.json
  python3 render_strike.py --levels 8 9 10 11 --review sheet.jpg --frames 0 9 14 19

Writes <out>/strike/L<n>/F<nn>.png + meta.json (muzzle points per frame), then
<dst>/buildings/hq_strike_L<n>@1x|@2x, frames hq_L<n>_strike_<nn>.
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))


def render(a):
    import bpy
    from bpy_extras.object_utils import world_to_camera_view

    from strelite_art import materials, materials_photoreal, scene as stage
    from strelite_art.models import hq, hq_strike

    w_m, h_m = hq.SPRITE_WH_M
    sx = int(round(w_m * a.ppm / 2)) * 2
    sy = int(round(h_m * a.ppm / 2)) * 2
    anchor = (sx / 2, sy - hq.ANCHOR_FROM_BOTTOM_M * a.ppm)
    for level in a.levels:
        d = os.path.join(a.out, "strike", f"L{level}")
        os.makedirs(d, exist_ok=True)
        frames = hq_strike.clip(level)
        meta_path = os.path.join(d, "meta.json")
        meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
        meta.update({"level": level, "pxPerMetre": a.ppm, "frame": [sx, sy], "anchorPx": list(anchor),
                     "count": len(frames), "open": hq_strike.OPEN_FRAMES, "release": hq_strike.RELEASE,
                     "fps": hq_strike.FPS})
        muzzles = meta.setdefault("muzzles", {})
        todo = a.frames if a.frames else range(1, len(frames) + 1)
        for fi in todo:
            path = os.path.join(d, f"F{fi:02d}.png")
            if a.resume and os.path.exists(path):
                continue
            hq_strike.FRAME = frames[fi - 1] if fi > 0 else None
            materials.clear_cache()
            scene = stage.build_stage("photoreal", sx, a.samples, frame_m=w_m * 1.6, ground="patch",
                                      target_z=0.0, projection="ortho", catcher_hole=0.0)
            cam = scene.camera
            cam.data.sensor_fit = "HORIZONTAL"
            cam.data.ortho_scale = w_m
            scene.render.resolution_y = sy
            up = cam.rotation_euler.to_matrix().col[1].normalized()
            cam.location = cam.location + up * (h_m / 2 - hq.ANCHOR_FROM_BOTTOM_M)
            scene.render.film_transparent = True
            scene.cycles.seed = 1
            hq.build("photoreal", level)
            materials_photoreal.stamp(scene)
            hq_strike.pose(scene, level)
            bpy.context.view_layer.update()
            pts = []
            for m in hq_strike.RIG.get("muzzles", []) if fi > 0 else []:
                co = m.matrix_world.translation
                ax = (m.matrix_world.to_3x3() @ __import__("mathutils").Vector((0, 0, 1))).normalized()
                p0 = world_to_camera_view(scene, cam, co)
                p1 = world_to_camera_view(scene, cam, co + ax)
                x0, y0 = p0.x * sx, (1 - p0.y) * sy
                x1, y1 = p1.x * sx, (1 - p1.y) * sy
                import math
                pts.append({"px": [round((x0 - anchor[0]) / a.ppm * 32, 1), round((y0 - anchor[1]) / a.ppm * 32, 1)],
                            "angle": round(math.atan2(y1 - y0, x1 - x0), 4)})
            muzzles[str(fi)] = pts
            scene.render.filepath = path
            t = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"[render] strike L{level} F{fi:02d}: {time.time() - t:.1f}s", flush=True)
            with open(meta_path, "w") as f:
                json.dump(meta, f, indent=1)
        hq_strike.FRAME = None


def signal(a):
    """Project the signal fire point of HQ levels 2-7 (hq_strike.ANCHORS["signal"]) to sprite pixels and
    write buildings.hq.signal into the manifest (no rendering)."""
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    from strelite_art import scene as stage
    from strelite_art.models import hq, hq_strike
    w_m, h_m = hq.SPRITE_WH_M
    ppm = 32.0
    sx, sy = int(round(w_m * ppm / 2)) * 2, int(round(h_m * ppm / 2)) * 2
    anchor = (sx / 2, sy - hq.ANCHOR_FROM_BOTTOM_M * ppm)
    fire = {}
    from strelite_art import materials
    for level in range(2, 8):
        hq_strike.FRAME = None
        materials.clear_cache()
        scene = stage.build_stage("photoreal", sx, 1, frame_m=w_m * 1.6, ground="patch", target_z=0.0,
                                  projection="ortho", catcher_hole=0.0)
        cam = scene.camera
        cam.data.sensor_fit = "HORIZONTAL"
        cam.data.ortho_scale = w_m
        scene.render.resolution_y = sy
        up = cam.rotation_euler.to_matrix().col[1].normalized()
        cam.location = cam.location + up * (h_m / 2 - hq.ANCHOR_FROM_BOTTOM_M)
        hq.build("photoreal", level)
        bpy.context.view_layer.update()
        p = world_to_camera_view(scene, cam, Vector(hq_strike.ANCHORS["signal"]))
        fire[str(level)] = [round(p.x * sx - anchor[0], 1), round((1 - p.y) * sy - anchor[1], 1)]
        print(f"[signal] L{level}: {fire[str(level)]}", flush=True)
    path = os.path.join(a.dst, "towers.json")
    with open(path) as f:
        manifest = json.load(f)
    manifest["buildings"]["hq"]["signal"] = {
        "firePx": fire, "fx": {str(lv): (["lighthouse_beam", "signal_glow"] if lv == 7 else
                                         ["signal_flare", "signal_glow"]) for lv in range(2, 8)},
        "note": "HQ strike signal (levels 2-7): play the fx at firePx[level] (px from the HQ anchor at @2x = "
                "32 px/m; halve at @1x), drawn over the HQ sprite, while the strike is called. Levels 2-5 light "
                "their fire basket, 6 makes the tower's beacon roar, 7 lights the lighthouse lamp and sweeps "
                "lighthouse_beam round toward the target. Levels 8-11 play buildings.hq.strike instead."}
    with open(path, "w") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=False)


def pack(a):
    from render_buildings import _atlas
    os.makedirs(os.path.join(a.dst, "buildings"), exist_ok=True)
    path = os.path.join(a.dst, "towers.json")
    with open(path) as f:
        manifest = json.load(f)
    entry = manifest["buildings"]["hq"]
    strike = entry.setdefault("strike", {})
    for level in a.levels:
        d = os.path.join(a.out, "strike", f"L{level}")
        with open(os.path.join(d, "meta.json")) as f:
            meta = json.load(f)
        n = meta["count"]
        names = [f"hq_L{level}_strike_{i:02d}" for i in range(1, n + 1)]
        _atlas(a, d, meta, [(nm, f"F{i:02d}.png") for i, nm in zip(range(1, n + 1), names)],
               f"hq_strike_L{level}")
        rel = str(meta["release"])
        strike[str(level)] = {
            "sheet": f"buildings/hq_strike_L{level}", "frames": names, "fps": meta["fps"],
            "open": meta["open"], "release": meta["release"],
            "muzzles": meta["muzzles"].get(rel, []),
            "muzzlesByFrame": {k: v for k, v in sorted(meta["muzzles"].items(), key=lambda kv: int(kv[0]))
                               if int(k) > meta["open"]}}
    manifest["buildings"]["hq"] = entry
    manifest["hqStrikeNote"] = (
        "buildings.hq.strike[<level>] (HQ 8-11): the hidden gun clip of the HQ strike („Залп на щаба“). While it "
        "plays, draw its frames INSTEAD of the HQ sprite (same frame size and anchor as the bare HQ frame; the "
        "HQ stands on paved ground from level 6). Play frames[0..open-1] (opening), then frames[open..] (charge "
        "and fire), then frames[open-1..0] backwards (closing), then the static sprite again. fps for all. "
        "release = the 1-based frame where the round leaves: play rail_beam from each of muzzles[] (px from the "
        "anchor at @2x = 32 px/m; halve at @1x) toward angle (screen radians, steeply up) and drop the round on "
        "the target from above; rail_charge at the same points during the frames before release "
        "(muzzlesByFrame). Level 9 has three muzzles (they fire together). Skip the clip when the HQ is damaged.")
    with open(path, "w") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=False)


def review(a):
    from PIL import Image, ImageDraw
    sheets = []
    for level in a.levels:
        d = os.path.join(a.out, "strike", f"L{level}")
        row = []
        for fi in a.frames:
            p = os.path.join(d, f"F{fi:02d}.png")
            if os.path.exists(p):
                row.append((fi, Image.open(p).convert("RGBA")))
        sheets.append((level, row))
    W, H = sheets[0][1][0][1].size
    cols = max(len(r) for _, r in sheets)
    out = Image.new("RGBA", (W * cols, H * len(sheets)), (96, 92, 84, 255))
    tile = Image.open(os.path.join(HERE, "..", "..", "public", "art", "ground", "field_t4@2x.webp")).convert("RGBA")
    s = (W / 15.0) / 32.0
    tile = tile.resize((max(1, int(tile.width * s)), max(1, int(tile.height * s))))
    for y in range(0, out.height, tile.height):
        for x in range(0, out.width, tile.width):
            out.paste(tile, (x, y))
    dr = ImageDraw.Draw(out)
    for r, (level, row) in enumerate(sheets):
        for c, (fi, im) in enumerate(row):
            out.alpha_composite(im, (c * W, r * H))
            dr.text((c * W + 10, r * H + 8), f"HQ{level} F{fi}", fill=(255, 255, 255, 255))
    out.convert("RGB").save(a.review, quality=90)
    print("[review]", a.review)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--levels", type=int, nargs="+", default=[8, 9, 10, 11])
    ap.add_argument("--frames", type=int, nargs="*", default=None, help="clip frames (1-based); 0 = static")
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--ppm", type=float, default=32.0)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--out", default=os.path.join(HERE, "..", "out"))
    ap.add_argument("--dst", default=os.path.join(HERE, "..", "..", "public", "art"))
    ap.add_argument("--pack", action="store_true")
    ap.add_argument("--review")
    ap.add_argument("--signal", action="store_true", help="write buildings.hq.signal (HQ 2-7 fire points)")
    a = ap.parse_args()
    if a.signal:
        signal(a)
    elif a.review:
        review(a)
    elif a.pack:
        pack(a)
    else:
        render(a)
