"""Shot 2 of UGC Video 8: the signup lifts off the hero phone. One continuous camera take.

Everything moves on the shared clock in remotion/src/ugc8/spec.json (shot frame f = Blender frame f+1).
Motion is computed here in Python and baked per frame (camera, phone, cards, the light sweep), so the
curves are exactly what's written below and nothing jitters.

  python shot2.py -- --tex DIR --hdri FILE --out DIR [--fmt 4x5|9x16] [--scale 1] [--samples 96]
                     [--frames 1-195] [--step 1] [--still]          (--still: no motion blur)
  --tex holds screen/ tracker/ state/ name/ button/ plan/, each f_0001.jpg..f_0195.jpg
"""
import argparse, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
from mathutils import Vector, Matrix, Euler, Quaternion
import kit, studio, phone
from kit import lin, principled, rounded_slab, link

SPEC = json.load(open(os.path.join(HERE, "../../../remotion/src/ugc8/spec.json")))
TL = SPEC["timeline"]
N = TL["frames"]

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--tex", required=True); ap.add_argument("--hdri", required=True)
ap.add_argument("--out", required=True); ap.add_argument("--fmt", default="4x5")
ap.add_argument("--scale", type=float, default=1.0); ap.add_argument("--samples", type=int, default=96)
ap.add_argument("--frames", default=f"1-{N}"); ap.add_argument("--step", type=int, default=1)
ap.add_argument("--still", action="store_true"); ap.add_argument("--save", default="")
ap.add_argument("--only", default="", help="comma list of frames, overrides --frames")
ap.add_argument("--backdrop", default="#C4D2E6"); ap.add_argument("--sdiff", type=float, default=0.35)
ap.add_argument("--semit", type=float, default=0.95)
ap.add_argument("--noise", type=float, default=0.025)
a = ap.parse_args(argv)

# ---------------------------------------------------------------------------------------- easing
def clamp(x, lo=0.0, hi=1.0): return max(lo, min(hi, x))
def lerp(a_, b_, t): return a_ + (b_ - a_) * t
def smooth(t): t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10)       # quintic in-out
def ease_in_out(t): t = clamp(t); return 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2
def out_expo(t): t = clamp(t); return 1.0 if t >= 1 else 1 - 2 ** (-10 * t)
def spring(t, damp=6.0, w=4.6):
    """0->1 with one small overshoot (~4%), a damped spring; t=1 is about settled."""
    if t <= 0: return 0.0
    return 1 - math.exp(-damp * t) * math.cos(w * t)
def span(f, a0, a1): return clamp((f - a0) / max(1e-6, a1 - a0))


