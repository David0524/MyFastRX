#!/usr/bin/env python3
"""Cycles vial sprites for the Video 2 animatic and final, built ONLY with the lookdev vial (tools/blender/vial.py).

Every job in timeline_<vo>.json `plates` is one vial, alone, its angle locked for the shot, rendered on transparent
film with the lookdev rig (sweep hidden from the camera but still refracted/reflected by the glass), cropped tight.
The compositor (pricedrop/web/plates2d.mjs) moves/scales these sprites in 2D, so 3D cost is only:
  still per job + light-sweep sequences (a moving strip light) + the liquid-level sequence (fill per frame).
Render names are voice-independent ('still', 'sweep_000'.., 'fill_000'..), so both VO versions share them.

  BL=<bpy 5.3.1 python>; $BL pricedrop/blender/render_plates.py [--jobs sema_hero,...] [--only still] [--samples 128]
      [--force] [--list]       -> pricedrop/plates/<job>/<name>.png (16-bit RGBA, straight alpha) + meta.json
Run tools/blender/fetch_assets.sh and python3 tools/blender/label_art.py once first (vial.py's assets).
"""
import argparse, json, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); PD = os.path.dirname(HERE); ROOT = os.path.dirname(PD)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'blender'))
import bpy                      # noqa: E402
import vial as V                # noqa: E402  (the lookdev session's module; main() is not run on import)

TL = json.load(open(os.path.join(PD, 'timeline_gia4.json')))    # plate jobs are identical in both voice timelines
DRUG = dict(sema='semaglutide', tirz='tirzepatide')
RIG = dict(light='light', dark='navy', end='light')
VIAL_MM = V.VIAL_H              # 51 mm incl. the flip-off button: the sprite's "on-screen height" maps to this
FRAME_MARGIN = 1.18             # frame height = vial height x this (room for highlights, refraction, blur)
WIDTH_MM = 36.0                 # sprite width in mm (vial 24 mm + crown/rim highlights + margin)
ELEV = dict(hero=2.0, pair=2.0, card=9.0)   # client-reference vial: near-frontal like the client PNGs; at 2 deg the liquid surface reads as a thin meniscus line, not a dark band (7 deg showed a ~1.5 mm ellipse)

def job_kind(j): return 'card' if j.get('card') else ('pair' if j['id'].endswith('_pair') else 'hero')

def build(j, fill, sweep_p=None):
    V.reset()
    root, _ = V.build_vial(DRUG[j['vial']], loc=(0, 0, 0), rot_deg=j['rot'][0], name=j['id'], fill=fill)
    (V.rig_light if RIG[j['world']] == 'light' else V.rig_navy)()
    fh = VIAL_MM * FRAME_MARGIN
    cam = V.frame_cam(target_z_mm=VIAL_MM / 2, frame_h_mm=fh, elev_deg=ELEV[job_kind(j)], lens=100.0, fstop=16.0)   # on the rig axis
    V.liquid_lights(cam, fill, RIG[j['world']], [(DRUG[j['vial']], (0, 0), j['rot'][0])])   # lookdev meniscus kicker + cap light
    if sweep_p is not None:   # the travelling light: a tall thin emissive strip crossing in front, left -> right (smoothstep).
        # Glossy/transmission-only (diffuse visibility off), so it draws one moving highlight down the glass, cap and
        # crimp without washing the paper label.
        e = sweep_p * sweep_p * (3 - 2 * sweep_p); x = -0.07 + 0.14 * e
        ob = V.card('sweep_strip', (0.012, 0.16), (x, -0.16, 0.03), (x * 0.15, 0, 0.026), color=(1, 1, 1, 1),
                    emission=40.0 * math.sin(math.pi * sweep_p) + 1e-3)
        if ob is not None:
            ob.visible_diffuse = False; ob.visible_shadow = False; ob.visible_volume_scatter = False
    return root

def setup_render(j, samples, root):
    expo = 0.25 if RIG[j['world']] == 'light' else 0.0
    V.render_settings(samples, 1.0, expo)
    sc = bpy.context.scene
    h = j['home'][2]; ppmm = h / VIAL_MM
    ry = int(round(VIAL_MM * FRAME_MARGIN * ppmm / 2)) * 2; rx = int(round(WIDTH_MM * ppmm / 2)) * 2
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = rx, ry, 100
    sc.camera.data.sensor_fit = 'VERTICAL'
    V.setup_transparent('vial', [root])
    return rx, ry

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jobs', default=None); ap.add_argument('--only', default=None, help='comma list of render names (e.g. still)')
    ap.add_argument("--samples", type=int, default=128); ap.add_argument('--force', action='store_true'); ap.add_argument('--list', action='store_true')
    # GitHub Actions fan-out (.github/workflows/v2-render.yml): --shard I/N keeps every N-th (job, render) pair of the
    # flattened list, starting at I; --out-root writes <out-root>/<job>/ instead of pricedrop/plates/<job>/
    ap.add_argument('--shard', default=None); ap.add_argument('--out-root', default=None)
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    jobs = [j for j in TL['plates'] if not a.jobs or j['id'] in a.jobs.split(',')]
    if a.list:
        for j in jobs: print(j['id'], len(j['renders']), 'renders, home', j['home'])
        return
    for j in jobs:
        out = os.path.join(a.out_root or os.path.join(PD, 'plates'), j['id']); os.makedirs(out, exist_ok=True)
        names = [n for n in j['renders'] if not a.only or n in a.only.split(',')]
        if a.shard:
            si, sn = map(int, a.shard.split('/')); flat = [(jj['id'], n) for jj in jobs for n in jj['renders']]
            mine = {k for i, k in enumerate(flat) if i % sn == si}; names = [n for n in names if (j['id'], n) in mine]
            if not names: continue
        todo = [n for n in names if a.force or not os.path.exists(os.path.join(out, n + '.png'))]
        built_key, root, rx, ry = None, None, 0, 0
        spp = a.samples      # 128 for everything visible (lookdev: hero quality; 64 can boil on glass in motion)
        for n in todo:
            prm = j['params'][n]; sw = prm['sweep']['p'] if prm.get('sweep') else None
            key = (prm['fill'], sw)
            if key != built_key:
                root = build(j, prm['fill'], sw); rx, ry = setup_render(j, spp, root); built_key = key
            bpy.context.scene.render.filepath = os.path.join(out, n + '.png')
            t0 = time.time(); bpy.ops.render.render(write_still=True)
            print(f'PLATE {j["id"]}/{n} {rx}x{ry} {a.samples}spp {time.time() - t0:.1f}s', flush=True)
        h = j['home'][2]; ppmm = h / VIAL_MM
        ry = int(round(VIAL_MM * FRAME_MARGIN * ppmm / 2)) * 2; rx = int(round(WIDTH_MM * ppmm / 2)) * 2
        # the vial's centre is the image centre (camera aims at half the vial height); crop in home-plate px
        meta = dict(job=j['id'], vial=j['vial'], world=j['world'], rig=RIG[j['world']], rot_deg=j['rot'][0], elev_deg=ELEV[job_kind(j)],
                    home=j['home'], crop=dict(x0=j['home'][0] - rx / 2, y0=j['home'][1] - ry / 2, w=rx, h=ry),
                    vial_mm=VIAL_MM, frame_h_mm=VIAL_MM * FRAME_MARGIN, samples=a.samples, source='tools/blender/vial.py (lookdev)')
        json.dump(meta, open(os.path.join(out, 'meta.json'), 'w'), indent=1)

if __name__ == '__main__':
    main()
