#!/usr/bin/env bash
# Headless audio toolchain for the price-drop ads (Dec 2026). Idempotent.
# Installs: Python libs (pedalboard, pyloudnorm, mido, pretty_midi, soundfile, scipy),
#           Surge XT 1.3.4 VST3 (official .deb, extracted, not installed),
#           Dragonfly Reverb VST3 (Ubuntu .deb, extracted), 7z (for FreePats archives).
# Everything big lands in audio/_tools (gitignored). Verified headless: no X display needed.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/../.." && pwd)"          # ads/glp1-glass
T="${AUDIO_TOOLS:-$HERE/audio/_tools}"; mkdir -p "$T/dl"
pip install -q pedalboard==0.9.26 pyloudnorm mido pretty_midi soundfile scipy
command -v 7z >/dev/null || apt-get install -y -qq p7zip-full
if [ ! -d "$T/surge/usr/lib/vst3/Surge XT.vst3" ]; then
  curl -fL --retry 4 -o "$T/dl/surge.deb" \
    https://github.com/surge-synthesizer/releases-xt/releases/download/1.3.4/surge-xt-linux-x64-1.3.4.deb
  dpkg-deb -x "$T/dl/surge.deb" "$T/surge" && rm -f "$T/dl/surge.deb"
fi
# The Surge VST3 looks for its factory data (patches, wavetables) at /usr/share/surge-xt
[ -e /usr/share/surge-xt ] || ln -sfn "$T/surge/usr/share/surge-xt" /usr/share/surge-xt
if [ ! -d "$T/dragonfly/usr/lib/vst3/DragonflyPlateReverb.vst3" ]; then
  (cd "$T/dl" && (apt-get download dragonfly-reverb-vst3 || (apt-get update -qq && apt-get download dragonfly-reverb-vst3)))
  dpkg-deb -x "$T"/dl/dragonfly-reverb-vst3_*.deb "$T/dragonfly"
fi
python3 - <<PY
import pedalboard, mido, numpy as np
s = pedalboard.load_plugin("$T/surge/usr/lib/vst3/Surge XT.vst3")
a = s([mido.Message('note_on', note=60, velocity=100)], duration=0.5, sample_rate=48000)
r = pedalboard.load_plugin("$T/dragonfly/usr/lib/vst3/DragonflyHallReverb.vst3")
b = r(np.zeros((2, 4800), np.float32), 48000)
print("surge ok", a.shape, float(np.abs(a).max()) > 0, "| dragonfly ok", b.shape)
PY
