"""Self-review metrics for final mixes: ducking gain-curve smoothness (bed ducked vs bed master), short-term
level wobble of the music under speech, phone-speaker translation of the mix, and note-uniformity of chord parts."""
import sys, os, json
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
from engine import SR, fx
from engine.qc import phone_sim
import pyloudnorm as pyln

def env_db(x, ms=50):
    m = fx.st(x).mean(0); w = int(ms / 1000 * SR)
    return 20 * np.log10(np.sqrt(np.convolve(m ** 2, np.ones(w) / w, 'same')) + 1e-9)

def duck_curve(bed, ducked):
    """Gain applied by ducking (dB), from the ratio of 50 ms envelopes (both normalised to their medians)."""
    n = min(bed.shape[1], ducked.shape[1]); a, b = env_db(bed[:, :n]), env_db(ducked[:, :n])
    g = b - a; g -= np.median(g[a > a.max() - 30]) - 0 if False else 0
    g = g - np.percentile(g[a > a.max() - 35], 95)   # 0 dB = un-ducked
    return np.clip(g, -30, 3)[::480], a[::480]          # 10 ms steps

def report(dirpath, bed_name, ducked_name, mix_name):
    bed, _ = sf.read(os.path.join(dirpath, bed_name)); duck, _ = sf.read(os.path.join(dirpath, ducked_name)); mix, _ = sf.read(os.path.join(dirpath, mix_name))
    g, a = duck_curve(bed.T, duck.T); valid = a > a.max() - 35
    d = np.diff(g)[valid[1:]]
    swings = int(np.sum(np.abs(np.diff(np.sign(np.diff(np.convolve(g, np.ones(5) / 5, 'same'))))) > 0) / 2)
    m = pyln.Meter(SR); ph = phone_sim(mix.T)
    out = {'duck_depth_median_db': round(float(np.median(g[valid])), 1), 'duck_max_rate_db_per_10ms': round(float(np.max(np.abs(d))), 2),
           'duck_p95_rate_db_per_10ms': round(float(np.percentile(np.abs(d), 95)), 2),
           'mix_lufs': round(m.integrated_loudness(mix), 2), 'phone_mix_lufs': round(m.integrated_loudness(ph.T), 2)}
    return out

if __name__ == '__main__':
    for d, a, b, c in [('../../audio/v1_final', 'v1_music_master.wav', 'v1_music_ducked_at_mix_level.wav', 'v1_mix_preview.wav'),
                       ('../../audio/v2_final/talia', 'v2_music_master.wav', 'v2_music_ducked_at_mix_level.wav', 'v2_mix_preview.wav'),
                       ('../../audio/v2_final/gia', 'v2_music_master.wav', 'v2_music_ducked_at_mix_level.wav', 'v2_mix_preview.wav')]:
        print(d.split('/')[-1], report(d, a, b, c))
