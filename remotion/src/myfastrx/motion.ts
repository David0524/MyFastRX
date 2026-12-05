import { Easing, interpolate, spring } from "remotion";

export const FPS = 30;
export const sec = (s: number) => Math.round(s * FPS);

export const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** 0 -> 1 over [start, start + dur] frames, eased out. */
export const ease = (frame: number, start: number, dur: number) =>
  interpolate(frame, [start, start + dur], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });

/** Springy arrival (house spring: quick, a little overshoot). */
export const pop = (frame: number, start: number, fps = FPS) =>
  spring({ frame: frame - start, fps, config: { damping: 13, stiffness: 170, mass: 0.8 } });

/** Typed text: n characters per frame from `start`. */
export const typed = (s: string, frame: number, start: number, cps = 18, fps = FPS) =>
  s.slice(0, Math.max(0, Math.floor(((frame - start) / fps) * cps)));
