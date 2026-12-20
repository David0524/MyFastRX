# End-card vials (Cycles, from the lookdev `tools/blender/vial.py`)

| file | what |
|---|---|
| `vial_sema_alpha.png`, `vial_tirz_alpha.png` | 790×1322, 16-bit RGBA, **straight alpha**. Vial only: the light sweep is hidden from the camera but still refracted/reflected by the glass (`setup_transparent('vial')`). Place on a light ground of similar tone (#E8EBF0-#F7F7F7). |
| `vial_sema_shadow.png`, `vial_tirz_shadow.png` | Same size and camera: the contact-shadow pass alone (shadow catcher on the sweep floor, vial camera-invisible). Black with the shadow in alpha. Composite it **under** the alpha pass with "normal" over. |
| `render_info.json` | resolution, vial height in px, angle, camera elevation. |

- **Render**: Blender 5.3.1 Cycles CPU, **128 samples** (adaptive 0.01), OIDN (accurate prefilter), seed 7, Khronos PBR Neutral, exposure +0.25 (the lookdev light-set default).
- **Lighting**: the lookdev `rig_light()` bright-field set (pale sweep #E8EBF0, two tall strips behind-side, top softbox, front fill, black flags for the glass edges, low-strength studio HDRI).
- **Camera**: `frame_cam` aimed at half the vial height (25.5 mm), 100 mm lens, f/16, **8° elevation** (so the meniscus reads), frame height = vial × 1.18. Vial height in the image = 1120 px.
- **Pose**: Semaglutide rotated −12°, Tirzepatide +12° (turned slightly toward each other). Fill 27.0 mm above the base (just above the label, so the liquid line reads).
- **Shadow strength**: under this soft rig the caught shadow is very light (peak alpha 7/255, about 3 %). For a visible contact shadow, scale the shadow alpha 4-6x in comp, or ask for a separate pass with a smaller key.
- Regenerate: `$BL pricedrop/blender/card_vials.py` (needs `tools/blender/fetch_assets.sh` and `python3 tools/blender/label_art.py` once).
