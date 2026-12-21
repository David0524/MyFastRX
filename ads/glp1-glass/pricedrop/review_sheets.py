#!/usr/bin/env python3
"""Review sheets for the Video 2 animatic: every cut (frame before / on / after) and every type beat (its landing frame
and 2 frames later), shown (a) at PHONE SIZE: 390 px wide, the physical width a 1080-wide video has on a phone, and
(b) at 100 %: the landed text element cropped 1:1 from the master. Frames come from the rendered MP4, so motion blur,
grain and encoding are what the viewer gets.
    python3 pricedrop/review_sheets.py <vo> [ratio]   -> pricedrop/out/<vo>/review_<vo>_<ratio>_{phone,100}.jpg"""
import io, json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
VO = sys.argv[1] if len(sys.argv) > 1 else 'gia4'; R = sys.argv[2] if len(sys.argv) > 2 else '9x16'
TL = json.load(open(os.path.join(HERE, f'timeline_{VO}.json'))); F = TL['formats'][R]
MP4 = os.path.join(HERE, 'out', VO, R, f'animatic_{VO}_{R}.mp4')
META = {int(k): v for k, v in json.load(open(os.path.join(HERE, 'out', VO, R, 'meta.json'))).items()}
FD = os.path.join(HERE, '..', 'assets', 'fonts', 'geist-1.9'); fnt = lambda w, p: ImageFont.truetype(os.path.join(FD, f'Geist-{w}.ttf'), p)

def frames(fs):
    sel = '+'.join(f'eq(n\\,{f})' for f in fs)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', MP4, '-vf', f'select={sel}', '-vsync', '0', '-f', 'image2pipe', '-vcodec', 'png', '-'],
                         capture_output=True).stdout
    out, i = [], 0
    while i < len(raw):
        j = raw.find(b'IEND', i) + 8; out.append(Image.open(io.BytesIO(raw[i:j])).convert('RGB')); i = j
    return dict(zip(sorted(fs), out))

checks = []   # (frame, label)
for c in TL['cuts']: checks += [(c - 1, f'cut f{c}: before'), (c, f'cut f{c}: on'), (c + 1, f'cut f{c}: after')]
for e in TL['type']['elements']:
    if e.get('f_land') is None or e['kind'] == 'disclaimer': continue
    checks += [(e['f_land'], f'{e["id"]} lands'), (min(TL['frames'] - 1, e['f_land'] + 2), f'{e["id"]} +2')]
    if e.get('f_out') is not None: checks.append((e['f_out'] + 2, f'{e["id"]} exiting'))
for v in TL['vo']:
    for w, f in v['words'].items(): checks.append((f, f'VO "{w}"'))
checks.append((TL['frames'] - 1, 'last frame'))
checks = sorted({f: l for f, l in sorted(checks, key=lambda x: x[0]) if 0 <= f < TL['frames']}.items())
img = frames([f for f, _ in checks])

# (a) phone size
PW = 390; PH = round(PW * F['h'] / F['w']); cols = 8; pad = 14; lab = 34
rows = (len(checks) + cols - 1) // cols
S = Image.new('RGB', (cols * (PW + pad) + pad, 70 + rows * (PH + lab + pad)), (30, 32, 36)); d = ImageDraw.Draw(S)
d.text((pad, 18), f'V2 {VO} {R}: every cut and type beat at phone size ({PW} px wide = a 1080-wide video on a phone)', font=fnt('SemiBold', 26), fill=(240, 240, 240))
for k, (f, l) in enumerate(checks):
    x = pad + (k % cols) * (PW + pad); y = 70 + (k // cols) * (PH + lab + pad)
    S.paste(img[f].resize((PW, PH), Image.LANCZOS), (x, y))
    d.text((x, y + PH + 6), f'f{f} {f / TL["fps"]:.2f}s  {l}'[:46], font=fnt('Medium', 17), fill=(220, 225, 235))
S.save(os.path.join(HERE, 'out', VO, f'review_{VO}_{R}_phone.jpg'), quality=86)

# (b) 100 %: each landed element's text runs, cropped 1:1 (+24 px)
crops = []
for e in TL['type']['elements']:
    if e.get('f_land') is None or e['kind'] in ('disclaimer',): continue
    # settled pose: the hold midpoint (whip / tilt settles can outlast f_land + 3)
    hold_end = e['f_out'] if e.get('f_out') is not None else e['f_land'] + 30
    f = min(TL['frames'] - 1, (e['f_land'] + hold_end) // 2 if e['kind'] != 'sharedCard' else TL['frames'] - 1)
    its = [i for i in META[f]['items'] if i['alpha'] > 0.5 and (i['id'].startswith(e['id']) or (e['kind'] == 'sharedCard'))]
    if f not in img: img.update(frames([f]))
    if not its: continue
    x0 = max(0, min(i['bbox'][0] for i in its) - 24); y0 = max(0, min(i['bbox'][1] for i in its) - 24)
    x1 = min(F['w'], max(i['bbox'][2] for i in its) + 24); y1 = min(F['h'], max(i['bbox'][3] for i in its) + 24)
    crops.append((f'{e["id"]} @f{f}', img[f].crop((int(x0), int(y0), int(x1), int(y1)))))
fd = max(f for f in META); dis = [i for i in META[200]['items'] if i['id'].startswith('disclaimer')]
if dis:
    x0 = min(i['bbox'][0] for i in dis) - 16; y0 = min(i['bbox'][1] for i in dis) - 16; x1 = max(i['bbox'][2] for i in dis) + 16; y1 = max(i['bbox'][3] for i in dis) + 16
    img.update(frames([200])); crops.append(('disclaimer @f200', img[200].crop((int(x0), int(y0), int(x1), int(y1)))))
W = max(c.width for _, c in crops) + 40; H = sum(c.height + 44 for _, c in crops) + 70
S = Image.new('RGB', (W, H), (30, 32, 36)); d = ImageDraw.Draw(S); y = 60
d.text((20, 16), f'V2 {VO} {R}: landed type at 100 %', font=fnt('SemiBold', 26), fill=(240, 240, 240))
for l, c in crops:
    d.text((20, y), l, font=fnt('Medium', 18), fill=(220, 225, 235)); S.paste(c, (20, y + 26)); y += c.height + 44
S.save(os.path.join(HERE, 'out', VO, f'review_{VO}_{R}_100.jpg'), quality=90)
print('review sheets:', len(checks), 'phone-size frames,', len(crops), '100 % crops')
