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
    fps = t['fps']; ev = t['music']['events']; s = lambda f: round(f / fps, 4)
    acc = [e for e in ev if e['kind'] == 'accent']
    price = [s(e['f']) for e in acc if 'price' in e['label'].lower()]
    bens = [s(e['f']) for e in acc if 'benefit' in e['label'].lower()]
    other = [s(e['f']) for e in acc if s(e['f']) not in price + bens]
    one = lambda k: s(next(e['f'] for e in ev if e['kind'] == k))
    return {'impact': one('drop'), 'price1': price[0], 'price2': price[1], 'benefits': bens, 'accents': other,
            'gap': one('silence'), 'button': one('button'), 'end': t['duration_s']}

# timeline sfx kind -> (Wyzowl id or builder, gain offset dB). Client-safe: nothing tonal/chime-like.
def sfx_for(c):
    k, m = c['kind'], c['meaning'].lower()
    if k == 'impact':
        if c['f'] == 0 or 'end card' in m: return 'IMPACT', 0
        return ('impact-heavy-soft' if 'felt' in m else 'impact-medium-firm'), 0
    if k == 'pop': return 'pop-medium-in', -2
    if k == 'whoosh': return 'whoosh-fast-medium', 0
    if k == 'fall': return 'whoosh-fast-soft', 0
    if k == 'glass': return 'GLASSLESS', 0                  # price lands: soft padded thud + round pop, no tink
    if k == 'shimmer': return 'swish-soft', -6              # light sweep: faint air, no sparkle
    if k == 'liquid': return 'foley-fabric-slide', -4
    if k == 'swipe': return 'writing-marker-tick', 0         # pen strike
    if k == 'riser': return 'RISER', 0
    if k == 'tick': return 'writing-pen-tick', 2 if 'check' in m else 0
    if k == 'sting': return None, 0                          # logo: carried by the music (no chime sting)
    return None, 0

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
            rc, rcs = sfxlib.reverse_crash(0.9); out.append(Sfx(c['id'] + '_revcrash', rc, (c['f_end'] + 15) / fps - 0.005, rcs, gain_db=gain - 2))
            continue
        if sid == 'GLASSLESS':
            a, sy = sfxlib.wz('impact-medium-soft'); out.append(Sfx(c['id'] + '_thud', a, at, sy, gain_db=gain - 2))
            a, sy = sfxlib.wz('pop-large-in'); out.append(Sfx(c['id'] + '_pop', a, at, sy, gain_db=gain - 3)); continue
        a, sy = sfxlib.wz(sid)
        info = sfxlib.wz_info(sid)
        if c['sync'] == 'end' and 'f_end' in c: at = c['f_end'] / fps
        elif c['sync'] == 'transient': sy = info['timing'].get('onset', sy) if info['sync']['meets'] != 'instant' else sy
        out.append(Sfx(c['id'], a, at, sy, gain_db=gain))
    return out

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
    bed = V2A.build(sync=S, name=name + '_bed'); bed.sfx = sfx
    master, _, _, _ = render_song(bed, OUT)
    g_bed = json.load(open(os.path.join(OUT, name + '_bed_meta.json')))['master_gain_db']
    vo = load_vo(a.vo, a.vo_offset)
    s2 = V2A.build(sync=S, name=name + '_ducked'); s2.sfx = sfx; s2.duck_key = vo
    s2.duck = {'depth_db': 4, 'mid_extra_db': 3, 'thresh_db': -42, 'knee_db': 10, 'attack_ms': 25, 'release_ms': 250}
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
