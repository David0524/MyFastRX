#!/usr/bin/env bash
# Download the CC0 sample libraries used by tools/audio (licences: audio/LICENSES.md). Idempotent.
# Lands in audio/_libs (gitignored, ~4 GB). Usage: tools/audio/fetch_libs.sh [name ...]
set -euo pipefail
HERE="$(cd "$(dirname "$0")/../.." && pwd)"
L="${AUDIO_LIBS:-$HERE/audio/_libs}"; mkdir -p "$L/_dl"
G=https://github.com/sfzinstruments
declare -A ZIP=(
  [big-rusty-drums]=$G/karoryfer.big-rusty-drums/releases/download/v1.100/Big_Rusty_Drums_1100.zip
  [unruly-drums]=$G/karoryfer.unruly-drums/releases/download/v1.100/Unruly_Drums_1100.zip
  [frankensnare]=$G/karoryfer.frankensnare/releases/download/v2.100/Frankensnare_2100.zip
  [hat-with-the-phat]=$G/Karoryfer.TheHatWithThePhat/releases/download/v1.001/The.Hat.With.The.Phat.bank.zip
  [big-little-bass]=$G/karoryfer.big-little-bass/releases/download/v1.000/Big_Little_Bass_1000.zip
  [black-and-blue-basses]=$G/karoryfer.black-and-blue-basses/releases/download/v1.002/Black_And_Blue_Basses_1002.zip
  [black-and-green-guitars]=$G/karoryfer.black-and-green-guitars/releases/download/v1.000/Karoryfer_Black_And_Green_Guitars_1000.zip
  [shinyguitar]=$G/karoryfer.shinyguitar/releases/download/v1.002/Karoryfer.Shinyguitar.v1.002.zip
  [caveman-cosmonaut]=$G/karoryfer.caveman-cosmonaut/releases/download/v1.001/Karoryfer.Caveman_Cosmonaut.v1.001.zip
  [osiris-piano]=$G/Osiris_Piano/releases/download/v0.925/Osiris_Piano_0925.zip
)
want=("$@"); [ ${#want[@]} -eq 0 ] && want=("${!ZIP[@]}" upright-piano-kw vcsl vsco2ce wyzowl-sfx)
for n in "${want[@]}"; do
  [ -f "$L/$n/.done" ] && { echo "have $n"; continue; }
  echo "== $n"; rm -rf "$L/$n"; mkdir -p "$L/$n"
  case $n in
    upright-piano-kw)
      curl -fL --retry 4 -o "$L/_dl/$n.7z" https://freepats.zenvoid.org/Piano/UprightPianoKW/UprightPianoKW-SFZ+FLAC-20220221.7z
      7z x -y -o"$L/$n" "$L/_dl/$n.7z" >/dev/null ;;
    vcsl)   # Versilian Community Sample Library, sfz branch, only the folders we use
      git clone -q --depth 1 --filter=blob:none --sparse -b sfz https://github.com/sgossner/VCSL.git "$L/$n"
      git -C "$L/$n" sparse-checkout set "Idiophones/Struck Idiophones" "Membranophones" "Idiophones/Shaken Idiophones" "Body Percussion" "Chordophones/Zithers" ;;
    vsco2ce)
      git clone -q --depth 1 --filter=blob:none --sparse -b SFZ https://github.com/sgossner/VSCO-2-CE.git "$L/$n"
      git -C "$L/$n" sparse-checkout set Brass Strings Percussion ;;
    wyzowl-sfx)
      git clone -q --depth 1 https://github.com/wyzowl/sfx-kit.git "$L/$n" ;;
    *)
      curl -fL --retry 4 -o "$L/_dl/$n.zip" "${ZIP[$n]}"
      (cd "$L/$n" && unzip -q -o "$L/_dl/$n.zip") ;;
  esac
  rm -f "$L/_dl/$n".*; touch "$L/$n/.done"; du -sh "$L/$n"
done
