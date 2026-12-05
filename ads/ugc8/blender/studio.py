"""The product world for UGC Video 8: render settings, a seamless cyc, the light rig, and a
dim studio HDRI for reflections. The phone floats at the origin; the floor sits below it."""
import math
import bpy, bmesh
from mathutils import Vector
from kit import lin, principled, link

FLOOR_Z = -0.16


def render_settings(w, h, samples=64, scale=1.0, motion_blur=True, transparent=False, threshold=0.015):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = threshold
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 8
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.sample_clamp_indirect = 4.0
    sc.render.film_transparent = transparent
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = int(round(scale * 100))
    sc.render.fps = 30
    sc.render.use_motion_blur = motion_blur
    sc.render.motion_blur_shutter = 0.5
    sc.view_settings.view_transform = "Khronos PBR Neutral"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = -0.35
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    sc.render.image_settings.color_depth = "8"


def cyc(color="#E8ECF2"):
    """A seamless sweep: floor, a 0.9 m radius curve, and a back wall. Wide in X."""
    me = bpy.data.meshes.new("cyc")
    bm = bmesh.new()
    prof = []
    y_wall, r = 1.3, 0.9
    for i in range(12):                       # floor, from the front to where the curve starts
        prof.append((-4.0 + i * (4.0 + y_wall - r) / 11, FLOOR_Z))
    for i in range(1, 25):                    # the curve
        a = (i / 24) * math.pi / 2
        prof.append((y_wall - r + math.sin(a) * r, FLOOR_Z + r - math.cos(a) * r))
    for i in range(1, 8):                     # the wall
        prof.append((y_wall, FLOOR_Z + r + i * 0.5))
    xs = [-6 + i * 1.0 for i in range(13)]
    grid = []
    for x in xs:
        grid.append([bm.verts.new((x, y, z)) for (y, z) in prof])
    for a, b in zip(grid, grid[1:]):
        for j in range(len(prof) - 1):
            bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("cyc", me)
    link(ob)
    for p in me.polygons:
        p.use_smooth = True
    # normals should face the camera side (-Y / +Z)
    me.flip_normals() if me.polygons[0].normal.z < 0 else None
    m = principled("cyc", lin(color), rough=0.85, spec=0.2)
    me.materials.append(m)
    # the phone reflects the studio (softboxes, flags), not the white sweep: this is what keeps
    # the navy navy and the metal edges crisp
    ob.visible_glossy = False
    return ob


def area(name, loc, target, size, power, color="#FFFFFF", shape="RECTANGLE", size_y=None, spread=180):
    l = bpy.data.lights.new(name, "AREA")
    l.shape = shape
    l.size = size
    if size_y is not None:
        l.size_y = size_y
    l.energy = power
    l.color = lin(color)
    l.spread = math.radians(spread)
    o = bpy.data.objects.new(name, l)
    link(o)
    o.location = loc
    d = Vector(target) - Vector(loc)
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return o


def world(hdri, strength=0.22, rot_deg=120):
    w = bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot_deg))
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(hdri)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    # camera rays see the cyc anyway; keep the HDRI for reflections and soft fill
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def light_rig():
    """Key softbox overhead-front, two coloured strip rims, a bounce, and two washes on the cyc."""
    L = {}
    L["key"] = area("key", (0.25, -0.75, 0.95), (0, 0, 0), 1.1, 110, "#FFF8F0", size_y=0.7)
    L["fill"] = area("fill", (-0.9, -0.9, 0.1), (0, 0, 0), 1.4, 18, "#F2F6FF")
    # rims stay near-white (they show in the metal); colour lives only on the background
    L["rim_L"] = area("rim_L", (-0.55, 0.45, 0.25), (0, 0, 0), 0.08, 34, "#EAF6F8", size_y=1.0)
    L["rim_R"] = area("rim_R", (0.6, 0.5, 0.05), (0, 0, 0), 0.08, 34, "#EEF3FF", size_y=1.0)
    L["wash_blue"] = area("wash_blue", (1.1, 0.6, 0.7), (0.7, 1.3, 0.3), 0.9, 40, "#7FB0FF")
    L["wash_teal"] = area("wash_teal", (-1.2, 0.5, 0.6), (-0.9, 1.3, 0.1), 0.9, 30, "#86DEE8")
    for k in ("wash_blue", "wash_teal"):
        L[k].visible_glossy = False          # no coloured reflections on the phone
    return L


def flags():
    """Black cards just out of frame, left and right: the dark reflections that give the metal
    edges their definition (a product photographer's negative fill). Invisible to the camera."""
    m = principled("flag_black", (0.01, 0.01, 0.012), rough=0.6, spec=0.0)
    for nm, x in (("flag_L", -0.34), ("flag_R", 0.34)):
        me = bpy.data.meshes.new(nm)
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.25)
        bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(nm, me); link(o)
        o.location = (x, 0.05, 0.02)
        o.rotation_euler = (math.radians(90), 0, math.radians(90 if x > 0 else -90))
        me.materials.append(m)
        o.visible_camera = False
        o.visible_shadow = False
