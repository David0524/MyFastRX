// UGC Video 8 "Feels like an app": the cut. 4:5 is the master, 9:16 is laid out for its own safe zone.
import { AbsoluteFill, Audio, Easing, Sequence, staticFile, useCurrentFrame } from "remotion";
import "../fonts";
import { lerp01 } from "../time";
import { Captions } from "./Captions";
import { Doorstep, EndCard, Frames, Headline, HerPlate, PriceCard, ShippedNote, StatusCard } from "./Kit";
import { Fmt, geo, Hook, LINES, shotAt, shotList, ShotId } from "./timeline";

export type EditProps = { fmt: Fmt; hook: Hook; cgDir: string; cgExt?: string; prequelDir?: string; endPlate?: string; audio?: string };

/** A whip between worlds: the outgoing shot pushes in and smears for its last frames, the incoming one settles. */
const Whip: React.FC<{ dur: number; inW?: number; outW?: number; children: React.ReactNode }> = ({ dur, inW = 0, outW = 0, children }) => {
  const f = useCurrentFrame();
  const pin = inW ? 1 - lerp01(f, 0, inW, Easing.out(Easing.cubic)) : 0;
  const pout = outW ? lerp01(f, dur - outW, dur, Easing.in(Easing.cubic)) : 0;
  const scale = 1 + 0.07 * pin + 0.09 * pout;
  const blur = 14 * pin + 18 * pout;
  return <AbsoluteFill style={{ transform: `scale(${scale})`, filter: blur > 0.2 ? `blur(${blur}px)` : undefined }}>{children}</AbsoluteFill>;
};

const lineOf = (id: ShotId) => LINES.filter((l) => l.shot === id).map((l) => l.text).join(" ");

export const Edit: React.FC<EditProps> = ({ fmt, hook, cgDir, cgExt = "png", prequelDir, endPlate, audio }) => {
  const g = geo(fmt);
  const shots = shotList(hook);
  const her3 = shotAt(hook, "her3");
  const her5 = shotAt(hook, "her5");
  const withCards = (f: number) => (f >= her3.from && f < her3.from + her3.dur) || (f >= her5.from + 20 && f < her5.from + her5.dur);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {shots.map((s) => (
        <Sequence key={s.id} from={s.from} durationInFrames={s.dur} name={s.id}>
          {s.id === "her1" ? (
            <Whip dur={s.dur} outW={5}>
              <HerPlate fmt={fmt} shot="Shot 1 · Host · A-roll" scene="Her desk, phone in hand" line={lineOf("her1")} dur={s.dur} />
              <Headline fmt={fmt} at={2} />
            </Whip>
          ) : s.id === "prequel" ? (
            <Whip dur={s.dur} outW={5}>
              {prequelDir ? <Frames dir={prequelDir} n={s.dur} /> : <AbsoluteFill style={{ background: "#0B1220" }} />}
              <Headline fmt={fmt} at={26} color="#FFFFFF" />
            </Whip>
          ) : s.id === "her1b" ? (
            <Whip dur={s.dur} inW={6} outW={5}>
              <HerPlate fmt={fmt} shot="Shot 1B · Host · A-roll" scene="Her desk, phone in hand" line={lineOf("her1b")} dur={s.dur} />
            </Whip>
          ) : s.id === "cg" ? (
            <Whip dur={s.dur} inW={7}>
              <Frames dir={cgDir} n={s.dur} ext={cgExt} />
            </Whip>
          ) : s.id === "her3" ? (
            <>
              <HerPlate fmt={fmt} shot="Shot 3 · Host · A-roll" scene="Same desk, to camera" line={lineOf("her3")} dur={s.dur} />
              <StatusCard g={g} at={3} />
            </>
          ) : s.id === "door" ? (
            <>
              <Doorstep />
              <ShippedNote g={g} at={34} />
            </>
          ) : s.id === "her5" ? (
            <>
              <HerPlate fmt={fmt} shot="Shot 5 · Host · A-roll" scene="Front steps, phone in hand" line={lineOf("her5")} dur={s.dur} />
              <PriceCard g={g} at={22} ctaAt={98} tapAt={124} />
            </>
          ) : (
            <EndCard fmt={fmt} plate={endPlate} />
          )}
        </Sequence>
      ))}
      <Captions fmt={fmt} hook={hook} withCards={withCards} />
      {audio ? <Audio src={staticFile(audio)} /> : null}
    </AbsoluteFill>
  );
};

