"""Video 1 sketch B, "Kitchen Keys": warm neo-soul pop bed, 100 BPM, swung 16ths, F major. Original composition.
Keys-led and softer than A: Rhodes-style EP alone under the reveal line, then upright piano comping, brushed kit,
round bass and finger snaps from the lift; vibraphone answers in the gaps; F6/9 button with a vibes ring.
Chords: Bbmaj9 | Am7 | Dm9 | Gm7 C7sus4 | Bbmaj9 | Am7 | Gm9 C9sus4 | F6/9 (button)"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from engine.grid import Grid
from engine import theory as T, instruments as I, sfxlib

G = Grid(100, fps=30, swing=0.09)
PROG = ['Bbmaj9', 'Am7', 'Dm9', 'Gm7', 'Bbmaj9', 'Am7', 'Gm9']
SECOND = {3: 'C7sus4', 6: 'C7sus4'}

def build(lift_beat=4, gap_beats=(4.5, 11.0, 17.75, 21.0), button_beat=26, name='v1b_kitchen_keys', duck_key=None):
    parts = []; nb = int(button_beat // 4) + (1 if button_beat % 4 else 0)
    def chord_at(beat):
        bar = int(beat // 4)
        if bar in SECOND and beat % 4 >= 2: return SECOND[bar]
        return PROG[min(bar, len(PROG) - 1)]
    # ---- brushed kit
    k, sn, hh, snap, tb = [], [], [], [], []
    for bar in range(nb):
        o = bar * 4
        if o >= button_beat: break
        k += T.grid('x......x..x.....' if bar % 2 == 0 else 'x.........x..x..', I.KICK, 84, start=o)
        if o >= lift_beat:
            sn += T.grid('....x..g....x..g', I.SNARE, 82, start=o)
            snap += [(o + 1, 0.2, 61, 84), (o + 3, 0.2, 61, 88)]
            tb += [(o + i * 0.5, 0.2, 62, 50 + (12 if i % 2 else 0)) for i in range(8)]
        hh += T.grid('x.x.x.x.x.x.x.x.', I.HAT_CL, 58, start=o)
    k = [n for n in k if n[0] < button_beat]; hum = dict(ms=8, vel=7, bpm=G.bpm)
    parts += [
        Part('kick', I.brush_kit(seed=41), T.humanize(k, seed=41, **hum), bus='drums', gain_db=-2,
             chain=[lambda x: fx.eq(x, [('peak', 60, 4, 1.0), ('peak', 400, -4, 1.2), ('peak', 3500, 2, 1.0)])]),
        Part('brush_snare', I.brush_kit(seed=42), T.humanize(sn, seed=42, **hum), bus='drums', gain_db=-6,
             chain=[lambda x: fx.hpf(x, 180, 2)], sends={'room': -10}),
        Part('brush_hat', I.brush_kit(seed=43), T.humanize(hh, seed=43, **hum), bus='drums', gain_db=-9, pan=0.3,
             chain=[lambda x: fx.hpf(x, 400, 2)]),
        Part('snaps', I.claps(seed=44), T.humanize(snap, seed=44, ms=4, vel=4, bpm=G.bpm), bus='drums', gain_db=-11, pan=-0.15,
             chain=[lambda x: fx.hpf(x, 400, 2)], sends={'plate': -10}),
        Part('shaker', I.shaker_small(seed=50), T.humanize([(b * 0.25, 0.2, 62 if b % 2 else 60, 70 if b % 2 else 82) for b in range(int(button_beat * 4))], seed=50, ms=5, vel=6, bpm=G.bpm),
             bus='drums', gain_db=-13, pan=0.45, chain=[lambda x: fx.hpf(x, 900, 2)]),
        Part('tamb', I.tambourine(seed=45), T.humanize(tb, seed=45, **hum), bus='drums', gain_db=-16, pan=-0.5,
             chain=[lambda x: fx.hpf(x, 700, 2)]),
    ]
    # ---- bass (Baby Blue, warm), walking pickups into chord changes
    bn = []
    for bar in range(nb):
        o = bar * 4
        if o < lift_beat or o >= button_beat: continue
        r = T.bass_note(chord_at(o), 33, 45); r2 = T.bass_note(chord_at(o + 2), 33, 45)
        nxt = T.bass_note(chord_at(o + 4), 33, 45)
        bn += [(o, 1.6, r, 98), (o + 1.75, 0.25, r + 12, 70), (o + 2, 1.2, r2, 90), (o + 3.5, 0.45, nxt - 1 if nxt - 1 != r2 else nxt + 2, 80)]
    bn.append((button_beat, 3.5, 41, 104))
    parts.append(Part('bass', I.bass_babyblue(seed=46), T.humanize(bn, seed=46, ms=6, vel=5, bpm=G.bpm), bus='bass', gain_db=-6,
                      chain=[lambda x: fx.comp(x, -22, 3.5, 12, 150, 3), lambda x: fx.eq(x, [('low_shelf', 90, 4, 0.7), ('peak', 500, -3, 1.0)]),
                             lambda x: fx.parallel_sat_bass(x, mix_db=-8)],
                      render_opts={'release': 0.18}))
    # ---- EP (Surge Soft Suitcase) chords from bar 0; upright piano comping from the lift
    ep, pn, prev = [], [], None
    for bar in range(nb):
        o = bar * 4
        if o >= button_beat: break
        for half in (0, 2):
            v = T.voicing(chord_at(o + half), 57, 74, prev); prev = v
            ep += [(o + half, 1.9, n, 66) for n in v]
            if o >= lift_beat:
                pv = [n + 12 for n in v[1:]]
                pn += [(o + half + 0.75, 0.4, n, 70) for n in pv] + [(o + half + 1.5, 0.35, n, 62) for n in pv]
    epauto = [(0, 0), (lift_beat - 0.01, 0), (lift_beat, -4)]
    parts += [
        Part('ep', I.surge('Keys/Soft Suitcase'), ep, gain_db=-11, pan=-0.2, chain=[lambda x: fx.hpf(x, 200, 2),
             lambda x: fx.eq(x, [('peak', 450, -4, 0.9), ('peak', 2500, -2, 0.8), ('high_shelf', 5000, 3, 0.7)])], sends={'plate': -16}, gain_auto=epauto),
        Part('ep_tine', I.surge('Keys/DX EP'), [(n[0], n[1], n[2] + 12, n[3] - 6) for n in ep], gain_db=-16, pan=0.35,
             chain=[lambda x: fx.hpf(x, 700, 2)], sends={'delay': -20}, gain_auto=[(0, -3), (lift_beat - 0.01, -3), (lift_beat, 0)]),
        Part('piano', I.piano_yamaha(seed=47), T.humanize(pn, seed=47, ms=6, vel=6, bpm=G.bpm), gain_db=-9, pan=0.25,
             chain=[lambda x: fx.hpf(x, 200, 2), lambda x: fx.eq(x, [('peak', 500, -2, 1.0), ('peak', 3000, -2, 1.0)])],
             sends={'room': -12, 'hall': -20}, render_opts={'release': 0.25}),
    ]
    # ---- vibraphone answers in the gaps (+ ping-pong delay); button ring
    motifs = [[(0, 0.5, 72, 88), (0.5, 0.5, 77, 84), (1.0, 1.25, 81, 92)],
              [(0, 0.5, 79, 86), (0.5, 0.5, 77, 82), (1.0, 1.0, 72, 88)],
              [(0, 0.5, 74, 84), (0.5, 0.5, 76, 84), (1.0, 0.5, 77, 86), (1.5, 1.0, 81, 90)],
              [(0, 0.5, 84, 86), (0.5, 1.0, 81, 86)]]
    vib = []
    for gb, m in zip(gap_beats, motifs): vib += T.shift(m, gb)
    vib += [(button_beat + 0.02 * i, 4, n, 84) for i, n in enumerate([65, 69, 72, 74, 79])]
    parts.append(Part('vibes', I.vibes(), vib, gain_db=-7, pan=0.15, chain=[lambda x: fx.hpf(x, 300, 2)],
                      sends={'delay': -13, 'hall': -15}, render_opts={'release': 1.5}))
    # ---- button: piano spread + soft kick, pad bloom
    vb = [41, 48, 57, 62, 67, 69, 72]
    parts += [
        Part('btn_piano', I.piano_yamaha(seed=48), [(button_beat + 0.03 * i, 8, n, 86 - i * 2, {'release': 1.6}) for i, n in enumerate(vb)],
             gain_db=-6, chain=[lambda x: fx.hpf(x, 60, 2)], sends={'hall': -12}),
        Part('btn_kick', I.brush_kit(seed=49), [(button_beat, 0.3, I.KICK, 100), (button_beat, 0.3, I.RIDE, 70)], bus='drums', gain_db=-4),
        Part('end_pad', I.surge('Pads/Pad 1'), [(button_beat - 0.5, 6.0, n, 72) for n in [53, 60, 64, 69]], gain_db=-20,
             chain=[lambda x: fx.hpf(x, 200, 2)], sends={'hall': -12}),
    ]
    sfx = []
    sw = sfxlib.wz('shimmer-short-soft'); sfx.append(Sfx('lift_shimmer', sw[0], G.sec(lift_beat), sw[1], gain_db=-22))
    beat = G.beat
    return Song(name, G, bars=button_beat / 4 + 0.75, parts=parts, sfx=sfx, tail_s=3.2,
                returns=returns(beat, plate=1.0, hall=2.4),
                bus_chains={'drums': [lambda x: fx.comp(x, -22, 2.5, 25, 160, 1.5)],
                            'bass': [lambda x: fx.mono_below(x, 140)],
                            'music': [lambda x: fx.eq(x, [('peak', 420, -2.5, 0.8), ('high_shelf', 1800, 4.0, 0.7)])]},
                duck_key=duck_key, duck={'depth_db': 9, 'mid_extra_db': 4, 'thresh_db': -45, 'knee_db': 10, 'attack_ms': 40, 'release_ms': 350},
                master={'target_lufs': -16.0, 'ceiling_db': -1.5, 'mono_below': 110, 'glue_thresh': -18,
                        'tone': [('low_shelf', 90, 1.0, 0.7), ('peak', 4500, 3.0, 0.6), ('high_shelf', 9000, 2.0, 0.7)]},
                meta={'video': 1, 'sync_beats': {'lift': lift_beat, 'gaps': gap_beats, 'button': button_beat},
                      'sync_s': {'lift': G.sec(lift_beat), 'button': G.sec(button_beat)}})

if __name__ == '__main__':
    run_v1(build)
