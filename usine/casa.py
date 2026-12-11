#!/usr/bin/env python3
"""Les formats CasaGiga du 11/12/2026 (prix qui fond, groupe WhatsApp, Coupe des CasaGiga) : une fiche → une vidéo.

    python3 usine/casa.py fiches/casa/2026-12-11/02-prixfond.json [--planche]

La fiche : `mise` (prixfond | whatsapp | duel), `accroche` (le texte de la 1re seconde), `photos` ([{casagiga, i}]),
`data` (propre à la mise), `lignes` ([{texte, voix, ecran?, pause?, son?, duree?, + champs de la mise}]).
Chaque ligne dite par une voix Edge gratuite (horodatée mot à mot) ; une ligne sans texte (une photo dans le fil) dure
`duree` s ; `son: "ding"` pose une notification à son début. Rendu Remotion (src/casa) → out/<id>.mp4 ;
`--planche` : une planche d'images (une toutes les 1,5 s) pour la relire avant de programmer.
Règles CasaGiga : « à partir de », jamais « dès » ; rien qui identifie la maison (ni nom, ni commune) ; vrais prix.
"""
import json, os, re, subprocess, sys, wave
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "usine"))
from fabriquer import tts, pour_la_voix, recoller, casagiga, telecharger, PUBLIC, OUT   # noqa: E402

VOIX = {"remy": ("fr-FR-RemyMultilingualNeural", "+12%"), "vivienne": ("fr-FR-VivienneMultilingualNeural", "+12%"),
        "yves": ("fr-FR-YvesNeural", "+10%"), "yvette": ("fr-FR-YvetteNeural", "+10%"),
        "ariane": ("fr-CH-ArianeNeural", "+10%"), "gerard": ("fr-BE-GerardNeural", "+10%"),
        "antoine": ("fr-CA-AntoineNeural", "+8%"), "sylvie": ("fr-CA-SylvieNeural", "+8%")}
SR = 24000
NAV = "/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell"


def controle(fi):
    """Les serrures : « à partir de », jamais « dès » ; pas de commune ni de nom de maison."""
    tout = json.dumps({k: v for k, v in fi.items() if k != "interdits"}, ensure_ascii=False)
    err = []
    if re.search(r"\b[Dd]ès\b", tout): err.append("« dès » interdit : écrire « à partir de »")
    for c in fi.get("interdits", []):
        if c.lower() in tout.lower(): err.append(f"« {c} » identifie la maison")
    if err: sys.exit("REFUSÉ : " + " ; ".join(err))


def ding():
    t = np.arange(int(SR * 0.28)) / SR
    env = np.exp(-t * 14)
    return (0.22 * env * (np.sin(2 * np.pi * 1318.5 * t) + 0.6 * np.sin(2 * np.pi * 1760 * t))).astype(np.float32)


def lire_wav(p):
    with wave.open(str(p)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def main():
    fp = Path(sys.argv[1]); fi = json.loads(fp.read_text())
    controle(fi)
    eid = fi["id"]; d = PUBLIC / eid; d.mkdir(parents=True, exist_ok=True)
    photos = []
    for k, m in enumerate(fi.get("photos", [])):
        r = casagiga(int(m["casagiga"]), int(m.get("i", 0)))
        photos.append(f"{eid}/{telecharger(r, d / f'p{k}').name}")
    t, pistes, sons, lignes = 0.35, [], [], []
    for k, l in enumerate(fi["lignes"]):
        out = {kk: v for kk, v in l.items() if kk not in ("texte", "voix", "pause", "son", "duree", "ecran")}
        out["debut"] = round(t, 3)
        if l.get("ecran") or l.get("texte"):
            out["texte"] = l.get("ecran") or l.get("texte")   # ce qu'on lit à l'écran (avec émojis)
        if l.get("son") == "ding": sons.append(t)
        if l.get("texte"):
            v, rate = VOIX[l.get("voix", "remy")]
            rate = fi.get("vitesse") or rate
            mp3, wav = d / f"v{k}.mp3", d / f"v{k}.wav"
            dit = re.sub(r"[^\w\s'’,.!?;:…%€-]", "", pour_la_voix(l["texte"])).strip()
            mots = recoller(tts(dit, v, rate, mp3))
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-ar", str(SR), "-ac", "1", str(wav)], check=True)
            a = lire_wav(wav)
            pistes.append((t, a))
            out["mots"] = [{"t": m["t"], "d": round(t + m["d"], 3), "f": round(t + m["f"], 3)} for m in mots]
            t += len(a) / SR + float(l.get("pause", 0.12))
        else:
            out["mots"] = []
            t += float(l.get("duree", 1.0))
        out["fin"] = round(t, 3)
        lignes.append(out)
    t += float(fi.get("queue", 1.6))
    mix = np.zeros(int(SR * t) + SR, np.float32)
    for t0, a in pistes:
        i = int(SR * t0); mix[i:i + len(a)] += a
    dg = ding()
    for t0 in sons:
        i = int(SR * max(0, t0 - 0.05)); mix[i:i + len(dg)] += dg
    mix = np.clip(mix, -1, 1)
    with wave.open(str(d / "voix.wav"), "wb") as o:
        o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((mix * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(d / "voix.wav"), "-af", "loudnorm=I=-14:TP=-1.5",
                    "-c:a", "aac", "-b:a", "160k", str(d / "voix.m4a")], check=True)
    props = {"duree": round(t, 3), "audio": f"{eid}/voix.m4a", "mise": fi["mise"], "photos": photos, "lignes": lignes,
             "data": fi.get("data", {}), "accroche": fi.get("accroche")}
    (d / "props.json").write_text(json.dumps(props, ensure_ascii=False))
    OUT.mkdir(exist_ok=True)
    dst = OUT / f"{eid}.mp4"
    cmd = ["npx", "remotion", "render", "src/casa/index.ts", "Casa", str(dst), f"--props={d / 'props.json'}", "--log=error", "--crf=21"]
    if Path(NAV).exists(): cmd.append(f"--browser-executable={NAV}")
    subprocess.run(cmd, check=True, cwd=RACINE)
    if "--planche" in sys.argv:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(dst), "-vf", "fps=2/3,scale=270:-1,tile=6x4", "-frames:v", "1",
                        str(OUT / f"{eid}-planche.jpg")], check=True)
    print(json.dumps({"id": eid, "video": str(dst), "duree": round(t, 1)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
