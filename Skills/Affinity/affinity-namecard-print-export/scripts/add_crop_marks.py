"""Combine one-page PDF/X-1a exports (each page = trim + bleed) into one print PDF
with crop marks, in the house name-card format (JT Laurel reference):

  - paper margin 5 mm around the bleed edge (MediaBox goes negative, origin unchanged)
  - BleedBox = the original page, TrimBox = page inset by the bleed
  - 8 crop marks, 0.25 pt, registration colour (1 1 1 1 K, CMYK only, no RGB),
    on the trim lines, starting at the bleed edge and running 4 mm outwards
  - pages in the order given (front first, then back)

Usage:
  python -I -X utf8 add_crop_marks.py OUT.pdf BLEED_MM IN1.pdf [IN2.pdf ...]
"""
import sys
import pymupdf

MM = 72 / 25.4
MARGIN_MM = 5.0
MARK_MM = 4.0
LINE_PT = 0.25

out, bleed_mm, inputs = sys.argv[1], float(sys.argv[2]), sys.argv[3:]
if not inputs:
    sys.exit("no input PDFs")

doc = pymupdf.open(inputs[0])          # keeps the PDF/X-1a OutputIntent + metadata
for f in inputs[1:]:
    doc.insert_pdf(pymupdf.open(f))

M, b, L = MARGIN_MM * MM, bleed_mm * MM, MARK_MM * MM


def new_stream(text):
    x = doc.get_new_xref()
    doc.update_object(x, "<<>>")
    doc.update_stream(x, text.encode())
    return x


for page in doc:
    # original page box in PDF user space
    x0, y0, x1, y1 = [float(v) for v in doc.xref_get_key(page.xref, "MediaBox")[1].strip("[]").split()]
    W, H = x1 - x0, y1 - y0
    tx0, ty0, tx1, ty1 = x0 + b, y0 + b, x1 - b, y1 - b
    ops = [f"q {LINE_PT} w 0 J 1 1 1 1 K"]
    for tx, bx, out_x in ((tx0, x0, x0 - L), (tx1, x1, x1 + L)):
        for ty, by, out_y in ((ty0, y0, y0 - L), (ty1, y1, y1 + L)):
            ops.append(f"{bx:.4f} {ty:.4f} m {out_x:.4f} {ty:.4f} l S")   # horizontal mark
            ops.append(f"{tx:.4f} {by:.4f} m {tx:.4f} {out_y:.4f} l S")   # vertical mark
    ops.append("Q")
    pre = new_stream("q\n")
    post = new_stream(" Q\n" + "\n".join(ops) + "\n")
    kind, val = doc.xref_get_key(page.xref, "Contents")
    orig = val.strip("[]") if kind == "array" else val
    doc.xref_set_key(page.xref, "Contents", f"[{pre} 0 R {orig} {post} 0 R]")
    for key in ("CropBox", "ArtBox"):
        doc.xref_set_key(page.xref, key, "null")
    doc.xref_set_key(page.xref, "MediaBox", f"[{x0-M:.4f} {y0-M:.4f} {x1+M:.4f} {y1+M:.4f}]")
    doc.xref_set_key(page.xref, "BleedBox", f"[{x0:.4f} {y0:.4f} {x1:.4f} {y1:.4f}]")
    doc.xref_set_key(page.xref, "TrimBox", f"[{tx0:.4f} {ty0:.4f} {tx1:.4f} {ty1:.4f}]")
    print(f"page {page.number+1}: paper {(W+2*M)/MM:.2f} x {(H+2*M)/MM:.2f} mm, "
          f"bleed {W/MM:.2f} x {H/MM:.2f} mm, trim {(W-2*b)/MM:.2f} x {(H-2*b)/MM:.2f} mm")

doc.save(out, garbage=3, deflate=True)
print("saved", out)
