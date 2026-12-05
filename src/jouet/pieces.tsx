// Le style « jouet » (repris de djobiz/vie, fabrique/remotion/src/toy3d ; 05/12/2026, essai Casa Giga d'après une vidéo TikTok en 3D jouet) : plastique mat, couleurs chaudes
// saturées, boîtes arrondies, petits bonshommes (corps en gélule, tête ronde, yeux simples). Tout en primitives, aucun
// fichier. Tout est piloté par le temps t passé en props (jamais useFrame), comme src/scene3d/.
import React, { useMemo } from "react";
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";

export const C = {
  corail: "#FF6B5B", orange: "#FF9F1C", jaune: "#FFD23F", ciel: "#5EC8FF", menthe: "#7EE0B5", herbe: "#8CDB6E",
  creme: "#FFF1D6", sable: "#FFD9A0", blanc: "#FFFFFF", marine: "#2D3A6B", rose: "#FF8FB1", violet: "#9B7BFF",
  bleu: "#3D8BFF", vert: "#3DBE6B", brun: "#B9784A", gris: "#B8C4D6", nuit: "#22223B", eau: "#38C6F4",
};

// Le plastique mat des jouets.
export const Mat: React.FC<{ c: string; r?: number; e?: number; o?: number }> = ({ c, r = 0.62, e = 0, o }) => (
  <meshStandardMaterial color={c} roughness={r} metalness={0} emissive={c} emissiveIntensity={e}
    transparent={o !== undefined} opacity={o ?? 1} />
);

const geos = new Map<string, THREE.BufferGeometry>();
const rbox = (w: number, h: number, d: number, r: number) => {
  const k = [w, h, d, r].map((v) => v.toFixed(3)).join("|");
  if (!geos.has(k)) geos.set(k, new RoundedBoxGeometry(w, h, d, 4, Math.min(r, w / 2.01, h / 2.01, d / 2.01)));
  return geos.get(k)!;
};

type V3 = [number, number, number];
// Une boîte arrondie posée : p = centre.
export const Boite: React.FC<{ s: V3; p?: V3; c: string; r?: number; rot?: V3; ombre?: boolean; e?: number }> = ({ s, p = [0, 0, 0], c, r = 0.08, rot, ombre = true, e }) => (
  <mesh geometry={rbox(s[0], s[1], s[2], r)} position={p} rotation={rot} castShadow={ombre} receiveShadow>
    <Mat c={c} e={e} />
  </mesh>
);
export const Boule: React.FC<{ r: number; p?: V3; c: string; s?: V3; ombre?: boolean; e?: number }> = ({ r, p = [0, 0, 0], c, s, ombre = true, e }) => (
  <mesh position={p} scale={s} castShadow={ombre} receiveShadow>
    <sphereGeometry args={[r, 32, 20]} /><Mat c={c} e={e} />
  </mesh>
);
export const Cyl: React.FC<{ r: number; h: number; p?: V3; c: string; rot?: V3; r2?: number; seg?: number; ombre?: boolean }> = ({ r, h, p = [0, 0, 0], c, rot, r2, seg = 40, ombre = true }) => (
  <mesh position={p} rotation={rot} castShadow={ombre} receiveShadow>
    <cylinderGeometry args={[r2 ?? r, r, h, seg]} /><Mat c={c} />
  </mesh>
);
export const Gelule: React.FC<{ r: number; l: number; p?: V3; c: string; rot?: V3 }> = ({ r, l, p = [0, 0, 0], c, rot }) => (
  <mesh position={p} rotation={rot} castShadow receiveShadow>
    <capsuleGeometry args={[r, l, 8, 20]} /><Mat c={c} />
  </mesh>
);
// La tache d'ombre douce sous ce qui touche le sol (ça « pose » les jouets).
const tacheTex = (() => {
  let t: THREE.CanvasTexture | null = null;
  return () => {
    if (t) return t;
    const cv = document.createElement("canvas"); cv.width = cv.height = 128;
    const g = cv.getContext("2d")!;
    const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    gr.addColorStop(0, "rgba(40,20,30,0.45)"); gr.addColorStop(1, "rgba(40,20,30,0)");
    g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
    return (t = new THREE.CanvasTexture(cv));
  };
})();
export const Tache: React.FC<{ r: number; p?: V3; o?: number }> = ({ r, p = [0, 0.005, 0], o = 1 }) => (
  <mesh position={p} rotation={[-Math.PI / 2, 0, 0]} renderOrder={1}>
    <planeGeometry args={[r * 2, r * 2]} />
    <meshBasicMaterial map={tacheTex()} transparent opacity={o} depthWrite={false} />
  </mesh>
);

