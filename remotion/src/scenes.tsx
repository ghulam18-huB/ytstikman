import React, {useMemo} from "react";
import {StickFigure} from "./StickFigure";
import type {SceneRenderProps} from "./types";
import {
  COLORS,
  FONT_DISPLAY,
  FONT_MONO,
  clamp,
  easeInOutCubic,
  easeOutCubic,
  lerp,
  ramp,
  smoothRange,
} from "./theme";

const GROUND_Y = 1380;

const makeRandom = (seed: number): (() => number) => {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
};

const fitFont = (text: string, width: number, maxSize: number, minSize = 16, factor = 0.64): number => {
  const size = Math.floor(width / Math.max(1, text.length * factor));
  return Math.max(minSize, Math.min(maxSize, size));
};

const StageLabel: React.FC<{
  x: number;
  y: number;
  text: string;
  color: string;
  maxSize?: number;
  maxWidth?: number;
  anchor?: "start" | "middle" | "end";
  weight?: number;
  opacity?: number;
  letterSpacing?: number;
}> = ({x, y, text, color, maxSize = 34, maxWidth = 470, anchor = "middle", weight = 800, opacity = 1, letterSpacing = 1.6}) => (
  <text
    x={x}
    y={y}
    textAnchor={anchor}
    fontFamily={FONT_DISPLAY}
    fontWeight={weight}
    fontSize={fitFont(text, maxWidth, maxSize, 18, 0.64)}
    letterSpacing={letterSpacing}
    fill={color}
    opacity={opacity}
  >
    {text.toUpperCase()}
  </text>
);

const GroundLine: React.FC<{y?: number; x1?: number; x2?: number; color?: string; width?: number; opacity?: number}> = ({
  y = GROUND_Y,
  x1 = 46,
  x2 = 1034,
  color = "#6F6C64",
  width = 4,
  opacity = 1,
}) => <line x1={x1} y1={y} x2={x2} y2={y} stroke={color} strokeWidth={width} strokeLinecap="round" opacity={opacity} />;

const wrapWords = (text: string, maxChars: number): string[] => {
  const words = text.trim().split(/\s+/).filter(Boolean);
  const lines: string[] = [];
  let current = "";
  for (const word of words) {
    if (!current) {
      current = word;
    } else if (current.length + 1 + word.length <= maxChars) {
      current += ` ${word}`;
    } else {
      lines.push(current);
      current = word;
    }
  }
  if (current) {
    lines.push(current);
  }
  return lines.length > 0 ? lines : [""];
};

const fitBlock = (
  text: string,
  width: number,
  maxLines: number,
  maxSize: number,
  minSize: number,
  lineHeight = 1.1,
): {fontSize: number; lines: string[]} => {
  for (let size = maxSize; size >= minSize; size -= 2) {
    const maxChars = Math.max(4, Math.floor(width / (size * 0.62)));
    const lines = wrapWords(text, maxChars);
    if (lines.length <= maxLines) {
      return {fontSize: size, lines};
    }
  }
  return {fontSize: minSize, lines: wrapWords(text, Math.max(4, Math.floor(width / (minSize * 0.62)))).slice(0, maxLines)};
};

const PillLabel: React.FC<{
  x: number;
  y: number;
  text: string;
  color: string;
  align?: "left" | "center";
  maxWidth?: number;
  maxSize?: number;
  fill?: string;
  border?: string;
  opacity?: number;
}> = ({x, y, text, color, align = "left", maxWidth = 620, maxSize = 30, fill = "#101010", border = "#333333", opacity = 1}) => {
  const size = fitFont(text, Math.max(60, maxWidth - 44), maxSize, 16, 0.66);
  const width = Math.min(maxWidth, text.length * size * 0.67 + 46);
  const height = size + 24;
  const left = align === "center" ? x - width / 2 : x;
  return (
    <g opacity={clamp(opacity)}>
      <rect x={left} y={y - height / 2} width={width} height={height} rx={height / 2} fill={fill} stroke={border} strokeWidth={2.5} />
      <text
        x={left + width / 2}
        y={y + size * 0.34}
        textAnchor="middle"
        fontFamily={FONT_DISPLAY}
        fontWeight={800}
        fontSize={size}
        letterSpacing={1.4}
        fill={color}
      >
        {text.toUpperCase()}
      </text>
    </g>
  );
};

const Sparkles: React.FC<{
  x: number;
  y: number;
  count?: number;
  radiusX?: number;
  radiusY?: number;
  frame: number;
  fps: number;
  color?: string;
  size?: number;
  opacity?: number;
  seed?: number;
}> = ({x, y, count = 7, radiusX = 130, radiusY = 130, frame, fps, color = COLORS.yellow, size = 16, opacity = 1, seed = 7}) => {
  if (opacity <= 0.01) {
    return null;
  }
  const rand = makeRandom(seed);
  const t = frame / fps;
  const items = Array.from({length: count}, (_, index) => {
    const angle = rand() * Math.PI * 2;
    const dist = 0.35 + rand() * 0.65;
    const px = x + Math.cos(angle) * radiusX * dist;
    const py = y + Math.sin(angle) * radiusY * dist;
    const s = size * (0.55 + rand() * 0.7);
    const twinkle = 0.35 + 0.65 * Math.abs(Math.sin(t * 2.6 + index * 1.73));
    return {px, py, s, twinkle, key: index};
  });
  return (
    <g opacity={clamp(opacity)}>
      {items.map((item) => (
        <path
          key={item.key}
          d={`M ${item.px} ${item.py - item.s} Q ${item.px} ${item.py} ${item.px + item.s} ${item.py} Q ${item.px} ${item.py} ${item.px} ${item.py + item.s} Q ${item.px} ${item.py} ${item.px - item.s} ${item.py} Q ${item.px} ${item.py} ${item.px} ${item.py - item.s} Z`}
          fill={color}
          opacity={item.twinkle}
        />
      ))}
    </g>
  );
};

const Trophy: React.FC<{x: number; y: number; scale?: number; opacity?: number}> = ({x, y, scale = 1, opacity = 1}) => (
  <g transform={`translate(${x} ${y}) scale(${scale})`} opacity={clamp(opacity)}>
    <circle cx={0} cy={-56} r={88} fill={COLORS.yellow} opacity={0.12} />
    <path
      d="M -36 -98 H 36 V -72 C 36 -44 20 -28 0 -28 C -20 -28 -36 -44 -36 -72 Z"
      fill={COLORS.yellow}
    />
    <path
      d="M -34 -88 C -64 -88 -64 -54 -32 -54"
      fill="none"
      stroke={COLORS.yellow}
      strokeWidth={9}
      strokeLinecap="round"
    />
    <path
      d="M 34 -88 C 64 -88 64 -54 32 -54"
      fill="none"
      stroke={COLORS.yellow}
      strokeWidth={9}
      strokeLinecap="round"
    />
    <line x1={0} y1={-28} x2={0} y2={-8} stroke={COLORS.yellow} strokeWidth={12} strokeLinecap="round" />
    <rect x={-26} y={-10} width={52} height={14} rx={5} fill={COLORS.yellow} />
    <rect x={-35} y={4} width={70} height={14} rx={5} fill="#C99F16" />
  </g>
);

const brushStroke = (x: number, y: number, width: number, height: number) => ({
  fill: COLORS.ink,
  stroke: COLORS.ink,
  strokeWidth: width,
  strokeLinejoin: "round",
  points: `${x - width / 2},${y + height} ${x + width / 2},${y + height} ${x + width / 2},${y} ${x - width / 2},${y + height * 0.18}`,
});

// ---------------------------------------------------------------------------
// 1. Split race: painters vs perfectionist / motivation vs discipline pullups
// ---------------------------------------------------------------------------

