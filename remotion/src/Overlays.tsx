import React, {useMemo} from "react";
import {AbsoluteFill} from "remotion";
import {COLORS, FONT_DISPLAY, clamp, easeOutCubic, ramp} from "./theme";
import type {SceneWithFrames} from "./types";

type WordToken = {text: string; accent: boolean};

const tokenize = (text: string, accent: string): WordToken[] => {
  const clean = text.replace(/\s+/g, " ").trim();
  if (!clean) {
    return [];
  }
  const cleanAccent = accent.replace(/\s+/g, " ").trim().toLowerCase();
  const lower = clean.toLowerCase();
  const ranges: Array<[number, number]> = [];
  if (cleanAccent) {
    let cursor = 0;
    while (cursor < clean.length) {
      const found = lower.indexOf(cleanAccent, cursor);
      if (found === -1) {
        break;
      }
      ranges.push([found, found + cleanAccent.length]);
      cursor = found + Math.max(1, cleanAccent.length);
    }
  }
  const words: WordToken[] = [];
  const regex = /\S+/g;
  let match: RegExpExecArray | null = regex.exec(clean);
  while (match !== null) {
    const start = match.index;
    const end = start + match[0].length;
    const accentWord = ranges.some(([rangeStart, rangeEnd]) => start < rangeEnd && end > rangeStart);
    words.push({text: match[0], accent: accentWord});
    match = regex.exec(clean);
  }
  return words;
};

type Layout = {
  fontSize: number;
  lines: WordToken[][];
};

const fitLayout = (
  words: WordToken[],
  options: {width: number; maxLines: number; maxSize: number; minSize: number; maxHeight: number; charFactor: number; lineHeight: number},
): Layout => {
  for (let size = options.maxSize; size >= options.minSize; size -= 2) {
    const maxChars = options.width / (size * options.charFactor);
    const lines: WordToken[][] = [];
    let current: WordToken[] = [];
    let used = 0;
    let fits = true;
    for (const word of words) {
      const cost = word.text.length;
      if (cost > maxChars) {
        fits = false;
        break;
      }
      const gap = current.length > 0 ? 1 : 0;
      if (current.length > 0 && used + gap + cost > maxChars) {
        lines.push(current);
        current = [];
        used = 0;
      }
      current.push(word);
      used += (current.length > 1 ? 1 : 0) + cost;
    }
    if (current.length > 0) {
      lines.push(current);
    }
    if (fits && lines.length <= options.maxLines && lines.length * size * options.lineHeight <= options.maxHeight) {
      return {fontSize: size, lines};
    }
  }
  return {fontSize: options.minSize, lines: [words]};
};

const HighlightedLine: React.FC<{words: WordToken[]; accentColor: string; glow?: boolean}> = ({words, accentColor, glow}) => (
  <div style={{whiteSpace: "nowrap"}}>
    {words.map((word, index) => (
      <span
        key={`${word.text}-${index}`}
        style={{
          color: word.accent ? accentColor : undefined,
          marginRight: index < words.length - 1 ? "0.24em" : 0,
          textShadow: word.accent && glow ? `0 0 26px ${accentColor}55` : undefined,
        }}
      >
        {word.text.toUpperCase()}
      </span>
    ))}
  </div>
);

export const Headline: React.FC<{
  text: string;
  accent: string;
  accentColor: string;
  frame: number;
  fps: number;
}> = ({text, accent, accentColor, frame}) => {
  const words = useMemo(() => tokenize(text, accent), [text, accent]);
  const layout = useMemo(
    () =>
      fitLayout(words, {
        width: 960,
        maxLines: 3,
        maxSize: 84,
        minSize: 42,
        maxHeight: 246,
        charFactor: 0.64,
        lineHeight: 1.0,
      }),
    [words],
  );
  const enter = ramp(frame, 0, 9);
  return (
    <div
      style={{
        position: "absolute",
        left: 60,
        right: 60,
        top: 56,
        height: 250,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        fontFamily: FONT_DISPLAY,
        fontWeight: 900,
        fontSize: layout.fontSize,
        lineHeight: 1.0,
        letterSpacing: "0.012em",
        color: COLORS.ink,
        textAlign: "center",
        transform: `translateY(${(1 - enter) * -24}px) scale(${1.04 - 0.04 * enter})`,
        opacity: 0.35 + 0.65 * enter,
      }}
    >
      <div>
        {layout.lines.map((line, index) => (
          <HighlightedLine key={index} words={line} accentColor={accentColor} glow />
        ))}
      </div>
    </div>
  );
};

export const Caption: React.FC<{
  scene: SceneWithFrames;
  frame: number;
  frames: number;
  accentColor: string;
}> = ({scene, frame, frames, accentColor}) => {
  const switchFrame = Math.floor(Math.max(0, frames - 1) * (scene.caption_switch ?? 0.56));
  const useAlt = Boolean(scene.caption_alt) && frame >= switchFrame;
  const text = useAlt ? (scene.caption_alt as string) : scene.caption;
  const accent = useAlt ? (scene.caption_alt_accent ?? scene.caption_alt_accent ?? "") : scene.caption_accent;
  const words = useMemo(() => tokenize(text, accent), [text, accent]);
  const layout = useMemo(
    () =>
      fitLayout(words, {
        width: 960,
        maxLines: 3,
        maxSize: 50,
        minSize: 30,
        maxHeight: 238,
        charFactor: 0.59,
        lineHeight: 1.12,
      }),
    [words],
  );
  const enter = ramp(frame, 2, 11);
  const localFrame = useAlt ? frame - switchFrame : Math.max(0, frame - 2);
  const pop = useAlt ? easeOutCubic(clamp(localFrame / 7)) : enter;
  const scale = useAlt ? 1.07 - 0.07 * pop : 1.03 - 0.03 * enter;
  return (
    <div
      style={{
        position: "absolute",
        left: 60,
        right: 60,
        bottom: 88,
        minHeight: 220,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        fontFamily: FONT_DISPLAY,
        fontWeight: 800,
        fontSize: layout.fontSize,
        lineHeight: 1.12,
        letterSpacing: "0.01em",
        color: COLORS.ink,
        textAlign: "center",
        transform: `translateY(${(1 - pop) * 18}px) scale(${scale})`,
        opacity: useAlt ? 0.4 + 0.6 * pop : 0.3 + 0.7 * enter,
      }}
    >
      <div>
        {layout.lines.map((line, index) => (
          <HighlightedLine key={index} words={line} accentColor={accentColor} />
        ))}
      </div>
    </div>
  );
};

export const FlashCut: React.FC<{frame: number}> = ({frame}) => {
  const opacity = frame < 4 ? (1 - frame / 4) * 0.16 : 0;
  if (opacity <= 0) {
    return null;
  }
  return <AbsoluteFill style={{backgroundColor: "#FFFFFF", opacity, pointerEvents: "none"}} />;
};

export const Vignette: React.FC = () => (
  <AbsoluteFill
    style={{
      pointerEvents: "none",
      background:
        "radial-gradient(ellipse at 50% 44%, rgba(255,255,255,0.045) 0%, rgba(0,0,0,0) 44%, rgba(0,0,0,0.5) 100%)",
    }}
  />
);
