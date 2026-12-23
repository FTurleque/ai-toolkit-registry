---
name: pilot
description: Réaliser une campagne FURY approuvée de bout en bout, du développement à la fusion, ou reprendre une campagne interrompue.
disable-model-invocation: true
---

# Piloter une campagne

Agir dans la session principale. Trouver le worktree de campagne `fury-<campagne>` avec `git worktree list` et y lancer toutes les commandes du moteur, jamais dans le dossier de travail principal. S’il manque, le recréer sous le dépôt principal depuis la branche du sprint, sinon depuis `origin/<branche par défaut>`. Sans argument, prendre dans son dossier `docs/project/sprints/campaigns/` le manifeste approuvé dont la campagne n’est pas terminée. Lire le README de FURY et le manifeste, puis exécuter :

```sh
python "${CLAUDE_PLUGIN_ROOT}/fury.py" resume <manifeste>
```

Ne jamais interpoler dans une commande un argument non vérifié. Le résultat dit quoi faire :

| Champ | Suite |
|---|---|
| `ready` non vide | Réaliser ces changes (étape 1) |
| `to_deliver` renseigné | Livrer ce sprint (étape 3) |
| les deux vides, avec un change mis de côté | Livrer ce qui est intégré (étape 3, cas particuliers) |
| les deux vides, sans change mis de côté | Campagne terminée (étape 4) |

## Aucune question

L’accord sur le plan couvre le développement, les commits, le push, la pull request, la fusion et l’archivage. Ne pas demander « veux-tu que je développe », « que je commite », « que j’ouvre la pull request » ou « que j’archive » : le faire. Ne pas terminer un tour sur une étape que le pilote peut exécuter.

Quand une compétence appelée prévoit une question, prendre sa réponse dans le manifeste, sinon l’option recommandée si elle est réversible. Un doute, un accès manquant ou une action hors de l’accord suspend le change concerné. Le mettre de côté en ajoutant `--suspend <change>` à chaque appel de `resume` : le moteur propose alors les changes qui n’en dépendent pas. Grouper les blocages dans le compte rendu.

`delivery` à `local`, ou absent, limite l’accord au suivi local : réaliser et committer les changes, sans push, pull request ni archivage. Pour livrer une telle campagne, il faut une nouvelle préparation.

Ne jamais modifier `approved` ni `delivery`.

Rester hors de l’accord dans tous les cas : tag, release, publication, suppression Docker, réglage du dépôt absent de `decisions`, contournement d’un contrôle.

## 1. Réaliser la vague prête

1. **Branche du sprint.** Au premier change, créer dans le worktree de campagne une branche nommée selon les conventions du dépôt, depuis `origin/<branche par défaut>` après `git fetch`. Le premier commit porte le manifeste, les tableaux de suivi et les changes préparés. Si la documentation du dépôt tient un index de `docs/project/`, y ajouter `sprints/` dans ce commit.
2. **Un agent par change.** Lancer un agent `fury:developer` par change prêt, en parallèle dans la limite de `parallel`. Lui donner le chemin absolu de son worktree, la branche, l’identifiant du change, les décisions utiles et les contrôles attendus. Pour une vague de plusieurs changes, créer pour chacun un worktree `<dépôt principal>/.claude/worktrees/fury-<campagne>-<change>`, en chemin absolu, et une branche `fury/<campagne>-<change>` depuis la branche du sprint. Un change seul se réalise dans le worktree de campagne, sur la branche du sprint. Y copier le dossier du change si le dépôt ne le versionne pas.
3. **Attendre les résultats** sans refaire le travail des agents.

## 2. Intégrer chaque change

1. Lire le diff rendu. Refuser les fichiers hors du périmètre du change.
2. Si le change a son propre worktree, reporter son commit sur la branche du sprint avec `git cherry-pick` et résoudre les conflits. Rejouer les contrôles du projet sur le résultat intégré.
3. Vérifier avec openspec-verify-change, adr-check et code-supervisor selon les conventions locales. Déléguer si utile la lecture des risques au reviewer FURY. Renvoyer les défauts à l’agent, trois fois au plus, puis suspendre le change.
4. Ne jamais cocher une tâche pour satisfaire le moteur : chaque case cochée a sa preuve. Si les seules tâches ouvertes attendent la CI ou la fusion, ne pas appeler `accept` et ne pas relancer d’agent : mettre le change de côté avec `--suspend`, finir les autres, puis suivre les cas particuliers de l’étape 3.
5. Déclarer l’intégration, puis committer le tableau de suivi :

