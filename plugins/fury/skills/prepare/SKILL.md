---
name: prepare
description: Préparer en une séance toutes les décisions d’une campagne OpenSpec, puis la réaliser et la livrer dès l’accord sur le plan.
argument-hint: "[tous | sprints ou changes]"
disable-model-invocation: true
---

# Préparer une campagne

L’utilisateur répond une fois, ici. Après son accord, la campagne se déroule jusqu’à la fusion sans autre demande. Toute question oubliée maintenant devient un blocage plus tard : chercher ce qui arrêterait le pilote avant de poser les questions.

## 1. Examiner

1. Lire les consignes du dépôt et le README de FURY. Délimiter le lot :
   - *sprints ou changes nommés* : ceux-là ;
   - *`tous`, ou aucun argument* : tous les sprints non terminés du dernier audit ou de la dernière feuille de route du dépôt. À défaut, tous les changes OpenSpec actifs, regroupés en sprints. Écarter ce qui est déjà archivé ou fusionné et ce qu’une autre campagne ou session réalise déjà ; le dire dans la présentation du plan.
2. Se placer dans un worktree de campagne, `.claude/worktrees/fury-<campagne>`, créé sous le dépôt principal sur la branche locale `fury/<campagne>`, depuis `origin/<branche par défaut>` après `git fetch`. Laisser la session dans le dossier principal et lancer dans un sous-shell, `(cd <worktree> && …)`, ce qui vise le worktree. Ne pas utiliser `git -C` : les règles de permission ne reconnaissent pas cette forme. Reprendre celui qui existe. Si `.claude/worktrees/` n’est pas ignoré par Git, le signaler et demander ce seul point avant d’aller plus loin : la préparation écrit dans ce worktree. Ne pas toucher au dossier de travail principal ni aux fichiers non commités qu’il contient ; copier dans le worktree de campagne les changes OpenSpec demandés qui n’existent que là, et le signaler.
3. Examiner tous les changes demandés, les tâches, les migrations et les interfaces communes. Préparer les changes manquants. Vérifier chaque change avec la CLI OpenSpec du projet si elle est disponible.

## 2. Confronter chaque change aux décisions d’architecture

Lire le registre des ADR du dépôt et confronter chaque change, tâche par tâche, aux décisions acceptées, avec adr-check, adr-audit et adr-policy si disponibles. Une mention « ADR : aucun » dans un change ne dispense pas de cette lecture.

- *Conforme* : citer les ADR applicables dans `decisions`.
- *Contraire à une décision acceptée, ou choix durable inédit* : adapter le change pour qu’il respecte la décision. Sinon, rédiger tout de suite avec adr-author la proposition d’ADR, ou celle qui remplace la décision, au statut « Proposé », dans le worktree de campagne. Son acceptation est une question de l’étape 5.

Ne jamais accepter soi-même un ADR. Un change dont l’ADR n’est pas accepté sort du plan.

## 3. Chercher ce qui arrêterait le pilote

Pour chaque tâche, vérifier qu’un agent peut la terminer seul. Relever :

- les tâches manuelles : matériel, second poste, compte, quota, relecture humaine ;
- les tâches qui exigent un tag, une release ou une publication, hors du périmètre de FURY ;
- les outils à télécharger ou à installer, par exemple un navigateur de test ;
- les variables d’environnement, secrets et fichiers locaux non versionnés que les tâches ajoutent ou lisent : entrées de `.env`, jetons, certificats. Relever leur nom et leur rôle dans les changes et dans le code qui lit la configuration, sans ouvrir `.env` ni un fichier que les règles interdisent de lire. Ne jamais demander ni écrire la valeur d’un secret. Donner le chemin exact du fichier à compléter, dans le dossier principal. Un fichier ignoré par Git n’existe pas dans les worktrees où les agents travaillent : si un contrôle local en a besoin, demander l’accord de le copier dans les worktrees de la campagne, sans l’ouvrir. Sans cet accord, laisser ce contrôle à la CI ou sortir le change du plan ;
- les actions que les règles ou les hooks du dépôt réservent à l’utilisateur : déplacer ou renommer un fichier du registre des ADR, modifier un fichier protégé, lancer une commande interdite aux assistants. Écrire la commande exacte ;
- les tâches que seule la CI de la pull request ou la fusion peut prouver. Une case ouverte empêche l’archivage avant le push, donc impose une seconde pull request. Réécrire la tâche pour qu’un contrôle local la prouve. Sinon, la retirer de `tasks.md` et l’inscrire dans `decisions` comme vérification que le pilote fait après la fusion et rapporte. Pour « CI verte », les contrôles exigés et la fusion automatique tiennent lieu de preuve. Placer dans un sprint suivant un change qui dépend d’un effet de la fusion d’un autre ;
- les ressources du poste que deux changes ne peuvent pas utiliser ensemble : port, base, conteneur, GPU ;
- les règles du dépôt qui contredisent le déroulement : manifeste ou suivi ignoré par Git, accord exigé avant commit, revue humaine obligatoire, fusion automatique interdite par une consigne ;
- l’accès à GitHub (`gh auth status`) et les réglages du dépôt : méthode de fusion habituelle, contrôles obligatoires, branche exigée à jour, revue exigée, fusion automatique permise (`allow_auto_merge`), suppression de la branche à la fusion (`delete_branch_on_merge`). Si la fusion automatique est désactivée et que des contrôles sont exigés, proposer de l’activer. Seule une réponse enregistrée dans `decisions` autorise un changement de réglage ;
- le coût de la CI : durée d’une exécution récente sur une pull request (`gh run list`). Le donner dans la présentation du plan, avec le nombre de pull requests prévu ;
- les pull requests ouvertes des autres sessions qui touchent les mêmes fichiers, et les sessions qui modifient le dossier principal sans commit ;
- les règles `ask` et `deny` de `.claude/settings.json` et `.claude/settings.local.json` qui viseraient `git push`, `gh pr create`, `gh pr merge`, `openspec archive` ou une commande dont les tâches ont besoin, par exemple `curl` : elles arrêteraient la campagne. Les citer à l’utilisateur, qui les modifie lui-même ;
- les hooks du dépôt qui demandent une confirmation. Sans personne devant l’écran, une seule demande fige la campagne pendant des heures. Le code en ligne de commande (`node -e`, `python -c`) est un cas fréquent. Citer celles que les tâches déclencheraient, avec le moment prévu, ou écarter ces tâches.

