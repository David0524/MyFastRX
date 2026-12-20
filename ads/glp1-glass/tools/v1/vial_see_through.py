#!/usr/bin/env python3
"""V1 price-card vials over her footage: the empty glass (below the crimp, above the meniscus) lets the footage through.
Only the bright backdrop seen in that glass is thinned (to 38 %); dark refraction edges, the stopper and specular
highlights stay solid, as do the cap, liquid and label.  python3 tools/v1/vial_see_through.py
  assets/vial/card/vial_{sema,tirz}_card.png -> vial_{sema,tirz}_card_st.png (client-approved look, Dec 2026)"""
import os
import numpy as np
from PIL import Image, ImageFilter
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'vial', 'card')
def sm(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
for d in ('sema', 'tirz'):
    im = np.asarray(Image.open(os.path.join(D, f'vial_{d}_card.png')).convert('RGBA')).astype(np.float32) / 255
    H = im.shape[0]; y = np.arange(H)[:, None] / H
    lum = im[..., :3] @ np.array([.2126, .7152, .0722], np.float32)
    band = sm(0.228, 0.245, y) * (1 - sm(0.432, 0.452, y))          # crimp bottom .. just above the meniscus
    m = band * sm(0.55, 0.70, lum) * (1 - sm(0.90, 0.985, lum))
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    a = im[..., 3] * (1 - m * (1 - 0.38))
    Image.fromarray((np.dstack([im[..., :3], a]) * 255 + .5).astype(np.uint8), 'RGBA').save(os.path.join(D, f'vial_{d}_card_st.png'))
    print('wrote', d)
