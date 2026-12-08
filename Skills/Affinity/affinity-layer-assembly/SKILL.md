---
name: affinity-layer-assembly
description: Assemble a GPT-generated layer package (handoff.txt + manifest.json + layers/ + update/) into a layered native Affinity document through the Affinity MCP API, or replace layers in an existing assembly with new files from the update/ folder. Use when the user shares a layer package folder, pastes a GPT handoff message about assembling layers in Affinity, or asks to swap updated elements into an Affinity design.
---

# Affinity layer assembly

A GPT skill splits a flat design into image layers and writes a package. Your job is to rebuild it in Affinity, layer by layer, exactly as `manifest.json` says, then save it, check it and report honestly.

## Package format (written by the GPT skill)

```
<package>/
  handoff.txt        GPT's message: read it fully. Its explicit instructions win.
  manifest.json      schema 1.0: canvas, groups, layers (authoritative placement)
  layers/            layer PNGs
  update/            newer revisions (e.g. skyline-r2.png) and new drop-ins
  preview.png        composite of the manifest, the target for your check
  comparison.png     source vs reconstruction (info only)
  source/            original flat artwork (info only)
  verification.json, prompts.json   provenance (info only)
  affinity-output/   where you save results
```

Manifest layer fields: `id`, `name`, `group_id`, `file` (relative to package root), `asset_size` (intrinsic px), `frame` {x, y, width, height} in document px, `anchor` top-left, `z_index` (higher = in front), `opacity`, `blend_mode`, `visible`, `rotation_deg`.

## Step 0: Affinity must be open first

Before anything else, call `mcp__Affinity__list_sdk_documentation` (load Affinity tools with ToolSearch query `Affinity` if needed).
- If it errors with "not running or MCP is not enabled": stop and ask the user: "Please open Affinity and turn on MCP in Settings, then tell me when it's ready." Do nothing else until they reply, then check again.
- If it works, continue without asking.

## Step 1: Read the package

1. Read `handoff.txt` in full. Note the output folder, file names, superseded files and any "do not" rules.
2. Run the prep script (needs Python with Pillow):
   ```
   python ~/.claude/skills/affinity-layer-assembly/scripts/prepare_package.py "<package>"
   ```
   It writes `affinity-output/assembly-plan.json` and prints the build order, superseded files, and the state of `update/`.
3. If it prints any `PROBLEM`, stop and tell the user before building.
4. If it lists `NEW, not in manifest` files in `update/`, the user has dropped in replacements the manifest doesn't know about. Ask which layer each replaces (offer the `possible targets`), unless the user already said so.
5. Look at `preview.png` so you know what the result must look like.

## Step 2: Affinity API (every session)

1. Read the `preamble` topic with `mcp__Affinity__read_sdk_documentation_topic` (required before `execute_script`).
2. Read `references/affinity-notes.md`. It holds the verified calls; don't re-research them.
3. Only for something not in the notes: `mcp__Affinity__search_sdk_hints`, then the docs.

## Step 3: Build (tested, 0.000 px error on the HKIA package)

1. Generate the script from the plan:
   ```
   python ~/.claude/skills/affinity-layer-assembly/scripts/make_affinity_script.py "<package>" --new-document
   ```
   It writes `affinity-output/affinity-assemble.js` (template: `scripts/affinity-assemble.template.js`).
2. Read that file and pass its full contents to `mcp__Affinity__execute_script`. It creates the document, builds groups and layers back to front, and prints a JSON report with each layer's placed box and `maxError`.
3. Check the report: no `errors`, every `maxError` < 0.5, layer count matches. Note the `session` uuid for rendering.
4. If any manifest layer has opacity ≠ 1, a blend mode other than normal, rotation ≠ 0, or no group, the template doesn't handle it yet: apply it in a follow-up script and add support to the template.

What the build does, for reference:

- New document at `canvas.width` × `canvas.height` pixels. If `dpi` is null, use 300 for physical size and say so. Colour sRGB unless the manifest says otherwise (`unknown` → sRGB, report it).
- Create the groups from `groups`, named exactly, ordered back to front.
- Place each layer in ascending `z_index` (back to front) inside its group:
  - Use the manifest `file` path only. Never import files listed as superseded.
  - Name the layer exactly `name`.
  - Set its bounds to `frame` explicitly: top-left at (x, y), size width × height. Decimal and negative values are intentional. Do not rely on embedded DPI, do not auto-trim transparency, do not fit the visible shape to the frame.
  - Opacity, blend mode, visibility and rotation from the manifest (normally 1, normal, visible, 0).
  - Keep it as an embedded raster image. Text stays as images.
