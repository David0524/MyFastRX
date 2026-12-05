import { AbsoluteFill, OffthreadVideo, staticFile } from "remotion";
import { DM } from "./brand";

// A blank for footage that hasn't been generated yet (Higgsfield comes later).
// Pass `src` (a path under public/) once the take exists; the slot then plays it,
// cover-fit, and nothing else in the cut changes.
export const Slot: React.FC<{
  src?: string;
  kind: string;
  says?: string;
  note?: string;
  /** Where the placeholder label sits (CSS top), clear of that shot's overlays. */
  labelTop?: string;
}> = ({ src, kind, says, note, labelTop = "14%" }) => {
  if (src) {
    return (
      <AbsoluteFill>
        <OffthreadVideo src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill
      style={{
        background: "repeating-linear-gradient(135deg, #2A3342 0 28px, #262E3C 28px 56px)",
        color: "#E2E8F0",
        fontFamily: DM,
        alignItems: "center",
        justifyContent: "flex-start",
        textAlign: "center",
        padding: `${labelTop} 120px 0`,
      }}
    >
      <div style={{ fontSize: 30, letterSpacing: 4, opacity: 0.6, textTransform: "uppercase" }}>{kind}</div>
      {says ? <div style={{ fontSize: 44, fontWeight: 600, marginTop: 28, lineHeight: 1.25 }}>"{says}"</div> : null}
      {note ? <div style={{ fontSize: 26, marginTop: 28, opacity: 0.6, lineHeight: 1.4 }}>{note}</div> : null}
    </AbsoluteFill>
  );
};
