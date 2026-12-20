"""Song-as-data -> stems -> buses -> master. A song module builds a `Song` (grid, parts with notes in beats,
instrument specs, per-part processing, sends, sidechain/ducking, SFX events) and calls `render_song`.

Signal flow per part: instrument render (cached) -> part chain (EQ/comp/sat...) -> gain/pan -> sidechain gain
-> output bus; sends (post-fader) feed shared returns (Dragonfly plate/hall, tempo delay).
Buses: drums, bass, music, sfx (+ returns summed into 'fx'), each with its own chain; music-side buses can be
ducked from a VO key. Master: glue compression -> tone -> soft clip -> true-peak limiter -> loudness target."""
import os, json, hashlib, pickle
from dataclasses import dataclass, field
from typing import Callable, Optional
import numpy as np, soundfile as sf, pyloudnorm as pyln
from . import SR, ROOT
from . import fx
from .grid import Grid

CACHE = os.path.join(ROOT, 'audio', '_renders', '_cache')

@dataclass
class Inst:
    kind: str                     # 'surge' | 'sfz' | 'audio' (pre-rendered array via fn)
    ref: str = ''                 # patch name or sfz path (relative to LIBS)
    opts: dict = field(default_factory=dict)   # Surge params / SFZ kwargs (cc, transpose, seed, release...)
    fn: Optional[Callable] = None # for 'audio': fn(duration) -> (2, N)

@dataclass
class Part:
    name: str
    inst: Inst
    notes: list = field(default_factory=list)  # (beat, dur_beats, midi, vel[, opts]) at sounding pitch
    bus: str = 'music'
    gain_db: float = 0.0
    pan: float = 0.0
    chain: list = field(default_factory=list)  # callables (2,N)->(2,N)
    sends: dict = field(default_factory=dict)  # return name -> dB
    pump: Optional[dict] = None                # {'depth_db':6,'release_ms':180} keyed from song.pump_times
    gain_auto: Optional[list] = None           # [(beat, dB), ...] volume automation
    render_opts: dict = field(default_factory=dict)  # e.g. {'humanize_ms': 4, 'release': 0.2}
    cc: list = field(default_factory=list)     # Surge only: (beat, controller, value)
    pitchbend: list = field(default_factory=list)

@dataclass
class Sfx:
    name: str
    audio: np.ndarray             # (2, N)
    at_s: float                   # sync time in seconds (the moment the sound should "hit")
    sync_s: float = 0.0           # offset of the sound's own sync point from its start
    gain_db: float = 0.0
    pan: float = 0.0
    send_hall_db: Optional[float] = None

@dataclass
class Song:
    name: str
    grid: Grid
    bars: float
    parts: list
    sfx: list = field(default_factory=list)
    returns: dict = field(default_factory=dict)   # name -> fn(x)->wet  (e.g. lambda x: fx.reverb(x,'Plate',...))
    bus_chains: dict = field(default_factory=dict)
    pump_times_beats: list = field(default_factory=list)
    duck_key: Optional[np.ndarray] = None          # VO stem (2,N) for under-dialogue beds
    duck_exclude: list = field(default_factory=list)  # buses not ducked (e.g. 'hook': answers that only play in VO gaps)
    duck: dict = field(default_factory=dict)       # kwargs for fx.duck_from_key; applied to music/drums/bass/fx
    sfx_duck_db: float = 0.0                       # music dips under SFX hits by this much
    master: dict = field(default_factory=dict)     # target_lufs, ceiling_db, glue (bool), tone (list)
    tail_s: float = 2.5
    meta: dict = field(default_factory=dict)

    @property
    def length_s(self): return self.grid.sec(self.bars * self.grid.beats_per_bar)

# ----------------------------------------------------------------------------------------------------------
_SRC = hashlib.sha1(b''.join(open(os.path.join(os.path.dirname(__file__), f), 'rb').read() for f in ('sfz.py', 'surge.py'))).hexdigest()

def _key(*a):
    """Render-cache key: instrument + notes + options + the sampler/synth host source (edits invalidate the cache)."""
    return hashlib.sha1(pickle.dumps(a) + _SRC.encode()).hexdigest()[:20]

