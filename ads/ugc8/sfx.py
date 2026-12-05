#!/usr/bin/env python3
"""UGC Video 8 sound design: every sound synthesised here (ours outright), placed on the cut's timeline.
Product world: soft air passes on the camera's moves, glass ticks as cards lift off, UI taps, a check chime, settles.
Her world: a soft pop as each card arrives, a notification ding, the CTA tap. End card: a low resolve.
  python3 sfx.py --hook A|B --out audio/sfx_A.wav       (48 kHz stereo; timeline from remotion/src/ugc8/spec.json)
  python3 sfx.py --hook A --mix audio/music_A.wav --out audio/mix_A.wav   (music + sfx, -16 LUFS / -1.5 dBTP)"""
import argparse, json, os, subprocess, wave
import numpy as np
from scipy.signal import butter, lfilter

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = json.load(open(os.path.join(HERE, "../../remotion/src/ugc8/spec.json")))
TL = SPEC["timeline"]
ap = argparse.ArgumentParser(); ap.add_argument("--hook", default="A"); ap.add_argument("--out", required=True)
ap.add_argument("--mix", default=""); a = ap.parse_args()

SR = 48000
LEN = {"prequel": 60, "her1": 108, "her1b": 60, "cg": 195, "her3": 90, "door": 75, "her5": 165, "end": 90}
ORDER = ["her1", "cg", "her3", "door", "her5", "end"] if a.hook == "A" else ["prequel", "her1b", "cg", "her3", "door", "her5", "end"]
START, t = {}, 0
for s in ORDER: START[s] = t / 30; t += LEN[s]
DUR = t / 30
N = int((DUR + 1.0) * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(8)


def add(sig, at, g_db=0.0, pan=0.0):
    i = int(round(at * SR)); g = 10 ** (g_db / 20)
    if i >= N: return
    s = sig[: N - i]
    L[i:i + len(s)] += s * g * np.sqrt(0.5 * (1 - pan)); R[i:i + len(s)] += s * g * np.sqrt(0.5 * (1 + pan))


def tt(d): return np.arange(int(d * SR)) / SR
def norm(x): return x / (np.abs(x).max() + 1e-9)
def bp(x, lo, hi): b, a_ = butter(2, [lo / (SR / 2), hi / (SR / 2)], "band"); return lfilter(b, a_, x)
def lp(x, hz): b, a_ = butter(2, hz / (SR / 2)); return lfilter(b, a_, x)


def whoosh(d=0.5, lo=300, hi=4000, peak=0.6):
    """Air pass: noise through a band that sweeps up then down, swelling to its peak."""
    n = int(d * SR); x = rng.standard_normal(n); out = np.zeros(n); blk = 512
    for i in range(0, n, blk):
        p = i / n; c = lo * (hi / lo) ** (np.sin(np.pi * min(1, p / (2 * peak) if p < peak else 0.5 + (p - peak) / (2 * (1 - peak)))))
        seg = x[max(0, i - 2048): i + blk]
        out[i:i + blk] = bp(seg, max(60, c * 0.6), min(20000, c * 1.6))[-len(out[i:i + blk]):]
    env = np.where(np.arange(n) / n < peak, (np.arange(n) / n / peak) ** 2, ((1 - np.arange(n) / n) / (1 - peak)) ** 1.6)
    return norm(out * env)


def glass(f0=2400, d=0.45):
    """A small glass tick: inharmonic partials, fast attack, ringing decay."""
    x = tt(d); s = 0
    for k, (r, g, dec) in enumerate(((1, 1, 14), (2.76, .5, 22), (5.4, .28, 30), (8.9, .12, 40))):
        s = s + g * np.sin(2 * np.pi * f0 * r * x + k) * np.exp(-dec * x)
    click = bp(rng.standard_normal(len(x)), 3000, 9000) * np.exp(-x * 400) * 0.6
    return norm(s + click)


def tap(d=0.08):
    """UI tap: a short damped thock plus a tiny click."""
    x = tt(d); body = np.sin(2 * np.pi * 180 * x * np.exp(-x * 18)) * np.exp(-x * 70)
    click = bp(rng.standard_normal(len(x)), 2000, 7000) * np.exp(-x * 900)
    return norm(body + 0.5 * click)


def key(d=0.04):
    x = tt(d); return norm(bp(rng.standard_normal(len(x)), 1800, 6000) * np.exp(-x * 260))


def chime(notes=(1318.5, 1975.5), gap=0.07, d=0.9):
    """Check / success chime: two bell notes a fifth apart."""
    out = np.zeros(int((d + gap) * SR))
    for i, f in enumerate(notes):
        x = tt(d); s = (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(2 * np.pi * f * 2.0 * x) * np.exp(-x * 6)
                        + 0.12 * np.sin(2 * np.pi * f * 3.01 * x) * np.exp(-x * 9)) * np.exp(-x * 4.5) * np.minimum(1, x * 400)
        o = int(i * gap * SR); out[o:o + len(s)] += s * (0.8 if i == 0 else 1)
    return norm(out)


def ding():
    """Notification: three soft rising notes."""
    out = np.zeros(int(1.1 * SR))
    for i, f in enumerate((1046.5, 1318.5, 1568.0)):
        x = tt(0.8); s = (np.sin(2 * np.pi * f * x) + 0.25 * np.sin(4 * np.pi * f * x)) * np.exp(-x * 5) * np.minimum(1, x * 300)
        o = int(i * 0.075 * SR); out[o:o + len(s)] += s
    return norm(out)


def pop(d=0.12):
    x = tt(d); f = 520 * np.exp(-x * 9) + 260
    return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 34) * np.minimum(1, x * 900))


