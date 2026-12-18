# Gabarit d'ADR

Repli quand le projet n'impose pas son propre format. S'il en a un (gabarit, ADR existants, schéma d'outil), c'est lui qu'on suit, en y faisant entrer les rubriques ci-dessous.

## Choisir le niveau après le filtre de pertinence

Une seule décision par document. Appliquer d'abord [la politique](../policy.md). Une convention locale, une tâche ou l'application d'un choix déjà couvert ne justifie aucun nouveau fichier. Pour une amélioration, conserver l'identifiant et le format du document existant.

| Niveau | Quand le choisir | Exemple fictif |
|---|---|---|
| [Light](adr-light.md) | Impact durable circonscrit, retour simple, arbitrage court | Fixer l'ordre stable d'un export consommé par un partenaire |
| [Standard](adr-standard.md) | Plusieurs modules ou alternatives avec un compromis à expliquer | [Isoler le stockage derrière une interface](example-storage.md) |
| [Extended](adr-extended.md) | Migration difficile à inverser, risque majeur ou engagement transverse coûteux | Changer le format persistant des identifiants de plusieurs services |

Le risque prime sur le nombre de modules. Choisir le niveau le plus court qui explique le choix. Viser respectivement 1, 2–3 ou 4–8 pages au maximum, sans remplir artificiellement. Lier les études longues. Un diagramme Mermaid n'est utile que s'il éclaire une frontière, une interaction ou une migration.

## Mode d'emploi

1. Copier le modèle du niveau choisi hors du dossier des ressources. Respecter le registre et les domaines du projet. Les modèles sont prêts à compléter pour Archgate. Pour du Markdown simple, reprendre la variante ci-dessous et y reporter les rubriques du niveau choisi sous les titres français.
2. Remplacer les indications entre chevrons, vérifier l'unicité de l'identifiant et supprimer les références sans objet. Distinguer proposition, fait observé et hypothèse. Documenter les limites des contrôles.
3. Vérifier le statut, les liens et l'entrée arc42 §9 si elle existe. Tester chaque règle sur un cas conforme et un cas en infraction. Une règle envisagée reste hors des contrôles actifs.

Cette adaptation de [MADR](https://adr.github.io/madr/) conserve les rubriques du [schéma Archgate](https://cli.archgate.dev/reference/adr-schema/) et renvoie à [arc42 §9](https://docs.arc42.org/section-9/) pour l'index. Les trois niveaux sont une convention du registre.


## Rubriques attendues, quel que soit le format

| Rubrique | Contenu |
|---|---|
| Identité | identifiant stable, titre, statut, date, responsables |
| Contexte | problème concret, contraintes déterminantes |
| Décision | choix, périmètre (tous les modules concernés), limites |
| Alternatives | options réellement envisagées, ou analyse datée d'aujourd'hui et présentée comme telle |
| Conséquences | bénéfices, coûts, compromis acceptés |
| Vérification | contrôles automatisés existants, commande, part laissée à la revue humaine |
| Traçabilité | changement OpenSpec, PR, vues arc42, ADR remplacé ou remplaçant |

## Variante Archgate

Fichier `<registre>/<ID>-<slug>.md`, où `<registre>` est `paths.adrs` de `.archgate/config.json` (`docs/architecture/adr/` dans un projet arc42), à défaut `.archgate/adrs/`. Les intitulés de section restent ceux de l'outil ; le contenu est rédigé dans la langue du projet. Le schéma n'a pas de champ de statut : il s'écrit en tête de la décision.

Voir les trois modèles ci-dessus. Ajouter `files` uniquement avec des motifs vérifiés.

`rules: true` seulement quand le fichier `<ID>-<slug>.rules.ts` existe et a été éprouvé.

## Variante Markdown simple

Pour un registre de type `docs/adr/NNNN-titre.md`.

```markdown
# <NNNN>. <titre>

- Statut : proposé
- Date : <date>
- Responsables : <…>
- Remplace : <lien> · Remplacé par : <lien>

## Contexte

## Décision

Périmètre : <modules>.

## Alternatives

## Conséquences

## Vérification

| Contrainte | Contrôle | Commande | Couverture |
|---|---|---|---|
| <…> | <test, règle ou « revue humaine »> | `<commande>` | <modules couverts / non couverts> |

## Traçabilité
```

## Remplacer une décision acceptée

1. Nouvel ADR au statut *proposé*, avec « Remplace : <ancien> ».
2. L'ancien ADR **reste**. Une fois le remplacement accepté par une personne, son statut devient *remplacé* et il reçoit « Remplacé par : <nouveau> ». Son texte n'est pas réécrit.
3. L'index (arc42 §9) reflète les deux statuts.
