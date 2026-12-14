// La mise « jouet » (05/12/2026) : la 3D jouet de Casa Giga pilotée par la fiche, scène par scène, mêlée aux vrais médias.
// Chaque scène a un `plan` : un décor de la villa jouet (villa, bande, maison, fete, hotel, piscine, jacuzzi, barbecue,
// pingpong, babyfoot, foot, principe, fin), `ecran` (un bonhomme présentateur devant un écran géant qui passe la vraie
// vidéo Pexels ou la vraie photo de l'annonce) ou `photo` (le vrai média plein cadre, un bonhomme surgit dans le coin).
// Par-dessus : l'étiquette arrondie, le chiffre géant, les cartes de comparaison, le compte à rebours, les sous-titres.
// Tout est piloté par le temps (jamais useFrame), rendu avec --gl=swangle (sans carte graphique).
import React, { useEffect, useMemo, useState } from "react";
import {
  AbsoluteFill, Audio, Img, Loop, OffthreadVideo, Sequence, continueRender, delayRender, interpolate, spring, staticFile,
  useCurrentFrame, useVideoConfig,
} from "remotion";
import { ThreeCanvas, useOffthreadVideoTexture } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import * as THREE from "three";
import { Bonhomme, Boite, C, Cyl, Perso } from "./pieces";
import { T, Villa } from "./villa";

export type Mot = { t: string; d: number; f: number };
export type Media = { type: "video" | "image"; src: string; vdur?: number };
export type SceneJ = {
  debut: number; mots: Mot[]; media?: Media; plan?: string; gros?: string; sous?: string; etiquette?: string;
  comparer?: string[]; bulle?: string; chrono?: { d: number; f: number };
};
export type PropsJ = {
  duree: number; audio: string; mise: string; scenes: SceneJ[]; theme: { couleur: string; fond: string };
  etiquette?: string; marque?: string; slogan?: string;
  quiz?: { question: string; choix: string[]; bonne: number; chrono_debut: number; chrono_fin: number };
};

const W = 1080, H = 1920;
const POL = "Lilita";
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const contour = (px: number, c = "#2A1638") => ({ WebkitTextStroke: `${px}px ${c}`, paintOrder: "stroke" as const });

// ------------------------------------------------------------------ les plans (caméra qui glisse pendant la scène)
type Cam = { cible: number[]; az: number[]; d: number[]; h: number[]; fov?: number };
const PLANS: Record<string, { cam: Cam; fete?: boolean; hotel?: boolean }> = {
  villa: { cam: { cible: [-0.3, 1.2, -0.8], az: [-14, 2], d: [20, 17], h: [8, 6.5], fov: 44 } },
  bande: { cam: { cible: [0.4, 1.35, 3.2], az: [-10, 6], d: [6.4, 5.6], h: [0.7, 0.5], fov: 44 } },
  maison: { cam: { cible: [1.2, 3.2, -4.8], az: [-12, 2], d: [10, 7.2], h: [-0.6, -0.4], fov: 46 } },
  fete: { fete: true, cam: { cible: [0.3, 0.9, 3.0], az: [18, -8], d: [5.4, 4.6], h: [1.4, 1.0], fov: 44 } },
  hotel: { hotel: true, cam: { cible: [3.5, 3.2, -6], az: [-6, 4], d: [17, 15.5], h: [2.6, 3.4], fov: 50 } },
  piscine: { cam: { cible: [-1.6, 0.6, 0.2], az: [-32, -14], d: [5.6, 4.8], h: [2.6, 2.2], fov: 44 } },
  jacuzzi: { cam: { cible: [2.9, 0.7, -0.4], az: [-22, -6], d: [4.6, 3.9], h: [2.2, 1.8], fov: 44 } },
  barbecue: { cam: { cible: [5.3, 1.1, -1.2], az: [-24, -8], d: [3.4, 3.0], h: [0.7, 0.6], fov: 44 } },
  pingpong: { cam: { cible: [-4.0, 1.0, 4.1], az: [58, 70], d: [6.0, 5.2], h: [1.9, 1.6], fov: 46 } },
  babyfoot: { cam: { cible: [3.7, 1.0, 2.9], az: [22, 38], d: [4.0, 3.3], h: [1.7, 1.4], fov: 44 } },
  foot: { cam: { cible: [-7.6, 0.8, 3.4], az: [-40, -20], d: [6.5, 5.5], h: [2.0, 1.6], fov: 46 } },
  principe: { cam: { cible: [0, 0.4, 0.2], az: [25, 55], d: [10, 9.2], h: [11, 10], fov: 46 } },
  fin: { fete: true, cam: { cible: [0, 1.6, -0.5], az: [-4, 6], d: [10, 13.5], h: [2.2, 4.2], fov: 46 } },
  ecran: { cam: { cible: [0.1, 2.35, 7], az: [-7, 5], d: [10.4, 9.6], h: [0.3, 0.15], fov: 44 } },
};
export const PLANS_CONNUS = [...Object.keys(PLANS), "photo"];

