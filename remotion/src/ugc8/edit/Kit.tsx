// The graphics of the cut. Two kits: the product world's (the 3D renders, the end card) and her world's quieter
// one (warm-white cards with soft shadows; never glass over her, never over her face).
import { AbsoluteFill, Easing, Img, interpolate, OffthreadVideo, staticFile, useCurrentFrame } from "remotion";
import { DM, GEIST } from "../fonts";
import { OFFER } from "../offer";
import { C } from "../theme";
import { clamp, expo, lerp01, out, springAt } from "../time";
import { DISCLAIMER, Fmt, geo, Geo, RX_LINE } from "./timeline";

// ------------------------------------------------------------------------------------------ her world: placeholder
/** A timed stand-in for a Higgsfield take: a warm, softly moving plate with a slate. Reads as an animatic frame. */
export const HerPlate: React.FC<{ fmt: Fmt; shot: string; scene: string; line: string; dur: number }> = ({ fmt, shot, scene, line, dur }) => {
  const f = useCurrentFrame();
  const g = geo(fmt);
  const dx = Math.sin(f / 37) * 18;
  const dy = Math.cos(f / 43) * 12;
  const grainSeed = Math.floor(f / 2);
  return (
    <AbsoluteFill style={{ background: "#C9AE95", overflow: "hidden" }}>
      <AbsoluteFill
        style={{
          background: `radial-gradient(70% 55% at ${52 + dx / 20}% ${34 + dy / 20}%, #F6E9DA 0%, #E3CBB2 38%, #BF9F84 72%, #8E715D 100%)`,
        }}
      />
      {/* window light: a soft warm bloom drifting like a handheld frame */}
      <div style={{ position: "absolute", left: g.W * 0.58 + dx, top: g.H * 0.08 + dy, width: g.W * 0.7, height: g.W * 0.7, borderRadius: "50%", background: "radial-gradient(closest-side, rgba(255,246,228,.75), rgba(255,246,228,0))" }} />
      <svg width={g.W} height={g.H} style={{ position: "absolute", inset: 0, opacity: 0.16, mixBlendMode: "overlay" }}>
        <filter id={`n${grainSeed}`}>
          <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed={grainSeed} />
        </filter>
        <rect width="100%" height="100%" filter={`url(#n${grainSeed})`} />
      </svg>
      {/* slate */}
      <div style={{ position: "absolute", left: g.cx - 300, width: 600, top: fmt === "4x5" ? 300 : 520, textAlign: "center", fontFamily: DM, color: "rgba(58,40,28,.78)" }}>
        <div style={{ fontWeight: 700, fontSize: 22, letterSpacing: 4, textTransform: "uppercase" }}>{shot}</div>
        <div style={{ fontWeight: 600, fontSize: 40, marginTop: 10, color: "rgba(46,30,20,.86)" }}>{scene}</div>
        <div style={{ height: 2, width: 64, margin: "22px auto", background: "rgba(58,40,28,.35)" }} />
        <div style={{ fontWeight: 400, fontStyle: "italic", fontSize: 27, lineHeight: 1.4 }}>“{line}”</div>
        <div style={{ fontWeight: 600, fontSize: 19, letterSpacing: 2.5, marginTop: 22, textTransform: "uppercase", opacity: 0.7 }}>
          Higgsfield take to come · {(dur / 30).toFixed(1)} s
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------------------------------ headline
/** "Healthcare, simplified." Each word rises out of a mask line, blur to sharp. */
export const Headline: React.FC<{ fmt: Fmt; at: number; outAt?: number; color?: string; y?: number; size?: number }> = ({ fmt, at, outAt, color = C.navy, y, size: sizeIn }) => {
  const size = sizeIn ?? (fmt === "4x5" ? 92 : 78);
  const f = useCurrentFrame();
  const g = geo(fmt);
  const ws = ["Healthcare,", "simplified."];
  const leave = outAt !== undefined ? lerp01(f, outAt, outAt + 8, Easing.in(Easing.cubic)) : 0;
  return (
    <div style={{ position: "absolute", left: g.cx - g.maxW / 2, width: g.maxW, top: y ?? g.top, display: "flex", justifyContent: "center", gap: size * 0.26, fontFamily: GEIST, fontWeight: 700, fontSize: size, letterSpacing: -size * 0.035, color }}>
      {ws.map((w, i) => {
        const p = expo(f, at + i * 5, 18);
        return (
          <div key={w} style={{ overflow: "hidden", paddingBottom: size * 0.14, marginBottom: -size * 0.14 }}>
            <div style={{ transform: `translateY(${(1 - p) * 105 + leave * -105}%)`, filter: `blur(${(1 - p) * 10 + leave * 8}px)`, opacity: Math.min(1, p * 1.4) * (1 - leave) }}>{w}</div>
          </div>
        );
      })}
    </div>
  );
};

// ------------------------------------------------------------------------------------------ warm card (her kit)
const warmCard: React.CSSProperties = {
  background: "rgba(255,253,250,.96)",
  borderRadius: 30,
  boxShadow: "0 24px 60px rgba(60,38,20,.22), 0 3px 10px rgba(60,38,20,.12)",
  fontFamily: DM,
  color: C.ink,
};

const rise = (f: number, at: number) => {
  const s = springAt(f, at, { damping: 15, stiffness: 190, mass: 0.75 });
  return { transform: `translateY(${(1 - s) * 60}px) scale(${0.94 + 0.06 * s})`, opacity: Math.min(1, s * 1.8) };
};

const Shield: React.FC<{ s: number }> = ({ s }) => (
  <div style={{ width: s, height: s, borderRadius: s / 2, background: C.uiTint, display: "grid", placeItems: "center", flex: "none" }}>
    <svg width={s * 0.5} height={s * 0.5} viewBox="0 0 24 24">
      <path d="M12 2.5l7.5 3v6.2c0 4.6-3.2 8.3-7.5 9.8-4.3-1.5-7.5-5.2-7.5-9.8V5.5z" fill={C.ui} />
      <path d="M8.3 12.2l2.5 2.5 4.9-5" stroke="#fff" strokeWidth={2.2} fill="none" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  </div>
);

/** Shot 3: the status the CG ended on, docked under her. */
export const StatusCard: React.FC<{ g: Geo; at: number }> = ({ g, at }) => {
  const f = useCurrentFrame();
  const pulse = 0.5 + 0.5 * Math.sin((f - at) / 5);
  const w = Math.min(g.maxW, 860);
  return (
    <div style={{ position: "absolute", left: g.cx - w / 2, width: w, top: g.cardTop + 40, ...rise(f, at) }}>
      <div style={{ ...warmCard, display: "flex", alignItems: "center", gap: 24, padding: "28px 30px" }}>
        <Shield s={84} />
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 700, fontSize: 38, letterSpacing: -0.6 }}>Licensed provider review</div>
          <div style={{ fontWeight: 500, fontSize: 27, color: C.muted, marginTop: 4 }}>Prescription only if appropriate</div>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 10, background: C.amberBg, color: C.amber, borderRadius: 999, padding: "12px 20px", fontWeight: 700, fontSize: 26, flex: "none" }}>
          <div style={{ width: 12, height: 12, borderRadius: 6, background: "#F59E0B", boxShadow: `0 0 0 ${4 + pulse * 5}px rgba(245,158,11,${0.25 * (1 - pulse)})` }} />
          In review
        </div>
      </div>
    </div>
  );
};

