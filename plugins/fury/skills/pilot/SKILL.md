---
name: pilot
description: Réaliser une campagne FURY approuvée de bout en bout, du développement à la fusion de son unique pull request, ou reprendre une campagne interrompue.
disable-model-invocation: true
---

# Piloter une campagne

Une campagne tient sur **une branche locale**, reçoit **un commit par change**, et finit par **un push et une pull request**. Rien n’est poussé avant que tous les changes soient intégrés, archivés et vérifiés sur le poste.

Agir dans la session principale, qui reste dans le dossier principal du dépôt : Windows ne supprime pas un worktree où une session travaille. Lancer dans un sous-shell toute commande qui vise un worktree : `(cd <worktree> && git push -u origin <branche>)`.

Écrire les commandes sous la forme que les règles et les hooks du dépôt reconnaissent, pour que leurs autorisations et leurs interdictions s’appliquent :

- pas de `git -C <dossier>` : une règle `git push *` ne reconnaît pas cette forme, ni pour autoriser ni pour interdire ;
- `git push` et `gh pr create` dans deux commandes séparées : un hook peut lire `--base main` comme un push vers `main` ;
- `git worktree remove <worktree>` pour supprimer un worktree, sans `rm -rf` ni `--force`. Retirer d’abord les jonctions et liens symboliques qui mènent hors du worktree, par exemple un `node_modules` partagé : sous Windows, Git supprime ce qu’ils contiennent. Si Git refuse à cause de fichiers modifiés ou non suivis, les examiner et ne rien forcer ;
- pour lire, la commande que la fiche `docs/project/fury.md` indique quand une règle de confirmation vise aussi la lecture. Pour lister les étiquettes, `git for-each-ref refs/tags` et jamais `git tag` : la règle `Bash(git tag*)` est fréquente et arrête la campagne sur une simple lecture ;
- les scripts et commandes du projet plutôt que du code en ligne de commande (`node -e`, `python -c`) ;
- les fichiers temporaires dans le dossier temporaire de la session, jamais à côté du dépôt.

Une commande refusée par une règle, un hook ou le mode auto n’est pas à réécrire pour passer : suspendre le change concerné et le signaler. Un message « no verdict » n’est pas un refus : relancer la commande une fois, seule dans son message, sous la forme exacte que l’erreur cite, sinon telle quelle. S’il revient, lancer ensuite une seule commande par message : un hook qui réécrit une commande fait rejeter toutes celles du même message.

| Dossier, sous `<dépôt principal>/.claude/worktrees/` | Contenu |
|---|---|
| `fury-<campagne>` | Worktree de campagne, sur la branche de campagne : le manifeste, les changes préparés, les ADR acceptés, puis un commit par change intégré. Le moteur s’y lance. C’est la seule branche poussée, une fois, à la fin |
| `fury-<campagne>-c<rang>` | Un par change confié à un agent, nommé par le champ `worktrees` du moteur, sur la branche locale `fury/<campagne>-<change>`. Jamais poussé |

Trouver le worktree de campagne et sa branche avec `git worktree list`. S’il manque, le recréer sous le dépôt principal sur la branche nommée dans `decisions`, `fury/<campagne>` par défaut. Sans argument, prendre dans son dossier `docs/project/sprints/campaigns/` le manifeste approuvé dont la campagne n’est pas livrée, ou dont le worktree existe encore : son ménage reste à finir. Lire le README de FURY, le manifeste et, si elle existe, la fiche `docs/project/fury.md` du worktree de campagne, puis exécuter dans le worktree de campagne :

```sh
python "${CLAUDE_PLUGIN_ROOT}/fury.py" resume <manifeste>
```

Ne jamais interpoler dans une commande un argument non vérifié. Le résultat dit quoi faire :

| Champ | Suite |
|---|---|
| `ready` non vide | Réaliser ces changes (étape 1), sauf ceux qu’un agent réalise ou relit déjà |
| `worktrees` | Nom du worktree de chaque change prêt |
| `left_out` | Changes écartés de la campagne, avec ceux qui en dépendent |
| `reviewers` | Relecteurs enregistrés de chaque change intégré |
| `to_deliver` à true | Tous les changes sont intégrés ou écartés : finir les corrections hors plan, la fiche et la revue d’ensemble, puis livrer (étape 3) |
| `delivered` à true | La pull request est fusionnée : terminer (étape 4) |
| `ready` vide et `delivery` à `local` | Tout est intégré ou écarté : terminer (étape 4) |

À chaque réveil, et après un résumé de la conversation, relire ce skill et relancer `resume` avant toute action. Si le worktree de campagne contient des modifications non commitées au-delà des tableaux de suivi, un travail a été interrompu : le terminer d’abord. Si aucun change n’a encore été intégré ni confié à un agent, c’est la préparation : committer le manifeste, la fiche et les changes préparés, puis finir les ADR (« ADR » plus bas). Sinon, `git diff` dit s’il s’agit de l’intégration d’un change (étape 2), d’une correction hors plan ou de la fiche.

