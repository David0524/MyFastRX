"""Video 1 sketch C, "Bounce": modern bedroom-pop bed, 100 BPM with a half-time feel, E major. Original composition.
The most current-sounding option: a soft synth-pluck arpeggio and muted-guitar ostinato from frame 0, then on the
lift a round sub bass, layered clap+snare on beat 3, trap-lite hats; marimba + pluck answer in the gaps.
Chords: C#m9 | Amaj7 | F#m9 | B7sus4 (x2, tonic held back) -> E6/9 button."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from engine.grid import Grid
from engine import theory as T, instruments as I, sfxlib

G = Grid(100, fps=30, swing=0.0)
PROG = ['C#m9', 'Amaj7', 'F#m9', 'B7sus4']

def build(lift_beat=4, gap_beats=(4.75, 11.0, 17.75, 21.0), button_beat=26, name='v1c_bounce', duck_key=None):
    parts = []; nb = int(button_beat // 4) + (1 if button_beat % 4 else 0)
    def chord_at(beat): return PROG[int(beat // 4) % 4]
    # ---- drums
    k, cl, sn, hh, snap = [], [], [], [], []
    for bar in range(nb):
        o = bar * 4
        if o >= button_beat: break
        if o >= lift_beat:
            k += T.grid('x.......x.x.....' if bar % 2 == 0 else 'x.......x.....x.', I.KICK, 104, start=o)
            cl += [(o + 2, 0.2, 60, 108)]; sn += [(o + 2, 0.2, I.SNARE, 96)]
            pat = 'x.x.x.x.x.x.x.x.' if bar % 2 == 0 else 'x.x.x.x.x.x.xxxx'
            hh += T.grid(pat, I.HAT_CL, 74, start=o)
        else:
            snap += [(o + 1, 0.2, 61, 90), (o + 3, 0.2, 61, 94)]
            hh += T.grid('..x...x...x...x.', I.HAT_CL, 62, start=o)
    hum = dict(ms=4, vel=6, bpm=G.bpm)
    parts += [
        Part('kick', I.kit(I.RUSTY, seed=61), T.humanize(k, seed=61, ms=2, vel=4, bpm=G.bpm), bus='drums', gain_db=-2,
             chain=[lambda x: fx.eq(x, [('peak', 55, 3, 1.0), ('peak', 320, -5, 1.2), ('peak', 4000, 2.5, 1.0)]), lambda x: fx.saturate(x, 3)]),
        Part('clap', I.claps(seed=62), cl, bus='drums', gain_db=-5, chain=[lambda x: fx.hpf(x, 250, 2)], sends={'plate': -7}),
        Part('snare', I.kit(I.RUSTY, seed=63), sn, bus='drums', gain_db=-9, chain=[lambda x: fx.hpf(x, 150, 2)], sends={'plate': -10}),
        Part('hats', I.kit(I.HATPHAT, seed=64), T.humanize(hh, seed=64, **hum), bus='drums', gain_db=-12, pan=0.25,
             chain=[lambda x: fx.hpf(x, 500, 2)]),
        Part('snaps', I.claps(seed=65), T.humanize(snap, seed=65, **hum), bus='drums', gain_db=-10, chain=[lambda x: fx.hpf(x, 400, 2)],
             sends={'plate': -8}),
    ]
    # ---- sub bass with glides into chord changes (pitch bend is per-part; here: short slide notes)
    sb = []
    for bar in range(nb):
        o = bar * 4
        if o < lift_beat or o >= button_beat: continue
        r = T.bass_note(chord_at(o), 28, 40)
        sb += [(o, 1.4, r, 110), (o + 1.5, 0.5, r, 90), (o + 2.5, 1.0, r + 12 if bar % 2 else r, 100), (o + 3.5, 0.4, r + 7, 88)]
    sb.append((button_beat, 3.0, 28, 112))
    parts.append(Part('sub', I.surge('Basses/Sub 1'), sb, bus='bass', gain_db=-11,
                      chain=[lambda x: fx.parallel_sat_bass(x, drive_db=16, mix_db=-6), lambda x: fx.lpf(x, 4000, 2)]))
    # body layer: real bass guitar an octave up, so the line reads on phone speakers (100-400 Hz)
    parts.append(Part('bass_body', I.bass_pick(seed=69), [(n[0], n[1], n[2] + 12, n[3] - 8) for n in sb], bus='bass', gain_db=-6,
                      chain=[lambda x: fx.hpf(x, 90, 2), lambda x: fx.comp(x, -24, 4, 8, 120, 3)], render_opts={'release': 0.12}))
    # ---- pluck arpeggio + muted guitar ostinato
    arp, gm, prev = [], [], None
    for bar in range(nb):
        o = bar * 4
        if o >= button_beat: break
        v = T.voicing(chord_at(o), 59, 76, prev); prev = v
        seq = [v[0], v[2], v[1], v[3] if len(v) > 3 else v[2] + 12, v[2], v[1], v[0] + 12, v[2]]
        arp += [(o + i * 0.5, 0.45, n, 74 + (12 if i % 4 == 0 else 0)) for i, n in enumerate(seq)]
        r = T.bass_note(chord_at(o), 40, 51) + 12
        gm += [(o + b, 0.2, n, 76) for b, n in [(0, r), (0.75, r), (1.5, r + 7), (2.25, r + 12), (3, r + 10), (3.5, r + 7)]]
    parts += [
        Part('arp', I.surge('Plucks/Nice Pluck 3'), arp, gain_db=-4, pan=-0.3, gain_auto=[(0, 3), (lift_beat - 0.01, 3), (lift_beat, 0)], chain=[lambda x: fx.hpf(x, 300, 2),
             lambda x: fx.eq(x, [('peak', 2500, -3, 0.8)])], sends={'delay': -16, 'plate': -18}),
        Part('gtr_muted', I.gtr_muted(seed=66), T.humanize(gm, seed=66, ms=4, vel=5, bpm=G.bpm), gain_db=-2, pan=0.45,
             gain_auto=[(0, 4), (lift_beat - 0.01, 4), (lift_beat, 0)],
             chain=[lambda x: fx.hpf(x, 220, 2), lambda x: fx.eq(x, [('peak', 2200, -2, 0.9)])]),
        Part('pad', I.surge('Pads/Sawteeth'), [(o, 3.9, n, 64) for o in range(lift_beat, int(button_beat), 4)
                                               for n in T.voicing(chord_at(o), 52, 69)], gain_db=-19,
             chain=[lambda x: fx.hpf(x, 300, 2), lambda x: fx.lpf(x, 3500, 2)], sends={'hall': -14}),
    ]
    # ---- hook: marimba + pluck in the gaps
    motifs = [[(0, 0.25, 76, 96), (0.25, 0.25, 78, 90), (0.5, 0.75, 80, 100)],
              [(0, 0.5, 83, 92), (0.5, 0.25, 80, 86), (0.75, 0.75, 76, 92)],
              [(0, 0.25, 75, 90), (0.25, 0.25, 76, 88), (0.5, 0.25, 78, 90), (0.75, 0.75, 83, 98)],
              [(0, 0.5, 80, 94), (0.5, 1.0, 78, 90)]]
    hook = []
    for gb, m in zip(gap_beats, motifs): hook += T.shift(m, gb)
    btn = [(button_beat, 3.0, n, 96) for n in [64, 68, 71, 76, 78]]
    parts += [
        Part('marimba', I.marimba(), hook + btn, gain_db=-14, pan=0.2, chain=[lambda x: fx.hpf(x, 250, 2)], sends={'delay': -12, 'plate': -16}),
        Part('pluck_hook', I.surge('Plucks/Nice Pluck 1'), [(n[0], n[1], n[2], n[3] - 10) for n in hook] + [(button_beat, 2.5, 76, 90)],
             gain_db=-18, pan=-0.2, chain=[lambda x: fx.hpf(x, 400, 2)], sends={'hall': -16}),
        Part('btn_keys', I.surge('Keys/EP 2'), [(button_beat, 5.0, n, 84) for n in [52, 59, 63, 66, 68, 71]], gain_db=-8,
             chain=[lambda x: fx.hpf(x, 150, 2)], sends={'hall': -10}),
        Part('btn_kit', I.kit(I.RUSTY, seed=67), [(button_beat, 0.3, I.KICK, 112)], bus='drums', gain_db=-3),
        Part('btn_clap', I.claps(seed=68), [(button_beat, 0.3, 60, 110)], bus='drums', gain_db=-7, sends={'hall': -8}),
    ]
    sfx = []
    rs = sfxlib.wz('reverse-whoosh-short-soft'); sfx.append(Sfx('rev_whoosh_lift', rs[0], G.sec(lift_beat), rs[1], gain_db=-14))
    beat = G.beat
    return Song(name, G, bars=button_beat / 4 + 0.75, parts=parts, sfx=sfx, tail_s=3.2,
                returns=returns(beat, plate=1.2, hall=2.6, delay_frac=0.75),
                bus_chains={'drums': [lambda x: fx.comp(x, -18, 3, 10, 120, 2)],
                            'bass': [lambda x: fx.mono_below(x, 150)],
                            'music': [lambda x: fx.eq(x, [('peak', 350, -1.5, 0.8), ('peak', 2400, -1.5, 0.8)])]},
                pump_times_beats=[n[0] for n in k],
                duck_key=duck_key, duck={'depth_db': 9, 'mid_extra_db': 4, 'thresh_db': -45, 'knee_db': 10, 'attack_ms': 40, 'release_ms': 350},
                master={'target_lufs': -16.0, 'ceiling_db': -1.5, 'mono_below': 110, 'glue_thresh': -17},
                meta={'video': 1, 'sync_beats': {'lift': lift_beat, 'gaps': gap_beats, 'button': button_beat},
                      'sync_s': {'lift': G.sec(lift_beat), 'button': G.sec(button_beat)}})

if __name__ == '__main__':
    run_v1(build)
