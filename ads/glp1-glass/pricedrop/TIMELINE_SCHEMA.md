# `pricedrop/timeline_<vo>.json`: schema `myfastrx.timeline/1`

Revision 2: one file per voice (`timeline_gia4.json`, `timeline_talia1.json`; `python3 pricedrop/build_timeline.py`
builds both, `--vo gia4|talia1` one). New keys: `voice`, `events` (the picture event frames of this read), `cuts`,
`plates` (the Cycles sprite jobs: `id`, `vial`, `world`, `home` [x, y, h] plate px, `rot` [yaw, tilt], `uses`
frame ranges, `seq` [{name, f0, n}], `renders` (names, shared by both voices), `params` per render {fill mm, sweep p},
`card` true for the end-card stills) and `plate_frames.<vial>[f]` = {job, frame name} or null. `vials.*[f].fill` is
now the liquid level in **mm above the base** (vial.py `--fill` > 1). The end card is a `sharedCard` element
(`endcard/endcard.html`). `sync_<vo>.json` holds the music sync points in seconds (v2_final.py `--sync` format).

One file drives the three.js animatic (`pricedrop/web`), the Blender Cycles vial plates (camera, vial transforms, light
sweeps, liquid level) and the music/SFX build (beat grid, hits, VO windows). It is **generated**: edit
`pricedrop/build_timeline.py` and run `python3 pricedrop/build_timeline.py`. Never hand-edit the JSON, because the
builder checks fits (end card, benefits, crop windows inside the plate) and keeps the baked arrays consistent.

## Conventions

- **Time is frames.** `fps` 30, `frames` 540 (18.0 s). Frame `f` is shown at `t = f / 30`. Every per-frame array has
  exactly `frames` entries. Sub-frame values (motion blur) are linear between frame `f` and `f + 1`, **except across a
  cut**: a frame that starts a `segments[]` entry, or where `plate.camera.shift_px` jumps more than 900 px. Never blend
  across those.
- **Beat grid.** 120 BPM: `music.frames_per_beat` 15, `frames_per_bar` 60, 9 bars, the downbeat of the drop on f0.
  "bar.beat" labels are 1-based (`"3.2"` = f135). 8th notes fall on 7.5-frame steps and are rounded to the frame.
- **Plate space.** All 3D is rendered once on a 1080 x 1920 plate. 4:5 and 1:1 are vertical crop windows of it
  (`formats.<r>.window_y0[f]`, px from the plate top). A crop window is the same as a lens shift in Blender
  (`shift_y`), so one Cycles render serves all three formats. Horizontal positions are therefore shared by all formats.
- **Units.** World space is in **cm**, +Y up, camera at the origin looking down -Z. Angles are in degrees.
- **Output px.** Type layouts are in each format's own output pixels (1080 wide).

## Top-level keys

| key | type | meaning |
|---|---|---|
| `schema`, `id`, `title`, `generated_by` | string | identification |
| `fps`, `frames`, `duration_s` | number | 30, 540, 18.0 |
| `music` | object | `bpm`, `frames_per_beat`, `beats_per_bar`, `frames_per_bar`, `bars`, `downbeat_frame`, `events[]` |
| `music.events[]` | `{f, kind, label, grid}` | arrangement cues. `kind`: `drop`, `accent`, `fill`, `bar`, `section`, `riser`, `silence`, `button`, `sting`, `bed` |
| `formats` | `{9x16, 4x5, 1x1}` | `w`, `h`, `safe` box `{x0,y0,x1,y1}` with `safe_source`, `content_box` (safe box minus the disclaimer band), `window_y0[frames]` |
| `triple_safe` | box | the 9:16 region that survives centre crops (review overlay only) |
| `plate` | object | `w`, `h`, `units`, `camera` |
| `plate.camera` | object | `position` [0,0,0], `look` "-Z", `fov_v_deg` 20 (vertical fov of the full plate, `sensor_fit` VERTICAL), `near`, `far`, `shift_px.x[frames]`, `shift_px.y[frames]` (lens shift in plate px: whips and tilts; +x moves the view right so content moves left, +y moves the view down so content moves up), `roll_deg[frames]` |
| `vial_model` | object | ISO 8362-1 10R: `height_cm` 4.5, `body_od_cm` 2.4, `crown_od_cm`, `neck_od_cm`; `origin` = geometric centre of the overall height; `labels.<id>` = `{name, line2, line3, accent, cap}` (no dose, no maker, no MyFastRx mark) |
| `vials.<sema\|tirz>[frames]` | `{pos, rot_deg, visible, fill, screen}` | **baked per frame.** `pos` [x,y,z] cm of the vial origin. `rot_deg` [tilt X, yaw Y, roll Z], applied yaw first, then roll, then tilt (three.js Euler order `XZY`; in Blender use `YZX`). `visible` bool. `fill` = liquid height as a fraction of the inner body (0-1). `screen` = [x, y, h] plate px (centre and on-screen height, the authoring intent; type anchors to it) |
| `vial_keys` | object | the authoring keys (plate px) that were baked; for reading, not for consumers |
| `cuts[]` | frames | frames that start a new picture (including type-only hard cuts like f38); sub-frame motion blur never reaches across them |
| `worlds.<light\|dark\|end>` | object | `bg_top`, `bg_bot`, optional `bg_split` (flat until this fraction), `ink`, `accent`, `accent_small`, `fine` colours, `rig` (`bright-field` / `dark-field`) |
| `segments[]` | `{f0, f1, world}` | which world each frame range is in; a segment start is a hard cut |
| `light_sweeps[]` | `{id, f0, f1, targets[], from_x, to_x, note}` | one soft strip light travelling across the target vial(s), smoothstep, intensity `sin(pi p)` |
| `colors` | object | the brand palette (hex) |
| `shots[]` | `{id, name, f0, f1, world, picture, refs[], grid}` | the storyboard |
| `vo[]` | `{id, text, f0, f1, words{word: f}, status}` | VO lines. `status: scratch-estimate` until replaced by measured windows from the recorded read |
| `type` | object | `family`, `cap_height_em` 0.71, `scale` (phone conversion), `elements[]` |
| `sfx[]` | `{id, f, f_end?, sync, kind, gain_db, meaning, grid}` | every sound cue. `sync`: `transient` (sound starts at f), `peak` (loudest point at f), `end` (sound ends at f, e.g. risers), `start`. `kind`: impact, pop, tick, glass, whoosh, swipe, fall, riser, shimmer, liquid, sting. `meaning` says what the sound is and why (adkit / soundexpert method) |
| `board[]` | `{f, grid, caption}` | contact-sheet frames |
| `qa` | object | thresholds and the banned-copy list used by `pricedrop/qa.py` |

