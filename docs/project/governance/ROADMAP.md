# Feuille de route — AI Toolkit

Mise à jour : 27 décembre 2026 · Version publiée : 0.1.0 (2 juillet 2026)

## En bref

- **But** : réunir au même endroit les outils pour Claude réutilisables d'un projet à l'autre.
- **Où on en est** : le registre contient 16 skills, 2 plugins, 2 hooks et 4 connecteurs, tous vérifiés à chaque changement.
- **Prochaine étape** : finir les outils de pilotage des applications, puis publier une version.
- **Ce qui bloque** : deux skills attendent encore dans le dossier local du propriétaire.

## Vue d'ensemble

| Étape | Ce qu'elle apporte | État | Avancement |
|---|---|---|---|
| 1. Poser le registre | Une place et une fiche pour chaque outil | Livré | |
| 2. Contrôler la qualité | Un validateur, un index et une CI | Livré | |
| 3. Superviser le code | Un plugin qui relit le travail des assistants | Livré | |
| 4. Conduire des sprints (FURY) | Plusieurs changements réalisés et relus en parallèle | Livré | |
| 5. Piloter les applications | Tableaux, feuilles de route et temps de travail | En cours | 1 / 4 |
| 6. Fiabiliser les règles | Décisions confirmées et contrôles qui prouvent quelque chose | À décider | 0 / 4 |
| 7. Publier une version | Un point de repère stable depuis juillet | À faire | |

L'avancement compte les cases cochées dans le détail de l'étape.

```mermaid
flowchart LR
    acquis["Étapes 1 à 4<br/>Livrées"] --> pilotage["Étape 5 : piloter les applications<br/>En cours"]
    acquis --> regles["Étape 6 : fiabiliser les règles<br/>À décider"]
    pilotage --> version["Étape 7 : publier une version<br/>À faire"]
    regles --> version
    choix(["Décision n° 1"]) --> regles
```

## Prochaines actions

