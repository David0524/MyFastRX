"""SFX: Wyzowl SFX Kit (CC0, each sound has a measured sync point) + designed layers built from real recorded
drum-kit samples (reverse crash, tom/kick bodies) and key-tuned synthetic subs. Layering anatomy per hit:
sub (weight) + body (punch) + transient (definition) + tail (space). Each returns (audio (2,N), sync_s)."""
import os, json, functools
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from . import SR, LIBS, fx

WZ = os.path.join(LIBS, 'wyzowl-sfx')

@functools.lru_cache(None)
def _catalog():
    return {s['id']: s for s in json.load(open(os.path.join(WZ, 'sounds.json')))['sounds']}

def wz(sid, rate=1.0):
    """Wyzowl sound by id -> (audio, sync_s). rate>1 plays faster/higher (times scale by 1/rate)."""
    s = _catalog()[sid]
    x, sr = sf.read(os.path.join(WZ, s['file']), dtype='float32', always_2d=True); x = x.T
    if sr != SR: x = resample_poly(x, SR, sr, axis=1).astype(np.float32)
    if rate != 1.0:
        from fractions import Fraction
        fr = Fraction(rate).limit_denominator(200); x = resample_poly(x, fr.denominator, fr.numerator, axis=1).astype(np.float32)
    return fx.st(x), s['sync']['at'] / rate

def wz_info(sid): return _catalog()[sid]

def hz(m): return 440.0 * 2 ** ((m - 69) / 12)

def sub_drop(midi_from=40, midi_to=26, dur=0.7, drive_db=4):
    """Tuned sine sub drop with a 2nd harmonic for phones; sync at 0 (the hit)."""
    n = int(dur * SR); t = np.arange(n) / SR
    f = hz(midi_to) + (hz(midi_from) - hz(midi_to)) * np.exp(-t / (dur * 0.18))
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.minimum(1, t / 0.002) * np.exp(-t / (dur * 0.42))
    y = (np.sin(ph) + 0.18 * np.sin(2 * ph)) * env
    y = fx.saturate(y[None, :].astype(np.float32), drive_db)[0]
    return fx.st(y * 0.9), 0.0

def noise_riser(dur=2.0, f0=300, f1=9000, curve=2.2):
    """Filtered noise riser ending exactly at `dur` (sync = end)."""
    rng = np.random.default_rng(7); n = int(dur * SR)
    x = rng.standard_normal((2, n)).astype(np.float32) * 0.3
    y = fx.filter_sweep(x, f0, f1, 'lowpass', curve=curve)
    y = fx.hpf(y, 150, 2)
    env = (np.arange(n) / n) ** 2.2
    y = y * env[None, :]; y /= np.abs(y).max() + 1e-9
    return fx.width(y * 0.7, 1.3), dur

@functools.lru_cache(None)
def _kit():
    from .sfz import SFZ
    return SFZ(os.path.join(LIBS, 'unruly-drums', 'Programs', '01-kit-sticks.sfz'), seed=3)

def kit_hit(key, vel=120, dur=3.0):
    return _kit().render([(0, 0.2, key, vel)], 0.5, tail=dur)

def reverse_crash(length=1.2, key=49):
    """A real crash cymbal (Unruly Drums, CC0) reversed, so it swells into the hit; sync = end."""
    x = kit_hit(key, 125, 4.0)
    a = np.abs(x).max(0); end = np.nonzero(a > 1e-3)[0][-1]
    x = x[:, :end]; x = x[:, ::-1].copy()
    n = int(length * SR); x = x[:, -n:] if x.shape[1] >= n else np.pad(x, ((0, 0), (n - x.shape[1], 0)))
    x *= np.linspace(0, 1, x.shape[1])[None, :] ** 0.5
    x = fx.hpf(x, 400, 2)
    return x.astype(np.float32), x.shape[1] / SR

def impact(key_midi=38, weight=1.0, with_crash=True, sub=True, wz_layer=True):
    """Layered impact on the downbeat: sub drop tuned to the key + real kick/floor-tom body + Wyzowl transient
    + crash tail. Returns (audio, sync=0 relative to hit, after alignment of each layer's own sync)."""
    layers = []
    if sub:
        s, _ = sub_drop(key_midi + 12, key_midi - 2 if key_midi > 30 else key_midi, 0.9); layers.append((s * 0.8 * weight, 0.0))
    body = kit_hit(36, 127, 1.5) * 0.9 + kit_hit(41, 120, 1.5) * 0.5; layers.append((body, 0.0))
    if wz_layer:
        tr, ts = wz('impact-deep-hard'); layers.append((tr * 0.9, ts))
    if with_crash:
        c = kit_hit(49, 120, 4.0); layers.append((fx.hpf(c, 300, 2) * 0.55, 0.0))
    pre = max(s_ for _, s_ in layers)
    n = max(int((pre - s_) * SR) + a.shape[1] for a, s_ in layers)
    out = np.zeros((2, n), np.float32)
    for a, s_ in layers:
        i = int((pre - s_) * SR); out[:, i:i + a.shape[1]] += a
    return out, pre

def place(stack):
    """Combine [(audio, sync_s, gain_db)] aligned on their sync points -> (audio, sync_s)."""
    pre = max(s for _, s, _ in stack)
    n = max(int((pre - s) * SR) + a.shape[1] for a, s, _ in stack)
    out = np.zeros((2, n), np.float32)
    for a, s, g in stack:
        i = int((pre - s) * SR); out[:, i:i + a.shape[1]] += fx.st(a) * fx.db(g)
    return out, pre
