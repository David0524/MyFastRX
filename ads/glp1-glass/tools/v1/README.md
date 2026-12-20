# Video 1 voice tools

- `retime.py <video> <voice> <out> W H`: re-times a lip-sync video word by word to a fixed voice track. It uses faster-whisper word timestamps with text alignment, word-midpoint anchors, and prunes anchors that would push playback speed outside 0.55–1.8×.
- `roomify.py <dry> <reference> <out> wet_db rt60 tone_db eq_amt`: makes a dry TTS voice sound phone-recorded in a room. It applies an EQ matched to the reference's speech spectrum, a small bright-room reverb, and room tone shaped to the reference's quiet gaps.
  The approved setting ("B") is `-15 0.45 -57 1.0`, with the Seedance in-room take as the reference.

Voice edits (Gia, ElevenLabs v4 via Higgsfield): the base is take 1687e0cf. Sentence 2 comes from take 325d0d27 ("seventy-nine dollars", matching Intone's mouth). "Wait" comes from 8ad23c81 (short and natural, replacing the drawn-out original).

## 1080p final (Intone job on audio upload 7faf47f6)
- Voice: `Gia_final_v2` with 0.27 s of lead silence (v3), so the "Wait" lands on her natural look-up. Room processing is B.
- Sync command: `TRANSCRIBE_AUDIO=Gia_final_v2.wav AUDIO_SHIFT=0.27 OVERRIDE="0.40:0.40,0.74:0.92,1.02:1.62" MAXS=2.5 python3 retime.py intone_1080.mp4 room_B3.wav out.mp4 1080 1920`
  - OVERRIDE pins audio→video times for the opening.
  - TRANSCRIBE_AUDIO is needed because Whisper drops the first sentence of a file that starts with digital silence.
  - Word matching uses difflib opcodes, so mispronounced but equal-length words still anchor.
- Whisper hallucinates "thank you for watching..." on trailing silence. Those words are unmatched and ignored.

## Frame interpolation (replaces crossfade blending)
Each in-between frame comes from bidirectional optical flow, not a crossfade:
- DIS optical flow (medium preset) is computed both ways at half resolution, then upscaled.
- Intermediate flows use the Super SloMo linear-motion approximation, and both neighbours are back-warped with cubic interpolation.
- Where the two warps disagree (occlusion), the nearer real frame is used.

Measured on the 1080p take: face sharpness is a median 1.10× that of the crossfade version, and up to 1.75× during motion. The double images in the eyes and hair are gone. The worst frame measured 0.91× and looks identical.