| Ordre | Action | Qui | Étape |
|---|---|---|---|
| 1 | Relire et fusionner le modèle de feuille de route (PR #86) | Propriétaire | 5 |
| 2 | Enregistrer dans Git les skills de tableaux et de temps de travail | Propriétaire | 5 |
| 3 | Accepter ou refuser les deux décisions en attente | Propriétaire | 6 |
| 4 | Préparer la version suivante | Assistant | 7 |

## Étapes en détail

Les étapes livrées sont repliées : un clic sur leur titre les ouvre.

<details>
<summary><strong>1. Poser le registre — Livré</strong></summary>

**Pourquoi** : les outils étaient recopiés d'un projet à l'autre et divergeaient.

- Un dossier par façon de s'exécuter, une fiche et un guide par outil.
- Plugins installables directement depuis le dépôt.
- Surfaces de Claude déclarées pour chaque outil.

**Détail** : [conventions](../../developer/conventions.md), [surfaces](../../user/surfaces.md), [installation](../../user/install.md).

</details>

<details>
<summary><strong>2. Contrôler la qualité — Livré</strong></summary>

**Pourquoi** : un outil mal décrit s'installe mal ou ne se déclenche pas.

- Validateur avec son propre test, index généré et contrôles à chaque demande de fusion.
- Architecture et décisions documentées.

**Limite connue** : aucun contrôle ne vérifie qu'un outil a vraiment été essayé sur une surface.

**Détail** : [contribuer](../../developer/contributing.md), [architecture](../../architecture/README.md).

</details>

<details>
<summary><strong>3. Superviser le code — Livré</strong></summary>

**Pourquoi** : relire ce que produit un assistant avec des règles constantes.

- Plugin de supervision, qui rend ses constats dans un rapport.

**Détail** : [plugin](../../../plugins/code-supervisor/README.md).

</details>

<details>
<summary><strong>4. Conduire des sprints (FURY) — Livré</strong></summary>

**Pourquoi** : préparer les décisions en une fois, puis avancer sur plusieurs changements sans attendre.

- Préparation groupée, réalisation en parallèle et relecture par un autre agent.
- Suivi lisible et ressources Docker nettoyées.

**Limite connue** : le plugin est encore présenté comme un prototype.

**Détail** : [plugin](../../../plugins/fury/README.md), [étude](../research/fury/README.md).

</details>

### 5. Piloter les applications — En cours

**Pourquoi** : suivre dix applications demande la même présentation partout.

**Fait**

- [x] Modèle commun de feuille de route, avec son contrôle et sa page dépliable

**Reste**

- [ ] Enregistrer le skill des tableaux Kanban et Qualité
- [ ] Enregistrer le skill de mesure du temps de travail
- [ ] Ranger la documentation de ce dépôt selon le modèle commun

**Terminée quand** : les trois outils sont sur `main` et ce dépôt suit son propre modèle.

**Dépend de** : l'enregistrement des skills par le propriétaire.

**Détail** : [skill de documentation](../../../skills/architecture/setup-app-documentation/README.md).

### 6. Fiabiliser les règles — À décider

**Pourquoi** : certaines règles sont appliquées sans être acceptées ni vérifiées.

**Reste**

- [ ] Accepter ou refuser GEN-002 (outils transverses seulement) et GEN-003 (architecture en arc42)
- [ ] Écrire de vraies règles de contrôle pour les décisions
- [ ] Confirmer l'ordre des objectifs de qualité
- [ ] Vérifier que la CI bloque bien une fusion en échec

**Terminée quand** : chaque décision est tranchée et le contrôle associé peut échouer.

**Dépend de** : décision n° 1.

**Détail** : [risques et dette](../../architecture/risks/register.md).

### 7. Publier une version — À faire

**Pourquoi** : tout le travail depuis juillet est noté « non publié ».

**Reste**

- [ ] Choisir le numéro
- [ ] Clore la partie « Non publié » du journal
- [ ] Poser le tag et publier la version

**Terminée quand** : une version récente est visible sur GitHub.

**Dépend de** : l'étape 5.

**Détail** : [journal des changements](../../../CHANGELOG.md).

## Décisions attendues

| N° | Décision du propriétaire | Ce qu'elle débloque | Sans réponse |
|---|---|---|---|
| 1 | Accepter ou refuser GEN-002 et GEN-003 | L'étape 6 | Les règles restent des propositions |
| 2 | Enregistrer les deux skills de pilotage | L'étape 5 | Ils n'existent que sur le poste |

## Risques

| Risque | Effet possible | Ce qui est prévu |
|---|---|---|
| Surface déclarée à tort (R-01) | Un outil ne marche pas là où il est annoncé | Relecture de chaque changement |
| Contrôle des décisions vide (R-05) | Un résultat vert ne prouve rien | Étape 6 |
| Secret d'un format inconnu (R-03) | Il passe le contrôle automatique | Relecture et variables d'environnement |
| Un seul mainteneur (R-07) | Une erreur de réglage passe inaperçue | Vérifier la protection de la branche |

## Hors périmètre

- La configuration propre à une application : elle vit dans son dépôt.
- D'autres assistants que Claude.
- Un cadre de gouvernance commun à tous les projets.

## Livré

| Date | Résultat |
|---|---|
| 2 janvier 2027 | FURY 0.8.1 |
| 2 janvier 2027 | FURY 0.8.0 |
| 27 décembre 2026 | FURY 0.7.1 |
| 19 décembre 2026 | Première version de FURY |
| 18 décembre 2026 | Architecture documentée et mesure d'usage des skills |
| 2 juillet 2026 | Version 0.1.0 |

## Améliorations envisagées

Ce qui marche déjà et pourrait marcher mieux. Rien n'est engagé ni daté.

| Amélioration | Ce qu'elle change | Condition de départ | Origine |
|---|---|---|---|
| Valider les plugins dans la CI | Une erreur se voit avant la fusion | Aucune | [Projet](../../architecture/risks/register.md) |
| Statuer sur le connecteur JetBrains | Il est encore à l'état de brouillon (D-01) | Un essai réel | [Projet](../../architecture/risks/register.md) |
| Rejouer l'exemple du hook RTK | Un exemple fait avec la version actuelle (D-02) | Aucune | [Projet](../../architecture/risks/register.md) |
| Essayer le hook d'usage sous Windows | Confirmer sa forme d'installation (R-08) | Un poste Windows | [Projet](../../architecture/risks/register.md) |

## Idées de fonctionnalités

Ce que l'application ne fait pas encore. Une idée retenue devient une étape.

| Idée | Intérêt | Condition de départ | Origine |
|---|---|---|---|
| Installer tous les types d'outils par commande | Plus de copie à la main | Accord du propriétaire | Proposition |
| Bilan d'usage des skills | Retirer ceux qui ne servent pas | Données du hook d'usage | Proposition |

**Origine** : « Projet » vient d'un document du dépôt ; « Proposition » est une suggestion de l'assistant, que le propriétaire n'a pas encore examinée.
