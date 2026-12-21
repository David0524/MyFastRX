#!/usr/bin/env python3
"""Render QA for the Video 2 animatic (gates from research/04: agent-video-bench, motionmaxxing, adkit, reel).
    python3 pricedrop/qa.py <ratio> <vo>   -> pricedrop/out/<vo>/qa_<vo>_<ratio>.md + .json, exit 1 on any FAIL
Checks: ffprobe contract; black / one-frame-flash / static-run scan on decoded pixels; per-frame text metadata from the
renderer (safe zone of every settled text run, minimum sizes at phone scale, WCAG contrast against the pixels under it);
exact disclaimer on every frame; price never without "Starting at" + "Select multi-month plans" beside it; price readable
by f45; end card complete hold; both vials in more than one shot; banned copy; hits on the beat grid; determinism."""
import json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
R = sys.argv[1] if len(sys.argv) > 1 else '9x16'
VO = sys.argv[2] if len(sys.argv) > 2 else 'gia4'
SUF = ''
D = os.path.join(HERE, 'out', VO, R)
TL = json.load(open(os.path.join(HERE, f'timeline_{VO}.json')))
Q, F = TL['qa'], TL['formats'][R]
res = []
def check(name, ok, detail='', warn=False):
    res.append(dict(check=name, status='PASS' if ok else ('WARN' if warn else 'FAIL'), detail=detail))

# ---------------------------------------------------------------- 1. container contract
mp4 = os.path.join(D, f'animatic_{VO}_{R}.mp4')
pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-count_frames', '-of', 'json', mp4],
                               capture_output=True, text=True).stdout)
v = next(s for s in pr['streams'] if s['codec_type'] == 'video'); a = [s for s in pr['streams'] if s['codec_type'] == 'audio']
nf = int(v['nb_read_frames']); dur = float(pr['format']['duration'])
check('frame count', nf == Q['frames'], f'{nf} frames (want {Q["frames"]})')
check('duration', abs(nf / Q['fps'] - Q['duration_s']) < 1e-6 and abs(dur - Q['duration_s']) < 0.05, f'{dur:.3f} s container, {nf / Q["fps"]:.3f} s video')
check('frame rate', v['r_frame_rate'] == f'{Q["fps"]}/1', v['r_frame_rate'])
check('resolution', (v['width'], v['height']) == (F['w'], F['h']), f'{v["width"]}x{v["height"]}')
check('pixel format / colour', v['pix_fmt'] == 'yuv420p' and all(v.get(k) == 'bt709' for k in ('color_space', 'color_primaries', 'color_transfer')),
      f'{v["pix_fmt"]} space {v.get("color_space")} primaries {v.get("color_primaries")} trc {v.get("color_transfer")}')
with open(mp4, 'rb') as fh: head = fh.read(1 << 16)
check('faststart (moov before mdat)', 0 <= head.find(b'moov') < (head.find(b'mdat') if b'mdat' in head else 1 << 30), 'moov atom first' if head.find(b'moov') >= 0 else 'moov not in the first 64 kB')
# audio: the music session's mix must be the muxed track (not the temp click track), mastered to the delivery spec
import re, hashlib
src = json.load(open(os.path.join(os.path.dirname(mp4), 'audio_src.json'))) if os.path.exists(os.path.join(os.path.dirname(mp4), 'audio_src.json')) else {}
mixf = os.path.join(HERE, src['source']) if src.get('source', '').endswith('.wav') else None
real = bool(mixf and os.path.exists(mixf) and hashlib.sha256(open(mixf, 'rb').read()).hexdigest() == src.get('sha256'))
corr = 0.0
if real:
    dec = lambda f: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-t', str(Q['duration_s']), '-ac', '1', '-ar', '8000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    x, y = dec(mp4), dec(mixf); n = min(len(x), len(y)); x, y = x[:n] - x[:n].mean(), y[:n] - y[:n].mean()
    corr = float((x * y).sum() / (np.sqrt((x * x).sum() * (y * y).sum()) + 1e-12))
check('audio is the real mix', len(a) == 1 and real and corr > 0.98, f'{src.get("source", "no audio_src.json")}; waveform correlation {corr:.4f}' if a else 'missing')
eb = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', mp4, '-map', '0:a', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
summ = eb[eb.rfind('Summary:'):]
I = float(re.search(r'I:\s+(-?[\d.]+) LUFS', summ).group(1)); TP = float(re.search(r'Peak:\s+(-?[\d.]+) dBFS', summ).group(1))
check('loudness -16 LUFS +-0.3 (ebur128)', abs(I + 16) <= 0.3, f'{I:.1f} LUFS integrated')
check('true peak <= -1.5 dBTP (ebur128)', TP <= -1.5, f'{TP:.1f} dBTP')

