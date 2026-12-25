import React from "react";
import {StickFigure, type Pose} from "../StickFigure";
import {COLORS, FONT_DISPLAY, clamp, easeInOutCubic, easeOutCubic, lerp} from "../theme";
import type {AttemptColor, SceneRenderProps} from "../types";
import {
  AtmosphericBackdrop,
  CountdownPill,
  ExplosionBurst,
  FloatingActorLabel,
  GROUND_Y,
  GantryTower,
  HazardPad,
  PROP_PALETTES,
  ParachuteCanopy,
  ReflectiveFloor,
  SharedStageDefs,
  SmokeCloud,
  findActiveAttempt,
  resolveTimeline,
} from "./StageShared";

const TowerBlockStack: React.FC<{
  x: number;
  baseY: number;
  levels: number;
  color: AttemptColor;
  badge: string;
  tilt?: number;
  accent: string;
  isFinal?: boolean;
}> = ({x, baseY, levels, color, badge, tilt = 0, accent, isFinal = false}) => {
  const palette = PROP_PALETTES[color];
  const blockH = isFinal ? 92 : 76;
  const baseW = isFinal ? 186 : 146;

  return (
    <g transform={`translate(${x.toFixed(1)} ${baseY.toFixed(1)}) rotate(${tilt.toFixed(1)})`}>
      {Array.from({length: levels}, (_, idx) => {
        const taper = isFinal ? 1 - idx * 0.045 : 1 - idx * 0.025;
        const w = Math.max(58, baseW * taper);
        const y = -(idx + 1) * blockH;
        const topFloor = idx === levels - 1;
        return (
          <g key={idx}>
            <rect
              x={-w / 2}
              y={y}
              width={w}
              height={blockH - 4}
              rx={4}
              fill={topFloor && isFinal ? accent : palette.body}
              stroke="#192130"
              strokeWidth={3}
            />
            <rect
              x={0}
              y={y}
              width={w / 2}
              height={blockH - 4}
              rx={3}
              fill={palette.shade}
              opacity={0.32}
            />
            {/* Lit skyscraper windows */}
            {[-0.28, 0, 0.28].map((wx, wIdx) => (
              <rect
                key={wIdx}
                x={w * wx - 8}
                y={y + 18}
                width={16}
                height={blockH - 36}
                rx={2}
                fill={isFinal ? "#FFF2B2" : "#DCE5F2"}
                opacity={isFinal ? 0.85 : 0.45}
              />
            ))}
          </g>
        );
      })}

      {/* Spire on final tower */}
      {isFinal ? (
        <g transform={`translate(0 ${-levels * blockH})`}>
          <polygon points="-24,0 0,-110 24,0" fill={accent} />
          <line x1={0} y1={-110} x2={0} y2={-185} stroke="#FFFFFF" strokeWidth={6} strokeLinecap="round" />
          <circle cx={0} cy={-192} r={11} fill={accent} />
        </g>
      ) : null}

      {/* Badge on top block */}
      <g transform={`translate(0 ${-levels * blockH + blockH * 0.54})`}>
        <rect x={-46} y={-20} width={92} height={40} rx={10} fill="rgba(12, 16, 26, 0.88)" stroke={accent} strokeWidth={2.5} />
        <text
          x={0}
          y={9}
          textAnchor="middle"
          fontFamily={FONT_DISPLAY}
          fontWeight={900}
          fontSize={badge.length > 3 ? 20 : 24}
          fill="#FFFFFF"
        >
          {badge.toUpperCase()}
        </text>
      </g>
    </g>
  );
};

