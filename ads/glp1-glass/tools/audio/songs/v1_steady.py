"""Video 1 "steady bed" (orchestrator spec after the client rejected every VO-reactive version): ONE continuous,
unobtrusive instrumental texture from 0.0 s to the end card. Nothing keyed to her lines: no hooks, fills, stabs,
answers, claps, risers or swells; no melody; all notes below C5; constant density and level. Warm, positive
"uplifting chill" library style. Original.
  96.55 BPM (bar = 2.486 s, so the final chord lands on the bar 7 downbeat at 17.40 s, the end card), D major,
  loop I-V-vi-IV (Dadd9 | A/C# | Bm7 | Gmaj7) x 7 bars, final soft Dadd9 at 17.40 s ringing to 20.42 s.
  variant 'piano': felt upright piano, legato half-note chords at low even velocity + soft EP pad layer + round bass
                   + a very faint even shaker
  variant 'guitar': even fingerpicked clean guitar arpeggio (8ths, no accents, top note < C5) + soft pad + round bass
                    + the same faint shaker"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from engine.grid import Grid
from engine import theory as T, instruments as I

BPM = 240 * 7 / 17.40          # 96.55: 7 bars to the end card
PROG = ['Dadd9', 'A/C#', 'Bm7', 'Gmaj7']
TOP = 71                       # every note below C5 (72)

def build(variant='piano', name=None):
    G = Grid(BPM, fps=30); end_bar = 7; btn = end_bar * 4
    chord = lambda bar: PROG[bar % 4]
    parts = []; rng = np.random.default_rng(7)
    def soft(x): return fx.transient(x, attack_db=-9, slow_ms=50)
    prev = None; harm = []
    if variant == 'piano':
        for bar in range(end_bar):
            v = T.voicing(chord(bar), 50, TOP, prev); prev = v
            for q in range(4):                                       # soft, even quarter-note chords (lo-fi style), legato
                harm += [(bar * 4 + q + 0.012 * i, 1.08, n, int((41 if q == 0 else 46) + rng.integers(-2, 3))) for i, n in enumerate(sorted(v))]
        parts.append(Part('piano', I.piano_yamaha(seed=501), harm, gain_db=-9, pan=-0.1,
                          chain=[soft, lambda x: fx.hpf(x, 150, 2), lambda x: fx.eq(x, [('peak', 400, -3, 1.0), ('high_shelf', 3000, 2, 0.7)]), lambda x: fx.comp(x, -30, 3, 5, 200, 2)],
                          sends={'plate': -12}, render_opts={'release': 0.4}))
        pad = [(bar * 4, 4.05, n, 72) for bar in range(end_bar) for n in T.voicing(chord(bar), 50, TOP)]
        parts.append(Part('pad', I.surge('Pads/MKS-70 Warm Pad'), pad, gain_db=-8, pan=0.0,
                          chain=[lambda x: fx.hpf(x, 180, 2), lambda x: fx.lpf(x, 6000, 2), lambda x: fx.eq(x, [('high_shelf', 3000, 4, 0.7)]), lambda x: fx.width(x, 0.6),
                                 lambda x: fx.comp(x, -45, 8, 80, 900, 0)],
                          sends={'hall': -14}))
    else:
        for bar in range(end_bar):
            v = sorted(T.voicing(chord(bar), 52, TOP, prev)); prev = v
            low = T.bass_note(chord(bar), 40, 52)
            seq = [low, v[0], v[1], v[2], v[-1], v[2], v[1], v[0]]          # even up-down pattern, 8ths, no accents
            harm += [(bar * 4 + i * 0.5, 0.9, n, int((46 if i == 0 else 54) + rng.integers(-2, 3))) for i, n in enumerate(seq)]
        parts.append(Part('gtr', I.gtr_clean(seed=502), harm, gain_db=-5, pan=-0.15,
                          chain=[soft, lambda x: fx.hpf(x, 120, 2), lambda x: fx.eq(x, [('peak', 2500, -2, 0.9), ('high_shelf', 6000, 2, 0.7)]), lambda x: fx.comp(x, -30, 3, 5, 200, 2)],
                          sends={'plate': -12}, render_opts={'release': 0.4, 'choke_same_note': True}))
        pad = [(bar * 4, 4.05, n, 66) for bar in range(end_bar) for n in T.voicing(chord(bar), 50, TOP)]
        parts.append(Part('pad', I.surge('Pads/MKS-70 Warm Pad'), pad, gain_db=-9, pan=0.2,
                          chain=[lambda x: fx.hpf(x, 180, 2), lambda x: fx.lpf(x, 6000, 2), lambda x: fx.eq(x, [('high_shelf', 3000, 4, 0.7)]), lambda x: fx.width(x, 0.6),
                                 lambda x: fx.comp(x, -45, 8, 80, 900, 0)],
                          sends={'hall': -14}))
    # round bass: one note per bar on the root, held
    # round, SUSTAINING bass (Surge sub, legato roots) with harmonics for phones: no pluck decay, no onsets
    bn = [(bar * 4, 4.0, T.bass_note(chord(bar), 33, 45), 70) for bar in range(end_bar)]
    parts.append(Part('bass', I.surge('Basses/Sub 1'), bn + [(btn, 4.5, 38, 70)], bus='bass', gain_db=-16,
                      chain=[lambda x: fx.lpf(x, 400, 2), lambda x: fx.parallel_sat_bass(x, drive_db=10, mix_db=-8)],
                      gain_auto=[(0, 0), (btn + 2.0, 0), (btn + 4.5, -40)]))
    # very faint, perfectly even shaker 8ths (texture, not a beat)
    sh = [(i * 0.5, 0.2, 60, int(52 + rng.integers(-2, 3))) for i in range(btn * 2)]
    parts.append(Part('shaker', I.shaker_small(seed=504), sh, bus='drums', gain_db=-5, pan=0.25,
                      chain=[lambda x: fx.hpf(x, 2000, 2), lambda x: fx.lpf(x, 10000, 2)]))
    # final soft chord on the end card (17.40 s): same instruments, low velocity, natural tail
    fin = sorted(T.voicing('Dadd9', 50, TOP))
    fin_inst = I.piano_upright(seed=505) if variant == 'piano' else I.gtr_clean(seed=505)
    fin_notes = [(btn + 0.03 * i, 8, n, 56, {'release': 2.0}) for i, n in enumerate([38, 45] + fin)] if variant == 'piano' else \
                T.strum(btn, 8, [38, 45] + fin, 56, down=True, spread_ms=45, bpm=G.bpm, opts={'release': 2.0})
    parts += [
        Part('final', fin_inst, fin_notes, gain_db=-2, chain=[soft, lambda x: fx.hpf(x, 90, 2)], sends={'plate': -12, 'hall': -14}),
        Part('final_pad', I.surge('Keys/Soft Suitcase' if variant == 'piano' else 'Pads/MKS-70 Warm Pad'),
             [(btn, 9, n, 64) for n in fin], gain_db=-16 if variant == 'piano' else -17,
             chain=[lambda x: fx.hpf(x, 200, 2), lambda x: fx.lpf(x, 4000, 2)], sends={'hall': -12}),
    ]
    return Song(name or f'v1_steady_{variant}', G, bars=end_bar + 1.0, parts=parts, sfx=[], tail_s=3.5,
                returns=returns(G.beat, plate=1.4, hall=2.4),
                bus_chains={'drums': [], 'bass': [lambda x: fx.mono_below(x, 140)],
                            'music': [lambda x: fx.comp(x, -30, 3, 40, 400, 2)]},
                master={'target_lufs': -16.0, 'ceiling_db': -1.5, 'mono_below': 110, 'glue_thresh': -20, 'soft_clip': False,
                        'tone': [('high_shelf', 6000, 3.0, 0.7)]},
                meta={'video': 1, 'style': f'steady-{variant}', 'bpm': BPM, 'final_chord_s': G.sec(btn)})
