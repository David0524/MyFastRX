"""Signal processing for stems and buses. Arrays are float32 stereo (2, N) at engine SR.
EQ/dynamics from pedalboard (biquads, compressor), steep filters from scipy, Dragonfly reverbs (VST3), and numpy
for things that need to be exact: sidechain gain curves, VO-keyed multiband ducking, M/S width, mono-lows,
saturation, and a 4x-oversampled look-ahead true-peak limiter."""
import os, functools
import numpy as np, pedalboard as pb
from scipy.signal import butter, sosfilt, sosfiltfilt, resample_poly
from scipy.ndimage import minimum_filter1d
from . import SR, TOOLS

DRAGONFLY = os.path.join(TOOLS, 'dragonfly', 'usr', 'lib', 'vst3')

def st(x):
    x = np.asarray(x, np.float32)
    if x.ndim == 1: return np.vstack([x, x])
    return np.vstack([x[0], x[0]]) if x.shape[0] == 1 else x

def db(g): return 10 ** (g / 20.0)

def pad_to(x, n):
    return x[:, :n] if x.shape[1] >= n else np.pad(x, ((0, 0), (0, n - x.shape[1])))

# ---------- filters / EQ ----------
def hpf(x, f, order=4):
    return sosfilt(butter(order, f, 'highpass', fs=SR, output='sos'), x, axis=-1).astype(np.float32)

def lpf(x, f, order=4):
    return sosfilt(butter(order, f, 'lowpass', fs=SR, output='sos'), x, axis=-1).astype(np.float32)

def bpf(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], 'bandpass', fs=SR, output='sos'), x, axis=-1).astype(np.float32)

def eq(x, bands):
    """bands: list of ('peak', f, gain_db, q) | ('low_shelf', f, gain_db, q) | ('high_shelf', f, gain_db, q)."""
    chain = []
    for kind, f, g, q in bands:
        if kind == 'peak': chain.append(pb.PeakFilter(cutoff_frequency_hz=f, gain_db=g, q=q))
        elif kind == 'low_shelf': chain.append(pb.LowShelfFilter(cutoff_frequency_hz=f, gain_db=g, q=q))
        elif kind == 'high_shelf': chain.append(pb.HighShelfFilter(cutoff_frequency_hz=f, gain_db=g, q=q))
    return pb.Pedalboard(chain)(x, SR) if chain else x

def lr4_split(x, f):
    """Linkwitz-Riley 4th-order crossover: returns (low, high), which sum flat in magnitude."""
    sl = butter(2, f, 'lowpass', fs=SR, output='sos'); sh = butter(2, f, 'highpass', fs=SR, output='sos')
    lo = sosfilt(sl, sosfilt(sl, x, axis=-1), axis=-1); hi = sosfilt(sh, sosfilt(sh, x, axis=-1), axis=-1)
    return lo.astype(np.float32), (-hi).astype(np.float32) if False else hi.astype(np.float32)

