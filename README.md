# L'usine à vidéos

50 vidéos courtes par jour, gratuites, réparties sur ~10 comptes TikTok (un grand thème chacun).

- **La nuit** (1 h – 3 h, heure de Maurice), une tâche Claude lit `CONSIGNE.md`, écrit les fiches du jour dans
  `fiches/AAAA-MM-JJ/` et les pousse.
- **Le push déclenche** `.github/workflows/usine.yml` : un travail par compte rend les vidéos (Remotion, voix Edge,
  images et vidéos libres : Pexels, Wikimedia Commons, photos des annonces CasaGiga) puis les programme sur Upload-Post,
  étalées sur la journée du public. Le journal des envois revient dans `journal/`, une planche par vidéo dans `planches/`.
- **Chaque nuit à 1 h 05 (Maurice)**, `bilan.yml` relève les vues (`bilan/AAAA-MM-JJ.md`, `bilan/vues.jsonl`).

Scripts : `usine/fabriquer.py`, `usine/envoyer.py`, `usine/verifier.py`, `usine/bilan.py`, `usine/contexte.py`.
Clés (secrets du dépôt, jamais dans le code) : `UPLOAD_POST_API_KEY`, `PEXELS_API_KEY`.
