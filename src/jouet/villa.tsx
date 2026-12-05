// La villa jouet de Casa Giga : terrasse, maison, piscine, jacuzzi, baby-foot, ping-pong, barbecue, petit but de foot,
// arbres boules, et (option) l'hôtel gris au fond pour la comparaison. Tout piloté par t.
import React from "react";
import { Boite, Boule, C, Cyl, Mat, Panneau, Tache } from "./pieces";

export const T = 0.2;   // hauteur du dessus de la terrasse

const Arbre: React.FC<{ x: number; z: number; s?: number; c?: string }> = ({ x, z, s = 1, c = C.vert }) => (
  <group position={[x, 0, z]} scale={s}>
    <Cyl r={0.14} h={1.2} p={[0, 0.6, 0]} c={C.brun} />
    <Boule r={0.75} p={[0, 1.6, 0]} c={c} />
    <Boule r={0.5} p={[0.45, 1.25, 0.2]} c={c} />
    <Boule r={0.45} p={[-0.4, 1.3, -0.1]} c={c} />
    <Tache r={1} />
  </group>
);

const Transat: React.FC<{ x: number; z: number; c: string; ry?: number }> = ({ x, z, c, ry = 0 }) => (
  <group position={[x, T, z]} rotation={[0, ry, 0]}>
    <Boite s={[0.7, 0.12, 1.6]} p={[0, 0.25, 0]} c={c} r={0.05} />
    <Boite s={[0.7, 0.12, 0.7]} p={[0, 0.48, -0.75]} rot={[0.7, 0, 0]} c={c} r={0.05} />
    <Boite s={[0.6, 0.2, 0.08]} p={[0, 0.1, 0.65]} c="#fff" r={0.03} />
    <Boite s={[0.6, 0.2, 0.08]} p={[0, 0.1, -0.6]} c="#fff" r={0.03} />
  </group>
);

const Fenetre: React.FC<{ p: [number, number, number]; l?: number; h?: number }> = ({ p, l = 1.1, h = 1.0 }) => (
  <group position={p}>
    <Boite s={[l + 0.18, h + 0.18, 0.1]} c="#fff" r={0.06} />
    <Boite s={[l, h, 0.12]} c="#9EE3FF" r={0.05} e={0.12} />
    <Boite s={[0.06, h, 0.14]} c="#fff" r={0.02} />
  </group>
);

export const Hotel: React.FC = () => (
  <group position={[6.5, 0, -11]}>
    <Boite s={[4.2, 9, 4.2]} p={[0, 4.5, 0]} c="#AEB8C8" r={0.2} />
    <Boite s={[4.5, 0.3, 4.5]} p={[0, 9.1, 0]} c="#8C97AA" r={0.1} />
    {Array.from({ length: 6 }, (_, r) => Array.from({ length: 4 }, (_, k) => (
      <Boite key={r * 10 + k} s={[0.6, 0.8, 0.08]} p={[-1.4 + k * 0.93, 1.6 + r * 1.2, 2.11]} c="#5F6E8A" r={0.04} />
    )))}
    <Panneau l={3} h={0.8} p={[0, 8.4, 2.2]} titre="HÔTEL" fond="#56607A" encre="#fff" />
    <Tache r={3.5} />
  </group>
);

