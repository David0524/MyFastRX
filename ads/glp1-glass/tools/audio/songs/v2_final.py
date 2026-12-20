"""Video 2 final lock: "Glass House" (client pick, no chimes) on the pricedrop timeline, one mix per voice.
  python3 v2_final.py --vo ../../../vo/v2_pricedrop_vo_talia_take1.mp3 --tag talia [--vo-offset 0.0] [--sync sync.json]
Sync comes from pricedrop/timeline.json (music.events: drop, accents, benefits, silence, button; duration) and can be
overridden by a JSON of seconds {impact, price1, price2, benefits:[3], accents:[..], gap, button, end}.
SFX: the timeline's sfx[] cues, placed by their sync type, with client-safe substitutes: no glass tinks, shimmers,
tonal ticks or stings ("I hate the chimes") -> soft thuds, pops, pen ticks, airy swishes.
Outputs in audio/v2_final/<tag>/: music master (-14 LUFS / -1 dBTP, before the duck, music + SFX),
music ducked at mix level, mix preview (-14 LUFS / -1 dBTP) and QC."""
import os, sys, json, argparse, subprocess
sys.path.insert(0, os.path.dirname(__file__))
from common import *
import soundfile as sf
import v2a_glass_house as V2A
from engine import sfxlib, fx as FX
from engine.qc import report, summary

TL = os.path.join(ROOT, 'pricedrop', 'timeline.json')

def sync_from_timeline(t):
    """Map music.events to Glass House sync points by label (final timelines label each accent by what lands)."""
    fps = t['fps']; ev = t['music']['events']; s = lambda f: round(f / fps, 4)
    S = {'accents': [], 'benefits': []}
    for e in ev:
        k, L, x = e['kind'], e['label'].lower(), s(e['f'])
        if k == 'drop': S['impact'] = x
        elif k == 'fill': S['fill'] = x
        elif k == 'silence': S['gap'] = x
        elif k == 'button': S['button'] = x
        elif k == 'riser': S['riser'] = x
        elif k == 'accent':
            if '$58' in L or ('price' in L and 'price1' not in S and 'same' not in L): S['price1'] = x
            elif '$79' in L: S['price2'] = x
            elif 'myfastrx' in L: S['soft_accent'] = x
            elif any(w in L for w in ('same price', 'no stamps', 'delivered', 'benefit')): S['benefits'].append(x)
            else: S['accents'].append(x)
    S['end'] = t['duration_s']
    assert len(S['benefits']) == 3 and 'price1' in S and 'price2' in S, S
    return S

# timeline sfx kind -> Wyzowl id (CC0) or a designed stack. Client-safe: nothing tonal, no chimes/tinks/stings.
def sfx_for(c):
    k, m = c['kind'], c['meaning'].lower()
    if k == 'impact':
        if c['f'] == 0 or 'end card' in m: return 'IMPACT', 0
        if 'felt more' in m or 'thud' in m: return 'impact-heavy-soft', 0
        return 'impact-medium-soft', 0                       # price / benefit lands: soft, felted
    if k == 'paper':
        if 'scrape' in m or 'strike' in m: return 'foley-paper-slide', 0
        if 'parcel' in m or 'thump' in m: return 'PARCEL', 0
        return ('foley-paper-touch' if 'variation' in m else 'foley-card-touch'), 0
    if k == 'stamp': return 'STAMP', 0
    if k == 'pop': return 'pop-medium-in', -2
    if k == 'whoosh': return ('whoosh-fast-medium' if c['sync'] != 'end' else 'whoosh-fast-soft'), 0
    if k == 'fall': return 'whoosh-fast-soft', 0
    if k == 'glass': return 'GLASSLESS', 0
    if k == 'shimmer': return 'swish-soft', -6
    if k == 'liquid': return 'foley-fabric-slide', -4
    if k == 'swipe': return 'writing-marker-tick', 0
    if k == 'riser': return 'RISER', 0
    if k == 'tick': return 'writing-pen-tick', 0
    return None, 0                                           # sting etc.: the music carries it

