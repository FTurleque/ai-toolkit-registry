---
name: pilot
description: Réaliser une campagne FURY approuvée de bout en bout, du développement à la fusion, ou reprendre une campagne interrompue.
disable-model-invocation: true
---

# Piloter une campagne

Agir dans la session principale, qui reste dans le dossier principal du dépôt : Windows ne supprime pas un worktree où une session travaille. Lancer dans un sous-shell toute commande qui vise un worktree : `(cd <worktree> && git push -u origin <branche>)`.

Écrire les commandes sous la forme que les règles et les hooks du dépôt reconnaissent, pour que leurs autorisations et leurs interdictions s’appliquent :

- pas de `git -C <dossier>` : une règle `git push *` ne reconnaît pas cette forme, ni pour autoriser ni pour interdire ;
- `git push` et `gh pr create` dans deux commandes séparées : un hook peut lire `--base main` comme un push vers `main` ;
- `git worktree remove <worktree>` pour supprimer un worktree, sans `rm -rf` ni `--force`. Retirer d’abord les jonctions et liens symboliques qui mènent hors du worktree, par exemple un `node_modules` partagé : sous Windows, Git supprime ce qu’ils contiennent. Si Git refuse à cause de fichiers modifiés ou non suivis, les examiner et ne rien forcer ;
- les scripts et commandes du projet plutôt que du code en ligne de commande (`node -e`, `python -c`) ;
- les fichiers temporaires dans le dossier temporaire de la session, jamais à côté du dépôt.

Une commande refusée par une règle, un hook ou le mode auto n’est pas à réécrire pour passer : suspendre le change concerné et le signaler. Un message « no verdict » n’est pas un refus : relancer la même commande une fois, seule dans son message.

| Dossier, sous `<dépôt principal>/.claude/worktrees/` | Contenu |
|---|---|
| `fury-<campagne>` | Worktree de campagne, sur la branche locale `fury/<campagne>` : le manifeste, les changes préparés et les ADR acceptés à la préparation. Le moteur s’y lance. Il n’est jamais poussé |
| `fury-<campagne>-s<rang>` | Un par sprint ouvert, sur la branche du sprint. `<rang>` est sa position dans le manifeste, à partir de 1 |
| `fury-<campagne>-c-<change>` | Un par change d’une vague de plusieurs changes |

Trouver le worktree de campagne avec `git worktree list`. S’il manque, le recréer sous le dépôt principal sur la branche `fury/<campagne>`, sinon depuis `origin/<branche par défaut>` en y copiant le manifeste et les changes encore présents dans les worktrees de sprint. Sans argument, prendre dans son dossier `docs/project/sprints/campaigns/` le manifeste approuvé dont la campagne n’est pas terminée. Lire le README de FURY et le manifeste, puis exécuter dans le worktree de campagne :

```sh
python "${CLAUDE_PLUGIN_ROOT}/fury.py" resume <manifeste>
```

Si le moteur ne trouve pas un change dont le worktree de sprint existe, l’ouverture de ce sprint a été interrompue : y reprendre la copie depuis le worktree de campagne.

Ne jamais interpoler dans une commande un argument non vérifié. Le résultat dit quoi faire :

| Champ | Suite |
|---|---|
| `sprints` | Sprints ouverts, avec le dossier que le moteur lit pour chacun |
| `ready` non vide | Réaliser ces changes (étape 1), sauf ceux qu’un agent réalise déjà |
| `to_deliver` non vide | Livrer ces sprints, un à la fois (étape 3) |
| `left_out` | Changes écartés de la campagne, avec ceux qui en dépendent |
| `ready` vide, `to_deliver` vide ou réduit à des sprints arrêtés | Terminer (étape 4) |

Plusieurs sprints se développent en même temps. Pendant la CI de l’un, réaliser les changes prêts des autres. À chaque réveil, relever la pull request ouverte de la campagne, puis relancer `resume`. Après un résumé de la conversation, relire ce skill et relancer `resume` avant toute action.