// ------------------------------------------------------------------ le bonhomme jouet
export type Bras = "bas" | "haut" | "coucou" | "devant" | "hanches" | "un_haut" | "raquette" | "montre";
export type Perso = { x: number; z: number; y?: number; ry?: number; peau?: string; haut: string; bas?: string; cheveux?: string;
  bras?: Bras; saute?: number; casquette?: string; lunettes?: boolean; graine?: number };

const R = THREE.MathUtils.degToRad;
// angles des bras (épaule) : [vers l'avant, vers l'extérieur]
const BRAS: Record<Bras, [V3, V3]> = {
  bas: [[0, 0, 12], [0, 0, 12]],
  haut: [[0, 0, 160], [0, 0, 160]],
  coucou: [[0, 0, 12], [0, 0, 150]],
  un_haut: [[0, 0, 12], [-20, 0, 165]],
  devant: [[-70, 0, 10], [-70, 0, 10]],
  hanches: [[0, 0, 40], [0, 0, 40]],
  raquette: [[0, 0, 15], [-60, 0, 35]],
  montre: [[0, 0, 14], [-15, 0, 100]],   // le présentateur montre l'écran (à sa gauche, la droite de l'image)
};

export const Bonhomme: React.FC<{ p: Perso; t: number; echelle?: number }> = ({ p, t, echelle = 1 }) => {
  const g = p.graine ?? 0;
  const peau = p.peau ?? "#FFD3B0";
  const saut = p.saute ? Math.abs(Math.sin((t + g * 0.37) * Math.PI * (p.saute))) * 0.28 : 0;
  const respire = Math.sin(t * 2.2 + g) * 0.012;
  const [bg, bd] = BRAS[p.bras ?? "bas"];
  const agite = p.bras === "montre" ? Math.sin(t * 3 + g) * 8 : p.bras === "coucou" ? Math.sin(t * 9 + g) * 18 : p.bras === "haut" || p.bras === "un_haut" ? Math.sin(t * 7 + g) * 10 : p.bras === "raquette" ? Math.sin(t * 5 + g) * 25 : Math.sin(t * 1.8 + g) * 3;
  const regard = Math.sin(t * 0.7 + g * 2) * 12;
  const bras = (cote: 1 | -1, a: V3) => (
    <group position={[0.235 * cote, 0.86, 0]} rotation={[R(a[0] + (cote === 1 && p.bras === "raquette" ? agite : 0)), 0, R((a[2] + (cote === 1 || p.bras !== "coucou" ? 0 : 0)) * cote + (cote === 1 ? agite * (p.bras === "coucou" || p.bras === "haut" || p.bras === "un_haut" || p.bras === "montre" ? 1 : 0.3) : (p.bras === "haut" ? -agite : 0)))]}>
      <Gelule r={0.065} l={0.22} p={[0, -0.16, 0]} c={p.haut} />
      <Boule r={0.07} p={[0, -0.33, 0]} c={peau} />
      {cote === 1 && p.bras === "raquette" && <group position={[0, -0.42, 0.02]}><Cyl r={0.12} h={0.03} rot={[Math.PI / 2, 0, 0]} p={[0, -0.08, 0]} c={C.corail} /><Cyl r={0.02} h={0.12} c={C.brun} /></group>}
    </group>
  );
  return (
    <group position={[p.x, (p.y ?? 0) + saut, p.z]} rotation={[0, R(p.ry ?? 0), 0]} scale={echelle}>
      {/* jambes */}
      <Gelule r={0.075} l={0.16} p={[-0.1, 0.16, 0]} c={p.bas ?? C.marine} />
      <Gelule r={0.075} l={0.16} p={[0.1, 0.16, 0]} c={p.bas ?? C.marine} />
      <Boite s={[0.16, 0.08, 0.22]} p={[-0.1, 0.04, 0.03]} c="#fff" r={0.035} />
      <Boite s={[0.16, 0.08, 0.22]} p={[0.1, 0.04, 0.03]} c="#fff" r={0.035} />
      {/* corps */}
      <group position={[0, respire, 0]}>
        <Gelule r={0.22} l={0.3} p={[0, 0.66, 0]} c={p.haut} />
        <Cyl r={0.225} h={0.12} p={[0, 0.42, 0]} c={p.bas ?? C.marine} />
        {bras(-1, bg)}
        {bras(1, bd)}
        {/* tête */}
        <group position={[0, 1.14, 0]} rotation={[0, R(regard), 0]}>
          <Boule r={0.26} c={peau} />
          {/* cheveux : une calotte */}
          <mesh position={[0, 0.03, -0.02]} rotation={[-0.35, 0, 0]} castShadow>
            <sphereGeometry args={[0.275, 32, 16, 0, Math.PI * 2, 0, Math.PI * 0.42]} /><Mat c={p.cheveux ?? "#5A3A22"} />
          </mesh>
          {p.casquette && <>
            <mesh position={[0, 0.06, 0]} castShadow><sphereGeometry args={[0.285, 32, 16, 0, Math.PI * 2, 0, Math.PI * 0.45]} /><Mat c={p.casquette} /></mesh>
            <Boite s={[0.34, 0.035, 0.22]} p={[0, 0.13, 0.26]} c={p.casquette} r={0.015} rot={[0.12, 0, 0]} />
          </>}
          {/* yeux */}
          {[-1, 1].map((k) => (
            <group key={k} position={[0.095 * k, 0.03, 0.235]}>
              <Boule r={0.045} s={[1, 1.25, 0.6]} c="#1E1B2E" ombre={false} />
              <Boule r={0.014} p={[0.012, 0.022, 0.025]} c="#fff" ombre={false} e={0.6} />
            </group>
          ))}
          {/* joues */}
          {[-1, 1].map((k) => <Boule key={k} r={0.045} s={[1.2, 0.7, 0.4]} p={[0.165 * k, -0.06, 0.2]} c="#FF8FA0" ombre={false} />)}
          {/* sourire */}
          <mesh position={[0, -0.085, 0.24]} rotation={[0.25, 0, Math.PI]}><torusGeometry args={[0.045, 0.012, 8, 16, Math.PI]} /><Mat c="#7A2E2E" /></mesh>
          {p.lunettes && [-1, 1].map((k) => (
            <group key={k} position={[0.1 * k, 0.04, 0.245]}>
              <mesh rotation={[Math.PI / 2, 0, 0]}><cylinderGeometry args={[0.068, 0.068, 0.025, 24]} /><Mat c="#3A2A55" r={0.3} /></mesh>
              <mesh position={[0, 0, 0.012]}><torusGeometry args={[0.07, 0.016, 10, 24]} /><Mat c="#FF4F7B" /></mesh>
            </group>
          ))}
        </group>
      </group>
      <Tache r={0.38 - saut * 0.4} p={[0, 0.006 - saut, 0]} o={1 - saut * 2} />
    </group>
  );
};

