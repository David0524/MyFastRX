import { useVideoConfig } from "remotion";

// One layout per format, not a crop (brief section 2).
// 9:16 keeps text in the Reels/Stories safe zone: x 100-920, y 269-1236.
// 4:5 (Facebook feed, the lead format) only needs edge margins.
export const useLayout = () => {
  const { width: W, height: H } = useVideoConfig();
  const tall = H / W > 1.5;
  const safe = tall
    ? { x: 100, y: 269, w: 820, h: 967 }
    : { x: 60, y: 60, w: 960, h: 1230 };
  return { W, H, tall, safe, cx: safe.x + safe.w / 2 };
};
