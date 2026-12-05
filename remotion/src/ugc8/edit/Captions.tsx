// Social-native captions (house style from tools/captions-social.py): TikTok Sans ExtraBold, chunks of 1-3 words,
// the word being said on a brand-blue pill, the chunk on a dark translucent box, a quick pop per chunk.
// A chunk showing the price carries "Introductory offer" directly beneath it.
import { useCurrentFrame } from "remotion";
import { TIKTOK } from "../fonts";
import { OFFER } from "../offer";
import { springAt } from "../time";
import { Fmt, geo, Hook, shotList, words, Word } from "./timeline";

type Chunk = { ws: Word[]; t0: number; t1: number };

const isPrice = (w: string) => w.replace(/[.,!?]$/, "") === OFFER.price;
const chunk = (ws: Word[]): Chunk[] => {
  const out: Chunk[] = [];
  let cur: Word[] = [];
  const flush = () => {
    if (cur.length) out.push({ ws: cur, t0: cur[0].t0, t1: cur[cur.length - 1].t1 });
    cur = [];
  };
  ws.forEach((w, i) => {
    const nxt = ws[i + 1];
    if (isPrice(w.w) || (cur.length && isPrice(cur[0].w))) flush();
    cur.push(w);
    const chars = cur.map((x) => x.w).join(" ").length;
    if (!nxt || nxt.line !== w.line || /[.,?!]$/.test(w.w) || cur.length >= 3 || chars >= 15 || isPrice(w.w) || nxt.t0 - w.t1 > 0.3) flush();
  });
  // each chunk holds until the next one starts (or 0.35 s past its last word)
  return out.map((c, i) => ({ ...c, t1: Math.min(out[i + 1]?.t0 ?? c.t1 + 0.35, c.t1 + 0.35) }));
};

export const Captions: React.FC<{ fmt: Fmt; hook: Hook; withCards: (f: number) => boolean }> = ({ fmt, hook, withCards }) => {
  const f = useCurrentFrame();
  const g = geo(fmt);
  const t = f / 30;
  const chunks = chunk(words(hook));
  const c = chunks.find((x) => t >= x.t0 && t < x.t1);
  if (!c) return null;
  // no captions on the end card
  const end = shotList(hook).find((s) => s.id === "end")!;
  if (f >= end.from) return null;
  const pop = springAt(f, Math.round(c.t0 * 30), { damping: 13, stiffness: 260, mass: 0.6 });
  const bottom = withCards(f) ? g.capBottomCards : g.capBottom;
  const hasPrice = c.ws.some((w) => isPrice(w.w));
  const FS = 64;
  return (
    <div style={{ position: "absolute", left: g.cx - g.maxW / 2, width: g.maxW, top: 0, height: bottom, display: "flex", flexDirection: "column", justifyContent: "flex-end", alignItems: "center" }}>
      <div
        style={{
          transform: `scale(${0.86 + 0.14 * pop})`,
          opacity: Math.min(1, pop * 1.6),
          background: "rgba(12,14,22,.74)",
          borderRadius: 26,
          padding: "12px 18px",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          backdropFilter: "blur(10px)",
        }}
      >
        <div style={{ display: "flex", gap: 4, fontFamily: TIKTOK, fontWeight: 800, fontSize: FS, lineHeight: 1.12, color: "#fff", letterSpacing: -0.5 }}>
          {c.ws.map((w, i) => {
            const on = t >= w.t0 - 0.02 && (t < (c.ws[i + 1]?.t0 ?? c.t1));
            return (
              <span key={i} style={{ padding: "2px 12px 6px", borderRadius: 16, background: on ? "#2563EB" : "transparent" }}>
                {w.w}
              </span>
            );
          })}
        </div>
        {hasPrice ? (
          <div style={{ fontFamily: TIKTOK, fontWeight: 600, fontSize: 34, color: "rgba(255,255,255,.92)", marginTop: 2, marginBottom: 4 }}>{OFFER.qualifier}</div>
        ) : null}
      </div>
    </div>
  );
};
