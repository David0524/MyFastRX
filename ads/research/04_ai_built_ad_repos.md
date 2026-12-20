# 04 — What others built: AI-agent video ads, motion graphics, 3D product renders and music

Research date: 2026-12-20. Scope: repos, skills and write-ups where Claude (or other coding agents) produced ads, motion graphics, kinetic type, 3D product renders or music in code. Purpose: learn pipelines, tools, quality bars and failure modes before building two 15–20 s Meta ads (three.js glass vials, kinetic prices, coded captions, original music/SFX, 9:16 / 4:5 / 1:1).

Method and caveats
- Star counts and "pushed" dates come from the GitHub search API on 2026-12-20. Some counts look inflated (several repos jumped by tens of thousands of stars in months); treat stars as popularity, not quality.
- READMEs were read from raw.githubusercontent.com (the session's `gh api repos/...` reads were refused, search worked). Nothing was cloned.
- I did not watch the sample videos. Quality verdicts are based on what the README shows and admits, plus the few independent tests found (the agentskillshub 16-skill test, MindStudio's blender-mcp test). Marked "verdict" lines are my judgement.
- README text is author-written marketing; claims are reported as claims.

---

## Top 10 most useful for this project (ranked)

| # | Item | Why it ranks here |
|---|---|---|
| 1 | **rcnsh/reel** | Closest architecture to ours: deterministic three.js engine for agents, headless Chrome to ffmpeg, a product3d example (perfume bottle with DOF and soft shadows), jittered sub-frame accumulation for AA/DOF/motion blur, pixel-measured layout checks, beat analysis, loudness-normalised mix. |
| 2 | **Tejashmakwana/motionmaxxing** | The best quality bar found: measured motion numbers from 53 pro moments (median move 10 frames, land decelerates / leave accelerates, nothing grows from zero, cut on motion) plus scripted gates (no >3 flat frames, readable text sizes) and a "slop" checklist. |
| 3 | **heygen-com/hyperframes** | Mature HTML-to-video renderer for agents with a Three.js adapter, seek-per-frame determinism, audio mix, 450 catalog blocks, captions. Usable as renderer or as reference for the capture loop. Slow in a third-party test. |
| 4 | **IFAKA/adkit** | A 9:16 product-ad generator whose sound system is the most rigorous seen: music as data, every SFX has a written "meaning", cues snapped to the beat grid, variations per repeat, ducking, −14 LUFS / −1.5 dBTP, Instagram safe-zone checks. |
| 5 | **howseen-ai/claude-motion-design** | Claude Opus 5.5 launch film made in 5 iterations; well-documented pure-code pipeline: one `seek(t)`, Playwright capture (fonts ready, 2 rAF after seek), 180° shutter sub-frame blur via `tmix` never across cuts, BT.709 encode, pop/flash detection, drop found by band energy, SFX placed by measured peak, two-pass loudnorm. |
| 6 | **remi-kailli/blender-procedural-animation-skill** | Only repo found with a photoreal product commercial (fictional burger) made by agents, with honest limitations: macro still reads as CG, look-dev took days, human director notes produced the best fixes, vision is a weak judge of motion. |
| 7 | **atomcut/soundexpert** (+ subhamde25/sound-designer-skill) | Sound-design method for agents: spot moments to the frame, weight them, few designed hits rather than a blip per keyframe, layer transient/body/tail/sweetener, place by sync point, vary repeats, measure loudness per platform. |
| 8 | **wish-motion/skills `real-music`** + the Tone.js-to-SuperCollider lesson | Strongest music lesson found: pure web-audio/sine synthesis sounds like "a generic web audio demo"; better results come from calibrated real-instrument samples (CC0) or a serious synthesis engine. |
| 9 | **Mikedev115/agent-video-bench** | Ready-made acceptance gates for agent-rendered 3D video: same-seed identical frame hash, temporal-variance check (no frozen/black frames), ffprobe contract on duration/resolution/pix_fmt, keyframe self-inspection. Includes a dispersion prism/caustics prompt and a chrome Newton's cradle prompt (reflective materials). |
| 10 | **Vincentwei1021/video-shotcraft** | Largest tuned shot library for product promos (124 recipe cards / 150 shots, Remotion), beat sync, Freesound SFX tooling, frame QA. Useful as a shot vocabulary and storyboard method, though aimed at SaaS screen promos, not 3D product. |

Honourable mentions: theozguratillay/claude-video-kit (headless Blender product commercial with hard-won lessons), CloudAI-X/threejs-skills (fixes Claude's stale three.js API knowledge for r186), Remotion skills + `@remotion/three` (official, reliable, but defaults look generic), zhuyansen/awesome-claude-video-skills (index plus the only cross-skill test).

---

## A. HTML/React-to-video frameworks built for agents

### heygen-com/hyperframes
- URL: https://github.com/heygen-com/hyperframes — ★110,872, pushed 2026-12-20, Apache-2.0.
- What: HeyGen's open-source framework: a video is HTML + CSS + seekable animation (GSAP, CSS, Lottie, Three.js, Anime.js, WAAPI or a custom frame adapter). Renderer seeks each frame in headless Chrome (Puppeteer) and encodes with FFmpeg; audio mix in the producer package; WebGL shader transitions; AWS Lambda rendering. 10 skills (`/hyperframes`, `/hyperframes-cli`, `/hyperframes-registry` with ~450 blocks incl. kinetic type, captions, 3D and camera moves, `/media-use` for music/SFX/voice, `/reverse-any-video`). `frame.md` turns a web design system into video rules.
- Reuse/learn: the adapter idea (any library is fine as long as it is seekable by time), the lint→preview→render loop, `reverse-any-video` (rebuild a reference ad frame by frame to study timing), caption and kinetic-type blocks as reference implementations.
- Verdict: the most complete agent-native renderer. In the agentskillshub test (Claude Opus 5.5, same 15 s brief) it passed all checks with "a look of its own" but was the slowest (23.5 min) and added no sound. For us, its value is reference code and blocks; our own three.js page with a seek(t) contract needs less machinery.
- Related: heygen-com/hyperframes-community-skills (★353) — `prod-by-claude` turns a Strudel track into a video where each code token lights on its note; `session-story` scores "with music it composes itself". Novelty, not ad-grade.

### Remotion: remotion-dev/skills, remotion-dev/claude-code-plugin, @remotion/three
- URLs: https://github.com/remotion-dev/skills (★9,852, pushed 2026-12-14), https://github.com/remotion-dev/claude-code-plugin (★144), https://www.remotion.dev/docs/agents/skills, https://www.remotion.dev/docs/three. Remotion itself ★80,507.
- What: official Agent Skills (`/remotion-best-practices`, `-create`, `-markup`, `-render`, `-captions`, `-elements`, `-docs`, …), installed with `npx remotion skills add`. `@remotion/three` gives `<ThreeCanvas>` (and `<ThreeWebGPUCanvas>`) where animation is driven by `useCurrentFrame()` rather than R3F's `useFrame()`.
- Reuse/learn: the docs' headless caveat matters to us: three.js does not work with Chrome's default GL in headless rendering; use the `angle` GL backend, and pass `chromiumOptions: { gl: "angle" }` explicitly for server-side `renderMedia()` (config file is ignored there). `<Sequence layout="none">` inside a ThreeCanvas.
- Verdict: reliable and well maintained. In the agentskillshub test Remotion's own skills rendered reliably (4.5 min) but the film was "close to the default" no-skill look with no sound: the skill teaches the framework, not taste. Note Remotion's company license for commercial use by larger teams.

### rcnsh/reel
- URL: https://github.com/rcnsh/reel — ★0, pushed 2026-11-29, MIT. New and unknown, but technically the most on-target repo found.
- What: deterministic WebGL engine for agents. Scenes in TypeScript and three.js; each frame is a function of `t`; headless Chrome (pinned Chrome for Testing) piped to ffmpeg up to 4K. `Stage3D` renders in linear HDR with glTF/HDR environments, studio lighting rigs, shadow-catching ground, camera rigs as functions of time. Motion-blur sub-frames double as jitter, giving anti-aliasing, DOF, soft shadows and motion blur, with per-tile adaptive sampling. `HtmlLayer` renders HTML/CSS text into a texture at output resolution. Kit: `KineticText`, `Captions` (word highlight inside safe area), `LowerThird`, etc. `reel check` measures layout problems on rendered pixels (text too small, objects off-frame). `reel analyze` finds beats/downbeats (Beat This!), stems and loudness; `reel mix` keeps audio lossless until the end and ducks music. MCP server with `render_still`, `contact_sheet`, `motion_strip`, `check_video`, `diff_images`. Example `product3d`: perfume bottle with cap lifting, DOF, soft shadows. Lessons: one export at a time (several 4K exports froze a 24 GB Mac); write to a partial file and rename on success.
- Reuse/learn: (1) accumulation of jittered sub-frames is the cheapest path to photoreal glass in three.js (clean AA on thin glass edges, real DOF, soft shadows); (2) text as HTML rasterised at output resolution, not 3D text; (3) pixel-measured layout checks per aspect ratio; (4) contact sheets and motion strips for the agent's self-review.
- Verdict: unproven (0 stars, no independent test), but its design choices are what a careful engineer would choose for our brief. Read its source for ideas; do not depend on it.

### Revideo and Motion Canvas
- midrender/revideo (https://github.com/midrender/revideo) ★4,291, pushed 2026-07-15 — Motion Canvas fork for programmatic rendering. motion-canvas/motion-canvas ★21,428, pushed 2026-07-02. Both slowed in 2026; most agent-video activity has moved to Remotion and HyperFrames. Verdict: not worth adopting for this project.

---

## B. Motion-design and ad skills for Claude Code (taste, process, gates)

### Tejashmakwana/motionmaxxing — ★2,330, pushed 2026-10-06, Apache-2.0
- URL: https://github.com/Tejashmakwana/motionmaxxing
- What: a skill whose rules come from measurement: 53 frame-accurate pro moments decoded into ~150 WHEN/DO/BECAUSE rules, ~4,300 moves, 12 measured eases; a "slop autopsy" of rejected AI films; gates G0–G5 with scripts (`look.py`, `lint.mjs`).
- Numbers worth copying into our motion spec:
  - Median move 10 frames (0.33 s); entries 11–12 f; opacity 6 f; blur 7–8 f.
  - Landing decelerates (58% ease-out); leaving accelerates. Overshoot in under 9% of moves, and late and slow, not springy.
  - Arrival from oversize (logos from ~3.5x); nothing grows from zero.
  - 3,392 transform entries vs 584 opacity fades: elements arrive by moving, not fading.
  - Pros cut on motion; 96% hard cuts. Something moves on ~99% of frames; gate fails >3 consecutive flat frames.
  - Resolved end hold 0.6–1.4 s.
  - Top slop tells: page chrome (corner labels, counters, progress bars), held left-headline-beside-card layouts, letter-by-letter typing with caret, flat swatch backgrounds, fades everywhere.
- Verdict: the most useful quality bar found. One-rater A/B (9 of 10 preferred the with-skill film), so it is a signal, not proof.

### howseen-ai/claude-motion-design — ★976, pushed 2026-10-04, MIT
- URL: https://github.com/howseen-ai/claude-motion-design
- What: pure-code motion design (HTML + Playwright + ffmpeg). Example launch film made by Claude Opus 5.5 in 5 iterations, full source included.
- Reuse: capture discipline (fonts ready, Web Animations paused, two rAF after each seek), 540p draft before master, N sub-frames per frame on a 180° shutter blended with `tmix` but never across a hard cut, BT.709 TV-range encode, pop and one-frame-flash detection, "find the real drop by band energy, never trust an auto beat grid", start the song so the drop hits the key frame, place each SFX by its measured peak, two-pass loudnorm to −14 LUFS; 4 stills approved before the full render; honesty rule (illustrative data labelled).
- Verdict: good. Passed the agentskillshub test with "a look of its own" (7.9 min, with sound).

### IFAKA/adkit — ★0, pushed 2026-11-08, MIT
- URL: https://github.com/IFAKA/adkit
- What: 9:16 app-ad generator from one `ad.yaml` (Remotion + Playwright + Python audio). Time is musical: scene lengths in bars, events in beats; the compiler fails off-grid cues. All music and SFX synthesised (no samples, nothing to license). Sound spec: every sound has a required "meaning" sentence ("A paper bag of beans set down on the counter, because the ad sells bagged coffee"); layers from synth models with fx; cue roles (`drop`, `riser`, `whoosh`, `tap`, `title-in`…), `variations: 3` so repeats differ, per-cue ducking, `align: end` for risers; mix −14 LUFS, −1.5 dBTP. Checks: frame count, beat-grid timing, loudness/true peak, Instagram safe zones, title size. Content-hash caching; `--draft` half-size render.
- Verdict: unproven popularity, but the sound and timing contract is exactly what our ads need. The "meaning" field is a good antidote to generic whooshes.

### Vincentwei1021/video-shotcraft — ★28,071, pushed 2026-12-20, Apache-2.0
- URL: https://github.com/Vincentwei1021/video-shotcraft ; gallery https://vincentwei1021.github.io/video-shotcraft/
- What: Remotion product-promo skill: capture real pages, choose from 124 tuned shot recipe cards (150 shots), storyboard, animate, cut to the beat, sound design (Freesound SFX search/download tools, 5 BGM tracks), frame QA; CapCut-style "Motion Workbench" for edits; digit-roll components.
- Reuse: shot vocabulary and naming for the storyboard, digit-roll for animated prices, the order of operations.
- Verdict: polished for SaaS screen promos; 16:9 default; little for photoreal 3D. Use as a reference library.

### bangtutorial/bang-motion — ★3,872; iart-ai/motion-skills — ★3,425; Mort1d/motion-graphics-skills — ★94
- https://github.com/bangtutorial/bang-motion — rules for "video, not slides": one continuous world, a camera that moves, persistent subject, text inside the scene; a required style brief; 19 concepts incl. "Product macro" and "Living number"; 10 looks incl. "Luxury dark" and "Editorial light". Good checklist for concepting.
- https://github.com/iart-ai/motion-skills — 10 core skills (kinetic type, animation-principles, motion-art-direction) each with scripts to freeze a frame, tile a contact sheet, probe the MP4. Passed the agentskillshub test with its own look. Commercial funnel to iArt.
- https://github.com/Mort1d/motion-graphics-skills — one file holds scenes and every hit as a named cue on the beat grid; picture and score are both built from it ("the drop lands on the brand, the silence before the logo is real"); score from a built-in synth, fingerprinted against earlier videos so no two sound alike; self-critique to 8/10; 60 fps, −14 LUFS. Low stars, idea worth copying (single cue sheet drives picture and music).

### feitangyuan/onetake — ★5,286
- https://github.com/feitangyuan/onetake — continuous-camera films where each beat grows from the last; continuity "measured by an oracle". Ranked #2 pick in the agentskillshub test ("a single drop of water carries all five lines with no cuts"). Relevant if we want a one-take vial reveal.

### Moessif/code-video-showcase — ★650
- https://github.com/Moessif/code-video-showcase — reverse-engineered a 61 s reference into a timeline formula, 120 BPM synthesised score (numpy/scipy), Playwright→FFmpeg pipeline; determinism rules (no CSS animation, rAF, `Date.now`, `Math.random`). Useful as an example of "measure a reference, then rebuild its structure". No finished demo in repo.

### lemomo-ai/lemo-opuscar — ★31,293
- https://github.com/lemomo-ai/lemo-opuscar (listed in the awesome index as "99 film styles made in code for Claude Code, each a style prompt plus a demo film"). Not read in depth; a style library for look exploration.

### zhuyansen/awesome-claude-video-skills — ★4,070, pushed 2026-12-20
- URL: https://github.com/zhuyansen/awesome-claude-video-skills ; test results https://agentskillshub.top/best/claude-video-skills/#test-results
- What: index of ~700 video skill repos, security-graded, plus one controlled test (2026-10-11): 16 skills plus plain Claude Code (Opus 5.5) made the same 15 s 1920×1080 promo.
- Key findings: all 16 and the no-skill baseline passed the four mechanical checks; plain Claude Code needed 4.4 min. Differences were time (2.0–23.5 min), sound (9 of 16 added it) and look (6 of 16 looked like the default "deep teal water, waves, white centred type"). Their own conclusion: "A skill earns its place with a look, a workflow, or footage to edit."
- Lesson for us: mechanical correctness is easy; the default aesthetic is the failure mode. Our art direction and references must be explicit.

---

## C. 3D product renders: three.js and Blender driven by agents

### cumalibilgic/cinematic-3d-video — ★38, pushed 2026-12-18
- https://github.com/cumalibilgic/cinematic-3d-video — Claude skill: three.js scene as code, headless Chrome frame-by-frame, ffmpeg; optional Blender path "for photoreal work"; audio-reactive example. Small but on-topic template.

### theozguratillay/claude-video-kit — ★1, pushed 2026-12-10 (Turkish, MIT)
- https://github.com/theozguratillay/claude-video-kit — two skills: a 20 s studio commercial from any 3D product via headless Blender (7-light black studio, light sweep, macro detail, wireframe→clay→final, hero shot, code-made music at −14 LUFS, HTML text overlay) and a three.js code-video template. Example console render: ~7.5 s/frame Cycles, 20 s film = 1 h 25 min render + 10 min edit.
- Hard-won lessons from its SKILL.md (translated): glass = Principled BSDF transmission 1; area lights face −Z, aim them with a helper (Euler sign errors point lights away); side lights on a glossy floor make white blotches, use light linking so rim lights only hit the product; keyframes at cuts must be CONSTANT or motion blur bleeds across cuts; render only needed frame ranges; ffmpeg 16-bit filter chains shift colour, grade in numpy; preload fonts in the HTML overlay; `blender -b` ignores GPU preference, set the device per render; low-poly reads fine wide but like a game in macro; avoid fast moves on long lenses.
- Verdict: tiny repo, but the lessons transfer directly to glass vials, whether we stay in three.js or fall back to Blender.

### remi-kailli/blender-procedural-animation-skill — ★180, pushed 2026-12-09
- https://github.com/remi-kailli/blender-procedural-animation-skill — multi-agent Blender suite (modeling, lookdev, staging, mise-en-scène, quality review, finishing). "Maison Braise" photoreal burger commercial in Cycles, no generative models.
- Honest limits (worth quoting to set expectations): macro organic materials "can still read as CG"; "photorealism took several rounds of stills… budget days, not hours, and approve look stills before animating"; ~20 s per 1080p frame on an 8 GB GPU; the best fixes came from a human director's notes ("one single continuous slice of cheese", "no cut, a continuous pull-back"); "vision is a weak judge of motion" — use numerical probes (rotation per frame, contact distance) alongside contact sheets.
- Verdict: the most credible photoreal-product evidence found. Glass is easier than cheese, but the process lesson (lock look stills first, then animate) applies.

### ahujasid/mcp-for-blender (formerly blender-mcp) — ★40,258, pushed 2026-12-16, GPL-3.0
- https://github.com/ahujasid/mcp-for-blender — Blender add-on plus MCP server; Claude sends Python commands to a live Blender.
- Independent test (MindStudio, https://www.mindstudio.ai/blog/claude-blender-mcp-60-percent-tokens-donut-test-results): recreating the Blender Guru donut took 2 h and 60% of a $200/month plan's session; sprinkles stood upright then clipped, the cup clipped the donut, camera angles jumped, a magenta wash appeared as context filled; result "worse than what a Blender beginner with a few hours of practice could produce". Lesson: MCP commands without visual feedback drift; save at milestones, use fresh sessions.
- Verdict: poor fit for ad-grade output by itself. Scripted headless Blender (as in the two repos above) with rendered-still review beats interactive MCP.
- Related: arjun988/blender-skills ★8,776 and EL4CTEO/blender-skills ★6,903 (large Blender skill packs; not evaluated), czlonkowski/blender-web-3d-skill ★21 (headless Blender → GLB → three.js, with debugging lessons).

### CloudAI-X/threejs-skills — ★5,453, pushed 2026-10-19
- https://github.com/CloudAI-X/threejs-skills — skills that pin Claude to three.js r186, R3F 9.8, drei 10.7. Notes API drift Claude gets wrong: `RGBELoader`→`HDRLoader`, `Clock`→`Timer`, `PostProcessing`→`RenderPipeline`, WebGL 1 removed. Skills for materials, lighting (physical units, HDR environments), textures and colour spaces, loaders.
- Verdict: directly useful. Install or at least read before writing the vial scene; otherwise expect deprecated imports.

### Mikedev115/agent-video-bench — ★1, pushed 2026-11-23
- https://github.com/Mikedev115/agent-video-bench ; site https://mikedev115.github.io/agent-video-bench/
- 40 prompts forcing agents to render real three.js video headlessly, each with "what to catch" failures and, from #19, gates: determinism (same seed → identical frame hash), temporal variance (reject frozen/black frames), ffprobe contract (duration, resolution, pix_fmt). Rules: `t = frame/30`, one seeded PRNG, lossless frames, H.264 yuv420p, keyframe self-check. Relevant prompts: #22 dispersion prism and caustics, #19 chrome Newton's cradle, #38 "Cinematic 3D" and #40 "Soft 3D" at 1080×1920.
- Verdict: copy the gates into our render script.

### Write-up: JQ Visions, "Claude and Three.js 3D motion graphics workflow"
- https://visions.joaoqueiros.com/blog/claude-three-js-premium-3d-motion-graphics-shaders-workflow/
- Advice: timed storyboard plus an approved style frame first; drive everything from frame number; seed randomness; wait for fonts, textures, models and env maps; precompile shaders so early frames don't stall; pin viewport, DPR and browser; save lossless PNG masters and re-encode from them; start with PBR + env maps before custom shaders; bloom only on designated emissive elements. Pitfalls: effect overload, transparent panels behind text, 3D text where HTML/SVG is sharper, moving the camera and the object at the same time, popping assets.

### Other three.js video skills seen (not read in depth)
- ayst-z/music-code-mv ★7 — deterministic Canvas2D/three.js MV renderer; parallel Chrome workers (8.9× at 4K), hardware-GL probe with software fallback when frames come out black, incremental re-render by scene import graph, HDR10 output, "contact-sheet self-check loop — the highest-value step in the whole pipeline".
- doorlessai/explainer-video ★4.2k, matinsizen/ai-3d-animator-skill ★106, Bajanpunkw/reverse-engineer-video, OnlyG4BB0/video-3d-studio ★2 (product shots, logo reveals with Remotion + three.js), byte4day/claude-video-skill ★1, fahniazz/claude-shorts-skills ★955 (three.js + Remotion cartoon shorts).

---

## D. Music and sound design by agents

### Lessons from first-hand write-ups (most important for "go above and beyond with music")
- beats.softwaresoftware.dev (via https://hn.jakechampion.name/reader/https://beats.softwaresoftware.dev/): a 24/7 Claude-composed lofi station. Version 1 had Claude write JSON rendered by Tone.js: "the synths sounded like a generic web audio demo" no matter how presets were tuned. Moving to SuperCollider fixed sound quality. Other lessons: sustained envelopes piled up into drones (use short percussive envelopes), 32–64-step patterns sound far less repetitive than one-bar loops.
- Kenneth Reitz, "NumPy as synth engine" (https://kennethreitz.org/essays/2026-03-29-numpy_as_synth_engine.md): built with Claude's help; Karplus-Strong strings with body-resonance filters, layered tabla with independent decays and tanh soft clipping, 2–4 ms choke fades so patterns sound played, drawbar organ. Concedes samples or a DSP framework would sound better.
- yegor-dev.netlify.app/blog/ai-music-with-numpy/ (found in search, summarised by the search tool only): 30+ tracks from numpy; Claude is useful as a collaborator when the human listens and describes what is wrong ("sharper click, shorter decay").
- Takeaway: plain oscillators read as cheap. Quality comes from (a) real recorded samples or physically modelled sources, (b) layering with separate envelopes, saturation and proper reverb, (c) longer, varied patterns, (d) a human or measured listening loop.

### wish-motion/skills — ★272, pushed 2026-12-08 (Chinese)
- https://github.com/wish-motion/skills — `real-music`: arranges with 40+ CC0 real-instrument recordings calibrated for octave and attack delay (grand piano, harp, music box, glockenspiel, marimba, vibraphone, string pizz/spiccato/sustain, flute, brass, cajón…), explicitly to avoid "plastic electronic sine waves" and uncontrollable audio-model output; can extend a BGM seamlessly and check every seam. Example prompt: 20 s, 120 BPM, a hard stop with silence at 15.75 s before the payoff. `claude-promo` replicates the arc-horizon promo grammar.
- Verdict: the best-aligned music approach for an original, licence-clean score at commercial quality.

### Synthesised-score skills
- IFAKA/adkit (above): synthesised music and SFX as data with meanings, beat-grid cues, variations, ducking, loudness gate.
- Mort1d/motion-graphics-skills (above): built-in synth score from the cue sheet; fingerprinted to avoid repetition.
- Moessif/code-video-showcase: numpy/scipy 120 BPM score.
- Verdict: excellent timing discipline; timbre quality is the open question (see lessons above).

### Sound design skills
- atomcut/soundexpert — ★1, pushed 2026-12-10. https://github.com/atomcut/soundexpert — "Agents are good at picture and bad at sound. They put a blip on every keyframe, pick the first search result, ignore the frame the eye locks on and never measure loudness." Method: spotting to the frame (contact, apex, first visible frame) with weights; 3+ treatment ideas per hero moment (literal, hyperreal, musical, silence…); UCS vocabulary for sourcing (Freesound, Sonniss, Zapsplat, Pixabay) and prompt recipes for ElevenLabs/Stable Audio; layer transient/body/tail/sweetener; place by sync point not file start; vary repeats; bus levels, ducking, platform loudness with true-peak limiting; checklist incl. phone speakers and licences; one JSON cue sheet.
- subhamde25/sound-designer-skill — ★1. https://github.com/subhamde25/sound-designer-skill — measures each on-screen move with OpenCV (start, fastest frame, end), casts real recorded SFX from local libraries via CLAP embeddings, mixes under music. Depends on Clipwing/skills `real-sfx` and Leonxlnx/earshot.
- Verdict: adopt the method (few weighted hits, layered, measured), especially for glass: a clink/ring needs transient + tonal tail, tuned to the score's key.

### Live-coding and DAW MCPs
- williamzujkowski/live-coding-music-mcp — ★259, pushed 2026-12-09, AGPL. https://github.com/williamzujkowski/live-coding-music-mcp — 28 tools driving Strudel.cc from Claude, audio capture/analysis, MIDI import/export; "Beta". Also linxule/mcp-music-studio ★82 (ABC notation + Strudel), p-poss/dj-claude ★39. Verdict: fun for sketching patterns; Strudel's default samples are not ad-grade, and capture adds a browser-audio dependency.
- ahujasid/ableton-mcp — ★3,609, pushed 2026-11-28. https://github.com/ahujasid/ableton-mcp — controls Ableton Live (tracks, clips, instruments). HN users: still missing features; most review and verification done manually. Needs a licensed Ableton on a desktop; not usable headless in this container.
- REAPER MCPs: bonfire-systems/reaper-mcp ★219 ("fully mixed and mastered tracks"), TwelveTake-Studios/reaper-mcp ★147, xDarkzx/Reaper-MCP ★159 (181 tools incl. audio QC). Same desktop-DAW constraint.
- AgriciDaniel/claude-music — ★124. https://github.com/AgriciDaniel/claude-music — Claude Code front-end for ACE-Step 1.5 (local GPU music model, ~5 GB). Generated, not composed; less control over hit points than a coded score.
- No pedalboard/DawDreamer agent repos turned up in GitHub search. Spotify's `pedalboard` (Python VST/effects host) remains a sensible mastering/effects stage for a numpy or sample-based score, but I found no published Claude workflow built on it.

---

## E. Anthropic's own skills (anthropics/skills, ★210,115)
- https://github.com/anthropics/skills — creative skills present: `algorithmic-art` (p5.js, seeded randomness; writes an "algorithmic philosophy" first, then expresses it in code), `canvas-design` (design philosophy → PNG/PDF, "90% visual, 10% essential text"), `slack-gif-creator` (PIL frame builder with size/fps/colour constraints and validators), `frontend-design` (avoid templated defaults, ground the design in the subject), `theme-factory`, `brand-guidelines`, `web-artifacts-builder`, `webapp-testing` (Playwright).
- Nothing video-, audio- or 3D-specific. Useful patterns: "write a philosophy/brief before making", seeded determinism, and validators that enforce platform constraints.

---

## F. AI ad-creative pipelines (generative-video based) — honest note
- OpenMontageInc/OpenMontage — ★89,945, pushed 2026-12-18. https://github.com/OpenMontageInc/OpenMontage — agent video production system: reference-video analysis, 2–3 concepts with cost estimates, storyboard contact-sheet approval gate before asset generation ("Backlot"). Good process ideas (approve stills before spending); output depends on generative providers.
- PaperBoardOfficial/taketwo — ★0. https://github.com/PaperBoardOfficial/taketwo — UGC/presenter 9:16 ads with Seedance/Kling, ElevenLabs, FFmpeg captions; budget gates.
- mrpaidsocial/ray-3.2-ad-generator — ★6. https://github.com/mrpaidsocial/ray-3.2-ad-generator — Luma ray-3.2/uni-1 + ElevenLabs + HyperFrames supers; "cinematic-ad" 15 s for ~$4.15; uploads Meta ads as paused. Funnel/affiliate repo.
- talsiach/take-one — ★563. https://github.com/talsiach/take-one — idea→script→visuals→voice→music→edit→review; notes plainly that code "can't make a real-looking person, a real place, a camera moving through a scene or a human voice". Affiliate links.
- Others seen: Xabilimon1/reeljet, iliyanivanovmp-stack/seedance-ugc-ad-generator, mesmerlord/admakeai-claude-plugin (0–11 stars).
- Verdict: these are mostly wrappers around paid video models with affiliate funnels. For pharma-adjacent ads with exact prices and text, generative video is the wrong core: text and product shape drift. Their useful parts are cost gates, paused-upload safety and approval gates.

---

## G. Claude-made films with published source (quality references)
- JohnHeibel/PDoomVideo — ★3,125. https://github.com/JohnHeibel/PDoomVideo — full music video generated by Claude Opus 5.5 in Claude Code (p5.js + p5.brush, headless Chrome, ffmpeg, 4 workers, resumable). Opus wrote `STORYBOARD.md` and an `ANIMATION_GUIDE.md` to brief parallel subagents, one chapter each. Two generations; the second came after telling it to make every scene transition into the next. Follow-up base: JohnHeibel/ClaudeAnimationBase (★3.7k).
- ledbetterljoshua/functional-emotions-video (★84) — painted music video by Claude Opus 5.5 with a custom GPU brushstroke renderer and 7 parallel chapter agents (from the awesome index).
- Lesson: storyboard + style guide written first, then parallel agents per section, then a transitions pass. Applicable to producing three aspect ratios and two ads.

---

## Cross-cutting lessons to apply to our two ads

1. **Determinism contract** (every serious repo): frame = f(t), `t = frame/fps`, seeded PRNG, no rAF/Date/Math.random/CSS transitions in capture; wait for fonts, textures, HDRs and shader compile before frame 0; pin Chrome, viewport and DPR; lossless PNG (or 16-bit) master, encode once at the end. Headless three.js needs an ANGLE/GPU GL path; probe for black frames and fall back to software.
2. **Photoreal glass in three.js**: render in linear HDR with an HDR environment; accumulate jittered sub-frames per output frame for AA, DOF, soft shadows and motion blur (reel); light linking / separate rim lights so glossy floors don't blotch (claude-video-kit); macro shots need the most geometric detail; don't move a long lens fast; no 3D text, rasterise HTML text at output resolution.
3. **Look first, then motion**: approve 3–4 style stills per aspect ratio before animating (howseen, remi-kailli, OpenMontage). Budget several look iterations.
4. **Motion numbers** (motionmaxxing): ~10-frame moves, decelerate in / accelerate out, arrive from oversize, transforms over fades, cut on motion, no dead frames, 0.6–1.4 s end hold, no page chrome.
5. **One cue sheet drives picture, music and SFX** (Mort1d, adkit, soundexpert): scene lengths in bars, every hit a named cue on the grid, each sound with a written meaning, weighted spotting, few designed hits, variations on repeats, ducking, −14 LUFS integrated / ≤ −1 dBTP for social (Meta normalises; keep headroom).
6. **Music quality**: avoid bare oscillators/Tone.js presets; use real-instrument CC0 samples or carefully layered synthesis with saturation, filtering and real reverb; longer varied patterns; find the drop by band energy and place it on the key frame.
7. **Automated gates** (agent-video-bench, motionmaxxing, adkit, reel): identical hash on re-render, temporal variance, ffprobe contract, text-size minimums, safe zones per aspect ratio, loudness/true peak, contact sheet and motion strip for review. Vision models are weak judges of motion: add numeric probes (pops, one-frame flashes).
8. **Human taste stays in the loop**: every honest repo says the best fixes came from director notes. Plan explicit review checkpoints.

## Sources opened (besides the repo URLs above)
- https://www.remotion.dev/docs/three
- https://www.remotion.dev/docs/agents/skills (via search summary)
- https://www.mindstudio.ai/blog/claude-blender-mcp-60-percent-tokens-donut-test-results
- https://visions.joaoqueiros.com/blog/claude-three-js-premium-3d-motion-graphics-shaders-workflow/
- https://kennethreitz.org/essays/2026-03-29-numpy_as_synth_engine.md
- https://hn.jakechampion.name/reader/https://beats.softwaresoftware.dev/
- https://agentskillshub.top/best/claude-video-skills/ (results table as reproduced in the awesome-claude-video-skills README)
