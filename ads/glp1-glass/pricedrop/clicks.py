#!/usr/bin/env python3
"""Temp timing track for the animatic (not music): a click on every beat of the 120 BPM grid (accented on bar downbeats,
muted during the silent beat before the end card), plus a distinct marker sound for every SFX cue in timeline.json, so timing can
be judged by ear. 48 kHz stereo WAV, exactly frames/fps long.   python3 pricedrop/clicks.py [gia4|talia1] -> pricedrop/out/<vo>/clicks.wav"""
import json, os, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
import sys
VO = sys.argv[1] if len(sys.argv) > 1 else 'gia4'
TL = json.load(open(os.path.join(HERE, f'timeline_{VO}.json')))
SR, FPS = 48000, TL['fps']
n = round(TL['frames'] / FPS * SR)
buf = np.zeros(n)
t = lambda d: np.arange(int(d * SR)) / SR

def add(f, x, gain_db):
    i = round(f / FPS * SR); x = x[: max(0, n - i)]
    buf[i:i + len(x)] += x * 10 ** (gain_db / 20)

def tone(freq, dur, decay, length=None):
    s = t(dur); x = np.sin(2 * np.pi * freq * s) * np.exp(-s / decay)
    return x if length is None else np.pad(x, (0, max(0, int(length * SR) - len(x))))[: int(length * SR)]

def noise_sweep(dur, rising):           # whoosh/riser stand-in: filtered noise with an amplitude swell
    rng = np.random.default_rng(7); s = t(dur); x = rng.standard_normal(len(s))
    k = np.exp(-np.linspace(0, 6, 64)); x = np.convolve(x, k / k.sum(), 'same')
    env = (s / dur) ** 2 if rising else np.sin(np.pi * s / dur) ** 2
    return x * env * 3

def lowpass(x, k):
    w = np.exp(-np.linspace(0, 5, k)); return np.convolve(x, w / w.sum(), 'same')
def burst(dur, decay, k, seed):          # unpitched noise burst (paper / felt); k = smoothing (bigger = darker)
    rng = np.random.default_rng(seed); s = t(dur); return lowpass(rng.standard_normal(len(s)), k) * np.exp(-s / decay) * 2.5
def mix(*xs):                            # sum signals of different lengths
    n = max(len(x) for x in xs); return sum(np.pad(x, (0, n - len(x))) for x in xs)
def thump(dur, decay):                   # soft impact: a sub thump with a falling pitch, no ring
    s = t(dur); f = 90 * np.exp(-s / 0.06) + 38; return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-s / decay)
MARK = {   # no chimes, bells or glassy tings: unpitched markers only
    'impact': lambda d: mix(thump(0.35, 0.09), 0.3 * burst(0.05, 0.012, 24, 3)),
    'paper': lambda d: burst(max(d, 0.06), max(d, 0.06) / 3, 3, 5),
    'stamp': lambda d: mix(thump(0.2, 0.05), 0.8 * burst(0.08, 0.02, 6, 9)),
    'whoosh': lambda d: noise_sweep(max(d, 0.25), False), 'riser': lambda d: 0.6 * noise_sweep(d, True),
}
for s in TL['sfx']:
    d = (s.get('f_end', s['f']) - s['f']) / FPS
    x = MARK[s['kind']](d)
    start = s['f'] - (len(x) / SR * FPS if s['sync'] == 'end' else len(x) / SR * FPS / 2 if s['sync'] == 'peak' else 0)
    add(max(0, start), x, s['gain_db'] + 4)

fpb, fpbar = TL['music']['frames_per_beat'], TL['music']['frames_per_bar']
silent = [(m['f'], m['f'] + fpb) for m in TL['music']['events'] if m['kind'] == 'silence']
for f in range(0, TL['frames'], fpb):
    if any(a <= f < b for a, b in silent): continue
    add(f, burst(0.02, 0.006, 2, 1 + f), -12 if f % fpbar == 0 else -19)   # unpitched beat tick (downbeats louder)

buf = buf / max(1e-9, np.abs(buf).max()) * 0.7
pcm = (np.repeat(buf[:, None], 2, 1) * 32767).astype('<i2')
os.makedirs(os.path.join(HERE, 'out', VO), exist_ok=True)
with wave.open(os.path.join(HERE, 'out', VO, 'clicks.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print(f'wrote pricedrop/out/{VO}/clicks.wav', n / SR, 's')
