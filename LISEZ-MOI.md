# Sonar automatique

Fabrique et publie seul les Reels de **Sonar Dijon** et **Sonar Lyon**, à midi et 18 h, sans ordinateur allumé.

1. **GitHub Actions** (gratuit, dépôt public) se lance ~2 h 30 avant chaque publication.
2. Collecte des actus (RSS des médias locaux, sans IA).
3. **Claude** (abonnement de Felix) choisit 2 infos, le type de hook, écrit le texte (~20 s) et la légende — un seul appel par vidéo.
4. Voix **elias** (ElevenLabs) tant que le forfait le permet (compteur officiel lu avant chaque génération, plafond en dur à 40 000) ; sinon voix gratuite Microsoft.
5. Images : Wikimedia Commons (licences libres) + `bibliotheque/` (photos déjà validées).
6. Montage `moteur/gabarit-v4.html` (schéma v4) → MP4 → stockage du SaaS → Reel programmé.
7. **Telegram** (@Sonarfelma_bot) : la vidéo arrive avec « Publier maintenant » / « Annuler ». Sans réponse, elle part à l'heure. Le lien arrive après publication.

## Changer le contenu
Tout est dans **`reglages.yml`** : heures, longueur, types de hooks, ton, interdits, sources, couleurs, hashtags, voix.
Modifiable depuis le téléphone (GitHub → fichier → crayon).

## Lancer à la main
GitHub → Actions → « Sonar automatique » → Run workflow (option « essai » = fabrique sans publier ; vidéos téléchargeables dans l'onglet du run).

## Secrets (GitHub → Settings → Secrets → Actions)
`CLAUDE_CODE_OAUTH_TOKEN`, `ELEVENLABS_API_KEY`, `FELMA_SAAS_TOKEN`, `SONAR_TELEGRAM_TOKEN`, `SONAR_TELEGRAM_CHAT`.