# ---------------------------------------------------------------- 2. pixels: black, flashes, static runs
w, h = 540, round(540 * F['h'] / F['w'])
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-vf', f'scale={w}:{h}:flags=area,format=gray', '-f', 'rawvideo', '-'],
                     capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
mean = fr.mean((1, 2))
check('no black frames', bool((mean > 12).all()), f'min mean luma {mean.min():.1f}')
d = np.abs(np.diff(fr, axis=0)).mean((1, 2))            # d[i] = change from frame i to i+1
flashes = [i for i in range(1, len(fr) - 1) if d[i - 1] > 25 and d[i] > 25 and np.abs(fr[i - 1] - fr[i + 1]).mean() < 6]
check('no one-frame flashes', not flashes, f'{flashes[:10]}')
# "static" = nothing moves: fewer than 0.02 % of pixels change by more than 6 levels (so a slowly turning vial counts as
# motion, as in motionmaxxing's flat-frame gate, while film grain (+-2.5) and encoder noise do not)
moving_px = (np.abs(np.diff(fr, axis=0)) > 6).mean((1, 2))
static = moving_px < 0.0002
runs, cur, start = [], 0, 0
for i, s in enumerate(static):
    if s: cur += 1; start = start if cur > 1 else i
    else:
        if cur: runs.append((start, cur + 1))
        cur = 0
if cur: runs.append((start, cur + 1))
worst = max(runs, key=lambda r: r[1]) if runs else (None, 1)
check(f'no static run > {Q["max_static_run_frames"]} frames', worst[1] <= Q['max_static_run_frames'],
      f'longest identical-looking run: {worst[1]} frames from f{worst[0]}' if runs else 'every frame differs from the last')

# disclaimer legibility on the decoded pixels: inside the fine-print band (until the shared end card, which carries its
# own), the ground around the glyphs must stay uniform. Moving type passes BEHIND the band (feathered keep-out on the
# type layer); a crossing glyph shows up as ground spread far above grain (clean frames ~1, a crossing 25-57).
_TLD = [e for e in TL['type']['elements'] if e['kind'] == 'disclaimer'][0]['layout'][R]
_card = next((e['f_in'] for e in TL['type']['elements'] if e['kind'] == 'sharedCard'), Q['frames'])
_y0, _y1 = int(_TLD['y_top']) - 6, int(_TLD['y_bottom']) + 6; _x0, _x1 = int(F['safe']['x0']), int(F['safe']['x1'])
_raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-vf', f'crop={_x1 - _x0}:{_y1 - _y0}:{_x0}:{_y0},format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
_B = np.frombuffer(_raw, np.uint8).reshape(-1, _y1 - _y0, _x1 - _x0).astype(np.float32)[:_card]
_ref = _B[5]; _g = np.abs(_ref - np.median(_ref, 1, keepdims=True)) > 12
from numpy.lib.stride_tricks import sliding_window_view as _sw
_ground = ~_sw(np.pad(_g, 3), (7, 7)).any((2, 3))
_s = np.array([b[_ground].std() for b in _B]); _bad = [int(i) for i in np.nonzero(_s > 10)[0]]
check('disclaimer never crossed by type (pixel band)', not _bad, f'max ground spread {_s.max():.1f} (limit 10) at f{int(_s.argmax())}' + (f'; frames {_bad[:8]}' if _bad else ''))

# ---------------------------------------------------------------- 3. per-frame text metadata
meta = {int(k): m for k, m in json.load(open(os.path.join(D, 'meta.json'))).items()}
check('metadata for every frame', len(meta) == Q['frames'], f'{len(meta)} records')
miss = sorted({x for m in meta.values() for x in (m.get('missing_plates') or [])} | {f for f, m in meta.items() if any(i['id'] == 'endcard:missing' for i in m['items'])} if meta else set(), key=str)
miss = sorted(set(map(str, miss)) | {x for m in meta.values() for x in (m.get('standin_plates') or [])})
check('every vial pixel is a Cycles render (no missing plates / end-card frames / WIP stand-ins)', not miss, f'missing: {miss[:8]}' if miss else 'all sprites and end-card frames present')
S = F['safe']; PT = Q['phone_width_pt'] / F['w']
CARDF = next((e['f_in'] for e in TL['type']['elements'] if e['kind'] == 'sharedCard'), None)
viol, small, lowc = [], {}, []
role_min = {'fine': Q['min_px']['fine'][R] if isinstance(Q['min_px']['fine'], dict) else Q['min_px']['fine'], 'qualifier': Q['min_px']['qualifier'], 'label': Q['min_px']['label'],
            'headline': Q['min_px']['headline'], 'benefit': Q['min_px']['benefit'], 'cta': Q['min_px']['cta']}
