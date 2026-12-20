#!/usr/bin/env bash
# Mux a rendered animatic with the temp click track -> pricedrop/out/<ratio>/animatic_<ratio>.mp4 (H.264 yuv420p BT.709,
# AAC, faststart), plus a small preview for the repo. Usage: bash pricedrop/mux.sh 9x16 [suffix]
set -euo pipefail
cd "$(dirname "$0")"
R=$1; D=out/$R${2:-}
python3 clicks.py >/dev/null
# audio = the measured VO (timeline vo[].file, offset 0) + the temp beat/SFX markers 12 dB under it
VO=$(python3 -c "import json;print(json.load(open('timeline.json'))['vo'][0].get('file',''))")
ffmpeg -v error -y -i ../$VO -i out/clicks.wav -filter_complex "[0:a]aresample=48000,apad[v];[1:a]volume=-12dB[c];[v][c]amix=inputs=2:duration=shortest:normalize=0,alimiter=limit=0.89[a]" -map "[a]" -c:a pcm_s16le out/temp_mix.wav
ffmpeg -v error -y -i "$D/video.mp4" -i out/temp_mix.wav -map 0:v -map 1:a -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 192k -movflags +faststart -shortest "$D/animatic_$R${2:-}.mp4"
mkdir -p previews
W=$([ "$R" = 9x16 ] && echo 432 || echo 432)
ffmpeg -v error -y -i "$D/animatic_$R${2:-}.mp4" -vf "scale=$W:-2:flags=lanczos" -c:v libx264 -preset slow -crf 27 -pix_fmt yuv420p \
  -c:a aac -b:a 96k -movflags +faststart "previews/animatic_$R${2:-}_preview.mp4"
ls -la "$D/animatic_$R${2:-}.mp4" "previews/animatic_$R${2:-}_preview.mp4"
