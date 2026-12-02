import React from "react";
import { Composition } from "remotion";
import { Usine, Props } from "./Usine";

const FPS = 30;

export const Racine: React.FC = () => (
  <Composition
    id="Usine"
    component={Usine}
    fps={FPS}
    width={1080}
    height={1920}
    durationInFrames={FPS * 30}
    defaultProps={{ duree: 30, audio: "", mise: "plein", scenes: [], theme: { couleur: "#FFD400", fond: "#111111" } } as Props}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.max(30, Math.ceil((props as Props).duree * FPS)) })}
  />
);
