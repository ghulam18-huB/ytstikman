import React from "react";
import {StickFigure, type Pose} from "../StickFigure";
import {COLORS, FONT_DISPLAY, clamp, easeInOutCubic, easeOutCubic, lerp} from "../theme";
import type {AttemptColor, SceneRenderProps, TimedAttempt} from "../types";
import {
  AtmosphericBackdrop,
  CountdownPill,
  ExhaustFlame,
  ExplosionBurst,
  FloatingActorLabel,
  GROUND_Y,
  GantryTower,
  HazardPad,
  MOON_WORLD_X,
  MOON_WORLD_Y,
  PROP_PALETTES,
  ParachuteCanopy,
  ReflectiveFloor,
  SharedStageDefs,
  SmokeCloud,
  findActiveAttempt,
  resolveTimeline,
} from "./StageShared";

const RocketSprite: React.FC<{
  x: number;
  y: number;
  scale: number;
  rotation: number;
  color: AttemptColor;
  badge: string;
  isColossal?: boolean;
  showExhaust?: boolean;
  time: number;
}> = ({x, y, scale, rotation, color, badge, isColossal = false, showExhaust = false, time}) => {
  const palette = PROP_PALETTES[color];
  const bodyW = isColossal ? 72 : 58;
  const bodyH = isColossal ? 520 : 270;
  const noseH = isColossal ? 130 : 88;

  return (
    <g transform={`translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${rotation.toFixed(1)}) scale(${scale.toFixed(3)})`}>
      {showExhaust ? (
        <ExhaustFlame x={0} y={8} scale={isColossal ? 1.55 : 0.92} time={time} length={isColossal ? 200 : 120} />
      ) : null}

      {/* Side boosters for colossal final rocket */}
      {isColossal ? (
        <g>
          {[-1, 1].map((side) => (
            <g key={side} transform={`translate(${side * 48} 0)`}>
              <rect x={-14} y={-235} width={28} height={225} rx={4} fill="#E6EAF2" stroke="#9AA3B5" strokeWidth={2} />
              <polygon points="-14,-235 0,-272 14,-235" fill="#E33B2E" />
              <rect x={-14} y={-105} width={28} height={18} fill="#1E2330" />
              <polygon points="-10,-10 10,-10 14,10 -14,10" fill="#2A3142" />
            </g>
          ))}
        </g>
      ) : null}

      {/* Main fins */}
      <polygon
        points={`${-bodyW / 2},-88 ${-bodyW / 2 - 34},6 ${-bodyW / 2},0`}
        fill={palette.fin}
      />
      <polygon
        points={`${bodyW / 2},-88 ${bodyW / 2 + 34},6 ${bodyW / 2},0`}
        fill={palette.fin}
      />

      {/* Nozzle */}
      <polygon
        points={`${-bodyW * 0.34},-4 ${bodyW * 0.34},-4 ${bodyW * 0.44},16 ${-bodyW * 0.44},16`}
        fill="#2A3142"
      />

      {/* Rocket fuselage */}
      <rect
        x={-bodyW / 2}
        y={-bodyH}
        width={bodyW}
        height={bodyH}
        rx={5}
        fill={palette.body}
      />
      <rect
        x={0}
        y={-bodyH}
        width={bodyW / 2}
        height={bodyH}
        rx={4}
        fill={palette.shade}
        opacity={0.42}
      />

      {/* Dark stage bands */}
      <rect x={-bodyW / 2} y={-bodyH * 0.24} width={bodyW} height={18} fill="#1B2130" />
      <rect x={-bodyW / 2} y={-bodyH * 0.72} width={bodyW} height={isColossal ? 26 : 14} fill="#1B2130" />

      {isColossal ? (
        <g>
          <rect x={-bodyW / 2 + 6} y={-bodyH - 135} width={bodyW - 12} height={135} fill="#EEF1F6" />
          <rect x={-bodyW / 2 + 6} y={-bodyH - 72} width={bodyW - 12} height={16} fill="#1B2130" />
          <circle cx={0} cy={-bodyH - 96} r={14} fill="#1B2130" stroke="#CFD6E4" strokeWidth={3} />
          <path
            d={`M ${-bodyW / 2 + 6} ${-bodyH - 135} Q 0 ${-bodyH - 135 - noseH} ${bodyW / 2 - 6} ${-bodyH - 135} Z`}
            fill="#EEF1F6"
          />
        </g>
      ) : (
        <path
          d={`M ${-bodyW / 2} ${-bodyH} Q 0 ${-bodyH - noseH} ${bodyW / 2} ${-bodyH} Z`}
          fill={palette.nose}
        />
      )}

      {/* Center window / badge */}
      {!isColossal ? (
        <circle
          cx={0}
          cy={-bodyH * 0.78}
          r={13}
          fill="#1D2638"
          stroke="#DCE3F0"
          strokeWidth={3.5}
        />
      ) : null}

      <text
        x={0}
        y={isColossal ? -bodyH * 0.45 : -bodyH * 0.42}
        textAnchor="middle"
        fontFamily={FONT_DISPLAY}
        fontWeight={900}
        fontSize={badge.length > 2 ? 24 : 36}
        fill={palette.badgeText}
      >
        {badge.toUpperCase()}
      </text>
      {isColossal ? (
        <text
          x={0}
          y={-bodyH - 28}
          textAnchor="middle"
          fontFamily={FONT_DISPLAY}
          fontWeight={900}
          fontSize={24}
          fill="#161B26"
        >
          {String(Math.max(1, Number(badge) ? Number(badge) - 1 : 6))}
        </text>
      ) : null}
    </g>
  );
};