export const SplitRaceScene: React.FC<SceneRenderProps> = ({scene, frame, frames, fps, progress, time, accent}) => {
  const variant = scene.variant ?? "painters";
  const dividerOpacity = 0.9;

  if (variant === "pullups") {
    const barY = 700;
    const scale = 1.38;
    const hangOrigin = barY + 310 * scale;
    const leftCollapsed = progress >= 0.3;
    const hangOpacity = 1 - smoothRange(progress, 0.24, 0.31);
    const sitOpacity = smoothRange(progress, 0.26, 0.34);
    const activeLift = 0.5 - 0.5 * Math.cos(time * 12.5);
    const steadyLift = 0.5 - 0.5 * Math.cos(time * 4.1 - Math.PI / 2);
    const day = Math.min(30, 1 + Math.floor(progress * 29));
    const filledDots = Math.floor(progress * 10);

    const Frame: React.FC<{cx: number; color: string}> = ({cx, color}) => (
      <g>
        <line x1={cx - 128} y1={barY} x2={cx - 128} y2={GROUND_Y - 10} stroke={color} strokeWidth={10} strokeLinecap="round" />
        <line x1={cx + 128} y1={barY} x2={cx + 128} y2={GROUND_Y - 10} stroke={color} strokeWidth={10} strokeLinecap="round" />
        <line x1={cx - 148} y1={barY} x2={cx + 148} y2={barY} stroke={color} strokeWidth={11} strokeLinecap="round" />
        <line x1={cx - 150} y1={GROUND_Y - 10} x2={cx - 96} y2={GROUND_Y - 10} stroke={color} strokeWidth={10} strokeLinecap="round" />
        <line x1={cx + 96} y1={GROUND_Y - 10} x2={cx + 150} y2={GROUND_Y - 10} stroke={color} strokeWidth={10} strokeLinecap="round" />
      </g>
    );

    return (
      <g>
        <StageLabel x={270} y={445} text={scene.left_label ?? "MOTIVATION"} color="#CFCBC0" maxWidth={440} maxSize={38} />
        <StageLabel x={810} y={445} text={scene.right_label ?? "DISCIPLINE"} color={accent} maxWidth={440} maxSize={38} />
        <line x1={540} y1={390} x2={540} y2={1480} stroke="#242424" strokeWidth={3} opacity={dividerOpacity} />
        <GroundLine y={GROUND_Y} color="#4E4C47" />
        {/* Left: motivation fades */}
        <g opacity={0.78}>
          <Frame cx={270} color="#6E6B64" />
        </g>
        <g opacity={clamp(hangOpacity)}>
          <StickFigure
            x={270}
            y={hangOrigin}
            scale={scale}
            pose="pullup"
            lift={activeLift}
            phase={time}
            color={COLORS.ink}
          />
        </g>
        <g opacity={clamp(sitOpacity)}>
          <StickFigure x={212} y={GROUND_Y - 6} scale={0.98} pose="sit" phase={time} color="#BEB9AD" />
        </g>
        <text
          x={270}
          y={588}
          textAnchor="middle"
          fontFamily={FONT_DISPLAY}
          fontWeight={900}
          fontSize={66}
          fill={leftCollapsed ? "#77746C" : "#D8D3C7"}
        >
          {leftCollapsed ? "0 REPS" : "1 REP"}
        </text>
        <text
          x={270}
          y={655}
          textAnchor="middle"
          fontFamily={FONT_DISPLAY}
          fontWeight={700}
          fontSize={27}
          letterSpacing={2}
          fill="#77736A"
          opacity={clamp(sitOpacity)}
        >
          MOOD GONE
        </text>
        {/* Right: discipline repeats */}
        <g>
          <Frame cx={810} color="#8B8880" />
        </g>
        <StickFigure
          x={810}
          y={hangOrigin}
          scale={scale}
          pose="pullup"
          lift={steadyLift}
          phase={time}
          color={COLORS.ink}
          headband
        />
        <text
          x={810}
          y={588}
          textAnchor="middle"
          fontFamily={FONT_DISPLAY}
          fontWeight={900}
          fontSize={66}
          fill={accent}
        >
          DAY {day}
        </text>
        <text
          x={810}
          y={655}
          textAnchor="middle"
          fontFamily={FONT_DISPLAY}
          fontWeight={700}
          fontSize={27}
          letterSpacing={2}
          fill="#B9B4A8"
        >
          ROUTINE
        </text>
        {/* Day dots */}
        {Array.from({length: 10}, (_, index) => {
          const lx = 195 + index * 17;
          const rx = 735 + index * 17;
          return (
            <g key={index}>
              <circle cx={lx} cy={1475} r={6.5} fill={index === 0 && !leftCollapsed ? "#BDB8AC" : "#33312D"} />
              <circle cx={rx} cy={1475} r={6.5} fill={index < filledDots ? accent : "#33312D"} />
            </g>
          );
        })}
      </g>
    );
  }

  // Painters variant
  const finalCount = Number((scene.right_counter ?? "#20").replace(/[^0-9]/g, "")) || 20;
  const milestones = finalCount >= 20 ? [2, 5, 8, 13, 19, 20] : Array.from({length: 6}, (_, index) => Math.max(1, Math.round((finalCount * (index + 1)) / 6)));
  const milestoneIndex = Math.min(milestones.length - 1, Math.floor(clamp(progress * 1.04) * milestones.length));
  const displayCount = `#${milestones[milestoneIndex]}`;
  const reveal = clamp((progress - 0.06) / 0.84);
  const slumping = progress > 0.65;
  const rightDone = progress > 0.88;

  const leftCx = 315;
  const rightCx = 790;

  return (
    <g>
      <defs>
        <linearGradient id="paintSky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#18245E" />
          <stop offset="48%" stopColor="#56378C" />
          <stop offset="82%" stopColor="#B55D86" />
          <stop offset="100%" stopColor="#E78A6E" />
        </linearGradient>
        <clipPath id="rightCanvasClip">
          <rect x={rightCx - 112} y={680} width={224} height={300} rx={3} />
        </clipPath>
        <clipPath id="rightRevealClip">
          <rect x={rightCx - 112} y={680 + 300 * (1 - reveal)} width={224} height={300 * reveal} />
        </clipPath>
      </defs>

      <StageLabel x={270} y={445} text={scene.left_label ?? "PERFECTIONIST"} color="#C9C5BA" maxWidth={450} maxSize={36} />
      <StageLabel x={810} y={445} text={scene.right_label ?? "ACTION TAKER"} color={accent} maxWidth={450} maxSize={36} />
      <line x1={540} y1={390} x2={540} y2={1480} stroke="#242424" strokeWidth={3} opacity={dividerOpacity} />

      {/* Left counter */}
      <text x={270} y={575} textAnchor="middle" fontFamily={FONT_DISPLAY} fontWeight={900} fontSize={94} fill="#E7E2D7">
        {(scene.left_counter ?? "#1").toUpperCase()}
      </text>
      {/* Right counter */}
      <g transform={`translate(810 575) scale(${1 + 0.06 * Math.sin(clamp((progress * milestones.length) % 1 / 0.3) * Math.PI)}) translate(-810 -575)`}>
        <text x={810} y={575} textAnchor="middle" fontFamily={FONT_DISPLAY} fontWeight={900} fontSize={94} fill={accent}>
          {displayCount}
        </text>
      </g>
      <text x={270} y={642} textAnchor="middle" fontFamily={FONT_DISPLAY} fontWeight={700} fontSize={26} letterSpacing={2} fill="#7B776E">
        {slumping ? "STILL WAITING" : "STILL PLANNING"}
      </text>
      <text x={810} y={642} textAnchor="middle" fontFamily={FONT_DISPLAY} fontWeight={700} fontSize={26} letterSpacing={2} fill="#BDB7AA">
        KEEPS FINISHING
      </text>

      <GroundLine y={GROUND_Y} color="#55534D" />

      {/* Left easel + blank canvas */}
      <g>
        <line x1={leftCx} y1={690} x2={leftCx - 88} y2={GROUND_Y - 16} stroke={COLORS.orange} strokeWidth={13} strokeLinecap="round" />
        <line x1={leftCx} y1={690} x2={leftCx + 88} y2={GROUND_Y - 16} stroke={COLORS.orange} strokeWidth={13} strokeLinecap="round" />
        <line x1={leftCx - 60} y1={1180} x2={leftCx + 78} y2={1210} stroke={COLORS.orange} strokeWidth={12} strokeLinecap="round" />
        <rect x={leftCx - 114} y={680} width={228} height={300} rx={4} fill="#F0EDE4" stroke="#C9C3B5" strokeWidth={4} />
        <rect x={leftCx - 104} y={690} width={208} height={280} fill="#FAF8F2" opacity={0.7} />
        <g opacity={smoothRange(progress, 0.28, 0.5)}>
          <circle cx={leftCx - 22} cy={800} r={10} fill={COLORS.blue} opacity={0.5} />
          <path
            d={`M ${leftCx - 42} 838 Q ${leftCx - 10} 826 ${leftCx + 22} 842`}
            fill="none"
            stroke={COLORS.blue}
            strokeWidth={7}
            strokeLinecap="round"
            opacity={0.55}
          />
        </g>
        <line x1={leftCx - 132} y1={988} x2={leftCx + 132} y2={988} stroke={COLORS.orange} strokeWidth={12} strokeLinecap="round" />
      </g>
      <g opacity={slumping ? 1 : 1}>
        <StickFigure
          x={112}
          y={GROUND_Y - 8}
          scale={0.95}
          pose={slumping ? "sit" : "paint"}
          phase={time * 1.3}
          color={COLORS.ink}
          expression={slumping ? "sad" : "flat"}
        />
      </g>

      {/* Right easel + colorful finished painting */}
      <g>
        <line x1={rightCx} y1={680} x2={rightCx - 88} y2={GROUND_Y - 16} stroke={COLORS.orange} strokeWidth={13} strokeLinecap="round" />
        <line x1={rightCx} y1={680} x2={rightCx + 88} y2={GROUND_Y - 16} stroke={COLORS.orange} strokeWidth={13} strokeLinecap="round" />
        <line x1={rightCx - 60} y1={1180} x2={rightCx + 78} y2={1210} stroke={COLORS.orange} strokeWidth={12} strokeLinecap="round" />
        <rect x={rightCx - 116} y={676} width={232} height={308} rx={4} fill="#EFEBE1" stroke="#C9C3B5" strokeWidth={4} />
        <g clipPath="url(#rightRevealClip)">
          <g clipPath="url(#rightCanvasClip)">
            <rect x={rightCx - 112} y={680} width={224} height={300} fill="url(#paintSky)" />
            <circle cx={rightCx + 54} cy={772} r={30} fill={COLORS.yellow} />
            <circle cx={rightCx + 42} cy={764} r={26} fill="#F6C95B" opacity={0.3} />
            <ellipse cx={rightCx - 10} cy={988} rx={150} ry={58} fill="#2F8F5B" />
            <ellipse cx={rightCx + 76} cy={992} rx={100} ry={44} fill="#236E48" />
            <path
              d={`M ${rightCx - 42} 974 L ${rightCx - 36} 842`}
              stroke="#F4EFE4"
              strokeWidth={10}
              strokeLinecap="round"
            />
            <path
              d={`M ${rightCx - 38} 900 C ${rightCx - 76} 868 ${rightCx - 86} 842 ${rightCx - 92} 812`}
              stroke="#F4EFE4"
              strokeWidth={6}
              strokeLinecap="round"
              fill="none"
            />
            <path
              d={`M ${rightCx - 36} 884 C ${rightCx - 2} 858 ${rightCx + 18} 838 ${rightCx + 32} 806`}
              stroke="#F4EFE4"
              strokeWidth={6}
              strokeLinecap="round"
              fill="none"
            />
            <circle cx={rightCx - 96} cy={796} r={27} fill="#F4EFE4" opacity={0.94} />
            <circle cx={rightCx - 54} cy={814} r={30} fill="#E8F2E4" opacity={0.88} />
            <circle cx={rightCx + 34} cy={788} r={30} fill="#F4EFE4" opacity={0.92} />
            <circle cx={rightCx + 68} cy={824} r={26} fill="#D9EDD4" opacity={0.82} />
            <circle cx={rightCx - 6} cy={778} r={27} fill="#F9F6EE" opacity={0.9} />
            {[
              [rightCx - 76, 744, 4],
              [rightCx - 12, 712, 3.5],
              [rightCx + 82, 742, 4],
              [rightCx + 30, 730, 3],
              [rightCx - 52, 732, 3],
            ].map(([sx, sy, sr], index) => (
              <circle key={index} cx={sx} cy={sy} r={sr} fill="#FFFFFF" opacity={0.85} />
            ))}
            {[
              [rightCx - 92, 974, COLORS.pink],
              [rightCx - 64, 984, COLORS.yellow],
              [rightCx - 22, 976, "#FF8A65"],
              [rightCx + 18, 986, COLORS.pink],
              [rightCx + 64, 976, COLORS.yellow],
              [rightCx + 98, 986, COLORS.blue],
            ].map(([fx, fy, color], index) => (
              <circle key={index} cx={fx} cy={fy} r={6.5} fill={color as string} />
            ))}
          </g>
        </g>
        <line x1={rightCx - 132} y1={988} x2={rightCx + 132} y2={988} stroke={COLORS.orange} strokeWidth={12} strokeLinecap="round" />
        <Sparkles
          x={rightCx}
          y={800}
          count={7}
          radiusX={155}
          radiusY={180}
          frame={frame}
          fps={fps}
          color={COLORS.yellow}
          size={14}
          opacity={smoothRange(progress, 0.78, 0.95)}
          seed={41}
        />
      </g>
      <StickFigure
        x={604}
        y={GROUND_Y - 8}
        scale={0.95}
        pose={rightDone ? "cheer" : "paint"}
        phase={time * 2.1}
        color={COLORS.ink}
        headband
      />

      {/* Finished canvas stack + paint splatters */}
      {Array.from({length: Math.min(4, 1 + Math.floor(progress * 4))}, (_, index) => (
        <g key={index} transform={`translate(${955 + index * 14} ${1328 - index * 8}) rotate(${8 + index * 5})`}>
          <rect x={-42} y={-54} width={84} height={108} rx={3} fill="#20295E" stroke="#EFEBE1" strokeWidth={5} />
          <circle cx={12} cy={-16} r={14} fill={COLORS.yellow} />
          <rect x={-30} y={12} width={60} height={28} rx={2} fill="#2F8F5B" />
        </g>
      ))}
      {Array.from({length: 22}, (_, index) => {
        const rand = makeRandom(100 + index);
        const px = 620 + rand() * 420;
        const py = 1342 + rand() * 38;
        const colors = [COLORS.blue, COLORS.pink, COLORS.yellow, COLORS.green, "#FF8A65"];
        const visible = index / 22 <= clamp(progress * 1.2);
        return visible ? (
          <ellipse key={index} cx={px} cy={py} rx={5 + rand() * 9} ry={3 + rand() * 4} fill={colors[index % colors.length]} opacity={0.85} />
        ) : null;
      })}
      <Sparkles
        x={604}
        y={1140}
        count={5}
        radiusX={120}
        radiusY={120}
        frame={frame}
        fps={fps}
        color={COLORS.yellow}
        size={12}
        opacity={smoothRange(progress, 0.84, 0.96)}
        seed={19}
      />
    </g>
  );
};

