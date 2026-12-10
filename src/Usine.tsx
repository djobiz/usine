import React from "react";
import {
  AbsoluteFill, Audio, Img, Loop, OffthreadVideo, Sequence, interpolate, spring,
  staticFile, useCurrentFrame, useVideoConfig,
} from "remotion";
import { loadFont } from "@remotion/fonts";

const M = "UsineMontserrat", P = "UsinePlayfair", A = "UsineAnton";
loadFont({ family: M, url: staticFile("polices/montserrat.ttf"), weight: "900" });
loadFont({ family: P, url: staticFile("polices/playfair.ttf"), weight: "900" });
loadFont({ family: A, url: staticFile("polices/anton.ttf"), weight: "400" });

export type Mot = { t: string; d: number; f: number };
export type Media = { type: "video" | "image"; src: string; vdur?: number };
export type Scene = { debut: number; fin: number; media?: Media; gros?: string; mots: Mot[] };
export type Props = {
  duree: number;
  audio: string;
  mise: "plein" | "cadre" | "journal" | "quiz";
  scenes: Scene[];
  theme: { couleur: string; fond: string };
  etiquette?: string;
  ySous?: number; // position des sous-titres imposée (avatar en bas : sous-titres en haut)
  quiz?: { question: string; choix: string[]; bonne: number; chrono_debut: number; chrono_fin: number };
};

// ---------- le fond : une vidéo ou une photo qui bouge ----------
const Fond: React.FC<{ m?: Media; i: number; len: number; filtre?: string }> = ({ m, i, len, filtre }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (!m) return null;
  const entree = interpolate(f, [0, 7], [1.1, 1], { extrapolateRight: "clamp" });
  if (m.type === "video") {
    const v = <OffthreadVideo src={staticFile(m.src)} muted style={{ width: "100%", height: "100%", objectFit: "cover", filter: filtre }} />;
    const boucle = m.vdur && m.vdur * fps < len ? Math.max(15, Math.floor(m.vdur * fps) - 2) : 0;
    return (
      <AbsoluteFill style={{ transform: `scale(${entree})` }}>
        {boucle ? <Loop durationInFrames={boucle}>{v}</Loop> : v}
      </AbsoluteFill>
    );
  }
  const p = f / Math.max(1, len);
  const z = 1.06 + 0.14 * p;
  const sens = i % 2 === 0 ? 1 : -1;
  const x = sens * interpolate(p, [0, 1], [-25, 25]);
  return (
    <AbsoluteFill style={{ transform: `scale(${entree * z}) translateX(${x}px)` }}>
      <Img src={staticFile(m.src)} style={{ width: "100%", height: "100%", objectFit: "cover", filter: filtre }} />
    </AbsoluteFill>
  );
};

// ---------- les sous-titres, mot à mot ----------
type Bloc = { mots: Mot[]; d: number; f: number };
const blocs = (scenes: Scene[]): Bloc[] => {
  const tous = scenes.flatMap((s) => s.mots);
  const out: Bloc[] = [];
  let cur: Mot[] = [];
  const pousse = () => { if (cur.length) out.push({ mots: cur, d: cur[0].d, f: cur[cur.length - 1].f }); cur = []; };
  tous.forEach((m, k) => {
    const prev = tous[k - 1];
    const long = cur.reduce((a, w) => a + w.t.length + 1, 0) + m.t.length;
    if (cur.length && (cur.length >= 3 || long > 18 || /[.!?,;:…]$/.test(prev.t) || m.d - prev.f > 0.35)) pousse();
    cur.push(m);
  });
  pousse();
  out.forEach((b, k) => { b.f = k + 1 < out.length ? Math.min(out[k + 1].d, b.f + 0.6) : b.f + 0.5; });
  return out;
};

