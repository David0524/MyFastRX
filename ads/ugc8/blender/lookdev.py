"""Lookdev: the phone in the studio from several angles. Stills only.
  python lookdev.py -- --hdri FILE --screen PNG --out DIR [--scale 0.5 --samples 32 --only N]"""
import argparse, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Euler
import studio, phone

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--hdri", required=True); ap.add_argument("--screen", required=True)
ap.add_argument("--out", required=True); ap.add_argument("--scale", type=float, default=0.5)
ap.add_argument("--samples", type=int, default=32); ap.add_argument("--only", type=int, default=-1)
ap.add_argument("--finish", default="navy")
a = ap.parse_args(argv)

bpy.ops.wm.read_factory_settings(use_empty=True)
studio.render_settings(1080, 1350, a.samples, a.scale, motion_blur=False)
studio.world(a.hdri)
studio.cyc()
studio.light_rig()
studio.flags()
P = phone.build_phone(still=a.screen, finish=a.finish)
root = P["root"]

cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = "VERTICAL"; cam_d.sensor_height = 24
cam = bpy.data.objects.new("cam", cam_d); bpy.context.collection.objects.link(cam)
bpy.context.scene.camera = cam

def look(pos, tgt, roll=0.0):
    cam.location = pos
    q = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y")
    cam.rotation_euler = q.to_euler()
    cam.rotation_euler.rotate_axis("Z", math.radians(roll))

# (name, phone rotation XYZ deg, camera pos, target, lens, fstop, roll)
SHOTS = [
    ("front34",  (0, 0, 0),      (0.16, -0.30, 0.18), (0, 0, 0), 60, 4.0, 0),
    ("hero_tilt", (-18, 22, -8), (0.0, -0.36, 0.06), (0, 0, 0), 70, 5.6, 4),
    ("back34",   (0, 180, 20),   (0.18, -0.26, 0.14), (0, 0, 0), 60, 4.0, 0),
    ("edge_macro", (0, 0, 25),   (0.11, -0.09, 0.075), (0.03, -0.012, 0.045), 100, 4.0, 0),
    ("module_macro", (0, 180, 0), (0.03, -0.13, 0.10), (-0.016, -0.006, 0.058), 100, 4.0, 0),
    ("bottom",   (70, 0, 0),     (0.05, -0.17, -0.10), (0, -0.025, -0.069), 90, 4.0, 0),
]
# The screen faces +Z: stand the phone up for "front" views by rotating it to face -Y.
base = Euler((math.radians(90), 0, 0))
os.makedirs(a.out, exist_ok=True)
for i, (nm, rot, pos, tgt, lens, fstop, roll) in enumerate(SHOTS):
    if a.only >= 0 and i != a.only:
        continue
    e = Euler([math.radians(v) for v in rot])
    root.rotation_euler = (base.to_matrix() @ e.to_matrix()).to_euler() if nm not in ("bottom",) else e
    cam_d.lens = lens
    cam_d.dof.use_dof = True
    cam_d.dof.aperture_fstop = fstop
    cam_d.dof.focus_distance = (Vector(pos) - Vector(tgt)).length
    look(pos, tgt, roll)
    bpy.context.scene.render.filepath = os.path.join(a.out, f"{i}_{nm}.png")
    bpy.ops.render.render(write_still=True)
