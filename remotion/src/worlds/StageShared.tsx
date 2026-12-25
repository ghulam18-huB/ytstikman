import React from "react";
import {COLORS, FONT_DISPLAY, clamp, easeOutCubic} from "../theme";
import type {
  AttemptColor,
  AttemptSpec,
  SceneTimeline,
  SceneWithFrames,
  SkyMood,
  TimedAttempt,
} from "../types";

export const GROUND_Y = 1480;
export const MOON_WORLD_X = 315;
export const MOON_WORLD_Y = 190;

export const SKY_PALETTES: Record<
  SkyMood,
  {
    top: string;
    mid: string;
    horizon: string;
    floorTop: string;
    floorBottom: string;
    cityBack: string;
    cityFront: string;
  }
> = {
  midnight: {
    top: "#05070D",
    mid: "#0B111E",
    horizon: "#131B2D",
    floorTop: "#131823",
    floorBottom: "#040508",
    cityBack: "#0C1220",
    cityFront: "#121A2C",
  },
  deep_navy: {
    top: "#040812",
    mid: "#0A1428",
    horizon: "#13223D",
    floorTop: "#121B2D",
    floorBottom: "#03050A",
    cityBack: "#0B1424",
    cityFront: "#101E34",
  },
  twilight: {
    top: "#080712",
    mid: "#121026",
    horizon: "#1E1938",
    floorTop: "#171428",
    floorBottom: "#05040A",
    cityBack: "#100E22",
    cityFront: "#181530",
  },
  obsidian: {
    top: "#040507",
    mid: "#0B0D12",
    horizon: "#161922",
    floorTop: "#14161D",
    floorBottom: "#040406",
    cityBack: "#0C0E14",
    cityFront: "#12151E",
  },
};

export const PROP_PALETTES: Record<
  AttemptColor,
  {body: string; shade: string; nose: string; fin: string; badgeText: string}
> = {
  red: {
    body: "#E64336",
    shade: "#BA2E23",
    nose: "#F2EFE9",
    fin: "#C82D22",
    badgeText: "#FFFFFF",
  },
  orange: {
    body: "#EE7A30",
    shade: "#C45B1A",
    nose: "#F4F1EA",
    fin: "#D94432",
    badgeText: "#FFFFFF",
  },
  green: {
    body: "#3A7248",
    shade: "#265031",
    nose: "#C93D30",
    fin: "#E0523D",
    badgeText: "#FFFFFF",
  },
  blue: {
    body: "#285896",
    shade: "#1C4070",
    nose: "#E47028",
    fin: "#E88435",
    badgeText: "#FFFFFF",
  },
  white: {
    body: "#EEF1F6",
    shade: "#C8CFD9",
    nose: "#E33B2E",
    fin: "#E33B2E",
    badgeText: "#161B26",
  },
};

export const makeRandom = (seed: number): (() => number) => {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
};

const attemptWeight = (attempt: AttemptSpec): number => {
  if (attempt.outcome === "breakthrough") return 2.4;
  if (attempt.outcome === "eject_parachute") return 1.65;
  if (attempt.outcome === "blast_back") return 1.35;
  if (attempt.outcome === "crash_mid") return attempt.ride ? 1.4 : 1.1;
  if (attempt.outcome === "near_miss") return 1.15;
  return 1.0;
};

