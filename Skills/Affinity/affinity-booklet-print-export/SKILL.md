---
name: affinity-booklet-print-export
description: Export a booklet / magazine ad or double-page spread (DPS, e.g. 420x210 mm) from Affinity in the booklet-printing submission format - split into single pages (e.g. 2 x 210x210 mm), each with 3 mm bleed on all sides, crop marks, registration marks, colour bars, density bar and page info, as one PDF/X-1a file. Use when the user asks for booklet printing, 场刊 / 特刊 / 刊物 ad submission, DPS / spread ad export, "split the spread into pages", or "export like the Henderson sample".
---

# Affinity booklet-printing export (spread split into pages, bleed + printer marks)

## The reference format (manager's sample)

Sample: `2026-10-27 CorpAd_Henderson_420x210_HKIA_70th_Ann_DPS_20261026_OP.pdf` (Adobe Illustrator, HKIA 70th Anniversary booklet). Checked with PyMuPDF:

| Item | Value |
|---|---|
| Pages | 2 single pages from one 420x210 mm DPS, each trim **210x210 mm** (TrimBox 595.28 pt) |
| Bleed | **3 mm all four sides**, including the spine/inner edge (artwork continues into it) |
| Media size | about 235x235 mm per page (trim + bleed + slug for marks) |
| Marks | crop marks, registration targets, CMYK + RGB colour bars on the left and right edges, grey density bar at the bottom, a page info line at the top (file name, page no., date/time) |
| Boxes | MediaBox = full sheet, BleedBox = trim + 3 mm, TrimBox = finished page |
| Order | page 1 = left page of the spread, page 2 = right page |

File naming in the sample: `<date> CorpAd_<Client>_<WxH>_<Publication>_DPS_<yyyymmdd>_OP.pdf`. Ask the user what name to use. Do not invent one.

## Key facts about Affinity (verified in SDK, Affinity 3.3)

- A single 420x210 **artboard cannot be split** into pages at export. The document must be **page-based, 210x210 pages, facing pages**, with the artwork running across the spread.
- Bleed lives in the document (File › Document Setup › Bleed). With facing pages, the inner bleed shows the artwork from the next page, which is what the printer wants.
- Export area: `FileExportArea.createForPages('1-2')` gives single pages (what we want). `createForSpreads(...)` / "All spreads" would give one 420 mm page, which is WRONG for this format.
- `FileExportOptions` has **no setters** (only `createWithPresetName`). Bleed and printer marks **cannot be turned on from a script**. Solution: the user saves a custom preset once in the Export dialog (see below). After that, the script picks it by name.
- Multi-page docs: there is no API to add pages. Use the UI (Document › Pages › New), or ask the user. `doc.layers` iterates all spreads, so use `doc.spreads.at(i).children`.

## Step 0: connect

Load the Affinity tools (ToolSearch `+Affinity`), read the `preamble` topic. If Affinity is not running or MCP is off, ask the user to open it and enable MCP.

## Step 1: check the document

```js
const { Document, FileExportOptions } = require('/document.js');
const d = Document.current;
console.log(d.title, d.path, d.dpi, d.format.value /*4 = CMYK*/, d.widthPixels, d.heightPixels);
console.log('spreads', d.spreads.length);
for (let i = 0; i < d.spreads.length; i++) { const b = d.spreads.at(i).baseBox; console.log(i, (b.width/d.dpi*25.4).toFixed(1), (b.height/d.dpi*25.4).toFixed(1)); }
console.log(JSON.stringify(FileExportOptions.allPresetNames));
```

Check:
1. Page-based document, page size equals the finished page (e.g. 210x210 mm), facing pages, the spread holds the 2 pages. If the design is one 420x210 artboard, tell the user it has to be rebuilt as a facing-page document (offer to do it: new 210x210 facing doc, copy the live layers across the spread, keep them editable). Never edit or save over the source .af: work on a `saveAs` copy.
2. Bleed is 3 mm on all sides (Document Setup). The SDK can't read the bleed directly, so check it from the exported PDF in Step 4. Also check that the master-page background reaches into the bleed: walk `d.spreads.at(i).children[0]` (the master instance, e.g. `母版 A`) and its children, and compare `getExactSpreadBaseBox()` with the spread size. In HKIA booklet v2 the background rectangle and wave PNGs stopped exactly at 420x210, with no bleed extension. If the bleed is wrong, don't fix it inside this export skill: tell the user and offer the **affinity-booklet-bleed** skill (doc bleed to 3 mm + extend master art).
3. Background/photo art actually reaches into the bleed (render_spread and look). Text and logos stay at least about 5 mm inside the trim and away from the spine.
4. The page order matches the spread (left page = page 1).

