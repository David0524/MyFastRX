"""Small analysis helpers for objective checks (no ears in the loop)."""
import numpy as np
from . import SR

def f0_yin(x, sr=SR, fmin=25, fmax=2000, thresh=0.12):
    """YIN fundamental estimate over a mono frame (use ~100-300 ms of steady signal)."""
    x = np.asarray(x, np.float64); x = x - x.mean()
    W = len(x) // 2; tmax = min(int(sr / fmin), W - 1); tmin = int(sr / fmax)
    d = np.array([np.sum((x[:W] - x[t:t + W]) ** 2) for t in range(tmax + 1)])
    cmnd = np.ones_like(d); cs = np.cumsum(d[1:]); cmnd[1:] = d[1:] * np.arange(1, len(d)) / np.maximum(cs, 1e-12)
    for t in range(tmin, tmax):
        if cmnd[t] < thresh:
            while t + 1 < tmax and cmnd[t + 1] < cmnd[t]: t += 1
            a, b, c = cmnd[t - 1], cmnd[t], cmnd[t + 1]; p = 0.5 * (a - c) / (a - 2 * b + c + 1e-12)
            return sr / (t + p)
    t = tmin + np.argmin(cmnd[tmin:tmax]); return sr / t

def midi_of(f): return 69 + 12 * np.log2(f / 440.0)
