"""The hero phone for UGC Video 8. A phone designed for this film (not a real model):
MyFastRx-navy anodized aluminium frame with antenna bands, frosted navy back glass, a two-lens
module with coated lenses and a flash, black front glass with a punch-hole camera, USB-C port,
speaker and mic holes, side buttons. Units: metres. Screen faces +Z; top of the phone is +Y.

build_phone(screen_image_dir) -> dict(root=, screen=, screen_mat=, dims=)
"""
import math, os
import bpy, bmesh
from mathutils import Vector
from kit import lin, principled, rounded_slab, cylinder, link, seq_image

W, H, T = 0.0716, 0.1470, 0.0079     # body
R = 0.0108                           # plan corner radius
GLASS_T = 0.0007
BORDER = 0.00185                     # black border around the active screen
SCREEN_EMIT = 1.32
SCREEN_DIFFUSE = 0.0                 # shot2 raises this so cards can shadow the screen


def screen_material(image_dir=None, still=None, frames=0):
    m = bpy.data.materials.new("screen")
    m.use_nodes = True
    n = m.node_tree
    n.nodes.clear()
    tc = n.nodes.new("ShaderNodeTexCoord")
    img = n.nodes.new("ShaderNodeTexImage")
    img.interpolation = "Cubic"
    img.extension = "CLIP"
    if image_dir:
        seq_image(img, image_dir, frames)
    elif still:
        img.image = bpy.data.images.load(still)
    # screen = emitted UI under a cover glass: emission + a fresnel-weighted glossy reflection
    em = n.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = SCREEN_EMIT   # white UI reads white after the -0.35 EV grade
    gl = n.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.02
    lw = n.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.08
    mx = n.nodes.new("ShaderNodeMixShader")
    add = n.nodes.new("ShaderNodeAddShader")
    o = n.nodes.new("ShaderNodeOutputMaterial")
    n.links.new(tc.outputs["Generated"], img.inputs["Vector"])
    n.links.new(img.outputs["Color"], em.inputs["Color"])
    # emission always visible; reflection added on top, stronger at grazing angles
    gscale = n.nodes.new("ShaderNodeMixShader")
    tr = n.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0, 0, 0, 1)
    n.links.new(lw.outputs["Fresnel"], gscale.inputs["Fac"])
    n.links.new(tr.outputs["BSDF"], gscale.inputs[1])
    n.links.new(gl.outputs["BSDF"], gscale.inputs[2])
    # a little diffuse response under the emission, so hovering cards shadow the screen
    dif = n.nodes.new("ShaderNodeBsdfDiffuse")
    dmul = n.nodes.new("ShaderNodeMix"); dmul.data_type = "RGBA"; dmul.blend_type = "MULTIPLY"
    dmul.inputs["Factor"].default_value = 1.0
    dmul.inputs["B"].default_value = (SCREEN_DIFFUSE,) * 3 + (1,)
    n.links.new(img.outputs["Color"], dmul.inputs["A"])
    n.links.new(dmul.outputs["Result"], dif.inputs["Color"])
    add0 = n.nodes.new("ShaderNodeAddShader")
    n.links.new(em.outputs["Emission"], add0.inputs[0])
    n.links.new(dif.outputs["BSDF"], add0.inputs[1])
    n.links.new(add0.outputs["Shader"], add.inputs[0])
    n.links.new(gscale.outputs["Shader"], add.inputs[1])
    n.links.new(add.outputs["Shader"], o.inputs["Surface"])
    return m, img


