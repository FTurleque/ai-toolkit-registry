---
name: prepare
description: Préparer en une séance les décisions et les vagues d’une campagne OpenSpec locale.
disable-model-invocation: true
---

Lire les consignes du dépôt et le README de FURY. Examiner tous les changes demandés, les tâches, les migrations et les interfaces communes. Rechercher les décisions avec adr-policy et adr-audit si disponibles. Pour un choix durable inédit, préparer avec adr-author une proposition à soumettre dans le bloc initial. Ne jamais accepter soi-même un ADR.

Reprendre examples/campaign.json dans le plugin. Préparer un seul manifeste JSON par campagne, approved à false. Déclarer les dépendances dans after et donner le même verrou logique aux écritures concurrentes. Depuis la racine applicative, exécuter python "${CLAUDE_PLUGIN_ROOT}/fury.py" plan avec le chemin du manifeste comme dernier argument. Vérifier également les changes avec la CLI OpenSpec du projet si disponible. Distinguer vérifications manquantes et vérifications réussies.

Présenter ensemble, en français courant, les sprints et exclusions, choix métier, ADR, tâches manuelles, limites de charge, stratégie de preuves après fusion et blocages. Pour chaque incertitude, donner une recommandation et sa conséquence. Poser toutes les questions en un seul bloc. Si un arbitrage reste ouvert, laisser le plan non approuvé. Après validation explicite uniquement, enregistrer les réponses non sensibles dans decisions et passer approved à true. Cette validation couvre le suivi local seulement. Aucun push, aucune PR, aucune suppression Docker.
