"""Video 2 sketch C, "Riot Pop": drum-led attitude cue, 120 BPM, E minor -> E major button. Original composition.
The bold option (in the spirit of the category's attention-grabbing spots, not a copy of any song): a big live
kit with parallel distortion and room, floor-tom drive, triple-layered gang claps, distorted synth bass doubled by a
real bass, saturated guitar power stabs, brass hits on every sync point. The minor loop flips to E major on the
button, so the ending lands bright and positive.
Chords: Em | Cmaj7 | Am7 | B7sus4 (x1.5) | Cmaj7 -> D | (gap) | E (button)"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from engine.grid import Grid
from engine import theory as T, instruments as I, sfxlib

G = Grid(120, fps=30)
PROG = ['Em', 'Cmaj7', 'Am7', 'B7sus4', 'Em', 'Cmaj7']

def build(sync=None, name='v2c_riot_pop'):
    S = dict(V2_SYNC, **(sync or {}))
    B = lambda s: G.beats_at(s)
    gap, btn, end = B(S['gap']), B(S['button']), B(S['end'])
    bens = [B(t) for t in S['benefits']]; build0 = bens[-1]; prices = [B(S['price1']), B(S['price2'])]
    def chord_at(beat):
        if beat >= build0: return 'Cmaj7' if beat < build0 + 1.5 else 'D'
        return PROG[int(beat // 4) % 6]
    parts = []
    # ---------------- drums (Big Rusty, CC0): kick 1, 2.5, 3(+); snare 2 & 4; floor tom 8ths; gang claps; tambourine
    k, sn, tom, cl, tb = [], [], [], [], []
    for bar in range(int(gap // 4) + 1):
        o = bar * 4
        k += T.grid('x.....x.x.....x.' if bar % 2 == 0 else 'x.....x.x...x...', I.KICK, 118, start=o)
        sn += T.grid('....X.......X...', I.SNARE, 112, start=o)
        tom += [(o + i * 0.5, 0.2, I.TOM_LO, 96 + (16 if i % 2 == 0 else 0)) for i in range(8)]
        cl += [(o + 1, 0.2, 60, 118), (o + 3, 0.2, 60, 120)]
        tb += [(o + i * 0.5, 0.2, 60, 70 + (16 if i % 2 else 0)) for i in range(8)]
    trim = lambda L: [n for n in L if n[0] < build0]
    k = [n for n in k if n[0] < gap and (n[0] < build0 or n[0] % 1 == 0)]
    roll = [(build0 + i * 0.5, 0.1, I.SNARE, 92) for i in range(4)] + [(build0 + 2 + i * 0.25, 0.1, I.SNARE, 96 + i * 3) for i in range(int((gap - build0 - 2) * 4))]
    tomfill = [(build0 + 2 + i * 0.25, 0.2, [I.TOM_MID, I.TOM_MID, I.TOM_LO, I.TOM_LO][i % 4], 110) for i in range(int((gap - build0 - 2) * 4))]
    hum = dict(ms=4, vel=6, bpm=G.bpm)
    parts += [
        Part('kick', I.kit(I.RUSTY, seed=101), T.humanize(k, seed=101, ms=2, vel=4, bpm=G.bpm), bus='drums', gain_db=0,
             chain=[lambda x: fx.eq(x, [('peak', 60, 4, 1.0), ('peak', 350, -4, 1.2), ('peak', 3500, 4, 1.0)])]),
        Part('snare', I.kit(I.RUSTY, seed=102), T.humanize(trim(sn) + roll, seed=102, **hum), bus='drums', gain_db=-1,
             chain=[lambda x: fx.hpf(x, 120, 2)], sends={'room': -4, 'plate': -12}),
        Part('floortom', I.kit(I.UNRULY, seed=103), T.humanize(trim(tom) + tomfill, seed=103, **hum), bus='drums', gain_db=-7,
             chain=[lambda x: fx.hpf(x, 60, 2), lambda x: fx.eq(x, [('peak', 400, -3, 1.0)])], sends={'room': -8}),
        Part('claps1', I.claps(seed=104), T.humanize(trim(cl), seed=104, ms=5, vel=4, bpm=G.bpm), bus='drums', gain_db=-6, pan=-0.3,
             chain=[lambda x: fx.hpf(x, 300, 2)], sends={'room': -6}),
        Part('claps2', I.claps(seed=105), T.humanize([(n[0] + 0.02, 0.2, 61, 112) for n in trim(cl)], seed=105, ms=6, vel=4, bpm=G.bpm),
             bus='drums', gain_db=-8, pan=0.35, chain=[lambda x: fx.hpf(x, 300, 2)], sends={'room': -6}),
        Part('claps3', I.claps(seed=106), T.humanize([(n[0] - 0.012, 0.2, 60, 108) for n in trim(cl)], seed=106, ms=6, vel=4, bpm=G.bpm),
             bus='drums', gain_db=-10, chain=[lambda x: fx.hpf(x, 400, 2)], sends={'plate': -8}),
        Part('tamb', I.tambourine(seed=107), T.humanize(trim(tb), seed=107, **hum), bus='drums', gain_db=-15, pan=0.45,
             chain=[lambda x: fx.hpf(x, 700, 2)]),
    ]
    # ---------------- riff: distorted FM bass + real bass, original 8th-note figure following the chords
    figs = {'Em': [0, None, 0, 3, None, 0, 5, 3], 'Cmaj7': [0, None, 0, 4, None, 0, 7, 4], 'Am7': [0, None, 0, 3, None, 0, 7, 10],
            'B7sus4': [0, None, 0, 5, None, 7, 10, 12], 'D': [0, 0, 0, 0, 0, 0, 0, 0]}
    rb = []
    for bar in range(int(gap // 4) + 1):
        o = bar * 4
        for i in range(8):
            b = o + i * 0.5
            if b >= gap: break
            c = chord_at(b); f = figs.get(c, figs['Em'])[i]
            if f is None: continue
            rb.append((b, 0.42, T.bass_note(c, 28, 39) + f, 112 if i % 2 == 0 else 98))
    parts += [
        Part('bass_fm', I.surge('Basses/Distorted FM'), rb, bus='bass', gain_db=-12, chain=[lambda x: fx.lpf(x, 3500, 2)]),
        Part('bass_real', I.bass_pick(seed=108), rb, bus='bass', gain_db=-6, chain=[lambda x: fx.saturate(x, 8, 0.6, 0.1),
             lambda x: fx.parallel_sat_bass(x, mix_db=-6)], render_opts={'release': 0.08}),
    ]
    # ---------------- guitar power stabs (Black And Green, CC0) through a drive + cab-ish filter
    gs = []
    for bar in range(int(gap // 4) + 1):
        o = bar * 4
        for r in (0, 1.5, 2.5, 3.0):
            b = o + r
            if b >= gap: continue
            root = T.bass_note(chord_at(b), 40, 51)
            gs += T.strum(b, 0.35, [root, root + 7, root + 12], 108, down=True, spread_ms=6, bpm=G.bpm)
    amp = lambda x: fx.lpf(fx.hpf(fx.saturate(x, 18, 1.0, 0.05), 110, 2), 5200, 2)
    parts += [
        Part('gtr_L', I.gtr_twang(seed=109), gs, gain_db=-14, pan=-0.6, chain=[amp, lambda x: fx.eq(x, [('peak', 2500, -2, 0.9)])],
             render_opts={'release': 0.06}),
        Part('gtr_R', I.gtr_twang(seed=110), T.humanize(gs, seed=110, ms=6, vel=4, bpm=G.bpm), gain_db=-14, pan=0.6,
             chain=[amp, lambda x: fx.eq(x, [('peak', 2500, -2, 0.9)])], render_opts={'release': 0.06}),
    ]
    # ---------------- brass hits on every sync point (VSCO 2 CE trumpets + trombones, CC0) + synth brass polish
    tr, tbn, sb = [], [], []
    for hb in prices + bens:
        c = chord_at(hb); v = T.voicing(c, 64, 79)
        tr += [(hb, 0.3, n, 122) for n in v[-3:]]; tbn += [(hb, 0.35, n, 118) for n in T.voicing(c, 46, 60)[:3]]
        sb += [(hb, 0.3, n, 110) for n in v]
    parts += [
        Part('trumpets', I.brass('TrumpetStac'), tr, gain_db=-10, pan=0.15, chain=[lambda x: fx.hpf(x, 250, 2)], sends={'room': -8, 'hall': -14}),
        Part('trombones', I.brass('TromboneStac'), tbn, gain_db=-10, pan=-0.15, chain=[lambda x: fx.hpf(x, 90, 2)], sends={'room': -8}),
        Part('synthbrass', I.surge('Brass/OB-8 Jump'), sb, gain_db=-18, chain=[lambda x: fx.hpf(x, 300, 2)]),
    ]
    # ---------------- button: E MAJOR (Picardy lift) — strum, brass, crash, impact; pad under the end card
    eb = [40, 47, 52, 56, 59, 64]
    parts += [
        Part('btn_gtr', I.gtr_twang(seed=111), T.strum(btn, 8, eb, 120, down=True, spread_ms=22, bpm=G.bpm), gain_db=-10,
             chain=[amp], sends={'hall': -10}, render_opts={'release': 1.2}),
        Part('btn_trumpet', I.brass('TrumpetStac'), [(btn, 0.7, n, 127) for n in [68, 71, 76]], gain_db=-3, sends={'hall': -6}),
        Part('btn_trombone', I.brass('TromboneStac'), [(btn, 0.8, n, 127) for n in [52, 56, 59]], gain_db=-3, sends={'hall': -6}),
        Part('btn_pad', I.surge('Pads/Bright'), [(btn, end - btn - 0.5, n, 84) for n in [56, 59, 64, 68, 71]], gain_db=-21,
             chain=[lambda x: fx.hpf(x, 250, 2)], sends={'hall': -10}),
        Part('btn_bass', I.bass_pick(seed=112), [(btn, 4.0, 28, 124, {'release': 1.0})], bus='bass', gain_db=-5,
             chain=[lambda x: fx.parallel_sat_bass(x)]),
        Part('btn_kit', I.kit(I.RUSTY, seed=113), [(btn, 0.3, I.KICK, 127), (btn, 0.3, I.CRASH, 124), (btn, 0.3, I.SNARE, 120)],
             bus='drums', gain_db=2, sends={'hall': -10, 'room': -6}),
    ]
    sfx = []
    im, ims = sfxlib.impact(28); sfx.append(Sfx('impact_f0', im, S['impact'], ims, gain_db=-6))
    for i, t in enumerate(S['benefits']):
        sfx += hit(t, ['whoosh-fast-hard', 'whoosh-medium-hard', 'whoosh-fast-hard'][i], ['pop-large-in', 'pop-large-in', 'pop-large-in'][i],
                   whoosh_db=-8, pop_db=-7, pan=[0.3, -0.3, 0.0][i])
    rc, rcs = sfxlib.reverse_crash(S['button'] - S['gap'] + G.beat * 2); sfx.append(Sfx('rev_crash', rc, S['button'] - 0.005, rcs, gain_db=-7))
    im2, ims2 = sfxlib.impact(28); sfx.append(Sfx('impact_button', im2, S['button'], ims2, gain_db=-4, send_hall_db=-12))
    for t in (S['price1'], S['price2']):
        a, s_ = sfxlib.wz('pop-medium-in'); sfx.append(Sfx('price_pop', a, t, s_, gain_db=-9))
    t_gap, t_btn = S['gap'], S['button']
    drum_bus = lambda x: fx.mute(x + fx.lpf(fx.saturate(fx.hpf(x, 80, 2), 16, 1.0), 9000, 2) * fx.db(-9), t_gap, t_btn)   # parallel dirt
    return Song(name, G, bars=end / 4 + 0.01, parts=parts, sfx=sfx, tail_s=3.0,
                returns=returns(G.beat, plate=1.1, hall=2.6, hall_size=30),
                bus_chains={'drums': [lambda x: fx.comp(x, -16, 4, 6, 90, 3), drum_bus],
                            'bass': [lambda x: fx.mono_below(x, 140), lambda x: fx.mute(x, t_gap, t_btn)],
                            'music': [lambda x: fx.mute(x, t_gap, t_btn)]},
                sfx_duck_db=2.0,
                master={'target_lufs': -14.0, 'ceiling_db': -1.0, 'mono_below': 110, 'glue_thresh': -12,
                        'tone': [('high_shelf', 9000, 1.5, 0.7)]},
                meta={'video': 2, 'sync_s': S, 'frames_per_beat': G.frames_per_beat()})

if __name__ == '__main__':
    finish(build(), -14.0)
