"""Build die-cut outlines for photo props from artwork masks dumped out of Affinity.

Style (approved by the user, BFAI photo props, Oct 2026):
  even white border offset around the artwork silhouette, narrow gaps filled with smooth
  rounded curves, rounded corners, and wavy roughly-level stretches along the top and
  bottom replaced by straight horizontal lines (big steps such as ears are kept).

Input folder: <name>.pgm masks (255 = ink, 128 = opaque near-white, 0 = transparent)
plus meta.json {dpi, meta:[{name, w, h, box:[x,y,w,h] spread px}]} written by dump_masks.js.
Output: diecut.json {name: [[P1,C1,C2,P2], ...]} in spread px, *_preview.png, sheet.png.
"""
import argparse, glob, json, math
import numpy as np, cv2

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("out")
ap.add_argument("--preview-scale", type=float, default=0.2, help="board preview scale (0.2 = 1:5); 1 for full-size docs")
ap.add_argument("--offset", type=float, default=10, help="white border, finished mm")
ap.add_argument("--bridge", type=float, default=22, help="fill gaps/concave notches up to ~2x this, finished mm")
ap.add_argument("--eps", type=float, default=1.0, help="Douglas-Peucker tolerance, finished mm")
ap.add_argument("--radius", type=float, default=6, help="corner fillet radius, finished mm")
ap.add_argument("--cell", type=float, default=0.5, help="working grid, finished mm per cell")
ap.add_argument("--min-clear", type=float, default=9, help="minimum distance cut line to artwork, finished mm")
ap.add_argument("--flat-span", type=float, default=10, help="max up/down of a stretch to straighten, mm (0 = off)")
ap.add_argument("--flat-len", type=float, default=25, help="min length of a stretch to straighten, mm")
ap.add_argument("--flat-slope", type=float, default=0.12, help="max net slope of a stretch to straighten")
a = ap.parse_args()
CELL = a.cell

meta = json.load(open(f"{a.src}/meta.json"))
mm_per_spx = 25.4 / meta["dpi"] / a.preview_scale     # finished mm per spread px


def disk(r_cells):
    r = max(1, int(round(r_cells)))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def fill_holes(m):
    ff = np.pad(m, 1) * 255
    cv2.floodFill(ff, None, (0, 0), 128)
    return (ff[1:-1, 1:-1] != 128).astype(np.uint8)


def flatten(poly):
    """Replace wavy, roughly level stretches of the outline with one horizontal line pushed outward."""
    if a.flat_span <= 0:
        return poly
    span, minlen = a.flat_span / CELL, a.flat_len / CELL
    poly = np.roll(poly, -int(np.argmin(poly[:, 0])), axis=0)   # start at the leftmost point
    n, out, i = len(poly), [], 0
    while i < n:
        j, best = i, None
        while j + 1 < n:
            seg = poly[i:j + 2]
            dx = np.diff(seg[:, 0])
            if np.ptp(seg[:, 1]) > span or not (np.all(dx >= -0.5) or np.all(dx <= 0.5)):
                break
            j += 1
            run = poly[i:j + 1]
            length = abs(run[-1, 0] - run[0, 0])
            if length >= minlen and abs(run[-1, 1] - run[0, 1]) / length <= a.flat_slope:
                best = j
        if best is None or best - i < 2:
            out.append(poly[i]); i += 1; continue
        run = poly[i:best + 1]
        xm = run[:, 0].mean()
        top = cv2.pointPolygonTest(poly.astype(np.float32), (float(xm), float(run[:, 1].min() - 2)), False) < 0
        y = run[:, 1].min() if top else run[:, 1].max()
        out += [np.array([run[0, 0], y]), np.array([run[-1, 0], y])]
        i = best + 1
    return np.array(out)


def fillet(poly, rad):
    """Closed polygon -> list of rounded corners (P1, C1, C2, P2); straight lines join P2 to the next P1."""
    n, out = len(poly), []
    for i in range(n):
        p, v, q = poly[i - 1], poly[i], poly[(i + 1) % n]
        u_in = (v - p) / np.linalg.norm(v - p)
        u_out = (q - v) / np.linalg.norm(q - v)
        phi = math.acos(max(-1, min(1, float(u_in @ u_out))))   # turning angle
        if phi < 1e-3:
            out.append((v, v, v, v)); continue
        t = min(rad * math.tan(phi / 2), 0.5 * np.linalg.norm(v - p), 0.5 * np.linalg.norm(q - v))
        r = t / math.tan(phi / 2)
        k = 4 / 3 * math.tan(phi / 4) * r
        p1, p2 = v - t * u_in, v + t * u_out
        out.append((p1, p1 + k * u_in, p2 - k * u_out, p2))
    return out


