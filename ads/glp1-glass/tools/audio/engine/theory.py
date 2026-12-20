"""Composition helpers: chord symbols -> pitches, voice-led voicings, strums, drum grids, humanisation.
Every note is (beat, dur_beats, midi, vel[, opts]) at sounding pitch."""
import re, random

PC = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8,
      'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}
QUAL = {'': [0, 4, 7], 'maj': [0, 4, 7], 'm': [0, 3, 7], 'min': [0, 3, 7], '7': [0, 4, 7, 10], 'maj7': [0, 4, 7, 11],
        'm7': [0, 3, 7, 10], 'sus2': [0, 2, 7], 'sus4': [0, 5, 7], 'add9': [0, 4, 7, 14], 'madd9': [0, 3, 7, 14],
        '6': [0, 4, 7, 9], 'm6': [0, 3, 7, 9], 'maj9': [0, 4, 7, 11, 14], 'm9': [0, 3, 7, 10, 14], '9': [0, 4, 7, 10, 14],
        '6/9': [0, 4, 7, 9, 14], 'dim': [0, 3, 6], '5': [0, 7], '7sus4': [0, 5, 7, 10], 'm11': [0, 3, 10, 14, 17], 'add9sus4': [0, 5, 7, 14], 'm7b5': [0, 3, 6, 10], 'maj7#11': [0, 4, 7, 11, 18]}

def chord(sym):
    """'F#m7' -> (root_pc, [intervals]); slash chords 'C/E' -> bass pc in third element."""
    m = re.fullmatch(r'([A-G][#b]?)(.*?)(?:/([A-G][#b]?))?', sym)
    root = PC[m.group(1)]; q = m.group(2); bass = PC[m.group(3)] if m.group(3) else root
    return root, QUAL[q], bass

def voicing(sym, lo=52, hi=72, prev=None, top=None, spread=False):
    """Choose chord tones in [lo, hi] that move least from the previous voicing (voice leading)."""
    root, ivs, _ = chord(sym)
    pcs = sorted({(root + i) % 12 for i in ivs})
    cands = [n for n in range(lo, hi + 1) if n % 12 in pcs]
    k = min(len(pcs) + (1 if len(pcs) == 3 else 0), 4)
    best, bscore = None, 1e9
    import itertools
    for combo in itertools.combinations(cands, k):
        if {c % 12 for c in combo} != set(pcs) and len(pcs) <= k: continue
        if max(combo) - min(combo) > (19 if spread else 14): continue
        if any(b - a < (3 if not spread else 3) for a, b in zip(combo, combo[1:])): continue
        sc = 0.0
        if prev: sc += sum(min(abs(c - p) for p in prev) for c in combo)
        else: sc += abs(sum(combo) / k - (lo + hi) / 2) * 0.5
        if top is not None: sc += 2 * abs(max(combo) - top)
        if sc < bscore: best, bscore = combo, sc
    if best is None:   # relax spacing
        best = tuple(sorted(cands[:k]))
    return list(best)

def bass_note(sym, lo=28, hi=45):
    _, _, b = chord(sym)
    n = lo + ((b - lo) % 12)
    return n if n <= hi else n - 12

def strum(beat, dur, notes, vel=90, down=True, spread_ms=14, bpm=100, rng=None, accent_top=0, opts=None):
    """Guitar-style strum: notes staggered by spread_ms (low->high on downstrokes, high->low on upstrokes)."""
    rng = rng or random.Random(0)
    order = sorted(notes) if down else sorted(notes, reverse=True)
    out = []
    for i, n in enumerate(order):
        off = i * spread_ms / 1000 * bpm / 60 + rng.uniform(-0.002, 0.002) * bpm / 60
        v = vel - (i * 3 if down else (len(order) - i) * 2) + rng.randint(-4, 4)
        if accent_top and n == max(notes): v += accent_top
        out.append((beat + off, max(0.05, dur - off), n, max(1, min(127, v))) + ((opts,) if opts else ()))
    return out

def grid(pattern, note, vel=100, step=0.25, start=0.0, accents=None, dur=0.2, vel_map=None):
    """Drum grid string: 'x...x...X..x' — x hit, X accent, g ghost, . rest, '-' ignored separators.
    Returns notes at `step` beats per char starting at `start`."""
    out = []; i = 0
    for ch in pattern:
        if ch in ' |-': continue
        if ch in 'xXgo':
            v = {'x': vel, 'X': min(127, vel + 18), 'g': max(1, vel - 45), 'o': vel}[ch] if not vel_map else vel_map[ch]
            out.append((start + i * step, dur, note, v))
        i += 1
    return out

def humanize(notes, ms=6, vel=6, bpm=100, seed=0, keep_downbeats=True):
    rng = random.Random(seed); out = []
    for n in notes:
        b = n[0]
        if keep_downbeats and abs(b - round(b)) < 1e-6 and int(round(b)) % 4 == 0: db_ = rng.gauss(0, ms / 3)
        else: db_ = rng.gauss(0, ms)
        nb = max(0.0, b + db_ / 1000 * bpm / 60)
        nv = max(1, min(127, int(n[3] + rng.randint(-vel, vel))))
        out.append((nb, n[1], n[2], nv) + tuple(n[4:]))
    return out

def repeat(notes, times, every_beats):
    return [(n[0] + k * every_beats,) + tuple(n[1:]) for k in range(times) for n in notes]

def shift(notes, beats): return [(n[0] + beats,) + tuple(n[1:]) for n in notes]

def transpose(notes, semis): return [(n[0], n[1], n[2] + semis) + tuple(n[3:]) for n in notes]

def between(notes, b0, b1): return [n for n in notes if b0 <= n[0] < b1]

def scale_vel(notes, f): return [(n[0], n[1], n[2], max(1, min(127, int(n[3] * f)))) + tuple(n[4:]) for n in notes]

def perform(notes, bpm, seed=0, roll_ms=(4, 14), vel=7, ms=5, accent_first=True):
    """Make block chords/stabs sound played: notes starting together are rolled by a few ms (direction varies),
    each note gets its own velocity (top voice slightly louder) and the chord a small timing offset."""
    rng = random.Random(seed); bps = bpm / 60.0; groups = {}
    for n in notes: groups.setdefault(round(n[0], 4), []).append(n)
    out = []
    for t, g in sorted(groups.items()):
        g = sorted(g, key=lambda n: n[2]); up = rng.random() < 0.7
        roll = rng.uniform(*roll_ms) / 1000.0 if len(g) > 1 else 0.0
        t0 = t + rng.gauss(0, ms / 3 if abs(t - round(t)) < 1e-6 else ms) / 1000.0 * bps
        order = g if up else g[::-1]
        for i, n in enumerate(order):
            dt = (roll * i / max(1, len(g) - 1)) * bps
            v = n[3] + rng.randint(-vel, vel) + (4 if n[2] == g[-1][2] else 0) - (3 if i and accent_first else 0)
            out.append((max(0.0, t0 + dt), n[1], n[2], max(1, min(127, int(v)))) + tuple(n[4:]))
    return out
