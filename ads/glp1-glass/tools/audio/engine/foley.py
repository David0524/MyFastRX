"""Recorded CC0 foley for Video 2 (replaces the code-synthesised Wyzowl SFX at the client's request).
Sources (OpenGameArt, CC0 1.0; details, URLs and SHA-256 in audio/LICENSES.md):
  Kenney "50 RPG sound effects" (RPGsounds_Kenney.zip): book placed / closed / flipped, dropped leather, cloth.
  StarNinjas "10 book page flips" (recordings of real page flips): airy page "fwip" used as whooshes.
  Owlish Media "Sound effects pack" (author's own recordings): a hand slap (stamp top) and pencil scratches (strike).
Each sound is returned with its measured onset and peak so it can be placed on a frame exactly."""
import os, subprocess, functools
import numpy as np
from . import SR, LIBS, fx

FOLEY = os.path.join(LIBS, '_foley')
KEN = os.path.join(FOLEY, 'pk_RPGsounds_Kenney', 'OGG')
FLIP = os.path.join(FOLEY, 'pk_book_flips_-_starninjas')
OWL = os.path.join(FOLEY, 'pk_Owlish_Media_Sound_Effects')   # Owlish Media "Sound effects pack" (own recordings, CC0)

@functools.lru_cache(None)
def _load(path):
    x = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                       capture_output=True, check=True).stdout
    return np.frombuffer(x, np.float32).copy()

def _env(m): return np.sqrt(np.convolve(m ** 2, np.ones(96) / 96, 'same'))

def _attack(m, ipeak):
    """Sync point of the main hit: the last upward crossing of half the peak envelope before the energy peak
    (robust for two-stage sounds such as a light flap followed by the thump)."""
    e = _env(m); half = 0.5 * e[ipeak]
    below = np.nonzero(e[:ipeak + 1] < half)[0]
    return ((below[-1] + 1) if len(below) else 0) / SR

def clip(path, start_ms=0, length_ms=None, fade_in_ms=1, fade_out_ms=30, lpf=None, hpf=None, gain_db=0.0, rate=1.0):
    """Load a recording, cut/fade/filter it; returns (stereo audio, onset_s, peak_s)."""
    m = _load(path)
    if rate != 1.0:
        from scipy.signal import resample_poly; from fractions import Fraction
        fr = Fraction(rate).limit_denominator(100); m = resample_poly(m, fr.denominator, fr.numerator).astype(np.float32)
    a = int(start_ms * SR / 1000); b = len(m) if length_ms is None else min(len(m), a + int(length_ms * SR / 1000))
    m = m[a:b].copy()
    fi, fo = int(fade_in_ms * SR / 1000), int(fade_out_ms * SR / 1000)
    if fi: m[:fi] *= np.linspace(0, 1, fi)
    if fo: m[-fo:] *= np.linspace(1, 0, fo) ** 2
    x = np.vstack([m, m]).astype(np.float32)
    if hpf: x = fx.hpf(x, hpf, 2)
    if lpf: x = fx.lpf(x, lpf, 2)
    # loudness-match like a professional SFX library: active-region RMS to -20 dBFS (the timeline's gain_db values
    # assume loudness-matched sounds), then the per-use gain
    e = _env(x[0]); act = e > e.max() * 10 ** (-30 / 20)
    rms = np.sqrt(np.mean(x[0][act] ** 2)) + 1e-9
    x = x * (10 ** (-20 / 20) / rms) * fx.db(gain_db)
    if np.abs(x).max() > 0.95: x *= 0.95 / np.abs(x).max()
    e = _env(x[0]); ip = int(np.argmax(e)); peak = ip / SR
    onset = _attack(x[0], ip)                                                  # perceptual attack (steepest rise)
    return x, onset, peak

def stack(layers):
    """[(audio, sync_s, gain_db)] aligned on their sync points -> (audio, sync_s)."""
    pre = max(s for _, s, _ in layers)
    n = max(int((pre - s) * SR) + a.shape[1] for a, s, _ in layers)
    out = np.zeros((2, n), np.float32)
    for a, s, g in layers:
        i = int((pre - s) * SR); out[:, i:i + a.shape[1]] += a * fx.db(g)
    return out, pre

# ---- roles (each returns (audio, sync_s) with sync at the transient, or at the peak for whooshes)
def card_flick(variant=0):
    a, on, pk = clip(os.path.join(KEN, ['bookFlip3.ogg', 'bookFlip2.ogg'][variant % 2]), length_ms=[160, 140][variant % 2],
                     fade_out_ms=60, hpf=600)
    return a, on

def soft_land(variant=0):
    """A soft, felted landing: a hardback closed / set down, low-passed (no ring)."""
    f, ln = [('bookClose.ogg', 230), ('bookPlace2.ogg', 300), ('bookPlace1.ogg', 270)][variant % 3]
    a, on, pk = clip(os.path.join(KEN, f), length_ms=ln, fade_out_ms=80, lpf=4500, hpf=50)
    return a, on

