# Sonar automatique

Fabrique et publie seul les Reels de **Sonar Dijon** et **Sonar Lyon**, un récap par jour à 18 h, sans ordinateur allumé.

1. **GitHub Actions** (gratuit, dépôt public) se lance ~2 h 30 avant chaque publication.
2. Collecte des actus (RSS des médias locaux, sans IA).
3. **Claude Opus** (abonnement de Felix) travaille comme en séance manuelle, en suivant `BRIEF.md` : lit les articles, note les sujets, écrit 3 hooks et garde le meilleur, prend la voix, choisit et REGARDE les images, monte `sujet.json`, vérifie des captures et corrige.
4. Voix **elias** (ElevenLabs) uniquement : compteur officiel lu avant chaque prise, plafond en dur (40 000/mois), 2 prises max par vidéo. Quota épuisé → pas de vidéo (message Telegram), jamais de dépassement payant.
5. Images : Wikimedia Commons (licences libres) + `bibliotheque/` (photos et vidéos déjà validées).
6. Rendu 60 i/s (`moteur/`, schéma v4) → stockage du SaaS → Reel programmé.
7. **Telegram** (@Sonarfelma_bot) : la vidéo arrive avec « Publier maintenant » / « Annuler ». Sans réponse, elle part à l'heure. Le lien arrive après publication.

## Changer le contenu
Tout est dans **`reglages.yml`** (heures, hooks, ton…) et **`BRIEF.md`** (méthode de travail de Claude, niveau de qualité) : heures, longueur, types de hooks, ton, interdits, sources, couleurs, hashtags, voix.
Modifiable depuis le téléphone (GitHub → fichier → crayon).

## Lancer à la main
GitHub → Actions → « Sonar automatique » → Run workflow (option « essai » = fabrique sans publier ; vidéos téléchargeables dans l'onglet du run).

## Secrets (GitHub → Settings → Secrets → Actions)
`CLAUDE_CODE_OAUTH_TOKEN`, `ELEVENLABS_API_KEY`, `FELMA_SAAS_TOKEN`, `SONAR_TELEGRAM_TOKEN`, `SONAR_TELEGRAM_CHAT`.