const ease = (k: number) => (k < 0.5 ? 4 * k * k * k : 1 - (-2 * k + 2) ** 3 / 2);
const Camera: React.FC<{ c: Cam; k: number }> = ({ c, k }) => {
  const { camera } = useThree();
  const e = ease(Math.min(1, Math.max(0, k)));
  const az = THREE.MathUtils.degToRad(c.az[0] + (c.az[1] - c.az[0]) * e);
  const d = c.d[0] + (c.d[1] - c.d[0]) * e, h = c.h[0] + (c.h[1] - c.h[0]) * e;
  camera.position.set(c.cible[0] + Math.sin(az) * d, c.cible[1] + h, c.cible[2] + Math.cos(az) * d);
  camera.lookAt(c.cible[0], c.cible[1], c.cible[2]);
  const pc = camera as THREE.PerspectiveCamera;
  pc.fov = c.fov ?? 44; pc.updateProjectionMatrix();
  return null;
};

// ------------------------------------------------------------------ les potes
const COUL = [C.corail, C.ciel, C.jaune, C.menthe, C.violet, C.orange, C.rose, C.bleu, "#FF5E9A", C.vert];
const CHEV = ["#5A3A22", "#2B2B2B", "#E8B04B", "#8A4B2A", "#C0392B", "#3B2A1A"];
const PEAU = ["#FFD3B0", "#F2B98E", "#C98E62", "#FFE0C4", "#9A6B4A"];
type P0 = Omit<Perso, "haut"> & { haut?: string; groupe: "centre" | "jeu" | "eau" | "autre" };
const BASE: P0[] = [
  { x: 2.45, z: -0.75, y: T - 0.3, ry: 40, groupe: "eau", bras: "hanches" },
  { x: 3.4, z: -0.6, y: T - 0.3, ry: -40, groupe: "eau", bras: "un_haut" },
  { x: 2.9, z: 0.05, y: T - 0.3, ry: 180, groupe: "eau" },
  { x: -2.6, z: -0.1, y: T - 0.42, ry: 20, groupe: "eau", bras: "coucou" },
  { x: -0.9, z: 0.6, y: T - 0.42, ry: -20, groupe: "eau", bras: "haut" },
  { x: -5.25, z: 4.1, y: T, ry: 90, groupe: "jeu", bras: "raquette" },
  { x: -2.55, z: 4.1, y: T, ry: -90, groupe: "jeu", bras: "raquette" },
  { x: 3.45, z: 2.15, y: T, ry: -17, groupe: "jeu", bras: "devant" },
  { x: 3.95, z: 3.65, y: T, ry: 163, groupe: "jeu", bras: "devant" },
  { x: 6.05, z: -1.25, y: T, ry: -75, groupe: "jeu", bras: "devant", casquette: "#fff" },
  { x: -6.0, z: 1.3, y: T, ry: 60, groupe: "autre", bras: "hanches", lunettes: true },
  { x: -5.6, z: 0.2, y: T, ry: 20, groupe: "autre" },
  { x: -0.9, z: 3.2, y: T, ry: 10, groupe: "centre", bras: "coucou" },
  { x: -0.1, z: 3.55, y: T, ry: 0, groupe: "centre", lunettes: true },
  { x: 0.75, z: 3.15, y: T, ry: -8, groupe: "centre", bras: "hanches", casquette: C.orange },
  { x: 1.55, z: 3.6, y: T, ry: -15, groupe: "centre" },
  { x: 2.3, z: 3.2, y: T, ry: -25, groupe: "centre", bras: "hanches" },
  { x: -8.0, z: 3.3, y: 0, ry: 50, groupe: "autre", bras: "haut" },
  { x: -6.9, z: 4.4, y: 0, ry: -120, groupe: "autre" },
  { x: 1.5, z: -3.0, y: T, ry: 0, groupe: "autre", bras: "coucou" },
];
const POTES: (Perso & { groupe: string })[] = BASE.map((b, k) => ({
  ...b, haut: b.haut ?? COUL[k % COUL.length], cheveux: CHEV[(k * 7) % CHEV.length], peau: PEAU[(k * 3) % PEAU.length],
  bas: [C.marine, "#4A5BD4", "#fff", C.nuit][(k * 5) % 4], graine: k,
}));
// le présentateur, c'est Julien : toujours sa casquette noire (Julien, 14/12/2026, spec CasaGiga « Julien dans les vidéos »)
const PRESENTATEUR: Perso = { x: 0, z: 0, haut: C.corail, bas: C.marine, cheveux: "#2B2B2B", peau: "#F2B98E", casquette: "#111111", graine: 3 };

