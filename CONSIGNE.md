# La consigne de nuit — écrire les fiches du jour (la cadence : `python3 usine/cadence.py <jour>`)

> **⛔ USINE ARRÊTÉE le 10/12/2026 par Julien** (*« tu laisses tout tomber »*) : le robot `usine.yml` est désactivé et la tâche de nuit éteinte. Ne rien fabriquer ni programmer tant qu'il n'a pas dit de reprendre (`djobiz/vie`, `specs/usine-videos.md`). **Seule exception, depuis le 11/12/2026 : le TikTok CasaGiga (@casagiga.fr), relancé par Julien, se fait par `CONSIGNE-CASAGIGA.md`.**

> Lue en entier par la tâche Claude de la nuit (1 h – 3 h, heure de Maurice). C'est le **seul** travail de Claude dans
> l'usine : le rendu et l'envoi tournent seuls en GitHub Actions dès que les fiches sont poussées.
> Décision de Julien du 02/12/2026 (dépôt `djobiz/vie`, `specs/usine-videos.md`). Économise le quota : pas de lecture
> inutile, pas de rendu local, pas de recherche web au-delà de ce que `contexte.py` donne (sauf pour vérifier un fait).

## Le déroulé (dans cet ordre)

1. `cd /home/user/usine && git pull -q`.
2. **Le jour visé** : `python3 -c "from datetime import datetime,timedelta;from zoneinfo import ZoneInfo as Z;n=datetime.now(Z('Europe/Paris'));print((n+timedelta(days=1 if n.hour>=7 else 0)).date())"`.
   Si `fiches/<jour>/` a déjà le total de `python3 usine/cadence.py <jour>` : **ne rien faire**, c'est fini.