## `type.elements[]`

Common fields: `id`, `kind`, `role` (`headline`, `price`, `benefit`, `endcard`, `fine`), `f_in` (first frame drawn),
`f_land` (arrival finished), `f_out` (exit starts, `null` = never), `f_gone` (first frame not drawn), `anim_in`,
`anim_out`, `layout.<format>`.

| kind | fields | animation |
|---|---|---|
| `glp` | `text` "GLP-", `anchor` "vial:sema:left", `gap_px`, layout `{px, baseline}` | laid out against the settled vial (its right edge `gap_px` left of the vial), then scaled with the vial about the vial centre, so "GLP-" + vial arrive as one word from oversize. Anchor frozen at f34 when the vial is pulled out |
| `word` | `text`, `weight`, layout `{px, baseline, x, align}` | `oversize` (1.35x to 1, out-cubic) or `gravity` (falls from above the frame with t², stretches 10 %, squashes 14 % on landing and recovers over 8 frames). `anim_out: fall` = accelerates down, lines one frame apart, bottom first |
| `priceBlock` | `vial`, `eyebrow`, `name`, `starting`, `amount`, `unit`, `qualifier`; layout `{x0, x1, cy, N, name_px, eyebrow_px, starting_px, qual_px}` | one group: "Starting at", the price and "Select multi-month plans" can never be drawn apart. `N` = numeral size; "$" is 0.5N Bold superior (cap-aligned), "/mo" 0.36N Bold accent on the baseline |
| `benefit` | `big`, `small`, `act` (`lock`, `strike`, `slide`); layout `{top, bottom, icon, big_px, small_px, x}` | `lock`: arrives from oversize while both vials' `fill` moves; `strike`: small line lands, a strike draws over 4 frames, the big "No" stamps from 1.7x on the beat, the strike clears; `slide`: slides in from the right (out-quint), small line 3 frames later. `anim_out: up` |
| `endcard` | `copy` (brief order), `stagger` (frame each part arrives; `logo` [start, land]; `pulse` [start, end]), `logo` source, layout per format: `size`, `y` (block tops), `logo` (content and image rects), `cols` (vial x, text x0/x1), `vial_cy`, `box` | parts arrive from slight oversize in 7-8 frames; checks slide 40 px and draw; logo from 2.4x on f414-420 |
| `disclaimer` | `text` (exact), layout `{lines[], px, lh, weight, x, align, y_top, y_bottom}` | none: static on every frame, outside the camera transform |

## Consumers

- **three.js animatic** (`pricedrop/web/scene3d.mjs`, `type2d.mjs`, `film.mjs`): reads everything; `render.mjs` is the
  harness.
- **Blender** (planned `tools/blender/build_vials.py`): camera = `plate.camera` (Sensor Fit Vertical, fov 20°,
  `shift_y = (window_y0 + shift_px.y) / plate.h` and `shift_x = shift_px.x / plate.h` as Blender shift is relative to
  the larger dimension), one keyframe per frame from `vials.*` with LINEAR interpolation (so Cycles motion blur samples
  the same sub-frame path as the previz), visibility from `visible`, liquid from `fill`, light sweeps from
  `light_sweeps`, the backdrop colours from `worlds` + `segments`. Render the full 1080x1920 plate once; crop for
  4:5 / 1:1 with `window_y0`.
- **Music/SFX** (`research/03`): bar/beat grid from `music`, arrangement from `music.events`, SFX from `sfx[]` (place
  each sound at `f / fps` adjusted by its `sync` point), VO ducking from `vo[]` (replace the scratch windows with the
  measured stem first).
