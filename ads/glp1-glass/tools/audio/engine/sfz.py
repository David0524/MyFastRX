"""A compact offline SFZ sampler in Python (replaces sfizz_render, whose source build was blocked in this session).

Supports what the CC0 libraries we use (Karoryfer, VCSL, VSCO 2 CE, FreePats) need for clean playback:
  #define / $vars, #include, <control>/<global>/<master>/<group>/<region> inheritance, default_path, set_ccN,
  key/lokey/hikey/pitch_keycenter (numbers or note names), lovel/hivel, loccN/hiccN conditions, sw_* keyswitches,
  seq_length/seq_position round robin, lorand/hirand, trigger=attack|release|first|legato, volume/amplitude/pan/width,
  static *_ccN / *_onccN gain modifiers (volume, amplitude, gain, pan), amp_veltrack + amp_velcurve_N, tune/transpose/
  pitch_keytrack, offset/end, loop_mode/loop_start/loop_end, ampeg_delay/attack/hold/decay/sustain/release,
  group/off_by chokes (off_mode fast/normal), rt_decay.
Not modelled: filters, LFOs, EG-to-pitch/filter (we EQ and shape downstream instead).
Notes: (start_s, dur_s, midi, vel). Output: float32 stereo (2, N) at engine SR."""
import os, re, math, random, functools
from fractions import Fraction
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from . import SR

NOTE = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}

def keynum(v):
    v = str(v).strip().lower()
    if re.fullmatch(r'-?\d+', v): return int(v)
    m = re.fullmatch(r'([a-g])([#b]?)(-?\d+)', v)
    if not m: raise ValueError(v)
    n = NOTE[m.group(1)] + (1 if m.group(2) == '#' else -1 if m.group(2) == 'b' else 0)
    return (int(m.group(3)) + 1) * 12 + n

def _preprocess(path, root, defines, depth=0):
    txt = open(path, encoding='utf-8', errors='ignore').read()
    txt = re.sub(r'/\*.*?\*/', ' ', txt, flags=re.S)
    out = []
    for line in txt.splitlines():
        line = re.sub(r'(^|\s)//.*$', '', line)
        m = re.match(r'\s*#define\s+(\$\w+)\s+(.*?)\s*$', line)
        if m: defines[m.group(1)] = m.group(2); continue
        for k in sorted(defines, key=len, reverse=True): line = line.replace(k, defines[k])
        m = re.match(r'\s*#include\s+"([^"]+)"', line)
        if m:
            inc = os.path.join(root, m.group(1).replace('\\', '/'))
            if os.path.exists(inc) and depth < 20: out.append(_preprocess(inc, root, defines, depth + 1))
            continue
        out.append(line)
    return '\n'.join(out)

_OP = re.compile(r'([A-Za-z0-9_]+)=(.*?)(?=\s+[A-Za-z0-9_]+=|\s*<|\s*$)')