3. `python3 usine/bilan.py > /dev/null; python3 usine/contexte.py 8` : le bilan des vues (relevé à l'instant), les sujets
   déjà faits, l'actu du jour, 8 annonces CasaGiga.
4. `python3 usine/algo.py <jour>` : **le plan du jour** (`plans/<jour>.json`), créneau par créneau : le mode (exploite,
   explore, libre), le format, le levier, la mise, les médias, l'appel. **On l'écrit tel quel** (voir « L'identité et le
   plan du jour ») ; `verifier.py` bloque une fiche qui s'en écarte.
   Lire `usine/comptes.json` (la `carte` de chaque compte : objectif, identité, formats, leviers) et le bilan, puis écrire les fiches dans `fiches/<jour>/<compte>-<NN>.json` : **le nombre de `python3 usine/cadence.py <jour>`
   pour chaque compte** (Julien, 06/12/2026 : 5 par jour au 07/12, une de plus chaque semaine, 15 au plus ; voir « La cadence »). Écrire compte par compte, un fichier par fiche.
5. `python3 usine/medias.py fiches/<jour>` (les images et vidéos Pexels et CasaGiga trouvées d'avance ; en arrière-plan
   si c'est long, délai 7 200 000 ms), puis
   `python3 usine/voix_eleven.py fiches/<jour>` (la voix ElevenLabs de Casa Giga : voir « La voix ElevenLabs »), puis
   `python3 usine/verifier.py fiches/<jour>` jusqu'à zéro erreur.
6. Une ligne dans `JOURNAL.md` (ce qui a été gardé, changé, essayé, et pourquoi), puis
   `git add -A && git commit -m "Fiches du <jour>" && git push` (réessayer 4 fois si le réseau coupe). Le push lance le
   rendu sur GitHub (un travail par compte).
7. **En arrière-plan** (Bash `run_in_background`, délai 7 200 000 ms) : `python3 usine/envoyer_lot.py fiches/<jour>` ; il
   attend le rendu, programme tout sur Upload-Post, verse le journal et pousse. À sa fin, lire sa dernière ligne
   (`BILAN : n/total`) ; s'il s'est arrêté sur « pas revenu », le relancer une fois (il ne renvoie jamais deux fois
   la même vidéo) ; si tout n'est pas parti, regarder les lignes `échec` et les noter au `JOURNAL.md` (un abonnement
   Upload-Post échu se dit en une ligne, sans rien créer d'autre). Puis terminer.

## L'identité et le plan du jour (Julien, 07/12/2026) — avant tout le reste

Julien, après une vidéo d'Absurdistan prise au hasard (un bulletin météo lu sur une image) : *« c'est un peu nul ; où
sont les leviers, où est l'angle, où est l'identité ? Toutes les vidéos, c'est les mêmes : une news avec une image en
fond, et terminé. Tu as les clés, tu dois tout tenter, tout essayer, faire de l'A/B testing. »*

- **Chaque compte a sa `carte`** dans `usine/comptes.json` : son **objectif** (ce qu'il sert : vendre CasaGiga, une
  audience, plus tard un livre ou une formation), son **identité** (la promesse, l'ouverture, le **rituel** de fin, l'étiquette, le
  ton), les **formats** (les angles) et les **leviers** à essayer, les **médias** permis, et son **pont CasaGiga**.
  **Chaque vidéo se reconnaît** : elle tient la promesse, s'ouvre comme dit l'`ouverture`, porte l'`etiquette` de la
  carte, et finit par le **rituel** (dernière ou avant-dernière scène, avant l'appel ou juste après ; `verifier.py`
  bloque sinon). Une info banale qui ne tient pas la promesse (une météo sur Absurdistan) ne s'écrit pas.
- **Le plan du jour vient de `usine/algo.py`** (notre algorithme, comme celui de TikTok ou « En vrac » de Themascan) :
  ~60 % des créneaux **exploitent** ce qui a fait des vues (tirage pondéré par les vues, jamais figé), ~40 %
  **explorent** (un format et un réglage jamais ou peu essayés), et **un créneau `libre` par compte** dès 4 vidéos : un
  format neuf, inventé dans l'identité du compte, nommé dans `format`. La fiche reprend du plan `mode`, `format`,
  `levier`, `mise`, `medias` et `appel` à l'identique.
- **Les médias** (`medias`) : `vidéos` (au moins 60 % des scènes en vidéo Pexels), `photos` (Pexels ou CasaGiga),
  `archives` (Wikimedia), `mêlé` (rien ne domine) ; une vidéo qui bouge vaut mieux qu'une image fixe, mais on mesure.
  **La mise `jouet`** (les petits bonshommes) est ouverte à tous les comptes, **une par jour au plus** hors Casa Giga
  (`jouet_max`) : le présentateur jouet devant l'écran géant (`ecran`, `photo`, `bande`, `fete`, `fin`), `marque` = le nom
  de l'identité, `slogan` = sa promesse ; jamais les décors de villa hors Casa Giga sauf en fond.
- **Un format `libre` qui bat la moyenne du compte** entre dans les `formats` de sa carte (et une ligne au JOURNAL.md).
  Un format de la carte essayé 4 fois sans jamais passer la moitié de la moyenne en sort.
- **Le but, compte par compte** (Julien, 07/12/2026) : une chaîne qui **prend** se garde, puis on la fait rapporter
  (un livre, une formation, un produit, ou de la pub pour CasaGiga : son `pont`, décidé avec Julien) ; une chaîne qui
  **reste à ~150 vues** (chaque lundi : sous 150 de moyenne trois semaines de suite) **s'arrête, ou repart sous un
  format tout autre**, ou laisse la place à une chaîne neuve ; jamais CasaGiga plaqué sur une chaîne qui ne prend pas.
  Écrit au JOURNAL.md. **Comprendre l'algorithme de TikTok est aussi le but** : chaque leçon (cadence, heure, rodage,
  format qui prend) en une ligne au JOURNAL.md, que le chat du matin reporte dans `djobiz/vie` `specs/algo-tiktok.md`.

## Le calibrage de Julien (n° 1, 02/12/2026) — il prime sur tout

- **De vraies phrases, chaudes, avec le contexte** : on parle à quelqu'un, comme un ami qui raconte. « Vous vous souvenez
  de… ? », « Le 4 décembre 1872, des marins tombent sur un bateau qui avance tout seul. » **Jamais** une suite de
  phrases-clés (« Un bateau. Vide. Personne. ») qu'on ne comprend pas sans contexte. Le contrôle bloque sous 7 mots par
  phrase en moyenne.
- **Le plus choc en tête** (cold open) : la première phrase est le moment le plus fort de l'histoire, pas une accroche
  plaquée (« Tu ne vas pas croire… », « Attends la fin » : interdit).
- **Concret** : des noms, des dates, des lieux, des chiffres, des détails qu'on voit.
- **Plus long si l'histoire le demande** : 30 à 60 s en général (≈ 90 à 170 mots), jusqu'à 90 s pour une vraie histoire.
- Finir sur l'**appel** de la fiche (voir « Le calibrage n° 2 ») : une vraie question qui donne envie de commenter, ou une
  chute, ou l'un des autres leviers d'interaction ; **un seul** par vidéo.

## Le calibrage n° 2 (Julien, 07/11/2026 et 05/12/2026) — les leviers d'interaction, un seul par vidéo

- Les leviers d'interaction (s'abonner, commenter, suivre, taguer un ami, partager) : **un seul par vidéo**, jamais tous
  dans la même ; **on les fait tourner et on mesure**. La fiche le dit dans `appel`, une valeur parmi :
  `abonne-toi`, `commente ton chiffre` (ou toute invitation à commenter : une question, « ton chiffre en commentaire »),
  `tague un ami`, `partage`, `aucun` (une chute, sans appel). Le texte (la dernière scène, ou la `bulle` en jouet) et la
  légende disent ce seul appel-là. Sur un compte, pas plus de 6 fiches avec le même appel (hors `aucun`).
