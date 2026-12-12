#!/usr/bin/env python3
"""Programmer une vidéo CasaGiga (décision de Julien du 11/12/2026 : 3 à 5 par jour, 3 h d'écart au moins, jamais de
rafale) sur Upload-Post : TikTok @casagiga.fr (place `escalade`), plus le Reel Instagram à 20 h (Paris) pour la fiche marquée `"reel": true`
(une par jour), dès que `casagiga-ig` est relié.

    python3 usine/casa_programmer.py <fiche.json> <video.mp4> [--essai]

L'heure vient de la fiche (`jour`, `heure`, heure de Paris). Refuse : une heure passée, moins de 3 h d'une autre vidéo
CasaGiga déjà programmée, plus de 5 le même jour, et **toute vidéo dont la voix n'est pas ElevenLabs** (Julien, 11/12/2026 :
jamais de voix gratuite ; preuve : `<video>.voix` écrit par fabriquer.py / casa.py, ou la voix de l'épisode pour la fête). Écrit journal/envois.jsonl (une ligne, état programmé ou échec).
"""
import json, os, subprocess, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

RACINE = Path(__file__).resolve().parent.parent
API = "https://api.upload-post.com/api"
PARIS = ZoneInfo("Europe/Paris")
JOURNAL = RACINE / "journal" / "envois.jsonl"
ECART_H, MAX_JOUR = 3, 5


def api(*args):
    r = subprocess.run(["curl", "-sS", "--max-time", "900", "--retry", "2", *args,
                        "-H", "Authorization: Apikey " + os.environ["UPLOAD_POST_API_KEY"]], capture_output=True, text=True)
    try: return json.loads(r.stdout)
    except Exception: return {"brut": r.stdout[:400], "err": r.stderr[:300]}


def deja():
    """Les créneaux CasaGiga déjà programmés (journal) ; la file d'Upload-Post en plus."""
    out = []
    if JOURNAL.exists():
        for l in JOURNAL.read_text().splitlines():
            if not l.strip(): continue
            e = json.loads(l)
            if e.get("compte") == "escalade" and e.get("etat") == "programmé":
                try: out.append((e["id"], datetime.fromisoformat(e["creneau"])))
                except Exception: pass
    for p in api(API + "/uploadposts/schedule").get("scheduled_posts", []) or []:
        if p.get("profile_username") == "escalade" and p.get("scheduled_date"):
            try:
                x = datetime.fromisoformat(p["scheduled_date"].replace("Z", "+00:00"))
                out.append((p.get("job_id"), x if x.tzinfo else x.replace(tzinfo=timezone.utc)))
            except Exception: pass
    return out


def voix_payante(fi, video):
    """La serrure de la voix : renvoie le moteur si ElevenLabs, sinon arrête tout (avant, une vidéo en Edge partait en silence)."""
    if fi.get("episode"):   # la fête des abonnés : un épisode de vie/fabrique/remotion/essais
        ep = json.loads((Path("/home/user") / fi["episode"] / "episode.json").read_text())
        v = ep.get("voix") or {}
        moteur = "edge" if v.get("moteur") == "edge" else f"elevenlabs:{v.get('id')}"
    else:
        marque = video.with_suffix(".voix")
        moteur = marque.read_text().strip() if marque.exists() else "inconnue (pas de .voix à côté de la vidéo)"
    if not moteur.startswith("elevenlabs:"):
        sys.exit(f"REFUSÉ : {fi['id']} a la voix « {moteur} » : jamais de voix gratuite sur CasaGiga (Julien, 11/12/2026). "
                 "Refaire la voix avec ElevenLabs (usine/voix_eleven.py, casa.py) ; crédit vide → Julien recharge.")
    return moteur


