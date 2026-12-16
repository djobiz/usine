#!/usr/bin/env python3
"""Les vues de chaque vidéo de l'usine (Upload-Post), en un tableau court pour l'écriture de la nuit.

    python3 usine/bilan.py            # écrit bilan/AAAA-MM-JJ.md et ajoute les relevés à bilan/vues.jsonl

Relie chaque envoi du journal (journal/envois.jsonl, 5 derniers jours) à sa vidéo publiée (historique Upload-Post :
même place, même début de légende), puis lit ses vues. Le .md est ce que Claude lit la nuit : le moins de mots possible.
"""
import json, os, subprocess, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "usine"))
API = "https://api.upload-post.com/api"


def get(path):
    r = subprocess.run(["curl", "-sS", "-m", "40", "-H", "Authorization: Apikey " + os.environ["UPLOAD_POST_API_KEY"], API + path],
                       capture_output=True, text=True)
    try: return json.loads(r.stdout)
    except Exception: return {}


CALIBRAGE = ("mode", "mise", "medias", "voix", "format", "levier", "appel", "heure", "rythme", "duree")   # Julien, 05 et 07/12/2026 : voir ce qui marche, compte par compte


def tranche(creneau):
    """L'heure du public, par tranche (07/12/2026 : le 06/12, seules les vidéos de 22 h avaient pris)."""
    try: h = datetime.fromisoformat(creneau).hour
    except Exception: return None
    return "nuit" if h < 6 else "matin" if h < 11 else "midi" if h < 14 else "après-midi" if h < 18 else "soir" if h < 21 else "fin de soirée"


def fiche(eid):
    """2026-12-05-escalade-03 → fiches/2026-12-05/escalade-03.json"""
    f = RACINE / "fiches" / eid[:10] / f"{eid[11:]}.json"
    try: return json.loads(f.read_text())
    except Exception: return {}


def moyennes(ls):
    """Une ligne par champ du calibrage : la moyenne des vues de chaque valeur (nombre de vidéos entre parenthèses)."""
    out = []
    for k in CALIBRAGE:
        g = defaultdict(list)
        for x in ls:
            if x.get("vues") is not None: g[str(x.get(k) or "?")[:40]].append(x)
        if not g: continue
        def m(xs): return sum(x["vues"] for x in xs) / len(xs)
        def eng(xs):   # likes + commentaires + partages pour 100 vues (ceux qui ont regardé et réagi)
            v = sum(x["vues"] for x in xs); return round(100 * sum((x.get("likes") or 0) + (x.get("commentaires") or 0) + (x.get("partages") or 0) for x in xs) / v, 1) if v else 0
        out.append(f"- par {k} : " + " · ".join(f"{v} {round(m(xs))} ({len(xs)}, {eng(xs)} %)"
                                              for v, xs in sorted(g.items(), key=lambda kv: -m(kv[1]))))
    return out


