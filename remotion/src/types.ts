export type SceneKind =
  | "split_race"
  | "staircase"
  | "wall"
  | "mirror"
  | "seed_tree"
  | "climb"
  | "comfort_zone"
  | "compound"
  | "mindset";

export type AccentColor = "yellow" | "red" | "blue" | "green";

export type SceneSpec = {
  kind: SceneKind;
  duration: number;
  headline: string;
  headline_accent: string;
  caption: string;
  caption_accent: string;
  caption_alt?: string;
  caption_alt_accent?: string;
  caption_switch?: number;
  accent_color?: AccentColor;
  variant?: "painters" | "pullups";
  left_label?: string;
  right_label?: string;
  left_counter?: string;
  right_counter?: string;
  step_labels?: string[];
  obstacle_label?: string;
  goal_label?: string;
  mirror_label?: string;
  seen_label?: string;
  unseen_label?: string;
  slip_label?: string;
  comfort_label?: string;
  risk_label?: string;
  plant_label?: string;
  curve_label?: string;
  result_label?: string;
  before_text?: string;
  after_text?: string;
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
  scenes: SceneWithFrames[];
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
