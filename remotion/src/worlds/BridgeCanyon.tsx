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

export const BridgeCanyonScene: React.FC<SceneRenderProps> = ({scene, frame, time, accent}) => {
  const timeline = resolveTimeline(scene);
  const {attempt} = findActiveAttempt(timeline, frame);
  const countdownLabels = scene.countdown_labels ?? ["STEP 1", "STEP 2", "GO!"];
  const skyMood = scene.sky_mood ?? "midnight";
  const palette = PROP_PALETTES[attempt.color];

  const padY = GROUND_Y - 18;
  const startX = 185;
  const startY = padY - 120;
  const goalX = 635;
  const goalY = 390;

  const isFinal = attempt.outcome === "breakthrough";
  const buildP = clamp((frame - attempt.startFrame) / Math.max(1, attempt.buildEndFrame - attempt.startFrame));
  const actionP = clamp((frame - attempt.launchFrame) / Math.max(1, attempt.eventFrame - attempt.launchFrame));
  const postP = clamp((frame - attempt.eventFrame) / Math.max(1, attempt.endFrame - attempt.eventFrame));
  const preAction = frame < attempt.launchFrame;

  const maxSpan = isFinal ? 1.0 : clamp(0.22 + attempt.scale * 0.56, 0.24, 0.88);
  const spanFrac = preAction
    ? lerp(0.08, 0.16, buildP)
    : frame < attempt.eventFrame
      ? lerp(0.16, maxSpan, easeOutCubic(actionP))
      : isFinal
        ? 1.0
        : maxSpan * (1 - clamp(postP * 2.2));

  let figX = startX;
  let figY = startY;
  let figPose: Pose = preAction ? "hammer" : "run";
  let chuteOpen = false;
  let chuteX = startX;
  let chuteY = startY - 160;
  let blastP = 0;
  let blastX = lerp(startX, goalX, maxSpan);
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

  const tipX = lerp(startX, goalX, spanFrac);
  const tipY = lerp(startY, goalY, spanFrac);

  if (!preAction) {
    if (attempt.outcome === "eject_parachute") {
      if (frame < attempt.eventFrame) {
        figX = tipX;
        figY = tipY;
        figPose = "run";
        cameraY = clamp(figY - 720, -640, 0);
      } else {
        const dropP = clamp((frame - attempt.eventFrame) / Math.max(1, attempt.recoverFrame - attempt.eventFrame));
        chuteOpen = dropP < 0.94;
        chuteX = lerp(tipX, startX + 35, easeInOutCubic(dropP));
        chuteY = lerp(tipY - 120, padY - 170, easeInOutCubic(dropP));
        figX = chuteX;
        figY = chuteOpen ? chuteY + 170 : startY;
        figPose = chuteOpen ? "parachute" : "stand";
        blastX = tipX;
        blastY = padY;
        if (dropP > 0.25) {
          blastP = clamp((dropP - 0.25) / 0.75);
        }
        cameraY = clamp(figY - 760, -640, 0) * (1 - clamp((dropP - 0.72) / 0.28));
      }
    } else if (isFinal) {
      if (frame < attempt.eventFrame) {
        const walkP = easeInOutCubic(clamp((actionP - 0.2) / 0.8));
        figX = lerp(startX, goalX + 20, walkP);
        figY = lerp(startY, goalY, walkP);
        figPose = walkP < 0.98 ? "run" : "cheer";
        cameraY = clamp(figY - 680, -640, 0);
      } else {
        figX = goalX + 20;
        figY = goalY;
        figPose = "cheer";
        cameraY = -640 * 0.65;
      }
    } else {
      if (frame < attempt.eventFrame) {
        figX = tipX;
        figY = tipY;
        figPose = "run";
        cameraY = clamp(figY - 780, -540, 0);
      } else {
        const fallP = clamp(postP * 1.4);
        figX = lerp(tipX, startX, easeInOutCubic(clamp((postP - 0.4) / 0.6)));
        figY = postP < 0.4 ? lerp(tipY, padY, easeOutCubic(fallP * 2)) : lerp(padY, startY, clamp((postP - 0.4) / 0.4));
        figPose = postP < 0.5 ? (attempt.outcome === "blast_back" ? "brace" : "shock") : "stand";
        blastX = tipX;
        blastY = padY;
        blastP = postP;
        cameraY = clamp(figY - 780, -540, 0) * (1 - clamp(postP * 1.8));
      }
    }
  }

  if (blastP > 0 && blastP < 0.35) {
    const mag = (1 - blastP / 0.35) * 11;
    shakeX = Math.sin(frame * 2.8) * mag;
    shakeY = Math.cos(frame * 3.5) * mag * 0.6;
  }

  const rightPose: Pose = Math.floor(time / 3.0) % 2 === 0 ? "clipboard" : "think";
  const segCount = Math.max(2, Math.round(spanFrac * 12));

  const renderActors = (): React.ReactNode => (
    <g>
      {/* Left launch cliff */}
      <polygon points={`40,${padY} 40,${startY} 260,${startY} 295,${padY}`} fill="#192133" stroke="#36425C" strokeWidth={4} />
      <HazardPad x={86} y={startY - 14} width={175} height={14} />

      {/* High Moonlit Summit Cliff */}
      <g>
        <polygon
          points={`${goalX - 60},${padY} ${goalX - 45},${goalY} ${goalX + 190},${goalY} ${goalX + 215},${padY}`}
          fill="#151C2B"
          stroke="#2E3952"
          strokeWidth={4}
        />
        <HazardPad x={goalX - 45} y={goalY - 14} width={235} height={14} />
        <circle cx={goalX + 75} cy={goalY - 80} r={110} fill="url(#accentHalo)" opacity={isFinal ? 0.95 : 0.35} />
        <line x1={goalX + 125} y1={goalY - 14} x2={goalX + 125} y2={goalY - 135} stroke="#E8EDF6" strokeWidth={7} strokeLinecap="round" />
        <polygon points={`${goalX + 125},${goalY - 135} ${goalX + 195},${goalY - 110} ${goalX + 125},${goalY - 85}`} fill={accent} />
      </g>

      {/* Right stationary cliff / comfort dock */}
      <HazardPad x={715} y={padY} width={295} />
      <g transform="translate(905 1355)">
        <rect x={-52} y={-95} width={104} height={135} rx={6} fill="#182032" stroke="#6E7C99" strokeWidth={4} />
        <line x1={-34} y1={-66} x2={34} y2={-66} stroke={accent} strokeWidth={5} strokeLinecap="round" />
        <line x1={-34} y1={-40} x2={22} y2={-40} stroke="#8D9BB6" strokeWidth={4} strokeLinecap="round" />
        <line x1={-34} y1={-14} x2={30} y2={-14} stroke="#8D9BB6" strokeWidth={4} strokeLinecap="round" />
        <line x1={-38} y1={40} x2={-48} y2={106} stroke="#4C566D" strokeWidth={7} />
        <line x1={38} y1={40} x2={48} y2={106} stroke="#4C566D" strokeWidth={7} />
      </g>
      <StickFigure x={772} y={padY} scale={0.86} pose={rightPose} phase={time} blankHead />

      {/* Bridge span segments */}
      <g>
        {Array.from({length: segCount}, (_, idx) => {
          const t0 = idx / 12;
          const t1 = Math.min(spanFrac, (idx + 1) / 12);
          if (t1 <= t0) return null;
          const x1 = lerp(startX, goalX, t0);
          const y1 = lerp(startY, goalY, t0);
          const x2 = lerp(startX, goalX, t1);
          const y2 = lerp(startY, goalY, t1);
          return (
            <g key={idx}>
              <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={isFinal ? accent : palette.body} strokeWidth={15} strokeLinecap="round" />
              <line x1={x1} y1={y1 - 24} x2={x2} y2={y2 - 24} stroke="#DCE3F0" strokeWidth={3.5} opacity={0.7} />
            </g>
          );
        })}
        {/* Badge on tip */}
        <g transform={`translate(${((startX + tipX) * 0.5).toFixed(1)} ${((startY + tipY) * 0.5 - 38).toFixed(1)})`}>
          <rect x={-48} y={-20} width={96} height={40} rx={10} fill="rgba(12, 16, 26, 0.88)" stroke={accent} strokeWidth={2.5} />
          <text x={0} y={8} textAnchor="middle" fontFamily={FONT_DISPLAY} fontWeight={900} fontSize={22} fill="#FFFFFF">
            {attempt.badge.toUpperCase()}
          </text>
        </g>
      </g>

      {chuteOpen ? <ParachuteCanopy x={chuteX} y={chuteY} scale={0.95} accent={COLORS.red} /> : null}
      <StickFigure x={figX} y={figY} scale={0.84} pose={figPose} phase={time} blankHead />

      {blastP > 0 && blastP < 1 ? <ExplosionBurst x={blastX} y={blastY} progress={blastP} scale={1.0} /> : null}
      {isFinal && frame >= attempt.launchFrame ? (
        <SmokeCloud x={startX + 40} y={startY} progress={clamp((frame - attempt.launchFrame) / 40)} tint="#DCE2ED" spread={1.1} />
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
          moonX={245}
          moonY={180}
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
        x={772 + shakeX}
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
