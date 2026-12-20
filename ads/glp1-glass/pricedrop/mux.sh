#!/usr/bin/env bash
# Mux a rendered animatic with the temp click track -> pricedrop/out/<ratio>/animatic_<ratio>.mp4 (H.264 yuv420p BT.709,
# AAC, faststart), plus a small preview for the repo. Usage: bash pricedrop/mux.sh 9x16 [suffix]
set -euo pipefail
cd "$(dirname "$0")"
R=$1; D=out/$R${2:-}
python3 clicks.py >/dev/null
ffmpeg -v error -y -i "$D/video.mp4" -i out/clicks.wav -map 0:v -map 1:a -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 192k -movflags +faststart -shortest "$D/animatic_$R${2:-}.mp4"
mkdir -p previews
W=$([ "$R" = 9x16 ] && echo 432 || echo 432)
ffmpeg -v error -y -i "$D/animatic_$R${2:-}.mp4" -vf "scale=$W:-2:flags=lanczos" -c:v libx264 -preset slow -crf 27 -pix_fmt yuv420p \
  -c:a aac -b:a 96k -movflags +faststart "previews/animatic_$R${2:-}_preview.mp4"
ls -la "$D/animatic_$R${2:-}.mp4" "previews/animatic_$R${2:-}_preview.mp4"