def build_phone(image_dir=None, still=None, frames=0, finish="navy"):
    col = {
        "navy": dict(frame="#172B4F", back="#0B1A36", module="#081530"),
        "silver": dict(frame="#C9CED6", back="#DCE5F2", module="#C5CEDC"),
    }[finish]
    M_FRAME = principled("frame_anodized", lin(col["frame"]), metallic=1.0, rough=0.3, aniso=0.55,
                         aniso_rot=0.25)
    M_BACK = principled("back_frosted", lin(col["back"]), rough=0.48, spec=0.5, coat=0.25, coat_rough=0.35)
    M_MODULE = principled("module_glass", lin(col["module"]), rough=0.12, coat=1.0, coat_rough=0.02)
    M_FRONT = principled("front_glass", (0.003, 0.003, 0.004), rough=0.04, coat=1.0, coat_rough=0.01)
    M_BAND = principled("antenna_band", lin("#1E2A3C"), rough=0.55)
    M_HOLE = principled("hole", (0.002, 0.002, 0.002), rough=0.6, spec=0.2)
    M_RING = principled("lens_ring", lin(col["frame"]), metallic=1.0, rough=0.18)
    M_LENS = principled("lens_glass", (0.001, 0.001, 0.0015), rough=0.03, coat=1.0, coat_rough=0.0,
                        film=260.0, spec=0.35)
    M_PUNCH = principled("punch_glass", (0.002, 0.002, 0.003), rough=0.03, coat=1.0)
    M_LENS_IN = principled("lens_inner", (0.004, 0.004, 0.006), rough=0.35, spec=0.2)
    M_FLASH = principled("flash", lin("#F3EEDC"), rough=0.35, coat=0.6)
    M_PORT_IN = principled("port_inner", lin("#7D8796"), metallic=1.0, rough=0.35)
    M_SCREEN, screen_tex = screen_material(image_dir, still, frames)

    root = bpy.data.objects.new("phone", None)
    link(root)
    P = root

    body = rounded_slab("frame", W, H, T, R, segs=32, rim=0.0013, rim_segs=8, mats=(M_FRAME,), parent=P)
    zf = T / 2 + GLASS_T / 2 - 0.00025
    rounded_slab("front_glass", W - 0.0009, H - 0.0009, GLASS_T, R - 0.00045, segs=32, rim=0.00035,
                 rim_segs=4, mats=(M_FRONT,), loc=(0, 0, zf), parent=P)
    rounded_slab("back_glass", W - 0.0009, H - 0.0009, GLASS_T, R - 0.00045, segs=32, rim=0.00035,
                 rim_segs=4, mats=(M_BACK,), loc=(0, 0, -zf), parent=P)
    sw, sh = W - 0.0009 - 2 * BORDER, H - 0.0009 - 2 * BORDER
    screen = rounded_slab("screen", sw, sh, 0.00002, R - 0.00045 - BORDER * 0.75, segs=32,
                          mats=(M_SCREEN,), loc=(0, 0, zf + GLASS_T / 2 + 0.00002), parent=P)
    # punch-hole camera
    cylinder("punch", 0.00145, 0.00004, (0, H / 2 - 0.0009 / 2 - BORDER - 0.0056, screen.location.z + 0.00003),
             mats=(M_PUNCH,), parent=P)

    # antenna bands: thin plastic breaks through the frame
    # each band is 4 mm deep into the frame and stands 0.02 mm proud of it
    inset = 0.002 - 0.00002
    for x in (-W / 2 + 0.0135, W / 2 - 0.0135):
        for y in (-H / 2, H / 2):
            rounded_slab("band", 0.0009, 0.004, T - 0.0026, 0.0, mats=(M_BAND,),
                         loc=(x, y - inset if y > 0 else y + inset, 0), parent=P)
    for x in (-W / 2, W / 2):
        for y in (-H / 2 + 0.019, H / 2 - 0.021):
            rounded_slab("band", 0.004, 0.0009, T - 0.0026, 0.0, mats=(M_BAND,),
                         loc=(x - inset if x > 0 else x + inset, y, 0), parent=P)

    # bottom edge: USB-C port, speaker and mic holes
    yb = -H / 2 - 0.00001
    port = rounded_slab("usb_c", 0.0089, 0.003, 0.0026, 0.0013, segs=12, mats=(M_HOLE,), parent=P)
    port.rotation_euler = (math.radians(90), 0, 0)
    port.location = (0, yb + 0.00145, 0)
    tongue = rounded_slab("usb_tongue", 0.0062, 0.0012, 0.0007, 0.0003, segs=6, mats=(M_PORT_IN,), parent=P)
    tongue.rotation_euler = (math.radians(90), 0, 0)
    tongue.location = (0, yb + 0.0014, 0)
    for side in (-1, 1):
        for i in range(6 if side > 0 else 3):
            cylinder("grille", 0.00055, 0.003, (side * (0.0095 + i * 0.0021), yb + 0.0014, 0), axis="Y",
                     mats=(M_HOLE,), parent=P, verts=20)

    # side buttons: power on the right, volume on the left
    for nm, x, y, h in (("power", W / 2, 0.021, 0.0175), ("vol_up", -W / 2, 0.033, 0.0115),
                        ("vol_dn", -W / 2, 0.018, 0.0115)):
        b = rounded_slab(nm, 0.0012, h, 0.0031, 0.0006, segs=8, rim=0.00035, rim_segs=4, mats=(M_FRAME,),
                         parent=P)
        b.location = (x + (0.00035 if x > 0 else -0.00035), y, 0)

    # camera module (top-left of the back, seen from behind)
    mx, my = W / 2 - 0.0058 - 0.0152, H / 2 - 0.0058 - 0.0152
    zb = -zf - GLASS_T / 2
    module = rounded_slab("module", 0.0304, 0.0304, 0.0015, 0.0078, segs=24, rim=0.0006, rim_segs=6,
                          mats=(M_MODULE,), loc=(mx, my, zb - 0.00075), parent=P)
    zm = zb - 0.0015
    for i, (dx, dy) in enumerate(((-0.0068, 0.0068), (0.0068, -0.0068))):
        cx, cy = mx + dx, my + dy
        cylinder(f"ring{i}", 0.0056, 0.0012, (cx, cy, zm - 0.0006), mats=(M_RING,), parent=P, bevel=0.00025)
        cylinder(f"lens_in{i}", 0.0046, 0.0004, (cx, cy, zm - 0.00125), mats=(M_LENS_IN,), parent=P)
        cylinder(f"lens{i}", 0.0043, 0.0003, (cx, cy, zm - 0.00135), mats=(M_LENS,), parent=P)
        cylinder(f"aperture{i}", 0.0017, 0.00005, (cx, cy, zm - 0.00152), mats=(M_HOLE,), parent=P)
    cylinder("flash", 0.0021, 0.0002, (mx + 0.0072, my + 0.0072, zm - 0.0001), mats=(M_FLASH,), parent=P)
    cylinder("mic", 0.0005, 0.0002, (mx - 0.0072, my - 0.0072, zm - 0.0001), mats=(M_HOLE,), parent=P)

    return dict(root=root, screen=screen, screen_mat=M_SCREEN, screen_tex=screen_tex,
                dims=(W, H, T), screen_dims=(sw, sh))
