import React from "react";
import {StickFigure, type Pose} from "../StickFigure";
import {COLORS, FONT_DISPLAY, clamp, easeInOutCubic, easeOutCubic, lerp} from "../theme";
import type {SceneRenderProps} from "../types";
import {
  AtmosphericBackdrop,
  CountdownPill,
  ExplosionBurst,
  FloatingActorLabel,
  GROUND_Y,
  HazardPad,
  PROP_PALETTES,
  ParachuteCanopy,
  ReflectiveFloor,
  SharedStageDefs,
  SmokeCloud,
  findActiveAttempt,
  resolveTimeline,
} from "./StageShared";

const LEDGES: Array<[number, number]> = [
  [145, GROUND_Y - 18],
  [215, 1240],
  [290, 990],
  [235, 740],
  [330, 480],
  [275, 210],
  [380, -90],
  [445, -380],
];

const sampleMountainPath = (frac: number): [number, number] => {
  const scaled = clamp(frac) * (LEDGES.length - 1);
  const idx = Math.min(LEDGES.length - 2, Math.floor(scaled));
  const local = easeInOutCubic(scaled - idx);
  return [
    lerp(LEDGES[idx][0], LEDGES[idx + 1][0], local),
    lerp(LEDGES[idx][1], LEDGES[idx + 1][1], local),
  ];
};

