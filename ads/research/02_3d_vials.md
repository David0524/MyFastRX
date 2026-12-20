# 02 — Photoreal 3D injection vials, rendered on CPU (research + technical plan)

For Video 2 of `glp1-glass/BRIEF_PRICE_DROP_2026-12.md` ("GLP-1 Prices Just Dropped"): two realistic glass vials
(Semaglutide, Tirzepatide), a white label with blue accents, drug name + Rx, "Compounded", no dose, no maker. The client
warned against "artificial-looking or overly reflective bottles". Researched 2026-12-20 in this container (4 vCPU Intel
Xeon @ 2.1 GHz, 15 GB RAM, no GPU, no /dev/dri, 55 GB free disk).

---

## 0. Executive recommendation

**Pipeline: use Blender 5.3.1 Cycles on the CPU to render the vial plates (with OIDN denoising), build the scene entirely
from a Python script, and composite the kinetic type in the existing Chromium/three.js page. Keep three.js as the
fast previz and animatic tool, driven by the same timeline JSON.**

```
timeline.json (camera + vial transforms per frame, shared)
   ├─► three.js previz page (MeshPhysicalMaterial, seconds/frame)  → animatic, timing, VO sync, client sign-off
   └─► Blender (bpy / `blender -b -P build_scene.py`)  Cycles CPU + OIDN
          → plates/vials_9x16/f####.png (16-bit, typeless, backdrop included)
             └─► Chromium page (existing render.mjs pattern): draw plate i, then type, disclaimer, grain
                    → raw RGBA → ffmpeg (as today)   ×3 aspect ratios from ONE plate render
```

Why Cycles over the alternatives:

| Option | Glass realism | Runs here? | Cost per 1080×1920 frame | Verdict |
|---|---|---|---|---|
| **Blender Cycles CPU + OIDN** | True multi-interface refraction (glass→liquid→glass), caustics/MNEE, physical DOF and motion blur, Embree, path guiding (CPU only) | **Yes.** `pip index versions bpy` lists 5.3.1 for this Python 3.13. The 428 MB wheel `bpy-5.3.1-cp313-cp313-manylinux_2_28_x86_64.whl` downloaded fine and bundles `libOpenImageDenoise 2.5` (CPU device), `libembree4`, `libtbb`. The official `blender-5.3.1-linux-x64.tar.xz` (406 MB) is reachable at download.blender.org. apt only has the outdated 4.0.2. | **Estimate 1.5–4 min** at 128–256 spp adaptive + OIDN on 4 vCPU (unmeasured; see §2.6). Benchmark one frame first. | **Recommended** |
| three.js MeshPhysicalMaterial (raster, in-page) | One refraction layer from a screen-space transmission buffer; cannot show the back wall + liquid + label back properly. It looks "CG" on hero close-ups. | Yes (SwiftShader WebGL2 verified, EXT_color_buffer_float OK) | ~1–5 s | Previz and the fallback only |
| three-gpu-pathtracer | Good, but… | The **current package (0.0.31, 2026-12-09) is WebGPU-only** and needs `three >= 0.187` (the project pins 0.170). A WebGPU adapter *does* appear in headless Chromium here (full `chromium` channel + `--enable-unsafe-webgpu --enable-features=Vulkan --use-vulkan=swiftshader --use-webgpu-adapter=swiftshader`, on a localhost page; the headless-shell build reports none). Compute-shader path tracing on SwiftShader is emulated GPU on 4 cores, though. Its OIDN denoiser runs through `oidn-webgpu` (TF.js-style UNet on WebGPU), which is also emulated. | Likely far slower than native Cycles (unmeasured), and it needs a three.js upgrade | Not recommended |
| Blender EEVEE | Raytraced screen-space refraction approximation. Weaker than Cycles for thick glass + liquid. | Uncertain. EEVEE needs a GPU API. Blender 5.3 makes Vulkan the default on Linux and the bpy wheel bundles `libvulkan.so.1`. This container has a lavapipe Vulkan ICD at `/opt/lavapipe/lvp_icd.json`, so EEVEE-on-lavapipe *might* work headless, but I did not verify it. | Unknown | Skip for the hero shots |

**Expected total cost.** 18 s × 30 fps = 540 frames → roughly **13–36 CPU-hours** serial at 1.5–4 min/frame. Ways to cut it:

1. **One typeless plate serves all three aspect ratios.** Render the vials once at 1080×1920 and keep them inside the
   central 1080×1080 safe square. Then 4:5 (1080×1350) and 1:1 (1080×1080) are crops of the same plate, and only the
   type is recomposed per format. This saves 2× the render cost outright.
2. Render 3D only where vials are on screen. End card and text-only beats can reuse a held frame or a 2D plate.
3. Adaptive sampling (noise threshold 0.01–0.02) and a render border/crop around the vials when the backdrop is a
   flat gradient composited in 2D (see §2.7 for when that is allowed).
