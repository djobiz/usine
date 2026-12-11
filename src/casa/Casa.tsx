// Les formats CasaGiga du 11/12/2026 (spec `djobiz/vie` specs/projet-instagram-casagiga.md §5) : trois mises pensées
// pour la viralité, pilotées par usine/casa.py (voix Edge horodatée, vraies photos des annonces) :
//   prixfond  « Le prix qui fond » : on ajoute des gens, le prix par tête dégringole jusqu'au vrai « à partir de »
//   whatsapp  « Le groupe WhatsApp » : la bande cherche où dormir, la vraie maison tombe dans le fil
//   duel      « La Coupe des CasaGiga » : deux vraies maisons face à face, « commente A ou B »
import React from "react";
import { AbsoluteFill, Audio, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/fonts";

const M = "CasaMontserrat", A = "CasaAnton";
loadFont({ family: M, url: staticFile("polices/montserrat.ttf"), weight: "900" });
loadFont({ family: A, url: staticFile("polices/anton.ttf"), weight: "400" });
const EMO = "'Noto Color Emoji'";

export type Mot = { t: string; d: number; f: number };
export type Ligne = {
  debut: number; fin: number; mots: Mot[];
  // prixfond
  n?: number; ph?: number; final?: boolean;
  // whatsapp
  de?: string; texte?: string; photo?: number; moi?: boolean;
  // duel
  vue?: "les2" | "A" | "B" | "vote"; titre?: string;
};
export type CasaProps = {
  duree: number; audio: string; mise: "prixfond" | "whatsapp" | "duel";
  photos: string[]; lignes: Ligne[]; data: Record<string, any>; accroche?: string;
};

const useT = () => { const f = useCurrentFrame(); const { fps } = useVideoConfig(); return { f, fps, t: f / fps }; };
const courante = (ls: Ligne[], t: number) => { let k = 0; ls.forEach((l, i) => { if (l.debut <= t) k = i; }); return k; };
const euros = (x: number) => Math.round(x).toLocaleString("fr-FR").replace(/ | /g, " ");

// une photo qui respire (zoom lent)
const Photo: React.FC<{ src?: string; depuis: number; style?: React.CSSProperties }> = ({ src, depuis, style }) => {
  const { t } = useT();
  if (!src) return null;
  const z = 1.04 + 0.05 * Math.min(1, Math.max(0, (t - depuis) / 4));
  return <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${z})`, ...style }} />;
};

// les sous-titres (3 mots), en bas
const Sous: React.FC<{ lignes: Ligne[]; y: number; taille?: number }> = ({ lignes, y, taille = 64 }) => {
  const { t } = useT();
  const mots = lignes.flatMap((l) => l.mots);
  const blocs: Mot[][] = [];
  let cur: Mot[] = [];
  mots.forEach((m, k) => {
    if (cur.length && (cur.length >= 3 || /[.!?,;:…]$/.test(mots[k - 1].t))) { blocs.push(cur); cur = []; }
    cur.push(m);
  });
  if (cur.length) blocs.push(cur);
  const b = blocs.find((x, i) => t >= x[0].d && t < (blocs[i + 1]?.[0].d ?? x[x.length - 1].f + 0.4));
  if (!b) return null;
  return (
    <div style={{ position: "absolute", left: 50, right: 50, top: y, textAlign: "center" }}>
      {b.map((m, k) => (
        <span key={k} style={{ fontFamily: M, fontWeight: 900, fontSize: taille, textTransform: "uppercase", margin: "0 10px",
          color: t >= m.d && t < m.f + 0.05 ? "#FFE600" : "#fff", WebkitTextStroke: "12px #000", paintOrder: "stroke fill" }}>{m.t}</span>
      ))}
    </div>
  );
};

const Accroche: React.FC<{ txt?: string; jusqua?: number; top?: number }> = ({ txt, jusqua = 2.2, top = 170 }) => {
  const { t, f, fps } = useT();
  if (!txt || t > jusqua) return null;
  const s = spring({ frame: f, fps, config: { damping: 12, stiffness: 200 } });
  const o = interpolate(t, [jusqua - 0.25, jusqua], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", top, left: 40, right: 40, textAlign: "center", opacity: o, transform: `scale(${0.8 + 0.2 * s})` }}>
      <span style={{ background: "#FFE600", color: "#000", fontFamily: `${M}, ${EMO}`, fontWeight: 900, fontSize: 58, padding: "14px 26px",
        borderRadius: 18, lineHeight: 1.5, boxDecorationBreak: "clone", WebkitBoxDecorationBreak: "clone" }}>{txt}</span>
    </div>
  );
};

// ------------------------------------------------------------------ le prix qui fond
const Bonhomme: React.FC<{ on: boolean; k: number }> = ({ on, k }) => (
  <svg width={k} height={k * 1.4} viewBox="0 0 20 28">
    <circle cx={10} cy={6} r={5} fill={on ? "#FFE600" : "rgba(255,255,255,.18)"} />
    <path d="M2,27 Q2,13 10,13 Q18,13 18,27 Z" fill={on ? "#FFE600" : "rgba(255,255,255,.18)"} />
  </svg>
);

const PrixFond: React.FC<{ p: CasaProps }> = ({ p }) => {
  const { t, f, fps } = useT();
  const k = courante(p.lignes, t);
  const l = p.lignes[k];
  const prev = p.lignes[Math.max(0, k - 1)];
  const total = p.data.total as number, max = p.data.max as number;
  const n = l.n ?? max, n0 = prev.n ?? n;
  const a = Math.min(1, (t - l.debut) / 0.45);
  const prix = total / n0 + (total / n - total / n0) * (1 - Math.pow(1 - a, 3));
  const pop = spring({ frame: f - Math.round(l.debut * fps), fps, config: { damping: 10, stiffness: 220 } });
  const final = !!l.final;
  const cols = max > 40 ? 12 : 10;
  const taille = max > 40 ? 56 : 72;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <AbsoluteFill><Photo src={p.photos[l.ph ?? 0]} depuis={l.debut} /></AbsoluteFill>
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,.72) 0%, rgba(0,0,0,.35) 40%, rgba(0,0,0,.82) 70%, rgba(0,0,0,.92) 100%)" }} />
      <div style={{ position: "absolute", top: 150, left: 0, right: 0, textAlign: "center" }}>
        <span style={{ fontFamily: M, fontWeight: 900, fontSize: 44, color: "#000", background: "#fff", padding: "10px 24px", borderRadius: 14 }}>
          {p.data.titre}
        </span>
      </div>
      <div style={{ position: "absolute", top: 330, left: 0, right: 0, textAlign: "center", fontFamily: A, fontSize: 120, color: "#fff",
        WebkitTextStroke: "10px #000", paintOrder: "stroke fill" }}>
        {final ? "À " + n + " :" : n === 1 ? "SEUL :" : "À " + n + " :"}
      </div>
      <div style={{ position: "absolute", top: 480, left: 0, right: 0, textAlign: "center", transform: `scale(${0.85 + 0.15 * pop})` }}>
        <span style={{ fontFamily: A, fontSize: final ? 330 : 280, lineHeight: 1, color: final ? "#3BE37A" : "#FFE600",
          WebkitTextStroke: "16px #000", paintOrder: "stroke fill" }}>{euros(prix)} €</span>
        <div style={{ fontFamily: M, fontWeight: 900, fontSize: 46, color: "#fff", marginTop: 10, textTransform: "uppercase" }}>
          {final ? "à partir de, par pers. et par nuit" : n === 1 ? "la nuit, pour toi tout seul" : "chacun, la nuit"}
        </div>
      </div>
      <div style={{ position: "absolute", top: 1010, left: 60, right: 60, display: "flex", flexWrap: "wrap", justifyContent: "center", gap: 6 }}>
        {Array.from({ length: max }, (_, i) => <Bonhomme key={i} on={i < n} k={taille} />)}
      </div>
      {final && t > l.debut + 1.2 ? (
        <div style={{ position: "absolute", bottom: 400, left: 60, right: 60, textAlign: "center",
          transform: `scale(${spring({ frame: f - Math.round((l.debut + 1.2) * fps), fps, config: { damping: 12 } })})` }}>
          <span style={{ background: "#FFE600", color: "#000", fontFamily: `${M}, ${EMO}`, fontWeight: 900, fontSize: 60, padding: "16px 30px", borderRadius: 20 }}>
            {p.data.appel}
          </span>
        </div>
      ) : null}
      <Sous lignes={p.lignes} y={1660} taille={56} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ le groupe WhatsApp
const COUL = ["#FF8A65", "#4FC3F7", "#BA68C8", "#81C784", "#FFD54F", "#F06292"];
const Whatsapp: React.FC<{ p: CasaProps }> = ({ p }) => {
  const { t, f, fps } = useT();
  const membres: string[] = p.data.membres;
  const vus = p.lignes.filter((l) => l.debut <= t && (l.texte || l.photo !== undefined));
  const H = (l: Ligne) => (l.photo !== undefined ? 560 : 96 + Math.ceil((l.texte || "").length / 24) * 62) + (l.moi ? 0 : 50);
  const hauts = vus.map(H);
  const zone = 1460;
  // le défilement : la dernière bulle reste en bas, glissement doux
  const totalAvant = hauts.slice(0, -1).reduce((a, b) => a + b + 22, 0);
  const totalApres = hauts.reduce((a, b) => a + b + 22, 0);
  const dern = vus[vus.length - 1];
  const g = dern ? Math.min(1, (t - dern.debut) / 0.25) : 1;
  const tot = totalAvant + (totalApres - totalAvant) * g;
  const decal = Math.max(0, tot - zone);
  const ecrit = p.lignes.find((l) => l.debut > t && l.debut - t < 0.9 && l.de && !l.moi);
  const fin = p.lignes[p.lignes.length - 1];
  const carte = t > fin.debut && fin.final;
  let y = 0;
  return (
    <AbsoluteFill style={{ background: "#0B141A" }}>
      <AbsoluteFill style={{ opacity: 0.06, backgroundImage: "radial-gradient(#fff 2px, transparent 2px)", backgroundSize: "46px 46px" }} />
      <div style={{ position: "absolute", top: 300, left: 0, right: 0, height: zone, overflow: "hidden" }}>
        <div style={{ position: "absolute", left: 0, right: 0, top: -decal }}>
          {vus.map((l, i) => {
            const top = y; y += hauts[i] + 22;
            const s = spring({ frame: f - Math.round(l.debut * fps), fps, config: { damping: 14, stiffness: 260 } });
            const ci = COUL[Math.max(0, membres.indexOf(l.de || "")) % COUL.length];
            return (
              <div key={i} style={{ position: "absolute", top, [l.moi ? "right" : "left"]: 40, maxWidth: 820,
                transform: `scale(${0.6 + 0.4 * s})`, transformOrigin: l.moi ? "right bottom" : "left bottom", opacity: s }}>
                <div style={{ background: l.moi ? "#005C4B" : "#202C33", borderRadius: 30, padding: l.photo !== undefined ? 12 : "20px 30px 46px",
                  boxShadow: "0 4px 10px rgba(0,0,0,.3)", position: "relative", minWidth: 260 }}>
                  {!l.moi ? <div style={{ fontFamily: M, fontWeight: 900, fontSize: 40, color: ci, padding: l.photo !== undefined ? "8px 18px 10px" : "0 0 6px" }}>{l.de}</div> : null}
                  {l.photo !== undefined ? (
                    <div style={{ width: 640, height: 480, borderRadius: 22, overflow: "hidden" }}><Photo src={p.photos[l.photo]} depuis={l.debut} /></div>
                  ) : (
                    <div style={{ fontFamily: `system-ui, ${EMO}`, fontSize: 52, color: "#E9EDEF", lineHeight: 1.18, fontWeight: 500 }}>{l.texte}</div>
                  )}
                  <div style={{ position: "absolute", right: 22, bottom: 10, fontFamily: "system-ui", fontSize: 28, color: "#8696A0" }}>
                    {p.data.heure?.[i] ?? "21:4" + (i % 10)}{l.moi ? "  ✓✓" : ""}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
      {/* l'en-tête du groupe */}
      <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: 290, background: "#202C33", display: "flex", alignItems: "flex-end", padding: "0 40px 34px" }}>
        <div style={{ width: 120, height: 120, borderRadius: 60, background: "#FFE600", display: "flex", alignItems: "center", justifyContent: "center",
          fontFamily: EMO, fontSize: 70 }}>{p.data.icone}</div>
        <div style={{ marginLeft: 30 }}>
          <div style={{ fontFamily: `${M}, ${EMO}`, fontWeight: 900, fontSize: 54, color: "#E9EDEF" }}>{p.data.groupe}</div>
          <div style={{ fontFamily: "system-ui", fontSize: 36, color: ecrit ? "#25D366" : "#8696A0", marginTop: 6 }}>
            {ecrit ? `${ecrit.de} est en train d'écrire…` : p.data.sous}
          </div>
        </div>
      </div>
      {/* la barre du bas */}
      <div style={{ position: "absolute", bottom: 0, left: 0, right: 0, height: 160, background: "#0B141A", display: "flex", alignItems: "center", padding: "0 30px" }}>
        <div style={{ flex: 1, height: 100, borderRadius: 50, background: "#202C33", fontFamily: "system-ui", fontSize: 38, color: "#8696A0", display: "flex", alignItems: "center", paddingLeft: 40 }}>Message</div>
        <div style={{ width: 100, height: 100, borderRadius: 50, background: "#00A884", marginLeft: 20 }} />
      </div>
      <Accroche txt={p.accroche} jusqua={2.4} top={1150} />
      {carte ? (
        <AbsoluteFill style={{ background: `rgba(11,20,26,${Math.min(0.94, (t - fin.debut) * 2)})`, alignItems: "center", justifyContent: "center" }}>
          <div style={{ transform: `scale(${spring({ frame: f - Math.round(fin.debut * fps), fps, config: { damping: 12 } })})`, textAlign: "center", padding: 60 }}>
            <div style={{ fontFamily: `${M}, ${EMO}`, fontWeight: 900, fontSize: 84, color: "#fff", lineHeight: 1.15 }}>{p.data.fin1}</div>
            <div style={{ marginTop: 40 }}><span style={{ background: "#FFE600", color: "#000", fontFamily: `${M}, ${EMO}`, fontWeight: 900, fontSize: 62,
              padding: "16px 30px", borderRadius: 20, lineHeight: 1.6, boxDecorationBreak: "clone", WebkitBoxDecorationBreak: "clone" }}>{p.data.fin2}</span></div>
          </div>
        </AbsoluteFill>
      ) : null}
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ la Coupe des CasaGiga
const Carte: React.FC<{ c: any; lettre: string; couleur: string; ph: string; depuis: number; grand: boolean }> = ({ c, lettre, couleur, ph, depuis, grand }) => (
  <AbsoluteFill>
    <Photo src={ph} depuis={depuis} />
    <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,0) 45%, rgba(0,0,0,.8) 100%)" }} />
    <div style={{ position: "absolute", left: 40, top: grand ? 260 : 200, width: 130, height: 130, borderRadius: 30, background: couleur,
      fontFamily: A, fontSize: 110, color: "#000", textAlign: "center", lineHeight: "130px", border: "6px solid #000" }}>{lettre}</div>
    <div style={{ position: "absolute", left: 40, right: grand ? 40 : 290, bottom: grand ? 330 : 30 }}>
      <div style={{ fontFamily: M, fontWeight: 900, fontSize: grand ? 66 : 50, color: "#fff", textTransform: "uppercase",
        WebkitTextStroke: "8px #000", paintOrder: "stroke fill" }}>{c.titre}</div>
      <div style={{ fontFamily: M, fontWeight: 900, fontSize: grand ? 50 : 40, color: couleur, WebkitTextStroke: "8px #000", paintOrder: "stroke fill" }}>
        {c.pers} couchages · {c.prix} €/pers.</div>
    </div>
  </AbsoluteFill>
);

