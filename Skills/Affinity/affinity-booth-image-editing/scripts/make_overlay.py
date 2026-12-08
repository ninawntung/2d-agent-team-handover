"""Cut an occluding object (counter, chairs, table) out of the original render PNG.

Writes a full-size PNG that keeps only the object's pixels, to be placed above a
person with place_overlay.js so the person appears to stand behind the object.

Usage (run with python -I):
  python -I make_overlay.py RENDER.png OUT.png spec.json [--preview crop.png]

spec.json:
{
  "polygons": [[[x,y],[x,y],...], ...],          # hand-traced outlines in RENDER pixel coords
  "rects":    [[x0,y0,x1,y1], ...],               # thin parts such as chair / table stems
  "trace":    [{"x0":887,"x1":1080,"y0":684,"y1":725,"dark":110}]  # optional: keep everything
              # below the first run of 4 pixels darker than `dark` in each column (counter worktop)
  "fixed_tops": {"887": 708, ...}                 # optional per-column top overrides for trace
}
Draw polygons from a gridded close-up (crop, upscale 4x, grid every 10 px).
Do NOT column-fill chairs: wall pixels between furniture would cover the person.
"""
import json, sys
import numpy as np
from PIL import Image, ImageDraw

render, out, spec_path = sys.argv[1], sys.argv[2], sys.argv[3]
preview = sys.argv[sys.argv.index('--preview') + 1] if '--preview' in sys.argv else None
spec = json.load(open(spec_path, encoding='utf-8'))

im = Image.open(render).convert('RGBA')
W, H = im.size
S = 4
m = Image.new('L', (W * S, H * S), 0)
dr = ImageDraw.Draw(m)
for poly in spec.get('polygons', []):
    dr.polygon([(x * S, y * S) for x, y in poly], fill=255)
for x0, y0, x1, y1 in spec.get('rects', []):
    dr.rectangle([x0 * S, y0 * S, x1 * S, y1 * S], fill=255)
mask = np.array(m.resize((W, H), Image.LANCZOS))

a = np.array(im).astype(int)
lum = a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11
fixed = {int(k): v for k, v in spec.get('fixed_tops', {}).items()}
for t in spec.get('trace', []):
    last = None
    for x in range(t['x0'], t['x1'] + 1):
        top = fixed.get(x)
        if top is None:
            for y in range(t['y0'], t['y1']):
                if all(lum[y + k, x] < t.get('dark', 110) for k in range(4)):
                    top = y
                    break
        if top is None:
            top = last
        if top is None:
            continue
        last = top
        mask[top:, x] = 255
        mask[top - 1, x] = max(mask[top - 1, x], 110)

outa = np.array(im)
outa[..., 3] = np.minimum(outa[..., 3], mask)
Image.fromarray(outa).save(out)
print('saved', out, 'alpha bbox of render:', im.getchannel('A').point(lambda v: 255 if v else 0).getbbox())
if preview:
    bg = Image.new('RGBA', im.size, (255, 0, 255, 255))
    bg.alpha_composite(Image.fromarray(outa))
    bb = Image.fromarray(mask).getbbox()
    if bb:
        bg.crop((max(0, bb[0] - 20), max(0, bb[1] - 20), bb[2] + 20, bb[3] + 20)).save(preview)
        print('preview', preview)
