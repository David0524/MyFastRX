"""Video 1 final lock: "Sunlit Guitar" (client pick, no-chime version) on the locked 1080p cut and the final VO.
Inputs: vo/v1_pricedrop_vo_final.mp3 (0.0 = cut start) + vo/v1_pricedrop_vo_final_timing.json (line windows).
Sync: 100 BPM (beat 0.6 s = 18 frames). Gentle harmonic change only on beat 16 (9.60 s), inside "And the best part?"
(no swell, no lift in energy: client wants a supportive bed). Hook answers only in measured gaps.
Button on beat 29 = 17.40 s (end card starts ~17.3 s), ring-out to the end of the card at 20.40 s.
Outputs (audio/v1_final/): music master (bed before the duck, -16 LUFS / -1.5 dBTP), music ducked under the VO at
mix level, VO as used, the mixed preview (-16 LUFS / -1.5 dBTP) and a QC report."""
import os, sys, json, subprocess
sys.path.insert(0, os.path.dirname(__file__))
from common import *
import soundfile as sf
import v1a_soft_bed as V1A        # client: supportive bed, not punchy (was v1a_sunlit_guitar)
from engine.qc import report, summary
from engine import fx as FX

VO = os.path.join(ROOT, 'vo', 'v1_pricedrop_vo_final.mp3')
TIMING = os.path.join(ROOT, 'vo', 'v1_pricedrop_vo_final_timing.json')
OUTD = os.path.join(ROOT, 'audio', 'v1_final'); os.makedirs(OUTD, exist_ok=True)
G = V1A.G
END_S = 20.40          # end of the end card (button 17.4 + 3 s hold)
LIFT, BASS_IN, BUTTON = 16, 0, 29
GAP_BEATS = (6.875, 10.0, 14.25, 25.5)
MOTIFS = [[(0, 0.25, 76, 88), (0.25, 0.375, 81, 94)],                             # 4.13-4.50 s: after "$58 a month?"
          [(0, 0.5, 78, 90), (0.5, 0.5, 73, 86)],                                  # 6.00-6.60 s: after "Semaglutide."
          [(0, 0.5, 73, 90), (0.5, 0.5, 76, 88), (1.0, 0.4, 78, 94)],              # 8.55-9.39 s: rising into the lift
          [(0, 0.5, 80, 90), (0.5, 0.45, 78, 86)]]                                 # 15.30-15.87 s: before the CTA

