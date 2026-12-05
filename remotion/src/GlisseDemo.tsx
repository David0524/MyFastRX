import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { Button, Glass } from "glisse";

// Glisse (Liquid Glass) demo: a glass card drifts across a moving gradient so
// the refraction has something to bend. Glisse injects its own styles.
export const GlisseDemo: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const t = frame / durationInFrames;
  const x = interpolate(frame, [0, durationInFrames], [-260, 260]);

  return (
    <AbsoluteFill
      style={{
        fontFamily: "-apple-system, BlinkMacSystemFont, \"Helvetica Neue\", Arial, sans-serif",
        background: `linear-gradient(${120 + t * 120}deg, #ff5f1f, #b3122e 40%, #2b0a3d 70%, #0a7cff)`,
      }}
    >
      {[0, 1, 2, 3, 4].map((i) => (
        <div
          key={i}
          style={{
            position: "absolute",
            left: `${10 + i * 20}%`,
            top: `${20 + ((i * 37 + frame * 0.6) % 60)}%`,
            width: 140,
            height: 140,
            borderRadius: 999,
            background: i % 2 ? "#fff" : "#ffd23f",
          }}
        />
      ))}
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center" }}>
        <Glass
          style={{
            transform: `translateX(${x}px)`,
            borderRadius: 48,
            padding: "40px 64px",
            display: "flex",
            gap: 24,
            alignItems: "center",
          }}
        >
          <span style={{ fontSize: 56, fontWeight: 700, color: "#fff" }}>Liquid Glass</span>
          <Button variant="filled" size="lg">
            Get started
          </Button>
        </Glass>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
