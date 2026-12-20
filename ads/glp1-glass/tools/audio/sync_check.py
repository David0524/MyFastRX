"""Measure where hits land vs their sync times: onset = steepest rise of the 2 ms energy envelope within
+-120 ms of each sync time, per stem. Reports error in frames (30 fps); tolerance +-1 frame."""
import sys, os, json, glob
import numpy as np, soundfile as sf
def peak_near(x, t, sr=48000, win=0.07):
    m = x.mean(1) if x.ndim > 1 else x
    e = np.sqrt(np.convolve(m ** 2, np.ones(96) / 96, 'same'))
    a, b = max(0, int((t - win) * sr)), int((t + win) * sr)
    return (a + int(np.argmax(e[a:b]))) / sr

def onset_near(x, t, sr=48000, win=0.12):
    m = x.mean(1) if x.ndim > 1 else x
    e = np.sqrt(np.convolve(m ** 2, np.ones(96) / 96, 'same')) + 1e-9
    a, b = max(0, int((t - win) * sr)), int((t + win) * sr)
    d = np.diff(20 * np.log10(e[a:b:48]))           # 1 ms steps
    return (a + 48 * int(np.argmax(d))) / sr if len(d) else None
base = sys.argv[1]; meta = json.load(open(base + '_meta.json')); S = meta['sync_s']; fps = meta.get('fps', 30)
times = [('impact', S['impact']), ('price1', S['price1']), ('price2', S['price2'])] + \
        [(f'benefit{i+1}', t) for i, t in enumerate(S['benefits'])] + [('button', S['button'])]
stems = {k: sf.read(f'{base}_stems/{k}.wav')[0] for k in ('sfx', 'music', 'drums') if os.path.exists(f'{base}_stems/{k}.wav')}
bad = 0
for name, t in times:
    row = []
    for k, x in stems.items():
        o = onset_near(x, t)
        if o is None: continue
        err = (o - t) * fps; pk = (peak_near(x, t) - t) * fps
        if k == 'sfx': bad += min(abs(err), abs(pk)) > 1.0
        row.append(f'{k} onset {err:+.2f}f peak {pk:+.2f}f')
    print(f'{name:9s} {t:6.2f}s  ' + '  '.join(row))
print('SFX hits with neither onset nor peak within +-1 frame:', bad, '(whooshes peak on the cut and start earlier by design)')