## Aucune question

L’accord sur le plan couvre le développement, les commits, l’archivage, le push, la pull request, ses deux réglages, la fusion et le ménage. Le pilote ne pose aucune question à l’utilisateur, sous aucune forme, avant le compte rendu : une question sans personne devant l’écran arrête la campagne pendant des heures. Ne pas demander « veux-tu que je développe », « que je commite », « que j’ouvre la pull request », « que j’active la fusion automatique » ou « que j’archive » : le faire. Ne pas terminer un tour sur une étape que le pilote peut exécuter.

Quand une compétence appelée prévoit une question, prendre sa réponse dans le manifeste, sinon l’option recommandée si elle est réversible. Une mesure qui contredit une hypothèse du plan se traite avec la règle écrite pour elle dans `decisions`. Un doute, un accès manquant, une action hors de l’accord ou un écart avec un ADR accepté suspend le change concerné : ni question en cours de campagne, ni ADR accepté par le pilote. L’écarter avec `resume --suspend <change>` : le moteur l’inscrit au journal et propose les changes qui n’en dépendent pas. Cette mise à l’écart vaut pour toute la campagne. Puis, dans cet ordre :

1. si son travail était déjà reporté dans le worktree de campagne sans être committé, vérifier avec `git diff` que la branche du change le contient, puis restaurer les seuls fichiers reportés ;
2. committer sur la branche du change ce que l’agent a laissé non commité, en le disant inachevé, puis supprimer le worktree du change. Garder cette branche : elle contient le seul exemplaire du travail. Retirer aussi les ressources Docker du change (« Docker » plus bas) ;
3. committer sur la branche de campagne les tableaux que le moteur vient de modifier.

Son dossier OpenSpec reste actif pour une prochaine campagne. Grouper les blocages dans le compte rendu.

Ne proposer ni session ni carte de tâche : après une attente, l’application n’en démarre aucune sans l’utilisateur. Ne pas proposer d’archiver la session du pilote.

**Reprise après une limite d’usage.** Une limite d’usage arrête la session sans rien pour la relancer. Au début, si l’outil CronCreate existe et qu’aucune tâche de reprise n’existe (`CronList`), créer une tâche récurrente, `23 * * * *`, avec la consigne : « Reprise FURY de `<manifeste>` : si un agent ou une commande en arrière-plan tourne, terminer le tour sans rien faire ; sinon relire `${CLAUDE_PLUGIN_ROOT}/skills/pilot/SKILL.md` et relancer `resume`. Si la campagne est livrée et nettoyée, supprimer cette tâche avec CronDelete. » La supprimer au compte rendu. Elle disparaît avec la session.

**Dire ce qui est en cours.** Avant de terminer un tour sur une attente, écrire en une ou deux lignes ce qui tourne, depuis quand, la durée habituelle si elle est connue, ce qui réveillera la session, et l’avancement (changes intégrés sur le total). L’utilisateur n’a pas à deviner s’il doit relancer. Vérifier d’abord qu’un agent ou une commande en arrière-plan est bien en cours : sinon, rien ne réveillera la session, et il faut poursuivre.

**Réponses aux questions du compte rendu.** Une réponse de l’utilisateur vaut accord pour l’appliquer et la livrer : ne pas lui demander ensuite s’il faut committer, pousser ou ouvrir la pull request. Attendre toutes les réponses et les appliquer ensemble :

- *campagne fusionnée* : une seule branche créée depuis la branche par défaut à jour, dans un worktree `fury-<campagne>-reponses`, livrée comme à l’étape 3, sans appeler `deliver`, puis nettoyée ;
- *pull request de la campagne encore ouverte* : sur la branche de campagne, en un push, sans autre pull request ;
- *`delivery` à `local`* : en commits sur la branche de campagne, sans push.

Une réponse qui ne change aucun fichier ne donne pas de pull request. Le développement d’un change écarté ou d’une nouvelle fonctionnalité passe par une nouvelle préparation.

**Correction ou mise à jour demandée après la campagne dans la même session.** Appliquer le même déroulement : commits locaux sur une branche, contrôles sur le poste, puis un push et une seule pull request, avec ses deux réglages, sans demander. Un tag, une release et ce que les règles du dépôt réservent à l’utilisateur restent hors de ce cas.

`delivery` à `local`, ou absent, limite l’accord au suivi local : réaliser et committer les changes sur la branche de campagne et retirer les ressources Docker créées, sans archivage, push ni pull request. Pour livrer une telle campagne, il faut une nouvelle préparation.

Dans un manifeste existant, ne rien modifier : le moteur refuse un plan qui a changé.

