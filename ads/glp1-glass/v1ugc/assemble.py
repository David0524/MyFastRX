#!/usr/bin/env python3
"""V1 final assembly, one format: picture (her footage + phone insert, cropped) + overlays + end card + mix.
  python3 assemble.py <fmt> <base_1080x1920.mp4> <overlay_dir> <endcard_dir> <mix.wav> <out.mp4>
Frames 0-417: base cropped to the format with the overlay PNGs on top. Frames 418-489: the end card (3.0 s). The phone's
screen is this format's end card at the scale the camera lands on, so the last insert frame matches the end card
(measured: 0.07 px offset, colours within a few levels) and the 6-frame dissolve only takes away the glass.
The end card sequence starts fully built (endcard/seq.mjs with T0=9)."""
import os, subprocess, sys
import numpy as np, cv2
fmt, base, ovd, ecd, mix, out = sys.argv[1:7]
W, H, CROP = {'9x16': (1080, 1920, 0), '4x5': (1080, 1350, 250), '1x1': (1080, 1080, 270)}[fmt]
N_BODY, N_END, XF, FPS = 418, 72, 6, 24
src = subprocess.Popen(['ffmpeg', '-nostdin', '-v', 'error', '-i', base, '-vf', f'crop={W}:{H}:0:{CROP}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                        '-i', mix, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-t', f'{(N_BODY + N_END) / FPS:.4f}', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
def rgba(p):
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED); im = im.astype(np.float32) / (65535 if im.dtype == np.uint16 else 255)
    if im.shape[2] == 3: im = np.concatenate([im, np.ones_like(im[..., :1])], 2)
    return im[..., [2, 1, 0, 3]]
last = None
for i in range(N_BODY):
    f = np.frombuffer(src.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3).astype(np.float32) / 255
    o = rgba(os.path.join(ovd, f'{i:04d}.png')); f = o[..., :3] * o[..., 3:] + f * (1 - o[..., 3:])
    last = f; enc.stdin.write((np.clip(f, 0, 1) * 255 + .5).astype(np.uint8).tobytes())
src.kill()
for j in range(N_END):
    e = rgba(os.path.join(ecd, f'{j:04d}.png'))[..., :3]
    if j < XF:
        k = (j + 1) / (XF + 1); k = k * k * (3 - 2 * k); e = e * k + last * (1 - k)
    enc.stdin.write((np.clip(e, 0, 1) * 255 + .5).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait(); print('wrote', out)
