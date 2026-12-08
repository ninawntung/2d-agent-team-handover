---
name: affinity-booklet-bleed
description: Standardise a page-based Affinity booklet / magazine / brochure (any page size, facing pages) to 3 mm print bleed - set the document bleed to 3 mm and extend every master-page (母版 / "mother board") item that touches the page edge 3 mm past the outer edges, then list page-level items that still stop at the trim. Use when the user asks to add or fix 3 mm bleed (出血) on a booklet, 场刊, magazine or brochure, when the booklet export shows bleed other than 3 mm, or asks to extend the master/mother board background into the bleed. Not for single artboards like banners or backdrops (use affinity-bleeding).
---

# Affinity booklet 3 mm bleed (document bleed + master pages)

Standard: **3 mm bleed on every outer edge**, for any page size. The spine/inner edge needs no extra art because facing pages share the spread. Anything that touches the outer page edge must reach 3 mm past it.

Verified on HKIA booklet v2 (210x210 mm facing pages, 300 dpi CMYK, 4 masters), Affinity 3.3.3, 2026-11-10.

## Step 0: connect, then work on a copy

Load the Affinity tools (ToolSearch `+Affinity`), read the `preamble`. Then save a copy before any edit, and tell the user its name:

```js
const { Document } = require('/document.js');
const d = Document.current;
d.saveAs('<same folder>\\<title> - 3mm bleed.af');   // the open doc becomes the copy
```

Never edit and save over the user's source .af.

## Step 1: read the current bleed

There is no bleed getter. Compare the spread extents with and without bleed:

```js
const s = d.spreads.at(1);
const a = s.getSpreadExtents({includeSpread:true, includeBleed:true});
console.log('bleed mm', (-a.x / d.dpi * 25.4).toFixed(2));   // e.g. 2.00
```

## Step 2: the document bleed has to be set by hand

**A script cannot change it.** `DocumentProperties.create()` gives blank defaults (0x0 size, 96 dpi, not facing, Pixel units). `d.setDocumentProperties(p)` threw COMMAND_FAILED on this multi-page doc, even with the page size, dpi, facing pages and CMYK profile filled in. SDK hints confirm this is a known limitation. Do not retry with variations, and do not take over the user's screen for it. Ask the user to do it:

> 文档 (Document) › 文档设置 (Document Setup) › 出血 (Bleed) tab: set all four (top / bottom / inside / outside) to **3 mm**, then OK.

Changing the bleed does not move or resize anything. You can do Step 3 before or after the user does this. Re-check with Step 1 before exporting.

## Step 3: extend master items that touch the page edge (script)

Masters: `getNodeChildren(d.rootNode.handle, NodeChildType.MasterSpread, false)`. Set the current spread to each master before editing it. For every non-text child whose box touches an outer edge (tolerance 2 px), move only the touching sides 3 mm outward. Sides that don't touch an edge (for example the inner edge of a side strip) stay where they are.

```js
const { Document } = require('/document.js');
const { getNodeChildren } = require('/nodes.js');
const { NodeChildType } = require('affinity:dom');
const { DocumentCommand } = require('/commands.js');
const { Selection } = require('/selections.js');
const { Transform } = require('/geometry.js');
const d = Document.current;
const B = 3 / 25.4 * d.dpi, tol = 2;
const mm = v => (v/d.dpi*25.4).toFixed(2);
const ms = [...getNodeChildren(d.rootNode.handle, NodeChildType.MasterSpread, false)];
ms.forEach((m, i) => {
  d.executeCommand(DocumentCommand.createSetCurrentSpread(m));
  const W = m.baseBox.width, H = m.baseBox.height;
  for (const c of m.children) {
    if (/Text/.test(c.constructor.name)) continue;          // never stretch text / page numbers
    const b = c.getExactSpreadBaseBox();
    const x1 = b.x + b.width, y1 = b.y + b.height;
    const L = b.x <= tol, T = b.y <= tol, R = x1 >= W - tol, Bo = y1 >= H - tol;
    if (!(L || T || R || Bo)) continue;
    const nx0 = L ? -B : b.x, ny0 = T ? -B : b.y, nx1 = R ? W + B : x1, ny1 = Bo ? H + B : y1;
    if (Math.abs(nx0-b.x) < 0.5 && Math.abs(ny0-b.y) < 0.5 && Math.abs(nx1-x1) < 0.5 && Math.abs(ny1-y1) < 0.5) continue; // already done
    const xf = Transform.createTranslate(nx0, ny0)
      .multiply(Transform.createScale((nx1-nx0)/b.width, (ny1-ny0)/b.height))
      .multiply(Transform.createTranslate(-b.x, -b.y));
    const sel = Selection.createEmpty(d); sel.addNode(c);
    d.executeCommand(DocumentCommand.createTransform(sel, xf));
    const a = c.getExactSpreadBaseBox();
    console.log('M'+i, c.description, 'after', [mm(a.x), mm(a.y), mm(a.width), mm(a.height)].join(','));
  }
});
```

Expected result on a 420x210 spread master: the background rectangle goes from `0,0,420,210` to `-3,-3,426,216`. A side strip `401.16,0,18.84,210` becomes `401.16,-3,21.84,216`, so its inner edge (gold line) stays put.

Notes:
- The script runs again safely: items already at 3 mm are skipped. If the bleed was previously stretched to a different amount, it is corrected to 3 mm.
- Images are stretched slightly (the HKIA wave strip was 16% wider and 3% taller). That's fine for soft backgrounds, textures and gradients. For a photo or a logo-bearing image on the master, ask first. Stretching distorts it, so use a uniform scale (crops a little) or a wider source image instead.
- Then `d.save()` (this saves the copy from Step 0).

## Step 4: list page-level items that touch the edge (report, don't auto-fix)

Masters are only part of it. Full-bleed photos, frames and shapes on the pages themselves also need 3 mm. Walk `d.spreads.at(i).children` (skip the master instance, whose description starts with `母版`), flag non-text items touching an outer edge, and show the user the list. Fix them only after the user agrees. Uniform scale-to-cover is best for photos, so they aren't distorted.

HKIA booklet v2 findings (2026-11-10):
- Cover (spread 0) and back cover (spread 24) are full-page images that stop exactly at the trim.
- Spread 3 has a picture frame at the right edge that extends only 2 mm.
- Yellow 20.8 mm circles sit in the bottom corners of most spreads, which looked like markers or placeholders.

## Step 5: verify

After the user sets the document bleed to 3 mm, re-run Step 1 (expect 3.00). Then export test pages with the **affinity-booklet-print-export** skill and check the PDF: bleed 3 mm on every side, and the background visibly running into the bleed area. Report what changed: masters edited, the copy's filename, and any page items still at trim.
