#!/usr/bin/env python3
"""Replace frame ranges of a rendered animatic with re-rendered patches (from render.mjs --from A --to B), so a local
fix does not need a full re-render. Frame-exact: trims by frame number, re-encodes once to the same near-lossless
4:4:4 intermediate, merges the per-frame QA metadata.   python3 pricedrop/splice.py 9x16 36:41 255:316"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); r = sys.argv[1]; D = os.path.join(HERE, 'out', r)
TL = json.load(open(os.path.join(HERE, 'timeline.json'))); N = TL['frames']
rngs = sorted(tuple(map(int, a.split(':'))) for a in sys.argv[2:])
ins, parts, cur = ['-i', os.path.join(D, 'video.mp4')], [], 0
meta = json.load(open(os.path.join(D, 'meta.json')))
for k, (a, b) in enumerate(rngs, 1):
    ins += ['-i', os.path.join(D, f'video_{a}_{b}.mp4')]
    if a > cur: parts.append(f'[0:v]trim=start_frame={cur}:end_frame={a},setpts=PTS-STARTPTS[s{len(parts)}]')
    parts.append(f'[{k}:v]setpts=PTS-STARTPTS[s{len(parts)}]'); cur = b
    meta.update(json.load(open(os.path.join(D, f'meta_{a}_{b}.json'))))
if cur < N: parts.append(f'[0:v]trim=start_frame={cur}:end_frame={N},setpts=PTS-STARTPTS[s{len(parts)}]')
fc = ';'.join(parts) + ';' + ''.join(f'[s{i}]' for i in range(len(parts))) + f'concat=n={len(parts)}:v=1:a=0[out]'
tmp = os.path.join(D, 'video_spliced.mp4')
subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', fc, '-map', '[out]', '-r', str(TL['fps']), '-c:v', 'libx264', '-preset', 'medium',
                '-crf', '10', '-pix_fmt', 'yuv444p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', tmp], check=True)
n = int(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v', '-show_entries', 'stream=nb_read_frames', '-of', 'csv=p=0', tmp],
                       capture_output=True, text=True).stdout.strip())
assert n == N, f'spliced video has {n} frames'
os.replace(tmp, os.path.join(D, 'video.mp4')); json.dump(meta, open(os.path.join(D, 'meta.json'), 'w'))
for a, b in rngs:
    for f in (f'video_{a}_{b}.mp4', f'meta_{a}_{b}.json'): os.remove(os.path.join(D, f))
print(r, 'spliced', rngs, n, 'frames')
