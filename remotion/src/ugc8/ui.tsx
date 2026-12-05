import { Img, interpolate, staticFile } from "remotion";
import "./fonts";
import { DM } from "./fonts";
import { C } from "./theme";
import { clamp, expo, lerp01, S, springAt, TL } from "./time";
import { OFFER } from "./offer";

// The MyFastRx checkout, redrawn for the film in points (k = px per pt). Every element's
// rect comes from spec.json so Blender can lift the same element off the screen as a card.

export type Rect = { x: number; y: number; w: number; h: number };
export const L = S.layout as Record<string, Rect>;
export type CardId = "tracker" | "state" | "name" | "button" | "plan";
export const CARD_IDS: CardId[] = ["tracker", "state", "name", "button", "plan"];

/** Each lifted element as a card: its rect plus padding. */
export const CARDS = S.cards as Record<CardId, { pad: number; radius: number; thick: number }>;
export const cardRect = (id: CardId): Rect => {
  const r = L[id];
  const p = CARDS[id].pad;
  return { x: r.x - p, y: r.y - p, w: r.w + 2 * p, h: r.h + 2 * p };
};

/** Is element `id` off the screen (lifted as a card) at frame f? */
export const isLifted = (id: CardId, f: number) => {
  if (id === "plan") return f >= TL.planLift[0] && f < TL.planLand[1];
  const up = (TL.lift as Record<string, number>)[id];
  const down = (TL.land as Record<string, number>)[id] + TL.land.dur;
  return f >= up && f < down;
};

const abs = (r: Rect, k: number, extra: React.CSSProperties = {}): React.CSSProperties => ({
  position: "absolute",
  left: r.x * k,
  top: r.y * k,
  width: r.w * k,
  height: r.h * k,
  ...extra,
});

// ------------------------------------------------------------------ pieces

export const StatusBar: React.FC<{ k: number }> = ({ k }) => (
  <div
    style={{
      position: "absolute",
      left: 0,
      right: 0,
      top: 0,
      height: S.screen.statusBar * k,
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      padding: `${6 * k}px ${34 * k}px 0`,
      fontFamily: DM,
      fontWeight: 700,
      fontSize: 15 * k,
      color: C.ink,
    }}
  >
    <span style={{ letterSpacing: -0.2 * k }}>9:41</span>
    <span style={{ display: "flex", alignItems: "center", gap: 6 * k }}>
      <span style={{ display: "flex", alignItems: "flex-end", gap: 2 * k, height: 11 * k }}>
        {[4, 6, 8.5, 11].map((h, i) => (
          <span key={i} style={{ width: 3 * k, height: h * k, background: C.ink, borderRadius: 1 * k }} />
        ))}
      </span>
      <svg width={15 * k} height={11 * k} viewBox="0 0 15 11">
        <path d="M7.5 2.2c2.2 0 4.2.9 5.7 2.3l1.1-1.2A9.4 9.4 0 0 0 7.5.6 9.4 9.4 0 0 0 .7 3.3l1.1 1.2a8 8 0 0 1 5.7-2.3Zm0 3.1c1.4 0 2.6.5 3.6 1.4l1.1-1.2A6.8 6.8 0 0 0 7.5 3.7 6.8 6.8 0 0 0 2.8 5.5l1.1 1.2c1-.9 2.2-1.4 3.6-1.4Zm0 3.1c.6 0 1.1.2 1.5.6L7.5 10.6 6 9c.4-.4.9-.6 1.5-.6Z" fill={C.ink} />
      </svg>
      <span style={{ width: 25 * k, height: 12 * k, border: `${1.1 * k}px solid ${C.ink}`, borderRadius: 3.5 * k, padding: 1.6 * k, opacity: 0.9 }}>
        <span style={{ display: "block", width: "78%", height: "100%", background: C.ink, borderRadius: 1.8 * k }} />
      </span>
    </span>
  </div>
);

export const Logo: React.FC<{ k: number }> = ({ k }) => (
  <div style={abs(L.logo, k, { display: "grid", placeItems: "center" })}>
    <Img src={staticFile("logo_myfastrx_official.jpg")} style={{ height: L.logo.h * k, mixBlendMode: "multiply" }} />
  </div>
);

