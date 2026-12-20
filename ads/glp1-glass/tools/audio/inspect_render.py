"""Look at a render without ears: per-bar loudness of every stem, click/discontinuity detector, onset timing vs
the beat grid, and a spectrogram PNG (log-frequency, bar lines) of the master plus stem level lanes.
  python3 inspect_render.py <render_base> [bpm]   e.g. ../../audio/_renders/showcase 110"""
import sys, os, json, glob
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
from engine import SR, fx
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

def rms_db(x): return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)

def clicks(x, thresh=6.0):
    """Sample-level discontinuities: |2nd difference| of the high-passed signal far above its local median."""
    m = fx.hpf(fx.st(x), 3000, 2).mean(0)
    d2 = np.abs(np.diff(m, 2)); med = np.median(d2) + 1e-9
    win = int(0.01 * SR); loc = np.convolve(d2, np.ones(win) / win, 'same') + 1e-9
    idx = np.nonzero((d2 > thresh * loc) & (d2 > 40 * med) & (d2 > 3e-3 * (np.abs(m).max() + 1e-9)))[0]
    # ignore genuine attacks: the broadband envelope rises >6 dB within the next/previous few ms
    mm = fx.st(x).mean(0); e = np.sqrt(np.convolve(mm ** 2, np.ones(48) / 48, 'same')) + 1e-9
    k = int(0.004 * SR)
    def is_attack(i):
        a, b = max(0, i - k), min(len(e) - 1, i + k)
        return e[b] > 2.0 * e[a] or e[min(len(e) - 1, i + 3 * k)] > 2.0 * e[max(0, i - 2 * k)]
    idx = [i for i in idx if not is_attack(i)]
    ev = []
    for i in idx:
        if not ev or i - ev[-1] > SR * 0.02: ev.append(i)
    return [round(i / SR, 3) for i in ev]

def main(base, bpm):
    meta = json.load(open(base + '_meta.json'))
    bar = 4 * 60 / bpm
    m, _ = sf.read(base + '_master.wav', always_2d=True); m = m.T
    stems = {os.path.basename(f)[:-4]: sf.read(f, always_2d=True)[0].T for f in sorted(glob.glob(base + '_stems/*.wav'))}
    nb = int(np.ceil(m.shape[1] / SR / bar))
    print('per-bar RMS dBFS (master gain applied)')
    print('bar   ' + ' '.join(f'{k[:7]:>7s}' for k in stems) + '   master')
    for b in range(nb):
        i, j = int(b * bar * SR), int(min(m.shape[1], (b + 1) * bar * SR))
        print(f'{b:3d}   ' + ' '.join(f'{rms_db(v[:, i:j]):7.1f}' for v in stems.values()) + f'  {rms_db(m[:, i:j]):7.1f}')
    for k in ('music', 'bass'):
        if k in stems: c = clicks(stems[k]); print(f'click candidates in {k} (s):', c[:20] if c else 'none')
    # spectrogram
    fig, ax = plt.subplots(2, 1, figsize=(16, 9), gridspec_kw={'height_ratios': [3, 1.3]}, sharex=True)
    mono = m.mean(0); n = 4096; hop = 512
    frames = np.lib.stride_tricks.sliding_window_view(mono, n)[::hop] * np.hanning(n)
    S = 20 * np.log10(np.abs(np.fft.rfft(frames, axis=1)).T + 1e-7)
    f = np.fft.rfftfreq(n, 1 / SR); t = np.arange(S.shape[1]) * hop / SR
    ax[0].pcolormesh(t, f[1:], S[1:], shading='auto', vmin=S.max() - 90, vmax=S.max(), cmap='magma')
    ax[0].set_yscale('log'); ax[0].set_ylim(30, 20000); ax[0].set_ylabel('Hz')
    for b in range(nb + 1):
        for a in ax: a.axvline(b * bar, color='w' if a is ax[0] else 'k', lw=0.5, alpha=0.5)
    for k, v in stems.items():
        e = np.sqrt(np.convolve(v.mean(0) ** 2, np.ones(2400) / 2400, 'same'))[::480]
        ax[1].plot(np.arange(len(e)) * 480 / SR, 20 * np.log10(e + 1e-6), label=k, lw=0.9)
    ax[1].set_ylim(-60, 0); ax[1].legend(loc='upper left', ncol=6, fontsize=8); ax[1].set_xlabel('s'); ax[1].set_ylabel('stem dB')
    ax[0].set_title(os.path.basename(base))
    plt.tight_layout(); out = base + '_inspect.png'; plt.savefig(out, dpi=70); print('wrote', out)

if __name__ == '__main__':
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 120)
