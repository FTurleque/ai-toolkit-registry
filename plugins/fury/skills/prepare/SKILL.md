---
name: prepare
description: Préparer en une séance toutes les décisions d’une campagne OpenSpec, puis la réaliser et la livrer dès l’accord sur le plan.
disable-model-invocation: true
---

# Préparer une campagne

L’utilisateur répond une fois, ici. Après son accord, la campagne se déroule jusqu’à la fusion sans autre demande. Toute question oubliée maintenant devient un blocage plus tard : chercher ce qui arrêterait le pilote avant de poser les questions.

## 1. Examiner

1. Lire les consignes du dépôt et le README de FURY.
2. Se placer dans un worktree de campagne, `.claude/worktrees/fury-<campagne>`, créé sous le dépôt principal depuis `origin/<branche par défaut>` après `git fetch`. Reprendre celui qui existe. Si `.claude/worktrees/` n’est pas ignoré par Git, examiner en lecture seule, ajouter ce point au bloc de questions et créer le worktree après la réponse. Ne pas toucher au dossier de travail principal ni aux fichiers non commités qu’il contient ; copier dans le worktree de campagne les changes OpenSpec demandés qui n’existent que là, et le signaler.
3. Examiner tous les changes demandés, les tâches, les migrations et les interfaces communes. Préparer les changes manquants. Vérifier chaque change avec la CLI OpenSpec du projet si elle est disponible.
4. Rechercher les décisions avec adr-policy et adr-audit si disponibles. Pour un choix durable inédit, préparer une proposition avec adr-author. Ne jamais accepter soi-même un ADR.

## 2. Chercher ce qui arrêterait le pilote

Pour chaque tâche, vérifier qu’un agent peut la terminer seul. Relever :

- les tâches manuelles : matériel, second poste, compte, quota, relecture humaine ;
- les tâches qui exigent un tag, une release ou une publication, hors du périmètre de FURY ;
- les outils à télécharger ou à installer, par exemple un navigateur de test ;
- les tâches que seule la CI de la pull request peut prouver, et celles que seule la fusion peut prouver. Placer dans un sprint suivant les changes qui dépendent d’une preuve après fusion ;
- les règles du dépôt qui contredisent le déroulement : manifeste ou suivi ignoré par Git, accord exigé avant commit, revue humaine obligatoire ;
- l’accès à GitHub (`gh auth status`) et les réglages du dépôt : méthode de fusion habituelle, contrôles obligatoires, revue exigée, fusion automatique permise (`allow_auto_merge`). Si elle est désactivée et que des contrôles sont exigés, proposer de l’activer. Seule une réponse enregistrée dans `decisions` autorise un changement de réglage ;
- les règles `ask` et `deny` de `.claude/settings.json` et `.claude/settings.local.json` qui viseraient `git push`, `gh pr create`, `gh pr merge` ou `openspec archive` : elles arrêteraient la campagne. Les citer à l’utilisateur, qui les modifie lui-même.

## 3. Écrire le manifeste

Reprendre `examples/campaign.json` du plugin et écrire `docs/project/sprints/campaigns/<campagne>.json` dans le worktree de campagne. Ce fichier est toujours versionné, avec les tableaux de suivi : vérifier avec `git check-ignore` qu’aucune règle ne l’exclut. Un seul manifeste par campagne, `approved` à false et `delivery` à `merge`. Mettre `delivery` à `local` seulement si l’utilisateur demande de ne rien pousser. Choisir des identifiants de sprint sans dossier existant dans `docs/project/sprints/`. Déclarer les dépendances dans `after` et donner le même verrou aux écritures concurrentes.

Depuis la racine du worktree, exécuter `python "${CLAUDE_PLUGIN_ROOT}/fury.py" plan` avec le chemin du manifeste comme dernier argument. Distinguer vérifications manquantes et vérifications réussies.

## 4. Poser toutes les questions

Présenter en français courant les sprints, les exclusions, les vagues et les points relevés. Poser ensuite toutes les questions dans un même bloc interactif, chacune avec une recommandation et sa conséquence. Au-delà de la limite de l’outil, enchaîner les appels sans travail entre eux.

La dernière question demande l’accord sur le plan. Elle nomme chaque action couverte et la branche visée :

> Approuves-tu ce plan ? L’accord couvre, sans autre demande : développer les changes, committer, pousser, ouvrir une pull request par sprint, y activer l’auto-correction (Auto-fix) et la fusion automatique (auto-merge) dans `<branche>` une fois la CI verte, corriger la CI, archiver les changes, puis supprimer les branches et worktrees créés par FURY. Ni tag, ni release, ni suppression Docker.

Si un arbitrage reste ouvert ou si l’accord est refusé, laisser `approved` à false et s’arrêter là.

## 5. Enchaîner

Enregistrer les réponses non sensibles et la portée de l’accord dans `decisions`, passer `approved` à true, puis relancer `plan`.

Lire ensuite `${CLAUDE_PLUGIN_ROOT}/skills/pilot/SKILL.md` et l’exécuter dans la même session, sur ce manifeste. Dans ses commandes, la racine du plugin est `${CLAUDE_PLUGIN_ROOT}`. Ne pas demander s’il faut commencer, ni renvoyer l’utilisateur vers `/fury:pilot` : son accord est le départ.
