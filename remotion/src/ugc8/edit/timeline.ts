// The cut of UGC Video 8: shot order, lengths and the words on screen. 30 fps.
// Hook A opens on her; hook B opens on a 2 s product-world prequel, then her question.
import { OFFER } from "../offer";

export type Fmt = "4x5" | "9x16";
export type Hook = "A" | "B";
export type ShotId = "prequel" | "her1" | "her1b" | "cg" | "her3" | "door" | "her5" | "end";

export const SHOT_LEN: Record<ShotId, number> = {
  prequel: 60,
  her1: 108,
  her1b: 60,
  cg: 195,
  her3: 90,
  door: 75,
  her5: 165,
  end: 90,
};

export const shotList = (hook: Hook) => {
  const ids: ShotId[] = hook === "A" ? ["her1", "cg", "her3", "door", "her5", "end"] : ["prequel", "her1b", "cg", "her3", "door", "her5", "end"];
  let t = 0;
  return ids.map((id) => {
    const s = { id, from: t, dur: SHOT_LEN[id] };
    t += s.dur;
    return s;
  });
};
export const totalFrames = (hook: Hook) => shotList(hook).reduce((a, s) => a + s.dur, 0);
export const shotAt = (hook: Hook, id: ShotId) => shotList(hook).find((s) => s.id === id)!;

/** Frame geometry. 9:16 keeps text inside Meta's Reels safe zone (x 100-920, y 269-1236) and centres
 * on x 510, clear of the right-hand button rail. */
export const geo = (fmt: Fmt) =>
  fmt === "4x5"
    ? { W: 1080, H: 1350, cx: 540, top: 92, capBottom: 1248, capBottomCards: 792, cardTop: 830, maxW: 920 }
    : { W: 1080, H: 1920, cx: 510, top: 300, capBottom: 1236, capBottomCards: 868, cardTop: 900, maxW: 820 };
export type Geo = ReturnType<typeof geo>;

// ---- words on screen (caption spelling). Each line: text, start/end in seconds from its shot's start.
// "$69" carries "Introductory offer" beneath it in the captions (compliance).
export type Line = { shot: ShotId; text: string; t0: number; t1: number; vo?: boolean };
export const LINES: Line[] = [
  { shot: "her1", text: "Okay, this is the first healthcare thing that actually felt like using an app.", t0: 0.15, t1: 3.45 },
  { shot: "her1b", text: "Okay, but what does that actually mean?", t0: 0.1, t1: 1.85 },
  { shot: "cg", text: "You start online.", t0: 0.25, t1: 1.0, vo: true },
  { shot: "cg", text: "A few quick questions...", t0: 1.15, t1: 2.35, vo: true },
  { shot: "cg", text: "pick your plan,", t0: 4.05, t1: 4.85, vo: true },
  { shot: "cg", text: "and that's it.", t0: 4.95, t1: 5.8, vo: true },
  { shot: "her3", text: "Then a licensed provider actually reviews it. Like, a real person.", t0: 0.1, t1: 2.9 },
  { shot: "door", text: "And if they prescribe it, it ships to your door.", t0: 0.05, t1: 2.4, vo: true },
  { shot: "her5", text: `Compounded GLP-1, starting at ${OFFER.price}. No membership fees.`, t0: 0.1, t1: 3.0 },
  { shot: "her5", text: "Check if you qualify. Takes like a minute.", t0: 3.15, t1: 5.3 },
];

export type Word = { w: string; t0: number; t1: number; line: number };
/** Words with times on the edit's timeline (seconds), spread across each line by syllable-ish weight. */
export const words = (hook: Hook): Word[] => {
  const out: Word[] = [];
  const list = shotList(hook);
  LINES.forEach((ln, li) => {
    const s = list.find((x) => x.id === ln.shot);
    if (!s) return;
    const base = s.from / 30;
    const ws = ln.text.split(" ");
    const weight = (w: string) => (w.replace(/[.,]$/, "") === OFFER.price ? 7 : w.replace(/[^A-Za-z0-9]/g, "").length + 2) + (/[.,?]$/.test(w) ? 2 : 0);
    const tot = ws.reduce((a, w) => a + weight(w), 0);
    let t = ln.t0;
    for (const w of ws) {
      const d = ((ln.t1 - ln.t0) * weight(w)) / tot;
      out.push({ w, t0: base + t, t1: base + t + d, line: li });
      t += d;
    }
  });
  return out;
};

export const DISCLAIMER =
  "Introductory pricing shown. Regular pricing applies to future orders. Compounded medication. Not FDA-approved. " +
  "MyFastRx does not manufacture medications; product appearance and labeling may vary. Results may vary. " +
  "Screens show sample data. AI-generated actor portrayal.";
export const RX_LINE = "Prescription required. Subject to provider approval.";