/** Shot 4: the shipping notification drops in from the top. "Shipped" always with "if prescribed". */
export const ShippedNote: React.FC<{ g: Geo; at: number }> = ({ g, at }) => {
  const f = useCurrentFrame();
  const s = springAt(f, at, { damping: 14, stiffness: 210, mass: 0.7 });
  const w = Math.min(g.maxW, 860);
  return (
    <div style={{ position: "absolute", left: g.cx - w / 2, width: w, top: g.top - 20, transform: `translateY(${(1 - s) * -180}px)`, opacity: Math.min(1, s * 2) }}>
      <div style={{ ...warmCard, borderRadius: 34, display: "flex", alignItems: "center", gap: 22, padding: "24px 28px" }}>
        <div style={{ width: 80, height: 80, borderRadius: 20, background: C.white, boxShadow: "inset 0 0 0 2px #E8EDF4", display: "grid", placeItems: "center", flex: "none" }}>
          <Img src={staticFile("logo_icon_blue.png")} style={{ width: 54 }} />
        </div>
        <div style={{ flex: 1 }}>
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 23, fontWeight: 600, color: C.muted }}>
            <span>MyFastRx</span>
            <span>now</span>
          </div>
          <div style={{ fontWeight: 700, fontSize: 35, marginTop: 2, letterSpacing: -0.5 }}>Shipped to your door</div>
          <div style={{ fontWeight: 500, fontSize: 27, color: C.ink2, marginTop: 2 }}>Only if prescribed by a licensed provider</div>
        </div>
      </div>
    </div>
  );
};

