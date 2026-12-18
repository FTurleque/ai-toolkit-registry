# 9. Décisions d'architecture

> **Version** : 1.0.0  
> **LastUpdate** : 2026-12-18  
> **But** : Indexer les décisions d'architecture tracées et leurs relations de remplacement.

Index seul, et seul index : le contenu d'un ADR vit dans [`../adr/`](../adr/), jamais recopié ici, et
ce dossier ne contient pas d'autre index. `.archgate/config.json` désigne ce dossier par
`paths.adrs`.

| ID | Titre | Domaine | Statut | Date | Remplace | Remplacée par |
| --- | --- | --- | --- | --- | --- | --- |
| [ARCH-001](../adr/ARCH-001-storage-by-mechanism.md) | Ranger les artefacts par mécanisme, pas par sujet | architecture | Acceptée | 2026-10-10 | — | — |
| [ARCH-002](../adr/ARCH-002-single-metadata-schema.md) | Un schéma de métadonnées unique et fermé, une seule source par artefact | architecture | Acceptée | 2026-10-10 | — | — |
| [GEN-001](../adr/GEN-001-claude-only-declared-surfaces.md) | Ne cibler que Claude, sur des surfaces déclarées et vérifiées | general | Acceptée | 2026-10-10 | — | — |
| [GEN-002](../adr/GEN-002-transversal-artifacts-only.md) | Ne contenir que des artefacts transverses, jamais la configuration IA d'une application | general | Proposée | 2026-10-22 | — | — |
| [GEN-003](../adr/GEN-003-registre-adr-dans-arc42.md) | Tenir la documentation d'architecture en arc42 et le registre d'ADR dans `docs/architecture/` | general | Proposée | 2026-12-18 | — | — |

ARCH-001 fonde la règle de rangement ([section 4.1](04-strategie-solution.md)). ARCH-002 fonde le
schéma unique ([section 8.3](08-concepts-transverses.md)). GEN-001 fonde les surfaces déclarées.
GEN-002 et GEN-003 attendent l'acceptation du mainteneur.

Un ADR ne se crée que pour une décision durable, coûteuse à inverser et non déjà couverte : la
politique est dans `skills/architecture/adr-policy/resources/policy.md`. Aucun ADR n'a de règle
exécutable : leurs contraintes sont vérifiées par `tools/validate.py` ou à la relecture.

## Statuts

`Proposée` · `Acceptée` · `Rejetée` · `Remplacée` · `Dépréciée`. Seul le mainteneur accepte ou remplace
un ADR.

## Décisions à tracer

| Sujet | Pourquoi un ADR est nécessaire | Qui décide |
| --- | --- | --- |
| Le ciblage de Claude seul est-il définitif ou provisoire ? | [GEN-001](../adr/GEN-001-claude-only-declared-surfaces.md) laisse la question ouverte ; ajouter une surface ou un assistant change l'énumération du schéma et toute la matrice | Mainteneur |
| La CI verte conditionne-t-elle la fusion ? | La protection de branche est Non déterminée ; les scénarios [QS-01](../quality/scenarios.md#qs-01) et [QS-04](../quality/scenarios.md#qs-04) en dépendent | Mainteneur |

### Traçabilité

| Élément | Preuve | Hypothèse | Question ouverte | Risque |
| --- | --- | --- | --- | --- |
| Index | Fichiers de [`../adr/`](../adr/) | — | — | [R-06](../risks/register.md) |
| Dates | Champ « Statut » de chaque ADR | La date de GEN-003 est celle de sa rédaction | — | — |
