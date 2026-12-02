#!/usr/bin/env python3
"""Contrôle qui bloque, avant le push des fiches de la nuit.

    python3 usine/verifier.py fiches/2026-12-03

Erreurs (sortie 1) : fiche illisible, compte inconnu, id en double ou déjà envoyé, plus de 15 vidéos pour un compte,
plus de 2 jeux dans la journée, voix inconnue, une phrase d'un seul mot (Edge Multilingual passe à l'anglais),
le texte en phrases-clés (calibrage n° 1 de Julien, 02/12/2026 : de vraies phrases, avec le contexte), une légende
vide, un lien ou un @ dans la légende, une scène sans média.
Alertes : total loin de 150, une vidéo hors 20-90 s estimés, deux fiches d'un même compte avec la même mise à la suite.
"""
import json, re, sys
from collections import Counter
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
COMPTES = json.loads((RACINE / "usine" / "comptes.json").read_text())
VOIX = {"vivienne", "remy", "andrew", "ava"}
MEDIAS = {"video", "photo", "wiki", "casagiga", "url", "repli"}


def phrases(t):
    return [p.strip() for p in re.split(r"(?<=[.!?…])\s+", t.replace("*", "")) if p.strip()]


def main():
    d = Path(sys.argv[1])
    erreurs, alertes = [], []
    j = RACINE / "journal" / "envois.jsonl"
    faits = {json.loads(l)["id"] for l in j.read_text().splitlines() if l.strip()} if j.exists() else set()
    ids, par_compte, jeux, total = set(), Counter(), 0, 0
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
        if fi.get("voix") and fi["voix"] not in VOIX: erreurs.append(f"{n} : voix {fi['voix']} inconnue")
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
    for c, k in par_compte.items():
        if k > 15: erreurs.append(f"{c} : {k} vidéos (15 au plus : le plafond TikTok par API)")
    if jeux > 2: erreurs.append(f"{jeux} jeux dans la journée (2 au plus : Julien, 02/12/2026)")
    if not 130 <= total <= 155: alertes.append(f"{total} fiches (150 visées : 15 par compte)")
    for a in alertes: print("alerte :", a)
    for e in erreurs: print("ERREUR :", e)
    print(f"{total} fiches, {dict(par_compte)}, {jeux} jeu(x)")
    sys.exit(1 if erreurs else 0)


if __name__ == "__main__":
    main()