export const Tracker: React.FC<{ k: number; f: number; inCard?: boolean }> = ({ k, f, inCard }) => {
  const fill = lerp01(f, TL.progress[0], TL.progress[1]);
  const step = fill >= 0.98 ? 2 : 1;
  const r = L.tracker;
  const x0 = 104;
  const x1 = r.w - 12;
  const dots = [0, 1, 2, 3].map((i) => x0 + ((x1 - x0) * i) / 3);
  const pop2 = step === 2 ? springAt(f, TL.progress[1] - 2) : 0;
  return (
    <div style={inCard ? { position: "relative", width: r.w * k, height: r.h * k } : abs(r, k)}>
      <div style={{ position: "absolute", left: 0, top: 0, height: r.h * k, display: "flex", alignItems: "center", fontFamily: DM, fontWeight: 600, fontSize: 12.5 * k, color: C.ink }}>
        Step {step} of 4
      </div>
      <div style={{ position: "absolute", left: dots[0] * k, width: (x1 - x0) * k, top: (r.h / 2 - 0.75) * k, height: 1.5 * k, background: C.border }} />
      <div style={{ position: "absolute", left: dots[0] * k, width: (dots[1] - dots[0]) * fill * k, top: (r.h / 2 - 0.75) * k, height: 1.5 * k, background: C.ui }} />
      {dots.map((x, i) => {
        const on = i === 0 || (i === 1 && step === 2);
        const s = i === 1 && step === 2 ? 0.85 + 0.15 * pop2 : 1;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: (x - 13) * k,
              top: (r.h / 2 - 13) * k,
              width: 26 * k,
              height: 26 * k,
              borderRadius: "50%",
              background: on ? C.ui : C.white,
              border: `${1.5 * k}px solid ${on ? C.ui : C.border}`,
              color: on ? C.white : C.faint,
              display: "grid",
              placeItems: "center",
              fontFamily: DM,
              fontWeight: 700,
              fontSize: 12 * k,
              transform: `scale(${s})`,
              boxSizing: "border-box",
            }}
          >
            {i + 1}
          </div>
        );
      })}
    </div>
  );
};

export const Title: React.FC<{ k: number; text: string; r?: Rect }> = ({ k, text, r = L.title }) => (
  <div style={abs(r, k, { fontFamily: DM, fontWeight: 700, fontSize: 21 * k, letterSpacing: -0.3 * k, color: C.ink, lineHeight: `${r.h * k}px` })}>{text}</div>
);

export const Field: React.FC<{
  k: number;
  f: number;
  label: string;
  value: string;
  placeholder: string;
  focused: boolean;
  r: Rect;
  inCard?: boolean;
  chevron?: boolean;
}> = ({ k, f, label, value, placeholder, focused, r, inCard, chevron }) => {
  const caret = focused && Math.floor(f / 8) % 2 === 0;
  return (
    <div style={inCard ? { position: "relative", width: r.w * k, height: r.h * k } : abs(r, k)}>
      <div style={{ fontFamily: DM, fontWeight: 600, fontSize: 13 * k, color: C.ink, height: 18 * k, lineHeight: `${18 * k}px` }}>
        {label} <span style={{ color: "#EF4444" }}>*</span>
      </div>
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          bottom: 0,
          height: 46 * k,
          borderRadius: 9 * k,
          background: focused ? C.white : C.field,
          border: `${(focused ? 1.6 : 1) * k}px solid ${focused ? C.ui : C.border}`,
          boxShadow: focused ? `0 0 0 ${3.5 * k}px rgba(60,131,246,.16)` : "none",
          boxSizing: "border-box",
          display: "flex",
          alignItems: "center",
          padding: `0 ${14 * k}px`,
          fontFamily: DM,
          fontSize: 15.5 * k,
          fontWeight: 500,
          color: value ? C.ink : C.faint,
        }}
      >
        <span>{value || (focused ? "" : placeholder)}</span>
        {caret ? <span style={{ width: 1.6 * k, height: 19 * k, background: C.ui, marginLeft: 1 * k, borderRadius: 1 * k }} /> : null}
        {chevron ? (
          <svg style={{ marginLeft: "auto" }} width={14 * k} height={14 * k} viewBox="0 0 14 14">
            <path d="M3.5 5.5 7 9l3.5-3.5" stroke={C.muted} strokeWidth={1.6} fill="none" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        ) : null}
      </div>
    </div>
  );
};

/** A touch: a soft disc that presses in, then a ring that opens. at = frame of contact. */
export const Ripple: React.FC<{ k: number; f: number; at: number; x: number; y: number; ringColor?: string }> = ({ k, f, at, x, y, ringColor = "rgba(255,255,255,.75)" }) => {
  const t = f - at;
  if (t < -5 || t > 14) return null;
  const inP = lerp01(f, at - 5, at);
  const dot = interpolate(t, [1, 6], [1, 0], clamp);     // the fingertip lifts right after the tap
  const fade = interpolate(t, [2, 14], [1, 0], clamp);
  const ring = expo(f, at, 14);
  const size = 40 * k;
  return (
    <>
      <div style={{ position: "absolute", left: x * k - size / 2, top: y * k - size / 2, width: size, height: size, borderRadius: "50%", background: "rgba(15,23,41,.16)", transform: `scale(${0.75 + 0.25 * inP})`, opacity: inP * dot }} />
      <div style={{ position: "absolute", left: x * k - size / 2, top: y * k - size / 2, width: size, height: size, borderRadius: "50%", border: `${2 * k}px solid ${ringColor}`, transform: `scale(${1 + 1.6 * ring})`, opacity: t >= 0 ? fade : 0 }} />
    </>
  );
};

