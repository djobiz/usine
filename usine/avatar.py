#!/usr/bin/env python3
"""Le format « Julien en avatar IA » de l'Instagram CasaGiga (Julien, 10/12/2026 : il ne veut pas se filmer ; son
double raconte son parcours et montre la fête dans une CasaGiga).

    python3 usine/avatar.py fiches/instagram/ig-04-avatar-julien.json

La fiche : {"id", "texte" (dit par sa voix clonée ; « Casa Jiga » pour la voix), "plans": [{"mot": "début de phrase",
"media": {comme fabriquer.py}}, …], "etiquette"}. Étapes, chacune sautée si son fichier existe déjà (rien ne se paie
deux fois) : 1. la voix clonée de Julien par HeyGen (/v3/voices/speech, mots horodatés) ; 2. son double HeyGen
(avatar_iv, fond retiré, webm ; ~1,5 $ la vidéo de 37 s, sur le porte-monnaie HeyGen) ; 3. le fond Remotion (mise « plein »,
photos des annonces et vidéos libres, sous-titres en haut) ; 4. le double posé en bas de l'image (ffmpeg) → out/<id>.mp4.
Mention « avatar IA » à l'écran (règle Meta sur les contenus réalistes générés par IA ; et l'aveu fait l'accroche).
"""
import json, os, subprocess, sys, time, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fabriquer as F

AVATAR = "0c2d753cde974480865b7b31af87650e"   # « Speaker in black athletic shirt », le look de Julien
VOIX = "3e16c172922947d3ad19570f6610602b"     # sa voix clonée (ElevenLabs via HeyGen)
H = lambda: {"X-Api-Key": os.environ["HEYGEN_API_KEY"], "Content-Type": "application/json"}


def api(url, corps=None):
    req = urllib.request.Request(url, json.dumps(corps).encode() if corps is not None else None, H())
    return json.load(urllib.request.urlopen(req, timeout=300))


def voix(fi, d):
    if (d / "speech.json").exists(): return json.loads((d / "speech.json").read_text())["data"]
    r = api("https://api.heygen.com/v3/voices/speech", {"text": fi["texte"], "voice_id": VOIX, "engine": "elevenlabs",
            "language": "fr", "settings": {"model_id": "eleven_multilingual_v2"}})
    (d / "speech.json").write_text(json.dumps(r))
    urllib.request.urlretrieve(r["data"]["audio_url"], d / "voix.mp3")
    return r["data"]


def double(d):
    if (d / "avatar.webm").exists(): return
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(d / "voix.mp3"), "-ar", "24000", "-ac", "1", str(d / "voix.wav")], check=True)
    if not (d / "video_id").exists():
        up = json.loads(subprocess.check_output(["curl", "-sf", "-X", "POST", "https://api.heygen.com/v3/assets", "-H",
                                                 "X-Api-Key: " + os.environ["HEYGEN_API_KEY"], "-F", f"file=@{d / 'voix.wav'}"]))
        r = api("https://api.heygen.com/v3/videos", {"type": "avatar", "avatar_id": AVATAR, "audio_asset_id": up["data"]["asset_id"],
                "resolution": "1080p", "aspect_ratio": "9:16", "remove_background": True, "output_format": "webm",
                "engine": {"type": "avatar_iv"}})
        (d / "video_id").write_text(r["data"].get("video_id") or r["data"]["id"])
    vid = (d / "video_id").read_text().strip()
    while True:
        s = api(f"https://api.heygen.com/v3/videos/{vid}")["data"]
        if s["status"] == "completed":
            urllib.request.urlretrieve(s["video_url"], d / "avatar.webm"); return
        if s["status"] == "failed": sys.exit(f"HeyGen a échoué : {s}")
        time.sleep(20)


