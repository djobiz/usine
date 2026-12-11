#!/usr/bin/env python3
"""Les commentaires d'une vidéo CasaGiga (TikTok @casagiga.fr), pour le jeu des abonnés (« La fête des abonnés » : les
prénoms reçus entrent dans l'épisode suivant) et les réponses aux commentaires.

    python3 usine/commentaires.py "La fête des abonnés, jour 1"     # le début de la légende de la vidéo

Trouve la vidéo dans l'historique Upload-Post (place `escalade`, légende qui commence par le texte donné), puis liste ses
commentaires (JSON : auteur, texte, likes), du plus aimé au moins aimé.
"""
import json, os, subprocess, sys

API = "https://api.upload-post.com/api"


def get(path):
    r = subprocess.run(["curl", "-sS", "-m", "40", "-H", "Authorization: Apikey " + os.environ["UPLOAD_POST_API_KEY"], API + path],
                       capture_output=True, text=True)
    try: return json.loads(r.stdout)
    except Exception: return {}


def main():
    debut = sys.argv[1].strip().lower()
    vid = None
    for page in range(1, 8):
        for h in get(f"/uploadposts/history?page={page}&limit=50").get("history", []):
            if h.get("profile_username") == "escalade" and (h.get("post_title") or h.get("title") or "").strip().lower().startswith(debut):
                vid = h.get("platform_post_id"); break
        if vid: break
    if not vid: sys.exit("vidéo introuvable dans l'historique (pas encore publiée ?)")
    out, apres = [], ""
    for _ in range(10):
        d = get(f"/uploadposts/comments?platform=tiktok&user=escalade&post_id={vid}&limit=50" + (f"&after={apres}" if apres else ""))
        for c in d.get("comments", []):
            out.append({"auteur": c.get("username") or c.get("display_name") or (c.get("user") or {}).get("display_name"),
                        "texte": c.get("text") or c.get("message"), "likes": c.get("like_count") or c.get("likes") or 0})
        apres = (d.get("pagination") or {}).get("next_cursor")
        if not apres: break
    out.sort(key=lambda c: -int(c["likes"] or 0))
    print(json.dumps({"video": vid, "commentaires": out}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
