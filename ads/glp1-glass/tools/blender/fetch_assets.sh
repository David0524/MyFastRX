#!/usr/bin/env bash
# Downloads the CC0 studio HDRI used for low-strength reflection richness (Poly Haven, CC0). Not committed to git.
set -euo pipefail
D="$(dirname "$0")/cache"; mkdir -p "$D"
for id in monochrome_studio_02; do
  f="$D/${id}_2k.exr"; [ -s "$f" ] || curl -sSfL -o "$f" "https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/2k/${id}_2k.exr"
done
ls -la "$D"
