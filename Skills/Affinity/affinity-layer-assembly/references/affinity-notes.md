# Affinity API notes

Lessons from real runs. Add to this after each session.

## Verified 2026-10-06 (HKIA 70th package, 8 layers, 3 groups, 0.000 px error)

- **New pixel document:** `NewDocumentOptions.createDefault()`, `units = UnitType.Pixel` (from `affinity:common`), `dpi`, `width`, `height`, `rasterFormat = RasterFormat.RGBA8` (from `affinity:raster`), then `Document.create(opts)`. Setting `opts.colourProfile = ColourProfile.getDefaultForFormat(...).handle` threw "expected ColourProfileHandle", so leave the default (RGB) profile.
- **Named group:** `AddChildNodesCommandBuilder.create()` (`/commands.js`), `setInsertionTarget(doc.currentSpread)`, `addContainerNode(ContainerNodeDefinition.create(name))` (`/nodes.js`), `cmd = createCommand(false)`, `doc.executeCommand(cmd)`, `group = cmd.newNodes[0]`. Shows as a named layer in the Layers panel.
- **Image layer:** `Bitmap.loadFromFile(absPath, RasterFormat.RGBA8)` (`Bitmap` comes from `/rasterobject.js`), `def = ImageNodeDefinition.create(fmt); def.bitmap = bm;`, then a builder with `setInsertionTarget(group)` and `addImageNode(def)`. Use **ImageNode**, not RasterNode: its `getExactSpreadBaseBox()` is the full bitmap including transparent margins (no alpha trim).
- **Exact frame:** `Transform.createTranslate(f.x, f.y).multiply(Transform.createScale(f.width/box.width, f.height/box.height)).multiply(Transform.createTranslate(-box.x, -box.y))` applied with `DocumentCommand.createTransform(selection, xf)`. Decimal and negative coordinates work.
- **Order:** nodes added to a container stack bottom to top in insertion order, and containers added to the spread stack the same way. Insert back to front.
- **Name:** `node.descriptionInterface.setUserDescription(name)`; read back with `node.description`. List with `doc.layers` and `group.children`.
- **Save:** `doc.saveAs(path + '.af')`.
- **PNG export:** `FileExportOptions` and `FileExportArea` come from `/document.js` (not exportconfig.js). `doc.export(path, FileExportOptions.createWithPresetName('PNG'), FileExportArea.createForWholeDocument())`. Preset names are localised (this machine is Chinese), but `PNG` exists as is.
- **Clear a test document:** `doc.selectAll(false); doc.deleteSelection()` did not remove top-level containers. Instead: `sel = Selection.createEmpty(doc)`, `sel.addNode(n)` for each of `doc.layers`, then `doc.executeCommand(DocumentCommand.createDeleteSelection(sel))`.
- **Render:** `render_spread` with `doc.sessionUuid`, spread 0.
- Files must be on the Desktop for Affinity's filesystem access.

## Update mode, verified 2026-10-06 (HKIA logo swap, 0.000 px error)

