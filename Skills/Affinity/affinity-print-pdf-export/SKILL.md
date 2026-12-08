---
name: affinity-print-pdf-export
description: Export an Affinity design (poster, roll-up banner, vinyl banner, flyer, any artboard or page) as a print-ready PDF for a professional printer, through the Affinity MCP API, then verify the PDF. Also explains which Affinity export preset and settings to choose when the user shows the Export dialog (导出) and asks what to pick for professional or banner printing. Use when the user asks to export for printing, asks "which PDF option for printing", or shares screenshots of Affinity's PDF export settings.
---

# Affinity print-PDF export

Goal: one PDF per printed item that a print shop can use without fixes: PDF/X-1a, CMYK only, fonts embedded, transparency flattened, no layers, right size, right area. Then prove it by inspecting the file, and report anything the export cannot fix (low-resolution images).

## Step 0: Affinity must be reachable

Load the Affinity tools (ToolSearch query `+Affinity`), call `mcp__Affinity__read_sdk_documentation_topic` with `preamble` (required before every new MCP connection, scripts fail otherwise). If the tools error with "not running / MCP not enabled", ask the user to open Affinity and enable MCP, then stop.

## Step 1: Find the document and the area

```js
const { Document } = require('/document.js');
console.log(JSON.stringify([...Document.all].map(d => d.title)));
const d = [...Document.all].find(x => x.title === '<title>');
console.log(d.path, d.dpi, d.format.value /*0=RGBA8, 4=CMYKA8*/, d.widthPixels, d.heightPixels);
const abs = d.artboards; for (let i = 0; i < abs.length; i++) console.log(i, abs.at(i).description);
```

- If the document has several artboards (e.g. `BFAI_3000x1000mm` and `BFAI_1500x500mm`), export only the one the user means. Ask if unclear.
- Note `doc.dpi`. A 72-dpi document is fine: vectors stay vectors and placed images keep their own pixels. The preset sets the raster DPI used for flattened areas.

## Step 2: Export with the PDF/X-1a preset

Preset names are localized. Pick from `FileExportOptions.allPresetNames`. The PDF/X names are not translated: `'PDF/X-1a:2003'`, `'PDF/X-3:2003'`, `'PDF/X-4'`.

```js
const { Document, FileExportOptions, FileExportArea } = require('/document.js');
const d = [...Document.all].find(x => x.title === '<title>');
// one artboard:
let ab; for (let i = 0; i < d.artboards.length; i++) if (d.artboards.at(i).description === '<artboard>') ab = d.artboards.at(i);
const area = ab ? FileExportArea.createForArtboard(ab) : FileExportArea.createForWholeDocument();
d.export('<out>.pdf', FileExportOptions.createWithPresetName('PDF/X-1a:2003'), area);
```

Rules:
- `FileExportOptions` has no setters: you cannot change colour profile, bleed or DPI from a script, only pick the preset. PDF/X-1a uses U.S. Web Coated (SWOP) v2. If the printer demands another profile, tell the user to export by hand with the dialog settings below.
- Never use a variable named `exports` in a script (it breaks console output).
- Run the export in its own `execute_script` call, after any edits, not in the same call as edits.
- Never modify or save over the user's source `.af` for an export. If an edit is needed (e.g. bleed), `saveAs` a copy first and say so.
- Bleed: do not add bleed unless the user or printer asks. This user's roll-up and banner printers did not need it; when asked, it was declined. If bleed is requested, background art must be extended into it, so ask first.
- Output location: the project's `versions` folder next to the source (e.g. `BFAI\banner\versions\`), never overwrite an existing PDF. Name: `<Project>_<Item>_<WxH>mm_PRINT_PDFX1a.pdf`.
- `doc.export` can return an empty record list on success; verify by checking the file instead.

## Step 3: Verify the PDF (always)

Python with PyMuPDF (`import pymupdf`):

