"""Shared pieces for the price-drop ad sketches: sync-point defaults (parameters, replaced by the animatic
timeline later), standard returns, masters, SFX hit stacks, a speech proxy for under-dialogue QC, and render+QC."""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from engine import fx, sfxlib, SR, ROOT
from engine.mix import Song, Part, Sfx, render_song, mp3, lufs
from engine.qc import report, summary

OUT = os.path.join(ROOT, 'audio', '_renders')

# ---- Video 1 (UGC) default dialogue windows (s) from the script read at a natural pace; replace with the
#      measured VO stem once it exists. Gaps between lines are where the music hook may speak.
V1_LINES = [(0.20, 2.80), (3.30, 6.60), (7.10, 10.60), (11.00, 12.60), (13.10, 15.20)]

# ---- Video 2 (commercial) default sync points (s) at 120 BPM (beat = 0.5 s = 15 frames @30fps)
V2_SYNC = {'impact': 0.0, 'price1': 2.5, 'price2': 5.5, 'benefits': [8.0, 9.5, 11.0], 'gap': 13.5, 'button': 14.0, 'end': 18.0}

def returns(beat, plate=1.3, hall=2.4, hall_size=28, delay_frac=0.75, delay_fb=0.32):
    return {'plate': lambda x: fx.hpf(fx.reverb(x, 'Plate', decay_s=plate, predelay_ms=10), 220, 2),
            'hall': lambda x: fx.hpf(fx.reverb(x, 'Hall', tail=4.5, decay_s=hall, predelay_ms=18, size_m=hall_size), 280, 2),
            'room': lambda x: fx.hpf(fx.reverb(x, 'Room', decay_s=0.6, predelay_ms=4), 200, 2),
            'delay': lambda x: fx.delay(x, beat * delay_frac, delay_fb, lp=5200)}

def speech_proxy(lines, level_lufs=-18.0, seed=11):
    """Speech-shaped, syllable-modulated noise in the given windows: a stand-in duck key and masking probe until
    the real VO exists. Long-term spectrum ~ speech (peak 300-600 Hz, -6 dB/oct above 1 kHz)."""
    rng = np.random.default_rng(seed); end = max(b for _, b in lines) + 1.0; n = int(end * SR)
    x = rng.standard_normal(n).astype(np.float32)
    x = fx.bpf(x[None, :], 120, 6000, 2)[0]
    x = fx.eq(np.vstack([x, x]), [('peak', 450, 6, 0.8), ('high_shelf', 1500, -6, 0.7)])[0]
    env = np.zeros(n, np.float32)
    for a, b in lines:
        t = a
        while t < b - 0.08:
            d = rng.uniform(0.12, 0.26); i, j = int(t * SR), int(min(b, t + d) * SR)
            env[i:j] = np.hanning(j - i) * rng.uniform(0.6, 1.0); t += d + rng.uniform(0.0, 0.06)
    y = np.vstack([x * env, x * env])
    g = level_lufs - lufs(y); return (y * fx.db(g)).astype(np.float32)

def hit(at_s, whoosh='whoosh-fast-medium', pop='pop-medium-in', whoosh_db=-6, pop_db=-4, pan=0.0, extra=None):
    """Benefit-hit SFX stack: whoosh peaking on the cut, pop on the land (each placed by its own sync point)."""
    out = []
    a, s = sfxlib.wz(whoosh); out.append(Sfx(whoosh, a, at_s, s, whoosh_db, pan))
    a, s = sfxlib.wz(pop); out.append(Sfx(pop, a, at_s, s, pop_db, -pan * 0.5))
    for e in extra or []: out.append(e)
    return out

def finish(song, target_lufs, vo=None, send=False):
    master, buses, parts, duck = render_song(song, OUT)
    wav = os.path.join(OUT, song.name + '_master.wav')
    rep = report(master, wav, vo=vo, target_lufs=target_lufs)
    print(summary(rep))
    mp3(wav, os.path.join(OUT, song.name + '.mp3'))
    # phone-speaker preview for our own checks
    from engine.qc import phone_sim
    import soundfile as sf
    sf.write(os.path.join(OUT, song.name + '_phone.wav'), phone_sim(master).T, SR, subtype='PCM_16')
    if vo is not None:
        v = fx.pad_to(fx.st(vo), master.shape[1])
        mix = master + v
        sf.write(os.path.join(OUT, song.name + '_with_speechproxy.wav'), (mix / max(1, np.abs(mix).max() / 0.98)).T, SR, subtype='PCM_16')
    return master, rep

def run_v1(build, bed_under_vo_db=-7.0, vo_lufs=-17.0):
    """Render the bed (client preview, -16 LUFS) and a QC variant ducked under the speech proxy: bed placed
    `bed_under_vo_db` below its preview level (its level in the gaps of the final mix), VO proxy at vo_lufs."""
    song = build(); master, rep = finish(song, -16.0)
    g = json.load(open(os.path.join(OUT, song.name + '_meta.json')))['master_gain_db']
    vo = speech_proxy(V1_LINES, level_lufs=vo_lufs)
    s2 = build(name=song.name + '_ducked', duck_key=vo); s2.master['fixed_gain_db'] = g + bed_under_vo_db
    m2, rep2 = finish(s2, None, vo=vo)
    return rep, rep2
