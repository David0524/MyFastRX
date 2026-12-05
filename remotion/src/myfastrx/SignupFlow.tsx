import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame } from "remotion";
import { Glass } from "glisse";
import { Backdrop } from "./Backdrop";
import { C, DM } from "./brand";
import { useLayout } from "./layout";
import { ease, pop, typed } from "./motion";
import { OFFER, Offer } from "./offer";
import { ProviderChipBody, Touch, useChipRect } from "./Overlays";

// Shots 2-3 (VO: "You start online. A few quick questions... pick your plan, and that's it.")
// Her phone grows into a liquid-glass phone on the brand backdrop. Inside it, the real
// checkout's look (DM Sans, #3C83F6, "Step N of 4"), sample data only. Step 1: state and
// name; step 2: the plan card with the price. At the end the panel shrinks into the
// provider-review chip, which is already docked when the next shot (her, on camera) opens.
//
// Timings (frames @30): entry 0-16 | typing 14-44 | tap Continue 54 | to step 2 60-74 |
// tap the plan 88 | tap Continue 110 | dock 118-150 (chip content from 128).

export const SIGNUP_FRAMES = 150;

export const T = { tap1: 54, slide: 60, tapPlan: 88, tap2: 110, dock: 118, swap: 128 };

/** The page inside the phone, drawn at 360 pt wide and scaled by k. */
export const Page: React.FC<{ f: number; k: number; offer: Offer }> = ({ f, k, offer }) => {
  const p = (v: number) => v * k;
  const step = f >= T.slide + 7 ? 2 : 1;
  const slide = ease(f, T.slide, 14);
  const planOn = f >= T.tapPlan + 2;
  const press = (at: number) => (f >= at && f < at + 6 ? 0.96 : 1);

  const field = (label: string, value: string, placeholder: string) => (
    <div style={{ marginTop: p(14) }}>
      <div style={{ fontSize: p(13), fontWeight: 600, color: C.ink }}>
        {label} <span style={{ color: "#EF4444" }}>*</span>
      </div>
      <div
        style={{
          marginTop: p(7),
          height: p(42),
          borderRadius: p(8),
          border: `${p(1)}px solid ${value ? C.siteBlue : C.border}`,
          background: C.field,
          display: "flex",
          alignItems: "center",
          padding: `0 ${p(12)}px`,
          fontSize: p(14),
          color: value ? C.ink : "#94A3B8",
        }}
      >
        {value || placeholder}
        {value && f % 16 < 8 && f < T.tap1 ? <span style={{ width: p(1.2), height: p(18), background: C.ink, marginLeft: p(1) }} /> : null}
      </div>
    </div>
  );

  const button = (label: string, at: number) => (
    <div
      style={{
        marginTop: p(20),
        height: p(44),
        borderRadius: p(8),
        background: C.siteBlue,
        color: "#fff",
        fontWeight: 700,
        fontSize: p(15),
        display: "grid",
        placeItems: "center",
        transform: `scale(${press(at)})`,
      }}
    >
      {label}
    </div>
  );

  return (
    <div style={{ position: "absolute", inset: 0, background: "#fff", fontFamily: DM, color: C.ink, overflow: "hidden" }}>
      {/* logo + tracker */}
      <div style={{ display: "flex", justifyContent: "center", paddingTop: p(22) }}>
        <Img src={staticFile("logo_myfastrx_official.jpg")} style={{ height: p(34), mixBlendMode: "multiply" }} />
      </div>
      <div style={{ display: "flex", alignItems: "center", padding: `${p(10)}px ${p(16)}px 0`, gap: p(12) }}>
        <div style={{ fontSize: p(11), fontWeight: 600, whiteSpace: "nowrap" }}>Step {step} of 4</div>
        <div style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "space-between", position: "relative" }}>
          <div style={{ position: "absolute", left: 0, right: 0, height: p(1.5), background: C.border }} />
          <div
            style={{
              position: "absolute",
              left: 0,
              width: `${33.3 * slide}%`,
              height: p(1.5),
              background: C.siteBlue,
            }}
          />
          {[1, 2, 3, 4].map((i) => (
            <div
              key={i}
              style={{
                position: "relative",
                width: p(24),
                height: p(24),
                borderRadius: "50%",
                background: i <= step ? C.siteBlue : "#fff",
                border: `${p(1.5)}px solid ${i <= step ? C.siteBlue : C.border}`,
                color: i <= step ? "#fff" : C.muted,
                fontSize: p(11),
                fontWeight: 700,
                display: "grid",
                placeItems: "center",
              }}
            >
              {i}
            </div>
          ))}
        </div>
      </div>

      {/* the two steps, sliding */}
      <div style={{ position: "absolute", top: p(118), left: 0, right: 0, bottom: 0 }}>
        <div style={{ position: "absolute", inset: `0 ${p(16)}px`, transform: `translateX(${-slide * 110}%)` }}>
          <div style={{ fontSize: p(19), fontWeight: 700 }}>Tell us about you.</div>
          {field("Which state do you live in?", typed("Florida", f, 14, 20), "Select your state")}
          {field("First name", typed("Jane", f, 32, 16), "")}
          {field("Email", typed("jane@example.com", f, 38, 40), "example@example.com")}
          {button("Continue", T.tap1)}
        </div>
        <div style={{ position: "absolute", inset: `0 ${p(16)}px`, transform: `translateX(${(1 - slide) * 110}%)` }}>
          <div style={{ fontSize: p(19), fontWeight: 700 }}>Choose your treatment.</div>
          <div
            style={{
              marginTop: p(14),
              borderRadius: p(12),
              border: `${p(planOn ? 2 : 1)}px solid ${planOn ? C.siteBlue : C.border}`,
              background: planOn ? "#F3F7FF" : "#fff",
              padding: p(14),
              position: "relative",
              transform: `scale(${press(T.tapPlan)})`,
            }}
          >
            <div style={{ fontSize: p(13), fontWeight: 700, color: C.siteBlue }}>{offer.product}</div>
            <div style={{ display: "flex", alignItems: "baseline", gap: p(6), marginTop: p(4) }}>
              <span style={{ fontSize: p(13), color: C.ink2, fontWeight: 600 }}>{offer.priceLead}</span>
              <span style={{ fontSize: p(34), fontWeight: 700, color: C.navy, letterSpacing: -p(0.5) }}>{offer.price}</span>
            </div>
            <div style={{ fontSize: p(12), color: C.ink2, fontWeight: 500 }}>{offer.qualifier}</div>
            <div style={{ marginTop: p(10), fontSize: p(12), color: C.ink, lineHeight: 1.6 }}>
              <div>
                <span style={{ color: C.green }}>✓</span> Provider review included
              </div>
              <div>
                <span style={{ color: C.green }}>✓</span> Medication and shipping, if prescribed
              </div>
              <div>
                <span style={{ color: C.green }}>✓</span> {offer.noFees}
              </div>
            </div>
            <div
              style={{
                position: "absolute",
                right: p(12),
                top: p(12),
                width: p(22),
                height: p(22),
                borderRadius: "50%",
                border: `${p(1.5)}px solid ${planOn ? C.siteBlue : C.border}`,
                background: planOn ? C.siteBlue : "#fff",
                color: "#fff",
                fontSize: p(13),
                display: "grid",
                placeItems: "center",
                transform: `scale(${planOn ? pop(f, T.tapPlan + 2) : 1})`,
              }}
            >
              {planOn ? "✓" : ""}
            </div>
          </div>
          {button("Continue", T.tap2)}
          <div style={{ marginTop: p(12), fontSize: p(10.5), color: C.muted, textAlign: "center", lineHeight: 1.4 }}>
            Prescription required. Subject to provider approval.
          </div>
        </div>
      </div>
    </div>
  );
};

