# La consigne de nuit CasaGiga — les vidéos du lendemain pour TikTok @casagiga.fr

> Décision de Julien du 11/12/2026 (`djobiz/vie`, `specs/projet-instagram-casagiga.md` §5, §8) : **3 à 5 vidéos par jour,
> réparties sur 24 h (24 h ÷ le nombre de vidéos, Julien 11/12 : 4 vidéos = une toutes les 6 h), jamais de rafale, tous les formats en parallèle**, chacune pensée pour la viralité (accroche dans
> la 1re seconde, une raison de partager ou de commenter, une boucle). Lue par la tâche Claude de la nuit (1 h – 3 h, heure
> de Maurice). L'usine de masse (`CONSIGNE.md`, `usine.yml`) reste **éteinte** : tout se fait ici, dans le conteneur,
> sans GitHub Actions. Durée visée : 40 min. Rien de payant en plus (ElevenLabs : jamais de voix gratuite, voir en bas ;
> vidéo IA réaliste : par le Grok de Julien, jamais un générateur payant, Julien 11/12).

## Le déroulé

1. `cd /home/user/usine && git pull -q` ; `cd /home/user/vie && git pull -q`. Outils : `npm ci` dans `usine` et dans
   `vie/fabrique/remotion` s'il manque `node_modules` ; `pip install -q edge-tts certifi numpy faster-whisper`.
2. **Le jour visé** = demain (Paris). Si `fiches/casa/<jour>/` a déjà 4 fiches programmées (`journal/envois.jsonl`) : fini.
3. **Le relevé** : `python3 usine/bilan.py > /dev/null` puis lire `bilan/<aujourd'hui>.md`, partie escalade : vues, vue
   complète, partages, commentaires par format. Une ligne par leçon nette dans `vie/specs/algo-tiktok.md`.
4. **Les 4 vidéos du lendemain, 4 formats différents**, aux heures **03:30, 09:30, 15:30, 21:30** (Paris : 24 h ÷ 4, Julien 11/12 ; à 5 vidéos, une toutes les 4 h 48). Le tour :
   - **toujours 1 jeu participatif** (recette de Mars) : « La fête des abonnés », épisode N+1 (2D couleur, `vie/fabrique/remotion`,
     générateur `fete.py` ci-dessous) : `python3 usine/commentaires.py "La fête des abonnés, jour N"` donne les prénoms ;
     l'épisode les affiche (« LA LISTE : 7 / 81 »), lit les prénoms à voix haute, un seul levier par épisode, tourné d'un
     jour à l'autre (le prénom, le sondage 1-2-3, tague un ami, propose une idée) ; à 81 la fête, puis une autre maison.
     Sans aucun commentaire : l'épisode le dit avec humour (« personne ? alors c'est Paul qui choisit… ») et relance.
   - **3 autres** pris dans : le prix qui fond (`casa.py`, mise `prixfond`), le groupe WhatsApp (`whatsapp`), la Coupe
     des CasaGiga (`duel`, le match suivant : le vainqueur du match d'avant = le plus de « A »/« B » dans
     `commentaires.py`, sinon le plus de vues), une ville une maison (`fabriquer.py`, mise `cadre`, une ville par jour :
     Lyon, Bordeaux, Toulouse, Lille, Nantes, Marseille, Paris…), POV (`fabriquer.py` `plein` + vidéos libres Pexels en
     `puis`), devine le prix en 3D jouet (`fabriquer.py` `jouet`), « Ta bande, ton budget » (réponse à un commentaire).
     **Jamais le même format deux jours de suite au même créneau, jamais le même moule plus de trois fois de suite** ;
     2D, 3D, photos et vidéos libres mêlées chaque jour.