minpx = {}
for f, m in meta.items():
    for it in m['items']:
        if it['alpha'] < 0.5 or not it['settled']: continue
        x0, y0, x1, y1 = it['bbox']
        bx = dict(S)
        exc = (Q.get('safe_exceptions') or {}).get(R) or {}
        if CARDF is not None and f >= CARDF:      # documented end-card exceptions (recorded in timeline qa.safe_exceptions)
            if 'card_box' in exc: bx = dict(zip(('x0', 'y0', 'x1', 'y1'), exc['card_box']))
            if it['id'].startswith('disclaimer') and 'disclaimer_bottom_max' in exc: bx['y1'] = exc['disclaimer_bottom_max']
        if it['role'] != 'logo' and (x0 < bx['x0'] - 1 or x1 > bx['x1'] + 1 or y0 < bx['y0'] - 1 or y1 > bx['y1'] + 1):
            viol.append((f, it['id'], [round(v) for v in it['bbox']]))
        key = it['role'] if not it['id'].endswith(':amount') else 'price'
        if it['id'].endswith(':$') or it['id'].endswith(':unit'): key = 'price-part'
        minpx[key] = min(minpx.get(key, 1e9), it['px'])
        if key in role_min and it['px'] < role_min[key] - 0.01: small.setdefault(it['id'], it['px'])
        if key == 'price' and it['px'] < Q['min_px']['price']: small.setdefault(it['id'], it['px'])
        c = it.get('contrast')
        need = Q['min_contrast_fine'] if it['role'] in ('fine', 'qualifier', 'label') else Q['min_contrast_large']
        if c is not None and c < need: lowc.append((f, it['id'], c, need))
check('settled text inside the safe zone', not viol, f'{len(viol)} violations; first: {viol[:4]}' if viol else
      f'safe box x {S["x0"]}-{S["x1"]}, y {S["y0"]}-{S["y1"]}' + (f'; documented end-card exception: {Q["safe_exceptions"][R]}' if (Q.get('safe_exceptions') or {}).get(R) else ''))
check('minimum type sizes (phone scale)', not small,
      ('; '.join(f'{k}: {v:.0f}px' for k, v in list(small.items())[:6])) if small else
      ', '.join(f'{k} {v:.0f}px = {v * PT * 1.0:.1f}pt' for k, v in sorted(minpx.items())))
worstc = sorted(lowc, key=lambda x: x[2])[:5]
check('text contrast (WCAG, pixels under each run)', not lowc,
      f'{len(lowc)} low; worst {worstc}' if lowc else 'fine print, qualifiers and labels >= 4.5:1; large type >= 3:1')
cmins = {}
for f, m in meta.items():
    for it in m['items']:
        if it['settled'] and it.get('contrast') is not None: cmins[it['role']] = min(cmins.get(it['role'], 99), it['contrast'])
res[-1]['detail'] += ' | minimum by role: ' + ', '.join(f'{k} {v:.1f}' for k, v in sorted(cmins.items()))

DISC = next(e for e in TL['type']['elements'] if e['kind'] == 'disclaimer')['text']
bad = [f for f, m in meta.items() if ' '.join(i['text'] for i in sorted((i for i in m['items'] if i['id'].startswith('disclaimer:')),
       key=lambda i: int(i['id'].split(':')[1]))) != DISC or any(i['alpha'] < 0.99 for i in m['items'] if i['id'].startswith('disclaimer:'))]
check('exact disclaimer on every frame', not bad, f'missing/altered on {len(bad)} frames {bad[:5]}' if bad else f'"{DISC}"')

# price adjacency: wherever a price amount is readable, its "Starting at" and "Select multi-month plans" are too, right beside it
adj = []
for f, m in meta.items():
    items = {i['id']: i for i in m['items']}
    for pid, p in items.items():
        if not pid.endswith(':price:amount') or p['alpha'] < 0.3: continue
        grp = pid[:-len(':price:amount')]
        st = items.get(grp + ':starting'); qu = items.get(grp + ':qualifier') or items.get('end:qualifier' if grp.startswith('end') else '')
        if not st or not qu or st['alpha'] < p['alpha'] - 0.05 or qu['alpha'] < p['alpha'] - 0.05: adj.append((f, grp, 'qualifier missing')); continue
        gap_s = p['bbox'][1] - st['bbox'][3]; gap_q = qu['bbox'][1] - p['bbox'][3]
        if gap_s > 0.45 * (p['bbox'][3] - p['bbox'][1]) or gap_q > 0.6 * (p['bbox'][3] - p['bbox'][1]) + 40: adj.append((f, grp, f'gaps {gap_s:.0f}/{gap_q:.0f}'))
