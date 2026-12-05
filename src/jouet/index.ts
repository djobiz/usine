// Entrée à part pour la mise « jouet » (3D) : la composition Usine (src/index.ts) n'embarque pas three.js, et une panne
// de la 3D ne touche jamais les autres vidéos (fabriquer.py retombe alors sur la mise « plein »).
import React from "react";
import { Composition, registerRoot } from "remotion";
import { Jouet, PropsJ } from "./Jouet";

const FPS = 30;
const Racine: React.FC = () => React.createElement(Composition, {
  id: "Jouet", component: Jouet as any, fps: FPS, width: 1080, height: 1920, durationInFrames: FPS * 30,
  defaultProps: { duree: 30, audio: "", mise: "jouet", scenes: [], theme: { couleur: "#FF9F1C", fond: "#13233A" } } as PropsJ,
  calculateMetadata: ({ props }: any) => ({ durationInFrames: Math.max(30, Math.ceil((props as PropsJ).duree * FPS)) }),
});
registerRoot(Racine);