export const resolveTimeline = (scene: SceneWithFrames): SceneTimeline => {
  if (scene.timeline && scene.timeline.attempts.length === scene.attempts.length) {
    return scene.timeline;
  }
  const attempts = scene.attempts;
  const totalFrames = Math.max(30, scene.frames);
  const weights = attempts.map(attemptWeight);
  const totalWeight = weights.reduce((acc, v) => acc + v, 0);
  const countdownLabels = scene.countdown_labels ?? ["T-03", "T-02", "T-01", "GO!"];

  const timed: TimedAttempt[] = [];
  const countdownFrames: number[] = [];
  let cursor = 0;
  let accumulated = 0;

  for (let i = 0; i < attempts.length; i += 1) {
    accumulated += weights[i];
    const isFinal = i === attempts.length - 1;
    let endFrame = isFinal
      ? totalFrames
      : Math.min(totalFrames - (attempts.length - 1 - i), Math.round((totalFrames * accumulated) / totalWeight));
    endFrame = Math.max(cursor + 12, endFrame);
    const span = endFrame - cursor;
    const outcome = attempts[i].outcome;

    const buildEndFrame = cursor + Math.max(2, Math.round(span * (isFinal ? 0.24 : 0.16)));
    const launchFrame = cursor + Math.max(buildEndFrame - cursor + 2, Math.round(span * (isFinal ? 0.48 : 0.25)));
    const eventFrame = isFinal
      ? cursor + Math.round(span * 0.84)
      : outcome === "eject_parachute"
        ? cursor + Math.round(span * 0.54)
        : outcome === "blast_back"
          ? cursor + Math.round(span * 0.62)
          : cursor + Math.round(span * 0.58);
    const recoverFrame = isFinal ? endFrame - 2 : cursor + Math.round(span * 0.86);

    timed.push({
      ...attempts[i],
      index: i,
      startFrame: cursor,
      buildEndFrame,
      launchFrame,
      eventFrame,
      recoverFrame,
      endFrame,
    });

    if (isFinal) {
      const cdCount = countdownLabels.length;
      const cdWindow = Math.max(cdCount, launchFrame - buildEndFrame);
      for (let c = 0; c < cdCount; c += 1) {
        countdownFrames.push(buildEndFrame + Math.round((c / cdCount) * cdWindow));
      }
    }
    cursor = endFrame;
  }

  return {attempts: timed, countdownFrames};
};

export const findActiveAttempt = (
  timeline: SceneTimeline,
  frame: number,
): {attempt: TimedAttempt; index: number} => {
  for (let i = 0; i < timeline.attempts.length; i += 1) {
    const item = timeline.attempts[i];
    if (frame < item.endFrame || i === timeline.attempts.length - 1) {
      return {attempt: item, index: i};
    }
  }
  const last = timeline.attempts[timeline.attempts.length - 1];
  return {attempt: last, index: timeline.attempts.length - 1};
};

export const SharedStageDefs: React.FC<{skyMood: SkyMood; accent: string}> = ({skyMood, accent}) => {
  const palette = SKY_PALETTES[skyMood];
  return (
    <defs>
      <linearGradient id="stageSkyGrad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor={palette.top} />
        <stop offset="56%" stopColor={palette.mid} />
        <stop offset="100%" stopColor={palette.horizon} />
      </linearGradient>
      <linearGradient id="stageFloorGrad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor={palette.floorTop} />
        <stop offset="45%" stopColor="#090C14" />
        <stop offset="100%" stopColor={palette.floorBottom} />
      </linearGradient>
      <linearGradient id="floorFadeOverlay" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor="#06080E" stopOpacity="0.18" />
        <stop offset="45%" stopColor="#05070C" stopOpacity="0.62" />
        <stop offset="100%" stopColor="#030407" stopOpacity="0.96" />
      </linearGradient>
      <radialGradient id="moonHaloGrad" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stopColor="#E6EDF8" stopOpacity="0.28" />
        <stop offset="45%" stopColor="#C4D4EE" stopOpacity="0.1" />
        <stop offset="100%" stopColor="#9AB4DF" stopOpacity="0" />
      </radialGradient>
      <radialGradient id="spotlightGlow" cx="50%" cy="100%" r="75%">
        <stop offset="0%" stopColor="#E4EEFF" stopOpacity="0.16" />
        <stop offset="100%" stopColor="#E4EEFF" stopOpacity="0" />
      </radialGradient>
      <radialGradient id="blastGlow" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stopColor="#FFAE42" stopOpacity="0.85" />
        <stop offset="55%" stopColor="#FF5722" stopOpacity="0.38" />
        <stop offset="100%" stopColor="#FF5722" stopOpacity="0" />
      </radialGradient>
      <radialGradient id="accentHalo" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stopColor={accent} stopOpacity="0.26" />
        <stop offset="100%" stopColor={accent} stopOpacity="0" />
      </radialGradient>
      <clipPath id="floorReflectClip">
        <rect x={-300} y={GROUND_Y} width={1680} height={1100} />
      </clipPath>
    </defs>
  );
};

