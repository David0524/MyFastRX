#!/usr/bin/env python3
"""Video 2 "GLP-1 Prices Just Dropped": authoring source for pricedrop/timeline.json.

timeline.json is the contract. It drives the three.js animatic (pricedrop/web), the Blender Cycles vial plates (camera and
vial transforms, light sweeps, liquid level) and the music/SFX build (beat grid, hits, VO windows). This script only
exists so the numbers are computed instead of typed: vial placements are authored as screen intents in the shared
1080x1920 plate (centre x/y and on-screen height in px) and converted to world space (cm) here, then baked per frame so
every consumer reads exactly the same values. Schema: pricedrop/TIMELINE_SCHEMA.md.

    python3 pricedrop/build_timeline.py            -> pricedrop/timeline.json
"""
import json, math, os, sys
from PIL import ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, '..', 'assets', 'fonts', 'geist-1.9')
def font(wt, px): return ImageFont.truetype(os.path.join(FONTS, f'Geist-{wt}.ttf'), px)
def tw(s, wt, px, track=0.0): return font(wt, px).getlength(s) + track * px * max(0, len(s) - 1)

# ------------------------------------------------------------------------------------------------ grid
FPS, BPM = 30, 120
FPB = FPS * 60 // BPM            # 15 frames per beat
FPBAR = FPB * 4                  # 60 frames per bar
BARS = 9.25
N = int(BARS * FPBAR)            # 555 frames = 18.5 s: fits the longer read (Talia, speech ends 16.86 s), keeps the
                                 # complete end card >= 3.8 s and the logo on screen <= 25 % of the spot
def bb(f):                       # frame -> "bar.beat" (1-based), with the frame offset inside the beat
    bar, r = divmod(f, FPBAR); beat, off = divmod(r, FPB)
    return f'{bar + 1}.{beat + 1}' + (f'+{off}f' if off else '')

# ------------------------------------------------------------------------------------------------ copy (exact, from the brief)
DISCLAIMER = ('MyFastRx does not manufacture medications. Product appearance and labeling may vary. '
              'Compounded medications are not FDA-approved. Prescription required. Results may vary.')
# Two versions, one per voice (client, Dec 20): the picture is the same edit; the type beats follow each read.
# python3 build_timeline.py --vo gia4|talia1 -> timeline_<vo>.json (default: both). VO offset 0 for both (each read
# starts on frame 0). EV = the event frames each read needs; all hits sit on a beat or an 8th and within 0.3 s of the
# word they belong to. Cycles plates are shared: sequences are indexed locally, so a voice only shifts them in time.
VOICES = {
    'gia4': dict(name='Gia take 4', file='vo/v2_pricedrop_vo_take4.mp3', duration=16.59, lines=[
        ('L1', 'GLP-1 prices just dropped!', 0.06, 2.12, {'dropped': 1.50}),
        ('L2', 'Semaglutide starting at just $58 a month.', 2.47, 5.20, {'$58': 3.90}),
        ('L3', 'Tirzepatide starting at just $79 a month.', 5.68, 8.40, {'$79': 7.02}),
        ('L4a', 'Same price at any dose.', 8.91, 10.63, {'Same': 8.91}),
        ('L4b', 'No membership fees.', 10.89, 11.96, {'No': 10.89}),
        ('L4c', 'Delivered to your door.', 12.23, 13.35, {'Delivered': 12.23}),
        ('L5', 'See if you qualify today at MyFastRx.', 13.72, 16.47, {'MyFastRx': 15.18})],
        ev=dict(sweep_sema=96, whip=158, tirz=165, sweep_tirz=190, tilt=263, b1=270, b2=330, b3=375, b3_out=396,
                end=420, logo=450)),
    'talia1': dict(name='Talia take 1', file='vo/v2_pricedrop_vo_talia_take1.mp3', duration=17.2, lines=[
        ('L1', 'GLP-1 prices just dropped!', 0.10, 2.20, {'dropped': 1.72}),
        ('L2', 'Semaglutide, starting at just $58 a month.', 2.82, 5.70, {'$58': 4.40}),
        ('L3', 'Tirzepatide, starting at just $79 a month.', 6.18, 9.04, {'$79': 7.62}),
        ('L4a', 'Same price at any dose.', 9.48, 10.86, {'Same': 9.48}),
        ('L4b', 'No membership fees.', 11.26, 12.20, {'No': 11.26}),
        ('L4c', 'Delivered to your door.', 12.20, 13.72, {'Delivered': 12.20}),
        ('L5', 'See if you qualify today at MyFastRx.', 14.10, 16.86, {'MyFastRx': 15.72})],
        ev=dict(sweep_sema=114, whip=173, tirz=180, sweep_tirz=211, tilt=278, b1=285, b2=338, b3=368, b3_out=402,
                end=420, logo=465)),
}
VOICE = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--vo=')), None) or (sys.argv[sys.argv.index('--vo') + 1] if '--vo' in sys.argv else 'gia4')
VX = VOICES[VOICE]; EV = VX['ev']
VO_OFFSET_S = 0.0
CARD_BUILD_F = 76   # endcard.html (direction A): builds in by ~0.9 s, one CTA press at 2.0-2.42 s; frames rendered to 2.53 s
CARD_COMPLETE_F = 30   # every element landed (t >= 1.0 s)
VO_FILE = VX['file']
_fr = lambda t: round((t + VO_OFFSET_S) * FPS)
VO = [dict(id=i, text=tx, t=[a, b], words=w) for i, tx, a, b, w in VX['lines']]
for v in VO:
    v['f0'], v['f1'] = _fr(v['t'][0]), _fr(v['t'][1]); v['words'] = {w: _fr(t) for w, t in v['words'].items()}
    v['status'] = 'measured: ' + VX['name']; v['file'] = VO_FILE


# ------------------------------------------------------------------------------------------------ colour system
C = dict(
    navy='#001E46',        # logo navy (sampled from images/logo_myfastrx_official.jpg)
    blue='#0171FD',        # logo blue ("Fast"), large type and fills only (4.1:1 on #F7F7F7)
    blue600='#0058D6',     # small blue text on light (5.9:1 on #F7F7F7)
    sky='#7DB8FF',         # blue on the dark world (7.4:1 on #031A3F)
    paper='#F7F7F7',       # logo background, the end card ground
    ice='#E3ECF8', white='#FFFFFF', slate='#334760', mist='#C9D6EA',
    ink_dark='#031A3F', ink_dark2='#08306B')
WORLDS = {
    'light': dict(bg_top='#F2F4F7', bg_bot='#DEE3EA',   # centred on the lookdev light sweep #E8EBF0 (refracted in the glass)
                  ink=C['navy'], accent=C['blue'], accent_small=C['blue600'],
                  fine=C['slate'], sub=C['slate'], rule='#C5D0DE', rig='bright-field'),
    'dark': dict(bg_top='#0A2552', bg_bot='#03132E',    # centred on the lookdev navy sweep #051A3C
                 ink=C['white'], accent=C['sky'], accent_small=C['sky'],
                 fine=C['mist'], sub=C['mist'], rule='rgba(255,255,255,0.22)', rig='dark-field'),
    'end': dict(bg_top=C['paper'], bg_bot='#E6EDF7', bg_split=0.46, ink=C['navy'], accent=C['blue'],
                accent_small=C['blue600'], fine=C['slate'], sub=C['slate'], rule='#C5D0DE', rig='bright-field'),
}