4. Fan out frame ranges to parallel cloud sessions (each has 4 vCPU). Cycles is deterministic per frame with a fixed
   seed, so ranges stitch cleanly.
5. The motion is subtle by design. Shorter 3D beats (e.g. 3 × 3 s hero moves = 270 frames) halve the bill again.

**First concrete step (≈15 min):** run `python3 -m venv /tmp/.../bl && pip install bpy==5.3.1` (or untar the official
build), build the scene script, and time **one** frame at 64 / 128 / 256 spp with OIDN. Then commit to the frame plan.

**Side finding:** `glp1-glass/render.mjs` hard-codes
`/opt/pw-browsers/chromium-1194/chrome-linux/chrome`, which no longer exists. The installed build is
`/opt/pw-browsers/chromium-1243` (and the `channel:'chromium'` launch works). The script will fail to launch until
that path is updated or removed.

---

## 1. Real vial geometry (numbers)

### 1.1 ISO 8362-1:2018 tubular injection vials, Table 1 (from the public iTeh sample of the standard)

Symbols: d1 = body OD, d2 = crown (flange) OD, d3 = neck OD (max), d4 = bore ID, h1 = overall height, h2 = min.
height of the cylindrical body, h3 = bore depth (cylindrical opening), s1 = wall, s2 = bottom thickness (min).
Figure note "d": edge ≈ R0.8 (or a 45° chamfer) on the crown.

| Size | Brimful mL | d1 body OD | d2 crown OD | d3 neck OD max | d4 bore | h1 height | h2 min | h3 | r1 ≈ | r2 ≈ | s1 wall | s2 min | mass g |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2R | 4 | 16 ±0.15 | 13 (+0.2/−0.3) | 10.5 | 7.0 ±0.2 | 35 ±0.5 | 22 | 8 ±0.5 | 2.5 | 1.5 | 1.0 ±0.04 | 0.6 | 4.4 |
| 3R | 5 | 16 | 13 | 10.5 | 7.0 | 40 | 27 | 8 | 2.5 | 1.5 | 1.0 | 0.6 | 5.5 |
| 4R | 6 | 16 | 13 | 10.5 | 7.0 | 45 | 32 | 8 | 2.5 | 1.5 | 1.0 | 0.6 | 5.7 |
| 6R | 10 | 22 ±0.2 | 20 ±0.2 | 16.5 | 12.6 ±0.2 | 40 | 26 | 8.5 | 3.5 | 2 | 1.0 | 0.7 | 7.9 |
| 8R | 11.5 | 22 | 20 | 16.5 | 12.6 | 45 | 31 | 8.5 | 3.5 | 2 | 1.0 | 0.7 | 8.7 |
| 10R | 13.5 | 24 ±0.2 | 20 | 16.5 | 12.6 | 45 | 30 | 9 | 4.0 | 2 | 1.0 | 0.7 | 9.5 |
| 20R | 26 | 30 ±0.25 | 20 | 17.5 | 12.6 | 55 | 35 | 10 | 5.5 | 2.5 | 1.2 ±0.05 | 1.0 | 16.2 |

(The sample PDF's table layout is merged across rows. The values above are read from its row/column grouping. Where a
cell is shared by a block of sizes it is repeated. The 6R–10R s1 value is 1.0 ±0.04 and 20R–30R is 1.2 ±0.05.
Which of r1/r2 is the shoulder and which is the heel is not legible in the sample. Model r1 at the shoulder–neck blend
and r2 at the bottom heel, then check against the client photo.)

**Which size to model.** The client's own vial image (`glp1-glass/images/vial_semaglutide_v2.png`) has these
proportions: height/body-diameter ≈ 1.9 and crown/body ≈ 0.84 (teal flip-off over a silver seal). That matches
**10R** (45/24 = 1.875, 20/24 = 0.83) with a **20 mm seal** almost exactly. 2R (2.19, 0.81) is too slim and 6R
(1.82, 0.91) has too fat a crown. **Recommendation: model 10R, 24 × 45 mm, 20 mm crown, 1.0 mm wall.**