- After placing, read every layer's bounds back from Affinity and compare with `frame` (tolerance 0.5 px). Fix any that differ.

## Step 4: Check

1. `mcp__Affinity__render_spread` (session uuid, spread 0) and compare with `preview.png`: positions, sizes, stacking, nothing missing or doubled.
2. List `doc.layers` and each group's `children` names; confirm they match the manifest order.

## Step 5: Save and report

- Save the native document and a full-size PNG export into `affinity-output/` (calls are in the notes). Use the file names the handoff gives; otherwise `<package-folder-name>.af` and `<package-folder-name>-preview.png`.
- Compare the export with `preview.png` using Pillow (mean absolute difference per channel and the worst grid cells). About 1/255 is resampling noise. A high value in one region means a misplaced layer.
- Add any new API lessons to `references/affinity-notes.md` and `mcp__Affinity__add_sdk_hint`.
- Report to the user: saved paths; groups and layers built; superseded files skipped; anything from the manifest's `unresolved` list worth knowing (briefly); any operation that failed or was approximated. Never claim success for a step you couldn't verify, and never flatten layers to hide a problem.

## Update mode: replace layers in an existing assembly

Use when the user says new or fixed elements are in `update/` (e.g. "I put a new logo in the update folder").

The package is a single living version. Work on the existing Affinity file and save over it, with no `-r2` copies. Once a replacement is in Affinity, the new file moves out of `update/` into `layers/` and replaces the old element there. `update/` ends up empty, and `manifest.json` describes the current design.

1. Step 0, then run the prep script to see what's new in `update/`.
2. Match each new file to the layer it replaces. Use the user's words, then the file name, then the `possible targets`. If unsure, ask.
3. Compare old and new files (Pillow: size, alpha bounding box, and both composited on a mid-tone background, viewed). Ask the user about visible design differences such as a different colour. Never recolour without asking.
4. Get the frame (changes nothing on disk):
   ```
   python ~/.claude/skills/affinity-layer-assembly/scripts/apply_update.py "<package>" <layer_id> update/<file> --plan
   ```
   Same-size files keep the old frame. Differently cropped files are fitted into the old layer's visible area (uniform scale, centred), and it prints the edge shift to tell the user.
5. Use the existing document in `affinity-output/` (normally `<package-folder-name>.af`). Check `Document.current.filePath` first; it's often still open. If it isn't open, open that file. Don't create a new document.
6. Replace the layer in Affinity (calls are in the notes): load the image from `update/<file>`, put it in the same group at the same stacking position with the same name, apply the planned frame, delete the old layer, and check that `maxError` < 0.5 and the group's child order is unchanged.
7. Render and check, then **save over the same file** (`doc.save()`, or `doc.saveAs(<same path>)`). Export the PNG over `<package-folder-name>-preview.png`. Before overwriting it, diff the new export against the previous one: only the replaced area should change.
8. Only after the save succeeds, commit the files:
   ```
   python ~/.claude/skills/affinity-layer-assembly/scripts/apply_update.py "<package>" <layer_id> update/<file> --commit
   ```
   This moves the file to `layers/<old file name>` (overwriting the old element), removes it from `update/`, and updates the manifest's file, asset size, frame and provenance, adding 1 to the revision. If Affinity failed, don't commit: leave `update/` as it is and report.
9. Report: which layers were replaced, the edge shift, the saved file, and that `update/` is now empty (or what remains in it).
10. If the prep script reports `PROBLEM: file missing` for manifest files, update mode isn't blocked, because the .af has the images embedded. Tell the user a fresh rebuild would fail until those files are restored.

## Rules

- Don't regenerate, retouch, recolour or redraw any asset. Use the supplied files only.
- Coordinates are document pixels, top-left anchored, Y down.
- Global stacking order beats group convenience. If groups would break it, ask.
- Unsupported operation → say so plainly and suggest the closest working alternative.
