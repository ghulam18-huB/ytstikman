import React from "react";
import {AbsoluteFill} from "remotion";

export const SceneFadeIn: React.FC<{frame: number}> = ({frame}) => {
  const opacity = frame < 8 ? (1 - frame / 8) * 0.45 : 0;
  if (opacity <= 0) {
    return null;
  }
  return <AbsoluteFill style={{backgroundColor: "#04060B", opacity, pointerEvents: "none"}} />;
};

export const Vignette: React.FC = () => (
  <AbsoluteFill
    style={{
      pointerEvents: "none",
      background:
        "radial-gradient(ellipse at 50% 42%, rgba(255,255,255,0.03) 0%, rgba(0,0,0,0) 52%, rgba(0,0,0,0.48) 100%)",
    }}
  />
);
