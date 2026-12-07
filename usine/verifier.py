#!/usr/bin/env python3
"""Contrôle qui bloque, avant le push des fiches de la nuit.

    python3 usine/verifier.py fiches/2026-12-03

Erreurs (sortie 1) : fiche illisible, compte inconnu, id en double ou déjà envoyé, plus de 15 vidéos pour un compte,
plus de 2 jeux dans la journée, voix inconnue, une phrase d'un seul mot (Edge Multilingual passe à l'anglais),
le texte en phrases-clés (calibrage n° 1 de Julien, 02/12/2026 : de vraies phrases, avec le contexte), une légende
vide, un lien ou un @ dans la légende, une scène sans média.
Alertes : total loin de 150, une vidéo hors 20-90 s estimés, deux fiches d'un même compte avec la même mise à la suite.

Le calibrage (Julien, 05/12/2026) : chaque fiche dit sa `voix`, son `format`, son `angle`, sa `mise`, son `levier` (ce qui
accroche) et son `appel` (UN seul appel à l'action par vidéo, parmi APPELS) ; sinon erreur. Un même appel sur plus de
6 fiches d'un compte, ou deux appels dans la même vidéo : alerte (on les fait tourner et on mesure).
La mise `jouet` (3D) : `jouet_max` de la carte du compte (3 pour Casa Giga, 1 ailleurs), des `plan` connus, un vrai média
pour `ecran` et `photo`.
Le plan du jour (Julien, 07/12/2026 : identité, angle, levier, et tout essayer) : `plans/<jour>.json` (usine/algo.py) ;
chaque fiche suit son créneau (même `mode`, `format`, `levier`, `mise`, `medias`, `appel` ; en `libre`, un format neuf
qui n'est ni « libre » ni déjà dans la carte), ses médias sont bien de la famille dite, et elle finit par le `rituel`
de l'identité du compte (comptes.json, `carte`).
"""
import json, re, sys
from collections import Counter
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
COMPTES = json.loads((RACINE / "usine" / "comptes.json").read_text())
sys.path.insert(0, str(RACINE / "usine"))
from cadence import par_jour
from algo import medias_de
VOIX = {"vivienne", "remy", "andrew", "ava"}
MEDIAS = {"video", "photo", "wiki", "casagiga", "url", "repli"}
MISES = {"plein", "cadre", "journal", "jouet"}
APPELS = {"abonne-toi", "commente ton chiffre", "tague un ami", "partage", "aucun"}
PLANS = {"villa", "bande", "maison", "fete", "hotel", "piscine", "jacuzzi", "barbecue", "pingpong", "babyfoot", "foot",
         "principe", "fin", "ecran", "photo"}   # src/jouet/Jouet.tsx
JOUET_MAX = 3
# pour repérer deux appels dans une même vidéo (alerte seulement : « la note partagée » n'est pas un appel)
APPEL_MOTS = {"abonne-toi": r"\babonne[zs]?[- ]|\bfollow\b", "commente ton chiffre": r"\ben commentaire|\bcommente[sz]?\b",
              "tague un ami": r"\btague[sz]?\b|\btag (a|your)\b", "partage": r"\bpartage[sz]?[- ](la|cette|ça|à|avec)\b|\bshare (this|it|with)\b"}


def phrases(t):
    return [p.strip() for p in re.split(r"(?<=[.!?…])\s+", t.replace("*", "")) if p.strip()]


