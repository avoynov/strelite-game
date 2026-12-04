"""Render and pack the traps (models/mine.py, pit.py, leg.py, tar.py): one static frame per look,
the game's camera, the trap's centre on the ground at the anchor, on its own soil patch, shadow
kept in alpha. Traps never turn, so there is no aim layer and no fire animation.

  python3 render_traps.py --models leg --samples 32            # every look of the model
  python3 render_traps.py --models leg --pack                   # atlas + towers.json "traps"

Looks per model (LOOKS below): the armed looks in the order the trap's level brings them
(I, II, III, IV for the mine), then the spent one; tar also has its burning-ground pool, rendered
without a soil patch (POOL) so the game can stretch it over the 1.5-tile patch.

Writes <out>/traps/<model>/look<n>.png + meta.json, then
<dst>/traps/<model>@1x|@2x (.webp + PixiJS .json, frames <model>_<n>).
"""
import argparse
import importlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))

# model -> (armed looks in level order, the spent look, the pool look or None)
LOOKS = {
    "mine": ([1, 2, 3, 4], 5, None),
    "pit": ([1, 2, 3], 4, None),
    "leg": ([1, 2, 3], 4, None),
    "tar": ([1, 2, 3], 4, 5),
}
NAMES = {
    "mine": {"bg": "Мина", "en": "Mine"},
    "pit": {"bg": "Яма с колове", "en": "Spike pit"},
    "leg": {"bg": "Капан за крака", "en": "Leg trap"},
    "tar": {"bg": "Бъчва с катран", "en": "Tar barrel"},
}
PPM = 32.0


def _paving_rim(r0, r1, seed):
    """Paved ground (HQ tiers 3-5): the trap was dug through the paving, so pale setts lie torn up
    round the soil patch, tilted and heaped at its ragged edge, a few thrown onto the soil."""
    import math
    import random

    from strelite_art.geo import Kit
    k = Kit("photoreal")
    rnd = random.Random(seed)
    n = int(2 * math.pi * r1 / 0.3)
    for i in range(n):
        a = 2 * math.pi * i / n + rnd.uniform(-0.08, 0.08)
        r = rnd.uniform(r0, r1)
        w, d, h = rnd.uniform(0.2, 0.34), rnd.uniform(0.16, 0.26), rnd.uniform(0.1, 0.14)
        tilt = rnd.uniform(0.1, 0.6)
        k.box("torn_sett", (w, d, h), (r * math.cos(a), r * math.sin(a), h * 0.3),
              rnd.choice(("stone_white", "stone_white", "gt_limestone")),
              rot=(rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt), a + rnd.uniform(-0.6, 0.6)), bevel=0.02)
    for _ in range(6):                                       # thrown onto the patch
        a, r = rnd.uniform(0, 2 * math.pi), rnd.uniform(r0 * 0.75, r0 * 0.95)
        k.box("loose_sett", (0.24, 0.18, 0.12), (r * math.cos(a), r * math.sin(a), 0.05), "stone_white",
              rot=(rnd.uniform(-0.8, 0.8), rnd.uniform(-0.8, 0.8), rnd.uniform(0, 6.3)), bevel=0.02)


def _all_looks(name):
    armed, spent, pool = LOOKS[name]
    return armed + [spent] + ([pool] if pool else [])


def render(a):
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    from strelite_art import materials, materials_photoreal, scene as stage
    from strelite_art.terrain import Patch

    for name in a.models:
        model = importlib.import_module(f"strelite_art.models.{name}")
        out_dir = os.path.join(a.out, "traps", name)
        os.makedirs(out_dir, exist_ok=True)
        frame_m = model.SPRITE_FRAME_M
        size = int(round(frame_m * a.ppm / 2)) * 2
        pool = LOOKS[name][2]
        looks = a.looks or _all_looks(name)
        anchor = None
        for look, paved in [(lv, pv) for pv in (False, True) for lv in looks]:
            if paved and look == pool:
                continue
            path = os.path.join(out_dir, f"look{look}_paved.png" if paved else f"look{look}.png")
            materials.clear_cache()
            patch = model.ground(look)
            bare = look == pool                     # the pool lies on whatever ground the game has
            scene = stage.build_stage("photoreal", size, a.samples, frame_m=frame_m, ground="patch",
                                      target_z=0.0, projection="ortho",
                                      catcher_hole=0.0 if bare else getattr(
                                          patch, "catcher_hole", patch.r_solid - Patch.CATCHER_INSET))
            scene.render.film_transparent = True
            scene.cycles.seed = 1
            model.build("photoreal", look)
            if paved:
                _paving_rim(patch.r_solid - 0.25, patch.r_out + 0.1, 70 + look)
            materials_photoreal.stamp(scene)
            if not bare:
                patch.build(scene)
            bpy.context.view_layer.update()
            ndc0 = world_to_camera_view(scene, scene.camera, Vector((0, 0, 0)))
            anchor = [round(ndc0.x * size, 2), round((1 - ndc0.y) * size, 2)]
            if not (a.resume and os.path.exists(path)):
                scene.render.filepath = path
                t = time.time()
                bpy.ops.render.render(write_still=True)
                print(f"[render] trap {name} look {look}: {time.time() - t:.1f}s", flush=True)
        meta = {"model": name, "pxPerMetre": a.ppm, "frame": [size, size], "anchorPx": anchor,
                "looks": sorted(set(looks) | set(_existing(out_dir))),
                "footprintM": getattr(model, "FOOTPRINT_M", None)}
        with open(os.path.join(out_dir, "meta.json"), "w") as f:
            json.dump(meta, f, indent=1)


