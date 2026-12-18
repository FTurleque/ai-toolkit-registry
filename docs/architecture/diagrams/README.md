# Diagrammes Mermaid — AI Toolkit Registry

Les diagrammes sont intégrés dans les sections arc42 qui les utilisent, en blocs ` ```mermaid `. Un
diagramme n'est placé ici, dans un fichier `.mmd`, que s'il est réutilisé par plusieurs sections.
Aucun diagramme autonome n'existe aujourd'hui.

## Index par section

| Diagramme | Section | Type | Portée |
| --- | --- | --- | --- |
| Contexte | [§3.2](../arc42/03-contexte-perimetre.md) | `C4Context` | Registre et environnement immédiat |
| Conteneurs | [§5.2](../arc42/05-vue-blocs.md) | `C4Container` | Blocs du dépôt |
| Ajout d'un artefact | [§6.1](../arc42/06-vue-execution.md) | `sequenceDiagram` | Scénario nominal |
| Artefact refusé | [§6.2](../arc42/06-vue-execution.md) | `sequenceDiagram` | Scénario d'erreur |
| Installation d'une skill | [§6.3](../arc42/06-vue-execution.md) | `sequenceDiagram` | Scénario d'exploitation |
| Déploiement | [§7.2](../arc42/07-vue-deploiement.md) | `C4Deployment` | Hébergement, CI et consommation |

## Conventions

- Les noms d'éléments sont identiques d'une section à l'autre : `Mainteneur`, `Consommateur`,
  `Artefacts`, `Gabarits`, `Outillage`, `Index`, `Pipeline CI`.
- Un type de diagramme par vue ; aucun mélange de niveaux C4 sur un même diagramme.
- Chaque relation est libellée par un verbe ; le protocole est indiqué quand il compte.

## Règle d'évolution

Tout changement de bloc ou de frontière est reporté dans le même changement, dans cet ordre : le
code ou les fichiers concernés, les sections arc42, les diagrammes, l'index ci-dessus.
