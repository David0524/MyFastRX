#!/usr/bin/env python3
"""Compare a render with the client reference vial.
  python3 tools/blender/match_compare.py RENDER.png REFERENCE.png OUT_PREFIX
-> OUT_PREFIX_side.jpg  (reference left, render right, same height, on white)
-> OUT_PREFIX_diff.png  (silhouette overlay: grey = both, red = reference only, blue = render only)
and prints the silhouette mismatch: XOR pixels / reference silhouette pixels, after scaling the render's alpha bounding box
to the reference's height and centring it horizontally (no other fitting)."""
import sys
import numpy as np
from PIL import Image

def load(p):
    im = Image.open(p).convert('RGBA')
    bb = im.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox()
    return im.crop(bb)

ref, r = load(sys.argv[2]), load(sys.argv[1])
H = ref.height
r = r.resize((round(r.width * H / r.height), H), Image.LANCZOS)
# silhouette overlay on a common canvas, horizontally centred
Wc = max(ref.width, r.width) + 20
def place(im):
    c = Image.new('RGBA', (Wc, H), (0, 0, 0, 0)); c.paste(im, ((Wc - im.width) // 2, 0)); return c
A = np.asarray(place(ref).getchannel('A')) > 127
B = np.asarray(place(r).getchannel('A')) > 127
xor = A ^ B
mis = xor.sum() / A.sum() * 100
diff = np.full((H, Wc, 3), 255, np.uint8)
diff[A & B] = (200, 200, 200)
diff[A & ~B] = (220, 40, 40)
diff[B & ~A] = (40, 80, 220)
Image.fromarray(diff).save(sys.argv[3] + '_diff.png')
def on_white(im):
    bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im); return bg.convert('RGB')
gap = 40
out = Image.new('RGB', (ref.width + r.width + gap * 3, H + gap * 2), 'white')
out.paste(on_white(ref), (gap, gap)); out.paste(on_white(r), (ref.width + gap * 2, gap))
out.save(sys.argv[3] + '_side.jpg', quality=90)
# where is the mismatch? by vertical band (top cap ... bottom)
bands = [(0, .10, 'cap'), (.10, .21, 'crimp'), (.21, .40, 'neck+shoulder'), (.40, .90, 'body/label'), (.90, 1.0, 'heel')]
per = ', '.join('%s %.2f%%' % (n, xor[int(a * H):int(b * H)].sum() / A.sum() * 100) for a, b, n in bands)
print('silhouette mismatch %.2f%% of the reference area (%s); aspect ref %.3f render %.3f'
      % (mis, per, ref.width / ref.height, r.width / r.height))

# ---- region tone check: mean RGB in matched regions (fractions of the reference bbox), render vs reference
REGIONS = {                       # (x0, x1, y0, y1) as fractions of the aligned bbox
    'cap':          (0.30, 0.70, 0.035, 0.07),
    'crimp_upper':  (0.30, 0.70, 0.10, 0.13),
    'crimp_lower':  (0.30, 0.70, 0.15, 0.18),
    'neck_glass':   (0.35, 0.65, 0.21, 0.25),
    'shoulder_edge':(0.06, 0.16, 0.31, 0.35),
    'body_edge_L':  (0.005, 0.04, 0.47, 0.52),
    'label_centre': (0.42, 0.58, 0.47, 0.52),
    'label_edge_L': (0.015, 0.06, 0.70, 0.76),
    'label_edge_R': (0.94, 0.985, 0.70, 0.76),
    'body_below':   (0.35, 0.65, 0.875, 0.92),
    'base':         (0.30, 0.70, 0.955, 0.985),
}
def means(im):
    rgb = np.asarray(on_white(im)).astype(float); h, w = rgb.shape[:2]
    return {k: rgb[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)].reshape(-1, 3).mean(0) for k, (x0, x1, y0, y1) in REGIONS.items()}
ma, mb = means(ref), means(r)
worst = 0
print('%-14s %-16s %-16s %s' % ('region', 'reference', 'render', 'max|d|'))
for k in REGIONS:
    d = np.abs(ma[k] - mb[k]).max(); worst = max(worst, d)
    print('%-14s %-16s %-16s %4.0f%s' % (k, tuple(int(v) for v in ma[k]), tuple(int(v) for v in mb[k]), d, '' if d <= 8 else '  <-'))
print('worst region diff: %.0f levels' % worst)

# ---- print / band uniformity (render and reference): ink mean in left/centre/right thirds of the name; top band at
# centre vs 1/4 width
def uniformity(im, label):
    rgb = np.asarray(on_white(im)).astype(float); h, w = rgb.shape[:2]
    name = rgb[int(0.535 * h):int(0.62 * h), int(0.08 * w):int(0.92 * w)]
    ink = name.sum(2) < 330
    thirds = []
    for i in range(3):
        sl = slice(i * name.shape[1] // 3, (i + 1) * name.shape[1] // 3)
        px = name[:, sl][ink[:, sl]]
        thirds.append(px.mean(0) if len(px) else np.array([np.nan] * 3))
    sat = rgb.max(2) - rgb.min(2)
    rows = [y for y in range(int(0.38 * h), int(0.50 * h)) if sat[y, w // 2] > 60]
    band = rgb[rows[len(rows) // 4]:rows[3 * len(rows) // 4]] if rows else rgb[:1]
    bc, bq = band[:, int(0.47 * w):int(0.53 * w)].reshape(-1, 3).mean(0), band[:, int(0.22 * w):int(0.28 * w)].reshape(-1, 3).mean(0)
    ink_spread = max(np.abs(thirds[i] - thirds[j]).max() for i in range(3) for j in range(3))
    print('%-9s name ink L/C/R %s  spread %.0f | top band centre %s vs 1/4 %s  diff %.0f' % (
        label, ' '.join(str(tuple(int(v) for v in t)) for t in thirds), ink_spread,
        tuple(int(v) for v in bc), tuple(int(v) for v in bq), np.abs(bc - bq).max()))
uniformity(ref, 'reference'); uniformity(r, 'render')
