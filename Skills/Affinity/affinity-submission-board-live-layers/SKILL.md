---
name: affinity-submission-board-live-layers
description: Place a finished Affinity design (roll-up, banner, poster, social post) into a submission board or presentation board in Affinity by copying the actual live layers from the source .af file (vectors, text, images, groups), never by exporting a flattened PNG/JPG and placing that. Use when the user asks to put, update or replace a source design on a submission board, presentation board, mock-up board or comparison sheet in Affinity.
---

# Submission board: copy live layers, never a flattened export

The board must contain the real, editable layers from the source file: text stays text, vectors stay vectors, images keep their native resolution, group names and hierarchy survive. A flattened PNG/JPG on the board is wrong even if it looks the same: it loses sharpness when printed, cannot be edited, and hides which source version it came from.

Forbidden: `doc.export(...)` of the source to PNG/JPG/PDF and placing that file on the board; screenshots; render_spread images. Exporting is allowed only for verification previews, which you delete afterwards.

## The user names the grouped product: use it exactly as prepared

The user prepares the design as one **grouped product** (typically the design group plus its trim line, e.g. `分组` › [`分组` design, `Trim line ...`]) and tells you where it is ("the grouped product in artboard 2", a group name, a file).
- **Ask, never guess.** Its location changes from job to job. Never assume a fixed artboard (not "artboard 2") or pick a similar-looking group, an earlier copy already on the board, or loose layers. If the user has not said which group to use, ask before placing anything.
- **Place it as-is.** Duplicate or copy that exact group and only scale and move it. Do not rebuild it, ungroup it, hide its trim line, clip it to the trim, or restyle it. The bleed shows outside the trim line on the board, and that is intended.
- **Reference = its trim line.** `k = frame.width / trimLine.width`, and map the trim line's box onto the frame.
- **Cut to the artboard size (trim + bleed), never to the trim.** In the print artboard, the artboard edge hides anything that overhangs it. On the board nothing does, so an oversized background or an element running off the edge would show past the bleed.
  - After scaling, compute the artboard box on the board: the trim line's box grown by `bleed × k` on every side, where bleed = (source artboard size − trim size) ÷ 2 per axis. Example: 10 mm at 1:10 = 1 mm.
  - Add a no-fill, no-stroke rectangle ShapeNode at that box. Name it `<product> artboard size (trim + bleed)`.
  - Move the grouped product inside it with `createMoveNodes(sel, clipRect, NodeMoveType.Inside, NodeChildType.Main)`. This keeps its spread position and the group stays intact inside the clip.
  - Before clipping, list any of the group's children whose `getExactSpreadBaseBox()` extends past that box, and report them (e.g. the background overshooting by 7.5 mm at the top).
  - Verify that the clip's bounds equal trim ± bleed×k within 1 px, and that the trim line stays visible.
- **Scale strokes too.** `createTransform` does not scale stroke weights, so a 2 pt trim line at full size stays 2 pt on the board and looks heavy. After scaling, set each stroked node's `lineWeightPts = originalPts * k` (e.g. 2 pt at 1:10 → 0.2 pt), and redo this whenever the scale changes.
- **Scale is always 1:10.** Never change it to make the design fit, and never ask which scale to use. Use another scale only if the user explicitly names one for that job.
- **Choose the paper size yourself, without asking.** Use the smallest landscape ISO A size (A3 420 × 297, A2 594 × 420, A1 841 × 594, A0 1189 × 841 mm) where the 1:10 design fits with room for the layout:
  - width needed = design width ÷ 10 + 2 × 50 mm (side margins plus the height dimension line)
  - height needed = design height ÷ 10 + about 220 mm on A3, scaled by the board ratio on larger sizes (header, width dimension line, info sections, footer)

  Example: 4206 × 1219 mm → 420.6 × 121.9 mm at 1:10. That doesn't fit A3, so use A2.

  For a near-square design (width ÷ height under about 2), don't stack the info sections under the design, because that height rule would wrongly push the board to A0. Put them in a column to the right of the design instead: design at left margin + 35 mm, info column starting about 30 mm right of the design, notes in the column too. Then the size check is: width = design width ÷ 10 + 2 × 50 mm + about 200 mm for the column; height = design height ÷ 10 + header and footer (about 120 mm on A2). Example: 3010 × 2175 mm → 301 × 217.5 mm at 1:10, which fits A2 with a side column.

  Use portrait only when the design is taller than it is wide. Above A0, tell the user and propose a custom size. Report the chosen size and why in one line.
