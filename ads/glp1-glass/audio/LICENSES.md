# Audio sources and licences (music and sound for the Dec 2026 price-drop ads)

Checked 2026-12-20, each on its source page and in the licence file shipped inside the download. The libraries
themselves are not in git (`audio/_libs/`, ~15 GB); `tools/audio/fetch_libs.sh` re-downloads exactly these
versions. Every musical note in the sketches is composed in code here (no loops, no phrases from any library,
song, jingle or brand sonic logo); the libraries supply single recorded notes and hits only.

## Sample libraries (all CC0 1.0: commercial use, no attribution, no royalties)

| Library | Used for | Version / download | Licence evidence |
|---|---|---|---|
| Karoryfer **Unruly Drums** | kick, snare, toms, hats, crash/ride (multi-mic), brush kit | v1.100, github.com/sfzinstruments/karoryfer.unruly-drums releases | shop.karoryfer.com/pages/free-samples: "All our free sample libraries are under a Creative Commons Zero license … Only Marie Ork has a different license"; `LICENSE` file = CC0 1.0 |
| Karoryfer **Big Rusty Drums** | punchy kick/snare (Video 2, Bounce), roll | v1.100 | same page; `LICENSE` = CC0 1.0 |
| Karoryfer **The Hat With The Phat** | hi-hats | v1.001 | same page says all free libraries are now CC0. Its older bundled `readme.txt` says "Royalty-free for all commercial and non-commercial use. Copyright 2020 Karoryfer". Either way commercial use is allowed |
| Karoryfer **Frankensnare** | (downloaded; not used in the sketches) | v2.100 | `license` = CC0 1.0 |
| Karoryfer **Big Little Bass** | bass guitar (finger / pick) | v1.000 | `LICENSE` = CC0 1.0 |
| Karoryfer **Black And Blue Basses** | warm bass (Kitchen Keys) | v1.002 | `license` = CC0 1.0 |
| Karoryfer **Black And Green Guitars** | muted guitar, power stabs | v1.000 | `LICENSE` = CC0 1.0 |
| Karoryfer **Shinyguitar** | clean electric guitar | v1.002 | `LICENSE` = CC0 1.0 |
| Karoryfer **Osiris Piano** | (measured too dark; not used in the sketches) | v0.925 | `license` = CC0 1.0 |
| Karoryfer **Caveman Cosmonaut** | (needs CC-driven envelopes our sampler doesn't model; not used) | v1.001 | `LICENSE` = CC0 1.0 |
| Versilian **VCSL** (sfz branch, partial checkout) | claps, shakers, tambourine, vibraphone, marimba, Yamaha upright and Steinway B pianos | github.com/sgossner/VCSL (sfz branch) | versilian-studios.com/vcsl: "This collection is under a Creative Commons 0 (zero) license … no royalties, no credit, no special terms"; README repeats it |
| Versilian **VSCO 2 Community Edition** (SFZ branch: Brass, Strings, Percussion) | trumpet, French horn, trombone staccato; glockenspiel | github.com/sgossner/VSCO-2-CE (SFZ branch) | versilian-studios.com/vsco-community: "under a Creative Commons 0 (i.e. public domain) license"; `LICENSE` = CC0 1.0 |
| FreePats **Upright Piano KW** | (downloaded; replaced by the brighter VCSL Yamaha upright) | SFZ+FLAC 2022-02-21 | freepats.zenvoid.org/Piano/acoustic-grand-piano.html: "Published under the terms of the Creative Commons CC0 1.0 public domain dedication"; `cc0.txt` |
| Wyzowl **SFX Kit** | whooshes, pops, impact transients, risers, shimmers | v1.0.0, github.com/wyzowl/sfx-kit | `LICENSE` = CC0 1.0; `sounds.json`: `"license": "CC0-1.0"`, credit "Not required" |

## Recorded foley for Video 2 (replaces the code-synthesised Wyzowl SFX; all CC0 1.0)
Downloaded 2026-12-20 from OpenGameArt; each page lists "License(s): CC0" (read on the page). Placed in
`audio/_libs/_foley/` by `tools/audio/fetch_libs.sh foley`. Used via `tools/audio/engine/foley.py`.

| Pack | Page / download | Licence evidence | Recorded? | Used files (SHA-256) |
|---|---|---|---|---|
| Kenney, "50 RPG sound effects" | opengameart.org/content/50-rpg-sound-effects · `RPGsounds_Kenney.zip` (sha256 3ae398ad63e293f9c450bda22d5d81c3af69c74df66fc1400f33c012c0bbc231) | page: CC0; `license.txt`: "License (CC0) … You may use these … in personal and commercial projects. Credit … would be nice but is not mandatory." | real object foley (books, leather, cloth) | bookFlip1 fa81ac2f…, bookFlip2 3409042a…, bookFlip3 c85db5dc…, bookClose 81e97653…, bookPlace1 26f3ce60…, bookPlace2 831874e8…, bookPlace3 b1afa711…, dropLeather 097e1d3b…, clothBelt2 d545b1d9… |
| StarNinjas, "10 book page flips" | opengameart.org/content/10-book-page-flips · `book_flips_-_starninjas.zip` (sha256 0ff49c3677ea0e64544aeda3a0aa2ce71ee5d42b266da9e54421252a5ca5f20f) | page: CC0 | yes: "sound effects of me flipping a book's pages" | book_flip.4 4b66e2f2…, book_flip.5 3fd510b2…, book_flip.6 f8ce9310…, book_flip.10 f9244aaf… |
| Owlish Media, "Sound effects pack" | opengameart.org/content/sound-effects-pack · `Owlish Media Sound Effects.zip` | page: CC0 | yes: "sound effects I've recorded over the years" | Impacts/slap2.wav 2b51f0b3f88e2df9a15d367c8864070b386d15a198577c4d7c7a19b3998361e3, Impacts/tap.wav 0802bdebc98e4c596bf0c1654e56f2f66d4d876b9123769525fcec7ff8b241cf (V1), Paper/pencil-scratch-1.wav 391d6c6bd63d4b0de754278993eca2bf0b2ece366c10d22cdcb22480b2ea2ad4 |

Roles: stamp = Owlish hand slap + Kenney book set down + book close; card flicks = Kenney bookFlip3/2 (trimmed);
marker strike = strongest 2-8 kHz stroke of Owlish pencil-scratch-1; soft lands = Kenney bookClose / bookPlace2/1
(low-passed); parcel = Kenney bookPlace1 + dropLeather; whooshes = StarNinjas page flips + Kenney cloth swish;
"felt" thud = Unruly kick (recorded, low-passed) + book close; riser = reversed real crash (Unruly); big hits =
real kick/floor tom/crash (Unruly) + a sine sub. No Wyzowl (synthesised) sounds remain in Video 2. Not used:
BBC RemArc (non-commercial), Freesound (login), kenney.nl direct (refused automated download; same CC0 pack taken
from OpenGameArt instead), packs whose pages don't say they are recordings (swishes, air-whoosh).

### Video 1 soft foley (same CC0 sources; cues in `tools/audio/songs/v1_sfx_cues.json`)
Card land = first ~60 ms of Kenney bookFlip3/bookFlip2 (real page flick), softened; card build = Kenney clothBelt2
(real cloth swish); check marks = Owlish Media Impacts/tap.wav (recorded tap), low-passed. Each set 20-24 dB under
the VO's speech loudness (measured about 23 dB under in `audio/v1_final/v1_final_qc.json`). Vial glass tink: not
used (a glass ting is what the client rejected). Phone tap (16.44 s) = Owlish tap.wav high-passed; dive air swell (peak 17.38 s) = StarNinjas book_flip.10, band-limited; rise whoosh skipped.

## Software (licences cover the tools, not our audio output)

| Tool | Licence | Effect on the music |
|---|---|---|
| Surge XT 1.3.4 (official .deb, VST3, factory patches) | GPL-3.0; factory patches ship with the synth | Surge FAQ: "GPL3 does not constrain your use of Surge XT in your music in any way … you own it" (surge-synth-team.org/surge-xt/faq). The patches we load are sound settings, rendered into our own notes |
| Dragonfly Reverb 3.2.10 (Ubuntu .deb, VST3) | GPL-3.0 | none (effect processing) |
| Spotify pedalboard 0.9.26 | GPL-3.0 | none (host and effects) |
| pyloudnorm, mido, pretty_midi, numpy/scipy, soundfile, ffmpeg | MIT / BSD / LGPL | none |
| Our SFZ sampler + engine (`tools/audio/engine/`) | written here | ours |

## Avoided on purpose
- Salamander Grand Piano / Drumkit: CC-BY / CC-BY-SA (attribution), public-domain claim unconfirmed.
- jRhodes3c/3d (NC), Greg Sullivan E-Pianos (CC-BY), GeneralUser GS (provenance uncertain), Spitfire LABS (no Linux host).
- Freesound / Pixabay audio: not needed; licences vary per file.

## Authorship record
Compositions and arrangements: written as code in `tools/audio/songs/*.py` (chords, melodies, rhythms, mix
decisions). The client's choice among the sketches and any change requests are the human creative selection on
record (see `MUSIC_PLAN_2026-12.md`).