export const AtmosphericBackdrop: React.FC<{
  skyMood: SkyMood;
  time: number;
  moonX?: number;
  moonY?: number;
  targetLabel?: string;
  moonFlash?: number;
  showCity?: boolean;
  showTowers?: boolean;
}> = ({
  skyMood,
  time,
  moonX = MOON_WORLD_X,
  moonY = MOON_WORLD_Y,
  targetLabel,
  moonFlash = 0,
  showCity = true,
  showTowers = true,
}) => {
  const palette = SKY_PALETTES[skyMood];
  const rand = makeRandom(9012);
  const stars = Array.from({length: 92}, (_, idx) => ({
    x: -120 + rand() * 1320,
    y: -1550 + rand() * 2720,
    r: 1.1 + rand() * 2.2,
    phase: rand() * Math.PI * 2,
    speed: 1.2 + rand() * 2.2,
    idx,
  }));

  const buildings = Array.from({length: 26}, (_, idx) => {
    const bw = 34 + (idx % 4) * 18;
    const bh = 86 + ((idx * 47) % 160);
    const bx = -40 + idx * 44;
    return {bx, bw, bh, idx};
  });

  return (
    <g>
      <rect x={-400} y={-2200} width={1880} height={3700} fill="url(#stageSkyGrad)" />

      {stars.map((star) => (
        <circle
          key={star.idx}
          cx={star.x}
          cy={star.y}
          r={star.r}
          fill="#E8EEF8"
          opacity={0.22 + 0.55 * (0.5 + 0.5 * Math.sin(time * star.speed + star.phase))}
        />
      ))}

      {/* Spotlight beams rising from skyline */}
      <g opacity={0.48}>
        <polygon points="150,1420 20,180 280,180" fill="url(#spotlightGlow)" />
        <polygon points="890,1420 770,150 1030,150" fill="url(#spotlightGlow)" />
        <polygon points="540,1420 430,360 650,360" fill="url(#spotlightGlow)" opacity={0.55} />
      </g>

      {/* Glowing Moon */}
      <g transform={`translate(${moonX} ${moonY})`}>
        <circle cx={0} cy={0} r={148 + moonFlash * 85} fill="url(#moonHaloGrad)" opacity={0.9 + moonFlash * 0.6} />
        <circle cx={0} cy={0} r={54} fill="#E4E9F2" />
        <circle cx={-16} cy={-14} r={10} fill="#CBD3E2" opacity={0.85} />
        <circle cx={19} cy={10} r={13} fill="#C5CEE0" opacity={0.75} />
        <circle cx={-8} cy={22} r={7} fill="#CED6E5" opacity={0.8} />
        <circle cx={14} cy={-22} r={6} fill="#D1D8E6" opacity={0.7} />
        {moonFlash > 0.01 ? (
          <circle cx={0} cy={0} r={62 + moonFlash * 54} fill="none" stroke="#FFF2B2" strokeWidth={5} opacity={moonFlash} />
        ) : null}
        {targetLabel ? (
          <text
            x={0}
            y={82}
            textAnchor="middle"
            fontFamily={FONT_DISPLAY}
            fontWeight={800}
            fontSize={22}
            letterSpacing={2}
            fill="#DCE4F2"
            opacity={0.86}
          >
            {targetLabel.toUpperCase()}
          </text>
        ) : null}
      </g>

      {/* Background city skyline + distant towers */}
      {showCity ? (
        <g>
          {buildings.map((b) => (
            <g key={b.idx}>
              <rect
                x={b.bx}
                y={GROUND_Y - b.bh}
                width={b.bw}
                height={b.bh}
                fill={b.idx % 2 === 0 ? palette.cityBack : palette.cityFront}
              />
              {Array.from({length: 4}, (_, row) =>
                Array.from({length: 3}, (__, col) => {
                  const lit = ((b.idx * 7 + row * 5 + col * 3) % 5) !== 0;
                  if (!lit) return null;
                  return (
                    <rect
                      key={`${row}-${col}`}
                      x={b.bx + 7 + col * 12}
                      y={GROUND_Y - b.bh + 14 + row * 18}
                      width={5}
                      height={7}
                      rx={1}
                      fill={(b.idx + row) % 3 === 0 ? "#F5DA82" : "#B8C7E0"}
                      opacity={0.28}
                    />
                  );
                }),
              )}
            </g>
          ))}
        </g>
      ) : null}

      {showTowers ? (
        <g opacity={0.82}>
          {[185, 895].map((tx, idx) => (
            <g key={tx}>
              <line x1={tx - 24} y1={GROUND_Y} x2={tx - 6} y2={620} stroke="#283146" strokeWidth={5} />
              <line x1={tx + 24} y1={GROUND_Y} x2={tx + 6} y2={620} stroke="#283146" strokeWidth={5} />
              {Array.from({length: 12}, (_, rung) => {
                const ry = 660 + rung * 68;
                const hw = 7 + (rung / 12) * 16;
                return (
                  <g key={rung}>
                    <line x1={tx - hw} y1={ry} x2={tx + hw} y2={ry} stroke="#252E42" strokeWidth={3} />
                    <line x1={tx - hw} y1={ry} x2={tx + hw} y2={ry + 62} stroke="#1F2739" strokeWidth={2.5} />
                  </g>
                );
              })}
              <rect x={tx - 28} y={606} width={56} height={14} rx={4} fill="#2A3348" />
              {[-18, -6, 6, 18].map((bx, bIdx) => (
                <circle
                  key={bIdx}
                  cx={tx + bx}
                  cy={613}
                  r={3.5}
                  fill="#FFFFFF"
                  opacity={0.55 + 0.45 * Math.sin(time * 3 + idx + bIdx)}
                />
              ))}
            </g>
          ))}
        </g>
      ) : null}
    </g>
  );
};

