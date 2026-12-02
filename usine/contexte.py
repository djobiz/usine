#!/usr/bin/env python3
"""Tout ce qu'il faut pour écrire les fiches de la nuit, en une seule sortie courte (économie de quota).

    python3 usine/contexte.py [nb_annonces_casagiga=8]

1. le dernier bilan des vues (bilan/*.md, le plus récent) ;
2. les sujets déjà faits par compte (titres des fiches des 10 derniers jours : ne pas les refaire) ;
3. l'actu : Google Actualités, France (à la une, monde, économie, sciences) et États-Unis (top) ;
4. des annonces CasaGiga tirées au hasard (n°, titre, lieu, couchages, prix dès, nombre de photos).
"""
import json, random, re, sys, urllib.request, os, html
from datetime import date, timedelta
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Mozilla/5.0 (usine-videos)"}
if os.path.exists("/root/.ccr/ca-bundle.crt"): os.environ.setdefault("SSL_CERT_FILE", "/root/.ccr/ca-bundle.crt")


def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as r: return r.read().decode("utf-8", "ignore")


def bilan():
    bs = sorted((RACINE / "bilan").glob("20*.md"))
    print(bs[-1].read_text()[:6000] if bs else "# Bilan : aucun encore (premier jour)")


def sujets():
    print("\n# Sujets déjà faits (10 jours) — ne pas les refaire")
    lim = (date.today() - timedelta(days=10)).isoformat()
    par = {}
    for d in sorted((RACINE / "fiches").glob("20*")):
        if d.name < lim: continue
        for f in d.glob("*.json"):
            try: fi = json.loads(f.read_text())
            except Exception: continue
            par.setdefault(fi["compte"], []).append(fi.get("titre") or fi["id"])
    for c, ts in sorted(par.items()): print(f"- {c} : " + " | ".join(ts))


def actu():
    flux = [("France, à la une", "https://news.google.com/rss?hl=fr&gl=FR&ceid=FR:fr"),
            ("Monde", "https://news.google.com/rss/headlines/section/topic/WORLD?hl=fr&gl=FR&ceid=FR:fr"),
            ("Économie", "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=fr&gl=FR&ceid=FR:fr"),
            ("Sciences", "https://news.google.com/rss/headlines/section/topic/SCIENCE?hl=fr&gl=FR&ceid=FR:fr"),
            ("USA top", "https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en")]
    print("\n# L'actu (Google Actualités)")
    for nom, u in flux:
        try:
            items = re.findall(r"<item>.*?<title>(.*?)</title>.*?<pubDate>(.*?)</pubDate>", get(u), re.S)[:14]
            print(f"## {nom}")
            for t, d in items: print(f"- {html.unescape(t)} ({d[5:16]})")
        except Exception as e:
            print(f"## {nom} : injoignable ({e})")


def casagiga(n):
    print(f"\n# {n} annonces CasaGiga au hasard (photos : media {{\"casagiga\": n°, \"i\": 0..}})")
    try:
        nums = sorted(set(int(x) for x in re.findall(r"casagiga.com/fr/casagiga-(\d+)<", get("https://casagiga.com/sitemap.xml"))))
    except Exception as e:
        print("injoignable", e); return
    for k in random.sample(nums, min(n * 2, len(nums))):
        if n <= 0: break
        try:
            h = get(f"https://casagiga.com/fr/casagiga-{k}")
        except Exception: continue
        desc = re.search(r'name="description" content="([^"]*)"', h)
        ph = re.search(r'"photos":(\[.*?\])', h)
        nb = len(json.loads(ph.group(1))) if ph else 0
        if nb < 4 or not desc: continue
        print(f"- CasaGiga {k} : {html.unescape(desc.group(1)).replace(' Réservez sur CasaGiga.', '')} ({nb} photos)")
        n -= 1


if __name__ == "__main__":
    bilan(); sujets(); actu(); casagiga(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