**ADR.** `authorized_files` liste les seuls ADR que l’accord permet de modifier, avec l’effet décrit dans `decisions`. Avant de confier le premier change, vérifier sur la branche de campagne que chaque ADR accepté par l’utilisateur y est appliqué : la préparation a pu s’interrompre juste après l’accord. Appliquer d’abord ceux qui manquent, un commit par ADR, en citant la réponse inscrite dans `decisions`. Un ADR absent de la liste ne se modifie pas : suspendre le change qui le demande. Si le manifeste n’a pas ce champ, il vient de FURY 0.6.0 : suivre `decisions` pour savoir quels ADR modifier, et ne suspendre aucun change pour cette seule absence.

Rester hors de l’accord d’une campagne dans tous les cas : tag, release, publication, qui passent par `/fury:release`, réglage du dépôt absent de `decisions`, suppression d’une ressource Docker que la campagne n’a pas créée, contournement d’un contrôle.

**Docker.** Ce que la campagne crée, elle le retire dès que son utilisateur a fini, même après un échec, et rien d’autre : d’autres sessions et d’autres projets partagent le même moteur.

- *Accord* : ne retirer que ce que `decisions` autorise. Un accord donné avant FURY 0.7.1 exclut les suppressions Docker, parfois avec des exceptions : retirer alors les seules exceptions nommées, et donner le reste dans le compte rendu.
- *Préfixe* : `fury-<dépôt>-<campagne>-c<rang>` pour un change, `fury-<dépôt>-<campagne>-pilote` pour le pilote. Tout en minuscules, avec `-` à la place de ce qui n’est ni lettre, ni chiffre, ni `-`, ni `_`.
- *Recherche* : Docker distingue les minuscules, et un filtre simple rend aussi les noms qui contiennent le texte cherché, par exemple `c10` pour `c1`. Employer toujours la forme bornée, avec `docker ps -a`, `docker volume ls` et `docker network ls` :
  - un change : `--filter 'name=^fury-<dépôt>-<campagne>-c<rang>([-_]|$)'` ;
  - la campagne : `--filter 'name=^fury-<dépôt>-<campagne>-(c[0-9]+|pilote)([-_]|$)'` ;
  - les images n’ont pas ce filtre : lire `docker images --format '{{.Repository}}:{{.Tag}}'` et y chercher la même forme, dans le nom et dans l’étiquette.
- *Retrait* : chaque ressource par son nom, avec les commandes de la section « Libérer Docker » de `${CLAUDE_PLUGIN_ROOT}/agents/developer.md`, que le pilote suit aussi pour ses propres contrôles. Si une règle ou un hook demande une confirmation, ne pas lancer la commande ni l’écrire autrement : la donner dans le compte rendu.
- *Ressource à nom fixe*, comme la base de test qu’un script du projet nomme lui-même : le change qui en tient le verrou la démarre et la retire, avec la preuve décrite dans « Libérer Docker ». Le pilote suit la même règle pour une suite complète : il ne la démarre que si aucun change en cours n’en tient le verrou, et ne confie aucun change qui le tient avant de l’avoir retirée. Un volume `…-preuve` trouvé par la recherche désigne un conteneur de la campagne : comparer les identifiants avant de le retirer.
- *Ressource occupée par une autre session* : ne pas y toucher et avancer sur le reste. Dès qu’elle est libre, faire relancer par le même agent le contrôle qu’il a rendu non exécuté. Si elle ne se libère pas et que rien d’autre n’avance, laisser ce contrôle à la CI en le disant dans la pull request, quand elle le lance ; sinon, suspendre le change.

## Disque Docker

En fin de campagne seulement, une fois les ressources de la campagne retirées, si `decisions` le permet :

1. Retirer les images téléchargées pour la campagne : nommées par un Dockerfile, un fichier Compose ou une commande de ses rapports, absentes avant elle et qu’aucun conteneur n’utilise, par leur nom et sans `--force`. Signaler les autres images apparues, sans les retirer : le moteur Docker est partagé.
2. `docker builder prune --force` : le cache de build inutilisé, qui se reconstruit. Aucun autre `prune`.
3. Si le skill docker-cleanup est installé, lancer son script, sous la forme `powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$HOME/.claude/skills/docker-cleanup/resources/docker-cleanup.ps1" -Action Report -Json`. Compacter seulement si **toutes** ces conditions sont vérifiées, et aucune n’est supposée :
   - `CompactableEstimate` atteint 5 Go ;
   - la liste des sessions est lisible (`list_sessions`) et aucune autre session n’est au travail ou en attente ;
   - aucun conteneur `fury-` d’une autre campagne ;
   - aucun conteneur en cours n’a `AutoRemove` à true : `docker ps -q | xargs -r docker inspect --format '{{.Name}} {{.HostConfig.AutoRemove}}'`. L’arrêt de Docker détruirait un tel conteneur et ses volumes sans nom ;
   - aucune distribution WSL active hormis `docker-desktop` (`wsl -l --running`).
