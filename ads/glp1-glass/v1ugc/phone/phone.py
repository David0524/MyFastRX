#!/usr/bin/env python3
"""V1 phone insert: an iPhone-style phone (no maker's logo or name) floating on a soft sky, showing the MyFastRx app
screen. One idea, unhurried (client: "simplify it, don't rush anything"): a single continuous camera move toward the
phone, one tap on "See if you qualify" as she says it, and the screen gently fills the frame, becoming the end card's
page. It lives in her room (client: "make sure it's not forced"): the render is transparent and composited over her
footage, which racks out of focus as the phone rises gently from below the frame into the foreground ("Tap below"). The cards sit a hair off the glass (a quiet 3D depth, no flying layers) and settle flat as the screen fills.
Blender 5.3.1 Cycles (bpy wheel), built entirely in code, physical units (mm).

  node shoot.mjs <layers>                    # screen layers from screen.html (@3x PNGs)
  python3 phone.py --layers <layers> --out <dir> [--samples 64] [--frames 0-50] [--scale 1.0]

Timing: frame 0 = V1 frame 367 (15.292 s), 51 frames to V1 frame 417; the end card starts on V1 frame 418 (17.417 s).
  insert t 1.15 s (V1 16.44 s, VO "see" 16.49 s): the tap: a soft ring + the button presses
  camera distance follows one log-space curve, slow start, gentle landing square on the display."""
import argparse, math, os, sys
import numpy as np
import bpy, bmesh
from mathutils import Vector, Euler, Matrix

MM = 0.001
FPS = 24
NF = 51                                       # V1 frames 367..417
TAP = 1.15

# ---- phone geometry (mm): a 6.1-inch class body
BW, BH, BR, BT = 70.6, 146.6, 10.6, 8.25      # body width, height, corner radius, thickness
GI = 0.55                                      # front glass inset from the body outline
DW = 65.6; DH = DW * 852 / 393                 # display: the app's 393 x 852 pt at 0.1669 mm/pt
DR = 8.6                                       # display corner radius
PT = DW / 393                                  # mm per point
ISL = (126 * PT, 37 * PT, 11 * PT)             # island w, h, top offset

def srgb(c, a=1.0):
    f = lambda v: (v / 255) / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), a)

def rrect(w, h, r, n=24):
    """Rounded rectangle outline (centre origin), counter-clockwise, corner arcs of n segments."""
    pts = []
    for cx, cy, a0 in ((w/2 - r, h/2 - r, 0), (-w/2 + r, h/2 - r, 90), (-w/2 + r, -h/2 + r, 180), (w/2 - r, -h/2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def slab(name, w, h, r, z0, z1, bevel=0.0, seg=6, n=32):
    """Extruded rounded rectangle (mm in, metres out), optional bevel on the outline edges."""
    bm = bmesh.new()
    pts = rrect(w, h, r, n)
    bot = [bm.verts.new((x * MM, y * MM, z0 * MM)) for x, y in pts]
    top = [bm.verts.new((x * MM, y * MM, z1 * MM)) for x, y in pts]
    bm.faces.new(list(reversed(bot))); bm.faces.new(top)
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((bot[i], bot[j], top[j], top[i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    if bevel > 0:
        m = ob.modifiers.new('bevel', 'BEVEL'); m.width = bevel * MM; m.segments = seg; m.limit_method = 'ANGLE'
        m.angle_limit = math.radians(40); m.harden_normals = True
    ob.modifiers.new('wn', 'WEIGHTED_NORMAL').keep_sharp = True
    return ob

def plane(name, w, h, z, cx=0.0, cy=0.0):
    """A UV-mapped plane w x h mm centred at (cx, cy) mm, height z mm (UV 0..1 over the plane)."""
    me = bpy.data.meshes.new(name)
    v = [((cx - w/2) * MM, (cy - h/2) * MM, z * MM), ((cx + w/2) * MM, (cy - h/2) * MM, z * MM),
         ((cx + w/2) * MM, (cy + h/2) * MM, z * MM), ((cx - w/2) * MM, (cy + h/2) * MM, z * MM)]
    me.from_pydata(v, [], [(0, 1, 2, 3)]); me.update()
    uv = me.uv_layers.new(); [setattr(uv.data[i], 'uv', c) for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)])]
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    return ob

def mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); return m, nt, out

def img_tex(nt, path, extension='CLIP', interp='Cubic'):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path); t.extension = extension
    t.interpolation = interp; t.image.alpha_mode = 'STRAIGHT'; return t

