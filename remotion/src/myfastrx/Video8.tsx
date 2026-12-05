import { AbsoluteFill, Series } from "remotion";
import "./brand";
import { LaunchFilm, LAUNCH_FRAMES } from "./LaunchFilm";
import { CtaPill, Headline, PriceCard, ProviderChip, ShippedBanner } from "./Overlays";
import { OFFER, Offer } from "./offer";
import { SignupFlow, SIGNUP_FRAMES } from "./SignupFlow";
import { Phone3D } from "./Phone3D";
import { Slot } from "./Slot";
import { sec } from "./motion";

// UGC Video 8 "Feels like an app" (ads/glp1-glass/PLAN_UGC8_APP_FEEL.md).
// Grey striped slots = footage still to be generated in Higgsfield. Give a slot its
// `src` (a file under public/) when the take exists. Slot lengths are estimates at
// the final 1.15x pace; set them from the real takes.
// Captions, music, the 1.15x pass and the end card come from the existing finishing
// tools (tools/finish.py, captions-social.py, music-*.py, endcard-v3.py).

export type Video8Props = {
  hook: "A" | "B";
  offer?: Offer;
  /** Shots 2-3 as the Blender 3D phone (needs its render in public/3d/...) instead of the 2D glass panel. */
  phone3d?: string;
  src?: Partial<Record<"hook" | "hookB" | "provider" | "doorstep" | "close" | "endcard", string>>;
};

export const DUR = {
  hookA: sec(4),
  launch: LAUNCH_FRAMES,
  hookB: sec(2),
  signup: SIGNUP_FRAMES,
  provider: sec(3),
  doorstep: sec(2.5),
  close: sec(5.5),
  endcard: sec(3),
};

export const video8Frames = (hook: "A" | "B") =>
  (hook === "A" ? DUR.hookA : DUR.launch + DUR.hookB) +
  DUR.signup + DUR.provider + DUR.doorstep + DUR.close + DUR.endcard;

export const Video8: React.FC<Video8Props> = ({ hook, offer = OFFER, src = {}, phone3d }) => (
  <AbsoluteFill style={{ background: "#000" }}>
    <Series>
      {hook === "A" ? (
        <Series.Sequence durationInFrames={DUR.hookA}>
          <Slot
            src={src.hook}
            kind="AI UGC · shot 1 · desk, phone in hand (hook)"
            says="Okay, this is the first healthcare thing that actually felt like using an APP."
            note="Needs ~400 px of headroom above her head for the headline. Ends glancing down at her phone (match-cut into shot 2)."
          />
          <Headline text="Healthcare, simplified." />
        </Series.Sequence>
      ) : (
        <>
          <Series.Sequence durationInFrames={DUR.launch}>
            <LaunchFilm />
          </Series.Sequence>
          <Series.Sequence durationInFrames={DUR.hookB}>
            <Slot
              src={src.hookB}
              kind="AI UGC · shot 1B · desk, phone in hand"
              says="Okay, but what does that actually mean?"
              note="Hard cut from the launch type. Ends glancing down at her phone."
            />
          </Series.Sequence>
        </>
      )}
      <Series.Sequence durationInFrames={DUR.signup}>
        {phone3d ? <Phone3D dir={phone3d} /> : <SignupFlow offer={offer} />}
      </Series.Sequence>
      <Series.Sequence durationInFrames={DUR.provider}>
        <Slot
          src={src.provider}
          kind="AI UGC · shot 4 · desk"
          says="Then a licensed provider actually reviews it. Like, a real person."
          note="Keep her face above the chip (chip sits in the lower frame)."
        />
        <ProviderChip />
      </Series.Sequence>
      <Series.Sequence durationInFrames={DUR.doorstep}>
        <Slot
          src={src.doorstep}
          kind="B-roll · shot 5 · doorstep"
          labelTop="34%"
          says="And if they prescribe it, it ships to your door. (VO)"
          note="Existing take: footage/gen/v7_doorstep_720p.mp4 (white insulated mailer). Top of frame stays clear for the banner."
        />
        <ShippedBanner />
      </Series.Sequence>
      <Series.Sequence durationInFrames={DUR.close}>
        <Slot
          src={src.close}
          kind="AI UGC · shots 6-7 · front door / steps (location change)"
          says="Compounded GLP1, starting at SIXTY-NINE DOLLARS. No membership fees. Check if you qualify. Takes like a minute."
          note="Small accessory change from the desk scenes. Lower frame stays clear for the price card and button."
        />
        <PriceCard offer={offer} />
        <CtaPill offer={offer} />
      </Series.Sequence>
      <Series.Sequence durationInFrames={DUR.endcard}>
        <Slot
          src={src.endcard}
          kind="End card v3 · 3 s at 1x"
          note="tools/endcard-v3.py: logo, Check if I qualify, MyFastRx.com, BBB badge, intro-offer disclaimer + Prescription required. Subject to provider approval."
        />
      </Series.Sequence>
    </Series>
  </AbsoluteFill>
);
