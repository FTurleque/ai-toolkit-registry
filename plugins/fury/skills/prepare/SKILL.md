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
2. Se placer dans un worktree de campagne, `.claude/worktrees/fury-<campagne>`, créé sous le dépôt principal sur une branche locale `fury/<campagne>`, ou nommée selon la convention que le dépôt impose, depuis `origin/<branche par défaut>` après `git fetch`. C’est la branche de campagne : elle reçoit tout le travail, et elle est poussée une seule fois, à la fin. Choisir un identifiant de campagne court, 15 caractères au plus : il entre dans des chemins que Windows limite. Laisser la session dans le dossier principal et lancer dans un sous-shell, `(cd <worktree> && …)`, ce qui vise le worktree. Ne pas utiliser `git -C` : les règles de permission ne reconnaissent pas cette forme. Reprendre celui qui existe. Si `.claude/worktrees/` n’est pas ignoré par Git, le signaler et demander ce seul point avant d’aller plus loin : la préparation écrit dans ce worktree. Ne pas toucher au dossier de travail principal ni aux fichiers non commités qu’il contient, hors le fichier des actions ; copier dans le worktree de campagne les changes OpenSpec demandés qui n’existent que là, les y committer tels quels avant toute adaptation, et le signaler : le ménage final compare cette copie à l’original avant de le retirer. Vérifier avec `git check-ignore` que `openspec/` est versionné : sinon le travail des agents ne passerait pas d’un worktree à l’autre, et la campagne ne peut pas commencer.
   Un manifeste qui contient `parallel_sprints` vient de FURY 0.5, et le moteur le refuse. Reprendre ses changes non fusionnés dans une nouvelle campagne. Relever ses branches et worktrees restants, avec le travail qu’ils contiennent, et demander à l’étape 5 s’il faut repartir de ce travail ou de zéro. Ne rien y supprimer.
   **Douze changes au plus par campagne**, après découpage. Au-delà, prendre les douze premiers par priorité (gravité de l’audit, dépendances), nommer les autres dans la présentation et les inscrire en une action « lancer la campagne suivante ». Commencer par préparer ce fichier des actions comme le dit `${CLAUDE_PLUGIN_ROOT}/skills/pilot/SKILL.md`, « Actions de l’utilisateur », puis lire `docs/project/actions.md` du dossier principal : ce qui reste ouvert et bloque un change demandé se règle ou sort du plan.
3. Examiner tous les changes demandés, les tâches, les migrations et les interfaces communes. Préparer les changes manquants. Vérifier chaque change avec la CLI OpenSpec du projet si elle est disponible. Au-delà de six changes, confier la lecture à des agents `fury:reviewer`, avec la consigne « relire un plan », par groupes de six au plus qui touchent la même partie du projet. Vérifier soi-même les constats qui changent le plan.
4. Lire la fiche `docs/project/fury.md` du dépôt si elle existe : elle est tenue à jour à l’étape 4.

## 2. Confronter chaque change aux décisions d’architecture

Lire le registre des ADR du dépôt et confronter chaque change, tâche par tâche, aux décisions acceptées, avec adr-check, adr-audit et adr-policy si disponibles. Une mention « ADR : aucun » dans un change ne dispense pas de cette lecture.

- *Conforme* : citer les ADR applicables dans `decisions`.
- *Contraire à une décision acceptée, ou choix durable inédit* : adapter le change pour qu’il respecte la décision. Sinon, rédiger tout de suite avec adr-author la proposition d’ADR, ou celle qui remplace la décision, au statut « Proposé », dans le worktree de campagne. Son acceptation est une question de l’étape 5.

Relever le chemin exact, depuis la racine du dépôt, de chaque ADR que l’accord fera modifier, avant ou pendant la campagne : ADR à accepter, ADR remplacé, ADR qu’une tâche complète. Pour un ADR déplacé ou archivé, relever l’ancien chemin et le nouveau. Ajouter les index `.md` placés dans les dossiers d’ADR, s’ils changent aussi. Chercher ensuite l’identifiant de chacun dans tous les dossiers d’ADR, courants et archivés, et lire chaque mention : un ADR qui en cite un autre comme « proposé », ou par son ancien chemin, devient inexact dès que le premier change, et le contrôle de la documentation peut échouer. Relever aussi ces ADR-là, avec la modification exacte. Lire dans les règles du dépôt où vont les ADR remplacés.

