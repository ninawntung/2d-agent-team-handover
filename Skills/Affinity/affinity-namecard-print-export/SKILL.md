---
name: affinity-namecard-print-export
description: Export name cards / business cards (卡片, 名片) from Affinity as print-ready PDF/X-1a in the user's house format - square-corner front and back as pages 1-2 of ONE PDF, each page = trim + bleed + 5 mm paper margin, with 8 thin crop marks (裁切线 / bleeding marks) starting at the bleed edge, plus a separate foil / hot-stamp (烫金 / 烫色) PDF and transparent-background PNG in the same format when the card has foil. Use when the user asks to export name cards with bleed / crop marks / bleeding marks, prepare name card files for a printer or Taobao (淘宝) shop, or says "like the JT Laurel name card PDF".
---

# Name card print export (house format)

Reference output (approved by the user):
`Desktop\JT name card\versions\version\JT Laurel_name card_Daphne Liu_54x90mm_3mm bleed_crop marks_PRINT_PDFX1a.pdf`
- 2 pages in one PDF: page 1 front, page 2 back.
- Page (paper) = trim + bleed + 5 mm margin each side, e.g. 54 x 90 trim, 3 mm bleed → 70 x 106 mm.
- TrimBox = finished card, BleedBox = card + bleed.
- 8 crop marks, 0.25 pt, registration colour (C100 M100 Y100 K100), on the trim lines, starting at the bleed edge and running 4 mm outwards (they end 1 mm before the paper edge).
- PDF/X-1a:2003, CMYK only (no /DeviceRGB), no layers, fonts embedded, artwork stays vector.

No registration targets, colour bars or page info (that is the booklet format, see affinity-booklet-print-export).

## Step 0: connect

Load the Affinity tools (ToolSearch `+Affinity`) and read the `preamble` SDK topic first. Find the document:

```js
const {Document}=require('/document.js'); const d=Document.current; const px=d.dpi/25.4;
console.log(d.title, d.path, d.format.value /*4=CMYK*/);
for(let i=0;i<d.artboards.length;i++){const a=d.artboards.at(i), b=a.node.getExactSpreadBaseBox();
  console.log(i,a.description,(b.width/px).toFixed(2),(b.height/px).toFixed(2));}
```

Ask only if it is unclear which card(s), the bleed (default: what the printer said; Taobao shops commonly 2 mm, the JT printer 3 mm) or whether there is foil.

## Step 1: one artboard per printed side, sized trim + bleed, square corners

The export needs, per side, an artboard exactly (trim + 2 x bleed), whose background runs to the artboard edge. Name them e.g. `正面 Front 54x92mm (2mm出血)`, `背面 Back ...`, `烫色 Foil ...`.

- If the design has rounded corners, printers print square and die-cut the corners themselves: make the background square. Rounded corners are usually a clipping mask (Enclosure child of a group: `getNodeChildren(g.handle, NodeChildType.Enclosure, false)`) or a rounded PolyCurve background. Replace its geometry with a rectangle via `DocumentCommand.createSetCurves(node.curvesInterface, pc)`, building `pc` in spread px and then `pc.transform(inverse(node.baseToSpreadTransform))` (curves are in local coordinates, e.g. points; `t.clone().invert()` gives the inverse).
- Grow that background / mask to trim + bleed on all sides. Check every edge actually has art in the bleed.
- Keep the user's original artboards untouched: duplicate content into new artboards. Recipe that works in Affinity 3.3.3 (artboard documents): `existingArtboardNode.duplicate(Transform.createTranslate(dx,dy))` makes a new artboard (there is no add-artboard command); delete its children; `d.setArtboardSizeWithAnchor(node.artboardInterface, w, h, SpatialAnchor.TopLeft)`; then `k.duplicate()` each source layer, `createTransform` by the offset, and `createMoveNodes(sel, artboardNode, NodeMoveType.Inside)`. Hide or skip guide/outline/dieline shapes and crop marks drawn in the source.
- Foil artboard: only the foil artwork, black (or any solid colour) on a transparent background, at the same position as on the printed side, clipped to the TRIM (not bleed) with a no-fill rectangle (`createMoveNodes(..., clipRect, NodeMoveType.Inside)`). Ask which parts are foil if not obvious; small details like dots on lines count if the user says so. A transparent artboard needs the document setting: `p=DocumentProperties.create(); p.setIsTransparent(true); d.setDocumentProperties(p)` (setting dimensions too makes it fail).
- If the source is a page document with document bleed instead of artboards, export with `FileExportArea.createForPages('1')` etc. only after confirming the exported page includes the bleed (check the PDF size in Step 3); otherwise build artboards as above.