// ---------------------------------------------------------------------------
// 2. Staircase: dream big, act small
// ---------------------------------------------------------------------------

export const StaircaseScene: React.FC<SceneRenderProps> = ({scene, frame, fps, progress, time, accent}) => {
  const labels = scene.step_labels ?? ["START", "TRY", "LEARN", "DONE"];
  const n = labels.length;
  const stepW = 150;
  const stepH = 150;
  const startX = Math.max(70, Math.min(230, (1080 - (n * stepW + 130)) / 2));
  const baseBottom = 1370;
  const pos = clamp((progress - 0.02) / 0.9) * (n - 0.001);
  const lastCenter = startX + (n - 1) * stepW + stepW / 2;
  const lastTop = baseBottom - n * stepH;
  const finalLanded = progress > 0.9;

  const nodes: Array<[number, number]> = [[startX - 54, baseBottom]];
  for (let index = 0; index < n; index += 1) {
    const center = startX + index * stepW + stepW / 2;
    const top = baseBottom - (index + 1) * stepH;
    nodes.push([center - 40, top]);
  }
  const targetIndex = Math.floor(pos);
  const frac = pos - targetIndex;
  const moveFrac = easeInOutCubic(clamp(frac / 0.74));
  const fromNode = nodes[Math.max(0, targetIndex)];
  const toNode = nodes[Math.min(nodes.length - 1, targetIndex + 1)];
  const figX = lerp(fromNode[0], toNode[0], moveFrac);
  const hop = Math.sin(Math.PI * clamp(frac / 0.74)) * 56;
  const figY = lerp(fromNode[1], toNode[1], moveFrac) - hop;
  const moving = frac < 0.76 && targetIndex < n;
  const figPose = finalLanded ? "cheer" : moving ? "run" : "stand";
  const figRotation = -Math.sin(Math.PI * clamp(frac / 0.74)) * 7;
  const trophyScale = easeOutCubic(clamp((pos - (n - 1)) / 0.35));
  const trophyX = lastCenter + 54;

  return (
    <g>
      <GroundLine y={baseBottom} color="#514F49" />
      <defs>
        <linearGradient id="stairBlock" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#343434" />
          <stop offset="100%" stopColor="#1E1E1E" />
        </linearGradient>
      </defs>
      {labels.map((label, index) => {
        const appear = easeOutCubic(clamp((pos - index + 0.35) / 0.35));
        if (appear <= 0) {
          return null;
        }
        const left = startX + index * stepW;
        const top = baseBottom - (index + 1) * stepH;
        const centerX = left + stepW / 2;
        const isFinal = index === n - 1;
        return (
          <g key={index} transform={`translate(${centerX} ${top + stepH / 2}) scale(${0.78 + 0.22 * appear}) translate(${-centerX} ${-(top + stepH / 2)})`} opacity={appear}>
            <rect x={left} y={top} width={stepW} height={stepH - 4} rx={4} fill="url(#stairBlock)" stroke={isFinal ? "#8E7C34" : "#4E4E4E"} strokeWidth={4} />
            <line x1={left + 4} y1={top + 5} x2={left + stepW - 4} y2={top + 5} stroke="#6A6A6A" strokeWidth={4} strokeLinecap="round" opacity={0.7} />
            <line x1={left + 5} y1={top + 12} x2={left + 5} y2={top + stepH - 14} stroke="#555555" strokeWidth={3} opacity={0.55} />
            <text
              x={centerX}
              y={top + stepH / 2 + 2}
              textAnchor="middle"
              dominantBaseline="middle"
              fontFamily={FONT_DISPLAY}
              fontWeight={800}
              fontSize={fitFont(label, 130, 27, 15, 0.66)}
              letterSpacing={0.8}
              fill="#E7E2D7"
            >
              {label.toUpperCase()}
            </text>
          </g>
        );
      })}

      {/* Trophy goal on the final step */}
      <g opacity={clamp(trophyScale)} transform={`translate(${trophyX} ${lastTop - 4}) scale(${0.62 + 0.2 * trophyScale}) translate(${-trophyX} ${-(lastTop - 4)})`}>
        <Trophy x={trophyX} y={lastTop - 4} scale={1} />
      </g>
      <Sparkles
        x={trophyX}
        y={lastTop - 72}
        count={7}
        radiusX={100}
        radiusY={100}
        frame={frame}
        fps={fps}
        color={accent}
        size={13}
        opacity={smoothRange(pos, n - 0.65, n - 0.15)}
        seed={63}
      />

      <StickFigure
        x={figX}
        y={figY}
        scale={0.78}
        pose={figPose}
        phase={time * 1.4}
        rotation={figRotation}
        color={COLORS.ink}
      />
    </g>
  );
};

// ---------------------------------------------------------------------------
// 3. Wall: face the obstacle / push through fear and overthinking
// ---------------------------------------------------------------------------

export const WallScene: React.FC<SceneRenderProps> = ({scene, frame, fps, progress, time, accent}) => {
  const barrierGrow = easeOutCubic(clamp(progress / 0.42));
  const pushPhase = easeInOutCubic(clamp((progress - 0.44) / 0.38));
  const barrierHeight = progress < 0.42 ? lerp(58, 800, barrierGrow) : lerp(800, 20, pushPhase);
  const barrierTop = GROUND_Y - barrierHeight;
  const barrierOpacity = 1 - smoothRange(progress, 0.84, 0.9);
  const pushing = progress >= 0.42 && progress <= 0.86;
  const figX = lerp(190, 410, pushPhase);
  const figPose = progress < 0.21 ? "think" : progress < 0.43 ? "slump" : progress < 0.86 ? "push" : "cheer";
  const figScale = progress < 0.43 ? 1.0 : 1.04;
  const thoughtOpacity = smoothRange(progress, 0.08, 0.2) * (1 - smoothRange(progress, 0.4, 0.46));
  const obstacleLabel = scene.obstacle_label ?? "PROBLEMS";
  const goalLabel = scene.goal_label ?? "START";
  const labelOpacity = 1 - smoothRange(progress, 0.6, 0.82);
  const reveal = smoothRange(progress, 0.4, 0.86);
  const scribbleTime = time * 3.2;

  const obstacleLabelY = Math.max(410, barrierTop - 34);
  const obstacleFont = fitFont(obstacleLabel, 400, 48, 24, 0.64);
  const goalLines = goalLabel.length > 15 && goalLabel.includes(" ") ? [goalLabel.slice(0, goalLabel.lastIndexOf(" ", Math.floor(goalLabel.length / 2))), goalLabel.slice(goalLabel.lastIndexOf(" ", Math.floor(goalLabel.length / 2)) + 1)] : [goalLabel];

  return (
    <g>
      <defs>
        <linearGradient id="doorGlow" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#241F0B" />
          <stop offset="100%" stopColor="#0B0A06" />
        </linearGradient>
      </defs>
      <GroundLine y={GROUND_Y} color="#55534D" />

      {/* Doorway behind the barrier */}
      <g opacity={0.45 + 0.55 * reveal}>
        <rect x={548} y={572} width={324} height={GROUND_Y - 572} rx={14} fill="url(#doorGlow)" stroke="#3A362A" strokeWidth={6} />
        <rect x={564} y={588} width={292} height={GROUND_Y - 588 - 26} rx={8} fill="none" stroke="#6B5D22" strokeWidth={3} opacity={0.8} />
        <circle cx={710} cy={850} r={128} fill={COLORS.yellow} opacity={0.07 + 0.07 * reveal} />
        <Trophy x={710} y={992} scale={1.08} opacity={0.35 + 0.65 * reveal} />
        {goalLines.map((line, index) => (
          <text
            key={index}
            x={710}
            y={1092 + index * 46}
            textAnchor="middle"
            fontFamily={FONT_DISPLAY}
            fontWeight={900}
            fontSize={fitFont(line, 282, 44, 24, 0.64)}
            letterSpacing={1}
            fill={accent}
            opacity={0.25 + 0.75 * reveal}
          >
            {line.toUpperCase()}
          </text>
        ))}
        <Sparkles
          x={710}
          y={850}
          count={8}
          radiusX={150}
          radiusY={230}
          frame={frame}
          fps={fps}
          color={accent}
          size={15}
          opacity={smoothRange(progress, 0.74, 0.94)}
          seed={71}
        />
      </g>

      {/* Red barrier */}
      <g opacity={clamp(barrierOpacity)}>
        <rect x={498} y={barrierTop} width={384} height={barrierHeight} rx={4} fill={COLORS.redDark} />
        <rect x={498} y={barrierTop} width={13} height={barrierHeight} fill="#E85248" opacity={0.75} />
        <rect x={498} y={barrierTop} width={384} height={Math.min(14, barrierHeight)} fill="#E85248" rx={2} />
        <text
          x={690}
          y={obstacleLabelY}
          textAnchor="middle"
          fontFamily={FONT_DISPLAY}
          fontWeight={900}
          fontSize={obstacleFont}
          letterSpacing={0.8}
          fill="#FF6A5E"
          opacity={labelOpacity}
        >
          {obstacleLabel.toUpperCase()}
        </text>
      </g>

      {/* Push effort lines */}
      {pushing ? (
        <g opacity={0.75 * Math.sin(clamp((progress - 0.44) / 0.4) * Math.PI)}>
          <line x1={478} y1={860} x2={452} y2={848} stroke={COLORS.ink} strokeWidth={5} strokeLinecap="round" />
          <line x1={482} y1={930} x2={446} y2={930} stroke={COLORS.ink} strokeWidth={5} strokeLinecap="round" />
          <line x1={478} y1={1000} x2={452} y2={1014} stroke={COLORS.ink} strokeWidth={5} strokeLinecap="round" />
        </g>
      ) : null}

      {/* Overthinking scribble cloud */}
      <g opacity={clamp(thoughtOpacity)} transform={`translate(${205 + Math.sin(scribbleTime) * 12} ${986 + Math.cos(scribbleTime * 1.3) * 8})`}>
        <path
          d={`M -52 10 C -86 -26 -36 -66 2 -44 C 30 -80 86 -42 58 -4 C 88 32 34 64 4 38 C -26 72 -80 44 -52 10 Z`}
          fill="#1A1A1A"
          stroke="#7D7970"
          strokeWidth={5}
          strokeLinejoin="round"
        />
        <path
          d={`M -28 4 C -14 -16 12 -14 16 6 C 20 26 -12 30 -18 12 C -22 -2 2 -10 20 -6 M -24 20 C -8 36 22 32 34 12`}
          fill="none"
          stroke="#BDB8AC"
          strokeWidth={5}
          strokeLinecap="round"
        />
      </g>

      <StickFigure
        x={figX}
        y={GROUND_Y - 8}
        scale={figScale}
        pose={figPose}
        phase={time * 2.2}
        color={COLORS.ink}
        expression={figPose === "push" ? "strain" : figPose === "slump" ? "sad" : figPose === "cheer" ? "happy" : "flat"}
      />
    </g>
  );
};

