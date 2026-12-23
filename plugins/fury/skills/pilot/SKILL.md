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
- les scripts et commandes du projet plutôt que du code en ligne de commande (`node -e`, `python -c`).

Une commande refusée par une règle, un hook ou le mode auto n’est pas à réécrire pour passer : suspendre le change concerné et le signaler. Un message « no verdict » n’est pas un refus : relancer la même commande une fois, seule dans son message.

| Dossier, sous `<dépôt principal>/.claude/worktrees/` | Contenu |
|---|---|
| `fury-<campagne>` | Worktree de campagne, sur la branche locale `fury/<campagne>` : le manifeste et les changes préparés. Le moteur s’y lance. Il n’est jamais poussé |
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
| `to_deliver` non vide | Livrer chacun de ces sprints (étape 3) |
| `ready` et `to_deliver` vides, avec un change mis de côté | Livrer ce qui est intégré (étape 3, cas particuliers) |
| les trois vides | Traiter les suites (étape 4), puis terminer (étape 5) |

Plusieurs sprints avancent en même temps. Pendant la CI de l’un, réaliser les changes prêts des autres. À chaque réveil, relever toutes les pull requests ouvertes de la campagne, puis relancer `resume`. Après un résumé de la conversation, relire ce skill et relancer `resume` avant toute action.

Si la branche d’un sprint est déjà extraite dans le worktree de campagne, y terminer ce sprint.

## Aucune question

L’accord sur le plan couvre le développement, les commits, le push, la pull request, la fusion et l’archivage. Ne pas demander « veux-tu que je développe », « que je commite », « que j’ouvre la pull request » ou « que j’archive » : le faire. Ne pas terminer un tour sur une étape que le pilote peut exécuter.

Quand une compétence appelée prévoit une question, prendre sa réponse dans le manifeste, sinon l’option recommandée si elle est réversible. Un doute, un accès manquant ou une action hors de l’accord suspend le change concerné. Le mettre de côté en ajoutant `--suspend <change>` à chaque appel de `resume` : le moteur propose alors les changes qui n’en dépendent pas. Grouper les blocages dans le compte rendu.

Ne proposer ni session ni carte de tâche : après une attente, l’application n’en démarre aucune sans l’utilisateur. Une suite se traite à l’étape 4 ou figure dans le compte rendu.

`delivery` à `local`, ou absent, limite l’accord au suivi local : réaliser et committer les changes sur une seule branche, dans le worktree de campagne, un sprint après l’autre, sans push, pull request ni archivage. Pour livrer une telle campagne, il faut une nouvelle préparation.

Dans un manifeste existant, ne jamais modifier `approved`, `delivery` ni `follow_ups`.

Rester hors de l’accord dans tous les cas : tag, release, publication, suppression Docker, réglage du dépôt absent de `decisions`, contournement d’un contrôle.

## 1. Réaliser la vague prête

1. **Ouvrir le sprint.** Au premier change d’un sprint, lancer `git fetch`, puis créer le worktree `fury-<campagne>-s<rang>` avec une branche nommée selon les conventions du dépôt, depuis `origin/<branche par défaut>`. Y copier depuis le worktree de campagne le manifeste et les seuls changes de ce sprint, relancer `resume` pour écrire son tableau, puis en faire le premier commit. Si la documentation du dépôt tient un index de `docs/project/`, y ajouter `sprints/`.
2. **Un agent par change.** Lancer un agent `fury:developer` par change prêt, sans dépasser `parallel` agents au total, tous sprints confondus. Lui donner le chemin absolu de son worktree, la branche, l’identifiant du change, les décisions utiles, les contrôles attendus et les actions que les hooks du dépôt soumettent à confirmation. Pour une vague de plusieurs changes d’un même sprint, créer pour chacun un worktree `fury-<campagne>-c-<change>` et une branche `fury/<campagne>-<change>` depuis la branche du sprint. Un change seul se réalise dans le worktree du sprint. Y copier le dossier du change si le dépôt ne le versionne pas.
3. **Attendre les résultats** sans refaire le travail des agents.

## 2. Intégrer chaque change