def load_vo():
    x = subprocess.run(['ffmpeg', '-v', 'error', '-i', VO, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    v = np.frombuffer(x, np.float32); return np.vstack([v, v]).astype(np.float32)

def check_gaps(lines):
    """Every hook note (with its written length) must start after a line ends and end before the next starts (+0.1 s)."""
    ok = True
    for gb, m in zip(GAP_BEATS, MOTIFS):
        a = G.sec(gb + m[0][0]); b = G.sec(gb + max(n[0] + n[1] for n in m))
        clash = [l for l in lines if a < l[2] - 0.05 and b > l[1] + 0.1]
        print(f'hook {a:5.2f}-{b:5.2f}s ' + ('OK (in a gap)' if not clash else f'OVERLAPS "{clash[0][0]}"'))
        ok &= not clash
    return ok

def main():
    lines = json.load(open(TIMING))['lines']
    assert check_gaps(lines)
    print(f'lift {G.sec(LIFT):.2f}s  button {G.sec(BUTTON):.2f}s  frames/beat {G.frames_per_beat():.1f}')
    kw = dict(lift_beat=LIFT, gap_beats=GAP_BEATS, button_beat=BUTTON, motifs=MOTIFS, bass_beat=BASS_IN)
    vo = load_vo()
    # 1) bed before the duck: the music master
    bed = V1A.build(name='v1_final_bed', **kw); master, _, _, _ = render_song(bed, OUT)
    g_bed = json.load(open(os.path.join(OUT, 'v1_final_bed_meta.json')))['master_gain_db']
    # 2) the same bed ducked from the real VO (room tone included), placed 7 dB under its own level in the gaps
    s2 = V1A.build(name='v1_final_ducked', duck_key=vo, **kw); s2.master['fixed_gain_db'] = g_bed - 4.5
    # smooth broadcast-style duck (look-ahead, hold through word gaps); hook answers sit on an un-ducked bus
    ducked, _, _, _ = render_song(s2, OUT)
    n = int(END_S * SR)
    def cut(x):
        x = FX.pad_to(FX.st(x), n).copy(); f = int(0.6 * SR)
        x[:, -f:] *= np.linspace(1, 0, f)[None, :] ** 2; return x
    master, ducked, vo_ = cut(master), cut(ducked), cut(vo)
    master = FX.limiter(master * FX.db(-16.0 - lufs(master)), -1.65)          # re-normalise after the cut
    # 3) mix: VO at -17 LUFS, ducked bed, then the whole mix to -16 LUFS / -1.5 dBTP
    vo_ = vo_ * FX.db(-17.0 - lufs(vo_))
    # 2b) soft foley (recorded CC0, levelled 18-24 dB under the VO's speech loudness; cues in v1_sfx_cues.json)
    import v1_sfx
    speech_idx = np.concatenate([np.arange(int(l[1] * SR), int(l[2] * SR)) for l in lines])
    vo_speech = pyln_meter().integrated_loudness(vo_[:, speech_idx].T.astype(np.float64))
    sfx, sfx_rep = v1_sfx.render(n, vo_speech)
    mix = vo_ + ducked + sfx
    g = -16.0 - lufs(mix)
    for _ in range(4):
        z = FX.limiter(mix * FX.db(g), -1.65)
        err = -16.0 - lufs(z)
        if abs(err) < 0.1: break
        g += err
    mix = z
    sf.write(os.path.join(OUTD, 'v1_music_master.wav'), master.T, SR, subtype='PCM_24')
    sf.write(os.path.join(OUTD, 'v1_music_ducked_at_mix_level.wav'), (ducked * FX.db(g)).T, SR, subtype='PCM_24')
    sf.write(os.path.join(OUTD, 'v1_vo_at_mix_level.wav'), (vo_ * FX.db(g)).T, SR, subtype='PCM_24')
    sf.write(os.path.join(OUTD, 'v1_mix_preview.wav'), mix.T, SR, subtype='PCM_24')
    sf.write(os.path.join(OUTD, 'v1_sfx_at_mix_level.wav'), (sfx * FX.db(g)).T, SR, subtype='PCM_24')
    for r in sfx_rep:                                         # measured: cue level vs the VO's speech loudness
        i = int(r['at'] * SR); seg = sfx[:, max(0, i - int(0.15 * SR)):i + int(0.15 * SR)]
        r['measured_db_under_vo'] = round(float(vo_speech - v1_sfx.active_rms_db(seg)), 1)
    mp3(os.path.join(OUTD, 'v1_mix_preview.wav'), os.path.join(OUTD, 'v1_mix_preview.mp3'), 192)
    mp3(os.path.join(OUTD, 'v1_music_master.wav'), os.path.join(OUTD, 'v1_music_master.mp3'), 192)
    r1 = report(master, os.path.join(OUTD, 'v1_music_master.wav'), target_lufs=-16)
    r2 = report(mix, os.path.join(OUTD, 'v1_mix_preview.wav'), target_lufs=-16)
    r3 = report(ducked * FX.db(g), None, vo=vo_ * FX.db(g))
    # music level in the gaps between lines vs under speech
    meter = pyln_meter()
    def seg_lufs(x, spans):
        idx = np.concatenate([np.arange(int(a * SR), int(b * SR)) for a, b in spans if b - a > 0.05])
        return meter.integrated_loudness(x[:, idx].T.astype(np.float64)) if len(idx) > SR * 0.4 else None
    speech = [(l[1], l[2]) for l in lines]
    gaps = [(lines[i][2] + 0.1, lines[i + 1][1] - 0.05) for i in range(len(lines) - 1)]
    vo_mix, mus_mix = vo_ * FX.db(g), ducked * FX.db(g)
    out = {'music_master': {k: r1[k] for k in ('lufs_i', 'true_peak_dbtp', 'tilt_rms_dev_db_63_8k', 'phone_loss_lu', 'flags')},
           'mix_preview': {k: r2[k] for k in ('lufs_i', 'true_peak_dbtp', 'phone_loss_lu', 'flags')},
           'ffmpeg_mix': r2.get('ffmpeg_r128'),
           'vo_lufs_in_speech': round(seg_lufs(vo_mix, speech), 2),
           'music_lufs_in_speech': round(seg_lufs(mus_mix, speech), 2),
           'music_lufs_in_gaps': round(seg_lufs(mus_mix, gaps), 2),
           'music_under_vo_gap_lu': r3.get('music_under_vo_gap_lu'), 'sfx': sfx_rep,
           'sync_s': {'lift': G.sec(LIFT), 'bass_in': G.sec(BASS_IN), 'button': G.sec(BUTTON), 'end': END_S,
                      'hooks': [round(G.sec(b), 3) for b in GAP_BEATS]}, 'bpm': G.bpm, 'frames_per_beat': G.frames_per_beat()}
    json.dump(out, open(os.path.join(OUTD, 'v1_final_qc.json'), 'w'), indent=1, default=float)
    print('music master:', summary(r1)); print('mix preview :', summary(r2)); print(json.dumps({k: out[k] for k in list(out)[3:7]}))

def pyln_meter():
    import pyloudnorm as pyln; return pyln.Meter(SR)

if __name__ == '__main__':
    main()
