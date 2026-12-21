# Vial lookdev: Video 2 "GLP-1 Prices Just Dropped" (Dec 20, 2026)

Photoreal 3D vials for the premium ad, built entirely in code and rendered in **Blender 5.3.1 Cycles (CPU + OIDN)**,
as planned in `../research/02_3d_vials.md`. This is the lookdev only: no animation has been rendered yet.

Previews (540×960 JPG): `previews/vial_lookdev/`. Contact sheet: `previews/vial_lookdev/contact_sheet.jpg`.
Turntable (540×960, 48 frames, 360°, 24 fps): `previews/vial_lookdev/turntable.mp4`. It reads cleanly all the way round: the side
panels, the label's cut ends and the back window (glued label side with faint mirrored show-through) all hold up in motion.
Note: it was rendered before the liquid tint was added.

**End-card cut-outs** (orchestrator request): `previews/vial_lookdev/alpha/vial_sema_alpha.png`,
`vial_tirz_alpha.png` (1125×1800, 16-bit RGBA, straight alpha, vial ≈1270 px tall, front view, camera 9° up, vial turned 8°,
light set, 128 spp) and `shadow_sema.png` / `shadow_tirz.png` (same framing, shadow-only RGBA, cool near-black RGB,
alpha = shadow density). Composite order on the card: card → shadow (alpha-over) → vial. The glass refracts the
pale light-set sweep, so it sits naturally on #F7F7F7 → #E6EDF7. Regenerate:
`vial.py --shot sema_alpha --transparent vial --samples 128` and `--transparent shadow --samples 64`. Full 16-bit PNGs stay out of git
(`tools/blender/out/`, regenerate with the commands below).

## Self-review fixes made during lookdev

| Found | Fix |
|---|---|
| ℞ glyph read as "Px" (client) | Plain "Rx only" in Geist |
| Dispersion: yellow cast + colour noise in the glass | Dispersion off (invisible in real borosilicate anyway) |
| Wall-glow light sat in front of the vial and cut a lit wedge across the label | Moved behind the vial |
| Glass edges grey, not defined | Black flags moved behind-side, just outside frame |
| Sawtooth edge in the neck at 1:1 | Stopper plug was intersecting the glass bore; now 0.03 mm inside, same segment count |
| Crimp wrinkles aliasing through the glass | Removed the high-frequency fold term |
| Stopper too dark through the glass | Lighter bromobutyl grey |
| Navy set: label read grey | Light-linked fill (label/cap only) raised; navy sweep unaffected |
| Light set: visible floor/cove seam on the wide pair shot | Uniform sweep roughness, bigger cove radius |

## How to reproduce

```bash
python3 -m venv bl && bl/bin/pip install bpy==5.3.1           # Blender 5.3.1 as a Python module (Python 3.13 wheel, bundles OIDN 2.5 + Embree)
tools/blender/fetch_assets.sh                                   # Poly Haven CC0 HDRI -> tools/blender/cache/ (not in git)
python3 tools/blender/label_art.py                              # label textures -> tools/blender/cache/
bl/bin/python tools/blender/vial.py --shot sema_light --samples 128            # one 1080x1920 still -> tools/blender/out/
bl/bin/python tools/blender/vial.py --list                                      # all shots
bl/bin/python tools/blender/vial.py --shot turntable --samples 32 --scale 0.5 --frames 48
python3 tools/blender/contact_sheet.py OUT_DIR shot:caption ...
```

