# FURY · prototype local 0.1.0

Préparer plusieurs sprints OpenSpec ensemble et suivre les intégrations déclarées par le pilote.
Voir [l’étude](../../docs/architecture/etudes/fury/) et [le plan de démonstration](examples/campaign.json).

## Essai

Python 3.10+ avec bibliothèque standard. Depuis le registre, lancer les tests dans un dossier temporaire géré par le test.

```sh
python plugins/fury/test_fury.py
```

Dans Claude Code, une fois la version du registre contenant FURY installée, utiliser
`claude plugin install fury@ai-toolkit-registry`, puis invoquer explicitement
`/fury:prepare` et `/fury:pilot`. Le reviewer est réservé à la lecture. Les commandes Claude restent à qualifier sur le poste cible.

### Exemple PowerShell

Depuis la racine de l’application, définir FURY_ROOT comme chemin vers le dossier plugins/fury du registre.
Placer le manifeste dans `campaign.json` à la racine ou dans `docs/sprints/campaigns/<nom>.json`. Utiliser son chemin relatif sans lien symbolique.
Adapter le plan aux changes réellement présents. Conserver les réponses dans decisions, sans secrets.
Ne passer approved à true qu’après validation de l’ensemble. La première commande est en lecture seule.

```powershell
$engine = Join-Path $env:FURY_ROOT 'fury.py'
python $engine plan campaign.json
python $engine resume campaign.json
python $engine accept campaign.json storage
```

Chaque change actif doit disposer de proposal.md et tasks.md contenant des tâches Markdown cochables.
Avec le plan fourni, storage et logging peuvent avancer ensemble. api attend les deux validations.
Un même nom dans locks sérialise les travaux. Après chaque vague, les sprints suivants sont
planifiés dans l’ordre du manifeste. Les verrous sont déclaratifs. Le moteur ne détecte pas les collisions implicites.
Les identifiants sont uniques par campagne. Utiliser un nouvel identifiant de campagne pour un plan révisé.

## Persistance et limites

- plan examine les dossiers en parallèle. Le champ tasks_total_open donne le total puis le nombre de tâches ouvertes.
- resume initialise ou relit le journal SQLite sous ~/.fury, séparé par chemin applicatif et campagne.
- accept enregistre une déclaration locale du pilote pour un change prêt dont les tâches sont cochées.
  Le moteur ne prouve ni l’identité du pilote ni la réussite des tests. Le pilote doit vérifier les deux.
- Le tableau docs/sprints/IDENTIFIANT/SUIVI.md est régénéré sur disque. Un tableau sans marqueur FURY correspondant est protégé.
  Réserver ces fichiers au générateur et les inclure dans les commits du sprint. Après une interruption, relancer resume.
  Garder les dossiers OpenSpec actifs jusqu’à la fin du suivi. Le journal est local et ne suit pas un déplacement du dépôt.
- La version actuelle ne lance aucune implémentation autonome, commande Docker, opération Git ou requête GitHub.
  Les vagues représentent des dépendances locales. Aucun feu vert de livraison ne peut en être déduit.
  Le test à deux processus utilise des tâches fictives, sans isolation de sécurité. Le mode autonome reste bloqué
  jusqu’à qualification des identités, des permissions, de la récupération Docker et des contrôles de publication.
