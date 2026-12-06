"""Merge the outputs of the parallel render jobs (render-art workflow) into public/art.

Each job uploads a fragment directory:
  job.json        {"kind": "tower"|"fire"|"bare"|"ground"|"proj"|"enemy"|"portrait"|"trap"|"building"|"bees_idle"|"bees_gone",
                   "model": ..., "level": n}
  towers.json     the manifest as that job left it
  portraits.json  the portraits manifest as that job left it (portrait jobs)
  files/...       every file under public/art the job added or changed (not the two manifests)

    python3 ci_merge.py <fragments dir> <public/art>
"""
import ast
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def constant(module, name):
    """A literal module constant read from the source: the merge job has no numpy, so the
    pack modules cannot be imported here."""
    with open(os.path.join(HERE, f"{module}.py")) as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(f"{module}.{name}")


def merge_levels(known, new):
    by = {lv["level"]: lv for lv in known.get("levels", [])}
    for lv in new.get("levels", []):            # keep what other jobs added (idle, gone, baseBare, states)
        old = by.get(lv["level"], {})
        by[lv["level"]] = {**{k: v for k, v in old.items() if k not in lv}, **lv}
    out = dict(known)
    out.update({k: v for k, v in new.items() if k != "levels"})
    out["levels"] = [by[k] for k in sorted(by)]
    return out


def merge_portraits(frag_path, path, level, model):
    """portraits.json: each portrait job adds only the level it rendered (its fragment also
    carries the older entries it started from, which must not overwrite fresher ones)."""
    gid = constant("pack_atlas", "GAME_ID").get(model, model)
    with open(frag_path) as f:
        frag = json.load(f)
    frag["guns"] = {gid: {"levels": [lv for lv in frag["guns"].get(gid, {}).get("levels", [])
                                     if lv["level"] == level]}}
    if os.path.exists(path):
        with open(path) as f:
            manifest = json.load(f)
    else:
        manifest = {k: v for k, v in frag.items() if k != "guns"}
        manifest["guns"] = {}
    manifest["about"] = frag.get("about", manifest.get("about"))
    for gid, g in frag.get("guns", {}).items():
        manifest["guns"][gid] = merge_levels(manifest["guns"].get(gid, {"levels": []}), g)
    with open(path, "w") as f:
        json.dump(manifest, f, indent=1)


def main(frags, dst):
    path = os.path.join(dst, "towers.json")
    with open(path) as f:
        manifest = json.load(f)
    todo = []
    for name in sorted(os.listdir(frags)):
        d = os.path.join(frags, name)
        if not os.path.exists(os.path.join(d, "job.json")):
            continue
        with open(os.path.join(d, "job.json")) as f:
            todo.append((d, json.load(f)))
    # whole levels first; what other jobs add to a level (baseBare, bees' idle and gone) after, so a
    # level packed in the same run does not put back the older additions its checkout carried
    todo.sort(key=lambda dj: dj[1]["kind"] in ("bare", "bees_idle", "bees_gone"))
    for d, job in todo:
        with open(os.path.join(d, "towers.json")) as f:
            frag = json.load(f)
        files = os.path.join(d, "files")
        if os.path.isdir(files):
            shutil.copytree(files, dst, dirs_exist_ok=True)
        if job["kind"] == "fire":                           # a share of a gun's shot sheets, no manifest
            print(f"[merge] {job}")
            continue
        if job["kind"] == "portrait":
            merge_portraits(os.path.join(d, "portraits.json"), os.path.join(dst, "portraits.json"),
                            job["level"], job["model"])
            print(f"[merge] {job}")
            continue
        if job["kind"] in ("trap", "building"):             # one job renders and packs the whole set
            key = "traps" if job["kind"] == "trap" else "buildings"
            manifest.setdefault(key, {})[job["model"]] = frag[key][job["model"]]
            note = "trapsNote" if key == "traps" else "buildingsNote"
            if note in frag:
                manifest[note] = frag[note]
            print(f"[merge] {job}")
            continue
        if job["kind"] == "ground":                         # one HQ tier's field and road tiles
            from_frag = frag.get("ground", {})
            g = manifest.setdefault("ground", {})
            tiers = {t["tier"]: t for t in g.get("tiers", [])}
            for t in from_frag.get("tiers", []):
                if t["tier"] == job["level"]:
                    tiers[t["tier"]] = t
                    for name in (t["field"], t["road"]):
                        if name in from_frag:
                            g[name] = from_frag[name]
                elif t["tier"] not in tiers:
                    tiers[t["tier"]] = t
            g["tiers"] = [tiers[k] for k in sorted(tiers)]
            print(f"[merge] {job}")
            continue
        if job["kind"] in ("bees_idle", "bees_gone"):       # one bees level's idle clips or empty sockets
            key = "idle" if job["kind"] == "bees_idle" else "gone"
            src = {lv["level"]: lv for lv in frag["towers"]["bees"]["levels"]}[job["level"]]
            for lv in manifest["towers"]["bees"]["levels"]:
                if lv["level"] == job["level"] and key in src:
                    lv[key] = src[key]
            for note in ("beesIdleNote", "beesGoneNote"):
                if note in frag:
                    manifest[note] = frag[note]
            print(f"[merge] {job}")
            continue
        if job["kind"] == "bare":                           # adds levels[i].baseBare to known towers
            gid = constant("pack_atlas", "GAME_ID").get(job["model"], job["model"])
            new = {lv["level"]: lv["baseBare"] for lv in frag["towers"].get(gid, {}).get("levels", [])
                   if "baseBare" in lv}
            for lv in manifest.get("towers", {}).get(gid, {}).get("levels", []):
                if lv["level"] in new:
                    lv["baseBare"] = new[lv["level"]]
            manifest["baseBareNote"] = frag.get("baseBareNote")
            print(f"[merge] {job} levels {sorted(new)}")
            continue
        ids = constant("pack_enemies" if job["kind"] == "enemy" else "pack_atlas", "GAME_ID")
        model = ids.get(job["model"], job["model"])
        for k, v in frag.items():                      # top-level notes and constants
            if k not in ("towers", "enemies", "projectiles"):
                manifest[k] = v
        if job["kind"] == "proj":
            manifest.setdefault("projectiles", {})[model] = frag["projectiles"][model]
        elif job["kind"] == "tower":
            new = frag["towers"][model]
            known = manifest.setdefault("towers", {}).get(model, {"levels": []})
            manifest["towers"][model] = merge_levels(known, new)
        else:
            manifest.setdefault("enemies", {})[model] = frag["enemies"][model]
        print(f"[merge] {job}")
    with open(path, "w") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
