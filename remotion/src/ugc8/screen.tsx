import { AbsoluteFill, useCurrentFrame } from "remotion";
import { DM } from "./fonts";
import { C } from "./theme";
import { lerp01, S, springAt, TL, typed } from "./time";
import { Button, CardId, CARDS, Field, Fine, isLifted, L, Logo, PlanCard, Rect, StatusBar, Title, Tracker } from "./ui";

// The phone's screen for shot 2, on the shared clock. When an element is lifted off as a 3D
// card, its place on the screen shows an empty slot, so the card reads as having come out of it.

const even = (v: number) => Math.round(v / 2) * 2;
export const SCREEN_PX = { w: even(S.screen.w * S.px_per_pt), h: even(S.screen.h * S.px_per_pt) };

const Slot: React.FC<{ k: number; id: CardId }> = ({ k, id }) => {
  // the element's own footprint, faintly recessed: where the card came from
  const r = L[id];
  return (
    <div
      style={{
        position: "absolute",
        left: r.x * k,
        top: r.y * k,
        width: r.w * k,
        height: r.h * k,
        borderRadius: Math.min(CARDS[id].radius, 12) * k,
        background: "#F2F5F9",
        boxShadow: `inset 0 ${1 * k}px ${3 * k}px rgba(15,23,41,.06)`,
      }}
    />
  );
};

export const stateValue = (f: number) => typed("Florida", f, TL.typeState[0], TL.typeState[1]);
export const nameValue = (f: number) => typed("Jane", f, TL.typeName[0], TL.typeName[1]);
export const emailValue = (f: number) => typed("jane@example.com", f, TL.typeEmail[0], TL.typeEmail[1]);
export const stateFocused = (f: number) => f >= TL.typeState[0] - 6 && f < TL.typeName[0] - 2;
export const nameFocused = (f: number) => f >= TL.typeName[0] - 2 && f < TL.typeEmail[0];
export const emailFocused = (f: number) => f >= TL.typeEmail[0] && f < TL.tapButton;

const Step1: React.FC<{ k: number; f: number }> = ({ k, f }) => (
  <>
    <Title k={k} text="Tell us about you." />
    {isLifted("state", f) ? <Slot k={k} id="state" /> : (
      <Field k={k} f={f} r={L.state} label="Which state do you live in?" value={stateValue(f)} placeholder="Select your state" focused={stateFocused(f)} chevron />
    )}
    {isLifted("name", f) ? <Slot k={k} id="name" /> : (
      <Field k={k} f={f} r={L.name} label="First name" value={nameValue(f)} placeholder="" focused={nameFocused(f)} />
    )}
    <Field k={k} f={f} r={L.email} label="Email" value={emailValue(f)} placeholder="example@example.com" focused={emailFocused(f)} />
    {isLifted("button", f) ? <Slot k={k} id="button" /> : <Button k={k} f={f} r={L.button} label="Continue" tapAt={TL.tapButton} />}
  </>
);

const Step2: React.FC<{ k: number; f: number }> = ({ k, f }) => (
  <>
    <Title k={k} text="Choose your treatment." />
    {isLifted("plan", f) ? <Slot k={k} id="plan" /> : <PlanCard k={k} f={f} />}
    <Button k={k} f={f} r={L.button2} label="Continue" />
    <Fine k={k} r={L.fine} text="Prescription required. Subject to provider approval." />
  </>
);

