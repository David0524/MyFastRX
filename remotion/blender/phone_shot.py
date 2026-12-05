"""UGC Video 8, shots 2-3 in 3D: a generic modern smartphone (built here, no third-party
model, no real phone's trade dress) playing the signup flow, with the camera orbiting it on
all three axes. Rendered with Cycles over a transparent background; Remotion puts the brand
backdrop behind it.

  python phone_shot.py -- --screen DIR --hdri FILE --out DIR [--w 1080 --h 1350]
                          [--samples 48] [--frames 1-150] [--scale 1.0] [--still N]

DIR holds the screen frames screen_0001.png ... (npx remotion render UGC8-phone-screen).
The HDRI is a Poly Haven studio HDRI (CC0), e.g. photo_studio_01_2k.hdr.
Run with a Python that has `bpy` (pip install bpy) or `blender -b -P phone_shot.py -- ...`.
"""
import argparse, math, os, sys
import bpy, bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--screen", required=True)
ap.add_argument("--hdri", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--w", type=int, default=1080)
ap.add_argument("--h", type=int, default=1350)
ap.add_argument("--samples", type=int, default=48)
ap.add_argument("--scale", type=float, default=1.0, help="resolution percentage / 100")
ap.add_argument("--frames", default="1-150")
ap.add_argument("--still", type=int, default=0, help="render one frame to out/still_N.png")
ap.add_argument("--save", default="", help="also save the .blend here")
a = ap.parse_args(argv)

# ---------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = a.samples
sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = a.w, a.h
sc.render.resolution_percentage = int(a.scale * 100)
sc.render.fps = 30
f0, f1 = (int(v) for v in a.frames.split("-"))
sc.frame_start, sc.frame_end = 1, 150
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.4
sc.view_settings.view_transform = "Standard"   # UI colours on the screen stay exact
sc.view_settings.look = "None"
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"

# HDRI world (lighting only: the film is transparent)
w = bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(a.hdri)
mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord")
mp.inputs["Rotation"].default_value = (0, 0, math.radians(110))
bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = 1.1
out = nt.nodes.new("ShaderNodeOutputWorld")
nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
nt.links.new(env.outputs["Color"], bg.inputs["Color"]); nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

# ---------------------------------------------------------------- materials
def pbsdf(name, color, metallic=0.0, rough=0.4, coat=0.0, ior=1.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["IOR"].default_value = ior
    return m

def srgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

M_FRAME = pbsdf("frame_aluminium", srgb("#C9CED6"), metallic=1.0, rough=0.22)
M_BACK = pbsdf("back_frosted_glass", srgb("#DCE5F2"), rough=0.42, coat=0.6)
M_BEZEL = pbsdf("front_black_glass", (0.004, 0.004, 0.005), rough=0.05, coat=1.0)
M_LENS = pbsdf("lens_glass", (0.002, 0.002, 0.003), rough=0.02, coat=1.0)
M_RING = pbsdf("lens_ring", srgb("#B9BFC8"), metallic=1.0, rough=0.18)

# the screen: emission from the image sequence + a glossy cover-glass reflection by fresnel
M_SCREEN = bpy.data.materials.new("screen"); M_SCREEN.use_nodes = True
n = M_SCREEN.node_tree; n.nodes.clear()
tc = n.nodes.new("ShaderNodeTexCoord")
img = n.nodes.new("ShaderNodeTexImage"); img.interpolation = "Cubic"; img.extension = "CLIP"
first = sorted(f for f in os.listdir(a.screen) if f.endswith(".png"))[0]
im = bpy.data.images.load(os.path.join(a.screen, first)); im.source = "SEQUENCE"
img.image = im
iu = img.image_user; iu.frame_duration = 150; iu.frame_start = 1; iu.frame_offset = 0; iu.use_auto_refresh = True
em = n.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0
gl = n.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.03
fr = n.nodes.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.5
mx = n.nodes.new("ShaderNodeMixShader"); o = n.nodes.new("ShaderNodeOutputMaterial")
n.links.new(tc.outputs["Generated"], img.inputs["Vector"])
n.links.new(img.outputs["Color"], em.inputs["Color"])
n.links.new(fr.outputs["Fac"], mx.inputs["Fac"])
n.links.new(em.outputs["Emission"], mx.inputs[1]); n.links.new(gl.outputs["BSDF"], mx.inputs[2])
n.links.new(mx.outputs["Shader"], o.inputs["Surface"])

# ---------------------------------------------------------------- geometry
def rounded_slab(name, w, h, t, r, segs=24, rim=0.0, rim_segs=4, mat=None, loc=(0, 0, 0)):
    """A w x h x t slab (x, y, z) with corner radius r in plan and an optional rim bevel."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * w, v.co.y * h, v.co.z * t))
    vert_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-9]
    bmesh.ops.bevel(bm, geom=vert_edges, offset=r, segments=segs, affect="EDGES", profile=0.5)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    ob.location = loc
    if rim > 0:
        bv = ob.modifiers.new("rim", "BEVEL"); bv.width = rim; bv.segments = rim_segs
        bv.limit_method = "ANGLE"; bv.angle_limit = math.radians(60); bv.harden_normals = False
    ob.modifiers.new("wn", "WEIGHTED_NORMAL").keep_sharp = True
    for p in me.polygons: p.use_smooth = True
    if mat: me.materials.append(mat)
    return ob

W, H, T = 0.0715, 0.147, 0.0078           # a common modern phone size, metres
R = 0.0105
root = bpy.data.objects.new("phone", None); bpy.context.collection.objects.link(root)

body = rounded_slab("frame", W, H, T, R, rim=0.0016, mat=M_FRAME)
front = rounded_slab("front_glass", W - 0.0011, H - 0.0011, 0.0008, R - 0.0005, rim=0.00035, mat=M_BEZEL,
                     loc=(0, 0, T / 2 + 0.0002))
back = rounded_slab("back_glass", W - 0.0011, H - 0.0011, 0.0008, R - 0.0005, rim=0.00035, mat=M_BACK,
                    loc=(0, 0, -T / 2 - 0.0002))
SB = 0.0019                                # screen border
screen = rounded_slab("screen", W - 0.0011 - 2 * SB, H - 0.0011 - 2 * SB, 0.00005, R - 0.0005 - SB * 0.7,
                      mat=M_SCREEN, loc=(0, 0, T / 2 + 0.0002 + 0.0004 + 0.00003))
# front camera: a small punch-hole
ph = bpy.data.objects.new("punch", bpy.data.meshes.new("punch")); bpy.context.collection.objects.link(ph)
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=32, radius=0.0014); bm.to_mesh(ph.data); bm.free()
ph.location = (0, H / 2 - 0.0062, screen.location.z + 0.00003); ph.data.materials.append(M_LENS)

# camera bump (generic: a rounded square with two lenses, top-left of the back)
bump = rounded_slab("bump", 0.029, 0.029, 0.0016, 0.0072, rim=0.0005, mat=M_BACK,
                    loc=(-W / 2 + 0.0055 + 0.0145, H / 2 - 0.0055 - 0.0145, -T / 2 - 0.0006 - 0.0008))
for i, (dx, dy) in enumerate([(-0.0062, 0.0062), (0.0062, -0.0062)]):
    for nm, rad, dep, mat, zo in (("ring", 0.0052, 0.0011, M_RING, 0.0), ("lens", 0.0041, 0.0012, M_LENS, -0.0003)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=rad, depth=dep,
            location=(bump.location.x + dx, bump.location.y + dy, bump.location.z - 0.0008 - dep / 2 + 0.0002 + zo))
        c = bpy.context.active_object; c.name = f"{nm}{i}"; c.data.materials.append(mat)
        bpy.ops.object.shade_smooth()
        bv = c.modifiers.new("b", "BEVEL"); bv.width = 0.0002; bv.segments = 3

# side buttons (right: power; left: two volume)
for nm, x, y, h in (("power", W / 2, 0.022, 0.016), ("vol_up", -W / 2, 0.030, 0.011), ("vol_dn", -W / 2, 0.016, 0.011)):
    b = rounded_slab(nm, 0.0016, h, 0.0032, 0.0007, segs=6, rim=0.0003, mat=M_FRAME,
                     loc=(x + (0.0004 if x > 0 else -0.0004), y, 0))

for ob in list(bpy.context.collection.objects):
    if ob is not root and ob.parent is None:
        ob.parent = root

# ---------------------------------------------------------------- lights (on top of the HDRI)
def area(name, loc, size, power, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, "AREA"); l.size = size; l.energy = power; l.color = color
    o = bpy.data.objects.new(name, l); bpy.context.collection.objects.link(o); o.location = loc
    tr = o.constraints.new("TRACK_TO"); tr.target = root; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
    return o
area("key", (0.35, -0.25, 0.45), 0.35, 18)
area("rim_teal", (-0.4, 0.3, 0.1), 0.25, 10, srgb("#7FD6E3"))
area("rim_blue", (0.4, 0.35, -0.2), 0.25, 8, srgb("#8FB8FF"))

# ---------------------------------------------------------------- camera rig: 3-axis orbit
rig = bpy.data.objects.new("cam_rig", None); bpy.context.collection.objects.link(rig)
camd = bpy.data.cameras.new("cam"); camd.lens = 70; camd.sensor_fit = "VERTICAL"; camd.sensor_height = 36
camd.dof.use_dof = True; camd.dof.focus_object = root; camd.dof.aperture_fstop = 5.6
cam = bpy.data.objects.new("cam", camd); bpy.context.collection.objects.link(cam)
cam.parent = rig; sc.camera = cam
# Portrait formats: tilt the phone a touch so it sits a little high in frame (room for the stage label).
root.location = (0, -0.004, 0)

# (frame, rig rotation X / Y / Z in degrees, camera distance in metres)
# Wide and dramatic at the ends, near-square to the screen while the taps happen (frames ~45-115).
KEYS = [
    (1,   -58,  42, -28, 0.52),
    (30,  -26,  20, -12, 0.44),
    (50,   -8,   5,  -3, 0.40),
    (100,   6,  -6,   3, 0.39),
    (122,  18, -24,  10, 0.42),
    (150,  42, -55,  26, 0.50),
]
for fr_, rx, ry, rz, d in KEYS:
    rig.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
    rig.keyframe_insert("rotation_euler", frame=fr_)
    cam.location = (0, 0, d); cam.keyframe_insert("location", frame=fr_)
for ob in (rig, cam):
    for fc in ob.animation_data.action.layers[0].strips[0].channelbag(ob.animation_data.action.slots[0]).fcurves \
            if hasattr(ob.animation_data.action, "layers") else ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"; kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"

if a.save:
    bpy.ops.wm.save_as_mainfile(filepath=a.save)

os.makedirs(a.out, exist_ok=True)
if a.still:
    sc.frame_set(a.still)
    sc.render.filepath = os.path.join(a.out, f"still_{a.still:04d}.png")
    bpy.ops.render.render(write_still=True)
else:
    sc.frame_start, sc.frame_end = f0, f1
    sc.render.filepath = os.path.join(a.out, "phone_")
    bpy.ops.render.render(animation=True)