// ------------------------------------------------------------------ l'écran géant (le vrai média dans le décor)
const couvrir = (tex: THREE.Texture, ia: number, ea: number) => {   // « object-fit: cover » sur la texture
  tex.repeat.set(1, 1); tex.offset.set(0, 0);
  if (ia > ea) { tex.repeat.x = ea / ia; tex.offset.x = (1 - tex.repeat.x) / 2; }
  else { tex.repeat.y = ia / ea; tex.offset.y = (1 - tex.repeat.y) / 2; }
  tex.colorSpace = THREE.SRGBColorSpace; tex.needsUpdate = true;
};
// Le canevas de Remotion ne se redessine qu'au changement d'image : quand une texture arrive après coup, on redessine
// nous-mêmes (advance) avant de rendre la main, sinon l'écran reste vide.
const useRedessin = (tex: THREE.Texture | null, parImage: boolean) => {
  const advance = useThree((s) => s.advance);
  const frame = useCurrentFrame();
  const attente = React.useRef<number | null>(null);
  const [premiere] = useState(() => delayRender("texture de l'écran"));
  React.useLayoutEffect(() => {
    if (!parImage) return;
    const h = delayRender("redessin de l'écran " + frame);
    attente.current = h;
    const secours = setTimeout(() => { if (attente.current === h) { advance(performance.now()); continueRender(h); attente.current = null; } }, 4000);
    return () => { clearTimeout(secours); if (attente.current === h) { continueRender(h); attente.current = null; } };
  }, [frame]);
  useEffect(() => {
    if (!tex) return;
    advance(performance.now());
    continueRender(premiere);
    if (attente.current !== null) { continueRender(attente.current); attente.current = null; }
  }, [tex]);
};
const TexImage: React.FC<{ src: string; l: number; h: number }> = ({ src, l, h }) => {
  const [tex, setTex] = useState<THREE.Texture | null>(null);
  useEffect(() => {
    new THREE.TextureLoader().load(staticFile(src), (t) => {
      couvrir(t, (t.image as HTMLImageElement).width / (t.image as HTMLImageElement).height, l / h);
      setTex(t);
    }, undefined, (e) => { console.error("ECHEC TEXTURE", src, String(e)); setTex(new THREE.Texture()); });
  }, [src]);
  useRedessin(tex, false);
  return tex ? <meshBasicMaterial key="tex" map={tex} color="#ffffff" toneMapped={false} /> : <meshBasicMaterial key="attente" color="#222" />;
};
const TexVideo: React.FC<{ src: string; l: number; h: number }> = ({ src, l, h }) => {
  const tex = useOffthreadVideoTexture({ src: staticFile(src) });
  useMemo(() => { if (tex) couvrir(tex, 1080 / 1920, l / h); }, [tex]);
  useRedessin(tex, true);
  return tex ? <meshBasicMaterial key="tex" map={tex} color="#ffffff" toneMapped={false} /> : <meshBasicMaterial key="attente" color="#222" />;
};
// Vidéo (portrait) : un téléphone géant ; photo : un grand écran 4:5 sur pied.
const Ecran: React.FC<{ m?: Media; t: number }> = ({ m, t }) => {
  const video = m?.type === "video";
  const l = video ? 2.3 : 3.0, h = video ? 4.09 : 3.75;
  const bas = 0.55;
  return (
    <group position={[0.35, 0, 7]} rotation={[0, -0.12, 0]}>
      {!video && <><Cyl r={0.09} h={bas + 0.3} p={[0, (bas + 0.3) / 2, -0.1]} c={C.nuit} /><Boite s={[1.4, 0.12, 0.8]} p={[0, 0.06, -0.1]} c={C.nuit} r={0.05} /></>}
      {video && <Boite s={[1.2, bas + 0.1, 0.5]} p={[0, (bas + 0.1) / 2, -0.15]} c={C.jaune} r={0.12} />}
      <group position={[0, bas + h / 2 + 0.15, 0]}>
        <Boite s={[l + 0.3, h + 0.3, 0.22]} c={video ? C.nuit : "#1E1B2E"} r={video ? 0.28 : 0.12} />
        <mesh position={[0, 0, 0.115]}>
          <planeGeometry args={[l, h]} />
          {m ? (video ? <TexVideo src={m.src} l={l} h={h} /> : <TexImage src={m.src} l={l} h={h} />) : <meshBasicMaterial color="#333" />}
        </mesh>
        {video && <Boite s={[0.5, 0.08, 0.04]} p={[0, h / 2 + 0.07, 0.12]} c="#333" r={0.02} ombre={false} />}
      </group>
    </group>
  );
};