# ------------------------------------------------------------------------------------------------ formats and safe zones
RATIOS = {
    '9x16': dict(w=1080, h=1920, safe=dict(x0=65, y0=269, x1=1015, y1=1248),
                 safe_source='Meta Ads Guide, Reels + Stories (official): text/logos clear of top 14 %, bottom 35 %, 6 % sides'),
    '4x5': dict(w=1080, h=1350, safe=dict(x0=100, y0=250, x1=980, y1=1100),
                safe_source='No official Meta zone for Feed 4:5; AdNabu guidance (~250 px top/bottom, ~100 px sides), as recorded in research/01'),
    '1x1': dict(w=1080, h=1080, safe=dict(x0=100, y0=100, x1=980, y1=980),
                safe_source='No official Meta zone for 1:1; AdNabu guidance (~100 px padding), as recorded in research/01'),
}
PLATE = dict(w=1080, h=1920)
TRIPLE_SAFE = dict(x0=65, y0=420, x1=1015, y1=1248,
                   note='9:16 region that survives centre crops to 4:5 and 1:1 (research/01 takeaway 7); used for review overlays')

# type scale (px at 1080 wide). Phone check: a 1080-px-wide video fills a ~390-pt-wide phone, so 1 px = 0.361 pt.
TYPE = dict(phone_pt_per_px=390 / 1080, min_fine_px={'9x16': 22, '4x5': 21, '1x1': 21}, min_qualifier_px=30)

# disclaimer: same 30 px Medium in every format (11 pt on a phone), bottom of the safe box, visible on every frame
DISC_PX, DISC_LH = 26, 33   # client direction 2026-12-20: smaller, matching the shared end card's 26 px
def wrap(s, wt, px, width):
    out, cur = [], ''
    for w in s.split():
        t = (cur + ' ' + w).strip()
        if tw(t, wt, px) <= width: cur = t
        else: out.append(cur); cur = w
    return out + [cur]
def balanced(s, wt, px, width):                  # same number of lines as greedy, but even line lengths
    n = len(wrap(s, wt, px, width)); best = None
    for wl in range(int(width), int(width * 0.55), -10):
        ls = wrap(s, wt, px, wl)
        if len(ls) != n: break
        best = ls
    return best
DISC = {}
for r, R in RATIOS.items():
    S = R['safe']; width = S['x1'] - S['x0']
    lines = balanced(DISCLAIMER, 'Medium', DISC_PX, width - 8)
    top = S['y1'] - len(lines) * DISC_LH + (DISC_LH - DISC_PX) // 2
    DISC[r] = dict(lines=lines, px=DISC_PX, lh=DISC_LH, weight=500, x=(S['x0'] + S['x1']) / 2, align='center',
                   y_top=top, y_bottom=S['y1'])
def content_box(r):              # where everything except the disclaimer must live
    S = RATIOS[r]['safe']; return dict(x0=S['x0'], x1=S['x1'], y0=S['y0'], y1=DISC[r]['y_top'] - 16)

# ------------------------------------------------------------------------------------------------ camera and plate
# One 1080x1920 plate is rendered for the vials; 4:5 and 1:1 are vertical crop windows of it (= Blender lens shift_y),
# so the Cycles plate is rendered once for all three formats. Camera at the origin looking down -Z.
FOV_V = 20.0                      # vertical fov of the full plate (~ an 85-100 mm look on a vertical frame)
T = math.tan(math.radians(FOV_V / 2))
VIAL_H = 4.5                      # cm, ISO 8362-1 10R overall height (research/02)
VIAL_D = 2.4                      # cm, body OD
VIAL_AR = VIAL_D / VIAL_H         # on-screen width / height
def to_world(sx, sy, hpx):
    d = VIAL_H * PLATE['h'] / (2 * hpx * T)            # distance that makes the vial hpx tall
    wpp = 2 * d * T / PLATE['h']
    return [round((sx - PLATE['w'] / 2) * wpp, 4), round((PLATE['h'] / 2 - sy) * wpp, 4), round(-d, 4)]

EASE = {
    'linear': lambda t: t, 'hold': lambda t: 0.0,
    'inQuad': lambda t: t * t, 'outQuad': lambda t: 1 - (1 - t) ** 2,
    'inCubic': lambda t: t ** 3, 'outCubic': lambda t: 1 - (1 - t) ** 3,
    'inOutCubic': lambda t: 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2,
    'outQuart': lambda t: 1 - (1 - t) ** 4, 'outQuint': lambda t: 1 - (1 - t) ** 5,
    'inOutSine': lambda t: -(math.cos(math.pi * t) - 1) / 2,
}
def bake(keys, fields, n=N):
    """keys: [{f, <fields>, e}] -> per-frame dict of lists. Segment ease = ease of the left key; a key with 'cut': True
    starts a new segment with no interpolation from the previous key."""
    out = {k: [] for k in fields}
    ks = sorted(keys, key=lambda k: k['f'])
    for f in range(n):
        i = max([j for j, k in enumerate(ks) if k['f'] <= f], default=0)
        a = ks[i]; b = ks[i + 1] if i + 1 < len(ks) else None
        if b is None or b.get('cut'):
            t, b = 0.0, a
        else:
            t = EASE[a.get('e', 'linear')]((f - a['f']) / (b['f'] - a['f']))
        for k in fields:
            out[k].append(a[k] + (b[k] - a[k]) * t)
    return out

# ------------------------------------------------------------------------------------------------ layout numbers
# S1 headline: "GLP-" + the Semaglutide vial standing in as the "1" (product-as-letter, iPhone Air)
HL1_PX = 260                                   # "GLP-1" line in every format: the vial height equals its cap height
CAP = 0.71                                     # Geist cap height / em
VIAL1_H = round(HL1_PX * CAP)                  # 185 px
GLP_W = tw('GLP-', 'Black', HL1_PX)
GAP1 = round(0.05 * HL1_PX)
line1_w = GLP_W + GAP1 + VIAL1_H * VIAL_AR
VIAL1_X = PLATE['w'] / 2 - line1_w / 2 + GLP_W + GAP1 + VIAL1_H * VIAL_AR / 2
HL_REST = {'9x16': 190, '4x5': 170, '1x1': 170}
HL_GAP = {'9x16': 36, '4x5': 28, '1x1': 28}
def headline_layout(r):
    cb = content_box(r); px = HL_REST[r]; g = HL_GAP[r]
    total = VIAL1_H + 3 * round(px * CAP) + 3 * g
    top = cb['y0'] + (cb['y1'] - cb['y0'] - total) / 2
    base1 = top + VIAL1_H
    bases = [base1 + (i + 1) * (round(px * CAP) + g) for i in range(3)]
    return dict(top=top, base=[base1] + bases, px=[HL1_PX, px, px, px], vial_cy=top + VIAL1_H / 2)
HL = {r: headline_layout(r) for r in RATIOS}
S1_Y = HL['9x16']['vial_cy']                   # plate y of the vial-as-"1" (9:16 window starts at 0)

# S2/S3 hero: vial left, price column right, same in both price beats (side-by-side keeps the plate shared)
HERO = dict(sx=215, h=600)
def hero_cy(r): cb = content_box(r); return (cb['y0'] + cb['y1']) / 2
HERO['sy'] = hero_cy('9x16')
PRICE_COL = {'9x16': dict(x0=400, x1=1015, N=230, name=76, eyebrow=34, starting=52, qual=50),
             '4x5': dict(x0=400, x1=980, N=218, name=72, eyebrow=32, starting=50, qual=46),
             '1x1': dict(x0=400, x1=980, N=218, name=72, eyebrow=32, starting=50, qual=46)}