const Duel: React.FC<{ p: CasaProps }> = ({ p }) => {
  const { t, f, fps } = useT();
  const k = courante(p.lignes, t);
  const l = p.lignes[k];
  const vue = l.vue ?? "les2";
  const A_ = p.data.A, B_ = p.data.B;
  const phA = p.photos[(vue === "A" ? l.ph : A_.ph0) ?? A_.ph0], phB = p.photos[(vue === "B" ? l.ph : B_.ph0) ?? B_.ph0];
  const s = spring({ frame: f - Math.round(l.debut * fps), fps, config: { damping: 15, stiffness: 200 } });
  const vs = spring({ frame: f, fps, config: { damping: 8, stiffness: 180 } });
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {vue === "A" || vue === "B" ? (
        <AbsoluteFill style={{ transform: `scale(${0.92 + 0.08 * s})` }}>
          <Carte c={vue === "A" ? A_ : B_} lettre={vue} couleur={vue === "A" ? "#FF5A5F" : "#3BA0FF"} ph={vue === "A" ? phA : phB} depuis={l.debut} grand />
        </AbsoluteFill>
      ) : (
        <>
          <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: 955, overflow: "hidden" }}>
            <Carte c={A_} lettre="A" couleur="#FF5A5F" ph={phA} depuis={0} grand={false} />
          </div>
          <div style={{ position: "absolute", top: 965, left: 0, right: 0, height: 955, overflow: "hidden" }}>
            <Carte c={B_} lettre="B" couleur="#3BA0FF" ph={phB} depuis={0} grand={false} />
          </div>
          <div style={{ position: "absolute", top: 960 - 110, left: 820, width: 220, height: 220, borderRadius: 110, background: "#FFE600",
            border: "10px solid #000", fontFamily: A, fontSize: 120, lineHeight: "200px", textAlign: "center", color: "#000",
            transform: `scale(${vs}) rotate(${-8 + 4 * Math.sin(t * 4)}deg)` }}>VS</div>
        </>
      )}
      <div style={{ position: "absolute", top: vue === "les2" || vue === "vote" ? 40 : 120, left: 0, right: 0, textAlign: "center" }}>
        <span style={{ background: "#000", color: "#FFE600", fontFamily: `${M}, ${EMO}`, fontWeight: 900, fontSize: 46, padding: "10px 26px",
          borderRadius: 16, border: "4px solid #FFE600" }}>{p.data.manche}</span>
      </div>
      {vue === "vote" ? (
        <div style={{ position: "absolute", top: 1180, left: 60, right: 60, textAlign: "center", transform: `scale(${s})` }}>
          <span style={{ background: "#FFE600", color: "#000", fontFamily: `${M}, ${EMO}`, fontWeight: 900, fontSize: 70, padding: "18px 34px",
            borderRadius: 22, lineHeight: 1.6, boxDecorationBreak: "clone", WebkitBoxDecorationBreak: "clone" }}>{p.data.appel}</span>
        </div>
      ) : null}
      {vue === "A" || vue === "B" ? <Sous lignes={p.lignes} y={1610} taille={58} /> : null}
      <Accroche txt={p.accroche} jusqua={2.2} top={1180} />
    </AbsoluteFill>
  );
};

export const Casa: React.FC<CasaProps> = (p) => {
  const { f } = useT();
  const { durationInFrames } = useVideoConfig();
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {p.mise === "prixfond" ? <PrixFond p={p} /> : p.mise === "whatsapp" ? <Whatsapp p={p} /> : <Duel p={p} />}
      <div style={{ position: "absolute", top: 0, left: 0, height: 8, width: `${(100 * f) / durationInFrames}%`, background: "#FFE600" }} />
      {p.audio ? <Audio src={staticFile(p.audio)} /> : null}
    </AbsoluteFill>
  );
};