## 4. Écrire le manifeste

Reprendre `examples/campaign.json` du plugin et écrire `docs/project/sprints/campaigns/<campagne>.json` dans le worktree de campagne. Ce fichier est toujours versionné, avec les tableaux de suivi : vérifier avec `git check-ignore` qu’aucune règle ne l’exclut. Un seul manifeste par campagne, `approved` à false, `delivery` à `merge`, `parallel` et `parallel_sprints` à 3, `follow_ups` à true. Mettre `delivery` à `local`, et `follow_ups` à false, seulement si l’utilisateur demande de ne rien pousser. Choisir des identifiants de sprint sans dossier existant dans `docs/project/sprints/`.

Un sprint donne une seule pull request, quel que soit le nombre de sprints du lot. Les sprints qui ne partagent ni verrou ni dépendance se développent en même temps, chacun sur sa branche locale ; leurs pull requests s’ouvrent l’une après l’autre. Les autres se suivent dans l’ordre du plan. Le parallélisme dépend donc de l’exactitude du manifeste :

- déclarer les dépendances dans `after`, y compris vers un change d’un sprint antérieur ;
- donner le même verrou aux changes qui modifient les mêmes fichiers ou la même capacité OpenSpec, et à ceux qui utilisent la même ressource du poste ;
- ne pas mettre de verrou pour un fichier de synthèse que chaque sprint complète, comme un index ou un journal des changements : ce conflit se résout quand la branche reçoit la branche par défaut, avant son push ;
- dans le doute, mettre un verrou.

Depuis la racine du worktree, exécuter `python "${CLAUDE_PLUGIN_ROOT}/fury.py" plan` avec le chemin du manifeste comme dernier argument. Distinguer vérifications manquantes et vérifications réussies.

## 5. Poser toutes les questions

Présenter en français courant les sprints, ceux qui se développeront en même temps, le nombre de pull requests et le coût de CI attendu, les exclusions, les vagues et les points relevés. Montrer le texte de chaque ADR proposé. Poser ensuite toutes les questions dans un même bloc interactif, chacune avec une recommandation et sa conséquence. Au-delà de la limite de l’outil, enchaîner les appels sans travail entre eux.

Le bloc contient, quand il y a lieu :

- l’acceptation de chaque ADR proposé ou de chaque remplacement : accepter, ou sortir du plan les changes qui en dépendent ;
- les entrées à ajouter dans `.env` et les autres préalables de l’utilisateur, avec leur nom, leur rôle, le chemin du fichier et la commande exacte. L’utilisateur les fait avant de répondre : « c’est fait », ou sortir du plan les changes concernés ;
- chaque arbitrage relevé à l’étape 3.

La dernière question demande l’accord sur le plan. Elle nomme chaque action couverte et la branche visée :

> Approuves-tu ce plan ? L’accord couvre, sans autre demande : développer les changes en commits locaux, corriger dans le même sprint les défauts constatés et la documentation devenue fausse, archiver les changes, puis pour chaque sprint pousser une fois, ouvrir une seule pull request, y activer l’auto-correction (Auto-fix) et la fusion automatique (auto-merge) dans `<branche>` une fois la CI verte, corriger la CI, mettre à jour `<branche>` en local après chaque fusion, supprimer les branches locales et distantes et les worktrees créés par FURY, archiver les sessions liées terminées, et retirer du dossier principal les copies identiques à la version fusionnée. Ni tag, ni release, ni suppression Docker.

Si l’utilisateur écarte les corrections hors plan, mettre `follow_ups` à false.

Si un arbitrage reste ouvert ou si l’accord est refusé, laisser `approved` à false et s’arrêter là.

## 6. Solder les préalables, puis enchaîner

L’utilisateur est encore devant l’écran : tout ce qui demande son intervention se fait maintenant.

1. Enregistrer les réponses non sensibles et la portée de l’accord dans `decisions`.
2. Appliquer chaque ADR accepté selon les règles du dépôt : statut, index, décision remplacée, en citant la réponse de l’utilisateur. Les confirmations que les hooks demandent pour ces fichiers arrivent à ce moment.
3. Vérifier l’effet de chaque préalable qu’un contrôle permet de vérifier. Sortir du plan un change dont le préalable n’est pas fait, avec ceux qui en dépendent.
4. Passer `approved` à true, puis relancer `plan`. Committer sur `fury/<campagne>` le manifeste et les changes préparés : ce commit local est leur sauvegarde et sert de référence au ménage. Committer à part chaque ADR appliqué, avec les fichiers qui l’accompagnent : le pilote reporte ce commit sur la branche du sprint qui en dépend. Ne pas pousser cette branche.

Lire ensuite `${CLAUDE_PLUGIN_ROOT}/skills/pilot/SKILL.md` et l’exécuter dans la même session, sur ce manifeste. Dans ses commandes, la racine du plugin est `${CLAUDE_PLUGIN_ROOT}`. Ne pas demander s’il faut commencer, ni renvoyer l’utilisateur vers `/fury:pilot` : son accord est le départ.
