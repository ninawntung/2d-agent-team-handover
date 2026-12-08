"""Prepare a GPT layer package (manifest.json schema 1.0) for Affinity assembly.

Usage:
    python prepare_package.py <package_dir> [--out <plan.json>]

Expected package layout (written by the GPT layer skill):
    handoff.txt      GPT's instructions (authoritative wording)
    manifest.json    canvas, groups, layers with frame + z_index (authoritative data)
    layers/          original layer PNGs
    update/          newer revisions (e.g. background-r2.png) and new drop-ins
    preview.png      composite of the manifest, for checking the assembly
    source/          the original flat artwork

Checks every asset, lists the build order, flags superseded files and
update/ files the manifest does not reference yet. Writes the plan to
<package>/affinity-output/assembly-plan.json by default.
Exit code 1 if there are blocking problems.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

from PIL import Image

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp"}


def rel(p, root):
    try:
        return Path(p).resolve().relative_to(root).as_posix()
    except ValueError:
        return str(p)


def stem_key(name):
    """'skyline-r2.png' and 'skyline.png' -> 'skyline'."""
    s = Path(name).stem.lower()
    s = re.sub(r"[-_ ]?(r|v|rev)\d+$", "", s)
    return re.sub(r"[^a-z0-9]", "", s)


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(2)
    root = Path(args[0]).resolve()
    out = Path(args[args.index("--out") + 1]) if "--out" in args else root / "affinity-output" / "assembly-plan.json"
    problems, notes = [], []

    manifest_path = root / "manifest.json"
    if not manifest_path.is_file():
        print(f"BLOCKED: {manifest_path} not found. This skill expects the GPT manifest.json package.")
        sys.exit(1)
    m = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    handoff = root / "handoff.txt"
    if not handoff.is_file():
        notes.append("handoff.txt missing; relying on manifest.json alone.")

    canvas = m["canvas"]
    if canvas.get("units", "px") != "px":
        problems.append(f"Canvas units are {canvas.get('units')}, expected px.")

    layers = []
    for l in m["layers"]:
        path = (root / l["file"]).resolve()
        entry = {
            "id": l["id"],
            "name": l["name"],
            "group_id": l.get("group_id"),
            "file": str(path),
            "file_rel": l["file"],
            "z_index": l["z_index"],
            "frame": l["frame"],
            "asset_size": l.get("asset_size"),
            "opacity": l.get("opacity", 1),
            "blend_mode": l.get("blend_mode", "normal"),
            "visible": l.get("visible", True),
            "rotation_deg": l.get("rotation_deg", 0),
        }
        if not path.is_file():
            problems.append(f"{l['id']}: file missing: {l['file']}")
        else:
            with Image.open(path) as im:
                entry["actual_size"] = list(im.size)
                entry["mode"] = im.mode
            exp = l.get("asset_size")
            if exp and entry["actual_size"] != [exp["width"], exp["height"]]:
                problems.append(f"{l['id']}: file is {entry['actual_size']}, manifest says {exp['width']}x{exp['height']}")
        if l.get("anchor", "top-left") != "top-left":
            problems.append(f"{l['id']}: anchor {l['anchor']} (expected top-left)")
        if entry["rotation_deg"]:
            notes.append(f"{l['id']}: rotation {entry['rotation_deg']} deg")
        if entry["blend_mode"] != "normal" or entry["opacity"] != 1:
            notes.append(f"{l['id']}: blend {entry['blend_mode']}, opacity {entry['opacity']}")
        layers.append(entry)
    layers.sort(key=lambda e: e["z_index"])

    groups = []
    for g in m.get("groups", []):
        members = [e for e in layers if e["group_id"] == g["id"]]
        groups.append({
            "id": g["id"],
            "name": g["name"],
            "parent_id": g.get("parent_id"),
            "z_min": min((e["z_index"] for e in members), default=None),
            "layer_ids": [e["id"] for e in members],
        })
    groups.sort(key=lambda g: (g["z_min"] is None, g["z_min"]))
    known = {g["id"] for g in groups}
    for e in layers:
        if e["group_id"] and e["group_id"] not in known:
            problems.append(f"{e['id']}: group {e['group_id']} not defined in manifest")

    # Groups must be contiguous in z-order, or grouping would change stacking.
    runs = []
    for e in layers:
        if not runs or runs[-1] != e["group_id"]:
            runs.append(e["group_id"])
    if len(runs) != len(set(runs)):
        problems.append("Groups interleave in z-order; grouping would change stacking. Ask the user.")

    # Old copies of current assets (e.g. layers/skyline.png vs update/skyline-r2.png).
    used = {Path(e["file"]) for e in layers}
    superseded = []
    for folder in (root / "layers", root / "update"):
        if not folder.is_dir():
            continue
        for f in folder.iterdir():
            if f.suffix.lower() not in IMAGE_EXT or f.resolve() in used:
                continue
            for e in layers:
                if stem_key(f.name) == stem_key(e["file_rel"]):
                    superseded.append({"old": rel(f, root), "current": e["file_rel"], "layer": e["id"]})

    # update/ files the manifest does not reference yet = new drop-ins from the user.
    update_report = {"in_manifest": [], "new_unreferenced": [], "duplicates": [], "ignored": []}
    upd = root / "update"
    if upd.is_dir():
        layer_hashes = {}
        if (root / "layers").is_dir():
            for f in (root / "layers").iterdir():
                if f.suffix.lower() in IMAGE_EXT:
                    layer_hashes[hashlib.sha256(f.read_bytes()).hexdigest()] = rel(f, root)
        for f in sorted(upd.iterdir()):
            if f.suffix.lower() not in IMAGE_EXT or f.resolve() in used:
                continue
            same = layer_hashes.get(hashlib.sha256(f.read_bytes()).hexdigest())
            if same:
                update_report["duplicates"].append({"file": rel(f, root), "same_as": same})
        dup = {d["file"] for d in update_report["duplicates"]}
        old = {s["old"] for s in superseded}
        for f in sorted(upd.iterdir()):
            if f.suffix.lower() not in IMAGE_EXT:
                continue
            r = rel(f, root)
            if f.resolve() in used:
                update_report["in_manifest"].append(r)
            elif r in dup:
                continue
            elif r in old:
                continue
            elif any(w in f.stem.lower() for w in ("preview", "comparison")):
                update_report["ignored"].append(r)
            else:
                key = stem_key(f.name)
                guesses = [e["id"] for e in layers
                           if key and (key in stem_key(e["id"]) or stem_key(e["id"]) in key
                                       or key in stem_key(e["name"]))]
                with Image.open(f) as im:
                    size = list(im.size)
                update_report["new_unreferenced"].append({"file": r, "size": size, "possible_targets": guesses})
        if update_report["new_unreferenced"]:
            notes.append("update/ has files the manifest does not reference. Confirm with the user which layer each replaces.")

    plan = {
        "package_root": str(root),
        "manifest_revision": m.get("revision"),
        "status": m.get("status"),
        "canvas": canvas,
        "groups": groups,
        "layers": layers,
        "superseded_do_not_import": superseded,
        "update_folder": update_report,
        "reference_images": [p for p in ("preview.png", "comparison.png") if (root / p).is_file()],
        "existing_affinity_documents": [rel(p, root) for p in (root / "affinity-output").glob("*.af*")]
        if (root / "affinity-output").is_dir() else [],
        "unresolved": m.get("unresolved", []),
        "problems": problems,
        "notes": notes,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Package : {root}")
    print(f"Manifest: revision {plan['manifest_revision']}, status {plan['status']}")
    print(f"Canvas  : {canvas['width']} x {canvas['height']} {canvas.get('units', 'px')}, "
          f"dpi {canvas.get('dpi')}, colour {canvas.get('color_space')}")
    print(f"Build order, back to front ({len(groups)} groups, {len(layers)} layers):")
    for g in groups:
        print(f"  [{g['name']}]")
        for e in layers:
            if e["group_id"] == g["id"]:
                f = e["frame"]
                print(f"    z={e['z_index']:<3} {e['name']}\n"
                      f"           {e['file_rel']} {e.get('actual_size')} -> "
                      f"x={f['x']} y={f['y']} w={f['width']} h={f['height']}")
    for e in layers:
        if not e["group_id"]:
            print(f"  (no group) z={e['z_index']} {e['name']} <- {e['file_rel']}")
    if superseded:
        print("Superseded, do NOT import:")
        for s in superseded:
            print(f"  {s['old']}  (current: {s['current']})")
    if upd.is_dir():
        print("update/ folder:")
        for r in update_report["in_manifest"]:
            print(f"  used by manifest: {r}")
        for u in update_report["new_unreferenced"]:
            print(f"  NEW, not in manifest: {u['file']} {u['size']}  possible targets: {u['possible_targets'] or 'unknown'}")
        for d in update_report["duplicates"]:
            print(f"  IDENTICAL to {d['same_as']}, nothing to update: {d['file']}")
        for r in update_report["ignored"]:
            print(f"  ignored (preview): {r}")
    if plan["existing_affinity_documents"]:
        print(f"Existing Affinity output: {', '.join(plan['existing_affinity_documents'])}")
    for n in notes:
        print(f"NOTE: {n}")
    for p in problems:
        print(f"PROBLEM: {p}")
    print(f"Plan written to {out}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
