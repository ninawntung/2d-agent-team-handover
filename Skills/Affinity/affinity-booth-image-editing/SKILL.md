---
name: affinity-booth-image-editing
description: Make a booth / exhibition stand / interior 3D render look realistic in Affinity - apply the Photoshop-style colour grade (16-bit, Exposure, Offset/Gamma, Brightness/Contrast, Vibrance, LUT look) as adjustment layers, put the booth into an exhibition-hall background, and add realistic people (cutouts or Affinity AI people) at the right scale with soft contact shadows, colour matching and furniture/counter overlays so they stand behind objects. Use when the user asks to make a booth render more attractive or realistic, add people / entourage / 人物配景 to a render, fix people that look pasted on or floating, put someone behind a reception counter or chairs, add a background behind a booth, or copy a tutor's Photoshop render retouch in Affinity.
---

# Booth render retouch in Affinity (grade + background + people)

Approved on the SMARTWATER booth (`booth test 6/Booth/03 Render/front.png`, Dec 2026). The user compared against a tutor demo (dark hall, spotlit cars, people taking photos) and iterated until people no longer looked pasted or floating.

## 0. Setup

- Load Affinity tools (ToolSearch `+Affinity`), read `preamble`. Re-read it whenever a call says it has not been read (the MCP reconnects after long jobs).
- `Document.current`, note `sessionUuid` for `render_spread`. List top-level layers with descriptions and `getExactSpreadBaseBox()` first: the user often moves/deletes layers between turns. Never assume old positions.
- Affinity can only read/write files on the Desktop: put helper PNGs in the render's own folder.
- Name every layer you add (`descriptionInterface.setUserDescription`). Do not save the .af yourself; the document is often still `front.png`, so remind the user to **File > Save As .af** (saving as PNG flattens everything).

## 1. Colour grade (the tutor's Photoshop recipe)

Run `scripts/grade_layers.js`. It converts to RGBA16 and adds top-level adjustment layers (they affect everything below, so people placed BELOW them get the same grade):

| Photoshop | Affinity layer |
|---|---|
| Image > Mode > 16 Bits | `DocumentCommand.createConvertDocumentFormat(RasterFormat.RGBA16)` |
| Exposure +0.34 | Exposure 0.34 |
| Offset -0.0178 / Gamma 0.87 | Levels: blackLevel 0.0178, gamma 1/0.87 (SDK Exposure has no offset/gamma) |
| Brightness 6 / Contrast -28 | Brightness/Contrast 0.06 / -0.28 (range -1..1) |
| Vibrance +41 / Saturation +20 | Vibrance 0.41 / 0.20 |
| Color Lookup Kodak 5218/2383 | No SDK LUT layer, and the .cube ships only with Photoshop: Split Toning stand-in (shadows hue 190 deg sat 0.18, highlights 35 deg sat 0.14). Tell the user they can swap in Layer > New Adjustment > LUT with the real .cube. |

## 2. Background (biggest realism gain)

A booth on transparency never looks real. Generate a hall with `doc.generateImage(prompt)`:
- Prompt for a **large EMPTY open carpet floor in the centre/foreground, booths only far away on both sides, dark truss ceiling with spotlights, elevated three-quarter camera, shallow depth of field, no text**. The first try put a lit booth right behind ours ("the booth is on another booth") - always check and regenerate if a booth sits where ours stands.
- Generate several at once and compare on a contact sheet (tile them at ~380 px, render, pick).
- Scale to cover the page width, place so the hall horizon roughly matches the render's, move to the bottom, add children: Gaussian blur radius 3 and Brightness -0.1 / Contrast -0.08.
- Do NOT add a dark shadow around the booth platform: the user said the booth floor is flat on the ground.

**generateImage gotchas:** it runs asynchronously and inserts into the CURRENT SELECTION if one exists (results landed inside a shadow shape). Clear the selection first (`createSetSelection(Selection.createEmpty(d))`), and after the script, list children recursively to find nodes described by the prompt text. Never rename "the last child" right after calling it.

## 3. People

### Choosing them
Natural, busy people beat posed catalogue photos: someone taking a phone photo in the foreground aisle (cut by the frame edge is fine), two visitors chatting, someone reading a poster (seen from behind), a receptionist working at the laptop. Generate with `doc.generateImage` ("full body ... natural candid pose ... slightly elevated camera angle ... plain flat light grey seamless studio background, whole body including feet visible"), then for each: scale to ~1024 px, `rasteriseObjects`, select only it, `removeBackground()`, verify the box shrank. Background removal also strips baked-in props (a poster next to the reader). Check faces/hands at 100% before client use.

