#!/usr/bin/env bash
# Mux a rendered animatic with its VO + the temp beat/SFX markers -> pricedrop/out/<vo>/<ratio>/animatic_<vo>_<ratio>.mp4
# (H.264 yuv420p BT.709, AAC, faststart) and a small preview for the repo. Usage: bash pricedrop/mux.sh <ratio> <vo>
set -euo pipefail
cd "$(dirname "$0")"
R=$1; VO=${2:-gia4}; D=out/$VO/$R
python3 clicks.py $VO >/dev/null
# audio = the measured VO (offset 0) + the temp beat/SFX markers 12 dB under it (temp only: the music session owns the mix)
VOF=$(python3 -c "import json;print(json.load(open('timeline_$VO.json'))['vo'][0]['file'])")
# the music session's locked mix (VO + music + SFX) when it exists; otherwise VO + temp markers
MIX=../audio/v2_final/$([ "$VO" = gia4 ] && echo gia || echo talia)/v2_mix_preview.wav
if [ -f "$MIX" ]; then ffmpeg -v error -y -i "$MIX" -af "aresample=48000,apad" -t "$(python3 -c "import json;print(json.load(open('timeline_$VO.json'))['duration_s'])")" -c:a pcm_s16le out/$VO/temp_mix.wav; echo "audio: $MIX"
else ffmpeg -v error -y -i ../$VOF -i out/$VO/clicks.wav -filter_complex "[0:a]aresample=48000,apad[v];[1:a]volume=-12dB[c];[v][c]amix=inputs=2:duration=shortest:normalize=0,alimiter=limit=0.89[a]" -map "[a]" -c:a pcm_s16le out/$VO/temp_mix.wav; fi
ffmpeg -v error -y -i "$D/video.mp4" -i out/$VO/temp_mix.wav -map 0:v -map 1:a -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 192k -movflags +faststart -shortest "$D/animatic_${VO}_$R.mp4"
mkdir -p previews
ffmpeg -v error -y -i "$D/animatic_${VO}_$R.mp4" -vf "scale=432:-2:flags=lanczos" -c:v libx264 -preset slow -crf 27 -pix_fmt yuv420p \
  -c:a aac -b:a 96k -movflags +faststart "previews/animatic_${VO}_${R}_preview.mp4"
ls -la "$D/animatic_${VO}_$R.mp4" "previews/animatic_${VO}_${R}_preview.mp4"
