#!/usr/bin/env python3
"""L'algorithme de diffusion : le plan du jour, compte par compte (Julien, 07/12/2026).

    python3 usine/algo.py AAAA-MM-JJ        # écrit plans/AAAA-MM-JJ.json et l'affiche

Julien : « tu devrais avoir ton propre algorithme, comme celui de TikTok » ; garder ce qui marche, mais laisser
toujours une chance à une vidéo différente de percer (comme « En vrac » dans Themascan : une carte sur quatre explore).

Pour chaque compte, autant de créneaux que la cadence (usine/cadence.py), chacun avec un `mode` :
- `exploite` : pour chaque réglage (format, levier, mise, médias, appel), une valeur déjà essayée, tirée au sort selon
  ses vues (échantillonnage de Thompson sur log(1 + vues)) : ce qui marche sort le plus souvent, sans jamais tout figer ;
- `explore` : le format et un autre réglage pris parmi les moins essayés de la `carte` (jamais essayé d'abord) ;
- `libre` (un par jour dès 4 créneaux) : un format neuf, inventé par Claude dans l'identité du compte ; s'il marche,
  Claude l'ajoute aux `formats` de la carte.
Environ 60 % exploite, 40 % explore et libre, au moins un créneau qui n'exploite pas par compte et par jour.

Ce qui compte : le dernier relevé de chaque vidéo (bilan/vues.jsonl), seulement si elle avait au moins 20 h au
relevé. Les journées faussées par le flot de 15 vidéos (05 et 06/12/2026) ne comptent pas.
Le tirage est fixé par le jour et le compte : relancer donne le même plan.
"""
import json, math, random, sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "usine"))
from cadence import par_jour

MISES = ["plein", "cadre", "journal", "jouet"]
APPELS = ["commente ton chiffre", "tague un ami", "partage", "abonne-toi", "aucun"]
MEDIAS = ["vidéos", "photos", "archives", "mêlé"]
FAUSSES = ("2026-12-05", "2026-12-06")   # le flot de 15 par compte : les vues ne disent rien du contenu
AGE_MIN = timedelta(hours=20)
DIMS = ("format", "levier", "mise", "medias", "appel")


def medias_de(fi):
    """La famille de médias dominante d'une fiche : vidéos, photos (Pexels ou CasaGiga), archives (wiki), mêlé."""
    n = defaultdict(int)
    for s in fi.get("scenes") or []:
        m = s.get("media") or {}
        if "video" in m: n["vidéos"] += 1
        elif "photo" in m or "casagiga" in m: n["photos"] += 1
        elif "wiki" in m: n["archives"] += 1
    tot = sum(n.values())
    if not tot: return "mêlé"
    k, v = max(n.items(), key=lambda kv: kv[1])
    return k if v / tot >= 0.6 else "mêlé"


def historique():
    """{compte: [(fiche, score)]} : les vidéos jugeables (assez vieilles, hors journées faussées)."""
    envois = {}
    j = RACINE / "journal" / "envois.jsonl"
    if j.exists():
        for l in j.read_text().splitlines():
            if l.strip():
                e = json.loads(l)
                if e.get("etat") == "programmé": envois[e["id"]] = e
    dernier = {}
    v = RACINE / "bilan" / "vues.jsonl"
    if v.exists():
        for l in v.read_text().splitlines():
            if l.strip():
                x = json.loads(l); dernier[x["id"]] = x
    out = defaultdict(list)
    for i, x in dernier.items():
        if i.startswith(FAUSSES) or x.get("vues") is None or i not in envois: continue
        try:
            age = datetime.fromisoformat(x["releve"]) - datetime.fromisoformat(envois[i]["creneau"])
        except Exception:
            continue
        if age < AGE_MIN: continue
        f = RACINE / "fiches" / i[:10] / f"{i[11:]}.json"
        try: fi = json.loads(f.read_text())
        except Exception: continue
        fi.setdefault("medias", medias_de(fi))
        out[x["compte"]].append((fi, math.log1p(x["vues"])))
    return out


def stats(vids, dim):
    g = defaultdict(list)
    for fi, s in vids: g[str(fi.get(dim) or "?")].append(s)
    return g


