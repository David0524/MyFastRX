import { AbsoluteFill, useCurrentFrame } from "remotion";
import { C } from "./brand";

// The house glass world: off-white -> pale blue gradient, slow teal and blue
// light pools for the glass to bend, and a faint grid. Never plain white.
export const Backdrop: React.FC = () => {
  const f = useCurrentFrame();
  const blob = (x: number, y: number, r: number, color: string, phase: number) => (
    <div
      style={{
        position: "absolute",
        left: `${x + Math.sin(f / 70 + phase) * 6}%`,
        top: `${y + Math.cos(f / 80 + phase) * 5}%`,
        width: r,
        height: r,
        marginLeft: -r / 2,
        marginTop: -r / 2,
        borderRadius: "50%",
        background: color,
        filter: "blur(90px)",
        opacity: 0.22,
      }}
    />
  );
  return (
    <AbsoluteFill style={{ background: `linear-gradient(180deg, ${C.offwhite}, #EEF3FA)` }}>
      {blob(22, 28, 620, C.teal, 0)}
      {blob(80, 62, 700, C.blue, 2)}
      {blob(35, 88, 520, C.teal, 4)}
      <AbsoluteFill
        style={{
          backgroundImage:
            "linear-gradient(rgba(0,29,69,.045) 1px, transparent 1px), linear-gradient(90deg, rgba(0,29,69,.045) 1px, transparent 1px)",
          backgroundSize: "72px 72px",
          backgroundPosition: `${(f * 0.25) % 72}px 0`,
        }}
      />
    </AbsoluteFill>
  );
};