1. Lire le diff rendu. Refuser les fichiers hors du périmètre du change.
2. Si le change a son propre worktree, reporter son commit sur la branche du sprint avec `git cherry-pick` et résoudre les conflits. Rejouer les contrôles du projet sur le résultat intégré.
3. Vérifier avec openspec-verify-change, adr-check et code-supervisor selon les conventions locales. Déléguer si utile la lecture des risques au reviewer FURY. Trier les points relevés sans attendre de consigne : corriger avant la pull request les défauts réels du code touché, noter les fausses alertes avec leur raison. Renvoyer les défauts à l’agent, trois fois au plus, puis suspendre le change.
4. Ne jamais cocher une tâche pour satisfaire le moteur : chaque case cochée a sa preuve. Si les seules tâches ouvertes attendent la CI ou la fusion, ne pas appeler `accept` et ne pas relancer d’agent : mettre le change de côté avec `--suspend`, finir les autres, puis suivre les cas particuliers de l’étape 3.
5. Déclarer l’intégration, puis committer le tableau de suivi :

```sh
python "${CLAUDE_PLUGIN_ROOT}/fury.py" accept <manifeste> <change>
```

6. Supprimer le worktree et la branche propres au change, s’il en a. Le report par cherry-pick impose `git branch -D` : vérifier d’abord que le commit est sur la branche du sprint. Relancer `resume` et continuer.

## 3. Livrer chaque sprint soldé

1. **Archiver** chaque change intégré du sprint avec openspec-archive-change, spécifications synchronisées, sinon `openspec archive <change> --yes`. Valider les spécifications, puis committer.
2. **Ouvrir une seule pull request** pour le sprint, jamais en brouillon. Suivre pr-autopilot pour la préparation, l’ouverture, la correction de la CI et le ménage. Ne pas suivre son étape de demande de réglages, ni terminer le tour sur une phrase de relance : les points suivants les remplacent.
3. **Activer l’auto-correction et la fusion automatique** dès l’ouverture, avant toute attente :
   - *auto-correction*, dans l’application de bureau : rattacher la pull request (`get_status`, sinon `bind_pr`), puis `set_monitor` avec `auto_fix` et `address_comments` à vrai. Ailleurs, le point 4 en tient lieu ;
   - *fusion automatique* : vérifier d’abord que la branche par défaut exige des contrôles (`gh api repos/<propriétaire>/<dépôt>/rules/branches/<branche>` ou la protection de branche), car sans exigence GitHub fusionnerait aussitôt. Puis `set_auto_merge`, sinon `gh pr merge <n> --auto <méthode> --match-head-commit <sha>` sur le dernier commit poussé, où `<méthode>` est celle du dépôt : `--merge`, `--squash` ou `--rebase`. Vérifier dans l’état de la pull request que les deux sont actifs.

   Si le dépôt ne permet pas la fusion automatique ou n’exige aucun contrôle, fusionner au point 4. Si les permissions de Claude Code la refusent, ne pas fusionner par un autre moyen : le signaler avec la règle à autoriser.
4. **Attendre la fusion.** Une CI verte ou une fusion ne réveille pas la session. Quand les contrôles sont apparus, lancer en arrière-plan une seule commande, `gh pr checks <n> --watch --fail-fast`, et reprendre à sa fin. L’accord sur le plan couvre cette attente.
   - *Échec* : corriger la cause, pousser et attendre de nouveau, trois fois au plus pour un même échec.
   - *Vert, fusion automatique active* : GitHub fusionne. Vérifier l’état `MERGED`.
   - *Vert, sans fusion automatique possible* : `gh pr merge <n> <méthode> --match-head-commit <sha>` sur le dernier commit vérifié.
   - *Branche en retard et exigée à jour* : y fusionner la branche par défaut, résoudre les conflits, rejouer les contrôles touchés, pousser et attendre de nouveau. Avec plusieurs pull requests ouvertes, n’en mettre à jour qu’une à la fois, celle dont la CI est verte d’abord : chaque fusion remet les autres en retard.
   - *Revue humaine obligatoire* : s’arrêter et le signaler.
5. **Après la fusion**, lancer `git fetch` et vérifier que la tête fusionnée est le dernier commit poussé. Enregistrer la livraison, supprimer le worktree et la branche du sprint, puis reprendre à l’étape indiquée par le résultat :

```sh
python "${CLAUDE_PLUGIN_ROOT}/fury.py" deliver <manifeste> <sprint>
```

Cas particuliers :