export const SignupFlow: React.FC<{ offer?: Offer }> = ({ offer = OFFER }) => {
  const f = useCurrentFrame();
  const { tall, cx } = useLayout();
  const chip = useChipRect();

  // The panel at rest, inside the safe zone, with room for the stage label.
  const pw = tall ? 560 : 600;
  const ph = tall ? 860 : 960;
  const px = cx - pw / 2;
  const py = tall ? 285 : 70;
  const bezel = 18;

  // Entry: grows out of "her phone" (a small phone-sized rect in the frame centre).
  const enter = pop(f, 0);
  const s0 = 0.38;
  const entryScale = s0 + (1 - s0) * enter;

  // Dock: the panel's rect morphs into the provider chip's rect.
  const d = ease(f, T.dock, 32);
  const rx = interpolate(d, [0, 1], [px, chip.x]);
  const ry = interpolate(d, [0, 1], [py, chip.y]);
  const rw = interpolate(d, [0, 1], [pw, chip.w]);
  const rh = interpolate(d, [0, 1], [ph, chip.h]);
  const radius = interpolate(d, [0, 1], [64, chip.h * 0.3]);
  const docked = f >= T.swap;

  const inner = { w: pw - bezel * 2, h: ph - bezel * 2 };
  const k = inner.w / 360;
  const pageScale = Math.min((rw - bezel * 2) / inner.w, (rh - bezel * 2) / inner.h);

  // Stage label under the panel: "1 Start online" -> "2 Pick your plan".
  const stage = f < T.slide + 7 ? 0 : 1;
  const labels = ["Start online", "Pick your plan"];
  const labelIn = ease(f, stage === 0 ? 10 : T.slide + 7, 10) * (1 - ease(f, T.dock - 6, 8));

  // Touch points, in frame coordinates (page pt -> px).
  const pt = (x: number, y: number) => ({ x: px + bezel + x * k, y: py + bezel + y * k });
  const t1 = pt(250, 416);
  const tp = pt(260, 200);
  const t2 = pt(250, 352);

  return (
    <AbsoluteFill>
      <Backdrop />
      <div
        style={{
          position: "absolute",
          left: rx,
          top: ry,
          width: rw,
          height: rh,
          transform: `scale(${f < T.dock ? entryScale : 1})`,
          transformOrigin: "50% 50%",
        }}
      >
        <Glass
          variant="regular"
          style={{ position: "absolute", inset: 0, borderRadius: radius }}
        >
          <div />
        </Glass>
        {!docked ? (
          <div
            style={{
              position: "absolute",
              left: (rw - inner.w * pageScale) / 2,
              top: (rh - inner.h * pageScale) / 2,
              width: inner.w,
              height: inner.h,
              borderRadius: radius - bezel * 0.6,
              overflow: "hidden",
              transform: `scale(${pageScale})`,
              transformOrigin: "0 0",
              boxShadow: "inset 0 0 0 1px rgba(0,29,69,.06)",
            }}
          >
            <Page f={f} k={k} offer={offer} />
          </div>
        ) : (
          <div
            style={{
              position: "absolute",
              inset: 0,
              borderRadius: radius,
              background: "rgba(255,255,255,.97)",
              fontFamily: DM,
              color: C.ink,
              transform: `scale(${0.96 + 0.04 * pop(f, T.swap)})`,
            }}
          >
            <ProviderChipBody frame={f} h={rh} />
          </div>
        )}
      </div>

      {f < T.dock ? (
        <>
          <Touch x={t1.x} y={t1.y} at={T.tap1} />
          <Touch x={tp.x} y={tp.y} at={T.tapPlan} />
          <Touch x={t2.x} y={t2.y} at={T.tap2} />
        </>
      ) : null}

      <div
        style={{
          position: "absolute",
          left: cx,
          top: py + ph + (tall ? 26 : 30),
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
