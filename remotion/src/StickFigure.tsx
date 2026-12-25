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
  | "point"
  | "clipboard"
  | "crouch_tinker"
  | "shock"
  | "despair"
  | "brace"
  | "knocked_down"
  | "ride"
  | "climb"
  | "parachute"
  | "hammer";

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
  headTilt?: number;
  headband?: boolean;
  blankHead?: boolean;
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
  color = "#F4F6FA",
  pose = "stand",
  phase = 0,
  bulk = 1,
  lift = 0,
  flip = false,
  rotation = 0,
  headTilt = 0,
  headband = false,
  blankHead = true,
  opacity = 1,
  expression,
}) => {
  const torsoW = 36 + 26 * (bulk - 1);
  const headR = 27 + 2.5 * (bulk - 1);
  const limbW = 15 + 5 * (bulk - 1);
  const armRoot = torsoW * 0.34;
  const hipRoot = 9;

  let hipX = 0;
  let hipY = -88;
  let shoulderX = 0;
  let shoulderY = -160;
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
    armL = [sl, [sl[0] - 13, shoulderY + 40], [sl[0] - 17, shoulderY + 78]];
    armR = [sr, [sr[0] + 13, shoulderY + 40], [sr[0] + 17, shoulderY + 78]];
  };

  const defaultLegs = (): void => {
    legL = [[hipX - hipRoot, hipY], [hipX - hipRoot - 4, -48], [hipX - hipRoot - 6, -10]];
    legR = [[hipX + hipRoot, hipY], [hipX + hipRoot + 4, -48], [hipX + hipRoot + 6, -10]];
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
    armL = [sl, [sl[0] - 16, shoulderY + 44], [sl[0] + 6, shoulderY + 62]];
    armR = [sr, [sr[0] + 24, shoulderY - 6], [sr[0] - 4, shoulderY - 34]];
    defaultLegs();
    expressionOut = "flat";
  } else if (pose === "clipboard") {
    const nod = Math.sin(phase * 2.2) * 3;
    shoulderX = 6;
    shoulderY = -158;
    headOX = 6;
    headOY = 4 + nod * 0.4;
    armL = [[shoulderX - armRoot, shoulderY], [shoulderX + 20, shoulderY + 26], [shoulderX + 38, shoulderY + 12]];
    armR = [[shoulderX + armRoot, shoulderY], [shoulderX + 28, shoulderY + 28], [shoulderX + 42, shoulderY + 8]];
    legL = [[-hipRoot, hipY], [-12, -48], [-14, -10]];
    legR = [[hipRoot + 2, hipY], [14, -48], [18, -10]];
    const padX = shoulderX + 44;
    const padY = shoulderY + 6;
    addon = (
      <g transform={`translate(${padX} ${padY}) rotate(-16)`}>
        <rect x={-12} y={-20} width={26} height={34} rx={3} fill="#D9DFE8" stroke="#6E778A" strokeWidth={3} />
        <rect x={-7} y={-24} width={16} height={7} rx={2} fill="#8B93A6" />
        <line x1={-6} y1={-8} x2={8} y2={-8} stroke="#50586A" strokeWidth={2.5} strokeLinecap="round" />
        <line x1={-6} y1={0} x2={6} y2={0} stroke="#50586A" strokeWidth={2.5} strokeLinecap="round" />
      </g>
    );
    expressionOut = "flat";
  } else if (pose === "crouch_tinker") {
    const reach = Math.sin(phase * 4.5) * 4;
    hipX = -8;
    hipY = -54;
    shoulderX = 12;
    shoulderY = -114;
    headOX = 12;
    headOY = 10;
    armL = [[shoulderX - armRoot, shoulderY], [shoulderX + 22, shoulderY + 28], [shoulderX + 42 + reach, shoulderY + 18]];
    armR = [[shoulderX + armRoot, shoulderY], [shoulderX + 28, shoulderY + 34], [shoulderX + 46 + reach, shoulderY + 28]];
    legL = [[hipX - 4, hipY], [-30, -28], [-22, -10]];
    legR = [[hipX + 10, hipY], [28, -42], [24, -10]];
    addon = (
      <g transform={`translate(${shoulderX + 48 + reach} ${shoulderY + 22}) rotate(${-10 + reach * 2})`}>
        <rect x={-8} y={-14} width={20} height={26} rx={2} fill="#DDE3EC" stroke="#6E778A" strokeWidth={2.5} />
      </g>
    );
    expressionOut = "flat";
  } else if (pose === "shock") {
    const shake = Math.sin(phase * 18) * 3;
    shoulderX = -4 + shake * 0.4;
    shoulderY = -164;
    headOX = -2;
    headOY = -4;
    armL = [[shoulderX - armRoot, shoulderY], [-44, shoulderY - 12], [-28, shoulderY - 46]];
    armR = [[shoulderX + armRoot, shoulderY], [44, shoulderY - 12], [28, shoulderY - 46]];
    legL = [[-hipRoot, hipY], [-20, -48], [-24, -10]];
    legR = [[hipRoot, hipY], [20, -48], [24, -10]];
    expressionOut = "strain";
  } else if (pose === "despair") {
    hipX = -6;
    hipY = -44;
    shoulderX = 12;
    shoulderY = -88;
    headOX = 16;
    headOY = 18;
    armL = [[shoulderX - armRoot, shoulderY], [shoulderX - 18, shoulderY - 18], [shoulderX + 10, shoulderY - 38]];
    armR = [[shoulderX + armRoot, shoulderY], [shoulderX + 26, shoulderY - 14], [shoulderX + 18, shoulderY - 38]];
    legL = [[hipX - 6, hipY], [-26, -24], [-18, -10]];
    legR = [[hipX + 8, hipY], [26, -26], [30, -10]];
    expressionOut = "sad";
  } else if (pose === "brace") {
    hipX = -8;
    hipY = -84;
    shoulderX = -22;
    shoulderY = -152;
    headOX = -14;
    headOY = 4;
    armL = [[shoulderX - armRoot, shoulderY], [shoulderX - 30, shoulderY - 6], [shoulderX - 18, shoulderY - 34]];
    armR = [[shoulderX + armRoot, shoulderY], [shoulderX + 34, shoulderY - 16], [shoulderX + 52, shoulderY - 32]];
    legL = [[hipX, hipY], [-32, -46], [-44, -10]];
    legR = [[hipX + 8, hipY], [24, -46], [34, -10]];
    expressionOut = "strain";
  } else if (pose === "knocked_down") {
    hipX = -46;
    hipY = -18;
    shoulderX = 28;
    shoulderY = -26;
    headOX = 18;
    headOY = 20;
    armL = [[shoulderX - 8, shoulderY], [shoulderX - 24, -8], [shoulderX - 42, -10]];
    armR = [[shoulderX + 8, shoulderY], [shoulderX + 4, -8], [shoulderX + 22, -12]];
    legL = [[hipX, hipY], [-82, -26], [-108, -12]];
    legR = [[hipX, hipY + 4], [-76, -14], [-104, -8]];
    footL = -10;
    footR = -10;
    expressionOut = "sad";
  } else if (pose === "ride") {
    const bounce = Math.sin(phase * 6) * 2.5;
    hipX = 0;
    hipY = -58 + bounce * 0.4;
    shoulderX = 4;
    shoulderY = -126 + bounce;
    headOX = 4;
    headOY = 2;
    armL = [[shoulderX - armRoot, shoulderY], [-24, shoulderY + 26], [-18, shoulderY + 54]];
    armR = [[shoulderX + armRoot, shoulderY], [28, shoulderY + 18], [40, shoulderY + 42]];
    legL = [[-hipRoot, hipY], [-34, -36], [-26, -6]];
    legR = [[hipRoot, hipY], [34, -36], [26, -6]];
    footL = 10;
    footR = 10;
    expressionOut = "happy";
  } else if (pose === "climb") {
    const s = Math.sin(phase * 8);
    hipY = -84;
    shoulderX = 6;
    shoulderY = -156;
    armL = [[shoulderX - armRoot, shoulderY], [-30, shoulderY - 24 - s * 16], [-16, shoulderY - 56 - s * 24]];
    armR = [[shoulderX + armRoot, shoulderY], [32, shoulderY - 24 + s * 16], [18, shoulderY - 56 + s * 24]];
    legL = [[-hipRoot, hipY], [-28, -54 + s * 14], [-16, -14 + s * 18]];
    legR = [[hipRoot, hipY], [28, -54 - s * 14], [16, -14 - s * 18]];
    expressionOut = "strain";
  } else if (pose === "parachute") {
    const sway = Math.sin(phase * 3.2) * 5;
    hipX = 0;
    hipY = -86;
    shoulderX = sway * 0.3;
    shoulderY = -158;
    armL = [[shoulderX - armRoot, shoulderY], [-36, shoulderY - 38], [-32, shoulderY - 78]];
    armR = [[shoulderX + armRoot, shoulderY], [36, shoulderY - 38], [32, shoulderY - 78]];
    legL = [[-hipRoot, hipY], [-18, -46], [-14, -10]];
    legR = [[hipRoot, hipY], [18, -46], [14, -10]];
    expressionOut = "happy";
  } else if (pose === "hammer") {
    const swing = Math.sin(phase * 9);
    shoulderX = 8;
    shoulderY = -158;
    armL = [[shoulderX - armRoot, shoulderY], [shoulderX + 18, shoulderY + 24], [shoulderX + 42, shoulderY + 12]];
    armR = [[shoulderX + armRoot, shoulderY], [shoulderX + 36, shoulderY - 18 - swing * 24], [shoulderX + 58, shoulderY - 32 - swing * 42]];
    defaultLegs();
    const hand = armR[2];
    addon = (
      <g transform={`translate(${hand[0]} ${hand[1]}) rotate(${-35 - swing * 45})`}>
        <line x1={0} y1={0} x2={0} y2={-32} stroke="#B8844A" strokeWidth={6} strokeLinecap="round" />
        <rect x={-12} y={-40} width={24} height={12} rx={3} fill="#CFD8E3" />
      </g>
    );
    expressionOut = "strain";
  } else if (pose === "slump") {
    shoulderX = 10;
    shoulderY = -146;
    headOX = 14;
    headOY = 18;
    const sl: Point = [shoulderX - armRoot, shoulderY];
    const sr: Point = [shoulderX + armRoot, shoulderY];
    armL = [sl, [sl[0] - 6, shoulderY + 38], [sl[0] - 14, shoulderY + 72]];
    armR = [sr, [sr[0] + 8, shoulderY + 38], [sr[0] + 16, shoulderY + 74]];
    legL = [[-hipRoot, hipY], [-26, -48], [-32, -10]];
    legR = [[hipRoot, hipY], [24, -48], [30, -10]];
    expressionOut = "sad";
  } else if (pose === "sit") {
    hipY = -38;
    shoulderY = -108;
    headOY = 10;
    const sl: Point = [shoulderX - armRoot, shoulderY];
    const sr: Point = [shoulderX + armRoot, shoulderY];
    armL = [sl, [sl[0] - 18, shoulderY + 24], [sl[0] - 32, hipY - 16]];
    armR = [sr, [sr[0] + 18, shoulderY + 24], [sr[0] + 32, hipY - 16]];
    legL = [[hipX - hipRoot, hipY], [-44, -52], [-60, -10]];
    legR = [[hipX + hipRoot, hipY], [42, -52], [58, -10]];
    expressionOut = "sad";
  } else if (pose === "push") {
    hipY = -86;
    shoulderX = 28;
    shoulderY = -152;
    headOX = 16;
    headOY = 2;
    armL = [[shoulderX + 2, shoulderY + 10], [62, -142], [98, -146]];
    armR = [[shoulderX + 2, shoulderY - 4], [68, -152], [102, -160]];
    legL = [[-hipRoot, hipY], [-44, -50], [-64, -10]];
    legR = [[hipRoot, hipY], [34, -48], [32, -10]];
    expressionOut = "strain";
  } else if (pose === "pullup") {
    const l = Math.max(0, Math.min(1, lift));
    shoulderX = 0;
    shoulderY = -168 + 50 * l;
    hipY = -92 + 50 * l;
    const sl: Point = [-armRoot, shoulderY];
    const sr: Point = [armRoot, shoulderY];
    armL = [sl, [-(24 + 24 * l), shoulderY - 58 - 16 * l], [-36, -304]];
    armR = [sr, [24 + 24 * l, shoulderY - 58 - 16 * l], [36, -304]];
    legL = [[-hipRoot, hipY], [-16, hipY + 42], [-10, hipY + 80]];
    legR = [[hipRoot, hipY], [16, hipY + 42], [10, hipY + 80]];
    expressionOut = "strain";
  } else if (pose === "flex") {
    const bounce = Math.sin(phase * 2.4) * 2;
    shoulderY = -160 + bounce * 0.4;
    const sl: Point = [shoulderX - armRoot, shoulderY];
    const sr: Point = [shoulderX + armRoot, shoulderY];
    armL = [sl, [-60, -186 - bounce * 0.4], [-40, -236 + bounce]];
    armR = [sr, [60, -186 - bounce * 0.4], [40, -236 + bounce]];
    legL = [[-hipRoot - 2, hipY], [-24, -48], [-26, -10]];
    legR = [[hipRoot + 2, hipY], [24, -48], [26, -10]];
    expressionOut = "happy";
  } else if (pose === "lift") {
    const jitter = Math.sin(phase * 22) * 1.4;
    shoulderX = jitter * 0.3;
    shoulderY = -160;
    armL = [[shoulderX - armRoot, shoulderY], [-36, -228], [-30, -292]];
    armR = [[shoulderX + armRoot, shoulderY], [36, -228], [30, -292]];
    legL = [[-hipRoot - 3, hipY], [-30, -48], [-32, -10]];
    legR = [[hipRoot + 3, hipY], [30, -48], [32, -10]];
    expressionOut = "strain";
  } else if (pose === "run") {
    const s = Math.sin(phase * 8);
    const c = Math.cos(phase * 8);
    const bounce = Math.abs(s) * 6;
    shoulderX = 4;
    shoulderY = -160 - bounce * 0.3;
    const sl: Point = [shoulderX - armRoot, shoulderY];
    const sr: Point = [shoulderX + armRoot, shoulderY];
    armL = [sl, [sl[0] - 18 - s * 22, shoulderY + 34], [sl[0] - 12 - s * 36, shoulderY + 66]];
    armR = [sr, [sr[0] + 18 + s * 22, shoulderY + 34], [sr[0] + 12 + s * 36, shoulderY + 66]];
    legL = [[-hipRoot, hipY], [-8 + s * 24, -48 - Math.max(0, c) * 8], [-6 + s * 42, -10 - Math.max(0, c) * 16]];
    legR = [[hipRoot, hipY], [8 - s * 24, -48 - Math.max(0, -c) * 8], [6 - s * 42, -10 - Math.max(0, -c) * 16]];
    expressionOut = "happy";
  } else if (pose === "cheer") {
    const bounce = Math.abs(Math.sin(phase * 4.2)) * 7;
    const wave = Math.sin(phase * 5) * 6;
    shoulderY = -160 - bounce * 0.5;
    const sl: Point = [shoulderX - armRoot, shoulderY];
    const sr: Point = [shoulderX + armRoot, shoulderY];
    armL = [sl, [-46, shoulderY - 38], [-60, shoulderY - 82 + wave]];
    armR = [sr, [46, shoulderY - 38], [60, shoulderY - 82 - wave]];
    defaultLegs();
    expressionOut = "happy";
  } else if (pose === "point") {
    const sl: Point = [shoulderX - armRoot, shoulderY];
    const sr: Point = [shoulderX + armRoot, shoulderY];
    armL = [sl, [sl[0] - 16, shoulderY + 24], [sl[0] - 4, shoulderY + 52]];
    armR = [sr, [sr[0] + 32, shoulderY + 4], [sr[0] + 68, shoulderY + 12]];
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
  const headY = shoulderY - 42 + headOY;
  const scaleX = flip ? -scale : scale;

  const footFromAnkle = (ankle: Point, foot: number): Point[] => {
    return [ankle, [ankle[0] + foot, ankle[1] + 2]];
  };

  return (
    <g
      transform={`translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${rotation.toFixed(1)}) scale(${scaleX.toFixed(3)} ${scale.toFixed(3)})`}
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
      <g transform={`translate(${headX.toFixed(1)} ${headY.toFixed(1)}) rotate(${headTilt.toFixed(1)})`}>
        <circle cx={0} cy={0} r={headR} fill={color} />
        {headband ? (
          <g>
            <line x1={-headR - 2} y1={-8} x2={-headR - 20} y2={-20} stroke={COLORS.red} strokeWidth={7} strokeLinecap="round" />
            <line x1={-headR - 2} y1={-4} x2={-headR - 18} y2={-2} stroke={COLORS.red} strokeWidth={7} strokeLinecap="round" />
            <rect x={-headR} y={-headR * 0.7} width={headR * 2} height={11} rx={4} fill={COLORS.red} />
          </g>
        ) : null}
        {!blankHead ? (
          <g>
            <circle cx={-9} cy={-2} r={3} fill="#050505" />
            <circle cx={9} cy={-2} r={3} fill="#050505" />
            {finalExpression === "happy" ? (
              <path d="M -8 8 Q 0 19 8 8" fill="none" stroke="#050505" strokeWidth={3.6} strokeLinecap="round" />
            ) : null}
            {finalExpression === "smile" ? (
              <path d="M -7 9 Q 0 16 7 9" fill="none" stroke="#050505" strokeWidth={3.2} strokeLinecap="round" />
            ) : null}
            {finalExpression === "sad" ? (
              <path d="M -7 14 Q 0 7 7 14" fill="none" stroke="#050505" strokeWidth={3.2} strokeLinecap="round" />
            ) : null}
            {finalExpression === "flat" ? (
              <line x1={-6} y1={11} x2={6} y2={11} stroke="#050505" strokeWidth={3.2} strokeLinecap="round" />
            ) : null}
            {finalExpression === "strain" ? (
              <g>
                <line x1={-13} y1={-9} x2={-5} y2={-5} stroke="#050505" strokeWidth={3} strokeLinecap="round" />
                <line x1={13} y1={-9} x2={5} y2={-5} stroke="#050505" strokeWidth={3} strokeLinecap="round" />
                <path d="M -7 12 L 7 12" fill="none" stroke="#050505" strokeWidth={3.6} strokeLinecap="round" />
              </g>
            ) : null}
          </g>
        ) : null}
      </g>
      {addon}
    </g>
  );
};
