#!/usr/bin/env python3
"""Vial label artwork, generated in code (PIL, supersampled -> vector-sharp at texture scale).

Matched to the client's approved references (assets/vial/client/vial_{sema,tirz}.png, Dec 21, 2026), measured at
697 px across the body = 24 mm (29.04 px/mm):
  white paper, full wrap, 21.8 mm tall (vial z 7.2-29.0); a 1.9 mm colour band at the top edge, a 1.3 mm band at the
  bottom edge (Semaglutide BLUE, Tirzepatide TEAL, sampled from the PNGs); centred: drug name in bold navy, "GLP-1" in
  widely spaced caps, then the prescription symbol (R with a subscript x). No other text.
  python3 tools/blender/label_art.py -> tools/blender/cache/label_<drug>_{albedo,ink}.png (+ _preview.png)
Flat size 75.0 x 21.8 mm at 100 px/mm. Front centre of the vial = x 37.5 mm.

Type: DM Sans (OFL) Bold for the name, condensed to 84 % so that, wrapped on the 24 mm cylinder, the name spans the
reference's projected 20.1 mm at the reference height (the closest match to the reference letterforms: double-storey a,
single-storey g, slanted t). DM Sans SemiBold for "GLP-1" and the Rx."""
import math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, '..', '..', 'assets', 'fonts')
OUT = os.path.join(HERE, 'cache')
PX = 100                     # px per mm in the final texture
SS = 3                       # supersampling for drawing
import json as _json
_REF = _json.load(open(os.path.join(HERE, 'ref_profile.json')))
_S = _REF['mm_per_px']                 # mm per reference pixel (ref_profile.py)
W_MM, H_MM = 75.0, _REF['label_top'] - _REF['label_bottom']
R_LABEL = 12.145             # mm, printed-face radius on the vial (vial.py make_label)
NAVY = (20, 38, 67)          # sampled from the reference text
PAPER = (232, 232, 230)          # reference paper renders light grey (~220) in its centre
# Band albedo = reference band colour (sampled mid-band) lifted by the reference paper ratio (paper renders ~220 there):
DRUGS = {
    'semaglutide': dict(name='Semaglutide', band=(2, 96, 168)),    # ref mid-band ~ (2, 87, 151)
    'tirzepatide': dict(name='Tirzepatide', band=(1, 124, 120)),   # ref mid-band ~ (1, 111, 108)
}
# measured in reference pixels (label top = row 608), converted with the reference scale
TOP_BAND, BOT_BAND = 57 * _S, 23 * _S          # reference: 57 px top band, 23 px bottom band (not equal)
NAME_TOP, NAME_INK_H = (785 - 608) * _S, 127 * _S   # ink box incl. ascenders/descender
NAME_PROJ_W = 585 * _S                         # projected width of the name
GLP_TOP, GLP_CAP, GLP_W = (951 - 608) * _S, 52 * _S, 245 * _S
RX_TOP, RX_H = (1049 - 608) * _S, 61 * _S

def font(name, size_px):
    return ImageFont.truetype(os.path.join(FONTS, name), max(1, round(size_px)))

def mm(v):
    return round(v * PX * SS)

def arc_for_projected(w_proj):
    """Flat width that projects to w_proj when wrapped on the label cylinder and seen front-on."""
    return 2 * R_LABEL * math.asin(min(1.0, w_proj / (2 * R_LABEL)))

def draw_text_box(img, text, f, box_top_mm, target_h_mm, target_w_mm, fill, tracking_px=0, embolden=0):
    """Render text, scale its ink box to (target_w, target_h) mm, paste centred at box_top."""
    tmp = Image.new('L', (int(f.size * (len(text) + 2) * 1.2 + tracking_px * len(text)), int(f.size * 2.2)), 0)
    d = ImageDraw.Draw(tmp)
    x = f.size * 0.5
    for ch in text:
        d.text((x, f.size * 0.4), ch, font=f, fill=255)
        x += d.textlength(ch, font=f) + tracking_px
    if embolden:          # the reference name is a touch heavier than DM Sans Bold: dilate the strokes slightly
        tmp = tmp.filter(ImageFilter.MaxFilter(embolden))
    bb = tmp.getbbox(); glyph = tmp.crop(bb)
    tw, th = mm(target_w_mm), mm(target_h_mm)
    glyph = glyph.resize((tw, th), Image.LANCZOS)
    cx = mm(W_MM / 2)
    x0, y0 = cx - tw // 2, mm(box_top_mm)
    col = Image.new('RGB', glyph.size, fill)
    img['alb'].paste(col, (x0, y0), glyph)
    img['ink'].paste(255, (x0, y0), glyph)

