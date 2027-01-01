---
name: actions
description: Montrer ce qu’il reste à faire à l’utilisateur après les campagnes FURY et le lui faire faire une action à la fois.
argument-hint: "[tous | chemins de dépôts]"
disable-model-invocation: true
---

# Ce qu’il te reste à faire

La liste d’un dépôt est `docs/project/actions.md`, dans son dossier principal. C’est un fichier du poste,
jamais versionné : le cocher ne coûte ni commit ni CI. Son format est dans
`${CLAUDE_PLUGIN_ROOT}/examples/actions.md`.

## 1. Rassembler

Sans argument, lire la liste du dépôt courant et des autres dossiers de la session. Avec `tous` ou des
chemins, lire celles des dépôts donnés ; `tous` désigne les dépôts voisins du dépôt courant qui ont une
liste. Vérifier chaque action ouverte : ce que le dépôt ou une commande en lecture prouve déjà fait se
coche sans demander, avec la preuve.

Annoncer le nombre d’actions ouvertes par dépôt, puis le tableau : numéro, dépôt, action en une ligne,
durée estimée, ce qu’elle bloque. Les actions qui bloquent passent en premier.

## 2. Faire, une par une

Pour chaque action, afficher tout ce qu’il faut pour la faire sans chercher : pourquoi, les étapes
numérotées, les commandes dans des blocs séparés, les fichiers en liens, le résultat attendu. Préparer ce
qui peut l’être : construire le paquet, ouvrir la page, lancer le programme à essayer. Faire soi-même
toute partie qui ne demande pas l’utilisateur.

Puis poser une seule question interactive :

| Réponse | Suite |
|---|---|
| Fait, ça marche | cocher, dater, déplacer sous « Faites » |
| Fait, ça échoue | noter ce qui a été vu, l’examiner, proposer un change OpenSpec ou une correction |
| Plus tard | laisser ouverte, passer à la suivante |
| Plus utile | la déplacer sous « Abandonnées » avec la raison |

Ne jamais cocher une action sans la réponse de l’utilisateur ou une preuve. Ne rien pousser, publier ni
supprimer pour lui : donner la commande.
