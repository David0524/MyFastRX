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
DUR=$(python3 -c "import json;print(json.load(open('timeline_$VO.json'))['duration_s'])")
if [ -f "$MIX" ]; then
  ffmpeg -v error -y -i "$MIX" -af "aresample=48000,apad" -t "$DUR" -c:a pcm_s24le out/$VO/mix_raw.wav
  # delivery master: -16.0 LUFS integrated, <= -1.5 dBTP (two-pass loudnorm, linear gain; target TP -2.0 leaves AAC headroom)
  M=$(ffmpeg -hide_banner -i out/$VO/mix_raw.wav -af loudnorm=I=-16:TP=-2.0:LRA=20:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
  mi=$(echo "$M" | python3 -c "import json,sys;d=json.load(sys.stdin);print(f\"measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}\")")
  ffmpeg -v error -y -i out/$VO/mix_raw.wav -af "loudnorm=I=-16:TP=-2.0:LRA=20:$mi:linear=true,aresample=48000" -c:a pcm_s24le out/$VO/temp_mix.wav
  python3 -c "import json,hashlib;json.dump(dict(source='$MIX',sha256=hashlib.sha256(open('$MIX','rb').read()).hexdigest(),master='loudnorm I=-16 TP=-2.0 linear'),open('$D/audio_src.json','w'),indent=1)"
  echo "audio: $MIX (mastered to -16 LUFS)"
elif [ "${TEMP_AUDIO:-0}" = 1 ]; then
  ffmpeg -v error -y -i ../$VOF -i out/$VO/clicks.wav -filter_complex "[0:a]aresample=48000,apad[v];[1:a]volume=-12dB[c];[v][c]amix=inputs=2:duration=shortest:normalize=0,alimiter=limit=0.89[a]" -map "[a]" -c:a pcm_s16le out/$VO/temp_mix.wav
  echo '{"source": "TEMP clicks"}' > "$D/audio_src.json"
else echo "ERROR: music mix $MIX missing (set TEMP_AUDIO=1 for a temp click-track animatic)" >&2; exit 1; fi
ffmpeg -v error -y -i "$D/video.mp4" -i out/$VO/temp_mix.wav -map 0:v -map 1:a -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 192k -movflags +faststart -shortest "$D/animatic_${VO}_$R.mp4"
mkdir -p previews
ffmpeg -v error -y -i "$D/animatic_${VO}_$R.mp4" -vf "scale=432:-2:flags=lanczos" -c:v libx264 -preset slow -crf 27 -pix_fmt yuv420p \
  -c:a aac -b:a 96k -movflags +faststart "previews/animatic_${VO}_${R}_preview.mp4"
ls -la "$D/animatic_${VO}_$R.mp4" "previews/animatic_${VO}_${R}_preview.mp4"