Derived 10R numbers for modelling (mm, Blender units = mm × 0.001 m, or work at 1 unit = 1 cm):
- Body: OD 24.0, ID 22.0, cylinder from z = r2 (heel) up to z ≈ 30–32, shoulder blend (r1 ≈ 4) into the neck OD 16.5.
- Neck: OD 16.5, bore ID 12.6 (the bore wall is thick, ~2 mm, which is why the neck looks "solid" and bright in photos).
- Crown/flange: OD 20.0, ≈ 3.5–4 mm tall (estimated; the sample doesn't show it), top edge R0.8. Overall height 45.
- Bottom: ≥ 0.7 mm. Tubular vials have a slight concave push-up of ~0.3–0.5 mm, a visible heel ring and very slight
  wall-thickness variation. Model the bottom 0.9 mm with a 0.3 mm dome.
- Fill: inner cross-section π·11² = 380 mm² → **1 mL ≈ 2.6 mm of liquid height**. Real compounded fills are 1–5 mL
  (2.6–13 mm, which looks nearly empty). For readability, fill to ~45–55 % of the visible body (≈ 6–7 mL, 15–18 mm).
  That's a design choice, and it stays truthful because the brief says "appearance may vary". Add a meniscus: water in
  glass rises ~0.5–1 mm at the wall with a concave profile.

### 1.2 Aluminium crimp seals, ISO 8362-3:2001 Table 1 (from the public iTeh sample)

| Nominal | d1 inner Ø (+0.1/−0.05) | centre hole d2, types A–C | type D | alu thickness e | height h (±0.2) | r (±0.2) |
|---|---|---|---|---|---|---|
| 13 mm | 13.35 | 3–8 | 8–9 | ≤ 0.242 | **6.3** | 1.0 |
| 20 mm | 20.35 | 6–11 | 10–13 | ≥ 0.168 | **7.3–7.8** | 1.0 |

Modelling the flip-off look on a 20 mm seal (the seal dimensions are ISO; the button dimensions are estimated from the
client image and typical West/Wheaton photos, since no button datasheet was public):
- **Aluminium shell:** OD ≈ 20.35 + 2 × 0.2 ≈ 20.8 mm. Visible skirt height above the crimp ≈ 4.5–5 mm, and it rolls
  under the crown flange (the crimp hides ~2.5 mm). Crimp wrinkles: 12–24 tiny radial folds at the bottom edge. Finish is
  clear-lacquered aluminium: metalness 1, roughness 0.25–0.35, **anisotropic** (tangent around the axis), plus a faint
  concentric tooling ring pattern on the top annulus. The client image shows a lightly embossed matte-silver texture,
  so use a bump noise of 0.02 mm.
- **Polypropylene flip-off button:** Ø ≈ 20–21 mm (it overhangs the shell slightly), ~2.5–3 mm thick, a soft 0.3–0.5 mm
  edge radius, and a small notch/tab on the rim (visible in the client image at right). **Matte** PP: roughness 0.45–0.6,
  specular ~0.5, subtle SSS. Colour per drug, e.g. brand blue or teal. A glossy cap is one of the main "CG" tells.
- 13 mm variant if 2R/4R are ever used: shell h 6.3, button Ø ≈ 13.5 mm.

### 1.3 Rubber stopper
- Grey bromobutyl (stoppers commonly specified as bromobutyl/chlorobutyl, often fluoropolymer-coated, e.g. Datwyler
  OmniFlex; 2R uses 13 mm, and 6R/10R/20R use 20 mm stoppers per SCHOTT's listing).
- Visible through the neck glass as a dark grey plug. 20 mm serum stopper (estimated, no public drawing found):
  flange Ø ≈ 19.5 mm × 3.5 mm under the seal (hidden). **Plug Ø ≈ 12.9–13.0 mm (a slight interference fit in the
  12.6 bore) × 6–8 mm deep, which is the visible part.** It is often a flat-bottom plug with a slight centre dimple.
- Material: base colour sRGB ≈ (0.32, 0.33, 0.34), roughness 0.65–0.75, faint sheen. The dark plug is what makes the
  neck read as glass, because it gives the bright refracted edges something to sit against.

### 1.4 Label
- The client image puts the label band at ≈ 46 % of overall height → on 10R, **label height ≈ 20–21 mm**, bottom edge
  ≈ 3–4 mm above the base (the label is kept off the heel radius).
- Circumference at 24 mm = 75.4 mm. Either (a) a full wrap with 3–5 mm overlap (label length ≈ 79 mm, overlap seam
  hidden at the back), or (b) a ~60–65 mm label leaving a ~10–15 mm clear "window" at the back so the liquid shows
  through the vial (premium; it also refracts the backdrop). Use (b) for hero three-quarter turns.
- Thickness ≈ 0.08–0.1 mm (paper/PP face stock + adhesive). Offset the label cylinder +0.1 mm from the glass OD to
  avoid z-fighting / coincident faces in Cycles.
- Layout per brief: white ground, blue accent bands/rules (the client uses top/bottom bands), drug name in caps,
  "Compounded Medication", "Rx Only". No dose, no maker, no MyFastRx logo. Generate the label art as a 4096 px wide
  texture in the existing Chromium page (vector-sharp type, same font as the ad), with separate maps:
  albedo, roughness (ink slightly glossier than paper: paper 0.6–0.7, ink/varnish 0.35–0.45), and a bump map with paper fibre at
  ~0.01–0.02 mm amplitude.

---

## 2. Photoreal glass — three.js vs path tracing

### 2.1 three.js MeshPhysicalMaterial (for previz / fallback)
Current docs (threejs.org, page references r187): `transmission` 0–1 (keep `opacity` 1), `thickness` (0 = thin-walled,
else volume, in mesh units), `ior` default 1.5 (range 1–2.333), `dispersion` (0–1, transmissive only),
`attenuationColor` + `attenuationDistance` (world units), `specularIntensity`/`specularColor`, `clearcoat`,
`roughness`, `iridescence`. They advise always setting an environment map.

Recommended previz values (r170 has all of these):
```js
glass = new THREE.MeshPhysicalMaterial({
  color: 0xffffff, metalness: 0, roughness: 0.02,
  transmission: 1, thickness: 0.2 /* cm: ~2 walls */, ior: 1.47 /* borosilicate */,
  attenuationColor: new THREE.Color(0.93, 0.98, 0.97), attenuationDistance: 3.0 /* cm, faint green-blue edge tint */,
  specularIntensity: 0.85, envMapIntensity: 0.6, dispersion: 0.05, side: THREE.FrontSide,
});
liquid = new THREE.MeshPhysicalMaterial({ transmission: 1, ior: 1.333, thickness: 2.2, roughness: 0,
  attenuationColor: new THREE.Color(0.97, 0.99, 1.0), attenuationDistance: 10 });
renderer.toneMapping = THREE.NeutralToneMapping; // or AgXToneMapping; PBR Neutral keeps label blues accurate
```
Known limitations (threejs forum):
- Transmission samples one screen buffer of *opaque* objects rendered first, so transmissive objects don't see each
  other. Vial 2 behind vial 1 vanishes, and the liquid inside the glass isn't seen through the glass.
- DoubleSide transmission reflects its own geometry. Back faces have been handled differently since r150.
- The usual workaround is a backside-first pass (render back faces to a buffer, then front faces with the backside
  thickness). `@pmndrs/vanilla` ships drei's `MeshTransmissionMaterial` for vanilla three.js (no React). It adds
  chromatic aberration, anisotropic blur and `backside`, but the vanilla version still can't see other transmissive
  objects.

These limits are why the hero plates should be path traced.

### 2.2 three-gpu-pathtracer (gkjohnson): checked
- npm 0.0.31 (2026-12-09). The README says *"Path tracing project using three-mesh-bvh and WebGPU compute shaders"*
  and *"The project requires WebGPU"*. peerDeps: `three >= 0.187.0`, `three-mesh-bvh >= 0.10.1`. Only
  MeshStandard/MeshPhysical materials are supported, and spot/directional/point lights only with MIS.
- It has `OIDNDenoiser` (`setDenoiser(new OIDNDenoiser({ initUNetFromURL, auxWeightsUrl }))`, importing
  `oidn-webgpu` and using weights from the oidn-weights repo), an FSR upscaler, transparent-background modes and
  PhysicalCamera DOF. It also has an "Animation Rendering" example (renderVideo.html), which is the right shape for
  offline frames.
- Headless: in this container WebGPU is exposed only on the full Chromium channel with the SwiftShader adapter (verified,
  `adapter.info.architecture = "swiftshader"`). This is functional but CPU-emulated GPU, and I didn't benchmark it.
  Expect it to be slower than native Cycles (Embree + SIMD) by a wide margin, with an emulated-WebGPU denoiser on top.
  Using it would also force upgrading the project from three 0.170 to 0.187+ (the WebGPU renderer / TSL).
- `oidn-web` (pissang, npm 0.5.0) is likewise WebGPU-only ("only available on browsers that support WebGPU").

### 2.3 Blender Cycles: settings for these vials
Geometry (all in a Python build script, no hand modelling):
- The glass is a closed solid shell (outer surface + inner surface, 1.0 mm apart), built by revolving a 2D profile from
  the §1.1 numbers with Screw/Spin and a Bevel on the heel and shoulder. Use smooth shading with real
  geometry, not normal tricks. 128–192 radial segments.
- Liquid: a separate closed mesh whose side wall **overlaps the inner glass by ~0.02–0.05 mm** (the standard Cycles
  workaround for the glass→liquid interface, since Cycles has no nested-dielectric priority). Top = meniscus surface.
- Stopper plug, seal shell, button and label as separate meshes (that's how the commercial vial models are split too:
  glass body, rubber closure, aluminium cap, label, liquid fill).

Materials (Principled BSDF):
- Glass: Transmission 1, IOR **1.47–1.49** (Type I borosilicate), roughness 0–0.01 with a 0.0–0.03 noise/smudge
  roughness map. Absorption via a Volume Absorption node (colour ≈ (0.93, 0.98, 0.97), density tuned so the 2 mm neck
  wall and the edges pick up a faint green-blue). Dispersion: **Blender 5.3 added dispersion to the Principled BSDF
  transmission** (RGB-based, OpenPBR-aligned). Use a very low value. Real borosilicate (Abbe ~65) shows almost no
  fringing, and visible rainbow edges look fake.
- Liquid: IOR 1.333, clear, maybe a slight absorption.
- Label: Principled with paper roughness map. Blender 5.2 LTS added a **Thin Wall** option to the Principled BSDF for
  thin sheets (paper). Use it, or a tiny translucency, so backlight glows faintly through the label edge.
- Rubber: as §1.3. Aluminium: Metallic with anisotropy. Button: matte PP with low SSS.

Render settings (starting point, to be tuned by the benchmark):
```python
sc = bpy.context.scene; cy = sc.cycles
sc.render.engine = 'CYCLES'; cy.device = 'CPU'
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
cy.samples = 256; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.015; cy.adaptive_min_samples = 32
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
cy.denoising_prefilter = 'ACCURATE'
cy.max_bounces = 16; cy.transmission_bounces = 16; cy.glossy_bounces = 6; cy.diffuse_bounces = 3
cy.transparent_max_bounces = 8; cy.caustics_refractive = True; cy.caustics_reflective = False
cy.blur_glossy = 0.5           # "Filter Glossy"
cy.sample_clamp_indirect = 5   # kill fireflies from the strip lights through glass
cy.use_guiding = True          # path guiding, CPU-only (Open PGL); helps light through glass, not a caustic solver
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.view_settings.view_transform = 'Khronos PBR Neutral'   # or 'AgX' + look 'Medium High Contrast'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '16'
```
(Verify the property names against the installed 5.3 API. They're from the Cycles Python API as I know it and were not
executed here.)
- Seed: test both a fixed seed and `cy.use_animated_seed` with OIDN. Denoised animations can "boil". Higher spp with a
  fixed seed is usually calmer when the camera moves slowly.
- Shadow caustics (MNEE): the bright focused spot inside a glass vial's shadow on the sweep is a strong "real photo"
  cue. Enable it per light/caster/receiver and test. The path-guiding release notes say guiding is *not* a caustic
  solver like MNEE.

### 2.4 Why EEVEE is skipped
EEVEE always needs a GPU API (OpenGL historically, Vulkan default on Linux as of 5.3). Headless means EGL/Xvfb or
Vulkan-on-lavapipe here, which is possible but unverified. Its refraction is still screen-space/raytrace-approximate,
which is the same "CG glass" problem as three.js.

### 2.5 Other headless options noted
- A Blender MCP route exists (ahujasid/blender-mcp: a socket add-on plus `execute_blender_code`; che-blender-mcp runs
  Blender in background mode). It isn't needed here, because a plain `bpy` script is simpler and reproducible.

### 2.6 Per-frame cost: how to get a real number
I found no published CPU timing for a comparable glass scene. Blender Open Data scores samples/minute per device, and
the forum timings I found were GPU or 128-core EPYC. Glass is expensive (deep transmission paths), but this scene is
geometrically tiny: two vials, a sweep and some cards, no textures besides the label, so BVH and shading are cheap.
My estimate for 4 vCPU at 2.1 GHz: **~0.6–1.0 s per spp-frame-megapixel-ish**, which works out to **1.5–4 min per
1080×1920 frame at 128–256 adaptive spp + OIDN (~3–6 s of that is OIDN CPU)**. Measure before planning. The benchmark
script should print `time per frame` for 64/128/256 spp and save the three stills side by side.

### 2.7 Compositing with the 2D typography
Glass refracts what is behind it, so **anything the viewer sees through a vial must exist in the Blender scene**.
Rules:
1. **Backdrop (gradient sweep, floor, soft shadows) is rendered in Blender**, not added later. A transparent-film
   render through glass shows "nothing" refracted, which is a classic fake look. Cycles' Film → Transparent Glass
   option exists, but it discards the refraction distortion.
2. **Type in front of or beside the vials:** composite in Chromium over the plate (exactly today's render.mjs flow:
   `window.__render(t)` draws `plates/.../f####.png` as the bottom layer, then type, disclaimer and grain). Render an
   **object-index / Cryptomatte or simple alpha mask pass** of each vial (a second, cheap Cycles view layer with
   holdouts at 16 spp), so type can tuck *behind* a vial edge with a correct matte.
3. **Big price type that must sit *behind* a vial and be seen refracted through it:** render those type frames first
   (Chromium → PNG sequence), then load them in Blender as an **image-sequence texture on an emissive card** behind the
   vials. Cycles then refracts the real type. Composite the frontal, un-refracted parts over it in 2D. That's two
   passes, but it's the only honest way to get "price seen through glass".
4. Final look passes are applied **in the Chromium composite, over everything**, so 3D and type share one grain/halation:
   - grain: fine luminance grain, ~2–3 % amplitude, regenerated per frame with a seeded hash (deterministic)
   - bloom: Blender compositor Glare (Bloom/Fog Glow) at very low mix *or* in 2D. Keep it barely visible on
     highlights only.
   - optional subtle vignette / lens distortion < 0.5 %.
5. ffmpeg stays as today (near-lossless intermediate → final encode per aspect).

---

## 3. Lighting & look (anti-"CG", anti-"overly reflective")

### 3.1 Photographic logic for glass
Glass is defined by its **edges**, and edges come from what the glass reflects and refracts at grazing angles:
- **Bright field** (light background, which matches the brand's #F7F7F7 glass world): place **black flags/cards just
  outside frame left and right**. The glass edges then read as crisp dark lines. Amateur Photographer's bottle guide:
  move the black foam-core strips "to create a subtle outline rather than a black stripe". Fstoppers' wine-bottle
  setup uses a black card cut-out to define edges, and the softbox distance sets rim width.
- **Dark field** (dark background, e.g. a navy hero beat): **two strip softboxes behind/beside the subject** draw
  white edge lines. PetaPixel's glassware tutorial uses two 8×36-inch strip boxes shaped as "a tall vertical face" to
  "precisely light the parts of the glass meant to be defined".
- Squareshot: black flags "block unwanted reflections and create definition", and white reflectors fill.
- Bottle photographers use f/11 or smaller so label-to-edge is sharp. In 3D that means **don't over-blur**: keep both
  vials sharp and let only the sweep fall off.

### 3.2 Concrete Cycles light rig (bright-field, recommended base look)
- **Sweep:** a curved cyclorama plane, off-white to very light cool grey gradient (≈ #F4F5F7 → #DCE1E8), roughness 0.8.
  Vials stand on it with real contact shadows (+ MNEE caustic test).
- **Key strip lights (2):** area lights, rectangle 10 × 60 cm equivalent scaled to the vial (aspect ~1:6), at ±50–60°
  behind-side, spread 30–60°. They give one clean, tall, soft vertical highlight on each side of each vial. This is the
  "pharma ad" highlight.
- **Top softbox:** 60 × 60, above and slightly front. It shapes the matte button and the aluminium top ring.
- **Black flags (2):** emission-black planes left/right outside frame, Ray Visibility: Camera off (visible to
  glossy/transmission only). They give the dark edge lines that make glass read.
- **Fill card:** large white plane at front-left at low intensity. It lifts the label evenly so the brand blue stays
  accurate.
- **Optional HDRI** at low strength (0.15–0.35) just for richness inside highlights. Use a *dark-ceiling, rectangle-
  softbox* studio, not an interior with windows/couches. Busy interiors reflecting in the glass are the #1 "fake
  render" tell, and "overly reflective" is literally that.
- **Light linking** (Blender ≥ 4.0) to give each vial its own rim intensity, and **ray visibility** on the cards to
  control what reflects vs what lights.

### 3.3 Poly Haven CC0 studio HDRIs (checked via api.polyhaven.com, category "studio")
Best fit for controlled glass (softboxes, dark ceilings, minimal clutter):
- `studio_small_09` (umbrella, softbox, infinity; 720k downloads), `studio_small_08` (same set),
  `studio_small_03`/`studio_small_05` (lamp/reflector dish)
- `monochrome_studio_02` and `monochrome_studio_04` (white, **dark ceiling, rectangle softbox**, diffuser; up to 20k)
  are ideal for crisp rectangular highlights on glass
- `studio_kontrast_04` (infinity, rectangle softbox), `cyclorama_hard_light`, `white_home_studio`, `pav_studio_03`
- `ferndale_studio_11` / `ferndale_studio_12` (dark ceiling, **tube** lights) give strip-light reflections
- Avoid the "backplates" interiors (`brown_photostudio_*`, `photo_studio_loft_hall`, `christmas_photo_studio_*`),
  because windows/furniture reflect in the glass.
Download: `https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/4k/<id>_4k.exr` (4k is enough at 0.2 strength; also
fetchable via the API's `/files/<id>`).

### 3.4 Making glass not look CG (checklist)
1. **Correct thickness and IOR.** A real 1 mm wall plus a ~2 mm-thick neck bore. Thin "single-surface" glass is the
   biggest giveaway. IOR 1.47–1.49, not 1.5+, and no visible dispersion.
2. **Few, large, soft, deliberate highlights** (2 strips + top), aligned vertically. No HDRI clutter.
3. **Dark edge lines** from flags, plus the dark stopper and liquid meniscus giving internal contrast.
4. **Micro-imperfection, very subtle:** roughness 0.0–0.03 noise; 1–2 faint fingerprint smudges (roughness +0.05,
   tiny mask) away from the hero highlight; 0.3–0.5 % non-circular scale noise; a heel ring; *no* scratches/dust that
   would read as "dirty pharma". Imperfections only appear where highlights cross them, which is exactly where the eye
   reads realism.
5. **Label:** paper fibre bump, matte vs glossier ink, a tiny edge lift (0.1–0.2 mm) at the seam, slightly softened
   print edges (no vector-perfect aliasing: 1 px blur at 4k texture), a label 0.1 mm proud of the glass.
6. **Aluminium:** anisotropic brushed lacquer, crimp wrinkles, a faint embossed texture. **Button:** matte, not glossy.
7. **Liquid:** meniscus, the liquid line visible through the label window, and IOR 1.333 so the back wall refracts
   differently above and below the fill line. That difference is a huge realism cue.
8. **Camera:** 85–100 mm-equivalent lens, low angle (slightly below the shoulder line, as in pharma packshots),
   physical DOF ≈ f/8–f/11 equivalent at this scale (sweep soft, both vials sharp), motion blur at a 180° shutter
   during moves, and slow eased moves (the vials rotate 10–25° over 3 s, not spins).
9. **Tone mapping:** **Khronos PBR Neutral** (Blender ≥ 4.2 view transform; three.js `NeutralToneMapping`) is designed
   for e-commerce colour fidelity: 1:1 base colour up to a threshold, then highlight compression. That keeps the label
   blue on-brand. AgX (Blender default) gives a filmic roll-off but desaturates brights. ACES shifts hues and
   over-contrasts, so avoid it for brand colours. Plan: Neutral for the plates, grade lightly in 2D.
10. **Post:** grain on everything (shared with the type), bloom barely there, no chromatic aberration filter.

---

## 4. References found

Standards and data
- ISO 8362-1:2018 sample (Table 1 vial dimensions): https://cdn.standards.iteh.ai/samples/74398/343407bc7b564f6184bfa0a9decede14/ISO-8362-1-2018.pdf
- ISO 8362-3:2001 sample (aluminium caps Table 1): https://cdn.standards.iteh.ai/samples/33804/c6c002f705db4ae3981ac53db5b4b71a/ISO-8362-3-2001.pdf
- SCHOTT/Datwyler OmniFlex stoppers (2R → 13 mm, 6R/10R/20R → 20 mm; bromobutyl, fluoropolymer-coated): https://www.schott.com/shop/en/omniflex-serum-stoppers/c/serum-stoppers-datwyler
- West Flip-Off seals (SCHOTT shop; matte PP button, clear-lacquered aluminium shell): https://www.schott.com/shop/en/seals-west/c/seals-west
- Medisca 13 mm flip-off seal spec: https://files.medisca.com/NDCSpecs/MUS/6773/Downloads/6773%20Medisca%20Spec%20Sheet.pdf
- Vial label sizing context: https://www.onlinelabels.com/articles/peptide-label-guide

Product / pharma visual references
- Lilly Zepbound single-dose vials sold self-pay via LillyDirect, a real-world precedent for "vial + monthly price"
  messaging: https://investor.lilly.com/news-releases/news-release-details/lilly-offer-all-approved-doses-zepbound-tirzepatide-single-dose , https://cbsnews.com/news/zepbound-price-cut-single-use-vials-eli-lilly
- Pharma vial product-viz project (300+ renders, transparent BG + composited shadow layers): https://contra.com/p/BPAQsvsm-product-visualization-pharmaceutical-injectsvials
- ISO 8362-1 vial model set (split into glass body / rubber closure / aluminium cap / label / liquid meshes): https://cgtrader.com/3d-models/science/medical/vials-tubular-glas-industry-standards-din-iso-8362-1-in-11-sizes
- Blender serum-bottle product viz (glass, liquid absorption, imperfections): https://blenderartists.org/t/terrea-aloe-vera-hydrating-serum-blender-product-visualization/1647823
- Client's own vial image: `glp1-glass/images/vial_semaglutide_v2.png` (proportions → 10R / 20 mm seal)

Glass photography technique
- PetaPixel, clean glassware with two strip boxes on black: https://petapixel.com/2021/10/29/how-to-shoot-clean-glassware-with-speedlights-on-a-black-background
- PetaPixel strip-box / bright vs dark field: https://petapixel.com/tag/stripbox/
- Amateur Photographer, bottles and glass (black strips for edges, f/11): https://amateurphotographer.com/technique/how-to-photograph-bottles-and-glass-products
- Fstoppers, wine bottle (black card cut-out, rim width via softbox distance): https://fstoppers.com/product/how-create-stunning-wine-bottle-photos-step-step-techniques-687084
- Squareshot, reflective products (flags/gobos): https://www.squareshot.com/post/reflective-surface-product-photography

three.js glass
- MeshPhysicalMaterial docs: https://threejs.org/docs/pages/MeshPhysicalMaterial.html
- Codrops, transparent glass and plastic in three.js (transmission/thickness/roughness/envMap/normalMap tips): https://tympanus.net/codrops/2021/10/27/creating-the-effect-of-transparent-glass-and-plastic-in-three-js/
- Codrops, glass torus + MeshTransmissionMaterial (2025): https://tympanus.net/codrops/2025/03/13/warping-3d-text-inside-a-glass-torus/
- Codrops, liquid glass grid, WebGPU/TSL, manual per-channel dispersion (2026): https://tympanus.net/codrops/2026/09/08/building-an-infinite-liquid-glass-grid-with-three-js-webgpu-and-tsl/
- MeshTransmissionMaterial thread (vanilla sandbox): https://discourse.threejs.org/t/meshtransmissionmaterial-more-realistic-glas-epoxy-gelatin/46522
- Vanilla port, @pmndrs/vanilla: https://socket.dev/npm/package/@pmndrs/vanilla
- Transmission back-side/double-side issues: https://discourse.threejs.org/t/transmission-and-reflection-combine-front-and-back-reflection-for-doublesided-not-with-forcesinglepass/49265 , https://discourse.threejs.org/t/transmission-rendering-changed-with-version-r150/58866
- three.js transparency manual: https://threejs.org/manual/en/transparency

Path tracing / denoising
- three-gpu-pathtracer (WebGPU-only now): https://github.com/gkjohnson/three-gpu-pathtracer , https://npmjs.com/package/three-gpu-pathtracer
- oidn-web (WebGPU-only): https://relatedrepos.com/gh/pissang/oidn-web ; Codrops on oidn-webgpu: https://tympanus.net/codrops/discover/oidn-webgpu/
- Intel OIDN: https://github.com/RenderKit/oidn
- Blender as a Python module (pip bpy): https://docs.blender.org/api/4.0/info_advanced_blender_as_bpy.html
- Blender 3.4 release notes, path guiding (CPU-only, not a caustic solver): https://wiki.blender.org/release_notes/3.4/cycles/
- Blender Light Paths manual: https://docs.blender.org/manual/ka/4.5/render/cycles/render_settings/light_paths.html
- Blender Sampling manual (adaptive threshold, OIDN prefilter, animated seed): https://docs.blender.org/manual/en/4.5/render/cycles/render_settings/sampling.html
- Blender 5.3 (Principled dispersion, anisotropic glass roughness, Vulkan default on Linux): https://digitalproduction.com/2026/11/11/blender-5-3-splat-happens-and-everything-else-gets-better/ , https://80.lv/articles/principled-bsdf-in-blender-s-cycles-now-supports-dispersion
- Blender 5.2 Thin Wall: https://80.lv/articles/blender-5-2-lts-s-new-thin-wall-feature-explained
- Khronos PBR Neutral in Blender 4.2: https://projects.blender.org/blender/blender/pulls/118936 ; https://gfxspeak.com/featured/introducing-the-khronos-pbr-neutral-tone-mapper-spec
- EEVEE needs OpenGL / headless discussion: https://devtalk.blender.org/t/blender-2-8-unable-to-open-a-display-by-the-rendering-on-the-background-eevee/1436

Deterministic headless frame capture
- The project's own `glp1-glass/render.mjs` already does frame-accurate seek (`window.__render(i/FPS)` → raw RGBA →
  ffmpeg pipe). That's the right pattern, so keep it.
- Remotion + @remotion/three: `useCurrentFrame()` only, `ThreeCanvas` forces `frameloop='never'` during render; use
  `--gl=angle`/`swangle` headless: https://www.remotion.dev/docs/three-canvas , https://www.remotion.dev/docs/three-webgpu-canvas
- timecut / timesnap (virtual time, slower-than-realtime capture): https://github.com/tungs/timecut , https://github.com/tungs/timesnap
- puppeteer-capture (HeadlessExperimental.beginFrame, deterministic; Linux/Windows): https://github.com/alexey-pelykh/puppeteer-capture
- overcrank (virtual clock patching RAF/Date/performance.now): https://github.com/upspawn/overcrank
- HeyGen engineering write-up on HTML-to-video seeking: https://www.heygen.com/research/html-to-video
- Claude + Blender: ahujasid/blender-mcp https://github.com/ahujasid/blender-mcp ; che-blender-mcp (background-mode renders) https://glama.ai/mcp/servers/PsychQuant/che-blender-mcp

---

## 5. Build order (suggested)
1. Fix the Chromium path in `render.mjs`. Write `timeline.json` (camera + two vial transforms per frame).
2. Build the label art pages (Semaglutide, Tirzepatide) → 4096 px albedo/roughness/bump PNGs.
3. `tools/blender/build_vials.py`: procedural 10R vial from the §1 numbers, seal, stopper, liquid, label; the §3.2 rig; §2.3 settings.
4. Benchmark one frame at 64/128/256 spp → choose spp, decide the 3D-beat frame budget and parallel fan-out.
5. Lookdev stills (3–4 hero frames) for client approval *before* any sequence render.
6. Render plate ranges → composite type/disclaimer/grain in Chromium per aspect → ffmpeg → mix.
