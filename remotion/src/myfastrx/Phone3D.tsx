import { AbsoluteFill, Img, staticFile, useCurrentFrame } from "remotion";
import { Backdrop } from "./Backdrop";
import { C, DM } from "./brand";
import { useLayout } from "./layout";
import { ease } from "./motion";
import { SIGNUP_FRAMES, T } from "./SignupFlow";

// Shots 2-3 in 3D: the Blender render (blender/phone_shot.py) over the brand backdrop.
// The render is an RGBA PNG sequence in public/<dir>/phone_0001.png ... phone_0150.png,
// on the same 150-frame clock as the screen content, so the stage labels line up.
export const PHONE3D_FRAMES = SIGNUP_FRAMES;

export const Phone3D: React.FC<{ dir?: string }> = ({ dir = "3d/ugc8_phone_4x5" }) => {
  const f = useCurrentFrame();
  const { tall, cx, H } = useLayout();
  const stage = f < T.slide + 7 ? 0 : 1;
  const labels = ["Start online", "Pick your plan"];
  const labelIn = ease(f, stage === 0 ? 10 : T.slide + 7, 10) * (1 - ease(f, T.dock, 8));
  return (
    <AbsoluteFill>
      <Backdrop />
      <Img
        src={staticFile(`${dir}/phone_${String(f + 1).padStart(4, "0")}.png`)}
        style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover" }}
      />
      <div
        style={{
          position: "absolute",
          left: cx,
          top: tall ? 1150 : H - 130,
          transform: `translateX(-50%) translateY(${(1 - labelIn) * 20}px)`,
          opacity: labelIn,
          display: "flex",
          alignItems: "center",
          gap: 18,
          fontFamily: DM,
          fontWeight: 700,
          fontSize: 44,
          color: C.navy,
          whiteSpace: "nowrap",
        }}
      >
        <span
          style={{
            width: 58,
            height: 58,
            borderRadius: "50%",
            background: C.siteBlue,
            color: "#fff",
            fontSize: 30,
            display: "grid",
            placeItems: "center",
          }}
        >
          {stage + 1}
        </span>
        {labels[stage]}
      </div>
    </AbsoluteFill>
  );
};
