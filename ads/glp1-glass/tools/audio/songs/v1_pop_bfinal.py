"""Video 1 B-final (client pick "Light indie pop", with notes: "without the loud pulse ... music that blatantly
interferes with the ad"). Same tempo (117.24 BPM), key (D major), progression and end-card button as option B, but
arranged around the voice:
  - muted-guitar 8th pulse removed entirely
  - under speech: EP chords sustained and soft (no stabs), bass long notes, no claps, hats very low; felt kick soft
  - in the VO gaps: the EP's syncopated stabs, claps on 2/4 and the clean-guitar answers may play (gently)
  - deeper, slower VO ducking (target >= 16 LU under speech, gaps rise gently)
  - 63 Hz build-up fixed (bass high-passed, low shelf cut)"""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from engine.grid import Grid
from engine import theory as T, instruments as I
import v1_pop

LINES = json.load(open(os.path.join(ROOT, 'vo', 'v1_pricedrop_vo_final_timing.json')))['lines']

def build(name='v1_bfinal', duck_key=None):
    st = v1_pop.STYLES['B']; G = Grid(st['bpm'], fps=30)
    btn = int(round(v1_pop.BUTTON_S / G.beat)); prog = st['prog']
    chord_at = lambda b: prog[min(int(b // 4), len(prog) - 1)]
    before = lambda L: [n for n in L if n[0] < btn - 0.02]
    def speaking(b0, b1=None, pad=0.12):
        t0, t1 = G.sec(b0), G.sec(b1 if b1 is not None else b0)
        return any(t1 > l[1] - pad and t0 < l[2] + pad for l in LINES)
    bars = int(btn // 4) + 1; parts = []
    # ---- drums: felt kick (soft), hats very low, claps only in gaps
    k, cl, hh = [], [], []
    for bar in range(bars):
        o = bar * 4
        for b in (0, 2):                                                   # felt kick only where she isn't speaking
            if not speaking(o + b, o + b + 0.4): k.append((o + b, 0.2, I.KICK, 74))
        for b in (1, 3):
            if not speaking(o + b - 0.5, o + b + 0.5): cl.append((o + b, 0.2, 61, 76))
        hh += [(o + i * 0.5, 0.1, I.HAT_CL, 52 + (8 if i % 2 else 0)) for i in range(8)]
    k, cl, hh = before(k), before(cl), before(hh)
    felt = lambda x: fx.eq(fx.lpf(x, 2500, 2), [('peak', 65, 2, 1.0), ('peak', 350, -4, 1.2)])
    parts += [
        Part('kick', I.kit(seed=401), T.humanize(k, seed=401, ms=3, vel=4, bpm=G.bpm), bus='drums', gain_db=-8, chain=[felt]),
        Part('claps_gaps', I.claps(seed=402), cl, bus='drums', gain_db=-14, chain=[lambda x: fx.hpf(x, 350, 2)], sends={'plate': -10}),
        Part('hats', I.kit(I.HATPHAT, seed=403), T.humanize(hh, seed=403, ms=5, vel=4, bpm=G.bpm), bus='drums', gain_db=-24, pan=-0.25,
             chain=[lambda x: fx.hpf(x, 2000, 2)]),
    ]
    # ---- bass: long round notes (half notes), no syncopation; 63 Hz tamed
    bn = []
    for bar in range(bars):
        o = bar * 4; r = T.bass_note(chord_at(o), 33, 45)
        bn += [(o, 1.9, r, 84), (o + 2, 1.9, r, 78)]
    bn = before(bn) + [(btn, 4.0, T.bass_note(st['button'], 33, 45), 92, {'release': 1.0})]
    parts.append(Part('bass', I.bass_pick(seed=404), bn, bus='bass', gain_db=-12,
                      chain=[lambda x: fx.hpf(x, 45, 2), lambda x: fx.eq(x, [('low_shelf', 75, -4, 0.7), ('peak', 160, 1.5, 1.0)]),
                             lambda x: fx.comp(x, -24, 3, 20, 200, 2), lambda x: fx.parallel_sat_bass(x, mix_db=-10)], render_opts={'release': 0.25}))
    # ---- EP: sustained soft chords under speech; syncopated stabs only where she isn't speaking
    ep, prev = [], None
    for bar in range(bars):
        o = bar * 4; v = T.voicing(chord_at(o), 57, 74, prev); prev = v
        for half in (0, 2):
            b = o + half
            if speaking(b, b + 2):
                ep += [(b, 1.95, n, 56) for n in v]                                  # sustained, soft
            else:
                ep += [(b, 1.4 if half == 0 else 0.4, n, 70) for n in v] + [(b + 1.5, 0.45, n, 64) for n in v]   # gentle syncopation
    parts.append(Part('ep', I.surge('Keys/EP 2'), T.perform(before(ep), G.bpm, seed=405, roll_ms=(6, 16), vel=4), gain_db=-7, pan=-0.1,
                      chain=[lambda x: fx.hpf(x, 180, 2), lambda x: fx.eq(x, [('peak', 300, -2, 1.0), ('peak', 500, -5, 0.9), ('peak', 2500, -3, 0.8), ('high_shelf', 6000, 3, 0.7)]),
                             lambda x: fx.width(x, 1.3)], sends={'plate': -14}))
    # ---- answers in the gaps (clean guitar, gentle), un-ducked bus
    sc = st['scale']; hook = []
    for (a, b), shp in zip(v1_pop.GAPS_S, [[2, 4, 5], [5, 4, 2], [0, 2, 4, 5], [4, 2]]):
        b0 = np.ceil(G.beats_at(a) * 4) / 4; b1 = G.beats_at(b); step = 0.25 if (b1 - b0) < 1.0 else 0.5
        nn = max(1, min(len(shp), int((b1 - b0) // step)))
        for i in range(nn):
            dur = step if i < nn - 1 else max(step, b1 - (b0 + i * step))
            hook.append((b0 + i * step, dur * 0.95, sc[shp[i]], 70 + (4 if i == nn - 1 else 0)))
    parts.append(Part('hook', I.gtr_clean(seed=406), T.humanize(hook, seed=406, ms=3, vel=3, bpm=G.bpm), bus='hook', gain_db=-14, pan=0.15,
                      chain=[lambda x: fx.transient(x, attack_db=-6, slow_ms=40), lambda x: fx.hpf(x, 300, 2), lambda x: fx.lpf(x, 6000, 2)], sends={'plate': -12}, render_opts={'release': 0.25}))
    # ---- button on the end card (unchanged idea: EP chord + piano + felt kick + soft clap)
    vb = T.voicing(st['button'], 55, 76)
    parts += [
        Part('btn_ep', I.surge('Keys/EP 2'), [(btn + 0.02 * i, 6, n, 80) for i, n in enumerate(vb)], gain_db=-5,
             chain=[lambda x: fx.hpf(x, 150, 2)], sends={'plate': -12, 'hall': -14}),
        Part('btn_piano', I.piano_yamaha(seed=407), [(btn + 0.03 * i, 7, n + 12, 66, {'release': 1.5}) for i, n in enumerate(vb[1:])], gain_db=-11,
             chain=[lambda x: fx.hpf(x, 200, 2)], sends={'hall': -12}),
        Part('btn_kick', I.kit(seed=408), [(btn, 0.3, I.KICK, 92)], bus='drums', gain_db=-8, chain=[felt]),
        Part('btn_clap', I.claps(seed=409), [(btn, 0.3, 60, 90)], bus='drums', gain_db=-14, sends={'hall': -10}),
    ]
    return Song(name, G, bars=btn / 4 + 0.8, parts=parts, sfx=[], tail_s=3.6,
                returns=returns(G.beat, plate=1.1, hall=2.2, delay_frac=0.75, delay_fb=0.25),
                bus_chains={'drums': [lambda x: fx.comp(x, -22, 2.5, 20, 150, 1.5)], 'bass': [lambda x: fx.mono_below(x, 140)],
                            'music': [lambda x: fx.eq(x, [('peak', 300, -1.5, 0.9), ('peak', 2500, -1.5, 0.8)])]},
                duck_key=duck_key, duck_exclude=['hook'],
                duck={'depth_db': 11, 'mid_extra_db': 5, 'thresh_db': -45, 'knee_db': 10, 'attack_ms': 50, 'release_ms': 900,
                      'hold_ms': 300, 'lookahead_ms': 170},
                master={'target_lufs': -16.0, 'ceiling_db': -1.5, 'mono_below': 110, 'glue_thresh': -18, 'tone': [('high_shelf', 9000, 2.0, 0.7)]},
                meta={'video': 1, 'style': 'B-final', 'button_beat': btn, 'button_s': G.sec(btn)})
