#!/usr/bin/env python3
"""La voix ElevenLabs de Casa Giga (Julien, 07/12/2026 : « passer à la vitesse supérieure », une voix survoltée qui
fait halluciner les gens). Remplace le tour des voix du 05/12 (une vidéo jouet par jour, une voix différente).

    python3 usine/voix_eleven.py fiches/2026-12-08              # la nuit, après l'écriture des fiches, avant le push
    python3 usine/voix_eleven.py fiches/essai/x.json --essai     # une seule fiche (essai)

Les voix se testent (A/B, 07/12/2026 : voir POOL) ; Lucas en tête (« Dynamic, young, fresh », français) sur eleven_v3, le
modèle qui joue les émotions : le texte peut porter des balises [excited], [laughs], [whispers] (dites, pas affichées ;
la voix Edge de secours les retire). Toutes les fiches `escalade` du jour passent en ElevenLabs, dans l'ordre, tant que
le crédit tient ; les autres restent en voix Edge. Chaque scène est dite par /v1/text-to-speech/{voice}/with-timestamps
(« Casa Jiga » pour la voix) → fiches/<jour>/voix/<fiche>/v<k>.mp3 et v<k>.json (les mots horodatés, balises retirées) ;
la fiche prend `"voix": "elevenlabs:lucas"` et fabriquer.py utilise ces fichiers (Edge s'ils manquent).
Garde-fou : /v1/user/subscription d'abord ; sous 1 500 caractères de marge, plus rien n'est fait et une ligne
« crédit ElevenLabs épuisé » va au JOURNAL.md (Julien recharge ou prend une offre ; jamais rien qui débite une carte).
"""
import base64, json, os, re, sys, urllib.request
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
API = "https://api.elevenlabs.io/v1"
TOUR = RACINE / "usine" / "voix_eleven.json"
MODELE = "eleven_v3"
# L'A/B des voix (Julien, 07/12/2026 : « pour les voix, c'est pareil, tu peux essayer différentes voix ») : des voix
# françaises jeunes et vives ; ~60 % des fiches prennent celle qui a fait le plus de vues sur Casa Giga, ~40 % la moins
# essayée (bilan/vues.jsonl × journal/envois.jsonl). Lucas en tête : celle du château, que Julien a trouvée super.
POOL = [
    {"voice_id": "QEZnlKYcLy9N2ierwPEc", "nom": "Lucas - Dynamic, young, fresh", "court": "lucas"},
    {"voice_id": "Ht4OibD14Nq9LzMUT7HK", "nom": "Yariq - acteur français dynamique", "court": "yariq"},
    {"voice_id": "mvhJVdVoTWVUtL4keT7W", "nom": "Simon - excited, parisian", "court": "simon"},
    {"voice_id": "jsScnYkNNda9Q1NES5nn", "nom": "Léo - Energetic & Engaging", "court": "leo"},
    {"voice_id": "m5U7XCsc8v988k2RJAqN", "nom": "Manon - voix française spontanée", "court": "manon"},
]
VOIX = POOL[0]


def scores_voix():
    """Les vues de chaque voix ElevenLabs sur Casa Giga : {court: [vues…]} (dernier relevé par vidéo)."""
    vues, voix = {}, {}
    b, j = RACINE / "bilan" / "vues.jsonl", RACINE / "journal" / "envois.jsonl"
    for l in (b.read_text().splitlines() if b.exists() else []):
        if l.strip(): x = json.loads(l); vues[x["id"]] = x.get("vues") or 0
    for l in (j.read_text().splitlines() if j.exists() else []):
        if l.strip():
            e = json.loads(l)
            if e.get("compte") == "escalade" and str(e.get("voix", "")).startswith("elevenlabs:") and e.get("etat") == "programmé":
                voix[e["id"]] = e["voix"].split(":", 1)[1]
    g = {v["court"]: [] for v in POOL}
    for i, v in voix.items():
        if v in g and i in vues: g[v].append(vues[i])
    return g


def choisir_voix(rng, g):
    essayees = {k: sum(vs) / len(vs) for k, vs in g.items() if vs}
    if essayees and rng.random() < 0.6:
        best = max(essayees, key=essayees.get)
    else:
        k = min(len(vs) for vs in g.values())
        best = rng.choice([c for c, vs in g.items() if len(vs) == k])
    return next(v for v in POOL if v["court"] == best)
MINIMUM = 1500

if os.path.exists("/root/.ccr/ca-bundle.crt") and not os.environ.get("SSL_CERT_FILE"):
    os.environ["SSL_CERT_FILE"] = "/root/.ccr/ca-bundle.crt"


def api(chemin, corps=None):
    req = urllib.request.Request(API + chemin, data=json.dumps(corps).encode() if corps is not None else None,
                                 headers={"xi-api-key": os.environ["ELEVEN_LABS_API_KEY"], "Content-Type": "application/json",
                                          "Accept": "application/json"}, method="POST" if corps is not None else "GET")
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


def pour_la_voix(t):   # comme fabriquer.py : le G de « géant »
    return re.sub(r"\b[Cc]asa ?[Gg]igas?\b", "Casa Jiga", t.replace("*", ""))


