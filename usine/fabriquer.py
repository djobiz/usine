#!/usr/bin/env python3
"""Fabriquer les vidéos d'une journée (ou d'un compte) à partir des fiches, sans rien payer.

    python3 usine/fabriquer.py fiches/2026-12-03            # toutes les fiches du jour
    python3 usine/fabriquer.py fiches/2026-12-03 --compte mars
    python3 usine/fabriquer.py fiches/2026-12-03/mars-01.json   # une seule

Pour chaque fiche : la voix Edge (gratuite, horodatée mot à mot) scène par scène, les images et vidéos libres
(Pexels, Wikimedia Commons, photos des annonces CasaGiga), puis le rendu Remotion → out/<id>.mp4.
Une fiche qui échoue n'arrête pas les autres ; le bilan s'écrit dans out/fabrique-<compte|tout>.jsonl.
"""
import asyncio, json, os, re, signal, subprocess, sys, time, urllib.parse, urllib.request, wave, random
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
PUBLIC, OUT = RACINE / "public", RACINE / "out"
COMPTES = json.loads((RACINE / "usine" / "comptes.json").read_text())
VOIX = {
    "vivienne": ("fr-FR-VivienneMultilingualNeural", "+10%"),
    "remy": ("fr-FR-RemyMultilingualNeural", "+10%"),
    "andrew": ("en-US-AndrewMultilingualNeural", "+8%"),
    "ava": ("en-US-AvaMultilingualNeural", "+8%"),
}
INTERDITES = ("Denise", "Henri")   # Julien, 20/11/2026 : robotiques
UA = "usine-videos/1.0 (https://github.com/djobiz/usine)"
PEXELS = os.environ.get("PEXELS_API_KEY", "")
DEJA = set()   # les médias déjà pris aujourd'hui (pas deux fois la même image)

if os.path.exists("/root/.ccr/ca-bundle.crt"):   # le conteneur de Claude passe par un proxy ; GitHub non
    import certifi
    certifi.where = lambda: "/root/.ccr/ca-bundle.crt"
import edge_tts


