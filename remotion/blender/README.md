# 3D phone shot (UGC Video 8, shots 2-3)

A generic modern smartphone, built in code (no third-party model, no real phone's design), playing the
signup flow while the camera orbits it on X, Y and Z. Plan: `ads/glp1-glass/PLAN_UGC8_APP_FEEL.md`.

## Rebuild
```sh
# 0. Blender as a Python module (once). Or use a Blender install: blender -b -P phone_shot.py -- ...
python3 -m venv ~/bl && ~/bl/bin/pip install bpy

# 1. The screen content (150 frames, 780x1688), renamed screen_0001.png ...
npx remotion render UGC8-phone-screen /tmp/screen --sequence --image-format=png
(cd /tmp/screen && i=1; for f in $(ls element-*.png | sort); do mv $f $(printf "screen_%04d.png" $i); i=$((i+1)); done)

# 2. Studio lighting (Poly Haven, CC0)
curl -L -o /tmp/studio.hdr https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/photo_studio_01_2k.hdr

# 3. Render (RGBA PNGs on a transparent background). 4:5 shown; for 9:16 add --w 1080 --h 1920.
~/bl/bin/python blender/phone_shot.py -- --screen /tmp/screen --hdri /tmp/studio.hdr \
    --out public/3d/ugc8_phone_4x5 --samples 48           # final
#   --scale 0.5 --samples 16                             # quick preview (~10 s a frame on 4 CPU cores)
#   --still 75                                           # one frame
#   --save /tmp/phone_shot.blend                         # open the scene in Blender to tweak it

# 4. In Remotion: UGC8-phone3d-4x5 (the shot alone) or UGC8-hookA-3d-4x5 (the whole cut).
```

## What to tweak
- Camera move: `KEYS` in `phone_shot.py` (frame, rig rotation X/Y/Z in degrees, camera distance in metres).
  Keep it near-square to the screen at frames ~45-115, where the taps happen.
- Phone colours: `M_FRAME` (aluminium), `M_BACK` (frosted back glass). Rim lights: `rim_teal`, `rim_blue`.
- Renders in `public/3d/` are gitignored (about 150 MB a format).