const SousTitres: React.FC<{ scenes: Scene[]; couleur: string; mise: Props["mise"]; y: number }> = ({ scenes, couleur, mise, y }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const bs = React.useMemo(() => blocs(scenes), [scenes]);
  const b = bs.find((x) => t >= x.d && t < x.f);
  if (!b) return null;
  const s = spring({ frame: f - Math.round(b.d * fps), fps, config: { damping: 14, stiffness: 220 } });
  const journal = mise === "journal";
  const cadre = mise === "cadre";
  return (
    <div style={{ position: "absolute", left: 60, right: 60, top: y, display: "flex", justifyContent: "center", flexWrap: "wrap",
      gap: "0 22px", transform: `scale(${0.85 + 0.15 * s})`, textAlign: "center" }}>
      {b.mots.map((m, k) => {
        const actif = t >= m.d && t < (b.mots[k + 1]?.d ?? b.f);
        const base = journal ? "#1b1b1b" : cadre ? "#ffffff" : "#ffffff";
        return (
          <span key={k} style={{
            fontFamily: journal ? P : M, fontWeight: 900, fontSize: journal ? 92 : 100, lineHeight: 1.12,
            textTransform: journal ? "none" : "uppercase",
            color: actif ? (journal ? "#9b1c1c" : couleur) : base,
            WebkitTextStroke: journal ? "0" : "14px #000", paintOrder: "stroke fill",
            textShadow: journal ? "none" : "0 8px 24px rgba(0,0,0,.55)",
          }}>{m.t}</span>
        );
      })}
    </div>
  );
};

// ---------- le mot géant d'une scène (un chiffre, une date) ----------
const Gros: React.FC<{ txt: string; couleur: string; journal: boolean }> = ({ txt, couleur, journal }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: f, fps, config: { damping: 11, stiffness: 160 } });
  const sortie = interpolate(f, [fps * 2.4, fps * 2.8], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const taille = txt.length <= 6 ? 230 : txt.length <= 12 ? 150 : 108;
  return (
    <div style={{ position: "absolute", top: 330, left: 40, right: 40, textAlign: "center", opacity: sortie,
      transform: `scale(${s}) rotate(${journal ? 0 : -3}deg)` }}>
      <span style={{ fontFamily: journal ? P : A, fontWeight: journal ? 900 : 400, fontSize: taille, lineHeight: 1,
        color: journal ? "#9b1c1c" : couleur, WebkitTextStroke: journal ? "0" : "16px #000", paintOrder: "stroke fill",
        textTransform: "uppercase" }}>{txt}</span>
    </div>
  );
};

// ---------- le jeu : question, choix, compte à rebours ----------
const Quiz: React.FC<{ q: NonNullable<Props["quiz"]>; couleur: string }> = ({ q, couleur }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const revele = t >= q.chrono_fin;
  const enChrono = t >= q.chrono_debut && t < q.chrono_fin;
  const reste = Math.ceil(q.chrono_fin - t);
  const lettres = ["A", "B", "C", "D"];
  return (
    <>
      <div style={{ position: "absolute", top: 210, left: 60, right: 60, background: "rgba(0,0,0,.78)", borderRadius: 36,
        padding: "34px 40px", border: `6px solid ${couleur}` }}>
        <div style={{ fontFamily: M, fontWeight: 900, fontSize: 62, color: "#fff", textAlign: "center", lineHeight: 1.15 }}>{q.question}</div>
      </div>
      <div style={{ position: "absolute", top: 760, left: 80, right: 80, display: "flex", flexDirection: "column", gap: 26 }}>
        {q.choix.map((c, k) => {
          const bon = k === q.bonne;
          const s = spring({ frame: f - 8 - k * 5, fps, config: { damping: 14 } });
          return (
            <div key={k} style={{ transform: `translateX(${(1 - s) * 900}px) scale(${revele && bon ? 1.06 : 1})`,
              background: revele ? (bon ? "#1db954" : "rgba(40,40,40,.85)") : "rgba(255,255,255,.95)",
              color: revele ? "#fff" : "#111", opacity: revele && !bon ? 0.55 : 1, borderRadius: 28, padding: "26px 34px",
              fontFamily: M, fontWeight: 900, fontSize: 56, display: "flex", gap: 24, alignItems: "center" }}>
              <span style={{ background: couleur, color: "#000", borderRadius: 18, padding: "0 18px" }}>{lettres[k]}</span>
              <span>{c}{revele && bon ? "  ✅" : ""}</span>
            </div>
          );
        })}
      </div>
      {enChrono ? (
        <div style={{ position: "absolute", top: 1330, left: 0, right: 0, textAlign: "center" }}>
          <span style={{ fontFamily: A, fontSize: 260, color: couleur, WebkitTextStroke: "16px #000", paintOrder: "stroke fill" }}>{reste}</span>
        </div>
      ) : null}
    </>
  );
};