def get(url, headers=None, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            if k == tries - 1: raise
            time.sleep(2 + 3 * k)


# ---------------- la voix ----------------
def pour_la_voix(t):
    t = re.sub(r"\[[^\]]*\]\s*", "", t.replace("*", ""))   # les balises ElevenLabs ([excited]…) ne se disent pas en Edge
    # Le G de « géant », pas de « guerre » (Julien, 05/12/2026) : « Casa Jiga » pour la voix
    t = re.sub(r"\b[Cc]asa ?[Gg]igas?\b", "Casa Jiga", t)
    return t


async def _tts(texte, voix, rate, mp3):
    c = edge_tts.Communicate(texte, voix, rate=rate, boundary="WordBoundary")
    mots = []
    with open(mp3, "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio": f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                mots.append({"t": ch["text"], "d": ch["offset"] / 1e7, "f": (ch["offset"] + ch["duration"]) / 1e7})
    return mots


def tts(texte, voix, rate, mp3):
    for k in range(4):
        try:
            mots = asyncio.run(_tts(texte, voix, rate, mp3))
            if mots and mp3.stat().st_size > 2000: return mots
        except Exception as e:
            print("  voix, nouvel essai :", str(e)[:120])
        time.sleep(3 + 4 * k)
    raise RuntimeError("voix Edge injoignable")


def recoller(mots):
    """« Casa » + « Jiga » → « CasaGiga » à l'écran."""
    out = []
    for m in mots:
        if out and out[-1]["t"].lower() == "casa" and m["t"].lower().startswith("jiga"):
            out[-1] = {"t": "CasaGiga" + m["t"][4:], "d": out[-1]["d"], "f": m["f"]}
        else:
            out.append(dict(m))
    return out


def en_wav(src, dst):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ar", "24000", "-ac", "1", str(dst)], check=True)


def duree_wav(p):
    with wave.open(str(p)) as w: return w.getnframes() / w.getframerate()


def assembler(morceaux, dst):
    """morceaux : liste de chemins wav ou de durées de silence (float) → un seul wav."""
    with wave.open(str(dst), "wb") as o:
        o.setnchannels(1); o.setsampwidth(2); o.setframerate(24000)
        for m in morceaux:
            if isinstance(m, (int, float)):
                o.writeframes(b"\x00\x00" * int(24000 * m))
            else:
                with wave.open(str(m)) as w: o.writeframes(w.readframes(w.getnframes()))


# ---------------- les images et vidéos libres ----------------
_PX = {}
PX_APPELS = [0]


def _pexels(kind, q):
    """Une recherche Pexels, gardée en mémoire : la même requête ne coûte qu'un appel dans la journée
    (25 000 appels par mois : à 150 vidéos par jour, chaque appel compte)."""
    if not PEXELS: return []
    if (kind, q) in _PX: return _PX[(kind, q)]
    base = "https://api.pexels.com/videos/search" if kind == "v" else "https://api.pexels.com/v1/search"
    for k in range(6):
        try:
            d = json.loads(get(f"{base}?query={urllib.parse.quote(q)}&orientation=portrait&per_page=30", {"Authorization": PEXELS}, tries=1))
            break
        except Exception as e:
            if "429" in str(e): print("  Pexels : trop d'appels, pause 10 min"); time.sleep(600)
            elif k == 5: raise
            else: time.sleep(3)
    PX_APPELS[0] += 1
    _PX[(kind, q)] = d.get("videos" if kind == "v" else "photos", [])
    return _PX[(kind, q)]


def pexels_video(q, i=0):
    vs = _pexels("v", q)
    for v in vs[i:] + vs[:i]:
        if ("pv", v["id"]) in DEJA or v.get("duration", 0) < 4: continue
        fs = [f for f in v["video_files"] if f.get("height") and f.get("width") and f["height"] >= f["width"] and 960 <= f["height"] <= 1920]
        if not fs: continue
        f = max(fs, key=lambda f: f["height"])
        DEJA.add(("pv", v["id"]))
        return {"url": f["link"], "type": "video", "vdur": v["duration"], "credit": f"Pexels — {v.get('user', {}).get('name', '')}"}
    return None


def pexels_photo(q, i=0):
    ps = _pexels("p", q)
    for p in ps[i:] + ps[:i]:
        if ("pp", p["id"]) in DEJA: continue
        DEJA.add(("pp", p["id"]))
        return {"url": p["src"]["portrait"], "type": "image", "credit": f"Pexels — {p.get('photographer', '')}"}
    return None


def wiki(q):
    u = ("https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6&gsrlimit=12"
         f"&gsrsearch={urllib.parse.quote(q + ' filetype:bitmap')}&prop=imageinfo&iiprop=url|size|extmetadata&iiurlwidth=1080")
    d = json.loads(get(u))
    pages = sorted((d.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        if ("wk", p["title"]) in DEJA or ii.get("width", 0) < 500: continue
        DEJA.add(("wk", p["title"]))
        lic = ((ii.get("extmetadata") or {}).get("LicenseShortName") or {}).get("value", "")
        return {"url": ii.get("thumburl") or ii["url"], "type": "image", "credit": f"Wikimedia Commons — {lic}"}
    return None


_CG = {}
def casagiga(n, i=0):
    if n not in _CG:
        html = get(f"https://casagiga.com/fr/casagiga-{n}").decode("utf-8", "ignore")
        m = re.search(r'"photos":(\[.*?\])', html)
        _CG[n] = [p["url"].replace("\\/", "/") for p in json.loads(m.group(1))] if m else []
    ph = _CG[n]
    if not ph: return None
    u = ph[i % len(ph)]
    return {"url": u if u.startswith("http") else "https://casagiga.com" + u, "type": "image", "credit": f"CasaGiga {n}"}


def trouver(media, langue):
    """media : {"video": "q"} | {"photo": "q"} | {"wiki": "q"} | {"casagiga": n, "i": k} | {"url": "..."} ;
    chaque recherche retombe sur la suivante (vidéo → photo ; archives → photo)."""
    essais = []
    if media.get("resolu"): essais.append(lambda: media["resolu"])   # trouvé d'avance par usine/medias.py
    if "casagiga" in media: essais.append(lambda: casagiga(int(media["casagiga"]), int(media.get("i", 0))))
    if "url" in media: essais.append(lambda: {"url": media["url"], "type": "video" if media["url"].endswith(".mp4") else "image", "credit": media.get("credit", "")})
    if "wiki" in media: essais.append(lambda: wiki(media["wiki"]))
    if "video" in media: essais.append(lambda: pexels_video(media["video"]))
    q = media.get("photo") or media.get("video")   # jamais la requête d'archives sur Pexels (une Vierge pour « Mary Celeste »)
    if q: essais.append(lambda: pexels_photo(q))
    if media.get("repli_resolu"): essais.append(lambda: media["repli_resolu"])
    if media.get("repli"):
        essais.append(lambda: pexels_video(media["repli"]))
        essais.append(lambda: pexels_photo(media["repli"]))
    for e in essais:
        try:
            r = e()
            if r: return r
        except Exception as ex:
            print("  média, essai raté :", str(ex)[:120])
    return None


def telecharger(m, dst_sans_ext):
    ext = ".mp4" if m["type"] == "video" else ".jpg"
    dst = Path(str(dst_sans_ext) + ext)
    dst.write_bytes(get(m["url"]))
    if m["type"] == "image":   # tout en jpg 1080 de large (webp de CasaGiga compris)
        tmp = dst.with_suffix(".src")
        dst.rename(tmp)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp), "-vf", "scale='min(1440,iw)':-2", "-q:v", "3", str(dst)], check=True)
        tmp.unlink()
    else:   # vidéo : 1080×1920 max, 12 s max, sans son (plus léger à rendre)
        tmp = dst.with_suffix(".src.mp4")
        dst.rename(tmp)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp), "-t", "14", "-an", "-vf",
                        "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30", "-c:v", "libx264",
                        "-preset", "veryfast", "-crf", "23", str(dst)], check=True)
        tmp.unlink()
        m["vdur"] = min(14, float(m.get("vdur") or 14))
    return dst


