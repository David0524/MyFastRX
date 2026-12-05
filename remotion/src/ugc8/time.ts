import { Easing, interpolate, spring } from "remotion";
import spec from "./spec.json";

export const S = spec;
export const TL = spec.timeline;
export const FPS = 30;

const cl = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
export const lerp01 = (f: number, a: number, b: number, ease: (t: number) => number = Easing.inOut(Easing.cubic)) =>
  interpolate(f, [a, b], [0, 1], { ...cl, easing: ease });
export const out = (f: number, a: number, d: number) => lerp01(f, a, a + d, Easing.out(Easing.cubic));
export const expo = (f: number, a: number, d: number) => lerp01(f, a, a + d, Easing.out(Easing.exp));
export const springAt = (f: number, at: number, cfg = { damping: 14, stiffness: 180, mass: 0.7 }) =>
  spring({ frame: f - at, fps: FPS, config: cfg });
export const typed = (s: string, f: number, a: number, b: number) =>
  s.slice(0, Math.max(0, Math.min(s.length, Math.floor(((f - a) / Math.max(1, b - a)) * s.length + 0.0001))));
export const clamp = cl;