// ---------------------------------------------------------------------------
// 4. Mirror: become the person you are acting like
// ---------------------------------------------------------------------------

export const MirrorScene: React.FC<SceneRenderProps> = ({scene, frame, fps, progress, time, accent}) => {
  const appear = easeOutCubic(clamp(progress / 0.18));
  const reflect = smoothRange(progress, 0.18, 0.5);
  const flex = progress >= 0.56;
  const labelPop = easeOutCubic(clamp((progress - 0.34) / 0.22));
  const label = scene.mirror_label ?? "ALREADY MADE IT";
  const actualPose = progress < 0.2 ? "think" : flex ? "flex" : "stand";
  const reflectionPose = progress < 0.34 ? "stand" : flex ? "flex" : "point";
  const mirrorLabelSize = fitFont(label, 372, 36, 17, 0.64);

  return (
    <g>
      <defs>
        <linearGradient id="mirrorGlass" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#1D222C" />
          <stop offset="45%" stopColor="#101218" />
          <stop offset="100%" stopColor="#07080B" />
        </linearGradient>
        <clipPath id="mirrorGlassClip">
          <rect x={506} y={496} width={428} height={848} rx={82} />
        </clipPath>
      </defs>

      <GroundLine y={GROUND_Y} color="#55534D" />
      <ellipse cx={720} cy={GROUND_Y + 4} rx={300} ry={26} fill={accent} opacity={0.06 + 0.08 * labelPop} />

      {/* Mirror outer glow + frame */}
      <rect
        x={478}
        y={468}
        width={484}
        height={908}
        rx={106}
        fill="none"
        stroke={accent}
        strokeWidth={20}
        opacity={0.12 + 0.2 * labelPop}
      />
      <g opacity={clamp(0.35 + 0.65 * appear)}>
        <rect x={490} y={480} width={460} height={884} rx={98} fill="#0B0C10" stroke="#2B2D33" strokeWidth={22} />
        <rect x={505} y={495} width={430} height={854} rx={84} fill="url(#mirrorGlass)" stroke="#E8E2D5" strokeWidth={7} />

        {/* Ornament at the top of the frame */}
        <circle cx={720} cy={478} r={22} fill="#0B0C10" stroke={accent} strokeWidth={6} />
        <circle cx={720} cy={478} r={7} fill={accent} />

        <g clipPath="url(#mirrorGlassClip)">
          {/* Delusional confidence aura inside the mirror */}
          <circle cx={720} cy={960} r={215} fill={accent} opacity={0.05 + 0.11 * reflect} />
          <circle cx={720} cy={960} r={148} fill="none" stroke={accent} strokeWidth={3} opacity={0.12 + 0.18 * reflect} strokeDasharray="4 16" />
          <path d="M 514 500 L 690 500 L 590 860 L 514 880 Z" fill="#FFFFFF" opacity={0.035} />
          <path d="M 760 500 L 830 500 L 700 1180 L 640 1180 Z" fill="#FFFFFF" opacity={0.025} />

          {/* The future self in the glass */}
          <g opacity={0.18 + 0.82 * reflect} transform={`translate(0 ${(1 - reflect) * 26})`}>
            <ellipse cx={720} cy={1338} rx={150 + 30 * reflect} ry={18} fill="#000000" opacity={0.5} />
            <StickFigure
              x={720}
              y={1326}
              scale={0.98}
              pose={reflectionPose}
              phase={time * 1.9}
              color={COLORS.ink}
              bulk={1 + 0.2 * reflect}
              headband={reflect > 0.5}
              expression={flex ? "happy" : "smile"}
            />
            <Sparkles
              x={720}
              y={860}
              count={8}
              radiusX={190}
              radiusY={220}
              frame={frame}
              fps={fps}
              color={accent}
              size={16}
              opacity={smoothRange(progress, 0.52, 0.78)}
              seed={88}
            />
          </g>

          {/* Glass shine lines */}
          <line x1={552} y1={600} x2={604} y2={532} stroke="#FFFFFF" strokeWidth={7} strokeLinecap="round" opacity={0.16} />
          <line x1={558} y1={652} x2={642} y2={548} stroke="#FFFFFF" strokeWidth={4} strokeLinecap="round" opacity={0.1} />
        </g>
      </g>

      {/* Real person facing the mirror */}
      <ellipse cx={252} cy={GROUND_Y + 2} rx={95} ry={15} fill="#000000" opacity={0.55} />
      <g opacity={clamp(0.45 + 0.55 * appear)}>
        <StickFigure
          x={252}
          y={GROUND_Y - 8}
          scale={1.0}
          pose={actualPose}
          phase={time * 1.7}
          color={flex ? COLORS.ink : "#C9C4B9"}
          bulk={1 + 0.12 * labelPop}
          headband={progress > 0.62}
          expression={progress < 0.2 ? "flat" : flex ? "happy" : "smile"}
        />
      </g>

      {/* Thought dots leading to the mirror */}
      {appear > 0.2 ? (
        <g opacity={0.35 * appear}>
          <circle cx={330} cy={900} r={5} fill="#9C978D" />
          <circle cx={358} cy={880} r={7} fill="#9C978D" />
          <circle cx={394} cy={858} r={9} fill={accent} opacity={0.7 + 0.3 * reflect} />
        </g>
      ) : null}

      {/* Mirror nameplate */}
      <g
        opacity={labelPop}
        transform={`translate(720 ${1448}) scale(${0.86 + 0.14 * labelPop}) translate(-720 -1448)`}
      >
        <rect x={505} y={1414} width={430} height={68} rx={20} fill="#101010" stroke={accent} strokeWidth={4} />
        <rect x={516} y={1424} width={8} height={48} rx={4} fill={accent} />
        <text
          x={726}
          y={1458}
          textAnchor="middle"
          fontFamily={FONT_DISPLAY}
          fontWeight={900}
          fontSize={mirrorLabelSize}
          letterSpacing={1.2}
          fill={accent}
        >
          {label.toUpperCase()}
        </text>
      </g>
    </g>
  );
};

// ---------------------------------------------------------------------------
// 5. Seed & tree: what people see vs the unseen roots
// ---------------------------------------------------------------------------

const ROOTS: Array<{d: string; width: number; delay: number; accent?: boolean}> = [
  {d: "M 560 890 C 548 965 588 1020 560 1100 C 532 1175 586 1245 552 1335 C 538 1375 558 1415 535 1470", width: 18, delay: 0},
  {d: "M 557 982 C 500 1000 456 1042 402 1072 C 368 1090 338 1088 304 1112", width: 12, delay: 0.08},
  {d: "M 566 1032 C 632 1042 686 1076 744 1102 C 786 1120 826 1120 862 1146", width: 12, delay: 0.14},
  {d: "M 562 1118 C 494 1142 452 1192 372 1222 C 330 1238 294 1242 252 1280", width: 12, delay: 0.2, accent: true},
  {d: "M 560 1182 C 640 1206 678 1254 754 1284 C 804 1302 844 1330 882 1370", width: 11, delay: 0.27},
  {d: "M 552 1310 C 492 1344 438 1372 378 1408 C 344 1428 316 1452 286 1482", width: 10, delay: 0.34, accent: true},
  {d: "M 553 1356 C 618 1386 668 1418 726 1446 C 760 1462 790 1478 816 1496", width: 9, delay: 0.4},
  {d: "M 418 1062 C 406 1112 382 1142 338 1164", width: 7, delay: 0.22},
  {d: "M 704 1086 C 726 1142 782 1164 812 1208", width: 7, delay: 0.28},
  {d: "M 430 1204 C 440 1260 410 1290 382 1318", width: 7, delay: 0.34},
  {d: "M 704 1270 C 690 1320 718 1360 748 1388", width: 6, delay: 0.42},
  {d: "M 380 1412 C 390 1444 416 1464 436 1490", width: 6, delay: 0.46},
];