4. Le compactage arrête Docker Desktop et ses conteneurs, et demande les droits administrateur : noter avant `docker ps --format '{{.Names}}'`, lancer le script avec `-Action Compact` en arrière-plan, puis vérifier que chaque conteneur noté est reparti et relancer avec `docker start` ceux qui ne le sont pas.
5. Sans le skill, si une condition manque ou ne peut pas être vérifiée, ou si la demande administrateur reste sans réponse : ajouter une action avec la commande exacte, et vérifier que Docker et les conteneurs tournent toujours.

## 1. Réaliser les changes prêts

1. **Un worktree par change.** Créer `.claude/worktrees/<nom donné par worktrees>` avec la branche `fury/<campagne>-<change>`, depuis la tête de la branche de campagne : le change y trouve ceux dont il dépend. Si le worktree ou la branche existe déjà, la session précédente s’est arrêtée pendant ce change : les garder tels quels et confier la suite à un nouvel agent, en lui disant de repartir du travail présent. Si toutes les tâches sont cochées et le travail committé, passer directement à la relecture (étape 2) : une relecture dont l’avis n’est plus dans la conversation se refait. Si `decisions` l’autorise, copier sans l’ouvrir le fichier d’environnement du dossier principal à la même place dans le worktree.
2. **Un agent par change.** Lancer un agent `fury:developer` par change prêt : le moteur ne propose jamais plus de `parallel` changes, tous sprints confondus. Lui donner une consigne qui remplit toutes ces lignes, « aucun » compris, et rien d’autre : le reste est dans ses instructions, dans la fiche ou dans le dossier du change.

```text
Change : <identifiant> ; worktree : <chemin absolu> ; branche : <branche>
Point de départ : <sha rendu par git merge-base <branche de campagne> <branche du change>> ; travail déjà présent : <commits, ou aucun>
But : <une ou deux phrases>
Décisions qui le concernent : <extraits de decisions>
ADR à respecter : <identifiants> ; ADR à modifier : <chemins de authorized_files et effet attendu>
Contrôles ciblés : <commandes de la fiche, ou celles du projet>
Ressources réservées : <port, base, conteneur, build>
Préfixe Docker : <préfixe du change> ; retrait : <autorisé, ou limité à ces noms>
Actions soumises à confirmation : <commandes à ne pas lancer>
Points d’attention : <migration, contrat partagé, piège de la fiche>
```
3. **Attendre les résultats** sans refaire le travail des agents, et sans lancer sur un worktree un contrôle pendant qu’un agent y écrit. Intégrer chaque change dès qu’il est rendu, sans attendre les autres.

## 2. Intégrer chaque change, en un commit

Un change à la fois, dans le worktree de campagne :

0. **Documenter.** Dès que l’auteur rend son travail, lancer un agent `fury:documenter` sur le worktree du change, avec la plage `<point de départ>..<tête du change>`, le dossier OpenSpec, les ADR à modifier et les effets annoncés par l’auteur. La relecture attend ses commits, pour couvrir le code et la documentation.
1. **Faire relire** le diff par un autre agent que son auteur, pour chaque change, documentation comprise. Ce que le pilote lit lui-même ne remplace pas cette relecture.
   - *Qui* : le relecteur que la fiche associe aux fichiers touchés, et le second quand elle le demande. Sans fiche, celui des agents du projet dont la description couvre ces fichiers, à condition qu’il dispose de Bash et ne modifie rien. Sinon, ou si l’agent n’est pas disponible dans la session, `fury:reviewer`. Deux relecteurs au plus par change.
   - *Sécurité* : un change qui touche un accès ou un droit, une entrée venue de l’extérieur, un processus ou un shell, un chemin, un secret, du chiffrement, une désérialisation, du SQL, une dépendance, un workflow, un hook, une image Docker ou l’installeur a le relecteur de sécurité de la fiche, sinon `fury:security`, avec la consigne « relire un diff ». Dans le doute, le lui confier. Il compte parmi les deux relecteurs.
   - *Consigne* : le chemin absolu du worktree du change, la plage exacte `<point de départ>..<tête du change>`, dont le départ est le `git merge-base` de l’étape 1, le dossier OpenSpec, les ADR applicables et le compte rendu de l’auteur, donné comme non vérifié. La plage compte : beaucoup de relecteurs comparent par défaut à la branche par défaut, et liraient toute la campagne. Un relecteur du projet ne connaît pas FURY. Lui dire aussi : lire `docs/project/fury.md`, ne modifier aucun fichier, ne lancer aucune commande soumise à confirmation mais la signaler, ne pas lancer de build ni utiliser les ressources réservées par un autre agent, donner le préfixe Docker du change à ce que ses tests créent, le retirer et le dire, et vérifier que chaque scénario des spécifications a un test qui le prouve. Avec deux relecteurs, confier cette dernière vérification à un seul.
   - *Pendant ce temps* : lancer la relecture en arrière-plan, intégrer ou confier d’autres changes.
   - *Suite* : trier les constats sans attendre de consigne, en vérifiant chacun dans le code. Renvoyer à l’auteur les défauts réels, en une fois, puis faire vérifier les corrections par le même relecteur. Si l’auteur n’est plus joignable, confier les corrections à un nouvel agent `fury:developer`. Trois allers-retours au plus. Suspendre ensuite le change seulement s’il reste un défaut bloquant ou important que le pilote confirme ; les points mineurs vont dans le compte rendu. Noter les fausses alertes avec leur raison.
   - *Relecteur en échec ou sans verdict* : le relancer une fois, puis passer à `fury:reviewer`, puis suspendre le change. Une limite d’usage atteinte n’est pas un échec : reprendre quand elle est levée.

   Le pilote contrôle ensuite le périmètre du diff, l’absence de fichier étranger au change et, selon les conventions locales, openspec-verify-change, adr-check et code-supervisor.
