---
name: release
description: Préparer une release, l’essayer dans le Bac à sable Windows, la publier après accord, réessayer le paquet publié et mettre la documentation à jour.
argument-hint: "<version>"
disable-model-invocation: true
---

# Release

Rien n’est publié sans un essai réussi dans le Bac à sable Windows **et** l’accord de l’utilisateur. Un
tag poussé et une release publiée ne se reprennent pas.

## 1. Préparer

1. Préparer le fichier des actions comme le dit `${CLAUDE_PLUGIN_ROOT}/skills/pilot/SKILL.md`, « Actions de l’utilisateur ». Lire la procédure de release du dépôt, ses workflows et la section « Release » de
   `docs/project/fury.md`. La compléter si elle manque : construction, fichiers publiés, script d’essai,
   commande de publication.
2. Vérifier : branche par défaut locale égale à `origin`, CI verte sur ce commit, aucune pull request ni
   campagne en attente pour cette version, numéro de version libre.
3. Poser en une seule fois, **avant tout commit**, les questions dont la réponse manque aux sources, et
   demander l’accord pour les pull requests de documentation de cette release : push, ouverture,
   auto-correction, fusion automatique et ménage. Sans cet accord, préparer les pages en local seulement.
4. Faire écrire les notes de version et les pages de mise à niveau par `fury:documenter`, et les livrer
   avant de construire si le dépôt l’exige. Après une telle fusion, refaire le point 2 sur le nouveau
   commit : c’est lui qui sera construit et publié.

## 2. Construire et essayer

Construire le paquet tel qu’il sera publié, dans un dossier de build ignoré par Git. Si seul le workflow
de publication sait le construire, lancer sa répétition et télécharger son artefact.

Écrire ou reprendre le script d’essai du projet, puis lancer :

```powershell
& "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "${CLAUDE_PLUGIN_ROOT}/sandbox.ps1" -Package <dossier du paquet> -TestScript <essai.ps1> -Output <dossier de sortie>
```

Le Bac à sable voit le paquet dans `C:\paquet`, en lecture seule, et écrit dans `C:\sortie`. Le réseau y
est coupé ; ajouter `-Network` seulement si l’installation l’exige, et le dire. Lancer la commande en
arrière-plan. Codes de sortie : `0` réussi, `1` essai en échec, `3` un Bac à sable est déjà ouvert (ne pas
le fermer), `4` délai dépassé, `2` entrée invalide ou Bac à sable absent : dans ce dernier cas, ne rien
publier et ajouter l’action qui active la fonctionnalité Windows. Le journal est `fury-journal.txt` dans le dossier de sortie.

Le script d’essai échoue dès la première erreur (`$ErrorActionPreference = 'Stop'`, codes des programmes
vérifiés) et couvre :

- installation sur un Windows vierge, version affichée, fonctions principales ;
- mise à niveau depuis la dernière version publiée, ajoutée au dossier du paquet : un réglage et une
  donnée écrits avant la mise à niveau sont toujours là après ;
- désinstallation, et ce qu’elle laisse.

Le Bac à sable n’a ni outils de développement ni toutes les langues de Windows : un échec de ce type est
un vrai défaut du paquet. Ne rien y ajouter à la main pour faire passer l’essai. Ce que seul un humain
peut voir, comme un écran d’installeur, devient une action de l’utilisateur.

Ce que la release crée dans Docker se retire ensuite, et l’espace se rend comme le dit
`${CLAUDE_PLUGIN_ROOT}/skills/pilot/SKILL.md`, « Disque Docker ».

Un projet sans paquet Windows le dit et essaie ce qu’il publie, par exemple son image Docker, en retirant
ensuite ce qu’il a créé.

## 3. Publier

Essai réussi seulement. Poser une question interactive qui nomme la version, le commit, les fichiers, la
commande et ce qui ne se reprendra pas. Après le oui, suivre la procédure du dépôt. Une commande qu’une
règle interdit se donne à l’utilisateur, sans la contourner.

## 4. Réessayer le paquet publié

Télécharger les fichiers publiés dans un dossier ignoré neuf, vérifier sommes et attestations, puis
relancer le même essai sur eux. En cas d’échec, le dire aussitôt avec une recommandation : ne supprimer ni
la release ni le tag.

## 5. Terminer

Mettre à jour l’état, la feuille de route et les pages d’installation, puis, avec l’accord du point 1.3, livrer : un push, une pull
request, auto-correction et fusion automatique, et le ménage après la fusion, comme dans
`${CLAUDE_PLUGIN_ROOT}/skills/pilot/SKILL.md`, « Après chaque fusion ». Ajouter à
`docs/project/actions.md` les essais qui restent à la main. Rendre : version, commit, résultats des deux
essais avec le chemin de leurs journaux, actions restantes.
