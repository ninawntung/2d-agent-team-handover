---
name: affinity-photo-prop-diecut
description: Draw die-cut lines (red cut contours) around photo props, stickers, cut-out signs or KT/foam-board shapes in Affinity, in the user's approved style - an even ~10 mm white border that follows the artwork silhouette, smooth rounded curves, narrow gaps filled, and wavy top/bottom stretches straightened. Use when the user asks for a die-cut, diecut, cut line, cut contour, 刀模 / 刀线, or a white border outline for props on a submission board or print file, or asks to redo, simplify or adjust existing die-cut lines.
---

# Photo prop die-cut lines in Affinity

Approved on the BFAI Photo Props Submission Board (Oct 2026), after the user rejected two simplified-polygon versions and asked to follow a Taobao-style reference of 40 cm team-building props (团建 photo props).

## The approved style

What the reference shows, and what the user signed off:

- **Even white border around the artwork silhouette**, about **10 mm at finished size** for props around 40 cm long. The reference measured about 9 px border on about 330 px props, which is 10-11 mm. The cut is an offset of the artwork shape, NOT a simplified polygon and NOT a rounded rectangle.
- **Follows the shape**: protrusions (ears, joysticks, thumbs, crowns) keep their own bump in the outline.
- **Narrow gaps and inner notches filled** with smooth curves (between letters, under ears, between an icon and text). The piece must be one solid shape with no thin slivers.
- **Rounded corners** everywhere (fillet about 6 mm on top of the 10 mm offset rounding).
- **Top and bottom straightened**: any wavy, roughly level stretch along the top or bottom (letter bumps) becomes ONE straight horizontal line, pushed outward so the border only gets wider. Big steps stay (puppy ears higher than text, a smaller second text line). The user chose this over "one flat line across the whole width".
- **Clearance**: the line is at least 9 mm from the artwork everywhere.
- **Line format**: red RGB(255,0,0), 0.5 pt stroke, no fill, editable vector, named `Diecut_<n>`, placed inside its prop's group so it moves with the prop.

Rejected looks (do not go back to them unless asked): a heavily simplified polygon with 10-14 corners and big 20 mm radii (left awkward white areas and straight cuts across shapes), and a 7 mm border with many wiggles.

Sizes: the labelled size on the board is the ARTWORK size; the cut piece is about 2 x offset larger (e.g. 400 mm artwork -> ~419 mm cut). Mention this, and ask before shrinking art so the whole piece fits a size.

## Workflow

1. Load Affinity tools (ToolSearch `+Affinity`) and read `preamble`. Find the document in `Document.all` and use its `sessionUuid` (the app's current document can change while you work).
2. Inspect the board: each prop is usually a top-level group (`Prop_01` ...) with a title, a size label and one ImageNode. Images may be transparent PNGs OR opaque with a white background; the mask handles both.
3. Run `scripts/dump_masks.js` via execute_script (set `DOC_SESSION`, `PROP_PATTERN`). It writes `<group>.pgm` masks + `meta.json` to `Desktop/_diecut_tmp` (Affinity can only write to the Desktop).
4. Run the outline builder (cv2 + numpy needed):
   ```
   python -I scripts/diecut.py C:/Users/<USERNAME>/Desktop/_diecut_tmp C:/Users/<USERNAME>/Desktop/_diecut_tmp/out
   ```
   Defaults are the approved style. `--preview-scale 0.2` is for boards showing props at 20% (1:5); use `1` for a full-size print file. Write outputs to a short path: very long Windows paths make cv2/json writes fail.
5. Read `out/sheet.png` to check every outline before touching the board. Check the printed clearance is >= `--min-clear` for every prop.
6. Run `scripts/draw_diecuts.js` (set `DOC_SESSION`, `PROP_PATTERN`). It deletes old `Diecut_*` lines and draws the new ones.
7. `render_spread` to verify, then delete `Desktop/_diecut_tmp`. Do not save the .af unless asked; tell the user to Ctrl+S.
8. Report: approach in one line, a table of cut sizes per prop, and anything to confirm with the printer (min border, min corner radius, cut-line spot colour / layer name such as CutContour).

## Tuning knobs (finished mm)

| Want | Change |
|---|---|
| Wider/narrower white border | `--offset` (keep `--min-clear` about offset - 1) |
| Fill bigger gaps / smoother text edges | raise `--bridge` (22 default; 12 follows letters more closely) |
| Fewer wiggles overall | raise `--eps` a little (1.0 default) |
| Straighten more / less of top and bottom | `--flat-span` (10), `--flat-len` (25), `--flat-slope` (0.12); `--flat-span 0` turns it off |
| Rounder corners | `--radius` (6 default); large radii push the line outward automatically to keep clearance |

To redo a single prop, set `PROP_PATTERN` to that group (e.g. `/^Prop_07$/`) in both JS scripts.

## Gotchas

- `DocumentCommand` comes from `/commands.js`, not `/document.js`.
- Replace label text with `Selection` + `addSubSelectionForNode(node, TextSelection.create(node.storyInterface.storyRange))` + `DocumentCommand.createSetText`; formatting is kept.
- `File.readAll` returns a Buffer; build the string from `buf.array` bytes (JSON is ASCII).
- `render_selection` shows the current viewport, not a zoom to the selection; use the contact sheet for close checks.
