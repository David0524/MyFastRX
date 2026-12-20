"""Video 1 sketch A, "Sunlit Guitar": warm indie-pop bed for the UGC ad, 100 BPM (18 frames/beat at 30 fps), A major.
Original composition. Under dialogue: guitar-led groove with air around 1-4 kHz, hook only in the gaps between lines.
  bar 0        groove already playing, light (chops, muted guitar, shaker, soft kick) under "Wait... $58 a month?!"
  lift_beat    (default beat 4 = 2.4 s, right after the reveal line) bass, claps, second shaker in; reverse swell into it;
               piano + pluck answer in the reaction gap
  gap_beats    hook phrases answer each line in the pauses (parameters; default from V1_LINES)
  button_beat  (default 26 = 15.6 s) tonic A6/9 hit: slow downstroke, bass, kick + soft crash, piano; rings ~3 s
Chords (1 per bar, avoiding the tonic until the button): F#m9 | Dmaj9 | A/C# | Bm7 E7sus4 | F#m9 | Dmaj9 | E6sus | A6/9"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from engine.grid import Grid
from engine import theory as T, instruments as I, sfxlib

G = Grid(100, fps=30, swing=0.04)
PROG = ['F#m9', 'Dmaj9', 'A/C#', 'Bm7', 'F#m9', 'Dmaj9', 'Bm7', 'E6']   # bar 3 ends on E7sus4; tonic only at the button

MOTIFS = [[(0, 0.5, 73, 92), (0.5, 0.5, 76, 88), (1.0, 1.0, 81, 96)],                 # reveal answer (up)
          [(0, 0.5, 78, 90), (0.5, 0.5, 76, 84), (1.0, 0.75, 73, 90)],                # answer (down)
          [(0, 0.5, 74, 90), (0.5, 0.5, 76, 86), (1.0, 0.5, 78, 90), (1.5, 0.75, 81, 94)],
          [(0, 0.5, 80, 90), (0.5, 1.0, 76, 88)]]

def build(lift_beat=4, gap_beats=(4.75, 11.0, 17.75, 21.0), button_beat=26, name='v1a_sunlit_guitar', duck_key=None,
          motifs=None, bass_beat=None):
    parts = []; nbars_groove = int(button_beat // 4) + (1 if button_beat % 4 else 0)
    def chord_at(beat):
        bar = int(beat // 4)
        if bar == 3 and beat % 4 >= 2: return 'E7sus4'
        return PROG[min(bar, len(PROG) - 1)]
    # ---------------- drums: soft, round kick; claps+snap on 2/4 after the lift; shaker 16ths throughout
    k, cl, sn, sh, tb, hat = [], [], [], [], [], []
    for bar in range(nbars_groove):
        o = bar * 4
        if o >= button_beat: break
        k += T.grid('x.....x...x.....' if bar % 2 == 0 else 'x.....x.......x.', I.KICK, 92, start=o)
        if o >= lift_beat:
            cl += [(o + 1, 0.2, 61, 92), (o + 3, 0.2, 61, 96)]
            sn += [(o + 1, 0.2, I.SIDESTICK, 70), (o + 3, 0.2, I.SIDESTICK, 74)]
            tb += [(o + 1.5, 0.2, 60, 62), (o + 3.5, 0.2, 60, 66)]
        sh += [(o + i * 0.25, 0.2, 62 if i % 2 else 60, 64 if i % 2 else 78) for i in range(16)]
        if o >= lift_beat: hat += T.grid('..x...x...x...x.', I.HAT_PEDAL, 60, start=o)
    k, cl, sn, sh, tb, hat = [[n for n in L if n[0] < button_beat] for L in (k, cl, sn, sh, tb, hat)]
    hum = dict(ms=7, vel=6, bpm=G.bpm)
    parts += [
        Part('kick', I.kit(seed=21), T.humanize(k, seed=21, **hum), bus='drums', gain_db=-3,
             chain=[lambda x: fx.lpf(x, 6000, 2), lambda x: fx.eq(x, [('peak', 70, 2.5, 1.0), ('peak', 380, -4, 1.3)])]),
        Part('claps', I.claps(seed=22), T.humanize(cl, seed=22, ms=4, vel=4, bpm=G.bpm), bus='drums', gain_db=-9,
             chain=[lambda x: fx.hpf(x, 300, 2)], sends={'plate': -9}),
        Part('sidestick', I.kit(seed=23), T.humanize(sn, seed=23, **hum), bus='drums', gain_db=-13, chain=[lambda x: fx.hpf(x, 200, 2)]),
        Part('shaker', I.shaker_small(seed=24), T.humanize(sh, seed=24, ms=5, vel=6, bpm=G.bpm), bus='drums', gain_db=-17, pan=0.4,
             chain=[lambda x: fx.hpf(x, 600, 2)]),
        Part('shaker2', I.shaker_large(seed=25), T.humanize([(n[0], n[1], 61, n[3]) for n in tb], seed=25, **hum), bus='drums', gain_db=-19, pan=-0.45,
             chain=[lambda x: fx.hpf(x, 600, 2)]),
        Part('hat', I.kit(I.HATPHAT, seed=26), T.humanize(hat, seed=26, **hum), bus='drums', gain_db=-16, pan=0.2,
             chain=[lambda x: fx.hpf(x, 500, 2)]),
    ]
    # ---------------- bass: round finger bass from the lift, root-fifth-octave with pickups
    bn = []
    for bar in range(nbars_groove):
        o = bar * 4
        if o < (lift_beat if bass_beat is None else bass_beat) or o >= button_beat: continue
        r = T.bass_note(chord_at(o), 33, 44)
        r2 = T.bass_note(chord_at(o + 2), 33, 44)
        bn += [(o, 1.3, r, 100), (o + 1.5, 0.4, r, 80), (o + 2, 0.9, r2, 94), (o + 3, 0.4, r2 + 7, 84), (o + 3.5, 0.4, r2 + 12, 78)]
    bn = [n for n in bn if n[0] < button_beat - 0.1]
    bn.append((button_beat, 3.5, 33, 108))
    parts.append(Part('bass', I.bass_finger(seed=27), T.humanize(bn, seed=27, ms=5, vel=5, bpm=G.bpm), bus='bass', gain_db=-8,
                      gain_auto=[(0, -3), (lift_beat - 0.01, -3), (lift_beat, 0)],
                      chain=[lambda x: fx.comp(x, -22, 4, 10, 140, 3), lambda x: fx.parallel_sat_bass(x, mix_db=-8),
                             lambda x: fx.eq(x, [('peak', 900, -2, 1)])], render_opts={'release': 0.15}))
    # ---------------- guitars: clean offbeat chops (L, lower before the lift) + muted 8th riff (R)
    gc, gm, prev = [], [], None
    for bar in range(nbars_groove):
        o = bar * 4
        if o >= button_beat: break
        for b in (0.5, 1.5, 2.5, 3.5):
            v = T.voicing(chord_at(o + b), 60, 76, prev); prev = v
            gc += T.strum(o + b, 0.28, v, 80 if o >= lift_beat else 66, down=(b in (0.5, 2.5)), spread_ms=8, bpm=G.bpm, rng=None)
        r = T.bass_note(chord_at(o), 40, 51) + 12
        riff = [(0, r), (0.5, r), (1, r + 7), (1.5, r + 12), (2, r + 10 if bar % 4 == 3 else r + 7), (2.5, r), (3, r + 5 if bar % 2 else r + 7), (3.5, r)]
        gm += [(o + b, 0.22, n, 74 + (10 if b in (0, 2) else 0)) for b, n in riff]
    gc = [n for n in gc if n[0] < button_beat - 0.05]; gm = [n for n in gm if n[0] < button_beat - 0.05]
    # button: slow downstroke
    vb = T.voicing('A6/9', 57, 78)
    gc += T.strum(button_beat, 9, [45, 52] + vb, 92, down=True, spread_ms=38, bpm=G.bpm, opts={'release': 1.4})
    gauto = [(0, -5), (lift_beat - 0.01, -5), (lift_beat, 0)]
    parts += [
        Part('gtr_clean', I.gtr_clean(seed=28), T.humanize(gc, seed=28, ms=3, vel=4, bpm=G.bpm), gain_db=-6, pan=-0.4,
             chain=[lambda x: fx.hpf(x, 200, 2), lambda x: fx.eq(x, [('peak', 2600, -2.5, 0.9), ('high_shelf', 7000, 2, 0.7)])],
             sends={'plate': -18, 'delay': -24}, gain_auto=gauto, render_opts={'release': 0.12}),
        Part('gtr_muted', I.gtr_muted(seed=29), T.humanize(gm, seed=29, ms=4, vel=5, bpm=G.bpm), gain_db=-12, pan=0.45,
             chain=[lambda x: fx.hpf(x, 220, 2), lambda x: fx.eq(x, [('peak', 2000, -3, 0.9)])], gain_auto=gauto),
    ]
    # ---------------- hook: Surge pluck doubled by warm upright piano (no chimes), only in the gaps
    motifs = motifs or MOTIFS
    hook = []
    for gb, m in zip(gap_beats, motifs): hook += T.shift(m, gb)
    hook += [(button_beat, 2.0, 81, 96), (button_beat, 2.0, 76, 80)]
    # client: "I hate the chimes" -> hook played an octave lower on warm clean electric guitar, doubled by the
    # felt-y upright piano (no synth plucks, no mallets, nothing above ~1 kHz fundamentals)
    low = [(n[0], n[1], n[2] - 12, n[3]) for n in hook]
    parts += [
        Part('gtr_lead', I.gtr_clean(seed=31), [(n[0], n[1] + 0.2, n[2], n[3] - 4, {'release': 0.4}) for n in low], gain_db=-8, pan=0.15,
             chain=[lambda x: fx.hpf(x, 200, 2), lambda x: fx.lpf(x, 4500, 2)], sends={'delay': -16, 'plate': -16}),
        Part('keys', I.piano_upright(seed=32), [(n[0], n[1] + 0.25, n[2], n[3] - 8) for n in low], gain_db=-8, pan=-0.2,
             chain=[lambda x: fx.hpf(x, 200, 2), lambda x: fx.lpf(x, 5000, 2)], sends={'plate': -16}),
    ]
    # ---------------- end-card warmth: pad blooms under the button chord
    parts.append(Part('end_pad', I.surge('Pads/MKS-70 Warm Pad'), [(button_beat - 0.5, 6.5, n, 74) for n in [57, 64, 66, 71, 73]],
                      gain_db=-17, chain=[lambda x: fx.hpf(x, 200, 2), lambda x: fx.lpf(x, 3500, 2)], sends={'hall': -12}))
    # ---------------- button percussion
    parts.append(Part('btn_kit', I.kit(seed=30), [(button_beat, 0.3, I.KICK, 110), (button_beat, 0.3, I.CRASH, 70)], bus='drums',
                      gain_db=-5, sends={'hall': -20}))
    # ---------------- SFX: soft reverse swell into the lift (real reversed crash)
    sfx = []
    rc, rs = sfxlib.reverse_crash(G.beat * 2); sfx.append(Sfx('rev_into_lift', rc, G.sec(lift_beat) - 0.01, rs, gain_db=-20))
    beat = G.beat
    song = Song(name, G, bars=button_beat / 4 + 0.75, parts=parts, sfx=sfx, tail_s=3.2,
                returns=returns(beat, plate=1.1, hall=2.2),
                bus_chains={'drums': [lambda x: fx.comp(x, -20, 2.5, 20, 150, 1.5)],
                            'bass': [lambda x: fx.mono_below(x, 140)],
                            'music': [lambda x: fx.eq(x, [('peak', 320, -1.5, 0.9), ('peak', 2500, -2.0, 0.7)])]},
                duck_key=duck_key, duck={'depth_db': 9, 'mid_extra_db': 4, 'thresh_db': -45, 'knee_db': 10, 'attack_ms': 40, 'release_ms': 350},
                master={'target_lufs': -16.0, 'ceiling_db': -1.5, 'mono_below': 110, 'glue_thresh': -18},
                meta={'video': 1, 'sync_beats': {'lift': lift_beat, 'gaps': gap_beats, 'button': button_beat},
                      'sync_s': {'lift': G.sec(lift_beat), 'button': G.sec(button_beat)}})
    return song

if __name__ == '__main__':
    run_v1(build)