# S4 benefits: both vials centred above the benefit line
BEN = dict(h=360, xs=(410, 670), gap_below=34)
def ben_layout(r):
    cb = content_box(r)
    big = r == '9x16'
    icon, bigpx, small = (88, 136, 80) if big else (64, 96, 60)
    text_h = icon + 0.34 * bigpx + bigpx * CAP + 0.5 * small + small * CAP
    block = BEN['h'] + BEN['gap_below'] + text_h          # vials + benefit line, centred as one group in the content box
    vial_top = cb['y0'] + (cb['y1'] - cb['y0'] - block) / 2
    text_top = vial_top + BEN['h'] + BEN['gap_below']
    if text_top + text_h > cb['y1'] + 0.5: raise SystemExit(f'benefits do not fit {r}')
    return dict(vial_cy=vial_top + BEN['h'] / 2, text_top=text_top, text_bottom=text_top + text_h, icon=icon, big=bigpx, small=small)
BL = {r: ben_layout(r) for r in RATIOS}

# S5 end card
LOGO_SRC = dict(file='images/logo_myfastrx_official.jpg', w=1600, h=532, bbox=[167, 172, 1384, 372], bg='#F7F7F7',
                note='used unmodified: the whole JPG is drawn at its own aspect on a ground of exactly its background colour')
END_VIAL_H = 240
END_VIAL_X = (160, 600)
def end_layout(r):
    cb = content_box(r); big = r == '9x16'
    sz = dict(logo_w=400 if big else 340, eyebrow=40 if big else 36, col_h=END_VIAL_H, qual=44 if big else 42,
              check=40 if big else 36, row=54 if big else 46, cta=40 if big else 36, cta_h=88 if big else 76, url=40 if big else 36,
              col_eyebrow=30, col_name=44, col_starting=42, N=106)
    logo_h = sz['logo_w'] * (LOGO_SRC['bbox'][3] - LOGO_SRC['bbox'][1]) / (LOGO_SRC['bbox'][2] - LOGO_SRC['bbox'][0])
    gaps = dict(logo=26 if big else 18, eyebrow=26 if big else 20, cols=24 if big else 18, qual=30 if big else 22, checks=24 if big else 20, cta=18)
    stack = [('logo', logo_h), ('eyebrow', sz['eyebrow']), ('cols', sz['col_h']), ('qual', sz['qual']), ('checks', 3 * sz['row'])]
    stack += [('cta', sz['cta_h']), ('url', sz['url'])] if big else [('cta', sz['cta_h'])]   # 4:5 / 1:1: CTA and URL share a row
    total = sum(h for _, h in stack) + sum(gaps.get(k, 0) for k, _ in stack[:-1])
    y = cb['y0'] + max(0, (cb['y1'] - cb['y0'] - total) / 2)
    Y = {}
    for k, h in stack:
        Y[k] = round(y, 1); y += h + gaps.get(k, 0)
    if total > cb['y1'] - cb['y0'] + 0.5: raise SystemExit(f'end card does not fit {r}: {total} > {cb["y1"] - cb["y0"]}')
    lw = sz['logo_w']; sc = lw / (LOGO_SRC['bbox'][2] - LOGO_SRC['bbox'][0])
    logo = dict(content_x=540 - lw / 2, content_y=Y['logo'], content_w=lw, content_h=logo_h, scale=sc,
                img_x=540 - lw / 2 - LOGO_SRC['bbox'][0] * sc, img_y=Y['logo'] - LOGO_SRC['bbox'][1] * sc,
                img_w=LOGO_SRC['w'] * sc, img_h=LOGO_SRC['h'] * sc)
    cols = [dict(vial_x=END_VIAL_X[i], text_x0=END_VIAL_X[i] + END_VIAL_H * VIAL_AR / 2 + 22,
                 text_x1=(530 if i == 0 else cb['x1'])) for i in range(2)]
    return dict(size=sz, y=Y, logo=logo, cols=cols, vial_cy=Y['cols'] + sz['col_h'] / 2, total=total, box=cb)
EL = {r: end_layout(r) for r in RATIOS}

# crop windows (plate y of each format's top edge), per shot; 9:16 is the plate itself
def window_for(r, plate_y, want_y): return 0 if r == '9x16' else round(plate_y - want_y, 1)
WIN = {}
for r in RATIOS:
    if r == '9x16': WIN[r] = [dict(f=0, y0=0, e='hold')]; continue
    w1 = window_for(r, S1_Y, HL[r]['vial_cy'])
    w2 = window_for(r, HERO['sy'], hero_cy(r))
    w4 = window_for(r, BL['9x16']['vial_cy'], BL[r]['vial_cy'])
    w5 = window_for(r, EL['9x16']['vial_cy'], EL[r]['vial_cy'])
    WIN[r] = [dict(f=0, y0=w1, e='hold'), dict(f=34, y0=w1, e='inOutCubic'), dict(f=45, y0=w2, e='hold'),
              dict(f=EV['tilt'], y0=w4, e='hold', cut=True), dict(f=EV['end'], y0=w5, e='hold', cut=True)]
for r in WIN:
    for k in WIN[r]:
        if k['y0'] < 0 or k['y0'] + RATIOS[r]['h'] > PLATE['h']: raise SystemExit(f'window outside plate {r} {k}')

# ------------------------------------------------------------------------------------------------ vial tracks (screen intents)
S2 = dict(sx=HERO['sx'], sy=HERO['sy'])
BEN_Y = BL['9x16']['vial_cy']; END_Y = EL['9x16']['vial_cy']
# Vials are Cycles renders (tools/blender/vial.py). To keep 3D frames minimal every shot LOCKS the vial's angle
# (yaw/tilt constant inside a shot): movement is a 2D transform of a rendered sprite (position, on-screen height,
# roll), exactly like moving a locked-off product plate in comp. Only light sweeps and the liquid-level beat are
# rendered as sequences (see PLATES). Angles per shot: hero -8 deg (label face reads), pair +-10 deg (turned toward
# each other), end card +-12 deg.
LOCK = dict(hero=(-3, 4), pair_s=(3, 3), pair_t=(-3, 3),   # near-frontal like the client reference (yaw +-3 deg; was +-8/10)
            end_s=(-12, 3), end_t=(12, 3))
