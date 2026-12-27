# Registre des risques

> **Version** : 1.0.0  
> **LastUpdate** : 2026-12-27  
> **But** : Détailler chaque risque et chaque dette de la section 11, avec sa source et son suivi.

Les cotes sont des hypothèses du rédacteur, à valider par le mainteneur. Propriétaire de chaque
entrée : mainteneur. Date cible : Non déterminée.

## Risques

| ID | Risque | Source | État | Prochaine action |
| --- | --- | --- | --- | --- |
| R-01 | Une coche de surface est fausse ; aucun outil ne vérifie qu'une surface a été essayée | [GEN-001](../adr/GEN-001-claude-only-declared-surfaces.md), « Manual Enforcement » | Ouvert | Relecture de PR ; scénario [QS-06](../quality/scenarios.md#qs-06) |
| R-02 | `SKILL.md` et `metadata.yaml` portent les mêmes valeurs : une divergence hors des champs comparés passe | [ARCH-002](../adr/ARCH-002-single-metadata-schema.md), « Risks » | Ouvert | Le validateur compare `kind`, `name`, `version`, `description`, `status`, `compatibility` |
| R-03 | Un secret hors des formats reconnus passe les motifs | [docs/developer/conventions.md](../../developer/conventions.md), « Aucun secret » | Ouvert | Relecture ; secrets lus depuis l'environnement |
| R-04 | L'ordre des objectifs qualité de la section 1.4 est celui du rédacteur | [Section 1.4](../arc42/01-introduction-objectifs.md) | Ouvert | Le mainteneur arbitre |
| R-05 | Aucun ADR n'a de règle Archgate : `archgate check` vert (`total: 0`) ne prouve rien ; `claude plugin validate` n'est pas dans la CI | [.claude/CLAUDE.md](../../../.claude/CLAUDE.md), [validate.yml](../../../.github/workflows/validate.yml) | Ouvert | Décider d'ajouter des règles ou une étape de CI |
| R-06 | GEN-002 et GEN-003 restent proposées | [Section 9](../arc42/09-decisions.md) | Ouvert | Acceptation ou remplacement par le mainteneur |
| R-07 | Un seul mainteneur ; la protection de branche et le caractère bloquant de la CI sont Non déterminés | [Section 2.4](../arc42/02-contraintes.md), [§6.2](../arc42/06-vue-execution.md) | Ouvert | Vérifier les réglages du dépôt GitHub et les consigner |
| R-08 | La forme `args` avec `~` du hook `skill-usage-log` n'est pas essayée | [README du hook](../../../hooks/skill-usage-log/README.md) | Ouvert | Essayer la forme, ou aligner `settings.hooks.json` sur la forme `command` de [docs/user/install.md](../../user/install.md) |
| R-09 | La sortie de `rtk` est condensée ; 15 tests de filtres sur 151 échouent sous Windows avec RTK 1.4.0 (fins de ligne) | [README du hook rtk](../../../hooks/rtk/README.md) | Ouvert | `rtk proxy <cmd>` en cas de doute ; signaler les échecs à l'éditeur |
| R-10 | Rendu des diagrammes C4 de Mermaid non constaté dans GitHub | [README](../README.md) | Ouvert | Constater le rendu au premier affichage |

## Dette technique

| ID | Dette | Source | État | Prochaine action |
| --- | --- | --- | --- | --- |
| D-01 | `mcp/jetbrains-ide` en statut `draft` | Avertissement de `python tools/validate.py` | Ouverte | Passer l'artefact à `experimental`, ou le retirer |
| D-02 | `hooks/rtk/examples/example.md` est un relevé fait avec RTK 0.49.0 | [README du hook rtk](../../../hooks/rtk/README.md) | Ouverte | Rejouer la commande avec RTK 1.4.0 |
| D-03 | Alternatives non consignées dans ARCH-001, ARCH-002, GEN-001 | Section « Context » de chaque ADR, « Question ouverte » | Ouverte | Interroger le mainteneur ou accepter l'absence |
