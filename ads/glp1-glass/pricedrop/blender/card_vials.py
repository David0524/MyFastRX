#!/usr/bin/env python3
"""The two end-card vials as standalone assets (for V1 and the shared end card): Cycles, lookdev vial.py, 128 spp,
2x the V2 card size, straight-alpha vial pass + a separate contact-shadow pass (shadow catcher on the sweep floor).
  $BL pricedrop/blender/card_vials.py -> assets/vial/card/vial_{sema,tirz}_{alpha,shadow}.png"""
import os, sys, json
sys.argv = [sys.argv[0]]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import render_plates as RP, bpy
OUT = os.path.join(RP.ROOT, 'assets', 'vial', 'card'); os.makedirs(OUT, exist_ok=True)
info = {}
ONLY_SHADOW = os.environ.get('CARD_ONLY_SHADOW') == '1'
for jid in [x for x in ('sema_card', 'tirz_card') if os.environ.get('CARD_ONLY', '') in ('', x)]:
    j = dict(next(x for x in RP.TL['plates'] if x['id'] == jid)); j['home'] = [j['home'][0], j['home'][1], j['home'][2] * 2]
    if not ONLY_SHADOW:
        root = RP.build(j, RP.TL['plates'][0]['params']['still']['fill'])
        rx, ry = RP.setup_render(j, 128, root)                      # transparent vial pass
        p = os.path.join(OUT, f'vial_{j["vial"]}_alpha.png')
        bpy.context.scene.render.filepath = p; bpy.ops.render.render(write_still=True); print('CARD', p, rx, ry, flush=True)
    root = RP.build(j, RP.TL['plates'][0]['params']['still']['fill'])
    rx, ry = RP.setup_render(j, 128, root)
    bpy.data.objects['sweep'].visible_camera = True               # the ratio pass needs the set seen by the camera
    bpy.context.scene.render.film_transparent = False
    p = os.path.join(OUT, f'vial_{j["vial"]}_shadow.png')       # lookdev ratio shadow pass (with / without the vial)
    RP.V.render_shadow_pass(p, [root]); print('CARD', p, flush=True)
    info[j['vial']] = dict(res=[rx, ry], vial_px_height=j['home'][2], rot_deg=j['rot'][0], elev_deg=RP.ELEV['card'])
json.dump(info, open(os.path.join(OUT, 'render_info.json'), 'w'), indent=1)
