import React from "react";
import { Composition } from "remotion";
import { Casa, CasaProps } from "./Casa";

const FPS = 30;
export const RacineCasa: React.FC = () => (
  <Composition
    id="Casa"
    component={Casa}
    fps={FPS}
    width={1080}
    height={1920}
    durationInFrames={FPS * 20}
    defaultProps={{ duree: 20, audio: "", mise: "prixfond", photos: [], lignes: [], data: {} } as CasaProps}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.max(30, Math.ceil((props as CasaProps).duree * FPS)) })}
  />
);