// ------------------------------------------------------------------ une scène 3D (décor de la villa ou écran)
const Monde: React.FC<{ s: SceneJ; t: number; k: number; P: PropsJ; t0Potes: number }> = ({ s, t, k, P, t0Potes }) => {
  const { fps } = useVideoConfig();
  const nom = PLANS[s.plan ?? ""] ? s.plan! : "villa";
  const pl = PLANS[nom];
  const ecran = nom === "ecran";
  const pop = spring({ frame: Math.max(0, (t - s.debut) * fps - 4), fps, config: { damping: 9, stiffness: 170, mass: 0.7 } });
  return (
    <ThreeCanvas width={W} height={H} shadows flat gl={{ antialias: true, preserveDrawingBuffer: true }} camera={{ fov: 44, near: 0.1, far: 120 }}>
      <color attach="background" args={["#7FD4FF"]} />
      <fog attach="fog" args={["#BDE9FF", 30, 75]} />
      <Camera c={pl.cam} k={k} />
      <hemisphereLight args={["#FFFFFF", "#FFD6A8", 1.45]} />
      <ambientLight intensity={0.35} />
      <directionalLight position={[7, 14, 9]} intensity={1.9} color="#FFF4E2" castShadow
        shadow-mapSize-width={2048} shadow-mapSize-height={2048} shadow-camera-left={-14} shadow-camera-right={14}
        shadow-camera-top={14} shadow-camera-bottom={-14} shadow-camera-near={1} shadow-camera-far={45} shadow-bias={-0.0004} shadow-radius={4} />
      <directionalLight position={[-8, 6, 6]} intensity={0.45} color="#CFE8FF" />
      <Villa t={t} hotel={pl.hotel} marque={(P.marque || "Casa Giga").toUpperCase()} slogan={P.slogan || "toute la maison pour la bande"} />
      {POTES.map((q, j) => {
        const e = spring({ frame: (t - t0Potes - j * 0.045) * fps, fps, config: { damping: 9, stiffness: 180, mass: 0.6 } });
        if (e < 0.01) return null;
        const fete = pl.fete && (q.groupe === "centre" || q.groupe === "autre");
        return <Bonhomme key={j} p={fete ? { ...q, saute: 1.6, bras: j % 2 ? "haut" : "un_haut" } : q} t={t} echelle={e} />;
      })}
      {ecran && <>
        <Ecran m={s.media} t={t} />
        <Bonhomme p={{ ...PRESENTATEUR, x: -1.25, z: 8.35, ry: 18, bras: "montre" }} t={t} echelle={1.45 * pop} />
      </>}
    </ThreeCanvas>
  );
};

