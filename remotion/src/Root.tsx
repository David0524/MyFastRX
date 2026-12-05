import "./index.css";
import { Composition, Folder } from "remotion";
import { ScreenTexture, SCREEN_PX } from "./ugc8/screen";
import { CardTexture, cardPx } from "./ugc8/cards";
import { CARD_IDS } from "./ugc8/ui";
import { TL } from "./ugc8/time";
import { Edit, EditProps } from "./ugc8/edit/Edit";
import { geo, totalFrames } from "./ugc8/edit/timeline";

export const RemotionRoot: React.FC = () => (
  <>
    <Folder name="UGC8-textures">
      <Composition id="tex-screen" component={ScreenTexture} durationInFrames={TL.frames} fps={30} width={SCREEN_PX.w} height={SCREEN_PX.h} />
      {CARD_IDS.map((id) => (
        <Composition key={id} id={`tex-${id}`} component={CardTexture} durationInFrames={TL.frames} fps={30} width={cardPx(id).w} height={cardPx(id).h} defaultProps={{ id }} />
      ))}
    </Folder>
    <Folder name="UGC8">
      {(["4x5", "9x16"] as const).flatMap((fmt) =>
        (["A", "B"] as const).map((hook) => {
          const props: EditProps = { fmt, hook, cgDir: `3d/ugc8_shot2_${fmt}`, prequelDir: `3d/ugc8_prequel_${fmt}`, endPlate: `3d/ugc8_end_${fmt}.png`, audio: `ugc8_audio_${hook}.wav` };
          return <Composition key={fmt + hook} id={`UGC8-${hook}-${fmt}`} component={Edit} durationInFrames={totalFrames(hook)} fps={30} width={geo(fmt).W} height={geo(fmt).H} defaultProps={props} />;
        }),
      )}
    </Folder>
  </>
);