# ---------------- une fiche ----------------
def fabriquer(fiche_path):
    fi = json.loads(Path(fiche_path).read_text())
    eid, place = fi["id"], fi["compte"]
    c = COMPTES[place]
    nom_voix = fi.get("voix") or c["voix"][0]
    # voix ElevenLabs : faite d'avance par la tâche de nuit (usine/voix_eleven.py), posée à côté de la fiche
    eleven = Path(fiche_path).parent / (fi.get("eleven") or {}).get("dossier", "-") if nom_voix.startswith("elevenlabs:") else None
    if eleven and not all((eleven / f"v{k}.{x}").exists() for k in range(len(fi["scenes"])) for x in ("mp3", "json")):
        eleven = None
    if place == "escalade" and not eleven:
        # CasaGiga : jamais de voix gratuite (Julien, 11/12/2026). Avant, on retombait ici en silence sur Edge.
        raise RuntimeError(f"REFUSÉ : {eid} n'a pas sa voix ElevenLabs (lancer usine/voix_eleven.py ; crédit ?) : aucune voix Edge pour CasaGiga")
    if not eleven: print("  voix Edge (gratuite)")
    if nom_voix not in VOIX:
        nom_voix_edge = fi.get("voix_edge") if fi.get("voix_edge") in VOIX else c["voix"][0]
        if not eleven: nom_voix = nom_voix_edge
    else:
        nom_voix_edge = nom_voix
    voix, rate = VOIX[nom_voix_edge]
    if any(x in voix for x in INTERDITES): raise RuntimeError("voix interdite")
    d = PUBLIC / eid
    d.mkdir(parents=True, exist_ok=True)
    morceaux, scenes, t = [], [], 0.25
    morceaux.append(0.25)
    quiz = fi.get("quiz")
    chrono_apres = int(quiz.get("chrono_apres", 0)) if quiz else -1
    q_info = None
    for k, s in enumerate(fi["scenes"]):
        mp3, wav = d / f"v{k}.mp3", d / f"v{k}.wav"
        if eleven:
            tempo = float(fi.get("tempo", 1.12))   # Julien, 07/12/2026 : « la voix, il faut qu'elle soit rapide, qu'elle comble tout »
            src = eleven / f"v{k}.mp3"
            if abs(tempo - 1) > 0.01:
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-filter:a", f"atempo={tempo}", str(mp3)], check=True)
            else:
                mp3.write_bytes(src.read_bytes())
            mots = [{**m, "d": m["d"] / tempo, "f": m["f"] / tempo} for m in recoller(json.loads((eleven / f"v{k}.json").read_text()))]
        else:
            mots = recoller(tts(pour_la_voix(s["texte"]), voix, rate, mp3))
        en_wav(mp3, wav)
        dur = duree_wav(wav)
        sc = {"debut": round(t, 3), "mots": [{"t": m["t"], "d": round(t + m["d"], 3), "f": round(t + m["f"], 3)} for m in mots]}
        if s.get("gros"): sc["gros"] = s["gros"]
        for cle in ("plan", "etiquette", "sous", "comparer", "bulle"):   # la mise « jouet » (3D) ; ignorés par les autres
            if s.get(cle): sc[cle] = s[cle]
        jouet_seul = fi.get("mise") == "jouet" and not s.get("media")   # un décor jouet sans vrai média : rien à chercher
        med = None if jouet_seul else trouver(s.get("media") or {"photo": fi.get("titre", "city night")}, c["langue"])
        if med:
            p = telecharger(med, d / f"m{k}")
            sc["media"] = {"type": med["type"], "src": f"{eid}/{p.name}"}
            if med.get("vdur"): sc["media"]["vdur"] = med["vdur"]
            sc["credit"] = med.get("credit", "")
        morceaux.append(wav); t += dur
        pause = float(s.get("pause", fi.get("pause", 0.12)))
        if k == chrono_apres:
            chrono = float(quiz.get("chrono", 5))
            q_info = {"question": quiz["question"], "choix": quiz["choix"], "bonne": int(quiz["bonne"]),
                      "chrono_debut": round(t, 3), "chrono_fin": round(t + chrono, 3)}
            pause = chrono
        elif s.get("chrono"):   # « jouet » : un compte à rebours sans choix (« devine le prix », réponse en commentaire)
            n = max(1, min(10, int(s["chrono"])))
            sc["chrono"] = {"d": round(t + 0.2, 3), "f": round(t + 0.2 + n, 3)}
            pause = n + 0.4
        morceaux.append(pause); t += pause
        puis = [m for m in (s.get("puis") or []) if m] if fi.get("mise") != "jouet" else []
        if puis and sc.get("media"):
            # Julien, 07/12/2026 : « tu montres la table, puis des gens qui mangent à table et qui s'éclatent » : la photo
            # de la maison d'abord (40 % de la scène, 1,4 s au moins), puis chaque média de « puis », à parts égales
            fin_sc, deb_sc = t, sc["debut"]
            dur_sc = fin_sc - deb_sc
            coupe1 = deb_sc + max(1.4, 0.4 * dur_sc) if dur_sc > 2.4 else fin_sc
            bornes = [deb_sc, coupe1] + [coupe1 + (fin_sc - coupe1) * (j + 1) / len(puis) for j in range(len(puis))]
            parts = [dict(sc)]
            for j, m in enumerate(puis):
                if bornes[j + 1] >= fin_sc - 0.3: break
                med2 = trouver(m, c["langue"])
                if not med2: continue
                p2 = telecharger(med2, d / f"m{k}p{j}")
                sub = {"debut": round(bornes[j + 1], 3), "media": {"type": med2["type"], "src": f"{eid}/{p2.name}"},
                       "credit": med2.get("credit", "")}
                if med2.get("vdur"): sub["media"]["vdur"] = med2["vdur"]
                parts.append(sub)
            for j, pa in enumerate(parts):   # chaque morceau garde ses mots (les sous-titres suivent)
                f_ = parts[j + 1]["debut"] if j + 1 < len(parts) else 1e9
                pa["mots"] = [m for m in sc["mots"] if pa["debut"] - 0.01 <= m["d"] < f_]
            scenes.extend(parts)
        else:
            scenes.append(sc)
    if scenes and "media" not in scenes[0]:
        raise RuntimeError("aucune image pour la première scène")
    if fi.get("mise") != "jouet":
        for k, sc in enumerate(scenes):   # une scène sans média garde celui d'avant
            if "media" not in sc and k: sc["media"] = scenes[k - 1].get("media")
    morceaux.append(0.6); t += 0.6
    assembler(morceaux, d / "voix.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(d / "voix.wav"), "-af", "loudnorm=I=-14:TP=-1.5",
                    "-c:a", "aac", "-b:a", "160k", str(d / "voix.m4a")], check=True)
    voulue = fi.get("mise", "plein")
    props = {"duree": round(t, 3), "audio": f"{eid}/voix.m4a", "mise": voulue, "scenes": scenes,
             "theme": {"couleur": fi.get("couleur") or c["couleur"], "fond": c["fond"]}, "etiquette": fi.get("etiquette")}
    if q_info: props["quiz"] = q_info
    if fi.get("ySous"): props["ySous"] = int(fi["ySous"])   # Instagram : la légende couvre le bas (quiz : 1300)
    OUT.mkdir(exist_ok=True)
    dst = OUT / f"{eid}.mp4"
    repli = None
    if voulue == "jouet" and not jouet_permis(place):
        repli = "interrupteur USINE_SANS_JOUET" if os.environ.get("USINE_SANS_JOUET") else f"plus de {JOUET_MAX} vidéos jouet pour {place} aujourd'hui"
    elif voulue == "jouet":
        for cle, defaut in (("marque", "Casa Giga" if place == "escalade" else None), ("slogan", None)):
            if fi.get(cle) or defaut: props[cle] = fi.get(cle) or defaut
        (d / "props-jouet.json").write_text(json.dumps(props, ensure_ascii=False))
        JOUET_FAITS[place] = JOUET_FAITS.get(place, 0) + 1
        try:
            rendre("src/jouet/index.ts", "Jouet", dst, d / "props-jouet.json", jouet=True)
        except Exception as e:   # garde-fou : la 3D ne casse jamais le lot, la fiche part en « plein »
            repli = f"rendu 3D raté : {str(e)[-200:]}"
    if voulue == "jouet" and not repli:
        mise = "jouet"
    else:
        mise = "plein" if voulue == "jouet" else voulue
        if repli: print("  jouet → plein :", repli)
        props["mise"] = "quiz" if q_info else mise
        rendre("src/index.ts", "Usine", dst, d / "props.json", props=props)
        if q_info: mise = "quiz"
    credits = sorted({s.get("credit", "") for s in scenes if s.get("credit")})
    r = {"id": eid, "compte": place, "video": str(dst.relative_to(RACINE)), "duree": props["duree"], "voix": nom_voix,
         "mise": mise, "credits": credits}
    if repli: r["mise_voulue"], r["repli"] = voulue, repli
    marquer_voix(dst, f"elevenlabs:{fi['eleven']['voice_id']}" if eleven else f"edge:{voix}")
    return r