2. **Reporter le travail** avec `git merge --squash fury/<campagne>-<change>`, qui prépare l’index sans committer, et résoudre les conflits.
3. **Contrôler le résultat intégré** avec les contrôles ciblés du projet : modules touchés, règles d’architecture, validation OpenSpec. La suite complète se lance aux moments prévus plus bas.
4. **Clore le change.** Vérifier que chaque case cochée a sa preuve ; ne jamais cocher pour satisfaire le moteur. Une tâche que seule la CI de la pull request ou la fusion peut prouver n’est pas une case : la retirer de `tasks.md`, et l’ajouter aux vérifications d’après fusion. Avec `delivery` à `merge`, archiver ensuite avec openspec-archive-change, spécifications synchronisées, sinon `openspec archive <change> --yes`, puis valider les spécifications.
5. **Déclarer l’intégration**, qui met à jour le tableau de suivi :

```sh
python "${CLAUDE_PLUGIN_ROOT}/fury.py" accept <manifeste> <change> --reviewer <agent>
```

   `<agent>` est le nom complet du relecteur, par exemple `relecteur-serveur` ou `fury:reviewer`. Répéter `--reviewer` pour un second. Le moteur l’exige et l’inscrit au tableau. Ne jamais nommer un agent qui n’a pas relu ce change. Si une résolution de conflit ou une correction faite après l’avis change le comportement du code, faire relire cette partie avant `accept` ; sinon l’avis reste valable.

6. **Chercher un secret apparent** dans l’index avec l’outil du projet, par exemple Gitleaks sur les fichiers indexés, valeurs fictives comprises. Un outil qui analyse l’historique refuse encore un jeton d’essai corrigé dans un commit suivant, et une branche poussée ne se réécrit pas : corriger avant de committer.
7. **Committer une fois** : le code, les tests, la documentation, l’archive OpenSpec et le tableau, fichier par fichier, avec un message conforme au dépôt qui nomme le change.
8. Si le change s’est servi de Docker, chercher ses ressources avec la forme bornée du paragraphe « Docker » et retirer ce qui reste. Supprimer le worktree et la branche du change. Le report par squash impose `git branch -D` : vérifier d’abord que le commit de campagne contient son travail. Relancer `resume` et continuer.

**Corrections hors plan.** Avec `follow_ups` à true, corriger sur la branche de campagne, dans un commit distinct, ce que le travail a fait apparaître dans ce dépôt : un défaut constaté, avec sa preuve, ou un document devenu inexact, qu’un agent peut corriger et prouver seul. Passer par un change OpenSpec quand le dépôt l’exige pour ce type de modification, et l’archiver dans le même commit. Garder pour le compte rendu ce qui demande un choix de l’utilisateur, un nouvel ADR, une évolution de comportement non spécifiée, une action hors de l’accord ou une donnée disponible après la fusion, et ce qu’une autre session réalise déjà. Faire relire ces corrections par un agent, groupées en une seule relecture avant la suite complète qui suit, en donnant la liste des commits à lire avec `git show`. Un défaut réel qui résiste à trois corrections s’annule avec `git revert` et va dans le compte rendu.

**Fiche du dépôt.** Avant la dernière suite complète, si `follow_ups` est à true et si la fiche existe, reporter dans `docs/project/fury.md` ce que la campagne a appris et qui resservira : piège rencontré par un agent, durée d’un contrôle, commande qui a demandé une confirmation. Une ligne par point, vérifiée, sans récit. Retirer ce qui est devenu faux, garder la fiche sur une page et la committer. Sans fiche, la campagne vient de FURY 0.6 : ne pas en créer.

**Revue d’ensemble.** Avant la dernière suite complète, une fois tous les changes intégrés ou écartés, lancer en même temps sur `origin/<branche par défaut>..HEAD` du worktree de campagne :

