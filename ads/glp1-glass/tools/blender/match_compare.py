#!/usr/bin/env python3
"""Side-by-side check of a render against the client reference vial (same height, white ground, plus a difference strip).
  python3 tools/blender/match_compare.py RENDER.png REFERENCE.png OUT.jpg"""
import sys
from PIL import Image, ImageChops

def on_white(p):
    im = Image.open(p).convert('RGBA'); bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im)
    bb = im.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox()
    return bg.convert('RGB').crop(bb)

r, ref = on_white(sys.argv[1]), on_white(sys.argv[2])
H = ref.height
r = r.resize((round(r.width * H / r.height), H), Image.LANCZOS)
gap = 40
out = Image.new('RGB', (ref.width + r.width + gap * 3, H + gap * 2), 'white')
out.paste(ref, (gap, gap)); out.paste(r, (ref.width + gap * 2, gap))
out.save(sys.argv[3], quality=90)
print('ref', ref.size, 'render (scaled)', r.size, 'aspect ref %.3f render %.3f' % (ref.width / ref.height, r.width / r.height))
