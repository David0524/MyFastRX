# Music and sound plan: price-drop ads (Dec 20, 2026)

Status: toolchain built and proven headless; instrument showcase + six original sketches (three per video) rendered,
measured and sent to the client for a pick. Final sync waits for the animatic timeline (all sync points are
parameters). Research behind every choice: `../research/03_music_sound.md`, `../research/04_ai_built_ad_repos.md`.

## 1. Why this sounds different from the past beds
Past beds (`tools/music-upbeat.py`, `tools/music-pop.py`) synthesised every instrument from sine/FM/noise in numpy,
with a rule that kept melody out of 300-3500 Hz. That is why they read as "demo". Now:
- **Real recorded instruments** (CC0 multisamples: Karoryfer drums/basses/guitars, Versilian pianos, mallets,
  claps, shakers, brass), played note by note with velocity layers, round robins and multi-mic kits.
- **A production synth** (Surge XT, 1,000+ factory patches) for plucks, supersaws, pads, subs, EP.
- **Real mixing**: per-part EQ/compression/saturation, buses, Dragonfly plate/hall/room reverbs, tempo delays,
  kick-keyed sidechain pump, SFX-keyed dips, VO-keyed multiband ducking (Video 1), glue compression, soft clip,
  4x-oversampled true-peak limiter, loudness normalisation.
- **Measured listening** (no ears in the loop): loudness, true peak, stereo/mono, tonal balance vs a pop reference
  tilt, phone-speaker simulation, under-VO gap with a speech proxy, sync accuracy in frames, spectrogram images.

## 2. Toolchain (all in this container, no display)
| Piece | Status | Notes |
|---|---|---|
| Surge XT 1.3.4 VST3 in pedalboard 0.9.26 | **works headless, no Xvfb** | `tools/audio/setup_toolchain.sh` extracts the official .deb. Factory `.fxp` patches load by swapping the patch chunk into the JUCE VST3 state (`engine/surge.py`). Note timing is sample-accurate (onset measured at +6 samples). |
| sfizz | **source build blocked** in this session (auto-mode refused running the cloned build) | Replaced by `engine/sfz.py`, a Python SFZ sampler: includes/defines/ARIA bank vars, CC conditions, multiplicative amplitude CCs with custom curves (mic mixing), round robins, choke groups, release triggers, loops, CC-driven envelopes. Not modelled: SFZ filters/LFOs (we EQ downstream). If wanted, approve `cmake --build` of sfizz (`sfizz_render`) and it can be swapped in per instrument. |
| Dragonfly Hall/Plate/Room VST3 | works headless | `engine/fx.reverb` |
| pyloudnorm, ffmpeg ebur128 | works | both used in QC; MP3 previews re-measured after encoding |
| CC0 libraries (~15 GB) | downloaded, licences verified | `tools/audio/fetch_libs.sh`, `audio/LICENSES.md`; kept out of git |

Calibration done here: every pitched instrument's sounding pitch measured with YIN (`tools/audio/calibrate.py`;
the bass libraries sound an octave below their key names, several Surge patches an octave off), patch behaviour
measured (`tools/audio/audition_surge.py`: attack, sustain, tail, brightness, width), piano brightness compared
(Osiris and Upright KW measured very dark; VCSL Steinway B / Yamaha upright chosen).

## 3. How it works (song = Python data)
```
tools/audio/
  setup_toolchain.sh  fetch_libs.sh            # reproducible setup
  engine/  grid.py (beats <-> seconds <-> frames)  surge.py  sfz.py  instruments.py (calibrated registry)
           theory.py (chords, voice leading, strums, drum grids, humanise)  fx.py  sfxlib.py (Wyzowl + layered impacts)
           mix.py (Song/Part/Sfx -> stems, buses, returns, master)  qc.py (objective checks)
  songs/   showcase.py  v1a_sunlit_guitar.py  v1b_kitchen_keys.py  v1c_bounce.py
           v2a_glass_house.py  v2b_future_bloom.py  v2c_riot_pop.py  common.py (sync defaults, speech proxy, render+QC)
  inspect_render.py (per-bar stem levels, spectrogram PNG)   sync_check.py (hit timing in frames)
```
Run: `python3 tools/audio/songs/v2a_glass_house.py` → `audio/_renders/<name>_master.wav` (48 kHz/24-bit),
`<name>_stems/{drums,bass,music,fx,sfx}.wav`, `_meta.json` (tempo, sync points), `_qc.json`, `.mp3`, `_phone.wav`.
Renders are cached per part (hash of notes + instrument + engine source), a full sketch takes ~10-20 s.

