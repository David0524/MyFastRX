"""B-final self-check: music vs VO in speech and gaps, transients above the VO envelope during speech, energy 'pops'."""
import sys, os, json, numpy as np, soundfile as sf
from scipy.ndimage import maximum_filter1d
D = sys.argv[1]; X = sys.argv[2]; SR = 48000
lines = json.load(open(os.path.join(os.path.dirname(__file__), '../../../vo/v1_pricedrop_vo_final_timing.json')))['lines']
mix, _ = sf.read(f'{D}/v1_mix_preview_{X}.wav'); mus, _ = sf.read(f'{D}/v1_music_ducked_at_mix_level_{X}.wav')
vo = mix - mus                                                    # VO + foley at mix level (foley is 18-26 dB under)
def env(x, ms): m = x.mean(1); w = int(ms * SR / 1000); return np.sqrt(np.convolve(m ** 2, np.ones(w) / w, 'same')) + 1e-9
vm, mm = env(vo, 10), env(mus, 10)
vo_hold = maximum_filter1d(vm, int(0.06 * SR))                    # VO envelope (60 ms peak-hold over syllables)
speech = np.zeros(len(vm), bool)
for l in lines: speech[int(l[1] * SR):int(l[2] * SR)] = True
over = speech & (mm > vo_hold)
print('speech frames where music 10 ms envelope exceeds the VO envelope: %.2f%% (%d ms)' % (100 * over.mean() / speech.mean(), over.sum() * 1000 // SR))
print('median music-under-VO in speech (10 ms env): %.1f dB' % np.median(20 * np.log10(vo_hold[speech] / mm[speech])))
m100 = 20 * np.log10(env(mus, 100)[::480]); rise = np.diff(m100)
print('largest music rise per 10 ms (100 ms env): %.2f dB; rises > 1 dB/10 ms: %d' % (rise.max(), (rise > 1).sum()))