def render_inst(inst: Inst, notes_s, duration, render_opts=None, cc_s=None, pb_s=None):
    from . import LIBS
    os.makedirs(CACHE, exist_ok=True)
    if inst.kind == 'audio': return fx.st(inst.fn(duration))
    k = _key(inst.kind, inst.ref, sorted(inst.opts.items()) if inst.opts else None, [tuple(map(lambda v: round(v, 6) if isinstance(v, float) else (tuple(sorted(v.items())) if isinstance(v, dict) else v), n)) for n in notes_s], round(duration, 4), sorted((render_opts or {}).items()), cc_s, pb_s)
    f = os.path.join(CACHE, k + '.npy')
    if os.path.exists(f): return np.load(f)
    if inst.kind == 'surge':
        from .surge import Surge
        tr = inst.opts.get('transpose', 0)
        y = Surge(inst.ref, inst.opts.get('params')).render([(n[0], n[1], n[2] + tr, n[3]) for n in notes_s], duration,
                                                             cc=cc_s, pitchbend=pb_s, **(render_opts or {}))
    elif inst.kind == 'sfz':
        from .sfz import SFZ
        p = inst.ref if os.path.isabs(inst.ref) else os.path.join(LIBS, inst.ref)
        s = SFZ(p, **inst.opts)
        y = s.render(notes_s, duration, **(render_opts or {}))
    else: raise ValueError(inst.kind)
    np.save(f, y.astype(np.float32)); return y

def _notes_to_s(grid, notes, offset_s=0.0):
    out = []
    for n in notes:
        b, d, m, v = n[:4]
        s = grid.sec(b) + offset_s; e = grid.sec(b + d) + offset_s
        out.append((s, max(0.01, e - s), m, v) + ((n[4],) if len(n) > 4 else ()))
    return out

def lufs(x):
    x = fx.st(x)
    if x.shape[1] < SR * 0.5: return -70.0
    return pyln.Meter(SR).integrated_loudness(x.T.astype(np.float64))