# --------------------------------------------------------------------------------------------- textures (PIL)
def build_textures(layers, cache):
    """Front glass texture: black glass with the app's base layer in the display area (rounded corners) and the island.
    Layer strips: each lifted layer cropped to its rows (keeps its CSS shadow), with its placement in display mm."""
    from PIL import Image, ImageDraw, ImageFilter
    os.makedirs(cache, exist_ok=True)
    k = 1179 / DW                                          # px per mm (the @3x render across the display width)
    GW, GH = BW - 2 * GI, BH - 2 * GI
    W, H = round(GW * k), round(GH * k)
    front = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    base = Image.open(os.path.join(layers, 'screen_base.png')).convert('RGBA')
    ox, oy = round((GW - DW) / 2 * k), round((GH - DH) / 2 * k)
    mask = Image.new('L', base.size, 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, base.size[0] - 1, base.size[1] - 1), radius=round(DR * k), fill=255)
    mask = mask.resize((base.size[0] * 4, base.size[1] * 4)).filter(ImageFilter.GaussianBlur(2)).resize(base.size, Image.LANCZOS)
    front.paste(base, (ox, oy), mask)
    em = Image.new('L', (W, H), 0); em.paste(mask, (ox, oy))           # emission mask: the display only
    d = ImageDraw.Draw(front); iw, ih, it = ISL[0] * k, ISL[1] * k, ISL[2] * k
    d.rounded_rectangle((W/2 - iw/2, oy + it, W/2 + iw/2, oy + it + ih), radius=ih/2, fill=(0, 0, 0, 255))
    de = ImageDraw.Draw(em); de.rounded_rectangle((W/2 - iw/2, oy + it, W/2 + iw/2, oy + it + ih), radius=ih/2, fill=0)
    front.convert('RGB').save(os.path.join(cache, 'front.png')); em.save(os.path.join(cache, 'front_em.png'))
    strips = {}
    for name in ('sema', 'tirz', 'checks', 'button', 'ring'):
        im = Image.open(os.path.join(layers, f'screen_{name}.png')).convert('RGBA')
        x0, y0, x1, y1 = im.getchannel('A').getbbox(); pad = 6
        x0, y0, x1, y1 = max(0, x0 - pad), max(0, y0 - pad), min(im.size[0], x1 + pad), min(im.size[1], y1 + pad)
        im.crop((x0, y0, x1, y1)).save(os.path.join(cache, f'L_{name}.png'))
        # placement: size and centre in display mm (display centre = origin; y up)
        w, h = (x1 - x0) / k, (y1 - y0) / k
        cx = (x0 + x1) / 2 / k - DW / 2; cy = DH / 2 - (y0 + y1) / 2 / k
        strips[name] = (w, h, cx, cy)
    return strips, (GW, GH)

