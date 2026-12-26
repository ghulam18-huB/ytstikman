import React from "react";
import {AbsoluteFill, Composition, Sequence, useCurrentFrame, useVideoConfig} from "remotion";
import {Caption, FlashCut, Headline, Vignette} from "./Overlays";
import {
  ClimbScene,
  ComfortZoneScene,
  CompoundScene,
  MindsetScene,
  MirrorScene,
  SeedTreeScene,
  SplitRaceScene,
  StaircaseScene,
  WallScene,
} from "./scenes";
import {COLORS, accentFor} from "./theme";
import type {SceneKind, SceneRenderProps, SceneWithFrames, VideoProps} from "./types";

const SCENE_COMPONENTS: Record<SceneKind, React.FC<SceneRenderProps>> = {
  split_race: SplitRaceScene,
  staircase: StaircaseScene,
  wall: WallScene,
  mirror: MirrorScene,
  seed_tree: SeedTreeScene,
  climb: ClimbScene,
  comfort_zone: ComfortZoneScene,
  compound: CompoundScene,
  mindset: MindsetScene,
};

const SceneHost: React.FC<{scene: SceneWithFrames}> = ({scene}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const frames = Math.max(1, scene.frames);
  const SceneComponent = SCENE_COMPONENTS[scene.kind];
  const accent = accentFor(scene);
  const progress = clampProgress(frames <= 1 ? 1 : frame / (frames - 1));
  const time = frame / fps;

  return (
    <AbsoluteFill style={{backgroundColor: COLORS.black, overflow: "hidden"}}>
      <svg
        viewBox="0 0 1080 1920"
        width="100%"
        height="100%"
        style={{position: "absolute", inset: 0, display: "block"}}
      >
        <rect x={0} y={0} width={1080} height={1920} fill={COLORS.black} />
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
      <Headline
        text={scene.headline}
        accent={scene.headline_accent}
        accentColor={accent}
        frame={frame}
        fps={fps}
      />
      <Caption scene={scene} frame={frame} frames={frames} accentColor={accent} />
      <FlashCut frame={frame} />
      <Vignette />
    </AbsoluteFill>
  );
};

const clampProgress = (value: number): number => Math.min(1, Math.max(0, value));

export const MotivationVideo: React.FC<VideoProps> = ({scenes}) => {
  return (
    <AbsoluteFill style={{backgroundColor: COLORS.black}}>
      {scenes.map((scene, index) => (
        <Sequence key={`${scene.kind}-${scene.startFrame}-${index}`} from={scene.startFrame} durationInFrames={scene.frames}>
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
  durationInFrames: 1110,
  episode: 1,
  title: "Dream Big. Act Small.",
  theme: "Action vs Perfectionism",
  scenes: [
    {
      kind: "split_race",
      duration: 10,
      headline: "ONE WAITED FOR PERFECT. ONE JUST STARTED.",
      headline_accent: "JUST STARTED",
      caption: "HE WASN'T MORE TALENTED. HE JUST FINISHED MORE.",
      caption_accent: "FINISHED MORE",
      caption_alt: "WAITING FOR PERFECT IS JUST PROCRASTINATION.",
      caption_alt_accent: "WAITING FOR PERFECT",
      caption_switch: 0.56,
      accent_color: "yellow",
      variant: "painters",
      left_label: "PERFECTIONIST",
      right_label: "ACTION TAKER",
      left_counter: "#1",
      right_counter: "#20",
      startFrame: 0,
      endFrame: 300,
      frames: 300,
    },
    {
      kind: "seed_tree",
      duration: 9,
      headline: "WHAT PEOPLE SEE IS THE RESULT.",
      headline_accent: "THE RESULT",
      caption: "WHAT THEY DON'T SEE IS THE ROOTS.",
      caption_accent: "THE ROOTS",
      accent_color: "green",
      seen_label: "WHAT PEOPLE SEE",
      unseen_label: "WHAT PEOPLE DON'T SEE",
      startFrame: 300,
      endFrame: 570,
      frames: 270,
    },
    {
      kind: "compound",
      duration: 9,
      headline: "1% BETTER. EVERY SINGLE DAY.",
      headline_accent: "1% BETTER",
      caption: "TINY STANDARDS. MASSIVE RESULTS.",
      caption_accent: "MASSIVE RESULTS",
      accent_color: "yellow",
      curve_label: "CONSISTENT DAILY REPS",
      result_label: "37x",
      startFrame: 570,
      endFrame: 840,
      frames: 270,
    },
    {
      kind: "mindset",
      duration: 9,
      headline: "TELL A BIGGER STORY.",
      headline_accent: "BIGGER STORY",
      caption: "THEN LIVE IT EVERY DAY.",
      caption_accent: "LIVE IT",
      accent_color: "blue",
      before_text: "THAT'S NOT ME",
      after_text: "THAT'S ME NOW",
      startFrame: 840,
      endFrame: 1110,
      frames: 270,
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