export const Button: React.FC<{ k: number; f: number; label: string; r: Rect; tapAt?: number; inCard?: boolean }> = ({ k, f, label, r, tapAt, inCard }) => {
  const pressed = tapAt !== undefined && f >= tapAt && f < tapAt + 7;
  return (
    <div style={inCard ? { position: "relative", width: r.w * k, height: r.h * k } : abs(r, k)}>
      <div
        style={{
          position: "absolute",
          inset: 0,
          borderRadius: 10 * k,
          background: pressed ? C.uiDark : C.ui,
          color: C.white,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: 6 * k,
          fontFamily: DM,
          fontWeight: 700,
          fontSize: 16.5 * k,
          letterSpacing: 0.1 * k,
          overflow: "hidden",
        }}
      >
        {label}
        <svg width={14 * k} height={14 * k} viewBox="0 0 14 14">
          <path d="M5 3l4 4-4 4" stroke="#fff" strokeWidth={2} fill="none" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        {tapAt !== undefined ? <Ripple k={k} f={f} at={tapAt} x={r.w * 0.62} y={r.h * 0.55} /> : null}
      </div>
    </div>
  );
};

export const PlanCard: React.FC<{ k: number; f: number; inCard?: boolean }> = ({ k, f, inCard }) => {
  const r = L.plan;
  const on = f >= TL.tapPlan + 1;
  const pop = on ? springAt(f, TL.tapPlan + 1, { damping: 11, stiffness: 220, mass: 0.6 }) : 0;
  const row = (t: string) => (
    <div style={{ display: "flex", alignItems: "center", gap: 8 * k, fontFamily: DM, fontWeight: 500, fontSize: 13 * k, color: C.ink2, height: 21 * k }}>
      <svg width={15 * k} height={15 * k} viewBox="0 0 16 16">
        <circle cx="8" cy="8" r="8" fill="#DCFCE7" />
        <path d="M4.6 8.2l2.2 2.2 4.6-4.8" stroke={C.green} strokeWidth={1.8} fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      {t}
    </div>
  );
  return (
    <div style={inCard ? { position: "relative", width: r.w * k, height: r.h * k } : abs(r, k)}>
      <div
        style={{
          position: "absolute",
          inset: 0,
          borderRadius: 14 * k,
          background: on ? "#F5F9FF" : C.white,
          border: `${(on ? 2 : 1.2) * k}px solid ${on ? C.ui : C.border}`,
          boxSizing: "border-box",
          padding: `${16 * k}px ${18 * k}px`,
          fontFamily: DM,
          overflow: "hidden",
        }}
      >
        <div style={{ fontWeight: 700, fontSize: 14 * k, color: C.ui, letterSpacing: 0.1 * k }}>{OFFER.product}</div>
        <div style={{ display: "flex", alignItems: "baseline", gap: 7 * k, marginTop: 8 * k }}>
          <span style={{ fontWeight: 600, fontSize: 14 * k, color: C.ink2 }}>{OFFER.priceLead}</span>
          <span style={{ fontWeight: 700, fontSize: 46 * k, color: C.navy, letterSpacing: -1.2 * k, lineHeight: 1 }}>{OFFER.price}</span>
        </div>
        <div style={{ fontWeight: 600, fontSize: 13 * k, color: C.ink2, marginTop: 4 * k }}>{OFFER.qualifier}</div>
        <div style={{ height: 1 * k, background: C.border, margin: `${13 * k}px 0 ${10 * k}px` }} />
        {row("Provider review included")}
        {row("Medication and shipping, if prescribed")}
        {row(OFFER.noFees)}
        <div
          style={{
            position: "absolute",
            right: 16 * k,
            top: 16 * k,
            width: 24 * k,
            height: 24 * k,
            borderRadius: "50%",
            border: `${1.6 * k}px solid ${on ? C.ui : C.border}`,
            background: on ? C.ui : C.white,
            boxSizing: "border-box",
            display: "grid",
            placeItems: "center",
            transform: `scale(${on ? 0.6 + 0.4 * pop : 1})`,
          }}
        >
          {on ? (
            <svg width={13 * k} height={13 * k} viewBox="0 0 14 14">
              <path d="M3 7.3l2.6 2.6L11 4.4" stroke="#fff" strokeWidth={2.2} fill="none" strokeLinecap="round" strokeLinejoin="round" strokeDasharray={14} strokeDashoffset={14 * (1 - Math.min(1, pop * 1.4))} />
            </svg>
          ) : null}
        </div>
        <Ripple k={k} f={f} at={TL.tapPlan} x={r.w * 0.8} y={r.h * 0.4} ringColor="rgba(60,131,246,.45)" />
      </div>
    </div>
  );
};

export const Fine: React.FC<{ k: number; text: string; r: Rect }> = ({ k, text, r }) => (
  <div style={abs(r, k, { fontFamily: DM, fontWeight: 500, fontSize: 11 * k, color: C.muted, textAlign: "center", lineHeight: `${r.h * k}px` })}>{text}</div>
);
