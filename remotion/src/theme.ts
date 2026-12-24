import {loadFont} from "@remotion/fonts";
import {staticFile} from "remotion";
import type {AccentColor, SceneSpec} from "./types";

export const FONT_DISPLAY = "'Inter', 'DejaVu Sans', Arial, sans-serif";
export const FONT_MONO = "'JetBrains Mono', 'DejaVu Sans Mono', monospace";

export const COLORS = {
  black: "#000000",
  ink: "#F4F0E6",
  white: "#FFFFFF",
  muted: "#8B8B86",
  dim: "#454545",
  panel: "#111111",
  panelBorder: "#2B2B2B",
  soil: "#15120E",
  yellow: "#FFD21F",
  red: "#FF4438",
  redDark: "#C42B22",
  blue: "#41A7FF",
  sky: "#7B61FF",
  pink: "#F06AA6",
  green: "#5AD66A",
  greenDark: "#2F7A43",
  orange: "#D98A45",
  brown: "#8C5A32",
  cream: "#EDE5D3",
  tan: "#C59D6B",
};

export const ACCENTS: Record<AccentColor, string> = {
  yellow: COLORS.yellow,
  red: COLORS.red,
  blue: COLORS.blue,
  green: COLORS.green,
};

export const accentFor = (scene: Pick<SceneSpec, "accent_color">): string => {
  return ACCENTS[scene.accent_color ?? "yellow"] ?? COLORS.yellow;
};

export const clamp = (value: number, min = 0, max = 1): number => {
  return Math.min(max, Math.max(min, value));
};

export const lerp = (from: number, to: number, amount: number): number => {
  return from + (to - from) * amount;
};

export const easeOutCubic = (value: number): number => {
  const t = clamp(value);
  return 1 - (1 - t) ** 3;
};

export const easeInOutCubic = (value: number): number => {
  const t = clamp(value);
  return t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2;
};

export const ramp = (frame: number, start: number, end: number): number => {
  if (end <= start) {
    return frame >= end ? 1 : 0;
  }
  return easeOutCubic((frame - start) / (end - start));
};

export const smoothRange = (from: number, to: number, value: number): number => {
  if (to <= from) {
    return value >= to ? 1 : 0;
  }
  return easeInOutCubic((value - from) / (to - from));
};

export const segmentProgress = (
  progress: number,
  start: number,
  end: number,
  from: number,
  to: number,
): number => {
  return lerp(from, to, easeInOutCubic(clamp((progress - start) / Math.max(0.0001, end - start))));
};

let fontsRequested = false;

const registerFonts = (): void => {
  if (fontsRequested) {
    return;
  }
  fontsRequested = true;
  const fontFiles: Array<{family: string; file: string; weight: string}> = [
    {family: "Inter", file: "inter-latin-500-normal.woff2", weight: "500"},
    {family: "Inter", file: "inter-latin-600-normal.woff2", weight: "600"},
    {family: "Inter", file: "inter-latin-700-normal.woff2", weight: "700"},
    {family: "Inter", file: "inter-latin-800-normal.woff2", weight: "800"},
    {family: "Inter", file: "inter-latin-900-normal.woff2", weight: "900"},
    {family: "JetBrains Mono", file: "jetbrains-mono-latin-400-normal.woff2", weight: "400"},
    {family: "JetBrains Mono", file: "jetbrains-mono-latin-500-normal.woff2", weight: "500"},
    {family: "JetBrains Mono", file: "jetbrains-mono-latin-600-normal.woff2", weight: "600"},
    {family: "JetBrains Mono", file: "jetbrains-mono-latin-700-normal.woff2", weight: "700"},
  ];
  for (const entry of fontFiles) {
    void loadFont({
      family: entry.family,
      url: staticFile(`fonts/${entry.file}`),
      weight: entry.weight,
    });
  }
};

registerFonts();