Si la branche d’un sprint est déjà extraite dans le worktree de campagne, y terminer ce sprint.

## Aucune question

L’accord sur le plan couvre le développement, les commits, le push, la pull request, ses deux réglages, la fusion, l’archivage et le ménage. Ne pas demander « veux-tu que je développe », « que je commite », « que j’ouvre la pull request », « que j’active la fusion automatique » ou « que j’archive » : le faire. Ne pas terminer un tour sur une étape que le pilote peut exécuter.

Quand une compétence appelée prévoit une question, prendre sa réponse dans le manifeste, sinon l’option recommandée si elle est réversible. Un doute, un accès manquant, une action hors de l’accord ou un écart avec un ADR accepté suspend le change concerné : ni question en cours de campagne, ni ADR accepté par le pilote. L’écarter avec `resume --suspend <change>` : le moteur l’inscrit au journal, propose les changes qui n’en dépendent pas et livre son sprint sans lui. Cette mise à l’écart vaut pour toute la campagne. Grouper les blocages dans le compte rendu.

Ne proposer ni session ni carte de tâche : après une attente, l’application n’en démarre aucune sans l’utilisateur. Ne pas proposer d’archiver la session du pilote.

L’utilisateur veut l’auto-correction et la fusion automatique sur toute pull request ouverte dans la session du pilote, campagne terminée ou non : les activer dès l’ouverture, sans demander.

`delivery` à `local`, ou absent, limite l’accord au suivi local : réaliser et committer les changes sur une seule branche, dans le worktree de campagne, un sprint après l’autre, sans push, pull request ni archivage. Pour livrer une telle campagne, il faut une nouvelle préparation.

Dans un manifeste existant, ne rien modifier : le moteur refuse un plan qui a changé.

Rester hors de l’accord dans tous les cas : tag, release, publication, suppression Docker, réglage du dépôt absent de `decisions`, contournement d’un contrôle.

## Économiser la CI

Chaque push sur une pull request relance la CI. La campagne en dépense le moins possible :

- **commits locaux** jusqu’à ce que le sprint soit complet, archivé et vérifié sur le poste avec les contrôles que la CI lance ;
- **un push et une pull request par sprint**, jamais en brouillon. Pas de seconde pull request pour un même sprint, quel qu’en soit le motif : preuve disponible après la fusion, correction hors plan, change bloqué puis débloqué ;
- **une seule pull request de la campagne ouverte à la fois**. Le sprint suivant reçoit la branche par défaut à jour avant son push ;
- **une correction de CI groupée** : au premier échec signalé, attendre la fin de tous les contrôles, lire tous ceux qui ont échoué et tous les commentaires de revue en attente, tout corriger, rejouer en local, puis pousser une fois ;
- **un job instable** se relance seul (`gh run rerun <id> --failed`), sans commit ni push ;
- **pas de mise à jour de branche** tant que GitHub ne l’exige pas pour fusionner.

## 1. Réaliser la vague prête

1. **Ouvrir le sprint.** Au premier change d’un sprint, lancer `git fetch`, puis créer le worktree `fury-<campagne>-s<rang>` avec une branche nommée selon les conventions du dépôt, depuis `origin/<branche par défaut>`. Y copier depuis le worktree de campagne le manifeste et les seuls changes de ce sprint, relancer `resume` pour écrire son tableau, puis en faire le premier commit. Reporter avec `git cherry-pick` les commits d’ADR de `fury/<campagne>` dont ces changes dépendent. Si `decisions` l’autorise, copier sans l’ouvrir le fichier d’environnement du dossier principal à la même place dans le worktree. Si la documentation du dépôt tient un index de `docs/project/`, y ajouter `sprints/`.
2. **Un agent par change.** Lancer un agent `fury:developer` par change prêt, sans dépasser `parallel` agents au total, tous sprints confondus. Lui donner le chemin absolu de son worktree, la branche, l’identifiant du change, les décisions utiles, les ADR applicables, les contrôles attendus et les actions que les hooks du dépôt soumettent à confirmation. Pour une vague de plusieurs changes d’un même sprint, créer pour chacun un worktree `fury-<campagne>-c-<change>` et une branche `fury/<campagne>-<change>` depuis la branche du sprint. Un change seul se réalise dans le worktree du sprint. Y copier le dossier du change si le dépôt ne le versionne pas.
3. **Attendre les résultats** sans refaire le travail des agents, et sans lancer sur un worktree un contrôle pendant qu’un agent y écrit.