Installed with the **pip wheel `bpy==5.3.1`** (it works with this container's Python 3.13.18); the official tarball was not
needed. `CUEW initialization failed` on start-up is harmless (no CUDA in this container).

## What is built (`tools/blender/vial.py`)

All geometry is revolved from 2D profiles in millimetres (scene in metres, so f-stops and DOF are physical).

| Part | Spec | Notes |
|---|---|---|
| Glass | ISO 8362-1 **10R**: OD 24.0, wall 1.0, neck OD 16.5, bore 12.6, crown OD 20.0, height 45.0, heel R2, push-up bottom 0.45 | Closed solid shell (outer + inner surface), S-shaped shoulder from two tangent arcs, R0.8 crown edges, thick (~2 mm) neck wall. 256 segments. |
| Stopper | Grey bromobutyl serum stopper, plug Ø12.54 × 8.4 mm (sits 0.03 mm inside the bore so faceted surfaces never intersect) with centre dimple, flange Ø19.8 | Visible through the neck below the seal (the dark plug that makes the neck read as glass). |
| Seal | ISO 8362-3 **20 mm** crimp: 0.2 mm aluminium, skirt Ø20.8, crimp rolled under the crown with 20 soft wrinkles | Clear-lacquered alu: metallic, roughness ~0.34, anisotropic around the axis, faint embossed texture + lacquer coat. |
| Flip-off button | Ø20.9 × 2.9 mm matte polypropylene, R0.5 edge, faint moulding ring, tear-off notch on the rim | Roughness 0.48, low SSS. A glossy cap is a classic CG tell. |
| Liquid | Clear aqueous, IOR 1.336, fill line at 26.3 mm (just above the label), **meniscus** rising 0.9 mm at the wall | Overlaps the inner glass by 0.03 mm (standard Cycles glass/liquid interface). Visible fill ≈ 9.5 mL; "appearance may vary". |
| Label | 62 × 20.5 mm paper, 0.085 mm thick, wraps ~293°, ~13 mm clear window at the back | Free ends lift 0.16 mm off the glass; printed side, glued side (white with faint print show-through, seen through the back window), sharp rims. |

Imperfections (all deliberately faint): glass micro-roughness noise (0–0.012), one fingerprint smudge (concentric ridges,
roughness +0.075 max) on the upper left-back body where only a passing highlight reveals it, vertical tube-drawing
waviness in the glass normal, slight tonal noise on the sweep, paper fibre bump on the label, ink glossier than paper.
No dust or scratches (it would read as "dirty pharma").

### Label (`tools/blender/label_art.py`)

Generated with PIL at 3× supersampling, downsampled to **6200 × 2050 px (100 px/mm)** and softened by ~1 px so print
edges aren't vector-perfect. Fonts: Geist (the ad's own) + DM Sans. One shared design; only the drug name and the accent
colour change.

- Front: "Compounded" / **Semaglutide** or **Tirzepatide** (exact spelling, reads "Compounded Semaglutide"), accent rule,
  "For subcutaneous injection", **"Rx only"** (accent "Rx").