export const SeedTreeScene: React.FC<SceneRenderProps> = ({scene, frame, fps, progress, time, accent}) => {
  const groundY = 888;
  const grow = easeOutCubic(clamp((progress - 0.06) / 0.68));
  const bloom = smoothRange(progress, 0.64, 0.92);
  const rootP = easeOutCubic(clamp((progress - 0.04) / 0.74));
  const seenLabel = scene.seen_label ?? "WHAT PEOPLE SEE";
  const unseenLabel = scene.unseen_label ?? "WHAT PEOPLE DON'T SEE";
  const canopyScale = 0.34 + 0.66 * grow;

  const sw = (index: number): number => {
    const angle = (index * 137.5 * Math.PI) / 180;
    return Math.sin(time * 2.2 + index) * 4 + Math.sin(angle) * 0;
  };

  return (
    <g>
      <defs>
        <clipPath id="soilClip">
          <rect x={44} y={groundY} width={992} height={620} />
        </clipPath>
        <linearGradient id="soilFill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#1D1711" />
          <stop offset="55%" stopColor="#120F0B" />
          <stop offset="100%" stopColor="#080706" />
        </linearGradient>
        <radialGradient id="canopyGlow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor={accent} stopOpacity="0.18" />
          <stop offset="100%" stopColor={accent} stopOpacity="0" />
        </radialGradient>
      </defs>

      {/* Sky glow behind tree */}
      <circle cx={565} cy={640} r={310} fill="url(#canopyGlow)" opacity={0.4 + 0.6 * grow} />

      {/* Labels */}
      <PillLabel x={64} y={404} text={seenLabel} color="#E8E3D8" fill="#111111" border="#3B3B3B" maxWidth={560} maxSize={30} />

      {/* Above ground: figure watering the tree */}
      <line x1={44} y1={groundY} x2={1036} y2={groundY} stroke="#6C665C" strokeWidth={5} strokeLinecap="round" />
      <g opacity={clamp(progress / 0.12)}>
        <ellipse cx={178} cy={groundY + 3} rx={68} ry={11} fill="#000000" opacity={0.5} />
        <StickFigure x={168} y={groundY - 6} scale={0.62} pose="point" phase={time * 1.6} color="#CFCAC0" />
        {/* Watering can */}
        <g transform={`translate(292 ${790 + Math.sin(time * 4) * 3}) rotate(24)`}>
          <rect x={-26} y={-18} width={52} height={36} rx={7} fill={accent} />
          <path d="M -26 -8 L -56 -24" stroke={accent} strokeWidth={9} strokeLinecap="round" />
          <path d="M 24 -6 C 46 -12 46 14 22 10" fill="none" stroke={accent} strokeWidth={7} strokeLinecap="round" />
          <rect x={-32} y={-24} width={64} height={9} rx={4} fill="#FFF2A8" opacity={0.65} />
        </g>
        {/* Water drops */}
        {Array.from({length: 7}, (_, index) => {
          const fall = ((time * 0.95 + index * 0.17) % 1);
          const dx = 326 + index * 13 + fall * 40;
          const dy = 815 + fall * 74;
          return <ellipse key={index} cx={dx} cy={dy} rx={4.5} ry={8} fill={COLORS.blue} opacity={(1 - fall) * 0.8} />;
        })}
      </g>

      {/* Tree above ground */}
      <g transform={`translate(560 ${groundY}) scale(${(0.28 + 0.72 * grow).toFixed(3)}) translate(-560 ${-groundY})`} opacity={clamp(0.2 + grow * 1.3)}>
        <path
          d="M 560 890 C 543 820 584 760 556 676 C 544 640 564 606 562 578"
          fill="none"
          stroke="#B8B0A1"
          strokeWidth={25}
          strokeLinecap="round"
        />
        <path d="M 558 770 C 518 730 486 708 452 678" fill="none" stroke="#B8B0A1" strokeWidth={15} strokeLinecap="round" />
        <path d="M 562 730 C 606 696 642 676 678 650" fill="none" stroke="#B8B0A1" strokeWidth={15} strokeLinecap="round" />
        <path d="M 560 660 C 536 634 514 616 492 596" fill="none" stroke="#B8B0A1" strokeWidth={11} strokeLinecap="round" />

        {/* Canopy made of bold flat leaf masses */}
        <g transform={`translate(560 622) scale(${canopyScale.toFixed(3)}) translate(-560 -622)`} opacity={clamp((grow - 0.18) / 0.35)}>
          <circle cx={430} cy={660} r={130} fill="#234B34" />
          <circle cx={690} cy={660} r={126} fill="#234B34" />
          <circle cx={458} cy={548} r={142} fill="#2C5B3E" />
          <circle cx={652} cy={540} r={138} fill="#2C5B3E" />
          <circle cx={558} cy={500} r={154} fill="#356B49" />
          <circle cx={558} cy={640} r={150} fill="#2F6042" />
          <circle cx={476} cy={520} r={62} fill="#3D7A53" opacity={0.8} />
          <circle cx={642} cy={494} r={54} fill="#3D7A53" opacity={0.72} />
          <circle cx={588} cy={592} r={72} fill="#3B7650" opacity={0.65} />
          {/* Highlight leaves in accent */}
          {[
            [412, 594, 20],
            [502, 468, 16],
            [632, 446, 18],
            [718, 574, 15],
            [594, 660, 16],
            [462, 704, 13],
          ].map(([lx, ly, lr], index) => (
            <circle key={index} cx={lx + sw(index)} cy={ly} r={lr} fill={accent} opacity={0.52 + 0.4 * bloom} />
          ))}
          {/* Fruit / rewards */}
          <g opacity={bloom}>
            {[
              [444, 626, 21],
              [674, 568, 22],
              [560, 468, 20],
              [590, 700, 18],
              [502, 562, 16],
              [716, 668, 16],
            ].map(([fx, fy, fr], index) => (
              <g key={index} transform={`translate(${fx} ${fy + Math.sin(time * 2 + index) * 3})`}>
                <circle cx={0} cy={0} r={fr} fill={index % 2 === 0 ? accent : COLORS.red} />
                <circle cx={-5} cy={-6} r={fr * 0.28} fill="#FFFFFF" opacity={0.5} />
              </g>
            ))}
          </g>
        </g>
      </g>

      {/* Underground soil cross-section */}
      <rect x={44} y={groundY} width={992} height={620} fill="url(#soilFill)" />
      <line x1={44} y1={groundY} x2={1036} y2={groundY} stroke="#8A7A5B" strokeWidth={6} strokeLinecap="round" />

      <g clipPath="url(#soilClip)">
        {/* Soil texture */}
        {Array.from({length: 46}, (_, index) => {
          const rand = makeRandom(500 + index);
          const sx = 60 + rand() * 960;
          const sy = groundY + 28 + rand() * 560;
          const sr = 1.8 + rand() * 4;
          return <circle key={index} cx={sx} cy={sy} r={sr} fill="#4A3C2B" opacity={0.45} />;
        })}

        {/* Root glow underlay */}
        <g opacity={0.22 * rootP}>
          {ROOTS.map((root, index) => (
            <path key={index} d={root.d} fill="none" stroke={accent} strokeWidth={root.width + 16} strokeLinecap="round" />
          ))}
        </g>

        {/* Root network drawn progressively from the trunk down */}
        {ROOTS.map((root, index) => {
          const local = easeOutCubic(clamp((rootP - root.delay) / Math.max(0.22, 1 - root.delay)));
          const color = root.accent ? accent : index === 0 ? "#E9E1D0" : "#C7BEAC";
          return (
            <path
              key={index}
              d={root.d}
              fill="none"
              stroke={color}
              strokeWidth={root.width}
              strokeLinecap="round"
              pathLength={1}
              strokeDasharray={1}
              strokeDashoffset={1 - local}
              opacity={0.94}
            />
          );
        })}

        {/* Seed / origin node */}
        <g transform={`translate(560 ${groundY})`}>
          <ellipse cx={0} cy={4} rx={24} ry={12} fill="#3B2C1D" stroke="#8B6D48" strokeWidth={3} />
          {[0, 1, 2, 3, 4, 5, 6, 7].map((index) => {
            const angle = (index / 8) * Math.PI * 2;
            const pulse = (time * 0.55 + index / 8) % 1;
            const dist = 26 + pulse * 150;
            return (
              <circle
                key={index}
                cx={Math.cos(angle) * dist * 1.4}
                cy={Math.abs(Math.sin(angle)) * dist + 20}
                r={4}
                fill={accent}
                opacity={(1 - pulse) * 0.55 * rootP}
              />
            );
          })}
        </g>

        {/* Glowing nutrient nodes along the root tips */}
        {[
          [304, 1112, 0.2],
          [862, 1146, 0.26],
          [252, 1280, 0.32],
          [882, 1370, 0.4],
          [286, 1482, 0.46],
          [816, 1496, 0.52],
        ].map(([nx, ny, delay], index) => {
          const opacity = smoothRange(rootP, delay as number, (delay as number) + 0.12);
          return (
            <g key={index} opacity={opacity * (0.72 + 0.28 * Math.sin(time * 3 + index))}>
              <circle cx={nx as number} cy={ny as number} r={22} fill={accent} opacity={0.14} />
              <circle cx={nx as number} cy={ny as number} r={7} fill={accent} />
            </g>
          );
        })}
      </g>

      {/* Unseen work label below the soil cross-section */}
      <PillLabel
        x={64}
        y={1560}
        text={unseenLabel}
        color={accent}
        fill="#0B0907"
        border="#4A3F1C"
        maxWidth={600}
        maxSize={30}
      />

      {/* Sparkles for the visible harvest */}
      <Sparkles
        x={560}
        y={600}
        count={8}
        radiusX={320}
        radiusY={230}
        frame={frame}
        fps={fps}
        color={accent}
        size={15}
        opacity={bloom}
        seed={33}
      />
    </g>
  );
};

// ---------------------------------------------------------------------------
// 6. Climb: one more rep, slip, get up, keep climbing
// ---------------------------------------------------------------------------

const CLIMB_NODES: Array<[number, number]> = [
  [132, 1368],
  [268, 1216],
  [400, 1101],
  [534, 986],
  [668, 866],
  [798, 736],
  [912, 596],
];

const ledgeRects: Array<[number, number, number]> = [
  [200, 1216, 130],
  [330, 1101, 135],
  [465, 986, 135],
  [600, 866, 130],
  [730, 736, 130],
  [860, 596, 140],
];

const slipSetback = (p: number, center: number, half: number, amount: number): number => {
  const d = Math.abs(p - center);
  if (d >= half) {
    return 0;
  }
  return amount * (0.5 + 0.5 * Math.cos((Math.PI * d) / half));
};

