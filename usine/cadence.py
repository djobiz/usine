#!/usr/bin/env python3
"""La cadence : combien de vidéos un compte publie par jour (Julien, 06/12/2026).

    python3 usine/cadence.py [AAAA-MM-JJ]     # le nombre du jour pour chaque compte

Le 05/12/2026, à 15 vidéos par compte, seule la première de chaque compte a pris (250-710 vues), les 14 autres sont
restées à 0-4 ; le 04/12, à 5 par compte, toutes avaient pris. Donc on monte doucement : chaque compte a dans
comptes.json une `cadence` {"depuis": jour de départ, "debut": vidéos par jour au départ} et gagne une vidéo par jour
chaque semaine, jusqu'à 15 (le plafond TikTok par API). Comptes déjà rodés : départ à 5 le 07/12/2026. Compte neuf :
départ à 1 le jour où il est relié. `"gel": n` bloque à n (si une marche fait chuter les vues par vidéo, on revient
d'un cran et on y reste une semaine : Claude le décide la nuit et l'écrit au JOURNAL.md). Pas de cadence : 0.
"""
import json, sys
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
PLAFOND = 15


def par_jour(compte, jour=None, comptes=None):
    c = (comptes or json.loads((RACINE / "usine" / "comptes.json").read_text())).get(compte) or {}
    k = c.get("cadence")
    if not isinstance(k, dict) or not k.get("depuis"): return 0
    j = date.fromisoformat(str(jour)[:10]) if jour else date.today()
    d = (j - date.fromisoformat(k["depuis"])).days
    if d < 0: return 0
    n = min(PLAFOND, int(k.get("debut", 1)) + d // 7)
    return min(n, int(k["gel"])) if k.get("gel") is not None else n


if __name__ == "__main__":
    comptes = json.loads((RACINE / "usine" / "comptes.json").read_text())
    jour = sys.argv[1] if len(sys.argv) > 1 else None
    tot = 0
    for c in comptes:
        if c.startswith("_"): continue
        n = par_jour(c, jour, comptes); tot += n
        print(f"{c} {n}")
    print(f"total {tot}")