def timeline_sfx(t, offset_db=-2.0):
    fps = t['fps']; out = []
    for c in t['sfx']:
        sid, g = sfx_for(c)
        if sid is None: continue
        at = c['f'] / fps; gain = c['gain_db'] + g + offset_db
        if sid == 'IMPACT':
            a, sy = sfxlib.impact(33); out.append(Sfx(c['id'], a, at, sy, gain_db=gain, send_hall_db=-14)); continue
        if sid == 'RISER':
            dur = (c['f_end'] - c['f']) / fps + 0.3
            a, sy = sfxlib.noise_riser(dur); out.append(Sfx(c['id'], a, c['f_end'] / fps, sy, gain_db=gain))
            continue
        if sid in ('STAMP', 'PARCEL', 'GLASSLESS'):
            parts = {'STAMP': [('props-book-close', 0), ('foley-card-touch', -2)],
                     'PARCEL': [('props-book-close', -3), ('impact-light-soft', -4)],
                     'GLASSLESS': [('impact-medium-soft', -2), ('pop-large-in', -3)]}[sid]
            for wid, gg in parts:
                a, sy = sfxlib.wz(wid); inf = sfxlib.wz_info(wid)
                out.append(Sfx(f"{c['id']}_{wid}", a, at, inf['timing'].get('onset', sy), gain_db=gain + gg))
            continue
        a, sy = sfxlib.wz(sid); info = sfxlib.wz_info(sid)
        if c['sync'] == 'end' and 'f_end' in c: at, sy = c['f_end'] / fps, info['timing'].get('body_end', info['timing']['audible_end'])
        elif c['sync'] == 'transient': sy = info['timing'].get('onset', sy)
        out.append(Sfx(c['id'], a, at, sy, gain_db=gain))
    return out

def extras(S, G, end):
    """Timeline extras Glass House doesn't have natively: the drum fill into the whip, a soft low accent on the logo."""
    from engine.mix import Part
    from engine import instruments as I, theory as T
    B = G.beats_at; ps = []
    if 'fill' in S:
        f0 = B(S['fill']); f1 = B(S['price2']) - 0.5
        notes = [(f0 + i * 0.25, 0.1, [I.SNARE, I.SNARE, I.TOM_MID, I.TOM_LO][i % 4], 80 + i * 4) for i in range(max(0, int((f1 - f0) * 4)))]
        ps.append(Part('fill', I.kit(I.RUSTY, seed=131), notes, bus='drums', gain_db=-6, chain=[lambda x: fx.hpf(x, 120, 2)], sends={'plate': -10}))
    if 'soft_accent' in S:
        a = B(S['soft_accent'])
        ps.append(Part('logo_accent', I.piano_steinway(seed=132), [(a, 3.0, n, 64, {'release': 1.5}) for n in (33, 45, 52)], gain_db=-8,
                       chain=[lambda x: fx.lpf(x, 2500, 2)], sends={'hall': -12}))
    return ps