export const ClimbScene: React.FC<SceneRenderProps> = ({scene, frame, fps, progress, time, accent}) => {
  const baseP = clamp(progress / 0.94);
  const setback = slipSetback(baseP, 0.32, 0.075, 0.052) + slipSetback(baseP, 0.64, 0.075, 0.058);
  const travel = clamp(baseP - setback);
  const slipping = setback > 0.012;
  const landed = progress >= 0.92;
  const scaled = travel * (CLIMB_NODES.length - 1);
  const fromIndex = Math.min(CLIMB_NODES.length - 2, Math.floor(scaled));
  const frac = easeInOutCubic(clamp(scaled - fromIndex));
  const fromNode = CLIMB_NODES[fromIndex];
  const toNode = CLIMB_NODES[fromIndex + 1];
  const figX = lerp(fromNode[0], toNode[0], frac);
  const figY = lerp(fromNode[1], toNode[1], frac) - (slipping ? 0 : Math.sin(frac * Math.PI) * 26);
  const slipLabel = scene.slip_label ?? "AGAIN";
  const figPose = landed ? "cheer" : slipping ? "slump" : travel < 0.03 ? "stand" : "lift";
  const figRotation = slipping ? 12 : landed ? 0 : -7;
  const labelOpacity = clamp((setback / 0.04) * 2.4) * (1 - smoothRange(progress, 0.86, 0.94));
  const flagWave = Math.sin(time * 6.2) * 7;

  return (
    <g>
      <defs>
        <linearGradient id="climbRock" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#262626" />
          <stop offset="55%" stopColor="#171717" />
          <stop offset="100%" stopColor="#0B0B0B" />
        </linearGradient>
        <linearGradient id="climbFace" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#222222" />
          <stop offset="100%" stopColor="#101010" />
        </linearGradient>
      </defs>

      <GroundLine y={GROUND_Y} color="#55534D" />
      <ellipse cx={900} cy={600} rx={270} ry={210} fill={accent} opacity={0.05 + 0.07 * (landed ? 1 : 0)} />

      {/* Blocky mountain staircase */}
      <path
        d="M 46 1380 L 118 1380 L 118 1292 L 200 1292 L 200 1216 L 330 1216 L 330 1101 L 465 1101 L 465 986 L 600 986 L 600 866 L 730 866 L 730 736 L 860 736 L 860 596 L 1004 596 L 1004 1380 Z"
        fill="url(#climbRock)"
        stroke="#3D3B38"
        strokeWidth={5}
        strokeLinejoin="round"
      />

      {/* Ledge top faces */}
      {ledgeRects.map(([lx, ly, lw], index) => (
        <g key={index}>
          <rect x={lx} y={ly} width={lw} height={22} fill="url(#climbFace)" stroke="#57534C" strokeWidth={3} />
          <line x1={lx + 8} y1={ly + 6} x2={lx + lw - 8} y2={ly + 6} stroke="#8B8478" strokeWidth={3} strokeLinecap="round" opacity={0.65} />
          <path d={`M ${lx + 24} ${ly + 38} L ${lx + 38} ${ly + 80} L ${lx + 28} ${ly + 122}`} fill="none" stroke="#33312D" strokeWidth={4} strokeLinecap="round" opacity={0.8} />
          <path d={`M ${lx + lw - 28} ${ly + 50} L ${lx + lw - 40} ${ly + 96}`} fill="none" stroke="#33312D" strokeWidth={4} strokeLinecap="round" opacity={0.65} />
        </g>
      ))}

      {/* Vertical cliff striations */}
      {Array.from({length: 12}, (_, index) => {
        const x = 150 + index * 74;
        return <line key={index} x1={x} y1={920 + (index % 4) * 80} x2={x - 10} y2={1110 + (index % 3) * 60} stroke="#080808" strokeWidth={4} opacity={0.5} />;
      })}

      {/* Progress trail */}
      <path
        d={CLIMB_NODES.map(([nx, ny], index) => `${index === 0 ? "M" : "L"} ${nx} ${ny - 8}`).join(" ")}
        fill="none"
        stroke={accent}
        strokeWidth={5}
        strokeLinecap="round"
        strokeDasharray="3 22"
        opacity={0.25 + 0.3 * progress}
      />

      {/* Goal flag on the peak */}
      <g>
        <line x1={965} y1={596} x2={965} y2={448} stroke="#EFE9DD" strokeWidth={9} strokeLinecap="round" />
        <path
          d={`M 965 454 L 1040 ${468 + flagWave} L 965 ${502 + flagWave * 0.4} Z`}
          fill={accent}
          stroke={accent}
          strokeWidth={4}
          strokeLinejoin="round"
        />
        <circle cx={965} cy={444} r={10} fill={accent} />
      </g>

      {/* Climber */}
      <ellipse cx={figX + 12} cy={figY + 8} rx={74} ry={12} fill="#000000" opacity={0.55} />
      <StickFigure
        x={figX}
        y={figY}
        scale={0.76}
        pose={figPose}
        phase={time * 2.4}
        rotation={figRotation}
        color={COLORS.ink}
        bulk={1.06}
        headband={progress > 0.7}
        expression={landed ? "happy" : slipping ? "sad" : "strain"}
      />

      {/* Slip callout badge */}
      <g
        opacity={clamp(labelOpacity)}
        transform={`translate(${clamp(figX, 150, 900)} ${clamp(figY - 292, 430, 1300)}) scale(${0.86 + 0.14 * clamp(labelOpacity)})`}
      >
        <rect x={-112} y={-28} width={224} height={56} rx={28} fill="#19110F" stroke={COLORS.red} strokeWidth={4} />
        <text x={0} y={10} textAnchor="middle" fontFamily={FONT_DISPLAY} fontWeight={900} fontSize={fitFont(slipLabel, 180, 28, 15, 0.66)} letterSpacing={1.2} fill="#FF6A5E">
          {slipLabel.toUpperCase()}
        </text>
      </g>

      {/* Small rising arrows around the climber */}
      {!landed
        ? [0, 1, 2].map((index) => {
            const rise = ((time * 0.9 + index * 0.33) % 1);
            return (
              <path
                key={index}
                d={`M ${figX - 92 - index * 22} ${figY - 90 - rise * 90} l 0 -22 m -10 10 l 10 -10 l 10 10`}
                fill="none"
                stroke={accent}
                strokeWidth={5}
                strokeLinecap="round"
                strokeLinejoin="round"
                opacity={(1 - rise) * 0.45}
              />
            );
          })
        : null}

      <Sparkles
        x={965}
        y={510}
        count={9}
        radiusX={140}
        radiusY={150}
        frame={frame}
        fps={fps}
        color={accent}
        size={15}
        opacity={smoothRange(progress, 0.88, 0.98)}
        seed={91}
      />
      {landed ? (
        <g opacity={smoothRange(progress, 0.92, 0.99)}>
          <circle cx={965} cy={470} r={100} fill="none" stroke={accent} strokeWidth={3} opacity={0.24} />
          <circle cx={965} cy={470} r={140} fill="none" stroke={accent} strokeWidth={2} opacity={0.12} />
        </g>
      ) : null}
    </g>
  );
};

// ---------------------------------------------------------------------------
// 7. Comfort zone: leave the safe box and step into growth
// ---------------------------------------------------------------------------

