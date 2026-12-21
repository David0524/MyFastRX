#!/usr/bin/env python3
"""Extract the vial's outer silhouette from the client's approved reference (alpha) -> ref_profile.json for vial.py.

  python3 tools/blender/ref_profile.py [assets/vial/client/vial_sema.png]

Half-width per row = sum(alpha)/255/2 (sub-pixel), smoothed over 7 rows. Scale: the body is 24.0 mm across.
Rows map to height with z = (Y0 - y) * s, where Y0 is the row of the base plane at the silhouette sides (chosen so that
the heel's 92 %-width row sits at z = 0.27 mm, as on a 2 mm heel radius). The reference is a near-front view (camera
~3 deg up), so the side silhouette is the true radius profile to within a fraction of a pixel.
Output: glass outer profile from the heel top (z ~2.1) to the crimp's lower edge; crimp/cap radii and heights; label and
fill heights. vial.py revolves the glass profile directly (no parametric shoulder)."""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', 'assets', 'vial', 'client', 'vial_sema.png')
a = np.asarray(Image.open(SRC).convert('RGBA')).astype(float)
al = a[..., 3] / 255.0
H, W = al.shape
width = al.sum(1)                                   # sub-pixel silhouette width per row
k = 7
ws = np.convolve(width, np.ones(k) / k, mode='same')
body_px = np.median(width[1262:1345])               # bare glass below the label: the 24.0 mm body (the label sits proud)
s = 24.0 / body_px                                  # mm per px
# base plane: the row where the heel's width falls to 92 % sits at z = 0.27 mm (2 mm heel radius)
rows = np.arange(H)
heel_rows = rows[(rows > 1300) & (ws < 0.92 * body_px) & (ws > 0.5 * body_px)]
y92 = heel_rows.min()
Y0 = y92 + 0.27 / s
z = lambda y: (Y0 - y) * s

def first_row(cond, lo, hi, step=1):
    for y in range(lo, hi, step):
        if cond(y):
            return y
    return None

# segment boundaries from the width profile (top to bottom)
y_cap_side = first_row(lambda y: ws[y] > 0.90 * body_px, 0, 200)                  # cap side starts
y_crimp = first_row(lambda y: ws[y] < 0.88 * body_px, y_cap_side + 5, 300)        # step from cap to crimp
y_neck = first_row(lambda y: ws[y] < 0.70 * body_px, y_crimp + 5, 400)            # crimp curl -> glass neck
y_heel = first_row(lambda y: ws[y] < 0.99 * body_px, 1300, H)                     # body -> heel
glass = []
for y in range(y_neck + 4, y_heel, 3):
    glass.append((round(float(ws[y] / 2 * s), 4), round(float(z(y)), 4)))
glass = sorted(glass, key=lambda p: p[1])
cap_r = float(np.median(width[y_cap_side + 10:y_crimp - 10]) / 2 * s)
crimp_r = float(np.median(width[y_crimp + 10:y_neck - 15]) / 2 * s)
out = dict(source=os.path.relpath(SRC, HERE), mm_per_px=s, Y0=float(Y0), body_px=float(body_px),
           glass_outer=glass, z_glass_top=float(z(y_neck + 4)), z_crimp_bottom=float(z(y_neck)),
           z_crimp_top=float(z(y_crimp)), z_cap_side_top=float(z(y_cap_side)), z_top=float(z(int(np.argmax(al[:, W // 2] > 0.5)) + 14)),
           crimp_r=crimp_r, cap_r=cap_r, label_r=float(np.median(width[700:1200]) / 2 * s), label_top=float(z(608)), label_bottom=float(z(1243)), fill_z=float(z(552)))
json.dump(out, open(os.path.join(HERE, 'ref_profile.json'), 'w'), indent=1)
print({k: (round(v, 3) if isinstance(v, float) else (len(v) if isinstance(v, list) else v)) for k, v in out.items()})