## Step 2: the export preset (already saved, so no computer use)

**Do NOT use computer use for the export.** The whole export runs through `execute_script` with the user's saved preset **`Booklet PDF-X1a 3mm marks`** (created 2026-11-10 in Affinity 3.3, Chinese UI). That preset already has: PDF/X-1a:2003, raster 300 dpi, include bleed ON, printer marks ON (crop / registration / colour bars / page info), spot colours (执行专色) OFF, JPEG compression OFF, ICC = document profile, layers/bookmarks off.

- The preset does NOT store the page range. Set the pages in the script with `FileExportArea.createForPages('2-3')`.
- The preset does NOT store the bleed size. The bleed amount comes from the document (Document Setup). If the doc bleed is 2 mm, the PDF gets 2 mm. Check it in Step 4, and if it isn't 3 mm, use the **affinity-booklet-bleed** skill (set doc bleed to 3 mm, extend master art), not the export.
- Note: the built-in `PDF/X-1a:2003` preset has bleed and marks OFF, plus spot colours and JPEG compression ON. Never use it for booklet submissions.

Only if `Booklet PDF-X1a 3mm marks` is missing from `allPresetNames` (new computer, Affinity reinstalled): ask the user to recreate it once by hand with the table below. Don't take over their screen unless they ask you to. For reference, it was made like this in File › Export › PDF (Chinese UI labels in brackets):

| Setting | Value |
|---|---|
| Preset base | PDF/X-1a:2003 |
| Area (区域) | All pages (所有页面), NOT All spreads (所有跨页) |
| Raster DPI (栅格 DPI) | 300 |
| Colour space (色彩空间) | CMYK, profile: printer's, else Coated FOGRA39 or Japan Color 2001 Coated |
| Include bleed (包含出血) | On |
| Include printer marks (包含打印机标记) | On, then tick crop marks (裁切标记), registration marks (套准标记), colour bars (色条), density bars (密度条), page info (页面信息) |
| Layers / hyperlinks | Off |
| Allow JPEG compression | Off |

Then More (更多) › save as preset (存储为预设) › name it `Booklet PDF-X1a 3mm marks`. If the user prefers, they can simply export by hand with this table. That's fine too.

## Step 3: export (separate execute_script call, after any edits)

```js
const { Document, FileExportOptions, FileExportArea } = require('/document.js');
const d = Document.current;
const opts = FileExportOptions.createWithPresetName('Booklet PDF-X1a 3mm marks');
const area = FileExportArea.createForPages('1-2'); // the pages of this ad
const pdfExportRecords = d.export('<folder>\\<name>.pdf', opts, area);
console.log('done');
```

- Never name a variable `exports`.
- Do not overwrite an existing PDF. Save in the project's version folder (for the HKIA booklet it is `Desktop\HKIA booklet\version\`, singular). Default name: `<doc title>_p<range>_PRINT_PDFX1a.pdf`.
- "Page 2 and 3" means the booklet's page numbers. Pass them as-is to `createForPages('2-3')`. Each spread exports as separate single pages.
- Filesystem permission must be enabled in Affinity's AI settings, or export fails with PERMISSION_DENIED.

## Step 4: verify against the sample (always)

```python
import sys, pymupdf
f = sys.argv[1]; raw = open(f, 'rb').read()
print('PDF/X', raw.count(b'/GTS_PDFXVersion'), 'DeviceRGB', raw.count(b'/DeviceRGB'), 'layers', raw.count(b'/OCProperties'))
d = pymupdf.open(f); print('pages', d.page_count)
mm = lambda v: round(v/72*25.4, 2)
for i, p in enumerate(d):
    t, b = p.trimbox, p.bleedbox
    print(i+1, 'media', mm(p.rect.width), mm(p.rect.height), 'trim', mm(t.width), mm(t.height),
          'bleed each side', mm(t.x0-b.x0), mm(t.y0-b.y0), mm(b.x1-t.x1), mm(b.y1-t.y1))
    p.get_pixmap(dpi=40).save(f'check_p{i+1}.png')   # look at them, then delete
```

Pass when:
- page count = number of single pages (2 for a DPS)
- trim = finished page (210x210 mm)
- bleed = 3 mm on every side
- media is larger than the bleed box (marks fit)
- the preview shows crop marks, registration marks, colour bars and page info
- PDF/X is present, DeviceRGB = 0 and layers = 0
- artwork runs into the inner bleed on both pages

Compare the preview side by side with the manager's sample if the user still has it.

Report: path, page count, trim/bleed sizes, marks present, colour/PDF-X status, and any image below about 250 dpi at print size (booklets are read up close, so 300 dpi is the target).
