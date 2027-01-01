# FURY · 0.8.1 expérimental

Préparer plusieurs sprints OpenSpec en une séance, puis les laisser se dérouler jusqu’à la fusion.
Voir [l’étude](../../docs/project/research/fury/) et [le plan de démonstration](examples/campaign.json).

## Utilisation

```sh
claude plugin install fury@ai-toolkit-registry
```

1. `/fury:prepare` avec les sprints ou les changes voulus, ou `/fury:prepare tous` pour tous les sprints non terminés du dernier audit. Claude examine le dépôt, confronte chaque change aux ADR acceptés et pose toutes les questions en un bloc : arbitrages, ADR à accepter, entrées à ajouter dans `.env`, commandes réservées à l’utilisateur. La dernière demande l’accord sur le plan.
2. Après l’accord, la même session réalise la campagne sans autre question.
3. `/fury:pilot` sert seulement à reprendre une campagne interrompue, par exemple après la fermeture de la session.
4. `/fury:actions` montre ce qu’il reste à faire à l’utilisateur et le lui fait faire une action à la fois.
5. `/fury:release <version>` construit la version, l’essaie dans le Bac à sable Windows, la publie après accord et réessaie le paquet publié.
6. `/fury:security` audite la sécurité de toute l’application, sans rien modifier.

## Taille d’une campagne

Douze changes au plus, et quinze tâches ouvertes au plus par change : au-delà, le moteur refuse le plan. Un change qui ne se découpe pas porte `"indivisible": "<raison>"`. `/fury:prepare tous` prend les douze premiers par priorité et inscrit la suite dans les actions. Ce qui attend l’utilisateur se demande avant l’accord, sinon le change sort du plan. Une étude qui peut conclure à l’arrêt est un change à part, dont « arrêter » est une fin réussie.

## Actions de l’utilisateur

`docs/project/actions.md`, dans le dossier principal, liste ce que seul l’utilisateur peut faire : étapes exactes, résultat attendu, ce que l’action bloque. Le fichier reste sur le poste, exclu de Git par `.git/info/exclude` : le cocher ne coûte ni commit ni CI. Le compte rendu d’une campagne finit par cette liste. Voir [le modèle](examples/actions.md).

Le travail tient sur une branche locale, dans l’ordre suivant :

1. La préparation crée la branche de campagne, y committe le plan approuvé, puis les ADR acceptés.
2. Le pilote confie chaque change à un agent `fury:developer` dans son worktree, trois au plus en même temps, tous sprints confondus. Il fait relire chaque change par un second agent, le contrôle et l’archive. Le change arrive sur la branche de campagne en **un commit**. Le pilote y corrige aussi les défauts constatés et la documentation devenue inexacte.
3. Quand tout est intégré, archivé et vérifié sur le poste, le pilote pousse une fois et ouvre **une seule pull request**, avec l’auto-correction et la fusion automatique.
4. Après la fusion, il met à jour la branche par défaut locale, supprime les branches, les worktrees et les ressources Docker d’essai de FURY, et archive les sessions liées terminées. Ce qui demande un choix figure dans le compte rendu. Ce ménage suit **chaque** pull request fusionnée que la session a ouverte.

Une réponse aux questions du compte rendu vaut accord : le pilote l’applique et la livre, sans redemander. Avec `delivery` à `local`, il la committe seulement.

La CI tourne donc une fois par campagne, plus une fois par série de corrections qu’elle impose. En contrepartie, la branche par défaut ne bouge pas avant la fin, et la pull request est grosse : la lire commit par commit. Pour des livraisons plus petites, lancer plusieurs campagnes, l’une après l’autre.

## Docker

Chaque agent retire les conteneurs, volumes, réseaux et images d’essai qu’il a créés, même après un échec. Celles dont l’agent choisit le nom portent le préfixe `fury-<dépôt>-<campagne>-`, en minuscules : le pilote le cherche après chaque change et à la fin de la campagne. Une ressource à nom fixe, comme la base de test d’un script du projet, est démarrée et retirée par celui qui s’en sert ; si elle existe déjà, FURY n’y touche pas. En fin de campagne, FURY retire les images qu’il a téléchargées et le cache de build inutilisé (`docker builder prune`, seul `prune` permis), puis rend l’espace à Windows avec le skill [docker-cleanup](../../skills/infrastructure/docker-cleanup/) : à partir de 5 Go, quand aucune autre session, campagne ni distribution WSL n’en a besoin et qu’aucun conteneur en cours n’est jetable (`--rm`). Le compactage redémarre Docker Desktop et demande les droits administrateur ; faute de réponse, il devient une action. FURY ne touche pas aux volumes ni aux images des autres projets.

## Agents et relecture

