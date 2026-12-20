"""Instrument showcase (~30 s): the raw palette, layered in two-bar steps so each family is heard entering.
Original progression and parts. 110 BPM, D major.
  bars 0-1  real drums (Karoryfer Unruly kit, multi-mic)       bars 2-3  + bass guitar (Big Little Bass)
  bars 4-5  + clean + muted electric guitars                     bars 6-7  + piano (VCSL Steinway B) and Surge EP
  bars 8-9  + claps, shaker, tambourine, Surge pluck hook        bars 10-11 electronic: supersaw stabs, sub, pad,
            sidechain pump, whoosh+pop hits, riser, one-beat gap  bar 12 layered impact + button chord + tail"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from engine import fx, sfxlib, ROOT
from engine.grid import Grid
from engine.mix import Song, Part, Sfx, render_song, mp3
from engine import theory as T
from engine import instruments as I
from engine.qc import report, summary

G = Grid(110, fps=30)
PROG = ['Dmaj9', 'F#m7', 'Bm7', 'Gmaj7']          # one chord per bar, cycling
def ch(bar): return PROG[int(bar) % 4]

def drums(b0, b1, fills=True):
    k, s, h = [], [], []
    for bar in range(b0, b1):
        o = bar * 4
        k += T.grid('x.....x.x.....x.' if bar % 2 == 0 else 'x.....x.x..x....', I.KICK, 108, start=o)
        s += T.grid('....X..g....X.g.', I.SNARE, 100, start=o)
        h += T.grid('x.xxx.xxx.xxx.x.', I.HAT_CL, 78, start=o)
        h += [(o + 3.5, 0.4, I.HAT_OPEN, 84)]
    return k, s, h

def build():
    parts = []
    end = 12
    k, s, h = drums(0, 10)
    hum = dict(ms=5, vel=7, bpm=G.bpm)
    drum_chain = [lambda x: fx.eq(x, [('peak', 400, -2.5, 1.2), ('high_shelf', 9000, 2.0, 0.7)])]
    parts.append(Part('kick', I.kit(), T.humanize(k, seed=1, **hum), bus='drums', gain_db=0,
                      chain=[lambda x: fx.eq(x, [('peak', 60, 2.0, 1.0), ('peak', 350, -3.0, 1.5), ('peak', 3500, 2.5, 1.2)])]))
    parts.append(Part('snare', I.kit(seed=2), T.humanize(s, seed=2, **hum), bus='drums', gain_db=-1,
                      chain=[lambda x: fx.hpf(x, 90, 2)], sends={'plate': -10}))
    parts.append(Part('hats', I.kit(seed=3), T.humanize(h, seed=3, **hum), bus='drums', gain_db=-5,
                      chain=[lambda x: fx.hpf(x, 300, 2)]))
    # bass: root + passing notes, 8th-note push
    bn = []
    for bar in range(2, 10):
        r = T.bass_note(ch(bar), 33, 44); o = bar * 4
        bn += [(o, 1.4, r, 104), (o + 1.5, 0.45, r, 88), (o + 2, 0.9, r + 12 if bar % 2 else r, 96), (o + 3, 0.45, r + 7, 90), (o + 3.5, 0.45, r + 10 if bar % 4 == 3 else r + 9, 84)]
    parts.append(Part('bass', I.bass_finger(), T.humanize(bn, seed=4, ms=4, vel=5, bpm=G.bpm), bus='bass', gain_db=-4,
                      chain=[lambda x: fx.comp(x, -20, 4, 8, 120, 3), lambda x: fx.parallel_sat_bass(x, mix_db=-9)]))
    # guitars: clean offbeat chops (left) + muted 16ths (right)
    gc, gm, prev = [], [], None
    for bar in range(4, 10):
        v = T.voicing(ch(bar), 59, 76, prev); prev = v; o = bar * 4
        for b in (0.5, 1.5, 2.5, 3.5):
            gc += T.strum(o + b, 0.3, v, 82, down=(b != 1.5), spread_ms=9, bpm=G.bpm)
        root = T.bass_note(ch(bar), 40, 51) + 12
        for i, ch16 in enumerate('x.xxx.x.x.xxx.x.'):
            if ch16 == 'x': gm.append((o + i * 0.25, 0.18, root if i % 8 else root + 7, 78 + (8 if i % 4 == 0 else 0)))
    parts.append(Part('gtr_clean', I.gtr_clean(), gc, gain_db=-4, pan=-0.45,
                      chain=[lambda x: fx.hpf(x, 180, 2), lambda x: fx.eq(x, [('peak', 2500, 2, 1)])], sends={'plate': -16}))
    parts.append(Part('gtr_muted', I.gtr_muted(), T.humanize(gm, seed=5, ms=3, vel=6, bpm=G.bpm), gain_db=-7, pan=0.5,
                      chain=[lambda x: fx.hpf(x, 200, 2)]))
    # piano + Surge EP
    pn, ep, prev = [], [], None
    for bar in range(6, 10):
        v = T.voicing(ch(bar), 57, 74, prev); prev = v; o = bar * 4
        pn += [(o, 1.8, n, 76) for n in v] + [(o + 2.5, 1.3, n, 64) for n in v[1:]]
        ep += [(o + 1.0, 0.4, n, 70) for n in v] + [(o + 3.0, 0.8, n, 66) for n in v]
    parts.append(Part('piano', I.piano_steinway(), T.humanize(pn, seed=6, ms=6, vel=5, bpm=G.bpm), gain_db=-3,
                      chain=[lambda x: fx.hpf(x, 120, 2)], sends={'hall': -14}))
    parts.append(Part('surge_ep', I.surge('Keys/DX EP'), ep, gain_db=-11, pan=0.25, chain=[lambda x: fx.hpf(x, 200, 2)],
                      sends={'delay': -18}))
    # percussion + pluck hook
    cl, sh, tb, hook = [], [], [], []
    for bar in range(8, 10):
        o = bar * 4
        cl += [(o + 1, 0.2, 60, 100), (o + 3, 0.2, 60, 104)]
        sh += [(o + i * 0.5 + (0.25 if j else 0), 0.2, 60 if j == 0 else 61, 70 + (10 if j == 0 else 0)) for i in range(8) for j in (0, 1)]
        tb += [(o + 1, 0.3, 60, 80), (o + 3, 0.3, 60, 86)]
    motif = [(0, 0.5, 78, 96), (0.75, 0.5, 76, 84), (1.5, 0.5, 73, 90), (2.5, 1.2, 74, 94)]
    hook += T.shift(motif, 32) + T.shift([(0, 0.5, 78, 96), (0.75, 0.5, 81, 88), (1.5, 0.5, 78, 90), (2.5, 1.2, 76, 94)], 36)
    parts.append(Part('claps', I.claps(), T.humanize(cl, seed=7, ms=3, vel=4, bpm=G.bpm), bus='drums', gain_db=-4,
                      chain=[lambda x: fx.hpf(x, 250, 2)], sends={'plate': -8}))
    parts.append(Part('shaker', I.shaker_small(), T.humanize(sh, seed=8, ms=4, vel=6, bpm=G.bpm), bus='drums', gain_db=-12, pan=0.35,
                      chain=[lambda x: fx.hpf(x, 500, 2)]))
    parts.append(Part('tamb', I.tambourine(), tb, bus='drums', gain_db=-12, pan=-0.35, chain=[lambda x: fx.hpf(x, 500, 2)]))
    parts.append(Part('pluck', I.surge('Plucks/Nice Pluck 1'), hook, gain_db=-6, pan=0.1,
                      chain=[lambda x: fx.hpf(x, 300, 2)], sends={'delay': -12, 'hall': -16}))
    # electronic section bars 10-11: supersaw stabs + sub + pad + four-on-floor layered kick, pumping
    stabs, sub, pad, k2, s2 = [], [], [], [], []
    prev = None
    for bar in (10, 11):
        v = T.voicing(ch(bar), 62, 79, prev, spread=True); prev = v; o = bar * 4
        hits = [0, 0.75, 1.5, 2.5, 3.0] if bar == 10 else [0, 0.75, 1.5, 2.0]
        stabs += [(o + b, 0.35, n, 104) for b in hits for n in v]
        sub += [(o + b, 0.45, T.bass_note(ch(bar), 26, 37), 110) for b in (0, 0.75, 1.5, 2.5, 3.0)][: 5 if bar == 10 else 4]
        pad += [(o, 3.9 if bar == 10 else 2.9, n, 80) for n in v]
        k2 += [(o + b, 0.2, I.KICK, 118) for b in (0, 1, 2, 3)][: 4 if bar == 10 else 3]
        s2 += [(o + 1, 0.2, I.SNARE, 110), (o + 3, 0.2, I.SNARE, 112)] if bar == 10 else [(o + 1, 0.2, I.SNARE, 110)]
    s2 += [(44 + 2 + i * 0.25, 0.1, I.SNARE, 60 + i * 9) for i in range(4)]       # roll into the gap
    h2 = T.grid('x.x.x.x.x.x.x.x.', I.HAT_CL, 70, start=40) + T.grid('..X...X...X...X.', I.HAT_OPEN, 86, start=40) \
         + T.grid('x.x.x.x.', I.HAT_CL, 70, start=44) + T.grid('..X...X.', I.HAT_OPEN, 86, start=44)
    parts.append(Part('hats_edm', I.kit(I.HATPHAT, seed=12), h2, bus='drums', gain_db=-6, chain=[lambda x: fx.hpf(x, 400, 2)]))
    parts.append(Part('claps_edm', I.claps(seed=13), [(n[0], 0.2, 60, 115) for n in s2 if n[3] > 100], bus='drums', gain_db=-3,
                      chain=[lambda x: fx.hpf(x, 300, 2)], sends={'plate': -6}))
    parts.append(Part('saw_stabs', I.surge('Polysynths/Uni Saw FB'), stabs, gain_db=-3,
                      chain=[lambda x: fx.hpf(x, 250, 2), lambda x: fx.width(x, 1.3)], sends={'hall': -12},
                      pump={'depth_db': 7, 'release_ms': 220}))
    parts.append(Part('sub', I.surge('Basses/Sub 2'), sub, bus='bass', gain_db=-4,
                      chain=[lambda x: fx.parallel_sat_bass(x, drive_db=16, mix_db=-7)], pump={'depth_db': 9, 'release_ms': 200}))
    parts.append(Part('pad', I.surge('Pads/Sawteeth'), pad, gain_db=-16, chain=[lambda x: fx.hpf(x, 350, 2)],
                      sends={'hall': -10}, pump={'depth_db': 10, 'release_ms': 260}))
    parts.append(Part('kick_edm', I.kit(I.RUSTY, seed=9), k2, bus='drums', gain_db=1,
                      chain=[lambda x: fx.saturate(x, 4), lambda x: fx.eq(x, [('peak', 55, 3, 1), ('peak', 300, -4, 1.4), ('peak', 4000, 3, 1)])]))
    parts.append(Part('snare_edm', I.kit(I.RUSTY, seed=10), s2, bus='drums', gain_db=-2, chain=[lambda x: fx.hpf(x, 120, 2)],
                      sends={'plate': -6}))
    # button chord (bar 12): piano + brass + saw + bass, ringing out
    v = T.voicing('Dadd9', 62, 81)
    parts += [
        Part('btn_piano', I.piano_steinway(seed=3), [(48, 9, n, 96) for n in [50, 57] + v], gain_db=-2, sends={'hall': -8},
             render_opts={'release': 1.2}),
        Part('btn_brass', I.brass('TrumpetStac'), [(48, 0.5, n, 110) for n in [62, 66, 69]], gain_db=-8, sends={'hall': -6}),
        Part('btn_horn', I.brass('FHornStac'), [(48, 0.6, n, 110) for n in [50, 57, 62]], gain_db=-9, sends={'hall': -6}),
        Part('btn_saw', I.surge('Polysynths/Uni Saw FB'), [(48, 1.5, n, 100) for n in v], gain_db=-10, sends={'hall': -6},
             chain=[lambda x: fx.hpf(x, 250, 2)]),
        Part('btn_bass', I.bass_pick(), [(48, 3, 38, 112)], bus='bass', gain_db=-1, chain=[lambda x: fx.parallel_sat_bass(x)]),
        Part('btn_kick', I.kit(seed=11), [(48, 0.3, I.KICK, 125), (48, 0.3, I.CRASH, 118)], bus='drums', gain_db=-1),
    ]
    # SFX demonstrations in the electronic section (sync points from the Wyzowl metadata)
    sfx = []
    for i, (bt, w, p) in enumerate([(40, 'whoosh-fast-medium', 'pop-medium-in'), (42, 'whoosh-medium-medium', 'pop-large-in'),
                                    (44, 'whoosh-fast-hard', 'pop-medium-bubble')]):
        a, sy = sfxlib.wz(w); sfx.append(Sfx(w, a, G.sec(bt), sy, gain_db=-4, pan=(-0.3 if i % 2 else 0.3)))
        a, sy = sfxlib.wz(p); sfx.append(Sfx(p, a, G.sec(bt), sy, gain_db=-5))
    r, rs = sfxlib.noise_riser(G.sec(4) - 0.02); sfx.append(Sfx('riser', r, G.sec(47) - 0.02, rs, gain_db=-12))
    rc, rcs = sfxlib.reverse_crash(G.sec(2)); sfx.append(Sfx('rev_crash', rc, G.sec(48) - 0.01, rcs, gain_db=-8))
    im, ims = sfxlib.impact(38); sfx.append(Sfx('impact', im, G.sec(48), ims, gain_db=-5, send_hall_db=-12))
    sh_, shs = sfxlib.wz('shimmer-medium-bright'); sfx.append(Sfx('shimmer', sh_, G.sec(48.5), shs, gain_db=-12))
    beat = G.beat
    song = Song('showcase', G, bars=13, parts=parts, sfx=sfx, tail_s=3.5,
                returns={'plate': lambda x: fx.hpf(fx.reverb(x, 'Plate', decay_s=1.4, predelay_ms=12), 250, 2),
                         'hall': lambda x: fx.hpf(fx.reverb(x, 'Hall', tail=4.0, decay_s=2.6, predelay_ms=20, size_m=30), 300, 2),
                         'delay': lambda x: fx.delay(x, beat * 0.75, 0.35, lp=5000)},
                bus_chains={'drums': [lambda x: fx.comp(x, -16, 3, 15, 120, 2)],
                            'bass': [lambda x: fx.mono_below(x, 140)],
                            'music': [lambda x: fx.eq(x, [('peak', 300, -1.5, 0.8)])]},
                pump_times_beats=[b for b in range(40, 48)],
                sfx_duck_db=3.0,
                master={'target_lufs': -14.0, 'ceiling_db': -1.0, 'mono_below': 110,
                        'tone': [('high_shelf', 11000, 1.0, 0.7)]})
    return song

if __name__ == '__main__':
    out = os.path.join(ROOT, 'audio', '_renders')
    song = build()
    master, buses, parts, _ = render_song(song, out)
    rep = report(master, os.path.join(out, 'showcase_master.wav'), target_lufs=-14)
    print(summary(rep))
    mp3(os.path.join(out, 'showcase_master.wav'), os.path.join(out, 'showcase.mp3'))
