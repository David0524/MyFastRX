#!/usr/bin/env python3
"""Trim the Cycles card-vial sprites to their alpha bounds (+2 px) for the shared end card, which sizes a vial image by
its height. pricedrop/plates/<id>/still.png -> still_trim.png (8-bit RGBA, straight alpha)."""
import os, sys
from PIL import Image
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for jid in sys.argv[1:] or ['sema_card', 'tirz_card']:
    p = os.path.join(HERE, 'plates', jid, 'still.png')
    if not os.path.exists(p): print('missing', p); continue
    im = Image.open(p).convert('RGBA'); a = im.getchannel('A').point(lambda v: 255 if v > 6 else 0); x0, y0, x1, y1 = a.getbbox()
    im.crop((max(0, x0 - 2), max(0, y0 - 2), min(im.width, x1 + 2), min(im.height, y1 + 2))).save(os.path.join(HERE, 'plates', jid, 'still_trim.png'))
    print('trimmed', jid, (x0, y0, x1, y1))
