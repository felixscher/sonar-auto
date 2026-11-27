# Savoir Sonar · tout ce qu'on a appris à la main (à lire AVANT BRIEF.md)

Ce fichier résume 3 semaines de vidéos faites à la main avec Felix (11 → 26 novembre 2026), avec les chiffres qui prouvent chaque règle.
Une règle marquée **[PROUVÉ]** vient d'une vraie mesure : ne jamais la casser, même pour « tester ». Le reste est un **[ACQUIS]** validé par Felix à l'œil.
Le carnet `etat/carnet.md` (rempli chaque jour avec les captures de rétention) prime sur ce fichier quand il le contredit avec des chiffres.

## 1. Les chiffres de référence

| Vidéo (date) | Spectateurs | Vues | Durée moy. | Ce qu'on en retient |
|---|---|---|---|---|
| Récap manif « vie chère » (14/11, Dijon) | 2 376 | 7 264 | 12 s / 30 s | Meilleure vidéo. Sujet qui touche toute la ville + vraies photos du lieu. ~3 vues/personne = revisionnage. 19 commentaires. Chute 100 → 45 % entre 0 et 6 s (plan sombre/flou + phrase de contexte à 2,6 s). La carte animée = courbe plate (n'aide pas, ne tue pas). |
| Flash DFCO « 3 ans de suite » (14/11) | 508 | 1 089 | 8 s / 28 s | Ouvre sur une vraie vidéo (fumigènes, supporters). Décrochage 3-8 s dès qu'on repasse sur une photo fixe. |
| Moutarde A (14/11) | 247 | 584 | 7 s / 25 s | ≈50 % à 3 s puis plat à 25 % dès 10 s. 1re image = photo banque + affirmation à 2,1 s : hook trop lent. |
| Moutarde B (14/11) | — | — | 2 s | Seul le hook changé : aplat jaune + texte géant. **PIRE** (≈25 % à 3 s). |

Les vidéos v4 (dès le 18/11 : frères narco, récaps semaine, 19/11, 23/11, 26/11) sont le style actuel ; leurs stats arriveront dans le carnet.

## 2. Règles d'or

### Les 3 premières secondes décident tout
- **[PROUVÉ]** Jamais d'écran de texte seul en ouverture (moutarde B : 2 s de moyenne). La 1re image décide : ce doit être une **vraie image qui bouge** (vidéo de gyrophares, foule, fumigènes, feu de nuit…).
- **[PROUVÉ]** L'info la plus forte doit être dite **avant 1,5 s**, sans contexte avant (manif : la phrase de contexte à 2,6 s fait chuter à 45 %).
- **[PROUVÉ]** Pas de plan sombre ou flou au début (manif). Pas de feu de jour (fumée grise) en ouverture : garder des images nocturnes/rouges.
- **[INTERDIT par Felix, 27/11]** Jamais le nom de la ville crié en ouverture (« Dijon ! », « Lyon ! ») : le hook commence directement par l'info choc ou une interjection (« Stop ! »). Le compte suffit à dire la ville.
- **[ACQUIS]** Premier mot = interjection criée (« Stop ! ») ou directement l'info choc. Typo cinétique géante ligne par ligne au rythme de la voix, **pas de sous-titres en double** pendant le hook. Zéro blanc entre les phrases du hook (≤ 0,1 s).
- **[ACQUIS]** Coupes ultra rapides dans le hook : 0,3-0,6 s par image, 2-3 changements visibles avant 3 s. Jamais de logo en ouverture.

### Garder jusqu'à la fin
- **[PROUVÉ]** Une photo fixe qui dure = décrochage (DFCO 3-8 s). Récit : une coupe toutes les ~1,5 s, 3-5 images par info, zoom/mouvement permanent.
- **[ACQUIS]** Chaque date/lieu/chiffre = « bam » grave + flash + secousse. Motion fort à chaque début d'info (tampon, compteur, chute, dossier, score, ligne de bus).
- **[ACQUIS]** Bus/tram/transports = **toujours en motion** (ligne animée), jamais une photo d'arrêt.
- **[ACQUIS]** « On vous explique tout ! » crié + logo SONAR qui claque sur noir avec ondes (≈1 s), juste après le hook.
- **[ACQUIS]** Fin = question binaire + « Dis-le en commentaire. » + sondage A/B sur images fortes qui défilent, puis boucle vers le hook (fondu 0,5 s) pour pousser le revisionnage.

### Écrire simple (retour direct de Felix : les gens décrochent quand ils ne comprennent pas)
- Chaque info = le fait tel qu'il s'est passé + ce que ça change pour le spectateur, en 2-3 phrases ≤ 8-10 mots.
- Un seul chiffre fort par info, expliqué. Jamais de chiffres comparés en cascade.
- Mots interdits (et tous leurs cousins) : conseil municipal, délibération, desservi, provisoire, ASVP, intersyndicale, mis en examen, anti-incivilités. Les remplacer par ce qu'ils veulent dire (« des agents qui mettent des amendes pour les crottes de chien »).
- Test : un ado de 15 ans qui ne suit pas l'actu comprend tout à la 1re écoute. La précision juridique et les nuances vont dans la légende, pas dans la voix.

### Images
- Vraies photos **du lieu exact** (la boutique, la place, le bâtiment), pas une rue générique ni un panneau de rue « moche ». Sinon « Illustration · », archives : « Archives · ».
- Jamais d'image IA, jamais de photo d'un média ou d'un compte Insta/TikTok sans accord écrit. Pas de visage reconnaissable de particulier, pas de pancarte vulgaire visible au zoom.
- Commons : vignettes 1280 px (sinon erreur 429). Une vidéo basse définition passe en fond flou + vidéo centrée.

### Son
- Voix elias (ElevenLabs), une seule prise, stability 0.1, style 0.9, speed 1.12. Jamais de musique de fond : seulement de vrais bruitages (sirène en nappe ≈ -19 dB sous la voix pour la police, tir lointain sur le mot clé, bam, whoosh sur le logo). Loudnorm -14 LUFS.

### Rigueur (non négociable)
- Faits lus dans les articles uniquement, présumé innocent, aucun nom de suspect/victime/mineur, aucun visage. Hooks qui percutent mais **toujours vrais**.

## 3. Classement de départ des types d'info (du plus fort au moins fort)

Le carnet le recalcule chaque semaine avec les vrais chiffres (`etat/classement.json`). Point de départ :

1. **Faits divers / police / justice** avec images fortes (gyrophares, saisies) : hook naturel, émotion, commentaires.
2. **Mobilisation ou événement qui touche toute la ville** (manif, grève, fermeture massive) : meilleure vidéo à ce jour (7 264 vues).
3. **Info pratique qui change la journée** (bus, grève, travaux, fermeture) : « ça me concerne », hook « toi » ou « alerte ».
4. **Sport local** (DFCO, JDA, OL…) : bonne base, vraie vidéo de supporters en ouverture.
5. **Argent, prix, bons plans** (aides, tarifs, Pass…).
6. **Nouveaux commerces, insolite, identité locale** (moutarde : 584 vues, OK si hook contrarien fort).
7. **Politique et institutions** : toujours en dernier, et seulement traduit en conséquence concrète (« ta taxe foncière… »).

Dans un récap : info la plus forte en hook et en n° 1, la 2e pour tenir le milieu, deux sujets du même registre seulement si rien d'autre n'est fort.

## 4. Références à copier (dans `exemples/`)
- Attention : `2026-11-23-lyon` ouvre sur « Lyon ! » : ne PAS copier cette ouverture (interdite depuis le 27/11).
- `2026-11-18-freres` : LA référence d'énergie et de motion (hook crié, coupes 0,3 s, dossier macOS, bam).
- `2026-11-26-lyon` / `2026-11-26-dijon` : le format récap 3 infos actuel.
- `2026-11-19-soir` : récap du soir avec hook pyromane (images nocturnes rouges).

## 5. Ce que Felix a refusé (ne jamais refaire)
- Intro « Salut Dijon » / logo au début, carte abstraite qui occupe l'écran, aplat de couleur + texte en ouverture.
- Formes cheap (triangles, rubans SVG à dégradé), faux HUD, étiquettes décoratives.
- Face caméra, vraie voix de Felix, musique de fond.

## 6. Leçons des essais automatiques
- **Question finale** (essai du 27/11 : « Tu passes à l'élec ? » hors sujet) : elle porte sur l'info qui touche le plus de monde et ouvre un vrai débat pour/contre lié au fait raconté. Jamais une question générale sans lien avec l'info.
- **Journée faible** : si aucun sujet n'est dans les rangs 1-3 du classement, choisir l'angle le plus concret pour le spectateur (« ta borne », « ton resto ») et ouvrir sur l'image la plus vivante et lumineuse disponible, jamais sur un plan gris.