| Agent | Rôle |
|---|---|
| `fury:developer` | Réalise un change dans son worktree, relit son propre diff et rend un rapport au format fixe |
| Relecteurs du projet, `.claude/agents/` | Relisent le diff du change selon les fichiers touchés. Ils connaissent les règles du dépôt |
| `fury:reviewer` | Relit en lecture seule quand le projet n’a pas de relecteur pour ces fichiers. Relit aussi le plan d’une grande campagne à la préparation |
| `fury:documenter` | Met la documentation au niveau de chaque change avant sa relecture, puis vérifie la cohérence de toute la campagne |
| `fury:security` | Relit les changes sensibles, puis tout le diff de la campagne avant le push. Audite l’application avec `/fury:security` |

Un défaut de sécurité introduit par la campagne se corrige avant le push. Un défaut plus ancien reste dans un rapport local non versionné, `docs/rapport-securite/`.

Chaque change est relu avant son intégration, documentation comprise. L’auteur corrige les défauts réels, trois allers-retours au plus. Un change qui garde un défaut bloquant ou important est écarté. Le tableau de suivi nomme le relecteur de chaque change.
La relecture consomme du quota d’agents, pas de minutes de CI.

## Fiche du dépôt

`docs/project/fury.md`, une page au plus, dit aux agents ce qui est propre au dépôt : contrôles ciblés et relecteurs par zone, ressources Docker, skills du projet, commandes qui demandent une confirmation, pièges connus. Voir [le modèle](examples/fury.md).
La préparation la crée ou la corrige sur la branche de campagne, et le pilote y ajoute ce que la campagne a appris. Elle part dans la pull request de la campagne. L’utilisateur peut la modifier à tout moment.

Pour qu’un agent du projet serve de relecteur, il lui suffit d’une description qui dit quels fichiers il relit, et d’outils de lecture : `Read, Grep, Glob, Bash`.

## Portée de l’accord

| `delivery` | Couvert par l’accord sur le plan |
|---|---|
| `merge` | Développement, un commit local par change, corrections hors plan si `follow_ups` est à true, archivage, un push et une pull request pour la campagne, corrections de CI, auto-correction, fusion automatique sur CI verte, mise à jour de la branche par défaut locale, ménage local et distant, ressources Docker d’essai comprises, archivage des sessions liées terminées |
| `local` ou absent | Développement, commits locaux et retrait des ressources Docker d’essai |

Tag, release, publication, suppression d’un volume ou d’une image d’un autre projet et contournement d’un contrôle restent toujours hors de l’accord d’une campagne. Une release passe par `/fury:release`.
Une tâche qui en dépend est signalée à la préparation. Un blocage imprévu suspend le change concerné et laisse avancer les autres. La campagne se livre sans lui : ce change reste actif pour une prochaine campagne et figure dans le compte rendu final.

## Prérequis

- Python 3.10 ou plus, avec sa bibliothèque standard.
- OpenSpec, Git et GitHub CLI authentifiée.
- Le skill [pr-autopilot](../../skills/development/pr-autopilot/), recommandé pour la livraison.
- Une CI sur les pull requests. La fusion automatique demande `allow_auto_merge` et des contrôles obligatoires sur la branche par défaut. Sinon, le pilote fusionne lui-même quand la CI est verte.

## Moteur

Le moteur `fury.py` calcule les vagues et tient le journal. Il n’appelle ni Git, ni GitHub, ni Docker, ni le réseau.
Le manifeste se trouve dans `docs/project/sprints/campaigns/<nom>.json`, sans lien symbolique. Il est versionné avec le suivi, dans la pull request de la campagne.

| Action | Effet |
|---|---|
| `plan <manifeste>` | Contrôle le plan et affiche les vagues. Lecture seule. `tasks_total_open` donne le total puis le nombre de tâches ouvertes |
| `resume <manifeste> [--suspend <change>]` | Relit le journal et indique les changes à réaliser (`ready`) et le nom de leur worktree (`worktrees`), s’il faut livrer (`to_deliver`), si c’est fait (`delivered`), les changes écartés (`left_out`) et les relecteurs enregistrés (`reviewers`). `--suspend`, répétable, écarte un change bloqué pour toute la campagne, avec ceux qui en dépendent. Un change déjà intégré ne s’écarte qu’après l’annulation de son commit, si aucun change intégré n’en dépend |
| `accept <manifeste> <change> --reviewer <agent>` | Enregistre l’intégration d’un change donné dans `ready`, tâches toutes cochées, et l’agent qui l’a relu. `--reviewer`, répétable, est obligatoire et refuse `fury:developer` |
| `deliver <manifeste>` | Enregistre la fusion de la campagne, une fois tous ses changes intégrés ou écartés. Seulement avec `delivery` à `merge` |

