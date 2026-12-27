# Gabarit — feuille de route

À copier dans `docs/project/governance/ROADMAP.md`. Règles d'écriture : `../roadmap.md`. Tout ce qui
suit la ligne `---8<---` est le contenu du fichier.

---8<---

# Feuille de route — {application}

Mise à jour : {date} · Version publiée : {version, ou « aucune »}

## En bref

- **But** : {ce que l'application apporte, en une phrase}
- **Où on en est** : {ce qui marche aujourd'hui, et ce qui manque}
- **Prochaine étape** : {un résultat visible}
- **Ce qui bloque** : {décision, accès, matériel ; ou « rien »}

## Vue d'ensemble

| Étape | Ce qu'elle apporte | État | Avancement |
|---|---|---|---|
| 1. {nom courant} ({code}) | {résultat pour l'utilisateur} | Livré | {3 / 3} |
| 2. {nom courant} | {résultat pour l'utilisateur} | En cours | {4 / 9} |

L'avancement compte {la source du compte}.

```mermaid
flowchart LR
    decision(["{décision ou accès attendu}"]) --> etape2["Étape 2 : {nom}<br/>En cours"]
    etape1["Étape 1 : {nom}<br/>Livré"] --> etape2
```

## Prochaines actions

| Ordre | Action | Qui | Étape |
|---|---|---|---|
| 1 | {action concrète} | {propriétaire ou assistant} | 2 |

## Étapes en détail

Les étapes livrées sont repliées : un clic sur leur titre les ouvre.

<details>
<summary><strong>1. {nom courant} ({code}) — Livré</strong></summary>

**Pourquoi** : {le besoin}

- {ce que l'utilisateur peut faire}
- {ce que l'utilisateur peut faire}

**Limite connue** : {ce qui n'est pas prouvé ou pas couvert ; sinon, retirer la ligne}

**Détail** : {liens vers les fiches et les preuves}

</details>

### 2. {nom courant} — En cours

**Pourquoi** : {le besoin}

**Fait**

- {capacité déjà en place}

**Reste**

- [ ] {résultat à obtenir}
- [ ] {résultat à obtenir}

**Terminée quand** : {un résultat que l'on peut constater}

**Dépend de** : {décision n° 1, un accès, une autre étape ; ou « rien »}

**Détail** : {lien vers le changement, lien vers la fiche}

## Décisions attendues

| N° | Décision ou action du propriétaire | Ce qu'elle débloque | Sans réponse |
|---|---|---|---|
| 1 | {ce qu'il doit trancher} | {étape ou travail} | {ce qui reste en l'état} |

## Risques

| Risque | Effet possible | Ce qui est prévu |
|---|---|---|
| {risque, en langage courant} ({code}) | {conséquence pour l'utilisateur} | {parade, ou « rien à ce jour »} |

## Hors périmètre

- {ce que l'application ne fera pas}

## Livré

| Date | Résultat |
|---|---|
| {date} | {ce que l'utilisateur peut faire} |

## Améliorations envisagées

Ce qui marche déjà et pourrait marcher mieux. Rien n'est engagé ni daté.

| Amélioration | Ce qu'elle change | Condition de départ | Origine |
|---|---|---|---|
| {nom} | {limite actuelle ou gain} | {ce qui permet de commencer} | {Projet, avec un lien ; ou Proposition} |

## Idées de fonctionnalités

Ce que l'application ne fait pas encore. Une idée retenue devient une étape.

| Idée | Intérêt | Condition de départ | Origine |
|---|---|---|---|
| {nom} | {raison} | {ce qui permet de commencer} | {Projet, avec un lien ; ou Proposition} |

**Origine** : « Projet » vient d'un document du dépôt ; « Proposition » est une suggestion de l'assistant, que
le propriétaire n'a pas encore examinée.