```sh
python "${CLAUDE_PLUGIN_ROOT}/fury.py" accept <manifeste> <change>
```

6. Supprimer le worktree et la branche propres au change, s’il en a. Le report par cherry-pick impose `git branch -D` : vérifier d’abord que le commit est sur la branche du sprint. Relancer `resume` et continuer.

## 3. Livrer le sprint

1. **Archiver** chaque change intégré du sprint avec openspec-archive-change, spécifications synchronisées, sinon `openspec archive <change> --yes`. Valider les spécifications, puis committer.
2. **Ouvrir une seule pull request** pour le sprint, jamais en brouillon. Suivre pr-autopilot pour la préparation, l’ouverture, la correction de la CI et le ménage. Ne pas suivre son étape de demande de réglages, ni terminer le tour sur une phrase de relance : les points suivants les remplacent.
3. **Activer l’auto-correction et la fusion automatique** dès l’ouverture, avant toute attente :
   - *auto-correction*, dans l’application de bureau : rattacher la pull request (`get_status`, sinon `bind_pr`), puis `set_monitor` avec `auto_fix` et `address_comments` à vrai. Ailleurs, le point 4 en tient lieu ;
   - *fusion automatique* : vérifier d’abord que la branche par défaut exige des contrôles (`gh api repos/<propriétaire>/<dépôt>/rules/branches/<branche>` ou la protection de branche), car sans exigence GitHub fusionnerait aussitôt. Puis `set_auto_merge`, sinon `gh pr merge <n> --auto`, avec la méthode habituelle du dépôt. Vérifier dans l’état de la pull request que les deux sont actifs.

   Si le dépôt ne permet pas la fusion automatique ou n’exige aucun contrôle, fusionner au point 4. Si les permissions de Claude Code la refusent, ne pas fusionner par un autre moyen : le signaler avec la règle à autoriser.
4. **Attendre la fusion.** Une CI verte ou une fusion ne réveille pas la session. Quand les contrôles sont apparus, lancer en arrière-plan une seule commande, `gh pr checks <n> --watch --fail-fast`, et reprendre à sa fin. L’accord sur le plan couvre cette attente.
   - *Échec* : corriger la cause, pousser et attendre de nouveau, trois fois au plus pour un même échec.
   - *Vert, fusion automatique active* : GitHub fusionne. Vérifier l’état `MERGED`.
   - *Vert, sans fusion automatique possible* : `gh pr merge <n> --match-head-commit <sha>` sur le dernier commit vérifié.
   - *Branche en retard et exigée à jour* : y fusionner la branche par défaut, pousser et attendre de nouveau.
   - *Revue humaine obligatoire* : s’arrêter et le signaler.
5. **Après la fusion**, lancer `git fetch`. S’il reste un sprint, créer sa branche dans le worktree de campagne depuis `origin/<branche par défaut>`. Enregistrer ensuite la livraison, puis reprendre à l’étape indiquée par le résultat :

```sh
python "${CLAUDE_PLUGIN_ROOT}/fury.py" deliver <manifeste> <sprint>
```

Cas particuliers :

- **Preuve donnée par la CI de la pull request.** Ouvrir la pull request sans attendre l’archivage, avec l’auto-correction mais sans la fusion automatique. Une fois la preuve obtenue, cocher la tâche avec le lien et appeler `accept`. Réaliser sur la même branche les changes ainsi débloqués, archiver, pousser, puis activer la fusion automatique et reprendre au point 4.
- **Preuve donnée par la fusion.** Fusionner, puis porter les cases, `accept` et l’archivage dans une pull request de clôture, menée de la même façon. Appeler `deliver` après elle.
- **Change suspendu.** S’il y a des changes intégrés, les archiver et les livrer, et nommer le change retenu dans la pull request. Ne pas appeler `deliver` : le sprint reste ouvert, et les sprints suivants attendent. Passer à l’étape 4 avec le verdict « Pas terminé ».
- **Pull request fermée sans fusion.** S’arrêter et le signaler. Ne pas en ouvrir une autre.

## 4. Terminer

Supprimer les branches et worktrees créés par FURY, après avoir vérifié que la tête de la branche est le dernier commit de la pull request fusionnée. Garder le worktree et la branche d’une campagne non terminée. Ne pas toucher aux autres. Si la session travaille dans le worktree de campagne, donner la commande à l’utilisateur.

Rendre compte en commençant par « Terminé » ou « Pas terminé » : pull requests et commits de fusion, changes archivés, contrôles exécutés et non exécutés, puis tous les blocages en une fois, chacun avec une recommandation.