def settle(d=0.25):
    x = tt(d); return norm(lp(rng.standard_normal(len(x)), 900) * np.exp(-x * 30) + 0.6 * np.sin(2 * np.pi * 110 * x) * np.exp(-x * 26))


def thump(d=1.4):
    """Low resolve under the end card: a sub drop with a soft air tail."""
    x = tt(d); f = 70 + 50 * np.exp(-x * 7)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 3.2) * np.minimum(1, x * 200)
    air = lp(rng.standard_normal(len(x)), 2500) * np.exp(-x * 4) * 0.15
    return norm(s + air)


def shimmer(d=0.8):
    x = tt(d); n = bp(rng.standard_normal(len(x)), 6000, 14000)
    return norm(n * np.sin(np.pi * x / d) ** 2)


# ------------------------------------------------------------------------------ placement
cg = START["cg"]; F = lambda f: cg + f / 30
if a.hook == "B":
    add(shimmer(1.6), START["prequel"] + 0.2, -16)
    add(whoosh(0.9, 200, 3000, 0.7), START["prequel"] + 0.5, -14)
    add(glass(1800, 0.9), START["prequel"] + 0.86, -12)
    add(whoosh(0.35, 400, 5000, 0.8), START["her1b"] - 0.25, -12)
first_her = "her1" if a.hook == "A" else "her1b"
add(whoosh(0.45, 400, 6000, 0.75), cg - 0.3, -8)                  # whip into the product world
add(whoosh(1.4, 150, 1400, 0.5), cg + 0.05, -20, -0.3)            # the camera's arc
for i, ch in enumerate("Florida"):                               # typing on the state field
    add(key(), F(TL["typeState"][0] + i * 2), -24, 0.2)
for cid, pan in (("tracker", -0.3), ("state", -0.1), ("name", 0.1), ("button", 0.3)):
    add(glass(2200 + 180 * ["tracker", "state", "name", "button"].index(cid)), F(TL["lift"][cid]), -15, pan)
