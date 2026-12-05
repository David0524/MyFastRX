# UGC Video 8 "Feels like an app": build

Direction and shot list: `DIRECTION.md`. Strategy, script and compliance: `../glp1-glass/PLAN_UGC8_APP_FEEL.md`.
Price and claim wording lives in one file: `remotion/src/ugc8/offer.ts` (the end-card fine print is in `remotion/src/ugc8/edit/timeline.ts`).

## Pipeline
1. **UI textures (Remotion).** The checkout UI on the shared clock (`remotion/src/ugc8/spec.json`): the phone screen
   and the five lift-off cards, 195 frames each.
   ```
   cd remotion
   for c in screen tracker state name button plan; do
     npx remotion render tex-$c public/3d/ugc8/$c --sequence --image-format=jpeg --jpeg-quality=93
   done      # then rename element-NNN.jpeg -> f_(NNN+1).jpg (4 digits)
   ```
2. **3D shot (Blender 5.x, Cycles).** `blender/shot2.py` builds the studio (`studio.py`), the hero phone (`phone.py`)
   and the cards, bakes the one-take camera and every move per frame, and renders.
   ```
   python shot2.py -- --tex remotion/public/3d/ugc8 --hdri studio.hdr --out OUT --fmt 4x5|9x16 [--scale 1 --samples 96]
   ```
   The HDRI is Poly Haven's `photo_studio_01` (2k, CC0). `--still` turns motion blur off (for tests).
   `--only 1,60,120` renders single frames; `--frames 1-195 --step 8` gives a contact sheet.
3. **Sound.** `../glp1-glass/tools/music-upbeat.py` (the original, coded bed, downbeat on the cut into the product
   world) + `sfx.py` (all sound design synthesised; ours outright) -> `audio/mix_A.wav`, `mix_B.wav` at −16 LUFS / −1.5 dBTP.
   ```
   python3 ../glp1-glass/tools/music-upbeat.py --dur 24.1 --beat 3.6 --endcard 21.1 --out ../ugc8/audio/music_A.wav
   python3 sfx.py --hook A --mix audio/music_A.wav --out audio/mix_A.wav
   ```
4. **The cut (Remotion).** `UGC8-A-4x5` (master), `UGC8-A-9x16`, `UGC8-B-*` (hook test). Her shots are timed placeholders
   (slates with her line) until the Higgsfield takes exist; captions already carry her words.
   ```
   npx remotion render UGC8-A-4x5 out/ugc8_A_4x5.mp4
   ```

## When her takes arrive
Replace `HerPlate` in `remotion/src/ugc8/edit/Edit.tsx` with `<OffthreadVideo>` per shot, re-time `LINES` in `timeline.ts`
to her real words (or feed `../glp1-glass/tools/transcribe.py` output), lay her VO into the mix, and ducking the music
by about 4 dB under her voice. Add "Actor portrayal" handling per counsel (already in the end-card fine print).
