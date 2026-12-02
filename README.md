# Nouveaux mods Hogwarts Legacy → Discord

Toutes les 15 minutes, GitHub vérifie CurseForge et publie chaque nouveau mod
Hogwarts Legacy dans ton salon Discord (#infos-cruseforge).

## 1. Créer le webhook Discord
1. Sur ton serveur, survole **#infos-cruseforge** → clique sur ⚙️ (Modifier le salon).
2. **Intégrations** → **Webhooks** → **Nouveau webhook**.
3. Donne-lui un nom (ex. « CurseForge ») → **Copier l'URL du webhook**.
   ⚠️ Garde cette URL secrète : n'importe qui l'ayant peut écrire dans ton salon.

## 2. Obtenir la clé API CurseForge
1. Va sur **https://console.curseforge.com** et crée un compte.
2. Menu **API keys** → copie ta clé.

## 3. Créer le dépôt GitHub
1. Crée un compte sur **github.com** si tu n'en as pas.
2. **New repository** → nom : `hogwarts-mods-discord` → **Public** (voir « Bon à savoir ») → **Create repository**.
3. Clique sur **uploading an existing file** et envoie :
   - `notifier.py`
   - le dossier `.github` (avec `workflows/curseforge.yml` dedans)

   Astuce : décompresse le zip, puis glisse le contenu du dossier dans la page GitHub.
   Si le dossier `.github` n'est pas visible (dossier caché), crée le fichier à la main :
   **Add file → Create new file**, nom : `.github/workflows/curseforge.yml`,
   colle le contenu du fichier, puis **Commit changes**.

## 4. Ajouter les secrets
Dans le dépôt : **Settings** → **Secrets and variables** → **Actions** → **New repository secret**.
- Nom `CF_API_KEY` → colle ta clé CurseForge.
- Nom `DISCORD_WEBHOOK_URL` → colle l'URL du webhook.

## 5. Lancer
Onglet **Actions** → **Nouveaux mods Hogwarts Legacy vers Discord** → **Run workflow**.

Au premier lancement, le script mémorise les mods déjà publiés et envoie
**un seul message de test** (le mod le plus récent). Ensuite, il ne publie que
les nouveaux, automatiquement toutes les 15 minutes.

## Bon à savoir
- Tout est gratuit si le dépôt est **public** (les secrets restent cachés, personne ne peut les voir).
  En **privé**, GitHub offre 2 000 minutes par mois : toutes les 15 minutes, ça ne suffit pas.
  Dans ce cas, remplace `*/15` par `*/30` dans le fichier `.yml` (une vérification toutes les 30 minutes).
- Les horaires de GitHub peuvent avoir quelques minutes de retard, c'est normal.
- Le fichier `seen_mods.json` est créé automatiquement : ne le supprime pas, sinon
  le script repart de zéro (il renverra juste un message de test).
- Pour suivre un autre jeu, ajoute dans le fichier `.yml`, sous `env:`, une ligne
  `CF_GAME_SLUG: nom-du-jeu` (le nom tel qu'il apparaît dans l'adresse CurseForge).