SEMA = [   # client: "GLP-1" must read whole -> the hook is type only; the vial rises into the hero spot on the f38 cut
    dict(f=0, sx=S2['sx'], sy=S2['sy'] + 420, h=HERO['h'] * 0.92, yaw=LOCK['hero'][0], tilt=LOCK['hero'][1], roll=0, e='hold', vis=0),
    dict(f=38, sx=S2['sx'], sy=S2['sy'] + 420, h=HERO['h'] * 0.92, yaw=LOCK['hero'][0], tilt=LOCK['hero'][1], roll=0, e='outCubic', vis=1, cut=True),
    dict(f=46, sx=S2['sx'], sy=S2['sy'], h=HERO['h'], yaw=LOCK['hero'][0], tilt=LOCK['hero'][1], roll=0, e='linear', vis=1),   # constant push: never a still frame
    dict(f=EV['whip'] - 1, sx=S2['sx'] + 6, sy=S2['sy'], h=HERO['h'] * 1.05, yaw=LOCK['hero'][0], tilt=LOCK['hero'][1], roll=0, e='hold', vis=1),   # slow push
    dict(f=EV['whip'], sx=S2['sx'], sy=S2['sy'], h=HERO['h'], yaw=LOCK['hero'][0], tilt=LOCK['hero'][1], roll=0, e='hold', vis=0, cut=True),
    dict(f=EV['tilt'], sx=BEN['xs'][0], sy=BEN_Y, h=BEN['h'], yaw=LOCK['pair_s'][0], tilt=LOCK['pair_s'][1], roll=0, e='inOutSine', vis=1, cut=True),
    dict(f=EV['b3'], sx=BEN['xs'][0], sy=BEN_Y, h=BEN['h'] * 1.02, yaw=LOCK['pair_s'][0], tilt=LOCK['pair_s'][1], roll=0, e='outCubic', vis=1),
    dict(f=EV['end'] - 15, sx=BEN['xs'][0] - 14, sy=BEN_Y, h=BEN['h'] * 1.12, yaw=LOCK['pair_s'][0], tilt=LOCK['pair_s'][1], roll=0, e='linear', vis=1),
    dict(f=EV['end'] - 1, sx=BEN['xs'][0] - 16, sy=BEN_Y, h=BEN['h'] * 1.14, yaw=LOCK['pair_s'][0], tilt=LOCK['pair_s'][1], roll=0, e='hold', vis=1),
    dict(f=EV['end'], sx=END_VIAL_X[0], sy=END_Y, h=END_VIAL_H * 1.25, yaw=LOCK['end_s'][0], tilt=LOCK['end_s'][1], roll=0, e='outCubic', vis=1, cut=True),
    dict(f=EV['end'] + 8, sx=END_VIAL_X[0], sy=END_Y, h=END_VIAL_H, yaw=LOCK['end_s'][0], tilt=LOCK['end_s'][1], roll=0, e='linear', vis=1),   # slow push: never still
    dict(f=N - 1, sx=END_VIAL_X[0], sy=END_Y, h=END_VIAL_H * 1.05, yaw=LOCK['end_s'][0], tilt=LOCK['end_s'][1], roll=0, e='hold', vis=1),
]
TIRZ = [
    dict(f=0, sx=S2['sx'], sy=S2['sy'], h=HERO['h'], yaw=LOCK['hero'][0], tilt=LOCK['hero'][1], roll=0, e='hold', vis=0),
    dict(f=EV['whip'], sx=S2['sx'], sy=S2['sy'], h=HERO['h'], yaw=LOCK['hero'][0], tilt=LOCK['hero'][1], roll=0, e='linear', vis=1, cut=True),
    dict(f=EV['tilt'] - 1, sx=S2['sx'] + 6, sy=S2['sy'], h=HERO['h'] * 1.05, yaw=LOCK['hero'][0], tilt=LOCK['hero'][1], roll=0, e='hold', vis=1),
    dict(f=EV['tilt'], sx=BEN['xs'][1], sy=BEN_Y, h=BEN['h'], yaw=LOCK['pair_t'][0], tilt=LOCK['pair_t'][1], roll=0, e='inOutSine', vis=1, cut=True),
    dict(f=EV['b3'], sx=BEN['xs'][1], sy=BEN_Y, h=BEN['h'] * 1.02, yaw=LOCK['pair_t'][0], tilt=LOCK['pair_t'][1], roll=0, e='outCubic', vis=1),
    dict(f=EV['end'] - 15, sx=BEN['xs'][1] + 14, sy=BEN_Y, h=BEN['h'] * 1.12, yaw=LOCK['pair_t'][0], tilt=LOCK['pair_t'][1], roll=0, e='linear', vis=1),
    dict(f=EV['end'] - 1, sx=BEN['xs'][1] + 16, sy=BEN_Y, h=BEN['h'] * 1.14, yaw=LOCK['pair_t'][0], tilt=LOCK['pair_t'][1], roll=0, e='hold', vis=1),
    dict(f=EV['end'], sx=END_VIAL_X[1], sy=END_Y, h=END_VIAL_H * 1.25, yaw=LOCK['end_t'][0], tilt=LOCK['end_t'][1], roll=0, e='outCubic', vis=1, cut=True),
    dict(f=EV['end'] + 8, sx=END_VIAL_X[1], sy=END_Y, h=END_VIAL_H, yaw=LOCK['end_t'][0], tilt=LOCK['end_t'][1], roll=0, e='linear', vis=1),
    dict(f=N - 1, sx=END_VIAL_X[1], sy=END_Y, h=END_VIAL_H * 1.05, yaw=LOCK['end_t'][0], tilt=LOCK['end_t'][1], roll=0, e='hold', vis=1),
]
END_BOB = dict(f0=EV['end'] + 8, amp_px=5, period_f=120)   # the end-card vials float: a slow 4 s bob, the two out of phase
def vial_track(keys, fill_keys, phase=0.0):
    b = bake(keys, ['sx', 'sy', 'h', 'yaw', 'tilt', 'roll', 'vis'])
    for f in range(END_BOB['f0'], N):
        ramp = min(1, (f - END_BOB['f0']) / 30)
        b['sy'][f] += ramp * END_BOB['amp_px'] * math.sin(2 * math.pi * ((f - END_BOB['f0']) / END_BOB['period_f'] + phase))
    # the pair floats through the benefits too (angles are locked, so without this the NO hold is a frozen frame)
    for f in range(EV['tilt'], EV['end']):
        ramp = min(1, (f - EV['tilt']) / 20)
        b['sy'][f] += ramp * 4.0 * math.sin(2 * math.pi * ((f - EV['tilt']) / 90 + phase))
        b['sx'][f] += ramp * 3.0 * math.sin(2 * math.pi * ((f - EV['tilt']) / 67 + phase + 0.25))   # a sway on another period: never both still
    fl = bake(fill_keys, ['fill'])
    frames = []
    for f in range(N):
        p = to_world(b['sx'][f], b['sy'][f], b['h'][f])
        frames.append(dict(pos=p, rot_deg=[round(b['tilt'][f], 3), round(b['yaw'][f], 3), round(b['roll'][f], 3)],
                           visible=bool(round(b['vis'][f])), fill=round(fl['fill'][f], 4),
                           screen=[round(b['sx'][f], 1), round(b['sy'][f], 1), round(b['h'][f], 1)]))
    return frames
# liquid level (fraction of the body): steady, except "same price at ANY dose" where both levels move while the price holds
# client: "I don't see the liquid" -> a big, obvious move (about a quarter of the body each way) while SAME PRICE holds
FILL_N = 40   # the liquid swing, frames (shared Cycles sequence 'fill_000'..'fill_039')
# Liquid level in mm above the vial base (vial.py --fill > 1 = mm). Client-reference vial (lookdev 24f0dc9): the label
# covers 6.26-28.23 mm and the inner shoulder starts at 31.0 mm. Rest = lookdev default 28.53 (label top + 0.3: a thin quiet
# meniscus at the label edge, as the client PNG and the end card). Below rest the level would hide behind the label, so
# "any dose" is two staggered rises to 30.8 (Semaglutide, then Tirzepatide); a fine level line tracks it in 2D.
FILL_REST, FILL_HI = 28.53, 30.8
def fill_curve(k, vial):   # level (mm) at local frame k of the swing (0..FILL_N-1)
    seg = [(0, FILL_REST), (13, FILL_HI), (26, FILL_REST), (39, FILL_REST)] if vial == 'sema' else \
          [(0, FILL_REST), (13, FILL_REST), (26, FILL_HI), (39, FILL_REST)]
    for (k0, v0), (k1, v1) in zip(seg, seg[1:]):
        if k0 <= k <= k1: return round(v0 + (v1 - v0) * EASE['inOutSine']((k - k0) / (k1 - k0)), 4)
    return FILL_REST
FILL_SEMA = [dict(f=0, fill=FILL_REST, e='hold')] + [dict(f=EV['b1'] + k, fill=fill_curve(k, 'sema'), e='linear') for k in range(FILL_N)] + [dict(f=EV['b1'] + FILL_N, fill=FILL_REST, e='hold')]
FILL_TIRZ = [dict(f=0, fill=FILL_REST, e='hold')] + [dict(f=EV['b1'] + k, fill=fill_curve(k, 'tirz'), e='linear') for k in range(FILL_N)] + [dict(f=EV['b1'] + FILL_N, fill=FILL_REST, e='hold')]