export const HazardPad: React.FC<{x: number; y?: number; width: number; height?: number}> = ({
  x,
  y = GROUND_Y - 18,
  width,
  height = 18,
}) => {
  const stripeCount = Math.max(4, Math.floor(width / 26));
  const stripeW = width / stripeCount;
  return (
    <g>
      <rect x={x} y={y} width={width} height={height} rx={3} fill="#14161D" stroke="#2D3240" strokeWidth={2} />
      {Array.from({length: stripeCount}, (_, i) => {
        if (i % 2 !== 0) return null;
        const sx = x + i * stripeW;
        return (
          <polygon
            key={i}
            points={`${sx + 4},${y + 2} ${sx + stripeW},${y + 2} ${Math.min(x + width - 2, sx + stripeW - 6)},${y + height - 2} ${Math.max(x + 2, sx - 2)},${y + height - 2}`}
            fill={COLORS.yellow}
          />
        );
      })}
    </g>
  );
};

export const ReflectiveFloor: React.FC<{reflection: React.ReactNode}> = ({reflection}) => (
  <g>
    <rect x={-400} y={GROUND_Y} width={1880} height={1000} fill="url(#stageFloorGrad)" />
    <g clipPath="url(#floorReflectClip)">
      <g transform={`translate(0 ${(GROUND_Y * 1.88).toFixed(1)}) scale(1 -0.88)`} opacity={0.28}>
        {reflection}
      </g>
      <rect x={-400} y={GROUND_Y} width={1880} height={700} fill="url(#floorFadeOverlay)" />
    </g>
    <line x1={-400} y1={GROUND_Y} x2={1480} y2={GROUND_Y} stroke="#5B6478" strokeWidth={3} opacity={0.65} />
  </g>
);

export const FloatingActorLabel: React.FC<{
  x: number;
  y: number;
  text: string;
  accent?: string;
  highlight?: boolean;
}> = ({x, y, text, accent = COLORS.yellow, highlight = false}) => {
  if (y > 1960) {
    return null;
  }
  const clean = text.trim().toUpperCase();
  const fontSize = clean.length > 14 ? 22 : 25;
  const boxW = Math.min(340, Math.max(150, clean.length * fontSize * 0.68 + 38));
  const boxH = 44;
  const safeX = clamp(x, boxW / 2 + 24, 1080 - boxW / 2 - 24);
  const safeY = Math.max(70, y);

  return (
    <g transform={`translate(${safeX.toFixed(1)} ${safeY.toFixed(1)})`}>
      <rect
        x={-boxW / 2}
        y={-boxH / 2}
        width={boxW}
        height={boxH}
        rx={12}
        fill="rgba(9, 13, 22, 0.78)"
        stroke={highlight ? accent : "rgba(235, 242, 255, 0.34)"}
        strokeWidth={highlight ? 2.6 : 2}
      />
      <text
        x={0}
        y={8}
        textAnchor="middle"
        fontFamily={FONT_DISPLAY}
        fontWeight={800}
        fontSize={fontSize}
        letterSpacing={1.4}
        fill={highlight ? accent : "#F2F5FA"}
      >
        {clean}
      </text>
    </g>
  );
};