**Sync contract** (frame-locked tempi: 100 BPM = 18 frames/beat, 120 BPM = 15 frames/beat at 30 fps):
- Video 1: `build(lift_beat=4, gap_beats=(4.75, 11, 17.75, 21), button_beat=26)`; dialogue windows in
  `songs/common.py: V1_LINES` (estimates until the VO exists). The hook only plays in the gaps between lines.
- Video 2: `build(sync={'impact': 0, 'price1': 2.5, 'price2': 5.5, 'benefits': [8, 9.5, 11], 'gap': 13.5, 'button': 14, 'end': 18})`
  in seconds. Stabs are written on those beats; SFX are placed by each sound's own sync point (whoosh peak on the
  cut, pop on the land). `sync_check.py` measured every SFX hit within ±1 frame of its sync time (pops and whoosh peaks within ±0.3 frame; impacts start on the frame, their layered peak follows up to 1.2 frames later).

## 4. The sketches (all original compositions; ~17.5 s of music + button tail)
Previews: `audio/previews_2026-12/*.mp3` (192 kbps; WAV masters + stems in `audio/_renders/`, not in git).

**Instrument showcase** (`showcase.mp3`, 32 s, 110 BPM): real kit → + bass guitar → + clean/muted guitars →
+ Steinway + Surge EP → + claps/shaker/tambourine + pluck hook → electronic section (supersaw stabs, sub, pad,
pump, whoosh+pop hits, riser, one-beat gap) → layered impact + piano/brass/saw button with a hall tail.

**Video 1 (UGC, under dialogue; mastered −16 LUFS / −1.5 dBTP as a bed; ducks under the real VO in the final mix)**
- **A "Sunlit Guitar"** (100 BPM, A major, slight swing): clean offbeat guitar chops + muted-guitar riff, finger
  bass, soft kick, clap+sidestick, shaker/tambourine; pluck+glock hook answers in the pauses; A6/9 strum button.
  Most "classic feel-good indie-pop". *Listen for*: does the groove feel sunny but not corporate?
- **B "Kitchen Keys"** (100 BPM, F major, swung): EP alone under the reveal line, then upright piano comping,
  brushed kit, warm bass, finger snaps; vibraphone answers; F6/9 piano button. Warmest and softest; it leaves a
  deliberate pocket at 2-4 kHz for the voice (flagged by the tilt check, intended). *Listen for*: cosy vs sleepy.
- **C "Bounce"** (100 BPM half-time, E major): pluck arpeggio + muted-guitar ostinato from frame 0, then sub bass
  (doubled by real bass for phones), clap+snare on 3, trap-lite hats; marimba answers. Most current/TikTok.
  *Listen for*: modern energy without feeling young/trendy for a 40-50 host.

**Video 2 (premium commercial, music-led; mastered −14 LUFS / −1 dBTP)**, each with: impact on frame 0 (sub tuned
to the key + real kick/tom body + Wyzowl transient + crash), stab + pop on both prices, whoosh+pop+stab on three
benefits, build (rising high-pass, snare roll, riser), one beat of silence, then the button with a reversed real
crash into it, layered impact, and a 4 s ring-out under the end card. The tonic is withheld until the button.
- **A "Glass House"** (house-pop, A major): four-on-the-floor, Steinway piano-house chords doubled by a saw,
  rubbery offbeat bass, offbeat open hats, trumpet+horn stabs on benefits, pluck+glock hook on the prices.
  Bright, premium, confident. The safest pick.
