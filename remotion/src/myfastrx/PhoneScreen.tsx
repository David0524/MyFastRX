import { AbsoluteFill, useCurrentFrame } from "remotion";
import "./brand";
import { C, DM } from "./brand";
import { OFFER, Offer } from "./offer";
import { Page, SIGNUP_FRAMES, T } from "./SignupFlow";
import { Touch } from "./Overlays";

// The phone's display for the Blender shot (blender/phone_shot.py maps this image
// sequence onto the screen). Same page and timings as SignupFlow, full bleed, with a
// status bar. 780 x 1688 = the screen's aspect (0.462).
export const SCREEN_W = 780;
export const SCREEN_H = 1688;
export const SCREEN_FRAMES = SIGNUP_FRAMES;

export const PhoneScreen: React.FC<{ offer?: Offer }> = ({ offer = OFFER }) => {
  const f = useCurrentFrame();
  const k = SCREEN_W / 360;
  const top = 44 * k; // status bar
  const pt = (x: number, y: number) => ({ x: x * k, y: top + y * k });
  const t1 = pt(250, 416);
  const tp = pt(260, 200);
  const t2 = pt(250, 352);
  return (
    <AbsoluteFill style={{ background: "#fff" }}>
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: 0,
          height: top,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: `0 ${28 * k}px`,
          fontFamily: DM,
          fontWeight: 600,
          fontSize: 15 * k,
          color: C.ink,
        }}
      >
        <span>9:41</span>
        <span style={{ display: "flex", gap: 4 * k, alignItems: "flex-end" }}>
          {[5, 7.5, 10, 12.5].map((h, i) => (
            <span key={i} style={{ width: 3.2 * k, height: h * k, background: C.ink, borderRadius: 1 * k }} />
          ))}
          <span
            style={{
              marginLeft: 6 * k,
              width: 24 * k,
              height: 12 * k,
              border: `${1.2 * k}px solid ${C.ink}`,
              borderRadius: 3 * k,
              padding: 1.5 * k,
            }}
          >
            <span style={{ display: "block", width: "80%", height: "100%", background: C.ink, borderRadius: 1 * k }} />
          </span>
        </span>
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top, bottom: 0 }}>
        <Page f={Math.min(f, T.dock - 1)} k={k} offer={offer} />
      </div>
      <Touch x={t1.x} y={t1.y} at={T.tap1} size={44 * k} />
      <Touch x={tp.x} y={tp.y} at={T.tapPlan} size={44 * k} />
      <Touch x={t2.x} y={t2.y} at={T.tap2} size={44 * k} />
    </AbsoluteFill>
  );
};
