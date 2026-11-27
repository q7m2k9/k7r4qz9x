# Moteur Motion Design du Studio HV

Aucun serveur, aucune installation lourde : tout est de l'HTML, du CSS et du JavaScript ouverts en `file://`.

## Fichiers
- `apercu-template.html` : le moteur. Il lit une chronologie JSON (titre, puces, cartes de section, cartes info, autocollants, sous-titres mot à mot, visages et hauteurs par plan) et dessine les animations à chaque image à partir du temps de la vidéo.
- `emojis/` : emojis animés Noto en .webp (voir plus bas).
- `polices/` : Poppins (Regular, Bold, ExtraBold) et Playfair Display, copiées dans `.claude/studio/apercu/polices/` à chaque génération.
- La recette (couleurs, polices, tailles, animations) vient de `1. BrandKit/style-hv.json`.

## Générer l'aperçu animé (`.claude/studio/apercu-motion.html`)
1. Prépare la vidéo de base sans animations (coupes, silences, cadrages, voix) : `.claude/studio/apercu/<nom>_base.mp4`, 1080x1920, 30 i/s.
2. Calcule la chronologie : temps de chaque mot (Whisper, recalculé après les coupes), rectangles des visages de chaque plan, puis hauteurs `chipY` (au moins 55 px sous le menton le plus bas, minimum 1100) et `subY` (`chipY + 125`, toujours entre 52 % et 72 % de la hauteur). Les cartes info et titres vont en haut, jamais sur un visage.
3. Remplace dans le gabarit : `/*__TIMELINE__*/{}` par le JSON, `__TITRE__`, `__VIDEO__` (chemin relatif encodé) et `__POLICES__`; écris le résultat dans `.claude/studio/apercu-motion_<nom de la vidéo>.html` (un fichier par vidéo, conservé pour y revenir plus tard).
4. Vérifie : ouvre `?rendu=1&t=<seconde>` avec Playwright (Edge ou Chrome déjà installé, `channel="msedge"` ou `"chrome"`), contrôle que aucun élément visible ne touche un visage, puis ouvre la page dans Chrome (`start "" chrome "<chemin>"`).

Les pages sont dans `.claude/studio/`, à côté du dossier `apercu/` dont elles dépendent.

## Rendu final (V1)
La même page, ouverte avec `?rendu=1&t=<seconde>` dans une fenêtre de 1080x1920, affiche seulement les animations sur fond transparent. Capture chaque image (30 par seconde) en PNG avec `page.screenshot(omit_background=True)` (Playwright : `python -m pip install playwright`, aucun téléchargement de navigateur grâce à `channel="msedge"` ou `"chrome"`), puis superpose avec FFmpeg (`overlay`) sur la vidéo de base et ajoute les bruitages générés avec Python/FFmpeg. Exporte dans `6. Publication/`.

## Règles
- Aucun émoji dans les cartes, puces ou autocollants : pictogrammes dessinés en SVG.
- Les sous-titres restent à gauche de 82 % de la largeur (boutons Facebook) : centre à 480 px, largeur 760 px.
- Les bruitages restent très bas, sous la voix.

## Éléments gérés par le moteur
Titre avec riser (le titre disparaît à la fin du riser, placé plus bas quand les visages le permettent), puces, sous-titres 1 ligne en blocs de 3 mots (mots turquoise qui poppent), carte de section en machine à écrire (28 et 22 lettres par seconde), cartes info droites (liste, courbe, jauge), emojis animés, Motion plein écran sur `4. Ressources/Background Motion Design.png`, Outro `4. Ressources/Outro.png` (3 s, fondu de 0,6 s).
Les positions (puce, sous-titres, emoji, cartes) sont identiques dans toute la vidéo et ne changent que si les visages bougent.

## Sons et emojis
- `sons/` : vrais effets sonores de la banque ChatCut (mp3) lus par l'aperçu et à réutiliser dans l'export final avec FFmpeg (adelay + amix, volume très bas).
- `emojis/` : emojis animés Noto (.webp, CC-BY 4.0), téléchargés depuis https://fonts.gstatic.com/s/e/notoemoji/latest/<code>/512.webp

## Sons intégrés
Les sons de `sons/` sont encodés dans la page par le générateur (placeholder `/*__SONS__*/{}`) et joués avec WebAudio : aucun fichier externe à charger, synchronisation précise. `riser-titre.mp3` est le riser de la banque coupé net sur son pic.
## Filtres de couleur
Le générateur lit `1. BrandKit/filtre-*.json` et les ajoute aux 3 filtres de départ de la page.

## Export final
`exporter.py` (à lancer seulement sur demande de la cliente) : images transparentes (Playwright), voix naturelle, effets aux niveaux du Style HV (fondus de 0,05 s), assemblage FFmpeg et mesure finale. Les moments des sons viennent de la page (window.hvMarks), donc l'export est identique à l'aperçu.

