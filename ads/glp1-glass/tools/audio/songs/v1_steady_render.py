"""Render a V1 steady bed + mix and check the acceptance gates.  python3 v1_steady_render.py piano|guitar
Mix: VO at -17 LUFS, music at a CONSTANT gain ~20 LU under her speech (no VO-keyed ducking), the bed swells +4.5 dB
over 0.6 s from 17.30 s (end card only), soft foley cues, whole mix to -16 LUFS / <= -1.5 dBTP.
Gates: (a) music short-term (400 ms) loudness over 0.5-17.2 s varies <= 2 LU; (b) no note above C5 and no onset
> 3 dB above the bed's median envelope in that span; (c) music ~20 LU under the VO in speech and in gaps;
(d) mix -16 LUFS, <= -1.5 dBTP."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from common import *
import soundfile as sf, pyloudnorm as pyln
import v1_steady, v1_sfx
from v1_final import load_vo, TIMING
from engine import fx as FX
from engine.qc import report, summary

END_S, SWELL_T, SWELL_DB = 20.42, 17.30, 4.5

def render(variant):
    tag = 'steady' if variant == 'piano' else 'steady_alt'
    outd = os.path.join(ROOT, 'audio', 'v1_options', tag); os.makedirs(outd, exist_ok=True)
    song = v1_steady.build(variant)
    top = max(n[2] for p in song.parts for n in p.notes if p.name not in ('bass',) and n[0] < song.grid.beats_at(17.2))
    master, _, _, _ = render_song(song, OUT, stems=False, verbose=False)
    n = int(END_S * SR); master = FX.pad_to(master, n).copy()
    sw = FX.automation(n, [(0, 1), (SWELL_T, 1), (SWELL_T + 0.6, FX.db(SWELL_DB)), (END_S, FX.db(SWELL_DB))])
    master = master * sw[None, :]
    f = int(0.6 * SR); master[:, -f:] *= np.linspace(1, 0, f)[None, :] ** 2
    master = FX.limiter(master * FX.db(-16.0 - lufs(master)), -1.65)
    meter = pyln.Meter(SR); lines = json.load(open(TIMING))['lines']
    vo = load_vo(); vo = FX.pad_to(vo, n); vo = vo * FX.db(-17.0 - lufs(vo))
    sp = [(l[1], l[2]) for l in lines]; gaps = [(lines[i][2] + 0.1, lines[i + 1][1] - 0.05) for i in range(len(lines) - 1)]
    seg = lambda x, spans: meter.integrated_loudness(x[:, np.concatenate([np.arange(int(a * SR), int(b * SR)) for a, b in spans])].T.astype(np.float64))
    vo_speech = seg(vo, sp)
    music = master * FX.db((vo_speech - 20.0) - seg(master, sp))           # constant gain: 20 LU under her speech
    sfx, _ = v1_sfx.render(n, vo_speech)
    mix = vo + music + sfx; g = -16.0 - lufs(mix)
    for _ in range(4):
        z = FX.limiter(mix * FX.db(g), -1.65); err = -16.0 - lufs(z)
        if abs(err) < 0.1: break
        g += err
    mix = z
    sf.write(os.path.join(outd, f'v1_music_master_{tag}.wav'), master.T, SR, subtype='PCM_24')
    sf.write(os.path.join(outd, f'v1_music_at_mix_level_{tag}.wav'), (music * FX.db(g)).T, SR, subtype='PCM_24')
    sf.write(os.path.join(outd, f'v1_mix_preview_{tag}.wav'), mix.T, SR, subtype='PCM_24')
    mp3(os.path.join(outd, f'v1_mix_preview_{tag}.wav'), os.path.join(outd, f'v1_mix_preview_{tag}.mp3'), 192)
    mp3(os.path.join(outd, f'v1_music_master_{tag}.wav'), os.path.join(outd, f'v1_music_master_{tag}.mp3'), 192)
    # ---- gates
    a0, a1 = int(0.5 * SR), int(17.2 * SR); m = master[:, a0:a1]
    stl = []
    for i in range(0, m.shape[1] - int(0.4 * SR), int(0.1 * SR)):        # K-weighted 400 ms (momentary) loudness
        blk = m[:, i:i + int(0.4 * SR)].T.astype(np.float64)
        stl.append(meter._filters and pyln.Meter(SR, block_size=0.4).integrated_loudness(blk))
    stl = np.array(stl)
    e = np.sqrt(np.convolve(m.mean(0) ** 2, np.ones(480) / 480, 'same')) + 1e-9; edb = 20 * np.log10(e)
    med = np.median(edb); over3 = float(np.max(edb - med))
    mus_mix = music * FX.db(g); vo_mix = vo * FX.db(g)
    gates = {'a_shortterm_range_lu': round(float(stl.max() - stl.min()), 2),
             'b_top_note_midi': int(top), 'b_max_env_above_median_db': round(over3, 2),
             'c_music_under_vo_speech_lu': round(seg(vo_mix, sp) - seg(mus_mix, sp), 2),
             'c_music_under_vo_in_gaps_lu': round(seg(vo_mix, sp) - seg(mus_mix, gaps), 2),
             'd_mix_lufs': round(float(lufs(mix)), 2), 'd_mix_true_peak_dbtp': round(float(FX.true_peak_db(mix)), 2)}
    gates['pass'] = {'a': gates['a_shortterm_range_lu'] <= 2.0, 'b': gates['b_top_note_midi'] < 72 and gates['b_max_env_above_median_db'] <= 3.0,
                     'c': 18 <= gates['c_music_under_vo_speech_lu'] <= 22 and 18 <= gates['c_music_under_vo_in_gaps_lu'] <= 22,
                     'd': abs(gates['d_mix_lufs'] + 16) <= 0.5 and gates['d_mix_true_peak_dbtp'] <= -1.5}
    r1 = report(master, os.path.join(outd, f'v1_music_master_{tag}.wav'), target_lufs=-16)
    sfx_note = 'only the phone tap at 16.44 s, ~3 dB under the bed (-23 dB vs her speech loudness); card ticks, check taps and dive swell dropped'
    json.dump({'variant': variant, 'bpm': v1_steady.BPM, 'gates': gates, 'sfx': sfx_note, 'sfx_cues': json.load(open(v1_sfx.CUES))['cues'], 'music_master_bands': r1['octave_bands_db_rel_1k']},
              open(os.path.join(outd, f'v1_{tag}_qc.json'), 'w'), indent=1, default=float)
    print(tag, json.dumps(gates, default=float)); print('master:', summary(r1))

if __name__ == '__main__':
    for v in sys.argv[1:] or ['piano']: render(v)
