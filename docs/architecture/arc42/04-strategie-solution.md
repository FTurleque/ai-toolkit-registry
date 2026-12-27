# 4. Stratégie de solution

> **Version** : 1.0.0  
> **LastUpdate** : 2026-12-27  
> **But** : Exposer les principes, le style de décomposition et les mécanismes qui servent les objectifs qualité du registre, dont la règle de rangement des artefacts.

## 4.1 La règle de rangement

> **Le dossier dit le mécanisme, pas le sujet.**

Un outil de revue de code peut être une skill, un sous-agent, un plugin, ou les trois à la fois. Ce
qui décide de son emplacement n'est pas ce dont il parle, mais la façon dont il s'exécute :

| Question | Réponse | Dossier |
| --- | --- | --- |
| Claude lit du texte et change sa façon de travailler ? | skill | `skills/` |
| Du code s'exécute sur un événement, sans être appelé ? | hook | `hooks/` |
| C'est un paquet installable qui branche plusieurs composants ? | plugin | `plugins/` |
| C'est un assistant qui travaille à côté, dans son propre contexte ? | sous-agent | `agents/` |
| C'est un raccourci que l'utilisateur tape ? | commande | `commands/` |
| C'est le contexte qu'un dépôt donne à Claude au démarrage ? | instructions | `instructions/` |
| C'est le branchement d'outils externes ? | serveur MCP | `mcp/` |
| C'est une posture de réponse permanente ? | style de sortie | `output-styles/` |

Un artefact qui semble appartenir à deux dossiers est généralement deux artefacts. Le superviseur de
code en est l'exemple : son cœur est un hook, il embarque un sous-agent et une skill, et il est
distribué comme plugin — donc il vit dans `plugins/`, et ses composants vivent **avec lui**, pas
dispersés dans les dossiers correspondants.

Corollaire : les dossiers de premier niveau ne contiennent que des artefacts **autonomes**. Un
sous-agent livré par un plugin n'a rien à faire dans `agents/`.

Raisons et conséquences : [ARCH-001](../adr/ARCH-001-storage-by-mechanism.md).

## 4.2 Principes architecturaux

| # | Principe | Conséquence concrète | ADR |
| --- | --- | --- | --- |
| P-01 | Le dossier dit le mécanisme | Huit dossiers de type, un artefact par type et par dossier | [ARCH-001](../adr/ARCH-001-storage-by-mechanism.md) |
| P-02 | Un schéma unique et fermé, une seule source par artefact | Un `metadata.yaml` ou un front matter, jamais les deux ; `INDEX.md` généré | [ARCH-002](../adr/ARCH-002-single-metadata-schema.md) |
| P-03 | Ne cibler que Claude, sur des surfaces déclarées et vérifiées | `compatibility` énumère quatre valeurs ; la matrice ne porte que des coches vérifiées | [GEN-001](../adr/GEN-001-claude-only-declared-surfaces.md) |
| P-04 | Toolkit, pas gouvernance | Aucune configuration IA d'application dans `instructions/` | [GEN-002](../adr/GEN-002-transversal-artifacts-only.md) (proposée) |
| P-05 | Un artefact dit ses limites | Le `README.md` répond à quatre questions, dont les limites | [docs/developer/conventions.md](../../developer/conventions.md) |
| P-06 | Une seule source par décision d'architecture | Les ADR vivent dans `docs/architecture/adr/`, indexés en section 9 | [GEN-003](../adr/GEN-003-registre-adr-dans-arc42.md) (proposée) |

## 4.3 Style de décomposition

Décomposition **par mécanisme d'exécution**, un dossier de premier niveau par type d'artefact.
C'est le style que l'arborescence réelle porte : voir [section 5.1](05-vue-blocs.md). Il est vérifié
par `tools/validate.py` (cohérence entre `kind` et dossier) et non par une revue.

### Deux formes d'artefact

| Forme | Types concernés | Métadonnées |
| --- | --- | --- |
| **Dossier** | skill, plugin, hook, instructions, serveur MCP | `metadata.yaml` + `README.md` obligatoires |
| **Mono-fichier** | sous-agent, commande, style de sortie | front matter du fichier lui-même |

La forme mono-fichier existe parce que ces trois types *sont* un seul fichier Markdown à front
matter : leur imposer un `metadata.yaml` à côté créerait la même information à deux endroits, et le
fichier ne serait plus directement copiable vers `~/.claude/`.

Le nom de l'artefact est le nom du dossier, ou le nom du fichier sans extension. Le champ `name`
doit lui être égal — le validateur le vérifie.

### Catégories

Seul `skills/` est découpé par catégorie fonctionnelle, parce que c'est le dossier qui grossira le
plus : `skills/<catégorie>/<nom>/`. Le champ `category` des métadonnées doit être égal au nom du
dossier parent.

Les autres types sont à plat. Leur champ `category` reste renseigné — il sert au catalogue et à la
recherche — mais il n'influence pas le chemin.