- Find the open document: `Document.current.filePath` gives the .af path. Check it's the right file before editing. Opening a closed .af is still untested (try `Document.load(path)` / `LoadDocumentOptions` in `/document.js`).
- Find the old layer by name: loop `doc.layers` and each container's `children`, matching `c.description`.
- Replace: add the new ImageNode into the same container (same calls as the build), transform it onto the frame, then `DocumentCommand.createMoveNodes(sel, oldNode, NodeMoveType.After, NodeChildType.Main)` (`NodeMoveType` and `NodeChildType` from `affinity:dom`; keys are Before, After, Inside), delete the old node with `createDeleteSelection`, and rename the new one to the old name.
- `NodeMoveType.After` puts the new node directly above the old one (`children` lists bottom to top). Confirmed 2026-10-06 in a 3-child group: the order after deleting the old node was unchanged.
- Save in place with `doc.save()` (verified). Export to a temporary PNG, diff it against the existing preview (the changed bounding box should be only the replaced layer's area), then move it over the preview.
- Several documents may be open: `Document.all` lists them and `Document.current` is the front one. `filePath` can read back as undefined, so identify the right document by `sessionUuid` plus its layer names/boxes, and guard every write script with a sessionUuid check.
- Untitled new image nodes read back with a localised default name (e.g. `图像`), so match by node reference, not by name, before renaming.
- `doc.filePath` read back as undefined again; `doc.saveAs(<same .af path>)` overwrote the file correctly.

## Verified 2026-10-06 (HKIA-KV package, 6 layers, 3 groups, 0.000 px error)

- The handoff can name a different output folder (here `assembly/`, not `affinity-output/`). The handoff wins: `doc.saveAs` and `doc.export` into a new subfolder on the Desktop worked. The plan and generated script still go in `affinity-output/`.
- Export vs preview.png: mean diff about 1.2/255; worst 1/8 grid cells about 3.7/255, around fine sculpture detail. That's normal resampling noise for 1672 px assets scaled to 3314 px.

## Verified 2026-10-06 (BFAI IG page 1: new page in an existing multi-page .afdesign, 23 layers, 0.000 px error)

- Add to a copy, never the master: `cp` the .afdesign on disk first, then `Document.load(path)`. The open document's path is `doc.path` (`doc.filePath` is undefined); `doc.title` gives the file name.
- `doc.layers` iterates **all spreads**, so a 2-page doc looks like duplicated groups. Use `doc.spreads.at(i).children` / `doc.currentSpread.children` per page.
- **Artboards cannot be added to a page-based (multi-page) document**: `createAddArtboard` → COMMAND_FAILED.
- **No API to add a page/spread** (checked DocumentCommand, DocumentApi, DocumentNodeApi, SpreadNodeApi). Workaround: computer-use, Affinity menu 文档 → 页面 → 新建 (Ctrl+Shift+PageDn) inserts an empty page after the current one and makes it current. Then resize just that page: `doc.setSpreadSizeWithAnchor(doc.spreads.at(i), w, h, SpatialAnchor.TopLeft)` (px in a pixel-unit doc; other pages keep their size).
- Build into a specific page by making it current and passing `newDocument: false`; guard the script by sessionUuid + empty spread + expected size. `doc.layers.length` check in the template still works (counts all spreads).
- Save in place with `doc.save()`. Export one page: `doc.export(path, FileExportOptions.createWithPresetName('PNG'), FileExportArea.createForCurrentSpread())` → exactly the page size (1080x1350), RGBA.
- Export vs preview: mean 3.4/255, all on glyph edges of the heavily downscaled swipe-text PNG (2087→849 px): resampling, not placement.

## Verified 2026-10-06 (BFAI IG page 2: 4th page added to a copy of the carousel, 12 layers, 0.000 px error)

- To insert after a given page: `doc.executeCommand(DocumentCommand.createSetCurrentSpread(doc.spreads.at(i)))`, then menu 文档 → 页面 → 新建. The new page **inherits the current page's size** (1080x1350 here), so no resize was needed; still verify.
- With two documents open as tabs, click the target tab before using the menu, then confirm via API that only the intended document's `spreadCount` went up.
- If the user moves a folder while a document is open, `doc.path` keeps the old path. Work from a fresh on-disk copy (`cp`, then `Document.load`) instead of saving the stale window.
- QR check: OpenCV `cv2.QRCodeDetector().detectAndDecode(img)` decodes the final export (pyzbar/zxingcpp not installed). Normal PNG export of a 1154→480 px QR decoded fine; no sharp-export option was needed.

## Verified 2026-10-07 (HKIA-layer-package rev 2, 8 layers, 6 groups, 0.000 px error)

- **Export right after the build can be incomplete.** The first `doc.export` in the same script as `saveAs` (straight after building) gave a PNG with the water ImageNode mostly missing (only a sliver at the bottom), while `render_spread` looked right. A second `doc.export` in a later script call was correct. Always diff the export against preview.png; if a whole layer region is off, re-export in a separate call before investigating anything else.
- **A layer file can change after the manifest is written.** Here `layers/skyline.png` was swapped for a full-canvas 2172x724 image 3 minutes after the manifest (the prep script reported `PROBLEM: file is [2172,724], manifest says 2172x460`). Compare file mtimes with manifest.json and composite the options in Pillow before asking the user. The user chose a uniform fit to the old frame's width with the same bottom (waterline). The manifest was updated (backup in affinity-output/manifest.before-skyline-fit.json).