check('price always with "Starting at" + "Select multi-month plans" adjacent', not adj, f'{len(adj)} frames {adj[:4]}' if adj else 'checked on every frame a price is visible')
first = min((f for f, m in meta.items() for i in m['items'] if i['id'] == 'price_sema:price:amount' and i['settled']), default=None)
check(f'first price readable by f{Q["price_readable_by_frame"]} ({Q["price_readable_by_s"]} s)', first is not None and first <= Q['price_readable_by_frame'],
      f'$58/mo settled at f{first} ({first / Q["fps"]:.2f} s)' if first is not None else 'never settled')
endset = [f for f, m in meta.items() if f >= Q['endcard_complete_frame'] and any(i['id'] == 'end:logo' and i['settled'] for i in m['items'])
          and any(i['id'] == 'end:url' for i in m['items'])]
hold = len(endset)
check('end card complete hold >= 3 s', hold >= Q['endcard_hold_min_frames'], f'{hold} frames = {hold / Q["fps"]:.2f} s from f{min(endset) if endset else "-"}')

# clear glass (client 2026-12-21: "Vial isn't transparent"): on the decoded film, in every static vial shot, the clear
# glass above the label (between label top and shoulder) and below it (between label bottom and base) must show the
# background: median colour within 20 levels (max channel) of the ground beside the vial. Highlights/edge lines are
# allowed (median). Band positions are fractions of the on-screen vial height from its centre, measured on the render.
_GB = dict(above=(-0.19, -0.115), below=(0.41, 0.465)); _HW = 0.10; _R = 0.264   # r7 geometry: label rim -0.10 .. bottom band +0.40; base edge lines from +0.47
_card_f = next((e['f_in'] for e in TL['type']['elements'] if e['kind'] == 'sharedCard'), Q['frames'])
_cand = []
for f in range(1, _card_f - 1):
    vs = [v for v in meta[f]['vials'] if v['visible']]
    if not vs: continue
    ok = True
    for v in vs:
        pv = next(x for x in meta[f - 1]['vials'] if x['id'] == v['id']); nv = next(x for x in meta[f + 1]['vials'] if x['id'] == v['id'])
        if not (pv['visible'] and nv['visible']) or abs(pv['x'] - nv['x']) + abs(pv['y'] - nv['y']) > 2.0 or abs(pv['h'] - nv['h']) > 2.0: ok = False
        if abs(meta[f + 1]['cam']['sx'] - meta[f - 1]['cam']['sx']) + abs(meta[f + 1]['cam']['sy'] - meta[f - 1]['cam']['sy']) > 1: ok = False
    if ok: _cand.append(f)
_pick = _cand[::8]
_worst, _fails = (0, None), []
if _pick:
    _sel = '+'.join(f'eq(n\\,{f})' for f in _pick)
    _raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-vf', f"select='{_sel}'", '-vsync', '0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    _fr = np.frombuffer(_raw, np.uint8).reshape(-1, F['h'], F['w'], 3).astype(np.float32)
    for f, im in zip(_pick, _fr):
        vs = [v for v in meta[f]['vials'] if v['visible']]; cam = meta[f]['cam']
        for v in vs:
            cx = v['x'] - cam['sx']; cy = v['y'] - cam['y0'] - cam['sy']; h = v['h']
            side = 1 if (len(vs) > 1 and v['x'] == max(x['x'] for x in vs)) else -1      # pair: outer sides; hero: left (type is right)
            for nm, (a, b) in _GB.items():
                y0, y1 = int(cy + a * h), int(cy + b * h); x0, x1 = int(cx - _HW * h), int(cx + _HW * h)
                bx0 = int(cx + side * (_R * h + 0.03 * h)); bx1 = int(bx0 + side * 0.06 * h); bx0, bx1 = min(bx0, bx1), max(bx0, bx1)
                if y0 < 0 or y1 > F['h'] or bx0 < 0 or bx1 > F['w'] or y1 - y0 < 3: continue
                g = np.median(im[y0:y1, x0:x1].reshape(-1, 3), 0); bg = np.median(im[y0:y1, bx0:bx1].reshape(-1, 3), 0)
                d = float(np.abs(g - bg).max())
                if d > _worst[0]: _worst = (d, f'f{f} {v["id"]} {nm}: glass {g.round().astype(int).tolist()} vs ground {bg.round().astype(int).tolist()}')
                if d > 20: _fails.append(f'f{f} {v["id"]} {nm}')