def main():
    d = Path(sys.argv[1])
    erreurs, alertes = [], []
    j = RACINE / "journal" / "envois.jsonl"
    faits = {json.loads(l)["id"] for l in j.read_text().splitlines() if l.strip()} if j.exists() else set()
    ids, par_compte, jeux, total = set(), Counter(), 0, 0
    jouets, appels, eleven = Counter(), Counter(), 0
    jour = d.name if d.name[:2] == "20" else None
    pf = RACINE / "plans" / f"{jour}.json"
    plan = json.loads(pf.read_text()) if jour and pf.exists() else None
    if plan is None: alertes.append(f"pas de plan pour {jour} : lancer python3 usine/algo.py {jour} avant d'écrire les fiches")
    for f in sorted(d.glob("*.json")):
        try: fi = json.loads(f.read_text())
        except Exception as e: erreurs.append(f"{f.name} : JSON illisible ({e})"); continue
        total += 1
        n = fi.get("id", "?")
        if n in ids or n in faits: erreurs.append(f"{n} : id déjà pris")
        ids.add(n)
        c = fi.get("compte")
        if c not in COMPTES: erreurs.append(f"{n} : compte inconnu {c}"); continue
        par_compte[c] += 1
        if fi.get("quiz"): jeux += 1
        vx = str(fi.get("voix") or "")
        if vx.startswith("elevenlabs:"):   # posée par usine/voix_eleven.py : Casa Giga seulement (Julien, 07/12/2026)
            if c != "escalade": eleven += 1
            dos = d / (fi.get("eleven") or {}).get("dossier", "-")
            if not all((dos / f"v{k}.mp3").exists() and (dos / f"v{k}.json").exists() for k in range(len(fi.get("scenes") or []))):
                erreurs.append(f"{n} : voix {vx} sans ses fichiers (relancer usine/voix_eleven.py, ou remettre une voix Edge)")
        elif vx and vx not in VOIX: erreurs.append(f"{n} : voix {vx} inconnue")
        manque = [k for k in ("voix", "format", "angle", "mise", "levier", "appel") if not fi.get(k)]
        if manque: erreurs.append(f"{n} : il manque {', '.join(manque)} (le calibrage : le bilan compare ces champs)")
        mise = fi.get("mise", "plein")
        if mise not in MISES: erreurs.append(f"{n} : mise {mise} inconnue ({', '.join(sorted(MISES))})")
        ap = fi.get("appel")
        if ap and ap not in APPELS: erreurs.append(f"{n} : appel « {ap} » inconnu (un seul parmi : {', '.join(sorted(APPELS))})")
        if ap: appels[(c, ap)] += 1
        tout = " ".join(s.get("texte", "") for s in fi.get("scenes") or []) + " " + fi.get("legende", "")
        vus = [a for a, rx in APPEL_MOTS.items() if re.search(rx, tout, re.I)]
        if len(vus) > 1: alertes.append(f"{n} : plusieurs appels dans la même vidéo ({', '.join(vus)}) ; un seul (l'`appel`)")
        if mise == "jouet":
            jouets[c] += 1
            for k, s in enumerate(fi.get("scenes") or []):
                pl = s.get("plan")
                if pl and pl not in PLANS: erreurs.append(f"{n} scène {k + 1} : plan « {pl} » inconnu ({', '.join(sorted(PLANS))})")
                if pl in ("ecran", "photo") and not (s.get("media") or {}).keys() & MEDIAS:
                    erreurs.append(f"{n} scène {k + 1} : le plan {pl} montre un vrai média : il faut un `media`")
                if s.get("chrono") is not None and not (isinstance(s["chrono"], int) and 1 <= s["chrono"] <= 10):
                    erreurs.append(f"{n} scène {k + 1} : chrono = un nombre de secondes (1 à 10)")
                if s.get("comparer") is not None and not (isinstance(s["comparer"], list) and len(s["comparer"]) == 4):
                    erreurs.append(f"{n} scène {k + 1} : comparer = [titre, prix, titre, prix]")
        carte = COMPTES[c].get("carte") or {}
        if plan is not None:
            cr = next((x for x in plan.get(c, []) if n.endswith("-" + x["n"])), None)
            if not cr: erreurs.append(f"{n} : aucun créneau dans le plan du jour")
            else:
                for k in ("mode", "levier", "mise", "medias", "appel") + (("format",) if cr["mode"] != "libre" else ()):
                    if fi.get(k) != cr[k]: erreurs.append(f"{n} : {k} « {fi.get(k)} » au lieu de « {cr[k]} » (le plan du jour)")
                if cr["mode"] == "libre" and (fi.get("format") in (None, "libre") or fi.get("format") in (carte.get("formats") or [])):
                    erreurs.append(f"{n} : créneau libre = un format neuf, nommé dans `format` (ni « libre » ni déjà dans la carte)")
                if mise != "jouet" and cr["medias"] != medias_de(fi):
                    erreurs.append(f"{n} : médias « {medias_de(fi)} » au lieu de « {cr['medias']} » (60 % des scènes au moins)")
        rit = ((carte.get("identite") or {}).get("rituel") or "").lower()
        if rit:
            mots = re.findall(r"[\wÀ-ÿ'’]+", rit)
            debut = " ".join(mots[:max(2, len(mots) - 1)])
            fin = " ".join(s.get("texte", "") for s in (fi.get("scenes") or [])[-2:]).lower().replace("’", "'")
            if debut.replace("’", "'") not in " ".join(re.findall(r"[\wÀ-ÿ'’]+", fin)):
                erreurs.append(f"{n} : l'identité du compte : finir par son rituel « {carte['identite']['rituel']} »")
        leg = fi.get("legende", "")
        if len(leg) < 20: erreurs.append(f"{n} : légende vide")
        if re.search(r"https?://|www\.|@\w", leg): erreurs.append(f"{n} : ni lien ni @ dans la légende")
        sc = fi.get("scenes") or []
        if not 3 <= len(sc) <= 16: erreurs.append(f"{n} : {len(sc)} scènes (3 à 16)")
        mots_tot, ph_tot, courtes = 0, 0, 0
        for k, s in enumerate(sc):
            t = s.get("texte", "")
            if not (s.get("media") or {}).keys() & MEDIAS and k == 0: erreurs.append(f"{n} : la scène 1 n'a pas de média")
            for p in phrases(t):
                nb = len(re.findall(r"[\wÀ-ÿ'’-]+", p))
                mots_tot += nb; ph_tot += 1
                if nb <= 1: erreurs.append(f"{n} scène {k + 1} : phrase d'un seul mot « {p} » (Edge la dit en anglais)")
                if nb <= 3: courtes += 1
        if ph_tot and (mots_tot / ph_tot < 7 or courtes / ph_tot > 0.35):
            erreurs.append(f"{n} : texte en phrases-clés ({mots_tot / ph_tot:.1f} mots par phrase, {courtes} phrases de 3 mots ou moins) : écrire de vraies phrases")
        sec = mots_tot / (2.9 if COMPTES[c]["langue"] == "fr" else 2.7)
        if not 20 <= sec <= 90: alertes.append(f"{n} : ~{sec:.0f} s estimées")
        if fi.get("quiz"):
            q = fi["quiz"]
            if not (q.get("question") and 2 <= len(q.get("choix", [])) <= 4 and 0 <= int(q.get("bonne", -1)) < len(q["choix"])):
                erreurs.append(f"{n} : jeu mal formé")
    vise = {c: par_jour(c, jour, COMPTES) for c in COMPTES if not c.startswith("_")}
    for c, k in par_compte.items():   # la cadence (Julien, 06/12/2026 : à 15 d'un coup, seule la 1re vidéo prenait)
        if k > vise.get(c, 0): erreurs.append(f"{c} : {k} vidéos ({vise.get(c, 0)} au plus ce jour : la cadence, usine/cadence.py)")
    for c, k in jouets.items():
        jm = int((COMPTES[c].get("carte") or {}).get("jouet_max", 1 if c != "escalade" else JOUET_MAX))
        if k > jm: erreurs.append(f"{c} : {k} vidéos en mise jouet ({jm} au plus : le rendu 3D est lent)")
    for (c, ap), k in appels.items():
        if k > 6 and ap != "aucun": alertes.append(f"{c} : l'appel « {ap} » sur {k} fiches ; les faire tourner")
    if eleven: erreurs.append(f"{eleven} fiche(s) hors Casa Giga en voix ElevenLabs (Casa Giga seulement : Julien, 07/12/2026)")
    if jeux > 2: erreurs.append(f"{jeux} jeux dans la journée (2 au plus : Julien, 02/12/2026)")
    if total < sum(vise.values()) - 5: alertes.append(f"{total} fiches ({sum(vise.values())} visées : la cadence)")
    for a in alertes: print("alerte :", a)
    for e in erreurs: print("ERREUR :", e)
    print(f"{total} fiches, {dict(par_compte)}, {jeux} jeu(x)")
    sys.exit(1 if erreurs else 0)


if __name__ == "__main__":
    main()