const Check: React.FC<{ s: number; draw?: number }> = ({ s, draw = 1 }) => (
  <svg width={s} height={s} viewBox="0 0 24 24">
    <circle cx={12} cy={12} r={11} fill="#DCFCE7" />
    <path d="M7 12.4l3.2 3.2L17 8.8" stroke={C.green} strokeWidth={2.6} fill="none" strokeLinecap="round" strokeLinejoin="round" strokeDasharray={16} strokeDashoffset={16 * (1 - draw)} />
  </svg>
);

/** Shot 5: the price card ("Starting at $69" with "Introductory offer" directly beneath), then the CTA with a tap. */
export const PriceCard: React.FC<{ g: Geo; at: number; ctaAt: number; tapAt: number }> = ({ g, at, ctaAt, tapAt }) => {
  const f = useCurrentFrame();
  const w = Math.min(g.maxW, 820);
  const s = springAt(f, ctaAt, { damping: 13, stiffness: 220, mass: 0.7 });
  const pressed = f >= tapAt && f < tapAt + 6;
  const ring = expo(f, tapAt, 16);
  const fingerIn = lerp01(f, tapAt - 8, tapAt);
  const fingerOut = lerp01(f, tapAt + 2, tapAt + 9);
  return (
    <div style={{ position: "absolute", left: g.cx - w / 2, width: w, top: g.cardTop - 40 }}>
      <div style={{ ...warmCard, padding: "30px 36px 28px", ...rise(f, at) }}>
        <div style={{ fontWeight: 700, fontSize: 30, color: C.ui }}>{OFFER.product}</div>
        <div style={{ display: "flex", alignItems: "baseline", gap: 14, marginTop: 6 }}>
          <span style={{ fontWeight: 600, fontSize: 32, color: C.ink2 }}>{OFFER.priceLead}</span>
          <span style={{ fontFamily: GEIST, fontWeight: 700, fontSize: 104, color: C.navy, letterSpacing: -3, lineHeight: 1 }}>{OFFER.price}</span>
        </div>
        <div style={{ fontWeight: 600, fontSize: 28, color: C.ink2, marginTop: 4 }}>{OFFER.qualifier}</div>
        <div style={{ height: 2, background: C.border, margin: "20px 0 16px" }} />
        <div style={{ display: "flex", alignItems: "center", gap: 12, fontWeight: 600, fontSize: 28 }}>
          <Check s={34} draw={lerp01(f, at + 10, at + 22)} />
          {OFFER.noFees}
        </div>
      </div>
      <div style={{ marginTop: 22, transform: `scale(${(0.8 + 0.2 * s) * (pressed ? 0.97 : 1)})`, opacity: Math.min(1, s * 2), position: "relative" }}>
        <div style={{ height: 104, borderRadius: 52, background: pressed ? C.uiDark : C.ui, color: C.white, display: "flex", alignItems: "center", justifyContent: "center", gap: 14, fontFamily: DM, fontWeight: 700, fontSize: 38, boxShadow: "0 18px 40px rgba(37,99,235,.35)" }}>
          {OFFER.cta}
          <svg width={30} height={30} viewBox="0 0 24 24">
            <path d="M5 12h13M13 6l6 6-6 6" stroke="#fff" strokeWidth={2.6} fill="none" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </div>
        {/* touch: a fingertip dot presses, a ring spreads */}
        <div style={{ position: "absolute", left: w * 0.7 - 34, top: 52 - 34, width: 68, height: 68, borderRadius: 34, background: "rgba(255,255,255,.55)", transform: `scale(${0.7 + 0.3 * fingerIn})`, opacity: fingerIn * (1 - fingerOut) }} />
        <div style={{ position: "absolute", left: w * 0.7 - 34, top: 52 - 34, width: 68, height: 68, borderRadius: 34, border: "4px solid rgba(255,255,255,.8)", transform: `scale(${1 + 2 * ring})`, opacity: f >= tapAt ? 1 - ring : 0 }} />
      </div>
    </div>
  );
};

// ------------------------------------------------------------------------------------------ product world
/** A rendered image sequence (f_0001.png...) from Blender. */
export const Frames: React.FC<{ dir: string; n: number; offset?: number; ext?: string }> = ({ dir, n, offset = 0, ext = "png" }) => {
  const f = useCurrentFrame();
  const i = Math.max(1, Math.min(n, f + 1 + offset));
  return <Img src={staticFile(`${dir}/f_${String(i).padStart(4, "0")}.${ext}`)} style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover" }} />;
};

