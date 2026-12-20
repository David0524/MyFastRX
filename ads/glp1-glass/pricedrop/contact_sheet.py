#!/usr/bin/env python3
"""Storyboard contact sheets from the rendered animatic (frames pulled from the MP4, so they show the real motion blur).
    python3 pricedrop/contact_sheet.py  -> pricedrop/previews/storyboard_9x16.jpg (the 20 board frames with timing,
                                           VO, type and SFX notes) and pricedrop/previews/formats_sheet.jpg (key frames
                                           in 9:16 / 4:5 / 1:1 with their safe zones)"""
import io, json, os, subprocess
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
import sys
VO = sys.argv[1] if len(sys.argv) > 1 else 'gia4'
TL = json.load(open(os.path.join(HERE, f'timeline_{VO}.json')))
FD = os.path.join(HERE, '..', 'assets', 'fonts', 'geist-1.9')
fnt = lambda wt, px: ImageFont.truetype(os.path.join(FD, f'Geist-{wt}.ttf'), px)
os.makedirs(os.path.join(HERE, 'previews'), exist_ok=True)

def frame(r, f):
    mp4 = os.path.join(HERE, 'out', VO, r, f'animatic_{VO}_{r}.mp4')
    png = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-vf', f'select=eq(n\\,{f})', '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'png', '-'],
                         capture_output=True).stdout
    return Image.open(io.BytesIO(png)).convert('RGB')

def wrap(d, s, f, w):
    out, cur = [], ''
    for word in s.split():
        t = (cur + ' ' + word).strip()
        if d.textlength(t, font=f) <= w: cur = t
        else: out.append(cur); cur = word
    return out + [cur]

INK, MUTE, BLUE, BG = (20, 28, 40), (95, 105, 120), (1, 113, 253), (244, 245, 247)
# ---------------------------------------------------------------- 9:16 board
TW, TH, CAPH, COLS, PAD = 300, 533, 190, 5, 22
board = TL['board']; rows = (len(board) + COLS - 1) // COLS
W = COLS * TW + (COLS + 1) * PAD; H = 170 + rows * (TH + CAPH + PAD) + PAD
sheet = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(sheet)
d.text((PAD, 24), 'MyFastRx Video 2 "GLP-1 Prices Just Dropped": animatic storyboard (9:16)', font=fnt('Bold', 34), fill=INK)
d.text((PAD, 74), f'Concept A "The 1 in GLP-1". VO: {TL["vo"][0]["status"].split(": ")[-1]}. {TL["duration_s"]:.1f} s = {TL["frames"]} frames at 30 fps, '
                  f'120 BPM (1 beat = 15 frames). Vials: Blender Cycles renders.', font=fnt('Medium', 20), fill=MUTE)
d.text((PAD, 104), 'Each frame: f# / seconds / bar.beat, what happens, the VO line under it (measured), SFX cue.',
       font=fnt('Medium', 20), fill=MUTE)
for k, b in enumerate(board):
    r_, c_ = divmod(k, COLS); x = PAD + c_ * (TW + PAD); y = 170 + r_ * (TH + CAPH + PAD)
    im = frame('9x16', b['f']).resize((TW, TH), Image.LANCZOS); sheet.paste(im, (x, y))
    d.rectangle([x, y + TH, x + TW, y + TH + CAPH], fill=(255, 255, 255))
    shot = next(s for s in TL['shots'] if s['f0'] <= b['f'] <= s['f1'])
    d.text((x + 10, y + TH + 8), f'f{b["f"]}  {b["f"] / TL["fps"]:.2f}s  bar {b["grid"]}', font=fnt('Bold', 19), fill=BLUE)
    d.text((x + TW - 10, y + TH + 8), shot['id'], font=fnt('Bold', 19), fill=MUTE, anchor='ra')
    yy = y + TH + 36
    for line in wrap(d, b['caption'], fnt('SemiBold', 17), TW - 20)[:3]:
        d.text((x + 10, yy), line, font=fnt('SemiBold', 17), fill=INK); yy += 22
    vo = next((v for v in TL['vo'] if v['f0'] - 3 <= b['f'] <= v['f1']), None)
    for line in wrap(d, f'VO: {vo["text"]}' if vo else 'VO: (none)', fnt('Medium', 15), TW - 20)[:2]:
        d.text((x + 10, yy + 4), line, font=fnt('Medium', 15), fill=MUTE); yy += 19
    sfx = [s['id'] for s in TL['sfx'] if abs(s['f'] - b['f']) <= 3]
    if sfx: d.text((x + 10, yy + 8), 'SFX: ' + ', '.join(sfx)[:40], font=fnt('Medium', 15), fill=(170, 110, 0))
sheet.save(os.path.join(HERE, 'previews', f'storyboard_{VO}_9x16.jpg'), quality=88)
print(f'wrote previews/storyboard_{VO}_9x16.jpg', sheet.size)

# ---------------------------------------------------------------- formats sheet with safe zones
E = TL['events']; KEY = [4, 46, E['tirz'] + 1, E['b1'] + 13, E['b2'] + 4, E['b3'] + 3, TL['frames'] - 1]
scale = 0.24
cols = [('9x16', 1080, 1920), ('4x5', 1080, 1350), ('1x1', 1080, 1080)]
cw = round(1080 * scale); rowh = round(1920 * scale) + 40
W = PAD + len(KEY) * (cw + PAD); H = 120 + len(cols) * (rowh + PAD)
sh = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(sh)
d.text((PAD, 22), 'Video 2: one plate, three layouts (green = text safe box, red = platform UI zones)', font=fnt('Bold', 30), fill=INK)
d.text((PAD, 66), 'Vials are rendered once on a 1080x1920 plate; 4:5 and 1:1 are vertical crop windows of it. Type is re-laid out per format, never cropped.',
       font=fnt('Medium', 18), fill=MUTE)
for ri, (r, w, h) in enumerate(cols):
    S = TL['formats'][r]['safe']
    for k, f in enumerate(KEY):
        x = PAD + k * (cw + PAD); y = 120 + ri * (rowh + PAD)
        im = frame(r, f).convert('RGBA')
        ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        for box in [(0, 0, w, S['y0']), (0, S['y1'], w, h), (0, S['y0'], S['x0'], S['y1']), (S['x1'], S['y0'], w, S['y1'])]:
            od.rectangle(box, fill=(255, 40, 40, 48))
        od.rectangle([S['x0'], S['y0'], S['x1'], S['y1']], outline=(24, 201, 100, 255), width=5)
        im = Image.alpha_composite(im, ov).convert('RGB').resize((cw, round(h * scale)), Image.LANCZOS)
        sh.paste(im, (x, y))
        d.text((x, y + round(h * scale) + 6), f'{r}  f{f}', font=fnt('SemiBold', 16), fill=INK)
sh.save(os.path.join(HERE, 'previews', f'formats_sheet_{VO}.jpg'), quality=88)
print(f'wrote previews/formats_sheet_{VO}.jpg', sh.size)