Ne jamais accepter soi-même un ADR. Un change dont l’ADR n’est pas accepté sort du plan.

## 3. Chercher ce qui arrêterait le pilote

Pour chaque tâche, vérifier qu’un agent peut la terminer seul. **Découper** aussi chaque change trop gros : au-delà de quinze tâches ouvertes, le moteur refuse le plan. Le remplacer par des changes OpenSpec qui se vérifient et s’archivent séparément, liés par `after`. Un change qui ne se découpe pas porte au manifeste `"indivisible": "<raison>"`.

Un change qui commence par une **mesure ou une étude** pouvant conclure à l’arrêt devient deux changes : l’étude, dont la règle de décision chiffrée est écrite et dont « arrêter » est une fin réussie, archivée ; puis la réalisation, préparée dans une campagne suivante si l’étude conclut à continuer.

Ce qui attend l’utilisateur (relire des données, relire un code tiers, créer un compte, essayer à la main) se demande maintenant : fait avant l’accord, ou le change sort du plan et l’attente devient une action. Un change n’entre pas au plan en espérant qu’elle arrive.

Relever :

- les tâches manuelles : matériel, second poste, compte, quota, relecture humaine ;
- les tâches qui exigent un tag, une release ou une publication, hors du périmètre de FURY ;
- les outils à télécharger ou à installer, par exemple un navigateur de test ;
- les variables d’environnement, secrets et fichiers locaux non versionnés que les tâches ajoutent ou lisent : entrées de `.env`, jetons, certificats. Relever leur nom et leur rôle dans les changes et dans le code qui lit la configuration, sans ouvrir `.env` ni un fichier que les règles interdisent de lire. Ne jamais demander ni écrire la valeur d’un secret. Donner le chemin exact du fichier à compléter, dans le dossier principal. Un fichier ignoré par Git n’existe pas dans les worktrees où les agents travaillent : si un contrôle local en a besoin, demander l’accord de le copier dans les worktrees de la campagne, sans l’ouvrir. Sans cet accord, laisser ce contrôle à la CI ou sortir le change du plan ;
- les actions que les règles ou les hooks du dépôt réservent à l’utilisateur : déplacer ou renommer un fichier du registre des ADR, modifier un fichier protégé, lancer une commande interdite aux assistants. Écrire la commande exacte ;
- les tâches que seule la CI de la pull request ou la fusion peut prouver. Une case ouverte empêche l’archivage, qui précède le push. Réécrire la tâche pour qu’un contrôle local la prouve. Sinon, la retirer de `tasks.md` et l’inscrire dans `decisions` comme vérification que le pilote fait après la fusion et rapporte. Pour « CI verte », les contrôles exigés et la fusion automatique tiennent lieu de preuve. Un change qui dépend d’un effet de la fusion d’un autre, par exemple une publication ou un workflow lancé sur la branche par défaut, sort du plan : la campagne ne fusionne qu’une fois ;
- les hypothèses chiffrées des changes : limite de taille, durée, seuil de performance, volume de données, quota. Les mesurer maintenant sur les données réelles du projet, avec ses commandes en lecture. Écrire dans `decisions` la valeur mesurée et ce que fait le pilote si le résultat dépasse le seuil : adapter la valeur jusqu’à une borne donnée, ou écarter le change. Une hypothèse impossible à mesurer est une question de l’étape 5 ;
- les mémoires de projet et les consignes périmées qui contredisent l’accord, par exemple « fusion automatique interdite » alors que `allow_auto_merge` est à true : vérifier le réglage réel et signaler la consigne à corriger ;
- les ressources du poste que deux changes ne peuvent pas utiliser ensemble : port, base, conteneur, GPU ;
- les ressources Docker que les tâches et les contrôles créent : conteneurs, volumes, réseaux, images. Pour chacune, trouver la commande qui la retire entièrement, volume sans nom compris, et l’inscrire dans la fiche. Un script du projet qui laisse un reste est un défaut à corriger dans la campagne si `follow_ups` est à true ;
- les règles du dépôt qui contredisent le déroulement : manifeste ou suivi ignoré par Git, une pull request imposée par change ou par sujet, taille limite d’une pull request, accord exigé avant commit, revue humaine obligatoire, fusion automatique interdite par une consigne ;
- l’accès à GitHub (`gh auth status`) et les réglages du dépôt : méthodes de fusion permises, contrôles obligatoires, branche exigée à jour, revue exigée, fusion automatique permise (`allow_auto_merge`), suppression de la branche à la fusion (`delete_branch_on_merge`). Si la fusion automatique est désactivée et que des contrôles sont exigés, proposer de l’activer. Seule une réponse enregistrée dans `decisions` autorise un changement de réglage. Inscrire dans `decisions` la méthode de fusion : `merge` si le dépôt la permet et qu’aucune consigne n’en impose une autre, car elle garde un commit par change dans l’historique ;
- le coût de la CI : durée d’une exécution récente sur une pull request (`gh run list`). La campagne la paie une fois, plus une fois par série de corrections. Relever ce que cette CI contrôle et qui ne peut pas tourner sur le poste, par exemple un autre système ou une analyse en ligne : c’est de là que viendront les corrections ;
- la durée de la suite complète sur le poste, et l’outil de recherche de secrets du projet. Les valeurs fictives des tests doivent passer cet outil : une branche poussée ne se réécrit pas ;
- les pull requests ouvertes des autres sessions qui touchent les mêmes fichiers, et les sessions qui modifient le dossier principal sans commit ;
- toutes les règles `ask` et `deny` de `~/.claude/settings.json`, `.claude/settings.json` et `.claude/settings.local.json`. Une règle compare le début de la commande, pas son effet : `Bash(git tag*)` arrête aussi `git tag --sort`, une simple lecture. Passer la liste règle par règle, en cherchant pour chacune une commande que le pilote ou un agent lancerait, lecture comprise : livraison (`git push`, `gh pr create`, `gh pr merge`), `openspec archive`, `git branch`, `git worktree`, `docker rm`, `docker rmi`, `docker volume rm`, `docker network rm`, `docker compose down`, `curl`, build. Pour une règle plus large que l’action qu’elle protège, donner à l’utilisateur les lignes exactes qui la remplacent, qu’il modifie lui-même. En attendant, inscrire dans la fiche la commande de lecture à employer. Une règle qui vise une action nécessaire à la campagne arrête la campagne : la faire modifier avant le départ ou écarter le change ;
- les exigences qui se contredisent dans les capacités touchées par les changes : deux scénarios qui décrivent le même cas avec deux résultats, ou une spécification et un ADR. Découvertes en route, elles attendent la fin et coûtent une pull request de plus. En faire une question de l’étape 5 ;
- les hooks du dépôt qui demandent une confirmation. Sans personne devant l’écran, une seule demande fige la campagne pendant des heures. Le code en ligne de commande (`node -e`, `python -c`) est un cas fréquent. Lire aussi les hooks qui gardent les fichiers : ADR, manifeste de campagne, historique, `openspec archive`. Vérifier si le hook qui garde les ADR lit `authorized_files` : l’accord supprime alors ses demandes pour les ADR listés, sinon il en fera une par modification. Citer les confirmations qui arriveront juste après l’accord, avec leur nombre, et celles que les tâches déclencheraient en cours de campagne. Pour ces dernières, donner la modification exacte du hook ou du réglage, que l’utilisateur fait lui-même, ou écarter ces tâches.

