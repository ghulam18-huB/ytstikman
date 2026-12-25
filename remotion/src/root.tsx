import React from "react";
import {AbsoluteFill, Composition, Sequence, useCurrentFrame, useVideoConfig} from "remotion";
import {SceneFadeIn, Vignette} from "./Overlays";
import {
  BridgeCanyonScene,
  MountainAscentScene,
  RocketLaunchpadScene,
  TowerSkylineScene,
} from "./scenes";
import {accentFor} from "./theme";
import type {SceneKind, SceneRenderProps, SceneWithFrames, VideoProps} from "./types";

const SCENE_COMPONENTS: Record<SceneKind, React.FC<SceneRenderProps>> = {
  rocket_launchpad: RocketLaunchpadScene,
  tower_skyline: TowerSkylineScene,
  bridge_canyon: BridgeCanyonScene,
  mountain_ascent: MountainAscentScene,
};

const clampProgress = (value: number): number => Math.min(1, Math.max(0, value));

const SceneHost: React.FC<{scene: SceneWithFrames}> = ({scene}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const frames = Math.max(1, scene.frames);
  const SceneComponent = SCENE_COMPONENTS[scene.kind];
  const accent = accentFor(scene);
  const progress = clampProgress(frames <= 1 ? 1 : frame / (frames - 1));
  const time = frame / fps;

  return (
    <AbsoluteFill style={{backgroundColor: "#05070D", overflow: "hidden"}}>
      <svg
        viewBox="0 0 1080 1920"
        width="100%"
        height="100%"
        style={{position: "absolute", inset: 0, display: "block"}}
      >
        <rect x={0} y={0} width={1080} height={1920} fill="#05070D" />
        <SceneComponent
          scene={scene}
          frame={frame}
          frames={frames}
          fps={fps}
          progress={progress}
          time={time}
          accent={accent}
        />
      </svg>
      <SceneFadeIn frame={frame} />
      <Vignette />
    </AbsoluteFill>
  );
};

export const MotivationVideo: React.FC<VideoProps> = ({scenes}) => {
  return (
    <AbsoluteFill style={{backgroundColor: "#05070D"}}>
      {scenes.map((scene, index) => (
        <Sequence
          key={`${scene.kind}-${scene.startFrame}-${index}`}
          from={scene.startFrame}
          durationInFrames={scene.frames}
        >
          <SceneHost scene={scene} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};

export const sampleProps: VideoProps = {
  width: 1080,
  height: 1920,
  fps: 30,
  durationInFrames: 1080,
  episode: 1,
  title: "Action Taker vs Perfectionist",
  theme: "Action vs Perfectionism",
  videoType: "single_continuous",
  scenes: [
    {
      kind: "rocket_launchpad",
      duration: 36,
      left_label: "ACTION TAKER",
      right_label: "PERFECTIONIST",
      accent_color: "yellow",
      sky_mood: "midnight",
      right_prop_style: "mega_rocket",
      attempts: [
        {badge: "1", outcome: "crash_low", ride: false, scale: 0.36, color: "red"},
        {badge: "2", outcome: "crash_mid", ride: false, scale: 0.44, color: "orange"},
        {badge: "3", outcome: "blast_back", ride: false, scale: 0.56, color: "green"},
        {badge: "4", outcome: "crash_mid", ride: true, scale: 0.72, color: "blue"},
        {badge: "5", outcome: "eject_parachute", ride: true, scale: 0.86, color: "white"},
        {badge: "6", outcome: "near_miss", ride: false, scale: 1.02, color: "white"},
        {badge: "7", outcome: "breakthrough", ride: false, scale: 1.38, color: "white"},
      ],
      countdown_labels: ["T-03", "T-02", "T-01", "GO!"],
      startFrame: 0,
      endFrame: 1080,
      frames: 1080,
    },
  ],
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="MotivationVideo"
      component={MotivationVideo}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={sampleProps.durationInFrames}
      defaultProps={sampleProps}
      calculateMetadata={({props}) => ({
        durationInFrames: props.durationInFrames,
        width: props.width,
        height: props.height,
        fps: props.fps,
      })}
    />
  );
};