5. **Les maisons** : de vraies annonces actives (`cd /home/user/casagiga && python3 scripts/cloud/lc.py run 'php artisan
   tinker --execute="…Property::where(\"status\",\"active\")…"'` : `max_guests`, `display_price_person`, `department`,
   `nearest_metropolis`, `amenities`). Le prix dit = `display_price_person` (« à partir de », **jamais « dès »**), le
   prix par tête n'est vrai qu'au nombre de couchages ; aucun équipement que l'annonce n'a pas ; **rien qui l'identifie**
   (ni nom ni commune : le département, « près de Lyon ») ; regarder la planche des photos avant de les choisir (pas de
   filigrane d'un autre site). Pas deux fois la même maison dans la journée ; pas une maison des 7 derniers jours.
6. **Fabriquer** : `python3 usine/casa.py <fiche> --planche` (prixfond, whatsapp, duel) ;
   `python3 usine/voix_eleven.py <fiche> --essai` puis `python3 usine/fabriquer.py <fiche>` (plein, cadre, jouet ; la 3D :
   `REMOTION_CHROME=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell`) ;
   la fête : `python3 /home/user/vie/fabrique/remotion/fete.py <spec.json>` puis `python3 essais.py essais/<id> --rendu --sans-drive`.
   Chaque fiche porte `"jour": "AAAA-MM-JJ"` et `"heure": "HH:MM"` (Paris) : `casa_programmer.py` les lit. **La voix :
   toujours ElevenLabs, jamais Edge** (Julien, 11/12) ; c'est verrouillé (12/12) : `voix_eleven.py`, `casa.py` et la fête
   (`fete.py`, Lucas eleven_v3) disent tout en ElevenLabs ; sans clé ou sans crédit ils s'arrêtent en erreur,
   `fabriquer.py` refuse une fiche CasaGiga sans sa voix ElevenLabs et `casa_programmer.py` refuse toute vidéo dont la voix
   n'est pas ElevenLabs (le fichier `out/<id>.voix`). Une vidéo refusée pour le crédit ne se fait pas : la ligne « 🔋 »
   ci-dessous, rien d'autre.
7. **Regarder chaque vidéo avant de la programmer** : la planche (`ffmpeg -i v.mp4 -vf fps=2/3,scale=270:-1,tile=6x4`)
   et l'image à 0,5 s : l'accroche se lit-elle dans la 1re seconde ? une faute ? un texte qui en chevauche un autre ? le
   prix juste ? Corriger et refaire tant que ce n'est pas propre.
8. **Programmer** : `python3 usine/casa_programmer.py <fiche> <video.mp4>` (une fiche par jour porte `"reel": true` : le Reel Instagram à 20 h ; refuse une heure passée, moins de 3 h d'écart,
   plus de 5 par jour ; ajoute le Reel Instagram tout seul le jour où `casagiga-ig` est relié). IA réaliste (Grok) :
   `"ia": true` dans la fiche (étiquette TikTok).
9. Une ligne dans `JOURNAL.md` (les 4 vidéos : heure, format, accroche, maison), `git add -A && git commit && git push`
   dans `usine` (et `vie` si `fete.py`/épisodes ou `algo-tiktok.md` ont changé). Puis terminer.

## Les fiches

Exemples complets : `fiches/casa/2026-12-11/` (prix qui fond, WhatsApp, Coupe) et `fiches/casa/2026-12-12/` (POV,
une ville une maison, 3D jouet) ; la fête : `vie/fabrique/remotion/essais/cg-fete-abonnes-001-la-liste/` et son
générateur `vie/fabrique/remotion/fete.py` (spec d'exemple `fete/fete-001.json`).

## En plus, chaque nuit (Julien, 11/12/2026)

- **Le clip Grok du jour** (photo qui prend vie, scène IA réaliste, fruits en fête… ; tout le réaliste passe par le Grok déjà payé de Julien) : choisir une vraie photo d'annonce CasaGiga (belle, sans nom ni enseigne) et écrire dans
  `vie/creation/photo-du-jour.md` (écrasé chaque nuit) : le lien direct de la photo, la maison (département, places,
  « à partir de »), le prompt Grok prêt à coller (la scène, son registre : comique, romantique, famille…, la bande dedans). Le ☀️ la met dans l'ordre du
  jour. Julien l'anime dans Grok et dépose le clip à la racine du Drive ; la nuit suivante, le prendre (rclone
  `gdrive_docs:`), le monter (accroche, prix, étiquette IA) et le programmer comme une des vidéos du jour.
- **Pas de veille ici** : la veille des nouveautés (outils vidéo IA, Remotion, TikTok, Instagram) est celle de Themascan
  (`vie/veille/prompt.md`, le dimanche) ; une nouveauté utile à CasaGiga passe par elle, jamais par une tâche de plus.
- **ElevenLabs : jamais de voix gratuite** (Julien, 11/12/2026). Sous 3 000 caractères restants, une ligne « 🔋 Recharger
  ElevenLabs » dans `vie/TODO.md` au lendemain (le ☀️ la dit). À sec, les scripts refusent : moins de vidéos ce jour-là,
  jamais une voix gratuite. Format de sortie : `mp3_44100_128` (le 192 exige l'offre Creator).
- **Élargir sans cesse** (Julien, 11/12/2026) : pas seulement Julien ni des vraies photos ; des fruits ou objets qui font la
  grosse fête dans une CasaGiga (la mode), des scènes IA réalistes (comique, sérieux, romantique, sentimental, une famille
  qui se retrouve), et tout format neuf qu'on imagine ; une idée neuve par semaine au moins entre au catalogue de la spec.
