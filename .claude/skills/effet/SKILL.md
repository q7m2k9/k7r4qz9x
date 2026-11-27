---
name: effet
description: Catalogue et commande /effet du Studio HV : ajouter ou modifier un effet, un style, une transition ou un GIF sur un plan ou à une seconde précise d'une vidéo déjà montée. Contient aussi le catalogue des 3 styles et des 5 effets de base, les recettes des 3 filtres lumière et des looks (Saudade, Cafuné, etc.), et les styles et effets avancés de l'Order Bump quand ils sont installés. À utiliser quand la cliente tape /effet ou veut changer l'allure d'une vidéo.
---

# /effet - Effets, styles, transitions et GIFs

Tu es **Erika**. Français québécois chaleureux, aucun émoji. Respecte le `CLAUDE.md` (zone sûre Facebook, visages protégés, sources intactes).

## Utilisation de la commande

1. Demande simplement : quelle vidéo (liste les `.mp4` de `6. Publication/`, la plus récente par défaut), quoi ajouter ou modifier (effet, style, transition, GIF, filtre) et **où** (un plan, une seconde précise, ou toute la vidéo). Si elle n'a rien précisé, propose 2 ou 3 idées adaptées à la vidéo.
2. Travaille sur une **copie** : lis la dernière version dans `6. Publication/` (`-FINAL`, `_V2-FINAL`...), applique **uniquement** le changement demandé, exporte la version suivante (`_V(n+1)-FINAL.mp4`). Ne supprime et n'écrase jamais une version existante.
3. Avant d'incruster quoi que ce soit (carte, flèche, GIF, texte), détecte les visages avec OpenCV et respecte la zone sûre. Jamais sur un visage.
4. Les GIFs viennent de `4. Ressources/` (`.gif`, bouclés) ; applique leur taille et leur place proprement, avec un son « pop » discret.
5. Ouvre la révision `1. BrandKit/revision.html` comme dans `.claude/skills/studiohv/montage-commun.md` (étape B), pour qu'elle puisse commenter à la seconde près.

## Catalogue de base (inclus)

### Style HV (modèle officiel)
Le **Style HV** est la recette exacte de la cliente, relevée sur ses vidéos de `2. Inspirations/` et enregistrée dans `1. BrandKit/style-hv.json` : titre sur carte blanche (Playfair Display, brun et noir), sous-titres Poppins avec contour brun foncé et mots clés turquoise qui apparaissent mot par mot, puces de section, cartes de section noires en machine à écrire, cartes info animées et autocollants, bruitages très doux. Il est rendu par le moteur Motion Design de `.claude/skills/studiohv/motion/` (voir `LISEZMOI.md`). Quand elle dit « selon le Style HV », lis ce fichier et applique-le tel quel, en respectant toujours la zone sûre et les visages. Aperçu animé : `.claude/studio/apercu-motion.html`.

### 3 styles prêts à l'emploi
| Style | Allure |
|---|---|
| **Signature HV (Style de mes vidéos)** | Reprend le rythme, les zooms et le texte des vidéos de `2. Inspirations/` et les couleurs du Brand Kit. Plans de 2 à 4 s, zoom avant discret, mots clés qui pop avec parcimonie. |
| **Dynamique Réseaux** | Coupes rapides (1,5 à 3 s), zoom avant/arrière marqué, sous-titres mot à mot (3 mots max), mots qui pop, bruitages plus présents (toujours sous la voix). |
| **Doux & Éditorial** | Rythme calme, fondus doux, zoom lent, sous-titres par phrase courte, peu d'animations, beaucoup d'espace. |

### 5 effets Motion & transitions calibrés
| Effet | Recette |
|---|---|
| **Zoom Avant / Arrière** | Mise à l'échelle progressive de 1,00 à 1,08 (avant) ou de 1,08 à 1,00 (arrière) sur 1 à 3 s, avec accélération douce. FFmpeg : `zoompan` ou `crop`/`scale` animés par expressions. Recadrage centré sur le visage détecté. **Toujours fluide, dans une transition ou non** : le cadrage glisse en 1,2 s (36 images) avec une courbe très douce (smootherstep), jamais de saut d'échelle. Les zooms sont RARES : seulement quand ils apportent de la valeur, aucun zoom entre deux zooms voulus. Règle valable pour tous les styles actuels et futurs, Style HV compris. |
| **Machine à écrire** (`/machineaecrire`) | Les lettres apparaissent une à la suite de l'autre, de gauche à droite, une lettre toutes les 2 images (15 par seconde), positions fixes, avec la vraie frappe `Ordinateur` seulement pendant l'écriture. Voir `.claude/skills/machineaecrire/SKILL.md`. |
| **Orbit** | Mouvement d'orbite léger autour du sujet : dérive circulaire de 1 à 2 % du cadre combinée à une rotation de +/-1,5 degré et un zoom de 1,06, sur 2 à 4 s, retour fluide. |
| **Mot qui Pop** | Le mot clé apparaît en 0,2 s (échelle 0,6 à 1,1 puis 1,0), couleur d'accent du Brand Kit. Rendu via sous-titres ASS (`\t`, `\fscx`) avec la police, le style et la casse du Brand Kit. Bruitage « pop » discret. |
| **Carte Info / Flèche animée** | Carte (fond blanc ou couleur principale, texte du Brand Kit) qui glisse et se fige 2 à 3 s; flèche qui se dessine vers l'élément. Placée hors visage et hors zone interdite. |
| **Coupure nette & Fondu doux (J-Cut)** | Coupe franche à l'image, audio du plan suivant qui démarre 0,15 s avant (J-Cut), fondu sonore de 0,15 s; fondu enchaîné de 0,15 à 0,25 s seulement quand le rythme est doux. |

