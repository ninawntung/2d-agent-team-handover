"""Turn assembly-plan.json into a ready-to-run Affinity script.

Usage:
    python make_affinity_script.py <package_dir> [--new-document] [--out <script.js>]

Reads <package>/affinity-output/assembly-plan.json (from prepare_package.py),
fills affinity-assemble.template.js and writes
<package>/affinity-output/affinity-assemble.js. Pass the file's contents to
mcp__Affinity__execute_script.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(2)
    root = Path(args[0]).resolve()
    plan = json.loads((root / "affinity-output" / "assembly-plan.json").read_text(encoding="utf-8"))
    by_id = {l["id"]: l for l in plan["layers"]}
    groups = []
    for g in plan["groups"]:
        groups.append({
            "name": g["name"],
            "layers": [{k: by_id[i][k] for k in ("name", "frame", "opacity", "visible", "rotation_deg")}
                       | {"file": by_id[i]["file_rel"]} for i in g["layer_ids"]],
        })
    data = {
        "root": root.as_posix(),
        "newDocument": "--new-document" in args,
        "canvas": {"width": plan["canvas"]["width"], "height": plan["canvas"]["height"], "dpi": plan["canvas"].get("dpi")},
        "groups": groups,
    }
    script = (HERE / "affinity-assemble.template.js").read_text(encoding="utf-8")
    script = script.replace("__PLAN__", json.dumps(data, ensure_ascii=False))
    out = Path(args[args.index("--out") + 1]) if "--out" in args else root / "affinity-output" / "affinity-assemble.js"
    out.write_text(script, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
