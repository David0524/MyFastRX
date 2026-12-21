# Video 2 "GLP-1 Prices Just Dropped": storyboard, type system, timeline, animatic

> **Revision 3 (Dec 20-21, client and orchestrator review). This supersedes Revision 2 where they differ.**
> - **Hook is type only**: "GLP-1" reads whole from frame 0 (the vial no longer stands in for the "1"). The Semaglutide
>   vial rises into its hero spot on the f38 cut, as the $58 column drops in.
> - **Strike**: "membership fees" lands and holds, a strike is drawn across it left to right (5 frames), then NO stamps on
>   the beat; the strike stays until the line exits.
> - **Vials**: lookdev iteration 2 (label lowered to 2.6-23.1 mm, meniscus kicker, contact AO), 128 spp, all 190 sprites
>   rendered on GitHub Actions (run r1, `pricedrop/gh_render/`). They're installed into `pricedrop/plates/`, and the
>   compositor reads each sprite's own meta. The liquid rests at 26.3 mm and swings 24.0 ↔ 29.0 mm. In S4 the pair floats
>   (4 px vertical, 3 px sway on different periods) so no frame is frozen.
> - **Price columns** follow the V1 price card (`v1ugc/overlay.html .sb`): #0058D6 700 eyebrow, small raised "$", Bold
>   navy numerals at -4.5 %, SemiBold "/mo", a thin rule, slate qualifier. The running disclaimer is 26 px (client
>   direction: smaller).
> - **End card**: the shared component `endcard/endcard.html` (direction A, default iteration-2 card vials, identical to
>   V1), cut on the 14.0 s downbeat, build-in rendered at quarter-frame steps through the CTA press (2.0-2.42 s), then a
>   slow 2 % push anchored at the disclaimer's bottom edge. Complete from +1.0 s; hold 3.5 s.
> - **QA floors (client direction 2026-12-20)**: disclaimer ≥ 22 / 21 / 21 px, qualifiers ≥ 30 px, tracked all-caps
>   labels ≥ 24 px. **Documented end-card exceptions**: 9:16 disclaimer bottom ≤ 1336 (client); 4:5 box x 72-1008,
>   y 70-1290 and 1:1 box x 72-1008, y 44-1040 (orchestrator: 4:5 and 1:1 serve Feed placements, which have no UI overlay;
>   V1 ships with the same bounds). QA fails any vial sprite under 128 spp or not from `vial.py`, and any WIP stand-in.
> - **Covers**: `pricedrop/delivery/covers/v2_cover_{9x16,4x5,1x1}.png` (`pricedrop/cover/cover.html`, `cover.mjs`). They
>   carry the official logo (unmodified), the hook, both vials, both prices with their qualifiers, and the 26 px
>   disclaimer. Safe-box checked, and the 9:16 cover is also inside the 3:4 grid crop.
> - **Audio**: the music session's locked mixes (`audio/v2_final/{gia,talia}/v2_mix_preview.wav`) are muxed in.
> - **Final films**: `pricedrop/out/<vo>/<ratio>/animatic_<vo>_<ratio>.mp4` (not committed; regenerate with
>   `render.mjs` + `mux.sh`). Previews and QA reports are in `pricedrop/previews/`.

