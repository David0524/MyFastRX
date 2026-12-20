"""Objective listening checks (we have no ears in the loop, so every render gets numbers):
loudness (EBU R128 integrated, short-term max, true peak, PLR), stereo (correlation overall and below 150 Hz,
mono fold-down loudness drop), tonal balance (octave-band levels vs a modern-pop reference tilt), and a
phone-speaker simulation (mono, 24 dB/oct HPF at 300 Hz, LPF 10 kHz, small-driver resonance) that reports how
much of the mix survives and whether the bass still reads as harmonics in 200-600 Hz.

Reference tilt: commercial pop/rock masters average close to a pink-ish spectrum falling about 4-5 dB per octave
above ~250 Hz (Pestana et al., AES 2013, "Spectral characteristics of popular commercial recordings
1950-2010"). The octave targets below are an approximation of that tilt, not a measured average; deviations
within +-4 dB are treated as normal for a single cue."""
import json, subprocess
import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy.signal import butter, sosfilt
from . import SR, fx

OCT = [63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
REF_POP = [8.0, 7.5, 5.0, 2.5, 0.0, -3.5, -7.0, -10.5, -17.0]   # dB relative to 1 kHz band

def octave_levels(x):
    m = fx.st(x).mean(0).astype(np.float64)
    out = []
    for fc in OCT:
        lo, hi = fc / np.sqrt(2), min(fc * np.sqrt(2), SR / 2 - 100)
        y = sosfilt(butter(4, [lo, hi], 'bandpass', fs=SR, output='sos'), m)
        out.append(10 * np.log10(np.mean(y ** 2) + 1e-20))
    out = np.array(out); return out - out[OCT.index(1000)]

def phone_sim(x):
    m = fx.st(x).mean(0, keepdims=True)
    y = sosfilt(butter(4, 300, 'highpass', fs=SR, output='sos'), m, axis=-1)
    y = sosfilt(butter(2, 10000, 'lowpass', fs=SR, output='sos'), y, axis=-1)
    y = fx.eq(np.vstack([y, y]).astype(np.float32), [('peak', 1200, 3.0, 1.0), ('peak', 4500, 2.0, 1.5)])
    return y

def short_term(x, win=3.0, hop=0.5):
    meter = pyln.Meter(SR); x = fx.st(x).T.astype(np.float64); n = int(win * SR); out = []
    for i in range(0, max(1, len(x) - n), int(hop * SR)):
        seg = x[i:i + n]
        try: out.append(meter.integrated_loudness(seg))
        except Exception: pass
    return np.array([v for v in out if np.isfinite(v)])

def ffmpeg_r128(path):
    r = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    tail = r[r.rfind('Summary:'):]
    def grab(lbl):
        import re
        m = re.search(lbl + r':\s+(-?[\d.]+)', tail); return float(m.group(1)) if m else None
    return {'I_lufs': grab('I'), 'LRA': grab('LRA'), 'true_peak_dbtp': grab('Peak')}

def report(x, path=None, vo=None, target_lufs=None):
    x = fx.st(x); meter = pyln.Meter(SR)
    I = meter.integrated_loudness(x.T.astype(np.float64))
    tp = fx.true_peak_db(x)
    st = short_term(x)
    mono = np.vstack([x.mean(0), x.mean(0)])
    I_mono = meter.integrated_loudness(mono.T.astype(np.float64))
    corr = float(np.corrcoef(x[0], x[1])[0, 1])
    lo = fx.lpf(x, 150, 4); corr_lo = float(np.corrcoef(lo[0], lo[1])[0, 1]) if np.std(lo) > 1e-7 else 1.0
    bands = octave_levels(x); dev = bands - np.array(REF_POP)
    ph = phone_sim(x); I_ph = meter.integrated_loudness(ph.T.astype(np.float64))
    pm = ph[0].astype(np.float64)
    def band_e(sig, lo_, hi_):
        y = sosfilt(butter(4, [lo_, hi_], 'bandpass', fs=SR, output='sos'), sig); return np.mean(y ** 2)
    tot = np.mean(pm ** 2) + 1e-20
    rep = {
        'lufs_i': round(float(I), 2), 'true_peak_dbtp': round(float(tp), 2), 'plr_db': round(float(tp - I), 2),
        'short_term_max': round(float(st.max()), 2) if len(st) else None,
        'short_term_min': round(float(st.min()), 2) if len(st) else None,
        'mono_drop_lu': round(I - I_mono, 2), 'correlation': round(corr, 3), 'correlation_below_150hz': round(corr_lo, 3),
        'octave_bands_db_rel_1k': dict(zip(map(str, OCT), np.round(bands, 1).tolist())),
        'deviation_vs_pop_tilt_db': dict(zip(map(str, OCT), np.round(dev, 1).tolist())),
        'tilt_rms_dev_db_63_8k': round(float(np.sqrt(np.mean(dev[:8] ** 2))), 2),
        'phone_sim_lufs': round(I_ph, 2), 'phone_loss_lu': round(I - I_ph, 2),
        'phone_200_600_share_pct': round(100 * band_e(pm, 200, 600) / tot, 1),
        'phone_1k_4k_share_pct': round(100 * band_e(pm, 1000, 4000) / tot, 1),
    }
    flags = []
    if target_lufs is not None and abs(I - target_lufs) > 0.5: flags.append(f'loudness off target ({I:.1f} vs {target_lufs})')
    if tp > -0.95: flags.append(f'true peak too hot ({tp:.2f} dBTP)')
    if rep['mono_drop_lu'] > 1.5: flags.append('mono fold-down drops >1.5 LU')
    if corr < 0.3: flags.append('stereo correlation < 0.3')
    if corr_lo < 0.9: flags.append('lows not mono enough (<150 Hz corr < 0.9)')
    if rep['phone_loss_lu'] > 9: flags.append('weak on phone speakers (>9 LU lost)')
    big = [f'{OCT[i]} Hz {dev[i]:+.1f}' for i in range(8) if abs(dev[i]) > 5]
    if big: flags.append('tonal balance outliers: ' + ', '.join(big))
    if vo is not None:
        v = fx.pad_to(fx.st(vo), x.shape[1]); e = np.abs(v).max(0)
        speech = fx.envelope(v, 10, 200) > fx.db(-40)
        if speech.any():
            seg_m = x[:, speech]; seg_v = v[:, speech]
            rep['music_under_vo_gap_lu'] = round(meter.integrated_loudness(seg_v.T.astype(np.float64)) - meter.integrated_loudness(seg_m.T.astype(np.float64)), 2) if seg_m.shape[1] > SR else None
    rep['flags'] = flags
    if path:
        if path.endswith('.wav'): rep['ffmpeg_r128'] = ffmpeg_r128(path)
        json.dump(rep, open(path.rsplit('.', 1)[0] + '_qc.json', 'w'), indent=1, default=float)
    return rep

def summary(rep):
    return (f"I {rep['lufs_i']} LUFS | TP {rep['true_peak_dbtp']} | PLR {rep['plr_db']} | ST max {rep['short_term_max']} | "
            f"mono drop {rep['mono_drop_lu']} | corr {rep['correlation']} (lows {rep['correlation_below_150hz']}) | "
            f"tilt dev {rep['tilt_rms_dev_db_63_8k']} dB | phone loss {rep['phone_loss_lu']} LU, 200-600 {rep['phone_200_600_share_pct']}%"
            + (f" | VO gap {rep.get('music_under_vo_gap_lu')}" if 'music_under_vo_gap_lu' in rep else '')
            + (' | FLAGS: ' + '; '.join(rep['flags']) if rep['flags'] else ' | ok'))