add(whoosh(1.2, 200, 2000, 0.55), F(48), -20, 0.4)               # glide across the stack
for i in range(4): add(key(), F(TL["typeName"][0] + i * 2.5), -22, 0.15)
add(tap(), F(TL["tapButton"]), -9)
add(chime((1174.7, 1760.0), 0.06, 0.7), F(TL["progress"][1]), -17)
for cid in ("button", "name", "state", "tracker"):
    add(settle(), F(TL["land"][cid] + TL["land"]["dur"] - 2), -22)
add(whoosh(0.5, 500, 5000, 0.6), F(TL["toStep2"][0] - 3), -16)
add(glass(1600, 0.8), F(TL["planLift"][0] + 2), -11)
add(whoosh(1.3, 180, 2200, 0.5), F(TL["planLift"][0]), -18, -0.4)
add(shimmer(0.8), F(TL["sweep"][0]), -19, 0.3)
add(tap(), F(TL["tapPlan"]), -9)
add(chime(), F(TL["tapPlan"] + 2), -12)
add(settle(), F(TL["planLand"][1] - 2), -20)
add(whoosh(0.5, 500, 5000, 0.6), F(TL["toReview"][0] - 3), -16)
add(chime((1568.0, 2093.0), 0.08, 1.0), F(TL["toReview"][1]), -18)
h3 = START["her3"]
add(whoosh(0.4, 600, 7000, 0.3), h3 - 0.08, -13)                 # out of the product world
add(pop(), h3 + 0.12, -14)
add(ding(), START["door"] + 34 / 30, -12)
h5 = START["her5"]
add(pop(), h5 + 22 / 30, -14)
add(key(), h5 + 32 / 30, -20)
add(pop(), h5 + 98 / 30, -13)
add(tap(), h5 + 124 / 30, -9)
add(thump(), START["end"], -9)
add(whoosh(0.8, 200, 3000, 0.4), START["end"] - 0.15, -16)
add(pop(), START["end"] + 0.55, -18)

y = np.stack([L, R], 1)[: int(DUR * SR)]


def write(path, x):
    q = (np.clip(x, -1, 1 - 2 ** -23) * 2 ** 23).astype("<i4")
    with wave.open(path, "wb") as f:
        f.setnchannels(2); f.setsampwidth(3); f.setframerate(SR)
        f.writeframes(np.stack([q & 255, (q >> 8) & 255, (q >> 16) & 255], -1).astype(np.uint8).tobytes())


if not a.mix:
    write(a.out, y * 0.9 / (np.abs(y).max() + 1e-9)); print("sfx", a.out, f"{DUR:.2f}s")
else:
    m = np.frombuffer(subprocess.check_output(["ffmpeg", "-v", "error", "-i", a.mix, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]), np.float32).reshape(-1, 2).astype(float)
    m = m[: len(y)]; m = np.pad(m, ((0, len(y) - len(m)), (0, 0)))
    # music sits under the design (and under her VO later): -7 dB; tiny fades at the head and tail
    mix = m * 10 ** (-7 / 20) + y * 0.55
    fade = np.ones(len(mix)); k = int(0.4 * SR); fade[-k:] = np.linspace(1, 0, k) ** 1.5
    mix *= fade[:, None]
    tmp = a.out + ".pre.wav"; write(tmp, mix * 0.5 / (np.abs(mix).max() + 1e-9))
    st = subprocess.run(["ffmpeg", "-v", "info", "-i", tmp, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    js = json.loads(st[st.rindex("{"): st.rindex("}") + 1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af",
                    f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true",
                    "-ar", str(SR), "-c:a", "pcm_s24le", a.out], check=True)
    os.remove(tmp)
    st = subprocess.run(["ffmpeg", "-v", "info", "-i", a.out, "-af", "loudnorm=I=-16:TP=-1.5:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    js = json.loads(st[st.rindex("{"): st.rindex("}") + 1]); print("mix", a.out, "I", js["input_i"], "TP", js["input_tp"])