def stamp():
    """Rubber stamp on paper: a book set down hard (body) + a paper slap (crisp top) + a close (low thump)."""
    body, on1, _ = clip(os.path.join(KEN, 'bookPlace3.ogg'), length_ms=240, fade_out_ms=70, hpf=60)
    slap, on2, _ = clip(os.path.join(OWL, 'Impacts', 'slap2.wav'), length_ms=220, fade_out_ms=80, hpf=150)
    thump, on3, _ = clip(os.path.join(KEN, 'bookClose.ogg'), length_ms=200, fade_out_ms=70, lpf=900)
    return stack([(slap, on2, 0), (body, on1, -3), (thump, on3, -5)])

def parcel():
    body, on1, _ = clip(os.path.join(KEN, 'bookPlace1.ogg'), length_ms=270, fade_out_ms=80, hpf=50)
    leather, on2, _ = clip(os.path.join(KEN, 'dropLeather.ogg'), length_ms=380, fade_out_ms=120, lpf=3000)
    return stack([(body, on1, 0), (leather, on2, -5)])

@functools.lru_cache(None)
def _best_scratch(length_s):
    """Start (ms) of the strongest 2-8 kHz stroke of the given length in Owlish's pencil-scratch recording."""
    from scipy.signal import butter, sosfilt
    m = _load(os.path.join(OWL, 'Paper', 'pencil-scratch-1.wav'))
    h = sosfilt(butter(4, [2000, 8000], 'bandpass', fs=SR, output='sos'), m) ** 2
    w = int(length_s * SR); c = np.convolve(h, np.ones(w), 'valid')[::480]
    return int(np.argmax(c)) * 10

def paper_scrape(length_s=0.16):
    """Marker strike across a word: the strongest real pencil-scratch stroke of that length (sync = its end)."""
    st = _best_scratch(round(length_s, 2))
    a, on, pk = clip(os.path.join(OWL, 'Paper', 'pencil-scratch-1.wav'), start_ms=st, length_ms=length_s * 1000 + 40,
                     fade_in_ms=25, fade_out_ms=35, hpf=900)
    return a, a.shape[1] / SR - 0.035

def whoosh(variant=0, length_ms=None):
    """Real air movement: page flips (StarNinjas) layered with a cloth swish (Kenney); sync = energy peak."""
    f = ['book_flip.5.ogg', 'book_flip.6.ogg', 'book_flip.4.ogg', 'book_flip.10.ogg'][variant % 4]
    a, on, pk = clip(os.path.join(FLIP, f), length_ms=length_ms, fade_in_ms=20, fade_out_ms=120, hpf=250)
    c, on2, pk2 = clip(os.path.join(KEN, 'clothBelt2.ogg'), fade_in_ms=20, fade_out_ms=120, hpf=300, lpf=9000)
    return stack([(a, pk, 0), (c, pk2, -8)])

def thud_felt():
    """'Felt more than heard': a real kick drum (Unruly, CC0) low-passed + a soft book close."""
    from . import sfxlib
    k = fx.lpf(sfxlib.kit_hit(36, 118, 0.8), 220, 2); k = k * (10 ** (-17 / 20) / (np.sqrt(np.mean(k[0][:int(0.15 * SR)] ** 2)) + 1e-9))
    b, on, _ = clip(os.path.join(KEN, 'bookClose.ogg'), length_ms=200, fade_out_ms=70, lpf=1500)
    kon = _attack(k[0], int(np.argmax(_env(k[0]))))
    return stack([(k, kon, 0), (b, on, -8)])

# ---- Video 1 soft UI foley (client: felt, not heard)
def v1_card_tick(variant=0):
    """A soft card 'tick': the first ~60 ms of a real page flick (Kenney bookFlip3/2), softened."""
    f = ['bookFlip3.ogg', 'bookFlip2.ogg'][variant % 2]
    a, on, pk = clip(os.path.join(KEN, f), length_ms=65, fade_out_ms=40, hpf=900, lpf=7000)
    return a, on

def v1_fabric_swish(variant=0):
    """Light fabric movement on the card build (Kenney clothBelt2), ~0.3 s, sync = energy peak."""
    a, on, pk = clip(os.path.join(KEN, 'clothBelt2.ogg'), start_ms=[0, 120][variant % 2], length_ms=320, fade_in_ms=60,
                     fade_out_ms=120, hpf=400, lpf=8000)
    return a, pk

def v1_check_tap(variant=0):
    """A very soft tap for the check marks (Owlish Media 'tap', recorded), low-passed so it sits under the card."""
    a, on, pk = clip(os.path.join(OWL, 'Impacts', 'tap.wav'), length_ms=180, fade_out_ms=80, hpf=300, lpf=5500,
                     rate=[1.0, 1.03, 0.97][variant % 3])
    return a, on

def v1_phone_tap():
    """Fingertip on a phone screen (option (a) agreed: Owlish recorded tap, high-passed lighter/glassier)."""
    a, on, pk = clip(os.path.join(OWL, 'Impacts', 'tap.wav'), length_ms=140, fade_out_ms=70, hpf=1400, lpf=9000)
    return a, on

def v1_air_swell(length_s=0.75):
    """A very soft air swell for the camera dive: a slow real page-flip breath (StarNinjas book_flip.10), band-limited,
    faded in, sync = its energy peak."""
    a, on, pk = clip(os.path.join(FLIP, 'book_flip.10.ogg'), length_ms=length_s * 1000 + 300, fade_in_ms=int(length_s * 600),
                     fade_out_ms=250, hpf=500, lpf=6000)
    return a, pk
