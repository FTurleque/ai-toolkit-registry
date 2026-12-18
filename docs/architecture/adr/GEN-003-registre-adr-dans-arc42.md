---
id: GEN-003
title: Tenir la documentation d'architecture en arc42 et le registre d'ADR dans docs/architecture/
domain: general
rules: false
files: ["docs/architecture/**", ".archgate/config.json", ".claude/CLAUDE.md"]
---

# Tenir la documentation d'architecture en arc42 et le registre d'ADR dans docs/architecture/

## Context

Le registre a besoin d'un emplacement pour deux choses : la description de son architecture (règle de
rangement, blocs, contexte, risques) et ses ADR. Archgate cherche ses ADR dans `.archgate/adrs/`
par défaut ; `paths.adrs` dans `.archgate/config.json` désigne un autre dossier.

Faits établis :

- Les applications du mainteneur (Heimdall, Minos, Morpheus, Argos) tiennent leurs ADR dans
  `docs/architecture/adr/`, avec `paths.adrs: "docs/architecture/adr"`, et leur documentation en
  arc42 dans `docs/architecture/`.
- Le skill `arc42-architecture` du registre produit cette arborescence et la règle qui la tient à
  jour ([README du skill](../../../skills/architecture/arc42-architecture/README.md)).
- Le registre est une application comme une autre pour sa propre configuration
  ([GEN-002](GEN-002-transversal-artifacts-only.md)).

**Critères de décision**

| Critère | Pourquoi il compte |
| --- | --- |
| Une seule source par décision | Deux emplacements d'ADR divergent |
| Lisible par Archgate et par les humains | Même fichier pour l'outil et la revue |
| Même structure que les autres dépôts du mainteneur | Un seul modèle mental, un seul skill |
| Coût de migration | Des liens et des références sont à corriger |

**Options envisagées**

| Option | Source unique | Lisible par Archgate | Même structure que les autres dépôts |
| --- | --- | --- | --- |
| Garder `.archgate/adrs/` et indexer dans arc42 section 9 | oui | oui | non |
| Déplacer le registre dans `docs/architecture/adr/` | oui | oui, par `paths.adrs` | oui |
| Ne pas adopter arc42 : une seule page `docs/architecture.md` | oui | oui | non |

## Decision

**Statut : proposée (2026-12-18).** En attente d'acceptation par le mainteneur. Responsable : Fabrice
Turleque.

- La documentation d'architecture du registre MUST vivre dans `docs/architecture/` : `README.md`,
  `arc42/` (douze sections), `adr/`, `quality/`, `risks/`, `diagrams/`.
- Le registre d'ADR MUST être `docs/architecture/adr/`. `.archgate/config.json` MUST le désigner par
  `paths.adrs`, et `.archgate/lint/` MUST rester pour que la CLI reconnaisse le projet.
- Un ADR MUST NOT être écrit dans `.archgate/adrs/` ni dans un autre dossier.
- L'index des ADR est la section 9 d'arc42, seul index ; un ADR n'est pas recopié dans une autre
  page.
- Une évolution d'architecture met à jour la documentation arc42 dans le même changement, selon
  `.claude/rules/arc42-architecture.md`.
- La règle de rangement et la description des blocs vivent dans les sections 4 et 5 d'arc42 ; `docs/`
  garde les règles d'usage (conventions, installation, surfaces, contribution).

Périmètre : `docs/architecture/`, `.archgate/config.json`, la règle arc42.

## Do's and Don'ts

### Do

- Reprendre la structure d'un ADR existant et l'ajouter à l'index de la section 9 avec son statut et
  sa date.
- Faire pointer tout lien vers une décision sur `docs/architecture/adr/`.

### Don't

- Ne pas créer d'ADR dans `.archgate/adrs/`.
- Ne pas accepter ni remplacer un ADR sans validation du mainteneur.
- Ne pas recopier le contenu d'un ADR dans une section arc42.

## Consequences

### Positive

- Une seule source par décision, lue par Archgate et par les lecteurs.
- Même structure que les autres dépôts du mainteneur : le skill `arc42-architecture` s'applique tel quel.

### Negative

- La documentation d'architecture ajoute des fichiers à tenir à jour dans chaque changement
  structurant.
- Les liens vers les anciens emplacements sont à corriger partout où ils apparaissent.

### Risks

- Aucun contrôle automatique ne vérifie que la documentation suit le code : la dérive se constate à
  la relecture.
- `archgate check` ne prouve rien tant qu'aucun ADR n'a de règle exécutable.

## Compliance and Enforcement

### Automated Enforcement

- Aucune règle Archgate. `python tools/validate.py` et `python tools/generate_index.py --check`
  s'exécutent en CI mais ne contrôlent pas `docs/architecture/`.

### Manual Enforcement

- Relecture de PR : documentation mise à jour avec le changement, aucun ADR hors du registre,
  index de la section 9 cohérent avec le contenu de `adr/`.
- Skills `adr-audit` et `adr-check` pour un contrôle d'ensemble.

## References

- [Section 9 d'arc42](../arc42/09-decisions.md) — index des ADR
- [README de la documentation d'architecture](../README.md)
- [GEN-002](GEN-002-transversal-artifacts-only.md) — le registre est une application pour sa propre configuration
- [Skill arc42-architecture](../../../skills/architecture/arc42-architecture/README.md)