Créer une catégorie de skill est permis : il suffit de créer le dossier et de l'ajouter au tableau
ci-dessous.

| Catégorie | Contenu |
| --- | --- |
| `development/` | développement logiciel : revue, génération, empaquetage |
| `documentation/` | rédaction et documentation technique |
| `refactoring/` | restructuration et amélioration de code existant |
| `testing/` | tests, couverture, qualité |
| `analysis/` | analyse de code, d'architecture, de données |
| `architecture/` | décisions d'architecture : ADR, leur audit, leur rédaction, leur contrôle |
| `infrastructure/` | poste de travail et environnement d'exécution : conteneurs, disques, WSL |

Une catégorie sans artefact n'existe pas dans l'arborescence : git ne versionne pas les dossiers
vides, et un `.gitkeep` par catégorie éventuelle serait du bruit. On crée la catégorie avec son
premier artefact.

## 4.4 Technologies structurantes

| Technologie | Version | Rôle architectural | Coût de sortie | ADR |
| --- | --- | --- | --- | --- |
| Python | 3.12 en CI ; minimale Non déterminée | Langage de l'outillage et des moteurs livrés dans certains artefacts | Non déterminé | — |
| PyYAML | Non déterminée | Lecture des métadonnées | Non déterminé | — |
| jsonschema (JSON Schema draft-07) | Non déterminée | Validation du schéma ; replié sur une validation réduite s'il est absent | Faible : repli prévu | [ARCH-002](../adr/ARCH-002-single-metadata-schema.md) |
| GitHub Actions | Actions épinglées par empreinte de commit dans `validate.yml` | Exécution de la CI | Non déterminé | — |
| Markdown, YAML, JSON | — | Formats de tous les artefacts | — | [ARCH-001](../adr/ARCH-001-storage-by-mechanism.md) |
| Mermaid (C4 et UML) | Non déterminée | Diagrammes de cette documentation | Faible : texte brut | — |
| Format d'ADR Archgate | CLI 0.61.0 : `archgate adr list` lit les cinq ADR du registre | Format des ADR ; aucun n'a de règle exécutable | Faible | [GEN-003](../adr/GEN-003-registre-adr-dans-arc42.md) |

## 4.5 Mécanismes par objectif qualité

| Objectif qualité (§1.4) | Mécanisme retenu | Où c'est implémenté | ADR |
| --- | --- | --- | --- |
| Cohérence vérifiable | Schéma fermé, validateur, index généré et contrôlé en CI | `schemas/artifact.schema.json`, `tools/validate.py`, `tools/generate_index.py`, `.github/workflows/validate.yml` | [ARCH-002](../adr/ARCH-002-single-metadata-schema.md) |
| Fidélité des promesses | Énumération des surfaces, statut d'artefact, matrice de compatibilité ; **vérité des coches : relecture de PR** | `compatibility` du schéma, `docs/user/surfaces.md` | [GEN-001](../adr/GEN-001-claude-only-declared-surfaces.md) |
| Portabilité et hygiène | Contrôles de chemins absolus locaux et de secrets reconnaissables | `tools/validate.py` | — |
| Sûreté des artefacts exécutants | Règle « aucun code dont l'effet n'est pas documenté dans son README » ; `README` de hook avec effets de bord, garde-fous et limites | `docs/developer/conventions.md`, `templates/hook-template/` | — |

> Un objectif qualité sans ligne dans ce tableau est un vœu, pas un objectif. Les quatre objectifs
> de la section 1.4 en ont une.

## 4.6 Ajouter un type d'artefact

Le jour où Claude Code introduit un mécanisme de plus :

1. Ajouter sa valeur à l'énumération `kind` de `schemas/artifact.schema.json`.
2. Ajouter son entrée dans le dictionnaire `KINDS` de `tools/validate.py` : dossier, forme
   (`dir` ou `file`), fichiers obligatoires.
3. Ajouter son libellé dans `KIND_LABEL` et `KIND_ORDER` de `tools/generate_index.py`.
4. Créer le dossier avec son `README.md`, et le gabarit dans `templates/`.
5. Ajouter la ligne correspondante au tableau du `README.md` racine et à la table de la section 4.1.
6. Lancer `python tools/validate.py --self-test` puis `python tools/validate.py`.

### Traçabilité

| Élément | Preuve | Hypothèse | Question ouverte | Risque |
| --- | --- | --- | --- | --- |
| Règle de rangement, formes, catégories | [ARCH-001](../adr/ARCH-001-storage-by-mechanism.md), arborescence réelle | — | Options écartées à l'époque : non consignées | [D-03](../risks/register.md) |
| Technologies | [validate.yml](../../../.github/workflows/validate.yml), [tools/README.md](../../../tools/README.md) | — | Versions minimales de Python et de PyYAML : Non déterminé | — |
| Procédure d'extension | `KINDS` dans `tools/validate.py` ; `KIND_LABEL` et `KIND_ORDER` dans `tools/generate_index.py` | — | — | — |