def tirer(rng, valeurs, g, mu):
    """Thompson : moyenne a posteriori (a priori = la moyenne du compte, poids 1) + bruit qui fond avec les essais."""
    essayes = [v for v in valeurs if g.get(v)]   # exploiter = parmi ce qui a déjà des vues (l'exploration fait le reste)
    best, bv = None, -1e9
    for v in (essayes or valeurs):
        xs = g.get(v, [])
        m = (sum(xs) + mu) / (len(xs) + 1)
        t = rng.gauss(m, 0.8 / math.sqrt(len(xs) + 1))
        if t > bv: best, bv = v, t
    return best


def moins_essaye(rng, valeurs, g):
    k = min(len(g.get(v, [])) for v in valeurs)
    return rng.choice([v for v in valeurs if len(g.get(v, [])) == k])


def plan_compte(c, conf, n, vids, jour):
    carte = conf.get("carte") or {}
    rng = random.Random(f"{jour}-{c}")
    mu = sum(s for _, s in vids) / len(vids) if vids else 4.0
    st = {d: stats(vids, d) for d in DIMS}
    jmax = int(carte.get("jouet_max", 1))
    choix = {
        "format": list(dict.fromkeys(carte.get("formats") or [k for k in st["format"] if k != "?"] or ["libre"])),
        "levier": list(dict.fromkeys(carte.get("leviers") or [k for k in st["levier"] if k != "?"] or ["libre"])),
        "mise": MISES,
        "medias": carte.get("medias") or MEDIAS,
        "appel": APPELS,
    }
    for d in ("format", "levier"):   # ce qui a été essayé hors de la carte reste jouable s'il a marché
        for k in st[d]:
            if k != "?" and k not in choix[d] and sum(st[d][k]) / len(st[d][k]) > mu: choix[d].append(k)
    n_autres = max(1, round(n * 0.4)) if n else 0
    modes = ["exploite"] * (n - n_autres) + (["libre"] if n >= 4 else []) + ["explore"] * (n_autres - (1 if n >= 4 else 0))
    rng.shuffle(modes)
    out, jouets, appels = [], 0, defaultdict(int)
    for k, mode in enumerate(modes):
        s = {d: tirer(rng, choix[d], st[d], mu) for d in DIMS}
        if mode == "explore":
            s["format"] = moins_essaye(rng, choix["format"], st["format"])
            autre = rng.choice(("levier", "mise", "medias"))
            s[autre] = moins_essaye(rng, choix[autre], st[autre])
        elif mode == "libre":
            s["format"] = "libre"
            s["mise"] = moins_essaye(rng, choix["mise"], st["mise"])
        if s["mise"] == "jouet":
            if jouets >= jmax: s["mise"] = tirer(rng, [m for m in MISES if m != "jouet"], st["mise"], mu)
            else: jouets += 1
        if s["mise"] == "jouet": s["medias"] = "mêlé"
        if appels[s["appel"]] >= 2 and s["appel"] != "aucun":   # on les fait tourner
            s["appel"] = min(APPELS, key=lambda a: (appels[a], rng.random()))
        appels[s["appel"]] += 1
        out.append({"n": f"{k + 1:02d}", "mode": mode, **s})
    return out


def main():
    jour = sys.argv[1] if len(sys.argv) > 1 else datetime.now().date().isoformat()
    comptes = json.loads((RACINE / "usine" / "comptes.json").read_text())
    hist = historique()
    plan = {}
    for c, conf in comptes.items():
        if c.startswith("_"): continue
        n = par_jour(c, jour, comptes)
        if n: plan[c] = plan_compte(c, conf, n, hist.get(c, []), jour)
    (RACINE / "plans").mkdir(exist_ok=True)
    (RACINE / "plans" / f"{jour}.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1))
    for c, ls in plan.items():
        print(f"## {c} ({len(hist.get(c, []))} vidéos jugeables)")
        for x in ls:
            print(f"- {c}-{x['n']} · {x['mode']} · {x['format']} · {x['levier']} · {x['mise']} · {x['medias']} · {x['appel']}")


if __name__ == "__main__":
    main()