## 4. Écrire la fiche et le manifeste

**La fiche du dépôt**, `docs/project/fury.md`, dit aux agents ce qui est propre au projet. La créer sur le modèle `${CLAUDE_PLUGIN_ROOT}/examples/fury.md`, ou corriger celle qui existe, dans le worktree de campagne. La référencer dans l’index de documentation si le dépôt l’exige. La remplir avec ce que les étapes précédentes ont établi, sans rien supposer :

- *contrôles par zone* : la commande ciblée et sa durée mesurée, la suite complète, ce que seule la CI contrôle ;
- *relecteurs par zone* : lire la description de chaque agent de `.claude/agents/` et associer aux dossiers qu’ils connaissent ceux qui relisent un diff sans rien modifier et disposent de Bash, nécessaire pour lire le diff. Un agent qui écrit, publie ou pilote n’est pas un relecteur. Ajouter une seconde relecture pour les zones à risque seulement : sécurité, données, contrat public. `fury:reviewer` prend le reste ;
- *ressources Docker* : comment démarrer chacune, et comment l’arrêter sans rien laisser. Retirer cette section si le projet n’en utilise pas ;
- *skills du projet* à charger selon le travail ;
- *commandes qui demandent une confirmation*, avec la commande de lecture à employer ;
- *sécurité* : le relecteur des changes sensibles, agent de sécurité du projet s’il y en a un, et les frontières de confiance ;
- *release*, si le projet en publie : construire, essayer dans le Bac à sable Windows, publier ;
- *pièges connus*, une ligne chacun, constatés dans ce dépôt.

