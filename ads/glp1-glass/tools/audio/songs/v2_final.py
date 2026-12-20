"""Video 2 final lock: "Glass House" (client pick, no chimes) on the pricedrop timeline, one mix per voice.
  python3 v2_final.py --vo ../../../vo/v2_pricedrop_vo_talia_take1.mp3 --tag talia [--vo-offset 0.0] [--sync sync.json]
Sync comes from pricedrop/timeline.json (music.events: drop, accents, benefits, silence, button; duration) and can be
overridden by a JSON of seconds {impact, price1, price2, benefits:[3], accents:[..], gap, button, end}.
SFX: the timeline's sfx[] cues as RECORDED CC0 foley (engine/foley.py: Kenney RPG foley, StarNinjas page flips) and real
drum-kit impacts, placed by measured onset/peak/end; nothing tonal ("I hate the chimes").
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
    """Timeline sfx[] -> RECORDED CC0 foley (engine/foley.py) + real drum-kit impacts; no synthesised SFX except
    the sine sub under the two big hits. Each sound is placed by its measured onset (transients), its energy peak
    (whooshes) or its end (scrapes/falls), per the cue's sync type."""
    from engine import foley as FO
    fps = t['fps']; out = []; land_n = flick_n = whoosh_n = 0
    for c in t['sfx']:
        k, m, at = c['kind'], c['meaning'].lower(), c['f'] / fps
        g = c['gain_db'] + offset_db
        end = c.get('f_end', c['f']) / fps
        if k == 'impact' and (c['f'] == 0 or 'end card' in m):
            a, sy = sfxlib.impact(33, wz_layer=False); out.append(Sfx(c['id'], a, at, sy, gain_db=g, send_hall_db=-14)); continue
        if k == 'impact' and ('felt more' in m or 'thud' in m): a, sy = FO.thud_felt()
        elif k == 'impact': a, sy = FO.soft_land(land_n); land_n += 1
        elif k == 'stamp': a, sy = FO.stamp()
        elif k == 'paper' and ('scrape' in m or 'strike' in m):
            a, sy = FO.paper_scrape(max(0.1, end - at)); at = end
        elif k == 'paper' and ('parcel' in m or 'thump' in m): a, sy = FO.parcel()
        elif k == 'paper': a, sy = FO.card_flick(flick_n); flick_n += 1
        elif k in ('whoosh', 'fall'):
            a, sy = FO.whoosh(whoosh_n); whoosh_n += 1
            if c['sync'] == 'end': at = end - 0.04          # peak just before the landing
        elif k == 'riser':
            a, sy = sfxlib.reverse_crash(max(0.4, end - at + 0.1)); at = end
        else: continue
        out.append(Sfx(c['id'], a, at, sy, gain_db=g))
    return out

def level_cues(sfx, t, music):
    """Set each SFX gain relative to the music in its window: rel = +3 dB at timeline gain -8, sliding 0.5 dB per dB of
    timeline gain, clamped to [-6, +4] (key hits clearly read, minor ones tucked). Big impacts (f0, end card) keep their
    designed level. Also checks placement in isolation (onset or peak vs the sync time, in frames)."""
    rms = lambda y: np.sqrt(np.mean(y ** 2)) + 1e-9
    gains = {c['id']: c['gain_db'] for c in t['sfx']}; endsync = {c['id'] for c in t['sfx'] if c['sync'] == 'end'}
    felt = {c['id'] for c in t['sfx'] if 'felt more' in c['meaning'].lower()}
    rep = []
    for sx in sfx:
        base = sx.name.split('_revcrash')[0]
        if base in ('open_impact', 'end_hit') or base not in gains: continue
        pre, post = (0.25, 0.0) if base in endsync else (0.03, 0.12)     # end-synced sounds live before their sync point
        a0 = int((sx.at_s - pre) * SR); a1 = int((sx.at_s + post) * SR)
        m = music[:, max(0, a0):a1]
        if m.shape[1] < 100: continue
        own = FX.st(sx.audio); i0 = int((sx.sync_s - pre) * SR); seg = own[:, max(0, i0):max(0, i0) + (a1 - a0)]
        rel = float(np.clip(3.0 + 0.5 * (gains[base] - (-8.0)), -6.0, 4.0))
        if base in felt: rel = -2.0                                         # felt more than heard
        if base.startswith('riser'): rel = -2.0
        sx.gain_db = 20 * np.log10(rms(m) / rms(seg)) + rel
        # placement check in isolation
        e = np.sqrt(np.convolve(own.mean(0) ** 2, np.ones(96) / 96, 'same'))
        ref = int(np.argmax(e)) / SR if base.startswith(('whoosh', 'whip', 'fall')) else int(np.argmax(e > 0.5 * e.max())) / SR
        err = 'placed by its end (end-synced)' if base in endsync else round((ref - sx.sync_s) * 30, 2)
        rep.append({'cue': base, 'rel_to_music_db': round(rel, 1), 'placement_err_frames': err})
    return rep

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
    # pass 1: music without SFX, to level every cue against the music at its own moment
    probe = V2A.build(sync=S, name=name + '_probe'); probe.sfx = []; probe.parts += extras(S, V2A.G, S['end'])
    _, pbus, _, _ = render_song(probe, OUT, stems=False, verbose=False)
    pmusic = sum(v for k, v in pbus.items() if k != 'sfx')
    cue_report = level_cues(sfx, t, pmusic)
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
         'sfx': 'recorded CC0 foley (engine/foley.py) + real drum-kit impacts; per-cue level vs music and placement below',
         'cues': cue_report}
    json.dump(q, open(os.path.join(outd, 'v2_final_qc.json'), 'w'), indent=1, default=float)
    print('music:', summary(r1)); print('mix  :', summary(r2)); print('music under VO (LU):', q['music_under_vo_gap_lu'])

if __name__ == '__main__':
    main()
