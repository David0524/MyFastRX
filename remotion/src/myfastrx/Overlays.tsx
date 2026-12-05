import { Img, interpolate, staticFile, useCurrentFrame } from "remotion";
import { C, DM, GEIST } from "./brand";
import { useLayout } from "./layout";
import { clamp, ease, pop } from "./motion";
import { OFFER, Offer } from "./offer";

// Overlays that sit over the host's footage. These are solid UI cards, never
// glass: glass would bend her (house rule: glass never distorts a person).
// All of them stay below her face, in the lower part of the safe zone.

type Rect = { x: number; y: number; w: number; h: number };

/** Where the provider chip docks; the signup panel shrinks into this rect. */
export const useChipRect = (): Rect => {
  const { tall } = useLayout();
  return tall ? { x: 140, y: 1070, w: 740, h: 150 } : { x: 130, y: 1110, w: 820, h: 160 };
};

const card: React.CSSProperties = {
  position: "absolute",
  background: "rgba(255,255,255,.97)",
  borderRadius: 32,
  boxShadow: "0 18px 50px rgba(0,29,69,.22), 0 2px 6px rgba(0,29,69,.08)",
  fontFamily: DM,
  color: C.ink,
};

const ShieldCheck: React.FC<{ size: number }> = ({ size }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <path d="M12 2.5 4 5.5v6c0 5 3.4 8.9 8 10 4.6-1.1 8-5 8-10v-6l-8-3Z" fill={C.siteBlue} />
    <path d="m8.2 12.2 2.6 2.6 5-5.2" stroke="#fff" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

/** The chip's content, also drawn inside the signup panel as it docks. */
export const ProviderChipBody: React.FC<{ frame: number; h: number }> = ({ frame, h }) => {
  const pulse = 0.55 + 0.45 * Math.sin(frame / 5);
  return (
    <div style={{ display: "flex", alignItems: "center", height: "100%", padding: `0 ${h * 0.2}px`, gap: h * 0.16 }}>
      <ShieldCheck size={h * 0.46} />
      <div style={{ flex: 1, minWidth: 0 }}>
        <div style={{ fontSize: h * 0.2, fontWeight: 700, whiteSpace: "nowrap" }}>Licensed provider review</div>
        <div style={{ fontSize: h * 0.15, color: C.muted, marginTop: h * 0.03, whiteSpace: "nowrap" }}>
          Your intake is with a U.S.-licensed provider
        </div>
      </div>
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: h * 0.06,
          background: "#FFF7E6",
          color: "#9A5B00",
          borderRadius: 999,
          padding: `${h * 0.05}px ${h * 0.11}px`,
          fontSize: h * 0.14,
          fontWeight: 600,
          whiteSpace: "nowrap",
        }}
      >
        <span style={{ width: h * 0.07, height: h * 0.07, borderRadius: "50%", background: "#F59E0B", opacity: pulse }} />
        In review
      </div>
    </div>
  );
};

/** Shot 4: already docked when the shot opens (it arrived out of the signup panel). */
export const ProviderChip: React.FC = () => {
  const f = useCurrentFrame();
  const r = useChipRect();
  return (
    <div style={{ ...card, left: r.x, top: r.y, width: r.w, height: r.h, borderRadius: r.h * 0.3 }}>
      <ProviderChipBody frame={f} h={r.h} />
    </div>
  );
};

/** Shot 1: the headline over her headroom, from frame 1. */
export const Headline: React.FC<{ text: string }> = ({ text }) => {
  const { tall, cx } = useLayout();
  const top = tall ? 290 : 70;
  return (
    <div
      style={{
        position: "absolute",
        left: cx,
        top,
        transform: "translateX(-50%)",
        background: "rgba(255,255,255,.9)",
        borderRadius: 28,
        padding: "18px 40px 22px",
        fontFamily: GEIST,
        fontWeight: 700,
        fontSize: tall ? 78 : 84,
        letterSpacing: -1.5,
        color: C.navy,
        whiteSpace: "nowrap",
        boxShadow: "0 10px 30px rgba(0,29,69,.12)",
      }}
    >
      {text}
    </div>
  );
};

