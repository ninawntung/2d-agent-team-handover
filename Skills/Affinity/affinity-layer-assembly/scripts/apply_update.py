"""Replace one layer's asset with a file from update/ (update mode).

Two steps, with the Affinity replacement in between:

  1. Plan (changes nothing on disk):
       python apply_update.py <package> <layer_id> <update_file> --plan
     Prints the frame to use in Affinity. If the new file has the same size as
     the old asset, the old frame is kept. Otherwise the new file's visible
     (alpha) box is fitted, uniformly scaled and centred, into the old layer's
     visible box on the canvas.

  2. Commit (only after the Affinity replacement is saved):
       python apply_update.py <package> <layer_id> <update_file> --commit
     Moves the update file into layers/, overwriting the old element under the
     old file name (layers/<old name>), removes it from update/, and updates
     manifest.json (file, asset_size, frame, provenance, revision + 1).
"""
import json
import shutil
import sys
from pathlib import Path

from PIL import Image


def alpha_box(path):
    with Image.open(path) as im:
        size = im.size
        if "A" in im.getbands():
            box = im.getchannel("A").point(lambda v: 255 if v >= 8 else 0).getbbox()
        else:
            box = None
    return size, box or (0, 0, size[0], size[1])


def plan_frame(root, layer, new_file):
    old_path = root / layer["file"]
    new_size, new_box = alpha_box(new_file)
    f = layer["frame"]
    aw, ah = layer["asset_size"]["width"], layer["asset_size"]["height"]
    if list(new_size) == [aw, ah]:
        return dict(f), "same size as old asset: old frame kept", new_size
    if old_path.is_file():
        _, ob = alpha_box(old_path)
    else:
        vb = layer.get("visible_content_bbox")
        ob = (vb["left"], vb["top"], vb["right"], vb["bottom"]) if vb else (0, 0, aw, ah)
    sx, sy = f["width"] / aw, f["height"] / ah
    ox0, oy0 = f["x"] + ob[0] * sx, f["y"] + ob[1] * sy
    ox1, oy1 = f["x"] + ob[2] * sx, f["y"] + ob[3] * sy
    vw, vh = new_box[2] - new_box[0], new_box[3] - new_box[1]
    s = min((ox1 - ox0) / vw, (oy1 - oy0) / vh)
    cx, cy = (ox0 + ox1) / 2, (oy0 + oy1) / 2
    frame = {
        "x": round(cx - (new_box[0] + vw / 2) * s, 4),
        "y": round(cy - (new_box[1] + vh / 2) * s, 4),
        "width": round(new_size[0] * s, 4),
        "height": round(new_size[1] * s, 4),
    }
    nx0, ny0 = frame["x"] + new_box[0] * s, frame["y"] + new_box[1] * s
    nx1, ny1 = nx0 + vw * s, ny0 + vh * s
    shift = max(abs(nx0 - ox0), abs(ny0 - oy0), abs(nx1 - ox1), abs(ny1 - oy1))
    note = (f"fitted new visible box into old visible box "
            f"({ox0:.1f},{oy0:.1f} {ox1 - ox0:.1f}x{oy1 - oy0:.1f}); max edge shift {shift:.1f} px")
    return frame, note, new_size


def main():
    args = sys.argv[1:]
    if len(args) < 4 or args[3] not in ("--plan", "--commit"):
        print(__doc__)
        sys.exit(2)
    root, layer_id, mode = Path(args[0]).resolve(), args[1], args[3]
    new_file = (root / args[2]).resolve() if not Path(args[2]).is_absolute() else Path(args[2])
    manifest_path = root / "manifest.json"
    m = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    layer = next((l for l in m["layers"] if l["id"] == layer_id), None)
    if not layer:
        sys.exit(f"layer '{layer_id}' not in manifest")
    if not new_file.is_file():
        sys.exit(f"update file not found: {new_file}")

    frame, note, new_size = plan_frame(root, layer, new_file)
    # Destination keeps the old element's name, always inside layers/.
    old_name = Path(layer["file"]).name
    if Path(layer["file"]).parent.name != "layers":
        # e.g. update/skyline-r2.png -> layers/skyline.png
        old_name = Path(old_name).stem.rsplit("-r", 1)[0] + Path(old_name).suffix
    dest_rel = f"layers/{old_name}"

    if mode == "--plan":
        print(json.dumps({"layer": layer["name"], "group_id": layer.get("group_id"),
                          "new_file": new_file.relative_to(root).as_posix(), "new_size": new_size,
                          "frame": frame, "note": note, "will_move_to": dest_rel}, indent=2, ensure_ascii=False))
        return

    dest = root / dest_rel
    dest.parent.mkdir(exist_ok=True)
    shutil.move(str(new_file), str(dest))
    # An old copy still at the previous manifest path (e.g. update/x-r2.png) is no longer used.
    prev = root / layer["file"]
    if prev.resolve() != dest.resolve() and prev.is_file() and prev.parent.name == "update":
        prev.unlink()
    layer["file"] = dest_rel
    layer["asset_size"] = {"width": new_size[0], "height": new_size[1]}
    layer["frame"] = frame
    layer.pop("visible_content_bbox", None)
    prov = layer.setdefault("provenance", {})
    prov["method"] = "user-supplied update"
    prov["reconstructed"] = False
    prov["notes"] = f"Replaced from update/{new_file.name} (revision {m.get('revision', 0) + 1}); {note}."
    m["revision"] = m.get("revision", 0) + 1
    manifest_path.write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"moved {new_file.name} -> {dest_rel}; manifest revision {m['revision']}; frame {frame}")


if __name__ == "__main__":
    main()