def render_song(song: Song, outdir, stems=True, verbose=True):
    os.makedirs(outdir, exist_ok=True)
    N = int((song.length_s + song.tail_s) * SR)
    buses = {}; sends = {}; part_out = {}
    pump = None
    if song.pump_times_beats:
        pump_t = [song.grid.sec(b) for b in song.pump_times_beats]
    for p in song.parts:
        ns = _notes_to_s(song.grid, p.notes)
        cc_s = [(song.grid.sec(b), c, v) for b, c, v in p.cc] or None
        pb_s = [(song.grid.sec(b), v) for b, v in p.pitchbend] or None
        ro = dict(p.render_opts); ro.setdefault('tail', song.tail_s + 0.5)
        y = fx.pad_to(fx.st(render_inst(p.inst, ns, song.length_s, ro, cc_s, pb_s)), N)
        for f in p.chain: y = fx.pad_to(fx.st(f(y)), N)
        if p.pan: y = fx.pan(y, p.pan)
        y = y * fx.db(p.gain_db)
        if p.gain_auto:
            pts = [(song.grid.sec(b), fx.db(g)) for b, g in p.gain_auto]
            y = y * fx.automation(N, pts)[None, :]
        if p.pump and song.pump_times_beats:
            y = y * fx.pump_curve(N, pump_t, **p.pump)[None, :]
        part_out[p.name] = y
        buses[p.bus] = buses.get(p.bus, 0) + y
        for r, g in p.sends.items(): sends[r] = sends.get(r, 0) + y * fx.db(g)
    # SFX
    sfx_bus = np.zeros((2, N), np.float32); sfx_times = []
    for s in song.sfx:
        a = fx.st(s.audio) * fx.db(s.gain_db)
        if s.pan: a = fx.pan(a, s.pan)
        i = int(round((s.at_s - s.sync_s) * SR))
        if i < 0: a = a[:, -i:]; i = 0
        j = min(N, i + a.shape[1]); sfx_bus[:, i:j] += a[:, :j - i]; sfx_times.append(s.at_s)
        if s.send_hall_db is not None and 'hall' in song.returns:
            tmp = np.zeros((2, N), np.float32); tmp[:, i:j] = a[:, :j - i]
            sends['hall'] = sends.get('hall', 0) + tmp * fx.db(s.send_hall_db)
    if song.sfx: buses['sfx'] = buses.get('sfx', 0) + sfx_bus
    # returns
    fxbus = np.zeros((2, N), np.float32)
    for r, x in sends.items():
        if r in song.returns: fxbus += fx.pad_to(fx.st(song.returns[r](x)), N)
    buses['fx'] = buses.get('fx', 0) + fxbus
    # bus processing
    for b in list(buses):
        y = fx.pad_to(fx.st(buses[b]), N)
        for f in song.bus_chains.get(b, []): y = fx.pad_to(fx.st(f(y)), N)
        buses[b] = y
    # SFX-keyed dip and VO-keyed ducking on musical buses
    music_buses = [b for b in buses if b != 'sfx']
    if song.sfx_duck_db and sfx_times:
        g = fx.pump_curve(N, sfx_times, depth_db=song.sfx_duck_db, attack_ms=2, hold_ms=60, release_ms=220)
        for b in music_buses: buses[b] = buses[b] * g[None, :]
    duck_amt = None
    if song.duck_key is not None:
        key = fx.pad_to(fx.st(song.duck_key), N)
        for b in music_buses:
            if b in song.duck_exclude: continue
            buses[b], duck_amt = fx.duck_from_key(buses[b], key, **song.duck)
    mixbus = sum(buses.values())
    # master
    m = song.master
    y = mixbus.copy()
    if m.get('mono_below'): y = fx.mono_below(y, m['mono_below'])
    if m.get('glue', True): y = fx.comp(y, thresh=m.get('glue_thresh', -14), ratio=2.0, attack_ms=30, release_ms=150)
    if m.get('tone'): y = fx.eq(y, m['tone'])
    target = m.get('target_lufs', -14.0); ceil = m.get('ceiling_db', -1.0)
    if m.get('fixed_gain_db') is not None:          # e.g. a ducked variant measured at the bed's own gain
        g_db = m['fixed_gain_db']; z = y * fx.db(g_db)
        if m.get('soft_clip', True): z = fx.soft_clip(z, ceil + 0.6, knee=0.75)
        z = fx.limiter(z, ceil - 0.15)
    else:
        g_db = target - lufs(y)
        for _ in range(4):
            z = y * fx.db(g_db)
            if m.get('soft_clip', True): z = fx.soft_clip(z, ceil + 0.6, knee=0.75)
            z = fx.limiter(z, ceil - 0.15)
            err = target - lufs(z)
            if abs(err) < 0.1: break
            g_db += err
    master = z
    # fades: 5 ms in, natural tail then 30 ms out at the very end
    master[:, :int(0.005 * SR)] *= np.linspace(0, 1, int(0.005 * SR))[None, :]
    master[:, -int(0.03 * SR):] *= np.linspace(1, 0, int(0.03 * SR))[None, :]
    trim = _trim_tail(master)
    master = master[:, :trim]
    base = os.path.join(outdir, song.name)
    sf.write(base + '_master.wav', master.T, SR, subtype='PCM_24')
    if stems:
        os.makedirs(base + '_stems', exist_ok=True)
        lin = fx.db(g_db)
        for b, y in buses.items():
            sf.write(os.path.join(base + '_stems', f'{b}.wav'), (y[:, :trim] * lin).T, SR, subtype='FLOAT')
    meta = {'name': song.name, 'bpm': song.grid.bpm, 'fps': song.grid.fps, 'bars': song.bars,
            'length_s': song.length_s, 'master_gain_db': g_db, **song.meta}
    json.dump(meta, open(base + '_meta.json', 'w'), indent=1, default=str)
    if verbose: print(f'{song.name}: {master.shape[1] / SR:.2f}s, {lufs(master):.2f} LUFS, TP {fx.true_peak_db(master):.2f} dBTP')
    return master, buses, part_out, duck_amt

def _trim_tail(x, floor_db=-70):
    a = np.abs(x).max(0); thr = fx.db(floor_db)
    idx = np.nonzero(a > thr)[0]
    return min(x.shape[1], (idx[-1] + int(0.05 * SR)) if len(idx) else x.shape[1])

def mp3(wav, out, kbps=256):
    import subprocess
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-codec:a', 'libmp3lame', '-b:a', f'{kbps}k', out], check=True)