# ------------------------------------------------------------------------------------------------ Cycles plate jobs
# Every vial pixel comes from one of these renders. One vial per job, film transparent, the ground visible to
# refraction only (so the glass refracts the same gradient the 2D comp draws behind it). 'home' = where the vial sits
# in the 1080x1920 plate when rendered (it is then moved/scaled in 2D). 'seq' = frame ranges rendered per frame (light
# sweeps, the liquid beat); every other frame uses the job's still (fill .45, no sweep).
SWEEP_N = 37
PLATES = [   # seq: name, first frame in THIS voice's timeline, length; renders are named <name>_<k> and shared by both voices
    dict(id='sema_hero', vial='sema', world='light', home=[HERO['sx'], HERO['sy'], HERO['h'] * 1.05], rot=LOCK['hero'], uses=[[0, EV['whip'] - 1]],
         seq=[dict(name='sweep', f0=EV['sweep_sema'], n=SWEEP_N)]),
    dict(id='tirz_hero', vial='tirz', world='dark', home=[HERO['sx'], HERO['sy'], HERO['h'] * 1.05], rot=LOCK['hero'], uses=[[EV['whip'], EV['tilt'] - 1]],
         seq=[dict(name='sweep', f0=EV['sweep_tirz'], n=SWEEP_N)]),
    dict(id='sema_pair', vial='sema', world='light', home=[BEN['xs'][0], BEN_Y, BEN['h'] * 1.14], rot=LOCK['pair_s'], uses=[[EV['tilt'], EV['end'] - 1]],
         seq=[dict(name='fill', f0=EV['b1'], n=FILL_N), dict(name='sweep', f0=EV['end'] - 15, n=15)]),
    dict(id='tirz_pair', vial='tirz', world='light', home=[BEN['xs'][1], BEN_Y, BEN['h'] * 1.14], rot=LOCK['pair_t'], uses=[[EV['tilt'], EV['end'] - 1]],
         seq=[dict(name='fill', f0=EV['b1'], n=FILL_N), dict(name='sweep', f0=EV['end'] - 15, n=15)]),
    # end card vials: stills handed to the shared end card component (endcard/endcard.html ?sema=&tirz=)
    dict(id='sema_card', vial='sema', world='end', home=[540, 960, 560], rot=LOCK['end_s'], uses=[], seq=[], card=True),
    dict(id='tirz_card', vial='tirz', world='end', home=[540, 960, 560], rot=LOCK['end_t'], uses=[], seq=[], card=True),
]

# camera: whips and tilts are lens shifts in plate px (Blender shift_x/shift_y, three.js setViewOffset); a small
# impact jolt when "DROPPED" lands; roll in degrees
CAM = [
    dict(f=0, sx=0, sy=0, roll=0, e='hold'),
    dict(f=30, sx=0, sy=-14, roll=.5, e='outCubic'), dict(f=33, sx=0, sy=0, roll=0, e='hold'),      # impact jolt
    dict(f=EV['whip'] - 6, sx=0, sy=0, roll=0, e='inCubic'), dict(f=EV['whip'], sx=1250, sy=0, roll=2, e='hold'),       # whip left (content exits left)
    dict(f=EV['whip'], sx=-1250, sy=0, roll=-2, e='outCubic', cut=True), dict(f=EV['tirz'], sx=0, sy=0, roll=0, e='hold'),
    dict(f=EV['tilt'] - 8, sx=0, sy=0, roll=0, e='inCubic'), dict(f=EV['tilt'], sx=0, sy=1500, roll=0, e='hold'),       # tilt: content exits up
    dict(f=EV['tilt'], sx=0, sy=-1500, roll=0, e='outCubic', cut=True), dict(f=EV['b1'], sx=0, sy=0, roll=0, e='hold'),
    dict(f=EV['end'], sx=0, sy=0, roll=0, e='hold', cut=True),
]
def cam_bake():
    # keys at the same frame: the later one wins from that frame on (cut); dedupe by keeping both via 'cut'
    ks = []
    for k in CAM:
        if ks and ks[-1]['f'] == k['f'] and k.get('cut'): ks[-1] = dict(ks[-1], _end=True)
        ks.append(k)
    out = dict(shift_x=[], shift_y=[], roll=[])
    for f in range(N):
        seg = [k for k in ks if k['f'] <= f]
        a = seg[-1]
        nxt = [k for k in ks if k['f'] > f]
        if not nxt or nxt[0].get('cut') or a.get('e') == 'hold':
            vals = (a['sx'], a['sy'], a['roll'])
            # a hold key reached exactly at its frame with an incoming segment: value is the key itself
        else:
            b = nxt[0]; t = EASE[a['e']]((f - a['f']) / (b['f'] - a['f']))
            vals = tuple(a[k] + (b[k] - a[k]) * t for k in ('sx', 'sy', 'roll'))
        out['shift_x'].append(round(vals[0], 2)); out['shift_y'].append(round(vals[1], 2)); out['roll'].append(round(vals[2], 3))
    return out
CAMB = cam_bake()
# sanity: the whip must be mid-motion at the cut frame and at rest on the land beat
assert CAMB['shift_x'][EV['whip'] - 1] > 400 and CAMB['shift_x'][EV['whip']] < -1000 and CAMB['shift_x'][EV['tirz']] == 0

def win_bake():
    out = {}
    for r, keys in WIN.items():
        b = bake(keys, ['y0']); out[r] = [round(v, 1) for v in b['y0']]
    return out
WINB = win_bake()

# ------------------------------------------------------------------------------------------------ worlds, lights
SEGMENTS = [dict(f0=0, f1=EV['whip'] - 1, world='light'), dict(f0=EV['whip'], f1=EV['tilt'] - 1, world='dark'), dict(f0=EV['tilt'], f1=EV['end'] - 1, world='light'),
            dict(f0=EV['end'], f1=N - 1, world='end')]
SWEEPS = [  # one soft strip light travelling across the glass (the "premium" beat), once per vial and once on the end card
    dict(id='sweep_sema', f0=EV['sweep_sema'], f1=EV['sweep_sema'] + SWEEP_N - 1, targets=['sema'], from_x=-1.4, to_x=1.4, note='peaks under "fifty-eight"'),
    dict(id='sweep_tirz', f0=EV['sweep_tirz'], f1=EV['sweep_tirz'] + SWEEP_N - 1, targets=['tirz'], from_x=-1.4, to_x=1.4, note='peaks under "seventy-nine"'),
    dict(id='sweep_pair', f0=EV['end'] - 15, f1=EV['end'] - 1, targets=['sema', 'tirz'], from_x=-1.4, to_x=1.4, note='the silent beat'),
]

