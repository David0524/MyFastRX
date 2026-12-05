import { AbsoluteFill, useCurrentFrame } from "remotion";
import { C } from "./theme";
import { S, TL } from "./time";
import { Button, CardId, cardRect, CARDS, Field, L, PlanCard, Tracker } from "./ui";
import { nameFocused, nameValue, stateFocused, stateValue } from "./screen";

// The face of each lifted card, full bleed, on the shared clock. Blender maps these onto
// the cards' top faces (ads/ugc8/blender/shot2.py).
export const cardPx = (id: CardId) => {
  const r = cardRect(id);
  return { w: Math.round((r.w * S.px_per_pt) / 2) * 2, h: Math.round((r.h * S.px_per_pt) / 2) * 2 };
};

export const CardTexture: React.FC<{ id: CardId }> = ({ id }) => {
  const f = useCurrentFrame();
  const k = S.px_per_pt;
  const pad = CARDS[id].pad * k;
  const inner = (() => {
    switch (id) {
      case "tracker":
        return <Tracker k={k} f={f} inCard />;
      case "state":
        return <Field k={k} f={f} r={L.state} inCard label="Which state do you live in?" value={stateValue(f)} placeholder="Select your state" focused={stateFocused(f)} chevron />;
      case "name":
        return <Field k={k} f={f} r={L.name} inCard label="First name" value={nameValue(f)} placeholder="" focused={nameFocused(f)} />;
      case "button":
        return <Button k={k} f={f} r={L.button} inCard label="Continue" tapAt={TL.tapButton} />;
      case "plan":
        return <PlanCard k={k} f={f} inCard />;
    }
  })();
  return (
    <AbsoluteFill style={{ background: id === "button" ? C.ui : C.white }}>
      <div style={{ position: "absolute", left: pad, top: pad }}>{inner}</div>
    </AbsoluteFill>
  );
};
