#!/usr/bin/env python3
"""Measure key rows (as % of vial height) in a vial image: bands, text lines, widest/narrowest silhouette segments.
  python3 tools/blender/measure_rows.py IMG.png"""
import sys
import numpy as np
from PIL import Image
im = Image.open(sys.argv[1]).convert('RGBA'); a = np.asarray(im).astype(int)
al = a[..., 3]; ys = np.nonzero((al > 128).any(1))[0]; y0, y1 = ys[0], ys[-1]; H = y1 - y0
xs = np.nonzero((al > 128).any(0))[0]; W = xs[-1] - xs[0]
cx = (xs[0] + xs[-1]) // 2
pct = lambda y: round(100 * (y - y0) / H, 1)
widths = [(y, (np.nonzero(al[y] > 128)[0][-1] - np.nonzero(al[y] > 128)[0][0]) / W) for y in range(y0, y1)]
def runs(mask):
    r = []; s = None
    for i, m in enumerate(mask):
        if m and s is None: s = i
        if not m and s is not None: r.append((s, i - 1)); s = None
    if s is not None: r.append((s, len(mask) - 1))
    return r
col = a[:, cx - 60:cx + 60, :3].mean(1)
sat = col.max(1) - col.min(1)
bands = [b for b in runs(sat > 70) if b[1] - b[0] > 3 and y0 < b[0] < y1]
print('H px', H, 'W/H %.3f' % (W / H))
print('bands %', [(pct(b[0]), pct(b[1])) for b in bands])
dark = (col.sum(1) < 330)
print('dark rows %', [(pct(b[0]), pct(b[1])) for b in runs(dark) if b[1] - b[0] > 2 and bands and bands[0][1] < b[0] < bands[-1][0]])
w = np.array([x[1] for x in widths])
for name, lo, hi in (('cap', 0.0, 0.10), ('crimp', 0.08, 0.22), ('neck', 0.16, 0.30)):
    seg = w[int(lo * H):int(hi * H)]
    print(name, 'width min/max %.3f/%.3f' % (seg.min(), seg.max()))
# silhouette transitions: rows where width crosses thresholds
for t in (0.95, 0.80, 0.70):
    r = [pct(y) for y, ww in widths if ww < t]
    print('rows with width <', t, ':', (min(r), max(r)) if r else None)
print('width profile (pct: width/W):', ' '.join('%d:%.2f' % (p, w[int(p / 100 * (H - 1))]) for p in range(0, 50, 2)))
