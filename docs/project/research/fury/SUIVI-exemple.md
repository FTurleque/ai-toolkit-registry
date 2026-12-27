# SPR-042 · Moderniser le stockage

**Exemple fictif — campagne C-01 · sprint 1 sur 2 · intégration suspendue**

3 changes intégrés sur 5 (60 %) · 1 bloqué · 1 en attente · 0 PR publiée sur 1 autorisée

Le stockage local et distant est intégré. La politique de lecture hors ligne reste indéterminée. La publication complète est retenue conformément au plan. Aucun change indépendant ne reste disponible.

## Décisions de départ

| Choix | Politique approuvée |
|---|---|
| Livraison | Sprint complet uniquement, fusion humaine |
| Concurrence | Deux exécutants, un build lourd |
| Incident | Deux tentatives techniques, aucun arbitrage métier implicite |
| Docker | Ressources temporaires exclusives uniquement |

## Avancement par change OpenSpec

| Change | Dépend de | État | Preuve locale ou obstacle |
|---|---|---|---|
| storage-contract | — | Intégré | 12 tests de contrat réussis |
| storage-local | storage-contract | Intégré | 8 tests locaux réussis |
| storage-remote | storage-contract | Intégré | 9 tests PostgreSQL réussis |
| offline-read | storage-local, storage-remote | Bloqué | B-01 |
| offline-api | offline-read | En attente | Dépend de B-01 |

Un change compte dès son intégration locale vérifiée. Le pourcentage ne représente ni la charge restante ni la validation de la livraison.

## Blocages pour la prochaine préparation

**B-01 · Lecture hors ligne.** Les spécifications ne définissent pas la durée maximale de validité des données en cache. Les tests de coupure ont exposé ce cas. Préparer ensemble la limite de fraîcheur et le comportement de l’API quand elle est dépassée. Aucune valeur arbitraire introduite.

## Contrôles et livraison

| Contrôle | Dernier résultat observé |
|---|---|
| Tests ciblés | 29 réussis |
| Revue ADR | Analyse du contrat terminée, réexamen du mode hors ligne à prévoir |
| Build complet et contrôle final OpenSpec | En attente |
| Archivage | Différé |
| GitHub Actions et fusion | Non démarrés |

## Ressources et reprise

| Ressource | Créées | Libérées | Restantes |
|---|---:|---:|---:|
| Conteneurs temporaires | 3 | 3 | 0 |
| Volumes jetables | 2 | 2 | 0 |
| Réseaux dédiés | 1 | 1 | 0 |

Volume externe de référence conservé. Espace libre hôte non mesuré. Les résultats des agents sont conservés localement. Reprendre au change offline-read après révision approuvée du plan.

## Historique des jalons

| Jalon | Événement |
|---|---|
| 01 | Plan approuvé, exécution démarrée |
| 02 | Contrat intégré, deux agents lancés en parallèle |
| 03 | Deux adaptateurs intégrés |
| 04 | Blocage B-01 détecté, état sauvegardé et ressources temporaires libérées |

Ce fichier est destiné à docs/project/sprints/SPR-042/SUIVI.md dans le dépôt applicatif. Les jalons intermédiaires sont locaux. Les résultats postérieurs au dernier commit publié se consultent sur la PR puis sont réconciliés au prochain jalon autorisé.
