"""Metric audition of Surge patches: chord + single note; prints level, attack, decay, brightness, width, pitch."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from engine.surge import Surge
from engine.analysis import f0_yin, midi_of
from engine import SR
def metrics(name, note=60, chord=(60, 64, 67, 71), hold=1.0):
    s = Surge(name)
    a = s.render([(0, hold, note, 100)], hold, tail=1.5)
    m = a.mean(0); env = np.sqrt(np.convolve(m ** 2, np.ones(480) / 480, 'same')); pk = env.max() + 1e-9
    att = np.argmax(env > 0.9 * pk) / SR * 1000
    after = env[int(0.5 * SR)] / pk; rel = env[int((hold + 0.5) * SR)] / pk
    X = np.abs(np.fft.rfft(m[: int(hold * SR)])); f = np.fft.rfftfreq(int(hold * SR), 1 / SR)
    cent = (X * f).sum() / X.sum()
    side = (a[0] - a[1]) / 2; w = np.sqrt((side ** 2).mean() / ((m ** 2).mean() + 1e-12))
    try: p = midi_of(f0_yin(m[int(0.05 * SR):int(0.25 * SR)])) - note
    except Exception: p = float('nan')
    c = s.render([(0, hold, n, 100) for n in chord], hold, tail=1.5)
    return dict(peak=20 * np.log10(np.abs(a).max() + 1e-9), chord_peak=20 * np.log10(np.abs(c).max() + 1e-9), attack_ms=att,
                sus_0_5s=20 * np.log10(after + 1e-9), tail_0_5s=20 * np.log10(rel + 1e-9), centroid=cent, width=w, pitch_off=p)
for name in sys.argv[1:]:
    try:
        r = metrics(name)
        print(f"{name:34s} " + ' '.join(f'{k}={v:7.1f}' if k not in ('width', 'pitch_off') else f'{k}={v:5.2f}' for k, v in r.items()))
    except Exception as e: print(name, 'ERR', e)