// ------------------------------------------------------------------ le vrai média plein cadre + un bonhomme dans le coin
const Fond: React.FC<{ m?: Media; len: number; i: number }> = ({ m, len, i }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (!m) return null;
  if (m.type === "video") {
    const v = <OffthreadVideo src={staticFile(m.src)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />;
    const boucle = m.vdur && m.vdur * fps < len ? Math.max(15, Math.floor(m.vdur * fps) - 2) : 0;
    return <AbsoluteFill>{boucle ? <Loop durationInFrames={boucle}>{v}</Loop> : v}</AbsoluteFill>;
  }
  const p = f / Math.max(1, len);
  const x = (i % 2 === 0 ? 1 : -1) * interpolate(p, [0, 1], [-25, 25]);
  return (
    <AbsoluteFill style={{ transform: `scale(${1.06 + 0.14 * p}) translateX(${x}px)` }}>
      <Img src={staticFile(m.src)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
    </AbsoluteFill>
  );
};
const Coin: React.FC<{ t: number; tp: number; i: number }> = ({ t, tp, i }) => {
  const { fps } = useVideoConfig();
  const s = spring({ frame: Math.max(0, tp * fps - 6), fps, config: { damping: 8, stiffness: 160, mass: 0.7 } });
  const droite = i % 2 === 0;
  return (
    <div style={{ position: "absolute", bottom: 0, [droite ? "right" : "left"]: 0, width: 520, height: 760,
      transform: `translateY(${(1 - s) * 500}px)` }}>
      <ThreeCanvas width={520} height={760} flat gl={{ antialias: true, alpha: true, preserveDrawingBuffer: true }}
        camera={{ fov: 30, near: 0.1, far: 50, position: [0, 0.35, 5.3] }}>
        <hemisphereLight args={["#FFFFFF", "#FFD6A8", 1.5]} />
        <ambientLight intensity={0.4} />
        <directionalLight position={[3, 6, 5]} intensity={1.8} color="#FFF4E2" />
        <group position={[0, -1.1, 0]}>
          <Bonhomme p={{ ...PRESENTATEUR, x: 0, z: 0, ry: droite ? -18 : 18, bras: "coucou", haut: i % 3 ? C.violet : C.corail }} t={t} echelle={1.55} />
        </group>
      </ThreeCanvas>
    </div>
  );
};

// ------------------------------------------------------------------ l'habillage
const usePop = (t: number, t0: number, cfg = { damping: 10, stiffness: 220, mass: 0.6 }) => {
  const { fps } = useVideoConfig();
  return t < t0 ? 0 : spring({ frame: (t - t0) * fps, fps, config: cfg });
};
const FONDS = [C.corail, C.ciel, C.violet, C.vert, C.orange, C.bleu];
const Etiquette: React.FC<{ t: number; t0: number; t1: number; txt: string; fond: string; top?: number }> = ({ t, t0, t1, txt, fond, top = 130 }) => {
  const s = usePop(t, t0);
  if (t < t0 || t > t1) return null;
  const o = interpolate(t, [t1 - 0.15, t1], [1, 0], clamp);
  const taille = txt.length > 22 ? 52 : txt.length > 15 ? 60 : 70;
  return (
    <div style={{ position: "absolute", top, width: "100%", display: "flex", justifyContent: "center", opacity: o }}>
      <span style={{ fontFamily: POL, fontSize: taille, color: "#fff", background: fond, padding: "10px 34px 12px", borderRadius: 999,
        border: "7px solid #fff", boxShadow: "0 10px 0 rgba(42,22,56,.25), 0 16px 30px rgba(0,0,0,.18)", transform: `scale(${s}) rotate(-2deg)`,
        letterSpacing: 1, whiteSpace: txt.length > 26 ? "normal" : "nowrap", maxWidth: 940, textAlign: "center", textTransform: "uppercase" }}>{txt}</span>
    </div>
  );
};
const Gros: React.FC<{ t: number; t0: number; t1: number; txt: string; sous?: string; c: string; top?: number }> = ({ t, t0, t1, txt, sous, c, top = 300 }) => {
  const s = usePop(t, t0, { damping: 8, stiffness: 200, mass: 0.7 });
  if (t < t0 || t > t1) return null;
  const o = interpolate(t, [t1 - 0.15, t1], [1, 0], clamp);
  const taille = txt.length <= 3 ? 330 : txt.length <= 5 ? 280 : txt.length <= 9 ? 200 : 140;
  return (
    <div style={{ position: "absolute", top, width: "100%", textAlign: "center", opacity: o, transform: `scale(${s})` }}>
      <div style={{ fontFamily: POL, fontSize: taille, lineHeight: 1, color: c, ...contour(26, "#fff"), filter: "drop-shadow(0 14px 0 rgba(42,22,56,.28))",
        textTransform: "uppercase", padding: "0 30px" }}>{txt}</div>
      {sous && <div style={{ marginTop: 6, display: "inline-block", fontFamily: POL, fontSize: 56, color: C.marine, background: "#fff", padding: "6px 30px",
        borderRadius: 26, boxShadow: "0 8px 0 rgba(42,22,56,.2)", textTransform: "uppercase" }}>{sous}</div>}
    </div>
  );
};
const Comparer: React.FC<{ t: number; t0: number; t1: number; c: string[]; sous?: string }> = ({ t, t0, t1, c, sous }) => {
  const a = usePop(t, t0 + 0.4), b = usePop(t, t0 + 1.6);
  if (t < t0 || t > t1) return null;
  const carte = (s: number, titre: string, prix: string, fond: string, encre: string) => (
    <div style={{ transform: `scale(${s})`, background: "#fff", borderRadius: 40, padding: "20px 26px 24px", width: 430, textAlign: "center",
      boxShadow: "0 12px 0 rgba(42,22,56,.22)", border: `8px solid ${fond}` }}>
      <div style={{ fontFamily: POL, fontSize: 48, color: "#fff", background: fond, borderRadius: 999, padding: "4px 0 8px", textTransform: "uppercase" }}>{titre}</div>
      <div style={{ fontFamily: POL, fontSize: prix.length > 6 ? 100 : 140, lineHeight: 1.1, color: encre, whiteSpace: "nowrap" }}>{prix}</div>
      {sous && <div style={{ fontFamily: POL, fontSize: 40, color: C.marine }}>{sous}</div>}
    </div>
  );
  return (
    <div style={{ position: "absolute", top: 250, width: "100%", display: "flex", justifyContent: "center", gap: 36 }}>
      {carte(a, c[0] ?? "", c[1] ?? "", C.vert, C.vert)}
      {carte(b, c[2] ?? "", c[3] ?? "", "#7D879C", C.corail)}
    </div>
  );
};
// Le compte à rebours (scène avec `chrono`, ou le jeu `quiz`) : les chiffres géants, un par seconde.
const Rebours: React.FC<{ t: number; d: number; f: number }> = ({ t, d, f }) => {
  if (t < d || t >= f) return null;
  const n = Math.ceil(f - t);
  const t0 = f - n;
  return <Gros key={n} t={t} t0={t0} t1={t0 + 1.02} txt={String(n)} c={C.jaune} top={560} />;
};
const Bulle: React.FC<{ t: number; t0: number; t1: number; txt: string }> = ({ t, t0, t1, txt }) => {
  const s = usePop(t, t0);
  if (t < t0 || t > t1) return null;
  return (
    <div style={{ position: "absolute", top: 1010, left: 120, right: 120, transform: `scale(${s}) rotate(2deg)` }}>
      <div style={{ background: "#fff", borderRadius: 40, padding: "26px 36px", boxShadow: "0 10px 0 rgba(42,22,56,.22)", display: "flex", alignItems: "center", gap: 24 }}>
        <div style={{ width: 86, height: 86, borderRadius: 43, background: C.corail, flexShrink: 0 }} />
        <div style={{ fontFamily: POL, fontSize: 54, color: C.marine, lineHeight: 1.05 }}>{txt}<span style={{ color: C.corail, opacity: Math.floor(t * 3) % 2 }}>|</span></div>
      </div>
    </div>
  );
};
const Quiz: React.FC<{ t: number; q: NonNullable<PropsJ["quiz"]> }> = ({ t, q }) => {
  const { fps } = useVideoConfig();
  if (t < q.chrono_debut - 2.5) return null;
  const revele = t >= q.chrono_fin;
  const lettres = ["A", "B", "C", "D"];
  return (
    <div style={{ position: "absolute", top: 760, left: 90, right: 90, display: "flex", flexDirection: "column", gap: 22 }}>
      {q.choix.map((c, k) => {
        const s = spring({ frame: (t - (q.chrono_debut - 2.5)) * fps - k * 5, fps, config: { damping: 12 } });
        const bon = k === q.bonne;
        return (
          <div key={k} style={{ transform: `scale(${s * (revele && bon ? 1.06 : 1)})`, background: revele ? (bon ? C.vert : "#fff") : "#fff",
            opacity: revele && !bon ? 0.55 : 1, borderRadius: 999, padding: "16px 34px", border: `7px solid ${revele && bon ? "#fff" : C.marine}`,
            boxShadow: "0 10px 0 rgba(42,22,56,.22)", fontFamily: POL, fontSize: 56, color: revele && bon ? "#fff" : C.marine, display: "flex", gap: 22, alignItems: "center" }}>
            <span style={{ background: FONDS[k], color: "#fff", borderRadius: 999, padding: "0 20px" }}>{lettres[k]}</span><span>{c}</span>
          </div>
        );
      })}
    </div>
  );
};
const Logo: React.FC<{ t: number; t0: number; marque: string; slogan: string }> = ({ t, t0, marque, slogan }) => {
  const s = usePop(t, t0 + 0.2, { damping: 9, stiffness: 160, mass: 0.8 });
  const [a, ...b] = marque.split(" ");
  return (
    <div style={{ position: "absolute", top: 300, width: "100%", display: "flex", justifyContent: "center" }}>
      <div style={{ transform: `scale(${s}) rotate(-3deg)`, background: "#fff", borderRadius: 60, padding: "30px 60px 36px", textAlign: "center",
        boxShadow: "0 16px 0 rgba(42,22,56,.25)", border: `10px solid ${C.jaune}` }}>
        <div style={{ fontFamily: POL, fontSize: 170, lineHeight: 1, color: C.corail }}>{a} <span style={{ color: C.orange }}>{b.join(" ")}</span></div>
        <div style={{ fontFamily: POL, fontSize: 52, color: C.marine, marginTop: 10 }}>{slogan}</div>
      </div>
    </div>
  );
};

// Sous-titres : trois mots au plus, coupés à la ponctuation ; le mot dit est surligné.
type Groupe = { mots: Mot[]; d: number; f: number };
const grouper = (scenes: SceneJ[]): Groupe[] => {
  const m: Mot[] = [];
  for (const x of scenes.flatMap((s) => s.mots)) {
    if (/^[?:!;»«]$/.test(x.t) && m.length) m[m.length - 1] = { ...m[m.length - 1], t: m[m.length - 1].t + " " + x.t, f: x.f };
    else m.push({ ...x });
  }
  const gs: Groupe[] = [];
  let cur: Mot[] = [];
  for (const x of m) {
    if (cur.length && x.d - cur[cur.length - 1].f > 0.35) { gs.push({ mots: cur, d: cur[0].d, f: cur[cur.length - 1].f }); cur = []; }
    cur.push(x);
    if (/[.,?:!…]$/.test(x.t) || cur.length >= 3 || cur.map((y) => y.t).join(" ").length > 16) { gs.push({ mots: cur, d: cur[0].d, f: x.f }); cur = []; }
  }
  if (cur.length) gs.push({ mots: cur, d: cur[0].d, f: cur[cur.length - 1].f });
  return gs;
};
const SousTitres: React.FC<{ scenes: SceneJ[]; t: number; top: number; couleur: string }> = ({ scenes, t, top, couleur }) => {
  const gs = useMemo(() => grouper(scenes), [scenes]);
  let g: Groupe | null = null, k = -1;
  for (let i = 0; i < gs.length; i++) if (gs[i].d <= t + 0.03) { g = gs[i]; k = i; }
  const s = usePop(t, g?.d ?? 0, { damping: 12, stiffness: 320, mass: 0.5 });
  if (!g) return null;
  const suiv = gs[k + 1];
  if (t > g.f + 0.5 && (!suiv || t < suiv.d)) return null;
  const txt = g.mots.map((m) => m.t).join(" ");
  return (
    <div style={{ position: "absolute", top, width: "100%", textAlign: "center", padding: "0 50px", boxSizing: "border-box", transform: `scale(${0.75 + 0.25 * s})` }}>
      <span style={{ fontFamily: POL, fontSize: txt.length > 15 ? 84 : 100, lineHeight: 1.1, textTransform: "uppercase", filter: "drop-shadow(0 6px 0 rgba(42,22,56,.35))" }}>
        {g.mots.map((m, j) => (
          <span key={j} style={{ color: t >= m.d - 0.02 && (t < m.f + 0.05 || j === g!.mots.length - 1) ? couleur : "#fff", ...contour(16) }}>{m.t}{j < g!.mots.length - 1 ? " " : ""}</span>
        ))}
      </span>
    </div>
  );
};

// ------------------------------------------------------------------ la scène (un plan) et la vidéo entière
const Scene: React.FC<{ s: SceneJ; i: number; len: number; P: PropsJ; t0Potes: number }> = ({ s, i, len, P, t0Potes }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const tp = f / fps, t = s.debut + tp;
  const photo = s.plan === "photo";
  return (
    <AbsoluteFill>
      {photo ? <>
        <Fond m={s.media} len={len} i={i} />
        <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,.25) 0%, rgba(0,0,0,0) 22%, rgba(0,0,0,0) 60%, rgba(0,0,0,.35) 100%)" }} />
        <Coin t={t} tp={tp} i={i} />
      </> : <Monde s={s} t={t} k={f / Math.max(1, len)} P={P} t0Potes={t0Potes} />}
    </AbsoluteFill>
  );
};