type AttemptVisualState = {
  rocketX: number;
  rocketY: number;
  rocketRot: number;
  rocketScale: number;
  rocketVisible: boolean;
  exhaustOn: boolean;
  figX: number;
  figY: number;
  figPose: Pose;
  figRot: number;
  chuteOpen: boolean;
  chuteX: number;
  chuteY: number;
  blastProgress: number;
  blastX: number;
  blastY: number;
  launchSmokeProgress: number;
  trailPoints: Array<{x: number; y: number; r: number; opacity: number}>;
  cameraY: number;
  cameraZoom: number;
  shakeX: number;
  shakeY: number;
  craneDrop: number;
  rightBrace: boolean;
  moonFlash: number;
  activeCountdown: string | null;
  isGo: boolean;
};

const computeAttemptState = (
  attempt: TimedAttempt,
  frame: number,
  fps: number,
  countdownLabels: string[],
  countdownFrames: number[],
): AttemptVisualState => {
  const padY = GROUND_Y - 20;
  const leftPadX = 335;
  const figHomeX = 435;
  const isFinal = attempt.outcome === "breakthrough";
  const isColossal = isFinal;
  const rocketHeight = (isColossal ? 740 : 350) * attempt.scale;

  let rocketX = leftPadX;
  let rocketY = padY;
  let rocketRot = 0;
  let rocketVisible = true;
  let exhaustOn = false;
  let figX = figHomeX;
  let figY = padY;
  let figPose: Pose = "think";
  let figRot = 0;
  let chuteOpen = false;
  let chuteX = leftPadX;
  let chuteY = padY - 200;
  let blastProgress = 0;
  let blastX = leftPadX;
  let blastY = padY;
  let launchSmokeProgress = 0;
  let cameraY = 0;
  let cameraZoom = 1;
  let shakeX = 0;
  let shakeY = 0;
  let craneDrop = 0;
  let rightBrace = false;
  let moonFlash = 0;
  const trailPoints: Array<{x: number; y: number; r: number; opacity: number}> = [];

  const buildP = clamp((frame - attempt.startFrame) / Math.max(1, attempt.buildEndFrame - attempt.startFrame));
  const preLaunch = frame < attempt.launchFrame;
  const flightP = clamp((frame - attempt.launchFrame) / Math.max(1, attempt.eventFrame - attempt.launchFrame));
  const postP = clamp((frame - attempt.eventFrame) / Math.max(1, attempt.endFrame - attempt.eventFrame));
  const recoverP = clamp((frame - attempt.recoverFrame) / Math.max(1, attempt.endFrame - attempt.recoverFrame));

  let activeCountdown: string | null = null;
  let isGo = false;
  if (isFinal && countdownFrames.length === countdownLabels.length) {
    for (let i = countdownFrames.length - 1; i >= 0; i -= 1) {
      if (frame >= countdownFrames[i] && frame <= attempt.launchFrame + 18) {
        activeCountdown = countdownLabels[i];
        isGo = i === countdownLabels.length - 1;
        break;
      }
    }
  }

  // Crane drop animation during assembly of larger rockets
  if (preLaunch && (attempt.scale >= 0.68 || isFinal)) {
    if (buildP < 0.85) {
      craneDrop = Math.sin(clamp(buildP / 0.85) * Math.PI) * 320;
    }
    rocketY = lerp(padY - 240, padY, easeOutCubic(buildP));
  }

  // Riding climb onto rocket before liftoff
  if (preLaunch && attempt.ride && frame >= attempt.buildEndFrame) {
    const climbP = clamp((frame - attempt.buildEndFrame) / Math.max(1, attempt.launchFrame - attempt.buildEndFrame));
    figX = lerp(figHomeX, leftPadX, easeInOutCubic(climbP));
    figY = lerp(padY, padY - rocketHeight + 18, easeInOutCubic(climbP));
    figPose = climbP < 0.72 ? "climb" : "ride";
  } else if (preLaunch) {
    figPose = buildP < 0.6 ? "crouch_tinker" : "think";
    figX = isFinal ? figHomeX + 35 : figHomeX;
  }

  if (!preLaunch) {
    if (attempt.outcome === "crash_low") {
      if (frame < attempt.eventFrame) {
        exhaustOn = true;
        const arc = easeInOutCubic(flightP);
        rocketX = leftPadX - Math.sin(arc * Math.PI) * 145;
        rocketY = padY - Math.sin(arc * Math.PI) * 320;
        rocketRot = -arc * 155;
        figPose = "shock";
        for (let t = 0; t < 8; t += 1) {
          const tp = (t / 8) * flightP;
          trailPoints.push({
            x: leftPadX - Math.sin(tp * Math.PI) * 145,
            y: padY - Math.sin(tp * Math.PI) * 320,
            r: 8 + (1 - tp) * 6,
            opacity: 0.45 * (1 - postP),
          });
        }
      } else {
        rocketVisible = false;
        blastX = leftPadX - 10;
        blastY = padY;
        blastProgress = postP;
        figPose = postP < 0.3 ? "shock" : postP < 0.75 ? "despair" : "stand";
      }
    } else if (attempt.outcome === "crash_mid") {
      if (frame < attempt.eventFrame) {
        exhaustOn = true;
        if (attempt.ride) {
          const p = easeInOutCubic(flightP);
          rocketX = lerp(leftPadX, leftPadX - 540, p);
          rocketY = lerp(padY, -460, p);
          rocketRot = lerp(-18, -58, p);
          figX = rocketX + Math.sin((rocketRot * Math.PI) / 180) * (rocketHeight * 0.85);
          figY = rocketY - Math.cos((rocketRot * Math.PI) / 180) * (rocketHeight * 0.85);
          figPose = "ride";
          figRot = rocketRot * 0.5;
        } else {
          const arc = flightP;
          rocketX = lerp(leftPadX, leftPadX + 195, arc);
          rocketY = padY - Math.sin(arc * Math.PI) * 560;
          rocketRot = lerp(12, 165, arc);
          figPose = "shock";
        }
        for (let t = 0; t < 10; t += 1) {
          const tp = (t / 10) * flightP;
          const tx = attempt.ride
            ? lerp(leftPadX, leftPadX - 540, easeInOutCubic(tp))
            : lerp(leftPadX, leftPadX + 195, tp);
          const ty = attempt.ride
            ? lerp(padY, -460, easeInOutCubic(tp))
            : padY - Math.sin(tp * Math.PI) * 560;
          trailPoints.push({x: tx, y: ty, r: 9, opacity: 0.45 * (1 - postP)});
        }
      } else {
        rocketVisible = false;
        blastX = attempt.ride ? leftPadX + 60 : leftPadX + 195;
        blastY = padY;
        blastProgress = postP;
        if (attempt.ride) {
          figPose = recoverP > 0.35 ? "stand" : "knocked_down";
          figX = figHomeX - 20;
          figY = padY;
        } else {
          figPose = postP < 0.55 ? "shock" : "stand";
        }
      }
    } else if (attempt.outcome === "blast_back") {
      if (frame < attempt.eventFrame) {
        exhaustOn = true;
        const climb = easeOutCubic(flightP);
        rocketX = leftPadX - Math.sin(climb * 2.4) * 90;
        rocketY = lerp(padY, -780, climb);
        rocketRot = -12 * Math.cos(climb * 3);
        cameraY = clamp(rocketY - 620, -980, 0) * (1 - clamp((flightP - 0.85) / 0.15));
        figPose = "stand";
        for (let t = 0; t < 14; t += 1) {
          const tp = (t / 14) * flightP;
          const c = easeOutCubic(tp);
          trailPoints.push({
            x: leftPadX - Math.sin(c * 2.4) * 90,
            y: lerp(padY, -780, c),
            r: 10,
            opacity: 0.5 * (1 - postP),
          });
        }
      } else {
        rocketVisible = false;
        blastX = leftPadX + 80;
        blastY = padY;
        blastProgress = postP;
        const pushBack = Math.sin(Math.min(1, postP * 1.4) * Math.PI);
        figX = figHomeX - pushBack * 55;
        figPose = postP < 0.65 ? "brace" : "stand";
        rightBrace = postP < 0.55;
      }
    } else if (attempt.outcome === "eject_parachute") {
      if (frame < attempt.eventFrame) {
        exhaustOn = true;
        const climb = easeOutCubic(flightP);
        rocketX = lerp(leftPadX, leftPadX + 60, climb);
        rocketY = lerp(padY, -820, climb);
        rocketRot = lerp(0, 28, climb);
        figX = rocketX;
        figY = rocketY - rocketHeight + 20;
        figPose = "ride";
        figRot = rocketRot * 0.5;
        cameraY = clamp(rocketY - 680, -1080, 0);
        for (let t = 0; t < 14; t += 1) {
          const tp = (t / 14) * flightP;
          const c = easeOutCubic(tp);
          trailPoints.push({
            x: lerp(leftPadX, leftPadX + 60, c),
            y: lerp(padY, -820, c),
            r: 10,
            opacity: 0.5,
          });
        }
      } else {
        const dropP = clamp((frame - attempt.eventFrame) / Math.max(1, attempt.recoverFrame - attempt.eventFrame));
        chuteOpen = dropP < 0.96;
        chuteX = lerp(leftPadX + 40, leftPadX + 10, easeInOutCubic(dropP));
        chuteY = lerp(-860, padY - 170, easeInOutCubic(dropP));
        figX = chuteX;
        figY = chuteOpen ? chuteY + 170 : padY;
        figPose = chuteOpen ? "parachute" : "stand";
        // Rocket tumbles behind
        rocketX = lerp(leftPadX + 95, leftPadX + 260, dropP);
        rocketY = lerp(-820, padY, dropP * dropP);
        rocketRot = lerp(35, 165, dropP);
        rocketVisible = dropP < 0.92;
        if (dropP >= 0.82) {
          blastX = leftPadX + 250;
          blastY = padY;
          blastProgress = clamp((dropP - 0.82) / 0.18 + postP * 0.5);
        }
        cameraY = clamp(figY - 820, -1080, 0) * (1 - clamp((dropP - 0.82) / 0.18));
      }
    } else if (attempt.outcome === "near_miss") {
      exhaustOn = true;
      const climb = easeInOutCubic(clamp((frame - attempt.launchFrame) / Math.max(1, attempt.endFrame - attempt.launchFrame)));
      rocketX = leftPadX;
      rocketY = lerp(padY, -1650, climb);
      cameraY = clamp(rocketY - 620, -1120, 0) * Math.sin(climb * Math.PI);
      figPose = "think";
      for (let t = 0; t < 16; t += 1) {
        const tp = (t / 16) * climb;
        trailPoints.push({
          x: leftPadX,
          y: lerp(padY, -1650, easeInOutCubic(tp)),
          r: 12,
          opacity: 0.55 * (1 - climb * 0.6),
        });
      }
    } else if (attempt.outcome === "breakthrough") {
      exhaustOn = true;
      launchSmokeProgress = clamp((frame - attempt.launchFrame) / (fps * 2.2));
      const totalClimb = clamp((frame - attempt.launchFrame) / Math.max(1, attempt.eventFrame - attempt.launchFrame));
      if (totalClimb < 0.72) {
        const up = easeInOutCubic(totalClimb / 0.72);
        rocketX = leftPadX;
        rocketY = lerp(padY, -280, up);
        rocketRot = 0;
        cameraZoom = lerp(1, 0.84, up);
        cameraY = lerp(0, -180, up);
      } else {
        const arc = easeInOutCubic((totalClimb - 0.72) / 0.28);
        rocketX = lerp(leftPadX, MOON_WORLD_X + 18, arc);
        rocketY = lerp(-280, MOON_WORLD_Y + 26, arc);
        rocketRot = lerp(0, -56, arc);
        cameraZoom = 0.84;
        cameraY = -180;
      }
      if (frame >= attempt.eventFrame) {
        moonFlash = Math.sin(Math.min(1, postP * 1.3) * Math.PI);
        exhaustOn = postP < 0.35;
        rocketVisible = postP < 0.65;
      }
      figX = figHomeX + 35;
      figPose = frame >= attempt.eventFrame ? "cheer" : "stand";
      // Exhaust column points
      const segs = 18;
      for (let t = 0; t < segs; t += 1) {
        const tp = (t / segs) * Math.min(1, totalClimb);
        const px = tp < 0.72 ? leftPadX : lerp(leftPadX, MOON_WORLD_X + 18, easeInOutCubic((tp - 0.72) / 0.28));
        const py = tp < 0.72 ? lerp(padY, -280, easeInOutCubic(tp / 0.72)) : lerp(-280, MOON_WORLD_Y + 26, easeInOutCubic((tp - 0.72) / 0.28));
        trailPoints.push({x: px, y: py, r: tp < 0.72 ? 22 : 12, opacity: 0.78});
      }
    }
  }

  // Micro camera shake during impacts
  if (blastProgress > 0 && blastProgress < 0.35) {
    const mag = (1 - blastProgress / 0.35) * 14;
    shakeX = Math.sin(frame * 2.9) * mag;
    shakeY = Math.cos(frame * 3.7) * mag * 0.7;
  }

  return {
    rocketX,
    rocketY,
    rocketRot,
    rocketScale: attempt.scale,
    rocketVisible,
    exhaustOn,
    figX,
    figY,
    figPose,
    figRot,
    chuteOpen,
    chuteX,
    chuteY,
    blastProgress,
    blastX,
    blastY,
    launchSmokeProgress,
    trailPoints,
    cameraY,
    cameraZoom,
    shakeX,
    shakeY,
    craneDrop,
    rightBrace,
    moonFlash,
    activeCountdown,
    isGo,
  };
};