def main():
    a = sys.argv[1:]; essai = "--essai" in a
    fi = json.loads(Path(a[0]).read_text()); video = Path(a[1])
    eid = fi["id"]
    moteur = voix_payante(fi, video)
    t = datetime.fromisoformat(f"{fi['jour']}T{fi['heure']}").replace(tzinfo=PARIS)
    if t < datetime.now(timezone.utc) + timedelta(minutes=15): sys.exit(f"REFUSÉ : {t:%d/%m %H:%M} est passé")
    autres = [(i, x) for i, x in deja() if i != eid]
    if any(i == eid for i, _ in deja()): sys.exit(f"REFUSÉ : {eid} est déjà programmée")
    proche = [x for _, x in autres if abs((x - t).total_seconds()) < ECART_H * 3600]
    if proche: sys.exit(f"REFUSÉ : moins de {ECART_H} h d'une autre vidéo ({proche[0].astimezone(PARIS):%d/%m %H:%M})")
    meme = {x.astimezone(timezone.utc).replace(second=0, microsecond=0) for _, x in autres if x.astimezone(PARIS).date() == t.date()}  # journal et file : un créneau compte une fois
    if len(meme) >= MAX_JOUR: sys.exit(f"REFUSÉ : déjà {len(meme)} vidéos le {t:%d/%m}")
    profils = {p.get("username"): (p.get("social_accounts") or {}) for p in api(API + "/uploadposts/users").get("profiles", [])}
    ig = bool((profils.get("casagiga-ig") or {}).get("instagram"))
    champs = {"user": "escalade", "platform[]": "tiktok", "title": fi["legende"][:2100], "privacy_level": "PUBLIC_TO_EVERYONE",
              "is_aigc": "true" if fi.get("ia") else "false", "async_upload": "true",
              "scheduled_date": t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"), "timezone": "UTC"}
    args = ["-X", "POST", API + "/upload", "-H", f"Idempotency-Key: casa-{eid}", "-F", f"video=@{video}"]
    for k, v in champs.items(): args += ["--form-string", f"{k}={v}"]
    rep = {"essai": True} if essai else api(*args)
    rid = rep.get("request_id") or rep.get("job_id") or rep.get("scheduled_post_id")
    etat = "essai" if essai else ("programmé" if (rid or rep.get("success")) else "échec")
    ig = ig and bool(fi.get("reel"))   # spec §3 : une vidéo du jour (« reel »: true) en Reel le même jour à 20 h
    if ig and not essai:   # le Reel Instagram : même fichier, profil à part (Upload-Post envoie le fichier brut)
        t_ig = datetime.fromisoformat(f"{fi['jour']}T20:00").replace(tzinfo=PARIS)
        champs_ig = {"user": "casagiga-ig", "platform[]": "instagram", "media_type": "REELS", "title": fi["legende"][:2100],
                     "async_upload": "true", "scheduled_date": t_ig.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"), "timezone": "UTC"}
        a2 = ["-X", "POST", API + "/upload", "-H", f"Idempotency-Key: casa-ig-{eid}", "-F", f"video=@{video}"]
        for k, v in champs_ig.items(): a2 += ["--form-string", f"{k}={v}"]
        rep["instagram"] = api(*a2)
    ligne = {"id": eid, "compte": "escalade", "tiktok": "@casagiga.fr", "creneau": t.isoformat(timespec="minutes"),
             "le": datetime.now(timezone.utc).isoformat(timespec="minutes"), "etat": etat, "mise": fi.get("mise"),
             "format": fi.get("format"), "appel": fi.get("appel"), "voix": moteur, "debut_legende": fi["legende"][:60], "instagram": ig,
             "reponse": {k: str(rep.get(k))[:300] for k in ("request_id", "job_id", "scheduled_post_id", "message", "error", "brut", "instagram") if rep.get(k)}}
    if not essai:
        JOURNAL.parent.mkdir(exist_ok=True)
        with open(JOURNAL, "a") as o: o.write(json.dumps(ligne, ensure_ascii=False) + "\n")
    print(f"{etat} : {eid} → @casagiga.fr le {t:%d/%m à %H:%M} (Paris){' + Reel Instagram' if ig else ''}",
          "" if etat in ("programmé", "essai") else json.dumps(rep)[:400])


if __name__ == "__main__":
    main()
