# La consigne de nuit — écrire les 150 fiches du jour

> Lue en entier par la tâche Claude de la nuit (1 h – 3 h, heure de Maurice). C'est le **seul** travail de Claude dans
> l'usine : le rendu et l'envoi tournent seuls en GitHub Actions dès que les fiches sont poussées.
> Décision de Julien du 02/12/2026 (dépôt `djobiz/vie`, `specs/usine-videos.md`). Économise le quota : pas de lecture
> inutile, pas de rendu local, pas de recherche web au-delà de ce que `contexte.py` donne (sauf pour vérifier un fait).

## Le déroulé (dans cet ordre)

1. `cd /home/user/usine && git pull -q`.
2. **Le jour visé** : `python3 -c "from datetime import datetime,timedelta;from zoneinfo import ZoneInfo as Z;n=datetime.now(Z('Europe/Paris'));print((n+timedelta(days=1 if n.hour>=7 else 0)).date())"`.
   Si `fiches/<jour>/` a déjà 130 fiches ou plus : **ne rien faire**, c'est fini.
3. `python3 usine/bilan.py > /dev/null; python3 usine/contexte.py 8` : le bilan des vues (relevé à l'instant), les sujets
   déjà faits, l'actu du jour, 8 annonces CasaGiga.
4. Lire `usine/comptes.json` (thème, langue, nombre par jour de chaque compte) et le bilan : **ajuster** (voir « Garder ce
   qui marche »), puis écrire les fiches dans `fiches/<jour>/<compte>-<NN>.json` : **15 par compte, 150 au total**
   (Julien, 02/12/2026 : le maximum, le plafond TikTok par API). Écrire compte par compte, un fichier par fiche.
5. `python3 usine/medias.py fiches/<jour>` (les images et vidéos Pexels et CasaGiga trouvées d'avance ; en arrière-plan
   si c'est long, délai 7 200 000 ms), puis
   `python3 usine/verifier.py fiches/<jour>` jusqu'à zéro erreur.
6. Une ligne dans `JOURNAL.md` (ce qui a été gardé, changé, essayé, et pourquoi), puis
   `git add -A && git commit -m "Fiches du <jour>" && git push` (réessayer 4 fois si le réseau coupe). Le push lance le
   rendu sur GitHub (un travail par compte).
7. **En arrière-plan** (Bash `run_in_background`, délai 7 200 000 ms) : `python3 usine/envoyer_lot.py fiches/<jour>` ; il
   attend le rendu, programme tout sur Upload-Post, verse le journal et pousse. À sa fin, lire sa dernière ligne
   (`BILAN : n/150`) ; s'il s'est arrêté sur « pas revenu », le relancer une fois (il ne renvoie jamais deux fois
   la même vidéo) ; si ce n'est pas 150/150, regarder les lignes `échec` et les noter au `JOURNAL.md` (un abonnement
   Upload-Post échu se dit en une ligne, sans rien créer d'autre). Puis terminer.

## Le calibrage de Julien (n° 1, 02/12/2026) — il prime sur tout

- **De vraies phrases, chaudes, avec le contexte** : on parle à quelqu'un, comme un ami qui raconte. « Vous vous souvenez
  de… ? », « Le 4 décembre 1872, des marins tombent sur un bateau qui avance tout seul. » **Jamais** une suite de
  phrases-clés (« Un bateau. Vide. Personne. ») qu'on ne comprend pas sans contexte. Le contrôle bloque sous 7 mots par
  phrase en moyenne.
- **Le plus choc en tête** (cold open) : la première phrase est le moment le plus fort de l'histoire, pas une accroche
  plaquée (« Tu ne vas pas croire… », « Attends la fin » : interdit).
- **Concret** : des noms, des dates, des lieux, des chiffres, des détails qu'on voit.
- **Plus long si l'histoire le demande** : 30 à 60 s en général (≈ 90 à 170 mots), jusqu'à 90 s pour une vraie histoire.
- Finir par une vraie question qui donne envie de commenter, ou une chute, jamais « abonne-toi ».

## Les comptes (point de départ : `usine/comptes.json`, Claude décide)

Un grand thème par compte ; à eux tous, tout est couvert : l'actu, les faits divers, l'histoire, les jeux, la
littérature, la philosophie, la science, l'argent, CasaGiga. **@hiboofoo n'est jamais dans l'usine** (Julien le tourne
dans Grok). **kemora** (anglais, histoires vraies incroyables) : `par_jour` à 0 tant que son TikTok n'est pas relié à Upload-Post ; vérifier chaque nuit (`/api/uploadposts/users`, profil `kemora`) et le passer à 15 dès qu'il l'est (total 165). **@lescalade2 = CasaGiga** : le concept expliqué (une grande maison qu'on loue entière, à plusieurs, pour une
fête, une famille, un groupe ; le prix par personne contre l'hôtel ; les vraies photos de l'annonce avec
`{"casagiga": n°, "i": k}`), grossier et choc de temps en temps ; jamais la CasaGiga n° 1, jamais d'adresse.
**Casa Giga, le cahier des angles (Julien, 05/12/2026 : le compte porte désormais le nom « Casa Giga » ; ce qui plaît, ce
sont les vraies photos des maisons ; il veut du choc, de l'inventif, jamais la même vidéo)**. Les 15 du jour se
répartissent ainsi : **5 « annonce »** (le format qui marche : une vraie maison, ses photos, le prix par personne ; le
plus fou en tête : piscine, château, 30 couchages) ; **10 qui explorent, au moins 5 angles différents dans la journée**,
parmi : la **soirée racontée** (« On était seize, il était trois heures du matin… », un récit vécu à la première
personne, des vidéos Pexels de gens qui font la fête, dansent, trinquent, puis la vraie maison en preuve) ; les **types
de potes en Casa Giga** (celui qui dort jamais, celle qui fait les comptes, le relou de la playlist) ; le **calcul qui
choque** (hôtel contre Casa Giga, le chiffre géant) ; le **classement** (les 3 maisons les plus folles de la semaine) ;
le **grossier/jeune** (argot, un gros mot assumé, l'enterrement de vie de garçon, le « ce qui se passe en Casa Giga reste
en Casa Giga ») ; le **c'est quoi une Casa Giga** expliqué à quelqu'un qui n'en a jamais entendu parler. Les vidéos de fête
(`{"video": "friends party dancing night"}`, « toast champagne friends », « pool party villa », « group dinner laughing »)
donnent l'émotion, les photos de l'annonce la preuve : jamais une vidéo sans une vraie maison. **Toujours le concept (Julien, 05/12/2026 : « il faut qu'on reste tout le temps sur l'explication de ce que c'est une Casa
Giga »)** : quel que soit l'angle, chaque vidéo dit ce qu'est une Casa Giga (une grande maison louée entière, à plusieurs,
pour faire la fête ou se retrouver) et **montre tout ce qu'on y fait** : foot dans le jardin, baby-foot, ping-pong,
jacuzzi, piscine, barbecue, grande tablée, billard, soirée dansante (vidéos libres : « friends playing foosball »,
« table tennis friends », « hot tub friends », « backyard football friends », « pool party », « barbecue friends »),
mêlées aux vraies photos de l'annonce. On ne lâche pas ce compte : c'est celui qui marche. Le nom s'écrit
« CasaGiga » dans le texte (la voix dit « Casa Jiga », le G de géant). Chaque nuit, noter au JOURNAL.md quel angle a fait
le plus de vues sur Casa Giga, et en refaire le lendemain.
`le-fil` et `tazilo` parlent **anglais** (public américain, voix `andrew` ou `ava`).

## La fiche

```json
{
  "id": "2026-12-03-mars-01",
  "compte": "mars",
  "titre": "Le Mary Celeste",
  "format": "affaire racontée",
  "angle": "mystère jamais résolu ; cold open sur le bateau vide",
  "mise": "plein",
  "voix": "remy",
  "etiquette": "Affaire vraie",
  "legende": "Un navire retrouvé intact… et personne à bord. Toi, tu penses qu'il s'est passé quoi ? #mystere #histoirevraie",
  "sources": ["https://fr.wikipedia.org/wiki/Mary_Celeste"],
  "scenes": [
    {"texte": "Le 4 décembre 1872, des marins tombent sur un bateau qui avance tout seul, au milieu de l'Atlantique.", "gros": "1872",
     "media": {"video": "old sailing ship ocean fog"}},
    {"texte": "Ils montent à bord, et tout est en place : les voiles, six mois de vivres, les affaires de l'équipage.",
     "media": {"wiki": "Mary Celeste ship", "repli": "old wooden ship deck"}}
  ]
}
```

- **id** : `<jour>-<compte>-<NN>` ; **compte** : la place Upload-Post (clé de `comptes.json`).
- **Économiser Pexels** (25 000 recherches par mois, ~750 par nuit au plus) : 3 ou 4 recherches différentes par vidéo,
  la même requête resservie avec `"i": 1, 2…` pour un autre plan du même résultat ; `wiki` (gratuit, sans compte) pour
  tout ce qui est réel (une personne, un lieu, un événement, une œuvre).
- **scenes** : 4 à 10 en général, **une ou deux phrases chacune** (une scène = un plan, 4 à 8 s). `gros` (facultatif) :
  un chiffre, une date, deux ou trois mots géants au début de la scène.
- **media** (une recherche par scène, **en anglais**, concrète, ce qu'on voit) :
  `{"video": "…"}` (Pexels Videos, portrait ; le meilleur pour l'émotion), `{"photo": "…"}` (Pexels),
  `{"wiki": "…", "repli": "…"}` (Wikimedia Commons : une vraie personne, un vrai lieu, une archive ; `repli` = la
  recherche Pexels si rien n'est trouvé), `{"casagiga": 39, "i": 2}` (la 3ᵉ photo de l'annonce 39), `{"url": "…"}`.
  Une personne célèbre se montre par `wiki` (son nom exact), jamais par Pexels.
- **mise** : `plein` (l'image en grand, sous-titres mot à mot), `cadre` (l'image dans un cadre sur fond de couleur),
  `journal` (papier, photo sépia, l'`etiquette` en manchette : l'histoire, les grands destins, la littérature).
- **voix** : `vivienne` ou `remy` (français), `andrew` ou `ava` (anglais) ; jamais une autre.
- **Le jeu** (1 ou 2 par jour en tout, sur `3-secondes`) : ajouter
  `"quiz": {"question": "…", "choix": ["…", "…", "…"], "bonne": 1, "chrono": 5, "chrono_apres": 0}` ; la scène
  `chrono_apres` pose la question, puis 5 s de silence avec le compte à rebours, puis les scènes suivantes donnent la
  réponse et l'expliquent.
- **legende** : une phrase qui donne envie, une question, 3 à 5 hashtags ; ni lien ni @.
- **heure** (facultatif) : `"18:30"`, heure du public, pour un rendez-vous ; sinon l'envoi étale la journée de 7 h 30 à 22 h 30.

## Les pièges de la voix (Edge, gratuite)

- Jamais une phrase d'un seul mot (« Minuit. ») : la voix bascule en anglais. Le rythme passe par les virgules.
- « CasaGiga » est réécrit tout seul pour la voix ; ne pas l'épeler autrement.
- Les nombres en chiffres (« 1872 », « 3 millions ») ; pas de sigles à points (« O.K. »).
- Pas d'emoji ni de `*` dans `texte`.

## Ce qu'on ne fait pas

- Rien d'inventé présenté comme vrai : l'actu et les faits divers viennent de `contexte.py` ou d'une source vérifiée
  (mettre le lien dans `sources`). Une affaire en cours : les faits établis, la présomption d'innocence, pas de nom de
  victime mineure, pas de gore.
- Pas de personne privée reconnaissable, pas de politique partisane (on raconte, on ne prend pas parti).
- Pas deux fois le même sujet (liste « Sujets déjà faits »).

## Garder ce qui marche (chaque nuit, en lisant le bilan)

- Environ **un tiers du lot rejoue ce qui a marché** (le même format, un autre sujet ; un sujet à 1 000 vues et plus peut
  se refaire une semaine après sur un autre compte), **deux tiers explorent** : formats, angles, mises, voix, longueurs
  différents d'une fiche à l'autre (le champ `format` les nomme, pour que le bilan les compare).
- Chaque compte est au maximum (15) : ce qui se règle, c'est le thème, les formats et les angles ; un compte sous 150 vues
  de moyenne trois jours de suite change d'angle ; on peut **changer le thème d'un compte** dans `comptes.json` (et l'écrire au journal).
- Ce qui monte ailleurs (un format vu dans l'actu des réseaux) se tente le jour même.
- Total : 150 par jour, jamais plus de 15 par compte (le plafond TikTok par API).
