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
                    emission=25.0 * math.sin(math.pi * sweep_p) + 1e-3)   # 40 -> 25 (orchestrator, option a): keeps the glass base within 20 levels of the ground while the light passes
        if ob is not None:
            ob.visible_diffuse = False; ob.visible_shadow = False; ob.visible_volume_scatter = False
            ob.visible_transmission = False   # clear glass: a reflected highlight only; seen through the thick base it hazed the glass
    return root

# ---------------------------------------------------------------- clear glass: the comp's own background behind the vial
# The client rejected milky glass ("Vial isn't transparent"): on transparent film the glass refracted the lookdev sweep
# and its lights, never the ad's background, so it read as a white bottle on navy. Now the studio sweep is hidden from
# transmission rays (it still lights the label and shows in reflections) and an emissive backdrop carrying EXACTLY the
# comp's background gradient sits behind the vial, seen only by transmission rays: camera rays miss it (the film stays
# transparent around the vial), rays through the glass/liquid see the real background. Side flags and edge strips stay.
def hex_rgb(h): return [int(h[i:i + 2], 16) for i in (1, 3, 5)]
def comp_bg(world, y_plate):   # the comp's ground at plate y (plates2d.mjs ground(): gradient over the 1920 px plate)
    W = TL['worlds'][world]; t = max(0.0, min(1.0, y_plate / TL['plate']['h'] if 'plate' in TL else y_plate / 1920))
    a, b = hex_rgb(W['bg_top']), hex_rgb(W['bg_bot'])
    if W.get('bg_split'): t = 0.0 if t <= W['bg_split'] else (t - W['bg_split']) / (1 - W['bg_split'])
    return [a[k] + (b[k] - a[k]) * t for k in range(3)]
def s2l(c): c /= 255.0; return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

_CAL = {}
def backdrop(j, rx, ry):
    """Camera-facing emissive plane 0.25 m behind the axis, gradient driven by screen y (Window coords) so through-glass
    rays see the comp colour of the plate row they land on. Stops calibrated through the view transform + exposure."""
    sc = bpy.context.scene; cam = sc.camera; bpy.context.view_layer.update()   # camera matrix_world is stale until updated
    y_top, y_bot = j['home'][1] - ry / 2, j['home'][1] + ry / 2
    want = [comp_bg(j['world'], y_top), comp_bg(j['world'], y_bot)]
    # a 1.5 m sphere around the vial (inside the studio): rays bent sideways/upward by the shoulder or the liquid surface
    # land on background colour too, never on the sweep, a light or the world
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1.5, location=(0, 0, VIAL_MM / 2 * V.MM))
    ob = bpy.context.active_object; ob.name = 'comp_backdrop'
    for pl in ob.data.polygons: pl.use_smooth = True
    m = bpy.data.materials.new('comp_backdrop_mat'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'; mix.clamp_factor = True
    nt.links.new(tc.outputs['Window'], sep.inputs[0]); nt.links.new(sep.outputs['Y'], mix.inputs['Factor'])   # 0 = bottom row
    nt.links.new(mix.outputs['Result'], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs['Surface'])
    em.inputs['Strength'].default_value = 1.0
    ob.data.materials.append(m)
    key = (j['id'], RIG[j['world']])
    if key not in _CAL: _CAL[key] = [calibrate(ob, mix, c) for c in want]
    mix.inputs['A'].default_value = (*_CAL[key][1], 1)    # bottom (Window y = 0)
    mix.inputs['B'].default_value = (*_CAL[key][0], 1)    # top
    ob.visible_camera = False; ob.visible_diffuse = False; ob.visible_glossy = False; ob.visible_shadow = False
    ob.visible_volume_scatter = False; ob.visible_transmission = True
    print(f'BACKDROP sphere r=1.5 m, transmission-only, comp gradient {[round(c) for c in want[0]]} -> {[round(c) for c in want[1]]}', flush=True)
    return ob, want

def calibrate(ob, mix, want8):
    """Emission (linear) that renders as sRGB `want8` through this scene's view transform/exposure: tiny flat renders,
    damped multiplicative updates (handles Khronos PBR Neutral's toe and shoulder)."""
    import numpy as np
    sc = bpy.context.scene; r = sc.render; keep = (r.resolution_x, r.resolution_y, sc.cycles.samples, sc.cycles.use_denoising, r.film_transparent, r.filepath)
    hide = [o for o in sc.objects if o is not ob and o.type == 'MESH' and not o.hide_render]
    for o in hide: o.hide_render = True
    ob.visible_camera = True; r.resolution_x = r.resolution_y = 8; sc.cycles.samples = 4; sc.cycles.use_denoising = False; r.film_transparent = False
    tgt = np.array([s2l(c) for c in want8]); e = np.maximum(tgt, 1e-4).copy()
    path = os.path.join(bpy.app.tempdir or '/tmp', 'cal.png')
    for it in range(10):
        mix.inputs['A'].default_value = mix.inputs['B'].default_value = (*e, 1)
        r.filepath = path; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(path, check_existing=False); px = np.empty(8 * 8 * 4, np.float32); im.pixels.foreach_get(px)
        got = px.reshape(-1, 4)[:, :3].mean(0); bpy.data.images.remove(im)
        got8 = [round((12.92 * g if g <= 0.0031308 else 1.055 * g ** (1 / 2.4) - 0.055) * 255, 1) for g in got]
        if max(abs(a - b) for a, b in zip(got8, want8)) < 0.6: break
        e = e * np.clip((tgt + 1e-4) / (got + 1e-4), 0.25, 4.0) ** 0.6
    print(f'BACKDROP cal want {[round(c, 1) for c in want8]} got {got8} after {it + 1} it', flush=True)
    for o in hide: o.hide_render = False
    ob.visible_camera = False
    r.resolution_x, r.resolution_y, sc.cycles.samples, sc.cycles.use_denoising, r.film_transparent, r.filepath = keep
    return [float(x) for x in e]

def setup_render(j, samples, root):
    expo = 0.25 if RIG[j['world']] == 'light' else 0.0
    V.render_settings(samples, 1.0, expo)
    sc = bpy.context.scene
    h = j['home'][2]; ppmm = h / VIAL_MM
    ry = int(round(VIAL_MM * FRAME_MARGIN * ppmm / 2)) * 2; rx = int(round(WIDTH_MM * ppmm / 2)) * 2
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = rx, ry, 100
    sc.camera.data.sensor_fit = 'VERTICAL'
    V.setup_transparent('vial', [root])
    sw = bpy.data.objects.get('sweep')
    if sw is not None: sw.visible_transmission = False      # the studio is never seen THROUGH the glass
    for o in sc.objects:                                     # nor any light: they light the label and draw reflections only
        if o.type == 'LIGHT': o.visible_transmission = False
    kk = bpy.data.objects.get('meniscus_kicker')             # lookdev's emissive meniscus card (navy rig): it was seen THROUGH
    if kk is not None: kk.visible_transmission = False       # the glass as a solid white band above the label (the client's
    #                                                          'not transparent'); it keeps its job as a reflection on the meniscus
    if sc.world is not None: sc.world.cycles_visibility.transmission = False
    backdrop(j, rx, ry)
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
                    vial_mm=VIAL_MM, frame_h_mm=VIAL_MM * FRAME_MARGIN, samples=a.samples, source='tools/blender/vial.py (lookdev)',
                    glass='clear: comp-background backdrop (transmission-only), sweep hidden from transmission')
        json.dump(meta, open(os.path.join(out, 'meta.json'), 'w'), indent=1)

if __name__ == '__main__':
    main()