def monotone(keys):
    """keys: [(t, v)] -> f(t), C1 monotone cubic (Fritsch-Carlson). Flat at both ends, and flat at every
    local turnaround, so moves ease into and out of each extreme and glide through the rest."""
    ts = [k[0] for k in keys]; vs = [k[1] for k in keys]; n = len(keys)
    d = [(vs[i + 1] - vs[i]) / (ts[i + 1] - ts[i]) for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if d[i - 1] * d[i] <= 0: m[i] = 0.0
        else:
            h0, h1 = ts[i] - ts[i - 1], ts[i + 1] - ts[i]
            w1, w2 = 2 * h1 + h0, h1 + 2 * h0
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    def f(t):
        if t <= ts[0]: return vs[0]
        if t >= ts[-1]: return vs[-1]
        i = max(j for j in range(n - 1) if ts[j] <= t)
        h = ts[i + 1] - ts[i]; s = (t - ts[i]) / h
        h00 = 2 * s ** 3 - 3 * s ** 2 + 1; h10 = s ** 3 - 2 * s ** 2 + s
        h01 = -2 * s ** 3 + 3 * s ** 2; h11 = s ** 3 - s ** 2
        return h00 * vs[i] + h10 * h * m[i] + h01 * vs[i + 1] + h11 * h * m[i + 1]
    return f


def track(keys):
    """keys: [(t, (v0, v1, ...))] -> f(t) -> tuple, each channel monotone."""
    chans = [monotone([(t, v[c]) for t, v in keys]) for c in range(len(keys[0][1]))]
    return lambda t: tuple(ch(t) for ch in chans)


# ---------------------------------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
W_PX, H_PX = (1080, 1350) if a.fmt == "4x5" else (1080, 1920)
studio.render_settings(W_PX, H_PX, a.samples, a.scale, motion_blur=not a.still, threshold=a.noise)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, N
sc.render.use_persistent_data = True
studio.world(a.hdri)
studio.cyc(a.backdrop)
RIG = studio.light_rig()
studio.flags()

phone.SCREEN_EMIT = a.semit
phone.SCREEN_DIFFUSE = a.sdiff
P = phone.build_phone(image_dir=os.path.join(a.tex, "screen"), frames=N, finish="navy")
root = P["root"]
SW, SH = P["screen_dims"]
U = SW / SPEC["screen"]["w"]                       # metres per pt
SURF = P["screen"].location.z + 0.00001             # the screen's surface, phone-local z

# phone pose: stood up facing -Y (the camera side), leaned back a touch, like it's held
BASE = Euler((math.radians(90), 0, 0)).to_matrix().to_4x4()


def phone_pose(f):
    """Small, slow life in the phone itself; the camera does the travelling."""
    lean = lerp(-14, -4, smooth(span(f, 0, 120)))          # screen tipped up, settles toward upright
    yaw = lerp(18, 0, smooth(span(f, 0, 150)))             # starts angled the way her hand held it
    roll = 6 * (1 - smooth(span(f, 0, 90))) + 1.2 * math.sin(f / 31)
    lift_z = 0.004 * math.sin(f / 40)                      # a breath of float
    m = (Matrix.Translation((0, 0, 0.012 + lift_z)) @ Euler((math.radians(lean), 0, math.radians(yaw)), "XYZ")
         .to_matrix().to_4x4() @ Euler((0, math.radians(roll), 0)).to_matrix().to_4x4() @ BASE)
    return m


# ---------------------------------------------------------------------------------------- cards
CARD_IDS = ["tracker", "state", "name", "button", "plan"]
L = SPEC["layout"]; CS = SPEC["cards"]


def card_rect(cid):
    r = L[cid]; p = CS[cid]["pad"]
    return r["x"] - p, r["y"] - p, r["w"] + 2 * p, r["h"] + 2 * p


def card_material(cid):
    """The printed face: the UI as base colour under a clear coat, with enough emission that its
    whites match the screen at the moment it lifts off. The sides are frosted acrylic."""
    m = bpy.data.materials.new(f"face_{cid}")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    img = nt.nodes.new("ShaderNodeTexImage"); img.interpolation = "Cubic"; img.extension = "EXTEND"
    kit.seq_image(img, os.path.join(a.tex, cid), N)
    nt.links.new(tc.outputs["Generated"], img.inputs["Vector"])
    dim = nt.nodes.new("ShaderNodeMix"); dim.data_type = "RGBA"; dim.blend_type = "MULTIPLY"
    dim.inputs["Factor"].default_value = 1.0; dim.inputs["B"].default_value = (CARD_ALBEDO,) * 3 + (1,)
    nt.links.new(img.outputs["Color"], dim.inputs["A"])
    nt.links.new(dim.outputs["Result"], b.inputs["Base Color"])
    nt.links.new(img.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = CARD_EMIT
    b.inputs["Roughness"].default_value = 0.32
    b.inputs["Coat Weight"].default_value = 0.45
    b.inputs["Coat Roughness"].default_value = 0.06
    b.inputs["Specular IOR Level"].default_value = 0.3
    return m


CARD_EMIT = 0.9
CARD_ALBEDO = 0.3
M_EDGE = principled("card_edge", lin("#F4F7FB"), rough=0.22, coat=1.0, coat_rough=0.05, spec=0.5)
M_EDGE.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.55
M_EDGE_BLUE = principled("card_edge_blue", lin("#3C83F6"), rough=0.25, coat=1.0, coat_rough=0.05)

CARDS = {}
for cid in CARD_IDS:
    x, y, w, h = card_rect(cid)
    t = CS[cid]["thick"] / 1000
    # pivot at the card's centre on the screen surface, in phone-local coordinates
    cx = (x + w / 2) * U - SW / 2
    cy = SH / 2 - (y + h / 2) * U
    piv = bpy.data.objects.new(f"card_{cid}", None); link(piv)
    slab = rounded_slab(f"slab_{cid}", w * U, h * U, t, CS[cid]["radius"] * U, segs=16, rim=min(0.00045, t * 0.3),
                        rim_segs=4, mats=(M_EDGE_BLUE if cid == "button" else M_EDGE, card_material(cid)),
                        parent=piv, face_mat_up=1)
    slab.location = (0, 0, -t / 2)                # top face on the pivot
    CARDS[cid] = dict(piv=piv, slab=slab, home=Vector((cx, cy, SURF)), t=t)

# ---------------------------------------------------------------------------------------- card motion
LIFT = TL["lift"]; LAND = TL["land"]
# Height above the screen (m) and a small sideways set, per card: a shallow exploded stack, the
# bottom of the form nearest the lens. Small tilts so each catches the key a little differently.
STACK = {
    "tracker": dict(dz=0.010, dx=0.000, dy=0.004, rx=4, ry=-2, rz=-1.0),
    "state":   dict(dz=0.017, dx=-0.002, dy=0.002, rx=3, ry=3, rz=1.2),
    "name":    dict(dz=0.024, dx=0.002, dy=0.000, rx=2, ry=-3, rz=-0.8),
    "button":  dict(dz=0.031, dx=0.000, dy=-0.003, rx=6, ry=2, rz=0.6),
    "plan":    dict(dz=0.034, dx=0.000, dy=-0.004, rx=10, ry=-5, rz=-1.5),
}


def card_state(cid, f):
    """-> (visible, local matrix in phone space)."""
    S = STACK[cid]
    if cid == "plan":
        up0, up1 = TL["planLift"]; dn0, dn1 = TL["planLand"]
    else:
        up0 = LIFT[cid]; up1 = up0 + LIFT["dur"]; dn0 = LAND[cid]; dn1 = dn0 + LAND["dur"]
    vis = up0 <= f < dn1
    if f < dn0:
        k = spring(span(f, up0, up1) * 1.25) if f >= up0 else 0.0
    else:
        k = 1 - ease_in_out(span(f, dn0, dn1))
    # rise straight up first, then the tilt and the sideways set come in (reads as "lifting off")
    kr = smooth(span(f, up0 + 3, up1 + 4)) if f < dn0 else k
    bob = 0.0006 * math.sin((f - up0) / 9 + CARD_IDS.index(cid) * 1.7) * smooth(span(f, up0 + 8, up1 + 6)) * (1 if f < dn0 else k)
    dz = S["dz"] * k + bob
    # taps: the card dips ~1 mm and springs back
    tap = TL["tapButton"] if cid == "button" else (TL["tapPlan"] if cid == "plan" else None)
    if tap is not None and f >= tap - 3:
        p = span(f, tap - 3, tap + 1)
        dz -= 0.0012 * (smooth(p) if f < tap + 1 else math.exp(-(f - tap - 1) / 2.2) * math.cos((f - tap - 1) / 2.6))
    h = CARDS[cid]["home"]
    loc = Vector((h.x + S["dx"] * kr, h.y + S["dy"] * kr, h.z + dz))
    rot = Euler((math.radians(S["rx"] * kr), math.radians(S["ry"] * kr), math.radians(S["rz"] * kr)))
    return vis, Matrix.Translation(loc) @ rot.to_matrix().to_4x4()


# ---------------------------------------------------------------------------------------- camera
cam_d = bpy.data.cameras.new("cam")
cam_d.sensor_fit = "HORIZONTAL"; cam_d.sensor_width = 19.2      # 9:16 adds height, never crops width
cam_d.clip_start = 0.01
cam = bpy.data.objects.new("cam", cam_d); link(cam); sc.camera = cam
cam_d.dof.use_dof = True
cam_d.dof.aperture_blades = 9
cam_d.dof.aperture_rotation = math.radians(10)


def P_local(name):
    """Named points in phone-local space (metres): what the camera looks at and focuses on."""
    def at(cid, z=0.0):
        h = CARDS[cid]["home"]; return Vector((h.x, h.y, h.z + z))
    return {
        "screen": Vector((0, 0, SURF)),
        "upper": Vector((0, 0.022, SURF)),
        "stack": Vector((0, 0.004, SURF + 0.018)),
        "state": at("state", STACK["state"]["dz"]),
        "name": at("name", STACK["name"]["dz"]),
        "button": at("button", STACK["button"]["dz"]),
        "plan": at("plan", STACK["plan"]["dz"]),
        "plan_low": at("plan", 0.008),
    }[name]


# Keyframes of the one take. az: degrees around the phone (0 = straight on, + = camera to its right);
# el: degrees above the screen's horizon; dist: metres to the aim point; lens mm; roll deg;
# aim/focus: named points (blended between keys). Times in shot frames.
CAM = [
    # f    aim      az    el    dist   lens  roll  fstop focus
    (0,   "screen", -40,  -12,  0.30,  40,  -8.0,  5.6, "screen"),
    (22,  "screen", -24,   -2,  0.36,  45,  -4.0,  5.6, "screen"),
    (40,  "stack",   -4,    6,  0.40,  50,  -1.0,  6.3, "state"),
    (60,  "stack",   32,   18,  0.38,  55,   2.5,  6.3, "name"),
    (76,  "name",    30,   10,  0.28,  65,   3.0,  7.1, "name"),
    (90,  "button",  18,   -6,  0.27,  65,   1.5,  7.1, "button"),
    (110, "screen",   6,    6,  0.335, 50,   0.0,  6.3, "screen"),
    (128, "upper",  -10,   10,  0.32,  52,  -1.0,  6.3, "plan_low"),
    (146, "plan",   -30,   22,  0.28,  60,  -4.0,  7.1, "plan"),
    (162, "plan",   -16,   12,  0.27,  62,  -2.0,  7.1, "plan"),
    (180, "screen",  -4,    4,  0.35,  55,  -0.5,  8.0, "screen"),
    (194, "screen",   0,  1.5,  0.355, 55,   0.0,  8.0, "screen"),
]
CAM_F = [k[0] for k in CAM]
cam_track = track([(k[0], (k[2], k[3], k[4], k[5], k[6], k[7])) for k in CAM])


def blend_points(f, idx, pose):
    """Aim/focus point: the named points of neighbouring keys, cross-faded with the same easing."""
    i = max(j for j in range(len(CAM)) if CAM[j][0] <= f) if f >= CAM[0][0] else 0
    j = min(i + 1, len(CAM) - 1)
    pa = pose @ P_local(CAM[i][idx]); pb = pose @ P_local(CAM[j][idx])
    if i == j: return pa
    return pa.lerp(pb, smooth(span(f, CAM[i][0], CAM[j][0])))


def cam_state(f, pose):
    az, el, dist, lens, roll, fstop = cam_track(f)
    aim = blend_points(f, 1, pose)
    # orbit around the aim point in the phone's own frame (so "straight on" means its screen)
    rot3 = pose.to_3x3().normalized()
    normal = rot3 @ Vector((0, 0, 1)); up = rot3 @ Vector((0, 1, 0))
    d = normal.copy()
    d.rotate(Quaternion(up, math.radians(az)))
    side = up.cross(d).normalized()
    d.rotate(Quaternion(side, -math.radians(el)))
    pos = aim + d * dist
    # a handheld-free, slow drift so even the holds breathe
    pos += Vector((0.0015 * math.sin(f / 23), 0, 0.001 * math.sin(f / 29 + 1)))
    fwd = (aim - pos).normalized()
    q = fwd.to_track_quat("-Z", "Y")
    q = q @ Quaternion((0, 0, 1), math.radians(roll))
    foc = blend_points(f, 8, pose)
    return pos, q, lens, fstop, max(0.02, (foc - pos).dot(fwd))


# ---------------------------------------------------------------------------------------- light sweep
# A long soft strip that only the glossy rays see, placed at the mirror direction of the plan card
# for the camera, travelling across it (138-162): the highlight that runs over the hero card.
sweep_me = bpy.data.meshes.new("sweep")
import bmesh
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5); bm.to_mesh(sweep_me); bm.free()
sweep = bpy.data.objects.new("sweep", sweep_me); link(sweep)
sweep.scale = (0.06, 0.9, 1)
m_sw = bpy.data.materials.new("sweep"); m_sw.use_nodes = True
nt = m_sw.node_tree; nt.nodes.clear()
em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 0.0
out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], out.inputs[0])
sweep_me.materials.append(m_sw)
for attr in ("visible_camera", "visible_diffuse", "visible_shadow", "visible_transmission", "visible_volume_scatter"):
    setattr(sweep, attr, False)