# ------------------------------------------------------------------------------------------------ shots (the board)
SHOTS = [
    dict(id='S1', name='Hook: GLP-1 PRICES JUST DROPPED', f0=0, f1=37, world='light',
         picture='"GLP-1" slams in from oversize on the downbeat (type only, the class name whole). PRICES (f8), '
                 'JUST (f15) stack under it; DROPPED falls from above the frame (f24, gravity, 6 frames) and lands on beat 3 '
                 '(f30) with a squash and a camera jolt; f34-37 the whole headline keeps falling out of frame.',
         refs=['Apple "Don\'t Blink": 5-7 frame words, type acts out its meaning', 'iPhone Air: product as a letter of the headline',
               'motionmaxxing: arrive from oversize, nothing grows from zero', 'Meta: hook with visual + sound 1.5x']),
    dict(id='S2', name='Semaglutide $58/mo', f0=38, f1=EV['whip'] - 1, world='light',
         picture='Hard cut on motion at f38: the price column drops in from above while the vial rises into '
                 'the hero spot; the price locks on beat 4 (f45) with the VO "dropped". Slow push; one light sweep across the '
                 f'glass (f{EV["sweep_sema"]}-{EV["sweep_sema"] + SWEEP_N - 1}) peaking under "fifty-eight".',
         refs=['Ramp and hold', 'BUCK x Oura: tone-on-tone world per product', 'Oura: macro, low camera', 'research/01 #4: qualifier on screen with the price']),
    dict(id='S3', name='Tirzepatide $79/mo', f0=EV['whip'], f1=EV['tilt'] - 1, world='dark',
         picture=f'Whip pan left as the VO finishes "a month" (cut hidden in the blur at f{EV["whip"]}) into a navy dark-field '
                 f'world; the Tirzepatide vial and its price column land on f{EV["tirz"]}, same layout as Semaglutide. Light '
                 f'sweep f{EV["sweep_tirz"]}-{EV["sweep_tirz"] + SWEEP_N - 1} peaking under "seventy-nine".',
         refs=['Whip-pan cut hiding', 'research/02 §3.1 dark-field glass (strip lights draw white edges)', 'motionmaxxing: cut on motion']),
    dict(id='S4', name='Same price at any dose / No membership fees / Delivered to your door', f0=EV['tilt'], f1=EV['end'] - 1, world='light',
         picture=f'Tilt into a bright world with both vials together. Three benefit beats, each on the grid with its VO: SAME '
                 f'PRICE locks (f{EV["b1"]}) while both liquid levels swing (above the label) (f{EV["b1"]}-{EV["b1"] + FILL_N - 1}); '
                 f'"membership fees" is struck and NO stamps (f{EV["b2"]}), the strike stays; DELIVERED slides in like a parcel '
                 f'(f{EV["b3"]}). Text clears for one silent beat (f{EV["end"] - 15}-{EV["end"] - 1}) while a light passes the pair.',
         refs=['research/01 #4: "same price at any dose" is the rare differentiator', 'Type that acts out meaning (Don\'t Blink)',
               'research/03: one beat of silence before the end card', 'Meta: USP context 5.3x']),
    dict(id='S5', name='End card (shared V1/V2 component)', f0=EV['end'], f1=N - 1, world='end',
         picture=f'Hard cut on the downbeat (f{EV["end"]}) into the shared end card (endcard/endcard.html), which builds in over '
                 f'~0.9 s with its Cycles vials, presses the CTA once at +2.0 s and holds complete to the last frame ({(N - EV["end"] - CARD_COMPLETE_F) / FPS:.1f} s).',
         refs=['Brief end card (exact copy and order)', 'Meta: brand on screen <=25 % of duration', 'Meta: CTA visual + audio 1.9x',
               'motionmaxxing: resolved end hold']),
]

# ------------------------------------------------------------------------------------------------ type elements
def hl_elem(id_, text, idx, fin, fland, anim_in):
    lay = {}
    for r in RATIOS:
        lay[r] = dict(px=HL[r]['px'][idx], baseline=HL[r]['base'][idx], x=540, align='center')
    return dict(id=id_, kind='word', role='headline', text=text, weight=900, f_in=fin, f_land=fland,
                anim_in=anim_in, f_out=34, f_gone=38, anim_out='fall', layout=lay)
ELEMENTS = [
    hl_elem('hl_glp', 'GLP-1', 0, 0, 8, 'oversize'),   # whole word (client): no vial standing in for the "1"
    hl_elem('hl_prices', 'PRICES', 1, 8, 15, 'oversize'),
    hl_elem('hl_just', 'JUST', 2, 15, 21, 'oversize'),
    hl_elem('hl_dropped', 'DROPPED', 3, 24, 30, 'gravity'),
]
for p, (vid, name, amount, f_in, f_land, f_out, f_gone, anim_out) in enumerate([
        ('sema', 'Semaglutide', '58', 38, 45, EV['whip'] - 6, EV['whip'], 'none'),
        ('tirz', 'Tirzepatide', '79', EV['whip'], EV['whip'], EV['tilt'] - 8, EV['tilt'], 'none')]):
    lay = {}
    for r in RATIOS:
        pc = PRICE_COL[r]
        lay[r] = dict(x0=pc['x0'], x1=pc['x1'], cy=hero_cy(r), N=pc['N'], name_px=pc['name'], eyebrow_px=pc['eyebrow'],
                      starting_px=pc['starting'], qual_px=pc['qual'])
    ELEMENTS.append(dict(id=f'price_{vid}', kind='priceBlock', role='price', vial=vid, eyebrow='COMPOUNDED', name=name,
                         starting='Starting at', amount=amount, unit='/mo', qualifier='Select multi-month plans',
                         f_in=f_in, f_land=f_land, anim_in='oversize' if vid == 'sema' else 'none', f_out=f_out, f_gone=f_gone,
                         anim_out=anim_out, layout=lay,
                         rule='"Starting at" and "Select multi-month plans" are parts of the price element: they can never be on '
                              'screen without the price or the price without them'))
BEN_ITEMS = [
    dict(id='ben_dose', big='Same price', small='at any dose', f_in=EV['b1'] - 6, f_land=EV['b1'], f_out=EV['b2'] - 20, f_gone=EV['b2'] - 14, act='lock',
         note='both liquid levels swing (f270-309), in the window above the label, while SAME PRICE stays perfectly still'),
    dict(id='ben_fees', big='No', small='membership fees', f_in=EV['b2'] - 14, f_land=EV['b2'], f_out=EV['b3'] - 12, f_gone=EV['b3'] - 6, act='strike',
         note='"membership fees" lands and holds (b2-14..b2-10), then a strike is drawn across it left to right (b2-8..b2-3), then NO stamps on the beat (b2); the strike stays until the line exits'),
    dict(id='ben_door', big='Delivered', small='to your door', f_in=EV['b3'] - 6, f_land=EV['b3'], f_out=EV['b3_out'], f_gone=EV['b3_out'] + 6, act='slide',
         note='slides in from the right like a parcel arriving; vials dolly toward camera f375-405 ("to you")'),
]
for b in BEN_ITEMS:
    lay = {r: dict(top=BL[r]['text_top'], bottom=BL[r]['text_bottom'], icon=BL[r]['icon'], big_px=BL[r]['big'],
                   small_px=BL[r]['small'], x=540) for r in RATIOS}
    ELEMENTS.append(dict(id=b['id'], kind='benefit', role='benefit', big=b['big'], small=b['small'], act=b['act'],
                         f_in=b['f_in'], f_land=b['f_land'], f_out=b['f_out'], f_gone=b['f_gone'],
                         anim_in='slideR' if b['act'] == 'slide' else ('strike' if b['act'] == 'strike' else 'oversize'),
                         anim_out='up', note=b['note'], layout=lay))
ELEMENTS.append(dict(
    id='endcard', kind='sharedCard', role='endcard', f_in=EV['end'], f_land=EV['end'] + CARD_BUILD_F, f_out=None, f_gone=None,
    src='endcard/endcard.html', vials=dict(sema='sema_card', tirz='tirz_card'),
    note='The shared V1/V2 end card (orchestrator, endcard/): rendered per build-in frame (t = (f - f_in) / fps) by '
         'pricedrop/endcard_frames.mjs, with the Cycles card vials; its own disclaimer replaces ours from f_in. Hard cut '
         'into it on the downbeat.'))
ELEMENTS.append(dict(id='disclaimer', kind='disclaimer', role='fine', text=DISCLAIMER, f_in=0, f_land=0, f_out=None, f_gone=None,
                     layout=DISC, rule='exact text, visible and static on every frame, inside the safe box, never moved by whips'))