export const Jouet: React.FC<PropsJ> = (P) => {
  const f = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const [pret, setPret] = useState(false);
  const [poignee] = useState(() => delayRender("police Lilita"));
  useEffect(() => {
    new FontFace(POL, `url(${staticFile("polices/lilita.woff2")})`).load()
      .then((x) => { (document.fonts as any).add(x); setPret(true); continueRender(poignee); })
      .catch(() => { setPret(true); continueRender(poignee); });
  }, [poignee]);
  const t = f / fps;
  const couleur = C.orange;
  const sc = P.scenes;
  const fins = sc.map((s, i) => (i + 1 < sc.length ? sc[i + 1].debut : P.duree));
  const k = Math.max(0, sc.findIndex((s, i) => t >= s.debut && t < fins[i]));
  const cur = sc[k] ?? sc[0];
  const fin = fins[k] ?? P.duree;
  const vraiMedia = cur && (cur.plan === "photo" || cur.plan === "ecran");
  const marque = P.marque ?? "Casa Giga";
  // les potes arrivent avec la première scène de la villa
  const t0Potes = (sc.find((s) => s.plan !== "photo" && s.plan !== "ecran")?.debut ?? 0) + 0.5;
  return (
    <AbsoluteFill style={{ background: "#7FD4FF" }}>
      {pret && sc.map((s, i) => {
        const de = Math.round(s.debut * fps);
        const len = Math.max(1, Math.round(fins[i] * fps) - de);
        return <Sequence key={i} from={de} durationInFrames={len} layout="none"><Scene s={s} i={i} len={len} P={P} t0Potes={t0Potes} /></Sequence>;
      })}
      {pret && cur && <>
        {(cur.etiquette || (k === 0 && P.etiquette)) && <Etiquette t={t} t0={cur.debut + 0.1} t1={fin} txt={(cur.etiquette || P.etiquette)!} fond={FONDS[k % FONDS.length]} />}
        {cur.plan === "fin" && <Logo t={t} t0={cur.debut} marque={marque} slogan={cur.sous ?? P.slogan ?? "La maison entière, pour toute la bande"} />}
        {cur.gros && <Gros t={t} t0={cur.debut + 0.15} t1={vraiMedia ? Math.min(fin, cur.debut + 2.8) : (cur.chrono ? cur.chrono.d : fin)} txt={cur.gros}
          sous={cur.plan === "fin" ? undefined : cur.sous} c={[C.corail, C.orange, C.violet, C.vert][k % 4]} top={vraiMedia ? 240 : 300} />}
        {cur.comparer && <Comparer t={t} t0={cur.debut} t1={fin} c={cur.comparer} sous={cur.gros ? undefined : cur.sous} />}
        {cur.chrono && <Rebours t={t} d={cur.chrono.d} f={cur.chrono.f} />}
        {cur.bulle && <Bulle t={t} t0={cur.debut + 1} t1={fin} txt={cur.bulle} />}
        {P.quiz && <Quiz t={t} q={P.quiz} />}
        {P.quiz && <Rebours t={t} d={P.quiz.chrono_debut} f={P.quiz.chrono_fin} />}
        {P.quiz && t >= P.quiz.chrono_debut - 2.5 && t < P.quiz.chrono_fin && <Etiquette t={t} t0={P.quiz.chrono_debut - 2.5} t1={P.quiz.chrono_fin} txt={P.quiz.question} fond={C.violet} top={130} />}
        <SousTitres scenes={sc} t={t} top={cur.plan === "photo" ? 1180 : 1330} couleur={couleur} />
      </>}
      <div style={{ position: "absolute", top: 0, left: 0, height: 10, width: `${(100 * f) / durationInFrames}%`, background: couleur }} />
      {P.audio ? <Audio src={staticFile(P.audio)} /> : null}
    </AbsoluteFill>
  );
};
