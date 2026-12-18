# 10. Exigences qualité

> **Version** : 1.0.0  
> **LastUpdate** : 2026-12-18  
> **But** : Rendre les objectifs qualité mesurables au travers de scénarios vérifiables.

## 10.1 Tableau des qualités

| Qualité | Priorité | Sous-caractéristique | Objectif §1.4 |
| --- | --- | --- | --- |
| Cohérence vérifiable | 1 | Maintenabilité : analysabilité, modifiabilité | Rang 1 |
| Fidélité des promesses | 2 | Fiabilité de l'information : surfaces et statuts déclarés | Rang 2 |
| Portabilité et hygiène | 3 | Portabilité : indépendance du poste ; sécurité : absence de secret | Rang 3 |
| Sûreté des artefacts exécutants | 4 | Fiabilité : tolérance aux pannes d'un hook ; transparence des effets | Rang 4 |

La priorité est une **hypothèse à valider** ([section 1.4](01-introduction-objectifs.md)).

## 10.2 Scénarios qualité

Détail dans [`quality/scenarios.md`](../quality/scenarios.md). Chaque scénario porte les sept
attributs : stimulus, environnement, réponse, mesure, seuil, méthode de vérification, propriétaire.

| ID | Type | Qualité | Résumé | Seuil | Vérification |
| --- | --- | --- | --- | --- | --- |
| [QS-01](../quality/scenarios.md#qs-01) | Usage | Cohérence vérifiable | Un artefact mal rangé est refusé | Code de sortie 1 | `tools/validate.py` |
| [QS-02](../quality/scenarios.md#qs-02) | Changement | Cohérence vérifiable | Ajouter un type d'artefact | Les six étapes de la section 4.6 | Auto-test et validation verts |
| [QS-03](../quality/scenarios.md#qs-03) | Défaillance | Sûreté des artefacts exécutants | Le journal d'un hook est inaccessible | Code de sortie 0 du hook | `log_skill_usage.py --self-test` |
| [QS-04](../quality/scenarios.md#qs-04) | Usage | Portabilité et hygiène | Un chemin absolu local est commité | Code de sortie 1 | `tools/validate.py` |
| [QS-05](../quality/scenarios.md#qs-05) | Changement | Fidélité des promesses | Renommer un artefact publié | Quatre éléments présents | Relecture de PR |
| [QS-06](../quality/scenarios.md#qs-06) | Défaillance | Fidélité des promesses | Une coche de surface est fausse | À définir | Relecture de PR |

> Les trois types, usage, changement et défaillance, sont couverts.

### Traçabilité

| Élément | Preuve | Hypothèse | Question ouverte | Risque |
| --- | --- | --- | --- | --- |
| Scénarios | [quality/scenarios.md](../quality/scenarios.md) | Seuils tirés des codes de sortie documentés dans [tools/README.md](../../../tools/README.md) | Aucune mesure de durée n'est consignée | [R-01](../risks/register.md) |
