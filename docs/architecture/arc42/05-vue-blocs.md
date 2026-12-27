# 5. Vue des blocs de construction

> **Version** : 1.0.0  
> **LastUpdate** : 2026-12-27  
> **But** : Décrire la structure statique du registre, de ses blocs de premier niveau à son outillage.

## 5.1 Vue d'ensemble

```text
ai-toolkit-registry/
├── .archgate/        → configuration Archgate (désigne le registre d'ADR)
├── .claude/          → configuration de Claude Code pour ce dépôt
├── .claude-plugin/   → déclaration des plugins du dépôt (marketplace)
├── .github/          → gabarits d'issues et de pull request, workflow CI
├── agents/           → sous-agents autonomes
├── commands/         → commandes slash
├── docs/             → documentation par lecteur : user/, developer/, architecture/ (arc42 et ADR), project/
├── hooks/            → hooks autonomes
├── instructions/     → gabarits de contexte projet
├── mcp/              → configurations de serveurs MCP
├── openspec/         → configuration OpenSpec, spécifications et changements
├── output-styles/    → styles de sortie
├── plugins/          → plugins Claude Code
├── schemas/          → schéma de validation des métadonnées
├── skills/           → skills, par catégorie fonctionnelle
├── templates/        → un gabarit par type d'artefact
└── tools/            → validation, génération de l'index, installation des skills
```

Chaque dossier de type porte un `README.md` qui explique le type, sa forme attendue et son
installation. Ces fichiers sont la documentation de référence du type ; ce document-ci ne décrit que
l'ossature.

## 5.2 Niveau 1 — Conteneurs

**Type** : `C4Container`  
**Portée** : AI Toolkit Registry

> Le registre n'a pas de runtime. Un « conteneur » désigne ici un bloc cohérent du dépôt, qui se lit
> et se modifie séparément. **Hypothèse à valider** : cette lecture du C4 pour un dépôt de contenu
> convient au mainteneur.

```mermaid
C4Container
    title Diagramme de conteneurs — AI Toolkit Registry

    Person(mainteneur, "Mainteneur", "Écrit, valide et publie les artefacts")
    Person(consommateur, "Consommateur", "Installe des artefacts dans ses projets ou dans ~/.claude/")
    System_Ext(github, "GitHub", "Héberge le dépôt, la marketplace et la CI")

    Container_Boundary(registre, "AI Toolkit Registry") {
        Container(artefacts, "Artefacts", "Markdown, YAML, JSON, Python", "Les huit types d'artefacts, un dossier par type")
        Container(gabarits, "Gabarits", "Markdown, YAML", "Un gabarit par type d'artefact")
        Container(schema, "Schéma de métadonnées", "JSON Schema draft-07", "Valide les métadonnées de tous les types")
        Container(marketplace, "Marketplace", "JSON", "Déclare les plugins du dépôt")
        Container(outillage, "Outillage", "Python", "Valide le dépôt, génère l'index, installe les skills")
        Container(index, "Index", "Markdown généré", "Catalogue de tous les artefacts")
        Container(docs, "Documentation", "Markdown", "Conventions, installation, surfaces, architecture")
        Container(adr, "Registre d'ADR", "Markdown, format Archgate", "Décisions d'architecture du dépôt")
        Container(ci, "Pipeline CI", "GitHub Actions", "Rejoue les contrôles à chaque PR")
    }

    Rel(mainteneur, gabarits, "Copie le gabarit d'un type")
    Rel(mainteneur, artefacts, "Écrit et versionne")
    Rel(outillage, artefacts, "Lit et valide")
    Rel(outillage, schema, "Applique")
    Rel(outillage, marketplace, "Vérifie la cohérence avec plugins/")
    Rel(outillage, index, "Génère et contrôle")
    Rel(ci, outillage, "Exécute")
    Rel(github, ci, "Déclenche", "pull_request, push")
    Rel(consommateur, marketplace, "Installe un plugin", "claude plugin install")
    Rel(consommateur, outillage, "Installe une skill par copie", "install_skill.py")
```