# ------------------------------------------------------------------------------------------------ sound: music events and SFX
_w = lambda key: next(w for l in VO for k, w in l['words'].items() if k == key)   # VO word frame (after _fr)
MUSIC = [   # sync points for the music session; every one tolerates +-0.3 s
    dict(f=0, kind='drop', label='Full drop on the downbeat, no intro'),
    dict(f=30, kind='accent', label='Sub thump with DROPPED landing (beat 1.3)'),
    dict(f=45, kind='accent', label='Accent: $58 lands, VO "dropped" (f%d)' % _w('dropped')),
    dict(f=EV['whip'] - 15, kind='fill', label='Drum fill into the whip'),
    dict(f=EV['tirz'], kind='accent', label='Stab: $79 lands'),
    dict(f=round(round(_w('$79') / 7.5) * 7.5), kind='accent', label='Accent under "seventy-nine" (VO f%d), nearest 8th' % _w('$79')),
    dict(f=EV['b1'], kind='accent', label='Stab: SAME PRICE (VO "Same" f%d)' % _w('Same')),
    dict(f=EV['b2'], kind='accent', label='Stab: NO stamps (VO "No" f%d)' % _w('No')),
    dict(f=EV['b3'], kind='accent', label='Stab + 1/8 delay throw: DELIVERED (VO f%d)' % _w('Delivered')),
    dict(f=EV['end'] - 30, kind='riser', label='Half-bar filter riser + snare roll'),
    dict(f=EV['end'] - 15, kind='silence', label='One beat of silence before the end card'),
    dict(f=EV['end'], kind='button', label='Button: full-band tonic hit on the end card (no bells/chimes), ring-out 3 s'),
    dict(f=EV['logo'], kind='accent', label='Optional soft low accent on "MyFastRx" (VO f%d), no sting' % _w('MyFastRx')),
    dict(f=EV['end'] + 60, kind='bed', label='Soft pad bed under the hold; last chord rings to the end'),
]
# Client (Dec 20): no chimes, bells or glassy tings anywhere. Palette = whooshes, soft impacts, paper / stamp sounds
# and subtle risers; nothing pitched. ALLOWED_SFX is enforced by qa.py.
ALLOWED_SFX = ['whoosh', 'impact', 'paper', 'stamp', 'riser']
SFX = [
    dict(id='open_impact', f=0, sync='transient', kind='impact', gain_db=-6, meaning='The headline hits the frame: deep soft impact + sub drop 80->35 Hz, no tonal ring'),
    dict(id='paper_prices', f=8, sync='transient', kind='paper', gain_db=-18, meaning='PRICES lands: a short dry card flick'),
    dict(id='paper_just', f=15, sync='transient', kind='paper', gain_db=-17, meaning='JUST lands (beat 2): card flick, a variation'),
    dict(id='fall_dropped', f=24, f_end=30, sync='end', kind='whoosh', gain_db=-14, meaning='DROPPED falls: a short downward air whoosh ending on the landing'),
    dict(id='thud_dropped', f=30, sync='transient', kind='impact', gain_db=-8, meaning='DROPPED hits the line: low soft thud, felt more than heard'),
    dict(id='whoosh_out', f=37, sync='peak', kind='whoosh', gain_db=-18, meaning='The headline falls out of frame'),
    dict(id='land_sema', f=45, sync='transient', kind='impact', gain_db=-12, meaning='$58 lands with the VO "dropped": soft felted impact'),
    dict(id='whip_1', f=EV['whip'], sync='peak', kind='whoosh', gain_db=-12, meaning='Whip pan, peak on the hidden cut'),
    dict(id='land_tirz', f=EV['tirz'], sync='transient', kind='impact', gain_db=-12, meaning='$79 lands: soft impact, a variation'),
    dict(id='whoosh_tilt', f=EV['tilt'], sync='peak', kind='whoosh', gain_db=-14, meaning='Tilt into the benefits world'),
    dict(id='land_b1', f=EV['b1'], sync='transient', kind='impact', gain_db=-13, meaning='SAME PRICE locks in with the VO "Same price"'),
    dict(id='strike', f=EV['b2'] - 8, f_end=EV['b2'] - 3, sync='end', kind='paper', gain_db=-15, meaning='Marker strike across "membership fees": a fast paper scrape'),
    dict(id='stamp_no', f=EV['b2'], sync='transient', kind='stamp', gain_db=-10, meaning='NO stamps down with the VO "No": rubber stamp on paper'),
    dict(id='whoosh_door', f=EV['b3'] - 2, sync='peak', kind='whoosh', gain_db=-14, meaning='DELIVERED slides in'),
    dict(id='land_b3', f=EV['b3'], sync='transient', kind='paper', gain_db=-14, meaning='DELIVERED parks: a parcel-on-table paper thump'),
    dict(id='riser', f=EV['end'] - 30, f_end=EV['end'] - 15, sync='end', kind='riser', gain_db=-16, meaning='Subtle noise lift into the gap; sync point is its end'),
    dict(id='end_hit', f=EV['end'], sync='transient', kind='impact', gain_db=-8, meaning='End card cut on the bar-8 downbeat'),
]
for s in SFX: s['grid'] = bb(s['f'])
for m in MUSIC: m['grid'] = bb(m['f'])
for s in SHOTS: s['grid'] = [bb(s['f0']), bb(s['f1'])]

# board frames for the contact sheet: (frame, caption)
BOARD = [
    (4, 'GLP-1 arriving from oversize (downbeat)'), (12, 'PRICES lands (8th)'), (21, 'JUST settled'),
    (27, 'DROPPED falls through (6 frames, blurred)'), (31, 'DROPPED hits beat 3: jolt'), (41, 'Cut on motion at f38: price drops in, the vial rises into the hero spot'),
    (46, '$58/mo locked on beat 4 (1.5 s), VO "dropped"'), (EV['sweep_sema'] + 18, 'Light sweep peaks under "fifty-eight"'),
    (EV['whip'] - 2, 'Whip pan left (motion blur hides the cut)'), (EV['tirz'] + 1, 'Navy dark-field world: $79/mo lands'),
    (EV['sweep_tirz'] + 18, 'Light sweep peaks under "seventy-nine"'), (EV['tilt'] - 4, 'Tilt up out of the dark world'),
    (EV['b1'] + 13, 'SAME PRICE holds; Semaglutide low, Tirzepatide high'), (EV['b1'] + 26, 'Levels swapped: the liquid reads'),
    (EV['b2'] - 9, '"membership fees" lands'), (EV['b2'] - 4, 'Strike drawn across'), (EV['b2'] + 4, 'NO stamped; the strike stays'), (EV['b3'] + 3, 'DELIVERED parks'),
    (EV['end'] - 8, 'Silent beat: light over the pair'), (EV['end'] + 6, 'Shared end card builds in on the downbeat'),
    (EV['end'] + CARD_COMPLETE_F + 15, 'End card complete (t = +1.5 s)'), (EV['end'] + 66, 'CTA press'), (N - 1, 'Last frame (complete hold >= 3.8 s)'),
]

# ------------------------------------------------------------------------------------------------ QA contract
QA = dict(
    allowed_sfx=ALLOWED_SFX,
    frames=N, fps=FPS, duration_s=N / FPS, price_readable_by_frame=45, price_readable_by_s=1.5, endcard_complete_frame=EV['end'] + CARD_COMPLETE_F,
    endcard_hold_min_frames=90, max_static_run_frames=3, min_contrast_fine=4.5, min_contrast_large=3.0,
    min_px=dict(fine=dict(**{'9x16': 22, '4x5': 21, '1x1': 21}), qualifier=30, label=24, price=90, headline=100, benefit=60, cta=32),
    min_px_reason='client direction 2026-12-20: smaller, less prominent disclaimer (V1 uses 23/22/21 px); qualifiers >= 30 px (>= disclaimer + 5) and always beside the price (FTC proximity); tracked all-caps labels >= 24 px',
    safe_exceptions={'9x16': {'disclaimer_bottom_max': 1336, 'applies_to': 'shared end card disclaimer (sharedCard)', 'reason': 'client direction 2026-12-20: disclaimer moved to the bottom of the end card; every other element stays inside y <= 1248'},
                     '4x5': {'card_box': [72, 70, 1008, 1290], 'applies_to': 'shared end card (sharedCard) from its cut',
                             'reason': 'orchestrator decision 2026-12-20: delivery uses per-placement asset customization; 4:5 serves Feed (no UI overlay on the media); V1 ships with the same bounds'},
                     '1x1': {'card_box': [72, 44, 1008, 1040], 'applies_to': 'shared end card (sharedCard) from its cut',
                             'reason': 'orchestrator decision 2026-12-20: delivery uses per-placement asset customization; 1:1 serves Feed (no UI overlay on the media); V1 ships with the same bounds'}}, phone_width_pt=390,
    banned=['12-month', '12 month', 'twelve', 'upfront', 'up front', 'monthly equivalent', 'coupon', 'promo code', 'code ',
            'ozempic', 'wegovy', 'mounjaro', 'zepbound', 'generic', 'same active ingredient', 'clinically', 'proven',
            'before/after', 'before and after', 'lbs', 'pounds', 'lose ', 'guarantee', 'no automatic billing', 'fda-registered'],
    allowed_exception='"FDA-approved" may appear only inside the exact disclaimer ("Compounded medications are not FDA-approved.")',
)