- **B "Future Bloom"** (future bass, D major, half-time): wide chopped supersaw chords with a pitch-bend bloom,
  808 sub, choir-ish synth chops on the prices, big plate snare. Most emotional/modern.
- **C "Riot Pop"** (drum-led, E minor → E major button): big live kit with parallel distortion and room, floor-tom
  drive, triple gang claps, distorted bass riff, power-chord guitar stabs, trumpets+trombones on every hit; flips to
  major on the button. Boldest; closest in attitude to the category's attention-grabbing spots (not to any song).

## 5. Objective QC (from `audio/_renders/*_qc.json`)
| Render | Target | LUFS-I | True peak | PLR | Mono drop (LU) | Corr (all / <150 Hz) | Tilt dev (dB RMS) | Phone loss (LU) | Music under VO (LU) | Flags |
|---|---|---|---|---|---|---|---|---|---|---|
| showcase | -14 | -14.06 | -1.15 | 12.91 | 0.77 | 0.745 / 0.936 | 1.6 | 3.12 |  | none |
| v1a_sunlit_guitar | -16 | -16.01 | -1.65 | 14.36 | 0.18 | 0.918 / 0.994 | 2.24 | 1.82 | 15.41 | none |
| v1b_kitchen_keys | -16 | -16.0 | -2.15 | 13.85 | 0.44 | 0.839 / 0.995 | 4.57 | 3.73 | 15.7 | 2 kHz -6.0, 4 kHz -8.7 (intended voice pocket) |
| v1c_bounce | -16 | -16.03 | -1.65 | 14.38 | 0.36 | 0.892 / 1.0 | 4.15 | 1.67 | 15.68 | 125 Hz -5.9, 250 Hz -7.4 (lean low-mids) |
| v2a_glass_house | -14 | -14.04 | -1.15 | 12.89 | 0.84 | 0.766 / 0.998 | 2.18 | 3.45 |  | none |
| v2b_future_bloom | -14 | -14.01 | -1.15 | 12.86 | 0.93 | 0.738 / 0.999 | 3.0 | 3.36 |  | 8 kHz -5.9 |
| v2c_riot_pop | -14 | -14.03 | -1.15 | 12.88 | 0.63 | 0.804 / 0.953 | 1.4 | 2.98 |  | none |

MP3 previews re-measured after encoding: −14.2…−16.3 LUFS, true peak ≤ −1.0 dBTP.
"Music under VO" = loudness gap between a speech-shaped proxy (−17 LUFS, syllable-modulated, in the script's line
windows) and the ducked bed during speech; target 12-16 LU. Phone loss = loudness lost through a mono
300 Hz-10 kHz small-speaker filter (all ≤ 3.8 LU, so bass lines still read via harmonics).

Fixes these checks drove (examples): showcase drop lost all top end and the button chord was being cut by the
render window → hats added, render tails fixed; Kitchen Keys first measured 12-15 dB dark at 2-8 kHz → instrument
swap after a piano brightness comparison; Bounce had nothing at 100-300 Hz (pure sine sub) → real bass body layer;
its marimba hook sat 8 dB over the bed → rebalanced; Glass House chords sat 10 dB under bass/drums → rebalanced,
and its button sub cut off abruptly → automated fade; Riot Pop's button was quieter than the groove → rebuilt.

**Limits, honestly:** no human listened. The pop tilt reference is an approximation of the ~4-5 dB/oct average
of commercial masters (Pestana et al., AES 2013), not a measured target. The speech proxy is not a real voice.
The click detector is a heuristic (it flags peaky guitar waveforms; every flag was inspected and was a natural
waveform). SFZ filters/LFOs aren't modelled. The client's ears are the real test.

## 6. What happens next
1. **Client picks** one direction per video (or asks for a blend, e.g. V2 "Glass House" chords with "Riot Pop" drums).
   The pick and any change notes are the human creative-selection record.