check('clear glass shows the background (static vials)', bool(_pick) and not _fails,
      f'{len(_pick)} static frames sampled; worst {_worst[0]:.0f} levels ({_worst[1]})' + (f'; FAIL at {_fails[:6]}' if _fails else ''))

# ---------------------------------------------------------------- 4. timeline rules
shots_with = {vid: [s['id'] for s in TL['shots'] if any(TL['vials'][vid][f]['visible'] for f in range(s['f0'], s['f1'] + 1))] for vid in TL['vials']}
check('both vials shown more than once', all(len(v) >= 2 for v in shots_with.values()), json.dumps(shots_with))
texts = []
def walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ('text', 'big', 'small', 'name', 'eyebrow', 'starting', 'qualifier', 'cta', 'url', 'checks', 'unit', 'amount', 'line2', 'line3'): walk_txt(v)
            else: walk(v)
    elif isinstance(o, list):
        for v in o: walk(v)
def walk_txt(v):
    if isinstance(v, str): texts.append(v)
    elif isinstance(v, list):
        for x in v: walk_txt(x)
walk(TL['type']); walk(TL['vo']); walk(TL['vial_model'])
hits = []
for s in texts:
    low = s.lower().replace(DISC.lower(), '')
    for b in Q['banned']:
        if b in low: hits.append((b, s))
    if 'fda-approved' in low or 'fda approved' in low: hits.append(('FDA-approved outside the disclaimer', s))
check('banned copy absent (on-screen + VO + labels)', not hits, f'{hits}' if hits else f'{len(texts)} strings scanned')
fpb = TL['music']['frames_per_beat']
off = [s['id'] for s in TL['sfx'] if s['kind'] in ('impact', 'stamp') and min(s['f'] % fpb, fpb - s['f'] % fpb) > 0
       and abs((s['f'] % fpb) - fpb / 2) > 0.5]
check('hits on the 120 BPM grid (beat or 8th)', not off, f'off-grid: {off}' if off else f'{sum(s["kind"] in ("impact","stamp") for s in TL["sfx"])} hits checked')
bad_sfx = [s['id'] for s in TL['sfx'] if s['kind'] not in Q.get('allowed_sfx', [s['kind']])]
check('no chimes / bells / tonal SFX (client)', not bad_sfx, f'not allowed: {bad_sfx}' if bad_sfx else f'kinds used: {sorted({s["kind"] for s in TL["sfx"]})}')
low = []
for j in TL['plates']:
    mp = os.path.join(HERE, 'plates', j['id'], 'meta.json')
    m = json.load(open(mp)) if os.path.exists(mp) else None
    if not m or m.get('samples', 0) < 128 or 'vial.py' not in m.get('source', ''): low.append(j['id'])
check('every vial sprite is a full-quality Cycles render (lookdev vial.py, >= 128 spp)', not low, f'below standard / missing: {low}' if low else f'{len(TL["plates"])} jobs, {sum(len(j["renders"]) for j in TL["plates"])} renders at >= 128 spp')
dp = os.path.join(D, 'determinism.json')
if os.path.exists(dp):
    dj = json.load(open(dp)); check('determinism (same frame twice -> identical hash)', dj['ok'], json.dumps(dj['hashes']))
else:
    check('determinism (same frame twice -> identical hash)', False, 'not run: node pricedrop/render.mjs --ratio %s --determinism' % R, warn=True)

# ---------------------------------------------------------------- report
fails = [r for r in res if r['status'] == 'FAIL']
json.dump(res, open(os.path.join(HERE, 'out', VO, f'qa_{VO}_{R}.json'), 'w'), indent=1)
md = [f'# QA: Video 2 animatic {VO} {R}', '', f'{len(res) - len(fails)}/{len(res)} checks pass.', '', '| check | status | detail |', '|---|---|---|']
md += [f'| {r["check"]} | {r["status"]} | {r["detail"].replace("|", "/")} |' for r in res]
open(os.path.join(HERE, 'out', VO, f'qa_{VO}_{R}.md'), 'w').write('\n'.join(md) + '\n')
for r in res: print(f'{r["status"]:4}  {r["check"]}: {r["detail"][:180]}')
sys.exit(1 if fails else 0)