def marquer_voix(video, moteur):
    """À côté de la vidéo, la voix vraiment dite (`<id>.voix`) : casa_programmer.py refuse toute vidéo CasaGiga sans « elevenlabs »."""
    Path(video).with_suffix(".voix").write_text(moteur + "\n")


# ---------------- le rendu Remotion ----------------
JOUET_MAX = 3   # 3D : lente (~10 min la vidéo de 40 s sur GitHub) → 3 par compte et par jour au plus
JOUET_FAITS = {}
JOUET_DELAI = int(os.environ.get("USINE_JOUET_DELAI", "2400"))   # au-delà, le rendu 3D est abandonné (repli « plein »)


def jouet_permis(place):
    if os.environ.get("USINE_SANS_JOUET"): return False   # interrupteur : tout en « plein »
    return JOUET_FAITS.get(place, 0) < JOUET_MAX


def rendre(entree, compo, dst, fprops, props=None, jouet=False):
    if props is not None:
        if props.get("mise") != "jouet":   # la mise « plein » veut une image à chaque scène, et pas les champs 3D
            for k, sc in enumerate(props["scenes"]):
                if "media" not in sc and k: sc["media"] = props["scenes"][k - 1].get("media")
        Path(fprops).write_text(json.dumps(props, ensure_ascii=False))
    cmd = ["npx", "remotion", "render", entree, compo, str(dst), f"--props={fprops}", "--log=error", "--crf=25"]
    if jouet: cmd += ["--gl=swangle", f"--timeout={int(os.environ.get('USINE_JOUET_TIMEOUT_MS', '120000'))}"]
    if os.environ.get("REMOTION_CHROME"): cmd.append(f"--browser-executable={os.environ['REMOTION_CHROME']}")
    if not jouet:
        subprocess.run(cmd, check=True, cwd=RACINE); return
    # 3D : dans son propre groupe de processus, pour tout arrêter (npx, node, Chrome) si le délai est dépassé
    pr = subprocess.Popen(cmd, cwd=RACINE, start_new_session=True)
    try:
        code = pr.wait(timeout=JOUET_DELAI)
    except subprocess.TimeoutExpired:
        os.killpg(pr.pid, signal.SIGKILL); pr.wait()
        raise RuntimeError(f"rendu 3D arrêté après {JOUET_DELAI} s")
    if code: raise RuntimeError(f"rendu 3D : code {code}")


def main():
    a = sys.argv[1:]
    cible = Path(a[0])
    compte = a[a.index("--compte") + 1] if "--compte" in a else None
    fiches = [cible] if cible.is_file() else sorted(cible.glob("*.json"))
    if compte: fiches = [f for f in fiches if json.loads(f.read_text())["compte"] == compte]
    if "--max" in a:   # dépôt encore privé : les minutes GitHub sont comptées (workflow usine.yml)
        fiches = fiches[:int(a[a.index("--max") + 1])]
    OUT.mkdir(exist_ok=True)
    bilan = OUT / f"fabrique-{compte or 'tout'}.jsonl"
    ok = 0
    for f in fiches:
        t0 = time.time()
        try:
            r = fabriquer(f); r["etat"] = "rendu"; ok += 1
        except Exception as e:
            r = {"id": f.stem, "etat": "échec", "erreur": str(e)[:300]}
        r["secondes"] = round(time.time() - t0)
        print(json.dumps(r, ensure_ascii=False))
        with open(bilan, "a") as o: o.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{ok}/{len(fiches)} rendues")
    if fiches and not ok: sys.exit(1)


if __name__ == "__main__":
    main()