export const SmokeCloud: React.FC<{
  x: number;
  y: number;
  progress: number;
  tint?: string;
  spread?: number;
}> = ({x, y, progress, tint = "#D98A45", spread = 1}) => {
  if (progress <= 0 || progress >= 1) return null;
  const alpha = Math.sin(Math.PI * clamp(progress)) * 0.72;
  const puffs = [
    {dx: -86, dy: -20, r: 48},
    {dx: -36, dy: -46, r: 62},
    {dx: 24, dy: -38, r: 58},
    {dx: 82, dy: -16, r: 46},
    {dx: 0, dy: -14, r: 52},
  ];
  return (
    <g opacity={alpha} transform={`translate(${x} ${y}) scale(${(0.55 + progress * 0.95) * spread})`}>
      {puffs.map((p, idx) => (
        <circle
          key={idx}
          cx={p.dx * (0.7 + progress * 0.6)}
          cy={p.dy - progress * 28}
          r={p.r}
          fill={tint}
          opacity={0.78 - idx * 0.08}
        />
      ))}
    </g>
  );
};

export const ExplosionBurst: React.FC<{
  x: number;
  y: number;
  progress: number;
  scale?: number;
}> = ({x, y, progress, scale = 1}) => {
  if (progress <= 0 || progress >= 1) return null;
  const p = clamp(progress);
  const fade = 1 - easeOutCubic(p);
  const rand = makeRandom(4421);
  const sparks = Array.from({length: 14}, (_, i) => {
    const angle = -Math.PI * (0.1 + rand() * 0.8);
    const speed = (90 + rand() * 170) * scale;
    return {
      sx: Math.cos(angle) * speed * p,
      sy: Math.sin(angle) * speed * p + 120 * p * p * scale,
      r: (4 + rand() * 6) * (1 - p * 0.5),
      color: i % 2 === 0 ? "#FF5238" : "#FFB833",
      i,
    };
  });

  return (
    <g transform={`translate(${x.toFixed(1)} ${y.toFixed(1)})`}>
      <circle cx={0} cy={-24} r={160 * scale * (0.4 + p * 0.9)} fill="url(#blastGlow)" opacity={fade} />
      <SmokeCloud x={0} y={0} progress={p} tint="#C47844" spread={scale * 1.15} />
      {sparks.map((s) => (
        <circle key={s.i} cx={s.sx} cy={s.sy} r={s.r} fill={s.color} opacity={fade} />
      ))}
    </g>
  );
};

export const ExhaustFlame: React.FC<{
  x: number;
  y: number;
  scale?: number;
  time: number;
  length?: number;
}> = ({x, y, scale = 1, time, length = 110}) => {
  const flicker = 0.86 + 0.22 * Math.sin(time * 42);
  const h = length * scale * flicker;
  const w = 22 * scale;
  return (
    <g transform={`translate(${x.toFixed(1)} ${y.toFixed(1)})`}>
      <ellipse cx={0} cy={h * 0.4} rx={w * 1.25} ry={h * 0.55} fill="#FF7B29" opacity={0.25} />
      <path d={`M ${-w} 0 Q 0 ${h * 1.2} ${w} 0 Z`} fill="#FF6B22" />
      <path d={`M ${-w * 0.56} 0 Q 0 ${h * 0.82} ${w * 0.56} 0 Z`} fill="#FFD94A" />
    </g>
  );
};