Do not save over the user's source file; `saveAs` an .af copy if they want it kept.

## Step 2: export each side as PDF/X-1a (one call, separate from edits)

```js
const {Document,FileExportOptions,FileExportArea}=require('/document.js'); const d=Document.current;
const dir='C:\\Users\\<USERNAME>\\Desktop\\<folder>\\';
const map={'正面':'_raw_1_front.pdf','背面':'_raw_2_back.pdf','烫色':'_raw_3_foil.pdf'};
for(let i=0;i<d.artboards.length;i++){const a=d.artboards.at(i);
  for(const k in map) if(a.description.startsWith(k))
    d.export(dir+map[k], FileExportOptions.createWithPresetName('PDF/X-1a:2003'), FileExportArea.createForArtboard(a.node.artboardInterface));}
```

Script export cannot switch on printer marks or bleed (FileExportOptions has no setters), so marks are added in Step 3. Only the Desktop is writable from Affinity scripts.

## Step 3: add crop marks and combine

```
python -I -X utf8 "C:\Users\<USERNAME>\.claude\skills\affinity-namecard-print-export\scripts\add_crop_marks.py" "<out front+back>.pdf" <bleed_mm> _raw_1_front.pdf _raw_2_back.pdf
python -I -X utf8 "...\add_crop_marks.py" "<out foil>.pdf" <bleed_mm> _raw_3_foil.pdf
```

Front + back go in one PDF (front first). Foil is its own PDF, same format, so the shop can make the stamping die. Names (folder the user gives, else a `versions` folder next to the source):
- `<Brand>_name card_<Person>_<trim WxH>mm_<b>mm bleed_crop marks_PRINT_PDFX1a.pdf`
- `<Brand>_name card_<Person>_<trim WxH>mm_<b>mm bleed_crop marks_FOIL_PDFX1a.pdf`

Never overwrite an existing PDF. Delete the `_raw_*.pdf` files afterwards.

Foil also as a transparent PNG (always): shops ask for a "透明底的烫色图" (an image). The foil PDF has no background either, but viewers show it on white paper, so users think it is not transparent. Render the finished foil PDF (same layout, crop marks included) to a 600 dpi RGBA PNG next to it:

```python
import pymupdf; from PIL import Image
f='<...>_FOIL_PDFX1a.pdf'; pm=pymupdf.open(f)[0].get_pixmap(dpi=600, alpha=True)
Image.frombytes('RGBA',(pm.width,pm.height),pm.samples).save(f.replace('_PDFX1a.pdf','_transparent_600dpi.png'), dpi=(600,600))
```

Check: corner pixel alpha 0, ~99% transparent pixels, size = paper size in mm. Explain to the user that the PDF is transparent too.

## Step 4: verify (always)

```python
import pymupdf
for f in [...]:
    raw=open(f,'rb').read(); d=pymupdf.open(f); k=raw.find(b'/GTS_PDFXVersion')
    print(f, len(d), raw[k:k+32], 'RGB', raw.count(b'/DeviceRGB'), 'OC', raw.count(b'/OCProperties'))
    for p in d:
        mm=lambda r:[round(v/72*25.4,2) for v in r]
        print(' media',mm(p.mediabox),'trim',mm(p.trimbox),'bleed',mm(p.bleedbox),'imgs',len(p.get_images()),'fonts',len(p.get_fonts()))
    # render each page at 150 dpi to a scratch PNG and LOOK at it
```

Pass: PDF/X-1a:2003, RGB 0, OC 0, trim = card size, bleed = card + bleed, paper = bleed + 10 mm, marks at all four corners on the cut lines, background fills the bleed, foil page shows only the foil art. Compare with the reference PDF if in doubt.

Report: file paths, page order, sizes (trim / bleed / paper), standard and colour, and the line for the printer, e.g. "成品 50×88mm，2mm出血，正反面 + 烫色文件".
