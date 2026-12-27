# 2. Contraintes

> **Version** : 1.0.0  
> **LastUpdate** : 2026-12-27  
> **But** : Recenser ce qui limite les choix d'architecture et distinguer l'imposé du préféré.

> **Nature** : `Imposée` = vérifiée par un contrôle automatique ou portée par un ADR accepté ;
> une dérogation demande un arbitrage du mainteneur. `Préférence` = choix révisable par un ADR.

## 2.1 Contraintes métier

| # | Contrainte | Nature | Imposée par | Conséquence architecturale |
| --- | --- | --- | --- | --- |
| C-01 | Le registre ne cible que Claude ; quatre surfaces seulement | Imposée | [GEN-001](../adr/GEN-001-claude-only-declared-surfaces.md), schéma | `compatibility` énumère `claude-code`, `claude-desktop`, `claude-ai`, `claude-api` |
| C-02 | Aucune surface n'est déclarée sans avoir été exercée sur un cas réel | Imposée | [GEN-001](../adr/GEN-001-claude-only-declared-surfaces.md) | La matrice de [docs/user/surfaces.md](../../user/surfaces.md) ne porte que des coches vérifiées |
| C-03 | Le registre ne contient que des artefacts transverses | Préférence | [GEN-002](../adr/GEN-002-transversal-artifacts-only.md), statut proposée | La configuration IA d'une application vit dans cette application |

## 2.2 Contraintes techniques

| # | Contrainte | Nature | Imposée par | Conséquence architecturale |
| --- | --- | --- | --- | --- |
| C-04 | Le dossier de premier niveau est celui du mécanisme d'exécution | Imposée | [ARCH-001](../adr/ARCH-001-storage-by-mechanism.md) | Huit dossiers de type ; composants d'un plugin dans le plugin |
| C-05 | Un seul schéma de métadonnées, fermé (`additionalProperties: false`) | Imposée | [ARCH-002](../adr/ARCH-002-single-metadata-schema.md) | `schemas/artifact.schema.json` valide tous les types |
| C-06 | `INDEX.md` est généré, jamais édité à la main | Imposée | [ARCH-002](../adr/ARCH-002-single-metadata-schema.md) | `tools/generate_index.py --check` en CI |
| C-07 | L'outillage n'a pour dépendances que `pyyaml` (et `jsonschema`, facultatif) | Préférence | [tools/README.md](../../../tools/README.md) | Validation réduite si `jsonschema` est absent |
| C-08 | Fins de ligne LF dans les fichiers du dépôt | Préférence | [docs/developer/conventions.md](../../developer/conventions.md) | Avertissement du validateur sur CRLF |
| C-09 | Aucun chemin absolu local dans un fichier texte | Imposée | [docs/developer/conventions.md](../../developer/conventions.md), validateur | Erreur de validation ; variables conventionnelles à la place |
| C-10 | Aucun secret au format reconnaissable | Imposée | [docs/developer/conventions.md](../../developer/conventions.md), validateur | Les configurations MCP lisent leurs secrets depuis l'environnement |

## 2.3 Contraintes réglementaires

Non applicable : le registre ne traite aucune donnée personnelle ni réglementée. Il le dit pour ses
artefacts : « pas de donnée personnelle » est une règle de [docs/developer/conventions.md](../../developer/conventions.md).
Licence : [MIT](../../../LICENSE).

## 2.4 Contraintes organisationnelles

| # | Contrainte | Nature | Imposée par | Conséquence architecturale |
| --- | --- | --- | --- | --- |
| C-11 | Dossiers et fichiers en anglais, documentation en français | Préférence | [docs/developer/conventions.md](../../developer/conventions.md) | Non vérifié automatiquement |
| C-12 | Un ADR n'est accepté ou remplacé que par le mainteneur | Imposée | [.claude/CLAUDE.md](../../../.claude/CLAUDE.md) | Les ADR proposés restent « Proposée » tant qu'il ne les valide pas |
| C-13 | Une seule personne maintient le registre | Préférence | Responsable unique dans chaque ADR | Pas de revue croisée automatique ; **Hypothèse à valider** : aucun autre relecteur n'est déclaré |

### Traçabilité

| Élément | Preuve | Hypothèse | Question ouverte | Risque |
| --- | --- | --- | --- | --- |
| C-01 à C-06 | ADR et schéma cités | — | — | — |
| C-07 | [tools/README.md](../../../tools/README.md) | — | Version minimale de Python : Non déterminé (la CI utilise 3.12) | — |
| C-13 | Champ « Responsable » des ADR | Un seul mainteneur | Un second relecteur est-il prévu ? | [R-07](../risks/register.md) |