- Chaque change dispose de proposal.md et d’un tasks.md contenant des tâches Markdown cochables. Un change archivé est retrouvé dans `openspec/changes/archive/<date>-<change>/`. Un nom déjà archivé ne peut pas resservir.
- `after` liste les changes à terminer avant celui-ci. Un même nom dans `locks` sérialise les travaux. Le moteur ne détecte pas les collisions non déclarées.
- `parallel`, de 1 à 3, borne les changes réalisés en même temps, tous sprints confondus. L’ordre du plan donne la priorité. Un change déjà proposé garde sa place et ses verrous jusqu’à son intégration ou sa mise à l’écart. Le rang des sprints n’impose aucune attente : la déclarer dans `after`.
- Le moteur se lance dans le worktree de campagne `.claude/worktrees/fury-<campagne>`. Il y lit les tâches et y écrit les tableaux.
- Un manifeste de FURY 0.5, reconnaissable à `parallel_sprints`, est refusé. `/fury:prepare` reprend ses changes restants dans une nouvelle campagne.
- `follow_ups` à true autorise le pilote à corriger hors plan dans la pull request de la campagne. Le moteur ne lit pas ce champ.
- `authorized_files`, facultatif, liste les ADR, et les index de leurs dossiers, que l’accord permet de modifier : des fichiers `.md`, par leur chemin exact depuis la racine du dépôt, sans motif. `plan` contrôle leur forme et les affiche. Le moteur n’ouvre rien lui-même.
- Un plan suivi est figé. Une révision, y compris de `delivery`, demande un nouvel identifiant de campagne.
- Le journal SQLite se trouve sous `~/.fury`, par dépôt et par campagne. Les worktrees d’un dépôt partagent le même journal. Il ne suit pas un déplacement du dépôt.
- Le tableau `docs/project/sprints/<sprint>/SUIVI.md` est régénéré à chaque transition. Réserver ce fichier au générateur. Un tableau sans marqueur de la campagne est protégé.

## Garde-fous du dépôt

Un hook qui demande confirmation avant la modification d’un ADR peut lire l’accord dans le manifeste, pour ne pas redemander en cours de campagne. Il lui faut toutes ces conditions :

- le fichier est dans un worktree de la campagne, `fury-<campagne>` ou `fury-<campagne>-c<rang>` ;
- le manifeste de ce worktree porte le même `campaign` et `approved` à true ;
- `authorized_files` contient le chemin exact du fichier, et ce fichier est dans un dossier d’ADR. Le moteur ne contrôle que la forme du chemin : c’est au hook de connaître ces dossiers.

Les hooks doivent aussi demander confirmation quand un manifeste reçoit `approved` à true, et afficher les ADR qu’il ouvre, que l’écriture passe par l’outil d’édition ou par le shell. Cette confirmation est la seule preuve que l’accord vient de l’utilisateur. FURY écrit donc l’accord avant d’appliquer les ADR.

## Tests

```sh
python plugins/fury/test_fury.py
```

## Limites

- `accept` et `deliver` enregistrent les déclarations du pilote. Le moteur ne prouve ni la réussite des tests, ni la relecture, ni la fusion.
- L’auto-correction appartient à l’application de bureau. Dans un terminal, le pilote attend la CI lui-même.
- Les agents partagent le compte, les identifiants Git et les outils de la session. L’interdiction de pousser faite à `fury:developer` est une consigne, pas une barrière technique.
- `authorized_files` ne supprime une confirmation que dans un dépôt dont les hooks le lisent. Si ces hooks ne surveillent pas l’écriture du manifeste par le shell, rien ne prouve que l’accord vient de l’utilisateur : la consigne de passer par l’outil d’édition n’est pas une barrière technique.
- Le mode de permissions et les hooks du dépôt s’appliquent toujours. Une demande de confirmation sans personne devant l’écran arrête le travail concerné jusqu’à la réponse. FURY écrit ses commandes sous la forme que ces règles reconnaissent, `(cd <worktree> && git push …)` et non `git -C <worktree> push …`.
- L’application de bureau ne démarre une session que sur un message de l’utilisateur. FURY travaille donc avec les agents d’une seule session.
- La session doit rester ouverte jusqu’à la fusion. Après une fermeture, `/fury:pilot` reprend au point enregistré.
- La reprise après une limite d’usage repose sur une tâche planifiée de la session, vérifiée chaque heure : elle disparaît avec la session.
- Le Bac à sable Windows n’ouvre qu’une instance à la fois et demande la fonctionnalité Windows du même nom.
- Les bornes de taille portent sur la préparation : une campagne déjà approuvée se reprend telle quelle.
- Un contrôle qui ne tourne que dans la CI, comme un autre système ou une analyse en ligne, se découvre à la fin, sur toute la campagne. Un change isolé qui échoue s’annule avec `git revert` sur son commit, au prix d’un conflit dans les fichiers que chaque change complète.
- La fusion d’une pull request d’une autre session peut mettre la branche en retard et relancer la CI.
- Avec une fusion squash, l’historique de la branche par défaut garde un seul commit pour la campagne.
- FURY ne lit pas `.env` : il nomme les entrées à ajouter et se fie à la réponse de l’utilisateur. Il copie ce fichier dans ses worktrees seulement avec l’accord donné à la préparation.
- Une ressource Docker créée sans le préfixe, par exemple un volume sans nom laissé par un script du projet, échappe à la recherche finale si l’agent ne la signale pas. Le nettoyage est une consigne, pas une barrière technique.
- Un change écarté ne revient pas dans la campagne : il se reprend dans une campagne suivante.
- Les tests couvrent le moteur seul. Le déroulement complet reste à qualifier sur un dépôt réel.
