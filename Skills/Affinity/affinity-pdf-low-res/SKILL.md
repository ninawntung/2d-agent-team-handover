---
name: affinity-pdf-low-res
description: Export a small, low-resolution preview PDF (96 dpi, JPEG-compressed) of an Affinity document such as the HKIA booklet, for screen viewing, email or WhatsApp review, without computer use. Use when the user asks for a preview PDF, low-res PDF, small file size PDF, "PDF too large", 预览 / 小尺寸 / 低分辨率 PDF, or which Affinity PDF preset to choose for preview only. Not for print files (use affinity-booklet-print-export / affinity-print-pdf-export).
---

# Affinity low-res preview PDF (96 dpi)

Goal: a PDF for viewing on screen only, as small as possible (target well under 20 MB for a whole booklet), with text still sharp. Verified 2026-11-17 on HKIA booklet v6 (35 spreads): 128 MB → **5.5 MB**.

## Rules

- **Never use computer use.** Everything runs through the Affinity MCP `execute_script` + Ghostscript in Bash.
- Never overwrite the user's files; never use this output for printing (RGB, no bleed, no marks).

## The user's chosen settings

| Setting | Value |
|---|---|
| Base preset | `PDF (数字 - 小尺寸)` (Digital – small size) |
| Image resolution | **96 dpi** (colour and greyscale), bicubic downsampling, every image above 96 dpi is downsampled |
| Image compression | JPEG, quality 70 |
| Embedded / placed PDFs (sponsor ads) | must be downsampled too. In Affinity they are passthrough by default, so they stay at full print resolution — this is why the plain 小尺寸 export is ~100+ MB |
| Fonts | embedded, subset |
| Bleed / printer marks | off |
| Area | whole document, as spreads (preset default) |

## Why two steps

`FileExportOptions` in the Affinity SDK has **no setters** (only `createWithPresetName`), so a script cannot set 96 dpi or Interpret for embedded PDFs. And the export dialog needs computer use. So: export with the built-in small preset, then downsample with Ghostscript, which applies 96 dpi to every image including the passthrough ad PDFs.

(If the user later saves a preset by hand in File › Export › PDF › 更多 with 栅格 DPI 96, 嵌入的 PDF = 解释, JPEG compression on, and names it e.g. `Booklet preview 96dpi`, check `FileExportOptions.allPresetNames` and use it directly; Ghostscript is then optional.)

## Step 1: export with the small preset

Affinity can only write to the Desktop. Write a temp file next to the final output (HKIA booklet: `Desktop\HKIA booklet\version\`).

```js
const { Document, FileExportOptions, FileExportArea } = require('/document.js');
const d = Document.current;
console.log(d.title);
const opts = FileExportOptions.createWithPresetName('PDF (数字 - 小尺寸)');
d.export('C:\\Users\\<USERNAME>\\Desktop\\HKIA booklet\\version\\_tmp_<title>_small_raw.pdf', opts, FileExportArea.createForWholeDocument());
console.log('done');
```

A whole booklet takes over 2 minutes, so the MCP call **times out but the file is still written**. Check the folder with `ls -la` until the size stops changing, and open it with pymupdf to confirm it is complete (page count = spreads).

## Step 2: downsample to 96 dpi with Ghostscript

Ghostscript is installed via scoop (`gswin64c`). In Git Bash set `MSYS_NO_PATHCONV=1`, otherwise `/screen` gets turned into a Windows path and gs fails.

```bash
cd "/c/Users/<USERNAME>/Desktop/HKIA booklet/version"
export MSYS_NO_PATHCONV=1
gswin64c -q -dNOPAUSE -dBATCH -dSAFER -sDEVICE=pdfwrite -dCompatibilityLevel=1.6 \
  -dPDFSETTINGS=/screen -dAutoRotatePages=/None \
  -dDownsampleColorImages=true -dDownsampleGrayImages=true \
  -dColorImageDownsampleType=/Bicubic -dGrayImageDownsampleType=/Bicubic \
  -dColorImageResolution=96 -dGrayImageResolution=96 -dMonoImageResolution=300 \
  -dColorImageDownsampleThreshold=1.0 -dGrayImageDownsampleThreshold=1.0 \
  -dAutoFilterColorImages=false -dAutoFilterGrayImages=false \
  -dColorImageFilter=/DCTEncode -dGrayImageFilter=/DCTEncode -dJPEGQ=70 \
  -dEmbedAllFonts=true -dSubsetFonts=true \
  -sOutputFile="<title>_preview_96dpi.pdf" "_tmp_<title>_small_raw.pdf"
```

`-dAutoRotatePages=/None` is required: without it Ghostscript turns pages sideways when their only text is vertical (e.g. spreads whose content is hidden and only the rotated side-bar title is left). Verified 2026-11-17: 3 spreads came out at rotation 270. Check `set(p.rotation for p in d) == {0}` in Step 3.

About 40 s for a 128 MB booklet. Output name: `<doc title>_preview_96dpi.pdf` (e.g. `HKIA booklet v6_preview_96dpi.pdf`). Don't overwrite an existing file; add a suffix instead.

If it is still too big, lower to 72 dpi and/or `-dJPEGQ=60`.

## Step 3: verify, then clean up

```python
import pymupdf
d = pymupdf.open('<title>_preview_96dpi.pdf'); print('pages', d.page_count)
print('text chars p4', len(d[3].get_text()))          # text must still be live, not rasterised
for info in d[28].get_image_info()[:4]:
    b = pymupdf.Rect(info['bbox']); print('eff dpi', round(info['width']/(b.width/72)))   # should be <= ~96
d[3].get_pixmap(dpi=60).save('<scratchpad>/prev.png')   # look at a text page and an ad page
```

Pass when: page count matches, text is selectable, images ≈ 96 dpi, and the preview looks right. Then delete the `_tmp_..._small_raw.pdf` file (it is your own temp file).

Report: path, final size vs raw size, page count, and that it is for screen preview only, not print.