## 2. Intégrer chaque change

1. Lire le diff rendu. Refuser les fichiers hors du périmètre du change.
2. Si le change a son propre worktree, reporter son commit sur la branche du sprint avec `git cherry-pick` et résoudre les conflits. Rejouer les contrôles du projet sur le résultat intégré.
3. Vérifier avec openspec-verify-change, adr-check et code-supervisor selon les conventions locales. Déléguer si utile la lecture des risques au reviewer FURY. Trier les points relevés sans attendre de consigne : corriger avant le push les défauts réels du code touché, noter les fausses alertes avec leur raison. Renvoyer les défauts à l’agent, trois fois au plus, puis suspendre le change.
4. **Corrections hors plan.** Avec `follow_ups` à true, corriger sur la branche du sprint, avant son push, ce que le travail a fait apparaître dans ce dépôt : un défaut constaté, avec sa preuve, ou un document devenu inexact, qu’un agent peut corriger et prouver seul. Passer par un change OpenSpec quand le dépôt l’exige pour ce type de modification, et l’archiver avec les autres. Garder pour le compte rendu ce qui demande un choix de l’utilisateur, un nouvel ADR, une évolution de comportement non spécifiée, une action hors de l’accord ou une donnée disponible après la fusion, et ce qu’une autre session réalise déjà.
5. Ne jamais cocher une tâche pour satisfaire le moteur : chaque case cochée a sa preuve. Une tâche que seule la CI de la pull request ou la fusion peut prouver n’est pas une case : la retirer de `tasks.md`, et l’ajouter aux vérifications d’après fusion : celles de `decisions` et celles-ci figurent dans la description de la pull request, sous « À vérifier ».
6. Déclarer l’intégration, puis committer le tableau de suivi :

```sh
python "${CLAUDE_PLUGIN_ROOT}/fury.py" accept <manifeste> <change>
```

7. Supprimer le worktree et la branche propres au change, s’il en a. Le report par cherry-pick impose `git branch -D` : vérifier d’abord que le commit est sur la branche du sprint. Relancer `resume` et continuer.

## 3. Livrer les sprints, un à la fois

Prendre les sprints de `to_deliver` dans l’ordre du manifeste. Commencer la livraison d’un sprint quand aucune pull request de la campagne n’est ouverte, hors sprint arrêté. Pendant sa CI, poursuivre le développement local des autres sprints.

1. **Solder le sprint sur le poste.**
   - *Reprise* : si une pull request de ce sprint existe déjà (`gh pr list --head <branche> --state all`), ne rien pousser. Ouverte, reprendre au point 3. Fusionnée, passer au point 5.
   - *Change écarté* : garder son travail sur une branche locale `fury/<campagne>-<change>`, créée sur le commit qui le contient si elle n’existe pas : après une fusion squash, c’est le seul exemplaire. Annuler ensuite avec `git revert` ses commits présents sur la branche du sprint, pour ne livrer que ce qui est vérifié. Son dossier OpenSpec reste actif, pour une prochaine campagne. Le nommer dans la description de la pull request. Un sprint sans aucun change intégré ne se pousse pas : appeler `deliver`, puis supprimer son worktree et sa branche.
   - *Archiver* chaque change intégré avec openspec-archive-change, spécifications synchronisées, sinon `openspec archive <change> --yes`. Valider les spécifications. Vérifier qu’aucun change intégré ne reste actif.
   - *Laisser passer les pull requests des autres sessions qui vont fusionner seules* : celles où la fusion automatique est active (`gh pr list --state open --json number,autoMergeRequest,headRefName`). Lancer en arrière-plan `gh pr checks <n> --watch` sur chacune et reprendre à la fin : fusionnée, continuer ; en échec, ne pas l’attendre. Ne pas attendre une pull request sans fusion automatique.
   - *Mettre la branche à jour* : `git fetch`, fusionner `origin/<branche par défaut>` dans la branche du sprint, sans rebase, résoudre les conflits, puis rejouer sur le poste les contrôles que la CI lance. Committer.
