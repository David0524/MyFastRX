# Video 1 voice tools

- `retime.py <video> <voice> <out> W H`: re-times a lip-sync video word by word to a fixed voice track. It uses faster-whisper word timestamps with text alignment, word-midpoint anchors, and prunes anchors that would push playback speed outside 0.55–1.8×.
- `roomify.py <dry> <reference> <out> wet_db rt60 tone_db eq_amt`: makes a dry TTS voice sound phone-recorded in a room. It applies an EQ matched to the reference's speech spectrum, a small bright-room reverb, and room tone shaped to the reference's quiet gaps.
  The approved setting ("B") is `-15 0.45 -57 1.0`, with the Seedance in-room take as the reference.

Voice edits (Gia, ElevenLabs v4 via Higgsfield): the base is take 1687e0cf. Sentence 2 comes from take 325d0d27 ("seventy-nine dollars", matching Intone's mouth). "Wait" comes from 8ad23c81 (short and natural, replacing the drawn-out original).
