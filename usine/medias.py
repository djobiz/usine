#!/usr/bin/env python3
"""Trouver d'avance les images et vidéos Pexels et CasaGiga de chaque fiche (la clé Pexels n'est pas sur GitHub).

    python3 usine/medias.py fiches/2026-12-03

Écrit dans chaque scène `media.resolu` (et `media.repli_resolu`) : l'adresse, le type, la durée, le crédit. Une même
image ne sert qu'une fois dans la journée. Les recherches `wiki` se font au rendu (Wikimedia bloque ce conteneur).
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fabriquer as F


def main():
    d = Path(sys.argv[1])
    n = manque = 0
    # Casa Giga d'abord : si Pexels limite le débit, ce sont ses vidéos de gens qui doivent passer (08/12/2026)
    for f in sorted(d.glob("*.json"), key=lambda p: (not p.name.startswith("escalade"), p.name)):
        fi = json.loads(f.read_text())
        for s in fi.get("scenes", []):
            # « puis » : la photo de la maison, puis des gens qui la vivent (Julien, 07/12/2026). Le rendu, sur GitHub,
            # n'a pas la clé Pexels : sans cette étape, aucune de ces vidéos ne sortait (raté du 08/12/2026)
            if fi.get("mise") != "jouet":
                for pm in s.get("puis") or []:
                    if not isinstance(pm, dict) or pm.get("resolu") or not (pm.get("video") or pm.get("photo")): continue
                    try:
                        q = pm.get("video") or pm.get("photo")
                        rp = (F.pexels_video(q) if pm.get("video") else None) or F.pexels_photo(q)
                    except Exception as e:
                        rp = None; print(f"{fi['id']} : {e}")
                    if rp: pm["resolu"] = rp; n += 1
                    else: manque += 1; print(f"{fi['id']} : rien pour « puis » {pm}")
            m = s.get("media") or {}
            if m.get("resolu"): continue
            r = None
            try:
                if "casagiga" in m: r = F.casagiga(int(m["casagiga"]), int(m.get("i", 0)))
                elif "video" in m: r = F.pexels_video(m["video"], int(m.get("i", 0))) or F.pexels_photo(m["video"])
                elif "photo" in m: r = F.pexels_photo(m["photo"], int(m.get("i", 0)))
                if m.get("repli") and not m.get("repli_resolu"):
                    rr = F.pexels_video(m["repli"]) or F.pexels_photo(m["repli"])
                    if rr: m["repli_resolu"] = rr
            except Exception as e:
                print(f"{fi['id']} : {e}")
            if r: m["resolu"] = r; n += 1
            elif "url" not in m and "wiki" not in m: manque += 1; print(f"{fi['id']} : rien pour {m}")
            s["media"] = m
        f.write_text(json.dumps(fi, ensure_ascii=False, indent=1))
    print(f"{n} médias trouvés, {manque} manquants (la scène garde l'image d'avant), {F.PX_APPELS[0]} appels Pexels")


if __name__ == "__main__":
    main()