```python
import sys, pymupdf
f = sys.argv[1]; raw = open(f, 'rb').read()
for k in [b'/GTS_PDFXVersion', b'/DeviceRGB', b'/OCProperties', b'/OutputConditionIdentifier']:
    i = raw.find(k); print(k.decode(), raw.count(k), raw[i:i+70] if i >= 0 else '')
doc = pymupdf.open(f); p = doc[0]
print('pages', len(doc), 'size mm', round(p.rect.width/72*25.4, 1), round(p.rect.height/72*25.4, 1))
for img in p.get_images(full=True):
    for r in p.get_image_rects(img[0]):
        print('img', img[2], 'x', img[3], img[5], 'placed mm', round(r.width/72*25.4), 'x', round(r.height/72*25.4), 'eff dpi', round(img[2]/(r.width/72)))
p.get_pixmap(dpi=20).save('preview.png')   # look at it
```

Pass criteria: `GTS_PDFXVersion(PDF/X-1a:2003)`, `/DeviceRGB` count 0, `/OCProperties` 0 (no layers), page size equals the artboard in mm, preview looks like the design.

Image resolution at print size: 300 dpi ideal; 150 dpi fine for banners and roll-ups seen from a distance; below about 100 dpi warn the user that this image prints soft and only a higher-resolution source fixes it (name the image, its pixel size and placed size). Example from this user's work: a 1254×1198 px robot image stretched to 525×500 mm = 61 dpi.

Delete any temporary preview files you made. Report: path, size, standard, colour, layer state, low-dpi warnings, profile used.

## Answering "which option do I choose?" in the Export dialog (Chinese UI)

Preset list, top to bottom, and what to say:

| Preset | Verdict |
|---|---|
| PDF (用于打印) "for print" | No. Office/home printing; keeps RGB |
| PDF (印刷就绪) "press ready" | Only if settings are changed by hand (table below) |
| PDF (数字 - 小尺寸 / 高质量) | No. Screen use |
| PDF (用于导出), PDF (平面化) | No |
| **PDF/X-1a:2003** | **Yes, default answer.** Below PDF (平面化) in the list |
| PDF/X-4 | Also fine if the printer accepts it |

Why PDF/X-1a: CMYK conversion (printers print CMYK; RGB blues/cyans shift if the printer converts), transparency flattened (glows and shadows print as seen), fonts embedded, layers and links stripped, recognised by every print shop.

If the user is on another preset or the dialog shows wrong values, give this checklist (label → value):

| Setting | Value |
|---|---|
| 区域 Area | The artboard to print (e.g. BFAI_1500x500mm), not the whole document |
| 栅格 DPI Raster DPI | 300 (72 is a red flag: prints blurry) |
| 下采样图像 Downsample | On, 高于 DPI above 375 |
| 允许 JPEG 压缩 | Off |
| 色彩空间 Colour space | CMYK (not RGB, not 作为文档 "as document") |
| ICC 配置文件 | Printer's profile; otherwise Coated FOGRA39 or Japan Color 2001 Coated (Hong Kong) |
| 嵌入 ICC 配置文件 | On |
| 转换图像颜色空间 Convert image colour space | On |
| 执行专色 Spot colours | Off unless real Pantone plates are wanted |
| 叠印黑色 Overprint black | On |
| 包含超链接 / 书签 Hyperlinks / bookmarks | Off |
| 包含图层 / 包括不可见图层 Layers | Off / Off |
| 包含出血 Bleed | Only if the printer asks. Greyed out means the document has no bleed set (File › Document Setup) |
| 包含打印机标记 Printer marks | Off unless the printer asks for crop marks |

Also remind: keep text and logos inside the printer's safe area (roll-up: keep about 3 to 5 cm clear at the bottom, which goes into the stand; vinyl banners: about 3 cm from edges for eyelets and hems).

How to tell the user a zoomed-in PDF is vector: crisp smooth edges at any zoom = vector/live text (correct); soft, stepped or blocky edges = pixel image.