def main():
    j = RACINE / "journal" / "envois.jsonl"
    envois = [json.loads(l) for l in j.read_text().splitlines() if l.strip()] if j.exists() else []
    depuis = datetime.now(timezone.utc) - timedelta(days=5)
    envois = [e for e in envois if e.get("etat") == "programmé" and datetime.fromisoformat(e["creneau"]) >= depuis]
    hist = []
    for page in range(1, 9):
        lot = get(f"/uploadposts/history?page={page}&limit=50").get("history", [])
        hist += lot
        if len(lot) < 50: break
    lignes, maintenant = [], datetime.now(timezone.utc)
    for e in envois:   # les champs du calibrage viennent de la fiche (les vieux envois ne les ont pas tous)
        fi = fiche(e["id"])
        if fi and not fi.get("medias"):
            from algo import medias_de
            fi["medias"] = medias_de(fi)
        e["heure"] = tranche(e.get("creneau"))
        n_img = sum(1 + len(s.get("puis") or []) for s in fi.get("scenes") or [])   # le rythme : images par 10 s
        if n_img and e.get("duree"):
            r = 10 * n_img / float(e["duree"])
            e["rythme"] = "lent (<2/10 s)" if r < 2 else "moyen (2-3/10 s)" if r < 3 else "rapide (3+/10 s)"
        if e.get("duree"):
            d_ = float(e["duree"]); e["duree"] = "<30 s" if d_ < 30 else "30-45 s" if d_ < 45 else "45 s +"
        for k in CALIBRAGE:
            if not e.get(k) and fi.get(k): e[k] = fi[k]
    for e in envois:
        rid = (e.get("reponse") or {}).get("request_id")   # d'abord l'identifiant d'envoi : deux légendes peuvent commencer pareil (le jeu)
        h = next((h for h in hist if rid and h.get("request_id") == rid and h.get("platform") == "tiktok"), None) or \
            next((h for h in hist if h.get("profile_username") == e["compte"] and h.get("platform") == "tiktok"
                  and (h.get("post_title") or "")[:60] == e.get("debut_legende")), None)
        if not h:
            lignes.append({**e, "vues": None, "statut": "pas encore en ligne" if datetime.fromisoformat(e["creneau"]) > maintenant else "introuvable"})
            continue
        if not h.get("success"):
            lignes.append({**e, "vues": None, "statut": f"échec : {h.get('error_message')}"}); continue
        m = get(f"/uploadposts/post-analytics?user={e['compte']}&platform=tiktok&platform_post_id={h['platform_post_id']}")
        pm = ((m.get("platforms") or {}).get("tiktok") or {}).get("post_metrics") or {}
        lignes.append({**e, "vues": pm.get("views"), "likes": pm.get("likes"), "commentaires": pm.get("comments"),
                       "partages": pm.get("shares"), "url": h.get("post_url"), "statut": "en ligne"})
    jour = datetime.now(timezone(timedelta(hours=4))).date().isoformat()
    (RACINE / "bilan").mkdir(exist_ok=True)
    with open(RACINE / "bilan" / "vues.jsonl", "a") as o:
        for l in lignes:
            if l.get("vues") is not None:
                o.write(json.dumps({"releve": maintenant.isoformat(timespec="minutes"), "id": l["id"], "compte": l["compte"],
                                    "vues": l["vues"], "likes": l.get("likes"), "commentaires": l.get("commentaires"),
                                    "partages": l.get("partages")}, ensure_ascii=False) + "\n")
    par = defaultdict(list)
    for l in lignes: par[l["compte"]].append(l)
    out = [f"# Bilan de l'usine — {jour}", "", "Vues TikTok des 5 derniers jours (relevé Upload-Post). Par compte : la moyenne des vues par mise, voix, format,",
           "levier et appel (nombre de vidéos entre parenthèses), puis id · format · mise · levier · appel · vues · likes · comm.", ""]
    for c, ls in sorted(par.items(), key=lambda kv: -sum((x.get("vues") or 0) for x in kv[1])):
        vs = [x["vues"] for x in ls if x.get("vues") is not None]
        out.append(f"## {c} — moyenne {round(sum(vs) / len(vs)) if vs else '—'} sur {len(vs)} en ligne")
        out += moyennes(ls)
        for x in sorted(ls, key=lambda x: -(x.get("vues") or -1)):
            out.append(f"- {x['id']} · {x.get('format') or '?'} · {x.get('mise')} · {x.get('levier') or '?'} · {x.get('appel') or '?'} · "
                       + (f"{x['vues']} · {x.get('likes')} · {x.get('commentaires')}" if x.get("vues") is not None else x["statut"]))
        out.append("")
    top = sorted([l for l in lignes if l.get("vues")], key=lambda l: -l["vues"])[:8]
    if top:
        out += ["## Les 8 meilleures", *[f"- {l['vues']} — {l['id']} ({l['compte']}, {l.get('format')}) : {l.get('angle') or ''}" for l in top], ""]
    (RACINE / "bilan" / f"{jour}.md").write_text("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