- **Laying out the chosen size.** Create or resize the board artboard to that size with `SpatialAnchor.TopLeft`. Size the background rectangle to the full board. Base text sizes, line weights and margins on A3 (title 20 pt, section headings 10 pt, body 8 pt, small 7 pt, margin 15 mm, rules 0.25–0.5 mm), multiplied by the board ratio (A3 → A2 = √2, A3 → A1 = 2). Centre the 1:10 design horizontally under the header. Build the dimension lines around it. The scale label reads `<size> 提交板　比例 1 : 10`.
- **Same file:** `srcGroup.duplicate()` creates the copy in the source artboard. Move it onto the board with `createMoveNodes(sel, nodeOnBoard, NodeMoveType.After, NodeChildType.Main)`, then transform it. Check that the source artboard's child count is back to its original value.
- Artboard indexes in `d.artboards` change when artboards are resized or reordered. Find artboards by `description` (e.g. '画板2'), not by index.
- **Check the bleed on all four sides** after placing it. Measure the background rectangle against the trim line (left, top, right and bottom gaps ÷ scale, in full-size mm). On the board nothing clips the background, so any unevenness is visible even when the print artboard looks correct. For example, a 矩形 drawn 4231 × 1250 mm gave 9.85 / 17.5 / 15.2 / 13.6 mm instead of 10 mm. Report the four numbers. If they're uneven, ask before resizing the user's rectangle. Once approved, map it with Translate·Scale·Translate onto trim ± bleed in every copy (print artboard, grouped product, board copy).
- When the board also holds a hidden older copy, find nodes inside the named group, not by searching the whole artboard. A flat search can hit the hidden copy first.
- If an older copy of the design is already on the board, rename it with a suffix such as `(舊版 - hidden)` and hide it. Put the new group directly above it.
- The board's information text (title, specs, notes) can stay live text unless the user asks for curves. Ask which language they want, and default to Traditional Chinese for this Hong Kong user when they ask for Chinese.

## Step 0: Setup

1. Load Affinity tools (ToolSearch `+Affinity`), read `preamble` with `mcp__Affinity__read_sdk_documentation_topic`.
2. Both documents must be open in Affinity: the source `.af` and the board `.af`. Open missing ones with `Document.load(path)`.
3. Cross-document copy needs the Edit menu (there is no SDK call that copies nodes between documents). Load computer-use tools (ToolSearch query `computer-use`, max_results 30) and `request_access` for the Affinity app. If the user does not allow computer use, use the fallback at the end.
4. Never save over either file without the user's go-ahead. If the board needs a new version, `saveAs` a new version number.

## Step 1: Inspect both documents

```js
const { Document } = require('/document.js');
for (const d of Document.all) console.log(d.title, d.path, d.dpi, d.format.value, d.widthPixels, d.heightPixels);
```