def filter_sweep(x, f_start, f_end, kind='lowpass', curve=2.0, steps=64):
    """Time-varying 2-pole filter sweep (riser/opening filter), processed in short overlapping blocks."""
    n = x.shape[1]; out = np.zeros_like(x); hop = max(256, n // steps)
    win = np.hanning(2 * hop).astype(np.float32)
    for i in range(0, n, hop):
        a = max(0, i - hop); b = min(n, i + hop)
        frac = (i / max(1, n - 1)) ** curve
        f = f_start * (f_end / f_start) ** frac
        sos = butter(2, min(f, SR * 0.45), kind, fs=SR, output='sos')
        seg = sosfiltfilt(sos, x[:, a:b], axis=-1)
        w = win[(hop - (i - a)):(hop - (i - a)) + (b - a)]
        out[:, a:b] += seg * w
    return out.astype(np.float32)

# ---------- dynamics / colour ----------
def comp(x, thresh=-18, ratio=3, attack_ms=10, release_ms=120, makeup_db=0.0):
    y = pb.Pedalboard([pb.Compressor(threshold_db=thresh, ratio=ratio, attack_ms=attack_ms, release_ms=release_ms)])(x, SR)
    return y * db(makeup_db)

def saturate(x, drive_db=6.0, mix=1.0, asym=0.0):
    """tanh soft clipper with level compensation; asym adds even harmonics (tape/tube-ish)."""
    g = db(drive_db)
    y = np.tanh(g * x + asym) - np.tanh(asym)
    y /= np.tanh(g) if g > 1 else 1.0
    return ((1 - mix) * x + mix * y).astype(np.float32)

def parallel_sat_bass(x, f_lo=90, f_hi=1200, drive_db=14, mix_db=-8):
    """Phone translation: band-limited heavy saturation blended under the clean bass, so 200-600 Hz harmonics
    imply the fundamental on small speakers (missing-fundamental effect)."""
    band = lpf(hpf(x, f_lo, 2), f_hi, 2)
    sat = saturate(band, drive_db, 1.0, asym=0.15)
    sat = hpf(sat, 160, 2); sat = lpf(sat, 3500, 2)
    return x + sat * db(mix_db)

def transient(x, attack_db=4.0, sustain_db=0.0, fast_ms=1.0, slow_ms=25.0):
    """Transient designer: difference of fast/slow envelopes drives a gain boost on attacks."""
    m = np.abs(x).max(0)
    def follow(sig, ms):
        a = np.exp(-1.0 / (SR * ms / 1000)); e = np.empty_like(sig); acc = 0.0
        # vectorised one-pole via lfilter
        from scipy.signal import lfilter
        return lfilter([1 - a], [1, -a], sig)
    fe, se = follow(m, fast_ms), follow(m, slow_ms)
    att = np.clip((fe - se) / (fe + 1e-9), 0, 1)
    g = db(attack_db * att + sustain_db * (1 - att))
    return (x * g).astype(np.float32)

# ---------- space ----------
@functools.lru_cache(None)
def _dragonfly(kind):
    return pb.load_plugin(os.path.join(DRAGONFLY, f'Dragonfly{kind}Reverb.vst3'))

def reverb(x, kind='Plate', tail=3.0, **params):
    """Dragonfly Hall/Plate/Room as a 100% wet send return. params are Dragonfly parameter names, e.g.
    Plate: decay_s, predelay_ms, low_cut_hz, high_cut_hz, width, algorithm; Hall: size_m, decay_s, diffuse ..."""
    p = _dragonfly(kind)
    for k in list(p.parameters.keys()):
        if k in ('dry_level',): setattr(p, k, 0.0)
        if k in ('wet_level',): setattr(p, k, 100.0)
        if k == 'late_level': setattr(p, k, 100.0)
        if k == 'early_level' and kind == 'Hall': setattr(p, k, 30.0)
    for k, v in params.items(): setattr(p, k, v)
    p.reset()
    y = p(np.pad(x, ((0, 0), (0, int(tail * SR)))), SR)
    return y[:, :x.shape[1]].astype(np.float32)

def delay(x, time_s, feedback=0.3, mix=1.0, lp=6000, hp=300, pingpong=True):
    """Tempo delay return (100% wet by default), filtered repeats; ping-pong alternates L/R."""
    n = x.shape[1]; d = int(time_s * SR); out = np.zeros_like(x)
    tap = hpf(lpf(x, lp, 2), hp, 2); g = 1.0; k = 1
    while g > 0.02 and k * d < n:
        src = tap if not pingpong else (np.vstack([tap[1], tap[0]]) if k % 2 else tap)
        out[:, k * d:] += g * src[:, :n - k * d] * (1 if k == 1 else 1)
        tap = lpf(tap, lp * 0.85, 1); g *= feedback; k += 1
    return out * mix

# ---------- stereo ----------
def width(x, w=1.0):
    m = (x[0] + x[1]) / 2; s = (x[0] - x[1]) / 2 * w
    return np.vstack([m + s, m - s]).astype(np.float32)

def mono_below(x, f=120):
    lo, hi = lr4_split(x, f)
    m = lo.mean(0, keepdims=True)
    return (np.vstack([m, m]) + hi).astype(np.float32)

def pan(x, p):
    """Constant-power balance for stereo sources (-1..1)."""
    a = (p + 1) * np.pi / 4
    return np.vstack([x[0] * np.cos(a), x[1] * np.sin(a)]).astype(np.float32) * np.sqrt(2)

def haas(x, ms=12, side='R'):
    d = int(ms * SR / 1000); y = x.copy(); i = 1 if side == 'R' else 0
    y[i] = np.concatenate([np.zeros(d, np.float32), x[i, :-d]]); return y

# ---------- sidechain ----------
def pump_curve(n, hit_times, depth_db=6.0, attack_ms=4, hold_ms=10, release_ms=180, shape=2.2):
    """Gain curve (N,) dipping at each hit time (kick-style sidechain, exact and click-free)."""
    g = np.zeros(n, np.float32)
    t = np.arange(int((attack_ms + hold_ms + release_ms) / 1000 * SR)) / SR * 1000
    dip = np.where(t < attack_ms, t / attack_ms, np.where(t < attack_ms + hold_ms, 1.0,
                   np.clip(1 - ((t - attack_ms - hold_ms) / release_ms), 0, 1) ** shape)).astype(np.float32)
    for h in hit_times:
        i = int(h * SR); j = min(n, i + len(dip))
        if i < n: g[i:j] = np.maximum(g[i:j], dip[:j - i])
    return db(-depth_db * g).astype(np.float32)

def envelope(key, attack_ms=20, release_ms=300):
    """Peak-ish envelope follower of a key signal (mono abs, asymmetric smoothing)."""
    k = np.abs(st(key)).max(0).astype(np.float64)
    from scipy.signal import lfilter
    ka = np.exp(-1 / (SR * attack_ms / 1000)); kr = np.exp(-1 / (SR * release_ms / 1000))
    # two-stage: fast attack smoothing, then release via running max decay (vectorised approximation)
    a = lfilter([1 - ka], [1, -ka], k)
    out = np.empty_like(a); acc = 0.0
    step = 64
    for i in range(0, len(a), step):
        blk = a[i:i + step].max()
        acc = blk if blk > acc else acc * (kr ** step) + blk * (1 - kr ** step)
        out[i:i + step] = acc
    return out

def duck_from_key(x, key, depth_db=10.0, thresh_db=-40.0, knee_db=10.0, attack_ms=40, release_ms=350,
                  mid_extra_db=4.0, mid_band=(1000, 4000), lookahead_ms=60, hold_ms=180, detect_ms=10):
    """VO-keyed ducking done the broadcast way: speech is detected from a fast envelope of the key, looked ahead
    (the duck starts before the first syllable), held through short pauses (no bobbing between words), and the
    resulting gain curve is smoothed in the gain domain with separate attack/release (no slams, no pumping).
    Broadband reduction plus extra reduction in the speech-presence band (Linkwitz-Riley split)."""
    from scipy.ndimage import maximum_filter1d
    e = envelope(key, detect_ms, 60)
    lvl = 20 * np.log10(e + 1e-9)
    act = np.clip((lvl - thresh_db) / knee_db, 0, 1)
    la = int(lookahead_ms / 1000 * SR)
    if la: act = np.concatenate([act[la:], np.zeros(la)])                     # look ahead
    h = int(hold_ms / 1000 * SR)
    if h: act = maximum_filter1d(act, size=h, origin=(h - 1) // 2)            # window [i-h+1, i]: hold after speech stops
    # gain-domain smoothing: fast-ish down (attack), slow up (release), processed in 16-sample blocks
    blk = 16; n = len(act); nb = (n + blk - 1) // blk
    a_blk = np.pad(act, (0, nb * blk - n)).reshape(nb, blk).max(1)
    ka = np.exp(-blk / (SR * attack_ms / 1000)); kr = np.exp(-blk / (SR * release_ms / 1000))
    sm = np.empty(nb); acc = 0.0
    for i in range(nb):
        v = a_blk[i]; k = ka if v > acc else kr
        acc = v + (acc - v) * k; sm[i] = acc
    amt = np.interp(np.arange(n), np.arange(nb) * blk + blk / 2, sm)
    amt = 0.5 - 0.5 * np.cos(np.pi * np.clip(amt, 0, 1))                       # S-curve: gentle at both ends
    g_bb = db(-depth_db * amt).astype(np.float32)
    lo, rest = lr4_split(x, mid_band[0]); mid, hi = lr4_split(rest, mid_band[1])
    g_mid = db(-mid_extra_db * amt).astype(np.float32)
    return ((lo + mid * g_mid + hi) * g_bb).astype(np.float32), amt

def automation(n, points, curve='lin'):
    """Piecewise automation (N,) from [(t_s, value), ...]."""
    ts = np.array([p[0] for p in points]) * SR; vs = np.array([p[1] for p in points], np.float64)
    return np.interp(np.arange(n), ts, vs).astype(np.float32)

# ---------- master ----------
def true_peak_db(x, os_=4):
    y = resample_poly(x, os_, 1, axis=-1)
    return 20 * np.log10(np.abs(y).max() + 1e-12)

def limiter(x, ceiling_db=-1.0, lookahead_ms=1.5, release_ms=80, os_=4):
    """Look-ahead brickwall on 4x-oversampled peaks (true-peak aware), smooth release, no added latency."""
    c = db(ceiling_db)
    up = resample_poly(x, os_, 1, axis=-1)
    pk = np.abs(up).max(0).reshape(-1, os_).max(1) if up.shape[1] % os_ == 0 else np.abs(up).max(0)[:x.shape[1] * os_].reshape(-1, os_).max(1)
    pk = pk[:x.shape[1]]
    need = np.minimum(1.0, c / np.maximum(pk, 1e-9))
    la = max(1, int(lookahead_ms / 1000 * SR))
    g = minimum_filter1d(need, size=2 * la + 1, mode='nearest')     # attack starts la samples early
    # smooth: instant-ish attack (already anticipated), exponential release
    from scipy.signal import lfilter
    r = np.exp(-1 / (SR * release_ms / 1000))
    out = np.empty_like(g); acc = 1.0
    gs = g
    # vectorised release: process in blocks for speed
    for i in range(len(gs)):
        v = gs[i]
        acc = v if v < acc else acc * r + v * (1 - r)
        out[i] = acc
    sm = lfilter([0.5, 0.5], [1], out)       # tiny smoothing
    sm = np.minimum(sm, g)
    return (x * sm[None, :]).astype(np.float32)

def soft_clip(x, ceiling_db=-0.5, knee=0.6):
    c = db(ceiling_db); a = np.abs(x) / c
    y = np.where(a < knee, a, knee + (1 - knee) * np.tanh((a - knee) / (1 - knee)))
    return (np.sign(x) * y * c).astype(np.float32)

def section(x, t0, t1, fn, xfade=0.01):
    """Apply fn only between t0 and t1 seconds (short crossfades at both edges)."""
    n = x.shape[1]; i0, i1 = int(t0 * SR), min(n, int(t1 * SR)); f = int(xfade * SR)
    a, b = max(0, i0 - f), min(n, i1 + f)
    seg = st(fn(x[:, a:b].copy()))[:, :b - a]
    w = np.ones(b - a, np.float32)
    w[:i0 - a] = np.linspace(0, 1, i0 - a) if i0 > a else w[:0]
    if b > i1: w[-(b - i1):] = np.linspace(1, 0, b - i1)
    y = x.copy(); y[:, a:b] = x[:, a:b] * (1 - w) + seg * w
    return y

def build_sweep(x, t0, t1, f_start=150, f_end=1200, kind='highpass'):
    """Build-up: high-pass rises over [t0, t1] (thins the mix before the drop/button)."""
    return section(x, t0, t1, lambda s: filter_sweep(s, f_start, f_end, kind, curve=1.6))

def mute(x, t0, t1, fade=0.004):
    """Hard gap (e.g. the one-beat silence before the button), short fades to avoid clicks."""
    n = x.shape[1]; i0, i1 = int(t0 * SR), min(n, int(t1 * SR)); f = int(fade * SR)
    g = np.ones(n, np.float32); g[i0:i1] = 0
    g[max(0, i0 - f):i0] = np.linspace(1, 0, i0 - max(0, i0 - f)); g[i1:i1 + f] = np.linspace(0, 1, len(g[i1:i1 + f]))
    return x * g[None, :]

def tremolo(x, beat_s, per_beat=2, depth=0.6, phase=0.0, shape=3.0, t0=0.0, t1=None):
    """Tempo-synced volume chop (future-bass wobble): gain dips `per_beat` times per beat between t0 and t1."""
    n = x.shape[1]; t = np.arange(n) / SR
    ph = ((t - t0) / beat_s * per_beat + phase) % 1.0
    g = 1 - depth * (ph ** (1 / shape))          # fast recover, slow dip-in = pumping chop
    g = np.where((t >= t0) & (t < (t1 if t1 is not None else 1e9)), g, 1.0)
    return (x * g[None, :]).astype(np.float32)
