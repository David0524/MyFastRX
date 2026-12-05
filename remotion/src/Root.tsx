import "./index.css";
import { Composition, Folder } from "remotion";
import { MyComposition } from "./Composition";
import { GlisseDemo } from "./GlisseDemo";
import { Video8, video8Frames } from "./myfastrx/Video8";
import { SignupFlow, SIGNUP_FRAMES } from "./myfastrx/SignupFlow";
import { LaunchFilm, LAUNCH_FRAMES } from "./myfastrx/LaunchFilm";
import { Phone3D, PHONE3D_FRAMES } from "./myfastrx/Phone3D";
import { PhoneScreen, SCREEN_FRAMES, SCREEN_H, SCREEN_W } from "./myfastrx/PhoneScreen";

// snapcn components live in src/components/snap-cn. They load Google Fonts when
// imported, so nothing here imports them unless a video uses one.

const FORMATS = [
  { id: "4x5", width: 1080, height: 1350 }, // Facebook feed: the lead format
  { id: "9x16", width: 1080, height: 1920 }, // Reels / Stories
];

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <MyComposition />
      <Composition id="GlisseDemo" component={GlisseDemo} durationInFrames={150} fps={30} width={1920} height={1080} />
      <Folder name="MyFastRx-UGC8">
        <Composition id="UGC8-phone-screen" component={PhoneScreen} durationInFrames={SCREEN_FRAMES} fps={30} width={SCREEN_W} height={SCREEN_H} />
        {FORMATS.map((fm) => (
          <Folder key={fm.id} name={`F${fm.id}`}>
            {(["A", "B"] as const).map((hook) => (
              <Composition
                key={hook}
                id={`UGC8-hook${hook}-${fm.id}`}
                component={Video8}
                durationInFrames={video8Frames(hook)}
                fps={30}
                width={fm.width}
                height={fm.height}
                defaultProps={{ hook }}
              />
            ))}
            <Composition
              id={`UGC8-hook${"A"}-3d-${fm.id}`}
              component={Video8}
              durationInFrames={video8Frames("A")}
              fps={30}
              width={fm.width}
              height={fm.height}
              defaultProps={{ hook: "A" as const, phone3d: `3d/ugc8_phone_${fm.id}` }}
            />
            <Composition id={`UGC8-phone3d-${fm.id}`} component={Phone3D} durationInFrames={PHONE3D_FRAMES} fps={30} width={fm.width} height={fm.height} defaultProps={{ dir: `3d/ugc8_phone_${fm.id}` }} />
            <Composition id={`UGC8-signup-${fm.id}`} component={SignupFlow} durationInFrames={SIGNUP_FRAMES} fps={30} width={fm.width} height={fm.height} />
            <Composition id={`UGC8-launch-${fm.id}`} component={LaunchFilm} durationInFrames={LAUNCH_FRAMES} fps={30} width={fm.width} height={fm.height} />
          </Folder>
        ))}
      </Folder>
    </>
  );
};
