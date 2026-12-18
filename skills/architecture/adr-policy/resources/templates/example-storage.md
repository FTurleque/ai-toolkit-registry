---
id: ARCH-001
title: Isoler le stockage derrière une interface métier
domain: architecture
rules: false
---

# Isoler le stockage derrière une interface métier

## Context

Exemple fictif, niveau Standard. Deux modules doivent pouvoir rechercher des documents avec un stockage local ou distant. Les tests du cœur doivent fonctionner sans serveur.

### Critères de décision

L'indépendance des tests prime sur la réduction du nombre de classes.

### Alternatives

Analyse illustrative du 2026-12-18. Un accès SQL direct réduit le code initial mais impose un pilote aux tests du cœur. Deux services métier indépendants dupliqueraient les règles de recherche.

## Decision

**Statut : proposée (2026-12-18).** Responsables pressentis — équipe architecture.

Définir le port `DocumentStore` dans le cœur et injecter l'adaptateur au démarrage. Les migrations restent propres à chaque adaptateur.

## Do's and Don'ts

### Do

- Renvoyer des documents métier depuis le port.

### Don't

- Exposer un résultat JDBC au service de recherche.

## Consequences

### Positive

- Les tests du cœur peuvent utiliser un stockage en mémoire.

### Negative

- Chaque adaptateur nécessite des tests de contrat.

### Risks

- Réexaminer le port si deux adaptateurs divergent sur l'ordre des résultats.

### Réversibilité

Retirer un adaptateur demande de modifier le câblage et de migrer ses données. Le port peut rester en place.

## Compliance and Enforcement

### Automated Enforcement

Aucun contrôle actif. Test ArchUnit envisagé pour interdire les dépendances du cœur vers JDBC et les adaptateurs.

### Manual Enforcement

Inspecter les signatures du port et les dépendances du cœur. Une méthode retournant un `ResultSet` doit être refusée. Cette revue ne vérifie pas l'ordre des résultats.

## References

Dans ce scénario, actualiser la vue des composants arc42 §5 et indexer la proposition au §9. Aucun changement OpenSpec associé.
