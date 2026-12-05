#!/usr/bin/env python3
"""La voix ElevenLabs du jour (Julien, 05/12/2026) : UNE vidéo jouet de Casa Giga par jour, une voix différente chaque jour.

    python3 usine/voix_eleven.py fiches/2026-12-06            # après l'écriture des fiches, avant le push
    python3 usine/voix_eleven.py fiches/essai --essai          # essai : ne touche pas au tour des voix

Tourne dans la tâche de nuit (la clé ELEVEN_LABS_API_KEY y est ; jamais dans le dépôt ni sur GitHub). Choisit la
première fiche `escalade` en mise `jouet`, prend la voix suivante du tour (les voix du compte qui parlent français ;
aucune ne revient avant que toutes aient servi : usine/voix_eleven.json), fait dire chaque scène
(/v1/text-to-speech/{voice_id}/with-timestamps, eleven_multilingual_v2, « Casa Jiga » pour la voix) et pose, à côté
de la fiche, fiches/<jour>/voix/<fiche>/v<k>.mp3 et v<k>.json (les mots horodatés). La fiche prend
`"voix": "elevenlabs:<nom>"` ; fabriquer.py utilise ces fichiers au lieu d'Edge (et retombe sur Edge s'ils manquent).
Garde-fou : /v1/user/subscription d'abord ; s'il reste moins de 1 500 caractères (ou moins que le texte), rien n'est
fait, la fiche reste en voix Edge et une ligne « crédit ElevenLabs épuisé » va au JOURNAL.md (Julien rechargera ;
jamais rien qui débite une carte). Une fiche déjà en voix ElevenLabs ce jour-là : rien à faire.
"""
import base64, json, os, re, sys, urllib.request
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
API = "https://api.elevenlabs.io/v1"
TOUR = RACINE / "usine" / "voix_eleven.json"
MODELE = "eleven_multilingual_v2"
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
    """L'alignement par caractère → les mots {t, d, f} (comme Edge)."""
    cs, d0, f0 = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    mots, cur, deb, fin = [], "", None, None
    for c, d, f in zip(cs, d0, f0):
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


def main():
    a = sys.argv[1:]
    d = Path(a[0]); essai = "--essai" in a
    if not os.environ.get("ELEVEN_LABS_API_KEY"): sys.exit("pas de clé ElevenLabs ici : tout reste en voix Edge")
    fiches = [(f, json.loads(f.read_text())) for f in sorted(d.glob("*.json"))]
    if any(str(fi.get("voix", "")).startswith("elevenlabs:") for _, fi in fiches):
        print("une fiche du jour est déjà en voix ElevenLabs : rien à faire"); return
    cibles = [(f, fi) for f, fi in fiches if fi.get("compte") == "escalade" and fi.get("mise") == "jouet"]
    if not cibles: print("aucune fiche jouet de Casa Giga : rien à faire"); return
    f, fi = cibles[0]
    textes = [pour_la_voix(s["texte"]) for s in fi["scenes"]]
    besoin = sum(len(t) for t in textes)
    sub = api("/user/subscription")
    reste = int(sub.get("character_limit", 0)) - int(sub.get("character_count", 0))
    if sub.get("can_extend_character_limit") or sub.get("allowed_to_extend_character_limit") or sub.get("max_character_limit_extension"):
        # un dépassement pourrait être facturé : on ne prend pas ce risque (Julien : jamais rien qui débite une carte)
        if reste < besoin + MINIMUM: reste = 0
    if reste < max(MINIMUM, besoin):
        msg = (f"- **{date.today():%d/%m/%Y}** — Crédit ElevenLabs épuisé : il reste {reste} caractères (il en faut {besoin}, "
               f"seuil {MINIMUM}). La vidéo jouet du jour reste en voix Edge. **Julien : recharger le crédit ElevenLabs** "
               "(rien n'a été payé automatiquement).")
        print(msg)
        if not essai: journal(msg)
        return
    voix = [v for v in api("/voices").get("voices", []) if parle_francais(v)] or api("/voices").get("voices", [])
    voix.sort(key=lambda v: v["name"])
    tour = json.loads(TOUR.read_text()) if TOUR.exists() else {"utilisees": []}
    depuis = []   # les voix déjà dites dans le tour en cours (un tour = toutes les voix une fois)
    for u in tour["utilisees"]:
        depuis = [] if u.get("tour") == "nouveau" else depuis + [u.get("voice_id")]
    libres = [v for v in voix if v["voice_id"] not in set(depuis)]
    if not libres:   # toutes ont servi : un nouveau tour commence
        tour["utilisees"].append({"jour": d.name, "tour": "nouveau"})
        libres = voix
    v = libres[0]
    nom = re.sub(r"[^\w-]+", "-", v["name"].split(" - ")[0].strip()).strip("-").lower()
    dossier = d / "voix" / f.stem
    dossier.mkdir(parents=True, exist_ok=True)
    try:
        for k, t in enumerate(textes):
            r = api(f"/text-to-speech/{v['voice_id']}/with-timestamps?output_format=mp3_44100_128",
                    {"text": t, "model_id": MODELE, "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "style": 0.25}})
            (dossier / f"v{k}.mp3").write_bytes(base64.b64decode(r["audio_base64"]))
            (dossier / f"v{k}.json").write_text(json.dumps(mots_horodates(r.get("alignment") or r["normalized_alignment"]), ensure_ascii=False))
    except Exception as e:
        for x in dossier.glob("*"): x.unlink()
        dossier.rmdir()
        sys.exit(f"ElevenLabs a échoué ({str(e)[:200]}) : la fiche reste en voix Edge")
    fi["voix_edge"] = fi.get("voix")   # la voix de secours si les fichiers manquent au rendu
    fi["voix"] = f"elevenlabs:{nom}"
    fi["eleven"] = {"voice_id": v["voice_id"], "nom": v["name"], "modele": MODELE, "dossier": f"voix/{f.stem}"}
    f.write_text(json.dumps(fi, ensure_ascii=False, indent=1))
    if not essai:
        tour["utilisees"].append({"jour": d.name, "voice_id": v["voice_id"], "nom": v["name"], "fiche": fi["id"]})
        TOUR.write_text(json.dumps(tour, ensure_ascii=False, indent=1))
    print(f"{fi['id']} : voix ElevenLabs « {v['name']} » ({besoin} caractères ; il en restait {reste}) ; "
          f"{len(libres) - 1} voix encore libres dans ce tour sur {len(voix)}")


if __name__ == "__main__":
    main()
