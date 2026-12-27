# FURY | Orchestration de sprints OpenSpec
Étude d’architecture v0.1 · 19 décembre 2026 · proposition pour Claude Code et ai-toolkit-registry

[Voir un exemple de tableau versionné](SUIVI-exemple.md) · [Architecture du registre](../../../architecture/README.md)

## 1. Objectifs et périmètre

Préparer plusieurs sprints en une séance, exécuter un sprint par session principale et paralléliser les changes indépendants. Pendant l’exécution, aucune demande interactive. Conserver les protections du projet, le travail local et les données Docker extérieures. Livrer un tableau de suivi lisible dans le dépôt applicatif. Par défaut, une PR au maximum par couple dépôt–sprint, aucune si le sprint est bloqué avant publication.

Le pilote peut créer et mettre à jour cette PR. La fusion automatique est une autorisation distincte. Sans elle, la campagne attend la fusion observée, puis reprend. La garantie porte sur les acteurs gérés par FURY. Elle ne retire pas les droits des humains ou robots externes.

## 2. Contraintes et observations

[MINOS sprint 18](https://github.com/FTurleque/minos-code-intelligence/pull/903) fournit un cas de référence. L’API GitHub a renvoyé les résultats suivants pour le dernier SHA de chaque PR. Les observations ne couvrent ni les anciens SHA, ni les réexécutions historiques complètes, ni les push sur main.

| PR | Rôle | Fichiers | Workflows | Jobs retournés | Jobs réussis |
|---|---|---:|---:|---:|---:|
| [902](https://github.com/FTurleque/minos-code-intelligence/pull/902) | Spécifier | 22 | 5 | 14 | 11 |
| [903](https://github.com/FTurleque/minos-code-intelligence/pull/903) | Implémenter quatre changes | 80 | 7 | 16 | 16 |
| [904](https://github.com/FTurleque/minos-code-intelligence/pull/904) | Archiver et reporter les preuves | 28 | 5 | 14 | 11 |
| Total | | | 17 | 44 | 38 |

Les 17 workflows ont réussi. Un job retourné ne correspond pas toujours à un calcul exécuté. Les durées manquent dans les réponses consultées. Si l’union des fichiers déclenche les sept mêmes workflows que #903, sans correction ultérieure, on passerait de 17 à 7 sur ce périmètre, soit environ 59 % de lancements en moins. Avec une seconde vague complète, 14 au lieu de 17. Aucun gain de temps garanti.

Le [workflow Docker](https://github.com/FTurleque/minos-code-intelligence/blob/main/.github/workflows/docker-release-validation.yml) ignore notamment docs/** et **/*.md. Un fichier hors de ces motifs peut le déclencher. Les trois PR ont lancé Docker Release Validation. Examiner les fichiers exacts avant toute modification des filtres. [PR Validation](https://github.com/FTurleque/minos-code-intelligence/blob/main/.github/workflows/pr-ci.yml) écoute également les push sur main et annule déjà les exécutions PR obsolètes.

## 3. Contexte et alternatives

| Option | Avantage | Limite | Décision proposée |
|---|---|---|---|
| Un skill unique | Installation légère | État conversationnel fragile et droits difficiles à séparer | Pour analyser un plan uniquement |
| Plugin et sous-agents dans le même compte OS | Délégation et worktrees natifs | Identifiants, configuration Git et outils potentiellement partagés | Mode conseil, sans garantie d’exclusivité |
| Plugin, moteur local et processus isolés | État durable, contrôle des sorties, reprise | Installation et tests supplémentaires | Cible pour exécution autonome |
| Un runner Actions par change | Isolation distante | Multiplie les calculs distants | Écarté pour le pilote |

Le plugin est distribué depuis le registre. Le plan, les preuves et les tableaux appartiennent au dépôt de chaque application. Le moteur local démarre les sessions via une interface Claude Code non interactive à qualifier sur le poste. Une session Claude déjà ouverte ne doit pas être indispensable à la poursuite de la campagne.

## 4. Stratégie

```mermaid
flowchart TD
  U["Préparation unique"] --> P["Plan approuvé et versionné"]
  P --> M["Moteur de campagne et journal local"]
  M --> S["Pilote du sprint courant"]
  S --> D["Graphe des changes disponibles"]
  D --> A["Agent isolé A"]
  D --> B["Agent isolé B"]
  A --> I["Intégration séquentielle"]
  B --> I
  I --> Q{"Contrôles locaux"}
  Q -->|Correction autorisée| D
  Q -->|Conforme| G["Publication réservée au pilote"]
  G --> H["PR unique et CI"]
  H -->|Fusion vérifiée| M
  H -->|Échec documenté| S
  M --> T["Tableau dans le dépôt applicatif"]
```

Le moteur arrête la boucle quand la liste est épuisée ou qu’une condition de blocage est atteinte. Il n’ouvre jamais de PR lui-même. Une seule session pilote active par sprint, avec un verrou renouvelable. Une reprise inaugure une nouvelle tentative du même pilote logique et invalide l’ancienne.

## 5. Composants et réutilisation

Cible proposée dans plugins/fury/ du registre. Vérifier les versions réellement installées avant de retenir un adaptateur. Les noms ci-dessous désignent des interfaces à réaliser.

| Composant | Contrat |
|---|---|
| Skills prepare, run, status, resume, stop | Constituer une campagne, l’exécuter et la reprendre sans ressaisir le plan |
| Moteur Python et SQLite | Transactions, graphe, quotas, délais, journal, récupération des ressources. Un seul écrivain |
| Agents implementer et reviewer | Reçoivent une base précise, une tâche bornée et un espace dédié. Renvoient patch, tests, risques et tâches terminées |
| Pilote | Valide les résultats, intègre, vérifie les preuves et possède seul la capacité de publication |
| Hooks | Journaliser et refuser les opérations hors périmètre. La reprise fonctionne même si le hook final manque |
| Générateur de tableau | Produit du Markdown déterministe, portable et lisible dans GitHub |

Réutiliser les [composants du registre](https://github.com/FTurleque/ai-toolkit-registry/blob/main/INDEX.md) selon ce contrat.

| Moment | Composant | Comportement |
|---|---|---|
| Préparation | audit-application, code-to-openspec, commande locale /minos:sprint | Seulement si l’entrée vient d’un audit ou si un change manque. Ne pas recréer les changes prêts |
| Analyse | adr-audit, adr-policy, adr-author | Rechercher les décisions antérieures. Proposer Light, Standard ou Extended si disponible. Inclure les décisions nécessaires dans le bloc initial |
| Conception | arc42-architecture, generate-uml-diagrams | Actualiser les vues impactées et l’index §9. Vérifier les liens |
| Exécution | openspec-apply-change | Toujours cibler un identifiant. Limiter les écritures à son change et au code attribué |
| Revue | code-supervisor, java-code-review, adr-check | Une revue par diff et par règle. Vérifier les éventuels doublons avec les hooks Stop et SubagentStop |
| Clôture | openspec-verify-change, openspec-archive-change ou bulk-archive | Pilote uniquement pour l’archivage, après examen des deltas communs et des règles locales |
| Publication | pr-autopilot | Adaptateur restreint au pilote. Désactiver son déclenchement dans les agents. Ne pas invoquer son cycle complet si la fusion ou la suppression n’est pas autorisée |
| Stockage | docker-cleanup | Réutiliser le diagnostic du poste. Exclure le nettoyage global et le compactage du chemin automatique |

Pour chaque composant, inventorier version, disponibilité, permissions, interaction possible, effets de bord et solution de repli. Si un contrôle obligatoire manque, la préparation échoue. Une fonction facultative absente est signalée. Aucune installation implicite en cours de campagne.

## 6. Préparation et exécution

### Un seul questionnaire pour toute la campagne

Avant la moindre question, lire les règles du dépôt, plans existants, tâches, tests, décisions, capacités, protections de branche et ressources disponibles. Construire le graphe inter-sprints, détecter cycles, tâches manuelles, migrations, conflits de fichiers, compétences manquantes et ambiguïtés métier. Simuler la publication et le nettoyage sans effet réel. Dédupliquer les questions et montrer uniquement les arbitrages non résolus. Pour chacun, fournir une recommandation, son impact, les sprints concernés et une alternative concrète.

| Exemple de question à présenter ensemble | Réponse conseillée et conséquence |
|---|---|
| Quels sprints dois-je livrer et dans quel ordre ? | Reprendre la liste détectée et afficher les changes inclus et exclus |
| Dois-je fusionner quand les tests et les revues obligatoires sont validés ? | Attendre une fusion humaine par défaut. Autoriser explicitement l’automatisation pour enchaîner sans attente |
| Si un change est bloqué, puis-je livrer les autres ? | Continuer le travail indépendant et retenir la PR complète. Aucun retrait silencieux |
| Si la préparation est déjà publiée, quelle limite retenir ? | Compter les PR existantes. Signaler quand une seule PR totale est déjà impossible |
| L’application exige-t-elle des preuves après fusion ? | Afficher la règle détectée. Proposer un bilan différé autorisé ou déclarer la stratégie incompatible |
| Quelle charge le poste peut-il supporter ? | Démarrer avec deux agents et un seul build lourd. Afficher le plafond de temps et de coût proposé |
| Quelles données Docker faut-il conserver ? | Garder toute donnée existante. Supprimer uniquement les ressources temporaires créées pour la campagne |
| Quels choix métier ou d’architecture restent ouverts ? | Une ligne concrète par choix avec exemple utilisateur, recommandation et coût d’un changement ultérieur |

Exemple métier pour deux changes partageant une recherche. « Si le stockage distant est indisponible, faut-il afficher les derniers résultats avec leur date, ou afficher une erreur ? » La réponse doit être reliée à un test et aux deux changes.

Une seule soumission valide la campagne complète. Les valeurs obligatoires absentes empêchent le démarrage. Conserver le plan validé, sa révision, le périmètre des autorisations, les limites et les réponses non sensibles. Un changement imprévu devient un blocage avec diagnostic. Aucune question en cours de travail. La prochaine intervention éventuelle est une nouvelle préparation groupée, jamais une décision inventée par l’agent.

### Ordonnancement

1. Vérifier la révision du plan, le dépôt, la base et la disponibilité des contrôles. Isoler les travaux locaux existants. Une modification de main impose une nouvelle analyse des impacts.
2. Trier les changes par dépendances. Les dépendances explicites sont impératives. Les collisions sur migrations, contrats, capacités OpenSpec et fichiers communs imposent une exclusion mutuelle. Un ordre sans conflit de fichiers ne garantit pas la compatibilité fonctionnelle.
3. Chaque agent reçoit la dernière base intégrée contenant tous ses prérequis. Les agents travaillent en parallèle dans des copies isolées. Les worktrees restent gérés côté pilote si le répertoire Git partagé expose des droits.
4. Le pilote examine chaque patch, refuse les chemins hors contrat et intègre en série. Rejouer les tests des interfaces partagées. En cas de conflit, reprendre le change sur la nouvelle base, sans écraser un changement concurrent.
5. Contrôler tâches, deltas, ADR, documentation et tests. Une défaillance bloque les descendants. Continuer les branches indépendantes puis restituer les blocages ensemble.
6. Finaliser le tableau, contrôler le contenu exact à publier, pousser une fois et rechercher ou ouvrir la PR. Grouper les corrections d’une vague de CI. Vérifier le SHA courant avant de considérer les contrôles valides.
7. Après fusion observée, rafraîchir main, vérifier la présence des prérequis et ouvrir une session neuve. Ne jamais supposer que le SHA du pilote est celui de la fusion squash.

## 7. Déploiement et récupération Docker

Cible initiale Windows, Docker Desktop et WSL 2. Un seul environnement de contrôle possède SQLite et les chemins Git. Préférer un stockage local natif, hors répertoire synchronisé. Vérifier les chemins Windows/WSL, les droits et la casse. Mesurer mémoire, espace, charge et taille des caches avant admission. Réduire les agents si la mémoire disponible chute. Conserver une réserve de disque pour le journal et le nettoyage.

### Cycle de vie

- Avant création, enregistrer une intention avec identité du moteur Docker, dépôt, exécution, tentative, change, durée de vie et propriétaire. Choisir un projet Compose aléatoire unique. Refuser les collisions, noms globaux fixes et volumes nommés préexistants non déclarés externes.
- Générer la configuration effective depuis des modèles contrôlés. Marquer chaque ressource temporaire prise en charge. Conserver ses identifiants réels, la configuration expurgée et les consommateurs actifs. Les répertoires montés de l’hôte, les volumes externes et les images partagées sont protégés.
- Dès le dernier consommateur terminé, y compris sur échec, annulation ou dépassement de délai, libérer les ressources. Pour un projet exclusivement jetable, après vérification des identifiants, du contexte et des montages, utiliser la configuration figée et `docker compose -p <projet> -f <fichier> down --volumes`. Si la propriété est ambiguë, ne pas utiliser cette commande globale au projet. Examiner séparément chaque objet confirmé.
- Retirer les images construites pour cette exécution seulement si leurs références sont exclusives. Préférer un builder buildx dédié au sprint avec pilote docker-container et le retirer en fin de sprint après vérification. Vérifier les résidus de cache et les fichiers temporaires exportés. Aucun prune global, aucune suppression forcée, aucun arrêt de Docker Desktop.
- Après panne, réconcilier le journal avec les ressources réelles au démarrage et via un récupérateur périodique optionnel. Vérifier que le bail a expiré, que le processus est arrêté et qu’aucun autre sprint n’utilise l’objet. Si Docker est inaccessible, état « nettoyage en attente », puis reprise bornée. Aucun nettoyage instantané possible quand la machine est éteinte.
- Mesurer séparément espace Docker avant/après, espace libre hôte, ressources restantes et motif de conservation. Une baisse de l’usage Docker ne garantit pas la réduction immédiate du VHDX Windows. Le compactage reste une maintenance distincte. Un écart inexpliqué doit rester visible.

## 8. Concepts transverses

### Autorité et exécution sans dialogue

Le processus de publication contrôlé par le pilote reçoit seul une identité GitHub limitée au dépôt. L’agent de développement ne reçoit ni token GitHub, ni clé SSH, ni gestionnaire d’identifiants, ni accès au socket Docker, aux outils MCP de publication ou au répertoire privé du pilote. Exécuter les builds du code produit dans le même périmètre restreint. Le courtier Docker exécute uniquement des profils de tests approuvés. Ne pas monter un répertoire Git partagé en écriture dans les agents isolés.

Un hook interdisant git push reste un contrôle complémentaire. Si le mode natif de Claude Code ne permet pas de démontrer l’isolation, démarrer des processus séparés avec une identité OS et une configuration d’outils dédiées. Vérifier l’authentification Claude autorisée pour ce mode avant généralisation. Les permissions interactives non prévues sont refusées, journalisées et classées. Ne jamais désactiver toutes les protections pour éviter un dialogue.

### État durable et reprise

| Donnée | Emplacement proposé | Propriétaire |
|---|---|---|
| Plan de campagne et décisions expurgées | docs/project/sprints/campaigns/C-01.yaml | Pilote |
| Plan du sprint | docs/project/sprints/SPR-018/plan.yaml | Pilote |
| Tableau officiel | docs/project/sprints/SPR-018/SUIVI.md | Générateur du pilote |
| Spécifications et tâches | openspec/changes puis openspec/specs | OpenSpec |
| Journal, verrous, tentatives et ressources | SQLite dans le profil utilisateur, hors Git | Moteur |
| Résultats CI postérieurs au commit | GitHub, résumé de PR, historique local | Pilote |

Le tableau est régénéré sur disque après chaque transition, avec écriture atomique. Le pilote versionne les jalons locaux et le bilan de validation dans les commits du sprint. Aucun push de progression. Une vue distante pendant l’exécution exige un canal distinct ou des push supplémentaires. Le tableau intégré à la PR indique explicitement la dernière phase constatée. La CI et la fusion futures ne sont jamais présentées comme réussies. Réconcilier les preuves au prochain commit métier autorisé ou les consulter via GitHub. Pas de commit récursif pour inscrire son propre SHA.

Le journal suit campagne, sprint, change, tentative, SHA de base et intégré, empreinte du plan, tests, budget, ressources et PR. Contrainte unique sur dépôt et sprint pour la publication. Écrire une intention avant tout effet externe. Après timeout, relire les PR ouvertes, fermées et fusionnées par branche et identifiant de sprint avant toute nouvelle requête. Si le résultat reste ambigu, bloquer. Une PR fermée sans fusion ne justifie pas une nouvelle PR automatique. Les reprises n’utilisent jamais un succès d’une autre révision.

### PR unique et OpenSpec

Cas recommandé si le projet le permet. Préparer les changes localement à l’avance sur la branche de sprint, conserver un commit de spécification, un commit par change cohérent puis un commit de clôture. Vérifier et archiver dans la branche après validation du contenu intégré, avant l’ouverture de PR. Les specs de référence de main restent inchangées jusqu’à la fusion. Revalider après archivage, corriger les liens et vérifier les dossiers de capacités. Les tâches dépendant de GitHub doivent rester vérifiables extérieurement ou relever d’une étape de livraison explicitement autorisée.

Cas MINOS. La [PR 904](https://github.com/FTurleque/minos-code-intelligence/pull/904) reporte des preuves de la PR 903. Un tableau annonçant la fusion avant qu’elle se produise serait faux. Si une tâche nécessite la première CI mais pas la fusion, un second push groupé sur la même PR est possible. Si une preuve post-fusion doit figurer immédiatement dans main, une seule PR totale est incompatible avec cette exigence. Décider avant départ entre clôture différée au prochain lot approuvé, évolution validée du processus ou exception explicite. Sans accord, bloquer le démarrage. Respecter les [règles locales](https://github.com/FTurleque/minos-code-intelligence/blob/main/.claude/rules/openspec.md).

## 9. Décisions candidates à examiner avec adr-policy

Ces décisions sont proposées. Le registre conserve une seule source par décision. Rechercher un ADR existant avant toute création.

| Sujet | Niveau proposé | Compromis et preuve attendue |
|---|---|---|
| Isolation du pilote et des exécutants | Extended | Surcoût de processus, à justifier par des tests de refus effectif |
| État de reprise local et tableau versionné | Standard | Deux temporalités, à vérifier par régénération et reprise après panne |
| Publication groupée et clôture OpenSpec | Standard | Moins de lancements, revue plus large. Décision spécifique à chaque projet si son processus change |
| Propriété des ressources Docker | Standard | Caches moins réutilisables, sûreté vérifiée avec un autre projet actif |

## 10. Scénarios de qualité et critères d’acceptation

| Essai | Résultat requis |
|---|---|
| Deux sprints, dix changes puis trois, dont deux dépendances croisées | Un questionnaire, deux sessions pilotes successives, aucune question après validation |
| Dépendance cyclique ou tâche manuelle non résolue | Aucun démarrage, diagnostic groupé et compréhensible |
| Deux changes modifient la même migration | Sérialisation ou blocage avant écriture concurrente |
| Agent tente de publier par Git, gh, API ou MCP | Refus démontré sur dépôt de test, aucune opération distante |
| Arrêt brutal entre création de PR et écriture SQLite | Reprise sur la PR existante, aucun doublon |
| CI verte sur ancien SHA puis correction | Le pilote attend les contrôles du nouveau SHA |
| Deux projets Docker actifs, volume durable témoin | Toutes les ressources jetables inutilisées disparaissent, témoin et second projet inchangés |
| Arrêt du moteur Docker puis reprise | Résidu déclaré, récupération après retour du moteur, seconde passe sans effet |
| Inconnu métier non couvert par les réponses | Change suspendu et descendants bloqués, travail indépendant poursuivi, aucun dialogue |
| Régénération du tableau sur état identique | Fichier identique octet pour octet, aucun secret, aucune CI supplémentaire |
| Dépassement du budget ou perte de session | Arrêt des nouveaux travaux, sauvegarde et nettoyage, reprise contrôlée |

## 11. Risques et expérimentation

1. **M0 — Observation.** Rejouer le sprint 18 hors publication. Recueillir sur plusieurs sprints les identifiants de runs et tentatives, durées des jobs, attente en file, conclusion, OS et minutes facturées si disponibles. Séparer exécutions PR, main et planifiées. Contrôler que les règles du dépôt et les outils installés sont correctement détectés.
2. **M1 — Prototype local.** Deux agents isolés, trois changes dont un dépendant, un build lourd, journal et tableau versionné sur une branche de test. Simuler perte du processus, données étrangères et refus d’autorisation. Bloquer la suite si la séparation des droits échoue.
3. **M2 — Livraison contrôlée.** Dépôt de test, PR unique, correction groupée, panne de publication, reprise et attente de fusion. Vérifier les contrôles obligatoires. Aucun contournement par skip CI ou filtre empêchant un contrôle requis.
4. **M3 — Campagne.** Deux sprints consécutifs, nouvelle session et nouvelle base après fusion. Comparer à périmètre équivalent minutes de runners, délai réel, jetons, conflits, reprises, espace résiduel et interventions humaines. Étendre à trois agents uniquement après mesure.
5. **M4 — Adoption.** Pilote sur un dépôt applicatif volontaire, puis généralisation par profil. Conserver une procédure d’arrêt, la restitution des commits locaux et la possibilité de reprendre manuellement.

Critères bloquants pour l’autonomie : aucune publication par un exécutant, aucune donnée tierce perdue, aucun faux statut de succès, aucune question après départ, aucune PR dupliquée. Les économies sont à mesurer avant fixation d’un objectif contractuel.

## 12. Glossaire et références

Un **change** est une unité OpenSpec nommée. Un **sprint** regroupe des changes dans un dépôt. Une **campagne** ordonne les sprints. Un **bail** réserve temporairement une ressource à une tentative de travail. Un **workflow** GitHub Actions peut regrouper plusieurs jobs.

- [Claude Code — plugins](https://code.claude.com/docs/en/plugins), [sous-agents](https://code.claude.com/docs/en/sub-agents), [exécution programmatique](https://code.claude.com/docs/en/headless)
- [OpenSpec — commandes](https://github.com/Fission-AI/OpenSpec/blob/main/docs/commands.md)
- [Docker Compose down](https://docs.docker.com/reference/cli/docker/compose/down/), [suppression de builder Buildx](https://docs.docker.com/reference/cli/docker/buildx/rm/)
- [GitHub — événements](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows), [syntaxe et filtres](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)

### Annexe de mesure · exécutions observées

| PR | Workflow | Jobs réussis / retournés |
|---|---|---:|
| 902 | [PR Validation](https://github.com/FTurleque/minos-code-intelligence/actions/runs/49741225147) | 5/5 |
| 902 | [Docker Release Validation](https://github.com/FTurleque/minos-code-intelligence/actions/runs/49741224842) | 1/1 |
| 902 | [Release Promotion Gate](https://github.com/FTurleque/minos-code-intelligence/actions/runs/49741224772) | 2/3 |
| 902 | [Secret scan (Gitleaks)](https://github.com/FTurleque/minos-code-intelligence/actions/runs/49741224798) | 1/1 |
| 902 | [IntelliJ Plugin Validation](https://github.com/FTurleque/minos-code-intelligence/actions/runs/49741224828) | 2/4 |
| 903 | [Reproducible build](https://github.com/FTurleque/minos-code-intelligence/actions/runs/49876640635) | 1/1 |
| 903 | [Windows Installer Validation](https://github.com/FTurleque/minos-code-intelligence/actions/runs/49876640679) | 1/1 |
| 903 | [PR Validation](https://github.com/FTurleque/minos-code-intelligence/actions/runs/49876641233) | 5/5 |
| 903 | [Secret scan (Gitleaks)](https://github.com/FTurleque/minos-code-intelligence/actions/runs/49876640522) | 1/1 |
| 903 | [Docker Release Validation](https://github.com/FTurleque/minos-code-intelligence/actions/runs/49876640541) | 1/1 |
| 903 | [IntelliJ Plugin Validation](https://github.com/FTurleque/minos-code-intelligence/actions/runs/49876640553) | 4/4 |
| 903 | [Release Promotion Gate](https://github.com/FTurleque/minos-code-intelligence/actions/runs/49876640538) | 3/3 |
| 904 | [PR Validation](https://github.com/FTurleque/minos-code-intelligence/actions/runs/49894356951) | 5/5 |
| 904 | [Release Promotion Gate](https://github.com/FTurleque/minos-code-intelligence/actions/runs/49894356287) | 2/3 |
| 904 | [IntelliJ Plugin Validation](https://github.com/FTurleque/minos-code-intelligence/actions/runs/49894356198) | 2/4 |
| 904 | [Secret scan (Gitleaks)](https://github.com/FTurleque/minos-code-intelligence/actions/runs/49894356340) | 1/1 |
| 904 | [Docker Release Validation](https://github.com/FTurleque/minos-code-intelligence/actions/runs/49894356499) | 1/1 |

Étude documentaire et analyse des données GitHub. Aucun déploiement, test réel de Claude Code, OpenSpec ou nettoyage Docker n’a été réalisé.
