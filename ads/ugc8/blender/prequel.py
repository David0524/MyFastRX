"""Hook B's 2-second product open (60 frames): darkness; a strip light travels down the hero phone's edge and finds
its navy frame; the camera eases in; the screen wakes on the signup's first frame. Remotion sets "Healthcare,
simplified." over it. Same phone, same studio pieces as shot 2, lit low-key.
  python prequel.py -- --tex DIR --hdri FILE --out DIR [--fmt 4x5|9x16] [--scale 1] [--samples 40]"""
import argparse, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy, bmesh
from mathutils import Vector, Euler, Matrix, Quaternion
import studio, phone
from kit import lin, link

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--tex", required=True); ap.add_argument("--hdri", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--fmt", default="4x5"); ap.add_argument("--scale", type=float, default=1.0)
ap.add_argument("--samples", type=int, default=40); ap.add_argument("--only", default="")
a = ap.parse_args(argv)
N = 60

def clamp(x, lo=0.0, hi=1.0): return max(lo, min(hi, x))
def smooth(t): t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10)
def span(f, a0, a1): return clamp((f - a0) / (a1 - a0))

bpy.ops.wm.read_factory_settings(use_empty=True)
W_PX, H_PX = (1080, 1350) if a.fmt == "4x5" else (1080, 1920)
studio.render_settings(W_PX, H_PX, a.samples, a.scale, motion_blur=True, threshold=0.025)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, N
sc.render.use_persistent_data = True
studio.world(a.hdri, strength=0.015)
studio.cyc("#1A2638")                               # the same sweep, dark navy-grey: it falls off to black
studio.flags()

phone.SCREEN_EMIT = 0.0
phone.SCREEN_DIFFUSE = 0.0
P = phone.build_phone(image_dir=os.path.join(a.tex, "screen"), frames=195, finish="navy")
root = P["root"]
# the screen wakes: emission strength animated on the screen material
em = [n for n in P["screen_mat"].node_tree.nodes if n.type == "EMISSION"][0]
P["screen_tex"].image_user.frame_duration = 1      # hold the UI's first frame (no typing, no empty slots)

# lights: a tall soft strip that travels down the phone's edge (glossy only, so it reads as a reflection),
# a faint top rim, and a soft blue wash on the backdrop behind
strip = studio.area("strip", (0.25, -0.05, 0.6), (0, 0, 0), 0.03, 0.0, "#F4F8FF", size_y=0.6)
rim = studio.area("rimtop", (-0.2, 0.35, 0.5), (0, 0, 0), 0.25, 0.0, "#DDEBFF")
wash = studio.area("wash", (0.0, 0.9, 0.3), (0.0, 1.3, 0.1), 1.2, 0.0, "#2F6BFF")
wash.visible_glossy = False

BASE = Euler((math.radians(90), 0, 0)).to_matrix().to_4x4()
cam_d = bpy.data.cameras.new("cam"); cam_d.sensor_fit = "HORIZONTAL"; cam_d.sensor_width = 19.2
cam_d.clip_start = 0.01; cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 4.0
cam = bpy.data.objects.new("cam", cam_d); link(cam); sc.camera = cam
cam.rotation_mode = "QUATERNION"

for f in range(N):
    bf = f + 1
    p = smooth(span(f, 0, N - 1))
    # the phone turns from edge-on toward the camera
    yaw = 62 - 40 * p
    m = Matrix.Translation((0, 0, 0.012)) @ Euler((math.radians(-10), 0, math.radians(yaw)), "XYZ").to_matrix().to_4x4() @ BASE
    root.matrix_world = m
    for path in ("location", "rotation_euler", "scale"): root.keyframe_insert(path, frame=bf)
    aim = m @ Vector((0.004, 0.0, 0.0)) + Vector((0, 0, 0.03 if a.fmt == '4x5' else 0.045))   # phone sits low: the headline needs the top
    dist = 0.64 - 0.10 * p
    az = math.radians(-8 + 10 * p)
    pos = aim + Vector((math.sin(az) * dist, -math.cos(az) * dist, 0.03 - 0.02 * p))
    cam.location = pos
    cam.rotation_quaternion = (aim - pos).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), math.radians(-6 + 5 * p))
    cam.keyframe_insert("location", frame=bf); cam.keyframe_insert("rotation_quaternion", frame=bf)
    cam_d.lens = 50 + 4 * p; cam_d.keyframe_insert("lens", frame=bf)
    cam_d.dof.focus_distance = ((m.to_translation()) - pos).length; cam_d.dof.keyframe_insert("focus_distance", frame=bf)
    # the strip slides from above the phone to below it across frames 2-40
    s = smooth(span(f, 2, 40))
    strip.location = (0.22, -0.10, 0.45 - 0.75 * s)
    strip.rotation_euler = (Vector((0, 0, 0.0)) - strip.location).to_track_quat("-Z", "Y").to_euler()
    strip.data.energy = 26.0 * math.sin(math.pi * clamp(span(f, 0, 46))) ** 0.7
    rim.data.energy = 9.0 * smooth(span(f, 14, 40))
    wash.data.energy = 26.0 * smooth(span(f, 20, 58))
    em.inputs["Strength"].default_value = 1.15 * smooth(span(f, 30, 50))
    for o in (strip,):
        o.keyframe_insert("location", frame=bf); o.keyframe_insert("rotation_euler", frame=bf)
    for l in (strip, rim, wash): l.data.keyframe_insert("energy", frame=bf)
    em.inputs["Strength"].keyframe_insert("default_value", frame=bf)

os.makedirs(a.out, exist_ok=True)
frames = [int(x) for x in a.only.split(",")] if a.only else range(1, N + 1)
for fr in frames:
    sc.frame_set(fr)
    sc.render.filepath = os.path.join(a.out, f"f_{fr:04d}.png")
    if os.path.exists(sc.render.filepath) and not a.only:
        continue
    bpy.ops.render.render(write_still=True)
