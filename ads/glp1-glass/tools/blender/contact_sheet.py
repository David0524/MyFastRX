#!/usr/bin/env python3
"""Contact sheet + web previews of the lookdev stills.
  python3 tools/blender/contact_sheet.py OUT_DIR SHOT[:caption] ... -> OUT_DIR/contact_sheet.jpg and OUT_DIR/preview/<shot>.jpg
16-bit PNGs from Cycles are converted to 8-bit sRGB; previews are 540x960 JPGs (small enough to commit)."""
import os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, '..', '..', 'assets', 'fonts', 'Geist-Medium.ttf')

def load(p):
    im = Image.open(p)
    if im.mode in ('I;16', 'I;16B', 'I'):
        im = im.point(lambda v: v / 257).convert('L')
    return im.convert('RGB')

def main():
    out = sys.argv[1]
    items = []
    for a in sys.argv[2:]:
        shot, _, cap = a.partition(':')
        items.append((shot, cap or shot))
    os.makedirs(os.path.join(out, 'preview'), exist_ok=True)
    tw, th = 432, 768
    cols = min(len(items), 3)
    rows = (len(items) + cols - 1) // cols
    pad, capt = 24, 46
    W = cols * tw + (cols + 1) * pad
    H = rows * (th + capt) + (rows + 1) * pad + 60
    sheet = Image.new('RGB', (W, H), (28, 30, 34))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(FONT, 22); ft = ImageFont.truetype(FONT, 26)
    d.text((pad, 22), 'MyFastRx Video 2 - vial lookdev (Blender 5.3.1 Cycles, CPU + OIDN)', font=ft, fill=(235, 238, 242))
    for i, (shot, cap) in enumerate(items):
        im = load(os.path.join(out, shot + '.png'))
        im.resize((540, 960), Image.LANCZOS).save(os.path.join(out, 'preview', shot + '.jpg'), quality=88)
        r, c = divmod(i, cols)
        x = pad + c * (tw + pad); y = 60 + pad + r * (th + capt + pad)
        sheet.paste(im.resize((tw, th), Image.LANCZOS), (x, y))
        d.text((x, y + th + 10), cap, font=f, fill=(200, 205, 212))
    sheet.save(os.path.join(out, 'contact_sheet.jpg'), quality=90)
    print('wrote', os.path.join(out, 'contact_sheet.jpg'), sheet.size)

if __name__ == '__main__':
    main()
