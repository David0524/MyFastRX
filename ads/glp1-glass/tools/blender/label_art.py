#!/usr/bin/env python3
"""Vial label artwork, generated in code (PIL, supersampled -> vector-sharp at texture scale).

One shared design for both vials; only the drug name and the accent colour differ.
  python3 tools/blender/label_art.py            -> tools/blender/cache/label_<drug>_{albedo,rough,ink}.png
Label is 62.0 x 20.5 mm flat (wraps ~293 deg of a 24.2 mm vial, leaving a ~13 mm clear window at the back).
Texture: 100 px/mm -> 6200 x 2050. Front centre of the vial = x 31 mm.

Content rules (brief + FDA Nov 2026 letters): "Compounded <Drug>", an Rx symbol, "Rx only", "For subcutaneous injection",
blank Lot/Exp fields. NO dose, NO concentration, NO manufacturer, NO MyFastRx mark, no real-brand trade dress."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, '..', '..', 'assets', 'fonts')
OUT = os.path.join(HERE, 'cache')
PX = 100                     # px per mm in the final texture
SS = 3                       # supersampling for drawing
W_MM, H_MM = 62.0, 20.5
NAVY = (0, 29, 69)
INK2 = (74, 88, 110)         # secondary text: navy-grey
PAPER = (250, 250, 248)      # coated label stock, a hair warm of pure white
DRUGS = {                    # accent = brand palette (src/scene.mjs COLORS): teal #14A3B8, blue #0071FE
    'semaglutide': dict(name='Semaglutide', accent=(20, 163, 184)),
    'tirzepatide': dict(name='Tirzepatide', accent=(0, 113, 254)),
}

def font(name, mm):
    return ImageFont.truetype(os.path.join(FONTS, name), max(1, round(mm * PX * SS)))

def mm(v):
    return round(v * PX * SS)

def ctext(d, cx, y_mm, s, f, fill, tracking=0.0):
    """Centre text at cx (mm); y is the cap-top in mm. tracking in em."""
    if tracking:
        widths = [d.textlength(ch, font=f) for ch in s]
        extra = tracking * f.size
        total = sum(widths) + extra * (len(s) - 1)
        x = mm(cx) - total / 2
        top = d.textbbox((0, 0), 'H', font=f)[1]
        for ch, w in zip(s, widths):
            d.text((x, mm(y_mm) - top), ch, font=f, fill=fill)
            x += w + extra
        return total
    w = d.textlength(s, font=f)
    top = d.textbbox((0, 0), 'H', font=f)[1]
    d.text((mm(cx) - w / 2, mm(y_mm) - top), s, font=f, fill=fill)
    return w

def ltext(d, x_mm, y_mm, s, f, fill):
    top = d.textbbox((0, 0), 'H', font=f)[1]
    d.text((mm(x_mm), mm(y_mm) - top), s, font=f, fill=fill)
    return d.textlength(s, font=f)

DEJAVU_B = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'   # has U+211E PRESCRIPTION TAKE (Bitstream Vera licence)

def rx_symbol(d, x_mm, y_mm, h_mm, fill):
    """Prescription symbol U+211E from DejaVu Sans Bold, scaled so its R cap height = h_mm; cap-top at y_mm."""
    if os.path.exists(DEJAVU_B):
        f = ImageFont.truetype(DEJAVU_B, max(1, round(h_mm / 0.73 * PX * SS)))
        top = d.textbbox((0, 0), 'R', font=f)[1]
        d.text((mm(x_mm), mm(y_mm) - top), '\u211e', font=f, fill=fill)
        return d.textlength('\u211e', font=f) / (PX * SS)
    return rx_symbol_drawn(d, x_mm, y_mm, h_mm, fill)

def rx_symbol_drawn(d, x_mm, y_mm, h_mm, fill):
    """Prescription symbol: an R whose leg runs long and is crossed by a short stroke (the U+211E form),
    built from the Geist R so it matches the label type."""
    f = font('Geist-SemiBold.ttf', h_mm / 0.72)
    top = d.textbbox((0, 0), 'R', font=f)[1]
    x0, y0 = mm(x_mm), mm(y_mm) - top
    d.text((x0, y0), 'R', font=f, fill=fill)
    bb = d.textbbox((x0, y0), 'R', font=f)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    sw = max(2, round(h * 0.125))           # stroke width ~ Geist SemiBold stem
    # extend the leg below the baseline
    lx0, ly0 = bb[0] + w * 0.55, bb[1] + h * 0.55
    lx1, ly1 = bb[0] + w * 1.05, bb[3] + h * 0.28
    d.line([(lx0, ly0), (lx1, ly1)], fill=fill, width=sw)
    # crossing stroke
    cx, cy = bb[0] + w * 0.86, bb[3] + h * 0.02
    L = h * 0.30
    d.line([(cx - L * 0.55, cy + L * 0.5), (cx + L * 0.55, cy - L * 0.5)], fill=fill, width=sw)
    return bb[2] - bb[0]

def draw(drug):
    cfg = DRUGS[drug]
    A = cfg['accent']
    W, H = mm(W_MM), mm(H_MM)
    alb = Image.new('RGB', (W, H), PAPER)
    ink = Image.new('L', (W, H), 0)          # ink coverage -> roughness/specular split in the shader
    da, di = ImageDraw.Draw(alb), ImageDraw.Draw(ink)

    def both(fn):
        fn(da, None); fn(di, 255)

    CX = W_MM / 2
    # top accent band + navy hairline beneath it; bottom accent band
    both(lambda d, c: d.rectangle([0, 0, W, mm(2.6)], fill=c if c is not None else A))
    both(lambda d, c: d.rectangle([0, mm(3.05), W, mm(3.05 + 0.12)], fill=c if c is not None else NAVY))
    both(lambda d, c: d.rectangle([0, mm(H_MM - 1.5), W, H], fill=c if c is not None else A))

    # Front panel ----------------------------------------------------------------------------------
    f_eye = font('Geist-Medium.ttf', 1.85)
    f_name = font('Geist-SemiBold.ttf', 4.55)
    f_small = font('DMSans-Medium.ttf', 1.42)
    both(lambda d, c: ctext(d, CX, 5.15, 'Compounded', f_eye, c if c is not None else INK2, tracking=0.04))
    both(lambda d, c: ctext(d, CX, 7.85, cfg['name'], f_name, c if c is not None else NAVY, tracking=-0.012))
    both(lambda d, c: d.rectangle([mm(CX - 5.0), mm(12.25), mm(CX + 5.0), mm(12.25 + 0.28)], fill=c if c is not None else A))
    both(lambda d, c: ctext(d, CX, 13.55, 'For subcutaneous injection', f_small, c if c is not None else INK2))
    # Rx symbol, centred at the foot of the front panel
    # Plain "Rx" (client, Dec 20: the U+211E glyph read as "Px" at label size), bold accent "Rx" + navy "only"
    f_rx = font('Geist-Bold.ttf', 2.3)
    f_only = font('Geist-SemiBold.ttf', 2.3)
    def rx_row(d, c):
        w1 = d.textlength('Rx', font=f_rx) / (PX * SS); gap = 0.55
        w2 = d.textlength('only', font=f_only) / (PX * SS)
        x = CX - (w1 + gap + w2) / 2
        ltext(d, x, 15.6, 'Rx', f_rx, c if c is not None else A)
        ltext(d, x + w1 + gap, 15.6, 'only', f_only, c if c is not None else NAVY)
    both(rx_row)

    # Left side panel: blank Lot / Exp fields ------------------------------------------------------
    f_lab = font('DMSans-Medium.ttf', 1.25)
    LX = 3.2
    for i, lab in enumerate(['Lot', 'Exp']):
        y = 6.2 + i * 4.2
        both(lambda d, c, lab=lab, y=y: ltext(d, LX, y, lab, f_lab, c if c is not None else INK2))
        both(lambda d, c, y=y: d.rectangle([mm(LX + 3.0), mm(y + 1.1), mm(LX + 11.2), mm(y + 1.1 + 0.08)],
                                           fill=c if c is not None else INK2))
    # Right side panel: storage-agnostic, generic Rx statements ------------------------------------
    RX = W_MM - 3.2
    f_r = font('DMSans-Medium.ttf', 1.25)
    f_rb = font('Geist-SemiBold.ttf', 1.35)
    for i, s in enumerate(['', 'Keep out of reach', 'of children.', 'Use only as', 'directed.']):
        def t(d, c, s=s, i=i):
            w = d.textlength(s, font=f_r) / (PX * SS)
            ff = f_rb if i == 0 else f_r
            w = d.textlength(s, font=ff) / (PX * SS)
            ltext(d, RX - w, 4.9 + i * 2.15 + (0.7 if i >= 1 else 0) + (0.7 if i >= 3 else 0), s, ff, c if c is not None else (NAVY if i == 0 else INK2))
        both(t)

    # downsample (supersampled AA), then a ~1 px soften so print edges are not vector-perfect
    alb = alb.resize((round(W_MM * PX), round(H_MM * PX)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
    ink = ink.resize(alb.size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
    os.makedirs(OUT, exist_ok=True)
    alb.save(os.path.join(OUT, f'label_{drug}_albedo.png'))
    ink.save(os.path.join(OUT, f'label_{drug}_ink.png'))
    return alb

if __name__ == '__main__':
    for k in DRUGS:
        im = draw(k)
        im.resize((im.width // 4, im.height // 4), Image.LANCZOS).save(os.path.join(OUT, f'label_{k}_preview.png'))
        print('wrote', k, im.size)
