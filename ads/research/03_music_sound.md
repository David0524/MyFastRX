# 03 — Music and sound for the two Meta ads: toolchain, sources, production plan

Researched 2026-12-20. Every licence below was read on the source page (or in the Debian copyright file or the repo's LICENSE). Where I could not confirm something, the text says so. Feasibility checks were run in this container (Ubuntu 24.04.5, Python 3.13.18, Node 22, ffmpeg 6.1.1, 4 CPUs, 15 GB RAM, about 54 GB free disk, no DISPLAY, no GPU).

---

## 0. Executive recommendation

**Why the past music sounded cheap.** Two things caused it. First, every instrument was synthesised from scratch in numpy or Node (sine and FM tones, noise drums, Karplus-Strong bass). Second, a self-imposed rule allowed "no melody between ~300 and 3500 Hz" (`glp1-glass/audio_sources.txt`). That rule takes out the frequency range where warmth, groove and hook live. Commercial ad music is made as "mini records": real recorded or sampled instruments, production-grade synths and proper bus processing ([Muse by Clios, J Bonilla](https://musebyclios.com/?p=43884)). The fix is to stop synthesising acoustic sounds by hand and to render with real tools:

**Toolchain (all headless, all usable from Python on this box):**

| Layer | Tool | Why | Licence and effect on our audio |
|---|---|---|---|
| Composition / arrangement | Python + `pretty_midi`/`mido` (MIDI as data), one timeline file shared with the video (beats → frames) | MIDI-first means every note is editable and synced to cuts | MIT. No effect on output |
| Synths (pluck, supersaw, pads, bass, 808, leads, FX risers) | **Surge XT 1.3.4**. Path A: **`surgepy`** (official pybind module, built from source, headless by design: `createSurge`, `loadPatch`, `playNote`, `releaseNote`, `processMultiBlock`, `setParamVal`). Path B: the Surge XT **VST3 inside Spotify `pedalboard`** | Production-grade open synth with hundreds of factory patches | GPL-3.0. Surge FAQ: "GPL3 does not constrain your use of Surge XT in your music in any way … you own it" ([FAQ](https://surge-synth-team.org/surge-xt/faq/)) |
| Sampled instruments (guitar, bass guitar, piano, mallets, percussion, strings) | **sfizz** (`sfizz_render --sfz X --midi Y --wav Z`, built from source) plus a small custom Python one-shot sampler for drums | Real recordings with velocity layers and round robins | sfizz is BSD-2-Clause |
| FX and mix processing | **pedalboard 0.9.26** (Compressor, Limiter, Peak/Shelf/HP/LP filters, Distortion, Chorus, Delay, Convolution, Gain) + **Dragonfly Hall/Plate/Room Reverb VST3** (apt `dragonfly-reverb-vst3`) in place of pedalboard's Freeverb. Sidechain and ducking written in numpy (envelope follower) | pedalboard's built-in Reverb is "a simple stereo reverb based on the Freeverb algorithm" ([docs](https://spotify.github.io/pedalboard/reference/pedalboard.html)). Dragonfly is a far better algorithmic reverb | pedalboard GPL-3.0, Dragonfly GPL-3.0. Neither affects audio output (we don't distribute the software) |
| Loudness / QC | `pyloudnorm` + `ffmpeg -af ebur128=peak=true` (true peak), optional `matchering 2.0.6` (reference-based mastering) | Objective checks, since no human ears are in the loop | MIT / LGPL / GPL-3.0 |

**Verified here today:** `pip install pedalboard` (0.9.26 wheel) worked. With **no X display**, pedalboard loaded `DragonflyHallReverb.vst3` (extracted from the apt .deb without installing it system-wide), listed its 20 parameters and processed audio. So **headless VST3 hosting works in this container**. I did **not** download Surge XT: the `surge-xt-linux-x64-1.3.4.deb` is 223 MB, over the "no big downloads" limit. Its headless load is therefore the first thing to test (section 1.3), and there are two fallbacks.

**Sample and SFX sources (cleanest licences first):**
- **CC0 (no attribution, no restrictions):**
  - Karoryfer: Big Rusty / Unruly drums, Frankensnare, Black And Blue Basses, Big Little Bass, Black And Green Guitars, Shinyguitar, Osiris Piano, Caveman Cosmonaut.
  - Versilian: **VCSL** (claps, tambourines, shakers, cowbell, glockenspiel, vibraphone, marimba, pianos), **VSCO 2 CE** (strings, brass, winds) and **Virtuosity Drums**.
  - FreePats **Upright Piano KW**.
  - **Wyzowl SFX Kit** (320 SFX, 67 MB, each with a sync point and level metadata).
  - **Kenney** Interface Sounds (already used on the nad-reel ad).
- **Permissive with a condition:**
  - AVL Drumkits (Black Pearl / Red Zeppelin): CC-BY-SA, but "you are free to distribute or sell any music you create with these kits without attribution".
  - FluidR3_GM and MuseScore_General: MIT, with some parts PD or CC0.
  - 99Sounds: royalty-free, no attribution, but no redistribution.
  - Sonniss GDC bundles: commercial use with no attribution, no AI training, and huge downloads.
- **Avoid for paid ads:**
  - Salamander Grand Piano: **CC-BY 3.0, so attribution is required**. The archive.org item and FreePats both list CC-BY 3.0, and I found no evidence of the claimed 2022 public-domain relicence.
  - jRhodes3c/3d: NC licences.
  - Spitfire LABS: royalty-free, but it needs Spitfire's proprietary Win/Mac plugin, so it can't run here.
  - GeneralUser GS: its licence allows commercial music, but the author says he "cannot be 100% sure where all of the samples originated".

**Production approach (summary, details in section 3):**
- **Video 1 (UGC, "$58 a month?!")**
  - Warm, organic indie-pop/neo-soul groove at **100 BPM** (one beat = 18 frames at 30 fps).
  - Instruments: real muted and clean electric guitar (Karoryfer), soft sampled kick, VCSL claps or snaps and shaker, warm bass with parallel saturation, and one Surge pluck motif.
  - The bed **ducks dynamically from the actual VO stem**: broadband −8 to −12 dB, plus an extra −3 to −5 dB in the 1–4 kHz band. Don't ban mid-range content outright.
  - A small "lift" lands on the reveal line: a filter opens, a tambourine comes in, and there is a one-bar fill.
  - Ends on a **button**: a tonic hit plus a short tail.
- **Video 2 (premium kinetic)**
  - House-pop / future-bass hybrid at **120 BPM** (beat = 15 frames, bar = 60 frames at 30 fps, so every cut lands on a whole frame).
  - **Frame 1 is the downbeat of the drop**, with no intro. A layered impact sits on frame 0: sub-drop, transient, reverse-cymbal tail and the full chorus.
  - Three benefit hits fall on bar or half-bar boundaries. Each one gets a whoosh whose sync point is the cut, a pop or impact as the text lands, and a stab in the music.
  - A riser leads into the end card. The end card gets a tonic "button" chord plus a logo sting, with a reverb tail lasting 3 s or more.
- **Master:** about **−14 LUFS integrated, ≤ −1 dBTP** for Video 2. Video 1 is dialogue-anchored at −16 LUFS / −1.5 dBTP, which matches the current `mix_v8.sh` and is still fine.
  - Meta has published no LUFS target. Reels and Stories use xHE-AAC with client-side loudness normalisation ([Meta Engineering](https://engineering.fb.com/2023/04/11/video-engineering/high-quality-audio-xhe-aac-codec-meta/)), so pushing the master hotter does not make it louder in the feed.
- **Phone translation:**
  - Keep everything below 120 Hz mono.
  - Add parallel saturation on bass and kick so 200–400 Hz harmonics carry the low end (missing-fundamental effect).
  - QC every render through a "phone speaker" filter (HPF about 300 Hz, LPF about 10 kHz, summed to mono).

---

## 1. Rendering tools: what actually works headless on Linux x86_64

### 1.1 Feasibility checks run in this container

```
python3 --version                        -> Python 3.13.18
pip index versions pedalboard            -> 0.9.26
pip index versions dawdreamer            -> 0.9.0
pip index versions surgepy               -> ERROR: No matching distribution (not on PyPI; build from source)
pip index versions pyfluidsynth          -> 1.4.0
pip index versions matchering/pyloudnorm -> 2.0.6 / 0.2.0
pip: pretty_midi 0.2.11.post0, mido 1.3.3, librosa 1.1.0, soundfile 0.14.0, pyrubberband 0.4.0 all available
apt (after apt-get update):
  fluidsynth 2.3.4            csound 6.18.1             supercollider-server 3.13.0
  dragonfly-reverb-vst3 3.2.10 (715 kB)  lsp-plugins-vst3 1.2.16  x42-plugins (LV2 only)
  zam-plugins  calf-plugins (LV2)  geonkick 2.10.2 (LV2 only)  drumgizmo 0.9.20  hydrogen
  carla 2.5.8 (plugin host)    sonic-pi 3.2.2
  fluid-soundfont-gm (FluidR3, 145 MB installed)  musescore-general-soundfont(-lossless)  timgm6mb-soundfont
  NOT in apt: sfizz, surge-xt, vital/vitalium, dexed, odin2, obxd
```

**Headless VST3 test (pass).** I created a scratch venv and ran `pip install pedalboard mido numpy`. I extracted `dragonfly-reverb-vst3` with `apt-get download` + `dpkg-deb -x` (no system install). Then:
```
VST3Plugin instrument: False params: 20
['buffer_size_frames','sample_rate_frames','dry_level','early_level','late_level','size_m','width','predelay_ms',...]
rendered (2, 48000)
```
DISPLAY was empty, so pedalboard can host DPF/JUCE-style VST3 effects with no X server.

**LSP VST3 test (fail, inconclusive).** Loaded from an extracted .deb, the LSP shell plugin segfaulted. It depends on `lsp-plugins-r3d-glx`, which I did not install. Don't rely on LSP. pedalboard's built-ins + Dragonfly + numpy cover what we need.

### 1.2 Tool-by-tool verdict

| Tool | Headless Linux via pip/apt? | Quality ceiling | Verdict |
|---|---|---|---|
| **Spotify pedalboard** 0.9.26 | Yes: manylinux x86_64 wheel (needs AVX), verified above. Hosts VST3 instruments since v0.7.4: `inst([mido msgs], duration=, sample_rate=)` ([README](https://raw.githubusercontent.com/spotify/pedalboard/master/README.md), [API](https://spotify.github.io/pedalboard/reference/pedalboard.html)). GPL-3.0. AU is macOS-only | As good as the plugins it hosts | **Use** as the FX host and as a possible Surge host |
| **Surge XT** (synth) | Not on apt or PyPI. Official deb is 223 MB: `https://github.com/surge-synthesizer/releases-xt/releases/download/1.3.4/surge-xt-linux-x64-1.3.4.deb`. **surgepy** builds from source: `cmake -Bignore/bpy -DSURGE_BUILD_PYTHON_BINDINGS=ON -DCMAKE_BUILD_TYPE=Release && cmake --build ignore/bpy --target surgepy` ([surge README](https://raw.githubusercontent.com/surge-synthesizer/surge/main/README.md)). Build deps: `build-essential cmake libcairo-dev libxkbcommon-x11-dev libxkbcommon-dev libxcb-cursor-dev libxcb-keysyms1-dev libxcb-util-dev libxrandr-dev libxinerama-dev libxcursor-dev libasound2-dev libjack-jackd2-dev`. Bound methods I confirmed in `surgepy.cpp`: `createSurge, loadPatch, savePatch, playNote, releaseNote, pitchBend, channelController, process, processMultiBlock, getOutput, setParamVal, getParamVal, getFactoryDataPath, loadWavetable` | High: modern pop and EDM sounds (supersaw, plucks, pads, FM keys, basses, drums), with many factory patches | **Primary synth** |
| **DawDreamer** 0.9.0 | pip wheel for Linux x86_64/aarch64, Python 3.11–3.14. VST hosting + **Faust** + MIDI graph, `add_midi_note(note, vel, start_s, dur_s)` ([repo](https://github.com/DBraun/DawDreamer), [Plugin Processor wiki](https://github.com/DBraun/DawDreamer/wiki/Plugin-Processor)). GPL-3.0. The compatibility wiki has no per-plugin list | Same as its plugins. Faust gives great DSP building blocks (e.g. zita reverb) | **Optional**. Use it if pedalboard trips on a plugin, or for Faust-designed SFX |
| **sfizz** (SFZ player) | Not in apt or PyPI. Linux builds are said to be on openSUSE OBS, but I could not confirm an xUbuntu_24.04 target (404s). Build from source. The `sfizz_render` CLI renders "a MIDI file as a WAV file using an SFZ instrument" (`--sfz --wav --midi`, `-b` blocksize, `-s` samplerate) ([man page](https://man.archlinux.org/man/sfizz_render.1.en), [repo](https://github.com/sfztools/sfizz)). BSD-2-Clause | Exactly as good as the samples | **Use** for guitars, basses, pianos and mallets (Karoryfer/VCSL SFZ) |
| **FluidSynth** + SoundFonts | `apt install fluidsynth`, `pip install pyfluidsynth`. FluidR3 and MuseScore_General are in apt | General MIDI banks sound "General MIDI": usable for orchestral filler, **dated for pop** | **Fallback only**. This is exactly what the GitHub "Claude music" skills use, and it's the trap to avoid |
| **Csound / SuperCollider** | Both in apt, scriptable headless (`csound -o out.wav`, `scsynth` NRT mode) | Powerful DSP, but you still design every sound yourself, so it repeats past failures for instruments | Not needed. Maybe for bespoke SFX |
| **Strudel / Tidal** | Strudel is a browser live-coding tool, AGPL-3.0. The FAQ says "the music you make with it is your own" and has an "export" tab ([FAQ](https://strudel.cc/learn/faq/)). MCP servers drive it through Playwright and record live audio ([live-coding-music-mcp](https://github.com/williamzujkowski/live-coding-music-mcp), 259★, Beta) | Loop or groove-centric. Default sample banks' licences aren't stated in the FAQ. Real-time capture, not frame-accurate offline render | **Not for delivery**. Fine for sketching grooves |
| Vital / Dexed / Odin2 / OB-Xd | None in Ubuntu 24.04 apt. Vital needs an account download | — | Skip. Surge XT covers this ground |
| Carla | apt, can host LV2/VST headless | Would unlock LV2 (x42 AVL drums, Calf) | Not needed |

### 1.3 First task for the build agent: Surge smoke test (about 15 min)
1. `curl -LO …/surge-xt-linux-x64-1.3.4.deb && dpkg-deb -x … surge/` (no system install is needed for VST3). Then `pedalboard.load_plugin("surge/usr/lib/vst3/Surge XT.vst3")`, check `is_instrument`, and render a C-major chord with mido messages.
2. If it hangs or needs X, retry under `xvfb-run -a` (`apt install xvfb`). That is a common fix for JUCE plugins.
3. Patch selection in VST3 mode: program changes don't reach VST3 plugins ([Ardour thread](https://discourse.ardour.org/t/surge-xt-midi-program-changes-for-live-performance-linux/111176)). Set parameters, use `raw_state`, or load presets. Path B can therefore get fiddly.
4. **If loading patches by name matters, prefer surgepy.** `loadPatch("…/patches_factory/Plucks/…fxp")` gives direct parameter and modulation access. A full build is probably 10–20 min on 4 cores. The [turian/surge-python Docker image](https://hub.docker.com/r/turian/surge-python) shows surgepy rendering "all patches with all notes" headlessly.

---

## 2. Instrument, sample and SFX sources (licences verified)

### 2.1 Recommended (CC0, no attribution, commercial OK)

| Source | What it's for in these ads | Licence (verified where) | Download / size |
|---|---|---|---|
| **Karoryfer free libraries** | Big Rusty Drums, Unruly Drums (kick and snare layers), Frankensnare (snare transients), The Hat With The Phat (hats/rides), Black And Blue Basses and Big Little Bass (bass guitar), Black And Green Guitars and Shinyguitar (clean and muted electric guitar), Osiris Piano, Caveman Cosmonaut (80s analog keys), String Cyborgs (synth) | "Creative Commons Zero" for all free libraries except Marie Ork ([shop.karoryfer.com/pages/free-samples](https://shop.karoryfer.com/pages/free-samples)) | Hosted on `github.com/sfzinstruments/...` releases (no login). Sizes I measured: Big Rusty 620 MB, Unruly 676 MB, Frankensnare 366 MB, Black&Blue Basses 1.0 GB, Big Little Bass 264 MB, Black&Green Guitars 482 MB, Shinyguitar 368 MB, Osiris Piano 459 MB, Caveman Cosmonaut 98 MB |
| **VCSL** (Versilian Community Sample Library) | **Claps**, tambourines, triangles, cowbell, cajon, glockenspiel, vibraphone, marimba, grand and upright pianos | "Creative Commons 0 … no royalties, no credit required" ([versilian-studios.com/vcsl](https://versilian-studios.com/vcsl/)) | About 5 GB total, SFZ. Use `git` sparse checkout of the `sfz` branch for single folders: https://github.com/sgossner/VCSL/tree/sfz |
| **VSCO 2 Community Edition** | String swells and stabs, brass hits for Video 2's end card | CC0 ([versilian-studios.com/vsco-community](https://versilian-studios.com/vsco-community/)) | SFZ: https://github.com/sgossner/VSCO-2-CE/releases ("3 GB of samples") |
| **Virtuosity Drums** | Jazzy kit + GM percussion | CC0 (Karoryfer page + sfzinstruments drums list) | 1.23 GB |
| **Upright Piano KW** (FreePats) | Light piano for Video 1 | "Creative Commons CC0 1.0" ([FreePats](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html)) | SFZ+FLAC 33 MB |
| **Minifreak Pads / Wavestate Pads** (drolez) | Modern pads | Listed as CC0-1.0 on [sfzinstruments synths](https://sfzinstruments.github.io/synthesizers/). I did not open the drolez page itself; check before use | — |
| **Wyzowl SFX Kit** v1.0.0 | **All the kinetic-type SFX**: whooshes (9), swishes/zips, reverse whooshes, risers/fallers (12), impacts (12), cinematic hits (8), booms/sub drops/808s (15), pops (9), interface clicks (36), shimmers, logo stings (14), money (till, coins), data count-ups | CC0 1.0 (LICENSE file + README). WAV 48 kHz/24-bit, true peak ≤ −3 dBTP, trimmed. `sounds.json` gives each sound's **sync point**, `under_voiceover_db` and layering partners. The README says the sounds were "synthesised by code … created with Claude … every one was listened to and approved" | https://github.com/wyzowl/sfx-kit (raw files fetched fine from here; the github.com HTML page returned 403 to curl), also on Hugging Face `wyzowl/sfx-kit`. 67 MB |
| **Kenney Interface Sounds** | UI ticks, clicks | CC0 (asset page). Already used in `nad-reel/audio_sources.txt` | Direct zip URL is in that file |

### 2.2 Usable with care

| Source | Licence fact | Note |
|---|---|---|
| **AVL Drumkits** (Black Pearl, Red Zeppelin) | CC-BY-SA 3.0, **but** "You are free to distribute or sell any music you create with these kits without attribution" ([bandshed.net/avldrumkits](https://www.bandshed.net/avldrumkits/)). SFZ, SF2, Hydrogen, LV2 (x42-avldrums in apt `x42-plugins`) | Fine for music. Keep a copy of the licence page |
| **FluidR3_GM** | MIT (Debian copyright: "I hereby release Fluid under the MIT license") | apt `fluid-soundfont-gm` |
| **MuseScore_General** | "MIT, parts PD or CC0" (Debian copyright: MDL drumline CC0, Splendid Grand PD, VSCO strings CC0) | apt `musescore-general-soundfont-lossless` |
| **GeneralUser GS** 2.0.3 | "use … without restriction for your own music creation, private or commercial", but provenance is uncertain per the author | Avoid for paid ads |
| **99Sounds** | "royalty-free for personal and commercial projects", attribution optional, no redistribution ([licence](https://99sounds.org/license/)) | Needs a browser download |
| **Sonniss #GameAudioGDC** | Commercial use "without attribution", sync to "audio and visual projects", **no AI training**, no redistribution as SFX ([licence v2.0](https://sonniss.com/gdc-bundle-license/)) | Parts are multi-GB zips (2024 bundle is 23.5 GB in 9 parts) ([bundles page](https://sonniss.com/gameaudiogdc)). Overkill now that the Wyzowl kit exists |
| **Freesound CC0** | CC0 allows commercial use, "can't claim you are the author" ([FAQ](https://freesound.org/help/faq/)) | Downloads need a login (OAuth2 for originals). Filter licence = CC0 only. CC-BY and CC-BY-NC are traps |
| **Pixabay audio** | Free, no attribution, no standalone redistribution ([summary](https://pixabay.com/service/license-summary/)) | Unclear on ads and Content ID. Not recommended |

### 2.3 Avoid
- **Salamander Grand Piano / Drumkit:** CC-BY 3.0 and CC-BY-SA 3.0 ([archive.org piano](https://archive.org/details/SalamanderGrandPianoV3), [drums](https://archive.org/details/SalamanderDrumkit), [FreePats](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html)). Hilbricht's list claims a 2022 public-domain update, but neither archive.org nor FreePats shows it, so treat it as attribution-required.
- **jRhodes3c/3d:** CC-BY-NC. **Greg Sullivan E-Pianos:** CC-BY-3.0 (attribution). [sfzinstruments pianos](https://sfzinstruments.github.io/pianos/).
- **Spitfire LABS:** royalty-free for recordings ([Spitfire support](https://support.spitfireaudio.com/en/articles/11815239-are-spitfire-audio-sample-libraries-royalty-free-and-can-i-use-them-on-commercial-recordings)), but it only runs in Spitfire's proprietary Win/Mac plugin, so it can't be hosted here.
- **Decent Samples libraries:** the licence varies per library and needs the proprietary Decent Sampler. Not evaluated further.
- No CC0 808/909 one-shot pack turned up. MusicRadar SampleRadar and similar packs don't state a licence. **Make electronic drums in Surge XT, or layer synthesised kick bodies with CC0 acoustic transients.**

---

## 3. Production craft for 15–20 s ad music

### 3.1 What the references say
- **Make it a "mini record", not commercial music.** Strong chords and melodies "fall flat" without production detail. Avoid "bad library music". Test: would you play it for discerning friends? ([Muse by Clios](https://musebyclios.com/?p=43884))
- **Clichés to avoid.** The ukulele + whistle + finger-snap + hand-clap "corporate" formula became standard because bright, light instruments sit outside a narrator's range. The complaint is "cheap sample-based sound" and interchangeable feel ([Chronogram](https://www.chronogram.com/resource-guide/overused-stock-music-video/); stock listings, e.g. [PremiumBeat "Shiny Happy Whistle"](https://www.premiumbeat.com/sv/royalty-free-tracks/shiny-happy-whistle)). Also avoid "uplifting corporate" pizzicato-plus-glock and generic EDM supersaw-only drops.
- **Category references.**
  - Ro's GLP-1 Super Bowl spot chose Sleigh Bells' "Riot Rhythm" to "immediately command attention", with steps and cuts that "move with the song" ([Ro](https://ro.co/perspectives/making-of-super-bowl-ad/), [Adweek](https://www.adweek.com/brand-marketing/ros-super-bowl-debut-with-serena-williams-tackles-glp-1-stigma/)). Lesson: bold, distorted drums and attitude, synced cuts.
  - Hims & Hers used "This Is America" ([Quartz](https://qz.com/hims-hers-compounded-semaglutide-ozempic-wegovy-1851759350)): tension, not happy-clappy.
  - TikTok data: recognisable-sounding music outperforms generic instrumentals ([WARC](https://www.warc.com/content/feed/tiktok-insights-on-the-effect-of-music-in-ads/en-GB/6561)). Our original must sound like a real record.
  - A vendor rule of thumb: above 120 BPM for fast cuts, below 100 for narrative ([TikAdSuite](https://tikadsuite.com/blog/best-music-for-tiktok-ads/)). That's a heuristic, not research.
- **Short-form structure.** Ad composers plan the cut length from the start and pick tempo for the groove ([Sound on Sound](https://www.soundonsound.com/techniques/library-work)). For 15–20 s, that means no intro, the hook in bar 1, one change of energy, and a button ending (a final accented tonic hit plus tail, not a fade).

### 3.2 Frame-locked tempo maths (30 fps)
| BPM | frames/beat | frames/bar | Use |
|---|---|---|---|
| 100 | 18 | 72 | Video 1 (relaxed, talky) |
| 112.5 | 16 | 64 | alt |
| 120 | 15 | 60 | **Video 2** (every cut lands on a whole frame) |
| 128 | 14.06 | — | avoid: drifts against frames |

Put the beat grid in the same timeline module the video uses, so MIDI, SFX and cuts come from one source of truth.

### 3.3 Video 1: UGC "Wait… $58 a month?!" (dialogue-led bed)
- **Style:** warm modern indie-pop / neo-soul lite at 100 BPM, major key, gentle swing (about 54–56% 16th swing).
- **Palette (all real or production-grade):**
  - Karoryfer clean or muted electric guitar: two-bar chord riff with offbeat chops.
  - Big Little Bass or Black&Blue bass: round, with parallel saturation for phones.
  - Soft sampled kick (Unruly/Big Rusty, low-passed and compressed).
  - VCSL clap layered with a snap on 2 and 4, at low level.
  - VCSL shaker or tambourine 16ths.
  - One Surge XT soft pluck or Rhodes-style FM keys motif (3–4 notes) as the "hook". Place it in the gaps between phrases, not under words.
- **Arrangement (about 15–20 s):**
  - Bar 1, frame 0: groove already playing, no fade-in.
  - Through the setup lines: guitar + bass + light percussion.
  - On "$58 a month?!": one-bar lift. Low-pass opens, tambourine enters, a small reverse swell lands on the reaction, and the pluck hook plays once in the pause after the line.
  - End: button. Tonic chord stab + kick, then a 1–1.5 s tail under the CTA.
- **Mix under voice:**
  - Duck from the real VO stem with an envelope follower: attack about 30–60 ms, release about 250–400 ms, depth −8 to −12 dB broadband.
  - Add an extra −3 to −5 dB dip in about 1–4 kHz on the music bus only while speech is present: split into bands with Linkwitz-Riley crossovers and apply more gain reduction to the mid band.
  - Public guidance varies widely (Premiere auto-duck starts at −18 dB, music −18 to −22 dB under dialogue; Epidemic Sound says −3 to −9 dB; BBC says about −4 dB) ([Storyblocks](https://www.storyblocks.com/resources/tutorials/how-to-balance-audio-premiere-pro), [Epidemic](https://epidemicsound.com/blog/how-to-get-the-volume-right-in-your-videos)). The AES literature notes there is no documented standard ([AES](https://www.aes.org/e-lib/browse.cfm?elib=20308)).
  - **Target:** music short-term loudness about 12–16 LU below the dialogue during speech, returning to −6 to −8 LU below in the gaps so the hook is heard.
- **Master:** −16 LUFS integrated, −1.5 dBTP. This is the existing `mix_v8.sh` loudnorm convention and suits dialogue.

### 3.4 Video 2: premium kinetic typography (music-led)
- **Style:** house-pop / future-bass hybrid at 120 BPM, major or Lydian colour, punchy and confident. A reference energy is Sleigh Bells-style weight in the drums, but polished.
- **Palette:**
  - Surge XT: supersaw chord stabs with sidechain pump, future-bass chord swell (filter + pitch bend), 808 or reese-style bass, pluck lead.
  - Drums: layered kick (Surge or synth body + Unruly or Big Rusty transient), VCSL claps ×3 layered and slightly detuned or delayed, open hat from The Hat With The Phat.
  - VSCO 2 brass or string stab on the end card for "premium".
- **Timeline (example, adapt to the edit):**

| Time (s) / frames | Picture | Music | SFX (Wyzowl ids as examples) |
|---|---|---|---|
| 0.000 / f0 | Hard open, headline slams | Downbeat of the full drop (kick + bass + stabs) | `impact-deep-hard` or `cinematic-drum-big` + a sub-drop from `boom-*` + short noise transient; reverse cymbal tail out |
| 2.0 / f60 | Benefit 1 | Bar 2 downbeat, stab accent | `whoosh-fast-*` placed at cut − `sync.at`, then `pop-medium-in` on the text land |
| 4.0 / f120 | Benefit 2 | Drum fill → stab | `swish-medium` / `zip-in-medium`, `impact-light-firm` |
| 6.0 / f180 | Benefit 3 | Stab + 1/8 delay throw | `whoosh-medium-*`, `pop-medium-in`, optional `money-register` for price |
| ~8.0–9.0 | Build to end card | Half-bar filter riser + snare roll, then **1 beat of silence** (the "gap" before the drop is the strongest sync trick) | `riser-1s-soft` (its sync point is its end), `reverse-whoosh-short-soft` into the cut |
| ~9.0 → end (≥3 s) | End card / logo | **Button**: full-band tonic hit (I chord with brass stab), then ring-out (Dragonfly hall, 2.5–3 s decay) | `logo-sting-*` or `shimmer-medium-bright` |

- **Mix:** kick and bass own below 100 Hz (mono). SFX sit 2–4 dB above music at the hit points, and the music ducks 3–4 dB for 150 ms around each SFX (sidechain from the SFX bus). SFX are tuned to the key: pitch-shift the tonal stings with pedalboard `PitchShift` or Rubber Band.
- **Master:** −14 LUFS integrated, ≤ −1.0 dBTP, short-term LUFS during the drop about −10 to −11.

### 3.5 Loudness and delivery
- **Meta publishes no LUFS spec.** Reels and Stories moved to **xHE-AAC**, which brings uploads to "the same target level" via loudness metadata, with the client choosing the target by environment ([Meta Engineering 2023](https://engineering.fb.com/2023/04/11/video-engineering/high-quality-audio-xhe-aac-codec-meta/), [Social Media Today](https://www.socialmediatoday.com/news/meta-updates-audio-encoding-for-reels-and-stories-to-provide-more-volume-co/647414)). Over-limiting buys nothing and costs punch.
- **Practitioner convention:** −14 to −16 LUFS, −1 dBTP ([Artistrack](https://artistrack.com/best-audio-export-settings-for-instagram-reels-tiktok/)). For comparison, Spotify Ads is −16 LUFS ±1.5 / −2 dBTP ([Spotify Ads specs](https://ads.spotify.com/en-IN/ad-experiences/audio-ads-specs)).
- **Delivery:** 48 kHz/24-bit WAV stems (music, SFX, VO) plus the final AAC in the MP4 at 256–320 kbps. Measure the final MP4 with `ffmpeg -i out.mp4 -af ebur128=peak=true -f null -`. True peak can rise after AAC encoding, which is why we leave 1–1.5 dB of headroom.

### 3.6 Phone-speaker translation and mono
- Phones roll off below about 200 Hz, often higher. Generate harmonics with **parallel saturation** on a duplicate bass bus and blend it in; the brain infers the fundamental ([LANDR](https://blog.landr.com/make-bass-audible-phone-speakers), [Waves](https://www.waves.com/tips-for-great-mixes-on-small-speakers), [Sound on Sound](https://www.soundonsound.com/techniques/mixing-mobile)).
- Sum below about 100–120 Hz to mono. Check mono fold-down and the correlation meter ([Waves mono tips](https://www.waves.com/tips-for-mono-compatibility-in-a-stereo-mix)).
- Automated QC per render:
  1. Mono fold-down loudness drop under 1.5 LU.
  2. "Phone sim" (HPF 300 Hz 24 dB/oct, LPF 10 kHz, mono): the bass line must still be audible. Check that energy in 200–500 Hz tracks the bass notes.
  3. Correlation above 0.3 overall.

---

## 4. SFX for kinetic typography

- **Layering anatomy** used by motion and trailer designers:
  - **sub/low** for weight (felt more than heard): sine drop about 80→35 Hz over 300–600 ms.
  - **body/mid punch**: a 100–300 Hz thump or drum.
  - **transient/top**: a 2–8 kHz click or crack, 5–20 ms. It "can sit lower than expected and still read as sharp".
  - **tail**: reverb, reverse cymbal, debris.
  - Compress the body slightly so the transient leads ([Pixflow](https://pixflow.net/blog/sound-effects-layering), [Morphic](https://morphic.com/resources/how-to/how-to-layer-sound-effects), [Ableton trailer impacts](https://www.ableton.com/en/blog/learn-how-to-make-high-impact-sounds-for-movies-and-trailers/), [NI trailer impacts](https://blog.native-instruments.com/5-quick-tips-for-epic-movie-trailer-impacts/)).
- **Whooshes do the motion.** Match whoosh length and filter sweep to the move's duration. Align the whoosh peak with the visual hit; tens of ms are audible ([Krotos](https://krotos.studio/blog/what-is-sound-design-in-video-editing), [Krotos whoosh tutorial](https://sound.krotosaudio.com/?p=1555)). Wyzowl's `fits_seconds` + `sync.at` make this mechanical: `start = event_time − sync.at`.
- **Pops and ticks** for each word or card landing. Use **rising tone steps** for list items (`tone-step-1…5`). Don't put an SFX on every element. Three benefit hits + open + end card is enough; add more only if they're quiet.
- **Code generators:** jsfxr/sfxr/ZzFX are 8-bit flavoured, so skip them. Code-synthesised SFX are fine when they're layered as above and run through real reverb (Dragonfly) and saturation. The Wyzowl kit is itself fully code-synthesised and is the best starting point. Synthesise only custom pieces, e.g. a sub-drop tuned to the track's key.

---

## 5. GitHub: people making music with code or with Claude (honest quality read)

| Repo | What it does | My read |
|---|---|---|
| [sirruf/music-gen-skill](https://github.com/sirruf/music-gen-skill), [tubone24/midi-agent-skill](https://github.com/tubone24/midi-agent-skill), [haocker/write-audio-pro](https://github.com/haocker/write-audio-pro) | Claude or an agent writes MIDI (mido/midiutil) and renders with FluidSynth + GM SoundFont. write-audio-pro adds −14 LUFS mastering and a render report (0★, 10 commits, demo is a slow piano/strings piece) | **GM-bank quality.** Fine for sketches, not broadcast. This is the ceiling of "SoundFont + FluidSynth" |
| [audio-forge-rs/cornwall](https://github.com/audio-forge-rs/cornwall) | Per search snippet: Claude Code orchestrates FluidSynth, plus pedalboard/DawDreamer hosting VST3 | Closest to the architecture recommended here. The repo URL returned 404 when fetched, so it's unverified |
| zhangfeng0423/audio-as-code | "Music framework for AI coding agents", synthesises instruments in code | Same approach as our past attempts (numpy synthesis). Repo 404 when fetched |
| [williamzujkowski/live-coding-music-mcp](https://github.com/williamzujkowski/live-coding-music-mcp) (259★, AGPL), p-poss/dj-claude-plugin, phildougherty strudel-mcp-bridge | Claude drives Strudel.cc in a browser and records audio | Fun and groove-y, but real-time capture and sample-bank licences are unclear. Not for frame-synced paid ads |
| [wyzowl/sfx-kit](https://github.com/wyzowl/sfx-kit) | 320 CC0 SFX "synthesised by code … created with Claude", with sync metadata | Directly useful. The best public evidence that Claude-built audio can be packaged to a professional spec (loudness-matched, trimmed, true peak ≤ −3) |
| [spotify/pedalboard](https://github.com/spotify/pedalboard), [DBraun/DawDreamer](https://github.com/DBraun/DawDreamer) ([ISMIR paper](https://archives.ismir.net/ismir2021/latebreaking/000001.pdf)) | The serious Python audio hosts | Foundation of the recommended toolchain |
| [turian/surge-python](https://hub.docker.com/r/turian/surge-python) | Dockerised surgepy rendering all patches | Proves surgepy headless rendering works |

**Conclusion:** I found no public repo where an agent produces radio-grade pop from code. The gap in all of them is the sound source (GM banks or hand synthesis). Our plan closes that gap with Surge XT, CC0 multisampled real instruments, a real reverb and engineered mixing.

### AI music models (considered, not recommended as primary)
- ACE-Step v1 is Apache-2.0 and v1.5 is MIT ([HF card](https://huggingface.co/ACE-Step/ACE-Step-v1-3.5B), [AMD blog](https://www.amd.com/en/blogs/2026/commercial-grade-ai-music-generation-on-amd-ryzen-ai-and-radeon-ace-step-1-5.html)). Speed claims are for GPUs, and we have none. It's not editable note-by-note for frame sync.
- **Ownership.** The US Copyright Office (Part 2, Jan 2025) says purely AI-generated material isn't copyrightable, while human selection and arrangement can be ([copyright.gov](https://www.copyright.gov/newsnet/2025/1060.html)).
- The same question partly applies to Claude-composed MIDI. The licence-cleanliness side is solid (CC0/MIT/GPL-tool output = no third-party claims). For "owned outright", have a human make and document creative choices: approving variants, hook selection, edits.

---

## 6. Concrete build plan

1. **Setup (about 30 min, about 3 GB):**
   - `pip install pedalboard dawdreamer pretty_midi mido pyloudnorm soundfile scipy librosa matchering` in a venv.
   - `apt install dragonfly-reverb-vst3 fluidsynth xvfb`.
   - Surge XT deb (223 MB) → smoke test (section 1.3). If needed, build surgepy (about 20 min). Build sfizz from source for `sfizz_render`.
   - Download only the needed libraries: Big Little Bass, Black&Green Guitars or Shinyguitar, Unruly Drums, Frankensnare, Hat With The Phat, VCSL (sparse: Claps, Tambourine, Shaker, Glockenspiel), VSCO2 brass, Upright Piano KW, Wyzowl SFX Kit. Keep a `LICENSES/` folder with saved copies of each licence page.
2. **Score as data:** one `timeline.py` holds BPM, the frame grid, sections, VO windows (from the measured VO stem) and SFX events. Write MIDI per instrument from it.
3. **Render stems:** Surge (patch + MIDI) and sfizz (SFZ + MIDI). Drums come from the Python one-shot sampler: velocity layers, round-robin, ±3 ms humanise, per-hit gain jitter.
4. **Mix in Python, per stem:**
   - HPF everything except kick and bass.
   - Pedalboard compressor + EQ, saturation (parallel on the bass), Dragonfly plate on snare and claps, Dragonfly hall send on pads and stabs, delay throws.
   - Sidechain pump (kick → bass/pads) for Video 2.
   - VO-keyed multiband ducking for Video 1.
5. **Master:** gentle bus compression (2:1, about 2 dB GR) → soft clip → limiter → loudness normalise (−14 or −16 LUFS) → TP check. Optionally run `matchering` against a licensed reference track for tonal balance. The reference is used only for analysis and is never shipped.
6. **Objective QC report per render:**
   - LUFS-I and short-term curve, true peak, mono drop, phone-sim spectrum, correlation.
   - Onset alignment of each SFX and stab with the video cut frames (librosa onset detection, tolerance ±1 frame).
   - Music-vs-VO loudness gap during speech.
7. **Variants:** render 2–3 arrangements per video (e.g. guitar-led vs keys-led for V1; house-pop vs future-bass for V2) for the client to pick. A human choosing also strengthens the authorship record.
8. **Document** every source with licence, URL and download date in `audio_sources.txt`, in the format already used in the project.

**Limits to state honestly:** no human ears are in this loop, so QC is metric-based plus client review. The Surge headless load and the sfizz build are untested here and could need `xvfb-run` or a source build. The Salamander public-domain claim is unconfirmed, so don't use it.
