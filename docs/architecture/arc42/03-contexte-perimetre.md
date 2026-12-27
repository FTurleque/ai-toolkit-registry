# 3. Contexte et périmètre

> **Version** : 1.0.0  
> **LastUpdate** : 2026-12-27  
> **But** : Fixer la frontière du registre et décrire ses échanges avec les acteurs et systèmes externes.

## 3.1 Frontière du système

**Dans le périmètre** :

- les artefacts des huit types (skills, plugins, sous-agents, commandes, hooks, instructions,
  serveurs MCP, styles de sortie) et leurs gabarits ;
- le schéma de métadonnées, l'outillage de validation, de génération d'index et d'installation des
  skills ;
- la marketplace de plugins (`.claude-plugin/marketplace.json`) ;
- la documentation du dépôt et ses ADR ;
- la configuration de Claude Code **pour ce dépôt** (`.claude/`), qui est celle d'une application
  comme une autre ([GEN-002](../adr/GEN-002-transversal-artifacts-only.md)).

**Hors périmètre** :

- la configuration IA propre à une application consommatrice (son `CLAUDE.md`, ses réglages, ses
  règles) : elle vit dans le dépôt de cette application ;
- toute gouvernance IA (politique d'usage, données sensibles, conformité) ;
- les assistants autres que Claude ;
- les outils tiers que certains artefacts invoquent (par exemple RTK pour le hook `rtk`) : le
  registre en décrit l'intégration, pas le produit.

## 3.2 Diagramme C4 — Niveau 1 · Contexte

**Type** : `C4Context`  
**Portée** : AI Toolkit Registry et son environnement immédiat

```mermaid
C4Context
    title Diagramme de contexte — AI Toolkit Registry

    Person(mainteneur, "Mainteneur", "Écrit, valide et publie les artefacts")
    Person(consommateur, "Consommateur", "Installe des artefacts dans ses projets ou dans ~/.claude/")

    System(registre, "AI Toolkit Registry", "Registre versionné d'artefacts pour Claude, avec marketplace de plugins")

    System_Ext(claude, "Claude", "Claude Code, application de bureau, claude.ai, API : charge et exécute les artefacts")
    System_Ext(github, "GitHub", "Héberge le dépôt, la marketplace et la CI")

    Rel(mainteneur, registre, "Ajoute, valide et versionne les artefacts")
    Rel(consommateur, registre, "Installe un artefact par copie ou par marketplace")
    Rel(registre, claude, "Fournit des artefacts que Claude charge")
    Rel(registre, github, "Est hébergé et validé par", "Git, GitHub Actions")
```

## 3.3 Contexte métier

| Acteur / Système externe | Stéréotype | Échange | Sens | Données |
| --- | --- | --- | --- | --- |
| Mainteneur | «Person» | Crée un artefact depuis un gabarit, le valide, le versionne, accepte les ADR | → registre | Fichiers Markdown, YAML, JSON, Python |
| Consommateur | «Person» | Installe un artefact par copie (`tools/install_skill.py`, copie manuelle) ou par marketplace | ← registre | Copie d'un artefact |
| Claude | «Software System» | Charge les skills, instructions et styles ; exécute hooks et plugins ; lit les serveurs MCP configurés | ← registre | Artefacts installés |
| GitHub | «Software System» | Héberge le dépôt, sert de source à la marketplace, exécute la CI | ↔ registre | Dépôt Git, résultats de CI |

Les quatre surfaces de Claude (`claude-code`, `claude-desktop`, `claude-ai`, `claude-api`) et ce
que chacune sait charger sont décrites dans [docs/user/surfaces.md](../../user/surfaces.md).

## 3.4 Contexte technique

| Interface | Protocole | Format | Authentification | Disponibilité attendue |
| --- | --- | --- | --- | --- |
| Marketplace de plugins | Commandes `claude plugin marketplace add` et `claude plugin install` | `marketplace.json`, `plugin.json` | Non déterminé | Non déterminé |
| Installation d'une skill | Copie de fichiers vers `~/.claude/skills/` | Dossier de skill | Aucune (poste local) | Hors ligne après clonage |
| Pipeline CI | GitHub Actions, sur `pull_request` et sur `push` vers `main` et `develop` | Workflow YAML | `permissions: contents: read`, aucun secret | Non déterminé |
| Validation locale | Exécution de scripts Python | Code de sortie 0 ou 1, `--json` | Aucune | Hors ligne |

### Traçabilité

| Élément | Preuve | Hypothèse | Question ouverte | Risque |
| --- | --- | --- | --- | --- |
| Frontière | [README.md](../../../README.md), [GEN-002](../adr/GEN-002-transversal-artifacts-only.md) | — | — | [R-06](../risks/register.md) |
| Marketplace | [.claude-plugin/marketplace.json](../../../.claude-plugin/marketplace.json), [README.md](../../../README.md) | — | Authentification et disponibilité du côté de GitHub : Non déterminé | — |
| CI | [validate.yml](../../../.github/workflows/validate.yml) | — | — | — |
