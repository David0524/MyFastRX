import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";

// Brand (HANDOVER.md section 2) + the live checkout's design system
// (checkout.myfastrx.com/onboard, as read for Video 7's screens).
export const C = {
  navy: "#001D45",
  blue: "#0071FE",
  teal: "#14A3B8",
  offwhite: "#F7F7F7",
  siteBlue: "#3C83F6",
  ink: "#0F1729",
  ink2: "#475569",
  muted: "#64748B",
  border: "#E1E7EF",
  field: "#F6F8FB",
  green: "#16A34A",
};

export const DM = "DM Sans";
export const GEIST = "Geist";

const fonts: [string, string, string][] = [
  [DM, "DMSans-Regular.ttf", "400"],
  [DM, "DMSans-Medium.ttf", "500"],
  [DM, "DMSans-SemiBold.ttf", "600"],
  [DM, "DMSans-Bold.ttf", "700"],
  [GEIST, "Geist-Medium.ttf", "500"],
  [GEIST, "Geist-SemiBold.ttf", "600"],
  [GEIST, "Geist-Bold.ttf", "700"],
];
// Local OFL fonts (public/fonts): no network fetch at render time.
for (const [family, file, weight] of fonts) {
  loadFont({ family, url: staticFile(`fonts/${file}`), weight });
}
