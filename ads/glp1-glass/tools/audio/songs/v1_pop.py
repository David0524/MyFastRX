"""Video 1, round 3 (client: soft bed "sounds like a memorial service"; first bed "too punchy"): upbeat, warm,
optimistic feel-good pop with a light groove that never fights the VO. Three contrasting styles, all original:
  A "Acoustic sunshine"  110.34 BPM, G major: strummed acoustic guitar, claps on 2&4, felt kick, shaker, round bass
  B "Light indie pop"    117.24 BPM, D major: warm EP chords, picked bass, soft snaps/claps, closed hats, muted-guitar hook
  C "Feel-good upbeat"   117.24 BPM, A major: clean electric offbeat chops + bright piano, four-on-the-floor felt kick,
                         claps, offbeat hats, bouncier bass (a little more energy, still not punchy)
Tempi are chosen so the button (end card, 17.40 s) lands on a strong beat: A beat 32 (bar 8 downbeat), B/C beat 34
(bar 8, beat 3). Hooks only inside the measured VO gaps (seconds), on an un-ducked bus. No chimes/glock/bells,
no crashes/risers/impacts under the lines; bright overall (no 8 kHz dip)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from engine.grid import Grid
from engine import theory as T, instruments as I
from engine.mix import Inst

BUTTON_S = 17.40
GAPS_S = [(4.12, 4.52), (6.02, 6.62), (8.57, 9.37), (15.27, 15.83)]     # between VO lines (final cut)

STYLES = {
 'A': dict(title='Acoustic sunshine', bpm=110.34, prog=['G', 'D/F#', 'Em7', 'Cadd9', 'G', 'D', 'Cadd9', 'Dsus4'],
           button='Gadd9', scale=[67, 69, 71, 74, 76, 79, 81]),
 'B': dict(title='Light indie pop', bpm=117.24, prog=['Dmaj7', 'Bm7', 'Gmaj7', 'A6', 'Dmaj7', 'Bm7', 'Gmaj7', 'A6', 'Em7'],
           button='D6/9', scale=[66, 69, 71, 73, 74, 76, 78]),
 'C': dict(title='Feel-good upbeat', bpm=117.24, prog=['A', 'E/G#', 'F#m7', 'Dadd9', 'A', 'E', 'Dadd9', 'Esus4', 'E'],
           button='A6/9', scale=[69, 71, 73, 76, 78, 80, 81]),
}

def gtr_acoustic(seed=8): return Inst('sfz', 'shinyguitar/Shinyguitar/Programs/main.sfz', {'seed': seed, 'cc': {100: 127}})

def build(style='A', name=None, duck_key=None):
    st = STYLES[style]; G = Grid(st['bpm'], fps=30, swing=0.0 if style != 'A' else 0.02)
    btn = int(round(BUTTON_S / G.beat)); prog = st['prog']; end_beats = btn + 3 / G.beat * 1.0
    chord_at = lambda b: prog[min(int(b // 4), len(prog) - 1)]
    before = lambda L: [n for n in L if n[0] < btn - 0.02]
    parts = []; hum = dict(ms=6, vel=6, bpm=G.bpm)
    bars = int(btn // 4) + 1
    # ------------------------------------------------ drums: felt kick, claps/snaps on 2 & 4, shaker or hats
    k, cl, hh, sh = [], [], [], []
    for bar in range(bars):
        o = bar * 4
        if style == 'C': k += [(o + b, 0.2, I.KICK, 96 if b % 2 == 0 else 84) for b in range(4)]
        elif style == 'A': k += T.grid('x.......x.x.....', I.KICK, 92, start=o)
        else: k += T.grid('x......x..x.....', I.KICK, 92, start=o)
        cl += [(o + 1, 0.2, 60 if style != 'B' else 61, 100), (o + 3, 0.2, 60 if style != 'B' else 61, 104)]
        if style == 'A': sh += [(o + i * 0.25, 0.2, 62 if i % 2 else 60, 66 if i % 2 else 80) for i in range(16)]
        if style == 'B': hh += [(o + i * 0.5, 0.1, I.HAT_CL, 62 + (10 if i % 2 else 0)) for i in range(8)]
        if style == 'C':
            hh += [(o + b + 0.5, 0.3, I.HAT_OPEN, 70) for b in range(4)]
            sh += [(o + i * 0.25, 0.2, 62 if i % 2 else 60, 60 if i % 2 else 72) for i in range(16)]
    k, cl, hh, sh = before(k), before(cl), before(hh), before(sh)
    felt = lambda x: fx.eq(fx.lpf(x, 3500, 2), [('peak', 60, 3, 1.0), ('peak', 350, -4, 1.2)])
    parts += [
        Part('kick', I.kit(seed=301), T.humanize(k, seed=301, ms=3, vel=4, bpm=G.bpm), bus='drums', gain_db=-2, chain=[felt]),
        Part('claps', I.claps(seed=302), T.humanize(cl, seed=302, ms=4, vel=5, bpm=G.bpm), bus='drums', gain_db=-9 if style != 'B' else -10,
             chain=[lambda x: fx.hpf(x, 350, 2)], sends={'plate': -10}),
    ]
    if sh: parts.append(Part('shaker', I.shaker_small(seed=303), T.humanize(sh, seed=303, **hum), bus='drums', gain_db=-16, pan=0.4,
                             chain=[lambda x: fx.hpf(x, 800, 2)]))
    if hh: parts.append(Part('hats', I.kit(I.HATPHAT, seed=304), T.humanize(hh, seed=304, **hum), bus='drums', gain_db=-15, pan=-0.25,
                             chain=[lambda x: fx.hpf(x, 600, 2)]))
    # ------------------------------------------------ bass: round, simple, on the chord roots
    bn = []
    for bar in range(bars):
        o = bar * 4; r = T.bass_note(chord_at(o), 31, 43)
        pat = {'A': [(0, 1.4, 0), (1.5, 0.45, 0), (2, 0.9, 7), (3, 0.9, 0)],
               'B': [(0, 0.9, 0), (1, 0.45, 0), (1.75, 0.6, 0), (2.5, 0.45, 12), (3, 0.9, 7)],
               'C': [(0, 0.45, 0), (0.5, 0.4, 12), (1.5, 0.45, 0), (2, 0.45, 0), (2.5, 0.4, 12), (3.5, 0.4, 7)]}[style]
        bn += [(o + b, d, r + iv, 96 - (8 if b % 1 else 0)) for b, d, iv in pat]
    bn = before(bn) + [(btn, 4.0, T.bass_note(st['button'], 31, 43), 104, {'release': 1.0})]
    parts.append(Part('bass', I.bass_finger(seed=305) if style != 'B' else I.bass_pick(seed=305), T.humanize(bn, seed=305, ms=4, vel=4, bpm=G.bpm),
                      bus='bass', gain_db={'A': -1, 'B': -7, 'C': -3}[style], chain=[lambda x: fx.comp(x, -22, 3.5, 10, 140, 3), lambda x: fx.eq(x, [('low_shelf', 100, 3 if style != 'B' else 0, 0.7)]), lambda x: fx.parallel_sat_bass(x, mix_db=-9)],
                      render_opts={'release': 0.12}))
    # ------------------------------------------------ main harmony
    prev = None; harm = []
    if style == 'A':      # strummed acoustic: D . D U . U D U  (16ths), downstrokes accented
        pat = [(0, 1), (1, 1), (1.5, 0), (2.5, 0), (3, 1), (3.5, 0)]
        for bar in range(bars):
            o = bar * 4; v = T.voicing(chord_at(o), 52, 71, prev); prev = v
            low = T.bass_note(chord_at(o), 40, 52)
            for b, down in pat:
                notes = ([low] if down else []) + v
                harm += T.strum(o + b, 0.45 if down else 0.3, notes, 84 if down else 70, down=bool(down), spread_ms=16, bpm=G.bpm)
        parts.append(Part('acoustic', gtr_acoustic(seed=306), T.humanize(before(harm), seed=306, ms=4, vel=4, bpm=G.bpm), gain_db=-3, pan=-0.2,
                          chain=[lambda x: fx.hpf(x, 110, 2), lambda x: fx.eq(x, [('peak', 250, -3, 1.0), ('peak', 2500, -2, 0.8), ('high_shelf', 7000, 3, 0.7)])],
                          sends={'plate': -18}, render_opts={'release': 0.15}))
        dbl = T.humanize(before(harm), seed=307, ms=10, vel=6, bpm=G.bpm)          # second take, panned right (double-tracked)
        parts.append(Part('acoustic_dbl', gtr_acoustic(seed=307), dbl, gain_db=-7, pan=0.45,
                          chain=[lambda x: fx.hpf(x, 200, 2), lambda x: fx.eq(x, [('peak', 2500, -2, 0.8), ('high_shelf', 7000, 3, 0.7)])],
                          render_opts={'release': 0.15}))
    elif style == 'B':    # warm EP chords, syncopated, plus a muted-guitar 8th pulse
        for bar in range(bars):
            o = bar * 4; v = T.voicing(chord_at(o), 57, 74, prev); prev = v
            for b, d in [(0, 1.4), (1.5, 0.4), (2.5, 1.3)]:
                harm += [(o + b, d, n, 78 if b == 0 else 70) for n in v]
        parts.append(Part('ep', I.surge('Keys/EP 2'), T.perform(before(harm), G.bpm, seed=308, roll_ms=(4, 12), vel=6), gain_db=-6, pan=-0.15,
                          chain=[lambda x: fx.hpf(x, 180, 2), lambda x: fx.eq(x, [('peak', 450, -4, 0.9), ('high_shelf', 5000, 3, 0.7)]),
                                 lambda x: fx.width(fx.haas(x, 11), 1.5)],
                          sends={'plate': -16, 'delay': -24}))
        gm = []
        for bar in range(bars):
            o = bar * 4; r = T.bass_note(chord_at(o), 40, 51) + 12
            gm += [(o + i * 0.5, 0.2, r if i % 4 else r + 7, 70 + (10 if i % 2 == 0 else 0)) for i in range(8)]
        parts.append(Part('gtr_muted', I.gtr_muted(seed=309), T.humanize(before(gm), seed=309, ms=4, vel=5, bpm=G.bpm), gain_db=-10, pan=0.45,
                          chain=[lambda x: fx.hpf(x, 250, 2)]))
    else:                 # clean electric offbeat chops + bright piano on the downbeats
        ch, pn = [], []
        for bar in range(bars):
            o = bar * 4; v = T.voicing(chord_at(o), 59, 76, prev); prev = v
            for b in (0.5, 1.5, 2.5, 3.5): ch += T.strum(o + b, 0.22, v, 82, down=(b in (0.5, 2.5)), spread_ms=7, bpm=G.bpm)
            pn += [(o, 1.8, n + 12, 72) for n in v[1:]] + [(o + 2.75, 1.0, n + 12, 64) for n in v[1:]]
        parts += [
            Part('gtr_chops', I.gtr_clean(seed=310), T.humanize(before(ch), seed=310, ms=3, vel=4, bpm=G.bpm), gain_db=-6, pan=-0.35,
                 chain=[lambda x: fx.hpf(x, 200, 2), lambda x: fx.eq(x, [('peak', 2600, -2, 0.9), ('high_shelf', 7000, 3, 0.7)])],
                 sends={'plate': -18}, render_opts={'release': 0.1}),
            Part('piano', I.piano_yamaha(seed=311), T.perform(before(pn), G.bpm, seed=311, roll_ms=(5, 14), vel=6), gain_db=-9, pan=0.3,
                 chain=[lambda x: fx.hpf(x, 250, 2), lambda x: fx.eq(x, [('peak', 3000, -2, 1.0)])], sends={'plate': -16}),
        ]
    # ------------------------------------------------ hooks: short bright phrases only inside the VO gaps (un-ducked bus)
    sc = st['scale']; hook = []
    shapes = [[2, 4, 5], [5, 4, 2], [0, 2, 4, 5], [4, 2]]
    for (a, b), shp in zip(GAPS_S, shapes):
        b0 = np.ceil(G.beats_at(a) * 4) / 4; b1 = G.beats_at(b)
        step = 0.25 if (b1 - b0) < 1.0 else 0.5
        n = max(1, min(len(shp), int((b1 - b0) // step)))
        for i in range(n):
            dur = step if i < n - 1 else max(step, b1 - (b0 + i * step))
            hook.append((b0 + i * step, dur * 0.95, sc[shp[i]], 84 + (6 if i == n - 1 else 0)))
    hook_inst = {'A': I.piano_yamaha(seed=312), 'B': I.gtr_clean(seed=312), 'C': I.piano_yamaha(seed=312)}[style]
    parts.append(Part('hook', hook_inst, T.humanize(hook, seed=312, ms=3, vel=4, bpm=G.bpm), bus='hook', gain_db=-6 if style != 'B' else -4, pan=0.1,
                      chain=[lambda x: fx.hpf(x, 300, 2), lambda x: fx.lpf(x, 9000, 2)], sends={'plate': -12, 'delay': -20},
                      render_opts={'release': 0.25}))
    # ------------------------------------------------ button: clean resolving chord, soft kick, ring-out under the end card
    vb = T.voicing(st['button'], 55, 76); low = T.bass_note(st['button'], 40, 52)
    btn_main = {'A': gtr_acoustic(seed=313), 'B': I.surge('Keys/EP 2'), 'C': I.gtr_clean(seed=313)}[style]
    btn_notes = T.strum(btn, 6, [low] + vb, 92, down=True, spread_ms=30, bpm=G.bpm, opts={'release': 1.5}) if style != 'B' else \
                [(btn + 0.02 * i, 6, n, 84) for i, n in enumerate(vb)]
    parts += [
        Part('btn_main', btn_main, btn_notes, gain_db=-4, chain=[lambda x: fx.hpf(x, 120, 2)], sends={'plate': -12, 'hall': -14}),
        Part('btn_piano', I.piano_yamaha(seed=314), [(btn + 0.03 * i, 7, n + 12, 70, {'release': 1.5}) for i, n in enumerate(vb[1:])], gain_db=-10,
             chain=[lambda x: fx.hpf(x, 200, 2)], sends={'hall': -12}),
        Part('btn_kick', I.kit(seed=315), [(btn, 0.3, I.KICK, 96)], bus='drums', gain_db=-6, chain=[felt]),
        Part('btn_clap', I.claps(seed=316), [(btn, 0.3, 60, 96)], bus='drums', gain_db=-12, sends={'hall': -10}),
    ]
    return Song(name or f'v1_pop_{style}', G, bars=btn / 4 + 0.8, parts=parts, sfx=[], tail_s=3.6,
                returns=returns(G.beat, plate=1.1, hall=2.2, delay_frac=0.75, delay_fb=0.25),
                bus_chains={'drums': [lambda x: fx.comp(x, -20, 2.5, 15, 140, 1.5)], 'bass': [lambda x: fx.mono_below(x, 140)],
                            'music': [lambda x: fx.eq(x, [('peak', 300, -1.5, 0.9), ('peak', 2500, -1.5, 0.8)])]},
                duck_key=duck_key, duck_exclude=['hook'],
                duck={'depth_db': 9, 'mid_extra_db': 4, 'thresh_db': -45, 'knee_db': 10, 'attack_ms': 60, 'release_ms': 450, 'hold_ms': 200, 'lookahead_ms': 60},
                master={'target_lufs': -16.0, 'ceiling_db': -1.5, 'mono_below': 110, 'glue_thresh': -18,
                        'tone': [('high_shelf', 9000, 2.0, 0.7)]},
                meta={'video': 1, 'style': style, 'title': st['title'], 'button_beat': btn, 'button_s': G.sec(btn)})