export const Doorstep: React.FC = () => (
  <AbsoluteFill>
    <OffthreadVideo src={staticFile("ugc8_doorstep.mp4")} startFrom={60} muted style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "50% 72%" }} />
  </AbsoluteFill>
);

/** The end card: the studio plate (or its colours), logo, the offer, the CTA, the URL and badge, fine print. */
export const EndCard: React.FC<{ fmt: Fmt; plate?: string }> = ({ fmt, plate }) => {
  const f = useCurrentFrame();
  const g = geo(fmt);
  const is45 = fmt === "4x5";
  const step = (i: number) => {
    const p = out(f, 4 + i * 4, 16);
    return { opacity: p, transform: `translateY(${(1 - p) * 26}px)`, filter: `blur(${(1 - p) * 6}px)` };
  };
  const push = interpolate(f, [0, 90], [1.0, 1.035], clamp);
  const pulse = 1 + 0.025 * Math.sin(Math.max(0, f - 40) / 4) * Math.exp(-Math.max(0, f - 40) / 18) * (f > 40 ? 1 : 0);
  const Y = is45
    ? { logo: 150, product: 330, price: 382, qual: 504, cta: 590, url: 752, fine: 1046 }
    : { logo: 330, product: 500, price: 552, qual: 674, cta: 760, url: 922, fine: 1050 };
  const w = Math.min(g.maxW, 820);
  return (
    <AbsoluteFill style={{ background: "linear-gradient(180deg, #EEF2F8 0%, #D9E2EF 55%, #C4D2E6 100%)", overflow: "hidden" }}>
      {plate ? <Img src={staticFile(plate)} style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", transform: `scale(${push})` }} /> : null}
      <div style={{ position: "absolute", left: g.cx - 210, width: 420, top: Y.logo, ...step(0) }}>
        <Img src={staticFile("logo_myfastrx_alpha.png")} style={{ width: 420 }} />
      </div>
      <div style={{ position: "absolute", left: g.cx - w / 2, width: w, top: Y.product, textAlign: "center", fontFamily: DM, fontWeight: 700, fontSize: 36, color: C.ui, ...step(1) }}>{OFFER.product}</div>
      <div style={{ position: "absolute", left: g.cx - w / 2, width: w, top: Y.price, display: "flex", justifyContent: "center", alignItems: "baseline", gap: 16, ...step(2) }}>
        <span style={{ fontFamily: DM, fontWeight: 600, fontSize: 38, color: C.ink2 }}>{OFFER.priceLead}</span>
        <span style={{ fontFamily: GEIST, fontWeight: 700, fontSize: 120, color: C.navy, letterSpacing: -4, lineHeight: 1 }}>{OFFER.price}</span>
      </div>
      <div style={{ position: "absolute", left: g.cx - w / 2, width: w, top: Y.qual, textAlign: "center", fontFamily: DM, fontWeight: 600, fontSize: 32, color: C.ink2, ...step(2) }}>{OFFER.qualifier}</div>
      <div style={{ position: "absolute", left: g.cx - 330, width: 660, top: Y.cta, ...step(3) }}>
        <div style={{ height: 108, borderRadius: 54, background: C.ui, color: C.white, display: "flex", alignItems: "center", justifyContent: "center", gap: 14, fontFamily: DM, fontWeight: 700, fontSize: 40, boxShadow: "0 18px 44px rgba(37,99,235,.33)", transform: `scale(${pulse})` }}>
          {OFFER.cta}
          <svg width={32} height={32} viewBox="0 0 24 24">
            <path d="M5 12h13M13 6l6 6-6 6" stroke="#fff" strokeWidth={2.6} fill="none" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </div>
      </div>
      <div style={{ position: "absolute", left: g.cx - w / 2, width: w, top: Y.url, display: "flex", justifyContent: "center", alignItems: "center", gap: 28, ...step(4) }}>
        <span style={{ fontFamily: GEIST, fontWeight: 700, fontSize: 44, color: C.navy, letterSpacing: -1 }}>{OFFER.url}</span>
        <Img src={staticFile("badge_bbb_a_rating_horizontal.jpg")} style={{ height: 86, borderRadius: 10 }} />
      </div>
      <div style={{ position: "absolute", left: g.cx - w / 2, width: w, top: Y.fine, textAlign: "center", fontFamily: DM, fontSize: 21, lineHeight: 1.42, color: "rgba(15,23,41,.66)", ...step(5) }}>
        <div style={{ fontWeight: 700, color: "rgba(15,23,41,.8)", marginBottom: 4 }}>{RX_LINE}</div>
        {DISCLAIMER}
      </div>
    </AbsoluteFill>
  );
};

