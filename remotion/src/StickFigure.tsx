import React from "react";
import {COLORS} from "./theme";

export type Pose =
  | "stand"
  | "think"
  | "slump"
  | "sit"
  | "paint"
  | "push"
  | "pullup"
  | "flex"
  | "lift"
  | "run"
  | "cheer"
  | "point";

type Point = [number, number];

export type StickFigureProps = {
  x: number;
  y: number;
  scale?: number;
  color?: string;
  pose?: Pose;
  phase?: number;
  bulk?: number;
  lift?: number;
  flip?: boolean;
  rotation?: number;
  headband?: boolean;
  opacity?: number;
  expression?: "smile" | "happy" | "sad" | "flat" | "strain";
};

const pathFrom = (points: Point[]): string => {
  return points
    .map(([px, py], index) => `${index === 0 ? "M" : "L"}${px.toFixed(1)},${py.toFixed(1)}`)
    .join(" ");
};

export const StickFigure: React.FC<StickFigureProps> = ({
  x,
  y,
  scale = 1,
  color = COLORS.ink,
  pose = "stand",
  phase = 0,
  bulk = 1,
  lift = 0,
  flip = false,
  rotation = 0,
  headband = false,
  opacity = 1,
  expression,
}) => {
  const torsoW = 40 + 32 * (bulk - 1);
  const headR = 30 + 2.5 * (bulk - 1);
  const limbW = 17 + 6 * (bulk - 1);
  const armRoot = torsoW * 0.38;
  const hipRoot = 9;

  let hipX = 0;
  let hipY = -92;
  let shoulderX = 0;
  let shoulderY = -166;
  let headOX = 0;
  let headOY = 0;

  let armL: Point[] | null = null;
  let armR: Point[] | null = null;
  let legL: Point[] | null = null;
  let legR: Point[] | null = null;
  let footL = 14;
  let footR = 14;
  let expressionOut: "smile" | "happy" | "sad" | "flat" | "strain" = "smile";
  let addon: React.ReactNode = null;

  const defaultArms = (): void => {
    const sl: Point = [shoulderX - armRoot, shoulderY];
    const sr: Point = [shoulderX + armRoot, shoulderY];
    armL = [sl, [sl[0] - 14, shoulderY + 42], [sl[0] - 18, shoulderY + 82]];
    armR = [sr, [sr[0] + 14, shoulderY + 42], [sr[0] + 18, shoulderY + 82]];
  };

  const defaultLegs = (): void => {
    legL = [[hipX - hipRoot, hipY], [hipX - hipRoot - 4, -50], [hipX - hipRoot - 6, -10]];
    legR = [[hipX + hipRoot, hipY], [hipX + hipRoot + 4, -50], [hipX + hipRoot + 6, -10]];
  };

  if (pose === "stand") {
    const sway = Math.sin(phase * 2) * 2;
    shoulderX = sway * 0.4;
    defaultArms();
    defaultLegs();
    expressionOut = "smile";
  } else if (pose === "think") {
    const sway = Math.sin(phase * 2) * 1.5;
    shoulderX = sway * 0.3;
    const sl: Point = [shoulderX - armRoot, shoulderY];
    const sr: Point = [shoulderX + armRoot, shoulderY];
    armL = [sl, [sl[0] - 14, shoulderY + 42], [sl[0] - 18, shoulderY + 82]];
    armR = [sr, [sr[0] + 22, shoulderY - 8], [sr[0] - 6, shoulderY - 34]];
    defaultLegs();
    expressionOut = "flat";
  } else if (pose === "slump") {
    shoulderX = 10;
    shoulderY = -150;
    headOX = 14;
    headOY = 18;
    const sl: Point = [shoulderX - armRoot, shoulderY];
    const sr: Point = [shoulderX + armRoot, shoulderY];
    armL = [sl, [sl[0] - 6, shoulderY + 40], [sl[0] - 14, shoulderY + 76]];
    armR = [sr, [sr[0] + 8, shoulderY + 40], [sr[0] + 16, shoulderY + 78]];
    legL = [[-hipRoot, hipY], [-28, -50], [-34, -10]];
    legR = [[hipRoot, hipY], [26, -50], [32, -10]];
    expressionOut = "sad";
  } else if (pose === "sit") {
    hipY = -40;
    shoulderY = -110;
    headOY = 10;
    const sl: Point = [shoulderX - armRoot, shoulderY];
    const sr: Point = [shoulderX + armRoot, shoulderY];
    armL = [sl, [sl[0] - 20, shoulderY + 26], [sl[0] - 34, hipY - 18]];
    armR = [sr, [sr[0] + 20, shoulderY + 26], [sr[0] + 34, hipY - 18]];
    legL = [[hipX - hipRoot, hipY], [-46, -54], [-64, -10]];
    legR = [[hipX + hipRoot, hipY], [44, -54], [62, -10]];
    footL = 14;
    footR = 14;
    expressionOut = "sad";
  } else if (pose === "paint") {
    const wiggle = Math.sin(phase * 4.6) * 8;
    const bounce = Math.sin(phase * 3.1) * 3;
    shoulderY = -164 + bounce;
    const sl: Point = [-armRoot, shoulderY];
    const sr: Point = [armRoot, shoulderY];
    armL = [sl, [sl[0] - 26, shoulderY + 18], [sl[0] - 38, shoulderY + 52]];
    armR = [sr, [sr[0] + 32, shoulderY - 24], [sr[0] + 60 + wiggle * 0.6, shoulderY - 48 + wiggle * 0.5]];
    legL = [[-hipRoot, hipY], [-20, -50], [-22, -10]];
    legR = [[hipRoot, hipY], [22, -50], [26, -10]];
    const hand = armR[2];
    addon = (
      <g>
        <line
          x1={hand[0]}
          y1={hand[1]}
          x2={hand[0] + 24}
          y2={hand[1] - 20}
          stroke={COLORS.orange}
          strokeWidth={6}
          strokeLinecap="round"
        />
        <line
          x1={hand[0] + 20}
          y1={hand[1] - 16}
          x2={hand[0] + 29}
          y2={hand[1] - 24}
          stroke={COLORS.yellow}
          strokeWidth={7}
          strokeLinecap="round"
        />
      </g>
    );
    expressionOut = "smile";
  } else if (pose === "push") {
    hipY = -88;
    shoulderX = 28;
    shoulderY = -156;
    headOX = 16;
    headOY = 2;
    armL = [[shoulderX + 2, shoulderY + 10], [64, -146], [102, -150]];
    armR = [[shoulderX + 2, shoulderY - 4], [70, -156], [106, -164]];
    legL = [[-hipRoot, hipY], [-44, -52], [-66, -10]];
    legR = [[hipRoot, hipY], [34, -48], [32, -10]];
    footL = 12;
    footR = 12;
    expressionOut = "strain";
  } else if (pose === "pullup") {
    const l = Math.max(0, Math.min(1, lift));
    shoulderX = 0;
    shoulderY = -172 + 52 * l;
    hipY = -94 + 52 * l;
    headOY = 0;
    const sl: Point = [-armRoot, shoulderY];
    const sr: Point = [armRoot, shoulderY];
    armL = [sl, [-(24 + 26 * l), shoulderY - 60 - 18 * l], [-38, -310]];
    armR = [sr, [24 + 26 * l, shoulderY - 60 - 18 * l], [38, -310]];
    legL = [[-hipRoot, hipY], [-17, hipY + 44], [-11, hipY + 82]];
    legR = [[hipRoot, hipY], [17, hipY + 44], [11, hipY + 82]];
    footL = 8;
    footR = 8;
    expressionOut = "strain";
  } else if (pose === "flex") {
    const bounce = Math.sin(phase * 2.4) * 2;
    shoulderY = -164 + bounce * 0.4;
    const sl: Point = [shoulderX - armRoot, shoulderY];
    const sr: Point = [shoulderX + armRoot, shoulderY];
    const elbow = 62 + 12 * (bulk - 1);
    const hand = 42 + 5 * (bulk - 1);
    armL = [sl, [-elbow, -190 - bounce * 0.4], [-hand, -242 + bounce]];
    armR = [sr, [elbow, -190 - bounce * 0.4], [hand, -242 + bounce]];
    legL = [[-hipRoot - 2, hipY], [-26 - 3 * (bulk - 1), -50], [-28 - 3 * (bulk - 1), -10]];
    legR = [[hipRoot + 2, hipY], [26 + 3 * (bulk - 1), -50], [28 + 3 * (bulk - 1), -10]];
    expressionOut = "happy";
  } else if (pose === "lift") {
    const jitter = Math.sin(phase * 22) * 1.4;
    shoulderX = jitter * 0.3;
    shoulderY = -164;
    const sl: Point = [shoulderX - armRoot, shoulderY];
    const sr: Point = [shoulderX + armRoot, shoulderY];
    armL = [sl, [-38, -232], [-32, -300]];
    armR = [sr, [38, -232], [32, -300]];
    legL = [[-hipRoot - 3, hipY], [-32, -50], [-34, -10]];
    legR = [[hipRoot + 3, hipY], [32, -50], [34, -10]];
    expressionOut = "strain";
  } else if (pose === "run") {
    const s = Math.sin(phase * 8);
    const c = Math.cos(phase * 8);
    const bounce = Math.abs(s) * 6;
    shoulderX = 4;
    shoulderY = -164 - bounce * 0.3;
    const sl: Point = [shoulderX - armRoot, shoulderY];
    const sr: Point = [shoulderX + armRoot, shoulderY];
    armL = [sl, [sl[0] - 18 - s * 22, shoulderY + 34], [sl[0] - 12 - s * 38, shoulderY + 68]];
    armR = [sr, [sr[0] + 18 + s * 22, shoulderY + 34], [sr[0] + 12 + s * 38, shoulderY + 68]];
    legL = [[-hipRoot, hipY], [-8 + s * 24, -50 - Math.max(0, c) * 8], [-6 + s * 44, -10 - Math.max(0, c) * 18]];
    legR = [[hipRoot, hipY], [8 - s * 24, -50 - Math.max(0, -c) * 8], [6 - s * 44, -10 - Math.max(0, -c) * 18]];
    addon = (
      <g opacity={0.4}>
        <line x1={-78} y1={-162} x2={-112} y2={-160} stroke={color} strokeWidth={4} strokeLinecap="round" />
        <line x1={-74} y1={-130} x2={-102} y2={-122} stroke={color} strokeWidth={4} strokeLinecap="round" />
      </g>
    );
    expressionOut = "happy";
  } else if (pose === "cheer") {
    const bounce = Math.abs(Math.sin(phase * 4.2)) * 7;
    const wave = Math.sin(phase * 5) * 6;
    shoulderY = -164 - bounce * 0.5;
    const sl: Point = [shoulderX - armRoot, shoulderY];
    const sr: Point = [shoulderX + armRoot, shoulderY];
    armL = [sl, [-48, shoulderY - 40], [-64, shoulderY - 86 + wave]];
    armR = [sr, [48, shoulderY - 40], [64, shoulderY - 86 - wave]];
    defaultLegs();
    expressionOut = "happy";
  } else if (pose === "point") {
    const sl: Point = [shoulderX - armRoot, shoulderY];
    const sr: Point = [shoulderX + armRoot, shoulderY];
    armL = [sl, [sl[0] - 18, shoulderY + 24], [sl[0] - 4, shoulderY + 54]];
    armR = [sr, [sr[0] + 34, shoulderY + 4], [sr[0] + 72, shoulderY + 12]];
    defaultLegs();
    expressionOut = "smile";
  } else {
    defaultArms();
    defaultLegs();
    expressionOut = "smile";
  }

  const finalExpression = expression ?? expressionOut;

  if (!armL || !armR || !legL || !legR) {
    defaultArms();
    defaultLegs();
  }

  const resolvedArmL = armL as Point[];
  const resolvedArmR = armR as Point[];
  const resolvedLegL = legL as Point[];
  const resolvedLegR = legR as Point[];

  const headX = shoulderX + headOX;
  const headY = shoulderY - 46 + headOY;
  const scaleX = flip ? -scale : scale;

  const footFromAnkle = (ankle: Point, foot: number): Point[] => {
    return [ankle, [ankle[0] + foot, ankle[1] + 2]];
  };

  return (
    <g
      transform={`translate(${x} ${y}) rotate(${rotation}) scale(${scaleX} ${scale})`}
      opacity={opacity}
    >
      {[resolvedLegL, resolvedLegR].map((leg, index) => (
        <g key={`leg-${index}`}>
          <path
            d={pathFrom(leg)}
            fill="none"
            stroke={color}
            strokeWidth={limbW}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d={pathFrom(footFromAnkle(leg[2], index === 0 ? footL : footR))}
            fill="none"
            stroke={color}
            strokeWidth={limbW * 0.86}
            strokeLinecap="round"
          />
        </g>
      ))}
      <line
        x1={hipX}
        y1={hipY}
        x2={shoulderX}
        y2={shoulderY}
        stroke={color}
        strokeWidth={torsoW}
        strokeLinecap="round"
      />
      {[resolvedArmL, resolvedArmR].map((arm, index) => (
        <path
          key={`arm-${index}`}
          d={pathFrom(arm)}
          fill="none"
          stroke={color}
          strokeWidth={limbW}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      ))}
      <g transform={`translate(${headX.toFixed(1)} ${headY.toFixed(1)})`}>
        <circle cx={0} cy={0} r={headR} fill={color} />
        {headband ? (
          <g>
            <line x1={-headR - 2} y1={-8} x2={-headR - 22} y2={-22} stroke="#E53935" strokeWidth={8} strokeLinecap="round" />
            <line x1={-headR - 2} y1={-4} x2={-headR - 20} y2={-2} stroke="#E53935" strokeWidth={8} strokeLinecap="round" />
            <rect x={-headR} y={-headR * 0.7} width={headR * 2} height={13} rx={5} fill="#E53935" />
          </g>
        ) : null}
        <circle cx={-10} cy={-2} r={3.2} fill="#050505" />
        <circle cx={10} cy={-2} r={3.2} fill="#050505" />
        {finalExpression === "happy" ? (
          <path d="M -9 9 Q 0 21 9 9" fill="none" stroke="#050505" strokeWidth={4} strokeLinecap="round" />
        ) : null}
        {finalExpression === "smile" ? (
          <path d="M -8 10 Q 0 17 8 10" fill="none" stroke="#050505" strokeWidth={3.4} strokeLinecap="round" />
        ) : null}
        {finalExpression === "sad" ? (
          <path d="M -8 15 Q 0 8 8 15" fill="none" stroke="#050505" strokeWidth={3.4} strokeLinecap="round" />
        ) : null}
        {finalExpression === "flat" ? (
          <line x1={-7} y1={12} x2={7} y2={12} stroke="#050505" strokeWidth={3.4} strokeLinecap="round" />
        ) : null}
        {finalExpression === "strain" ? (
          <g>
            <line x1={-15} y1={-10} x2={-6} y2={-6} stroke="#050505" strokeWidth={3.2} strokeLinecap="round" />
            <line x1={15} y1={-10} x2={6} y2={-6} stroke="#050505" strokeWidth={3.2} strokeLinecap="round" />
            <path d="M -8 13 L 8 13" fill="none" stroke="#050505" strokeWidth={4} strokeLinecap="round" />
          </g>
        ) : null}
      </g>
      {addon}
    </g>
  );
};
