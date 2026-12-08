# L'usine à vidéos

Des vidéos courtes chaque jour (5 par compte au 07/12/2026, une de plus chaque semaine jusqu'à 15 : `usine/cadence.py`), gratuites, sur 10 comptes TikTok (un grand thème chacun).

- **La nuit** (1 h – 3 h, heure de Maurice), une tâche Claude lit `CONSIGNE.md`, écrit les fiches du jour dans
  `fiches/AAAA-MM-JJ/` et les pousse.
- **Le push déclenche** `.github/workflows/usine.yml` : un travail par compte rend les vidéos (Remotion, voix Edge,
  images et vidéos libres : Pexels, Wikimedia Commons, photos des annonces CasaGiga) et les dépose dans la release
  `lot-<jour>` ; une planche par vidéo dans `planches/`, le journal du rendu dans `journal/fabrique.jsonl`.
- **L'envoi** part de la tâche de nuit (`usine/envoyer_lot.py`, qui a la clé Upload-Post) : chaque vidéo programmée de
  sur les 24 h du jour chez le public du compte (nuit comprise, Julien, 08/12/2026) ; `journal/envois.jsonl`. Si la clé est un jour posée dans les secrets du
  dépôt, le workflow programme lui-même.
- **Les vues** : `usine/bilan.py`, lancé par la tâche de nuit (`bilan/AAAA-MM-JJ.md`, `bilan/vues.jsonl`).

Scripts : `usine/fabriquer.py`, `usine/envoyer.py`, `usine/verifier.py`, `usine/bilan.py`, `usine/contexte.py`.
Clés : jamais dans le dépôt (elles vivent dans l'environnement de la tâche de nuit).
