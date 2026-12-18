# Architecture — AI Toolkit Registry

> **Version** : 1.0.0  
> **LastUpdate** : 2026-12-18  
> **But** : Servir de point d'entrée à la documentation d'architecture arc42 du registre.

Documentation structurée selon [arc42](https://arc42.org/overview), vues en [C4](https://c4model.com/)
et UML Mermaid, décisions tracées en ADR. Elle décrit un **dépôt de contenu** (des artefacts pour
Claude, un schéma, un outillage de validation), pas un service qui tourne : les sections 6 et 7
décrivent donc des chaînes de travail et des lieux d'hébergement, pas un runtime.

## Par où commencer

| Vous voulez | Lisez |
| --- | --- |
| Comprendre à quoi sert le registre | [1. Introduction et objectifs](arc42/01-introduction-objectifs.md) |
| Connaître ce qui est imposé | [2. Contraintes](arc42/02-contraintes.md) |
| Savoir avec quoi il dialogue | [3. Contexte et périmètre](arc42/03-contexte-perimetre.md) |
| Savoir où ranger un artefact | [4. Stratégie de solution](arc42/04-strategie-solution.md), section « La règle de rangement » |
| Voir l'arborescence et le rôle de chaque dossier | [5. Vue des blocs](arc42/05-vue-blocs.md) |
| Suivre l'ajout d'un artefact ou une installation | [6. Vue d'exécution](arc42/06-vue-execution.md) |
| Savoir où le registre est hébergé et consommé | [7. Vue de déploiement](arc42/07-vue-deploiement.md) |
| Retrouver un mécanisme commun | [8. Concepts transverses](arc42/08-concepts-transverses.md) |
| Savoir pourquoi un choix est fait | [9. Décisions](arc42/09-decisions.md) |
| Connaître les qualités attendues | [10. Exigences qualité](arc42/10-exigences-qualite.md) et [scénarios](quality/scenarios.md) |
| Voir ce qui peut mal tourner | [11. Risques et dette](arc42/11-risques-dette.md) et [registre](risks/register.md) |
| Comprendre un terme | [12. Glossaire](arc42/12-glossaire.md) |

## Sommaire arc42

1. [Introduction et objectifs](arc42/01-introduction-objectifs.md)
2. [Contraintes](arc42/02-contraintes.md)
3. [Contexte et périmètre](arc42/03-contexte-perimetre.md)
4. [Stratégie de solution](arc42/04-strategie-solution.md)
5. [Vue des blocs de construction](arc42/05-vue-blocs.md)
6. [Vue d'exécution](arc42/06-vue-execution.md)
7. [Vue de déploiement](arc42/07-vue-deploiement.md)
8. [Concepts transverses](arc42/08-concepts-transverses.md)
9. [Décisions](arc42/09-decisions.md)
10. [Exigences qualité](arc42/10-exigences-qualite.md)
11. [Risques et dette technique](arc42/11-risques-dette.md)
12. [Glossaire](arc42/12-glossaire.md)

## Annexes

- [Registre d'ADR](adr/) : les décisions, au format Archgate. Index : [section 9](arc42/09-decisions.md).
- [Scénarios qualité](quality/scenarios.md)
- [Registre des risques](risks/register.md)
- [Diagrammes](diagrams/README.md)

## Niveau de preuve

- **Existant** : vérifiable dans ce dépôt, avec le fichier source cité.
- **Hypothèse à valider** : non confirmé ; la preuve nécessaire est indiquée.
- **Non déterminé** : information absente du dépôt. Aucune valeur plausible n'est inventée.

## Rendu des diagrammes

Mermaid classe les diagrammes `C4*` comme expérimentaux : leur rendu dépend de la version de Mermaid
du visualiseur. Le rendu dans GitHub reste à constater au premier affichage de ces pages. En cas
d'échec, le signaler et trancher explicitement, plutôt que de remplacer un diagramme par une autre
notation.

## Règles de mise à jour

Toute évolution d'architecture met à jour cette documentation dans le même changement. La règle
complète (déclencheurs, critères d'ADR, règles de diagrammes, règles de vérité) est dans
`.claude/rules/arc42-architecture.md`. Les contrôles automatiques du dépôt sont ceux de
`python tools/validate.py` ; aucun ADR n'a de règle Archgate exécutable (voir
[section 8.13](arc42/08-concepts-transverses.md)).

Deux emplacements d'ADR ne coexistent pas : le registre est `docs/architecture/adr/`, que
`.archgate/config.json` désigne par `paths.adrs` ([GEN-003](adr/GEN-003-registre-adr-dans-arc42.md)).
