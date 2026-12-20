#!/usr/bin/env python3
"""Composite the phone insert into her footage and rebuild V1's picture.
  python3 insert.py <footage.mp4> <phone_frames_dir> <out_dir> [fmt]
With fmt (the phone's screen is that format's end card): writes <out_dir>/base_<fmt>.mp4 and updates only that format
in insert_disc.json.
Writes <out_dir>/base_1080x1920.mp4 (her footage, frames 367-417 replaced by the insert) and phone/insert_disc.json
(per format, per insert frame: 0 = light disclaimer text, 1 = dark, from the measured brightness behind it).
The insert: her footage racks out of focus (gaussian, 0 -> 16 px over 0.5 s, the way a phone camera refocuses on
something raised close to it) and dims 3 %; the phone render (straight-alpha RGBA) goes on top. A soft contact
shadow is not used: the phone floats between her and the camera, nothing for it to touch."""
import json, os, subprocess, sys
import numpy as np, cv2

F0, F1, FPS = 367, 417, 24
footage, pdir, out = sys.argv[1:4]; ONLY = sys.argv[4] if len(sys.argv) > 4 else None
os.makedirs(out, exist_ok=True)
W, H = 1080, 1920
src = subprocess.Popen(['ffmpeg', '-nostdin', '-v', 'error', '-i', footage, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
def nxt():
    b = src.stdout.read(W * H * 3)
    return np.frombuffer(b, np.uint8).reshape(H, W, 3) if len(b) == W * H * 3 else None
p = subprocess.Popen(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                      '-i', '-', '-c:v', 'libx264', '-crf', '12', '-preset', 'slow', '-pix_fmt', 'yuv420p',
                      os.path.join(out, f'base_{ONLY}.mp4' if ONLY else 'base_1080x1920.mp4')], stdin=subprocess.PIPE)
for i in range(F0): p.stdin.write(nxt().tobytes())
# disclaimer bands in SOURCE pixels (y0, y1) per format: output band + the format's crop offset
BANDS = {'9x16': (1270, 1334), '4x5': (250 + 1246, 250 + 1308), '1x1': (270 + 990, 270 + 1046)}
if ONLY: BANDS = {ONLY: BANDS[ONLY]}
dd = {k: [] for k in BANDS}
def smooth(a, b, x): x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
for i in range(F1 - F0 + 1):
    t = i / FPS
    f = nxt().astype(np.float32) / 255
    k = smooth(0, 0.5, t); sig = 16 * k
    if sig > 0.05: f = cv2.GaussianBlur(f, (0, 0), sig)
    f *= 1 - 0.03 * k
    ph = cv2.imread(os.path.join(pdir, f'{i:04d}.png'), cv2.IMREAD_UNCHANGED)       # BGRA 16-bit
    ph = ph.astype(np.float32) / (65535 if ph.dtype == np.uint16 else 255)
    a = ph[..., 3:4]; rgb = ph[..., [2, 1, 0]]
    c = rgb * a + f * (1 - a)
    p.stdin.write((np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
    lum = c @ np.array([.2126, .7152, .0722], np.float32)
    for fmt, (y0, y1) in BANDS.items():
        dd[fmt].append(float(lum[y0:y1, 60:1020].mean()))
# brightness -> dark text weight: light backgrounds (the white page) get dark text; hysteresis-free smooth map
for fmt in dd:
    v = np.array(dd[fmt]); w = np.array([smooth(0.62, 0.80, x) for x in v])
    w = np.convolve(np.pad(w, 2, mode='edge'), np.ones(5) / 5, 'valid')               # no flicker
    print(fmt, 'band luma', np.round(v[::5], 2).tolist(), 'dark', np.round(w[::5], 2).tolist())
    dd[fmt] = [round(float(x), 3) for x in w]
jp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'insert_disc.json')
if ONLY and os.path.exists(jp): dd = {**json.load(open(jp)), **dd}
json.dump(dd, open(jp, 'w'))
p.stdin.close(); p.wait(); src.kill(); print('wrote base', F1 + 1, 'frames')