def mots_horodates(al):
    """L'alignement par caractère → les mots {t, d, f} (comme Edge), sans les balises [excited]…"""
    cs, d0, f0 = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    mots, cur, deb, fin, dans = [], "", None, None, False
    for c, d, f in zip(cs, d0, f0):
        if c == "[": dans = True; continue
        if dans:
            if c == "]": dans = False
            continue
        if c.isspace():
            if cur: mots.append({"t": cur, "d": round(deb, 3), "f": round(fin, 3)})
            cur, deb = "", None
            continue
        if deb is None: deb = d
        cur += c; fin = f
    if cur: mots.append({"t": cur, "d": round(deb, 3), "f": round(fin, 3)})
    return mots


def parle_francais(v):
    lab = v.get("labels") or {}
    langues = {(x.get("language") or "").lower() for x in v.get("verified_languages") or []}
    return "fr" in langues or (lab.get("language") or "").lower().startswith("fr") or "fren" in (lab.get("accent") or "").lower()


def journal(ligne):
    with open(RACINE / "JOURNAL.md", "a") as o: o.write(ligne + "\n")


def reste_credit():
    sub = api("/user/subscription")
    reste = int(sub.get("character_limit", 0)) - int(sub.get("character_count", 0))
    if sub.get("can_extend_character_limit") or sub.get("allowed_to_extend_character_limit") or sub.get("max_character_limit_extension"):
        reste -= MINIMUM   # un dépassement pourrait être facturé : on garde une marge (jamais rien qui débite une carte)
    return reste


def dire(f, fi, voix=None):
    """Fait dire la fiche par la voix de Casa Giga ; renvoie le nombre de caractères."""
    voix = voix or VOIX
    textes = [pour_la_voix(s["texte"]) for s in fi["scenes"]]
    if textes and "[" not in textes[0]: textes[0] = "[excited] " + textes[0]
    dossier = f.parent / "voix" / f.stem
    dossier.mkdir(parents=True, exist_ok=True)
    try:
        for k, t in enumerate(textes):
            r = api(f"/text-to-speech/{voix['voice_id']}/with-timestamps?output_format=mp3_44100_128",
                    {"text": t, "model_id": MODELE, "voice_settings": {"stability": 0.5, "similarity_boost": 0.8, "style": 0.6}})
            (dossier / f"v{k}.mp3").write_bytes(base64.b64decode(r["audio_base64"]))
            (dossier / f"v{k}.json").write_text(json.dumps(mots_horodates(r.get("alignment") or r["normalized_alignment"]), ensure_ascii=False))
    except Exception as e:
        for x in dossier.glob("*"): x.unlink()
        dossier.rmdir()
        raise RuntimeError(f"ElevenLabs a échoué ({str(e)[:200]})")
    if not str(fi.get("voix", "")).startswith("elevenlabs:"): fi["voix_edge"] = fi.get("voix")
    fi["voix"] = f"elevenlabs:{voix['court']}"
    fi["eleven"] = {"voice_id": voix["voice_id"], "nom": voix["nom"], "modele": MODELE, "dossier": f"voix/{f.stem}"}
    f.write_text(json.dumps(fi, ensure_ascii=False, indent=1))
    return sum(len(t) for t in textes)


def main():
    a = sys.argv[1:]
    cible = Path(a[0]); essai = "--essai" in a
    if not os.environ.get("ELEVEN_LABS_API_KEY"): sys.exit("pas de clé ElevenLabs ici : tout reste en voix Edge")
    fichiers = [cible] if cible.suffix == ".json" else sorted(cible.glob("*.json"))
    fiches = [(f, json.loads(f.read_text())) for f in fichiers]
    cibles = [(f, fi) for f, fi in fiches if fi.get("compte") == "escalade" and not str(fi.get("voix", "")).startswith("elevenlabs:")]
    if not cibles: print("aucune fiche Casa Giga à dire : rien à faire"); return
    import random
    rng, g = random.Random(cible.name), scores_voix()
    reste, faites, manque = reste_credit(), [], []
    for f, fi in cibles:
        besoin = sum(len(pour_la_voix(s["texte"])) for s in fi["scenes"]) + 10
        if reste - besoin < MINIMUM: manque.append(fi["id"]); continue
        try:
            v = choisir_voix(rng, g)
            n = dire(f, fi, v)
        except RuntimeError as e:
            print(f"{fi['id']} : {e} ; reste en voix Edge"); continue
        reste -= n; faites.append(fi["id"])
        print(f"{fi['id']} : voix {v['nom']} ({n} caractères ; il en reste ~{reste})")
    if manque:
        msg = (f"- **{date.today():%d/%m/%Y}** — Crédit ElevenLabs épuisé : {len(manque)} vidéo(s) Casa Giga restent en voix Edge "
               f"(il reste ~{reste} caractères). **Julien : recharger le crédit ElevenLabs ou prendre une offre** (rien n'a été payé automatiquement).")
        print(msg)
        if not essai: journal(msg)
    if faites and not essai:
        tour = json.loads(TOUR.read_text()) if TOUR.exists() else {"utilisees": []}
        tour["utilisees"] += [{"jour": cible.name, "fiche": x} for x in faites]
        TOUR.write_text(json.dumps(tour, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
