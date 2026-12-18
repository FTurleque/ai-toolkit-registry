# 12. Glossaire

> **Version** : 1.0.0  
> **LastUpdate** : 2026-12-18  
> **But** : Fixer le vocabulaire employé dans toute la documentation d'architecture du registre.

## Termes métier

| Terme | Définition | Ne pas confondre avec |
| --- | --- | --- |
| Artefact | Un élément versionné du registre : skill, plugin, sous-agent, commande, hook, instructions, serveur MCP ou style de sortie | Un fichier quelconque du dépôt |
| Mécanisme | La façon dont un artefact s'exécute ou est chargé ; il décide du dossier | Le sujet dont l'artefact parle |
| Surface | Un endroit où Claude s'exécute : `claude-code`, `claude-desktop`, `claude-ai`, `claude-api` | Un assistant autre que Claude |
| Skill | Fichier d'instructions que Claude charge quand la tâche s'y prête | Un sous-agent, qui travaille à côté dans son propre contexte |
| Hook | Code exécuté à un événement de session, sans être appelé | Une skill, qui est du texte |
| Plugin | Paquet installable qui branche plusieurs composants sur Claude Code | Un artefact autonome |
| Marketplace | Déclaration des plugins du dépôt dans `.claude-plugin/marketplace.json` | Le dépôt lui-même |
| Toolkit | Registre d'artefacts transverses, par opposition à un cadre de gouvernance | Une configuration IA d'application |

## Termes techniques

| Terme | Définition | Où il apparaît |
| --- | --- | --- |
| Métadonnées | Jeu de champs commun à tous les types, validé par le schéma | [Section 8.3](08-concepts-transverses.md) |
| Forme dossier / mono-fichier | Un artefact est un dossier avec `metadata.yaml`, ou un seul fichier Markdown à front matter | [Section 4.3](04-strategie-solution.md) |
| Validateur | `tools/validate.py` | [Section 5.2](05-vue-blocs.md) |
| Index | `INDEX.md`, généré, jamais édité à la main | [Section 5.2](05-vue-blocs.md) |
| ADR | Architecture Decision Record : une décision, ses raisons et ses conséquences | [Section 9](09-decisions.md) |
| Archgate | Outil dont le registre d'ADR utilise le format ; aucune règle exécutable n'est définie ici | [Section 8.13](08-concepts-transverses.md) |
| arc42 | Gabarit de documentation d'architecture en douze sections | [README](../README.md) |
| C4 | Modèle de vues d'architecture : contexte, conteneurs, composants, code | [Section 3.2](03-contexte-perimetre.md) |
| Conteneur (C4) | Dans ce dépôt : un bloc cohérent de contenu, sans runtime | [Section 5.2](05-vue-blocs.md) |

## Acronymes

| Acronyme | Développé | Signification dans ce système |
| --- | --- | --- |
| ADR | Architecture Decision Record | Un fichier de `docs/architecture/adr/` |
| CI | Intégration continue | Le workflow `validate` de GitHub Actions |
| MCP | Model Context Protocol | Serveurs d'outils externes branchés sur Claude |
| SemVer | Semantic Versioning | Version de chaque artefact |
| RTK | Rust Token Killer | Outil tiers dont le hook `rtk` condense les sorties de commandes |

> Un terme défini ici est employé tel quel dans les autres sections.