export const ComfortZoneScene: React.FC<SceneRenderProps> = ({scene, frame, fps, progress, time, accent}) => {
  const jumpStart = 0.36;
  const jumpEnd = 0.7;
  const jumpT = easeInOutCubic(clamp((progress - jumpStart) / (jumpEnd - jumpStart)));
  const sitting = progress < jumpStart;
  const landed = progress >= jumpEnd;
  const jumping = !sitting && !landed;
  const figX = lerp(274, 742, jumpT);
  const jumpY = Math.sin(Math.PI * jumpT) * 285;
  const figY = GROUND_Y - 8 - jumpY;
  const plantGrow = easeOutCubic(clamp((progress - jumpEnd) / 0.24));
  const comfortLabel = scene.comfort_label ?? "COMFORT ZONE";
  const riskLabel = scene.risk_label ?? "RISK";
  const plantLabel = scene.plant_label ?? "GROWTH";
  const figPose = sitting ? "sit" : landed ? (progress > 0.9 ? "cheer" : "stand") : "run";
  const arcOpacity = smoothRange(progress, 0.2, 0.42) * (1 - smoothRange(progress, 0.78, 0.92));
  const boxDim = 1 - 0.35 * jumpT;

  return (
    <g transform="translate(0 -100)">
      <defs>
        <linearGradient id="comfortBox" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#1D1D1D" />
          <stop offset="100%" stopColor="#111111" />
        </linearGradient>
        <linearGradient id="comfortSeat" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#303030" />
          <stop offset="100%" stopColor="#1E1E1E" />
        </linearGradient>
        <radialGradient id="growthGlow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor={accent} stopOpacity="0.28" />
          <stop offset="100%" stopColor={accent} stopOpacity="0" />
        </radialGradient>
      </defs>

      {/* Risk gap abyss */}
      <path d="M 458 1360 L 622 1360 L 600 1524 L 548 1468 L 502 1524 L 470 1462 Z" fill="#2A0907" />
      <path d="M 472 1362 L 500 1470 L 484 1516 L 610 1516 L 596 1462 L 616 1362" fill="none" stroke={COLORS.red} strokeWidth={4} opacity={0.5} />
      <path d="M 520 1410 Q 546 1430 532 1462 M 566 1402 Q 544 1432 566 1464" fill="none" stroke="#FF6A5E" strokeWidth={4} strokeLinecap="round" opacity={0.42} />

      {/* Left and right islands */}
      <rect x={62} y={GROUND_Y} width={410} height={54} rx={8} fill="#1A1A1A" stroke="#444444" strokeWidth={4} />
      <rect x={608} y={GROUND_Y} width={410} height={54} rx={8} fill="#1A1A1A" stroke="#444444" strokeWidth={4} />
      <line x1={86} y1={GROUND_Y + 10} x2={448} y2={GROUND_Y + 10} stroke="#5F5C56" strokeWidth={4} strokeLinecap="round" />
      <line x1={632} y1={GROUND_Y + 10} x2={994} y2={GROUND_Y + 10} stroke="#5F5C56" strokeWidth={4} strokeLinecap="round" />

      {/* Glow of growth on the right */}
      <circle cx={880} cy={1120} r={250} fill="url(#growthGlow)" opacity={0.35 + 0.65 * plantGrow} />

      {/* Comfort zone box + armchair */}
      <g opacity={boxDim}>
        <rect x={96} y={872} width={356} height={488} rx={44} fill="url(#comfortBox)" stroke="#444444" strokeWidth={5} strokeDasharray="14 12" />
        <rect x={128} y={898} width={292} height={64} rx={18} fill="#171717" stroke="#3B3B3B" strokeWidth={3} />
        <path d="M 148 934 H 400" stroke="#343434" strokeWidth={4} strokeLinecap="round" />
        {/* Armchair back */}
        <rect x={150} y={1044} width={236} height={196} rx={52} fill="#232323" stroke="#4B4B4B" strokeWidth={5} />
        <rect x={176} y={1070} width={184} height={138} rx={34} fill="#2B2B2B" />
        {/* Armrests */}
        <rect x={126} y={1188} width={64} height={132} rx={28} fill="url(#comfortSeat)" stroke="#4B4B4B" strokeWidth={4} />
        <rect x={356} y={1188} width={64} height={132} rx={28} fill="url(#comfortSeat)" stroke="#4B4B4B" strokeWidth={4} />
        {/* Seat */}
        <rect x={150} y={1268} width={224} height={64} rx={24} fill="url(#comfortSeat)" stroke="#4B4B4B" strokeWidth={4} />
        {/* Small pillow */}
        <rect x={178} y={1120} width={62} height={56} rx={16} fill="#383838" stroke="#5A5A5A" strokeWidth={3} transform="rotate(-8 209 1148)" />
      </g>

      {/* Labels */}
      <PillLabel x={274} y={814} text={comfortLabel} color="#E7E1D6" fill="#111111" border="#444444" align="center" maxWidth={356} maxSize={32} opacity={1 - 0.25 * jumpT} />
      <PillLabel x={540} y={716} text={riskLabel} color="#FF7A6F" fill="#1B0D0B" border={COLORS.red} align="center" maxWidth={348} maxSize={34} />
      <PillLabel
        x={892}
        y={888}
        text={plantLabel}
        color={accent}
        fill="#101008"
        border="#4B431D"
        align="center"
        maxWidth={264}
        maxSize={30}
        opacity={0.35 + 0.65 * plantGrow}
      />

      {/* Dashed flight / growth arc across the gap */}
      <path
        d="M 312 1030 Q 508 660 748 1030"
        fill="none"
        stroke={accent}
        strokeWidth={7}
        strokeLinecap="round"
        strokeDasharray="4 22"
        opacity={arcOpacity}
      />
      <path
        d="M 336 1116 Q 510 790 700 1060"
        fill="none"
        stroke="#FFFFFF"
        strokeWidth={3}
        strokeLinecap="round"
        strokeDasharray="2 18"
        opacity={arcOpacity * 0.35}
      />

      {/* Plant on the growth side */}
      <g>
        <path d="M 858 1288 H 926 L 914 1354 H 870 Z" fill="#272727" stroke={accent} strokeWidth={4} />
        <rect x={848} y={1276} width={88} height={22} rx={8} fill="#333333" stroke={accent} strokeWidth={4} />
        <g transform={`translate(892 1278) scale(${0.16 + 0.84 * plantGrow}) translate(-892 -1278)`}>
          <path d="M 892 1278 C 884 1210 900 1130 890 1048" fill="none" stroke="#5FA466" strokeWidth={10} strokeLinecap="round" />
          <ellipse cx={850} cy={1178} rx={48} ry={22} fill="#3F8750" transform="rotate(-26 850 1178)" />
          <ellipse cx={934} cy={1130} rx={48} ry={22} fill="#3F8750" transform="rotate(28 934 1130)" />
          <ellipse cx={852} cy={1092} rx={42} ry={19} fill="#4A9659" transform="rotate(-24 852 1092)" />
          {/* Flower */}
          {Array.from({length: 6}, (_, index) => {
            const angle = (index / 6) * Math.PI * 2 + time * 0.35;
            return (
              <ellipse
                key={index}
                cx={890 + Math.cos(angle) * 34}
                cy={1022 + Math.sin(angle) * 34}
                rx={24}
                ry={15}
                fill={accent}
                transform={`rotate(${(angle * 180) / Math.PI} ${890 + Math.cos(angle) * 34} ${1022 + Math.sin(angle) * 34})`}
              />
            );
          })}
          <circle cx={890} cy={1022} r={25} fill="#FFF2A8" />
          <circle cx={890} cy={1022} r={12} fill="#D9A516" />
        </g>
      </g>

      {/* Traveler */}
      <ellipse cx={figX} cy={GROUND_Y + 4} rx={64 + 22 * jumpT} ry={11} fill="#000000" opacity={sitting ? 0.5 : 0.2 + 0.3 * jumpT} />
      <StickFigure
        x={figX}
        y={figY}
        scale={0.92}
        pose={figPose}
        phase={time * 2.4}
        color={COLORS.ink}
        bulk={1.02 + 0.06 * plantGrow}
        headband={landed}
        expression={landed ? "happy" : sitting ? "flat" : "strain"}
        rotation={jumping ? -10 + 20 * jumpT : 0}
      />

      <Sparkles
        x={892}
        y={1020}
        count={8}
        radiusX={145}
        radiusY={150}
        frame={frame}
        fps={fps}
        color={accent}
        size={14}
        opacity={smoothRange(progress, 0.72, 0.92)}
        seed={57}
      />

      {/* Landing impact ring */}
      {landed ? (
        <g opacity={1 - smoothRange(progress, 0.7, 0.86)}>
          <ellipse cx={742} cy={GROUND_Y} rx={90 + 60 * smoothRange(progress, 0.7, 0.86)} ry={16} fill="none" stroke={accent} strokeWidth={5} />
        </g>
      ) : null}
    </g>
  );
};

// ---------------------------------------------------------------------------
// 8. Compound effect: tiny daily reps, massive exponential results
// ---------------------------------------------------------------------------

export const CompoundScene: React.FC<SceneRenderProps> = ({scene, frame, fps, progress, time, accent}) => {
  const bars = 24;
  const left = 188;
  const plotW = 756;
  const baseY = 1336;
  const maxH = 548;
  const curveLabel = scene.curve_label ?? "1% BETTER DAILY";
  const resultLabel = scene.result_label ?? "37x";
  const curveReveal = smoothRange(progress, 0.05, 0.88);
  const resultPop = easeOutCubic(clamp((progress - 0.68) / 0.2));
  const expK = 4.35;
  const frac = (t: number): number => (Math.exp(expK * t) - 1) / (Math.exp(expK) - 1);

  const points = Array.from({length: bars}, (_, index) => {
    const t = index / (bars - 1);
    return {
      x: left + (index + 0.5) * (plotW / bars),
      y: baseY - 22 - maxH * frac(t),
    };
  });
  const curveD = points.map((point, index) => `${index === 0 ? "M" : "L"} ${point.x.toFixed(1)} ${point.y.toFixed(1)}`).join(" ");
  const last = points[points.length - 1];
  const first = points[0];
  const barWidth = plotW / bars - 7;

  // Deterministic pseudo-random jitter for the "1%" lifting block.
  const liftBob = Math.abs(Math.sin(time * 4.2)) * 8;

  return (
    <g>
      <defs>
        <linearGradient id="compoundArea" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={accent} stopOpacity="0.24" />
          <stop offset="100%" stopColor={accent} stopOpacity="0" />
        </linearGradient>
        <linearGradient id="finalBar" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={accent} />
          <stop offset="100%" stopColor="#7A5D0B" />
        </linearGradient>
        <radialGradient id="resultGlow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor={accent} stopOpacity="0.28" />
          <stop offset="100%" stopColor={accent} stopOpacity="0" />
        </radialGradient>
      </defs>

      <PillLabel x={64} y={432} text={curveLabel} color={accent} fill="#111008" border="#4A411C" maxWidth={560} maxSize={32} />

      {/* Grid lines */}
      {[0.25, 0.5, 0.75, 1].map((ratio) => {
        const gy = baseY - 22 - maxH * ratio;
        return (
          <g key={ratio}>
            <line x1={left} y1={gy} x2={left + plotW} y2={gy} stroke="#242424" strokeWidth={2.5} strokeDasharray="4 14" />
            <text x={left - 20} y={gy + 8} textAnchor="end" fontFamily={FONT_MONO} fontWeight={600} fontSize={20} fill="#5E5B55">
              {ratio === 1 ? "37x" : ratio === 0.5 ? "8x" : ratio === 0.75 ? "16x" : "2x"}
            </text>
          </g>
        );
      })}

      {/* Chart axes */}
      <line x1={left} y1={baseY - maxH - 36} x2={left} y2={baseY} stroke="#6A665F" strokeWidth={5} strokeLinecap="round" />
      <line x1={left} y1={baseY} x2={left + plotW + 26} y2={baseY} stroke="#6A665F" strokeWidth={5} strokeLinecap="round" />
      <path d={`M ${left + plotW + 10} ${baseY - 12} L ${left + plotW + 30} ${baseY} L ${left + plotW + 10} ${baseY + 12}`} fill="none" stroke="#6A665F" strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" />

      {/* Area under the curve */}
      <path
        d={`${curveD} L ${last.x.toFixed(1)} ${baseY} L ${first.x.toFixed(1)} ${baseY} Z`}
        fill="url(#compoundArea)"
        opacity={curveReveal}
      />

      {/* Bars: tiny early, huge later */}
      {points.map((point, index) => {
        const t = index / (bars - 1);
        const revealAt = t * 0.72;
        const local = easeOutCubic(clamp((progress - revealAt) / 0.16));
        const fullH = baseY - point.y;
        const h = fullH * local;
        const x = left + index * (plotW / bars) + 3.5;
        const isLate = index >= bars - 4;
        const barFill = index === bars - 1 ? "url(#finalBar)" : isLate ? accent : index > bars - 9 ? "#8B7C48" : "#49453C";
        return (
          <g key={index} opacity={0.4 + 0.6 * local}>
            {index === bars - 1 && local > 0.3 ? (
              <rect x={x - 8} y={baseY - h - 5} width={barWidth + 16} height={h + 8} rx={8} fill={accent} opacity={0.16} />
            ) : null}
            <rect x={x} y={baseY - h} width={barWidth} height={Math.max(2, h)} rx={Math.min(8, barWidth / 2)} fill={barFill} />
          </g>
        );
      })}

      {/* Exponential curve */}
      <path d={curveD} fill="none" stroke={accent} strokeWidth={15} strokeLinecap="round" strokeLinejoin="round" opacity={0.16} />
      <path
        d={curveD}
        fill="none"
        stroke={accent}
        strokeWidth={8}
        strokeLinecap="round"
        strokeLinejoin="round"
        pathLength={1}
        strokeDasharray={1}
        strokeDashoffset={1 - curveReveal}
      />
      <circle cx={last.x} cy={last.y} r={12 + Math.sin(time * 5) * 3} fill={accent} opacity={clamp((curveReveal - 0.85) / 0.15)} />

      {/* Result burst */}
      <g
        opacity={clamp(resultPop)}
        transform={`translate(822 610) scale(${0.7 + 0.3 * resultPop}) translate(-822 -610)`}
      >
        <circle cx={822} cy={610} r={160} fill="url(#resultGlow)" />
        <circle cx={822} cy={610} r={124} fill="#111008" stroke={accent} strokeWidth={6} />
        <circle cx={822} cy={610} r={104} fill="none" stroke={accent} strokeWidth={2.5} strokeDasharray="6 12" opacity={0.55} />
        <text
          x={822}
          y={624}
          textAnchor="middle"
          fontFamily={FONT_DISPLAY}
          fontWeight={900}
          fontSize={fitFont(resultLabel, 196, 112, 54, 0.58)}
          letterSpacing={-2}
          fill={accent}
        >
          {resultLabel.toUpperCase()}
        </text>
        <text x={822} y={672} textAnchor="middle" fontFamily={FONT_DISPLAY} fontWeight={800} fontSize={21} letterSpacing={3} fill="#CEC7B5">
          RESULT
        </text>
      </g>

      {/* Tiny daily habit builder holding a 1% block */}
      <g transform={`translate(0 ${-liftBob * 0.35})`}>
        <StickFigure
          x={100}
          y={1372}
          scale={0.6}
          pose="lift"
          phase={time * 2.2}
          color="#D8D2C7"
          expression="strain"
        />
        <g transform={`translate(100 ${1118 - liftBob})`}>
          <rect x={-32} y={-24} width={64} height={46} rx={8} fill={accent} />
          <text x={0} y={7} textAnchor="middle" fontFamily={FONT_DISPLAY} fontWeight={900} fontSize={24} fill="#171204">
            1%
          </text>
        </g>
      </g>

      {/* Axis captions */}
      <text x={left + 6} y={1380} fontFamily={FONT_MONO} fontWeight={600} fontSize={21} fill="#7A766E">
        DAY 1
      </text>
      <text x={left + plotW} y={1380} textAnchor="end" fontFamily={FONT_MONO} fontWeight={600} fontSize={21} fill="#7A766E">
        DAY 365
      </text>

      <Sparkles
        x={last.x}
        y={last.y - 20}
        count={9}
        radiusX={140}
        radiusY={160}
        frame={frame}
        fps={fps}
        color={accent}
        size={15}
        opacity={smoothRange(progress, 0.76, 0.94)}
        seed={27}
      />
    </g>
  );
};