- Sides: blank Lot / Exp fields; "Keep out of reach of children." "Use only as directed."
- Top accent band + navy hairline, bottom accent band. White stock (#FAFAF8).
- **Not on the label:** dose, concentration, manufacturer, MyFastRx name/logo, any real manufacturer's trade dress.
- Fix (client, Dec 20): the first version used the ℞ glyph (U+211E); at label size it read as "Px". It is now plain
  "Rx" text in Geist Bold.

### Cap / accent colours (proposal)

| Drug | Cap + label accent | Why |
|---|---|---|
| Semaglutide | Brand **teal #14A3B8** | Matches the approved reference vial (`images/vial_semaglutide_v2.png`, teal flip-off) and the ad's teal. |
| Tirzepatide | Brand **blue #0071FE** | The logo blue; clearly distinct from teal at a glance, still on-brand. |

Both are real flip-off colours (blue and teal/aqua are stock West/Datwyler button colours) and neither copies a brand
product. Text is brand navy #001D45 on both.

## Light and shading

- **Bright field** (`rig_light`): pale cool sweep (#E8EBF0, matte wall, softer floor), two tall strip lights behind-side
  (vertical pharma highlights), top softbox, big front-left fill, a light-linked fill on label/cap only, a small glow on
  the wall behind the vial, and **two black flags** just outside frame (camera-invisible) that draw the dark glass edges.
  Poly Haven `monochrome_studio_02` HDRI (CC0, dark ceiling + rectangular softboxes) at 0.12 for richness only.
- **Dark field / brand navy** (`rig_navy`): navy sweep (#051A3C) with a glossy floor reflection, strips *behind* the vial
  for bright edge lines, a cool wall glow for depth, restrained general fill, a light-linked fill so the white label
  stays clean white without lifting the navy.
- Glass: IOR 1.471 (Type I borosilicate), roughness ≈0, faint green-blue volume absorption (only visible on long paths:
  edges and the thick neck). **Dispersion off**: at Abbe 65 it is invisible in a real photo, and in Cycles it only added
  colour noise and a yellow cast at practical sample counts.
- Camera: 100 mm lens, vertical 36 mm sensor fit, 2–3° above label height (pharma packshot angle), f/22 physical (the
  whole vial sharp, sweep soft); macro at f/11 focused on the neck.
- Colour: **Khronos PBR Neutral** view transform (keeps brand blues accurate), exposure +0.25 on the light set.
  Film grain is left for the Chromium composite so 3D and type share one grain.
- Cycles: adaptive sampling (threshold 0.01, min 32), OIDN with albedo+normal and the accurate prefilter, 24 bounces
  (transmission 24, glossy 8, diffuse 3), refractive caustics on, filter glossy 0.4, indirect clamp 6, path guiding on,
  fixed seed 7, 16-bit PNG.

## Iteration 3: matched to the client's approved references (Dec 21)

The client rejected our earlier look and supplied the approved references: `assets/vial/client/vial_{sema,tirz}.png`
(707×1456, transparent). The shared model now matches them. Comparisons: `previews/vial_client_match/*_ref_vs_render.jpg`
(reference left, render right; shots `sema_match` / `tirz_match`, `--transparent vial`, 64 spp, camera 3° up).

- **Measured, not eyeballed** (`tools/blender/measure_rows.py`, 697 px body = 24 mm):
  - First pass (superseded by 3b below): parametric radii plus a 1.035 XY scale.
- **Materials:**
  - Cap: white matte (#ECECEE).
  - Crimp: darker satin aluminium.
  - Liquid: clear and colourless, fill line at 30.2 mm (just above the label).
  - Stopper plug: shortened so the neck reads clear, as in the reference.
- **Label** (`label_art.py`): full wrap, 7.2–29.0 mm.
  - Bands: 1.9 mm top band, 0.85 mm bottom band. Semaglutide blue ≈ #0260A8, Tirzepatide teal ≈ #017C78 (reference
    mid-band colours, lifted by the reference's paper brightness). Paper #F0F0EE.
  - Text, centred and nothing else:
    - the name in DM Sans Bold, condensed 0.84 and slightly emboldened, sized so it wraps to the reference's projected 20.1 mm width;
    - "GLP-1" in tracked DM Sans SemiBold;
    - the Rx symbol, built as an R with a subscript x (reads as "Rx").
- **Camera fix that affects every caller:** `frame_cam()` now focuses on the label face (`focus_y_mm=-11`) instead of the
  vial axis, so print is sharp at any f-stop.
- **Meniscus kicker:** off on the light set (the reference's liquid line is quiet), kept on navy.
- **Earlier label rules superseded by the client's reference:** "Compounded", "For subcutaneous injection" and the
  teal/blue caps are gone. Still true: no dose, no maker, no MyFastRx mark.

### Iteration 3b (orchestrator review): silhouette-exact

- **Outer glass profile = the reference's silhouette.** `tools/blender/ref_profile.py` reads the alpha of
  `vial_sema.png`, takes the half-width per row from summed alpha (sub-pixel accurate), smooths it over 7 rows and scales
  it so the bare-glass body is 24.0 mm. It writes `ref_profile.json`, which `vial.py` revolves. Only the heel (R2) and the
  crown hidden under the crimp stay parametric. Cap/crimp radii, crimp and cap heights, label edges and the fill line
  all come from the same measurement. `VIAL_XY_SCALE` is back to 1.0.
- **Validation by silhouette overlay**, not row statistics: `match_compare.py` writes `*_diff.png` (red = reference
  only, blue = render only) and the XOR area as a % of the reference silhouette, broken down by region. The old vial
  scored 2.31% (too-full shoulder, short heel). The new one scores **1.01%** (cap 0.21, crimp 0.10, neck+shoulder 0.18,
  body/label 0.13, heel 0.39).
- **Match shots use a 200 mm lens:** the reference is a long-lens shot, and 100 mm at close range stretched the top
  and bottom ellipses.
- **Bands:** the reference really does have a thick top band (57 px ≈ 1.97 mm) and a thin bottom band (23 px ≈ 0.80
  mm), sampled at three columns in both PNGs. The label reproduces both.
- **Light set relit for the reference:**
  - a narrow frontal key, so the label falls off cylindrically (greyer edges);
  - the wide wrap fills reduced;
  - two narrow front strips for crisp vertical glass streaks;
  - paper #E8E8E6.
- **Cap:** subsurface removed (its red-weighted radius drew a rim line under the lip).

### Iteration 3c (orchestrator review): tone match, shape locked

Light set retuned against the reference with a numeric check: `match_compare.py` now also prints the mean RGB of 11
matched regions (cap, crimp upper/lower, neck glass, shoulder edge, body edge, label centre and both label edges, clear
body below the label, base). Changes:
- **Sweep as a refraction source:**
  - In sprite/transparent use the camera never sees it; a sweep-only light (`bg_wall`) sets what the glass refracts.
  - Diffuse rays see it at 20 % (`bounce`), so the label gets little bounce and falls off cylindrically
    (edge/centre ≈ the reference's 0.64).
  - Black flags at ±45 mm keep the dark refracted edges.
- **Label:** a narrow frontal key linked to the label and cap only; cool paper #E6E6EB.
- **Crimp:** an overhead grey reflector card (reflection-only, 22 cm up) gives the reference's lighter upper and darker
  lower crimp. Its albedo is darker, and it no longer catches a hot stripe from the key.
- **Glass:** rim strips and streak lights are linked to glass/liquid only and hidden from transmission rays. The streaks
  are 3.5 cm wide: 1 cm strips were mirrored by the concave back wall as thin "ticks" inside the liquid and neck,
  confirmed by hiding objects one at a time.
- **Base:** 1.8 mm thick bottom with a 0.6 mm push-up (the reference's refraction rings). Glass and liquid cast no shadow
  rays (`GLASS_SHADOW`): Cycles' opaque glass shadow was refracting through the thick base as a dark disc.
- **Neck:** grey plug 5 mm deep, visible through the neck as in the reference.
- **Cap:** white #DEDEE1.

Result at 64 spp, full res (both drugs; `previews/vial_client_match/region_check_64spp.txt`): all 11 regions within 11
levels of the reference, 8 within 8 (label centre 2, edges 1–3, neck 3, crimp 2/9, body below 8, base 11, body edge 11),
silhouette unchanged (0.93%). Values live in `LIGHT_CFG` and can be overridden
for tests with `VIAL_LIGHT='{"key": 24}'`.

### Iteration 3d (orchestrator review): matte label, silver crimp, quiet shoulder

- **Label:** fully matte (specular 0, roughness 1, no coat). The earlier ink/paper roughness split put a soft vertical
  sheen down the label centre that greyed out the middle of the name. Ink is now uniform across the word: left/centre/right
  spread 4 levels (reference 5).
  - Our top band varies 10 levels from centre to ¼ width (Lambert falloff on the cylinder).
  - Note: the reference's top band is not uniform either; it varies 68 levels from centre to ¼, with a glossy sheen at ¼.
- **Crimp:** brighter aluminium (#D4D6D9) and the overhead reflector at 1.05. It reads silver like the reference; its
  mean is ~20 levels brighter at the centre in exchange for the visual match.
  - Remaining: a darker band just under the cap's overhang (the cap blocks the reflector there).
- **Above the label:** the fill line moves to 0.3 mm above the label top. The liquid surface no longer forms a hard
  shelf, the glass up to the shoulder reads clear, and the meniscus is a thin line at the label edge.
- **Cap:** a soft light from below-front, linked to the cap only, lifts its lower rim.
- Checks (`match_compare.py`) now also print the name's ink uniformity and the top band centre vs ¼.

### Iteration 4 (client: "isn't transparent"): `rig_clear`, clear glass on the real ground

On the navy Tirzepatide hero the glass read milky: the look-pass rig put a bright sweep, and on navy an emissive meniscus
kicker, in the refraction path, and the 2D ground composited behind the sprite never showed through. `rig_clear(world)`
puts **only the plate's own ground** behind the vial:
- **`backdrop()`:** an emissive card with the world's vertical gradient (`WORLD_BG`, taken from
  `pricedrop/build_timeline.py` WORLDS: light #F2F4F7→#DEE3EA, dark #0A2552→#03132E, end #F7F7F7→#E6EDF7; or
  explicit `top`/`bot` hex for the sprite's local slice of the frame gradient).
  - It is invisible to diffuse and shadow rays, so it doesn't relight the approved label.
  - Its colours are pre-inverted through the Khronos PBR Neutral view at the scene exposure (`render_settings` refreshes
    them), so the rendered ground equals the plate hex.
  - With `setup_transparent('vial')` it is hidden from the camera but still refracted, so V2 can keep compositing
    transparent sprites; or leave it camera-visible to render the plate in-scene.
- **`reflection_env()`:** a studio HDRI seen only by first-bounce glossy rays (Light Path gate: glossy and transmission
  depth 0). The crimp (metal) mirrors it and stays silver on any ground; the glass's outer surface gets a faint Fresnel
  sheen; nothing seen *through* the glass ever sees it.
- **Dark edges:** black side flags. **Highlights:** strips and streaks reflected by the glass, hidden from transmission
  rays.
- **Label, cap, crimp:** the approved setup (label/cap frontal key + cap under-light, linked).
- **Meniscus kicker:** off (`liquid_lights(..., rig='clear', ...)`).

Check (`tools/blender/clear_test.py`, mean sRGB of clear glass vs the ground beside it, same height):
- dark, above the label: glass (9,28,62), ground (6,30,68);
- light, above the label: glass (225,228,231), ground (236,239,243).

The neck shows the grey stopper, and below the label the thick base refracts the colour band; both are physical.

## Iteration 2 (orchestrator review, Dec 20): liquid, contact, caps, label

| Note | Change |
|---|---|
| "I don't see the liquid" (client) | Label lowered 1.4 mm (now 2.6–23.1 mm), so ~3 mm of liquid plus the meniscus show above it. Liquid absorption 22→40 (faint cool tint, still clear). Cameras raised: heroes/pairs 7°, alphas 9°, macro 16°, so the liquid surface reads as an ellipse. A **meniscus kicker** (`liquid_lights()`): a thin emissive strip behind the vial, placed where the near-flat liquid surface mirrors it into the lens (`d·tan(camera elevation)` above the fill line). It is invisible to the camera and diffuse rays, and its emission is gated to rays whose transmission depth is ≥ 2, so only light seen through the glass picks it up: no floor or backdrop spill. On navy it draws a bright line; on light it gives the liquid band its sheen. A light-linked lamp cannot do this: Cycles credits the path (liquid reflection → glass → lamp) to the glass, so linking to the liquid blocks it. |
| Vials float on the light sweep | 4 mm contact AO multiplied into the sweep's base colour (also carried by the ratio shadow pass). |
| Caps read as flat CG plastic | Recessed 0.2 mm centre disc + moulded ring in the profile, Voronoi stipple + noise bump, roughness 0.44–0.56 variation, light 0.12 coat, and a soft top light linked to the buttons only. |
| Label reads like a decal | Edge thickness 0.085→0.11 mm, fibre bump strength 0.18→0.3, fibre-driven roughness variation (±0.07). |
| (self-review) A hard-edged dark rectangle in the liquid on the first alpha | The alpha camera was swung 22° off the rig axis, which brought a black flag into the refraction. The alpha camera now stays on axis and the vial turns 8° instead. |

Timing impact (measured, 1080×1920, 128 spp, uncontended): **+40–50 % per frame**, mostly from the 16-sample contact AO
in the sweep shader plus the longer light paths through the now-visible liquid. Single vial 760–796 s (was 540), pair
773–812 s, macro 1231 s (was 960). The end-card cut-outs (1125×1800) take 355–358 s; the ratio shadow passes 684–688 s.
Planning number for motion: **~13 min/frame at 128 spp, ~6.5 min at 64 spp** for one 4-vCPU session. If that is too
slow for the fan-out, the cheaper equivalent is a baked contact-shadow texture instead of live AO (to be tested in the
motion test).

Still open after self-review:
- The cut-outs' cast shadows have long diagonal streaks from the strip lights: physically right, a bit busy on a flat card.
- Navy pair: the floor goes greyish toward the bottom of frame (the front fill reaching the floor). It is below the vials,
  where type would sit, so it is harmless there, but it could be darker.
- The macro is focused on the neck; at f/11 the cap's top moulding falls slightly soft at 100 %.
- The turntable mp4 predates iteration 2 (no liquid tint or kicker yet).

## Entry points (for the animatic / sprite sessions)

`tools/blender/vial.py` (run with the bpy 5.3.1 Python: `bl/bin/python tools/blender/vial.py ...`):

| Flag | Meaning |
|---|---|
| `--shot NAME` | `sema_light`, `tirz_light`, `sema_navy`, `tirz_navy`, `pair_light`, `pair_navy`, `macro_light`, `macro_navy`, `sema_alpha`, `tirz_alpha`, `turntable` (`--list` prints them). Shots live in the `SHOTS` dict: vials `[(drug, (x_mm, y_mm), rot_deg)]`, `rig`, camera kwargs, optional `res`. |
| `--samples N` | Cycles samples (adaptive, threshold `--threshold`, default 0.01). 128 for hero stills; 64 holds on stills; motion test pending. |
| `--scale F` | resolution percentage (1.0 = 1080×1920, or the shot's `res`). |
| `--fill F` | liquid level: `0..1` = fraction of the cylindrical inner body (0 = empty, 1 ≈ top of the body), `>1` = fill line in mm above the base. Default 26.3 mm (just above the label so the line reads). For the "any dose" beat, 0.30 / 0.48 / 0.62 work directly. |
| `--rig light\|navy` | override the shot's set: `light` = bright field (pale sweep, black flags, strips behind-side), `navy` = dark field (brand-navy sweep, glossy floor, strips behind). |
| `--transparent vial\|shadow\|both` | RGBA, straight alpha, 16-bit PNG. `vial`: sweep hidden from the camera but still refracted/reflected by the glass, so the glass is never "empty" (composite on a backdrop of similar tone). `shadow`: shadow-only RGBA by ratio (set rendered with the vial camera-invisible ÷ without the vial, alpha = 1 − ratio). This is more robust than Cycles' shadow catcher, which also caught light linking and the cove's self-shadowing and turned glass into a black blob. It renders twice, so it costs about 2× a normal frame. `both`: vial + Cycles-caught shadow in one image (quick look only). |
| `--seed N` | Cycles seed (default 7, fixed, so frame ranges rendered in different sessions stitch cleanly). |
| `--frames N --frame-range a:b` | turntable / sequences: frame `f` rotates the vials `360°·f/N`; render a sub-range per session. |
| `--exposure EV`, `--tag S`, `--out DIR`, `--save-blend` | misc; timings are appended to `OUT/timings.jsonl`. |

In Python: `build_vial(drug, loc=(x,y,z) metres, rot_deg, name, fill)` returns `(root_empty, parts)`; `rig_light()` /
`rig_navy()` build the set; `frame_cam(target_z_mm, frame_h_mm, elev_deg, azim_deg, lens, fstop, target_xy, focus_y_mm)`
places the camera; `render_settings(samples, scale, exposure, threshold)`; `setup_transparent(mode, roots)`.
Units: metres (built from mm × 0.001), Z up, vial base at z=0, label front faces −Y, camera on −Y looking +Y.
Drugs: `semaglutide` (teal #14A3B8 cap/accent), `tirzepatide` (blue #0071FE); caps are locked.
Before the first run: `tools/blender/fetch_assets.sh` and `python3 tools/blender/label_art.py` (write to `tools/blender/cache/`).

## Timings (4 vCPU Xeon @ 2.1 GHz, 1080×1920, one vial, OIDN)

Measured with `vial.py` on `sema_light` (single vial, light set), adaptive threshold 0.01, OIDN accurate prefilter:

| Samples | Time / frame | Mean abs. diff vs 256 spp (8-bit) | Verdict |
|---|---|---|---|
| 64 | **267 s** (4.4 min) | 0.45 / 255 | Indistinguishable from 256 at full size on a still. Faint denoiser smoothing in the neck refractions only at 200 %. |
| 128 | **540 s** (9.0 min) | 0.38 / 255 | Used for the hero stills. |
| 256 | **1084 s** (18 min) | (reference) | No visible gain over 128. |
| 128, bounces 12 instead of 24 | 513 s (−5 %) | 0.61 / 255, max 137 | **Rejected**: terminated paths darken the neck and shoulder edges. Keep 24. |

Other shots at 128 spp: pair (two vials) 578–602 s; macro (f/11, glass fills the frame) 939 s.
Turntable (540×960, 32 spp, 48 frames): 34 s/frame uncontended (avg 57 s while other renders shared the CPU). End-card cut-outs (1125×1800, 128 spp): 506–642 s; ratio shadow pass (64 spp × 2 renders): see `timings.jsonl`.

Observations:
- Cost scales **linearly** with samples: adaptive sampling hardly stops early because glass, liquid and refracted
  backdrop cover most of the frame. OIDN itself is ~2–3 s of each frame.
- My research estimate (1.5–4 min at 128–256 spp) was optimistic by ~3×; these numbers replace it.

**Estimate for N frames** (one 4-vCPU session): `N × 4.4 min` at 64 spp or `N × 9 min` at 128 spp.
- 18 s × 30 fps = 540 frames: 40 h (64 spp) / 81 h (128 spp) on one session.
- Realistic plan, 3D only in the vial beats (~9 s = 270 frames): 20 h at 64 spp → **~2.5 h wall time on 8 parallel
  sessions** (fixed seed, frame ranges stitch cleanly: `--frame-range a:b`).
- Further cuts: render the vial plate once for all three aspect ratios (central safe square), `adaptive_threshold`
  0.02, and a render border around the vials when the camera is locked.
- Recommendation: **96–128 spp for moving shots**. 64 spp holds on stills, but OIDN at low spp can "boil" across
  frames on glass; that needs a 2 s motion test before committing to 64.


## Open questions

1. ~~Cap colours~~ locked (orchestrator, Dec 20): Semaglutide teal #14A3B8, Tirzepatide blue #0071FE.
2. ~~Fill level~~ answered (orchestrator, Dec 20): keep the readable fill above the label. The client said "I don't
   see the liquid", so a faint cool tint was added, and raised cameras (6–10°) show the meniscus as an ellipse. Next step:
   a stronger meniscus highlight, checked at 540×960 on both sets.
3. ~~Side-panel copy~~ approved.
4. **Backdrop per beat**: light (bright field) and navy (dark field) both hold up. Which goes where in the animatic is
   for the timeline session; the navy set is the more "premium" read.
5. **Render budget**: approved in principle. The 2 s motion test at 64 vs 128 spp runs first and is reported before
   fanning out (pending).
6. Not done yet, on purpose: MNEE shadow caustics (the bright spot in the vial's shadow; costly, test on the motion
   test), motion blur (only matters once there is motion), the Chromium composite with grain.

