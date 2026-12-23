# FURY · 0.4.1 expérimental

Préparer plusieurs sprints OpenSpec en une séance, puis les laisser se dérouler jusqu’à la fusion.
Voir [l’étude](../../docs/architecture/etudes/fury/) et [le plan de démonstration](examples/campaign.json).

## Utilisation

```sh
claude plugin install fury@ai-toolkit-registry
```

1. `/fury:prepare` avec les sprints ou les changes voulus, ou `/fury:prepare tous` pour tous les sprints non terminés du dernier audit. Claude examine le dépôt et pose toutes les questions en un bloc. La dernière demande l’accord sur le plan.
2. Après l’accord, la même session réalise la campagne sans autre question.
3. `/fury:pilot` sert seulement à reprendre une campagne interrompue, par exemple après la fermeture de la session.

Les sprints qui ne partagent ni verrou ni dépendance se déroulent en même temps, trois au plus. Les autres se suivent dans l’ordre du plan.

Pour chaque sprint, le pilote confie chaque change à un agent `fury:developer` dans son worktree, trois agents en parallèle au plus sur toute la campagne. Il relit et intègre les commits, archive les changes, ouvre une pull request, y active l’auto-correction et la fusion automatique, corrige la CI et supprime les branches et worktrees de FURY. Un sprint part toujours de la branche par défaut à jour.

À la fin, il traite dans un unique sprint de suites les défauts constatés et la documentation devenue inexacte, puis met à jour le dossier principal. Ce qui demande un choix figure dans le compte rendu.

## Portée de l’accord

| `delivery` | Couvert par l’accord sur le plan |
|---|---|
| `merge` | Développement, commits, push, une pull request par sprint, auto-correction, fusion automatique sur CI verte, archivage, un sprint de suites si `follow_ups` est à true, ménage et mise à jour du dossier principal |
| `local` ou absent | Développement et commits locaux |

Tag, release, publication, suppression Docker et contournement d’un contrôle restent toujours hors de l’accord.
Une tâche qui en dépend est signalée à la préparation. Un blocage imprévu suspend le change concerné, laisse avancer les autres et figure dans le compte rendu final.

Une pull request supplémentaire par sprint n’est ouverte que pour des preuves disponibles après la fusion, ou pour livrer un change d’abord suspendu.

## Prérequis

- Python 3.10 ou plus, avec sa bibliothèque standard.
- OpenSpec, Git et GitHub CLI authentifiée.
- Le skill [pr-autopilot](../../skills/development/pr-autopilot/), recommandé pour la livraison.
- Une CI sur les pull requests. La fusion automatique demande `allow_auto_merge` et des contrôles obligatoires sur la branche par défaut. Sinon, le pilote fusionne lui-même quand la CI est verte.

## Moteur

Le moteur `fury.py` calcule les vagues et tient le journal. Il n’appelle ni Git, ni GitHub, ni Docker, ni le réseau.
Le manifeste se trouve dans `docs/project/sprints/campaigns/<nom>.json`, sans lien symbolique. Il est versionné avec le suivi, dans la pull request du sprint.

| Action | Effet |
|---|---|
| `plan <manifeste>` | Contrôle le plan et affiche les vagues. Lecture seule. `tasks_total_open` donne le total puis le nombre de tâches ouvertes |
| `resume <manifeste> [--suspend <change>]` | Relit le journal et indique les sprints ouverts et leur dossier (`sprints`), les changes prêts (`ready`) et les sprints à livrer (`to_deliver`). `--suspend`, répétable, écarte un change bloqué pour cet appel |
| `accept <manifeste> <change>` | Enregistre l’intégration d’un change d’un sprint ouvert, dépendances intégrées et tâches toutes cochées |
| `deliver <manifeste> <sprint>` | Enregistre la fusion d’un sprint soldé et ouvre ceux qui l’attendaient. Seulement avec `delivery` à `merge` |

- Chaque change dispose de proposal.md et d’un tasks.md contenant des tâches Markdown cochables. Un change archivé est retrouvé dans `openspec/changes/archive/<date>-<change>/`. Un nom déjà archivé ne peut pas resservir.
- `after` liste les changes à terminer avant celui-ci. Un même nom dans `locks` sérialise les travaux. Le moteur ne détecte pas les collisions non déclarées.
- `parallel_sprints`, de 1 à 3, autorise plusieurs sprints ouverts avec `delivery` à `merge`. Absent, il vaut 1. Un sprint commencé garde sa place. Un sprint dont tous les changes restants sont suspendus, ou en dépendent, n’en occupe pas.
- Le moteur se lance dans le worktree de campagne `.claude/worktrees/fury-<campagne>`. Il lit les tâches d’un sprint et écrit son tableau dans `.claude/worktrees/fury-<campagne>-s<rang>` si ce dossier existe, sinon dans le worktree de campagne.
- Une campagne de suites porte `follow_up_of` et le nom `<campagne>-suites`. Le moteur exige l’accord et `follow_ups` à true dans le manifeste d’origine, un seul sprint et la même portée. Une campagne de suites n’en ouvre pas d’autre.
- Un plan suivi est figé. Une révision, y compris de `delivery`, demande un nouvel identifiant de campagne.
- Le journal SQLite se trouve sous `~/.fury`, par dépôt et par campagne. Les worktrees d’un dépôt partagent le même journal. Il ne suit pas un déplacement du dépôt.
- Le tableau `docs/project/sprints/<sprint>/SUIVI.md` est régénéré à chaque transition. Réserver ce fichier au générateur. Un tableau sans marqueur de la campagne est protégé.

## Tests

```sh
python plugins/fury/test_fury.py
```

## Limites

- `accept` et `deliver` enregistrent les déclarations du pilote. Le moteur ne prouve ni la réussite des tests, ni la fusion.
- L’auto-correction appartient à l’application de bureau. Dans un terminal, le pilote attend la CI lui-même.
- Les agents partagent le compte, les identifiants Git et les outils de la session. L’interdiction de pousser faite à `fury:developer` est une consigne, pas une barrière technique.
- Le mode de permissions et les hooks du dépôt s’appliquent toujours. Une demande de confirmation sans personne devant l’écran arrête le travail concerné jusqu’à la réponse. FURY écrit ses commandes sous la forme que ces règles reconnaissent, `(cd <worktree> && git push …)` et non `git -C <worktree> push …`.
- L’application de bureau ne démarre une session que sur un message de l’utilisateur. FURY travaille donc avec les agents d’une seule session.
- La session doit rester ouverte pour enchaîner les sprints. Après une fermeture, `/fury:pilot` reprend au point enregistré.
- Avec plusieurs pull requests ouvertes et une branche exigée à jour, chaque fusion relance la CI des autres. Le gain porte sur le développement, moins sur la CI.
- Les tests couvrent le moteur seul. Les sprints en parallèle et les suites restent à qualifier sur un dépôt réel.
