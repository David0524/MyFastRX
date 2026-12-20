"""Surge XT 1.3.4 (GPL-3; output audio is ours) hosted headless as a VST3 in Spotify pedalboard.
Factory .fxp patches are loaded by swapping the patch chunk into the JUCE VST3 state (the plugin applies it on the
next audio block). Notes are rendered sample-accurately from (start_s, dur_s, midi, vel) tuples."""
import os, re, glob, struct, functools
import numpy as np, mido, pedalboard
from . import TOOLS, SR

VST = os.path.join(TOOLS, 'surge', 'usr', 'lib', 'vst3', 'Surge XT.vst3')
FX_VST = os.path.join(TOOLS, 'surge', 'usr', 'lib', 'vst3', 'Surge XT Effects.vst3')
PATCH_DIRS = ['/usr/share/surge-xt/patches_factory', '/usr/share/surge-xt/patches_3rdparty']
_T = ".ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+"   # JUCE MemoryBlock base64

def _dec(s):
    n, d = s.split('.', 1); n = int(n); out = bytearray(n); pos = 0
    for ch in d:
        k = _T.find(ch)
        if k < 0: continue
        for i in range(6):
            b = pos + i
            if (k >> i) & 1 and b // 8 < n: out[b // 8] |= 1 << (b % 8)
        pos += 6
    return bytes(out)

def _enc(b):
    bits = np.unpackbits(np.frombuffer(b, np.uint8), bitorder='little')
    pad = (-len(bits)) % 6
    bits = np.concatenate([bits, np.zeros(pad, np.uint8)]).reshape(-1, 6)
    vals = (bits * (1 << np.arange(6))).sum(1)
    return f"{len(b)}." + ''.join(_T[v] for v in vals)

@functools.lru_cache(None)
def find_patch(name):
    """'Plucks/Nice Pluck 3' or just 'Nice Pluck 3'."""
    for d in PATCH_DIRS:
        for f in glob.glob(os.path.join(d, '**', '*.fxp'), recursive=True):
            rel = os.path.relpath(f, d)[:-4]
            if rel == name or os.path.basename(rel) == name or rel.endswith('/' + name): return f
    raise FileNotFoundError(name)

class Surge:
    def __init__(self, patch, params=None):
        self.p = pedalboard.load_plugin(VST)
        self.patch = patch
        fxp = open(find_patch(patch), 'rb').read()
        assert fxp[:4] == b'CcnK', 'not an fxp'
        raw = self.p.raw_state; x = raw[8:].rstrip(b'\0').decode('latin1')
        x = re.sub(r'<IComponent>[^<]*</IComponent>', '<IComponent>' + _enc(fxp[60:]) + '</IComponent>', x)
        xb = x.encode('latin1')
        self.p.raw_state = b'VC2!' + struct.pack('<I', len(xb) + 1) + xb + b'\0'
        self.p([], duration=0.05, sample_rate=SR, reset=False)          # applies the patch
        for k, v in (params or {}).items(): setattr(self.p, k, v)

    def loaded_name(self):
        s = self.p.raw_state.decode('latin1'); m = re.search(r'<IComponent>([^<]*)</IComponent>', s)
        m2 = re.search(rb'<meta name="([^"]*)"', _dec(m.group(1))); return m2.group(1).decode() if m2 else None

    def render(self, notes, duration, tail=2.0, cc=None, pitchbend=None):
        """notes: iterable of (start_s, dur_s, midi, vel 1-127). cc: list of (t, controller, value).
        pitchbend: list of (t, value -8192..8191). Returns float32 (2, N)."""
        ev = []
        for s, d, n, v in notes:
            ev.append((max(0.0, s), 1, mido.Message('note_on', note=int(n), velocity=int(max(1, min(127, v))))))
            ev.append((max(0.0, s + d), 0, mido.Message('note_off', note=int(n), velocity=64)))
        for t, c, v in (cc or []): ev.append((t, 2, mido.Message('control_change', control=c, value=int(v))))
        for t, v in (pitchbend or []): ev.append((t, 2, mido.Message('pitchwheel', pitch=int(v))))
        ev.sort(key=lambda e: (e[0], e[1]))
        msgs = [(bytes(m.bytes()), t) for t, _, m in ev]
        out = self.p(msgs, duration=duration + tail, sample_rate=SR, num_channels=2, buffer_size=256, reset=True)
        return np.asarray(out, np.float32)