export const MountainAscentScene: React.FC<SceneRenderProps> = ({scene, frame, time, accent}) => {
  const timeline = resolveTimeline(scene);
  const {attempt} = findActiveAttempt(timeline, frame);
  const countdownLabels = scene.countdown_labels ?? ["AGAIN", "HIGHER", "TOP!"];
  const skyMood = scene.sky_mood ?? "deep_navy";
  const palette = PROP_PALETTES[attempt.color];

  const padY = GROUND_Y - 18;
  const isFinal = attempt.outcome === "breakthrough";
  const buildP = clamp((frame - attempt.startFrame) / Math.max(1, attempt.buildEndFrame - attempt.startFrame));
  const actionP = clamp((frame - attempt.launchFrame) / Math.max(1, attempt.eventFrame - attempt.launchFrame));
  const postP = clamp((frame - attempt.eventFrame) / Math.max(1, attempt.endFrame - attempt.eventFrame));
  const preAction = frame < attempt.launchFrame;

  const targetFrac = isFinal ? 1.0 : clamp(0.18 + attempt.scale * 0.54, 0.2, 0.85);
  let climbFrac = preAction ? lerp(0, 0.06, buildP) : lerp(0.06, targetFrac, easeOutCubic(actionP));

  let [figX, figY] = sampleMountainPath(climbFrac);
  let figPose: Pose = preAction ? "think" : "climb";
  let chuteOpen = false;
  let chuteX = figX;
  let chuteY = figY - 140;
  let blastP = 0;
  let blastX = figX;
  let blastY = padY;
  let cameraY = 0;
  let shakeX = 0;
  let shakeY = 0;

  let activeCountdown: string | null = null;
  let isGo = false;
  if (isFinal && timeline.countdownFrames.length === countdownLabels.length) {
    for (let i = countdownLabels.length - 1; i >= 0; i -= 1) {
      if (frame >= timeline.countdownFrames[i] && frame <= attempt.launchFrame + 18) {
        activeCountdown = countdownLabels[i];
        isGo = i === countdownLabels.length - 1;
        break;
      }
    }
  }

  if (!preAction) {
    if (attempt.outcome === "eject_parachute") {
      if (frame < attempt.eventFrame) {
        cameraY = clamp(figY - 720, -1020, 0);
      } else {
        const dropP = clamp((frame - attempt.eventFrame) / Math.max(1, attempt.recoverFrame - attempt.eventFrame));
        const [peakX, peakY] = sampleMountainPath(targetFrac);
        chuteOpen = dropP < 0.94;
        chuteX = lerp(peakX, 155, easeInOutCubic(dropP));
        chuteY = lerp(peakY - 140, padY - 170, easeInOutCubic(dropP));
        figX = chuteX;
        figY = chuteOpen ? chuteY + 170 : padY;
        figPose = chuteOpen ? "parachute" : "stand";
        cameraY = clamp(figY - 760, -1020, 0) * (1 - clamp((dropP - 0.72) / 0.28));
      }
    } else if (isFinal) {
      if (frame < attempt.eventFrame) {
        cameraY = clamp(figY - 680, -1120, 0);
        figPose = "climb";
      } else {
        const [peakX, peakY] = sampleMountainPath(1.0);
        figX = peakX;
        figY = peakY;
        figPose = "cheer";
        cameraY = clamp(peakY - 620, -1120, 0);
      }
    } else {
      if (frame < attempt.eventFrame) {
        cameraY = clamp(figY - 760, -960, 0);
        figPose = "climb";
      } else {
        const fallP = clamp(postP * 1.5);
        climbFrac = lerp(targetFrac, 0, easeInOutCubic(fallP));
        [figX, figY] = sampleMountainPath(climbFrac);
        figPose = postP < 0.55 ? (attempt.outcome === "blast_back" ? "brace" : "despair") : "stand";
        blastX = LEDGES[0][0];
        blastY = padY;
        blastP = postP;
        cameraY = clamp(figY - 760, -960, 0);
      }
    }
  }

  if (blastP > 0 && blastP < 0.35) {
    const mag = (1 - blastP / 0.35) * 11;
    shakeX = Math.sin(frame * 2.9) * mag;
    shakeY = Math.cos(frame * 3.7) * mag * 0.6;
  }

  const rightPose: Pose = Math.floor(time / 3.2) % 2 === 0 ? "clipboard" : "sit";

  const renderActors = (): React.ReactNode => (
    <g>
      {/* Towering dark geometric mountain cliff */}
      <polygon
        points={`40,${padY} 115,1220 175,970 155,710 250,450 215,180 320,-120 410,-390 525,-360 580,120 620,${padY}`}
        fill="#151C2B"
        stroke="#36425C"
        strokeWidth={5}
      />
      <polygon
        points={`410,-390 525,-360 580,120 620,${padY} 430,${padY} 430,-110`}
        fill="#0F1420"
        opacity={0.75}
      />

      {/* Ledges & progress markers */}
      {LEDGES.slice(1).map(([lx, ly], idx) => (
        <g key={idx}>
          <rect x={lx - 42} y={ly} width={96} height={14} rx={3} fill="#2A354B" stroke="#5D6B89" strokeWidth={2.5} />
          <circle cx={lx + 52} cy={ly - 14} r={7} fill={idx <= Math.round(climbFrac * 7) ? accent : "#384359"} />
        </g>
      ))}

      {/* Summit Beacon Flag */}
      <g transform={`translate(${LEDGES[LEDGES.length - 1][0] + 45} ${LEDGES[LEDGES.length - 1][1]})`}>
        <circle cx={0} cy={-70} r={115} fill="url(#accentHalo)" opacity={isFinal ? 0.95 : 0.35} />
        <line x1={0} y1={0} x2={0} y2={-135} stroke="#EDF2FA" strokeWidth={7} strokeLinecap="round" />
        <polygon points="0,-135 84,-108 0,-80" fill={accent} />
      </g>

      <HazardPad x={80} y={padY} width={220} />
      <HazardPad x={695} y={padY} width={300} />

      {/* Right unused pristine gear + map */}
      <g transform={`translate(885 ${padY})`}>
        <rect x={-48} y={-92} width={96} height={92} rx={8} fill="#1A2233" stroke="#7A87A2" strokeWidth={4} />
        <circle cx={0} cy={-46} r={22} fill="none" stroke={accent} strokeWidth={4} strokeDasharray="6 6" />
      </g>
      <StickFigure x={758} y={padY} scale={0.86} pose={rightPose} phase={time} blankHead />

      {/* Active attempt badge near climber */}
      <g transform={`translate(${(figX - 96).toFixed(1)} ${(figY - 78).toFixed(1)})`}>
        <rect x={-44} y={-20} width={88} height={40} rx={10} fill="rgba(12, 16, 26, 0.88)" stroke={palette.body} strokeWidth={2.5} />
        <text x={0} y={8} textAnchor="middle" fontFamily={FONT_DISPLAY} fontWeight={900} fontSize={22} fill="#FFFFFF">
          {attempt.badge.toUpperCase()}
        </text>
      </g>

      {chuteOpen ? <ParachuteCanopy x={chuteX} y={chuteY} scale={0.95} accent={COLORS.red} /> : null}
      <StickFigure x={figX} y={figY} scale={0.84} pose={figPose} phase={time} blankHead />

      {blastP > 0 && blastP < 1 ? <ExplosionBurst x={blastX} y={blastY} progress={blastP} scale={1.0} /> : null}
      {isFinal && frame >= attempt.launchFrame ? (
        <SmokeCloud x={LEDGES[0][0]} y={padY} progress={clamp((frame - attempt.launchFrame) / 40)} tint="#DCE2ED" spread={1.1} />
      ) : null}
    </g>
  );

  return (
    <g>
      <SharedStageDefs skyMood={skyMood} accent={accent} />
      <g transform={`translate(${shakeX.toFixed(1)} ${(-cameraY + shakeY).toFixed(1)})`}>
        <AtmosphericBackdrop
          skyMood={skyMood}
          time={time}
          moonX={780}
          moonY={-480}
          targetLabel={scene.target_label}
          moonFlash={isFinal && frame >= attempt.eventFrame ? clamp(postP * 1.4) : 0}
          showTowers={false}
        />
        <ReflectiveFloor reflection={renderActors()} />
        {renderActors()}
      </g>

      <FloatingActorLabel
        x={figX + shakeX}
        y={figY - cameraY + shakeY - 210}
        text={scene.left_label}
        accent={accent}
        highlight
      />
      <FloatingActorLabel
        x={758 + shakeX}
        y={padY - cameraY + shakeY - 210}
        text={scene.right_label}
      />
      {activeCountdown ? (
        <CountdownPill
          x={clamp(figX + 125, 160, 920)}
          y={clamp(figY - cameraY - 120, 140, 1340)}
          text={activeCountdown}
          isGo={isGo}
        />
      ) : null}
    </g>
  );
};