export const Usine: React.FC<Props> = (p) => {
  const f = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const journal = p.mise === "journal";
  const cadre = p.mise === "cadre";
  const filtre = journal ? "sepia(.55) contrast(1.08)" : undefined;
  const ySous = p.ySous ?? (cadre ? 1180 : journal ? 1240 : p.mise === "quiz" ? 1560 : 1120);
  return (
    <AbsoluteFill style={{ background: journal ? "#F2EBDD" : cadre ? p.theme.fond : "#000" }}>
      {p.scenes.map((s, i) => {
        const de = Math.round(s.debut * fps);
        const len = Math.max(1, Math.round((i + 1 < p.scenes.length ? p.scenes[i + 1].debut : p.duree) * fps) - de);
        return (
          <Sequence key={i} from={de} durationInFrames={len}>
            {cadre || journal ? (
              <div style={{ position: "absolute", top: journal ? 300 : 230, left: 60, right: 60, height: journal ? 820 : 880,
                borderRadius: journal ? 6 : 44, overflow: "hidden",
                border: journal ? "10px solid #1b1b1b" : `8px solid ${p.theme.couleur}`, boxShadow: "0 20px 60px rgba(0,0,0,.45)" }}>
                <Fond m={s.media} i={i} len={len} filtre={filtre} />
              </div>
            ) : (
              <>
                <Fond m={s.media} i={i} len={len} />
                <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,.35) 0%, rgba(0,0,0,0) 25%, rgba(0,0,0,0) 45%, rgba(0,0,0,.6) 100%)" }} />
              </>
            )}
            {s.gros && p.mise !== "quiz" ? <Gros txt={s.gros} couleur={p.theme.couleur} journal={journal} /> : null}
          </Sequence>
        );
      })}
      {journal && p.etiquette ? (
        <div style={{ position: "absolute", top: 150, left: 60, right: 60, textAlign: "center", fontFamily: P, fontWeight: 900,
          fontSize: 64, color: "#1b1b1b", borderBottom: "4px solid #1b1b1b", paddingBottom: 14 }}>{p.etiquette}</div>
      ) : p.etiquette && f < fps * 3.5 && p.mise !== "quiz" ? (
        <div style={{ position: "absolute", top: 150, left: 0, right: 0, textAlign: "center" }}>
          <span style={{ background: p.theme.couleur, color: "#000", fontFamily: M, fontWeight: 900, fontSize: 44, padding: "10px 26px",
            borderRadius: 16, textTransform: "uppercase" }}>{p.etiquette}</span>
        </div>
      ) : null}
      {p.mise === "quiz" && p.quiz ? <Quiz q={p.quiz} couleur={p.theme.couleur} /> : null}
      <SousTitres scenes={p.scenes} couleur={p.theme.couleur} mise={p.mise} y={ySous} />
      <div style={{ position: "absolute", top: 0, left: 0, height: 10, width: `${(100 * f) / durationInFrames}%`, background: p.theme.couleur }} />
      {p.audio ? <Audio src={staticFile(p.audio)} /> : null}
    </AbsoluteFill>
  );
};
