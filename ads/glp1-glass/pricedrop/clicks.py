#!/usr/bin/env python3
"""Temp timing track for the animatic (not music): a click on every beat of the 120 BPM grid (accented on bar downbeats,
muted during the silent beat f345-359), plus a distinct marker sound for every SFX cue in timeline.json, so timing can
be judged by ear. 48 kHz stereo WAV, exactly frames/fps long.   python3 pricedrop/clicks.py -> pricedrop/out/clicks.wav"""
import json, os, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TL = json.load(open(os.path.join(HERE, 'timeline.json')))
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

MARK = {
    'impact': lambda d: tone(55, 0.35, 0.12) + 0.4 * tone(110, 0.1, 0.03, 0.35),
    'pop': lambda d: tone(1400, 0.05, 0.012), 'tick': lambda d: tone(2400, 0.03, 0.008),
    'glass': lambda d: tone(3136, 0.5, 0.15) + 0.5 * tone(4699, 0.4, 0.08, 0.5),
    'whoosh': lambda d: noise_sweep(0.25, False), 'swipe': lambda d: noise_sweep(max(d, 0.12), True),
    'fall': lambda d: np.sin(2 * np.pi * np.cumsum(np.linspace(1800, 500, int(d * SR))) / SR) * 0.3,
    'riser': lambda d: noise_sweep(d, True), 'shimmer': lambda d: 0.25 * tone(2093, d, d / 2) * np.sin(np.pi * t(d) / d),
    'liquid': lambda d: 0.2 * noise_sweep(d, False), 'sting': lambda d: tone(523, 0.6, 0.3) + tone(784, 0.6, 0.3) + tone(1047, 0.6, 0.25),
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
    add(f, tone(1760 if f % fpbar == 0 else 1100, 0.03, 0.01), -14 if f % fpbar == 0 else -20)

buf = buf / max(1e-9, np.abs(buf).max()) * 0.7
pcm = (np.repeat(buf[:, None], 2, 1) * 32767).astype('<i2')
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
with wave.open(os.path.join(HERE, 'out', 'clicks.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('wrote pricedrop/out/clicks.wav', n / SR, 's')
