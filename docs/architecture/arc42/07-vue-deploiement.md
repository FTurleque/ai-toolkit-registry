# 7. Vue de déploiement

> **Version** : 1.0.0  
> **LastUpdate** : 2026-12-27  
> **But** : Décrire où le registre est hébergé, où ses contrôles s'exécutent et où ses artefacts sont consommés.

## 7.1 Environnements

| Environnement | Usage | Données | Accès | Différences avec la production |
| --- | --- | --- | --- | --- |
| Dépôt GitHub | Source de vérité des artefacts ; source de la marketplace | Dépôt Git | Non déterminé | C'est la production : il n'y a pas d'autre environnement du registre |
| Runner de CI | Exécution des contrôles | Copie du dépôt, sans secret (`contents: read`) | GitHub Actions | Éphémère |
| Poste du mainteneur | Écriture et validation locales ; `.claude/` du dépôt | Clone du dépôt | Local | Peut porter des hooks ou une télémétrie propres au poste, hors dépôt |
| Poste du consommateur | Installation d'artefacts dans `~/.claude/` ou dans un projet | Copies d'artefacts | Local | Les copies divergent du dépôt tant qu'elles ne sont pas réinstallées |

## 7.2 Infrastructure de production

**Type** : `C4Deployment`  
**Portée** : hébergement du dépôt, exécution de la CI et consommation locale

```mermaid
C4Deployment
    title Diagramme de déploiement — AI Toolkit Registry

    Deployment_Node(github, "GitHub", "Plateforme d'hébergement") {
        Deployment_Node(depot, "Dépôt FTurleque/ai-toolkit-registry", "Git") {
            Container(artefacts, "Artefacts", "Markdown, YAML, JSON, Python", "Les huit types d'artefacts")
            Container(marketplace, "Marketplace", "JSON", "Déclare les plugins du dépôt")
            Container(index, "Index", "Markdown généré", "Catalogue de tous les artefacts")
        }
        Deployment_Node(runner, "Runner ubuntu-24.04", "GitHub Actions, Python 3.12") {
            Container(ci, "Pipeline CI", "GitHub Actions", "Rejoue les contrôles")
            Container(outillage, "Outillage", "Python", "Valide, indexe")
        }
    }

    Deployment_Node(poste, "Poste du consommateur", "Machine locale") {
        Deployment_Node(claudeDir, "~/.claude/", "Dossier de configuration de Claude") {
            Container(installes, "Artefacts installés", "Copies de fichiers", "Skills, hooks, agents, commandes, styles copiés")
        }
    }

    Rel(ci, outillage, "Exécute")
    Rel(installes, artefacts, "Est copié depuis", "git clone ou claude plugin install")
```

## 7.3 Nœuds

| Nœud | Stéréotype | Contient | Ressources | Zone réseau |
| --- | --- | --- | --- | --- |
| GitHub | «node» | Dépôt, marketplace, Actions | Non déterminé | Internet |
| Runner ubuntu-24.04 | «node» | Pipeline CI, outillage | Non déterminé | Géré par GitHub |
| Poste du consommateur | «node» | `~/.claude/` et les projets locaux | Non déterminé | Local |

## 7.4 Protocoles et flux réseau

| Source | Destination | Protocole | Port | Chiffré | Authentifié |
| --- | --- | --- | --- | --- | --- |
| Poste du consommateur | GitHub | Git ou commandes `claude plugin` | Non déterminé | Non déterminé | Non déterminé |
| GitHub | Runner | Déclenchement `pull_request` et `push` vers `main`, `develop` | — | — | — |

Après clonage, l'outillage fonctionne hors ligne : `tools/` n'importe aucun module réseau et
`install_skill.py` n'appelle que des commandes `git` locales (`ls-files`, `rev-parse`). Seule
l'installation d'un plugin par la marketplace contacte GitHub.

## 7.5 Déploiement et rollback

| | |
| --- | --- |
| **Artefact déployé** | Le dépôt Git ; pour un plugin, l'installation par la marketplace ; pour une skill, une copie locale |
| **Procédure** | Pull request, CI verte, fusion. Les consommateurs récupèrent la nouvelle version en réinstallant |
| **Interruption de service** | Aucune : il n'y a pas de service |
| **Rollback** | Revert Git côté dépôt. Côté consommateur, réinstaller la version voulue |
| **Migration de données réversible ?** | Non applicable : aucune donnée métier. Renommer un artefact publié suit les règles de [docs/developer/conventions.md](../../developer/conventions.md) (`replaces`, changelog, version majeure si l'installation casse) |

### Traçabilité

| Élément | Preuve | Hypothèse | Question ouverte | Risque |
| --- | --- | --- | --- | --- |
| Runner et Python | [validate.yml](../../../.github/workflows/validate.yml) | — | — | — |
| Marketplace | [README.md](../../../README.md), section « Installer quelque chose depuis ce dépôt » | — | Authentification, port, chiffrement : Non déterminé | — |
| Poste du mainteneur | — | Le poste du mainteneur porte des réglages hors dépôt | Lesquels ? Non documenté dans le dépôt | — |