def plate_frames(vid, track):
    out = []
    for f in range(N):
        if not track[f]['visible']: out.append(None); continue
        job = next(j for j in PLATES if j['vial'] == vid and any(a <= f <= b for a, b in j['uses']))
        seq = next((q for q in job['seq'] if q['f0'] <= f <= q['f1']), None)
        out.append(dict(job=job['id'], frame=f if seq else 'still'))
    return out
def plate_frames(vid, track):
    out = []
    for f in range(N):
        if not track[f]['visible'] or f >= EV['end']: out.append(None); continue
        job = next(j for j in PLATES if j['vial'] == vid and any(a <= f <= b for a, b in j['uses']))
        q = next((q for q in job['seq'] if q['f0'] <= f < q['f0'] + q['n']), None)
        out.append(dict(job=job['id'], frame=f'{q["name"]}_{f - q["f0"]:03d}' if q else 'still'))
    return out
VIALS_BAKED = dict(sema=vial_track(SEMA, FILL_SEMA), tirz=vial_track(TIRZ, FILL_TIRZ, 0.5))
for j in PLATES:   # the Cycles render list: voice-independent (local sequence indices), shared by both timelines
    j['home_world'] = to_world(*j['home'])
    j['renders'] = ['still'] + [f'{q["name"]}_{k:03d}' for q in j['seq'] for k in range(q['n'])]
    j['params'] = {'still': dict(fill=FILL_REST, sweep=None)}
    for q in j['seq']:
        for k in range(q['n']):
            j['params'][f'{q["name"]}_{k:03d}'] = dict(fill=fill_curve(k, j['vial']) if q['name'] == 'fill' else FILL_REST,
                                                      sweep=dict(p=round(k / (q['n'] - 1), 4)) if q['name'] == 'sweep' else None)

TIMELINE = dict(
    schema='myfastrx.timeline/1', id=f'v2-price-drop-{VOICE}', title=f'GLP-1 Prices Just Dropped (Video 2, {VX["name"]})', voice=VOICE, events=EV,
    generated_by='pricedrop/build_timeline.py', fps=FPS, frames=N, duration_s=N / FPS,
    music=dict(bpm=BPM, frames_per_beat=FPB, beats_per_bar=4, frames_per_bar=FPBAR, bars=BARS, downbeat_frame=0,
               note='Every hit is on a beat (multiple of 15) or an 8th (rounded to the frame); f0 is the downbeat of the drop',
               events=MUSIC),
    formats={r: dict(w=R['w'], h=R['h'], safe=R['safe'], safe_source=R['safe_source'], content_box=content_box(r),
                     window_y0=WINB[r]) for r, R in RATIOS.items()},
    triple_safe=TRIPLE_SAFE,
    plate=dict(w=PLATE['w'], h=PLATE['h'], units='cm', camera=dict(position=[0, 0, 0], look='-Z', fov_v_deg=FOV_V,
               near=1, far=1000, sensor_fit='VERTICAL', shift_px=dict(x=CAMB['shift_x'], y=CAMB['shift_y']),
               roll_deg=CAMB['roll'])),
    vial_model=dict(standard='ISO 8362-1 10R', height_cm=VIAL_H, body_od_cm=VIAL_D, crown_od_cm=2.0, neck_od_cm=1.65,
                    origin='geometric centre of the overall height', up='+Y',
                    labels=dict(sema=dict(name='SEMAGLUTIDE', line2='Compounded Medication', line3='Rx Only', accent='#1668E0', cap='#2B559C'),
                                tirz=dict(name='TIRZEPATIDE', line2='Compounded Medication', line3='Rx Only', accent=C['navy'], cap='#33405A')),
                    note='cap colours are real moulded-PP tones (slightly desaturated brand blue / slate), not flat brand swatches'),
    vials=VIALS_BAKED,
    plates=PLATES, plate_frames=dict(sema=plate_frames('sema', VIALS_BAKED['sema']), tirz=plate_frames('tirz', VIALS_BAKED['tirz'])),
    vial_keys=dict(sema=SEMA, tirz=TIRZ, note='authoring keys in plate px (sx, sy = vial centre, h = on-screen height); baked above'),
    cuts=[38, EV['whip'], EV['tilt'], EV['end']],   # frames that start a new picture: the shutter (motion blur) never reaches across them
    worlds=WORLDS, segments=SEGMENTS, light_sweeps=SWEEPS, colors=C,
    shots=SHOTS, vo=VO, type=dict(family='Geist 1.900 (OFL-1.1)', cap_height_em=CAP, elements=ELEMENTS, scale=TYPE),
    sfx=SFX, board=[dict(f=f, grid=bb(f), caption=c) for f, c in BOARD], qa=QA,
)

if __name__ == '__main__':
    out = os.path.join(HERE, f'timeline_{VOICE}.json')
    with open(out, 'w') as fh: json.dump(TIMELINE, fh, indent=1)
    print('wrote', out, f'{os.path.getsize(out) / 1e3:.0f} kB', '| voice', VX['name'], '| frames', N)
    # sync points for the music session, in tools/audio/songs/v2_final.py --sync format (seconds)
    sec = lambda f: round(f / FPS, 4); S = {'accents': [], 'benefits': []}
    for m in MUSIC:
        k, L = m['kind'], m['label'].lower()
        if k == 'drop': S['impact'] = sec(m['f'])
        elif k in ('fill', 'riser', 'button'): S[k] = sec(m['f'])
        elif k == 'silence': S['gap'] = sec(m['f'])
        elif k == 'accent':
            if '$58' in L: S['price1'] = sec(m['f'])
            elif '$79' in L: S['price2'] = sec(m['f'])
            elif 'myfastrx' in L: S['soft_accent'] = sec(m['f'])
            elif any(w in L for w in ('same price', 'no stamps', 'delivered')): S['benefits'].append(sec(m['f']))
            else: S['accents'].append(sec(m['f']))
    S['end'] = N / FPS; S['vo'] = VO_FILE; S['vo_offset_s'] = VO_OFFSET_S; S['voice'] = VX['name']
    S['whip_cut'] = sec(EV['whip']); S['tilt_cut'] = sec(EV['tilt']); S['endcard'] = sec(EV['end'])
    json.dump(S, open(os.path.join(HERE, f'sync_{VOICE}.json'), 'w'), indent=1)
    print('wrote', f'sync_{VOICE}.json', json.dumps(S))
    if '--vo' not in sys.argv and not any(a.startswith('--vo=') for a in sys.argv):   # default: build both voices
        import subprocess
        subprocess.run([sys.executable, __file__, '--vo', 'talia1'], check=True)
