"""Shared Blender helpers for UGC Video 8: materials, rounded slabs, colour."""
import math, os
import bpy, bmesh
from mathutils import Vector


def lin(h):
    """sRGB hex -> linear RGB tuple."""
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def principled(name, color, metallic=0.0, rough=0.4, coat=0.0, coat_rough=0.03, aniso=0.0,
               aniso_rot=0.0, film=0.0, spec=0.5, emission=None, emission_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = coat_rough
    b.inputs["Anisotropic"].default_value = aniso
    b.inputs["Anisotropic Rotation"].default_value = aniso_rot
    b.inputs["Thin Film Thickness"].default_value = film
    b.inputs["Specular IOR Level"].default_value = spec
    if emission is not None:
        b.inputs["Emission Color"].default_value = (*emission, 1)
        b.inputs["Emission Strength"].default_value = emission_strength
    return m


def link(ob, parent=None):
    bpy.context.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def rounded_slab(name, w, h, t, r, segs=24, rim=0.0, rim_segs=5, mats=(), loc=(0, 0, 0),
                 parent=None, face_mat_up=None, profile=0.5):
    """w x h (x, y) plan with corner radius r, thickness t (z). Optional rim bevel (angle-limited).
    face_mat_up: material index for faces whose normal points +z (e.g. a printed face)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * w, v.co.y * h, v.co.z * t))
    vert_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-12]
    if r > 0:
        bmesh.ops.bevel(bm, geom=vert_edges, offset=min(r, w / 2 - 1e-6, h / 2 - 1e-6), segments=segs,
                        affect="EDGES", profile=0.5)
    if face_mat_up is not None:
        for f in bm.faces:
            f.material_index = face_mat_up if f.normal.z > 0.99 else 0
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    link(ob, parent)
    ob.location = loc
    for m in mats:
        me.materials.append(m)
    if rim > 0:
        bv = ob.modifiers.new("rim", "BEVEL")
        bv.width = rim
        bv.segments = rim_segs
        bv.profile = profile
        bv.limit_method = "ANGLE"
        bv.angle_limit = math.radians(50)
        bv.miter_outer = "MITER_ARC"
    wn = ob.modifiers.new("wn", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    for p in me.polygons:
        p.use_smooth = True
    return ob


def cylinder(name, radius, depth, loc, axis="Z", mats=(), parent=None, verts=64, bevel=0.0):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=radius,
                          radius2=radius, depth=depth)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    link(ob, parent)
    ob.location = loc
    if axis == "Y":
        ob.rotation_euler = (math.radians(90), 0, 0)
    elif axis == "X":
        ob.rotation_euler = (0, math.radians(90), 0)
    for m in mats:
        me.materials.append(m)
    if bevel > 0:
        bv = ob.modifiers.new("b", "BEVEL")
        bv.width = bevel
        bv.segments = 3
        bv.limit_method = "ANGLE"
    for p in me.polygons:
        p.use_smooth = abs(p.normal.z) < 0.5      # smooth walls, flat caps
    return ob


def seq_image(node, image_dir, frames):
    """Point an Image Texture node at an f_0001.jpg... sequence; Blender frame N shows f_N."""
    first = sorted(f for f in os.listdir(image_dir) if f.lower().endswith((".png", ".jpg", ".jpeg")))[0]
    im = bpy.data.images.load(os.path.join(image_dir, first))
    im.source = "SEQUENCE"
    node.image = im
    iu = node.image_user
    iu.frame_duration = frames
    iu.frame_start = 1
    iu.frame_offset = 0
    iu.use_auto_refresh = True
    return im