- Source: list its top-level layers (`d.currentSpread.children`, or one artboard's `children`) with names, visibility and `getExactSpreadBaseBox()`. Copy only visible layers of the artboard that is being presented.
- Board: find the frame where the design goes (an existing placeholder rectangle, a previous version of the design, or a frame the user names). Record it in board spread px `{x, y, width, height}`. If an old version sits there, note its name and stacking position so the new one replaces it in the same place.

## Step 2: Copy from the source

1. Select the source layers in a script:
   ```js
   const { DocumentCommand } = require('/commands.js');
   const { Selection } = require('/selections.js');
   const s = Selection.createEmpty(src); for (const n of layersToCopy) s.addNode(n);
   src.executeCommand(DocumentCommand.createSetSelection(s));
   ```
2. Bring the source document's tab to the front (click its tab; take a screenshot first to find it).
3. Use the **Edit menu › Copy** item, not Ctrl+C. Keyboard shortcuts can land in Affinity's Canva AI prompt box when that panel has focus. Take a screenshot, zoom on the open menu to find the item; on this user's Windows Affinity 3.3.1 with the Chinese UI and a maximised window, 编辑 › 复制 was at about (40,118) screen px, but always check the zoomed menu first.

## Step 3: Paste into the board

1. In a script, clear the board selection first (`createSetSelection(Selection.createEmpty(board))`), otherwise the paste lands inside the selected container.
2. Bring the board tab to the front and use **Edit › Paste › Paste** (编辑 › 粘贴 › 粘贴). If Paste is greyed out, the Copy click missed: go back and copy again.
3. The pasted layers arrive as the top layer(s), keeping names, hierarchy and vectors, at the source's physical size (e.g. 800 mm stays 800 mm in the board's DPI). Very different DPIs scale the pasted size (a 25.4 dpi source pasted into 300 dpi arrives about 11.8× larger); always rescale as below rather than trusting the arrival size.

## Step 4: Fit to the frame

1. Identify the pasted nodes (new top-level nodes after the paste; compare names and child counts before/after; do not compare handles).
2. Pick a reference layer whose bounds equal the source page (a full-page background is ideal). Uniform scale `k = frame.width / ref.width` (check that `frame.height / ref.height` agrees; if the aspect differs, fit inside and centre, and tell the user).
3. Group the pasted layers if they are several (keep the source name, e.g. `BFAI Roll-up 800x1800 (live layers, from v002)`), then transform:
   ```js
   const { Transform } = require('/geometry.js');
   const xf = Transform.createTranslate(frame.x, frame.y)
     .multiply(Transform.createScale(k, k))
     .multiply(Transform.createTranslate(-ref.x, -ref.y));
   board.executeCommand(DocumentCommand.createTransform(selOfPasted, xf));
   ```
4. Clip to the frame so bleed or overhanging art does not spill: add a no-fill rectangle ShapeNode at the frame (`ShapeNodeDefinition.create(ShapeRectangle.create(), new Rectangle(x,y,w,h), FillDescriptor.createNone(), FillDescriptor.createNone(), LineStyleDescriptor.createDefault(0), FillDescriptor.createNone())` added with `AddChildNodesCommandBuilder`), then `createMoveNodes(selOfPasted, clipRect, NodeMoveType.Inside, NodeChildType.Main)` (enums from `affinity:dom`). Moving nodes inside keeps their spread position.
5. Replacing an old version: put the new group directly above the old one (`createMoveNodes(sel, oldNode, NodeMoveType.After, NodeChildType.Main)`), then hide the old one (`createSetVisibility`) rather than deleting it, unless the user asks to delete.
6. Note: scaling a container also scales its children. If you later resize only the clip frame, re-apply the children's intended transform.

## Step 5: Verify (always)

- Structure: the board now contains the source's layer names and node types (FrameTextNode/ArtTextNode, PolyCurveNode, ImageNode, groups), not a single ImageNode/RasterNode of the whole design. Print the tree of the new group and compare counts with the source.
- Visual: export the board area to a temporary PNG in a separate script call, compare with an export of the source (resize to the same width), then delete the temporary files.
- Placement: `getExactSpreadBaseBox()` of the clip equals the frame within 1 px.
- Report: what was copied (layer names/count), source file and version, frame position and scale, what was hidden or replaced, and that nothing was flattened. Remind the user the board is not saved unless you saved a new version.

## Fallback when the clipboard route is impossible

Rebuild natively in the board: for vectors, clone each source PolyCurve (`node.polyCurve.clone()`), apply `T.multiply(node.baseToSpreadTransform)` and add with `PolyCurveNodeDefinition.create(pc, node.brushFillDescriptor, ...)`; for images, load the original image files (not exports) with `Bitmap.loadFromFile` and `ImageNodeDefinition`; for text, recreate frame/art text with the same font, size and content. Tell the user this route was used and which items could not be rebuilt exactly. Still never place a flattened export of the whole design.