# --------------------------------------------------------------------------------------------- materials
def m_frame():
    """Dark navy anodised aluminium / titanium: brushed along the edge, soft satin highlights."""
    m, nt, out = mat('frame'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = srgb((70, 80, 98)); b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.30; b.inputs['Anisotropic'].default_value = 0.45
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 2
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .26; mr.inputs['To Max'].default_value = .34
    nt.links.new(nz.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    nt.links.new(b.outputs[0], out.inputs[0]); return m

def m_back():
    m, nt, out = mat('back'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = srgb((38, 48, 68)); b.inputs['Roughness'].default_value = 0.55
    b.inputs['Coat Weight'].default_value = 0.4; b.inputs['Coat Roughness'].default_value = 0.35
    nt.links.new(b.outputs[0], out.inputs[0]); return m

def m_front(cache, nits):
    """Cover glass over an emissive display: black glossy glass (coat) + the screen as emission through the em mask."""
    m, nt, out = mat('front')
    tex = img_tex(nt, os.path.join(cache, 'front.png')); em = img_tex(nt, os.path.join(cache, 'front_em.png'))
    em.image.colorspace_settings.name = 'Non-Color'
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = (0.004, 0.004, 0.005, 1); b.inputs['Roughness'].default_value = 0.08
    b.inputs['Specular IOR Level'].default_value = float(os.environ.get('GSPEC', 0.12))   # AR-coated cover glass: ~1% reflectance
    b.inputs['Coat Weight'].default_value = float(os.environ.get('GCOAT', 0.05)); b.inputs['Coat Roughness'].default_value = 0.02; b.inputs['Coat IOR'].default_value = 1.52
    nt.links.new(tex.outputs['Color'], b.inputs['Emission Color'])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = nits
    nt.links.new(em.outputs['Color'], mul.inputs[0]); nt.links.new(mul.outputs[0], b.inputs['Emission Strength'])
    # the display itself is emissive only: its diffuse black would catch the key light and lift every colour on screen
    # (measured: navy text read (105,109,132) and the page clipped to white), so the glass's dark base is masked out there
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(em.outputs['Color'], inv.inputs[1])
    bc = nt.nodes.new('ShaderNodeVectorMath'); bc.operation = 'SCALE'; bc.inputs[0].default_value = (0.004, 0.004, 0.005)
    nt.links.new(inv.outputs[0], bc.inputs['Scale']); nt.links.new(bc.outputs[0], b.inputs['Base Color'])
    nt.links.new(b.outputs[0], out.inputs[0]); return m

def m_layer(cache, name, nits):
    """A floating UI layer: its PNG as emission with straight alpha (CSS shadow included), plus a faint coat so it
    catches the same light sweeps as the glass when it lifts. Opacity keyed via the 'fade' value node."""
    m, nt, out = mat('L_' + name)
    tex = img_tex(nt, os.path.join(cache, f'L_{name}.png'))
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Strength'].default_value = nits
    nt.links.new(tex.outputs['Color'], e.inputs['Color'])
    g = nt.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = 0.06; g.inputs['Color'].default_value = (1, 1, 1, 1)
    fr = nt.nodes.new('ShaderNodeLayerWeight'); fr.inputs['Blend'].default_value = 0.025
    gm = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(fr.outputs['Fresnel'], gm.inputs[0])
    nt.links.new(e.outputs[0], gm.inputs[1]); nt.links.new(g.outputs[0], gm.inputs[2])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    fade = nt.nodes.new('ShaderNodeValue'); fade.name = 'fade'; fade.outputs[0].default_value = 1.0
    a = nt.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY'
    nt.links.new(tex.outputs['Alpha'], a.inputs[0]); nt.links.new(fade.outputs[0], a.inputs[1])
    mix = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(a.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(gm.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0]); return m

def m_shadow(name):
    """Contact shadow under a lifted layer: a soft rounded-rect falloff (procedural), darkness keyed via 'dark'."""
    m, nt, out = mat('S_' + name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['UV'], sep.inputs[0])
    def edge(c):   # distance-from-edge ramp across u or v: smooth 0 at the border -> 1 inside
        s = nt.nodes.new('ShaderNodeMath'); s.operation = 'SUBTRACT'; nt.links.new(c, s.inputs[0]); s.inputs[1].default_value = .5
        ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; nt.links.new(s.outputs[0], ab.inputs[0])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'
        mr.inputs['From Min'].default_value = .5; mr.inputs['From Max'].default_value = .30
        nt.links.new(ab.outputs[0], mr.inputs['Value']); return mr.outputs['Result']
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'
    nt.links.new(edge(sep.outputs['X']), mu.inputs[0]); nt.links.new(edge(sep.outputs['Y']), mu.inputs[1])
    dark = nt.nodes.new('ShaderNodeValue'); dark.name = 'dark'; dark.outputs[0].default_value = 0.0
    mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; nt.links.new(mu.outputs[0], mm.inputs[0]); nt.links.new(dark.outputs[0], mm.inputs[1])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); bl = nt.nodes.new('ShaderNodeEmission'); bl.inputs['Color'].default_value = (0.0, 0.012, 0.04, 1); bl.inputs['Strength'].default_value = 0
    mix = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(mm.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(bl.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
    return m

# --------------------------------------------------------------------------------------------- scene
def light(name, size, loc, target, power, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = size[0] * MM, size[1] * MM
    ld.energy = power; ld.color = color
    ob = bpy.data.objects.new(name, ld); bpy.context.collection.objects.link(ob); ob.location = Vector(loc) * MM
    d = (Vector(target) * MM - ob.location); ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    ob.visible_camera = False; ob.visible_glossy = False; return ob

def card(name, size, loc, target, color, strength):
    """An emissive softbox card, seen only in reflections (gives the glass a long, clean highlight)."""
    ob = plane(name, size[0], size[1], 0); ob.location = Vector(loc) * MM
    d = (Vector(target) * MM - ob.location); ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    m, nt, out = mat(name); e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = color
    e.inputs['Strength'].default_value = strength; nt.links.new(e.outputs[0], out.inputs[0]); ob.data.materials.append(m)
    ob.visible_camera = False; ob.visible_shadow = False; return ob

def world():
    w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].color = srgb((168, 160, 150)); ramp.color_ramp.elements[1].color = srgb((246, 242, 236))
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.40

# --------------------------------------------------------------------------------------------- motion
def spring(t, response=0.45, damping=0.78):
    """SwiftUI-style spring step response 0 -> 1 (critically damped below 1)."""
    if t <= 0: return 0.0
    w0 = 2 * math.pi / response; z = damping
    if z < 1:
        wd = w0 * math.sqrt(1 - z * z)
        return 1 - math.exp(-z * w0 * t) * (math.cos(wd * t) + z * w0 / wd * math.sin(wd * t))
    return 1 - math.exp(-w0 * t) * (1 + w0 * t)

def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def eio(x): x = min(1, max(0, x)); return 0.5 - 0.5 * math.cos(math.pi * x)
def lerp(a, b, k): return a + (b - a) * k

LIFT = {'sema': 2.4, 'tirz': 2.0, 'checks': 1.6, 'button': 1.2}     # mm off the glass: quiet depth only
T_END = (NF - 1) / FPS

def travel(t):
    """The one camera move, 0 -> 1: slow start, peak speed late, a soft landing (no stop-jolt into the end card)."""
    u = min(1, max(0, t / T_END)); return 0.5 - 0.5 * math.cos(math.pi * u ** 1.9)

def pose(t, dive_to=None):
    c = travel(t)
    turn = eio(t / T_END)                                    # one slow turn to face the camera, done as the screen fills
    yaw, pitch, roll = lerp(-10, 0, turn), lerp(-9, 0, turn), lerp(-2.5, 0, turn)   # rises top-leaning-back, like being raised
    r = min(1, t / 0.85); rise = 1 - (1 - r) ** 3                  # up from below the frame, easing out (0.85 s)
    fy = lerp(-300.0, 0.0, rise) + 0.6 * math.sin(math.pi * min(1, t / T_END)) * (1 - c)
    settle = eio((t - 1.40) / (T_END - 1.40)) if t > 1.40 else 0.0
    L = {k: h * (1 - settle) for k, h in LIFT.items()}
    pr = min(1, max(0, (t - TAP + 0.03) / 0.30))             # the press: down and back, 0.30 s
    press = 1 - 0.03 * math.sin(math.pi * pr)
    L['button'] *= 1 - 0.8 * math.sin(math.pi * pr)
    ring = min(1, max(0, (t - TAP) / 0.60))
    return dict(yaw=yaw, pitch=pitch, roll=roll, fy=fy, L=L, press=press, ring=ring, dive=c)

# --------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--layers', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--samples', type=int, default=64); ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--frames', default=f'0-{NF - 1}'); ap.add_argument('--nits', type=float, default=1.0)
    ap.add_argument('--fmt', default='9x16'); ap.add_argument('--blur', type=float, default=0.5)
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    cache = os.path.join(a.out, '_tex'); strips, (GW, GH) = build_textures(a.layers, cache)

    rig = bpy.data.objects.new('phone', None); sc.collection.objects.link(rig)
    body = slab('body', BW, BH, BR, -BT / 2, BT / 2 - 0.05, bevel=1.25, seg=8); body.data.materials.append(m_frame()); body.parent = rig
    back = slab('back', BW - 1.6, BH - 1.6, BR - 0.8, -BT / 2 - 0.08, -BT / 2 + 0.2); back.data.materials.append(m_back()); back.parent = rig
    glass = plane('glass', GW, GH, BT / 2 + 0.05)
    # trim the glass plane to its rounded outline with a boolean-free approach: a mesh of the rounded rect with UVs
    me = bpy.data.meshes.new('glass_rr'); pts = rrect(GW, GH, BR - GI, 40)
    me.from_pydata([(x * MM, y * MM, (BT / 2 + 0.05) * MM) for x, y in pts] + [(0, 0, (BT / 2 + 0.05) * MM)], [],
                   [(i, (i + 1) % len(pts), len(pts)) for i in range(len(pts))])
    me.update(); uv = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (v.x / MM / GW + .5, v.y / MM / GH + .5)
    glass.data = me; glass.data.materials.append(m_front(cache, a.nits)); glass.parent = rig
    for p in glass.data.polygons: p.use_smooth = False
    # side keys: action + volume (left), power (right)
    for nm, x, y, h in (('action', -1, 41.5, 7.2), ('volup', -1, 27.5, 11.5), ('voldn', -1, 13.5, 11.5), ('side', 1, 25.5, 17.5)):
        k = slab(nm, 1.2, h, 0.5, -1.55, 1.55, bevel=0.3, seg=4)
        k.location = (x * (BW / 2 - 0.05) * MM, y * MM, 0); k.data.materials.append(body.data.materials[0]); k.parent = rig
    cc = slab('camctl', 0.7, 17.0, 0.34, -1.9, 1.9, bevel=0.15, seg=3)         # Camera Control: flush sapphire, lower right
    cc.location = ((BW / 2 - 0.12) * MM, -21.0 * MM, 0); cc.data.materials.append(m_back()); cc.parent = rig

    zg = BT / 2 + 0.05
    layers, shadows = {}, {}
    for name in ('sema', 'tirz', 'checks', 'button'):
        w, h, cx, cy = strips[name]
        ob = plane('L_' + name, w, h, 0); ob.data.materials.append(m_layer(cache, name, a.nits)); ob.parent = rig
        ob.visible_shadow = False; layers[name] = ob; ob['c'] = (cx, cy)
        sh = plane('S_' + name, w * 0.92, h * 0.80, 0); sh.data.materials.append(m_shadow(name)); sh.parent = rig; sh['c'] = (cx, cy)
        sh.visible_shadow = False; shadows[name] = sh
    w, h, cx, cy = strips['ring']
    ring = plane('L_ring', w, h, 0); ring['c'] = (cx, cy); ring.data.materials.append(m_layer(cache, 'ring', a.nits)); ring.parent = rig; ring.visible_shadow = False

    # light: a big soft key from upper left, a long strip card for the glass highlight, cool fill, rim from behind
    light('key', (600, 420), (-420, 380, 520), (0, 0, 0), 260, (1.0, 0.98, 0.96))
    light('fill', (500, 500), (520, -120, 380), (0, 0, 0), 90, (1.0, 0.97, 0.92))
    light('rim', (300, 900), (0, 520, -300), (0, 0, 0), 160, (1.0, 0.96, 0.9))
    card('strip', (90, 900), (-260, 120, 420), (0, 0, 0), (1, 1, 1, 1), 2.0)
    card('strip2', (60, 700), (330, -80, 380), (0, 0, 0), (1.0, 0.97, 0.93, 1), 2.0)
    world()

    # camera: portrait sensor, 70 mm, phone ~52% of frame height at rest
    cd = bpy.data.cameras.new('cam'); cd.lens = 70; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.sensor_width = 36
    cd.dof.use_dof = True; cd.dof.aperture_fstop = 5.6; cd.clip_start = 0.005
    cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    W, H = {'9x16': (1080, 1920)}[a.fmt]
    sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.resolution_percentage = round(100 * a.scale)
    frame_h = BH / 0.42                                    # mm of frame height covered at rest (her face stays visible above)
    D0 = cd.lens * frame_h / cd.sensor_height
    fill_h = DW / (W / H) * 0.985                          # at the end the display's width just overfills the frame
    D1 = cd.lens * fill_h / cd.sensor_height
    sc.render.fps = FPS; sc.frame_start, sc.frame_end = 0, NF - 1
    # rest framing: phone centred a little above the frame centre (captions sit below)
    for f in range(NF):
        t = f / FPS; P = pose(t, D1)
        rig.rotation_euler = Euler((math.radians(P['pitch']), math.radians(P['yaw']), math.radians(P['roll'])), 'XYZ')
        rig.location = (0, P['fy'] * MM, 0)
        for o in [rig]: o.keyframe_insert('rotation_euler', frame=f); o.keyframe_insert('location', frame=f)
        for k, ob in layers.items():
            z = zg + 0.03 + P['L'][k]
            c = ob['c']; ob.location = (c[0] * MM, c[1] * MM, z * MM)
            sx = P['press'] if k == 'button' else 1.0
            ob.scale = (sx, sx, 1); ob.keyframe_insert('location', frame=f); ob.keyframe_insert('scale', frame=f)
            sh = shadows[k]; d = P['L'][k]
            c = sh['c']; sh.location = ((c[0] + d * 0.35) * MM, (c[1] - d * 0.55) * MM, (zg + 0.012) * MM); sh.scale = (1 + d * 0.012, 1 + d * 0.02, 1)
            sh.keyframe_insert('location', frame=f); sh.keyframe_insert('scale', frame=f)
            dn = sh.data.materials[0].node_tree.nodes['dark'].outputs[0]; dn.default_value = min(.35, d / 2.4 * .35); dn.keyframe_insert('default_value', frame=f)
        rp = P['ring']; c = ring['c']; ring.location = (c[0] * MM, c[1] * MM, (zg + 0.06) * MM)
        rs = 0.45 + 0.75 * (1 - (1 - rp) ** 3); ring.scale = (rs, rs, 1)
        fv = ring.data.materials[0].node_tree.nodes['fade'].outputs[0]; fv.default_value = 0.0 if rp <= 0 else 0.85 * (1 - rp) ** 1.6
        ring.keyframe_insert('location', frame=f); ring.keyframe_insert('scale', frame=f); fv.keyframe_insert('default_value', frame=f)
        # camera: the one move, log-space distance, aim drifts to the display centre
        dist = math.exp(lerp(math.log(D0), math.log(D1), P['dive']))
        tgt_y = lerp(-17.0, 0.0, P['dive'])
        cam.location = (0, tgt_y * MM, (zg + dist) * MM); cam.rotation_euler = (0, 0, 0)
        cd.dof.focus_distance = dist * MM; cd.dof.aperture_fstop = lerp(5.6, 18, P['dive'] ** 0.5)
        cam.keyframe_insert('location', frame=f); cd.dof.keyframe_insert('focus_distance', frame=f); cd.dof.keyframe_insert('aperture_fstop', frame=f)
    def fcurves(act):
        if hasattr(act, 'fcurves') and len(getattr(act, 'fcurves', [])): yield from act.fcurves
        for lay in getattr(act, 'layers', []):
            for st in lay.strips:
                for cb in getattr(st, 'channelbags', []): yield from cb.fcurves
    for act in bpy.data.actions:
        for fc in fcurves(act):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    cy = sc.cycles; sc.render.engine = 'CYCLES'; cy.device = 'CPU'
    cy.samples = a.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.01; cy.adaptive_min_samples = min(32, a.samples)
    cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.denoising_prefilter = 'ACCURATE'
    cy.max_bounces = 8; cy.transparent_max_bounces = 16; cy.caustics_reflective = False; cy.caustics_refractive = False
    sc.render.film_transparent = True; sc.render.use_motion_blur = a.blur > 0; sc.render.motion_blur_shutter = a.blur
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '16'; sc.render.image_settings.compression = 90
    f0, f1 = map(int, a.frames.split('-')) if '-' in a.frames else (int(a.frames), int(a.frames))
    for f in range(f0, f1 + 1):
        sc.frame_set(f); sc.render.filepath = os.path.join(a.out, f'{f:04d}.png'); bpy.ops.render.render(write_still=True)
        print('frame', f, flush=True)

if __name__ == '__main__':
    main()
