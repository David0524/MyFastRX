"""Video 2 sketch A, "Glass House": bright house-pop for the premium commercial, 120 BPM (15 frames/beat, 60/bar at
30 fps), A major. Original composition. Frame 0 is the downbeat of the drop under a layered impact; piano-house
chords (Steinway B, CC0) doubled by a saw stab, rubbery offbeat bass, four-on-the-floor, offbeat open hats.
Sync points are parameters (seconds; defaults from the brief's line timing, replaced by the animatic later):
  impact 0.0 | price accents 2.5, 5.5 | benefit hits 8.0, 9.5, 11.0 (whoosh + pop + brass/piano/saw stab)
  build 11.0 -> gap (one beat of silence) 13.5 -> button 14.0: A6/9, layered impact, hall tail under the end card.
The tonic chord is withheld until the button, so the button is the first time the progression resolves.
Chords: Dmaj9 | E6 | C#m7 | F#m9 (x1.5) | Bm11 | E7sus4 | A6/9"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from engine.grid import Grid
from engine import theory as T, instruments as I, sfxlib

G = Grid(120, fps=30)
PROG = ['Dmaj9', 'E6', 'C#m7', 'F#m9', 'Dmaj9', 'E6', 'Bm11', 'E7sus4']

def build(sync=None, name='v2a_glass_house'):
    S = dict(V2_SYNC, **(sync or {}))
    B = lambda s: G.beats_at(s)
    gap, btn = B(S['gap']), B(S['button']); bens = [B(t) for t in S['benefits']]; build0 = bens[-1]
    prices = [B(S['price1']), B(S['price2'])]
    def chord_at(beat):
        bar = int(beat // 4)
        if beat >= build0: return 'Bm11' if beat < build0 + 2.5 else 'E7sus4'
        return PROG[bar % 6]
    parts = []
    # ---------------- drums
    k, cl, oh, ch, sh, roll = [], [], [], [], [], []
    for b in range(int(gap)):
        k.append((b, 0.2, I.KICK, 118 if b % 4 == 0 else 110))
        if b % 2 == 1: cl.append((b, 0.2, 60, 112))
        oh.append((b + 0.5, 0.3, I.HAT_OPEN, 92 if b < build0 else 80))
        ch += [(b + 0.25, 0.1, I.HAT_CL, 62), (b + 0.75, 0.1, I.HAT_CL, 66)]
        sh += [(b + i * 0.25, 0.2, 62 if i % 2 else 60, 60 if i % 2 else 74) for i in range(4)]
    # build: kick drops to half for the last 2 beats, snare roll accelerates into the gap
    k = [n for n in k if not (build0 + 3 <= n[0] < gap and n[0] % 1)]
    roll = [(build0 + i * 0.5, 0.1, I.SNARE, 70 + i * 4) for i in range(6)] + \
           [(build0 + 3 + i * 0.25, 0.1, I.SNARE, 86 + i * 4) for i in range(int((gap - build0 - 3) * 4))]
    hum = dict(ms=2, vel=4, bpm=G.bpm)
    parts += [
        Part('kick', I.kit(I.RUSTY, seed=71), k, bus='drums', gain_db=0,
             chain=[lambda x: fx.eq(x, [('peak', 55, 4, 1.0), ('peak', 300, -5, 1.3), ('peak', 4500, 3, 1.0)]), lambda x: fx.saturate(x, 4)]),
        Part('clap', I.claps(seed=72), T.humanize(cl, seed=72, **hum), bus='drums', gain_db=-4, chain=[lambda x: fx.hpf(x, 300, 2)],
             sends={'plate': -6}),
        Part('clap2', I.claps(seed=73), T.humanize([(n[0] + 0.012, 0.2, 61, 100) for n in cl], seed=73, ms=3, vel=6, bpm=G.bpm), bus='drums', gain_db=-9, pan=0.3,
             chain=[lambda x: fx.hpf(x, 400, 2)]),
        Part('openhat', I.kit(I.HATPHAT, seed=74), T.humanize(oh, seed=74, **hum), bus='drums', gain_db=-9, pan=0.15,
             chain=[lambda x: fx.hpf(x, 500, 2)]),
        Part('closedhat', I.kit(I.HATPHAT, seed=75), T.humanize(ch, seed=75, **hum), bus='drums', gain_db=-15, pan=-0.25,
             chain=[lambda x: fx.hpf(x, 600, 2)]),
        Part('shaker', I.shaker_small(seed=76), T.humanize(sh, seed=76, **hum), bus='drums', gain_db=-18, pan=0.5,
             chain=[lambda x: fx.hpf(x, 800, 2)]),
        Part('roll', I.kit(I.RUSTY, seed=77), roll, bus='drums', gain_db=-6, chain=[lambda x: fx.hpf(x, 150, 2)], sends={'plate': -8}),
    ]
    # ---------------- piano-house chords + saw layer (pumped)
    rhythm = [0, 0.75, 1.5, 2.5, 3.25]
    pn, prev = [], None
    for bar in range(int(gap // 4) + 1):
        o = bar * 4
        for r in rhythm:
            b = o + r
            if b >= gap: continue
            v = T.voicing(chord_at(b), 64, 81, prev); prev = v
            pn += [(b, 0.45, n, 104 + (8 if r == 0 else 0)) for n in v] + [(b, 0.45, v[0] - 12, 90)]
    accents = [B(t) for t in S.get('accents', [])]          # extra stab moments from the timeline (e.g. DROPPED lands)
    hits = sorted(prices + bens + accents)
    for hb in hits:                       # stab accents land exactly on the sync beats
        v = T.voicing(chord_at(hb), 66, 83)
        pn += [(hb, 0.6, n, 120) for n in v]
    parts += [
        Part('piano', I.piano_steinway(seed=78), T.perform(pn, G.bpm, seed=78, roll_ms=(3, 9), vel=8, ms=3), gain_db=-3, chain=[lambda x: fx.hpf(x, 180, 2),
             lambda x: fx.comp(x, -20, 3, 5, 80, 3), lambda x: fx.eq(x, [('peak', 450, -3, 1.0)])],
             sends={'plate': -16, 'hall': -20}, pump={'depth_db': 5, 'release_ms': 200}, render_opts={'release': 0.12},
             gain_auto=sorted(sum([[(pb - 0.1, 0), (pb, -4), (pb + 5.5, -4), (pb + 5.7, 0)] for pb in prices], [(0, 0)]))),
        Part('saw', I.surge('Polysynths/Uni Saw FB'), T.perform([n for n in pn if n[2] >= 64], G.bpm, seed=79, roll_ms=(1, 4), vel=6, ms=2), gain_db=-13, chain=[lambda x: fx.hpf(x, 400, 2),
             lambda x: fx.width(x, 1.4)], sends={'hall': -16}, pump={'depth_db': 9, 'release_ms': 230}),
    ]
    # ---------------- bass: offbeat octave bounce, rubbery synth + real bass body, pumped
    bs = []
    for b in range(int(gap)):
        r = T.bass_note(chord_at(b), 33, 44)
        bs += [(b + 0.5, 0.35, r, 108), (b + 0.75, 0.2, r + 12, 84) if b % 2 else (b + 0.75, 0.2, r, 80)]
    parts += [
        Part('bass', I.surge('Basses/Rubber Bass'), bs, bus='bass', gain_db=-10, chain=[lambda x: fx.parallel_sat_bass(x, drive_db=14, mix_db=-6)],
             pump={'depth_db': 8, 'release_ms': 150}),
        Part('bass_body', I.bass_pick(seed=79), [(n[0], n[1], n[2] + 12, n[3] - 10) for n in bs], bus='bass', gain_db=-12,
             chain=[lambda x: fx.hpf(x, 120, 2)], render_opts={'release': 0.08}, pump={'depth_db': 6, 'release_ms': 150}),
    ]
    # ---------------- top-line hook (warm piano + soft pluck; client: no chimes/bells) on the price accents; original 2-bar phrase
    hook = []
    phrase = [(0, 0.5, 85, 100), (0.75, 0.5, 83, 90), (1.5, 0.5, 81, 96), (2.0, 1.0, 80, 92), (3.5, 0.5, 78, 84), (4.0, 1.5, 81, 96)]
    for pb in prices: hook += T.shift(phrase, pb)
    parts += [
        Part('hook', I.piano_steinway(seed=41), [(n[0], n[1], n[2] - 12, min(127, n[3] + 12)) for n in hook], gain_db=-5, pan=0.15,
             chain=[lambda x: fx.hpf(x, 250, 2), lambda x: fx.lpf(x, 6000, 2)], sends={'delay': -14, 'plate': -16}),
        Part('hook_soft', I.surge('Leads/Butter'), [(n[0], n[1] * 0.9, n[2] - 12, n[3]) for n in hook], gain_db=-12, pan=-0.1,
             chain=[lambda x: fx.hpf(x, 250, 2), lambda x: fx.lpf(x, 3500, 2)], sends={'delay': -16, 'hall': -18}),
    ]
    # ---------------- benefit brass stabs (VSCO 2 CE trumpet + horn, CC0)
    br, hn = [], []
    for hb in bens:
        v = T.voicing(chord_at(hb), 62, 76)
        br += [(hb, 0.35, n, 118) for n in v[-3:]]; hn += [(hb, 0.4, n - 12, 112) for n in v[:2]]
    parts += [
        Part('trumpets', I.brass('TrumpetStac'), T.perform(br, G.bpm, seed=80, roll_ms=(6, 16), vel=6, ms=6), gain_db=-12, pan=0.2, chain=[lambda x: fx.hpf(x, 250, 2)], sends={'hall': -10}),
        Part('horns', I.brass('FHornStac'), T.perform(hn, G.bpm, seed=81, roll_ms=(6, 16), vel=6, ms=6), gain_db=-12, pan=-0.2, chain=[lambda x: fx.hpf(x, 120, 2)], sends={'hall': -10}),
    ]
    # ---------------- button: A6/9 everything + sustained pad under the end card
    vb = [57, 64, 66, 71, 73, 76, 81]
    end = B(S['end'])
    parts += [
        Part('btn_piano', I.piano_steinway(seed=80), [(btn + 0.01 * i, end - btn, n, 112, {'release': 1.5}) for i, n in enumerate([33, 45] + vb)],
             gain_db=-6, chain=[lambda x: fx.hpf(x, 50, 2)], sends={'hall': -8}),
        Part('btn_brass', I.brass('TrumpetStac'), T.perform([(btn, 0.6, n, 122) for n in [69, 73, 76]], G.bpm, seed=82, roll_ms=(8, 18), vel=4, ms=4), gain_db=-9, sends={'hall': -6}),
        Part('btn_horn', I.brass('FHornStac'), T.perform([(btn, 0.8, n, 118) for n in [57, 61, 64]], G.bpm, seed=83, roll_ms=(8, 18), vel=4, ms=4), gain_db=-9, sends={'hall': -6}),
        Part('btn_saw', I.surge('Polysynths/Uni Saw FB'), [(btn, 2.5, n, 110) for n in vb], gain_db=-15, chain=[lambda x: fx.hpf(x, 300, 2)],
             sends={'hall': -8}),
        Part('btn_pad', I.surge('Pads/MKS-70 Warm Pad'), [(btn - 0.25, end - btn - 0.25, n, 84) for n in [57, 64, 69, 73, 76]], gain_db=-16,
             chain=[lambda x: fx.hpf(x, 250, 2)], sends={'hall': -10}),
        Part('btn_sub', I.surge('Basses/Sub 2'), [(btn, 6.0, 33, 120)], bus='bass', gain_db=-6, chain=[lambda x: fx.parallel_sat_bass(x)],
             gain_auto=[(btn, 0), (btn + 1.0, 0), (btn + 5.5, -40), (btn + 6, -90)]),
        Part('btn_kit', I.kit(I.RUSTY, seed=81), [(btn, 0.3, I.KICK, 127), (btn, 0.3, I.CRASH, 120)], bus='drums', gain_db=-1,
             sends={'hall': -14}),
    ]
    # ---------------- SFX (each placed by its own sync point)
    sfx = []
    im, ims = sfxlib.impact(33); sfx.append(Sfx('impact_f0', im, S['impact'], ims, gain_db=-6))
    for i, t in enumerate(S['benefits']):
        sfx += hit(t, ['whoosh-fast-medium', 'whoosh-fast-hard', 'whoosh-medium-hard'][i], ['pop-medium-in', 'pop-large-in', 'pop-medium-in'][i],
                   whoosh_db=-8, pop_db=-6, pan=[0.35, -0.35, 0.2][i])
    for t in (S['price1'], S['price2']):
        a, s = sfxlib.wz('pop-medium-in'); sfx.append(Sfx('price_pop', a, t, s, gain_db=-12))
    rz, rzs = sfxlib.noise_riser(S['gap'] - S['benefits'][-1]); sfx.append(Sfx('riser', rz, S['gap'], rzs, gain_db=-13))
    rc, rcs = sfxlib.reverse_crash(S['button'] - S['gap'] + G.beat); sfx.append(Sfx('rev_crash', rc, S['button'] - 0.005, rcs, gain_db=-9))
    im2, ims2 = sfxlib.impact(33); sfx.append(Sfx('impact_button', im2, S['button'], ims2, gain_db=-7, send_hall_db=-14))
    beat = G.beat
    t_build, t_gap, t_btn = S['benefits'][-1], S['gap'], S['button']
    bus_build = lambda x: fx.mute(fx.build_sweep(x, t_build + 0.5, t_gap, 120, 900), t_gap, t_btn)
    return Song(name, G, bars=end / 4 + 0.01, parts=parts, sfx=sfx, tail_s=3.0,
                returns=returns(beat, plate=1.2, hall=2.8, hall_size=34, delay_frac=0.75),
                bus_chains={'drums': [lambda x: fx.comp(x, -16, 3, 8, 100, 2), lambda x: fx.mute(x, t_gap, t_btn)],
                            'bass': [lambda x: fx.mono_below(x, 140), lambda x: fx.mute(x, t_gap, t_btn)],
                            'music': [lambda x: fx.eq(x, [('peak', 2800, -1.5, 0.8)]), bus_build]},
                pump_times_beats=[n[0] for n in k],
                sfx_duck_db=2.5,
                master={'target_lufs': -14.0, 'ceiling_db': -1.0, 'mono_below': 110, 'glue_thresh': -13,
                        'tone': [('high_shelf', 10000, 1.0, 0.7)]},
                meta={'video': 2, 'sync_s': S, 'frames_per_beat': G.frames_per_beat()})

if __name__ == '__main__':
    finish(build(), -14.0)
