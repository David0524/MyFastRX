"""Render V1 round-3 options on the locked cut: python3 v1_options.py A [B C]
Per option -> audio/v1_options/<X>/: music master (-16 LUFS, before the duck), mix preview (VO + ducked music + soft
foley from v1_sfx_cues.json, -16 LUFS / <= -1.5 dBTP), ducked music stem, QC."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from common import *
import soundfile as sf
import v1_pop, v1_sfx, v1_pop_bfinal
from v1_final import load_vo, TIMING
from engine import fx as FX
from engine.qc import report, summary
import pyloudnorm as pyln

END_S = 20.42

def build_for(style, **kw):
    if style == 'B_final': return v1_pop_bfinal.build(**kw)
    return v1_pop.build(style, **kw)

def render(style, bed_under_db=-4.5):
    outd = os.path.join(ROOT, 'audio', 'v1_options', style); os.makedirs(outd, exist_ok=True)
    lines = json.load(open(TIMING))['lines']; vo = load_vo()
    bed = build_for(style, name=f'v1opt_{style}_bed'); master, _, _, _ = render_song(bed, OUT, stems=False, verbose=False)
    g_bed = json.load(open(os.path.join(OUT, f'v1opt_{style}_bed_meta.json')))['master_gain_db']
    s2 = build_for(style, name=f'v1opt_{style}_ducked', duck_key=vo); s2.master['fixed_gain_db'] = g_bed + bed_under_db
    ducked, _, _, _ = render_song(s2, OUT, stems=False, verbose=False)
    n = int(END_S * SR)
    def cut(x):
        x = FX.pad_to(FX.st(x), n).copy(); f = int(0.6 * SR); x[:, -f:] *= np.linspace(1, 0, f)[None, :] ** 2; return x
    master, ducked, vo = cut(master), cut(ducked), cut(vo)
    master = FX.limiter(master * FX.db(-16.0 - lufs(master)), -1.65)
    vo = vo * FX.db(-17.0 - lufs(vo))
    idx = np.concatenate([np.arange(int(l[1] * SR), int(l[2] * SR)) for l in lines])
    meter = pyln.Meter(SR); vo_speech = meter.integrated_loudness(vo[:, idx].T.astype(np.float64))
    sfx, _ = v1_sfx.render(n, vo_speech)
    mix = vo + ducked + sfx; g = -16.0 - lufs(mix)
    for _ in range(4):
        z = FX.limiter(mix * FX.db(g), -1.65); err = -16.0 - lufs(z)
        if abs(err) < 0.1: break
        g += err
    mix = z
    sf.write(os.path.join(outd, f'v1_music_master_{style}.wav'), master.T, SR, subtype='PCM_24')
    sf.write(os.path.join(outd, f'v1_music_ducked_at_mix_level_{style}.wav'), (ducked * FX.db(g)).T, SR, subtype='PCM_24')
    sf.write(os.path.join(outd, f'v1_mix_preview_{style}.wav'), mix.T, SR, subtype='PCM_24')
    mp3(os.path.join(outd, f'v1_mix_preview_{style}.wav'), os.path.join(outd, f'v1_mix_preview_{style}.mp3'), 192)
    mp3(os.path.join(outd, f'v1_music_master_{style}.wav'), os.path.join(outd, f'v1_music_master_{style}.mp3'), 192)
    r1 = report(master, os.path.join(outd, f'v1_music_master_{style}.wav'), target_lufs=-16)
    r2 = report(mix, os.path.join(outd, f'v1_mix_preview_{style}.wav'), target_lufs=-16)
    seg = lambda x, sp: meter.integrated_loudness(x[:, np.concatenate([np.arange(int(a * SR), int(b * SR)) for a, b in sp])].T.astype(np.float64))
    gaps = [(lines[i][2] + 0.1, lines[i + 1][1] - 0.05) for i in range(len(lines) - 1)]
    q = {'style': style, 'title': 'B-final' if style == 'B_final' else v1_pop.STYLES[style]['title'], 'bpm': v1_pop.STYLES[style[0]]['bpm'],
         'music_master': {k: r1[k] for k in ('lufs_i', 'true_peak_dbtp', 'octave_bands_db_rel_1k', 'flags')},
         'mix': {k: r2[k] for k in ('lufs_i', 'true_peak_dbtp', 'flags')},
         'vo_speech_lufs': round(seg(vo * FX.db(g), [(l[1], l[2]) for l in lines]), 2),
         'music_in_speech_lufs': round(seg(ducked * FX.db(g), [(l[1], l[2]) for l in lines]), 2),
         'music_in_gaps_lufs': round(seg(ducked * FX.db(g), gaps), 2)}
    json.dump(q, open(os.path.join(outd, f'v1_option_{style}_qc.json'), 'w'), indent=1, default=float)
    print(style, 'master:', summary(r1)); print(style, 'mix   :', summary(r2))
    print(style, {k: q[k] for k in ('vo_speech_lufs', 'music_in_speech_lufs', 'music_in_gaps_lufs')})

if __name__ == '__main__':
    for s in sys.argv[1:] or ['A', 'B', 'C']: render(s, -6.0 if s == 'B_final' else -4.5)
