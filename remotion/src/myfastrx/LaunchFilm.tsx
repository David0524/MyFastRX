import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { Glass } from "glisse";
import { Backdrop } from "./Backdrop";
import { C, GEIST } from "./brand";
import { useLayout } from "./layout";
import { clamp, ease } from "./motion";

// Hook B: 2 s of SaaS-launch kinetic type, then a hard cut to her
// ("Okay, but what does that actually mean?"). Lines rise out of a mask line
// (house motion: no opacity fades); a clear glass pill sweeps across the type.
export const LAUNCH_FRAMES = 60;

const lines = [
  { text: "Introducing", at: 0, color: C.siteBlue },
  { text: "a simpler way", at: 12, color: C.navy },
  { text: "to start", at: 24, color: C.navy },
  { text: "GLP-1 care.", at: 32, color: C.navy },
];

export const LaunchFilm: React.FC = () => {
  const f = useCurrentFrame();
  const { tall, cx, safe } = useLayout();
  const size = tall ? 108 : 116;
  const lh = size * 1.12;
  const top = safe.y + safe.h / 2 - (lines.length * lh) / 2 - (tall ? 40 : 0);
  const sweep = interpolate(f, [6, 56], [-0.35, 1.15], clamp);
  return (
    <AbsoluteFill>
      <Backdrop />
      {lines.map((l, i) => {
        const p = ease(f, l.at, 10);
        return (
          <div key={i} style={{ position: "absolute", left: 0, right: 0, top: top + i * lh, height: lh, overflow: "hidden" }}>
            <div
              style={{
                textAlign: "center",
                paddingLeft: cx * 2 - 1080,
                fontFamily: GEIST,
                fontWeight: 700,
                fontSize: size,
                letterSpacing: -3,
                lineHeight: `${lh}px`,
                color: l.color,
                transform: `translateY(${(1 - p) * lh}px)`,
              }}
            >
              {l.text}
            </div>
          </div>
        );
      })}
      <Glass
        variant="clear"
        style={{
          position: "absolute",
          left: sweep * 1080 - 150,
          top: top + lh * 1.5,
          width: 300,
          height: lh * 1.4,
          borderRadius: 999,
          transform: "rotate(-8deg)",
        }}
      >
        <div />
      </Glass>
    </AbsoluteFill>
  );
};
