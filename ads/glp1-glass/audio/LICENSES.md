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