> **Revision 2 (Dec 20, client feedback). Where this and the sections below disagree, this wins.**
> - **Vials are Blender Cycles only** (the lookdev `tools/blender/vial.py`); the three.js vials are deleted. Each shot locks
>   the vial angle. Every vial is a transparent-film Cycles sprite (the lookdev rig's sweep is hidden from the camera but
>   still refracted by the glass), moved and scaled in 2D. Only the light sweeps (37 frames per hero) and the liquid
>   beat (40 frames per pair vial) are rendered sequences: **190 sprite renders**, shared by both voice versions
>   (`pricedrop/blender/render_plates.py`, about 40 s per hero frame and 18 s per pair frame at 64 spp).
> - **Two versions, one per voice**: `python3 pricedrop/build_timeline.py` writes `timeline_gia4.json` and
>   `timeline_talia1.json`, plus `sync_<vo>.json` for the music session. It's the same edit; the type beats follow each
>   measured read (VO offset 0). Both are **18.5 s (555 frames)**.
> - **End card**: the shared V1/V2 component `endcard/endcard.html`, hard cut on the 14.0 s downbeat, with the
>   Cycles card vials; `pricedrop/endcard_frames.mjs` renders it per build-in frame. My earlier end card (§3 S5, §4
>   end-card sizes) is retired.
> - **Sound**: no chimes, bells, tinks, shimmers or stings. The SFX are whooshes, soft impacts, paper/stamp sounds and
>   one subtle riser (QA enforces this). The music session's locked mix is muxed in.
> - **Strike** on "membership fees" stays until the line exits. **Liquid**: the lookdev label covers 4-24.5 mm and the
>   shoulder starts at 29.4 mm, so the level rests at 27 mm (just above the label) and swings 25.2 ↔ 29.2 mm in
>   opposite directions in the two vials. The camera is raised 8° so the meniscus reads, and a fine blue level line
>   tracks each meniscus (no numbers).
> - Event frames per voice (Gia / Talia): $58 lands f45 / f45 (VO "dropped" f45 / f52); whip f158 / f173; $79 lands
>   f165 / f180; tilt f263 / f278; SAME PRICE f270 / f285; NO stamp f330 / f338; DELIVERED f375 / f368; silent beat
>   f405-419; end card f420; end f554.

Premium 18.0 s Meta ad: female VO, kinetic type, two 3D glass vials, end card. No person on screen. Built in code.
This document covers the board, the typography and layout system, the shared timeline, and the animatic harness. The
vials in the animatic are three.js placeholders; the final vials are Blender Cycles plates driven by the same timeline
(`research/02_3d_vials.md`).

**Files**
- Board, timings, colour, sizes: `pricedrop/timeline.json`, generated by `pricedrop/build_timeline.py`. The schema is in
  `pricedrop/TIMELINE_SCHEMA.md`.
- Animatic: `pricedrop/web/` (three.js plate + canvas type), harness `pricedrop/render.mjs`, temp click track
  `pricedrop/clicks.py`, mux `pricedrop/mux.sh`, QA `pricedrop/qa.py`, sheets `pricedrop/contact_sheet.py`.
- Previews in the repo (small): `pricedrop/previews/animatic_<ratio>_preview.mp4`, `storyboard_9x16.jpg`,
  `formats_sheet.jpg`, `qa_<ratio>.md`. Full-resolution renders stay in `pricedrop/out/` (not committed).
- Fonts: `assets/fonts/geist-1.9/` (Geist 1.900 + its OFL text).

Run it again:
```
python3 pricedrop/build_timeline.py                          # timeline.json
node pricedrop/render.mjs --ratio all --workers 2            # ~15 min per format on 4 vCPU (SwiftShader)
for r in 9x16 4x5 1x1; do bash pricedrop/mux.sh $r; node pricedrop/render.mjs --ratio $r --determinism; python3 pricedrop/qa.py $r; done
python3 pricedrop/contact_sheet.py
node pricedrop/render.mjs --ratio 9x16 --overlay             # review copy with safe zones, beat counter, VO and SFX labels
```

---

## 1. The grid

