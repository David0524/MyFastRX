#!/usr/bin/env python3
"""Clear-rig check: the vial over its plate ground, rendered in-scene like Video 2's plates.
  <bpy python> tools/blender/clear_test.py DRUG WORLD OUT.png [SAMPLES] [SCALE]
Prints the mean RGB of the clear glass above and below the label next to the ground beside the vial at the same
height: clear glass should read as the ground seen through glass (same hue, a little darker/lighter), not milky."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
import vial as V
drug, world, out = sys.argv[1], sys.argv[2], sys.argv[3]
spp = int(sys.argv[4]) if len(sys.argv) > 4 else 32; scale = float(sys.argv[5]) if len(sys.argv) > 5 else 0.5
V.reset()
root, _ = V.build_vial(drug, loc=(0, 0, 0), rot_deg=0, name=drug)
V.rig_clear(world)
fh = V.VIAL_H * 1.18
cam = V.frame_cam(target_z_mm=V.VIAL_H / 2, frame_h_mm=fh, elev_deg=2.0, lens=100.0, fstop=16.0)
V.liquid_lights(cam, None, 'clear', [(drug, (0, 0), 0)])
V.render_settings(spp, scale, 0.25 if world != 'dark' else 0.0)
sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = 1000, int(1000 * fh / 36.0)
sc.camera.data.sensor_fit = 'VERTICAL'
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(out); w, h = im.size
px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(h, w, 4)[::-1, :, :3]
srgb = lambda a: (np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(np.clip(a, 0, None), 1 / 2.4) - 0.055) * 255)
def zrow(zmm):   # image row for a height on the vial axis (vertical frame = fh mm, centred on VIAL_H/2)
    return int(round((0.5 - (zmm - V.VIAL_H / 2) / fh) * h))
def box(zmm, x0, x1, dz=0.6):
    r0, r1 = zrow(zmm + dz), zrow(zmm - dz)
    return srgb(px[r0:r1, int(x0 * w):int(x1 * w)].reshape(-1, 3).mean(0))
lab_top, lab_bot = V.LABEL_Z0 + V.LABEL_H, V.LABEL_Z0
for nm, z in (('above label', (lab_top + V.Z_SH if hasattr(V, 'Z_SH') else lab_top + 2.2) if False else lab_top + 1.8),
              ('below label', lab_bot - 2.0), ('neck', V.Z_CU - 1.5)):
    g = box(z, 0.44, 0.56); bg = box(z, 0.02, 0.08)
    print('%-12s glass %s   ground beside %s' % (nm, tuple(int(v) for v in g), tuple(int(v) for v in bg)))
