# Mes actualités

## Mise en ligne (sur ordinateur, une seule fois)
1. Sur github.com, crée un dépôt **public**, par exemple `actualites`, avec une branche `main`.
2. Dans **Settings > Pages**, choisis **Source : GitHub Actions**.
3. Envoie tout le contenu de ce dossier à la racine du dépôt :

       git init -b main
       git add .
       git commit -m "Première version"
       git remote add origin https://github.com/TON_PSEUDO/actualites.git
       git push -u origin main

   Le dossier `.github` est caché : `git add .` le prend bien, un glisser-déposer peut l'oublier.
4. Onglet **Actions** : attends la coche verte. L'adresse est `https://TON_PSEUDO.github.io/actualites/`.
5. Ouvre l'étape `python3 recupere.py` : chaque journal affiche OK ou ECHEC, et son nombre de photos.

## Sur le téléphone
Ouvre l'adresse dans Brave, puis menu > **Ajouter à l'écran d'accueil** > **Installer**.
Mets aussi Brave en navigateur par défaut, pour que les articles s'y ouvrent.

## Modifier
- Journaux, rubriques, mots filtrés : `sources.json`
- Couleurs, taille du texte : `site/index.html`

Les nouvelles sont récupérées environ toutes les 30 minutes (GitHub peut avoir du retard).
