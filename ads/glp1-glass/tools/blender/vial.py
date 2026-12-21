#!/usr/bin/env python3
"""Procedural ISO 8362-1 10R injection vial + studio rig, Blender 5.3.1 Cycles (CPU + OIDN), built entirely in code.

Run with the bpy wheel (pip install bpy==5.3.1, Python 3.13):
  python tools/blender/vial.py --shot sema_light [--samples 128] [--scale 1.0] [--out DIR] [--frame N --frames 48]
  python tools/blender/vial.py --list
Needs: tools/blender/label_art.py run first (label textures) and fetch_assets.sh (Poly Haven CC0 HDRI, optional).

Units: metres, built from millimetre numbers (MM = 0.001) so camera f-stops and DOF are physical.
Geometry (mm), ISO 8362-1 10R: body OD 24.0 / wall 1.0, neck OD 16.5, bore 12.6, crown OD 20.0, h 45.0, heel R2.
Seal ISO 8362-3 20 mm (alu shell + matte PP flip-off button). Grey bromobutyl serum stopper. Paper label 62 x 20.5 mm.
See ../../VIAL_LOOKDEV.md for the decisions behind every number."""
import argparse, json, math, os, sys, time  # noqa
import bpy
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache')
MM = 0.001
SEG = 256                                   # radial segments (smooth silhouettes at 1080p macro)

def srgb(c):
    """sRGB 0-255 tuple -> linear RGBA for node colours."""
    def f(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)

BRAND = {'navy': (0, 29, 69), 'blue': (0, 113, 254), 'teal': (20, 163, 184)}
ALU_TONE = (212, 214, 217)          # bright clear-lacquered aluminium (client reference: silver, not gunmetal)
CAP_WHITE = (222, 222, 225)        # client reference: white matte flip-off on both vials
DRUGS = {                          # bands sampled from the client references (label_art.py holds the label colours)
    'semaglutide': dict(cap=CAP_WHITE),
    'tirzepatide': dict(cap=CAP_WHITE),
}

# ------------------------------------------------------------------------------------------------ profile helpers
def arc(cx, cz, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]

def two_arc_shoulder(r_body, z1, R1, r_neck, R2, n1=22, n2=14):
    """S-shoulder: convex arc (radius R1) leaving the body wall, tangent to a concave arc (radius R2) entering the neck.
    Returns points and the z where the neck wall starts."""
    c1 = (r_body - R1, z1)
    c2r = r_neck + R2
    cphi = (c2r - c1[0]) / (R1 + R2)
    phi = math.acos(max(-1, min(1, cphi)))
    c2 = (c2r, c1[1] + (R1 + R2) * math.sin(phi))
    pts = arc(c1[0], c1[1], R1, 0, phi, n1)
    pts += arc(c2[0], c2[1], R2, phi + math.pi, math.pi, n2)[1:]
    return pts, c2[1]

def dedupe(pts, eps=1e-6):
    out = []
    for p in pts:
        if not out or abs(p[0] - out[-1][0]) > eps or abs(p[1] - out[-1][1]) > eps:
            out.append(p)
    return out

# Outer glass silhouette taken directly from the client's approved reference (assets/vial/client/vial_sema.png):
# tools/blender/ref_profile.py measures the alpha half-width per row (sub-pixel) -> ref_profile.json, revolved here.
# Cap, crimp, label and fill heights come from the same measurement. Only the heel/bottom and the hidden crown are
# parametric.
_REF = json.load(open(os.path.join(HERE, 'ref_profile.json')))
R_NECK = 8.0           # neck outer radius (reference: 8.00)
Z_CU = round(_REF['z_crimp_bottom'] + 0.15, 3)    # crown underside, just above where the crimp's curl ends
R_CROWN = 9.85         # crown (flange) outer radius, inside the crimp
Z_LIP = round(Z_CU + 2.5, 3)                      # glass lip top (hidden under the crimp)
R_BORE = 6.3
PLUG_DEPTH = float(os.environ.get('VIAL_PLUG', 5.0))  # mm below the lip: the reference neck shows a mid-grey plug
BOTTOM_T = 1.8         # heavy glass base (reference: thick bottom with dark refraction rings)
PUSHUP = 0.6           # push-up dome height
GLASS_SHADOW = os.environ.get('VIAL_GLASS_SHADOW', '0') == '1'
VIAL_XY_SCALE = 1.0    # the profile is measured in true mm (body 24.0); kept for API compatibility

def _wall(r):
    """Wall thickness by radius: 1.0 mm on the body, thickening to 1.7 mm in the neck (bore 6.3)."""
    return 1.0 + 0.7 * min(1.0, max(0.0, (12.0 - r) / (12.0 - R_NECK)))

def glass_profile():
    """Closed half-section (r, z) in mm: outer surface bottom->lip, then inner surface lip->bottom."""
    P = []
    for i in range(13):                                   # outer bottom: slight push-up dome, then heel R2
        r = 9.6 * i / 12
        P.append((r, PUSHUP * (1 - (r / 9.6) ** 2)))
    P += arc(10.0, 2.0, 2.0, -math.pi / 2, 0, 16)
    ref = [(min(r, 12.0), z) for r, z in _REF['glass_outer'] if z > 2.05]   # clamp: the label sits proud of the glass
    P += ref
    zt = ref[-1][1]
    zf = Z_CU - 0.6
    P += [(R_NECK, zt + (zf - zt) * i / 3) for i in range(1, 4)] if zf > zt + 0.05 else []
    P += arc(R_NECK + 0.6, zf, 0.6, math.pi, math.pi / 2, 6)            # neck -> crown underside (hidden by the crimp)
    P += arc(R_CROWN - 0.8, Z_CU + 0.8, 0.8, -math.pi / 2, 0, 8)
    P += arc(R_CROWN - 0.8, Z_LIP - 0.8, 0.8, 0, math.pi / 2, 8)
    P += arc(R_BORE + 0.8, Z_LIP - 0.8, 0.8, math.pi / 2, math.pi, 8)
    inner_up = []                                         # inner: push-up, heel, then the outer offset by the wall
    for i in range(13):
        r = 9.8 * i / 12
        inner_up.append((r, BOTTOM_T + PUSHUP * 1.4 * (1 - (r / 9.8) ** 2)))
    inner_up += arc(9.8, BOTTOM_T + 1.2, 1.2, -math.pi / 2, 0, 12)
    inner_up += [(r - _wall(r), z) for r, z in ref if z > BOTTOM_T + 1.3]
    zi = inner_up[-1][1]
    inner_up += [(R_BORE, zi + (Z_LIP - 0.8 - zi) * i / 6) for i in range(1, 7)]
    P += list(reversed(inner_up))[1:]
    return dedupe(P), dict(zneck=zt, inner=inner_up)

def revolve(name, prof, seg=SEG, rfun=None, closed_top_bottom=True):
    """Revolve an open (r,z) polyline (mm) around Z. Points with r==0 become poles. rfun(r,z,theta)->r perturbs."""
    verts, faces, rings = [], [], []
    for (r, z) in prof:
        if r < 1e-6:
            rings.append([len(verts)]); verts.append((0, 0, z * MM))
        else:
            ring = []
            for k in range(seg):
                th = 2 * math.pi * k / seg
                rr = rfun(r, z, th) if rfun else r
                ring.append(len(verts)); verts.append((rr * math.cos(th) * MM, rr * math.sin(th) * MM, z * MM))
            rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            for k in range(seg): faces.append((a[0], b[k], b[(k + 1) % seg]))
        elif len(b) == 1:
            for k in range(seg): faces.append((a[k], b[0], a[(k + 1) % seg]))
        else:
            for k in range(seg): faces.append((a[k], b[k], b[(k + 1) % seg], a[(k + 1) % seg]))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate(); me.update()
    fix_normals(me)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.shade_smooth()
    return ob

def fix_normals(me):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()

# ------------------------------------------------------------------------------------------------ node helpers
def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    return m, nt, out

def principled(nt, **kw):
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    for k, v in kw.items():
        p.inputs[k].default_value = v
    return p

def link(nt, a, b):
    nt.links.new(a, b)