2. **Pousser une fois et ouvrir la pull request du sprint.** Reprendre dans sa description, sous « À vérifier », les vérifications d’après fusion. Suivre pr-autopilot pour la préparation, l’ouverture, le diagnostic d’un échec de CI et le ménage. Ne pas suivre sa demande de réglages, son push à chaque échec, ses pull requests en brouillon, ni terminer le tour sur une phrase de relance : ce skill les remplace.
3. **Activer l’auto-correction et la fusion automatique**, toujours, dès l’ouverture et avant toute attente :
   - *auto-correction*, dans l’application de bureau : rattacher la pull request (`get_status`, sinon `bind_pr`), puis appeler `set_monitor` avec `auto_fix` et `address_comments` à vrai, même si l’état les annonce déjà actifs. Laisser `auto_archive_on_close` à faux : la session du pilote ne s’archive pas. Ailleurs, le point 4 en tient lieu ;
   - *fusion automatique* : vérifier d’abord que la branche par défaut exige des contrôles (`gh api repos/<propriétaire>/<dépôt>/rules/branches/<branche>` ou la protection de branche), car sans exigence GitHub fusionnerait aussitôt. Puis `set_auto_merge` avec `enabled` à vrai, l’adresse de la pull request et `merge_method` égal à la méthode du dépôt, `merge`, `squash` ou `rebase`. Sinon, `gh pr merge <n> --auto --<méthode> --match-head-commit <sha>` sur le dernier commit poussé ;
   - relire l’état de la pull request (`get_status`) : `auto_fix` et `auto_merge` y sont à vrai. Sinon, rappeler le réglage manquant.

   Si le dépôt ne permet pas la fusion automatique ou n’exige aucun contrôle, fusionner au point 4. Si les permissions de Claude Code la refusent, ne pas fusionner par un autre moyen : le signaler avec la règle à autoriser.
4. **Attendre la fusion.** Une CI verte ou une fusion ne réveille pas la session. Quand les contrôles sont apparus, lancer en arrière-plan une seule commande, `gh pr checks <n> --watch`, qui rend la main quand tous les contrôles sont finis, et reprendre à sa fin. L’accord sur le plan couvre cette attente.
   - *Échec* : appliquer la correction groupée, trois fois au plus pour un même échec.
   - *Vert, fusion automatique active* : GitHub fusionne. Vérifier l’état `MERGED`.
   - *Vert, sans fusion automatique possible* : `gh pr merge <n> --<méthode> --match-head-commit <sha>` sur le dernier commit vérifié.
   - *Branche en retard et exigée à jour* : y fusionner la branche par défaut, résoudre les conflits, rejouer les contrôles touchés, pousser une fois et attendre de nouveau.
   - *Sprint arrêté* : trois corrections sans succès, revue humaine obligatoire ou pull request fermée sans fusion. Ne pas ouvrir d’autre pull request pour ce sprint et ne pas appeler `deliver`. Garder sa branche et son worktree. Livrer les autres sprints sans l’attendre, sauf ceux qui en dépendent, puis rendre le verdict « Pas terminé ».
5. **Après la fusion**, dans cet ordre :
   - `git fetch`, puis vérifier que la tête fusionnée est le dernier commit poussé ;
   - **mettre à jour la branche par défaut locale.** Dossier principal sur cette branche : suivre le point 1 de l’étape 4. Sinon, `git fetch origin <branche>:<branche>`, qui avance la branche locale sans toucher aux fichiers. Si Git refuse, le signaler dans le compte rendu ;
   - enregistrer la livraison avec la commande ci-dessous, tant que le worktree du sprint existe : le moteur y lit les tâches ;
   - supprimer la branche distante si GitHub ne l’a pas fait (`git push origin --delete <branche du sprint>`), puis le worktree et la branche locale du sprint. Après une fusion squash, `git branch -D`, une fois la fusion vérifiée ;
   - faire les vérifications inscrites sous « À vérifier » et les noter pour le compte rendu, puis reprendre à l’étape indiquée par le résultat de `deliver`.

