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
BARS = 9.5
N = int(BARS * FPBAR)            # 570 frames = 19.0 s (9.5 bars), retimed to the measured VO (Gia take 4)
def bb(f):                       # frame -> "bar.beat" (1-based), with the frame offset inside the beat
    bar, r = divmod(f, FPBAR); beat, off = divmod(r, FPB)
    return f'{bar + 1}.{beat + 1}' + (f'+{off}f' if off else '')

# ------------------------------------------------------------------------------------------------ copy (exact, from the brief)
DISCLAIMER = ('MyFastRx does not manufacture medications. Product appearance and labeling may vary. '
              'Compounded medications are not FDA-approved. Prescription required. Results may vary.')
# Measured VO: Gia take 4 (vo/v2_pricedrop_vo_take4.mp3, 16.59 s), energy windows from vo/v2_pricedrop_vo_take4_timing.json.
# VO_OFFSET = 0: the read starts on frame 0. Sync: "dropped" 1.50 s = f45 (beat 1.4, the price-land hit), "fifty-eight"
# 3.90 s under the Semaglutide sweep peak, "seventy-nine" 7.02 s = f211 (beat 4.3 under the Tirzepatide sweep peak),
# "Same price" 8.91 s ~ f270 hit, "No" 10.89 s ~ f330 stamp, "Delivered" 12.23 s ~ f375 park, "MyFastRx" 15.18 s ~ f450
# logo land. Every hit tolerates +-0.3 s, so an alternative read of similar length (Talia) only moves this block.
VO_OFFSET_S = 0.0
VO_FILE = 'vo/v2_pricedrop_vo_take4.mp3'
_fr = lambda t: round((t + VO_OFFSET_S) * FPS)
VO = [
    dict(id='L1', text='GLP-1 prices just dropped!', t=[0.06, 2.12], words={'GLP-1': 0.0, 'prices': 0.86, 'just': 1.2, 'dropped': 1.5}),
    dict(id='L2', text='Semaglutide starting at just $58 a month.', t=[2.47, 5.2], words={'$58': 3.9}),
    dict(id='L3', text='Tirzepatide starting at just $79 a month.', t=[5.68, 8.4], words={'$79': 7.02}),
    dict(id='L4a', text='Same price at any dose.', t=[8.91, 10.63], words={'Same': 8.91}),
    dict(id='L4b', text='No membership fees.', t=[10.89, 11.96], words={'No': 10.89}),
    dict(id='L4c', text='Delivered to your door.', t=[12.23, 13.35], words={'Delivered': 12.23}),
    dict(id='L5', text='See if you qualify today at MyFastRx.', t=[13.72, 16.47], words={'MyFastRx': 15.18}),
]
for v in VO:
    v['f0'], v['f1'] = _fr(v['t'][0]), _fr(v['t'][1]); v['words'] = {w: _fr(t) for w, t in v['words'].items()}
    v['status'] = 'measured: Gia take 4'; v['file'] = VO_FILE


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
    'light': dict(bg_top='#F8F9FB', bg_bot='#DCE6F4', ink=C['navy'], accent=C['blue'], accent_small=C['blue600'],
                  fine=C['slate'], rig='bright-field'),
    'dark': dict(bg_top='#0A2A5E', bg_bot='#020E26', ink=C['white'], accent=C['sky'], accent_small=C['sky'],
                 fine=C['mist'], rig='dark-field'),
    'end': dict(bg_top=C['paper'], bg_bot='#E6EDF7', bg_split=0.46, ink=C['navy'], accent=C['blue'],
                accent_small=C['blue600'], fine=C['slate'], rig='bright-field'),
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
TYPE = dict(phone_pt_per_px=390 / 1080, min_fine_px=30, min_qualifier_px=42)