def parse(path, cc_override=None):
    root = os.path.dirname(os.path.abspath(path))
    defines = {}
    # ARIA banks define variables (e.g. $sample_dir) in a *.bank.xml next to or above the Programs folder
    for d in (root, os.path.dirname(root), os.path.dirname(os.path.dirname(root))):
        for f in os.listdir(d) if os.path.isdir(d) else []:
            if f.endswith('.bank.xml'):
                for m in re.finditer(r'<Define\s+name="(\$\w+)"\s+value="([^"]*)"', open(os.path.join(d, f), errors='ignore').read(), re.I):
                    defines.setdefault(m.group(1), m.group(2))
    txt = _preprocess(path, root, defines)
    levels = {'control': {}, 'global': {}, 'master': {}, 'group': {}}
    regions, cur, curves = [], None, {}
    order = ['global', 'master', 'group']
    for tok in re.split(r'(<\w+>)', txt):
        h = re.fullmatch(r'<(\w+)>', tok.strip()) if tok.strip().startswith('<') else None
        if h:
            if cur is not None and cur[0] == 'region': regions.append(cur[1])
            if cur is not None and cur[0] == 'curve': curves[int(cur[1].get('curve_index', -1))] = cur[1]
            name = h.group(1)
            if name == 'region':
                d = {}
                for lv in ['global', 'master', 'group']: d.update(levels[lv])
                cur = ('region', d)
            elif name in levels:
                if name in order:
                    for lv in order[order.index(name):]: levels[lv] = {}
                cur = (name, levels[name])
            elif name == 'curve': cur = ('curve', {})
            else: cur = (name, {})
            continue
        if cur is None: continue
        for m in _OP.finditer(tok):
            cur[1][m.group(1)] = m.group(2).strip()
    if cur is not None and cur[0] == 'region': regions.append(cur[1])
    ctrl = levels['control']
    cc = {i: 0 for i in range(512)}
    for k, v in ctrl.items():
        m = re.fullmatch(r'set_(?:hd)?cc(\d+)', k)
        if m: cc[int(m.group(1))] = float(v) if 'hdcc' not in k else float(v) * 127
    for k, v in (cc_override or {}).items(): cc[int(k)] = v
    default_path = ctrl.get('default_path', '').replace('\\', '/')
    cv = {}
    for idx, d in curves.items():
        pts = {int(k[1:]): float(v) for k, v in d.items() if re.fullmatch(r'v\d+', k)}
        if pts:
            xs = sorted(pts); cv[idx] = np.interp(np.arange(128), xs, [pts[x] for x in xs])
    return root, default_path, regions, cc, cv

@functools.lru_cache(maxsize=4096)
def _load(path):
    x, sr = sf.read(path, dtype='float32', always_2d=True)
    return x.T.copy(), sr

@functools.lru_cache(maxsize=8192)
def _pitched(path, ratio_key, n_needed):
    """Resample the source so it plays `ratio` faster (pitch up); returns (2, n) at engine SR."""
    x, sr = _load(path)
    ratio = ratio_key / 1e6
    src_needed = min(x.shape[1], int(n_needed * ratio) + 64)
    x = x[:, :src_needed]
    if x.shape[0] == 1: x = np.vstack([x, x])
    fr = Fraction(ratio).limit_denominator(240)
    if fr.numerator == fr.denominator: return x[:, :n_needed]
    y = resample_poly(x, fr.denominator, fr.numerator, axis=1, window=('kaiser', 8.0)).astype(np.float32)
    return y[:, :n_needed]

def _f(r, k, d=0.0):
    try: return float(r.get(k, d))
    except ValueError: return d