- `fury:security`, consigne « relire un diff » : corriger chaque constat Critique, Élevé ou Moyen que la campagne introduit, dans un commit distinct relu par le même agent. Un défaut qui résiste à trois corrections se traite comme au point 6 de l’étape 3 : annuler son change si aucun autre n’en dépend, sinon s’arrêter, « Pas terminé ». Rien ne part tant qu’il en reste un ;
- `fury:documenter`, consigne « la campagne entière » : ses commits rejoignent la branche.

Un défaut de sécurité qui existait avant la campagne ne va ni dans un commit, ni dans la pull request, ni dans le manifeste, le dépôt pouvant être public : l’écrire dans `docs/rapport-securite/<AAAAMMJJ-HHMMSS>.md` du dossier principal, créé avec un `.gitignore` contenant `*`, et ajouter une action « lire ce rapport » sans détail.

**Suite complète.** Lancer sur la branche de campagne tous les contrôles de la CI qui peuvent tourner sur le poste, en arrière-plan, à la fin de chaque sprint et avant la livraison ; une seule fois si les deux moments se suivent. Pendant ce temps, ne rien écrire dans le worktree de campagne, y compris le tableau : relire le travail des agents en cours. Un échec se corrige dans un commit distinct, avant d’intégrer le change suivant.

## 3. Livrer la campagne

Quand `to_deliver` est à true. Chaque push sur une pull request relance toute la CI : la campagne n’en fait qu’un, plus un par série de corrections que la CI impose.

1. **Reprise.** Si une pull request de la branche existe déjà (`gh pr list --head <branche> --state all`), ne pas en ouvrir une autre. Ouverte, reprendre au point 5. Fusionnée, passer au point 7. Fermée sans fusion, s’arrêter et le signaler.
2. **Solder la branche sur le poste.**
   - Si aucun change n’est intégré, ne rien pousser : appeler `deliver`, puis terminer (étape 4) en gardant la branche et le worktree de campagne.
   - Finir dans cet ordre, avant la suite complète : les corrections hors plan, relues et committées, puis la fiche, committée, puis la « Revue d’ensemble » de sécurité et de documentation, corrections comprises. Aucun push sans cette revue sur la tête de la branche : après une reprise sans preuve qu’elle a eu lieu, la refaire.
   - Vérifier que `git status` est vide dans le worktree de campagne, tableaux de suivi compris.
   - Vérifier que chaque change intégré est archivé et qu’aucun ne reste actif.
   - *Laisser passer les pull requests des autres sessions qui vont fusionner seules* : celles où la fusion automatique est active (`gh pr list --state open --json number,autoMergeRequest,headRefName`). Lancer en arrière-plan `gh pr checks <n> --watch` sur chacune et reprendre à la fin : fusionnée, continuer ; en échec, ne pas l’attendre. Ne pas attendre une pull request sans fusion automatique.
   - *Mettre la branche à jour* : `git fetch`, fusionner `origin/<branche par défaut>` dans la branche de campagne, sans rebase, et résoudre les conflits.
   - Lancer la suite complète sur ce résultat, et la recherche de secrets sur tous les commits de la branche. Ne pousser que si tout est vert. Nommer dans la pull request un contrôle que le poste ne peut pas lancer.
3. **Pousser une fois et ouvrir la pull request**, jamais en brouillon. Sa description donne les sprints, puis pour chaque change son commit et ce qu’il apporte, les changes écartés, les contrôles exécutés et, sous « À vérifier », les vérifications d’après fusion : celles de `decisions` et celles des tâches retirées. Suivre pr-autopilot pour l’ouverture, le diagnostic d’un échec de CI et le ménage. Ne pas suivre sa demande de réglages, son push à chaque échec, ses pull requests multiples ou en brouillon, ni terminer le tour sur une phrase de relance : ce skill les remplace.
4. **Activer l’auto-correction et la fusion automatique**, toujours, dès l’ouverture et avant toute attente :
   - *auto-correction*, dans l’application de bureau : rattacher la pull request (`get_status`, sinon `bind_pr`), puis appeler `set_monitor` avec `auto_fix` et `address_comments` à vrai, même si l’état les annonce déjà actifs. Laisser `auto_archive_on_close` à faux : la session du pilote ne s’archive pas. Ailleurs, le point 5 en tient lieu ;
   - *fusion automatique* : vérifier d’abord que la branche par défaut exige des contrôles (`gh api repos/<propriétaire>/<dépôt>/rules/branches/<branche>` ou la protection de branche), car sans exigence GitHub fusionnerait aussitôt. Puis `set_auto_merge` avec `enabled` à vrai, l’adresse de la pull request et `merge_method` égal à la méthode inscrite dans `decisions`. Sinon, `gh pr merge <n> --auto --<méthode> --match-head-commit <sha>` sur le dernier commit poussé ;
   - relire l’état de la pull request (`get_status`) : `auto_fix` et `auto_merge` y sont à vrai. Sinon, rappeler le réglage manquant.

   Si le dépôt ne permet pas la fusion automatique ou n’exige aucun contrôle, fusionner au point 5. Si les permissions de Claude Code la refusent, ne pas fusionner par un autre moyen : le signaler avec la règle à autoriser.
