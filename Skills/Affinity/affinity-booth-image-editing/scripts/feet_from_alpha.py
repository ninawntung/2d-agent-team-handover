"""Find shoe positions from a PNG exported with only the people visible.

Usage: python -I feet_from_alpha.py EXPORT.png x0 x1 y0 y1 [x0 x1 y0 y1 ...]
Each box should enclose one person's (or group's) feet in document pixels.
Prints runs of columns near the lowest opaque row: one run per shoe (or pair of
shoes touching), with the sole bottom y. Use these for contact shadows.
"""
import sys
import numpy as np
from PIL import Image

A = np.array(Image.open(sys.argv[1]).convert('RGBA'))[..., 3]
vals = list(map(int, sys.argv[2:]))
for i in range(0, len(vals), 4):
    x0, x1, y0, y1 = vals[i:i + 4]
    sub = A[y0:y1, x0:x1] > 128
    cols = np.where(sub.any(0))[0]
    if not len(cols):
        print('box', vals[i:i + 4], 'empty')
        continue
    bot = {x0 + c: y0 + np.where(sub[:, c])[0].max() for c in cols}
    mx = max(bot.values())
    run = [(x, y) for x, y in sorted(bot.items()) if y >= mx - 30]
    groups, cur = [], []
    for x, y in run:
        if cur and x != cur[-1][0] + 1:
            groups.append(cur)
            cur = []
        cur.append((x, y))
    groups.append(cur)
    print('box', vals[i:i + 4])
    for g in groups:
        print('  shoe x %d-%d  sole bottom %d' % (g[0][0], g[-1][0], max(y for _, y in g)))