120 BPM at 30 fps: **1 beat = 15 frames, 1 bar = 60 frames** (research/03 §3.4). The ad is exactly **9 bars = 540
frames = 18.0 s**. Frame 0 is the downbeat of the drop: there is no intro (research/03; Meta: message in the first
seconds). Every percussive hit (impacts, pops, glass tinks, the logo sting) sits on a beat or an 8th note; QA checks
this. Text moves are ~6-11 frames (motionmaxxing's measured median move is 10 frames), they land decelerating and leave
accelerating, they arrive from oversize rather than fading or growing from zero, and cuts happen inside motion.

| bar | frames | section |
|---|---|---|
| 1 | 0-59 | Hook (f0-37), $58 lands on beat 4 (f45) |
| 2 | 60-119 | Semaglutide hero, light sweep |
| 3 | 120-179 | whip (f128), $79 lands on beat 2 (f135) |
| 4 | 180-239 | Tirzepatide hero, tilt out (f210-218), benefit 1 lands on beat 4 (f225) |
| 5 | 240-299 | benefit 2 lands on beat 3 (f270) |
| 6 | 300-359 | benefit 3 lands on beat 2 (f315), riser f330-345, **silent beat f345-359** |
| 7-9 | 360-539 | end card on the bar-7 downbeat; logo f420; complete hold f420-539 (4.0 s) |

## 2. Two openings, and the pick

The first 2 s have to do four things at once with the sound off: say "GLP-1", show the product, make the price
readable by about 1-1.5 s, and read as premium rather than as the category's stock "vial on white + $XX/mo" card
(research/01 §1, "The cliché to avoid").

**Concept A, "The 1 in GLP-1" (chosen).** f0: "GLP-" slams in from oversize on the downbeat, and the Semaglutide vial
stands in as the "1" (iPhone Air: the product is a letter of the headline). PRICES (f8) and JUST (f15) stack under it,
5-7 frames per word (Apple "Don't Blink"). DROPPED falls in from above the frame with gravity (6 frames, so it streaks
through the stack in a blur instead of crawling across it) and hits the line on beat 3 (f30) with a squash and a camera
jolt: the word acts out its meaning. From f34 the whole headline keeps falling out of frame; on f38 a hard cut inside
that motion brings the price column dropping in from above while the vial, the one continuous object, is pulled out of
the "1" into the hero position. The price locks on beat 4 (f45 = 1.5 s) and reads from ~f41.

**Concept B, "Glass odometer" (not chosen).** Open on an extreme macro of the vial glass with a light sweep; the price
digits spin on reels refracted behind the glass and lock on "$58" at f30 as the camera drops down the vial; the
headline stamps one word per beat over it.

Why A:
- **Frame 0 already says "GLP-1" and shows the product.** B's macro needs ~0.5 s before the category is legible, and
  Meta counts that half-second (hook delivered with visual + sound: 1.5x; product shown more than once: 2.7x).
- **The headline acts out "dropped" with type, not with the vial.** Dropping a glass medicine vial reads as breakage or
  carelessness. Making the *word* fall keeps the energy and keeps the product dignified.
- **Pricing claims stay clean.** Reels that spin or count down to $58 suggest a former price on screen; "dropped" is
  already the former-price claim the client chose to keep, so the picture should not add a second, implied one
  (research/01 takeaway 3). In A the price simply lands, with its qualifiers attached.
- **Legibility.** Price digits refracted through glass (B) are harder to read on a phone. A puts the price on a clean
  ground at 230 px numerals.
- **Cost.** B's macro DOF shots are the most expensive Cycles frames in the spot. A's vial is small in bar 1.

## 3. Shot by shot

VO timings are scratch estimates (a 165 wpm commercial read) until the read is recorded; only the `vo` block in the
timeline moves when the real stem arrives. Sizes are for 9:16; 4:5 and 1:1 are in §5.

### S1 Hook, f0-37 (bar 1.1 to 1.3+7), light world
| frame | grid | picture | VO | sound |
|---|---|---|---|---|
| 0 | 1.1 | "GLP-" (Geist Black 260 px) + Semaglutide vial as the "1", arriving together from 1.2x, settled f8. Full strength on frame 0 (no fade: this is the thumbnail) | L1 "GLP-1 prices just dropped!" f1-40 | drop downbeat; `open_impact` (impact + sub drop) |
| 8 | 1.1+8 (8th) | PRICES (190 px) from 1.35x, settled f15 | | `tick_prices` |
| 15 | 1.2 | JUST from 1.35x | | `tick_just` |
| 24-30 | 1.2+9 to 1.3 | DROPPED falls from above the top edge (t², 6 frames, blurred through the stack), stretching 10 %; lands on beat 3, squashes 14 %, recovers over 4 frames; camera jolts 14 px + 0.5° roll for 3 frames | "dropped" ~f29 | `fall_dropped` (ends f30), `thud_dropped`, music stab |
| 34-37 | 1.3+4 | the headline keeps falling (t²), bottom line first, half a frame apart | | `whoosh_out` |
| 34-46 | | vial pulled out of the "1" to the hero spot (in-out cubic, 12 frames), continuous across the cut | | |

Why: Don't Blink's 5-7 frame words and type that animates its meaning; iPhone Air's product-as-letter; motionmaxxing's
"arrive from oversize" and "something moves on every frame". The jolt is the only camera shake in the spot.

### S2 Semaglutide $58/mo, f37-127, light world (bright-field glass: black flags define the edges)
| frame | grid | picture | VO | sound |
|---|---|---|---|---|
| 38-45 | 1.3+8 (8th) to 1.4 | hard cut inside the fall; the price column drops in from 1.18x / -260 px and locks on **beat 4 (1.5 s)**: COMPOUNDED (34 px, blue) / Semaglutide (76 px Bold) / Starting at (52 px) / **$58/mo** (230 px numerals) / Select multi-month plans (50 px). Vial 600 px tall on the left, turning slowly (-14° to +16° yaw over 2.7 s) with a 4 % push | L2 "Semaglutide starting at just $58 a month." f50-126 | `tink_sema` (glass, tuned to key), pluck accent |
| 66-102 | 2.1+6 to 2.3+12 | one soft strip light runs across the glass, under "starting at" | | `shimmer_sema` |
| 122-128 | 3.1+2 to 3.1+8 | whip pan left (lens shift accelerating to 1250 px), the cut hidden inside the motion blur at f128 | | `whip_1` peak on the cut, drum fill f105-120 |

Why: one light sweep per vial is the "premium" signature (research/01 #5); the qualifier is part of the price element,
never later (research/01 #4); ramp-and-hold: a hard arrival, then near-stillness while the VO reads the price.

### S3 Tirzepatide $79/mo, f128-217, dark world (navy dark-field: strip lights draw white edges)
| frame | grid | picture | VO | sound |
|---|---|---|---|---|
| 128-135 | 3.1+8 to 3.2 | the navy world whips in from the right and lands on beat 2: same layout as Semaglutide so the two prices read as a pair; white type, sky-blue "/mo" | L3 "Tirzepatide starting at just $79 a month." f140-214 | `tink_tirz` (a fourth higher: same gesture, varied repeat) |
| 156-192 | 3.3+6 to 4.1+12 | light sweep on the Tirzepatide glass | | `shimmer_tirz`, hats open at bar 4 |
| 210-218 | 4.3 to 4.3+8 | tilt: everything exits up, accelerating | | `whoosh_tilt` |

Why: BUCK x Oura's tone-on-tone world per product, and the two classic glass setups from research/02 §3.1 (bright-field
for one product, dark-field for the other) give the second price its own look without a new layout.

### S4 Benefits, f218-359, light world, both vials together
Vials 360 px tall side by side above a centred benefit block (check badge 88 px, line 1 Black 136 px, line 2 Bold
80 px). Each benefit lands on the grid and acts out its words.

| frame | grid | picture | VO | sound |
|---|---|---|---|---|
| 218-225 | 4.3+8 to 4.4 | tilt in from below; **Same price / at any dose** from 1.25x, check draws | L4a f227-262 | `pop_b1`, stab |
| 225-264 | | both liquid levels rise and fall (different amounts) while SAME PRICE stays perfectly still | | `slosh` (quiet) |
| 262-270 | 5.2+7 to 5.3 | "membership fees" lands, a blue strike draws through it (f266-270), **No** stamps from 1.7x on beat 3; the strike clears f278-284 so the line reads "No membership fees" | L4b f271-302 | `strike`, `stamp_no`, stab |
| 309-318 | 6.1+9 to 6.2+3 | **Delivered** slides in from the right like a parcel (out-quint), "to your door" 3 frames behind; the vials dolly toward camera ("to you") f315-345 | L4c f316-347 | `whoosh_door`, `pop_b3`, stab + 1/8 delay |
| 330-345 | 6.3 to 6.4 | text exits up | | `riser` (ends f345) |
| 345-359 | 6.4 | **silent beat**: no text, a light passes over the pair | | music drops out completely |

Why: "same price at any dose" is the rare differentiator (research/01 #4); Meta's USP context (5.3x). The gap before
the end card is the strongest sync trick (research/03). The liquid move avoids any dose number on screen (the vials
carry no dose by brief).

### S5 End card, f360-539, end world (#F7F7F7, the logo's own ground)
Brief copy and order: GLP-1 WEIGHT LOSS / two price columns (each: vial, COMPOUNDED, name, Starting at, $58/mo or
$79/mo) / Select multi-month plans / three checks / SEE IF YOU QUALIFY / MyFastRx.com, with the official logo on top.

| frame | grid | picture | VO | sound |
|---|---|---|---|---|
| 360-368 | 7.1 | hard cut on the downbeat; eyebrow, both columns and the qualifier arrive together from slight oversize (the qualifier is never later than the prices) | L5 "See if you qualify today at MyFastRx." f366-430 | `end_hit` + button chord |
| 366/369/372 | | checks slide in 40 px and draw (rising tone steps) | | `check_1-3` |
| 375-382 | 7.2 | CTA button from 1.3x; URL at f378 | | |
| 414-420 | 8.1 | **official logo** from 2.4x, landing on "MyFastRx" | | `logo_sting` |
| 420-539 | 8.1 to 9.4 | **complete hold 4.0 s**; vials keep turning at a constant 0.22°/frame and float on a slow 4 s bob (out of phase), light sweep f450-480, CTA breathes once f480-492 (bar 9) | | ring-out, pad bed |

Why: brand on screen 22 % of the spot (Meta: <=25 %: 4.8x); CTA both visual and audible (1.9x); motionmaxxing's
resolved end hold, with no frozen frames.

### Brief compliance built into the board
- "Starting at" and "Select multi-month plans" are parts of each price element: never on screen without the price, and
  the price never without them (QA checks every frame).
- The exact disclaimer is on every frame, static, inside the safe box, unaffected by whips (QA checks the string on every
  frame).
- Not used anywhere (QA scans on-screen copy, VO and vial labels): 12-month plans, upfront amounts, "monthly
  equivalent", coupon codes, brand drug names, "generic", "same active ingredient", "FDA-approved" (except inside the
  required disclaimer), before/after, weight numbers, guarantees, "no automatic billing".
- Vials: white label with blue accents, drug name, "Compounded Medication", Rx Only; no dose, no maker, no MyFastRx mark.
  The logo appears only on the end card, physically apart from the vials.

## 4. Typography system

**Typeface: Geist 1.900 (Vercel with basement.studio), SIL Open Font License 1.1.** Checked in the font files and the
package's `LICENSE.txt` (copied to `assets/fonts/geist-1.9/OFL.txt`); `fsType` 0 (installable embedding). The OFL lets
the fonts be used, embedded and bundled in commercial work; its only restrictions concern selling or renaming the font
software itself. A video frame is not the font software, so paid ads are allowed with no fee or attribution. Source:
npm `geist@1.10.0`.
Why Geist: a heavy grotesk with a Black weight close to the logo's wordmark, sharp at 30 px, already the family of the
previous MyFastRx ads, and it has tabular figures (`tnum`) for any later counting. It has no ℞ or ✓ glyphs, so both
are drawn as vectors (check badge; R with a crossed leg on the label).

| role | weight | 9:16 px | 4:5 / 1:1 px | on a phone* | tracking |
|---|---|---|---|---|---|
| Hook "GLP-" | Black 900 | 260 | 260 | 94 pt | -1 % |
| Hook lines | Black 900 | 190 | 170 | 69 / 61 pt | -1 % |
| Price numerals | Black 900 | 230 | 218 | 83 / 79 pt | -1.5 % |
| Product name | Bold 700 | 76 | 72 | 27 / 26 pt | -1 % |
| Eyebrow (COMPOUNDED) | SemiBold 600 caps | 34 | 32 | 12 pt | +14 % |
| "Starting at" | SemiBold 600 | 52 | 50 | 19 / 18 pt | 0 |
| "Select multi-month plans" | SemiBold 600 | 50 | 46 | 18 / 17 pt | 0 |
| Benefit line 1 / line 2 | Black / Bold | 136 / 80 | 96 / 60 | 49 / 29 pt | -1.2 % |
| End card prices | Black 900 | 106 | 106 | 38 pt | -1.5 % |
| End card "Starting at", qualifier | SemiBold | 42, 44 | 42, 42 | 15-16 pt | 0 |
| End card checks / CTA / URL | SemiBold / Black / Bold | 40 / 40 / 40 | 36 | 13-14 pt | 0 / +4 % / 0 |
| Disclaimer | Medium 500 | 30, line 38 | 30, line 38 | 10.8 pt | 0 |

*A 1080-px-wide video fills a ~390-pt-wide phone screen, so 1 px = 0.361 pt. The floor is 30 px (about 11 pt, the
iOS minimum for caption text) for the disclaimer; qualifiers are at least 42 px; the research target of ~40 px cap
height for qualifiers is met in the price beats (52 px "Starting at" = 37 px cap) and nearly met on the end card,
where space is shared with the brief's full copy.

**Price treatment.** "$" is Bold at half the numeral size, raised so its top aligns with the numerals' cap height;
the numerals are Black with -1.5 % tracking; "/mo" is Bold at 36 % of the numeral size, sitting on the baseline in the
accent colour. The number carries the weight, "$" reads as a symbol, not a digit, and "/mo" is clearly part of the
price without competing with it. "Starting at" sits directly above (one cap-height gap) and "Select multi-month plans"
directly below, left-aligned to the same edge: one block.

**Colour** (from the official logo file: navy #001E46, blue #0171FD, ground #F7F7F7). WCAG contrast:

| use | colour | on | contrast |
|---|---|---|---|
| type on light | navy #001E46 | #F7F7F7 / #DCE6F4 | 15.4 / 13.1 |
| large accent ("/mo", badges, CTA fill) | blue #0171FD | #F7F7F7 | 4.1 (large type only) |
| small blue text (eyebrows) | blue-600 #0058D6 | #F7F7F7 / #DCE6F4 | 5.8 / 5.0 |
| type on dark | white | #0A2A5E | 14.0 |
| accent on dark | sky #7DB8FF | #0A2A5E | 6.8 |
| disclaimer on light / dark | slate #334760 / mist #C9D6EA | #DCE6F4 / #0A2A5E | 7.5 / 9.5 |
| CTA label | white | blue #0171FD | 4.4 (40 px Black = large) |

QA measures contrast again on the rendered pixels under every text run.

**Disclaimer.** Geist Medium 30 px on a 38 px line, centred, at the bottom of each format's safe box: 3 lines in 9:16,
4 lines (one sentence each) in 4:5 and 1:1. Same text, size and position on every frame; only its colour changes with
the world. It sits on a feathered scrim of the ground's own colour (read from the plate each frame), invisible on still
frames, which keeps it at full contrast when a vial passes behind it during the tilt into the benefits (QA caught one
frame at 4.47:1 before the scrim; now >= 7:1).

**Logo.** The official JPG is used unmodified: drawn whole at its own aspect on the end card ground, which is exactly
its background colour (#F7F7F7). It is composited with "darken", so its ground disappears into the identical ground and
nothing is keyed, recoloured or cropped.

## 4b. The vials in the animatic (placeholder, but not cartoon)

The final vials are Blender Cycles plates (research/02). The three.js stand-ins are still built to read as real
glass, because a toy-looking vial in the animatic would mislead every review:
- **Geometry:** ISO 8362-1 10R (24 x 45 mm) lathe profiles: a hollow 1.0 mm glass wall with a thick neck bore and a
  push-up base, a grey bromobutyl stopper visible through the neck, a 20 mm crimp seal that rolls under the flange,
  and a flip-off button with a soft edge and a moulded ring.
- **Materials:** glass with transmission, IOR 1.52, a faint green-blue edge tint (attenuation) and slight dispersion;
  bright-field edge darkening (a Fresnel term standing in for the black flags a studio would use); satin anisotropic
  aluminium with turning marks; matte polypropylene caps in moulded-plastic tones (slightly desaturated, not flat brand
  swatches); a warm coated-paper label with fibre in roughness and bump, soft print edges and thin blue accents.
- **Light:** a studio environment (two tall strip lights at +-55°, a top softbox, a fill card, black flags) and one
  travelling strip light per sweep; dark-field world for Tirzepatide.
- **Camera look:** sub-frame motion blur and anti-aliasing, plus fine deterministic film grain (+-2.5 levels) over the
  whole frame so the plate reads as photographed rather than rendered.
Known previz limits (solved in Cycles): three.js cannot refract one transmissive surface through another, so the liquid
is an opaque stand-in; no caustics or true depth of field.

## 5. Formats and safe zones

| format | text safe box | source |
|---|---|---|
| 9:16 1080x1920 | x 65-1015, y 269-1248 | Meta Ads Guide, Reels + Stories (official): top 14 %, bottom 35 %, sides 6 % |
| 4:5 1080x1350 | x 100-980, y 250-1100 | no official zone; AdNabu guidance as recorded in research/01 |
| 1:1 1080x1080 | x 100-980, y 100-980 | no official zone; AdNabu guidance |

The disclaimer takes the bottom of each box; everything else lives in the `content_box` above it. QA checks every
settled text run against the box on every frame (moving text may cross it on its way in or out).

**One plate, three layouts.** The vials are rendered once on a 1080x1920 plate; 4:5 and 1:1 are vertical crop windows
of it (`window_y0`, a lens shift in Blender), so the expensive Cycles render happens once (research/02 recommends
this). Because crops share horizontal positions, every layout keeps the vials at the same x: hook vial right of
"GLP-", price beats vial-left / column-right, benefits vials centred, end card vials at x 160 and 600. Type is re-laid
out per format, never cropped: in 4:5 and 1:1 the hook lines drop to 170 px, the price column to 218 px numerals, the
benefits to 96/60 px, and on the end card the CTA and URL share one row. See `pricedrop/previews/formats_sheet.jpg`.

## 6. Timeline

`pricedrop/timeline.json` (schema in `pricedrop/TIMELINE_SCHEMA.md`) holds the grid, arrangement cues, SFX (each
with its sync point and a written meaning), VO windows, shots, worlds, light sweeps, the camera (fov, lens shift, roll
per frame), both vials (position, rotation, visibility, liquid level per frame, plus their screen intent), the crop
windows per format, every type element with its timing and per-format layout, the board frames and the QA thresholds.
The 3D values are baked per frame so three.js and Blender read the same numbers; sub-frames are linear between frames
and never blend across a cut.

## 7. Animatic harness and QA

- **Deterministic, fixed step.** Frame i is rendered at t = i/30 from the timeline alone: no clocks, no
  `Math.random`, no CSS animation. Fonts, the logo, both environments and all shader variants are loaded and compiled
  before frame 0. `--determinism` renders frames 0, 200 and 450 twice and compares SHA-256 hashes.
- **Sub-frame accumulation.** Each output frame averages K sub-frames over a 180° shutter, K from the fastest motion
  in the frame (about one sample per 8 px of travel inside the shutter, minimum 3 for anti-aliasing, maximum 32 for the
  whips and the falling type; an earlier 8-sample pass visibly strobed), each with Halton sub-pixel jitter: motion blur plus anti-aliasing on thin glass edges and type
  (rcnsh/reel's method). The shutter is clamped at cuts so nothing blurs across one.
- **Frame-accurate encode.** Raw RGBA is piped to ffmpeg (near-lossless 4:4:4 intermediate), then muxed with the
  click track to H.264 yuv420p BT.709 with faststart.
- **Temp audio.** A click on every beat (accented downbeats, silent on f345-359) and a distinct marker for every SFX cue
  (thud, pop, glass tink, whoosh, riser, sting), so the timing can be checked by ear.
- **QA (`pricedrop/qa.py`).** ffprobe contract (540 frames, 30 fps, 18.000 s, resolution, yuv420p BT.709, audio); no
  black frames, no one-frame flashes, no static run longer than 3 frames (decoded pixels); settled text inside the safe
  box; minimum sizes at phone scale; WCAG contrast against the pixels under each text run; the exact disclaimer on every
  frame; price never without its qualifiers beside it; $58 readable by f45; end card complete hold >= 3 s; both vials in
  more than one shot; banned copy; hits on the beat grid; determinism. Reports: `pricedrop/previews/qa_<ratio>.md`.
- **Overlay mode.** `--overlay` draws the safe box, the platform UI zones, the triple-safe region (9:16), the content
  box, a bar/beat counter, the current shot, VO line and SFX cue.

## 8. Open questions

1. **VO.** Timings are scratch. Once the female read is recorded, measure its word windows and replace the `vo` block;
   picture cues tied to words (DROPPED on "dropped", the logo on "MyFastRx") then move by a frame or two.
2. **"Same price at any dose" visual.** The two liquid levels moving while SAME PRICE stays still is the most literal
   way to show "any dose" without a dose number. If counsel thinks a changing fill implies a dose, keep the levels
   still and let the check badge carry the beat.
3. **The strike on "membership fees".** It reads as negation, not as a removed fee. If the client prefers no strike,
   NO still stamps on the beat.
4. **4:5 and 1:1 safe zones** follow third-party guidance (Meta publishes none for Feed). If those cuts will also run in
   Reels/Stories placements, use the 9:16 asset there.
5. **End card "Starting at"** is 42 px (15 pt on a phone), a little under the research's ~40 px-cap-height target,
   because the brief's full end card copy must fit above the Reels UI zone with the disclaimer.