5. **Attendre la fusion.** Une CI verte ou une fusion ne réveille pas la session. Quand les contrôles sont apparus, lancer en arrière-plan une seule commande, qui rend la main à la fusion, à la fermeture ou à l’échec des contrôles, et reprendre à sa fin :

   ```sh
   gh pr checks <n> --watch && for i in $(seq 60); do [ "$(gh pr view <n> --json state --jq .state)" = OPEN ] || break; sleep 60; done; gh pr view <n> --json state,mergedAt
   ```

   - *Vert, fusion automatique active* : GitHub fusionne. Vérifier l’état `MERGED`.
   - *Vert, sans fusion automatique possible* : `gh pr merge <n> --<méthode> --match-head-commit <sha>` sur le dernier commit vérifié.
   - *Branche en retard et exigée à jour* : y fusionner la branche par défaut, résoudre les conflits, rejouer les contrôles touchés, pousser une fois et attendre de nouveau. Ne pas mettre la branche à jour tant que GitHub ne l’exige pas.
   - *Job instable* : le relancer seul (`gh run rerun <id> --failed`), sans commit ni push.
6. **Corriger un échec en une fois.** Au premier échec signalé, attendre la fin de tous les contrôles, lire tous ceux qui ont échoué et tous les commentaires de revue en attente, tout corriger, rejouer en local, faire relire une correction qui change le comportement du code, puis pousser une fois. Trois corrections au plus pour un même échec. Au-delà :
   - si la cause tient à un seul change dont aucun autre ne dépend, garder son travail sur une branche locale `fury/<campagne>-<change>` créée sur son commit, puis annuler ce commit avec `git revert`, ce qui rend le change actif. Dans un fichier que plusieurs changes complètent, comme un journal des changements ou `SUIVI.md`, un conflit est normal : garder les entrées des autres changes. Lancer ensuite `resume --suspend <change>`, qui le retire des changes intégrés et réécrit le tableau, committer, rejouer les contrôles et pousser. Le reste de la campagne est livré sans lui ;
   - sinon, ou si une revue humaine est obligatoire, s’arrêter : garder la branche, le worktree et la pull request, sans en ouvrir d’autre, et rendre le verdict « Pas terminé ».
7. **Après la fusion** : `git fetch`, vérifier que la tête fusionnée est le dernier commit poussé, puis enregistrer la livraison :

```sh
python "${CLAUDE_PLUGIN_ROOT}/fury.py" deliver <manifeste>
```

Une campagne a **une seule pull request**, quel que soit le motif d’en vouloir une autre : preuve disponible après la fusion, correction tardive, change débloqué. Ce qui apparaît après la fusion va dans le compte rendu.

## Après chaque fusion

Cela vaut pour **toute** pull request que la session ouvre ou suit, celle de la campagne comme celle des réponses, d’une correction, de la documentation ou d’une release. Dès qu’elle est ouverte, attendre sa fin avec la commande du point 5 de l’étape 3. Dès qu’elle est fusionnée, sans attendre qu’on le demande. Pour la pull request **de la campagne**, ce ménage est celui de l’étape 4, après `deliver` et la copie des rapports locaux, et non la liste qui suit :

1. `git fetch --prune`, puis mettre à jour la branche par défaut locale, `main` ou `master`, comme au point 1 de l’étape 4 ;
2. supprimer sa branche distante si GitHub ne l’a pas fait, son worktree et sa branche locale ;
3. vérifier avec `git status -sb`, `git worktree list` et `git branch` qu’il n’en reste rien.

Un ménage impossible, par exemple un dossier principal avec des modifications d’une autre session, se dit et devient une action.

## Actions de l’utilisateur

Ce que seul l’utilisateur peut faire va dans `docs/project/actions.md` du **dossier principal**, au format de `${CLAUDE_PLUGIN_ROOT}/examples/actions.md` : essai à la main, écran à regarder, relecture humaine, secret à poser, commande réservée, décision, release à lancer, change écarté à débloquer. Ce fichier n’est pas versionné. **Au début du travail, l’utilisateur encore devant l’écran** (préparation, release, audit, ou reprise), et avant la première écriture : si `git check-ignore -q docs/project/actions.md` échoue, ajouter la ligne `docs/project/actions.md` au fichier `info/exclude` du dossier que donne `git rev-parse --git-common-dir`, puis revérifier. Si cette écriture est refusée, donner les actions dans le compte rendu sans créer le fichier. S’il est déjà suivi par Git, ne pas l’exclure et le signaler.

