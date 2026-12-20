"""Measure each pitched SFZ program's sounding pitch vs MIDI key (YIN) -> transpose to write at sounding pitch."""
import sys, os, time, json; sys.path.insert(0, os.path.dirname(__file__))
from engine.sfz import SFZ, notes_in
from engine.analysis import f0_yin, midi_of
from engine import LIBS
import numpy as np
progs = sys.argv[1:]
res = {}
for p in progs:
    t = time.time()
    try: s = SFZ(os.path.join(LIBS, p))
    except Exception as e: print(p, 'ERR', e); continue
    keys = sorted(notes_in(s)); lo, hi = keys[0], keys[-1]
    meas = []
    for k in np.linspace(lo + 3, hi - 3, 4).astype(int):
        a = s.render([(0, 1.0, int(k), 100)], 1.0, tail=0)
        a = a.mean(0); i0 = int(np.argmax(np.abs(a) > 0.05 * np.abs(a).max()))
        seg = a[i0 + 4800:i0 + 4800 + 9600]
        if len(seg) < 4000: continue
        f = f0_yin(seg); meas.append(round(midi_of(f) - k, 2))
    off = float(np.median(meas)) if meas else None
    res[p] = {'keys': [lo, hi], 'regions': len(s.regions), 'sound_minus_key': meas, 'transpose': -round(off / 12) * 12 if off is not None else 0}
    print(p, res[p], f'{time.time() - t:.1f}s')