- **Preuve donnée par la CI de la pull request.** Ouvrir la pull request sans attendre l’archivage, avec l’auto-correction mais sans la fusion automatique. Une fois la preuve obtenue, cocher la tâche avec le lien et appeler `accept`. Réaliser sur la même branche les changes ainsi débloqués, archiver, pousser, puis activer la fusion automatique et reprendre au point 4.
- **Preuve donnée par la fusion.** Fusionner, puis porter les cases, `accept` et l’archivage dans une pull request de clôture, menée de la même façon. Appeler `deliver` après elle.
- **Change suspendu.** Annuler d’abord avec `git revert` ses commits présents sur la branche du sprint, pour ne livrer que ce qui est vérifié ; son travail reste dans l’historique. S’il y a des changes intégrés, les archiver et les livrer, et nommer le change retenu dans la pull request. Ne pas appeler `deliver` et garder le worktree du sprint, que le moteur lit encore : le sprint reste ouvert, et seuls attendent les sprints qui partagent un verrou ou une dépendance avec lui. Continuer les autres, puis passer à l’étape 5 avec le verdict « Pas terminé ».
- **Pull request fermée sans fusion.** Arrêter ce sprint et le signaler. Ne pas en ouvrir une autre.

## 4. Traiter les suites

Une suite est un travail que la campagne a fait apparaître hors de son périmètre. Sans suite à traiter, ou si `follow_ups` n’est pas à true ou `delivery` à `merge`, passer à l’étape 5.

Retenir seulement un défaut constaté, avec sa preuve, ou un document devenu inexact, dans ce dépôt, qu’un agent peut corriger et prouver seul. Écarter et garder pour le compte rendu ce qui demande un choix de l’utilisateur, un nouvel ADR, une évolution de comportement non spécifiée ou une action hors de l’accord. Écarter aussi ce qu’une autre session réalise déjà.

1. Mettre à jour le worktree de campagne : committer sur `fury/<campagne>` ce qu’il contient, puis y créer la branche locale `fury/<campagne>-suites` depuis `origin/<branche par défaut>`.
2. Écrire un change OpenSpec valide par suite, en regroupant les corrections de documentation.
3. Écrire à côté du manifeste d’origine `<campagne>-suites.json`, avec un seul sprint :

```json
{
  "campaign": "<campagne>-suites",
  "follow_up_of": "<campagne>",
  "approved": true,
  "delivery": "merge",
  "parallel": 3,
  "sprints": [{"id": "<campagne>-SUITES", "changes": []}]
}
```

   `approved` reprend ici l’accord d’origine : le moteur le vérifie dans le manifeste d’origine et refuse un second tour. Ne jamais l’écrire ailleurs. Remplir `changes` et `decisions`, qui cite la preuve de chaque suite.
4. Exécuter `plan`, puis reprendre à l’étape 1 sur ce manifeste. Une suite apparue pendant ce tour va au compte rendu.

## 5. Terminer

Avec `delivery` à `local`, ne supprimer ni branche ni worktree : ils contiennent le seul exemplaire du travail. Donner leur emplacement dans le compte rendu.

1. **Dossier principal.** S’il est sur la branche par défaut, sans commit à pousser, le mettre à jour :
   - comparer à `origin/<branche par défaut>` chaque fichier modifié ou non suivi que la mise à jour écraserait, avec `git hash-object <fichier>` et `git rev-parse origin/<branche par défaut>:<fichier>` ;
   - comparer de même à `fury/<campagne>` les changes non suivis que la campagne a archivés : la mise à jour ne les écrase pas, et ils resteraient actifs en double ;
   - empreintes identiques : retirer la copie, avec `git restore` pour un fichier suivi, en la supprimant sinon ;
   - une seule empreinte différente : ne rien retirer ni mettre à jour, et le signaler ;
   - puis `git merge --ff-only origin/<branche par défaut>`.

   Sur une autre branche, ne rien changer et le signaler.
2. **Branches et worktrees.** Supprimer ceux que FURY a créés. Vérifier d’abord que la tête de chaque branche poussée est le dernier commit de sa pull request fusionnée, et que tous les changes de `fury/<campagne>`, qui n’est pas poussée, sont livrés. Copier dans le dossier principal les rapports locaux du superviseur. Garder les branches et worktrees d’une campagne non terminée. Ne pas toucher aux autres. Si la session travaille dans un de ces worktrees, la déplacer d’abord dans le dossier principal avec `change_directory`. Si la suppression reste impossible, le signaler.
3. **Compte rendu.** Commencer par « Terminé » ou « Pas terminé » : pull requests et commits de fusion par sprint, suites traitées, changes archivés, contrôles exécutés et non exécutés, puis en une fois les blocages et les suites écartées, chacun avec une recommandation.