def _existing(d):
    return [int(f[4:-4]) for f in os.listdir(d) if f.startswith("look") and f.endswith(".png") and f[4:-4].isdigit()]


def pack(a):
    from PIL import Image

    from pack_atlas import bbox, load_premultiplied, pack as pack_rects, to_image

    os.makedirs(os.path.join(a.dst, "traps"), exist_ok=True)
    entry = {}
    for name in a.models:
        d = os.path.join(a.out, "traps", name)
        with open(os.path.join(d, "meta.json")) as f:
            meta = json.load(f)
        armed, spent, pool = LOOKS[name]
        variants = [("", _all_looks(name))]
        if all(os.path.exists(os.path.join(d, f"look{lv}_paved.png")) for lv in armed + [spent]):
            variants.append(("_paved", armed + [spent]))
        for var, looks in variants:
            for tag, ppm_out in (("@2x", 2 * PPM / 2), ("@1x", PPM / 2)):
                scale = ppm_out / meta["pxPerMetre"]
                frames = [load_premultiplied(os.path.join(d, f"look{lv}{var}.png"), scale) for lv in looks]
                H, W = frames[0].shape[:2]
                boxes = [bbox(pm) for pm in frames]
                pos, AW, AH = pack_rects([(b[2] - b[0], b[3] - b[1]) for b in boxes])
                atlas = Image.new("RGBA", (AW, AH), (0, 0, 0, 0))
                ax, ay = meta["anchorPx"][0] / meta["frame"][0], meta["anchorPx"][1] / meta["frame"][1]
                sheet = {"frames": {}}
                for lv, pm, b, (x, y) in zip(looks, frames, boxes, pos):
                    w, h = b[2] - b[0], b[3] - b[1]
                    atlas.paste(to_image(pm[b[1]:b[3], b[0]:b[2]]), (x, y))
                    sheet["frames"][f"{name}_{lv}{var}"] = {
                        "frame": {"x": x, "y": y, "w": w, "h": h}, "rotated": False, "trimmed": True,
                        "spriteSourceSize": {"x": b[0], "y": b[1], "w": w, "h": h},
                        "sourceSize": {"w": W, "h": H}, "anchor": {"x": round(ax, 5), "y": round(ay, 5)}}
                img = f"{name}{var}{tag}.webp"
                atlas.save(os.path.join(a.dst, "traps", img), quality=92, method=6, alpha_quality=100)
                sheet["meta"] = {"app": "strelite art pipeline", "image": img, "format": "RGBA8888",
                                 "size": {"w": AW, "h": AH}, "scale": "2" if tag == "@2x" else "1"}
                with open(os.path.join(a.dst, "traps", f"{name}{var}{tag}.json"), "w") as f:
                    json.dump(sheet, f, separators=(",", ":"))
                print(f"[pack] traps {name}{var}{tag}: {AW}x{AH}", flush=True)
        entry[name] = {"name": NAMES[name], "sheet": f"traps/{name}",
                       "armed": [f"{name}_{lv}" for lv in armed], "spent": f"{name}_{spent}",
                       "footprintM": meta["footprintM"],
                       "frameM": round(meta["frame"][0] / meta["pxPerMetre"], 3)}
        if pool:
            entry[name]["pool"] = f"{name}_{pool}"
        if len(variants) > 1:
            entry[name]["paved"] = {"sheet": f"traps/{name}_paved", "armed": [f"{name}_{lv}_paved" for lv in armed],
                                    "spent": f"{name}_{spent}_paved"}
    path = os.path.join(a.dst, "towers.json")
    with open(path) as f:
        manifest = json.load(f)
    manifest.setdefault("traps", {}).update(entry)
    manifest["trapsNote"] = (
        "traps/<id>@1x|@2x.json. armed[i] = the look for trap level i+1 (the level its research brings; "
        "the mine has 4), spent = after it has gone off, pool (tar) = the tar on the ground, drawn without "
        "soil so the game can stretch it over its patch (up to 1.5 tiles) and tint it while it burns. "
        "Anchor = ground point of the trap's centre. Static frames; draw under the units. paved: the same looks "
        "dug through paving (torn-up setts round the soil), for paved ground (ground.tiers paved: true).")
    with open(path, "w") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=list(LOOKS))
    ap.add_argument("--looks", type=int, nargs="+", help="render only these looks")
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--ppm", type=float, default=PPM)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--out", default=os.path.join(HERE, "..", "out"))
    ap.add_argument("--dst", default=os.path.join(HERE, "..", "..", "public", "art"))
    ap.add_argument("--pack", action="store_true")
    a = ap.parse_args()
    if a.pack:
        pack(a)
    else:
        render(a)