# disclaimer: same 30 px Medium in every format (11 pt on a phone), bottom of the safe box, visible on every frame
DISC_PX, DISC_LH = 30, 38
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
              dict(f=263, y0=w4, e='hold', cut=True), dict(f=420, y0=w5, e='hold', cut=True)]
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
LOCK = dict(hero=(-8, 4), pair_s=(10, 3), pair_t=(-10, 3), end_s=(-12, 3), end_t=(12, 3))
SEMA = [
    dict(f=0, sx=VIAL1_X, sy=S1_Y, h=VIAL1_H * 1.2, yaw=LOCK['hero'][0], tilt=LOCK['hero'][1], roll=-6, e='outCubic', vis=1),  # arrives oversize on the downbeat
    dict(f=8, sx=VIAL1_X, sy=S1_Y, h=VIAL1_H, yaw=LOCK['hero'][0], tilt=LOCK['hero'][1], roll=0, e='linear', vis=1),
    dict(f=34, sx=VIAL1_X, sy=S1_Y, h=VIAL1_H * 1.02, yaw=LOCK['hero'][0], tilt=LOCK['hero'][1], roll=0, e='inOutCubic', vis=1),   # pulled out of the "1"
    dict(f=46, sx=S2['sx'], sy=S2['sy'], h=HERO['h'], yaw=LOCK['hero'][0], tilt=LOCK['hero'][1], roll=0, e='inOutSine', vis=1),
    dict(f=157, sx=S2['sx'] + 6, sy=S2['sy'], h=HERO['h'] * 1.05, yaw=LOCK['hero'][0], tilt=LOCK['hero'][1], roll=0, e='hold', vis=1),   # slow push
    dict(f=158, sx=S2['sx'], sy=S2['sy'], h=HERO['h'], yaw=LOCK['hero'][0], tilt=LOCK['hero'][1], roll=0, e='hold', vis=0, cut=True),
    dict(f=263, sx=BEN['xs'][0], sy=BEN_Y, h=BEN['h'], yaw=LOCK['pair_s'][0], tilt=LOCK['pair_s'][1], roll=0, e='inOutSine', vis=1, cut=True),
    dict(f=375, sx=BEN['xs'][0], sy=BEN_Y, h=BEN['h'] * 1.02, yaw=LOCK['pair_s'][0], tilt=LOCK['pair_s'][1], roll=0, e='outCubic', vis=1),
    dict(f=405, sx=BEN['xs'][0] - 14, sy=BEN_Y, h=BEN['h'] * 1.12, yaw=LOCK['pair_s'][0], tilt=LOCK['pair_s'][1], roll=0, e='linear', vis=1),
    dict(f=419, sx=BEN['xs'][0] - 16, sy=BEN_Y, h=BEN['h'] * 1.14, yaw=LOCK['pair_s'][0], tilt=LOCK['pair_s'][1], roll=0, e='hold', vis=1),
    dict(f=420, sx=END_VIAL_X[0], sy=END_Y, h=END_VIAL_H * 1.25, yaw=LOCK['end_s'][0], tilt=LOCK['end_s'][1], roll=0, e='outCubic', vis=1, cut=True),
    dict(f=428, sx=END_VIAL_X[0], sy=END_Y, h=END_VIAL_H, yaw=LOCK['end_s'][0], tilt=LOCK['end_s'][1], roll=0, e='linear', vis=1),   # slow push: never still
    dict(f=569, sx=END_VIAL_X[0], sy=END_Y, h=END_VIAL_H * 1.05, yaw=LOCK['end_s'][0], tilt=LOCK['end_s'][1], roll=0, e='hold', vis=1),
]
TIRZ = [
    dict(f=0, sx=S2['sx'], sy=S2['sy'], h=HERO['h'], yaw=LOCK['hero'][0], tilt=LOCK['hero'][1], roll=0, e='hold', vis=0),
    dict(f=158, sx=S2['sx'], sy=S2['sy'], h=HERO['h'], yaw=LOCK['hero'][0], tilt=LOCK['hero'][1], roll=0, e='inOutSine', vis=1, cut=True),
    dict(f=262, sx=S2['sx'] + 6, sy=S2['sy'], h=HERO['h'] * 1.05, yaw=LOCK['hero'][0], tilt=LOCK['hero'][1], roll=0, e='hold', vis=1),
    dict(f=263, sx=BEN['xs'][1], sy=BEN_Y, h=BEN['h'], yaw=LOCK['pair_t'][0], tilt=LOCK['pair_t'][1], roll=0, e='inOutSine', vis=1, cut=True),
    dict(f=375, sx=BEN['xs'][1], sy=BEN_Y, h=BEN['h'] * 1.02, yaw=LOCK['pair_t'][0], tilt=LOCK['pair_t'][1], roll=0, e='outCubic', vis=1),
    dict(f=405, sx=BEN['xs'][1] + 14, sy=BEN_Y, h=BEN['h'] * 1.12, yaw=LOCK['pair_t'][0], tilt=LOCK['pair_t'][1], roll=0, e='linear', vis=1),
    dict(f=419, sx=BEN['xs'][1] + 16, sy=BEN_Y, h=BEN['h'] * 1.14, yaw=LOCK['pair_t'][0], tilt=LOCK['pair_t'][1], roll=0, e='hold', vis=1),
    dict(f=420, sx=END_VIAL_X[1], sy=END_Y, h=END_VIAL_H * 1.25, yaw=LOCK['end_t'][0], tilt=LOCK['end_t'][1], roll=0, e='outCubic', vis=1, cut=True),
    dict(f=428, sx=END_VIAL_X[1], sy=END_Y, h=END_VIAL_H, yaw=LOCK['end_t'][0], tilt=LOCK['end_t'][1], roll=0, e='linear', vis=1),
    dict(f=569, sx=END_VIAL_X[1], sy=END_Y, h=END_VIAL_H * 1.05, yaw=LOCK['end_t'][0], tilt=LOCK['end_t'][1], roll=0, e='hold', vis=1),
]
END_BOB = dict(f0=428, amp_px=5, period_f=120)   # the end-card vials float: a slow 4 s bob, the two out of phase
def vial_track(keys, fill_keys, phase=0.0):
    b = bake(keys, ['sx', 'sy', 'h', 'yaw', 'tilt', 'roll', 'vis'])
    for f in range(END_BOB['f0'], N):
        ramp = min(1, (f - END_BOB['f0']) / 30)
        b['sy'][f] += ramp * END_BOB['amp_px'] * math.sin(2 * math.pi * ((f - END_BOB['f0']) / END_BOB['period_f'] + phase))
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
FILL_SEMA = [dict(f=0, fill=.45, e='hold'), dict(f=270, fill=.45, e='inOutSine'), dict(f=283, fill=.22, e='inOutSine'),
             dict(f=296, fill=.72, e='inOutSine'), dict(f=309, fill=.45, e='hold')]