def load_vo(path, offset):
    x = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    v = np.frombuffer(x, np.float32)
    if offset > 0: v = np.concatenate([np.zeros(int(offset * SR), np.float32), v])
    elif offset < 0: v = v[int(-offset * SR):]
    return np.vstack([v, v]).astype(np.float32)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--vo', required=True); ap.add_argument('--tag', required=True)
    ap.add_argument('--vo-offset', type=float, default=0.0); ap.add_argument('--sync'); ap.add_argument('--timeline', default=TL)
    ap.add_argument('--music-under-db', type=float, default=-6.0)
    a = ap.parse_args()
    t = json.load(open(a.timeline)); S = sync_from_timeline(t)
    if a.sync: S.update(json.load(open(a.sync)))
    print('sync', json.dumps(S))
    outd = os.path.join(ROOT, 'audio', 'v2_final', a.tag); os.makedirs(outd, exist_ok=True)
    name = f'v2_final_{a.tag}'
    sfx = timeline_sfx(t)
    bed = V2A.build(sync=S, name=name + '_bed'); bed.sfx = sfx; bed.parts += extras(S, V2A.G, S['end'])
    master, _, _, _ = render_song(bed, OUT)
    g_bed = json.load(open(os.path.join(OUT, name + '_bed_meta.json')))['master_gain_db']
    vo = load_vo(a.vo, a.vo_offset)
    s2 = V2A.build(sync=S, name=name + '_ducked'); s2.sfx = sfx; s2.parts += extras(S, V2A.G, S['end']); s2.duck_key = vo
    s2.duck = {'depth_db': 4, 'mid_extra_db': 3, 'thresh_db': -42, 'knee_db': 10, 'attack_ms': 50, 'release_ms': 400, 'hold_ms': 160, 'lookahead_ms': 50}
    s2.master['fixed_gain_db'] = g_bed + a.music_under_db
    ducked, _, _, _ = render_song(s2, OUT)
    n = int(S['end'] * SR)
    def cut(x):
        x = FX.pad_to(FX.st(x), n).copy(); f = int(0.5 * SR); x[:, -f:] *= np.linspace(1, 0, f)[None, :] ** 2; return x
    master, ducked, vo = cut(master), cut(ducked), cut(vo)
    master = FX.limiter(master * FX.db(-14.0 - lufs(master)), -1.15)
    vo = vo * FX.db(-15.0 - lufs(vo))
    mix = vo + ducked; g = -14.0 - lufs(mix)
    for _ in range(4):
        z = FX.limiter(mix * FX.db(g), -1.15); err = -14.0 - lufs(z)
        if abs(err) < 0.1: break
        g += err
    mix = z
    sf.write(os.path.join(outd, 'v2_music_master.wav'), master.T, SR, subtype='PCM_24')
    sf.write(os.path.join(outd, 'v2_music_ducked_at_mix_level.wav'), (ducked * FX.db(g)).T, SR, subtype='PCM_24')
    sf.write(os.path.join(outd, 'v2_mix_preview.wav'), mix.T, SR, subtype='PCM_24')
    mp3(os.path.join(outd, 'v2_mix_preview.wav'), os.path.join(outd, f'v2_mix_preview_{a.tag}.mp3'), 192)
    mp3(os.path.join(outd, 'v2_music_master.wav'), os.path.join(outd, 'v2_music_master.mp3'), 192)
    r1 = report(master, os.path.join(outd, 'v2_music_master.wav'), target_lufs=-14)
    r2 = report(mix, os.path.join(outd, 'v2_mix_preview.wav'), target_lufs=-14)
    r3 = report(ducked * FX.db(g), None, vo=vo * FX.db(g))
    q = {'sync_s': S, 'vo': os.path.basename(a.vo), 'vo_offset_s': a.vo_offset, 'music_under_vo_gap_lu': r3.get('music_under_vo_gap_lu'),
         'music_master': {k: r1[k] for k in ('lufs_i', 'true_peak_dbtp', 'tilt_rms_dev_db_63_8k', 'phone_loss_lu', 'flags')},
         'mix': {k: r2[k] for k in ('lufs_i', 'true_peak_dbtp', 'phone_loss_lu', 'flags')}, 'ffmpeg_mix': r2.get('ffmpeg_r128'),
         'sfx_substitutes': 'glass->soft thud+pop, shimmer->faint swish, tick->pen tick, sting->none (music carries the logo)'}
    json.dump(q, open(os.path.join(outd, 'v2_final_qc.json'), 'w'), indent=1, default=float)
    print('music:', summary(r1)); print('mix  :', summary(r2)); print('music under VO (LU):', q['music_under_vo_gap_lu'])

if __name__ == '__main__':
    main()
