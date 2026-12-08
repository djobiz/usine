#!/usr/bin/env python3
"""Programmer sur Upload-Post les vidéos rendues d'un compte, étalées sur la journée de son public.

    python3 usine/envoyer.py fiches/2026-12-03 --compte mars [--essai]

Lit out/fabrique-<compte>.jsonl (les vidéos rendues), la fiche de chacune (légende, heure voulue), et
journal/envois.jsonl (jamais deux fois le même id). Créneaux : sur les 24 h du jour chez le public du compte (Julien, 08/12/2026 :
« tu étales sur 24 heures » ; l'idée que la nuit ne prend pas n'était pas prouvée, le bilan jugera par tranche),
répartis à intervalles réguliers (± 20 min au hasard), 50 min d'écart au moins. Plafond : la cadence du compte
(usine/cadence.py : 5 par jour au 07/12/2026, +1 par semaine, 15 au plus ; Julien, 06/12/2026). Écrit out/envois-<compte>.jsonl (versé au journal par le travail « bilan »).
`--essai` : tout sauf l'envoi.
"""
import json, os, random, subprocess, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

RACINE = Path(__file__).resolve().parent.parent
API = "https://api.upload-post.com/api"
COMPTES = json.loads((RACINE / "usine" / "comptes.json").read_text())
sys.path.insert(0, str(RACINE / "usine"))
from cadence import par_jour   # Julien, 06/12/2026 : 5 par jour, +1 par semaine (à 15 d'un coup, seule la 1re prenait)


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
    debut = datetime.fromisoformat(f"{jour}T00:00").replace(tzinfo=tz)   # 24 h (Julien, 08/12/2026)
    fin = debut + timedelta(days=1)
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
    rendues = list({r["id"]: r for r in rendues}.values())   # un id rendu deux fois (fiches repoussées) ne part qu'une fois
    assets = None
    for r in rendues:   # la vidéo n'est pas là : la reprendre dans la release du jour (API REST : le GraphQL est fermé ici)
        v = RACINE / r["video"]
        if not v.exists() and not essai:
            if assets is None:
                q = subprocess.run(["gh", "api", f"repos/djobiz/usine/releases/tags/lot-{jour_dir.name}", "--jq",
                                    "[.assets[] | {(.name): .id}] | add"], capture_output=True, text=True)
                assets = json.loads(q.stdout or "{}") or {}
            if v.name in assets:
                v.parent.mkdir(parents=True, exist_ok=True)
                with open(v, "wb") as o:
                    subprocess.run(["gh", "api", "-H", "Accept: application/octet-stream",
                                    f"repos/djobiz/usine/releases/assets/{assets[v.name]}"], stdout=o)
    rendues = [r for r in rendues if essai or (RACINE / r["video"]).exists()]
    faits = deja_envoyes()
    # une vidéo déjà programmée ce jour-là hors du lot (faite à la main dans un chat, ex. le château du 08/12) compte dans la cadence
    j = RACINE / "journal" / "envois.jsonl"
    hors_lot = sum(1 for l in (j.read_text().splitlines() if j.exists() else []) if l.strip()
                   and (e := json.loads(l)).get("compte") == compte and str(e.get("creneau", "")).startswith(jour)
                   and e.get("etat") == "programmé" and e["id"] not in fiches)
    rendues = [r for r in rendues if r["id"] not in faits][:max(0, par_jour(compte, jour, COMPTES) - hors_lot)]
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
                 "levier": fi.get("levier"), "appel": fi.get("appel"), "mise_voulue": r.get("mise_voulue"),
                 "reponse": {k: str(rep.get(k))[:300] for k in ("request_id", "job_id", "scheduled_post_id", "message", "error", "brut", "essai") if rep.get(k)}}
        with open(sortie, "a") as o: o.write(json.dumps(ligne, ensure_ascii=False) + "\n")
        print(f"{etat} : {r['id']} → {c['tiktok']} à {t:%d/%m %H:%M} ({c['fuseau']})", "" if etat == "programmé" else json.dumps(rep)[:300])


if __name__ == "__main__":
    main()