```sh
python "${CLAUDE_PLUGIN_ROOT}/fury.py" deliver <manifeste> <sprint>
```

Un sprint se livre une seule fois. Le moteur garde hors de la campagne les changes qu’il laisse, et ceux qui en dépendent : leur sprint, s’il n’a rien d’intégré, se clôt par `deliver` sans push.

## 4. Terminer

Avec `delivery` à `local`, ne supprimer ni branche ni worktree : ils contiennent le seul exemplaire du travail. Donner leur emplacement dans le compte rendu.

1. **Dossier principal.** S’il est sur la branche par défaut, sans commit à pousser, le mettre à jour :
   - comparer à `origin/<branche par défaut>` chaque fichier modifié ou non suivi que la mise à jour écraserait, avec `git hash-object <fichier>` et `git rev-parse origin/<branche par défaut>:<fichier>` ;
   - comparer de même à `fury/<campagne>` les changes non suivis que la campagne a archivés : la mise à jour ne les écrase pas, et ils resteraient actifs en double ;
   - empreintes identiques : retirer la copie, avec `git restore` pour un fichier suivi, en la supprimant sinon ;
   - une seule empreinte différente : ne rien retirer ni mettre à jour, et le signaler ;
   - puis `git merge --ff-only origin/<branche par défaut>`.

   Sur une autre branche, ne pas toucher à ses fichiers : avancer seulement la branche par défaut locale, comme au point 5 de l’étape 3.
2. **Changes.** Vérifier sur `origin/<branche par défaut>` que chaque change livré est archivé et qu’aucun ne reste actif en double. Nommer ceux que la campagne laisse actifs : écartés ou exclus du plan.
3. **Branches et worktrees.** Committer sur `fury/<campagne>` les tableaux de suivi que le moteur a écrits dans le worktree de campagne : `git worktree remove` refuse un worktree qui contient des fichiers non suivis. Supprimer ensuite les branches et worktrees que FURY a créés, en local et sur GitHub. Vérifier d’abord que la tête de chaque branche poussée est le dernier commit de sa pull request fusionnée, et que tous les changes et tous les commits d’ADR de `fury/<campagne>`, qui n’est pas poussée, sont sur `origin/<branche par défaut>`. Sinon, garder cette branche et la nommer dans le compte rendu, comme la branche de chaque change écarté et celle d’un sprint arrêté. Copier dans le dossier principal les rapports locaux du superviseur. Garder les branches et worktrees d’une campagne non terminée. Ne pas toucher à ceux des autres sessions. Si la session travaille dans un de ces worktrees, la déplacer d’abord dans le dossier principal avec `change_directory`. Si une suppression reste impossible, donner la commande dans le compte rendu.
4. **Sessions liées.** Dans l’application de bureau, lister les sessions liées (`list_sessions` avec `linked` à vrai). Cette liste contient aussi la session qui a lancé celle du pilote et ses autres sessions : retenir seulement celles dont `startedBy` désigne la session du pilote. Archiver avec `archive_session` celles qui sont à l’arrêt, sans pull request ouverte, et dont le travail est fusionné ou sans modification à garder. Ne jamais archiver la session du pilote, celle qui l’a lancée, une session au travail ou une session qui attend une réponse.
5. **Compte rendu.** Commencer par « Terminé » ou « Pas terminé » : la pull request et le commit de fusion de chaque sprint, les corrections hors plan livrées avec lui, les changes archivés, les contrôles exécutés et non exécutés, les vérifications faites après la fusion, puis en une fois les changes écartés, les blocages et les corrections non traitées, chacun avec une recommandation.