const Review: React.FC<{ k: number; f: number }> = ({ k, f }) => {
  const p = springAt(f, TL.toReview[0] + 4, { damping: 13, stiffness: 160, mass: 0.8 });
  const dot = 0.55 + 0.45 * Math.sin(f / 4);
  const box: Rect = { x: 16, y: 372, w: 328, h: 66 };
  return (
    <>
      <div style={{ position: "absolute", left: 0, right: 0, top: 168 * k, display: "grid", placeItems: "center" }}>
        <div style={{ width: 84 * k, height: 84 * k, borderRadius: "50%", background: C.uiTint, display: "grid", placeItems: "center", transform: `scale(${0.7 + 0.3 * p})` }}>
          <svg width={44 * k} height={44 * k} viewBox="0 0 24 24">
            <path d="M12 2.5 4.5 5.4v5.9c0 4.9 3.2 8.8 7.5 10.2 4.3-1.4 7.5-5.3 7.5-10.2V5.4L12 2.5Z" fill={C.ui} />
            <path d="m8.4 12.1 2.5 2.5 4.8-5" stroke="#fff" strokeWidth={2.1} fill="none" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </div>
      </div>
      <div style={{ position: "absolute", left: 16 * k, right: 16 * k, top: 272 * k, textAlign: "center", fontFamily: DM }}>
        <div style={{ fontWeight: 700, fontSize: 23 * k, color: C.ink, letterSpacing: -0.3 * k }}>Thanks, Jane.</div>
        <div style={{ fontWeight: 500, fontSize: 14.5 * k, color: C.ink2, marginTop: 8 * k, lineHeight: 1.4 }}>
          A U.S.-licensed provider will review
          <br />
          your information next.
        </div>
      </div>
      <div style={{ position: "absolute", left: box.x * k, top: box.y * k, width: box.w * k, height: box.h * k, borderRadius: 14 * k, border: `${1.2 * k}px solid ${C.border}`, boxSizing: "border-box", display: "flex", alignItems: "center", padding: `0 ${16 * k}px`, gap: 12 * k, fontFamily: DM }}>
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 700, fontSize: 14.5 * k, color: C.ink }}>Licensed provider review</div>
          <div style={{ fontWeight: 500, fontSize: 12 * k, color: C.muted, marginTop: 2 * k }}>Prescription only if appropriate</div>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 6 * k, background: C.amberBg, color: C.amber, borderRadius: 999, padding: `${5 * k}px ${11 * k}px`, fontWeight: 700, fontSize: 12 * k }}>
          <span style={{ width: 7 * k, height: 7 * k, borderRadius: "50%", background: "#F59E0B", opacity: dot }} />
          In review
        </div>
      </div>
    </>
  );
};

const CONTENT_TOP = 140;

/** One page push: the old page slides left a third and dims, the new one comes in from the right. */
const Push: React.FC<{ k: number; t: number; from: React.ReactNode; to: React.ReactNode }> = ({ k, t, from, to }) => {
  const w = S.screen.w * k;
  return (
    <>
      {t < 1 ? (
        <div style={{ position: "absolute", inset: 0, transform: `translateX(${-0.3 * w * t}px)`, opacity: 1 - 0.6 * t }}>{from}</div>
      ) : null}
      {t > 0 ? (
        <div style={{ position: "absolute", inset: 0, transform: `translateX(${w * (1 - t)}px)` }}>
          {/* the incoming page's own background starts under the header, so the logo stays put */}
          <div style={{ position: "absolute", left: 0, right: 0, top: CONTENT_TOP * k, bottom: 0, background: C.white, boxShadow: t < 1 ? `${-12 * k}px 0 ${30 * k}px rgba(15,23,41,.08)` : "none" }} />
          {to}
        </div>
      ) : null}
    </>
  );
};

export const ScreenContent: React.FC<{ f: number; k: number }> = ({ f, k }) => {
  const t12 = lerp01(f, TL.toStep2[0], TL.toStep2[1]);
  const t2r = lerp01(f, TL.toReview[0], TL.toReview[1]);
  const showTracker = t2r < 1;
  return (
    <AbsoluteFill style={{ background: C.white, overflow: "hidden" }}>
      <StatusBar k={k} />
      <Logo k={k} />
      {showTracker ? (
        <div style={{ opacity: 1 - t2r }}>{isLifted("tracker", f) ? <SlotWrap k={k} /> : <Tracker k={k} f={f} />}</div>
      ) : null}
      <div style={{ position: "absolute", inset: 0 }}>
        {t2r <= 0 ? (
          <Push k={k} t={t12} from={<Step1 k={k} f={f} />} to={<Step2 k={k} f={f} />} />
        ) : (
          <Push k={k} t={t2r} from={<Step2 k={k} f={f} />} to={<Review k={k} f={f} />} />
        )}
      </div>
    </AbsoluteFill>
  );
};
const SlotWrap: React.FC<{ k: number }> = ({ k }) => <Slot k={k} id="tracker" />;

export const ScreenTexture: React.FC = () => {
  const f = useCurrentFrame();
  return <ScreenContent f={f} k={S.px_per_pt} />;
};