FILL_TIRZ = [dict(f=0, fill=.45, e='hold'), dict(f=270, fill=.45, e='inOutSine'), dict(f=283, fill=.72, e='inOutSine'),
             dict(f=296, fill=.22, e='inOutSine'), dict(f=309, fill=.45, e='hold')]


# ------------------------------------------------------------------------------------------------ Cycles plate jobs
# Every vial pixel comes from one of these renders. One vial per job, film transparent, the ground visible to
# refraction only (so the glass refracts the same gradient the 2D comp draws behind it). 'home' = where the vial sits
# in the 1080x1920 plate when rendered (it is then moved/scaled in 2D). 'seq' = frame ranges rendered per frame (light
# sweeps, the liquid beat); every other frame uses the job's still (fill .45, no sweep).
PLATES = [
    dict(id='sema_hero', vial='sema', world='light', home=[HERO['sx'], HERO['sy'], HERO['h'] * 1.05], rot=LOCK['hero'], uses=[[0, 157]],
         seq=[dict(f0=96, f1=132, why='sweep_sema')]),
    dict(id='tirz_hero', vial='tirz', world='dark', home=[HERO['sx'], HERO['sy'], HERO['h'] * 1.05], rot=LOCK['hero'], uses=[[158, 262]],
         seq=[dict(f0=190, f1=226, why='sweep_tirz')]),
    dict(id='sema_pair', vial='sema', world='light', home=[BEN['xs'][0], BEN_Y, BEN['h'] * 1.14], rot=LOCK['pair_s'], uses=[[263, 419]],
         seq=[dict(f0=270, f1=309, why='fill (same price at any dose)'), dict(f0=405, f1=419, why='sweep_pair')]),
    dict(id='tirz_pair', vial='tirz', world='light', home=[BEN['xs'][1], BEN_Y, BEN['h'] * 1.14], rot=LOCK['pair_t'], uses=[[263, 419]],
         seq=[dict(f0=270, f1=309, why='fill (same price at any dose)'), dict(f0=405, f1=419, why='sweep_pair')]),
    dict(id='sema_end', vial='sema', world='end', home=[END_VIAL_X[0], END_Y, END_VIAL_H * 1.25], rot=LOCK['end_s'], uses=[[420, N - 1]],
         seq=[dict(f0=480, f1=510, why='sweep_end')]),
    dict(id='tirz_end', vial='tirz', world='end', home=[END_VIAL_X[1], END_Y, END_VIAL_H * 1.25], rot=LOCK['end_t'], uses=[[420, N - 1]],
         seq=[dict(f0=480, f1=510, why='sweep_end')]),
]

