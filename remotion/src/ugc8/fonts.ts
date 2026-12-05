import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";

export const DM = "DM Sans";
export const GEIST = "Geist";
export const TIKTOK = "TikTok Sans";

const files: [string, string, string][] = [
  [DM, "DMSans-Regular.ttf", "400"],
  [DM, "DMSans-Medium.ttf", "500"],
  [DM, "DMSans-SemiBold.ttf", "600"],
  [DM, "DMSans-Bold.ttf", "700"],
  [GEIST, "Geist-Medium.ttf", "500"],
  [GEIST, "Geist-SemiBold.ttf", "600"],
  [GEIST, "Geist-Bold.ttf", "700"],
  [TIKTOK, "TikTokSans-SemiBold.ttf", "600"],
  [TIKTOK, "TikTokSans-Bold.ttf", "700"],
  [TIKTOK, "TikTokSans-ExtraBold.ttf", "800"],
];
for (const [family, file, weight] of files) {
  loadFont({ family, url: staticFile(`fonts/${file}`), weight });
}
