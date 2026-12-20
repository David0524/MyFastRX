"""Video 1, "Sunlit Guitar" soft bed (client, Dec 20: "too punchy rather than complementary" -> a supportive bed,
a lifestyle-brand background track, not a pop single). Same tempo, key, chords and sync points as v1a_sunlit_guitar.
  - no kick, no clap/sidestick backbeat, no crash, no reversed swell, no energy "lift"
  - fingerpicked clean guitar (8th-note arpeggios, low velocity, attacks softened) + soft upright piano chords
  - long, round, low-passed bass notes (one or two per bar), warm pad underneath as glue
  - only texture: a quiet shaker (soft 8ths)
  - at the lift point the change is harmonic only: piano adds a gentle inner voice, the pad opens slightly
  - hook answers stay in the gaps on soft upright piano + quiet guitar
  - button: soft resolved A6/9 (slow guitar strum + piano + pad + bass), no drums
Chords (1 per bar, tonic held for the button): F#m9 | Dmaj9 | A/C# | Bm7 E7sus4 | F#m9 | Dmaj9 | Bm7 | E6 | A6/9"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from engine.grid import Grid
from engine import theory as T, instruments as I

G = Grid(100, fps=30, swing=0.03)
PROG = ['F#m9', 'Dmaj9', 'A/C#', 'Bm7', 'F#m9', 'Dmaj9', 'Bm7', 'E6']
MOTIFS = [[(0, 0.5, 73, 92), (0.5, 0.5, 76, 88), (1.0, 1.0, 81, 96)],
          [(0, 0.5, 78, 90), (0.5, 0.5, 76, 84), (1.0, 0.75, 73, 90)],
          [(0, 0.5, 74, 90), (0.5, 0.5, 76, 86), (1.0, 0.5, 78, 90), (1.5, 0.75, 81, 94)],
          [(0, 0.5, 80, 90), (0.5, 1.0, 76, 88)]]

def soften(x, db=-5.0):
    """Pull pick/hammer attacks down so nothing pokes through the dialogue."""
    return fx.transient(x, attack_db=db, sustain_db=0.0, fast_ms=1.0, slow_ms=30.0)

def build(lift_beat=4, gap_beats=(4.75, 11.0, 17.75, 21.0), button_beat=26, name='v1a_soft_bed', duck_key=None,
          motifs=None, bass_beat=None):
    parts = []; nb = int(button_beat // 4) + (1 if button_beat % 4 else 0)
    def chord_at(beat):
        bar = int(beat // 4)
        if bar == 3 and beat % 4 >= 2: return 'E7sus4'
        return PROG[min(bar, len(PROG) - 1)]
    before = lambda L: [n for n in L if n[0] < button_beat - 0.05]
    # ---- fingerpicked guitar: bass string on 1 and 3, inner/top strings on the 8ths (pattern p-i-m-a-m-i-m-a)
    fp, prev = [], None
    for bar in range(nb):
        o = bar * 4
        for half in (0, 2):
            c = chord_at(o + half); v = T.voicing(c, 57, 74, prev); prev = v
            low = T.bass_note(c, 40, 52)
            pool = [low, v[0], v[1], v[-1], v[-2] if len(v) > 2 else v[1]]
            pats = [[0, 1, 2, 3], [0, 2, 1, 3], [0, 1, 3, 2], [0, 4, 2, 1], [0, 2, 3, None]]
            pat = pats[(bar * 2 + half // 2 + (bar % 3)) % len(pats)]
            for i, ix in enumerate(pat):
                if ix is None: continue
                fp.append((o + half + i * 0.5, 1.2, pool[ix], (64 if i == 0 else 54) + (4 if i == 3 else 0) - (3 if (bar + i) % 3 == 0 else 0)))
    parts.append(Part('gtr_fingers', I.gtr_clean(seed=51), T.humanize(before(fp), seed=51, ms=9, vel=5, bpm=G.bpm), gain_db=-4, pan=-0.25,
                      chain=[soften, lambda x: fx.hpf(x, 160, 2), lambda x: fx.lpf(x, 12000, 1),
                             lambda x: fx.eq(x, [('peak', 2600, -3, 0.8)])],
                      sends={'plate': -14, 'delay': -26}, render_opts={'release': 0.6, 'choke_same_note': True}))
    # ---- soft upright piano: one chord per half bar, very gentle; adds an inner voice after the lift point
    pn, prev = [], None
    for bar in range(nb):
        o = bar * 4
        for half in (0, 2):
            c = chord_at(o + half); v = T.voicing(c, 55, 71, prev); prev = v
            vel = 46 if o + half < lift_beat else 52
            pn += [(o + half + 0.02 * i, 1.9, n, vel) for i, n in enumerate(v)]
            if o + half >= lift_beat: pn.append((o + half + 1.0, 0.9, v[-1], 42))     # gentle repeated top voice
    parts.append(Part('piano', I.piano_upright(seed=52), T.perform(before(pn), G.bpm, seed=52, roll_ms=(8, 22), vel=5, ms=8), gain_db=-7, pan=0.25,
                      chain=[soften, lambda x: fx.hpf(x, 180, 2), lambda x: fx.eq(x, [('peak', 450, -2, 1.0)])],
                      sends={'plate': -16}, render_opts={'release': 0.5}))
    # ---- bass: long round notes (whole/half), low-passed
    bn = []
    for bar in range(nb):
        o = bar * 4
        if o < (bass_beat if bass_beat is not None else 0): continue
        c1, c2 = chord_at(o), chord_at(o + 2)
        if c1 == c2: bn.append((o, 3.8, T.bass_note(c1, 33, 45), 70))
        else: bn += [(o, 1.9, T.bass_note(c1, 33, 45), 70), (o + 2, 1.9, T.bass_note(c2, 33, 45), 66)]
    bn = before(bn) + [(button_beat, 5.0, 33, 74, {'release': 1.2})]
    parts.append(Part('bass', I.bass_finger(seed=53), bn, bus='bass', gain_db=-3,
                      chain=[soften, lambda x: fx.lpf(x, 1200, 2), lambda x: fx.comp(x, -26, 2.5, 30, 200, 2),
                             lambda x: fx.parallel_sat_bass(x, drive_db=8, mix_db=-12)], render_opts={'release': 0.4}))
    # ---- warm pad glue (opens slightly after the lift point via gain only)
    pad = []
    for bar in range(nb):
        o = bar * 4
        for half in (0, 2):
            v = T.voicing(chord_at(o + half), 52, 67)
            pad += [(o + half, 2.0, n, 70) for n in v]
    parts.append(Part('pad', I.surge('Pads/MKS-70 Warm Pad'), before(pad), gain_db=-24,
                      chain=[lambda x: fx.hpf(x, 200, 2), lambda x: fx.lpf(x, 2800, 2)], sends={'hall': -16},
                      gain_auto=[(0, -2), (lift_beat, -2), (lift_beat + 4, 0)]))
    # ---- only texture: a quiet shaker on soft 8ths
    sh = [(b * 0.5, 0.2, 60 if b % 2 else 62, 52 + (6 if b % 2 else 0)) for b in range(int(button_beat * 2))]
    parts.append(Part('shaker', I.shaker_small(seed=54), T.humanize(sh, seed=54, ms=6, vel=5, bpm=G.bpm), bus='drums', gain_db=-20, pan=0.35,
                      chain=[lambda x: fx.hpf(x, 1500, 2), lambda x: fx.lpf(x, 15000, 1)]))
    # ---- gentle hook answers in the gaps: soft upright piano + a quiet guitar double, an octave below the old line
    motifs = motifs or MOTIFS
    hook = []
    for gb, m in zip(gap_beats, motifs): hook += T.shift(m, gb)
    low = [(n[0], n[1], n[2] - 12, n[3]) for n in hook]
    parts += [
        Part('hook_piano', I.piano_upright(seed=55), T.humanize([(n[0], n[1] + 0.3, n[2], 56 + (6 if i % 3 == 2 else 0)) for i, n in enumerate(low)], seed=55, ms=6, vel=4, bpm=G.bpm), bus='hook', gain_db=-6, pan=0.1,
             chain=[lambda x: fx.hpf(x, 200, 2), lambda x: fx.lpf(x, 4500, 2)], sends={'plate': -12}),
        Part('hook_gtr', I.gtr_clean(seed=56), T.humanize([(n[0] + 0.02, n[1] + 0.2, n[2], 52, {'release': 0.5}) for n in low], seed=56, ms=7, vel=5, bpm=G.bpm), bus='hook', gain_db=-14, pan=-0.15,
             chain=[soften, lambda x: fx.hpf(x, 200, 2), lambda x: fx.lpf(x, 4000, 2)], sends={'plate': -14}),
    ]
    # ---- button: soft resolved A6/9 (slow strum + piano + pad), no drums
    vb = T.voicing('A6/9', 57, 76)
    parts += [
        Part('btn_gtr', I.gtr_clean(seed=57), T.strum(button_beat, 8, [45, 52] + vb, 66, down=True, spread_ms=60, bpm=G.bpm,
                                                       opts={'release': 1.6}), gain_db=-6, pan=-0.2,
             chain=[soften, lambda x: fx.hpf(x, 120, 2), lambda x: fx.lpf(x, 6000, 2)], sends={'plate': -12, 'hall': -16}),
        Part('btn_piano', I.piano_upright(seed=58), [(button_beat + 0.04 * i, 8, n, 54 + (i * 7) % 9 - 4, {'release': 1.6}) for i, n in enumerate([57] + vb)],
             gain_db=-8, pan=0.2, chain=[lambda x: fx.hpf(x, 150, 2)], sends={'hall': -14}),
        Part('btn_pad', I.surge('Pads/MKS-70 Warm Pad'), [(button_beat - 0.5, 7.0, n, 74) for n in [57, 64, 66, 71, 73]], gain_db=-18,
             chain=[lambda x: fx.hpf(x, 200, 2), lambda x: fx.lpf(x, 3000, 2)], sends={'hall': -12}),
    ]
    return Song(name, G, bars=button_beat / 4 + 0.75, parts=parts, sfx=[], tail_s=3.4,
                returns=returns(G.beat, plate=1.4, hall=2.6, delay_frac=0.75, delay_fb=0.25),
                bus_chains={'drums': [], 'bass': [lambda x: fx.mono_below(x, 140)],
                            'music': [lambda x: fx.eq(x, [('peak', 480, -3.5, 0.8), ('peak', 2500, -2.0, 0.7), ('high_shelf', 6000, 2.5, 0.7)]),
                                      lambda x: fx.comp(x, -24, 2, 40, 250, 1)]},
                duck_key=duck_key, duck_exclude=['hook'],
                duck={'depth_db': 9, 'mid_extra_db': 4, 'thresh_db': -45, 'knee_db': 10, 'attack_ms': 60, 'release_ms': 450, 'hold_ms': 200, 'lookahead_ms': 60},
                master={'target_lufs': -16.0, 'ceiling_db': -1.5, 'mono_below': 110, 'glue_thresh': -20, 'soft_clip': False,
                        'tone': [('low_shelf', 110, 2.0, 0.7), ('high_shelf', 8000, 3.5, 0.6)]},   # client: a touch of air, still unobtrusive
                meta={'video': 1, 'arrangement': 'soft bed', 'sync_beats': {'lift': lift_beat, 'gaps': gap_beats, 'button': button_beat},
                      'sync_s': {'lift': G.sec(lift_beat), 'button': G.sec(button_beat)}})

if __name__ == '__main__':
    run_v1(build)