SW0, SW1 = TL["sweep"]


def sweep_state(f, pose, cam_pos, card_world):
    p = span(f, SW0, SW1)
    strength = 3.2 * math.sin(math.pi * p) ** 0.6 if SW0 <= f <= SW1 else 0.0
    c = card_world.to_translation()
    n = (card_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    v = (cam_pos - c).normalized()
    r = (2 * n.dot(v) * n - v).normalized()             # mirror direction of the camera
    side = n.cross(r).normalized()
    pos = c + r * 0.35 + side * lerp(-0.16, 0.16, ease_in_out(p))
    q = (c - pos).normalized().to_track_quat("-Z", "Y")  # face the card
    q = q @ Quaternion((0, 0, 1), math.radians(-25))     # the strip crosses the card on a slant
    return pos, q, strength


# ---------------------------------------------------------------------------------------- bake
def key(ob, path, f, interp=None):
    ob.keyframe_insert(path, frame=f)


bf = lambda f: f + 1   # shot frame -> Blender frame
q_prev = None
for f in range(N):
    pose = phone_pose(f)
    root.matrix_world = pose
    key(root, "location", bf(f)); key(root, "rotation_euler", bf(f)); key(root, "scale", bf(f))
    pos, q, lens, fstop, focus = cam_state(f, pose)
    if q_prev is not None and q.dot(q_prev) < 0:
        q.negate()                                   # keep the quaternion path continuous for motion blur
    q_prev = q.copy()
    cam.location = pos; cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = q
    key(cam, "location", bf(f)); key(cam, "rotation_quaternion", bf(f))
    cam_d.lens = lens; cam_d.dof.aperture_fstop = fstop; cam_d.dof.focus_distance = focus
    cam_d.keyframe_insert("lens", frame=bf(f))
    cam_d.dof.keyframe_insert("aperture_fstop", frame=bf(f))
    cam_d.dof.keyframe_insert("focus_distance", frame=bf(f))
    for cid, c in CARDS.items():
        vis, local = card_state(cid, f)
        mw = pose @ local
        c["piv"].matrix_world = mw
        key(c["piv"], "location", bf(f)); key(c["piv"], "rotation_euler", bf(f)); key(c["piv"], "scale", bf(f))
        c["slab"].hide_render = not vis
        c["slab"].keyframe_insert("hide_render", frame=bf(f))
        if cid == "plan":
            spos, sq, sstr = sweep_state(f, pose, pos, mw)
    sweep.location = spos; sweep.rotation_mode = "QUATERNION"; sweep.rotation_quaternion = sq
    key(sweep, "location", bf(f)); key(sweep, "rotation_quaternion", bf(f))
    em.inputs["Strength"].default_value = sstr
    em.inputs["Strength"].keyframe_insert("default_value", frame=bf(f))


if a.save:
    bpy.ops.wm.save_as_mainfile(filepath=a.save)

# ---------------------------------------------------------------------------------------- render
os.makedirs(a.out, exist_ok=True)
if a.only:
    frames = [int(x) for x in a.only.split(",")]
else:
    f0, f1 = (int(x) for x in a.frames.split("-"))
    frames = list(range(f0, f1 + 1, a.step))
for fr in frames:
    sc.frame_set(fr)
    sc.render.filepath = os.path.join(a.out, f"f_{fr:04d}.png")
    if os.path.exists(sc.render.filepath) and not a.only:
        continue
    bpy.ops.render.render(write_still=True)