- **N’y inscrire que ce que FURY ne peut pas faire.** Ce qu’une commande, un test ou le Bac à sable peut prouver, le faire.
- Chaque action a un numéro, un titre qui commence par un verbe, une durée estimée, pourquoi, ce qu’elle bloque, des étapes numérotées avec commandes et chemins exacts, et un résultat observable. Sans étapes, elle n’est pas écrite.
- Ne pas redoubler une action ouverte. Cocher celle qu’une preuve montre faite.

## 4. Terminer

Avec `delivery` à `local`, ou si rien n’a été poussé, ne supprimer ni la branche ni le worktree de campagne : ils contiennent le seul exemplaire du travail, des changes préparés et des ADR acceptés. Donner leur emplacement dans le compte rendu.

1. **Branche par défaut locale.** Si le dossier principal est dessus, sans commit à pousser, le mettre à jour :
   - comparer à `origin/<branche par défaut>` chaque fichier modifié ou non suivi que la mise à jour écraserait, avec `git hash-object <fichier>` et `git ls-tree origin/<branche par défaut> -- <fichier>`, qui affiche la même empreinte. Éviter la forme `<branche>:<fichier>` : Git Bash la déforme sous Windows quand le chemin commence par un point ;
   - comparer de même à la version commitée au départ sur la branche de campagne les changes non suivis que la campagne a archivés : la mise à jour ne les écrase pas, et ils resteraient actifs en double ;
   - empreintes identiques : retirer la copie, avec `git restore` pour un fichier suivi, en la supprimant sinon ;
   - une seule empreinte différente : ne rien retirer ni mettre à jour, et le signaler ;
   - puis `git merge --ff-only origin/<branche par défaut>`.

   Sinon, `git fetch origin <branche>:<branche>`, qui avance la branche locale sans toucher aux fichiers. Si Git refuse, le signaler dans le compte rendu.
2. **Changes.** Vérifier sur `origin/<branche par défaut>` que chaque change livré est archivé et qu’aucun ne reste actif en double. Nommer ceux que la campagne laisse actifs : écartés ou exclus du plan.
3. **Vérifications d’après fusion.** Faire celles inscrites sous « À vérifier » et noter leur résultat.
4. **Branches et worktrees.** Copier dans le dossier principal les rapports locaux du superviseur. Vérifier que la tête de la branche de campagne est le dernier commit de la pull request fusionnée, puis supprimer la branche distante si GitHub ne l’a pas fait (`git push origin --delete <branche>`), le worktree et la branche locale. Après une fusion squash, `git branch -D`, une fois la fusion vérifiée. Supprimer aussi les worktrees de changes restants. Garder la branche de chaque change écarté ou annulé et la nommer dans le compte rendu. Ne pas toucher aux branches et worktrees des autres sessions. Si la session travaille dans un de ces worktrees, la déplacer d’abord dans le dossier principal avec `change_directory`. Si une suppression reste impossible, donner la commande dans le compte rendu.
5. **Docker.** Si la campagne s’en est servie, chercher ses ressources avec la forme bornée du paragraphe « Docker », images comprises, et retirer chacune par son nom, dans les limites de l’accord. Retirer aussi les ressources à nom fixe que désigne une preuve restante, identifiant vérifié. Puis rendre l’espace à Windows (« Disque Docker »). Donner dans le compte rendu ce qui reste, avec la raison, et la place gagnée. Ce point s’applique aussi avec `delivery` à `local`.
6. **Sessions liées.** Dans l’application de bureau, lister les sessions liées (`list_sessions` avec `linked` à vrai). Cette liste contient aussi la session qui a lancé celle du pilote et ses autres sessions : retenir seulement celles dont `startedBy` désigne la session du pilote. Archiver avec `archive_session` celles qui sont à l’arrêt, sans pull request ouverte, et dont le travail est fusionné ou sans modification à garder. Ne jamais archiver la session du pilote, celle qui l’a lancée, une session au travail ou une session qui attend une réponse.
7. **Compte rendu.** Supprimer la tâche de reprise (`CronDelete`). Commencer par « Terminé » ou « Pas terminé » : la pull request et son commit de fusion, le commit et le relecteur de chaque change (« non enregistré » pour un change intégré avec FURY 0.6), les défauts que les relectures ont fait corriger, les corrections hors plan, les contrôles exécutés et non exécutés, les vérifications faites après la fusion, l’état de Docker si la campagne s’en est servie, puis en une fois les changes écartés, les blocages et les corrections non traitées, chacun avec une recommandation. Poser les choix qui restent dans un seul bloc interactif, en disant que les réponses seront appliquées et livrées ensemble, dans une pull request à part, sans autre demande.

   Finir par **« Ce qu’il te reste à faire »** : les actions ouvertes, numérotées, chacune avec son titre, sa durée et ce qu’elle bloque, puis le lien vers `docs/project/actions.md` et la commande `/fury:actions`. Sans action, écrire « Rien à faire de ton côté ». Envoyer une notification si l’outil PushNotification existe.