def main():
    fp = Path(sys.argv[1]); fi = json.loads(fp.read_text()); eid = fi["id"]
    d = F.PUBLIC / eid; d.mkdir(parents=True, exist_ok=True)
    sp = voix(fi, d)
    mots = [{"t": w["word"], "d": w["start"], "f": w["end"]} for w in sp["word_timestamps"] if not w["word"].startswith("<")]
    mots = F.recoller(mots)
    duree = round(float(sp["duration"]) + 0.4, 3)
    # les plans : chacun commence au mot qui ouvre sa phrase
    norm = lambda x: x.lower().strip(".,:;!?…'’ ")
    scenes, k0 = [], 0
    for j, pl in enumerate(fi["plans"]):
        cle = [norm(x) for x in pl["mot"].split()]
        k = next(i for i in range(k0, len(mots)) if [norm(m["t"]) for m in mots[i:i + len(cle)]] == cle)
        med = F.trouver(pl["media"], "fr")
        p = F.telecharger(med, d / f"m{j}")
        sc = {"debut": 0.0 if j == 0 else mots[k]["d"], "media": {"type": med["type"], "src": f"{eid}/{p.name}"}, "credit": med.get("credit", "")}
        if med.get("vdur"): sc["media"]["vdur"] = med["vdur"]
        if pl.get("gros"): sc["gros"] = pl["gros"]
        scenes.append(sc); k0 = k
    for j, sc in enumerate(scenes):
        fin = scenes[j + 1]["debut"] if j + 1 < len(scenes) else 1e9
        sc["mots"] = [m for m in mots if sc["debut"] - 0.01 <= m["d"] < fin]
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(d / "voix.mp3"), "-af", "loudnorm=I=-14:TP=-1.5",
                    "-c:a", "aac", "-b:a", "160k", str(d / "voix.m4a")], check=True)
    props = {"duree": duree, "audio": f"{eid}/voix.m4a", "mise": "plein", "scenes": scenes, "ySous": 300,
             "theme": {"couleur": F.COMPTES["escalade"]["couleur"], "fond": F.COMPTES["escalade"]["fond"]}, "etiquette": fi.get("etiquette")}
    F.OUT.mkdir(exist_ok=True)
    fond = F.OUT / f"{eid}-fond.mp4"
    if not fond.exists(): F.rendre("src/index.ts", "Usine", fond, d / "props.json", props=props)
    double(d)
    dst = F.OUT / f"{eid}.mp4"
    # HeyGen rend un buste au milieu d'un cadre vide : on le recadre (boîte de l'alpha) et on le grossit
    png = d / "buste.png"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-c:v", "libvpx-vp9", "-ss", "3", "-i", str(d / "avatar.webm"), "-frames:v", "1", str(png)], check=True)
    from PIL import Image
    bx, by, x2, y2 = Image.open(png).getchannel("A").getbbox()
    bx, by = max(0, bx - 20), max(0, by - 20); bw, bh = (x2 + 20 - bx) // 2 * 2, (y2 - by) // 2 * 2
    # le buste en bas, 1 000 px de large, collé au bas ; « avatar IA » en petit au-dessus de sa tête
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(fond), "-c:v", "libvpx-vp9", "-i", str(d / "avatar.webm"),
                    "-filter_complex",
                    f"[1:v]crop={bw}:{bh}:{bx}:{by},scale=1000:-2[a];[0:v][a]overlay=(W-w)/2:H-h:shortest=0[v];"
                    "[v]drawtext=fontfile=public/polices/montserrat.ttf:text='AVATAR IA DE JULIEN · HISTOIRE VRAIE':fontsize=30:"
                    f"fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=12:x=(w-tw)/2:y=h-{round(bh * 1000 / bw) + 60}[o]",
                    "-map", "[o]", "-map", "0:a", "-c:v", "libx264", "-crf", "21", "-preset", "medium", "-c:a", "copy",
                    "-movflags", "+faststart", str(dst)], check=True)
    print(dst)


if __name__ == "__main__":
    main()