2. **Lock to the animatic**: pass the measured sync points (cuts, price reveals, benefit cards, gap, button, end
   card) into `build()`; re-run `sync_check.py` (±1 frame).
3. **Video 1**: duck from the real VO stem (`Song.duck_key`) instead of the proxy; re-measure the under-VO gap;
   move the hook phrases into the measured pauses. Master the final dialogue mix at −16 LUFS / −1.5 dBTP.
4. **Video 2**: VO on top with 2-3 dB SFX-keyed and VO-keyed dips; final −14 LUFS / −1 dBTP; check the MP4's AAC
   true peak with `ffmpeg -af ebur128=peak=true`.
5. Deliver per ad: music stem, SFX stem, VO stem, final mix (48 kHz/24-bit) and the AAC in all three aspect ratios
   (same audio).
6. Optional upgrades: approve the sfizz build for full SFZ filter fidelity; tuned glass "clink" SFX for the 3D vials
   (real recorded transient + tonal tail in the key of the cue).

## 7. Updates after the client's picks (Dec 20)
- Picks: V1 "Sunlit Guitar", V2 "Glass House". "I hate the chimes": glockenspiel, bell plucks, shimmer, bright pads,
  tambourine jingle and bright pops removed; hooks moved to warm guitar/piano (V2: piano + soft "Butter" lead).
- V1 locked to the final cut and VO (`tools/audio/songs/v1_final.py`, outputs in `audio/v1_final/`).
- V1 client note "too punchy rather than complementary": rebuilt as a soft bed (`songs/v1a_soft_bed.py`): no kick,
  backbeat, crash, swell or energy lift; fingerpicked guitar with softened attacks, soft upright piano, long round
  bass, warm pad, a quiet shaker; gentle hook answers only in the VO gaps; soft A6/9 button (guitar + piano + pad).

## 8. Self-review against "done right, no shortcuts" (Dec 20)
Fixed:
- Ducking rebuilt broadcast-style (`fx.duck_from_key`): look-ahead (the duck starts ~60 ms before the first
  syllable), hold through word gaps, gain-domain attack/release, S-curve. Fastest gain change measured on the
  real VO: V1 7.7 -> 1.3 dB per 10 ms, V2 2.3 -> 0.7 dB per 10 ms.
- V1 hook answers moved to an un-ducked bus (they only play in pauses): music in the gaps now -22.4 LUFS (was -28.0)
  while staying ~12.8 LU under speech.
- "MIDI" tells removed: `theory.perform` rolls chords by a few ms, varies velocity per note and timing per chord
  (V2 piano 4 -> 40 distinct velocities, saw 3 -> 31, brass identical -> varied); V1 fingerpicking now cycles five
  patterns with same-string choke; hook and button notes varied.
Still open (honest): no human listening yet; the Wyzowl paper/stamp/whoosh SFX are code-synthesised (CC0) rather
than recorded foley; V1 bed is deliberately dark (8 kHz about 9 dB under the pop reference); the review script's
envelope-ratio duck metric is noisy (use the direct gain-curve check instead).

## 9. Recorded foley + per-cue levels (Dec 20)
- Video 2 SFX are now recorded CC0 foley (Kenney RPG foley, StarNinjas page flips, Owlish Media slap + pencil
  scratch; sources and SHA-256 in `audio/LICENSES.md`) plus real drum-kit impacts; no synthesised SFX remain except a
  sine sub under the two big hits. Engine: `tools/audio/engine/foley.py`.
- Found and fixed while doing it: at the timeline's absolute gains, most cues (synthesised or recorded) sat 8-16 dB
  under the music, i.e. inaudible. Each cue is now levelled against the music at its own moment (key hits about
  +2 to +5 dB over the bed, minor ones tucked, the "felt" thud and riser below), measured per cue in the QC JSON;
  placement exact (0.0 frame in isolation; end-synced cues placed by their end).
- V1 bed: a touch of air (guitar and shaker filters opened, 8 kHz high shelf): 8 kHz moved from -9.4 to -6.6 dB vs
  the pop reference, still softer than pop.