// Un panneau à texte (texture dessinée avec la police déjà chargée).
export const Panneau: React.FC<{ l: number; h: number; p: V3; rot?: V3; titre: string; sous?: string; fond?: string; encre?: string; cadre?: string }> = ({ l, h, p, rot, titre, sous, fond = C.marine, encre = C.jaune, cadre = "#fff" }) => {
  const tex = useMemo(() => {
    const W = 1024, H = Math.round((1024 * h) / l);
    const cv = document.createElement("canvas"); cv.width = W; cv.height = H;
    const g = cv.getContext("2d")!;
    g.fillStyle = fond; g.fillRect(0, 0, W, H);
    g.textAlign = "center"; g.textBaseline = "middle";
    let fs = H * (sous ? 0.5 : 0.62);
    g.font = `${fs}px Lilita`;
    while (g.measureText(titre).width > W * 0.88) { fs *= 0.95; g.font = `${fs}px Lilita`; }
    g.lineWidth = fs * 0.08; g.strokeStyle = "rgba(0,0,0,.25)"; g.strokeText(titre, W / 2, H * (sous ? 0.4 : 0.52) + fs * 0.05);
    g.fillStyle = encre; g.fillText(titre, W / 2, H * (sous ? 0.4 : 0.52));
    if (sous) { g.font = `${H * 0.17}px Lilita`; g.fillStyle = "#fff"; g.fillText(sous, W / 2, H * 0.78); }
    const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    return t;
  }, [l, h, titre, sous, fond, encre]);
  return (
    <group position={p} rotation={rot}>
      <Boite s={[l + 0.16, h + 0.16, 0.08]} c={cadre} r={0.05} />
      <mesh position={[0, 0, 0.045]}><planeGeometry args={[l, h]} /><meshStandardMaterial map={tex} roughness={0.7} /></mesh>
    </group>
  );
};