// ---------------------------------------------------------------------------
// 9. Mindset: swap the sentence, swap the posture
// ---------------------------------------------------------------------------

export const MindsetScene: React.FC<SceneRenderProps> = ({scene, frame, fps, progress, time, accent}) => {
  const leftIn = easeOutCubic(clamp(progress / 0.16));
  const arrowIn = easeOutCubic(clamp((progress - 0.16) / 0.2));
  const rightIn = easeOutCubic(clamp((progress - 0.34) / 0.24));
  const flex = progress > 0.62;
  const beforeText = scene.before_text ?? "I CAN'T DO IT";
  const afterText = scene.after_text ?? "I CAN DO IT";
  const beforeBlock = fitBlock(beforeText, 366, 3, 46, 24, 1.12);
  const afterBlock = fitBlock(afterText, 366, 3, 46, 24, 1.12);
  const lineHeight = 1.13;
  const beforeTop = 704 - ((beforeBlock.lines.length - 1) * beforeBlock.fontSize * lineHeight) / 2;
  const afterTop = 704 - ((afterBlock.lines.length - 1) * afterBlock.fontSize * lineHeight) / 2;

  return (
    <g>
      <defs>
        <linearGradient id="mindLeftBubble" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#191919" />
          <stop offset="100%" stopColor="#0E0E0E" />
        </linearGradient>
        <linearGradient id="mindRightBubble" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#1B180B" />
          <stop offset="100%" stopColor="#0F0D07" />
        </linearGradient>
      </defs>

      <GroundLine y={GROUND_Y} color="#55534D" />
      <line x1={540} y1={930} x2={540} y2={1290} stroke="#242424" strokeWidth={3} strokeDasharray="5 16" opacity={0.8} />

      {/* Left bubble: the old sentence */}
      <g opacity={leftIn} transform={`translate(0 ${(1 - leftIn) * 18})`}>
        <rect x={56} y={558} width={448} height={300} rx={38} fill="url(#mindLeftBubble)" stroke="#484848" strokeWidth={5} />
        <path d="M 208 856 L 258 856 L 224 916 Z" fill="#121212" stroke="#484848" strokeWidth={5} strokeLinejoin="round" />
        <line x1={208} y1={856} x2={262} y2={858} stroke="#151515" strokeWidth={8} />
        {/* Red X icon */}
        <circle cx={280} cy={558} r={32} fill="#1C0D0B" stroke={COLORS.red} strokeWidth={5} />
        <path d="M 268 546 L 292 570 M 292 546 L 268 570" stroke="#FF6A5E" strokeWidth={7} strokeLinecap="round" />
        {beforeBlock.lines.map((line, index) => (
          <text
            key={index}
            x={280}
            y={beforeTop + index * beforeBlock.fontSize * lineHeight}
            textAnchor="middle"
            fontFamily={FONT_DISPLAY}
            fontWeight={800}
            fontSize={beforeBlock.fontSize}
            fill="#D4CEC2"
            letterSpacing={0.4}
          >
            {line.toUpperCase()}
          </text>
        ))}
      </g>

      {/* Old-self figure under the dark cloud */}
      <ellipse cx={222} cy={GROUND_Y + 2} rx={94} ry={14} fill="#000000" opacity={0.5} />
      <g opacity={0.45 + 0.55 * leftIn}>
        {/* Rain cloud */}
        <g opacity={0.75}>
          <path
            d="M 154 1020 C 128 1020 122 984 150 978 C 152 948 194 940 212 964 C 234 940 280 954 274 986 C 302 990 300 1022 272 1020 Z"
            fill="#202020"
            stroke="#4B4B4B"
            strokeWidth={4}
            strokeLinejoin="round"
          />
          {[0, 1, 2].map((index) => {
            const drop = (time * 0.9 + index * 0.33) % 1;
            return <line key={index} x1={172 + index * 36} y1={1028 + drop * 44} x2={166 + index * 36} y2={1046 + drop * 44} stroke="#6C8EBB" strokeWidth={5} strokeLinecap="round" opacity={(1 - drop) * 0.7} />;
          })}
        </g>
        <StickFigure x={224} y={GROUND_Y - 8} scale={0.94} pose="slump" phase={time * 1.3} color="#A8A297" />
      </g>

      {/* Transformation arrow between the bubbles */}
      <g opacity={arrowIn} transform={`translate(${(1 - arrowIn) * -22} 0)`}>
        <circle cx={538} cy={706} r={44} fill="#12120C" stroke={accent} strokeWidth={4} />
        <path d="M 516 706 H 558 M 542 688 L 560 706 L 542 724" fill="none" stroke={accent} strokeWidth={8} strokeLinecap="round" strokeLinejoin="round" />
      </g>

      {/* Right bubble: the new sentence */}
      <g
        opacity={clamp(rightIn)}
        transform={`translate(576 0) scale(${0.82 + 0.18 * rightIn}) translate(-576 0) translate(0 ${(1 - rightIn) * 20})`}
      >
        <rect x={576} y={558} width={448} height={300} rx={38} fill="url(#mindRightBubble)" stroke={accent} strokeWidth={6} />
        <rect x={588} y={570} width={424} height={276} rx={30} fill="none" stroke={accent} strokeWidth={2} opacity={0.3} />
        <path d="M 822 856 L 872 856 L 858 916 Z" fill="#131107" stroke={accent} strokeWidth={5} strokeLinejoin="round" />
        <line x1={820} y1={856} x2={874} y2={858} stroke="#171408" strokeWidth={8} />
        {/* Green check icon */}
        <circle cx={800} cy={558} r={32} fill="#0E160C" stroke={COLORS.green} strokeWidth={5} />
        <path d="M 786 558 L 797 570 L 816 546" fill="none" stroke={COLORS.green} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" />
        {afterBlock.lines.map((line, index) => (
          <text
            key={index}
            x={800}
            y={afterTop + index * afterBlock.fontSize * lineHeight}
            textAnchor="middle"
            fontFamily={FONT_DISPLAY}
            fontWeight={900}
            fontSize={afterBlock.fontSize}
            fill={accent}
            letterSpacing={0.4}
          >
            {line.toUpperCase()}
          </text>
        ))}
      </g>

      {/* New-self figure: stands tall, then flexes */}
      <g opacity={clamp(rightIn)}>
        <ellipse cx={842} cy={GROUND_Y + 2} rx={112} ry={16} fill={accent} opacity={0.12} />
        <circle cx={842} cy={1100} r={196} fill={accent} opacity={0.035 + 0.05 * rightIn} />
        <StickFigure
          x={842}
          y={GROUND_Y - 8}
          scale={0.94 + 0.05 * rightIn}
          pose={flex ? "flex" : "stand"}
          phase={time * 1.9}
          color={COLORS.ink}
          bulk={1.04 + 0.12 * rightIn}
          headband={flex}
          expression={flex ? "happy" : "smile"}
        />
      </g>

      {/* Small floating sparks around the new self */}
      <Sparkles
        x={842}
        y={1090}
        count={7}
        radiusX={160}
        radiusY={200}
        frame={frame}
        fps={fps}
        color={accent}
        size={14}
        opacity={smoothRange(progress, 0.62, 0.86)}
        seed={45}
      />

      {/* Bottom reminder strip */}
      <g opacity={smoothRange(progress, 0.5, 0.74)}>
        <line x1={110} y1={1410} x2={470} y2={1410} stroke="#3A3A3A" strokeWidth={3} strokeDasharray="4 14" />
        <line x1={610} y1={1410} x2={970} y2={1410} stroke={accent} strokeWidth={4} strokeDasharray="4 14" opacity={0.6} />
      </g>
    </g>
  );
};