export const ParachuteCanopy: React.FC<{
  x: number;
  y: number;
  scale?: number;
  accent?: string;
}> = ({x, y, scale = 1, accent = "#E63E31"}) => (
  <g transform={`translate(${x.toFixed(1)} ${y.toFixed(1)}) scale(${scale})`}>
    <line x1={-76} y1={-4} x2={-18} y2={114} stroke="#D5DCE8" strokeWidth={3} />
    <line x1={-28} y1={-4} x2={-12} y2={114} stroke="#D5DCE8" strokeWidth={2.5} />
    <line x1={28} y1={-4} x2={12} y2={114} stroke="#D5DCE8" strokeWidth={2.5} />
    <line x1={76} y1={-4} x2={18} y2={114} stroke="#D5DCE8" strokeWidth={3} />
    <path d="M -84 0 C -84 -76 84 -76 84 0 Z" fill="#F2F4F8" />
    <path d="M -84 0 C -84 -68 -36 -74 -30 0 Z" fill={accent} />
    <path d="M -14 0 C -14 -72 14 -72 14 0 Z" fill={accent} />
    <path d="M 30 0 C 36 -74 84 -68 84 0 Z" fill={accent} />
    <path d="M -84 0 Q -56 -10 -28 0 Q 0 -10 28 0 Q 56 -10 84 0" fill="none" stroke="#1E2430" strokeWidth={3} />
  </g>
);

export const GantryTower: React.FC<{
  x: number;
  topY: number;
  bottomY: number;
  boomLength?: number;
  cableDrop?: number;
  accent?: string;
}> = ({x, topY, bottomY, boomLength = 210, cableDrop = 0, accent = COLORS.yellow}) => {
  const width = 94;
  const rungs = Math.max(4, Math.floor((bottomY - topY) / 96));
  const step = (bottomY - topY) / rungs;
  return (
    <g opacity={0.9}>
      <line x1={x} y1={topY} x2={x} y2={bottomY} stroke="#505868" strokeWidth={7} />
      <line x1={x + width} y1={topY} x2={x + width} y2={bottomY} stroke="#505868" strokeWidth={7} />
      {Array.from({length: rungs}, (_, idx) => {
        const y1 = topY + idx * step;
        const y2 = y1 + step;
        return (
          <g key={idx}>
            <line x1={x} y1={y1} x2={x + width} y2={y1} stroke="#454D5D" strokeWidth={4.5} />
            <line x1={x} y1={y1} x2={x + width} y2={y2} stroke="#363E4D" strokeWidth={3.5} />
            <line x1={x + width} y1={y1} x2={x} y2={y2} stroke="#363E4D" strokeWidth={3.5} />
          </g>
        );
      })}
      {/* Yellow jib crane boom */}
      <rect x={x - 18} y={topY - 22} width={boomLength} height={18} rx={4} fill={accent} />
      <line x1={x + 28} y1={topY - 22} x2={x + boomLength - 22} y2={topY - 58} stroke={accent} strokeWidth={5} />
      <line x1={x + 28} y1={topY - 58} x2={x + 28} y2={topY - 22} stroke="#9CA4B4" strokeWidth={5} />
      {cableDrop > 4 ? (
        <g>
          <line
            x1={x + boomLength - 32}
            y1={topY - 4}
            x2={x + boomLength - 32}
            y2={topY - 4 + cableDrop}
            stroke="#D6DCE8"
            strokeWidth={3.5}
          />
          <circle cx={x + boomLength - 32} cy={topY - 4 + cableDrop} r={7} fill={accent} />
        </g>
      ) : null}
    </g>
  );
};

export const CountdownPill: React.FC<{x: number; y: number; text: string; isGo?: boolean}> = ({
  x,
  y,
  text,
  isGo = false,
}) => (
  <g transform={`translate(${x.toFixed(1)} ${y.toFixed(1)})`}>
    <rect
      x={-58}
      y={-26}
      width={116}
      height={52}
      rx={12}
      fill={isGo ? "#1E6F3A" : "#141A28"}
      stroke={isGo ? "#5AD66A" : COLORS.yellow}
      strokeWidth={3}
    />
    <text
      x={0}
      y={9}
      textAnchor="middle"
      fontFamily={FONT_DISPLAY}
      fontWeight={900}
      fontSize={28}
      letterSpacing={1.2}
      fill={isGo ? "#FFFFFF" : COLORS.yellow}
    >
      {text.toUpperCase()}
    </text>
  </g>
);
