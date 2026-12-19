---
name: pilot
description: Reprendre le suivi local d’une campagne FURY approuvée et vérifier les résultats soumis au pilote.
disable-model-invocation: true
---

Agir dans la session principale. Lire le README et le plan approuvé. Depuis la racine applicative, exécuter python "${CLAUDE_PLUGIN_ROOT}/fury.py" resume suivi du chemin du plan. Ne jamais interpoler directement des arguments non vérifiés dans une commande.

Pour les changes prêts, analyser les preuves disponibles. Déléguer si utile la lecture des risques au reviewer FURY. Utiliser openspec-verify-change, adr-check et code-supervisor selon les conventions locales. Surveiller les conflits avec les autres changes. Seul le pilote peut déclarer une intégration locale après vérification du diff intégré, des tests et des tâches. Appeler alors le même script avec accept, le chemin du plan et l’identifiant du change, puis vérifier le tableau. Ne jamais cocher une tâche pour satisfaire le moteur.

Aucune question pendant le suivi. En cas de doute, conserver le change en attente et grouper les blocages à la fin. Respecter les limites de cette version. Ne pas lancer d’agents développeurs autonomes, pr-autopilot, git push, d’archivage, de publication ou de nettoyage Docker. Ne pas enchaîner des livraisons sur la seule foi de ready.