## Sons
Les sons de `sons/` sont les vrais fichiers d'Ingrid (souffle, riser, pop, cloche, carillon, woosh, ordinateur, on-continue). Le générateur mesure pour chacun la crête, le début et la fin réels, et cale l'attaque sur le mouvement. Aucun son synthétisé.

## Ajouts (zoom fluide, machine à écrire, couleurs ciblées)
- `build_base` : le zoom glisse en 0,6 s (smoothstep) entre deux cadrages; la voix et l'image restent sur la même grille de 30 i/s.
- Carte de section : machine à écrire d'une lettre toutes les 2 images (`PAS_FRAPPE = 2`), positions fixes.
- Gabarit : le placeholder `/*__VBAS__*/""` reçoit la copie 540x960 de la vidéo de base en `data:video/mp4;base64,...` (générée avec `ffmpeg -vf scale=540:960 -crf 27 -an`), indispensable pour les couleurs ciblées (un navigateur interdit de lire les pixels d'une vidéo chargée depuis un fichier).
- Export : `exporter.py ... --tsl '{"rouge":{"h":10,"s":20,"l":0}}'`; le texte « EXPORTE MA VIDÉO » de la page ajoute `| TSL : {...}` quand des couleurs ciblées sont réglées.

## Couleurs de la cliente
L'interface et le storyboard (`storyboard_hv.py`) sont FIGÉS. `palette.py` remplace les couleurs HV des seuls éléments de la vidéo dans la page générée par celles du Brand Kit de la cliente (principale = brun, secondaire = sable et crème, accent = turquoise; le contour brun foncé et les teintes claires sont calculés à partir d'elles). Sans effet si le Brand Kit est absent ou aux couleurs HV. À lancer après la génération de `apercu-motion.html`, avant l'ouverture dans Chrome et avant l'export.

## Ajouts (revue de « Chaine MVT »)
- **Titre** : `D.titre.largeurMax` (940 par défaut). Le moteur mesure la carte une fois les polices chargées et réduit la taille (variable `--k`) pour qu'elle tienne sur deux lignes.
- **Sous-titres** : un mot peut porter `hv: true` (turquoise #29bfd4, pour « HV »; seulement quand la cliente le demande, par défaut « studio HV » est tout blanc) et un bloc peut porter `y` (hauteur du centre, entre 52 % et 72 %).
- **Pleins écran sur mesure** : `D.pleins` = liste d'objets `{type, t0, t1, fond, titre[], sons[]}`.
  - `flamme` : flamme qui s'éteint (100 % à 0 %) puis téléphone qui glisse; mêmes champs que `batterie`.
  - `batterie` : `tVide` (fin de la décharge), `durVide`, `tTel` (arrivée du téléphone), `cy`.
  - `horloge` : `tFin`; horloge de 9 h à 18 h (heure écrite), ciel du jour au soir (soleil), visage du sourire à l'énervement.
  - `commentaire` : `texte`, `lien`, `tBulle` (apparition), `tDoigt` (le doigt appuie sur le lien).
  - `sons` : `[{t, k}]` avec k parmi whoosh, pop, carillon, ding... (au plus 2 par Motion).
- `D.outro.carillonT` : Carillon de l'Outro (0,15 s avant la transition); `sonT` reste vide (plus de « On continue »).
- `exporter.py` contrôle la couverture plein écran de `D.plein` et de chaque élément de `D.pleins`.
- Plein `cercles` : champ `go` (début du glissement de la pastille); `D.sonsExtra` = `[{t,k}]` sons sur un mot.
- Mot `colle: true` : ponctuation collée au mot précédent (pas d'espace), blanche.
- Emoji : champs `y` et `size` (1410 et 160 par défaut dans cette série).
- Pleins écran : plus aucun fondu de sortie (coupure nette).
- Carte `courbe` : champ `axeY` (libellé vertical) en plus de `axeX`.
- `sons` d'un plein : `end: true` pour qu'un son (ex. riser) FINISSE à l'instant `t`.

## Variante minimaliste
`style-minimaliste.json` (Order Bump) décrit le style; `apercu-template.html` le dessine quand `D.style.variante === "minimaliste"` (classe `mini` sur le body) : sous-titres Poppins 400 de 40 px en minuscules sans contour, mot clé (`acc: true`) en Playfair italique 2,5 fois plus grand, fondu de 0,3 s sans pop. Le Style HV n'est pas touché. Testé le 2026-11-24 avec Playwright (3 images, aucune erreur de page).

Italique : `polices/PlayfairDisplay-Italic.ttf` (vraie italique, Google Fonts). `D.style.italique = false` donne un mot clé droit.
