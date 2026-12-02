#!/usr/bin/env python3
"""Programmer sur Upload-Post les vidéos rendues d'un compte, étalées sur la journée de son public.

    python3 usine/envoyer.py fiches/2026-12-03 --compte mars [--essai]

Lit out/fabrique-<compte>.jsonl (les vidéos rendues), la fiche de chacune (légende, heure voulue), et
journal/envois.jsonl (jamais deux fois le même id). Créneaux : de 7 h 30 à 22 h 30 chez le public du compte,
répartis à intervalles réguliers (± 20 min au hasard), 50 min d'écart au moins. Plafond : 12 par compte et par jour
(TikTok coupe vers 15 par API). Écrit out/envois-<compte>.jsonl (versé au journal par le travail « bilan »).
`--essai` : tout sauf l'envoi.
"""
import json, os, random, subprocess, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

RACINE = Path(__file__).resolve().parent.parent
API = "https://api.upload-post.com/api"
COMPTES = json.loads((RACINE / "usine" / "comptes.json").read_text())
PLAFOND = 12


def api(*args):
    r = subprocess.run(["curl", "-sS", "--max-time", "900", "--retry", "2", *args,
                        "-H", "Authorization: Apikey " + os.environ["UPLOAD_POST_API_KEY"]], capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {"brut": r.stdout[:400], "err": r.stderr[:300]}


def deja_envoyes():
    j = RACINE / "journal" / "envois.jsonl"
    if not j.exists(): return set()
    return {json.loads(l)["id"] for l in j.read_text().splitlines() if l.strip() and json.loads(l).get("etat") in ("programmé", "envoyé")}


def creneaux(n, jour, tz, heures=None):
    debut = datetime.fromisoformat(f"{jour}T07:30").replace(tzinfo=tz)
    fin = datetime.fromisoformat(f"{jour}T22:30").replace(tzinfo=tz)
    tot = (fin - debut).total_seconds()
    out = []
    for k in range(n):
        if heures and heures[k]:
            out.append(datetime.fromisoformat(f"{jour}T{heures[k]}").replace(tzinfo=tz)); continue
        t = debut + timedelta(seconds=tot * (k + 0.5) / n + random.uniform(-1200, 1200))
        out.append(t)
    out.sort()
    tot_min = datetime.now(timezone.utc) + timedelta(minutes=20)
    res, prev = [], None
    for t in out:   # jamais dans le passé, jamais à moins de 50 min de la précédente
        t = max(t, tot_min.astimezone(tz))
        if prev and t < prev + timedelta(minutes=50): t = prev + timedelta(minutes=50 + random.randint(0, 15))
        res.append(t); prev = t
    return res


def main():
    a = sys.argv[1:]
    jour_dir = Path(a[0]); compte = a[a.index("--compte") + 1]; essai = "--essai" in a
    c = COMPTES[compte]; tz = ZoneInfo(c["fuseau"])
    jour = jour_dir.name if jour_dir.name[:2] == "20" else datetime.now(tz).date().isoformat()
    fiches = {json.loads(f.read_text())["id"]: json.loads(f.read_text()) for f in jour_dir.glob("*.json")}
    fab = RACINE / "out" / f"fabrique-{compte}.jsonl"
    if not fab.exists(): fab = RACINE / "journal" / "fabrique.jsonl"   # envoi depuis la tâche de nuit, après le rendu GitHub
    rendues = [json.loads(l) for l in fab.read_text().splitlines() if l.strip()] if fab.exists() else []
    rendues = [r for r in rendues if r.get("etat") == "rendu" and r.get("compte") == compte and r["id"] in fiches]
    for r in rendues:   # la vidéo n'est pas là : la reprendre dans la release du jour
        v = RACINE / r["video"]
        if not v.exists() and not essai:
            v.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["gh", "release", "download", f"lot-{jour_dir.name}", "-R", "djobiz/usine", "-p", v.name,
                            "-D", str(v.parent), "--clobber"], capture_output=True)
    rendues = [r for r in rendues if essai or (RACINE / r["video"]).exists()]
    faits = deja_envoyes()
    rendues = [r for r in rendues if r["id"] not in faits][:PLAFOND]
    if not rendues: print("rien à envoyer"); return
    profils = {p.get("username"): (p.get("social_accounts") or {}) for p in api(API + "/uploadposts/users").get("profiles", [])}
    sa = profils.get(compte) or {}
    if not sa.get("tiktok") and not essai: sys.exit(f"REFUSÉ : la place {compte} n'est pas reliée à TikTok")
    slots = creneaux(len(rendues), jour, tz, [fiches.get(r["id"], {}).get("heure") for r in rendues])
    sortie = RACINE / "out" / f"envois-{compte}.jsonl"
    for r, t in zip(rendues, slots):
        fi = fiches.get(r["id"], {})
        legende = fi.get("legende", "").strip()
        if r.get("credits"): legende += "\n\n📷 " + ", ".join(r["credits"])[:300]
        champs = {"user": compte, "platform[]": "tiktok", "title": legende[:2100], "privacy_level": "PUBLIC_TO_EVERYONE",
                  "is_aigc": "false", "async_upload": "true",
                  "scheduled_date": t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"), "timezone": "UTC"}
        args = ["-X", "POST", API + "/upload", "-H", f"Idempotency-Key: usine-{r['id']}", "-F", f"video=@{RACINE / r['video']}"]
        for k, v in champs.items(): args += ["-F", f"{k}={v}"]
        if sa.get("instagram"): args += ["-F", "platform[]=instagram", "-F", "media_type=REELS"]
        if sa.get("youtube"): args += ["-F", "platform[]=youtube", "-F", f"youtube_title={(fi.get('titre') or legende)[:95]}", "-F", "privacyStatus=public"]
        if essai:
            rep, etat = {"essai": True}, "essai"
        else:
            rep = api(*args)
            rid = rep.get("request_id") or rep.get("job_id") or rep.get("scheduled_post_id")
            etat = "programmé" if (rid or rep.get("success")) else "échec"
        ligne = {"id": r["id"], "compte": compte, "tiktok": c["tiktok"], "creneau": t.isoformat(timespec="minutes"),
                 "le": datetime.now(timezone.utc).isoformat(timespec="minutes"), "etat": etat, "duree": r.get("duree"),
                 "mise": r.get("mise"), "voix": r.get("voix"), "debut_legende": legende[:60], "format": fi.get("format"), "angle": fi.get("angle"),
                 "reponse": {k: str(rep.get(k))[:300] for k in ("request_id", "job_id", "scheduled_post_id", "message", "error", "brut", "essai") if rep.get(k)}}
        with open(sortie, "a") as o: o.write(json.dumps(ligne, ensure_ascii=False) + "\n")
        print(f"{etat} : {r['id']} → {c['tiktok']} à {t:%d/%m %H:%M} ({c['fuseau']})", "" if etat == "programmé" else json.dumps(rep)[:300])


if __name__ == "__main__":
    main()