def draw(drug):
    cfg = DRUGS[drug]
    W, H = mm(W_MM), mm(H_MM)
    img = dict(alb=Image.new('RGB', (W, H), PAPER), ink=Image.new('L', (W, H), 0))
    for k, c in (('alb', cfg['band']), ('ink', 255)):
        d = ImageDraw.Draw(img[k])
        d.rectangle([0, 0, W, mm(TOP_BAND)], fill=c)
        d.rectangle([0, mm(H_MM - BOT_BAND), W, H], fill=c)
    # name: DM Sans Bold, natural proportions condensed so the ink box is NAME_INK_H tall and projects to NAME_PROJ_W
    fb = font('DMSans-Bold.ttf', 400)
    draw_text_box(img, cfg['name'], fb, NAME_TOP, NAME_INK_H, arc_for_projected(NAME_PROJ_W), NAVY, embolden=9)
    # GLP-1: regular, widely tracked (tracking ~0.62 em, matching the reference letter gaps)
    fr = font('DMSans-SemiBold.ttf', 400)
    # natural letter proportions: pick the tracking whose ink box has the reference width/height ratio
    tw = arc_for_projected(GLP_W)
    def ratio(tr):
        t = Image.new('L', (6000, 900), 0); dd = ImageDraw.Draw(t); x = 100
        for ch in 'GLP-1':
            dd.text((x, 100), ch, font=fr, fill=255); x += dd.textlength(ch, font=fr) + tr
        bb = t.getbbox(); return (bb[2] - bb[0]) / (bb[3] - bb[1])
    lo, hi = 0.0, 1200.0
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ratio(mid) < tw / GLP_CAP else (lo, mid)
    draw_text_box(img, 'GLP-1', fr, GLP_TOP, GLP_CAP, tw, NAVY, tracking_px=lo)
    # prescription symbol: R with a subscript x tucked under its leg (reference); built from DM Sans so it reads "Rx"
    rx = Image.new('L', (900, 900), 0); d = ImageDraw.Draw(rx)
    fR = font('DMSans-SemiBold.ttf', 520); fx = font('DMSans-SemiBold.ttf', 420)
    d.text((100, 60), 'R', font=fR, fill=255)
    bbR = d.textbbox((100, 60), 'R', font=fR)
    xb = d.textbbox((0, 0), 'x', font=fx)
    # x tucked under the R's leg: its top at ~58 % of the R's height, its left edge at ~62 % of the R's width
    d.text((bbR[0] + (bbR[2] - bbR[0]) * 0.62 - xb[0], bbR[1] + (bbR[3] - bbR[1]) * 0.58 - xb[1]), 'x', font=fx, fill=255)
    g = rx.crop(rx.getbbox())
    h = mm(RX_H); w = round(g.width * h / g.height)
    g = g.resize((w, h), Image.LANCZOS)
    x0, y0 = mm(W_MM / 2) - w // 2, mm(RX_TOP)
    img['alb'].paste(Image.new('RGB', g.size, NAVY), (x0, y0), g); img['ink'].paste(255, (x0, y0), g)
    # downsample (supersampled AA), then a ~1 px soften so print edges are not vector-perfect
    alb = img['alb'].resize((round(W_MM * PX), round(H_MM * PX)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
    ink = img['ink'].resize(alb.size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
    os.makedirs(OUT, exist_ok=True)
    alb.save(os.path.join(OUT, f'label_{drug}_albedo.png'))
    ink.save(os.path.join(OUT, f'label_{drug}_ink.png'))
    return alb

if __name__ == '__main__':
    for k in DRUGS:
        im = draw(k)
        im.resize((im.width // 4, im.height // 4), Image.LANCZOS).save(os.path.join(OUT, f'label_{k}_preview.png'))
        print('wrote', k, im.size)