export const Villa: React.FC<{ t: number; hotel?: boolean; marque?: string; slogan?: string }> = ({ t, hotel, marque = "CASA GIGA", slogan = "toute la maison pour la bande" }) => {
  const balle = Math.sin(t * 5.2);
  return (
    <group>
      {/* le sol et la terrasse */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><circleGeometry args={[60, 64]} /><Mat c={C.herbe} r={0.9} /></mesh>
      <Boite s={[13, T * 2, 9.4]} p={[0, 0, 0.3]} c={C.creme} r={0.12} />
      {/* la maison */}
      <group position={[0, T, -5.2]}>
        <Boite s={[10, 3.2, 3.6]} p={[0, 1.6, 0]} c={C.corail} r={0.18} />
        <Boite s={[10.6, 0.3, 4.2]} p={[0, 3.3, 0.1]} c="#fff" r={0.12} />
        <Boite s={[5.4, 2.4, 3.2]} p={[-2, 4.6, -0.2]} c={C.orange} r={0.18} />
        <Boite s={[6, 0.3, 3.8]} p={[-2, 5.9, -0.1]} c="#fff" r={0.12} />
        <Fenetre p={[-3.6, 1.9, 1.8]} /><Fenetre p={[-1.6, 1.9, 1.8]} /><Fenetre p={[3.7, 1.9, 1.8]} />
        <Fenetre p={[-3.4, 4.7, 1.4]} l={1.2} /><Fenetre p={[-0.8, 4.7, 1.4]} l={1.2} />
        {/* la porte */}
        <Boite s={[1.2, 2.1, 0.12]} p={[1.5, 1.05, 1.82]} c={C.jaune} r={0.08} />
        <Boule r={0.06} p={[1.9, 1.05, 1.9]} c="#fff" />
        <Panneau l={3.2} h={1.1} p={[2.2, 4.35, 0.6]} titre={marque} sous={slogan} />
        {/* guirlande de fanions */}
        {Array.from({ length: 11 }, (_, k) => (
          <mesh key={k} position={[-4.5 + k * 0.9, 3.0 - Math.sin((k / 10) * Math.PI) * 0.35, 1.95]} rotation={[0, 0, Math.PI]} castShadow>
            <coneGeometry args={[0.16, 0.34, 3]} /><Mat c={[C.jaune, C.ciel, C.rose, C.menthe, C.violet][k % 5]} />
          </mesh>
        ))}
      </group>
      {/* la piscine */}
      <group position={[-1.6, T, 0.2]}>
        <Boite s={[5.4, 0.34, 3.0]} p={[0, 0.1, 0]} c="#fff" r={0.12} />
        <Boite s={[4.8, 0.1, 2.4]} p={[0, 0.22, 0]} c={C.eau} r={0.04} e={0.08} />
        {[[-1.5, -0.6], [0.4, 0.5], [1.6, -0.3], [-0.4, -0.2]].map(([x, z], k) => (
          <Boite key={k} s={[0.7, 0.012, 0.06]} p={[x + Math.sin(t * 1.3 + k) * 0.15, 0.275, z]} c="#C9F3FF" r={0.006} ombre={false} />
        ))}
        {/* la bouée donut */}
        <mesh position={[0.9, 0.32 + Math.sin(t * 2) * 0.03, 0.4]} rotation={[-Math.PI / 2, 0, t * 0.3]} castShadow>
          <torusGeometry args={[0.36, 0.14, 16, 32]} /><Mat c={C.rose} />
        </mesh>
        {/* le canard */}
        <group position={[-1.7, 0.3 + Math.sin(t * 2.4) * 0.02, 0.7]} rotation={[0, 0.6, 0]}>
          <Boule r={0.17} s={[1.2, 0.8, 1]} c={C.jaune} />
          <Boule r={0.11} p={[0.12, 0.17, 0]} c={C.jaune} />
          <Boite s={[0.1, 0.04, 0.08]} p={[0.24, 0.16, 0]} c={C.orange} r={0.015} />
        </group>
      </group>
      <Transat x={-5.4} z={2.6} c={C.jaune} />
      <Transat x={-4.4} z={2.6} c={C.ciel} />
      {/* parasol */}
      <group position={[-4.9, T, 1.4]}>
        <Cyl r={0.04} h={2.3} p={[0, 1.15, 0]} c="#fff" />
        <mesh position={[0, 2.25, 0]} castShadow><coneGeometry args={[1.1, 0.5, 12]} /><Mat c={C.corail} /></mesh>
      </group>
      {/* le jacuzzi */}
      <group position={[2.9, T, -0.4]}>
        <Cyl r={1.05} h={0.6} p={[0, 0.3, 0]} c={C.sable} seg={48} />
        <Cyl r={0.88} h={0.04} p={[0, 0.56, 0]} c="#7FE3FF" seg={48} />
        {Array.from({ length: 9 }, (_, k) => {
          const ph = (t * 0.9 + k * 0.37) % 1;
          return <Boule key={k} r={0.05 + 0.03 * ph} p={[Math.cos(k * 2.4) * 0.6, 0.6 + ph * 0.1, Math.sin(k * 2.4) * 0.6]} c="#fff" ombre={false} />;
        })}
      </group>
      {/* le baby-foot */}
      <group position={[3.7, T, 2.9]} rotation={[0, -0.3, 0]}>
        {[[-0.6, -0.3], [0.6, -0.3], [-0.6, 0.3], [0.6, 0.3]].map(([x, z], k) => <Boite key={k} s={[0.1, 0.6, 0.1]} p={[x, 0.3, z]} c={C.nuit} r={0.03} />)}
        <Boite s={[1.5, 0.3, 0.85]} p={[0, 0.75, 0]} c={C.orange} r={0.06} />
        <Boite s={[1.32, 0.04, 0.68]} p={[0, 0.9, 0]} c={C.vert} r={0.02} ombre={false} />
        {[-0.45, -0.15, 0.15, 0.45].map((x, k) => (
          <group key={k}>
            <Cyl r={0.018} h={1.15} p={[x, 0.98, 0]} rot={[Math.PI / 2, 0, 0]} c="#ddd" />
            {[-0.2, 0, 0.2].map((z, j) => <Boite key={j} s={[0.06, 0.14, 0.05]} p={[x, 0.94, z]} c={k % 2 ? C.corail : C.bleu} r={0.02} />)}
          </group>
        ))}
      </group>
      {/* le ping-pong */}
      <group position={[-3.9, T, 4.1]}>
        {[[-0.85, -0.4], [0.85, -0.4], [-0.85, 0.4], [0.85, 0.4]].map(([x, z], k) => <Boite key={k} s={[0.08, 0.55, 0.08]} p={[x, 0.28, z]} c={C.nuit} r={0.03} />)}
        <Boite s={[2.0, 0.08, 1.1]} p={[0, 0.58, 0]} c={C.bleu} r={0.03} />
        <Boite s={[2.0, 0.01, 0.03]} p={[0, 0.625, 0]} c="#fff" r={0.004} ombre={false} />
        <Boite s={[0.04, 0.16, 1.16]} p={[0, 0.7, 0]} c="#fff" r={0.015} />
        <Boule r={0.045} p={[balle * 0.85, 0.75 + Math.abs(Math.cos(t * 5.2)) * 0.35, Math.sin(t * 3) * 0.2]} c={C.orange} />
      </group>
      {/* le barbecue */}
      <group position={[5.3, T, -1.6]}>
        {[0, 2.1, 4.2].map((a, k) => <Cyl key={k} r={0.035} h={0.7} p={[Math.cos(a) * 0.22, 0.3, Math.sin(a) * 0.22]} rot={[Math.sin(a) * 0.3, 0, -Math.cos(a) * 0.3]} c={C.nuit} />)}
        <mesh position={[0, 0.72, 0]} castShadow><sphereGeometry args={[0.42, 32, 16, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2]} /><Mat c="#D63A3A" /></mesh>
        <Cyl r={0.42} h={0.03} p={[0, 0.73, 0]} c="#333" />
        {[-0.2, 0, 0.2].map((x, k) => <Boite key={k} s={[0.08, 0.07, 0.36]} p={[x, 0.78, 0]} c="#C8553D" r={0.035} />)}
        {Array.from({ length: 5 }, (_, k) => {
          const ph = (t * 0.45 + k / 5) % 1;
          return <mesh key={k} position={[-0.3 * ph + Math.sin(k * 3 + t) * 0.08, 0.95 + ph * 1.3, 0.1 * ph]}><sphereGeometry args={[0.08 + ph * 0.14, 20, 12]} /><meshStandardMaterial color="#F4F4F4" transparent opacity={0.85 * (1 - ph)} depthWrite={false} /></mesh>;
        })}
      </group>
      {/* le petit but de foot sur l'herbe */}
      <group position={[-9, 0, 2.5]} rotation={[0, Math.PI / 2.4, 0]}>
        <Cyl r={0.06} h={1.2} p={[-1.2, 0.6, 0]} c="#fff" /><Cyl r={0.06} h={1.2} p={[1.2, 0.6, 0]} c="#fff" />
        <Cyl r={0.06} h={2.4} p={[0, 1.2, 0]} rot={[0, 0, Math.PI / 2]} c="#fff" />
      </group>
      <Boule r={0.16} p={[-7.6 + Math.sin(t * 1.5) * 0.4, 0.16, 3.6]} c="#fff" />
      {/* arbres */}
      <Arbre x={-7.8} z={-3.5} s={1.2} /><Arbre x={7.6} z={-4.2} s={1.3} c="#4FC36B" /><Arbre x={8.3} z={2.5} />
      <Arbre x={-8.6} z={-0.2} s={0.9} c="#4FC36B" /><Arbre x={-6} z={-7.5} s={1.4} /><Arbre x={6} z={-8} s={1.1} c="#4FC36B" />
      <Arbre x={9.5} z={6} s={1.1} /><Arbre x={-10} z={7} s={1.2} c="#4FC36B" />
      {hotel && <Hotel />}
    </group>
  );
};