- Chaque fiche porte **toujours** `voix`, `format`, `angle`, `mise`, `levier` (ce qui accroche : « prix choc », « jeu
  devine le prix », « cold open fait divers », « classement », « humour potes »…) et `appel` : `verifier.py` bloque
  sinon, et `bilan.py` donne, compte par compte, la moyenne des vues par mise, voix, format, levier et appel.
  Chaque nuit, en lisant le bilan : refaire plus de ce qui gagne, moins de ce qui perd.

## Les comptes (point de départ : `usine/comptes.json`, Claude décide)

Un grand thème par compte ; à eux tous, tout est couvert : l'actu, les faits divers, l'histoire, les jeux, la
littérature, la philosophie, la science, l'argent, CasaGiga. **@hiboofoo n'est jamais dans l'usine** (Julien le tourne
dans Grok). **kemora** (anglais, histoires vraies incroyables) : `par_jour` à 0 tant que son TikTok n'est pas relié à Upload-Post ; vérifier chaque nuit (`/api/uploadposts/users`, profil `kemora`) et dès qu'il l'est, lui poser `"cadence": {"depuis": <jour>, "debut": 1}` (un compte neuf part à 1 par jour : voir « La cadence »). **@lescalade2 = CasaGiga** : le concept expliqué (une grande maison qu'on loue entière, à plusieurs, pour une
fête, une famille, un groupe ; le prix par personne contre l'hôtel ; les vraies photos de l'annonce avec
`{"casagiga": n°, "i": k}`), grossier et choc de temps en temps ; jamais la CasaGiga n° 1, jamais d'adresse.
**Casa Giga, le cahier des angles (Julien, 05/12/2026 : le compte porte désormais le nom « Casa Giga » ; ce qui plaît, ce
sont les vraies photos des maisons ; il veut du choc, de l'inventif, jamais la même vidéo)**. Ses vidéos du jour suivent le plan (`usine/algo.py`, depuis le 07/12/2026) : l'**annonce** (le format qui marche : une vraie maison, ses photos, le prix par personne ; le
plus fou en tête : piscine, château, 30 couchages) sort le plus souvent tant qu'elle gagne, mais **une vidéo différente a toujours sa chance** (Julien, 07/12/2026) ; les angles de sa carte,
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
le plus de vues sur Casa Giga, et en refaire le lendemain. **La 3D jouet (Julien, 05/12/2026)** : quand le plan donne la mise `jouet` (3 au plus par jour)
(voir « La mise jouet ») : les jeux (devine le prix par personne, combien de
couchages) et le concept expliqué par un bonhomme jouet devant les vraies images ; les autres comme avant.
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
  "levier": "cold open mystère",
  "appel": "commente ton chiffre",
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
  `journal` (papier, photo sépia, l'`etiquette` en manchette : l'histoire, les grands destins, la littérature),
  `jouet` (la 3D jouet mêlée aux vrais médias ; voir « La mise jouet »).
- **levier** et **appel** : voir « Le calibrage n° 2 » ; obligatoires.
- **voix** : `vivienne` ou `remy` (français), `andrew` ou `ava` (anglais) ; jamais une autre. Seule exception :
  `elevenlabs:lucas`, posée par `usine/voix_eleven.py` lui-même (jamais à la main) sur toutes les Casa Giga ; écrire
  la fiche en `vivienne` ou `remy` (la voix de secours).
- **Le jeu** (1 ou 2 par jour en tout, sur `3-secondes`) : ajouter
  `"quiz": {"question": "…", "choix": ["…", "…", "…"], "bonne": 1, "chrono": 5, "chrono_apres": 0}` ; la scène
  `chrono_apres` pose la question, puis 5 s de silence avec le compte à rebours, puis les scènes suivantes donnent la
  réponse et l'expliquent.
- **legende** : une phrase qui donne envie, une question, 3 à 5 hashtags ; ni lien ni @.
- **heure** (facultatif) : `"18:30"`, heure du public, pour un rendez-vous ; sinon l'envoi étale les vidéos sur les 24 h du jour, nuit comprise (Julien, 08/12/2026).

## La mise `jouet` (3D, depuis le 05/12/2026)

Le style des vidéos TikTok « en jouet » : une villa en plastique mat (piscine, jacuzzi, baby-foot, ping-pong, barbecue,
petit but de foot, panneau CASA GIGA), vingt petits bonshommes, le chiffre géant, les étiquettes arrondies, les
sous-titres mot à mot ; **mêlée aux vrais médias** : un bonhomme présentateur devant un écran géant qui passe la vraie
vidéo Pexels ou la vraie photo de l'annonce, ou la vraie photo plein cadre avec un bonhomme qui surgit dans le coin.
Même voix Edge gratuite, même fiche, rien à coder.

- **Quand** : quand le plan du jour le dit (Casa Giga : 3 au plus ; les autres comptes : 1 au plus, voir « L'identité et le
  plan du jour »)  ; toutes les Casa Giga prennent la voix ElevenLabs (Lucas), tant que le crédit tient. Les bons sujets : les jeux (« devine le prix
  par personne », « combien de couchages », « combien de potes rentrent dedans »), le concept expliqué par le
  présentateur jouet devant de vraies images, le calcul hôtel contre Casa Giga. Toujours au moins une vraie maison
  (`ecran` ou `photo` avec `{"casagiga": n, "i": k}`). Les autres comptes : ouverts le 07/12/2026 (Julien : « où sont les petits bonshommes ? »), une par jour au plus.
- **Chaque scène** a un `plan` : un décor jouet — `villa` (vue large), `bande` (les potes devant, en gros plan),
  `maison` (la façade et le panneau), `fete` (tout le monde saute), `hotel` (la tour grise de l'hôtel au fond, pour la
  comparaison), `piscine`, `jacuzzi`, `barbecue`, `pingpong`, `babyfoot`, `foot`, `principe` (vue du dessus), `fin` (le
  logo Casa Giga) — ou un vrai média : `ecran` (le présentateur montre un écran géant : téléphone pour une vidéo,
  grand écran pour une photo ; le `media` est obligatoire) ou `photo` (le média plein cadre, un bonhomme dans le coin ;
  `media` obligatoire). Les décors jouet n'ont pas besoin de `media` (sauf la scène 1, toujours : c'est aussi l'image de
  secours).
