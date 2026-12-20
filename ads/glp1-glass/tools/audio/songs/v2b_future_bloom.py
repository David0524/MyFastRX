"""Video 2 sketch B, "Future Bloom": future-bass / pop hybrid, 120 BPM with a half-time groove, D major. Original
composition. Wide layered supersaw chords chopped in 16th-note rhythms and pumped, a pitch-bend bloom into each
phrase, choir-ish synth chops answering the prices, 808-style sub, half-time kick/snare with hat rolls.
Same sync contract as sketch A (impact 0, price accents, three benefit hits, build -> one-beat gap -> button).
Chords: Gmaj9 | A6sus4 | F#m7 | Bm9 | Gmaj9 | A6sus4 | Em9 -> A7sus4 | D6/9 (button)"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from engine.grid import Grid
from engine import theory as T, instruments as I, sfxlib

G = Grid(120, fps=30)
PROG = ['Gmaj9', 'A6', 'F#m7', 'Bm9', 'Gmaj9', 'A6']

def build(sync=None, name='v2b_future_bloom'):
    S = dict(V2_SYNC, **(sync or {}))
    B = lambda s: G.beats_at(s)
    gap, btn, end = B(S['gap']), B(S['button']), B(S['end'])
    bens = [B(t) for t in S['benefits']]; build0 = bens[-1]; prices = [B(S['price1']), B(S['price2'])]
    def chord_at(beat):
        if beat >= build0: return 'Em9' if beat < build0 + 2 else 'A7sus4'
        return PROG[int(beat // 4) % 6]
    parts = []
    # ---------------- half-time drums: kick 1 + "a" of 2, snare(+clap) on 3, hats 8ths with triplet rolls
    k, sn, cl, hh = [], [], [], []
    for bar in range(int(gap // 4) + 1):
        o = bar * 4
        k += [(o, 0.2, I.KICK, 120), (o + 1.75, 0.2, I.KICK, 104), (o + 2.5, 0.2, I.KICK, 96)] if bar % 2 else \
             [(o, 0.2, I.KICK, 120), (o + 1.75, 0.2, I.KICK, 104)]
        sn.append((o + 2, 0.2, I.SNARE, 118)); cl.append((o + 2, 0.2, 60, 116))
        hh += [(o + i * 0.5, 0.1, I.HAT_CL, 70 + (14 if i % 2 == 0 else 0)) for i in range(8)]
        if bar % 2 == 1: hh += [(o + 3.5 + j / 6, 0.05, I.HAT_CL, 60 + j * 6) for j in range(3)]   # triplet roll
    k = [n for n in k if n[0] < build0 or n[0] < gap and n[0] % 4 == 0]
    sn = [n for n in sn if n[0] < build0]; cl = [n for n in cl if n[0] < build0]; hh = [n for n in hh if n[0] < gap]
    roll = [(build0 + i * 0.25, 0.1, I.SNARE, 60 + i * 3) for i in range(int((gap - build0) * 4))]
    parts += [
        Part('kick', I.kit(I.RUSTY, seed=91), k, bus='drums', gain_db=0,
             chain=[lambda x: fx.eq(x, [('peak', 50, 4, 1.0), ('peak', 280, -5, 1.2), ('peak', 5000, 3, 1.0)]), lambda x: fx.saturate(x, 5)]),
        Part('snare', I.kit(I.RUSTY, seed=92), sn, bus='drums', gain_db=-3, chain=[lambda x: fx.hpf(x, 150, 2), lambda x: fx.saturate(x, 3)],
             sends={'plate': -4}),
        Part('clap', I.claps(seed=93), cl, bus='drums', gain_db=-5, chain=[lambda x: fx.hpf(x, 300, 2)], sends={'plate': -5}),
        Part('hats', I.kit(I.HATPHAT, seed=94), T.humanize(hh, seed=94, ms=2, vel=4, bpm=G.bpm), bus='drums', gain_db=-8, pan=0.2,
             chain=[lambda x: fx.hpf(x, 600, 2), lambda x: fx.eq(x, [('high_shelf', 9000, 3, 0.7)])]),
        Part('roll', I.kit(I.RUSTY, seed=95), roll, bus='drums', gain_db=-7, chain=[lambda x: fx.hpf(x, 200, 2)], sends={'plate': -8}),
    ]
    # ---------------- supersaw chords: 16th-note chop rhythm, two layers, pitch bloom into bars 0, 4, 8 ...
    rhythm = [0, 0.75, 1.5, 2.0, 2.75, 3.5]
    ch, prev = [], None
    for bar in range(int(gap // 4) + 1):
        o = bar * 4
        for r in rhythm:
            b = o + r
            if b >= gap: continue
            v = T.voicing(chord_at(b), 62, 81, prev, spread=True); prev = v
            ch += [(b, 0.6 if r in (0, 2.0) else 0.4, n, 112) for n in v] + [(b, 0.6, v[0] - 12, 96)]
    for hb in bens + prices:
        v = T.voicing(chord_at(hb), 66, 85, spread=True); ch += [(hb, 0.9, n, 124) for n in v]
    # pitch bloom: bend up from -2 semis over the last half-beat before each 4-bar phrase and the button
    pbend = []
    for tgt in [16, btn]:
        for i in range(8): pbend.append((tgt - 1.0 + i * 0.125, int(-8191 * (1 - i / 8) ** 2)))
        pbend.append((tgt, 0))
    parts += [
        Part('saw_a', I.surge('Polysynths/Uni Saw FB'), ch, gain_db=-8, chain=[lambda x: fx.hpf(x, 250, 2), lambda x: fx.width(x, 1.5),
             lambda x: fx.eq(x, [('peak', 2800, -2, 0.8), ('high_shelf', 8000, 2, 0.7)])],
             sends={'hall': -12}, pump={'depth_db': 10, 'release_ms': 260}, pitchbend=pbend),
        Part('saw_b', I.surge('Polysynths/Anthemish 3'), [n for n in ch if n[2] >= 62], gain_db=-16,
             chain=[lambda x: fx.hpf(x, 400, 2), lambda x: fx.haas(x, 14)], pump={'depth_db': 10, 'release_ms': 260}, pitchbend=pbend),
    ]
    # ---------------- 808 sub (long notes, saturated for phones)
    sb = []
    for bar in range(int(gap // 4) + 1):
        o = bar * 4
        for b, d in [(0, 1.6), (1.75, 0.6), (2.5, 1.2)]:
            if o + b < gap: sb.append((o + b, min(d, gap - o - b), T.bass_note(chord_at(o + b), 26, 37), 118))
    parts += [
        Part('sub808', I.surge('Basses/Sub 2'), sb, bus='bass', gain_db=-8, chain=[lambda x: fx.parallel_sat_bass(x, drive_db=18, mix_db=-1)],
             pump={'depth_db': 6, 'release_ms': 180}),
        Part('bass_body', I.bass_pick(seed=98), [(n[0], n[1], n[2] + 12, 96) for n in sb], bus='bass', gain_db=-13,
             chain=[lambda x: fx.hpf(x, 100, 2), lambda x: fx.saturate(x, 6)], render_opts={'release': 0.1}, pump={'depth_db': 6, 'release_ms': 180}),
    ]
    # ---------------- choir chops answering the prices + glock sparkle
    chop = []
    for pb in prices:
        chop += T.shift([(0, 0.25, 78, 110), (0.5, 0.25, 81, 104), (0.75, 0.5, 83, 112), (1.5, 0.25, 81, 100), (2.0, 0.75, 78, 108),
                         (3.0, 0.25, 76, 96), (3.25, 0.25, 78, 100), (3.5, 1.0, 74, 106)], pb)
    parts += [
        Part('chops', I.surge('Polysynths/Poly Ahhs'), chop, gain_db=-8, pan=0.1, chain=[lambda x: fx.hpf(x, 400, 2)],
             sends={'delay': -10, 'hall': -14}),
        Part('glock', I.glock(), [(n[0], 1.0, n[2], 70) for n in chop[::2]], gain_db=-22, pan=-0.25, chain=[lambda x: fx.hpf(x, 1500, 2)],
             sends={'hall': -12}),
    ]
    # ---------------- button: D6/9 wide, sub, impact, long bloom pad
    vb = [50, 57, 62, 64, 66, 71, 74, 78]
    parts += [
        Part('btn_saw', I.surge('Polysynths/Uni Saw FB'), [(btn, 3.0, n, 118) for n in vb], gain_db=-9,
             chain=[lambda x: fx.hpf(x, 200, 2), lambda x: fx.width(x, 1.5)], sends={'hall': -6},
             gain_auto=[(btn, 0), (btn + 2.5, 0), (btn + 6, -30)]),
        Part('btn_pad', I.surge('Pads/Sawteeth'), [(btn, end - btn - 0.5, n, 90) for n in [62, 66, 69, 71, 76]], gain_db=-17,
             chain=[lambda x: fx.hpf(x, 300, 2)], sends={'hall': -8}),
        Part('btn_glock', I.glock(), [(btn + 0.25 * i, 2.0, n, 80) for i, n in enumerate([74, 78, 81, 86])], gain_db=-18,
             sends={'hall': -10}),
        Part('btn_sub', I.surge('Basses/Sub 2'), [(btn, 6.0, 26, 124)], bus='bass', gain_db=-6, chain=[lambda x: fx.parallel_sat_bass(x)],
             gain_auto=[(btn, 0), (btn + 1.0, 0), (btn + 5.5, -40), (btn + 6, -90)]),
        Part('btn_kit', I.kit(I.RUSTY, seed=96), [(btn, 0.3, I.KICK, 127), (btn, 0.3, I.CRASH, 122)], bus='drums', gain_db=-1, sends={'hall': -12}),
        Part('btn_clap', I.claps(seed=97), [(btn, 0.3, 60, 120)], bus='drums', gain_db=-6, sends={'hall': -6}),
    ]
    # ---------------- SFX
    sfx = []
    im, ims = sfxlib.impact(26); sfx.append(Sfx('impact_f0', im, S['impact'], ims, gain_db=-5))
    for i, t in enumerate(S['benefits']):
        sfx += hit(t, ['whoosh-fast-hard', 'whoosh-fast-medium', 'whoosh-medium-hard'][i], ['pop-large-in', 'pop-medium-in', 'pop-large-bubble'][i],
                   whoosh_db=-8, pop_db=-6, pan=[-0.35, 0.35, -0.2][i])
    for t in (S['price1'], S['price2']):
        a, s = sfxlib.wz('shimmer-short-sparkle'); sfx.append(Sfx('price_sparkle', a, t, s, gain_db=-14))
    rz, rzs = sfxlib.wz('riser-2s-strong'); sfx.append(Sfx('riser', rz, S['gap'], rzs, gain_db=-12))
    rc, rcs = sfxlib.reverse_crash(S['button'] - S['gap'] + G.beat); sfx.append(Sfx('rev_crash', rc, S['button'] - 0.005, rcs, gain_db=-9))
    im2, ims2 = sfxlib.impact(26); sfx.append(Sfx('impact_button', im2, S['button'], ims2, gain_db=-7, send_hall_db=-14))
    t_build, t_gap, t_btn = S['benefits'][-1], S['gap'], S['button']
    bus_music = lambda x: fx.mute(fx.build_sweep(fx.tremolo(x, G.beat, 2, 0.0), t_build + 0.5, t_gap, 150, 1100), t_gap, t_btn)
    return Song(name, G, bars=end / 4 + 0.01, parts=parts, sfx=sfx, tail_s=3.0,
                returns=returns(G.beat, plate=1.6, hall=3.0, hall_size=40, delay_frac=0.75, delay_fb=0.38),
                bus_chains={'drums': [lambda x: fx.comp(x, -15, 3, 6, 100, 2), lambda x: fx.mute(x, t_gap, t_btn)],
                            'bass': [lambda x: fx.mono_below(x, 140), lambda x: fx.mute(x, t_gap, t_btn)],
                            'music': [bus_music]},
                pump_times_beats=sorted({n[0] for n in k} | {n[0] for n in sn}),
                sfx_duck_db=2.5,
                master={'target_lufs': -14.0, 'ceiling_db': -1.0, 'mono_below': 110, 'glue_thresh': -13,
                        'tone': [('high_shelf', 9000, 2.5, 0.7)]},
                meta={'video': 2, 'sync_s': S, 'frames_per_beat': G.frames_per_beat()})

if __name__ == '__main__':
    finish(build(), -14.0)