### Scale (perspective)
Measure scale **at the same depth** as the person, from a known object there: reception counter ~1.1 m, lounge chair ~0.8 m, booth height (e.g. 4400 mm) only for people right beside that column. Scale grows roughly linearly with the floor y of the feet; fit a line through two references (e.g. 208 px/m at y 844, 266 px/m at y 1000 on a 1600x1091 doc). Heights: men 1.70-1.75 m, women ~1.62 m. Anchor transforms at the feet (box bottom-centre).

### Stacking
Hall > booth render > people who stand BEHIND objects > overlay of those objects > people in front > grade adjustment layers. Put each person's shadows directly below that person.

### Behind counters / chairs: object overlays
Cut the occluding object out of the original render PNG and layer it above the person, with `scripts/make_overlay.py`:
- **Trace mode** for counters: for each column find the counter's top edge (dark worktop lum < 110) and keep everything below it. Read the user's correction carefully: the reception table was only the **L-shaped counter**; the white cupboard behind it is NOT part of it, so the receptionist stands between cupboard and counter. Laptop/vase on the worktop belong to the overlay.
- **Polygon mode** for chairs/tables: hand-trace outlines (seat/back, table top, stems) from a gridded close-up crop. Do NOT fill whole columns below the chair top: that pastes wall pixels over the person's legs between the furniture.
- Mapping file -> document: the render layer in the doc may be scaled (it was 1.1407x). Compute from the render node's `getExactSpreadBaseBox()` vs the PNG's alpha bbox: `sx = box.w / bboxW; tx = box.x - bboxL*sx; ty = box.y - bboxT*sx`. Place with `scripts/place_overlay.js`, which scales, then re-reads the box and translates the difference (a single combined transform landed ~200 px off).
- After placing, export a PNG and crop the area to verify before reporting.

### Colour match (children of each person layer, so they are clipped)
Brightness -0.04..-0.08 / Contrast -0.10..-0.22, Saturation -0.10..-0.12, Split Toning cool (hue 200 deg, shadows sat 0.15-0.2, highlights 0.05-0.08). No Gaussian blur on people: the user found 0.6 px "very blur".

### Grounding - the "floating" fix (most important)
1. **Measure the shoes**: hide everything except the people, export PNG in a separate call, find per-column lowest opaque pixel near the feet (`scripts/feet_from_alpha.py`), restore visibility.
2. **Shadows must be ELLIPTICAL GRADIENTS, not blurred ellipses.** A live Gaussian blur on a vector ellipse leaves a crisp edge that reads as a disc/mat under the feet, which made people look like they float. Use `scripts/person_shadows.js`: a soft pool under the stance (rx ~0.6x stance width, ry ~ rx/6, alpha ~110-125) plus a contact shadow under EACH shoe (alpha 210-230, ry 5-7 px) at the measured sole y; the back foot gets its own, higher.
3. **Darken the legs toward the floor**: a linear-gradient rectangle (transparent -> black alpha ~110-120) from knee height to the soles, added as a child of the person layer.
4. When the user moves a person, move their shadow shapes by the same delta (compare the person's bottom-centre before/after). The leg gradient is a child and moves automatically.

## Verify

`render_spread` for the overview; for detail export the whole doc to PNG in a separate execute_script call, crop with PIL (feet, counter edge, chair overlap), then delete the temp export. Report what changed, what is an estimate (scale by eye, AI faces), and remind to Save As .af.

## SDK gotchas met here

- `DocumentCommand` from `/commands.js`; `Bitmap`, `RasterFormat` from `/rasterobject.js`; `GradientFillType` keys Linear, Elliptical, Radial, Conical.
- Levels: `LevelsAdjustmentRasterNodeDefinition.create(params, ColourSpaceType.RGB)` (createDefault needs the document).
- `doc.addNode(adjustmentDef, personNode)` adds a clipped child; at spread level it affects everything below.
- Adjustment layers report a box of -1.79e308; ignore.
- Hiding "all except X" for an export: afterwards show everything except the layers that are meant to stay hidden (unused halls), by name.
- A script that throws midway has already executed earlier commands; re-read state, never re-run relative moves.