export const RocketLaunchpadScene: React.FC<SceneRenderProps> = ({scene, frame, fps, time, accent}) => {
  const timeline = resolveTimeline(scene);
  const {attempt} = findActiveAttempt(timeline, frame);
  const countdownLabels = scene.countdown_labels ?? ["T-03", "T-02", "T-01", "GO!"];
  const state = computeAttemptState(attempt, frame, fps, countdownLabels, timeline.countdownFrames);
  const skyMood = scene.sky_mood ?? "midnight";

  const rightPadX = 835;
  const padY = GROUND_Y - 18;
  const rightFigPose: Pose = state.rightBrace
    ? "brace"
    : Math.floor(time / 3.2) % 3 === 1
      ? "crouch_tinker"
      : "clipboard";

  const renderActors = (isReflection: boolean): React.ReactNode => (
    <g>
      <GantryTower x={86} topY={220} bottomY={padY} boomLength={268} cableDrop={isReflection ? 0 : state.craneDrop} accent={accent} />

      <HazardPad x={182} y={padY} width={295} />
      <HazardPad x={685} y={padY} width={295} />

      {/* Permanent Perfectionist Giant Rocket */}
      <RocketSprite
        x={rightPadX}
        y={padY}
        scale={1.08}
        rotation={0}
        color="white"
        badge=""
        time={time}
      />

      {/* Right Stickman (Perfectionist) */}
      <StickFigure
        x={646}
        y={padY}
        scale={0.86}
        pose={rightFigPose}
        phase={time}
        blankHead
      />

      {/* Exhaust trail */}
      {state.trailPoints.map((pt, idx) => (
        <circle
          key={idx}
          cx={pt.x}
          cy={pt.y}
          r={pt.r}
          fill="#E8EDF6"
          opacity={pt.opacity * (isReflection ? 0.5 : 0.72)}
        />
      ))}

      {/* Active Left Rocket */}
      {state.rocketVisible ? (
        <RocketSprite
          x={state.rocketX}
          y={state.rocketY}
          scale={state.rocketScale}
          rotation={state.rocketRot}
          color={attempt.color}
          badge={attempt.badge}
          isColossal={attempt.outcome === "breakthrough"}
          showExhaust={state.exhaustOn}
          time={time}
        />
      ) : null}

      {/* Parachute canopy when ejecting */}
      {state.chuteOpen ? (
        <ParachuteCanopy x={state.chuteX} y={state.chuteY} scale={1.0} accent="#E63E31" />
      ) : null}

      {/* Left Stickman (Action Taker) */}
      <StickFigure
        x={state.figX}
        y={state.figY}
        scale={0.86}
        pose={state.figPose}
        rotation={state.figRot}
        phase={time}
        blankHead
      />

      {/* Blast / Launch Smoke */}
      {state.blastProgress > 0 && state.blastProgress < 1 ? (
        <ExplosionBurst
          x={state.blastX}
          y={state.blastY}
          progress={state.blastProgress}
          scale={attempt.outcome === "blast_back" ? 1.55 : 1.05}
        />
      ) : null}
      {state.launchSmokeProgress > 0 && state.launchSmokeProgress < 1 ? (
        <g>
          <SmokeCloud x={210} y={padY} progress={state.launchSmokeProgress} tint="#DCE2ED" spread={1.55} />
          <SmokeCloud x={460} y={padY} progress={state.launchSmokeProgress} tint="#DCE2ED" spread={1.55} />
        </g>
      ) : null}
    </g>
  );

  // Convert world coordinates to screen coordinates for crisp upright labels
  const camTransform = `translate(${(540 + state.shakeX).toFixed(1)} ${(GROUND_Y * (1 - state.cameraZoom) + state.shakeY - state.cameraY).toFixed(1)}) scale(${state.cameraZoom.toFixed(4)}) translate(-540 0)`;
  const toScreenX = (wx: number): number => 540 + (wx - 540) * state.cameraZoom + state.shakeX;
  const toScreenY = (wy: number): number => GROUND_Y * (1 - state.cameraZoom) + wy * state.cameraZoom - state.cameraY + state.shakeY;

  const leftLabelY = toScreenY(state.figY) - 210 * state.cameraZoom;
  const rightLabelY = toScreenY(padY) - 210 * state.cameraZoom;

  return (
    <g>
      <SharedStageDefs skyMood={skyMood} accent={accent} />
      <g transform={camTransform}>
        <AtmosphericBackdrop
          skyMood={skyMood}
          time={time}
          targetLabel={scene.target_label}
          moonFlash={state.moonFlash}
        />
        <ReflectiveFloor reflection={renderActors(true)} />
        {renderActors(false)}
      </g>

      {/* Upright crisp floating labels and countdown */}
      <FloatingActorLabel
        x={toScreenX(state.figX)}
        y={leftLabelY}
        text={scene.left_label}
        accent={accent}
        highlight
      />
      <FloatingActorLabel
        x={toScreenX(646)}
        y={rightLabelY}
        text={scene.right_label}
      />
      {state.activeCountdown ? (
        <CountdownPill
          x={toScreenX(state.figX) + 95}
          y={leftLabelY + 86}
          text={state.activeCountdown}
          isGo={state.isGo}
        />
      ) : null}
    </g>
  );
};
