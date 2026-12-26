# FURY · 0.6.0 expérimental

Préparer plusieurs sprints OpenSpec en une séance, puis les laisser se dérouler jusqu’à la fusion.
Voir [l’étude](../../docs/architecture/etudes/fury/) et [le plan de démonstration](examples/campaign.json).

## Utilisation

```sh
claude plugin install fury@ai-toolkit-registry
```

1. `/fury:prepare` avec les sprints ou les changes voulus, ou `/fury:prepare tous` pour tous les sprints non terminés du dernier audit. Claude examine le dépôt, confronte chaque change aux ADR acceptés et pose toutes les questions en un bloc : arbitrages, ADR à accepter, entrées à ajouter dans `.env`, commandes réservées à l’utilisateur. La dernière demande l’accord sur le plan.
2. Après l’accord, la même session réalise la campagne sans autre question.
3. `/fury:pilot` sert seulement à reprendre une campagne interrompue, par exemple après la fermeture de la session.

Le travail tient sur une branche locale, dans l’ordre suivant :

1. La préparation crée la branche de campagne et y committe le plan et les ADR acceptés.
2. Le pilote confie chaque change à un agent `fury:developer` dans son worktree, trois au plus en même temps, tous sprints confondus. Il relit, contrôle et archive chaque change, qui arrive sur la branche de campagne en **un commit**. Il y corrige aussi les défauts constatés et la documentation devenue inexacte.
3. Quand tout est intégré, archivé et vérifié sur le poste, le pilote pousse une fois et ouvre **une seule pull request**, avec l’auto-correction et la fusion automatique.
4. Après la fusion, il met à jour la branche par défaut locale, supprime les branches et worktrees de FURY et archive les sessions liées terminées. Ce qui demande un choix figure dans le compte rendu.

La CI tourne donc une fois par campagne, plus une fois par série de corrections qu’elle impose. En contrepartie, la branche par défaut ne bouge pas avant la fin, et la pull request est grosse : la lire commit par commit. Pour des livraisons plus petites, lancer plusieurs campagnes, l’une après l’autre.

## Portée de l’accord

| `delivery` | Couvert par l’accord sur le plan |
|---|---|
| `merge` | Développement, un commit local par change, corrections hors plan si `follow_ups` est à true, archivage, un push et une pull request pour la campagne, corrections de CI, auto-correction, fusion automatique sur CI verte, mise à jour de la branche par défaut locale, ménage local et distant, archivage des sessions liées terminées |
| `local` ou absent | Développement et commits locaux |

Tag, release, publication, suppression Docker et contournement d’un contrôle restent toujours hors de l’accord.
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
| `resume <manifeste> [--suspend <change>]` | Relit le journal et indique les changes à réaliser (`ready`) et le nom de leur worktree (`worktrees`), s’il faut livrer (`to_deliver`), si c’est fait (`delivered`) et les changes écartés (`left_out`). `--suspend`, répétable, écarte un change bloqué pour toute la campagne, avec ceux qui en dépendent. Un change déjà intégré ne s’écarte qu’après l’annulation de son commit, si aucun change intégré n’en dépend |
| `accept <manifeste> <change>` | Enregistre l’intégration d’un change donné dans `ready`, tâches toutes cochées |
| `deliver <manifeste>` | Enregistre la fusion de la campagne, une fois tous ses changes intégrés ou écartés. Seulement avec `delivery` à `merge` |

- Chaque change dispose de proposal.md et d’un tasks.md contenant des tâches Markdown cochables. Un change archivé est retrouvé dans `openspec/changes/archive/<date>-<change>/`. Un nom déjà archivé ne peut pas resservir.
- `after` liste les changes à terminer avant celui-ci. Un même nom dans `locks` sérialise les travaux. Le moteur ne détecte pas les collisions non déclarées.
- `parallel`, de 1 à 3, borne les changes réalisés en même temps, tous sprints confondus. L’ordre du plan donne la priorité. Un change déjà proposé garde sa place et ses verrous jusqu’à son intégration ou sa mise à l’écart. Le rang des sprints n’impose aucune attente : la déclarer dans `after`.
- Le moteur se lance dans le worktree de campagne `.claude/worktrees/fury-<campagne>`. Il y lit les tâches et y écrit les tableaux.
- Un manifeste de FURY 0.5, reconnaissable à `parallel_sprints`, est refusé. `/fury:prepare` reprend ses changes restants dans une nouvelle campagne.
- `follow_ups` à true autorise le pilote à corriger hors plan dans la pull request de la campagne. Le moteur ne lit pas ce champ.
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
- La session doit rester ouverte jusqu’à la fusion. Après une fermeture, `/fury:pilot` reprend au point enregistré.
- Un contrôle qui ne tourne que dans la CI, comme un autre système ou une analyse en ligne, se découvre à la fin, sur toute la campagne. Un change isolé qui échoue s’annule avec `git revert` sur son commit, au prix d’un conflit dans les fichiers que chaque change complète.
- La fusion d’une pull request d’une autre session peut mettre la branche en retard et relancer la CI.
- Avec une fusion squash, l’historique de la branche par défaut garde un seul commit pour la campagne.
- FURY ne lit pas `.env` : il nomme les entrées à ajouter et se fie à la réponse de l’utilisateur. Il copie ce fichier dans ses worktrees seulement avec l’accord donné à la préparation.
- Un change écarté ne revient pas dans la campagne : il se reprend dans une campagne suivante.
- Les tests couvrent le moteur seul. Le déroulement complet reste à qualifier sur un dépôt réel.
