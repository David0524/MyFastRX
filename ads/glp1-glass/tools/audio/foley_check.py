"""Per-cue check of the V2 SFX stem against the timeline: timing error (frames) and level vs the music (dB)."""
import json, sys, numpy as np, soundfile as sf
sys.argv, args = ['x'], sys.argv[1:]
exec(open('sync_check.py').read().split('base = sys.argv')[0])
tag, tl = args
t = json.load(open(f'../../pricedrop/timeline_{tl}.json'))
x, _ = sf.read(f'../../audio/_renders/v2_final_{tag}_bed_stems/sfx.wav'); mu, _ = sf.read(f'../../audio/_renders/v2_final_{tag}_bed_stems/music.wav')
def lv(y, a, b): s = y[max(0, int(a * 48000)):int(b * 48000)]; return 20 * np.log10(np.sqrt(np.mean(s ** 2)) + 1e-9) if len(s) else -99
rows = []
for c in t['sfx']:
    tt = (c['f_end'] if c['sync'] == 'end' and 'f_end' in c else c['f']) / 30
    if c['sync'] == 'end':
        e = np.sqrt(np.convolve(x.mean(1) ** 2, np.ones(96) / 96, 'same')); i = int(tt * 48000); w = int(0.25 * 48000)
        err = ((np.argmax(e[i - w:i + 2400]) - w) / 48000) * 30
    elif c['sync'] == 'peak': err = (peak_near(x, tt, win=0.06) - tt) * 30
    else: err = (onset_near(x, tt, win=0.06) - tt) * 30
    rows.append((c['id'], round(float(err), 2), round(lv(x, tt - 0.03, tt + 0.12) - lv(mu, tt - 0.03, tt + 0.12), 1)))
for r in rows: print(f'{r[0]:13s} err {r[1]:+5.2f} f   sfx-vs-music {r[2]:+5.1f} dB')