Une page au plus : renvoyer vers une règle ou un skill au lieu de le recopier, car chaque agent la relit. N’y écrire ni secret, ni valeur de `.env`, ni chemin propre à un poste.

**Le manifeste.**

Reprendre `examples/campaign.json` du plugin et écrire `docs/project/sprints/campaigns/<campagne>.json` dans le worktree de campagne. Ce fichier est toujours versionné, avec les tableaux de suivi : vérifier avec `git check-ignore` qu’aucune règle ne l’exclut. Un seul manifeste par campagne, `approved` à false, `delivery` à `merge`, `parallel` à 3, `follow_ups` à true. Mettre `delivery` à `local`, et `follow_ups` à false, seulement si l’utilisateur demande de ne rien pousser. Choisir des identifiants de sprint sans dossier existant dans `docs/project/sprints/`.

Remplir `authorized_files` avec les chemins relevés à l’étape 2, et eux seuls : des ADR et les index de leurs dossiers, sans motif ni dossier. Laisser la liste vide si aucun ADR ne change. Un hook de dépôt peut s’appuyer sur elle pour ne plus demander de confirmation : ne jamais y inscrire un fichier que l’utilisateur n’a pas vu.

La campagne donne une seule pull request, quel que soit le nombre de sprints. Chaque change y arrive en un commit. Les changes se développent en même temps, trois au plus, tous sprints confondus, dès que leurs dépendances sont intégrées et qu’aucun verrou ne les sépare ; l’ordre du plan donne la priorité. Le parallélisme dépend donc de l’exactitude du manifeste :

- déclarer les dépendances dans `after`, y compris vers un change d’un sprint antérieur ;
- donner le même verrou aux changes qui modifient les mêmes fichiers ou la même capacité OpenSpec, et à ceux qui utilisent la même ressource du poste ;
- déclarer dans `after` l’ordre entre deux sprints quand il compte : le moteur ne le déduit pas de leur rang ;
- ne pas mettre de verrou pour un fichier de synthèse que chaque change complète, comme un index ou un journal des changements : le pilote résout ce conflit à l’intégration ;
- dans le doute, mettre un verrou.

Depuis la racine du worktree, exécuter `python "${CLAUDE_PLUGIN_ROOT}/fury.py" plan` avec le chemin du manifeste comme dernier argument. Distinguer vérifications manquantes et vérifications réussies.

## 5. Poser toutes les questions

Présenter en français courant les sprints, les changes qui se développeront en même temps, le coût de CI attendu, les exclusions, les vagues et les points relevés. Dire que la branche par défaut ne bouge pas avant la fin et que tout part dans une seule pull request, avec sa taille prévisible. Montrer le texte de chaque ADR proposé et la liste `authorized_files` que rend `plan`. Poser ensuite toutes les questions dans un même bloc interactif, chacune avec une recommandation et sa conséquence. Citer aussi les relecteurs retenus dans la fiche, en une ligne. Au-delà de la limite de l’outil, enchaîner les appels sans travail entre eux.

Le bloc contient, quand il y a lieu :

