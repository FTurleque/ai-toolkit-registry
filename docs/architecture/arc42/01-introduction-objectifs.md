# 1. Introduction et objectifs

> **Version** : 1.0.0  
> **LastUpdate** : 2026-12-27  
> **But** : Présenter la mission du registre, ses parties prenantes et ses objectifs qualité priorisés.

## 1.1 Résumé du système

AI Toolkit Registry est un registre versionné de ce qui outille Claude au quotidien : skills,
plugins, sous-agents, commandes, hooks, instructions de projet, serveurs MCP et styles de sortie.
Chaque artefact vit dans le dossier de son type, déclare ses métadonnées dans un schéma unique et
fermé, et les surfaces Claude sur lesquelles il fonctionne. Le dépôt est aussi une marketplace de
plugins pour Claude Code. Un outillage Python valide le tout et génère le catalogue `INDEX.md`.

Source : [README.md](../../../README.md), sections « Le principe » et « Portée : Claude ».

## 1.2 Objectifs métier

| # | Objectif | Origine | Vérifiable par |
| --- | --- | --- | --- |
| O-01 | Offrir un endroit unique où retrouver, installer et versionner les artefacts qui outillent Claude | [README.md](../../../README.md) | `INDEX.md` à jour (`python tools/generate_index.py --check`) |
| O-02 | Dire sans ambiguïté ce qu'un artefact fait et où il fonctionne | [GEN-001](../adr/GEN-001-claude-only-declared-surfaces.md) | Matrice de [docs/user/surfaces.md](../../user/surfaces.md) |
| O-03 | Ne contenir que des artefacts réutilisables par plusieurs projets | [GEN-002](../adr/GEN-002-transversal-artifacts-only.md) (proposée) | Relecture de PR |
| O-04 | Rendre un artefact installable sans connaître le dépôt | [docs/user/install.md](../../user/install.md) | Section « Vérifier qu'une installation a pris » |

## 1.3 Parties prenantes

| Partie prenante | Rôle | Attente vis-à-vis de l'architecture |
| --- | --- | --- |
| Mainteneur (Fabrice Turleque) | Auteur, relecteur, décideur des ADR | Rangement sans ambiguïté ; contrôles automatiques ; peu de dépendances |
| Consommateur | Développeur qui installe un artefact dans ses projets ou dans `~/.claude/` | Installation décrite par type et par surface ; limites dites |
| Claude | Lecteur des skills, des instructions et des styles ; exécutant des hooks et des plugins | Fichiers aux formats que Claude Code et ses surfaces savent charger |
| CI GitHub Actions | Rejoue les contrôles à chaque PR et à chaque push sur `main` et `develop` | Commandes déterministes, sans secret |

## 1.4 Objectifs qualité priorisés

> **Hypothèse à valider** : l'ordre ci-dessous est celui du rédacteur, déduit du poids que les
> conventions et les ADR accordent à chaque exigence. Il n'est écrit nulle part dans le dépôt ; le
> mainteneur l'arbitre.

| Rang | Qualité | Motivation | Scénario de référence |
| --- | --- | --- | --- |
| 1 | Cohérence vérifiable | Huit types d'artefacts doivent rester interchangeables pour l'outillage : un schéma, un validateur, un index | [QS-01](../quality/scenarios.md#qs-01), [QS-02](../quality/scenarios.md#qs-02) |
| 2 | Fidélité des promesses | Une surface ou un statut déclaré qui ne correspond pas à la réalité trompe le consommateur | [QS-06](../quality/scenarios.md#qs-06) |
| 3 | Portabilité et hygiène | Un artefact avec un chemin de poste ou un secret est inutilisable ou dangereux pour autrui | [QS-04](../quality/scenarios.md#qs-04) |
| 4 | Sûreté des artefacts exécutants | Un hook s'exécute sans être appelé : son effet doit être documenté et ne pas bloquer la session | [QS-03](../quality/scenarios.md#qs-03) |

> Chaque qualité listée a un mécanisme en [section 4.5](04-strategie-solution.md) et un scénario
> mesurable en [section 10](10-exigences-qualite.md).

### Traçabilité

| Élément | Preuve | Hypothèse | Question ouverte | Risque |
| --- | --- | --- | --- | --- |
| Mission | [README.md](../../../README.md) | — | — | — |
| Parties prenantes | [validate.yml](../../../.github/workflows/validate.yml), ADR | Le consommateur est un développeur ; aucun profil d'utilisateur n'est écrit dans le dépôt | Y a-t-il d'autres consommateurs que le mainteneur ? | — |
| Priorité des qualités | Poids des ADR et des conventions | Ordre du rédacteur | Le mainteneur confirme-t-il cet ordre ? | [R-04](../risks/register.md) |