# camera: whips and tilts are lens shifts in plate px (Blender shift_x/shift_y, three.js setViewOffset); a small
# impact jolt when "DROPPED" lands; roll in degrees
CAM = [
    dict(f=0, sx=0, sy=0, roll=0, e='hold'),
    dict(f=30, sx=0, sy=-14, roll=.5, e='outCubic'), dict(f=33, sx=0, sy=0, roll=0, e='hold'),      # impact jolt
    dict(f=152, sx=0, sy=0, roll=0, e='inCubic'), dict(f=158, sx=1250, sy=0, roll=2, e='hold'),       # whip left (content exits left)
    dict(f=158, sx=-1250, sy=0, roll=-2, e='outCubic', cut=True), dict(f=165, sx=0, sy=0, roll=0, e='hold'),
    dict(f=255, sx=0, sy=0, roll=0, e='inCubic'), dict(f=263, sx=0, sy=1500, roll=0, e='hold'),       # tilt: content exits up
    dict(f=263, sx=0, sy=-1500, roll=0, e='outCubic', cut=True), dict(f=270, sx=0, sy=0, roll=0, e='hold'),
    dict(f=420, sx=0, sy=0, roll=0, e='hold', cut=True),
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
assert CAMB['shift_x'][157] > 400 and CAMB['shift_x'][158] < -1000 and CAMB['shift_x'][165] == 0, CAMB['shift_x'][150:166]

def win_bake():
    out = {}
    for r, keys in WIN.items():
        b = bake(keys, ['y0']); out[r] = [round(v, 1) for v in b['y0']]
    return out
WINB = win_bake()

# ------------------------------------------------------------------------------------------------ worlds, lights
SEGMENTS = [dict(f0=0, f1=157, world='light'), dict(f0=158, f1=262, world='dark'), dict(f0=263, f1=419, world='light'),
            dict(f0=420, f1=N - 1, world='end')]
SWEEPS = [  # one soft strip light travelling across the glass (the "premium" beat), once per vial and once on the end card
    dict(id='sweep_sema', f0=96, f1=132, targets=['sema'], from_x=-1.4, to_x=1.4, note='peaks under "fifty-eight" (3.9 s)'),
    dict(id='sweep_tirz', f0=190, f1=226, targets=['tirz'], from_x=-1.4, to_x=1.4, note='peaks under "seventy-nine" (7.02 s)'),
    dict(id='sweep_pair', f0=405, f1=419, targets=['sema', 'tirz'], from_x=-1.4, to_x=1.4, note='the silent beat'),
    dict(id='sweep_end', f0=480, f1=510, targets=['sema', 'tirz'], from_x=-1.4, to_x=1.4),
]

# ------------------------------------------------------------------------------------------------ shots (the board)
SHOTS = [
    dict(id='S1', name='Hook: GLP-1 PRICES JUST DROPPED', f0=0, f1=37, world='light',
         picture='"GLP-" slams in from oversize on the downbeat with the Semaglutide vial standing in as the "1". PRICES (f8), '
                 'JUST (f15) stack under it; DROPPED falls from above the frame (f24, gravity, 6 frames) and lands on beat 3 '
                 '(f30) with a squash and a camera jolt; f34-37 the whole headline keeps falling out of frame.',
         refs=['Apple "Don\'t Blink": 5-7 frame words, type acts out its meaning', 'iPhone Air: product as a letter of the headline',
               'motionmaxxing: arrive from oversize, nothing grows from zero', 'Meta: hook with visual + sound 1.5x']),
    dict(id='S2', name='Semaglutide $58/mo', f0=38, f1=157, world='light',
         picture='Hard cut on motion at f38: the price column drops in from above while the vial is pulled out of the "1" into '
                 'the hero spot; the price locks on beat 4 (f45) exactly as the VO says "dropped". Slow push; one light sweep '
                 'runs across the glass (f96-132), peaking under "fifty-eight".',
         refs=['Ramp and hold', 'BUCK x Oura: tone-on-tone world per product', 'Oura: macro, low camera', 'research/01 #4: qualifier on screen with the price']),
    dict(id='S3', name='Tirzepatide $79/mo', f0=158, f1=262, world='dark',
         picture='Whip pan left as the VO finishes "a month" (cut hidden in the blur at f158) into a navy dark-field world; the '
                 'Tirzepatide vial and its price column land on beat 3.4 (f165), same layout as Semaglutide. Light sweep f190-226, '
                 'peaking under "seventy-nine".',
         refs=['Whip-pan cut hiding', 'research/02 §3.1 dark-field glass (strip lights draw white edges)', 'motionmaxxing: cut on motion']),
    dict(id='S4', name='Same price at any dose / No membership fees / Delivered to your door', f0=263, f1=419, world='light',
         picture='Tilt into a bright world with both vials together. Three benefit beats, each landing on the grid with its VO: '
                 'SAME PRICE locks (f270) while both liquid levels swing obviously (f270-309); "membership fees" is struck and NO '
                 'stamps (f330), the strike stays; DELIVERED slides in like a parcel (f375). Text clears for one silent beat '
                 '(f405-419) while a light passes the pair.',
         refs=['research/01 #4: "same price at any dose" is the rare differentiator', 'Type that acts out meaning (Don\'t Blink)',
               'research/03: one beat of silence before the end card', 'Meta: USP context 5.3x']),
    dict(id='S5', name='End card', f0=420, f1=N - 1, world='end',
         picture='Hard cut on the bar-8 downbeat as the VO starts "See if you qualify": the brief\'s end card, both vials in their '
                 'price columns. The official logo lands from oversize on f450 with "MyFastRx". Light sweep f480-510, CTA '
                 'pulse f540; the vials keep a slow push and float, so no frame is static. Complete from f450: 4.0 s hold.',
         refs=['Brief end card (exact copy and order)', 'Meta: brand on screen <=25 % of duration (logo 21 %)', 'Meta: CTA visual + audio 1.9x',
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
    dict(id='hl_glp', kind='glp', role='headline', text='GLP-', weight=900, f_in=0, f_land=8, anim_in='oversize', f_out=34,
         f_gone=38, anim_out='fall', anchor='vial:sema:left', gap_px=GAP1,
         layout={r: dict(px=HL1_PX, baseline=HL[r]['base'][0]) for r in RATIOS}),
    hl_elem('hl_prices', 'PRICES', 1, 8, 15, 'oversize'),
    hl_elem('hl_just', 'JUST', 2, 15, 21, 'oversize'),
    hl_elem('hl_dropped', 'DROPPED', 3, 24, 30, 'gravity'),
]
for p, (vid, name, amount, f_in, f_land, f_out, f_gone, anim_out) in enumerate([
        ('sema', 'Semaglutide', '58', 38, 45, 152, 158, 'none'),
        ('tirz', 'Tirzepatide', '79', 158, 158, 255, 263, 'none')]):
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
    dict(id='ben_dose', big='Same price', small='at any dose', f_in=264, f_land=270, f_out=316, f_gone=322, act='lock',
         note='both liquid levels swing (f270-309), a quarter of the body each way, while SAME PRICE stays perfectly still'),
    dict(id='ben_fees', big='No', small='membership fees', f_in=322, f_land=330, f_out=363, f_gone=369, act='strike',
         note='"membership fees" lands f322, a blue strike draws f326-330, NO stamps on beat 6.3 (f330); the strike stays until the line exits'),
    dict(id='ben_door', big='Delivered', small='to your door', f_in=369, f_land=375, f_out=396, f_gone=402, act='slide',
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
    id='endcard', kind='endcard', role='endcard', f_in=420, f_land=438, f_out=None, f_gone=None,
    copy=dict(eyebrow='GLP-1 WEIGHT LOSS', cols=[dict(vial='sema', eyebrow='COMPOUNDED', name='Semaglutide', amount='58'),
                                                 dict(vial='tirz', eyebrow='COMPOUNDED', name='Tirzepatide', amount='79')],
              starting='Starting at', unit='/mo', qualifier='Select multi-month plans',
              checks=['Same Price at Any Dose', 'No Membership Fees', 'Delivered to Your Door'], cta='SEE IF YOU QUALIFY',
              url='MyFastRx.com'),
    stagger=dict(eyebrow=420, cols=421, qual=421, checks=[426, 429, 432], cta=435, url=438, logo=[444, 450], pulse=[540, 552]),
    logo=LOGO_SRC, layout={r: EL[r] for r in RATIOS}))
ELEMENTS.append(dict(id='disclaimer', kind='disclaimer', role='fine', text=DISCLAIMER, f_in=0, f_land=0, f_out=None, f_gone=None,
                     layout=DISC, rule='exact text, visible and static on every frame, inside the safe box, never moved by whips'))

# ------------------------------------------------------------------------------------------------ sound: music events and SFX
MUSIC = [   # provisional sync points (VO may still change to Talia: everything here tolerates +-0.3 s)
    dict(f=0, kind='drop', label='Full drop on the downbeat, no intro'),
    dict(f=30, kind='accent', label='Sub thump with DROPPED landing (beat 1.3)'),
    dict(f=45, kind='accent', label='Accent: price lands with the VO "dropped" (1.50 s, beat 1.4)'),
    dict(f=150, kind='fill', label='Drum fill into the whip (f135-150)'),
    dict(f=165, kind='accent', label='Stab: Tirzepatide price lands (5.5 s)'),
    dict(f=210, kind='accent', label='Accent under "seventy-nine" (7.02 s)'),
    dict(f=270, kind='accent', label='Stab: benefit 1, "Same price" (VO 8.91 s)'),
    dict(f=330, kind='accent', label='Stab: NO stamps (VO "No" 10.89 s)'),
    dict(f=375, kind='accent', label='Stab + 1/8 delay throw: DELIVERED (VO 12.23 s)'),
    dict(f=390, kind='riser', label='Half-bar filter riser + snare roll (f390-405)'),
    dict(f=405, kind='silence', label='One beat of silence (f405-419): VO "door" has ended (13.35 s)'),
    dict(f=420, kind='button', label='Button: full-band tonic hit on the end card (no bells/chimes), ring-out 3 s'),
    dict(f=450, kind='accent', label='Soft low accent with the logo and the VO "MyFastRx" (15.18 s), no sting'),
    dict(f=480, kind='bed', label='Soft pad bed under the hold; last chord rings to the end (f569)'),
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
    dict(id='whip_1', f=158, sync='peak', kind='whoosh', gain_db=-12, meaning='Whip pan, peak on the hidden cut'),
    dict(id='land_tirz', f=165, sync='transient', kind='impact', gain_db=-12, meaning='$79 lands: soft impact, a variation'),
    dict(id='whoosh_tilt', f=263, sync='peak', kind='whoosh', gain_db=-14, meaning='Tilt into the benefits world'),
    dict(id='land_b1', f=270, sync='transient', kind='impact', gain_db=-13, meaning='SAME PRICE locks in with the VO "Same price"'),
    dict(id='strike', f=326, f_end=330, sync='end', kind='paper', gain_db=-15, meaning='Marker strike across "membership fees": a fast paper scrape'),
    dict(id='stamp_no', f=330, sync='transient', kind='stamp', gain_db=-10, meaning='NO stamps down with the VO "No": rubber stamp on paper'),
    dict(id='whoosh_door', f=373, sync='peak', kind='whoosh', gain_db=-14, meaning='DELIVERED slides in'),
    dict(id='land_b3', f=375, sync='transient', kind='paper', gain_db=-14, meaning='DELIVERED parks: a parcel-on-table paper thump'),
    dict(id='riser', f=390, f_end=405, sync='end', kind='riser', gain_db=-16, meaning='Subtle noise lift into the gap; sync point is its end'),
    dict(id='end_hit', f=420, sync='transient', kind='impact', gain_db=-8, meaning='End card cut on the bar-8 downbeat'),
    dict(id='logo_land', f=450, sync='transient', kind='impact', gain_db=-16, meaning='Logo lands with "MyFastRx": a soft low impact, no sting'),
]
for s in SFX: s['grid'] = bb(s['f'])
for m in MUSIC: m['grid'] = bb(m['f'])
for s in SHOTS: s['grid'] = [bb(s['f0']), bb(s['f1'])]

# board frames for the contact sheet: (frame, caption)
BOARD = [
    (4, 'GLP- + vial "1" arriving from oversize (downbeat)'), (12, 'PRICES lands (8th)'), (21, 'JUST settled'),
    (27, 'DROPPED falls through (6 frames, blurred)'), (31, 'DROPPED hits beat 3: jolt'), (41, 'Cut on motion at f38: price drops in, vial pulled to hero'),
    (46, '$58/mo locked on beat 4 (1.5 s) with VO "dropped"'), (117, 'Light sweep peaks under "fifty-eight"'),
    (156, 'Whip pan left (motion blur hides the cut)'), (166, 'Navy dark-field world: $79/mo lands (5.5 s)'),
    (209, 'Light sweep peaks under "seventy-nine"'), (259, 'Tilt up out of the dark world'), (284, 'SAME PRICE holds, liquid levels swing'),
    (297, 'Levels swapped: the liquid reads'), (328, 'MEMBERSHIP FEES struck'), (334, 'NO stamped; the strike stays'),
    (378, 'DELIVERED parks'), (412, 'Silent beat: light over the pair'), (426, 'End card cut on the bar-8 downbeat'),
    (452, 'Logo lands with "MyFastRx" (f450)'), (495, 'Light sweep on the end card'), (568, 'Last frame (4.0 s complete hold)'),
]

# ------------------------------------------------------------------------------------------------ QA contract
QA = dict(
    allowed_sfx=ALLOWED_SFX,
    frames=N, fps=FPS, duration_s=N / FPS, price_readable_by_frame=45, price_readable_by_s=1.5, endcard_complete_frame=450,
    endcard_hold_min_frames=90, max_static_run_frames=3, min_contrast_fine=4.5, min_contrast_large=3.0,
    min_px=dict(fine=30, qualifier=42, label=30, price=100, headline=100, benefit=60, cta=36), phone_width_pt=390,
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
for j in PLATES:   # the render job list: every frame Cycles must produce, with its parameters
    j['home_world'] = to_world(*j['home'])
    j['renders'] = ['still'] + [f for q in j['seq'] for f in range(q['f0'], q['f1'] + 1)]
    j['fill'] = {str(f): None for f in []}
VIALS_BAKED = dict(sema=vial_track(SEMA, FILL_SEMA), tirz=vial_track(TIRZ, FILL_TIRZ, 0.5))
for j in PLATES:
    j['params'] = {'still': dict(fill=.45, sweep=None)}
    for f in j['renders'][1:]:
        sw = next((w for w in SWEEPS if w['f0'] <= f <= w['f1'] and j['vial'] in w['targets']), None)
        j['params'][str(f)] = dict(fill=VIALS_BAKED[j['vial']][f]['fill'],
                                   sweep=None if sw is None else dict(id=sw['id'], p=round((f - sw['f0']) / (sw['f1'] - sw['f0']), 4)))
    del j['fill']

TIMELINE = dict(
    schema='myfastrx.timeline/1', id='v2-price-drop', title='GLP-1 Prices Just Dropped (Video 2)',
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
    cuts=[38, 158, 263, 420],   # frames that start a new picture: the shutter (motion blur) never reaches across them
    worlds=WORLDS, segments=SEGMENTS, light_sweeps=SWEEPS, colors=C,
    shots=SHOTS, vo=VO, type=dict(family='Geist 1.900 (OFL-1.1)', cap_height_em=CAP, elements=ELEMENTS, scale=TYPE),
    sfx=SFX, board=[dict(f=f, grid=bb(f), caption=c) for f, c in BOARD], qa=QA,
)

if __name__ == '__main__':
    out = os.path.join(HERE, 'timeline.json')
    with open(out, 'w') as fh: json.dump(TIMELINE, fh, indent=1)
    print('wrote', out, f'{os.path.getsize(out) / 1e3:.0f} kB')
    print('vial-as-1 plate pos', round(VIAL1_X), round(S1_Y), 'h', VIAL1_H, '| hero cy', HERO['sy'], '| ben cy', BEN_Y, '| end cy', END_Y)
    for r in RATIOS:
        print(r, 'content', content_box(r), 'disc lines', len(DISC[r]['lines']), 'win', sorted(set(WINB[r])), 'end total', round(EL[r]['total']))
