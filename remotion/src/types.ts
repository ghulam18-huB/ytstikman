export type SceneKind =
  | "rocket_launchpad"
  | "tower_skyline"
  | "bridge_canyon"
  | "mountain_ascent";

export type AccentColor = "yellow" | "red" | "blue" | "green";
export type SkyMood = "midnight" | "deep_navy" | "twilight" | "obsidian";
export type AttemptOutcome =
  | "crash_low"
  | "crash_mid"
  | "blast_back"
  | "eject_parachute"
  | "near_miss"
  | "breakthrough";
export type AttemptColor = "red" | "orange" | "green" | "blue" | "white";
export type RightPropStyle =
  | "mega_rocket"
  | "giant_blueprint"
  | "polished_stone"
  | "pristine_gear";

export type AttemptSpec = {
  badge: string;
  outcome: AttemptOutcome;
  ride: boolean;
  scale: number;
  color: AttemptColor;
};

export type TimedAttempt = AttemptSpec & {
  index: number;
  startFrame: number;
  buildEndFrame: number;
  launchFrame: number;
  eventFrame: number;
  recoverFrame: number;
  endFrame: number;
};

export type SceneTimeline = {
  attempts: TimedAttempt[];
  countdownFrames: number[];
};

export type BeatCue = {
  startFrame: number;
  sfx: "none" | "whoosh" | "impact" | "pop" | "tick" | "riser" | "launch";
  gain?: number;
};

export type SceneSpec = {
  kind: SceneKind;
  duration: number;
  left_label: string;
  right_label: string;
  accent_color?: AccentColor;
  sky_mood?: SkyMood;
  right_prop_style?: RightPropStyle;
  attempts: AttemptSpec[];
  countdown_labels?: string[];
  target_label?: string;
  timeline?: SceneTimeline;
};

export type SceneWithFrames = SceneSpec & {
  startFrame: number;
  endFrame: number;
  frames: number;
};

export type VideoProps = {
  width: 1080;
  height: 1920;
  fps: 30;
  durationInFrames: number;
  episode: number;
  title: string;
  theme: string;
  videoType?: "single_continuous";
  scenes: SceneWithFrames[];
  beats?: BeatCue[];
};

export type SceneRenderProps = {
  scene: SceneWithFrames;
  frame: number;
  frames: number;
  fps: number;
  progress: number;
  time: number;
  accent: string;
};