- l’acceptation de chaque ADR proposé ou de chaque remplacement : accepter, ou sortir du plan les changes qui en dépendent ;
- les entrées à ajouter dans `.env` et les autres préalables de l’utilisateur, avec leur nom, leur rôle, le chemin du fichier et la commande exacte. L’utilisateur les fait avant de répondre : « c’est fait », ou sortir du plan les changes concernés ;
- chaque arbitrage relevé à l’étape 3.

La dernière question demande l’accord sur le plan. Elle nomme chaque action couverte et la branche visée :

> Approuves-tu ce plan ? L’accord couvre, sans autre demande : modifier les ADR `<liste de authorized_files>` comme décidé ci-dessus, développer les changes sur la branche locale `<branche de campagne>`, chacun relu par un second agent, un commit par change, tenir à jour la fiche `docs/project/fury.md`, y corriger les défauts constatés et la documentation devenue fausse, archiver les changes, puis, une fois tout terminé et vérifié, pousser cette branche, ouvrir une seule pull request, y activer l’auto-correction (Auto-fix) et la fusion automatique (auto-merge, méthode `<méthode>`) dans `<branche par défaut>` une fois la CI verte, corriger la CI, mettre à jour `<branche par défaut>` en local, supprimer les branches locales et distantes, les worktrees et les ressources Docker créées ou téléchargées par la campagne (conteneurs, volumes, réseaux, images), purger le cache de build inutilisé, compacter le disque Docker quand aucune autre session ni campagne ne travaille, ce qui arrête puis relance Docker Desktop et ses conteneurs, archiver les sessions liées terminées, et retirer du dossier principal les copies identiques à la version fusionnée. Ni tag, ni release, ni suppression d’un volume ou d’une image d’un autre projet.

Sans ADR à modifier, retirer cette partie de la phrase. Avec `delivery` à `local`, retirer l’archivage et tout ce qui suit le push, mais garder le retrait des ressources Docker, la purge du cache et le compactage.

Si l’utilisateur écarte les corrections hors plan, mettre `follow_ups` à false. S’il refuse un ADR, retirer du plan les changes qui en dépendent et de `authorized_files` ses chemins.

Si un arbitrage reste ouvert ou si l’accord est refusé, laisser `approved` à false et s’arrêter là.

## 6. Solder les préalables, puis enchaîner

L’utilisateur est encore devant l’écran : tout ce qui demande son intervention se fait maintenant.

1. Vérifier l’effet de chaque préalable qu’un contrôle permet de vérifier. Sortir du plan un change dont le préalable n’est pas fait, avec ceux qui en dépendent.
2. Écrire l’accord dans le manifeste, en une seule modification faite avec l’outil d’édition, jamais par le shell : les réponses non sensibles et la portée de l’accord dans `decisions`, avec l’effet attendu sur chaque ADR, `authorized_files` définitif, et `approved` à true. Un hook du dépôt peut demander confirmation à ce moment. Si l’utilisateur la refuse, s’arrêter là, sans toucher aux ADR.
3. Relancer `plan`, puis committer sur la branche de campagne, en local, le manifeste, la fiche et les changes préparés.
4. Appliquer chaque ADR accepté selon les règles du dépôt : statut, index, décision remplacée, en citant la réponse de l’utilisateur. Committer chaque ADR à part, avec les fichiers qui l’accompagnent. Ne modifier aucun ADR absent de `authorized_files`. Si un ADR ne peut pas être appliqué, restaurer ses fichiers, sortir du plan les changes qui en dépendent, retirer ses chemins de `authorized_files`, relancer `plan` et committer le manifeste. Un hook peut redemander confirmation. Le manifeste ne change plus dès que le pilote a lancé `resume`.
5. Vérifier que `git status` est vide dans le worktree de campagne. Tous ces commits partent dans la pull request de la campagne.
6. Annoncer la fin des confirmations : à partir de là, l’utilisateur peut s’éloigner.

Lire ensuite `${CLAUDE_PLUGIN_ROOT}/skills/pilot/SKILL.md` et l’exécuter dans la même session, sur ce manifeste. Dans ses commandes, la racine du plugin est `${CLAUDE_PLUGIN_ROOT}`. Ne pas demander s’il faut commencer, ni renvoyer l’utilisateur vers `/fury:pilot` : son accord est le départ.
