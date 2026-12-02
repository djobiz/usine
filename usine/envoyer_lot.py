#!/usr/bin/env python3
"""Depuis la tâche de nuit : attendre que GitHub ait rendu le lot, puis tout programmer sur Upload-Post.

    python3 usine/envoyer_lot.py fiches/2026-12-03 [--attente 150]

Attend le commit « Journal de l'usine, <jour> » (minutes au plus), envoie compte par compte (usine/envoyer.py, qui
reprend chaque vidéo dans la release `lot-<jour>`), verse les envois au journal et pousse. Une seule commande :
la tâche de nuit la lance en arrière-plan et n'a rien d'autre à lire que la dernière ligne.
"""
import json, subprocess, sys, time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def sh(*c, **kw): return subprocess.run(list(c), cwd=RACINE, capture_output=True, text=True, **kw)


def main():
    a = sys.argv[1:]
    d = Path(a[0]).resolve(); jour = d.name
    attente = int(a[a.index("--attente") + 1]) if "--attente" in a else 150
    fin = time.time() + attente * 60
    while True:
        sh("git", "pull", "-q", "--rebase")
        if sh("git", "log", "--oneline", f"--grep=Journal de l'usine, {jour}").stdout.strip(): break
        if time.time() > fin: sys.exit(f"le rendu du {jour} n'est pas revenu en {attente} min")
        time.sleep(60)
    comptes = sorted({json.loads(f.read_text())["compte"] for f in d.glob("*.json")})
    for c in comptes:
        r = sh("python3", "usine/envoyer.py", str(d), "--compte", c)
        print(r.stdout.strip()[-1500:], r.stderr.strip()[-300:])
    lignes = []
    for f in sorted((RACINE / "out").glob("envois-*.jsonl")):
        lignes += [l for l in f.read_text().splitlines() if l.strip()]
        f.unlink()
    if lignes:
        with open(RACINE / "journal" / "envois.jsonl", "a") as o: o.write("\n".join(lignes) + "\n")
        sh("git", "add", "journal/envois.jsonl")
        sh("git", "commit", "-q", "-m", f"Envois du {jour}")
        for k in range(4):
            if sh("git", "pull", "-q", "--rebase").returncode == 0 and sh("git", "push", "-q").returncode == 0: break
            time.sleep(5 * (k + 1))
    ok = sum(1 for l in lignes if json.loads(l)["etat"] == "programmé")
    print(f"BILAN : {ok}/{len(lignes)} vidéos programmées pour le {jour}")


if __name__ == "__main__":
    main()