def math_node(nt, op, a=None, b=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: link(nt, v, n.inputs[i])
    return n.outputs[0]

# ------------------------------------------------------------------------------------------------ materials
def mat_glass():
    m, nt, out = new_mat('glass_borosilicate')
    p = principled(nt, **{'Base Color': (1, 1, 1, 1), 'Roughness': 0.0, 'IOR': 1.471, 'Transmission Weight': 1.0,
                          'Transmission Dispersion Scale': float(os.environ.get('VIAL_DISP', '0.0')), 'Transmission Dispersion Abbe Number': 65.0,
                          'Specular IOR Level': 0.5})
    tc = nt.nodes.new('ShaderNodeTexCoord')
    # micro roughness: very low-amplitude noise (0.0-0.012)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900.0; nz.inputs['Detail'].default_value = 4
    link(nt, tc.outputs['Object'], nz.inputs['Vector'])
    micro = math_node(nt, 'MULTIPLY', math_node(nt, 'SUBTRACT', nz.outputs['Fac'], 0.35, clamp=True), 0.03)
    # one faint fingerprint smudge on the upper body, left-back of the hero highlight: concentric ridges in a soft blob
    fp_c = Vector((-0.0085, -0.0075, 0.0285))     # object space, metres
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = -fp_c
    link(nt, tc.outputs['Object'], mp.inputs['Vector'])
    dist = nt.nodes.new('ShaderNodeVectorMath'); dist.operation = 'LENGTH'
    sc = nt.nodes.new('ShaderNodeVectorMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = (1.0, 1.0, 0.75)
    link(nt, mp.outputs['Vector'], sc.inputs[0]); link(nt, sc.outputs['Vector'], dist.inputs[0])
    blob = math_node(nt, 'SUBTRACT', 1.0, math_node(nt, 'DIVIDE', dist.outputs['Value'], 0.0062), clamp=True)
    blob = math_node(nt, 'POWER', blob, 1.6)
    wnz = nt.nodes.new('ShaderNodeTexNoise'); wnz.inputs['Scale'].default_value = 260.0
    link(nt, tc.outputs['Object'], wnz.inputs['Vector'])
    ridge = math_node(nt, 'SINE', math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', dist.outputs['Value'], 2 * math.pi / 0.00045),
                                            math_node(nt, 'MULTIPLY', wnz.outputs['Fac'], 9.0)))
    ridge = math_node(nt, 'MULTIPLY', math_node(nt, 'ADD', ridge, 1.0), 0.5)
    fp = math_node(nt, 'MULTIPLY', math_node(nt, 'MULTIPLY', blob, ridge), 0.075)
    link(nt, math_node(nt, 'ADD', micro, fp), p.inputs['Roughness'])
    # tube-drawing lines: noise stretched along Z -> faint waviness in the reflections of the strip lights
    dn = nt.nodes.new('ShaderNodeTexNoise'); dn.inputs['Scale'].default_value = 1.0; dn.inputs['Detail'].default_value = 3
    dm = nt.nodes.new('ShaderNodeMapping'); dm.inputs['Scale'].default_value = (2600.0, 2600.0, 40.0)
    link(nt, tc.outputs['Object'], dm.inputs['Vector']); link(nt, dm.outputs['Vector'], dn.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.35; bump.inputs['Distance'].default_value = 0.000004
    link(nt, dn.outputs['Fac'], bump.inputs['Height']); link(nt, bump.outputs['Normal'], p.inputs['Normal'])
    link(nt, p.outputs['BSDF'], out.inputs['Surface'])
    # faint green-blue body tint, visible only on long paths (edges, the thick neck)
    va = nt.nodes.new('ShaderNodeVolumeAbsorption')
    va.inputs['Color'].default_value = (0.80, 0.95, 0.92, 1); va.inputs['Density'].default_value = float(os.environ.get('VIAL_ABS', '9.0'))
    link(nt, va.outputs[0], out.inputs['Volume'])
    return m

def mat_liquid():
    m, nt, out = new_mat('liquid_aqueous')
    p = principled(nt, **{'Base Color': (1, 1, 1, 1), 'Roughness': 0.0, 'IOR': 1.336, 'Transmission Weight': 1.0})
    link(nt, p.outputs['BSDF'], out.inputs['Surface'])
    va = nt.nodes.new('ShaderNodeVolumeAbsorption')
    va.inputs['Color'].default_value = (0.97, 0.99, 1.0, 1); va.inputs['Density'].default_value = 3.0    # clear, colourless (client reference)
    link(nt, va.outputs[0], out.inputs['Volume'])
    return m

def mat_rubber():
    m, nt, out = new_mat('rubber_bromobutyl')
    p = principled(nt, **{'Base Color': srgb((128, 131, 135)), 'Roughness': 0.6, 'Specular IOR Level': 0.45,
                          'Sheen Weight': 0.35, 'Sheen Roughness': 0.4})
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2500.0
    link(nt, tc.outputs['Object'], nz.inputs['Vector'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.15; b.inputs['Distance'].default_value = 0.00001
    link(nt, nz.outputs['Fac'], b.inputs['Height']); link(nt, b.outputs['Normal'], p.inputs['Normal'])
    link(nt, p.outputs['BSDF'], out.inputs['Surface'])
    return m

def mat_alu():
    """Clear-lacquered aluminium: anisotropic around the axis, faint embossed texture (as the client's vial image)."""
    m, nt, out = new_mat('aluminium_seal')
    p = principled(nt, **{'Base Color': srgb((c_alu := ALU_TONE)), 'Metallic': 1.0, 'Roughness': 0.34,
                          'Anisotropic': 0.55, 'Coat Weight': 0.35, 'Coat Roughness': 0.12})
    tg = nt.nodes.new('ShaderNodeTangent'); tg.direction_type = 'RADIAL'; tg.axis = 'Z'
    link(nt, tg.outputs['Tangent'], p.inputs['Tangent'])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 1400.0
    link(nt, tc.outputs['Object'], vor.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6000.0
    link(nt, tc.outputs['Object'], nz.inputs['Vector'])
    h = math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', vor.outputs['Distance'], 0.6), math_node(nt, 'MULTIPLY', nz.outputs['Fac'], 0.4))
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.22; b.inputs['Distance'].default_value = 0.000008
    link(nt, h, b.inputs['Height']); link(nt, b.outputs['Normal'], p.inputs['Normal'])
    rough = math_node(nt, 'ADD', 0.30, math_node(nt, 'MULTIPLY', nz.outputs['Fac'], 0.1))
    link(nt, rough, p.inputs['Roughness'])
    link(nt, p.outputs['BSDF'], out.inputs['Surface'])
    return m

def mat_button(col):
    """Matte polypropylene flip-off button (a glossy cap is one of the main CG tells)."""
    m, nt, out = new_mat('pp_button')
    p = principled(nt, **{'Base Color': srgb(col), 'Roughness': 0.5, 'Specular IOR Level': 0.45,
                          'Coat Weight': 0.12, 'Coat Roughness': 0.32})   # no SSS: its red-weighted radius left a rim line under the lip
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3000.0
    link(nt, tc.outputs['Object'], nz.inputs['Vector'])
    st = nt.nodes.new('ShaderNodeTexVoronoi'); st.inputs['Scale'].default_value = 9000.0     # moulded matte stipple
    link(nt, tc.outputs['Object'], st.inputs['Vector'])
    h = math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', nz.outputs['Fac'], 0.5), st.outputs['Distance'])
    link(nt, math_node(nt, 'ADD', 0.44, math_node(nt, 'MULTIPLY', nz.outputs['Fac'], 0.12)), p.inputs['Roughness'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.22; b.inputs['Distance'].default_value = 0.000008
    link(nt, h, b.inputs['Height']); link(nt, b.outputs['Normal'], p.inputs['Normal'])
    link(nt, p.outputs['BSDF'], out.inputs['Surface'])
    return m

def mat_label(drug, back=False):
    m, nt, out = new_mat(f'label_{drug}' + ('_back' if back else ''))
    tc = nt.nodes.new('ShaderNodeTexCoord')
    alb = nt.nodes.new('ShaderNodeTexImage')
    alb.image = bpy.data.images.load(os.path.join(CACHE, f'label_{drug}_albedo.png'), check_existing=True)
    alb.interpolation = 'Cubic'
    ink = nt.nodes.new('ShaderNodeTexImage')
    ink.image = bpy.data.images.load(os.path.join(CACHE, f'label_{drug}_ink.png'), check_existing=True)
    ink.image.colorspace_settings.name = 'Non-Color'
    link(nt, tc.outputs['UV'], alb.inputs['Vector']); link(nt, tc.outputs['UV'], ink.inputs['Vector'])
    if back:
        # glued side seen through the back window: white stock with the print faintly showing through, mirrored by UV
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['Factor'].default_value = 0.10
        mix.inputs['A'].default_value = srgb((236, 236, 232))
        link(nt, alb.outputs['Color'], mix.inputs['B'])
        p = principled(nt, **{'Roughness': 0.7, 'Specular IOR Level': 0.3})
        link(nt, mix.outputs['Result'], p.inputs['Base Color'])
        link(nt, p.outputs['BSDF'], out.inputs['Surface'])
        return m
    p = principled(nt, **{'Roughness': 1.0, 'Specular IOR Level': 0.0, 'Coat Weight': 0.0})   # fully matte (client reference: no sheen on print or bands)
    link(nt, alb.outputs['Color'], p.inputs['Base Color'])
    # paper 0.52, ink/varnish 0.36
    r = math_node(nt, 'ADD', 0.52, math_node(nt, 'MULTIPLY', ink.outputs['Color'], -0.16))
    # paper fibre: anisotropic noise along the web direction + fine grain
    f1 = nt.nodes.new('ShaderNodeTexNoise'); f1.inputs['Scale'].default_value = 1.0; f1.inputs['Detail'].default_value = 6
    fm = nt.nodes.new('ShaderNodeMapping'); fm.inputs['Scale'].default_value = (900.0, 260.0, 1.0)
    link(nt, tc.outputs['UV'], fm.inputs['Vector']); link(nt, fm.outputs['Vector'], f1.inputs['Vector'])
    f2 = nt.nodes.new('ShaderNodeTexNoise'); f2.inputs['Scale'].default_value = 2400.0
    link(nt, tc.outputs['UV'], f2.inputs['Vector'])
    h = math_node(nt, 'ADD', f1.outputs['Fac'], math_node(nt, 'MULTIPLY', f2.outputs['Fac'], 0.5))
    # (roughness fixed at 1.0: the earlier ink/paper roughness split put a soft vertical sheen down the label centre)
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.3; b.inputs['Distance'].default_value = 0.000008
    link(nt, h, b.inputs['Height']); link(nt, b.outputs['Normal'], p.inputs['Normal'])
    link(nt, p.outputs['BSDF'], out.inputs['Surface'])
    return m

# ------------------------------------------------------------------------------------------------ vial parts
LABEL_W = 75.0                                       # full wrap (6 deg seam at the back)
LABEL_Z0 = round(_REF['label_bottom'], 3)            # client reference
LABEL_H = round(_REF['label_top'] - _REF['label_bottom'], 3)
FILL_Z = round(_REF['label_top'] + 0.3, 2)  # default fill line: 0.3 mm above the label top, so the meniscus is a thin quiet line
FILL_Z_MIN, FILL_Z_MAX = 3.7, 31.0   # inner bottom centre .. start of the inner shoulder

def fill_to_z(fill):
    """fill: None -> FILL_Z; 0..1 -> fraction of the cylindrical inner body height; >1 -> millimetres."""
    if fill is None: return FILL_Z
    return fill if fill > 1 else FILL_Z_MIN + fill * (FILL_Z_MAX - FILL_Z_MIN - 1.0)

def make_label(name, drug, r_in=12.035, thick=0.11, seg_u=640):
    """Wrap-around label as a thin solid: outer printed face, inner (glued) face, edges. The front centre of the
    artwork faces -Y. The two free ends lift off the glass by up to 0.16 mm (real labels do, at the seam)."""
    span = LABEL_W / (r_in + thick)            # radians
    a_mid = -math.pi / 2
    a0 = a_mid - span / 2
    verts, faces, uvs, mats = [], [], [], []
    nz = 2
    def lift(u):
        e = 3.0 / LABEL_W
        t = max(0.0, (e - u) / e, (u - (1 - e)) / e)
        return 0.16 * t * t
    def add_face(idx, uv, mi):
        faces.append(idx); uvs.append(uv); mats.append(mi)
    grid = {}
    for side, r0 in (('o', r_in + thick), ('i', r_in)):
        for i in range(seg_u + 1):
            u = i / seg_u
            a = a0 + span * u
            rr = r0 + lift(u)
            for j in range(nz):
                z = LABEL_Z0 + LABEL_H * j / (nz - 1)
                grid[(side, i, j)] = len(verts)
                verts.append((rr * math.cos(a) * MM, rr * math.sin(a) * MM, z * MM))
    # outer face: art runs left->right as seen from the front (-Y), i.e. u increases with angle reversed
    for i in range(seg_u):
        for j in range(nz - 1):
            q = [grid[('o', i, j)], grid[('o', i + 1, j)], grid[('o', i + 1, j + 1)], grid[('o', i, j + 1)]]
            uv = [(i / seg_u, j / (nz - 1)), ((i + 1) / seg_u, j / (nz - 1)), ((i + 1) / seg_u, (j + 1) / (nz - 1)), (i / seg_u, (j + 1) / (nz - 1))]
            add_face(q, uv, 0)
            qi = [grid[('i', i, j)], grid[('i', i, j + 1)], grid[('i', i + 1, j + 1)], grid[('i', i + 1, j)]]
            uvi = [(i / seg_u, j / (nz - 1)), (i / seg_u, (j + 1) / (nz - 1)), ((i + 1) / seg_u, (j + 1) / (nz - 1)), ((i + 1) / seg_u, j / (nz - 1))]
            add_face(qi, uvi, 1)
    white = (0.5, 0.45)
    for i in range(seg_u):      # top and bottom edges
        add_face([grid[('o', i, nz - 1)], grid[('o', i + 1, nz - 1)], grid[('i', i + 1, nz - 1)], grid[('i', i, nz - 1)]], [white] * 4, 0)
        add_face([grid[('o', i, 0)], grid[('i', i, 0)], grid[('i', i + 1, 0)], grid[('o', i + 1, 0)]], [white] * 4, 0)
    for i in (0, seg_u):        # the two cut ends
        add_face([grid[('o', i, 0)], grid[('o', i, nz - 1)], grid[('i', i, nz - 1)], grid[('i', i, 0)]], [white] * 4, 0)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    uvl = me.uv_layers.new(name='UVMap')
    k = 0
    for poly, uv in zip(me.polygons, uvs):
        for li, c in zip(poly.loop_indices, uv):
            uvl.data[li].uv = c
    me.polygons.foreach_set('material_index', mats)
    fix_normals(me)
    me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat_label(drug)); ob.data.materials.append(mat_label(drug, back=True))
    # sharp edges on the thin rims
    for poly in me.polygons:
        if poly.material_index == 0 and abs(poly.normal.z) > 0.5:
            poly.use_smooth = False
    return ob

def liquid_profile(inner, fill_z=FILL_Z, ov=0.03, rise=0.9, decay=0.75):
    """Liquid: bottom/wall follow the glass inner surface pushed 0.03 mm into the glass (standard Cycles practice for a
    glass/liquid interface), top = meniscus: concave, rising ~0.9 mm at the wall (water on clean borosilicate)."""
    P = []
    for (r, z) in inner:
        if z > fill_z: break
        P.append((r + (ov if r > 0 else 0), z - ov))
    rw = 11.0 + ov
    P.append((rw, fill_z + rise))
    for i in range(1, 25):
        r = rw * (1 - i / 24) ** 1.0
        d = rw - r
        P.append((r, fill_z + rise * math.exp(-d / decay)))
    P[-1] = (0.0, fill_z)
    return dedupe(P)

def stopper_profile():
    zb = Z_LIP - PLUG_DEPTH                              # the reference neck shows a mid-grey plug through the glass
    P = [(0.0, zb + 0.35)]
    P += [(1.6 * i / 4, zb + 0.35 - 0.35 * math.sin(math.pi / 2 * i / 4)) for i in range(1, 5)]   # centre dimple
    P += [(5.6, zb)]
    P += arc(5.6, zb + 0.7, 0.7, -math.pi / 2, 0, 6)[1:]
    # plug sits 0.03 mm inside the 12.6 bore: an interference fit would make two faceted surfaces intersect (sawtooth)
    P = [(min(r, 6.27), z) for r, z in P]
    zt = Z_SEAL_TOP - 0.22                               # stopper top, under the seal's 0.2 mm top
    P += [(6.27, Z_LIP - 0.4), (6.27, Z_LIP), (9.5, Z_LIP)]
    P += arc(9.5, Z_LIP + 0.3, 0.3, -math.pi / 2, 0, 4)[1:]
    P += [(9.8, zt - 0.3)] + arc(9.5, zt - 0.3, 0.3, 0, math.pi / 2, 4)[1:] + [(0.0, zt)]
    return dedupe(P)

R_SEAL = round(_REF['crimp_r'], 3)         # crimp skirt outer radius (reference)
Z_SEAL_TOP = round(_REF['z_crimp_top'], 3) # top of the crimp (reference)

def seal_profile():
    """Crimp seal, 0.2 mm alu, rolled under the glass crown. Closed (outer then inner)."""
    zc = Z_CU                                        # the curl hugs the crown underside
    outer = [(R_NECK + 0.68, zc - 0.04), (R_NECK + 1.15, zc - 0.14)]
    outer += arc(R_SEAL - 0.55, zc + 0.4, 0.55, -math.pi / 2, 0, 8)[1:]
    outer += [(R_SEAL, zc + 1.2), (R_SEAL, Z_SEAL_TOP - 0.6)]
    outer += arc(R_SEAL - 0.6, Z_SEAL_TOP - 0.6, 0.6, 0, math.pi / 2, 8)[1:]
    outer += [(6.0, Z_SEAL_TOP)]
    inner = [(6.0, Z_SEAL_TOP - 0.18), (R_SEAL - 0.6, Z_SEAL_TOP - 0.18)]
    inner += arc(R_SEAL - 0.6, Z_SEAL_TOP - 0.58, 0.4, math.pi / 2, 0, 6)[1:]
    inner += [(R_SEAL - 0.2, zc + 1.2)]
    inner += arc(R_SEAL - 0.55, zc + 0.4, 0.35, 0, -math.pi / 2, 6)[1:]
    inner += [(R_NECK + 1.15, zc + 0.06), (R_NECK + 0.68, zc + 0.12)]
    return outer + inner + [outer[0]]

def seal_rfun(r, z, th):
    # crimp wrinkles: 20 soft folds, only in the rolled zone
    zw = Z_CU + 1.3
    if z < zw:
        w = min(1.0, (zw - z) / 0.9)
        return r + w * w * 0.028 * math.sin(20 * th + 0.7 * math.sin(3 * th))   # smooth folds; >~12 verts per fold at SEG=256
    return r

R_BTN = round(_REF['cap_r'], 3)            # flip-off button radius (reference, overhangs the crimp)
Z_BTN_TOP = round(_REF['z_cap_side_top'] + 0.15, 3)   # overall height: cap side top + a faint crown

def button_profile():
    zb = Z_SEAL_TOP + 0.05
    P = [(0.0, Z_BTN_TOP - 0.05), (7.5, Z_BTN_TOP - 0.03), (9.6, Z_BTN_TOP)]   # faint crown to the top face
    P += arc(R_BTN - 0.75, Z_BTN_TOP - 0.75, 0.75, math.pi / 2, 0, 12)[1:]     # rounded top edge (reference)
    P += [(R_BTN, zb + 0.45)]
    P += arc(R_BTN - 0.35, zb + 0.35, 0.35, 0, -math.pi / 2, 5)[1:]
    P += [(R_SEAL - 0.3, zb), (5.8, zb), (5.8, zb - 0.2), (0.0, zb - 0.2)]
    return dedupe(P)

def button_rfun(r, z, th):
    # moulded tear-off notch on the rim (as on real flip-off buttons, and the client's reference vial)
    d = math.atan2(math.sin(th - 0.0), math.cos(th - 0.0))
    if False and r > 9.5 and abs(d) < 0.07:      # no notch: the reference button is a plain cap
        return r - 0.45 * (1 - (abs(d) / 0.07) ** 2)
    return r

def receivers(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
    return c

def fill_receivers():
    c = bpy.data.collections.get('fill_receivers')
    if c is None:
        c = bpy.data.collections.new('fill_receivers')
    return c

_MATS = {}
def shared_mats():
    if not _MATS:
        _MATS.update(glass=mat_glass(), liquid=mat_liquid(), rubber=mat_rubber(), alu=mat_alu())
    return _MATS

def build_vial(drug, loc=(0, 0, 0), rot_deg=0.0, name=None, fill=None):
    M = shared_mats()
    name = name or drug
    root = bpy.data.objects.new(f'{name}_root', None)
    bpy.context.scene.collection.objects.link(root)
    gp, info = glass_profile()
    parts = []
    g = revolve(f'{name}_glass', gp); g.data.materials.append(M['glass']); parts.append(g)
    lq = revolve(f'{name}_liquid', liquid_profile(info['inner'], fill_z=fill_to_z(fill))); lq.data.materials.append(M['liquid']); parts.append(lq)
    st = revolve(f'{name}_stopper', stopper_profile()); st.data.materials.append(M['rubber']); parts.append(st)
    se = revolve(f'{name}_seal', seal_profile(), rfun=seal_rfun); se.data.materials.append(M['alu']); parts.append(se)
    bt = revolve(f'{name}_button', button_profile(), rfun=button_rfun); bt.data.materials.append(mat_button(DRUGS[drug]['cap'])); parts.append(bt)
    lb = make_label(f'{name}_label', drug); parts.append(lb)
    for o in parts:
        o.parent = root
    rc = fill_receivers()
    for o in (lb, bt, se):
        rc.objects.link(o)
    receivers('liquid_receivers').objects.link(lq)
    receivers('label_receivers').objects.link(lb)
    receivers('label_receivers').objects.link(bt)
    for o in (g, lq):
        receivers('glass_receivers').objects.link(o)
    receivers('cap_receivers').objects.link(bt)
    for o in (g, lq):     # clear glass/liquid: no Cycles shadow rays (they render as an opaque grey shadow that
        o.visible_shadow = GLASS_SHADOW   # the thick base would refract); label and cap still shadow
    root.location = Vector(loc)
    root.scale = (VIAL_XY_SCALE, VIAL_XY_SCALE, 1.0)
    root.rotation_euler = (0, 0, math.radians(rot_deg))
    return root, parts

# ------------------------------------------------------------------------------------------------ studio
def sweep(color, rough=0.85, floor_rough=0.32, name='sweep', floor_color=None, bounce=1.0, ao_dist=0.004):
    """Cyclorama: floor -> R80 mm cove -> wall, wide enough for any framing."""
    verts, faces = [], []
    xs = [-0.6 + 1.2 * i / 8 for i in range(9)]
    prof = [(y, 0.0) for y in [-0.6, -0.3, -0.1, 0.0, 0.04]]
    R = 0.16
    for i in range(1, 25):
        a = -math.pi / 2 + (math.pi / 2) * i / 24
        prof.append((0.04 + R * math.cos(a), R + R * math.sin(a)))
    prof += [(0.04 + R, z) for z in (0.3, 0.5, 0.9)]
    for (y, z) in prof:
        for x in xs:
            verts.append((x, y, z - 0.00002))
    n = len(xs)
    for j in range(len(prof) - 1):
        for i in range(n - 1):
            faces.append((j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.shade_smooth()
    fix_normals(me)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    m, nt, out = new_mat('sweep_mat')
    p = principled(nt, **{'Base Color': color, 'Roughness': rough, 'Specular IOR Level': 0.25})
    # very faint large-scale tonal variation so the sweep never looks like a flat CG fill
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nzt = nt.nodes.new('ShaderNodeTexNoise'); nzt.inputs['Scale'].default_value = 8.0
    link(nt, tc.outputs['Object'], nzt.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 0.05; mix.inputs['A'].default_value = color
    link(nt, nzt.outputs['Color'], mix.inputs['B'])
    if floor_color is not None:      # floor -> wall tone ramp over the first 60 mm of height
        sep0 = nt.nodes.new('ShaderNodeSeparateXYZ'); link(nt, tc.outputs['Object'], sep0.inputs[0])
        fm = nt.nodes.new('ShaderNodeMix'); fm.data_type = 'RGBA'
        link(nt, math_node(nt, 'DIVIDE', sep0.outputs['Z'], 0.06, clamp=True), fm.inputs['Factor'])
        fm.inputs['A'].default_value = floor_color; fm.inputs['B'].default_value = color
        link(nt, fm.outputs['Result'], mix.inputs['A'])
    # contact darkening: short-range AO (4 mm) so the vial sits on the sweep instead of floating
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.samples = 16; ao.inputs['Distance'].default_value = ao_dist
    aom = nt.nodes.new('ShaderNodeMix'); aom.data_type = 'RGBA'; aom.blend_type = 'MULTIPLY'
    link(nt, math_node(nt, 'SUBTRACT', 1.0, ao.outputs['AO']), aom.inputs['Factor'])
    link(nt, mix.outputs['Result'], aom.inputs['A']); aom.inputs['B'].default_value = (0.25, 0.26, 0.28, 1)
    link(nt, aom.outputs['Result'], p.inputs['Base Color'])
    # satin floor (soft, faint reflection of the vial), matte cove/wall
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); link(nt, tc.outputs['Object'], sep.inputs[0])
    t = math_node(nt, 'DIVIDE', sep.outputs['Z'], 0.03, clamp=True)
    link(nt, math_node(nt, 'ADD', floor_rough, math_node(nt, 'MULTIPLY', t, rough - floor_rough)), p.inputs['Roughness'])
    link(nt, math_node(nt, 'ADD', 0.5, math_node(nt, 'MULTIPLY', t, -0.25)), p.inputs['Specular IOR Level'])
    if bounce < 1.0:
        # what the glass refracts and what the label receives as bounce are decoupled: diffuse rays see a darker sweep
        lp = nt.nodes.new('ShaderNodeLightPath')
        dk = nt.nodes.new('ShaderNodeMix'); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'
        link(nt, lp.outputs['Is Diffuse Ray'], dk.inputs['Factor'])
        link(nt, aom.outputs['Result'], dk.inputs['A']); dk.inputs['B'].default_value = (bounce, bounce, bounce, 1)
        link(nt, dk.outputs['Result'], p.inputs['Base Color'])
    link(nt, p.outputs['BSDF'], out.inputs['Surface'])
    ob.data.materials.append(m)
    return ob

def area(name, size, loc, target, power, color=(1, 1, 1), shape='RECTANGLE', spread=180.0, cam=False, caustics=False, linked=False):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = shape
    if shape in ('RECTANGLE', 'ELLIPSE'):
        ld.size, ld.size_y = size
    else:
        ld.size = size[0]
    ld.energy = power * LIGHT_SCALE; ld.color = color; ld.spread = math.radians(spread)
    ld.use_shadow = True
    try: ld.is_caustics_light = caustics
    except Exception: pass
    ob = bpy.data.objects.new(name, ld); bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    ob.visible_camera = cam
    if linked:
        ob.light_linking.receiver_collection = fill_receivers() if linked is True else receivers(linked)
    return ob

def card(name, size, loc, target, color=(0, 0, 0, 1), emission=0.0, cam=False, soft=0.0):
    if os.environ.get('VIAL_NOFLAGS') and emission == 0: return None
    """Flag (black) or bounce card (white). Invisible to the camera, visible to reflections/refraction."""
    me = bpy.data.meshes.new(name)
    w, h = size
    me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    m, nt, out = new_mat(name + '_mat')
    if emission > 0:
        e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = color; e.inputs['Strength'].default_value = emission
        link(nt, e.outputs[0], out.inputs['Surface'])
    else:
        p = principled(nt, **{'Base Color': color, 'Roughness': 1.0, 'Specular IOR Level': 0.0})
        if soft > 0:      # soft-edged flag: opaque core fading to transparent toward the long edges, so its
            tc = nt.nodes.new('ShaderNodeTexCoord')          # refraction through the vial has no hard lines (ticks)
            sx = nt.nodes.new('ShaderNodeSeparateXYZ'); link(nt, tc.outputs['Generated'], sx.inputs[0])
            dist = math_node(nt, 'ABSOLUTE', math_node(nt, 'SUBTRACT', sx.outputs['X'], 0.5))
            fac = math_node(nt, 'DIVIDE', math_node(nt, 'SUBTRACT', 0.5, dist), soft, clamp=True)
            fac = math_node(nt, 'MULTIPLY', fac, math_node(nt, 'SUBTRACT', 3.0, math_node(nt, 'MULTIPLY', fac, 2.0)))
            fac = math_node(nt, 'MULTIPLY', fac, fac) if False else math_node(nt, 'MULTIPLY', fac, math_node(nt, 'MULTIPLY', fac, 1.0))
            tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
            link(nt, fac, mx.inputs['Fac']); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, p.outputs['BSDF'], mx.inputs[2])
            link(nt, mx.outputs[0], out.inputs['Surface'])
        else:
            link(nt, p.outputs['BSDF'], out.inputs['Surface'])
    me.materials.append(m)
    ob.visible_camera = cam
    ob.visible_shadow = False
    return ob

def world(strength, rot_deg=0.0, tint=(1, 1, 1, 1)):
    w = bpy.data.worlds.new('studio'); bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = strength
    hdr = os.path.join(CACHE, 'monochrome_studio_02_2k.exr')
    if os.path.exists(hdr):
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot_deg))
        env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hdr, check_existing=True)
        link(nt, tc.outputs['Generated'], mp.inputs['Vector']); link(nt, mp.outputs['Vector'], env.inputs['Vector'])
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0
        link(nt, env.outputs['Color'], mix.inputs['A']); mix.inputs['B'].default_value = tint
        link(nt, mix.outputs['Result'], bg.inputs['Color'])
    else:
        bg.inputs['Color'].default_value = (0.5, 0.5, 0.5, 1)
    link(nt, bg.outputs[0], out.inputs['Surface'])
    w.cycles_visibility.camera = False

def camera(loc, target, lens=100.0, fstop=22.0, focus=None):
    cd = bpy.data.cameras.new('cam'); cd.lens = lens
    cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36.0; cd.sensor_width = 36.0
    cd.clip_start = 0.01; cd.clip_end = 10
    ob = bpy.data.objects.new('cam', cd); bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = ob
    if fstop:
        cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
        cd.dof.aperture_blades = 7; cd.dof.aperture_rotation = math.radians(10)
        cd.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
    return ob

LIGHT_CFG = dict(            # light set, tuned against the client reference (match_compare.py region table, Dec 21)
    wall=222, floor=215, world=0.05, bg=90, bounce=0.2, ao=0.004,
    strip=5.0, streak=2.5, streak_w=0.035, top=3.0, key=27.0, fill=0.0, glow=1.0,
    refl=1.05, refl_z=0.22, floor_flag=0.0, cap_under=0.6,
    flag_x=0.045, flag_y=0.05, flag_w=0.05, flag_soft=0.0,
)
if os.environ.get('VIAL_LIGHT'):
    LIGHT_CFG.update(json.loads(os.environ['VIAL_LIGHT']))

def rig_light():
    """Bright field, matched to the client reference. In sprite/transparent use the camera never sees the sweep, so
    its tones only shape what the glass refracts: a mid-grey wall and a darker floor give the reference's grey glass and
    heavy dark base, and close black flags trace dark refracted edges around the shoulder, neck and body. A narrow
    frontal key with little ambient gives the label its cylindrical falloff. Two narrow front strips draw vertical
    streaks on the glass (hidden from transmission rays, so they don't refract through the liquid as ticks)."""
    c = LIGHT_CFG
    sweep(srgb((c['wall'], c['wall'] + 2, c['wall'] + 5)), rough=0.7, floor_rough=0.7,
          floor_color=srgb((c['floor'], c['floor'] + 1, c['floor'] + 3)), bounce=c['bounce'], ao_dist=c['ao'])
    world(c['world'], rot_deg=40)
    sw = bpy.data.objects['sweep']; receivers('sweep_receivers').objects.link(sw)
    area('bg_wall', (0.6, 0.4), (0.0, -0.30, 0.30), (0, 0.15, 0.03), c['bg'], linked='sweep_receivers')   # sets the refracted backdrop tone
    rc = card('front_reflector', (0.6, 0.30), (0.0, -0.50, c['refl_z']), (0, 0, 0.03), color=(1, 1, 1, 1), emission=c['refl'])
    if rc is not None:                 # seen only in reflections (crimp, glass sheen); lights nothing
        rc.visible_diffuse = False; rc.visible_transmission = False
    for nm, x in (('strip_L', -0.15), ('strip_R', 0.15)):   # rims on glass only; not seen through the glass (no ticks in the liquid)
        ob = area(nm, (0.02, 0.24), (x, 0.10, 0.07), (0, 0, 0.026), c['strip'], linked='glass_receivers')
        ob.visible_transmission = False
    for nm, loc, pw in (('streak_L', (-0.13, -0.24, 0.04), c['streak']), ('streak_R', (0.15, -0.22, 0.04), c['streak'] * 0.8)):
        ob = area(nm, (c['streak_w'], 0.22), loc, (0, 0, 0.026), pw, linked='glass_receivers')   # wide enough that the
        # concave back wall's mirror image of it stays soft (a 1 cm strip drew thin 'ticks' inside the liquid and neck)
        ob.visible_transmission = False
    area('top', (0.22, 0.22), (0.02, -0.06, 0.30), (0, 0, 0.03), c['top'])
    area('key_front', (0.10, 0.20), (0.0, -0.42, 0.06), (0, 0, 0.022), c['key'], linked='label_receivers')   # frontal key on the label only: Lambert falloff, and no hot stripe down the crimp
    area('cap_under', (0.10, 0.05), (0.0, -0.20, 0.015), (0, 0, 0.046), c['cap_under'], linked='cap_receivers')   # lifts the cap's lower rim
    if c['fill'] > 0:
        area('fill', (0.45, 0.35), (-0.20, -0.40, 0.10), (0, 0, 0.025), c['fill'])
    area('wall_glow', (0.14, 0.10), (0.0, 0.035, 0.012), (0, 0.13, 0.10), c['glow'], spread=120)
    card('flag_L', (c['flag_w'], 0.22), (-c['flag_x'], c['flag_y'], 0.06), (0, 0, 0.06), soft=c['flag_soft'])
    card('flag_R', (c['flag_w'], 0.22), (c['flag_x'], c['flag_y'], 0.06), (0, 0, 0.06), soft=c['flag_soft'])
    if c['floor_flag'] > 0:   # black card flat on the floor in front: darkens the crimp's lower half and the base edge
        ff = card('floor_flag', (0.10, c['floor_flag']), (0.0, -0.016 - c['floor_flag'] / 2, 0.0003), (0.0, -0.016 - c['floor_flag'] / 2, 1.0))

# ------------------------------------------------------------------------------------------------ clear rig (in-scene ground)
# Video 2 worlds (pricedrop/build_timeline.py WORLDS): the plate ground gradients the vial must show through its glass.
WORLD_BG = {
    'light': ('#F2F4F7', '#DEE3EA'),
    'dark':  ('#0A2552', '#03132E'),
    'end':   ('#F7F7F7', '#E6EDF7'),
}
_BACKDROPS = []

def _hex_lin(h):
    h = h.lstrip('#'); return srgb(tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)))[:3]

def _pbr_neutral(c):
    """Khronos PBR Neutral tone mapping (Blender's 'Khronos PBR Neutral' view), linear in -> linear display out."""
    c = list(c); x = min(c); off = x - 6.25 * x * x if x < 0.08 else 0.04
    c = [v - off for v in c]; peak = max(c); start = 0.8 - 0.04
    if peak < start: return c
    d = 1 - start; new_peak = 1 - d * d / (peak + d - start)
    c = [v * new_peak / peak for v in c]; g = 1 - 1 / (0.15 * (peak - new_peak) + 1)
    return [v * (1 - g) + new_peak * g for v in c]

def _scene_lin_for_display(target_lin, exposure):
    """Scene-linear emission that the Khronos PBR Neutral view (at this exposure) displays as target_lin."""
    k = 2.0 ** exposure; guess = list(target_lin)
    for _ in range(200):
        out = _pbr_neutral([v * k for v in guess])
        guess = [max(0.0, gv + (t - o) / k) for gv, t, o in zip(guess, target_lin, out)]
    return guess

def backdrop(world, z_bot=None, z_top=None, dist=0.10, size=0.40, split=None, top=None, bot=None):
    """The plate's own ground, in the scene: a camera-visible emissive card behind the vial with the world's vertical
    gradient (top colour at z_top, bottom at z_bot, metres; optional split = fraction of the height that stays the top
    colour, like the end card). Invisible to diffuse rays (it does not relight the approved label) and to shadows; the
    glass refracts exactly this, so clear glass shows navy on navy and grey on grey. Colours are pre-inverted through
    the PBR Neutral view + exposure at render time (render_settings), so the rendered ground equals the plate hex."""
    top = top or WORLD_BG[world][0]; bot = bot or WORLD_BG[world][1]
    zc, half = VIAL_H / 2 * MM, VIAL_H * 0.59 * MM          # default: the V2 sprite frame (VIAL_H x 1.18, centred)
    z_top = z_top if z_top is not None else zc + half
    z_bot = z_bot if z_bot is not None else zc - half
    me = bpy.data.meshes.new('backdrop'); w = size
    me.from_pydata([(-w / 2, 0, -w / 2), (w / 2, 0, -w / 2), (w / 2, 0, w / 2), (-w / 2, 0, w / 2)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new('backdrop', me); bpy.context.scene.collection.objects.link(ob)
    ob.location = (0, dist, (z_top + z_bot) / 2)
    m, nt, out = new_mat('backdrop_mat')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    link(nt, tc.outputs['Object'], sep.inputs[0])
    zz = math_node(nt, 'ADD', sep.outputs['Z'], (z_top + z_bot) / 2)          # object z -> world z
    t = math_node(nt, 'DIVIDE', math_node(nt, 'SUBTRACT', zz, z_bot), (z_top - z_bot), clamp=True)   # 0 bottom .. 1 top
    if split:   # the top colour holds for the top `split` fraction, then ramps to the bottom colour
        t = math_node(nt, 'DIVIDE', t, 1.0 - split, clamp=True)
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    link(nt, t, mix.inputs['Factor'])
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Strength'].default_value = 1.0
    link(nt, mix.outputs['Result'], e.inputs['Color']); link(nt, e.outputs[0], out.inputs['Surface'])
    me.materials.append(m)
    ob.visible_diffuse = False; ob.visible_shadow = False; ob.visible_volume_scatter = False
    _BACKDROPS.append((mix, _hex_lin(bot), _hex_lin(top)))
    _update_backdrops(bpy.context.scene.view_settings.exposure)
    return ob

def _update_backdrops(exposure):
    for mix, bot, top in _BACKDROPS:
        mix.inputs['A'].default_value = tuple(_scene_lin_for_display(bot, exposure)) + (1.0,)
        mix.inputs['B'].default_value = tuple(_scene_lin_for_display(top, exposure)) + (1.0,)

def reflection_env(strength, rot_deg=40):
    """A studio environment seen ONLY by first-bounce glossy rays (Light Path: glossy ray with transmission depth 0).
    The crimp (metal) mirrors it, so it reads silver on any ground; the glass's outer surface picks up only a faint
    Fresnel sheen; nothing seen THROUGH the glass (refraction, inner reflections) ever sees it, so it cannot turn clear
    glass milky. Diffuse/camera/shadow rays see black."""
    w = bpy.data.worlds.new('clear_env'); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
    hdr = os.path.join(CACHE, 'monochrome_studio_02_2k.exr')
    if os.path.exists(hdr):
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot_deg))
        env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hdr, check_existing=True)
        link(nt, tc.outputs['Generated'], mp.inputs['Vector']); link(nt, mp.outputs['Vector'], env.inputs['Vector'])
        link(nt, env.outputs['Color'], bg.inputs['Color'])
    else:
        bg.inputs['Color'].default_value = (0.6, 0.6, 0.6, 1)
    lp = nt.nodes.new('ShaderNodeLightPath')
    gate = math_node(nt, 'MULTIPLY', lp.outputs['Is Glossy Ray'], math_node(nt, 'LESS_THAN', lp.outputs['Transmission Depth'], 0.5))
    link(nt, math_node(nt, 'MULTIPLY', gate, strength), bg.inputs['Strength'])
    link(nt, bg.outputs[0], out.inputs['Surface'])
    w.cycles_visibility.camera = False; w.cycles_visibility.diffuse = False; w.cycles_visibility.transmission = False
    return w

def rig_clear(world='light', top=None, bot=None, z_top=None, z_bot=None):
    """Clear-glass rig for plates rendered WITH their real ground in-scene (client, Dec 21: "isn't transparent").
    Nothing bright sits behind the vial in the refraction path: the only thing behind it is the plate's own ground
    (backdrop()), so the glass shows navy on navy and light grey on light grey. Dark edges come from black side flags
    (out of frame), highlights from narrow strips/streaks that the glass reflects but never refracts. The label key,
    crimp reflector and cap lights are the approved light-set ones (label/crimp/cap look unchanged on any world).
    No floor and no sweep: the sprites float on the 2D ground."""
    c = LIGHT_CFG
    world_ = world if world in WORLD_BG else ('dark' if world == 'navy' else 'light')
    backdrop(world_, split=(0.46 if world_ == 'end' and top is None else None), top=top, bot=bot, z_top=z_top, z_bot=z_bot)
    reflection_env(CLEAR_CFG['env'])
    cc = CLEAR_CFG
    for nm, z, hh, k in (('front_reflector', c['refl_z'], 0.20, cc['refl']), ('front_reflector_lo', cc['refl_lo_z'], cc['refl_lo_h'], cc['refl_lo'])):
        # the low band sits where the crimp skirt's near-horizontal reflection lands (it is what makes the crimp silver)
        rc = card(nm, (0.8, hh), (0.0, -0.50, z), (0, 0, z), color=(1, 1, 1, 1), emission=k) if k > 0 else None
        if rc is not None:   # in front of the vial: reflected by the crimp/glass, never refracted
            rc.visible_diffuse = False; rc.visible_transmission = False
    for nm, x in (('strip_L', -0.15), ('strip_R', 0.15)):      # rims: reflected by the glass, never refracted
        ob = area(nm, (0.02, 0.24), (x, 0.10, 0.07), (0, 0, 0.026), c['strip'], linked='glass_receivers')
        ob.visible_transmission = False
    for nm, loc, pw in (('streak_L', (-0.13, -0.24, 0.04), c['streak']), ('streak_R', (0.15, -0.22, 0.04), c['streak'] * 0.8)):
        ob = area(nm, (c['streak_w'], 0.22), loc, (0, 0, 0.026), pw, linked='glass_receivers')
        ob.visible_transmission = False
    area('top', (0.22, 0.22), (0.02, -0.06, 0.30), (0, 0, 0.03), c['top'], linked='label_receivers')
    area('key_front', (0.10, 0.20), (0.0, -0.42, 0.06), (0, 0, 0.022), c['key'], linked='label_receivers')
    area('cap_under', (0.10, 0.05), (0.0, -0.20, 0.015), (0, 0, 0.046), c['cap_under'], linked='cap_receivers')
    card('flag_L', (CLEAR_CFG['flag_w'], 0.22), (-CLEAR_CFG['flag_x'], CLEAR_CFG['flag_y'], 0.03), (0, 0, 0.03))
    card('flag_R', (CLEAR_CFG['flag_w'], 0.22), (CLEAR_CFG['flag_x'], CLEAR_CFG['flag_y'], 0.03), (0, 0, 0.03))

CLEAR_CFG = dict(flag_x=0.045, flag_y=0.05, flag_w=0.05, refl=1.05, refl_lo=0.0, refl_lo_z=0.028, refl_lo_h=0.02, env=0.9)
if os.environ.get('VIAL_CLEAR'):
    CLEAR_CFG.update(json.loads(os.environ['VIAL_CLEAR']))

def rig_navy():
    """Dark field on brand navy: strips behind the vial draw bright edge lines, a cool glow on the wall gives depth,
    a restrained front fill keeps the white label clean but not glaring."""
    sweep(srgb((5, 26, 60)), rough=0.7)
    world(0.03, rot_deg=40, tint=(0.75, 0.85, 1.0, 1))
    area('strip_L', (0.03, 0.24), (-0.10, 0.12, 0.07), (0, 0, 0.026), 16.0)
    area('strip_R', (0.03, 0.24), (0.10, 0.12, 0.07), (0, 0, 0.026), 16.0)
    area('top', (0.16, 0.16), (0.0, 0.0, 0.28), (0, 0, 0.03), 2.5)
    area('fill', (0.40, 0.30), (-0.22, -0.40, 0.11), (0, 0, 0.025), 4.0)
    area('fill_label', (0.40, 0.30), (-0.18, -0.42, 0.09), (0, 0, 0.02), 40.0, linked=True)
    area('wall_glow', (0.12, 0.08), (0.0, 0.035, 0.010), (0, 0.13, 0.10), 1.6, color=(0.55, 0.75, 1.0), spread=110)
    card('flag_L', (0.05, 0.24), (-0.09, -0.02, 0.05), (0, 0, 0.05))
    card('flag_R', (0.05, 0.24), (0.09, -0.02, 0.05), (0, 0, 0.05))

# ------------------------------------------------------------------------------------------------ shots
LIGHT_SCALE = 0.05
VIAL_H = round(Z_BTN_TOP, 2)     # mm incl. button
def frame_cam(target_z_mm, frame_h_mm, elev_deg=3.0, azim_deg=0.0, lens=100.0, fstop=22.0, target_xy=(0, 0), focus_y_mm=-11.0):
    # focus defaults to the label face (12 mm in front of the axis), so the print is sharp at any f-stop
    vfov = 2 * math.atan(18.0 / lens)
    dist = (frame_h_mm / 2) / math.tan(vfov / 2) * MM
    t = Vector((target_xy[0] * MM, target_xy[1] * MM, target_z_mm * MM))
    e, a = math.radians(elev_deg), math.radians(azim_deg)
    loc = t + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
    focus = Vector((target_xy[0] * MM, focus_y_mm * MM, target_z_mm * MM))
    return camera(loc, t, lens=lens, fstop=fstop, focus=focus)

SHOTS = {
    # name: vials [(drug, (x,y) mm, rot deg)], rig, camera kwargs
    'sema_light':  dict(vials=[('semaglutide', (0, 0), 0)], rig='light', cam=dict(target_z_mm=25, frame_h_mm=100, elev_deg=7)),
    'tirz_navy':   dict(vials=[('tirzepatide', (0, 0), 0)], rig='navy', cam=dict(target_z_mm=25, frame_h_mm=100, elev_deg=7)),
    'pair_light':  dict(vials=[('semaglutide', (-15.5, -4), 8), ('tirzepatide', (15.5, 4), -8)], rig='light',
                        cam=dict(target_z_mm=25, frame_h_mm=134, elev_deg=7)),
    'pair_navy':   dict(vials=[('semaglutide', (-15.5, -4), 8), ('tirzepatide', (15.5, 4), -8)], rig='navy',
                        cam=dict(target_z_mm=25, frame_h_mm=134, elev_deg=7)),
    'macro_light': dict(vials=[('semaglutide', (0, 0), 12)], rig='light',
                        cam=dict(target_z_mm=36.5, frame_h_mm=44, elev_deg=16, azim_deg=-14, fstop=11, focus_y_mm=-6.0)),
    'macro_navy':  dict(vials=[('tirzepatide', (0, 0), 12)], rig='navy',
                        cam=dict(target_z_mm=36.5, frame_h_mm=44, elev_deg=16, azim_deg=-14, fstop=11, focus_y_mm=-6.0)),
    'sema_navy':   dict(vials=[('semaglutide', (0, 0), 0)], rig='navy', cam=dict(target_z_mm=25, frame_h_mm=100, elev_deg=7)),
    'tirz_light':  dict(vials=[('tirzepatide', (0, 0), 0)], rig='light', cam=dict(target_z_mm=25, frame_h_mm=100, elev_deg=7)),
    # end-card cut-outs: front 3/4, raised camera so the meniscus reads as an ellipse; use with --transparent
    'sema_alpha':  dict(vials=[('semaglutide', (0, 0), 8)], rig='light', res=(1125, 1800),
                        cam=dict(target_z_mm=25.5, frame_h_mm=76, elev_deg=9)),   # camera on the rig axis (flags stay at the edges); vial turned 8 deg
    'tirz_alpha':  dict(vials=[('tirzepatide', (0, 0), 8)], rig='light', res=(1125, 1800),
                        cam=dict(target_z_mm=25.5, frame_h_mm=76, elev_deg=9)),   # camera on the rig axis (flags stay at the edges); vial turned 8 deg
    # client-reference match (assets/vial/client/vial_*.png): front-on, camera ~3 deg up; use with --transparent vial
    'sema_match':  dict(vials=[('semaglutide', (0, 0), 0)], rig='light', res=(900, 1800),
                        cam=dict(target_z_mm=24.5, frame_h_mm=54, elev_deg=3, lens=200.0)),
    'tirz_match':  dict(vials=[('tirzepatide', (0, 0), 0)], rig='light', res=(900, 1800),
                        cam=dict(target_z_mm=24.5, frame_h_mm=54, elev_deg=3, lens=200.0)),
    'turntable':   dict(vials=[('semaglutide', (0, 0), 0)], rig='light', cam=dict(target_z_mm=25, frame_h_mm=100, elev_deg=7), spin=True),
}

def render_settings(samples, scale, exposure=0.0, threshold=0.01):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.device = 'CPU'
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.resolution_percentage = int(round(scale * 100))
    cy.samples = samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = threshold
    cy.adaptive_min_samples = min(32, samples)
    cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
    cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.denoising_prefilter = 'ACCURATE'
    B = int(os.environ.get('VIAL_BOUNCES', '24'))
    cy.max_bounces = B; cy.transmission_bounces = B; cy.glossy_bounces = 8; cy.diffuse_bounces = 3
    cy.transparent_max_bounces = 16; cy.volume_bounces = 2
    cy.caustics_refractive = True; cy.caustics_reflective = False
    cy.blur_glossy = 0.4
    cy.sample_clamp_direct = 0.0; cy.sample_clamp_indirect = 6.0
    cy.use_guiding = os.environ.get('VIAL_GUIDING', '1') == '1'
    cy.seed = 7
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Khronos PBR Neutral'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = exposure
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_depth = '16'
    sc.render.threads_mode = 'AUTO'
    _update_backdrops(exposure)          # keep an in-scene ground on its plate hex at this exposure

def setup_transparent(mode, roots):
    """RGBA output, straight alpha. The sweep is never seen directly by the camera, but glass/liquid still refract and
    reflect it (so the glass is never 'empty'); place the sprite on a backdrop of similar tone (#F7F7F7 for light)."""
    sc = bpy.context.scene
    sc.render.film_transparent = True
    sc.cycles.film_transparent_glass = False
    sc.render.image_settings.color_mode = 'RGBA'
    sw = bpy.data.objects.get('sweep') or bpy.data.objects.get('backdrop')   # light/navy rigs: sweep; clear rig: backdrop
    vial_objs = [o for r in roots for o in r.children]
    if mode == 'vial':
        sw.visible_camera = False      # the camera sees transparency; the glass still refracts/reflects it
    elif mode == 'both':
        sw.is_shadow_catcher = True

def render_shadow_pass(path, roots):
    """Shadow-only RGBA, by ratio instead of Cycles' shadow catcher (which also caught light-linking, the cove's
    self-shadowing and rendered glass as a black blob): render the set with the vial present but camera-invisible,
    then without the vial; alpha = 1 - with/without (luminance, linear EXR). Glass-transmitted light stays correct.
    RGB is a cool near-black; multiply-composite or alpha-over onto the card."""
    import numpy as np
    sc = bpy.context.scene
    sc.render.film_transparent = False
    fmt = sc.render.image_settings
    fmt.file_format = 'OPEN_EXR'; fmt.color_mode = 'RGB'; fmt.color_depth = '32'
    vial_objs = [o for r in roots for o in r.children]
    for o in vial_objs:
        o.visible_camera = False
    tmp = [path + '.with.exr', path + '.without.exr']
    sc.render.filepath = tmp[0]; bpy.ops.render.render(write_still=True)
    for o in vial_objs:
        o.hide_render = True
    sc.render.filepath = tmp[1]; bpy.ops.render.render(write_still=True)
    lum = []
    for t in tmp:
        im = bpy.data.images.load(t)
        w, h = im.size
        px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(h, w, 4)
        lum.append(px[..., 0] * 0.2126 + px[..., 1] * 0.7152 + px[..., 2] * 0.0722)
    alpha = np.clip(1.0 - lum[0] / np.maximum(lum[1], 1e-6), 0.0, 1.0)
    out = np.zeros((h, w, 4), np.float32)
    out[..., 0], out[..., 1], out[..., 2] = 0.010, 0.016, 0.030
    out[..., 3] = alpha
    img = bpy.data.images.new('shadow_out', w, h, alpha=True, float_buffer=True)
    img.pixels.foreach_set(out.ravel())
    fmt.file_format = 'PNG'; fmt.color_mode = 'RGBA'; fmt.color_depth = '16'
    sc.view_settings.view_transform = 'Standard'
    img.save_render(path, scene=sc)
    for t in tmp:
        os.remove(t)

def reset():
    _BACKDROPS.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATS.clear()

def build_shot(name, fill=None, rig=None):  # noqa: builds vials, set, camera, liquid/cap lights
    S = SHOTS[name]
    reset()
    roots = []
    for drug, (x, y), rot in S['vials']:
        r, _ = build_vial(drug, loc=(x * MM, y * MM, 0), rot_deg=rot, name=f'{drug}_{len(roots)}', fill=fill)
        roots.append(r)
    (rig_light if (rig or S['rig']) == 'light' else rig_navy)()
    cam = frame_cam(**S['cam'])
    liquid_lights(cam, fill, rig or S['rig'], S['vials'])
    return S, roots

def liquid_lights(cam, fill, rig, vials):
    """Make the fill line unmistakable: a thin horizontal kicker behind the vial(s), placed where the near-flat liquid
    surface mirrors it into the lens (behind by d, raised by d*tan(camera elevation)), light-linked to the liquid only so
    it draws a bright meniscus line without adding a highlight to the glass or the set. A broad soft light linked to the
    flip-off buttons gives the caps a gentle highlight across the top."""
    zf = fill_to_z(fill) * MM
    fwd = (Vector((0, 0, 0.025)) - cam.location); fwd.z = 0; fwd.normalize()
    elev = math.atan2(cam.location.z - zf, (cam.location.xy - Vector((0, 0))).length)
    d = 0.10
    xs = [x * MM for _, (x, y), _ in vials]
    cx = sum(xs) / len(xs)
    p = Vector((cx, 0, 0)) + fwd * d
    p.z = zf + 0.6 * MM + d * math.tan(elev)
    # an emissive strip, not a lamp: the path is liquid reflection -> glass -> strip, and light linking would credit
    # it to the glass. Seen only by glossy/transmission rays; the cap hides it on the direct line of sight.
    k = float(os.environ.get('VIAL_KICK', 0.0 if rig in ('light', 'clear') else 5.0))   # light/clear: off (nothing bright behind the glass)   # light set: off (client reference shows a quiet line)
    kc = card('meniscus_kicker', (0.30, 0.016), tuple(p), (cx, 0, zf), color=(1, 1, 1, 1), emission=k) if k > 0 else None
    if kc is not None:
        kc.visible_diffuse = False; kc.visible_volume_scatter = False
        # emit only for rays that came through glass (transmission depth >= 2): the floor/sweep never see it
        nt = kc.data.materials[0].node_tree
        em = [n for n in nt.nodes if n.type == 'EMISSION'][0]
        lp = nt.nodes.new('ShaderNodeLightPath')
        gate = math_node(nt, 'GREATER_THAN', lp.outputs['Transmission Depth'], 1.5)
        link(nt, math_node(nt, 'MULTIPLY', gate, k), em.inputs['Strength'])
    area('cap_soft', (0.14, 0.10), (-0.04, -0.09, 0.16), (cx, 0, 0.051), 2.2 if rig == 'light' else 1.6, linked='cap_receivers')

def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument('--shot', default='sema_light'); ap.add_argument('--samples', type=int, default=128)
    ap.add_argument('--scale', type=float, default=1.0); ap.add_argument('--out', default=os.path.join(HERE, 'out'))
    ap.add_argument('--exposure', type=float, default=None); ap.add_argument('--threshold', type=float, default=0.01)
    ap.add_argument('--frames', type=int, default=0, help='turntable: total frames for 360 deg')
    ap.add_argument('--frame-range', default=None, help='a:b (turntable)')
    ap.add_argument('--tag', default=''); ap.add_argument('--save-blend', action='store_true')
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--fill', type=float, default=None, help='0..1 fraction of the body, or >1 = fill line in mm (default 26.3)')
    ap.add_argument('--rig', choices=['light', 'navy'], default=None, help='override the shot\'s set')
    ap.add_argument('--seed', type=int, default=7)
    ap.add_argument('--transparent', choices=['vial', 'shadow', 'both'], default=None,
                    help='RGBA film: vial = vial only (sweep hidden from camera, still refracted); '
                         'shadow = shadow-catcher pass only; both = vial + caught shadow in one image')
    a = ap.parse_args(argv)
    if a.list:
        print('\n'.join(SHOTS)); return
    os.makedirs(a.out, exist_ok=True)
    S, roots = build_shot(a.shot, fill=a.fill, rig=a.rig)
    expo = a.exposure if a.exposure is not None else (0.25 if S['rig'] == 'light' else 0.0)
    render_settings(a.samples, a.scale, expo, a.threshold)
    sc = bpy.context.scene
    cy = sc.cycles; cy.seed = a.seed
    if 'res' in S:
        sc.render.resolution_x, sc.render.resolution_y = S['res']
    if a.transparent and a.transparent != 'shadow':
        setup_transparent(a.transparent, roots)
    if a.transparent == 'shadow':
        p = os.path.join(a.out, f'{a.shot}{a.tag}.png')
        t0 = time.time(); render_shadow_pass(p, roots); dt = time.time() - t0
        print(f'RENDER {a.shot} shadow {a.samples}spp scale {a.scale}: {dt:.1f}s', flush=True)
        with open(os.path.join(a.out, 'timings.jsonl'), 'a') as fh:
            fh.write(json.dumps(dict(shot=a.shot, mode='shadow', samples=a.samples, scale=a.scale, seconds=round(dt, 2))) + '\n')
        return
    if a.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, f'{a.shot}.blend'))
    log = []
    if S.get('spin') and a.frames:
        lo, hi = (0, a.frames) if not a.frame_range else map(int, a.frame_range.split(':'))
        for f in range(lo, hi):
            for r in roots:
                r.rotation_euler = (0, 0, 2 * math.pi * f / a.frames)
            sc.render.filepath = os.path.join(a.out, f'{a.shot}{a.tag}_{f:04d}.png')
            t0 = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - t0
            log.append(dict(shot=a.shot, frame=f, samples=a.samples, scale=a.scale, seconds=round(dt, 2)))
            print(f'FRAME {f} {dt:.1f}s', flush=True)
    else:
        sc.render.filepath = os.path.join(a.out, f'{a.shot}{a.tag}.png')
        t0 = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - t0
        log.append(dict(shot=a.shot, samples=a.samples, scale=a.scale, threshold=a.threshold, seconds=round(dt, 2)))
        print(f'RENDER {a.shot} {a.samples}spp scale {a.scale}: {dt:.1f}s', flush=True)
    with open(os.path.join(a.out, 'timings.jsonl'), 'a') as fh:
        for l in log: fh.write(json.dumps(l) + '\n')

if __name__ == '__main__':
    main()