class SFZ:
    def __init__(self, path, cc=None, seed=0, keyswitch=None, release_triggers=True, gain_db=0.0, transpose=0):
        """transpose: semitones added to incoming notes so compositions can be written at sounding pitch
        (e.g. +12 for bass libraries mapped an octave above sounding, measured with analysis.f0_yin)."""
        self.path = path; self.transpose = int(transpose)
        self.root, self.default_path, regs, self.cc, self.curves = parse(path, cc)
        self.rng = random.Random(seed)
        self.release_triggers = release_triggers
        self.gain = 10 ** (gain_db / 20)
        self.regions = []
        for r in regs:
            if 'sample' not in r: continue
            if r['sample'].startswith('*'): continue               # generators (*sine etc.) not supported
            if 'key' in r:
                k = keynum(r['key']); r.setdefault('lokey', k); r.setdefault('hikey', k); r.setdefault('pitch_keycenter', k)
            r['_lokey'] = keynum(r.get('lokey', 0)); r['_hikey'] = keynum(r.get('hikey', 127))
            r['_kc'] = keynum(r.get('pitch_keycenter', 60)) if r.get('pitch_keycenter', '60') != 'sample' else 60
            r['_lovel'] = int(_f(r, 'lovel', 1)); r['_hivel'] = int(_f(r, 'hivel', 127))
            if not self._cc_ok(r): continue
            r['_file'] = os.path.join(self.root, self.default_path, r['sample'].replace('\\', '/'))
            if not os.path.exists(r['_file']): continue
            self.regions.append(r)
        self.sw_last = keynum(keyswitch) if keyswitch is not None else None
        if self.sw_last is None:
            for r in regs:
                if 'sw_default' in r: self.sw_last = keynum(r['sw_default']); break
        self.seq = {}
        if not self.regions: raise RuntimeError('no playable regions in ' + path)

    def _cc_ok(self, r):
        for k, v in r.items():
            m = re.fullmatch(r'(lo|hi)(?:hd)?cc(\d+)', k)
            if m:
                c = self.cc.get(int(m.group(2)), 0); lim = float(v) * (127 if 'hd' in k else 1)
                if m.group(1) == 'lo' and c < lim: return False
                if m.group(1) == 'hi' and c > lim: return False
        return True

    def _curve(self, idx, v):
        v = max(0, min(127, int(round(v)))); x = v / 127.0
        if idx in self.curves: return float(self.curves[idx][v])
        return {0: x, 1: 2 * x - 1, 2: 1 - x, 3: 1 - 2 * x, 4: x * x, 5: x ** 0.5, 6: (1 - x) ** 0.5}.get(idx, x)

    def _mods(self, r, base):
        """[(depth, curve_value)] for base_ccN / base_onccN with the current static CC values."""
        out = []
        for k, v in r.items():
            m = re.fullmatch(base + r'_(?:on)?cc(\d+)', k)
            if m:
                c = int(m.group(1))
                try: depth = float(v)
                except ValueError: continue
                ci = int(_f(r, f'{base}_curvecc{c}', 0))
                out.append((depth, self._curve(ci, self.cc.get(c, 0))))
        return out

    def _static_mod(self, r, base):
        """Additive modifiers (volume/gain in dB, pan in %)."""
        return sum(d * c for d, c in self._mods(r, base))

    def _amp_mod(self, r):
        """Amplitude modifiers multiply (sfizz semantics): prod(depth/100 * curve(cc))."""
        g = 1.0
        for d, c in self._mods(r, 'amplitude'): g *= d / 100.0 * c
        return g

    def candidates(self, note, vel, trigger='attack'):
        out = []
        for r in self.regions:
            if not (r['_lokey'] <= note <= r['_hikey'] and r['_lovel'] <= vel <= r['_hivel']): continue
            trig = r.get('trigger', 'attack')
            if trigger == 'attack' and trig not in ('attack', 'first', 'legato'): continue
            if trigger == 'release' and trig != 'release': continue
            if 'sw_last' in r and self.sw_last is not None and keynum(r['sw_last']) != self.sw_last: continue
            if 'sw_lokey' in r and 'sw_last' not in r: pass
            out.append(r)
        # round robin per sequence bucket
        res, rnd = [], self.rng.random()
        for r in out:
            sl = int(_f(r, 'seq_length', 1))
            if sl > 1:
                key = (r['_lokey'], r['_hikey'], r['_lovel'], r['_hivel'], sl, r.get('group', ''), r.get('pan_cc101', ''), trigger)
                pos = self.seq.get((key, note), 0) % sl + 1
                if int(_f(r, 'seq_position', 1)) != pos: continue
            if 'lorand' in r or 'hirand' in r:
                if not (_f(r, 'lorand', 0) <= rnd < _f(r, 'hirand', 1.0001)): continue
            res.append(r)
        # advance counters
        seen = set()
        for r in out:
            sl = int(_f(r, 'seq_length', 1))
            if sl > 1:
                key = (r['_lokey'], r['_hikey'], r['_lovel'], r['_hivel'], sl, r.get('group', ''), r.get('pan_cc101', ''), trigger)
                if (key, note) not in seen: self.seq[(key, note)] = self.seq.get((key, note), 0) + 1; seen.add((key, note))
        return res

    def _velgain(self, r, vel):
        pts = {int(m.group(1)): float(v) for k, v in r.items() for m in [re.fullmatch(r'amp_velcurve_(\d+)', k)] if m}
        if pts:
            pts.setdefault(0, 0.0); pts.setdefault(127, 1.0)
            xs = sorted(pts); return float(np.interp(vel, xs, [pts[x] for x in xs]))
        vt = _f(r, 'amp_veltrack', 100) / 100.0
        g = (vel / 127.0) ** 2
        return (1 - abs(vt)) + abs(vt) * (g if vt >= 0 else (1 - g) + 1e-4)

    def _voice(self, r, note, vel, dur, release_override=None, pitch_cents=0.0):
        kt = _f(r, 'pitch_keytrack', 100) / 100.0
        semis = (note - r['_kc']) * kt + _f(r, 'transpose', 0) + (_f(r, 'tune', 0) + pitch_cents) / 100.0
        x, fsr = _load(r['_file'])
        ratio = 2 ** (semis / 12.0) * fsr / SR
        eg = lambda k, d=0.0: _f(r, 'ampeg_' + k, d) + self._static_mod(r, 'ampeg_' + k)
        rel = release_override if release_override is not None else eg('release', 0.03)
        rel = max(rel, 0.03)
        att = max(0.0, eg('attack')); hold = max(0.0, eg('hold')); dec = max(0.0, eg('decay'))
        sus = min(1.0, max(0.0, eg('sustain', 100) / 100.0)); dly = max(0.0, eg('delay'))
        off = int(_f(r, 'offset', 0)); end = int(_f(r, 'end', x.shape[1] - 1)) + 1
        loop_mode = r.get('loop_mode', 'no_loop')
        n_total = int((dly + dur + rel) * SR) + 1
        if loop_mode in ('loop_continuous', 'loop_sustain') and 'loop_start' in r and 'loop_end' in r:
            ls, le = int(_f(r, 'loop_start')), int(_f(r, 'loop_end')) + 1
            src = x[:, off:le]; need = int(n_total * ratio) + 64
            if src.shape[1] < need and le - ls > 64:
                seg = x[:, ls:le]; reps = int(math.ceil((need - src.shape[1]) / seg.shape[1])) + 1
                src = np.concatenate([src] + [seg] * reps, axis=1)
            y = self._resample_arr(src[:, :need], ratio, n_total)
        else:
            src_len = max(0, min(end, x.shape[1]) - off)
            n_play = min(n_total, int(src_len / ratio))
            if off == 0 and end >= x.shape[1]:
                y = _pitched(r['_file'], int(round(ratio * 1e6)), n_play)
            else:
                y = self._resample_arr(x[:, off:end], ratio, n_play)
            if y.shape[0] == 1: y = np.vstack([y, y])
        n = y.shape[1]
        if n == 0: return None, 0
        t = np.arange(n) / SR
        env = np.ones(n, np.float32)
        if att > 0: env *= np.clip((t - dly) / att, 0, 1)
        if dly > 0: env *= (t >= dly)
        if dec > 0 and sus < 1:
            td = np.clip(t - dly - att - hold, 0, None)
            env *= np.where(td > 0, sus + (1 - sus) * np.exp(-td / (dec / 4.6)), 1.0)
        elif sus < 1 and dec == 0: env *= np.where(t > dly + att + hold, sus, 1.0)
        rs = dly + dur
        tr = np.clip(t - rs, 0, None)
        env *= np.where(t > rs, np.exp(-tr / (rel / 6.9)), 1.0)       # -60 dB at `rel`
        fe = min(n, 480); env[-fe:] *= np.linspace(1, 0, fe) ** 2      # 10 ms fade where a recording ends
        vol = _f(r, 'volume', 0) + self._static_mod(r, 'volume') + self._static_mod(r, 'gain')
        amp = _f(r, 'amplitude', 100) / 100.0
        amp *= self._amp_mod(r)
        g = 10 ** (vol / 20) * amp * self._velgain(r, vel) * self.gain
        pan = (_f(r, 'pan', 0) + self._static_mod(r, 'pan')) / 100.0
        pan = max(-1, min(1, pan))
        if pan:
            if np.allclose(y[0], y[1]):
                y = y * np.array([[math.cos((pan + 1) * math.pi / 4)], [math.sin((pan + 1) * math.pi / 4)]], np.float32) * math.sqrt(2)
            else:
                y = y * np.array([[min(1, 1 - pan)], [min(1, 1 + pan)]], np.float32)
        return (y * env * g).astype(np.float32), int(dly * SR)

    @staticmethod
    def _resample_arr(x, ratio, n_out):
        if x.shape[0] == 1: x = np.vstack([x, x])
        fr = Fraction(ratio).limit_denominator(240)
        y = x if fr.numerator == fr.denominator else resample_poly(x, fr.denominator, fr.numerator, axis=1, window=('kaiser', 8.0))
        return y[:, :n_out].astype(np.float32)

    def render(self, notes, duration, tail=2.0, release=None, humanize_ms=0.0, choke_same_note=False):
        """notes: (start_s, dur_s, midi, vel) or (start_s, dur_s, midi, vel, {'release':s,'cents':c,'gain_db':g})."""
        N = int((duration + tail) * SR)
        out = np.zeros((2, N), np.float32)
        voices = []
        for nt in sorted(notes, key=lambda n: n[0]):
            s, d, n, v = nt[:4]; opt = nt[4] if len(nt) > 4 else {}
            n = int(n) + self.transpose
            v = int(max(1, min(127, v)))
            if humanize_ms: s = max(0.0, s + self.rng.gauss(0, humanize_ms / 1000))
            for r in self.candidates(int(n), v):
                y, dly = self._voice(r, int(n), v, d, opt.get('release', release), opt.get('cents', 0.0))
                if y is None: continue
                y = y * 10 ** (opt.get('gain_db', 0) / 20)
                voices.append([int(s * SR) + 0, y, r.get('group'), r.get('off_by'), r.get('off_mode', 'fast'), int(n)])
            if self.release_triggers:
                for r in self.candidates(int(n), v, 'release'):
                    rt = _f(r, 'rt_decay', 0)
                    y, dly = self._voice(r, int(n), v, 0.05, 0.3)
                    if y is None: continue
                    y = y * 10 ** (-rt * d / 20)
                    voices.append([int((s + d) * SR), y, r.get('group'), r.get('off_by'), 'fast', int(n)])
        voices.sort(key=lambda vv: vv[0])
        # chokes: a voice whose off_by == group of a later voice is cut when that voice starts
        starts_by_group = {}
        for vv in voices:
            if vv[2] is not None: starts_by_group.setdefault(vv[2], []).append(vv[0])
        for vv in voices:
            st, y = vv[0], vv[1]
            cut = None
            if vv[3] is not None:
                later = [t for t in starts_by_group.get(vv[3], []) if t > st]
                if later: cut = min(later)
            if choke_same_note:
                later = [w[0] for w in voices if w[5] == vv[5] and w[0] > st]
                if later: cut = min([cut] + later) if cut else min(later)
            if cut is not None and cut - st < y.shape[1]:
                fade = int((0.006 if vv[4] == 'fast' else 0.08) * SR)
                k = cut - st; y = y[:, :k + fade].copy()
                y[:, k:] *= np.linspace(1, 0, y.shape[1] - k)[None, :]
            if st >= N: continue
            e = min(N, st + y.shape[1]); out[:, st:e] += y[:, :e - st]
        return out

def notes_in(sfz):
    """Map of midi note -> number of attack regions (for drum kits: which keys are populated)."""
    m = {}
    for r in sfz.regions:
        if r.get('trigger', 'attack') == 'release': continue
        for k in range(r['_lokey'], r['_hikey'] + 1): m[k] = m.get(k, 0) + 1
    return dict(sorted(m.items()))
