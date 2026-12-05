import "./index.css";
import { Composition } from "remotion";
import { MyComposition } from "./Composition";
import { TextReveal } from "@/components/snap-cn/text-reveal";
import { GlisseDemo } from "./GlisseDemo";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <MyComposition />
      {/* snapcn demo — components live in src/components/snap-cn */}
      <Composition
        id="SnapcnTextReveal"
        component={TextReveal}
        durationInFrames={120}
        fps={30}
        width={1920}
        height={1080}
      />
      <Composition
        id="GlisseDemo"
        component={GlisseDemo}
        durationInFrames={150}
        fps={30}
        width={1920}
        height={1080}
      />
    </>
  );
};