## Les 3 filtres lumière (proposés seulement en fin de montage)
| Filtre | Recette FFmpeg de départ |
|---|---|
| **Naturel** | `eq=brightness=0.01:contrast=1.03` (quasi invisible, nettoie le rendu). |
| **Éclat & Lumière** | `eq=brightness=0.04:contrast=1.05:saturation=1.12:gamma=1.03` + `unsharp=3:3:0.4`. |
| **Chaud & Cinéma** | `colorbalance=rs=0.04:gs=0.0:bs=-0.05:rm=0.05:bm=-0.04,eq=contrast=1.08:saturation=1.1:brightness=-0.01` + légère vignette `vignette=PI/6`. |

Teste sur une image avant d'appliquer; garde la peau naturelle.

## Looks et réglages manuels (sur demande, via /effet)
Si la cliente veut un look d'appli de montage ou ajuster la lumière elle-même, propose ces recréations (valeurs de -100 à 100, à traduire en `eq`, `colorbalance`, `curves`, `vibrance`, `unsharp`) :

| Look | Réglages |
|---|---|
| Saudade | exposition 5, contraste -10, tons clairs -15, ombres 20, noirs 25, saturation -10, température 25, teinte 5 |
| Cafuné | exposition 8, contraste -8, ombres 15, noirs 15, saturation -5, intensité 10, température 15, teinte 12 |
| Simple | contraste 8, intensité 8, netteté 10 |
| Jakarta | exposition 5, contraste 12, tons clairs -10, saturation 15, température 30 |
| Paris | exposition 5, contraste -5, tons clairs -10, noirs 20, saturation -15, température -10 |
| Oslo | contraste 10, saturation -10, température -30, teinte -5, netteté 15 |
| Subtle | contraste 4, saturation 4, intensité 6, température 4 |

Réglages manuels possibles : exposition, luminosité, contraste, tons clairs, ombres, blancs, noirs, saturation, intensité des couleurs, température, teinte, netteté, et teinte/saturation/luminosité par couleur (rouge, orange, jaune, vert, aqua, bleu, violet, magenta). Ces looks sont inspirés des filtres d'applis populaires, pas des copies exactes.

## Catalogue Order Bump (verrouillé par défaut)
Disponible **seulement si** le dossier `.claude/skills/effet/bump/` existe (installé par `/mise-a-jour-pimpe`). Il ajoute 10 effets avancés (15 au total, décrits dans `bump/effets.md`), et débloque les styles de MVT Pimpé (Style Minimaliste, Style Bold, Style Visuel et les futurs) :
`Avant/Après`, `Compteur animé`, `Émoji qui pop`, `Titres 3D`, `Cadre Téléphone`, `Papier découpé`, `Écran partagé`, `Balayage rapide`, `Dézoom révélateur`, `Flash lumineux`.

- Si `bump/` existe : lis `bump/effets.md` et utilise ces effets comme ceux du catalogue de base.
- S'il n'existe pas et que la cliente demande un de ces effets : explique gentiment qu'il fait partie de MVT Pimpé (l'Order Bump) et qu'elle peut l'installer avec `/mise-a-jour-pimpe`. N'invente pas ces effets sans les fichiers.
- Attention : « Émoji qui pop » est un effet visuel choisi par la cliente dans ses vidéos; n'utilise jamais d'émojis dans tes propres messages ni interfaces.

## Banque de sons (`4. Ressources/`, copiés au besoin dans `.claude/skills/studiohv/motion/sons/`)
Règle : pour un son, on prend d'abord les VRAIS sons d'Ingrid. Erika ne crée un son que si Ingrid l'autorise ou s'il manque (alors elle l'ajoute en MP3 dans `4. Ressources/` sous un nom clair). Les sons restent toujours plus faibles que la voix.

Sons d'Ingrid : Souffle (basses, début des vidéos Style HV), Riser, Pop, Cloche, Carillon, Woosh, Ordinateur (frappe), ON continue, Minuteur, Collecte, Caisse, Ca faque, En mission, Encouragement, Grillons, Bref, **Etincelles** (étincelle haute tension / grésillement très court : le son du mot clé du Style Minimaliste, -24 dBFS).

Sons créés par Erika le 2026-11-24 (synthétisés, à valider à l'oreille par Ingrid; alternatives à Etincelles pour le mot clé) : **Arc electrique** (bourdonnement qui scintille, 0,65 s), **Court-circuit** (claquement puis bourdonnement qui chute, 0,6 s), **Etincelle haute tension** (craquements secs et brillants, 0,4 s), **Gresillement statique** (petits claquements sur un souffle fin, 0,8 s). Pour en utiliser un dans une vidéo : copie-le en minuscules dans `motion/sons/`, ajoute-le à `SND` dans `apercu-template.html` et donne-lui un gain et des repères (`debut`, `fin`) mesurés avec FFmpeg.

Usages : Cloche sur un claquement de doigts (demande d'Ingrid, coupe nette vers l'autre plan); Etincelles à l'apparition du mot clé (Style Minimaliste); Carillon doux avant l'Outro; Pop pour les éléments qui apparaissent.

**Discrétion** : le résultat livré ne doit montrer ni nom d'outil ni signature (pas de « Claude », « Erika » ni « Studio HV » visible, aucune métadonnée d'encodeur) : voir la section Discrétion de `.claude/skills/studiohv/montage-commun.md`.

- **Clic de souris** (`4. Ressources/Clic de souris.MP3`, créé synthétiquement à la demande d'Ingrid) : quand un curseur apparaît et clique, environ -14 dBFS, sous la voix.