/** Shot 5: an iOS-style banner that drops in over the doorstep shot. */
export const ShippedBanner: React.FC<{ start?: number }> = ({ start = 12 }) => {
  const f = useCurrentFrame();
  const { tall, safe } = useLayout();
  const p = pop(f, start);
  const y = interpolate(p, [0, 1], [-260, tall ? safe.y + 10 : safe.y + 10]);
  const w = tall ? 800 : 880;
  return (
    <div style={{ ...card, left: (1080 - w) / 2, top: y, width: w, padding: "26px 30px", borderRadius: 40 }}>
      <div style={{ display: "flex", gap: 22, alignItems: "center" }}>
        <div style={{ width: 84, height: 84, borderRadius: 20, background: "#EEF4FF", display: "grid", placeItems: "center" }}>
          <Img src={staticFile("logo_icon_blue.png")} style={{ width: 60 }} />
        </div>
        <div style={{ flex: 1 }}>
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 26, color: C.muted, fontWeight: 600 }}>
            <span>MyFastRx</span>
            <span>now</span>
          </div>
          <div style={{ fontSize: 34, fontWeight: 700, marginTop: 4 }}>Shipped from a U.S. pharmacy</div>
          <div style={{ fontSize: 27, color: C.ink2, marginTop: 2 }}>If prescribed, straight to your door</div>
        </div>
      </div>
    </div>
  );
};

/** Shot 6: the price card. "Introductory offer" always sits directly beneath the price. */
export const PriceCard: React.FC<{ start?: number; offer?: Offer }> = ({ start = 18, offer = OFFER }) => {
  const f = useCurrentFrame();
  const { tall } = useLayout();
  const p = pop(f, start);
  const w = tall ? 680 : 740;
  const top = tall ? 815 : 860;
  return (
    <div
      style={{
        ...card,
        left: (1080 - w) / 2,
        top,
        width: w,
        padding: "24px 36px 26px",
        transform: `translateY(${(1 - p) * 60}px) scale(${0.9 + 0.1 * p})`,
        opacity: Math.min(1, p * 1.5),
        textAlign: "center",
      }}
    >
      <div style={{ fontSize: 32, fontWeight: 600, color: C.siteBlue }}>{offer.product}</div>
      <div style={{ display: "flex", justifyContent: "center", alignItems: "baseline", gap: 18, marginTop: 6 }}>
        <span style={{ fontSize: 40, fontWeight: 600, color: C.ink2 }}>{offer.priceLead}</span>
        <span style={{ fontFamily: GEIST, fontSize: 112, fontWeight: 700, color: C.navy, letterSpacing: -3, lineHeight: 1 }}>
          {offer.price}
        </span>
      </div>
      <div style={{ fontSize: 30, fontWeight: 500, color: C.ink2, marginTop: 8 }}>{offer.qualifier}</div>
      <div style={{ fontSize: 28, marginTop: 10, fontWeight: 600, color: C.ink, display: "flex", justifyContent: "center", gap: 12 }}>
        <span style={{ color: C.green }}>✓</span> {offer.noFees}
      </div>
    </div>
  );
};

/** Touch indicator: a soft grey dot that presses and ripples. */
export const Touch: React.FC<{ x: number; y: number; at: number; size?: number }> = ({ x, y, at, size = 90 }) => {
  const f = useCurrentFrame();
  const t = f - at;
  if (t < -6 || t > 18) return null;
  const inP = ease(f, at - 6, 6);
  const out = interpolate(t, [4, 18], [1, 0], clamp);
  const ring = interpolate(t, [0, 16], [1, 2.2], clamp);
  return (
    <>
      <div
        style={{
          position: "absolute",
          left: x - size / 2,
          top: y - size / 2,
          width: size,
          height: size,
          borderRadius: "50%",
          background: "rgba(40,48,64,.32)",
          transform: `scale(${0.8 + 0.2 * inP})`,
          opacity: inP * out,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: x - size / 2,
          top: y - size / 2,
          width: size,
          height: size,
          borderRadius: "50%",
          border: "3px solid rgba(40,48,64,.35)",
          transform: `scale(${ring})`,
          opacity: t >= 0 ? out : 0,
        }}
      />
    </>
  );
};

/** Shot 7: the CTA pill, then a tap on it. */
export const CtaPill: React.FC<{ start?: number; tapAt?: number; offer?: Offer }> = ({
  start = 100,
  tapAt = 128,
  offer = OFFER,
}) => {
  const f = useCurrentFrame();
  const { tall } = useLayout();
  const p = pop(f, start);
  const press = f >= tapAt && f < tapAt + 6 ? 0.95 : 1;
  const w = tall ? 600 : 640;
  const top = tall ? 1120 : 1170;
  const h = 104;
  return (
    <>
      <div
        style={{
          position: "absolute",
          left: (1080 - w) / 2,
          top,
          width: w,
          height: h,
          borderRadius: 999,
          background: C.siteBlue,
          color: "#fff",
          fontFamily: DM,
          fontWeight: 700,
          fontSize: 42,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: 16,
          boxShadow: "0 16px 40px rgba(60,131,246,.45)",
          transform: `scale(${p * press})`,
        }}
      >
        {offer.cta} <span style={{ fontSize: 46 }}>›</span>
      </div>
      <Touch x={540 + 120} y={top + h / 2 + 10} at={tapAt} />
    </>
  );
};