- Champs de scène en plus : `gros` (le chiffre géant) et `sous` (la ligne dessous : « par personne », « couchages ») ;
  `etiquette` (l'étiquette arrondie en haut, 2 à 4 mots) ; `comparer` : `["Casa Giga", "40 €", "Hôtel", "100 € +"]` (deux
  cartes, `sous` en dessous) ; `chrono` : 3 à 5 (après la phrase, autant de secondes de silence avec 3, 2, 1 géants :
  le jeu ouvert, réponse en commentaire ; ne compte pas dans les 2 `quiz` du jour) ; `bulle` : « Ton chiffre en
  commentaire » (seulement si l'`appel` est `commente ton chiffre`). Le `quiz` à choix marche aussi (et compte dans les 2).
  Fiche : `etiquette` (l'étiquette de la première scène, ex. « Devine le prix ! ») ; `marque`, `slogan` (facultatifs).
- **Garde-fou** : si le rendu 3D rate ou dépasse 40 min, la fiche part toute seule en `plein` avec ses médias (le journal
  `fabrique` le note : `mise_voulue`, `repli`) ; elle n'arrête jamais le lot.
- Exemple (6 à 9 scènes, 35 à 50 s) :

```json
{
  "id": "2026-12-06-escalade-04", "compte": "escalade", "titre": "Devine le prix par personne : le domaine pour 14",
  "format": "jeu devine le prix", "angle": "la maison en jouet, puis la vraie en preuve", "mise": "jouet",
  "voix": "vivienne", "levier": "jeu devine le prix (compte à rebours)", "appel": "commente ton chiffre",
  "etiquette": "Devine le prix !",
  "legende": "Un domaine entier en Toscane pour 14 potes : tu dirais combien par personne ? Ton chiffre en commentaire. #casagiga #devineleprix #maisonagroupe",
  "scenes": [
    {"texte": "Une maison entière rien que pour votre bande, avec piscine, barbecue et ping-pong, près d'Arezzo en Toscane.",
     "plan": "villa", "gros": "14", "sous": "couchages", "media": {"casagiga": 3793, "i": 0}},
    {"texte": "Et elle existe en vrai : la voilà, c'est une vraie annonce qu'on a trouvée sur CasaGiga.",
     "plan": "ecran", "etiquette": "La vraie maison", "media": {"casagiga": 3793, "i": 4}},
    {"texte": "Alors combien ça coûte par personne et par nuit, si vous êtes quatorze ? Écris ton chiffre en commentaire.",
     "plan": "bande", "gros": "? €", "sous": "par personne", "chrono": 3, "bulle": "Ton chiffre en commentaire"},
    {"texte": "La réponse, c'est quarante euros chacun, pour toute la maison, la piscine comprise.",
     "plan": "fete", "gros": "40 €", "sous": "par personne / nuit"},
    {"texte": "À l'hôtel, pour le même prix, tu n'as même pas une chambre, et encore moins une piscine pour toi.",
     "plan": "hotel", "comparer": ["Casa Giga", "40 €", "Hôtel", "100 € +"], "sous": "par personne / nuit"},
    {"texte": "Le soir, tout le monde cuisine ensemble et mange à la même grande table, comme une vraie famille.",
     "plan": "ecran", "etiquette": "Le soir", "media": {"video": "friends dinner table"}},
    {"texte": "Et le matin, on ouvre les volets sur ce paysage-là, la Toscane rien que pour vous.",
     "plan": "photo", "media": {"casagiga": 3793, "i": 8}},
    {"texte": "C'est ça, une CasaGiga : une grande maison louée en entier, à plusieurs, et la note partagée entre tous.",
     "plan": "fin", "sous": "La maison entière, pour toute la bande"}
  ]
}
```

## La voix ElevenLabs (Julien, 07/12/2026) — toute Casa Giga, une voix survoltée

Julien, 07/12/2026 (le château a passé 1 000 vues, mais on n'y voyait pas assez le château) : *« passer à la vitesse
supérieure »*, ElevenLabs pour la voix, *« un discours assez excité… il faut faire halluciner les gens : ils peuvent venir
à plusieurs, faire la fête, s'éclater, tout faire ; il faut les appâter à fond »*. Remplace le tour des voix du 05/12.

- **Toutes les fiches `escalade` du jour** passent en ElevenLabs (`eleven_v3`, qui joue les émotions). **Les voix se
  testent** (Julien, 07/12/2026 : *« pour les voix, c'est pareil, tu peux essayer différentes voix »*) : `voix_eleven.py`
  choisit seul, fiche par fiche, dans son `POOL` de voix françaises jeunes et vives (Lucas, Yariq, Simon, Léo, Manon) :
  ~60 % la voix qui a fait le plus de vues, ~40 % la moins essayée. Les fiches s'écrivent en voix Edge (`vivienne` ou
  `remy`, la voix de secours) ; le script pose les mp3 et les mots horodatés dans `fiches/<jour>/voix/<fiche>/` et écrit
  `"voix": "elevenlabs:<voix>"`. Le rendu accélère la voix ElevenLabs (`"tempo"`, 1,12 par défaut).
- **Le ton Casa Giga : survolté et jeune** (Julien, 07/12/2026 : *« il est pas si survolté que ça, j'ai vu des vidéos encore
  mieux ; j'aime bien quand ça parle jeune »*) : tutoiement, argot de potes (« de ouf », « grave », « la dinguerie »,
  « on va se mettre bien »), des phrases qui claquent et finissent par « ! », un pote qui n'en revient pas ; on fait
  rêver : à plusieurs, la fête, s'éclater, tout faire. **La voix parle beaucoup et comble tout** : un texte dense, pas de
  blanc (`"pause": 0.05` dans la fiche). Jamais de mensonge sur la maison (ses chiffres viennent de l'annonce). Les
  balises `eleven_v3` : `[excited]` en tête de la 1ʳᵉ scène (le script l'ajoute sinon), `[laughs]`, `[shouts]` ou
  `[whispers]` une ou deux fois ailleurs ; elles se disent, ne s'affichent pas, la voix Edge les retire.
- **Les images s'enchaînent, on ne s'ennuie pas** (Julien, 07/12/2026 : *« tu montres la table, elle est vide, c'est
  pauvre ; tu montres la table, puis des gens qui mangent à table et qui s'éclatent »*) : **une scène = une vraie photo de
  la maison, puis `"puis"`, une vidéo libre de gens qui vivent ce que montre la photo** : la photo dure 40 % de la scène
  (1,4 s au moins), la vidéo le reste. Billard → `{"video": "friends playing pool billiards"}` ; table → `"friends dinner
  party laughing table"` ; cheminée → `"friends toast champagne fireplace"` ; piscine → `"pool party friends"` ; jardin →
  `"friends barbecue garden summer"` ; salon → `"friends dancing living room"` (avec `"repli"` : un mot plus large).
  **8 à 10 scènes, au moins 7 vraies photos de la maison**, une image nouvelle toutes les 2 à 3 secondes. Une maison avec
  moins de 6 photos ne fait pas une annonce. Chaque scène dit ce que montre sa photo. Modèle :
  `fiches/essai/escalade-chateau-v3.json` (le château de la Sarthe, 07/12/2026, 18 plans en 49 s).
- **Le calibrage, sur tout** (Julien, 07/12/2026, vaut pour tous les comptes) : le bilan compare l'heure, la voix, le
  levier, l'appel, le format, la mise, les médias, le rythme (images par 10 s), la durée, et pour chacun les vues et
  l'engagement (likes + commentaires + partages pour 100 vues) ; chaque nuit, en tirer les réglages du lendemain (le
  plan `usine/algo.py` exploite ~60 %, explore ~40 %) et noter au JOURNAL.md ce qui a gagné.
- La clé (`ELEVEN_LABS_API_KEY`) n'existe que dans l'environnement de la tâche de nuit : jamais dans le dépôt, jamais
  dans les secrets GitHub, jamais dans une fiche.
- **Le crédit** : le script lit d'abord l'abonnement ; s'il reste moins de 1 500 caractères (ou moins que le texte), il
  ne fait rien pour les fiches qui ne rentrent plus (elles gardent leur voix Edge) et écrit au `JOURNAL.md`
  « Crédit ElevenLabs épuisé… Julien : recharger ».
  Le dire aussi à Julien dans le compte rendu de la nuit. Jamais rien qui débite une carte (pas de dépassement, pas
  d'achat, pas de changement d'offre).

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

- **Le partage exploiter / explorer, c'est `usine/algo.py`** (ci-dessus) ; ce qui suit vaut pour le choix des sujets.
- Environ **un tiers du lot rejoue ce qui a marché** (le même format, un autre sujet ; un sujet à 1 000 vues et plus peut
  se refaire une semaine après sur un autre compte), **deux tiers explorent** : formats, angles, mises, voix, longueurs
  différents d'une fiche à l'autre (le champ `format` les nomme, pour que le bilan les compare).
- Chaque compte suit sa cadence (ci-dessous) : ce qui se règle, c'est le thème, les formats et les angles ; un compte sous 150 vues
  de moyenne trois jours de suite change d'angle ; on peut **changer le thème d'un compte** dans `comptes.json` (et l'écrire au journal).
- Ce qui monte ailleurs (un format vu dans l'actu des réseaux) se tente le jour même.
- Total : la somme de `usine/cadence.py`, jamais plus de 15 par compte (le plafond TikTok par API).

## La cadence (Julien, 06/12/2026)

Le 05/12/2026, à 15 vidéos par compte d'un coup, **seule la première vidéo de chaque compte a pris** (250-710 vues) ;
les 14 autres sont restées à 0-4 vues, sur les 10 comptes. Le 04/12, à 5 par compte, toutes avaient pris (Casa Giga :
5 vidéos à 1 660-1 840). Les 90 vidéos en trop du lot du 06/12 ont été annulées sur Upload-Post le matin même.
Donc : **comptes rodés, 5 par jour depuis le 07/12/2026, une de plus chaque semaine** (15 au plus, vers le 15/02/2027) ;
**compte neuf, 1 par jour la première semaine après le rodage, une de plus chaque semaine**. C'est `usine/cadence.py`
qui compte (champ `cadence` de `comptes.json`) ; `verifier.py` et `envoyer.py` le suivent. **Chaque lundi**, regarder
dans le bilan les vues par vidéo de la semaine : si la marche franchie les a fait chuter (moins de la moitié de la
semaine d'avant, ou des vidéos à moins de 10 vues), poser `"gel": n` (un cran en dessous) pour une semaine, et
l'écrire au `JOURNAL.md`. Les créneaux restent étalés sur la journée du public (50 min d'écart au moins). **Les sujets du 05/12 jamais servis** (les vidéos 02 à 15 de chaque compte, restées à 0-4 vues à cause de la cadence, pas du sujet ; passées en privé par Julien) peuvent se refaire, en fiche neuve (autre accroche, autre mise), jamais la même vidéo renvoyée.