### Blocs

| Bloc | Responsabilité | Technologie | Interfaces exposées | Dépendances | Code source |
| --- | --- | --- | --- | --- | --- |
| Artefacts | Porter les artefacts : un dossier par type, un artefact par dossier ou fichier | Markdown, YAML, JSON, Python | Fichiers copiables vers `~/.claude/` ou installables par plugin | Schéma, gabarits | `skills/`, `plugins/`, `agents/`, `commands/`, `hooks/`, `instructions/`, `mcp/`, `output-styles/` |
| Gabarits | Garantir qu'un nouvel artefact part des fichiers obligatoires et de métadonnées complètes | Markdown, YAML | Un gabarit par type | — | `templates/` |
| Schéma de métadonnées | Définir le jeu de métadonnées commun et fermé ; son champ `kind` énumère les types | JSON Schema draft-07 | `artifact.schema.json` | — | `schemas/artifact.schema.json` |
| Marketplace | Déclarer les plugins que le dépôt héberge ; la racine est le dossier qui contient le fichier, les chemins `source` y sont relatifs | JSON | `marketplace.json` ; chaque plugin déclare son contenu dans `plugins/<nom>/.claude-plugin/plugin.json` et ses hooks dans `plugins/<nom>/hooks/hooks.json` | Plugins | `.claude-plugin/marketplace.json` |
| Outillage | Valider le dépôt, générer l'index, installer les skills | Python (PyYAML ; jsonschema facultatif) | `validate.py`, `generate_index.py`, `install_skill.py` ; code de sortie 0 ou 1 | Artefacts, schéma, marketplace | `tools/` ([tools/README.md](../../../tools/README.md)) |
| Index | Cataloguer tous les artefacts avec version, statut et surfaces | Markdown généré | `INDEX.md` | Métadonnées des artefacts | `INDEX.md` |
| Documentation | Dire les règles d'usage, d'installation, de compatibilité, et l'architecture | Markdown | `README.md`, `CONTRIBUTING.md`, `docs/` | — | `docs/` |
| Registre d'ADR | Consigner les raisons des décisions structurantes | Markdown, format Archgate | Fichiers `<PRÉFIXE>-<NNN>-<slug>.md` | — | `docs/architecture/adr/` |
| Pipeline CI | Rejouer les contrôles à chaque pull request et à chaque push sur `main` et `develop` | GitHub Actions, Python 3.12 | Statut du job `validate` | Outillage | `.github/workflows/validate.yml` |

Le plugin `code-supervisor` est l'artefact le plus complexe : son cœur est un hook, il embarque un
sous-agent et une skill, et un moteur Python avec ses tests. Sa structure est décrite dans son
propre [README](../../../plugins/code-supervisor/README.md), pas ici.

Les dossiers de premier niveau ne contiennent que des artefacts **autonomes** : un composant livré
par un plugin vit dans ce plugin (règle : [section 4.1](04-strategie-solution.md)).

## 5.3 Niveau 2 — Composants

Non applicable : aucun bloc ne justifie un diagramme de composants. Le seul bloc dont la complexité
interne le demanderait, le plugin `code-supervisor`, a sa propre documentation.

## 5.4 Niveau 3 — Code

Non applicable : aucune zone critique et stable ne justifie un diagramme de classes.

### Traçabilité

| Élément | Preuve | Hypothèse | Question ouverte | Risque |
| --- | --- | --- | --- | --- |
| Arborescence | `ls` de la racine du dépôt ; [README.md](../../../README.md) | — | `openspec/` n'est pas listé dans l'arborescence du README racine | — |
| Blocs et responsabilités | [tools/README.md](../../../tools/README.md), [schemas/](../../../schemas/), [.claude-plugin/marketplace.json](../../../.claude-plugin/marketplace.json) | Lecture de « conteneur » (voir plus haut) | — | [R-10](../risks/register.md) |
| Pipeline CI | [validate.yml](../../../.github/workflows/validate.yml) | — | — | — |