export const TowerSkylineScene: React.FC<SceneRenderProps> = ({scene, frame, time, accent}) => {
  const timeline = resolveTimeline(scene);
  const {attempt} = findActiveAttempt(timeline, frame);
  const countdownLabels = scene.countdown_labels ?? ["BUILD", "STACK", "DONE!"];
  const skyMood = scene.sky_mood ?? "midnight";

  const padY = GROUND_Y - 18;
  const leftX = 330;
  const rightX = 835;
  const isFinal = attempt.outcome === "breakthrough";

  const buildP = clamp((frame - attempt.startFrame) / Math.max(1, attempt.buildEndFrame - attempt.startFrame));
  const actionP = clamp((frame - attempt.launchFrame) / Math.max(1, attempt.eventFrame - attempt.launchFrame));
  const postP = clamp((frame - attempt.eventFrame) / Math.max(1, attempt.endFrame - attempt.eventFrame));
  const preAction = frame < attempt.launchFrame;

  const targetLevels = isFinal ? 16 : Math.max(2, Math.round(attempt.scale * 7));
  const builtLevels = preAction
    ? Math.max(1, Math.round(lerp(1, Math.min(4, targetLevels), buildP)))
    : Math.max(1, Math.round(lerp(Math.min(4, targetLevels), targetLevels, easeOutCubic(actionP))));

  let towerTilt = 0;
  let towerVisible = true;
  let figX = 465;
  let figY = padY;
  let figPose: Pose = preAction ? "hammer" : "stand";
  let chuteOpen = false;
  let chuteX = leftX;
  let chuteY = padY - 220;
  let blastP = 0;
  let cameraY = 0;
  let shakeX = 0;
  let shakeY = 0;
  let craneDrop = preAction ? Math.sin(buildP * Math.PI) * 260 : 0;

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

  const blockH = isFinal ? 92 : 76;
  const currentHeight = builtLevels * blockH;

  if (!preAction) {
    if (attempt.outcome === "crash_low" || attempt.outcome === "crash_mid" || attempt.outcome === "blast_back") {
      if (frame < attempt.eventFrame) {
        towerTilt = Math.sin(actionP * Math.PI * 2.5) * 6 + actionP * 14;
        figPose = attempt.ride ? "climb" : "hammer";
        if (attempt.ride) {
          figX = leftX;
          figY = padY - currentHeight;
        }
        cameraY = clamp(padY - currentHeight - 650, -820, 0);
      } else {
        towerVisible = postP < 0.25;
        towerTilt = lerp(14, 78, clamp(postP / 0.25));
        blastP = postP;
        figX = attempt.outcome === "blast_back" ? 495 : 465;
        figY = padY;
        figPose = postP < 0.45 ? (attempt.outcome === "blast_back" ? "brace" : "shock") : "stand";
      }
    } else if (attempt.outcome === "eject_parachute") {
      if (frame < attempt.eventFrame) {
        figX = leftX;
        figY = padY - currentHeight;
        figPose = "climb";
        towerTilt = Math.sin(actionP * 9) * 5;
        cameraY = clamp(figY - 680, -900, 0);
      } else {
        const dropP = clamp((frame - attempt.eventFrame) / Math.max(1, attempt.recoverFrame - attempt.eventFrame));
        chuteOpen = dropP < 0.95;
        chuteX = lerp(leftX, leftX + 110, dropP);
        chuteY = lerp(padY - currentHeight - 140, padY - 170, easeInOutCubic(dropP));
        figX = chuteX;
        figY = chuteOpen ? chuteY + 170 : padY;
        figPose = chuteOpen ? "parachute" : "stand";
        towerVisible = dropP < 0.4;
        towerTilt = lerp(5, 72, clamp(dropP / 0.4));
        if (dropP > 0.3) {
          blastP = clamp((dropP - 0.3) / 0.7);
        }
        cameraY = clamp(figY - 760, -900, 0) * (1 - clamp((dropP - 0.75) / 0.25));
      }
    } else if (attempt.outcome === "near_miss") {
      figX = leftX;
      figY = padY - currentHeight;
      figPose = "climb";
      cameraY = clamp(figY - 680, -960, 0) * Math.sin(clamp((frame - attempt.launchFrame) / Math.max(1, attempt.endFrame - attempt.launchFrame)) * Math.PI);
    } else if (attempt.outcome === "breakthrough") {
      const surge = easeInOutCubic(actionP);
      const climbLevels = Math.max(3, Math.round(lerp(3, targetLevels, surge)));
      const spireHeight = climbLevels * blockH;
      figX = leftX;
      figY = padY - spireHeight;
      figPose = frame >= attempt.eventFrame ? "cheer" : "climb";
      cameraY = clamp(figY - 720, -1240, 0);
    }
  }

  if (blastP > 0 && blastP < 0.35) {
    const mag = (1 - blastP / 0.35) * 12;
    shakeX = Math.sin(frame * 3.1) * mag;
    shakeY = Math.cos(frame * 3.9) * mag * 0.6;
  }

  const rightPose: Pose = Math.floor(time / 3.4) % 2 === 0 ? "clipboard" : "crouch_tinker";

  const renderActors = (isReflection: boolean): React.ReactNode => (
    <g>
      <GantryTower x={76} topY={180} bottomY={padY} boomLength={278} cableDrop={isReflection ? 0 : craneDrop} accent={accent} />
      <HazardPad x={175} y={padY} width={310} />
      <HazardPad x={685} y={padY} width={300} />

      {/* Right side: single polished marble/gold block #1 */}
      <g transform={`translate(${rightX} ${padY})`}>
        <rect x={-72} y={-110} width={144} height={110} rx={6} fill="#DCE2EE" stroke="#8E98AE" strokeWidth={4} />
        <rect x={-64} y={-100} width={128} height={20} rx={3} fill="#FFFFFF" opacity={0.45} />
        <text x={0} y={-40} textAnchor="middle" fontFamily={FONT_DISPLAY} fontWeight={900} fontSize={36} fill="#182032">
          #1
        </text>
      </g>
      <StickFigure x={655} y={padY} scale={0.86} pose={rightPose} phase={time} blankHead />

      {/* Left tower */}
      {towerVisible ? (
        <TowerBlockStack
          x={leftX}
          baseY={padY}
          levels={builtLevels}
          color={attempt.color}
          badge={attempt.badge}
          tilt={towerTilt}
          accent={accent}
          isFinal={isFinal}
        />
      ) : null}

      {chuteOpen ? <ParachuteCanopy x={chuteX} y={chuteY} scale={0.96} accent={COLORS.red} /> : null}

      <StickFigure x={figX} y={figY} scale={0.86} pose={figPose} phase={time} blankHead />

      {blastP > 0 && blastP < 1 ? <ExplosionBurst x={leftX + 30} y={padY} progress={blastP} scale={1.1} /> : null}
      {isFinal && frame >= attempt.launchFrame ? (
        <SmokeCloud x={leftX} y={padY} progress={clamp((frame - attempt.launchFrame) / 48)} tint="#DCE2ED" spread={1.25} />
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
          moonY={-260}
          targetLabel={scene.target_label}
          moonFlash={isFinal && frame >= attempt.eventFrame ? clamp(postP * 1.4) : 0}
        />
        <ReflectiveFloor reflection={renderActors(true)} />
        {renderActors(false)}
      </g>

      <FloatingActorLabel
        x={figX + shakeX}
        y={figY - cameraY + shakeY - 210}
        text={scene.left_label}
        accent={accent}
        highlight
      />
      <FloatingActorLabel
        x={655 + shakeX}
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