def sample(corners, steps=12):
    pts = []
    for p1, c1, c2, p2 in corners:
        for s in np.linspace(0, 1, steps):
            pts.append((1 - s) ** 3 * p1 + 3 * (1 - s) ** 2 * s * c1 + 3 * (1 - s) * s * s * c2 + s ** 3 * p2)
    return np.array(pts)


def outline(g, d):
    r_bridge = a.bridge
    while True:   # grow the bridge until the piece is one connected shape
        shape = fill_holes(cv2.erode(cv2.dilate(g, disk((r_bridge + d) / CELL)), disk(r_bridge / CELL)))
        if cv2.connectedComponents(shape)[0] - 1 <= 1 or r_bridge > 120:
            break
        r_bridge += 10
    cnts, _ = cv2.findContours(shape, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cnt = max(cnts, key=cv2.contourArea)
    poly = flatten(cv2.approxPolyDP(cnt, a.eps / CELL, True)[:, 0, :].astype(float))
    corners = fillet(poly, a.radius / CELL)
    curve = sample(corners)
    inside = np.zeros_like(g)
    cv2.fillPoly(inside, [np.round(curve).astype(np.int32)], 1)
    outside_art = int((g & (1 - inside)).sum())
    dist = cv2.distanceTransform((1 - g).astype(np.uint8), cv2.DIST_L2, 5)
    ci = np.clip(np.round(curve).astype(int), 0, [g.shape[1] - 1, g.shape[0] - 1])
    clear = 0.0 if outside_art else float(dist[ci[:, 1], ci[:, 0]].min() * CELL)
    return poly, corners, curve, clear, r_bridge


result = {}
for m in meta["meta"]:
    raw = cv2.imread(f"{a.src}/{m['name']}.pgm", cv2.IMREAD_UNCHANGED)
    h, w = raw.shape
    # artwork = ink plus anything it encloses; transparent or white surround touching the edge is background
    fg = fill_holes((raw == 255).astype(np.uint8))

    bx, by, bw, bh = m["box"]
    spx_per_px = bw / w
    scale = spx_per_px * mm_per_spx / CELL
    g = (cv2.resize(fg.astype(np.float32), (max(1, round(w * scale)), max(1, round(h * scale))),
                    interpolation=cv2.INTER_AREA) > 0.02).astype(np.uint8)
    P = int((a.offset + a.bridge + 40) / CELL)
    g = np.pad(g, P)

    d = a.offset
    while True:   # push the line outward if corner rounding cut too close to the artwork
        poly, corners, curve, clear, r_bridge = outline(g, d)
        if clear >= a.min_clear or d > a.offset + 20:
            break
        d += 1.5

    def to_spread(p):
        return [round((p[0] - P) / scale * spx_per_px + bx, 2), round((p[1] - P) / scale * spx_per_px + by, 2)]

    result[m["name"]] = [[to_spread(q) for q in c] for c in corners]
    xs, ys = curve[:, 0], curve[:, 1]
    print(f"{m['name']}: {len(poly)} corners, offset {d:.1f}mm, bridge {r_bridge:.0f}mm, min clearance {clear:.1f}mm, "
          f"cut size {(xs.max()-xs.min())*CELL:.0f} x {(ys.max()-ys.min())*CELL:.0f} mm")

    prev = cv2.cvtColor((255 - g * 180).astype(np.uint8), cv2.COLOR_GRAY2BGR)
    cv2.polylines(prev, [np.round(curve).astype(np.int32)], True, (0, 0, 255), 2)
    cv2.imwrite(f"{a.out}/{m['name']}_preview.png", prev)

json.dump(result, open(f"{a.out}/diecut.json", "w"))

# contact sheet of all previews, 3 per row, for a quick visual check
ims = [cv2.imread(f) for f in sorted(glob.glob(f"{a.out}/*_preview.png"))]
ims = [cv2.resize(i, (500, int(i.shape[0] * 500 / i.shape[1]))) for i in ims]
rows = []
for k in range(0, len(ims), 3):
    r = ims[k:k + 3]
    H = max(i.shape[0] for i in r)
    r = [np.pad(i, ((0, H - i.shape[0]), (5, 5), (0, 0)), constant_values=255) for i in r]
    r += [np.full((H, 510, 3), 255, np.uint8)] * (3 - len(r))
    rows.append(np.hstack(r))
cv2.imwrite(f"{a.out}/sheet.png", np.vstack(rows))
